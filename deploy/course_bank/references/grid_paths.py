import sys

lines = sys.stdin.buffer.read().split()
n, m = map(int, lines[:2])
dp = [0] * m
dp[0] = 1
for row in lines[2:2+n]:
    for j in range(m):
        if row[j] == 35:
            dp[j] = 0
        elif j:
            dp[j] = (dp[j] + dp[j-1]) % 1000000007
print(dp[-1])
