import io
import json
import logging
import os
import re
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
from docker.types import LogConfig, Mount


BACKEND = os.getenv('BACKEND_URL', 'http://backend:8080/api')
HEADERS = {'X-Judge-Token': os.getenv('JUDGE_SERVICE_TOKEN', '')}
JUDGE_IMAGE = os.getenv('JUDGE_IMAGE', 'python:3.12.12-slim-bookworm')
COMPILED_IMAGE = os.getenv('JUDGE_COMPILED_IMAGE', 'oj-judge-runtime:1.0')
SOURCE_NAMES = {'python': 'main.py', 'c': 'main.c', 'cpp': 'main.cpp', 'java': 'Main.java'}
SANDBOX = Path(__file__).with_name('sandbox.py').read_text(encoding='utf-8')
SANDBOX_SCOPE = os.getenv('JUDGE_SANDBOX_SCOPE', 'oj')
PROFILE = os.getenv('JUDGE_PROFILE') == '1'
SCOPE_LABEL = 'oj.judge.scope'
EXPIRATION_LABEL = 'oj.judge.expires'
logger = logging.getLogger(__name__)


def api(method, path, **kwargs):
    response = requests.request(method, BACKEND + path, headers=HEADERS, timeout=10, **kwargs)
    response.raise_for_status()
    return response.json()['data']


def strip_java_comments(code):
    return re.sub(r'//[^\n]*|/\*.*?\*/', ' ', code, flags=re.DOTALL)


def source_name(language, code):
    if language == 'java':
        # Only an identifier may become the archive filename.
        cleaned = strip_java_comments(code)
        declaration = re.search(r'\bpublic\s+(?:(?:final|abstract|strictfp)\s+)*class\s+([A-Za-z_$][\w$]{0,120})\b', cleaned, re.ASCII)
        if declaration:
            return declaration.group(1) + '.java'
    return SOURCE_NAMES[language]


def normalize_output(text):
    lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    lines = [line.rstrip() for line in lines]
    while lines and lines[-1] == '':
        lines.pop()
    return '\n'.join(lines)


def copy_files(container, files):
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode='w') as tar:
        for name, content in files:
            data = content.encode('utf-8')
            info = tarfile.TarInfo(name)
            info.mode = 0o444
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    if not container.put_archive('/work', archive.getvalue()):
        raise RuntimeError('Docker did not accept the judge input')


def copy_case(container, code, stdin, language):
    copy_files(container, ((source_name(language, code), code), ('input.txt', stdin)))


def remove_container(container):
    try:
        container.remove(force=True, v=True)
    except NotFound:
        pass


def clean_expired_sandboxes(client):
    # List results already contain labels. A separate inspect can race with another worker's removal.
    for container in client.containers.list(all=True, filters={'label': f'{SCOPE_LABEL}={SANDBOX_SCOPE}'}, sparse=True):
        expiration = container.attrs.get('Labels', {}).get(EXPIRATION_LABEL)
        if expiration and int(expiration) <= time.time():
            remove_container(container)


def reap_sandboxes(stop):
    while not stop.is_set():
        try:
            with closing(docker.from_env(timeout=15)) as client:
                clean_expired_sandboxes(client)
        except docker.errors.DockerException:
            logger.warning('Could not clean expired judge sandboxes', exc_info=True)
        stop.wait(30)


def elapsed_ms(started):
    return round((time.perf_counter() - started) * 1000, 3)


def remove_volume(volume):
    try:
        volume.remove(force=True)
    except NotFound:
        pass
    except docker.errors.APIError:
        logger.warning('Could not remove judge build volume %s', volume.name, exc_info=True)


