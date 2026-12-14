import sys

lines = sys.stdin.read().splitlines()
rows = [line.strip() for line in lines if line.strip()]
rows = rows[:9]
rows_seen = [set() for _ in range(9)]
cols_seen = [set() for _ in range(9)]
boxes_seen = [set() for _ in range(9)]
ok = True
for i in range(9):
    for j in range(9):
        char = rows[i][j]
        if char == '.':
            continue
        box = (i // 3) * 3 + j // 3
        if char in rows_seen[i] or char in cols_seen[j] or char in boxes_seen[box]:
            ok = False
        rows_seen[i].add(char)
        cols_seen[j].add(char)
        boxes_seen[box].add(char)
print(1 if ok else 0)
