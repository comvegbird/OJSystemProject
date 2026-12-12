'use strict';

const MISTAKE_STATES = {OPEN: '待订正', CORRECTED: '已订正'};
const MISTAKE_VERDICTS = ['WA', 'TLE', 'MLE', 'RE', 'CE'];
const ANALYSIS_STATES = {
  NOT_REQUESTED: '未分析', QUEUED: '排队中', RUNNING: '分析中', READY: '已分析', UNAVAILABLE: '暂不可用'
};
const STATS_DAYS = 30;
const CHART_MIN_FAILURES = 3;
const CHART_COLORS = ['var(--chart-1)', 'var(--chart-2)', 'var(--chart-3)', 'var(--chart-4)', 'var(--chart-5)'];
const SVG_NS = 'http://www.w3.org/2000/svg';

function mistakeState(value) {
  return badge(MISTAKE_STATES[value], value === 'CORRECTED' ? 'pass' : 'wait');
}

function statTile(value, label) {
  return element('div', {class: 'stat'}, element('strong', {}, String(value)), element('span', {}, label));
}

function mistakesOverview(stats) {
  const {totals} = stats;
  const rate = totals.mistakes ? Math.round((totals.corrected / totals.mistakes) * 100) : 0;
  return panel(element('h2', {}, '学习概览'),
    element('div', {class: 'stat-row'},
      statTile(totals.open, '待订正'), statTile(totals.corrected, '已订正'), statTile(rate + '%', '订正率'),
      statTile(totals.failures, '失败提交'), statTile(totals.knowledgePoints, '涉及知识点')),
    element('div', {class: 'meter', role: 'img',
      'aria-label': `订正进度：已订正 ${totals.corrected} 题，待订正 ${totals.open} 题`},
      element('span', {class: 'meter-fill', style: `width:${rate}%`})),
    element('p', {class: 'muted small'}, `已订正 ${totals.corrected} 题，待订正 ${totals.open} 题`));
}

function verdictChart(stats) {
  const total = stats.totals.failures;
  const segments = stats.verdicts.map((item, index) => ({...item, color: CHART_COLORS[index]}));
  let done = 0;
  const stops = segments.map((segment) => {
    const start = (done / total) * 100;
    done += segment.count;
    return `${segment.color} ${start}% ${(done / total) * 100}%`;
  }).join(', ');
  const donut = element('div', {class: 'donut', role: 'img',
    'aria-label': '失败提交类型分布：' + segments.map((s) => `${STATUS[s.status]} ${s.count} 次`).join('，'),
    style: `background:conic-gradient(${stops})`}, element('span', {class: 'donut-total'}, String(total)));
  const legend = element('ul', {class: 'chart-legend'}, segments.map((segment) => element('li', {},
    element('span', {class: 'swatch', style: `background:${segment.color}`, 'aria-hidden': 'true'}),
    element('span', {}, segment.status + ' · ' + STATUS[segment.status]),
    element('span', {class: 'muted'}, `${segment.count} 次 · ${Math.round((segment.count / total) * 100)}%`))));
  return panel(element('h2', {}, '错题类型'), element('p', {class: 'muted small'}, '按失败提交次数统计'),
    element('div', {class: 'donut-row'}, donut, legend));
}

