"""Offline checks for the second class sample matrix and timestamp policy."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
import unittest

import rebuild_teaching_sample as sample
import seed_class2 as class2
from export_submission_ledger import sql_string


def fixture():
    keys = {key for plan in sample.ASSIGNMENT_PLAN for key in plan['keys']} | set(sample.PRACTICE_KEYS)
    bank = [{'key': key, 'reference': 'print(1)\n'} for key in sorted(keys)]
    return class2.attach_code(class2.build_task_plan(bank), bank)


class Class2SampleTest(unittest.TestCase):
    """校验二班教学样本矩阵、提交时间与 SQL 转义的离线测试。"""

    def test_matrix_is_repeatable_and_has_expected_totals(self):
        """任务计划应可重复生成，总数 297 且 AC/WA/TLE/RE 分布符合设计。"""
        first = fixture()
        second = fixture()
        self.assertEqual([task['slot'] for task in first], [task['slot'] for task in second])
        self.assertEqual(class2.summarize(first)['total'], 297)
        self.assertEqual(Counter(task['expected'] for task in first),
                         Counter(AC=237, WA=57, TLE=2, RE=1))
        class2.validate_plan(first)

    def test_student_totals_and_open_mistakes(self):
        """校验各学生任务量分布、开放错题数，以及无任务学生编号区间。"""
        tasks = fixture()
        totals = Counter(task['user'] for task in tasks)
        self.assertEqual([totals[user] for user in range(3)], [29, 28, 27])
        self.assertEqual([totals[user] for user in range(3, 6)], [33, 33, 33])
        open_mistakes = defaultdict(set)
        accepted = defaultdict(set)
        for task in tasks:
            if not task['assignmentIndex']:
                continue
            pair = (task['assignmentIndex'], task['key'])
            if task['expected'] == 'AC':
                accepted[task['user']].add(pair)
            else:
                open_mistakes[task['user']].add(pair)
        open_mistakes = {user: pairs - accepted[user] for user, pairs in open_mistakes.items()}
        self.assertEqual(sum(map(len, open_mistakes.values())), 33)
        self.assertTrue(all(not totals[user] for user in range(12, 25)))

    def test_assignment_progress_matches_comparison_design(self):
        """三次作业的完成/部分完成人数分布应与对比设计一致。"""
        tasks = fixture()
        expected = {1: (7, 5), 2: (6, 6), 3: (7, 5)}
        for assignment, distribution in expected.items():
            accepted = defaultdict(set)
            for task in tasks:
                if task['assignmentIndex'] == assignment and task['expected'] == 'AC':
                    accepted[task['user']].add(task['key'])
            full = sum(len(accepted[user]) == 8 for user in range(25))
            partial = sum(0 < len(accepted[user]) < 8 for user in range(25))
            self.assertEqual((full, partial), distribution)

    def test_submission_times_are_before_deadline_and_corrections_are_ordered(self):
        """提交时间应早于作业截止时间，且错误尝试应排在最终 AC 之前。"""
        tasks = fixture()
        assignments = [{'id': index, 'classId': 2} for index in range(1, 4)]
        stamps, deadlines = class2.plan_stamps(assignments, tasks, datetime(2026, 12, 16, tzinfo=timezone.utc))
        self.assertTrue(all(stamps[task['slot']] < deadlines[task['assignmentIndex']]
                            for task in tasks if task['assignmentIndex']))
        groups = defaultdict(list)
        for task in tasks:
            if task['assignmentIndex']:
                groups[(task['assignmentIndex'], task['user'], task['key'])].append(task)
        for group in groups.values():
            wrong = [stamps[task['slot']] for task in group if task['expected'] != 'AC']
            correct = [stamps[task['slot']] for task in group if task['expected'] == 'AC']
            if wrong and correct:
                self.assertLess(max(wrong), min(correct))

    def test_correction_failures_use_wa_variants(self):
        """27 条纠错失败记录均应使用 WA 变体代码。"""
        tasks = fixture()
        failures = [task for task in tasks if task['kind'] == 'wrong']
        self.assertEqual(len(failures), 27)
        self.assertTrue(all(task['expected'] == 'WA' for task in failures))
        self.assertTrue(all(task['code'].split('\n', 1)[1] == sample.wrong_code(task['key'])[1]
                            for task in failures))

    def test_sql_literals_are_quoted(self):
        """SQL 字符串字面量应正确加引号并转义单引号。"""
        self.assertEqual(sql_string("计算机 2 班"), "'计算机 2 班'")
        self.assertEqual(sql_string("a'b"), "'a''b'")


if __name__ == '__main__':
    unittest.main()
