"""第 1 周演示脚本：录题 → 学生 WA → 学生 AC → 查询与权限。

注意：本脚本用 X-Judge-Token 直接调用回报接口，扮演 E 的判题服务，
结果是**模拟**的，不代表真实执行了学生代码。README 与周报需明确标注。

用法：
    1. 另开终端启动 API：python -m uvicorn app.main:app --port 8000
    2. python scripts/demo_week1.py
可选环境变量：BASE_URL、JUDGE_TOKEN
"""

from __future__ import annotations

import os
import sys
from datetime import datetime

import httpx

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
JUDGE_TOKEN = os.getenv("JUDGE_TOKEN", "oj-dev-judge-token")
JUDGE_HEADERS = {"X-Judge-Token": JUDGE_TOKEN}
# 本机演示不走系统代理，避免代理未启动时请求偶发卡住。
CLIENT = httpx.Client(base_url=BASE_URL, timeout=20.0, trust_env=False)


def request(method: str, path: str, token: str | None = None, **kwargs) -> httpx.Response:
    headers = kwargs.pop("headers", {})
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return CLIENT.request(method, path, headers=headers, **kwargs)


def expect(response: httpx.Response, status_code: int, action: str) -> dict:
    if response.status_code != status_code:
        print(f"[失败] {action}: HTTP {response.status_code} {response.text}")
        raise SystemExit(1)
    return response.json()


def login(username: str) -> dict:
    payload = expect(
        request("POST", "/auth/login", json={"username": username, "password": "123456"}),
        200,
        f"登录 {username}",
    )
    return payload["data"]["user"], payload["data"]["token"]


