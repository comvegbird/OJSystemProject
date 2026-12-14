import sys
lines = sys.stdin.read().splitlines()
text = lines[0] if lines else ''
char = lines[1] if len(lines) > 1 else ''
print(text.lower().count(char.lower()) if char else 0)
