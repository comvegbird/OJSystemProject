"""Create a scaled demo cohort with real judged submissions (P1).

Creates 50 students across 4 courses, 6 classes and 20 assignments, then submits
reference and intentionally broken programs until the target count is reached.
Every verdict comes from the real judge worker; timestamps are backdated afterwards.
"""
import argparse
import json
import os
import random
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
MARK = 'OJ_COURSE_DEMO_V1'
TERMINAL = {'AC', 'WA', 'TLE', 'MLE', 'RE', 'CE', 'SYSTEM_ERROR'}
RATIO = [('WA', 55), ('RE', 15), ('TLE', 15), ('CE', 12), ('MLE', 3)]
AC_SHARE = 55


class Api:
    def __init__(self, base, token=None):
        self.base = base.rstrip('/') + '/api'
        self.token = token

    def call(self, path, method='GET', body=None):
        headers = {'Accept': 'application/json'}
        if self.token:
            headers['Authorization'] = 'Bearer ' + self.token
        data = None
        if body is not None:
            headers['Content-Type'] = 'application/json; charset=utf-8'
            data = json.dumps(body, ensure_ascii=False).encode('utf-8')
        req = Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with urlopen(req, timeout=60) as response:
                envelope = json.load(response)
        except HTTPError as exc:
            detail = exc.read().decode('utf-8', 'replace')
            raise RuntimeError(f'{method} {path}: HTTP {exc.code}: {detail[:300]}') from exc
        if envelope.get('code') != 0:
            raise RuntimeError(f'{method} {path}: {envelope.get("message")}')
        return envelope.get('data')


def login(base, name, password):
    result = Api(base).call('/auth/login', 'POST', {'username': name, 'password': password})
    return Api(base, result['token']), result['user']


def pages(api, path, **query):
    page = 1
    while True:
        result = api.call(path + '?' + urlencode({'page': page, 'pageSize': 100, **query}))
        yield from result['items']
        if page * 100 >= result['total']:
            break
        page += 1


