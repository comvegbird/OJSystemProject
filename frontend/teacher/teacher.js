const visibilityNames = {public: '公开练习', class: '班级专用', hidden: '草稿 / 已下架'};
const difficultyNames = ['入门', '简单', '中等', '困难'];
const save = (path, method, json) => api(path, {method, json});
const textField = (caption, name, value, maxlength, required = true) => label(caption, input(name, value, {required, maxLength: maxlength}));
const descriptionField = (value, maxLength = 2000) => label('说明', box('description', value, {maxLength}));
const actions = (...buttons) => el('div', {className: 'actions'}, buttons);

function createKnowledgePoint(chapter) {
  modalForm('新增知识点', [
    textField('知识点标题', 'title', '', 200),
    descriptionField('', 2000)
  ], data => save('/knowledge-points', 'POST', {
    chapterId: chapter.id, title: data.get('title'), description: data.get('description')
  }), '知识点已创建。');
}

function deleteKnowledgePoint(point) {
  modalForm('删除知识点', [
    el('p', {}, '确认删除知识点“' + point.title + '”？'),
    el('p', {className: 'notice'}, '删除后，该知识点与题目的关联也会同时解除，且不可恢复。')
  ], () => save('/knowledge-points/' + point.id, 'DELETE'), '知识点已删除。', '确认删除');
}

async function courseView(courseId) {
  const courses=await api('/courses');
  if (!courseId && courses.length===1) courseId=courses[0].id;
  if (!courseId) return el('div',{},titleBar('课程大纲'),
    courses.length?panel(null,table(['课程代码','课程','说明','操作'],courses.map(c=>[
      c.code,c.title,c.description||'—',jump('#courses/'+c.id,'查看大纲','outline-link')]))):
      panel(null,el('p',{className:'empty'},'暂未分配课程。')));
  const course=courses.find(c=>c.id===courseId);
  if (!course) throw new Error('课程不存在');
  const chapters=await api('/courses/'+courseId+'/chapters');
  const sections=await Promise.all(chapters.map(async (ch,i)=>{
    const points=await api('/chapters/'+ch.id+'/knowledge-points');
    return el('details',{className:'panel outline',open:chapters.length===1||i===0},
      el('summary',{},el('span',{className:'outline-chapter-index'},String(i+1).padStart(2,'0')),
        el('span',{className:'outline-chapter-title'},ch.title,hint(points.length+' 个知识点')),
        jump('#problems?chapter='+ch.id,'本章题目','outline-chapter-action')),
      el('div',{className:'outline-points'},
        points.length?points.map(p=>el('div',{className:'outline-row'},
          el('div',{className:'outline-point'},el('span',{className:'outline-dot','aria-hidden':'true'}),
            el('div',{},p.title,p.description?hint(p.description):null)),
          el('div',{className:'actions outline-actions'},
            jump('#problems?chapter='+ch.id+'&point='+p.id,'关联题目','outline-link'),
            btn('删除',()=>deleteKnowledgePoint(p),'danger')))):
          hint('暂无知识点。'),
        actions(btn('新增知识点',()=>createKnowledgePoint(ch),'outline-add'))));
  }));
  return el('div',{className:'course-outline'},
    titleBar(course.title,btn('切换课程',()=>{void openCourseSwitcher();},'staff-secondary')),
    sections.length?sections:panel(null,hint('课程大纲待管理员配置。')));
}

function editClass(courses, group) {
  const course = group
    ? input('course', courses.find(c => c.id === group.courseId)?.title || '课程 #' + group.courseId, {readOnly:true})
    : select('courseId', courses.map(c => [c.id, c.title]), courses[0]?.id, {required:true});
  const notice = box('announcement', group?.announcement ?? '', {
    rows:3, maxLength:2000, placeholder:'填写上课提醒、作业要求等信息'
  });
  const counter = el('small');
  const updateCount = () => { counter.textContent = notice.value.length + ' / 2000'; };
  notice.oninput = updateCount;
  updateCount();
  const archived = input('archived','yes',{type:'checkbox',checked:Boolean(group?.archived)});
  const lifecycle = group ? el('div',{className:'class-lifecycle'},
    el('label',{},archived,'归档班级'),
    hint('归档后保留成员、作业和学情，暂停成员变更和作业编发。已发布作业仍按原截止时间执行。取消勾选并保存即可恢复。')) : null;
  modalForm(group ? '班级设置' : '新建班级', [
    el('div',{className:'class-fields'}, label('所属课程', course),
      textField('班级名称','name',group?.name ?? '',128)),
    label('开课学期',input('semester',group?.semester ?? '',{maxLength:64,placeholder:'例如 2026—2027 学年第一学期'})),
    label('班级简介',box('description',group?.description ?? '',{rows:2,maxLength:1000,placeholder:'介绍班级、学习目标或课程安排'})),
    el('div',{},label('班级公告',notice),
      el('div',{className:'announcement-help'},hint('保存后在本班学生首页和课程详情展示，清空后撤下。'),counter)),
    lifecycle
  ], data => {
    const fields = Object.fromEntries(data);
    delete fields.course;
    if (group) fields.archived = archived.checked;
    else fields.courseId = Number(fields.courseId);
    return save(group ? '/classes/'+group.id : '/classes',group ? 'PUT' : 'POST',fields);
  }, group ? '班级设置已保存。' : '班级已创建。', group ? '保存设置' : '创建班级');
}

