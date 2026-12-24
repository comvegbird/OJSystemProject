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
    const ownerGroup=groups.find(g=>g.id===a.classId);
    const canEdit=Boolean(ownerGroup && !ownerGroup.archived && a.status!=='CLOSED');
    const scoreMeta=a.totalScore!=null ? '满分 '+a.totalScore+' 分' : null;
    const avgMeta=!draft && a.avgScore!=null ? '均分 '+Number(a.avgScore).toFixed(1) : null;
    return el('div',{className:'task-row'},
      el('div',{},jump(url,a.title,'task-name'),
        hint([showClass?a.className:null,a.total+' 题',scoreMeta,avgMeta,a.deadline?date(a.deadline)+' 截止':'无截止时间'].filter(Boolean).join(' · '))),
      taskBadge(a),draft?hint('尚未发布'):distribution(a.completed,a.attempted,a.students),
      actions(
        canEdit ? btn('修改作业',()=>operateDialog(async()=>editAssignment(groups,await api('/assignments/'+a.assignmentId))),'task-edit-btn') : null,
        groups.some(g=>!g.archived && g.courseId===a.courseId) ? btn('复用',()=>operateDialog(async()=>editAssignment(groups.filter(g=>g.courseId===a.courseId),null,await api('/assignments/'+a.assignmentId))),'task-clone-btn') : null));
  }));
}

async function teachingPage(tab,params) {
  const [all,groups,courses]=await Promise.all([api('/teaching/overview'),api('/classes'),api('/courses')]);
  const byClass=new Map(groups.map(g=>[g.id,all.filter(a=>a.classId===g.id)]));
  const activeGroups=groups.filter(group=>!group.archived);
  const activeIds=new Set(activeGroups.map(group=>group.id));
  const tasks=all.filter(a=>a.assignmentId && (tab!=='home' || activeIds.has(a.classId)));
  const published=tasks.filter(a=>a.status!=='DRAFT');
  const create=btn('新建班级',()=>editClass(courses),'primary');
  create.disabled=!courses.length;
  if(tab==='classes') {
    const archived=groups.filter(group=>group.archived);
    const grid=items=>el('div',{className:'class-grid'},items.map(group=>{
        const rows=byClass.get(group.id);
        const list=rows.filter(a=>a.assignmentId && a.status!=='DRAFT');
        return el('a',{className:'panel class-tile',href:'#classes/'+group.id},
          hint([rows[0]?.courseName,group.semester].filter(Boolean).join(' · ')),el('h2',{},group.name),
          el('div',{className:'class-summary'},
            el('span',{},el('strong',{},rows[0]?.students||0),' 名学生'),
            el('span',{},el('strong',{},list.length),' 份已发布作业')));
    }));
    return el('div',{},titleBar('我的班级',jump('#assignments','全部作业','staff-secondary'),create),
      activeGroups.length ? grid(activeGroups) : panel(null,el('p',{className:'empty'},
        archived.length?'暂无使用中的班级。':courses.length?'先创建一个班级。':'请联系管理员分配课程。')),
      archived.length ? el('details',{className:'archived-classes'},
        el('summary',{},'已归档（'+archived.length+'）'),grid(archived)) : null);
  }
  if(tab==='analytics') return analyticsDashboard(groups,courses,published,params);
  return teacherHome(activeGroups,published,create);
}

const chartPalette = ['var(--chart-1)','var(--chart-2)','var(--chart-3)','var(--chart-4)','var(--chart-5)','var(--chart-6)',
  'var(--chart-7)','var(--chart-8)','var(--chart-9)','var(--chart-10)','var(--chart-11)','var(--chart-12)'];
const errorNames = [['wa','答案错误 WA'],['tle','超时 TLE'],['mle','超内存 MLE'],['re','运行错误 RE'],['ce','编译错误 CE']];

// Classes keep a stable colour: the first twelve come from the theme palette, the rest use a
// golden-angle hue so any number of classes still stays distinguishable.
function classColor(index) {
  if(index<chartPalette.length) return chartPalette[index];
  return 'hsl('+((index*137.508)%360).toFixed(1)+' 55% var(--chart-l))';
}
function errorColor(index) {
  return 'var(--verdict-'+errorNames[index][0]+')';
}

