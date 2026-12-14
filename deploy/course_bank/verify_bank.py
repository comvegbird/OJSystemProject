"""Offline validation of the generated bank before importing it."""
import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CATEGORIES = ('sample', 'ordinary', 'boundary', 'special', 'large')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bank', type=Path, default=ROOT / 'generated' / 'bank.json')
    args = parser.parse_args()

    data = json.loads(args.bank.read_text(encoding='utf-8'))
    problems = {item['key']: item for item in data}
    errors = []
    seen_titles = set()

    if len(problems) != len(data):
        errors.append('题目 key 存在重复')
    if len(data) != 120:
        errors.append(f'题目数量应为 120，实际 {len(data)}')

    for key, item in problems.items():
        for field in ('title', 'statement', 'difficulty', 'tags', 'visibility',
                      'timeLimitMs', 'memoryLimitKb', 'reference', 'cases'):
            if field not in item:
                errors.append(f'{key} 缺少字段 {field}')
                continue
        if not item.get('statement', '').startswith(f'【算法课程题库 v1/{key}】'):
            errors.append(f'{key} 题面缺少标记')
        if item.get('visibility') != 'public':
            errors.append(f'{key} visibility 不是 public')
        if item.get('difficulty') not in (1, 2, 3, 4):
            errors.append(f'{key} 难度不合法')
        if item.get('title') in seen_titles:
            errors.append(f'标题重复：{item.get("title")}')
        seen_titles.add(item.get('title'))
        reference = ROOT / 'references' / (key + '.py')
        if not reference.exists():
            errors.append(f'{key} 缺少参考程序文件')
        cases = item.get('cases', [])
        expected = 12 if key == 'queens' else 15
        if len(cases) != expected:
            errors.append(f'{key} 用例数应为 {expected}，实际 {len(cases)}')
        kinds = Counter(case['category'] for case in cases)
        if key != 'queens' and dict(kinds) != {'sample': 3, 'ordinary': 4, 'boundary': 3,
                                               'special': 3, 'large': 2}:
            errors.append(f'{key} 用例分类分布不合法：{dict(kinds)}')
        for case in cases:
            if case['category'] not in CATEGORIES:
                errors.append(f'{key} 未知用例分类 {case["category"]}')
            if not case.get('input') or not case.get('output'):
                errors.append(f'{key} 存在空输入或空输出')

    total_cases = sum(len(item['cases']) for item in data)
    print(f'题目 {len(data)}，用例 {total_cases}，'
          f'分类 {len(set(item["tags"][0] for item in data))} 类')
    if errors:
        print(f'发现 {len(errors)} 个问题：')
        for error in errors[:50]:
            print(' -', error)
        raise SystemExit(1)
    print('离线校验通过')


if __name__ == '__main__':
    main()
