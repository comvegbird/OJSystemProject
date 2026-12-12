"""Publish teacher-owned teaching comparisons after verifying real AC submissions."""
import argparse
import json
import os
from pathlib import Path
import sys

from bootstrap import HERE, MARK, login, one_or_none, pages
from catalog import BY_KEY

SLOW = {
    'activity': ('''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
events = [(data[1+2*i], data[2+2*i]) for i in range(n)]
best = 0
for mask in range(1 << n):
    chosen = sorted(events[i] for i in range(n) if mask >> i & 1)
    if all(chosen[i][1] <= chosen[i+1][0] for i in range(len(chosen)-1)):
        best = max(best, len(chosen))
print(best)
''', '枚举全部活动子集，再检查是否存在重叠，适合理解约束和验证小输入。', 'O(2^n × n log n)', 'O(n)'),
    'inversions': ('''import sys
a = list(map(int, sys.stdin.buffer.read().split()))[1:]
answer = 0
for i in range(len(a)):
    for j in range(i+1, len(a)):
        answer += a[i] > a[j]
print(answer)
''', '直接枚举每个 i<j，判断两个值是否构成逆序。', 'O(n²)', 'O(n)'),
    'knapsack': ('''import sys
a = list(map(int, sys.stdin.buffer.read().split()))
n, capacity = a[:2]
items = [a[2+2*i:4+2*i] for i in range(n)]
best = 0
for mask in range(1 << n):
    weight = sum(items[i][0] for i in range(n) if mask >> i & 1)
    value = sum(items[i][1] for i in range(n) if mask >> i & 1)
    if weight <= capacity:
        best = max(best, value)
print(best)
''', '枚举每件物品选或不选，并检查容量，适合小输入。', 'O(n2^n)', 'O(n)'),
    'lis': ('''import sys
a = list(map(int, sys.stdin.buffer.read().split()))[1:]
dp = [1] * len(a)
for i in range(len(a)):
    for j in range(i):
        if a[j] < a[i]:
            dp[i] = max(dp[i], dp[j] + 1)
print(max(dp))
''', '令 dp[i] 表示以第 i 个数结尾的严格上升子序列最大长度，枚举前驱。', 'O(n²)', 'O(n)'),
    'max_subarray': ('''import sys
a = list(map(int, sys.stdin.buffer.read().split()))[1:]
best = a[0]
for left in range(len(a)):
    total = 0
    for right in range(left, len(a)):
        total += a[right]
        best = max(best, total)
print(best)
''', '枚举每个左端点，向右累加并更新最大值。', 'O(n²)', 'O(n)'),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:8080')
    parser.add_argument('--teacher', default='teacher1')
    parser.add_argument('--evidence', type=Path, default=HERE / 'generated' / 'demo-evidence.json')
    args = parser.parse_args()
    password = os.environ.get('OJ_TEACHER_PASSWORD')
    if not password:
        parser.error('Set OJ_TEACHER_PASSWORD')
    evidence = json.loads(args.evidence.read_text(encoding='utf-8'))
    if evidence['base'].rstrip('/') != args.base.rstrip('/'):
        raise RuntimeError('Evidence was generated against a different base URL')
    teacher, _ = login(args.base, args.teacher, password)
    checked = {}
    for slot in evidence['submissions']:
        if slot['slot'].startswith('correct-'):
            checked[slot['problemId']] = slot
    for key, (slow_code, slow_approach, slow_time, slow_space) in SLOW.items():
        problem_id = evidence['problems'][key]
        reference = (HERE / 'references' / (key + '.py')).read_text(encoding='utf-8')
        slot = checked[problem_id]
        submission = teacher.call(f'/submissions/{slot["id"]}')
        if submission['status'] != 'AC' or submission['problemId'] != problem_id or submission['code'] != f'# {MARK}:{slot["slot"]}\n' + reference:
            raise RuntimeError(f'No matching real AC submission for {key}')
        problem = BY_KEY[key]
        variants = [
            ('高效方法', problem.approach, problem.time_complexity, problem.space_complexity, reference,
             problem.mistakes + ' 本条是教师编写的教学比较，不使用学生提交作为发布来源。'),
            ('小规模枚举对照', slow_approach, slow_time, slow_space, slow_code,
             problem.mistakes + ' 该方法仅供小规模教学对照，大规模输入可能超时。'),
        ]
        for suffix, approach, time_cost, space_cost, code, comment in variants:
            title = f'【课程题库】{problem.title}：{suffix}'
            payload = {'problemId': problem_id, 'kind': 'TEACHING_COMPARISON', 'title': title,
                       'strategy': suffix, 'approach': approach, 'timeComplexity': time_cost,
                       'spaceComplexity': space_cost, 'language': 'python', 'referenceCode': code,
                       'teacherComment': comment, 'tags': list(problem.tags)}
            old = one_or_none([item for item in pages(teacher, f'/problems/{problem_id}/solutions/manage')
                               if item['title'] == title], 'teaching solution ' + title)
            if old is None:
                detail = teacher.call('/solutions', 'POST', payload)
            else:
                detail = teacher.call(f'/solutions/{old["id"]}/revisions')
                content = detail['content']
                if (any(content.get(k) != v for k, v in payload.items() if k not in ('problemId', 'tags'))
                        or set(content.get('tags', [])) != set(payload['tags'])):
                    raise RuntimeError(f'Teaching solution {title} changed; it was not overwritten')
            if detail['solution']['state'] != 'PUBLISHED':
                detail = teacher.call(f'/solutions/{detail["solution"]["id"]}/publish', 'POST', {'revision': detail['revision']})
            print(f'published teaching comparison {key}/{suffix} #{detail["solution"]["id"]}; real AC #{slot["id"]}', flush=True)


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, KeyError, ValueError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr, flush=True)
        raise SystemExit(1)