function chartLegend(items) {
  return el('div',{className:'chart-legend'},items.map((item,i)=>el('span',{},
    el('i',{style:'--legend-color:'+(item.color||classColor(i))}),item.label)));
}

function classCompletionChart(groups,tasks) {
  // 按作业累计人次。同一名学生有两份作业，就在分母中计两次。
  const items=groups.map(group=>{
    const rows=tasks.filter(a=>a.classId===group.id);
    return {group,rows,n:totalOf(rows,'students'),t:totalOf(rows,'attempted'),d:totalOf(rows,'completed')};
  }).filter(item=>item.rows.length);
  if(!items.length) return el('p',{className:'empty'},'当前范围暂无已发布作业。');
  return el('div',{},
    chartLegend([{label:'全部通过',color:'var(--accent)'},{label:'部分通过',color:'var(--warning-chart)'},{label:'未提交',color:'var(--line)'}]),
    el('div',{className:'completion-chart',style:'--class-count:'+items.length},items.map(({group,rows,n,t,d})=>{
      const values=[d,t-d,n-t];
      const description=group.name+'：全部通过 '+percent(d,n)+'，部分通过 '+percent(t-d,n)+'，未提交 '+percent(n-t,n);
      return el('div',{className:'class-compare completion-item'},
        el('div',{className:'completion-name'},jump('#classes/'+group.id,group.name),hint(rows.length+' 份作业 · '+n+' 人次')),
        el('div',{className:'completion-track',role:'img','aria-label':description,title:description},
          n?[2,1,0].map(i=>values[i]?el('span',{className:'completion-part part-'+i,style:'height:'+(values[i]*100/n)+'%'},
            values[i]/n>=.12?Math.round(values[i]*100/n)+'%':''):null):null),
        el('div',{className:'completion-rate'},el('span',{'aria-label':'提交率'},percent(t,n)),
          el('small',{'aria-label':'全题通过率'},'提交率 · 全题通过率 '+percent(d,n))));
    })));
}

function questionGroups(rows) {
  const questions=new Map();
  for(const row of rows) {
    if(!questions.has(row.problemId)) questions.set(row.problemId,{id:row.problemId,title:row.problemTitle,
      order:Number(row.sortOrder),rows:[]});
    questions.get(row.problemId).rows.push(row);
  }
  return [...questions.values()].sort((a,b)=>a.order-b.order||a.id-b.id);
}

function accuracyChart(rows) {
  const questions=questionGroups(rows);
  if(!questions.length) return el('p',{className:'empty'},'所选作业暂无题目统计。');
  const classes=[...new Map(rows.map(r=>[r.classId,r.className])).entries()];
  return el('div',{},
    chartLegend(classes.map(([id,label],index)=>({label,color:classColor(index)}))),
    el('div',{className:'bar-chart-scroll',role:'region','aria-label':'各题最终通过率柱状图',tabIndex:0},
      el('div',{className:'bar-chart accuracy-chart',style:'min-width:'+Math.max(560,questions.length*Math.max(72,classes.length*24+42))+'px'},
        questions.map((question,index)=>el('div',{className:'bar-group'},
          el('div',{className:'bar-plot'},classes.map(([classId,className],classIndex)=>{
            const row=question.rows.find(r=>r.classId===classId);
            const rate=row&&row.students?100*Number(row.passed)/Number(row.students):0;
            const label=className+' · '+question.title+'：'+Number(row?.passed||0)+'/'+Number(row?.students||0)+' 人通过';
            return el('div',{className:'accuracy-column',title:label,'aria-label':label},
              el('span',{className:'bar-value'},rate?Math.round(rate)+'%':'0%'),
              el('i',{style:'height:'+rate+'%;--bar-color:'+classColor(classIndex)}));
          })),
          el('div',{className:'bar-label',title:question.title},'第 '+(index+1)+' 题'),
          el('small',{className:'bar-title',title:question.title},question.title))))));
}

