import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1:1 + n]
best = current = 1
for i in range(1, n):
    current = current + 1 if values[i] > values[i - 1] else 1
    best = max(best, current)
print(best)
