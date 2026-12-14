import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
first = second = third = None
for value in data[1:1 + n]:
    if value in (first, second, third):
        continue
    if first is None or value > first:
        first, second, third = value, first, second
    elif second is None or value > second:
        second, third = value, second
    elif third is None or value > third:
        third = value
print(third if third is not None else first)
