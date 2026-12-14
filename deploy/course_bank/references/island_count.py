import sys
from collections import deque

words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
rows = words[2:2 + n]
seen = [[False] * m for _ in range(n)]
total = 0
for i in range(n):
    for j in range(m):
        if rows[i][j] != '1' or seen[i][j]:
            continue
        total += 1
        seen[i][j] = True
        queue = deque([(i, j)])
        while queue:
            x, y = queue.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < n and 0 <= ny < m and rows[nx][ny] == '1' and not seen[nx][ny]:
                    seen[nx][ny] = True
                    queue.append((nx, ny))
print(total)
