import sys
words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
print(n + m - 2)
