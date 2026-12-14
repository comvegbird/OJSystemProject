import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1:1 + n]
best = highest = lowest = values[0]
for value in values[1:]:
    highest, lowest = max(value, value * highest, value * lowest), min(value, value * highest, value * lowest)
    best = max(best, highest)
print(best)
