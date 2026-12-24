'use strict';

const STATUS = {
  PENDING: '等待判题', RUNNING: '正在判题', AC: '答案正确', WA: '答案错误',
  TLE: '运行超时', RE: '运行错误', CE: '编译错误', MLE: '内存超限',
  SYSTEM_ERROR: '判题服务异常', ATTEMPTED: '已尝试', UNSTARTED: '未提交'
};
const DIFFICULTY = {1: '入门', 2: '简单', 3: '中等', 4: '困难'};
const ACTIVE = new Set(['PENDING', 'RUNNING']);
const POLL_INTERVAL = 2000;
const PAGE_SIZE = 20;
const byId = (id) => document.getElementById(id);
const workspace = byId('workspace');
const state = {user: null, controller: null, submitting: false, rateUntil: 0};

function setAccountMenu(open) {
  const panel = byId('account-panel');
  const toggle = byId('account-toggle');
  if (!panel || !toggle) return;
  panel.hidden = !open;
  toggle.setAttribute('aria-expanded', String(open));
}

function element(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value == null) continue;
    if (key === 'class') node.className = value;
    else node.setAttribute(key, value);
  }
  for (const child of children.flat()) {
    if (child != null) node.append(child instanceof Node ? child : String(child));
  }
  return node;
}

const text = (value, cls = '') => element('p', {class: cls}, value);
const link = (label, href, cls) => element('a', {href, class: cls}, label);
const panel = (...content) => element('section', {class: 'panel'}, ...content);
const empty = (message) => text(message, 'empty');

function action(label, callback, cls = 'button') {
  const button = element('button', {type: 'button', class: cls}, label);
  button.addEventListener('click', callback);
  return button;
}

function decorateStudyHeader(name) {
  const themes = new Map([
    ['courses','courses'], ['course','courses'], ['chapter','courses'],
    ['assignments','assignments'], ['assignment','assignments'], ['problems','problems'],
    ['solutions','solutions'], ['solution','solutions'], ['records','records'],
    ['mistakes','mistakes'], ['board','board']
  ]);
  const theme = themes.get(name);
  if (!theme) return;
  const header = workspace.querySelector('.page-head, .rank-head');
  if (!header) return;
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  const use = document.createElementNS(svg.namespaceURI, 'use');
  use.setAttribute('href', '/assets/section-art.svg#' + theme);
  svg.setAttribute('aria-hidden', 'true');
  svg.setAttribute('viewBox', '0 0 260 96');
  svg.classList.add('study-art');
  svg.append(use);
  header.classList.add('study-heading');
  header.append(svg);
}

function heading(title, subtitle, back, backText, extra = null) {
  return element('header', {class: 'page-head' + (extra ? ' page-head-has-action' : '')},
    back ? element('a', {class: 'crumb', href: back, 'aria-label': backText || '返回上一页', title: backText || '返回上一页'}) : null,
    element('h1', {}, title), subtitle ? text(subtitle, 'muted text') : null, extra);
}

function badge(label, tone = '') {
  return element('span', {class: 'badge ' + tone}, label);
}

function verdictBadge(status, includeCode = false) {
  const tone = status === 'AC' ? 'pass' : ACTIVE.has(status) ? 'wait' :
    ['UNSTARTED', 'ATTEMPTED'].includes(status) ? '' : 'fail';
  const label = STATUS[status] || '状态未知';
  return badge(includeCode && STATUS[status] ? status + ' · ' + label : label, tone);
}

function formatDate(value) {
  if (!value) return '未设置';
  const date = new Date(/(?:Z|[+-]\d{2}:\d{2})$/.test(value) ? value : value + 'Z');
  return Number.isNaN(date.getTime()) ? '时间未知' : date.toLocaleString('zh-CN', {hour12: false});
}

function isClosed(assignment) {
  const value = assignment.deadline;
  return assignment.status === 'CLOSED' ||
    Boolean(value && Date.parse(/(?:Z|[+-]\d{2}:\d{2})$/.test(value) ? value : value + 'Z') <= Date.now());
}

function route(path, values = {}) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(values)) {
    if (value != null && value !== '') search.set(key, value);
  }
  return '#' + path + (search.size ? '?' + search : '');
}

function parseRoute() {
  const [path = 'courses', search = ''] = (location.hash.slice(1) || 'home').split('?');
  return {path, params: new URLSearchParams(search)};
}

function positive(value) {
  const id = Number(value);
  return Number.isSafeInteger(id) && id > 0 ? id : null;
}

async function openCourseSwitcher() {
  try {
    const courses = await api('/courses', {cache: 'no-store'});
    const {path, params} = parseRoute();
    const [name, idValue] = path.split('/');
    const active = name === 'course' ? positive(idValue) : name === 'chapter' ? positive(params.get('course')) : null;
    const dlg = element('dialog', {class: 'jump course-dialog', 'aria-label': '切换课程'});
    const list = courses.length
      ? element('div', {class: 'course-picker'}, courses.map((course) => {
          const choice = element('button', {type: 'button', class: 'course-choice' + (course.id === active ? ' current' : '')},
            element('strong', {}, course.title),
            element('span', {}, [course.code, course.description].filter(Boolean).join(' · ')));
          choice.addEventListener('click', () => {
            dlg.close();
            const target = route('course/' + course.id);
            if (location.hash === target) void render();
            else location.hash = target;
          });
          return choice;
        }))
      : empty('暂无可切换的课程。');
    dlg.append(element('div', {},
      element('h2', {}, '切换课程'), list,
      element('div', {class: 'row between'}, action('关闭', () => dlg.close(), 'button plain'))));
    dlg.addEventListener('close', () => dlg.remove());
    document.body.append(dlg);
    dlg.showModal();
  } catch (error) {
    alert(describeError(error));
  }
}

function table(headers, rows) {
  return element('div', {class: 'table-wrap', role: 'region', 'aria-label': headers.join('、'), tabindex: '0'},
    element('table', {}, element('thead', {},
      element('tr', {}, headers.map((label) => element('th', {scope: 'col'}, label)))),
    element('tbody', {}, rows.map((row) => element('tr', {},
      row.map((content) => element('td', {}, content)))))));
}

function pagination(data, path, filters) {
  const totalPages = Math.max(1, Math.ceil(data.total / data.pageSize));
  if (totalPages === 1 && data.page === 1) return null;
  return element('div', {class: 'pagination'},
    data.page > 1 ? link('上一页', route(path, {...filters, page: data.page - 1}), 'button') : null,
    element('span', {class: 'muted small'}, '第 ' + data.page + ' / ' + totalPages + ' 页'),
    data.page < totalPages ? link('下一页', route(path, {...filters, page: data.page + 1}), 'button') : null);
}

function field(label, name, value, choices, options = {}) {
  const control = choices
    ? element('select', {name}, choices.map(([key, title]) => element('option', {value: key}, title)))
    : element('input', {name, type: options.type || 'search', min: options.min, maxlength: options.maxlength || 100, placeholder: options.placeholder});
  control.value = value ?? '';
  return element('label', {class: options.wide ? 'wide' : null}, label, control);
}

function filtersForm(path, fields, resetHref) {
  const form = element('form', {class: 'row filters'}, fields, element('button', {class: 'button', type: 'submit'}, '筛选'));
  // Reset only shows while a filter is active, so the bar stays quiet on an unfiltered page.
  const reset = link('重置', resetHref || '#' + path, 'button');
  reset.hidden = true;
  form.append(reset);
  const syncReset = () => {
    reset.hidden = ![...form.querySelectorAll('input:not([type="hidden"]), select')]
      .some((control) => control.value);
  };
  form.addEventListener('input', syncReset);
  form.addEventListener('change', syncReset);
  syncReset();
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    location.hash = route(path, Object.fromEntries(new FormData(form)));
  });
  return form;
}

function assignmentProgress(assignment) {
  const total = assignment.problems.length;
  const completed = assignment.problems.filter(({id}) => assignment.problemProgress?.[id] === 'AC').length;
  return {total, completed};
}

function progressLine(assignment) {
  const {total, completed} = assignmentProgress(assignment);
  if (!total) return element('div', {class: 'progress-line'}, text('本作业暂无题目', 'muted small'));
  return element('div', {class: 'progress-line'},
    text('已通过 ' + completed + ' / ' + total + ' 题', 'muted small'),
    element('progress', {max: total, value: completed, 'aria-label': '作业完成进度'}));
}

function assignmentList(assignments, chapters = [], classes = []) {
  if (!assignments.length) return empty('暂无已发布作业。');
  return element('ul', {class: 'list'}, assignments.map((assignment) => {
    const chapter = chapters.find((item) => item.id === assignment.chapterId);
    const group = classes.find((item) => item.id === assignment.classId);
    const {total, completed} = assignmentProgress(assignment);
    const details = [
      chapter?.title, group?.name, assignment.deadline ? '截止 ' + formatDate(assignment.deadline) : '无截止时间'
    ].filter(Boolean).join(' · ');
    const status = total > 0 && completed === total ? badge('已完成', 'pass') :
      isClosed(assignment) ? badge('已截止', 'fail') : badge('待完成', 'wait');
    return element('li', {class: 'assignment-item'},
      element('div', {class: 'row between'},
        link(assignment.title, route('assignment/' + assignment.id)), status),
      text(details, 'muted small'),
      progressLine(assignment));
  }));
}

