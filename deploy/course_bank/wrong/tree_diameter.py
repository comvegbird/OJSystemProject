import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
parents = [0] * (n + 1)
for i in range(m):
    u, v = data[2 + 2 * i], data[3 + 2 * i]
    parents[v] = u
depth = [0] * (n + 1)
for node in range(1, n + 1):
    depth[node] = depth[parents[node]] + 1
print(2 * (max(depth) - 1))
