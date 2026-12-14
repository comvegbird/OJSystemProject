# 题库真实导入与验收记录

日期：2026-12-14  
环境：VMware Ubuntu 24.04 虚拟机，Docker 29.1.3，Compose 2.40.3  
项目名：`ojcoursebank`，后端端口 `28188`

## 1. 部署

```bash
docker compose -p ojcoursebank \
  -f docker-compose.yml \
  -f deploy/compose.w3-mistakes.yml \
  -f deploy/compose.w3-mistakes-mock.yml \
  up -d --build --wait --scale judge-worker=4
```

结果：mysql、redis、mongodb、rabbitmq 健康，backend 健康，4 个 judge-worker 就绪，mock-model 就绪。

## 2. 题库导入

```bash
python3 -X utf8 deploy/course_bank/bootstrap.py --base http://127.0.0.1:28188 --demo
```

结果：

| 项 | 数值 |
|---|---:|
| 题目 | 120 |
| 用例 | 1797 |
| 演示课程 | 1 |
| 演示班级 | 2 |
| 演示学生 | 5 |
| 演示作业 | 2 |
| 真实判题提交 | 396 |

判题结果分布：

| 结论 | 数量 |
|---|---:|
| WA | 148 |
| RE | 120 |
| AC | 120 |
| CE | 4 |
| TLE | 4 |
| 合计 | 396 |

## 3. 知识点导入

```bash
python3 -X utf8 deploy/course_bank/import_knowledge.py \
  --base http://127.0.0.1:28188 --teacher teacher1 \
  --course "【演示】算法设计与分析" --apply
```

输出：`课程 2，知识点 35，新建 35，题目关联更新 120，未找到题目 0`。

## 4. 接口验收

```bash
python3 -X utf8 deploy/course_bank/verify_live.py \
  --base http://127.0.0.1:28188 --mode mock
```

结果：

```
PASS 18 student problem details, search, difficulty, tag and pagination
PASS private worker token: missing/default-token reads denied; new real AC #401
PASS 18 real AC submissions, 1797 per-case diagnostics and student redaction
PASS mistake deduplication/correction, teacher statistics, admin records and 10 comparisons
PASS quadratic solutions reached large hidden cases and received TLE
PASS mock AI analysis, recommendation, real practice AC and feedback #404
```

证据文件：`deploy/course_bank/generated/verification-mock.json`、`demo-evidence.json`。

## 5. 过程中发现并修复的问题

| 问题 | 修复 |
|---|---|
| `bootstrap.py` 硬编码 90 条演示提交，120 题时断言失败 | 改为 `3 * len(bank) + 36` |
| `import_knowledge.py` 请求缺少 `/api` 前缀 | `Api.base` 追加 `/api` |
| `/courses` 返回列表而非分页对象 | 兼容 dict/list 两种返回 |
| `edit_distance`、`lcs_length`、`bellman_ford_negative` 参考程序在大用例上超 3000ms | 时间限制调整为 15000ms，并同步数据库 |
| 参考程序文件带 UTF-8 BOM，判题报 CE | 去掉 BOM |
| 演示库最初没有教师题解对照数据 | 已为 5 道 SLOW 题各发布 2 条 TEACHING_COMPARISON，验收恢复 PASS |

## 6. 未覆盖

- 演示提交 396 条来自 120 题，尚未扩展到 P1 要求的 3000—5000 条
- 分类配比仍与 issue 目标有偏差


