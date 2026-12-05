"""Regroup and rename groups of series 1500387 after the review. Renames every cache file of a renamed group, and gives a
group split off another one a copy of the parent's key point notes and treefix (both find their nodes by position).

  python regroup.py [--dry-run]
"""
import json
import os
import re
import shutil
import sys

PROJ = r'D:\workspace\fun\Weiqi\Weiqi_AI\josekiapp'
W = r'D:\tmp\work'
PLAN = os.path.join(PROJ, 'data', 'sources', 'chenlintao', 'plan.json')
DRY = '--dry-run' in sys.argv
RENAME = {
    '小目-小飞挂-三间低夹': '小目-小飞挂-三间低夹与三间高夹',
    '小目-高挂-妖刀': '小目-高挂-妖刀与三间高夹',
}
SPLIT = {   # parent: (videos that stay, new group, its videos)
    '星位-点三三': ([20, 21, 22, 23], '星位-托角与一间高挂', [19]),
}
CACHE = ['g_{}.n.json', 'g_{}.a2.json', 'kp_{}.json', 'kpin_{}.json', 'kpin_{}.meta.json', 'summary_{}.md', 'treefix_{}.json',
         'status_{}.json', 'fixlog_{}.json']
safe = lambda n: re.sub(r'[\\/:*?"<>|]', '', n)


def mv(a, b):
    print('rename', a, '->', b)
    if not DRY:
        os.replace(a, b)


def copy_kp(d):
    """Key point notes for a group split off its parent.

    Fix: the copy used to drop _meta, so check_kp had no position keys, saw parent node ids that did not fit the new
    tree and marked all notes stale. Keep _meta: its tree_fp no longer matches, so check_kp remaps the notes by position.
    """
    return dict(d)


def main():
    plan = json.load(open(PLAN, encoding='utf-8-sig'))
    merge = plan['merge']['1500387']
    out = []
    for name, idxs in merge:
        if name in SPLIT:
            keep, new, nv = SPLIT[name]
            assert sorted(keep + nv) == sorted(idxs), name
            out.extend([[new, nv], [name, keep]] if min(nv) < min(keep) else [[name, keep], [new, nv]])
            for pat in ('kp_{}.json', 'treefix_{}.json'):   # notes and fixes follow by position; ops whose position is not in the new tree are skipped
                src = os.path.join(W, pat.format(safe(name)))
                if os.path.exists(src):
                    print('copy', src, '->', pat.format(safe(new)))
                    if not DRY:
                        d = json.load(open(src, encoding='utf-8'))
                        if pat.startswith('kp_'):
                            d = copy_kp(d)
                        json.dump(d, open(os.path.join(W, pat.format(safe(new))), 'w', encoding='utf-8'), ensure_ascii=False)
        elif name in RENAME:
            new = RENAME[name]
            out.append([new, idxs])
            for pat in CACHE:
                a = os.path.join(W, pat.format(safe(name)))
                if os.path.exists(a):
                    mv(a, os.path.join(W, pat.format(safe(new))))
            sgf = os.path.join(PROJ, 'data', 'sgf', 'chenlintao', plan['series']['1500387'], name + '.sgf')
            if os.path.exists(sgf):
                mv(sgf, os.path.join(os.path.dirname(sgf), new + '.sgf'))
        else:
            out.append([name, idxs])
    plan['merge']['1500387'] = out
    if not DRY:
        json.dump(plan, open(PLAN, 'w', encoding='utf-8-sig'), ensure_ascii=False, indent=1)
    print(len(merge), '->', len(out), 'groups')


if __name__ == '__main__':
    main()
