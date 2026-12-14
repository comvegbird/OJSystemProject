import sys
from collections import deque

data = list(map(int, sys.stdin.buffer.read().split()))
n, k = data[0], data[1]
values = data[2:2 + n]
queue = deque()
total = 0
for i, value in enumerate(values):
    while queue and values[queue[-1]] <= value:
        queue.pop()
    queue.append(i)
    if queue[0] <= i - k:
        queue.popleft()
    if i >= k - 1:
        total += values[queue[0]]
print(total)
