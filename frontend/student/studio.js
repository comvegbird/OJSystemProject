'use strict';

// Load the local Python editor only on problem pages.
let editorReady;
let monacoLanguagesReady = false;

function loadEditor() {
  if (!editorReady) editorReady = new Promise((resolve, reject) => {
    const script = element('script', {src: '/ui/monaco/vs/loader.js'});
    script.onerror = reject;
    script.onload = () => {
      window.require.config({paths: {vs: '/ui/monaco/vs'}});
      window.require(['vs/editor/editor.main'], () => resolve(window.monaco), reject);
    };
    document.head.append(script);
  });
  return editorReady;
}

function configureMonaco(monaco) {
  if (monacoLanguagesReady) return;
  monacoLanguagesReady = true;
  const hints = CODE_HINTS.python || [];
  monaco.languages.registerCompletionItemProvider('python', {
    triggerCharacters: ['.', '#', '(', '[', ' ', '_'],
    provideCompletionItems(model, position) {
      const word = model.getWordUntilPosition(position);
      const range = {
        startLineNumber: position.lineNumber, endLineNumber: position.lineNumber,
        startColumn: word.startColumn, endColumn: word.endColumn
      };
      return {
        suggestions: hints.map(item => ({
          label: item.label,
          kind: monaco.languages.CompletionItemKind[item.kind] ?? monaco.languages.CompletionItemKind.Text,
          insertText: item.insert,
          detail: item.detail,
          documentation: item.detail,
          range
        }))
      };
    }
  });
}

function studioEditor(input, form, signal, saveDraft) {
  const fallback = codeEditor(input, 'python');
  const host = element('div', {class: 'studio-code', hidden: ''});
  const shell = element('div', {class: 'studio-shell'}, fallback, host);
  let activeMonaco = null;

  loadEditor().then(async monaco => {
    configureMonaco(monaco);
    // A cached Monaco can resolve before render() attaches the next problem page.
    if (!shell.isConnected) await new Promise(requestAnimationFrame);
    if (signal.aborted || !shell.isConnected) return;
    const wasFocused = input === document.activeElement;
    const caretOffset = input.selectionStart ?? input.value.length;
    // Resolve the same palette as the submission viewer and mobile editor.
    const theme = () => {
      const dark = document.documentElement.dataset.theme === 'dark';
      const name = dark ? 'oj-night' : 'oj-day';
      const styles = getComputedStyle(document.documentElement);
      const color = key => styles.getPropertyValue('--' + key).trim();
      monaco.editor.defineTheme(name, {
        base: dark ? 'vs-dark' : 'vs', inherit: true,
        rules: ['keyword', 'string', 'number', 'comment'].map(token => ({
          token, foreground: color('py-' + token).slice(1)
        })),
        colors: {
          'editor.background': color('code-background'), 'editor.foreground': color('code-ink'),
          'editorGutter.background': color('code-background'), 'editorLineNumber.foreground': color('code-gutter'),
          'editor.lineHighlightBackground': color('inset-bg'), 'editor.lineHighlightBorder': color('inset-bg'),
          'editor.selectionBackground': color('code-selection'), 'editorCursor.foreground': color('accent')
        }
      });
      return name;
    };
    host.hidden = false;
    const editor = monaco.editor.create(host, {
      value: input.value, language: 'python', theme: theme(), ariaLabel: 'Python 源代码',
      automaticLayout: true, minimap: {enabled: false}, fontSize: 15, lineHeight: 24,
      fontFamily: getComputedStyle(input).fontFamily, padding: {top: 14},
      scrollBeyondLastLine: false, lineNumbersMinChars: 3, tabSize: 4, insertSpaces: true,
      overviewRulerLanes: 0, renderLineHighlight: 'line', fixedOverflowWidgets: true,
      quickSuggestions: {other: true, comments: false, strings: false},
      suggestOnTriggerCharacters: true, acceptSuggestionOnEnter: 'on',
      snippetSuggestions: 'inline', tabCompletion: 'on', parameterHints: {enabled: true}
    });
    activeMonaco = editor;
    const model = editor.getModel();
    fallback.remove();
    if (wasFocused) {
      editor.setPosition(model.getPositionAt(Math.min(caretOffset, model.getValueLength())));
      editor.focus();
    }
    const observer = new MutationObserver(() => monaco.editor.setTheme(theme()));
    observer.observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme']});
    editor.onDidChangeModelContent(() => {
      input.value = editor.getValue();
      saveDraft();
    });
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => form.requestSubmit());
    editor.addCommand(monaco.KeyMod.Alt | monaco.KeyCode.KeyH,
      () => editor.trigger('code-hint', 'editor.action.triggerSuggest', {}));
    signal.addEventListener('abort', () => {
      activeMonaco = null;
      observer.disconnect();
      editor.dispose();
      model.dispose();
    }, {once: true});
  }).catch(() => { host.hidden = true; });
  return shell;
}

