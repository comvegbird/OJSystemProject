const roles = [['STUDENT', '学生'], ['TEACHER', '教师'], ['ADMIN', '管理员']];
const accountStatuses = [['ACTIVE', '启用'], ['DISABLED', '停用']];
const post = (path, json) => api(path, {method: 'POST', json});

function usersForm(user, authority) {
  if (!user) {
    modalForm('新建账号', [
      label('用户名', input('username', '', {required: true, maxLength: 64})),
      label('显示名', input('displayName', '', {required: true, maxLength: 64})),
      label('初始密码', input('password', '', {type: 'password', required: true, minLength: 6, maxLength: 72, autocomplete: 'new-password'})),
      label('角色', select('role', roles, 'STUDENT'))
    ], data => post('/admin/users', Object.fromEntries(data)), '账号已创建。', '创建账号');
    return;
  }
  const path = '/admin/users/' + user.id;
  const permitted = user.id !== staffUser.id && !user.isSuper;
  modalForm('账号权限 · ' + user.username, [
    el('p', {}, user.displayName + ' · ' + user.submissionCount + ' 条历史提交'),
    permitted ? null : el('p', {className: 'notice'}, user.isSuper
      ? '系统管理员账号受保护，无法直接修改角色或状态。' : '无法修改自己的角色或状态。'),
    label('显示名', input('displayName', user.displayName, {maxLength: 64, disabled: !permitted})),
    label('角色', select('role', roles, user.role, {disabled: !permitted})),
    label('状态', select('status', accountStatuses, user.status, {disabled: !permitted})),
    label('重置密码（留空则不修改）', input('password', '', {type: 'password', minLength: 6, maxLength: 72, autocomplete: 'new-password', placeholder: '至少 6 位，留空保持原密码', disabled: !permitted})),
    permitted ? btn('删除无关联账号', () => {
      modalForm('删除账号', [el('p', {}, '确认删除 ' + user.username + '？有关联提交或教学数据的账号只能停用。')],
        () => api(path, {method: 'DELETE'}), '账号已删除。', '确认删除');
    }, 'danger') : null,
    authority && user.role === 'ADMIN' && user.status === 'ACTIVE' && user.id !== staffUser.id
      ? btn('转让系统管理员权限', () => {
        modalForm('转让系统管理员权限', [el('p', {}, '确认将系统管理员权限转给 ' + user.username + '？')],
          () => post('/admin/transfer-super', {userId: user.id}), '系统管理员权限已转让。', '确认转让');
      }) : null
  ], data => {
    if (!permitted) throw new Error('当前账号受保护。');
    const payload = Object.fromEntries(data);
    if (!payload.password) delete payload.password;
    if (payload.displayName) payload.displayName = payload.displayName.trim();
    return api(path, {method: 'PATCH', json: payload});
  }, '账号权限已保存。');
  document.querySelector('#dialog-body button.primary').hidden = !permitted;
}

async function usersView(params) {
  const filters = {keyword: params.get('keyword') || '', role: params.get('role') || '',
    status: params.get('status') || '', page: Number(params.get('page')) || 1};
  const data = await api('/admin/users?' + query(filters));
  const authority = Boolean(staffUser.isSuper);
  const {form, navigate} = listFilters('users', data.total, [
    label('姓名或用户名', input('keyword', filters.keyword, {maxLength: 64, placeholder: '输入姓名或用户名'})),
    label('角色', select('role', [['', '全部角色'], ...roles], filters.role)),
    label('状态', select('status', [['', '全部状态'], ...accountStatuses], filters.status))
  ]);
  return el('div', {}, titleBar('用户与权限', btn('新建账号', () => usersForm(), 'primary')),
    panel(null, form, table(['编号', '账号', '角色', '状态', '提交次数', '操作'], data.items.map(user => [
      '#' + user.id, el('div', {}, user.displayName, el('small', {}, user.username)),
      user.isSuper ? '系统管理员' : roles.find(([role]) => role === user.role)?.[1],
      badge(user.status), user.submissionCount > 0 ? el('a', {href: '#submissions?userId=' + user.id,
        title: '查看' + user.displayName + '的判题记录'}, String(user.submissionCount)) : '0',
      btn(user.isSuper || user.id === staffUser.id ? '查看权限' : '管理权限', () => usersForm(user, authority))
    ])), pager(data, page => navigate({...filters, page}))));
}

async function submissionsView(params) {
  const filters = {keyword: params.get('keyword') || '', status: params.get('status') || '',
    userId: params.get('userId') || '', problemId: params.get('problemId') || '', page: Number(params.get('page')) || 1};
  const data = await api('/admin/submissions?' + query(filters));
  const {form, navigate} = listFilters('submissions', data.total, [
    label('姓名、用户名或题目', input('keyword', filters.keyword, {maxLength: 100})),
    label('判定', select('status', verdicts, filters.status)),
    label('学生编号', input('userId', filters.userId, {type: 'number', min: 1})),
    label('题目编号', input('problemId', filters.problemId, {type: 'number', min: 1}))
  ]);
  return el('div', {}, titleBar('判题记录', btn('刷新数据', refreshStaff)),
    panel(null, form, submissionTable(data.items, true), pager(data, page => navigate({...filters, page}))));
}

