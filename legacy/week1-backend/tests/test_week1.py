"""第 1 周验收测试：登录、录题、提交、结果查询、E 回报幂等与权限。

运行：python -m pytest -q（19 项，约 8 秒）

测试策略——分三组，按“谁能做什么”和“状态怎么流转”组织：

  1. 登录与鉴权：成功/失败登录、未登录、账号停用后旧令牌是否立即失效；
  2. 录题与隐藏测试：角色越权、隐藏测试点绝不下发、class 题目不可见、列表筛选与分页；
  3. 提交与结果：可见性、判题状态机与幂等、乱序与并发回报、请求参数校验。

约定：
  · 每个用例自带数据，不依赖执行顺序（pytest 默认按文件内顺序跑，但单独跑也必须过）；
  · 断言既看 HTTP 状态码，也看业务错误码（code）和响应包封，防止“状态对了但格式变了”；
  · 涉及并发的两个用例用 ThreadPoolExecutor 真并发，不是伪造的顺序调用。
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import select

from app.constants import MAX_DB_ID, MAX_PAGE, UserStatus
from app.database import SessionLocal
from app.deps import verify_judge_token
from app.errors import BizError
from app.models import User
from app.security import create_access_token

JUDGE_HEADERS = {"X-Judge-Token": "test-judge-token"}


def _create_problem(client, teacher_headers, **overrides) -> dict:
    payload = {
        "title": "第 1 周演示题",
        "statement": "输入两个整数，输出它们的和。",
        "difficulty": 1,
        "tags": ["入门", "数学"],
        "samples": [
            {"input": "1 2\n", "output": "3\n", "explanation": "1 + 2 = 3"},
            {"input": "10 20\n", "output": "30\n"},
        ],
        "hiddenTestCases": [
            {"input": "0 0\n", "output": "0\n"},
            {"input": "-5 5\n", "output": "0\n"},
        ],
        "visibility": "public",
    }
    payload.update(overrides)
    response = client.post("/problems", headers=teacher_headers, json=payload)
    assert response.status_code == 201, response.text
    return response.json()["data"]


def _submit(client, student_headers, problem_id: int, code: str = "print(1)\n") -> dict:
    response = client.post(
        "/submissions",
        headers=student_headers,
        json={"problemId": problem_id, "code": code, "language": "python"},
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def _callback(client, submission_id: int, status: str, **extra):
    payload = {"submissionId": submission_id, "status": status, **extra}
    return client.post("/internal/judge/callback", headers=JUDGE_HEADERS, json=payload)


# ---------- 登录与鉴权 ----------

# 覆盖：成功登录、凭证错误、未登录、账号停用后旧令牌立即失效。


def test_login_and_me(client, auth_headers):
    """登录后取 /me，确认用户名、角色、显示名都正确下发。

    这是后续所有用例拿 token 的基础，顺便验证响应字段用的是 camelCase。
    """
    headers = auth_headers("student1")
    me = client.get("/me", headers=headers)
    assert me.status_code == 200
    data = me.json()["data"]
    assert data["username"] == "student1"
    assert data["role"] == "student"
    assert data["displayName"] == "小林"


def test_login_failure_and_missing_token(client):
    """三种失败方式都要区分清楚：密码错 → 40102，用户不存在 → 40102（不暴露用户是否存在），未带令牌 → 40101。

    合并成一条用例，是因为它们都属于“认证失败”，错误码不能混。
    """
    wrong = client.post("/auth/login", json={"username": "student1", "password": "bad"})
    assert wrong.status_code == 401
    assert wrong.json()["code"] == 40102
    assert wrong.json()["data"] is None

    unknown = client.post("/auth/login", json={"username": "nobody", "password": "123456"})
    assert unknown.status_code == 401
    assert unknown.json()["code"] == 40102

    missing = client.get("/me")
    assert missing.status_code == 401
    assert missing.json()["code"] == 40101


def test_disabled_account_token_rejected_immediately(client, auth_headers):
    """账号停用后，**已签发但未过期的旧令牌**必须立刻失效。

    如果只在登录时校验状态，管理员停用一个人要等他令牌过期才生效，这在课堂场景里是不能接受的，所以每次请求都查一次 status。
    """
    headers = auth_headers("student2")
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.username == "student2"))
        user.status = UserStatus.DISABLED
        db.commit()

    blocked = client.get("/me", headers=headers)
    assert blocked.status_code == 403
    assert blocked.json()["code"] == 40302

    login = client.post("/auth/login", json={"username": "student2", "password": "123456"})
    assert login.status_code == 403
    assert login.json()["code"] == 40302


# ---------- 录题与隐藏测试 ----------

# 覆盖：角色越权、隐藏测试不下发、class 题目不可见、列表筛选与分页。


def test_student_cannot_create_problem(client, auth_headers):
    """学生调录题接口必须 403。

    注意是 403 而不是 400：请求本身合法，是身份不允许。
    """
    response = client.post(
        "/problems",
        headers=auth_headers("student1"),
        json={
            "title": "x",
            "statement": "y",
            "samples": [{"input": "1", "output": "1"}],
        },
    )
    assert response.status_code == 403
    assert response.json()["code"] == 40301


def test_problem_create_and_hidden_tests_never_sent_to_student(client, auth_headers):
    """第一周最核心的一条：**隐藏测试点永远不能出现在学生响应里**。

    三层验证：
      1. 响应结构里没有 hiddenTestCases 字段；
      2. hiddenTestCaseCount 对学生是 null，对出题人和管理员是数字；
      3. 直接搜原始响应文本，确保没有残留的隐藏点输入。
    """
    teacher = auth_headers("teacher1")
    student = auth_headers("student1")
    admin = auth_headers("admin")

    created = _create_problem(client, teacher)
    assert created["samples"] == [
        {"caseNo": 1, "input": "1 2\n", "output": "3\n", "explanation": "1 + 2 = 3"},
        {"caseNo": 2, "input": "10 20\n", "output": "30\n", "explanation": None},
    ]
    assert created["hiddenTestCaseCount"] == 2
    assert "hiddenTestCases" not in created

    as_student = client.get(f"/problems/{created['id']}", headers=student)
    assert as_student.status_code == 200
    detail = as_student.json()["data"]
    assert len(detail["samples"]) == 2
    assert detail["hiddenTestCaseCount"] is None
    assert "hiddenTestCases" not in detail
    # 连原始响应文本都搜一遍：防止“字段删了但内容还留在别处”
    assert "0 0" not in as_student.text

    assert client.get(f"/problems/{created['id']}", headers=teacher).json()["data"][
        "hiddenTestCaseCount"
    ] == 2
    assert client.get(f"/problems/{created['id']}", headers=admin).json()["data"][
        "hiddenTestCaseCount"
    ] == 2


def test_class_problem_invisible_to_student(client, auth_headers):
    """class（班级题）第 1 周还没接班级体系，学生按 404 处理。

    详情、列表、提交三个入口都要拦住；出题人与管理员仍能打开。
    """
    teacher = auth_headers("teacher1")
    student = auth_headers("student1")
    created = _create_problem(
        client, teacher, title="作业专用题", visibility="class"
    )

    assert client.get(f"/problems/{created['id']}", headers=student).status_code == 404
    listed = client.get("/problems", headers=student).json()["data"]
    assert created["id"] not in [item["id"] for item in listed["items"]]

    submitted = client.post(
        "/submissions",
        headers=student,
        json={"problemId": created["id"], "code": "print(1)", "language": "python"},
    )
    assert submitted.status_code == 404
    assert submitted.json()["code"] == 40401

    assert client.get(f"/problems/{created['id']}", headers=teacher).status_code == 200
    assert client.get(f"/problems/{created['id']}", headers=auth_headers("admin")).status_code == 200


def test_problem_list_filters(client, auth_headers):
    """列表的四类参数：标签、关键字、分页大小、空结果。

    标签存在 JSON 列里，是在应用层过滤的，所以单独验证一次组合条件。
    """
    teacher = auth_headers("teacher1")
    student = auth_headers("student1")
    _create_problem(client, teacher, title="双指针入门", tags=["双指针"])

    found = client.get("/problems?tag=双指针&keyword=双指针", headers=student).json()["data"]
    assert found["total"] == 1
    assert found["items"][0]["title"] == "双指针入门"

    missing = client.get("/problems?tag=图论", headers=student).json()["data"]
    assert missing["total"] == 0

    page = client.get("/problems?page=1&pageSize=1", headers=student).json()["data"]
    assert page["pageSize"] == 1
    assert len(page["items"]) == 1
    assert page["total"] >= 1


# ---------- 提交与结果 ----------

# 覆盖：提交可见性、状态机与幂等、乱序与并发回报、参数校验。


def test_submission_visibility(client, auth_headers):
    """提交记录只有**本人**和**管理员**能读。

    另一个学生、任课教师一律 403——教师看学生提交要走 /admin/submissions，而不是直接猜编号读别人的提交。
    """
    student = auth_headers("student1")
    other_student = auth_headers("student2")
    teacher = auth_headers("teacher1")
    admin = auth_headers("admin")

    submission = _submit(client, student, 1)
    assert submission["status"] == "QUEUED"

    owned = client.get(f"/submissions/{submission['id']}", headers=student)
    assert owned.status_code == 200
    assert owned.json()["data"]["sampleTotal"] == 2

    assert client.get(f"/submissions/{submission['id']}", headers=other_student).status_code == 403
    assert client.get(f"/submissions/{submission['id']}", headers=teacher).status_code == 403
    assert client.get(f"/submissions/{submission['id']}", headers=admin).status_code == 200

    history = client.get("/me/submissions", headers=student).json()["data"]
    assert history["total"] == 1
    assert history["items"][0]["id"] == submission["id"]


def test_judge_callback_state_machine_and_idempotency(client, auth_headers):
    """判题状态机与幂等：RUNNING → WA 终态；重复回报返回 duplicate；**终态后晚到的 AC 必须被忽略**，连耗时都不能被改写。

    同时验证 errorMessage 只给管理员，学生拿到 null（里面可能有隐藏点信息）。
    """
    student = auth_headers("student1")
    submission = _submit(client, student, 1)

    running = _callback(client, submission["id"], "RUNNING")
    assert running.status_code == 200
    assert running.json()["data"]["accepted"] is True
    assert running.json()["data"]["currentStatus"] == "RUNNING"

    first = _callback(
        client,
        submission["id"],
        "WA",
        timeUsedMs=12,
        memoryKb=2048,
        sampleResults=[
            {"caseNo": 1, "passed": True},
            {"caseNo": 2, "passed": False},
        ],
        errorMessage="样例 2 未通过",
    )
    assert first.status_code == 200
    assert first.json()["data"]["duplicate"] is False
    assert first.json()["data"]["currentStatus"] == "WA"

    detail = client.get(f"/submissions/{submission['id']}", headers=student).json()["data"]
    assert detail["status"] == "WA"
    assert detail["samplePassed"] == 1
    assert detail["sampleTotal"] == 2
    assert detail["timeUsedMs"] == 12
    assert detail["finishedAt"] is not None
    # 学生响应不返回 E 的原始错误信息，避免隐藏点信息外泄。
    assert detail["errorMessage"] is None

    # 同一终态再报一次：不重复写库，但要让调用方知道“已经记过了”
    duplicate = _callback(client, submission["id"], "WA")
    assert duplicate.status_code == 200
    assert duplicate.json()["data"]["duplicate"] is True
    assert duplicate.json()["data"]["currentStatus"] == "WA"

    late_ac = _callback(
        client, submission["id"], "AC", timeUsedMs=999, sampleResults=[]
    )
    assert late_ac.status_code == 200
    assert late_ac.json()["data"]["accepted"] is False
    assert late_ac.json()["data"]["ignoredReason"] == "already_finished"

    still_wa = client.get(f"/submissions/{submission['id']}", headers=student).json()["data"]
    assert still_wa["status"] == "WA"
    assert still_wa["timeUsedMs"] == 12

    admin_detail = client.get(
        f"/submissions/{submission['id']}", headers=auth_headers("admin")
    ).json()["data"]
    assert admin_detail["errorMessage"] == "样例 2 未通过"


def test_claim_then_ac_and_persistence(client, auth_headers):
    """领题 → 判定 → 持久化 的完整链路。

    三个关键点：
      1. 领走后状态立刻变 RUNNING，任务里带全部测试点且隐藏标记正确；
      2. 再领一次拿到空列表（不会重复发放）；
      3. 换一个全新的 TestClient（等价于重启进程）还能查回结果——证明是落库不是内存。
    """
    teacher = auth_headers("teacher1")
    student = auth_headers("student1")
    created = _create_problem(
        client,
        teacher,
        title="领题测试",
        samples=[{"input": "1 2", "output": "3"}],
        hiddenTestCases=[
            {"input": "3 4", "output": "7"},
            {"input": "5 6", "output": "11"},
        ],
    )
    submission = _submit(client, student, created["id"])

    claimed = client.post(
        "/internal/judge/tasks/claim", headers=JUDGE_HEADERS, json={"limit": 5}
    )
    assert claimed.status_code == 200
    tasks = claimed.json()["data"]["tasks"]
    assert len(tasks) == 1
    task = tasks[0]
    assert task["submissionId"] == submission["id"]
    assert len(task["testCases"]) == 3
    # 样例排在前、隐藏点排在后，case_no 连续；判题服务据此区分能否回报
    assert [case["isHidden"] for case in task["testCases"]] == [False, True, True]

    assert client.get(
        f"/submissions/{submission['id']}", headers=student
    ).json()["data"]["status"] == "RUNNING"

    empty = client.post(
        "/internal/judge/tasks/claim", headers=JUDGE_HEADERS, json={"limit": 5}
    ).json()["data"]["tasks"]
    assert empty == []

    accepted = _callback(
        client,
        submission["id"],
        "AC",
        timeUsedMs=8,
        memoryKb=1024,
        sampleResults=[{"caseNo": 1, "passed": True}],
    )
    assert accepted.json()["data"]["accepted"] is True

    # 重新建一个客户端（模拟刷新/重启进程）结果仍然可查。
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as fresh_client:
        refreshed = fresh_client.get(
            f"/submissions/{submission['id']}", headers=student
        )
        assert refreshed.status_code == 200
        assert refreshed.json()["data"]["status"] == "AC"
        assert refreshed.json()["data"]["samplePassed"] == 1


def test_out_of_order_terminal_reports_converge_to_first(client, auth_headers):
    """乱序回报：先 AC 后 WA，终态保持 AC。

    顺带验证没有回报过逐点结果时 samplePassed 是 null，而不是被伪造成 0。
    """
    student = auth_headers("student1")
    submission = _submit(client, student, 1)

    _callback(client, submission["id"], "AC")
    ignored = _callback(client, submission["id"], "WA")
    assert ignored.status_code == 200
    assert ignored.json()["data"]["accepted"] is False

    detail = client.get(f"/submissions/{submission['id']}", headers=student).json()["data"]
    assert detail["status"] == "AC"
    assert detail["samplePassed"] is None


def test_judge_token_non_ascii_is_401_not_500(client):
    """HTTP 头可能被解码出非 ASCII 字符；compare_digest 不能因此抛 TypeError。"""
    verify_judge_token("test-judge-token")
    for value in ("令牌", "é", "", None):
        with pytest.raises(BizError) as exc_info:
            verify_judge_token(value)
        assert exc_info.value.status_code == 401
        assert exc_info.value.code == 40103


def test_callback_token_and_payload_validation(client, auth_headers):
    """回报接口的四种非法输入：没令牌、令牌错、提交不存在、样例结果里混入隐藏点编号、样例编号重复。

    最后一条断言很重要：被拒绝的回报**不能**把提交推进到终态，否则非法数据会污染状态机。
    """
    student = auth_headers("student1")
    submission = _submit(client, student, 1)

    no_token = client.post(
        "/internal/judge/callback",
        json={"submissionId": submission["id"], "status": "AC"},
    )
    assert no_token.status_code == 401
    assert no_token.json()["code"] == 40103

    wrong_token = client.post(
        "/internal/judge/callback",
        headers={"X-Judge-Token": "wrong"},
        json={"submissionId": submission["id"], "status": "AC"},
    )
    assert wrong_token.status_code == 401

    unknown_submission = _callback(client, 999999, "AC")
    assert unknown_submission.status_code == 404
    assert unknown_submission.json()["code"] == 40401

    hidden_case = _callback(
        client,
        submission["id"],
        "WA",
        sampleResults=[{"caseNo": 3, "passed": False}],
    )
    assert hidden_case.status_code == 400
    assert hidden_case.json()["code"] == 40001

    duplicate_case = _callback(
        client,
        submission["id"],
        "WA",
        sampleResults=[
            {"caseNo": 1, "passed": True},
            {"caseNo": 1, "passed": False},
        ],
    )
    assert duplicate_case.status_code == 400

    # 被拒绝的回报不能把提交推进到终态。
    detail = client.get(f"/submissions/{submission['id']}", headers=student).json()["data"]
    assert detail["status"] == "QUEUED"


def test_me_submission_filters_and_pagination(client, auth_headers):
    """我的提交：分页、按状态过滤、按题目过滤，以及非法状态值要 400。

    非法值不能被当成“全部”静默放过，否则前端传错参数会看到假数据。
    """
    student = auth_headers("student1")
    first = _submit(client, student, 1)
    _submit(client, student, 2)
    third = _submit(client, student, 1)
    _callback(client, third["id"], "AC")

    page = client.get("/me/submissions?page=1&pageSize=2", headers=student).json()["data"]
    assert page["total"] == 3
    assert len(page["items"]) == 2

    ac_only = client.get("/me/submissions?status=AC", headers=student).json()["data"]
    assert ac_only["total"] == 1
    assert ac_only["items"][0]["id"] == third["id"]

    by_problem = client.get("/me/submissions?problemId=1", headers=student).json()["data"]
    assert by_problem["total"] == 2
    assert first["id"] in [item["id"] for item in by_problem["items"]]

    # 非法状态值必须 400，不能降级成“不过滤”
    invalid = client.get("/me/submissions?status=BAD", headers=student)
    assert invalid.status_code == 400
    assert invalid.json()["code"] == 40001


def test_concurrent_callbacks_only_one_terminal_write(client, auth_headers):
    """并发重复/冲突回报只能有一个事务写入终态，其余必须读到 duplicate/ignored。"""
    student = auth_headers("student1")

    for _ in range(3):
        submission = _submit(client, student, 1)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(
                pool.map(
                    lambda _status: _callback(client, submission["id"], _status),
                    ["WA", "WA"],
                )
            )
        payloads = [item.json()["data"] for item in results]
        fresh = [item for item in payloads if item["accepted"] and not item["duplicate"]]
        assert len(fresh) == 1, payloads
        assert all(item["currentStatus"] == "WA" for item in payloads)
        assert client.get(
            f"/submissions/{submission['id']}", headers=student
        ).json()["data"]["status"] == "WA"

    # 上一段是同态并发（都 WA）；这一段是异态并发（WA 与 AC 抢），断言更严格。
    # 不同终态并发：先提交者生效，另一个被忽略，不会出现两个 accepted 写入。
    submission = _submit(client, student, 1)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(
                lambda _status: _callback(client, submission["id"], _status),
                ["WA", "AC"],
            )
        )
    fresh = [
        item.json()["data"]
        for item in results
        if item.json()["data"]["accepted"] and not item.json()["data"]["duplicate"]
    ]
    assert len(fresh) == 1, [item.json()["data"] for item in results]
    final = client.get(f"/submissions/{submission['id']}", headers=student).json()["data"][
        "status"
    ]
    assert final == fresh[0]["currentStatus"]


def test_concurrent_claim_never_returns_same_submission(client, auth_headers):
    """两个判题进程同时领题，不能拿到同一条提交。

    依赖的是 `WHERE status='QUEUED'` 的条件更新；没被领走的仍保持 QUEUED，下一轮还要能领到——否则漏判。
    """
    student = auth_headers("student1")
    first = _submit(client, student, 1)
    second = _submit(client, student, 2)

    def claim(_):
        return client.post(
            "/internal/judge/tasks/claim", headers=JUDGE_HEADERS, json={"limit": 1}
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(claim, range(2)))
    tasks = [
        task for response in responses for task in response.json()["data"]["tasks"]
    ]
    ids = [task["submissionId"] for task in tasks]
    assert len(ids) == len(set(ids))
    assert set(ids).issubset({first["id"], second["id"]})

    # 未被领走的提交保持 QUEUED，下一次轮询仍能领到。
    remaining = [
        submission_id
        for submission_id in (first["id"], second["id"])
        if submission_id not in ids
    ]
    if remaining:
        again = client.post(
            "/internal/judge/tasks/claim", headers=JUDGE_HEADERS, json={"limit": 5}
        ).json()["data"]["tasks"]
        assert remaining[0] in [task["submissionId"] for task in again]


def test_http_error_responses_use_envelope(client, auth_headers):
    """框架级错误也要走统一响应信封。

    404 路由不存在、405 方法不对、请求体不是合法 JSON，都不能返回 FastAPI 默认的 detail 结构，否则前端要写两套解析。
    """
    unknown = client.get("/not-a-route")
    assert unknown.status_code == 404
    assert unknown.json()["code"] == 40401

    method_not_allowed = client.get("/auth/login")
    assert method_not_allowed.status_code == 405
    assert method_not_allowed.json()["code"] == 40001

    malformed = client.post(
        "/submissions",
        headers={**auth_headers("student1"), "Content-Type": "application/json"},
        content="{",
    )
    assert malformed.status_code == 400
    assert malformed.json()["code"] == 40001


def test_huge_numeric_inputs_return_400_or_401_not_500(client, auth_headers):
    """超过 64 位的主键/分页值必须在参数层拒绝，不能落到 SQLite 绑定层。"""
    headers = auth_headers("student1")
    huge = "9" * 40
    huge_int = int(huge)

    assert client.get(f"/problems/{huge}", headers=headers).status_code == 400
    assert client.get(f"/submissions/{huge}", headers=headers).status_code == 400
    assert (
        client.post(
            "/submissions",
            headers=headers,
            json={"problemId": huge_int, "code": "print(1)", "language": "python"},
        ).status_code
        == 400
    )
    assert client.get(f"/me/submissions?page={huge}", headers=headers).status_code == 400
    assert client.get(f"/problems?page={huge}", headers=headers).status_code == 400
    assert (
        client.get(f"/problems?page={MAX_PAGE + 1}", headers=headers).status_code == 400
    )
    assert (
        client.post(
            "/internal/judge/callback",
            headers=JUDGE_HEADERS,
            json={"submissionId": huge_int, "status": "AC"},
        ).status_code
        == 400
    )

    # 合法签名但 sub 超出数据库范围的 token 按未登录处理。
    token, _ = create_access_token(MAX_DB_ID + 1, "student")
    out_of_range = client.get(
        "/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert out_of_range.status_code == 401
    assert out_of_range.json()["code"] == 40101


def test_request_validation_uses_envelope(client, auth_headers):
    """请求体校验：缺字段、多余字段、assignmentId、不支持的语言。

    assignmentId 是第 2 周才启用的字段，本周显式传入要给 400 并在提示里说明，不能静默忽略——否则前端以为作业提交生效了。
    """
    student = auth_headers("student1")

    missing_code = client.post(
        "/submissions", headers=student, json={"problemId": 1, "language": "python"}
    )
    assert missing_code.status_code == 400
    assert missing_code.json()["code"] == 40001
    assert missing_code.json()["message"].startswith("参数错误")

    unknown_field = client.post(
        "/submissions",
        headers=student,
        json={"problemId": 1, "code": "print(1)", "foo": "bar"},
    )
    assert unknown_field.status_code == 400
    assert unknown_field.json()["code"] == 40001

    assignment = client.post(
        "/submissions",
        headers=student,
        json={
            "problemId": 1,
            "code": "print(1)",
            "language": "python",
            "assignmentId": 1,
        },
    )
    assert assignment.status_code == 400
    assert "第 2 周" in assignment.json()["message"]

    unsupported_language = client.post(
        "/submissions",
        headers=student,
        json={"problemId": 1, "code": "print(1)", "language": "java"},
    )
    assert unsupported_language.status_code == 400
    assert unsupported_language.json()["code"] == 40001
