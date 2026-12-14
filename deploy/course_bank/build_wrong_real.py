"""Replace placeholder wrong solutions with realistic typical mistakes (batch 1)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SOURCES = {
    'gcd': '''import sys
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
''',
    'binary_search': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, q = data[0], data[1]
values = data[2:2 + n]
queries = data[2 + n:2 + n + q]
position = {}
for index, value in enumerate(values, 1):
    position[value] = index
print('\\n'.join(str(position.get(value, -1)) for value in queries))
''',
    'distinct': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1:1 + n]
print(1 + sum(1 for i in range(1, n) if values[i] != values[i - 1]))
''',
    'max_subarray': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(sum(data[1:]))
''',
    'inversions': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1:1 + n]
print(sum(1 for i in range(1, n) if values[i - 1] > values[i]))
''',
    'activity': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
rows = sorted((data[1 + 2 * i], data[2 + 2 * i]) for i in range(n))
count = 0
end = -1
for start, stop in rows:
    if start >= end:
        count += 1
        end = stop
print(count)
''',
    'knapsack': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, capacity = data[0], data[1]
dp = [0] * (capacity + 1)
for i in range(n):
    weight, value = data[2 + 2 * i], data[3 + 2 * i]
    for current in range(weight, capacity + 1):
        dp[current] = max(dp[current], dp[current - weight] + value)
print(dp[capacity])
''',
    'coin_change': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, amount = data[0], data[1]
coins = sorted(data[2:2 + n], reverse=True)
count = 0
for coin in coins:
    while amount >= coin:
        amount -= coin
        count += 1
print(count if amount == 0 else -1)
''',
    'lis': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1:1 + n]
best = current = 1
for i in range(1, n):
    current = current + 1 if values[i] > values[i - 1] else 1
    best = max(best, current)
print(best)
''',
    'grid_paths': '''import sys
words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
dp = [[0] * m for _ in range(n)]
for i in range(n):
    for j in range(m):
        dp[i][j] = 1 if i == 0 and j == 0 else (dp[i - 1][j] if i else 0) + (dp[i][j - 1] if j else 0)
print(dp[-1][-1] % 1000000007)
''',
    'bfs': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m, s, t = data[:4]
graph = [[] for _ in range(n + 1)]
for i in range(m):
    u, v = data[4 + 2 * i], data[5 + 2 * i]
    graph[u].append(v)
    graph[v].append(u)
best = [10 ** 9]

def visit(node, seen, depth):
    if node == t:
        best[0] = min(best[0], depth)
        return
    for nxt in graph[node]:
        if nxt not in seen:
            visit(nxt, seen | {nxt}, depth + 1)

visit(s, {s}, 0)
print(-1 if best[0] == 10 ** 9 else best[0])
''',
    'queens': '''import sys
n = int(sys.stdin.read().split()[0])
print(2 ** n)
''',
    'dijkstra': '''import sys
from collections import deque
data = list(map(int, sys.stdin.buffer.read().split()))
n, m, s, t = data[:4]
graph = [[] for _ in range(n + 1)]
for i in range(m):
    u, v, w = data[4 + 3 * i], data[5 + 3 * i], data[6 + 3 * i]
    graph[u].append(v)
dist = [-1] * (n + 1)
dist[s] = 0
queue = deque([s])
while queue:
    node = queue.popleft()
    for nxt in graph[node]:
        if dist[nxt] < 0:
            dist[nxt] = dist[node] + 1
            queue.append(nxt)
print(dist[t])
''',
    'mst': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
total = sum(data[5 + 3 * i] for i in range(m))
print(total // max(1, n - 1) if m >= n - 1 else -1)
''',
    'hamilton': '''import sys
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
''',
    'even_pairs': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(n * (n - 1) // 2)
''',
    'kth_smallest': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, k = data[0], data[1]
values = sorted(data[2:2 + n], reverse=True)
print(values[k - 1])
''',
    'island_count': '''import sys
words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
rows = words[2:2 + n]
print(sum(row.count('1') for row in rows) // 4)
''',
    'min_rooms': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(len({data[1 + 2 * i] for i in range(n)}))
''',
    'two_sum_count': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(n * (n - 1) // 2)
''',
    'count_primes': '''import sys
n = int(sys.stdin.read().split()[0])
print(max(0, (n + 1) // 2))
''',
}


def main():
    bank = {problem['key'] for problem in json.loads(
        (ROOT / 'generated' / 'bank.json').read_text(encoding='utf-8'))}
    replaced = 0
    for key, source in SOURCES.items():
        if key not in bank:
            print('skip unknown', key)
            continue
        (ROOT / 'wrong' / (key + '.py')).write_text(source, encoding='utf-8')
        replaced += 1
    print(f'replaced {replaced} wrong solutions')


if __name__ == '__main__':
    main()