function splitGrip() {
  const grip = element('div', {class: 'split-grip', role: 'separator', tabindex: 0,
    'aria-label': '调整题面宽度', 'aria-orientation': 'vertical', 'aria-valuemin': 32,
    'aria-valuemax': 62, 'aria-valuenow': 43});
  function resize(value) {
    const width = Math.max(32, Math.min(62, Math.round(value)));
    grip.parentElement.style.setProperty('--split', width + '%');
    grip.setAttribute('aria-valuenow', width);
  }
  grip.onpointerdown = event => grip.setPointerCapture(event.pointerId);
  grip.onpointermove = event => {
    if (!grip.hasPointerCapture(event.pointerId)) return;
    const box = grip.parentElement.getBoundingClientRect();
    resize(100 * (event.clientX - box.left) / box.width);
  };
  grip.ondblclick = () => resize(43);
  grip.onkeydown = event => {
    if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
    event.preventDefault();
    resize(Number(grip.getAttribute('aria-valuenow')) + (event.key === 'ArrowLeft' ? -2 : 2));
  };
  return grip;
}

document.addEventListener('DOMContentLoaded', () => {
  const fold = byId('fold-nav');
  const quick = byId('quick-open');
  const nav = byId('navigation');
  const entries = [...nav.querySelectorAll('a')];
  for (const item of entries) item.title = item.textContent;
  quick.title = '快速前往 (Ctrl + K)';
  byId('theme-toggle').title = '切换明暗主题';
  const dialog = element('dialog', {class: 'jump', 'aria-label': '快速前往'});
  const search = element('input', {type: 'search', placeholder: '搜索页面或输入题目关键词', 'aria-label': '快速前往'});
  const list = element('div', {});
  dialog.append(search, list);
  document.body.append(dialog);
  function update() {
    const term = search.value.trim();
    const items = entries.filter(a => a.textContent.includes(term)).map(a => link(a.textContent, a.hash));
    if (term) items.push(link('搜索题库 · ' + term, route('problems', {keyword: term})));
    list.replaceChildren(...items);
  }
  search.oninput = update;
  search.onkeydown = e => {
    if (e.key === 'Enter' && !e.isComposing) list.firstElementChild?.click();
  };
  dialog.onclick = e => { if (e.target === dialog || e.target.closest('a')) dialog.close(); };
  quick.onclick = () => {
    search.value = '';
    update();
    dialog.showModal();
    search.focus();
  };
  document.addEventListener('keydown', e => {
    if (nav.hidden || e.isComposing) return;
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      if (dialog.open) dialog.close(); else quick.click();
    } else if (e.key === '/' && !dialog.open && !e.ctrlKey && !e.metaKey &&
        !e.target.closest('input,textarea,select,[contenteditable]')) {
      const field = workspace.querySelector('.bank input[name=keyword]');
      if (field) { e.preventDefault(); field.select(); }
    }
  });
  function sync() {
    const compact = !nav.hidden && (workspace.querySelector('.workspace-grid') ?
      !document.body.classList.contains('expanded-solve') : document.body.classList.contains('folded'));
    document.body.classList.toggle('compact', compact);
    fold.hidden = quick.hidden = nav.hidden;
    fold.textContent = fold.title = compact ? '展开导航' : '收起导航';
    fold.setAttribute('aria-expanded', String(!compact));
    if (nav.hidden) dialog.close();
  }
  fold.onclick = () => {
    document.body.classList.toggle(workspace.querySelector('.workspace-grid') ? 'expanded-solve' : 'folded');
    sync();
  };
  const watcher = new MutationObserver(sync);
  watcher.observe(workspace, {childList: true});
  watcher.observe(nav, {attributes: true, attributeFilter: ['hidden']});
  sync();
});
