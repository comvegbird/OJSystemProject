"""Rebuild one realistic algorithms course, one 25-student class and judged submissions."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.parse

import bootstrap
from bootstrap import Api, import_bank, login, seed_submissions
from catalog import BY_KEY
from generate import build
from knowledge import KNOWLEDGE_POINTS, PROBLEM_KP

HERE = Path(__file__).resolve().parent
MARK = 'OJ_TEACHING_SAMPLE_DP'

# Three chapter assignments. Every assignment takes eight questions from its own chapter and
# every chapter of the syllabus keeps at least eight questions available for future homework.
ASSIGNMENT_PLAN = [
    {
        'chapter': '搜索与回溯', 'title': '搜索与回溯作业',
        'keys': ['island_count', 'word_search', 'island_perimeter', 'maze_reachable',
                 'queens', 'permutation_sequence', 'maze_path_count', 'bipartite_check'],
        'pool': ['island_count', 'maze_reachable', 'word_search'],
        'window': [-14, -13, -12, -11, -10], 'created': -15, 'deadline': -9,
    },
    {
        'chapter': '图论算法', 'title': '图论算法作业',
        'keys': ['bfs', 'dijkstra', 'mst', 'connected_components',
                 'topo_cycle', 'bipartite_check', 'undirected_cycle', 'euler_path_exists'],
        'pool': ['dijkstra', 'mst', 'bfs'],
        'window': [-9, -8, -7, -6, -5], 'created': -10, 'deadline': -4,
    },
    {
        'chapter': '动态规划', 'title': '动态规划作业',
        'keys': ['max_subarray', 'weighted_activity', 'knapsack', 'lis',
                 'coin_change', 'grid_paths', 'house_robber', 'edit_distance'],
        'pool': ['max_subarray', 'weighted_activity', 'knapsack', 'lis',
                 'coin_change', 'grid_paths', 'house_robber', 'edit_distance'],
        'window': [-5, -4, -3, -2, -1], 'created': -6, 'deadline': -0.75,
    },
]
PARTIAL_PASSED = [5, 4, 3, 2, 5]
PRACTICE_KEYS = ['binary_search', 'activity', 'inversions', 'kth_smallest', 'even_pairs']
EXTRA_KNOWLEDGE = [
    ('union_find_apply', '并查集应用', '树与并查集'),
    ('greedy_select', '贪心选择', '贪心算法'),
]
EXTRA_PROBLEM_KP = {
    'union_find_apply': ['mst', 'connected_components', 'is_tree_check',
                         'undirected_cycle', 'bipartite_check'],
    'greedy_select': ['third_max'],
}
STUDENT_NAMES = [
    '陈曦', '林一凡', '周明远', '赵思远', '孙可欣', '吴宇航', '郑雨桐', '冯浩然',
    '沈佳宁', '何俊杰', '高若彤', '罗子墨', '梁思琪', '宋天佑', '唐欣怡',
    '许志远', '韩沐辰', '曹语嫣', '邓景行', '彭雅雯', '蒋承泽', '蔡欣然',
    '潘昱辰', '袁诗涵', '董浩然',
]

ALTERNATIVES = {
    'max_subarray': [
        '''import sys
values = list(map(int, sys.stdin.buffer.read().split()))[1:]
prefix = minimum = 0
answer = -10**30
for value in values:
    prefix += value
    answer = max(answer, prefix - minimum)
    minimum = min(minimum, prefix)
print(answer)
''',
        '''import sys
values = list(map(int, sys.stdin.buffer.read().split()))[1:]
ending = answer = values[0]
for value in values[1:]:
    if ending < 0:
        ending = value
    else:
        ending += value
    answer = max(answer, ending)
print(answer)
''',
    ],
    'weighted_activity': [
        '''import bisect
import sys
data = list(map(int, sys.stdin.buffer.read().split()))
jobs = sorted((data[i], data[i+1], data[i+2]) for i in range(1, len(data), 3))
starts = [job[0] for job in jobs]
n = len(jobs)
dp = [0] * (n + 1)
for i in range(n - 1, -1, -1):
    start, end, value = jobs[i]
    nxt = bisect.bisect_left(starts, end, i + 1)
    dp[i] = max(dp[i + 1], value + dp[nxt])
print(dp[0])
''',
        '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
jobs = sorted((data[i+1], data[i], data[i+2]) for i in range(1, len(data), 3))
ends = [job[0] for job in jobs]
dp = [0] * (len(jobs) + 1)
for i, (end, start, value) in enumerate(jobs):
    left, right = 0, i
    while left < right:
        middle = (left + right) // 2
        if ends[middle] <= start:
            left = middle + 1
        else:
            right = middle
    dp[i+1] = max(dp[i], dp[left] + value)
print(dp[-1])
''',
    ],
    'knapsack': [
        '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, capacity = data[:2]
previous = [0] * (capacity + 1)
for i in range(n):
    weight, value = data[2+2*i:4+2*i]
    current = previous.copy()
    for c in range(weight, capacity + 1):
        current[c] = max(previous[c], previous[c-weight] + value)
    previous = current
print(previous[capacity])
''',
        '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, capacity = data[:2]
states = {0: 0}
for i in range(n):
    weight, value = data[2+2*i:4+2*i]
    for used, best in list(states.items()):
        if used + weight <= capacity:
            states[used+weight] = max(states.get(used+weight, 0), best + value)
print(max(states.values(), default=0))
''',
    ],
    'lis': [
        '''import sys
values = list(map(int, sys.stdin.buffer.read().split()))[1:]
tails = []
for value in values:
    left, right = 0, len(tails)
    while left < right:
        middle = (left + right) // 2
        if tails[middle] < value:
            left = middle + 1
        else:
            right = middle
    if left == len(tails):
        tails.append(value)
    else:
        tails[left] = value
print(len(tails))
''',
        '''import sys
values = list(map(int, sys.stdin.buffer.read().split()))[1:]
ordered = sorted(set(values))
rank = {value: i for i, value in enumerate(ordered)}
size = 1
while size < len(ordered) + 2:
    size *= 2
tree = [0] * (2 * size)
def prefix_max(end):
    result = 0
    left = size
    right = size + end
    while left < right:
        if left & 1:
            result = max(result, tree[left])
            left += 1
        if right & 1:
            right -= 1
            result = max(result, tree[right])
        left //= 2
        right //= 2
    return result
for value in values:
    position = rank[value]
    best = prefix_max(position) + 1
    position += size
    while position:
        tree[position] = max(tree[position], best)
        position //= 2
print(max(tree))
''',
    ],
    'coin_change': [
        '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, amount = data[:2]
coins = data[2:2+n]
dp = [amount + 1] * (amount + 1)
dp[0] = 0
for coin in coins:
    for value in range(coin, amount + 1):
        dp[value] = min(dp[value], dp[value-coin] + 1)
print(-1 if dp[amount] > amount else dp[amount])
''',
        '''from collections import deque
import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, amount = data[:2]
coins = sorted(set(data[2:2+n]))
distance = [-1] * (amount + 1)
distance[0] = 0
queue = deque([0])
while queue:
    value = queue.popleft()
    if value == amount:
        break
    for coin in coins:
        nxt = value + coin
        if nxt > amount:
            break
        if distance[nxt] < 0:
            distance[nxt] = distance[value] + 1
            queue.append(nxt)
print(distance[amount])
''',
    ],
    'grid_paths': [
        '''import sys
lines = sys.stdin.buffer.read().split()
n, m = map(int, lines[:2])
previous = [0] * m
for i in range(n):
    current = [0] * m
    for j in range(m):
        if lines[2+i][j] == 35:
            continue
        if i == 0 and j == 0:
            current[j] = 1
        else:
            current[j] = ((previous[j] if i else 0) + (current[j-1] if j else 0)) % 1000000007
    previous = current
print(previous[-1])
''',
        '''import sys
lines = sys.stdin.buffer.read().split()
n, m = map(int, lines[:2])
previous = {}
for i in range(n):
    current = {}
    for j in range(m):
        if lines[2+i][j] == 35:
            continue
        if i == 0 and j == 0:
            current[j] = 1
        else:
            value = previous.get(j, 0) + current.get(j-1, 0)
            if value:
                current[j] = value % 1000000007
    previous = current
print(previous.get(m-1, 0))
''',
    ],
    'house_robber': [
        '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
values = data[1:1+data[0]]
dp = [0] * (len(values) + 1)
dp[1] = values[0]
for i in range(2, len(values) + 1):
    dp[i] = max(dp[i-1], dp[i-2] + values[i-1])
print(dp[-1])
''',
        '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
skip = take = 0
for value in data[1:1+data[0]]:
    skip, take = max(skip, take), skip + value
print(max(skip, take))
''',
    ],
    'edit_distance': [
        '''from array import array
import sys
lines = sys.stdin.read().splitlines()
a = lines[0] if lines else ''
b = lines[1] if len(lines) > 1 else ''
previous = array('i', range(len(b) + 1))
for i, char in enumerate(a, 1):
    current = array('i', [i]) + array('i', [0]) * len(b)
    for j, other in enumerate(b, 1):
        if char == other:
            current[j] = previous[j-1]
        else:
            current[j] = min(previous[j], current[j-1], previous[j-1]) + 1
    previous = current
print(previous[-1])
''',
        '''import sys
lines = sys.stdin.read().splitlines()
a = lines[0] if lines else ''
b = lines[1] if len(lines) > 1 else ''
if len(b) > len(a):
    a, b = b, a
previous = list(range(len(b) + 1))
for i in range(1, len(a) + 1):
    current = [i] + [0] * len(b)
    for j in range(1, len(b) + 1):
        substitution = previous[j-1] + (a[i-1] != b[j-1])
        current[j] = min(substitution, previous[j] + 1, current[j-1] + 1)
    previous = current
print(previous[-1])
''',
    ],
}

WRONG = {
    'max_subarray': ('WA', '''import sys
values = list(map(int, sys.stdin.buffer.read().split()))[1:]
best = current = 0
for value in values:
    current = max(0, current + value)
    best = max(best, current)
print(best)
'''),
    'weighted_activity': ('WA', '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
jobs = sorted((data[i+1], data[i], data[i+2]) for i in range(1, len(data), 3))
end = -1
answer = 0
for finish, start, value in jobs:
    if start >= end:
        answer += value
        end = finish
print(answer)
'''),
    'knapsack': ('WA', '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, capacity = data[:2]
dp = [0] * (capacity + 1)
for i in range(n):
    weight, value = data[2+2*i:4+2*i]
    for c in range(weight, capacity + 1):
        dp[c] = max(dp[c], dp[c-weight] + value)
print(dp[capacity])
'''),
    'lis': ('WA', '''import bisect
import sys
tails = []
for value in list(map(int, sys.stdin.buffer.read().split()))[1:]:
    index = bisect.bisect_right(tails, value)
    if index == len(tails):
        tails.append(value)
    else:
        tails[index] = value
print(len(tails))
'''),
    'coin_change': ('WA', '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, amount = data[:2]
count = 0
for coin in sorted(data[2:2+n], reverse=True):
    count += amount // coin
    amount %= coin
print(count if amount == 0 else -1)
'''),
    'grid_paths': ('WA', '''import sys
lines = sys.stdin.buffer.read().split()
n, m = map(int, lines[:2])
dp = [1] * m
for row in lines[2:2+n]:
    for j in range(m):
        if j:
            dp[j] = (dp[j] + dp[j-1]) % 1000000007
print(dp[-1])
'''),
    'house_robber': ('WA', '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
values = data[1:1+data[0]]
print(max(sum(values[::2]), sum(values[1::2])))
'''),
    'edit_distance': ('WA', '''import sys
lines = sys.stdin.read().splitlines()
a = lines[0] if lines else ''
b = lines[1] if len(lines) > 1 else ''
print(abs(len(a) - len(b)) + sum(x != y for x, y in zip(a, b)))
'''),
}

WRONG_GRAPH = {
    'bfs': ('WA', '''import sys
sys.setrecursionlimit(200000)
data = list(map(int, sys.stdin.buffer.read().split()))
n, m, start, target = data[:4]
graph = [[] for _ in range(n + 1)]
for i in range(m):
    u, v = data[4 + 2 * i:6 + 2 * i]
    graph[u].append(v)
    graph[v].append(u)
dist = [-1] * (n + 1)
def dfs(node, depth):
    if dist[node] >= 0:
        return
    dist[node] = depth
    for nxt in graph[node]:
        if dist[nxt] < 0:
            dfs(nxt, depth + 1)
dfs(start, 0)
print(dist[target])
'''),
    'dijkstra': ('WA', '''from collections import deque
import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m, start, target = data[:4]
graph = [[] for _ in range(n + 1)]
for i in range(m):
    u, v = data[4 + 3 * i:6 + 3 * i]
    graph[u].append(v)
dist = [-1] * (n + 1)
dist[start] = 0
queue = deque([start])
while queue:
    u = queue.popleft()
    for v in graph[u]:
        if dist[v] < 0:
            dist[v] = dist[u] + 1
            queue.append(v)
print(-1 if dist[target] < 0 else dist[target])
'''),
    'mst': ('WA', '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[:2]
edges = sorted((data[4 + 3 * i], data[2 + 3 * i], data[3 + 3 * i]) for i in range(m))
total = 0
for weight, u, v in edges[:max(n - 1, 0)]:
    total += weight
print(total)
'''),
}

WRONG_SEARCH = {
    'island_count': ('WA', '''import sys
words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
rows = words[2:2 + n]
total = 0
for i in range(n):
    for j in range(m):
        if rows[i][j] != '1':
            continue
        if j == 0 or rows[i][j - 1] != '1':
            total += 1
print(total)
'''),
    'maze_reachable': ('WA', '''from collections import deque
import sys
words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
rows = words[2:2 + n]
seen = [[False] * m for _ in range(n)]
queue = deque([(0, 0)])
seen[0][0] = True
while queue:
    x, y = queue.popleft()
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = x + dx, y + dy
        if 0 <= nx < n and 0 <= ny < m and not seen[nx][ny]:
            seen[nx][ny] = True
            queue.append((nx, ny))
print(1 if seen[n - 1][m - 1] else 0)
'''),
    'word_search': ('WA', '''import sys
words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
grid = words[2:2 + n]
word = words[2 + n]
for i in range(n):
    for j in range(m - len(word) + 1):
        if grid[i][j:j + len(word)] == word:
            print(1)
            raise SystemExit
print(0)
'''),
}


def wrong_code(key):
    for table in (WRONG, WRONG_GRAPH, WRONG_SEARCH):
        if key in table:
            return table[key]
    raise KeyError('no designed mistake for ' + key)


PARTIAL_ERRORS = {
    'lis': ('TLE', '''import sys
values = list(map(int, sys.stdin.buffer.read().split()))[1:]
dp = [1] * len(values)
for i in range(len(values)):
    for j in range(i):
        if values[j] < values[i]:
            dp[i] = max(dp[i], dp[j] + 1)
print(max(dp))
'''),
    'edit_distance': ('RE', '''import sys
sys.setrecursionlimit(300)
lines = sys.stdin.read().splitlines()
a, b = lines[0], lines[1]
def distance(i, j):
    if i == 0:
        return j
    if j == 0:
        return i
    if a[i-1] == b[j-1]:
        return distance(i-1, j-1)
    return 1 + min(distance(i-1, j), distance(i, j-1), distance(i-1, j-1))
print(distance(len(a), len(b)))
'''),
}


def correct_code(bank, key, variant):
    if variant == 0 or key not in ALTERNATIVES:
        return bank[key]['reference']
    return ALTERNATIVES[key][(variant - 1) % len(ALTERNATIVES[key])]


def mysql(container, database, user, password, sql):
    command = ['docker', 'exec', '-i', container, 'mysql', '--protocol=tcp', '-h', '127.0.0.1',
               '-u', user, '-p' + password, database]
    result = subprocess.run(command, input=sql, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError('MySQL sample update failed: ' + result.stderr[-1200:])


def reset_database(args):
    mysql(args.mysql_container, args.db_name, args.db_user, args.db_password, '''
SET FOREIGN_KEY_CHECKS=0;
DELETE FROM ai_model_call;
DELETE FROM ai_mistake_analysis;
DELETE FROM class_showcase;
DELETE FROM teaching_review;
DELETE FROM outbox_event;
DELETE FROM judge_job;
DELETE FROM submission;
DELETE FROM assignment_problem;
DELETE FROM assignment;
DELETE FROM class_student;
DELETE FROM class_group;
DELETE FROM problem_knowledge_point;
DELETE FROM knowledge_point;
DELETE FROM chapter;
DELETE FROM course;
DELETE FROM app_user WHERE role='STUDENT';
SET FOREIGN_KEY_CHECKS=1;
''')


def create_syllabus(teacher, admin, teacher_user, bank, ids):
    course = admin.call('/admin/courses', 'POST', {
        'code': 'ALGO-2026', 'title': '算法设计与分析',
        'description': '面向算法设计、复杂度分析与问题求解实践，覆盖动态规划、图论、分治和贪心等核心内容。',
        'teacherId': teacher_user['id'],
    })
    chapters = {}
    points = {}
    groups = []
    for _, title, group in list(KNOWLEDGE_POINTS) + EXTRA_KNOWLEDGE:
        if group not in groups:
            groups.append(group)
    for order, title in enumerate(groups, 1):
        chapters[title] = teacher.call('/chapters', 'POST', {
            'courseId': course['id'], 'title': title, 'sortOrder': order,
        })
    for code, title, group in list(KNOWLEDGE_POINTS) + EXTRA_KNOWLEDGE:
        points[code] = teacher.call('/knowledge-points', 'POST', {
            'chapterId': chapters[group]['id'], 'title': title,
            'description': title + '的核心概念、典型模型与解题方法。',
        })
    for problem in bank:
        codes = list(PROBLEM_KP[problem['key']])
        for code, members in EXTRA_PROBLEM_KP.items():
            if problem['key'] in members:
                codes.append(code)
        teacher.call(f'/problems/{ids[problem["key"]]}/knowledge-points', 'PUT', {
            'knowledgePointIds': [points[code]['id'] for code in dict.fromkeys(codes)],
        })
    # Every chapter must be able to host an eight question assignment.
    for title, chapter in chapters.items():
        total = teacher.call(f'/chapters/{chapter["id"]}/problems?page=1&pageSize=1')['total']
        if total < 8:
            raise RuntimeError(f'章节「{title}」只有 {total} 道关联题，无法布置 8 题作业')
    return course, chapters


def build_assignment_tasks(plan, index, bank, ids, assignment_id):
    """Ordered submission plan for one chapter assignment."""
    by_key = {p['key']: p for p in bank}
    keys = plan['keys']
    pool = plan['pool']
    tasks = []
    counter = Counter()

    def add(user, key, kind, verdict, code):
        order = counter[user]
        counter[user] += 1
        slot = f's{user+1:02}-a{index}-{order:02}-{kind}'
        tasks.append({
            'slot': slot, 'user': user, 'key': key, 'problemId': ids[key],
            'assignmentId': assignment_id, 'expected': verdict,
            'code': f'# {MARK}:{slot}\n' + code,
        })

    # Three students answer every question correctly on the first try.
    for user in range(3):
        for position, key in enumerate(keys):
            add(user, key, f'q{position+1}-ac', 'AC', correct_code(by_key, key, user))

    # Five students get five questions right at once and fail three before correcting them.
    for offset, user in enumerate(range(3, 8)):
        failures = []
        for step in range(3):
            key = pool[(offset * 3 + step * 2) % len(pool)]
            if key not in failures:
                failures.append(key)
        for position, key in enumerate(keys):
            if key in failures:
                verdict, code = wrong_code(key)
                add(user, key, f'q{position+1}-wrong', verdict, code)
            add(user, key, f'q{position+1}-ac', 'AC', correct_code(by_key, key, (user + position) % 3))

    # Five students only finish part of the assignment and keep one open mistake.
    for offset, user in enumerate(range(8, 13)):
        passed_count = PARTIAL_PASSED[offset]
        wrong_count = 2 if passed_count <= 3 else 1
        candidates = []
        if offset in (2, 3):
            specials = [key for key in PARTIAL_ERRORS if key in keys]
            if specials:
                candidates.append(specials[(offset - 2) % len(specials)])
        candidates += [pool[(offset + step) % len(pool)] for step in range(len(pool))]
        failures = []
        for key in candidates:
            if len(failures) == wrong_count:
                break
            if key not in failures:
                failures.append(key)
        passed = [key for key in keys if key not in failures][:passed_count]
        for key in passed:
            add(user, key, 'partial-ac', 'AC', correct_code(by_key, key, (user + len(key)) % 3))
        for key in failures:
            special = PARTIAL_ERRORS.get(key)
            verdict, code = special if special else wrong_code(key)
            add(user, key, 'open-mistake', verdict, code)
    return tasks


def build_practice_tasks(bank, ids):
    """Extra practice for the three strongest students; these questions stay outside homework."""
    by_key = {p['key']: p for p in bank}
    tasks = []
    for user in range(3):
        for order, key in enumerate(PRACTICE_KEYS[:5 - user]):
            slot = f's{user+1:02}-practice-{order:02}'
            tasks.append({
                'slot': slot, 'user': user, 'key': key, 'problemId': ids[key],
                'assignmentId': None, 'expected': 'AC',
                'code': f'# {MARK}:{slot}\n' + by_key[key]['reference'],
            })
    return tasks


def publish_showcases(students, teacher, tasks, selections):
    for assignment_id, chosen in selections:
        for user, key in chosen:
            task = next(t for t in tasks if t['user'] == user and t['key'] == key
                        and t['assignmentId'] == assignment_id and t['expected'] == 'AC')
            problem = BY_KEY[key]
            explanation = (problem.approach + ' 实现时先明确状态或循环不变量，再处理边界输入。时间复杂度 '
                           + problem.time_complexity + '，空间复杂度 ' + problem.space_complexity + '。')
            students[user][0].call(f'/assignments/{assignment_id}/showcase/{task["id"]}', 'POST', {
                'explanation': explanation,
            })
            teacher.call(f'/assignments/{assignment_id}/showcase/{task["id"]}?approve=true', 'PUT')


def plan_timestamps(plans, assignments, tasks):
    """Give every submission a timestamp; wrong answers always come before their correction."""
    now = datetime.now(timezone.utc).replace(microsecond=0, minute=0, second=0)
    plan_by_id = {assignment['id']: plan for plan, assignment in zip(plans, assignments)}
    grouped = {}
    for task in tasks:
        if task['assignmentId'] is None:
            continue
        grouped.setdefault((task['assignmentId'], task['user']), []).append(task)
    for group in grouped.values():
        group.sort(key=lambda item: int(item['slot'].split('-')[2]))

    def day_for(group, index, window, user):
        if user < 3:
            return window[-2 + index % 2]
        return window[min(len(window) - 1, index * (len(window) - 1) // max(len(group) - 1, 1))]

    practice = Counter()
    stamps = {}
    for task in tasks:
        if task['assignmentId'] is None:
            stamps[task['slot']] = now - timedelta(minutes=45 + practice[task['user']] * 6)
            practice[task['user']] += 1
            continue
        group = grouped[(task['assignmentId'], task['user'])]
        index = group.index(task)
        window = plan_by_id[task['assignmentId']]['window']
        day = day_for(group, index, window, task['user'])
        used = sum(1 for position in range(index + 1)
                   if day_for(group, position, window, task['user']) == day)
        stamps[task['slot']] = ((now + timedelta(days=day)).replace(hour=9, minute=0)
                                + timedelta(minutes=35 * (used - 1)))
    return stamps


def backfill_times(args, plans, assignments, tasks, stamps):
    now = datetime.now(timezone.utc).replace(microsecond=0, minute=0, second=0)
    statements = []
    for task in tasks:
        stamp = stamps[task['slot']].strftime('%Y-%m-%d %H:%M:%S')
        statements.append(
            f"UPDATE submission SET created_at='{stamp}',started_at='{stamp}',"
            f"finished_at=TIMESTAMPADD(MICROSECOND,80000,'{stamp}'),updated_at=finished_at "
            f"WHERE id={int(task['id'])} AND code LIKE '# {MARK}:%';"
        )
    for plan, assignment in zip(plans, assignments):
        created = (now + timedelta(days=plan['created'])).replace(hour=8, minute=0)
        deadline = (now + timedelta(days=plan['deadline'])).replace(hour=20, minute=0)
        statements.append(
            f"UPDATE assignment SET created_at='{created.strftime('%Y-%m-%d %H:%M:%S')}',"
            f"updated_at='{created.strftime('%Y-%m-%d %H:%M:%S')}',"
            f"deadline='{deadline.strftime('%Y-%m-%d %H:%M:%S')}' WHERE id={int(assignment['id'])};"
        )
    mysql(args.mysql_container, args.db_name, args.db_user, args.db_password,
          'SET time_zone="+00:00";\n' + '\n'.join(statements))


def verify(teacher, students, course, group, plans, assignments, stamps, tasks):
    overview = teacher.call('/teaching/overview')
    rows = {row['assignmentId']: row for row in overview if row['assignmentId']}
    assert len(rows) == len(assignments), rows
    distribution = {}
    for plan, assignment in zip(plans, assignments):
        row = rows[assignment['id']]
        assert (row['students'], row['total'], row['attempted'], row['completed']) == (25, 8, 13, 8), row
        progress = teacher.call(f'/assignments/{assignment["id"]}/students')
        counts = Counter('full' if item['acceptedProblems'] == 8 else
                         'partial' if item['acceptedProblems'] else 'none' for item in progress)
        assert counts == {'full': 8, 'partial': 5, 'none': 12}, (assignment['title'], counts)
        distribution[assignment['title']] = dict(counts)
        analytics = teacher.call('/teaching/analytics?classId=' + str(group['id'])
                                 + '&task=' + urllib.parse.quote(assignment['title']))
        assert len(analytics['questions']) == 8, assignment['title']
        assert len(analytics['trend']) == 5, (assignment['title'], analytics['trend'])
        assert analytics['samples'], assignment['title']
    # Every student except the three strongest spreads the assignment over at least four days.
    for assignment in assignments:
        for user in range(3, 13):
            days = {stamps[task['slot']].date() for task in tasks
                    if task['assignmentId'] == assignment['id'] and task['user'] == user}
            assert len(days) >= 4, (assignment['title'], user, sorted(days))
    insights = {assignment['id']: teacher.call(f'/assignments/{assignment["id"]}/insights')
                for assignment in assignments}
    for assignment in assignments:
        for user in range(3, 8):
            rows = [row for row in insights[assignment['id']]
                    if row['studentId'] == students[user][1]['id']]
            assert sum(row['firstPass'] for row in rows) == 5, (assignment['title'], user)
            assert sum(row['wa'] + row['tle'] + row['mle'] + row['reCount'] + row['ce'] for row in rows) == 3, \
                (assignment['title'], user)
    board = teacher.call('/leaderboard?classId=' + str(group['id']) + '&period=all')
    homework = {key for plan in plans for key in plan['keys']}
    expected_solved = [len(homework) + len(PRACTICE_KEYS[:5 - user]) for user in range(3)]
    assert [row['nickname'] for row in board[:3]] == STUDENT_NAMES[:3], board[:3]
    assert [row['solved'] for row in board[:3]] == expected_solved, (board[:3], expected_solved)
    assert all(row['contributions'] == 4 for row in board[:3]), board[:3]
    corrected = {}
    for user in range(3, 8):
        stats = students[user][0].call('/me/mistakes/stats?days=30')
        assert stats['totals']['corrected'] == 9, stats
        corrected[students[user][1]['displayName']] = stats['totals']['corrected']
    open_mistakes = {}
    for user in range(8, 13):
        stats = students[user][0].call('/me/mistakes/stats?days=30')
        assert stats['totals']['open'] > 0, stats
        open_mistakes[students[user][1]['displayName']] = stats['totals']['open']
    return {'assignments': {assignment['title']: rows[assignment['id']] for assignment in assignments},
            'rosterDistribution': distribution, 'leaderboardTop3': board[:3],
            'correctedMistakes': corrected, 'openMistakes': open_mistakes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:8080')
    parser.add_argument('--reset', action='store_true', help='required: delete existing teaching records and student accounts')
    parser.add_argument('--mysql-container', default='workspace-mysql-1')
    parser.add_argument('--db-name', default=os.environ.get('OJ_DB_NAME', 'oj'))
    parser.add_argument('--db-user', default=os.environ.get('OJ_DB_USER', 'oj'))
    parser.add_argument('--db-password', default=os.environ.get('OJ_DB_PASSWORD', 'ojpass'))
    parser.add_argument('--evidence', type=Path, default=HERE / 'generated' / 'teaching-sample.json')
    args = parser.parse_args()
    if not args.reset:
        parser.error('This is a destructive sample rebuild; pass --reset explicitly.')
    teacher_password = os.environ.get('OJ_TEACHER_PASSWORD')
    admin_password = os.environ.get('OJ_ADMIN_PASSWORD')
    student_password = os.environ.get('OJ_STUDENT_PASSWORD')
    if not teacher_password or not admin_password or not student_password or len(student_password) < 6:
        parser.error('Set OJ_TEACHER_PASSWORD, OJ_ADMIN_PASSWORD and OJ_STUDENT_PASSWORD (at least 6 characters).')

    reset_database(args)
    teacher, teacher_user = login(args.base, 'teacher1', teacher_password)
    admin, admin_user = login(args.base, 'admin', admin_password)
    assert teacher_user['role'] == 'TEACHER' and admin_user['role'] == 'ADMIN'
    bank = build()
    for problem in bank:
        problem['timeLimitMs'] = min(problem['timeLimitMs'], 10000)
    ids = import_bank(teacher, admin, teacher_user['id'], bank)
    students = [bootstrap.ensure_user(admin, args.base, f'student{i}', STUDENT_NAMES[i-1], student_password)
                for i in range(1, 26)]
    course, chapters = create_syllabus(teacher, admin, teacher_user, bank, ids)
    group = teacher.call('/classes', 'POST', {'courseId': course['id'], 'name': '计算机 1 班'})
    for _, user in students:
        teacher.call(f'/classes/{group["id"]}/students', 'POST', {'studentId': user['id']})

    descriptions = {
        '搜索与回溯': '覆盖连通块统计、网格搜索、迷宫路径与回溯计数。请先独立完成，再根据判题反馈订正。',
        '图论算法': '覆盖最短路、最小生成树、连通性判定与欧拉回路。请先独立完成，再根据判题反馈订正。',
        '动态规划': '覆盖线性动态规划、背包、网格与字符串 DP。请先独立完成，再根据判题反馈订正。',
    }
    assignments = []
    for plan in ASSIGNMENT_PLAN:
        deadline = (datetime.now(timezone.utc) + timedelta(days=2)).replace(microsecond=0, tzinfo=None).isoformat()
        assignment = teacher.call('/assignments', 'POST', {
            'classId': group['id'], 'chapterId': chapters[plan['chapter']]['id'], 'title': plan['title'],
            'description': descriptions[plan['chapter']],
            'problemIds': [ids[key] for key in plan['keys']], 'deadline': deadline,
        })
        assignments.append(teacher.call(f'/assignments/{assignment["id"]}/publish', 'POST'))
        print('sample: published ' + plan['title'] + ' with ' + str(len(plan['keys'])) + ' questions', flush=True)

    tasks = []
    for index, (plan, assignment) in enumerate(zip(ASSIGNMENT_PLAN, assignments)):
        tasks += build_assignment_tasks(plan, index, bank, ids, assignment['id'])
    practice = build_practice_tasks(bank, ids)

    bootstrap.MARK = MARK
    counts = Counter()
    for assignment in assignments:
        subset = [task for task in tasks if task['assignmentId'] == assignment['id']]
        counts.update(seed_submissions(students, subset))
    counts.update(seed_submissions(students, practice))

    showcase_plan = {
        '动态规划作业': [(0, 'max_subarray'), (0, 'lis'), (1, 'weighted_activity'),
                        (1, 'coin_change'), (2, 'knapsack'), (2, 'grid_paths')],
        '图论算法作业': [(0, 'bfs'), (1, 'dijkstra'), (2, 'mst')],
        '搜索与回溯作业': [(0, 'island_count'), (1, 'word_search'), (2, 'queens')],
    }
    publish_showcases(students, teacher, tasks,
                      [(assignment['id'], showcase_plan[assignment['title']]) for assignment in assignments])

    all_tasks = tasks + practice
    stamps = plan_timestamps(ASSIGNMENT_PLAN, assignments, all_tasks)
    backfill_times(args, ASSIGNMENT_PLAN, assignments, all_tasks, stamps)
    result = verify(teacher, students, course, group, ASSIGNMENT_PLAN, assignments, stamps, tasks)
    evidence = {
        'course': course, 'class': group,
        'assignments': [{'id': assignment['id'], 'title': assignment['title'],
                         'chapter': plan['chapter'], 'questions': plan['keys']}
                        for plan, assignment in zip(ASSIGNMENT_PLAN, assignments)],
        'students': [user['username'] for _, user in students], 'verdicts': dict(counts),
        'practiceProblems': PRACTICE_KEYS, 'verification': result,
        'submissions': [{key: value for key, value in task.items() if key != 'code'} for task in all_tasks],
    }
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('sample: three chapter assignments verified; every assignment is 12 none + 5 partial + 8 complete',
          flush=True)
    print('sample: top three solved 29 / 28 / 27; evidence=' + str(args.evidence), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, AssertionError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr, flush=True)
        raise SystemExit(1)
