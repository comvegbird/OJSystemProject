"""Run bounded bursts through the real student HTTP API, RabbitMQ and Docker workers."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import math
import os
from pathlib import Path
import re
import runpy
import statistics
import subprocess
import threading
import time
from urllib.error import HTTPError
from uuid import uuid4


check = runpy.run_path(str(Path(__file__).with_name('verify-w2-reliability.py')))
api, sql, queue, metrics, docker, compose, record, wait_for = (
    check[name] for name in ('api', 'sql', 'queue', 'metrics', 'docker', 'compose', 'record', 'wait_for')
)
LEVELS = (10, 30, 50, 100)
CPU_LIMIT_PERCENT = 85
MEMORY_LIMIT_PERCENT = 90
LOAD_DEADLINE_SECONDS = 180
DISK_LIMIT_PERCENT = 85


def csv_file(path, rows):
    if rows:
        with path.open('w', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def test_accounts(load, tag):
    names = [f'{tag}-{index + 1}' for index in range(math.ceil(load / 10))]
    names_sql = ' UNION ALL '.join(f"SELECT '{name}' AS username" for name in names)
    sql("INSERT INTO app_user(username,password_hash,display_name,role,status) "
        "SELECT accounts.username,seed.password_hash,accounts.username,seed.role,seed.status "
        f"FROM ({names_sql}) accounts CROSS JOIN app_user seed WHERE seed.username='student1'")
    return [check['login'](name) for name in names]


def submit_one(barrier, index, headers, tag, constant_code=False):
    if barrier is not None:
        barrier.wait(timeout=15)
    code = check['ANSWER'] if constant_code else f"{check['ANSWER']}\n# {tag}:{index}"
    started = time.perf_counter_ns()
    row = {'index': index, 'http': '', 'submission': '', 'request_start_ns': started,
           'request_end_ns': 0, 'request_ms': 0, 'error': ''}
    try:
        result = api('/submissions', headers=headers, method='POST',
                     body={'problemId': 1, 'language': 'python', 'code': code})
        row.update(http=200, submission=result['id'])
        if result['status'] != 'PENDING':
            row['error'] = f"initial state {result['status']}"
    except HTTPError as exc:
        row.update(http=exc.code, error=exc.read().decode(errors='replace'))
    except Exception as exc:
        row['error'] = repr(exc)
    row['request_end_ns'] = time.perf_counter_ns()
    row['request_ms'] = round((row['request_end_ns'] - started) / 1_000_000, 3)
    return row


def read_node(redis_id, previous):
    raw = subprocess.check_output(['docker', 'exec', redis_id, 'sh', '-c',
                                   'head -n 1 /proc/stat; head -n 3 /proc/meminfo'], text=True)
    cpu = [int(value) for value in raw.splitlines()[0].split()[1:9]]
    memory = {key: int(value) for key, value in re.findall(r'(\w+):\s+(\d+) kB', raw)}
    total, idle = sum(cpu), cpu[3] + cpu[4]
    cpu_percent = (None if previous is None else
                   round(100 * (1 - (idle - previous[1]) / (total - previous[0])), 2))
    used = memory['MemTotal'] - memory['MemAvailable']
    return {'vm_cpu_percent': cpu_percent, 'vm_used_mib': round(used / 1024, 1),
            'vm_total_mib': round(memory['MemTotal'] / 1024, 1),
            'vm_memory_percent': round(used / memory['MemTotal'] * 100, 2)}, (total, idle)


def snapshot(tag, redis_id, ids, start, previous, sample_stats):
    where = cohort_where(tag)
    counts = sql(f"SELECT status,COUNT(*) FROM submission s WHERE {where} GROUP BY status")
    counts = {state: int(count) for state, count in (line.split('\t') for line in counts.splitlines())}
    queued = metrics(queue())
    node, counters = read_node(redis_id, previous)
    services = []
    if sample_stats:
        raw = subprocess.check_output(['docker', 'stats', '--no-stream', '--format', '{{json .}}', *ids],
                                      text=True, timeout=15)
        services = [json.loads(line) for line in raw.splitlines()]
    return {'elapsed_s': round(time.monotonic() - start, 3), 'states': counts, 'queue': queued,
            **node, 'services': services}, counters


def disk_percent(redis_id):
    raw = subprocess.check_output(['docker', 'exec', redis_id, 'df', '-Pk', '/data'],
                                  text=True, timeout=10)
    return int(raw.splitlines()[-1].split()[-2].removesuffix('%'))


def events_stream(process, messages):
    for line in process.stdout:
        messages.append(json.loads(line))


def check_lifecycle(messages, start_ns, volume_baseline):
    scope = os.environ['COMPOSE_PROJECT_NAME']
    scoped = [event for event in messages if event['timeNano'] >= start_ns
              and event['Actor']['Attributes'].get('oj.judge.scope') == scope]
    created = {event['Actor']['ID'] for event in scoped if event['Action'] == 'create'}
    volumes = {event['Actor']['ID'] for event in messages if event['Type'] == 'volume'
               and event['Actor']['Attributes'].get('container') in created}
    related = scoped + [event for event in messages if event['Type'] == 'volume' and event['Actor']['ID'] in volumes]
    related.sort(key=lambda event: event['timeNano'])
    remaining = set(docker('volume', 'ls', '-q', '--filter', 'dangling=true').split()) - volume_baseline
    lifecycle = {
        'sandbox_count': len(created), 'volume_count': len(volumes),
        'sandbox_lifecycle_complete': all(
            {e['Actor']['ID'] for e in scoped if e['Action'] == action} == created
            for action in ('start', 'die', 'destroy')
        ),
        'volume_lifecycle_complete': all(
            {e['Actor']['ID'] for e in related if e['Type'] == 'volume' and e['Action'] == action} == volumes
            for action in ('create', 'destroy')
        ),
        'remaining_sandboxes': check['sandbox_ids'](), 'new_dangling_volumes': sorted(remaining),
    }
    return related, lifecycle


def final_rows(tag):
    fields = ('id', 'status', 'elapsed_ms', 'run_ms', 'sandbox_max_ms', 'job_id', 'job_status', 'version',
              'retries', 'execution_outboxes', 'sent_execution_outboxes', 'diagnostics_outboxes',
              'sent_diagnostics_outboxes', 'other_outboxes', 'execution_identity_matches')
    raw = sql(f"""
