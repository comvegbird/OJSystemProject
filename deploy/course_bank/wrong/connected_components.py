import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
print(max(1, n - m))
