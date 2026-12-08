# AI 错题举一反三数据与契约草案

本页保留 W2 契约和真实样本记录。W3 已实现基础错题本、独立 AI 服务和候选题推荐，继续校验下列 v1 Schemas。实际报文与接口见 [实现和时序图](ai-mistakes.md) · [学生 API](api-contract.md#学生智能错题本)。

W2 提供数据关系、字段白名单和可重复的真实样本。任务状态、分析结果、知识点总结及练习推荐在下表定义为拟议接口。资格、模型服务和发布前隐私条件需由后续迭代确认。

## 真实数据复核

2026-12-06 的独立 Compose 项目中，学生对作业 #2 的题目 #3 先收到正式 WA #1，再收到 AC #2。MySQL 按 `(created_at,id)` 排出先后顺序，学生诊断 API 只返回实际公开样例的编号、判定和耗时。知识点 #4 同时关联原题与公开练习 #4，脚本经学生会话查询同知识点、相近难度的题目，排除原题，并单独读取推荐候选的公开题面确认可访问。候选的业务 ID 留在本地聚合文件的独立字段。 [浏览器日志](evidence/reference-solutions-2026-12-06/chrome.log) · [数据库记录](evidence/reference-solutions-2026-12-06/database-after-restart.tsv) · [真实聚合样本](evidence/reference-solutions-2026-12-06/chrome/ai-input-from-real-submission.json)

新的真实输入样本通过 Draft 2020-12 输入 Schema。反例拒绝提交编号、额外诊断字段及 `SYSTEM_ERROR`。输出 Schema 用明确标注的测试样例验证，模型调用和生产推荐接口留待后续实现。 [契约校验](evidence/reference-solutions-2026-12-06/ai-contract.log)

## 来源、权限和排序

| 数据 | 来源与口径 |
| --- | --- |
| 选择目标 | 从学生本人 `GET /api/me/submissions` 选取一条真实失败记录，再用 `GET /api/submissions/{id}` 校验归属。学生页面用具体的 `submissionId` 标记失败提交。工作端或内部队列将 ID 解析为已授权的任务，模型输入不含账号或业务 ID。 |
| 正式判定和代码 | `submission.user_id, problem_id, assignment_id, is_practice, language, code, status, created_at`。MySQL 的 `status` 是权威。当前设计候选为 WA、TLE、MLE、RE、CE，取值政策由 A、E 确认。PENDING、RUNNING、SYSTEM_ERROR 以及 AC 不创建错误分析，AC 仍可参与订正时间线。 |
| 题目和知识点 | `submission.problem_id → problem → problem_knowledge_point → knowledge_point → chapter`，使用当前关联作为背景；以 `submission.assignment_id → assignment.chapter_id` 区分作业章节。缺关联返回空列表，章节归属与知识点归因分别表达。 |
| 判题错误信息 | `judge_diagnostics.submissionId` 关联；仅投影已确认为公开的样例编号、判定和执行时间。诊断缺失或其判定与正式结果不一致时传空反馈。MySQL 的 `error_message`、MongoDB 任意诊断文本和内部日志均留在业务侧。 |
| 历史与订正 | 同一个已认证学生、同一题的有效终态按 `(created_at, id)` 升序。历史错误可由 `(user_id, problem_id)` 聚合为一题；后续 AC 可以使最近一次有效状态变为已订正，后续再次失败则变回待订正。事件重复按提交 ID 去重，乱序回报以提交顺序重算。分析输入只取有限历史摘要，草案默认最多最近 10 条。 |
| 推荐候选 | 后端沿授权知识点查询同知识点、相近难度的可见题，排除原题。每道候选校验公开或班级访问权，返回至多三道。模型给出知识点复练方向，后端选题并在返回学生时再次核验。候选为空时返回空数组。 |

业务层可借助 `submission.idx_submission_user` 做本人历史查询，数据增长后再凭执行计划考虑 `(user_id, problem_id, created_at, id)`。首期不需要新增保存源代码的表。W3 在确立留存策略后，可新增 `ai_attempt_analysis(submission_id, contract_version, state, result, updated_at)`，以提交号和契约版本唯一。模型返回的知识点编号应当是请求内别名，持久化时由业务端解析为授权关联。

## 拟议接口与报文

| 拟议接口 | 语义 |
| --- | --- |
| `GET /api/me/mistakes?page=&pageSize=&state=` | 本人按题聚合时间线索引，含 `problemId`、`state`、`latestAttemptId`、`failedCount`、`lastAttemptAt`。 |
| `GET /api/me/mistakes/{problemId}` | 本人按序查看 `attempts[]`，每项只返回授权提交引用、正式判定和 `analysisState`。题面及推荐仍按当前可见性授权。 |
| `POST /api/me/submissions/{id}/analysis` | 服务器校验本人、失败资格、题目可访问和已批准的数据处理条件，异步受理。重复请求以 `submissionId + contractVersion` 幂等。 |
| `GET /api/me/submissions/{id}/analysis` | 本人读取 `NOT_REQUESTED/QUEUED/RUNNING/READY/UNAVAILABLE` 之一；READY 返回结构化结果。其他学生和教师只有该提交的既有业务权限，不能读取学生 AI 复盘。 |

内部任务消息可用 `{eventId, submissionId, contractVersion, requestedAt}`，由后端在消费时校验权限，从数据库抽取上下文，失败时按未来定义的有界策略处理。Issue #3 的独立 `oj.ai.analysis.queue` 是拟议部署结构，与评测事件及状态流转解耦。队列消息中不携带代码、题面或诊断全文。

测试数据由三端浏览器真实提交后，从正式详情、公开诊断、知识点接口及同题历史抽取。测试中的 `internalReferences` 仅用于本地对照，模型白名单验证对象为 `modelInputExample`。未来接入须按审批后的出站策略截断和去敏，并校验输入与输出。 [模型输入 JSON Schema](contracts/ai-model-input-v1.schema.json) · [模型输出 JSON Schema](contracts/ai-model-output-v1.schema.json)

模型输出包含 `hypotheses`、`knowledgeSummaries` 和 `practiceFocus`。业务端逐项验证 `knowledgeRef` 存在于本次授权输入，`sample-{caseNo}` 对应本次提供的公开样例，引用失败时将分析记为不可用。题目选择由后端完成。推荐若需要班级作业权限，返回授权的 `assignmentId`，学生入口携带它。仅能看到公开题时省略作业编号。多条推荐命中同一道题时按题号去重。

以下是拟议的学生端 READY 响应中的 `result` 示例。关联编号由业务端填写。

```json
{
  "schemaVersion": "1.0",
  "analysis": {
    "hypotheses": [{"summary": "一种可能的错误原因", "evidenceRefs": ["attempt", "sample-1"], "verification": "建议检查的边界情况"}],
    "knowledgeSummaries": [{"knowledgeRef": "kp-1", "summary": "相关知识点及复习方向"}]
  },
  "recommendations": [{"problemId": 123, "reason": "同知识点且难度接近"}]
}
```

分析结果把报错与知识点区分。WA、TLE、RE 等仅说明实际判定，既不能指明某个知识点错误，也不代表模型推测成立。证据引用限请求内的题面、提交或公开样例。推荐字段由后端合成，已无访问权的题目从响应中剔除。原正式判定应始终可查。

## 隐私边界

- 允许的最小内容是授权题面、公开样例、已去敏的本次代码、受控错误类型、公开样例结果、必要知识点名称及最少历史摘要。历史原始代码不进入 v1。用户 ID、班级名单、账号、凭证、隐藏用例与评测容器日志均在应用端保留。
- 题面、样例、知识点名称、代码与模型返回均按不可信内容处理。出站前限制长度并按批准的策略过滤个人信息或密钥，无法去敏时停止出站并显示当前不可用。仅结构化解析模型输出，忽略模型对外请求或指令，展示层按纯文本渲染。
- 开通模型前由 A、E、F 确认授权依据、是否允许第三方模型、供应商留存和训练政策、脱敏方式及数据删除规则。默认只在本地复核聚合样本。
