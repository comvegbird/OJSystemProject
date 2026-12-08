# 智能错题本与举一反三

学生工作区入口为 `/ui/#mistakes`。有本人失败记录、且题目当前有权访问时形成一条错题。正式判题以 MySQL 为准，按 `(created_at, id)` 倒序判断最近有效结果，最新 AC 表示已订正，后续错误会重新打开。最近错误和能够与其配对的第一条 AC 默认并列显示，历史错误也可以单独选择。系统错误、等待和运行中提交不会形成错题。

## 分析时序

```mermaid
sequenceDiagram
    actor Student as 学生
    participant API as Spring Boot API
    participant DB as MySQL
    participant Worker as AI 后台任务
    participant Mongo as MongoDB 公开诊断投影
    participant Model as DeepSeek
    Student->>API: 提交代码并查看正式判定
    API->>DB: 保存提交，沿现有流程判题
    Student->>API: 读取错题和后续 AC
    API->>DB: 按学生和题目聚合正式结果
    Student->>API: 主动申请分析
    API->>API: 校验归属、题目权限及出站字段
    API->>DB: 查询重复指纹，登记或复用报告
    API-->>Student: QUEUED / RUNNING / READY
    Worker->>DB: 领取任务并复核授权和输入版本
    Worker->>Mongo: 读取本人提交的公开样例摘要
    Worker->>DB: 原子预留调用次数并记录审计
    Worker->>Model: 发送合规输入及候选别名
    Model-->>Worker: JSON 报告及用量
    Worker->>Worker: 校验 Schema、证据及候选引用
    Worker->>DB: 保存报告、用量和失败状态
    Student->>API: 轮询并打开练习入口
    API->>DB: 重新校验候选权限及查询真实练习结果
    API-->>Student: 分析建议及推荐后的判题反馈
```

## 数据契约与权限

结构化请求的 `analysisInput` 使用已发布的 v1 输入 Schema。调用包另外携带可选的 `correction` 和 `practiceCandidates`。第一项仅含本人的后续 AC 判定及受限的订正代码，第二项仅含临时别名、题目标题、难度和关联知识点别名。已有 v1 分析 Schema 保持原样，答复在 `analysis` 中携带该分析，在 `recommendations` 中携带最多三条候选别名和理由。服务端验证 Draft 2020-12 格式、别名交集、证据和候选去重，随后把别名映射为题库 ID。 [原契约](ai-error-input-design.md) · [分析输出 Schema](contracts/ai-model-output-v1.schema.json) · [候选选择 Schema](contracts/ai-practice-selections-v1.schema.json)

后端只从公共样例查询及再次校验过的 MongoDB 投影取样例编号、判定和执行时间。模型学到的可能原因属于推测。题面、代码、知识点名称和候选文本使用独立用户消息传入。模型无工具调度权限。后端按字段筛选、检测常见凭据与个人信息模式、阻断可识别敏感文本并按 UTF-8 字节截取。模型输出只以文本展示。过滤规则属于启发式，正式接入真实学生数据前需完成出站与留存批准。

推荐从真实题库中筛出与原题有共同知识点、难度差不超过一级且学生当前可访问的最多八道题。优先考虑未 AC、难度更接近和尝试较少的题目。班级题携带当前授权作业 ID。打开报告时，后端重新验证可见性或班级成员关系。反馈展示报告生成后，同一学生通过同一题目及作业范围提交的最多十条真实判题记录，包含进度与最终判定。

## 模型服务及成本

使用 Chat Completions、`deepseek-flash`、JSON 对象模式及关闭思考模式。配置来自 `.env` 或环境变量，可替换 OpenAI 兼容地址与模型。模拟器使用独立 Compose 覆盖和 `mock` 预算，CI 与常规测试使用模拟服务。 [DeepSeek Chat Completions](https://api-docs.deepseek.com/api/create-chat-completion/) · [JSON 模式](https://api-docs.deepseek.com/guides/json_mode/)

- 同一失败提交和相同输入指纹复用持久化报告或在途任务。指纹还覆盖供应商、模型、提示和候选映射。输入或题库授权变化时，后台重新验证快照，学生可以按当前记录再次请求。
- 默认每学生每分钟最多新建三次分析，失败重试冷却 15 秒。每个后端实例有一个独立 AI 调度线程，正式判题使用原调度和队列。
- 默认限制模型消息内容为合计 12,000 UTF-8 字节，输出最多 2,048 Token，单次 HTTP 超时 60 秒。超时、连接错误、服务端错误或空答复允许一次重试。HTTP 402、429、无效 Schema 等等待人工重试或修复。
- 首轮默认每个验收数据库共 10 次真实请求机会，含自动重试。事务先增加额度计数并写入审计，再发起 HTTP。重启保留已使用额度，进程异常中止时预留仍计入上限。实时审计仅记录供应商、模型、调用状态、耗时和可得的用量与估价。
- 按官方人民币峰值每百万 Token 未命中输入 ¥2、输出 ¥8 计价，并给消息包装预留 512 个 Token。以 12,512 个输入 Token 和 2,048 个输出 Token 作单次估算，10 次约 ¥0.41408。审计日志按美元峰值估价，实测报告按照调用时段和官方人民币单价另算。其他模型无自动估价。 [DeepSeek 人民币定价](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)
