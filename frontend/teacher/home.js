'use strict';

function homeIcon(name) {
  const paths={
    classes:'M3 4h18v13H3z M8 21h8 M12 17v4 M7 9h10 M7 13h6',
    students:'M15 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2 M12 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0 M16 3a4 4 0 0 1 0 8 M17 14q5 1 5 7',
    attempts:'M3 4l18 8-18 8 3-8z M6 12h15',
    rate:'M3 17l6-6 4 4 8-9 M14 6h7v7',
    clock:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M12 6v6l4 2',
    review:'M4 3h16v18H4z M8 8h8 M8 12h5 M8 16h3',
    spark:'M10 3Q11 12 19 13Q11 14 10 22Q9 14 1 13Q9 12 10 3Z M19 2v6 M16 5h6'
  };
  return svgNode('svg',{viewBox:'0 0 24 24',width:22,height:22,fill:'none',stroke:'currentColor',
    'stroke-width':1.8,'stroke-linejoin':'round','stroke-linecap':'round','aria-hidden':'true'},svgNode('path',{d:paths[name]}));
}

function homeTrend(days) {
  const total=totalOf(days,'attempts'),accepted=totalOf(days,'accepted'),judged=totalOf(days,'judged');
  const peak=Math.max(1,...days.map(d=>d.attempts));
  const parts=[['通过',accepted,'var(--pass)'],['未通过',judged-accepted,'var(--miss)']];
  if(total>judged) parts.push(['其他',total-judged,'var(--other)']);
  const ring=el('div',{className:'week-ring'},
    el('strong',{},total),hint('提交总数'));
  if(total) ring.style.background='conic-gradient(var(--pass) 0 '+(100*accepted/total)+'%,var(--miss) 0 '+(100*judged/total)+'%,var(--other) 0)';
  const summary=el('div',{className:'week-summary'},ring,
    chartLegend(parts.map(([label,value,color])=>({label:label+' '+value,color}))));
  const list=el('div',{className:'week-days'},
    el('div',{className:'week-day'},el('span',{},'日期'),el('span',{}),el('span',{},'提交'),el('span',{},'通过')),
    days.map(d=>{
      const label=d.dayKey.slice(5).replace('-','/');
      const track=el('div',{className:'week-track','aria-hidden':'true'});
      // 每日条长按本周峰值缩放，分段与左侧环图共用颜色。
      [d.accepted,d.judged-d.accepted,d.attempts-d.judged].forEach((n,i)=>{
        if(n) track.append(el('i',{style:'width:'+100*n/peak+'%;background:'+parts[i][2]}));
      });
      return el('div',{className:'week-day'+(d.attempts?'':' quiet'),role:'img',
        'aria-label':label+' 提交 '+d.attempts+' 次，通过 '+d.accepted+' 次'},
        el('span',{},label),track,el('b',{},d.attempts),el('b',{},d.accepted));
    }));
  return el('section',{className:'panel home-trend'},
    el('header',{},el('h2',{},'近七天提交概览'),hint('通过率 '+percent(accepted,judged))),
    el('div',{className:'week-chart'},summary,list));
}

function homeTodos(tasks,pending) {
  const current=tasks.filter(a=>!closedTask(a));
  const due=current.filter(a=>a.deadline && Date.parse(a.deadline.replace(/Z?$/,'Z'))<=Date.now()+72*3600000);
  const reviews=pending.map(r=>({...tasks.find(a=>a.assignmentId===r.assignmentId),waiting:r.waiting})).filter(r=>r.assignmentId);
  const follow=current.filter(a=>a.students>a.completed);
  function item(icon,label,count,rows,path,detail) {
    const control=btn('',()=>{
      if(rows.length===1) {location.hash=path(rows[0]);return;}
      openDialog(label,el('div',{className:'assignment-picker'},rows.map(a=>
        el('a',{className:'assignment-choice',href:path(a),onclick:()=>staffDialog.close()},
          el('div',{className:'choice-copy'},el('strong',{},a.title),hint(a.className+' · '+detail(a))), '→'))));
    },'todo-item');
    control.disabled=!rows.length;
    control.append(homeIcon(icon),el('span',{},label),el('strong',{},count),el('span',{'aria-hidden':'true'},rows.length?'›':''));
    return control;
  }
  return panel('教学待办',el('div',{className:'home-todos'},
    item('review','待审核题解',totalOf(reviews,'waiting')+' 份',reviews,a=>'#assignments/'+a.assignmentId+'/showcase',a=>a.waiting+' 份待审核'),
    item('clock','三天内截止',due.length+' 份',due,a=>'#assignments/'+a.assignmentId,a=>date(a.deadline)+' 截止'),
    item('students','进行中未完成',(totalOf(follow,'students')-totalOf(follow,'completed'))+' 人次',follow,
      a=>'#assignments/'+a.assignmentId+'/students?pending=1',a=>(a.students-a.completed)+' 人未完成')));
}

