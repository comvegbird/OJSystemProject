import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
print(sum(data[2:2 + n * m]))
