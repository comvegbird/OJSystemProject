-- q07 题目提交统计：教师端题目列表/统计页使用
-- 参数：@created_by（NULL 表示全部教师）
-- 说明：
--   1. 统计包含草稿题；教师只看自己创建的题时传 @created_by。
--   2. ac_rate 为“AC 提交数 / 总提交数”，不是“AC 人数 / 总人数”；
--      第 2 周按班级算完成率时另写查询，口径不同，不要混用。
--   3. 无提交时 ac_rate 为 NULL，C 转成前端需要的“暂无数据”。

SET @created_by = NULL;

SELECT p.id AS problem_id,
       p.title,
       p.difficulty,
       p.is_published,
       p.created_by,
       COUNT(s.id) AS submission_count,
       SUM(CASE WHEN s.status = 'AC' THEN 1 ELSE 0 END) AS ac_count,
       COUNT(DISTINCT CASE WHEN s.status = 'AC' THEN s.user_id END) AS ac_user_count,
       ROUND(
           SUM(CASE WHEN s.status = 'AC' THEN 1 ELSE 0 END) / NULLIF(COUNT(s.id), 0),
           4
       ) AS ac_rate,
       MIN(CASE WHEN s.status = 'AC' THEN s.judged_at END) AS first_ac_at
FROM problem p
LEFT JOIN submission s ON s.problem_id = p.id
WHERE (@created_by IS NULL OR p.created_by = @created_by)
GROUP BY p.id, p.title, p.difficulty, p.is_published, p.created_by
ORDER BY p.id;

