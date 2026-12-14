"""Knowledge-point taxonomy and problem mapping for the course bank."""
from catalog import PROBLEMS

# (code, 中文名, 所属分类)
KNOWLEDGE_POINTS = [
        ('loop_enum', '循环与枚举', '编程基础'),
        ('string_scan', '字符串遍历', '编程基础'),
    ('mod_math', '取模运算', '编程基础'),
    ('math_basic', '基础数学', '编程基础'),
    ('array_scan', '数组遍历', '数组与字符串'),
    ('prefix_sum', '前缀和', '数组与字符串'),
    ('two_pointers', '双指针', '数组与字符串'),
    ('inplace', '原地修改', '数组与字符串'),
    ('hash_count', '哈希计数', '数组与字符串'),
    ('sort_apply', '排序应用', '排序与查找'),
    ('binary_search', '二分查找', '排序与查找'),
    ('kth_select', '第 k 小选择', '排序与查找'),
    ('interval_merge', '区间合并', '排序与查找'),
    ('stack', '栈', '基础数据结构'),
    ('queue', '队列', '基础数据结构'),
    ('heap', '堆', '基础数据结构'),
            ('union_find', '并查集', '基础数据结构'),
    ('tree_struct', '树结构', '树与并查集'),
    ('recursion', '递归', '递归与分治'),
    ('divide_conquer', '分治', '递归与分治'),
    ('fast_power', '快速幂', '递归与分治'),
    ('dfs', '深度优先搜索', '搜索与回溯'),
    ('bfs', '广度优先搜索', '搜索与回溯'),
    ('backtracking', '回溯', '搜索与回溯'),
    ('grid_search', '网格搜索', '搜索与回溯'),
    ('linear_dp', '线性动态规划', '动态规划'),
    ('knapsack', '背包', '动态规划'),
    ('counting_dp', '计数动态规划', '动态规划'),
    ('bitmask_dp', '状态压缩', '动态规划'),
    ('graph_traverse', '图遍历', '图论算法'),
    ('topo_sort', '拓扑排序', '图论算法'),
    ('shortest_path', '最短路', '图论算法'),
    ('mst', '最小生成树', '图论算法'),
    ('greedy_interval', '区间贪心', '贪心算法'),
    ('greedy_sort', '排序贪心', '贪心算法'),
]

KP_NAME = {code: name for code, name, _ in KNOWLEDGE_POINTS}
KP_GROUP = {code: group for code, _, group in KNOWLEDGE_POINTS}

# 核心知识点：要求至少 5 道题
CORE_KP = {
    'array_scan', 'string_scan', 'sort_apply', 'hash_count',
    'linear_dp', 'bfs', 'graph_traverse', 'recursion',
}

