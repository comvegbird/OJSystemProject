const visibilityNames = {public: '公开练习', class: '班级专用', hidden: '草稿 / 已下架'};
const difficultyNames = ['入门', '简单', '中等', '困难'];
const save = (path, method, json) => api(path, {method, json});
const textField = (caption, name, value, maxlength, required = true) => label(caption, input(name, value, {required, maxLength: maxlength}));
const descriptionField = (value, maxLength = 2000) => label('说明', box('description', value, {maxLength}));
const actions = (...buttons) => el('div', {className: 'actions'}, buttons);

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
    return el('div', {}, titleBar(chapter.title, el('a', {href: '#courses/' + courseId}, '返回课程'),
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
      String(chapter.sortOrder), chapter.title, actions(el('a', {href: '#courses/' + courseId + '/' + chapter.id}, '管理知识点'),
        btn('编辑章节', () => editChapter(course, chapter)))
    ]))));
  }
  return el('div', {}, titleBar('课程与知识点'),
    panel(null, table(['课程代码', '课程', '说明', '操作'], courses.map(course => [
      course.code, course.title, course.description || '—', el('a', {href: '#courses/' + course.id}, '管理章节')
    ]))));
}

function editClass(courses, group) {
  const courseChoice = select('courseId', courses.map(course => [course.id, course.title]), courses[0]?.id, {required: true});
  modalForm(group ? '编辑班级' : '新建班级', [
    group ? null : label('课程', courseChoice),
    textField('班级名称', 'name', group?.name, 128)
  ], data => save(group ? '/classes/' + group.id : '/classes', group ? 'PUT' : 'POST',
    group ? {name: data.get('name')} : {courseId: Number(data.get('courseId')), name: data.get('name')}), '班级已保存。');
}

async function classView(classId) {
  const [courses, classes] = await Promise.all([api('/courses'), api('/classes')]);
  if (!classId) {
    const create = btn('新建班级', () => editClass(courses), 'primary');
    create.disabled = !courses.length;
    return el('div', {}, titleBar('班级', create), panel(null, table(['编号', '班级', '课程', '操作'], classes.map(group => [
      '#' + group.id, group.name, courses.find(course => course.id === group.courseId)?.title ?? '—',
      actions(el('a', {href: '#classes/' + group.id}, '管理成员'), btn('编辑班级', () => editClass(courses, group)))
    ]))));
  }
  const group = classes.find(item => item.id === classId);
  if (!group) throw new Error('找不到可管理的班级。');
  const path = '/classes/' + classId + '/students';
  const students = await api(path);
  const add = () => modalForm('添加学生', [textField('学生用户名', 'username', '', 64)],
    data => save(path, 'POST', {username: data.get('username')}), '学生已加入班级。', '添加');
  return el('div', {}, titleBar(group.name, el('a', {href: '#classes'}, '全部班级'), btn('添加学生', add, 'primary')),
    panel('班级成员', table(['编号', '姓名', '用户名', '操作'], students.map(student => [
      '#' + student.id, student.displayName, student.username, btn('移除', () => {
        modalForm('移除班级成员', [el('p', {}, '将 ' + student.displayName + ' 移出本班？')],
          () => save(path + '/' + student.id, 'DELETE'), '已移除班级成员。', '确认移除');
      }, 'danger')
    ]))));
}

function testRows(caption, initial, hidden) {
  const rows = el('div');
  const max = hidden ? 50 : 10;
  const appendRow = (value = {}) => {
    if (rows.children.length >= max) return;
    const row = el('div', {className: 'case'},
      label('输入', box('input', value.input ?? '', {maxLength: hidden ? 500000 : 10000})),
      label('预期输出', box('output', value.output ?? '', {maxLength: 10000})),
      btn('删除此组', () => row.remove()));
    rows.append(row);
  };
  initial.forEach(appendRow);
  return {
    field: el('fieldset', {}, el('legend', {}, caption), rows, btn('添加' + caption, () => appendRow())),
    read: () => Array.from(rows.children, row => ({
      input: row.querySelector('[name=input]').value,
      output: row.querySelector('[name=output]').value,
      ...(!hidden && row.dataset.explanation ? {explanation: row.dataset.explanation} : {})
    }))
  };
}