def compile_submission(client, code, time_limit_ms, memory_limit_kb, language, build_vol_name):
    seconds = time_limit_ms / 1000
    memory = memory_limit_kb * 1024
    container_memory = max(memory, (384 if language == 'java' else 256) * 1024**2)
    container = client.containers.create(
        COMPILED_IMAGE,
        ['python', '-I', '-B', '-c', SANDBOX, '--compile', language, str(seconds), str(memory)],
        user='65534:65534', working_dir='/work',
        mounts=[
            Mount('/work', None, type='volume'),
            Mount('/run/judge', build_vol_name, type='volume', read_only=False),
        ],
        read_only=True, tmpfs={'/tmp': 'rw,noexec,nosuid,nodev,size=16m'},
        network_mode='none', mem_limit=container_memory, memswap_limit=container_memory, nano_cpus=1_000_000_000,
        pids_limit=32, cap_drop=['ALL'], security_opt=['no-new-privileges'],
        log_config=LogConfig(type='json-file', config={'max-size': '1m', 'max-file': '1'}),
        labels={SCOPE_LABEL: SANDBOX_SCOPE, EXPIRATION_LABEL: str(int(time.time() + 120))},
    )
    try:
        copy_files(container, ((source_name(language, code), code),))
        container.start()
        waited = container.wait(timeout=30)
        container.reload()
        if container.attrs['State'].get('OOMKilled'):
            return {'status': 'CE', 'error': 'Compilation exceeded memory limit'}
        if waited['StatusCode'] != 0:
            raise RuntimeError(f"Compile runner exited with status {waited['StatusCode']}")
        return json.loads(container.logs(stdout=True, stderr=False))
    finally:
        remove_container(container)


def execute_compiled_case(client, case, time_limit_ms, memory_limit_kb, language, build_vol_name, main_class=None, timing=None):
    seconds = time_limit_ms / 1000
    memory = memory_limit_kb * 1024
    container_memory = max(memory, (384 if language == 'java' else 256) * 1024**2)
    cmd = ['python', '-I', '-B', '-c', SANDBOX, '--run', language, str(seconds), str(memory)]
    if main_class:
        cmd.append(main_class)
    started = time.perf_counter()
    container = client.containers.create(
        COMPILED_IMAGE, cmd,
        user='65534:65534', working_dir='/work',
        mounts=[
            Mount('/work', None, type='volume'),
            Mount('/run/judge', build_vol_name, type='volume', read_only=True),
        ],
        read_only=True, tmpfs={'/tmp': 'rw,noexec,nosuid,nodev,size=16m'},
        network_mode='none', mem_limit=container_memory, memswap_limit=container_memory, nano_cpus=1_000_000_000,
        pids_limit=32, cap_drop=['ALL'], security_opt=['no-new-privileges'],
        log_config=LogConfig(type='json-file', config={'max-size': '1m', 'max-file': '1'}),
        labels={SCOPE_LABEL: SANDBOX_SCOPE, EXPIRATION_LABEL: str(int(time.time() + seconds + 120))},
    )
    try:
        if timing is not None:
            timing['create_ms'] = elapsed_ms(started)
        copy_files(container, (('input.txt', case['input']),))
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
            report['status'] = 'AC' if normalize_output(output) == normalize_output(case['expectedOutput']) else 'WA'
        return report
    finally:
        remove_container(container)


def execute_case(client, code, case, time_limit_ms, memory_limit_kb, timing=None, language='python'):
    seconds = time_limit_ms / 1000
    memory = memory_limit_kb * 1024
    compiled = language != 'python'
    # Compilers and sandbox.py need container headroom; student process still gets problem limit.
    container_memory = (
        max(memory, (384 if language == 'java' else 256) * 1024**2)
        if compiled
        else max(memory + 32 * 1024**2, 64 * 1024**2)
    )
    tmpfs = {'/tmp': 'rw,noexec,nosuid,nodev,size=16m'}
    if compiled:
        tmpfs['/run/judge'] = 'rw,exec,nosuid,nodev,size=64m,uid=65534,gid=65534,mode=0700'
    started = time.perf_counter()
    container = client.containers.create(
        COMPILED_IMAGE if compiled else JUDGE_IMAGE,
        ['python', '-I', '-B', '-c', SANDBOX, language, str(seconds), str(memory)],
        user='65534:65534', working_dir='/work', mounts=[Mount('/work', None, type='volume')],
        read_only=True, tmpfs=tmpfs,
        network_mode='none', mem_limit=container_memory, memswap_limit=container_memory, nano_cpus=1_000_000_000,
        pids_limit=32, cap_drop=['ALL'], security_opt=['no-new-privileges'],
        log_config=LogConfig(type='json-file', config={'max-size': '1m', 'max-file': '1'}),
        labels={SCOPE_LABEL: SANDBOX_SCOPE, EXPIRATION_LABEL: str(int(time.time() + seconds + 120))},
    )
    try:
        if timing is not None:
            timing['create_ms'] = elapsed_ms(started)
        started = time.perf_counter()
        copy_case(container, code, case['input'], language)
        if timing is not None:
            timing['copy_ms'] = elapsed_ms(started)
        started = time.perf_counter()
        container.start()
        if timing is not None:
            timing['start_ms'] = elapsed_ms(started)
        started = time.perf_counter()
        waited = container.wait(timeout=seconds + (30 if compiled else 10))
        if timing is not None:
            timing['wait_ms'] = elapsed_ms(started)
        started = time.perf_counter()
        container.reload()
        if container.attrs['State'].get('OOMKilled'):
            return {'status': 'MLE'}
        if waited['StatusCode'] != 0:
            raise RuntimeError(f"Sandbox runner exited with status {waited['StatusCode']}")
        report = json.loads(container.logs(stdout=True, stderr=False))
        if timing is not None:
            timing['read_ms'] = elapsed_ms(started)
            timing['compile_ms'] = report.get('compileMs')
            timing['run_ms'] = report.get('timeMs')
        if report['status'] == 'OK':
            output = report.pop('output')
            report['status'] = 'AC' if normalize_output(output) == normalize_output(case['expectedOutput']) else 'WA'
        return report
    finally:
        started = time.perf_counter()
        remove_container(container)
        if timing is not None:
            timing['cleanup_ms'] = elapsed_ms(started)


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


