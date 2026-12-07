'use strict';
// Tests for ladder_core.js with the built in runner: node --test tests/
// The positions are small hand built toys, not real library data.
const test = require('node:test');
const assert = require('node:assert/strict');
const LD = require('../ladder_core.js');

const empty = () => Array.from({ length: 19 }, () => Array(19).fill(0));
const L = 'ABCDEFGHJKLMNOPQRST', g = s => [L.indexOf(s[0]), 19 - +s.slice(1)], gtp = ([x, y]) => L[x] + (19 - y);
function board(black, white) { const b = empty(); black.forEach(s => { const [x, y] = g(s); b[x][y] = 1; }); white.forEach(s => { const [x, y] = g(s); b[x][y] = 2; }); return b; }

// a white stone at D4 with black C4 D5 E3 around it: black E4 starts the textbook ladder towards the upper right
const base = () => board(['C4', 'D5', 'E3'], ['D4']);
const longest = ls => ls.slice().sort((a, b) => b.path.length - a.path.length)[0];

test('a two liberty stone next to the last move is read as a working ladder that runs to the edge', () => {
  const l = longest(LD.atPosition(base(), g('E3')));
  assert.equal(l.pc, 2); assert.equal(l.cc, 1); assert.equal(l.out, 'capture');
  assert.ok(l.path.filter(p => p[2] === 2).length >= LD.MIN_RUNS, 'the runner zigzags at least three times');
  const last = l.path[l.path.length - 1];
  assert.ok(last[0] >= 17 || last[1] <= 1, 'the chase ends near the upper right edge');
  assert.ok(l.path.length > 40);
  assert.match(LD.describe(l, gtp), /黑征白.*征子成立/);
});

test('a friendly stone on the diagonal breaks the ladder', () => {
  const b = base(); const [x, y] = g('Q16'); b[x][y] = 2; // white ladder breaker on the escape diagonal
  const l = LD.atPosition(b, g('E3')).find(l => l.out === 'escape');
  assert.ok(l, 'the upper right chase fails');
  assert.ok(l.br, 'the breaker stone is named');
  assert.match(LD.describe(l, gtp), /征子不成立/);
});

test('a group with many liberties or a short net is not a ladder', () => {
  assert.equal(LD.atPosition(board([], ['K10']), g('K10')).length, 0);
  // white D4 with black C4 D3 only: every atari lets white out to three liberties at once
  assert.equal(LD.atPosition(board(['C4', 'D3'], ['D4']), g('D3')).length, 0);
});

test('the same ladder seen later in the line is merged into one entry', () => {
  const l0 = longest(LD.atPosition(base(), g('E3')));
  // play the first three moves of the chase and read again: the remaining ladder is a part of the first one
  const b = base(); l0.path.slice(0, 3).forEach(([x, y, c]) => LD.put(b, x, y, c));
  const lp = l0.path[2], later = LD.atPosition(b, [lp[0], lp[1]]);
  const lt = later.find(l => l.pc === l0.pc && l.path.length > 40);
  assert.ok(lt);
  assert.equal(LD.dedupe([l0, lt]).length, 1);
});

test('a tree node counts a ladder only when a line below plays it or its text talks about it, and the count drops past the side branch', () => {
  const info = new Map();
  const mk = (b, last, mv, c = [], talk = false) => { const n = { c }; info.set(n, { b, last, mv, talk }); return n; };
  const l0 = LD.atPosition(base(), g('E3')).sort((a, b) => b.path.length - a.path.length)[0];
  const [p0, p1] = l0.path;
  // A: the ladder shape, its line plays the first two chase moves. Q: the same shape, nobody chases and nobody talks. T: same, the text talks.
  const A = mk(base(), g('E3'), g('E3'), [mk(null, null, [p0[0], p0[1]], [mk(null, null, [p1[0], p1[1]])])]);
  const Q = mk(base(), g('E3'), g('E3'), [mk(null, null, g('Q16'))]);
  const T = mk(base(), g('E3'), g('E3'), [], true);
  const root = mk(empty(), null, null, [A, Q]);
  const at = LD.forTree(n => { const i = info.get(n); return i.b ? i : { b: empty(), last: null }; }, n => info.get(n).mv, n => info.get(n).talk);
  assert.ok(at(A).some(l => l.path.length === l0.path.length));
  assert.equal(at(Q).length, 0);
  assert.ok(at(T).length >= 1);
  assert.equal(at(root).length, at(A).length);
});

