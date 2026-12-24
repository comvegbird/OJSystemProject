'use strict';

// Load the local Monaco editor only on desktop problem pages.
let editorReady;
let monacoLanguagesReady = false;

function loadEditor() {
  if (!editorReady) editorReady = new Promise((resolve, reject) => {
    const script = element('script', {src: '/ui/monaco/vs/loader.js'});
    script.onerror = (err) => { editorReady = null; reject(err); };
    script.onload = () => {
      window.require.config({paths: {vs: '/ui/monaco/vs'}});
      window.require(['vs/editor/editor.main'], () => resolve(window.monaco), (err) => { editorReady = null; reject(err); });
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
        [/^\s*#\s*\w+/, 'keyword'],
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
        [/'(?:\\.|[^\\'\n])'/, 'string'],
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
  registerMonacoLanguage(monaco, LANGUAGE_META.c.monaco, {keywords: cKeywords, types: cTypes, builtins: cBuiltins});
  registerMonacoLanguage(monaco, LANGUAGE_META.cpp.monaco, {keywords: cKeywords, types: cTypes, builtins: cBuiltins});
  registerMonacoLanguage(monaco, LANGUAGE_META.java.monaco, {keywords: javaKeywords, types: javaTypes, builtins: javaBuiltins});

  for (const meta of SUPPORTED_LANGUAGES) {
    const hints = CODE_HINTS[meta.id] || [];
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

  shell.setLanguage = (next) => {
    currentLanguage = normalizeLanguage(next);
    if (typeof fallback.setLanguage === 'function') fallback.setLanguage(currentLanguage);
    if (activeMonaco) {
      monaco.editor.setModelLanguage(activeMonaco.getModel(), languageMeta(currentLanguage).monaco);
    }
  };
  shell.setValue = (value) => {
    const nextValue = value ?? '';
    input.value = nextValue;
    if (activeMonaco && activeMonaco.getValue() !== nextValue) {
      activeMonaco.setValue(nextValue);
    } else if (typeof fallback.setLanguage === 'function') {
      input.dispatchEvent(new Event('input'));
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
  if (window.matchMedia && !window.matchMedia('(min-width: 781px)').matches) {
    return shell;
  }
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
        rules: [
          ...['keyword', 'string', 'number', 'comment'].map(token => ({
            token, foreground: color('py-' + token).slice(1)
          })),
          {token: 'type', foreground: color('py-builtin').slice(1)},
          {token: 'type.identifier', foreground: color('py-builtin').slice(1)}
        ],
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
  quick.title = '快速前往';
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
      if (dialog.open) dialog.close();
      else quick.click();
      return;
    }
    if (e.key === '/' && !dialog.open && !e.ctrlKey && !e.metaKey &&
        !e.target.closest('input,textarea,select,[contenteditable]')) {
      const field = workspace.querySelector('.bank input[name=keyword]');
      if (field) { e.preventDefault(); field.select(); }
    }
  });
  function sync() {
    const isSolveRoute = location.hash.startsWith('#problem/') || Boolean(workspace.querySelector('.workspace-grid'));
    const compact = !nav.hidden && (isSolveRoute ?
      !document.body.classList.contains('expanded-solve') : document.body.classList.contains('folded'));
    document.body.classList.toggle('compact', compact);
    fold.hidden = quick.hidden = nav.hidden;
    fold.textContent = fold.title = compact ? '展开导航' : '收起导航';
    fold.setAttribute('aria-expanded', String(!compact));
    if (nav.hidden) dialog.close();
  }
  fold.onclick = () => {
    const isSolveRoute = location.hash.startsWith('#problem/') || Boolean(workspace.querySelector('.workspace-grid'));
    document.body.classList.toggle(isSolveRoute ? 'expanded-solve' : 'folded');
    sync();
  };
  window.addEventListener('hashchange', sync);
  const watcher = new MutationObserver(sync);
  watcher.observe(workspace, {childList: true});
  watcher.observe(nav, {attributes: true, attributeFilter: ['hidden']});
  sync();
});
