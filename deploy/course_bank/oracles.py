"""Deliberately simple small-input oracles, independent of the fast references."""
from collections import deque
from functools import lru_cache
from itertools import combinations, permutations


def expected(key, text):
    parts = text.split()
    if key == 'grid_paths':
        n, m = map(int, parts[:2])
        rows = parts[2:]
        @lru_cache(None)
        def paths(i, j):
            if i >= n or j >= m or rows[i][j] == '#':
                return 0
            return 1 if (i, j) == (n-1, m-1) else paths(i+1, j) + paths(i, j+1)
        return str(paths(0, 0) % 1000000007)
    a = list(map(int, parts))
    if key == 'span':
        return str(max(a[1:]) - min(a[1:]))
    if key == 'gcd':
        g = 0
        for value in a[1:]:
            while value:
                g, value = value, g % value
        return str(g)
    if key == 'binary_search':
        n, q = a[:2]
        values = a[2:2+n]
        return '\n'.join(str(values.index(x)+1 if x in values else -1) for x in a[2+n:2+n+q])
    if key == 'distinct':
        values = sorted(a[1:])
        return str(sum(i == 0 or value != values[i-1] for i, value in enumerate(values)))
    if key == 'max_subarray':
        values = a[1:]
        return str(max(sum(values[i:j]) for i in range(len(values)) for j in range(i+1, len(values)+1)))
    if key == 'inversions':
        values = a[1:]
        return str(sum(values[i] > values[j] for i in range(len(values)) for j in range(i+1, len(values))))
    if key == 'lis':
        values = a[1:]
        return str(max(len(indices) for size in range(len(values)+1)
                       for indices in combinations(range(len(values)), size)
                       if all(values[indices[i]] < values[indices[i+1]] for i in range(len(indices)-1))))
    if key in ('activity', 'weighted_activity'):
        width = 2 if key == 'activity' else 3
        rows = [a[i:i+width] for i in range(1, len(a), width)]
        best = 0
        for mask in range(1 << len(rows)):
            selected = sorted(rows[i] for i in range(len(rows)) if mask >> i & 1)
            if all(selected[i][1] <= selected[i+1][0] for i in range(len(selected)-1)):
                best = max(best, len(selected) if width == 2 else sum(row[2] for row in selected))
        return str(best)
    if key == 'union_length':
        rows = [a[i:i+2] for i in range(1, len(a), 2)]
        endpoints = sorted({x for row in rows for x in row})
        return str(sum(y-x for x, y in zip(endpoints, endpoints[1:])
                       if any(l <= x and y <= r for l, r in rows)))
    if key == 'knapsack':
        n, capacity = a[:2]
        rows = [a[2+2*i:4+2*i] for i in range(n)]
        return str(max(sum(rows[i][1] for i in range(n) if mask >> i & 1)
                       for mask in range(1 << n)
                       if sum(rows[i][0] for i in range(n) if mask >> i & 1) <= capacity))
    if key == 'coin_change':
        n, amount = a[:2]
        queue = deque([(0, 0)])
        seen = {0}
        while queue:
            current, steps = queue.popleft()
            if current == amount:
                return str(steps)
            for coin in a[2:2+n]:
                nxt = current + coin
                if nxt <= amount and nxt not in seen:
                    seen.add(nxt)
                    queue.append((nxt, steps+1))
        return '-1'
    if key in ('bfs', 'dijkstra'):
        n, m, s, t = a[:4]
        width = 2 if key == 'bfs' else 3
        edges = [a[4+i*width:4+(i+1)*width] for i in range(m)]
        if width == 2:
            edges = [[u, v, 1] for u, v in edges] + [[v, u, 1] for u, v in edges]
        dist = [10**20] * (n+1)
        dist[s] = 0
        for _ in range(n-1):
            for u, v, w in edges:
                dist[v] = min(dist[v], dist[u] + w)
        return str(-1 if dist[t] >= 10**20 else dist[t])
    if key == 'mst':
        n, m = a[:2]
        edges = [a[2+i*3:5+i*3] for i in range(m)]
        costs = []
        for chosen in combinations(edges, n-1):
            connected = {1}
            while True:
                grown = connected | {v for u, v, _ in chosen if u in connected} | {u for u, v, _ in chosen if v in connected}
                if grown == connected:
                    break
                connected = grown
            if len(connected) == n:
                costs.append(sum(w for _, _, w in chosen))
        return str(min(costs) if costs else -1)
    if key == 'queens':
        n = a[0]
        def place(row, cols, down, up):
            if row == n:
                return 1
            total = 0
            for col in range(n):
                if col not in cols and row-col not in down and row+col not in up:
                    total += place(row+1, cols | {col}, down | {row-col}, up | {row+col})
            return total
        return str(place(0, set(), set(), set()))
    if key == 'hamilton':
        n = a[0]
        if n == 1:
            return '0'
        weights = [a[1+i*n:1+(i+1)*n] for i in range(n)]
        totals = []
        for middle in permutations(range(1, n-1)):
            path = (0,) + middle + (n-1,)
            costs = [weights[path[i]][path[i+1]] for i in range(n-1)]
            if all(w >= 0 for w in costs):
                totals.append(sum(costs))
        return str(min(totals) if totals else -1)
    raise ValueError(key)