function svgNode(tag,attrs={},...children) {
  const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const [key,value] of Object.entries(attrs)) if(value!==null&&value!==undefined) node.setAttribute(key,value);
  node.append(...children.flat().filter(Boolean));
  return node;
}
function svgText(x,y,text,cls='') {
  return svgNode('text',{x,y,class:cls},text);
}
function niceMaximum(value) {
  if(value<=0) return 1;
  const power=10**Math.floor(Math.log10(value));
  return Math.ceil(value/power*2)/2*power;
}
function chartFrame(labels,maximum,description) {
  const width=760,height=250,left=52,right=20,top=20,bottom=52;
  const plotWidth=width-left-right,plotHeight=height-top-bottom;
  const x=index=>labels.length===1?left+plotWidth/2:left+plotWidth*index/(labels.length-1);
  const y=value=>top+plotHeight-Number(value)/maximum*plotHeight;
  const svg=svgNode('svg',{viewBox:`0 0 ${width} ${height}`,role:'img','aria-label':description});
  for(let tick=0;tick<=4;tick++) {
    const value=maximum*tick/4,py=y(value);
    svg.append(svgNode('line',{x1:left,y1:py,x2:width-right,y2:py,class:'chart-grid'}),
      svgText(left-9,py+4,Math.round(value).toLocaleString(),'axis-value'));
  }
  const labelStep=Math.max(1,Math.ceil(labels.length/7));
  labels.forEach((label,index)=>{
    if(index%labelStep&&index!==labels.length-1) return;
    svg.append(svgText(x(index),height-25,label,'axis-label'));
  });
  return {svg,x,y,left,right,top,bottom,plotWidth,plotHeight};
}
function lineChart(labels,series,unit,description) {
  const valid=series.filter(item=>item.values.some(v=>v!==null&&v!==undefined));
  if(!labels.length||!valid.length) return el('p',{className:'empty'},'暂无可绘制的数据。');
  const maximum=niceMaximum(Math.max(...valid.flatMap(item=>item.values.filter(v=>v!==null&&v!==undefined).map(Number))));
  const frame=chartFrame(labels,maximum,description);
  valid.forEach((item,seriesIndex)=>{
    const color=classColor(seriesIndex);
    const points=item.values.map((value,index)=>value===null||value===undefined?null:{x:frame.x(index),y:frame.y(value),value:Number(value),index}).filter(Boolean);
    if(points.length>1) frame.svg.append(svgNode('polyline',{points:points.map(p=>p.x+','+p.y).join(' '),fill:'none',stroke:color,class:'analytics-line'}));
    for(const point of points) {
      const circle=svgNode('circle',{cx:point.x,cy:point.y,r:4,fill:color,class:'analytics-point'});
      circle.append(svgNode('title',{},item.label+' · '+labels[point.index]+'：'+Math.round(point.value*10)/10+unit));
      frame.svg.append(circle);
    }
  });
  return el('div',{},chartLegend(valid.map((item,index)=>({label:item.label,color:classColor(index)}))),
    el('div',{className:'line-chart-scroll'},frame.svg));
}

