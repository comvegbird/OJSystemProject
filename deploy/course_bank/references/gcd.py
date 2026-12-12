import math
import sys

a = list(map(int, sys.stdin.buffer.read().split()))
g = 0
for value in a[1:]:
    g = math.gcd(g, value)
print(g)
