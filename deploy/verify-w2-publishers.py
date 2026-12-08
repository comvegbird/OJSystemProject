"""Crash two isolated publishers at separate real Outbox checkpoints and verify takeover."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import time


check = runpy.run_path(str(Path(__file__).with_name('verify-w2-reliability.py')))
compose, docker, record, sql, wait_for, queue, metrics = (
    check[name] for name in ('compose', 'docker', 'record', 'sql', 'wait_for', 'queue', 'metrics')
)


def backend(pause='', event=''):
    os.environ.update(W2_OUTBOX_PAUSE=pause, W2_OUTBOX_EVENT=str(event))
    try:
        compose('up', '-d', '--no-deps', '--no-build', '--force-recreate', '--wait', '--wait-timeout', '60', 'backend')
    finally:
        del os.environ['W2_OUTBOX_PAUSE'], os.environ['W2_OUTBOX_EVENT']
    return compose('ps', '-q', 'backend')


def publisher(name, pause='', event=''):
    container = compose('run', '-d', '--no-deps', '--name', name, '-e', f'W2_OUTBOX_PAUSE={pause}',
                        '-e', f'W2_OUTBOX_EVENT={event}', 'backend')
    wait_for(f'{name} healthy', lambda: docker('inspect', '-f', '{{.State.Health.Status}}', container),
             lambda status: status == 'healthy', timeout=50)
    return container


def execution(submission):
    line = sql(f"""SELECT id,event_id,status,retry_count,COALESCE(claim_token,'-'),
        COALESCE(ROUND(UNIX_TIMESTAMP(locked_until)*1000),0), COALESCE(ROUND(UNIX_TIMESTAMP(published_at)*1000),0),
        ROUND(UNIX_TIMESTAMP(NOW(3))*1000) FROM outbox_event
        WHERE aggregate_id={submission} AND event_type='CODE_JUDGE'""")
    keys = ('id', 'uuid', 'state', 'retries', 'claim', 'lease_ms', 'published_ms', 'now_ms')
    return dict(zip(keys, line.split('\t'), strict=True))


def probe(container, stage, event, timeout=25):
    return wait_for(f'{stage} event {event}',
                    lambda: re.search(rf'W2_OUTBOX {stage} {event} \S+ \S+ (\d+)', docker('logs', container)),
                    timeout=timeout)


def scoped(container, scope):
    labels = json.loads(docker('inspect', '-f', '{{json .Config.Labels}}', container))
    assert labels['com.docker.compose.project'] == scope and labels['com.docker.compose.service'] == 'backend', labels


def run(output, worker_count):
    check['check_project']()
    check['healthy']()
    scope = os.environ['COMPOSE_PROJECT_NAME']
    before = metrics(check['drain']())
    assert not check['sandbox_ids']()
    volumes = set(docker('volume', 'ls', '-q', '--filter', 'dangling=true').split())
    assert sql("SELECT COUNT(*) FROM outbox_event WHERE status <> 'SENT'") == '0'
    compose('stop', 'judge-worker')
    check['workers'](0)
    next_id = int(sql("SELECT AUTO_INCREMENT FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='outbox_event'"))
    first = backend('claimed', next_id)
    student = check['login']('student1')
    first_submission = check['submit'](student, check['ANSWER'] + '\n# publisher-before-confirm')
    first_pause = probe(first, 'paused_claimed', next_id)
    first_before = execution(first_submission)
    assert (first_before['id'], first_before['state'], first_before['published_ms']) == (str(next_id), 'SENDING', '0')
    assert metrics(queue())['publish'] == before['publish']
    record('A claimed before broker send', submission=first_submission, row=first_before, probe_ms=first_pause[1])

    second = publisher(scope + '-outbox-b', 'mark_enter', next_id + 1)
    second_submission = check['submit'](student, check['ANSWER'] + '\n# publisher-after-confirm')
    second_pause = probe(second, 'paused_mark_enter', next_id + 1)
    second_before = execution(second_submission)
    assert (second_before['id'], second_before['state'], second_before['published_ms']) == (str(next_id + 1), 'SENDING', '0')
    observed = wait_for('one confirmed message ready before status mark', lambda: metrics(queue()),
                        lambda m: (m['publish'], m['messages_ready'], m['messages_unacknowledged']) ==
                        (before['publish'] + 1, 1, 0), timeout=20)
    record('B confirmed before database mark', submission=second_submission, row=second_before,
           broker=observed, probe_ms=second_pause[1])

    survivor = publisher(scope + '-outbox-c')
    control_submission = check['submit'](student, check['ANSWER'] + '\n# other publisher still working')
    control = wait_for('C sends another event despite the two active claims', lambda: execution(control_submission),
                       lambda row: row['state'] == 'SENT', timeout=20)
    probe(survivor, 'mark_exit', control['id'])

    pending = [execution(submission) for submission in (first_submission, second_submission)]
    for latest, original in zip(pending, (first_before, second_before), strict=True):
        assert latest['state'] == 'SENDING' and latest['claim'] == original['claim'], latest
        assert int(latest['now_ms']) < int(latest['lease_ms']), latest
    scoped(first, scope)
    scoped(second, scope)
    docker('kill', '--signal', 'KILL', first, second)
    for name, instance in (('publisher-a', first), ('publisher-b', second)):
        state = json.loads(docker('inspect', '-f', '{{json .State}}', instance))
        assert not state['Running'] and state['ExitCode'] == 137, state
        (output / f'{name}.log').write_text(docker('logs', instance) + '\n', encoding='utf-8')
    record('A and B killed with active claims', pending=pending, control_submission=control_submission, control=control)

    sent_rows = []
    for submission, original in zip((first_submission, second_submission), pending, strict=True):
        claimed = probe(survivor, 'claimed', original['id'], timeout=150)
        sent = wait_for('takeover marked sent', lambda: execution(submission), lambda row: row['state'] == 'SENT')
        assert sent['uuid'] == original['uuid'] and sent['claim'] == '-' and sent['retries'] == '0', sent
        after_expiry = int(claimed[1]) - int(original['lease_ms'])
        assert after_expiry >= 0 and int(sent['published_ms']) >= int(original['lease_ms']), sent
        sent_rows.append(sent)
        record('C took over expired claim', submission=submission, row=sent, claim_after_expiry_ms=after_expiry)
    published = wait_for('four physical publications', lambda: metrics(queue()),
                         lambda m: (m['publish'], m['messages_ready'], m['messages_unacknowledged']) ==
                         (before['publish'] + 4, 4, 0), timeout=20)
    record('queue before consumer restart', broker=published)
    (output / 'publisher-c.log').write_text(docker('logs', survivor) + '\n', encoding='utf-8')
    scoped(survivor, scope)
    docker('stop', survivor)
    backend()
    compose('up', '-d', '--no-deps', '--no-build', '--scale', f'judge-worker={worker_count}', 'judge-worker')
    check['workers'](worker_count)
    jobs = [check['assert_final'](student, submission)['id']
            for submission in (first_submission, second_submission, control_submission)]
    after = wait_for('four ACKs and empty queue', lambda: metrics(queue()),
                     lambda m: m['ack'] == before['ack'] + 4 and not any(m[key] for key in
                                                                      ('messages_ready', 'messages_unacknowledged')))
    logs = compose('logs', '--no-color', 'judge-worker')
    for job in jobs:
        assert len(re.findall(rf'Completed job={job} attempt=0 verdict=AC\b', logs)) == 1, job
    assert len(re.findall(rf'Ignored duplicate or stale delivery for job={jobs[1]} attempt=0\b', logs)) == 1
    assert not check['sandbox_ids']()
    assert set(docker('volume', 'ls', '-q', '--filter', 'dangling=true').split()) - volumes == set()
    assert sql(f"SELECT COUNT(*) FROM submission WHERE id IN ({','.join(map(str, (first_submission, second_submission, control_submission)))})") == '3'
    (output / 'workers.log').write_text('\n'.join(line for line in logs.splitlines()
                                                   if any(f'job={job} ' in line for job in jobs)) + '\n', encoding='utf-8')
    record('PASS publisher takeover and Confirm crash', jobs=jobs, sent=sent_rows, broker=after,
           publish_delta=after['publish'] - before['publish'], ack_delta=after['ack'] - before['ack'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    run(args.output, worker_count=2)


if __name__ == '__main__':
    main()
