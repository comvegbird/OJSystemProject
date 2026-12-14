import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1:1 + n]
evens = sum(1 for value in values if value % 2 == 0)
odds = n - evens
print(evens * (evens - 1) // 2 + odds * (odds - 1) // 2)
