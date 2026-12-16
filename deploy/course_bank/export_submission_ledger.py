"""Export one class's teaching-sample submission ledger as Markdown."""
import argparse
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rebuild_teaching_sample as sample  # noqa: E402
from catalog import BY_KEY  # noqa: E402

HERE = Path(__file__).resolve().parent
REFERENCES = HERE / 'references'
TITLE_TO_KEY = {problem.title: key for key, problem in BY_KEY.items()}
DEFAULT_OUT = HERE.parent.parent / 'docs' / 'W2' / 'teaching-sample-submissions.md'

CHAPTER_BY_ASSIGNMENT = {plan['title']: plan['chapter'] for plan in sample.ASSIGNMENT_PLAN}
ASSIGNMENT_ORDER = [plan['title'] for plan in sample.ASSIGNMENT_PLAN]
DEFECTS = {
    'max_subarray': '最大和初始化为 0，全负数序列会得到错误答案',
    'weighted_activity': '用“最早结束活动”的贪心代替带权区间 DP，忽略收益权重',
    'knapsack': '容量正序更新，把 0/1 背包写成完全背包，同一件物品被重复选取',
    'lis': '用 bisect_right 替换 bisect_left，把严格递增当成非递减',
    'coin_change': '总是取最大面额，贪心在某些面额组合下不是最优解',
    'grid_paths': '忽略障碍格并且错误初始化首行，路径数被高估',
    'house_robber': '只比较奇数位之和与偶数位之和，忽略了跨位置的选择',
    'edit_distance': '只比较对齐位置与长度差，遗漏插入、删除造成的错位',
    'bfs': '用 DFS 的路径长度当作最少边数，结果偏大',
    'dijkstra': '用 BFS 的最少边数当作最短费用，忽略边权',
    'mst': '直接取权值最小的 n-1 条边，不检查是否连通',
    'island_count': '只按横向连续段统计连通块，一个跨行的岛屿被算成多个',
    'maze_reachable': '把墙当成可走格，绕过了障碍限制',
    'word_search': '只在行内从左到右查找，漏掉竖直和斜向出现的单词',
}


def unescape(value):
    return value.replace('\\0', '\0').replace('\\t', '\t').replace('\\n', '\n').replace('\\\\', '\\')


def query(sql):
    command = ['docker', 'exec', '-i', 'workspace-mysql-1', 'mysql', '--protocol=tcp', '-h', '127.0.0.1',
               '-uoj', '-pojpass', 'oj', '--default-character-set=utf8mb4', '-N', '-B', '-e', sql]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-800:])
    return [line.split('\t') for line in result.stdout.rstrip('\n').split('\n') if line]


def variant_of(code, key):
    body = code.split('\n', 1)[1] if '\n' in code else code
    reference = (REFERENCES / (key + '.py')).read_text(encoding='utf-8')
    if body.strip() == reference.strip():
        return '参考解'
    alternatives = sample.ALTERNATIVES.get(key, [])
    for index, alternative in enumerate(alternatives, 1):
        if body.strip() == alternative.strip():
            return '备选解 %d' % index
    return '其它写法'


