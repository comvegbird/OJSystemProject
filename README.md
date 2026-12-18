# OJ 在线评测系统 · W2

> 交付分支：`rcf_w2`（默认分支）。判题 Worker 为 Java 21 / Spring Boot / Maven，支持 Python、C、C++、Java 四种语言，学生代码在独立 Docker 容器中编译/执行，学生端内置代码提示与多语言高亮编辑。

W2 将第一周 FastAPI 参考实现迁移为 Java Spring Boot Maven 工程，并接入 MySQL、Redis、MongoDB、RabbitMQ 与独立 Docker 判题 Worker。

## 目录

| 目录 | 内容 |
|---|---|
| `backend/` | Java 21 / Spring Boot 3 / MyBatis / Flyway 后端 |
| `judge-worker/` | Java 21 + Spring Boot + RabbitMQ + Docker 独立判题 Worker，含多语言判题镜像 `judge-image/` |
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
- Docker 隔离编译/执行 Python、C、C++、Java 学生代码
- 学生端多语言切换、语法高亮、代码提示（Monaco 补全 + 片段面板）
- MySQL 正式结果、MongoDB 诊断报告持久化
- 学生端真实提交与状态轮询
- 真实 AC / WA 全链路验证
- 教师录题、章节作业发布、提交筛选及班级完成率
- 管理员账号与角色管理、全站提交审计及诊断
- 学生智能错题本、按需 AI 分析、授权题库推荐及真实练习反馈

三端功能、回归证据及验收边界见 [业务联调清单](docs/W2/business-integration.md) 和 [组员交接](docs/W2/business-handoff.md)。

## 班级教学与风云榜

- 管理员在「课程分配」里维护章节与知识点。教师通过「课程大纲」查看关联题目。原有教师维护接口仍供导入脚本使用。
- 教师在「我的班级」选择班级后布置作业。复用作业时可以选择同课程的其他班级，需要重新指定截止时间。教学首页能直接打开未完成名单。
- [学情分析](http://localhost:8080/ui/teacher/#analytics) 按当前班级名单计算完成率。每人每份作业在截止前正式通过全部题目计一次完成，补练不计入。逐题列出全班通过率、尝试者通过率和分语言的最优提交。
- 教师主动点击「生成 AI 讲评」后，系统会把标题、题面节选和汇总判定发送给配置的模型。讲评与智能错题本共用调用额度。讲评不发送学生代码，不能用来推断班级实际使用了哪些算法。
- 有截止时间的作业支持学生从正式通过的提交详情自愿投稿。教师精选后，作业截止才向本班匿名开放，学生可以撤回。教师私有引用不等于学生授权分享。
- [学生风云榜](http://localhost:8080/ui/#board) 与 [教师风云榜](http://localhost:8080/ui/teacher/#board) 共用数据。全校统计公开题，班级和课程还可统计相应作业。每个榜单按历史、近 7 天或近 30 天统计，按北京时间划分日期，题解开放后按审核通过的日期计入贡献榜。

在有种子数据的本机开发环境中，安装 Python Playwright 和 Chrome 后可执行桌面端只读检查。

```powershell
python -X utf8 deploy/verify-teaching-insights.py --smoke http://127.0.0.1:8080
```

以下写入测试使用单独的 Compose 项目和本地模拟模型，会在测试库中添加提交、调整测试作业截止时间并发布复用作业。请只在专用的测试库运行。

```powershell
docker compose -p ojinsightsqa -f docker-compose.yml -f deploy/compose.teaching-qa.yml -f deploy/compose.w3-mistakes-mock.yml up -d --build --wait backend
python -X utf8 deploy/verify-teaching-insights.py --mock-model --exercise
docker compose -p ojinsightsqa -f docker-compose.yml -f deploy/compose.teaching-qa.yml -f deploy/compose.w3-mistakes-mock.yml stop
```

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
