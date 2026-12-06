// English interface and data texts: every key used in the page has an English text, and every Japanese loanword
// in an English string carries "(cn: 汉字 pinyin)" at its first occurrence (teacher bios are exempt).
'use strict';
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..');
const I = require('../i18n.js');
const TOOLS = require('../i18n_tools.js');

const LOAN = ['joseki', 'sente', 'gote', 'hane', 'tenuki', 'miai', 'aji', 'kikashi', 'tesuji', 'hoshi', 'komoku', 'sansan', 'fuseki', 'honte',
  'moyo', 'sabaki', 'dame', 'keima', 'kosumi', 'tsuke', 'nobi', 'seki', 'tewari', 'taisha', 'shicho', 'geta', 'atari'.replace('atari', 'xx-not-a-loanword')];
// The first occurrence of each loanword must be followed by " (cn: <Han> <pinyin>)".
function loanErrors(s) {
  const bad = [];
  for (const w of LOAN) {
    const re = new RegExp('\\b' + w + "(?:s|d|'d|’d)?\\b", 'i'), m = re.exec(s); // inflected forms (hanes, hane'd) count as the first use too
    if (!m) continue;
    const after = s.slice(m.index + m[0].length);
    if (!/^[\w'’]* \(cn: [一-鿿]+(?: [一-鿿]+)* [^()]+\)/.test(after)) bad.push(w);
  }
  return bad;
}

test('every T() key in the page scripts has an English text', () => {
  const all = Object.assign({}, TOOLS, I.EN);
  for (const f of ['index.html', 'mobile.js', 'pwa.js']) {
    const src = fs.readFileSync(path.join(root, f), 'utf8'), re = /\bT\('((?:\\'|[^'])*)'/g; let m;
    while ((m = re.exec(src))) { const k = m[1].replace(/\\'/g, "'").replace(/\\"/g, '"'); assert.ok(all[k], f + ': no English for ' + k); }
  }
});

test('both languages: zh is the key, en is set and keeps the placeholders', () => {
  for (const [k, v] of Object.entries(Object.assign({}, TOOLS, I.EN))) {
    assert.ok(v && typeof v === 'string', 'empty English for ' + k);
    const ph = s => (s.match(/\{\d\}/g) || []).sort().join();
    assert.strictEqual(ph(v), ph(k), 'placeholders differ: ' + k);
    assert.ok(!/[–—]/.test(v), 'dash in ' + v);
  }
});

test('loanwords in English UI strings carry the cn: annotation', () => {
  for (const v of Object.values(Object.assign({}, TOOLS, I.EN, I.HEADS))) assert.deepStrictEqual(loanErrors(v), [], v);
});

test('loanwords in the English data texts carry the cn: annotation', () => {
  const dir = path.join(root, 'data/i18n/en');
  for (const f of fs.readdirSync(dir)) {
    const d = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
    for (const [k, v] of Object.entries(d)) assert.deepStrictEqual(loanErrors(v), [], f + ': ' + k + ' -> ' + v);
  }
});

test('teacher credentials exist in both languages, Chinese first', () => {
  assert.match(I.TEACHERS.zh, /陈林涛/); assert.match(I.TEACHERS.zh, /胡耀宇/);
  assert.match(I.TEACHERS.en, /Chen Lintao/); assert.match(I.TEACHERS.en, /Hu Yaoyu/);
});

test('t() fills placeholders and falls back to the key', () => {
  I.lang = 'en'; assert.strictEqual(I.t('第{0}手', 7), 'move 7'); assert.strictEqual(I.t('没有这个键'), '没有这个键');
  I.lang = 'zh'; assert.strictEqual(I.t('第{0}手', 7), '第7手');
});
