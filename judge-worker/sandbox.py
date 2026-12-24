import glob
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


OUTPUT_LIMIT = 2 * 1024 * 1024
COMPILE_ERROR_LIMIT = 4096
COMPILE_TIMEOUT = 20
COMPILE_FSIZE = 32 * 1024 * 1024
WORK = Path('/work')
TMP = Path('/tmp')
RUN_DIR = Path('/run/judge')
SOURCE_FILES = {
    'python': WORK / 'main.py',
    'c': WORK / 'main.c',
    'cpp': WORK / 'main.cpp',
}


def oom_count():
    for path in ('/sys/fs/cgroup/memory.events', '/sys/fs/cgroup/memory/memory.oom_control'):
        try:
            return int(dict(line.split() for line in Path(path).read_text().splitlines())['oom_kill'])
        except (OSError, KeyError, ValueError):
            continue
    return None


def sanitize_compile_error(text):
    cleaned = text.replace('/work/', '').replace('/run/judge/', '').strip()
    if len(cleaned) > COMPILE_ERROR_LIMIT:
        cleaned = cleaned[:COMPILE_ERROR_LIMIT] + '\n... (truncated)'
    return cleaned or None


# Docker pids_limit enforces 32 tasks per sandbox. RLIMIT_NPROC would
# count all parallel containers sharing UID 65534 and break JVM startup.
def compile_process(memory_bytes, seconds):
    resource.setrlimit(resource.RLIMIT_FSIZE, (COMPILE_FSIZE, COMPILE_FSIZE))
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    cpu_seconds = max(10, math.ceil(seconds) + 15)
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds + 1))


def limit_process(memory_bytes, seconds, limit_address_space):
    resource.setrlimit(resource.RLIMIT_FSIZE, (OUTPUT_LIMIT, OUTPUT_LIMIT))
    if limit_address_space:
        resource.setrlimit(resource.RLIMIT_AS, (memory_bytes, memory_bytes))
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    cpu_seconds = max(1, math.ceil(seconds))
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds + 1))


