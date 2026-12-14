import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
rows = sorted(((data[1 + 3 * i], data[2 + 3 * i], data[3 + 3 * i]) for i in range(n)),
              key=lambda row: -row[2])
chosen = []
total = 0
for start, stop, value in rows:
    if all(stop <= s or start >= e for s, e, _ in chosen):
        chosen.append((start, stop, value))
        total += value
print(total)
