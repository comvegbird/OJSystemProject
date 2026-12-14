import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, target = data[0], data[1]
parents = data[2:2 + n]
values = data[2 + n:2 + 2 * n]
children = [[] for _ in range(n + 1)]
root = 1
for node, parent in enumerate(parents, 1):
    if parent == 0:
        root = node
    else:
        children[parent].append(node)
stack = [(root, values[root - 1])]
while stack:
    node, total = stack.pop()
    if not children[node]:
        if total == target:
            print(1)
            raise SystemExit
        continue
    for child in children[node]:
        stack.append((child, total + values[child - 1]))
print(0)
