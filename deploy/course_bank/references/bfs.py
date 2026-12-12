from collections import deque
import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, m, start, target = data[:4]
graph = [[] for _ in range(n + 1)]
for i in range(m):
    u, v = data[4 + 2*i:6 + 2*i]
    graph[u].append(v)
    graph[v].append(u)
dist = [-1] * (n + 1)
dist[start] = 0
queue = deque([start])
while queue:
    u = queue.popleft()
    for v in graph[u]:
        if dist[v] == -1:
            dist[v] = dist[u] + 1
            queue.append(v)
print(dist[target])