function homeObservation({errors,observation,daily}) {
  const top=errors[0];
  const reasons=[['wa','答案错误','用边界样例演示如何核对输出'],['tle','超时','对比不同解法的时间复杂度'],
    ['mle','超内存','检查数组规模和额外空间'],['runtimeErrors','运行错误','演示如何排查越界和异常输入'],['ce','编译错误','演示如何从首条编译报错定位问题']];
  const [key,reason,tip]=top?reasons.sort((a,b)=>top[b[0]]-top[a[0]])[0]:[];
  const summary=top?'《'+top.title+'》有 '+top.affected+' 名学生出现过判题错误，共 '+top.mistakes+' 次。其中'+reason+' '+top[key]+' 次，建议课上'+tip+'。':
    daily.length?'近七天没有记录到判题错误。':'近七天暂无正式作业提交。学生提交后，这里会汇总常见错误。';
  const heading=el('h2',{},homeIcon('spark'),observation.advice?'AI 教学观察':'教学观察');
  const copy=el('p',{role:'status'},observation.advice||summary);
  const generate=btn('生成 AI 观察',async()=>{
    generate.disabled=true;
    generate.textContent='生成中…';
    try {
      copy.textContent=await api('/teaching/dashboard/observation',{method:'POST'});
      heading.replaceChildren(homeIcon('spark'),'AI 教学观察');
      status.textContent='';
      generate.remove();
    } catch(e) {
      generate.textContent='重试生成';
      generate.disabled=false;
      status.textContent=e.message;
    }
  },'staff-secondary');
  const status=hint(!observation.advice && daily.length?(observation.available?'仅发送匿名统计，数据未变化时复用已有结果。':'近七天数据摘要 · AI 暂不可用'):'');
  return el('section',{className:'home-observation'},el('div',{},heading,copy,status),
    actions(!observation.advice && observation.available && daily.length?generate:null,jump('#analytics','查看学情 →','staff-secondary')));
}

async function teacherHome(groups,tasks,create) {
  const data=await api('/teaching/dashboard');
  const today=new Date(data.today+'T00:00:00Z');
  const hour=(new Date().getUTCHours()+8)%24;
  const greeting=hour<6?'夜深了':hour<12?'上午好':hour<18?'下午好':'晚上好';
  const days=Array.from({length:7},(_,i)=>{
    const dayKey=new Date(today.getTime()-(6-i)*86400000).toISOString().slice(0,10);
    return data.daily.find(d=>d.dayKey===dayKey)||{dayKey,attempts:0,accepted:0,judged:0};
  });
  const week=days.slice(-((today.getUTCDay()+6)%7+1));
  const metrics=[['classes','管理班级',groups.length],['students','授课学生',data.students],
    ['attempts','今日提交',days[6].attempts],['rate','本周通过率',percent(totalOf(week,'accepted'),totalOf(week,'judged'))]];
  const activity=data.activity.map(r=>({...r,name:groups.find(g=>g.id===r.classId)?.name,rate:r.active/(r.students||1)})).sort((a,b)=>b.rate-a.rate);
  return el('div',{className:'teacher-home'},
    el('header',{className:'teaching-focus'},
      el('div',{},hint(today.toLocaleDateString('zh-CN',{month:'long',day:'numeric',weekday:'long',timeZone:'UTC'})),
        el('h1',{},greeting+'，'+staffUser.displayName+'！')),
      actions(jump('#assignments','全部作业','staff-secondary'),groups.length?btn('布置作业',()=>editAssignment(groups),'primary'):create)),
    el('div',{className:'home-metrics'},metrics.map(([icon,label,value])=>el('div',{className:'panel'},
      el('span',{},homeIcon(icon)),el('div',{},hint(label),el('strong',{},value))))),
    el('div',{className:'home-main'},homeTrend(days),homeTodos(tasks,data.pending)),
    homeObservation(data),
    el('div',{className:'home-bottom'},
      panel('班级活跃度',hint('近七天有提交的学生占本班人数的比例'),
        activity.length?activity.map(r=>el('a',{href:'#classes/'+r.classId,className:'activity-link'},
          el('span',{},r.name),hint(r.active+' / '+r.students+' 人'),el('strong',{},percent(r.active,r.students)),
          el('progress',{value:r.active,max:r.students||1,'aria-label':r.name+'活跃人数'}))):hint('暂无班级')),
      panel('近期易错题',hint('近七天按错误提交次数排序，点击查看对应作业学情'),
        data.errors.length?data.errors.map((r,i)=>el('a',{href:'#assignments/'+r.assignmentId+'?problemId='+r.problemId,className:'error-link'},
          el('b',{},i+1),el('span',{},r.title),hint(r.mistakes+' 次'))):el('p',{className:'empty'},'暂无错误提交'))),
    hint('按北京时间统计在用班级的正式作业，不含补练。授课学生跨班去重，本周通过率按周一至今已判题的提交计算。'));
}
