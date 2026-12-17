# W2 API 契约

本文件记录第二周对外 API 的最小契约。业务响应使用 `{code, message, data}` 包封，`data` 为 null 时省略。字段使用 camelCase。时间使用 UTC ISO-8601，部分响应不附时区偏移。

## 认证

- `POST /api/auth/login` body `{username, password}` -> `{token, tokenType, expiresIn, user}`
- `GET /api/me` -> 当前用户
- 请求头：`Authorization: Bearer <token>`

## 题目

- `GET /api/problems?page=1&pageSize=20&keyword=&difficulty=&tag=`
- `GET /api/problems/{id}`，班级题目通过 `assignmentId` 指定授权作业
- `POST /api/problems`（教师/管理员）
- `PATCH /api/problems/{id}`（出题教师/管理员）可修改 `title, statement, difficulty, tags, visibility, timeLimitMs, memoryLimitKb`。已存在提交时资源限制调整返回 409。
- `PUT /api/problems/{id}/test-cases`（出题教师/管理员）传完整 `{samples,hiddenTestCases}`，在同一事务内重新编号并替换。至少一组公开样例。已有提交返回 409。题目详情仅回传公开样例，有管理权限时另给隐藏点数量。
- 公开样例输入和输出各最多 10,000 字符；隐藏测试输入最多 500,000 字符，隐藏测试预期输出最多 10,000 字符。隐藏数据仅用于教师录入和受保护的判题链路，不在学生响应中返回。
- `GET /api/problems/{id}/knowledge-points` 返回关联 ID。相同路径 `PUT` 传 `{knowledgePointIds}`，变更的关联均需具备所属课程管理权限。
- 题目可见性为 `public/class/hidden`。未授权的班级题直查返回 404。授权学生须提供该题所属的 `assignmentId`。

## 提交

- `POST /api/submissions` body `{problemId, code, language, assignmentId?, practice?}` -> `{id, status, createdAt}`
- `language` 支持 `python`、`c`、`cpp`、`java`（兼容 `python3`/`py`、`gcc`、`C++`/`cxx`/`g++` 等别名），缺省为 `python`，未知语言返回 400
- `GET /api/submissions/{id}` -> 提交详情（本人/授权教师/管理员）
- `GET /api/me/submissions?page=1&pageSize=20&status=&problemId=&assignmentId=`
- `GET /api/submissions/{id}/diagnostics` 按同一提交权限校验。学生读取公开样例的编号、判定与耗时，授权教师可读本班正式作业的测试点判定摘要及公开/隐藏标记。两者均无内部任务编号和任意诊断文本，诊断状态与正式结果冲突时返回空。管理员可读取已存诊断全文以排障。
- 提交详情包含 `assignmentId` 和 `isPractice`，运行中可返回可靠的公开样例计数 `passedCases`、`totalCases`
- 提交触发限流时返回 HTTP 429，`Retry-After` 为 Redis 限流窗口剩余秒数
- 自主练习没有作业编号。截止后的班内练习显式传 `practice:true` 和 `assignmentId`，正式提交在到达截止时刻时返回 409。课后练习保留作业上下文和 `isPractice:true`，仅本人及管理员可读。作业尚未截止时请求课后练习返回 409。

## 课程教学

- `GET /api/courses`
- `GET /api/courses/{id}/chapters`
- `POST /api/chapters`
- `PUT /api/chapters/{id}` 传 `{title,sortOrder?}`
- `GET /api/chapters/{id}/knowledge-points`
- `GET /api/chapters/{id}/problems?page=1&pageSize=20&knowledgePointId=`，按授权章节及可选知识点过滤
- `POST /api/knowledge-points`
- `PUT /api/knowledge-points/{id}` 传 `{title,description?}`
- `GET /api/classes`
- `POST /api/classes`
- `PUT /api/classes/{id}` 传 `{name}`
- `GET /api/classes/{id}/students`（班级教师/管理员）
- `POST /api/classes/{id}/students`（班级教师/管理员）传 `{studentId}` 或 `{username}`，仅可加入启用的学生。已入班返回 409。
- `DELETE /api/classes/{id}/students/{studentId}`（班级教师/管理员）
- `GET /api/assignments`
- `POST /api/assignments`
- `PUT /api/assignments/{id}` 传 `{title,description?,chapterId?,deadline?,problemIds}`，只允许更新草稿。班级固定，作业题数组顺序即展示顺序。
- `POST /api/assignments/{id}/publish`
- `GET /api/assignments/{id}`，学生视角附带按题号索引的个人 `problemProgress`
- `GET /api/assignments/{id}/statistics`（班级教师/管理员）
- `GET /api/assignments/{id}/students`（班级教师/管理员）返回当前学生的 `studentId, username, displayName, acceptedProblems, totalProblems`。
- `GET /api/assignments/{id}/submissions?page=1&pageSize=20&studentId=&problemId=&status=`（班级教师/管理员），查询该作业历史正式提交。列表含提交 ID、学生、题目、作业、语言、判定、用时内存及时间，不含代码。教师从同一权限范围的 `GET /api/submissions/{id}` 读取代码，另取诊断。
- `GET /api/teaching/analytics?classId=0&courseId=0&task=`（教师）返回学情聚合，`classId` 与 `courseId` 均为 0 时覆盖当前教师的全部班级，`task` 为空时覆盖全部非草稿作业。