SELECT s.id,s.status,TIMESTAMPDIFF(MICROSECOND,s.created_at,s.finished_at)/1000,
       TIMESTAMPDIFF(MICROSECOND,s.started_at,s.finished_at)/1000,s.time_used_ms,
       j.id,j.status,j.version,j.retry_count,
       (SELECT COUNT(*) FROM outbox_event WHERE aggregate_id=s.id AND event_type='CODE_JUDGE'),
       (SELECT COUNT(*) FROM outbox_event WHERE aggregate_id=s.id AND event_type='CODE_JUDGE' AND status='SENT'),
       (SELECT COUNT(*) FROM outbox_event WHERE aggregate_id=s.id AND event_type='JUDGE_DIAGNOSTICS'),
       (SELECT COUNT(*) FROM outbox_event WHERE aggregate_id=s.id AND event_type='JUDGE_DIAGNOSTICS' AND status='SENT'),
       (SELECT COUNT(*) FROM outbox_event WHERE aggregate_id=s.id AND event_type NOT IN ('CODE_JUDGE','JUDGE_DIAGNOSTICS')),
       (SELECT COUNT(*) FROM outbox_event WHERE aggregate_id=s.id AND event_type='CODE_JUDGE'
         AND JSON_EXTRACT(payload, '$.jobId')=j.id AND JSON_EXTRACT(payload, '$.submissionId')=s.id
         AND JSON_EXTRACT(payload, '$.attempt')=0)
