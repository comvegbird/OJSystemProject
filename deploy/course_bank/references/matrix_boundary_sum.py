import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
grid = [[data[2 + i * m + j] for j in range(m)] for i in range(n)]
if n == 1:
    print(sum(grid[0]))
    raise SystemExit
if m == 1:
    print(sum(row[0] for row in grid))
    raise SystemExit
total = sum(grid[0]) + sum(grid[-1])
for i in range(1, n - 1):
    total += grid[i][0] + grid[i][-1]
print(total)
