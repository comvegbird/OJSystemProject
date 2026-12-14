import sys
n, k = map(int, sys.stdin.read().split())
print(''.join(str(value) for value in range(n, 0, -1)))
