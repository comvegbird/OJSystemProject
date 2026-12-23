'use strict';

// Both roles read the same aggregates. Render names as text, never as markup.
async function leaderboard(params, get = api, {showMine=false} = {}) {
  const limit=5;
  const node = (tag, cls, ...children) => {
    const n = document.createElement(tag);
    n.className = cls;
    n.append(...children);
    return n;
  };
  const [classes,courses] = await Promise.all([get('/classes'),get('/courses')]);
  const scopes = [['','全校 · 公开题'],
    ...courses.filter(c => classes.some(g => g.courseId === c.id)).map(c => ['courseId='+c.id, '课程 · '+c.title]),
    ...classes.map(c => ['classId='+c.id, '班级 · '+c.name])];
  const scope = scopes.find(([k]) => k && k === 'classId='+params.get('classId')) ??
    scopes.find(([k]) => k === 'courseId='+params.get('courseId')) ?? scopes[0];
  const period = ['week','month'].includes(params.get('period')) ? params.get('period') : 'all';
  const order = [
    ['solved','刷题榜','通过的不同题目','题'],['contributions','题解贡献榜','审核通过且已开放的不同题目','题'],
    ['firstPass','一次通过榜','首次有效提交即通过的题目','题'],['activeDays','坚持榜','至少通过一题的天数','天']
  ];
  const list = await get('/leaderboard?'+[scope[0],'period='+period].filter(Boolean).join('&'));
  const filters = node('div','rank-tools');
  function picker(name,choices,initial) {
    const menu = node('select','');
    menu.setAttribute('aria-label',name);
    for (const [value,label] of choices) menu.add(new Option(label,value));
    menu.value = initial;
    menu.onchange = () => {
      location.hash = 'board?'+[range.value,'period='+when.value,'sort='+sort].filter(Boolean).join('&');
    };
    filters.append(menu);
    return menu;
  }
  const range = picker('统计范围',scopes,scope[0]);
  const when = picker('统计周期',[['all','历史累计'],['month','近 30 天'],['week','近 7 天']],period);
  const tabs = node('div','rank-tools');
  const results = node('section','panel rank-results');
  results.setAttribute('aria-live','polite');
  let sort = params.get('sort') || 'solved';
  function show([key,,caption,unit]) {
    sort = key;
    [...tabs.children].forEach((tab,i) => tab.setAttribute('aria-pressed',String(order[i][0] === sort)));
    // 切换榜单时复用同一份数据，排除该项为零的学生，同分时取首次出现的名次。
    const rows = list.filter(r=>r[key]>0).sort((a,b)=>b[key]-a[key]);
    results.replaceChildren();
    results.setAttribute('aria-label',caption);
    if (!rows.length) results.append(node('p','rank-note','本期暂无符合条件的记录。'));
    const stage=node('div','rank-stage');
    const rest=node('div','rank-list');
    if (rows.length) results.append(stage);
    let place=0;
    for (const [i,r] of rows.slice(0,limit).entries()) {
      if (!i || r[key] !== rows[i-1][key]) place=i+1;
      if (i<3) {
        const [name,code]=r.nickname.split(' · ');
        const medal=node('b','rank-medal',String(place));
        medal.setAttribute('aria-hidden','true');
        const entry=node('div','rank-winner place-'+place+(r.mine?' mine':''),
          medal,node('strong','winner-name',name+(r.mine?'（我）':'')),code?node('small','winner-code',code):'',
          node('div','rank-step',node('strong','',String(r[key])),node('span','',unit)));
        entry.setAttribute('role','img');
        entry.setAttribute('aria-label','第 '+place+' 名，'+(r.mine?'我，':'')+r.nickname+'，'+r[key]+unit);
        stage.append(entry);
        continue;
      }
      const [name,code]=r.nickname.split(' · ');
      const label=node('span','rank-user',name+(r.mine?'（我）':''),...(code?[node('small','rank-user-code',code)]:[]));
      const meter = node('progress','');
      meter.max=rows[0][key]; meter.value=r[key]; meter.setAttribute('aria-hidden','true');
      rest.append(node('div','rank-row'+(r.mine?' mine':''),
        node('b','','#'+place),label,meter,node('strong','',r[key]+' '+unit)));
    }
    if (rest.childElementCount) results.append(rest);
  }
  for (const item of order) {
    const button = node('button','',item[1]);
    button.type='button';
    button.onclick=()=>show(item);
    tabs.append(button);
  }
  show(order.find(r=>r[0]===sort) || order[0]);
  return node('div','rank-page',node('div','rank-head',node('h1','','风云榜'),filters),tabs,results,
    node('details','rank-note',node('summary','','排名规则'),node('p','','按北京时间统计，展示前 '+limit+' 人，同分并列。全校仅计公开题，课程与班级统计相应作业及关联公开题的自主练习。题解按审核时间计入，撤回后移除。')));
}
