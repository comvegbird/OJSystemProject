import sys
from collections import deque


def read_tree():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, m = data[0], data[1]
    graph = [[] for _ in range(n + 1)]
    for i in range(m):
        u, v = data[2 + 2 * i], data[3 + 2 * i]
        graph[u].append(v)
        graph[v].append(u)
    return n, graph


def farthest(graph, start):
    dist = {start: 0}
    queue = deque([start])
    last = start
    while queue:
        node = queue.popleft()
        last = node
        for nxt in graph[node]:
            if nxt not in dist:
                dist[nxt] = dist[node] + 1
                queue.append(nxt)
    return last, dist[last]


n, graph = read_tree()
if n == 1:
    print(0)
else:
    first, _ = farthest(graph, 1)
    _, diameter = farthest(graph, first)
    print(diameter)
