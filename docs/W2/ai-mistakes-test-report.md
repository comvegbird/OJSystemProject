# W3 AI 错题本测试报告

2026-12-06 在 Windows 11 的 Docker Desktop Linux 容器及本机 Google Chrome 158.0.8127.108 中完成两轮验收。`ojw3mistakesfinal` 走本地 HTTP 模拟模型，`ojw3mistakesreal` 走真实 DeepSeek。两轮均使用独立数据卷、已有种子题和开发账号 `student1`、`student2`。Chrome、后端、MySQL、MongoDB、Redis、RabbitMQ 和 Python Docker Worker 均实际运行。 [模拟项目日志](evidence/ai-mistakes-2026-12-06/mock-final/chrome.log) · [真实项目日志](evidence/ai-mistakes-2026-12-06/deepseek/chrome.log)

## 判题与浏览器

| 场景 | 验证结果 |
| --- | --- |
| WA 自动收集 | `A+B Problem` 提交 #1 为真实 WA。错题显示待订正，可按 WA 和知识点筛选，TLE 筛选为空。首次提交后分析为 NOT_REQUESTED。 |
| AC 订正及代码对照 | 同题提交 #2 为真实 AC，错题变为已订正，并排显示两份本人代码。后续提交 #4、#5 的真实 WA 重新打开错题，提交 #6 的真实 AC 再次订正。 |
| 分析、格式及重复利用 | 学生主动点击后生成模拟分析报告。重复 POST 返回同一个 `readyAt`，审计仅有一条成功调用。模拟模型返回未授权候选别名时服务拒绝报告。 |
| 真实推荐练习与撤权 | 推荐种子题 #2，从报告打开后提交 #3 获得真实 AC。报告显示该次反馈。将题目改为隐藏后，缓存报告立即移除推荐。恢复公开后报告重新显示。 |
| 账号隔离 | 另一学生查询第一位学生的错题详情得到 404，读写他人分析得到 403，教师读取学生分析得到 403。 |
| AI 异常及恢复入口 | 模拟服务返回两次 503（一次重试）后状态为 UNAVAILABLE。正常 OJ 随后完成真实 AC，页面显示重试分析入口。 |
| 重启持久化 | 停止后端、重启同一项目 MySQL 并重新启动后端。重新登录回读错题、缓存报告和推荐练习 #3 的 AC。 |

证据包括 [错题列表](evidence/ai-mistakes-2026-12-06/mock-final/01-mistakes.png)、[模拟分析报告和推荐](evidence/ai-mistakes-2026-12-06/mock-final/02-analysis-and-recommendation.png)、[真实练习反馈](evidence/ai-mistakes-2026-12-06/mock-final/03-practice-feedback.png)、[重启后截图](evidence/ai-mistakes-2026-12-06/mock-final/04-after-restart.png) 和 [AI 异常截图](evidence/ai-mistakes-2026-12-06/mock-final/05-analysis-unavailable.png)。 [重启验收日志](evidence/ai-mistakes-2026-12-06/mock-final/restart.log)

## 真实 DeepSeek 验收

