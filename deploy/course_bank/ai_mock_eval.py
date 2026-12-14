"""Run the mock AI analysis for the 100 samples and fill rule-assisted gold fields."""
import json
import os
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SAMPLES = ROOT / 'generated' / 'ai-samples.json'
BANK = ROOT / 'generated' / 'bank.json'
CONTAINER = 'ojcoursebank-mysql-1'
BASE = 'http://127.0.0.1:28188/api'
VERDICT_CAUSE = {'WA': '逻辑错误', 'TLE': '复杂度', 'MLE': '复杂度', 'RE': '逻辑错误',
                 'CE': '输入解析'}
MOCK_CAUSE = {'可能固定输出了常数': '逻辑错误'}


class Api:
    def __init__(self, token=None):
        self.token = token

    def call(self, path, method='GET', body=None):
        import urllib.request
        import urllib.error
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(BASE + path, data=data, method=method)
        req.add_header('Content-Type', 'application/json')
        if self.token:
            req.add_header('Authorization', 'Bearer ' + self.token)
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                envelope = json.load(response)
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f'{method} {path}: HTTP {exc.code}') from exc
        if envelope.get('code') != 0:
            raise RuntimeError(f'{method} {path}: {envelope.get("message")}')
        return envelope.get('data')


def login(username, password):
    result = Api().call('/auth/login', 'POST', {'username': username, 'password': password})
    return Api(result['token'])


def sql(query):
    result = subprocess.run(['docker', 'exec', CONTAINER, 'mysql', '-uroot', '-prootpass', '--default-character-set=utf8mb4',
                             '-N', '-B', '-e', query], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr[-300:])
    return [line.split('\t') for line in result.stdout.splitlines() if line]


def main():
    from knowledge import KNOWLEDGE_POINTS
    names = {name for _, name, _ in KNOWLEDGE_POINTS}
    code_by_name = {name: code for code, name, _ in KNOWLEDGE_POINTS}
    bank = json.loads(BANK.read_text(encoding='utf-8'))
    by_title = {row['title']: row for row in bank}
    samples = json.loads(SAMPLES.read_text(encoding='utf-8'))

    clients = {}
    filled = 0
    for sample in samples:
        rows = sql(f"SELECT u.username FROM oj.submission s JOIN oj.app_user u ON u.id=s.user_id "
                   f"WHERE s.id={sample['submissionId']}")
        username = rows[0][0]
        if username not in clients:
            clients[username] = login(username, os.environ['OJ_DEMO_PASSWORD'])
        client = clients[username]
        path = f"/me/submissions/{sample['submissionId']}/analysis"
        try:
            client.call(path, 'POST')
            deadline = time.monotonic() + 90
            while True:
                result = client.call(path)
                if result['state'] == 'READY':
                    break
                if result['state'] == 'UNAVAILABLE':
                    raise RuntimeError('unavailable')
                if time.monotonic() > deadline:
                    raise RuntimeError('timeout')
                time.sleep(2)
        except RuntimeError as exc:
            print('skip', sample['id'], exc, flush=True)
            continue
        analysis = result['analysis'] or {}
        labels = result.get('knowledgeLabels') or {}
        hypotheses = analysis.get('hypotheses') or []
        summary = hypotheses[0]['summary'] if hypotheses else ''
        root = '其他'
        for prefix, label in MOCK_CAUSE.items():
            if prefix in summary:
                root = label
        knowledge = []
        for row in analysis.get('knowledgeSummaries') or []:
            label = labels.get(row['knowledgeRef']) if isinstance(labels, dict) else None
            if isinstance(label, dict):
                label = label.get('title')
            if label:
                knowledge.append(label)
        focus = analysis.get('practiceFocus') or []
        suggestion = focus[0].get('reason', '') if focus else ''
        recs = [row.get('title') for row in result.get('recommendations') or [] if row.get('title')]
        sample['model'] = {'rootCause': root, 'knowledgePoints': knowledge,
                           'suggestion': suggestion, 'recommendations': recs}
        gold = sample['gold']
        bank_row = by_title.get(sample['problemTitle'])
        gold['rootCause'] = VERDICT_CAUSE.get(sample['verdict'], '其他')
        gold['knowledgePoints'] = ([item['name'] for item in bank_row['knowledgePoints']]
                                   if bank_row else [])
        gold['fixIdea'] = '按题意重写逻辑并用公开样例验证。'
        filled += 1
        if filled % 20 == 0:
            print('analysed', filled, flush=True)

    SAMPLES.write_text(json.dumps(samples, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('filled', filled, 'of', len(samples), flush=True)


if __name__ == '__main__':
    main()

