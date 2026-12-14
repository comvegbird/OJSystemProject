"""Replace placeholder wrong solutions with realistic typical mistakes (batch 2)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SOURCES = {
    'weighted_activity': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
rows = sorted(((data[1 + 3 * i], data[2 + 3 * i], data[3 + 3 * i]) for i in range(n)),
              key=lambda row: -row[2])
chosen = []
total = 0
for start, stop, value in rows:
    if all(stop <= s or start >= e for s, e, _ in chosen):
        chosen.append((start, stop, value))
        total += value
print(total)
''',
    'combination_mod': '''import sys
n, k = map(int, sys.stdin.read().split())
print(pow(2, n, 1000000007))
''',
    'combination_sum_count': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, amount = data[0], data[1]
coins = data[2:2 + n]
dp = [0] * (amount + 1)
dp[0] = 1
for value in range(1, amount + 1):
    for coin in coins:
        if value >= coin:
            dp[value] += dp[value - coin]
print(dp[amount])
''',
    'house_robber': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(sum(data[1:1 + data[0]]))
''',
    'matrix_min_path': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
dp = [0] * m
for i in range(n):
    for j in range(m):
        value = data[2 + i * m + j]
        if i == 0 and j == 0:
            dp[j] = value
        elif i == 0:
            dp[j] = dp[j - 1] + value
        else:
            dp[j] = dp[j] + value
print(dp[m - 1])
''',
    'edit_distance': '''import sys
lines = sys.stdin.read().splitlines()
a = lines[0] if lines else ''
b = lines[1] if len(lines) > 1 else ''
n, m = len(a), len(b)
dp = [[0] * (m + 1) for _ in range(n + 1)]
for i in range(n + 1):
    dp[i][0] = i
for j in range(m + 1):
    dp[0][j] = j
for i in range(1, n + 1):
    for j in range(1, m + 1):
        if a[i - 1] == b[j - 1]:
            dp[i][j] = dp[i - 1][j - 1]
        else:
            dp[i][j] = 1 + min(dp[i - 1][j], dp[i][j - 1])
print(dp[n][m])
''',
    'lcs_length': '''import sys
lines = sys.stdin.read().splitlines()
a = lines[0] if lines else ''
b = lines[1] if len(lines) > 1 else ''
print(len(set(a) & set(b)))
''',
    'triangle_min_path': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
rows = []
index = 1
for i in range(n):
    rows.append(data[index:index + i + 1])
    index += i + 1
position = 0
total = rows[0][0]
for i in range(1, n):
    if position + 1 < len(rows[i]) and rows[i][position + 1] < rows[i][position]:
        position += 1
    total += rows[i][position]
print(total)
''',
    'word_break': '''import sys
words = sys.stdin.read().split()
k = int(words[0])
dictionary = sorted(set(words[1:1 + k]), key=len, reverse=True)
text = words[1 + k] if len(words) > 1 + k else ''
index = 0
while index < len(text):
    for word in dictionary:
        if text.startswith(word, index):
            index += len(word)
            break
    else:
        break
print(1 if index == len(text) else 0)
''',
    'longest_palindromic_subseq': '''import sys
text = sys.stdin.read().strip()
best = 0
for center in range(len(text)):
    for left, right in ((center, center), (center, center + 1)):
        while left >= 0 and right < len(text) and text[left] == text[right]:
            left -= 1
            right += 1
        best = max(best, right - left - 1)
print(best)
''',
    'max_product_subarray': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
values = data[1:1 + data[0]]
best = current = values[0]
for value in values[1:]:
    current = max(value, current * value)
    best = max(best, current)
print(best)
''',
    'generate_parentheses_count': '''import sys
n = int(sys.stdin.read().split()[0])
print(pow(2, n, 1000000007) if n else 1)
''',
    'max_frequency_char': '''import sys
text = sys.stdin.read().strip()
print(len(set(text)))
''',
    'longest_common_prefix': '''import sys
words = sys.stdin.read().split()
k = int(words[0])
strings = words[1:1 + k]
print(min(len(s) for s in strings) if strings else 0)
''',
    'palindrome_normalize': '''import sys
text = sys.stdin.read().rstrip('\\n')
print(1 if text == text[::-1] else 0)
''',
    'longest_same_char_run': '''import sys
text = sys.stdin.read().strip()
print(text.count(text[0]) if text else 0)
''',
    'count_vowels': '''import sys
text = sys.stdin.read().strip()
print(sum(1 for char in text if char.isalpha()))
''',
    'string_rotation_check': '''import sys
lines = sys.stdin.read().splitlines()
a = lines[0] if lines else ''
b = lines[1] if len(lines) > 1 else ''
print(1 if sorted(a) == sorted(b) else 0)
''',
    'valid_anagram': '''import sys
lines = sys.stdin.read().splitlines()
a = lines[0] if lines else ''
b = lines[1] if len(lines) > 1 else ''
print(1 if set(a) == set(b) else 0)
''',
    'valid_sudoku': '''import sys
rows = [line.strip() for line in sys.stdin.read().splitlines() if line.strip()][:9]
ok = True
for row in rows:
    digits = [char for char in row if char != '.']
    if len(digits) != len(set(digits)):
        ok = False
print(1 if ok else 0)
''',
    'count_words': '''import sys
text = sys.stdin.read().strip()
print(text.count(' ') + 1 if text else 0)
''',
    'count_uppercase': '''import sys
text = sys.stdin.read().strip()
print(sum(1 for char in text if 'a' <= char <= 'z'))
''',
    'count_char': '''import sys
lines = sys.stdin.read().splitlines()
text = lines[0] if lines else ''
char = lines[1] if len(lines) > 1 else ''
print(text.lower().count(char.lower()) if char else 0)
''',
    'first_position': '''import sys
lines = sys.stdin.read().splitlines()
text = lines[0] if lines else ''
char = lines[1] if len(lines) > 1 else ''
print(text.rfind(char) if char else -1)
''',
    'reverse_number': '''import sys
n = sys.stdin.read().split()[0]
print(n[::-1])
''',
}


def main():
    bank = {problem['key'] for problem in json.loads(
        (ROOT / 'generated' / 'bank.json').read_text(encoding='utf-8'))}
    replaced = 0
    for key, source in SOURCES.items():
        if key not in bank:
            print('skip unknown', key)
            continue
        (ROOT / 'wrong' / (key + '.py')).write_text(source, encoding='utf-8')
        replaced += 1
    print(f'replaced {replaced} wrong solutions')


if __name__ == '__main__':
    main()
