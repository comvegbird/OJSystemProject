'use strict';

// Load the local Monaco editor only on desktop problem pages.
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

function registerMonacoLanguage(monaco, id, spec) {
  monaco.languages.register({id});
  monaco.languages.setLanguageConfiguration(id, {
    comments: {lineComment: '//', blockComment: ['/*', '*/']},
    brackets: [['{', '}'], ['[', ']'], ['(', ')']],
    autoClosingPairs: [
      {open: '{', close: '}'}, {open: '[', close: ']'}, {open: '(', close: ')'},
      {open: '"', close: '"'}, {open: "'", close: "'"}
    ],
    surroundingPairs: [
      {open: '{', close: '}'}, {open: '[', close: ']'}, {open: '(', close: ')'},
      {open: '"', close: '"'}, {open: "'", close: "'"}
    ]
  });
  monaco.languages.setMonarchTokensProvider(id, {
    defaultToken: '',
    tokenPostfix: '.oj',
    keywords: spec.keywords,
    typeKeywords: spec.types,
    builtins: spec.builtins,
    symbols: /[=><!~?:&|+\-*\/\^%]+/,
    tokenizer: {
      root: [
        [/[a-zA-Z_$][\w$]*/, {cases: {'@keywords': 'keyword', '@typeKeywords': 'type', '@builtins': 'type.identifier', '@default': 'identifier'}}],
        [/[{}()\[\]]/, '@brackets'],
        [/@symbols/, 'operator'],
        [/\d*\.\d+([eE][\-+]?\d+)?[fFdD]?/, 'number.float'],
        [/0[xX][0-9a-fA-F]+[lL]?/, 'number.hex'],
        [/\d+[lL]?/, 'number'],
        [/[;,.]/, 'delimiter'],
        [/[ \t\r\n]+/, 'white'],
        [/\/\*/, 'comment', '@comment'],
        [/\/\/.*$/, 'comment'],
        [/"/, {token: 'string.quote', bracket: '@open', next: '@string'}],
        [/'[^\\']'/, 'string'],
        [/'/, 'string.invalid']
      ],
      comment: [
        [/[^\/*]+/, 'comment'],
        [/\/\*/, 'comment', '@push'],
        [/\\*\//, 'comment', '@pop'],
        [/[\/*]/, 'comment']
      ],
      string: [
        [/[^\\"]+/, 'string'],
        [/\\./, 'string.escape'],
        [/"/, {token: 'string.quote', bracket: '@close', next: '@pop'}]
      ]
    }
  });
}

function configureMonaco(monaco) {
  if (monacoLanguagesReady) return;
  monacoLanguagesReady = true;
  const cKeywords = 'auto break case char const continue default do double else enum extern float for goto if inline int long register restrict return short signed sizeof static struct switch typedef union unsigned void volatile while _Bool class namespace public private protected template typename virtual friend operator new delete using try catch throw const_cast dynamic_cast reinterpret_cast static_cast explicit export mutable this true false nullptr constexpr decltype noexcept bool wchar_t char16_t char32_t final override'.split(' ');
  const cTypes = 'char double float int long short signed unsigned void bool size_t string'.split(' ');
  const cBuiltins = 'std printf scanf cout cin endl malloc free main NULL vector map set unordered_map unordered_set queue stack deque pair iostream'.split(' ');
  const javaKeywords = 'abstract assert boolean break byte case catch char class const continue default do double else enum extends final finally float for goto if implements import instanceof int interface long native new package private protected public return short static strictfp super switch synchronized this throw throws transient try void volatile while true false null var record sealed permits yield'.split(' ');
  const javaTypes = 'boolean byte char double float int long short void String'.split(' ');
  const javaBuiltins = 'System Scanner Math Integer Long Double Float Boolean Character ArrayList HashMap HashSet List Map Set Arrays Collections BufferedReader InputStreamReader StringBuilder Objects main'.split(' ');
  registerMonacoLanguage(monaco, 'c', {keywords: cKeywords, types: cTypes, builtins: cBuiltins});
  registerMonacoLanguage(monaco, 'cpp', {keywords: cKeywords, types: cTypes, builtins: cBuiltins});
  registerMonacoLanguage(monaco, 'java', {keywords: javaKeywords, types: javaTypes, builtins: javaBuiltins});

  for (const meta of SUPPORTED_LANGUAGES) {
    const hints = CODE_HINTS[meta.monaco] || [];
    monaco.languages.registerCompletionItemProvider(meta.monaco, {
      triggerCharacters: ['.', '#', '<', ':', ' ', '_'],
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
}

function studioEditor(input, form, signal, saveDraft, initialLanguage = 'python') {
  const startLanguage = normalizeLanguage(initialLanguage);
  const fallback = codeEditor(input, startLanguage);
  const host = element('div', {class: 'studio-code', hidden: ''});
  const shell = element('div', {class: 'studio-shell'}, fallback, host);
  let currentLanguage = startLanguage;
  let activeMonaco = null;

  const fallbackSuggest = element('div', {class: 'code-suggest', role: 'listbox', hidden: ''});
  fallback.append(fallbackSuggest);
  let fallbackItems = [];
  let fallbackIndex = 0;
  let fallbackStart = -1;
  let fallbackEnd = -1;
  let suppressFallback = false;
  function hideFallbackSuggest() {
    fallbackSuggest.hidden = true;
    fallbackItems = [];
    fallbackIndex = 0;
  }
  function drawFallbackSuggest() {
    fallbackSuggest.replaceChildren(...fallbackItems.map((item, index) =>
      element('button', {type: 'button', class: 'code-suggest-item' + (index === fallbackIndex ? ' active' : ''),
        role: 'option', 'aria-selected': String(index === fallbackIndex), 'data-index': index},
        element('strong', {}, item.label), item.detail ? element('small', {}, item.detail) : null)));
    for (const button of fallbackSuggest.querySelectorAll('button')) {
      button.addEventListener('mousedown', event => event.preventDefault());
      button.addEventListener('click', () => insertFallbackSuggest(fallbackItems[Number(button.dataset.index)]));
    }
    fallbackSuggest.hidden = fallbackItems.length === 0;
  }
  function insertFallbackSuggest(item) {
    if (!item) return;
    suppressFallback = true;
    replaceRange(input, fallbackStart, fallbackEnd, item.insert);
    const caret = fallbackStart + item.insert.length;
    try { input.setSelectionRange(caret, caret); } catch { /* ignore */ }
    suppressFallback = false;
    hideFallbackSuggest();
    input.focus();
  }
  function updateFallbackSuggest() {
    if (activeMonaco || suppressFallback) return;
    if (input.selectionStart !== input.selectionEnd) return hideFallbackSuggest();
    const value = input.value;
    const caret = input.selectionStart ?? value.length;
    const match = value.slice(0, caret).match(/[A-Za-z_$#][\w$#]*$/);
    if (!match) return hideFallbackSuggest();
    const token = match[0].toLowerCase();
    fallbackItems = (CODE_HINTS[currentLanguage] || []).filter(item =>
      item.label.toLowerCase().includes(token) || item.insert.toLowerCase().startsWith(token) ||
      (item.detail || '').toLowerCase().includes(token)).slice(0, 6);
    fallbackStart = caret - match[0].length;
    fallbackEnd = caret;
    fallbackIndex = 0;
    if (!fallbackItems.length) return hideFallbackSuggest();
    drawFallbackSuggest();
  }
  input.addEventListener('input', updateFallbackSuggest);
  input.addEventListener('click', updateFallbackSuggest);
  input.addEventListener('keydown', event => {
    if (fallbackSuggest.hidden || event.isComposing) return;
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      event.stopPropagation();
      fallbackIndex = (fallbackIndex + (event.key === 'ArrowDown' ? 1 : -1) + fallbackItems.length) % fallbackItems.length;
      drawFallbackSuggest();
    } else if (event.key === 'Tab' || event.key === 'Enter') {
      event.preventDefault();
      event.stopPropagation();
      insertFallbackSuggest(fallbackItems[fallbackIndex]);
    } else if (event.key === 'Escape') {
      event.preventDefault();
      event.stopPropagation();
      hideFallbackSuggest();
    }
  }, true);

  shell.setLanguage = (next) => {
    currentLanguage = normalizeLanguage(next);
    hideFallbackSuggest();
    if (typeof fallback.setLanguage === 'function') fallback.setLanguage(currentLanguage);
    if (activeMonaco) {
      monaco.editor.setModelLanguage(activeMonaco.getModel(), languageMeta(currentLanguage).monaco);
    }
  };
  shell.focusEditor = () => {
    if (activeMonaco) activeMonaco.focus();
    else input.focus();
  };
  shell.triggerSuggest = () => {
    if (activeMonaco) {
      activeMonaco.focus();
      activeMonaco.trigger('code-hint', 'editor.action.triggerSuggest', {});
    }
  };
  shell.insertText = (text) => {
    if (activeMonaco) {
      activeMonaco.focus();
      const selection = activeMonaco.getSelection();
      activeMonaco.executeEdits('code-hint', [{range: selection, text, forceMoveMarkers: true}]);
      activeMonaco.focus();
      input.value = activeMonaco.getValue();
      saveDraft();
      return;
    }
    const start = input.selectionStart ?? input.value.length;
    const end = input.selectionEnd ?? input.value.length;
    replaceRange(input, start, end, text);
    input.focus();
    const caret = start + text.length;
    try { input.setSelectionRange(caret, caret); } catch { /* ignore */ }
    saveDraft();
  };

  if (!matchMedia('(min-width: 781px)').matches) return shell;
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
    const meta = languageMeta(currentLanguage);
    const editor = monaco.editor.create(host, {
      value: input.value, language: meta.monaco, theme: theme(), ariaLabel: meta.label + ' 源代码',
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
    hideFallbackSuggest();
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
