const staffRole = document.body.dataset.role;
const staffView = document.querySelector('#staff-view');
const staffDialog = document.querySelector('#staff-dialog');
const staffNotice = document.querySelector('#staff-notice');
const staffLoading = document.querySelector('#staff-loading');
const staffNav = document.querySelector('#staff-nav');
let staffUser;
let renderStaff;
let staffRenderVersion = 0;

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === undefined || value === null) continue;
    if (key === 'className' || key === 'textContent' || key in node) node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children.flat(Infinity).filter(child => child !== null && child !== undefined));
  return node;
}

function btn(label, click, className = '') {
  return el('button', {type: 'button', className, textContent: label, onclick: click});
}

function label(text, control) {
  control.setAttribute('aria-label', text);
  return el('label', {}, text, control);
}

function input(name, value = '', props = {}) {
  return el('input', {name, value, ...props});
}

function box(name, value = '', props = {}) {
  return el('textarea', {name, value, ...props});
}

function select(name, choices, value = '', props = {}) {
  const node = el('select', {name, ...props},
    choices.map(([id, text]) => el('option', {value: id, textContent: text})));
  node.value = String(value);
  return node;
}

function titleBar(title, ...actions) {
  return el('div', {className: 'view-heading'}, el('h1', {}, title), el('div', {className: 'actions'}, actions));
}

function panel(title, ...children) {
  return el('section', {className: 'panel'}, title ? el('h2', {}, title) : null, children);
}

function table(headings, rows, extraClass = '') {
  if (!rows.length) return el('p', {className: 'empty'}, '暂无符合条件的记录。');
  return el('div', {className: 'table-scroll ' + extraClass, role: 'region', 'aria-label': headings.join('、'), tabIndex: 0}, el('table', {},
    el('thead', {}, el('tr', {}, headings.map(header => el('th', {scope: 'col'}, header)))),
    el('tbody', {}, rows.map(row => el('tr', {}, row.map((cell, index) =>
      el('td', {'data-label': headings[index]}, cell ?? '—')))))));
}

function pager(data, onPage) {
  const pages = Math.max(1, Math.ceil(data.total / data.pageSize));
  if (pages === 1) return el('span', {hidden: true});
  const prev = btn('上一页', () => onPage(data.page - 1));
  const next = btn('下一页', () => onPage(data.page + 1));
  prev.disabled = data.page <= 1;
  next.disabled = data.page >= pages;
  return el('div', {className: 'pager'}, prev, el('span', {}, `第 ${data.page} / ${pages} 页 · ${data.total} 条`), next);
}

function query(filters) {
  return new URLSearchParams(Object.entries(filters).filter(([, value]) => value !== '' && value !== null && value !== undefined));
}

function listFilters(path, total, fields, submitText = '筛选') {
  const navigate = filters => {
    if (staffRole==='TEACHER' && path.startsWith('assignments/')) {
      const current=new URLSearchParams(location.hash.split('?')[1]);
      filters={pending:current.get('pending'),focus:'results',...filters};
    }
    const params = query(filters).toString();
    const target=path + (params ? '?' + params : '');
    if(location.hash.slice(1)===target && filters.focus) {
      focusTeacherSection(filters.focus==='results'?'.filters':'.insight-focus');
    } else location.hash=target;
  };
  const form = el('form', {className: 'filters', role: 'search'},
    fields, el('div', {className: 'actions'},
      el('button', {className: 'primary'}, submitText),
      btn('重置', () => {
        for (const control of form.querySelectorAll('input, select')) control.value = '';
        navigate({});
      })),
    total === null ? null : el('span', {className: 'result-count'}, '共 ' + total + ' 条'));
  form.onsubmit = event => {
    event.preventDefault();
    navigate(Object.fromEntries(new FormData(form)));
  };
  return {form, navigate};
}

function date(value) {
  if (!value) return '—';
  const utc = /(?:Z|[+-]\d\d:\d\d)$/.test(value) ? value : value + 'Z';
  return new Date(utc).toLocaleString('zh-CN', {hour12: false});
}

