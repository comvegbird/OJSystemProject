import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(sum(value.bit_count() for value in data[1:1 + n]))
