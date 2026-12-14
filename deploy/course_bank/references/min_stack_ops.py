import sys

lines = sys.stdin.read().splitlines()
q = int(lines[0].strip())
stack = []
total = 0
for line in lines[1:1 + q]:
    parts = line.split()
    if parts[0] == 'push':
        value = int(parts[1])
        current = min(value, stack[-1][1]) if stack else value
        stack.append((value, current))
    elif parts[0] == 'pop':
        stack.pop()
    else:
        total += stack[-1][1]
print(total)