// Distribution view per question: the band spans the fastest and slowest accepted run,
// the line is the average and every dot is one accepted submission.
function distributionChart(rows,samples,metric,unit,description) {
  const questions=questionGroups(rows);
  const classes=[...new Map(rows.map(r=>[r.classId,r.className])).entries()];
  if(!questions.length||!classes.length) return el('p',{className:'empty'},'所选作业暂无用时或内存数据。');
  const points=new Map();
  for(const sample of samples||[]) {
    const value=Number(sample[metric]);
    if(!Number.isFinite(value)) continue;
    const key=sample.classId+':'+sample.problemId;
    if(!points.has(key)) points.set(key,[]);
    points.get(key).push(value);
  }
  const statKeys={ms:{avg:'avgMs',min:'minMs',max:'maxMs'},kb:{avg:'avgKb',min:'minKb',max:'maxKb'}};
  const stat=()=>statKeys[metric];
  const maximum=niceMaximum(Math.max(1,...questions.flatMap(question=>classes.map(([classId])=>{
    const row=question.rows.find(r=>r.classId===classId);
    return row?Number(row[stat().max]||0):0;
  }))));
  const frame=chartFrame(questions.map((q,i)=>'题 '+(i+1)),maximum,description+'。横轴按作业原题序排列。');
  classes.forEach(([classId,className],classIndex)=>{
    const color=classColor(classIndex);
    const upper=[],lower=[];
    questions.forEach((question,index)=>{
      const row=question.rows.find(r=>r.classId===classId);
      if(!row||row[stat().max]==null) return;
      upper.push({x:frame.x(index),y:frame.y(row[stat().max])});
      lower.push({x:frame.x(index),y:frame.y(row[stat().min])});
      const values=points.get(classId+':'+question.id)||[];
      values.forEach((value,order)=>{
        const jitter=(order%7-3)*3.2;
        const dot=svgNode('circle',{cx:frame.x(index)+jitter,cy:frame.y(value),r:2.6,fill:color,class:'analytics-sample'});
        dot.append(svgNode('title',{},className+' · '+question.title+'：'+value+unit));
        frame.svg.append(dot);
      });
    });
    if(upper.length>1) {
      const polygon=[...upper,...lower.reverse()].map(p=>p.x+','+p.y).join(' ');
      frame.svg.append(svgNode('polygon',{points:polygon,fill:color,class:'analytics-band'}));
    }
    const averages=questions.map((question,index)=>{
      const row=question.rows.find(r=>r.classId===classId);
      const value=row?row[stat().avg]:null;
      return value===null||value===undefined?null:{x:frame.x(index),y:frame.y(value),value:Number(value),index};
    }).filter(Boolean);
    if(averages.length>1) frame.svg.append(svgNode('polyline',{points:averages.map(p=>p.x+','+p.y).join(' '),
      fill:'none',stroke:color,class:'analytics-line'}));
    for(const point of averages) {
      const circle=svgNode('circle',{cx:point.x,cy:point.y,r:4,fill:color,class:'analytics-point'});
      circle.append(svgNode('title',{},className+' · '+(point.index+1)+' 题平均：'+Math.round(point.value*10)/10+unit));
      frame.svg.append(circle);
    }
  });
  return el('div',{},chartLegend(classes.map(([id,label],index)=>({label,color:classColor(index)}))),
    el('div',{className:'line-chart-scroll'},frame.svg));
}

function errorChart(rows) {
  const questions=questionGroups(rows);
  const classes=[...new Map(rows.map(r=>[r.classId,r.className])).entries()];
  const maximum=Math.max(0,...rows.map(row=>errorNames.reduce((sum,[key])=>sum+Number(row[key]||0),0)));
  if(!questions.length||!maximum) return el('p',{className:'empty'},'当前作业没有判题错误记录。');
  return el('div',{},
    chartLegend(errorNames.map(([key,label],i)=>({label,color:errorColor(i)}))),
    el('div',{className:'bar-chart-scroll',role:'region','aria-label':'各题判题错误分布堆叠柱状图',tabIndex:0},
      el('div',{className:'bar-chart error-chart',style:'min-width:'+Math.max(560,questions.length*Math.max(76,classes.length*27+42))+'px'},
        questions.map((question,index)=>el('div',{className:'bar-group'},
          el('div',{className:'bar-plot'},classes.map(([classId,className])=>{
            const row=question.rows.find(r=>r.classId===classId);
            const counts=errorNames.map(([key])=>Number(row?.[key]||0));
            const total=counts.reduce((a,b)=>a+b,0);
            const label=className+' · '+question.title+'：'+total+' 次错误';
            return el('div',{className:'error-column',title:label,'aria-label':label},
              el('span',{className:'bar-value'},String(total)),
              el('div',{className:'error-track'},counts.map((value,i)=>value?el('i',{style:'height:'+(value/maximum*100)+'%;--bar-color:'+errorColor(i)},
                el('span',{hidden:true},errorNames[i][1]+' '+value+' 次')):null)));
          })),
          el('div',{className:'bar-label',title:question.title},'第 '+(index+1)+' 题'),
          el('small',{className:'bar-title',title:question.title},question.title))))));
}

