"""Capture browser evidence from a seeded loopback OJ Compose project."""
import argparse
from importlib import import_module
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

oj = import_module("verify-w2-workspaces")


def capture(page, route, name, output, heading, size):
    page.goto(route)
    expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()
    page.screenshot(path=output / f"{name}-{size}.png", full_page=True, animations="disabled")
    layout = page.evaluate("""() => ({
        viewport: document.documentElement.clientWidth,
        pageWidth: document.documentElement.scrollWidth,
        tables: [...document.querySelectorAll('.table-wrap, .table-scroll')].map(el =>
            ({ width: el.clientWidth, content: el.scrollWidth, focusable: el.tabIndex >= 0 })),
        editorHighlight: !!document.querySelector('.code-editor [class^="py-"]'),
        markedDifferences: document.querySelectorAll('.code-line.added, .code-line.removed').length
    })""")
    oj.log("layout", page=name, size=size, **layout)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--ids", required=True, type=Path)
    args = parser.parse_args()
    if urlsplit(args.base).hostname != "127.0.0.1":
        parser.error("use a loopback Compose project")
    ids = json.loads(args.ids.read_text(encoding="utf-8"))
    args.output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright, playwright.chromium.launch(channel="chrome") as browser:
        audit(browser, args.base, args.output, ids)


def audit(browser, base, output, ids):
    oj.log("browser", channel="chrome", version=browser.version)
    student, _ = oj.login(browser, base, "", ids.get("student", "student1"))
    teacher, _ = oj.login(browser, base, "teacher", "teacher1")
    admin, _ = oj.login(browser, base, "admin", "admin")
    attempt = oj.request(student, "GET", f"/submissions/{ids['wrong']}")
    ids["title"] = attempt["problemTitle"]
    cases = {
        student: [
            ("/ui/#courses", "student-courses", "我的课程"),
            ("/ui/#assignments", "student-assignments", "作业"),
            ("/ui/#problems", "student-problems", "题库"),
            ("/ui/#records", "student-records", "提交记录"),
            ("/ui/#mistakes", "student-mistakes", "智能错题本"),
            (f"/ui/#problem/{ids['problem']}?assignment={ids.get('assignment', '')}&submission={ids['wrong']}",
             "student-editor", ids["title"]),
            (f"/ui/#mistake/{ids['problem']}?attempt={ids['wrong']}", "student-analysis", ids["title"]),
            (f"/ui/#submission/{ids['wrong']}", "student-submission", ids["title"]),
        ],
        teacher: [
            ("/ui/teacher/#home", "teacher-home", "教学首页"),
            ("/ui/teacher/#analytics", "teacher-analytics", "学情分析"),
            ("/ui/teacher/#board", "teacher-board", "风云榜"),
            ("/ui/teacher/#courses", "teacher-courses", "课程大纲"),
            ("/ui/teacher/#classes", "teacher-classes", "我的班级"),
            ("/ui/teacher/#problems", "teacher-problems", "题库"),
            ("/ui/teacher/#assignments", "teacher-assignments", "全部作业"),
        ],
        admin: [
            ("/ui/admin/#users", "admin-users", "用户与权限"),
            ("/ui/admin/#submissions", "admin-judging", "判题记录"),
            ("/ui/admin/#courses", "admin-courses", "课程分配"),
        ],
    }
    if "assignment" in ids:
        assignment = oj.request(teacher, "GET", f"/assignments/{ids['assignment']}")
        cases[teacher].extend([
            (f"/ui/teacher/#assignments/{ids['assignment']}", "teacher-statistics", assignment["title"]),
            (f"/ui/teacher/#solutions/{ids['problem']}?assignment={ids['assignment']}", "teacher-solutions",
             ids["title"] + " · 优秀题解"),
        ])
    for page, routes in cases.items():
        for size, width, height in (("desktop", 1430, 1020), ("narrow", 390, 844)):
            page.set_viewport_size({"width": width, "height": height})
            for path, name, heading in routes:
                if name == "student-editor":
                    page.goto(path)
                    page.get_by_label("源代码", exact=True).fill(attempt["code"])
                capture(page, path, name, output, heading, size)
        page.context.close()


if __name__ == "__main__":
    main()
