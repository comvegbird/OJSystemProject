import heapq
import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
rooms = [(data[1 + 2 * i], data[2 + 2 * i]) for i in range(n)]
rooms.sort()
heap = []
for start, end in rooms:
    if heap and heap[0] <= start:
        heapq.heapreplace(heap, end)
    else:
        heapq.heappush(heap, end)
print(len(heap))
