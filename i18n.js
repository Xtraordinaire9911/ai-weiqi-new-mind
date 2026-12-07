// Interface language (中文 / English). The Chinese text in the code is the key; EN maps it to English.
// Placeholders {0} {1} ... are filled by I18N.t(key, a, b, ...). Library data (names, labels, notes) is translated
// from data/i18n_en.js (window.LIB_EN, built by tools/i18n_data.js) and the generated AI texts from the patterns in DATA_RX.
// Rule for English text: every Japanese loanword carries "(cn: 汉字 pinyin)" at its first occurrence in a string
// (tests/i18n.test.js checks it). The choice is stored in localStorage; the first visit follows the browser language.
(function (root) {
  'use strict';
  var KEY = 'weiqi.lang';
  var EN = {
    // page and left panel
    '定式库': 'Joseki (cn: 定式 dìngshì) Library',
    '搜索 夹/挂/三三…': 'Search: pincer / approach / 3-3 …',
    '全部老师': 'All teachers',
    '界面 v{0} · 数据 {1}': 'UI v{0} · data {1}',
    '旧缓存?': 'old cache?',
    '内容生成中: {0}/{1} 个定式已完成': 'Content in progress: {0}/{1} joseki (cn: 定式 dìngshì) done',
    '语言': 'Language',
    // control bar
    '回到开头 (Home)': 'Back to start (Home)',
    '后退5手 (PageUp / Shift+←)': 'Back 5 moves (PageUp / Shift+←)',
    '上一手 (←)': 'Previous move (←)',
    '下一手 (→)': 'Next move (→)',
    '前进5手,沿右侧列表选中的变化走 (PageDown / Shift+→)': 'Forward 5 moves along the variation selected on the right (PageDown / Shift+→)',
    '到终点 (End)': 'To the end (End)',
    '缩小:显示更多棋盘': 'Zoom out: show more of the board',
    '放大:靠近定式': 'Zoom in: closer to the joseki (cn: 定式 dìngshì)',
    '手数': 'Nums',
    'AI局部点': 'AI points',
    '演示征子': 'Ladders',
    '复制SGF': 'Copy SGF',
    '训练': 'Quiz',
    '按定式出题,用记忆曲线复习': 'Quiz on the joseki (cn: 定式 dìngshì), reviewed on a spaced repetition schedule',
    '显示整个棋盘': 'Show the whole board',
    '显示全盘': 'Full board',
    '变化(↑↓选,→进入)': 'Variations (↑↓ select, → enter)',
    // footer
    '代码': 'Code',
    '数据与文档': 'Data and docs',
    '讲解文字版权归各位讲解老师（陈林涛、胡耀宇）': 'The commentary text belongs to the teachers (Chen Lintao, Hu Yaoyu)',
    '署名与许可说明': 'Credits and licenses',
    '讲解老师': 'Teachers',
    // teacher credentials (first mention; sources are listed in README.md)
    // surroundings keywords and named areas (index.html KW / REG), zoom levels (nav_core.js)
    '征子': 'ladder', '厚势': 'thickness', '外势': 'outside influence', '厚': 'thick', '接应': 'support', '配合': 'coordination', '对角': 'opposite corner',
    '有子': 'stones present', '一路': 'first line', '二路': 'second line', '三路': 'third line', '上方': 'top', '下方': 'bottom', '左边': 'left side',
    '右边': 'right side', '右下': 'lower right', '右上': 'upper right', '左上': 'upper left', '劫材': 'ko threats',
    '聚焦': 'Focus', '扩大': 'Wider', '全盘': 'Full',
    '算力 ·': 'Compute ·',
    '讲解老师：': 'Teachers: ',
    // compute row
    '算力': 'Compute',
    '缓存': 'Cache',
    '本机': 'Local',
    '远程': 'Remote',
    '缓存=使用已生成的 AI 数据(默认,不联网)': 'Cache = use the AI data shipped with the app (default, offline)',
    '缓存(默认,不联网)': 'Cache (default, offline)',
    '本机引擎': 'Local engine',
    '远程 GPU': 'Remote GPU',
    '桥接地址 http://127.0.0.1:8787': 'Bridge address http://127.0.0.1:8787',
    'token(只存在本浏览器)': 'token (kept in this browser only)',
    '测试连接': 'Test connection',
    '分析当前局面': 'Analyse position',
    '无缓存时自动分析': 'Analyse automatically when no cached data',
    ' · 分析中…': ' · analysing…',
    ' · 未连接': ' · not connected',
    '默认使用已生成的 AI 数据,不联网。选"本机/远程"后可实时分析当前局面,或点击棋盘空点试下(需先启动 katago_bridge.py,见 remote/README.md)。': 'By default the app uses the AI data shipped with it and stays offline. Choose "Local" or "Remote" to analyse the current position live or to try moves on empty points (start katago_bridge.py first, see remote/README.md).',
    '已连接 · {0}ms · KataGo {1} · {2}': 'Connected · {0}ms · KataGo {1} · {2}',
    ' · 模拟数据(非真实AI)': ' · simulated data (not a real AI)',
    '未连接': 'Not connected',
    ' → 自动使用缓存数据': ' → using the cached data',
    '请先填写桥接地址': 'Enter the bridge address first',
    '请填写 token(启动 katago_bridge.py 时会打印)': 'Enter the token (katago_bridge.py prints it at start)',
    '连接中…': 'Connecting…',
    '服务端没有声明 winratesAs=BLACK,为避免视角错误已拒绝使用': 'The server did not declare winratesAs=BLACK; refused to avoid a perspective error',
    '响应没有声明黑方视角,已拒绝(避免视角错误)': 'The response did not declare Black perspective; refused (avoids a perspective error)',
    '响应里没有候选点': 'The response has no candidate moves',
    '实时分析失败,已显示缓存数据:': 'Live analysis failed, showing cached data: ',
    '实时分析({0}{1}) · {2}次 · {3}秒{4} · 只搜局部区域,颜色=行棋方': 'Live analysis ({0}{1}) · {2} visits · {3}s{4} · local search only, colour = side to move',
    ' · 模拟数据': ' · simulated data',
    ' · 搜索中…': ' · searching…',
    '该点在讲解区域之外,不做局部分析': 'This point lies outside the lesson area; no local analysis',
    '该点不能下(自杀)': 'Illegal move here (suicide)',
    '已取消': 'Cancelled',
    // board caption and hints
    '最优': 'best',
    '周边: ': 'Surroundings: ',
    '外围有子': 'stones outside',
    ' · 外围子{0}': ' · {0} outside stones',
    '视野外: ': 'Outside the view: ',
    '视野外区域: ': 'Areas outside the view: ',
    '演示征子: {0}处 · 粉色半透明子=被征方逃跑路线(带序号),淡色子=追方叫吃': 'Ladder demo: {0} · translucent pink stones = escape path of the chased side (numbered), pale stones = the chaser\'s ataris',
    '半透明棋子=AI候选(颜色=该方行棋) · 圈色/数字=比局部最优差几目(绿≥-0.3) · 蓝虚线圈+序号=老师在视频里走的变化(对应右侧列表) · 悬停看AI变化(只显示该线),点击固定 · 悬停蓝圈=预览老师该分支的后续(序号从1起, 紫色 n-a 圈=进入后才出现的下一层)': 'Translucent stones = AI candidates (colour = side to move) · ring colour / number = points lost against the local best (green ≥ -0.3) · blue dashed ring + number = the teacher\'s variation in the video (matches the list on the right) · hover to see the AI line, click to pin · hover a blue ring = preview the teacher\'s branch (numbered from 1, purple n-a rings = the next level, shown after entering)',
    '本变化后续有{0}处征子,点击在棋盘上演示(粉色=被征方逃跑路线)': '{0} ladder(s) ahead in this line; click to show them on the board (pink = escape path)',
    '正在读取本组的征子…': 'Reading the ladders of this group…',
    '本变化后续没有征子': 'No ladder ahead in this line',
    '征子({0}处,按"演示征子"在棋盘上显示)': 'Ladders ({0}; press "Ladders" to show them on the board)',
    'AI局部评估': 'AI local evaluation',
    '本分组的 AI 分析正在用修正后的方法重新生成(旧结果因分数视角错误已撤下),完成后这里会显示候选点与老师着法的目数对比。': 'The AI analysis of this group is being regenerated with the corrected method (the old results were withdrawn because of a score perspective error). When it is done, this card compares the candidates with the teacher\'s moves in points.',
    '脱先/他处': 'play elsewhere',
    '起手局面': 'Start position',
    '起手 ': 'start ',
    '  AI最优': '  AI best',
    '  AI {0}目': '  AI {0} pts',
    '第{0}手': 'move {0}',
    '{0}个后续': '{0} next moves',
    '终点': 'end',
    '视频': 'video',
    '{0}手': '{0} moves',
    // hover tooltips
    '分支 ': 'Branch ',
    ' · 老师走的着法 ': ' · teacher\'s move ',
    'AI(只搜局部): ': 'AI (local search only): ',
    '局部最优': 'local best',
    '比局部最优差 {0} 目': '{0} points worse than the local best',
    '比最优差 {0} 目': '{0} points worse than the best',
    '(老师走的着法,已单独评估)': ' (the teacher\'s move, evaluated separately)',
    ' · 局部先验 {0}%': ' · local prior {0}%',
    ' · 搜索{0}次': ' · {0} visits',
    '后续: {0}手(含此手), ': 'Line: {0} moves (including this one), ',
    '下一分叉: 有{0}个分支': 'next fork: {0} branches',
    '之后没有后续(终点)': 'nothing follows (end)',
    '之后是新的摆放,不再预览': 'a new set-up follows, preview stops',
    '链过长,已截断': 'line too long, cut',
    '含{0}{1}{2}(未画出,仍计入手数)': 'includes {0}{1}{2} (not drawn, still counted)',
    '区域外着法{0}手': '{0} moves outside the area',
    '、': ', ',
    '虚着{0}手': '{0} passes',
    '链内提子: 提掉原有{0}子': 'Captures in the line: {0} existing stones captured',
    ',预览子被提{0}子(不显示)': ', {0} preview stones captured (hidden)',
    '下一层分叉: ': 'Next level forks: ',
    '(都在区域外/被占点,未画)': '(all outside the area or on occupied points, not drawn)',
    '这些是进入该分支后才可点的下一层, 现在不可点, 点进该分支才能选': 'These belong to the next level; enter the branch to pick one',
    '(另有{0}个在区域外/被占点,未画)': ' ({0} more outside the area or on occupied points, not drawn)',
    '(只搜局部,不显示全盘胜率)': '(local search only, no whole board win rate)',
    '老师走的着法,已单独评估': 'the teacher\'s move, evaluated separately',
    'AI局部先验 {0}%': 'AI local prior {0}%',
    '变化: ': 'Line: ',
    '变化内提子: 提掉原有{0}子': 'Captures in the line: {0} existing stones captured',
    ',变化中被提{0}子(不显示)': ', {0} line stones captured (hidden)',
    // mobile layout
    '变化': 'Lines',
    '跳到变化列表': 'Jump to the variation list',
    '更多': 'More',
    '定式目录': 'Joseki (cn: 定式 dìngshì) list',
    '变化(点一下进入)': 'Variations (tap to enter)',
    '半透明棋子=AI候选(颜色=该方行棋) · 圈色/数字=比局部最优差几目(绿≥-0.3) · 蓝虚线圈+序号=老师在视频里走的变化(对应变化列表),点一下进入 · 长按AI候选点看变化(只显示该线,松手消失),点一下固定,再点取消 · 长按蓝圈=预览老师该分支的后续(序号从1起, 紫色 n-a 圈=进入后才出现的下一层)': 'Translucent stones = AI candidates (colour = side to move) · ring colour / number = points lost against the local best (green ≥ -0.3) · blue dashed ring + number = the teacher\'s variation in the video (matches the variation list), tap to enter · press and hold an AI candidate to see its line (until you let go), tap to pin, tap again to unpin · press and hold a blue ring = preview the teacher\'s branch (numbered from 1, purple n-a rings = the next level, shown after entering)',
    '关闭': 'Close',
    '棋谱控制': 'Game record controls',
    '已标记这一点,再点一次同一位置确认落子;点别处可改选': 'Point marked. Tap it again to play there, or tap elsewhere to choose another point',
    '手机无法连接电脑上的 127.0.0.1 KataGo:在手机上,127.0.0.1 指的是手机自己。': 'A phone cannot reach KataGo at 127.0.0.1 on a computer: on the phone, 127.0.0.1 is the phone itself.',
    ' 当前页面通过 https 打开,浏览器会拦截 http 开头的桥接地址(混合内容),请使用 https 的远程 GPU 桥接地址;本机引擎只能在电脑上用本地版页面。': ' This page is opened over https, so the browser blocks http bridge addresses (mixed content). Use an https remote GPU bridge; the local engine works only with the local page on a computer.',
    ' 想在手机上用算力,请填局域网内电脑的地址或 https 的远程 GPU 桥接地址;推荐保持默认的「缓存」,不联网。': ' To use compute on the phone, enter the LAN address of a computer or an https remote GPU bridge; keeping the default "Cache" (offline) is recommended.',
    '有新版本,点这里更新': 'New version available, tap to update',
    '正在更新…': 'Updating…'
  };
  // Headings of the 【...】 sections in the data comments
  var HEADS = {
    '要点与考量': 'Key points', '本组起手': 'Start positions of this group', '周边子力影响': 'Influence of nearby stones',
    '起手局面': 'Start position', 'AI局部评估': 'AI local evaluation', '老师讲解': 'Teacher\'s commentary', '核心结论': 'Conclusion',
    '变化取舍与周边子力影响': 'Choice of variation and nearby stones', '避雷/注意点': 'Pitfalls to avoid', '本手讲解': 'Move explanation', '着法': 'Move', '本手': 'Solid move', '说明': 'Note'
  };
  // Generated texts in the data (AI evaluation, start position lists): translated by pattern, the coordinates stay as they are.
  var DATA_RX = [
    [/黑先。只在本定式涉及的区域内搜索,不看全盘胜率;数字=比局部最优差几目\(0最优,越负越差\)。/g, 'Black to play. Search only in the area of this joseki (cn: 定式 dìngshì), no whole board win rate; number = points lost against the local best (0 best, more negative is worse). '],
    [/白先。只在本定式涉及的区域内搜索,不看全盘胜率;数字=比局部最优差几目\(0最优,越负越差\)。/g, 'White to play. Search only in the area of this joseki (cn: 定式 dìngshì), no whole board win rate; number = points lost against the local best (0 best, more negative is worse). '],
    // longer phrases first, the single words after them
    [/:就是AI局部最优/g, ': this is the AI local best'], [/:比局部最优差(-?[\d.]+)目/g, ': $1 points worse than the local best'],
    [/这是([黑白])棋的着法,这里按([黑白])先分析,?/g, function (m, a, b) { return 'this is a ' + (a === '黑' ? 'Black' : 'White') + ' move, the analysis is for ' + (b === '黑' ? 'Black' : 'White') + ' to play, '; }],
    [/局部最优/g, 'local best '], [/候选: /g, 'candidates: '], [/最优变化 /g, 'best line '], [/最优\//g, 'best/'], [/最优/g, 'best'], [/先验/g, 'prior '],
    [/\(老师走的\)/g, ' (teacher\'s move)'], [/视频变化/g, 'video line '],
    [/([+-]?[\d.]+)目/g, '$1 pts'], [/未评估/g, 'not evaluated'], [/区域外着法/g, 'move outside the area'],
    [/讲解文字已省略,点时间链接看视频/g, 'commentary text left out, follow the time link to watch the video'],
    [/黑([A-T]\d+)/g, 'B $1'], [/白([A-T]\d+)/g, 'W $1'], [/;/g, '; ']
  ];

  // Ladder descriptions from ladder_core.js (LD.describe), translated by pattern so the reader stays language free.
  var LD_RX = [
    [/^引征 ([A-T]\d+):/, 'Ladder breaker $1: '], [/^征子关系 ([A-T]\d+):/, 'Ladder relation $1: '],
    [/([黑白])征([黑白])\(([A-T]\d+)起,(\d+)手\):/, function (m, a, b, p, n) { return (a === '黑' ? 'Black' : 'White') + ' ladders ' + (b === '黑' ? 'Black' : 'White') + ' (from ' + p + ', ' + n + ' moves): '; }],
    [/一路追到边上被提,征子成立,([黑白])有利/, function (m, a) { return 'chased to the edge and captured, the ladder works, good for ' + (a === '黑' ? 'Black' : 'White'); }],
    [/被提,征子成立,([黑白])有利/, function (m, a) { return 'captured, the ladder works, good for ' + (a === '黑' ? 'Black' : 'White'); }],
    [/遇到([黑白])方接应子 ([A-T]\d+),征子不成立,([黑白])不利/, function (m, a, p, c) { return 'meets the ' + (a === '黑' ? 'Black' : 'White') + ' ladder breaker ' + p + ', the ladder fails, bad for ' + (c === '黑' ? 'Black' : 'White'); }]
  ];
  // Teacher credentials, shown at the first mention of the teachers in every layout (Chinese first, then English, in both languages).
  // Facts and sources: README.md, section 讲解老师 / Teachers. Self reported facts are marked as such.
  var TEACHERS = {
    zhShort: '讲解老师：陈林涛（业余7段）· 胡耀宇（职业八段，理光杯冠军）',
    enShort: 'Teachers: Chen Lintao (amateur 7-dan) · Hu Yaoyu (professional 8-dan, Ricoh Cup winner)',
    zh: '陈林涛：业余7段（自述，2025年升段），国家一级运动员（自述），2023年传统体育国际交流大赛围棋公开组男子个人冠军。胡耀宇：中国职业八段，理光杯冠军（2007）、新人王战冠军（1999）、CCTV杯冠军（2001），LG杯世界棋王战亚军（2007）。',
    en: 'Chen Lintao: amateur 7-dan (self reported, promoted 2025), national first-class athlete (self reported), men’s individual Go champion of the 2023 International Traditional Sports Exchange Competition. Hu Yaoyu: Chinese professional 8-dan, winner of the Ricoh Cup (2007), Xinren Wang (1999) and CCTV Cup (2001), runner-up of the LG Cup (2007).'
  };
  function detect(store) {
    var v = null; try { v = store && store.getItem(KEY); } catch (e) {}
    if (v === 'zh' || v === 'en') return v;
    var nl = (root.navigator && (root.navigator.languages && root.navigator.languages[0] || root.navigator.language)) || 'zh';
    return /^zh/i.test(nl) ? 'zh' : 'en';
  }
  var store = null; try { store = root.localStorage; } catch (e) {}
  var I = {
    EN: EN, HEADS: HEADS, KEY: KEY, detect: detect,
    lang: detect(store),
    en: function () { return I.lang === 'en'; },
    // UI string: key is the Chinese text; unknown keys fall back to the key itself
    t: function (zh) {
      var s = I.lang === 'en' && Object.prototype.hasOwnProperty.call(EN, zh) ? EN[zh] : zh, a = arguments;
      return s.replace(/\{(\d)\}/g, function (m, i) { var v = a[+i + 1]; return v === undefined ? '' : String(v); });
    },
    // library data: exact lookup in window.LIB_EN, then the generated text patterns
    d: function (zh) {
      if (I.lang !== 'en' || zh == null) return zh;
      var m = root.LIB_EN, k = String(zh).trim();
      if (m && Object.prototype.hasOwnProperty.call(m, k)) return m[k];
      var s = String(zh); DATA_RX.forEach(function (r) { s = s.replace(r[0], r[1]); }); return s;
    },
    TEACHERS: TEACHERS,
    add: function (m) { for (var k in m) if (Object.prototype.hasOwnProperty.call(m, k)) EN[k] = m[k]; },
    ld: function (s) { if (I.lang !== 'en') return s; LD_RX.forEach(function (r) { s = s.replace(r[0], r[1]); }); return s; },
    head: function (h) { return I.lang === 'en' && HEADS[h] ? HEADS[h] : h; },
    set: function (l) { if (l !== 'zh' && l !== 'en') return; try { store && store.setItem(KEY, l); } catch (e) {} I.lang = l; },
    // Static markup: translate text nodes and title/placeholder/aria-label attributes whose Chinese text is a key.
    apply: function (el) {
      if (I.lang !== 'en' || !el) return;
      var w = root.document.createTreeWalker(el, 4), n, list = [];
      while ((n = w.nextNode())) list.push(n);
      list.forEach(function (t) { var k = t.nodeValue.trim(); if (k && EN[k]) t.nodeValue = t.nodeValue.replace(k, EN[k]); });
      el.querySelectorAll('[title],[placeholder],[aria-label]').forEach(function (e) {
        ['title', 'placeholder', 'aria-label'].forEach(function (a) { var v = e.getAttribute(a); if (v && EN[v]) e.setAttribute(a, EN[v]); });
      });
      root.document.documentElement.lang = 'en';
    },
    // The 中文 / English switch; a change reloads the page so every panel is drawn in the new language. The viewer keeps the group and move in the URL hash, so the reload lands on the same position.
    switcher: function () {
      var d = root.document.createElement('div'); d.className = 'lang'; d.setAttribute('role', 'group'); d.setAttribute('aria-label', 'Language / 语言');
      [['zh', '中文'], ['en', 'English']].forEach(function (p) {
        var b = root.document.createElement('button'); b.type = 'button'; b.textContent = p[1]; b.dataset.lang = p[0];
        b.setAttribute('aria-pressed', String(I.lang === p[0])); if (I.lang === p[0]) b.className = 'on';
        b.onclick = function () { if (I.lang === p[0]) return; I.set(p[0]); root.location.reload(); };
        d.appendChild(b);
      });
      return d;
    }
  };
  root.I18N = I;
  if (typeof module !== 'undefined') module.exports = I;
})(typeof window !== 'undefined' ? window : globalThis);
