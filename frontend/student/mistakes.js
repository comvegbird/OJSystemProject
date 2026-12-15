'use strict';

const MISTAKE_STATES = {OPEN: '待订正', CORRECTED: '已订正'};
const MISTAKE_VERDICTS = ['WA', 'TLE', 'MLE', 'RE', 'CE'];
const ANALYSIS_STATES = {
  NOT_REQUESTED: '未分析', QUEUED: '排队中', RUNNING: '分析中', READY: '已分析', UNAVAILABLE: '暂不可用'
};
const REVIEW_PERIODS = [7, 30, 90];
const STATS_DAYS = 2 * Math.max(...REVIEW_PERIODS);
const CHART_COLORS = ['var(--chart-1)', 'var(--chart-2)', 'var(--chart-3)', 'var(--chart-4)', 'var(--chart-5)'];
const SHARE_FORMAT = new Intl.NumberFormat('zh-CN', {style: 'percent', maximumFractionDigits: 1});
const SVG_NS = 'http://www.w3.org/2000/svg';

function mistakeState(value) {
  return badge(MISTAKE_STATES[value], value === 'CORRECTED' ? 'pass' : 'wait');
}

function mistakesOverview({totals}, rate) {
  const ring = chartSvg('svg', {viewBox: '0 0 100 100', 'aria-hidden': true});
  ring.append(chartSvg('circle', {cx: 50, cy: 50, r: 44}),
    chartSvg('circle', {cx: 50, cy: 50, r: 44, pathLength: 100, 'stroke-dasharray': rate + ' 100'}));
  return element('section', {class: 'progress-summary'},
    element('div', {class: 'correction-ring'}, ring, element('strong', {}, rate + '%'), '订正率'),
    element('div', {}, element('h2', {}, '待订正'),
      element('div', {class: 'pending-count'}, element('strong', {}, totals.open), ' 题'),
      element('span', {class: 'muted'}, `已订正 ${totals.corrected} / ${totals.mistakes} 题`)));
}

function commonErrors(stats) {
  const total = stats.totals.failures;
  const errors = stats.verdicts.filter(item => item.count).sort((a, b) => b.count - a.count);
  const bar = element('div', {class: 'error-strip'});
  const labels = element('div', {class: 'error-labels'});
  for (const {status, count} of errors) {
    const color = CHART_COLORS[MISTAKE_VERDICTS.indexOf(status)];
    const detail = STATUS[status] + ' · ' + count + ' 次 · ' + SHARE_FORMAT.format(count / total);
    const href = route('mistakes', {verdict: status});
    bar.append(element('a', {href, title: detail, tabindex: -1, 'aria-hidden': true,
      style: `flex:${count};background:${color}`}));
    labels.append(element('a', {href, title: detail, 'aria-label': '筛选' + detail},
      element('i', {class: 'swatch', style: 'background:' + color}), STATUS[status], element('b', {}, count)));
  }
  return element('section', {}, chartHeading('错误分布', total + ' 次失败提交'), bar, labels);
}

function pendingTopics(topics) {
  const top = topics.slice(0, 3);
  return element('section', {}, chartHeading('待订正知识点', '按题数排序'),
    element('div', {class: 'topic-rank'}, top.map(item =>
      element('a', {href: route('mistakes', {state: 'OPEN', knowledgePointId: item.id}),
        title: '筛选待订正 · ' + item.title},
        element('span', {class: 'bar-label'}, item.title),
        element('span', {class: 'bar-track'}, element('span', {class: 'bar-seg open',
          style: `width:${100 * item.open / top[0].open}%`})), item.open + ' 题'))));
}

function reviewAdvice(totals, topic, values) {
  if (!totals.open) return null;
  const selected = values.state === 'OPEN' && !values.verdict &&
    String(topic?.id ?? '') === (values.knowledgePointId || '');
  const message = topic
    ? `${totals.open} 道待订正题中有 ${topic.open} 道涉及「${topic.title}」，建议先集中复练这个知识点。`
    : '从最近一次答错的题开始，对照判题结果复查代码。';
  return element('aside', {class: 'review-advice'},
    element('strong', {}, '复习建议'), element('span', {}, message),
    selected ? link('查看全部错题', '#mistakes') :
      link(topic ? '复练这 ' + topic.open + ' 题 →' : '查看待订正题 →', route('mistakes', {state: 'OPEN', knowledgePointId: topic?.id})));
}

