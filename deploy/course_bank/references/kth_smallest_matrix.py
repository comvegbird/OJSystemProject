import heapq
import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, m, k = data[0], data[1], data[2]
grid = [[data[3 + i * m + j] for j in range(m)] for i in range(n)]
heap = [(grid[i][0], i, 0) for i in range(n)]
heapq.heapify(heap)
value = 0
for _ in range(k):
    value, row, col = heapq.heappop(heap)
    if col + 1 < m:
        heapq.heappush(heap, (grid[row][col + 1], row, col + 1))
print(value)
