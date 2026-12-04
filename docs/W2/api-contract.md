# W2 API 契约

本文件冻结第二周对外 API 的最小契约。所有响应使用 `{code, message, data}` 包封；字段使用 camelCase；时间使用 UTC ISO-8601。

## 认证

- `POST /api/auth/login` body `{username, password}` -> `{token, tokenType, expiresIn, user}`
- `GET /api/me` -> 当前用户
- 请求头：`Authorization: Bearer <token>`

## 题目

- `GET /api/problems?page=1&pageSize=20&keyword=&difficulty=&tag=`
- `GET /api/problems/{id}`，班级题目通过 `assignmentId` 指定授权作业
- `POST /api/problems`（教师/管理员）
- `PUT /api/problems/{id}/knowledge-points`（有管理权限的教师/管理员），传入 `knowledgePointIds` 设置关联
- `PATCH /api/problems/{id}`（出题教师/管理员）

## 提交

- `POST /api/submissions` body `{problemId, code, language, assignmentId?}` -> `{id, status, createdAt}`
- `GET /api/submissions/{id}` -> 提交详情（本人/授权教师/管理员）
- `GET /api/me/submissions?page=1&pageSize=20&status=&problemId=&assignmentId=`
- `GET /api/submissions/{id}/diagnostics`，学生仅返回可公开诊断
- 提交详情包含 `assignmentId` 和 `isPractice`，运行中可返回可靠的公开样例计数 `passedCases`、`totalCases`
- 提交触发限流时返回 HTTP 429，`Retry-After` 为 Redis 限流窗口剩余秒数

## 课程教学

- `GET /api/courses`
- `GET /api/courses/{id}/chapters`
- `POST /api/chapters`
- `GET /api/chapters/{id}/knowledge-points`
- `GET /api/chapters/{id}/problems?page=1&pageSize=20&knowledgePointId=`，按授权章节及可选知识点过滤
- `POST /api/knowledge-points`
- `GET /api/classes`
- `POST /api/classes`
- `GET /api/classes/{id}/students`
- `POST /api/classes/{id}/students`
- `GET /api/assignments`
- `POST /api/assignments`
- `POST /api/assignments/{id}/publish`
- `GET /api/assignments/{id}`，学生视角附带按题号索引的个人 `problemProgress`
- `GET /api/assignments/{id}/statistics`（班级教师/管理员）

## 内部判题（Worker 凭证）

- `GET /api/internal/judge/jobs/{id}`
- `POST /api/internal/judge/jobs/{id}/start`
- `POST /api/internal/judge/jobs/{id}/heartbeat`
- `POST /api/internal/judge/jobs/{id}/result`
- `POST /api/internal/judge/jobs/{id}/retry`

领取、续约、重复回报和重试语义见 [Worker 判题协议](judge-protocol.md)。

## 约束

- 学生只能访问本人提交；教师只能访问授权班级数据；管理员可访问全部。
- 隐藏测试输入、预期输出、内部错误堆栈不得出现在学生响应中。
- Redis 不可用时状态查询回退 MySQL；新增提交在限流不可用时返回 503。
- MongoDB 不可用时正式判题结果仍以 MySQL 为准。