function chartHeading(title, note) {
  return element('header', {class: 'chart-heading'}, element('h2', {}, title), element('span', {}, note));
}

function chartSvg(tag, attributes) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  return node;
}

function timelineChart({timeline: days}) {
  const max = Math.max(1, ...days.flatMap(day => [day.accepted, day.failed]));
  const last = days.length - 1;
  const x = i => 100 * i / Math.max(1, last);
  const chart = chartSvg('svg', {viewBox: '0 0 100 100', preserveAspectRatio: 'none',
    class: 'line-chart', 'aria-hidden': true});
  const legend = element('div', {class: 'timeline-legend'});
  const date = element('span', {class: 'muted'});
  const values = {};
  for (const [key, label] of [['accepted', '通过'], ['failed', '失败']]) {
    const points = days.map((day, i) => `${x(i)},${100 - day[key] / max * 100}`).join(' ');
    chart.append(chartSvg('polyline', {points, class: 'line ' + key}));
    values[key] = element('strong');
    legend.append(element('span', {}, element('i', {class: 'swatch ' + key}), label, values[key]));
  }
  legend.append(date);
  const cursor = element('div', {class: 'timeline-cursor'});
  const plot = element('div', {class: 'timeline-plot', tabindex: 0, role: 'slider',
    'aria-label': '每日提交记录', 'aria-valuemin': 0, 'aria-valuemax': last}, chart, cursor);
  const totals = days.reduce((sum, day) => ({
    accepted: sum.accepted + day.accepted, failed: sum.failed + day.failed
  }), {accepted: 0, failed: 0});
  let index = last;
  function showDay(i) {
    index = i ?? last;
    const day = days[index];
    const counts = i == null ? totals : day;
    date.textContent = i == null ? '合计' : day.date.slice(5);
    values.accepted.textContent = counts.accepted;
    values.failed.textContent = counts.failed;
    cursor.hidden = i == null;
    cursor.style.left = x(index) + '%';
    plot.setAttribute('aria-valuenow', index);
    plot.setAttribute('aria-valuetext', `${day.date} 通过 ${day.accepted} 次，失败 ${day.failed} 次`);
  }
  function inspect(event) {
    const rect = plot.getBoundingClientRect();
    showDay(Math.max(0, Math.min(last, Math.round((event.clientX - rect.left) / rect.width * last))));
  }
  plot.addEventListener('pointermove', inspect);
  plot.addEventListener('pointerdown', inspect);
  plot.addEventListener('pointerleave', event => {
    if (event.pointerType !== 'touch') showDay();
  });
  plot.addEventListener('focus', () => showDay(index));
  plot.addEventListener('blur', () => showDay());
  plot.addEventListener('keydown', event => {
    const next = {ArrowLeft: index - 1, ArrowRight: index + 1, ArrowUp: index + 1,
      ArrowDown: index - 1, Home: 0, End: last}[event.key];
    if (next == null) return;
    event.preventDefault();
    showDay(Math.max(0, Math.min(last, next)));
  });
  showDay();
  return panel(chartHeading('每日提交趋势', `近 ${days.length} 天 · UTC`), legend, plot,
    element('div', {class: 'chart-axis'}, days[0].date.slice(5), element('span', {}, days[last].date.slice(5))));
}

function practiceMetrics(days) {
  let total = 0, passed = 0, active = 0, run = 0, longest = 0;
  for (const {accepted, failed} of days) {
    passed += accepted;
    total += accepted + failed;
    if (accepted + failed) {
      active++;
      longest = Math.max(longest, ++run);
    } else run = 0;
  }
  return {total, active, longest, rate: total ? passed / total : null};
}

