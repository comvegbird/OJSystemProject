"""Verify the M8 teaching workflow in real Chrome against a disposable OJ project."""
import argparse
from datetime import datetime, timedelta, timezone
from importlib import import_module
import json
from pathlib import Path
from time import sleep
from urllib.parse import urlsplit
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

oj = import_module("verify-w2-workspaces")
reference = import_module("verify-w2-reference-solutions")
ai = import_module("verify-w3-mistakes")
fixtures = import_module("m8-algorithm-cases")


def screenshot(page, output, name):
    page.screenshot(path=output / f"{name}.png", full_page=True, animations="disabled")


def setup_course(admin, teacher, suffix, output):
    admin.get_by_role("button", name="新建账号", exact=True).click()
    modal = admin.get_by_role("dialog")
    username = "m8-student-" + suffix
    modal.get_by_label("用户名", exact=True).fill(username)
    modal.get_by_label("显示名").fill("算法课验收学生")
    modal.get_by_label("初始密码").fill(oj.PASSWORD)
    oj.submit_dialog(admin, "创建账号", "POST", "/admin/users", 201)
    screenshot(admin, output, "admin-users")
    admin.get_by_role("link", name="课程分配").click()
    admin.get_by_role("button", name="新建课程").click()
    title = "算法设计与分析 M8 " + suffix
    modal.get_by_label("课程代码").fill("M8-" + suffix)
    modal.get_by_label("课程名称").fill(title)
    modal.get_by_label("任课教师").select_option(str(oj.request(teacher, "GET", "/me")["id"]))
    course = oj.submit_dialog(admin, "保存", "POST", "/admin/courses", 201)
    expect(admin.get_by_role("cell", name=title, exact=True)).to_be_visible()
    screenshot(admin, output, "admin-course")
    return username, course


def test_data(entry):
    return {"input": entry[0], "output": entry[1]}


def create_problem(teacher, title, statement, sample, hidden=None, limit=1000, scope="public", interactive=False, difficulty=2):
    if not interactive:
        return oj.request(teacher, "POST", "/problems", {
            "title": title, "statement": statement, "samples": [test_data(sample)],
            "hiddenTestCases": [test_data(hidden)] if hidden else [], "difficulty": difficulty,
            "visibility": scope, "timeLimitMs": limit, "tags": ["M8"],
        })
    teacher.get_by_role("link", name="题库", exact=True).click()
    teacher.get_by_role("button", name="新建题目", exact=True).click()
    dialog = teacher.get_by_role("dialog")
    dialog.get_by_label("题目标题").fill(title)
    dialog.get_by_label("题面").fill(statement)
    dialog.get_by_label("可见范围").select_option(scope)
    dialog.get_by_label("难度", exact=True).select_option(str(difficulty))
    dialog.get_by_label("时限（ms）").fill(str(limit))
    dialog.get_by_label("输入", exact=True).fill(sample[0])
    dialog.get_by_label("预期输出", exact=True).fill(sample[1])
    if hidden:
        dialog.get_by_role("button", name="添加隐藏测试", exact=True).click()
        dialog.get_by_label("输入", exact=True).last.fill(hidden[0])
        dialog.get_by_label("预期输出", exact=True).last.fill(hidden[1])
    return oj.submit_dialog(teacher, "创建题目", "POST", "/problems")


def setup_cases(teacher, course, suffix):
    chapter = oj.request(teacher, "POST", "/chapters",
                         {"courseId": course["id"], "title": "算法设计方法", "sortOrder": 1})
    problems = []
    for case in fixtures.CASES:
        formal = case.slug == "binary"
        point = oj.request(teacher, "POST", "/knowledge-points", {
            "chapterId": chapter["id"], "title": case.knowledge, "description": case.knowledge,
        })
        source = create_problem(teacher, case.title + " " + suffix, case.statement, case.sample,
                                case.hidden, case.time_limit, "class" if formal else "public", formal)
        practice = create_problem(teacher, case.practice_title + " " + suffix, case.practice_statement,
                                  case.practice_sample, difficulty=3)
        for problem in (source, practice):
            oj.request(teacher, "PUT", f"/problems/{problem['id']}/knowledge-points",
                       {"knowledgePointIds": [point["id"]]})
        problems.append((source, practice))
    return chapter, problems


