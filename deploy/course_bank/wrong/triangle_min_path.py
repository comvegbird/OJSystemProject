import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
rows = []
index = 1
for i in range(n):
    rows.append(data[index:index + i + 1])
    index += i + 1
position = 0
total = rows[0][0]
for i in range(1, n):
    if position + 1 < len(rows[i]) and rows[i][position + 1] < rows[i][position]:
        position += 1
    total += rows[i][position]
print(total)
