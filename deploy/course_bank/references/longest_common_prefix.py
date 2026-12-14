import sys

lines = sys.stdin.read().splitlines()
k = int(lines[0].strip()) if lines else 0
strings = [lines[1 + i] if 1 + i < len(lines) else '' for i in range(k)]
limit = min((len(s) for s in strings), default=0)
length = 0
while length < limit and all(s[length] == strings[0][length] for s in strings[1:]):
    length += 1
print(length)