function learningActivity(days) {
  if (!days?.length) return null;
  const counts = days.map(day => day.accepted + day.failed);
  const active = counts.filter(Boolean).length;
  const total = counts.reduce((sum, n) => sum + n, 0);
  const first = (new Date(days[0].date).getUTCDay() + 6) % 7;
  const weeks = Math.ceil((days.length + first) / 7);
  const summary = `${active} 天活跃 · ${total} 次提交`;
  const caption = element('span', {}, summary);
  const grid = element('div', {class: 'activity-days', style: `--weeks:${weeks}`,
    role: 'group', 'aria-label': '每日提交次数，方向键查看日期'});
  const cells = days.map((day, i) => {
    const count = counts[i];
    const level = count === 0 ? 0 : count <= 2 ? 1 : count <= 5 ? 2 : count <= 9 ? 3 : 4;
    const label = `${day.date} · ${count} 次提交`;
    const cell = element('span', {class: 'heat-' + level, role: 'img', 'aria-label': label,
      tabindex: i === days.length - 1 ? 0 : -1, style: i === 0 ? `grid-row:${first + 1}` : null});
    const show = () => { caption.textContent = label; };
    cell.addEventListener('pointerenter', show);
    cell.addEventListener('focus', show);
    cell.addEventListener('keydown', event => {
      const delta = {ArrowUp: -1, ArrowDown: 1, ArrowLeft: -7, ArrowRight: 7}[event.key];
      if (!delta) return;
      event.preventDefault();
      const next = cells[i + delta];
      if (!next) return;
      cell.tabIndex = -1;
      next.tabIndex = 0;
      next.focus();
    });
    return cell;
  });
  grid.append(...cells);
  const months = element('div', {class: 'activity-months', 'aria-hidden': true,
    style: 'grid-template-columns:repeat(' + weeks + ',1fr)'});
  days.forEach((day, index) => {
    const column = Math.floor((index + first) / 7) + 1;
    if (day.date.endsWith('-01') && column < weeks) {
      months.append(element('span', {style: 'grid-column:' + column}, Number(day.date.slice(5, 7)) + '月'));
    }
  });
  const reset = () => { caption.textContent = summary; };
  grid.addEventListener('pointerleave', reset);
  grid.addEventListener('focusout', reset);
  return element('section', {class: 'dashboard-section activity'},
    element('div', {class: 'dashboard-section-heading'}, element('h2', {}, '学习活跃度'),
      element('span', {class: 'muted'}, `近 ${days.length} 天 · UTC`)),
    months, grid, element('div', {class: 'activity-footer'}, caption,
      element('div', {class: 'activity-scale', 'aria-hidden': true}, '少',
        [0, 1, 2, 3, 4].map(n => element('i', {class: 'heat-' + n})), '多')));
}

function homeDeadline(value) {
  const date = new Date(/(?:Z|[+-]\d{2}:\d{2})$/.test(value) ? value : value + 'Z');
  const hours = Math.max(0, Math.floor((date - Date.now()) / 3600000));
  const remaining = hours < 1 ? '不足 1 小时' : hours < 24 ? `剩余 ${hours} 小时` :
    `剩余 ${Math.floor(hours / 24)} 天 ${hours % 24} 小时`;
  return date.toLocaleString('zh-CN', {month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit',
    hour12: false}) + ' 截止 · ' + remaining;
}

async function renderCourses(get) {
  const [courses, classes, assignments] = await Promise.all([
    get('/courses'), get('/classes'), get('/assignments')
  ]);
  const courseCards = courses.map((course) => {
    const groups = classes.filter((item) => item.courseId === course.id);
    const groupIds = new Set(groups.map(({id}) => id));
    const work = assignments.filter((item) => groupIds.has(item.classId));
    const progress = work.reduce((sum, item) => {
      const current = assignmentProgress(item);
      return {
        problems: sum.problems + current.total,
        completed: sum.completed + current.completed
      };
    }, {problems: 0, completed: 0});
    const percent = progress.problems
      ? Math.round(progress.completed / progress.problems * 100)
      : 0;

    const href = route('course/' + course.id);
    const pending = work.filter(item => !isClosed(item) &&
      item.problems.some(problem => item.problemProgress?.[problem.id] !== 'AC'));
    return element('article', {class: 'course-preview'},
      element('img', {src: '/ui/course-graph.png', alt: '', loading: 'lazy'}),
      element('div', {class: 'course-info'},
        element('div', {class: 'course-meta'}, course.code || '课程',
          badge(groups.map(group => group.name + (group.archived ? '（已归档）' : '')).join('、') || '暂未分班')),
        element('h2', {}, link(course.title, href)),
        course.description ? text(course.description, 'muted') : null,
        element('div', {class: 'course-completion'},
          element('div', {class: 'course-meta'},
            progress.problems ? `作业已通过 ${progress.completed} / ${progress.problems} 题` : '暂无作业题目',
            progress.problems ? element('strong', {}, percent + '%') : null),
          progress.problems ? element('progress', {max: progress.problems, value: progress.completed,
            'aria-label': course.title + '作业通过进度'}) : null),
        element('div', {class: 'course-meta course-footer'},
          element('span', {}, `${work.length} 项作业 · ${pending.length} 项待完成`),
          link('进入课程 →', href, 'button primary'))));
  });
  return [heading('我的课程', `已加入 ${courses.length} 门课程`),
    courseCards.length ? element('div', {class: 'course-catalog'}, courseCards) : empty('你还没有加入课程班级。')];
}

function nextExercise(assignment) {
  if (!assignment) return null;
  const remaining = assignment.problems.filter(p => assignment.problemProgress?.[p.id] !== 'AC');
  const attempted = remaining.find(p => assignment.problemProgress?.[p.id] === 'ATTEMPTED');
  const problem = attempted || remaining[0];
  if (!problem) return null;
  const href = route('problem/' + problem.id, {assignment: assignment.id});
  return {problem, attempted, href};
}

function homePractice(items, get) {
  const topics = new Map();
  const ranked = [...items].sort((a, b) => b.failedCount - a.failedCount);
  for (const item of ranked) {
    const topic = item.knowledgePoints.map(point => point.title.replace(/^【演示】\s*/, '').trim())
      .find(name => name && !topics.has(name));
    if (topic) topics.set(topic, item);
  }

  const retry = item => link('重练原题 →', route('problem/' + item.problemId, {
    assignment: item.assignmentId, back: route('mistake/' + item.problemId)
  }), 'home-review-action');
  const practice = element('section', {class: 'home-practice'},
    element('h3', {}, topics.size ? '薄弱知识点 · 针对性练习' : '针对性练习'));
  if (!topics.size) {
    const item = ranked[0];
    practice.append(text('对照判题结果，重新练习「' + item.title + '」。'), retry(item));
    return practice;
  }

  const used = new Set(items.map(item => item.problemId));
  for (const [topic, item] of topics) {
    const row = element('div', {class: 'home-practice-row'},
      element('strong', {}, topic), retry(item));
    practice.append(row);
    // Keep the original exercise available if the topic has no other visible problems.
    const query = new URLSearchParams({tag: topic, page: 1, pageSize: 5});
    get('/problems?' + query).catch(() => null).then(data => {
      const matches = (data?.items || []).filter(problem => !used.has(problem.id))
        .slice(0, topics.size === 1 ? 2 : 1);
      if (!matches.length) return;
      const back = route('problems', {tag: topic});
      row.replaceWith(...matches.map(problem => {
        used.add(problem.id);
        const level = DIFFICULTY[problem.difficulty];
        return element('div', {class: 'home-practice-row'},
          element('strong', {}, level ? topic + ' · ' + level : topic),
          link(problem.title + ' →', route('problem/' + problem.id, {back}), 'home-review-action'));
      }));
    });
  }
  return practice;
}

function homeReviewComplete(totals) {
  const corrected = totals?.corrected > 0;
  return element('div', {class: 'home-review-complete'},
    element('span', {class: 'home-review-check', 'aria-hidden': 'true'}, '✓'),
    element('strong', {}, corrected ? '太棒了，所有错题均已订正！' : '暂无待订正错题'),
    text(corrected ? '已订正 ' + totals.corrected + ' 道题，去试试新的挑战吧。' : '去题库挑一道感兴趣的题吧。', 'muted small'),
    link('继续挑战 →', '#problems', 'button primary'));
}