PROBLEM_KP = {
    'span': ('array_scan', 'math_basic'),
    'gcd': ('math_basic', 'loop_enum', 'array_scan'),
    'binary_search': ('binary_search', 'sort_apply'),
    'distinct': ('array_scan', 'sort_apply', 'hash_count'),
    'max_subarray': ('linear_dp', 'array_scan'),
    'activity': ('greedy_interval', 'sort_apply'),
    'inversions': ('divide_conquer', 'sort_apply'),
    'union_length': ('interval_merge', 'sort_apply', 'greedy_interval'),
    'weighted_activity': ('linear_dp', 'binary_search', 'greedy_interval'),
    'knapsack': ('knapsack', 'linear_dp'),
    'lis': ('linear_dp', 'binary_search'),
    'coin_change': ('knapsack', 'linear_dp'),
    'grid_paths': ('counting_dp', 'grid_search', 'linear_dp'),
    'bfs': ('bfs', 'graph_traverse'),
    'queens': ('backtracking', 'recursion', 'dfs'),
    'dijkstra': ('shortest_path', 'heap', 'graph_traverse'),
    'mst': ('mst', 'union_find', 'graph_traverse'),
    'hamilton': ('bitmask_dp', 'recursion', 'graph_traverse'),
    'even_pairs': ('array_scan', 'math_basic'),
    'bracket_depth': ('string_scan', 'stack'),
    'kth_smallest': ('kth_select', 'sort_apply', 'heap'),
    'island_count': ('grid_search', 'bfs', 'graph_traverse'),
    'min_rooms': ('heap', 'greedy_sort', 'sort_apply'),
    'subarray_sum_count': ('prefix_sum', 'hash_count', 'array_scan'),
    'max_frequency_char': ('string_scan', 'hash_count'),
    'two_sum_sorted': ('two_pointers', 'binary_search', 'hash_count'),
    'remove_duplicates_sorted': ('two_pointers', 'inplace', 'array_scan'),
    'merge_intervals': ('interval_merge', 'sort_apply', 'two_pointers'),
    'bracket_types': ('stack', 'string_scan'),
    'fib_mod': ('linear_dp', 'recursion', 'mod_math'),
    'connected_components': ('union_find', 'graph_traverse'),
    'tree_height': ('tree_struct', 'bfs'),
    'majority_element': ('array_scan', 'hash_count'),
    'hanoi_moves': ('recursion', 'divide_conquer'),
    'pow_mod': ('fast_power', 'mod_math', 'divide_conquer'),
    'next_greater': ('stack', 'array_scan'),
    'stack_sequence_valid': ('stack', 'queue', 'array_scan'),
    'topo_cycle': ('topo_sort', 'graph_traverse'),
    'longest_common_prefix': ('string_scan',),
    'palindrome_normalize': ('two_pointers', 'string_scan'),
    'combination_mod': ('counting_dp', 'mod_math', 'fast_power'),
    'sliding_window_max': ('queue', 'heap', 'array_scan'),
    'maze_reachable': ('grid_search', 'bfs', 'dfs'),
    'combination_sum_count': ('knapsack', 'counting_dp', 'recursion'),
    'longest_same_char_run': ('string_scan',),
    'count_vowels': ('string_scan',),
    'leaf_count': ('tree_struct', 'graph_traverse'),
    'tree_diameter': ('tree_struct', 'bfs', 'graph_traverse'),
    'task_schedule_profit': ('heap', 'greedy_sort', 'sort_apply'),
    'find_missing_number': ('array_scan', 'math_basic'),
    'maze_shortest_path': ('grid_search', 'bfs'),
    'parentheses_score': ('stack', 'string_scan'),
    'subset_sum_exists': ('knapsack', 'backtracking'),
    'bipartite_check': ('graph_traverse', 'bfs'),
    'undirected_cycle': ('union_find', 'graph_traverse'),
    'house_robber': ('linear_dp',),
    'matrix_min_path': ('linear_dp', 'grid_search'),
    'jump_game_steps': ('greedy_interval', 'linear_dp'),
    'min_stack_ops': ('stack', 'array_scan'),
    'word_search': ('backtracking', 'grid_search', 'dfs'),
    'island_perimeter': ('grid_search', 'dfs'),
    'search_rotated': ('binary_search', 'sort_apply'),
    'count_occurrences_sorted': ('binary_search', 'sort_apply'),
    'tree_path_sum_exists': ('tree_struct', 'dfs'),
    'permutations_dup': ('mod_math', 'counting_dp'),
    'count_primes': ('math_basic', 'loop_enum', 'array_scan'),
    'max_consecutive_ones': ('string_scan', 'array_scan'),
    'edit_distance': ('linear_dp', 'string_scan'),
    'lcs_length': ('linear_dp', 'string_scan'),
    'triangle_min_path': ('linear_dp', 'grid_search'),
    'floyd_shortest': ('shortest_path', 'graph_traverse'),
    'is_tree_check': ('union_find', 'graph_traverse'),
    'rpn_eval': ('stack', 'string_scan'),
    'first_unique_char': ('hash_count', 'string_scan'),
    'permutation_sequence': ('math_basic', 'backtracking', 'array_scan'),
    'product_except_self': ('prefix_sum', 'array_scan'),
    'rotate_matrix_diagonal': ('array_scan', 'math_basic'),
    'euler_path_exists': ('graph_traverse', 'math_basic'),
    'bellman_ford_negative': ('shortest_path', 'graph_traverse'),
    'maze_path_count': ('grid_search', 'counting_dp'),
    'interval_intersection_count': ('interval_merge', 'sort_apply'),
    'valid_sudoku': ('hash_count', 'array_scan'),
    'valid_anagram': ('hash_count', 'string_scan'),
    'count_bits_sum': ('math_basic', 'loop_enum'),
    'string_rotation_check': ('string_scan',),
    'tree_leaf_sum': ('tree_struct', 'graph_traverse'),
    'tree_lca': ('tree_struct', 'graph_traverse'),
    'word_break': ('linear_dp', 'string_scan', 'hash_count'),
    'two_sum_count': ('hash_count', 'array_scan'),
    'window_max_sum': ('prefix_sum', 'array_scan'),
    'longest_consecutive': ('hash_count', 'sort_apply'),
    'stock_max_profit': ('greedy_sort', 'array_scan'),
    'matrix_boundary_sum': ('array_scan', 'math_basic'),
    'longest_palindromic_subseq': ('linear_dp', 'string_scan'),
    'max_product_subarray': ('linear_dp', 'array_scan'),
    'dijkstra_path_count': ('shortest_path', 'counting_dp', 'graph_traverse'),
    'generate_parentheses_count': ('math_basic', 'counting_dp'),
    'lru_cache_hits': ('hash_count', 'queue'),
    'third_max': ('array_scan', 'sort_apply'),
    'subarray_sum_divisible_k': ('prefix_sum', 'hash_count'),
    'kth_smallest_matrix': ('heap', 'binary_search'),
    'digit_sum': ('math_basic', 'loop_enum'),
    'count_words': ('string_scan',),
    'perfect_square_check': ('math_basic', 'loop_enum'),
    'prime_factor_count': ('math_basic', 'loop_enum'),
    'hamming_distance': ('math_basic',),
    'array_range': ('array_scan',),
    'is_arithmetic': ('array_scan', 'math_basic'),
    'count_uppercase': ('string_scan',),
    'reverse_equal': ('string_scan', 'two_pointers'),
    'binary_gap': ('math_basic',),
    'even_sum': ('array_scan',),
    'count_negative': ('array_scan',),
    'max_of_three': ('math_basic',),
    'count_char': ('string_scan',),
    'first_position': ('string_scan',),
    'digit_sum_divisible_three': ('math_basic', 'loop_enum'),
    'reverse_number': ('math_basic', 'loop_enum'),
    'count_multiples': ('math_basic',),
    'triangle_valid': ('math_basic',),
}

