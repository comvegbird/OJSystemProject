"""Deterministic, original test inputs. Expected outputs are generated separately."""
import random


def seq(a):
    return f"{len(a)}\n" + ' '.join(map(str, a)) + '\n'


def queries(a, q):
    return f"{len(a)} {len(q)}\n" + ' '.join(map(str, a)) + '\n' + ' '.join(map(str, q)) + '\n'


def intervals(rows):
    return str(len(rows)) + '\n' + '\n'.join(' '.join(map(str, row)) for row in rows) + '\n'


def bag(capacity, rows):
    return f"{len(rows)} {capacity}\n" + '\n'.join(f"{w} {v}" for w, v in rows) + '\n'


def coins(amount, values):
    return f"{len(values)} {amount}\n" + ' '.join(map(str, values)) + '\n'


def grid(rows):
    return f"{len(rows)} {len(rows[0])}\n" + '\n'.join(rows) + '\n'


def graph(n, edges, s=None, t=None):
    header = f"{n} {len(edges)}" + (f" {s} {t}" if s is not None else '')
    return header + '\n' + '\n'.join(' '.join(map(str, edge)) for edge in edges) + '\n'


def matrix(a):
    return str(len(a)) + '\n' + '\n'.join(' '.join(map(str, row)) for row in a) + '\n'


