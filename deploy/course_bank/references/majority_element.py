import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1:1 + n]
candidate = values[0]
count = 0
for value in values:
    if count == 0:
        candidate = value
        count = 1
    elif value == candidate:
        count += 1
    else:
        count -= 1
print(candidate)
