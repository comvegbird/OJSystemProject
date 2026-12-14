import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
rows = [(data[1 + 2 * i], data[2 + 2 * i]) for i in range(n)]
rows.sort()
count = 0
current_right = None
for left, right in rows:
    if current_right is None or left > current_right:
        count += 1
        current_right = right
    elif right > current_right:
        current_right = right
print(count)
