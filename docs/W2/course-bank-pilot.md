# 题库扩充 · 阶段验收（累计 50 道）

日期：2026-12-13
范围：issue `[题库建设]` 的 P0 阶段，已完成 4 批共 32 道新题，题库达到 50 道

## 总量

| 项 | 原始 | 现在 | 120 目标 |
|---|---:|---:|---:|
| 题目数 | 18 | **50** | 120 |
| 用例总数 | 267 | **747** | ~1800 |
| 参考程序 | 18 | 50 | 120 |
| 独立校验 | 267 小 + 36 大 | **647 小 + 100 大** | — |

难度：入门 7、简单 17、中等 20、困难 6。

## 第四批（8 道）

| key | 标题 | 难度 | 主分类 |
|---|---|---|---|
| maze_reachable | 迷宫是否可达 | 2 | 搜索与回溯 |
| combination_sum_count | 凑出目标和的组合数 | 3 | 完全背包 |
| longest_same_char_run | 最长连续相同字符 | 1 | 字符串 |
| count_vowels | 统计元音字母个数 | 1 | 字符串 |
| leaf_count | 树的叶子结点数量 | 2 | 树 |
| tree_diameter | 树的直径 | 4 | 树 |
| task_schedule_profit | 截止时间内的最大收益 | 4 | 贪心 / 堆 |
| find_missing_number | 找出缺失的编号 | 1 | 数组 / 数学 |

## 批次累计

| 批次 | 数量 | 累计 |
|---|---:|---:|
| 试点 | 5 | 23 |
| 第二批 | 10 | 33 |
| 第三批 | 9 | 42 |
| 第四批 | 8 | 50 |

## 验证

```powershell
cd deploy/course_bank
python -X utf8 generate.py
python -X utf8 -m unittest discover -s deploy/course_bank -p "test_*.py"
```

- 生成：50 题全部成功；647 个小用例与独立算法一致；100 个大用例与第二套实现一致
- 单元测试：4 个全部通过
- 生成物：`generated/bank.json`（隐藏用例，已被 `.gitignore` 排除）

## 分类现状

| 分类 | 目标 | 现有 |
|---|---:|---:|
| 动态规划 | 18 | 9 |
| 图论算法 | 14 | 5 |
| 编程基础 | 12 | 8 |
| 数组与字符串 | 12 | 4 |
| 基础数据结构 | 12 | 3 |
| 搜索与回溯 | 12 | 2 |
| 排序与查找 | 10 | 4 |
| 递归与分治 | 8 | 2 |
| 贪心算法 | 10 | 3 |
| 树与并查集 | 6 | 3 |
| 综合应用 | 6 | 1 |

## 尚未完成

- 补到 120 道（还差 70 道）
- 独立知识点模型（35—45 个，每个核心 ≥5 题）
- 推荐覆盖报告（每题 3 个候选、108 题 ≥5 候选）
- 导入服务验证（需后端运行）
- P1 演示数据与 AI 评测集

## 第五批（8 道，累计 58）

| key | 标题 | 难度 | 主分类 |
|---|---|---|---|
| maze_shortest_path | 迷宫的最短步数 | 2 | 搜索与回溯 |
| parentheses_score | 括号序列的得分 | 3 | 栈 |
| subset_sum_exists | 子集和是否存在 | 3 | 完全背包 / 回溯 |
| bipartite_check | 二分图判定 | 3 | 图论 |
| undirected_cycle | 无向图是否存在环 | 3 | 并查集 |
| house_robber | 不能相邻取数的最大和 | 3 | 线性 DP |
| matrix_min_path | 矩阵最小路径和 | 3 | 线性 DP / 网格 |
| jump_game_steps | 跳跃游戏的最少步数 | 3 | 贪心 |

累计：58 题、867 组用例、751 小用例 + 116 大用例交叉校验。
推荐覆盖：58/58 至少 3 个候选，55/58 至少 5 个候选。

## 第六批（9 道，累计 67）

| key | 标题 | 难度 | 主分类 |
|---|---|---|---|
| min_stack_ops | 最小栈的操作序列 | 3 | 栈 |
| word_search | 网格中的单词搜索 | 4 | 搜索与回溯 |
| island_perimeter | 岛屿的周长 | 2 | 网格 |
| search_rotated | 旋转有序数组的查找 | 3 | 二分查找 |
| count_occurrences_sorted | 有序序列中的出现次数之和 | 2 | 二分查找 |
| tree_path_sum_exists | 树上是否存在指定路径和 | 3 | 树 |
| permutations_dup | 含重复元素的排列数 | 3 | 数学 |
| count_primes | 不超过 n 的质数个数 | 3 | 数学 |
| max_consecutive_ones | 最长连续 1 的个数 | 1 | 字符串 |

累计：67 题、1002 组用例、868 小用例 + 134 大用例交叉校验。
推荐覆盖：67/67 至少 5 个候选。

## 第七批（10 道，累计 77）

