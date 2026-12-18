const pythonTokens = /(?<comment>#[^\n]*)|(?<string>\b(?:[rRuUbBfF]|[fF][rR]|[rR][fF])?(?:"""(?:\\[\s\S]|(?!""")[\s\S])*(?:"""|$)|'''(?:\\[\s\S]|(?!''')[\s\S])*(?:'''|$))|(?:\b(?:[rRuUbBfF]|[fF][rR]|[rR][fF]))?(?:"(?:\\[^\n]|[^"\\\n])*"?|'(?:\\[^\n]|[^'\\\n])*'?))|(?<keyword>\b(?:and|as|assert|async|await|break|class|continue|def|del|elif|else|except|False|finally|for|from|global|if|import|in|is|lambda|None|nonlocal|not|or|pass|raise|return|True|try|while|with|yield)\b)|(?<builtin>\b(?:abs|all|any|bool|dict|enumerate|float|input|int|len|list|map|max|min|print|range|reversed|set|sorted|str|sum|tuple|zip)\b)|(?<number>\b(?:0[xX][\da-fA-F_]+|0[bB][01_]+|0[oO][0-7_]+|\d[\d_]*(?:\.[\d_]*)?(?:[eE][+-]?[\d_]+)?j?)\b)/g;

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
  ]
};

function highlightCode(source, language) {
  const fragment = document.createDocumentFragment();
  if (!['python', 'python3', 'py'].includes(String(language).toLowerCase()) || source.length > 60_000) {
    fragment.append(source);
    return fragment;
  }
  pythonTokens.lastIndex = 0;
  let from = 0;
  for (const match of source.matchAll(pythonTokens)) {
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
  const preview = codeBlock('', language);
  preview.className = 'editor-preview';
  preview.removeAttribute('tabindex');
  preview.setAttribute('aria-hidden', 'true');
  const code = preview.firstElementChild;
  input.wrap = 'off';
  const syncScroll = () => {
    preview.style.transform = `translate(${-input.scrollLeft}px, ${-input.scrollTop}px)`;
  };
  const syncSource = () => {
    code.replaceChildren(highlightCode(input.value + '\n', language));
    syncScroll();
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
      await copyText(block.textContent);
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
    row.append(number, marker, content);
    code.append(row);
  }
  return block;
}
