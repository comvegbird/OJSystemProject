import sys

MOD = 1000000007
n, k = map(int, sys.stdin.read().split())
if k < 0 or k > n:
    print(0)
    raise SystemExit
fact = [1] * (n + 1)
for i in range(1, n + 1):
    fact[i] = fact[i - 1] * i % MOD
inverse = pow(fact[k] * fact[n - k] % MOD, MOD - 2, MOD)
print(fact[n] * inverse % MOD)
