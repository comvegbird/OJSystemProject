import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1:1 + n]
if n == 0:
    print(0)
else:
    count = 1
    for i in range(1, n):
        if values[i] != values[i - 1]:
            count += 1
    print(count)