学情聚合返回三组数据：`questions` 每行包含 `problemId, problemTitle, sortOrder, classId, className, students, passed, avgMs, minMs, maxMs, sdMs, avgKb, minKb, maxKb, sdKb, wa, tle, mle, re, ce`，`samples` 每行包含 `problemId, classId, ms, kb`，即每一次 AC 提交的单点数据，`trend` 每行包含 `day, submissions, accepted`。`passed` 是该题至少一次 AC 的去重学生数，`students` 是班级当前名单人数，`avgMs/avgKb` 及其最小值、最大值、标准差只统计 AC 提交，错误字段是各类错误提交的次数。聚合只包含截止前的正式提交，不含补练，且只统计提交时仍在该班名单中的学生；同名作业的题集取并集，便于多班并排对比。

作业统计的 `studentCount` 为该班当前成员数，`submissionCount` 为该作业的历史正式提交次数，成员移除后仍保留。`acceptedStudents` 只统计截止前提交并通过全部作业题的当前成员。同一题重复 AC 计一次，后续 WA 不撤销已有 AC。`acceptanceRate` 为百分值，例如 `50.0` 表示 1/2。学生作业详情的 `problemProgress` 仅返回已有正式作业提交的题号。服务器接收时间用于截止判定，页面以浏览器时区录入截止时间并换算到 UTC。

## 管理员

| 方法与路径 | 请求和响应 |
| --- | --- |
| `GET /api/admin/users?page=1&pageSize=20&keyword=&role=&status=` | 返回分页账号，字段含 `id,username,displayName,role,status,createdAt,submissionCount,isSuper`。 |
| `POST /api/admin/users` | 传 `{username,displayName,password,role}`，201 返回启用账号。用户名重复为 409。密码长度最少 6 字符且最多 72 UTF-8 字节。 |
| `PATCH /api/admin/users/{id}` | 传 `{role?,status?}`。角色为 `STUDENT/TEACHER/ADMIN`，状态为 `ACTIVE/DISABLED`，输入接受大小写。角色和停用状态以数据库为准，现有令牌在下次请求时受新权限约束。账号不能停用或降级自身，仍有关联教学关系的非法角色变更为 409。 |
| `DELETE /api/admin/users/{id}` | 删除无依赖账号，返回 `{deletedUserId,deletedSubmissions:0}`。有关联时返回 409 并可改走停用。 |
| `POST /api/admin/transfer-super` | 仅当前系统管理员可传 `{userId}` 转给另一位启用的管理员。其他管理员不能改变或删除该受保护账号。 |
| `POST /api/admin/courses` | 传 `{code,title,description?,teacherId}` 将新课程分配给启用的教师，201。管理员在课程内建班时任课教师沿用课程负责人。 |
| `GET /api/admin/submissions?page=1&pageSize=20&status=&userId=&problemId=&assignmentId=&keyword=` | 全站分页提交摘要，关键词匹配账号、姓名或题名。显式过滤作业编号时取历史正式记录，全站总览含练习。 |
| `GET /api/admin/submissions/{id}` | 正式判定与代码，结构同通用提交详情。管理员用 `GET /api/submissions/{id}/diagnostics` 读取诊断。 |

管理接口只授予管理员。分页响应为 `{items,page,pageSize,total}`，页码从 1 起，每页 1–100 条。提交按创建时间、编号倒序，账号按编号升序。提交判定兼容 W1 查询值 `QUEUED`，W2 返回 `PENDING`。

## 优秀题解参考库

| 方法和路径 | 契约 |
| --- | --- |
| `GET /api/assignments/{id}/solution-candidates?problemId=&page=&pageSize=` | 所管作业教师读取同题正式 AC 摘要。授权字段当前为 `UNCONFIRMED`。代码经现有提交详情读取 |
| `POST /api/solutions` | 教师提交题目、可选作业和教学内容，创建版本 V1 |
| `PUT /api/solutions/{id}` | 所属教师提交教学内容及 `expectedRevision`，追加版本。并发旧版本返回 409 |
| `GET /api/problems/{id}/solutions/manage?assignmentId=&page=&pageSize=` | 教师读取本人题解和版本状态 |
| `GET /api/solutions/{id}/revisions?revision=` | 所属教师读取指定或最新文本及版本历史 |
| `POST /api/solutions/{id}/publish` | 指定 `revision, availableFrom?`，发布固定版本。重复发布当前版本幂等 |
| `DELETE /api/solutions/{id}` | 撤回题解并保留版本历史 |
| `GET /api/problems/{id}/solutions?assignmentId=&strategy=&tag=&page=&pageSize=` | 学生读取可见题解摘要，支持同题多解、策略或标签筛选 |
| `GET /api/solutions/{id}?assignmentId=` | 学生读取已开放版本的完整教学信息，未授权或未开放返回 404 |

