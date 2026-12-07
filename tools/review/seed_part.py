"""Before re-running the analysis of a group whose tree was corrected (treefix), keep the answers of the nodes that did not change.

  python seed_part.py KEY [KEY ...] [--dry-run] [--keep-region]

Builds the corrected tree exactly as stageB will (build_tree + apply_treefix of D:\\tmp\\work\\orch2.py), compares it with
the tree the current a2.json was made for (g_<group>.n.json) and writes <a2>.part for the new tree with the old answers
of every branch node whose position, move and region are unchanged. analyze2.py resumes from that file and only asks
KataGo the rest. Forced teacher move entries of children that no longer exist are removed. Nothing is written when
the search region changed (then every query differs), unless --keep-region says the old answers are still good,
e.g. when the region only grew by column T.
"""
import copy
import importlib.util
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, r'D:\tmp\work')
from common import load_index  # noqa: E402

DRY = '--dry-run' in sys.argv


def load_orch(work, season):
    os.environ['WEIQI_WORK'], os.environ['WEIQI_SEASON'], os.environ['WEIQI_MAX_IDX'] = work, str(season), '99'
    spec = importlib.util.spec_from_file_location('orch2_%d' % season, r'D:\tmp\work\orch2.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    keys = [a for a in sys.argv[1:] if not a.startswith('--')]
    idx = {g['key']: g for g in load_index()}
    import analyze2
    from treesync import _idx, tree_fingerprint
    for key in keys:
        G = idx[key] if key in idx else {'work': 'D:/tmp/work', 'season': 1500387, 'name': key}   # a group name works too (after a regroup)
        o = load_orch(G['work'], G['season'])
        name = G['name']
        safe = o.safe_name(name)
        base = os.path.join(G['work'], 'g_' + safe)
        idxs = dict(o.groups())[name]
        Nn = o.build_tree(idxs)
        o.apply_treefix(Nn, name, list(idxs))
        No = json.load(open(base + '.n.json', encoding='utf-8'))
        A = json.load(open(base + '.a2.json', encoding='utf-8'))
        meta = A.get('_meta', {})
        Rn = analyze2.region(Nn)
        if Rn != meta.get('region') and '--keep-region' not in sys.argv:
            print(key, 'region changed %s -> %s: no seed, the whole group is analysed again' % (meta.get('region'), Rn))
            continue
        done = {}
        todo = analyze2.branch_nodes(Nn)
        for i in todo:
            if i >= len(No) or No[i]['dead'] or No[i]['pos'] != Nn[i]['pos'] or list(No[i]['mv'] or []) != list(Nn[i]['mv'] or []):   # build_tree gives tuples, the json lists
                continue
            kids = {(Nn[c]['mv'][0], Nn[c]['mv'][1]) for c in analyze2.live_children(Nn, i) if Nn[c]['mv']}
            for q in ('%d' % i, '%d_0' % i):
                e = A.get(q)
                if not isinstance(e, dict) or 'cand' not in e:
                    continue
                e = copy.deepcopy(e)
                if q == '%d' % i:
                    def keep(m):
                        if not m.get('f'):
                            return True
                        p = _idx(m['m'])   # knows column T, which the row * 18 + col formula gets wrong
                        return (p, e.get('turn')) in kids
                    e['cand'] = [m for m in e['cand'] if keep(m)]
                    # analyze2 looks at the first entry of a point: a few-visit one before the forced one made it ask again and add a second forced entry
                    forced = {m['m'] for m in e['cand'] if m.get('f')}
                    e['cand'] = [m for m in e['cand'] if m.get('f') or m['m'] not in forced]
                done[q] = e
        part = {'tree_fp': tree_fingerprint(Nn), 'visits': meta.get('visits', [220, 100]), 'report_as': meta.get('report_as'), 'done': done}
        reused = len({q.split('_')[0] for q in done})
        print(key, name, 'branch nodes %d, reused %d, to ask %d' % (len(todo), reused, len(todo) - reused))
        if not DRY:
            with open(base + '.a2.json.part', 'w', encoding='utf-8') as f:
                json.dump(part, f)


if __name__ == '__main__':
    main()
