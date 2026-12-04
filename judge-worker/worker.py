import io
import json
import logging
import os
import tarfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import docker
import pika
import requests
from docker.errors import ImageNotFound, NotFound
from docker.types import LogConfig


BACKEND = os.getenv('BACKEND_URL', 'http://backend:8080/api')
HEADERS = {'X-Judge-Token': os.getenv('JUDGE_SERVICE_TOKEN', 'oj-dev-judge-token')}
JUDGE_IMAGE = os.getenv('JUDGE_IMAGE', 'python:3.12.12-slim-bookworm')
SANDBOX = Path(__file__).with_name('sandbox.py').read_text(encoding='utf-8')
SANDBOX_SCOPE = os.getenv('JUDGE_SANDBOX_SCOPE', 'oj')
SCOPE_LABEL = 'oj.judge.scope'
EXPIRATION_LABEL = 'oj.judge.expires'
logger = logging.getLogger(__name__)


def api(method, path, **kwargs):
    response = requests.request(method, BACKEND + path, headers=HEADERS, timeout=10, **kwargs)
    response.raise_for_status()
    return response.json()['data']


def copy_case(container, code, stdin):
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode='w') as tar:
        for name, content in (('main.py', code), ('input.txt', stdin)):
            data = content.encode('utf-8')
            info = tarfile.TarInfo(name)
            info.mode = 0o444
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    if not container.put_archive('/work', archive.getvalue()):
        raise RuntimeError('Docker did not accept the judge input')


def remove_container(container):
    try:
        container.remove(force=True, v=True)
    except NotFound:
        pass


def clean_expired_sandboxes(client):
    for container in client.containers.list(all=True, filters={'label': f'{SCOPE_LABEL}={SANDBOX_SCOPE}'}):
        expiration = container.labels.get(EXPIRATION_LABEL)
        if expiration and int(expiration) <= time.time():
            remove_container(container)


def execute_case(client, code, case, time_limit_ms, memory_limit_kb):
    seconds = time_limit_ms / 1000
    memory = memory_limit_kb * 1024
    container = client.containers.create(
        JUDGE_IMAGE, ['python', '-I', '-B', '-c', SANDBOX, str(seconds), str(memory)],
        user='65534:65534', working_dir='/work', volumes=['/work'],
        read_only=True, tmpfs={'/tmp': 'rw,noexec,nosuid,nodev,size=16m'},
        network_mode='none', mem_limit=memory, memswap_limit=memory, nano_cpus=1_000_000_000,
        pids_limit=32, cap_drop=['ALL'], security_opt=['no-new-privileges'],
        log_config=LogConfig(type='json-file', config={'max-size': '1m', 'max-file': '1'}),
        labels={SCOPE_LABEL: SANDBOX_SCOPE, EXPIRATION_LABEL: str(int(time.time() + seconds + 120))},
    )
    try:
        copy_case(container, code, case['input'])
        container.start()
        waited = container.wait(timeout=seconds + 10)
        container.reload()
        if container.attrs['State'].get('OOMKilled'):
            return {'status': 'MLE'}
        if waited['StatusCode'] != 0:
            raise RuntimeError(f"Sandbox runner exited with status {waited['StatusCode']}")
        report = json.loads(container.logs(stdout=True, stderr=False))
        if report['status'] == 'OK':
            output = report.pop('output')
            report['status'] = 'AC' if output.strip() == case['expectedOutput'].strip() else 'WA'
        return report
    finally:
        remove_container(container)


def heartbeat_loop(stop, lost_lease, path, token, lease_seconds):
    interval = min(60, lease_seconds / 3)
    while not stop.wait(interval):
        try:
            api('POST', path + '/heartbeat', json={'executionToken': token})
        except requests.HTTPError as exc:
            if exc.response.status_code == 409:
                lost_lease.set()
                return
            logger.warning('Heartbeat rejected for %s with HTTP %s', path, exc.response.status_code)
        except requests.RequestException:
            logger.warning('Heartbeat could not reach backend for %s', path)


def judge(task, lost_lease, publish_progress):
    if task['language'] != 'python' or not task['testCases']:
        raise RuntimeError('Judge task has no supported language or test cases')
    times = []
    memory = []
    samples = []
    diagnostics = []
    total_samples = sum(not case['isHidden'] for case in task['testCases'])
    with closing(docker.from_env(timeout=15)) as client:
        clean_expired_sandboxes(client)
        try:
            client.images.get(JUDGE_IMAGE)
        except ImageNotFound:
            client.images.pull(JUDGE_IMAGE)
        for case in task['testCases']:
            if lost_lease.is_set():
                return None
            result = execute_case(client, task['code'], case, task['timeLimitMs'], task['memoryLimitKb'])
            status = result['status']
            elapsed = result.get('timeMs')
            if elapsed is not None:
                times.append(elapsed)
            if result.get('memoryKb') is not None:
                memory.append(result['memoryKb'])
            diagnostics.append({'caseId': case['caseNo'], 'status': status, 'executionTimeMs': elapsed})
            if not case['isHidden']:
                samples.append({'caseNo': case['caseNo'], 'passed': status == 'AC', 'timeUsedMs': elapsed})
                publish_progress(sum(sample['passed'] for sample in samples), total_samples)
            if status != 'AC':
                break
    return {'status': status, 'timeUsedMs': max(times, default=None), 'memoryKb': max(memory, default=None),
            'sampleResults': json.dumps(samples), 'diagnostics': json.dumps({'testCases': diagnostics}),
            'errorMessage': None if status == 'AC' else f'Judge result: {status}'}


