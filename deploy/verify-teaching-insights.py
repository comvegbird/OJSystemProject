"""Run only on the disposable ojinsightsqa Compose stack with V2 seed data."""
import json
import subprocess
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = 'http://127.0.0.1:28943/api'

def sql(statement):
    result = subprocess.run(['docker','exec','-i','ojinsightsqa-mysql-1','sh','-c',
        'MYSQL_PWD="$MYSQL_PASSWORD" mysql -N -u "$MYSQL_USER" "$MYSQL_DATABASE"'],
        input=statement, text=True, capture_output=True, check=True)
    return result.stdout.strip()

def call(path, token='', method='GET', data=None, status=200):
    req = Request(BASE + path, method=method, data=json.dumps(data).encode() if data else None,
                  headers={'Content-Type':'application/json','Authorization':'Bearer '+token} if token else {'Content-Type':'application/json'})
    try:
        with urlopen(req,timeout=10) as response:
            assert response.status == status
            return json.load(response).get('data')
    except HTTPError as error:
        assert error.code == status, (path,error.code,error.read())

def login(name):
    return call('/auth/login','','POST',dict(username=name,password='123456'))['token']

def main(mock_model):
    assert sql("SELECT COUNT(*) FROM assignment WHERE id=1") == '1'
    teacher,student,peer = map(login, ['teacher1','student1','student2'])
    sid=sql("""
      UPDATE assignment SET deadline=UTC_TIMESTAMP()+INTERVAL 1 DAY WHERE id=1;
      INSERT INTO submission(user_id,problem_id,assignment_id,is_practice,code,status,time_used_ms,memory_kb,created_at)
      VALUES (1,1,1,0,'a','WA',12,405,UTC_TIMESTAMP()-INTERVAL 10 MINUTE),
        (1,1,1,0,'b','AC',11,402,UTC_TIMESTAMP()-INTERVAL 9 MINUTE),
        (1,1,1,0,'c','AC',12,401,UTC_TIMESTAMP()-INTERVAL 8 MINUTE),
        (1,2,1,0,'d','AC',19,409,UTC_TIMESTAMP()-INTERVAL 7 MINUTE),
        (2,2,1,1,'e','AC',1,2,UTC_TIMESTAMP()-INTERVAL 6 MINUTE);
      SELECT MAX(id) FROM submission WHERE code='c';
    """)

    row=next(r for r in call('/teaching/overview',teacher) if r.get('assignmentId')==1)
    assert row['students']==2 and row['completed']==1 and row['attempted']==1
    path='/assignments/1/'
    stats=call(path+'insights',teacher)
    assert len(stats)==2 and stats[0]['ms']==11 and stats[0]['kb']==401 and not stats[0]['firstPass']
    assert len([r for r in call('/classes/1/students/1/progress',teacher) if r['id']==1])==2
    call(path+'insights',student,status=403)
    call('/leaderboard?classId=999',student,status=403)
    review = path+'insights/1/review'
    call(review,student,'POST',status=403)
    if mock_model:
        budget = "SELECT attempts FROM ai_call_budget WHERE scope='mock'"
        before = int(sql(budget))
        result = call(review,teacher,'POST')
        assert result['methods'][0]['name']=='直接计算'
        assert call(review,teacher,'POST') == result
        assert int(sql(budget)) == before + 1
    else:
        call(review,teacher,'POST',status=503)
    entry=path+'showcase/'+sid
    call(entry,peer,'POST',{'explanation':'wrong user'},409)
    call(entry,student,'POST',{'explanation':'test explanation'})
    call(entry+'?approve=true',student,'PUT',status=403)
    call(entry+'?approve=true',teacher,'PUT')
    assert not call(path+'showcase',peer)
    sql("UPDATE assignment SET deadline=UTC_TIMESTAMP()-INTERVAL 1 MINUTE WHERE id=1")
    post=call(path+'showcase',peer)[0]
    assert post['code']=='c' and not post.get('author') and not post.get('submissionId')
    for scope in ['classId=1','courseId=1','period=week']:
        board=call('/leaderboard?'+scope,student)
        assert board[0]['mine'] and board[0]['solved']==2 and board[0]['contributions']==1
        assert call('/leaderboard?'+scope,teacher)[0]['solved']==2
    call(entry,student,'DELETE')
    assert not call(path+'showcase',peer)
    assert not call('/leaderboard?classId=1',teacher)[0]['contributions']
    call(entry+'?approve=true',teacher,'PUT',status=409)
    print('PASS teaching insights, leaderboard, showcase consent & withdrawal')

