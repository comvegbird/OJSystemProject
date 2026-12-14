# 题库知识点与推荐覆盖报告

自动生成，请勿手工编辑。重新生成：`python -X utf8 deploy/course_bank/recommend.py`

## 总览

| 项 | 数值 |
|---|---:|
| 题目数 | 120 |
| 知识点数 | 35 |
| 核心知识点数 | 8 |
| 至少 3 个候选的题目 | 120/120 |
| 至少 5 个候选的题目 | 120/120 |

## 知识点分布

| 知识点 | 分类 | 题数 | 核心 | 状态 |
|---|---|---:|:--:|---|
| 循环与枚举（loop_enum） | 编程基础 | 8 |  | 选修 |
| 字符串遍历（string_scan） | 编程基础 | 22 | 是 | 达标 |
| 取模运算（mod_math） | 编程基础 | 4 |  | 选修 |
| 基础数学（math_basic） | 编程基础 | 22 |  | 选修 |
| 数组遍历（array_scan） | 数组与字符串 | 29 | 是 | 达标 |
| 前缀和（prefix_sum） | 数组与字符串 | 4 |  | 选修 |
| 双指针（two_pointers） | 数组与字符串 | 5 |  | 选修 |
| 原地修改（inplace） | 数组与字符串 | 1 |  | 选修 |
| 哈希计数（hash_count） | 数组与字符串 | 13 | 是 | 达标 |
| 排序应用（sort_apply） | 排序与查找 | 14 | 是 | 达标 |
| 二分查找（binary_search） | 排序与查找 | 7 |  | 选修 |
| 第 k 小选择（kth_select） | 排序与查找 | 1 |  | 选修 |
| 区间合并（interval_merge） | 排序与查找 | 3 |  | 选修 |
| 栈（stack） | 基础数据结构 | 7 |  | 选修 |
| 队列（queue） | 基础数据结构 | 3 |  | 选修 |
| 堆（heap） | 基础数据结构 | 6 |  | 选修 |
| 并查集（union_find） | 基础数据结构 | 4 |  | 选修 |
| 树结构（tree_struct） | 树与并查集 | 6 |  | 选修 |
| 递归（recursion） | 递归与分治 | 5 | 是 | 达标 |
| 分治（divide_conquer） | 递归与分治 | 3 |  | 选修 |
| 快速幂（fast_power） | 递归与分治 | 2 |  | 选修 |
| 深度优先搜索（dfs） | 搜索与回溯 | 5 |  | 选修 |
| 广度优先搜索（bfs） | 搜索与回溯 | 7 | 是 | 达标 |
| 回溯（backtracking） | 搜索与回溯 | 4 |  | 选修 |
| 网格搜索（grid_search） | 搜索与回溯 | 9 |  | 选修 |
| 线性动态规划（linear_dp） | 动态规划 | 16 | 是 | 达标 |
| 背包（knapsack） | 动态规划 | 4 |  | 选修 |
| 计数动态规划（counting_dp） | 动态规划 | 7 |  | 选修 |
| 状态压缩（bitmask_dp） | 动态规划 | 1 |  | 选修 |
| 图遍历（graph_traverse） | 图论算法 | 18 | 是 | 达标 |
| 拓扑排序（topo_sort） | 图论算法 | 1 |  | 选修 |
| 最短路（shortest_path） | 图论算法 | 4 |  | 选修 |
| 最小生成树（mst） | 图论算法 | 1 |  | 选修 |
| 区间贪心（greedy_interval） | 贪心算法 | 4 |  | 选修 |
| 排序贪心（greedy_sort） | 贪心算法 | 3 |  | 选修 |

## 推荐候选（前 3 个）

