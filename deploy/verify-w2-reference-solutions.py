"""Exercise reference solutions with real Chrome and the disposable W2 Compose deployment."""
import argparse
from datetime import datetime, timedelta, timezone
from importlib import import_module
import json
from pathlib import Path
from time import sleep
from urllib.parse import urlencode, urlsplit
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

workspaces = import_module('verify-w2-workspaces')
add_problem = workspaces.add_problem
check_submission = workspaces.check_submission
login = workspaces.login
log = workspaces.log
request = workspaces.request
submit_dialog = workspaces.submit_dialog

COMPARISON = {
    'kind': 'TEACHING_COMPARISON', 'title': '内置求和', 'strategy': '内置函数',
    'approach': '读取一行数据，将两个输入转换为整数，调用 sum 求和后输出。',
    'timeComplexity': 'O(n)，n 为读取的整数个数', 'spaceComplexity': 'O(n)，split 分隔输入',
    'language': 'python', 'referenceCode': 'print(sum(map(int, input().split())))',
    'teacherComment': '固定读取两个数时，额外开销与输入数字的个数无关。', 'tags': ['入门', '内置函数', '入门'],
}
UNPACK = {
    **COMPARISON, 'title': '解包后相加', 'strategy': '直接计算', 'approach': '把两个整数分别存入变量，再用加号求和。',
    'referenceCode': 'a, b = map(int, input().split())\nprint(a + b)',
    'timeComplexity': 'O(1)，固定两个整数', 'spaceComplexity': 'O(1)，仅两个变量',
    'teacherComment': '输入个数由题目固定为两个。', 'tags': ['入门', '解包'],
}
EDIT = {**COMPARISON, 'title': '未公开修订', 'approach': '<em>第二版正文</em>'}


def save_solution(page, content, path='/solutions', method='POST'):
    modal = page.get_by_role('dialog')
    labels = (
        ('题解标题', 'title'), ('算法策略', 'strategy'), ('算法思想与实现思路', 'approach'),
        ('时间复杂度', 'timeComplexity'), ('空间复杂度', 'spaceComplexity'), ('编程语言', 'language'),
        ('参考代码', 'referenceCode'), ('教师点评', 'teacherComment'),
    )
    for label, key in labels:
        modal.get_by_label(label, exact=True).fill(content[key])
    modal.get_by_label('题解标签（用逗号分隔）', exact=True).fill('，'.join(content['tags']))
    return submit_dialog(page, '保存题解草稿', method, path)


def view_version(page, title):
    page.get_by_role('row').filter(has_text=title).get_by_role('button', name='查看版本', exact=True).click()
    expect(page.get_by_role('dialog').get_by_role('heading', name=title, exact=True)).to_be_visible()


