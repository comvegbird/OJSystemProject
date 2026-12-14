import sys
from collections import Counter

text = sys.stdin.read().strip()
counts = Counter(text)
answer = -1
for index, char in enumerate(text):
    if counts[char] == 1:
        answer = index
        break
print(answer)
