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
  const N = 19, MIN_RUNS = 4, MIN_ATARI = 4, MAX_STEPS = 80;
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
    let pg = group(bd, px, py), soft = false;
    if (pg.libs.length === 2) { const [x, y] = pg.libs[first]; if (!put(bd, x, y, cc)) return null; path.push([x, y, cc]); }
    while (path.length < MAX_STEPS) {
      pg = group(bd, px, py);
      if (bd[px][py] !== pc || pg.libs.length !== 1) return { path, out: 'noatari', cc, pc, soft };
      // the runner can take a chaser stone that is itself in atari: it escapes by capturing, so this is no ladder
      // (only when the capture really frees it: after taking, the runner has at least two liberties; near the edge a capture can leave it in atari)
      const atEdge = pg.g.some(([a, c]) => a <= 1 || c <= 1 || a >= N - 2 || c >= N - 2); // the last moves on the edge are the capture itself, the simulation of them is rough
      const frees = pg.g.some(([a, c]) => nb4(a, c).some(([e, f]) => {
        if (bd[e][f] !== cc) return false; const cg = group(bd, e, f); if (cg.libs.length !== 1) return false;
        const t = copy(bd), [lx, ly] = cg.libs[0]; if (!put(t, lx, ly, pc)) return false; return group(t, px, py).libs.length >= 2 && t[px][py] === pc;
      }));
      if (frees && !atEdge) return { path, out: 'counter', cc, pc, soft };
      if (frees) soft = true; // on the edge: kept for a ladder read on its own (the staircase already ended), but an edge ladder must not have it
      const [x, y] = pg.libs[0];
      const before = bd.reduce((t, r) => t + r.filter(v => v === cc).length, 0);
      if (!put(bd, x, y, pc)) return { path, out: 'noatari', cc, pc, soft };
      if (bd.reduce((t, r) => t + r.filter(v => v === cc).length, 0) < before) return { path, out: 'counter', cc, pc, soft }; // the runner captured a chaser stone: a capture fight, not a ladder
      path.push([x, y, pc]);
      const g2 = group(bd, x, y);
      if (g2.libs.length >= 3) { const br = nb4(x, y).find(([a, c]) => b0[a][c] === pc && !pg0.has(a + ',' + c)); return { path, out: 'escape', br, cc, pc, soft }; }
      if (g2.libs.length <= 1) { const [a, c] = g2.libs[0] || []; if (g2.libs.length && put(bd, a, c, cc)) path.push([a, c, cc]); return { path, out: 'capture', edge: x === 0 || x === N - 1 || y === 0 || y === N - 1, cc, pc, soft }; }
      let best = null;
      for (const [a, c] of g2.libs) {
        const t = copy(bd); if (!put(t, a, c, cc)) continue;
        const q = group(t, x, y); if (q.libs.length !== 1) continue;
        const [e, f] = q.libs[0], t2 = copy(t);
        if (!put(t2, e, f, pc)) { best = best || [a, c, 9]; continue; }
        const n = group(t2, e, f).libs.length, sc = n === 2 ? 0 : n;
        if (!best || sc < best[2]) best = [a, c, sc];
      }
      if (!best) return { path, out: 'noatari', cc, pc, soft };
      put(bd, best[0], best[1], cc); path.push([best[0], best[1], cc]);
    }
    return { path, out: 'long', cc, pc, soft };
  }

  const runs = l => l.path.filter(p => p[2] === l.pc).length;
  // The zig-zag of a real ladder: every runner move after the first is one line away from the previous one, the steps alternate between the
  // two axes and each axis always moves the same way (a staircase towards one corner). Short nets and tactics that wander are not ladders.
  function zigzag(l) {
    const all = l.path.filter(p => p[2] === l.pc), e = all.findIndex(p => p[0] <= 2 || p[1] <= 2 || p[0] >= N - 3 || p[1] >= N - 3);
    const rm = e < 0 ? all : all.slice(0, e); // on the edge the runner may crawl along it before it dies: only the run up to the third line must be a staircase, and it needs MIN_RUNS steps before that, so a crawl along the edge never counts
    if (new Set(l.path.map(p => p[0] + ',' + p[1])).size !== l.path.length) return false; // a point played twice: capture and recapture, not a chase
    if (rm.length < MIN_RUNS || all.length < MIN_RUNS || l.path.filter(p => p[2] === l.cc).length < MIN_ATARI) return false;
    let ax = -1; const sg = [0, 0];
    for (let i = 1; i < rm.length - (rm.length === all.length ? 1 : 0); i++) { // the very last runner move (into the breaker or its death) may step either way
      const dx = rm[i][0] - rm[i - 1][0], dy = rm[i][1] - rm[i - 1][1];
      if (Math.abs(dx) + Math.abs(dy) !== 1) return false;
      const a = dx ? 0 : 1, d = dx || dy;
      if (a === ax) return false;
      if (sg[a] && sg[a] !== d) return false;
      sg[a] = d; ax = a;
    }
    return true;
  }
  const ends = l => !!l && (l.out === 'capture' || (l.out === 'escape' && !!l.br));
  const real = l => !!l && zigzag(l) && ends(l);
  // Ladders the teacher plays or talks about (ownAt) may run close to the edge: there the staircase may start on the third line or below, or
  // the runner crawls along the first three lines into the corner. Still required: four ataris, four runner moves, no point played twice
  // and no escape by capturing (run() stops those). Used only for played or taught ladders, never for ladders read on their own.
  const noRepeat = l => new Set(l.path.map(p => p[0] + ',' + p[1])).size === l.path.length;
  function stairs(rm) {
    let ax = -1; const sg = [0, 0];
    for (let i = 1; i < rm.length - 1; i++) {
      const dx = rm[i][0] - rm[i - 1][0], dy = rm[i][1] - rm[i - 1][1];
      if (Math.abs(dx) + Math.abs(dy) !== 1) return false;
      const a = dx ? 0 : 1, d = dx || dy;
      if (a === ax || (sg[a] && sg[a] !== d)) return false;
      sg[a] = d; ax = a;
    }
    return true;
  }
  function edgeLadder(l) {
    if (!l || l.soft || !ends(l) || !noRepeat(l)) return false;
    const rm = l.path.filter(p => p[2] === l.pc);
    if (rm.length < MIN_RUNS || l.path.filter(p => p[2] === l.cc).length < MIN_ATARI) return false;
    return stairs(rm) || rm.every(p => p[0] <= 2 || p[1] <= 2 || p[0] >= N - 3 || p[1] >= N - 3);
  }

  const grpKey = g => g.map(q => q[0] + ',' + q[1]).sort().join(' ');
  const keyOf = l => l.pc + '|' + l.path.filter(p => p[2] === l.pc).map(p => p[0] + ',' + p[1]).join(' ');

  // ladders in this position for groups with a stone within two lines of the last move (or around every stone when last is null)
  function atPosition(bd, last, ok = real) {
    const starts = [];
    if (last) { for (let dx = -2; dx <= 2; dx++) for (let dy = -2; dy <= 2; dy++) { const x = last[0] + dx, y = last[1] + dy; if (x >= 0 && y >= 0 && x < N && y < N) starts.push([x, y]); } }
    else for (let x = 0; x < N; x++) for (let y = 0; y < N; y++) if (bd[x][y]) starts.push([x, y]);
    const seen = new Set(), out = [];
    for (const [x, y] of starts) {
      if (!bd[x][y] || seen.has(x + ',' + y)) continue;
      const r = group(bd, x, y); r.g.forEach(q => seen.add(q + ''));
      if (r.libs.length < 1 || r.libs.length > 2) continue;
      for (const f of (r.libs.length === 2 ? [0, 1] : [0])) { const l = run(bd, x, y, f); if (ok(l)) { l.key = keyOf(l); l.start = l.path[0]; l.grp = grpKey(r.g); out.push(l); } }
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
        if (!l0 || runs(l0) < 3 || !l0.path.some(p => Math.abs(p[0] - last[0]) <= 1 && Math.abs(p[1] - last[1]) <= 1)) continue;
        const l = run(bd, x, y, f);
        if (!l) continue;
        // 引征: with the stone the runner gets out right next to it (it connects to it, or takes a chaser stone that the new stone put in
        // atari), without it the same chase runs on past that point. The chase up to there must be a short staircase (three ataris and three
        // runner steps, no point played twice). The ladder without the stone may itself fail much later: the move still decides this part.
        const near = q => !!q && Math.abs(q[0] - last[0]) <= 2 && Math.abs(q[1] - last[1]) <= 2, end = l.path[l.path.length - 1];
        const broke = (l.out === 'escape' && near(l.br)) || (l.out === 'counter' && near(end));
        const rl = l.path.filter(p => p[2] === l.pc);
        const shape = rl.length >= 3 && l.path.filter(p => p[2] === l.cc).length >= 3 && noRepeat(l) && stairs(rl);
        const shown = broke && shape && (l0.out === 'capture' || (l0.out === 'counter' && l0.path.length > l.path.length + 2)) && noRepeat(l0) && l0.path.length > l.path.length ? l : null; // without the stone the ladder must work, or at least run clearly past the point where the stone saves the runner (a capture much later is a different fight)
        if (shown && shown.out === 'counter') { shown.out = 'escape'; shown.br = last; } // described as escaping at the new stone
        if (shown) { shown.key = keyOf(shown); shown.start = shown.path[0]; shown.by = last; shown.grp = grpKey(r.g); out.push(shown); }
      }
    }
    return out;
  }

  // one entry per ladder: a chase whose runner stones all lie on a longer chase of the same runner colour is the same ladder seen later
  function dedupe(ls) {
    const s = ls.slice().sort((a, b) => b.path.length - a.path.length), keep = [];
    for (const l of s) {
      const pts = l.path.filter(p => p[2] === l.pc).map(p => p[0] + ',' + p[1]);
      if (keep.some(k => k.pc === l.pc && (variant(k, l) || (l.grp && k.grp === l.grp) || pts.every(p => k._set.has(p))))) continue; // same laddered stones, or the same chase seen later
      l._set = new Set(k2(l)); keep.push(l);
    }
    return keep;
    // the same stones chased towards the same corner with the same result, entered a step earlier or later
    function variant(k, l) {
      if (k.by || l.by || k.out !== l.out || !k.grp || !l.grp) return false;
      const dir = z => { const r = z.path.filter(p => p[2] === z.pc), a = r[0], e = r[r.length - 1]; return r.length < 2 ? '' : Math.sign(e[0] - a[0]) + ',' + Math.sign(e[1] - a[1]); };
      return dir(k) === dir(l) && stonesOf(k).some(p => stonesOf(l).some(q => Math.abs(p[0] - q[0]) + Math.abs(p[1] - q[1]) <= 1));
    }
    function k2(l) { return l.path.filter(p => p[2] === l.pc).map(p => p[0] + ',' + p[1]); }
  }

  // Ladders relevant at a tree node: the ones readable at the node itself or anywhere in the lines below it. So the count is largest at a
  // branch root and drops once the line has passed the side branches that hold them. A ladder read at a node counts only when the tree
  // really plays it (the next two moves of some line are its first two moves) or when the node's own text talks about it (mentions(n));
  // every other two liberty group that could in theory be chased is noise for the reader.
  // boardOf(n) -> {b,last}; moveOf(n) -> [x,y] or null; nodes are {c:[children]}.
  // own(n): the ladders that belong to node n itself (expensive, the viewer computes them in small slices so the page never freezes)
  // Which ladders matter for choosing a line: only those whose result depends on the rest of the board. The local area is the cluster of
  // stones around the runner (stones at most LINK lines apart belong together) plus a margin: two lines for the stone that breaks a ladder, FAR lines for the course of a ladder. A ladder that works counts
  // when one runner stone on its course outside that area would break it; one that fails counts when the stone that breaks it stands
  // outside. A ladder that the corner or the near edge settles by itself says nothing about the choice and is left out.
  const LINK = 3, FAR = 3;
  function localArea(bd, seeds, pad = 2) {
    const st = []; for (let x = 0; x < N; x++) for (let y = 0; y < N; y++) if (bd[x][y]) st.push([x, y]);
    const q = seeds.slice(), seen = new Set(q.map(String)); let x0 = N, x1 = -1, y0 = N, y1 = -1;
    while (q.length) {
      const [x, y] = q.pop(); x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
      for (const t of st) if (!seen.has(t + '') && Math.abs(t[0] - x) <= LINK && Math.abs(t[1] - y) <= LINK) { seen.add(t + ''); q.push(t); }
    }
    return p => p[0] >= x0 - pad && p[0] <= x1 + pad && p[1] >= y0 - pad && p[1] <= y1 + pad;
  }
  const stonesOf = l => l.grp.split(' ').map(t => t.split(',').map(Number));
  function decides(bd, l) {
    if (!l || !l.grp) return false;
    if (l.by) return !localArea(without(bd, l.by), stonesOf(l))(l.by); // a breaker next to the stones is part of the local fight
    if (l.out === 'escape') return !!l.br && !localArea(without(bd, l.br), stonesOf(l))(l.br);
    return l.out === 'capture' && flips(bd, l);
  }
  function without(bd, q) { const t = copy(bd); t[q[0]][q[1]] = 0; return t; }
  function flips(bd, l) {
    const inside = localArea(bd, stonesOf(l), FAR), [px, py] = stonesOf(l)[0], libs = group(bd, px, py).libs;
    const f = libs.length === 2 ? libs.findIndex(q => q[0] === l.path[0][0] && q[1] === l.path[0][1]) : 0;
    if (f < 0) return false;
    const l0 = run(bd, px, py, f); if (!l0 || l0.out !== 'capture') return false;
    return l0.path.some(p => {
      if (inside(p) || bd[p[0]][p[1]] || Math.max(Math.abs(p[0] - px), Math.abs(p[1] - py)) < 6) return false; // at least six lines away: a chase that dies on the near edge is local too
      const t = copy(bd); t[p[0]][p[1]] = l0.pc; if (!group(t, p[0], p[1]).libs.length) return false;
      const r = run(t, px, py, f); return !!r && r.out !== 'capture';
    });
  }

  // The local position of a ladder: chaser's first move plus the stones within two lines of the runner. ladder_taught.js (made by
  // tools/ladder_taught.js) lists the positions where some group plays or explains the ladder; the same position in another group counts too.
  function sigOf(bd, l) {
    const st = stonesOf(l); let s = l.pc + ':' + l.path[0][0] + ',' + l.path[0][1] + ':';
    for (let x = 0; x < N; x++) for (let y = 0; y < N; y++) if (bd[x][y] && st.some(q => Math.abs(q[0] - x) <= 2 && Math.abs(q[1] - y) <= 2)) s += 'abcdefghijklmnopqrs'[x] + 'abcdefghijklmnopqrs'[y] + bd[x][y];
    return s;
  }
  const known = new Set((typeof self !== 'undefined' && self.LADDER_TAUGHT) || []);
  const cand = new WeakMap();
  function ownAt(n, boardOf, moveOf, mentions) {
    const same = (q, p) => !!q && q[0] === p[0] && q[1] === p[1];
    const played = l => n.c.some(c => same(moveOf(c), l.path[0]) && (l.path.length < 2 || c.c.some(d => same(moveOf(d), l.path[1]))));
    const { b, last } = boardOf(n), talk = !!(mentions && mentions(n));
    if (!last) return [];
    const all = atPosition(b, last, l => real(l) || edgeLadder(l)).filter(l => decides(b, l));
    // A note that mentions a ladder means the one the line goes on to run in: when the next move starts one of them, the others stay out.
    const runs = all.filter(l => n.c.some(c => same(moveOf(c), l.path[0])));
    const own = all.filter(l => played(l) || (talk && (!runs.length || runs.includes(l))));
    cand.set(n, all.filter(l => !own.includes(l)).map(l => { l.same = known.has(sigOf(b, l)); return l; })); // kept aside: shown when another line teaches the same ladder
    return own.concat(changedBy(b, last).filter(l => decides(b, l)));
  }
  // Ladders of node n: its own plus every ladder of the lines below it, so a branch shows its ladder from its first move on (the user wants
  // to know from the start which ladder the line depends on). Once the line has passed the branch point that holds a ladder, it drops out.
  function forTree(boardOf, moveOf, mentions, ownCache) {
    const memo = new WeakMap();
    let taught = null;
    if (ownCache && ownCache.forEach) { taught = new Set(); ownCache.forEach(ls => ls.forEach(l => l.key && taught.add(l.key))); }
    function at(n) {
      if (memo.has(n)) return memo.get(n);
      memo.set(n, []);
      let all = (ownCache && ownCache.has(n) ? ownCache.get(n) : ownAt(n, boardOf, moveOf, mentions)).slice();
      // the same ladder (same runner stones) that the commentary teaches in another line of this tree counts here too
      if (taught) all = all.concat((cand.get(n) || []).filter(l => l.same || taught.has(l.key)));
      for (const c of n.c) all = all.concat(at(c));
      const r = dedupe(all); memo.set(n, r); return r;
    }
    // Along the current line a ladder stays pending after the line passes the node that holds it, until it is played out: the runner is
    // taken or gets more than two liberties. pending(n) = at(n) plus every ladder still pending at the parent that still reads on n's board.
    const pm = new WeakMap();
    function pending(n) {
      if (pm.has(n)) return pm.get(n);
      pm.set(n, at(n));
      let all = at(n).slice();
      if (n.up) {
        const { b } = boardOf(n);
        for (const l of pending(n.up)) {
          if (!l.grp) continue;
          const st = l.grp.split(' ').map(t => t.split(',').map(Number)).find(q => b[q[0]][q[1]] === l.pc); if (!st) continue; // runner taken
          const [x, y] = st;
          const r = group(b, x, y); if (r.libs.length < 1 || r.libs.length > 2) continue;
          let k = null, most = 0;
          for (const f of (r.libs.length === 2 ? [0, 1] : [0])) { const q = run(b, x, y, f); const ov = q ? q.path.filter(p => p[2] === l.pc && l.path.some(t => t[2] === l.pc && t[0] === p[0] && t[1] === p[1])).length : 0; if (q && ends(q) && ov > most) { k = q; most = ov; } } // the same chase, not another atari on the same stones
          if (!k || k.out !== l.out || runs(k) < MIN_RUNS) continue; // resolved: the result is settled on the board or only its last moves are left
          k.key = keyOf(k); k.start = k.path[0]; k.grp = grpKey(r.g); if (l.by) k.by = l.by;
          if (decides(b, k)) all.push(k);
        }
      }
      const r = dedupe(all); pm.set(n, r); return r;
    }
    return pending;
  }

  // short Chinese description of one ladder
  function describe(l, gtp) {
    const cn = l.cc === 1 ? '黑' : '白', pn = l.pc === 1 ? '黑' : '白', s = gtp(l.start);
    const tail = l.out === 'capture' ? (l.edge ? '一路追到边上被提,征子成立,' + cn + '有利' : '被提,征子成立,' + cn + '有利')
      : '遇到' + pn + '方接应子 ' + gtp(l.br) + ',征子不成立,' + cn + '不利';
    if (l.by) return (l.by && l.out === 'escape' ? '引征 ' : '征子关系 ') + gtp(l.by) + ':' + cn + '征' + pn + '(' + s + '起,' + l.path.length + '手):' + tail;
    return cn + '征' + pn + '(' + s + '起,' + l.path.length + '手):' + tail;
  }

  return { group, put, run, atPosition, changedBy, ownAt, dedupe, decides, sigOf, known, forTree, describe, zigzag, edgeLadder, MIN_RUNS };
});