function openAssignmentPicker(available,selected,scope) {
  const titles=[...new Set(available.map(a=>a.title))];
  const body=el('div',{className:'assignment-picker'},titles.map(title=>{
    const rows=available.filter(a=>a.title===title);
    const choose=()=>{
      const next=new URLSearchParams(scope);next.set('task',title);
      staffDialog.close();location.hash='analytics?'+next;
    };
    return el('button',{type:'button',className:'assignment-choice',onclick:choose,'aria-pressed':title===selected},
      el('span',{className:'choice-marker','aria-hidden':'true'}),el('span',{className:'choice-copy'},
        el('strong',{},title),hint(rows.map(r=>r.className).join('、')+' · '+totalOf(rows,'total')+' 题')),
      el('span',{className:'choice-arrow','aria-hidden':'true'},'→'));
  }));
  openDialog('选择要分析的作业',el('div',{},el('p',{},'同名作业会按班级并排对比；题目以各作业题集的并集展示。'),body));
}

async function analyticsDashboard(groups,courses,published,params) {
  const group=Number(params.get('classId')),course=Number(params.get('courseId'));
  const scope=group?'classId='+group:course?'courseId='+course:'';
  const selection=select('scope',[['','全部班级'],...courses.map(c=>['courseId='+c.id,'课程 · '+c.title]),
    ...groups.map(g=>['classId='+g.id,'班级 · '+g.name])],scope);
  selection.onchange=()=>{location.hash='analytics?'+selection.value;};
  const visible=groups.filter(g=>(!group||g.id===group)&&(!course||g.courseId===course));
  const available=published.filter(a=>visible.some(g=>g.id===a.classId));
  // 各班复用作业后 ID 不同，这里按标题合并选项，便于对比同名作业。
  const titles=[...new Set(available.map(a=>a.title))];
  const selected=titles.includes(params.get('task'))?params.get('task'):titles[0]||'';
  const filtered=available.filter(a=>a.title===selected);
  let data={questions:[],trend:[],samples:[]},loadError='';
  if(selected) try {
    const query=new URLSearchParams(scope);query.set('task',selected);
    data=await api('/teaching/analytics?'+query);
  } catch(error) { loadError=error.message; }
  const picker=btn('选择作业',()=>openAssignmentPicker(available,selected,scope),'primary');
  picker.disabled=!available.length;
  const trend=data.trend||[];
  const trendChart=lineChart(trend.map(r=>String(r.day).slice(5)),[
    {label:'提交次数',values:trend.map(r=>Number(r.submissions))},
    {label:'AC 次数',values:trend.map(r=>Number(r.accepted))}],' 次',(selected||'当前范围')+' 的每日提交与 AC 趋势');
  return el('div',{className:'analytics-dashboard'},
    titleBar('学情分析',label('统计范围',selection)),
    el('section',{className:'analytics-context'},el('h2',{},selected||'暂无已发布作业'),picker),
    loadError?el('p',{className:'error',role:'alert'},'详细图表加载失败：'+loadError):null,
    panel('各班提交状态',classCompletionChart(visible,filtered)),
    el('section',{className:'panel'},el('div',{className:'panel-head'},el('h2',{},'当前作业 · 题目最终正确率')),
      hint('每根柱子表示一个班级中最终通过该题的学生比例；全部未通过时也会保留 0% 柱位。'),accuracyChart(data.questions||[])),
    el('div',{className:'analytics-two-column'},
      panel('各题用时分布',hint('单位：毫秒（ms），不同颜色代表不同班级。浅色带为最快到最慢区间，折线为平均值，圆点为每一次 AC 提交。'),
        distributionChart(data.questions||[],data.samples||[],'ms',' ms','各题用时分布')),
      panel('各题内存分布',hint('单位：KB，不同颜色代表不同班级。浅色带为最小到最大占用，折线为平均值，圆点为每一次 AC 提交。'),
        distributionChart(data.questions||[],data.samples||[],'kb',' KB','各题内存分布'))),
    panel('提交趋势',hint('每日正式提交次数与其中 AC 次数。'),trendChart),
    panel('当前作业 · 判题错误分布',hint('柱高表示错误提交总数，颜色区分判题类型；多班级按题分组。'),errorChart(data.questions||[])));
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
    progressTrend(tasks),el('h3',{},'历次作业'),table(['作业','得分','正式提交','通过率'],[...tasks.values()].map(list=>{
      const maxScore=list.reduce((sum,r)=>sum+Number(r.score||0),0);
      const gotScore=list.reduce((sum,r)=>sum+(r.passed?Number(r.score||0):0),0);
      return [list[0].title,maxScore?gotScore+' / '+maxScore+' 分':'—',String(totalOf(list,'tries')),meter(totalOf(list,'passed'),list.length,'通过率')];
    })),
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
  generate.className='primary';
  return el('div',{className:'ai-review'},
    el('div',{className:'review-actions'},jump('#solutions/'+pid+'?assignment='+id,'管理本题题解','staff-secondary'),generate),
    output);
}

