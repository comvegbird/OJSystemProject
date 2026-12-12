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
    else:
        raise ValueError(key)
    assert [len(group) for group in groups] == ([3, 4, 2, 1, 2] if key == 'queens' else [3, 4, 3, 3, 2]), key
    return [(kind, value) for kind, group in zip(('sample', 'ordinary', 'boundary', 'special', 'large'), groups) for value in group]
