import sys

text = sys.stdin.read().strip()
best = current = 0
for char in text:
    if char == '1':
        current += 1
        if current > best:
            best = current
    else:
        current = 0
print(best)
