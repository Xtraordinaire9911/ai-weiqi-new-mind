"""Timeline audit: frames of one video every few seconds next to the SGF node the pipeline matched to that moment.

  python D:\\tmp\\review\\tools\\timeline.py KEY VIDEO [--step 6] [--from M:SS] [--to M:SS] [--box C1:K9] [--full]

VIDEO is the video number inside the group (1 = first). For every sample time it prints which SGF node (id and branch
label, as in the packet) the pipeline saw at that time: "#id" when the position is in the SGF, "pruned" when the
pipeline saw it only briefly and dropped it, "-" when no recognised position covers that time (board hidden, being
changed, or not recognised). The text board of the node is printed when the node changes. The frames are cropped to the
group's area (or --box / --full) with coordinates, 8 per image; open every printed SHEET with the Read tool.
"""
import json
import os
import subprocess
import sys
import tempfile

import cv2

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, r'D:\tmp\work')
from common import REV, ascii_board, board_at, from_gtp, gtp, load_index, mmss, number, pt, sgf_parse  # noqa: E402
from sheet import FF, geometry, grab, label, save_sheet, tile  # noqa: E402


def secs(s):
    m, x = s.split(':')
    return int(m) * 60 + float(x)


def labels(root, nodes):
    lab = {}
    starts = [root] if (root['p'].get('AB') or root['p'].get('AW')) else root['c']
    st = [(c, 'S' if c is root else 'S%d' % (i + 1)) for i, c in enumerate(starts)]
    while st:
        nd, l = st.pop()
        lab[nd['id']] = l
        if len(nd['c']) == 1:
            st.append((nd['c'][0], l))
        else:
            for i, c in enumerate(nd['c']):
                st.append((c, l + '.' + (chr(97 + i) if i < 26 else str(i))))
    return lab


def area(nodes):
    xs, ys = [], []
    for nd in nodes:
        for k in ('AB', 'AW', 'B', 'W'):
            for v in nd['p'].get(k, []):
                q = pt(v)
                if q:
                    xs.append(q[0])
                    ys.append(q[1])
    if not xs:
        return (0, 0, 18, 18)
    xs.sort()
    ys.sort()
    pc = lambda a, p: a[min(len(a) - 1, int(len(a) * p))]
    x0, x1, y0, y1 = max(0, pc(xs, .03) - 2), min(18, pc(xs, .97) + 2), max(0, pc(ys, .03) - 2), min(18, pc(ys, .97) + 2)
    if x0 <= 3:
        x0 = 0
    if y0 <= 3:
        y0 = 0
    if x1 >= 15:
        x1 = 18
    if y1 >= 15:
        y1 = 18
    return (x0, y0, x1, y1)


def main():
    a = sys.argv[1:]
    opt = {}
    for k in ('--step', '--from', '--to', '--box'):
        if k in a:
            i = a.index(k)
            opt[k] = a[i + 1]
            del a[i:i + 2]
    full = '--full' in a
    a = [x for x in a if x != '--full']
    key, vn = a[0], int(a[1])
    G = {g['key']: g for g in load_index()}[key]
    vid = G['videos'][vn - 1]
    vi = vn - 1
    root = sgf_parse(open(G['sgf'], encoding='utf-8-sig').read())
    nodes = number(root)
    lab = labels(root, nodes)
    mp = json.load(open(os.path.join(REV, 'map', key + '.json')))
    inv = {v: int(k) for k, v in mp.items() if v is not None}
    N = json.load(open(os.path.join(G['work'], 'g_' + G['name'].translate({ord(c): None for c in '\\/:*?"<>|'}) + '.n.json'), encoding='utf-8'))
    ivs = []
    for n in N:
        for x, y, v in n['v']:
            if v == vi:
                ivs.append((x, y, n['id'], n['dead']))
    ivs.sort()
    if '--box' in opt:
        p1, p2 = opt['--box'].upper().split(':')
        q1, q2 = from_gtp(p1), from_gtp(p2)
        box = (min(q1[0], q2[0]), min(q1[1], q2[1]), max(q1[0], q2[0]), max(q1[1], q2[1]))
    else:
        box = (0, 0, 18, 18) if full else area(nodes)
    step = float(opt.get('--step', 6))
    t0 = secs(opt['--from']) if '--from' in opt else 0.0
    t1 = secs(opt['--to']) if '--to' in opt else float(vid['sec'])
    times = []
    t = t0
    while t <= t1 + 1e-6:
        times.append(t)
        t += step
    # one accurate seek per sample (the fps filter of ffmpeg shifted the times by several seconds)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(6) as ex:
        imgs = list(ex.map(lambda tt: grab(vid['path'], tt), times))
    tiles, last_node = [], None
    g = None
    for t, img in zip(times, imgs):
        if img is None:
            continue
        gg, how = geometry(img, '%s_%d' % (G['season'], vid['idx']))
        g = gg or g
        hit = [(x, y, k, d) for x, y, k, d in ivs if x - 0.2 <= t <= y + 0.2]
        live = [h for h in hit if not h[3] and h[2] in inv]
        if live:
            k = max(live)[2]
            sid = inv[k]
            nd = nodes[sid]
            mv = nd['p'].get('B') or nd['p'].get('W')
            desc = '#%d %s %s' % (sid, lab.get(sid, ''), (('B ' if 'B' in nd['p'] else 'W ') + gtp(pt(mv[0]))) if mv else 'start')
        elif hit:
            desc, sid = 'pruned (seen briefly, not in SGF)', None
        else:
            desc, sid = '-', None
        print('%s  %s' % (mmss(t), desc))
        if sid is not None and sid != last_node:
            bd, lastmv = board_at(nodes[sid])
            print(ascii_board(bd, lastmv, box))
            last_node = sid
        tiles.append(tile(img, g, box, '%s %s' % (mmss(t), desc[:40])))
    name = '%s_tl_v%d_%s' % (key, vn, mmss(t0).replace(':', ''))
    for p in save_sheet(tiles, name):
        print('SHEET', p)


if __name__ == '__main__':
    main()
