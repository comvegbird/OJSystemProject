"""Read-only browser smoke test of the existing three workspaces."""
import argparse
import json
import os
from pathlib import Path
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).resolve().parent


def login(page, base, path, username, password):
    page.goto(base.rstrip('/') + path)
    page.get_by_label('用户名').fill(username)
    page.get_by_label('密码').fill(password)
    page.get_by_role('button', name='登录', exact=True).click()
    page.locator('#staff-workspace' if path != '/ui/' else '#workspace').wait_for(state='visible', timeout=20000)


def paginate_at_five(route):
    request = route.request
    parts = urlsplit(request.url)
    if parts.path == '/api/problems' and request.method == 'GET':
        query = dict(parse_qsl(parts.query))
        query['pageSize'] = '5'
        route.continue_(url=urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment)))
    else:
        route.continue_()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:28188')
    parser.add_argument('--output', type=Path, default=HERE / 'generated' / 'ui')
    parser.add_argument('--evidence', type=Path, default=HERE / 'generated' / 'demo-evidence.json')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    evidence = json.loads(args.evidence.read_text(encoding='utf-8'))
    if evidence['base'].rstrip('/') != args.base.rstrip('/'):
        raise RuntimeError('Evidence was generated against a different base URL')
    assignment_id = evidence['assignments'][0]
    demo_password = os.environ['OJ_DEMO_PASSWORD']
    teacher_password = os.environ['OJ_TEACHER_PASSWORD']
    admin_password = os.environ['OJ_ADMIN_PASSWORD']
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel='chrome', headless=True)
        context = browser.new_context(viewport={'width': 1440, 'height': 950})
        page = context.new_page()
        page.route('**/api/problems?*', paginate_at_five)
        login(page, args.base, '/ui/', 'course_demo_s01', demo_password)
        page.locator('#navigation a[href="#problems"]').click()
        expect(page.get_by_role('heading', name='题库', exact=True)).to_be_visible()
        page.get_by_role('link', name='下一页', exact=True).click()
        expect(page.get_by_text(re.compile(r'^第 2 / \d+ 页$'))).to_be_visible()
        page.get_by_label('关键词').fill('连续区间最大和')
        page.locator('form.filters select[name="difficulty"]').select_option('2')
        page.locator('form.filters input[name="tag"]').fill('动态规划')
        page.get_by_role('button', name='筛选', exact=True).click()
        title = page.get_by_role('link', name='连续区间最大和', exact=True)
        expect(title).to_be_visible()
        page.screenshot(path=str(args.output / 'student-filter.png'), full_page=True)
        title.click()
        expect(page.get_by_role('heading', name='公开样例')).to_be_visible()
        assert page.locator('details summary').count() == 3
        page.screenshot(path=str(args.output / 'student-problem.png'), full_page=True)
        page.locator('#navigation a[href="#mistakes"]').click()
        expect(page.get_by_text('序列的数值跨度', exact=True)).to_be_visible()
        page.screenshot(path=str(args.output / 'student-mistakes.png'), full_page=True)
        context.close()

        context = browser.new_context(viewport={'width': 1440, 'height': 950})
        page = context.new_page()
        login(page, args.base, '/ui/teacher/', 'teacher1', teacher_password)
        page.goto(args.base.rstrip('/') + '/ui/teacher/#problems')
        page.get_by_role('button', name='新建题目', exact=True).click()
        dialog = page.get_by_role('dialog')
        dialog.get_by_role('button', name='添加隐藏测试', exact=True).click()
        hidden = dialog.locator('fieldset').filter(has_text='隐藏测试')
        assert hidden.locator('textarea[name="input"]').get_attribute('maxlength') == '500000'
        dialog.get_by_role('button', name='关闭弹窗').click()
        page.goto(args.base.rstrip('/') + f'/ui/teacher/#assignments/{assignment_id}')
        expect(page.get_by_role('heading', name='【演示】课程题库练习 1')).to_be_visible()
        expect(page.get_by_text('【演示】算法学生1', exact=False).first).to_be_visible()
        expect(page.get_by_text('历史提交', exact=True)).to_be_visible()
        page.screenshot(path=str(args.output / 'teacher-assignment.png'), full_page=True)
        context.close()

        context = browser.new_context(viewport={'width': 1440, 'height': 950})
        page = context.new_page()
        login(page, args.base, '/ui/admin/', 'admin', admin_password)
        page.get_by_label('姓名或用户名').fill('course_demo_s01')
        page.get_by_role('button', name='筛选', exact=True).click()
        expect(page.get_by_text('course_demo_s01', exact=True)).to_be_visible()
        page.screenshot(path=str(args.output / 'admin-user.png'), full_page=True)
        page.get_by_role('link', name='判题记录', exact=True).click()
        page.get_by_label('姓名、用户名或题目').fill('course_demo_s01')
        page.get_by_role('button', name='筛选', exact=True).click()
        expect(page.get_by_role('cell', name='答案错误 WA', exact=True).first).to_be_visible()
        page.screenshot(path=str(args.output / 'admin-submissions.png'), full_page=True)
        context.close()
        browser.close()
    print('PASS student browsing/filtering/pagination/detail/mistakes; teacher assignment; admin users/submissions')
    print('Pagination uses a five-row API response in this test to exercise page navigation.')


if __name__ == '__main__':
    main()
