"""Create a placeholder wrong solution for every problem that has none.

Each generated program ignores the input and prints a fixed value that never
matches any expected output, so the judge must reject it on at least one case.
Replace these with problem-specific typical mistakes when time allows.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def pick_sentinel(outputs):
    for candidate in ('-123456789', '987654321', '0', '1', '-1'):
        if candidate not in outputs:
            return candidate
    return '123456789'


def main():
    bank = json.loads((ROOT / 'generated' / 'bank.json').read_text(encoding='utf-8'))
    target = ROOT / 'wrong'
    target.mkdir(exist_ok=True)
    created = 0
    for problem in bank:
        path = target / (problem['key'] + '.py')
        if path.exists():
            continue
        outputs = {case['output'].strip() for case in problem['cases']}
        sentinel = pick_sentinel(outputs)
        path.write_text(
            'import sys\n\n# 占位错误解法：忽略输入，输出固定错误值\n'
            'sys.stdin.buffer.read()\n'
            f'print({sentinel})\n',
            encoding='utf-8')
        created += 1
    print(f'created {created} placeholder wrong solutions')


if __name__ == '__main__':
    main()