FROM submission s LEFT JOIN judge_job j ON j.submission_id=s.id
WHERE {cohort_where(tag)} ORDER BY s.id
""")
    return [dict(zip(fields, line.split('\t'))) for line in raw.splitlines()]


def cohort_where(tag):
    return f"s.user_id IN (SELECT id FROM app_user WHERE username LIKE '{tag}-%')"


def inspect_cache(ids):
    if not ids:
        return {}
    keys = [f'oj:submission:{submission}:status' for submission in ids]
    redis = compose('exec', '-T', 'redis', 'redis-cli', '--json', 'MGET', *keys)
    return {submission: json.loads(value) if value else None
            for submission, value in zip(ids, json.loads(redis), strict=True)}


def inspect_stores(rows):
    ids = [int(row['id']) for row in rows]
    if not ids:
        return {}, []
    mongo = compose('exec', '-T', 'mongodb', 'mongosh', '--quiet', 'oj', '--eval',
                    f'const docs=db.judge_diagnostics.find({{submissionId:{{$in:{ids}}}}}, '
                    '{_id:0,submissionId:1,jobId:1,judgeResult:1,testCases:1}).toArray(); '
                    'print(JSON.stringify(docs.map(d => ({...d, submissionId:d.submissionId.toString(), '
                    'jobId:d.jobId.toString()}))))')
    return inspect_cache(ids), json.loads(mongo.splitlines()[-1])


def api_verdict(row, headers):
    if row['http'] != 200 or not row['submission']:
        return ''
    try:
        return api(f"/submissions/{row['submission']}",
                   headers=headers[(row['index'] - 1) % len(headers)])['status']
    except Exception as exc:
        return repr(exc)


def pace_requests(pool, futures, stop, load, headers, tag, interval):
    for index in range(load):
        if stop.is_set() or any(future.done() and future.result()['error'] for future in futures):
            break
        futures.append(pool.submit(submit_one, None, index + 1, headers[index % len(headers)], tag, True))
        if index < load - 1 and stop.wait(interval):
            break


def load_level(load, output, redis_id, ids, worker_count=2, constant_code=False, interval=None):
    tag = f'w2load{load}-{uuid4().hex[:10]}'
    headers = test_accounts(load, tag)
    before = metrics(check['drain']())
    check['workers'](worker_count)
    baseline = set(docker('volume', 'ls', '-q', '--filter', 'dangling=true').split())
    assert not check['sandbox_ids'](), 'Test sandboxes remain before starting the next level'
    _, previous = read_node(redis_id, None)
    time.sleep(1)
    node, _ = read_node(redis_id, previous)
    assert node['vm_memory_percent'] < MEMORY_LIMIT_PERCENT and node['vm_cpu_percent'] < CPU_LIMIT_PERCENT, node
    messages = []
    trace = subprocess.Popen(['docker', 'events', '--since', str(int(time.time()) - 1), '--filter',
                              'type=container', '--filter', 'type=volume', '--format', '{{json .}}'],
                             stdout=subprocess.PIPE, text=True)
    reader = threading.Thread(target=events_stream, args=(trace, messages), daemon=True)
    reader.start()
    barrier = threading.Barrier(load + 1)
    samples, counters, stop = [], None, None
    halt_admission = threading.Event()
    queue_limit = 24 if interval else 100
    deadline = load * interval + 60 if interval else LOAD_DEADLINE_SECONDS
    cache_observations, next_cache_sample = {}, 60
    disk = disk_percent(redis_id) if interval else None
    if disk is not None:
        assert disk < DISK_LIMIT_PERCENT, disk
    high_cpu = high_memory = 0
    record('START load', concurrency=load, cohort=tag, accounts=len(headers), queue=before)
    try:
        with ThreadPoolExecutor(max_workers=load if not interval else 5) as pool:
            start = time.monotonic()
            start_ns = time.time_ns()
            if interval:
                futures = []
                producer = pool.submit(pace_requests, pool, futures, halt_admission, load, headers, tag, interval)
            else:
                futures = [pool.submit(submit_one, barrier, index + 1, headers[index % len(headers)], tag, constant_code)
                           for index in range(load)]
                barrier.wait(timeout=15)
            try:
                while True:
                    point, counters = snapshot(tag, redis_id, ids, start, counters, len(samples) % 2 == 0)
                    samples.append(point)
                    high_cpu = high_cpu + 1 if (point['vm_cpu_percent'] or 0) >= CPU_LIMIT_PERCENT else 0
                    high_memory = high_memory + 1 if point['vm_memory_percent'] >= MEMORY_LIMIT_PERCENT else 0
                    states = point['states']
                    outstanding = states.get('PENDING', 0) + states.get('RUNNING', 0)
                    if interval and point['elapsed_s'] >= next_cache_sample:
                        disk = disk_percent(redis_id)
                        terminal = sql(f"SELECT s.id FROM submission s WHERE {cohort_where(tag)} AND s.status='AC'")
                        observations = inspect_cache([int(id) for id in terminal.splitlines()
                                                      if int(id) not in cache_observations])
                        cache_observations.update({id: {'elapsed_s': point['elapsed_s'], 'entry': entry}
                                                   for id, entry in observations.items() if entry})
                        next_cache_sample += 60
                    if disk is not None:
                        point['vm_data_disk_percent'] = disk
                    if len(samples) == 1 or len(samples) % 5 == 0:
                        record('load sample', planned=load, states=states, queue=point['queue'],
                               cpu=point['vm_cpu_percent'], memory=point['vm_memory_percent'])
                    if (sum(states.values()) > load or outstanding > queue_limit or
                            sum(point['queue'][key] for key in ('messages_ready', 'messages_unacknowledged')) > queue_limit):
                        stop = 'row/queue bound exceeded'
                    elif high_cpu >= 3 or high_memory >= 3:
                        stop = 'three consecutive high VM resource samples'
                    elif disk is not None and disk >= DISK_LIMIT_PERCENT:
                        stop = 'VM data disk at or above 85 percent'
                    elif point['elapsed_s'] >= deadline:
                        stop = f'level exceeded {deadline} seconds'
                    elif interval and any(future.done() and future.result()['error'] for future in futures):
                        stop = 'submission HTTP failure'
                    elif interval and any(state not in ('PENDING', 'RUNNING', 'AC') for state in states):
                        stop = 'unexpected verdict'
                    if stop:
                        break
                    if (not interval or producer.done()) and all(future.done() for future in futures):
                        accepted = sum(future.result()['http'] == 200 for future in futures)
                        if not outstanding and sum(states.values()) >= accepted:
                            break
                    time.sleep(0.75)
            finally:
                halt_admission.set()
                if interval:
                    producer.result()
            requests = [future.result() for future in futures]
    finally:
        trace.terminate()
        trace.wait(timeout=10)
        reader.join(timeout=5)

    csv_file(output / f'{load}-requests.csv', requests)
    (output / f'{load}-samples.json').write_text(json.dumps(samples, indent=2), encoding='utf-8')
    rows = final_rows(tag)
    if not stop:
        try:
            wait_for('ACK and queues drained', queue,
                     lambda q: q.get('messages') == 0 and metrics(q)['ack'] >= before['ack'] + load, timeout=20)
            rows = wait_for('diagnostics sent', lambda: final_rows(tag),
                            lambda result: all(row['sent_diagnostics_outboxes'] == '1' for row in result), timeout=30)
        except AssertionError as exc:
            stop = str(exc).split(', last result:')[0]
            rows = final_rows(tag)
    csv_file(output / f'{load}-mysql.csv', rows)
    redis, mongo = inspect_stores(rows)
    (output / f'{load}-stores.json').write_text(json.dumps({'redis': redis, 'mongo': mongo,
                                                           'redis_checkpoints': cache_observations}, indent=2), encoding='utf-8')
    with ThreadPoolExecutor(max_workers=12) as pool:
        statuses = pool.map(lambda row: api_verdict(row, headers), requests)
        for row, status in zip(requests, statuses, strict=True):
            row['api_final_status'] = status
    csv_file(output / f'{load}-requests.csv', requests)
    related, lifecycle = check_lifecycle(messages, start_ns, baseline)
    with (output / f'{load}-docker-events.jsonl').open('w', encoding='utf-8') as file:
        for event in related:
            file.write(json.dumps(event, separators=(',', ':')) + '\n')
    after = metrics(queue())
    logs = compose('logs', '--no-color', '--since', str(start_ns // 10**9), 'judge-worker')
    (output / f'{load}-workers.log').write_text(logs + '\n', encoding='utf-8')
    job_ids = {row['job_id'] for row in rows}
    completions = [(worker, job, attempt, verdict)
                   for worker, job, attempt, verdict in re.findall(
                       r'^(\S+)\s+\| .*Completed job=(\d+) attempt=(\d+) verdict=(\w+)', logs, re.M)
                   if job in job_ids]
    worker_counts = Counter(worker for worker, *_ in completions)
    attempts = Counter((job, attempt, verdict) for _, job, attempt, verdict in completions)
    by_id = Counter(int(doc['submissionId']) for doc in mongo)
    docs = {int(doc['submissionId']): doc for doc in mongo}
    by_submission = {row['submission']: row for row in requests if row['http'] == 200 and not row['error']}

    mismatches = []
    for row in rows:
        submission = int(row['id'])
        cache = redis.get(submission) or cache_observations.get(submission, {}).get('entry') or {}
        doc = docs.get(submission) or {}
        request = by_submission.get(submission)
        if (request is None or request['api_final_status'] != 'AC' or row['status'] != 'AC'
                or row['job_status'] != 'AC' or row['version'] != '2'
                or row['retries'] != '0' or row['other_outboxes'] != '0'
                or any(row[key] != '1' for key in ('execution_outboxes', 'sent_execution_outboxes',
                                                  'diagnostics_outboxes', 'sent_diagnostics_outboxes',
                                                  'execution_identity_matches'))
                or (cache.get('status'), cache.get('version')) != ('AC', 2)
                or by_id[submission] != 1 or str(doc.get('jobId')) != row['job_id']
                or doc.get('judgeResult') != 'AC' or len(doc.get('testCases', [])) != 3
                or attempts[(row['job_id'], '0', 'AC')] != 1):
            mismatches.append(submission)

    accepted = sum(row['http'] == 200 and not row['error'] for row in requests)
    good = len(rows) - len(mismatches)
    boundaries = [(row['request_start_ns'], 1) for row in requests]
    boundaries.extend((row['request_end_ns'], -1) for row in requests)
    active = peak_requests = 0
    for _, delta in sorted(boundaries):
        active += delta
        peak_requests = max(peak_requests, active)
    latency = sorted(float(row['elapsed_ms']) for row in rows if row['status'] == 'AC')
    total_seconds = samples[-1]['elapsed_s']
    end_to_end = max(latency, default=0)
    finished_span = sql(f"SELECT TIMESTAMPDIFF(MICROSECOND, MIN(created_at), MAX(finished_at))/1000000 "
                        f"FROM submission s WHERE {cohort_where(tag)}")
    db_seconds = float(finished_span) if finished_span not in ('NULL', '0.0000') else 0
    result = {
        'cohort': tag, 'concurrency': load if not interval else None, 'workers': worker_count,
        'planned': load, 'interval_s': interval, 'peak_client_requests': peak_requests,
        'accepted': accepted, 'matched_ac': good, 'row_count': len(rows),
        'failed_percent': round(100 * (load - good) / load, 2),
        'db_first_create_to_last_finish_s': db_seconds, 'driver_observation_s': total_seconds,
        'throughput_per_s': round(good / db_seconds, 3) if db_seconds else None,
        'avg_e2e_ms': round(statistics.mean(latency), 1) if latency else None,
        'p95_e2e_ms': latency[math.ceil(len(latency) * .95) - 1] if latency else None,
        'max_e2e_ms': end_to_end,
        'avg_worker_wall_ms': round(statistics.mean(float(row['run_ms']) for row in rows if row['status'] == 'AC'), 1)
        if latency else None,
        'avg_sandbox_max_ms': round(statistics.mean(float(row['sandbox_max_ms']) for row in rows if row['status'] == 'AC'), 1)
        if latency else None,
        'peak_ready': max(point['queue']['messages_ready'] for point in samples),
        'peak_unacked': max(point['queue']['messages_unacknowledged'] for point in samples),
        'peak_db_pending': max(point['states'].get('PENDING', 0) for point in samples),
        'peak_db_running': max(point['states'].get('RUNNING', 0) for point in samples),
        'peak_vm_cpu_percent': max(point['vm_cpu_percent'] or 0 for point in samples),
        'peak_vm_mem_mib': max(point['vm_used_mib'] for point in samples),
        'peak_vm_mem_percent': max(point['vm_memory_percent'] for point in samples),
        'ack_delta': after['ack'] - before['ack'], 'worker_completions': dict(worker_counts),
        'mismatch_ids': mismatches, **lifecycle, 'stop_reason': stop,
    }
    record('load result', **result)
    return result


def passed(result, load, workers):
    return (not result['stop_reason'] and result['matched_ac'] == load and result['accepted'] == load
            and result['ack_delta'] == load and result['sandbox_count'] == 3 * load
            and result['volume_count'] == 3 * load and result['sandbox_lifecycle_complete']
            and result['volume_lifecycle_complete'] and len(result['worker_completions']) == workers
            and not result['remaining_sandboxes'] and not result['new_dangling_volumes'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    check['check_project']()
    check['healthy']()
    redis_id = compose('ps', '-q', 'redis')
    ids = compose('ps', '-q').splitlines()
    results = []
    for load in LEVELS:
        result = load_level(load, args.output, redis_id, ids)
        results.append(result)
        (args.output / 'summary.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
        if not passed(result, load, 2):
            record('STOP escalation', concurrency=load)
            return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
