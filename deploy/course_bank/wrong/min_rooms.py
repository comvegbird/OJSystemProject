import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(len({data[1 + 2 * i] for i in range(n)}))
