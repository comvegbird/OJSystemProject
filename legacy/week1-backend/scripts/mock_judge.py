"""演示用判题器（E 的替身）：真的跑学生的 Python 代码，然后把结果回报给后端。

用途：E 的真实隔离评测还没接通，没有它的话学生提交会一直停在「排队中」，
前端和演示都看不到 WA/AC。

    python scripts/mock_judge.py            # 持续轮询，Ctrl+C 退出
    python scripts/mock_judge.py --once     # 只跑一轮，方便脚本化验证

它是**真的执行代码**：
  · 每份提交都在临时目录里跑一遍，输出与测试点逐行比对（忽略行尾空白与末尾空行）；
  · 计时在子进程内部完成，**不含 Python 解释器启动**（Windows 上启动能到 1~3 秒，
    直接量墙钟会把 a+b 判成超时）；
  · 超时按题目的 timeLimitMs（默认 2000ms），硬超时再额外留 4 秒给启动；
  · 判成 AC / WA / TLE / RE，回报时只带样例点的结果，隐藏点编号与内容不外泄。

⚠️ 这不是沙箱：代码以当前用户身份直接运行，能读写本机文件、能联网。
   只允许在自己机器上跑课程演示，**不要暴露给不可信的人**，也不要放到公网环境。
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
JUDGE_TOKEN = os.getenv("JUDGE_TOKEN", "oj-dev-judge-token")
HEADERS = {"X-Judge-Token": JUDGE_TOKEN}
CLIENT = httpx.Client(base_url=BASE_URL, timeout=30.0, trust_env=False)

MAX_TIMEOUT_MS = 5000
STARTUP_GRACE_MS = 4000
MARKER = "__OJ_ELAPSED_MS__="

# 包一层 runner：在子进程内计时，atexit 时把耗时打到 stderr。
# 学生代码原文写在 main.py 里，traceback 里的行号仍然对得上。
RUNNER = (
    "import atexit, sys, time\n"
    "_t0 = time.perf_counter()\n"
    "def _report():\n"
    "    sys.stderr.write('" + MARKER + "' + str(int((time.perf_counter() - _t0) * 1000)) + '\\n')\n"
    "    sys.stderr.flush()\n"
    "atexit.register(_report)\n"
    "sys.argv = ['main.py']\n"
    "_src = open('main.py', encoding='utf-8').read()\n"
    "exec(compile(_src, 'main.py', 'exec'), {'__name__': '__main__', '__file__': 'main.py'})\n"
)


def normalize(text: str) -> str:
    """去掉每行行尾空白与末尾空行，避免 Windows 换行把正确答案判错。"""
    lines = [line.rstrip() for line in (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def run_case(code: str, stdin: str, timeout_ms: int) -> tuple[str, int, str, str]:
    """跑一个测试点。返回 (outcome, 代码内部耗时ms, 错误信息, 标准输出)，outcome 取 OK/TLE/RE。"""
    with tempfile.TemporaryDirectory(prefix="oj-judge-") as tmp:
        Path(tmp, "main.py").write_text(code, encoding="utf-8")
        Path(tmp, "runner.py").write_text(RUNNER, encoding="utf-8")
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        started = time.perf_counter()
        try:
            proc = subprocess.run(
                [sys.executable, "runner.py"],
                input=stdin,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=(timeout_ms + STARTUP_GRACE_MS) / 1000.0,
                cwd=tmp,
                env=env,
            )
        except subprocess.TimeoutExpired:
            return "TLE", timeout_ms, f"超过时间限制 {timeout_ms}ms", ""
        wall_ms = int((time.perf_counter() - started) * 1000)

    stderr = proc.stderr or ""
    elapsed = None
    kept = []
    for line in stderr.splitlines():
        if line.startswith(MARKER):
            try:
                elapsed = int(line[len(MARKER):].strip())
            except ValueError:
                elapsed = None
        else:
            kept.append(line)
    if elapsed is None:
        # 没有标记说明没走到 atexit（例如 os._exit），退回墙钟时间
        elapsed = max(1, wall_ms)
    elapsed = max(1, elapsed)

    if proc.returncode != 0:
        tail = [l for l in kept if l.strip()]
        return "RE", elapsed, (tail[-1] if tail else f"退出码 {proc.returncode}")[:300], proc.stdout or ""
    return "OK", elapsed, "", proc.stdout or ""


def judge_task(task: dict) -> dict:
    submission_id = task.get("submissionId")
    code = task.get("code") or ""
    language = (task.get("language") or "python").lower()
    cases = task.get("testCases") or []
    timeout_ms = min(int(task.get("timeLimitMs") or 2000), MAX_TIMEOUT_MS)

    if language != "python":
        return {
            "submissionId": submission_id,
            "status": "SYSTEM_ERROR",
            "errorMessage": f"演示判题器只支持 python，收到 {language}",
        }

    sample_results = []
    max_ms = 0
    verdict = "AC"
    message = ""

    for case in cases:
        stdin = case.get("input") or ""
        expected = normalize(case.get("expectedOutput") or "")
        outcome, elapsed, err, stdout = run_case(code, stdin, timeout_ms)
        max_ms = max(max_ms, elapsed)

        if outcome == "OK" and elapsed > timeout_ms:
            outcome, err = "TLE", f"超过时间限制 {timeout_ms}ms"
        passed = outcome == "OK" and normalize(stdout) == expected
        if not passed and verdict == "AC":
            verdict = outcome if outcome in ("TLE", "RE") else "WA"
            message = err or "输出与期望不一致"
        if not case.get("isHidden"):
            sample_results.append(
                {"caseNo": case.get("caseNo"), "passed": passed, "timeUsedMs": elapsed}
            )
        if outcome == "TLE":
            break  # 已经超时，剩下的点不用再跑，省时间

    payload = {
        "submissionId": submission_id,
        "status": verdict,
        # 报「最慢的那个点」，与真实 OJ 一致
        "timeUsedMs": min(max_ms, 3_600_000),
        "sampleResults": [r for r in sample_results if r["caseNo"] is not None],
    }
    if verdict != "AC" and message:
        payload["errorMessage"] = message[:1800]
    return payload


def poll_once(limit: int) -> int:
    resp = CLIENT.post("/internal/judge/tasks/claim", headers=HEADERS, json={"limit": limit})
    resp.raise_for_status()
    tasks = (resp.json().get("data") or {}).get("tasks") or []
    for task in tasks:
        payload = judge_task(task)
        called = CLIENT.post("/internal/judge/callback", headers=HEADERS, json=payload)
        called.raise_for_status()
        detail = called.json().get("data") or {}
        print(
            f"  #{payload['submissionId']} {task.get('problemTitle', '')} -> {payload['status']}"
            f"（{payload['timeUsedMs']}ms，accepted={detail.get('accepted')}）",
            flush=True,
        )
    return len(tasks)


def main() -> int:
    parser = argparse.ArgumentParser(description="演示用判题器")
    parser.add_argument("--once", action="store_true", help="只轮询一轮就退出")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--interval", type=float, default=1.0)
    args = parser.parse_args()

    print(f"演示判题器已启动：{BASE_URL}")
    print("  · 真实执行学生代码，计时不含解释器启动；仅限本机演示")
    print("  · Ctrl+C 退出\n")
    try:
        while True:
            n = poll_once(args.limit)
            if args.once:
                print(f"本轮处理 {n} 份提交")
                return 0
            if n == 0:
                time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\n已停止。")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
