"""Fault and consistency checks for the disposable W2 Compose project."""
import argparse
import json
import os
import runpy
import subprocess
import time
import traceback
from datetime import datetime, timezone
from http.client import RemoteDisconnected
from pathlib import Path
from urllib.error import HTTPError, URLError


os.environ['W2_TEST_API'] = 'http://127.0.0.1:28080/api'
os.environ['W2_TEST_RABBIT'] = 'http://127.0.0.1:25672/api'
os.environ['W2_TEST_INVALID_JUDGE_IMAGE'] = 'redis:7.4.12-alpine'
stage = runpy.run_path(str(Path(__file__).with_name('verify-w2-stage4.py')))
api, rabbit, sql, job, events, wait_for, submit, verdict, report, login = (
    stage[name] for name in ('api', 'rabbit', 'sql', 'job', 'events', 'wait_for', 'submit', 'verdict', 'report', 'login')
)
ANSWER = stage['ANSWER']
SLOW = "import time\ntime.sleep(5)\nprint('YES' if int(input()) % 2 else 'NO')"
QUEUE = '/queues/%2F/oj.judge.queue'


def docker(*args):
    print('> docker', subprocess.list2cmdline(args), flush=True)
    return subprocess.check_output(['docker', *args], text=True, timeout=45).strip()


def compose(*args):
    return docker('compose', *args)


def record(label, **values):
    print(datetime.now(timezone.utc).isoformat(timespec='milliseconds'), label,
          json.dumps(values, ensure_ascii=False, sort_keys=True), flush=True)


def check_project():
    if not __debug__:
        raise SystemExit('Run the W2 checks with Python assertions enabled.')
    scope = os.environ.get('COMPOSE_PROJECT_NAME', '')
    assert scope.startswith('ojw2reliability') and scope.isalnum(), scope
    config = json.loads(compose('config', '--format', 'json'))
    assert config['name'] == scope
    assert config['services']['judge-worker']['environment']['JUDGE_SANDBOX_SCOPE'] == scope
    for service, port in (('backend', 28080), ('rabbitmq', 25672)):
        assert config['services'][service]['ports'] == [{
            **config['services'][service]['ports'][0], 'host_ip': '127.0.0.1', 'published': str(port),
        }]
        running = compose('port', service, '8080' if service == 'backend' else '15672')
        assert running == f'127.0.0.1:{port}', running
    for service in ('mysql', 'redis', 'mongodb'):
        assert not config['services'][service].get('ports')
    assert all(volume['name'].startswith(scope + '_') and not volume.get('external')
               for volume in config['volumes'].values())


def available(read):
    try:
        return read()
    except (HTTPError, URLError, TimeoutError, RemoteDisconnected, ConnectionResetError):
        return None


def queue():
    return rabbit(QUEUE)


def metrics(data):
    stats = data.get('message_stats', {})
    return {**{key: data.get(key, 0) for key in ('messages_ready', 'messages_unacknowledged', 'consumers')},
            **{key: stats.get(key, 0) for key in ('ack', 'publish', 'redeliver', 'deliver_get')}}


def healthy():
    return wait_for('all services ready', lambda: available(lambda: api('/health/ready')),
                    lambda value: value and value['status'] == 'UP', timeout=100)


def start_workers_without_dependencies():
    ids = compose('ps', '-aq', 'judge-worker').splitlines()
    assert len(ids) == 2, ids
    docker('start', *ids)


def drain():
    return wait_for('queue drained', queue, lambda q: q.get('messages') == 0)


def workers(count=2):
    return wait_for(f'{count} workers', lambda: available(queue),
                    lambda q: q and q.get('consumers') == count)


