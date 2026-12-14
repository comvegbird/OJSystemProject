import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, amount = data[0], data[1]
coins = data[2:2 + n]
dp = [0] * (amount + 1)
dp[0] = 1
for value in range(1, amount + 1):
    for coin in coins:
        if value >= coin:
            dp[value] += dp[value - coin]
print(dp[amount])
