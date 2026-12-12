import heapq
import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, m, start, target = data[:4]
graph = [[] for _ in range(n + 1)]
for i in range(m):
    u, v, w = data[4+3*i:7+3*i]
    graph[u].append((v, w))
inf = 10**30
dist = [inf] * (n + 1)
dist[start] = 0
heap = [(0, start)]
while heap:
    distance, u = heapq.heappop(heap)
    if distance != dist[u]:
        continue
    if u == target:
        break
    for v, weight in graph[u]:
        candidate = distance + weight
        if candidate < dist[v]:
            dist[v] = candidate
            heapq.heappush(heap, (candidate, v))
print(-1 if dist[target] == inf else dist[target])
