import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
matrix = [[data[1 + i * n + j] for j in range(n)] for i in range(n)]
for k in range(n):
    for i in range(n):
        if matrix[i][k] < 0:
            continue
        for j in range(n):
            if matrix[k][j] < 0:
                continue
            value = matrix[i][k] + matrix[k][j]
            if matrix[i][j] < 0 or value < matrix[i][j]:
                matrix[i][j] = value
total = 0
for i in range(n):
    for j in range(n):
        if i != j and matrix[i][j] > 0:
            total += matrix[i][j]
print(total)
