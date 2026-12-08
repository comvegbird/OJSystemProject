# W2 数据库设计

## 存储职责

- **MySQL**：用户、题目、测试点、课程、章节、知识点、班级、作业、提交、题解及版本、判题任务、Outbox，正式结果唯一权威来源。
- **Redis**：判题状态缓存、提交限流计数，可过期、可重建。
- **MongoDB**：判题诊断报告，按 `submissionId` 唯一幂等写入。

## 核心关系

```text
course 1---n chapter 1---n knowledge_point
course 1---n class_group n---n app_user(student)
chapter 1---n assignment n---n problem
problem n---n knowledge_point
app_user 1---n submission n---1 problem
admin_authority 1---1 app_user(admin)
submission 1---1 judge_job
submission 1---0..n outbox_event
submission 1---0..1 judge_diagnostics
problem 1---n reference_solution n---1 app_user(teacher)
assignment_problem 1---n reference_solution (可选作用域)
reference_solution 1---n reference_solution_revision 1---n reference_solution_tag
submission 1---0..n reference_solution_revision (私有来源)
submission 1---0..n ai_mistake_analysis
ai_mistake_analysis 1---0..n ai_model_call
```

## 迁移

- `V1__init.sql`：W2 基础表与开发种子。
- `V2__teaching.sql`：课程教学表、关系表、Outbox 租约字段与教学种子。
- `V3__judge_recovery.sql`：既有判题恢复相关迁移。
- `V4__admin_authority.sql`：新增系统管理员单例 `admin_authority(singleton_id,user_id)`，限定单例编号 1，以外键保护归属用户。初始使用启用的 `admin`，否则使用 ID 最小的启用管理员。上线前需在有旧系统管理员配置的历史库副本核对并迁移其真实归属。
- `V5__reference_solutions.sql` 新增参考库的三张表。既有题目和提交通过外键引用。当前版本、发布版本和开放时间独立保存。
- `V6__ai_mistakes.sql` 为 `submission` 添加 `(user_id, problem_id, created_at, id)` 索引，新增分析、调用预算和调用审计。已有提交直接进入错题查询，迁移本身无需回填报告。

| AI 表 | 关系与保留字段 |
| --- | --- |
| `ai_mistake_analysis` | 外键 `submission_id`。提交、输入 SHA-256 指纹和契约版本唯一。保存任务状态、配置指纹、租约、可公开的分析 JSON、推荐题库 ID、失败码及时间。源代码继续由 `submission` 保存。 |
| `ai_call_budget` | `real` 和 `mock` 各维护一个持久计数。调用前以条件更新锁定并预留额度。 |
| `ai_model_call` | 每次尝试一行，外键指向分析任务。记录范围、供应商、模型、Token、耗时、结果及可估算的美元费用。未知 Token 和费用为 NULL。 |

错题按同一学生和题目查询终态，时间相同时以提交 ID 补排序。判题结果迟到时下次查询即反映真实顺序。推荐后反馈沿题目、作业范围和报告时间读取 `submission`。AI 调度通过 `FOR UPDATE SKIP LOCKED` 领取任务，使用租约令牌更新结果，外部 HTTP 调用在数据库事务之外执行。 [接口](api-contract.md#学生智能错题本) · [时序图](ai-mistakes.md#分析时序)

V4 保留用户、成绩、提交及教学关系。账号权限写事务先锁单例并复核操作者，转让和停用互斥。有关联的账号受现有外键保护，可停用并保留历史。Maven 在 W2 测试种子库升级 V1 → V4，业务 Compose 环境也从旧镜像的 V3 应用 V4。W1 FastAPI 历史业务数据迁移仍须在单独副本验收。

W1 FastAPI 的 `pbkdf2_sha256$迭代次数$盐$摘要` 可以原样移入 `app_user.password_hash`。已实测默认 120,000 次迭代格式的新端登录，校验上限为 1,000,000 次。已有 BCrypt 继续兼容。新密码用独立随机盐的 BCrypt 计算，写入和 BCrypt 校验均限制在 72 个 UTF-8 字节。旧 PBKDF2 记录按完整原密码校验，使用常量时间比较。历史数据导入时仍须归一化角色及状态，并检查用户、授课和提交外键映射。

## 一致性约束

- 提交、判题任务、Outbox 在同一 MySQL 事务中写入。
- RabbitMQ 负责正常任务分发，Outbox 只负责可靠补发。
- 判题任务通过执行令牌、版本号和租约防止重复执行与旧结果覆盖。
- Redis 状态写入使用 Lua 版本比较，旧状态不能覆盖新终态。
- MongoDB 诊断写入使用 upsert，重复消息不产生重复文档。
- 正式作业记录为 `assignment_id IS NOT NULL AND is_practice=0`，课后练习存相同上下文和 `is_practice=1`。服务器使用同一个 UTC 毫秒时间校验截止并写入 `submission.created_at`。教师作业清单和统计排除练习。
- 章节、班级和作业沿用已有表。草稿编辑与发布锁定同一作业记录，发布后保留题目集合与截止时间。统计按当前班级成员计算，历史提交次数保留移出同学的数据。
- 修改测试配置须持题目排他锁并验证无既有提交，提交创建对同题使用共享锁，避免已入队代码与测试用例更新交叉。
- 题解的 `(assignment_id, problem_id)` 必须属于同一个作业题目关系。只有已发布的作业可挂接题解，以保持草稿作业可以自由增删题目。
- 编辑锁定题解主记录，比较预期版本并在一个事务内写入新版本和标签，提交后更新 `latest_revision`。发布仅切换通过 `(id, published_revision_id)` 外键约束的发布指针。撤回标记为 `WITHDRAWN`，保留内容与发布记录。
- 发布查询使用 `(problem_id, state, available_from, id)`、作业范围和所属教师索引。标签主键为 `(solution_id, revision, tag)`。学生查询按固定版本取内容，排序为开放时间和编号降序。
- 题解的业务规则及数据调用方见 [题解参考库](reference-solutions-design.md)和 [AI 数据契约](ai-error-input-design.md)。

## M8 持久化及部署复验

Linux 覆盖配置使用独立的 MySQL 应用账号、MongoDB readWrite 应用账号及认证 Redis。命名卷包含 MySQL、MongoDB 数据和配置、RabbitMQ。全新库实测迁移 V1–V6，备份恢复到隔离验证库后读到正式 AC、诊断及唯一索引。独立产品项目重启 MySQL 后，作业统计、正式提交、题解撤回状态、AI 报告和推荐练习反馈均可读。W1 完整历史数据迁移和回滚仍待专门演练。 [备份恢复](m8-linux-deployment.md#备份与恢复) · [重启证据](evidence/m8-2026-12-06/after/restart.log)
