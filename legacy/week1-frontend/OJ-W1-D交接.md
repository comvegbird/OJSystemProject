---
project: IVAT OJ
iteration: W1
owner: D（UI 与学生端）
status: mock_complete_c_contract_confirmed_integration_pending
updated: 2026-12-02
---

# OJ W1 · D 学生端交接

## 1. 当前状态

- 已完成本地原型：`OJ学生端-W1.html`（同目录，单文件 HTML，无需构建）。
- 界面采用赛氪 OJ 浅色风格：浅灰背景、白色面板、青绿色强调。
- 已实现：题库搜索与难度筛选、题目详情与公开样例、Python 编辑与模拟提交、状态轮询、提交历史和源码详情。
- 已验证：同题先 `WA` 后 `AC`、提交编号不同、刷新后历史可查；覆盖空列表、空代码、评测服务异常。
- 原型不执行代码；模拟结果和历史仅保存在当前浏览器。未接真实登录或判题服务，未推送团队仓库，未完成团队联调验收。

## 2. 接洽顺序

| 顺序 | 负责人 | 要确认或交付的内容 |
|---|---|---|
| 1 | C · API 后端 | 冻结接口与本地开发账号已拿到；按交付包启动并联调，遇到实际响应与文档不一致再联系 C。 |
| 2 | A · 需求与验收 | 对齐共享组件和 W1 演示。由 A 在教师端录题，D 在学生端提交错解、再提交正解。 |
| 3 | F · 集成测试 | 在共享测试环境复测真实链路、编号唯一、刷新后结果可查，记录验收结果。 |

- B 的数据契约已获取，正常情况无需再找 B；数据字段与实际行为不一致时再核对。
- C 负责对接 E 的判题接口；若学生端状态映射与实际判题不一致，由 C 拉 E 一起确认。

## 3. C 的冻结接口（W1 v1.0）

依据：交付包 `oj-week1-c-ruile/docs/接口清单-第1周.md`、`请求响应样例-第1周.json`、`权限与状态约定-第1周.md`。联调以 C 为准，不再使用 B 建议的 `/api` 前缀和 `snake_case`。

- 本地 API：`http://127.0.0.1:8000`；团队部署地址由 F 提供。开发学生账号见 `oj-week1-c-ruile/backend/README.md`（`student1`、`student2`）。
- 响应包裹：`{ code, message, data }`，`code=0` 为成功。登录后使用 `Authorization: Bearer <JWT>`；遇登录失效提示重新登录。

| 功能 | 方法及路径 | 联调关注点 |
|---|---|---|
| 登录 / 当前用户 | `POST /auth/login` / `GET /me` | 登录传 `username`、`password`，使用 `data.token`，学生角色为 `student` |
| 题目列表 | `GET /problems?keyword=&difficulty=&page=&pageSize=` | 难度 `1–3`，仅公开题；列表没有通过率字段，不显示虚构统计 |
| 题目详情 | `GET /problems/{id}` | `timeLimitMs`、`memoryLimitKb`；公开样例为 `samples[].{caseNo,input,output,explanation}` |
| 提交代码 | `POST /submissions` | `{ problemId, code, language: "python" }`；UTF-8 ≤64 KiB；HTTP 201 返回 `{ id, status, createdAt }` |
| 结果轮询 | `GET /submissions/{id}` | `timeUsedMs`、`memoryKb`、公开 `sampleResults`；不依赖旧 Mock 的 `score` 或学生不可见的 `errorMessage` |
| 提交历史 | `GET /me/submissions?problemId=&page=&pageSize=` | 仅本人记录，最新在前；详情再取 `code` |

- 等待态：`QUEUED` / `RUNNING`，每 1–2 秒轮询。
- 判题终态：`AC` / `WA` / `TLE` / `MLE` / `RE`，停止轮询。`SYSTEM_ERROR` 也是终态，使用服务异常提示，不算学生答错。C 的 W1 规范没有 `CE` 和 `SYSTEM_ERROR`。
- D 只调用 C 的对外路由；E 的领题、回报与内部令牌不得进前端。C 提供的 `scripts/demo_week1.py` 用的是模拟判题回报，不能当作真实执行验收。

## 4. 联调与验收清单

- [x] 从交付包确认 C 的冻结接口和开发账号。
- [ ] 启动本地 C 服务，或向 F 获取共享测试地址。
- [ ] 按最终契约实现真实请求，替换现有 `createMockApi` 适配层，保持学生端页面与状态文案。
- [ ] A 在教师端新录一道题，D 从学生端打开题目并确认只展示公开样例。
- [ ] D 提交同题错解和正解，确认两条提交分别为 `WA`、`AC`，编号不同。
- [ ] 刷新页面，从历史查询两条提交及各自源码；F 在共享环境复验。

本地演示不依赖后端：打开 `#101 A + B 问题` → 填入错误示例并提交 → 填入正确示例并提交 → 刷新后打开提交历史。这只验证 Mock，不代替真实联调验收。

## 5. 可直接发给 F

> C 的 W1 冻结契约和本地开发账号已收到。我先用 C 的本地服务接学生端。请发共享测试 API 地址，并确认该环境是 E 真实判题还是模拟回报，便于分别记录验收结果。
