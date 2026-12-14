import sys
words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
grid = ''.join(words[2:2 + n])
print(4 * grid.count('1'))
