-- q04 教师端题目详情：题面 + 全部测试点 + 标签
-- 参数：@problem_id
-- 说明：
--   1. 仅供教师和管理员使用，权限由 C 在服务层校验（role IN ('TEACHER','ADMIN')）。
--   2. 教师需要编辑隐藏测试点，因此这里返回 is_sample = 0 的输入与期望输出。
--   3. 学生端请使用 q03，禁止复用本查询。

SET @problem_id = 101;

-- 结果集 1：题目（含草稿）
SELECT p.id,
       p.title,
       p.statement,
       p.input_format,
       p.output_format,
       p.difficulty,
       p.time_limit_ms,
       p.memory_limit_mb,
       p.is_published,
       p.created_by,
       p.created_at,
       p.updated_at
FROM problem p
WHERE p.id = @problem_id;

-- 结果集 2：全部测试点
SELECT tc.case_no,
       tc.input_data,
       tc.expected_output,
       tc.is_sample,
       tc.updated_at
FROM test_case tc
WHERE tc.problem_id = @problem_id
ORDER BY tc.case_no;

-- 结果集 3：知识点标签
SELECT t.id,
       t.name
FROM tag t
JOIN problem_tag pt ON pt.tag_id = t.id
WHERE pt.problem_id = @problem_id
ORDER BY t.id;
