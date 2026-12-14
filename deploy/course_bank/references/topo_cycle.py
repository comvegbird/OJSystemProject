import sys
from collections import deque

data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
graph = [[] for _ in range(n + 1)]
indegree = [0] * (n + 1)
for i in range(m):
    u, v = data[2 + 2 * i], data[3 + 2 * i]
    graph[u].append(v)
    indegree[v] += 1
queue = deque(i for i in range(1, n + 1) if indegree[i] == 0)
removed = 0
while queue:
    node = queue.popleft()
    removed += 1
    for nxt in graph[node]:
        indegree[nxt] -= 1
        if indegree[nxt] == 0:
            queue.append(nxt)
print(1 if removed == n else 0)
