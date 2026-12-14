import sys
lines = sys.stdin.read().splitlines()
a = lines[0] if lines else ''
b = lines[1] if len(lines) > 1 else ''
print(len(set(a) & set(b)))
