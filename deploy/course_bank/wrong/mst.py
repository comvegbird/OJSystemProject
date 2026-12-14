import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
total = sum(data[5 + 3 * i] for i in range(m))
print(total // max(1, n - 1) if m >= n - 1 else -1)