KEYS = [p.key for p in PROBLEMS]
DIFFICULTY = {p.key: p.difficulty for p in PROBLEMS}


def candidates(key, max_diff=1, exclusion=None, solved=None, blocked=None):
    """Other problems sharing at least one knowledge point within difficulty radius.

    exclusion: keys never recommended (duplicates, unpublished, wrong ownership).
    solved:    keys the student already passed; excluded from recommendations.
    blocked:   keys the student cannot access; excluded from recommendations.
    """
    mine = set(PROBLEM_KP[key])
    denied = set(exclusion or ()) | set(solved or ()) | set(blocked or ())
    result = []
    for other in KEYS:
        if other == key or other in denied:
            continue
        if abs(DIFFICULTY[other] - DIFFICULTY[key]) > max_diff:
            continue
        shared = mine & set(PROBLEM_KP[other])
        if shared:
            result.append((other, len(shared), abs(DIFFICULTY[other] - DIFFICULTY[key])))
    result.sort(key=lambda item: (-item[1], item[2], item[0]))
    return result


RECOMMEND_LIMIT = 3


def recommend_for_student(key, max_diff=1, exclusion=None, solved=None, blocked=None):
    """Return at most RECOMMEND_LIMIT recommendations for one student."""
    return candidates(key, max_diff=max_diff, exclusion=exclusion,
                      solved=solved, blocked=blocked)[:RECOMMEND_LIMIT]















