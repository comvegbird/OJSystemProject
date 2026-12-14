import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(n * (n + 1) // 2)
