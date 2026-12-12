from array import array
import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
weight = [data[1+i*n:1+(i+1)*n] for i in range(n)]
if n == 1:
    print(0)
    raise SystemExit
inf = 10**15
dp = array('q', [inf]) * ((1 << n) * n)
dp[n] = 0  # mask 1, endpoint 0
for mask in range(1, 1 << n, 2):
    if mask & (1 << (n-1)) and mask != (1 << n) - 1:
        continue
    base = mask * n
    remaining = ((1 << n) - 1) ^ mask
    for u in range(n):
        current = dp[base + u]
        if current == inf:
            continue
        bits = remaining
        while bits:
            bit = bits & -bits
            bits -= bit
            v = bit.bit_length() - 1
            w = weight[u][v]
            if w >= 0:
                pos = (mask | bit) * n + v
                dp[pos] = min(dp[pos], current + w)
result = dp[((1 << n) - 1) * n + n - 1]
print(-1 if result == inf else result)
