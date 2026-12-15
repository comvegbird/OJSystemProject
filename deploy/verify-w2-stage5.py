"""Chromium acceptance against the isolated W2 Stage 5 Compose stack."""
import argparse
import os
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


BASE = os.environ.get('OJ_BROWSER_BASE', 'http://backend:8080')
SCREENSHOTS = Path(os.environ.get('OJ_BROWSER_EVIDENCE', '/evidence'))
PASSWORD = '123456'
ANSWER = 'print(sum(map(int, input().split())))'
SLOW_ANSWER = 'import time\ntime.sleep(2.5)\n' + ANSWER


def say(message):
    print(message, flush=True)


def api(request, path, body=None, expected=200):
    response = request.get('/api' + path) if body is None else request.post('/api' + path, data=body)
    assert response.status == expected, (path, response.status, response.text())
    return (response.json() or {}).get('data') if response.text() else None


@contextmanager
def login_api(playwright, username=None):
    request = playwright.request.new_context(base_url=BASE)
    try:
        if username:
            token = api(request, '/auth/login', {'username': username, 'password': PASSWORD})['token']
            request.dispose()
            request = playwright.request.new_context(base_url=BASE, extra_http_headers={'Authorization': 'Bearer ' + token})
        yield request
    finally:
        request.dispose()


def login_page(page, username='student1', target='#courses'):
    page.goto(BASE + '/ui/' + target, wait_until='domcontentloaded')
    page.get_by_label('用户名').fill(username)
    page.get_by_label('密码').fill(PASSWORD)
    page.get_by_role('button', name='登录', exact=True).click()
    expect(page.get_by_role('navigation', name='主导航')).to_be_visible(timeout=15000)


def new_assignment(teacher, class_id, chapter_id, problem_id, title, deadline, publish):
    assignment = api(teacher, '/assignments', {
        'classId': class_id, 'chapterId': chapter_id, 'title': title,
        'description': '使用真实判题服务完成公开样例和隐藏测试。', 'deadline': deadline, 'problemIds': [problem_id]
    })
    if publish:
        assignment = api(teacher, '/assignments/' + str(assignment['id']) + '/publish', {})
    return assignment


def setup_fixtures(playwright):
    with login_api(playwright, 'teacher1') as teacher, login_api(playwright, 'student1') as learner:
        who = api(learner, '/me')
        course = api(teacher, '/courses')[0]
        chapter = api(teacher, '/courses/' + str(course['id']) + '/chapters')[0]
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        suffix = now.strftime('%H%M%S')
        group = api(teacher, '/classes', {'courseId': course['id'], 'name': '阶段 5 验收班 ' + suffix})
        api(teacher, '/classes/' + str(group['id']) + '/students', {'studentId': who['id']})
        problem = api(teacher, '/problems', {
            'title': '异步求和', 'statement': '输入两个整数，输出两数之和。', 'difficulty': 1,
            'visibility': 'class', 'timeLimitMs': 8000, 'memoryLimitKb': 65536, 'tags': ['数学'],
            'samples': [{'input': '1 2', 'output': '3'}],
            'hiddenTestCases': [{'input': '21 22', 'output': '43'}, {'input': '7 8', 'output': '15'}]
        })
        assignment = new_assignment(teacher, group['id'], chapter['id'], problem['id'],
                                    '阶段 5 异步判题作业 ' + suffix, (now + timedelta(hours=3)).isoformat(), True)
        due = new_assignment(teacher, group['id'], chapter['id'], problem['id'],
                             '阶段 5 已截止作业 ' + suffix, (now - timedelta(hours=3)).isoformat(), True)
        draft = new_assignment(teacher, group['id'], chapter['id'], problem['id'],
                               '阶段 5 教师草稿 ' + suffix, (now + timedelta(hours=3)).isoformat(), False)
        return problem, assignment, due, draft


def snapshot(page, name):
    SCREENSHOTS.mkdir(exist_ok=True, parents=True)
    page.screenshot(path=SCREENSHOTS / name, full_page=True)


def submit(page, code, expected=200):
    page.get_by_label('源代码').fill(code)
    with page.expect_response(lambda res: urlsplit(res.url).path == '/api/submissions'
                              and res.request.method == 'POST', timeout=15000) as captured:
        page.get_by_role('button', name='提交代码', exact=True).click()
    response = captured.value
    assert response.status == expected, (response.status, response.text())
    return response


