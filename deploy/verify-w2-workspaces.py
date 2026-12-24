"""Verify three workspaces against a disposable W2 Compose deployment using real Chrome."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright


SUM_TITLE = '两数求和'
ODD_TITLE = '奇偶判断'
CORRECT = "import time\ntime.sleep(0.7)\nprint(sum(map(int, input().split())))"
ODD = "print('YES' if int(input()) % 2 else 'NO')"
WRONG = "print(0)"
PASSWORD = '123456'


def log(event, **fields):
    print(json.dumps({'event': event, **fields}, ensure_ascii=False), flush=True)


def request(page, method, path, body=None, expected=200):
    token = page.evaluate("localStorage.getItem('oj_token')")
    response = page.request.fetch('/api' + path, method=method, data=body,
                                  headers={'Authorization': f'Bearer {token}'} if token else {})
    log('API', method=method, path=path, actual=response.status, expected=expected)
    assert response.status == expected, (path, response.status, response.text())
    return response.json().get('data') if response.ok else None


def expect_write(page, button, method, path, status=200):
    with page.expect_response(lambda r: r.request.method == method and urlsplit(r.url).path == '/api' + path) as info:
        button.click()
    response = info.value
    log('browser write', method=method, path=path, status=response.status)
    assert response.status == status, response.text()
    return response.json()['data'] if 'data' in response.json() else None


def login(browser, base, role, username):
    context = browser.new_context(base_url=base, viewport={'width': 1430, 'height': 1020},
                                  timezone_id='Asia/Shanghai', locale='zh-CN')
    page = context.new_page()
    page.on('pageerror', lambda error: log('browser script error', message=str(error)))
    page.goto('/ui/' + (role + '/' if role else ''))
    page.get_by_label('用户名', exact=True).fill(username)
    page.get_by_label('密码', exact=True).fill(PASSWORD)
    account = expect_write(page, page.get_by_role('button', name='登录', exact=True), 'POST', '/auth/login')['user']
    expect(page.locator('#staff-workspace' if role else '#workspace')).to_be_visible()
    return page, account


def submit_dialog(page, button, method, path, status=200):
    modal = page.get_by_role('dialog')
    result = expect_write(page, modal.get_by_role('button', name=button, exact=True), method, path, status)
    expect(modal).not_to_be_visible()
    return result


def check_submission(page, code, expected, assignment_id=None, observe_running=False, practice=False):
    page.get_by_label('源代码', exact=True).fill(code)
    button = '提交课后练习' if practice else '提交代码'
    created = expect_write(page, page.get_by_role('button', name=button, exact=True), 'POST', '/submissions')
    assert created['status'] == 'PENDING'
    if observe_running:
        expect(page.get_by_text('RUNNING · 正在判题', exact=True)).to_be_visible(timeout=16000)
    label = {'WA': '答案错误', 'AC': '答案正确'}[expected]
    expect(page.get_by_text(expected + ' · ' + label, exact=True)).to_be_visible(timeout=35000)
    expect(page.get_by_role('heading', name='判题诊断')).to_be_visible(timeout=16000)
    detail = request(page, 'GET', f"/submissions/{created['id']}")
    assert detail.get('assignmentId') == assignment_id and detail['status'] == expected
    assert detail['isPractice'] == (practice or assignment_id is None)
    log('real verdict', submission=created['id'], assignment=assignment_id, initial='PENDING',
        running_observed=observe_running, final=expected, practice=detail['isPractice'])
    return detail


def add_problem(page, title, parity=False, public=False):
    page.get_by_role('button', name='新建题目', exact=True).click()
    modal = page.get_by_role('dialog')
    modal.get_by_label('题目标题').fill(title)
    modal.get_by_label('题面').fill('读取一个整数，奇数输出 YES，否则输出 NO。' if parity else '读取两个整数，输出两数之和。')
    modal.get_by_label('可见范围').select_option('public' if public else 'class')
    modal.get_by_label('时限（ms）').fill('6000')
    modal.get_by_label('标签（用逗号分隔）').fill('基础，输入输出')
    modal.get_by_label('输入', exact=True).fill('3' if parity else '1 2')
    modal.get_by_label('预期输出', exact=True).fill('YES' if parity else '3')
    modal.get_by_role('button', name='添加隐藏测试', exact=True).click()
    modal.get_by_label('输入', exact=True).last.fill('4' if parity else '26 37')
    modal.get_by_label('预期输出', exact=True).last.fill('NO' if parity else '63')
    result = submit_dialog(page, '创建题目', 'POST', '/problems')
    assert result['hiddenTestCaseCount'] == 1
    return result


def run(browser, base, output):
    tag = uuid4().hex[:7]
    admin, admin_account = login(browser, base, 'admin', 'admin')
    teacher, _ = login(browser, base, 'teacher', 'teacher1')
    student, student_account = login(browser, base, '', 'student1')
    administrator_modal = admin.get_by_role('dialog')
    admin.get_by_role('button', name='新建账号', exact=True).click()
    second_name = 'w2-student-' + tag
    administrator_modal.get_by_label('用户名', exact=True).fill(second_name)
    administrator_modal.get_by_label('显示名').fill('验收同班同学')
    administrator_modal.get_by_label('初始密码').fill(PASSWORD)
    second = submit_dialog(admin, '创建账号', 'POST', '/admin/users', 201)
    admin.get_by_label('姓名或用户名').fill(second_name)
    admin.get_by_role('button', name='筛选', exact=True).click()
    second_row = admin.get_by_role('row').filter(has_text=second_name)
    expect(second_row).to_be_visible()
    second_row.get_by_role('button', name='管理权限').click()
    administrator_modal.get_by_label('状态', exact=True).select_option('DISABLED')
    submit_dialog(admin, '保存', 'PATCH', f"/admin/users/{second['id']}")
    expect(second_row.get_by_text('停用', exact=True)).to_be_visible()
    admin.screenshot(path=output / 'admin-users.png', full_page=True)
    second_row.get_by_role('button', name='管理权限').click()
    administrator_modal.get_by_label('状态', exact=True).select_option('ACTIVE')
    submit_dialog(admin, '保存', 'PATCH', f"/admin/users/{second['id']}")
    other_name = 'w2-teacher-' + tag
    other_teacher = request(admin, 'POST', '/admin/users', {'username': other_name, 'displayName': '验收班外教师',
                            'role': 'TEACHER', 'password': PASSWORD}, 201)
    outside_teacher, _ = login(browser, base, 'teacher', other_name)
    outside_student, _ = login(browser, base, '', 'student2')

    course = request(teacher, 'GET', '/courses')[0]
    admin.get_by_role('link', name='课程分配', exact=True).click()
    admin.get_by_role('link', name='管理章节').first.click()
    admin.get_by_role('button', name='新建章节').click()
    admin.get_by_label('章节标题').fill('验收章节 ' + tag)
    chapter = submit_dialog(admin, '保存', 'POST', '/chapters')
    row = admin.get_by_role('row').filter(has_text=chapter['title'])
    row.get_by_role('button', name='编辑章节').click()
    admin.get_by_label('排序', exact=True).fill('7')
    chapter = submit_dialog(admin, '保存', 'PUT', f"/chapters/{chapter['id']}")
    assert chapter['sortOrder'] == 7
    row.get_by_role('link', name='管理知识点').click()
    admin.get_by_role('button', name='新建知识点').click()
    admin.get_by_label('知识点标题').fill('条件与输入 ' + tag)
    point = submit_dialog(admin, '保存', 'POST', '/knowledge-points')
    admin.get_by_role('row').filter(has_text=point['title']).get_by_role('button', name='编辑知识点').click()
    admin.get_by_label('说明', exact=True).fill('练习读取输入与条件判断')
    point = submit_dialog(admin, '保存', 'PUT', f"/knowledge-points/{point['id']}")
    assert point['description']
    admin.screenshot(path=output / 'admin-knowledge.png')

    teacher.get_by_role('navigation').get_by_role('link', name='我的班级', exact=True).click()
    teacher.get_by_role('button', name='新建班级').click()
    teacher.get_by_label('班级名称').fill('验收班 ' + tag)
    group = submit_dialog(teacher, '保存', 'POST', '/classes')
    row = teacher.get_by_role('article').filter(has_text=group['name'])
    row.get_by_role('button', name='编辑班级').click()
    teacher.get_by_label('班级名称').fill('W2 验收班 ' + tag)
    group = submit_dialog(teacher, '保存', 'PUT', f"/classes/{group['id']}")
    teacher.get_by_role('link', name=group['name'], exact=True).click()
    teacher.get_by_role('link', name='班级成员').click()
    members = f"/classes/{group['id']}/students"
    for username in ('student1', second_name):
        teacher.get_by_role('button', name='添加学生').click()
        teacher.get_by_label('学生用户名').fill(username)
        submit_dialog(teacher, '添加', 'POST', members)
    request(student, 'GET', members, expected=403)

    teacher.get_by_role('link', name='题库', exact=True).click()
    first = add_problem(teacher, SUM_TITLE + ' ' + tag)
    other = add_problem(teacher, ODD_TITLE + ' ' + tag, parity=True, public=True)
    first_row = teacher.get_by_role('row').filter(has_text=first['title'])
    first_row.get_by_role('button', name=first['title'], exact=True).click()
    teacher.get_by_role('dialog').get_by_label('难度', exact=True).select_option('2')
    submit_dialog(teacher, '保存', 'PATCH', f"/problems/{first['id']}")
    first_row.get_by_role('button', name='测试用例').click()
    expect(teacher.get_by_role('dialog').get_by_label('输入', exact=True)).to_have_count(1)
    teacher.get_by_role('dialog').get_by_role('button', name='添加隐藏测试').click()
    teacher.get_by_role('dialog').get_by_label('输入', exact=True).last.fill('87 91')
    teacher.get_by_role('dialog').get_by_label('预期输出', exact=True).last.fill('178')
    teacher.screenshot(path=output / 'teacher-testcases.png')
    teacher.once('dialog', lambda dialog: dialog.accept())
    submit_dialog(teacher, '确认替换全部用例', 'PUT', f"/problems/{first['id']}/test-cases")
    first_row.get_by_text('更多', exact=True).click()
    first_row.get_by_role('button', name='关联知识点').click()
    teacher.get_by_role('checkbox', name=course['title'] + ' / ' + chapter['title'] + ' / ' + point['title']).check()
    submit_dialog(teacher, '保存', 'PUT', f"/problems/{first['id']}/knowledge-points")

    request(outside_teacher, 'GET', f"/problems/{first['id']}", expected=404)
    request(outside_teacher, 'POST', '/assignments', {'classId': group['id'], 'title': '越权测试',
            'problemIds': [first['id']]}, 403)
    admin.get_by_role('link', name='课程分配', exact=True).click()
    admin.get_by_role('button', name='新建课程').click()
    administrator_modal.get_by_label('课程代码').fill('VERIFY-' + tag)
    administrator_modal.get_by_label('课程名称').fill('另一门验收课程 ' + tag)
    administrator_modal.get_by_label('任课教师').select_option(str(other_teacher['id']))
    other_course = submit_dialog(admin, '保存', 'POST', '/admin/courses', 201)
    expect(admin.get_by_role('row').filter(has_text=other_course['code'])).to_be_visible()
    other_class = request(admin, 'POST', '/classes', {'courseId': other_course['id'], 'name': '班外验收班'})
    assert other_class['teacherId'] == other_teacher['id']
    request(outside_teacher, 'POST', '/assignments', {'classId': other_class['id'], 'title': '越权引用班级题',
            'problemIds': [first['id']]}, 400)
    request(student, 'GET', f"/problems/{first['id']}", expected=404)
    teacher.get_by_role('link', name='我的班级', exact=True).first.click()
    teacher.get_by_role('link', name=group['name'], exact=True).click()
    teacher.get_by_role('button', name='布置作业', exact=True).click()
    modal = teacher.get_by_role('dialog')
    modal.get_by_label('作业标题').fill('W2 两题验收作业 ' + tag)
    assert modal.get_by_label('班级', exact=True).input_value() == str(group['id'])
    modal.get_by_label('章节', exact=True).select_option(str(chapter['id']))
    due = datetime.now(timezone(timedelta(hours=8))) + timedelta(hours=2)
    modal.get_by_label('截止时间（浏览器本地时间）').fill(due.strftime('%Y-%m-%dT%H:%M'))
    for problem in (first, other):
        modal.get_by_label('搜索可用题目').fill(problem['title'])
        modal.get_by_role('button', name='查找题目').click()
        modal.get_by_role('button', name='选用 ' + problem['title'], exact=True).click()
    assignment = submit_dialog(teacher, '保存草稿', 'POST', '/assignments')
    path = f"/assignments/{assignment['id']}"
    request(student, 'GET', path, expected=404)
    teacher.get_by_role('link', name=assignment['title'], exact=True).click()
    teacher.get_by_role('button', name='编辑草稿').click()
    modal.get_by_label('说明', exact=True).fill('完成两题后计为作业完成。')
    assignment = submit_dialog(teacher, '保存草稿', 'PUT', path)
    teacher.get_by_role('button', name='发布作业', exact=True).click()
    submit_dialog(teacher, '确认发布', 'POST', path + '/publish')
    expect(teacher.get_by_text('已发布', exact=True)).to_be_visible()

    for user in (outside_teacher, outside_student):
        request(user, 'GET', path, expected=403)
        request(user, 'GET', path + '/submissions', expected=403)
        request(user, 'GET', '/admin/users', expected=403)
        request(user, 'GET', '/admin/submissions', expected=403)
    request(student, 'GET', path + '/statistics', expected=403)
    request(outside_student, 'POST', '/submissions', {'problemId': first['id'], 'assignmentId': assignment['id'], 'code': WRONG}, 403)
    hidden_attempt = request(student, 'GET', f"/problems/{first['id']}?assignmentId={assignment['id']}")
    assert 'hiddenTestCaseCount' not in hidden_attempt and '87 91' not in json.dumps(hidden_attempt)
    student.get_by_role('link', name='课程作业', exact=True).click()
    student.get_by_role('link', name=assignment['title'], exact=True).click()
    student.get_by_role('link', name=first['title'], exact=True).click()
    wrong = check_submission(student, WRONG, 'WA', assignment['id'])
    correct = check_submission(student, CORRECT, 'AC', assignment['id'], observe_running=True)
    partial = request(teacher, 'GET', path + '/statistics')
    assert partial['acceptedStudents'] == 0 and partial['submissionCount'] == 2
    student.get_by_role('link', name='返回作业', exact=False).click()
    student.get_by_role('link', name=other['title'], exact=True).click()
    odd = check_submission(student, ODD, 'AC', assignment['id'])
    student.screenshot(path=output / 'student-verdict.png', full_page=True)
    student.get_by_role('link', name='提交记录', exact=True).click()
    student.reload()
    for submission in (wrong, correct, odd):
        expect(student.get_by_role('link', name='#' + str(submission['id']), exact=True)).to_be_visible()
    student.screenshot(path=output / 'student-history.png', full_page=True)
    student.get_by_role('link', name='#' + str(wrong['id']), exact=True).click()
    expect(student.get_by_text('错题分析准备', exact=True)).to_be_visible()

    teacher.get_by_role('button', name='刷新数据').click()
    expect(teacher.get_by_text('50%', exact=True)).to_be_visible()
    teacher.screenshot(path=output / 'teacher-progress.png', full_page=True)
    teacher.get_by_label('判定', exact=True).select_option('WA')
    with teacher.expect_response(lambda r: '/api' + path + '/submissions?' in r.url and 'status=WA' in r.url):
        teacher.get_by_role('button', name='筛选', exact=True).click()
    expect(teacher.get_by_role('button', name='查看提交', exact=True)).to_have_count(1)
    teacher.get_by_role('button', name='查看提交', exact=True).click()
    expect(teacher.get_by_role('dialog').get_by_text('公开样例', exact=True)).to_be_visible()
    teacher.screenshot(path=output / 'teacher-submission.png')
    admin.get_by_role('link', name='判题记录', exact=True).click()
    admin.get_by_label('学生编号', exact=True).fill(str(student_account['id']))
    admin.get_by_label('题目编号', exact=True).fill(str(first['id']))
    admin.get_by_role('button', name='筛选', exact=True).click()
    admin.get_by_role('row').filter(has_text=first['title']).filter(has_text='通过 AC').get_by_role('button', name='查看提交').click()
    expect(admin.get_by_role('dialog').get_by_text('隐藏测试', exact=True)).to_be_visible()
    admin.screenshot(path=output / 'admin-diagnostics.png')

    sub_path = f"/submissions/{correct['id']}"
    for viewer in (outside_student, outside_teacher):
        request(viewer, 'GET', sub_path, expected=403)
        request(viewer, 'GET', sub_path + '/diagnostics', expected=403)
    student_diagnostics = request(student, 'GET', sub_path + '/diagnostics')
    teacher_diagnostics = request(teacher, 'GET', sub_path + '/diagnostics')
    admin_diagnostics = request(admin, 'GET', sub_path + '/diagnostics')
    assert 'jobId' not in student_diagnostics and len(student_diagnostics['testCases']) == 1
    assert 'jobId' not in teacher_diagnostics and len(teacher_diagnostics['testCases']) == 2
    assert teacher_diagnostics['testCases'][1]['hidden'] is True
    assert 'jobId' in admin_diagnostics and len(admin_diagnostics['testCases']) == 2
    request(teacher, 'PUT', f"/problems/{first['id']}/test-cases", {'samples': first['samples'], 'hiddenTestCases': []}, 409)
    stats = request(teacher, 'GET', path + '/statistics')
    assert stats['acceptanceRate'] == 50 and stats['acceptedStudents'] == 1 and stats['submissionCount'] == 3
    log('teaching outcome', assignment=assignment['id'], student=student_account['id'], other_student=second['id'],
        verdicts=[wrong['status'], correct['status'], odd['status']], statistics=stats,
        student_diagnosis_cases=len(student_diagnostics['testCases']), admin_diagnosis_cases=len(admin_diagnostics['testCases']))

    failure_report = request(student, 'GET', f"/submissions/{wrong['id']}/diagnostics")
    history = request(student, 'GET', f"/me/submissions?problemId={first['id']}")
    aggregates = {
        'schemaVersion': '1.0',
        'internalReferences': {'submissionId': wrong['id'], 'problemId': first['id'],
                               'assignmentId': assignment['id'], 'knowledgePointIds': [point['id']]},
        'modelInputExample': {
            'problem': {'statement': hidden_attempt['statement'], 'publicSamples': hidden_attempt['samples'],
                        'chapter': chapter['title'], 'knowledgePoints': [{'ref': 'kp-1', 'title': point['title']}]},
            'attempt': {'language': wrong['language'], 'code': wrong['code'], 'verdict': wrong['status'],
                        'visibleFeedback': failure_report['testCases'] if failure_report else None},
            'history': [{'order': n, 'verdict': item['status']} for n, item in enumerate(reversed(history['items']), 1)]
        }
    }
    names = {student_account['username'], second_name, other_name, admin_account['username']}
    outbound = json.dumps(aggregates['modelInputExample'], ensure_ascii=False)
    assert all(name not in outbound for name in names) and '87 91' not in outbound and 'jobId' not in outbound
    (output / 'ai-input-from-real-submission.json').write_text(
        json.dumps(aggregates, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    past = (datetime.now(timezone.utc) - timedelta(minutes=5)).replace(tzinfo=None).isoformat()
    expired = request(teacher, 'POST', '/assignments', {'classId': group['id'], 'chapterId': chapter['id'],
                      'title': '已截止验收作业 ' + tag, 'problemIds': [first['id']], 'deadline': past})
    expired_path = f"/assignments/{expired['id']}"
    request(teacher, 'POST', expired_path + '/publish')
    request(student, 'POST', '/submissions', {'assignmentId': expired['id'], 'problemId': first['id'], 'code': CORRECT}, 409)
    student.get_by_role('link', name='课程作业', exact=True).click()
    student.get_by_role('link', name=expired['title'], exact=True).click()
    student.get_by_role('link', name=first['title'], exact=True).click()
    practice = check_submission(student, CORRECT, 'AC', expired['id'], practice=True)
    stats = request(teacher, 'GET', expired_path + '/statistics')
    assert stats['submissionCount'] == 0 and stats['acceptedStudents'] == 0
    request(teacher, 'GET', f"/submissions/{practice['id']}", expected=403)
    student.screenshot(path=output / 'student-late-practice.png', full_page=True)

    student.get_by_role('link', name='题库', exact=True).click()
    student.get_by_label('关键词', exact=True).fill(other['title'])
    student.get_by_role('button', name='筛选', exact=True).click()
    student.get_by_role('link', name=other['title'], exact=True).click()
    standalone_wrong = check_submission(student, 'print("wrong")', 'WA')
    standalone_correct = check_submission(student, ODD, 'AC')
    student.get_by_role('link', name='提交记录', exact=True).click()
    student.reload()
    history_rows = student.get_by_role('row')
    for submission in (standalone_wrong, standalone_correct):
        row = history_rows.filter(has=student.get_by_role('link', name='#' + str(submission['id']), exact=True))
        expect(row.get_by_text('自主练习', exact=True)).to_be_visible()
    student.screenshot(path=output / 'student-w1-public-history.png', full_page=True)
    log('PASS W1 public problem and persisted standalone WA/AC',
        problem=other['id'], submissions=[standalone_wrong['id'], standalone_correct['id']])

    log('PASS three browser workspaces and real AI input evidence', assignment=assignment['id'],
        submissions=[wrong['id'], correct['id'], odd['id']], late_practice=practice['id'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:28080')
    parser.add_argument('--channel', default='chrome')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    parsed = urlsplit(args.base)
    if parsed.scheme != 'http' or parsed.hostname not in ('127.0.0.1', 'localhost') or parsed.port != 28080:
        parser.error('use the disposable business Compose deployment on loopback port 28080')
    args.output.mkdir(parents=True, exist_ok=False)
    with sync_playwright() as playwright, playwright.chromium.launch(channel=args.channel) as browser:
        log('browser', version=browser.version, channel=args.channel)
        run(browser, args.base, args.output)


if __name__ == '__main__':
    main()