function timelineChart(stats) {
  const days = stats.timeline;
  const width = 600;
  const height = 160;
  const pad = 8;
  const max = Math.max(1, ...days.map((day) => Math.max(day.accepted, day.failed)));
  const stepX = (width - pad * 2) / Math.max(1, days.length - 1);
  const points = (key) => days
    .map((day, index) => `${(pad + index * stepX).toFixed(1)},${(height - pad - (day[key] / max) * (height - pad * 2)).toFixed(1)}`)
    .join(' ');
  const accepted = days.reduce((sum, day) => sum + day.accepted, 0);
  const failed = days.reduce((sum, day) => sum + day.failed, 0);
  const chart = document.createElementNS(SVG_NS, 'svg');
  chart.setAttribute('viewBox', `0 0 ${width} ${height}`);
  chart.setAttribute('class', 'line-chart');
  chart.setAttribute('role', 'img');
  chart.setAttribute('aria-label', `最近 ${days.length} 天提交：通过 ${accepted} 次，失败 ${failed} 次`);
  for (const [key, name] of [['accepted', 'accepted'], ['failed', 'failed']]) {
    const line = document.createElementNS(SVG_NS, 'polyline');
    line.setAttribute('points', points(key));
    line.setAttribute('class', 'line ' + name);
    chart.append(line);
  }
  return panel(element('h2', {}, '刷题记录'),
    element('p', {class: 'muted small'}, `最近 ${days.length} 天（UTC）· 单日最高 ${max} 次`),
    chart,
    element('div', {class: 'chart-axis'}, element('span', {}, days[0].date), element('span', {}, days[days.length - 1].date)),
    element('ul', {class: 'chart-legend'},
      element('li', {}, element('span', {class: 'swatch', style: 'background:var(--accent)', 'aria-hidden': 'true'}),
        element('span', {}, '通过'), element('span', {class: 'muted'}, `${accepted} 次`)),
      element('li', {}, element('span', {class: 'swatch', style: 'background:var(--error)', 'aria-hidden': 'true'}),
        element('span', {}, '失败'), element('span', {class: 'muted'}, `${failed} 次`))));
}

function knowledgeChart(stats) {
  const items = stats.knowledgePoints.slice(0, 8);
  const max = Math.max(1, ...items.map((item) => item.mistakes));
  return panel(element('h2', {}, '知识点'),
    element('p', {class: 'muted small'}, '按错题数排序，点击可按该知识点筛选'),
    element('ul', {class: 'bars'}, items.map((item) => element('li', {},
      link(item.title, route('mistakes', {knowledgePointId: item.id}), 'bar-label'),
      element('span', {class: 'bar-track'},
        element('span', {class: 'bar-seg open', style: `width:${(item.open / max) * 100}%`}),
        element('span', {class: 'bar-seg corrected', style: `width:${(item.corrected / max) * 100}%`})),
      element('span', {class: 'muted small'}, `${item.mistakes} 题 · 待订正 ${item.open}`)))));
}

function mistakeCharts(stats) {
  const charts = [];
  if (stats.totals.failures >= CHART_MIN_FAILURES) charts.push(verdictChart(stats));
  if (stats.totals.submissions > 0) charts.push(timelineChart(stats));
  if (stats.knowledgePoints.length) charts.push(knowledgeChart(stats));
  if (charts.length < 2) return charts;
  return [element('div', {class: 'grid'}, ...charts.slice(0, 2)), ...charts.slice(2)];
}

async function renderMistakes(params, get) {
  const values = {};
  for (const key of ['state', 'verdict', 'knowledgePointId']) {
    if (params.get(key)) values[key] = params.get(key);
  }
  const query = new URLSearchParams({...values, page: positive(params.get('page')) || 1, pageSize: PAGE_SIZE});
  const [data, knowledge, stats] = await Promise.all([
    get('/me/mistakes?' + query), get('/me/mistakes/knowledge-points'),
    // Charts are an extra: the list must still render when the aggregate is unavailable.
    get('/me/mistakes/stats?days=' + STATS_DAYS).catch(() => null)
  ]);
  const filters = filtersForm('mistakes', [
    field('订正状态', 'state', values.state, [['', '全部'], ...Object.entries(MISTAKE_STATES)]),
    field('判题错误类型', 'verdict', values.verdict,
      [['', '全部'], ...MISTAKE_VERDICTS.map((id) => [id, id + ' · ' + STATUS[id]])]),
    field('知识点', 'knowledgePointId', values.knowledgePointId,
      [['', '全部'], ...knowledge.map(({id, title}) => [id, title])])
  ]);
  const rows = data.items.map((item) => [
    link(item.title, route('mistake/' + item.problemId)),
    mistakeState(item.state), item.failedCount,
    item.knowledgePoints.map(({title}) => badge(title)), formatDate(item.lastAttemptAt)
  ]);
  return [heading('智能错题本'),
    ...(stats ? [mistakesOverview(stats), ...mistakeCharts(stats)] : []),
    panel(filters, rows.length
    ? table(['题目', '订正状态', '错误次数', '知识点', '最近判题'], rows)
    : empty(Object.keys(values).length ? '当前筛选暂无错题。' : '暂无历史错题。'), pagination(data, 'mistakes', values))];
}