def retry_job(path, token):
    try:
        api('POST', path + '/retry', json={'executionToken': token})
        return 'ack'
    except requests.HTTPError as exc:
        return 'ack' if exc.response.status_code in (404, 409) else 'requeue'
    except requests.RequestException:
        return 'requeue'


def handle_message(body):
    try:
        message = json.loads(body)
        job_id = message['jobId']
        attempt = message.get('attempt', 0)
        if type(job_id) is not int or job_id <= 0 or type(attempt) is not int or attempt < 0:
            raise ValueError('Invalid judge job ID or attempt')
    except (KeyError, ValueError, TypeError):
        logger.warning('Rejecting malformed judge delivery')
        return 'reject'

    path = f'/internal/judge/jobs/{job_id}'
    try:
        started = api('POST', path + '/start', json={'attempt': attempt})
    except requests.HTTPError as exc:
        return 'reject' if exc.response.status_code in (400, 404) else 'requeue'
    except requests.RequestException:
        return 'requeue'
    token = started.get('executionToken')
    if not token:
        logger.info('Ignored duplicate or stale delivery for job=%s attempt=%s', job_id, attempt)
        return 'ack'

    stop = threading.Event()
    lost_lease = threading.Event()
    heartbeat = threading.Thread(target=heartbeat_loop,
                                 args=(stop, lost_lease, path, token, started['leaseSeconds']), daemon=True)
    heartbeat.start()

    def publish_progress(passed, total):
        try:
            api('POST', path + '/heartbeat', json={'executionToken': token, 'passedCases': passed, 'totalCases': total})
        except requests.HTTPError as exc:
            if exc.response.status_code == 409:
                lost_lease.set()
            else:
                logger.warning('Progress rejected for job=%s with HTTP %s', job_id, exc.response.status_code)
        except requests.RequestException:
            logger.warning('Progress could not reach backend for job=%s', job_id)

    try:
        task = api('GET', path)
        result = judge(task, lost_lease, publish_progress)
        if result is not None and not lost_lease.is_set():
            api('POST', path + '/result', json={'jobId': job_id, 'executionToken': token, **result})
            logger.info('Completed job=%s attempt=%s verdict=%s', job_id, attempt, result['status'])
        return 'ack'
    except requests.HTTPError as exc:
        if exc.response.status_code == 409:
            return 'ack'
        logger.warning('Judge API failed for job=%s with HTTP %s', job_id, exc.response.status_code)
        return retry_job(path, token)
    except Exception as exc:
        logger.warning('Judge execution failed for job=%s: %s', job_id, type(exc).__name__)
        return retry_job(path, token)
    finally:
        stop.set()


def consume(connection):
    channel = connection.channel()
    channel.basic_qos(prefetch_count=1)

    def settle(delivery_tag, outcome):
        if outcome == 'ack':
            channel.basic_ack(delivery_tag)
        else:
            channel.basic_nack(delivery_tag, requeue=outcome == 'requeue')

    def process(delivery_tag, body):
        try:
            outcome = handle_message(body)
        except Exception:
            logger.exception('Unexpected judge delivery failure')
            outcome = 'requeue'
        if outcome == 'requeue':
            time.sleep(3)
        try:
            connection.add_callback_threadsafe(lambda: settle(delivery_tag, outcome))
        except pika.exceptions.ConnectionWrongStateError:
            logger.info('Broker connection closed before delivery acknowledgement')

    with ThreadPoolExecutor(max_workers=1) as executor:
        def dispatch(ch, method, properties, body):
            executor.submit(process, method.delivery_tag, body)

        channel.basic_consume(queue='oj.judge.queue', on_message_callback=dispatch)
        logger.info('Judge worker ready')
        channel.start_consuming()


def main():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    parameters = pika.ConnectionParameters(
        host=os.getenv('RABBITMQ_HOST', 'rabbitmq'),
        port=int(os.getenv('RABBITMQ_PORT', '5672')),
        credentials=pika.PlainCredentials(os.getenv('RABBITMQ_USERNAME', 'oj'), os.getenv('RABBITMQ_PASSWORD', 'ojpass')),
        heartbeat=60,
    )
    with pika.BlockingConnection(parameters) as connection:
        consume(connection)


if __name__ == '__main__':
    main()
