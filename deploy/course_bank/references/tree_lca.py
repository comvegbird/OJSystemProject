import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, q = data[0], data[1]
parents = data[2:2 + n]
index = 2 + n
queries = [(data[index + 2 * i], data[index + 2 * i + 1]) for i in range(q)]
depth = [0] * (n + 1)
for node in range(1, n + 1):
    parent = parents[node - 1]
    depth[node] = depth[parent] + 1 if parent else 0
total = 0
for u, v in queries:
    while depth[u] > depth[v]:
        u = parents[u - 1]
    while depth[v] > depth[u]:
        v = parents[v - 1]
    while u != v:
        u = parents[u - 1]
        v = parents[v - 1]
    total += u
print(total)
