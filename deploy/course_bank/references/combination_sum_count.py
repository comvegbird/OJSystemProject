import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, amount = data[0], data[1]
coins = data[2:2 + n]
ways = [0] * (amount + 1)
ways[0] = 1
for coin in coins:
    for value in range(coin, amount + 1):
        ways[value] += ways[value - coin]
print(ways[amount])
