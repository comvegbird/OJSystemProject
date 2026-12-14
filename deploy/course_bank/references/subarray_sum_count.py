import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, k = data[0], data[1]
values = data[2:2 + n]
seen = {0: 1}
prefix = 0
total = 0
for value in values:
    prefix += value
    total += seen.get(prefix - k, 0)
    seen[prefix] = seen.get(prefix, 0) + 1
print(total)
