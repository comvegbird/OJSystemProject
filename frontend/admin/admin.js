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
    label('角色', select('role', roles, user.role, {disabled: !permitted})),
    label('状态', select('status', accountStatuses, user.status, {disabled: !permitted})),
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
    return api(path, {method: 'PATCH', json: Object.fromEntries(data)});
  }, '账号权限已保存。');
  document.querySelector('#dialog-body button.primary').hidden = !permitted;
}

function listFilters(tab, fields) {
  const navigate = filters => { location.hash = tab + '?' + query(filters); };
  const form = el('form', {className: 'filters'}, fields, el('button', {}, '筛选'));
  form.onsubmit = event => {
    event.preventDefault();
    navigate(Object.fromEntries(new FormData(form)));
  };
  return {form, navigate};
}

async function usersView(params) {
  const filters = {keyword: params.get('keyword') || '', role: params.get('role') || '',
    status: params.get('status') || '', page: Number(params.get('page')) || 1};
  const [data, current] = await Promise.all([
    api('/admin/users?' + query(filters)), api('/admin/users?' + query({keyword: staffUser.username, pageSize: 100}))
  ]);
  const authority = current.items.some(item => item.id === staffUser.id && item.isSuper);
  const {form, navigate} = listFilters('users', [
    label('姓名或用户名', input('keyword', filters.keyword, {maxLength: 64})),
    label('角色', select('role', [['', '全部角色'], ...roles], filters.role)),
    label('状态', select('status', [['', '全部状态'], ...accountStatuses], filters.status))
  ]);
  return el('div', {}, titleBar('用户与权限', btn('新建账号', () => usersForm(), 'primary')),
    panel(null, form, table(['编号', '账号', '角色', '状态', '提交次数', '操作'], data.items.map(user => [
      '#' + user.id, el('div', {}, user.displayName, el('small', {}, user.username)),
      user.isSuper ? '系统管理员' : roles.find(([role]) => role === user.role)?.[1],
      badge(user.status), String(user.submissionCount),
      btn(user.isSuper || user.id === staffUser.id ? '查看权限' : '管理权限', () => usersForm(user, authority))
    ])), pager(data, page => navigate({...filters, page}))));
}

async function submissionsView(params) {
  const filters = {keyword: params.get('keyword') || '', status: params.get('status') || '',
    userId: params.get('userId') || '', problemId: params.get('problemId') || '', page: Number(params.get('page')) || 1};
  const data = await api('/admin/submissions?' + query(filters));
  const {form, navigate} = listFilters('submissions', [
    label('姓名、用户名或题目', input('keyword', filters.keyword, {maxLength: 100})),
    label('判定', select('status', verdicts, filters.status)),
    label('学生编号', input('userId', filters.userId, {type: 'number', min: 1})),
    label('题目编号', input('problemId', filters.problemId, {type: 'number', min: 1}))
  ]);
  return el('div', {}, titleBar('判题记录', btn('刷新数据', refreshStaff)),
    panel(null, form, submissionTable(data.items, true), pager(data, page => navigate({...filters, page}))));
}

async function coursesView() {
  const courses = await api('/courses');
  const create = () => modalForm('新建课程', [
    label('课程代码', input('code', '', {required: true, maxLength: 64})),
    label('课程名称', input('title', '', {required: true, maxLength: 200})),
    label('课程说明', box('description', '', {maxLength: 2000})),
    label('教师账号编号', input('teacherId', '', {required: true, type: 'number', min: 1})),
    el('small', {}, '可在用户与权限中查找教师编号。')
  ], data => post('/admin/courses', {...Object.fromEntries(data), teacherId: Number(data.get('teacherId'))}), '课程已分配。');
  return el('div', {}, titleBar('课程分配', btn('新建课程', create, 'primary')),
    panel(null, table(['代码', '课程', '说明', '任课教师编号'], courses.map(course => [
      course.code, course.title, course.description ?? '—', '#' + course.teacherId
    ]))));
}

startStaff(async path => {
  const [tab, search = ''] = path.split('?');
  const params = new URLSearchParams(search);
  if (tab === 'submissions') return {tab, view: await submissionsView(params)};
  if (tab === 'courses') return {tab, view: await coursesView()};
  return {tab: 'users', view: await usersView(params)};
});
