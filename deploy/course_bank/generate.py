"""Generate every expected output with the shipped reference and cross-check small cases."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

from cases import make_cases
from catalog import PROBLEMS
from knowledge import KP_GROUP, KP_NAME, PROBLEM_KP
from oracles import expected
from oracles_large import expected as expected_large

ROOT = Path(__file__).resolve().parent


def build():
    result = []
    checks = 0
    large_checks = 0
    for problem in PROBLEMS:
        reference = (ROOT / 'references' / (problem.key + '.py')).read_text(encoding='utf-8')
        cases = []
        started = time.monotonic()
        for category, input_data in make_cases(problem.key):
            assert len(input_data) <= 500000, (problem.key, category, len(input_data))
            run = subprocess.run([sys.executable, '-I', '-B', str(ROOT / 'references' / (problem.key + '.py'))],
                                 input=input_data, text=True, encoding='utf-8', capture_output=True, timeout=30, check=True)
            output = run.stdout.strip()
            assert len(output) <= 10000, (problem.key, category, len(output))
            # 用独立算法核对参考程序的输出，大规模用例单独计算，结果一致才写入题库。
            if category != 'large':
                actual = expected(problem.key, input_data)
                if output != actual:
                    raise AssertionError(f'{problem.key} {category}: reference={output!r} independent={actual!r} input={input_data!r}')
                checks += 1
            else:
                actual = expected_large(problem.key, input_data)
                if output != actual:
                    raise AssertionError(f'{problem.key} large: reference and independent algorithm disagree')
                large_checks += 1
            cases.append({'category': category, 'input': input_data, 'output': output})
        result.append({'key': problem.key, 'title': problem.title, 'statement': problem.marker + '\n' + problem.statement,
                       'difficulty': problem.difficulty, 'tags': list(problem.tags), 'visibility': 'public',
                       'timeLimitMs': problem.limit_ms, 'memoryLimitKb': 262144,
                       'knowledgePoints': [{'code': code, 'name': KP_NAME[code], 'group': KP_GROUP[code]}
                                           for code in PROBLEM_KP[problem.key]],
                       'reference': reference, 'cases': cases})
        print(f'{problem.key}: {len(cases)} cases; max input {max(len(c["input"]) for c in cases)} chars; '
              f'{time.monotonic()-started:.1f}s', flush=True)
    print(f'Independent cross-checks: {checks} small cases, {large_checks} large cases', flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'generated' / 'bank.json')
    args = parser.parse_args()
    bank = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(bank, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    print(f'Wrote restricted teacher-side fixture: {args.output}', flush=True)


if __name__ == '__main__':
    main()
