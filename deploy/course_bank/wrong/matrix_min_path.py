import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
dp = [0] * m
for i in range(n):
    for j in range(m):
        value = data[2 + i * m + j]
        if i == 0 and j == 0:
            dp[j] = value
        elif i == 0:
            dp[j] = dp[j - 1] + value
        else:
            dp[j] = dp[j] + value
print(dp[m - 1])
