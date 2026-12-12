import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, amount = data[:2]
coins = data[2:2+n]
dp = [amount + 1] * (amount + 1)
dp[0] = 0
for x in range(1, amount + 1):
    for coin in coins:
        if coin <= x:
            dp[x] = min(dp[x], dp[x - coin] + 1)
print(-1 if dp[amount] > amount else dp[amount])