function periodMetrics(timeline, size) {
  const current = practiceMetrics(timeline.slice(-size));
  const previous = practiceMetrics(timeline.slice(-size * 2, -size));
  function tile(label, key, unit) {
    const format = value => value == null ? '—' : key === 'rate' ? SHARE_FORMAT.format(value) : value + unit;
    return element('div', {class: 'stat'}, element('span', {}, label),
      element('strong', {}, format(current[key])),
      element('small', {}, '前 ' + size + ' 天  ' + format(previous[key])));
  }
  return element('div', {class: 'stat-row'},
    tile('有效提交', 'total', ' 次'), tile('活跃天数', 'active', ' 天'),
    tile('提交通过率', 'rate'), tile('最长连续练习', 'longest', ' 天'));
}

function revisitQueue(open, get) {
  const list = element('div', {class: 'revisit-list', role: 'status'});
  const view = panel(chartHeading('最久未练的错题', '全部待订正 · 最多 3 题'), list);
  if (!open) list.append(empty('所有错题都已订正。'));
  async function load() {
    list.replaceChildren(text('正在读取待订正题目…', 'muted small'));
    try {
      // The API sorts by last attempt descending. Only the tail is needed.
      const page = Math.ceil(open / 3);
      const fetchPage = n => get('/me/mistakes?state=OPEN&pageSize=3&page=' + n);
      const tail = await fetchPage(page);
      const items = tail.items.slice().reverse();
      if (items.length < 3 && page > 1) items.push(...(await fetchPage(page - 1)).items.slice().reverse());
      list.replaceChildren(...items.slice(0, 3).map(item => {
        const date = item.lastAttemptAt.slice(0, 10);
        return element('a', {href: route('mistake/' + item.problemId)},
          element('div', {}, element('strong', {}, item.title),
            element('small', {}, '上次提交 ' + date + ' · 累计答错 ' + item.failedCount + ' 次')),
          element('span', {}, '去复盘 →'));
      }));
      if (!items.length) list.append(empty('暂无待订正题目。'));
    } catch {
      list.replaceChildren(action('加载失败，点击重试', load));
    }
  }
  return {view, load: open ? load : null};
}

function practiceDetails(stats, get) {
  const switcher = element('div', {class: 'period-switch', role: 'group', 'aria-label': '统计周期'});
  const metrics = element('div', {'aria-live': 'polite'});
  const trend = element('div', {class: 'practice-trend'});
  const queue = revisitQueue(stats.totals.open, get);
  const details = element('details', {class: 'mistake-details'},
    element('summary', {}, '详细统计'),
    element('header', {class: 'practice-header'}, element('h2', {}, '练习表现'),
      element('span', {}, '全部练习 · 按 UTC 自然日统计'), switcher),
    metrics, element('div', {class: 'mistake-charts'}, trend, queue.view));
  function select(size) {
    for (const button of switcher.children) button.setAttribute('aria-pressed', String(Number(button.value) === size));
    const days = stats.timeline.slice(-size);
    metrics.replaceChildren(periodMetrics(stats.timeline, size));
    trend.replaceChildren(days.some(day => day.accepted + day.failed) ? timelineChart({timeline: days}) :
      panel(chartHeading('每日提交趋势', '近 ' + size + ' 天'), empty('这段时间暂无有效提交。')));
  }
  for (const size of REVIEW_PERIODS) {
    const button = action('近 ' + size + ' 天', () => select(size), 'period-option');
    button.value = size;
    switcher.append(button);
  }
  select(30);
  if (queue.load) details.addEventListener('toggle', function onOpen() {
    if (!details.open) return;
    details.removeEventListener('toggle', onOpen);
    void queue.load();
  });
  return details;
}

function mistakeSummary(stats, values, get) {
  const {totals} = stats;
  const rate = totals.mistakes ? Math.round(totals.corrected / totals.mistakes * 100) : 0;
  const topics = stats.knowledgePoints.filter(item => item.open > 0).sort((a, b) => b.open - a.open);
  const details = practiceDetails(stats, get);
  return element('div', {class: 'mistake-summary'},
    heading('智能错题本'),
    element('div', {class: 'review-card'},
      element('div', {class: 'review-metrics'}, mistakesOverview(stats, rate),
        totals.failures ? commonErrors(stats) : null, topics.length ? pendingTopics(topics) : null),
      reviewAdvice(totals, topics[0], values)),
    details);
}