def browser_smoke(base, output, exercise=False):
    from importlib import import_module
    from pathlib import Path
    from playwright.sync_api import expect, sync_playwright
    workspace = import_module('verify-w2-workspaces')
    errors = []

    def link(page, name):
        page.get_by_role('link', name=name, exact=True).first.click()

    def snapshot(page, selector, name):
        expect(page.locator(selector).first).to_be_visible()
        if output:
            page.screenshot(path=Path(output) / (name+'.png'), animations='disabled')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), name

    with sync_playwright() as engine, engine.chromium.launch(channel='chrome') as browser:
        t, _ = workspace.login(browser, base, 'teacher', 'teacher1')
        t.on('pageerror', lambda error: errors.append(str(error)))
        t.set_default_timeout(5000)
        snapshot(t, '.teaching-focus', 'teaching-home')
        if exercise:
            link(t, '全部作业')
            t.locator('.task-row a[href$="?pending=1"]').first.click()
            expect(t.get_by_role('heading',name='未完成人员')).to_be_visible()
            expect(t.locator('.progress-roster tbody tr').first).to_be_visible()
        link(t, '我的班级')
        snapshot(t, '.class-tile', 'teaching-classes')
        t.locator('a[href="#classes/1"]').first.click()
        snapshot(t, '.class-tabs', 'teaching-class')
        t.get_by_role('button', name='布置作业', exact=True).click()
        group = t.get_by_role('dialog').get_by_label('班级', exact=True)
        expect(group).to_be_disabled()
        expect(group).to_have_value('1')
        snapshot(t, 'dialog[open]', 'teaching-assign')
        t.locator('#dialog-close').click()
        link(t, '班级成员')
        t.get_by_role('button', name='个人学情').first.click()
        expect(t.get_by_text('知识点通过率', exact=True)).to_be_visible()
        t.locator('#dialog-close').click()
        link(t, '班级作业')
        t.locator('a[href="#assignments/1"]').first.click()
        snapshot(t, '.insight-focus', 'teaching-detail')
        if base == BASE[:-4]:
            t.get_by_role('button',name='小林 · 11 ms').click()
            expect(t.get_by_role('dialog')).to_be_visible()
            t.locator('#dialog-close').click()
        t.locator('.question-list tbody button').last.click()
        expect(t.locator('.question-list tbody button').last).to_have_attribute('aria-pressed','true')
        link(t, '学情分析')
        snapshot(t, '.class-compare', 'teaching-analysis')
        expect(t.locator('.class-compare').first.get_by_label('提交率',exact=True)).to_be_visible()
        expect(t.locator('.class-compare').first.get_by_label('全题通过率',exact=True)).to_be_visible()
        t.locator('#theme-toggle').click()
        snapshot(t, '.class-compare', 'teaching-dark')
        link(t, '风云榜')
        snapshot(t, '.rank-results', 'teaching-board')
        link(t, '课程大纲')
        link(t, '查看大纲')
        expect(t.get_by_role('link',name='全部课程')).to_be_visible()
        expect(t.get_by_role('button',name='新建章节')).to_have_count(0)
        s, _ = workspace.login(browser, base, '', 'student1')
        s.on('pageerror', lambda error: errors.append(str(error)))
        link(s, '风云榜')
        snapshot(s, '.rank-results', 'student-board')
        s.get_by_label('统计范围').select_option('classId=1')
        s.wait_for_url('**/*classId=1*')
        s.get_by_role('button',name='题解贡献榜').click()
        expect(s.get_by_text('审核通过且已开放',exact=False)).to_be_visible()
        a, _ = workspace.login(browser, base, 'admin', 'admin')
        link(a, '课程分配')
        link(a, '管理章节')
        expect(a.get_by_role('button',name='新建章节')).to_be_visible()
        if exercise:
            assert base == BASE[:-4]
            from uuid import uuid4
            title = '复用验收 ' + uuid4().hex[:8]
            t.goto('/ui/teacher/#classes/1')
            row = t.locator('.task-row').filter(has=t.locator('a[href="#assignments/1"]'))
            row.get_by_role('button',name='复用').click()
            form = t.get_by_role('dialog')
            expect(form.get_by_label('截止时间（浏览器本地时间）')).to_have_value('')
            form.get_by_label('作业标题').fill(title)
            draft = workspace.submit_dialog(t,'保存草稿','POST','/assignments')
            assert draft['classId']==1
            link(t,title)
            t.get_by_role('button',name='发布作业',exact=True).click()
            workspace.submit_dialog(t,'确认发布','POST',f"/assignments/{draft['id']}/publish")
            expect(t.get_by_text('已发布',exact=True)).to_be_visible()
            s.goto('/ui/#assignments')
            expect(s.get_by_text(title,exact=True)).to_be_visible()
            sid = sql("SELECT MAX(id) FROM submission WHERE code='b' AND user_id=1")
            s.goto('/ui/#submission/'+sid)
            s.get_by_text('分享我的题解',exact=True).click()
            s.get_by_label('解题思路',exact=True).fill('读取两个整数求和。')
            s.locator('.student-solution input[type=checkbox]').check()
            path = '/assignments/1/showcase/'+sid
            workspace.expect_write(s,s.get_by_role('button',name='投稿给任课教师'),'POST',path)
            t.goto('/ui/teacher/#assignments/1/showcase')
            t.get_by_role('button',name='选为优秀题解').first.click()
            workspace.submit_dialog(t,'确认','PUT',path)
            s.goto('/ui/#assignment/1')
            s.get_by_text('我的投稿 · 已精选').first.click()
            s.once('dialog',lambda d:d.accept())
            workspace.expect_write(s,s.get_by_role('button',name='撤回投稿').first,'DELETE',path)
            expect(s.get_by_text('我的投稿 · 已精选')).to_have_count(0)
        assert not errors, errors
        print('PASS teacher, student and admin browser smoke checks')

if __name__=='__main__':
    import argparse
    args = argparse.ArgumentParser()
    args.add_argument('--smoke', help='Run read-only UI checks on a seeded demo server URL')
    args.add_argument('--screenshots')
    args.add_argument('--mock-model', action='store_true')
    args.add_argument('--exercise', action='store_true', help='Test writes on the disposable QA stack only')
    options = args.parse_args()
    if options.smoke:
        browser_smoke(options.smoke, options.screenshots)
    else:
        main(options.mock_model)
        if options.exercise:
            browser_smoke(BASE[:-4], options.screenshots, True)