def publish_assignment(teacher, student, outside, course, chapter, source, username, suffix, output):
    group = oj.request(teacher, "POST", "/classes", {"courseId": course["id"], "name": "M8 甲班 " + suffix})
    other = oj.request(teacher, "POST", "/classes", {"courseId": course["id"], "name": "M8 乙班 " + suffix})
    oj.request(teacher, "POST", f"/classes/{group['id']}/students", {"username": username})
    oj.request(teacher, "POST", f"/classes/{other['id']}/students", {"username": "student2"})
    teacher.get_by_role('link', name='我的班级', exact=True).first.click()
    teacher.get_by_role('link', name=group['name'], exact=True).click()
    teacher.get_by_role('button', name='布置作业', exact=True).click()
    dialog = teacher.get_by_role("dialog")
    title = "M8 二分查找作业 " + suffix
    dialog.get_by_label("作业标题", exact=True).fill(title)
    assert dialog.get_by_label("班级", exact=True).input_value() == str(group['id'])
    dialog.get_by_label("章节", exact=True).select_option(str(chapter["id"]))
    due = datetime.now(timezone(timedelta(hours=8))) + timedelta(minutes=2, seconds=30)
    dialog.get_by_label("截止时间（浏览器本地时间）").fill(due.strftime("%Y-%m-%dT%H:%M"))
    dialog.get_by_label("搜索可用题目").fill(source["title"])
    dialog.get_by_role("button", name="查找题目", exact=True).click()
    dialog.get_by_role("button", name="选用 " + source["title"], exact=True).click()
    assignment = oj.submit_dialog(teacher, "保存草稿", "POST", "/assignments")
    path = f"/assignments/{assignment['id']}"
    oj.request(student, "GET", path, expected=404)
    teacher.get_by_role('link', name=title, exact=True).click()
    teacher.get_by_role("button", name="发布作业", exact=True).click()
    oj.submit_dialog(teacher, "确认发布", "POST", path + "/publish")
    student.get_by_role("link", name="课程作业", exact=True).click()
    student.get_by_role("link", name=title, exact=True).click()
    screenshot(student, output, "student-assignment")
    student.get_by_role("link", name=source["title"], exact=True).click()
    oj.request(outside, "GET", path, expected=403)
    oj.request(outside, "GET", f"/problems/{source['id']}?assignmentId={assignment['id']}", expected=403)
    return assignment


def submit(page, code, verdict, assignment=None):
    if verdict != "TLE":
        return oj.check_submission(page, code, verdict, assignment)
    page.get_by_label("源代码", exact=True).fill(code)
    created = oj.expect_write(page, page.get_by_role("button", name="提交代码", exact=True), "POST", "/submissions")
    assert created["status"] == "PENDING"
    expect(page.get_by_text("TLE · 运行超时", exact=True)).to_be_visible(timeout=35000)
    detail = oj.request(page, "GET", f"/submissions/{created['id']}")
    assert detail["status"] == "TLE"
    oj.log("real verdict", submission=created["id"], initial="PENDING", final="TLE")
    return detail


def teaching_solution(teacher, student, outsider, assignment, source, wrong, correct, output):
    assignment_id = assignment["id"]
    path = f"/assignments/{assignment_id}"
    teacher.get_by_role("button", name="刷新数据", exact=True).click()
    expect(teacher.locator(".metric").filter(has_text="完成学生").get_by_text("1/1", exact=True)).to_be_visible()
    stats = oj.request(teacher, "GET", path + "/statistics")
    assert (stats["acceptedStudents"], stats["studentCount"], stats["submissionCount"]) == (1, 1, 2)
    screenshot(teacher, output, "teacher-statistics")
    for suffix in ("", "/diagnostics"):
        oj.request(outsider, "GET", f"/submissions/{wrong['id']}" + suffix, expected=403)
    teacher.get_by_role("listitem").filter(has_text=source["title"]).get_by_role("link", name="管理本题题解").click()
    expect(teacher.get_by_role("heading", name="本题通过提交")).to_be_visible()
    candidate_path = path + f"/solution-candidates?problemId={source['id']}"
    candidates = oj.request(teacher, "GET", candidate_path)["items"]
    assert len(candidates) == 1 and candidates[0]["id"] == correct["id"]
    oj.request(student, "GET", candidate_path, expected=403)
    teacher.get_by_role("button", name="新建题解草稿", exact=True).click()
    content = {
        **reference.COMPARISON, "title": "闭区间二分与最后一个元素", "strategy": "闭区间二分",
        "approach": "维持 [lo, hi] 包含仍可能的位置，最终单点仍需检查。",
        "timeComplexity": "查找 O(log n)，读取 O(n)", "spaceComplexity": "O(n) 存储数组",
        "referenceCode": fixtures.CASES[0].reference,
        "teacherComment": "用单元素命中、末元素命中及查找失败分别验证。", "tags": ["二分查找"],
    }
    draft = reference.save_solution(teacher, content)
    solution_id = draft["solution"]["id"]
    reference.publish(teacher, content["title"], solution_id)
    screenshot(teacher, output, "teacher-solutions")
    list_path = f"/problems/{source['id']}/solutions?assignmentId={assignment_id}"
    detail_path = f"/solutions/{solution_id}?assignmentId={assignment_id}"
    oj.request(student, "GET", detail_path, expected=404)
    oj.request(outsider, "GET", detail_path, expected=404)
    assert oj.request(student, "GET", list_path)["total"] == 0
    return solution_id, content["title"], detail_path


