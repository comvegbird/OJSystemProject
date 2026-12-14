import sys
words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
grid = ''.join(words[2:2 + n])
word = words[2 + n]
print(1 if all(char in grid for char in word) else 0)
