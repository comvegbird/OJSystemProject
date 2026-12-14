import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, k = data[0], data[1]
values = sorted(data[2:2 + n], reverse=True)
print(values[k - 1])
