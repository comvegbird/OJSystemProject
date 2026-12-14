"""Validate knowledge-point mapping and recommendation coverage for the course bank."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from catalog import PROBLEMS
from knowledge import (CORE_KP, DIFFICULTY, KEYS, KP_GROUP, KP_NAME,
                       KNOWLEDGE_POINTS, PROBLEM_KP, candidates)

ROOT = Path(__file__).resolve().parent
DOCS = ROOT.parent.parent / 'docs' / 'W2' / 'course-bank-knowledge-report.md'


def build():
    known = {code for code, _, _ in KNOWLEDGE_POINTS}
    problems = {p.key: p for p in PROBLEMS}
    errors = []
    if set(PROBLEM_KP) != set(KEYS):
        errors.append('每个题目必须且只能映射一次知识点')
    for key, items in PROBLEM_KP.items():
        if key not in problems:
            errors.append(f'未知题目 {key}')
        if not 1 <= len(items) <= 3:
            errors.append(f'{key} 的知识点数量应为 1~3，实际 {len(items)}')
        for code in items:
            if code not in known:
                errors.append(f'{key} 引用了未定义知识点 {code}')

    usage = Counter()
    for items in PROBLEM_KP.values():
        usage.update(items)

    rows = []
    for key in KEYS:
        problem = problems[key]
        pool = candidates(key)
        rows.append({
            'key': key,
            'title': problem.title,
            'difficulty': problem.difficulty,
            'knowledge_points': list(PROBLEM_KP[key]),
            'candidate_count': len(pool),
            'candidates': [item[0] for item in pool[:3]],
        })

    insufficient = [row for row in rows if row['candidate_count'] < 3]
    below_five = [row for row in rows if row['candidate_count'] < 5]
    core_gaps = [(code, usage[code]) for code in sorted(CORE_KP) if usage[code] < 5]

    return {
        'problems': len(KEYS),
        'knowledge_points': len(KNOWLEDGE_POINTS),
        'core_knowledge_points': len(CORE_KP),
        'with_three_candidates': len(rows) - len(insufficient),
        'with_five_candidates': len(rows) - len(below_five),
        'errors': errors,
        'rows': rows,
        'usage': dict(usage),
        'insufficient': [(row['key'], row['candidate_count']) for row in insufficient],
        'below_five': [(row['key'], row['candidate_count']) for row in below_five],
        'core_gaps': core_gaps,
    }


def render(report):
    lines = []
    lines.append('# 题库知识点与推荐覆盖报告')
    lines.append('')
    lines.append('自动生成，请勿手工编辑。重新生成：`python -X utf8 deploy/course_bank/recommend.py`')
    lines.append('')
    lines.append('## 总览')
    lines.append('')
    lines.append('| 项 | 数值 |')
    lines.append('|---|---:|')
    lines.append(f"| 题目数 | {report['problems']} |")
    lines.append(f"| 知识点数 | {report['knowledge_points']} |")
    lines.append(f"| 核心知识点数 | {report['core_knowledge_points']} |")
    lines.append(f"| 至少 3 个候选的题目 | {report['with_three_candidates']}/{report['problems']} |")
    lines.append(f"| 至少 5 个候选的题目 | {report['with_five_candidates']}/{report['problems']} |")
    lines.append('')

    lines.append('## 知识点分布')
    lines.append('')
    lines.append('| 知识点 | 分类 | 题数 | 核心 | 状态 |')
    lines.append('|---|---|---:|:--:|---|')
    for code, name, group in KNOWLEDGE_POINTS:
        count = report['usage'].get(code, 0)
        core = '是' if code in CORE_KP else ''
        state = ('达标' if count >= 5 else '不足') if code in CORE_KP else '选修'
        lines.append(f'| {name}（{code}） | {group} | {count} | {core} | {state} |')
    lines.append('')

    lines.append('## 推荐候选（前 3 个）')
    lines.append('')
    lines.append('| 题目 | 难度 | 知识点 | 候选数 | 示例候选 |')
    lines.append('|---|---:|---|---:|---|')
    for row in report['rows']:
        names = '、'.join(KP_NAME[code] for code in row['knowledge_points'])
        sample = '、'.join(row['candidates'][:3]) or '—'
        lines.append(f"| {row['title']}（{row['key']}） | {row['difficulty']} | {names} | {row['candidate_count']} | {sample} |")
    lines.append('')

    lines.append('## 不足清单')
    lines.append('')
    if report['errors']:
        lines.append('### 映射错误')
        lines.append('')
        for item in report['errors']:
            lines.append(f'- {item}')
        lines.append('')
    if report['insufficient']:
        lines.append('### 候选少于 3 个的题目')
        lines.append('')
        for key, count in report['insufficient']:
            lines.append(f'- `{key}`：{count} 个候选')
        lines.append('')
    else:
        lines.append('所有题目均至少有 3 个候选。')
        lines.append('')
    if report['below_five']:
        lines.append('### 候选少于 5 个的题目')
        lines.append('')
        for key, count in report['below_five']:
            lines.append(f'- `{key}`：{count} 个候选，原因是同知识点、难度差不超过一级的邻近题不足')
        lines.append('')
    if report['core_gaps']:
        lines.append('### 核心知识点不足 5 题')
        lines.append('')
        for code, count in report['core_gaps']:
            lines.append(f'- {KP_NAME[code]}（{code}）：{count} 题')
        lines.append('')
    else:
        lines.append('所有核心知识点均至少关联 5 道题。')
        lines.append('')

    lines.append('## 判定规则')
    lines.append('')
    lines.append('- 候选题：与当前题至少共享 1 个知识点，且难度差不超过 1 级，排除自身')
    lines.append('- 同一知识点下按共享知识点数量、难度差、题目标识排序')
    lines.append('- 实际推荐时每个学生每次最多返回 3 道')
    lines.append('')
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=DOCS)
    parser.add_argument('--json', type=Path, default=ROOT / 'generated' / 'knowledge-report.json')
    parser.add_argument('--check', action='store_true', help='存在错误或不足时以非零码退出')
    args = parser.parse_args()

    report = build()
    text = render(report)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(text, encoding='utf-8')
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    print(f"题目 {report['problems']}，知识点 {report['knowledge_points']}，"
          f"至少 3 候选 {report['with_three_candidates']}，至少 5 候选 {report['with_five_candidates']}")
    print(f'映射错误 {len(report["errors"])}，核心不足 {len(report["core_gaps"])}')
    print(f'报告：{args.output}')

    if args.check and (report['errors'] or report['insufficient'] or report['core_gaps']):
        raise SystemExit(1)


if __name__ == '__main__':
    main()

