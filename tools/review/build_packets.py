"""Build one review packet per joseki group from the final SGF (what the viewer shows) plus the pipeline tree (times).

Writes D:\\tmp\\review\\index.json, packets\\<key>.md, flags\\<key>.json, map\\<key>.json (SGF node id -> tree node id).
Read only on the project and the work folders.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import (PROJ, REV, SERIES, apply_node, ascii_board, from_gtp, gtp, mmss, number, sgf_parse, stone_box)

idx = json.load(open(os.path.join(PROJ, 'data', 'sources', 'chenlintao', 'index.json'), encoding='utf-8-sig'))
plan = json.load(open(os.path.join(PROJ, 'data', 'sources', 'chenlintao', 'plan.json'), encoding='utf-8-sig'))
vinfo = {(v['season'], v['idx']): v for v in idx}
for sub in ('packets', 'flags', 'map', 'frames', 'out'):
    os.makedirs(os.path.join(REV, sub), exist_ok=True)


def safe_name(name):
    return re.sub(r'[\\/:*?"<>|]', '', name)


def live(N, k):
    return sorted([c for c in N[k]['ch'] if not N[c]['dead']], key=lambda c: min(a for a, _, v in N[c]['v']))


SEC = re.compile(r'\n(?=【)')
COORD = re.compile(r'(?<![A-Za-z0-9])([A-HJ-T](?:1[0-9]|[1-9]))(?![0-9A-Za-z])')


def sections(c):
    out = {}
    for s in SEC.split(c):
        m = re.match(r'【([^】]+)】', s)
        h = m.group(1) if m else ''
        body = s[m.end():] if m else s
        key = re.sub(r'\s*@\S+', '', h)
        out.setdefault(key, []).append((h, body.strip()))
    return out


def ai_line(body):
    best = re.search(r'局部最优⟨(\w+)⟩', body)
    side = re.match(r'(.)先', body)
    vids = re.findall(r'视频变化⟨(\w+)⟩:([^\n]*)', body)
    s = 'AI(%s先) 最优%s' % (side.group(1) if side else '?', best.group(1) if best else '?')
    if vids:
        s += '; 老师着法: ' + '; '.join('%s %s' % (m, t.replace('比局部最优', '').strip()) for m, t in vids)
    return s


def build_group(key, name, season, W, vids, sgfpath):
    s = open(sgfpath, encoding='utf-8-sig').read()
    root = sgf_parse(s)
    nodes = number(root)
    N = json.load(open(os.path.join(W, 'g_' + safe_name(name) + '.n.json'), encoding='utf-8'))
    # SGF node -> tree node (same order as orch2.merge; a single start position is folded into the SGF root)
    ch0 = live(N, 0)
    rk = ch0[0] if len(ch0) == 1 and N[ch0[0]]['mv'] is None else 0
    mp = {}
    bad_map = []
    st = [(root, rk)]
    while st:
        sn, k = st.pop()
        sn['k'] = k
        mp[sn['id']] = k
        ch = live(N, k) if k is not None else []
        if len(ch) != len(sn['c']):
            bad_map.append(sn['id'])
            ch = (ch + [None] * len(sn['c']))[:len(sn['c'])]
        for c, kk in zip(sn['c'], ch):
            st.append((c, kk))
    flags = []
    info = {}

    def flag(nid, kind, msg):
        flags.append({'node': nid, 'kind': kind, 'msg': msg})

    # replay every node, collect problems
    boards = {}
    for nd in nodes:
        up = nd['up']
        bd = [r[:] for r in boards[up['id']]] if up else [[0] * 19 for _ in range(19)]
        inf = apply_node(bd, nd)
        boards[nd['id']] = bd
        info[nd['id']] = inf
        if inf.get('occupied'):
            flag(nd['id'], 'occupied', 'move %s played on an occupied point' % gtp(inf['q']))
        if inf.get('suicide'):
            flag(nd['id'], 'suicide', 'move %s has no liberty (suicide)' % gtp(inf['q']))
        if 'col' in inf and up is not None:
            pinf = info[up['id']]
            if pinf.get('col') == inf['col']:
                flag(nd['id'], 'samecolour', '%s plays twice in a row (%s)' % ('B' if inf['col'] == 1 else 'W', gtp(inf['q'])))
        if nd['p'].get('AB') or nd['p'].get('AW'):
            nstones = sum(1 for y in range(19) for x in range(19) if bd[y][x])
            if nstones >= 30:
                flag(nd['id'], 'bigsetup', 'start position with %d stones' % nstones)
            for c in (1, 2):
                for y in range(17):
                    for x in range(17):
                        if all(bd[y + b][x + a] == c for a in range(3) for b in range(3)):
                            flag(nd['id'], 'block', 'solid 3x3 block of %s at %s (looks like recognition junk)' % ('black' if c == 1 else 'white', gtp((x, y))))
                            break
                    else:
                        continue
                    break
            from common import group as grp
            seen = set()
            for y in range(19):
                for x in range(19):
                    if bd[y][x] and (x, y) not in seen:
                        g, lb = grp(bd, x, y)
                        seen |= g
                        if not lb:
                            flag(nd['id'], 'deadsetup', 'group at %s has no liberty in the start position' % gtp((x, y)))
        mvs_ = [(c['p'].get('B') or c['p'].get('W') or [''])[0] for c in nd['c'] if ('B' in c['p'] or 'W' in c['p'])]
        mvs_ = [m_ for m_ in mvs_ if m_]
        if len(mvs_) != len(set(mvs_)):
            flag(nd['id'], 'dupkids', 'two branches with the same move: %s' % mvs_)
        C = (nd['p'].get('C') or [''])[0]
        secs = sections(C)
        for h, body in secs.get('AI局部评估', []):
            for m, t in re.findall(r'视频变化⟨(\w+)⟩:比局部最优差([\d.]+)目', body):
                if float(t) >= 5:
                    flag(nd['id'], 'bigloss', 'teacher move %s judged %s points worse than the local best' % (m, t))
        for h, body in secs.get('要点与考量', []):
            sub = set()
            q = [(nd, 0)]
            while q:
                x, d = q.pop()
                if d > 40:
                    continue
                for c in x['c']:
                    if info.get(c['id'], {}).get('q') or True:
                        sub.add(c['id'])
                        q.append((c, d + 1))
            sub_pts = set()
            for cid in sub:
                cn = nodes[cid]
                for kk in ('B', 'W'):
                    if kk in cn['p']:
                        from common import pt as ptf
                        qq = ptf(cn['p'][kk][0])
                        if qq:
                            sub_pts.add(qq)
            for t in COORD.findall(body):
                q_ = from_gtp(t)
                if q_ and not bd[q_[1]][q_[0]] and q_ not in sub_pts:
                    flag(nd['id'], 'kpcoord', 'key point note names %s, which is neither on the board nor played later in this line' % t)
    # times from the tree
    def times(nd):
        k = nd.get('k')
        if k is None:
            return ''
        v = N[k]['v']
        if not v:
            return ''
        a, b, vi = v[0]
        return ('v%d' % (vi + 1) if len(vids) > 1 else '') + '@' + mmss(a)

    def mv(nd):
        inf = info[nd['id']]
        fl = [f['kind'] for f in flags if f['node'] == nd['id'] and f['kind'] in ('occupied', 'suicide', 'samecolour')]
        if 'col' in inf:
            s_ = '#%d %s %s %s' % (nd['id'], 'B' if inf['col'] == 1 else 'W', gtp(inf.get('q')), times(nd))
        elif nd['p'].get('AB') or nd['p'].get('AW'):
            s_ = '#%d SETUP %s' % (nd['id'], times(nd))
        else:
            s_ = '#%d (empty root)' % nd['id']
        if inf.get('cap'):
            s_ += ' 提%d' % inf['cap']
        if fl:
            s_ += ' ⚠' + ','.join(fl)
        return s_

    out = []
    vlist = '\n'.join('  视频%d = %s 「%s」 %s, local file %s' % (i + 1, v['bvid'], v['title'], mmss(v['sec']), v['path']) for i, v in enumerate(vids))
    out.append('# %s  [key %s]\n\nVideos (in the SGF, "@v|m:ss" uses v = video number - 1):\n%s\n' % (name, key, vlist))
    if bad_map:
        out.append('NOTE: tree mapping mismatch at SGF nodes %s (times there may be missing)\n' % bad_map[:10])
    fl_sum = {}
    for f in flags:
        fl_sum[f['kind']] = fl_sum.get(f['kind'], 0) + 1
    out.append('Automatic checks: ' + (', '.join('%s x%d' % kv for kv in sorted(fl_sum.items())) or 'none') + '\n')
    for f in flags:
        if f['kind'] not in ('samecolour',):
            out.append('  ⚠ #%d %s: %s' % (f['node'], f['kind'], f['msg']))
    nmoves = sum(1 for i in info.values() if 'col' in i)
    out.append('\nTotal: %d SGF nodes, %d moves, %d leaves.\n' % (len(nodes), nmoves, sum(1 for n in nodes if not n['c'])))
    out.append('Format: each line is one chain of moves without a fork; "#id B D4 v2@3:05" = SGF node id, colour, point, first time it is shown in the video. '
               'Text of a node follows its chain as "#id 【...】". FORK lists the branches; branch labels like S1.b.a give the path.\n')

    def text_lines(nd, ind):
        C = (nd['p'].get('C') or [''])[0]
        res = []
        for sec in SEC.split(C):
            sec = sec.strip()
            if not sec:
                continue
            m = re.match(r'【([^】]+)】', sec)
            h = m.group(1) if m else ''
            if h.startswith('AI局部评估'):
                res.append('%s  #%d %s' % (ind, nd['id'], ai_line(sec[m.end():])))
            elif h.startswith('周边子力影响'):
                res.append('%s  #%d 【周边】%s' % (ind, nd['id'], sec[m.end():].strip()[:120]))
            elif not h and re.fullmatch(r'@\d+\|\d+:\d\d', sec):
                continue
            elif h.startswith('起手局面') or h.startswith('本组起手'):
                res.append('%s  #%d %s' % (ind, nd['id'], sec))
            else:
                res.append('%s  #%d %s' % (ind, nd['id'], sec.replace('\n', ' ')))
        return res

    def emit(nd, label, depth):
        ind = '  ' * min(depth, 8)
        if nd['p'].get('AB') or nd['p'].get('AW'):
            bd = boards[nd['id']]
            out.append('\n%s== %s start position #%d (%s) ==' % (ind, label, nd['id'], times(nd).strip() or 'time ?'))
            out.append('\n'.join(ind + r for r in ascii_board(bd, box=stone_box(bd, 3)).split('\n')))
        seg = [nd]
        while len(seg[-1]['c']) == 1:
            seg.append(seg[-1]['c'][0])
        out.append('%s[%s] %s' % (ind, label, ' | '.join(mv(x) for x in seg)))
        for x in seg:
            out.extend(text_lines(x, ind))
        end = seg[-1]
        if len(end['c']) > 1:
            out.append('%s  FORK at #%d -> %d branches: %s' % (ind, end['id'], len(end['c']), '  '.join(
                '%s) %s' % (chr(97 + i) if i < 26 else str(i), mv(c)) for i, c in enumerate(end['c']))))
            for i, c in enumerate(end['c']):
                emit(c, label + '.' + (chr(97 + i) if i < 26 else str(i)), depth + 1)
        elif not end['c']:
            out.append('%s  (end of line at #%d)' % (ind, end['id']))

    if root['p'].get('AB') or root['p'].get('AW'):
        emit(root, 'S', 0)
    else:
        out.extend(text_lines(root, ''))
        out.append('Root #0 is the empty board; starts:')
        for i, c in enumerate(root['c']):
            emit(c, 'S%d' % (i + 1), 0)
    open(os.path.join(REV, 'packets', key + '.md'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    json.dump(flags, open(os.path.join(REV, 'flags', key + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    json.dump(mp, open(os.path.join(REV, 'map', key + '.json'), 'w'))
    return {'nodes': len(nodes), 'moves': nmoves, 'flags': fl_sum, 'bad_map': len(bad_map)}


def main():
    index = []
    for letter, season, W in SERIES:
        folder = plan['series'][str(season)]
        for gi, (name, idxs) in enumerate(plan['merge'][str(season)]):
            key = '%s%02d' % (letter, gi + 1)
            sgfpath = os.path.join(PROJ, 'data', 'sgf', 'chenlintao', folder, name + '.sgf')
            if not os.path.exists(sgfpath):
                print('NO SGF', key, name)
                continue
            vids = []
            for i in idxs:
                v = vinfo[(season, i)]
                vids.append({'idx': i, 'bvid': v['bvid'], 'title': v['title'], 'sec': v['sec'], 'path': os.path.join(W, 'v', str(i), 'v.mp4')})
            r = build_group(key, name, season, W, vids, sgfpath)
            sz = os.path.getsize(os.path.join(REV, 'packets', key + '.md'))
            index.append({'key': key, 'name': name, 'series': folder, 'season': season, 'work': W, 'sgf': sgfpath, 'videos': vids, 'packet_bytes': sz, **r})
            print(key, name, r, sz)
    json.dump(index, open(os.path.join(REV, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
