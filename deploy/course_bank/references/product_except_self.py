import sys

MOD = 1000000007
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1:1 + n]
prefix = [1] * (n + 1)
for i in range(n):
    prefix[i + 1] = prefix[i] * values[i] % MOD
suffix = 1
total = 0
for i in range(n - 1, -1, -1):
    total = (total + prefix[i] * suffix) % MOD
    suffix = suffix * values[i] % MOD
print(total)
