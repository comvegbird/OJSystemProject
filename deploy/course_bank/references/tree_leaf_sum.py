import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
parents = data[1:1 + n]
values = data[1 + n:1 + 2 * n]
has_child = set(parents)
print(sum(values[node - 1] for node in range(1, n + 1) if node not in has_child))
