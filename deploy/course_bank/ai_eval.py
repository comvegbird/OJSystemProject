"""Build and score the AI mistake-analysis evaluation set (P1).

`samples`  pulls deduplicated non-AC demo submissions and writes 100 blank
annotation records. `score` reads the annotated file and writes the metric report.
"""
import argparse
import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path

CONTAINER = 'ojcoursebank-mysql-1'
MARKER = "# OJ_COURSE_DEMO_V1:p1-%"
ROOT_CAUSES = ['边界条件', '初始化', '索引越界', '类型与精度', '复杂度',
               '输入解析', '逻辑错误', '输出格式', '其他']


def sql(query):
    result = subprocess.run(
        ['docker', 'exec', CONTAINER, 'mysql', '-uroot', '-prootpass', '--default-character-set=utf8mb4', '-N', '-B', '-e', query],
        capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr[-500:])
    return [line.split('\t') for line in result.stdout.splitlines() if line]


def split_for(key):
    digest = hashlib.sha256(key.encode('utf-8')).hexdigest()
    return 'dev' if int(digest[:8], 16) % 2 == 0 else 'holdout'


def build_samples(output, limit):
    rows = sql(
        "SELECT s.id, s.user_id, s.problem_id, s.status, s.code, p.title "
        "FROM oj.submission s JOIN oj.problem p ON p.id = s.problem_id "
        f"WHERE s.code LIKE '{MARKER}' AND s.status IN ('WA','TLE','RE','CE','MLE') "
        "ORDER BY s.id")
    latest = {}
    for rid, user, problem, status, code, title in rows:
        latest[(user, problem)] = (int(rid), user, problem, status, code, title)
    chosen = list(latest.values())
    chosen.sort(key=lambda item: item[0])
    chosen = chosen[-limit:]
    samples = []
    for index, (rid, user, problem, status, code, title) in enumerate(chosen, 1):
        key = f'p{problem}'
        samples.append({
            'id': f'ai-{index:03}',
            'problemKey': key,
            'problemTitle': title,
            'verdict': status,
            'code': code,
            'submissionId': rid,
            'split': split_for(key),
            'gold': {'rootCause': '', 'location': '', 'knowledgePoints': [],
                     'fixIdea': '', 'correctedCode': '', 'acceptableRecommendations': []},
            'model': {'rootCause': '', 'knowledgePoints': [], 'suggestion': '',
                      'recommendations': []},
            'review': {'suggestionValid': None, 'recommendationRelevant': None},
        })
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(samples, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'wrote {len(samples)} samples to {output}')


def score(samples_path, output):
    samples = json.loads(Path(samples_path).read_text(encoding='utf-8'))
    total = len(samples)
    annotated_root = [s for s in samples if s['gold']['rootCause']]
    annotated_kp = [s for s in samples if s['gold']['knowledgePoints']]
    reviewed = [s for s in samples if s['review']['suggestionValid'] is not None]
    model_ran = [s for s in samples if s['model']['rootCause'] or s['model']['recommendations']
                 or s['model']['suggestion']]
    root_ok = sum(1 for s in annotated_root if s['model']['rootCause'] == s['gold']['rootCause'])
    kp_ok = sum(1 for s in annotated_kp
                if set(s['model']['knowledgePoints']) == set(s['gold']['knowledgePoints']))
    valid = sum(1 for s in reviewed if s['review']['suggestionValid'] is True)
    with_rec = [s for s in samples if s['model']['recommendations']]
    reviewed_rec = [s for s in with_rec if s['review']['recommendationRelevant'] is not None]
    relevant = sum(1 for s in reviewed_rec if s['review']['recommendationRelevant'] is True)
    present = sum(1 for s in model_ran if s['model']['recommendations'])
    rows = [
        ('根因识别准确率', root_ok, len(annotated_root), 0.85),
        ('知识点识别准确率', kp_ok, len(annotated_kp), 0.90),
        ('修改建议有效率', valid, len(reviewed), 0.85),
        ('推荐题相关率', relevant, len(reviewed_rec), 0.85),
        ('推荐题存在率', present, len(model_ran), 1.00),
    ]
    lines = ['# AI 错题分析评测结果', '', f"生成日期：{datetime.now().strftime('%Y-%m-%d')}", '',
             '| 指标 | 实测 | 分母 | 目标 | 结论 |', '|---|---:|---:|---:|---|']
    for name, hit, denom, target in rows:
        rate = hit / denom if denom else 0
        status = '未测' if denom == 0 else ('达标' if rate >= target else '未达标')
        shown = '未测' if denom == 0 else f'{rate * 100:.1f}%'
        lines.append(f'| {name} | {shown} | {denom} | {target * 100:.0f}% | {status} |')
    leaked = sum(1 for s in samples if any(marker in json.dumps(s['model'], ensure_ascii=False)
                                           for marker in ('输入：', '输出：')))
    lines += ['', f'隐藏用例泄露检查：{leaked} 处', '',
              '说明：gold 与 review 需人工填写，模型输出需真实运行后写入；未填写的指标按未测处理。']
    Path(output).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'wrote {output}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sample_parser = sub.add_parser('samples')
    sample_parser.add_argument('--output', type=Path,
                               default=Path('generated/ai-samples.json'))
    sample_parser.add_argument('--limit', type=int, default=100)
    score_parser = sub.add_parser('score')
    score_parser.add_argument('--samples', type=Path, default=Path('generated/ai-samples.json'))
    score_parser.add_argument('--output', type=Path, default=Path('generated/ai-eval-report.md'))
    args = parser.parse_args()
    if args.command == 'samples':
        build_samples(args.output, args.limit)
    else:
        score(args.samples, args.output)


if __name__ == '__main__':
    main()