function editProblem(problem, casesOnly = false) {
  const samples = testRows('公开样例', problem?.samples ?? [{}], false);
  if (problem?.samples) Array.from(samples.field.querySelectorAll('.case'), (row, index) => {
    row.dataset.explanation = problem.samples[index]?.explanation ?? '';
  });
  const hidden = testRows('隐藏测试', [], true);
  const cases = [samples.field, hidden.field];
  const isCreating = !problem;
  const fields = casesOnly ? [
    el('p', {}, '保存会替换全部用例。现有隐藏测试内容不可读取；请重新输入要保留的隐藏测试。'), cases
  ] : [
    textField('题目标题', 'title', problem?.title, 200),
    label('题面', box('statement', problem?.statement, {required: true, maxLength: 20000})),
    el('div', {className: 'form-row'},
      label('可见范围', select('visibility', Object.entries(visibilityNames), problem?.visibility ?? 'class')),
      label('难度', select('difficulty', difficultyNames.map((name, i) => [i + 1, name]), problem?.difficulty ?? 1)),
      label('时限（ms）', input('timeLimitMs', problem?.timeLimitMs ?? 1000, {type: 'number', required: true, min: 100, max: 10000})),
      label('内存（KB）', input('memoryLimitKb', problem?.memoryLimitKb ?? 65536, {type: 'number', required: true, min: 1024, max: 1048576}))),
    textField('标签（用逗号分隔）', 'tags', problem?.tags.join('，'), 210, false),
    isCreating ? cases : null
  ];
  modalForm(casesOnly ? '维护测试用例' : isCreating ? '新建题目' : '编辑题目', fields, data => {
    const testCases = {samples: samples.read(), hiddenTestCases: hidden.read()};
    if (casesOnly) return save('/problems/' + problem.id + '/test-cases', 'PUT', testCases);
    const body = {title: data.get('title'), statement: data.get('statement'), difficulty: Number(data.get('difficulty')),
      timeLimitMs: Number(data.get('timeLimitMs')), memoryLimitKb: Number(data.get('memoryLimitKb')),
      visibility: data.get('visibility'), tags: data.get('tags').split(/[,，]/).map(tag => tag.trim()).filter(Boolean)};
    return isCreating ? save('/problems', 'POST', {...body, ...testCases}) : save('/problems/' + problem.id, 'PATCH', body);
  }, casesOnly ? '测试用例已保存。' : '题目已保存。', isCreating ? '创建题目' : '保存');
}

function openProblemEdit(problem, casesOnly = false) {
  return operateDialog(async () => editProblem(await api('/problems/' + problem.id), casesOnly));
}

async function operateDialog(task) {
  try {
    await task();
  } catch (error) {
    openDialog('读取失败', el('p', {className: 'error'}, error.message));
  }
}

function relatePoints(problem) {
  return operateDialog(async () => {
    const [courses, preselected] = await Promise.all([api('/courses'), api('/problems/' + problem.id + '/knowledge-points')]);
    const groups = await Promise.all(courses.map(async course => {
      const chapters = await api('/courses/' + course.id + '/chapters');
      return Promise.all(chapters.map(async chapter => {
        const points = await api('/chapters/' + chapter.id + '/knowledge-points');
        return points.map(point => [point.id, course.title + ' / ' + chapter.title + ' / ' + point.title]);
      }));
    }));
    const choices = groups.flat(2);
    const available = new Set(choices.map(([id]) => id));
    const retained = preselected.filter(id => !available.has(id));
    const checkboxes = choices.map(([id, title]) =>
      label(title, input('point', id, {type: 'checkbox', checked: preselected.includes(id)})));
    modalForm('关联知识点', [el('p', {}, problem.title), choices.length ? el('div', {className: 'checklist'}, checkboxes)
      : el('p', {}, '请先在课程章节中新建知识点。')], data =>
      save('/problems/' + problem.id + '/knowledge-points', 'PUT',
        {knowledgePointIds: [...retained, ...data.getAll('point').map(Number)]}), '知识点关联已保存。');
  });
}

