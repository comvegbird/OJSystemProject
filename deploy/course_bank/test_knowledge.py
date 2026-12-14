import unittest

import knowledge
from catalog import PROBLEMS

KP_CODES = [code for code, _, _ in knowledge.KNOWLEDGE_POINTS]


class KnowledgeTest(unittest.TestCase):
    def test_taxonomy_size(self):
        self.assertGreaterEqual(len(KP_CODES), 35)
        self.assertLessEqual(len(KP_CODES), 45)
        self.assertEqual(len(KP_CODES), len(set(KP_CODES)))

    def test_every_problem_mapped(self):
        self.assertEqual(set(knowledge.PROBLEM_KP), {p.key for p in PROBLEMS})
        for key, items in knowledge.PROBLEM_KP.items():
            self.assertGreaterEqual(len(items), 1, key)
            self.assertLessEqual(len(items), 3, key)
            self.assertTrue(set(items) <= set(KP_CODES), key)

    def test_core_points_have_five_problems(self):
        usage = {}
        for items in knowledge.PROBLEM_KP.values():
            for code in items:
                usage[code] = usage.get(code, 0) + 1
        for code in knowledge.CORE_KP:
            self.assertGreaterEqual(usage.get(code, 0), 5, code)

    def test_every_problem_has_three_candidates(self):
        for key in knowledge.KEYS:
            self.assertGreaterEqual(len(knowledge.candidates(key)), 3, key)

    def test_candidates_are_valid(self):
        for key in knowledge.KEYS:
            for other, shared, diff in knowledge.candidates(key):
                self.assertNotEqual(key, other)
                self.assertGreaterEqual(shared, 1)
                self.assertLessEqual(diff, 1)
                self.assertLessEqual(
                    abs(knowledge.DIFFICULTY[key] - knowledge.DIFFICULTY[other]), 1)

    def test_exclusion_and_solved_are_removed(self):
        key = knowledge.KEYS[0]
        normal = [item[0] for item in knowledge.candidates(key)]
        removed = normal[:2]
        filtered = [item[0] for item in knowledge.candidates(key, exclusion=removed)]
        self.assertFalse(set(filtered) & set(removed))
        solved = normal[2:4]
        filtered = [item[0] for item in knowledge.candidates(key, solved=solved)]
        self.assertFalse(set(filtered) & set(solved))
        blocked = normal[4:6]
        filtered = [item[0] for item in knowledge.candidates(key, blocked=blocked)]
        self.assertFalse(set(filtered) & set(blocked))

    def test_recommend_limit_is_three(self):
        for key in knowledge.KEYS:
            result = knowledge.recommend_for_student(key)
            self.assertLessEqual(len(result), knowledge.RECOMMEND_LIMIT, key)

    def test_recommend_without_solved_returns_none_when_all_excluded(self):
        key = knowledge.KEYS[0]
        every_other = [other for other in knowledge.KEYS if other != key]
        self.assertEqual(knowledge.recommend_for_student(key, exclusion=every_other), [])


if __name__ == '__main__':
    unittest.main()