| key | 标题 | 难度 | 主分类 |
|---|---|---|---|
| edit_distance | 字符串编辑距离 | 4 | 动态规划 |
| lcs_length | 最长公共子序列长度 | 4 | 动态规划 |
| triangle_min_path | 三角形最小路径和 | 3 | 动态规划 |
| floyd_shortest | 全源最短路距离之和 | 4 | 图论 |
| is_tree_check | 判断无向图是否为树 | 2 | 图论 |
| rpn_eval | 逆波兰表达式求值 | 3 | 栈 |
| first_unique_char | 第一个不重复的字符 | 2 | 哈希表 |
| permutation_sequence | 第 k 个排列 | 4 | 数学 |
| product_except_self | 除自身外乘积之和 | 3 | 前缀积 |
| rotate_matrix_diagonal | 旋转矩阵的主对角线和 | 2 | 矩阵 |

累计：77 题、1152 组用例、998 小用例 + 154 大用例交叉校验。
推荐覆盖：77/77 至少 5 个候选。

## 第八批（8 道，累计 85）

| key | 标题 | 难度 | 主分类 |
|---|---|---|---|
| euler_path_exists | 欧拉路径是否存在 | 3 | 图论 |
| bellman_ford_negative | 是否存在负权环 | 3 | 图论 |
| maze_path_count | 迷宫路径总数 | 3 | 搜索/DP |
| interval_intersection_count | 区间交集对数 | 3 | 排序/综合 |
| valid_sudoku | 数独是否合法 | 3 | 哈希/矩阵 |
| valid_anagram | 判断变位词 | 2 | 哈希 |
| count_bits_sum | 二进制中 1 的总数 | 2 | 位运算 |
| string_rotation_check | 判断循环移位 | 2 | 字符串 |

累计：85 题、1272 组用例、1102 小用例 + 170 大用例交叉校验。
推荐覆盖：85/85 至少 5 个候选。

## 第九批（8 道，累计 93）

| key | 标题 | 难度 | 主分类 |
|---|---|---|---|
| tree_leaf_sum | 叶子结点权值之和 | 2 | 树 |
| tree_lca | 树上两点的最近公共祖先 | 4 | 树 |
| word_break | 单词能否拆分 | 4 | DP/字符串 |
| two_sum_count | 和为目标值的下标对数 | 2 | 哈希 |
| window_max_sum | 长度为 k 的窗口最大和 | 2 | 滑动窗口 |
| longest_consecutive | 最长连续整数序列 | 3 | 哈希/排序 |
| stock_max_profit | 一次买卖的最大收益 | 2 | 贪心 |
| matrix_boundary_sum | 矩阵边界元素之和 | 1 | 矩阵 |

累计：93 题、1392 组用例、1206 小用例 + 186 大用例交叉校验。
推荐覆盖：93/93 至少 5 个候选。

## 第十批（8 道，累计 101）

| key | 标题 | 难度 | 主分类 |
|---|---|---|---|
| longest_palindromic_subseq | 最长回文子序列长度 | 4 | 动态规划 |
| max_product_subarray | 乘积最大的连续子数组 | 3 | 动态规划 |
| dijkstra_path_count | 最短路径的条数 | 4 | 图论 |
| generate_parentheses_count | 合法括号序列的方案数 | 3 | 数学/DP |
| lru_cache_hits | LRU 缓存命中次数 | 4 | 数据结构 |
| third_max | 第三大的不同值 | 2 | 数组 |
| subarray_sum_divisible_k | 和能被 k 整除的子数组个数 | 3 | 前缀和 |
| kth_smallest_matrix | 有序矩阵中第 k 小的数 | 4 | 堆/二分 |

累计：101 题、1512 组用例、1310 小用例 + 202 大用例交叉校验。
推荐覆盖：101/101 至少 5 个候选。

## 第十一批（10 道，累计 111）

| key | 标题 | 难度 | 主分类 |
|---|---|---|---|
| digit_sum | 整数各位数字之和 | 1 | 基础 |
| count_words | 单词个数统计 | 1 | 字符串 |
| perfect_square_check | 是否为完全平方数 | 1 | 数学 |
| prime_factor_count | 质因数的个数 | 2 | 数学 |
| hamming_distance | 二进制汉明距离 | 2 | 位运算 |
| array_range | 序列的极差 | 1 | 数组 |
| is_arithmetic | 是否为等差数列 | 2 | 数组 |
| count_uppercase | 大写字母个数 | 1 | 字符串 |
| reverse_equal | 反转后是否相同 | 2 | 字符串 |
| binary_gap | 二进制中相邻 1 的最大间隔 | 3 | 位运算 |

累计：111 题、1662 组用例、1440 小用例 + 222 大用例交叉校验。
推荐覆盖：111/111 至少 5 个候选。

## 第十二批（9 道，累计 120，达成目标）

| key | 标题 | 难度 |
|---|---|---|
| even_sum | 序列中偶数之和 | 1 |
| count_negative | 负数个数 | 1 |
| max_of_three | 三个数的最大值 | 1 |
| count_char | 字符出现次数 | 1 |
| first_position | 字符首次出现的位置 | 1 |
| digit_sum_divisible_three | 各位和能否被 3 整除 | 2 |
| reverse_number | 整数的反转 | 2 |
| count_multiples | 1 到 n 中 k 的倍数个数 | 1 |
| triangle_valid | 三边能否组成三角形 | 1 |

## 最终总量

- 题目：120 道（目标 120）
- 用例：1797 组（目标约 1800）
- 参考程序：120 个
- 独立交叉校验：1557 小用例 + 240 大用例
- 难度：入门 21、简单 37、中等 45、困难 17
- 推荐覆盖：120/120 至少 5 个候选
- 单元测试：9 个全部通过
