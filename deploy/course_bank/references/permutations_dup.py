import sys
from collections import Counter

MOD = 1000000007
text = sys.stdin.read().strip()
counts = Counter(text)
factorial = [1] * (len(text) + 1)
for i in range(1, len(text) + 1):
    factorial[i] = factorial[i - 1] * i % MOD
result = factorial[len(text)]
for count in counts.values():
    result = result * pow(factorial[count], MOD - 2, MOD) % MOD
print(result)