def pick_code(verdict, reference, rng):
    if verdict == 'AC':
        return reference
    if verdict == 'WA':
        return 'import sys\nsys.stdin.buffer.read()\nprint(-99999999)\n'
    if verdict == 'RE':
        return 'raise RuntimeError("demo runtime failure")\n'
    if verdict == 'CE':
        return 'if True print(1)\n'
    if verdict == 'TLE':
        return 'while True:\n    pass\n'
    return 'data = bytearray(600 * 1024 * 1024)\nprint(len(data))\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:28188')
    parser.add_argument('--teacher', default='teacher1')
    parser.add_argument('--admin', default='admin')
    parser.add_argument('--students', type=int, default=50)
    parser.add_argument('--submissions', type=int, default=3000)
    parser.add_argument('--seed', type=int, default=20261214)
    parser.add_argument('--output', type=Path, default=HERE / 'generated' / 'p1-demo-evidence.json')
    args = parser.parse_args()

    teacher_password = os.environ['OJ_TEACHER_PASSWORD']
    admin_password = os.environ['OJ_ADMIN_PASSWORD']
    demo_password = os.environ['OJ_DEMO_PASSWORD']

    bank = json.loads((HERE / 'generated' / 'bank.json').read_text(encoding='utf-8'))
    teacher, teacher_user = login(args.base, args.teacher, teacher_password)
    admin, _ = login(args.base, args.admin, admin_password)

    problems = {row['title']: row for row in pages(admin, '/problems')}
    bank_ids = {p['key']: problems[p['title']]['id'] for p in bank}
    print(f'problems {len(bank_ids)}', flush=True)

    courses = teacher.call('/courses')
    course_by_title = {c['title']: c for c in courses}
    course_titles = ['【演示】算法基础', '【演示】数据结构', '【演示】算法进阶', '【演示】综合训练']
    for number, title in enumerate(course_titles, 1):
        if title not in course_by_title:
            created = admin.call('/admin/courses', 'POST', {
                'code': f'P1-{number:02d}',
                'title': title,
                'description': '演示数据：由 P1 脚本创建。',
                'teacherId': teacher_user['id']})
            course_by_title[title] = created
    print('courses ready', flush=True)

    chapters = {}
    for title in course_titles:
        course = course_by_title[title]
        existing = teacher.call(f'/courses/{course["id"]}/chapters')
        if existing:
            chapters[title] = existing[0]
        else:
            chapters[title] = teacher.call('/chapters', 'POST', {
                'courseId': course['id'], 'title': '【演示】章节', 'sortOrder': 1})

    class_titles = ['【演示】P1 班 A', '【演示】P1 班 B', '【演示】P1 班 C',
                    '【演示】P1 班 D', '【演示】P1 班 E', '【演示】P1 班 F']
    classes = []
    for index, name in enumerate(class_titles):
        title = course_titles[index % len(course_titles)]
        existing = [c for c in teacher.call('/classes') if c['name'] == name]
        group = existing[0] if existing else teacher.call('/classes', 'POST', {
            'courseId': course_by_title[title]['id'], 'name': name})
        classes.append((group, title))
    print('classes ready', flush=True)

    tiers = [('high', 5), ('steady', 15), ('normal', 15), ('weak', 10), ('low', 5)]
    students = []
    index = 0
    for tier, count in tiers:
        for _ in range(count):
            index += 1
            name = f'p1_demo_s{index:02}'
            found = [u for u in pages(admin, '/admin/users', keyword=name) if u['username'] == name]
            if found:
                user_id = found[0]['id']
            else:
                created = admin.call('/admin/users', 'POST', {
                    'username': name, 'displayName': f'【演示】P1 学生{index:02}',
                    'password': demo_password, 'role': 'STUDENT'})
                user_id = created['id']
            student, _ = login(args.base, name, demo_password)
            group = classes[(index - 1) % len(classes)][0]
            members = teacher.call(f'/classes/{group["id"]}/students')
            if user_id not in [m['id'] for m in members]:
                teacher.call(f'/classes/{group["id"]}/students', 'POST', {'studentId': user_id})
            students.append({'tier': tier, 'student': student, 'classId': group['id']})
    print(f'students {len(students)}', flush=True)

    assignments = []
    existing_assignments = teacher.call('/assignments')
    for number in range(1, 21):
        group, course_title = classes[(number - 1) % len(classes)]
        title = f'【演示】P1 作业 {number:02}'
        found = [a for a in existing_assignments if a['classId'] == group['id'] and a['title'] == title]
        if found:
            assignment = found[0]
            if assignment['status'] == 'DRAFT':
                assignment = teacher.call(f'/assignments/{assignment["id"]}/publish', 'POST')
        else:
            chunk = [bank_ids[p['key']] for p in bank[(number - 1) * 6:number * 6]]
            if not chunk:
                chunk = [bank_ids[bank[(number - 1) % len(bank)]['key']]]
            assignment = teacher.call('/assignments', 'POST', {
                'classId': group['id'], 'chapterId': chapters[course_title]['id'],
                'title': title,
                'description': '演示数据：提交由真实判题产生。',
                'problemIds': chunk})
            assignment = teacher.call(f'/assignments/{assignment["id"]}/publish', 'POST')
        assignments.append(assignment)
    print(f'assignments {len(assignments)}', flush=True)

    rng = random.Random(args.seed)
    by_class = {}
    for assignment in assignments:
        by_class.setdefault(assignment['classId'], []).append(assignment)

    tasks = []
    slots = 0
    while slots < args.submissions:
        student = students[slots % len(students)]
        options = by_class.get(student['classId'], [])
        if not options:
            slots += 1
            continue
        assignment = options[rng.randrange(len(options))]
        detail = teacher.call(f'/assignments/{assignment["id"]}')
        problem_ids = [p['id'] for p in detail['problems']]
        if not problem_ids:
            slots += 1
            continue
        problem_id = rng.choice(problem_ids)
        key = next(k for k, v in bank_ids.items() if v == problem_id)
        reference = next(p['reference'] for p in bank if p['key'] == key)
        roll = rng.randrange(100)
        if roll < AC_SHARE:
            verdict = 'AC'
        else:
            roll = rng.randrange(100)
            verdict = 'WA'
            for label, weight in RATIO:
                if roll < weight:
                    verdict = label
                    break
                roll -= weight
        tasks.append({'student': student, 'assignmentId': assignment['id'], 'problemId': problem_id,
                      'key': key, 'expected': verdict, 'code': pick_code(verdict, reference, rng)})
        slots += 1
    print(f'tasks {len(tasks)}', flush=True)

    counts = {}
    created = 0
    for number, task in enumerate(tasks, 1):
        student = task['student']['student']
        payload = {'problemId': task['problemId'], 'assignmentId': task['assignmentId'],
                   'language': 'python', 'code': f'# {MARK}:p1-{number:05}\n' + task['code']}
        while True:
            try:
                result = student.call('/submissions', 'POST', payload)
                task['id'] = result['id']
                break
            except RuntimeError as exc:
                if 'HTTP 429' not in str(exc):
                    raise
                time.sleep(3)
        created += 1
        if created % 100 == 0:
            print(f'queued {created}/{len(tasks)}', flush=True)

    deadline = time.monotonic() + 7200
    while True:
        pending = 0
        failures = 0
        counts = {}
        for task in tasks:
            row = task['student']['student'].call(f'/submissions/{task["id"]}')
            counts[row['status']] = counts.get(row['status'], 0) + 1
            if row['status'] not in TERMINAL:
                pending += 1
            elif row['status'] != task['expected']:
                failures += 1
        print(f'verdicts {counts} pending {pending} mismatched {failures}', flush=True)
        if pending == 0:
            break
        if time.monotonic() > deadline:
            raise RuntimeError(f'Timed out with {pending} pending submissions')
        time.sleep(15)

    by_tier = {}
    for student in students:
        by_tier[student['tier']] = by_tier.get(student['tier'], 0) + 1
    evidence = {'base': args.base, 'seed': args.seed,
                'courses': course_titles, 'classes': class_titles,
                'students': len(students), 'tiers': by_tier,
                'assignments': len(assignments), 'submissions': len(tasks),
                'verdicts': counts}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'wrote {args.output}', flush=True)


if __name__ == '__main__':
    main()
