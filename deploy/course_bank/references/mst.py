import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[:2]
edges = sorted((data[4+3*i], data[2+3*i], data[3+3*i]) for i in range(m))
parent = list(range(n + 1))
size = [1] * (n + 1)

def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x

answer = chosen = 0
for weight, u, v in edges:
    u, v = find(u), find(v)
    if u != v:
        if size[u] < size[v]:
            u, v = v, u
        parent[v] = u
        size[u] += size[v]
        answer += weight
        chosen += 1
print(answer if chosen == n - 1 else -1)
