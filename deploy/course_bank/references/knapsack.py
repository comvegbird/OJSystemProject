import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, capacity = data[:2]
dp = [0] * (capacity + 1)
for i in range(n):
    weight, value = data[2 + 2*i:4 + 2*i]
    for c in range(capacity, weight - 1, -1):
        dp[c] = max(dp[c], dp[c - weight] + value)
print(dp[capacity])
