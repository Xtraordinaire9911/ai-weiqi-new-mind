'use strict';
// Static guards for the phone entry to the left panel (tools/check_phone.py walks through it in a real browser), plus the history logic of the drawer.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const root = path.join(__dirname, '..');
const read = f => fs.readFileSync(path.join(root, f), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html'), mobile = read('mobile.js');

test('every item of the desktop left panel has a place in the drawer', () => {
  const aside = html.slice(html.indexOf('<aside>'), html.indexOf('</aside>')), ids = [];
  let depth = 0; // ids of the direct children of <aside>
  for (const m of aside.slice(7).matchAll(/<(\/?)(\w+)([^>]*)>/g)) {
    if (/^(input|br|img|i)$/.test(m[2]) && m[2] !== 'i') { if (!depth) ids.push(/id="([^"]+)"/.exec(m[3])[1]); continue; }
    if (m[1]) { depth--; continue; }
    if (!depth) ids.push(/id="([^"]+)"/.exec(m[3])[1]);
    depth++;
  }
  assert.deepEqual(ids, ['langbox', 'tch', 'src', 'q', 'ver', 'prog', 'list', 'rc'], 'a new item needs a grid area in mobile.js too');
  for (const id of ids) assert.match(mobile, new RegExp('#' + id + '\\{grid-area:'), id + ' has no grid area');
  for (const a of mobile.match(/grid-template-areas:[^;}]*/g)) for (const n of ['lang', 'hd', 'src', 'q', 'tch', 'ver', 'prog', 'list', 'rc']) assert.match(a, new RegExp('\\b' + n + '\\b'), n + ' missing in ' + a);
});

test('the list button sits in its own strip, not behind the more sheet', () => {
  assert.match(mobile, /tb\.textContent = '☰ ' \+ T\('定式目录'\)/);
  assert.match(mobile, /#mtop\{position:sticky/);
  assert.match(mobile, /#mtop\{position:fixed/);
});

test('touch devices get their own legend, without hover words in either language', () => {
  const I = require('../i18n.js'), key = /TOUCH\.matches\?T\('([^']+)'\):T\('([^']+)'\)/.exec(html);
  assert.ok(key && !/悬停|右侧/.test(key[1]) && /长按/.test(key[1]));
  assert.ok(/悬停/.test(key[2]), 'the desktop legend keeps the hover wording');
  assert.ok(!/hover|on the right/i.test(I.EN[key[1]]));
});

test('board numbers are centred: the alignment is set after coordLabels, which restores the canvas defaults', () => {
  assert.match(html, /coordLabels\(g,V,m,X,Y[^\n]*\n\s*g\.textAlign='center';g\.textBaseline='middle'/);
});

// The history code of mobile.js run against a fake browser history whose back() is asynchronous, like the real one.
function world() {
  const src = mobile.slice(mobile.indexOf('  let pushed = false'), mobile.indexOf("  addEventListener('keydown'"));
  const entries = [{ state: null, hash: '#g=a' }], cls = new Set(), later = []; let at = 0, pop;
  const w = { group: 'a' };
  const history = { get state() { return entries[at].state; }, pushState(s) { entries.length = at + 1; entries.push({ state: s, hash: entries[at].hash }); at++; }, back() { later.push(() => { assert.ok(at > 0, 'left the page'); at--; pop(); }); } };
  const body = { classList: { add: c => cls.add(c), remove: (...c) => c.forEach(x => cls.delete(x)), contains: c => cls.has(c) } };
  const fn = new Function('history', 'document', 'addEventListener', 'setTimeout', 'posSave', 'showCurrent', 'built', src + ';return{pushEntry,closeAll}');
  const save = () => { entries[at].hash = '#g=' + w.group; };
  const f = fn(history, { body }, (t, h) => { pop = h; }, () => {}, save, () => {}, true);
  return Object.defineProperties(w, Object.getOwnPropertyDescriptors({ open() { cls.add('mdraw'); f.pushEntry(); }, close: f.closeAll, back: () => history.back(), choose(g) { w.group = g; save(); f.closeAll(); }, run() { while (later.length) later.shift()(); },
    get shown() { return cls.has('mdraw'); }, get hash() { return entries[at].hash; }, get at() { return at; } }));
}

test('back closes the drawer and stays on the page', () => {
  const w = world(); w.open(); assert.equal(w.at, 1); w.back(); w.run();
  assert.equal(w.shown, false); assert.equal(w.at, 0);
});

test('closing by hand gives the history entry back, again and again', () => {
  const w = world();
  for (let i = 0; i < 3; i++) { w.open(); w.close(); w.run(); assert.equal(w.at, 0); assert.equal(w.shown, false); }
});

test('after choosing a group the address names the new group', () => {
  const w = world(); w.open(); w.choose('b'); w.run();
  assert.equal(w.shown, false); assert.equal(w.at, 0); assert.equal(w.hash, '#g=b');
});

test('reopening before the browser has gone back keeps the drawer open and back still closes it', () => {
  const w = world(); w.open(); w.close(); w.open(); w.run();
  assert.equal(w.shown, true); assert.equal(w.at, 1);
  w.back(); w.run(); assert.equal(w.shown, false); assert.equal(w.at, 0);
});
