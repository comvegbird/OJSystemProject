import sys
import heapq
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
matrix = [[data[1 + i * n + j] for j in range(n)] for i in range(n)]
dist = [10 ** 18] * n
dist[0] = 0
heap = [(0, 0)]
while heap:
    current, node = heapq.heappop(heap)
    if current > dist[node]:
        continue
    for nxt in range(n):
        weight = matrix[node][nxt]
        if nxt != node and weight >= 0 and current + weight < dist[nxt]:
            dist[nxt] = current + weight
            heapq.heappush(heap, (dist[nxt], nxt))
print(sum(value for value in dist[1:] if value < 10 ** 18))
