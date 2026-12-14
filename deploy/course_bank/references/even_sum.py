import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(sum(value for value in data[1:1 + n] if value % 2 == 0))