async function problemView(params) {
  const keyword = params.get('keyword') ?? '';
  const page = Number(params.get('page')) || 1;
  const data = await api('/problems?' + query({page, keyword}));
  const filter = el('form', {className: 'filters'}, label('搜索题目', input('keyword', keyword, {maxLength: 100})), el('button', {}, '搜索'));
  filter.onsubmit = event => {
    event.preventDefault();
    location.hash = 'problems?' + query({keyword: new FormData(filter).get('keyword')});
  };
  return el('div', {}, titleBar('题库', btn('新建题目', () => editProblem(), 'primary')),
    panel(null, filter, table(['编号', '题目', '可见范围', '难度', '操作'], data.items.map(problem => [
      '#' + problem.id, problem.title, visibilityNames[problem.visibility], difficultyNames[problem.difficulty - 1],
      problem.canManage ? actions(btn('编辑题目', () => openProblemEdit(problem)), btn('维护测试用例', () => openProblemEdit(problem, true)),
        btn('关联知识点', () => relatePoints(problem)),
        el('a', {href: '#solutions/' + problem.id}, '管理题解')) : '供教学选用'
    ])), pager(data, page => { location.hash = 'problems?' + query({page, keyword}); })));
}

function deadlineInput(value) {
  if (!value) return '';
  const utc = new Date(value.endsWith('Z') ? value : value + 'Z');
  const local = new Date(utc.getTime() - utc.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 16);
}

function editAssignment(classes, assignment) {
  return operateDialog(async () => {
    const groups = new Map(classes.map(group => [group.id, group]));
    const courseIds = [...new Set(classes.map(group => group.courseId))];
    const chapters = new Map(await Promise.all(courseIds.map(async id => [id, await api('/courses/' + id + '/chapters')])));
    const groupSelect = select('classId', classes.map(group => [group.id, group.name]), assignment?.classId ?? classes[0]?.id,
      {required: true, disabled: Boolean(assignment)});
    const chapterSelect = select('chapterId', []);
    const updateChapters = (selected = '') => {
      const course = groups.get(Number(groupSelect.value))?.courseId;
      const choices = [['', '未关联章节'], ...(chapters.get(course) ?? []).map(chapter => [chapter.id, chapter.title])];
      chapterSelect.replaceChildren(...choices.map(([id, text]) => el('option', {value: id}, text)));
      chapterSelect.value = String(selected ?? '');
    };
    groupSelect.onchange = () => updateChapters();
    updateChapters(assignment?.chapterId);
    const chosen = new Map((assignment?.problems ?? []).map(problem => [problem.id, problem.title]));
    const selected = el('div', {className: 'actions'});
    const matches = el('div');
    const search = input('problemSearch', '', {type: 'search', maxLength: 100});
    const renderSelected = () => {
      selected.replaceChildren(...Array.from(chosen, ([id, title]) => btn('移除 ' + title, () => {
        chosen.delete(id);
        renderSelected();
      })));
      if (!chosen.size) selected.append(el('small', {}, '尚未选题。'));
    };
    let searchVersion = 0;
    const searchProblems = async (page = 1) => {
      const version = ++searchVersion;
      try {
        const data = await api('/problems?' + query({keyword: search.value, page, pageSize: 20}));
        if (version !== searchVersion) return;
        const items = data.items.filter(item => item.visibility !== 'hidden');
        matches.replaceChildren(table(['题目', '操作'], items.map(item => [item.title, btn('选用 ' + item.title, () => {
          chosen.set(item.id, item.title);
          renderSelected();
        })])), pager(data, searchProblems));
      } catch (error) {
        if (version === searchVersion) matches.replaceChildren(el('p', {className: 'error'}, error.message));
      }
    };
    renderSelected();
    search.addEventListener('keydown', event => {
      if (event.key === 'Enter') {
        event.preventDefault();
        void searchProblems();
      }
    });
    modalForm(assignment ? '编辑草稿作业' : '新建作业', [
      textField('作业标题', 'title', assignment?.title, 200), descriptionField(assignment?.description, 5000),
      el('div', {className: 'form-row'}, label('班级', groupSelect), label('章节', chapterSelect),
        label('截止时间（浏览器本地时间）', input('deadline', deadlineInput(assignment?.deadline), {type: 'datetime-local'}))),
      el('fieldset', {}, el('legend', {}, '作业题目'), selected,
        el('div', {className: 'form-row'}, label('搜索可用题目', search), btn('查找题目', () => searchProblems())), matches)
    ], data => {
      const deadline = data.get('deadline');
      const json = {classId: Number(groupSelect.value), chapterId: Number(data.get('chapterId')) || null,
        title: data.get('title'), description: data.get('description'),
        deadline: deadline ? new Date(deadline).toISOString().slice(0, -1) : null, problemIds: [...chosen.keys()]};
      if (!json.problemIds.length) throw new Error('请选择至少一道作业题。');
      return assignment ? save('/assignments/' + assignment.id, 'PUT', json) : save('/assignments', 'POST', json);
    }, '草稿作业已保存。', '保存草稿');
    void searchProblems();
  });
}