def check_navigation(page):
    expect(page.get_by_role('heading', name='我的课程')).to_be_visible()
    expect(page.get_by_text('计算机 1 班', exact=False).first).to_be_visible()
    expect(page.get_by_text('动态规划第一次作业').first).to_be_visible()
    snapshot(page, 'stage5-courses.png')
    page.get_by_role('link', name='算法设计与分析', exact=True).click()
    page.get_by_role('link', name='动态规划基础', exact=True).click()
    expect(page.get_by_role('heading', name='知识点')).to_be_visible()
    page.get_by_role('link', name='最优子结构', exact=True).click()
    expect(page.get_by_role('link', name='A+B Problem', exact=True)).to_be_visible()
    expect(page.get_by_role('link', name='判断奇数', exact=True)).to_have_count(0)
    page.get_by_role('link', name='状态转移', exact=True).click()
    expect(page.get_by_role('link', name='判断奇数', exact=True)).to_be_visible()
    expect(page.get_by_role('link', name='A+B Problem', exact=True)).to_have_count(0)
    say('PASS browser course/class/assignment overview and two real knowledge-point filters')


def check_normal(playwright, browser):
    with login_api(playwright) as plain:
        health = api(plain, '/health')
        assert all(health[item] == 'UP' for item in ('database', 'mongodb', 'redis', 'rabbitmq')), health
        say('Middleware ' + str(health))
    problem, assignment, due, draft = setup_fixtures(playwright)
    page = browser.new_page(viewport={'width': 1330, 'height': 1000})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    observed_gets = []
    page.on('request', lambda req: observed_gets.append(urlsplit(req.url).path) if req.method == 'GET' else None)
    login_page(page)
    check_navigation(page)

    page.get_by_role('link', name='课程作业', exact=True).click()
    expect(page.get_by_text(draft['title'], exact=True)).to_have_count(0)
    page.get_by_role('link', name=due['title'], exact=True).click()
    expect(page.get_by_text('作业已截止，继续练习的提交单独记录。')).to_be_visible()
    page.get_by_role('link', name=problem['title'], exact=True).click()
    expect(page.get_by_role('button', name='提交课后练习')).to_be_enabled()
    with login_api(playwright, 'student1') as learner, login_api(playwright, 'student2') as outsider:
        api(learner, '/assignments/' + str(draft['id']), expected=404)
        api(learner, '/problems/' + str(problem['id']), expected=404)
        api(outsider, '/assignments/' + str(assignment['id']), expected=403)
        api(learner, '/submissions', {
            'problemId': problem['id'], 'assignmentId': due['id'], 'code': ANSWER
        }, expected=409)
    say('PASS browser closed assignment and real private-class/draft/submission authorization')

    page.get_by_role('link', name='课程作业', exact=True).click()
    page.get_by_role('link', name=assignment['title'], exact=True).click()
    expect(page.get_by_text('已通过 0 / 1 题', exact=True)).to_be_visible()
    page.get_by_role('link', name=problem['title'], exact=True).click()
    expect(page.get_by_text('作业 · ' + assignment['title'], exact=True)).to_be_visible()
    posted = submit(page, SLOW_ANSWER)
    sub_id = posted.json()['data']['id']
    assert posted.request.post_data_json['assignmentId'] == assignment['id']
    expect(page.get_by_text('PENDING · 等待判题', exact=True)).to_be_visible()
    expect(page.get_by_text('RUNNING · 正在判题', exact=True)).to_be_visible(timeout=20000)
    status_path = '/api/submissions/' + str(sub_id)
    page.get_by_role('link', name='我的课程', exact=True).click()
    expect(page.get_by_role('heading', name='我的课程')).to_be_visible()
    abandoned = observed_gets.count(status_path)
    page.wait_for_timeout(2700)
    assert observed_gets.count(status_path) == abandoned
    page.go_back()
    expect(page.get_by_text('提交 #' + str(sub_id), exact=True)).to_be_visible(timeout=12000)
    page.reload(wait_until='domcontentloaded')
    expect(page.get_by_text('AC · 答案正确', exact=True)).to_be_visible(timeout=30000)
    expect(page.get_by_role('heading', name='判题诊断')).to_be_visible(timeout=16000)
    expect(page.get_by_text('已执行公开样例 · 通过 1 / 1', exact=True)).to_be_visible()
    expect(page.get_by_text('公开样例 2', exact=True)).to_have_count(0)
    expect(page.get_by_text('公开样例 3', exact=True)).to_have_count(0)
    expect(page.get_by_text('耗时 ', exact=False).first).to_be_visible()
    expect(page.get_by_text('内存 ', exact=False).first).to_be_visible()
    expect(page.get_by_label('源代码')).to_have_value(SLOW_ANSWER)
    snapshot(page, 'stage5-judgment.png')
    final = observed_gets.count(status_path)
    page.wait_for_timeout(2700)
    assert observed_gets.count(status_path) == final
    say(f'PASS browser PENDING → RUNNING → AC, navigation cancels polling, refresh resumes, final stops '
        f'polling; real public MongoDB diagnostic submission={sub_id} assignment={assignment["id"]}')

    page.get_by_role('link', name='课程作业', exact=True).click()
    page.get_by_role('link', name=assignment['title'], exact=True).click()
    expect(page.get_by_text('已通过 1 / 1 题', exact=True)).to_be_visible()
    snapshot(page, 'stage5-assignment.png')
    page.get_by_role('link', name='查看本作业提交', exact=True).click()
    page.locator('select[name="status"]').select_option('AC')
    page.get_by_role('button', name='筛选', exact=True).click()
    expect(page.get_by_role('link', name='#' + str(sub_id), exact=True)).to_be_visible()
    page.reload(wait_until='domcontentloaded')
    page.get_by_role('link', name='#' + str(sub_id), exact=True).click()
    expect(page.get_by_text('提交编号 #' + str(sub_id), exact=True)).to_be_visible()
    expect(page.get_by_role('heading', name='正式判题结果')).to_be_visible()
    expect(page.locator('.submission-metrics')).to_contain_text('上限 8000 ms')
    expect(page.locator('.submission-metrics')).to_contain_text('上限 65536 KB')
    expect(page.locator('pre')).to_have_text(SLOW_ANSWER)
    say(f'PASS browser assignment progress 1/1 and filtered submission history survives reload submission={sub_id}')

    page.get_by_role('link', name='题库练习', exact=True).click()
    page.get_by_label('关键词').fill('判断奇数')
    page.get_by_role('button', name='筛选', exact=True).click()
    page.get_by_role('link', name='判断奇数', exact=True).click()
    expect(page.get_by_text('自主练习', exact=True)).to_be_visible()
    wrong = submit(page, 'print("wrong")')
    assert 'assignmentId' not in wrong.request.post_data_json
    wrong_id = wrong.json()['data']['id']
    expect(page.get_by_text('WA · 答案错误', exact=True)).to_be_visible(timeout=30000)
    with login_api(playwright, 'student1') as learner:
        record = api(learner, '/submissions/' + str(wrong_id))
        assert record['isPractice'] is True and 'assignmentId' not in record, record
    page.set_viewport_size({'width': 390, 'height': 840})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.evaluate('localStorage.setItem("oj_token","invalid-session")')
    page.get_by_role('link', name='我的课程', exact=True).click()
    expect(page.get_by_role('heading', name='学生登录')).to_be_visible()
    expect(page.get_by_text('登录已过期，请重新登录。')).to_be_visible()
    assert not errors, errors
    say(f'PASS browser real practice WA submission={wrong_id}, 390px viewport, HTTP 401 session reset')
    page.close()


