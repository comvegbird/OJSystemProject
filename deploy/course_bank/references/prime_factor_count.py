import sys

n = int(sys.stdin.read().split()[0])
count = 0
factor = 2
while factor * factor <= n:
    while n % factor == 0:
        n //= factor
        count += 1
    factor += 1
if n > 1:
    count += 1
print(count)
