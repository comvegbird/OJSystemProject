import sys
data = list(map(int, sys.stdin.buffer.read().split()))
values = data[1:1 + data[0]]
best = current = values[0]
for value in values[1:]:
    current = max(value, current * value)
    best = max(best, current)
print(best)
