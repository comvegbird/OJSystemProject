"""Deliberately simple small-input oracles, independent of the fast references."""
from collections import Counter, deque
from math import comb, factorial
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
    if key == 'bracket_depth':
        depth = best = 0
        for ch in text.strip():
            depth += 1 if ch == '(' else -1
            if depth < 0:
                return '-1'
            best = max(best, depth)
        return str(best if depth == 0 else -1)
    if key == 'island_count':
        n, m = map(int, parts[:2])
        rows = parts[2:2+n]
        seen = set()
        total = 0
        for i in range(n):
            for j in range(m):
                if rows[i][j] == '1' and (i, j) not in seen:
                    total += 1
                    stack = [(i, j)]
                    seen.add((i, j))
                    while stack:
                        x, y = stack.pop()
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            nx, ny = x + dx, y + dy
                            if 0 <= nx < n and 0 <= ny < m and rows[nx][ny] == '1' and (nx, ny) not in seen:
                                seen.add((nx, ny))
                                stack.append((nx, ny))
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
        prefix = strings[0] if strings else ''
        for item in strings[1:]:
            size = 0
            while size < len(prefix) and size < len(item) and prefix[size] == item[size]:
                size += 1
            prefix = prefix[:size]
        return str(len(prefix))
    if key == 'palindrome_normalize':
        chars = [char.lower() for char in text.rstrip('\n') if char.isalnum()]
        return '1' if chars == chars[::-1] else '0'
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
        n, m = map(int, parts[:2])
        rows = parts[2:2 + n]
        seen = set()
        stack = [(0, 0)]
        if rows[0][0] == '#' or rows[n - 1][m - 1] == '#':
            return '0'
        seen.add((0, 0))
        while stack:
            x, y = stack.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < n and 0 <= ny < m and rows[nx][ny] == '.' and (nx, ny) not in seen:
                    seen.add((nx, ny))
                    stack.append((nx, ny))
        return '1' if (n - 1, m - 1) in seen else '0'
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
        n, m = map(int, parts[:2])
        rows = parts[2:2 + n]
        if rows[0][0] == '#' or rows[n - 1][m - 1] == '#':
            return '-1'
        dist = {(0, 0): 0}
        queue = deque([(0, 0)])
        while queue:
            x, y = queue.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < n and 0 <= ny < m and rows[nx][ny] == '.' and (nx, ny) not in dist:
                    dist[(nx, ny)] = dist[(x, y)] + 1
                    queue.append((nx, ny))
        return str(dist.get((n - 1, m - 1), -1))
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
        n, m = map(int, parts[:2])
        grid = parts[2:2 + n]
        word = parts[2 + n]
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
        n, m = map(int, parts[:2])
        rows = parts[2:2 + n]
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
        result = factorial(sum(counts.values()))
        for value in counts.values():
            result //= factorial(value)
        return str(result % 1000000007)
    if key == 'max_consecutive_ones':
        return str(max((len(run) for run in text.strip().split('0')), default=0))
    if key in ('edit_distance', 'lcs_length'):
        lines = text.splitlines()
        first = lines[0] if lines else ''
        second = lines[1] if len(lines) > 1 else ''
        n, m = len(first), len(second)
        table = [[0] * (m + 1) for _ in range(n + 1)]
        if key == 'edit_distance':
            for i in range(n + 1):
                table[i][0] = i
            for j in range(m + 1):
                table[0][j] = j
            for i in range(1, n + 1):
                for j in range(1, m + 1):
                    if first[i - 1] == second[j - 1]:
                        table[i][j] = table[i - 1][j - 1]
                    else:
                        table[i][j] = 1 + min(table[i - 1][j], table[i][j - 1],
                                              table[i - 1][j - 1])
        else:
            for i in range(1, n + 1):
                for j in range(1, m + 1):
                    if first[i - 1] == second[j - 1]:
                        table[i][j] = table[i - 1][j - 1] + 1
                    else:
                        table[i][j] = max(table[i - 1][j], table[i][j - 1])
        return str(table[n][m])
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
        return '1' if sorted(first) == sorted(second) else '0'
    if key == 'string_rotation_check':
        lines = text.splitlines()
        first = lines[0] if lines else ''
        second = lines[1] if len(lines) > 1 else ''
        if len(first) != len(second):
            return '0'
        if not first:
            return '1'
        doubled = first + first
        return '1' if any(doubled[i:i + len(second)] == second for i in range(len(first))) else '0'
    if key == 'maze_path_count':
        n, m = map(int, parts[:2])
        rows = parts[2:2 + n]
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
    if key == 'word_break':
        words = text.split()
        k = int(words[0])
        dictionary = set(words[1:1 + k])
        target = words[1 + k] if len(words) > 1 + k else ''
        @lru_cache(None)
        def ok(index):
            if index == len(target):
                return True
            for word in dictionary:
                if target.startswith(word, index) and ok(index + len(word)):
                    return True
            return False
        return '1' if ok(0) else '0'
    if key == 'longest_palindromic_subseq':
        text_value = text.strip()
        n = len(text_value)
        @lru_cache(None)
        def best(i, j):
            if i > j:
                return 0
            if i == j:
                return 1
            if text_value[i] == text_value[j]:
                return best(i + 1, j - 1) + 2
            return max(best(i + 1, j), best(i, j - 1))
        return str(best(0, n - 1)) if n else '0'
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
    if key == 'even_pairs':
        values = a[1:]
        evens = sum(1 for v in values if v % 2 == 0)
        odds = len(values) - evens
        return str(evens * (evens - 1) // 2 + odds * (odds - 1) // 2)
    if key == 'kth_smallest':
        n, k = a[:2]
        return str(sorted(a[2:2+n])[k-1])
    if key == 'min_rooms':
        rows = [(a[1 + 2*i], a[2 + 2*i]) for i in range(a[0])]
        return str(max(sum(1 for s, e in rows if s <= x < e) for x, _ in rows))
    if key == 'subarray_sum_count':
        n, k = a[:2]
        values = a[2:2 + n]
        total = 0
        for i in range(n):
            prefix = 0
            for j in range(i, n):
                prefix += values[j]
                if prefix == k:
                    total += 1
        return str(total)
    if key == 'two_sum_sorted':
        n, target = a[:2]
        values = a[2:2 + n]
        for i in range(n):
            for j in range(i + 1, n):
                if values[i] + values[j] == target:
                    return '1'
        return '0'
    if key == 'remove_duplicates_sorted':
        return str(len(set(a[1:])))
    if key == 'merge_intervals':
        n = a[0]
        rows = [(a[1 + 2*i], a[2 + 2*i]) for i in range(n)]
        changed = True
        while changed:
            changed = False
            for i in range(len(rows)):
                for j in range(i + 1, len(rows)):
                    if rows[i][0] <= rows[j][1] and rows[j][0] <= rows[i][1]:
                        rows[i] = (min(rows[i][0], rows[j][0]), max(rows[i][1], rows[j][1]))
                        rows.pop(j)
                        changed = True
                        break
                if changed:
                    break
        return str(len(rows))
    if key == 'fib_mod':
        n = a[0]
        if n == 1:
            return '1'
        first = second = 1
        for _ in range(3, n + 1):
            first, second = second, (first + second) % 1000000007
        return str(second)
    if key == 'connected_components':
        n, m = a[:2]
        graph = [[] for _ in range(n + 1)]
        for i in range(m):
            u, v = a[2 + 2*i], a[3 + 2*i]
            graph[u].append(v)
            graph[v].append(u)
        seen = [False] * (n + 1)
        total = 0
        for start in range(1, n + 1):
            if seen[start]:
                continue
            total += 1
            stack = [start]
            seen[start] = True
            while stack:
                node = stack.pop()
                for nxt in graph[node]:
                    if not seen[nxt]:
                        seen[nxt] = True
                        stack.append(nxt)
        return str(total)
    if key == 'tree_height':
        n = a[0]
        parents = a[1:1 + n]
        depth = {}
        best = 0
        for node in range(1, n + 1):
            path = []
            current = node
            while current and current not in depth:
                path.append(current)
                current = parents[current - 1]
            base = depth.get(current, 0)
            for item in reversed(path):
                base += 1
                depth[item] = base
            best = max(best, depth[node])
        return str(best)
    if key == 'majority_element':
        values = a[1:]
        return str(max(set(values), key=values.count))
    if key == 'hanoi_moves':
        return str((1 << a[0]) - 1)
    if key == 'pow_mod':
        base, exponent, modulus = a[:3]
        return str(pow(base, exponent, modulus))
    if key == 'next_greater':
        n = a[0]
        values = a[1:1 + n]
        total = 0
        for i in range(n):
            for j in range(i + 1, n):
                if values[j] > values[i]:
                    total += values[j]
                    break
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
        for i in range(m):
            graph[a[2 + 2*i]].append(a[3 + 2*i])
        state = [0] * (n + 1)
        def visit(node):
            state[node] = 1
            for nxt in graph[node]:
                if state[nxt] == 1:
                    return False
                if state[nxt] == 0 and not visit(nxt):
                    return False
            state[node] = 2
            return True
        return '1' if all(state[i] or visit(i) for i in range(1, n + 1)) else '0'
    if key == 'combination_mod':
        n, k = a[:2]
        return str(comb(n, k) % 1000000007)
    if key == 'sliding_window_max':
        n, k = a[:2]
        values = a[2:2 + n]
        total = 0
        for i in range(n - k + 1):
            total += max(values[i:i + k])
        return str(total)
    if key == 'combination_sum_count':
        n, amount = a[:2]
        coins = a[2:2 + n]
        def count(index, remain):
            if remain == 0:
                return 1
            if index >= len(coins) or remain < 0:
                return 0
            return sum(count(index + 1, remain - k * coins[index])
                       for k in range(remain // coins[index] + 1))
        return str(count(0, amount))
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
        best = 0
        for start in range(1, n + 1):
            dist = {start: 0}
            queue = deque([start])
            while queue:
                node = queue.popleft()
                for nxt in graph[node]:
                    if nxt not in dist:
                        dist[nxt] = dist[node] + 1
                        queue.append(nxt)
            best = max(best, max(dist.values()))
        return str(best)
    if key == 'task_schedule_profit':
        n = a[0]
        rows = sorted((a[1 + 2*i], a[2 + 2*i]) for i in range(n))
        limit = max((d for d, _ in rows), default=0)
        dp = [0] * (limit + 1)
        for deadline, profit in rows:
            for slot in range(limit, 0, -1):
                if slot <= deadline:
                    dp[slot] = max(dp[slot], dp[slot - 1] + profit)
        return str(max(dp))
    if key == 'find_missing_number':
        n = a[0]
        return str(n * (n + 1) // 2 - sum(a[1:1 + n]))
    if key == 'subset_sum_exists':
        n, target = a[:2]
        values = a[2:2 + n]
        reachable = [False] * (target + 1)
        reachable[0] = True
        for value in values:
            for total in range(target, value - 1, -1):
                if reachable[total - value]:
                    reachable[total] = True
        return '1' if reachable[target] else '0'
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
            stack = [start]
            while stack:
                node = stack.pop()
                for nxt in graph[node]:
                    if color[nxt] < 0:
                        color[nxt] = 1 - color[node]
                        stack.append(nxt)
                    elif color[nxt] == color[node]:
                        return '0'
        return '1'
    if key == 'undirected_cycle':
        n, m = a[:2]
        graph = [[] for _ in range(n + 1)]
        for i in range(m):
            u, v = a[2 + 2*i], a[3 + 2*i]
            graph[u].append((v, i))
            graph[v].append((u, i))
        seen = [False] * (n + 1)
        for start in range(1, n + 1):
            if seen[start]:
                continue
            seen[start] = True
            stack = [(start, -1)]
            while stack:
                node, parent_edge = stack.pop()
                for nxt, edge in graph[node]:
                    if edge == parent_edge:
                        continue
                    if seen[nxt]:
                        return '1'
                    seen[nxt] = True
                    stack.append((nxt, edge))
        return '0'
    if key == 'house_robber':
        n = a[0]
        values = a[1:1 + n]
        dp = [0] * (n + 2)
        for i, value in enumerate(values):
            dp[i + 2] = max(dp[i + 1], dp[i] + value)
        return str(dp[n + 1])
    if key == 'matrix_min_path':
        n, m = a[:2]
        grid = [[a[2 + i * m + j] for j in range(m)] for i in range(n)]
        dp = [[0] * m for _ in range(n)]
        for i in range(n):
            for j in range(m):
                if i == 0 and j == 0:
                    dp[i][j] = grid[i][j]
                elif i == 0:
                    dp[i][j] = dp[i][j - 1] + grid[i][j]
                elif j == 0:
                    dp[i][j] = dp[i - 1][j] + grid[i][j]
                else:
                    dp[i][j] = min(dp[i - 1][j], dp[i][j - 1]) + grid[i][j]
        return str(dp[n - 1][m - 1])
    if key == 'jump_game_steps':
        n = a[0]
        values = a[1:1 + n]
        if n == 1:
            return '0'
        steps = 0
        current = 0
        farthest = 0
        for i in range(n - 1):
            farthest = max(farthest, i + values[i])
            if i == current:
                steps += 1
                current = farthest
                if current >= n - 1:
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
        return str(sum(values.count(value) for value in a[2 + n:2 + n + q]))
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
        def walk(node):
            if not children[node]:
                return {values[node - 1]}
            result = set()
            for child in children[node]:
                for total in walk(child):
                    result.add(total + values[node - 1])
            return result
        return '1' if target in walk(root) else '0'
    if key == 'count_primes':
        n = a[0]
        total = 0
        for value in range(2, n + 1):
            prime = True
            divisor = 2
            while divisor * divisor <= value:
                if value % divisor == 0:
                    prime = False
                    break
                divisor += 1
            if prime:
                total += 1
        return str(total)
    if key == 'triangle_min_path':
        n = a[0]
        rows = []
        index = 1
        for i in range(n):
            rows.append(a[index:index + i + 1])
            index += i + 1
        @lru_cache(None)
        def best(i, j):
            if i == n - 1:
                return rows[i][j]
            return rows[i][j] + min(best(i + 1, j), best(i + 1, j + 1))
        return str(best(0, 0))
    if key == 'floyd_shortest':
        n = a[0]
        dist = [[a[1 + i * n + j] for j in range(n)] for i in range(n)]
        for k in range(n):
            for i in range(n):
                for j in range(n):
                    if dist[i][k] >= 0 and dist[k][j] >= 0:
                        value = dist[i][k] + dist[k][j]
                        if dist[i][j] < 0 or value < dist[i][j]:
                            dist[i][j] = value
        return str(sum(dist[i][j] for i in range(n) for j in range(n) if i != j and dist[i][j] > 0))
    if key == 'is_tree_check':
        n, m = a[:2]
        if m != n - 1:
            return '0'
        graph = [[] for _ in range(n + 1)]
        for i in range(m):
            u, v = a[2 + 2*i], a[3 + 2*i]
            graph[u].append(v)
            graph[v].append(u)
        seen = {1}
        stack = [1]
        while stack:
            node = stack.pop()
            for nxt in graph[node]:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        return '1' if len(seen) == n else '0'
    if key == 'permutation_sequence':
        n, k = a[:2]
        return ''.join(str(d) for d in list(permutations(range(1, n + 1)))[k - 1])
    if key == 'product_except_self':
        n = a[0]
        values = a[1:1 + n]
        total = 0
        for i in range(n):
            product = 1
            for j in range(n):
                if i != j:
                    product *= values[j]
            total += product
        return str(total % 1000000007)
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
    if key == 'maze_path_count':
        n, m = a[:2]
        rows = [str(value) for value in parts[2:2 + n]]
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
    if key == 'interval_intersection_count':
        n = a[0]
        rows = [(a[1 + 2*i], a[2 + 2*i]) for i in range(n)]
        total = 0
        for i in range(n):
            for j in range(i + 1, n):
                if rows[i][0] <= rows[j][1] and rows[j][0] <= rows[i][1]:
                    total += 1
        return str(total)
    if key == 'count_bits_sum':
        n = a[0]
        return str(sum(bin(value).count('1') for value in a[1:1 + n]))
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
        def depth_of(node):
            depth = 0
            while parents[node - 1]:
                node = parents[node - 1]
                depth += 1
            return depth
        total = 0
        for u, v in pairs:
            du, dv = depth_of(u), depth_of(v)
            while du > dv:
                u = parents[u - 1]
                du -= 1
            while dv > du:
                v = parents[v - 1]
                dv -= 1
            while u != v:
                u = parents[u - 1]
                v = parents[v - 1]
            total += u
        return str(total)
    if key == 'two_sum_count':
        n, target = a[:2]
        values = a[2:2 + n]
        total = 0
        for i in range(n):
            for j in range(i + 1, n):
                if values[i] + values[j] == target:
                    total += 1
        return str(total)
    if key == 'window_max_sum':
        n, k = a[:2]
        values = a[2:2 + n]
        return str(max(sum(values[i:i + k]) for i in range(n - k + 1)))
    if key == 'longest_consecutive':
        values = sorted(set(a[1:]))
        best = current = 0
        previous = None
        for value in values:
            if previous is not None and value == previous + 1:
                current += 1
            else:
                current = 1
            best = max(best, current)
            previous = value
        return str(best)
    if key == 'stock_max_profit':
        n = a[0]
        prices = a[1:1 + n]
        best = 0
        for i in range(n):
            for j in range(i + 1, n):
                best = max(best, prices[j] - prices[i])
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
        best = None
        for i in range(n):
            product = 1
            for j in range(i, n):
                product *= values[j]
                if best is None or product > best:
                    best = product
        return str(best)
    if key == 'dijkstra_path_count':
        n, m, source, target = a[:4]
        graph = [[] for _ in range(n + 1)]
        for i in range(m):
            graph[a[4 + 3*i]].append((a[5 + 3*i], a[6 + 3*i]))
        best = float('inf')
        total = 0
        def walk(node, distance, visited):
            nonlocal best, total
            if distance > best:
                return
            if node == target:
                if distance < best:
                    best = distance
                    total = 1
                elif distance == best:
                    total = (total + 1) % 1000000007
                return
            for nxt, weight in graph[node]:
                if nxt not in visited:
                    walk(nxt, distance + weight, visited | {nxt})
        walk(source, 0, {source})
        return str(total) if best < float('inf') else '0'
    if key == 'generate_parentheses_count':
        n = a[0]
        return str(comb(2 * n, n) // (n + 1) % 1000000007)
    if key == 'lru_cache_hits':
        capacity, q = a[:2]
        accesses = a[2:2 + q]
        cache = []
        hits = 0
        for key_value in accesses:
            if key_value in cache:
                hits += 1
                cache.remove(key_value)
                cache.append(key_value)
            else:
                cache.append(key_value)
                if len(cache) > capacity:
                    cache.pop(0)
        return str(hits)
    if key == 'third_max':
        values = sorted(set(a[1:]), reverse=True)
        return str(values[0] if len(values) < 3 else values[2])
    if key == 'subarray_sum_divisible_k':
        n, k = a[:2]
        values = a[2:2 + n]
        total = 0
        for i in range(n):
            prefix = 0
            for j in range(i, n):
                prefix += values[j]
                if prefix % k == 0:
                    total += 1
        return str(total)
    if key == 'kth_smallest_matrix':
        n, m, k = a[:3]
        values = sorted(a[3:3 + n * m])
        return str(values[k - 1])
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




