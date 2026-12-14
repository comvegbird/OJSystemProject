import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(max(1, n // 2))
