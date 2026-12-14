import sys

MOD = 1000000007
words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
rows = words[2:2 + n]
dp = [0] * m
for i in range(n):
    for j in range(m):
        if rows[i][j] == '#':
            dp[j] = 0
        elif i == 0 and j == 0:
            dp[j] = 1
        elif i == 0:
            dp[j] = dp[j - 1]
        elif j == 0:
            dp[j] = dp[j]
        else:
            dp[j] = (dp[j] + dp[j - 1]) % MOD
print(dp[m - 1] % MOD)
