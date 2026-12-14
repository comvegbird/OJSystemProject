import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
print(1 if m >= n else 0)
