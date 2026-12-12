# OJ 在线评测系统 · W2

> **实验分支提醒：当前 `rcf_w2` 分支用于提前实现和测试，不得合并到主分支。**
> 详见 [请勿合并-实验分支说明.md](请勿合并-实验分支说明.md)。

W2 将第一周 FastAPI 参考实现迁移为 Java Spring Boot Maven 工程，并接入 MySQL、Redis、MongoDB、RabbitMQ 与独立 Docker 判题 Worker。

## 目录

| 目录 | 内容 |
|---|---|
| `backend/` | Java 21 / Spring Boot 3 / MyBatis / Flyway 后端 |
| `judge-worker/` | Python + RabbitMQ + Docker SDK 独立判题 Worker |
| `frontend/student/` | 学生端页面 |
| `frontend/teacher/` | 教师课程、班级、录题、作业及学情工作区 |
| `frontend/admin/` | 管理员用户权限、判题诊断、课程分配工作区 |
| `frontend/shared/` | 前端共享脚本 |
| `deploy/` | W2 部署与验收材料 |
| `docs/W2/` | API、消息、缓存、文档库、Outbox 与实施路径 |
| `legacy/` | 第一周 Python / 数据层 / 部署归档，仅作迁移参考 |

## 一键启动

先将 `JUDGE_SERVICE_TOKEN` 设置为至少 32 字符的私有随机值，并由后端和 Worker 共用。旧的 `oj-dev-judge-token` 不再允许启动；升级已有环境时需要先替换私有 `.env` 中的旧值。可在 PowerShell 中为当前会话生成：

```powershell
$env:JUDGE_SERVICE_TOKEN = python -c "import secrets; print(secrets.token_urlsafe(48))"
```

为跨终端或重启复用，请将生成的值安全地保存在本机私有 `.env` 中，不要提交到版本库。然后启动：

```bash
docker compose up -d --build --wait
```

启动后：

- 学生端：<http://localhost:8080/ui/>
- 教师端：<http://localhost:8080/ui/teacher/>
- 管理员端：<http://localhost:8080/ui/admin/>
- 健康检查：<http://localhost:8080/api/health>
- 部署就绪检查：<http://localhost:8080/api/health/ready>
- RabbitMQ 管理台：<http://localhost:15672/>（`oj` / `ojpass`）

开发账号（密码均为 `123456`）：

| 角色 | 用户名 |
|---|---|
| 学生 | `student1` / `student2` |
| 教师 | `teacher1` |
| 管理员 | `admin` |

## 当前已打通

- Spring Boot Maven 工程与 Maven Wrapper
- MySQL Flyway 迁移及开发种子数据
- 登录、题目列表/详情、代码提交、提交查询
- Redis 状态缓存与提交限流
- RabbitMQ Outbox 发布与 Worker 消费
- Docker 隔离执行 Python 学生代码
- MySQL 正式结果、MongoDB 诊断报告持久化
- 学生端真实提交与状态轮询
- 真实 AC / WA 全链路验证
- 教师录题、章节作业发布、提交筛选及班级完成率
- 管理员账号与角色管理、全站提交审计及诊断
- 学生智能错题本、按需 AI 分析、授权题库推荐及真实练习反馈

三端功能、回归证据及验收边界见 [业务联调清单](docs/W2/business-integration.md) 和 [组员交接](docs/W2/business-handoff.md)。

## 本地构建

```bash
cd backend
./mvnw -s .mvn/settings.xml clean test
./mvnw -s .mvn/settings.xml clean package
```

Maven 使用阿里云镜像，避免 Maven Central 限流。

配置示例在 [.env.example](.env.example)。真实服务集成、部署重启和测试报告的复现方式见 [W2 部署指南](docs/W2/deployment-guide.md)。

学生智能错题本从 `/ui/#mistakes` 打开。模型密钥通过根目录私有 `.env` 的 `AI_API_KEY` 注入，准备好密钥后按测试报告启动隔离项目。 [W3 测试报告](docs/W2/ai-mistakes-test-report.md) · [开发交接](DEVELOPMENT_HANDOFF.md)

## 停止

```bash
docker compose down
```

需要重置数据时再执行 `docker compose down -v`。
