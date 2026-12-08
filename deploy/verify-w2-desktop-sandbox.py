"""Exercise the real Worker and its Docker sandboxes on an isolated test engine."""

import errno
import inspect
import json
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from urllib.request import urlopen

import docker
from docker.errors import NotFound

import worker


MEMORY_KB = 64 * 1024
MEMORY_BYTES = MEMORY_KB * 1024
ANSWER = 'print(sum(map(int, input().split())))'
CASE = {'caseNo': 1, 'input': '1 2\n', 'expectedOutput': '3\n', 'isHidden': False}


def log(label, value):
    print(label, json.dumps(value, sort_keys=True), flush=True)


def judge(code, time_ms=1000):
    return worker.judge({'language': 'python', 'code': code, 'testCases': [CASE],
                         'timeLimitMs': time_ms, 'memoryLimitKb': MEMORY_KB},
                        threading.Event(), lambda *_: None)


def boundary_checks(peer_ip):
    # This function runs as a submitted program, inside the real process limits.
    import ctypes
    import os
    import resource
    import socket
    import subprocess
    from pathlib import Path

    def observed_errno(action):
        try:
            action()
        except OSError as exc:
            return exc.errno
        return 0

    status = dict(row.split(':', 1) for row in Path('/proc/self/status').read_text().splitlines())
    libc = ctypes.CDLL(None, use_errno=True)
    result = libc.unshare(0)  # Zero flags request no namespace changes.
    script = Path('/tmp/probe-script')
    script.write_text('#!/bin/sh\nexit 0\n')
    script.chmod(0o700)
    return {
        'uid_gid': (os.getuid(), os.getgid()),
        'cap_eff_bnd': [status[key].strip() for key in ('CapEff', 'CapBnd')],
        'no_new_privs': int(status['NoNewPrivs']),
        'seccomp_mode': int(status['Seccomp']),
        'unshare_zero_errno': ctypes.get_errno() if result == -1 else 0,
        'setuid_zero_errno': observed_errno(lambda: os.setuid(0)),
        'interfaces': sorted(name for _, name in socket.if_nameindex()),
        'peer_connect_errno': observed_errno(lambda: socket.create_connection((peer_ip, 18191), 0.5).close()),
        'source_mode': Path('/work/main.py').stat().st_mode & 0o777,
        'input_mode': Path('/work/input.txt').stat().st_mode & 0o777,
        'input': input(),
        'rootfs_write_errno': observed_errno(lambda: Path('/etc/oj-boundary-check').touch()),
        'work_write_errno': observed_errno(lambda: Path('/work/oj-boundary-check').touch()),
        'tmp_execute_errno': observed_errno(lambda: subprocess.run([str(script)], check=True)),
        'docker_socket_exists': Path('/var/run/docker.sock').exists(),
        'cpu_affinity': len(os.sched_getaffinity(0)),
        'rlimit_cpu': resource.getrlimit(resource.RLIMIT_CPU),
        'rlimit_as': resource.getrlimit(resource.RLIMIT_AS),
        'rlimit_nproc': resource.getrlimit(resource.RLIMIT_NPROC),
        'rlimit_fsize': resource.getrlimit(resource.RLIMIT_FSIZE),
    }