async function classView(classId,section) {
  const [courses, classes] = await Promise.all([api('/courses'), api('/classes')]);
  const group = classes.find(item => item.id === classId);
  if (!group) throw new Error('找不到可管理的班级。');
  const base='#classes/'+classId;
  const trail=titleBar(group.name,jump('#classes','全部班级','staff-secondary'),
    btn('班级设置',()=>editClass(courses,group),group.archived?'primary':''),
    group.archived ? null : btn('布置作业',()=>editAssignment([group]),'primary'));
  const archiveHint = group.archived ? el('p',{className:'class-archive-note'},'已归档 · 如需调整成员或布置作业，请在班级设置中恢复。') : null;
  const tabs=el('nav',{className:'class-tabs','aria-label':'班级功能'},
    jump(base,'班级作业',section?'':'selected'),jump(base+'/members','班级成员',section==='members'?'selected':''),
    jump('#analytics?classId='+classId,'班级学情'),jump('#board?classId='+classId,'班级排行'));
  if(section!=='members') {
    const rows=(await api('/teaching/overview')).filter(r=>r.classId===classId);
    const tasks=rows.filter(a=>a.assignmentId);
    const formal=tasks.filter(a=>a.status!=='DRAFT');
    return el('div',{},trail,archiveHint,tabs,
      numbers([['学生人数',rows[0]?.students||0],['已发布',formal.length],['草稿',tasks.length-formal.length],
        ['累计完成率',percent(totalOf(formal,'completed'),totalOf(formal,'students'))]]),
      panel('班级作业',taskList(tasks,classes)));
  }
  const path = '/classes/' + classId + '/students';
  const students = await api(path);
  const add = () => modalForm('添加学生', [textField('学生用户名', 'username', '', 64)],
    data => save(path, 'POST', {username: data.get('username')}), '学生已加入班级。', '添加');
  return el('div', {}, trail,archiveHint,tabs,group.archived ? null : el('div',{className:'actions member-actions'},btn('添加学生',add,'primary'),
    btn('Excel 导入', () => importStudents(path, group.name))),
    panel('班级成员', table(['编号', '姓名', '学情','操作'], students.map(student => [
      '#' + student.id, student.displayName, btn('个人学情',()=>operateDialog(()=>studentHistory(classId,student))), group.archived ? '—' : moreActions(btn('移除', () => {
        modalForm('移除班级成员', [el('p', {}, '将 ' + student.displayName + ' 移出本班？')],
          () => save(path + '/' + student.id, 'DELETE'), '已移除班级成员。', '确认移除');
      }, 'danger'))
    ]))));
}

function importStudents(path, className) {
  const file = el('input', {type: 'file', name: 'file', accept: '.xlsx,.xls', required: true});
  const submit = el('button', {type: 'submit', className: 'primary'}, '确认导入');
  const status = el('p', {role: 'status'});
  const form = el('form', {},
    el('p', {}, '首张工作表第一行需有“用户名”列，每行填写一个已注册的学生用户名。建议将该列设为文本，保留开头的 0。'),
    hint('支持 .xlsx 和 .xls，最多 500 行、1 MB。有效账号将直接加入班级，重复账号会跳过。'),
    label('选择 Excel 名单', file), status, submit);
  form.onsubmit = async event => {
    event.preventDefault();
    if (file.files[0].size > 1024 * 1024) {
      status.textContent = '文件不能超过 1 MB。';
      return;
    }
    submit.disabled = true;
    status.textContent = '正在导入…';
    try {
      const {added, skipped, failed, details} = await api(path + '/import', {method: 'POST', body: new FormData(form)});
      const summary = '新增 ' + added + ' 人，跳过 ' + skipped + ' 行，失败 ' + failed + ' 行。';
      if (form.isConnected && staffDialog.open) {
        openDialog(className + ' · 导入结果', el('div', {}, el('strong', {}, summary),
          el('ul', {}, details.map(line => el('li', {}, line)))));
      } else notify(summary);
      await refreshStaff();
    } catch (error) {
      status.textContent = error.message;
      submit.disabled = false;
    }
  };
  openDialog(className + ' · Excel 导入', form);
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
    cases, el('p',{className:'replace-alert'},'将替换全部用例。原隐藏测试不可读取，需重新输入要保留的隐藏测试。')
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
    if (casesOnly && !window.confirm('替换为 '+testCases.samples.length+' 组公开样例、'+testCases.hiddenTestCases.length+' 组隐藏测试？'+
      (testCases.hiddenTestCases.length?'原用例将被覆盖。':'原隐藏测试将全部移除。'))) throw new Error('未替换，输入已保留。');
    if (casesOnly) return save('/problems/' + problem.id + '/test-cases', 'PUT', testCases);
    const body = {title: data.get('title'), statement: data.get('statement'), difficulty: Number(data.get('difficulty')),
      timeLimitMs: Number(data.get('timeLimitMs')), memoryLimitKb: Number(data.get('memoryLimitKb')),
      visibility: data.get('visibility'), tags: data.get('tags').split(/[,，]/).map(tag => tag.trim()).filter(Boolean)};
    return isCreating ? save('/problems', 'POST', {...body, ...testCases}) : save('/problems/' + problem.id, 'PATCH', body);
  }, casesOnly ? '测试用例已保存。' : '题目已保存。', isCreating ? '创建题目' : casesOnly?'确认替换全部用例':'保存');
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
        return points.map(point => [point.id, point.title,course.title+' / '+chapter.title]);
      }));
    }));
    const choices = groups.flat(2);
    const available = new Set(choices.map(([id]) => id));
    const retained = preselected.filter(id => !available.has(id));
    const search=input('topicSearch','',{placeholder:'搜索知识点',type:'search'});
    const only=input('selectedOnly','',{type:'checkbox'});
    const blocks=new Map();
    for(const [id,title,group] of choices) {
      if(!blocks.has(group)) blocks.set(group,el('fieldset',{},el('legend',{},group)));
      blocks.get(group).append(el('label',{},input('point',id,{type:'checkbox',checked:preselected.includes(id),'aria-label':group+' / '+title}),title));
    }
    const list=el('div',{className:'checklist'},[...blocks.values()]);
    const update=()=>{
      for(const field of blocks.values()){
        for(const row of field.querySelectorAll('label')) row.hidden=!row.textContent.includes(search.value.trim())||(only.checked&&!row.firstChild.checked);
        field.hidden=!field.querySelector('label:not([hidden])');
      }
    };
    search.oninput=only.onchange=list.onchange=update;
    modalForm('关联知识点', [el('p', {}, problem.title), choices.length ? [label('搜索知识点',search),el('label',{className:'only-selected'},only,'仅看已选'),list]
      : el('p', {}, '请联系管理员配置课程知识点。')], data =>
      save('/problems/' + problem.id + '/knowledge-points', 'PUT',
        {knowledgePointIds: [...retained, ...data.getAll('point').map(Number)]}), '知识点关联已保存。');
  });
}

