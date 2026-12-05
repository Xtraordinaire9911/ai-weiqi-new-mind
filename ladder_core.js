/* ladder_core.js: ladder (征子) reading for the viewer, pure logic (no DOM). UMD: window.LD in the browser, module.exports in node.
 * A ladder is found by reading the position, not by looking for the word in the commentary: a group next to the last move with one or two
 * liberties is chased by repeated ataris (the chaser picks the atari that keeps the runner at two liberties) until it is captured (the ladder
 * works) or reaches a friendly stone and gets three liberties (a ladder breaker, the ladder fails). Only chases with at least MIN_RUNS
 * escape moves count, short tactical sequences are not ladders.
 * Boards are column major arrays bd[x][y] with 0 empty, 1 black, 2 white, the same layout replay() in index.html returns. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.LD = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const N = 19, MIN_RUNS = 3, MAX_STEPS = 80;
  const nb4 = (x, y) => [[x + 1, y], [x - 1, y], [x, y + 1], [x, y - 1]].filter(([a, c]) => a >= 0 && c >= 0 && a < N && c < N);
  const copy = bd => bd.map(r => r.slice());

  function group(bd, x, y) {
    const c = bd[x][y], seen = new Set([x + ',' + y]), st = [[x, y]], g = [], lb = new Map();
    while (st.length) {
      const [a, d] = st.pop(); g.push([a, d]);
      for (const [e, f] of nb4(a, d)) {
        if (!bd[e][f]) lb.set(e + ',' + f, [e, f]);
        else if (bd[e][f] === c && !seen.has(e + ',' + f)) { seen.add(e + ',' + f); st.push([e, f]); }
      }
    }
    return { g, libs: [...lb.values()] };
  }

  // play c at x,y with captures; returns false (and leaves the point empty) for a suicide or an occupied point
  function put(bd, x, y, c) {
    if (bd[x][y]) return false;
    bd[x][y] = c;
    for (const [e, f] of nb4(x, y)) if (bd[e][f] === 3 - c) { const r = group(bd, e, f); if (!r.libs.length) r.g.forEach(([a, d]) => { bd[a][d] = 0; }); }
    if (!group(bd, x, y).libs.length) { bd[x][y] = 0; return false; }
    return true;
  }

  // Chase the group at px,py. With two liberties the chaser first ataris on libs[first]. Result:
  // {path:[[x,y,colour]...], out:'capture'|'escape'|'noatari'|'long', pc (runner), cc (chaser), br (breaker stone for 'escape'), edge}
  function run(b0, px, py, first) {
    const bd = copy(b0), pc = bd[px][py], cc = 3 - pc, path = [], pg0 = new Set(group(bd, px, py).g.map(q => q + ''));
    let pg = group(bd, px, py);
    if (pg.libs.length === 2) { const [x, y] = pg.libs[first]; if (!put(bd, x, y, cc)) return null; path.push([x, y, cc]); }
    while (path.length < MAX_STEPS) {
      pg = group(bd, px, py);
      if (bd[px][py] !== pc || pg.libs.length !== 1) return { path, out: 'noatari', cc, pc };
      const [x, y] = pg.libs[0];
      if (!put(bd, x, y, pc)) return { path, out: 'noatari', cc, pc };
      path.push([x, y, pc]);
      const g2 = group(bd, x, y);
      if (g2.libs.length >= 3) { const br = nb4(x, y).find(([a, c]) => b0[a][c] === pc && !pg0.has(a + ',' + c)); return { path, out: 'escape', br, cc, pc }; }
      if (g2.libs.length <= 1) { const [a, c] = g2.libs[0] || []; if (g2.libs.length && put(bd, a, c, cc)) path.push([a, c, cc]); return { path, out: 'capture', edge: x === 0 || x === N - 1 || y === 0 || y === N - 1, cc, pc }; }
      let best = null;
      for (const [a, c] of g2.libs) {
        const t = copy(bd); if (!put(t, a, c, cc)) continue;
        const q = group(t, x, y); if (q.libs.length !== 1) continue;
        const [e, f] = q.libs[0], t2 = copy(t);
        if (!put(t2, e, f, pc)) { best = best || [a, c, 9]; continue; }
        const n = group(t2, e, f).libs.length, sc = n === 2 ? 0 : n;
        if (!best || sc < best[2]) best = [a, c, sc];
      }
      if (!best) return { path, out: 'noatari', cc, pc };
      put(bd, best[0], best[1], cc); path.push([best[0], best[1], cc]);
    }
    return { path, out: 'long', cc, pc };
  }

  const runs = l => l.path.filter(p => p[2] === l.pc).length;
  const real = l => !!l && runs(l) >= MIN_RUNS && (l.out === 'capture' || (l.out === 'escape' && !!l.br));
  const keyOf = l => l.pc + '|' + l.path.filter(p => p[2] === l.pc).map(p => p[0] + ',' + p[1]).join(' ');

  // ladders in this position for groups with a stone within two lines of the last move (or around every stone when last is null)
  function atPosition(bd, last) {
    const starts = [];
    if (last) { for (let dx = -2; dx <= 2; dx++) for (let dy = -2; dy <= 2; dy++) { const x = last[0] + dx, y = last[1] + dy; if (x >= 0 && y >= 0 && x < N && y < N) starts.push([x, y]); } }
    else for (let x = 0; x < N; x++) for (let y = 0; y < N; y++) if (bd[x][y]) starts.push([x, y]);
    const seen = new Set(), out = [];
    for (const [x, y] of starts) {
      if (!bd[x][y] || seen.has(x + ',' + y)) continue;
      const r = group(bd, x, y); r.g.forEach(q => seen.add(q + ''));
      if (r.libs.length < 1 || r.libs.length > 2) continue;
      for (const f of (r.libs.length === 2 ? [0, 1] : [0])) { const l = run(bd, x, y, f); if (real(l)) { l.key = keyOf(l); l.start = l.path[0]; out.push(l); } }
    }
    return dedupe(out);
  }

  // Ladders whose result the last move changed (a ladder breaker or a move that makes a ladder work, 引征): any group on the board with one or
  // two liberties whose chase ends differently with and without the stone at last. Found even when the ladder itself is far from the move.
  function changedBy(bd, last) {
    if (!last || !bd[last[0]][last[1]]) return [];
    const wo = copy(bd); wo[last[0]][last[1]] = 0;
    const seen = new Set(), out = [];
    for (let x = 0; x < N; x++) for (let y = 0; y < N; y++) {
      if (!bd[x][y] || seen.has(x + ',' + y)) continue;
      const r = group(bd, x, y); r.g.forEach(q => seen.add(q + ''));
      if (r.libs.length < 1 || r.libs.length > 2 || r.g.some(q => q[0] === last[0] && q[1] === last[1])) continue;
      if (Math.abs(x - last[0]) <= 2 && Math.abs(y - last[1]) <= 2) continue; // near the move: atPosition covers it
      for (const f of (r.libs.length === 2 ? [0, 1] : [0])) {
        const l0 = run(wo, x, y, f); // without the stone first: the stone can only matter when the chase passes next to it
        if (!l0 || runs(l0) < MIN_RUNS || !l0.path.some(p => Math.abs(p[0] - last[0]) <= 1 && Math.abs(p[1] - last[1]) <= 1)) continue;
        const l = run(bd, x, y, f);
        if (!l || l.out === l0.out) continue;
        const shown = real(l) ? l : real(l0) ? l0 : null;
        if (shown) { shown.key = keyOf(shown); shown.start = shown.path[0]; shown.by = last; out.push(shown); }
      }
    }
    return out;
  }

  // one entry per ladder: a chase whose runner stones all lie on a longer chase of the same runner colour is the same ladder seen later
  function dedupe(ls) {
    const s = ls.slice().sort((a, b) => b.path.length - a.path.length), keep = [];
    for (const l of s) {
      const pts = l.path.filter(p => p[2] === l.pc).map(p => p[0] + ',' + p[1]);
      if (keep.some(k => k.pc === l.pc && pts.every(p => k._set.has(p)))) continue;
      l._set = new Set(k2(l)); keep.push(l);
    }
    return keep;
    function k2(l) { return l.path.filter(p => p[2] === l.pc).map(p => p[0] + ',' + p[1]); }
  }

  // Ladders relevant at a tree node: the ones readable at the node itself or anywhere in the lines below it. So the count is largest at a
  // branch root and drops once the line has passed the side branches that hold them. A ladder read at a node counts only when the tree
  // really plays it (the next two moves of some line are its first two moves) or when the node's own text talks about it (mentions(n));
  // every other two liberty group that could in theory be chased is noise for the reader.
  // boardOf(n) -> {b,last}; moveOf(n) -> [x,y] or null; nodes are {c:[children]}.
  // own(n): the ladders that belong to node n itself (expensive, the viewer computes them in small slices so the page never freezes)
  function ownAt(n, boardOf, moveOf, mentions) {
    const same = (q, p) => !!q && q[0] === p[0] && q[1] === p[1];
    const played = l => n.c.some(c => same(moveOf(c), l.path[0]) && (l.path.length < 2 || c.c.some(d => same(moveOf(d), l.path[1]))));
    const { b, last } = boardOf(n), talk = !!(mentions && mentions(n));
    return last ? atPosition(b, last).filter(l => played(l) || talk).concat(changedBy(b, last)) : [];
  }
  function forTree(boardOf, moveOf, mentions, ownCache) {
    const memo = new WeakMap();
    function at(n) {
      if (memo.has(n)) return memo.get(n);
      memo.set(n, []); // guards against cycles
      let all = (ownCache && ownCache.has(n) ? ownCache.get(n) : ownAt(n, boardOf, moveOf, mentions)).slice();
      for (const c of n.c) all = all.concat(at(c));
      const r = dedupe(all); memo.set(n, r); return r;
    }
    return at;
  }

  // short Chinese description of one ladder
  function describe(l, gtp) {
    const cn = l.cc === 1 ? '黑' : '白', pn = l.pc === 1 ? '黑' : '白', s = gtp(l.start);
    const tail = l.out === 'capture' ? (l.edge ? '一路追到边上被提,征子成立,' + cn + '有利' : '被提,征子成立,' + cn + '有利')
      : '遇到' + pn + '方接应子 ' + gtp(l.br) + ',征子不成立,' + cn + '不利';
    if (l.by) return (l.by && l.out === 'escape' ? '引征 ' : '征子关系 ') + gtp(l.by) + ':' + cn + '征' + pn + '(' + s + '起,' + l.path.length + '手):' + tail;
    return cn + '征' + pn + '(' + s + '起,' + l.path.length + '手):' + tail;
  }

  return { group, put, run, atPosition, changedBy, ownAt, dedupe, forTree, describe, MIN_RUNS };
});
