-- q08 判题队列：取出待评测提交（E 的判题服务 / C 的调度使用）
-- 参数：@limit
-- 说明：
--   1. 必须在事务中执行：SELECT ... FOR UPDATE SKIP LOCKED 会锁住取到的行，
--      其他消费者跳过这些行，避免重复判题。
--   2. 取出后立即把状态改为 RUNNING 并提交事务，再由判题服务执行。
--   3. 本文件最后会 ROLLBACK，手工执行不会留下锁；应用侧不要照抄 ROLLBACK。
--   4. 卡在 RUNNING 超过阈值的任务由 E 的超时巡检改为 SYSTEM_ERROR 或重新入队。

START TRANSACTION;

SELECT s.id             AS submission_id,
       s.problem_id,
       s.language,
       s.source_code,
       p.time_limit_ms,
       p.memory_limit_mb,
       s.submitted_at
FROM submission s
JOIN problem p ON p.id = s.problem_id
WHERE s.status = 'QUEUED'
ORDER BY s.id
LIMIT 5
FOR UPDATE SKIP LOCKED;

-- 应用侧在这里执行：
-- UPDATE submission SET status = 'RUNNING' WHERE id IN (...);
-- COMMIT;
ROLLBACK;
