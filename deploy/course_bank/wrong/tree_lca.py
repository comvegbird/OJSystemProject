import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, q = data[0], data[1]
index = 2 + n
total = 0
for i in range(q):
    u, v = data[index + 2 * i], data[index + 2 * i + 1]
    total += min(u, v)
print(total)
