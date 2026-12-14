import sys

words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
grid = words[2:2 + n]
word = words[2 + n]
used = [[False] * m for _ in range(n)]


def search(x, y, index):
    if index == len(word):
        return True
    if not (0 <= x < n and 0 <= y < m) or used[x][y] or grid[x][y] != word[index]:
        return False
    used[x][y] = True
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if search(x + dx, y + dy, index + 1):
            return True
    used[x][y] = False
    return False


for i in range(n):
    for j in range(m):
        if search(i, j, 0):
            print(1)
            raise SystemExit
print(0)
