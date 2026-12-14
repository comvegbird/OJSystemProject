import sys

data = list(map(int, sys.stdin.buffer.read().split()))
n, target = data[0], data[1]
values = data[2:2 + n]
left, right = 0, n - 1
answer = -1
while left <= right:
    middle = (left + right) // 2
    if values[middle] == target:
        answer = middle
        break
    if values[left] <= values[middle]:
        if values[left] <= target < values[middle]:
            right = middle - 1
        else:
            left = middle + 1
    else:
        if values[middle] < target <= values[right]:
            left = middle + 1
        else:
            right = middle - 1
print(answer)
