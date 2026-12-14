import sys

text = sys.stdin.read().strip()
n = len(text)
dp = [[0] * n for _ in range(n)]
for i in range(n - 1, -1, -1):
    dp[i][i] = 1
    for j in range(i + 1, n):
        if text[i] == text[j]:
            dp[i][j] = dp[i + 1][j - 1] + 2 if i + 1 <= j - 1 else 2
        else:
            dp[i][j] = max(dp[i + 1][j], dp[i][j - 1])
print(dp[0][n - 1] if n else 0)
