import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
total = 0
for i in range(n):
    total += data[1 + (n - 1 - i) * n + i]
print(total)
