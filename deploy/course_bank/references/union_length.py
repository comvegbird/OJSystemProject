import sys

data = list(map(int, sys.stdin.buffer.read().split()))
intervals = sorted((data[i], data[i + 1]) for i in range(1, len(data), 2))
left, right = intervals[0]
total = 0
for start, end in intervals[1:]:
    if start > right:
        total += right - left
        left, right = start, end
    else:
        right = max(right, end)
print(total + right - left)