function problemInsights(assignment,students,attempts,params,navigate) {
  const details=el('div',{className:'insight-focus','aria-live':'polite'});
  const names=new Map(students.map(s=>[s.studentId,s.displayName]));
  const byProblem=new Map(assignment.problems.map(p=>[p.id,new Map()]));
  for(const r of attempts) {
    const group=byProblem.get(r.problemId);
    if(group) group.set(r.studentId,Boolean(group.get(r.studentId)||r.passed));
  }
  const selectedId=Number(params.get('problemId'));
  const selected=assignment.problems.find(p=>p.id===selectedId) ?? assignment.problems[0];
  const scoreOf = pid => assignment.problemScores?.[pid] ?? assignment.problemScores?.[String(pid)];
  const rows=assignment.problems.map(p=>{
    const data=attempts.filter(r=>r.problemId===p.id);
    const passed=data.filter(r=>r.passed);
    const attempted=new Set(data.map(r=>r.studentId)).size;
    const ac=new Set(passed.map(r=>r.studentId)).size;
    const pts=scoreOf(p.id);
    const focus=btn(p.title+(pts!=null?' ('+pts+'分)':''),()=>navigate({problemId:p.id,focus:'topic'}));
    if(selected===p) {
      focus.setAttribute('aria-pressed','true');
      const best=(label,key,ref,unit,language)=>{
        const valid=passed.filter(r=>r.language===language && r[key]!=null && r[ref]);
        if(!valid.length) return el('div',{className:'best-result'},hint(label),'—');
        const min=Math.min(...valid.map(r=>r[key]));
        const winners=valid.filter(r=>r[key]===min);
        const links=winners.map(r=>{
          const student=btn(names.get(r.studentId),()=>showSubmission(r[ref]),'best-student');
          student.setAttribute('aria-label',names.get(r.studentId)+' · '+min+unit);
          return student;
        });
        return el('div',{className:'best-result'},hint(label),
          el('strong',{},min,el('span',{},unit)),
          links.length===1?links[0]:el('details',{className:'tied-students'},
            el('summary',{},links.length+' 人并列'),el('div',{},links)));
      };
      const labels=['答案错误 WA','超时 TLE','超内存 MLE','运行错误 RE','编译错误 CE'];
      const errors=['wa','tle','mle','reCount','ce'].map((k,i)=>[labels[i],totalOf(data,k)])
        .filter(([,n])=>n).sort((a,b)=>b[1]-a[1]);
      details.replaceChildren(el('h3',{},p.title,pts!=null?el('span',{className:'score-badge'},pts+' 分'):null),attempted?numbers([['尝试者通过率',percent(ac,attempted)],
        ['首次通过率',percent(totalOf(data,'firstPass'),attempted)],['平均尝试次数',attempted?(totalOf(data,'tries')/attempted).toFixed(1):'—']]):hint('尚无人尝试'),
        errors.length?el('section',{className:'error-breakdown'},el('h4',{},'错误分布'),
          errors.map(([label,n])=>el('div',{className:'err-bar'},label,
          el('progress',{value:n,max:errors[0][1],'aria-label':label}),n+' 次'))):null,
        passed.length?el('section',{className:'best-section'},
          el('div',{className:'best-heading'},el('h4',{},'最优提交'),hint('点击姓名查看代码')),
          [...new Set(passed.map(r=>r.language))].map(lang=>
            el('section',{className:'best-language'},
              el('h5',{},languageLabel(lang)),
              best('用时最短','ms','timeId',' ms',lang),
              best('内存最少','kb','memoryId',' KB',lang)))):attempted?hint('暂无正式通过提交'):null,
        reviewAdvice(assignment.id,p.id));
    }
    return [focus,distribution(ac,attempted,students.length,['通过','未通过','未尝试']),percent(ac,students.length)];
  });
  const matrix=el('details',{className:'matrix'},
    el('summary',{},el('strong',{},'学生答题热力图'),
      hint(students.length+' 名学生 · '+assignment.problems.length+' 道题'),
      el('span',{className:'matrix-toggle'},el('span',{},'展开'),el('span',{},'收起'))),
    el('div',{className:'matrix-legend'},
      el('span',{},el('b',{className:'passed'},'✓'),'通过'),
      el('span',{},el('b',{className:'blocked'},'×'),'未通过'),
      el('span',{},el('b',{},'—'),'未尝试')),
    el('div',{className:'heat-scroll',tabIndex:0,role:'region','aria-label':'学生答题明细'},el('table',{},
      el('thead',{},el('tr',{},el('th',{scope:'col'},'学生'),assignment.problems.map((p,i)=>el('th',{scope:'col',title:p.title,'aria-label':(i+1)+' '+p.title},'第 '+(i+1)+' 题')))),
      el('tbody',{},students.map(st=>el('tr',{},el('th',{scope:'row'},st.displayName),assignment.problems.map(p=>{
        const state=byProblem.get(p.id).get(st.studentId);
        const title=p.title+' · '+(state===undefined?'未尝试':state?'已通过':'尝试未通过');
        return el('td',{title,'aria-label':title,className:state===undefined?'':state?'passed':'blocked'},state===undefined?'—':state?'✓':'×');
      })))))));
  return panel('逐题学情',
    el('div',{className:'question-split'},table(['题目','学生分布','全班通过率'],rows,'question-list'),details),matrix);
}

