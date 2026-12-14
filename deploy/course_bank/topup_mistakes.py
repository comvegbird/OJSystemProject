"""Add wrong submissions so the demo cohort reaches the 600-1000 mistake target."""
import json
import os
import subprocess
import time
from collections import defaultdict

import sys
sys.path.insert(0, '/home/hhl/oj-work/deploy/course_bank')
from demo_scale import Api, login, MARK  # reuse helpers

CONTAINER = 'ojcoursebank-mysql-1'
TARGET = int(os.environ.get('TOPUP_TARGET', '350'))
WA_CODE = 'import sys\nsys.stdin.buffer.read()\nprint(-99999999)\n'


def sql(query):
    result = subprocess.run(
        ['docker', 'exec', CONTAINER, 'mysql', '-uroot', '-prootpass', '-N', '-B', '-e', query],
        capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr[-300:])
    return [line.split('\t') for line in result.stdout.splitlines() if line]


def main():
    base = 'http://127.0.0.1:28188'
    rows = sql(
        "SELECT s.user_id, s.problem_id, s.assignment_id, u.username, s.created_at "
        "FROM oj.submission s JOIN oj.app_user u ON u.id=s.user_id "
        "WHERE s.code LIKE '# OJ_COURSE_DEMO_V1:p1-%' ORDER BY s.created_at, s.id")
    latest = {}
    for user, problem, assignment, username, created in rows:
        latest[(user, problem)] = (assignment, username)
    ac_pairs = []
    for (user, problem), (assignment, username) in latest.items():
        state = sql(f"SELECT status FROM oj.submission WHERE user_id={user} AND problem_id={problem} "
                    "AND code LIKE '# OJ_COURSE_DEMO_V1:p1-%' ORDER BY created_at DESC, id DESC LIMIT 1")
        if state and state[0][0] == 'AC':
            ac_pairs.append((user, problem, assignment, username))
    print(f'ac pairs {len(ac_pairs)}', flush=True)

    students = {}
    created_count = 0
    for user, problem, assignment, username in ac_pairs[:TARGET]:
        if username not in students:
            students[username], _ = login(base, username, os.environ['OJ_DEMO_PASSWORD'])
        api = students[username]
        while True:
            try:
                api.call('/submissions', 'POST', {
                    'problemId': int(problem), 'assignmentId': int(assignment),
                    'language': 'python', 'code': f'# {MARK}:topup-{created_count:04}\n' + WA_CODE})
                break
            except RuntimeError as exc:
                if 'HTTP 429' not in str(exc):
                    raise
                time.sleep(3)
        created_count += 1
    print(f'queued {created_count}', flush=True)

    deadline = time.monotonic() + 3600
    while True:
        pending = int(sql("SELECT COUNT(*) FROM oj.submission WHERE code LIKE '# OJ_COURSE_DEMO_V1:topup-%' "
                          "AND status IN ('PENDING','RUNNING')")[0][0])
        print(f'topup pending {pending}', flush=True)
        if pending == 0:
            break
        if time.monotonic() > deadline:
            raise RuntimeError('topup timed out')
        time.sleep(30)


if __name__ == '__main__':
    main()

