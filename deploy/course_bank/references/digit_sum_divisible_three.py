import sys

n = int(sys.stdin.read().split()[0])
total = sum(int(char) for char in str(n))
print(1 if total % 3 == 0 else 0)
