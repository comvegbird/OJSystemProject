"""Python 集成测试：校验知识点体系、题目映射与推荐算法约束。"""
import unittest

import knowledge
from catalog import PROBLEMS

KP_CODES = [code for code, _, _ in knowledge.KNOWLEDGE_POINTS]


class KnowledgeTest(unittest.TestCase):
    """Python 集成测试用例：联合题库、知识点分类和推荐逻辑进行校验。"""

    def test_taxonomy_size(self):
        """知识点数量应在 35~45 之间，且编码唯一。"""
        self.assertGreaterEqual(len(KP_CODES), 35)
        self.assertLessEqual(len(KP_CODES), 45)
        self.assertEqual(len(KP_CODES), len(set(KP_CODES)))

    def test_every_problem_mapped(self):
        """每道题都应映射到 1~3 个已定义的知识点。"""
        self.assertEqual(set(knowledge.PROBLEM_KP), {p.key for p in PROBLEMS})
        for key, items in knowledge.PROBLEM_KP.items():
            self.assertGreaterEqual(len(items), 1, key)
            self.assertLessEqual(len(items), 3, key)
            self.assertTrue(set(items) <= set(KP_CODES), key)

    def test_core_points_have_five_problems(self):
        """核心知识点应至少关联 5 道题。"""
        usage = {}
        for items in knowledge.PROBLEM_KP.values():
            for code in items:
                usage[code] = usage.get(code, 0) + 1
        for code in knowledge.CORE_KP:
            self.assertGreaterEqual(usage.get(code, 0), 5, code)

    def test_every_problem_has_three_candidates(self):
        """每道题应至少能生成 3 个推荐候选题。"""
        for key in knowledge.KEYS:
            self.assertGreaterEqual(len(knowledge.candidates(key)), 3, key)

    def test_candidates_are_valid(self):
        """候选题不能是自身，需共享知识点且难度差不超过 1。"""
        for key in knowledge.KEYS:
            for other, shared, diff in knowledge.candidates(key):
                self.assertNotEqual(key, other)
                self.assertGreaterEqual(shared, 1)
                self.assertLessEqual(diff, 1)
                self.assertLessEqual(
                    abs(knowledge.DIFFICULTY[key] - knowledge.DIFFICULTY[other]), 1)

    def test_exclusion_and_solved_are_removed(self):
        """排除项、已解决项和屏蔽项都不应出现在推荐结果中。"""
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
        """推荐结果数量不应超过配置的上限 3。"""
        for key in knowledge.KEYS:
            result = knowledge.recommend_for_student(key)
            self.assertLessEqual(len(result), knowledge.RECOMMEND_LIMIT, key)

    def test_recommend_without_solved_returns_none_when_all_excluded(self):
        """当其他题目全部被排除时，推荐结果应为空列表。"""
        key = knowledge.KEYS[0]
        every_other = [other for other in knowledge.KEYS if other != key]
        self.assertEqual(knowledge.recommend_for_student(key, exclusion=every_other), [])


if __name__ == '__main__':
    unittest.main()
