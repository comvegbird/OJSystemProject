# W2 Outbox 设计

`outbox_events` 与提交、判题任务在同一 MySQL 事务中写入。

| 字段 | 用途 |
|---|---|
| `id` | 事件 ID |
| `event_id` | 全局唯一事件 UUID |
| `event_type` | `CODE_JUDGE` |
| `aggregate_id` | submission/job ID |
| `payload` | 消息 JSON |
| `status` | `PENDING/SENT/FAILED` |
| `retry_count` | 重试次数 |
| `next_retry_at` | 下次重试时间 |
| `created_at` | 创建时间 |
| `published_at` | 确认发布时间 |

发布服务按独立令牌领取事件，只有收到 RabbitMQ 的正向确认并确认消息成功路由才标记 `SENT`。发布失败时保留 `PENDING`，退避最多 60 秒。领取超时后允许另一发布者继续处理。RabbitMQ 负责 Worker 的正常任务分发。

判题终态事务同时创建 `JUDGE_DIAGNOSTICS` 事件。诊断发布独立于 RabbitMQ 发布，在 MongoDB 写入成功后标记 `SENT`，重复投递时按 `submissionId` 幂等写入。
