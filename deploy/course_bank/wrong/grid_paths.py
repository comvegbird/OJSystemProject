import sys
words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
dp = [[0] * m for _ in range(n)]
for i in range(n):
    for j in range(m):
        dp[i][j] = 1 if i == 0 and j == 0 else (dp[i - 1][j] if i else 0) + (dp[i][j - 1] if j else 0)
print(dp[-1][-1] % 1000000007)
