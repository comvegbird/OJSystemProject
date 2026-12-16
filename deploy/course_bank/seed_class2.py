"""Append a second 25-student class without rebuilding the first class."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.parse

import bootstrap
from bootstrap import Api, import_bank, login, pages
import rebuild_teaching_sample as sample
from generate import build

HERE = Path(__file__).resolve().parent
MARK = 'OJ_TEACHING_CLASS2_DP'
COURSE_CODE = 'ALGO-2026'
CLASS_NAME = '计算机 2 班'
CLASS1_MARK = 'OJ_TEACHING_SAMPLE_DP'
STUDENT_NAMES = [
    '陆星辞', '徐念安', '姜予宁', '陈嘉树', '林知夏', '周景行', '沈清越', '何书瑶',
    '高亦辰', '罗雨薇', '梁子谦', '宋若溪', '唐明轩', '许安然', '韩泽宇', '曹静姝',
    '邓皓宇', '彭思彤', '蒋亦凡', '蔡梓涵', '潘奕鸣', '袁悦宁', '董启航', '方语桐',
    '谢云帆',
]
# Assignment indexes: search, graph, dynamic programming.
PARTIAL = [
    {'name': 'A', 'passed': [6, 6, 6], 'failures': [1, 1, 1]},
    {'name': 'B', 'passed': [8, 5, 5], 'failures': [0, 2, 2]},
    {'name': 'C', 'passed': [5, 5, 8], 'failures': [1, 2, 0]},
    {'name': 'D', 'passed': [4, 4, 4], 'failures': [2, 2, 2]},
    {'name': 'E', 'passed': [3, 3, 3], 'failures': [2, 2, 2]},
    {'name': 'F', 'passed': [2, 2, 2], 'failures': [3, 3, 3]},
]
FAILURE_POOLS = [
    ['maze_reachable', 'word_search', 'island_count'],
    ['dijkstra', 'mst', 'bfs'],
    ['knapsack', 'lis', 'edit_distance', 'coin_change', 'grid_paths', 'house_robber'],
]


def add(tasks, user, assignment, key, verdict, bank, kind, variant=0):
    by_key = {problem['key']: problem for problem in bank}
    tasks.append({
        'slot': f'c2-s{user + 26:02}-a{assignment}-{len(tasks):03}-{kind}',
        'user': user, 'assignmentIndex': assignment, 'key': key,
        'assignmentId': None, 'expected': verdict, 'code': None,
        'kind': kind, '_reference': correct_code(by_key, key, variant),
    })


def correct_code(by_key, key, variant):
    return sample.correct_code(by_key, key, variant)


def build_task_plan(bank):
    """Pure task matrix; IDs are attached only after assignments are created."""
    tasks = []
    for user in range(3):
        for assignment, plan in enumerate(sample.ASSIGNMENT_PLAN, 1):
            for position, key in enumerate(plan['keys']):
                add(tasks, user, assignment, key, 'AC', bank, 'ac', user)
    for offset, user in enumerate(range(3, 6)):
        for assignment, plan in enumerate(sample.ASSIGNMENT_PLAN, 1):
            pool = FAILURE_POOLS[assignment - 1]
            failures = [pool[(offset * 3 + step * 2) % len(pool)] for step in range(3)]
            for key in plan['keys']:
                if key in failures:
                    add(tasks, user, assignment, key, 'WA', bank, 'wrong')
                add(tasks, user, assignment, key, 'AC', bank, 'corrected', user)
    for offset, profile in enumerate(PARTIAL):
        user = 6 + offset
        for assignment, plan in enumerate(sample.ASSIGNMENT_PLAN, 1):
            count = profile['failures'][assignment - 1]
            pool = FAILURE_POOLS[assignment - 1]
            stride = 1 if offset == 5 else 2
            start = 0 if offset == 5 else offset
            failures = [pool[(start + step * stride) % len(pool)] for step in range(count)]
            remaining = profile['passed'][assignment - 1]
            for key in plan['keys']:
                if key not in failures and remaining > 0:
                    add(tasks, user, assignment, key, 'AC', bank, 'ac', user)
                    remaining -= 1
            for key in failures:
                verdict, code = sample.PARTIAL_ERRORS.get(key, sample.wrong_code(key))
                add(tasks, user, assignment, key, verdict, bank, 'open-mistake')
    # Two additional open mistakes reach 33 while keeping the submission total at 297.
    extra_mistakes = [(6, 3, 'edit_distance', 'WA'), (9, 3, 'grid_paths', 'WA')]
    for user, assignment, key, verdict in extra_mistakes:
        add(tasks, user, assignment, key, verdict, bank, 'extra-mistake')
    for user in range(3):
        for order, key in enumerate(sample.PRACTICE_KEYS[:5 - user]):
            add(tasks, user, 0, key, 'AC', bank, 'practice', user)
    return tasks


def attach_code(tasks, bank):
    for task in tasks:
        if task['expected'] == 'AC':
            code = task.pop('_reference')
        elif task['kind'] in ('extra-mistake', 'wrong'):
            code = sample.wrong_code(task['key'])[1]
        else:
            code = sample.PARTIAL_ERRORS.get(task['key'], sample.wrong_code(task['key']))[1]
        task['code'] = f'# {MARK}:{task["slot"]}\n' + code
    return tasks


def summarize(tasks):
    verdicts = Counter(task['expected'] for task in tasks)
    per_student = defaultdict(Counter)
    for task in tasks:
        per_student[task['user']][task['expected']] += 1
        per_student[task['user']]['total'] += 1
    return {'total': len(tasks), 'verdicts': dict(verdicts),
            'students': {str(user): dict(counts) for user, counts in sorted(per_student.items())}}


def validate_plan(tasks):
    assert summarize(tasks)['total'] == 297
    assert Counter(task['expected'] for task in tasks) == Counter(AC=237, WA=57, TLE=2, RE=1)
    assert len({task['slot'] for task in tasks}) == len(tasks)
    assert [sum(t['user'] == user for t in tasks) for user in range(3)] == [29, 28, 27]
    assert [sum(t['user'] == user for t in tasks) for user in range(3, 6)] == [33, 33, 33]
    for assignment in range(1, 4):
        subset = [task for task in tasks if task['assignmentIndex'] == assignment]
        accepted = defaultdict(set)
        attempted = set()
        for task in subset:
            attempted.add(task['user'])
            if task['expected'] == 'AC':
                accepted[task['user']].add(task['key'])
        full = sum(len(accepted[user]) == 8 for user in range(25))
        partial = sum(0 < len(accepted[user]) < 8 for user in range(25))
        assert len(attempted) == 12
        assert (full, partial) == ((7, 5) if assignment != 2 else (6, 6))


def resolve_course(teacher, teacher_user, bank):
    course = next((row for row in teacher.call('/courses') if row['code'] == COURSE_CODE), None)
    if not course or course['teacherId'] != teacher_user['id']:
        raise RuntimeError('ALGO-2026 must already belong to teacher1')
    chapters = teacher.call(f'/courses/{course["id"]}/chapters')
    by_title = {row['title']: row for row in chapters}
    problem_ids = {}
    titles = {problem['title']: problem['key'] for problem in bank}
    for plan in sample.ASSIGNMENT_PLAN:
        if plan['chapter'] not in by_title:
            raise RuntimeError('Missing chapter: ' + plan['chapter'])
    for chapter in by_title.values():
        visible = list(pages(teacher, f'/chapters/{chapter["id"]}/problems'))
        for row in visible:
            key = titles.get(row['title'])
            if key:
                problem_ids[key] = row['id']
    required = {key for plan in sample.ASSIGNMENT_PLAN for key in plan['keys']} | set(sample.PRACTICE_KEYS)
    missing = required - set(problem_ids)
    if missing:
        raise RuntimeError(f'Missing course problems: {sorted(missing)}')
    return course, by_title, problem_ids


def resolve_roster(admin, teacher, base, password, course):
    group = next((row for row in teacher.call('/classes')
                  if row['courseId'] == course['id'] and row['name'] == CLASS_NAME), None)
    if group is None:
        group = teacher.call('/classes', 'POST', {'courseId': course['id'], 'name': CLASS_NAME})
    students = [bootstrap.ensure_user(admin, base, f'student{i + 26}', STUDENT_NAMES[i], password)
                for i in range(25)]
    members = {row['id'] for row in teacher.call(f'/classes/{group["id"]}/students')}
    for _, user in students:
        if user['id'] not in members:
            teacher.call(f'/classes/{group["id"]}/students', 'POST', {'studentId': user['id']})
    actual = {row['id'] for row in teacher.call(f'/classes/{group["id"]}/students')}
    if actual != {user['id'] for _, user in students}:
        raise RuntimeError('Class 2 roster differs from the expected 25 students')
    return group, students


def resolve_assignments(teacher, group, chapters, problem_ids):
    existing = [row for row in teacher.call('/assignments') if row['classId'] == group['id']]
    assignments = []
    for plan in sample.ASSIGNMENT_PLAN:
        row = next((item for item in existing if item['title'] == plan['title']), None)
        if row is None:
            deadline = (datetime.now(timezone.utc) + timedelta(days=2)).replace(
                microsecond=0, tzinfo=None).isoformat()
            row = teacher.call('/assignments', 'POST', {
                'classId': group['id'], 'chapterId': chapters[plan['chapter']]['id'],
                'title': plan['title'], 'description': '计算机 2 班学情对比样本；所有提交由真实判题产生。',
                'problemIds': [problem_ids[key] for key in plan['keys']], 'deadline': deadline,
            })
        detail = teacher.call(f'/assignments/{row["id"]}')
        expected = {problem_ids[key] for key in plan['keys']}
        if {problem['id'] for problem in detail['problems']} != expected:
            raise RuntimeError('Existing assignment differs: ' + plan['title'])
        if detail['status'] == 'DRAFT':
            detail = teacher.call(f'/assignments/{row["id"]}/publish', 'POST')
        if detail['status'] != 'PUBLISHED':
            raise RuntimeError('Assignment is not published: ' + plan['title'])
        assignments.append(detail)
    return assignments


def plan_stamps(assignments, tasks, anchor=None):
    """Strong students start early; partial students bunch near the deadline."""
    now = anchor or datetime.now(timezone.utc).replace(microsecond=0, minute=0, second=0)
    deadlines = {}
    for index, (plan, assignment) in enumerate(zip(sample.ASSIGNMENT_PLAN, assignments), 1):
        created = (now + timedelta(days=plan['created'])).replace(hour=8)
        deadline = (now + timedelta(days=plan['deadline'])).replace(hour=20)
        deadlines[index] = deadline
    grouped = defaultdict(list)
    for task in tasks:
        if task['assignmentIndex']:
            grouped[(task['assignmentIndex'], task['user'])].append(task)
    stamps = {}
    for (assignment, user), group in grouped.items():
        group.sort(key=lambda task: task['slot'])
        deadline = deadlines[assignment]
        if user < 3:
            days = [4, 3] if assignment != 3 else [2, 1]
            for index, task in enumerate(group):
                stamps[task['slot']] = deadline - timedelta(days=days[index % 2], hours=11 - (index % 4))
        elif user < 6:
            for index, task in enumerate(group):
                stamps[task['slot']] = deadline - timedelta(days=3 - index // 4, hours=10 - (index % 4))
        else:
            for index, task in enumerate(group):
                stamps[task['slot']] = deadline - timedelta(hours=10 - index)
    for index, task in enumerate(task for task in tasks if not task['assignmentIndex']):
        stamps[task['slot']] = now - timedelta(minutes=45 + index * 6)
    return stamps, deadlines


def backfill(args, assignments, tasks, stamps, deadlines):
    statements = ['SET time_zone="+00:00";']
    for task in tasks:
        stamp = stamps[task['slot']].strftime('%Y-%m-%d %H:%M:%S')
        statements.append(
            f"UPDATE submission SET created_at='{stamp}',started_at='{stamp}',"
            f"finished_at=TIMESTAMPADD(MICROSECOND,80000,'{stamp}'),updated_at=finished_at "
            f"WHERE id={int(task['id'])} AND code LIKE '# {MARK}:%';")
    for index, (plan, assignment) in enumerate(zip(sample.ASSIGNMENT_PLAN, assignments), 1):
        created = (deadlines[index] - timedelta(days=5)).replace(hour=8)
        deadline = deadlines[index]
        stamp = deadline.strftime('%Y-%m-%d %H:%M:%S')
        statements.append(
            f"UPDATE assignment SET created_at='{created.strftime('%Y-%m-%d %H:%M:%S')}',"
            f"updated_at='{created.strftime('%Y-%m-%d %H:%M:%S')}',deadline='{stamp}' "
            f"WHERE id={int(assignment['id'])};")
    sample.mysql(args.mysql_container, args.db_name, args.db_user, args.db_password, '\n'.join(statements))


def class1_fingerprint(args):
    sql = ("SELECT id,user_id,assignment_id,problem_id,status,created_at FROM submission "
           f"WHERE code LIKE '# {CLASS1_MARK}:%' ORDER BY id")
    command = ['docker', 'exec', '-i', args.mysql_container, 'mysql', '--protocol=tcp', '-h', '127.0.0.1',
               '-u', args.db_user, '-p' + args.db_password, args.db_name, '-N', '-B', '-e', sql]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-800:])
    rows = [line for line in result.stdout.splitlines() if line]
    if len(rows) != 327:
        raise RuntimeError(f'Class 1 must contain 327 submissions before adding class 2; found {len(rows)}')
    return hashlib.sha256(result.stdout.encode()).hexdigest()


def verify(teacher, students, assignments, tasks):
    for index, assignment in enumerate(assignments, 1):
        progress = teacher.call(f'/assignments/{assignment["id"]}/students')
        counts = Counter('full' if row['acceptedProblems'] == 8 else
                         'partial' if row['acceptedProblems'] else 'none' for row in progress)
        assert counts == ({'full': 7, 'partial': 5, 'none': 13} if index != 2 else
                          {'full': 6, 'partial': 6, 'none': 13}), (assignment['title'], counts)
        analytics = teacher.call('/teaching/analytics?classId=' + str(assignment['classId'])
                                 + '&task=' + urllib.parse.quote(assignment['title']))
        assert len(analytics['questions']) == 8
        assert len(analytics['trend']) >= 2
    for user in range(6, 12):
        stats = students[user][0].call('/me/mistakes/stats?days=30')
        assert stats['totals']['open'] > 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:8080')
    parser.add_argument('--mysql-container', default='workspace-mysql-1')
    parser.add_argument('--db-name', default=os.environ.get('OJ_DB_NAME', 'oj'))
    parser.add_argument('--db-user', default=os.environ.get('OJ_DB_USER', 'oj'))
    parser.add_argument('--db-password', default=os.environ.get('OJ_DB_PASSWORD', 'ojpass'))
    parser.add_argument('--evidence', type=Path, default=HERE / 'generated' / 'teaching-sample-class2.json')
    parser.add_argument('--dry-run', action='store_true', help='validate the task matrix without writing data')
    args = parser.parse_args()
    bank = build()
    for problem in bank:
        problem['timeLimitMs'] = min(problem['timeLimitMs'], 10000)
    tasks = attach_code(build_task_plan(bank), bank)
    validate_plan(tasks)
    if args.dry_run:
        print(json.dumps(summarize(tasks), ensure_ascii=False, indent=2))
        return
    passwords = [os.environ.get(name) for name in
                 ('OJ_TEACHER_PASSWORD', 'OJ_ADMIN_PASSWORD', 'OJ_STUDENT_PASSWORD')]
    if not all(passwords) or len(passwords[2]) < 6:
        parser.error('Set OJ_TEACHER_PASSWORD, OJ_ADMIN_PASSWORD and OJ_STUDENT_PASSWORD (at least 6 characters).')
    before = class1_fingerprint(args)
    teacher, teacher_user = login(args.base, 'teacher1', passwords[0])
    admin, _ = login(args.base, 'admin', passwords[1])
    course, chapters, problem_ids = resolve_course(teacher, teacher_user, bank)
    import_bank(teacher, admin, teacher_user['id'], bank)
    group, students = resolve_roster(admin, teacher, args.base, passwords[2], course)
    assignments = resolve_assignments(teacher, group, chapters, problem_ids)
    for task in tasks:
        task['assignmentId'] = assignments[task['assignmentIndex'] - 1]['id'] if task['assignmentIndex'] else None
        task['problemId'] = problem_ids[task['key']]
    bootstrap.MARK = MARK
    counts = Counter()
    for index, assignment in enumerate(assignments, 1):
        subset = [task for task in tasks if task['assignmentIndex'] == index]
        counts.update(bootstrap.seed_submissions(students, subset))
    counts.update(bootstrap.seed_submissions(students, [task for task in tasks if not task['assignmentIndex']]))
    anchor = None
    if args.evidence.exists():
        anchor_value = json.loads(args.evidence.read_text(encoding='utf-8')).get('anchor')
        if anchor_value:
            anchor = datetime.fromisoformat(anchor_value)
    stamps, deadlines = plan_stamps(assignments, tasks, anchor)
    backfill(args, assignments, tasks, stamps, deadlines)
    verify(teacher, students, assignments, tasks)
    after = class1_fingerprint(args)
    assert before == after, 'Class 1 changed while adding class 2'
    evidence = {
        'course': course, 'class': group, 'marker': MARK,
        'assignments': [{'id': row['id'], 'title': plan['title'], 'chapter': plan['chapter'],
                         'questions': plan['keys']} for plan, row in zip(sample.ASSIGNMENT_PLAN, assignments)],
        'students': [user['username'] for _, user in students], 'verdicts': dict(counts),
        'class1Fingerprint': before, 'anchor': (anchor or datetime.now(timezone.utc)).isoformat(),
        'summary': summarize(tasks),
        'submissions': [{key: value for key, value in task.items() if key not in ('code', '_reference')}
                        for task in tasks],
    }
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('class2: verified 297 submissions; class 1 unchanged; evidence=' + str(args.evidence), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, AssertionError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr, flush=True)
        raise SystemExit(1)
