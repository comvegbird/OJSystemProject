"""Measure fixed-work scaling or a 15 minute paced soak on the isolated W2 project."""
import argparse
import json
from pathlib import Path
import re
import runpy
import statistics


load = runpy.run_path(str(Path(__file__).with_name('verify-w2-load.py')))
check = load['check']
compose, sql, record = (load[name] for name in ('compose', 'sql', 'record'))


def phases(output, count, cohort):
    worker_log = (output / f'{count}-workers.log').read_text(encoding='utf-8')
    backend_log = compose('logs', '--no-color', 'backend')
    (output / 'backend.log').write_text(backend_log + '\n', encoding='utf-8')
    timings = {value['job']: value for value in (json.loads(line) for line in
               re.findall(r'W2_JOB_TIMING (\{.*\})', worker_log))}
    events = {(int(id), stage): int(ms) for stage, id, ms in re.findall(
        r'W2_OUTBOX (claimed|mark_enter|mark_exit) (\d+) \S+ \S+ (\d+)', backend_log)}
    raw = sql(f"""
        SELECT s.id,j.id,e.id,d.id,ROUND(UNIX_TIMESTAMP(s.created_at)*1000),
               ROUND(UNIX_TIMESTAMP(s.finished_at)*1000)
        FROM submission s JOIN judge_job j ON j.submission_id=s.id
        JOIN outbox_event e ON e.aggregate_id=s.id AND e.event_type='CODE_JUDGE'
        JOIN outbox_event d ON d.aggregate_id=s.id AND d.event_type='JUDGE_DIAGNOSTICS'
        WHERE {load['cohort_where'](cohort)} ORDER BY s.id
        """)
    rows = []
    for line in raw.splitlines():
        submission, job, event, diag, created, finished = map(int, line.split('\t'))
        worker = timings[job]
        claimed, confirmed, marked = (events[event, stage] for stage in ('claimed', 'mark_enter', 'mark_exit'))
        row = {'submission': submission, 'job': job, 'created_epoch_ms': created,
               'claim_epoch_ms': claimed, 'confirm_epoch_ms': confirmed, 'marked_epoch_ms': marked,
               'delivery_epoch_ms': worker['delivery_ms'], 'finished_epoch_ms': finished,
               'api_db_to_outbox_claim_ms': claimed - created, 'claim_to_confirm_ms': confirmed - claimed,
               'confirm_to_mark_ms': marked - confirmed, 'confirm_to_delivery_ms': worker['delivery_ms'] - confirmed,
               'diagnostics_after_result_ms': events[diag, 'mark_exit'] - finished}
        row.update({key: value for key, value in worker.items() if key.endswith('_ms') and key != 'delivery_ms'})
        for key in ('create_ms', 'copy_ms', 'start_ms', 'wait_ms', 'read_ms', 'compile_ms', 'run_ms', 'cleanup_ms'):
            row['cases_' + key] = round(sum(case[key] for case in worker['cases']), 3)
        assert len(worker['cases']) == 3, worker
        rows.append(row)
    assert len(rows) == count, (len(rows), count)
    load['csv_file'](output / 'stages.csv', rows)
    return {key: {'mean': round(statistics.mean(row[key] for row in rows), 2),
                  'min': min(row[key] for row in rows), 'max': max(row[key] for row in rows)}
            for key in rows[0] if key.endswith('_ms') and not key.endswith('_epoch_ms')}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('scale', 'soak'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--workers', type=int, nargs='+', choices=(1, 2, 4, 8))
    args = parser.parse_args()
    worker_counts = args.workers or ([1, 2, 4, 8] if args.mode == 'scale' else [2])
    if worker_counts != sorted(set(worker_counts)) or (args.mode == 'soak' and len(worker_counts) != 1):
        parser.error('Select increasing worker counts for scale, or one count for soak.')
    check['check_project']()
    check['healthy']()
    args.output.mkdir(parents=True, exist_ok=True)
    record('fixed workload', problem=sql('SELECT id,time_limit_ms,memory_limit_kb FROM problem WHERE id=1'),
           code=check['ANSWER'], cases=sql('SELECT case_no,input_data,expected_output,is_hidden FROM test_case WHERE problem_id=1 ORDER BY case_no'))
    count, interval = (60, None) if args.mode == 'scale' else (450, 2)
    results = []
    for workers in worker_counts:
        compose('up', '-d', '--no-build', '--no-deps', '--scale', f'judge-worker={workers}', 'judge-worker')
        output = args.output / str(workers)
        output.mkdir(exist_ok=False)
        redis_id = compose('ps', '-q', 'redis')
        ids = compose('ps', '-q').splitlines()
        result = load['load_level'](count, output, redis_id, ids, workers, constant_code=True, interval=interval)
        results.append(result)
        result['pass'] = load['passed'](result, count, workers)
        (args.output / 'summary.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
        if not result['pass']:
            record('STOP escalation', workers=workers)
            return 1
        result['stages_ms'] = phases(output, count, result['cohort'])
        (args.output / 'summary.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
