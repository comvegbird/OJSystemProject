import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1:1 + n]
if n <= 2:
    print(1)
    raise SystemExit
difference = values[1] - values[0]
ok = all(values[i] - values[i - 1] == difference for i in range(2, n))
print(1 if ok else 0)
