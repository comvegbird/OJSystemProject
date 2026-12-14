import sys

text = sys.stdin.read().strip()
pairs = {')': '(', ']': '[', '}': '{'}
stack = []
for char in text:
    if char in '([{':
        stack.append(char)
        continue
    if not stack or stack[-1] != pairs[char]:
        print('NO')
        raise SystemExit
    stack.pop()
print('YES' if not stack else 'NO')
