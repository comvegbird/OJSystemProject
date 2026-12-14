"""Independent efficient checks for the 36 large test cases."""
from bisect import bisect_left, bisect_right
from collections import Counter, OrderedDict, deque
from math import comb, factorial as math_factorial
from functools import lru_cache, reduce
import heapq
import sys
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
    if key == 'bracket_depth':
        depth = best = 0
        for ch in text.strip():
            depth += 1 if ch == '(' else -1
            if depth < 0:
                return '-1'
            best = max(best, depth)
        return str(best if depth == 0 else -1)
    if key == 'island_count':
        n, m = map(int, words[:2])
        rows = words[2:2+n]
        seen = bytearray(n * m)
        total = 0
        for i in range(n):
            for j in range(m):
                index = i * m + j
                if rows[i][j] == '1' and not seen[index]:
                    total += 1
                    stack = [index]
                    seen[index] = 1
                    while stack:
                        cur = stack.pop()
                        x, y = divmod(cur, m)
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            nx, ny = x + dx, y + dy
                            if 0 <= nx < n and 0 <= ny < m and rows[nx][ny] == '1':
                                nxt = nx * m + ny
                                if not seen[nxt]:
                                    seen[nxt] = 1
                                    stack.append(nxt)
        return str(total)
    if key == 'max_frequency_char':
        counts = Counter(text.strip())
        return str(max(counts.values()) if counts else 0)
    if key == 'bracket_types':
        pairs = {')': '(', ']': '[', '}': '{'}
        stack = []
        for char in text.strip():
            if char in '([{':
                stack.append(char)
            elif not stack or stack[-1] != pairs[char]:
                return 'NO'
            else:
                stack.pop()
        return 'YES' if not stack else 'NO'
    if key == 'longest_common_prefix':
        lines = text.splitlines()
        k = int(lines[0].strip()) if lines else 0
        strings = [lines[1 + i] if 1 + i < len(lines) else '' for i in range(k)]
        if not strings:
            return '0'
        limit = min(len(s) for s in strings)
        first = strings[0]
        length = 0
        while length < limit and all(s[length] == first[length] for s in strings[1:]):
            length += 1
        return str(length)
    if key == 'palindrome_normalize':
        chars = [char.lower() for char in text.rstrip('\n') if char.isalnum()]
        left, right = 0, len(chars) - 1
        while left < right:
            if chars[left] != chars[right]:
                return '0'
            left += 1
            right -= 1
        return '1'
    if key == 'longest_same_char_run':
        best = current = 0
        previous = ''
        for char in text.strip():
            if char == previous:
                current += 1
            else:
                current = 1
                previous = char
            best = max(best, current)
        return str(best)
    if key == 'count_vowels':
        return str(sum(1 for char in text if char in 'aeiou'))
    if key == 'maze_reachable':
        n, m = map(int, words[:2])
        rows = words[2:2 + n]
        if rows[0][0] == '#' or rows[n - 1][m - 1] == '#':
            return '0'
        seen = bytearray(n * m)
        seen[0] = 1
        queue = deque([0])
        while queue:
            cur = queue.popleft()
            x, y = divmod(cur, m)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < n and 0 <= ny < m and rows[nx][ny] == '.':
                    nxt = nx * m + ny
                    if not seen[nxt]:
                        seen[nxt] = 1
                        queue.append(nxt)
        return '1' if seen[n * m - 1] else '0'
    if key == 'parentheses_score':
        stack = [0]
        for char in text.strip():
            if char == '(':
                stack.append(0)
            else:
                value = stack.pop()
                stack[-1] += 1 if value == 0 else 2 * value
        return str(stack[0])
    if key == 'maze_shortest_path':
        n, m = map(int, words[:2])
        rows = words[2:2 + n]
        if rows[0][0] == '#' or rows[n - 1][m - 1] == '#':
            return '-1'
        seen = bytearray(n * m)
        dist = [0] * (n * m)
        seen[0] = 1
        queue = deque([0])
        while queue:
            cur = queue.popleft()
            x, y = divmod(cur, m)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < n and 0 <= ny < m and rows[nx][ny] == '.':
                    nxt = nx * m + ny
                    if not seen[nxt]:
                        seen[nxt] = 1
                        dist[nxt] = dist[cur] + 1
                        queue.append(nxt)
        return str(dist[n * m - 1] if seen[n * m - 1] else -1)
    if key == 'min_stack_ops':
        lines = text.splitlines()
        q = int(lines[0].strip())
        stack = []
        total = 0
        for line in lines[1:1 + q]:
            items = line.split()
            if items[0] == 'push':
                stack.append(int(items[1]))
            elif items[0] == 'pop':
                stack.pop()
            else:
                total += min(stack)
        return str(total)
    if key == 'word_search':
        n, m = map(int, words[:2])
        grid = words[2:2 + n]
        word = words[2 + n]
        def find(x, y, index, used):
            if index == len(word):
                return True
            if not (0 <= x < n and 0 <= y < m) or (x, y) in used or grid[x][y] != word[index]:
                return False
            used.add((x, y))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if find(x + dx, y + dy, index + 1, used):
                    return True
            used.discard((x, y))
            return False
        for i in range(n):
            for j in range(m):
                if find(i, j, 0, set()):
                    return '1'
        return '0'
    if key == 'island_perimeter':
        n, m = map(int, words[:2])
        rows = words[2:2 + n]
        total = 0
        for i in range(n):
            for j in range(m):
                if rows[i][j] == '1':
                    total += 4
                    if i and rows[i - 1][j] == '1':
                        total -= 2
                    if j and rows[i][j - 1] == '1':
                        total -= 2
        return str(total)
    if key == 'permutations_dup':
        counts = Counter(text.strip())
        result = math_factorial(sum(counts.values()))
        for value in counts.values():
            result //= math_factorial(value)
        return str(result % 1000000007)
    if key == 'max_consecutive_ones':
        return str(max((len(run) for run in text.strip().split('0')), default=0))
    if key in ('edit_distance', 'lcs_length'):
        lines = text.splitlines()
        first = lines[0] if lines else ''
        second = lines[1] if len(lines) > 1 else ''
        n, m = len(first), len(second)
        previous = list(range(m + 1)) if key == 'edit_distance' else [0] * (m + 1)
        for i in range(1, n + 1):
            current = [i] + [0] * m if key == 'edit_distance' else [0] * (m + 1)
            for j in range(1, m + 1):
                if first[i - 1] == second[j - 1]:
                    current[j] = previous[j - 1] if key == 'edit_distance' else previous[j - 1] + 1
                elif key == 'edit_distance':
                    current[j] = min(previous[j], current[j - 1], previous[j - 1]) + 1
                else:
                    current[j] = max(previous[j], current[j - 1])
            previous = current
        return str(previous[m])
    if key == 'rpn_eval':
        stack = []
        for token in text.split():
            if token in ('+', '-', '*'):
                b = stack.pop()
                a = stack.pop()
                stack.append(a + b if token == '+' else a - b if token == '-' else a * b)
            else:
                stack.append(int(token))
        return str(stack[0])
    if key == 'first_unique_char':
        counts = Counter(text.strip())
        for index, char in enumerate(text.strip()):
            if counts[char] == 1:
                return str(index)
        return '-1'
    if key == 'maze_path_count':
        n, m = map(int, words[:2])
        rows = words[2:2 + n]
        dp = [0] * m
        for i in range(n):
            for j in range(m):
                if rows[i][j] == '#':
                    dp[j] = 0
                elif i == 0 and j == 0:
                    dp[j] = 1
                elif i == 0:
                    dp[j] = dp[j - 1]
                elif j > 0:
                    dp[j] = (dp[j] + dp[j - 1]) % 1000000007
        return str(dp[m - 1])
    if key == 'valid_sudoku':
        rows = [line.strip() for line in text.splitlines() if line.strip()][:9]
        seen = set()
        ok = True
        for i in range(9):
            for j in range(9):
                char = rows[i][j]
                if char == '.':
                    continue
                keys = (('r', i, char), ('c', j, char), ('b', i // 3, j // 3, char))
                if any(item in seen for item in keys):
                    ok = False
                seen.update(keys)
        return '1' if ok else '0'
    if key == 'valid_anagram':
        lines = text.splitlines()
        first = lines[0] if lines else ''
        second = lines[1] if len(lines) > 1 else ''
        return '1' if Counter(first) == Counter(second) else '0'
    if key == 'string_rotation_check':
        lines = text.splitlines()
        first = lines[0] if lines else ''
        second = lines[1] if len(lines) > 1 else ''
        return '1' if len(first) == len(second) and second in first + first else '0'
    if key == 'word_break':
        words = text.split()
        k = int(words[0])
        dictionary = set(words[1:1 + k])
        target = words[1 + k] if len(words) > 1 + k else ''
        max_len = max((len(word) for word in dictionary), default=0)
        n = len(target)
        dp = [False] * (n + 1)
        dp[0] = True
        for i in range(1, n + 1):
            for length in range(1, min(max_len, i) + 1):
                if dp[i - length] and target[i - length:i] in dictionary:
                    dp[i] = True
                    break
        return '1' if dp[n] else '0'
    if key == 'longest_palindromic_subseq':
        text_value = text.strip()
        n = len(text_value)
        if n == 0:
            return '0'
        table = [[0] * n for _ in range(n)]
        for i in range(n - 1, -1, -1):
            table[i][i] = 1
            for j in range(i + 1, n):
                if text_value[i] == text_value[j]:
                    table[i][j] = (table[i + 1][j - 1] if i + 1 <= j - 1 else 0) + 2
                else:
                    table[i][j] = max(table[i + 1][j], table[i][j - 1])
        return str(table[0][n - 1])
    if key == 'count_words':
        return str(len(text.split()))
    if key == 'count_uppercase':
        return str(sum(1 for char in text if 'A' <= char <= 'Z'))
    if key == 'reverse_equal':
        value = text.strip()
        return '1' if value == value[::-1] else '0'
    if key in ('count_char', 'first_position'):
        lines = text.splitlines()
        text_value = lines[0] if lines else ''
        char = lines[1] if len(lines) > 1 else ''
        if key == 'count_char':
            return str(text_value.count(char) if char else 0)
        return str(text_value.find(char) if char else -1)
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
    if key == 'even_pairs':
        values = a[1:]
        evens = sum(1 for v in values if v % 2 == 0)
        odds = len(values) - evens
        return str(evens * (evens - 1) // 2 + odds * (odds - 1) // 2)
    if key == 'kth_smallest':
        n, k = a[:2]
        return str(sorted(a[2:2+n])[k-1])
    if key == 'min_rooms':
        events = []
        for i in range(a[0]):
            s, e = a[1 + 2*i], a[2 + 2*i]
            events.append((s, 1))
            events.append((e, -1))
        events.sort(key=lambda item: (item[0], item[1]))
        current = best = 0
        for _, delta in events:
            current += delta
            best = max(best, current)
        return str(best)
    if key == 'subarray_sum_count':
        n, k = a[:2]
        values = a[2:2 + n]
        seen = {0: 1}
        prefix = 0
        total = 0
        for value in values:
            prefix += value
            total += seen.get(prefix - k, 0)
            seen[prefix] = seen.get(prefix, 0) + 1
        return str(total)
    if key == 'two_sum_sorted':
        n, target = a[:2]
        values = a[2:2 + n]
        left, right = 0, n - 1
        while left < right:
            total = values[left] + values[right]
            if total == target:
                return '1'
            if total < target:
                left += 1
            else:
                right -= 1
        return '0'
    if key == 'remove_duplicates_sorted':
        return str(len(set(a[1:])))
    if key == 'merge_intervals':
        n = a[0]
        rows = sorted((a[1 + 2*i], a[2 + 2*i]) for i in range(n))
        count = 0
        current_right = None
        for left, right in rows:
            if current_right is None or left > current_right:
                count += 1
                current_right = right
            elif right > current_right:
                current_right = right
        return str(count)
    if key == 'fib_mod':
        n = a[0]
        def fib(k):
            if k == 0:
                return 0, 1
            x, y = fib(k >> 1)
            c = x * ((2 * y - x) % 1000000007) % 1000000007
            d = (x * x + y * y) % 1000000007
            return (d, (c + d) % 1000000007) if k & 1 else (c, d)
        return str(fib(n)[0])
    if key == 'connected_components':
        n, m = a[:2]
        parent = list(range(n + 1))
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for i in range(m):
            u, v = a[2 + 2*i], a[3 + 2*i]
            ru, rv = find(u), find(v)
            if ru != rv:
                parent[ru] = rv
        return str(len({find(i) for i in range(1, n + 1)}))
    if key == 'tree_height':
        n = a[0]
        parents = a[1:1 + n]
        depth = [0] * (n + 1)
        best = 0
        for node in range(1, n + 1):
            path = []
            current = node
            while current and depth[current] == 0:
                path.append(current)
                current = parents[current - 1]
            base = depth[current] if current else 0
            for item in reversed(path):
                base += 1
                depth[item] = base
            best = max(best, depth[node])
        return str(best)
    if key == 'majority_element':
        values = sorted(a[1:])
        return str(values[len(values) // 2])
    if key == 'hanoi_moves':
        return str((1 << a[0]) - 1)
    if key == 'pow_mod':
        return str(pow(a[0], a[1], a[2]))
    if key == 'next_greater':
        n = a[0]
        values = a[1:1 + n]
        total = 0
        stack = []
        for value in reversed(values):
            while stack and stack[-1] <= value:
                stack.pop()
            total += stack[-1] if stack else 0
            stack.append(value)
        return str(total)
    if key == 'stack_sequence_valid':
        n = a[0]
        target = a[1:1 + n]
        stack = []
        nxt = 1
        for value in target:
            while nxt <= value:
                stack.append(nxt)
                nxt += 1
            if not stack or stack[-1] != value:
                return 'NO'
            stack.pop()
        return 'YES'
    if key == 'topo_cycle':
        n, m = a[:2]
        graph = [[] for _ in range(n + 1)]
        indegree = [0] * (n + 1)
        for i in range(m):
            u, v = a[2 + 2*i], a[3 + 2*i]
            graph[u].append(v)
            indegree[v] += 1
        queue = deque(i for i in range(1, n + 1) if indegree[i] == 0)
        removed = 0
        while queue:
            node = queue.popleft()
            removed += 1
            for nxt in graph[node]:
                indegree[nxt] -= 1
                if indegree[nxt] == 0:
                    queue.append(nxt)
        return '1' if removed == n else '0'
    if key == 'combination_mod':
        n, k = a[:2]
        return str(comb(n, k) % 1000000007)
    if key == 'sliding_window_max':
        n, k = a[:2]
        values = a[2:2 + n]
        total = 0
        heap = []
        for i, value in enumerate(values):
            heapq.heappush(heap, (-value, i))
            while heap and heap[0][1] <= i - k:
                heapq.heappop(heap)
            if i >= k - 1:
                total += -heap[0][0]
        return str(total)
    if key == 'combination_sum_count':
        n, amount = a[:2]
        coins = a[2:2 + n]
        ways = [0] * (amount + 1)
        ways[0] = 1
        for coin in coins:
            for value in range(coin, amount + 1):
                ways[value] += ways[value - coin]
        return str(ways[amount])
    if key == 'leaf_count':
        n = a[0]
        parents = a[1:1 + n]
        has_child = set(parents)
        return str(sum(1 for node in range(1, n + 1) if node not in has_child))
    if key == 'tree_diameter':
        n, m = a[:2]
        graph = [[] for _ in range(n + 1)]
        for i in range(m):
            u, v = a[2 + 2*i], a[3 + 2*i]
            graph[u].append(v)
            graph[v].append(u)
        def farthest(start):
            dist = {start: 0}
            queue = deque([start])
            last = start
            while queue:
                node = queue.popleft()
                last = node
                for nxt in graph[node]:
                    if nxt not in dist:
                        dist[nxt] = dist[node] + 1
                        queue.append(nxt)
            return last, dist[last]
        if n == 1:
            return '0'
        first, _ = farthest(1)
        _, diameter = farthest(first)
        return str(diameter)
    if key == 'task_schedule_profit':
        n = a[0]
        rows = sorted((a[1 + 2*i], a[2 + 2*i]) for i in range(n))
        heap = []
        for deadline, profit in rows:
            heapq.heappush(heap, profit)
            if len(heap) > deadline:
                heapq.heappop(heap)
        return str(sum(heap))
    if key == 'find_missing_number':
        n = a[0]
        return str(n * (n + 1) // 2 - sum(a[1:1 + n]))
    if key == 'subset_sum_exists':
        n, target = a[:2]
        values = a[2:2 + n]
        reachable = 1
        mask = (1 << (target + 1)) - 1
        for value in values:
            if value <= target:
                reachable = (reachable | (reachable << value)) & mask
        return '1' if reachable >> target & 1 else '0'
    if key == 'bipartite_check':
        n, m = a[:2]
        graph = [[] for _ in range(n + 1)]
        for i in range(m):
            u, v = a[2 + 2*i], a[3 + 2*i]
            graph[u].append(v)
            graph[v].append(u)
        color = [-1] * (n + 1)
        for start in range(1, n + 1):
            if color[start] >= 0:
                continue
            color[start] = 0
            queue = deque([start])
            while queue:
                node = queue.popleft()
                for nxt in graph[node]:
                    if color[nxt] < 0:
                        color[nxt] = 1 - color[node]
                        queue.append(nxt)
                    elif color[nxt] == color[node]:
                        return '0'
        return '1'
    if key == 'undirected_cycle':
        n, m = a[:2]
        parent = list(range(n + 1))
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for i in range(m):
            u, v = a[2 + 2*i], a[3 + 2*i]
            ru, rv = find(u), find(v)
            if ru == rv:
                return '1'
            parent[ru] = rv
        return '0'
    if key == 'house_robber':
        n = a[0]
        values = a[1:1 + n]
        previous = current = 0
        for value in values:
            previous, current = current, max(current, previous + value)
        return str(current)
    if key == 'matrix_min_path':
        n, m = a[:2]
        dp = [0] * m
        for i in range(n):
            for j in range(m):
                value = a[2 + i * m + j]
                if i == 0 and j == 0:
                    dp[j] = value
                elif i == 0:
                    dp[j] = dp[j - 1] + value
                elif j == 0:
                    dp[j] = dp[j] + value
                else:
                    dp[j] = min(dp[j], dp[j - 1]) + value
        return str(dp[m - 1])
    if key == 'jump_game_steps':
        n = a[0]
        values = a[1:1 + n]
        if n == 1:
            return '0'
        steps = current_end = farthest = 0
        for i in range(n - 1):
            farthest = max(farthest, i + values[i])
            if i == current_end:
                steps += 1
                current_end = farthest
                if current_end >= n - 1:
                    break
        return str(steps)
    if key == 'search_rotated':
        n, target = a[:2]
        values = a[2:2 + n]
        for index, value in enumerate(values):
            if value == target:
                return str(index)
        return '-1'
    if key == 'count_occurrences_sorted':
        n, q = a[:2]
        values = a[2:2 + n]
        total = 0
        for value in a[2 + n:2 + n + q]:
            total += bisect_right(values, value) - bisect_left(values, value)
        return str(total)
    if key == 'tree_path_sum_exists':
        n, target = a[:2]
        parents = a[2:2 + n]
        values = a[2 + n:2 + 2 * n]
        children = [[] for _ in range(n + 1)]
        root = 1
        for node, parent in enumerate(parents, 1):
            if parent == 0:
                root = node
            else:
                children[parent].append(node)
        stack = [(root, values[root - 1])]
        while stack:
            node, total = stack.pop()
            if not children[node]:
                if total == target:
                    return '1'
                continue
            for child in children[node]:
                stack.append((child, total + values[child - 1]))
        return '0'
    if key == 'count_primes':
        n = a[0]
        if n < 2:
            return '0'
        sieve = bytearray([1]) * (n + 1)
        sieve[0] = sieve[1] = 0
        for i in range(2, int(n ** 0.5) + 1):
            if sieve[i]:
                sieve[i * i:n + 1:i] = bytearray(len(range(i * i, n + 1, i)))
        return str(sum(sieve))
    if key == 'triangle_min_path':
        n = a[0]
        rows = []
        index = 1
        for i in range(n):
            rows.append(a[index:index + i + 1])
            index += i + 1
        dp = rows[-1][:]
        for i in range(n - 2, -1, -1):
            for j in range(i + 1):
                dp[j] = rows[i][j] + min(dp[j], dp[j + 1])
        return str(dp[0])
    if key == 'floyd_shortest':
        n = a[0]
        dist = [[a[1 + i * n + j] for j in range(n)] for i in range(n)]
        for k in range(n):
            for i in range(n):
                if dist[i][k] < 0:
                    continue
                for j in range(n):
                    if dist[k][j] < 0:
                        continue
                    value = dist[i][k] + dist[k][j]
                    if dist[i][j] < 0 or value < dist[i][j]:
                        dist[i][j] = value
        return str(sum(dist[i][j] for i in range(n) for j in range(n) if i != j and dist[i][j] > 0))
    if key == 'is_tree_check':
        n, m = a[:2]
        if m != n - 1:
            return '0'
        parent = list(range(n + 1))
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for i in range(m):
            ru, rv = find(a[2 + 2*i]), find(a[3 + 2*i])
            if ru == rv:
                return '0'
            parent[ru] = rv
        return '1' if len({find(i) for i in range(1, n + 1)}) == 1 else '0'
    if key == 'permutation_sequence':
        n, k = a[:2]
        factorial = [1] * (n + 1)
        for i in range(1, n + 1):
            factorial[i] = factorial[i - 1] * i
        digits = list(range(1, n + 1))
        k -= 1
        answer = []
        for remaining in range(n, 0, -1):
            block = factorial[remaining - 1]
            index = k // block
            k %= block
            answer.append(str(digits.pop(index)))
        return ''.join(answer)
    if key == 'product_except_self':
        n = a[0]
        values = a[1:1 + n]
        prefix = [1] * (n + 1)
        for i in range(n):
            prefix[i + 1] = prefix[i] * values[i] % 1000000007
        suffix = 1
        total = 0
        for i in range(n - 1, -1, -1):
            total = (total + prefix[i] * suffix) % 1000000007
            suffix = suffix * values[i] % 1000000007
        return str(total)
    if key == 'rotate_matrix_diagonal':
        n = a[0]
        return str(sum(a[1 + (n - 1 - i) * n + i] for i in range(n)))
    if key == 'euler_path_exists':
        n, m = a[:2]
        degree = [0] * (n + 1)
        graph = [[] for _ in range(n + 1)]
        for i in range(m):
            u, v = a[2 + 2*i], a[3 + 2*i]
            degree[u] += 1
            degree[v] += 1
            graph[u].append(v)
            graph[v].append(u)
        if sum(1 for value in degree if value % 2) not in (0, 2):
            return '0'
        start = next((i for i in range(1, n + 1) if degree[i]), 0)
        if start == 0:
            return '1'
        seen = {start}
        stack = [start]
        while stack:
            node = stack.pop()
            for nxt in graph[node]:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        return '1' if all(not degree[i] or i in seen for i in range(1, n + 1)) else '0'
    if key == 'bellman_ford_negative':
        n, m = a[:2]
        edges = [(a[2 + 3*i], a[3 + 3*i], a[4 + 3*i]) for i in range(m)]
        inf = float('inf')
        dist = [inf] * (n + 1)
        dist[1] = 0
        for _ in range(n):
            changed = False
            for u, v, w in edges:
                if dist[u] < inf and dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w
                    changed = True
            if not changed:
                return '0'
        return '1'
    if key == 'interval_intersection_count':
        n = a[0]
        rows = sorted((a[1 + 2*i], a[2 + 2*i]) for i in range(n))
        heap = []
        disjoint = 0
        total = 0
        for index, (left, right) in enumerate(rows):
            while heap and heap[0] < left:
                heapq.heappop(heap)
                disjoint += 1
            total += index - disjoint
            heapq.heappush(heap, right)
        return str(total)
    if key == 'count_bits_sum':
        n = a[0]
        return str(sum(value.bit_count() for value in a[1:1 + n]))
    if key == 'tree_leaf_sum':
        n = a[0]
        parents = a[1:1 + n]
        values = a[1 + n:1 + 2 * n]
        has_child = set(parents)
        return str(sum(values[node - 1] for node in range(1, n + 1) if node not in has_child))
    if key == 'tree_lca':
        n, q = a[:2]
        parents = a[2:2 + n]
        pairs = [(a[2 + n + 2*i], a[3 + n + 2*i]) for i in range(q)]
        depth = [0] * (n + 1)
        for node in range(1, n + 1):
            parent = parents[node - 1]
            depth[node] = depth[parent] + 1 if parent else 0
        total = 0
        for u, v in pairs:
            while depth[u] > depth[v]:
                u = parents[u - 1]
            while depth[v] > depth[u]:
                v = parents[v - 1]
            while u != v:
                u = parents[u - 1]
                v = parents[v - 1]
            total += u
        return str(total)
    if key == 'two_sum_count':
        n, target = a[:2]
        values = a[2:2 + n]
        seen = Counter()
        total = 0
        for value in values:
            total += seen[target - value]
            seen[value] += 1
        return str(total)
    if key == 'window_max_sum':
        n, k = a[:2]
        values = a[2:2 + n]
        current = sum(values[:k])
        best = current
        for i in range(k, n):
            current += values[i] - values[i - k]
            best = max(best, current)
        return str(best)
    if key == 'longest_consecutive':
        values = set(a[1:])
        best = 0
        for value in values:
            if value - 1 in values:
                continue
            length = 0
            current = value
            while current in values:
                current += 1
                length += 1
            best = max(best, length)
        return str(best)
    if key == 'stock_max_profit':
        n = a[0]
        prices = a[1:1 + n]
        lowest = prices[0]
        best = 0
        for price in prices[1:]:
            best = max(best, price - lowest)
            lowest = min(lowest, price)
        return str(best)
    if key == 'matrix_boundary_sum':
        n, m = a[:2]
        grid = [[a[2 + i * m + j] for j in range(m)] for i in range(n)]
        if n == 1:
            return str(sum(grid[0]))
        if m == 1:
            return str(sum(row[0] for row in grid))
        total = sum(grid[0]) + sum(grid[-1])
        for i in range(1, n - 1):
            total += grid[i][0] + grid[i][-1]
        return str(total)
    if key == 'max_product_subarray':
        n = a[0]
        values = a[1:1 + n]
        best = highest = lowest = values[0]
        for value in values[1:]:
            highest, lowest = (max(value, value * highest, value * lowest),
                               min(value, value * highest, value * lowest))
            best = max(best, highest)
        return str(best)
    if key == 'dijkstra_path_count':
        n, m, source, target = a[:4]
        graph = [[] for _ in range(n + 1)]
        for i in range(m):
            graph[a[4 + 3*i]].append((a[5 + 3*i], a[6 + 3*i]))
        inf = float('inf')
        dist = [inf] * (n + 1)
        dist[source] = 0
        heap = [(0, source)]
        while heap:
            current, node = heapq.heappop(heap)
            if current > dist[node]:
                continue
            for nxt, weight in graph[node]:
                value = current + weight
                if value < dist[nxt]:
                    dist[nxt] = value
                    heapq.heappush(heap, (value, nxt))
        if dist[target] == inf:
            return '0'
        sys.setrecursionlimit(10000)
        memo = {}
        def ways(node):
            if node == target:
                return 1
            if node in memo:
                return memo[node]
            total = 0
            for nxt, weight in graph[node]:
                if dist[node] + weight == dist[nxt]:
                    total += ways(nxt)
            memo[node] = total % 1000000007
            return memo[node]
        return str(ways(source))
    if key == 'generate_parentheses_count':
        n = a[0]
        fact = [1] * (2 * n + 1)
        for i in range(1, 2 * n + 1):
            fact[i] = fact[i - 1] * i % 1000000007
        result = fact[2 * n] * pow(fact[n], 1000000007 - 2, 1000000007) % 1000000007
        result = result * pow(fact[n], 1000000007 - 2, 1000000007) % 1000000007
        result = result * pow(n + 1, 1000000007 - 2, 1000000007) % 1000000007
        return str(result)
    if key == 'lru_cache_hits':
        capacity, q = a[:2]
        accesses = a[2:2 + q]
        cache = {}
        order = []
        hits = 0
        for key_value in accesses:
            if key_value in cache:
                hits += 1
                order.remove(key_value)
                order.append(key_value)
            else:
                cache[key_value] = True
                order.append(key_value)
                if len(order) > capacity:
                    removed = order.pop(0)
                    cache.pop(removed)
        return str(hits)
    if key == 'third_max':
        values = sorted(set(a[1:]), reverse=True)
        return str(values[0] if len(values) < 3 else values[2])
    if key == 'subarray_sum_divisible_k':
        n, k = a[:2]
        values = a[2:2 + n]
        counts = {0: 1}
        prefix = 0
        total = 0
        for value in values:
            prefix = (prefix + value) % k
            total += counts.get(prefix, 0)
            counts[prefix] = counts.get(prefix, 0) + 1
        return str(total)
    if key == 'kth_smallest_matrix':
        n, m, k = a[:3]
        grid = [[a[3 + i * m + j] for j in range(m)] for i in range(n)]
        heap = [(grid[i][0], i, 0) for i in range(n)]
        heapq.heapify(heap)
        value = 0
        for _ in range(k):
            value, row, col = heapq.heappop(heap)
            if col + 1 < m:
                heapq.heappush(heap, (grid[row][col + 1], row, col + 1))
        return str(value)
    if key == 'digit_sum':
        n = a[0]
        total = 0
        while n:
            total += n % 10
            n //= 10
        return str(total)
    if key == 'perfect_square_check':
        n = a[0]
        root = int(n ** 0.5)
        while (root + 1) * (root + 1) <= n:
            root += 1
        while root * root > n:
            root -= 1
        return '1' if root * root == n else '0'
    if key == 'prime_factor_count':
        n = a[0]
        count = 0
        factor = 2
        while factor * factor <= n:
            while n % factor == 0:
                n //= factor
                count += 1
            factor += 1
        if n > 1:
            count += 1
        return str(count)
    if key == 'hamming_distance':
        return str((a[0] ^ a[1]).bit_count())
    if key == 'array_range':
        n = a[0]
        values = a[1:1 + n]
        return str(max(values) - min(values))
    if key == 'is_arithmetic':
        n = a[0]
        values = a[1:1 + n]
        if n <= 2:
            return '1'
        difference = values[1] - values[0]
        for i in range(2, n):
            if values[i] - values[i - 1] != difference:
                return '0'
        return '1'
    if key == 'binary_gap':
        n = a[0]
        best = 0
        last = -1
        position = 0
        while n:
            if n & 1:
                if last >= 0:
                    best = max(best, position - last - 1)
                last = position
            n >>= 1
            position += 1
        return str(best)
    if key == 'even_sum':
        n = a[0]
        return str(sum(value for value in a[1:1 + n] if value % 2 == 0))
    if key == 'count_negative':
        n = a[0]
        return str(sum(1 for value in a[1:1 + n] if value < 0))
    if key == 'max_of_three':
        return str(max(a[:3]))
    if key == 'digit_sum_divisible_three':
        n = a[0]
        total = 0
        while n:
            total += n % 10
            n //= 10
        return '1' if total % 3 == 0 else '0'
    if key == 'reverse_number':
        n = a[0]
        result = 0
        while n:
            result = result * 10 + n % 10
            n //= 10
        return str(result)
    if key == 'count_multiples':
        return str(a[0] // a[1])
    if key == 'triangle_valid':
        sides = sorted(a[:3])
        return '1' if sides[0] + sides[1] > sides[2] else '0'
    raise ValueError(key)