async function renderMistake(id, params, get, signal) {
  const attempt = positive(params.get('attempt'));
  const page = positive(params.get('page')) || 1;
  const query = new URLSearchParams({page, pageSize: PAGE_SIZE});
  if (attempt) query.set('failureId', attempt);
  const detail = await get('/me/mistakes/' + id + '?' + query);
  const {mistake, selectedFailureId, correctionId} = detail;
  const [wrong, correction] = await Promise.all([
    get('/submissions/' + selectedFailureId),
    correctionId ? get('/submissions/' + correctionId) : Promise.resolve(null)
  ]);
  const path = 'mistake/' + id;
  const back = route(path, {attempt});
  const title = heading(mistake.title, null, '#mistakes', '智能错题本');
  title.append(element('div', {class: 'row meta'}, mistakeState(mistake.state),
    mistake.knowledgePoints.map(({title: name}) => badge(name)),
    link('查看题目', route('problem/' + id, {assignment: mistake.assignmentId, back}))));
  const selectedState = element('span');
  const history = table(['提交', '正式判题', '时间', 'AI 分析'], detail.attempts.map((item) => [
    MISTAKE_VERDICTS.includes(item.status)
      ? link('#' + item.id + (item.id === selectedFailureId ? ' · 当前' : ''), route(path, {attempt: item.id, page}))
      : link('#' + item.id, route('submission/' + item.id)),
    verdictBadge(item.status, true), formatDate(item.createdAt),
    item.status === 'AC' ? '—' : item.id === selectedFailureId ? selectedState : ANALYSIS_STATES[item.analysisState]
  ]));
  const report = element('div', {'aria-live': 'polite'}, text('正在读取分析状态…', 'empty'));
  void mistakeAnalysis(report, selectedState, selectedFailureId, mistake, back, get, signal);
  const compare = wrong.code != null && correction?.code != null &&
    wrong.code.length + correction.code.length <= 30_000;
  const [before, after] = compare ? diffCodeLines(wrong.code, correction.code) : [];
  return [title,
    element('div', {class: 'grid mistake-codes'}, mistakeCode('错误代码', wrong, before),
      mistakeCode('订正代码', correction, after)),
    panel(element('details', {}, element('summary', {}, '历史提交'), history, pagination(detail, path, {attempt}))),
    element('section', {class: 'panel ai-panel'}, element('h2', {}, '✦ AI 错误分析'), text('AI 分析仅供复盘参考，正式判题结果以提交记录为准。', 'analysis-note'), report)];
}

function mistakeCode(title, submission, diff) {
  return panel(element('h2', {}, title), submission
    ? element('div', {}, element('div', {class: 'row meta'}, verdictBadge(submission.status, true),
      link('提交 #' + submission.id, route('submission/' + submission.id))),
      diff ? codeDiffBlock(diff, submission.language) : codeWithCopy(codeBlock(submission.code || '', submission.language)))
    : empty('此错误提交之后暂无 AC 记录。'));
}

async function mistakeAnalysis(container, selectedState, id, mistake, back, get, signal) {
  const path = '/me/submissions/' + id + '/analysis';
  const status = new Set(['QUEUED', 'RUNNING']);
  async function run(request = false) {
    container.replaceChildren(text(request ? '正在提交分析请求…' : '正在读取分析状态…', 'empty'));
    try {
      let data = request ? await api(path, {method: 'POST', signal, cache: 'no-store'}) : await get(path);
      while (!signal.aborted && data.available && status.has(data.state)) {
        selectedState.textContent = ANALYSIS_STATES[data.state];
        container.replaceChildren(text(ANALYSIS_STATES[data.state] + '…', 'notice wait'));
        await delay(POLL_INTERVAL, signal);
        if (signal.aborted) return;
        data = await get(path);
      }
      if (signal.aborted) return;
      selectedState.textContent = ANALYSIS_STATES[data.state];
      const button = (label) => action(label, () => void run(true), 'button primary');
      if (data.state === 'READY') {
        container.replaceChildren(renderMistakeReport(data, mistake, back),
          data.available ? action('分析当前记录', () => void run(true)) : '');
      } else if (!data.available) {
        container.replaceChildren(empty('AI 服务暂不可用。错题、订正和判题记录可照常查看。'));
      } else if (data.state === 'UNAVAILABLE') {
        const errors = {
          BUDGET_EXHAUSTED: '本轮 AI 调用额度已用完。',
          HTTP_402: 'AI 服务余额不足。',
          HTTP_429: 'AI 服务请求过多，请稍后再试。',
          TIMEOUT: 'AI 分析超时。',
          SCHEMA_REJECTED: 'AI 报告未通过格式或引用校验。',
          INPUT_CHANGED: '判题资料已更新，可以重新分析。',
          INPUT_REJECTED: '当前资料超出分析范围或含疑似敏感信息。'
        };
        const message = errors[data.failureCode] || '分析暂未完成，请稍后重试。';
        container.replaceChildren(text(message, 'notice error'),
          data.failureCode !== 'BUDGET_EXHAUSTED' ? button('重试分析') : '');
      } else {
        container.replaceChildren(text('按需复盘这次错误提交及其同题记录。', 'muted'), button('AI 分析'));
      }
    } catch (error) {
      if (signal.aborted) return;
      selectedState.textContent = '状态读取失败';
      container.replaceChildren(text(describeError(error), 'notice error'),
        action('重新读取分析状态', () => void run()));
    }
  }

  await run();
}

