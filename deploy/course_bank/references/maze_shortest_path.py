import sys
from collections import deque

words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
rows = words[2:2 + n]
if rows[0][0] == '#' or rows[n - 1][m - 1] == '#':
    print(-1)
    raise SystemExit
dist = [[-1] * m for _ in range(n)]
dist[0][0] = 0
queue = deque([(0, 0)])
while queue:
    x, y = queue.popleft()
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = x + dx, y + dy
        if 0 <= nx < n and 0 <= ny < m and rows[nx][ny] == '.' and dist[nx][ny] < 0:
            dist[nx][ny] = dist[x][y] + 1
            queue.append((nx, ny))
print(dist[n - 1][m - 1])