async function renderHome(get) {
  const previewSize = 5;
  const [courses, classes, assignments, recentResult, openMistakes, activity] = await Promise.all([
    get('/courses'),
    get('/classes'),
    get('/assignments'),
    get('/me/submissions?page=1&pageSize=' + previewSize).then(
      (data) => ({data, failed: false}),
      () => ({data: {items: []}, failed: true})
    ),
    get('/me/mistakes?state=OPEN&page=1&pageSize=' + previewSize).then(
      (data) => ({total: data.total, items: data.items || [], failed: false}),
      () => ({total: null, items: [], failed: true})
    ),
    get('/me/mistakes/stats?days=140').catch(() => null)
  ]);

  const pendingAssignments = assignments
    .filter((assignment) => {
      const progress = assignmentProgress(assignment);
      return !isClosed(assignment) && progress.completed < progress.total;
    })
    .sort((a, b) => {
      const left = a.deadline ? Date.parse(/(?:Z|[+-]\d{2}:\d{2})$/.test(a.deadline) ? a.deadline : a.deadline + 'Z') : Infinity;
      const right = b.deadline ? Date.parse(/(?:Z|[+-]\d{2}:\d{2})$/.test(b.deadline) ? b.deadline : b.deadline + 'Z') : Infinity;
      return left - right;
    });

  const totals = assignments.reduce((sum, assignment) => {
    const progress = assignmentProgress(assignment);
    return {
      problems: sum.problems + progress.total,
      completed: sum.completed + progress.completed
    };
  }, {problems: 0, completed: 0});

  const taskCards = pendingAssignments.slice(0, 6).map((assignment) => {
    const {total, completed} = assignmentProgress(assignment);
    const group = classes.find((item) => item.id === assignment.classId);
    const detail = [
      group?.name,
      assignment.deadline ? homeDeadline(assignment.deadline) : '无截止时间'
    ].filter(Boolean).join(' · ');
    return element('article', {class: 'dashboard-task'},
      element('div', {class: 'dashboard-task-head'},
        link(assignment.title, route('assignment/' + assignment.id)),
        badge(completed ? '进行中' : '待完成', 'wait')),
      text(detail || '课程作业', 'muted small'),
      element('div', {class: 'dashboard-task-progress'},
        element('div', {class: 'row between'},
          element('span', {}, '已通过 ' + completed + ' / ' + total + ' 题'),
          element('strong', {}, total ? Math.round(completed / total * 100) + '%' : '—')),
        total ? element('progress', {max: total, value: completed, 'aria-label': assignment.title + '完成进度'}) : null),
      link('查看作业 →', route('assignment/' + assignment.id), 'dashboard-task-action button'));
  });

  const recentItems = recentResult.data.items || [];
  const recentList = recentItems.length
    ? element('ul', {class: 'dashboard-submission-list'}, recentItems.map((item) =>
      element('li', {class: 'dashboard-submission'},
        element('div', {class: 'dashboard-submission-main'},
          link(item.problemTitle || ('提交 #' + item.id), route('submission/' + item.id)),
          text('提交 #' + item.id + ' · ' + formatDate(item.createdAt), 'muted small')),
        verdictBadge(item.status, true))))
    : empty(recentResult.failed ? '最近提交暂时无法加载，可前往提交记录查看。' : '还没有提交记录，选择一道题开始练习吧。');

  const userName = state.user?.displayName || state.user?.username || '同学';

  const recentSection = element('section', {class: 'dashboard-section home-recent'},
    element('div', {class: 'dashboard-section-heading'},
      element('h2', {}, '最近提交'),
      link('全部记录', '#records', 'dashboard-section-link')),
    recentList);
  const taskSection = element('section', {class: 'dashboard-section home-tasks'},
    element('div', {class: 'dashboard-section-heading'},
      element('h2', {}, '待完成作业'),
      pendingAssignments.length ? element('div', {class: 'row'},
        badge(pendingAssignments.length + ' 项待办', 'wait'),
        pendingAssignments.length > 2 ? link('查看全部作业', '#assignments', 'dashboard-section-link') : null) : null),
    taskCards.length
      ? element('div', {class: 'dashboard-task-list'}, taskCards)
      : empty('目前没有待完成作业，保持节奏继续练习。'));
  const reviewItems = openMistakes.items.map(item => {
    const topics = item.knowledgePoints.slice(0, 2).map(point => point.title.replace(/^【演示】\s*/, ''));
    return element('li', {}, element('a', {href: route('mistake/' + item.problemId)},
      element('span', {class: 'home-review-info'},
        element('strong', {title: item.title}, item.title),
        element('span', {class: 'muted'}, ['错误 ' + item.failedCount + ' 次', ...topics].join(' · '))),
      element('span', {class: 'home-review-action'}, '去订正 →')));
  });
  const compact = reviewItems.length > 0 && reviewItems.length <= 2;
  const reviewSection = element('section', {class: 'dashboard-section dashboard-review' + (compact ? ' compact-review' : '')},
    element('div', {class: 'dashboard-section-heading'},
      element('h2', {}, element('span', {class: 'review-icon', 'aria-hidden': 'true'}, '✦'), '智能错题复盘'),
      link('查看错题本 →', '#mistakes', 'dashboard-section-link')),
    reviewItems.length ? element('ul', {class: 'home-review-list'}, reviewItems)
      : openMistakes.failed ? empty('错题暂时无法加载，请前往错题本查看。') : homeReviewComplete(activity?.totals),
    compact ? homePractice(openMistakes.items, get) : null);

  const next = pendingAssignments[0];
  const exercise = nextExercise(next);
  const layout = element('div', {class: 'dashboard-layout'},
    element('div', {class: 'dashboard-main'}, taskSection, recentSection),
    element('aside', {class: 'dashboard-aside'},
      learningActivity(activity?.timeline) || element('section', {class: 'dashboard-section'},
        element('h2', {}, '学习活跃度'), empty('学习记录暂时无法加载。')),
      reviewSection));

  const hour = new Date().getHours();
  const greeting = hour < 6 ? '夜深了' : hour < 12 ? '上午好' : hour < 18 ? '下午好' : '晚上好';
  const reminder = next ? `还有 ${pendingAssignments.length} 项作业待完成，先从「${next.title}」开始吧。`
    : openMistakes.total ? `目前没有待完成的作业，还有 ${openMistakes.total} 道错题可以复练。` : '今天没有待完成的作业，去题库挑战一道新题吧。';
  const tile = (label, value, unit, icon, href) => element('a', {class: 'dashboard-metric', href},
    element('span', {class: 'metric-icon metric-icon-' + icon, 'aria-hidden': true,
      style: icon === 'check' && unit ? '--rate:' + value + '%' : null}),
    element('div', {}, element('span', {class: 'dashboard-metric-label'}, label),
      element('div', {class: 'dashboard-metric-value'}, element('strong', {}, value), element('span', {}, unit))));
  return [element('div', {class: 'study-home'},
    element('section', {class: 'home-welcome'},
      element('div', {}, element('h1', {}, greeting + '，' + userName), text(reminder, 'muted'),
        element('div', {class: 'row'},
          exercise ? link((exercise.attempted ? '继续答题 · ' : '开始答题 · ') + exercise.problem.title + ' →', exercise.href, 'button primary') :
            link('查看错题', '#mistakes', 'button'),
          link('自由练习', '#problems', next ? 'button' : 'button primary'))),
      element('img', {src: '/ui/home-algorithms.png', alt: ''})),
    classes.filter(group => !group.archived && group.announcement).map(group =>
      element('section', {class:'panel class-notice'},
        element('div', {class:'row'}, badge('班级公告'), link(group.name, route('course/' + group.courseId))),
        text(group.announcement, 'class-message'))),
    element('section', {class: 'dashboard-metrics', 'aria-label': '学习概览'},
      tile('我的课程', courses.length, '门', 'course', '#courses'),
      tile('待完成作业', pendingAssignments.length, '项', 'task', '#assignments'),
      tile('作业通过率', totals.problems ? Math.round(totals.completed / totals.problems * 100) : '—',
        totals.problems ? '%' : '', 'check', '#assignments'),
      tile('待订正错题', openMistakes.total ?? '—', openMistakes.failed ? '' : '题', 'mistake', '#mistakes?state=OPEN')),
    layout)];
}
async function renderCourse(id, get) {
  const [courses, chapters, classes] = await Promise.all([
    get('/courses'), get('/courses/' + id + '/chapters'), get('/classes')
  ]);
  const course = courses.find((item) => item.id === id);
  if (!course) throw new Error('当前账号无法查看此课程。');
  const outline = chapters.length ? element('ol', {class: 'course-outline'}, chapters.map(chapter =>
    element('li', {}, link(chapter.title, route('chapter/' + chapter.id, {course: id}))))) : empty('暂无章节。');
  return [
    heading(course.title, null, '#courses', '返回我的课程',
      action('切换课程', () => { void openCourseSwitcher(); }, 'button page-head-action')),
    ...classes.filter(group => group.courseId === id).map(group => panel(
      element('div', {class:'row'}, element('h2', {}, group.name),
        group.semester ? badge(group.semester) : null, group.archived ? badge('已归档') : null),
      group.description ? text(group.description, 'class-message muted') : null,
      group.announcement ? element('div', {class:'class-notice'},
        element('strong', {}, '班级公告'), text(group.announcement, 'class-message')) : null)),
    panel(element('h2', {class: 'outline-title'}, '课程大纲'), outline)
  ];
}

async function renderChapter(id, params, get) {
  const courseId = positive(params.get('course'));
  if (!courseId) throw new Error('请从课程页面打开章节。');
  const point = positive(params.get('point'));
  const page = positive(params.get('page')) || 1;
  const [chapters, points, problems] = await Promise.all([
    get('/courses/' + courseId + '/chapters'),
    get('/chapters/' + id + '/knowledge-points'),
    get('/chapters/' + id + '/problems?' + new URLSearchParams({
      page, pageSize: PAGE_SIZE, ...(point ? {knowledgePointId: point} : {})
    }))
  ]);
  const chapter = chapters.find((item) => item.id === id);
  if (!chapter) throw new Error('该章节不属于此课程。');
  const path = 'chapter/' + id;
  const backToChapter = route(path, {course: courseId, point, page});
  const cleanTopic = name => String(name || '').replace(/^【演示】\s*/, '');
  const pointLinks = [[null, '全部知识点'], ...points.map(({id: pointId, title}) => [pointId, cleanTopic(title)])];
  return [
    heading(chapter.title, null, route('course/' + courseId), '返回课程',
      action('切换课程', () => { void openCourseSwitcher(); }, 'button page-head-action')),
    panel(element('h2', {}, '知识点'),
      points.length ? element('ul', {class: 'list'}, points.map((item) =>
        element('li', {}, element('strong', {}, cleanTopic(item.title)), text(item.description || '', 'muted text')))) :
        empty('本章节暂无知识点。')),
    panel(element('h2', {}, '章节题目'),
      element('div', {class: 'row'}, pointLinks.map(([idValue, label]) => {
        const selected = link(label, route(path, {course: courseId, point: idValue}), 'button');
        if (idValue === point) selected.setAttribute('aria-current', 'true');
        return selected;
      })),
      problemTable(problems.items, backToChapter),
      pagination(problems, path, {course: courseId, point}))
  ];
}

async function renderAssignments(get) {
  const [assignments, classes] = await Promise.all([get('/assignments'), get('/classes')]);
  const classIds = new Set(assignments.map(({classId}) => classId));
  const courseIds = [...new Set(classes.filter(({id}) => classIds.has(id)).map(({courseId}) => courseId))];
  const chapters = (await Promise.all(courseIds.map((id) => get('/courses/' + id + '/chapters')))).flat();
  return [heading('作业', '查看已发布作业、截止时间和个人完成进度。'), panel(assignmentList(assignments, chapters, classes))];
}

