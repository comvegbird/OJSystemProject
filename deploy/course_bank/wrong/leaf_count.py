import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(n - 1 if n > 1 else 1)
