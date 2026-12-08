"""Exercise W3 on Docker Desktop with installed Google Chrome. Use a disposable project."""
import argparse
from importlib import import_module
import json
from pathlib import Path
from time import monotonic, sleep

from playwright.sync_api import expect, sync_playwright

w2 = import_module("verify-w2-workspaces")
SUM = "print(sum(map(int, input().split())))"


def public_judged(page, problem_id, code, expected, via_link=False):
    if not via_link:
        page.goto(f"/ui/#problem/{problem_id}")
    result = w2.check_submission(page, code, expected)
    assert result["problemId"] == problem_id
    return result["id"]


def report_when_settled(page, path, limit=150):
    deadline = monotonic() + limit
    while monotonic() < deadline:
        data = w2.request(page, "GET", path)
        if data["state"] not in ("QUEUED", "RUNNING"):
            return data
        sleep(1)
    raise AssertionError("analysis did not finish")


def verify_restart(page, ids, output, expect_ai_disabled):
    detail = w2.request(page, "GET", f"/me/mistakes/{ids['problem']}")
    report = w2.request(page, "GET", f"/me/submissions/{ids['wrong']}/analysis")
    assert detail["latestFailureId"] == ids.get("lastWrong", ids["wrong"])
    assert report["state"] == "READY"
    if expect_ai_disabled:
        assert report["available"] is False
    assert [item["problemId"] for item in report["recommendations"]] == [ids["recommended"]]
    assert any(row["id"] == ids["practice"] and row["status"] == "AC"
               for row in report["recommendations"][0]["feedback"])
    page.goto(f"/ui/#mistake/{ids['problem']}?attempt={ids['wrong']}")
    expect(page.get_by_role("heading", name="可能原因与改进")).to_be_visible()
    page.screenshot(path=output / "04-after-restart.png", full_page=True)
    w2.log("PASS database and backend restart", model=ids["mode"], **detail["mistake"])
    if expect_ai_disabled:
        submission = public_judged(page, ids["problem"], SUM, "AC")
        w2.log("PASS judging with AI disabled", submission=submission, verdict="AC")


