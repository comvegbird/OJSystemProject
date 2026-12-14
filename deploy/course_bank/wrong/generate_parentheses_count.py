import sys
n = int(sys.stdin.read().split()[0])
print(pow(2, n, 1000000007) if n else 1)
