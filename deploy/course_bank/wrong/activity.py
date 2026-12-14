import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
rows = sorted((data[1 + 2 * i], data[2 + 2 * i]) for i in range(n))
count = 0
end = -1
for start, stop in rows:
    if start >= end:
        count += 1
        end = stop
print(count)
