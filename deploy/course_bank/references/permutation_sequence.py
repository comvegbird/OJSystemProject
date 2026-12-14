import sys

n, k = map(int, sys.stdin.read().split())
factorial = [1] * (n + 1)
for i in range(1, n + 1):
    factorial[i] = factorial[i - 1] * i
digits = list(range(1, n + 1))
k -= 1
answer = []
for remaining in range(n, 0, -1):
    block = factorial[remaining - 1]
    index = k // block
    k %= block
    answer.append(str(digits.pop(index)))
print(''.join(answer))
