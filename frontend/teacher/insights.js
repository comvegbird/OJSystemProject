'use strict';

const jump = (href, text, cls='') => el('a', {href, className:cls}, text);
const hint = text => el('small', {}, text);
const percent = (n,total) => total ? +(100*n/total).toFixed(1)+'%' : '—';
const totalOf = (list,key) => list.reduce((n,r)=>n+Number(r[key]??0),0);
const closedTask = a => a.status==='CLOSED' || (a.status!=='DRAFT' && a.deadline &&
  Date.parse(a.deadline.replace(/Z?$/, 'Z'))<=Date.now());
const taskBadge = a => badge(closedTask(a)?'CLOSED':a.status);
function meter(n,total,title) {
  return el('div',{className:'meter'},el('progress',{value:n,max:total||1,'aria-label':title}),el('b',{},percent(n,total)));
}
function numbers(items) {
  return el('div',{className:'metrics'},items.map(([label,value])=>
    el('div',{className:'metric'},hint(label),el('strong',{},String(value)))));
}
function distribution(done, tried, total, labels=['全对','已交未全对','未交']) {
  if (!total) return hint('暂无统计数据');
  const values=[done,tried-done,total-tried];
  return el('div',{className:'distribution'},
    el('div',{className:'segments','aria-hidden':'true'},values.map((n,i)=>n?
      el('span',{className:'part-'+i,style:'flex:'+n}):null)),
    el('div',{className:'keys'},labels.map((label,i)=>el('span',{className:'key-'+i},label+' '+values[i]))));
}

function taskList(tasks,groups,showClass=false) {
  if(!tasks.length) return el('p',{className:'empty'},'暂无作业。');
  return el('div',{className:'tasks'},tasks.map(a=>{
    const draft=a.status==='DRAFT',url='#assignments/'+a.assignmentId;
    const late=closedTask(a)&&a.students>a.attempted;
    return el('div',{className:'task-row'},
      el('div',{},jump(url,a.title,'task-name'),
        hint([showClass?a.className:null,a.total+' 题',a.deadline?date(a.deadline)+' 截止':'无截止时间'].filter(Boolean).join(' · '))),
      taskBadge(a),draft?hint('尚未发布'):distribution(a.completed,a.attempted,a.students),
      actions(jump(url+(late?'?pending=1':''),draft?'查看草稿':late?'查看未完成':'查看学情',late?'main-link':''),
        !draft&&!late&&a.students>a.completed?jump(url+'?pending=1','未完成名单'):null,
        btn('复用',()=>operateDialog(async()=>editAssignment(groups.filter(g=>g.courseId===a.courseId),null,await api('/assignments/'+a.assignmentId))))));
  }));
}