function assignmentEditActions(classes, assignment) {
  if (assignment.status !== 'DRAFT') return null;
  return actions(btn('编辑草稿', () => editAssignment(classes, assignment)),
    btn('发布作业', () => modalForm('发布作业', [el('p', {}, '发布后本班学生可查看并提交。作业题目和截止时间将锁定。')],
      () => save('/assignments/' + assignment.id + '/publish', 'POST'), '作业已发布。', '确认发布'), 'primary'));
}

async function assignmentView(id, params) {
  const classes = await api('/classes');
  if (!id) {
    const assignments = await api('/assignments');
    const create = btn('新建作业', () => editAssignment(classes), 'primary');
    create.disabled = !classes.length;
    return el('div', {}, titleBar('作业', create),
      panel(null, table(['作业', '班级', '状态', '截止时间', '操作'], assignments.map(assignment => [
        assignment.title, classes.find(group => group.id === assignment.classId)?.name, badge(assignment.status),
        date(assignment.deadline), el('a', {href: '#assignments/' + assignment.id}, '查看作业')
      ]))));
  }
  const path = '/assignments/' + id;
  const filters = {page: Number(params.get('page')) || 1, studentId: params.get('studentId'),
    status: params.get('status'), problemId: params.get('problemId')};
  const [assignment, stats, students, submissions] = await Promise.all([
    api(path), api(path + '/statistics'), api(path + '/students'), api(path + '/submissions?' + query(filters))
  ]);
  const filter = el('form', {className: 'filters'},
    label('学生', select('studentId', [['', '全部学生'], ...students.map(s => [s.studentId, s.displayName + ' · ' + s.username])], filters.studentId ?? '')),
    label('判定', select('status', verdicts, filters.status ?? '')),
    label('题目', select('problemId', [['', '全部题目'], ...assignment.problems.map(p => [p.id, p.title])], filters.problemId ?? '')),
    el('button', {}, '筛选'));
  const navigate = params => { location.hash = 'assignments/' + id + '?' + query(params); };
  filter.onsubmit = event => {
    event.preventDefault();
    navigate(Object.fromEntries(new FormData(filter)));
  };
  const metrics = [['完成学生', stats.acceptedStudents + '/' + stats.studentCount],
    ['班级完成率', Number(stats.acceptanceRate.toFixed(1)) + '%'], ['历史提交', String(stats.submissionCount)]];
  return el('div', {},
    titleBar(assignment.title, el('a', {href: '#assignments'}, '全部作业'), btn('刷新数据', refreshStaff), assignmentEditActions(classes, assignment)),
    panel('作业信息', actions(badge(assignment.status), el('p', {}, '截止 ' + date(assignment.deadline))),
      assignment.description ? el('p', {}, assignment.description) : null,
      el('ol', {className: 'assignment-problems'}, assignment.problems.map(problem => el('li', {}, problem.title,
        assignment.status !== 'DRAFT' ? el('a', {href: '#solutions/' + problem.id + '?assignment=' + id}, '管理本题题解') : null)))),
    panel('作业完成情况', el('div', {className: 'metrics'}, metrics.map(([key, value]) =>
      el('div', {className: 'metric'}, el('small', {}, key), el('strong', {}, value)))),
    table(['学生', '通过题目', '操作'], students.map(student => [
      student.displayName + ' · ' + student.username, student.acceptedProblems + '/' + student.totalProblems,
      btn('筛查该生提交', () => navigate({studentId: student.studentId}))
    ]), 'progress-roster')),
    panel('作业提交', filter, submissionTable(submissions.items, false),
      pager(submissions, page => navigate({...filters, page}))));
}