function assignmentPanel(title,count,control,...content) {
  return el('section',{className:'panel assignment-panel'},
    el('header',{className:'assignment-heading'},
      el('h2',{},title,el('span',{className:'assignment-count'},count)),control),
    content);
}

function studentProgress(student) {
  const {acceptedProblems:done,totalProblems:total,earnedScore=0,totalScore=0}=student;
  const complete=total>0 && done===total;
  return [
    el('div',{className:'student-identity'},el('strong',{},student.displayName),hint(student.username)),
    el('div',{className:'student-score'},el('strong',{},String(earnedScore)),el('span',{},' / '+totalScore+' 分')),
    el('div',{className:'student-progress'},
      el('progress',{max:total||1,value:done,'aria-label':student.displayName+' 的通过题数'}),
      el('span',{},done+' / '+total)),
    el('span',{className:'status'+(complete?' ok':done?' wait':'')},complete?'全部通过':done?'部分通过':'尚未通过')
  ];
}

function showcasePanel(id,posts) {
  const decide=(post,approve)=>modalForm(approve?'确认精选':'取消精选或拒绝投稿',
    [el('p',{},approve?'请检查代码、注释和解题思路是否包含个人信息。截止后本班同学可查看完整代码及思路。':'处理后本班同学无法查看此投稿，不再计入贡献榜。')],
    ()=>api('/assignments/'+id+'/showcase/'+post.submissionId+'?approve='+approve,{method:'PUT'}),'审核状态已更新。','确认');
  const pending=posts.filter(post=>post.state==='PENDING').length;
  const featured=posts.filter(post=>post.state==='APPROVED').length;
  return assignmentPanel('班级题解投稿',posts.length+' 份',
    posts.length?hint('待审核 '+pending+'　已精选 '+featured):null,
    posts.length?el('div',{className:'post-list'},posts.map(post=>{
      const approved=post.state==='APPROVED', waiting=post.state==='PENDING';
      return el('article',{className:'post-entry'},
        el('div',{className:'post-body'},
          el('div',{className:'post-title'},el('h3',{},post.title),
            el('span',{className:'status'+(approved?' ok':waiting?' wait':'')},approved?'已精选':waiting?'待审核':'未采纳')),
          hint(post.author+' · 提交 #'+post.submissionId),
          el('p',{},post.explanation)),
        actions(btn('查看代码',()=>showSubmission(post.submissionId),'assignment-view'),
          waiting?btn('选为优秀题解',()=>decide(post,true),'primary'):null,
          post.state!=='DECLINED'?btn(approved?'取消精选':'不采纳',()=>decide(post,false)):null));
    })):el('p',{className:'empty'},'暂无授权投稿'));

}