1. Chrome 通过真实 Worker 观测 `A+B Problem` 的提交 #1 为 WA，错题为待订正，且分析仍为 NOT_REQUESTED。同题提交 #2 实际获得 AC，错题变为已订正。 [错题列表截图](evidence/ai-mistakes-2026-12-06/deepseek/01-mistakes.png)
2. 主动点击 AI 分析后，`deepseek-flash` 的输出通过 v1 Schema、证据和候选引用校验。报告指出代码固定输出 0 并给出公开样例验证建议。重复 POST 返回相同 `readyAt`，实库只有一条调用。 [真实报告截图](evidence/ai-mistakes-2026-12-06/deepseek/02-analysis-and-recommendation.png) · [校验后的 API 报告](evidence/ai-mistakes-2026-12-06/deepseek/validated-analysis.json)
3. 推荐指向题库中的公开题 #2「判断奇数」。学生从报告打开题面并提交，真实判题 #3 为 AC，报告展示反馈。教师将题目临时隐藏后，报告立即移除推荐，恢复公开后可再次查看。 [练习反馈截图](evidence/ai-mistakes-2026-12-06/deepseek/03-practice-feedback.png)
4. 报告生成后，其他学生读错题返回 404，读取及重新发起其分析返回 403。 [已生成报告的越权测试](evidence/ai-mistakes-2026-12-06/deepseek/authorization-after-ready.log)
5. MySQL 重启，后端重建并关闭 AI、移除运行中容器的密钥后，学生仍可读到原报告和推荐练习的 AC，随后提交 #4 获得真实 AC。调用次数仍为 1。 [重启后截图](evidence/ai-mistakes-2026-12-06/deepseek/04-after-restart.png) · [重启和正式判题日志](evidence/ai-mistakes-2026-12-06/deepseek/restart.log)

## Maven

Java 21 Maven 回归通过 13 项单元与 Web 层测试，其中 AI 契约和模拟 HTTP 客户端覆盖 5 项。本次定向 MySQL 集成测试验证 Flyway V1 → V4 → V5 → V6、保留升级前 WA 和 AC，以及回滚提交、判题任务和 Outbox。测试用独立数据库。 [Maven 日志](evidence/ai-mistakes-2026-12-06/maven-verify.log)

## 模型用量与费用

| 模型服务 | 尝试 | 已上报输入 Token | 已上报输出 Token | 费用 |
| --- | ---: | ---: | ---: | --- |
| 本地模拟 `mock-mistakes-v1` | 4 | 620 | 190 | ¥0。数字来自测试夹具。两次模拟 503 无 Token 用量。 |
| DeepSeek `deepseek-flash` | 1 | 515 | 232 | 估算 ¥0.001443。输入缓存命中 0 Token。 |

真实验收把调用额度临时设为 2，实际只请求 1 次且无重试，HTTP 耗时 1,438 ms。2026-12-06 周日按中国区空闲定价估算，`(515 × ¥1 + 232 × ¥4) ÷ 1,000,000 = ¥0.001443`。日志中的 `estimated_usd=0.000432900` 按美元峰值单价记录，用于保守预算估算。人民币实际扣款以账号账单为准。 [真实调用日志](evidence/ai-mistakes-2026-12-06/deepseek/model-calls.log) · [持久化用量](evidence/ai-mistakes-2026-12-06/deepseek/mysql-audit.tsv) · [费用统计 JSON](evidence/ai-mistakes-2026-12-06/deepseek/usage-estimate.json) · [DeepSeek 人民币定价](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)

