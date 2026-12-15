"""Rebuild one realistic algorithms course, one 25-student class and judged submissions."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

import bootstrap
from bootstrap import Api, import_bank, login, seed_submissions
from catalog import BY_KEY
from generate import build
from knowledge import KNOWLEDGE_POINTS, PROBLEM_KP

HERE = Path(__file__).resolve().parent
MARK = 'OJ_TEACHING_SAMPLE_DP'
ASSIGNMENT_KEYS = [
    'max_subarray', 'weighted_activity', 'knapsack', 'lis',
    'coin_change', 'grid_paths', 'house_robber', 'edit_distance',
]
PRACTICE_KEYS = ['binary_search', 'activity', 'inversions', 'dijkstra', 'mst']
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
    if variant == 0:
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
    for _, title, group in KNOWLEDGE_POINTS:
        if group not in groups:
            groups.append(group)
    for order, title in enumerate(groups, 1):
        chapters[title] = teacher.call('/chapters', 'POST', {
            'courseId': course['id'], 'title': title, 'sortOrder': order,
        })
    for code, title, group in KNOWLEDGE_POINTS:
        points[code] = teacher.call('/knowledge-points', 'POST', {
            'chapterId': chapters[group]['id'], 'title': title,
            'description': title + '的核心概念、典型模型与解题方法。',
        })
    for problem in bank:
        teacher.call(f'/problems/{ids[problem["key"]]}/knowledge-points', 'PUT', {
            'knowledgePointIds': [points[code]['id'] for code in PROBLEM_KP[problem['key']]],
        })
    return course, chapters['动态规划']


def create_tasks(bank, ids, assignment_id):
    tasks = []
    by_key = {p['key']: p for p in bank}

    def add(user, key, kind, verdict, code, assignment=True):
        number = sum(1 for task in tasks if task['user'] == user)
        slot = f's{user+1:02}-{number:02}-{kind}'
        tasks.append({
            'slot': slot, 'user': user, 'key': key, 'problemId': ids[key],
            'assignmentId': assignment_id if assignment else None,
            'expected': verdict, 'code': f'# {MARK}:{slot}\n' + code,
        })

    for user in range(3):
        for index, key in enumerate(ASSIGNMENT_KEYS):
            add(user, key, f'q{index+1}-ac', 'AC', correct_code(by_key, key, user))
        for key in PRACTICE_KEYS[:5-user]:
            add(user, key, 'practice-ac', 'AC', by_key[key]['reference'], False)

    for offset, user in enumerate(range(3, 8)):
        wrong_indexes = {(offset * 2 + step) % 8 for step in (0, 1, 4)}
        for index, key in enumerate(ASSIGNMENT_KEYS):
            if index in wrong_indexes:
                verdict, code = WRONG[key]
                add(user, key, f'q{index+1}-wrong', verdict, code)
            add(user, key, f'q{index+1}-ac', 'AC', correct_code(by_key, key, (user + index) % 3))

    partial_error_keys = ['lis', 'edit_distance', 'max_subarray', 'grid_paths', 'knapsack']
    passed_counts = [5, 4, 3, 2, 5]
    for offset, user in enumerate(range(8, 13)):
        error_key = partial_error_keys[offset]
        available = [key for key in ASSIGNMENT_KEYS if key != error_key]
        passed = available[:passed_counts[offset]]
        for key in passed:
            add(user, key, 'partial-ac', 'AC', correct_code(by_key, key, (user + len(key)) % 3))
        verdict, code = PARTIAL_ERRORS.get(error_key, WRONG[error_key])
        add(user, error_key, 'open-mistake', verdict, code)
    return tasks


def publish_showcases(students, teacher, tasks, assignment_id):
    chosen = [(0, 'max_subarray'), (0, 'lis'), (1, 'weighted_activity'), (1, 'coin_change'),
              (2, 'knapsack'), (2, 'grid_paths')]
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


def backfill_times(args, tasks, assignment_id):
    now = datetime.now(timezone.utc).replace(microsecond=0)
    statements = []
    assignment_tasks = {}
    for task in tasks:
        if task['assignmentId'] is not None:
            assignment_tasks.setdefault(task['user'], []).append(task)
    for user_tasks in assignment_tasks.values():
        user_tasks.sort(key=lambda task: int(task['slot'].split('-')[1]))
    practice_sequences = Counter()
    for task in tasks:
        user = task['user']
        if task['assignmentId'] is None:
            created = now - timedelta(minutes=30 + practice_sequences[user] * 7)
            practice_sequences[user] += 1
        elif user < 3:
            sequence = assignment_tasks[user].index(task)
            created = (now - timedelta(days=1)).replace(hour=8 + sequence, minute=12)
        else:
            sequence = assignment_tasks[user].index(task)
            day = sequence * 5 // len(assignment_tasks[user])
            first = next(i for i in range(len(assignment_tasks[user]))
                         if i * 5 // len(assignment_tasks[user]) == day)
            position = sequence - first
            created = (now - timedelta(days=5-day)).replace(hour=9 + position * 4,
                                                           minute=10 + position * 5)
        stamp = created.strftime('%Y-%m-%d %H:%M:%S')
        statements.append(
            f"UPDATE submission SET created_at='{stamp}',started_at='{stamp}',"
            f"finished_at=TIMESTAMPADD(MICROSECOND,80000,'{stamp}'),updated_at=finished_at "
            f"WHERE id={int(task['id'])} AND code LIKE '# {MARK}:%';"
        )
    deadline = (now - timedelta(hours=6)).strftime('%Y-%m-%d %H:%M:%S')
    created = (now - timedelta(days=6)).strftime('%Y-%m-%d %H:%M:%S')
    statements.append(f"UPDATE assignment SET created_at='{created}',updated_at='{created}',deadline='{deadline}' "
                      f"WHERE id={int(assignment_id)};")
    mysql(args.mysql_container, args.db_name, args.db_user, args.db_password,
          'SET time_zone="+00:00";\n' + '\n'.join(statements))


def verify(teacher, students, course, group, assignment_id):
    overview = next(row for row in teacher.call('/teaching/overview') if row['assignmentId'] == assignment_id)
    assert (overview['students'], overview['total'], overview['attempted'], overview['completed']) == (25, 8, 13, 8), overview
    progress = teacher.call(f'/assignments/{assignment_id}/students')
    counts = Counter('full' if row['acceptedProblems'] == 8 else
                     'partial' if row['acceptedProblems'] else 'none' for row in progress)
    assert counts == {'full': 8, 'partial': 5, 'none': 12}, counts
    analytics = teacher.call('/teaching/analytics?classId=' + str(group['id'])
                             + '&task=%E5%8A%A8%E6%80%81%E8%A7%84%E5%88%92%E4%BD%9C%E4%B8%9A')
    assert len(analytics['questions']) == 8
    assert len(analytics['trend']) >= 4
    board = teacher.call('/leaderboard?classId=' + str(group['id']) + '&period=all')
    assert [row['solved'] for row in board[:3]] == [13, 12, 11], board[:3]
    assert [row['nickname'] for row in board[:3]] == STUDENT_NAMES[:3]
    assert all(row['contributions'] == 2 for row in board[:3])
    ranked = {row['nickname']: row for row in board}
    assert all(ranked[name]['solved'] == 8 and ranked[name]['firstPass'] == 5
               for name in STUDENT_NAMES[3:8]), board
    for student in students[3:8]:
        corrected = student[0].call('/me/mistakes/stats?days=30')
        assert corrected['totals']['corrected'] == 3, corrected
    corrected = students[3][0].call('/me/mistakes/stats?days=30')
    return {'overview': overview, 'rosterDistribution': dict(counts),
            'trendDays': len(analytics['trend']), 'leaderboardTop3': board[:3],
            'correctedMistakesForStudent4': corrected['totals']['corrected']}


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
    course, chapter = create_syllabus(teacher, admin, teacher_user, bank, ids)
    group = teacher.call('/classes', 'POST', {'courseId': course['id'], 'name': '计算机 1 班'})
    for _, user in students:
        teacher.call(f'/classes/{group["id"]}/students', 'POST', {'studentId': user['id']})
    deadline = (datetime.now(timezone.utc) + timedelta(days=2)).replace(microsecond=0, tzinfo=None).isoformat()
    assignment = teacher.call('/assignments', 'POST', {
        'classId': group['id'], 'chapterId': chapter['id'], 'title': '动态规划作业',
        'description': '覆盖线性动态规划、背包、网格与字符串 DP。请先独立完成，再根据判题反馈订正。',
        'problemIds': [ids[key] for key in ASSIGNMENT_KEYS], 'deadline': deadline,
    })
    assignment = teacher.call(f'/assignments/{assignment["id"]}/publish', 'POST')
    tasks = create_tasks(bank, ids, assignment['id'])
    bootstrap.MARK = MARK
    counts = seed_submissions(students, tasks)
    publish_showcases(students, teacher, tasks, assignment['id'])
    backfill_times(args, tasks, assignment['id'])
    result = verify(teacher, students, course, group, assignment['id'])
    evidence = {
        'course': course, 'class': group, 'assignmentId': assignment['id'],
        'students': [user['username'] for _, user in students], 'verdicts': counts,
        'assignmentProblems': ASSIGNMENT_KEYS, 'practiceProblems': PRACTICE_KEYS,
        'verification': result,
        'submissions': [{key: value for key, value in task.items() if key != 'code'} for task in tasks],
    }
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('sample: verified 25 students = 12 none + 5 partial + 8 complete', flush=True)
    print('sample: top three solved 13 / 12 / 11; evidence=' + str(args.evidence), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, AssertionError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr, flush=True)
        raise SystemExit(1)
