import sys
words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
rows = words[2:2 + n]
print(sum(row.count('1') for row in rows) // 4)