| 题目 | 难度 | 知识点 | 候选数 | 示例候选 |
|---|---:|---|---:|---|
| 序列的数值跨度（span） | 2 | 数组遍历、基础数学 | 39 | gcd、is_arithmetic、rotate_matrix_diagonal |
| 一组数的最大公约数（gcd） | 2 | 基础数学、循环与枚举、数组遍历 | 39 | count_primes、count_bits_sum、digit_sum_divisible_three |
| 有序序列的首次位置（binary_search） | 2 | 二分查找、排序应用 | 15 | count_occurrences_sorted、search_rotated、activity |
| 不同元素的数量（distinct） | 2 | 数组遍历、排序应用、哈希计数 | 42 | majority_element、third_max、two_sum_count |
| 连续区间最大和（max_subarray） | 2 | 线性动态规划、数组遍历 | 36 | max_product_subarray、distinct、fib_mod |
| 最多安排多少活动（activity） | 2 | 区间贪心、排序应用 | 14 | union_length、binary_search、count_occurrences_sorted |
| 序列逆序对计数（inversions） | 3 | 分治、排序应用 | 15 | interval_intersection_count、longest_consecutive、merge_intervals |
| 半开区间覆盖总长度（union_length） | 3 | 区间合并、排序应用、区间贪心 | 15 | interval_intersection_count、merge_intervals、activity |
| 有收益的活动安排（weighted_activity） | 3 | 线性动态规划、二分查找、区间贪心 | 22 | jump_game_steps、lis、coin_change |
| 限重背包的最大价值（knapsack） | 3 | 背包、线性动态规划 | 17 | coin_change、combination_sum_count、grid_paths |
| 严格上升子序列长度（lis） | 3 | 线性动态规划、二分查找 | 20 | weighted_activity、coin_change、grid_paths |
| 凑出金额的最少硬币（coin_change） | 3 | 背包、线性动态规划 | 17 | knapsack、combination_sum_count、grid_paths |
| 避障网格路径数（grid_paths） | 3 | 计数动态规划、网格搜索、线性动态规划 | 26 | matrix_min_path、maze_path_count、triangle_min_path |
| 无向网络的最少边数（bfs） | 3 | 广度优先搜索、图遍历 | 20 | bipartite_check、island_count、tree_diameter |
| 棋盘上互不攻击的皇后（queens） | 3 | 回溯、递归、深度优先搜索 | 10 | word_search、combination_sum_count、subset_sum_exists |
| 有向网络的最短费用（dijkstra） | 4 | 最短路、堆、图遍历 | 18 | dijkstra_path_count、floyd_shortest、bellman_ford_negative |
| 连接全部节点的最小代价（mst） | 4 | 最小生成树、并查集、图遍历 | 14 | connected_components、undirected_cycle、dijkstra |
| 经过每个节点一次的最小代价（hamilton） | 4 | 状态压缩、递归、图遍历 | 16 | dijkstra、dijkstra_path_count、floyd_shortest |
| 和为偶数的下标对（even_pairs） | 1 | 数组遍历、基础数学 | 29 | find_missing_number、matrix_boundary_sum、gcd |
| 括号序列的最大深度（bracket_depth） | 1 | 字符串遍历、栈 | 16 | bracket_types、count_char、count_uppercase |
| 第 k 小的数（kth_smallest） | 2 | 第 k 小选择、排序应用、堆 | 12 | min_rooms、activity、binary_search |
| 网格中连通块的数量（island_count） | 3 | 网格搜索、广度优先搜索、图遍历 | 26 | bfs、bipartite_check、maze_reachable |
| 最少会议室数量（min_rooms） | 3 | 堆、排序贪心、排序应用 | 17 | task_schedule_profit、kth_smallest、interval_intersection_count |
| 和为目标值的连续子数组（subarray_sum_count） | 3 | 前缀和、哈希计数、数组遍历 | 27 | product_except_self、subarray_sum_divisible_k、valid_sudoku |
| 出现次数最多的字符（max_frequency_char） | 1 | 字符串遍历、哈希计数 | 19 | first_unique_char、valid_anagram、bracket_depth |
| 有序数组中的两数之和（two_sum_sorted） | 2 | 双指针、二分查找、哈希计数 | 19 | binary_search、count_occurrences_sorted、distinct |
| 有序序列去重后的长度（remove_duplicates_sorted） | 1 | 双指针、原地修改、数组遍历 | 22 | array_range、count_negative、even_pairs |
| 合并重叠区间后的数量（merge_intervals） | 3 | 区间合并、排序应用、双指针 | 16 | interval_intersection_count、union_length、inversions |
| 三种括号的合法序列（bracket_types） | 2 | 栈、字符串遍历 | 20 | bracket_depth、parentheses_score、rpn_eval |
| 斐波那契数列取模（fib_mod） | 2 | 线性动态规划、递归、取模运算 | 17 | hanoi_moves、max_subarray、coin_change |
| 无向图的连通块数量（connected_components） | 3 | 并查集、图遍历 | 17 | undirected_cycle、is_tree_check、mst |
| 树的高度（tree_height） | 3 | 树结构、广度优先搜索 | 10 | tree_diameter、bfs、bipartite_check |
| 出现次数超过一半的元素（majority_element） | 2 | 数组遍历、哈希计数 | 32 | distinct、two_sum_count、subarray_sum_count |
| 汉诺塔的最少步数（hanoi_moves） | 2 | 递归、分治 | 5 | fib_mod、combination_sum_count、inversions |
| 快速幂取模（pow_mod） | 3 | 快速幂、取模运算、分治 | 5 | combination_mod、inversions、permutations_dup |
| 下一个更大元素之和（next_greater） | 3 | 栈、数组遍历 | 23 | min_stack_ops、stack_sequence_valid、count_primes |
| 合法的出栈序列（stack_sequence_valid） | 2 | 栈、队列、数组遍历 | 30 | min_stack_ops、next_greater、bracket_types |
| 有向图是否存在环（topo_cycle） | 3 | 拓扑排序、图遍历 | 17 | bellman_ford_negative、bfs、bipartite_check |
| 一组字符串的最长公共前缀（longest_common_prefix） | 2 | 字符串遍历 | 17 | bracket_types、first_unique_char、palindrome_normalize |
| 忽略符号的回文判断（palindrome_normalize） | 2 | 双指针、字符串遍历 | 20 | reverse_equal、bracket_types、first_unique_char |
| 组合数取模（combination_mod） | 3 | 计数动态规划、取模运算、快速幂 | 8 | permutations_dup、pow_mod、combination_sum_count |
| 滑动窗口最大值之和（sliding_window_max） | 4 | 队列、堆、数组遍历 | 13 | dijkstra、kth_smallest_matrix、lru_cache_hits |
| 迷宫是否可达（maze_reachable） | 2 | 网格搜索、广度优先搜索、深度优先搜索 | 12 | island_perimeter、maze_shortest_path、island_count |
| 凑出目标和的组合数（combination_sum_count） | 3 | 背包、计数动态规划、递归 | 13 | coin_change、combination_mod、generate_parentheses_count |
| 最长连续相同字符（longest_same_char_run） | 1 | 字符串遍历 | 15 | bracket_depth、count_char、count_uppercase |
| 统计元音字母个数（count_vowels） | 1 | 字符串遍历 | 15 | bracket_depth、count_char、count_uppercase |
| 树的叶子结点数量（leaf_count） | 2 | 树结构、图遍历 | 12 | tree_leaf_sum、is_tree_check、bellman_ford_negative |
| 树的直径（tree_diameter） | 4 | 树结构、广度优先搜索、图遍历 | 16 | tree_lca、bfs、bipartite_check |
| 截止时间内的最大收益（task_schedule_profit） | 4 | 堆、排序贪心、排序应用 | 10 | min_rooms、dijkstra、kth_smallest_matrix |
| 找出缺失的编号（find_missing_number） | 1 | 数组遍历、基础数学 | 29 | even_pairs、matrix_boundary_sum、gcd |
| 迷宫的最短步数（maze_shortest_path） | 2 | 网格搜索、广度优先搜索 | 10 | maze_reachable、island_count、island_perimeter |
| 括号序列的得分（parentheses_score） | 3 | 栈、字符串遍历 | 15 | rpn_eval、bracket_types、min_stack_ops |
| 子集和是否存在（subset_sum_exists） | 3 | 背包、回溯 | 6 | coin_change、combination_sum_count、knapsack |
| 二分图判定（bipartite_check） | 3 | 图遍历、广度优先搜索 | 20 | bfs、island_count、tree_diameter |
| 无向图是否存在环（undirected_cycle） | 3 | 并查集、图遍历 | 17 | connected_components、is_tree_check、mst |
| 不能相邻取数的最大和（house_robber） | 3 | 线性动态规划 | 15 | coin_change、grid_paths、jump_game_steps |
| 矩阵最小路径和（matrix_min_path） | 3 | 线性动态规划、网格搜索 | 21 | grid_paths、triangle_min_path、coin_change |
| 跳跃游戏的最少步数（jump_game_steps） | 3 | 区间贪心、线性动态规划 | 17 | weighted_activity、coin_change、grid_paths |
| 最小栈的操作序列（min_stack_ops） | 3 | 栈、数组遍历 | 23 | next_greater、stack_sequence_valid、count_primes |
| 网格中的单词搜索（word_search） | 4 | 回溯、网格搜索、深度优先搜索 | 9 | queens、permutation_sequence、grid_paths |
| 岛屿的周长（island_perimeter） | 2 | 网格搜索、深度优先搜索 | 9 | maze_reachable、maze_shortest_path、grid_paths |
| 旋转有序数组的查找（search_rotated） | 3 | 二分查找、排序应用 | 17 | binary_search、count_occurrences_sorted、interval_intersection_count |
| 有序序列中的出现次数之和（count_occurrences_sorted） | 2 | 二分查找、排序应用 | 15 | binary_search、search_rotated、activity |
| 树上是否存在指定路径和（tree_path_sum_exists） | 3 | 树结构、深度优先搜索 | 9 | queens、tree_height、island_perimeter |
| 含重复元素的排列数（permutations_dup） | 3 | 取模运算、计数动态规划 | 8 | combination_mod、combination_sum_count、generate_parentheses_count |
| 不超过 n 的质数个数（count_primes） | 3 | 基础数学、循环与枚举、数组遍历 | 28 | gcd、count_bits_sum、digit_sum_divisible_three |
| 最长连续 1 的个数（max_consecutive_ones） | 1 | 字符串遍历、数组遍历 | 34 | array_range、bracket_depth、count_char |
| 字符串编辑距离（edit_distance） | 4 | 线性动态规划、字符串遍历 | 15 | lcs_length、longest_palindromic_subseq、word_break |
| 最长公共子序列长度（lcs_length） | 4 | 线性动态规划、字符串遍历 | 15 | edit_distance、longest_palindromic_subseq、word_break |
| 三角形最小路径和（triangle_min_path） | 3 | 线性动态规划、网格搜索 | 21 | grid_paths、matrix_min_path、coin_change |
| 全源最短路距离之和（floyd_shortest） | 4 | 最短路、图遍历 | 14 | dijkstra、dijkstra_path_count、bellman_ford_negative |
| 判断无向图是否为树（is_tree_check） | 2 | 并查集、图遍历 | 10 | connected_components、undirected_cycle、leaf_count |
| 逆波兰表达式求值（rpn_eval） | 3 | 栈、字符串遍历 | 15 | parentheses_score、bracket_types、min_stack_ops |
| 第一个不重复的字符（first_unique_char） | 2 | 哈希计数、字符串遍历 | 25 | valid_anagram、max_frequency_char、bracket_types |
| 第 k 个排列（permutation_sequence） | 4 | 基础数学、回溯、数组遍历 | 14 | count_primes、sliding_window_max、word_search |
| 除自身外乘积之和（product_except_self） | 3 | 前缀和、数组遍历 | 21 | subarray_sum_count、window_max_sum、count_primes |
| 旋转矩阵的主对角线和（rotate_matrix_diagonal） | 2 | 数组遍历、基础数学 | 39 | gcd、is_arithmetic、span |
| 欧拉路径是否存在（euler_path_exists） | 3 | 图遍历、基础数学 | 30 | bellman_ford_negative、bfs、binary_gap |
| 是否存在负权环（bellman_ford_negative） | 3 | 最短路、图遍历 | 17 | dijkstra、dijkstra_path_count、floyd_shortest |
| 迷宫路径总数（maze_path_count） | 3 | 网格搜索、计数动态规划 | 13 | grid_paths、combination_mod、combination_sum_count |
| 区间交集对数（interval_intersection_count） | 3 | 区间合并、排序应用 | 13 | merge_intervals、union_length、inversions |
| 数独是否合法（valid_sudoku） | 3 | 哈希计数、数组遍历 | 27 | subarray_sum_count、distinct、majority_element |
| 判断变位词（valid_anagram） | 2 | 哈希计数、字符串遍历 | 25 | first_unique_char、max_frequency_char、bracket_types |
| 二进制中 1 的总数（count_bits_sum） | 2 | 基础数学、循环与枚举 | 20 | digit_sum_divisible_three、gcd、prime_factor_count |
| 判断循环移位（string_rotation_check） | 2 | 字符串遍历 | 17 | bracket_types、first_unique_char、longest_common_prefix |
| 叶子结点权值之和（tree_leaf_sum） | 2 | 树结构、图遍历 | 12 | leaf_count、is_tree_check、bellman_ford_negative |
| 树上两点的最近公共祖先（tree_lca） | 4 | 树结构、图遍历 | 16 | tree_diameter、dijkstra、dijkstra_path_count |
| 单词能否拆分（word_break） | 4 | 线性动态规划、字符串遍历、哈希计数 | 20 | edit_distance、lcs_length、longest_palindromic_subseq |
| 和为目标值的下标对数（two_sum_count） | 2 | 哈希计数、数组遍历 | 32 | distinct、majority_element、subarray_sum_count |
| 长度为 k 的窗口最大和（window_max_sum） | 2 | 前缀和、数组遍历 | 27 | product_except_self、subarray_sum_count、distinct |
| 最长连续整数序列（longest_consecutive） | 3 | 哈希计数、排序应用 | 23 | distinct、interval_intersection_count、inversions |
| 一次买卖的最大收益（stock_max_profit） | 2 | 排序贪心、数组遍历 | 27 | distinct、gcd、is_arithmetic |
| 矩阵边界元素之和（matrix_boundary_sum） | 1 | 数组遍历、基础数学 | 29 | even_pairs、find_missing_number、gcd |
| 最长回文子序列长度（longest_palindromic_subseq） | 4 | 线性动态规划、字符串遍历 | 15 | edit_distance、lcs_length、word_break |
| 乘积最大的连续子数组（max_product_subarray） | 3 | 线性动态规划、数组遍历 | 34 | max_subarray、coin_change、count_primes |
| 最短路径的条数（dijkstra_path_count） | 4 | 最短路、计数动态规划、图遍历 | 20 | dijkstra、floyd_shortest、bellman_ford_negative |
| 合法括号序列的方案数（generate_parentheses_count） | 3 | 基础数学、计数动态规划 | 19 | binary_gap、combination_mod、combination_sum_count |
| LRU 缓存命中次数（lru_cache_hits） | 4 | 哈希计数、队列 | 6 | sliding_window_max、word_break、longest_consecutive |
| 第三大的不同值（third_max） | 2 | 数组遍历、排序应用 | 37 | distinct、activity、binary_search |
| 和能被 k 整除的子数组个数（subarray_sum_divisible_k） | 3 | 前缀和、哈希计数 | 13 | subarray_sum_count、longest_consecutive、product_except_self |
| 有序矩阵中第 k 小的数（kth_smallest_matrix） | 4 | 堆、二分查找 | 7 | dijkstra、sliding_window_max、task_schedule_profit |
| 整数各位数字之和（digit_sum） | 1 | 基础数学、循环与枚举 | 16 | perfect_square_check、count_bits_sum、digit_sum_divisible_three |
| 单词个数统计（count_words） | 1 | 字符串遍历 | 15 | bracket_depth、count_char、count_uppercase |
| 是否为完全平方数（perfect_square_check） | 1 | 基础数学、循环与枚举 | 16 | digit_sum、count_bits_sum、digit_sum_divisible_three |
| 质因数的个数（prime_factor_count） | 2 | 基础数学、循环与枚举 | 20 | count_bits_sum、digit_sum_divisible_three、gcd |
| 二进制汉明距离（hamming_distance） | 2 | 基础数学 | 20 | count_bits_sum、digit_sum_divisible_three、gcd |
| 序列的极差（array_range） | 1 | 数组遍历 | 19 | count_negative、even_pairs、even_sum |
| 是否为等差数列（is_arithmetic） | 2 | 数组遍历、基础数学 | 39 | gcd、rotate_matrix_diagonal、span |
| 大写字母个数（count_uppercase） | 1 | 字符串遍历 | 15 | bracket_depth、count_char、count_vowels |
| 反转后是否相同（reverse_equal） | 2 | 字符串遍历、双指针 | 20 | palindrome_normalize、bracket_types、first_unique_char |
| 二进制中相邻 1 的最大间隔（binary_gap） | 3 | 基础数学 | 13 | count_primes、euler_path_exists、generate_parentheses_count |
| 序列中偶数之和（even_sum） | 1 | 数组遍历 | 19 | array_range、count_negative、even_pairs |
| 负数个数（count_negative） | 1 | 数组遍历 | 19 | array_range、even_pairs、even_sum |
| 三个数的最大值（max_of_three） | 1 | 基础数学 | 16 | count_multiples、digit_sum、even_pairs |
| 字符出现次数（count_char） | 1 | 字符串遍历 | 15 | bracket_depth、count_uppercase、count_vowels |
| 字符首次出现的位置（first_position） | 1 | 字符串遍历 | 15 | bracket_depth、count_char、count_uppercase |
| 各位和能否被 3 整除（digit_sum_divisible_three） | 2 | 基础数学、循环与枚举 | 20 | count_bits_sum、gcd、prime_factor_count |
| 整数的反转（reverse_number） | 2 | 基础数学、循环与枚举 | 20 | count_bits_sum、digit_sum_divisible_three、gcd |
| 1 到 n 中 k 的倍数个数（count_multiples） | 1 | 基础数学 | 16 | digit_sum、even_pairs、find_missing_number |
| 三边能否组成三角形（triangle_valid） | 1 | 基础数学 | 16 | count_multiples、digit_sum、even_pairs |

## 不足清单

所有题目均至少有 3 个候选。

所有核心知识点均至少关联 5 道题。

## 判定规则

- 候选题：与当前题至少共享 1 个知识点，且难度差不超过 1 级，排除自身
- 同一知识点下按共享知识点数量、难度差、题目标识排序
- 实际推荐时每个学生每次最多返回 3 道

