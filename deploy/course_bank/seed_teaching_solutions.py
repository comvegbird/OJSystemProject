"""Create two published TEACHING_COMPARISON solutions for the demo course."""
import json
import os

import sys
sys.path.insert(0, '/home/hhl/oj-work/deploy/course_bank')
from demo_scale import Api, login, pages

BASE = 'http://127.0.0.1:28188'


def main():
    teacher, user = login(BASE, 'teacher1', os.environ['OJ_TEACHER_PASSWORD'])
    admin, _ = login(BASE, 'admin', os.environ['OJ_ADMIN_PASSWORD'])
    problems = {row['title']: row for row in pages(admin, '/problems')}
    targets = ['序列的数值跨度', '一组数的最大公约数']
    titles = list(problems)
    chosen = [t for t in targets if t in problems][:2]
    if len(chosen) < 2:
        chosen = titles[:2]
    for title in chosen:
        problem = problems[title]
        body = {
            'problemId': problem['id'],
            'kind': 'TEACHING_COMPARISON',
            'title': f'【演示】题解对照：{title}',
            'strategy': '演示用正确思路',
            'approach': '演示数据：展示正确做法与易错点。',
            'timeComplexity': 'O(n)',
            'spaceComplexity': 'O(1)',
            'language': 'python',
            'referenceCode': 'import sys\nprint(0)\n',
            'teacherComment': '演示数据。',
            'tags': ['演示'],
        }
        detail = teacher.call('/solutions', 'POST', body)
        solution_id = detail['solution']['id']
        revision = detail['revision']
        teacher.call(f'/solutions/{solution_id}/publish', 'POST', {'revision': revision})
        print('published solution', solution_id, 'for', title)


if __name__ == '__main__':
    main()

