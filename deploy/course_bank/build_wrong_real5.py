"""Replace the remaining placeholder wrong solutions (batch 5)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SOURCES = {
    'pow_mod': '''import sys
a, b, m = map(int, sys.stdin.read().split())
print(a * b % m)
''',
    'permutations_dup': '''import sys
text = sys.stdin.read().strip()
print(pow(2, len(text), 1000000007))
''',
    'max_consecutive_ones': '''import sys
print(sys.stdin.read().strip().count('1'))
''',
    'rpn_eval': '''import sys
tokens = sys.stdin.read().split()
print(sum(int(token) for token in tokens if token.lstrip('-').isdigit()))
''',
    'first_unique_char': '''import sys
sys.stdin.buffer.read()
print(0)
''',
    'permutation_sequence': '''import sys
n, k = map(int, sys.stdin.read().split())
print(''.join(str(value) for value in range(n, 0, -1)))
''',
    'product_except_self': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
values = data[1:1 + n]
product = 1
for value in values:
    product *= value
print(sum(product // value for value in values) % 1000000007)
''',
    'rotate_matrix_diagonal': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(sum(data[1 + i * n + i] for i in range(n)))
''',
    'maze_path_count': '''import sys
words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
dp = [[1] * m for _ in range(n)]
for i in range(1, n):
    for j in range(1, m):
        dp[i][j] = dp[i - 1][j] + dp[i][j - 1]
print(dp[-1][-1] % 1000000007)
''',
    'interval_intersection_count': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(n * (n - 1) // 2)
''',
    'count_bits_sum': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(data[0])
''',
    'window_max_sum': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, k = data[0], data[1]
print(max(data[2:2 + n]) * k)
''',
    'longest_consecutive': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(data[0])
''',
    'stock_max_profit': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
values = data[1:1 + data[0]]
print(max(values) - min(values))
''',
    'matrix_boundary_sum': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, m = data[0], data[1]
print(sum(data[2:2 + n * m]))
''',
    'lru_cache_hits': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(data[1])
''',
    'third_max': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(max(data[1:1 + data[0]]))
''',
    'subarray_sum_divisible_k': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(data[0])
''',
    'kth_smallest_matrix': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(data[3])
''',
    'digit_sum': '''import sys
n = int(sys.stdin.read().split()[0])
print(n % 10)
''',
    'perfect_square_check': '''import sys
n = int(sys.stdin.read().split()[0])
print(1 if n % 2 == 0 else 0)
''',
    'prime_factor_count': '''import sys
n = int(sys.stdin.read().split()[0])
print(n.bit_length())
''',
    'hamming_distance': '''import sys
a, b = map(int, sys.stdin.read().split())
print(a + b)
''',
    'array_range': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(max(data[1:1 + data[0]]))
''',
    'is_arithmetic': '''import sys
sys.stdin.buffer.read()
print(1)
''',
    'reverse_equal': '''import sys
sys.stdin.buffer.read()
print(0)
''',
    'binary_gap': '''import sys
n = int(sys.stdin.read().split()[0])
print(n % 2)
''',
    'even_sum': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(sum(data[1:1 + data[0]]))
''',
    'count_negative': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(data[0])
''',
    'max_of_three': '''import sys
a, b, c = map(int, sys.stdin.read().split())
print(a + b + c)
''',
    'digit_sum_divisible_three': '''import sys
n = int(sys.stdin.read().split()[0])
print(1 if n % 3 == 0 else 0)
''',
    'count_multiples': '''import sys
n, k = map(int, sys.stdin.read().split())
print(k)
''',
    'triangle_valid': '''import sys
sys.stdin.buffer.read()
print(1)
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
