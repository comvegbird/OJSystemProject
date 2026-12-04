-- q06 提交详情：结果轮询与学生端“查看历史版本”
-- 参数：@submission_id
-- 说明：
--   1. 返回 user_id，C 必须校验：请求者是本人，或教师/管理员。
--   2. 源代码完整返回，用于学生对照前几次错误代码。
--   3. 轮询时只需 status / score / 指标 / judged_at，C 可裁剪字段。

SET @submission_id = 1001;

SELECT s.id,
       s.user_id,
       s.problem_id,
       p.title AS problem_title,
       s.language,
       s.source_code,
       s.status,
       s.score,
       s.time_used_ms,
       s.memory_used_kb,
       s.error_message,
       s.submitted_at,
       s.judged_at
FROM submission s
JOIN problem p ON p.id = s.problem_id
WHERE s.id = @submission_id;
