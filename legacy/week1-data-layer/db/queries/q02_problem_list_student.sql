-- q02 学生端题目列表：只返回已发布题目，带知识点与提交统计
-- 参数：@keyword（NULL 表示不过滤）
-- 说明：
--   1. 草稿题（is_published = 0）不会出现在结果里。
--   2. submission_count / ac_count 为全站统计，用于列表上的“通过率”展示；
--      第 2 周做班级作业时另写按班级统计的查询。
--   3. LIMIT 用字面量示例；C 用预编译语句时改成 LIMIT ?, ?。

SET @keyword = NULL;

SELECT p.id,
       p.title,
       p.difficulty,
       p.time_limit_ms,
       p.memory_limit_mb,
       p.created_at,
       GROUP_CONCAT(DISTINCT t.name ORDER BY t.id SEPARATOR ',') AS tags,
       (SELECT COUNT(*) FROM submission s WHERE s.problem_id = p.id) AS submission_count,
       (SELECT COUNT(*) FROM submission s WHERE s.problem_id = p.id AND s.status = 'AC') AS ac_count
FROM problem p
LEFT JOIN problem_tag pt ON pt.problem_id = p.id
LEFT JOIN tag t ON t.id = pt.tag_id
WHERE p.is_published = 1
  AND (@keyword IS NULL OR p.title LIKE CONCAT('%', @keyword, '%'))
GROUP BY p.id, p.title, p.difficulty, p.time_limit_ms, p.memory_limit_mb, p.created_at
ORDER BY p.id
LIMIT 20 OFFSET 0;