def exercise(browser, base, mode, output, reuse):
    teacher, _ = w2.login(browser, base, "teacher", "teacher1")
    page, _ = w2.login(browser, base, "", "student1")
    other, _ = w2.login(browser, base, "", "student2")
    point = 1
    if mode == "deepseek":
        title = "Python 整数输入与表达式计算"
        points = w2.request(teacher, "GET", "/chapters/1/knowledge-points")
        shared = next((item for item in points if item["title"] == title), None)
        if shared is None:
            shared = w2.request(teacher, "POST", "/knowledge-points", {
                "chapterId": 1, "title": title, "description": "读取整数并按题意计算或判断结果。"
            })
        point = shared["id"]
        w2.request(teacher, "PUT", "/problems/1/knowledge-points", {"knowledgePointIds": [point]})
    w2.request(teacher, "PUT", "/problems/2/knowledge-points", {"knowledgePointIds": [point, 2]})
    source, recommended = 1, 2
    detail_path = f"/me/mistakes/{source}"
    if reuse:
        wrong, correct = reuse
        for submission, verdict in ((wrong, "WA"), (correct, "AC")):
            row = w2.request(page, "GET", f"/submissions/{submission}")
            assert row["problemId"] == source and row["status"] == verdict
    else:
        page.get_by_role("link", name="智能错题本").click()
        expect(page.get_by_text("暂无历史错题。")).to_be_visible()
        wrong = public_judged(page, source, w2.WRONG, "WA")
        detail = w2.request(page, "GET", detail_path)
        assert detail["mistake"]["state"] == "OPEN" and detail["latestFailureId"] == wrong
    analysis_path = f"/me/submissions/{wrong}/analysis"
    first = w2.request(page, "GET", analysis_path)
    assert first["state"] in (("NOT_REQUESTED", "READY") if reuse else ("NOT_REQUESTED",)) and first["available"]
    assert w2.request(page, "GET", f"/me/mistakes?verdict=WA&knowledgePointId={point}")["total"] == 1
    assert w2.request(page, "GET", "/me/mistakes?verdict=TLE")["total"] == 0
    w2.request(other, "GET", detail_path, expected=404)
    w2.request(other, "GET", analysis_path, expected=403)
    w2.request(other, "POST", analysis_path, expected=403)
    w2.request(teacher, "GET", analysis_path, expected=403)

    if not reuse:
        correct = public_judged(page, source, SUM, "AC")
    assert w2.request(page, "GET", detail_path)["correctionId"] == correct
    page.get_by_role("link", name="智能错题本").click()
    expect(page.get_by_role("cell", name="已订正", exact=True)).to_be_visible()
    page.screenshot(path=output / "01-mistakes.png", full_page=True)
    page.get_by_role("link", name="A+B Problem", exact=True).click()
    expect(page.get_by_role("heading", name="订正代码")).to_be_visible()
    if first["state"] == "READY":
        data = first
    else:
        operation = w2.expect_write(page, page.get_by_role("button", name="AI 分析", exact=True), "POST", analysis_path)
        assert operation["state"] in ("QUEUED", "RUNNING", "READY")
        data = report_when_settled(page, analysis_path)
    assert data["state"] == "READY", data.get("failureCode")
    assert data["analysis"]["schemaVersion"] == "1.0"
    assert [row["problemId"] for row in data["recommendations"]] == [recommended]
    w2.request(page, "GET", f"/problems/{recommended}")
    duplicate = w2.request(page, "POST", analysis_path)
    assert duplicate["state"] == "READY" and duplicate["readyAt"] == data["readyAt"]
    w2.request(other, "GET", analysis_path, expected=403)
    if mode == "deepseek":
        (output / "validated-analysis.json").write_text(json.dumps({
            "analysis": data["analysis"], "knowledgeLabels": data.get("knowledgeLabels", {}),
            "recommendations": data["recommendations"], "readyAt": data["readyAt"],
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    expect(page.get_by_role("heading", name="可能原因与改进")).to_be_visible()
    expect(page.get_by_role("row").filter(has_text=f"#{wrong} · 当前").get_by_text("已分析", exact=True)).to_be_visible()
    expect(page.get_by_role("heading", name="举一反三")).to_be_visible()
    page.screenshot(path=output / "02-analysis-and-recommendation.png", full_page=True)

    page.get_by_role("link", name="开始练习").click()
    practice = public_judged(page, recommended, w2.ODD, "AC", via_link=True)
    page.get_by_role("link", name="返回错题复盘").click()
    expect(page.get_by_role("link", name=f"#{practice} · AC")).to_be_visible()
    page.screenshot(path=output / "03-practice-feedback.png", full_page=True)
    w2.request(teacher, "PATCH", f"/problems/{recommended}", {"visibility": "hidden"})
    assert w2.request(page, "GET", analysis_path)["recommendations"] == []
    w2.request(teacher, "PATCH", f"/problems/{recommended}", {"visibility": "public"})

    ids = {"problem": source, "wrong": wrong, "correct": correct, "recommended": recommended,
           "practice": practice, "mode": mode}
    if mode == "mock":
        for marker, failure in (("MODEL_INVALID_TEST", "SCHEMA_REJECTED"), ("MODEL_FAILURE_TEST", "HTTP_503")):
            last = public_judged(page, source, f"{w2.WRONG}  # {marker}", "WA")
            assert w2.request(page, "GET", detail_path)["mistake"]["state"] == "OPEN"
            latest = f"/me/submissions/{last}/analysis"
            w2.request(page, "POST", latest)
            rejected = report_when_settled(page, latest)
            assert rejected["state"] == "UNAVAILABLE" and rejected["failureCode"] == failure, rejected
        ids["lastWrong"] = last
        public_judged(page, source, SUM, "AC")
        assert w2.request(page, "GET", detail_path)["mistake"]["state"] == "CORRECTED"
        page.goto(f"/ui/#mistake/{source}")
        expect(page.get_by_role("button", name="重试分析")).to_be_visible()
        page.screenshot(path=output / "05-analysis-unavailable.png", full_page=True)
    (output / "business-ids.json").write_text(json.dumps(ids, indent=2), encoding="utf-8")
    w2.log("PASS complete workflow", **ids)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:28188")
    parser.add_argument("--mode", required=True, choices=("mock", "deepseek"))
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--verify-restart", type=Path)
    parser.add_argument("--expect-ai-disabled", action="store_true")
    parser.add_argument("--reuse-wa-ac", type=int, nargs=2, metavar=("WA_ID", "AC_ID"))
    args = parser.parse_args()
    if args.expect_ai_disabled and not args.verify_restart:
        parser.error("--expect-ai-disabled requires --verify-restart")
    args.output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright, playwright.chromium.launch(channel="chrome") as browser:
        w2.log("browser", channel="chrome", version=browser.version, model=args.mode)
        if args.verify_restart:
            ids = json.loads(args.verify_restart.read_text(encoding="utf-8"))
            assert ids["mode"] == args.mode
            page, _ = w2.login(browser, args.base, "", "student1")
            verify_restart(page, ids, args.output, args.expect_ai_disabled)
        else:
            exercise(browser, args.base, args.mode, args.output, args.reuse_wa_ac)


if __name__ == "__main__":
    main()
