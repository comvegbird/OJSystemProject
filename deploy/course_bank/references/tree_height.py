import sys
from collections import deque

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
parents = data[1:1 + n]
children = [[] for _ in range(n + 1)]
root = 1
for node, parent in enumerate(parents, 1):
    if parent == 0:
        root = node
    else:
        children[parent].append(node)
height = 0
queue = deque([root])
while queue:
    height += 1
    for _ in range(len(queue)):
        node = queue.popleft()
        queue.extend(children[node])
print(height)