function moreActions(...items) {
  const toggle=el('summary',{},'更多');
  const menu=el('details',{className:'more-actions'},toggle,items);
  menu.onkeydown=e=>{if(e.key==='Escape'){menu.open=false;toggle.focus();}};
  return menu;
}

function problemActions(problem) {
  const menu=el('div',{className:'bank-menu',popover:'auto',role:'group','aria-label':'题目操作'},
    btn('关联知识点',()=>relatePoints(problem)),jump('#solutions/'+problem.id,'管理题解'));
  const toggle=el('button',{type:'button',className:'bank-toggle',popoverTargetElement:menu},'更多');
  menu.onclick=()=>menu.hidePopover();
  menu.onbeforetoggle=event=>{
    if(event.newState!=='open') return;
    const rect=toggle.getBoundingClientRect();
    menu.style.right=Math.max(8,innerWidth-rect.right)+'px';
    const above=innerHeight-rect.bottom<120 && rect.top>innerHeight-rect.bottom;
    menu.style.top=above?'auto':rect.bottom+6+'px';
    menu.style.bottom=above?innerHeight-rect.top+6+'px':'auto';
    const close=()=>menu.hidePopover();
    const controller=new AbortController();
    const options={capture:true,signal:controller.signal};
    window.addEventListener('scroll',close,options);
    window.addEventListener('resize',close,options);
    menu.addEventListener('beforetoggle',()=>controller.abort(),{once:true});
  };
  return el('div',{className:'bank-options'},toggle,menu);
}

async function problemView(params) {
  const visibility=params.get('visibility')||'';
  const difficulty=params.get('difficulty')||'';

  const keyword = params.get('keyword') ?? '';
  const page = Number(params.get('page')) || 1;
  const chapter=Number(params.get('chapter')), point=Number(params.get('point')) || null;
  const data = chapter ? await api('/chapters/'+chapter+'/problems?'+query({knowledgePointId:point,page}))
    : await api('/problems?' + query({page, keyword,difficulty,visibility}));
  const {form: filter, navigate} = listFilters('problems', null, [
    label('范围',select('visibility',[['','全部范围'],...Object.entries(visibilityNames)],visibility)),
    label('难度',select('difficulty',[['','全部难度'],...difficultyNames.map((name,i)=>[i+1,name])],difficulty)),
    label('搜索题目', input('keyword', keyword, {maxLength: 100, placeholder: '输入题目关键词'}))
  ], '搜索');
  const topic=point?(await api('/chapters/'+chapter+'/knowledge-points')).find(x=>x.id===point):null;
  return el('div', {className:'problem-bank'}, titleBar('题库', btn('新建题目', () => editProblem(), 'primary')),
    panel(null, chapter?actions(hint(topic?.title||"本章题目"),jump("#problems","全部题目")):filter, table(['编号', '题目', '可见范围', '难度', '操作'], data.items.map(problem => [
      '#' + problem.id, problem.canManage?btn(problem.title,()=>openProblemEdit(problem),'problem-title'):problem.title, visibilityNames[problem.visibility],
      el('span',{className:'bank-level level-'+problem.difficulty},difficultyNames[problem.difficulty - 1]),
      problem.canManage ? actions(btn('测试用例', () => openProblemEdit(problem, true)),
        problemActions(problem)) : '供教学选用'
    ]),'bank-list'), pager(data, page => navigate(chapter?{page,chapter,point}:{page,keyword,difficulty,visibility}))));
}

