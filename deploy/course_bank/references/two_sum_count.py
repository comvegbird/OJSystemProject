import sys
from collections import Counter

data = list(map(int, sys.stdin.buffer.read().split()))
n, target = data[0], data[1]
values = data[2:2 + n]
seen = Counter()
total = 0
for value in values:
    total += seen[target - value]
    seen[value] += 1
print(total)
