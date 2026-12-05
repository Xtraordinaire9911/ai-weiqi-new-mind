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
    '无忧角': '小目守角-无忧角',
    '守角-大飞守角与AI推崇守角': '小目守角-二间跳守角(AI推崇)',
    '点角与目外-芈刀大斜': '目外定式-大斜',
    '星位-碰': '小目-星位碰',
    '小目-小飞挂-小飞与小尖': '小目-小飞挂-小飞小尖与尖顶拆二靠压',
    '星位-双飞燕': '星位-双飞燕(含脱先后点三三)',
}
SPLIT = {   # parent: (videos that stay, new group, its videos)
    '星位-小飞挂-单关守角': ([4, 5], '小目守角-单关守角', [45]),
    '星位-小飞挂-大飞守角': ([14], '小目守角-大飞守角', [46]),
    '星位-点三三': ([19, 20, 21, 22, 23], '三三定式', [48]),
}
CACHE = ['g_{}.n.json', 'g_{}.a2.json', 'kp_{}.json', 'kpin_{}.json', 'kpin_{}.meta.json', 'summary_{}.md', 'treefix_{}.json',
         'status_{}.json', 'fixlog_{}.json']
safe = lambda n: re.sub(r'[\\/:*?"<>|]', '', n)


def mv(a, b):
    print('rename', a, '->', b)
    if not DRY:
        os.replace(a, b)


def main():
    plan = json.load(open(PLAN, encoding='utf-8-sig'))
    merge = plan['merge']['1500387']
    out = []
    for name, idxs in merge:
        if name in SPLIT:
            keep, new, nv = SPLIT[name]
            assert sorted(keep + nv) == sorted(idxs), name
            out.append([name, keep])
            out.append([new, nv])
            for pat in ('kp_{}.json', 'treefix_{}.json'):   # notes and fixes follow by position; ops whose position is not in the new tree are skipped
                src = os.path.join(W, pat.format(safe(name)))
                if os.path.exists(src):
                    print('copy', src, '->', pat.format(safe(new)))
                    if not DRY:
                        d = json.load(open(src, encoding='utf-8'))
                        if pat.startswith('kp_'):
                            d.pop('_meta', None)   # the copy is placed by position (check_kp remaps), not by the parent's tree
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