def kill_group(pid):
    try:
        os.killpg(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    except OSError:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def run_compile(cmd, seconds, memory_bytes):
    with tempfile.TemporaryFile(dir=TMP) as stdout, tempfile.TemporaryFile(dir=TMP) as stderr:
        process = subprocess.Popen(
            cmd, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
            start_new_session=True,
            preexec_fn=partial(compile_process, memory_bytes, seconds),
        )
        try:
            ok = process.wait(timeout=COMPILE_TIMEOUT) == 0
        except subprocess.TimeoutExpired:
            kill_group(process.pid)
            process.wait()
            return False, 'Compilation timed out'
        if ok:
            return True, None
        stderr.seek(0)
        err = stderr.read(COMPILE_ERROR_LIMIT * 2).decode('utf-8', errors='replace')
        return False, sanitize_compile_error(err)


def java_source():
    files = sorted(glob.glob(str(WORK / '*.java')))
    return Path(files[0]) if files else None


def java_main_class(classes_dir, preferred):
    if (classes_dir / f'{preferred}.class').exists():
        return preferred
    top_level = sorted(
        p.relative_to(classes_dir).with_suffix('').as_posix().replace('/', '.')
        for p in classes_dir.rglob('*.class')
        if '$' not in p.name
    )
    return top_level[0] if top_level else preferred


def prepare(language, seconds, memory_bytes):
    compile_started = time.perf_counter()
    classes_dir = RUN_DIR / 'classes'
    if language == 'python':
        source = SOURCE_FILES['python']
        try:
            compile(source.read_bytes(), str(source), 'exec')
        except (SyntaxError, ValueError) as exc:
            msg = sanitize_compile_error(f'{type(exc).__name__}: {exc}')
            return None, {'status': 'CE', 'error': msg}, round((time.perf_counter() - compile_started) * 1000, 3)
        compile_ms = round((time.perf_counter() - compile_started) * 1000, 3)
        return [sys.executable, '-I', '-B', '-u', str(source)], None, compile_ms

    if language == 'c':
        source = SOURCE_FILES['c']
        binary = RUN_DIR / 'program'
        ok, err = run_compile(['gcc', '-O2', '-std=gnu17', '-pipe', '-o', str(binary), str(source)],
                              seconds, memory_bytes)
        compile_ms = round((time.perf_counter() - compile_started) * 1000, 3)
        return ([str(binary)], None, compile_ms) if ok else (None, {'status': 'CE', 'error': err}, compile_ms)

    if language == 'cpp':
        source = SOURCE_FILES['cpp']
        binary = RUN_DIR / 'program'
        ok, err = run_compile(['g++', '-O2', '-std=gnu++17', '-pipe', '-o', str(binary), str(source)],
                              seconds, memory_bytes)
        compile_ms = round((time.perf_counter() - compile_started) * 1000, 3)
        return ([str(binary)], None, compile_ms) if ok else (None, {'status': 'CE', 'error': err}, compile_ms)

    if language == 'java':
        source = java_source()
        if source is None:
            return None, {'status': 'CE', 'error': 'Java source file not found'}, round((time.perf_counter() - compile_started) * 1000, 3)
        classes_dir.mkdir(exist_ok=True)
        ok, err = run_compile([
            'javac', '-J-Xmx128m', '-J-XX:ActiveProcessorCount=1', '-J-XX:+UseSerialGC', '-J-XX:TieredStopAtLevel=1',
            '-J-XX:-UsePerfData', '-encoding', 'UTF-8', '-d', str(classes_dir), str(source),
        ], seconds, memory_bytes)
        compile_ms = round((time.perf_counter() - compile_started) * 1000, 3)
        if not ok:
            return None, {'status': 'CE', 'error': err}, compile_ms
        memory_kb = max(16 * 1024, memory_bytes // 1024)
        xms = min(16 * 1024, memory_kb)
        main_class = java_main_class(classes_dir, source.stem)
        cmd = [
            'java', f'-Xmx{memory_kb}k', f'-Xms{xms}k', '-Xss512k', '-XX:ActiveProcessorCount=1',
            '-XX:+UseSerialGC', '-XX:TieredStopAtLevel=1',
            '-XX:MaxMetaspaceSize=64m', '-XX:MaxDirectMemorySize=16m',
            '-XX:ReservedCodeCacheSize=32m', '-XX:-UsePerfData',
            '-Djava.io.tmpdir=/tmp', '-Dfile.encoding=UTF-8',
            '-cp', str(classes_dir), main_class,
        ]
        return cmd, None, compile_ms

    raise ValueError('unsupported language: ' + language)


def run_student(cmd, language, seconds, memory_bytes):
    limit_address_space = language != 'java'
    oom_before = oom_count()
    with open(WORK / 'input.txt', 'rb') as stdin, tempfile.TemporaryFile(dir=TMP) as stdout, \
            tempfile.TemporaryFile(dir=TMP) as stderr:
        started = time.monotonic()
        process = subprocess.Popen(
            cmd, stdin=stdin, stdout=stdout, stderr=stderr,
            start_new_session=True,
            preexec_fn=partial(limit_process, memory_bytes, seconds, limit_address_space),
        )
        deadline = started + seconds
        timed_out = False
        while True:
            pid, status, rusage = os.wait4(process.pid, os.WNOHANG)
            if pid != 0:
                kill_group(process.pid)
                break
            if time.monotonic() >= deadline:
                timed_out = True
                kill_group(process.pid)
                pid, status, rusage = os.wait4(process.pid, 0)
                break
            time.sleep(0.004)
        if hasattr(os, 'waitstatus_to_exitcode'):
            exit_code = os.waitstatus_to_exitcode(status)
        elif os.WIFSIGNALED(status):
            exit_code = -os.WTERMSIG(status)
        else:
            exit_code = os.WEXITSTATUS(status)
        process.returncode = exit_code
        elapsed = time.monotonic() - started
        report = {
            'timeMs': round(elapsed * 1000),
            'memoryKb': rusage.ru_maxrss,
        }
        oom_after = oom_count()
        stdout.seek(0)
        stderr.seek(0)
        output = stdout.read(OUTPUT_LIMIT)
        error = stderr.read(OUTPUT_LIMIT)
        low_memory = rusage.ru_maxrss * 1024 >= memory_bytes * 0.9
        out_of_memory = (
            (oom_before is not None and oom_after is not None and oom_after > oom_before)
            or (exit_code != 0 and (error.rstrip().endswith(b'MemoryError') or b'OutOfMemoryError' in error))
            or (exit_code != 0 and language in ('c', 'cpp') and low_memory)
        )
        exceeds_rss = language != 'java' and rusage.ru_maxrss * 1024 > memory_bytes
        if timed_out or exit_code == -signal.SIGXCPU:
            report['status'] = 'TLE'
        elif out_of_memory or exceeds_rss:
            report['status'] = 'MLE'
        elif exit_code or max(len(output), len(error)) >= OUTPUT_LIMIT:
            report['status'] = 'RE'
        else:
            report.update(status='OK', output=output.decode('utf-8', errors='replace'))
        return report


def run_command_for(language, memory_bytes, main_class=None):
    if language == 'python':
        return [sys.executable, '-I', '-B', '-u', str(SOURCE_FILES['python'])]
    if language in ('c', 'cpp'):
        return [str(RUN_DIR / 'program')]
    if language == 'java':
        classes_dir = RUN_DIR / 'classes'
        memory_kb = max(16 * 1024, memory_bytes // 1024)
        xms = min(16 * 1024, memory_kb)
        target_class = main_class or java_main_class(classes_dir, 'Main')
        return [
            'java', f'-Xmx{memory_kb}k', f'-Xms{xms}k', '-Xss512k', '-XX:ActiveProcessorCount=1',
            '-XX:+UseSerialGC', '-XX:TieredStopAtLevel=1',
            '-XX:MaxMetaspaceSize=64m', '-XX:MaxDirectMemorySize=16m',
            '-XX:ReservedCodeCacheSize=32m', '-XX:-UsePerfData',
            '-Djava.io.tmpdir=/tmp', '-Dfile.encoding=UTF-8',
            '-cp', str(classes_dir), target_class,
        ]
    raise ValueError('unsupported language: ' + language)


def compile_only(language, seconds, memory_bytes):
    cmd, failure, compile_ms = prepare(language, seconds, memory_bytes)
    if failure is not None:
        failure['compileMs'] = compile_ms
        return failure
    result = {'status': 'OK', 'compileMs': compile_ms}
    if language == 'java':
        result['mainClass'] = cmd[-1]
    return result


def run_only(language, seconds, memory_bytes, main_class=None):
    cmd = run_command_for(language, memory_bytes, main_class)
    report = run_student(cmd, language, seconds, memory_bytes)
    report['compileMs'] = 0.0
    return report


def execute(language, seconds, memory_bytes):
    cmd, failure, compile_ms = prepare(language, seconds, memory_bytes)
    if failure is not None:
        failure['compileMs'] = compile_ms
        return failure
    report = run_student(cmd, language, seconds, memory_bytes)
    report['compileMs'] = compile_ms
    return report


if __name__ == '__main__':
    if len(sys.argv) >= 5 and sys.argv[1] == '--compile':
        print(json.dumps(compile_only(sys.argv[2], float(sys.argv[3]), int(sys.argv[4]))), flush=True)
    elif len(sys.argv) >= 5 and sys.argv[1] == '--run':
        mc = sys.argv[5] if len(sys.argv) >= 6 else None
        print(json.dumps(run_only(sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), mc)), flush=True)
    elif len(sys.argv) == 3:
        print(json.dumps(execute('python', float(sys.argv[1]), int(sys.argv[2]))), flush=True)
    else:
        print(json.dumps(execute(sys.argv[1], float(sys.argv[2]), int(sys.argv[3]))), flush=True)
