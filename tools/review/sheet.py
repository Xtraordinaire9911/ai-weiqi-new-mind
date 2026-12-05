"""Contact sheet: video frames at SGF nodes next to the SGF position, for checking the SGF against the video.

  python D:\\tmp\\review\\tools\\sheet.py KEY NODE [NODE ...]        frames at these SGF node ids (as in the packet, "#12")
  python D:\\tmp\\review\\tools\\sheet.py KEY --at V@M:SS [...]      raw frame(s) of video V at a time (full board, labelled)
  options: --full  show the whole board instead of the corner around the stones
           --box C1:K9  crop every tile (node tiles and --at frames) to this area
  Times may have decimals (1@6:00.6) to look at fractions of a second.

For every node the frame is taken in the middle of the longest interval in which the pipeline saw that position, cropped
to the stones of the SGF position (plus margin), with column letters and row numbers drawn on it. The SGF position for
the same crop is printed as text (X black, O white, x/o = last move). Prints the path of the sheet image(s); open them
with the Read tool. Up to 8 tiles per image.
"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, r'D:\tmp\work')
from common import L, REV, ascii_board, board_at, gtp, load_index, mmss, number, sgf_parse, stone_box  # noqa: E402
import layout  # noqa: E402

FF = r'C:\Users\roger\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe'
CELL = 30


def grab(path, t):
    r = subprocess.run([FF, '-v', 'error', '-ss', '%.2f' % max(0, t), '-i', path, '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'],
                       capture_output=True)
    if r.returncode or not r.stdout:
        return None
    return cv2.imdecode(np.frombuffer(r.stdout, np.uint8), cv2.IMREAD_COLOR)


def geometry(img, cache_key):
    cp = os.path.join(REV, 'layout', cache_key + '.json')
    g = layout.fit_frame(img)
    if g:
        os.makedirs(os.path.dirname(cp), exist_ok=True)
        json.dump({k: g[k] for k in ('x0', 'y0', 'dx', 'dy')}, open(cp, 'w'))
        return g, 'measured'
    if os.path.exists(cp):
        return json.load(open(cp)), 'cached'
    return None, 'none'


def tile(img, g, box, caption):
    x0, y0, x1, y1 = box
    if g is None:
        h, w = img.shape[:2]
        s = 520.0 / max(h, w)
        t = cv2.resize(img, (int(w * s), int(h * s)))
        return label(t, caption + ' (no grid found, whole frame)')
    dx, dy = g['dx'], g['dy']
    px0, py0 = g['x0'] + (x0 - 0.7) * dx, g['y0'] + (y0 - 0.7) * dy
    px1, py1 = g['x0'] + (x1 + 0.7) * dx, g['y0'] + (y1 + 0.7) * dy
    H, W = img.shape[:2]
    a, b, c, d = int(max(0, px0)), int(max(0, py0)), int(min(W, px1)), int(min(H, py1))
    crop = img[b:d, a:c]
    s = CELL / dx
    crop = cv2.resize(crop, (max(1, int(crop.shape[1] * s)), max(1, int(crop.shape[0] * s))), interpolation=cv2.INTER_AREA)
    m = 24   # label margin on every side: letters top and bottom, row numbers left and right
    out = np.full((crop.shape[0] + 2 * m, crop.shape[1] + 2 * m, 3), 255, np.uint8)
    out[m:m + crop.shape[0], m:m + crop.shape[1]] = crop
    for x in range(x0, x1 + 1):
        cx = int((g['x0'] + x * dx - a) * s) + m
        if m <= cx < out.shape[1] - m:
            for yy in (17, out.shape[0] - 6):
                cv2.putText(out, L[x], (cx - 6, yy), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 200), 1, cv2.LINE_AA)
    for y in range(y0, y1 + 1):
        cy = int((g['y0'] + y * dy - b) * s) + m
        if m <= cy < out.shape[0] - m:
            for xx in (1, out.shape[1] - m + 2):
                cv2.putText(out, str(19 - y), (xx, cy + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 200), 1, cv2.LINE_AA)
    return label(out, caption)


def label(t, caption):
    bar = np.full((22, max(t.shape[1], 8 * len(caption)), 3), 255, np.uint8)
    cv2.putText(bar, caption, (2, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
    if bar.shape[1] > t.shape[1]:
        t = np.hstack([t, np.full((t.shape[0], bar.shape[1] - t.shape[1], 3), 255, np.uint8)])
    return np.vstack([bar, t])


def save_sheet(tiles, name):
    paths = []
    for i in range(0, len(tiles), 8):
        part = tiles[i:i + 8]
        rows = [part[j:j + 4] for j in range(0, len(part), 4)]
        rimgs = []
        for r in rows:
            h = max(t.shape[0] for t in r)
            r = [np.vstack([t, np.full((h - t.shape[0], t.shape[1], 3), 255, np.uint8)]) for t in r]
            rimgs.append(np.hstack([np.hstack([t, np.full((h, 6, 3), 255, np.uint8), np.full((h, 4, 3), 90, np.uint8), np.full((h, 6, 3), 255, np.uint8)]) for t in r]))
        w = max(r.shape[1] for r in rimgs)
        rimgs = [np.hstack([r, np.full((r.shape[0], w - r.shape[1], 3), 255, np.uint8)]) for r in rimgs]
        img = np.vstack([np.vstack([r, np.full((8, w, 3), 200, np.uint8)]) for r in rimgs])
        p = os.path.join(REV, 'frames', '%s_%d.jpg' % (name, i // 8))
        cv2.imwrite(p, img, [cv2.IMWRITE_JPEG_QUALITY, 82])
        paths.append(p)
    return paths


def main():
    a = sys.argv[1:]
    full = '--full' in a
    box_arg = None
    if '--box' in a:   # --box C1:K9 crops every tile (also --at frames) to this area
        i = a.index('--box')
        p1, p2 = a[i + 1].upper().split(':')
        from common import from_gtp
        q1, q2 = from_gtp(p1), from_gtp(p2)
        box_arg = (min(q1[0], q2[0]), min(q1[1], q2[1]), max(q1[0], q2[0]), max(q1[1], q2[1]))
        del a[i:i + 2]
    a = [x for x in a if x != '--full']
    key = a[0]
    G = {g['key']: g for g in load_index()}[key]
    vids = G['videos']
    tiles = []
    tag = key + '_' + '-'.join(x.replace('@', 'a').replace(':', '') for x in a[1:6] if x != '--at')
    if len(a) > 1 and a[1] == '--at':
        for spec in a[2:]:
            v, t = spec.split('@')
            v = int(v.lstrip('vV'))
            mm, ss = t.split(':')
            sec = int(mm) * 60 + float(ss)
            img = grab(vids[v - 1]['path'], sec)
            if img is None:
                print('cannot read video %d at %s' % (v, t))
                continue
            g, how = geometry(img, '%s_%d' % (G['season'], vids[v - 1]['idx']))
            tiles.append(tile(img, g, box_arg or (0, 0, 18, 18), 'video %d @%s' % (v, t)))
        for p in save_sheet(tiles, tag):
            print(p)
        return
    root = sgf_parse(open(G['sgf'], encoding='utf-8-sig').read())
    nodes = number(root)
    mp = json.load(open(os.path.join(REV, 'map', key + '.json')))
    N = json.load(open(os.path.join(G['work'], 'g_' + G['name'].translate({ord(c): None for c in '\\/:*?"<>|'}) + '.n.json'), encoding='utf-8'))
    for spec in a[1:]:
        nid = int(spec.lstrip('#'))
        nd = nodes[nid]
        bd, last = board_at(nd)
        box = box_arg or ((0, 0, 18, 18) if full else stone_box(bd, 2))
        k = mp.get(str(nid))
        iv = N[k]['v'] if k is not None else []
        mvp = (nd['p'].get('B') or nd['p'].get('W') or [None])[0]
        desc = '#%d %s' % (nid, ('B ' if 'B' in nd['p'] else 'W ') + gtp(last) if mvp else 'start position')
        print('\n%s  (pipeline saw this position at: %s)' % (desc, ', '.join('v%d %s-%s' % (vi + 1, mmss(x), mmss(y)) for x, y, vi in iv[:6]) or 'unknown'))
        print(ascii_board(bd, last, box))
        if not iv:
            continue
        x, y, vi = max(iv, key=lambda z: z[1] - z[0])
        t = (x + y) / 2
        img = grab(vids[vi]['path'], t)
        if img is None:
            print('  cannot read the frame')
            continue
        g, how = geometry(img, '%s_%d' % (G['season'], vids[vi]['idx']))
        tiles.append(tile(img, g, box, '%s v%d %s' % (desc, vi + 1, mmss(t))))
    for p in save_sheet(tiles, tag):
        print('SHEET', p)


if __name__ == '__main__':
    main()
