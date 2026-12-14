import sys
data = list(map(int, sys.stdin.buffer.read().split()))
values = data[1:1 + data[0]]
print(max(values) - min(values))