function classSolutions({id, problems}, posts) {
  const order = new Map(problems.map((problem, index) => [problem.id, index]));
  const rank = post => order.get(post.problemId) ?? problems.length;
  const sorted = [...posts].sort((a, b) => rank(a) - rank(b));
  const stateLabel = {PENDING: '待审核', APPROVED: '已精选', DECLINED: '未采纳'};
  const stateTone = {PENDING: 'wait', APPROVED: 'pass', DECLINED: 'fail'};
  const wrap = element('div', {class: 'showcase-body'},
    text('在本次作业的正式 AC 提交详情中可以自愿投稿。教师精选后，作业截止才向本班开放。', 'showcase-hint'));
  if (!sorted.length) {
    wrap.append(empty('暂未开放班级优秀题解。完成作业并提交 AC 后，可在提交详情页自愿投稿。'));
    return wrap;
  }
  const nav = element('div', {class: 'showcase-nav', role: 'tablist', 'aria-label': '优秀题解题目列表'});
  const viewer = element('article', {class: 'showcase-viewer', role: 'tabpanel'});
  let activeIndex = 0;

  function selectSolution(index) {
    activeIndex = index;
    const item = sorted[index];
    [...nav.children].forEach((btn, i) => btn.setAttribute('aria-selected', String(i === index)));
    const message = text('', 'muted small');
    const withdraw = item.mine && item.state !== 'DECLINED'
      ? action('撤回投稿', async () => {
          if (!confirm('撤回后该题解会从班级和贡献榜移除，同一提交不能再次投稿。确认撤回？')) return;
          withdraw.disabled = true;
          try {
            await api('/assignments/' + id + '/showcase/' + item.submissionId, {method: 'DELETE'});
            await render();
          } catch (e) { message.textContent = e.message; withdraw.disabled = false; }
        }, 'button plain')
      : null;
    const headMeta = element('div', {class: 'row'},
      item.language ? badge(languageLabel(item.language)) : null,
      item.mine ? badge('我的投稿 · ' + (stateLabel[item.state] || item.state), stateTone[item.state] || '') : null,
      withdraw);
    viewer.replaceChildren(
      element('div', {class: 'showcase-head'},
        element('h3', {}, item.title), headMeta),
      element('div', {class: 'showcase-block'},
        element('h4', {}, '解题思路'),
        element('p', {class: 'showcase-note text'}, item.explanation || '暂无文字说明。')),
      element('div', {class: 'showcase-block'},
        element('h4', {}, '参考代码'),
        codeWithCopy(codeBlock(item.code || '', item.language))),
      message);
  }

  sorted.forEach((item, index) => {
    const num = String(index + 1).padStart(2, '0');
    const btn = element('button', {
      type: 'button',
      class: 'showcase-item',
      role: 'tab',
      'aria-selected': String(index === 0)
    },
      element('span', {class: 'showcase-index'}, num),
      element('span', {class: 'showcase-title'}, item.title),
      item.mine ? badge(stateLabel[item.state] || item.state, stateTone[item.state] || '') : null);
    btn.addEventListener('click', () => selectSolution(index));
    nav.append(btn);
  });

  selectSolution(0);
  wrap.append(element('div', {class: 'showcase-layout'}, nav, viewer));
  return wrap;
}

function offerSolution(submission) {
  const note=element('textarea',{maxlength:1500,rows:3,placeholder:'简述思路、复杂度和易错点','aria-label':'解题思路'});
  const consent=element('input',{type:'checkbox'});
  const status=text('','muted');
  status.setAttribute('role','status');
  const send=action('投稿给任课教师',async()=>{
    if(!note.value.trim() || !consent.checked) {
      status.textContent='请填写解题思路并确认授权。';return;
    }
    send.disabled=true;
    try {
      await api('/assignments/'+submission.assignmentId+'/showcase/'+submission.id,
        {method:'POST',json:{explanation:note.value.trim()}});
      status.textContent='投稿成功，可在作业详情查看审核状态或撤回。';
      note.disabled=consent.disabled=true;
    } catch(e) {status.textContent=e.message;send.disabled=false;}
  },'button primary');
  return element('details',{class:'panel student-solution'},element('summary',{},'分享我的题解'),
    text('仅限设置截止时间的作业。请先检查代码与注释，避免包含姓名、学号等个人信息。'),note,
    element('label',{},consent,' 我同意教师审核后，在作业截止后向本班匿名展示本次完整代码和思路，并统计题解贡献。'),
    element('div',{class:'row'},send,link('查看作业与投稿',route('assignment/'+submission.assignmentId,{tab:'solutions'}))),status);
}

function difficultyBadge(level) {
  return badge(DIFFICULTY[level] || '—', 'difficulty difficulty-' + level);
}

function progressTone(status) {
  if (!status || status === 'UNSTARTED') return 'unstarted';
  return status === 'AC' ? 'pass' : 'wait';
}

async function renderAssignment(id, params, get) {
  const assignment = await get('/assignments/' + id);
  const posts = assignment.deadline ? await get('/assignments/' + id + '/showcase') : null;
  const closed = isClosed(assignment);
  const scoreOf = pid => assignment.problemScores?.[pid] ?? assignment.problemScores?.[String(pid)];
  let earnedScore = 0;
  let totalScore = 0;
  const rows = assignment.problems.map(problem => {
    const status = assignment.problemProgress?.[problem.id] || 'UNSTARTED';
    const pts = Number(scoreOf(problem.id) ?? 0);
    totalScore += pts;
    if (status === 'AC') earnedScore += pts;
    return [
      '#' + problem.id, link(problem.title, route('problem/' + problem.id, {assignment: assignment.id})),
      pts ? badge(pts + ' 分') : '—',
      difficultyBadge(problem.difficulty), badge(STATUS[status] || '状态未知', progressTone(status))
    ];
  });
  const problemsPane = element('div', {class: 'assignment-pane', role: 'tabpanel'},
    rows.length ? table(['题号', '题目', '分值', '难度', '完成状态'], rows) : empty('本作业暂无可查看的题目。'));
  const solutionsPane = posts ? element('div', {class: 'assignment-pane', role: 'tabpanel', hidden: true},
    classSolutions(assignment, posts)) : null;

  const tabBar = element('div', {class: 'assignment-tabs', role: 'tablist', 'aria-label': '作业内容切换'});
  const problemsTab = element('button', {type: 'button', class: 'assignment-tab', role: 'tab', 'aria-selected': 'true'},
    '作业题目', element('span', {class: 'tab-count'}, String(rows.length)));
  tabBar.append(problemsTab);

  let solutionsTab = null;
  if (solutionsPane) {
    solutionsTab = element('button', {type: 'button', class: 'assignment-tab', role: 'tab', 'aria-selected': 'false'},
      '班级优秀题解', element('span', {class: 'tab-count'}, String(posts.length)));
    tabBar.append(solutionsTab);
  }

  const tab = params.get('tab');
  const switchTab = (target) => {
    const showSolutions = Boolean(target === 'solutions' && solutionsPane);
    problemsTab.setAttribute('aria-selected', String(!showSolutions));
    problemsPane.hidden = showSolutions;
    if (solutionsTab && solutionsPane) {
      solutionsTab.setAttribute('aria-selected', String(showSolutions));
      solutionsPane.hidden = !showSolutions;
    }
  };
  problemsTab.addEventListener('click', () => {
    switchTab('problems');
    history.replaceState(null, '', route('assignment/' + id));
  });
  if (solutionsTab) solutionsTab.addEventListener('click', () => {
    switchTab('solutions');
    history.replaceState(null, '', route('assignment/' + id, {tab: 'solutions'}));
  });
  if (tab === 'solutions') switchTab('solutions');

  const tabsHead = element('div', {class: 'assignment-tabs-bar'},
    tabBar,
    link('查看本作业提交', route('records', {assignment: id, back: route('assignment/' + id)}), 'assignment-records-link'));

  const {total, completed} = assignmentProgress(assignment);
  return [
    heading(assignment.title, null, '#assignments', '返回作业'),
    panel(element('div', {class: 'row between'}, element('h2', {}, '作业进度'),
      badge(total > 0 && completed === total ? '已完成' : closed ? '已截止' : '待完成',
        total > 0 && completed === total ? 'pass' : closed ? 'fail' : 'wait')),
      text([totalScore ? `当前得分 ${earnedScore} / ${totalScore} 分` : null,
        assignment.deadline ? '截止 ' + formatDate(assignment.deadline) : '无截止时间'].filter(Boolean).join(' · '), 'muted'),
      progressLine(assignment)),
    panel(tabsHead, problemsPane, solutionsPane)
  ];
}

function problemTable(problems, back, progress, filters) {
  if (!problems.length) return empty('没有符合条件的题目。');
  const headers = ['题号', '题目', '难度', '标签'];
  if (progress) headers.unshift('进度');
  return table(headers, problems.map(problem => {
    const status = progress?.get(problem.id);
    const href = route('problem/' + problem.id, {back});
    const row = [
      '#' + problem.id,
      link(problem.title, href),
      difficultyBadge(problem.difficulty),
      element('div', {class: 'row'}, problem.tags.map(tag => filters ?
        link(tag, route('problems', {...filters, tag}), 'badge topic') : badge(tag)))
    ];
    if (progress) {
      const label = status === 'AC' ? '✓ 已通过' : status ? '已尝试' : progress.partial ? '无近期记录' : '未尝试';
      const entry = link(label, href, 'badge problem-progress ' + progressTone(status));
      entry.setAttribute('aria-label', label + '，打开' + problem.title);
      row.unshift(entry);
    }
    return row;
  }));
}

