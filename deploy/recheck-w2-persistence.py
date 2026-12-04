"""Check durable records through the packaged backend after a Compose restart."""

import json
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def api(path, token=None, body=None, expected=200):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    payload = json.dumps(body).encode() if body is not None else None
    request = Request("http://backend:8080" + path, data=payload, headers=headers)
    try:
        with urlopen(request, timeout=15) as response:
            assert response.status == expected, (path, response.status, expected)
            return json.load(response)["data"]
    except HTTPError as exc:
        if exc.code != expected:
            raise
        return json.load(exc)["data"]


record = json.loads(sys.argv[1])
mode = sys.argv[2]
student = api("/api/auth/login", body={"username": record["student"], "password": "123456"})["token"]
if mode == "redis-down":
    health = api("/api/health/ready", expected=503)
    assert health["database"] == "UP" and health["redis"] == "DOWN", health
    detail = api(f"/api/submissions/{record['AC']}", student)
    assert detail["status"] == "AC", detail
    print(f"PASS packaged readiness HTTP 503 with Redis down; MySQL fallback AC submission={record['AC']}")
    sys.exit(0)

health = api("/api/health/ready")
assert all(health[name] == "UP" for name in ("database", "redis", "mongodb", "rabbitmq")), health
teacher = api("/api/auth/login", body={"username": "teacher1", "password": "123456"})["token"]
for expected in ("WA", "AC"):
    submission_id = record[expected]
    submission = api(f"/api/submissions/{submission_id}", student)
    diagnosis = api(f"/api/submissions/{submission_id}/diagnostics", student)
    assert submission["status"] == diagnosis["judgeResult"] == expected
    assert submission["assignmentId"] == record["assignment"]
    print(f"PASS after backend restart: MySQL submission={submission_id} MongoDB diagnostic={expected}")

stats = api(f"/api/assignments/{record['assignment']}/statistics", teacher)
assert stats["studentCount"] == 1 and stats["acceptedStudents"] == 1 and stats["submissionCount"] == 3, stats
print(f"PASS after backend restart: teacher assignment={record['assignment']} statistics={stats}")
print(f"PASS packaged backend readiness: {health}")

problem = api("/api/problems", teacher, {
    "title": "阶段 6 双 Worker 冒烟", "statement": "输出两个整数的和", "visibility": "public",
    "timeLimitMs": 8000, "samples": [{"input": "1 2", "output": "3"}],
    "hiddenTestCases": [{"input": "2 3", "output": "5"}],
})
code = "import time\ntime.sleep(2.5)\nprint(sum(map(int, input().split())))"
jobs = [api("/api/submissions", student, {"problemId": problem["id"], "code": code})["id"] for _ in range(2)]
deadline = time.monotonic() + 65
overlapped = False
states = {}
while time.monotonic() < deadline:
    states = {job: api(f"/api/submissions/{job}", student)["status"] for job in jobs}
    overlapped = overlapped or all(status == "RUNNING" for status in states.values())
    if all(status == "AC" for status in states.values()):
        break
    time.sleep(0.25)
assert overlapped and all(status == "AC" for status in states.values()), (overlapped, states)
print(f"PASS isolated Docker workers observed two simultaneous RUNNING submissions {jobs}; final {states}")
