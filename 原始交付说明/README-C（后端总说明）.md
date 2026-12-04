# OJ 在线评测系统 · C（API 与业务服务）第 1 周

本分支从零新建，仅包含本作业的交付：**提交与判题**。
第 2–4 周（班级作业、错题与题解、账号管理与下架）尚未实现，接口文档会按周增量更新。

## 目录

```
仓库根目录/
├─ backend/                       # FastAPI 服务与测试
│  ├─ app/                        # 路由、模型、鉴权、种子数据
│  ├─ tests/                      # 第 1 周 pytest（19 项，全部通过）
│  ├─ scripts/demo_week1.py       # WA→AC 全链路演示（模拟 E 回报）
│  └─ README.md                   # 启动、配置、E 协议
├─ docs/
│  ├─ 接口清单-第1周.md            # 路径/字段/错误码/状态枚举
│  ├─ 请求响应样例-第1周.json      # 真实响应，可直接给 D 当 mock
│  └─ 权限与状态约定-第1周.md      # 权限矩阵、状态机、隐藏测试保护
└─ C-API与业务服务-四周任务拆解.md  # 原始任务书
```

## 快速开始

```bash
cd backend
python -m pip install -r requirements.txt
python -m app.seed --reset
python -m uvicorn app.main:app --reload --port 8000
```

Swagger：<http://127.0.0.1:8000/docs>。开发账号 `student1` / `student2` / `teacher1` / `admin`，密码均为 `123456`。

另开终端跑验收演示：

```bash
cd backend
python scripts/demo_week1.py
```

输出覆盖：教师录题 → 学生 WA → 学生 AC → 重复/乱序回报 → 他人猜 ID 被拒 → 本人历史提交。

## 第 1 周验收对照

| 任务书通过条件 | 实现 |
| --- | --- |
| 教师录入一道题 | `POST /problems`（201，返回题目编号） |
| 学生先交错误代码、再交正确代码，两次各有编号 | `POST /submissions` 两次均返回不同 `id` |
| 可查 WA / AC | `GET /submissions/{id}`；E 回报后状态为 WA/AC |
| 刷新后结果仍在 | 结果落 SQLite，重新查询仍在 |
| 隐藏测试不下发 | 学生题目详情无内容、提交详情只有样例结果、`errorMessage` 恒 null |
| 回报幂等、乱序收敛 | 终态首次写入，重复 `duplicate=true`，晚到忽略 |

## 重要声明

- 演示脚本的 WA/AC 是**模拟 E 的回报**，没有真实执行学生代码；接入 E 后由 E 调用同一回调接口。
- `docs/请求响应样例-第1周.json` 除 token 占位符外均为真实运行结果，D 可直接使用。
- 第 1 周只支持 Python、公开题；`assignmentId`、班级可见、错题/题解/账号管理按下周任务开放。

## 验证

```bash
cd backend
python -m pytest -q
```
