import sys

text = sys.stdin.read().strip()
depth = 0
best = 0
for char in text:
    depth += 1 if char == '(' else -1
    if depth < 0:
        print(-1)
        raise SystemExit
    if depth > best:
        best = depth
print(best if depth == 0 else -1)
