"""Split the review packets into chunks of about LIMIT bytes for the reviewers; small groups are put together.

Writes D:\\tmp\\review\\chunks\\<chunk>.md and chunks.json [{id, keys, file, bytes, part}].
A big group is cut only between top level branches (lines that start a branch label with at most MAXDEPTH dots).
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import REV, load_index

LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else 75000
os.makedirs(os.path.join(REV, 'chunks'), exist_ok=True)
lab = re.compile(r'^\s*(?:== )?\[?(S\d*(?:\.[a-z0-9]+)*)\]? ')


def cut_points(lines, start):
    pts = []
    for i in range(start, len(lines)):
        m = re.match(r'^(\s*)(== (S\d*(\.[a-z0-9]+)*) start position|\[(S\d*(\.[a-z0-9]+)*)\] )', lines[i])
        if m:
            label = m.group(3) or m.group(5)
            if label.count('.') <= 3:
                # a start-position header and its chain line belong together: cut before the header
                if i > 0 and lines[i - 1].lstrip().startswith('== ') and not m.group(3):
                    continue
                pts.append(i)
    return pts


chunks = []
small = []
small_bytes = 0


def flush_small():
    global small, small_bytes
    if small:
        cid = 'c%02d' % (len(chunks) + 1)
        text = '\n\n'.join(open(os.path.join(REV, 'packets', k + '.md'), encoding='utf-8').read() for k in small)
        open(os.path.join(REV, 'chunks', cid + '.md'), 'w', encoding='utf-8').write(text)
        chunks.append({'id': cid, 'keys': small[:], 'bytes': len(text.encode('utf-8')), 'part': 'whole'})
    small, small_bytes = [], 0


for g in load_index():
    k = g['key']
    p = os.path.join(REV, 'packets', k + '.md')
    b = os.path.getsize(p)
    if b <= LIMIT:
        if small_bytes + b > LIMIT:
            flush_small()
        small.append(k)
        small_bytes += b
        continue
    flush_small()
    lines = open(p, encoding='utf-8').read().split('\n')
    body0 = next(i for i, l in enumerate(lines) if l.startswith('Format:')) + 1
    head = lines[:body0 + 1]
    pts = [p_ for p_ in cut_points(lines, body0 + 1)]
    parts, cur, cur_b, first = [], [], 0, body0 + 1
    bounds = pts + [len(lines)]
    seg_start = first
    for cp in bounds:
        seg = lines[seg_start:cp]
        sb = sum(len(x.encode('utf-8')) + 1 for x in seg)
        if cur and cur_b + sb > LIMIT * 0.9:
            parts.append(cur)
            cur, cur_b = [], 0
        cur.extend(seg)
        cur_b += sb
        seg_start = cp
    if cur:
        parts.append(cur)
    for i, part in enumerate(parts):
        cid = 'c%02d' % (len(chunks) + 1)
        note = ('NOTE: group %s is split into %d chunks; this is part %d of %d. Review only the lines below, but you may look at any node with the tools.\n'
                % (k, len(parts), i + 1, len(parts)))
        text = '\n'.join(head[:body0 + 1]) + '\n' + note + '\n'.join(part) + '\n'
        open(os.path.join(REV, 'chunks', cid + '.md'), 'w', encoding='utf-8').write(text)
        chunks.append({'id': cid, 'keys': [k], 'bytes': len(text.encode('utf-8')), 'part': '%d/%d' % (i + 1, len(parts))})
flush_small()
json.dump(chunks, open(os.path.join(REV, 'chunks.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for c in chunks:
    print(c['id'], c['part'], c['bytes'], ' '.join(c['keys']))
print(len(chunks), 'chunks, max', max(c['bytes'] for c in chunks))
