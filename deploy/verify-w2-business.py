"""Check the W2 teaching flow across real teacher/admin APIs and the student browser."""
import argparse
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import runpy
from urllib.error import HTTPError
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright


os.environ['OJ_BROWSER_BASE'] = 'http://127.0.0.1:28080'
check = runpy.run_path(str(Path(__file__).with_name('verify-w2-reliability.py')))
browser_check = runpy.run_path(str(Path(__file__).with_name('verify-w2-stage5.py')))
api, login, sql, record, wait_for = (check[name] for name in ('api', 'login', 'sql', 'record', 'wait_for'))


def call(path, headers, method='GET', body=None, expected=200):
    try:
        result = api(path, headers=headers, method=method, body=body, expected=expected)
    except HTTPError as exc:
        record('unexpected HTTP', method=method, path=path, expected=expected, actual=exc.code)
        raise
    record('HTTP', method=method, path=path, status=expected)
    return result


def role_page(browser, username, output):
    page = browser.new_page()
    try:
        page.goto(os.environ['OJ_BROWSER_BASE'] + '/ui/')
        page.get_by_label('用户名').fill(username)
        page.get_by_label('密码').fill(browser_check['PASSWORD'])
        with page.expect_response(lambda response: response.url.endswith('/api/auth/login')) as login_response:
            page.get_by_role('button', name='登录', exact=True).click()
        assert login_response.value.status == 200
        expect(page.get_by_text('请使用学生账号登录。', exact=True)).to_be_visible()
        assert not page.evaluate('localStorage.getItem("oj_token")')
        page.screenshot(path=output / f'{username}-student-login.png')
        record('student portal excludes other role', username=username, backend_role=login_response.value.json()['data']['user']['role'])
    finally:
        page.close()


def run(browser, output):
    tag = uuid4().hex[:8]
    teacher, student, outsider, admin = map(login, ('teacher1', 'student1', 'student2', 'admin'))
    other_name = 'w2teacher-' + tag
    sql(f"INSERT INTO app_user(username,password_hash,display_name,role,status) SELECT '{other_name}',"
        f"password_hash,'{other_name}',role,status FROM app_user WHERE username='teacher1'")
    other_teacher = login(other_name)
    assert call('/me', teacher)['role'] == 'TEACHER'
    assert call('/me', admin)['role'] == 'ADMIN'
    course = call('/courses', teacher)[0]
    chapter = call('/chapters', teacher, 'POST', {'courseId': course['id'], 'title': 'W2 联调章节 ' + tag})
    point = call('/knowledge-points', teacher, 'POST', {'chapterId': chapter['id'], 'title': 'W2 联调知识点 ' + tag})
    group = call('/classes', teacher, 'POST', {'courseId': course['id'], 'name': 'W2 联调班 ' + tag})
    group_path = f"/classes/{group['id']}"
    student_id = call('/me', student)['id']
    call(group_path + '/students', teacher, 'POST', {'studentId': student_id})
    assert any(row['id'] == student_id for row in call(group_path + '/students', admin))
    payload = {'title': 'W2 联调求和 ' + tag, 'statement': '输入两个整数并输出两者之和。',
               'difficulty': 1, 'visibility': 'class', 'timeLimitMs': 8000, 'memoryLimitKb': 65536,
               'samples': [{'input': '1 2', 'output': '3'}],
               'hiddenTestCases': [{'input': '21 22', 'output': '43'}, {'input': '7 8', 'output': '15'}]}
    call('/problems', student, 'POST', payload, expected=403)
    problem = call('/problems', teacher, 'POST', payload)
    problem_path = f"/problems/{problem['id']}"
    call(problem_path + '/knowledge-points', teacher, 'PUT', {'knowledgePointIds': [point['id']]})
    assert call(problem_path, admin)['hiddenTestCaseCount'] == 2
    call(problem_path, student, expected=404)
    due = (datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=1)).isoformat(timespec='seconds')
    assignment = call('/assignments', teacher, 'POST', {'classId': group['id'], 'chapterId': chapter['id'],
                      'title': 'W2 联调作业 ' + tag, 'problemIds': [problem['id']], 'deadline': due})
    assert assignment['status'] == 'DRAFT'
    assignment_path = f"/assignments/{assignment['id']}"
    call(assignment_path, student, expected=404)
    assert call(assignment_path + '/publish', teacher, 'POST')['status'] == 'PUBLISHED'
    call(assignment_path, outsider, expected=403)
    assert call(assignment_path, admin)['id'] == assignment['id']
    assert call(problem_path + f"?assignmentId={assignment['id']}", student)['samples'][0]['input'] == '1 2'

    page = browser.new_page(viewport={'width': 1300, 'height': 950})
    try:
        browser_check['login_page'](page)
        page.get_by_role('link', name='课程作业', exact=True).click()
        page.get_by_role('link', name=assignment['title'], exact=True).click()
        page.get_by_role('link', name=problem['title'], exact=True).click()
        posted = browser_check['submit'](page, browser_check['SLOW_ANSWER'])
        created = posted.json()['data']
        assert posted.request.post_data_json['assignmentId'] == assignment['id'] and created['status'] == 'PENDING'
        expect(page.get_by_text('RUNNING · 正在判题', exact=True)).to_be_visible(timeout=20000)
        expect(page.get_by_text('AC · 答案正确', exact=True)).to_be_visible(timeout=35000)
        expect(page.get_by_role('heading', name='判题诊断')).to_be_visible(timeout=16000)
        page.screenshot(path=output / 'student-verdict.png')
        page.get_by_role('link', name='课程作业', exact=True).click()
        page.get_by_role('link', name=assignment['title'], exact=True).click()
        expect(page.get_by_text('已通过 1 / 1 题', exact=True)).to_be_visible()
        page.get_by_role('link', name='查看本作业提交', exact=True).click()
        expect(page.get_by_role('link', name='#' + str(created['id']), exact=True)).to_be_visible()
        page.screenshot(path=output / 'student-history.png')
    finally:
        page.close()

    detail = f"/submissions/{created['id']}"
    assert call(detail, teacher)['status'] == call(detail, admin)['status'] == 'AC'
    call(detail, other_teacher, expected=403)
    call(detail, outsider, expected=403)
    for headers, case_count in ((student, 1), (teacher, 3), (admin, 3)):
        diagnostic = wait_for('diagnostics', lambda: api(detail + '/diagnostics', headers=headers))
        assert len(diagnostic['testCases']) == case_count and diagnostic['judgeResult'] == 'AC'
    call(detail + '/diagnostics', other_teacher, expected=403)
    stats = call(assignment_path + '/statistics', teacher)
    assert [stats[key] for key in ('studentCount', 'submissionCount', 'acceptedStudents')] == [1, 1, 1], stats
    assert call(assignment_path + '/statistics', admin) == stats
    call(assignment_path + '/statistics', other_teacher, expected=403)
    assert call(f"/me/submissions?assignmentId={assignment['id']}", student)['total'] == 1
    call(assignment_path + '/submissions', teacher, expected=404)
    call('/admin/users', admin, expected=404)
    call('/admin/submissions', admin, expected=404)
    role_page(browser, 'teacher1', output)
    role_page(browser, 'admin', output)
    record('PASS verified teaching flow and observed route gaps', assignment=assignment['id'], problem=problem['id'],
           submission=created['id'], statistics=stats)


