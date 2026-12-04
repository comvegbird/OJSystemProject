"""知识点标签分类（题库的「类别」体系）。

为什么要预置：标签如果只能从已有题目里反推，题库越空标签越少，
老师录题时想选「二分」却发现下拉里没有。这里给一份覆盖入门到算法的标准分类，
录题和筛选都从这份取；题库里出现的自定义标签会自动并到「其他」组，不会丢。
"""

from __future__ import annotations

# (分类名, 标签列表)
TAG_GROUPS: list[tuple[str, list[str]]] = [
    ("基础语法", ["入门", "输入输出", "变量与类型", "分支", "循环"]),
    ("数组与字符串", ["数组", "字符串", "二维数组", "前缀和", "双指针"]),
    ("数据结构", ["栈", "队列", "链表", "哈希表", "堆", "并查集"]),
    ("算法思想", ["排序", "查找", "二分", "递归", "贪心", "模拟", "枚举"]),
    ("搜索", ["DFS", "BFS", "回溯"]),
    ("动态规划", ["动态规划", "背包", "区间DP"]),
    ("数学", ["数学", "数论", "位运算", "组合数学", "几何"]),
    ("图论", ["图论", "最短路", "拓扑排序", "最小生成树"]),
    ("其他", ["其他"]),
]

ALL_TAGS: list[str] = [tag for _, tags in TAG_GROUPS for tag in tags]


def groups_with_extras(used: list[str]) -> list[dict]:
    """标准分类 + 题库里实际出现但不在标准里的标签（归到「其他」组末尾）。"""
    known = set(ALL_TAGS)
    extras = sorted({t for t in used if t and t not in known})

    groups = [{"name": name, "tags": list(tags)} for name, tags in TAG_GROUPS]
    if extras:
        for group in groups:
            if group["name"] == "其他":
                group["tags"].extend(extras)
                break
    return groups
