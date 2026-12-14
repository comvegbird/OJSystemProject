import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, target = data[0], data[1]
values = data[2 + n:2 + 2 * n]
print(1 if sum(values) == target else 0)