const save = (path, method, json) => api(path, {method, json});
const textField = (caption, name, value, maxLength) => label(caption, input(name, value, {required:true, maxLength}));
const descriptionField = value => label('说明', box('description', value, {maxLength:2000}));
const actions = (...children) => el('div', {className:'actions'}, children);

function editChapter(course, chapter) {
  modalForm(chapter ? '编辑章节' : '新建章节', [
    textField('章节标题', 'title', chapter?.title, 200),
    label('排序', input('sortOrder', chapter?.sortOrder ?? 0, {type: 'number', required: true}))
  ], data => save(chapter ? '/chapters/' + chapter.id : '/chapters', chapter ? 'PUT' : 'POST',
    {courseId: course.id, title: data.get('title'), sortOrder: Number(data.get('sortOrder'))}), '章节已保存。');
}

function editPoint(chapter, point) {
  modalForm(point ? '编辑知识点' : '新建知识点', [
    textField('知识点标题', 'title', point?.title, 200), descriptionField(point?.description)
  ], data => save(point ? '/knowledge-points/' + point.id : '/knowledge-points', point ? 'PUT' : 'POST',
    {chapterId: chapter.id, ...Object.fromEntries(data)}), '知识点已保存。');
}

async function courseView(courseId, chapterId) {
  const courses = await api('/courses');
  if (courseId && chapterId) {
    const [chapters, points] = await Promise.all([api('/courses/' + courseId + '/chapters'),
      api('/chapters/' + chapterId + '/knowledge-points')]);
    const chapter = chapters.find(item => item.id === chapterId);
    if (!chapter) throw new Error('当前课程中找不到此章节。');
    return el('div', {}, titleBar(chapter.title, el('a', {href: '#outline/' + courseId}, '返回课程'),
      btn('新建知识点', () => editPoint(chapter), 'primary')),
    panel('知识点', table(['编号', '名称', '说明', '操作'], points.map(point => [
      '#' + point.id, point.title, point.description || '—', btn('编辑知识点', () => editPoint(chapter, point))
    ]))));
  }
  if (courseId) {
    const course = courses.find(item => item.id === courseId);
    const chapters = await api('/courses/' + courseId + '/chapters');
    return el('div', {}, titleBar(course.title, el('a', {href: '#courses'}, '全部课程'),
      btn('新建章节', () => editChapter(course), 'primary')),
    panel('章节', table(['排序', '章节', '操作'], chapters.map(chapter => [
      String(chapter.sortOrder), chapter.title, actions(el('a', {href: '#outline/' + courseId + '/' + chapter.id}, '管理知识点'),
        btn('编辑章节', () => editChapter(course, chapter)))
    ]))));
  }
  return el('div', {}, titleBar('课程大纲'),
    panel(null, table(['课程代码', '课程', '说明', '操作'], courses.map(course => [
      course.code, course.title, course.description || '—', el('a', {href: '#outline/' + course.id}, '管理章节')
    ]))));
}

async function coursesView() {
  const [courses, teachersPage] = await Promise.all([
    api('/courses'),
    api('/admin/users?' + query({role: 'TEACHER', status: 'ACTIVE', pageSize: 100})).catch(() => ({items: []}))
  ]);
  const teachers = teachersPage.items || [];
  const teacherMap = new Map(teachers.map(t => [t.id, `${t.displayName} (${t.username})`]));
  const create = () => modalForm('新建课程', [
    label('课程代码', input('code', '', {required: true, maxLength: 64})),
    label('课程名称', input('title', '', {required: true, maxLength: 200})),
    label('课程说明', box('description', '', {maxLength: 2000})),
    teachers.length
      ? label('任课教师', select('teacherId', teachers.map(t => [t.id, `${t.displayName} · ${t.username} (#${t.id})`]), teachers[0].id, {required: true}))
      : label('教师账号编号', input('teacherId', '', {required: true, type: 'number', min: 1}))
  ], data => post('/admin/courses', {...Object.fromEntries(data), teacherId: Number(data.get('teacherId'))}), '课程已分配。');
  return el('div', {}, titleBar('课程分配', btn('新建课程', create, 'primary')),
    panel(null, table(['代码', '课程', '说明', '任课教师', '大纲'], courses.map(course => [
      course.code, course.title, course.description ?? '—',
      teacherMap.get(course.teacherId) || ('#' + course.teacherId),
      el('a', {href:'#outline/' + course.id}, '管理章节')
    ]))));
}

startStaff(async path => {
  const [tab, search = ''] = path.split('?');
  const params = new URLSearchParams(search);
  if (tab === 'submissions') return {tab, view: await submissionsView(params)};
  if (tab.startsWith('outline/')) return {tab:'courses', view:await courseView(...tab.split('/').slice(1).map(Number))};
  if (tab === 'courses') return {tab, view: await coursesView()};
  return {tab: 'users', view: await usersView(params)};
});
