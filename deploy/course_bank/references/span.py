import sys

a = list(map(int, sys.stdin.buffer.read().split()))
values = a[1:]
print(max(values) - min(values))
