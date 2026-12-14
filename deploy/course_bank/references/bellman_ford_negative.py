import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
edges = [(data[2 + 3 * i], data[3 + 3 * i], data[4 + 3 * i]) for i in range(m)]
inf = float('inf')
dist = [inf] * (n + 1)
dist[1] = 0
for _ in range(n - 1):
    changed = False
    for u, v, w in edges:
        if dist[u] < inf and dist[u] + w < dist[v]:
            dist[v] = dist[u] + w
            changed = True
    if not changed:
        break
negative = False
for u, v, w in edges:
    if dist[u] < inf and dist[u] + w < dist[v]:
        negative = True
        break
print(1 if negative else 0)
