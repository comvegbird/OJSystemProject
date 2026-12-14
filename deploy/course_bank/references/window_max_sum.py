import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, k = data[0], data[1]
values = data[2:2 + n]
current = sum(values[:k])
best = current
for i in range(k, n):
    current += values[i] - values[i - k]
    if current > best:
        best = current
print(best)