def check_fault(browser, status):
    page = browser.new_page(viewport={'width': 1100, 'height': 850})
    login_page(page, target='#problem/1')
    code = '# 保留本地草稿\n' + ANSWER
    response = submit(page, code, expected=status)
    try:
        if status == 429:
            retry = int(response.headers['retry-after'])
            assert 0 < retry <= 60, retry
            expect(page.get_by_text('提交频率过高', exact=False)).to_be_visible()
            expect(page.get_by_role('button', name='秒后可提交', exact=False)).to_be_disabled()
            snapshot(page, 'stage5-rate-limit.png')
            say(f'PASS browser real Redis HTTP 429 Retry-After={retry}s, submission button countdown')
        else:
            expect(page.get_by_text('判题服务暂时不可用，请稍后手动重试。')).to_be_visible()
            say('PASS browser real Redis offline HTTP 503 with manual retry notice')
        expect(page.get_by_label('源代码')).to_have_value(code)
        page.reload(wait_until='domcontentloaded')
        expect(page.get_by_label('源代码')).to_have_value(code)
        say(f'PASS browser code draft persists after HTTP {status} and reload')
    finally:
        page.close()


def check_diagnostic_outage(browser):
    page = browser.new_page(viewport={'width': 1100, 'height': 850})
    login_page(page, username='student2', target='#problem/1')
    submitted = submit(page, ANSWER).json()['data']['id']
    expect(page.get_by_text('AC · 答案正确', exact=True)).to_be_visible(timeout=30000)
    expect(page.get_by_text('诊断报告暂不可用，正式结果已显示。')).to_be_visible(timeout=15000)
    say(f'PASS browser official AC remains visible during real MongoDB outage submission={submitted}')
    page.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('scenario', choices=('normal', 'rate-limit', 'redis-outage', 'mongodb-outage'))
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        say(f'Chromium {browser.version} scenario={args.scenario}')
        if args.scenario == 'normal':
            check_normal(playwright, browser)
        elif args.scenario == 'mongodb-outage':
            check_diagnostic_outage(browser)
        else:
            check_fault(browser, 429 if args.scenario == 'rate-limit' else 503)
        browser.close()


if __name__ == '__main__':
    main()