def request_report(page, report_path, case, output):
    initial = oj.request(page, "GET", report_path)
    assert initial["state"] == "NOT_REQUESTED" and initial["available"], initial
    oj.expect_write(page, page.get_by_role("button", name="AI 分析", exact=True), "POST", report_path)
    report = ai.report_when_settled(page, report_path)
    reference.write_json(output / f"{case.slug}-report.json", report)
    oj.log("real model report", case=case.slug, state=report["state"], failure=report.get("failureCode"))
    if report["state"] == "READY":
        expect(page.get_by_role("heading", name="可能原因与改进")).to_be_visible()
        assert oj.request(page, "POST", report_path)["readyAt"] == report["readyAt"]
    return report


def exercise(browser, base, output):
    teacher, _ = oj.login(browser, base, "teacher", "teacher1")
    admin, _ = oj.login(browser, base, "admin", "admin")
    suffix = uuid4().hex[:5]
    username, course = setup_course(admin, teacher, suffix, output)
    student, _ = oj.login(browser, base, "", username)
    outsider, _ = oj.login(browser, base, "", "student2")
    chapter, problems = setup_cases(teacher, course, suffix)
    source, practice = problems[0]
    assignment = publish_assignment(teacher, student, outsider, course, chapter, source, username, suffix, output)
    assignment_id = assignment["id"]
    binary = fixtures.CASES[0]
    wrong = submit(student, binary.wrong, "WA", assignment_id)
    screenshot(student, output, "student-wa")
    correct = submit(student, binary.reference, "AC", assignment_id)
    screenshot(student, output, "student-ac")
    solution, title, detail_path = teaching_solution(teacher, student, outsider, assignment, source, wrong, correct, output)

    attempts = {"binary": {"problem": source["id"], "wrong": wrong["id"], "correct": correct["id"],
                           "candidate": practice["id"], "expected": "WA"}}
    owners = {"binary": student}
    for index, (case, (problem, candidate)) in enumerate(zip(fixtures.CASES[1:], problems[1:]), start=1):
        page = outsider if index % 2 else student
        owners[case.slug] = page
        page.goto(f"/ui/#problem/{problem['id']}")
        failure = submit(page, case.wrong, case.verdict)
        correction = submit(page, case.reference, "AC")
        attempts[case.slug] = {"problem": problem["id"], "wrong": failure["id"], "correct": correction["id"],
                               "candidate": candidate["id"], "expected": case.verdict}
    ids = {**attempts["binary"], "student": username, "assignment": assignment_id, "solution": solution, "cases": attempts}
    reference.write_json(output / "ids.json", ids)

    due = datetime.fromisoformat(assignment["deadline"]).replace(tzinfo=timezone.utc)
    sleep(max(0, (due - datetime.now(timezone.utc)).total_seconds() + 2))
    student.goto(f"/ui/#problem/{source['id']}?assignment={assignment_id}")
    student.get_by_role("link", name="优秀题解", exact=True).click()
    student.get_by_role("link", name=title, exact=True).click()
    expect(student.get_by_role("heading", name=title, exact=True)).to_be_visible()
    oj.request(student, "GET", detail_path)
    screenshot(student, output, "student-solution")
    oj.request(outsider, "GET", detail_path, expected=404)

    for case in fixtures.CASES:
        ids_for_case = attempts[case.slug]
        page = owners[case.slug]
        failure = ids_for_case["wrong"]
        page.goto(f"/ui/#mistake/{ids_for_case['problem']}?attempt={failure}")
        expect(page.get_by_role("heading", name="订正代码", exact=True)).to_be_visible()
        report = request_report(page, f"/me/submissions/{failure}/analysis", case, output)
        if case.slug != "binary" or report["state"] != "READY":
            continue
        screenshot(student, output, "student-analysis")
        link = student.get_by_role("link", name="开始练习", exact=True)
        if not report["recommendations"]:
            oj.log("no recommended practice for end-to-end flow", case="binary")
            continue
        assert [item["problemId"] for item in report["recommendations"]] == [practice["id"]]
        link.click()
        feedback = submit(student, fixtures.BINARY_PRACTICE, "AC")
        student.get_by_role("link", name="返回错题复盘").click()
        expect(student.get_by_role("link", name=f"#{feedback['id']} · AC", exact=True)).to_be_visible()
        screenshot(student, output, "student-feedback")
        ids["practice"] = feedback["id"]
        report_path = f"/me/submissions/{failure}/analysis"
        oj.request(outsider, "GET", report_path, expected=403)
        oj.request(outsider, "POST", report_path, expected=403)
        oj.request(teacher, "GET", report_path, expected=403)
        oj.request(teacher, "PATCH", f"/problems/{practice['id']}", {"visibility": "hidden"})
        oj.request(student, "GET", f"/problems/{practice['id']}", expected=404)
        assert oj.request(student, "GET", report_path)["recommendations"] == []
        oj.request(teacher, "PATCH", f"/problems/{practice['id']}", {"visibility": "public"})
    reference.write_json(output / "ids.json", ids)
    teacher.get_by_role("row").filter(has_text=title).get_by_role("button", name="撤回题解", exact=True).click()
    oj.submit_dialog(teacher, "确认撤回题解", "DELETE", f"/solutions/{solution}")
    oj.request(student, "GET", detail_path, expected=404)
    student.goto(f"/ui/#solution/{solution}?assignment={assignment_id}&problem={source['id']}")
    expect(student.get_by_role("button", name="重新加载", exact=True)).to_be_visible()
    screenshot(student, output, "student-withdrawn")
    oj.log("PASS workflow and six judged error/correction pairs", **ids)


