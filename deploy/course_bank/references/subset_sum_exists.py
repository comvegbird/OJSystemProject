import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, target = data[0], data[1]
values = data[2:2 + n]
reachable = 1
mask = (1 << (target + 1)) - 1
for value in values:
    if value <= target:
        reachable |= reachable << value
        reachable &= mask
print(1 if reachable >> target & 1 else 0)
