'use strict';
// The number on a stone, the number on its chip in the move path and the "move N" text are one count. Checked on every node of every group,
// including groups with several start positions: start position nodes must not use up numbers.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.join(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8').replace(/\r\n/g, '\n');
const core = html.slice(html.indexOf('function parse(s)'), html.indexOf('// ---- 状态'));
const pathLine = /const ns=\[\];for\(let n=cur[^\n]*/.exec(html)[0];
const ctx = { window: {} };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(root, 'data/library.js'), 'utf8'), ctx);
vm.runInContext(core + `
;const LIB_ = typeof LIB !== 'undefined' ? LIB : window.LIB; let cur, chips; const T = s => s, go = () => {};
const document = { createElement: () => ({}) }, box = { set innerHTML(v) { chips = []; }, appendChild(s) { chips.push(s.textContent); } }, $ = () => box;
function chipsOf(node) { cur = node; const { nos } = replay(node); ${pathLine}
 return chips; }
globalThis.out = { LIB: LIB_, parse, replay, chipsOf, pt, gtp };`, ctx);
const { LIB, parse, replay, chipsOf, pt, gtp } = ctx.out;

test('stone, path chip and move text carry the same number on every node', () => {
  let nodes = 0, shifted = 0;
  for (const c of LIB) {
    (function walk(n, want, depth) {
      const mv = n.p.B || n.p.W, q = mv && pt(mv[0]), on = q && q[0] < 19;
      if (mv) want = want.concat((on ? want.filter(x => /^\d/.test(x)).length + 1 + '.' : '') + (n.p.B ? '●' : '○') + (on ? gtp(q) : '脱先/他处'));
      const r = replay(n), at = c.id + ' ' + want.join(' ');
      assert.deepEqual([...chipsOf(n)], want, at);
      const count = want.filter(x => /^\d/.test(x)).length;
      assert.equal(r.k, count, at + ': move text');
      if (on && r.b[q[0]][q[1]]) assert.equal(r.num.get(q + ''), count, at + ': number on the stone');
      nodes++; if (want.length !== depth) shifted++;
      n.c.forEach(k => walk(k, want, depth + 1));
    })(parse(c.sgf), [], 0);
  }
  assert.ok(nodes > 1000, 'the library was read');
  assert.ok(shifted > 0, 'some lines contain start position nodes, the case that used to shift the chips');
});

test('the panel takes the number from the same replay as the board', () => {
  assert.match(html, /function panel\(\)\{const\{k,nos\}=rpOf\(cur\)/);
  assert.match(html, /T\('第\{0\}手',k\)/);
});
