import sys

n = int(sys.stdin.read().split()[0])
result = 0
while n:
    result = result * 10 + n % 10
    n //= 10
print(result)