async function renderProblems(params, get) {
  const page = positive(params.get('page')) || 1;
  const filters = {keyword: params.get('keyword') || '', difficulty: params.get('difficulty') || '', tag: params.get('tag') || ''};
  const query = new URLSearchParams({page, pageSize: PAGE_SIZE});
  for (const [name, value] of Object.entries(filters)) if (value) query.set(name, value);
  const [problems, history] = await Promise.all([
    get('/problems?' + query), get('/me/submissions?page=1&pageSize=100').catch(() => null)
  ]);
  const progress = history ? new Map() : null;
  if (history) {
    progress.partial = history.total > history.items.length;
    for (const item of history.items) {
      if (progress.get(item.problemId) !== 'AC') progress.set(item.problemId, item.status);
    }
  }
  const form = filtersForm('problems', [
    field('关键词', 'keyword', filters.keyword, null, {wide: true}),
    field('难度', 'difficulty', filters.difficulty, [['', '全部难度'], ...Object.entries(DIFFICULTY)]),
    field('标签', 'tag', filters.tag, null)
  ]);
  form.elements.keyword.placeholder = '搜索题目名称或描述    /';
  form.elements.tag.placeholder = '例如 动态规划';
  form.querySelector('[type=submit]').classList.add('primary');
  const list = element('div');
  const tabs = element('div', {class: 'bank-tabs'});
  const back = route('problems', {...filters, page});
  const groups = [['本页全部', () => true], ['已通过', p => progress.get(p.id) === 'AC'],
    ['已尝试', p => progress.has(p.id) && progress.get(p.id) !== 'AC'],
    [progress?.partial ? '无近期记录' : '未尝试', p => !progress.has(p.id)]];
  if (progress) {
    for (const [label, match] of groups) {
      const items = problems.items.filter(match);
      const tab = action(label + '  ' + items.length, () => {
        for (const other of tabs.children) other.setAttribute('aria-pressed', String(other === tab));
        list.replaceChildren(problemTable(items, back, progress, filters));
      }, 'bank-tab');
      tabs.append(tab);
    }
    tabs.firstChild.click();
  } else list.append(problemTable(problems.items, back, null, filters));
  const content = panel(form, tabs, list, pagination(problems, 'problems', filters));
  content.classList.add('bank');
  return [heading('题库练习', '共 ' + problems.total + ' 道题 · ' + (progress ?
    (progress.partial ? '进度仅统计最近 100 次提交' : '进度包含作业和自主练习') : '个人进度暂不可用')), content];
}

function sampleBlock(label, value) {
  const block = codeWithCopy(element('pre', {}, value), '复制');
  block.prepend(element('span', {class: 'muted small'}, label));
  return block;
}

function problemStatement(problem) {
  const samples = problem.samples || [];
  const sections = samples.map(sample => element('details', {open: ''},
    element('summary', {}, '样例 ' + sample.caseNo),
    element('div', {class: 'samples'},
      sampleBlock('输入', sample.input), sampleBlock('输出', sample.output)),
    sample.explanation && sample.explanation !== '公开样例' ? text(sample.explanation, 'muted text') : null));
  const statement = problem.statement.replace(/^【算法课程题库 v1\/[\w-]+】\s*/, '');
  const parts = statement.split(/^(输入(?:格式)?|输出(?:格式)?|(?:数据)?范围)[：:]/m);
  const body = [text(parts[0].trim(), 'text')];
  for (let i = 1; i < parts.length; i += 2) {
    body.push(element('h3', {}, parts[i]), text(parts[i + 1].trim(), 'text'));
  }
  const memory = problem.memoryLimitKb;
  const view = panel(element('div', {class: 'statement-head'},
    element('h2', {}, '题目描述'),
    badge(DIFFICULTY[problem.difficulty] || '难度未知', 'difficulty difficulty-' + problem.difficulty),
    element('div', {class: 'row muted small'},
      element('span', {}, '时间限制 ' + problem.timeLimitMs + ' ms'),
      element('span', {}, '内存限制 ' + (memory % 1024 === 0 ? memory / 1024 + ' MB' : memory + ' KB')))),
    ...body,
    element('h3', {}, '公开样例'), sections.length ? sections : empty('暂无公开样例。'));
  view.classList.add('statement');
  view.tabIndex = 0;
  return view;
}

function delay(ms, signal) {
  return new Promise((resolve) => {
    if (signal.aborted) return resolve();
    const timer = setTimeout(finish, ms);
    function finish() {
      clearTimeout(timer);
      signal.removeEventListener('abort', finish);
      resolve();
    }
    signal.addEventListener('abort', finish, {once: true});
  });
}

function describeError(error) {
  if (error.status === 503) return '判题服务暂时不可用，请稍后手动重试。';
  if (error instanceof TypeError) return '暂时无法连接服务器，请检查网络后重试。';
  return error.message;
}

function verdictSummary(submission) {
  const metrics = [];
  if (submission.timeUsedMs != null) metrics.push('耗时 ' + submission.timeUsedMs + ' ms');
  if (submission.memoryKb != null) metrics.push('内存 ' + submission.memoryKb + ' KB');
  if (submission.passedCases != null && submission.totalCases > 0) {
    metrics.push('公开样例已通过 ' + submission.passedCases + ' / ' + submission.totalCases);
  }
  return element('div', {class: 'stack'},
    element('div', {class: 'row'}, element('strong', {}, '提交 #' + submission.id), verdictBadge(submission.status, true)),
    metrics.length ? text(metrics.join(' · '), 'muted small') : null,
    submission.status === 'SYSTEM_ERROR' ? text('评测系统发生异常。代码草稿仍可编辑。', 'notice error') : null);
}

function resourceMetric(name, value, limit, unit, exceeded) {
  const measured = Number.isFinite(value) && value >= 0;
  const limited = Number.isFinite(limit) && limit > 0;
  const comparable = measured && limited;
  const over = exceeded || (comparable && value > limit);
  const tone = over ? 'over' : comparable ? 'within' : '';
  const label = over ? '已超限' : comparable ? '未超限' : '';
  const bar = element('div', {class: 'resource-track', 'aria-hidden': 'true'});
  if (comparable) {
    const fill = element('span');
    fill.style.width = Math.min(100, value / limit * 100) + '%';
    bar.append(fill);
  }
  return element('div', {class: 'resource ' + tone},
    element('dt', {class: 'small muted'}, name),
    element('dd', {},
      element('div', {class: 'resource-value'}, measured ? value : '—',
        measured ? element('small', {}, ' ' + unit) : null,
        label ? element('span', {class: 'resource-state'}, label) : null),
      bar, element('small', {}, limited ? '上限 ' + limit + ' ' + unit :
        limit === undefined ? '正在读取上限…' : '上限暂不可用')));
}

function submissionSummary(submission, problem) {
  const {status, timeUsedMs, memoryKb} = submission;
  const metrics = element('dl', {class: 'submission-metrics'});
  function compare({timeLimitMs, memoryLimitKb}) {
    metrics.replaceChildren(
      resourceMetric('单个测试最长耗时', timeUsedMs, timeLimitMs, 'ms', status === 'TLE'),
      resourceMetric('峰值内存', memoryKb, memoryLimitKb, 'KB', status === 'MLE'));
  }
  compare({});
  problem.then(limits => compare({timeLimitMs: null, memoryLimitKb: null, ...limits}));
  return element('div', {},
    element('div', {class: 'row between'}, element('h2', {}, '正式判题结果'), verdictBadge(status, true)),
    metrics,
    status === 'SYSTEM_ERROR' ? text('判题服务异常，请稍后重试。', 'notice error') : null,
    MISTAKE_VERDICTS.includes(status)
      ? link('查看错题复盘', route('mistake/' + submission.problemId, {attempt: submission.id}), 'button primary')
      : null);
}

function showDiagnostic(target, report, submission) {
  const cases = (report.testCases || []).filter((item) => !item.hidden);
  const passed = cases.filter((item) => item.status === 'AC' || item.passed === true).length;
  const message = report.diagnostics?.publicErrorMessage || submission.errorMessage;
  const {status} = submission;
  const hasRealMessage = Boolean(message && message !== 'Judge result: ' + status && message !== STATUS[status]);
  const hiddenFailure = cases.length && passed === cases.length && ['TLE', 'WA', 'MLE', 'RE'].includes(status);
  const explanation = hiddenFailure
    ? '已执行的公开样例均通过，但程序在隐藏测试中' + STATUS[status] + '，因此本次提交未通过。'
    : '正式判题包含公开样例和隐藏测试，这里只列出已执行的公开样例。';
  target.replaceChildren(element('div', {class: 'diagnostic-report'},
    element('div', {class: 'row between'}, element('h3', {}, '判题诊断'),
      cases.length ? text('已执行公开样例 · 通过 ' + passed + ' / ' + cases.length, 'muted small') : null),
    cases.length ? text(explanation, 'small diagnostic-note')
      : (hasRealMessage ? text(status === 'CE' ? '编译未通过，编译器报错如下：' : '诊断信息：', 'small diagnostic-note')
        : text('没有公开样例的诊断详情。', 'muted small')),
    hasRealMessage ? (status === 'CE' ? element('pre', {class: 'code-block'}, message) : text(message, 'text')) : null,
    cases.length ? element('ul', {class: 'list'}, cases.map((item) => {
      const time = item.executionTimeMs ?? item.timeUsedMs;
      return element('li', {class: 'row between'},
        element('span', {}, '公开样例 ' + (item.caseId ?? item.caseNo)),
        element('span', {class: 'row'}, item.status ? verdictBadge(item.status) : badge(item.passed ? '通过' : '未通过'),
          time != null ? element('span', {class: 'sample-time muted small'}, time + ' ms') : null));
    })) : null));
}

function reveal(node) {
  const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  node.scrollIntoView({block: 'nearest', behavior: reduced ? 'auto' : 'smooth'});
}

