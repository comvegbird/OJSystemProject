import sys
from collections import Counter

text = sys.stdin.read().strip()
print(max(Counter(text).values()) if text else 0)
