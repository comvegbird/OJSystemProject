import heapq
import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
tasks = sorted((data[1 + 2 * i], data[2 + 2 * i]) for i in range(n))
heap = []
for deadline, profit in tasks:
    heapq.heappush(heap, profit)
    if len(heap) > deadline:
        heapq.heappop(heap)
print(sum(heap))