def make_cases(key):
    rng = random.Random('oj-course-bank-v1/' + key)
    if key == 'span':
        groups = [[seq(a) for a in group] for group in [
            [[3, 1, 8, 2], [-2, -5, -1], [7]],
            [[1, 5], [0, 4, 0, 3], [-7, 2, 9], [12, 12, 12]],
            [[0], [-10**9, 10**9], [10**9]],
            [[-1, -1, -2, -2], [5, 4, 3, 2, 1], [0, -1, 1, 0]],
            [[rng.randint(-10**9, 10**9) for _ in range(24000)], [10**9 if i % 2 else -10**9 for i in range(30000)]]]]
    elif key == 'gcd':
        groups = [[seq(a) for a in group] for group in [
            [[12, 18, 30], [0, 14], [17]],
            [[8, 20, 28], [13, 26, 39], [5, 7], [0, 0, 9]],
            [[1], [10**9], [0, 10**9]],
            [[1, 99991, 0], [48, 48, 48], [100, 75, 50, 25]],
            [[rng.randint(1, 10**9) for _ in range(25000)], [0] * 29999 + [10**9]]]]
    elif key == 'binary_search':
        groups = [
            [queries([1, 2, 2, 5], [2, 3]), queries([-3, 0, 4], [-3, 4]), queries([7], [7, 0])],
            [queries([1, 1, 1, 2], [1, 2]), queries([-2, -1, 0, 3], [-5, 0, 9]), queries([5, 5, 5], [5]), queries([1, 3, 5], [2, 4])],
            [queries([0], [0]), queries([-10**9, 10**9], [-10**9, 10**9]), queries([4], [-10**9, 10**9])],
            [queries([0]*8, [0, 1, 0]), queries([-3, -3, -1, -1], [-1, -3]), queries([1, 2, 3], [3, 2, 1])],
            [queries(list(range(10000)), [rng.randrange(-2000, 12000) for _ in range(1500)]), queries([5]*10000, [5, 4, 6]*500)]]
    elif key in ('distinct', 'max_subarray', 'inversions', 'lis'):
        small = {
            'distinct': [[[3, 1, 3, 2], [-1, -1, 0], [5]], [[1, 2], [4, 4], [0, -1, 1], [3, 2, 1]], [[0], [-10**9, 10**9], [10**9]], [[2]*8, [1, 2, 1, 2], [-2, -1, 0, 1, 2]]],
            'max_subarray': [[[1, -2, 4, 3, -1], [-5, -2, -8], [7]], [[2, -1, 2], [0, 0, 0], [-1, 1, -1], [4, -10, 5]], [[-10**9], [10**9], [-10**9, 10**9]], [[-3, -2, -1], [1, -1, 1, -1], [2, 3, 4]]],
            'inversions': [[[3, 1, 2], [1, 1, 1], [5]], [[2, 1], [1, 2, 3], [3, 2, 1], [2, 2, 1]], [[-10**9], [10**9, -10**9], [0]], [[3, 1, 3, 1], [-1, -2, -3], [1, 3, 2, 3, 1]]],
            'lis': [[[3, 1, 2, 5, 4], [2, 2, 2], [9]], [[1, 2, 3], [3, 2, 1], [-2, 0, -1, 1], [1, 3, 2, 4]], [[-10**9], [-10**9, 10**9], [0]], [[5, 5, 6, 6], [2, 1, 3, 0, 4], [0, -1, 0, -1]]],
        }[key]
        if key == 'inversions':
            large = [list(range(20000, 0, -1)), [rng.randrange(-1000000, 1000001) for _ in range(18000)]]
        elif key == 'lis':
            large = [list(range(30000)), [rng.randrange(-1000000, 1000001) for _ in range(30000)]]
        else:
            large = [[rng.randrange(-10**9, 10**9 + 1) for _ in range(30000)], [(-1)**i * 10**9 for i in range(30000)]]
        groups = [[seq(a) for a in group] for group in small + [large]]
    elif key in ('activity', 'union_length', 'weighted_activity'):
        if key == 'weighted_activity':
            small = [[[(0, 2, 3), (2, 4, 4), (1, 4, 9)], [(0, 1, 0), (1, 3, 2)], [(2, 5, 7)]], [[(0, 3, 5), (1, 2, 3), (2, 4, 4)], [(1, 4, 2), (1, 4, 9)], [(0, 2, 5), (2, 3, 6)], [(0, 1, 1), (2, 3, 2)]], [[(0, 1, 0)], [(999999999, 1000000000, 1000000)], [(0, 1000000000, 1)]], [[(0, 2, 4), (2, 4, 4), (0, 4, 9)], [(1, 2, 0), (2, 3, 0)], [(0, 5, 8), (1, 2, 4), (2, 3, 4), (3, 4, 4)]]]
            large = [[(i*3, i*3+2, rng.randrange(1000001)) for i in range(10000)], [(i, i+100, (i*37)%1000001) for i in range(10000)]]
        else:
            small = [[[(1, 3), (2, 5), (5, 7)], [(0, 1), (1, 2)], [(3, 8)]], [[(0, 4), (1, 2), (2, 3)], [(1, 2), (3, 4)], [(0, 5), (0, 5)], [(4, 6), (1, 3)]], [[(0, 1)], [(999999999, 1000000000)], [(0, 1000000000)]], [[(0, 10), (1, 9), (2, 8)], [(0, 2), (2, 4), (4, 6)], [(5, 9), (1, 7), (3, 8)]]]
            large = [[(i*3, i*3+2) for i in range(10000)], [(i, i+100) for i in range(10000)]]
        groups = [[intervals(rows) for rows in group] for group in small + [large]]
    elif key == 'knapsack':
        small = [[(5, [(2, 3), (3, 5), (4, 7)]), (2, [(3, 9), (1, 2)]), (0, [(1, 4)])], [(4, [(2, 3), (2, 4)]), (3, [(1, 5), (2, 5)]), (6, [(4, 7), (3, 6)]), (10, [(1, 0), (2, 9)])], [(0, [(3000, 1000000)]), (3000, [(3000, 1000000)]), (1, [(1, 0)])], [(4, [(2, 7)]), (5, [(5, 1), (5, 10)]), (3, [(1, 4), (1, 4), (1, 4)])]]
        large = [(3000, [(rng.randint(1, 100), rng.randint(0, 10000)) for _ in range(180)]), (2500, [(i % 50 + 1, (i*73) % 10000) for i in range(180)])]
        groups = [[bag(c, a) for c, a in group] for group in small + [large]]
    elif key == 'coin_change':
        small = [[(6, [1, 3, 4]), (7, [2, 4]), (0, [2])], [(8, [1, 5]), (11, [1, 5, 7]), (12, [4, 6]), (3, [3, 3])], [(0, [20000]), (1, [1]), (1, [20000])], [(10, [1, 5, 6]), (14, [4, 7]), (5, [6, 7, 8])]]
        large = [(20000, list(range(1, 36))), (19999, list(range(23, 58)))]
        groups = [[coins(amount, values) for amount, values in group] for group in small + [large]]
    elif key == 'grid_paths':
        small = [[['...', '.#.', '...'], ['..', '..'], ['.']], [['.#.', '...'], ['...', '###', '...'], ['....'], ['.', '.', '.']], [['#'], ['.'], ['#.', '..']], [['..', '.#'], ['...', '...', '...'], ['.#', '#.']]]
        large = [['.'*300 for _ in range(300)], [''.join('#' if rng.random() < .18 else '.' for _ in range(300)) for _ in range(300)]]
        groups = [[grid(rows) for rows in group] for group in small + [large]]
    elif key in ('bfs', 'dijkstra', 'mst'):
        if key == 'bfs':
            small = [[(4, [(1,2),(2,4),(1,3)], 1, 4), (3, [(1,2)], 1, 3), (1, [], 1, 1)], [(3, [(1,2),(2,3)], 1, 3), (2, [(1,2),(1,2)], 1, 2), (3, [(1,1),(1,2)], 1, 2), (4, [(1,2),(2,3),(3,4)], 4, 1)], [(1, [], 1, 1), (2, [], 1, 2), (2, [(1,2)], 1, 2)], [(3, [(1,1),(2,2)], 1, 2), (3, [(1,2),(2,3),(1,3)], 1, 3), (2, [(2,2)], 2, 2)]]
        elif key == 'dijkstra':
            small = [[(4, [(1,2,4),(1,3,1),(3,2,1),(2,4,2)], 1, 4), (3, [(1,2,5)], 1, 3), (1, [], 1, 1)], [(3, [(1,2,5),(1,2,2),(2,3,0)], 1, 3), (2, [(2,1,1)], 1, 2), (3, [(1,2,0),(2,3,0)], 1, 3), (4, [(1,4,9),(1,2,1),(2,4,1)], 1, 4)], [(1, [], 1, 1), (2, [], 1, 2), (2, [(1,2,1000)], 1, 2)], [(2, [(1,1,0),(1,2,1)], 1, 2), (3, [(1,2,9),(1,3,1),(3,2,1)], 1, 2), (2, [(1,2,0),(1,2,1)], 1, 2)]]
        else:
            small = [[(3, [(1,2,2),(2,3,3),(1,3,9)]), (3, [(1,2,4)]), (1, [])], [(2, [(1,2,5),(1,2,1)]), (3, [(1,2,0),(2,3,0)]), (3, [(1,1,0),(1,2,1),(2,3,2)]), (4, [(1,2,4),(2,3,3),(3,4,2),(1,4,1)])], [(1, []), (2, []), (2, [(1,2,1000)])], [(2, [(1,1,0)]), (3, [(1,2,3),(1,2,3),(2,3,3)]), (4, [(1,2,1),(3,4,1)])]]
        large = []
        for split in (False, True):
            n = 8000
            edges = []
            for i in range(1, n):
                if split and i == n//2:
                    continue
                edges.append((i, i+1) if key == 'bfs' else (i, i+1, i % 1001))
            while len(edges) < 12000:
                group = rng.randrange(2) if split else 0
                lo, hi = (1 + group*(n//2), (group+1)*(n//2)) if split else (1, n)
                u, v = rng.randint(lo, hi), rng.randint(lo, hi)
                edges.append((u, v) if key == 'bfs' else (u, v, rng.randrange(1001)))
            large.append((n, edges) if key == 'mst' else (n, edges, 1, n))
        groups = [[graph(*args) for args in group] for group in small + [large]]
    elif key == 'queens':
        # The complete legal input domain contains only twelve values.
        groups = [[f'{n}\n' for n in group] for group in [[4, 1, 5], [6, 7, 8, 9], [2, 3], [10], [11, 12]]]
    elif key == 'hamilton':
        def complete(n, f):
            return [[0 if i == j else f(i, j) for j in range(n)] for i in range(n)]
        small = [[[ [0, 3, 9], [2, 0, 4], [1, 1, 0] ], [[0, -1], [-1, 0]], [[0]]],
                 [complete(4, lambda i,j: abs(i-j)+1), [[0,0,5],[1,0,0],[1,1,0]], [[0,1,5],[1,0,-1],[1,1,0]], [[0,2],[3,0]]],
                 [[[0]], [[0,-1],[-1,0]], [[0,1000000],[0,0]]],
                 [[[0,1,0],[0,0,10],[0,0,0]], [[0,1,-1,9],[-1,0,1,-1],[-1,-1,0,1],[-1,-1,-1,0]], complete(5, lambda i,j: 0)]]
        large = [complete(14, lambda i,j: rng.randrange(1000001)), complete(15, lambda i,j: rng.randrange(1000001))]
        groups = [[matrix(a) for a in group] for group in small + [large]]
    elif key == 'even_pairs':
        groups = [[seq(a) for a in group] for group in [
            [[1, 2, 3], [2, 4, 6], [1]],
            [[1, 1, 1, 1], [1, 2, 3, 4], [0, 0], [-1, -2, -3]],
            [[0], [10**9, -10**9], [1, 2]],
            [[2] * 8, [1, 2] * 8, list(range(10))],
            [[rng.randint(-10**9, 10**9) for _ in range(20000)],
             [2 * i for i in range(20000)]]]]
    elif key == 'bracket_depth':
        def br(text):
            return text + '\n'
        groups = [[br(text) for text in group] for group in [
            ['()', '(())', '()()'],
            ['((()))', '(()())', '(((', ')())'],
            ['(', ')', '()()()'],
            ['(' * 100 + ')' * 100, '()' * 1000, ''.join('(' if i % 2 else ')' for i in range(999))],
            ['(' * 100000 + ')' * 100000, '()' * 100000]]]
    elif key == 'kth_smallest':
        def kth_input(values, k):
            return f'{len(values)} {k}\n' + ' '.join(map(str, values)) + '\n'
        groups = [[kth_input(a, k) for a, k in group] for group in [
            [([3, 1, 2], 2), ([5], 1), ([5, 4, 3, 2, 1], 5)],
            [([2, 2, 1], 2), ([-1, -5, 3], 1), ([0, 0, 0], 2), ([9, 7, 5, 3], 4)],
            [([10**9], 1), ([-10**9], 1), ([0, 0], 1)],
            [([7] * 200, 100), (list(range(200)), 1), (list(range(200, 0, -1)), 200)],
            [([rng.randint(-10**9, 10**9) for _ in range(20000)], 10000),
             (list(range(20000, 0, -1)), 20000)]]]
    elif key == 'island_count':
        random_rows = []
        for _ in range(300):
            random_rows.append(''.join('1' if rng.random() < 0.4 else '0' for _ in range(300)))
        full_rows = ['1' * 300 for _ in range(300)]
        groups = [[grid(rows) for rows in group] for group in [
            [['110', '010', '001'], ['111', '111', '111'], ['000', '000']],
            [['101', '010', '101'], ['11111'], ['1', '0', '1'], ['1100', '1100', '0011']],
            [['1'], ['0'], ['10101']],
            [['111', '101', '111'], ['1010', '0101', '1010', '0101'], ['111', '001', '111']],
            [random_rows, full_rows]]]
    elif key == 'min_rooms':
        starts = sorted(rng.randrange(0, 10**9 - 1000) for _ in range(20000))
        large = [[(s, s + rng.randint(1, 1000)) for s in starts],
                 [(i, i + 1) for i in range(20000)]]
        groups = [[intervals(rows) for rows in group] for group in [
            [[(0, 30), (5, 10), (15, 20)], [(7, 10), (2, 4)], [(1, 5), (5, 10)]],
            [[(1, 10), (2, 3), (3, 4), (4, 5)], [(0, 5), (1, 6), (2, 7), (3, 8)],
             [(0, 1), (2, 3), (4, 5)], [(5, 10), (5, 6), (5, 7)]],
            [[(0, 1)], [(0, 10**9)], [(0, 1), (1, 2)]],
            [[(0, 10)] * 10, [(i, i + 2) for i in range(20)], [(i, i + 1) for i in range(20)]],
            large]]
    elif key == 'subarray_sum_count':
        def pairs_input(values, target):
            return f'{len(values)} {target}\n' + ' '.join(map(str, values)) + '\n'
        groups = [[pairs_input(a, k) for a, k in group] for group in [
            [([1, 1, 1], 2), ([1, -1, 0], 0), ([5], 5)],
            [([3, 4, 7, 2, -3, 1, 4, 2], 7), ([0, 0, 0], 0), ([-1, -1, 1], 0), ([10**9, -10**9], 0)],
            [([0], 0), ([10**9], 10**9), ([-10**9], 0)],
            [([1, -1] * 1000 + [0], 0), ([2, 2, 2], 4), ([1, 2, 3], 3)],
            [([rng.randint(-1000, 1000) for _ in range(30000)], 0), ([0] * 30000, 0)]]]
    elif key == 'max_frequency_char':
        def chars(text):
            return text + '\n'
        groups = [[chars(text) for text in group] for group in [
            ['aabbbcc', 'a', 'abcabc'],
            ['aaaa', 'ababab', 'aabbccdd', 'z'],
            ['a', 'ab', 'a' * 100],
            ['zyxwvutsrqponmlkjihgfedcba', 'aabb', ''.join('abcde'[i % 5] for i in range(1000))],
            ['a' * 200000, ''.join('abcdefghijklmnopqrstuvwxyz'[i % 26] for i in range(200000))]]]
    elif key == 'two_sum_sorted':
        def two_input(values, target):
            return f'{len(values)} {target}\n' + ' '.join(map(str, values)) + '\n'
        groups = [[two_input(a, t) for a, t in group] for group in [
            [([1, 2, 4, 7], 9), ([1, 2], 3), ([1, 1], 2)],
            [([1, 2, 3], 7), ([-5, -3, 0, 2], -3), ([0, 0], 0), ([1, 2, 2, 3], 4)],
            [([10**9], 10**9), ([0], 0), ([-10**9, 10**9], 0)],
            [([2] * 100, 4), ([-3, -2, -1, 0], -3), ([1, 1, 1, 1], 2)],
            [(list(range(30000)), 29999), (list(range(30000)), 60000)]]]
    elif key == 'remove_duplicates_sorted':
        groups = [[seq(a) for a in group] for group in [
            [[1, 1, 2], [1, 2, 3], [5]],
            [[0, 0, 0], [-1, -1, 0, 0, 1], [1, 2, 2, 3, 3, 3], [7, 7]],
            [[10**9], [-10**9, 10**9], [0, 0]],
            [[1] * 50 + [2] * 50, list(range(100)), [-5] * 3 + [-4] * 2 + [-3]],
            [list(range(30000)), [7] * 30000]]]
    elif key == 'merge_intervals':
        groups = [[intervals(rows) for rows in group] for group in [
            [[(1, 3), (2, 6), (8, 10)], [(1, 4), (4, 5)], [(5, 5)]],
            [[(1, 10), (2, 3), (4, 5)], [(0, 1), (2, 3), (4, 5)], [(0, 2), (2, 4), (4, 6)],
             [(1, 4), (1, 2), (3, 8)]],
            [[(0, 10**9)], [(0, 0)], [(0, 1), (2, 3)]],
            [[(0, 10)] * 20, [(i, i + 1) for i in range(100)], [(0, 100), (10, 20), (30, 40)]],
            [[(s, s + rng.randint(0, 1000)) for s in
              sorted(rng.randrange(0, 10**9 - 1000) for _ in range(12000))],
             [(i, i + 1) for i in range(12000)]]]]
    elif key == 'bracket_types':
        def line(text):
            return text + '\n'
        groups = [[line(text) for text in group] for group in [
            ['()[]{}', '([{}])', '(]'],
            ['((()))', '([)]', '{{[()]}}', '()('],
            ['(', ')', '()'],
            ['()' * 1000, '(' * 100 + ')' * 100, '(' * 50 + ']' + ')' * 50],
            ['()' * 100000, '(' * 100000 + ')' * 100000]]]
    elif key == 'fib_mod':
        groups = [[f'{n}\n' for n in group] for group in [
            [1, 2, 10],
            [3, 5, 1000, 999999],
            [1, 1000000, 4],
            [2, 3, 6],
            [999998, 1000000]]]
    elif key == 'connected_components':
        groups = [[graph(n, edges) for n, edges in group] for group in [
            [(3, [(1, 2)]), (1, []), (4, [(1, 2), (3, 4)])],
            [(5, [(1, 2), (2, 3), (3, 4), (4, 5)]), (3, [(1, 1), (2, 2)]),
             (4, [(1, 2), (2, 3), (3, 4), (1, 4)]), (6, [(1, 2), (3, 4)])],
            [(1, []), (2, [(1, 2)]), (3, [])],
            [(4, [(1, 1), (1, 2), (1, 2), (3, 4)]), (5, [(1, 2), (2, 3), (3, 1)]), (2, [(1, 2), (1, 2)])],
            [(8000, [(i, i + 1) for i in range(1, 8000)]),
             (8000, [(rng.randint(1, 8000), rng.randint(1, 8000)) for _ in range(12000)])]]]
    elif key == 'tree_height':
        def tree_input(parents):
            return f'{len(parents)}\n' + ' '.join(map(str, parents)) + '\n'
        groups = [
            [tree_input(a) for a in [[0], [0, 1], [0, 1, 2]]],
            [tree_input(a) for a in [[0, 1, 1], [0, 1, 2, 3, 4], [0, 1, 2, 2, 2, 3, 3], [0, 1, 1, 3, 3, 5]]],
            [tree_input(a) for a in [[0], [0] + [i for i in range(1, 50)], [0, 1, 1, 2, 2, 3, 3]]],
            [tree_input(a) for a in [[0] + [1] * 30, [0] + [i for i in range(1, 100)], [0, 1, 2, 3, 4]]],
            [tree_input(a) for a in [[0] + [i for i in range(1, 50000)],
                                     [0] + [rng.randint(1, i) for i in range(1, 50000)]]]]
    elif key == 'majority_element':
        groups = [[seq(a) for a in group] for group in [
            [[1, 1, 2], [5], [2, 2, 1, 2]],
            [[1, 2, 1], [-1, -1, 2], [3, 3, 3, 1], [0, 0, 1, 0]],
            [[10**9], [-10**9, -10**9, 1], [0, 0]],
            [[1] * 60 + [2] * 40, [7] * 51 + [1] * 49, [-5] * 3],
            [[3] * 15001 + list(range(15000)), [9] * 30000]]]
    elif key == 'hanoi_moves':
        groups = [[f'{n}\n' for n in group] for group in [
            [1, 2, 3], [4, 5, 10, 20], [1, 100, 2], [63, 64, 65], [99, 100]]]
    elif key == 'pow_mod':
        groups = [[f'{a} {b} {m}\n' for a, b, m in group] for group in [
            [(2, 10, 1000), (3, 0, 7), (5, 1, 13)],
            [(2, 62, 1000000007), (10, 18, 999983), (0, 5, 7), (1, 10**18, 1000000007)],
            [(0, 0, 1), (1, 0, 1), (999999937, 1, 999999937)],
            [(2, 0, 1), (0, 0, 7), (10**9, 0, 10**9)],
            [(2, 10**18, 1000000007), (123456789, 10**18, 998244353)]]]
    elif key == 'next_greater':
        groups = [[seq(a) for a in group] for group in [
            [[2, 1, 3], [1, 2, 3], [5]],
            [[2, 2, 3], [1, 1, 1], [3, 2, 1], [4, 5, 2, 10]],
            [[1], [10**9], [-10**9, 10**9]],
            [[5] * 1000, list(range(1000)), list(range(1000, 0, -1))],
            [[rng.randint(-10**9, 10**9) for _ in range(30000)], list(range(30000, 0, -1))]]]
    elif key == 'stack_sequence_valid':
        def stack_input(values):
            return f'{len(values)}\n' + ' '.join(map(str, values)) + '\n'
        groups = [[stack_input(values) for values in group] for group in [
            [[1, 2, 3], [3, 2, 1], [2, 3, 1]],
            [[3, 1, 2], [2, 4, 1, 3], [3, 5, 4, 2, 1], [1, 2]],
            [[1], [2, 1], [1, 2]],
            [list(range(1, 1001)), list(range(1000, 0, -1)), [1, 3, 2, 5, 4]],
            [list(range(1, 20001)), list(range(20000, 0, -1))]]]
    elif key == 'topo_cycle':
        groups = [[graph(n, edges) for n, edges in group] for group in [
            [(3, [(1, 2), (2, 3)]), (3, [(1, 2), (2, 1)]), (1, [])],
            [(4, [(1, 2), (2, 3), (3, 4)]), (4, [(1, 2), (3, 2), (2, 4)]),
             (5, [(1, 2), (2, 3), (3, 1), (3, 4)]), (4, [(1, 2), (2, 2)])],
            [(1, []), (2, [(1, 2)]), (2, [(1, 2), (2, 1)])],
            [(4, [(1, 1)]), (4, [(1, 2), (1, 2), (2, 3)]), (3, [(1, 2), (2, 3), (3, 1)])],
            [(8000, [(i, i + 1) for i in range(1, 8000)]),
             (8000, [(rng.randint(1, 7999), rng.randint(1, 8000)) for _ in range(12000)])]]]
    elif key == 'longest_common_prefix':
        def lcp_input(strings):
            return f'{len(strings)}\n' + '\n'.join(strings) + '\n'
        groups = [[lcp_input(rows) for rows in group] for group in [
            [['flower', 'flow', 'flight'], ['dog', 'racecar', 'car'], ['a']],
            [['abc', 'abc', 'abc'], ['', 'abc'], ['prefix', 'pre', 'prelude'], ['x', 'x', 'x', 'x']],
            [['a', 'ab'], ['ab', 'a'], ['', '']],
            [['a' * 1000, 'a' * 999, 'a' * 1001], ['abc'] * 10, ['aaaa', 'aaab']],
            [['a' * 40000 + 'x', 'a' * 40000 + 'y', 'a' * 40000],
             ['abc' * 10000, 'abc' * 9999 + 'x']]]]
    elif key == 'palindrome_normalize':
        def pal(text):
            return text + '\n'
        groups = [[pal(text) for text in group] for group in [
            ['A man, a plan, a canal: Panama', 'race a car', '.,'],
            ['ab', 'Aa', '0P', 'ab_a'],
            ['a', '1', '   '],
            ['a' * 5000 + 'b' + 'a' * 5000, 'a' * 100000, 'a' * 50000 + 'b' * 50000],
            ['a' * 200000, 'ab' * 100000]]]
    elif key == 'combination_mod':
        groups = [[f'{n} {k}\n' for n, k in group] for group in [
            [(5, 2), (10, 0), (6, 6)],
            [(100, 50), (1000000, 1), (1000000, 999999), (7, 3)],
            [(0, 0), (1, 0), (1, 1)],
            [(1000, 500), (2000, 1000), (100000, 2)],
            [(1000000, 2), (1000000, 3)]]]
    elif key == 'sliding_window_max':
        def window_input(values, k):
            return f'{len(values)} {k}\n' + ' '.join(map(str, values)) + '\n'
        groups = [[window_input(a, k) for a, k in group] for group in [
            [([1, 3, -1, -3, 5, 3, 6, 7], 3), ([1], 1), ([5, 5, 5], 2)],
            [([1, 2, 3, 4], 2), ([4, 3, 2, 1], 2), ([-1, -2, -3], 2), ([0, 0, 0], 3)],
            [([10**9], 1), ([-10**9], 1), ([10**9, -10**9], 2)],
            [([7] * 1000, 100), (list(range(1000)), 100), (list(range(1000, 0, -1)), 999)],
            [([rng.randint(-10**9, 10**9) for _ in range(30000)], 100),
             (list(range(30000)), 1000)]]]
    elif key == 'maze_reachable':
        groups = [[grid(rows) for rows in group] for group in [
            [['...', '...', '...'], ['.#.', '#.#', '...'], ['.']],
            [['..#', '#..', '...'], ['.#', '#.'], ['..', '..'], ['.#.', '.#.', '...']],
            [['#'], ['.#'], ['..']],
            [['.#.#.', '...##', '#....', '##...', '.....'],
             ['.....', '#####', '.....', '#####', '.....'],
             ['...', '.#.', '...']],
            [['.' * 300 for _ in range(300)],
             [''.join('.' if rng.random() < 0.7 else '#' for _ in range(300)) for _ in range(300)]]]]
    elif key == 'combination_sum_count':
        def combo_input(coins, amount):
            return f'{len(coins)} {amount}\n' + ' '.join(map(str, coins)) + '\n'
        groups = [[combo_input(c, a) for c, a in group] for group in [
            [([1, 2, 5], 5), ([1, 2], 3), ([2], 3)],
            [([1, 2, 5], 10), ([1, 1, 2], 3), ([3, 5], 7), ([2, 3, 7], 12)],
            [([1], 0), ([5], 3), ([1], 0)],
            [([1, 2, 3, 4], 50), ([2, 4, 6], 30), ([1, 5, 10], 100)],
            [([1, 2, 5], 5000), ([1, 2, 3], 5000)]]]
    elif key == 'longest_same_char_run':
        def runs(text):
            return text + '\n'
        groups = [[runs(text) for text in group] for group in [
            ['aaabb', 'a', 'abcd'],
            ['aaaa', 'aabbaa', 'abbbbc', 'zz'],
            ['a', 'ab', 'aab'],
            ['abababab', 'aaabbbccc', 'z' * 1000],
            ['a' * 200000, ''.join('abcde'[i % 5] for i in range(200000))]]]
    elif key == 'count_vowels':
        groups = [[text + '\n' for text in group] for group in [
            ['hello', 'aeiou', 'xyz'],
            ['aaa', '  ', 'education', 'rhythm'],
            ['a', ' ', 'uuu'],
            ['aeiou' * 200, 'bcdfg' * 200, 'a e i o u'],
            ['a' * 200000, ''.join('abcdefghij '[i % 11] for i in range(200000))]]]
    elif key == 'leaf_count':
        def parent_input(parents):
            return f'{len(parents)}\n' + ' '.join(map(str, parents)) + '\n'
        groups = [[parent_input(a) for a in group] for group in [
            [[0, 1, 1], [0], [0, 1, 2]],
            [[0] + [1] * 10, [0, 1, 2, 3, 4], [0, 1, 1, 2, 2], [0, 1, 2, 2]],
            [[0], [0, 1], [0, 1, 1]],
            [[0] + [1] * 100, [0] + [i for i in range(1, 100)], [0, 1, 2, 3, 3]],
            [[0] + [1] * 49999, [0] + [i for i in range(1, 50000)]]]]
    elif key == 'tree_diameter':
        groups = [[graph(n, edges) for n, edges in group] for group in [
            [(4, [(1, 2), (2, 3), (3, 4)]), (4, [(1, 2), (1, 3), (1, 4)]), (2, [(1, 2)])],
            [(5, [(1, 2), (2, 3), (3, 4), (4, 5)]), (6, [(1, 2), (1, 3), (2, 4), (2, 5), (3, 6)]),
             (3, [(1, 2), (2, 3)]), (7, [(1, 2), (2, 3), (2, 4), (4, 5), (5, 6), (6, 7)])],
            [(1, []), (2, [(1, 2)]), (3, [(1, 2), (1, 3)])],
            [(100, [(1, i) for i in range(2, 101)]), (100, [(i, i + 1) for i in range(1, 100)]), (100, [(i // 2, i) for i in range(2, 101)])],
            [(30000, [(i, i + 1) for i in range(1, 30000)]),
             (30000, [(rng.randint(1, i - 1), i) for i in range(2, 30001)])]]]
    elif key == 'task_schedule_profit':
        def task_input(rows):
            return str(len(rows)) + '\n' + '\n'.join(f'{d} {p}' for d, p in rows) + '\n'
        groups = [[task_input(rows) for rows in group] for group in [
            [[(1, 5), (2, 10), (1, 3)], [(1, 1)], [(2, 5), (2, 7), (2, 9)]],
            [[(2, 5), (1, 2), (2, 4)], [(3, 1), (1, 2), (3, 3), (1, 4)], [(1, 0), (2, 0)],
             [(4, 10), (1, 3), (1, 4), (2, 6)]],
            [[(1, 0)], [(10000, 1000000)], [(1, 1), (1, 1000000)]],
            [[(1, i) for i in range(100)], [(i, 100) for i in range(1, 101)], [(i, i) for i in range(1, 101)]],
            [[(rng.randint(1, 10000), rng.randint(0, 1000000)) for _ in range(10000)],
             [(i, rng.randint(0, 1000000)) for i in range(1, 10001)]]]]
    elif key == 'find_missing_number':
        def missing_input(values):
            return f'{len(values) + 1}\n' + ' '.join(map(str, values)) + '\n'
        groups = [[missing_input(a) for a in group] for group in [
            [[1, 2, 3, 5], [2], [1, 2]],
            [[2, 3, 4, 5], [1], [1, 3], [5, 4, 3, 2]],
            [[1], [2], [1, 2, 3]],
            [list(range(1, 1000)) + list(range(1001, 2001)), [10], list(range(2, 101))],
            [list(range(1, 70000)), list(range(2, 70001))]]]
    elif key == 'maze_shortest_path':
        groups = [[grid(rows) for rows in group] for group in [
            [['...', '...', '...'], ['.#', '#.'], ['.']],
            [['..', '..'], ['....', '####', '....'], ['..#', '...', '#..'], ['.#.', '...', '..#']],
            [['#'], ['..'], ['.#']],
            [['.#.#.', '...##', '#....', '##...', '.....'], ['.....', '.....', '.....', '.....'],
             ['##.', '...', '.##']],
            [['.' * 300 for _ in range(300)],
             [''.join('.' if rng.random() < 0.75 else '#' for _ in range(300)) for _ in range(300)]]]]
    elif key == 'parentheses_score':
        def paren(text):
            return text + '\n'
        groups = [[paren(text) for text in group] for group in [
            ['()', '(())', '()()'],
            ['((()))', '()(())', '(()())', '((()()))'],
            ['()', '()()', '((()))'],
            ['(' * 100 + ')' * 100, '()' * 1000, '(' * 500 + ')' * 500],
            ['()' * 100000, '(' * 5000 + ')' * 5000 + '()' * 95000]]]
    elif key == 'subset_sum_exists':
        def subset_input(values, target):
            return f'{len(values)} {target}\n' + ' '.join(map(str, values)) + '\n'
        groups = [[subset_input(a, t) for a, t in group] for group in [
            [([1, 2, 3], 5), ([1, 2], 7), ([5], 0)],
            [([2, 4, 6], 10), ([1, 1, 1], 2), ([3, 7, 11], 15), ([9], 9)],
            [([5], 0), ([1], 1), ([2], 1)],
            [([i for i in range(1, 101)], 5000), ([100000] * 10, 1000000), ([7] * 100, 350)],
            [([rng.randint(1, 100000) for _ in range(2000)], 100000),
             ([1] * 2000, 100000)]]]
    elif key == 'bipartite_check':
        groups = [[graph(n, edges) for n, edges in group] for group in [
            [(3, [(1, 2), (2, 3)]), (3, [(1, 2), (2, 3), (3, 1)]), (1, [])],
            [(4, [(1, 2), (3, 4)]), (5, [(1, 2), (2, 3), (3, 4), (4, 5), (5, 1)]),
             (2, [(1, 2)]), (6, [(1, 2), (2, 3), (4, 5), (5, 6)])],
            [(1, []), (2, [(1, 2)]), (1, [(1, 1)])],
            [(4, [(1, 2), (1, 3), (1, 4)]), (4, [(1, 2), (2, 3), (3, 4), (4, 1)]), (5, [(1, 2), (2, 3), (3, 4), (4, 5), (5, 1)])],
            [(8000, [(i, i + 1) for i in range(1, 8000)]),
             (8000, [(i, i + 1) for i in range(1, 8000)] + [(8000, 1)])]]]
    elif key == 'undirected_cycle':
        groups = [[graph(n, edges) for n, edges in group] for group in [
            [(3, [(1, 2), (2, 3)]), (3, [(1, 2), (2, 3), (3, 1)]), (1, [])],
            [(4, [(1, 2), (2, 3), (3, 4)]), (4, [(1, 2), (2, 3), (3, 4), (4, 1)]),
             (2, [(1, 2), (1, 2)]), (2, [(1, 1)])],
            [(1, []), (1, [(1, 1)]), (2, [(1, 2)])],
            [(5, [(1, 2), (2, 3), (3, 4), (4, 5), (5, 3)]), (6, [(1, 2), (1, 2), (3, 4)]), (4, [(1, 2), (2, 1)])],
            [(8000, [(i, i + 1) for i in range(1, 8000)]),
             (8000, [(i, i + 1) for i in range(1, 8000)] + [(8000, 1)])]]]
    elif key == 'house_robber':
        groups = [[seq(a) for a in group] for group in [
            [[1, 2, 3], [2, 7, 9, 3, 1], [5]],
            [[2, 1, 1, 2], [0, 0, 0], [1, 3, 1], [4, 1, 1, 4]],
            [[0], [10**9], [1, 1]],
            [[5] * 1000, list(range(1, 1001)), [1, 100, 1, 100]],
            [[rng.randint(0, 10**9) for _ in range(30000)], [1] * 30000]]]
    elif key == 'matrix_min_path':
        def mat(rows):
            return f'{len(rows)} {len(rows[0])}\n' + '\n'.join(' '.join(map(str, row)) for row in rows) + '\n'
        groups = [[mat(rows) for rows in group] for group in [
            [[[1, 3], [1, 5]], [[7]], [[1, 2, 3], [4, 5, 6]]],
            [[[1, 2], [1, 1]], [[0, 0], [0, 0]], [[5, 1, 9], [2, 8, 3]], [[1, 9, 1], [9, 1, 9]]],
            [[[1]], [[1, 2, 3, 4]], [[1], [2], [3], [4]]],
            [[[1] * 10 for _ in range(10)], [[i + j for j in range(10)] for i in range(10)], [[2, 1], [1, 2]]],
            [[[1] * 400 for _ in range(400)],
             [[rng.randint(0, 9) for _ in range(400)] for _ in range(400)]]]]
    elif key == 'jump_game_steps':
        groups = [[seq(a) for a in group] for group in [
            [[2, 3, 1, 1, 4], [0], [1, 1, 1]],
            [[1, 1, 1, 1], [2, 0, 2, 0, 1], [5, 0, 0, 0, 0], [4, 1, 1, 1, 1]],
            [[1, 1], [1, 0], [0]],
            [[2, 2, 2, 2, 2], [1, 2, 1, 2, 1, 2], [3, 0, 0, 0, 0]],
            [[1] * 200000, [2] * 100000 + [0] * 100000]]]
    elif key == 'min_stack_ops':
        def ops(rows):
            return str(len(rows)) + '\n' + '\n'.join(rows) + '\n'
        groups = [[ops(rows) for rows in group] for group in [
            [['push 1', 'push 2', 'min', 'pop', 'min'], ['push 5', 'min'],
             ['push 3', 'push 1', 'min', 'pop', 'min']],
            [['push 2', 'push 2', 'min', 'pop', 'min'], ['push 0', 'min', 'pop'],
             ['push 10', 'push 20', 'push 30', 'min', 'pop', 'min'], ['push 7', 'pop']],
            [['push 0', 'min'], ['push 1000000000', 'min'], ['push 1', 'push 2', 'pop', 'min']],
            [['push %d' % i for i in range(100)] + ['min'],
             ['push 5', 'min', 'push 3', 'min', 'pop', 'min'],
             ['push 2', 'push 9', 'push 9', 'min', 'pop', 'min']],
            [['push %d' % (30000 - i) for i in range(30000)] + ['min'],
             ['push 1', 'push 2', 'pop', 'min'] * 10000]]]
    elif key == 'word_search':
        def word_input(rows, word):
            return f'{len(rows)} {len(rows[0])}\n' + '\n'.join(rows) + '\n' + word + '\n'
        groups = [[word_input(rows, word) for rows, word in group] for group in [
            [(['ABCE', 'SFCS', 'ADEE'], 'ABCCED'), (['ABCE', 'SFCS', 'ADEE'], 'SEE'),
             (['ABCE', 'SFCS', 'ADEE'], 'ABCB')],
            [(['A'], 'A'), (['AB'], 'AB'), (['AB', 'CD'], 'AC'), (['AA', 'AA'], 'AAAAA')],
            [(['A'], 'B'), (['AB'], 'ABC'), (['A'], 'AA')],
            [(['AAAA', 'AAAA', 'AAAA'], 'AAAAAAAAAAAA'), (['ABC', 'DEF'], 'ABCDEF'),
             (['AB', 'BA'], 'ABBA')],
            [(['A' * 50 for _ in range(50)], 'A' * 100),
             (['A' * 50 for _ in range(50)], 'B' * 100)]]]
    elif key == 'island_perimeter':
        groups = [[grid(rows) for rows in group] for group in [
            [['11', '10'], ['111', '101', '111'], ['000', '000']],
            [['1'], ['10'], ['01'], ['11', '11']],
            [['0'], ['1'], ['00', '00']],
            [['111', '111', '111'], ['101', '010', '101'], ['1', '1']],
            [['1' * 400 for _ in range(400)],
             [''.join('1' if rng.random() < 0.5 else '0' for _ in range(400)) for _ in range(400)]]]]
    elif key == 'search_rotated':
        def rotated_input(values, target):
            return f'{len(values)} {target}\n' + ' '.join(map(str, values)) + '\n'
        base = sorted(rng.sample(range(-1000000, 1000000), 30000))
        rotated = base[15000:] + base[:15000]
        groups = [[rotated_input(a, t) for a, t in group] for group in [
            [([4, 5, 6, 7, 0, 1, 2], 0), ([4, 5, 6, 7, 0, 1, 2], 3), ([1], 1)],
            [([3, 1], 1), ([5, 1, 3], 3), ([1, 3], 3), ([6, 7, 1, 2, 3, 4, 5], 6)],
            [([1], 0), ([1, 2], 2), ([2, 1], 1)],
            [(list(range(10, 20)) + list(range(0, 10)), 19), (list(range(10, 20)) + list(range(0, 10)), 0),
             (list(range(100)), 99)],
            [(rotated, rotated[0]), (rotated, 5000000)]]]
    elif key == 'count_occurrences_sorted':
        def occurrence_input(values, queries):
            return (f'{len(values)} {len(queries)}\n' + ' '.join(map(str, values)) + '\n'
                    + ' '.join(map(str, queries)) + '\n')
        groups = [[occurrence_input(a, q) for a, q in group] for group in [
            [([1, 2, 2, 3], [2, 4]), ([1, 1, 1], [1]), ([5], [5, 6])],
            [([-2, -2, 0, 0, 1], [-2, 1]), ([0, 0, 0, 0], [0, 1]), ([1, 2, 3], [3, 2, 1]),
             ([1, 1, 2, 2, 3], [2, 2])],
            [([1], [0]), ([1], [1]), ([0, 0], [0])],
            [(list(range(1000)), [i for i in range(0, 1000, 10)]), ([7] * 1000, [7, 8]), ([0, 0, 0], [0])],
            [([rng.randint(-1000000, 1000000) for _ in range(30000)],
              [rng.randint(-1000000, 1000000) for _ in range(30000)]),
             ([0] * 30000, [0, 1, -1])]]]
    elif key == 'tree_path_sum_exists':
        def path_input(parents, values, target):
            return (f'{len(parents)} {target}\n' + ' '.join(map(str, parents)) + '\n'
                    + ' '.join(map(str, values)) + '\n')
        groups = [[path_input(p, v, k) for p, v, k in group] for group in [
            [([0, 1, 1], [1, 1, 1], 2), ([0, 1, 1], [1, 1, 1], 3), ([0], [5], 5)],
            [([0, 1, 1], [0, 0, 0], 0), ([0, 1, 2], [1, 2, 3], 6), ([0, 1, 2], [1, 2, 3], 5),
             ([0, 1, 1, 2, 2], [1, 1, 1, 1, 1], 3)],
            [([0], [0], 0), ([0, 1], [1000000000, 1000000000], 2000000000), ([0, 1], [1, 2], 1)],
            [([0] + [1] * 100, [1] * 101, 2), ([0] + [i for i in range(1, 101)], [1] * 101, 101),
             ([0, 1, 2], [1, 1, 1], 3)],
            [([0] + [i for i in range(1, 50000)], [1] * 50000, 49999),
             ([0] + [i for i in range(1, 50000)], [1] * 50000, 50000)]]]
    elif key == 'permutations_dup':
        def text_input(text):
            return text + '\n'
        groups = [[text_input(text) for text in group] for group in [
            ['aab', 'a', 'abc'],
            ['aaaa', 'ab', 'aabb', 'abcabc'],
            ['a', 'ab', 'aa'],
            ['a' * 200, 'ab' * 100, ''.join('abcde'[i % 5] for i in range(200))],
            ['a' * 200000, ''.join('abcdefghijklmnopqrstuvwxyz'[i % 26] for i in range(200000))]]]
    elif key == 'count_primes':
        groups = [[f'{n}\n' for n in group] for group in [
            [10, 0, 2], [1, 100, 20, 3], [0, 1, 2], [1000, 10000, 500], [1000000, 2000000]]]
    elif key == 'max_consecutive_ones':
        groups = [[text + '\n' for text in group] for group in [
            ['10110111', '0', '1'],
            ['1111', '10001', '101010', '110011'],
            ['0', '1', '01'],
            ['1' * 1000, '10' * 500, '0' * 100],
            ['1' * 200000, '10' * 100000]]]
    elif key in ('edit_distance', 'lcs_length'):
        def pair_input(a, b):
            return a + '\n' + b + '\n'
        groups = [[pair_input(a, b) for a, b in group] for group in [
            [('horse', 'ros'), ('a', 'b'), ('abc', 'abc')],
            [('intention', 'execution'), ('abcde', 'ace'), ('', 'abc'), ('kitten', 'sitting')],
            [('a', ''), ('', ''), ('ab', 'ba')],
            [('a' * 500, 'a' * 500), ('a' * 500, 'b' * 500), ('abc' * 100, 'cba' * 100)],
            [('a' * 2000, 'b' * 2000),
             (''.join('abcdefghij'[i % 10] for i in range(2000)),
              ''.join('abcdefghij'[i % 10] for i in range(1999)) + 'x')]]]
    elif key == 'triangle_min_path':
        def triangle_input(rows):
            return f'{len(rows)}\n' + '\n'.join(' '.join(map(str, row)) for row in rows) + '\n'
        groups = [[triangle_input(rows) for rows in group] for group in [
            [[[2], [3, 4], [6, 5, 7], [4, 1, 8, 3]], [[1]], [[1], [2, 3]]],
            [[[5], [1, 9], [9, 1, 1]], [[0], [0, 0], [0, 0, 0]],
             [[1], [1, 1], [1, 1, 1], [1, 1, 1, 1]], [[9], [2, 3], [9, 9, 9]]],
            [[[1]], [[10**9]], [[1], [10**9, 10**9]]],
            [[[i + j for j in range(i + 1)] for i in range(50)],
             [[100 - i for j in range(i + 1)] for i in range(50)],
             [[5], [1, 1], [1, 1, 1]]],
            [[[rng.randint(0, 10**9) for j in range(i + 1)] for i in range(300)],
             [[1 for j in range(i + 1)] for i in range(300)]]]]
    elif key == 'floyd_shortest':
        def floyd_input(rows):
            return f'{len(rows)}\n' + '\n'.join(' '.join(map(str, row)) for row in rows) + '\n'
        def complete(n, weight):
            return [[0 if i == j else weight(i, j) for j in range(n)] for i in range(n)]
        groups = [[floyd_input(rows) for rows in group] for group in [
            [[[0, 3, -1], [-1, 0, 4], [-1, -1, 0]], [[0]], [[0, 2], [2, 0]]],
            [[[0, 1, 5], [-1, 0, 1], [-1, -1, 0]], [[0, 1], [-1, 0]],
             [[0, 10, 1], [10, 0, 10], [1, 10, 0]], [[0, -1, 3], [-1, 0, -1], [3, -1, 0]]],
            [[[0]], [[0, 0], [0, 0]], [[0, 5], [-1, 0]]],
            [complete(10, lambda i, j: (i * 7 + j * 3) % 9 + 1),
             complete(10, lambda i, j: 1000), complete(8, lambda i, j: 5)],
            [complete(40, lambda i, j: rng.randint(0, 1000)),
             complete(50, lambda i, j: rng.randint(0, 1000))]]]
    elif key == 'is_tree_check':
        groups = [[graph(n, edges) for n, edges in group] for group in [
            [(3, [(1, 2), (2, 3)]), (3, [(1, 2), (2, 3), (3, 1)]), (1, [])],
            [(4, [(1, 2), (2, 3), (3, 4)]), (4, [(1, 2), (2, 3), (3, 4), (4, 1)]),
             (2, [(1, 2), (1, 2)]), (3, [(1, 2)])],
            [(1, []), (1, [(1, 1)]), (2, [])],
            [(5, [(1, 2), (1, 3), (1, 4), (1, 5)]), (4, [(1, 2), (1, 3), (1, 4), (1, 4)]),
             (5, [(1, 2), (1, 3), (1, 4)])],
            [(8000, [(i, i + 1) for i in range(1, 8000)]),
             (8000, [(i, i + 1) for i in range(1, 8000)] + [(8000, 1)])]]]
    elif key == 'rpn_eval':
        def rpn(tokens):
            return ' '.join(tokens) + '\n'
        groups = [[rpn(tokens) for tokens in group] for group in [
            [['2', '1', '+', '3', '*'], ['4', '2', '-'], ['5']],
            [['1', '2', '+', '3', '4', '+', '*'], ['2', '3', '4', '*', '+'],
             ['10', '2', '-', '3', '*'], ['0', '5', '*']],
            [['-3', '2', '*'], ['1000000000', '1000000000', '*'], ['0']],
            [[' '.join(['1'] * 1000)], [' '.join(['2', '3', '+'] * 100)], [' '.join(['7', '7', '*'])]],
            [[' '.join(['1', '2', '+'] * 30000)], [' '.join(['5', '1', '-'] * 50000)]]]]
    elif key == 'first_unique_char':
        groups = [['leetcode', 'aabb', 'abc'], ['aabbccd', 'z', 'aabbcc', 'abcd'], ['a', 'aa', 'ab'],
                  [('a' * 100 + 'b') * 1000, ''.join('abcdefghij'[i % 10] for i in range(10000)), 'b' * 1000 + 'a'],
                  ['a' * 200000, ('a' * 199999) + 'b']]
        groups = [[text + '\n' for text in group] for group in groups]
    elif key == 'permutation_sequence':
        groups = [[f'{n} {k}\n' for n, k in group] for group in [
            [(3, 1), (3, 3), (1, 1)],
            [(3, 2), (4, 9), (2, 2), (4, 1)],
            [(1, 1), (2, 1), (2, 2)],
            [(3, 6), (4, 24), (5, 120)],
            [(8, 40320), (9, 362880)]]]
    elif key == 'product_except_self':
        groups = [[seq(a) for a in group] for group in [
            [[1, 2, 3], [2, 3], [0, 1, 2]],
            [[1, 2, 3, 4], [0, 1, 2, 3], [-1, 1, -1, 1], [5]],
            [[10**9, 10**9], [0, 0], [1]],
            [[2] * 100, [0] * 100, list(range(1, 101))],
            [[rng.randint(-10**9, 10**9) for _ in range(20000)], [0] * 20000]]]
    elif key == 'rotate_matrix_diagonal':
        def nmat(rows):
            return f'{len(rows)}\n' + '\n'.join(' '.join(map(str, row)) for row in rows) + '\n'
        groups = [[nmat(rows) for rows in group] for group in [
            [[[1, 2], [3, 4]], [[5]], [[1, 2, 3], [4, 5, 6], [7, 8, 9]]],
            [[[1, 2], [3, 4]], [[1, 0], [0, 1]], [[-1, -2], [-3, -4]],
             [[1, 2, 3], [4, 5, 6], [7, 8, 9]]],
            [[[1]], [[10**9]], [[0, 0], [0, 0]]],
            [[[i * j for j in range(10)] for i in range(10)],
             [[-i for i in range(10)] for _ in range(10)], [[2, 0], [0, 2]]],
            [[[rng.randint(-10**9, 10**9) for _ in range(200)] for _ in range(200)],
             [[1] * 200 for _ in range(200)]]]]
    elif key == 'euler_path_exists':
        groups = [[graph(n, edges) for n, edges in group] for group in [
            [(4, [(1, 2), (2, 3), (3, 4)]), (3, [(1, 2), (2, 3), (3, 1)]), (1, [])],
            [(4, [(1, 2), (3, 4)]), (5, [(1, 2), (1, 3), (1, 4), (1, 5)]),
             (4, [(1, 2), (1, 3), (1, 4)]), (2, [(1, 2), (1, 2)])],
            [(1, []), (2, [(1, 2)]), (3, [])],
            [(6, [(1, 2), (2, 3), (3, 4), (4, 5), (5, 6)]),
             (6, [(1, 2), (2, 3), (3, 1), (4, 5)]), (5, [(1, 2), (1, 3), (1, 4)])],
            [(8000, [(i, i + 1) for i in range(1, 8000)]),
             (8000, [(i, i + 1) for i in range(1, 4000)] + [(i, i + 1) for i in range(4001, 8000)])]]]
    elif key == 'bellman_ford_negative':
        groups = [[graph(n, edges) for n, edges in group] for group in [
            [(3, [(1, 2, -1), (2, 3, -1), (3, 2, -1)]), (3, [(1, 2, 1), (2, 3, 1)]), (1, [])],
            [(4, [(1, 2, -5), (2, 3, 1), (3, 4, 1)]), (3, [(1, 2, -1), (2, 3, -1), (3, 1, 3)]),
             (3, [(2, 3, -1), (3, 2, -1)]), (4, [(1, 2, 0), (2, 3, 0), (3, 4, 0)])],
            [(1, []), (2, [(1, 2, -1)]), (2, [(2, 1, -1)])],
            [(5, [(1, 2, -1), (2, 3, -1), (3, 4, -1), (4, 5, -1), (5, 2, -1)]),
             (5, [(1, 2, 1), (2, 3, 1), (3, 1, 1)]), (2, [(1, 2, -2), (2, 1, 1)])],
            [(2000, [(i, i + 1, 1) for i in range(1, 2000)]),
             (2000, [(i, i + 1, -1) for i in range(1, 2000)] + [(2000, 1, -1)])]]]
    elif key == 'maze_path_count':
        groups = [[grid(rows) for rows in group] for group in [
            [['...', '...', '...'], ['.#', '#.'], ['.']],
            [['..', '..'], ['..#', '...', '#..'], ['....', '####', '....'], ['.#.', '...', '..#']],
            [['#'], ['..'], ['.#']],
            [['.#.#.', '...##', '#....', '##...', '.....'], ['.....', '.....', '.....', '.....'], ['.#.', '...', '.#.']],
            [['.' * 300 for _ in range(300)],
             [''.join('.' if rng.random() < 0.7 else '#' for _ in range(300)) for _ in range(300)]]]]
    elif key == 'interval_intersection_count':
        large_one = [(s, s + rng.randint(0, 1000)) for s in
                     sorted(rng.randrange(0, 10**9 - 1000) for _ in range(12000))]
        groups = [[intervals(rows) for rows in group] for group in [
            [[(1, 3), (2, 4), (5, 6)], [(1, 2), (2, 3)], [(7, 7)]],
            [[(1, 10), (2, 3), (4, 5), (11, 12)], [(0, 1), (2, 3), (4, 5)], [(0, 5), (5, 10)],
             [(0, 0), (0, 0)]],
            [[(0, 0)], [(0, 10**9)], [(0, 1), (2, 3)]],
            [[(i, i + 10) for i in range(100)], [(i * 2, i * 2 + 1) for i in range(100)],
             [(5, 5)] * 100],
            [large_one, [(i, i + rng.randint(0, 5)) for i in range(12000)]]]]
    elif key == 'valid_sudoku':
        def board(rows):
            return '\n'.join(rows) + '\n'
        valid = ['53..7....', '6..195...', '.98....6.', '8...6...3', '4..8.3..1',
                 '7...2...6', '.6....28.', '...419..5', '....8..79']
        bad_row = ['55..7....', '6..195...', '.98....6.', '8...6...3', '4..8.3..1',
                   '7...2...6', '.6....28.', '...419..5', '....8..79']
        bad_box = ['53..7....', '6..195...', '.98....6.', '8...6...3', '4..8.3..1',
                   '7...2...6', '.6....28.', '...419..5', '....8..7.9'[:9]]
        groups = [[board(valid), board(bad_row), board(bad_box)]]
        groups.append([board(valid)] * 4)
        groups.append([board(['.........'] * 9), board(['1........'] + ['.........'] * 8), board(valid)])
        groups.append([board(['123456789'] + ['.........'] * 8),
                       board(['........1'] + ['.........'] * 8), board(valid)])
        groups.append([board(['12345678.'] + ['.........'] * 8), board(valid)])
        groups = [[value + '\n' if not value.endswith('\n') else value for value in group] for group in groups]
    elif key == 'valid_anagram':
        def anagram_input(a, b):
            return a + '\n' + b + '\n'
        groups = [[anagram_input(a, b) for a, b in group] for group in [
            [('abc', 'cba'), ('a', 'b'), ('', '')],
            [('listen', 'silent'), ('aabb', 'abab'), ('abc', 'ab'), ('a', 'aa')],
            [('a', 'a'), ('ab', 'ba'), ('', 'a')],
            [('a' * 1000, 'a' * 1000), ('ab' * 500, 'ba' * 500), ('abc', 'abd')],
            [('a' * 200000, 'a' * 200000),
             (''.join('abcdefghij'[i % 10] for i in range(200000)),
              ''.join('abcdefghij'[i % 10] for i in range(199999)) + 'k')]]]
    elif key == 'count_bits_sum':
        groups = [[seq(a) for a in group] for group in [
            [[1, 2, 3], [0], [7]],
            [[1, 1, 1], [2, 4, 8], [1023], [10**9]],
            [[0], [1], [2]],
            [[(1 << 20) - 1] * 100, list(range(1000)), [1 << 30]],
            [[10**9] * 40000, [0] * 200000]]]
    elif key == 'string_rotation_check':
        def rotation_input(a, b):
            return a + '\n' + b + '\n'
        groups = [[rotation_input(a, b) for a, b in group] for group in [
            [('abcde', 'cdeab'), ('abc', 'acb'), ('a', 'a')],
            [('abc', 'bca'), ('abc', 'cab'), ('abcd', 'dcba'), ('aab', 'aba')],
            [('', ''), ('a', 'aa'), ('ab', 'ba')],
            [('a' * 1000, 'a' * 1000), ('ab' * 500, 'ba' * 500), ('abc', 'bca')],
            [('a' * 200000, 'a' * 200000), ('ab' * 100000, 'ba' * 100000)]]]
    elif key == 'tree_leaf_sum':
        def leaf_input(parents, values):
            return (f'{len(parents)}\n' + ' '.join(map(str, parents)) + '\n'
                    + ' '.join(map(str, values)) + '\n')
        groups = [[leaf_input(p, v) for p, v in group] for group in [
            [([0, 1, 1], [1, 2, 3]), ([0], [7]), ([0, 1, 2], [1, 2, 3])],
            [([0] + [1] * 10, [1] * 11), ([0, 1, 2, 3], [5, 6, 7, 8]),
             ([0, 1, 1, 2, 2], [1, 2, 3, 4, 5]), ([0, 2, 2], [9, 8, 7])],
            [([0], [0]), ([0], [10**9]), ([0, 1], [10**9, 10**9])],
            [([0] + [1] * 100, [1] * 101), ([0] + [i for i in range(1, 100)], list(range(1, 101))), ([0, 1, 2], [3, 4, 5])],
            [([0] + [i for i in range(1, 50000)], [1] * 50000),
             ([0] + [1] * 49999, [2] * 50000)]]]
    elif key == 'tree_lca':
        def lca_input(parents, queries):
            lines = [f'{len(parents)} {len(queries)}', ' '.join(map(str, parents))]
            lines += [f'{u} {v}' for u, v in queries]
            return '\n'.join(lines) + '\n'
        groups = [[lca_input(p, q) for p, q in group] for group in [
            [([0, 1, 1], [(2, 3), (1, 2)]), ([0, 1, 2], [(3, 2)]), ([0], [(1, 1)])],
            [([0, 1, 1, 2, 2], [(3, 4), (4, 5), (3, 5)]),
             ([0, 1, 2, 3], [(4, 3), (2, 4), (1, 4)]),
             ([0, 1, 1], [(2, 2)]), ([0, 1, 2], [(1, 2)])],
            [([0], [(1, 1)]), ([0, 1], [(1, 2)]), ([0, 1, 1], [(2, 1)])],
            [([0] + [1] * 100, [(i, i + 1) for i in range(2, 101)]),
             ([0] + [i for i in range(1, 100)], [(i, i + 1) for i in range(1, 100)]),
             ([0, 1, 1], [(2, 3)])],
            [([0] + [i for i in range(1, 50000)], [(i, i + 1) for i in range(1, 15001)]),
             ([0] + [1] * 49999, [(i, i + 1) for i in range(2, 15002)])]]]
    elif key == 'word_break':
        def word_input(words, text):
            return f'{len(words)}\n' + '\n'.join(words) + '\n' + text + '\n'
        groups = [[word_input(w, s) for w, s in group] for group in [
            [(['ab', 'cd'], 'abcd'), (['a'], 'b'), (['a'], 'aa')],
            [(['leet', 'code'], 'leetcode'), (['a', 'b'], 'ab'), (['ab'], 'abab'), (['x'], 'y')],
            [(['a'], ''), (['abc'], 'abc'), (['a'], 'a')],
            [(['a', 'aa', 'aaa'], 'aaaaaaaaaa'), (['ab', 'abc'], 'abcab'), (['b'], 'a' * 100)],
            [(['a'], 'a' * 200000), (['ab'], 'ab' * 100000)]]]
    elif key == 'two_sum_count':
        def two_input(values, target):
            return f'{len(values)} {target}\n' + ' '.join(map(str, values)) + '\n'
        groups = [[two_input(a, t) for a, t in group] for group in [
            [([1, 2, 3], 4), ([1, 1], 2), ([5], 5)],
            [([1, 1, 2, 2], 3), ([-1, -1, 1, 1], 0), ([3, 2, 1], 4), ([0, 0, 0], 0)],
            [([10**9], 10**9), ([10**9, -10**9], 0), ([0], 0)],
            [([5] * 100, 10), ([-3, 3] * 100, 0), ([1, 2, 3, 4, 5], 5)],
            [([rng.randint(-10**9, 10**9) for _ in range(20000)], 0), ([0] * 20000, 0)]]]
    elif key == 'window_max_sum':
        def window_input(values, k):
            return f'{len(values)} {k}\n' + ' '.join(map(str, values)) + '\n'
        groups = [[window_input(a, k) for a, k in group] for group in [
            [([1, 2, 3, 4], 2), ([5], 1), ([-1, -2], 2)],
            [([2, 1, 5, 1, 3, 2], 3), ([0, 0, 0], 2), ([-5, -1, -3], 2), ([1, -1, 1, -1], 3)],
            [([10**9], 1), ([-10**9], 1), ([10**9, -10**9], 2)],
            [([7] * 1000, 100), (list(range(1000)), 500), (list(range(1000, 0, -1)), 999)],
            [([rng.randint(-10**9, 10**9) for _ in range(20000)], 1000), (list(range(20000)), 1000)]]]
    elif key == 'longest_consecutive':
        groups = [[seq(a) for a in group] for group in [
            [[100, 4, 200, 1, 3, 2], [1], [1, 1]],
            [[1, 2, 0, 1], [0, 0, 0], [-3, -2, -1, 0], [1, 3, 5, 7]],
            [[5], [-10**9], [2, 1]],
            [list(range(1000)), [5] * 1000, [1, 2, 3, 10, 11, 12, 13]],
            [[rng.randint(-10**9, 10**9) for _ in range(30000)], list(range(30000))]]]
    elif key == 'stock_max_profit':
        groups = [[seq(a) for a in group] for group in [
            [[7, 1, 5, 3, 6, 4], [7, 6, 4, 3, 1], [1]],
            [[2, 4, 1], [3, 3, 3], [1, 2, 3, 4, 5], [5, 4, 3, 2, 1]],
            [[0], [10**9], [10**9, 0]],
            [[i for i in range(1000)], [1000 - i for i in range(1000)], [1, 100] * 500],
            [list(range(60000)), list(range(60000, 0, -1))]]]
    elif key == 'matrix_boundary_sum':
        def nmat(rows):
            return f'{len(rows)} {len(rows[0])}\n' + '\n'.join(' '.join(map(str, row)) for row in rows) + '\n'
        groups = [[nmat(rows) for rows in group] for group in [
            [[[1, 2], [3, 4]], [[5]], [[1, 2, 3]]],
            [[[1, 2, 3], [4, 5, 6], [7, 8, 9]], [[1], [2], [3]], [[1, 2], [3, 4], [5, 6]],
             [[0, 0], [0, 0]]],
            [[[1]], [[10**9]], [[-1, -2], [-3, -4]]],
            [[[1] * 10 for _ in range(10)], [[i for i in range(10)] for _ in range(10)], [[2, 1], [1, 2]]],
            [[[1] * 200 for _ in range(200)],
             [[rng.randint(-10**9, 10**9) for _ in range(200)] for _ in range(200)]]]]
    elif key == 'longest_palindromic_subseq':
        groups = [[text + '\n' for text in group] for group in [
            ['bbbab', 'cbbd', 'a'],
            ['abacdfgdcaba', 'aaaa', 'abc', 'racecar'],
            ['a', 'ab', 'aa'],
            ['a' * 100, 'ab' * 100, 'abc' * 100],
            ['a' * 2000, ''.join('ab'[i % 2] for i in range(2000))]]]
    elif key == 'max_product_subarray':
        groups = [[seq(a) for a in group] for group in [
            [[2, 3, -2, 4], [-2, 0, -1], [-2]],
            [[-2, 3, -4], [0, 2], [-1, -1], [2, -5, -2, -4, 3]],
            [[0], [-10], [10]],
            [[-1] * 100, [0, 1, 2, 3], [2, -2, 2, -2]],
            [[rng.randint(-10, 10) for _ in range(20000)], [-1] * 20000]]]
    elif key == 'dijkstra_path_count':
        groups = [[graph(n, edges, s, t) for n, edges, s, t in group] for group in [
            [(3, [(1, 2, 1), (2, 3, 1), (1, 3, 2)], 1, 3),
             (3, [(1, 2, 1), (2, 3, 1)], 1, 3), (2, [(1, 2, 1)], 2, 1)],
            [(4, [(1, 2, 1), (2, 4, 1), (1, 3, 1), (3, 4, 1)], 1, 4),
             (4, [(1, 2, 1), (2, 4, 1), (1, 3, 1), (3, 4, 2)], 1, 4),
             (3, [(1, 2, 0), (2, 3, 0), (1, 3, 1)], 1, 3),
             (4, [(1, 2, 2), (2, 3, 2), (3, 4, 2)], 1, 4)],
            [(1, [], 1, 1), (2, [(1, 2, 5)], 1, 2), (2, [(2, 1, 5)], 2, 1)],
            [(5, [(1, 2, 1), (2, 5, 1), (1, 3, 1), (3, 4, 1), (4, 5, 1)], 1, 5),
             (5, [(1, 2, 0), (2, 3, 0), (3, 4, 0), (4, 5, 0), (1, 5, 0)], 1, 5),
             (6, [(1, 2, 1), (2, 6, 1), (1, 3, 1), (3, 6, 1)], 1, 6)],
            [(2000, [(i, i + 1, 1) for i in range(1, 2000)], 1, 2000),
             (2000, [(i, i + 1, 1) for i in range(1, 2000)] + [(i, i + 2, 2) for i in range(1, 1999)], 1, 2000)]]]
    elif key == 'generate_parentheses_count':
        groups = [[f'{n}\n' for n in group] for group in [
            [1, 2, 3], [4, 5, 6, 7], [0, 1, 2], [10, 100, 50], [1000, 100000]]]
    elif key == 'lru_cache_hits':
        def lru_input(capacity, accesses):
            return f'{capacity} {len(accesses)}\n' + ' '.join(map(str, accesses)) + '\n'
        groups = [[lru_input(c, a) for c, a in group] for group in [
            [(2, [1, 2, 1, 3, 1]), (1, [1, 1, 1]), (3, [1, 2, 3])],
            [(2, [1, 2, 3, 1]), (2, [2, 1, 2]), (1, [1, 2, 1]), (3, [1, 2, 3, 1, 2])],
            [(1, [5]), (1000, list(range(1000))), (2, [1, 1, 2, 2])],
            [(2, [1, 2, 1, 2] * 100), (5, [i for i in range(100)]), (3, [1, 2, 3, 4, 1, 2, 3])],
            [(1, [7] * 80000), (1000, [rng.randint(1, 2000) for _ in range(80000)])]]]
    elif key == 'third_max':
        groups = [[seq(a) for a in group] for group in [
            [[3, 2, 1], [1, 2], [2, 2, 3, 1]],
            [[1, 1, 2], [5, 2, 2], [-1, -2, -3], [1, 2, 3, 4]],
            [[1], [0, 0], [10**9, -10**9]],
            [[1, 2, 3] * 100, [5] * 1000, list(range(100, 0, -1))],
            [[rng.randint(-10**9, 10**9) for _ in range(40000)], [1, 2, 3, 4, 5]]]]
    elif key == 'subarray_sum_divisible_k':
        def divisible_input(values, k):
            return f'{len(values)} {k}\n' + ' '.join(map(str, values)) + '\n'
        groups = [[divisible_input(a, k) for a, k in group] for group in [
            [([4, 5, 0, -2, -3, 1], 5), ([5], 5), ([1, 2], 3)],
            [([0, 0, 0], 3), ([-1, 2, -1], 2), ([1, -1, 1, -1], 2), ([7, 7], 7)],
            [([1], 1), ([0], 1), ([-5], 5)],
            [([1] * 100, 2), ([-1] * 100, 2), ([5] * 100, 5)],
            [([rng.randint(-10**9, 10**9) for _ in range(20000)], 997),
             ([0] * 20000, 3)]]]
    elif key == 'kth_smallest_matrix':
        def matrix_input(rows, k):
            return (f'{len(rows)} {len(rows[0])} {k}\n'
                    + '\n'.join(' '.join(map(str, row)) for row in rows) + '\n')
        groups = [
            [matrix_input(rows, k) for rows, k in [
                ([[1, 5, 9], [10, 11, 13], [12, 13, 15]], 8),
                ([[-5]], 1), ([[1, 2], [3, 4]], 2)]],
            [matrix_input(rows, k) for rows, k in [
                ([[1, 2], [1, 3]], 3), ([[1, 1, 1], [1, 1, 1]], 4),
                ([[1, 2, 3], [2, 3, 4], [3, 4, 5]], 9), ([[0, 0], [0, 0]], 1)]],
            [matrix_input(rows, k) for rows, k in [
                ([[1]], 1), ([[-1, -1], [-1, -1]], 4), ([[1, 2], [2, 3]], 4)]],
            [matrix_input([[i * 10 + j for j in range(20)] for i in range(20)], 200),
             matrix_input([[i * 10 + j for j in range(20)] for i in range(20)], 1),
             matrix_input([[i * 10 + j for j in range(20)] for i in range(20)], 400)],
            [matrix_input([[i * 100 + j for j in range(250)] for i in range(250)], 30000),
             matrix_input([[i + j for j in range(200)] for i in range(200)], 20000)]]
    elif key == 'climb_stairs_count':
        groups = [[f'{n}\n' for n in group] for group in [
            [1, 2, 3], [4, 5, 10, 20], [1, 1000000, 2], [100, 1000], [999999, 1000000]]]
    elif key == 'min_cost_climbing_stairs':
        groups = [[seq(a) for a in group] for group in [
            [[10, 15, 20], [1, 100, 1, 1, 1, 100, 1, 1, 100, 1], [5]],
            [[0, 0, 0], [1, 2], [2, 1], [10, 15, 20, 25]],
            [[0], [0, 0], [10**9]],
            [[i for i in range(100)], [1] * 100, [2, 4, 6]],
            [[rng.randint(0, 10**9) for _ in range(100000)], [1] * 100000]]]
    elif key == 'circular_robber':
        groups = [[seq(a) for a in group] for group in [
            [[2, 3, 2], [1], [5]],
            [[1, 2, 3, 1], [0, 0, 0], [1, 2], [2, 7, 9, 3, 1]],
            [[0], [10**9], [1, 1]],
            [[1, 2, 3, 4, 5], [5, 4, 3, 2, 1], [1, 100, 1, 100]],
            [[rng.randint(0, 10**9) for _ in range(30000)], [1] * 30000]]]
    elif key == 'graph_connected_pair':
        groups = [[graph(n, edges, s, t) for n, edges, s, t in group] for group in [
            [(3, [(1, 2), (2, 3)], 1, 3), (3, [(1, 2)], 1, 3), (2, [], 1, 1)],
            [(4, [(1, 2), (3, 4)], 1, 3), (5, [(1, 2), (2, 3), (3, 4), (4, 5)], 1, 5),
             (3, [(1, 2), (1, 3)], 2, 3), (4, [(1, 1)], 2, 4)],
            [(1, [], 1, 1), (2, [(1, 2)], 1, 2), (2, [], 1, 2)],
            [(5, [(1, 2), (2, 3)], 4, 5), (5, [(1, 2), (1, 3), (1, 4), (1, 5)], 2, 5)],
            [(8000, [(i, i + 1) for i in range(1, 8000)], 1, 8000),
             (8000, [(i, i + 1) for i in range(1, 4000)] + [(i, i + 1) for i in range(4001, 8000)], 1, 8000)]]]
    elif key == 'max_degree':
        groups = [[graph(n, edges) for n, edges in group] for group in [
            [(3, [(1, 2), (2, 3)]), (3, [(1, 2), (2, 3), (3, 1)]), (1, [])],
            [(4, [(1, 2), (1, 3), (1, 4)]), (3, [(1, 2), (2, 3)]), (2, [(1, 2), (1, 2)]), (4, [(1, 1)])],
            [(1, []), (2, [(1, 2)]), (3, [])],
            [(5, [(1, 2), (1, 2), (1, 2)]), (5, [(1, 1), (2, 2)])],
            [(8000, [(i, i + 1) for i in range(1, 8000)]), (8000, [(1, i) for i in range(2, 8000)])]]]
    elif key == 'largest_island_area':
        groups = [[grid(rows) for rows in group] for group in [
            [['110', '010', '001'], ['111', '111', '111'], ['000', '000']],
            [['101', '010', '101'], ['11111'], ['1', '0', '1'], ['1100', '1100', '0011']],
            [['0'], ['1'], ['00', '00']],
            [['111', '101', '111'], ['1010', '0101', '1010', '0101'], ['110', '110', '001']],
            [[('1' if rng.random() < 0.4 else '0') for _ in range(300)] for _ in range(300)],
             [['1' * 300 for _ in range(300)]]]]
    elif key == 'count_divisors':
        groups = [[f'{n}\n' for n in group] for group in [
            [1, 12, 36], [100, 97, 10**12], [1, 2, 3], [10**6, 999983], [10**12, 999999999989]]]
    elif key == 'gcd_lcm':
        groups = [[f'{a} {b}\n' for a, b in group] for group in [
            [(2, 3), (1, 1), (6, 8)],
            [(12, 18), (5, 7), (100, 75), (10**9, 10**9)],
            [(1, 1), (1, 10**9), (10**9, 1)],
            [(999983, 1000000), (48, 180)],
            [(999999937, 1000000000), (999999998, 999999999)]]]
    elif key == 'remove_element_count':
        def remove_input(values, target):
            return f'{len(values)} {target}\n' + ' '.join(map(str, values)) + '\n'
        groups = [[remove_input(a, v) for a, v in group] for group in [
            [([3, 2, 2, 3], 3), ([1], 1), ([4, 5], 6)],
            [([1, 2, 3, 4], 2), ([0, 0, 0], 0), ([-1, -1, 1], -1), ([7, 7, 7], 7)],
            [([10**9], 10**9), ([0], 1), ([1, 1], 1)],
            [([1, 2, 1, 2, 1], 1), (list(range(1000)), 500)],
            [([rng.randint(-10**9, 10**9) for _ in range(20000)], 0), ([5] * 20000, 5)]]]
    elif key == 'can_place_flowers':
        def flowers_input(values, k):
            return f'{len(values)} {k}\n' + ' '.join(map(str, values)) + '\n'
        groups = [[flowers_input(a, k) for a, k in group] for group in [
            [([1, 0, 0, 0, 1], 1), ([1, 0, 0, 0, 1], 2), ([0], 1)],
            [([0, 0, 0], 2), ([1, 0, 1], 1), ([0, 0], 1), ([1, 0, 0], 1)],
            [([0], 0), ([0], 2), ([1], 1)],
            [([0] * 100, 100), ([1] * 100, 1), ([0, 1] * 50, 25)],
            [([0] * 20000, 10000), ([1] * 20000, 1)]]]
    elif key == 'digit_sum':
        groups = [[f'{n}\n' for n in group] for group in [
            [0, 12345, 999], [10, 100, 10**18, 987654321], [0, 1, 9], [111111, 2024, 123456789], [10**18, 999999999999999999]]]
    elif key == 'count_words':
        groups = [[text + '\n' for text in group] for group in [
            ['hello world', 'a', '   '], ['a b c', '  a  b  ', 'abc def ghi', 'aaa'], ['', ' ', '  a'], ['a' * 100, 'a b ' * 100, 'abc def'], ['a ' * 100000, 'word']]]
    elif key == 'perfect_square_check':
        groups = [[f'{n}\n' for n in group] for group in [
            [0, 16, 15], [1, 2, 100, 10**12], [0, 1, 4], [999999999999, 1000000000000, 49], [2, 999999999989]]]
    elif key == 'prime_factor_count':
        groups = [[f'{n}\n' for n in group] for group in [
            [12, 97, 8], [100, 999983, 10**12, 30], [2, 3, 4], [1024, 999999999989, 4096], [10**12, 999999999999]]]
    elif key == 'hamming_distance':
        groups = [[f'{a} {b}\n' for a, b in group] for group in [
            [(1, 4), (0, 0), (3, 1)], [(5, 2), (10, 10), (7, 0), (255, 0)], [(0, 1), (1, 0), (10**18, 10**18)], [(12345, 54321), (1024, 1023), (0, 10**18)], [(10**18, 1), (2**60, 2**60 - 1)]]]
    elif key == 'array_range':
        groups = [[seq(a) for a in group] for group in [
            [[3, 1, 4], [5], [-1, -5, 2]], [[0, 0], [10**9, -10**9], [1, 2, 3, 4], [-3, -2, -1]], [[7], [10**9], [-10**9, 10**9]], [[5] * 100, list(range(1000)), [1, 3]], [[rng.randint(-10**9, 10**9) for _ in range(20000)], [1, 2]]]]
    elif key == 'is_arithmetic':
        groups = [[seq(a) for a in group] for group in [
            [[1, 2, 3], [5], [1, 3, 5]], [[1, 2, 4], [0, 0, 0], [10, 5, 0], [7, 7]], [[1], [1, 2], [2, 1]], [[i for i in range(100)], [1] * 100, [2, 4, 6]], [[i * 3 for i in range(20000)], [1, 2, 4]]]]
    elif key == 'count_uppercase':
        groups = [[text + '\n' for text in group] for group in [
            ['ABC', 'abc', 'AbC'], ['HelloWorld', 'AAAA', 'aaaa', 'aBcD'], ['A', 'z', 'ABCdef'], ['ABCDEFGHIJ' * 100, 'abc' * 100, 'Ab'], ['A' * 200000, 'aA' * 100000]]]
    elif key == 'reverse_equal':
        groups = [[text + '\n' for text in group] for group in [
            ['aba', 'ab', 'a'], ['racecar', 'abc', 'aa', 'abba'], ['a', 'ab', 'aa'], ['a' * 1000, 'ab' * 500, 'abcba'], ['a' * 200000, 'ab' * 100000]]]
    elif key == 'binary_gap':
        groups = [[f'{n}\n' for n in group] for group in [
            [9, 1, 5], [22, 8, 10**18, 6], [1, 2, 3], [1000000000000000000, 1048576, 1024], [2**60, 2**60 - 1]]]
    elif key == 'even_sum':
        groups = [[seq(a) for a in group] for group in [
            [[1, 2, 3], [2, 4], [-1, -2]], [[0, 0], [1, 3], [10**9, 2], [-2, -4, -6]],
            [[1], [2], [-3]], [[5] * 100, [2] * 1000, [1, 2, 4]],
            [[rng.randint(-10**9, 10**9) for _ in range(20000)], [1] * 20000]]]
    elif key == 'count_negative':
        groups = [[seq(a) for a in group] for group in [
            [[-1, 0, 1], [-5], [2, 3]], [[-1, -2, -3], [0, 0], [1, 2, 3], [-1, 1]],
            [[-1], [0], [10**9]], [[-1] * 1000, list(range(1000)), [1, -2]],
            [[-1] * 20000, [1] * 20000]]]
    elif key == 'max_of_three':
        groups = [[f'{a} {b} {c}\n' for a, b, c in group] for group in [
            [(1, 2, 3), (3, 2, 1), (5, 5, 5)],
            [(0, -1, 1), (-5, -2, -3), (10**9, 0, -10**9), (7, 7, 6)],
            [(0, 0, 0), (1, 1, 1), (-1, -1, -1)],
            [(100, 99, 98), (-100, -99, -98), (0, 0, 1)],
            [(10**9, 10**9, 10**9), (-10**9, -10**9, -10**9)]]]
    elif key in ('count_char', 'first_position'):
        def char_input(text, char):
            return text + '\n' + char + '\n'
        groups = [[char_input(t, c) for t, c in group] for group in [
            [('hello', 'l'), ('abc', 'z'), ('a', 'a')],
            [('aaaa', 'a'), ('Hello', 'h'), ('abcabc', 'b'), ('', 'a')],
            [('a', 'a'), ('ab', 'b'), ('abc', 'c')],
            [('a' * 1000, 'a'), ('ab' * 500, 'b'), ('abcabc', 'c')],
            [('a' * 200000, 'a'), ('ab' * 100000, 'a')]]]
    elif key == 'digit_sum_divisible_three':
        groups = [[f'{n}\n' for n in group] for group in [
            [0, 12, 11], [3, 9, 10, 10**18], [0, 1, 2],
            [123456789, 999999999999999999, 999], [10**18, 111111111111111111]]]
    elif key == 'reverse_number':
        groups = [[f'{n}\n' for n in group] for group in [
            [0, 120, 123], [1000, 5, 987654321, 10**18], [0, 1, 10],
            [1200, 1000000009, 7], [10**18, 999999999999999999]]]
    elif key == 'count_multiples':
        groups = [[f'{n} {k}\n' for n, k in group] for group in [
            [(10, 3), (1, 1), (5, 10)],
            [(100, 7), (10**18, 10**9), (10, 2), (3, 1)],
            [(1, 1), (1, 2), (10**18, 10**18)],
            [(1000000, 3), (999999, 7), (10, 1)],
            [(10**18, 1), (10**18, 10**18)]]]
    elif key == 'triangle_valid':
        groups = [[f'{a} {b} {c}\n' for a, b, c in group] for group in [
            [(3, 4, 5), (1, 2, 3), (2, 2, 2)],
            [(5, 5, 5), (1, 1, 1), (2, 3, 4), (10**9, 10**9, 10**9)],
            [(1, 1, 1), (1, 1, 2), (0, 0, 0)],
            [(6, 8, 10), (7, 10, 5), (3, 3, 3)],
            [(10**9, 10**9, 10**9 - 1), (1, 1, 10**9)]]]
    else:
        raise ValueError(key)
    assert [len(group) for group in groups] == ([3, 4, 2, 1, 2] if key == 'queens' else [3, 4, 3, 3, 2]), key
    return [(kind, value) for kind, group in zip(('sample', 'ordinary', 'boundary', 'special', 'large'), groups) for value in group]
































