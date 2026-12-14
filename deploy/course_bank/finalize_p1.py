"""Wait for P1 demo submissions, backdate them deterministically, and report.

Runs on the VM host: it talks to MySQL through `docker exec` and writes a JSON
summary plus a Markdown report.
"""
import json
import random
import subprocess
import time
from datetime import datetime, timedelta
from pathlib import Path

CONTAINER = 'ojcoursebank-mysql-1'
MARKER = "# OJ_COURSE_DEMO_V1:p1-%"
DAYS = 140
SEED = 20261214
OUT_JSON = Path('/home/hhl/oj-work/deploy/course_bank/generated/p1-demo-stats.json')
OUT_MD = Path('/home/hhl/oj-work/docs/W2/p1-demo-report.md')


def sql(query):
    result = subprocess.run(
        ['docker', 'exec', CONTAINER, 'mysql', '-uroot', '-prootpass', '-N', '-B', '-e', query],
        capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr[-500:])
    return [line.split('\t') for line in result.stdout.splitlines() if line]


def pending_count():
    rows = sql("SELECT COUNT(*) FROM oj.submission WHERE "
               "(code LIKE '# OJ_COURSE_DEMO_V1:p1-%' OR code LIKE '# OJ_COURSE_DEMO_V1:topup-%') "
               "AND status IN ('PENDING','RUNNING')")
    return int(rows[0][0])


def wait_for_judge():
    while True:
        pending = pending_count()
        print(f'pending {pending}', flush=True)
        if pending == 0:
            return
        time.sleep(60)


def load_rows():
    rows = sql("SELECT id,user_id,problem_id,status,created_at FROM oj.submission "
               "WHERE (code LIKE '# OJ_COURSE_DEMO_V1:p1-%' OR code LIKE '# OJ_COURSE_DEMO_V1:topup-%') "
               "ORDER BY id")
    return [{'id': int(r[0]), 'user': int(r[1]), 'problem': int(r[2]), 'status': r[3]} for r in rows]


def build_times(rows):
    rng = random.Random(SEED)
    groups = {}
    for row in rows:
        groups.setdefault((row['user'], row['problem']), []).append(row)
    start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=DAYS - 1)
    active_days = sorted(rng.sample(range(DAYS), 126))
    times = {}
    for key, group in groups.items():
        group.sort(key=lambda item: item['id'])
        days = []
        for _ in group:
            if rng.random() < 0.3:
                days.append(rng.choice(active_days[-8:]))
            else:
                days.append(rng.choice(active_days))
        days.sort()
        for row, day in zip(group, days):
            hour = rng.randint(8, 23)
            minute = rng.randint(0, 59)
            times[row['id']] = start + timedelta(days=day, hours=hour, minutes=minute)
    return times


def backdate(rows, times):
    for index in range(0, len(rows), 300):
        chunk = rows[index:index + 300]
        cases = []
        for row in chunk:
            stamp = times[row['id']].strftime('%Y-%m-%d %H:%M:%S')
            cases.append(f"WHEN {row['id']} THEN '{stamp}'")
        ids = ','.join(str(row['id']) for row in chunk)
        query = (f"UPDATE oj.submission SET created_at = CASE id {' '.join(cases)} END, "
                 f"finished_at = CASE id {' '.join(cases)} END + INTERVAL 3 SECOND, "
                 f"started_at = CASE id {' '.join(cases)} END, "
                 f"updated_at = CASE id {' '.join(cases)} END + INTERVAL 3 SECOND "
                 f"WHERE id IN ({ids})")
        sql(query)
        print(f'backdated {index + len(chunk)}/{len(rows)}', flush=True)


def stats(rows, times):
    verdicts = {}
    for row in rows:
        verdicts[row['status']] = verdicts.get(row['status'], 0) + 1
    latest = {}
    for row in rows:
        key = (row['user'], row['problem'])
        if key not in latest or times[row['id']] > times[latest[key]['id']]:
            latest[key] = row
    mistakes = sum(1 for row in latest.values() if row['status'] != 'AC')
    day_counts = {}
    for row in rows:
        day = times[row['id']].strftime('%Y-%m-%d')
        day_counts[day] = day_counts.get(day, 0) + 1
    active_days = len(day_counts)
    zero_days = DAYS - active_days
    last30 = sorted(day_counts.items())[-30:]
    return {
        'submissions': len(rows),
        'students': len({row['user'] for row in rows}),
        'problems': len({row['problem'] for row in rows}),
        'verdicts': verdicts,
        'pairs': len(latest),
        'mistakes': mistakes,
        'days': DAYS,
        'activeDays': active_days,
        'zeroDays': zero_days,
        'last30': last30,
    }


def write_report(data):
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    verdicts = data['verdicts']
    total = data['submissions']
    lines = [
        '# P1 演示学习行为数据报告',
        '',
        f"生成日期：{datetime.now().strftime('%Y-%m-%d')}",
        '',
        '## 总量',
        '',
        '| 项 | 数值 |',
        '|---|---:|',
        f"| 提交 | {total} |",
        f"| 学生 | {data['students']} |",
        f"| 题目 | {data['problems']} |",
        f"| 学生×题目 | {data['pairs']} |",
        f"| 错题（去重后） | {data['mistakes']} |",
        f"| 覆盖天数 | {data['days']} |",
        f"| 有提交的天数 | {data['activeDays']} |",
        f"| 零提交天数 | {data['zeroDays']} |",
        '',
        '## 判题分布',
        '',
        '| 结论 | 数量 | 占比 |',
        '|---|---:|---:|',
    ]
    for name in ('AC', 'WA', 'TLE', 'RE', 'CE', 'MLE'):
        count = verdicts.get(name, 0)
        share = count / total * 100 if total else 0
        lines.append(f'| {name} | {count} | {share:.1f}% |')
    lines += ['', '## 最近 30 天', '', '| 日期 | 提交 |', '|---|---:|']
    for day, count in data['last30']:
        lines.append(f'| {day} | {count} |')
    lines += ['', '说明：时间为演示回填，脚本固定随机种子，仅修改带 p1- 标记的提交。']
    OUT_MD.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def main():
    wait_for_judge()
    rows = load_rows()
    times = build_times(rows)
    backdate(rows, times)
    data = stats(rows, times)
    write_report(data)
    print(json.dumps(data, ensure_ascii=False)[:500])


if __name__ == '__main__':
    main()
