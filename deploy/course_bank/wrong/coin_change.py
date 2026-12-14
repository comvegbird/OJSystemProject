import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, amount = data[0], data[1]
coins = sorted(data[2:2 + n], reverse=True)
count = 0
for coin in coins:
    while amount >= coin:
        amount -= coin
        count += 1
print(count if amount == 0 else -1)
