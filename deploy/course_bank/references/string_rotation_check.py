import sys

lines = sys.stdin.read().splitlines()
a = lines[0] if lines else ''
b = lines[1] if len(lines) > 1 else ''
print(1 if len(a) == len(b) and b in a + a else 0)
