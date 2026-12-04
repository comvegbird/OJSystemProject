# OJ 在线评测系统 · B 数据层交付包（第 1 周）

《OJ 在线评测系统》六人分工中 **B（数据库与数据逻辑）** 的第 1 周交付物。
对应分工表：

- 持续产物：实体关系图、迁移脚本、示例数据、唯一约束及数据测试；
- 第 1 周任务：建用户、题目、测试点、提交表，准备角色账号和题目；
- 协作责任：把表结构及查询结果示例交给 C、D，查询统计先落第一批。

本周交付 **6 张表、1 份迁移、1 份种子、8 个查询 + 1 个判题回报模板、23 项真实数据测试**。
测试在 MySQL 8.0.29 上实际执行，**23/23 通过**，报告见
[`docs/05-数据测试报告.md`](docs/05-数据测试报告.md)。

![ER 图](docs/er-v1.png)

## 快速开始

环境要求：Windows 10/11，PowerShell 5.1+，Python 3.9+（仅测试脚本使用）。
不需要预装 MySQL，脚本会下载便携版到 `%USERPROFILE%\.oj-mysql`，不写注册表、不装服务。

```powershell
# 1. 安装并启动便携版 MySQL 8.0.29（首次约 214MB，重复执行会跳过）
powershell -ExecutionPolicy Bypass -File scripts/install_mysql.ps1

# 2. 重建开发库 oj，执行 V1 迁移 + 种子数据
powershell -ExecutionPolicy Bypass -File scripts/reset_dev_db.ps1

# 3. 重建测试库 oj_test，跑 23 项数据测试并生成报告
powershell -ExecutionPolicy Bypass -File scripts/run_data_tests.ps1
```

连接信息（仅本地开发）：

| 项 | 值 |
|---|---|
| 地址 | `127.0.0.1:3307` |
| 管理账号 | `root`，空密码 |
| 应用账号 | `oj_app` / `oj_dev_pw_2026` |
| 开发库 | `oj` |
| 测试库 | `oj_test`（每次测试重建） |
| 字符集 | `utf8mb4` / `utf8mb4_0900_ai_ci` |

> 种子账号统一开发密码 `123456`（BCrypt）。仅用于课程演示，不要用于任何真实环境。

## 交付物索引

| 交付物 | 位置 | 说明 |
|---|---|---|
| W1 交付说明 | [`docs/00-W1交付说明-B.md`](docs/00-W1交付说明-B.md) | 先看这份：完成了什么、验收怎么过、还差什么 |
| ER 图与表设计 | [`docs/01-ER图与表设计-v1.md`](docs/01-ER图与表设计-v1.md) | PNG/SVG/Mermaid 三种形态 |
| 数据字典 | [`docs/02-数据字典-v1.md`](docs/02-数据字典-v1.md) | 6 张表逐字段说明，C/D 查字段用 |
| 数据契约（给 C、D） | [`docs/03-数据契约-C&D-v1.md`](docs/03-数据契约-C&D-v1.md) | 状态码、权限、查询结果 JSON 示例 |
| 唯一约束与数据规则 | [`docs/04-唯一约束与数据规则.md`](docs/04-唯一约束与数据规则.md) | 为什么这些列唯一、状态机怎么推进 |
| 数据测试报告 | [`docs/05-数据测试报告.md`](docs/05-数据测试报告.md) | 23 项用例与真实执行证据 |
| 种子数据说明 | [`docs/06-种子数据说明.md`](docs/06-种子数据说明.md) | 账号、题目、提交编号与重置方式 |
| 迁移脚本 | [`db/migrations/V1__core_schema.sql`](db/migrations/V1__core_schema.sql) | 6 张表、索引、FK、CHECK |
| 种子数据 | [`db/seed/seed_dev.sql`](db/seed/seed_dev.sql) | 6 账号 / 4 题 / 18 测试点 / 5 提交 |
| 查询示例 | [`db/queries/`](db/queries) | 登录、题目列表/详情、提交历史/详情、统计、判题队列 |
| 数据测试 | [`db/tests/run_data_tests.py`](db/tests/run_data_tests.py) | 可重复执行，生成 Markdown 报告 |
| 环境脚本 | [`scripts/`](scripts) | 安装/启动/停止 MySQL、重置库、跑测试、渲染 ER 图 |

## 第 1 周范围

已完成：

- 账号、题目、测试点、提交四张主表；知识点标签两张从表（第 3 周“同标签推荐”要用，提前建好）；
- 三种角色账号（管理员 1、教师 2、学生 3）与 3 道已发布题、1 道草稿题；
- 每题 2 个样例 + 3~4 个隐藏测试点；
- 提交编号即自增主键，WA/AC/TLE/CE 种子记录可支撑“学生先错后对”的演示；
- 提交状态机与终态保护：重复、乱序、迟到的判题回报不会覆盖已出的结果；
- 学生端查询只返回已发布题目与样例测试点，隐藏测试点不下发；
- 题目统计查询（提交数、AC 数、AC 人数、AC 率）与判题队列选取。

本周不做（按分工表留到后续）：

| 周次 | B 的后续交付 | 本周已做的准备 |
|---|---|---|
| 第 2 周 | 班级、成员、作业、作业题关系；完成率查询 | `user.id`、`problem.id` 稳定；提交表保留 `user_id/problem_id` |
| 第 3 周 | 错题、诊断、题解表；错题聚合、去重、同标签查询 | 标签表已建；提交按 `id` 单调，可作为“提交顺序”；WA/TLE 等终态可筛选 |
| 第 4 周 | 下架处理记录；旧数据升级验证；备份恢复样例 | 迁移脚本从 V1 起可增量追加；种子数据可重建 |

## 给 C、D 的交接方式

1. C 先读 [`docs/03-数据契约-C&D-v1.md`](docs/03-数据契约-C&D-v1.md) 的字段、状态码和权限矩阵；
2. C 写接口时直接复用 `db/queries/` 下的 8 个查询，参数从 `@变量` 换成预编译占位符；
3. D 用文档里的 JSON 示例开发页面，等待/失败/空列表状态按状态码表处理；
4. 三方用种子数据里的同一条故事对齐：学生 4（小林）在题目 101 上先 WA（提交 1001）后 AC（提交 1002）。

## 换用团队统一 MySQL

若团队已有 MySQL 8.0.16+，跳过安装脚本，直接：

```bash
mysql -h <host> -P <port> -u <user> -p -e "CREATE DATABASE oj CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"
mysql -h <host> -P <port> -u <user> -p --default-character-set=utf8mb4 oj < db/migrations/V1__core_schema.sql
mysql -h <host> -P <port> -u <user> -p --default-character-set=utf8mb4 oj < db/seed/seed_dev.sql
```

测试脚本用参数连接：

```bash
python db/tests/run_data_tests.py --mysql /path/to/mysql --host 127.0.0.1 --port 3306 --user root --password '***'
```

## 约定与限制

- 迁移脚本按 Flyway 命名（`V1__core_schema.sql`），后续增量从 `V2__` 开始，禁止改已合并的 V1；
- 目标库 MySQL 8.0.16+（CHECK 约束从此版本起生效）；
- `seed_dev.sql` 只用于空库，重复执行会主键冲突；重置请用 `reset_dev_db.ps1`；
- 所有时间字段为 `DATETIME(3)`，建议团队统一按东八区处理，接口输出 ISO 8601；
- 密码哈希使用 BCrypt（`$2b$10$`），C 的登录实现需使用兼容 BCrypt 的校验器。
