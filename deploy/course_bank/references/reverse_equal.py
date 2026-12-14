import sys

text = sys.stdin.read().strip()
print(1 if text == text[::-1] else 0)