async function loadDiagnostic(target, submission, signal) {
  for (const wait of [0, 2000, 4000]) {
    if (wait) await delay(wait, signal);
    if (signal.aborted) return;
    try {
      const report = await api('/submissions/' + submission.id + '/diagnostics', {signal});
      if (signal.aborted) return;
      if (report) {
        showDiagnostic(target, report, submission);
        if (!target.closest('.submission-detail')) reveal(target);
        return;
      }
    } catch (error) {
      if (signal.aborted || error.status === 401) return;
      if ([403, 404].includes(error.status)) break;
    }
    if (!target.childElementCount) target.replaceChildren(text('诊断报告暂不可用，正式结果已显示。', 'muted small'));
  }
  if (!signal.aborted) target.replaceChildren(text('诊断报告暂不可用，正式结果已显示。', 'muted small'),
    action('重新加载诊断', () => {
      target.replaceChildren(text('正在加载诊断…', 'muted'));
      void loadDiagnostic(target, submission, signal);
    }));
}

async function watchSubmission(target, id, signal, initial, summary = verdictSummary) {
  const info = element('div');
  const diagnostic = element('div');
  const feedback = element('div', {role: 'status'});
  target.replaceChildren(info, feedback, diagnostic);
  info.append(initial ? summary(initial) : text('正在读取提交 #' + id + '…', 'muted'));
  const started = Date.now();
  let failures = 0;
  if (initial) await delay(POLL_INTERVAL, signal);
  while (!signal.aborted) {
    try {
      const submission = await api('/submissions/' + id, {signal, cache: 'no-store'});
      if (signal.aborted) return;
      info.replaceChildren(summary(submission));
      feedback.replaceChildren();
      failures = 0;
      if (!ACTIVE.has(submission.status)) {
        // The verdict grows the panel, so it can fall below the fold even when it was visible at submit time.
        if (!target.closest('.submission-detail')) reveal(target);
        target.classList.add('settled');
        target.classList.toggle('accepted', submission.status === 'AC');
        void loadDiagnostic(diagnostic, submission, signal);
        return;
      }
    } catch (error) {
      if (signal.aborted || error.status === 401) return;
      failures++;
      feedback.replaceChildren(text(describeError(error), 'notice error'));
      if ([403, 404].includes(error.status) || failures >= 5) {
        feedback.append(action('重新查询', () => void watchSubmission(target, id, signal, null, summary)));
        return;
      }
    }
    const age = Date.now() - started;
    await delay(failures ? Math.min(12000, 2000 * 2 ** failures) :
      age >= 60000 ? 10000 : age >= 20000 ? 5000 : POLL_INTERVAL, signal);
  }
}

async function renderProblem(id, params, get, signal) {
  const assignmentId = positive(params.get('assignment'));
  const [problem, assignment] = await Promise.all([
    get('/problems/' + id + (assignmentId ? '?assignmentId=' + assignmentId : '')),
    assignmentId ? get('/assignments/' + assignmentId) : Promise.resolve(null)
  ]);
  if (signal.aborted) return [];
  const back = params.get('back') || '';
  const fromMistake = /^#mistake\/\d+(?:\?|$)/.test(back);
  const returnPath = fromMistake ? back : assignment ? route('assignment/' + assignment.id) :
    /^#(?:problems(?:\?|$)|chapter\/\d+\?course=\d+)/.test(back) ? back : '#problems';
  const closed = Boolean(assignment && isClosed(assignment));
  const key = 'oj:draft:' + state.user.id + ':' + (assignmentId || 'practice') + ':' + id;
  const languageKey = key + ':language';
  const draftKey = lang => key + ':' + normalizeLanguage(lang);
  let language = 'python';
  try {
    const storedLanguage = localStorage.getItem(languageKey);
    if (storedLanguage && languageId(storedLanguage)) language = normalizeLanguage(storedLanguage);
  } catch { /* localStorage unavailable */ }
  function loadDraft(lang) {
    try {
      const scoped = localStorage.getItem(draftKey(lang));
      if (scoped !== null) return scoped;
      return normalizeLanguage(lang) === 'python' ? (localStorage.getItem(key) || '') : '';
    } catch {
      saved.textContent = '此浏览器无法读取本地草稿。';
      return '';
    }
  }
  const input = element('textarea', {id: 'source', name: 'code', spellcheck: 'false', maxlength: 200000,
    required: '', placeholder: '在这里输入 Python 代码'});
  const saved = element('span', {class: 'muted small', role: 'status'});
  input.value = loadDraft(language);
  function saveDraft() {
    try {
      const targetKey = draftKey(language);
      if (input.value) localStorage.setItem(targetKey, input.value);
      else localStorage.removeItem(targetKey);
      localStorage.setItem(languageKey, language);
      saved.textContent = input.value ? '草稿已保存在此浏览器' : '';
    } catch { saved.textContent = '本地草稿保存失败，请在离开前复制代码。'; }
  }
  input.addEventListener('input', saveDraft);
  const button = element('button', {type: 'submit', class: 'button primary'}, '提交代码');
  const alert = element('p', {class: 'notice error', role: 'alert', hidden: ''});
  const result = element('div', {class: 'verdict', role: 'status'}, empty('提交后在这里查看判题状态。'));
  const form = element('form', {class: 'panel coding'});
  const focusButton = action('专注编码', () => {
    const focused = form.closest('.workspace-grid').classList.toggle('focus-code');
    focusButton.textContent = focused ? '显示题面' : '专注编码';
    focusButton.setAttribute('aria-pressed', String(focused));
  }, 'button focus-button');
  const languageTitle = element('span', {id: 'editor-language-label'}, languageMeta(language).label);
  const languageFile = element('span', {class: 'muted small'}, '  /  ' + languageMeta(language).filename);
  const languageSelect = element('select', {id: 'language-select', class: 'language-select', 'aria-label': '编程语言'},
    SUPPORTED_LANGUAGES.map(item => element('option', {value: item.id}, item.label)));
  languageSelect.value = language;
  const languagePicker = element('label', {class: 'language-picker', for: 'language-select'},
    element('span', {class: 'language-picker-label'}, '编程语言'), languageSelect);
  const templateButton = action('填充模板', () => {
    const tpl = CODE_HINTS[language]?.[0]?.insert || '';
    if (!tpl) return;
    if (input.value.trim() && !window.confirm('当前编辑器已有代码，确定替换为 ' + languageMeta(language).label + ' 基础模板吗？')) return;
    if (typeof studio.setValue === 'function') studio.setValue(tpl);
    else input.value = tpl;
    saveDraft();
    if (typeof studio.focusEditor === 'function') studio.focusEditor();
  }, 'button plain');
  const lspStatus = element('span', {class: 'lsp-status muted small', role: 'status', hidden: ''}, '');
  const toolbar = element('div', {class: 'row between studio-toolbar'},
    element('h2', {}, languageTitle, languageFile),
    element('div', {class: 'row editor-actions'}, languagePicker, lspStatus, templateButton, saved, focusButton, button));
  const studio = studioEditor(input, form, signal, saveDraft, language);
  studio.onLspState = (lspState, lspLanguage) => {
    lspStatus.hidden = false;
    lspStatus.dataset.state = lspState;
    const label = languageMeta(lspLanguage).label;
    lspStatus.textContent = lspState === 'ready' ? `LSP 已连接 · ${label}`
      : lspState === 'connecting' ? `LSP 连接中 · ${label}` : 'LSP 不可用 · 使用内置提示';
  };
  function applyLanguage(next, swapDraft = false) {
    if (swapDraft) saveDraft();
    language = normalizeLanguage(next);
    const meta = languageMeta(language);
    languageSelect.value = language;
    languageTitle.textContent = meta.label;
    languageFile.textContent = '  /  ' + meta.filename;
    input.placeholder = '在这里输入 ' + meta.label + ' 代码';
    input.setAttribute('aria-label', meta.label + ' 源代码');
    if (typeof studio.setLanguage === 'function') studio.setLanguage(language);
    if (swapDraft) {
      const nextCode = loadDraft(language);
      if (typeof studio.setValue === 'function') studio.setValue(nextCode);
      else input.value = nextCode;
      saved.textContent = nextCode ? '已恢复该语言本地草稿' : '';
    }
  }
  languageSelect.addEventListener('change', () => {
    applyLanguage(languageSelect.value, true);
    alert.hidden = true;
    try { localStorage.setItem(languageKey, language); } catch {}
  });
  form.append(toolbar, studio,
    element('p', {class: 'muted small editor-hint'},
      'Tab 缩进   ·   Shift + Tab 取消缩进   ·   Ctrl + Enter 提交'), alert);
  const output = element('details', {class: 'panel output'},
    element('summary', {}, '评测结果'), result);
  let busy = false;
  let resultController;
  if (state.submitting) state.submitting.finally(() => { if (!signal.aborted) refreshButton(); });
  function refreshButton() {
    const wait = Math.max(0, Math.ceil((state.rateUntil - Date.now()) / 1000));
    const deadlinePassed = Boolean(assignment && isClosed(assignment));
    button.disabled = busy || Boolean(state.submitting) || wait > 0;
    button.textContent = busy ? '正在提交…' : wait > 0 ? wait + ' 秒后可提交' :
      deadlinePassed ? '提交课后练习' : '提交代码';
    if (!wait && !alert.hidden && alert.classList.contains('wait')) alert.hidden = true;
    return wait;
  }
  const tick = setInterval(refreshButton, 1000);
  signal.addEventListener('abort', () => { clearInterval(tick); resultController?.abort(); }, {once: true});
  function follow(submissionId, initial) {
    output.open = true;
    result.classList.remove('accepted');
    resultController?.abort();
    resultController = new AbortController();
    void watchSubmission(result, submissionId, resultController.signal, initial);
  }
  input.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      form.requestSubmit();
    }
  });
  applyLanguage(language);
  const existing = positive(params.get('submission'));
  if (existing) follow(existing);
  refreshButton();
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    refreshButton();
    if (button.disabled) return;
    if (!input.value.trim()) {
      alert.hidden = false;
      alert.className = 'notice error';
      alert.textContent = '请先输入 ' + languageMeta(language).label + ' 代码。';
      return;
    }
    if (input.value.length > 200000) {
      alert.hidden = false;
      alert.textContent = '代码超过 200000 个字符，请精简后提交。';
      return;
    }
    alert.hidden = true;
    busy = true;
    // 作业截止后仍保留作业关联，标记为课后练习。后端会再次校验提交时间。
    const request = api('/submissions', {method: 'POST', json: {
      problemId: id, assignmentId: assignmentId || undefined, language, code: input.value,
      practice: Boolean(assignment && isClosed(assignment))
    }});
    // Resolve the shared guard regardless of the HTTP outcome.
    state.submitting = request.then(() => {}, () => {});
    refreshButton();
    try {
      const created = await request;
      if (signal.aborted) return;
      // 保存提交编号，刷新页面后可继续跟踪本次判题。
      history.replaceState(null, '', route('problem/' + id, {assignment: assignmentId, back: params.get('back'), submission: created.id}));
      follow(created.id, created);
      reveal(result);
    } catch (error) {
      if (signal.aborted) return;
      alert.hidden = false;
      alert.className = 'notice error';
      alert.textContent = describeError(error);
      if (error.status === 429) {
        alert.textContent = '提交频率过高，请稍后重试。草稿已保留在编辑器中。';
        if (error.retryAfter > 0) {
          state.rateUntil = Date.now() + error.retryAfter * 1000;
          alert.className = 'notice wait';
          alert.textContent = '提交频率过高，请等待 ' + error.retryAfter + ' 秒后手动提交。草稿已保留。';
        }
      }
    } finally {
      busy = false;
      state.submitting = false;
      if (!signal.aborted) refreshButton();
    }
  });
  const title = heading(problem.title, null, returnPath, fromMistake ? '返回错题复盘' : assignment ? '返回作业' : '返回题目列表');
  const currentProblemUrl = route('problem/' + id, {assignment: assignmentId, back: params.get('back')});
  title.append(element('div', {class: 'row meta'},
    link('本题提交记录', route('records', {problem: id, assignment: assignmentId, back: currentProblemUrl})),
    !assignment || problem.visibility === 'class'
      ? link('优秀题解', route('solutions/' + id, {assignment: assignmentId, back: currentProblemUrl})) : null));
  return [title,
    closed ? text('作业已截止，后续提交记录为课后练习。', 'notice wait') : null,
    element('div', {class: 'grid workspace-grid'}, problemStatement(problem), splitGrip(),
      element('div', {class: 'problem-side'}, form, output))];
}

