import sys
words = sys.stdin.read().split()
k = int(words[0])
dictionary = set(words[1:1 + k])
text = words[1 + k] if len(words) > 1 + k else ''
print(1 if text in dictionary else 0)
