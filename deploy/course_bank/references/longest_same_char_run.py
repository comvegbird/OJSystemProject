import sys

text = sys.stdin.read().strip()
best = 0
current = 0
previous = ''
for char in text:
    if char == previous:
        current += 1
    else:
        current = 1
        previous = char
    if current > best:
        best = current
print(best)
