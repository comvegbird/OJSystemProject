import json
import unittest
from pathlib import Path

import knowledge

ROOT = Path(__file__).resolve().parent
BANK = ROOT / 'generated' / 'bank.json'


class KnowledgeBankTest(unittest.TestCase):
    @unittest.skipUnless(BANK.exists(), 'bank.json 尚未生成')
    def test_every_problem_has_knowledge_points(self):
        bank = json.loads(BANK.read_text(encoding='utf-8'))
        names = {code: name for code, name, _ in knowledge.KNOWLEDGE_POINTS}
        for problem in bank:
            items = problem.get('knowledgePoints')
            self.assertTrue(items, problem['key'])
            self.assertLessEqual(len(items), 3, problem['key'])
            codes = [item['code'] for item in items]
            self.assertEqual(codes, list(knowledge.PROBLEM_KP[problem['key']]), problem['key'])
            for item in items:
                self.assertEqual(item['name'], names[item['code']])


if __name__ == '__main__':
    unittest.main()
