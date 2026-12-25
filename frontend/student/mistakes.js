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
  return element('section', {}, chartHeading('错误分布'), bar, labels);
}

function pendingTopics(topics) {
  const top = topics.slice(0, 3);
  return element('section', {}, chartHeading('待订正知识点'),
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
  return element('header', {class: 'chart-heading'}, element('h2', {}, title), note ? element('span', {}, note) : null);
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
        const date = formatDate(item.lastAttemptAt).split(/\s+/)[0];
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

// Keep knowledge-point IDs and source labels intact on the server.
function cleanTopicTitle(title) {
  return String(title || '').replace(/^【演示】\s*/, '');
}

function displayTopic(point) {
  return {...point, title: cleanTopicTitle(point.title)};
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
  const problemHref = route('problem/' + id, {assignment: mistake.assignmentId, back});
  const title = heading(mistake.title, null, '#mistakes', '返回错题本');
  title.append(element('div', {class: 'row meta'}, mistakeState(mistake.state),
    mistake.knowledgePoints.map(({title: name}) => badge(cleanTopicTitle(name))),
    link('查看题目', problemHref)));
  const selectedState = element('span');
  const history = table(['提交编号', '正式判题', '时间', 'AI 分析'], detail.attempts.map((item) => [
    MISTAKE_VERDICTS.includes(item.status)
      ? link('#' + item.id + (item.id === selectedFailureId ? ' · 当前' : ''), route(path, {attempt: item.id, page}))
      : link('#' + item.id, route('submission/' + item.id)),
    verdictBadge(item.status, true), formatDate(item.createdAt),
    item.status === 'AC' ? '—' : item.id === selectedFailureId ? selectedState : ANALYSIS_STATES[item.analysisState]
  ]));
  const report = element('div', {'aria-live': 'polite'}, text('正在读取分析状态…', 'empty'));
  // 分析绑定所选失败提交，异步加载报告，让学生可以先查看代码和提交历史。
  void mistakeAnalysis(report, selectedState, selectedFailureId, mistake, back, get, signal);
  const compare = wrong.code != null && correction?.code != null &&
    wrong.code.length + correction.code.length <= 30_000;
  const [before, after] = compare ? diffCodeLines(wrong.code, correction.code) : [];
  const correctionPanel = correction
    ? mistakeCode('订正代码', correction, after, back, link('重新提交', problemHref))
    : panel(element('h2', {}, '订正代码'),
      text('前往题目页面重新编写并提交代码，提交通过后会更新订正状态。', 'muted'),
      link('去提交代码', problemHref, 'button primary mistake-code-action'));
  return [title,
    element('div', {class: 'grid mistake-codes'}, mistakeCode('错误代码', wrong, before, back), correctionPanel),
    mistakeQuiz(wrong.status, mistake.knowledgePoints),
    panel(element('details', {}, element('summary', {}, '历史提交'), history, pagination(detail, path, {attempt}))),
    element('section', {class: 'panel ai-panel'}, element('h2', {}, '✦ AI 错误分析'), text('AI 分析仅供复盘参考，正式判题结果以提交记录为准。', 'analysis-note'), report)];
}

// 每行依次为题干、正确项、两个干扰项、解析。展示时打乱选项，判分仍使用原始索引。
const verdictQuestions = {
  WA: [
    ['求非空数组最大值，初值为 0。哪组数据会出错？', '[-4, -2]', '[0, -1]', '[3, 2]', '全负数组的最大值小于 0，应以首元素初始化。'],
    ['题目要求统计不小于 60 的分数，代码写成 > 60。哪个输入能暴露错误？', '60', '59', '61', '不小于包含等号，临界值恰好能区分两种条件。'],
    ['两数均可达 10⁹，乘积最大需要哪种整数类型？', '有符号 64 位', '有符号 32 位', '无符号 32 位', '10¹⁸ 超过 32 位范围，乘法前就要扩展类型。']
  ],
  TLE: [
    ['n 翻倍时，平方级算法的主要运算量约变为几倍？', '4 倍', '2 倍', '8 倍', '(2n)² = 4n²。'],
    ['静态数组需要大量区间求和，怎样做到每次 O(1)？', '预处理前缀和', '逐项累加', '先排序再逐项求和', '两个前缀和相减即可得到区间和。'],
    ['闭区间二分中，若 l = 3、r = 4，向下取整后令 l = mid 会怎样？', '区间可能不再缩小', '区间变为空', '左端变为 4', 'mid 仍为 3，排除中点时应更新为 mid + 1。']
  ],
  MLE: [
    ['一千万个 4 字节整数的原始数据约占多少空间？', '40 MB', '4 MB', '400 MB', '元素个数乘以每个元素的字节数得到 4000 万字节。'],
    ['只依赖上一行且只求最终值的动态规划，怎样节省空间？', '交替使用两行', '保存所有历史行', '复制整张表', '当前行算完后，更早的行就可以复用。'],
    ['顶点很多、边很少的图通常怎样存储更省空间？', '邻接表', '邻接矩阵', '全点对距离矩阵', '邻接表的空间随顶点数和边数线性增长。']
  ],
  RE: [
    ['从 0 编号的长度为 5 的数组，哪个下标越界？', '5', '4', '0', '合法范围是 0 到 4。'],
    ['计算整数 a % b 前必须排除哪种情况？', 'b 为 0', 'a 为 0 且 b 为 1', 'b 为 1', '除数为零时取余没有定义。'],
    ['递归深度持续增加且无法到达出口，最可能出现什么问题？', '调用栈溢出', '编译失败', '输入自动截断', '未返回的递归调用通常持续消耗栈空间。']
  ],
  CE: [
    ['编译器同时报告多处语法错误，通常先检查哪里？', '第一处报错及其前一行', '最大测试数据', '程序运行时间', '缺少一个括号就可能引发后续多条报错。'],
    ['编译器提示变量未声明，先检查什么？', '拼写和作用域', '数组长度', '输出精度', '变量名必须在使用位置可见。'],
    ['本地编译通过，平台提示不支持某语法，先核对什么？', '提交语言和编译标准', '样例结果', '内存限制', '不同编译标准支持的语法可能不同。']
  ]
};

const topicQuestions = [
  [/前缀和/, 'S[i] 为前 i 项之和，从 1 编号的闭区间 [l,r] 的和为？', 'S[r] − S[l−1]', 'S[r] − S[l]', 'S[r−1] − S[l]', '只需减去第 l 项之前的部分。'],
  [/二分/, '在升序数组找第一个 ≥ x 的位置，若中点值 < x，可排除哪部分？', '中点及左侧', '仅中点右侧', '中点及右侧', '左侧所有值也都小于 x。'],
  [/递归|分治/, '递归计算非负整数阶乘，0! 应返回什么？', '1', '0', '继续递归到 −1', '0! = 1 是阶乘递推的边界。'],
  [/栈|深度优先/, '空栈依次压入 2、5、7，先弹出哪个？', '7', '2', '5', '栈遵循后进先出。'],
  [/队列|广度优先/, '普通队列依次加入 2、5、7，先取出哪个？', '2', '5', '7', '普通队列遵循先进先出。'],
  [/背包|动态规划/, '一维 0/1 背包按物品外层循环时，容量通常如何枚举？', '从大到小', '从小到大', '只枚举最大容量', '倒序确保读到上一轮状态，避免重复选同一件物品。'],
  [/哈希|计数/, '频次表初始为空，依次记录 a、b、a 后，a 的频次为？', '2', '1', '3', '同一个键每出现一次就增加一次计数。'],
  [/遍历|循环|枚举/, '从 i = 0 开始，每次加 2，条件为 i < 7，循环执行几次？', '4', '3', '7', '进入循环时 i 依次为 0、2、4、6。']
];

function mistakeQuiz(status, points) {
  const questions = [...verdictQuestions[status]];
  const topic = topicQuestions.find(([pattern]) => points.some(p => pattern.test(p.title)));
  if (topic) questions[2] = topic.slice(1);
  const form = element('form', {class: 'mistake-quiz'});
  const result = element('div', {class: 'quiz-summary', role: 'status', hidden: ''});
  const submit = element('button', {type: 'submit', class: 'button primary'}, '提交答案');
  function reset() {
    result.replaceChildren();
    result.className = 'quiz-summary';
    result.hidden = true;
    form.replaceChildren(...questions.map(([prompt, ...options], i) => {
      const order = [0, 1, 2];
      for (let j = 2; j > 0; j--) {
        const k = Math.floor(Math.random() * (j + 1));
        [order[j], order[k]] = [order[k], order[j]];
      }
      return element('div', {class: 'quiz-item'},
        element('fieldset', {}, element('legend', {}, (i + 1) + '. ' + prompt),
          order.map(index => element('label', {class: 'quiz-option', 'data-option': String(index)},
            element('input', {type: 'radio', required: '', name: 'q' + i, value: index}),
            element('span', {class: 'quiz-option-text'}, options[index])))));
    }), result, submit);
  }
  form.onsubmit = event => {
    event.preventDefault();
    const answers = new FormData(form);
    let score = 0;
    form.querySelectorAll('.quiz-item').forEach((item, i) => {
      const field = item.querySelector('fieldset');
      const chosen = answers.get('q' + i);
      const correct = chosen === '0';
      if (correct) score++;
      field.disabled = true;
      item.classList.add(correct ? 'is-correct' : 'is-wrong');
      field.querySelectorAll('.quiz-option').forEach(opt => {
        const idx = opt.dataset.option;
        if (idx === '0') {
          opt.classList.add('option-correct');
          opt.append(element('span', {class: 'option-tag correct'}, correct ? '✓' : '✓ 正确'));
        } else if (idx === chosen) {
          opt.classList.add('option-wrong');
          opt.append(element('span', {class: 'option-tag wrong'}, '×'));
        }
      });
      const feedback = element('p', {class: 'quiz-feedback ' + (correct ? 'correct' : 'wrong')},
        element('strong', {class: 'quiz-feedback-badge'}, correct ? '✓ 答对了' : '× 答错了'),
        correct ? null : element('span', {class: 'quiz-feedback-answer'}, '正确答案「' + questions[i][1] + '」· '),
        element('span', {class: 'quiz-feedback-text'}, questions[i][4]));
      item.append(feedback);
    });
    const passed = score === questions.length;
    result.className = 'quiz-summary ' + (passed ? 'pass' : 'fail');
    result.replaceChildren(
      element('strong', {}, (passed ? '✓ ' : '') + score + ' / ' + questions.length),
      element('span', {}, passed ? '本次自测全对通过，试试独立重写原题。' : '请查看上方红框解析，复习后再试。'));
    result.hidden = false;
    submit.replaceWith(action('重新自测', reset, 'button'));
  };
  reset();
  return panel(element('h2', {}, '错题自测 · ' + status),
    text('共 3 道单选题，全对即通过。自测不改变订正状态。', 'muted'), form);
}

function mistakeCode(title, submission, diff, back = null, extraAction = null) {
  let block = null;
  if (submission) {
    if (diff) {
      const diffEl = codeDiffBlock(diff, submission.language);
      diffEl.dataset.rawCode = submission.code || '';
      block = codeWithCopy(diffEl);
    } else {
      block = codeWithCopy(codeBlock(submission.code || '', submission.language));
    }
  }
  return panel(element('h2', {}, title), submission
    ? element('div', {}, element('div', {class: 'row meta'}, verdictBadge(submission.status, true),
      link('查看提交详情 #' + submission.id, route('submission/' + submission.id, back ? {back} : {})), extraAction),
      block)
    : empty('此错误提交之后暂无 AC 记录。'));
}

async function mistakeAnalysis(container, selectedState, id, mistake, back, get, signal) {
  const path = '/me/submissions/' + id + '/analysis';
  const status = new Set(['QUEUED', 'RUNNING']);
  async function run(request = false) {
    container.replaceChildren(text(request ? '正在提交分析请求…' : '正在读取分析状态…', 'empty'));
    try {
      // 只有主动发起分析才用 POST。首次打开和后续轮询都用 GET，离开页面时停止轮询。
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
      const hasQuotaInfo = typeof data.remainingCalls === 'number' && typeof data.callLimit === 'number';
      const quotaExhausted = hasQuotaInfo && data.remainingCalls <= 0;
      const quotaNote = hasQuotaInfo
        ? text(`个人 AI 错题分析剩余额度：${data.remainingCalls} / ${data.callLimit} 次`, 'muted small')
        : null;
      if (data.state === 'READY') {
        container.replaceChildren(renderMistakeReport(data, mistake, back),
          quotaNote,
          data.available && !quotaExhausted ? action('分析当前记录', () => void run(true)) : '');
      } else if (!data.available) {
        container.replaceChildren(empty('AI 服务暂不可用。错题、订正和判题记录可照常查看。'));
      } else if (data.state === 'UNAVAILABLE') {
        const errors = {
          BUDGET_EXHAUSTED: '你的个人 AI 错题分析额度已用完。',
          HTTP_402: 'AI 服务余额不足。',
          HTTP_429: 'AI 服务请求过多，请稍后再试。',
          TIMEOUT: 'AI 分析超时。',
          SCHEMA_REJECTED: 'AI 报告未通过格式或引用校验。',
          INPUT_CHANGED: '判题资料已更新，可以重新分析。',
          INPUT_REJECTED: '当前资料超出分析范围或含疑似敏感信息。'
        };
        const canRetry = !quotaExhausted && (data.failureCode !== 'BUDGET_EXHAUSTED' || (hasQuotaInfo && data.remainingCalls > 0));
        const message = (data.failureCode === 'BUDGET_EXHAUSTED' && canRetry)
          ? '此前因额度不足未完成分析，当前已有可用个人额度，可重新分析。'
          : (errors[data.failureCode] || '分析暂未完成，请稍后重试。');
        container.replaceChildren(text(message, 'notice error'), quotaNote,
          canRetry ? button('重试分析') : '');
      } else {
        container.replaceChildren(
          text(quotaExhausted ? '你的个人 AI 错题分析额度已用完。' : '按需复盘这次错误提交及其同题记录。', 'muted'),
          quotaNote,
          quotaExhausted ? '' : button('AI 分析'));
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
