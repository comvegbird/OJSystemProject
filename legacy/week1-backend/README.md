# OJ API 与业务服务（C · 第 1 周）

第 1 周交付范围：**登录鉴权、教师录题、学生提交、本人结果查询、接 E 的评测结果回报**。
技术栈：Python 3.11+ / FastAPI / SQLAlchemy / SQLite（可用 `DATABASE_URL` 换成 MySQL/PostgreSQL）/ JWT。

接口清单、请求响应样例、权限与状态约定见上一级 `docs/` 目录：

- `docs/接口清单-第1周.md`
- `docs/请求响应样例-第1周.json`
- `docs/权限与状态约定-第1周.md`

## 1. 启动

```bash
cd backend
python -m pip install -r requirements.txt
python -m app.seed --reset          # 建表 + 开发账号 + 两道示例题
python -m uvicorn app.main:app --reload --port 8000
```

- Swagger：<http://127.0.0.1:8000/docs>
- 健康检查：暂无（第 4 周与 F 一起补 `/health`）

开发账号（密码均为 `123456`）：

| 角色 | 用户名 | 姓名 |
| --- | --- | --- |
| 学生 | `student1` | 小林 |
| 学生 | `student2` | 小周 |
| 教师 | `teacher1` | 李老师 |
| 管理员 | `admin` | 系统管理员 |

`--reset` 会删表重建，仅限本地开发。

## 2. 跑通第 1 周演示

保持 API 运行，另开终端：

```bash
cd backend
python scripts/demo_week1.py
```

脚本会依次完成：教师录题 → 学生提交错误代码 → 模拟 E 领题并回报 WA → 学生提交正确代码 → 回报 AC →
重复回报验证幂等 → 乱序回报验证终态不回退 → 另一学生猜 ID 访问被拒 → 本人历史提交。

> **模拟声明**：脚本通过内部回报接口直接给出 WA/AC，**没有真实执行学生代码**，用于 E 的判题服务未接通时跑通全链路。
> 周报与演示时必须标注“模拟回报”。接入 E 后改用 E 的判题结果调用同一回报接口。

## 3. 运行测试

```bash
cd backend
python -m pytest -q
```

覆盖：登录/停用账号、角色权限、录题与隐藏测试不下发、提交与查询、他人提交 403、
回报幂等/乱序/非法样例编号、领题接口、参数错误信封、结果持久化。

## 4. 与 E 的判题协议（第 1 周冻结）

认证：请求头 `X-Judge-Token: $JUDGE_SERVICE_TOKEN`，默认 `oj-dev-judge-token`，部署必须改。

### 4.1 领题（可选，推荐）

```bash
curl -X POST http://127.0.0.1:8000/internal/judge/tasks/claim \
  -H "X-Judge-Token: oj-dev-judge-token" \
  -H "Content-Type: application/json" \
  -d '{"limit": 2}'
```

原子地把 `QUEUED` 置为 `RUNNING`，返回代码、语言、时限/内存与全部测试点（含 `isHidden`）。
E 也可以不领题，直接按提交编号回报；此时提交会从 `QUEUED` 直接进入终态。
并发领取时可能少于 `limit`（下一次轮询即可补领），但同一提交不会被重复发放。

> 运行注意：第 1 周的 `claim` 没有租约/自动重领。E 领取后若进程崩溃，提交会停在 `RUNNING`；
> E 重启后应把未完成任务以 `SYSTEM_ERROR` 回报（或由 E 自行持久化任务），第 4 周如需要再加租约机制。

### 4.2 回报

```bash
curl -X POST http://127.0.0.1:8000/internal/judge/callback \
  -H "X-Judge-Token: oj-dev-judge-token" \
  -H "Content-Type: application/json" \
  -d '{
    "submissionId": 1,
    "status": "WA",
    "timeUsedMs": 18,
    "memoryKb": 4096,
    "sampleResults": [
      {"caseNo": 1, "passed": true, "timeUsedMs": 5},
      {"caseNo": 2, "passed": false, "timeUsedMs": 6}
    ]
  }'
```

- `status` 只接受 `RUNNING` / `AC` / `WA` / `TLE` / `MLE` / `RE` / `SYSTEM_ERROR`。
- `sampleResults` **只允许样例点编号**（`isHidden=false` 的 `caseNo`）；提交隐藏点编号会 400，防止隐藏信息落库后外泄。
- 重复同状态回报返回 `accepted=true, duplicate=true`，不重复写入。
- 终态只认第一次：晚到/乱序的不同终态返回 `accepted=false, ignoredReason="already_finished"`，HTTP 仍为 200。
- 第 3 周会在此回调里接错题聚合与异步诊断；终态检查已保证重复回报不会重复触发。

## 5. 配置项

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///backend/oj.db` | 数据库连接串 |
| `JWT_SECRET` | 开发默认值 | 生产必须替换为 32 字节以上随机串 |
| `ACCESS_TOKEN_MINUTES` | `480` | 登录有效期（分钟） |
| `JUDGE_SERVICE_TOKEN` | `oj-dev-judge-token` | E 的内部令牌 |
| `COURSE_LANGUAGE` | `python` | 首版唯一课程语言 |
| `MAX_CODE_BYTES` | `65536` | 单次代码上限 |
| `PASSWORD_HASH_ITERATIONS` | `120000` | PBKDF2 迭代次数；测试可调低 |
| `CORS_ORIGINS` | `*` | D 的联调来源，逗号分隔 |

## 6. 本周边界（未实现，勿在联调时使用）

- `POST /submissions` 的 `assignmentId`：第 2 周启用，本周传了会返回 400。
- 班级可见题目（`visibility=class`）：非出题教师/管理员访问一律 404，第 2 周按班级成员放行。
- 错题、AI 诊断、题解、账号管理、下架：第 3/4 周。
- 真实代码执行与判题：E 负责，本服务只存结果并对外查询。

## 7. 表结构说明

`app/models.py` 是为跑通第 1 周提供的**参考实现**（`app_user` / `problem` / `test_case` / `submission`）。
正式表结构与迁移脚本以 B 为准；接口层只依赖字段语义，换库时同步 `DATABASE_URL` 与模型映射即可。
`submission.assignment_id` / `is_practice` 已预留但本周不写入业务值。

## 8. 安全注意

- 学生响应不包含隐藏测试内容；题目详情里的 `hiddenTestCaseCount` 对学生恒为 `null`，仅出题教师/管理员可见数量。
- E 的原始 `errorMessage` 只在管理员查询提交时返回，学生侧恒为 `null`。
- 日志不打印密码、JWT、隐藏测试内容；`/internal/*` 必须带内部令牌。
- 登录失败不区分“用户不存在”和“密码错误”，统一 401 `40102`。