def publish(page, title, solution_id):
    view_version(page, title)
    page.get_by_role('button', name='发布此版本', exact=True).click()
    return submit_dialog(page, '确认发布题解', 'POST', f'/solutions/{solution_id}/publish')


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def verify_ai(student, problem, related, assignment, chapter, point, wrong, correct, output):
    problem_id = problem['id']
    assignment_id = assignment['id']
    visible = request(student, 'GET', f'/problems/{problem_id}?assignmentId={assignment_id}')
    report = request(student, 'GET', f"/submissions/{wrong['id']}/diagnostics")
    history = request(student, 'GET', f'/me/submissions?problemId={problem_id}')
    attempts = sorted(history['items'], key=lambda item: (item['createdAt'], item['id']))
    assert [(a['id'], a['status']) for a in attempts] == [(wrong['id'], 'WA'), (correct['id'], 'AC')]
    assert report['judgeResult'] == 'WA'
    assert len(report['testCases']) == 1 and report['testCases'][0]['caseId'] == 1
    assert set(report['testCases'][0]) == {'caseId', 'status', 'executionTimeMs'}
    points = request(student, 'GET', f"/chapters/{chapter['id']}/knowledge-points")
    assert point['id'] in {p['id'] for p in points}
    related_page = request(student, 'GET', f"/chapters/{chapter['id']}/problems?knowledgePointId={point['id']}")
    candidates = [item for item in related_page['items'] if item['id'] != problem_id
                  and abs(item['difficulty'] - visible['difficulty']) <= 1][:3]
    assert [item['id'] for item in candidates] == [related['id']]
    recommendation = request(student, 'GET', f"/problems/{candidates[0]['id']}")
    assert recommendation['visibility'] == 'public'
    aggregate = {
        'schemaVersion': '1.0',
        'internalReferences': {'submissionId': wrong['id'], 'correctedSubmissionId': correct['id'],
                               'problemId': problem_id, 'assignmentId': assignment_id,
                               'knowledgePointIds': [point['id']]},
        'modelInputExample': {
            'problem': {'statement': visible['statement'], 'publicSamples': visible['samples'],
                        'chapter': chapter['title'], 'knowledgePoints': [{'ref': 'kp-1', 'title': point['title']}]},
            'attempt': {'language': wrong['language'], 'code': wrong['code'], 'verdict': wrong['status'],
                        'visibleFeedback': report['testCases']},
            'history': [{'order': i, 'verdict': row['status']} for i, row in enumerate(attempts, 1)],
        },
        'authorizedPracticeCandidates': [{name: recommendation[name] for name in ('id', 'title', 'difficulty', 'visibility')}],
    }
    outbound = json.dumps(aggregate['modelInputExample'], ensure_ascii=False)
    assert all(value not in outbound for value in ('26 37', 'jobId', 'submissionId', 'student1', 'expectedOutput'))
    write_json(output / 'ai-input-from-real-submission.json', aggregate)
    log('PASS AI data from real WA and AC', failed=wrong['id'], corrected=correct['id'],
        knowledgePoint=point['id'], candidate=recommendation['id'])


def solution_paths(problem_id, assignment_id, solution_id):
    scope = f'assignmentId={assignment_id}'
    return f'/problems/{problem_id}/solutions?{scope}', f'/solutions/{solution_id}?{scope}'


