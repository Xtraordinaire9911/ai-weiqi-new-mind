"""Shared helpers for the review tools (read only on the project data)."""
import json
import os
import re

PROJ = r'D:\workspace\fun\Weiqi\Weiqi_AI\josekiapp'
REV = r'D:\tmp\review'
L = 'ABCDEFGHJKLMNOPQRST'
SERIES = [('d', 1500387, r'D:\tmp\work'), ('t', 2020332, r'D:\tmp\work_s2'), ('b', 249748, r'D:\tmp\work_s3')]


def load_index():
    return json.load(open(os.path.join(REV, 'index.json'), encoding='utf-8'))


def sgf_parse(s):
    """Minimal SGF parser: returns root node {'p': {KEY: [vals]}, 'c': [children]} (first game tree only)."""
    i = 0
    n = len(s)
    key_re = re.compile(r'[A-Za-z]+')

    def props():
        nonlocal i
        p = {}
        while i < n:
            while i < n and s[i] in ' \r\n\t':
                i += 1
            m = key_re.match(s, i)
            if not m:
                break
            k = m.group(0)
            i = m.end()
            vals = []
            while True:
                while i < n and s[i] in ' \r\n\t':
                    i += 1
                if i < n and s[i] == '[':
                    i += 1
                    buf = []
                    while s[i] != ']':
                        if s[i] == '\\':
                            i += 1
                        buf.append(s[i])
                        i += 1
                    i += 1
                    vals.append(''.join(buf))
                else:
                    break
            p.setdefault(k, []).extend(vals)
        return p

    def tree():
        nonlocal i
        i += 1  # '('
        first = prev = None
        while i < n:
            ch = s[i]
            if ch == ';':
                i += 1
                nd = {'p': props(), 'c': []}
                if prev is None:
                    first = nd
                else:
                    prev['c'].append(nd)
                prev = nd
            elif ch == '(':
                prev['c'].append(tree())
            elif ch == ')':
                i += 1
                return first
            else:
                i += 1
        return first

    i = s.index('(')
    return tree()


def number(root):
    """Pre-order ids (#0 = SGF root), children in file order. Sets nd['id'] and nd['up']; returns the list of nodes."""
    out = []
    st = [(root, None)]
    while st:
        nd, up = st.pop()
        nd['id'] = len(out)
        nd['up'] = up
        out.append(nd)
        for c in reversed(nd['c']):
            st.append((c, nd))
    return out


def pt(v):
    if not v or len(v) < 2:
        return None
    x, y = ord(v[0]) - 97, ord(v[1]) - 97
    return (x, y) if 0 <= x < 19 and 0 <= y < 19 else None


def gtp(q):
    return L[q[0]] + str(19 - q[1]) if q else 'pass'


def from_gtp(t):
    t = t.strip().upper()
    if not re.fullmatch(r'[A-HJ-T](1[0-9]|[1-9])', t):
        return None
    return (L.index(t[0]), 19 - int(t[1:]))


def nb(x, y):
    for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
        if 0 <= a < 19 and 0 <= b < 19:
            yield a, b


def group(bd, x, y):
    c = bd[y][x]
    seen = {(x, y)}
    st = [(x, y)]
    libs = set()
    while st:
        a, b = st.pop()
        for e, f in nb(a, b):
            if bd[f][e] == 0:
                libs.add((e, f))
            elif bd[f][e] == c and (e, f) not in seen:
                seen.add((e, f))
                st.append((e, f))
    return seen, libs


def apply_node(bd, nd):
    """Apply setup and move of one node to board bd (list of rows, 0 empty 1 black 2 white).
    Returns dict with move info and problems: occupied, suicide, captured count."""
    info = {}
    for k, c in (('AB', 1), ('AW', 2), ('AE', 0)):
        for v in nd['p'].get(k, []):
            q = pt(v)
            if q:
                bd[q[1]][q[0]] = c
    for k, c in (('B', 1), ('W', 2)):
        if k in nd['p']:
            q = pt(nd['p'][k][0])
            info['col'] = c
            info['q'] = q
            if q is None:
                info['pass'] = True
                return info
            x, y = q
            if bd[y][x]:
                info['occupied'] = bd[y][x]
            bd[y][x] = c
            cap = 0
            for e, f in nb(x, y):
                if bd[f][e] == 3 - c:
                    g, lb = group(bd, e, f)
                    if not lb:
                        for a, b in g:
                            bd[b][a] = 0
                        cap += len(g)
            g, lb = group(bd, x, y)
            if not lb:
                info['suicide'] = True
                for a, b in g:
                    bd[b][a] = 0
            info['cap'] = cap
    return info


def path_to(nd):
    p = []
    while nd is not None:
        p.append(nd)
        nd = nd['up']
    return list(reversed(p))


def board_at(nd):
    bd = [[0] * 19 for _ in range(19)]
    last = None
    for x in path_to(nd):
        inf = apply_node(bd, x)
        if inf.get('q'):
            last = inf['q']
    return bd, last


def ascii_board(bd, last=None, box=None, marks=None):
    """Text board. X black, O white, last move as x/o in brackets-free lower case, '+' star points."""
    x0, y0, x1, y1 = box or (0, 0, 18, 18)
    marks = marks or {}
    lines = ['    ' + ' '.join(L[x] for x in range(x0, x1 + 1))]
    for y in range(y0, y1 + 1):
        row = []
        for x in range(x0, x1 + 1):
            c = bd[y][x]
            if (x, y) in marks:
                ch = marks[(x, y)]
            elif c == 1:
                ch = 'x' if last == (x, y) else 'X'
            elif c == 2:
                ch = 'o' if last == (x, y) else 'O'
            else:
                ch = '+' if (x in (3, 9, 15) and y in (3, 9, 15)) else '.'
            row.append(ch)
        lines.append('%3d ' % (19 - y) + ' '.join(row))
    return '\n'.join(lines)


def stone_box(bd, pad=2):
    xs = [x for y in range(19) for x in range(19) if bd[y][x]]
    ys = [y for y in range(19) for x in range(19) if bd[y][x]]
    if not xs:
        return (0, 9, 9, 18)
    x0, x1, y0, y1 = max(0, min(xs) - pad), min(18, max(xs) + pad), max(0, min(ys) - pad), min(18, max(ys) + pad)
    if x0 <= 3:
        x0 = 0
    if y0 <= 3:
        y0 = 0
    if x1 >= 15:
        x1 = 18
    if y1 >= 15:
        y1 = 18
    return (x0, y0, x1, y1)


def mmss(t):
    t = int(t)
    return '%d:%02d' % (t // 60, t % 60)
