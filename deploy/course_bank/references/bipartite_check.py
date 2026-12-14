import sys
from collections import deque

data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
graph = [[] for _ in range(n + 1)]
for i in range(m):
    u, v = data[2 + 2 * i], data[3 + 2 * i]
    graph[u].append(v)
    graph[v].append(u)
color = [-1] * (n + 1)
ok = True
for start in range(1, n + 1):
    if color[start] >= 0:
        continue
    color[start] = 0
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for nxt in graph[node]:
            if color[nxt] < 0:
                color[nxt] = 1 - color[node]
                queue.append(nxt)
            elif color[nxt] == color[node]:
                ok = False
print(1 if ok else 0)
