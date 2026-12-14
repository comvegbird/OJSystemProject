import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1:1 + n]
if n <= 1:
    print(0)
    raise SystemExit
steps = 0
current_end = 0
farthest = 0
for i in range(n - 1):
    farthest = max(farthest, i + values[i])
    if i == current_end:
        steps += 1
        current_end = farthest
        if current_end >= n - 1:
            break
print(steps)