const SOLUTION_KINDS = {TEACHING_COMPARISON: '教学参考', ACCEPTED_REFERENCE: '通过型参考'};

async function renderSolutions(problemId, params, get) {
  const assignmentId = positive(params.get('assignment'));
  const backParam = params.get('back') || '';
  const returnToProblem = /^#problem\/\d+(?:\?|$)/.test(backParam)
    ? backParam
    : route('problem/' + problemId, {assignment: assignmentId});
  const filters = {assignment: assignmentId, strategy: params.get('strategy'), tag: params.get('tag'), back: backParam || null};
  const search = new URLSearchParams({page: positive(params.get('page')) || 1, pageSize: PAGE_SIZE});
  const scope = new URLSearchParams();
  if (assignmentId) {
    scope.set('assignmentId', assignmentId);
    search.set('assignmentId', assignmentId);
  }
  if (filters.strategy) search.set('strategy', filters.strategy);
  if (filters.tag) search.set('tag', filters.tag);
  const problemPath = '/problems/' + problemId;
  const [problem, data] = await Promise.all([
    get(problemPath + '?' + scope), get(problemPath + '/solutions?' + search)
  ]);
  const path = 'solutions/' + problemId;
  const rows = data.items.map(solution => [
    link(solution.title, route('solution/' + solution.id, {...filters, page: data.page})),
    solution.strategy, solution.timeComplexity, solution.spaceComplexity,
    element('div', {class: 'row'}, solution.tags.map(tag => badge(tag)))
  ]);
  return [
    heading('优秀题解', problem.title, returnToProblem, '返回题目'),
    panel(filtersForm(path, [
      assignmentId ? element('input', {type: 'hidden', name: 'assignment', value: assignmentId}) : null,
      backParam ? element('input', {type: 'hidden', name: 'back', value: backParam}) : null,
      field('算法策略', 'strategy', filters.strategy),
      field('标签', 'tag', filters.tag, null, {maxlength: 48})
    ], route(path, {assignment: assignmentId, back: backParam || null})), rows.length ? table(['题解', '算法策略', '时间复杂度', '空间复杂度', '标签'], rows)
      : empty('当前没有符合条件的公开题解。'),
    pagination(data, path, filters))
  ];
}

async function renderSolution(id, params, get) {
  const assignmentId = positive(params.get('assignment'));
  const path = '/solutions/' + id + (assignmentId ? '?assignmentId=' + assignmentId : '');
  const detail = await get(path);
  const {summary} = detail;
  const back = route('solutions/' + detail.problemId,
    {assignment: assignmentId, strategy: params.get('strategy'), tag: params.get('tag'),
      page: positive(params.get('page')), back: params.get('back') || null});
  return [
    heading(summary.title, null, back, '返回优秀题解'),
    panel(element('div', {class: 'row meta'}, badge(summary.strategy), badge(SOLUTION_KINDS[summary.kind]),
      badge('V' + summary.revision), summary.tags.map(tag => badge(tag))),
    element('h2', {}, '算法思想与实现思路'), text(detail.approach, 'text'),
    element('h2', {}, '复杂度分析'),
    element('dl', {}, element('dt', {}, '时间复杂度'), element('dd', {}, text(summary.timeComplexity, 'text')),
      element('dt', {}, '空间复杂度'), element('dd', {}, text(summary.spaceComplexity, 'text')))),
    panel(element('div', {class: 'row between'}, element('h2', {}, '参考代码'), badge(languageLabel(detail.language))),
      codeWithCopy(codeBlock(detail.referenceCode, detail.language))),
    detail.teacherComment ? panel(element('h2', {}, '教师点评'), text(detail.teacherComment, 'text')) : null
  ];
}

async function renderRecords(params, get) {
  const page = positive(params.get('page')) || 1;
  const status = STATUS[params.get('status')] ? params.get('status') : '';
  const problem = positive(params.get('problem'));
  const assignment = positive(params.get('assignment'));
  const backParam = params.get('back') || '';
  const safeBack = /^#(?:problem|assignment|mistake|chapter)\/\d+(?:\?|$)/.test(backParam) ? backParam : '';
  const returnHref = safeBack
    || (problem ? route('problem/' + problem, {assignment}) : assignment ? route('assignment/' + assignment) : null);
  const returnLabel = returnHref
    ? (returnHref.startsWith('#assignment/') ? '返回作业' : returnHref.startsWith('#mistake/') ? '返回错题复盘' : '返回题目')
    : null;
  const currentRecordsUrl = route('records', {status, problem, assignment, page: page > 1 ? page : null, back: safeBack || null});
  const query = new URLSearchParams({page, pageSize: PAGE_SIZE});
  if (status) query.set('status', status);
  if (problem) query.set('problemId', problem);
  if (assignment) query.set('assignmentId', assignment);
  const [records, assignments] = await Promise.all([
    get('/me/submissions?' + query),
    get('/assignments').catch(() => [])
  ]);
  const rows = records.items.map((item) => [
    link('#' + item.id, route('submission/' + item.id, {back: currentRecordsUrl}), null),
    link(item.problemTitle, route('problem/' + item.problemId, {assignment: item.assignmentId}), null),
    item.assignmentId ? (item.isPractice ? '课后练习 · ' : '作业 · ') +
      (assignments.find(({id}) => id === item.assignmentId)?.title || '#' + item.assignmentId) : '自主练习',
    verdictBadge(item.status, true), formatDate(item.createdAt)
  ]);
  return [heading('提交记录', '查看历史代码、正式评测结果和诊断。', returnHref, returnLabel),
    panel(filtersForm('records', [
      safeBack ? element('input', {type: 'hidden', name: 'back', value: safeBack}) : null,
      field('状态', 'status', status, [['', '全部状态'], ...Object.entries(STATUS).slice(0, 9).map(([key, title]) => [key, key + ' · ' + title])]),
      field('题号', 'problem', problem, null, {type: 'number', min: 1, placeholder: '输入题号'}),
      field('作业', 'assignment', assignment, [['', '全部'], ...assignments.map(({id, title}) => [id, title])])
    ]), rows.length ? table(['提交编号', '题目', '提交来源', '状态', '提交时间'], rows) : empty('没有符合条件的提交。'),
    pagination(records, 'records', {status, problem, assignment, back: safeBack || null}))];
}

