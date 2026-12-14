import sys
from collections import deque
data = list(map(int, sys.stdin.buffer.read().split()))
n, m, s, t = data[:4]
graph = [[] for _ in range(n + 1)]
for i in range(m):
    u, v, w = data[4 + 3 * i], data[5 + 3 * i], data[6 + 3 * i]
    graph[u].append(v)
dist = [-1] * (n + 1)
dist[s] = 0
queue = deque([s])
while queue:
    node = queue.popleft()
    for nxt in graph[node]:
        if dist[nxt] < 0:
            dist[nxt] = dist[node] + 1
            queue.append(nxt)
print(dist[t])
