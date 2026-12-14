import sys
text = sys.stdin.read().strip()
best = 0
for center in range(len(text)):
    for left, right in ((center, center), (center, center + 1)):
        while left >= 0 and right < len(text) and text[left] == text[right]:
            left -= 1
            right += 1
        best = max(best, right - left - 1)
print(best)
