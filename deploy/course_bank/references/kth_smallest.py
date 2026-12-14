import heapq
import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, k = data[0], data[1]
values = data[2:2 + n]
print(heapq.nsmallest(k, values)[-1])
