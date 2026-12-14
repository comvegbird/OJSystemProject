import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1:1 + n]
previous, current = 0, 0
for value in values:
    previous, current = current, max(current, previous + value)
print(current)
