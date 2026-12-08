# W1 到 W2 的 API 迁移

| W1 能力 | W2 路径或变化 |
| --- | --- |
| 登录及当前身份 | 继续使用 `/api/auth/login`、`/api/me`，响应角色和状态采用大写。Java 应用每次核验账号当前状态与角色。登录兼容 W1 FastAPI 的 PBKDF2-SHA256 哈希及既有 BCrypt，历史表转换仍需在脱敏副本上验收。 |
| 题库、编辑和用例 | 继续使用 `/api/problems` 并恢复 `PATCH /api/problems/{id}`；独立用例维护用 `PUT /api/problems/{id}/test-cases`。已有提交的测试配置固定。 |
| 学生提交和结果 | 沿用已有 W2 包封与 `PENDING`，历史筛选兼容 `QUEUED`。作业上下文和课程截止接入原提交路径。 |
| 用户管理和系统管理员 | 恢复 `/api/admin/users` 的列表、创建、状态/角色更新及无关联账号删除，以及 `/api/admin/transfer-super`。教师在本班按用户名添加启用学生。有关联账号通过停用保留提交和诊断。 |
| 全站提交与详情 | 恢复 `/api/admin/submissions` 及 `/{id}`。全站范围限管理员，教师使用授权作业清单，代码与诊断共用正式结果接口。 |
| W1 后置扩展 | FastAPI 归档另有教师跨站用户/提交视图、强删、排行榜/速度榜、文档导题、批量建题和标签分类。本轮范围为 W1 原始核心故事、管理员权限诊断与 W2 教学任务。扩展迁移状态见功能矩阵。 |

课程 API 以 Issue #5 及 [W2 契约](api-contract.md) 为准，班级成员使用 `/classes/{id}/students`，统计使用 `/assignments/{id}/statistics`。
