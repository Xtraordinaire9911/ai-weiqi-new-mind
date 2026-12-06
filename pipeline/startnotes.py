"""Last step of the SGF build: per move notes in our own words, then the start position.

1. Per move notes (section 【本手讲解】). The teacher's words are private (see docs/PRIVATE-DATA.md); the public data only
   keeps a time link for them. So every move the teacher talks about gets a short explanation written by us, stored in
   data/notes/<uploader>/<series>/<group>.json as {"notes": {path key: text}}. strip_commentary.py only empties
   【老师讲解 sections, so these notes survive it. A path key names a node of the freshly built tree: the moves from the
   root joined by '.', a move is colour + SGF point (Bdp), a set-up node is S + its index among its siblings (S0).
   Example: "Bdp.Wcq.Bdq". The empty key is the root.

2. Start position. A group whose root shows fewer than MIN_STONES stones opened on an empty board or on one stone
   (user complaint 2026-12-05: 星位-点三三 showed only D4). The first start line is folded into the root as set-up stones
   until the root shows the joseki's defining stones (星位 + 点三三, 小目 + 小飞挂 ...). Nothing is lost: a branch that
   left the folded line earlier, or another start of the group, stays in the tree as a child of the root that first
   clears the folded stones (AE) and is named 另一起手. The notes file may say {"start": {"fold": N}} to fold N more or
   fewer stones than the default, or {"start": {"fold": 0}} to keep the root as it is.

The note is also written as MN[], the per move note property the viewer shows in its next move list.

Both steps work on SGF text and only touch the C, MN, AB, AW, AE, PL, AN and N properties they move. Standard library only.
"""
import json
import os
import re

MIN_STONES = 2
SECTION = '【本手讲解】'


class Node:
    __slots__ = ('props', 'order', 'kids', 'par')

    def __init__(self, par=None):
        self.props, self.order, self.kids, self.par = {}, [], [], par

    def set(self, k, vals):
        if k not in self.props:
            self.order.append(k)
        self.props[k] = list(vals)

    def pop(self, k):
        if k in self.props:
            self.order.remove(k)
            return self.props.pop(k)
        return []


def parse(text):
    """SGF text -> root Node; values stay raw (escaped) so a round trip is byte exact."""
    i, n, stack, cur, root = 0, len(text), [], None, None
    while i < n:
        c = text[i]
        if c == '(':
            stack.append(cur)
            i += 1
        elif c == ')':
            cur = stack.pop()
            i += 1
        elif c == ';':
            nd = Node(cur)
            if cur is None:
                root = nd
            else:
                cur.kids.append(nd)
            cur = nd
            i += 1
        elif 'A' <= c <= 'Z':
            j = i
            while 'A' <= text[j] <= 'Z':
                j += 1
            ident, vals = text[i:j], []
            while True:
                k = j
                while k < n and text[k].isspace():
                    k += 1
                if k >= n or text[k] != '[':
                    break
                k += 1
                st = k
                while text[k] != ']':
                    k += 2 if text[k] == '\\' else 1
                vals.append(text[st:k])
                j = k + 1
            if ident in cur.props:
                cur.props[ident].extend(vals)
            else:
                cur.set(ident, vals)
            i = j
        else:
            i += 1
    return root


def dump(root):
    out = []

    def one(nd):
        out.append(';' + ''.join(k + ''.join('[' + v + ']' for v in nd.props[k]) for k in nd.order))

    def rec(nd):
        one(nd)
        while len(nd.kids) == 1:
            nd = nd.kids[0]
            one(nd)
        for k in nd.kids:
            out.append('(')
            rec(k)
            out.append(')')
    out.append('(')
    rec(root)
    out.append(')')
    return ''.join(out)


def esc(t):
    return t.replace('\\', '\\\\').replace(']', '\\]')


def move(nd):
    for c in 'BW':
        if c in nd.props:
            return c, nd.props[c][0]
    return None


def gtp(p):
    return 'ABCDEFGHJKLMNOPQRST'[ord(p[0]) - 97] + str(19 - (ord(p[1]) - 97)) if p and len(p) == 2 else '脱先'