const solutionKinds = {TEACHING_COMPARISON: '教学参考', ACCEPTED_REFERENCE: '通过型参考'};

function editSolution(problemId, assignmentId, existing, candidateId) {
  const content = existing?.content ?? {};
  const id = existing?.solution.id;
  const sourceId = content.sourceSubmissionId ?? candidateId;
  modalForm(id ? '编辑题解草稿' : '新建题解草稿', [
    sourceId ? el('p', {}, '私有来源提交 #' + sourceId + '。授权确认前仅可保存草稿。') : null,
    textField('题解标题', 'title', content.title, 200),
    textField('算法策略', 'strategy', content.strategy, 100),
    label('题解类别', select('kind', Object.entries(solutionKinds), content.kind ?? 'TEACHING_COMPARISON')),
    label('算法思想与实现思路', box('approach', content.approach, {required: true, maxLength: 12000})),
    el('div', {className: 'form-row'},
      textField('时间复杂度', 'timeComplexity', content.timeComplexity, 240),
      textField('空间复杂度', 'spaceComplexity', content.spaceComplexity, 240),
      textField('编程语言', 'language', content.language ?? 'python', 32)),
    label('参考代码', box('referenceCode', content.referenceCode, {required: true, maxLength: 64000, spellcheck: false})),
    label('教师点评', box('teacherComment', content.teacherComment, {maxLength: 8000})),
    textField('题解标签（用逗号分隔）', 'tags', content.tags?.join('，'), 588, false)
  ], data => save(id ? '/solutions/' + id : '/solutions', id ? 'PUT' : 'POST', {
    ...Object.fromEntries(data), tags: data.get('tags').split(/[,，]/).map(tag => tag.trim()).filter(Boolean),
    ...(id ? {expectedRevision: existing.solution.latestRevision} : {problemId, assignmentId}),
    sourceSubmissionId: sourceId
  }), '题解草稿已保存。', '保存题解草稿');
}

function publishSolution(detail) {
  const {solution, revision} = detail;
  modalForm('发布题解', [
    el('p', {}, '发布版本 V' + revision + (detail.assignmentId ? '，最早在作业截止时开放。' : '。')),
    label('开放时间（浏览器本地时间）', input('availableFrom', '', {type: 'datetime-local'}))
  ], data => {
    const value = data.get('availableFrom');
    return save('/solutions/' + solution.id + '/publish', 'POST',
      {revision, availableFrom: value ? new Date(value).toISOString().slice(0, -1) : null});
  }, '题解已安排开放。', '确认发布题解');
}

function withdrawSolution(solution) {
  modalForm('撤回题解', [el('p', {}, '撤回后学生将无法查看当前发布版本，教师仍可查看版本记录。')],
    () => save('/solutions/' + solution.id, 'DELETE'), '题解已撤回。', '确认撤回题解');
}