test('a far away move that breaks a ladder is found (引征)', () => {
  const b = base(); const [x, y] = g('Q16'); b[x][y] = 2; // white plays Q16, the ladder towards the upper right now fails
  const ls = LD.changedBy(b, g('Q16'));
  assert.ok(ls.some(l => l.out === 'escape' && l.pc === 2), 'the broken ladder is reported');
  assert.match(LD.describe(ls.find(l => l.out === 'escape'), gtp), /^引征 Q16/);
  assert.equal(LD.changedBy(base(), g('E3')).length, 0, 'a move next to the ladder is left to atPosition');
});

test('a chase that does not climb a staircase is not a ladder', () => {
  const l = { pc: 2, cc: 1, path: [[3, 14, 1], [4, 14, 2], [5, 14, 1], [4, 13, 2], [3, 13, 1], [4, 12, 2], [5, 12, 1], [5, 11, 2], [6, 11, 1]] };
  assert.equal(LD.zigzag(l), false, 'two steps along the same axis');
  const ok = { pc: 2, cc: 1, path: [[3, 14, 1], [4, 14, 2], [5, 14, 1], [4, 13, 2], [4, 12, 1], [5, 13, 2], [6, 13, 1], [5, 12, 2], [5, 11, 1]] };
  assert.equal(LD.zigzag(ok), true);
});

test('a ladder played deep in a line is shown from the first move of the branch, and not in a sibling branch', () => {
  const info = new Map();
  const mk = (b, last, mv, c = []) => { const n = { c }; info.set(n, { b, last, mv }); return n; };
  const l0 = LD.atPosition(base(), g('E3')).sort((a, b) => b.path.length - a.path.length)[0];
  const [p0, p1] = l0.path;
  let n = mk(base(), g('E3'), g('E3'), [mk(null, null, [p0[0], p0[1]], [mk(null, null, [p1[0], p1[1]])])]);
  for (let i = 0; i < 10; i++) n = mk(null, null, [10, 10 - i], [n]); // ten quiet moves above the ladder node
  const side = mk(null, null, [15, 15]), root = mk(null, null, null, [n, side]);
  const at = LD.forTree(m => { const i = info.get(m); return i.b ? i : { b: empty(), last: null }; }, m => info.get(m).mv, () => false);
  assert.ok(at(n).length >= 1, 'shown at the first move of the branch');
  assert.ok(at(root).length >= 1);
  assert.equal(at(side).length, 0);
});

test('a ladder along the second line counts only when it is played or taught', () => {
  const l = { pc: 2, cc: 1, out: 'capture', path: [[5, 17, 1], [4, 17, 2], [4, 18, 1], [3, 17, 2], [3, 18, 1], [2, 17, 2], [2, 18, 1], [1, 17, 2], [1, 18, 1]] };
  assert.equal(LD.zigzag(l), false);
  assert.equal(LD.edgeLadder(l), true);
});

test('a breaking move counts only when the ladder without it works and the runner gets out right next to it', () => {
  const b = base(); const [x, y] = g('Q16'); b[x][y] = 2;
  const l = LD.changedBy(b, g('Q16')).find(l => l.out === 'escape');
  assert.ok(l && Math.max(Math.abs(l.br[0] - x), Math.abs(l.br[1] - y)) <= 2);
  const far = base(); const [u, v] = g('K18'); far[u][v] = 2; // a white stone off the ladder's path breaks nothing
  assert.equal(LD.changedBy(far, g('K18')).length, 0);
});

