"""Import the course bank and create clearly marked demo data via existing APIs."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from catalog import BY_KEY
from generate import build

HERE = Path(__file__).resolve().parent
MARK = 'OJ_COURSE_DEMO_V1'
TERMINAL = {'AC', 'WA', 'TLE', 'MLE', 'RE', 'CE', 'SYSTEM_ERROR'}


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
            raise RuntimeError(f'{method} {path}: HTTP {exc.code}: {detail[:500]}') from exc
        if envelope.get('code') != 0:
            raise RuntimeError(f'{method} {path}: {envelope.get("message")}')
        return envelope.get('data')


def login(base, name, password):
    result = Api(base).call('/auth/login', 'POST', {'username': name, 'password': password})
    return Api(base, result['token']), result['user']


def pages(api, path, **query):
    page = 1
    while True:
        params = {'page': page, 'pageSize': 100, **query}
        result = api.call(path + '?' + urlencode(params))
        yield from result['items']
        if page * 100 >= result['total']:
            break
        page += 1


def one_or_none(rows, description):
    if len(rows) > 1:
        raise RuntimeError(f'Conflicting {description}: {len(rows)} matches; no overwrite was attempted')
    return rows[0] if rows else None


def import_bank(teacher, admin, teacher_id, bank):
    # A teacher cannot see another teacher's private problems. Check the full
    # catalog as an administrator before inserting anything.
    existing = list(pages(admin, '/problems'))
    indexed = {}
    for problem in bank:
        matches = [row for row in existing if row['title'].casefold() == problem['title'].casefold()]
        found = one_or_none(matches, 'problem title ' + problem['title'])
        if found:
            detail = admin.call('/problems/' + str(found['id']))
            if (detail['createdBy']['id'] != teacher_id
                    or not detail['statement'].startswith(BY_KEY[problem['key']].marker + '\n')):
                raise RuntimeError(f'Title collision for {problem["title"]!r}; existing problem was not modified')
            expected_samples = [(c['input'], c['output']) for c in problem['cases'] if c['category'] == 'sample']
            actual_samples = [(c['input'], c['output']) for c in detail['samples']]
            fields = ('statement', 'difficulty', 'tags', 'visibility', 'timeLimitMs', 'memoryLimitKb')
            if (any(detail.get(field) != problem[field] for field in fields) or actual_samples != expected_samples
                    or detail.get('hiddenTestCaseCount') != len(problem['cases']) - len(expected_samples)):
                raise RuntimeError(f'Existing course problem {problem["title"]!r} differs; it was not overwritten')
            indexed[problem['key']] = found['id']
    for problem in bank:
        if problem['key'] in indexed:
            print(f'bank: reuse {problem["key"]} #{indexed[problem["key"]]}', flush=True)
            continue
        body = {key: problem[key] for key in ('title', 'statement', 'difficulty', 'tags', 'visibility', 'timeLimitMs', 'memoryLimitKb')}
        body['samples'] = [{'input': c['input'], 'output': c['output'], 'explanation': '公开样例'} for c in problem['cases'] if c['category'] == 'sample']
        body['hiddenTestCases'] = [{'input': c['input'], 'output': c['output']} for c in problem['cases'] if c['category'] != 'sample']
        created = teacher.call('/problems', 'POST', body)
        indexed[problem['key']] = created['id']
        print(f'bank: created {problem["key"]} #{created["id"]}', flush=True)
    return indexed


def ensure_user(admin, base, name, display, password):
    matches = [u for u in pages(admin, '/admin/users', keyword=name) if u['username'] == name]
    found = one_or_none(matches, 'demo user ' + name)
    if found:
        if found['role'] != 'STUDENT' or found['displayName'] != display or found['status'] != 'ACTIVE':
            raise RuntimeError(f'User {name} is not the expected active demo student')
    else:
        found = admin.call('/admin/users', 'POST', {'username': name, 'displayName': display,
                                                    'password': password, 'role': 'STUDENT'})
    student, user = login(base, name, password)
    return student, user


def ensure_demo(admin, teacher, teacher_user, base, password, bank, ids):
    students = [ensure_user(admin, base, f'course_demo_s{i:02}', f'【演示】算法学生{i}', password)
                for i in range(1, 6)]
    course_code = 'DEMO-ALGO-BANK-V1'
    courses = teacher.call('/courses')
    course = one_or_none([c for c in courses if c['code'] == course_code], 'demo course')
    if course is None:
        course = admin.call('/admin/courses', 'POST', {'code': course_code, 'title': '【演示】算法设计与分析',
                         'description': '演示数据：由课程题库初始化脚本创建。', 'teacherId': teacher_user['id']})
    elif course['teacherId'] != teacher_user['id'] or course['title'] != '【演示】算法设计与分析':
        raise RuntimeError('Demo course code belongs to another course; no overwrite was attempted')
    chapters = teacher.call(f'/courses/{course["id"]}/chapters')
    chapter = one_or_none([c for c in chapters if c['title'] == '【演示】算法知识点'], 'demo chapter')
    if chapter is None:
        chapter = teacher.call('/chapters', 'POST', {'courseId': course['id'], 'title': '【演示】算法知识点', 'sortOrder': 1})
    points = teacher.call(f'/chapters/{chapter["id"]}/knowledge-points')
    point_ids = {}
    for tag in sorted({tag for problem in bank for tag in problem['tags']}):
        title = '【演示】' + tag
        point = one_or_none([p for p in points if p['title'] == title], 'demo knowledge point ' + title)
        if point is None:
            point = teacher.call('/knowledge-points', 'POST', {'chapterId': chapter['id'], 'title': title,
                                                              'description': '演示用算法知识点。'})
        point_ids[tag] = point['id']
    for problem in bank:
        path = f'/problems/{ids[problem["key"]]}/knowledge-points'
        current = teacher.call(path)
        if not current:
            teacher.call(path, 'PUT', {'knowledgePointIds': [point_ids[tag] for tag in problem['tags']]})
    existing_classes = teacher.call('/classes')
    assignments = teacher.call('/assignments')
    assignment_ids = []
    for index, member_indexes in enumerate(((0, 1, 2), (3, 4)), 1):
        name = f'【演示】算法班 {index}'
        group = one_or_none([c for c in existing_classes if c['courseId'] == course['id'] and c['name'] == name], 'demo class')
        if group is None:
            group = teacher.call('/classes', 'POST', {'courseId': course['id'], 'name': name})
        members = teacher.call(f'/classes/{group["id"]}/students')
        for i in member_indexes:
            if students[i][1]['id'] not in [member['id'] for member in members]:
                teacher.call(f'/classes/{group["id"]}/students', 'POST', {'studentId': students[i][1]['id']})
        title = f'【演示】课程题库练习 {index}'
        assignment = one_or_none([a for a in assignments if a['classId'] == group['id'] and a['title'] == title], 'demo assignment')
        if assignment is None:
            assignment = teacher.call('/assignments', 'POST', {'classId': group['id'], 'chapterId': chapter['id'],
                       'title': title, 'description': '演示数据：所有提交都由真实判题产生。',
                       'problemIds': [ids[p['key']] for p in bank]})
        else:
            detail = teacher.call(f'/assignments/{assignment["id"]}')
            if set(p['id'] for p in detail['problems']) != set(ids.values()):
                raise RuntimeError(f'{title} was changed; it was not overwritten')
        if assignment['status'] == 'DRAFT':
            assignment = teacher.call(f'/assignments/{assignment["id"]}/publish', 'POST')
        if assignment['status'] != 'PUBLISHED':
            raise RuntimeError(f'{title} is not published; it was not changed')
        assignment_ids.append(assignment['id'])
    print(f'demo: course #{course["id"]}, classes=2, students=5, assignments={assignment_ids}', flush=True)
    return students, assignment_ids


def tasks(bank, ids, assignment_ids):
    all_tasks = []
    def add(slot, index, problem_index, verdict, code):
        user_index = index % 5
        all_tasks.append({'slot': slot, 'user': user_index, 'problemId': ids[bank[problem_index]['key']],
                          'assignmentId': assignment_ids[0 if user_index < 3 else 1], 'expected': verdict,
                          'code': f'# {MARK}:{slot}\n' + code})
    for i in range(len(bank)):
        add(f'wrong-{i:02}', i, i, 'WA', 'print(-99999999)\n')
    for i in range(len(bank)):
        add(f'error-{i:02}', i, i, 'RE', 'raise RuntimeError("demo runtime failure")\n')
    for i, problem in enumerate(bank):
        add(f'correct-{i:02}', i, i, 'AC', problem['reference'])
    for i in range(36):
        user_index = i % 5
        # Move to a problem for which this student has no reference submission.
        problem_index = (i + 1) % len(bank)
        while problem_index % 5 == user_index:
            problem_index = (problem_index + 1) % len(bank)
        verdict = 'CE' if i < 4 else 'TLE' if i < 8 else 'WA'
        code = {'CE': 'if True print(1)\n', 'TLE': 'while True:\n    pass\n', 'WA': 'print(-99999999)\n'}[verdict]
        add(f'extra-{i:02}', i, problem_index, verdict, code)
    assert len(all_tasks) == 3 * len(bank) + 36
    return all_tasks


def seed_submissions(students, wanted):
    existing = {}
    for student, _ in students:
        for row in pages(student, '/me/submissions'):
            prefix = f'# {MARK}:'
            first = row['code'].split('\n', 1)[0]
            if first.startswith(prefix):
                slot = first[len(prefix):]
                if slot in existing:
                    raise RuntimeError(f'Duplicate demo submission marker {slot}')
                existing[slot] = row
    for i, task in enumerate(wanted, 1):
        student = students[task['user']][0]
        old = existing.get(task['slot'])
        if old:
            if old['problemId'] != task['problemId'] or old.get('assignmentId') != task['assignmentId'] or old['code'] != task['code']:
                raise RuntimeError(f'Demo submission marker collision: {task["slot"]}')
            task['id'] = old['id']
            continue
        payload = {key: task[key] for key in ('problemId', 'assignmentId', 'code')}
        payload['language'] = 'python'
        while True:
            try:
                created = student.call('/submissions', 'POST', payload)
                task['id'] = created['id']
                break
            except RuntimeError as exc:
                if 'HTTP 429:' not in str(exc):
                    raise
                print('demo: submission rate limit, waiting 5 seconds', flush=True)
                time.sleep(5)
        print(f'demo: queued {i}/{len(wanted)} {task["slot"]} #{task["id"]}', flush=True)
    deadline = time.monotonic() + 1800
    while True:
        pending = []
        failures = []
        counts = {}
        for task in wanted:
            row = students[task['user']][0].call(f'/submissions/{task["id"]}')
            task['status'] = row['status']
            counts[row['status']] = counts.get(row['status'], 0) + 1
            if row['status'] not in TERMINAL:
                pending.append(task['id'])
            elif row['status'] != task['expected']:
                failures.append((task['slot'], task['id'], task['expected'], row['status']))
        print(f'demo: verdicts {counts}', flush=True)
        if failures:
            raise RuntimeError(f'Real judge verdicts differ from expected: {failures}')
        if not pending:
            break
        if time.monotonic() > deadline:
            raise RuntimeError(f'Timed out waiting for real judge; pending IDs: {pending}')
        time.sleep(10)
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:8080')
    parser.add_argument('--teacher', default='teacher1')
    parser.add_argument('--admin', default='admin')
    parser.add_argument('--demo', action='store_true', help='also create marked demo users, classes and real submissions')
    parser.add_argument('--evidence', type=Path, default=HERE / 'generated' / 'demo-evidence.json')
    args = parser.parse_args()
    teacher_password = os.environ.get('OJ_TEACHER_PASSWORD')
    admin_password = os.environ.get('OJ_ADMIN_PASSWORD')
    demo_password = os.environ.get('OJ_DEMO_PASSWORD')
    if not teacher_password or not admin_password or args.demo and (not demo_password or len(demo_password) < 6):
        parser.error('Set OJ_TEACHER_PASSWORD and OJ_ADMIN_PASSWORD; --demo also requires OJ_DEMO_PASSWORD (at least 6 characters).')
    bank = build()
    teacher, teacher_user = login(args.base, args.teacher, teacher_password)
    if teacher_user['role'] != 'TEACHER':
        raise RuntimeError('The bank owner must be a teacher account')
    admin, admin_user = login(args.base, args.admin, admin_password)
    if admin_user['role'] != 'ADMIN':
        raise RuntimeError('Full-catalog collision checks require an admin account')
    ids = import_bank(teacher, admin, teacher_user['id'], bank)
    if args.demo:
        students, assignment_ids = ensure_demo(admin, teacher, teacher_user, args.base, demo_password, bank, ids)
        wanted = tasks(bank, ids, assignment_ids)
        counts = seed_submissions(students, wanted)
        evidence = {'base': args.base, 'problems': ids, 'assignments': assignment_ids,
                    'students': [u['username'] for _, u in students], 'counts': counts,
                    'submissions': [{k: v for k, v in t.items() if k != 'code'} for t in wanted]}
        args.evidence.parent.mkdir(parents=True, exist_ok=True)
        args.evidence.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'demo: all real verdicts verified; evidence={args.evidence}', flush=True)


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, AssertionError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr, flush=True)
        raise SystemExit(1)

