import heapq
import sys

MOD = 1000000007
data = list(map(int, sys.stdin.buffer.read().split()))
n, m, source, target = data[0], data[1], data[2], data[3]
graph = [[] for _ in range(n + 1)]
edges = []
for i in range(m):
    u, v, w = data[4 + 3 * i], data[5 + 3 * i], data[6 + 3 * i]
    graph[u].append((v, w))
    edges.append((u, v, w))

inf = float('inf')
dist = [inf] * (n + 1)
dist[source] = 0
heap = [(0, source)]
while heap:
    current, node = heapq.heappop(heap)
    if current > dist[node]:
        continue
    for nxt, weight in graph[node]:
        value = current + weight
        if value < dist[nxt]:
            dist[nxt] = value
            heapq.heappush(heap, (value, nxt))

if dist[target] == inf:
    print(0)
else:
    sys.setrecursionlimit(10000)
    memo = {}
    def ways(node):
        if node == target:
            return 1
        if node in memo:
            return memo[node]
        total = 0
        for nxt, weight in graph[node]:
            if dist[node] + weight == dist[nxt]:
                total += ways(nxt)
        memo[node] = total % MOD
        return memo[node]
    print(ways(source))

