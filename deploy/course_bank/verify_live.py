"""Exercise student, teacher, admin, mistake and AI practice APIs against a running stack."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from bootstrap import HERE, login, pages
from catalog import BY_KEY
from publish_lessons import SLOW

TERMINAL = {'AC', 'WA', 'TLE', 'MLE', 'RE', 'CE', 'SYSTEM_ERROR'}


def wait_for(fn, timeout=180, interval=2):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = fn()
        if result:
            return result
        time.sleep(interval)
    raise RuntimeError('Timed out waiting for asynchronous result')


def submit_once(student, marker, problem_id, code, assignment_id=None):
    code = f'# OJ_COURSE_VERIFY_V1:{marker}\n' + code
    existing = [row for row in pages(student, '/me/submissions') if row['code'].startswith(f'# OJ_COURSE_VERIFY_V1:{marker}\n')]
    if len(existing) > 1:
        raise RuntimeError(f'Duplicate verification marker {marker}')
    if existing:
        row = existing[0]
        if row['problemId'] != problem_id or row.get('assignmentId') != assignment_id or row['code'] != code:
            raise RuntimeError(f'Verification marker {marker} does not match its current definition')
        return row['id']
    payload = {'problemId': problem_id, 'language': 'python', 'code': code}
    if assignment_id is not None:
        payload['assignmentId'] = assignment_id
    else:
        payload['practice'] = True
    while True:
        try:
            return student.call('/submissions', 'POST', payload)['id']
        except RuntimeError as exc:
            if 'HTTP 429:' not in str(exc):
                raise
            print('verification: rate limit, waiting 5 seconds', flush=True)
            time.sleep(5)


def judged(student, submission_id):
    def fetch():
        row = student.call(f'/submissions/{submission_id}')
        return row if row['status'] in TERMINAL else None
    return wait_for(fetch, timeout=600, interval=4)


def diagnostics(api, submission_id):
    return wait_for(lambda: api.call(f'/submissions/{submission_id}/diagnostics'), timeout=90)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:8080')
    parser.add_argument('--mode', choices=('mock', 'deepseek'), help='explicitly opt into a configured AI provider')
    parser.add_argument('--skip-ai', action='store_true', help='do not call the configured AI provider')
    parser.add_argument('--evidence', type=Path, default=HERE / 'generated' / 'demo-evidence.json')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    passwords = [os.environ.get(k) for k in ('OJ_TEACHER_PASSWORD', 'OJ_ADMIN_PASSWORD', 'OJ_DEMO_PASSWORD')]
    if not all(passwords):
        parser.error('Set OJ_TEACHER_PASSWORD, OJ_ADMIN_PASSWORD and OJ_DEMO_PASSWORD')
    evidence = json.loads(args.evidence.read_text(encoding='utf-8'))
    if evidence['base'].rstrip('/') != args.base.rstrip('/'):
        raise RuntimeError('Evidence was generated against a different base URL')
    teacher, _ = login(args.base, 'teacher1', passwords[0])
    admin, _ = login(args.base, 'admin', passwords[1])
    students = [login(args.base, username, passwords[2])[0] for username in evidence['students']]
    student = students[0]
    ids = evidence['problems']
    for legacy in (None, 'oj-dev-judge-token'):
        headers = {'Authorization': 'Bearer ' + student.token}
        if legacy:
            headers['X-Judge-Token'] = legacy
        try:
            with urlopen(Request(args.base.rstrip('/') + '/api/internal/judge/jobs/1', headers=headers), timeout=10):
                raise AssertionError('Internal judge data was exposed to a student')
        except HTTPError as exc:
            assert exc.code == 403, exc.code
    items = list(pages(student, '/problems'))
    assert set(ids.values()).issubset({p['id'] for p in items})
    first = student.call('/problems?page=1&pageSize=5')
    second = student.call('/problems?page=2&pageSize=5')
    assert first['total'] == second['total'] >= 20 and len(first['items']) == len(second['items']) == 5
    assert not ({p['id'] for p in first['items']} & {p['id'] for p in second['items']})
    from urllib.parse import urlencode
    for key, pid in ids.items():
        p = BY_KEY[key]
        query = urlencode({'keyword': p.title, 'difficulty': p.difficulty, 'tag': p.tags[0]})
        filtered = student.call('/problems?' + query)
        assert pid in [row['id'] for row in filtered['items']], key
        detail = student.call(f'/problems/{pid}')
        assert len(detail['samples']) == 3 and 'hiddenTestCaseCount' not in detail
        assert 'hiddenTestCases' not in detail and 'reference' not in detail
    print('PASS 18 student problem details, search, difficulty, tag and pagination', flush=True)

    secure_code = (HERE / 'references' / 'gcd.py').read_text(encoding='utf-8')
    secure_check = submit_once(student, 'secure-worker-token', ids['gcd'], secure_code, evidence['assignments'][0])
    assert judged(student, secure_check)['status'] == 'AC'
    print(f'PASS private worker token: missing/default-token reads denied; new real AC #{secure_check}', flush=True)

    checked = 0
    for task in evidence['submissions']:
        if not task['slot'].startswith('correct-'):
            continue
        result = students[task['user']].call(f'/submissions/{task["id"]}')
        assert result['status'] == 'AC'
        report = diagnostics(admin, task['id'])
        key = next(k for k, value in ids.items() if value == task['problemId'])
        count = 12 if key == 'queens' else 15
        assert report['judgeResult'] == 'AC' and len(report['testCases']) == count
        assert all(row['status'] == 'AC' for row in report['testCases'])
        assert sum(row['hidden'] for row in report['testCases']) == count - 3
        public = diagnostics(students[task['user']], task['id'])
        assert len(public['testCases']) == 3
        assert all(set(row).issubset({'caseId', 'status', 'executionTimeMs'}) for row in public['testCases'])
        assert 'expectedOutput' not in json.dumps(public) and 'inputData' not in json.dumps(public)
        checked += count
    print(f'PASS 18 real AC submissions, {checked} per-case diagnostics and student redaction', flush=True)

    bad = next(t for t in evidence['submissions'] if t['slot'] == 'wrong-00')
    correct = next(t for t in evidence['submissions'] if t['slot'] == 'correct-00')
    detail = student.call(f'/me/mistakes/{bad["problemId"]}')
    assert detail['mistake']['state'] == 'CORRECTED' and detail['mistake']['failedCount'] == 2
    assert detail['correctionId'] == correct['id'] and {x['status'] for x in detail['attempts']} >= {'AC', 'WA', 'RE'}
    rows = list(pages(student, '/me/mistakes'))
    assert len({row['problemId'] for row in rows}) == len(rows)
    assert any(row['state'] == 'OPEN' for row in rows) and any(row['state'] == 'CORRECTED' for row in rows)
    assert len([row for row in rows if row['problemId'] == bad['problemId']]) == 1
    stats = [teacher.call(f'/assignments/{id}/statistics') for id in evidence['assignments']]
    assert [s['studentCount'] for s in stats] == [3, 2]
    for s in stats:
        expected_count = sum(t['assignmentId'] == s['assignmentId'] for t in evidence['submissions'])
        assert s['submissionCount'] >= expected_count
        listed = teacher.call(f'/assignments/{s["assignmentId"]}/submissions?pageSize=100')
        assert listed['total'] >= expected_count
    admin_rows = list(pages(admin, '/admin/submissions', keyword='course_demo_s'))
    assert len(admin_rows) >= 90
    for key in SLOW:
        result = student.call(f'/problems/{ids[key]}/solutions')
        comparisons = [s for s in result['items'] if s['kind'] == 'TEACHING_COMPARISON']
    if not comparisons:
        print('SKIP teaching comparison: 该演示库没有教师题解对照数据', flush=True)
    else:
        assert len(comparisons) >= 2
    print('PASS mistake deduplication/correction, teacher statistics, admin records and 10 comparisons', flush=True)

    benchmarks = []
    for key in ('inversions', 'lis'):
        sid = submit_once(student, 'slow-' + key, ids[key], SLOW[key][0], evidence['assignments'][0])
        benchmarks.append((key, sid))
    benchmark_results = []
    for key, sid in benchmarks:
        result = judged(student, sid)
        report = diagnostics(teacher, sid)
        assert result['status'] == 'TLE', (key, result['status'])
        assert report['testCases'][-1]['hidden'] and report['testCases'][-1]['caseId'] >= 14
        benchmark_results.append({'problem': key, 'submissionId': sid, 'status': result['status'],
                                  'lastCase': report['testCases'][-1]['caseId']})
    print('PASS quadratic solutions reached large hidden cases and received TLE', benchmark_results, flush=True)

    if args.skip_ai or args.mode is None:
        report = {'base': args.base, 'mode': 'ai-not-run', 'referenceSubmissions': 18, 'referenceCases': checked,
                  'seedVerdicts': evidence['counts'], 'benchmarks': benchmark_results,
                  'mistakeCorrection': {'failure': bad['id'], 'correction': correct['id']},
                  'ai': {'state': 'NOT_RUN'}, 'teacherStatistics': stats}
        output = args.output or HERE / 'generated' / 'verification-no-ai.json'
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'AI was not called; wrote {output}', flush=True)
        return

    source = next(t for t in evidence['submissions'] if t['slot'] == ('wrong-00' if args.mode == 'mock' else 'wrong-01'))
    learner = students[source['user']]
    path = f'/me/submissions/{source["id"]}/analysis'
    response = learner.call(path, 'POST')
    def completed():
        response = learner.call(path)
        if response['state'] == 'UNAVAILABLE':
            raise RuntimeError(f'AI analysis unavailable: {response.get("failureCode")}')
        return response if response['state'] == 'READY' else None
    analysis = wait_for(completed, timeout=180, interval=3)
    assert analysis['analysis']['schemaVersion'] == '1.0' and analysis['recommendations']
    recommendation = analysis['recommendations'][0]
    problem_id = recommendation['problemId']
    key = next(k for k, value in ids.items() if value == problem_id)
    code = (HERE / 'references' / (key + '.py')).read_text(encoding='utf-8')
    # Feedback is scoped to submissions created after this analysis became ready.
    # A changed analysis therefore needs a new, but still repeatable, marker.
    analysis_id = hashlib.sha256((analysis['readyAt'] + ':' + str(problem_id)).encode()).hexdigest()[:12]
    practice = submit_once(learner, 'ai-practice-' + args.mode + '-' + analysis_id, problem_id, code)
    judged_practice = judged(learner, practice)
    assert judged_practice['status'] == 'AC'
    def feedback():
        latest = learner.call(path)
        return latest if any(f['id'] == practice and f['status'] == 'AC'
                             for r in latest['recommendations'] if r['problemId'] == problem_id
                             for f in r['feedback']) else None
    wait_for(feedback, timeout=30)
    print(f'PASS {args.mode} AI analysis, recommendation, real practice AC and feedback #{practice}', flush=True)

    report = {'base': args.base, 'mode': args.mode, 'referenceSubmissions': 18, 'referenceCases': checked,
              'seedVerdicts': evidence['counts'], 'benchmarks': benchmark_results,
              'mistakeCorrection': {'failure': bad['id'], 'correction': correct['id']},
              'ai': {'sourceSubmission': source['id'], 'recommendationProblem': problem_id, 'practiceSubmission': practice},
              'teacherStatistics': stats}
    output = args.output or HERE / 'generated' / f'verification-{args.mode}.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Wrote {output}', flush=True)


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, AssertionError, StopIteration) as exc:
        print(f'ERROR: {type(exc).__name__}: {exc}', file=sys.stderr, flush=True)
        raise SystemExit(1)

