-- q03 学生端题目详情：题面 + 仅样例测试点 + 标签
-- 参数：@problem_id
-- 说明：
--   1. 三个结果集：题目、样例测试点、标签，由 C 组装成一个响应。
--   2. 只返回 is_sample = 1 的测试点；隐藏测试点的输入和期望输出绝不能下发。
--   3. 未发布（草稿）题目对学生不可见，第一个结果集为空，C 应返回 404。

SET @problem_id = 101;

-- 结果集 1：题目
SELECT p.id,
       p.title,
       p.statement,
       p.input_format,
       p.output_format,
       p.difficulty,
       p.time_limit_ms,
       p.memory_limit_mb,
       p.created_at
FROM problem p
WHERE p.id = @problem_id
  AND p.is_published = 1;

-- 结果集 2：样例（仅 is_sample = 1）
SELECT tc.case_no,
       tc.input_data,
       tc.expected_output
FROM test_case tc
JOIN problem p ON p.id = tc.problem_id
WHERE tc.problem_id = @problem_id
  AND p.is_published = 1
  AND tc.is_sample = 1
ORDER BY tc.case_no;

-- 结果集 3：知识点标签
SELECT t.id,
       t.name
FROM tag t
JOIN problem_tag pt ON pt.tag_id = t.id
JOIN problem p ON p.id = pt.problem_id
WHERE pt.problem_id = @problem_id
  AND p.is_published = 1
ORDER BY t.id;