def cgroup_checks():
    # Docker exec starts this trusted diagnostic in the same cgroup and outside
    # the Python submission's RLIMITs, so each Docker limit can be measured directly.
    import errno
    import os
    import signal
    import subprocess
    import sys
    import threading
    import time
    from pathlib import Path

    base = Path('/sys/fs/cgroup')

    def read(name):
        return (base / name).read_text().strip()

    def counters(name):
        return {key: int(value) for key, value in (line.split() for line in read(name).splitlines())}

    before = counters('cpu.stat')
    cpus = sorted(os.sched_getaffinity(0))[:2]
    children = []
    for cpu in cpus:
        pid = os.fork()
        if pid == 0:
            os.sched_setaffinity(0, {cpu})
            deadline = time.monotonic() + 0.9
            while time.monotonic() < deadline:
                pass
            os._exit(0)
        children.append(pid)
    cpu_exits = [os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) for pid in children]
    after = counters('cpu.stat')
    print('CPU', read('cpu.max'), cpus, cpu_exits,
          {key: after[key] - before[key] for key in ('usage_usec', 'nr_throttled', 'throttled_usec')}, flush=True)
    cpu_ok = (len(cpus) == 2 and cpu_exits == [0, 0] and read('cpu.max').split() == ['100000', '100000']
              and after['nr_throttled'] > before['nr_throttled'] and after['throttled_usec'] > before['throttled_usec'])

    before = counters('memory.events')
    pressure = subprocess.run([sys.executable, '-I', '-B', '-c',
                               'b = bytearray(96 << 20); b[::4096] = bytes(len(b) // 4096)'], timeout=5)
    after = counters('memory.events')
    print('MEMORY', read('memory.max'), read('memory.swap.max'), pressure.returncode,
          {key: after[key] - before[key] for key in ('max', 'oom', 'oom_kill')}, flush=True)
    memory_ok = (read('memory.max') == str(64 << 20) and read('memory.swap.max') == '0'
                 and pressure.returncode == -signal.SIGKILL and after['oom_kill'] > before['oom_kill'])

    before = counters('pids.events')
    release = threading.Event()
    threads = []
    failure = None
    try:
        for _ in range(32):
            thread = threading.Thread(target=release.wait)
            thread.start()
            threads.append(thread)
    except RuntimeError as exc:
        failure = str(exc)
    finally:
        peak = read('pids.current')
        release.set()
        for thread in threads:
            thread.join()
    after = counters('pids.events')
    print('PIDS', read('pids.max'), peak, len(threads), failure, after['max'] - before['max'], flush=True)
    pids_ok = read('pids.max') == peak == '32' and failure and after['max'] > before['max']

    stat = os.statvfs('/tmp')
    capacity = stat.f_blocks * stat.f_frsize
    written = 0
    error = None
    path = Path('/tmp/probe-capacity')
    try:
        with path.open('wb', buffering=0) as output:
            block = bytes(1 << 20)
            for _ in range(17):
                written += output.write(block)
    except OSError as exc:
        error = exc.errno
    finally:
        path.unlink(missing_ok=True)
    print('TMPFS', capacity, written, error, flush=True)
    assert all((cpu_ok, memory_ok, pids_ok, capacity == 16 << 20 and error == errno.ENOSPC)), 'cgroup or tmpfs check failed'


def wait_for(read):
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        value = read()
        if value:
            return value
        time.sleep(0.08)
    raise AssertionError('Timed out waiting for the live sandbox')


