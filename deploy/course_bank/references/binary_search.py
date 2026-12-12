import bisect
import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, q = data[:2]
a = data[2:2 + n]
answers = []
for target in data[2 + n:2 + n + q]:
    i = bisect.bisect_left(a, target)
    answers.append(str(i + 1 if i < n and a[i] == target else -1))
print('\n'.join(answers))