模拟调用分别为 1 次成功、1 次候选引用校验拒绝、2 次 HTTP 503。模拟项目的真实调用计数为 0，真实项目的模拟调用计数为 0。 [模拟调用日志](evidence/ai-mistakes-2026-12-06/mock-final/model-calls.log) · [模拟预算审计](evidence/ai-mistakes-2026-12-06/mock-final/mysql-audit.tsv) · [开发预算测算](ai-mistakes.md#模型服务及成本)

## 复现

在 `OJsystem-rcf_w2` 根目录运行 PowerShell。Chrome 由本机安装，Python 安装 Playwright。每次完整复现选择新项目名和可用回环端口。测试会给种子题添加关联知识点，并短暂变更推荐题可见性，仅对专用测试项目执行。

```powershell
$env:PYTHONUTF8 = '1'
$env:OJ_MISTAKES_PORT = '28200'
$base = "http://127.0.0.1:$env:OJ_MISTAKES_PORT"
$stack = @('--env-file','.env.example','-p','ojw3mistakes-replay',
    '-f','docker-compose.yml','-f','deploy/compose.w3-mistakes.yml','-f','deploy/compose.w3-mistakes-mock.yml')
$out = 'backend/target/ai-mock-replay'
docker compose @stack up -d --build --wait
if ($LASTEXITCODE -ne 0) { throw 'Compose startup failed' }
python -u deploy/verify-w3-mistakes.py --mode mock --base $base --output $out
if ($LASTEXITCODE -ne 0) { throw 'Chrome verification failed' }
docker compose @stack stop backend
docker compose @stack restart mysql
docker compose @stack up -d --no-build --wait
if ($LASTEXITCODE -ne 0) { throw 'Compose restart failed' }
python -u deploy/verify-w3-mistakes.py --mode mock --base $base --output $out --verify-restart "$out/business-ids.json"
if ($LASTEXITCODE -ne 0) { throw 'Post-restart verification failed' }
docker compose @stack logs --no-color backend | Select-String 'AI_MODEL_CALL'
```

常规 Maven 测试在 Java 21 下从 `backend` 运行 `.\mvnw.cmd -B -ntp -s .mvn/settings.xml test`。定向集成测试复用 Stage 6 配置，在测试容器内运行 `mvn -B -ntp -s .mvn/settings.xml -Pintegration "-Dit.test=RealStackIT#mysqlMigrationUpgradeAndTransactionalRollback" verify`。该测试使用 `oj_w2_test` 和 `oj_w2_migration_test`，并会清空后者重建迁移基线。 [Stage 6 部署配置](deployment-guide.md)

### 真实 DeepSeek

在工作树根目录私有 `.env` 设置 `AI_API_KEY`，保留 `AI_ENABLED=true`、`AI_PROVIDER=deepseek`、`AI_MODEL=deepseek-flash` 和 `AI_CALL_LIMIT=10`。用两道种子题和明确授权的开发测试代码完成一次正向复验。重复请求用于验证缓存。错误注入采用上面的模拟环境。

```powershell
$env:PYTHONUTF8 = '1'
$env:OJ_MISTAKES_PORT = '28201'
$env:AI_ENABLED = 'true'
$env:AI_CALL_LIMIT = '2'
$base = "http://127.0.0.1:$env:OJ_MISTAKES_PORT"
$compose = @('-p','ojw3mistakes-real','-f','docker-compose.yml','-f','deploy/compose.w3-mistakes.yml')
$stack = @('--env-file','.env') + $compose
$out = 'backend/target/ai-deepseek-acceptance'
docker compose @stack up -d --build --wait
if ($LASTEXITCODE -ne 0) { throw 'Compose startup failed' }
python -u deploy/verify-w3-mistakes.py --mode deepseek --base $base --output $out
if ($LASTEXITCODE -ne 0) { throw 'DeepSeek acceptance failed' }
docker compose @stack logs --no-color backend | Select-String 'AI_MODEL_CALL.*scope=real' |
    Set-Content -Encoding utf8 "$out/deepseek-calls.log"
$sql = "SELECT scope, model, COUNT(*) AS calls, SUM(input_tokens), SUM(output_tokens), SUM(estimated_usd) FROM ai_model_call WHERE scope='real' GROUP BY scope, model;"
$sql | docker compose @stack exec -T mysql sh -c 'export MYSQL_PWD="$MYSQL_PASSWORD"; mysql -B -u "$MYSQL_USER" "$MYSQL_DATABASE"' |
    Set-Content -Encoding utf8 "$out/deepseek-usage.tsv"
docker compose @stack stop backend
docker compose @stack restart mysql
$env:AI_ENABLED = 'false'
$override = "$out/ai-disabled.env"
Set-Content -LiteralPath $override -Value 'AI_API_KEY=' -Encoding ascii
$offline = @('--env-file','.env','--env-file',$override) + $compose
docker compose @offline up -d --no-build --wait
if ($LASTEXITCODE -ne 0) { throw 'Restart failed' }
python -u deploy/verify-w3-mistakes.py --mode deepseek --base $base --output $out --verify-restart "$out/business-ids.json" --expect-ai-disabled
if ($LASTEXITCODE -ne 0) { throw 'DeepSeek post-restart verification failed' }
```
