import json
import math
import os
import resource
import signal
import subprocess
import sys
import tempfile
import time
from functools import partial
from pathlib import Path


OUTPUT_LIMIT = 64 * 1024
SOURCE = Path('/work/main.py')


def oom_count():
    for path in ('/sys/fs/cgroup/memory.events', '/sys/fs/cgroup/memory/memory.oom_control'):
        try:
            return int(dict(line.split() for line in Path(path).read_text().splitlines())['oom_kill'])
        except (OSError, KeyError, ValueError):
            continue
    return None


def limit_process(memory_bytes, seconds):
    resource.setrlimit(resource.RLIMIT_FSIZE, (OUTPUT_LIMIT, OUTPUT_LIMIT))
    resource.setrlimit(resource.RLIMIT_AS, (memory_bytes, memory_bytes))
    resource.setrlimit(resource.RLIMIT_NPROC, (32, 32))
    cpu_seconds = max(1, math.ceil(seconds))
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds + 1))
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})


def execute(seconds, memory_bytes):
    compile_started = time.perf_counter()
    try:
        compile(SOURCE.read_bytes(), str(SOURCE), 'exec')
    except SyntaxError:
        return {'status': 'CE'}
    compile_ms = round((time.perf_counter() - compile_started) * 1000, 3)

    oom_before = oom_count()
    started = time.monotonic()
    with open('/work/input.txt', 'rb') as stdin, tempfile.TemporaryFile(dir='/tmp') as stdout, \
            tempfile.TemporaryFile(dir='/tmp') as stderr:
        child = subprocess.Popen([sys.executable, '-I', '-B', '-u', str(SOURCE)], stdin=stdin,
                                 stdout=stdout, stderr=stderr, preexec_fn=partial(limit_process, memory_bytes, seconds))
        try:
            exit_code = child.wait(timeout=seconds)
            timed_out = False
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()
            timed_out = True

        report = {'timeMs': round((time.monotonic() - started) * 1000),
                  'compileMs': compile_ms,
                  'memoryKb': resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss}
        oom_after = oom_count()
        stdout.seek(0)
        stderr.seek(0)
        output = stdout.read(OUTPUT_LIMIT)
        error = stderr.read(OUTPUT_LIMIT)
        if timed_out or exit_code == -signal.SIGXCPU:
            report['status'] = 'TLE'
        elif (oom_before is not None and oom_after is not None and oom_after > oom_before
                or exit_code and error.rstrip().endswith(b'MemoryError')):
            report['status'] = 'MLE'
        elif exit_code or max(len(output), len(error)) >= OUTPUT_LIMIT:
            report['status'] = 'RE'
        else:
            report.update(status='OK', output=output.decode('utf-8', errors='replace'))
        return report


if __name__ == '__main__':
    print(json.dumps(execute(float(sys.argv[1]), int(sys.argv[2]))), flush=True)
