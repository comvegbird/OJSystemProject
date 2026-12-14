import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1:1 + n]
product = 1
for value in values:
    product *= value
print(sum(product // value for value in values) % 1000000007)
