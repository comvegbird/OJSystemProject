import sys
data = list(map(int, sys.stdin.buffer.read().split()))
values = data[1:1 + data[0]]
if 0 in values:
    print(0)
else:
    import math
    g = values[0]
    for value in values[1:]:
        g = math.gcd(g, value)
    print(g)
