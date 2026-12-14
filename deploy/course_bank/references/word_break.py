import sys

words = sys.stdin.read().split()
k = int(words[0])
dictionary = set(words[1:1 + k])
text = words[1 + k] if len(words) > 1 + k else ''
max_len = max((len(word) for word in dictionary), default=0)
n = len(text)
dp = [False] * (n + 1)
dp[0] = True
for i in range(1, n + 1):
    for length in range(1, min(max_len, i) + 1):
        if dp[i - length] and text[i - length:i] in dictionary:
            dp[i] = True
            break
print(1 if dp[n] else 0)
