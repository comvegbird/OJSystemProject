import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
degree = [0] * (n + 1)
for i in range(m):
    degree[data[2 + 2 * i]] += 1
    degree[data[3 + 2 * i]] += 1
print(1 if all(value % 2 == 0 for value in degree[1:]) else 0)