async function teachingPage(tab,params) {
  const [all,groups,courses]=await Promise.all([api('/teaching/overview'),api('/classes'),api('/courses')]);
  const byClass=new Map(groups.map(g=>[g.id,all.filter(a=>a.classId===g.id)]));
  const tasks=all.filter(a=>a.assignmentId);
  const published=tasks.filter(a=>a.status!=='DRAFT');
  const create=btn('新建班级',()=>editClass(courses),'primary');
  create.disabled=!courses.length;
  if(tab==='classes') {
    return el('div',{},titleBar('我的班级',jump('#assignments','全部作业'),create),
      groups.length?el('div',{className:'class-grid'},groups.map(group=>{
        const rows=byClass.get(group.id);
        const list=rows.filter(a=>a.assignmentId && a.status!=='DRAFT');
        const last=list[0];
        return el('article',{className:'panel class-tile'},
          hint(rows[0]?.courseName),el('h2',{},jump('#classes/'+group.id,group.name)),
          el('p',{},(rows[0]?.students||0)+' 名学生　'+list.length+' 份已发布作业'),
          el('div',{className:'latest'},last?[hint('最近作业 · '+last.title),distribution(last.completed,last.attempted,last.students)]:hint('暂无已发布作业')),
          actions(btn('布置作业',()=>editAssignment([group]),'primary'),
            btn('编辑班级',()=>editClass(courses,group))));
      })):panel(null,el('p',{className:'empty'},courses.length?'先创建一个班级。':'请联系管理员分配课程。')));
  }
  if(tab==='analytics') {
    const group=Number(params.get('classId'));
    const course=Number(params.get('courseId'));
    const selection=select('scope',[['','全部班级'],...courses.map(c=>['courseId='+c.id,'课程 · '+c.title]),
      ...groups.map(g=>['classId='+g.id,'班级 · '+g.name])],group?'classId='+group:course?'courseId='+course:'');
    selection.onchange=()=>{location.hash='analytics?'+selection.value;};
    const visible=groups.filter(g=>(!group||g.id===group)&&(!course||g.courseId===course));
    const available=published.filter(a=>visible.some(g=>g.id===a.classId));
    const titles=[...new Set(available.map(a=>a.title))];
    const selected=titles.includes(params.get('task'))?params.get('task'):'';
    const task=select('task',[['','全部作业'],...titles.map(title=>[title,title])],selected);
    task.onchange=()=>{const next=new URLSearchParams(selection.value);next.set('task',task.value);location.hash='analytics?'+next;};
    const filtered=available.filter(a=>!selected || a.title===selected);
    return el('div',{},titleBar('学情分析',label('统计范围',selection),label('同名作业对比',task)),
      panel('各班作业完成情况',
        el('details',{className:'rules'},el('summary',{},'统计口径'),
          el('p',{},'按当前名单统计应交人次。截止前正式提交任一题计已交，全部通过计完成，不含补练。')),
        selected?hint('同名作业的题目可能不同。'):null,
        visible.map(g=>{
          const rows=filtered.filter(a=>a.classId===g.id);
          const n=totalOf(rows,'students'),t=totalOf(rows,'attempted'),d=totalOf(rows,'completed');
          return el('div',{className:'class-compare'},el('div',{},jump('#classes/'+g.id,g.name),hint(rows.length+' 份作业')),
            rows.length?distribution(d,t,n):hint('暂无作业'),
            el('div',{},el('span',{'aria-label':'提交率'},'提交率 '+percent(t,n)),el('small',{'aria-label':'全题通过率'},'全题通过率 '+percent(d,n))));
        })),panel('历次作业',taskList(filtered,groups,true)));
  }
  const current=published.filter(a=>!closedTask(a));
  const late=published.filter(closedTask);
  const missing=totalOf(late,'students')-totalOf(late,'attempted');
  const partial=totalOf(current,'attempted')-totalOf(current,'completed');
  const drafts=tasks.length-published.length;
  const priority=a=>a.status==='DRAFT'?2:closedTask(a)&&a.attempted<a.students?0:!closedTask(a)?1:3;
  const ordered=[...tasks].sort((a,b)=>priority(a)-priority(b));
  return el('div',{},titleBar('教学首页',jump('#assignments','全部作业'),
      groups.length?btn('布置作业',()=>editAssignment(groups),'primary'):create),
    el('section',{className:'teaching-focus'},
      el('div',{},el('h2',{},missing?'已截止 · '+missing+' 人次未交':current.length?'进行中 · '+current.length+' 份作业':'教学概览'),
        el('p',{},groups.length+' 个班级　'+current.length+' 份进行中'+(drafts?'　'+drafts+' 份草稿':''))),
      el('div',{},el('strong',{},partial+' 人次'),el('div',{},'进行中作业已交未全对'))),
    panel('作业进度',taskList(ordered.slice(0,6),groups,true),ordered.length>6?jump('#assignments','查看全部作业'):null));
}

function progressTrend(tasks) {
  if(tasks.size<2) return null;
  const series=[...tasks.values()].reverse();
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox','0 0 600 120');
  svg.setAttribute('aria-hidden','true');
  const path=document.createElementNS(svg.namespaceURI,'polyline');
  path.setAttribute('points',series.map((rows,i)=>
    (8+584*i/(series.length-1))+','+(110-100*totalOf(rows,'passed')/rows.length)).join(' '));
  path.setAttribute('fill','none');
  path.setAttribute('stroke','currentColor');
  path.setAttribute('stroke-width','3');
  svg.append(path);
  return el('figure',{className:'trend'},el('figcaption',{},'作业通过率 · 从早到晚'),svg,
    el('div',{},[series[0],series.at(-1)].map(rows=>el('span',{},rows[0].title+' '+percent(totalOf(rows,'passed'),rows.length)))));
}

