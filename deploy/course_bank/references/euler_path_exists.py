import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
degree = [0] * (n + 1)
graph = [[] for _ in range(n + 1)]
for i in range(m):
    u, v = data[2 + 2 * i], data[3 + 2 * i]
    degree[u] += 1
    degree[v] += 1
    graph[u].append(v)
    graph[v].append(u)
odd = sum(1 for value in degree if value % 2)
if odd not in (0, 2):
    print(0)
    raise SystemExit
start = next((i for i in range(1, n + 1) if degree[i]), 0)
if start == 0:
    print(1)
    raise SystemExit
seen = {start}
stack = [start]
while stack:
    node = stack.pop()
    for nxt in graph[node]:
        if nxt not in seen:
            seen.add(nxt)
            stack.append(nxt)
print(1 if all(not degree[i] or i in seen for i in range(1, n + 1)) else 0)
