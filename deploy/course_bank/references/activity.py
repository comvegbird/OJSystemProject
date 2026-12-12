import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
intervals = sorted(((data[1 + 2*i], data[2 + 2*i]) for i in range(n)), key=lambda p: p[1])
last = -1
answer = 0
for start, end in intervals:
    if start >= last:
        answer += 1
        last = end
print(answer)
