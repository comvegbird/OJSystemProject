import sys

text = sys.stdin.read().rstrip('\n')
normalized = [char.lower() for char in text if char.isalnum()]
print(1 if normalized == normalized[::-1] else 0)
