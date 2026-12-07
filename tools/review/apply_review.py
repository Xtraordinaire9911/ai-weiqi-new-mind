"""Turn the adjudicated review results and the transcript corrections into pipeline inputs.

  python apply_review.py [--dry-run]

- out/<chunk>_final.json  -> W/treefix_<group>.json (dead / move / text_to, with guards) and edits of W/kp_<group>.json
- tfix/<vid>.json         -> <work>/v/<idx>/t_fix.json (full segment list, same times as t.json)
- report: review_apply_report.json + manual.md (ops that need a human: rename, none, column T, conflicts)
Backups of every kp file it edits go to D:\\tmp\\review\\backup_kp\\.
"""
import glob
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, r'D:\tmp\work')
from common import L, REV, load_index  # noqa: E402
from treesync import pos_key  # noqa: E402

DRY = '--dry-run' in sys.argv
C = 18   # the pipeline's point index is row * 18 + col for A to S, 342 + row for column T


def point_index(m):
    """Pipeline index of a matched point (letter, row number). Column T used to be rejected here."""
    row, col = 19 - int(m.group(2)), L.index(m.group(1))
    return 342 + row if col == C else row * C + col


def safe_name(name):
    return re.sub(r'[\\/:*?"<>|]', '', name)


def wjson(path, obj):
    if DRY:
        return
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def main():
    idx = {g['key']: g for g in load_index()}
    report = {'transcripts': {}, 'groups': {}, 'manual': []}
    # ---- transcripts
    for p in sorted(glob.glob(os.path.join(REV, 'tfix', '*.json'))):
        d = json.load(open(p, encoding='utf-8'))
        vid = d.get('vid') or os.path.basename(p)[:-5]
        season, i = vid.split('_')
        work = next(g['work'] for g in idx.values() if str(g['season']) == season)
        tp = os.path.join(work, 'v', i, 't.json')
        T = json.load(open(tp, encoding='utf-8'))
        fixed = d.get('fixed', {})
        bad = [k for k in fixed if not k.isdigit() or int(k) >= len(T)]
        if bad:
            report['manual'].append({'vid': vid, 'problem': 'segment indexes out of range %s' % bad[:5]})
        out = [dict(s) for s in T]
        n = 0
        for k, t in fixed.items():
            if k.isdigit() and int(k) < len(T) and isinstance(t, str) and t.strip():
                out[int(k)]['t'] = t
                n += 1
        wjson(os.path.join(work, 'v', i, 't_fix.json'), out)
        report['transcripts'][vid] = {'segments': len(T), 'changed': n, 'unclear': len(d.get('unclear', []))}
    # ---- tree and key point fixes
    finals = []
    for p in sorted(glob.glob(os.path.join(REV, 'out', '*_final.json')) + glob.glob(os.path.join(REV, 'coverage', '*_final.json'))):   # main review + coverage audit
        d = json.load(open(p, encoding='utf-8'))
        for f in d.get('confirmed', []):
            f['_chunk'] = d.get('chunk') or os.path.basename(p).split('_')[0]
            f.setdefault('key', d.get('key'))
            finals.append(f)
    by = {}
    for f in finals:
        by.setdefault(f['key'], []).append(f)
    os.makedirs(os.path.join(REV, 'backup_kp'), exist_ok=True)
    for key, fs in sorted(by.items()):
        if key not in idx:
            report['manual'].append({'key': key, 'problem': 'unknown group key', 'findings': len(fs)})
            continue
        G = idx[key]
        W, safe = G['work'], safe_name(G['name'])
        N = json.load(open(os.path.join(W, 'g_' + safe + '.n.json'), encoding='utf-8'))
        mp = json.load(open(os.path.join(REV, 'map', key + '.json')))
        ops, kp_edits, rep = {}, {}, {'findings': len(fs), 'ops': 0, 'kp': 0, 'manual': 0}
        for f in fs:
            fx = f.get('fix') or {}
            op = fx.get('op')
            sid = fx.get('node', f.get('node'))
            k = mp.get(str(sid))
            if op in ('rename', 'none') or k is None or (op in ('delete', 'move', 'text_to') and k == 0):
                report['manual'].append({'key': key, 'node': sid, 'kind': f.get('kind'), 'fix': fx, 'evidence': f.get('evidence', '')[:400]})
                rep['manual'] += 1
                continue
            if op == 'kp':
                kp_edits[str(k)] = fx.get('text', '')
                continue
            if op == 'delete':
                new = {'op': 'dead', 'id': k, 'guard': pos_key(N[k])}
            elif op == 'move':
                m = re.fullmatch(r'([A-HJ-T])(\d{1,2})', (fx.get('point') or '').upper())
                col = (fx.get('colour') or '').upper()[:1]
                if not m or col not in 'BW' or not col or not 1 <= int(m.group(2)) <= 19:
                    report['manual'].append({'key': key, 'node': sid, 'kind': f.get('kind'), 'fix': fx, 'problem': 'move not representable (bad point or colour)', 'evidence': f.get('evidence', '')[:400]})
                    rep['manual'] += 1
                    continue
                p = point_index(m)
                new = {'op': 'move', 'id': k, 'mv': [p, col], 'guard': pos_key(N[k])}
            elif op == 'label':
                txt = str(fx.get('text', '')).strip()
                if not txt:
                    continue
                new = {'op': 'label', 'id': k, 'guard': pos_key(N[k]), 'text': txt[:24]}
            elif op in ('append', 'graft', 'insert'):
                mvs, ok = [], True
                for mv in fx.get('moves') or []:
                    m = re.fullmatch(r'([A-HJ-T])(\d{1,2})', str(mv.get('point', '')).upper())
                    col = str(mv.get('colour', '')).upper()[:1]
                    at = re.fullmatch(r'v?(\d+)@(\d+):(\d+(?:\.\d+)?)', str(mv.get('at', '')).strip())
                    if not m or col not in ('B', 'W') or not 1 <= int(m.group(2)) <= 19 or not at:
                        ok = False
                        break
                    vn = int(at.group(1))
                    if not 1 <= vn <= len(G['videos']):
                        ok = False
                        break
                    mvs.append([point_index(m), col, G['videos'][vn - 1]['idx'], int(at.group(2)) * 60 + float(at.group(3))])   # video by its index.json idx, so a regrouping cannot point to another video
                if not ok or (op in ('append', 'insert') and not mvs):
                    report['manual'].append({'key': key, 'node': sid, 'fix': fx, 'problem': 'moves not usable (point, colour or time)'})
                    rep['manual'] += 1
                    continue
                if op in ('append', 'insert'):
                    new = {'op': op, 'id': k, 'guard': pos_key(N[k]), 'moves': mvs}
                else:
                    ku = mp.get(str(fx.get('under')))
                    if ku is None:
                        report['manual'].append({'key': key, 'node': sid, 'fix': fx, 'problem': 'graft target unknown'})
                        rep['manual'] += 1
                        continue
                    new = {'op': 'graft', 'id': k, 'guard': pos_key(N[k]), 'under': ku, 'guard_under': pos_key(N[ku]), 'moves': mvs}
            elif op == 'text_to':
                k2 = mp.get(str(fx.get('to')))
                if k2 is None:
                    report['manual'].append({'key': key, 'node': sid, 'fix': fx, 'problem': 'target node unknown'})
                    rep['manual'] += 1
                    continue
                new = {'op': 'text_to', 'id': k, 'to': k2, 'guard': pos_key(N[k]), 'guard_to': pos_key(N[k2])}
            else:
                report['manual'].append({'key': key, 'node': sid, 'fix': fx, 'problem': 'unknown op'})
                continue
            slot = k if new['op'] in ('dead', 'move') else (k, 'label') if new['op'] == 'label' else (k, new['op'], len(ops))   # several appends or text moves on one node are fine
            old = ops.get(slot)
            if old and old['op'] != new['op']:
                keep = old if old['op'] == 'dead' else new if new['op'] == 'dead' else new
                report['manual'].append({'key': key, 'node': sid, 'problem': 'two ops on one node, kept %s' % keep['op'], 'ops': [old, new]})
                new = keep
            ops[slot] = new
        if ops:
            tf = os.path.join(W, 'treefix_' + safe + '.json')
            cur = json.load(open(tf, encoding='utf-8')) if os.path.exists(tf) else {'ops': []}
            have = {json.dumps(o, sort_keys=True) for o in cur['ops']}
            cur['ops'] += [o for o in ops.values() if json.dumps(o, sort_keys=True) not in have]
            order = {'move': 0, 'insert': 0, 'append': 1, 'graft': 2, 'dead': 3, 'text_to': 4, 'label': 5}   # a graft must see its subtree alive; moves first so appends play on the corrected line
            cur['ops'].sort(key=lambda o: order.get(o['op'], 9))
            cur['source'] = 'D:\\tmp\\review (adjudicated review against the videos)'
            wjson(tf, cur)
            rep['ops'] = len(ops)
        if kp_edits:
            kpf = os.path.join(W, 'kp_' + safe + '.json')
            KP = json.load(open(kpf, encoding='utf-8')) if os.path.exists(kpf) else {}
            if not DRY and os.path.exists(kpf):
                shutil.copy2(kpf, os.path.join(REV, 'backup_kp', os.path.basename(kpf)))
            for k, t in kp_edits.items():
                if t.strip():
                    KP[k] = t.strip()
                else:
                    KP.pop(k, None)
            wjson(kpf, KP)
            rep['kp'] = len(kp_edits)
        report['groups'][key] = rep
    wjson(os.path.join(REV, 'review_apply_report.json'), report)
    lines = ['# Needs a human decision\n']
    for m in report['manual']:
        lines.append('- %s' % json.dumps(m, ensure_ascii=False))
    if not DRY:
        open(os.path.join(REV, 'manual.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print(json.dumps({'transcripts': len(report['transcripts']), 'groups': report['groups'], 'manual': len(report['manual'])}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