function mistakeToolbar(values, knowledge, totals) {
  const states = element('nav', {'aria-label': '订正状态', class: 'review-tabs'});
  for (const [state, label, count] of [['', '全部', totals?.mistakes],
    ['OPEN', '待订正', totals?.open], ['CORRECTED', '已订正', totals?.corrected]]) {
    const tab = link(label, route('mistakes', {...values, state}));
    if (count != null && !values.verdict && !values.knowledgePointId) tab.append(element('span', {}, count));
    if ((values.state || '') === state) tab.setAttribute('aria-current', 'page');
    states.append(tab);
  }
  const controls = element('div', {class: 'review-selects'});
  for (const [name, label, options] of [
    ['verdict', '错误类型', MISTAKE_VERDICTS.map(id => [id, id + ' · ' + STATUS[id]])],
    ['knowledgePointId', '知识点', knowledge.map(({id, title}) => [id, title])]
  ]) {
    const select = element('select', {name, 'aria-label': label}, element('option', {value: ''}, '全部' + label),
      options.map(([value, title]) => element('option', {value}, title)));
    select.value = values[name] || '';
    select.addEventListener('change', () => { location.hash = route('mistakes', {...values, [name]: select.value}); });
    controls.append(select);
  }
  if (values.verdict || values.knowledgePointId) controls.append(link('重置', '#mistakes'));
  return element('div', {class: 'review-toolbar'}, states, controls);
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
  // Keep knowledge-point IDs and source labels intact on the server.
  const displayTopic = point => ({...point, title: point.title.replace(/^【演示】\s*/, '')});
  if (stats) stats.knowledgePoints = stats.knowledgePoints.map(displayTopic);
  const rows = data.items.map((item) => [
    [link(item.title, route('mistake/' + item.problemId)),
      element('span', {class: 'review-mobile-meta'},
        [`错误 ${item.failedCount} 次`, ...item.knowledgePoints.map(point => displayTopic(point).title)].join(' · '))],
    mistakeState(item.state), item.failedCount,
    element('div', {class: 'review-tags'}, item.knowledgePoints.map(point => badge(displayTopic(point).title))),
    formatDate(item.lastAttemptAt),
    link(item.state === 'OPEN' ? '去订正 →' : '查看详情', route('mistake/' + item.problemId))
  ]);
  return [stats ? mistakeSummary(stats, values, get) : heading('智能错题本'),
    element('section', {class: 'panel review-list', 'aria-label': '错题列表'},
      mistakeToolbar(values, knowledge.map(displayTopic), stats?.totals),
      rows.length ? table(['题目', '订正状态', '错误次数', '知识点', '最近判题', '操作'], rows)
        : empty(Object.keys(values).length ? '当前筛选暂无错题。' : '暂无历史错题。'),
      pagination(data, 'mistakes', values))];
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
  const history = table(['提交编号', '正式判题', '时间', 'AI 分析'], detail.attempts.map((item) => [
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
      link('查看提交详情 #' + submission.id, route('submission/' + submission.id))),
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
  const evidenceName = (ref) => ref === 'attempt' ? '本次提交的代码' : ref === 'problem' ? '题目描述与数据范围' : '公开样例 ' + ref.slice(7);
  const items = (list, renderItem) => element('ul', {class: 'analysis-list'},
    list.map((item) => element('li', {}, renderItem(item))));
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
  return element('div', {class: 'analysis-report'},
    element('section', {}, element('h3', {}, '可能原因与改进'),
      report.hypotheses.length ? items(report.hypotheses, (item) => [
        text(item.summary, 'hypothesis'), element('p', {}, element('strong', {}, '验证步骤'), '　' + item.verification),
        element('div', {class: 'row muted small'}, item.evidenceRefs.length ? '分析依据' : null, [...new Set(item.evidenceRefs)].map(ref => badge(evidenceName(ref))))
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
