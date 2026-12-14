import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, k = data[0], data[1]
values = data[2:2 + n]
counts = {0: 1}
prefix = 0
total = 0
for value in values:
    prefix = (prefix + value) % k
    remainder = prefix % k
    total += counts.get(remainder, 0)
    counts[remainder] = counts.get(remainder, 0) + 1
print(total)
