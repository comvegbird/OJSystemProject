import sys

words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
rows = words[2:2 + n]
total = 0
for i in range(n):
    for j in range(m):
        if rows[i][j] != '1':
            continue
        total += 4
        if i > 0 and rows[i - 1][j] == '1':
            total -= 2
        if j > 0 and rows[i][j - 1] == '1':
            total -= 2
print(total)
