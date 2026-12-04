-- q05 提交历史：某学生按题目（或全部）查询自己的提交
-- 参数：@user_id、@problem_id（NULL 表示全部题目）
-- 说明：
--   1. 第一列 user_id 必须由 C 从登录态取，不能接受前端传入的任意用户 ID。
--   2. 按提交编号倒序；编号即学生看到的“提交编号”。
--   3. 列表不返回完整源码，展开某次提交时调用 q06。
--   4. 同一题目的多次提交按 id 升序即为提交顺序（自增主键单调）。

SET @user_id = 4;
SET @problem_id = 101;

SELECT s.id,
       s.user_id,
       s.problem_id,
       p.title AS problem_title,
       s.language,
       s.status,
       s.score,
       s.time_used_ms,
       s.memory_used_kb,
       CHAR_LENGTH(s.source_code) AS source_length,
       s.submitted_at,
       s.judged_at
FROM submission s
JOIN problem p ON p.id = s.problem_id
WHERE s.user_id = @user_id
  AND (@problem_id IS NULL OR s.problem_id = @problem_id)
ORDER BY s.id DESC
LIMIT 20 OFFSET 0;
