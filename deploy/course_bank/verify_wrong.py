"""Check that every shipped wrong solution is rejected by at least one case."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bank', type=Path, default=ROOT / 'generated' / 'bank.json')
    args = parser.parse_args()

    bank = json.loads(args.bank.read_text(encoding='utf-8'))
    checks = 0
    failures = []
    for problem in bank:
        wrong = ROOT / 'wrong' / (problem['key'] + '.py')
        if not wrong.exists():
            continue
        checks += 1
        missed = 0
        for case in problem['cases']:
            run = subprocess.run([sys.executable, '-I', '-B', str(wrong)],
                                 input=case['input'], text=True, encoding='utf-8',
                                 capture_output=True, timeout=30)
            if run.returncode != 0 or run.stdout.strip() != case['output'].strip():
                break
            missed += 1
        else:
            failures.append(problem['key'])

    print(f'checked {checks} wrong solutions, rejected {checks - len(failures)}')
    if failures:
        print('wrong solutions that passed every case: ' + ', '.join(failures))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
