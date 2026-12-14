import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
weights = [data[1 + i * n:1 + (i + 1) * n] for i in range(n)]
if n == 1:
    print(0)
    raise SystemExit
seen = {0}
node = 0
total = 0
for _ in range(n - 1):
    nxt = min((w, j) for j, w in enumerate(weights[node]) if j not in seen and w >= 0)
    total += nxt[0]
    node = nxt[1]
    seen.add(node)
print(total if node == n - 1 else -1)