def sql_string(value):
    return "'" + value.replace('\\', '\\\\').replace("'", "''") + "'"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--class-name', default='计算机 1 班')
    parser.add_argument('--marker', default='OJ_TEACHING_SAMPLE_DP')
    parser.add_argument('--output', type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    students = sorted(query(
        "SELECT u.id,u.username,u.display_name FROM app_user u JOIN class_student cs ON cs.student_id=u.id "
        "JOIN class_group g ON g.id=cs.class_id WHERE u.role='STUDENT' AND g.name="
        + sql_string(args.class_name) + " ORDER BY u.username"),
        key=lambda row: int(row[1].replace('student', '')))
    assignments = query("SELECT id,title FROM assignment ORDER BY created_at")
    assignment_title = {row[0]: row[1] for row in assignments}
    rows = query("""
        SELECT s.id,u.username,u.display_name,s.assignment_id,p.title,s.status,
               IFNULL(s.time_used_ms,''),IFNULL(s.memory_kb,''),s.created_at,s.code,s.user_id,s.problem_id
        FROM submission s JOIN app_user u ON u.id=s.user_id JOIN problem p ON p.id=s.problem_id
        JOIN class_student cs ON cs.student_id=s.user_id JOIN class_group g ON g.id=cs.class_id
        WHERE g.name=""" + sql_string(args.class_name) + """ AND s.code LIKE """
        + sql_string('# ' + args.marker + ':%') + """
        ORDER BY u.username,s.created_at,s.id""")

    records = []
    for row in rows:
        (submission_id, username, display_name, assignment_id, problem_title, status, time_ms, memory_kb,
         created_at, code, user_id, problem_id) = row
        code = unescape(code)
        key = TITLE_TO_KEY.get(problem_title)
        marker = code.split('\n', 1)[0].split(':', 1)[1] if '\n' in code else ''
        records.append({
            'id': submission_id, 'username': username, 'displayName': display_name,
            'assignment': assignment_title.get(assignment_id, '课后练习'), 'problem': problem_title,
            'status': status, 'ms': time_ms, 'kb': memory_kb, 'createdAt': created_at,
            'code': code, 'marker': marker, 'userId': user_id, 'problemId': problem_id, 'key': key,
        })

    # First submission per student and problem decides 一次通过 / 订正 / 错误.
    first_seen = {}
    for record in records:
        pair = (record['userId'], record['assignment'], record['problemId'])
        if pair not in first_seen:
            first_seen[pair] = record
    for record in records:
        first = first_seen[(record['userId'], record['assignment'], record['problemId'])]
        if record['status'] == 'AC':
            record['kind'] = '一次通过' if first['id'] == record['id'] else '订正通过'
        else:
            record['kind'] = '错误提交'
        record['variant'] = variant_of(record['code'], record['key']) if record['status'] == 'AC' else '错误解法'

    by_student = defaultdict(list)
    for record in records:
        by_student[record['username']].append(record)

    verdicts = Counter(record['status'] for record in records)
    lines = []
    lines.append('# %s提交记录（%d 名学生 / %d 次提交）' % (args.class_name, len(students), len(records)))
    lines.append('')
    lines.append('本文件由 `deploy/course_bank/export_submission_ledger.py` 按班级和提交标记直接导出，'
                 '每条记录都对应数据库中的一次真实判题提交。')
    lines.append('')
    lines.append('- 课程：算法设计与分析（ALGO-2026），10 个章节，120 道课程题。')
    lines.append('- 班级：%s，%d 名学生。' % (args.class_name, len(students)))
    lines.append('- 作业：' + '、'.join(ASSIGNMENT_ORDER) + '，每份 8 题，题目取自对应章节。')
    lines.append('- 提交总数：%d，判定分布：AC %d、WA %d、TLE %d、RE %d。' % (
        len(records), verdicts.get('AC', 0), verdicts.get('WA', 0), verdicts.get('TLE', 0), verdicts.get('RE', 0)))
    lines.append('- 提交标记：首行 `# %s:<编号>`。' % args.marker)
    lines.append('- 「二分图判定」同时出现在图论算法作业和搜索与回溯作业中，因此按“作业 + 题目”统计一次通过与订正；'
                 '排行榜的解出题数按题目去重计算。')
    lines.append('- 「待订正错题」只统计提交过且仍未通过的题；从未尝试过的题目不计入错题本，'
                 '但同样会让该生在这份作业里落入“部分完成”状态。')
    lines.append('- 时间均为服务器 UTC 时间；「类型」列中「一次通过」表示该题第一次提交即 AC，'
                 '「订正通过」表示先有错误提交再 AC，「错误提交」表示该题当前仍未通过。')
    lines.append('')
    lines.append('## 一、作业与题目')
    lines.append('')
    lines.append('| 作业 | 章节 | 题目 | 提交数 | AC | 错误 |')
    lines.append('| --- | --- | --- | ---: | ---: | ---: |')
    for plan in sample.ASSIGNMENT_PLAN:
        subset = [r for r in records if r['assignment'] == plan['title']]
        lines.append('| %s | %s | %s | %d | %d | %d |' % (
            plan['title'], plan['chapter'], '、'.join(BY_KEY[key].title for key in plan['keys']),
            len(subset), sum(1 for r in subset if r['status'] == 'AC'),
            sum(1 for r in subset if r['status'] != 'AC')))
    practice = [r for r in records if r['assignment'] == '课后练习']
    lines.append('| 课后练习 | — | %s | %d | %d | %d |' % (
        '、'.join(BY_KEY[key].title for key in sample.PRACTICE_KEYS),
        len(practice), sum(1 for r in practice if r['status'] == 'AC'),
        sum(1 for r in practice if r['status'] != 'AC')))
    lines.append('')
    lines.append('## 二、学生汇总')
    lines.append('')
    lines.append('| 学生 | 姓名 | 提交 | AC | 错误 | 一次通过题 | 订正题 | 待订正题 | 活跃天数 | 作业覆盖 |')
    lines.append('| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |')
    for user_id, username, display_name in students:
        subset = by_student.get(username, [])
        # Two assignments may share a question, so group by assignment and question together.
        problems = defaultdict(list)
        for record in subset:
            problems[(record['assignment'], record['problemId'])].append(record)
        first_pass = sum(1 for items in problems.values() if items[0]['status'] == 'AC')
        corrected = sum(1 for items in problems.values()
                        if items[0]['status'] != 'AC' and items[-1]['status'] == 'AC')
        open_items = sum(1 for items in problems.values() if items[-1]['status'] != 'AC')
        days = len({record['createdAt'][:10] for record in subset})
        covered = len({record['assignment'] for record in subset if record['assignment'] != '课后练习'})
        lines.append('| %s | %s | %d | %d | %d | %d | %d | %d | %d | %d |' % (
            username, display_name, len(subset), sum(1 for r in subset if r['status'] == 'AC'),
            sum(1 for r in subset if r['status'] != 'AC'), first_pass, corrected, open_items, days, covered))
    lines.append('')
    lines.append('## 三、班级状态对照')
    lines.append('')
    lines.append('按作业统计每名学生的班级状态：未交＝没有任何正式提交，部分完成＝有提交但未全部通过，'
                 '全部完成＝该作业 8 道题全部通过。')
    lines.append('')
    header = '| 学生 | 姓名 | ' + ' | '.join(ASSIGNMENT_ORDER) + ' |'
    lines.append(header)
    lines.append('| --- | --- | ' + ' | '.join('---' for _ in ASSIGNMENT_ORDER) + ' |')
    for user_id, username, display_name in students:
        cells = []
        for title in ASSIGNMENT_ORDER:
            subset = [r for r in by_student.get(username, []) if r['assignment'] == title]
            if not subset:
                cells.append('未交')
            else:
                solved = {(r['assignment'], r['problemId']) for r in subset if r['status'] == 'AC'}
                cells.append('全部完成' if len(solved) == 8 else '部分完成（%d/8）' % len(solved))
        lines.append('| %s | %s | %s |' % (username, display_name, ' | '.join(cells)))
    lines.append('')
    lines.append('## 四、逐条提交记录')
    lines.append('')
    for user_id, username, display_name in students:
        subset = by_student.get(username, [])
        lines.append('### %s（%s）' % (username, display_name))
        lines.append('')
        if not subset:
            lines.append('该生三份作业均未提交，班级状态为「未提交」。')
            lines.append('')
            continue
        lines.append('| # | 提交 ID | 作业 | 题目 | 判定 | 类型 | 解法 | 用时 | 内存 | 提交时间(UTC) |')
        lines.append('| ---: | ---: | --- | --- | --- | --- | --- | ---: | ---: | --- |')
        for index, record in enumerate(subset, 1):
            lines.append('| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
                index, record['id'], record['assignment'], record['problem'], record['status'],
                record['kind'], record['variant'],
                (record['ms'] + ' ms') if record['ms'] else '—',
                (record['kb'] + ' KB') if record['kb'] else '—', record['createdAt']))
        lines.append('')

    lines.append('## 五、错误提交原代码')
    lines.append('')
    lines.append('下列是样本中所有未通过的提交。同一份错误解法被多名学生重复使用时只贴一次代码，'
                 '逐条出现位置见第四节与下表。')
    lines.append('')
    lines.append('| 错误解法 | 题目 | 判定 | 次数 | 使用者 |')
    lines.append('| --- | --- | --- | ---: | --- |')
    grouped_wrong = defaultdict(list)
    for record in records:
        if record['status'] != 'AC':
            body = record['code'].split('\n', 1)[1] if '\n' in record['code'] else record['code']
            grouped_wrong[(record['key'], body)].append(record)
    for (key, body), items in sorted(grouped_wrong.items(), key=lambda entry: (entry[0][0], len(entry[1]))):
        users = '、'.join(sorted({'%s@%s' % (item['username'], item['assignment']) for item in items}))
        lines.append('| %s | %s | %s | %d | %s |' % (
            key, items[0]['problem'], items[0]['status'], len(items), users))
    lines.append('')
    for (key, body), items in sorted(grouped_wrong.items(), key=lambda entry: (entry[0][0], len(entry[1]))):
        first = items[0]
        lines.append('### %s · %s · %s（%d 次）' % (first['problem'], key, first['status'], len(items)))
        lines.append('')
        lines.append('- 缺陷：%s' % DEFECTS.get(key, '见判题结果'))
        lines.append('- 提交记录：%s' % '、'.join(
            '%s %s %s' % (item['id'], item['username'], item['createdAt']) for item in items))
        lines.append('')
        lines.append('```python')
        lines.append(body.rstrip())
        lines.append('```')
        lines.append('')

    lines.append('## 六、正确解法变体')
    lines.append('')
    lines.append('| 题目 | 变体 | 使用人数 | 说明 |')
    lines.append('| --- | --- | ---: | --- |')
    variants = defaultdict(lambda: defaultdict(list))
    for record in records:
        if record['status'] == 'AC' and record['assignment'] != '课后练习':
            variants[record['problem']][record['variant']].append(record['username'])
    for problem in sorted(variants, key=lambda name: list(variants).index(name)):
        for variant, users in sorted(variants[problem].items()):
            key = TITLE_TO_KEY[problem]
            note = ('题库参考实现 `deploy/course_bank/references/%s.py`' % key) if variant == '参考解' \
                else ('同题的另一种正确写法，用于对比讲解' if variant.startswith('备选解') else '本样本中的另一种正确写法')
            lines.append('| %s | %s | %d | %s |' % (problem, variant, len(set(users)), note))
    lines.append('')

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text('\n'.join(lines).rstrip('\n') + '\n', encoding='utf-8')
    print('wrote', args.output, len(lines), 'lines,', len(records), 'records')


if __name__ == '__main__':
    main()