def judge(task, lost_lease, publish_progress, timing=None):
    if task['language'] not in SOURCE_NAMES or not task['testCases']:
        raise RuntimeError('Judge task has no supported language or test cases')
    times = []
    memory = []
    samples = []
    diagnostics = []
    total_samples = sum(not case['isHidden'] for case in task['testCases'])
    started = time.perf_counter()
    error_detail = None
    compiled = task['language'] != 'python'
    with closing(docker.from_env(timeout=15)) as client:
        clean_expired_sandboxes(client)
        if not compiled:
            try:
                client.images.get(JUDGE_IMAGE)
            except ImageNotFound:
                client.images.pull(JUDGE_IMAGE)
        else:
            client.images.get(COMPILED_IMAGE)
        if timing is not None:
            timing['docker_setup_ms'] = elapsed_ms(started)
        build_vol = None
        main_class = None
        try:
            if compiled:
                build_vol = client.volumes.create(labels={SCOPE_LABEL: SANDBOX_SCOPE})
                # Initialize volume permissions so UID 65534 can write compiled output.
                init_c = client.containers.create(
                    COMPILED_IMAGE, ['chown', '65534:65534', '/run/judge'],
                    mounts=[Mount('/run/judge', build_vol.name, type='volume', read_only=False)],
                    network_mode='none', labels={SCOPE_LABEL: SANDBOX_SCOPE, EXPIRATION_LABEL: str(int(time.time() + 60))},
                )
                try:
                    init_c.start()
                    init_c.wait(timeout=10)
                finally:
                    remove_container(init_c)
                comp = compile_submission(client, task['code'], task['timeLimitMs'], task['memoryLimitKb'],
                                          task['language'], build_vol.name)
                if comp['status'] != 'OK':
                    status = comp['status']
                    error_detail = comp.get('error')
                    return {'status': status, 'timeUsedMs': None, 'memoryKb': None,
                            'sampleResults': json.dumps([]), 'diagnostics': json.dumps({'testCases': []}),
                            'errorMessage': error_detail or f'Judge result: {status}'}
                main_class = comp.get('mainClass')
            for case in task['testCases']:
                if lost_lease.is_set():
                    return None
                case_timing = {} if timing is not None else None
                if compiled:
                    result = execute_compiled_case(client, case, task['timeLimitMs'], task['memoryLimitKb'],
                                                   task['language'], build_vol.name, main_class, case_timing)
                else:
                    result = execute_case(client, task['code'], case, task['timeLimitMs'], task['memoryLimitKb'],
                                          case_timing, task['language'])
                if timing is not None:
                    timing['cases'].append(case_timing)
                status = result['status']
                if status == 'CE':
                    error_detail = result.get('error')
                    break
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
        finally:
            if build_vol is not None:
                remove_volume(build_vol)
    error_message = None if status == 'AC' else (error_detail or f'Judge result: {status}')
    return {'status': status, 'timeUsedMs': max(times, default=None), 'memoryKb': max(memory, default=None),
            'sampleResults': json.dumps(samples), 'diagnostics': json.dumps({'testCases': diagnostics}),
            'errorMessage': error_message}


