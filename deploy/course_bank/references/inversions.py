import sys

a = list(map(int, sys.stdin.buffer.read().split()))[1:]

def count(values):
    if len(values) < 2:
        return values, 0
    mid = len(values) // 2
    left, x = count(values[:mid])
    right, y = count(values[mid:])
    merged = []
    i = j = 0
    total = x + y
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            total += len(left) - i
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged, total

print(count(a)[1])
