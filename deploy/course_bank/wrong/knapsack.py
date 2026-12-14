import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, capacity = data[0], data[1]
dp = [0] * (capacity + 1)
for i in range(n):
    weight, value = data[2 + 2 * i], data[3 + 2 * i]
    for current in range(weight, capacity + 1):
        dp[current] = max(dp[current], dp[current - weight] + value)
print(dp[capacity])
