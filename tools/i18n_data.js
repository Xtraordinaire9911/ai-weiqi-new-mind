// English text for the library data, kept next to the Chinese text instead of inside the SGFs.
// data/i18n/en/<source>.json maps an exact Chinese string (group name, series, video title, variation label N[],
// per-move note MN[], or the body of one 【...】 section of a comment) to its English version. The pipeline
// (regen.py, orch2.py) rewrites the SGFs but never these files, so a regen keeps every translation whose Chinese
// text did not change; a changed text simply falls back to Chinese and shows up in `missing`.
//   node tools/i18n_data.js missing [out.json]   list the strings that still need English, per source
//   node tools/i18n_data.js pack                 write data/i18n_en.js (window.LIB_EN) for the viewer
//   node tools/i18n_data.js stale                list translations whose Chinese text is no longer in the library
'use strict';
const fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..');
// Sections that the viewer translates from a template (i18n.js) or does not show, so they need no entry here.
const SKIP_HEAD = /AI|起手局面|老师讲解/;
const TIME_ONLY = /^(@(?:\d+\|)?\d+:\d\d\s*)+$/;

function sgfProps(sgf, names) {
  const out = [], re = /([A-Z]+)\[((?:\\[\s\S]|[^\]\\])*)\]/g; let m;
  while ((m = re.exec(sgf))) if (names.includes(m[1])) out.push([m[1], m[2].replace(/\\([\s\S])/g, '$1')]);
  return out;
}
// The Chinese strings of one collection that the viewer looks up. Must split comments exactly like i18n.js (I18N.secKey).
function strings(c) {
  const s = new Set([c.name, c.series, c.sourceName]);
  c.videos.forEach(v => s.add(v.title));
  for (const [k, v] of sgfProps(c.sgf, ['N', 'C', 'MN'])) {
    if (k !== 'C') { const t = v.trim(); if (t && !TIME_ONLY.test(t)) s.add(t); continue; }
    for (const part of v.split(/\n?(?=【)/)) {
      const h = /^【([^】]*)】/.exec(part), head = h ? h[1].replace(/\s*@\S+/, '') : '';
      if (SKIP_HEAD.test(head)) continue;
      const t = (h ? part.slice(h[0].length) : part).trim();
      if (!t || TIME_ONLY.test(t) || /讲解文字已省略/.test(t) && t.length < 40) continue;
      s.add(t);
    }
  }
  s.delete(''); return s;
}
function lib() { global.window = {}; delete require.cache[require.resolve(path.join(root, 'data/library.js'))]; require(path.join(root, 'data/library.js')); return window.LIB; }
function dicts() {
  const dir = path.join(root, 'data/i18n/en'), d = {};
  if (fs.existsSync(dir)) for (const f of fs.readdirSync(dir)) if (f.endsWith('.json')) d[f.slice(0, -5)] = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
  return d;
}
function wanted() { const w = {}; for (const c of lib()) { w[c.source] = w[c.source] || new Set(); strings(c).forEach(x => w[c.source].add(x)); } return w; }

const cmd = process.argv[2];
if (cmd === 'missing') {
  const w = wanted(), d = dicts(), out = {};
  for (const src in w) { const have = d[src] || {}; const miss = [...w[src]].filter(x => !have[x]); if (miss.length) out[src] = miss; }
  const n = Object.values(out).reduce((a, b) => a + b.length, 0);
  if (process.argv[3]) fs.writeFileSync(process.argv[3], JSON.stringify(out, null, 1), 'utf8');
  console.log('missing English strings: ' + n);
  process.exitCode = 0;
} else if (cmd === 'stale') {
  const w = wanted(), d = dicts();
  for (const src in d) { const st = Object.keys(d[src]).filter(k => !(w[src] && w[src].has(k))); console.log(src + ': ' + st.length + ' stale'); }
} else if (cmd === 'pack') {
  const d = dicts(), all = {};
  for (const src of Object.keys(d).sort()) Object.assign(all, d[src]);
  fs.writeFileSync(path.join(root, 'data/i18n_en.js'), 'window.LIB_EN=' + JSON.stringify(all) + ';\n', 'utf8');
  console.log('packed ' + Object.keys(all).length + ' English strings');
} else {
  console.log('usage: node tools/i18n_data.js missing [out.json] | pack | stale');
}
module.exports = { strings };