def retry_job(path, token):
    try:
        api('POST', path + '/retry', json={'executionToken': token})
        return 'ack'
    except requests.HTTPError as exc:
        return 'ack' if exc.response.status_code in (404, 409) else 'requeue'
    except requests.RequestException:
        return 'requeue'


def handle_message(body, delivery_ms=None):
    try:
        message = json.loads(body)
        job_id = message['jobId']
        attempt = message.get('attempt', 0)
        if type(job_id) is not int or job_id <= 0 or type(attempt) is not int or attempt < 0:
            raise ValueError('Invalid judge job ID or attempt')
    except (KeyError, ValueError, TypeError):
        logger.warning('Rejecting malformed judge delivery')
        return 'reject'

    timing = {'job': job_id, 'attempt': attempt, 'delivery_ms': delivery_ms, 'cases': []} if PROFILE else None
    started_at = time.perf_counter()
    path = f'/internal/judge/jobs/{job_id}'
    try:
        started = api('POST', path + '/start', json={'attempt': attempt})
        if timing is not None:
            timing['start_api_ms'] = elapsed_ms(started_at)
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
        stage = time.perf_counter()
        task = api('GET', path)
        if timing is not None:
            timing['task_api_ms'] = elapsed_ms(stage)
        stage = time.perf_counter()
        result = judge(task, lost_lease, publish_progress, timing)
        if timing is not None:
            timing['judge_ms'] = elapsed_ms(stage)
        if result is not None and not lost_lease.is_set():
            stage = time.perf_counter()
            payload = {'jobId': job_id, 'executionToken': token, **result}
            for retry_idx in range(3):
                try:
                    api('POST', path + '/result', json=payload)
                    break
                except requests.RequestException:
                    if retry_idx == 2:
                        raise
                    time.sleep(1 + retry_idx)
            if timing is not None:
                timing['result_api_ms'] = elapsed_ms(stage)
                timing['worker_ms'] = elapsed_ms(started_at)
                logger.info('W2_JOB_TIMING %s', json.dumps(timing, separators=(',', ':')))
            logger.info('Completed job=%s attempt=%s verdict=%s', job_id, attempt, result['status'])
        return 'ack'
    except docker.errors.DockerException as exc:
        logger.warning('Docker execution failed for job=%s: %s', job_id, type(exc).__name__)
        return retry_job(path, token)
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

    def process(delivery_tag, body, delivery_ms):
        try:
            outcome = handle_message(body, delivery_ms)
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
            delivery_ms = time.time_ns() // 1_000_000 if PROFILE else None
            executor.submit(process, method.delivery_tag, body, delivery_ms)

        channel.basic_consume(queue='oj.judge.queue', on_message_callback=dispatch)
        logger.info('Judge worker ready')
        channel.start_consuming()


def main():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    if len(HEADERS['X-Judge-Token']) < 32 or not HEADERS['X-Judge-Token'].strip():
        raise RuntimeError('JUDGE_SERVICE_TOKEN must be a private random token of at least 32 characters')
    parameters = pika.ConnectionParameters(
        host=os.getenv('RABBITMQ_HOST', 'rabbitmq'),
        port=int(os.getenv('RABBITMQ_PORT', '5672')),
        credentials=pika.PlainCredentials(os.getenv('RABBITMQ_USERNAME', 'oj'), os.getenv('RABBITMQ_PASSWORD', 'ojpass')),
        heartbeat=60,
    )
    while True:
        try:
            with pika.BlockingConnection(parameters) as connection:
                stop = threading.Event()
                reaper = threading.Thread(target=reap_sandboxes, args=(stop,), daemon=True)
                reaper.start()
                try:
                    consume(connection)
                finally:
                    stop.set()
        except pika.exceptions.AMQPError:
            logger.warning('RabbitMQ connection lost; reconnecting in 3s', exc_info=True)
            time.sleep(3)


if __name__ == '__main__':
    main()
