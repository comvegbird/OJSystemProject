# W2 数据库设计

## 存储职责

- **MySQL**：用户、题目、测试点、课程、章节、知识点、班级、作业、提交、判题任务、Outbox，正式结果唯一权威来源。
- **Redis**：判题状态缓存、提交限流计数，可过期、可重建。
- **MongoDB**：判题诊断报告，按 `submissionId` 唯一幂等写入。

## 核心关系

```text
course 1---n chapter 1---n knowledge_point
course 1---n class_group n---n app_user(student)
chapter 1---n assignment n---n problem
problem n---n knowledge_point
app_user 1---n submission n---1 problem
submission 1---1 judge_job
submission 1---0..n outbox_event
submission 1---0..1 judge_diagnostics
```

## 迁移

- `V1__init.sql`：W2 基础表与开发种子。
- `V2__teaching.sql`：课程教学表、关系表、Outbox 租约字段与教学种子。

## 一致性约束

- 提交、判题任务、Outbox 在同一 MySQL 事务中写入。
- RabbitMQ 负责正常任务分发，Outbox 只负责可靠补发。
- 判题任务通过执行令牌、版本号和租约防止重复执行与旧结果覆盖。
- Redis 状态写入使用 Lua 版本比较，旧状态不能覆盖新终态。
- MongoDB 诊断写入使用 upsert，重复消息不产生重复文档。
