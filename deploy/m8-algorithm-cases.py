"""Course fixtures for the six reviewed error mechanisms in docs/W2/m8-ai-rubric.md."""
from dataclasses import dataclass
from textwrap import dedent


@dataclass(frozen=True)
class Case:
    slug: str
    title: str
    knowledge: str
    statement: str
    sample: tuple[str, str]
    hidden: tuple[str, str]
    corrected: str
    mistake: tuple[str, str]
    practice_title: str
    practice_statement: str
    practice_sample: tuple[str, str]
    verdict: str = "WA"
    time_limit: int = 1000

    @property
    def reference(self):
        return dedent(self.corrected).strip()

    @property
    def wrong(self):
        old, new = self.mistake
        assert self.reference.count(old) == 1
        return self.reference.replace(old, new)


BINARY_PRACTICE = """from bisect import bisect_left
x = int(input())
a = list(map(int, input().split()))
i = bisect_left(a, x)
print(i if i < len(a) else -1)
"""

CASES = [
    Case(
        "binary", "有序数组中查找目标", "二分查找闭区间与终止条件",
        "第一行一个整数 x，第二行是至少一个严格递增的整数。输出 x 的下标（从 0 开始），不存在则输出 -1。",
        ("7\n7", "0"), ("8\n2 4 8", "2"),
        """
        x = int(input())
        a = list(map(int, input().split()))
        lo, hi = 0, len(a) - 1
        result = -1
        while lo <= hi:
            mid = (lo + hi) // 2
            if a[mid] == x:
                result = mid
                break
            if a[mid] < x:
                lo = mid + 1
            else:
                hi = mid - 1
        print(result)
        """,
        ("while lo <= hi:", "while lo < hi:"),
        "查找第一个不小于目标的元素",
        "第一行一个整数 x，第二行至少一个非递减整数。输出第一个大于或等于 x 的下标（从 0 开始），不存在输出 -1。",
        ("7\n2 9 9", "1"),
    ),
    Case(
        "dp", "计算登楼梯的走法数", "动态规划的计数状态与相加转移",
        "输入整数 n（1 ≤ n ≤ 30）。每次走 1 或 2 阶，输出到第 n 阶的不同有序走法数。",
        ("3", "3"), ("8", "34"),
        """
        n = int(input())
        dp = [1] * (n + 1)
        for i in range(2, n + 1):
            dp[i] = dp[i - 1] + dp[i - 2]
        print(dp[n])
        """,
        ("dp[i - 1] + dp[i - 2]", "max(dp[i - 1], dp[i - 2])"),
        "可走一格或三格的路径计数",
        "输入 n（1 ≤ n ≤ 30）。每次向前 1 或 3 格，输出恰好到达 n 格的不同有序走法数。",
        ("4", "3"),
    ),
    Case(
        "knapsack", "一次性物品的最大价值", "0-1 背包一维压缩与倒序容量",
        "第一行 n 和容量 W。随后 n 行，每行是一个物品的正整数重量 w 和价值 v。每件物品最多选一次，输出容量内可得最大价值。",
        ("1 4\n2 3", "3"), ("2 7\n2 6\n3 8", "14"),
        """
        n, capacity = map(int, input().split())
        dp = [0] * (capacity + 1)
        for _ in range(n):
            weight, value = map(int, input().split())
            for c in range(capacity, weight - 1, -1):
                dp[c] = max(dp[c], dp[c - weight] + value)
        print(dp[capacity])
        """,
        ("range(capacity, weight - 1, -1)", "range(weight, capacity + 1)"),
        "每种砝码一枚能否恰好称重",
        "第一行 n 和目标重量 W，第二行 n 个正整数砝码重量。每枚最多用一次，能凑成 W 输出 YES，否则输出 NO。",
        ("1 4\n2", "NO"),
    ),
    Case(
        "greedy", "选择尽量多的不冲突活动", "区间调度的最早结束贪心",
        "输入 n，接着 n 行输入开始 s 和结束 e（s < e）。选择最多个互不重叠的半开区间 [s,e)，输出其数量。端点相接允许。",
        ("3\n0 10\n1 2\n2 3", "2"), ("4\n0 8\n1 2\n2 4\n4 5", "3"),
        """
        n = int(input())
        intervals = [tuple(map(int, input().split())) for _ in range(n)]
        end = -float('inf')
        count = 0
        for left, right in sorted(intervals, key=lambda pair: pair[1]):
            if left >= end:
                count += 1
                end = right
        print(count)
        """,
        ("lambda pair: pair[1]", "lambda pair: pair[0]"),
        "单会议室最多能安排多少场预约",
        "输入 n，接着 n 行给出预约开始 s 和结束 e。两场预约至少间隔一个时间单位清场。输出最多安排场数。",
        ("3\n0 9\n1 2\n3 4", "2"),
    ),
    Case(
        "sort", "批量排序整数", "比较排序最坏时间复杂度",
        "输入一行最多 4200 个整数，可能重复。按升序输出，元素用单个空格分隔。请在时限内处理逆序或接近逆序的大输入。",
        ("4 3 2 1", "1 2 3 4"),
        (" ".join(["1"] * 2100 + ["0"] * 2100), " ".join(["0"] * 2100 + ["1"] * 2100)),
        """
        a = list(map(int, input().split()))
        a.sort()
        print(*a)
        """,
        ("a.sort()", """for end in range(len(a) - 1, 0, -1):
    for j in range(end):
        if a[j] > a[j + 1]:
            a[j], a[j + 1] = a[j + 1], a[j]"""),
        "按分数排序并以编号处理并列",
        "输入 n，接着 n 行是考生编号和分数。按分数降序、同分按编号升序，输出编号。",
        ("3\n7 80\n2 80\n4 82", "4 2 7"), "TLE", 100,
    ),
    Case(
        "graph", "统计从起点可达的顶点数", "BFS 的发现时机与去重",
        "输入 n、边数 m 和起点 s，随后 m 行给出有向边 u v。顶点编号 1 到 n。输出从 s 可达的不同顶点数量（包含 s）。",
        ("4 4 1\n1 2\n1 3\n2 4\n3 4", "4"),
        ("5 5 1\n1 2\n1 3\n2 5\n3 5\n5 1", "4"),
        """
        from collections import deque
        n, m, s = map(int, input().split())
        adj = [[] for _ in range(n + 1)]
        for _ in range(m):
            u, v = map(int, input().split())
            adj[u].append(v)
        queue = deque([s])
        visited = {s}
        count = 0
        while queue:
            u = queue.popleft()
            count += 1
            for v in adj[u]:
                if v not in visited:
                    visited.add(v)
                    queue.append(v)
        print(count)
        """,
        ("    count += 1\n    for v in adj[u]:\n        if v not in visited:\n            visited.add(v)",
         "    visited.add(u)\n    count += 1\n    for v in adj[u]:\n        if v not in visited:"),
        "有向图中每个顶点的最少步数",
        "输入 n、m、起点 s 及 m 条有向边。输出按编号排列的最短步数，不可达输出 -1。",
        ("4 4 1\n1 2\n1 3\n2 4\n3 4", "0 1 1 2"),
    ),
]