def exercise(browser, base, output):
    tag = uuid4().hex[:7]
    teacher, _ = login(browser, base, 'teacher', 'teacher1')
    student, _ = login(browser, base, '', 'student1')
    outsider, _ = login(browser, base, '', 'student2')
    admin, _ = login(browser, base, 'admin', 'admin')
    other_teacher = request(admin, 'POST', '/admin/users', {
        'username': 'ref-teacher-' + tag, 'displayName': '班外教师', 'role': 'TEACHER',
        'password': workspaces.PASSWORD,
    }, 201)
    observer, _ = login(browser, base, 'teacher', other_teacher['username'])
    course = request(teacher, 'GET', '/courses')[0]
    chapter = request(teacher, 'POST', '/chapters', {'courseId': course['id'], 'title': '输入与计算 ' + tag, 'sortOrder': 10})
    point = request(teacher, 'POST', '/knowledge-points', {
        'chapterId': chapter['id'], 'title': '按格式读取整数', 'description': '验证整数输入',
    })
    group = request(teacher, 'POST', '/classes', {'courseId': course['id'], 'name': '题解验收班 ' + tag})
    request(teacher, 'POST', f"/classes/{group['id']}/students", {'username': 'student1'})
    teacher.get_by_role('link', name='题库', exact=True).click()
    problem = add_problem(teacher, '班级两数求和 ' + tag)
    related = add_problem(teacher, '公开整数练习 ' + tag, parity=True, public=True)
    for item in (problem, related):
        request(teacher, 'PUT', f"/problems/{item['id']}/knowledge-points", {'knowledgePointIds': [point['id']]})

    teacher.get_by_role('link', name='我的班级', exact=True).first.click()
    teacher.get_by_role('link', name=group['name'], exact=True).click()
    teacher.get_by_role('button', name='布置作业', exact=True).click()
    dialog = teacher.get_by_role('dialog')
    title = '优秀题解验收作业 ' + tag
    dialog.get_by_label('作业标题', exact=True).fill(title)
    assert dialog.get_by_label('班级', exact=True).input_value() == str(group['id'])
    dialog.get_by_label('章节', exact=True).select_option(str(chapter['id']))
    due = datetime.now(timezone(timedelta(hours=8))) + timedelta(minutes=2, seconds=20)
    dialog.get_by_label('截止时间（浏览器本地时间）').fill(due.strftime('%Y-%m-%dT%H:%M'))
    for item in (problem, related):
        dialog.get_by_label('搜索可用题目').fill(item['title'])
        dialog.get_by_role('button', name='查找题目', exact=True).click()
        dialog.get_by_role('button', name='选用 ' + item['title'], exact=True).click()
    assignment = submit_dialog(teacher, '保存草稿', 'POST', '/assignments')
    assignment_id, problem_id = assignment['id'], problem['id']
    assignment_path = f'/assignments/{assignment_id}'
    teacher.get_by_role('link', name=title, exact=True).click()
    teacher.get_by_role('button', name='发布作业', exact=True).click()
    submit_dialog(teacher, '确认发布', 'POST', assignment_path + '/publish')
    expect(teacher.get_by_text('已发布', exact=True)).to_be_visible()
    teacher.screenshot(path=output / 'teacher-published-assignment.png')

    student.get_by_role('link', name='课程作业', exact=True).click()
    student.get_by_role('link', name=title, exact=True).click()
    student.get_by_role('link', name=problem['title'], exact=True).click()
    wrong = check_submission(student, 'print(0)', 'WA', assignment_id)
    correct = check_submission(student, workspaces.CORRECT, 'AC', assignment_id)
    student.screenshot(path=output / 'student-ac-verdict.png', full_page=True)

    teacher.get_by_role('listitem').filter(has_text=problem['title']).get_by_role('link', name='管理本题题解').click()
    expect(teacher.get_by_role('heading', name='本题通过提交')).to_be_visible()
    candidates_url = assignment_path + f'/solution-candidates?problemId={problem_id}&pageSize=1'
    candidates = request(teacher, 'GET', candidates_url)
    assert candidates['total'] == 1 and candidates['items'][0]['id'] == correct['id']
    assert candidates['items'][0]['publicationPermissionStatus'] == 'UNCONFIRMED'
    request(teacher, 'GET', assignment_path + '/solution-candidates?problemId=999999', expected=400)
    request(observer, 'GET', candidates_url, expected=403)
    request(student, 'GET', candidates_url, expected=403)
    teacher.get_by_role('button', name='查看提交', exact=True).click()
    expect(teacher.get_by_role('dialog').get_by_text(workspaces.CORRECT, exact=True)).to_be_visible()
    teacher.screenshot(path=output / 'teacher-candidate-detail.png')
    teacher.keyboard.press('Escape')

    teacher.get_by_role('button', name='私有引用', exact=True).click()
    private = save_solution(teacher, {**COMPARISON, 'title': '私有候选题解'})
    private_id = private['solution']['id']
    assert private['content']['sourceSubmissionId'] == correct['id']
    scope = {'problemId': problem_id, 'assignmentId': assignment_id}
    request(teacher, 'POST', '/solutions', {**COMPARISON, **scope, 'sourceSubmissionId': wrong['id']}, 400)
    request(teacher, 'POST', '/solutions', {**COMPARISON, **scope, 'problemId': related['id'],
            'sourceSubmissionId': correct['id']}, 400)
    request(teacher, 'POST', f'/solutions/{private_id}/publish', {'revision': 1}, 409)
    private_edit = request(teacher, 'PUT', f'/solutions/{private_id}',
                           {**COMPARISON, 'title': '私有候选题解', 'expectedRevision': 1})
    assert private_edit['content']['sourceSubmissionId'] == correct['id']
    request(teacher, 'POST', f'/solutions/{private_id}/publish', {'revision': 2}, 409)

    published_ids = []
    for content in (COMPARISON, UNPACK):
        teacher.get_by_role('button', name='新建题解草稿', exact=True).click()
        draft = save_solution(teacher, content)
        solution_id = draft['solution']['id']
        published_ids.append(solution_id)
        published = publish(teacher, content['title'], solution_id)
        assert published['solution']['publishedRevision'] == 1
        assert published['solution']['availableFrom'] >= assignment['deadline']
        repeated = request(teacher, 'POST', f'/solutions/{solution_id}/publish',
                           {'revision': 1, 'availableFrom': '2099-01-01T00:00:00'})
        assert repeated['solution']['availableFrom'] == published['solution']['availableFrom']
    first, second = published_ids
    list_url, first_url = solution_paths(problem_id, assignment_id, first)
    _, second_url = solution_paths(problem_id, assignment_id, second)
    _, private_url = solution_paths(problem_id, assignment_id, private_id)
    assert request(student, 'GET', list_url)['total'] == 0
    request(student, 'GET', first_url, expected=404)
    student.get_by_role('link', name='优秀题解', exact=True).click()
    expect(student.get_by_text('当前没有符合条件的公开题解。')).to_be_visible()
    student.screenshot(path=output / 'student-before-deadline.png')

    view_version(teacher, COMPARISON['title'])
    teacher.get_by_role('button', name='编辑题解草稿', exact=True).click()
    edit = save_solution(teacher, EDIT, f'/solutions/{first}', 'PUT')
    assert edit['solution']['latestRevision'] == 2 and edit['solution']['publishedRevision'] == 1
    request(teacher, 'PUT', f'/solutions/{first}', {**EDIT, 'expectedRevision': 1}, 409)
    assert [item['revision'] for item in edit['versions']] == [2, 1]
    view_version(teacher, EDIT['title'])
    teacher.get_by_label('历史版本', exact=True).select_option('1')
    expect(teacher.get_by_role('dialog').get_by_role('heading', name=COMPARISON['title'], exact=True)).to_be_visible()
    teacher.screenshot(path=output / 'teacher-version-history.png')
    teacher.keyboard.press('Escape')
    teacher.screenshot(path=output / 'teacher-library.png', full_page=True)

    for method, path, payload in (
        ('POST', '/solutions', {**COMPARISON, **scope}),
        ('PUT', f'/solutions/{first}', {**EDIT, 'expectedRevision': 2}),
        ('POST', f'/solutions/{first}/publish', {'revision': 2}),
        ('DELETE', f'/solutions/{first}', None),
        ('GET', f'/solutions/{first}/revisions', None),
    ):
        request(student, method, path, payload, 403)
    request(observer, 'GET', f'/solutions/{first}/revisions', expected=404)
    request(observer, 'PUT', f'/solutions/{first}', {**EDIT, 'expectedRevision': 2}, 404)
    request(observer, 'POST', f'/solutions/{first}/publish', {'revision': 2}, 404)
    request(observer, 'DELETE', f'/solutions/{first}', expected=404)
    verify_ai(student, problem, related, assignment, chapter, point, wrong, correct, output)

    deadline = datetime.fromisoformat(assignment['deadline']).replace(tzinfo=timezone.utc)
    remaining = (deadline - datetime.now(timezone.utc)).total_seconds()
    log('waiting for real assignment deadline', utc=deadline.isoformat(), seconds=max(0, round(remaining)))
    sleep(max(0, remaining) + 1)
    student.reload()
    assert request(student, 'GET', list_url + '&pageSize=1')['total'] == 2
    next_page = request(student, 'GET', list_url + '&pageSize=1&page=2')
    assert next_page['total'] == 2 and len(next_page['items']) == 1
    for identity, url, content in ((first, first_url, COMPARISON), (second, second_url, UNPACK)):
        result = request(student, 'GET', url)
        assert set(result) == {'summary', 'problemId', 'approach', 'language', 'referenceCode', 'teacherComment'}
        assert set(result['summary']) == {
            'id', 'revision', 'title', 'strategy', 'timeComplexity', 'spaceComplexity', 'kind', 'tags', 'availableFrom',
        }
        assert result['summary']['revision'] == 1 and result['summary']['id'] == identity
        assert result['summary']['tags'] == sorted(set(content['tags']))
        assert result['referenceCode'] == content['referenceCode'] and result['approach'] == content['approach']
    request(student, 'GET', private_url, expected=404)
    request(student, 'GET', f'/solutions/{first}', expected=404)
    request(student, 'GET', f'/solutions/999999?assignmentId={assignment_id}', expected=404)
    request(outsider, 'GET', list_url, expected=404)
    request(outsider, 'GET', first_url, expected=404)
    outsider.goto('/ui/#solution/' + str(first) + f'?assignment={assignment_id}')
    expect(outsider.get_by_text('题解不存在', exact=True)).to_be_visible()
    outsider.screenshot(path=output / 'student-outside-scope.png')

    show_student_solutions(student, problem_id, assignment_id, output)
    student.get_by_role('link', name='返回优秀题解', exact=False).click()
    student.get_by_label('算法策略', exact=True).fill(UNPACK['strategy'])
    student.get_by_role('button', name='筛选', exact=True).click()
    expect(student.get_by_role('link', name=COMPARISON['title'], exact=True)).to_have_count(0)
    expect(student.get_by_role('link', name=UNPACK['title'], exact=True)).to_be_visible()
    search = urlencode({'tag': '解包'})
    assert request(student, 'GET', list_url + '&' + search)['total'] == 1
    assert request(student, 'GET', list_url + '&' + urlencode({'strategy': '不存在', 'tag': '解包'}))['total'] == 0

    teacher.get_by_role('row').filter(has_text=UNPACK['title']).get_by_role('button', name='撤回题解', exact=True).click()
    submit_dialog(teacher, '确认撤回题解', 'DELETE', f'/solutions/{second}')
    assert request(student, 'GET', list_url)['total'] == 1
    request(student, 'GET', second_url, expected=404)
    assert publish(teacher, UNPACK['title'], second)['solution']['state'] == 'PUBLISHED'
    assert request(student, 'GET', list_url)['total'] == 2

    verify_other_scopes(teacher, student, group, problem, related, scope)
    write_json(output / 'business-ids.json', {'problem': problem_id, 'assignment': assignment_id,
               'first': first, 'second': second, 'private': private_id, 'wa': wrong['id'], 'ac': correct['id']})
    log('PASS reference solution browser, authorization and revision acceptance',
        assignment=assignment_id, problem=problem_id, published=published_ids, private=private_id)


