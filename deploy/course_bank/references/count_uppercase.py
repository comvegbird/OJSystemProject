import sys

text = sys.stdin.read().strip()
print(sum(1 for char in text if 'A' <= char <= 'Z'))
