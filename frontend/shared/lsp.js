'use strict';

(function () {
  const LSP_KINDS = [
    null, 'Text', 'Method', 'Function', 'Constructor', 'Field', 'Variable', 'Class',
    'Interface', 'Module', 'Property', 'Unit', 'Value', 'Enum', 'Keyword', 'Snippet',
    'Color', 'File', 'Reference', 'Folder', 'EnumMember', 'Constant', 'Struct',
    'Event', 'Operator', 'TypeParameter'
  ];
  const LSP_LANGUAGE_IDS = {python: 'python', c: 'c', cpp: 'cpp', java: 'java'};
  const LSP_FILES = {python: 'main.py', c: 'main.c', cpp: 'main.cpp', java: 'Main.java'};

  function socketUrl(language) {
    const token = sessionStorage.getItem('oj_token') || '';
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
    const localDirect = location.port === '8080';
    let host = location.hostname;
    let port = location.port;
    if (localDirect) {
      if (host === 'localhost') host = '127.0.0.1';
      port = '8765';
    }
    const authority = port ? host + ':' + port : host;
    return protocol + '//' + authority + '/lsp/' + encodeURIComponent(language) + '?token=' + encodeURIComponent(token);
  }

  function lspRangeToMonaco(range) {
    return {
      startLineNumber: range.start.line + 1,
      startColumn: range.start.character + 1,
      endLineNumber: range.end.line + 1,
      endColumn: range.end.character + 1
    };
  }

  function completionDocumentation(value) {
    if (!value) return undefined;
    if (typeof value === 'string') return value;
    if (typeof value === 'object' && typeof value.value === 'string') return value.value;
    return String(value);
  }

  class LspSession {
    constructor(monaco, model, language, onState) {
      this.monaco = monaco;
      this.model = model;
      this.language = language;
      this.onState = onState || (() => {});
      this.uri = 'file:///workspace/' + (LSP_FILES[language] || 'main.py');
      this.ws = null;
      this.nextId = 1;
      this.pending = new Map();
      this.version = 1;
      this.changeTimer = null;
      this.changePending = false;
      this.initialized = false;
      this.disposed = false;
      this.openTimer = null;
    }

    setState(state) {
      if (!this.disposed) this.onState(state);
    }

    connect() {
      this.setState('connecting');
      try {
        this.ws = new WebSocket(socketUrl(this.language));
      } catch (error) {
        this.setState('error');
        return;
      }
      this.ws.onopen = () => { void this.initialize(); };
      this.ws.onmessage = (event) => this.handleMessage(event.data);
      this.ws.onerror = () => {
        this.initialized = false;
        this.setState('error');
      };
      this.ws.onclose = () => {
        if (!this.disposed) this.setState('error');
        this.initialized = false;
        this.rejectAll(new Error('LSP connection closed'));
      };
      this.openTimer = setTimeout(() => {
        if (!this.initialized && !this.disposed) this.setState('connecting');
      }, 1500);
    }

    async initialize() {
      try {
        await this.request('initialize', {
          processId: null,
          clientInfo: {name: 'oj-student', version: '1.0'},
          rootUri: 'file:///workspace',
          workspaceFolders: [{uri: 'file:///workspace', name: 'oj'}],
          capabilities: {
            workspace: {
              workspaceFolders: true,
              configuration: true,
              didChangeConfiguration: {dynamicRegistration: false}
            },
            textDocument: {
              synchronization: {dynamicRegistration: false, willSave: false, didSave: false},
              completion: {
                dynamicRegistration: false,
                contextSupport: true,
                completionItem: {
                  snippetSupport: true,
                  documentationFormat: ['markdown', 'plaintext'],
                  resolveSupport: {properties: ['documentation', 'detail', 'additionalTextEdits']}
                }
              }
            }
          }
        }, 30000);
        if (this.disposed) return;
        this.notify('initialized', {});
        this.notify('textDocument/didOpen', {
          textDocument: {
            uri: this.uri,
            languageId: LSP_LANGUAGE_IDS[this.language] || this.language,
            version: this.version,
            text: this.model.getValue()
          }
        });
        this.initialized = true;
        this.changePending = false;
        if (this.openTimer) clearTimeout(this.openTimer);
        this.setState('ready');
      } catch (error) {
        if (!this.disposed) {
          this.initialized = false;
          this.setState('error');
        }
      }
    }

    handleMessage(raw) {
      let message;
      try {
        message = JSON.parse(typeof raw === 'string' ? raw : String(raw));
      } catch (error) {
        return;
      }
      if (message.id !== undefined && this.pending.has(message.id)) {
        const pending = this.pending.get(message.id);
        this.pending.delete(message.id);
        clearTimeout(pending.timer);
        if (message.error) pending.reject(new Error(message.error.message || 'LSP error'));
        else pending.resolve(message.result);
        return;
      }
      if (message.id !== undefined && message.method) {
        // Server -> client request not handled by the gateway; acknowledge it.
        this.send({jsonrpc: '2.0', id: message.id, result: null});
      }
    }

    send(payload) {
      if (this.disposed || !this.ws || this.ws.readyState !== WebSocket.OPEN) return false;
      this.ws.send(JSON.stringify(payload));
      return true;
    }

    notify(method, params) {
      this.send({jsonrpc: '2.0', method, params});
    }

    request(method, params, timeoutMs = 5000) {
      return new Promise((resolve, reject) => {
        if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
          reject(new Error('LSP not connected'));
          return;
        }
        const id = this.nextId++;
        const timer = setTimeout(() => {
          this.pending.delete(id);
          reject(new Error('LSP request timeout'));
        }, timeoutMs);
        this.pending.set(id, {resolve, reject, timer});
        this.send({jsonrpc: '2.0', id, method, params});
      });
    }

    rejectAll(error) {
      for (const pending of this.pending.values()) {
        clearTimeout(pending.timer);
        pending.reject(error);
      }
      this.pending.clear();
    }

    scheduleChange() {
      if (!this.initialized || this.disposed) {
        this.changePending = true;
        return;
      }
      this.changePending = true;
      if (this.changeTimer) clearTimeout(this.changeTimer);
      this.changeTimer = setTimeout(() => this.flushChange(), 120);
    }

    flushChange() {
      if (this.changeTimer) {
        clearTimeout(this.changeTimer);
        this.changeTimer = null;
      }
      if (!this.changePending || !this.initialized || this.disposed) return;
      this.changePending = false;
      this.version++;
      this.notify('textDocument/didChange', {
        textDocument: {uri: this.uri, version: this.version},
        contentChanges: [{text: this.model.getValue()}]
      });
    }

    toMonacoSuggestion(item, position) {
      const monaco = this.monaco;
      const word = this.model.getWordUntilPosition(position);
      const fallbackRange = {
        startLineNumber: position.lineNumber,
        startColumn: word.startColumn,
        endLineNumber: position.lineNumber,
        endColumn: word.endColumn
      };
      const textEdit = item.textEdit;
      const range = textEdit && textEdit.range ? lspRangeToMonaco(textEdit.range) : fallbackRange;
      let insertText = textEdit && typeof textEdit.newText === 'string'
        ? textEdit.newText
        : (typeof item.insertText === 'string' ? item.insertText : (item.insertText && item.insertText.value) || item.label || '');
      const suggestion = {
        label: String(item.label || item.filterText || insertText).trim(),
        kind: monaco.languages.CompletionItemKind[
          LSP_KINDS[item.kind] || 'Text'
        ] ?? monaco.languages.CompletionItemKind.Text,
        insertText,
        range,
        detail: item.detail || (item.labelDetails && item.labelDetails.detail) || undefined,
        documentation: completionDocumentation(item.documentation),
        filterText: item.filterText || undefined,
        sortText: item.sortText || undefined
      };
      if (item.insertTextFormat === 2 && monaco.languages.CompletionItemInsertTextRule?.InsertAsSnippet !== undefined) {
        suggestion.insertTextRules = monaco.languages.CompletionItemInsertTextRule.InsertAsSnippet;
      }
      return suggestion;
    }

    async complete(model, position) {
      if (this.disposed || !this.initialized || model !== this.model) return {suggestions: []};
      try {
        this.flushChange();
        const response = await this.request('textDocument/completion', {
          textDocument: {uri: this.uri},
          position: {line: position.lineNumber - 1, character: position.column - 1},
          context: {triggerKind: 1}
        }, 5000);
        const items = Array.isArray(response) ? response : (response && Array.isArray(response.items) ? response.items : []);
        const suggestions = items.slice(0, 150)
          .map((item) => this.toMonacoSuggestion(item, position))
          .filter((item) => item.label && item.insertText !== undefined);
        return {suggestions, incomplete: Boolean(response && response.isIncomplete)};
      } catch (error) {
        return {suggestions: []};
      }
    }

    dispose() {
      if (this.disposed) return;
      this.disposed = true;
      this.initialized = false;
      if (this.openTimer) clearTimeout(this.openTimer);
      if (this.changeTimer) clearTimeout(this.changeTimer);
      this.rejectAll(new Error('LSP disposed'));
      try {
        if (this.ws) this.ws.close();
      } catch (error) {
        // ignore close errors
      }
    }
  }

  window.OjLsp = {
    connect(monaco, model, language, onState) {
      const session = new LspSession(monaco, model, language, onState);
      session.connect();
      return session;
    }
  };
})();
