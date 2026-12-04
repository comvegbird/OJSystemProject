-- dml01 判题结果回报：带状态守卫的受控更新
-- 使用方：E 的判题服务回报、C 的结果落库
-- 参数：@submission_id、@status、@score、@time_used_ms、@memory_used_kb、@error_message
-- 说明：
--   1. 只允许从 QUEUED / RUNNING / SYSTEM_ERROR 推进；
--      已到终态（AC/WA/TLE/MLE/RE/CE）的提交不会被重复、乱序或迟到的回报覆盖。
--   2. 执行后看 ROW_COUNT()：0 表示没更新（提交不存在或已是终态），调用方应忽略，
--      不要重试成覆盖写。
--   3. SYSTEM_ERROR 可重试：重试时先把状态改回 QUEUED，并按 q08 重新入队；
--      该回退也必须带同样的守卫，且清空 judged_at。
--   4. 评分口径由 E 与 C 约定；本阶段 AC 记 100，其余终态记 0，未判定为 NULL。

SET @submission_id = 1001;
SET @status = 'AC';
SET @score = 100;
SET @time_used_ms = 12;
SET @memory_used_kb = 9216;
SET @error_message = NULL;

UPDATE submission
SET status = @status,
    score = @score,
    time_used_ms = @time_used_ms,
    memory_used_kb = @memory_used_kb,
    error_message = @error_message,
    judged_at = CURRENT_TIMESTAMP(3)
WHERE id = @submission_id
  AND status IN ('QUEUED', 'RUNNING', 'SYSTEM_ERROR');

SELECT ROW_COUNT() AS affected_rows;
