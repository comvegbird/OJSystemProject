import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, k = data[0], data[1]
print(max(data[2:2 + n]) * k)