def assert_final(student, submission, retry=0):
    detail, found = verdict(student, submission, 'AC')
    diag = report(student, submission, 'AC')
    assert found['version'] == 2 + retry * 2 and found['retries'] == retry, found
    mysql_state = sql(f'SELECT status,time_used_ms,memory_kb FROM submission WHERE id={submission}').split('\t')
    assert mysql_state == ['AC', str(detail['timeUsedMs']), str(detail['memoryKb'])], mysql_state
    messages = events(submission, 'CODE_JUDGE')
    assert len(messages) == 1 + retry and all(state == 'SENT' for state, _ in messages), messages
    diagnostics = wait_for('one diagnostics outbox event', lambda: events(submission, 'JUDGE_DIAGNOSTICS'),
                           lambda rows: rows and rows[0][0] == 'SENT')
    assert len(diagnostics) == 1 and diag['judgeResult'] == 'AC', diagnostics
    record('final', submission=submission, job=found, mysql=mysql_state, code_outbox=messages,
           diagnostics_outbox=diagnostics)
    return found


def broker_and_duplicates(student):
    baseline = metrics(drain())
    submission = submit(student, SLOW, problem=2)
    active = wait_for('claimed job', lambda: job(submission), lambda row: row['status'] == 'RUNNING')
    payload = sql(f"SELECT payload FROM outbox_event WHERE aggregate_id={submission} AND event_type='CODE_JUDGE'")
    routed = rabbit('/exchanges/%2F/oj.judge.exchange/publish', method='POST',
                    body={'properties': {'delivery_mode': 2}, 'routing_key': 'judge.execute',
                          'payload': payload, 'payload_encoding': 'string'})
    assert routed['routed']
    wait_for('duplicate ACK while original still running', queue,
             lambda q: metrics(q)['ack'] >= baseline['ack'] + 1, timeout=25)
    assert job(submission) == active, (active, job(submission))
    assert_final(student, submission)
    after = metrics(wait_for('both ACKs', queue, lambda q: metrics(q)['ack'] >= baseline['ack'] + 2))
    assert after['ack'] - baseline['ack'] == 2, (baseline, after)
    stage['check_duplicate'](student, submission)
    record('broker duplicate and ACK', submission=submission, before=baseline, after=after)


def broker_restart(student):
    compose('stop', 'judge-worker')
    try:
        submission = submit(student, ANSWER)
        before = wait_for('confirmed persistent ready message', queue,
                          lambda q: q.get('messages_ready') == 1 and events(submission, 'CODE_JUDGE') == [['SENT', '0']])
        assert job(submission)['status'] == 'PENDING'
        compose('restart', 'rabbitmq')
        after = wait_for('message survives broker restart', lambda: available(queue),
                         lambda q: q and q.get('messages_ready') == 1, timeout=90)
        record('durable ready message', submission=submission, before=metrics(before), after=metrics(after))
    finally:
        compose('start', 'judge-worker')
    workers()
    assert_final(student, submission)
    drain()


def broker_inflight(student):
    submission = submit(student, SLOW, problem=2)
    active = wait_for('broker has unacknowledged delivery', queue,
                      lambda q: q.get('messages_unacknowledged') == 1)
    assert job(submission)['status'] == 'RUNNING'
    compose('pause', 'judge-worker')
    try:
        assert job(submission)['status'] == 'RUNNING'
        compose('stop', 'rabbitmq')
        compose('start', 'rabbitmq')
        after = wait_for('unacknowledged persistent message is ready again', lambda: available(queue),
                         lambda q: q and q.get('messages_ready', 0) >= 1, timeout=90)
        messages = rabbit(QUEUE + '/get', method='POST',
                          body={'count': 5, 'ackmode': 'ack_requeue_true', 'encoding': 'auto'})
        original = [item for item in messages if json.loads(item['payload'])['submissionId'] == submission
                    and json.loads(item['payload']).get('attempt') == 0]
        assert len(original) == 1 and original[0]['properties']['delivery_mode'] == 2, messages
        record('durable unacknowledged message', submission=submission, before=metrics(active), after=metrics(after),
               original_attempt=0, delivery_mode=2)
    finally:
        compose('unpause', 'judge-worker')
    workers()
    wait_for('AC after broker requeue', lambda: job(submission), lambda row: row['status'] == 'AC', timeout=90)
    recovered = job(submission)
    assert recovered['retries'] in (0, 1), recovered
    assert_final(student, submission, recovered['retries'])
    drain()


