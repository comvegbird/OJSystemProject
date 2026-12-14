import sys
tokens = sys.stdin.read().split()
print(sum(int(token) for token in tokens if token.lstrip('-').isdigit()))
