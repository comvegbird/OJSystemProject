import sys
text = sys.stdin.read().rstrip('\n')
print(1 if text == text[::-1] else 0)