def redis_outage(student):
    compose('stop', 'judge-worker')
    tag = f'# w2-redis-rejected-{time.time_ns()}'
    try:
        submission = submit(student, ANSWER)
        wait_for('queued before Redis stop', queue, lambda q: q.get('messages_ready') == 1)
        compose('stop', 'redis')
        start_workers_without_dependencies()
        workers()
        result = api('/submissions', method='POST', headers=student,
                     body={'problemId': 1, 'language': 'python', 'code': f'{ANSWER}\n{tag}'}, expected=503)
        assert result is None
        state = wait_for('accepted task finishes without Redis',
                         lambda: api(f'/submissions/{submission}', headers=student),
                         lambda row: row['status'] == 'AC')
        assert sql(f"SELECT COUNT(*) FROM submission WHERE code LIKE '%{tag}'") == '0'
        record('Redis outage', queued_submission=submission, api_state=state['status'], rejected_http=503,
               rejected_rows=0, job=job(submission))
    finally:
        compose('start', 'redis')
        compose('start', 'judge-worker')
    healthy()
    api(f'/submissions/{submission}', headers=student)
    assert_final(student, submission)
    drain()


def mysql_outage(student):
    compose('stop', 'judge-worker')
    tag = f'# w2-db-rejected-{time.time_ns()}'
    try:
        submission = submit(student, ANSWER)
        before = wait_for('confirmed before database outage', queue, lambda q: q.get('messages_ready') == 1)
        compose('stop', 'mysql')
        start_workers_without_dependencies()
        redelivered = wait_for('RabbitMQ redelivery with database unavailable', queue,
                               lambda q: metrics(q)['redeliver'] > metrics(before)['redeliver'], timeout=75)
        # The database remains down while HTTP and broker retry behavior are observed.
        started = time.monotonic()
        result = stage['request'](stage['API'] + '/submissions', method='POST', headers=student,
                                  body={'problemId': 1, 'language': 'python', 'code': f'{ANSWER}\n{tag}'}, expected=503)
        assert result['code'] == 503 and result.get('data') is None, result
        record('MySQL outage', submission=submission, rejected_http=503,
               rejection_ms=round((time.monotonic() - started) * 1000), queue_before=metrics(before),
               queue_after=metrics(redelivered))
    finally:
        compose('start', 'mysql')
        compose('start', 'judge-worker')
    healthy()
    assert sql(f"SELECT COUNT(*) FROM submission WHERE code LIKE '%{tag}'") == '0'
    record('MySQL rejected submission absent', marker=tag, rows=0)
    assert_final(student, submission)
    drain()


def mysql_inflight(student):
    submission = submit(student, SLOW, problem=2)
    claimed = wait_for('task is already executing', lambda: job(submission), lambda row: row['status'] == 'RUNNING')
    before = metrics(wait_for('one delivery still in flight', queue, lambda q: q.get('messages_unacknowledged') == 1))
    compose('stop', 'mysql')
    try:
        failed = wait_for('observed result API failure', lambda: compose('logs', '--no-color', 'judge-worker'),
                          lambda logs: (f"Judge execution failed for job={claimed['id']}:" in logs
                                        or f"Judge API failed for job={claimed['id']} with HTTP" in logs), timeout=60)
        evidence = [line for line in failed.splitlines() if f"for job={claimed['id']}" in line]
        during = metrics(queue())
        assert during['ack'] == before['ack'], (before, during)
        record('in-flight MySQL outage', submission=submission, job=claimed, before=before,
               during=during, worker_errors=evidence)
    finally:
        compose('start', 'mysql')
    healthy()
    recovered = wait_for('in-flight task finishes after MySQL reconnect', lambda: job(submission),
                         lambda row: row['status'] == 'AC')
    assert recovered['retries'] in (0, 1), recovered
    assert_final(student, submission, recovered['retries'])
    drain()


