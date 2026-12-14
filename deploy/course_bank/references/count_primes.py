import sys

n = int(sys.stdin.read().split()[0])
if n < 2:
    print(0)
    raise SystemExit
sieve = bytearray([1]) * (n + 1)
sieve[0] = sieve[1] = 0
for i in range(2, int(n ** 0.5) + 1):
    if sieve[i]:
        sieve[i * i:n + 1:i] = bytearray(len(range(i * i, n + 1, i)))
print(sum(sieve))
