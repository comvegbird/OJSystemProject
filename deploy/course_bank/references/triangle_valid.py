import sys

a, b, c = sorted(map(int, sys.stdin.read().split()))
print(1 if a + b > c else 0)
