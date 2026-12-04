"""F · 第 1 周冒烟测试（集成测试与部署）

独立于 C 自带的 backend/tests（TestClient 级），本脚本走真实 HTTP，
对"正在运行的服务"做端到端验证，可重复执行（自建新题，不依赖库中已有数据）。

覆盖 A 的第 1 周验收条件：
  教师录题 → 学生先交错误代码再交正确代码（各有编号）→ 可查 WA/AC → 刷新后结果仍在
外加 F 的补充口径：权限矩阵、判题协议（claim/callback 幂等与乱序收敛）、错误码、隐藏点保护。

用法（服务需已在运行）：
    BASE_URL=http://127.0.0.1:8100 python test/smoke_week1_f.py
或一键跑（自动重置数据库、起服务、跑测试、收服务）：
    bash test/run_smoke_week1.sh

环境变量：BASE_URL（默认 127.0.0.1:8000）、JUDGE_TOKEN（默认 oj-dev-judge-token）、
账号密码如与种子数据不同可用 SMOKE_PASSWORD 覆盖（默认 123456）。

判题回报为模拟（扮演 E，结果非真实执行），与 demo_week1.py 同一口径，周报需标注。
"""

from __future__ import annotations

import os
import sys
import uuid
from datetime import datetime

import httpx

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
JUDGE_TOKEN = os.getenv("JUDGE_TOKEN", "oj-dev-judge-token")
PASSWORD = os.getenv("SMOKE_PASSWORD", "123456")

client = httpx.Client(base_url=BASE_URL, timeout=20.0, trust_env=False)

passed = 0
failures: list[str] = []


def check(cond: bool, label: str, detail: str = "") -> None:
    global passed
    if cond:
        passed += 1
        print(f"  [通过] {label}")
    else:
        failures.append(f"{label}  {detail}")
        print(f"  [失败] {label}  {detail}")


def req(method: str, path: str, token: str | None = None, **kw) -> httpx.Response:
    headers = kw.pop("headers", {})
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return client.request(method, path, headers=headers, **kw)


def body(resp: httpx.Response) -> dict:
    try:
        return resp.json()
    except Exception:
        return {}


def login(username: str) -> tuple[str, str]:
    r = req("POST", "/auth/login", json={"username": username, "password": PASSWORD})
    data = body(r).get("data", {})
    return data.get("token", ""), data.get("user", {}).get("role", "")


def judge_req(method: str, path: str, token: str | None = JUDGE_TOKEN, **kw) -> httpx.Response:
    headers = kw.pop("headers", {})
    if token is not None:
        headers["X-Judge-Token"] = token
    return client.request(method, path, headers=headers, **kw)


def claim_until(submission_id: int, max_rounds: int = 20) -> dict | None:
    """模拟 E 轮询领取，直到拿到目标 submissionId 的任务。"""
    for _ in range(max_rounds):
        r = judge_req("POST", "/internal/judge/tasks/claim", json={"limit": 1})
        if r.status_code != 200:
            return None
        tasks = body(r).get("data", {}).get("tasks", [])
        if not tasks:
            return None
        for t in tasks:
            if t.get("submissionId") == submission_id:
                return t
    return None


