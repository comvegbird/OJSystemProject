import sys

MOD = 1000000007
n = int(sys.stdin.read().split()[0])
fact = [1] * (2 * n + 1)
for i in range(1, 2 * n + 1):
    fact[i] = fact[i - 1] * i % MOD
result = fact[2 * n] * pow(fact[n], MOD - 2, MOD) % MOD
result = result * pow(fact[n], MOD - 2, MOD) % MOD
result = result * pow(n + 1, MOD - 2, MOD) % MOD
print(result)
