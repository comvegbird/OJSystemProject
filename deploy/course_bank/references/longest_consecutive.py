import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = set(data[1:1 + n])
best = 0
for value in values:
    if value - 1 not in values:
        current = value
        length = 0
        while current in values:
            current += 1
            length += 1
        if length > best:
            best = length
print(best)
