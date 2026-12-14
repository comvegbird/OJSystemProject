import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
target = data[1:1 + n]
stack = []
next_push = 1
for value in target:
    while next_push <= value:
        stack.append(next_push)
        next_push += 1
    if not stack or stack[-1] != value:
        print('NO')
        raise SystemExit
    stack.pop()
print('YES')