function deadlineInput(value) {
  if (!value) return '';
  const utc = new Date(value.endsWith('Z') ? value : value + 'Z');
  const local = new Date(utc.getTime() - utc.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 16);
}

function editAssignment(classes, assignment, source) {
  return operateDialog(async () => {
    classes = classes.filter(group => !group.archived);
    const groups = new Map(classes.map(group => [group.id, group]));
    const courseIds = [...new Set(classes.map(group => group.courseId))];
    const chapters = new Map(await Promise.all(courseIds.map(async id => [id, await api('/courses/' + id + '/chapters')])));
    const groupSelect = select('classId', classes.map(group => [group.id, group.name]), assignment?.classId ?? classes[0]?.id,
      {required: true, disabled: Boolean(assignment) || classes.length===1});
    const chapterSelect = select('chapterId', []);
    const updateChapters = (selected = '') => {
      const course = groups.get(Number(groupSelect.value))?.courseId;
      const choices = [['', '未关联章节'], ...(chapters.get(course) ?? []).map(chapter => [chapter.id, chapter.title])];
      chapterSelect.replaceChildren(...choices.map(([id, text]) => el('option', {value: id}, text)));
      chapterSelect.value = String(selected ?? '');
    };
    updateChapters((assignment||source)?.chapterId);
    const src = assignment || source;
    const initialScores = src?.problemScores || {};
    const chosen = new Map((src?.problems ?? []).map(problem => [problem.id, {
      title: problem.title,
      score: Number(initialScores[problem.id] ?? initialScores[String(problem.id)] ?? 10),
      locked: false
    }]));
    const selected = el('div', {className: 'chosen-problems'});
    const scoreSummary = el('div', {className: 'chosen-summary'});
    const scoreNotice = el('p', {className: 'score-notice error', role: 'alert', hidden: true});
    const matches = el('div');
    const topic=select('topic',[['','全部知识点']]);
    const updateTopics=async()=>{
      const chapter=chapterSelect.value;
      topic.replaceChildren(new Option('全部知识点',''));
      if (!chapter) return;
      try {
        const points=await api('/chapters/'+chapter+'/knowledge-points');
        if (chapter===chapterSelect.value) topic.replaceChildren(new Option('全部知识点',''),
          ...points.map(point=>new Option(point.title,point.id)));
      } catch(e) {
        if (chapter===chapterSelect.value) topic.replaceChildren(new Option('知识点暂不可用',''));
      }
    };
    const difficulty=select('difficulty',[['','全部难度'],...difficultyNames.map((n,i)=>[i+1,n])]);
    const search = input('problemSearch', '', {type: 'search', maxLength: 100});
    const setScoreNotice = msg => {
      scoreNotice.textContent = msg || '';
      scoreNotice.hidden = !msg;
    };
    const distributePoints = (ids, budget) => {
      const n = ids.length;
      if (!n) return;
      if (budget < n) {
        ids.forEach(pid => { chosen.get(pid).score = 1; });
        return;
      }
      const base = Math.floor(budget / n);
      const rem = budget % n;
      ids.forEach((pid, idx) => {
        chosen.get(pid).score = idx >= n - rem ? base + 1 : base;
      });
    };
    const totalScoreOf = () => [...chosen.values()].reduce((sum, item) => sum + (Number(item.score) || 0), 0);
    const applyEvenAll = () => {
      setScoreNotice('');
      const ids = [...chosen.keys()];
      ids.forEach(pid => { chosen.get(pid).locked = false; });
      if (ids.length > 100) {
        distributePoints(ids, ids.length);
        setScoreNotice(`当前共 ${ids.length} 题（超过 100 题），每题已设为最低 1 分。`);
      } else {
        distributePoints(ids, 100);
      }
      renderSelected();
    };
    const applyRemainder = () => {
      setScoreNotice('');
      const lockedEntries = [...chosen.entries()].filter(([, item]) => item.locked);
      const unlockedIds = [...chosen.entries()].filter(([, item]) => !item.locked).map(([pid]) => pid);
      if (!unlockedIds.length) {
        setScoreNotice('所有题目均已固定。可点击任意题目的「已固定」解锁，或点击「全部均分 100」。');
        return;
      }
      if (lockedEntries.some(([, item]) => !Number.isInteger(Number(item.score)) || Number(item.score) < 1)) {
        setScoreNotice('请先为已固定的题目填写 1 至 1000 的整数分值。');
        return;
      }
      const lockedSum = lockedEntries.reduce((sum, [, item]) => sum + Number(item.score), 0);
      const remaining = 100 - lockedSum;
      if (remaining < unlockedIds.length) {
        setScoreNotice(remaining <= 0
          ? `已固定题目共 ${lockedSum} 分，已达到或超过 100 分，无法为其余 ${unlockedIds.length} 题分配余分。请调低分值、解锁部分题目或点击「全部均分」。`
          : `已固定题目共 ${lockedSum} 分，剩余 ${remaining} 分不足以分给其余 ${unlockedIds.length} 题（每题至少 1 分）。请调低分值、解锁部分题目或点击「全部均分」。`);
        return;
      }
      distributePoints(unlockedIds, remaining);
      renderSelected();
    };
    const updateSummary = () => {
      const sum = totalScoreOf();
      const lockedItems = [...chosen.values()].filter(item => item.locked);
      const lockedCount = lockedItems.length;
      const unlockedCount = chosen.size - lockedCount;
      const lockedSum = lockedItems.reduce((acc, item) => acc + (Number(item.score) || 0), 0);
      const summaryText = lockedCount > 0
        ? `已选 ${chosen.size} 题 · 总分 ${sum} 分（已固定 ${lockedCount} 题 ${lockedSum} 分）`
        : `已选 ${chosen.size} 题 · 总分 ${sum} 分`;
      const summaryActions = el('div', {className: 'chosen-summary-actions'});
      if (chosen.size) {
        if (lockedCount > 0 && unlockedCount > 0) {
          const remBtn = btn('余分均摊至 100', applyRemainder, 'primary');
          remBtn.title = `保留已固定 ${lockedCount} 题（${lockedSum} 分），将其余 ${100 - lockedSum} 分均摊给剩余 ${unlockedCount} 题`;
          const allBtn = btn('全部均分', applyEvenAll, 'staff-secondary');
          allBtn.title = '解锁全部题目，按题数平均分配 100 分';
          summaryActions.append(remBtn, allBtn);
        } else {
          const allBtn = btn(lockedCount > 0 ? '全部均分 100' : '均分 100 分', applyEvenAll, 'staff-secondary');
          allBtn.title = '解锁全部题目，按题数平均分配 100 分';
          summaryActions.append(allBtn);
        }
      }
      scoreSummary.replaceChildren(el('span', {}, summaryText), summaryActions);
      const footer=staffDialog.querySelector('form > .actions:last-child');
      if(footer){
        let count=footer.querySelector('output');
        if(!count){count=el('output');footer.prepend(count);}
        count.textContent=`已选 ${chosen.size} 题 · 总分 ${sum} 分`;
      }
    };
    const renderSelected = () => {
      if (!chosen.size) {
        selected.replaceChildren(hint('尚未选择题目，请在下方筛选并选用。'));
      } else {
        selected.replaceChildren(...Array.from(chosen, ([id, item], index) => {
          const scoreInput = input('score_' + id, item.score == null ? '' : String(item.score), {
            type: 'number', min: 1, max: 1000, step: 1, required: true,
            className: 'score-input', 'aria-label': item.title + ' 分值'
          });
          const lockBtn = btn(item.locked ? '已固定' : '自动', () => {
            item.locked = !item.locked;
            setScoreNotice('');
            renderSelected();
          }, 'score-lock' + (item.locked ? ' locked' : ''));
          lockBtn.title = item.locked ? '点击解锁，允许参与余分均摊' : '点击固定当前分值，不参与余分均摊';
          lockBtn.setAttribute('aria-pressed', String(item.locked));
          const row = el('div', {className: 'chosen-problem-row' + (item.locked ? ' is-locked' : '')},
            el('span', {className: 'chosen-problem-title'}, `${index + 1}. ${item.title}`),
            lockBtn,
            el('span', {className: 'score-field'}, scoreInput, el('span', {}, '分')),
            btn('移除', () => { chosen.delete(id); setScoreNotice(''); renderSelected(); }));
          scoreInput.addEventListener('input', () => {
            setScoreNotice('');
            const raw = scoreInput.value.trim();
            if (!raw) {
              item.score = null;
              item.locked = false;
            } else {
              const val = Number(raw);
              item.score = Number.isFinite(val) ? Math.round(val) : null;
              item.locked = true;
            }
            row.classList.toggle('is-locked', item.locked);
            lockBtn.className = 'score-lock' + (item.locked ? ' locked' : '');
            lockBtn.textContent = item.locked ? '已固定' : '自动';
            lockBtn.setAttribute('aria-pressed', String(item.locked));
            updateSummary();
          });
          return row;
        }));
      }
      updateSummary();
      for(const b of matches.querySelectorAll('[data-choose]')){
        b.disabled=chosen.has(Number(b.dataset.choose));
        b.textContent=b.disabled?'已选':'选用';
      }
    };
    let searchVersion = 0;
    const searchProblems = async (page = 1) => {
      const version = ++searchVersion;
      try {
        const path = chapterSelect.value ? '/chapters/'+chapterSelect.value+'/problems' : '/problems';
        const data = await api(path+'?' + query({keyword: search.value, difficulty:difficulty.value,
          knowledgePointId:topic.value,page,pageSize:20}));
        if (version !== searchVersion) return;
        const items = data.items.filter(item => item.visibility !== 'hidden');
        matches.replaceChildren(table(['题目', '操作'], items.map(item => [item.title, el('button',{type:'button','aria-label':'选用 '+item.title,'data-choose':item.id,onclick:() => {
          chosen.set(item.id, {title: item.title, score: 10, locked: false});
          setScoreNotice('');
          renderSelected();
        }},'选用')])), pager(data, searchProblems));
        renderSelected();
      } catch (error) {
        if (version === searchVersion) matches.replaceChildren(el('p', {className: 'error'}, error.message));
      }
    };
    groupSelect.onchange=()=>{updateChapters(); void updateTopics(); void searchProblems();};
    chapterSelect.onchange=()=>{void updateTopics(); void searchProblems();};
    difficulty.onchange=topic.onchange=()=>searchProblems();
    void updateTopics();
    search.addEventListener('keydown', event => {
      if (event.key === 'Enter') {
        event.preventDefault();
        void searchProblems();
      }
    });
    const isPublished = assignment && assignment.status === 'PUBLISHED';
    const initialDeadlineStr = deadlineInput(assignment?.deadline);
    const saveAssignment = async (data, publish) => {
      const deadline = data.get('deadline');
      const deadlineChanged = !assignment || deadline !== initialDeadlineStr;
      if (deadlineChanged && deadline && new Date(deadline).getTime() <= Date.now()) {
        throw new Error('新的截止时间必须晚于当前时间。');
      }
      const problemScores = Array.from(chosen, ([problemId, item]) => {
        const s = Number(item.score);
        if (!Number.isInteger(s) || s < 1 || s > 1000) throw new Error(`题目「${item.title}」分值须为 1 至 1000 的整数。`);
        return {problemId, score: s};
      });
      const resolvedDeadline = !deadlineChanged
        ? (assignment?.deadline ?? null)
        : (deadline ? new Date(deadline).toISOString().slice(0, -1) : null);
      const json = {classId: Number(groupSelect.value), chapterId: Number(data.get('chapterId')) || null,
        title: data.get('title').trim(), description: data.get('description'),
        deadline: resolvedDeadline, problemIds: [...chosen.keys()], problemScores};
      if (!json.title) throw new Error('作业标题不能为空。');
      if (!json.problemIds.length) throw new Error('请选择至少一道作业题。');
      const saved = assignment
        ? await save('/assignments/' + assignment.id, 'PUT', json)
        : await save('/assignments', 'POST', json);
      return publish ? save('/assignments/' + saved.id + '/publish', 'POST') : saved;
    };
    modalForm(assignment ? (isPublished ? '修改作业信息' : '编辑草稿作业') : '新建作业', [
      isPublished ? el('p', {className: 'notice'}, '支持调整作业基本信息、截止时间、增减题目及各题分值；保存后学生成绩与班级统计将即时重算。') : null,
      textField('作业标题', 'title', src?.title, 200), descriptionField(src?.description, 5000),
      el('div', {className: 'form-row'}, label('班级', groupSelect), label('章节', chapterSelect),
        label('截止时间（浏览器本地时间）', input('deadline', initialDeadlineStr, {type: 'datetime-local'}))),
      el('fieldset', {}, el('legend', {}, '作业题目与分值'), scoreSummary, scoreNotice, selected,
        el('div', {className: 'form-row'}, label('搜索可用题目', search),label('知识点',topic),label('难度',difficulty), btn('查找题目', () => searchProblems())), matches)
    ], data => saveAssignment(data, false), isPublished ? '作业信息已更新。' : '草稿作业已保存。', isPublished ? '保存修改' : '保存草稿',
      isPublished ? null : {label: '发布作业', message: '作业已发布。', save: data => saveAssignment(data, true)});
    renderSelected();
    void searchProblems();
  });
}

