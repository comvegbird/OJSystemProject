import sys

MOD = 1000000007
n = int(sys.stdin.read().split()[0])
if n == 1:
    print(1)
else:
    first = second = 1
    for _ in range(3, n + 1):
        first, second = second, (first + second) % MOD
    print(second)
