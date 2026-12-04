# db 目录说明

> 第 1 周数据库交付：迁移、种子、查询、数据测试。
> 目标库：MySQL 8.0.16+（实测 8.0.29）。

## 目录

```
db/
├── migrations/          # 结构迁移，Flyway 命名
│   └── V1__core_schema.sql
├── seed/                # 开发/演示种子
│   └── seed_dev.sql
├── queries/             # 查询与 DML 模板（给 C/E 复用）
│   ├── q01_login_lookup.sql
│   ├── q02_problem_list_student.sql
│   ├── q03_problem_detail_student.sql
│   ├── q04_problem_detail_teacher.sql
│   ├── q05_submission_history.sql
│   ├── q06_submission_detail.sql
│   ├── q07_problem_statistics.sql
│   ├── q08_judge_queue.sql
│   └── dml_judge_result_update.sql
└── tests/
    └── run_data_tests.py
```

## 迁移规范

1. 文件命名：`V<序号>__<说明>.sql`（注意是两个下划线），从 `V1` 开始，后续 `V2__class_assignment.sql`、`V3__mistake_solution.sql`、`V4__takedown.sql`。
2. 已合并的迁移**不修改**；修正结构用新版本迁移。
3. 每个迁移自包含：建表、索引、外键、CHECK、注释；不依赖另一个迁移文件里的临时对象。
4. 不在迁移里写 `DROP DATABASE`、`TRUNCATE`、业务数据。
5. 字符集固定 `utf8mb4` / `utf8mb4_0900_ai_ci`。
6. 执行顺序：`V1 → V2 → V3 → V4`；Flyway 用户把 `migrations/` 配为 `locations` 即可，种子单独放 `seed/`。

## 手工执行

```bash
# 建库
mysql -h 127.0.0.1 -P 3307 -u root \
  -e "CREATE DATABASE IF NOT EXISTS oj CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"

# 迁移（必须用 utf8mb4，否则中文注释/数据会乱码）
mysql -h 127.0.0.1 -P 3307 -u root --default-character-set=utf8mb4 oj \
  < db/migrations/V1__core_schema.sql

# 种子（仅空库）
mysql -h 127.0.0.1 -P 3307 -u root --default-character-set=utf8mb4 oj \
  < db/seed/seed_dev.sql
```

重置开发库请用 `scripts/reset_dev_db.ps1`，不要手工反复灌种子。

## 查询文件约定

- 每个文件开头写明用途、参数、调用方（C/E）、权限要求；
- 用 `SET @参数 = ...;` 方便手工执行；C 移植到代码时改成预编译占位符 `?`；
- 学生端查询必须带 `is_published = 1` / `is_sample = 1`；教师端用 q04，禁止复用 q03 再“补字段”；
- `q08` 的 `FOR UPDATE SKIP LOCKED` 必须在事务里执行，文件里的 `ROLLBACK` 只是为了让手工执行不留下锁；
- `dml_judge_result_update.sql` 的 `ROW_COUNT()` 必须检查，0 行表示重复/过期回报。

## 数据测试

```bash
# 默认连接配套便携版 MySQL（127.0.0.1:3307, root 空密码）
python -X utf8 db/tests/run_data_tests.py --report docs/05-数据测试报告.md

# 连团队 MySQL
python -X utf8 db/tests/run_data_tests.py \
  --mysql /path/to/mysql --host 127.0.0.1 --port 3306 --user root --password '***'
```

脚本每次会 `DROP/CREATE` 测试库 `oj_test`，再执行 V1 + 种子，然后跑 23 项用例。
测试失败会以非 0 退出码结束，可直接接入 CI。

## 第 1 周覆盖范围

- 表：`user`、`problem`、`tag`、`problem_tag`、`test_case`、`submission`；
- 约束：4 组唯一约束、6 个外键、16 个 CHECK；
- 查询：登录、学生题目列表/详情、教师题目详情、提交历史/详情、题目统计、判题队列、判题回报；
- 测试：23 项（约束、可见性、状态机、统计、登录、字符集）。

第 2~4 周的班级/作业、错题/诊断/题解、下架记录不在本目录，按周增量新增 `V2__` 起的迁移。
