import sys
from bisect import bisect_left, bisect_right

data = list(map(int, sys.stdin.buffer.read().split()))
n, q = data[0], data[1]
values = data[2:2 + n]
queries = data[2 + n:2 + n + q]
total = 0
for value in queries:
    total += bisect_right(values, value) - bisect_left(values, value)
print(total)
