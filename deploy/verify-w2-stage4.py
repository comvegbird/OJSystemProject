"""Run the W2 stage 4 acceptance checks against an isolated Compose project."""
import base64
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen


API = os.environ.get('W2_TEST_API', 'http://127.0.0.1:8080/api')
RABBIT = os.environ.get('W2_TEST_RABBIT', 'http://127.0.0.1:15672/api')
RABBIT_HEADERS = {'Authorization': 'Basic ' + base64.b64encode(b'oj:ojpass').decode()}
INTERNAL = {'X-Judge-Token': os.environ.get('JUDGE_SERVICE_TOKEN', '')}
ANSWER = 'print(sum(map(int, input().split())))'
TERMINAL = {'AC', 'WA', 'TLE', 'MLE', 'RE', 'CE', 'SYSTEM_ERROR'}


def request(url, *, method='GET', body=None, headers=None, expected=200):
    payload = None if body is None else json.dumps(body).encode()
    req = Request(url, data=payload, headers={'Content-Type': 'application/json', **(headers or {})}, method=method)
    try:
        with urlopen(req, timeout=12) as response:
            assert response.status == expected, (url, response.status, expected)
            return json.loads(response.read() or b'null')
    except HTTPError as exc:
        if exc.code != expected:
            raise
        return json.loads(exc.read() or b'null')


def api(path, *, method='GET', body=None, headers=None, expected=200):
    return request(API + path, method=method, body=body, headers=headers, expected=expected).get('data')