const verdicts = [
  ['', '全部判定'], ['PENDING', '排队中'], ['RUNNING', '判题中'], ['AC', '通过 AC'], ['WA', '答案错误 WA'],
  ['TLE', '超时 TLE'], ['MLE', '内存超限 MLE'], ['RE', '运行错误 RE'], ['CE', '编译错误 CE'], ['SYSTEM_ERROR', '系统异常']
];

function badge(value) {
  const text = (verdicts.find(([code]) => code === value)?.[1])
    ?? ({DRAFT: '草稿', PUBLISHED: '已发布', CLOSED: '已关闭', ACTIVE: '启用', DISABLED: '停用'}[value] || value);
  const tone = ['AC', 'PUBLISHED', 'ACTIVE'].includes(value) ? ' ok'
    : ['WA', 'DISABLED', 'SYSTEM_ERROR', 'TLE', 'MLE', 'RE', 'CE'].includes(value) ? ' bad'
      : ['PENDING', 'RUNNING'].includes(value) ? ' wait' : '';
  return el('span', {className: 'status' + tone}, text);
}

function notify(message, error = false) {
  staffNotice.textContent = message;
  staffNotice.className = error ? 'error' : 'notice';
  staffNotice.hidden = !message;
}

async function operate(task, message) {
  try {
    await task();
    await refreshStaff();
    notify(message);
  } catch (error) {
    notify(error.message, true);
  }
}

function openDialog(title, body) {
  document.querySelector('#dialog-title').textContent = title;
  document.querySelector('#dialog-body').replaceChildren(body);
  if (!staffDialog.open) staffDialog.showModal();
}

function modalForm(title, fields, save, message, submitLabel = '保存', alternate = null) {
  const errorBox = el('p', {className: 'error', role: 'alert', hidden: true});
  const submit = el('button', {type: 'submit', className: alternate ? '' : 'primary'}, submitLabel);
  const alternateButton = alternate
    ? el('button', {type: 'button', className: alternate.className ?? 'primary', textContent: alternate.label})
    : null;
  const form = el('form', {}, fields, errorBox,
    el('div', {className: 'actions'}, submit, alternateButton));
  let pending = false;
  const run = async (task, notice) => {
    if (pending) return;
    pending = true;
    submit.disabled = true;
    if (alternateButton) alternateButton.disabled = true;
    errorBox.hidden = true;
    try {
      await task(new FormData(form));
      staffDialog.close();
      await refreshStaff();
      notify(notice);
    } catch (error) {
      errorBox.textContent = error.message;
      errorBox.hidden = false;
    } finally {
      pending = false;
      submit.disabled = false;
      if (alternateButton) alternateButton.disabled = false;
    }
  };
  form.addEventListener('submit', event => {
    event.preventDefault();
    void run(data => save(data), message);
  });
  if (alternateButton) alternateButton.addEventListener('click', event => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    void run(data => alternate.save(data), alternate.message ?? message);
  });
  openDialog(title, form);
}

async function showSubmission(id) {
  const body = el('div', {}, el('p', {}, '正在读取提交…'));
  openDialog('提交 #' + id, body);
  try {
    const detail = await api('/submissions/' + id);
    body.replaceChildren(badge(detail.status),
      el('p', {}, `${detail.problemTitle} · ${typeof languageLabel === 'function' ? languageLabel(detail.language) : detail.language} · ${date(detail.createdAt)}`),
      el('p', {}, [detail.timeUsedMs == null ? '' : `${detail.timeUsedMs} ms`,
        detail.memoryKb == null ? '' : `${detail.memoryKb} KB`].filter(Boolean).join(' · ')),
      detail.errorMessage
        ? (detail.status === 'CE' ? el('pre', {className: 'code-block'}, detail.errorMessage) : el('p', {}, detail.errorMessage))
        : el('span'),
      el('h3', {}, '提交代码'),
      typeof codeWithCopy === 'function' ? codeWithCopy(codeBlock(detail.code ?? '无代码', detail.language)) : codeBlock(detail.code ?? '无代码', detail.language),
      el('h3', {}, '判题诊断'));
    try {
      const report = await api('/submissions/' + id + '/diagnostics');
      body.append(report ? table(['测试点', '判定', '耗时', '类型'],
        (report.testCases || []).map(item => [String(item.caseId), badge(item.status),
          item.executionTimeMs == null ? '—' : item.executionTimeMs + ' ms', item.hidden ? '隐藏测试' : '公开样例']))
        : el('p', {}, '诊断暂不可用。正式判定见上方。'));
    } catch (error) {
      body.append(el('p', {className: 'error'}, '诊断读取失败。' + error.message));
    }
  } catch (error) {
    body.replaceChildren(el('p', {className: 'error'}, error.message));
  }
}