def check_boundaries(client, peer_ip, scope_filter):
    source = 'import json, time\nfrom pathlib import Path\n' + inspect.getsource(boundary_checks) + f'''
report = Path('/tmp/probe-result.json')
temp = report.with_suffix('.partial')
temp.write_text(json.dumps(boundary_checks({peer_ip!r})))
temp.replace(report)
while not Path('/tmp/probe-done').exists():
    time.sleep(0.02)
print(3)
'''
    with ThreadPoolExecutor(max_workers=1) as executor:
        verdict = executor.submit(judge, source, 15000)
        container, = wait_for(lambda: client.containers.list(filters=scope_filter))
        work, = [mount for mount in container.attrs['Mounts'] if mount['Destination'] == '/work']
        config = container.attrs['HostConfig']
        selected = {key: config[key] for key in ('NetworkMode', 'ReadonlyRootfs', 'Tmpfs', 'Memory', 'MemorySwap',
                                                  'NanoCpus', 'PidsLimit', 'CapDrop', 'SecurityOpt', 'Privileged')}
        log('LIVE_SANDBOX', {'id': container.id, 'work_volume': work['Name'], 'mounts': container.attrs['Mounts'],
                             'user': container.attrs['Config']['User'], **selected})
        try:
            def read_report():
                result = container.exec_run(['cat', '/tmp/probe-result.json'])
                return result.output if result.exit_code == 0 else None

            actual = json.loads(wait_for(read_report))
            log('SUBMISSION_BOUNDARIES', actual)
            expected = {'uid_gid': [65534, 65534], 'cap_eff_bnd': ['0' * 16] * 2, 'no_new_privs': 1,
                        'seccomp_mode': 2, 'unshare_zero_errno': errno.EPERM, 'setuid_zero_errno': errno.EPERM,
                        'interfaces': ['lo'], 'peer_connect_errno': errno.ENETUNREACH, 'source_mode': 0o444,
                        'input_mode': 0o444, 'input': '1 2', 'rootfs_write_errno': errno.EROFS,
                        'work_write_errno': errno.EACCES, 'tmp_execute_errno': errno.EACCES,
                        'docker_socket_exists': False, 'cpu_affinity': 1, 'rlimit_cpu': [15, 16],
                        'rlimit_as': [MEMORY_BYTES] * 2, 'rlimit_nproc': [32, 32], 'rlimit_fsize': [65536] * 2}
            diagnostic = container.exec_run(['python', '-I', '-B', '-c', inspect.getsource(cgroup_checks)
                                             + '\ncgroup_checks()'])
            print(diagnostic.output.decode(), end='', flush=True)
            assert diagnostic.exit_code == 0, diagnostic.exit_code
            assert actual == expected, {key: (expected[key], actual[key]) for key in expected
                                        if actual[key] != expected[key]}
            assert work['Type'] == 'volume' and all(mount['Type'] != 'bind' for mount in container.attrs['Mounts'])
            assert not config['Privileged'] and config['NetworkMode'] == 'none'
        finally:
            container.exec_run(['touch', '/tmp/probe-done'])
        result = verdict.result()
        # The deliberate cgroup OOM above is visible to the Worker and is
        # expected to produce MLE for this instrumented sandbox.
        log('CGROUP_OOM_VERDICT', result)
        assert result['status'] == 'MLE', result

    for get, identifier in ((client.containers.get, container.id), (client.volumes.get, work['Name'])):
        try:
            get(identifier)
        except NotFound:
            log('REMOVED', identifier)
        else:
            raise AssertionError(f'Unexpected residue {identifier}')
    isolated = judge("from pathlib import Path\nassert not Path('/tmp/probe-script').exists()\n" + ANSWER)
    log('NEXT_CASE_TEMP_ISOLATION', isolated)
    assert isolated['status'] == 'AC', isolated


def main():
    assert worker.SANDBOX_SCOPE.endswith('-probe'), 'Use a dedicated sandbox scope ending in -probe'
    scope_filter = {'label': f'{worker.SCOPE_LABEL}={worker.SANDBOX_SCOPE}'}
    peer_ip = socket.gethostbyname('probe-peer')
    with urlopen(f'http://{peer_ip}:18191/', timeout=3) as response:
        log('PEER_POSITIVE_CONTROL', {'ip': peer_ip, 'http': response.status})
        assert response.status == 200

    with closing(docker.from_env(timeout=25)) as client:
        assert not client.containers.list(all=True, filters=scope_filter), 'Start with an unused probe scope'
        before = {volume.name for volume in client.volumes.list(filters={'dangling': True})}
        log('ENGINE', {'version': client.version()['Version'], 'kernel': client.info()['KernelVersion'],
                       'cgroup': client.info()['CgroupVersion'], 'security': client.info()['SecurityOptions']})
        examples = (
            ('normal', ANSWER, 'AC'), ('wrong output', 'print(0)', 'WA'), ('syntax error', 'def invalid(:', 'CE'),
            ('runtime exception', 'raise ValueError("test fixture")', 'RE'),
            ('wall deadline', 'import time\ntime.sleep(3)', 'TLE'), ('busy loop', 'while True: pass', 'TLE'),
            ('address space', 'bytearray(256 * 1024 * 1024)', 'MLE'), ('output cap', 'print("x" * 70000)', 'RE'),
        )
        try:
            for label, source, expected in examples:
                result = judge(source)
                log('VERDICT', {'test': label, 'expected': expected, **result})
                assert result['status'] == expected, result
                if expected == 'TLE':
                    assert 900 <= result['timeUsedMs'] < 1800, result
            check_boundaries(client, peer_ip, scope_filter)
        finally:
            remaining = [container.id for container in client.containers.list(all=True, filters=scope_filter)]
            new_dangling = sorted({volume.name for volume in client.volumes.list(filters={'dangling': True})} - before)
            log('CLEANUP', {'scoped_containers': remaining, 'new_dangling_volumes': new_dangling})
            assert not remaining and not new_dangling
    print('PASS production Worker and live Docker sandbox checks', flush=True)


if __name__ == '__main__':
    main()