def show_student_solutions(student, problem_id, assignment_id, output):
    student.goto(f'/ui/#solutions/{problem_id}?assignment={assignment_id}')
    rows = student.get_by_role('table')
    for content in (COMPARISON, UNPACK):
        expect(rows.get_by_role('link', name=content['title'], exact=True)).to_be_visible()
    expect(rows.get_by_text(EDIT['title'], exact=True)).to_have_count(0)
    student.screenshot(path=output / 'student-two-solutions.png', full_page=True)
    for index, content in enumerate((COMPARISON, UNPACK), 1):
        student.get_by_role('link', name=content['title'], exact=True).click()
        expect(student.get_by_role('heading', name=content['title'], exact=True)).to_be_visible()
        expect(student.locator('pre code')).to_have_text(content['referenceCode'])
        expect(student.get_by_text(content['timeComplexity'], exact=True)).to_be_visible()
        student.reload()
        expect(student.locator('pre code')).to_have_text(content['referenceCode'])
        student.screenshot(path=output / f'student-solution-{index}.png', full_page=True)
        if index == 1:
            student.get_by_role('link', name='返回优秀题解', exact=False).click()


def verify_other_scopes(teacher, student, group, problem, related, original_scope):
    for candidate, deadline in ((problem, None), (related, '2026-01-01T00:00:00')):
        other = request(teacher, 'POST', '/assignments', {
            'classId': group['id'], 'title': '其他题解范围', 'problemIds': [candidate['id']], 'deadline': deadline,
        })
        path = f"/assignments/{other['id']}"
        request(teacher, 'POST', path + '/publish')
        scoped = request(teacher, 'POST', '/solutions', {**COMPARISON, 'problemId': candidate['id'],
                         'assignmentId': other['id']})
        request(teacher, 'POST', f"/solutions/{scoped['solution']['id']}/publish", {'revision': 1}, 409)
        list_url, detail_url = solution_paths(candidate['id'], other['id'], scoped['solution']['id'])
        assert request(student, 'GET', list_url)['total'] == 0
        request(student, 'GET', detail_url, expected=404)
    accepted = request(teacher, 'POST', '/solutions', {**COMPARISON, **original_scope, 'kind': 'ACCEPTED_REFERENCE'})
    request(teacher, 'POST', f"/solutions/{accepted['solution']['id']}/publish", {'revision': 1}, 409)
    public = request(teacher, 'POST', '/solutions', {**UNPACK, 'problemId': related['id'],
                     'title': '公开练习参考', 'approach': '判断整数余数是否为零。', 'referenceCode': workspaces.ODD})
    public_id = public['solution']['id']
    request(teacher, 'POST', f'/solutions/{public_id}/publish', {'revision': 1, 'availableFrom': '2099-01-01T00:00:00'})
    assert request(student, 'GET', f"/problems/{related['id']}/solutions")['total'] == 0
    request(student, 'GET', f'/solutions/{public_id}', expected=404)
    request(teacher, 'DELETE', f'/solutions/{public_id}')
    request(teacher, 'POST', f'/solutions/{public_id}/publish', {'revision': 1})
    assert request(student, 'GET', f'/solutions/{public_id}')['referenceCode'] == workspaces.ODD
    assert request(student, 'GET', f"/problems/{related['id']}/solutions?assignmentId={original_scope['assignmentId']}")['total'] == 0
    log('PASS public practice, scheduled opening, no-deadline and public assignment boundaries')


