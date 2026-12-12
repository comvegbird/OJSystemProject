import bisect
import sys

data = list(map(int, sys.stdin.buffer.read().split()))
tails = []
for value in data[1:]:
    i = bisect.bisect_left(tails, value)
    if i == len(tails):
        tails.append(value)
    else:
        tails[i] = value
print(len(tails))
