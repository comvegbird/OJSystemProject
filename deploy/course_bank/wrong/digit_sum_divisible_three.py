import sys
n = int(sys.stdin.read().split()[0])
print(1 if n % 9 == 0 else 0)