def verify_restart(browser, base, output, ids):
    student, _ = oj.login(browser, base, "", ids["student"])
    teacher, _ = oj.login(browser, base, "teacher", "teacher1")
    stats = oj.request(teacher, "GET", f"/assignments/{ids['assignment']}/statistics")
    assert (stats["acceptedStudents"], stats["submissionCount"]) == (1, 2)
    oj.request(student, "GET", f"/solutions/{ids['solution']}?assignmentId={ids['assignment']}", expected=404)
    ai.verify_restart(student, {**ids, "recommended": ids["candidate"], "mode": "deepseek"}, output, False)
    data = oj.request(student, "GET", f"/me/submissions/{ids['wrong']}/analysis")
    assert data["available"] is False
    knowledge = student.locator(".analysis-list").filter(has_text=fixtures.CASES[0].knowledge)
    expect(knowledge.get_by_role("heading", name=fixtures.CASES[0].knowledge, exact=True)).to_have_count(1)
    expect(knowledge.get_by_text(data["analysis"]["knowledgeSummaries"][0]["summary"], exact=True)).to_be_visible()
    expect(student.locator(".code-line.added")).to_have_count(1)
    expect(student.locator(".code-line.removed")).to_have_count(1)
    student.goto(f"/ui/#problem/{ids['candidate']}")
    submit(student, fixtures.BINARY_PRACTICE, "AC")
    screenshot(student, output, "student-ai-disabled-judge-ac")
    oj.log("PASS AI disabled, cached response still readable and real judging AC")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--restart", type=Path)
    args = parser.parse_args()
    if urlsplit(args.base).hostname != "127.0.0.1":
        parser.error("use an isolated loopback Compose project")
    args.output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw, pw.chromium.launch(channel="chrome") as browser:
        oj.log("browser", channel="chrome", version=browser.version)
        if args.restart:
            verify_restart(browser, args.base, args.output, json.loads(args.restart.read_text(encoding="utf-8")))
        else:
            exercise(browser, args.base, args.output)


if __name__ == "__main__":
    main()