学生调用教师接口返回 403。作业题解限定同一班级和题目，最早于作业截止时开放。公开练习的独立题解从自主练习上下文读取。写入字段、响应结构和未确认的发布政策见 [优秀题解参考库](reference-solutions-design.md)。

## 学生智能错题本

| 方法与路径 | 请求及返回 |
| --- | --- |
| `GET /api/me/mistakes?state=&verdict=&knowledgePointId=&page=&pageSize=` | 本人错题分页。状态为 `OPEN` 或 `CORRECTED`，错误类型为 WA、TLE、MLE、RE 或 CE。错误类型匹配同题任一历史失败。返回题目、作业范围、有效判定最新提交、失败次数、最近提交时间和知识点。 |
| `GET /api/me/mistakes/knowledge-points` | 本人当前可见错题的知识点筛选项。 |
| `GET /api/me/mistakes/stats?days=30` | 本人错题统计聚合，只返回计数、不含代码正文。`totals` 为错题数、待订正、已订正、涉及知识点数、失败提交数和可见提交数；`verdicts` 按失败提交次数给出 WA、TLE、MLE、RE、CE（每次失败提交只归一类，缺失补零）；`timeline` 为最近 `days` 天（1–365，默认 30）按 UTC 日聚合的 AC 与失败提交数，缺失日补零；`knowledgePoints` 按错题数降序给出各知识点的错题数、待订正、已订正和失败次数。`days` 超出范围返回 400。 |
| `GET /api/me/mistakes/{problemId}?failureId=&page=&pageSize=` | 题目摘要和有效提交分页，含最近及所选失败提交 ID、后续第一条 AC 提交 ID。省略 `failureId` 时使用最新错误。通过本人提交详情读取历史代码。 |
| `POST /api/me/submissions/{id}/analysis` | 主动申请分析上述失败提交。无请求体。已有同指纹报告或任务直接复用，首次返回 `QUEUED`。 |
| `GET /api/me/submissions/{id}/analysis` | 读取当前分析状态。READY 返回 `analysis`、`recommendations[]` 和 UTC `readyAt`。 |

分析状态有 `NOT_REQUESTED`、`QUEUED`、`RUNNING`、`READY` 与 `UNAVAILABLE`，并附 `available` 和适用的失败码。已就绪报告在 AI 服务停用时仍可读。`knowledgeLabels` 提供生成时的知识点别名与标题。推荐项含 `problemId`、`title`、`difficulty`、`reason`、可选 `assignmentId` 和 `feedback[]`。反馈使用真实提交 ID、状态和时间。

仅学生角色访问本节接口。查询其他学生的提交分析返回 403，当前无法打开的错题及非失败提交的分析返回 404。分析触发限流返回 429，资料超长或识别到疑似敏感文本返回 422。模型端失败反映为 UNAVAILABLE，正式判定和已有错题详情照常读取。 [工作流程与模型契约](ai-mistakes.md)

## M8 浏览器与接口复验

- 账号及课程创建返回 HTTP 201。导师和管理员页面仍用已有 API，代码高亮、差异标记和知识点合并在浏览器内生成。
- 已发布作业的班外读取返回 403。题目标为 hidden 后，本班学生的题面、错题详情与提交均返回 404。
- 作业型题解最早截止后向本班开放。撤回后学生查询返回 404，教师版本记录继续保留。教师参考库撤回权限和管理员违规下架属于不同故事，后者继续待确认。
- 学生分析读取继续返回正式状态与报告，默认运行状态关闭模型时，READY 报告和推荐反馈仍可读，available 为 false。报告中的推荐实时按访问权过滤。

[真实 Chrome 接口断言](m8-product-acceptance.md)

## 内部判题（Worker 凭证）

- `GET /api/internal/judge/jobs/{id}`
- `POST /api/internal/judge/jobs/{id}/start`
- `POST /api/internal/judge/jobs/{id}/heartbeat`
- `POST /api/internal/judge/jobs/{id}/result`
- `POST /api/internal/judge/jobs/{id}/retry`

领取、续约、重复回报和重试语义见 [Worker 判题协议](judge-protocol.md)。

## 约束

- 提交详情由提交本人、作业所属班级教师或管理员读取。所有练习提交面向本人及管理员。班外请求作业或正式提交返回 403，学生请求草稿返回 404。
- 隐藏测试输入、预期输出、内部错误堆栈不得出现在学生响应中。
- Redis 不可用时状态查询回退 MySQL；新增提交在限流不可用时返回 503。
- 无法获取 MySQL 连接时，接口返回 HTTP 503 和统一错误包封。
- MongoDB 不可用时正式判题结果仍以 MySQL 为准。
- Java 部署提供 `/ui/`、`/ui/teacher/` 和 `/ui/admin/`。页面与服务使用相同角色边界。变化见 [W1 到 W2 的 API 迁移](api-changelog.md)。
- 原始 AI 输入白名单与真实历史样本见 [AI 错题数据契约](ai-error-input-design.md)。
