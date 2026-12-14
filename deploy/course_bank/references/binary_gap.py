import sys

n = int(sys.stdin.read().split()[0])
best = 0
last = -1
position = 0
while n:
    if n & 1:
        if last >= 0:
            best = max(best, position - last - 1)
        last = position
    n >>= 1
    position += 1
print(best)
