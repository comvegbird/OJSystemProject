import sys
words = sys.stdin.read().split()
k = int(words[0])
strings = words[1:1 + k]
print(min(len(s) for s in strings) if strings else 0)
