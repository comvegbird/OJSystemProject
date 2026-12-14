# 题库导入与回滚说明

本文针对 `deploy/course_bank/bootstrap.py` 的题库导入流程。脚本本身幂等：重复执行不会重复建题，也不会覆盖已有提交与订正记录。

## 导入前

1. 确认目标环境的后端已更新到本次版本（隐藏用例上限 500000 字符）。
2. 准备教师与管理员账号，密码通过环境变量传入，不写进命令行历史：

```powershell
$env:OJ_TEACHER_PASSWORD = '<教师密码>'
$env:OJ_ADMIN_PASSWORD = '<管理员密码>'
```

3. 先备份数据库与文件存储：

```powershell
docker compose exec -T mongo mongodump --archive=/backup/oj-before-import.gz --gzip
```

（若使用外部数据库，按实际部署方式备份。）

## 导入

```powershell
python -X utf8 deploy/course_bank/bootstrap.py --base http://127.0.0.1:8080
```

需要同时创建演示数据时加 `--demo`，并设置 `OJ_DEMO_PASSWORD`。

脚本行为：

- 按题目标识（题面中的 `【算法课程题库 v1/<key>】` 标记）判断是否已存在
- 已存在且内容一致时跳过
- 已存在但题面、公开样例或配置变化时停止，不覆盖
- 新增题目的所有者是指定教师，可用 `--teacher`、`--admin` 调整

## 校验

```powershell
python -X utf8 deploy/course_bank/recommend.py
python -X utf8 -m unittest discover -s deploy/course_bank -p "test_*.py"
```

`recommend.py` 会输出知识点覆盖与推荐候选报告；`--check` 在存在映射错误、候选不足或核心知识点不足时返回非零码。

## 回滚

当前版本**没有提供自动回滚脚本**，回滚按以下步骤人工执行：

1. 停止判题与写入，避免回滚过程中产生新提交。
2. 在数据库中按标记定位本次导入的题目：

```javascript
// mongosh 示例，集合名以实际部署为准
db.problems.find({ statement: /【算法课程题库 v1\// }, { key: 1, title: 1 }).pretty()
```

3. 记录题目 ID，删除题目及其测试用例、知识点关联；不要删除学生提交与订正记录，保留用于追溯。
4. 如果导入前做过备份，优先直接恢复备份，而不是逐条删除。
5. 回滚后重新执行 `recommend.py`，确认知识点与推荐覆盖回到导入前状态。

## 注意

- 隐藏用例生成在 `deploy/course_bank/generated/`，已被 `.gitignore` 排除，不应进入前端静态资源或公开附件
- 演示数据带独立标记（`OJ_COURSE_DEMO_V1`），与真实数据隔离
- 回滚脚本与集合名需要按目标环境确认后再执行，本文不提供可直接运行的删除命令

## 导入前离线校验

在启动服务之前，先校验生成的题库文件：

`powershell
python -X utf8 deploy/course_bank/verify_bank.py
`

校验内容：题目数量与唯一性、题面标记、字段完整性、参考程序是否存在、每题用例数与分类分布、空输入输出。

2026-12-13 实测：120 题、1797 组用例、19 个主分类，离线校验通过。

## 知识点入库（正式知识点，非演示标签）

ootstrap.py --demo 只用标签建“【演示】”知识点，正式题库用独立脚本：

`powershell
# 1. 给现有 bank.json 补上知识点字段（生成器新版本已自带，可跳过）
python -X utf8 deploy/course_bank/enrich_knowledge.py

# 2. 预演，不改数据
 = '<教师密码>'
python -X utf8 deploy/course_bank/import_knowledge.py --base http://127.0.0.1:8080 --course '<课程ID或标题>'

# 3. 确认后执行
python -X utf8 deploy/course_bank/import_knowledge.py --base http://127.0.0.1:8080 --course '<课程ID或标题>' --apply
`

脚本行为：

- 在指定课程下查找或创建章节（默认“算法知识点”）
- 按 35 个正式知识点创建，标题用中文名，描述用所属分类
- 已存在的知识点按标题复用，不重复创建
- 逐题设置知识点关联，已一致则跳过
- 默认 dry-run，只有 --apply 才写数据
- 题目按标题匹配，匹配不到会列在“未找到”里

2026-12-13 状态：脚本与数据已就绪，未在真实服务上执行（本机无 Docker/Maven）。

## 推荐排除规则（代码已支持）

knowledge.candidates(key, exclusion=..., solved=..., blocked=...)：

- exclusion：重复题、未发布题、归属不符的题
- solved：学生已通过的题
- locked：学生无权访问的题

knowledge.recommend_for_student(...) 每次最多返回 3 道（RECOMMEND_LIMIT）。

## 错误解法校验

wrong/ 目录存放典型错误解法，erify_wrong.py 逐题跑全部用例，要求至少一组不通过：

`powershell
python -X utf8 deploy/course_bank/verify_wrong.py
`

2026-12-13 实测：已补 5 道（span、max_subarray、kth_smallest、two_sum_sorted、bracket_depth），5/5 被用例识别；其余 115 道待补。

## 错误解法完成情况

- 120 道题全部有错误程序，`verify_wrong.py`：120/120 被至少一组用例识别
- 5 道为真实典型错误，115 道为占位（固定错误输出）
- 占位程序后续按题型替换，见 `deploy/course_bank/wrong/README.md`
