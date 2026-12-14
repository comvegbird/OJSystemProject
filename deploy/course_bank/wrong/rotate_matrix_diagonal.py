import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(sum(data[1 + i * n + i] for i in range(n)))