def keys(root):
    """{path key: node} for the whole tree (see the module doc)."""
    out, st = {'': root}, [(root, '')]
    while st:
        nd, k = st.pop()
        for i, c in enumerate(nd.kids):
            m = move(c)
            ck = (k + '.' if k else '') + (m[0] + m[1] if m else 'S%d' % i)
            out[ck] = c
            st.append((c, ck))
    return out


def add_note(nd, text):
    """Put the note first in the comment: before the teacher's time link, which is all the public copy keeps of his words."""
    text = ' '.join(text.split())
    if not text:
        return
    old = nd.props.get('C', [''])[0]
    if SECTION in old:
        return
    nd.set('C', [esc(SECTION + text) + ('\n' + old if old else '')])
    nd.set('MN', [esc(text)])   # the viewer (4.18) shows MN[] next to each next move; strip_commentary keeps it


def stones(nd):
    """Set-up of one node: {point: 'B'|'W'|'E'}."""
    out = {}
    for k, c in (('AB', 'B'), ('AW', 'W'), ('AE', 'E')):
        for v in nd.props.get(k, []):
            out[v] = c
    return out


def position_after(nd, pos):
    pos = dict(pos)
    for p, c in stones(nd).items():
        if c == 'E':
            pos.pop(p, None)
        else:
            pos[p] = c
    m = move(nd)
    if m and len(m[1]) == 2:
        pos[m[1]] = m[0]   # captures do not happen within a start position
    return pos


def set_stones(nd, pos):
    for k in ('AB', 'AW'):
        nd.pop(k)
    b = sorted(p for p, c in pos.items() if c == 'B')
    w = sorted(p for p, c in pos.items() if c == 'W')
    if b:
        nd.set('AB', b)
    if w:
        nd.set('AW', w)


def describe(pos):
    return ' '.join(('黑' if c == 'B' else '白') + gtp(p) for p, c in sorted(pos.items(), key=lambda t: (t[1], t[0])))


def reroot(child, base, new_root_pos, label):
    """child was a child of a node with position base; make it a child of the new root (position new_root_pos)."""
    if move(child) is None and any(k in child.props for k in ('AB', 'AW', 'AE')):   # a set-up child: write its full difference
        full = position_after(child, base)
        for k in ('AB', 'AW', 'AE'):
            child.pop(k)
        add = {p: c for p, c in full.items() if new_root_pos.get(p) != c}
        set_stones(child, add)
        gone = sorted(p for p in new_root_pos if p not in full)
        if gone:
            child.set('AE', gone)
        if 'N' not in child.props:
            child.set('N', [esc(label)])
        return child
    x = Node()   # a move child: an extra set-up node takes the folded stones away first
    gone = sorted(p for p in new_root_pos if p not in base)
    add = {p: c for p, c in base.items() if new_root_pos.get(p) != c}
    set_stones(x, add)
    if gone:
        x.set('AE', gone)
    x.set('N', [esc(label)])
    x.kids = [child]
    child.par = x
    return x


def corner_count(pos):
    """Most stones in one quarter of the board (the 10x10 corner areas overlap on the middle lines). Two stones in
    different corners are an opening, not a joseki (套路研究-03 opened on 黑Q16 白D4)."""
    best = 0
    for xs in ((0, 9), (9, 18)):
        for ys in ((0, 9), (9, 18)):
            best = max(best, sum(1 for p in pos if xs[0] <= ord(p[0]) - 97 <= xs[1] and ys[0] <= ord(p[1]) - 97 <= ys[1]))
    return best


def enough(pos, want):
    return len(pos) >= want and corner_count(pos) >= min(want, 2)


MAX_FOLD = 8   # never fold a whole line into the root: a start that needs more is reported and left alone


