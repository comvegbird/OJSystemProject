# W2 Outbox 设计

`outbox_event` 与提交、判题任务在同一 MySQL 事务中写入。

| 字段 | 用途 |
|---|---|
| `id` | 事件 ID |
| `event_id` | 全局唯一事件 UUID |
| `event_type` | `CODE_JUDGE`、`JUDGE_FAILED`、`JUDGE_DIAGNOSTICS` |
| `aggregate_id` | 提交 ID，判题任务 ID 保存在消息体 |
| `payload` | 消息 JSON |
| `status` | `PENDING/SENDING/SENT` |
| `retry_count` | 重试次数 |
| `next_retry_at` | 下次重试时间 |
| `claim_token`、`locked_until` | 当前发布者令牌和领取期限 |
| `created_at` | 创建时间 |
| `published_at` | 已确认后数据库标记 SENT 的时间 |

发布服务按独立令牌领取事件，只有收到 RabbitMQ 的正向确认并确认消息成功路由才标记 `SENT`。发布失败时保留 `PENDING`，退避最多 60 秒。领取超时后允许另一发布者继续处理。RabbitMQ 负责 Worker 的正常任务分发。

判题终态事务同时创建 `JUDGE_DIAGNOSTICS` 事件。诊断发布独立于 RabbitMQ 发布，在 MongoDB 写入成功后标记 `SENT`，重复投递时按 `submissionId` 幂等写入。

Confirm 成功与 MySQL 标记之间允许出现进程退出。事件会保留 `SENDING` 至两分钟领取期限届满，另一发布者用新令牌领取并重发同一事件。RabbitMQ 提供至少一次投递。Worker 收到重复的 `(jobId, attempt)` 后，未获执行令牌时直接 ACK，正式结果和诊断保持一次写入。2026-12-06 的三发布者实测中，Confirm 窗口产生了一次预期重复物理投递，RabbitMQ 共 4 次发布与 4 次 ACK，MySQL 记录 3 个任务，各执行一次。两条接管记录均保留原 `event_id`。[故障日志](evidence/closeout-2026-12-06/publishers.log) · [Worker 日志](evidence/closeout-2026-12-06/publishers/workers.log)
