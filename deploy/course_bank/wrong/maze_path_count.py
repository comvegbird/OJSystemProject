import sys
words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
dp = [[1] * m for _ in range(n)]
for i in range(1, n):
    for j in range(1, m):
        dp[i][j] = dp[i - 1][j] + dp[i][j - 1]
print(dp[-1][-1] % 1000000007)