def sandbox_ids():
    scope = os.environ['COMPOSE_PROJECT_NAME']
    return subprocess.check_output(['docker', 'ps', '-aq', '--no-trunc', '--filter',
                                    f'label=oj.judge.scope={scope}'], text=True).split()


def worker_exit_idle(student):
    scope = os.environ['COMPOSE_PROJECT_NAME']
    before = set(sandbox_ids())
    assert not before, before
    submission = submit(student, SLOW, problem=2)
    claimed = wait_for('active job', lambda: job(submission), lambda row: row['status'] == 'RUNNING')
    sandbox = wait_for('container actually started', lambda: subprocess.check_output(
        ['docker', 'ps', '-q', '--no-trunc', '--filter', f'label=oj.judge.scope={scope}'], text=True).split())[0]
    inspect = json.loads(docker('inspect', sandbox))[0]
    volume = next(m['Name'] for m in inspect['Mounts'] if m['Destination'] == '/work')
    expiration = int(inspect['Config']['Labels']['oj.judge.expires'])
    token = sql(f"SELECT execution_token FROM judge_job WHERE id={claimed['id']}")
    compose('stop', '-t', '0', 'judge-worker')
    try:
        pending = wait_for('expired lease recovered', lambda: job(submission),
                           lambda row: row['status'] == 'PENDING' and row['retries'] == 1)
        api(f"/internal/judge/jobs/{claimed['id']}/result", method='POST', headers=stage['INTERNAL'],
            body={'jobId': claimed['id'], 'executionToken': token, 'status': 'WA'}, expected=409)
        record('worker killed', claimed=claimed, recovered=pending, container=sandbox, volume=volume,
               expires_epoch=expiration, old_result_http=409)
    finally:
        compose('start', 'judge-worker')
    assert_final(student, submission, 1)
    drain()
    def idle_sandboxes():
        time.sleep(2)
        return sandbox_ids()

    remaining = wait_for('expired sandbox eventually removed even with no incoming tasks', idle_sandboxes,
                         lambda ids: sandbox not in ids, timeout=max(5, expiration - time.time() + 40))
    volume_remaining = docker('volume', 'ls', '-q', '--filter', f'name={volume}').splitlines()
    assert volume not in volume_remaining, volume_remaining
    record('idle cleanup', sandbox=sandbox, remaining=remaining, volume_remaining=volume_remaining)


CHECKS = {
    'duplicate': broker_and_duplicates, 'outbox-outage': stage['check_rabbit_failure'],
    'outbox-route': stage['check_unroutable'], 'broker-ready': broker_restart, 'broker-inflight': broker_inflight,
    'redis': redis_outage, 'mysql': mysql_outage, 'mysql-inflight': mysql_inflight,
    'mongo': stage['check_mongo_failure'], 'dead-letter': stage['check_exhausted'],
    'worker-exit': worker_exit_idle,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checks', nargs='+', choices=CHECKS)
    args = parser.parse_args()
    check_project()
    healthy()
    workers()
    sql('UPDATE problem SET time_limit_ms=8000 WHERE id=2')
    students = [login('student1'), login('student2')]
    failures = []
    for index, name in enumerate(args.checks):
        record('START', check=name)
        try:
            drain()
            CHECKS[name](students[index % len(students)])
            record('PASS', check=name)
        except Exception:
            failures.append(name)
            traceback.print_exc()
            record('FAIL', check=name)
            healthy()
            workers()
    record('SUMMARY', failed=failures, checks=args.checks)
    return bool(failures)


if __name__ == '__main__':
    raise SystemExit(main())