def main() -> None:
    print(f"API: {BASE_URL}")
    print("提示：本脚本的判题结果为模拟回报，用于在 E 未接通时跑通全链路。\n")

    teacher, teacher_token = login("teacher1")
    student, student_token = login("student1")
    other, other_token = login("student2")
    admin, admin_token = login("admin")

    title = f"第 1 周演示题 A+B {datetime.now():%H%M%S}"
    problem_payload = expect(
        request(
            "POST",
            "/problems",
            teacher_token,
            json={
                "title": title,
                "statement": "输入两个整数 a 和 b，输出 a + b。",
                "difficulty": 1,
                "tags": ["入门", "数学"],
                "samples": [
                    {"input": "1 2\n", "output": "3\n", "explanation": "1 + 2 = 3"},
                    {"input": "10 20\n", "output": "30\n"},
                ],
                "hiddenTestCases": [
                    {"input": "0 0\n", "output": "0\n"},
                    {"input": "-5 5\n", "output": "0\n"},
                    {"input": "1000000000 1000000000\n", "output": "2000000000\n"},
                ],
                "visibility": "public",
            },
        ),
        201,
        "教师录题",
    )["data"]
    problem_id = problem_payload["id"]
    print(f"1. 教师录题成功：problemId={problem_id}，隐藏点 {problem_payload['hiddenTestCaseCount']} 个")

    student_view = expect(
        request("GET", f"/problems/{problem_id}", student_token), 200, "学生查看题目"
    )["data"]
    assert student_view["hiddenTestCaseCount"] is None
    assert "1000000000" not in str(student_view), "学生响应泄露了隐藏测试"
    print(f"   学生视角：{len(student_view['samples'])} 个样例，隐藏点不可见")

    def submit(code: str) -> int:
        payload = expect(
            request(
                "POST",
                "/submissions",
                student_token,
                json={"problemId": problem_id, "code": code, "language": "python"},
            ),
            201,
            "学生提交",
        )["data"]
        return payload["id"]

    wrong_id = submit("a, b = map(int, input().split())\nprint(0)\n")
    claimed = expect(
        request("POST", "/internal/judge/tasks/claim", headers=JUDGE_HEADERS, json={"limit": 10}),
        200,
        "模拟 E 领题",
    )["data"]["tasks"]
    assert any(task["submissionId"] == wrong_id for task in claimed), "领题结果没有包含本次提交"
    print(f"2. 学生提交错误代码：submissionId={wrong_id}，状态 QUEUED → RUNNING（E 已领题）")

    wa = expect(
        request(
            "POST",
            "/internal/judge/callback",
            headers=JUDGE_HEADERS,
            json={
                "submissionId": wrong_id,
                "status": "WA",
                "timeUsedMs": 18,
                "memoryKb": 4096,
                "sampleResults": [
                    {"caseNo": 1, "passed": True, "timeUsedMs": 5},
                    {"caseNo": 2, "passed": False, "timeUsedMs": 6},
                ],
                "errorMessage": "模拟：第 2 个样例输出不一致",
            },
        ),
        200,
        "模拟 E 回报 WA",
    )["data"]
    assert wa["accepted"] is True
    wa_detail = expect(
        request("GET", f"/submissions/{wrong_id}", student_token), 200, "查询 WA 结果"
    )["data"]
    assert wa_detail["status"] == "WA"
    print(
        f"3. 回报 WA：status={wa_detail['status']}，样例通过 "
        f"{wa_detail['samplePassed']}/{wa_detail['sampleTotal']}，耗时 {wa_detail['timeUsedMs']}ms"
    )

    duplicate = expect(
        request(
            "POST",
            "/internal/judge/callback",
            headers=JUDGE_HEADERS,
            json={"submissionId": wrong_id, "status": "WA"},
        ),
        200,
        "重复回报",
    )["data"]
    assert duplicate["duplicate"] is True
    print(f"4. 重复回报 WA：duplicate={duplicate['duplicate']}，未重复写入")

    ac_id = submit("a, b = map(int, input().split())\nprint(a + b)\n")
    expect(
        request("POST", "/internal/judge/tasks/claim", headers=JUDGE_HEADERS, json={"limit": 10}),
        200,
        "模拟 E 领题",
    )
    ac = expect(
        request(
            "POST",
            "/internal/judge/callback",
            headers=JUDGE_HEADERS,
            json={
                "submissionId": ac_id,
                "status": "AC",
                "timeUsedMs": 11,
                "memoryKb": 4096,
                "sampleResults": [
                    {"caseNo": 1, "passed": True},
                    {"caseNo": 2, "passed": True},
                ],
            },
        ),
        200,
        "模拟 E 回报 AC",
    )["data"]
    assert ac["accepted"] is True
    ac_detail = expect(
        request("GET", f"/submissions/{ac_id}", student_token), 200, "查询 AC 结果"
    )["data"]
    assert ac_detail["status"] == "AC"
    print(f"5. 学生提交正确代码：submissionId={ac_id}，status={ac_detail['status']}，样例全部通过")
    print("   刷新/重新请求后结果仍在（数据已落库），可由 GET /submissions/{id} 复核")

    stale = expect(
        request(
            "POST",
            "/internal/judge/callback",
            headers=JUDGE_HEADERS,
            json={"submissionId": ac_id, "status": "WA"},
        ),
        200,
        "乱序回报",
    )["data"]
    assert stale["accepted"] is False and stale["currentStatus"] == "AC"
    print(f"6. 乱序晚到 WA：accepted=False，终态保持 {stale['currentStatus']}")

    denied = request("GET", f"/submissions/{wrong_id}", other_token)
    assert denied.status_code == 403, denied.text
    print(f"7. 另一名学生直接猜 ID 访问：HTTP 403，code={denied.json()['code']}")

    history = expect(
        request("GET", "/me/submissions", student_token), 200, "本人历史提交"
    )["data"]
    print(f"8. 学生本人历史提交共 {history['total']} 条（含 WA 与 AC）")

    admin_detail = expect(
        request("GET", f"/submissions/{wrong_id}", admin_token), 200, "管理员查看提交"
    )["data"]
    print(f"9. 管理员可查原始错误信息：{admin_detail['errorMessage']!r}")

    print("\n第 1 周演示链路通过：两次提交各有编号，可查 WA/AC，刷新后结果仍在。")
    print(f"学生账号：{student['displayName']}；教师：{teacher['displayName']}；管理员：{admin['displayName']}")
    print(f"其他学生：{other['displayName']}（用于验证无权访问）")
    CLIENT.close()
    sys.exit(0)


if __name__ == "__main__":
    main()