def verify_restart(browser, base, output, ids):
    student, _ = login(browser, base, '', 'student1')
    show_student_solutions(student, ids['problem'], ids['assignment'], output)
    list_url, private_url = solution_paths(ids['problem'], ids['assignment'], ids['private'])
    assert {item['id'] for item in request(student, 'GET', list_url)['items']} == {ids['first'], ids['second']}
    request(student, 'GET', private_url, expected=404)
    teacher, _ = login(browser, base, 'teacher', 'teacher1')
    records = request(teacher, 'GET', f"/solutions/{ids['first']}/revisions")
    assert records['solution']['latestRevision'] == 2 and records['solution']['publishedRevision'] == 1
    log('PASS persistence after backend and MySQL restart in new Chrome sessions', **ids)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:28187')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--verify-restart', type=Path, help='business-ids.json from the first browser run')
    args = parser.parse_args()
    parsed = urlsplit(args.base)
    if parsed.scheme != 'http' or parsed.hostname not in ('127.0.0.1', 'localhost') or parsed.port != 28187:
        parser.error('use the disposable reference solution Compose deployment on loopback port 28187')
    args.output.mkdir(parents=True, exist_ok=False)
    with sync_playwright() as playwright, playwright.chromium.launch(channel='chrome') as browser:
        log('browser', version=browser.version, channel='chrome')
        if args.verify_restart:
            verify_restart(browser, args.base, args.output, json.loads(args.verify_restart.read_text(encoding='utf-8')))
        else:
            exercise(browser, args.base, args.output)


if __name__ == '__main__':
    main()
