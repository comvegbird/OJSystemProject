"""Import the formal knowledge points and link them to the course-bank problems.

Dry-run by default; pass --apply to write. Idempotent: existing points are reused
and only missing links are written.
"""
import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent


class Api:
    def __init__(self, base, token=None):
        self.base = base.rstrip('/') + '/api'
        self.token = token

    def call(self, path, method='GET', body=None):
        data = json.dumps(body).encode() if body is not None else None
        request = Request(self.base + path, data=data, method=method)
        request.add_header('Content-Type', 'application/json')
        if self.token:
            request.add_header('Authorization', 'Bearer ' + self.token)
        with urlopen(request, timeout=30) as response:
            envelope = json.loads(response.read().decode())
        if envelope.get('code') != 0:
            raise RuntimeError(f'{method} {path}: {envelope.get("message")}')
        return envelope.get('data')


def login(base, name, password):
    result = Api(base).call('/auth/login', 'POST', {'username': name, 'password': password})
    return Api(base, result['token'])


def pages(api, path, **query):
    page = 1
    while True:
        params = {'page': page, 'pageSize': 100, **query}
        result = api.call(path + '?' + urlencode(params))
        yield from result['items']
        if page * 100 >= result['total']:
            break
        page += 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:8080')
    parser.add_argument('--course', required=True, help='课程 ID 或课程标题')
    parser.add_argument('--chapter', default='算法知识点')
    parser.add_argument('--teacher', default=os.environ.get('OJ_TEACHER_USERNAME', 'teacher'))
    parser.add_argument('--bank', type=Path, default=ROOT / 'generated' / 'bank.json')
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()

    password = os.environ.get('OJ_TEACHER_PASSWORD')
    if not password:
        raise SystemExit('需要环境变量 OJ_TEACHER_PASSWORD')

    bank = json.loads(args.bank.read_text(encoding='utf-8'))
    teacher = login(args.base, args.teacher, password)

    courses = teacher.call('/courses')
    if isinstance(courses, dict):
        courses = courses['items']
    if args.course.isdigit():
        course = next((c for c in courses if str(c['id']) == args.course), None)
    else:
        course = next((c for c in courses if c['title'] == args.course), None)
    if course is None:
        raise SystemExit(f'找不到课程 {args.course}')

    chapters = teacher.call(f'/courses/{course["id"]}/chapters')
    chapter = next((c for c in chapters if c['title'] == args.chapter), None)
    if chapter is None:
        if not args.apply:
            print(f'[dry-run] 将创建章节 {args.chapter}')
        else:
            chapter = teacher.call('/chapters', 'POST',
                                   {'courseId': course['id'], 'title': args.chapter, 'sortOrder': 1})
            print(f'创建章节 #{chapter["id"]} {args.chapter}')

    existing = teacher.call(f'/chapters/{chapter["id"]}/knowledge-points') if chapter else []
    by_title = {point['title']: point for point in existing}

    wanted = {}
    for problem in bank:
        for item in problem.get('knowledgePoints', []):
            wanted[item['code']] = item

    point_ids = {}
    created = 0
    for code, item in sorted(wanted.items()):
        point = by_title.get(item['name'])
        if point is None:
            if not args.apply:
                print(f'[dry-run] 将创建知识点 {item["name"]}（{item["group"]}）')
                continue
            point = teacher.call('/knowledge-points', 'POST',
                                 {'chapterId': chapter['id'], 'title': item['name'],
                                  'description': item['group']})
            created += 1
            print(f'创建知识点 #{point["id"]} {item["name"]}')
        point_ids[code] = point['id']

    problems = {row['title']: row for row in pages(teacher, '/problems')}
    linked = 0
    missing = []
    for problem in bank:
        row = problems.get(problem['title'])
        if row is None:
            missing.append(problem['key'])
            continue
        ids = sorted(point_ids[item['code']] for item in problem.get('knowledgePoints', [])
                     if item['code'] in point_ids)
        if not ids:
            continue
        current = teacher.call(f'/problems/{row["id"]}/knowledge-points')
        if sorted(current) == ids:
            continue
        if not args.apply:
            print(f'[dry-run] 将关联 {problem["key"]} -> {ids}')
            continue
        teacher.call(f'/problems/{row["id"]}/knowledge-points', 'PUT', {'knowledgePointIds': ids})
        linked += 1

    print(f'课程 {course["id"]}，知识点 {len(wanted)}，新建 {created}，'
          f'题目关联更新 {linked}，未找到题目 {len(missing)}')
    if missing:
        print('未找到：' + ', '.join(missing[:10]))
    if not args.apply:
        print('这是 dry-run；确认后加 --apply 执行。')


if __name__ == '__main__':
    main()


