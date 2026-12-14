import sys
rows = [line.strip() for line in sys.stdin.read().splitlines() if line.strip()][:9]
ok = True
for column in range(9):
    digits = [rows[row][column] for row in range(9) if rows[row][column] != '.']
    if len(digits) != len(set(digits)):
        ok = False
print(1 if ok else 0)
