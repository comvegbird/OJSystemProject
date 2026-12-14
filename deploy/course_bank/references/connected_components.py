import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
parent = list(range(n + 1))


def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


for i in range(m):
    u, v = data[2 + 2 * i], data[3 + 2 * i]
    ru, rv = find(u), find(v)
    if ru != rv:
        parent[ru] = rv
print(len({find(i) for i in range(1, n + 1)}))
