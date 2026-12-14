import sys
from bisect import bisect_left
data = list(map(int, sys.stdin.buffer.read().split()))
n, target = data[0], data[1]
values = data[2:2 + n]
index = bisect_left(values, target)
print(index if index < n and values[index] == target else -1)
