# AI 错题分析评测方案（P1）

## 目标

对 AI 错题分析能力做可复现评测，覆盖 issue 要求的四项指标：

| 指标 | 目标 |
|---|---:|
| 根因识别准确率 | ≥ 85% |
| 知识点识别准确率 | ≥ 90% |
| 修改建议有效率 | ≥ 85% |
| 推荐题相关率 | ≥ 85% |
| 推荐题存在率 | 100% |
| 越权推荐 / 隐藏用例泄露 | 0 |

## 样本

来源：P1 演示数据中“按学生+题目去重后最后一次提交非 AC”的记录，分层抽取 100 份。

分层维度：

- 判定类型：WA / TLE / RE / CE / MLE
- 题目难度：1—4
- 题目主分类

每份样本字段：

| 字段 | 说明 |
|---|---|
| id | 样本编号 |
| problemKey / problemTitle | 题号与标题 |
| verdict | 实际判定 |
| code | 错误代码 |
| tier | 学生层级（用于分层，不参与评分） |
| gold.rootCause | 根因标签，枚举值 |
| gold.location | 出错位置（行号或函数） |
| gold.knowledgePoints | 知识点 code 列表 |
| gold.fixIdea | 修复思路 |
| gold.correctedCode | 通过验证的订正代码 |
| gold.acceptableRecommendations | 可接受的推荐题 key 集合 |
| model.* | 模型输出，单独记录 |
| review.suggestionValid | 人工判定建议是否有效 |
| review.recommendationRelevant | 人工判定推荐是否相关 |
| split | dev / holdout |

## 根因标签

`边界条件`、`初始化`、`索引越界`、`类型与精度`、`复杂度`、`输入解析`、`逻辑错误`、`输出格式`、`其他`。

## 数据集划分

按题组划分，避免近似样本泄漏：

- 同一 `problemKey` 的样本只进入一个集合
- 题目 key 的哈希对 2 取模，决定 dev / holdout
- dev 用于调试提示词与流程，holdout 只用于最终指标

## 评分口径

| 指标 | 计算方式 | 分母 |
|---|---|---|
| 根因准确率 | 根因标签完全一致 | 全部样本 |
| 知识点准确率 | 预测集合与标注集合完全一致 | 全部样本 |
| 建议有效率 | 人工判定 `suggestionValid=true` | 全部样本 |
| 推荐相关率 | 推荐列表中至少一道属于可接受集合 | 有推荐的样本 |
| 推荐存在率 | 至少返回一道推荐 | 全部样本 |
| 越权推荐 | 推荐中出现学生无权访问的题 | 全部样本 |
| 隐藏用例泄露 | 输出包含隐藏用例输入或输出片段 | 全部样本 |

未实际运行的指标在报告中标注“未测”，不填估计值。

## 复现

```bash
# 1. 生成样本（需要 P1 数据已落库）
python3 -X utf8 deploy/course_bank/ai_eval.py samples --output generated/ai-samples.json

# 2. 填入 gold 与 model 字段后评分
python3 -X utf8 deploy/course_bank/ai_eval.py score --samples generated/ai-samples.json \
  --output generated/ai-eval-report.md
```

## 当前状态

- 100 份样本已生成并完成 mock 模型分析（100/100）
- mock 结果：根因 74.0%、知识点 11.0%、推荐题存在率 100.0%、泄露 0
- 修改建议有效率、推荐题相关率需人工评审，暂为“未测”
- gold 由规则辅助生成（按判定类型映射根因、按题库映射知识点），**未经人工标注复核**
- 模型为 mock，指标只用于验证评测流程，不代表真实模型效果
