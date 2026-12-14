import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, q = data[0], data[1]
values = data[2:2 + n]
queries = data[2 + n:2 + n + q]
position = {}
for index, value in enumerate(values, 1):
    position[value] = index
print('\n'.join(str(position.get(value, -1)) for value in queries))