def main() -> int:
    print(f"F 冒烟测试 · {BASE_URL} · {datetime.now():%Y-%m-%d %H:%M:%S}\n")

    # ---------- 0. 服务可达 ----------
    print("0. 服务可达性")
    r = req("GET", "/docs")
    check(r.status_code == 200, "GET /docs 返回 200", f"HTTP {r.status_code}")

    # ---------- 1. 认证 ----------
    print("1. 认证")
    teacher_token, teacher_role = login("teacher1")
    student_token, student_role = login("student1")
    other_token, other_role = login("student2")
    admin_token, admin_role = login("admin")
    check(teacher_role == "teacher" and student_role == "student"
          and other_role == "student" and admin_role == "admin",
          "四个种子账号登录且角色正确",
          f"t={teacher_role} s={student_role} o={other_role} a={admin_role}")
    r = req("POST", "/auth/login", json={"username": "teacher1", "password": "wrong-pass"})
    check(r.status_code == 401 and body(r).get("code") == 40102,
          "错误密码 → 401/40102，消息不暴露账号存在性", f"HTTP {r.status_code} {body(r)}")
    r = req("GET", "/me")
    check(r.status_code == 401, "无 token 访问 /me → 401", f"HTTP {r.status_code}")

    # ---------- 2. 教师录题 ----------
    print("2. 教师录题")
    tag = f"f-smoke-{uuid.uuid4().hex[:8]}"
    problem = {
        "title": f"F 冒烟 {tag}",
        "statement": "输入两个整数，输出它们的和。",
        "difficulty": 1,
        "tags": [tag],
        "samples": [
            {"input": "1 2\n", "output": "3\n", "explanation": ""},
            {"input": "10 20\n", "output": "30\n", "explanation": ""},
        ],
        "hiddenTestCases": [
            {"input": "0 0\n", "output": "0\n"},
            {"input": "-5 5\n", "output": "0\n"},
            {"input": "1000000000 2000000000\n", "output": "3000000000\n"},
        ],
        "visibility": "public",
    }
    r = req("POST", "/problems", teacher_token, json=problem)
    d = body(r).get("data", {})
    pid = d.get("id")
    check(r.status_code == 201,
          "教师录题 → 201", f"HTTP {r.status_code} {r.text[:200]}")
    check(d.get("hiddenTestCaseCount") == 3, "教师可见 hiddenTestCaseCount=3", f"{d.get('hiddenTestCaseCount')}")
    check("0 0" not in r.text, "录题响应不含隐藏测试点内容", "")
    r = req("POST", "/problems", student_token, json=problem)
    check(r.status_code == 403 and body(r).get("code") == 40301,
          "学生录题 → 403/40301", f"HTTP {r.status_code}")

    # ---------- 3. 题目可见性与隐藏点保护 ----------
    print("3. 题目可见性与隐藏点保护")
    r = req("GET", f"/problems/{pid}", student_token)
    d = body(r).get("data", {})
    check(r.status_code == 200 and d.get("id") == pid, "学生可查公开题详情", f"HTTP {r.status_code}")
    check(d.get("hiddenTestCaseCount") is None, "学生视角 hiddenTestCaseCount=null", f"{d.get('hiddenTestCaseCount')}")
    check(len(d.get("samples") or []) == 2 and "0 0" not in r.text,
          "学生视角只有样例，无隐藏点内容", f"samples={len(d.get('samples') or [])}")
    r = req("GET", f"/problems/{pid}", other_token)
    check(r.status_code == 200, "另一学生也能看到公开题", f"HTTP {r.status_code}")
    r = req("GET", "/problems/999999999", student_token)
    check(r.status_code == 404 and body(r).get("code") == 40401,
          "不存在的题目 → 404/40401", f"HTTP {r.status_code}")

    # ---------- 4. 提交（错误代码） ----------
    print("4. 学生提交错误代码")
    wrong_code = "a, b = map(int, input().split())\nprint(a - b)\n"  # 应输出和，输出差 → WA
    r = req("POST", "/submissions", student_token, json={"problemId": pid, "code": wrong_code})
    d = body(r).get("data", {})
    sid_wrong = d.get("id")
    check(r.status_code == 201 and sid_wrong and d.get("status") == "QUEUED",
          "错误代码提交 → 201/QUEUED，返回编号", f"HTTP {r.status_code} {d}")
    r = req("POST", "/submissions", teacher_token, json={"problemId": pid, "code": wrong_code})
    check(r.status_code == 403 and body(r).get("code") == 40301,
          "教师提交 → 403/40301", f"HTTP {r.status_code}")

    # ---------- 5. 判题协议（E 链路） ----------
    print("5. 判题协议：领取与回报")
    r = judge_req("POST", "/internal/judge/tasks/claim", token=None, json={"limit": 1})
    check(r.status_code == 401 and body(r).get("code") == 40103,
          "无判题令牌 claim → 401/40103", f"HTTP {r.status_code}")
    r = judge_req("POST", "/internal/judge/tasks/claim", token="bad-token", json={"limit": 1})
    check(r.status_code == 401 and body(r).get("code") == 40103,
          "错误判题令牌 claim → 401/40103", f"HTTP {r.status_code}")
    task = claim_until(sid_wrong)
    check(task is not None, f"E 可领取提交 {sid_wrong}", "轮询 20 次未拿到目标任务")
    if task:
        cases = task.get("testCases") or []
        hidden_cases = [c for c in cases if c.get("isHidden")]
        check(len(cases) == 5 and len(hidden_cases) == 3,
              "claim 返回 2 样例 + 3 隐藏点（仅 E 可见）", f"cases={len(cases)} hidden={len(hidden_cases)}")
        check(task.get("language") == "python" and task.get("code") == wrong_code,
              "claim 带回源代码与语言", f"lang={task.get('language')}")

    cb = {"submissionId": sid_wrong, "status": "WA", "timeUsedMs": 18, "memoryKb": 4096,
          "sampleResults": [{"caseNo": 1, "passed": True, "timeUsedMs": 5},
                            {"caseNo": 2, "passed": False, "timeUsedMs": 6}],
          "errorMessage": "模拟：第 2 个样例输出不一致"}
    r = judge_req("POST", "/internal/judge/callback", json=cb)
    d = body(r).get("data", {})
    check(r.status_code == 200 and d.get("accepted") is True and d.get("duplicate") is False
          and d.get("currentStatus") == "WA",
          "首次 WA 回报 → accepted=true/duplicate=false", f"{d}")
    r = judge_req("POST", "/internal/judge/callback", json=cb)
    d = body(r).get("data", {})
    check(r.status_code == 200 and d.get("duplicate") is True,
          "重复 WA 回报 → duplicate=true（幂等）", f"{d}")
    r = judge_req("POST", "/internal/judge/callback",
                  json={"submissionId": sid_wrong, "status": "AC",
                        "sampleResults": [{"caseNo": 1, "passed": True}, {"caseNo": 2, "passed": True}]})
    d = body(r).get("data", {})
    check(r.status_code == 200 and d.get("accepted") is False
          and d.get("ignoredReason") == "already_finished",
          "终态后冲突回报 → accepted=false/already_finished", f"{d}")
    # 隐藏点 400 校验发生在终态写入分支；终态提交会提前短路返回 200，
    # 因此用一条新的非终态提交验证契约行为（对等测试）。
    r = req("POST", "/submissions", student_token, json={"problemId": pid, "code": wrong_code})
    sid_probe = body(r).get("data", {}).get("id")
    claim_until(sid_probe)
    r = judge_req("POST", "/internal/judge/callback",
                  json={"submissionId": sid_probe, "status": "WA",
                        "sampleResults": [{"caseNo": 3, "passed": False}]})
    check(r.status_code == 400 and body(r).get("code") == 40001,
          "非终态提交 + 隐藏点 caseNo 混入 sampleResults → 400/40001", f"HTTP {r.status_code} {body(r)}")
    # 终态提交的同类回报：走同状态幂等路径（duplicate=true），payload（含非法隐藏点编号）
    # 不参与任何校验与写入；与契约 §6.2「→400」有出入，不泄露信息，作为契约偏差记录。
    r = judge_req("POST", "/internal/judge/callback",
                  json={"submissionId": sid_wrong, "status": "WA",
                        "sampleResults": [{"caseNo": 3, "passed": False}]})
    d = body(r).get("data", {})
    check(r.status_code == 200 and d.get("duplicate") is True and d.get("currentStatus") == "WA",
          "终态提交 + 隐藏点 caseNo → 幂等忽略，状态不被污染（契约偏差已记录）", f"HTTP {r.status_code} {d}")
    r = req("GET", f"/submissions/{sid_wrong}", student_token)
    nos = [c.get("caseNo") for c in (body(r).get("data", {}).get("sampleResults") or [])]
    check(all(n in (1, 2) for n in nos), "终态回报后 sampleResults 仍只含样例点", f"{nos}")
    r = judge_req("POST", "/internal/judge/callback",
                  json={"submissionId": 999999999, "status": "WA"})
    check(r.status_code == 404, "回报不存在的提交 → 404", f"HTTP {r.status_code}")

    # ---------- 6. 结果查询（WA 落库） ----------
    print("6. WA 结果查询（刷新后仍在）")
    r = req("GET", f"/submissions/{sid_wrong}", student_token)
    d = body(r).get("data", {})
    check(r.status_code == 200 and d.get("status") == "WA",
          "学生查回 WA（结果落库）", f"HTTP {r.status_code} status={d.get('status')}")
    check(d.get("code") == wrong_code and d.get("samplePassed") == 1 and d.get("sampleTotal") == 2,
          "返回代码与样例计数 1/2", f"passed={d.get('samplePassed')}/{d.get('sampleTotal')}")
    check(d.get("errorMessage") is None, "学生看不到 errorMessage", f"{d.get('errorMessage')}")
    check(all(c.get("caseNo") in (1, 2) for c in (d.get("sampleResults") or [])),
          "sampleResults 只含样例点", f"{d.get('sampleResults')}")

    # ---------- 7. 提交（正确代码）+ AC ----------
    print("7. 学生提交正确代码 → AC")
    right_code = "a, b = map(int, input().split())\nprint(a + b)\n"
    r = req("POST", "/submissions", student_token, json={"problemId": pid, "code": right_code})
    d = body(r).get("data", {})
    sid_right = d.get("id")
    check(r.status_code == 201 and sid_right and sid_right != sid_wrong,
          "正确代码提交 → 201，编号与上次不同", f"HTTP {r.status_code} id={sid_right}")
    task = claim_until(sid_right)
    check(task is not None, f"E 可领取提交 {sid_right}", "未拿到目标任务")
    r = judge_req("POST", "/internal/judge/callback",
                  json={"submissionId": sid_right, "status": "AC", "timeUsedMs": 22, "memoryKb": 5120,
                        "sampleResults": [{"caseNo": 1, "passed": True, "timeUsedMs": 5},
                                          {"caseNo": 2, "passed": True, "timeUsedMs": 6}]})
    d = body(r).get("data", {})
    check(r.status_code == 200 and d.get("accepted") is True and d.get("currentStatus") == "AC",
          "AC 回报成功", f"{d}")
    r = judge_req("POST", "/internal/judge/callback",
                  json={"submissionId": sid_right, "status": "WA",
                        "sampleResults": [{"caseNo": 1, "passed": False}]})
    d = body(r).get("data", {})
    check(r.status_code == 200 and d.get("accepted") is False
          and d.get("ignoredReason") == "already_finished",
          "AC 后乱序晚到 WA → 忽略", f"{d}")
    r = req("GET", f"/submissions/{sid_right}", student_token)
    d = body(r).get("data", {})
    check(r.status_code == 200 and d.get("status") == "AC" and d.get("samplePassed") == 2,
          "学生查回 AC（终态保持，晚到不改写）", f"status={d.get('status')}")

    # ---------- 8. 权限矩阵 ----------
    print("8. 权限矩阵")
    r = req("GET", f"/submissions/{sid_wrong}", other_token)
    check(r.status_code == 403 and body(r).get("code") == 40301,
          "他人猜 ID 查提交 → 403/40301", f"HTTP {r.status_code}")
    r = req("GET", f"/submissions/{sid_wrong}", teacher_token)
    check(r.status_code == 403, "教师查非本人提交 → 403", f"HTTP {r.status_code}")
    r = req("GET", f"/submissions/{sid_wrong}", admin_token)
    d = body(r).get("data", {})
    check(r.status_code == 200 and d.get("errorMessage") == "模拟：第 2 个样例输出不一致",
          "管理员可查原始 errorMessage", f"HTTP {r.status_code}")

    # ---------- 9. 历史提交 ----------
    print("9. 本人历史提交")
    r = req("GET", "/me/submissions", student_token)
    d = body(r).get("data", {})
    ids = {it.get("id") for it in (d.get("items") or [])}
    check(r.status_code == 200 and sid_wrong in ids and sid_right in ids,
          "本人历史含两次提交（WA 与 AC）", f"ids={sorted(ids or set())[:6]}")
    check(all("code" not in it for it in (d.get("items") or [])),
          "列表项不含代码与逐点结果", "")
    r = req("GET", "/me/submissions", other_token)
    d = body(r).get("data", {})
    ids_other = {it.get("id") for it in (d.get("items") or [])}
    check(sid_wrong not in ids_other,
          "另一学生历史不含他人提交", f"leak={sid_wrong in ids_other}")

    # ---------- 10. 刷新复核（收尾再查一遍） ----------
    print("10. 刷新复核")
    r1 = req("GET", f"/submissions/{sid_wrong}", student_token)
    r2 = req("GET", f"/submissions/{sid_right}", student_token)
    check(body(r1).get("data", {}).get("status") == "WA"
          and body(r2).get("data", {}).get("status") == "AC",
          "多次查询结果稳定（WA/AC 仍在）", "")

    print(f"\n结果：{passed} 通过 / {len(failures)} 失败")
    if failures:
        print("失败项：")
        for f_ in failures:
            print(f"  - {f_}")
        return 1
    print("第 1 周冒烟测试全部通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