def _prefer(root, path):
    """Move the children named by path (keys as in keys(), e.g. 'Bdd.Wpp.Bgq') to the front, so the fold follows the
    start the teacher actually means (避雷-23: the video plays 大飞守角 G3, the first recognised child was F3)."""
    cur = root
    for step in [x for x in (path or '').split('.') if x]:
        hit = [k for k in cur.kids if (lambda m: m and m[0] + m[1] == step)(move(k))]
        if not hit:
            return
        cur.kids.remove(hit[0])
        cur.kids.insert(0, hit[0])
        cur = hit[0]


def fold_start(root, want=MIN_STONES):
    """Fold the first start line into the root until it shows want stones in one corner. Returns the number of folded nodes."""
    pos = position_after(root, {})
    if enough(pos, want) or not root.kids:
        return 0
    probe, p2, steps = root, dict(pos), 0
    while not enough(p2, want) and probe.kids and steps < MAX_FOLD:
        probe = probe.kids[0]
        p2 = position_after(probe, p2)
        steps += 1
    if not enough(p2, want):
        return 0
    folded, others, start_pos, texts, names = 0, [], dict(pos), [], []
    cur = root
    c0 = root.pop('C')
    if c0:
        # the old overview of the starts is replaced by a shorter one below; everything else of the root text stays
        t = re.sub(r'(?:^|\n)【本组起手】[^\n]*', '', c0[0]).strip()
        if t:
            texts.append(t)
    while not enough(pos, want) and cur.kids:
        first, rest = cur.kids[0], cur.kids[1:]
        others.extend((r, dict(pos)) for r in rest)
        pos = position_after(first, pos)
        nm = first.props.get('N')
        if nm:
            names.append(nm[0])
        c = first.props.get('C')
        if c:
            texts.append(c[0])
        for k in ('PL', 'AN'):   # analysis and side to move of the folded position move to the root
            v = first.props.get(k)
            root.pop(k)
            if v:
                root.set(k, v)
        m = move(first)
        if m and 'PL' not in first.props:
            root.set('PL', ['W' if m[0] == 'B' else 'B'])
        cur = first
        folded += 1
    set_stones(root, pos)
    root.pop('AE')
    alt = [reroot(r, base, pos, '另一起手') for r, base in others]
    root.kids = list(cur.kids) + alt
    for k in root.kids:
        k.par = root
    head = '【起手局面】' + describe(pos) + ('(' + '、'.join(names) + ')' if names else '')
    if alt:
        head += '\n【本组起手】首屏是第一个起手;另外%d个起手在变化列表里,名为"另一起手"' % len(alt)
    # PL/AN must stay after the set-up stones for readers that expect AB/AW first; C goes before AN like the builder does
    an = root.pop('AN')
    root.set('C', [esc(head) + '\n' + '\n'.join(texts) if texts else esc(head)])
    if an:
        root.set('AN', an)
    return folded


def notes_path(proj, source, series, group):
    return os.path.join(proj, 'data', 'notes', source, series, group + '.json')


def load_notes(path):
    if not path or not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def finish(sgf, notes=None, log=print):
    """SGF text from the builder -> SGF text with notes and the folded start position."""
    notes = notes or {}
    root = parse(sgf)
    km = keys(root)
    miss = [k for k in notes.get('notes', {}) if k not in km]
    for k, t in notes.get('notes', {}).items():
        if k in km:
            add_note(km[k], t)
    if miss:
        log('notes WARN', len(miss), 'notes name nodes that are not in the tree', miss[:5])
    want = notes.get('start', {}).get('fold')
    if os.environ.get('WEIQI_START_FOLD') == '0':   # tests of the plain builder output switch the fold off
        want = 0
    if notes.get('start', {}).get('path'):   # fold exactly this line (reviewed against the video), however many stones it has
        _prefer(root, notes['start']['path'])
        want = len(notes['start']['path'].split('.'))
    if want != 0:
        head = {k: root.props[k] for k in root.order if k in ('GM', 'FF', 'CA', 'SZ', 'KM', 'GN', 'PC', 'AP', 'CP', 'SO')}
        fold_start(root, MIN_STONES if want is None else len(position_after(root, {})) + int(want))
        for k in reversed(list(head)):   # game info stays at the front of the root
            root.order.remove(k)
            root.order.insert(0, k)
    return dump(root)
