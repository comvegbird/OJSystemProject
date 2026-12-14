import sys
text = sys.stdin.read().strip()
print(text.count(' ') + 1 if text else 0)
