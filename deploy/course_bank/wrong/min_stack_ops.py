import sys
lines = sys.stdin.read().splitlines()
q = int(lines[0].strip())
total = 0
for line in lines[1:1 + q]:
    parts = line.split()
    if parts[0] == 'push':
        total += int(parts[1])
print(total)