// a small game tree whose boards are replayed with LD.put; nodes get .up links like the viewer's parser
function line(b0, moves, talk) {
  const info = new Map(), mk = (b, last, mv, up) => { const n = { c: [], up }; info.set(n, { b, last, mv, talk: !!talk }); if (up) up.c.push(n); return n; };
  let n = mk(b0, null, null, null); const root = n;
  for (const [s, c] of moves) { const b = n && info.get(n).b.map(r => r.slice()), [x, y] = g(s); LD.put(b, x, y, c); n = mk(b, [x, y], [x, y], n); }
  return { root, info, boardOf: m => info.get(m), moveOf: m => info.get(m).mv, talk: m => info.get(m).talk, end: n };
}
const nth = (t, k) => { let n = t.root; for (let i = 0; i < k; i++) n = n.c[0]; return n; };

test('only ladders that the rest of the board can change are kept', () => {
  const far = longest(LD.atPosition(base(), g('E3')));
  assert.ok(LD.decides(base(), far), 'a long ladder across the empty board depends on stones elsewhere');
  // 星位-点三三, video 3: after black G4 the chase from E3 dies on the bottom edge, after H4 F3 the chase of G5 from G6 crosses the board
  const b = empty(); 'D4 C3 D3 C4 C6 B6 B7 C5 D6 D5 E5 E4 E2 F4 F5 G5 G4'.split(' ').forEach((m, i) => LD.put(b, ...g(m), i % 2 ? 2 : 1));
  const e3 = LD.atPosition(b, g('G4'), l => !!l && LD.edgeLadder(l)).find(l => gtp(l.start) === 'E3');
  assert.ok(e3, 'the short chase is readable');
  assert.equal(LD.decides(b, e3), false, 'but the corner alone settles it');
  'E6 F6 E7 D8 G3 H4 F3'.split(' ').forEach((m, i) => LD.put(b, ...g(m), i % 2 ? 1 : 2));
  const g6 = LD.atPosition(b, g('H4')).find(l => l.pc === 2 && gtp(l.start) === 'G6');
  assert.equal(g6.path.length, 47); assert.ok(LD.decides(b, g6));
});

test('a ladder stays pending down the line until it is played out', () => {
  // base() plus black B2 (the text there teaches the ladder) and two quiet moves far away: the line ends without the chase,
  // so only the carry keeps it. In a second line white runs out with E4 F4 and the ladder drops out
  const t = line(base(), [['B2', 1], ['K10', 2], ['K12', 1]]);
  const at = LD.forTree(t.boardOf, t.moveOf, m => m === nth(t, 1));
  assert.ok(at(nth(t, 1)).length >= 1, 'the ladder is read at the taught node');
  assert.ok(at(nth(t, 3)).length >= 1, 'still pending after two quiet moves elsewhere');
  const u = line(base(), [['B2', 1], ['E4', 2], ['K12', 1], ['F4', 2]]);
  const au = LD.forTree(u.boardOf, u.moveOf, m => m === nth(u, 1));
  assert.ok(au(nth(u, 1)).length >= 1);
  assert.equal(au(nth(u, 4)).length, 0, 'white got out to three liberties, nothing pending');
});

test('a note that mentions a ladder shows the one the next move runs in, not every readable one', () => {
  // 星位-点三三, video 1 at 12:59: black E6 ataris D6 and the teacher says D6 cannot be caught; white runs at D7. G5 can be chased too, but he does not mean it
  const b = board('D4 D3 C6 D5 B5 B4 B3 B7 C7 F6 H4 G4 F5'.split(' '), 'C3 C4 C5 B6 B2 D2 C1 C2 D6 F3 Q4 G5 F4 E5'.split(' '));
  const read = moves => { const t = line(b, moves); return LD.ownAt(nth(t, 1), t.boardOf, t.moveOf, () => true).map(l => gtp(l.start)).sort(); };
  assert.deepEqual(read([['E6', 1], ['D7', 2]]), ['D7']);
  assert.ok(read([['E6', 1]]).length > 1, 'without a next move nothing tells them apart');
});
