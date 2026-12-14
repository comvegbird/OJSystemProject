import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, target = data[0], data[1]
values = data[2:2 + n]
left, right = 0, n - 1
found = 0
while left < right:
    total = values[left] + values[right]
    if total == target:
        found = 1
        break
    if total < target:
        left += 1
    else:
        right -= 1
print(found)
