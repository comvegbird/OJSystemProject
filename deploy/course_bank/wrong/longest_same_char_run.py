import sys
text = sys.stdin.read().strip()
print(text.count(text[0]) if text else 0)
