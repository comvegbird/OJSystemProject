'use strict';

const MISTAKE_STATES = {OPEN: '待订正', CORRECTED: '已订正'};
const MISTAKE_VERDICTS = ['WA', 'TLE', 'MLE', 'RE', 'CE'];
const ANALYSIS_STATES = {
  NOT_REQUESTED: '未分析', QUEUED: '排队中', RUNNING: '分析中', READY: '已分析', UNAVAILABLE: '暂不可用'
};

function mistakeState(value) {
  return badge(MISTAKE_STATES[value], value === 'CORRECTED' ? 'pass' : 'wait');
}

const MISTAKE_VERDICT_COLORS = {WA: 'wa', TLE: 'tle', MLE: 'mle', RE: 're', CE: 'ce'};

function mistakeCountCell(value) {
  return {
    value: value == null ? '—' : String(value),
    unit: value == null ? '' : '道'
  };
}

async function mistakeOverview(get) {
  // Global stats, independent of the current filter. Each request degrades to null on failure.
  const count = (q) => get('/me/mistakes?' + q + '&page=1&pageSize=1').then(
    (data) => data.total, () => null);
  const [open, corrected, ...verdictTotals] = await Promise.all([
    count('state=OPEN'), count('state=CORRECTED'),
    ...MISTAKE_VERDICTS.map((v) => count('verdict=' + v))
  ]);
  const total = open == null || corrected == null ? null : open + corrected;
  const card = (label, value, unit, detail, tone) => element('article',
    {class: 'dashboard-metric mistake-overview-card'},
    element('div', {class: 'dashboard-metric-heading'},
      element('span', {class: 'dashboard-metric-label'}, label),
      tone ? element('span', {class: 'overview-dot overview-dot-' + tone}) : null),
    element('div', {class: 'dashboard-metric-value'},
      element('strong', {}, value), unit ? element('span', {}, unit) : null),
    text(detail, 'dashboard-metric-detail'));
  const openCell = mistakeCountCell(open);
  const correctedCell = mistakeCountCell(corrected);
  const totalCell = mistakeCountCell(total);
  const cards = [
    card('待订正', openCell.value, openCell.unit, '最后一次提交错误', 'wait'),
    card('已订正', correctedCell.value, correctedCell.unit, '已提交正确答案', 'pass'),
    card('累计错题', totalCell.value, totalCell.unit, '历史错题总数', '')
  ];

  // Distribution counts by verdict history (SQL EXISTS), independent of correction state.
  const max = Math.max(1, ...verdictTotals.filter((v) => v != null));
  const bars = MISTAKE_VERDICTS.map((v, i) => {
    const n = verdictTotals[i];
    const width = n == null ? 0 : Math.round((n / max) * 100);
    return element('a', {
      class: 'verdict-bar ' + MISTAKE_VERDICT_COLORS[v],
      href: route('mistakes', {verdict: v}),
      'aria-label': STATUS[v] + ' ' + (n == null ? '数量未知' : n + ' 道，点击筛选')
    },
      element('span', {class: 'verdict-bar-fill', style: 'width:' + width + '%'}),
      element('span', {class: 'verdict-bar-label'}, v),
      element('span', {class: 'verdict-bar-count'}, n == null ? '—' : String(n)));
  });
  return element('section', {class: 'mistake-overview', 'aria-label': '错题概览'},
    element('div', {class: 'dashboard-metrics mistake-overview-cards'}, cards),
    element('div', {class: 'panel mistake-distribution'},
      element('div', {class: 'row between mistake-distribution-head'},
        element('strong', {}, '错误类型分布'),
        text('按历史失败类型统计 · 同一题可计入多类', 'muted small')),
      element('div', {class: 'verdict-bars'}, bars)));
}

async function renderMistakes(params, get) {
  const values = {};
  for (const key of ['state', 'verdict', 'knowledgePointId']) {
    if (params.get(key)) values[key] = params.get(key);
  }
  const query = new URLSearchParams({...values, page: positive(params.get('page')) || 1, pageSize: PAGE_SIZE});
  const [data, knowledge, overview] = await Promise.all([
    get('/me/mistakes?' + query), get('/me/mistakes/knowledge-points'), mistakeOverview(get)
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
  return [heading('智能错题本'), overview, panel(filters, rows.length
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
      diff ? codeDiffBlock(diff, submission.language) : codeBlock(submission.code || '', submission.language))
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
