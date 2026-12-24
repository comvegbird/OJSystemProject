const LANGUAGE_META = {
  python: {id: 'python', label: 'Python', filename: 'main.py', monaco: 'python'},
  c: {id: 'c', label: 'C', filename: 'main.c', monaco: 'oj-c'},
  cpp: {id: 'cpp', label: 'C++', filename: 'main.cpp', monaco: 'oj-cpp'},
  java: {id: 'java', label: 'Java', filename: 'Main.java', monaco: 'oj-java'}
};
const SUPPORTED_LANGUAGES = Object.values(LANGUAGE_META);
const LANGUAGE_ALIASES = {
  python: 'python', python3: 'python', py: 'python',
  c: 'c', gcc: 'c',
  cpp: 'cpp', 'c++': 'cpp', cxx: 'cpp', 'g++': 'cpp',
  java: 'java'
};
function languageId(language) {
  return LANGUAGE_ALIASES[String(language ?? '').trim().toLowerCase()] || null;
}
function normalizeLanguage(language) {
  return languageId(language) || 'python';
}
function languageMeta(language) {
  return LANGUAGE_META[normalizeLanguage(language)];
}
function languageLabel(language) {
  return LANGUAGE_META[languageId(language)]?.label || String(language ?? '未知语言');
}

const pythonTokens = /(?<comment>#[^\n]*)|(?<string>\b(?:[rRuUbBfF]|[fF][rR]|[rR][fF])?(?:"""(?:\\[\s\S]|(?!""")[\s\S])*(?:"""|$)|'''(?:\\[\s\S]|(?!''')[\s\S])*(?:'''|$))|(?:\b(?:[rRuUbBfF]|[fF][rR]|[rR][fF]))?(?:"(?:\\[^\n]|[^"\\\n])*"?|'(?:\\[^\n]|[^'\\\n])*'?))|(?<keyword>\b(?:and|as|assert|async|await|break|class|continue|def|del|elif|else|except|False|finally|for|from|global|if|import|in|is|lambda|None|nonlocal|not|or|pass|raise|return|True|try|while|with|yield)\b)|(?<builtin>\b(?:abs|all|any|bool|dict|enumerate|float|input|int|len|list|map|max|min|print|range|reversed|set|sorted|str|sum|tuple|zip)\b)|(?<number>\b(?:0[xX][\da-fA-F_]+|0[bB][01_]+|0[oO][0-7_]+|\d[\d_]*(?:\.[\d_]*)?(?:[eE][+-]?[\d_]+)?j?)\b)/g;

const cFamilyKeywords = 'auto|break|case|char|const|continue|default|do|double|else|enum|extern|float|for|goto|if|inline|int|long|register|restrict|return|short|signed|sizeof|static|struct|switch|typedef|union|unsigned|void|volatile|while|_Bool|class|namespace|public|private|protected|template|typename|virtual|friend|operator|new|delete|using|try|catch|throw|const_cast|dynamic_cast|reinterpret_cast|static_cast|explicit|export|mutable|this|true|false|nullptr|constexpr|decltype|noexcept|bool|wchar_t|char16_t|char32_t|final|override';
const cFamilyBuiltins = 'std|string|vector|map|set|unordered_map|unordered_set|queue|stack|deque|pair|iostream|printf|scanf|cout|cin|endl|malloc|free|main|NULL';
const cFamilyTokens = new RegExp(
  '(?<comment>\\/\\/[^\\n]*|\\/\\*[\\s\\S]*?\\*\\/)' +
  '|(?<string>"(?:\\\\[\\s\\S]|[^"\\\\])*"?|\'(?:\\\\[\\s\\S]|[^\'\\\\])*\')' +
  '|(?<keyword>\\b(?:' + cFamilyKeywords + ')\\b)' +
  '|(?<builtin>(?:^\\s*#\\s*[A-Za-z_]+\\b)|(?:\\b(?:' + cFamilyBuiltins + ')\\b))' +
  '|(?<number>\\b(?:0[xX][\\da-fA-F_]+|0[bB][01_]+|0[oO][0-7_]+|\\d[\\d_]*(?:\\.[\\d_]*)?(?:[eE][+-]?[\\d_]+)?[fFlLuU]*)\\b)',
  'gm'
);
const cppTokens = cFamilyTokens;

const javaKeywords = 'abstract|assert|boolean|break|byte|case|catch|char|class|const|continue|default|do|double|else|enum|extends|final|finally|float|for|goto|if|implements|import|instanceof|int|interface|long|native|new|package|private|protected|public|return|short|static|strictfp|super|switch|synchronized|this|throw|throws|transient|try|void|volatile|while|true|false|null|var|record|sealed|permits|yield';
const javaBuiltins = 'String|System|Scanner|Math|Integer|Long|Double|Float|Boolean|Character|ArrayList|HashMap|HashSet|List|Map|Set|Arrays|Collections|BufferedReader|InputStreamReader|StringBuilder|Objects|main';
const javaTokens = new RegExp(
  '(?<comment>\\/\\/[^\\n]*|\\/\\*[\\s\\S]*?\\*\\/)' +
  '|(?<string>"(?:\\\\[\\s\\S]|[^"\\\\])*"?|\'(?:\\\\[\\s\\S]|[^\'\\\\])*\')' +
  '|(?<keyword>\\b(?:' + javaKeywords + ')\\b)' +
  '|(?<builtin>\\b(?:' + javaBuiltins + ')\\b)' +
  '|(?<number>\\b(?:0[xX][\\da-fA-F_]+|0[bB][01_]+|0[oO][0-7_]+|\\d[\\d_]*(?:\\.[\\d_]*)?(?:[eE][+-]?[\\d_]+)?[fFdDlL]?)\\b)',
  'g'
);

const CODE_HINTS = {
  python: [
    {label: '基础模板', detail: '读取 stdin 的 Python 模板', kind: 'Snippet', insert: 'import sys\n\ndef main():\n    data = sys.stdin.read().split()\n    \n\nif __name__ == "__main__":\n    main()\n'},
    {label: 'input()', detail: '读取一行输入', kind: 'Function', insert: 'input()'},
    {label: 'map(int, input().split())', detail: '读取一行整数', kind: 'Function', insert: 'map(int, input().split())'},
    {label: 'print()', detail: '输出结果', kind: 'Function', insert: 'print()'},
    {label: 'for range', detail: '循环 n 次', kind: 'Snippet', insert: 'for i in range(n):\n    '},
    {label: 'if __name__', detail: '程序入口', kind: 'Snippet', insert: 'if __name__ == "__main__":\n    '},
    {label: 'def 函数', detail: '定义函数', kind: 'Snippet', insert: 'def solve():\n    '},
    {label: 'sys.stdin.read()', detail: '一次读取全部输入', kind: 'Function', insert: 'sys.stdin.read().split()'}
  ],
  c: [
    {label: '基础模板', detail: 'A+B 输入输出模板', kind: 'Snippet', insert: '#include <stdio.h>\n\nint main() {\n    long long a, b;\n    scanf("%lld %lld", &a, &b);\n    printf("%lld\\n", a + b);\n    return 0;\n}\n'},
    {label: '#include <stdio.h>', detail: '标准输入输出头文件', kind: 'Module', insert: '#include <stdio.h>\n'},
    {label: 'int main()', detail: '主函数', kind: 'Snippet', insert: 'int main() {\n    \n    return 0;\n}\n'},
    {label: 'printf', detail: '格式化输出', kind: 'Function', insert: 'printf("%lld\\n", x);'},
    {label: 'scanf', detail: '格式化输入', kind: 'Function', insert: 'scanf("%lld", &x);'},
    {label: 'for 循环', detail: '计数循环', kind: 'Snippet', insert: 'for (int i = 0; i < n; i++) {\n    \n}'},
    {label: 'while 循环', detail: '条件循环', kind: 'Snippet', insert: 'while (condition) {\n    \n}'},
    {label: '数组', detail: '声明整型数组', kind: 'Snippet', insert: 'int a[100005];'}
  ],
  cpp: [
    {label: '基础模板', detail: '万能头 + 快速 IO', kind: 'Snippet', insert: '#include <bits/stdc++.h>\nusing namespace std;\n\nint main() {\n    ios::sync_with_stdio(false);\n    cin.tie(nullptr);\n    \n    return 0;\n}\n'},
    {label: '#include <bits/stdc++.h>', detail: '常用头文件集合', kind: 'Module', insert: '#include <bits/stdc++.h>\n'},
    {label: 'int main()', detail: '主函数', kind: 'Snippet', insert: 'int main() {\n    \n    return 0;\n}\n'},
    {label: 'cin', detail: '标准输入', kind: 'Function', insert: 'cin >> x;'},
    {label: 'cout', detail: '标准输出', kind: 'Function', insert: "cout << x << '\\n';"},
    {label: 'for 循环', detail: '计数循环', kind: 'Snippet', insert: 'for (int i = 0; i < n; ++i) {\n    \n}'},
    {label: 'vector<int>', detail: '动态数组', kind: 'Class', insert: 'vector<int> a(n);'},
    {label: 'sort', detail: '排序', kind: 'Function', insert: 'sort(a.begin(), a.end());'},
    {label: 'unordered_map', detail: '哈希表', kind: 'Class', insert: 'unordered_map<int, int> cnt;'}
  ],
  java: [
    {label: '基础模板', detail: 'Main 类 + Scanner 模板', kind: 'Snippet', insert: 'import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        \n    }\n}\n'},
    {label: 'import java.util.*;', detail: '常用工具类', kind: 'Module', insert: 'import java.util.*;\n'},
    {label: 'public class Main', detail: '主类（文件名须为 Main.java）', kind: 'Snippet', insert: 'public class Main {\n    public static void main(String[] args) {\n        \n    }\n}\n'},
    {label: 'Scanner', detail: '读取输入', kind: 'Class', insert: 'Scanner sc = new Scanner(System.in);'},
    {label: 'System.out.println', detail: '输出一行', kind: 'Function', insert: 'System.out.println();'},
    {label: 'for 循环', detail: '计数循环', kind: 'Snippet', insert: 'for (int i = 0; i < n; i++) {\n    \n}'},
    {label: 'int[] 数组', detail: '声明整型数组', kind: 'Snippet', insert: 'int[] a = new int[n];'},
    {label: 'Arrays.sort', detail: '数组排序', kind: 'Function', insert: 'Arrays.sort(a);'},
    {label: 'long sum', detail: '长整型变量', kind: 'Snippet', insert: 'long sum = 0;'}
  ]
};

function highlightCode(source, language) {
  const fragment = document.createDocumentFragment();
  const id = languageId(language);
  const tokens = id === 'python' ? pythonTokens : id === 'c' || id === 'cpp' ? cppTokens : id === 'java' ? javaTokens : null;
  if (!tokens || source.length > 60_000) {
    fragment.append(source);
    return fragment;
  }
  tokens.lastIndex = 0;
  let from = 0;
  for (const match of source.matchAll(tokens)) {
    fragment.append(source.slice(from, match.index));
    const token = document.createElement('span');
    token.className = 'py-' + Object.keys(match.groups).find(group => match.groups[group] !== undefined);
    token.textContent = match[0];
    fragment.append(token);
    from = match.index + match[0].length;
  }
  fragment.append(source.slice(from));
  return fragment;
}

function codeBlock(source, language) {
  const block = document.createElement('pre');
  block.className = 'code-block';
  block.tabIndex = 0;
  const code = document.createElement('code');
  code.append(highlightCode(source, language));
  block.append(code);
  return block;
}

const INDENT = '    ';

function replaceRange(input, start, end, text) {
  const before = input.value;
  input.setSelectionRange(start, end);
  // insertText keeps the native undo stack; some engines report success without applying an empty insertion.
  if (document.execCommand('insertText', false, text) && input.value !== before) return;
  input.setRangeText(text, start, end, 'end');
  // setRangeText does not fire input, so highlighting and draft saving would drift.
  input.dispatchEvent(new Event('input', {bubbles: true}));
}

function indentSelection(input, outdent) {
  const {selectionStart, selectionEnd, value} = input;
  const start = value.lastIndexOf('\n', selectionStart - 1) + 1;
  if (selectionStart === selectionEnd) {
    if (!outdent) return replaceRange(input, selectionStart, selectionEnd, INDENT);
    const lineEnd = value.indexOf('\n', start);
    const line = value.slice(start, lineEnd === -1 ? value.length : lineEnd);
    const removed = line.length - line.replace(/^ {1,4}|\t/, '').length;
    if (!removed) return;
    replaceRange(input, start, start + removed, '');
    const caret = Math.max(start, selectionStart - removed);
    input.setSelectionRange(caret, caret);
    return;
  }
  const lines = value.slice(start, selectionEnd).split('\n');
  const text = lines.map((line) => outdent ? line.replace(/^ {1,4}|\t/, '') : line ? INDENT + line : line).join('\n');
  replaceRange(input, start, selectionEnd, text);
  input.setSelectionRange(start, start + text.length);
}

function codeEditor(input, language) {
  const wrapper = document.createElement('div');
  wrapper.className = 'code-editor';
  let currentLanguage = normalizeLanguage(language);
  const preview = codeBlock('', currentLanguage);
  preview.className = 'editor-preview';
  preview.removeAttribute('tabindex');
  preview.setAttribute('aria-hidden', 'true');
  const code = preview.firstElementChild;
  input.wrap = 'off';
  const syncScroll = () => {
    preview.style.transform = `translate(${-input.scrollLeft}px, ${-input.scrollTop}px)`;
  };
  const syncSource = () => {
    code.replaceChildren(highlightCode(input.value + '\n', currentLanguage));
    syncScroll();
  };
  wrapper.setLanguage = (next) => {
    currentLanguage = normalizeLanguage(next);
    syncSource();
  };
  syncSource();
  let frame = 0;
  input.addEventListener('input', () => {
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      syncSource();
    });
  });
  input.addEventListener('scroll', syncScroll, {passive: true});
  input.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
      // Tab is captured for indenting, so Escape is the way out for keyboard users.
      input.blur();
      return;
    }
    if (event.key !== 'Tab' || event.ctrlKey || event.metaKey || event.altKey) return;
    event.preventDefault();
    indentSelection(input, event.shiftKey);
  });
  wrapper.append(preview, input);
  return wrapper;
}

