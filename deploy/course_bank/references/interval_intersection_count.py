import heapq
import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
rows = sorted((data[1 + 2 * i], data[2 + 2 * i]) for i in range(n))
heap = []
disjoint = 0
total = 0
for index, (left, right) in enumerate(rows):
    while heap and heap[0] < left:
        heapq.heappop(heap)
        disjoint += 1
    total += index - disjoint
    heapq.heappush(heap, right)
print(total)