def compose(*args, env=None):
    result = subprocess.run(['docker', 'compose', *args], text=True, capture_output=True, check=False,
                            timeout=90, env=dict(os.environ, **(env or {})))
    if result.returncode:
        raise RuntimeError(f"docker compose {args[0]} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def sql(statement):
    return compose('exec', '-T', '-e', 'MYSQL_PWD=ojpass', 'mysql', 'mysql', '-uoj', '-NB', 'oj', '-e', statement)


def job(submission):
    row = sql(f"SELECT id,status,version,retry_count FROM judge_job WHERE submission_id={submission}").split('\t')
    return {'id': int(row[0]), 'status': row[1], 'version': int(row[2]), 'retries': int(row[3])}


def cache(submission):
    raw = compose('exec', '-T', 'redis', 'redis-cli', '--raw', 'GET', f'oj:submission:{submission}:status')
    return json.loads(raw) if raw else None


def events(submission, event_type):
    rows = sql(f"SELECT status,retry_count FROM outbox_event WHERE aggregate_id={submission} "
               f"AND event_type='{event_type}' ORDER BY id")
    return [row.split('\t') for row in rows.splitlines()]


def wait_for(label, read, accept=bool, timeout=65):
    deadline = time.monotonic() + timeout
    while True:
        value = read()
        if accept(value):
            return value
        if time.monotonic() >= deadline:
            raise AssertionError(f'{label} timed out, last result: {value}')
        time.sleep(0.35)


def login(username):
    token = api('/auth/login', method='POST', body={'username': username, 'password': '123456'})['token']
    return {'Authorization': f'Bearer {token}'}


def submit(headers, code, problem=1):
    result = api('/submissions', method='POST', body={'problemId': problem, 'language': 'python', 'code': code},
                 headers=headers)
    assert result['status'] == 'PENDING', result
    return result['id']


def verdict(headers, submission, expected):
    result = wait_for(f'{submission} terminal verdict', lambda: api(f'/submissions/{submission}', headers=headers),
                      lambda item: item['status'] in TERMINAL)
    assert result['status'] == expected, result
    job_row = job(submission)
    assert job_row['status'] == expected, job_row
    wait_for('Redis state', lambda: cache(submission),
             lambda entry: entry and entry['status'] == expected and entry['version'] == job_row['version'])
    return result, job_row


def report(headers, submission, expected):
    result = wait_for(f'{submission} MongoDB diagnostic',
                      lambda: api(f'/submissions/{submission}/diagnostics', headers=headers))
    assert result['judgeResult'] == expected, result
    return result


def rabbit(path, *, method='GET', body=None, expected=200):
    return request(RABBIT + path, method=method, body=body, headers=RABBIT_HEADERS, expected=expected)


def check_verdicts(student):
    examples = {
        'AC': ANSWER,
        'WA': 'print(0)',
        'TLE': 'import time\ntime.sleep(3)',
        'RE': "raise ValueError('acceptance fixture')",
        'CE': 'def invalid(:',
        'MLE': 'buf = bytearray(256 * 1024 * 1024)',
    }
    accepted = None
    for status, code in examples.items():
        submission = submit(student, code)
        detail, row = verdict(student, submission, status)
        diagnostic = report(student, submission, status)
        cases = diagnostic['testCases']
        assert len(cases) == 1 and cases[0]['caseId'] == 1 and 'output' not in cases[0], cases
        assert diagnostic['diagnostics'].get('errorType') == (None if status == 'AC' else status), diagnostic
        assert row['version'] == 2 and row['retries'] == 0, row
        assert events(submission, 'CODE_JUDGE') == [['SENT', '0']]
        if status == 'AC':
            assert detail['timeUsedMs'] > 0 and detail['memoryKb'] > 0, detail
            mongo_report = compose('exec', '-T', 'mongodb', 'mongosh', '--quiet', 'oj', '--eval',
                                   f'const d=db.judge_diagnostics.findOne({{submissionId:{submission}}}); '
                                   'print(JSON.stringify({count:d.testCases.length, hidden:d.testCases.filter(c=>c.hidden).length}));')
            assert json.loads(mongo_report.splitlines()[-1]) == {'count': 3, 'hidden': 2}, mongo_report
            accepted = submission
        print(f'PASS Docker {status} submission={submission} job={row["id"]} version={row["version"]} '
              f'time_ms={detail.get("timeUsedMs")} memory_kb={detail.get("memoryKb")} retries={row["retries"]}', flush=True)
    return accepted


def check_duplicate(student, submission):
    before = job(submission)
    job_id = before['id']
    payload = sql(f"SELECT payload FROM outbox_event WHERE aggregate_id={submission} AND event_type='CODE_JUDGE'")
    result = rabbit('/exchanges/%2F/oj.judge.exchange/publish', method='POST',
                    body={'properties': {'delivery_mode': 2}, 'routing_key': 'judge.execute',
                          'payload': payload, 'payload_encoding': 'string'})
    assert result['routed'], result
    wait_for('worker deduplicated real broker delivery', lambda: compose('logs', '--no-color', 'judge-worker'),
             lambda log: f'Ignored duplicate or stale delivery for job={job_id} attempt=0' in log)
    token = sql(f'SELECT execution_token FROM judge_job WHERE id={job_id}')
    path = f'/internal/judge/jobs/{job_id}/result'
    duplicate = api(path, method='POST', headers=INTERNAL,
                    body={'jobId': job_id, 'executionToken': token, 'status': 'AC', 'timeUsedMs': 999})
    assert duplicate['duplicate']
    api(path, method='POST', headers=INTERNAL, expected=409,
        body={'jobId': job_id, 'executionToken': token, 'status': 'WA'})
    assert job(submission) == before
    assert api(f'/submissions/{submission}', headers=student)['timeUsedMs'] != 999
    assert events(submission, 'JUDGE_DIAGNOSTICS') == [['SENT', '0']]
    print(f'PASS duplicate RabbitMQ delivery and repeated result are idempotent job={job_id}', flush=True)


def check_process_limits(student):
    source = '''import os
import resource
assert os.getuid() == 65534
assert len(os.sched_getaffinity(0)) == 1
assert resource.getrlimit(resource.RLIMIT_CPU) == (1, 2)
assert resource.getrlimit(resource.RLIMIT_AS) == (64 * 1024 * 1024,) * 2
assert resource.getrlimit(resource.RLIMIT_NPROC) == (32, 32)
assert resource.getrlimit(resource.RLIMIT_FSIZE) == (64 * 1024,) * 2
assert os.statvfs('/tmp').f_blocks * os.statvfs('/tmp').f_frsize == 16 * 1024 * 1024
''' + ANSWER
    submission = submit(student, source)
    verdict(student, submission, 'AC')
    report(student, submission, 'AC')
    print(f'PASS process limits observed inside Docker user=65534 cpu_affinity=1 cpu_seconds=1/2 '
          f'address_space=64MiB processes=32 output=64KiB tmpfs=16MiB submission={submission}', flush=True)
    for label, source, status in (
        ('CPU deadline', 'while True: pass', 'TLE'),
        ('address-space limit', 'buf = bytearray(256 * 1024 * 1024)', 'MLE'),
        ('output limit', "print('x' * 70000)", 'RE'),
    ):
        submission = submit(student, source)
        verdict(student, submission, status)
        report(student, submission, status)
        print(f'PASS Docker {label} submission={submission} verdict={status}', flush=True)


def check_worker_exit(student):
    # Extend the seeded problem's limit so the acceptance runner can stop an active worker deterministically.
    sql('UPDATE problem SET time_limit_ms=8000 WHERE id=2')
    submission = submit(student, "import time\ntime.sleep(2)\nprint('YES' if int(input()) % 2 else 'NO')", problem=2)
    active = wait_for('job claimed by worker', lambda: job(submission), lambda row: row['status'] == 'RUNNING')
    job_id = active['id']
    token = sql(f'SELECT execution_token FROM judge_job WHERE id={job_id}')
    scope = os.environ['COMPOSE_PROJECT_NAME']
    sandbox = wait_for('running Docker sandbox', lambda: subprocess.check_output(
        ['docker', 'ps', '-q', '--filter', f'label=oj.judge.scope={scope}'], text=True).split())
    inspect = json.loads(subprocess.check_output(['docker', 'inspect', sandbox[0]], text=True))[0]
    config = inspect['HostConfig']
    assert inspect['Config']['User'] == '65534:65534' and config['NetworkMode'] == 'none'
    assert config['ReadonlyRootfs'] and config['Memory'] == 64 * 1024 * 1024 and config['MemorySwap'] == config['Memory']
    assert config['NanoCpus'] == 1_000_000_000 and config['PidsLimit'] == 32 and config['CapDrop'] == ['ALL']
    assert 'no-new-privileges' in config['SecurityOpt'] and 'size=16m' in config['Tmpfs']['/tmp']
    assert all(mount['Type'] in ('volume', 'tmpfs') and mount['Destination'] in ('/work', '/tmp')
               for mount in inspect['Mounts'])
    print('PASS Docker sandbox config user=65534 network=none cpu=1 memory=64MiB pids=32 read_only=true '
          'bounded_tmpfs=16MiB no_host_mounts=true', flush=True)
    compose('stop', '-t', '0', 'judge-worker')
    try:
        wait_for('expired lease rescheduled', lambda: job(submission),
                 lambda row: row['status'] == 'PENDING' and row['retries'] == 1, timeout=35)
        api(f'/internal/judge/jobs/{job_id}/result', method='POST', headers=INTERNAL, expected=409,
            body={'jobId': job_id, 'executionToken': token, 'status': 'WA'})
    finally:
        compose('start', 'judge-worker')
    _, recovered = verdict(student, submission, 'AC')
    assert recovered['retries'] == 1 and recovered['version'] == 4, recovered
    report(student, submission, 'AC')
    print(f'PASS abrupt Worker stop, lease expiry, stale result rejected, recovered AC submission={submission} '
          f'version={recovered["version"]} retries={recovered["retries"]}', flush=True)


def check_rabbit_failure(student):
    compose('stop', 'rabbitmq')
    try:
        submission = submit(student, ANSWER)
        pending = wait_for('RabbitMQ outage retained outbox', lambda: events(submission, 'CODE_JUDGE'),
                           lambda rows: rows and rows[0][0] == 'PENDING' and int(rows[0][1]) > 0)
        assert job(submission)['status'] == 'PENDING'
    finally:
        compose('start', 'rabbitmq')
    verdict(student, submission, 'AC')
    assert events(submission, 'CODE_JUDGE')[0][0] == 'SENT'
    report(student, submission, 'AC')
    print(f'PASS RabbitMQ outage outbox=PENDING retries={pending[0][1]}, recovery outbox=SENT '
          f'submission={submission} verdict=AC', flush=True)


def check_unroutable(student):
    path = '/bindings/%2F/e/oj.judge.exchange/q/oj.judge.queue'
    binding = next(entry for entry in rabbit(path) if entry['routing_key'] == 'judge.execute')
    rabbit(f'{path}/{quote(binding["properties_key"], safe="")}', method='DELETE', expected=204)
    try:
        submission = submit(student, ANSWER)
        pending = wait_for('unroutable message retained', lambda: events(submission, 'CODE_JUDGE'),
                           lambda rows: rows and rows[0][0] == 'PENDING' and int(rows[0][1]) > 0)
        assert job(submission)['status'] == 'PENDING'
    finally:
        rabbit(path, method='POST', body={'routing_key': 'judge.execute', 'arguments': {}}, expected=201)
    verdict(student, submission, 'AC')
    assert events(submission, 'CODE_JUDGE')[0][0] == 'SENT'
    report(student, submission, 'AC')
    print(f'PASS unroutable publish retained outbox retries={pending[0][1]}, restored route submission={submission}',
          flush=True)


def check_mongo_failure(student):
    compose('stop', 'mongodb')
    try:
        submission = submit(student, ANSWER)
        _, before = verdict(student, submission, 'AC')
        assert api(f'/submissions/{submission}/diagnostics', headers=student) is None
        pending = wait_for('durable diagnostics compensation', lambda: events(submission, 'JUDGE_DIAGNOSTICS'),
                           lambda rows: rows and rows[0][0] == 'PENDING' and int(rows[0][1]) > 0)
    finally:
        compose('start', 'mongodb')
    report(student, submission, 'AC')
    assert job(submission) == before
    assert events(submission, 'CODE_JUDGE') == [['SENT', '0']]
    print(f'PASS MongoDB outage preserved MySQL and Redis AC, diagnostics retried without rejudge '
          f'submission={submission} retries={pending[0][1]}', flush=True)


def check_exhausted(student):
    invalid_image = os.environ.get('W2_TEST_INVALID_JUDGE_IMAGE', 'redis:7-alpine')
    compose('up', '-d', '--no-deps', '--force-recreate', 'judge-worker', env={'JUDGE_IMAGE': invalid_image})
    try:
        submission = submit(student, ANSWER)
        _, failed = verdict(student, submission, 'SYSTEM_ERROR')
        assert failed['retries'] == 3, failed
        assert len(events(submission, 'CODE_JUDGE')) == 3
        wait_for('dead letter published', lambda: events(submission, 'JUDGE_FAILED'),
                 lambda rows: rows and rows[0][0] == 'SENT')
        dead_letters = rabbit('/queues/%2F/oj.judge.dlq/get', method='POST',
                              body={'count': 50, 'ackmode': 'ack_requeue_true', 'encoding': 'auto'})
        assert any(json.loads(message['payload']).get('jobId') == failed['id'] for message in dead_letters)
        report(student, submission, 'SYSTEM_ERROR')
    finally:
        compose('up', '-d', '--no-deps', '--force-recreate', 'judge-worker')
    print(f'PASS bounded infrastructure retries and real RabbitMQ DLQ submission={submission} '
          f'job={failed["id"]} attempts={failed["retries"]} status=SYSTEM_ERROR', flush=True)


def main():
    if not os.environ.get('COMPOSE_PROJECT_NAME'):
        raise SystemExit('Set COMPOSE_PROJECT_NAME to the isolated acceptance project.')
    print(f'Started (UTC) {datetime.now(timezone.utc).isoformat(timespec="seconds")}', flush=True)
    print(subprocess.check_output(['docker', 'version', '--format', 'Docker {{.Server.Version}} {{.Server.Os}}'],
                                  text=True).strip(), flush=True)
    print(subprocess.check_output(['docker', 'compose', 'version'], text=True).strip(), flush=True)
    health = wait_for('all middleware healthy', lambda: api('/health'),
                      lambda item: all(item.get(name) == 'UP' for name in ('database', 'redis', 'mongodb', 'rabbitmq')))
    print('Middleware', json.dumps(health, ensure_ascii=False, sort_keys=True), flush=True)
    first = login('student1')
    second = login('student2')
    accepted = check_verdicts(first)
    check_process_limits(first)
    check_duplicate(first, accepted)
    check_worker_exit(second)
    check_rabbit_failure(second)
    check_unroutable(second)
    check_mongo_failure(second)
    check_exhausted(second)
    print(f'Stage 4 acceptance PASS (UTC) {datetime.now(timezone.utc).isoformat(timespec="seconds")}', flush=True)


if __name__ == '__main__':
    main()
