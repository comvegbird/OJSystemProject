import bisect
import sys

data = list(map(int, sys.stdin.buffer.read().split()))
jobs = sorted((data[i+1], data[i], data[i+2]) for i in range(1, len(data), 3))
ends = [job[0] for job in jobs]
dp = [0] * (len(jobs) + 1)
for i, (end, start, value) in enumerate(jobs):
    j = bisect.bisect_right(ends, start, 0, i)
    dp[i+1] = max(dp[i], dp[j] + value)
print(dp[-1])
