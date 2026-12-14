import sys
lines = sys.stdin.read().splitlines()
a = lines[0] if lines else ''
b = lines[1] if len(lines) > 1 else ''
print(1 if set(a) == set(b) else 0)
