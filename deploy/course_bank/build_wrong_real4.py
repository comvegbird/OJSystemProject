"""Replace placeholder wrong solutions with realistic typical mistakes (batch 4)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SOURCES = {
    'union_length': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(sum(data[2 + 2 * i] - data[1 + 2 * i] for i in range(n)))
''',
    'subarray_sum_count': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(n * (n + 1) // 2)
''',
    'remove_duplicates_sorted': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(data[0])
''',
    'merge_intervals': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(data[0])
''',
    'bracket_types': '''import sys
sys.stdin.buffer.read()
print('YES')
''',
    'fib_mod': '''import sys
n = int(sys.stdin.read().split()[0])
print(n % 1000000007)
''',
    'majority_element': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(max(data[1:1 + data[0]]))
''',
    'hanoi_moves': '''import sys
n = int(sys.stdin.read().split()[0])
print(2 * n)
''',
    'sliding_window_max': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, k = data[0], data[1]
print(sum(data[2:2 + n]))
''',
    'maze_reachable': '''import sys
sys.stdin.buffer.read()
print(1)
''',
    'task_schedule_profit': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n = data[0]
print(sum(data[2 + 2 * i] for i in range(n)))
''',
    'find_missing_number': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(data[0])
''',
    'maze_shortest_path': '''import sys
words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
print(n + m - 2)
''',
    'subset_sum_exists': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
n, target = data[0], data[1]
print(1 if sum(data[2:2 + n]) >= target else 0)
''',
    'jump_game_steps': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(data[0] - 1)
''',
    'min_stack_ops': '''import sys
lines = sys.stdin.read().splitlines()
q = int(lines[0].strip())
total = 0
for line in lines[1:1 + q]:
    parts = line.split()
    if parts[0] == 'push':
        total += int(parts[1])
print(total)
''',
    'word_search': '''import sys
words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
grid = ''.join(words[2:2 + n])
word = words[2 + n]
print(1 if all(char in grid for char in word) else 0)
''',
    'island_perimeter': '''import sys
words = sys.stdin.read().split()
n, m = int(words[0]), int(words[1])
grid = ''.join(words[2:2 + n])
print(4 * grid.count('1'))
''',
    'search_rotated': '''import sys
from bisect import bisect_left
data = list(map(int, sys.stdin.buffer.read().split()))
n, target = data[0], data[1]
values = data[2:2 + n]
index = bisect_left(values, target)
print(index if index < n and values[index] == target else -1)
''',
    'count_occurrences_sorted': '''import sys
data = list(map(int, sys.stdin.buffer.read().split()))
print(data[1])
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
