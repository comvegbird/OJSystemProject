"""Chromium acceptance for the student workspace: editor keys, copy, theme and mistake stats.

Run from the host against a local stack:

    python deploy/verify-student-workspace.py

Inside a Compose network set OJ_BROWSER_BASE=http://backend:8080. Screenshots are written
only when OJ_BROWSER_EVIDENCE points at a directory. Every run creates one real submission,
so point it at a development stack rather than shared data.
"""
import os
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


BASE = os.environ.get('OJ_BROWSER_BASE', 'http://127.0.0.1:8080')
EVIDENCE = os.environ.get('OJ_BROWSER_EVIDENCE')
PASSWORD = '123456'
ANSWER = 'print(sum(map(int, input().split())))'


def say(message):
    print(message, flush=True)


def api(request, path, body=None):
    response = request.get('/api' + path) if body is None else request.post('/api' + path, data=body)
    assert response.status == 200, (path, response.status, response.text())
    return (response.json() or {}).get('data')


@contextmanager
def login_api(playwright, username):
    request = playwright.request.new_context(base_url=BASE)
    try:
        token = api(request, '/auth/login', {'username': username, 'password': PASSWORD})['token']
        request.dispose()
        request = playwright.request.new_context(base_url=BASE, extra_http_headers={'Authorization': 'Bearer ' + token})
        yield request
    finally:
        request.dispose()


def snapshot(page, name):
    if not EVIDENCE:
        return
    directory = Path(EVIDENCE)
    directory.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=directory / name, full_page=True)


def login_page(page, username, path='/ui/'):
    page.goto(BASE + path, wait_until='domcontentloaded')
    page.fill('input[name=username]', username)
    page.fill('input[name=password]', PASSWORD)
    page.click('#login-form button, #staff-login-form button')
    page.wait_for_selector('#navigation:not([hidden]), #staff-nav:not([hidden])', timeout=15000)


def check_theme(page):
    page.goto(BASE + '/ui/', wait_until='domcontentloaded')
    before = page.evaluate('() => document.documentElement.dataset.theme')
    page.click('#theme-toggle')
    after = page.evaluate('() => document.documentElement.dataset.theme')
    assert before != after, before
    page.reload(wait_until='domcontentloaded')
    assert page.evaluate('() => document.documentElement.dataset.theme') == after
    say(f'PASS theme toggle switches {before} -> {after} and survives reload')


def check_editor(page):
    page.goto(BASE + '/ui/#problem/1', wait_until='domcontentloaded')
    source = page.get_by_label('源代码')
    source.click()
    page.keyboard.type('print(1)')
    page.keyboard.press('Tab')
    expect(source).to_have_value('print(1)    ')
    source.fill('    print(1)')
    page.keyboard.press('End')
    page.keyboard.press('Shift+Tab')
    expect(source).to_have_value('print(1)')
    source.fill('a = 1\nb = 2')
    page.evaluate("() => document.querySelector('#source').setSelectionRange(1, 9)")
    page.keyboard.press('Tab')
    expect(source).to_have_value('    a = 1\n    b = 2')
    page.keyboard.press('Escape')
    assert page.evaluate("() => document.activeElement.id") != 'source'
    say('PASS editor Tab / Shift+Tab indent, multi-line selection and Escape focus exit')


def check_submit_and_copy(page):
    page.goto(BASE + '/ui/#problem/1', wait_until='domcontentloaded')
    page.get_by_label('源代码').fill(ANSWER)
    with page.expect_response(lambda res: urlsplit(res.url).path == '/api/submissions'
                              and res.request.method == 'POST', timeout=15000) as captured:
        page.keyboard.press('Control+Enter')
    assert captured.value.status == 200, captured.value.text()
    submission = captured.value.json()['data']['id']
    expect(page.get_by_text('AC · 答案正确', exact=True)).to_be_visible(timeout=60000)
    page.wait_for_function("""() => {
        const box = document.querySelector('.verdict').getBoundingClientRect();
        return box.top >= 0 && box.bottom <= window.innerHeight;
    }""", timeout=15000)
    page.goto(BASE + '/ui/#submission/' + str(submission), wait_until='domcontentloaded')
    page.click('.copy-button')
    expect(page.locator('.copy-button')).to_have_text('已复制')
    say(f'PASS Ctrl+Enter submission={submission} verdict in view and copy button confirms')


