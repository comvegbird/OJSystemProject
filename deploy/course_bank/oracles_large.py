"""Independent efficient checks for the 36 large test cases."""
from bisect import bisect_left, bisect_right
from collections import deque
from functools import lru_cache, reduce
import heapq
import math

from oracles import expected as small_expected


def expected(key, text):
    words = text.split()
    if key == 'grid_paths':
        n, m = map(int, words[:2])
        rows = words[2:]
        table = [[0] * m for _ in range(n)]
        for i in range(n):
            for j in range(m):
                if rows[i][j] == '#':
                    continue
                if i == j == 0:
                    table[i][j] = 1
                else:
                    table[i][j] = ((table[i-1][j] if i else 0) + (table[i][j-1] if j else 0)) % 1000000007
        return str(table[-1][-1])
    a = list(map(int, words))
    if key == 'span':
        ordered = sorted(a[1:])
        return str(ordered[-1] - ordered[0])
    if key == 'gcd':
        return str(reduce(math.gcd, a[1:], 0))
    if key == 'binary_search':
        n, q = a[:2]
        positions = {}
        for i, v in enumerate(a[2:2+n], 1):
            positions.setdefault(v, i)
        return '\n'.join(str(positions.get(v, -1)) for v in a[2+n:2+n+q])
    if key == 'distinct':
        ordered = sorted(a[1:])
        return str(1 + sum(x != y for x, y in zip(ordered, ordered[1:])))
    if key == 'max_subarray':
        prefix = minimum = 0
        best = -10**30
        for value in a[1:]:
            prefix += value
            best = max(best, prefix - minimum)
            minimum = min(minimum, prefix)
        return str(best)
    if key == 'activity':
        rows = sorted((a[i], a[i+1]) for i in range(1, len(a), 2))
        starts = [x[0] for x in rows]
        dp = [0] * (len(rows)+1)
        for i in range(len(rows)-1, -1, -1):
            nxt = bisect_left(starts, rows[i][1], i+1)
            dp[i] = max(dp[i+1], 1 + dp[nxt])
        return str(dp[0])
    if key == 'inversions':
        values = a[1:]
        unique = sorted(set(values))
        tree = [0] * (len(unique)+1)
        result = 0
        for value in reversed(values):
            rank = bisect_left(unique, value)+1
            j = rank-1
            while j:
                result += tree[j]
                j -= j & -j
            while rank < len(tree):
                tree[rank] += 1
                rank += rank & -rank
        return str(result)
    if key == 'union_length':
        events = []
        for i in range(1, len(a), 2):
            events.extend(((a[i], 1), (a[i+1], -1)))
        events.sort()
        active = total = 0
        prev = events[0][0]
        for point, delta in events:
            if active:
                total += point-prev
            active += delta
            prev = point
        return str(total)
    if key == 'weighted_activity':
        events = []
        for i in range(1, len(a), 3):
            start, end, value = a[i:i+3]
            idx = (i-1)//3
            events.extend(((start, 1, idx, value), (end, 0, idx, value)))
        events.sort()
        candidates = [0] * a[0]
        best = 0
        for _, typ, idx, value in events:
            if typ:
                candidates[idx] = best + value
            else:
                best = max(best, candidates[idx])
        return str(best)
    if key == 'knapsack':
        n, cap = a[:2]
        old = [0] * (cap+1)
        for i in range(n):
            w, v = a[2+2*i:4+2*i]
            old = [max(old[c], old[c-w]+v) if c >= w else old[c] for c in range(cap+1)]
        return str(old[-1])
    if key == 'lis':
        values = a[1:]
        ranks = {v: i+1 for i, v in enumerate(sorted(set(values)))}
        tree = [0] * (len(ranks)+1)
        for value in values:
            rank = ranks[value]
            j = rank-1
            best = 0
            while j:
                best = max(best, tree[j])
                j -= j & -j
            while rank < len(tree):
                tree[rank] = max(tree[rank], best+1)
                rank += rank & -rank
        return str(max(tree))
    if key == 'coin_change':
        n, amount = a[:2]
        dp = [amount+1] * (amount+1)
        dp[0] = 0
        for coin in a[2:2+n]:
            for x in range(coin, amount+1):
                dp[x] = min(dp[x], dp[x-coin]+1)
        return str(-1 if dp[-1] > amount else dp[-1])
    if key == 'bfs':
        n, m, start, target = a[:4]
        graph = [set() for _ in range(n+1)]
        for i in range(m):
            u, v = a[4+2*i:6+2*i]
            graph[u].add(v)
            graph[v].add(u)
        seen = {start}
        frontier = {start}
        distance = 0
        while frontier:
            if target in frontier:
                return str(distance)
            frontier = set().union(*(graph[u] for u in frontier)) - seen
            seen |= frontier
            distance += 1
        return '-1'
    if key == 'queens':
        return small_expected(key, text)
    if key == 'dijkstra':
        n, m, start, target = a[:4]
        graph = [[] for _ in range(n+1)]
        for i in range(m):
            u, v, w = a[4+3*i:7+3*i]
            graph[u].append((v, w))
        inf = 10**30
        dist = [inf]*(n+1)
        dist[start] = 0
        queue = deque([start])
        in_queue = {start}
        while queue:
            u = queue.popleft()
            in_queue.remove(u)
            for v, w in graph[u]:
                if dist[v] > dist[u]+w:
                    dist[v] = dist[u]+w
                    if v not in in_queue:
                        queue.append(v)
                        in_queue.add(v)
        return str(-1 if dist[target] == inf else dist[target])
    if key == 'mst':
        n, m = a[:2]
        graph = [[] for _ in range(n+1)]
        for i in range(m):
            u, v, w = a[2+3*i:5+3*i]
            graph[u].append((w, v))
            graph[v].append((w, u))
        seen = set()
        queue = [(0, 1)]
        total = 0
        while queue:
            weight, u = heapq.heappop(queue)
            if u in seen:
                continue
            seen.add(u)
            total += weight
            for edge in graph[u]:
                if edge[1] not in seen:
                    heapq.heappush(queue, edge)
        return str(total if len(seen) == n else -1)
    if key == 'hamilton':
        n = a[0]
        weights = [a[1+i*n:1+(i+1)*n] for i in range(n)]
        complete = (1 << n)-1
        inf = 10**15
        @lru_cache(None)
        def solve(mask, u):
            if mask == complete:
                return 0 if u == n-1 else inf
            result = inf
            for v in range(1, n):
                if mask >> v & 1 or weights[u][v] < 0 or v == n-1 and mask | (1 << v) != complete:
                    continue
                result = min(result, weights[u][v] + solve(mask | (1 << v), v))
            return result
        result = solve(1, 0)
        return str(-1 if result >= inf else result)
    raise ValueError(key)