def statistics_story():
    """W2 demo: two problems, two classmates, one completes both, and an outsider is denied."""
    tag = uuid4().hex[:8]
    teacher = login('teacher1')
    students = [f'w2story-{tag}-{number}' for number in range(3)]
    for username in students:
        sql(f"INSERT INTO app_user(username,password_hash,display_name,role,status) SELECT '{username}',"
            f"password_hash,'{username}',role,status FROM app_user WHERE username='student1'")
    first, second, outsider = map(login, students)
    course = call('/courses', teacher)[0]
    chapter = call(f"/courses/{course['id']}/chapters", teacher)[0]
    group = call('/classes', teacher, 'POST', {'courseId': course['id'], 'name': 'W2 statistics ' + tag})
    for headers in (first, second):
        call(f"/classes/{group['id']}/students", teacher, 'POST', {'studentId': call('/me', headers)['id']})
    problem_ids = [1, 2]
    assignment = call('/assignments', teacher, 'POST', {'classId': group['id'], 'chapterId': chapter['id'],
                      'title': 'W2 statistics ' + tag, 'problemIds': problem_ids})
    path = f"/assignments/{assignment['id']}"
    call(path + '/publish', teacher, 'POST')
    call(path, outsider, expected=403)
    expected = []
    sequence = ((first, 1, check['ANSWER'], 0), (first, 1, check['ANSWER'], 0),
                (first, 2, "print('YES' if int(input()) % 2 else 'NO')", 1),
                (second, 1, check['ANSWER'], 1))
    for index, (headers, problem, code, complete) in enumerate(sequence, 1):
        created = call('/submissions', headers, 'POST', {'problemId': problem, 'assignmentId': assignment['id'],
                                                         'language': 'python', 'code': code})
        check['verdict'](headers, created['id'], 'AC')
        stats = call(path + '/statistics', teacher)
        wanted = {'studentCount': 2, 'submissionCount': index, 'acceptedStudents': complete,
                  'acceptanceRate': complete * 50.0}
        matched = all(stats[key] == value for key, value in wanted.items())
        record('statistics story checkpoint', submission=created['id'], stats=stats, expected=wanted, matched=matched)
        expected.append(matched)
    assert call(path, first)['problemProgress'] == {'1': 'AC', '2': 'AC'}
    assert call(path, second)['problemProgress'] == {'1': 'AC'}
    left = call('/me', first)['id']
    call(f"/classes/{group['id']}/students/{left}", teacher, 'DELETE')
    stats = call(path + '/statistics', teacher)
    wanted = {'studentCount': 1, 'submissionCount': 4, 'acceptedStudents': 0, 'acceptanceRate': 0.0}
    matched = all(stats[key] == value for key, value in wanted.items())
    record('statistics after member removal', stats=stats, expected=wanted, matched=matched)
    expected.append(matched)
    assert all(expected), 'Statistics must count members who passed every assigned problem'
    record('PASS W2 two-problem statistics story', assignment=assignment['id'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--channel', default='chrome')
    parser.add_argument('--statistics-story', action='store_true')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    check['check_project']()
    check['healthy']()
    if args.statistics_story:
        statistics_story()
    else:
        with sync_playwright() as playwright, playwright.chromium.launch(channel=args.channel) as browser:
            run(browser, args.output)


if __name__ == '__main__':
    main()
