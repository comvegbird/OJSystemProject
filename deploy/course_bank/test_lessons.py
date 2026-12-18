"""Check the small-input teaching alternatives against independent oracles."""
import subprocess
import sys
import unittest

from cases import make_cases
from oracles import expected
from publish_lessons import SLOW


class TeachingCodeTest(unittest.TestCase):
    """校验题解教学替代解法在小规模用例上的输出正确性。"""

    def test_each_teaching_alternative_on_all_small_cases(self):
        """对每题所有非 large 用例执行替代解法，输出应与独立标准答案一致。"""
        checked = 0
        for key, (source, _, _, _) in SLOW.items():
            for category, input_data in make_cases(key):
                if category == 'large':
                    continue
                with self.subTest(problem=key, category=category, input=input_data):
                    result = subprocess.run([sys.executable, '-I', '-B', '-c', source],
                                            input=input_data, text=True, encoding='utf-8',
                                            capture_output=True, timeout=10, check=True)
                    self.assertEqual(result.stdout.strip(), expected(key, input_data))
                    checked += 1
        self.assertEqual(checked, 65)


if __name__ == '__main__':
    unittest.main()
