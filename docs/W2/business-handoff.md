# W2 三端业务交接

交付位于 `OJsystem-rcf_w2` 实验工作区的 `rcf_w2` 分支。教师、学生、管理员的主要入口分别为 `/ui/teacher/`、`/ui/` 和 `/ui/admin/`。本轮业务验证继续使用已通过安全及可靠性试验的单 Worker。 [功能矩阵](business-integration.md) · [最新验证和截图](test-report.md#三端补充复验) · [Issue #7 本地复核](acceptance-issue-7.md#三端补齐后的本地复核)

## 各成员交接

| 成员 | 交付接口与证据 | 后续验收职责 |
| --- | --- | --- |
| A | 教师发布、学生同题多解及班级截止规则已有浏览器验收 | 确认学生来源授权、无截止作业开放、公开题与作业的联动规则，组织现场复演和签核 |
| B | V5 题解、版本、标签、发布指针和来源外键，V4 → V5 已实测 | 提供脱敏历史库副本，和 F 核对归属、字段映射及备份回退 |
| C | 候选筛选、来源私有校验、版本冲突、发布撤回、权限与 W1 密码回归 | 约定通过型证据和授权机制，确认 W1 归档扩展兼容范围 |
| D | 教师参考库管理和学生同题多解页面，真实浏览器证据 | 按 Issue #4 复核通过型题解在未来有正式证据后的显示，以及后续错题功能 |
| E | 两条真实提交与公开诊断、知识点及推荐候选 | 同 A/F 确认失败资格、模型部署和数据留存，定案后接入 AI 服务 |
| F | Chrome 权限与版本脚本、重启持久化、Maven 定向迁移回归 | 在原生 Linux 复验判题架构，在目标环境组织全员复演 |

## 题解参考库复现

回环端口为 28187。使用项目专用 MySQL 数据卷，脚本会创建专用业务数据并等待作业真实截止。需要本机 Chrome 和 Python Playwright。日志和截图的实际目录见 [验收报告](test-report.md#优秀题解真实验收)。

```powershell
$env:COMPOSE_ENV_FILES = '.env.example'
$env:PYTHONUTF8 = '1'
$compose = @('-p','ojw2referencereplay','-f','docker-compose.yml','-f','deploy/compose.w2-reliability.yml','-f','deploy/compose.w2-reference.yml')
docker compose @compose up -d --build --wait
if ($LASTEXITCODE -ne 0) { throw 'Compose failed' }
python -u deploy/verify-w2-reference-solutions.py --output backend/target/reference-chrome
if ($LASTEXITCODE -ne 0) { throw 'Chrome acceptance failed' }
docker compose @compose stop backend
docker compose @compose restart mysql
docker compose @compose up -d --no-build --wait
if ($LASTEXITCODE -ne 0) { throw 'Compose restart failed' }
python -u deploy/verify-w2-reference-solutions.py --verify-restart backend/target/reference-chrome/business-ids.json --output backend/target/reference-restarted
if ($LASTEXITCODE -ne 0) { throw 'Restart acceptance failed' }
python deploy/verify-w2-ai-contract.py backend/target/reference-chrome/ai-input-from-real-submission.json
```

AI 契约脚本需要 Python 的 `jsonschema`。重复执行时使用新的截图目录。当前 `ojw2reference1206` 项目占用相同端口，复现前可停止该项目的后端，保留数据卷与原始证据。Maven 定向验证复用 [Stage 6 配置](deployment-guide.md)，在专用测试库中选择 `RealStackIT#mysqlMigrationUpgradeAndTransactionalRollback`。测试与业务并行时给测试实例分配独立 Redis 逻辑库。

## 复现命令

在实验工作区根目录运行。浏览器脚本使用仓库开发账号、Playwright Python 和可运行的 Chrome。测试脚本创建专用账号、题目、班级和作业，连接隔离项目的回环端口 28080。

```powershell
$env:COMPOSE_PROJECT_NAME = 'ojw2business-replay'
docker compose -f docker-compose.yml -f deploy/compose.w2-reliability.yml up -d --build --scale judge-worker=1 --wait
python -u deploy/verify-w2-workspaces.py --output backend/target/w2-workspace-browser
docker compose -f docker-compose.yml -f deploy/compose.w2-reliability.yml down
```

`--output` 指向新目录；重复执行时换一个目录名。同一套旧判题的 Maven 回归走 [Stage 6 指南](deployment-guide.md)。可用同一业务环境执行正常学生回归，将 `OJ_BROWSER_BASE` 设为 `http://127.0.0.1:28080`，`OJ_BROWSER_EVIDENCE` 设为截图目录，再运行 `python deploy/verify-w2-stage5.py normal`。该脚本默认使用已安装的 Playwright Chromium。

复验分别覆盖作业 #8、截止后练习 #13，以及同一公开题的自主 WA #14 与 AC #15。按提交编号对照判题、数据库和界面证据。 [Chrome 日志](evidence/business-recheck-2026-12-06/chrome.log) · [数据库记录](evidence/business-recheck-2026-12-06/runtime.log)

验证 AI 草案时，在 Python 环境安装 `jsonschema`，将下方参数换成 Chrome 脚本生成的聚合文件。

```powershell
python deploy/verify-w2-ai-contract.py docs/W2/evidence/business-recheck-2026-12-06/chrome/ai-input-from-real-submission.json
```

## 数据接口交接

- 教学和管理路由、字段、排序和角色差异见 [API 契约](api-contract.md) 和 [W1 API 变更](api-changelog.md)。
- 数据保留、V4 与授课归属见 [数据库设计](database-design.md)。已有提交的题目要采用新题版本才能改变测试配置。
- [题解参考库](reference-solutions-design.md)规定教师筛选和自写发布、同题多解、固定发布版本和学生只读。含学生提交引用的版本保持私有，发布授权流程待确认。
- AI 草案包括模型输入、输出白名单和后端推荐授权。请求模型前需确认出站、脱敏及留存条件。 [AI 错题契约](ai-error-input-design.md) · [真实输入样本](evidence/business-recheck-2026-12-06/chrome/ai-input-from-real-submission.json)
