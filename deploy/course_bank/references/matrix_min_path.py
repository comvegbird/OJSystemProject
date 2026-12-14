import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
grid = [[data[2 + i * m + j] for j in range(m)] for i in range(n)]
dp = [0] * m
for i in range(n):
    for j in range(m):
        if i == 0 and j == 0:
            dp[j] = grid[i][j]
        elif i == 0:
            dp[j] = dp[j - 1] + grid[i][j]
        elif j == 0:
            dp[j] = dp[j] + grid[i][j]
        else:
            dp[j] = min(dp[j], dp[j - 1]) + grid[i][j]
print(dp[m - 1])
