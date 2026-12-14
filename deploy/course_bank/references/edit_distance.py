import sys

lines = sys.stdin.read().splitlines()
a = lines[0] if lines else ''
b = lines[1] if len(lines) > 1 else ''
n, m = len(a), len(b)
previous = list(range(m + 1))
for i in range(1, n + 1):
    current = [i] + [0] * m
    for j in range(1, m + 1):
        if a[i - 1] == b[j - 1]:
            current[j] = previous[j - 1]
        else:
            current[j] = min(previous[j], current[j - 1], previous[j - 1]) + 1
    previous = current
print(previous[m])
