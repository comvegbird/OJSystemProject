import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, target = data[0], data[1]
print(1 if sum(data[2:2 + n]) >= target else 0)
