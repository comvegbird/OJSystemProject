"""Focused safety checks for the import preflight."""
import contextlib
import io
import unittest

from bootstrap import import_bank
from catalog import BY_KEY


class FakeApi:
    def __init__(self, row, detail):
        self.row = row
        self.detail = detail
        self.calls = []

    def call(self, path, method='GET', body=None):
        self.calls.append((method, path))
        if path.startswith('/problems?'):
            return {'items': [self.row], 'total': 1}
        if path == '/problems/123':
            return self.detail
        raise AssertionError(f'Unexpected mutation or request: {method} {path}')


def exercise():
    p = BY_KEY['span']
    bank = [{'key': p.key, 'title': p.title, 'statement': p.marker + '\n' + p.statement,
             'difficulty': p.difficulty, 'tags': list(p.tags), 'visibility': 'public',
             'timeLimitMs': p.limit_ms, 'memoryLimitKb': 262144,
             'cases': [{'category': 'sample', 'input': '1\n7\n', 'output': '0'},
                       {'category': 'ordinary', 'input': '2\n1 5\n', 'output': '4'}]}]
    detail = {k: bank[0][k] for k in ('statement', 'difficulty', 'tags', 'visibility', 'timeLimitMs', 'memoryLimitKb')}
    detail.update(createdBy={'id': 9}, samples=[{'input': '1\n7\n', 'output': '0'}], hiddenTestCaseCount=1)
    return bank, detail


class ImportSafetyTest(unittest.TestCase):
    """题库导入预检安全性测试：确保冲突检测、复用与不覆盖已有题目。"""

    def test_private_title_collision_is_detected_before_any_write(self):
        """教师账号下存在同名隐藏题时应报标题冲突，且不执行任何写操作。"""
        bank, detail = exercise()
        detail['createdBy']['id'] = 999
        admin = FakeApi({'id': 123, 'title': bank[0]['title'], 'visibility': 'hidden'}, detail)
        teacher = FakeApi({}, {})
        with self.assertRaisesRegex(RuntimeError, 'Title collision'):
            import_bank(teacher, admin, 9, bank)
        self.assertEqual(teacher.calls, [])
        self.assertTrue(all(method == 'GET' for method, _ in admin.calls))

    def test_existing_unchanged_exercise_is_reused(self):
        """已存在且内容一致的题目应直接复用原 ID，不触发创建请求。"""
        bank, detail = exercise()
        admin = FakeApi({'id': 123, 'title': bank[0]['title']}, detail)
        teacher = FakeApi({}, {})
        with contextlib.redirect_stdout(io.StringIO()):
            result = import_bank(teacher, admin, 9, bank)
        self.assertEqual(result, {'span': 123})
        self.assertEqual(teacher.calls, [])

    def test_changed_existing_exercise_is_never_overwritten(self):
        """已存在但内容有差异的题目应拒绝导入，避免覆盖已有数据。"""
        bank, detail = exercise()
        detail['hiddenTestCaseCount'] = 0
        admin = FakeApi({'id': 123, 'title': bank[0]['title']}, detail)
        teacher = FakeApi({}, {})
        with self.assertRaisesRegex(RuntimeError, 'differs'):
            import_bank(teacher, admin, 9, bank)
        self.assertEqual(teacher.calls, [])


if __name__ == '__main__':
    unittest.main()
