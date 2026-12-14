import sys
data = list(map(int, sys.stdin.buffer.read().split()))
m = data[1]
print(1 if any(data[4 + 3 * i] < 0 for i in range(m)) else 0)