async function studentHistory(group,student) {
  const rows=await api('/classes/'+group+'/students/'+student.id+'/progress');
  const tasks=new Map(),topics=new Map();
  for(const r of rows) {
    if(!tasks.has(r.id)) tasks.set(r.id,[]);
    tasks.get(r.id).push(r);
    for(const topic of r.topics?.split('、')||[]) {
      if(!topics.has(topic)) topics.set(topic,[]);
      topics.get(topic).push(r);
    }
  }
  openDialog(student.displayName+' · 班级学情',el('div',{},
    numbers([['通过题次',totalOf(rows,'passed')+'/'+rows.length],['正式提交',totalOf(rows,'tries')],['未尝试题次',rows.filter(r=>!r.tries).length]]),
    progressTrend(tasks),el('h3',{},'历次作业'),table(['作业','正式提交','通过率'],[...tasks.values()].map(list=>[
      list[0].title,String(totalOf(list,'tries')),meter(totalOf(list,'passed'),list.length,'通过率')])),
    el('h3',{},'知识点通过率'),table(['知识点','通过 / 题次','通过率'],[...topics].sort((a,b)=>(b[1].length-totalOf(b[1],'passed'))-(a[1].length-totalOf(a[1],'passed'))).map(([name,list])=>[
      name,totalOf(list,'passed')+' / '+list.length,meter(totalOf(list,'passed'),list.length,name)]))));
}

function reviewAdvice(id,pid) {
  const output=el('div',{role:'status'});
  const generate=btn('生成 AI 讲评', async()=>{
    generate.disabled=true;
    output.replaceChildren(hint('正在准备讲评…'));
    try {
      const data=await api('/assignments/'+id+'/insights/'+pid+'/review',{method:'POST'});
      output.replaceChildren(...data.methods.map(m=>el('div',{className:'review-method'},
        el('b',{},m.name),el('p',{},m.idea),hint(m.complexity))),el('h3',{},'课堂建议'),el('p',{},data.advice),hint('AI 生成，仅供教师备课参考。'));
    } catch(e) { output.replaceChildren(el('p',{className:'error'},e.message)); }
    finally { generate.disabled=false; }
  });
  return el('div',{className:'ai-review'},generate,el('details',{className:'rules'},el('summary',{},'不发送学生代码 · 数据范围'),el('p',{},'仅发送标题、题面节选和汇总判定。生成内容不代表实际解法分布。')),output);
}