function assignmentEditActions(classes, assignment) {
  if (assignment.status !== 'DRAFT') return null;
  if (classes.some(group=>group.id===assignment.classId && group.archived)) return hint('班级已归档，恢复后可编辑或发布草稿。');
  return actions(btn('编辑草稿', () => editAssignment(classes, assignment)),
    btn('发布作业', () => modalForm('发布作业', [el('p', {}, '发布后本班学生可查看并提交。后续仍可随时修改截止时间、增减题目和调整分值。')],
      () => save('/assignments/' + assignment.id + '/publish', 'POST'), '作业已发布。', '确认发布'), 'primary'));
}

async function assignmentView(id, params, section) {
  if (!id) {
    const classes = await api('/classes');
    const tasks=(await api('/teaching/overview')).filter(a=>a.assignmentId);
    const group = select('classId', [['','全部班级'], ...classes.map(c=>[c.id,c.name])]);
    const status = select('status', [['','全部状态'],['active','进行中'],['closed','已截止'],['draft','草稿']]);
    const keyword = input('keyword','',{type:'search',placeholder:'搜索作业名称'});
    const count = el('small',{role:'status'});
    const list = el('div');
    function filterTasks() {
      const term = keyword.value.trim().toLowerCase();
      const matches = tasks.filter(task=>{
        const state = task.status==='DRAFT'?'draft':closedTask(task)?'closed':'active';
        return (!group.value || String(task.classId)===group.value) &&
          (!status.value || state===status.value) && task.title.toLowerCase().includes(term);
      });
      count.textContent = '共 '+matches.length+' 份';
      list.replaceChildren(taskList(matches,classes,true));
    }
    const filters = el('div',{className:'assignment-search',oninput:filterTasks},
      label('班级',group),label('作业状态',status),label('作业名称',keyword),count);
    filterTasks();
    return el('div',{},titleBar('全部作业',jump('#home','教学首页','staff-secondary'),
      jump('#classes','我的班级','staff-secondary')),panel(null,filters,list));
  }
  const path = '/assignments/' + id;
  const assignment = await api(path);
  if (assignment.status==='DRAFT') return el('div',{},titleBar(assignment.title,jump('#classes/'+assignment.classId,'返回班级'),assignmentEditActions(await api('/classes'),assignment)),
    panel('草稿作业',actions(badge(assignment.status),hint(assignment.deadline?date(assignment.deadline)+' 截止':'无截止时间')),
      el('p',{},assignment.description||''),el('ol',{},assignment.problems.map(p=>el('li',{},p.title)))));

  // 兼容旧版的未完成名单和按学生筛查的链接。
  const pending = params.get('pending')==='1';
  const legacyResults = params.get('focus')==='results' || params.has('studentId') || params.has('status');
  const active = section || (legacyResults ? 'submissions' : pending ? 'students' : 'topics');
  const root = '#assignments/'+id;
  const rosterUrl = root+'/students'+(pending?'?pending=1':'');
  const tabs = [['topics','逐题学情',root],['showcase','班级题解投稿',root+'/showcase'],
    ['students','学生完成情况',rosterUrl],['submissions','作业提交',root+'/submissions']];
  const nav = el('nav',{className:'assignment-tabs','aria-label':'作业导航'},
    tabs.map(([key,title,href])=>el('a',{href,'aria-current':key===active?'page':null},title)));
  const page = (...content)=>el('div',{},
    titleBar(assignment.title, jump('#classes/'+assignment.classId,'返回班级','staff-secondary'),
      assignment.status!=='CLOSED' ? btn('修改作业', () => operateDialog(async()=>editAssignment(await api('/classes'), assignment)), 'staff-secondary') : null,
      btn('刷新数据', refreshStaff)),
    el('p', {className: 'assignment-deadline-bar'},
      [assignment.totalScore!=null ? '满分 ' + assignment.totalScore + ' 分' : null,
        assignment.deadline ? '截止时间：' + date(assignment.deadline) : '无截止时间'].filter(Boolean).join(' · ')),
    nav,content);

  if (active==='showcase') {
    return page(assignment.deadline ? showcasePanel(id,await api(path+'/showcase')) :
      assignmentPanel('班级题解投稿','0 份',null,el('p',{className:'empty'},'本作业未设置截止时间，不开放题解投稿。')));
  }
  if (active==='students') {
    const students=await api(path+'/students');
    const visible=students.filter(s=>!pending || s.acceptedProblems<s.totalProblems);
    return page(assignmentPanel(pending?'未完成人员':'学生完成情况',visible.length+' 人',
      jump(root+'/students'+(pending?'':'?pending=1'),pending?'查看全班':'只看未完成','staff-secondary'),
      visible.length?table(['学生','得分','通过题目','完成状态','操作'],visible.map(student=>[
        ...studentProgress(student),
        btn('筛查该生提交',()=>{ location.hash=root+'/submissions?'+query({studentId:student.studentId,pending:pending?'1':''}); },'assignment-view')
      ]),'progress-roster'):el('p',{className:'empty'},pending&&students.length?'全班已完成这份作业。':'暂无学生。')));
  }
  if (active==='submissions') {
    const filters = {page:Number(params.get('page'))||1,studentId:params.get('studentId'),
      status:params.get('status'),problemId:params.get('problemId')};
    const [students,submissions] = await Promise.all([api(path+'/students'),api(path+'/submissions?'+query(filters))]);
    const {form,navigate} = listFilters('assignments/'+id+'/submissions', submissions.total, [
      label('学生',select('studentId',[['','全部学生'],...students.map(s=>[s.studentId,s.displayName+' · '+s.username])],filters.studentId??'')),
      label('判定',select('status',verdicts,filters.status??'')),
      label('题目',select('problemId',[['','全部题目'],...assignment.problems.map(p=>[p.id,p.title])],filters.problemId??''))
    ]);
    form.querySelector('.result-count').remove();
    return page(assignmentPanel('作业提交',submissions.total+' 条',
      jump(rosterUrl,'返回名单','staff-secondary'),form,submissionTable(submissions.items,false),
      pager(submissions,n=>navigate({...filters,page:n}))));
  }
  const [stats,students,attempts]=await Promise.all([api(path+'/statistics'),api(path+'/students'),api(path+'/insights')]);
  const avgScore = students.length
    ? (students.reduce((sum, s) => sum + Number(s.earnedScore || 0), 0) / students.length).toFixed(1)
    : '—';
  const maxScore = assignment.totalScore ?? (students[0]?.totalScore ?? 0);
  const metrics=[['整份全对',stats.acceptedStudents+'/'+stats.studentCount],
    ['班级均分',students.length ? avgScore+' / '+maxScore : '—'],
    ['尝试后无人通过',assignment.problems.filter(p=>attempts.some(a=>a.problemId===p.id)&&!attempts.some(a=>a.problemId===p.id&&a.passed)).length+' 题'],
    ['历史提交',String(stats.submissionCount)]];
  return page(numbers(metrics),problemInsights(assignment,students,attempts,params,next=>{
    location.hash=root+'?'+query(next);
  }));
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
    label('题解类别', select('kind', content.kind === 'ACCEPTED_REFERENCE'
      ? Object.entries(solutionKinds)
      : [['TEACHING_COMPARISON', solutionKinds.TEACHING_COMPARISON]], content.kind ?? 'TEACHING_COMPARISON')),
    label('算法思想与实现思路', box('approach', content.approach, {required: true, maxLength: 12000})),
    el('div', {className: 'form-row'},
      textField('时间复杂度', 'timeComplexity', content.timeComplexity, 240),
      textField('空间复杂度', 'spaceComplexity', content.spaceComplexity, 240),
      label('编程语言', select('language', SUPPORTED_LANGUAGES.map(item => [item.id, item.label]), normalizeLanguage(content.language ?? 'python')))),
    label('参考代码', box('referenceCode', content.referenceCode, {required: true, maxLength: 64000, spellcheck: false})),
    label('教师点评', box('teacherComment', content.teacherComment, {maxLength: 8000})),
    textField('题解标签（用逗号分隔）', 'tags', content.tags?.join('，'), 588, false)
  ], data => save(id ? '/solutions/' + id : '/solutions', id ? 'PUT' : 'POST', {
    ...Object.fromEntries(data), tags: data.get('tags').split(/[,，]/).map(tag => tag.trim()).filter(Boolean),
    // 编辑时带上打开表单时的版本号，避免旧页面覆盖其他窗口保存的新版本。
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
      el('p', {}, languageLabel(content.language)), codeBlock(content.referenceCode, content.language),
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
    panel('题解管理', owned.items.length?table(['题解', '算法策略', '状态', '最新版本', '发布版本', '开放时间', '操作'],
      owned.items.map(solution => [solution.title, solution.strategy,
        solution.state === 'WITHDRAWN' ? '已撤回' : badge(solution.state),
        'V' + solution.latestRevision, solution.publishedRevision ? 'V' + solution.publishedRevision : '—',
        date(solution.availableFrom), actions(btn('查看版本', () => openSolution(solution.id)),
          solution.state === 'PUBLISHED' ? btn('撤回题解', () => withdrawSolution(solution)) : null)])):hint('还没有题解'),
    pager(owned, value => go(value, candidatePage))),
    candidates ? panel('本题通过提交', candidates.items.length?table(['提交', '学生', '语言', '判定', '提交时间', '发布授权', '操作'],
      candidates.items.map(candidate => ['#' + candidate.id, candidate.studentName, languageLabel(candidate.language),
        badge(candidate.status), date(candidate.createdAt), '仅供私有引用',
        actions(btn('查看提交', () => showSubmission(candidate.id)),
          btn('私有引用', () => editSolution(problemId, assignmentId, null, candidate.id)))])):hint('暂无通过提交'),
    pager(candidates, value => go(page, value))) : null);
}