async function renderSubmission(id, params, get, signal) {
  const submission = await get('/submissions/' + id);
  if (signal.aborted) return [];
  // Keep the verdict available even if the problem is no longer accessible.
  const problem = get('/problems/' + submission.problemId +
    (submission.assignmentId ? '?assignmentId=' + submission.assignmentId : '')).catch(() => null);
  const share=element('div',{hidden:true});
  const summary = current => {
    // 只有带截止时间的作业才提供投稿入口，课后练习即使通过也不能投稿。
    if(current.status==='AC' && current.assignmentId && !current.isPractice) {
      Promise.all([
        get('/assignments/'+current.assignmentId),
        get('/assignments/'+current.assignmentId+'/showcase').catch(()=>[])
      ]).then(([assignment, posts])=>{
        if(signal.aborted || !assignment.deadline) return;
        const mine = (posts || []).find(p => p.submissionId === current.id);
        if (mine) {
          const stateText = {PENDING: '待审核', APPROVED: '已精选', DECLINED: '未采纳'}[mine.state] || mine.state;
          share.replaceChildren(panel(element('div', {class: 'row between'},
            element('span', {}, '本次提交已投稿班级题解（状态：' + stateText + '）'),
            link('查看作业与投稿', route('assignment/' + current.assignmentId, {tab: 'solutions'})))));
        } else {
          share.replaceChildren(offerSolution(current));
        }
        share.hidden=false;
      }).catch(()=>{}); // A former class member can still read their submission.
    }
    return submissionSummary(current, problem);
  };
  const result = element('div', {class: 'verdict', role: 'status'});
  if (ACTIVE.has(submission.status)) {
    void watchSubmission(result, id, signal, submission, summary);
  } else {
    const diagnostic = element('div');
    result.append(summary(submission), diagnostic);
    void loadDiagnostic(diagnostic, submission, signal);
  }
  const backParam = params?.get('back') || '';
  const returnRecords = /^#(?:records|mistake\/\d+|problem\/\d+)(?:\?|$)/.test(backParam) ? backParam : '#records';
  const returnRecordsLabel = returnRecords.startsWith('#mistake/') ? '返回错题复盘'
    : returnRecords.startsWith('#problem/') ? '返回题目' : '返回提交记录';
  const title = heading(submission.problemTitle, null, returnRecords, returnRecordsLabel);
  title.append(element('div', {class: 'row muted small'},
    element('span', {}, '提交编号 #' + submission.id),
    element('span', {}, '提交时间 ' + formatDate(submission.createdAt))));
  return [
    element('div', {class: 'row between submission-heading'}, title,
      link('返回做题', route('problem/' + submission.problemId, {assignment: submission.assignmentId}), 'button primary')),
    element('div', {class: 'grid submission-detail'},
      panel(result),
      panel(element('div', {class: 'row'}, element('h2', {}, '提交代码'),
        submission.language ? badge(languageLabel(submission.language)) : null),
        codeWithCopy(codeBlock(submission.code || '', submission.language)))),
    share
  ];
}

function skeleton() {
  const sk = (cls) => element('div', {class: 'sk-line ' + cls, 'aria-hidden': 'true'});
  return element('div', {class: 'skeleton', role: 'status', 'aria-label': '正在加载'},
    sk('sk-title'),
    element('div', {class: 'sk-cards', 'aria-hidden': 'true'},
      element('div', {class: 'sk-card'}), element('div', {class: 'sk-card'}), element('div', {class: 'sk-card'})),
    element('div', {class: 'sk-panel', 'aria-hidden': 'true'},
      sk('sk-row wide'), sk('sk-row short'), sk('sk-row'), sk('sk-row wide'), sk('sk-row short')));
}

async function render() {
  state.controller?.abort();
  if (!state.user) return;
  const controller = new AbortController();
  state.controller = controller;
  const {path, params} = parseRoute();
  const [name, idValue] = path.split('/');
  const id = positive(idValue);
  const problemTab = params.get('assignment') ? 'assignments' : 'problems';
  const current = {course: 'courses', chapter: 'courses', assignment: 'assignments', problem: problemTab,
    solutions: problemTab, solution: problemTab, submission: 'records', mistake: 'mistakes'}[name] || name;
  for (const item of byId('navigation').querySelectorAll('a')) {
    if (item.hash === '#' + current) item.setAttribute('aria-current', 'page');
    else item.removeAttribute('aria-current');
  }
  workspace.replaceChildren(skeleton());
  workspace.setAttribute('aria-busy', 'true');
  const signal = controller.signal;
  const get = (pathValue) => api(pathValue, {signal, cache: 'no-store'});
  try {
    let content;
    if (name === 'home') content = await renderHome(get);
    else if (name === 'board') content = [await leaderboard(params,get,{showMine:true})];
    else if (name === 'courses') content = await renderCourses(get);
    else if (name === 'course' && id) content = await renderCourse(id, get);
    else if (name === 'chapter' && id) content = await renderChapter(id, params, get);
    else if (name === 'assignments') content = await renderAssignments(get);
    else if (name === 'assignment' && id) content = await renderAssignment(id, params, get);
    else if (name === 'problems') content = await renderProblems(params, get);
    else if (name === 'problem' && id) content = await renderProblem(id, params, get, signal);
    else if (name === 'solutions' && id) content = await renderSolutions(id, params, get);
    else if (name === 'solution' && id) content = await renderSolution(id, params, get);
    else if (name === 'records') content = await renderRecords(params, get);
    else if (name === 'mistakes') content = await renderMistakes(params, get);
    else if (name === 'mistake' && id) content = await renderMistake(id, params, get, signal);
    else if (name === 'submission' && id) content = await renderSubmission(id, params, get, signal);
    else content = [heading('页面不存在', null, '#courses', '返回我的课程')];
    if (signal.aborted) return;
    workspace.replaceChildren(...content.filter(Boolean));
    decorateStudyHeader(name);
    workspace.focus({preventScroll: true});
    window.scrollTo(0, 0);
  } catch (error) {
    if (signal.aborted) return;
    workspace.replaceChildren(panel(element('p', {class: 'notice error', role: 'alert'}, describeError(error)),
      action('重新加载', render)));
  } finally {
    if (!signal.aborted) workspace.removeAttribute('aria-busy');
  }
}

function showLogin(message = '') {
  state.controller?.abort();
  state.user = null;
  state.rateUntil = 0;
  setAccountMenu(false);
  workspace.hidden = true;
  workspace.replaceChildren();
  byId('startup').hidden = true;
  byId('navigation').hidden = true;
  byId('identity').hidden = true;
  byId('login-view').hidden = false;
  byId('login-error').hidden = !message;
  byId('login-error').textContent = message;
}

function showWorkspace(user) {
  state.user = user;
  byId('startup').hidden = true;
  byId('login-view').hidden = true;
  byId('navigation').hidden = false;
  byId('identity').hidden = false;
  const name = user.displayName || user.username;
  byId('user-name').textContent = name;
  byId('account-display-name').textContent = name;
  byId('account-username').textContent = '用户名：' + user.username;
  setAccountMenu(false);
  workspace.hidden = false;
  void render();
}

byId('login-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = event.currentTarget.querySelector('button');
  if (button.disabled) return;
  button.disabled = true;
  byId('login-error').hidden = true;
  try {
    const response = await api('/auth/login', {method: 'POST', auth: false, json: {
      username: byId('username').value.trim(), password: byId('password').value
    }});
    if (response.user.role !== 'STUDENT') throw new Error('请使用学生账号登录。');
    sessionStorage.setItem('oj_token', response.token);
    byId('password').value = '';
    showWorkspace(response.user);
  } catch (error) {
    showLogin(describeError(error));
  } finally {
    button.disabled = false;
  }
});

byId('password-button')?.addEventListener('click', () => {
  setAccountMenu(false);
  const dlg = element('dialog', {class: 'jump', 'aria-label': '修改密码'});
  const err = element('p', {class: 'notice error', role: 'alert', hidden: ''});
  const cur = element('input', {type: 'password', required: '', maxLength: 128, autocomplete: 'current-password', placeholder: '输入当前密码'});
  const next = element('input', {type: 'password', required: '', minLength: 6, maxLength: 72, autocomplete: 'new-password', placeholder: '输入新密码（至少 6 位）'});
  const confirmInput = element('input', {type: 'password', required: '', minLength: 6, maxLength: 72, autocomplete: 'new-password', placeholder: '再次输入新密码'});
  const submit = element('button', {type: 'submit', class: 'button primary'}, '确认修改');
  const cancel = action('取消', () => dlg.close(), 'button plain');
  const form = element('form', {},
    element('h2', {}, '修改密码'),
    element('label', {}, '当前密码', cur),
    element('label', {}, '新密码', next),
    element('label', {}, '确认新密码', confirmInput),
    err,
    element('div', {class: 'row between'}, cancel, submit));
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    err.hidden = true;
    if (next.value !== confirmInput.value) {
      err.textContent = '两次输入的新密码不一致。';
      err.hidden = false;
      return;
    }
    submit.disabled = true;
    try {
      await api('/me/password', {method: 'POST', json: {currentPassword: cur.value, newPassword: next.value}});
      dlg.close();
      alert('密码已修改成功。');
    } catch (error) {
      err.textContent = describeError(error);
      err.hidden = false;
    } finally {
      submit.disabled = false;
    }
  });
  dlg.addEventListener('close', () => dlg.remove());
  dlg.append(form);
  document.body.append(dlg);
  dlg.showModal();
  cur.focus();
});

byId('logout-button').addEventListener('click', () => {
  setAccountMenu(false);
  clearSession();
  history.replaceState(null, '', location.pathname + location.search);
  showLogin();
});
byId('account-toggle')?.addEventListener('click', (event) => {
  event.stopPropagation();
  setAccountMenu(byId('account-panel').hidden);
});
byId('account-panel')?.addEventListener('click', (event) => event.stopPropagation());
document.addEventListener('click', () => setAccountMenu(false));
document.addEventListener('keydown', (event) => {
  const panel = byId('account-panel');
  if (event.key === 'Escape' && panel && !panel.hidden) {
    setAccountMenu(false);
    byId('account-toggle')?.focus();
  }
});
window.addEventListener('oj:session-expired', () => showLogin('登录已过期，请重新登录。'));
window.addEventListener('hashchange', () => { void render(); });
window.addEventListener('pagehide', () => state.controller?.abort());
window.addEventListener('pageshow', (event) => { if (event.persisted) void render(); });

async function init() {
  if (!sessionStorage.getItem('oj_token')) return showLogin();
  try {
    const user = await api('/me', {cache: 'no-store'});
    if (user.role !== 'STUDENT') {
      clearSession();
      return showLogin('请使用学生账号登录。');
    }
    showWorkspace(user);
  } catch (error) {
    showLogin(error.status === 401 ? '登录已过期，请重新登录。' : describeError(error));
  }
}
void init();
