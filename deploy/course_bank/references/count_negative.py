import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(sum(1 for value in data[1:1 + n] if value < 0))
