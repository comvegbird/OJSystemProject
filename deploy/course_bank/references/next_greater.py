import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1:1 + n]
stack = []
total = 0
for i in range(n - 1, -1, -1):
    while stack and stack[-1] <= values[i]:
        stack.pop()
    total += stack[-1] if stack else 0
    stack.append(values[i])
print(total)