function openSolution(id, revision) {
  return operateDialog(async () => {
    const detail = await api('/solutions/' + id + '/revisions?' + query({revision}));
    const {solution, content} = detail;
    const history = select('revision', detail.versions.map(version =>
      [version.revision, 'V' + version.revision + ' · ' + version.title + ' · ' + date(version.createdAt)]), detail.revision);
    history.onchange = () => {
      history.disabled = true;
      void openSolution(id, Number(history.value));
    };
    const latest = detail.revision === solution.latestRevision;
    const canPublish = content.kind === 'TEACHING_COMPARISON' && !content.sourceSubmissionId;
    const alreadyPublished = solution.state === 'PUBLISHED' && detail.revision === solution.publishedRevision;
    const publicationNote = content.sourceSubmissionId ? '学生来源的发布授权尚待确认。'
      : content.kind === 'ACCEPTED_REFERENCE' ? '此类别须有针对当前版本代码的正式 AC 证据。' : null;
    openDialog('题解版本', el('div', {},
      label('历史版本', history),
      el('h3', {}, content.title),
      el('p', {}, content.strategy + ' · ' + solutionKinds[content.kind]),
      el('p', {}, content.approach),
      el('p', {}, '时间复杂度 ' + content.timeComplexity + ' · 空间复杂度 ' + content.spaceComplexity),
      el('p', {}, content.language), codeBlock(content.referenceCode, content.language),
      content.teacherComment ? el('p', {}, content.teacherComment) : null,
      publicationNote ? el('p', {}, publicationNote) : null,
      actions(latest ? btn('编辑题解草稿', () => editSolution(detail.problemId, detail.assignmentId, detail)) : null,
        canPublish && !alreadyPublished ? btn('发布此版本', () => publishSolution(detail), 'primary') : null)));
  });
}

async function solutionView(problemId, params) {
  const assignmentId = Number(params.get('assignment')) || null;
  const scope = '/problems/' + problemId;
  const url = '#solutions/' + problemId;
  const page = Number(params.get('page')) || 1;
  const candidatePage = Number(params.get('candidatePage')) || 1;
  const [problem, owned, candidates] = await Promise.all([
    api(scope + '?' + query({assignmentId})),
    api(scope + '/solutions/manage?' + query({assignmentId, page})),
    assignmentId ? api('/assignments/' + assignmentId + '/solution-candidates?' + query({problemId, page: candidatePage})) : null
  ]);
  const go = (nextPage, nextCandidatePage) => {
    location.hash = url + '?' + query({assignment: assignmentId, page: nextPage, candidatePage: nextCandidatePage});
  };
  return el('div', {},
    titleBar(problem.title + ' · 优秀题解',
      el('a', {href: assignmentId ? '#assignments/' + assignmentId : '#problems'}, assignmentId ? '返回作业' : '返回题库'),
      btn('新建题解草稿', () => editSolution(problemId, assignmentId), 'primary')),
    panel('题解管理', table(['题解', '算法策略', '状态', '最新版本', '发布版本', '开放时间', '操作'],
      owned.items.map(solution => [solution.title, solution.strategy,
        solution.state === 'WITHDRAWN' ? '已撤回' : badge(solution.state),
        'V' + solution.latestRevision, solution.publishedRevision ? 'V' + solution.publishedRevision : '—',
        date(solution.availableFrom), actions(btn('查看版本', () => openSolution(solution.id)),
          solution.state === 'PUBLISHED' ? btn('撤回题解', () => withdrawSolution(solution)) : null)])),
    pager(owned, value => go(value, candidatePage))),
    candidates ? panel('本题通过提交', table(['提交', '学生', '语言', '判定', '提交时间', '发布授权', '操作'],
      candidates.items.map(candidate => ['#' + candidate.id, candidate.studentName, candidate.language,
        badge(candidate.status), date(candidate.createdAt), '待确认',
        actions(btn('查看提交', () => showSubmission(candidate.id)),
          btn('私有引用', () => editSolution(problemId, assignmentId, null, candidate.id)))])),
    pager(candidates, value => go(page, value))) : null);
}

startStaff(async path => {
  const [segments, search = ''] = path.split('?');
  const [tab = 'courses', first, second] = segments.split('/');
  const params = new URLSearchParams(search);
  if (tab === 'classes') return {tab, view: await classView(Number(first))};
  if (tab === 'problems') return {tab, view: await problemView(params)};
  if (tab === 'assignments') return {tab, view: await assignmentView(Number(first), params)};
  if (tab === 'solutions' && Number(first)) {
    return {tab: params.has('assignment') ? 'assignments' : 'problems', view: await solutionView(Number(first), params)};
  }
  return {tab: 'courses', view: await courseView(Number(first), Number(second))};
});
