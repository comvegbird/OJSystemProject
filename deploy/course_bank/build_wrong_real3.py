"""Replace placeholder wrong solutions with realistic typical mistakes (batch 3)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SOURCES = {
    'connected_components': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
print(max(1, n - m))
''',
    'topo_cycle': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
print(1 if m >= n else 0)
''',
    'bipartite_check': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
degree = [0] * (n + 1)
for i in range(m):
    degree[data[2 + 2 * i]] += 1
    degree[data[3 + 2 * i]] += 1
print(1 if all(value % 2 == 0 for value in degree[1:]) else 0)
''',
    'undirected_cycle': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
print(1 if m >= n else 0)
''',
    'floyd_shortest': '''import sys
import heapq
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
matrix = [[data[1 + i * n + j] for j in range(n)] for i in range(n)]
dist = [10 ** 18] * n
dist[0] = 0
heap = [(0, 0)]
while heap:
    current, node = heapq.heappop(heap)
    if current > dist[node]:
        continue
    for nxt in range(n):
        weight = matrix[node][nxt]
        if nxt != node and weight >= 0 and current + weight < dist[nxt]:
            dist[nxt] = current + weight
            heapq.heappush(heap, (dist[nxt], nxt))
print(sum(value for value in dist[1:] if value < 10 ** 18))
''',
    'is_tree_check': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
print(1 if m == n - 1 else 0)
''',
    'euler_path_exists': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
degree = [0] * (n + 1)
for i in range(m):
    degree[data[2 + 2 * i]] += 1
    degree[data[3 + 2 * i]] += 1
print(1 if sum(1 for value in degree if value % 2) <= 2 else 0)
''',
    'bellman_ford_negative': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
m = data[1]
print(1 if any(data[4 + 3 * i] < 0 for i in range(m)) else 0)
''',
    'dijkstra_path_count': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(data[1])
''',
    'tree_height': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(max(1, n // 2))
''',
    'leaf_count': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(n - 1 if n > 1 else 1)
''',
    'tree_diameter': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
parents = [0] * (n + 1)
for i in range(m):
    u, v = data[2 + 2 * i], data[3 + 2 * i]
    parents[v] = u
depth = [0] * (n + 1)
for node in range(1, n + 1):
    depth[node] = depth[parents[node]] + 1
print(2 * (max(depth) - 1))
''',
    'tree_path_sum_exists': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, target = data[0], data[1]
values = data[2 + n:2 + 2 * n]
print(1 if sum(values) == target else 0)
''',
    'tree_leaf_sum': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1 + n:1 + 2 * n]
print(sum(values))
''',
    'tree_lca': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, q = data[0], data[1]
index = 2 + n
total = 0
for i in range(q):
    u, v = data[index + 2 * i], data[index + 2 * i + 1]
    total += min(u, v)
print(total)
''',
    'next_greater': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(sum(data[1:1 + n]))
''',
    'stack_sequence_valid': '''import sys
sys.stdin.buffer.read()
print('YES')
''',
    'parentheses_score': '''import sys
text = sys.stdin.read().strip()
print(len(text) // 2)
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
