import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m, s, t = data[:4]
graph = [[] for _ in range(n + 1)]
for i in range(m):
    u, v = data[4 + 2 * i], data[5 + 2 * i]
    graph[u].append(v)
    graph[v].append(u)
best = [10 ** 9]

def visit(node, seen, depth):
    if node == t:
        best[0] = min(best[0], depth)
        return
    for nxt in graph[node]:
        if nxt not in seen:
            visit(nxt, seen | {nxt}, depth + 1)

visit(s, {s}, 0)
print(-1 if best[0] == 10 ** 9 else best[0])