function focusTeacherSection(selector) {
  const target=staffView.querySelector(selector);
  if(!target) return;
  const heading=target.closest('section.panel')?.querySelector('h2');
  const node=selector==='.insight-focus'?target:heading||target;
  node.tabIndex=-1;
  node.focus({preventScroll:true});
  node.scrollIntoView({block:'start'});
}

async function teacherRoute(path) {
  const [segments, search = ''] = path.split('?');
  const [tab = 'courses', first, second] = segments.split('/');
  const params = new URLSearchParams(search);
  if (!tab || tab==='home') return {tab:'home',view:await teachingPage('home',params)};
  if (tab==='analytics') return {tab,view:await teachingPage(tab,params)};
  if (tab==='board') return {tab,view:await leaderboard(params,api)};
  if (tab === 'classes') return {tab, view: first?await classView(Number(first),second):await teachingPage(tab,params)};
  if (tab === 'problems') return {tab, view: await problemView(params)};
  if (tab === 'assignments') return {tab:"classes", view: await assignmentView(Number(first), params, second)};
  if (tab === 'solutions' && Number(first)) {
    return {tab: params.has('assignment') ? 'classes' : 'problems', view: await solutionView(Number(first), params)};
  }
  return {tab: 'courses', view: await courseView(Number(first), Number(second))};
}

startStaff(async path => {
  const result=await teacherRoute(path);
  const section=path.split(/[/?]/)[0];
  if (['classes','assignments','problems','analytics','board','solutions'].includes(section)) {
    const header=result.view.querySelector('.view-heading,.rank-head');
    if (header) {
      header.classList.add('illustrated-heading');
      header.querySelector('h1').after(svgNode('svg',{class:'section-art',viewBox:'0 0 260 96','aria-hidden':'true'},
        svgNode('use',{href:'/assets/section-art.svg#'+section})));
    }
  }
  return result;
});
