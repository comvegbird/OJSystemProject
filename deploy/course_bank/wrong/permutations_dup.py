import sys
text = sys.stdin.read().strip()
print(pow(2, len(text), 1000000007))
