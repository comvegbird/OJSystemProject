import sys
from collections import deque

words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
rows = words[2:2 + n]
if rows[0][0] == '#' or rows[n - 1][m - 1] == '#':
    print(0)
    raise SystemExit
seen = [[False] * m for _ in range(n)]
seen[0][0] = True
queue = deque([(0, 0)])
while queue:
    x, y = queue.popleft()
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = x + dx, y + dy
        if 0 <= nx < n and 0 <= ny < m and rows[nx][ny] == '.' and not seen[nx][ny]:
            seen[nx][ny] = True
            queue.append((nx, ny))
print(1 if seen[n - 1][m - 1] else 0)
