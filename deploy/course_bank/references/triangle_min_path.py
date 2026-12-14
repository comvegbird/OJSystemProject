import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
rows = []
index = 1
for i in range(n):
    rows.append(data[index:index + i + 1])
    index += i + 1
dp = rows[-1][:]
for i in range(n - 2, -1, -1):
    for j in range(i + 1):
        dp[j] = rows[i][j] + min(dp[j], dp[j + 1])
print(dp[0])