async function copyText(source) {
  if (navigator.clipboard?.writeText) return navigator.clipboard.writeText(source);
  const area = document.createElement('textarea');
  area.value = source;
  area.setAttribute('readonly', '');
  area.style.position = 'fixed';
  area.style.opacity = '0';
  document.body.append(area);
  area.select();
  const copied = document.execCommand('copy');
  area.remove();
  if (!copied) throw new Error('copy failed');
}

function codeWithCopy(block, label = '复制代码') {
  const wrapper = document.createElement('div');
  wrapper.className = 'code-copy';
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'copy-button';
  button.textContent = label;
  button.addEventListener('click', async () => {
    try {
      await copyText(block.dataset.rawCode ?? block.textContent);
      button.textContent = '已复制';
    } catch {
      button.textContent = '复制失败，请手动选择';
    }
    setTimeout(() => { button.textContent = label; }, 1600);
  });
  wrapper.append(block, button);
  return wrapper;
}

function diffCodeLines(before, after) {
  const a = before.replace(/\r\n/g, '\n').split('\n');
  const b = after.replace(/\r\n/g, '\n').split('\n');
  const left = [];
  const right = [];
  let removed = [];
  let added = [];
  const flush = () => {
    for (let index = 0; index < Math.max(removed.length, added.length); index++) {
      append(removed[index] ?? null, added[index] ?? null, true);
    }
    removed = [];
    added = [];
  };
  const append = (i, j, changed = false) => {
    left.push(i === null ? null : {line: i + 1, text: a[i], change: changed ? 'removed' : ''});
    right.push(j === null ? null : {line: j + 1, text: b[j], change: changed ? 'added' : ''});
  };
  const add = (i, j) => {
    if (i === null) added.push(j);
    else if (j === null) removed.push(i);
    else {
      if (removed.length || added.length) flush();
      append(i, j);
    }
  };
  let start = 0;
  while (start < Math.min(a.length, b.length) && a[start] === b[start]) {
    add(start, start);
    start++;
  }
  let endA = a.length;
  let endB = b.length;
  while (endA > start && endB > start && a[endA - 1] === b[endB - 1]) {
    endA--;
    endB--;
  }
  const rows = endA - start;
  const columns = endB - start;
  const width = columns + 1;
  const gridSize = (rows + 1) * width;
  let i = 0;
  let j = 0;
  if (gridSize <= 250_000 && rows && columns) {
    const grid = new Uint32Array(gridSize);
    for (let row = rows - 1; row >= 0; row--) {
      for (let col = columns - 1; col >= 0; col--) {
        const offset = row * width + col;
        grid[offset] = a[start + row] === b[start + col] ? 1 + grid[offset + width + 1] :
          Math.max(grid[offset + width], grid[offset + 1]);
      }
    }
    while (i < rows && j < columns) {
      const offset = i * width + j;
      if (a[start + i] === b[start + j]) add(start + i++, start + j++);
      else if (grid[offset + width] >= grid[offset + 1]) add(start + i++, null);
      else add(null, start + j++);
    }
  }
  while (i < rows) add(start + i++, null);
  while (j < columns) add(null, start + j++);
  if (removed.length || added.length) flush();
  for (let offset = 0; endA + offset < a.length; offset++) add(endA + offset, endB + offset);
  return [left, right];
}

function codeDiffBlock(lines, language) {
  const block = codeBlock('', language);
  block.classList.add('code-diff');
  const code = block.firstElementChild;
  for (const entry of lines) {
    const row = document.createElement('span');
    row.className = 'code-line ' + (entry ? entry.change : 'gap');
    const number = document.createElement('span');
    number.className = 'line-number';
    number.textContent = entry?.line ?? '';
    const marker = document.createElement('span');
    marker.className = 'line-marker';
    marker.textContent = {added: '+', removed: '−'}[entry?.change] ?? '';
    const content = document.createElement('span');
    content.append(highlightCode(entry?.text ?? '', language));
    row.append(number, marker, content, '\n');
    code.append(row);
  }
  return block;
}