function problemInsights(assignment,students,attempts,params,navigate) {
  const details=el('div',{className:'insight-focus','aria-live':'polite'});
  const names=new Map(students.map(s=>[s.studentId,s.displayName]));
  const byProblem=new Map(assignment.problems.map(p=>[p.id,new Map()]));
  for(const r of attempts) {
    const group=byProblem.get(r.problemId);
    if(group) group.set(r.studentId,Boolean(group.get(r.studentId)||r.passed));
  }
  const blocked=p=>[...byProblem.get(p.id).values()].filter(v=>!v).length;
  const original=params.get('order')==='original';
  const sorted=[...assignment.problems];
  if(!original) sorted.sort((a,b)=>blocked(b)-blocked(a));
  const rows=sorted.map(p=>{
    const data=attempts.filter(r=>r.problemId===p.id);
    const passed=data.filter(r=>r.passed);
    const attempted=new Set(data.map(r=>r.studentId)).size;
    const ac=new Set(passed.map(r=>r.studentId)).size;
    const focus=btn(p.title,()=>navigate({problemId:p.id,focus:'topic'}));
    if(Number(params.get('problemId')||sorted[0]?.id)===p.id) {
      focus.setAttribute('aria-pressed','true');
      const best=(key,ref,unit,language)=>{
        const valid=passed.filter(r=>r.language===language && r[key]!=null && r[ref]);
        if(!valid.length) return '—';
        const min=Math.min(...valid.map(r=>r[key]));
        return actions(...valid.filter(r=>r[key]===min).map(r=>btn(names.get(r.studentId)+' · '+min+unit,()=>showSubmission(r[ref]))));
      };
      const labels=['答案错误 WA','超时 TLE','超内存 MLE','运行错误 RE','编译错误 CE'];
      const errors=['wa','tle','mle','reCount','ce'].map((k,i)=>[labels[i],totalOf(data,k)])
        .filter(([,n])=>n).sort((a,b)=>b[1]-a[1]);
      details.replaceChildren(el('h3',{},p.title),attempted?numbers([['尝试者通过率',percent(ac,attempted)],
        ['首次通过率',percent(totalOf(data,'firstPass'),attempted)],['平均尝试次数',attempted?(totalOf(data,'tries')/attempted).toFixed(1):'—']]):hint('尚无人尝试'),
        ...errors.map(([label,n])=>el('div',{className:'err-bar'},label,
          el('progress',{value:n,max:errors[0][1],'aria-label':label}),n+' 次')),
        passed.length?table(['语言','用时最短','内存最少'],[...new Set(passed.map(r=>r.language))].map(lang=>[
          lang,best('ms','timeId',' ms',lang),best('kb','memoryId',' KB',lang)])):attempted?hint('暂无正式通过提交'):null,
        jump('#solutions/'+p.id+'?assignment='+assignment.id,'管理本题题解 →'),reviewAdvice(assignment.id,p.id));
    }
    return [focus,distribution(ac,attempted,students.length,['通过','未通过','未尝试']),percent(ac,students.length)];
  });
  const matrix=el('details',{className:'matrix'},el('summary',{},'学生答题热力图'),hint('原题序　✓ 通过　× 尝试未通过　— 未尝试'),
    el('div',{className:'heat-scroll',tabIndex:0},el('table',{},
      el('thead',{},el('tr',{},el('th',{},'学生'),assignment.problems.map((p,i)=>el('th',{title:p.title},i+1)))),
      el('tbody',{},students.map(st=>el('tr',{},el('th',{},st.displayName),assignment.problems.map(p=>{
        const state=byProblem.get(p.id).get(st.studentId);
        const title=p.title+' · '+(state===undefined?'未尝试':state?'已通过':'尝试未通过');
        return el('td',{title,'aria-label':title,className:state===undefined?'':state?'passed':'blocked'},state===undefined?'—':state?'✓':'×');
      })))))));
  return panel('逐题学情',actions(btn(original?'按未通过人数排序':'恢复原题序',()=>navigate({order:original?'':'original',focus:'topic'}))),
    el('div',{className:'question-split'},table(['题目','学生分布','全班通过率'],rows,'question-list'),details),matrix);
}

function showcasePanel(id,posts) {
  const decide=(post,approve)=>modalForm(approve?'确认精选':'取消精选或拒绝投稿',
    [el('p',{},approve?'请检查代码、注释和解题思路是否包含个人信息。截止后本班同学可查看完整代码及思路。':'处理后本班同学无法查看此投稿，不再计入贡献榜。')],
    ()=>api('/assignments/'+id+'/showcase/'+post.submissionId+'?approve='+approve,{method:'PUT'}),'审核状态已更新。','确认');
  return panel('班级题解投稿',posts.length?posts.map(p=>el('div',{className:'review-method'},
    el('b',{},p.title+' · '+p.author),el('p',{},p.explanation),actions(btn('查看代码',()=>showSubmission(p.submissionId)),
      p.state==='PENDING'?btn('选为优秀题解',()=>decide(p,true),'primary'):hint(p.state==='APPROVED'?'已精选':'未采纳'),
      p.state!=='DECLINED'?btn(p.state==='APPROVED'?'取消精选':'不采纳',()=>decide(p,false)):null))):
    hint('暂无授权投稿'));
}