function renderMistakeReport(data, mistake, back) {
  const report = data.analysis;
  const knowledge = mistake.knowledgePoints.slice(0, 8);
  const knowledgeName = (ref) => data.knowledgeLabels?.[ref] || knowledge[Number(ref.slice(3)) - 1]?.title || ref;
  const evidenceName = (ref) => ref === 'attempt' ? '错误提交' : ref === 'problem' ? '题面' : '公开样例 ' + ref.slice(7);
  const items = (list, renderItem) => element('ul', {class: 'analysis-list'},
    list.map((item) => element('li', {}, renderItem(item))));
  const note = text('AI 推测与练习建议 · 正式判定见历史提交', 'analysis-note');
  const knowledgeGroups = new Map();
  for (const [entries, key] of [[report.knowledgeSummaries, 'summary'], [report.practiceFocus, 'reason']]) {
    for (const {knowledgeRef, [key]: detail} of entries) {
      const name = knowledgeName(knowledgeRef).trim();
      if (!knowledgeGroups.has(name)) knowledgeGroups.set(name, {summary: new Set(), reason: new Set()});
      knowledgeGroups.get(name)[key].add(detail.trim());
    }
  }
  const practice = data.recommendations.length ? items(data.recommendations, (item) => [
    element('div', {class: 'row between'}, element('h4', {}, item.title),
      link('开始练习', route('problem/' + item.problemId, {assignment: item.assignmentId, back}), 'button primary')),
    text(item.reason),
    item.feedback.length ? element('div', {class: 'row'}, element('strong', {}, '推荐后练习'),
      item.feedback.map((attempt) => link('#' + attempt.id + ' · ' + attempt.status,
        route('submission/' + attempt.id), 'badge feedback ' +
        (attempt.status === 'AC' ? 'pass' : ACTIVE.has(attempt.status) ? 'wait' : 'fail'))))
      : text('完成练习后，提交结果会显示在这里。', 'muted small')
  ]) : empty('暂无推荐题目。');
  return element('div', {class: 'analysis-report'}, note,
    element('section', {}, element('h3', {}, '可能原因与改进'),
      report.hypotheses.length ? items(report.hypotheses, (item) => [
        text(item.summary, 'hypothesis'), element('p', {}, element('strong', {}, '验证步骤'), '　' + item.verification),
        element('div', {class: 'row'}, [...new Set(item.evidenceRefs)].map(ref => badge(evidenceName(ref))))
      ]) : empty('当前资料不足以提出错误原因。')),
    knowledgeGroups.size ? element('section', {},
      element('h3', {}, '知识点与复练方向'),
      items([...knowledgeGroups], ([name, {summary, reason}]) => [
        element('h4', {}, name), ...[...summary].map(detail => text(detail)),
        ...[...reason].filter(detail => !summary.has(detail))
          .map(detail => element('p', {}, element('strong', {}, '复练'), '　' + detail))
      ])) : null,
    element('section', {}, element('h3', {}, '举一反三'), practice));
}
