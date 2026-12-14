import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
prices = data[1:1 + n]
lowest = prices[0]
best = 0
for price in prices[1:]:
    if price - lowest > best:
        best = price - lowest
    if price < lowest:
        lowest = price
print(best)