def check_mistake_stats(playwright, browser, username):
    with login_api(playwright, username) as student:
        stats = api(student, '/me/mistakes/stats?days=30')
    totals = stats['totals']
    context = browser.new_context(viewport={'width': 1430, 'height': 900})
    page = context.new_page()
    login_page(page, username)
    page.goto(BASE + '/ui/#mistakes', wait_until='domcontentloaded')
    page.wait_for_selector('.pending-count')
    assert page.locator('.pending-count strong').inner_text() == str(totals['open'])
    assert not page.locator('.stat-row').is_visible()
    assert page.locator('.review-advice').count() == int(totals['open'] > 0)
    topics = sorted((item for item in stats['knowledgePoints'] if item['open']),
                    key=lambda item: item['open'], reverse=True)
    if topics:
        assert page.locator('.review-advice a').get_attribute('href') == (
            f"#mistakes?state=OPEN&knowledgePointId={topics[0]['id']}")
    page.locator('.mistake-details summary').click()
    page.wait_for_selector('.stat-row')
    rate = round(totals['corrected'] / totals['mistakes'] * 100) if totals['mistakes'] else 0
    tiles = dict(page.eval_on_selector_all(
        '.stat', "els => els.map(e => [e.querySelector('span').textContent, e.querySelector('strong').textContent])"))
    assert tiles == {'待订正': str(totals['open']), '已订正': str(totals['corrected']), '订正率': str(rate) + '%',
                     '失败提交': str(totals['failures']), '涉及知识点': str(totals['knowledgePoints'])}, tiles
    assert page.locator('.donut').count() == (1 if totals['failures'] >= 3 else 0)
    assert page.locator('.line-chart').count() == (1 if totals['submissions'] else 0)
    assert page.locator('.bars li').count() == min(8, len(stats['knowledgePoints']))
    if totals['failures'] >= 3:
        counts = page.eval_on_selector_all(
            '.donut-row .chart-legend li', "els => els.map(e => e.querySelectorAll('span')[2].textContent.split(' 次')[0])")
        assert counts == [str(item['count']) for item in stats['verdicts']], counts
    snapshot(page, f'student-workspace-{username}.png')
    context.close()
    say(f'PASS mistake stats for {username}: {tiles}')


def check_workspace(browser, path, username, routes):
    context = browser.new_context(viewport={'width': 1430, 'height': 900}, color_scheme='dark')
    page = context.new_page()
    problems = []
    page.on('console', lambda message: problems.append(message.text) if message.type == 'error' else None)
    page.on('pageerror', lambda error: problems.append(str(error)))
    login_page(page, username, path)
    assert page.evaluate('() => document.documentElement.dataset.theme') == 'dark'
    for route in routes:
        page.goto(BASE + path + route, wait_until='domcontentloaded')
        page.wait_for_selector('#workspace *, #staff-view *', timeout=15000)
    assert page.evaluate('() => document.documentElement.scrollWidth <= window.innerWidth')
    assert not problems, problems[:3]
    context.close()
    say(f'PASS {path or "student"} dark theme across {len(routes)} routes without console errors')


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        say(f'Chromium {browser.version} base={BASE}')
        context = browser.new_context(viewport={'width': 1430, 'height': 900},
                                      permissions=['clipboard-read', 'clipboard-write'])
        page = context.new_page()
        login_page(page, 'student1')
        check_theme(page)
        check_editor(page)
        check_submit_and_copy(page)
        context.close()
        check_mistake_stats(playwright, browser, 'student1')
        check_mistake_stats(playwright, browser, 'student2')
        check_workspace(browser, '/ui/', 'student1',
                        ['#home', '#courses', '#assignments', '#problems', '#records', '#mistakes'])
        check_workspace(browser, '/ui/teacher/', 'teacher1', ['#courses', '#classes', '#problems', '#assignments'])
        check_workspace(browser, '/ui/admin/', 'admin', ['#users', '#submissions', '#courses'])
        browser.close()


if __name__ == '__main__':
    main()
