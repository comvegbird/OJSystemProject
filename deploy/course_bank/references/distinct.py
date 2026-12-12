import sys

data = list(map(int, sys.stdin.buffer.read().split()))
print(len(set(data[1:])))
