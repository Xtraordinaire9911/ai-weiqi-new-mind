'use strict';
// i18n_tools.js: the English texts of the KataGo panel and the quiz cover every T('...') call of their modules, and without a page the modules stay Chinese.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const root = path.join(__dirname, '..');
const DICT = require('../i18n_tools.js');
const C = require('../engine_core.js');
const QC = require('../quiz_core.js');
const FILES = ['engine_core.js', 'engine_panel.js', 'quiz.js', 'quiz_core.js'];
const src = f => fs.readFileSync(path.join(root, f), 'utf8');

// the keys: T('Chinese text', ...) calls in the code, plus the constants that are looked up through T(variable) where they are shown
function usedKeys() {
  const keys = new Set();
  for (const f of FILES) for (const m of src(f).matchAll(/\bT\('((?:[^'\\]|\\.)*)'/g)) keys.add(m[1].replace(/\\'/g, "'").replace(/\\\\/g, '\\'));
  C.CAPS.forEach(c => keys.add(c.label));
  QC.SYM_NAMES.forEach(n => keys.add(n));
  for (const m of src('engine_net.js').matchAll(/'(\/[a-z]+)': '([^']+)'/g)) keys.add(m[2]); // PURPOSE
  ['已取消', '超时', '失败', '缓存', '本机', '远程'].forEach(k => keys.add(k)); // log statuses and MODES (panel)
  const q = src('quiz.js');
  for (const name of ['BUCKET_NAME', 'BUCKET_HINT']) {
    const body = new RegExp('const ' + name + ' = \\{([^}]*)\\}').exec(q)[1];
    for (const m of body.matchAll(/:\s*'([^']*)'/g)) if (m[1]) keys.add(m[1]);
  }
  return keys;
}

test('every key of the code has an English text, and the dictionary has no dead entries', () => {
  const used = usedKeys();
  assert.ok(used.size > 200, 'found the keys: ' + used.size);
  const missing = [...used].filter(k => !Object.prototype.hasOwnProperty.call(DICT, k));
  assert.deepEqual(missing, [], 'no English text for these keys');
  const dead = Object.keys(DICT).filter(k => !used.has(k));
  assert.deepEqual(dead, [], 'entries that no code uses');
});

test('English texts keep the placeholders, have no dashes, and mark every Japanese loanword with (cn: ...)', () => {
  const LOAN = /\b(joseki|sente|gote|hane|tenuki|miai|aji|kikashi|tesuji|atari|nobi|kosumi|tsuke|seki|komi|fuseki|geta|shicho|sabaki|keima|nozoki|warikomi|kakari|dame|yose)\b/gi;
  for (const [k, v] of Object.entries(DICT)) {
    assert.equal((v.match(/\{\d\}/g) || []).sort().join(), (k.match(/\{\d\}/g) || []).sort().join(), 'placeholders of ' + k);
    assert.ok(!/[–—]/.test(v), 'dash in ' + v);
    assert.ok(!/[一-鿿]/.test(v.replace(/\(cn: [^)]*\)/g, '')), 'Chinese outside (cn: ...) in ' + v);
    for (const m of v.matchAll(LOAN)) assert.ok(v.slice(m.index + m[0].length).startsWith(' (cn: '), 'loanword without (cn: ...) in ' + v);
  }
});

test('without a page the modules answer in Chinese, and the abort message stays the exact word the viewer compares', () => {
  assert.equal(typeof window, 'undefined');
  assert.equal(C.mapError({ kind: 'http', status: 401 }).text, 'token 不对');
  assert.equal(C.effectiveCap('max', null).note, '直到停止(桥的上限:20000 次或 900 秒)');
  assert.equal(C.netError({ kind: 'abort' }).message, '已取消');
  assert.match(C.validateEndpoint('x').error, /地址格式不对/);
  assert.equal(QC.importProgress('not json').error, '不是有效的 JSON 文件');
});

test('with I18N in English the same calls answer in English, but the abort message is still 已取消', () => {
  const t = (zh, ...a) => zh.replace(/\{(\d)\}/g, (m, i) => (a[+i] === undefined ? '' : a[+i]));
  global.window = { I18N: { t: (zh, ...a) => t(Object.prototype.hasOwnProperty.call(DICT, zh) ? DICT[zh] : zh, ...a) } };
  try {
    assert.equal(C.mapError({ kind: 'http', status: 401 }).text, 'Wrong token');
    assert.equal(C.mapError({ kind: 'http', status: 403, page: { origin: 'http://h:1' } }).fix, 'Start the bridge with --allow-origin http://h:1');
    assert.equal(C.effectiveCap('max', null).note, 'Until stopped (bridge limit: 20000 visits or 900 s)');
    assert.equal(C.fmtLoss(0), 'best');
    assert.equal(C.netError({ kind: 'abort' }).message, '已取消');
    assert.equal(C.netError({ kind: 'abort' }).text, 'Cancelled');
    assert.equal(C.netError({ kind: 'http', status: 401 }).message, 'Wrong token → Copy the token that the bridge printed at start again');
    assert.equal(QC.importProgress(JSON.stringify({ app: 'josekiapp-quiz', v: 9, data: {} })).error, 'Unsupported progress file version: 9');
  } finally { delete global.window; }
});
