"""Attach the formal knowledge points to an existing generated bank."""
import argparse
import json
from pathlib import Path

from knowledge import KP_GROUP, KP_NAME, PROBLEM_KP

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bank', type=Path, default=ROOT / 'generated' / 'bank.json')
    args = parser.parse_args()

    data = json.loads(args.bank.read_text(encoding='utf-8'))
    for problem in data:
        codes = PROBLEM_KP[problem['key']]
        problem['knowledgePoints'] = [
            {'code': code, 'name': KP_NAME[code], 'group': KP_GROUP[code]} for code in codes
        ]
    args.bank.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    print(f'updated {len(data)} problems with knowledge points')


if __name__ == '__main__':
    main()
