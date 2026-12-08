# W2 优秀题解参考库

教师从本人题库或所管作业进入参考库，可查看正式作业的 AC 候选、编写题解、保存版本、发布和撤回。同一道题可以保存多份不同算法策略的题解。学生从题目页进入只读列表，按算法策略或标签筛选，查看已发布版本的思路、复杂度、代码和点评。管理员仍通过现有工作区管理账号和课程分配。

## 作用域与版本

| 场景 | 教师 | 学生 |
| --- | --- | --- |
| 公开题自主练习 | 题目管理教师可以保存和发布独立题解 | 在独立题目上下文查阅已到开放时间的发布版本 |
| 班级题作业 | 班级负责人可以在已发布的作业下维护同题题解 | 须提供同一作业编号并仍是班级成员。最早在作业截止时开放 |
| 隐藏题、无截止作业、作业内的公开题 | 可在已有管理权限范围内保存草稿，发布返回 409 | 无可读版本 |
| 教师编辑或撤回 | 每次编辑追加一个版本，发布时选定版本。编辑携带 `expectedRevision`，版本冲突返回 409。重复发布当前版本幂等 | 发布后编辑仍读取原版本。撤回后列表和详情同时失效 |

题解的题目和作业作用域在创建时固定。发布时可指定稍后的开放时间，对班级题取所填时间和作业截止时间的较晚者。服务按 UTC 判断开放。可访问作业的学生在截止前得到空列表，猜测详情编号得到 404。缺少班级授权、作业上下文不符、题目隐藏或版本未开放的详情也返回 404。

`TEACHING_COMPARISON` 用于教师自写的教学参考。保存 `ACCEPTED_REFERENCE` 草稿后仍须有针对该版本代码的正式 AC 证据才可发布。AC 候选列表从同题正式作业获取，课后练习和自主练习排除。候选代码通过现有教师提交详情查阅。私有引用保存 `sourceSubmissionId`，服务器在每次保存时复核教师权限、同题、同作业和正式 AC，后续编辑继承来源。公开列表和详情仅包含教学字段。

## API

分页统一使用 `page` 和 `pageSize`，返回 `items, page, pageSize, total`。默认每页 20 条，上限 100。状态为 `DRAFT`、`PUBLISHED`、`WITHDRAWN`。

| 方法和路径 | 权限与响应 |
| --- | --- |
| `GET /api/assignments/{assignmentId}/solution-candidates?problemId=&page=&pageSize=` | 所管作业教师，返回分页 AC 摘要和 `publicationPermissionStatus: UNCONFIRMED` |
| `POST /api/solutions` | 教师创建草稿，提交 `problemId, assignmentId?` 和下述教学字段 |
| `PUT /api/solutions/{id}` | 所属教师追加草稿版本，提交 `expectedRevision` 和教学字段 |
| `GET /api/problems/{id}/solutions/manage?assignmentId=&page=&pageSize=` | 教师分页查看当前作用域内本人题解及其最新和发布版本 |
| `GET /api/solutions/{id}/revisions?revision=` | 所属教师查看指定版本或默认最新版本，以及版本历史 |
| `POST /api/solutions/{id}/publish` | 所属教师提交 `revision, availableFrom?`，枚举与作用域按上表校验 |
| `DELETE /api/solutions/{id}` | 所属教师撤回并保留版本历史 |
| `GET /api/problems/{id}/solutions?assignmentId=&strategy=&tag=&page=&pageSize=` | 学生查询可见版本。列表和总数共用作用域、时间、发布状态和筛选条件 |
| `GET /api/solutions/{id}?assignmentId=` | 学生读取 `summary, problemId, approach, language, referenceCode, teacherComment`。学生的写入和版本管理请求返回 403 |

写入使用平铺字段 `kind, title, strategy, approach, timeComplexity, spaceComplexity, language, referenceCode, teacherComment?, tags?, sourceSubmissionId?`。管理详情返回 `problemId, assignmentId, solution, content, revision, versions`。学生公开摘要含题解 ID、发布版本、标题、策略、两个复杂度表达式、类别、标签和 UTC 开放时间。来源编号、老师和学生身份、原始判题诊断只出现在各自具备权限的数据接口中。

## 待确认的产品规则

| 规则 | 当前处理 |
| --- | --- |
| 学生对来源代码的授权、撤销授权及留档方式 | 候选授权一律为待确认，含私有来源的版本发布返回 409 |
| 通过型题解的正式判题证据及教师重新判题流程 | 缺该版本代码的正式证据时发布返回 409 |
| 无截止作业开放、公开题复用于作业时的联动开放 | 作业范围发布返回 409，公开题独立题解从自主练习入口开放 |
| 管理员审核、撤回留存期限和学生投稿 | 继续由 A 确认。现有发布权归所属教师，撤回保留历史版本 |

表结构见 [数据库设计](database-design.md)，实测场景见 [用户故事和测试报告](test-report.md#优秀题解真实验收)。