function submissionTable(items, showAssignment) {
  const headers = ['提交', '学生', '题目', '判定', '提交时间', '操作'];
  if (showAssignment) headers.splice(3, 0, '作业');
  return table(headers, items.map(item => {
    const row = [String(item.id), el('div', {}, item.displayName, el('small', {}, item.username)),
      item.problemTitle, badge(item.status), date(item.createdAt), btn('查看提交', () => showSubmission(item.id))];
    if (showAssignment) row.splice(3, 0, item.assignmentId
      ? (item.isPractice ? '课后练习 #' : '作业 #') + item.assignmentId : '自主练习');
    return row;
  }));
}

async function refreshStaff() {
  const version = ++staffRenderVersion;
  const path = location.hash.slice(1);
  staffView.setAttribute('aria-busy', 'true');
  const loading = setTimeout(() => {
    if (version === staffRenderVersion) staffLoading.hidden = false;
  }, 200);
  try {
    const {tab, view} = await renderStaff(path);
    if (version !== staffRenderVersion || !staffUser) return;
    staffView.replaceChildren(view);
    if(staffRole==='TEACHER' && path.startsWith('assignments/')) {
      const focus=new URLSearchParams(path.split('?')[1]).get('focus');
      if(focus==='topic' && matchMedia('(max-width:1000px)').matches) focusTeacherSection('.insight-focus');
      else window.scrollTo(0,0);
    }
    staffNav.querySelectorAll('a').forEach(link => {
      if (link.hash === '#' + tab) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
  } catch (error) {
    if (version === staffRenderVersion && staffUser) {
      staffView.replaceChildren(el('p', {className: 'error', role: 'alert'}, error.message), btn('重试', refreshStaff));
    }
  } finally {
    clearTimeout(loading);
    if (version === staffRenderVersion) {
      staffLoading.hidden = true;
      staffView.removeAttribute('aria-busy');
    }
  }
}

function setAccountMenu(open) {
  const panel = document.querySelector('#account-panel');
  const toggle = document.querySelector('#account-toggle');
  if (!panel || !toggle) return;
  panel.hidden = !open;
  toggle.setAttribute('aria-expanded', String(open));
}

async function openCourseSwitcher() {
  try {
    const courses = await api('/courses', {cache: 'no-store'});
    const active = Number((location.hash.match(/^#courses\/(\d+)/) || [])[1]) || null;
    const body = courses.length
      ? el('div', {className: 'course-picker'}, courses.map(course => {
          const choice = el('button', {type: 'button', className: 'course-choice' + (course.id === active ? ' current' : '')},
            el('strong', {}, course.title),
            el('span', {}, [course.code, course.description].filter(Boolean).join(' · ')));
          choice.onclick = () => {
            staffDialog.close();
            const target = '#courses/' + course.id;
            if (location.hash === target) void refreshStaff();
            else location.hash = target;
          };
          return choice;
        }))
      : el('p', {className: 'empty'}, '暂无可切换的课程。');
    openDialog('切换课程', body);
  } catch (error) {
    notify(error.message, true);
  }
}

function showStaffLogin(message = '') {
  staffUser = null;
  ++staffRenderVersion;
  if (staffDialog.open) staffDialog.close();
  setAccountMenu(false);
  staffView.replaceChildren();
  staffLoading.hidden = true;
  staffNav.hidden = true;
  document.querySelector('#staff-startup').hidden = true;
  document.querySelector('#staff-workspace').hidden = true;
  document.querySelector('#identity').hidden = true;
  document.querySelector('#staff-login').hidden = false;
  const error = document.querySelector('#login-error');
  error.textContent = message;
  error.hidden = !message;
}

function showStaff(user) {
  staffUser = user;
  document.querySelector('#staff-startup').hidden = true;
  document.querySelector('#staff-login').hidden = true;
  document.querySelector('#staff-workspace').hidden = false;
  staffNav.hidden = false;
  document.querySelector('#identity').hidden = false;
  const name = user.displayName || user.username;
  document.querySelector('#staff-name').textContent = name;
  document.querySelector('#account-display-name').textContent = name;
  document.querySelector('#account-username').textContent = '用户名：' + user.username;
  setAccountMenu(false);
  notify('');
  void refreshStaff();
}

async function startStaff(renderer) {
  renderStaff = renderer;
  const form = document.querySelector('#staff-login-form');
  const submit = form.querySelector('button');
  document.querySelector('#dialog-close').onclick = () => staffDialog.close();
  const accountToggle = document.querySelector('#account-toggle');
  const accountPanel = document.querySelector('#account-panel');
  if (accountToggle && accountPanel) {
    accountToggle.onclick = event => {
      event.stopPropagation();
      setAccountMenu(accountPanel.hidden);
    };
    accountPanel.addEventListener('click', event => event.stopPropagation());
    document.addEventListener('click', () => setAccountMenu(false));
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && !accountPanel.hidden) {
        setAccountMenu(false);
        accountToggle.focus();
      }
    });
  }
  const pwBtn = document.querySelector('#change-password');
  if (pwBtn) pwBtn.onclick = () => {
    setAccountMenu(false);
    modalForm('修改密码', [
      label('当前密码', input('currentPassword', '', {type: 'password', required: true, maxLength: 128, autocomplete: 'current-password'})),
      label('新密码（至少 6 位）', input('newPassword', '', {type: 'password', required: true, minLength: 6, maxLength: 72, autocomplete: 'new-password'})),
      label('确认新密码', input('confirmPassword', '', {type: 'password', required: true, minLength: 6, maxLength: 72, autocomplete: 'new-password'}))
    ], async data => {
      const currentPassword = data.get('currentPassword');
      const newPassword = data.get('newPassword');
      if (newPassword !== data.get('confirmPassword')) throw new Error('两次输入的新密码不一致。');
      await api('/me/password', {method: 'POST', json: {currentPassword, newPassword}});
    }, '密码已修改。', '确认修改');
  };
  document.querySelector('#logout').onclick = () => {
    setAccountMenu(false);
    clearSession();
    showStaffLogin();
  };
  window.addEventListener('hashchange', () => {
    if (staffUser) {
      notify('');
      void refreshStaff();
    }
  });
  window.addEventListener('oj:session-expired', () => showStaffLogin('登录已失效，请重新登录。'));
  form.addEventListener('submit', async event => {
    event.preventDefault();
    submit.disabled = true;
    try {
      const json = Object.fromEntries(new FormData(form));
      const login = await api('/auth/login', {method: 'POST', json, auth: false});
      if (login.user.role !== staffRole) throw new Error('请使用此工作区对应的角色登录。');
      sessionStorage.setItem('oj_token', login.token);
      sessionStorage.setItem('oj_user', JSON.stringify(login.user));
      form.reset();
      showStaff(login.user);
    } catch (error) {
      showStaffLogin(error.status===401?'用户名或密码不正确，请重试。':error.message);
    } finally {
      submit.disabled = false;
    }
  });
  if (!sessionStorage.getItem('oj_token')) return showStaffLogin();
  try {
    const user = await api('/me');
    if (user.role === staffRole) showStaff(user);
    else showStaffLogin('当前登录角色与此工作区不同。');
  } catch (error) {
    showStaffLogin(error.status===401?'登录已过期，请重新登录。':error.message);
  }
}
