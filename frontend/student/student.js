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

function heading(title, subtitle, back, backText) {
  return element('header', {class: 'page-head'},
    back ? link('← ' + backText, back, 'crumb') : null,
    element('h1', {}, title), subtitle ? text(subtitle, 'muted text') : null);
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
    : element('input', {name, type: options.type || 'search', min: options.min, maxlength: options.maxlength || 100});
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
          badge(groups.map(group => group.name).join('、') || '暂未分班')),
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

async function renderHome(get) {
  const [courses, classes, assignments, recentResult, openMistakes, activity] = await Promise.all([
    get('/courses'),
    get('/classes'),
    get('/assignments'),
    get('/me/submissions?page=1&pageSize=5').then(
      (data) => ({data, failed: false}),
      () => ({data: {items: []}, failed: true})
    ),
    get('/me/mistakes?state=OPEN&page=1&pageSize=1').then(
      (data) => ({total: data.total, failed: false}),
      () => ({total: null, failed: true})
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

  const recentSection = element('section', {class: 'dashboard-section'},
    element('div', {class: 'dashboard-section-heading'},
      element('div', {},
        element('h2', {}, '最近提交'),
        null),
      link('全部记录', '#records', 'dashboard-section-link')),
    recentList);
  const taskSection = element('section', {class: 'dashboard-section'},
    element('div', {class: 'dashboard-section-heading'},
      element('div', {},
        element('h2', {}, '待完成作业'),
        null),
      pendingAssignments.length ? badge(pendingAssignments.length + ' 项待办', 'wait') : null),
    taskCards.length
      ? element('div', {class: 'dashboard-task-list'}, taskCards)
      : empty('目前没有待完成作业，保持节奏继续练习。'),
    pendingAssignments.length > 6
      ? link('查看全部作业', '#assignments', 'dashboard-section-link')
      : null);
  const reviewSection = element('section', {class: 'dashboard-section dashboard-review'},
    element('div', {class: 'review-icon', 'aria-hidden': 'true'}, '✦'),
    element('div', {}, element('h2', {}, '智能错题复盘'),
      text(openMistakes.failed ? '错题数量暂时无法加载。' : openMistakes.total ? '还有 ' + openMistakes.total + ' 道错题等待订正。' : '暂无待订正错题。', 'muted small'),
      link('查看错题本 →', '#mistakes', 'dashboard-section-link')));

  const next = pendingAssignments[0];
  const exercise = nextExercise(next);
  const layout = element('div', {class: 'dashboard-layout'},
    element('div', {class: 'dashboard-main'}, taskSection, recentSection),
    element('aside', {class: 'dashboard-aside'},
      learningActivity(activity?.timeline), reviewSection));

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
    element('section', {class: 'dashboard-metrics', 'aria-label': '学习概览'},
      tile('我的课程', courses.length, '门', 'course', '#courses'),
      tile('待完成作业', pendingAssignments.length, '项', 'task', '#assignments'),
      tile('作业通过率', totals.problems ? Math.round(totals.completed / totals.problems * 100) : '—',
        totals.problems ? '%' : '', 'check', '#assignments'),
      tile('待订正错题', openMistakes.total ?? '—', openMistakes.failed ? '' : '题', 'mistake', '#mistakes?state=OPEN')),
    layout)];
}
async function renderCourse(id, get) {
  const [courses, groups, chapters, assignments] = await Promise.all([
    get('/courses'), get('/classes'), get('/courses/' + id + '/chapters'), get('/assignments')
  ]);
  const course = courses.find((item) => item.id === id);
  if (!course) throw new Error('当前账号无法查看此课程。');
  const classes = groups.filter((item) => item.courseId === id);
  const classIds = new Set(classes.map(({id: classId}) => classId));
  const chapterList = chapters.length ? element('ul', {class: 'list'}, chapters.map((chapter) =>
    element('li', {}, link(chapter.title, route('chapter/' + chapter.id, {course: id}))))) : empty('暂无章节。');
  return [
    heading(course.title, course.description, '#courses', '我的课程'),
    element('div', {class: 'grid'},
      panel(element('h2', {}, '课程章节'), chapterList),
      panel(element('h2', {}, '所属班级与作业'),
        text(classes.map(({name}) => name).join('、') || '未加入班级', 'muted'),
        assignmentList(assignments.filter((item) => classIds.has(item.classId)), chapters, classes)))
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
  const pointLinks = [[null, '全部知识点'], ...points.map(({id: pointId, title}) => [pointId, title])];
  return [
    heading(chapter.title, null, route('course/' + courseId), '返回课程'),
    panel(element('h2', {}, '知识点'),
      points.length ? element('ul', {class: 'list'}, points.map((item) =>
        element('li', {}, element('strong', {}, item.title), text(item.description || '', 'muted text')))) :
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

async function renderAssignment(id, get) {
  const [assignment, classes] = await Promise.all([get('/assignments/' + id), get('/classes')]);
  const group = classes.find((item) => item.id === assignment.classId);
  const chapters = group ? await get('/courses/' + group.courseId + '/chapters') : [];
  const chapter = chapters.find((item) => item.id === assignment.chapterId);
  const closed = isClosed(assignment);
  const rows = assignment.problems.map((problem) => [
    '#' + problem.id, link(problem.title, route('problem/' + problem.id, {assignment: assignment.id})),
    DIFFICULTY[problem.difficulty] || '—', verdictBadge(assignment.problemProgress?.[problem.id] || 'UNSTARTED')
  ]);
  return [
    heading(assignment.title, assignment.description, '#assignments', '返回作业'),
    panel(element('div', {class: 'row between'}, element('h2', {}, '作业进度'),
      badge(assignmentProgress(assignment).total > 0 && assignmentProgress(assignment).completed === assignmentProgress(assignment).total ? '已完成' : closed ? '已截止' : '待完成', assignmentProgress(assignment).total > 0 && assignmentProgress(assignment).completed === assignmentProgress(assignment).total ? 'pass' : closed ? 'fail' : 'wait')),
      text([group?.name, chapter?.title, assignment.deadline ? '截止 ' + formatDate(assignment.deadline) :
        '无截止时间'].filter(Boolean).join(' · '), 'muted'),
      progressLine(assignment),
      closed ? text('作业已截止，继续练习的提交单独记录。', 'notice wait') : null),
    panel(element('div', {class: 'row between'}, element('h2', {}, '作业题目'),
      link('查看本作业提交', route('records', {assignment: id}))),
      rows.length ? table(['题号', '题目', '难度', '完成状态'], rows) : empty('本作业暂无可查看的题目。'))
  ];
}

function problemTable(problems, back, progress, filters) {
  if (!problems.length) return empty('没有符合条件的题目。');
  const headers = ['题号', '题目', '难度', '标签'];
  if (progress) headers.unshift('进度');
  return table(headers, problems.map(problem => {
    const status = progress?.get(problem.id);
    const row = [
      '#' + problem.id,
      link(problem.title, route('problem/' + problem.id, {back})),
      badge(DIFFICULTY[problem.difficulty] || '—', 'difficulty difficulty-' + problem.difficulty),
      element('div', {class: 'row'}, problem.tags.map(tag => filters ?
        link(tag, route('problems', {...filters, tag}), 'badge topic') : badge(tag)))
    ];
    if (progress) row.unshift(status === 'AC' ? badge('✓ 已通过', 'pass') :
      status ? badge('已尝试', 'wait') : element('span', {class: 'muted small'}, progress.partial ? '无近期记录' : '未尝试'));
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

function problemStatement(problem) {
  const samples = problem.samples || [];
  const sections = samples.map(sample => element('details', {open: ''},
    element('summary', {}, '样例 ' + sample.caseNo),
    element('div', {class: 'samples'},
      element('div', {}, text('输入', 'muted small'), codeWithCopy(element('pre', {}, sample.input), '复制')),
      element('div', {}, text('输出', 'muted small'), codeWithCopy(element('pre', {}, sample.output), '复制'))),
    sample.explanation && sample.explanation !== '公开样例' ? text(sample.explanation, 'muted text') : null));
  const statement = problem.statement.replace(/^【算法课程题库 v1\/[\w-]+】\s*/, '');
  const parts = statement.split(/^(输入(?:格式)?|输出(?:格式)?|(?:数据)?范围)[：:]/m);
  const body = [text(parts[0].trim(), 'text')];
  for (let i = 1; i < parts.length; i += 2) {
    body.push(element('h3', {}, parts[i]), text(parts[i + 1].trim(), 'text'));
  }
  const view = panel(element('h2', {}, '题目描述'), ...body,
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

function showDiagnostic(target, report, submission) {
  const cases = (report.testCases || []).filter((item) => !item.hidden);
  const passed = cases.filter((item) => item.status === 'AC' || item.passed === true).length;
  const message = report.diagnostics?.publicErrorMessage;
  target.replaceChildren(element('div', {}, element('h3', {}, '判题诊断'),
    cases.length ? text('已执行公开样例 · 通过 ' + passed + ' / ' + cases.length, 'muted small') :
      text('没有公开样例的诊断详情。', 'muted small'),
    message ? text(message === 'Judge result: ' + submission.status ? STATUS[submission.status] : message, 'text') : null,
    cases.length ? element('ul', {class: 'list'}, cases.map((item) => element('li', {class: 'row between'},
      element('span', {}, '公开样例 ' + (item.caseId ?? item.caseNo)),
      element('span', {}, ...(item.status ? [verdictBadge(item.status)] : [badge(item.passed ? '通过' : '未通过')]),
        (item.executionTimeMs ?? item.timeUsedMs) != null ? ' · ' + (item.executionTimeMs ?? item.timeUsedMs) + ' ms' : null)
    ))) : null));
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
        reveal(target);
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

async function watchSubmission(target, id, signal, initial) {
  const info = element('div');
  const diagnostic = element('div');
  const feedback = element('div', {role: 'status'});
  target.replaceChildren(info, feedback, diagnostic);
  info.append(initial ? verdictSummary(initial) : text('正在读取提交 #' + id + '…', 'muted'));
  const started = Date.now();
  let failures = 0;
  if (initial) await delay(POLL_INTERVAL, signal);
  while (!signal.aborted) {
    try {
      const submission = await api('/submissions/' + id, {signal, cache: 'no-store'});
      if (signal.aborted) return;
      info.replaceChildren(verdictSummary(submission));
      feedback.replaceChildren();
      failures = 0;
      if (!ACTIVE.has(submission.status)) {
        // The verdict grows the panel, so it can fall below the fold even when it was visible at submit time.
        reveal(target);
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
        feedback.append(action('重新查询', () => void watchSubmission(target, id, signal)));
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
  const input = element('textarea', {id: 'source', name: 'code', spellcheck: 'false', maxlength: 200000,
    required: '', placeholder: '在这里输入 Python 代码'});
  const saved = element('span', {class: 'muted small', role: 'status'});
  try { input.value = localStorage.getItem(key) || ''; } catch { saved.textContent = '此浏览器无法读取本地草稿。'; }
  function saveDraft() {
    try {
      if (input.value) localStorage.setItem(key, input.value);
      else localStorage.removeItem(key);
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
  const toolbar = element('div', {class: 'row between studio-toolbar'},
    element('h2', {}, 'Python', element('span', {class: 'muted small'}, '  /  main.py')),
    element('div', {class: 'row'}, saved, focusButton, button));
  input.setAttribute('aria-label', 'Python 源代码');
  form.append(toolbar, studioEditor(input, form, signal, saveDraft),
    element('p', {class: 'muted small editor-hint'}, 'Tab 缩进   ·   Shift + Tab 取消缩进   ·   Ctrl + Enter 提交'), alert);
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
      alert.textContent = '请先输入 Python 代码。';
      return;
    }
    if (input.value.length > 200000) {
      alert.hidden = false;
      alert.textContent = '代码超过 200000 个字符，请精简后提交。';
      return;
    }
    alert.hidden = true;
    busy = true;
    const request = api('/submissions', {method: 'POST', json: {
      problemId: id, assignmentId: assignmentId || undefined, language: 'python', code: input.value,
      practice: Boolean(assignment && isClosed(assignment))
    }});
    // Resolve the shared guard regardless of the HTTP outcome.
    state.submitting = request.then(() => {}, () => {});
    refreshButton();
    try {
      const created = await request;
      if (signal.aborted) return;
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
  title.append(element('div', {class: 'row meta'},
    badge('#' + problem.id), badge(assignment ? '作业 · ' + assignment.title : '自主练习'),
    badge(DIFFICULTY[problem.difficulty] || '难度未知', 'difficulty difficulty-' + problem.difficulty), badge(problem.timeLimitMs + ' ms'),
    badge(problem.memoryLimitKb + ' KB'), link('本题提交记录', route('records', {problem: id, assignment: assignmentId})),
    !assignment || problem.visibility === 'class'
      ? link('优秀题解', route('solutions/' + id, {assignment: assignmentId})) : null));
  return [title,
    closed ? text('作业已截止，后续提交记录为课后练习。', 'notice wait') : null,
    element('div', {class: 'grid workspace-grid'}, problemStatement(problem), splitGrip(),
      element('div', {class: 'problem-side'}, form, output))];
}

const SOLUTION_KINDS = {TEACHING_COMPARISON: '教学参考', ACCEPTED_REFERENCE: '通过型参考'};

async function renderSolutions(problemId, params, get) {
  const assignmentId = positive(params.get('assignment'));
  const filters = {assignment: assignmentId, strategy: params.get('strategy'), tag: params.get('tag')};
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
    heading('优秀题解', problem.title, route('problem/' + problemId, {assignment: assignmentId}), '返回题目'),
    panel(filtersForm(path, [
      assignmentId ? element('input', {type: 'hidden', name: 'assignment', value: assignmentId}) : null,
      field('算法策略', 'strategy', filters.strategy),
      field('标签', 'tag', filters.tag, null, {maxlength: 48})
    ], route(path, {assignment: assignmentId})), rows.length ? table(['题解', '算法策略', '时间复杂度', '空间复杂度', '标签'], rows)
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
    {assignment: assignmentId, strategy: params.get('strategy'), tag: params.get('tag'), page: positive(params.get('page'))});
  return [
    heading(summary.title, null, back, '返回优秀题解'),
    panel(element('div', {class: 'row meta'}, badge(summary.strategy), badge(SOLUTION_KINDS[summary.kind]),
      badge('V' + summary.revision), summary.tags.map(tag => badge(tag))),
    element('h2', {}, '算法思想与实现思路'), text(detail.approach, 'text'),
    element('h2', {}, '复杂度分析'),
    element('dl', {}, element('dt', {}, '时间复杂度'), element('dd', {}, text(summary.timeComplexity, 'text')),
      element('dt', {}, '空间复杂度'), element('dd', {}, text(summary.spaceComplexity, 'text')))),
    panel(element('div', {class: 'row between'}, element('h2', {}, '参考代码'), badge(detail.language)),
      codeWithCopy(codeBlock(detail.referenceCode, detail.language))),
    detail.teacherComment ? panel(element('h2', {}, '教师点评'), text(detail.teacherComment, 'text')) : null
  ];
}

async function renderRecords(params, get) {
  const page = positive(params.get('page')) || 1;
  const status = STATUS[params.get('status')] ? params.get('status') : '';
  const problem = positive(params.get('problem'));
  const assignment = positive(params.get('assignment'));
  const query = new URLSearchParams({page, pageSize: PAGE_SIZE});
  if (status) query.set('status', status);
  if (problem) query.set('problemId', problem);
  if (assignment) query.set('assignmentId', assignment);
  const records = await get('/me/submissions?' + query);
  const assignments = records.items.some((item) => item.assignmentId) ? await get('/assignments') : [];
  const rows = records.items.map((item) => [
    link('#' + item.id, route('submission/' + item.id), null), item.problemTitle,
    item.assignmentId ? (item.isPractice ? '课后练习 · ' : '作业 · ') +
      (assignments.find(({id}) => id === item.assignmentId)?.title || '#' + item.assignmentId) : '自主练习',
    verdictBadge(item.status, true), formatDate(item.createdAt)
  ]);
  return [heading('提交记录', '查看历史代码、正式评测结果和诊断。'),
    panel(filtersForm('records', [
      field('状态', 'status', status, [['', '全部状态'], ...Object.entries(STATUS).slice(0, 9).map(([key, title]) => [key, key + ' · ' + title])]),
      field('题号', 'problem', problem, null, {type: 'number', min: 1}),
      field('作业', 'assignment', assignment, [['', '全部'], ...assignments.map(({id, title}) => [id, title])])
    ]), rows.length ? table(['提交编号', '题目', '提交来源', '状态', '提交时间'], rows) : empty('没有符合条件的提交。'),
    pagination(records, 'records', {status, problem, assignment}))];
}

async function renderSubmission(id, get, signal) {
  const submission = await get('/submissions/' + id);
  if (signal.aborted) return [];
  const result = element('div', {class: 'verdict', role: 'status'});
  void watchSubmission(result, id, signal, submission);
  const failure = ['WA', 'TLE', 'MLE', 'RE', 'CE'].includes(submission.status);
  return [
    heading('提交 #' + id, submission.problemTitle + ' · ' + formatDate(submission.createdAt), '#records', '返回提交记录'),
    element('div', {class: 'grid'},
      panel(element('div', {class: 'row between'}, element('h2', {}, '提交代码'),
        link('打开题目', route('problem/' + submission.problemId, {assignment: submission.assignmentId}))),
      codeWithCopy(codeBlock(submission.code || '', submission.language))),
      panel(element('h2', {}, '评测结果'), result),
      failure ? panel(element('h2', {}, '错题分析'),
        text('本次失败提交 #' + id + ' 已记入智能错题本，可在复盘中查看 AI 分析与推荐练习。', 'muted'),
        element('div', {class: 'row'}, link('打开本题错题复盘', route('mistake/' + submission.problemId, {attempt: id}), 'button'))) : null)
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
    else if (name === 'courses') content = await renderCourses(get);
    else if (name === 'course' && id) content = await renderCourse(id, get);
    else if (name === 'chapter' && id) content = await renderChapter(id, params, get);
    else if (name === 'assignments') content = await renderAssignments(get);
    else if (name === 'assignment' && id) content = await renderAssignment(id, get);
    else if (name === 'problems') content = await renderProblems(params, get);
    else if (name === 'problem' && id) content = await renderProblem(id, params, get, signal);
    else if (name === 'solutions' && id) content = await renderSolutions(id, params, get);
    else if (name === 'solution' && id) content = await renderSolution(id, params, get);
    else if (name === 'records') content = await renderRecords(params, get);
    else if (name === 'mistakes') content = await renderMistakes(params, get);
    else if (name === 'mistake' && id) content = await renderMistake(id, params, get, signal);
    else if (name === 'submission' && id) content = await renderSubmission(id, get, signal);
    else content = [heading('页面不存在', null, '#courses', '我的课程')];
    if (signal.aborted) return;
    workspace.replaceChildren(...content.filter(Boolean));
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
  byId('user-name').textContent = user.displayName || user.username;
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
    localStorage.setItem('oj_token', response.token);
    byId('password').value = '';
    showWorkspace(response.user);
  } catch (error) {
    showLogin(describeError(error));
  } finally {
    button.disabled = false;
  }
});

byId('logout-button').addEventListener('click', () => {
  clearSession();
  history.replaceState(null, '', location.pathname + location.search);
  showLogin();
});
window.addEventListener('oj:session-expired', () => showLogin('登录已过期，请重新登录。'));
window.addEventListener('hashchange', () => { void render(); });
window.addEventListener('pagehide', () => state.controller?.abort());
window.addEventListener('pageshow', (event) => { if (event.persisted) void render(); });

async function init() {
  if (!localStorage.getItem('oj_token')) return showLogin();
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
