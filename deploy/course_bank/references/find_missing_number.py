import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1:1 + n]
total = n * (n + 1) // 2
print(total - sum(values))
