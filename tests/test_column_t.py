"""Column T in the review corrections: the last column has its own point numbers (342 + row)."""
import json
import os
import re
import sys

import orch2
from treesync import pos_key

_path = list(sys.path)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools', 'review'))
import apply_review  # noqa: E402
sys.path[:] = _path   # apply_review puts the live work folder first, which must not shadow pipeline/ in the other tests


def point(name):
    return apply_review.point_index(re.fullmatch(r'([A-HJ-T])(\d{1,2})', name))


def test_point_index_matches_the_pipeline():
    for name in ('A19', 'S1', 'D4', 'T19', 'T6', 'T1'):
        assert orch2.gtp(point(name)) == name


def graft_tree(tmp_path, monkeypatch, flag):
    """Black S6 is captured by white T6. The reader saw no T line, so node 2 is a start without T6, then black plays D4."""
    black, white, t6, d4 = point('S6'), [point(p) for p in ('S7', 'S5', 'R6')], point('T6'), point('D4')
    st = lambda *s: ''.join(sorted('%s%d' % x for x in s))  # noqa: E731
    w = [('W', p) for p in white]
    mk = lambda i, par, mv, pos, ch: {'id': i, 'par': par, 'mv': mv, 'v': [[i, i + 1, 0]], 'ch': ch, 'dead': False, 'setup': not mv, 'n': 0, 'pos': pos}  # noqa: E731
    N = [mk(0, None, None, '', [1, 2]), mk(1, 0, None, st(('B', black), *w), []), mk(2, 0, None, st(*w), [3]),
         mk(3, 2, [d4, 'B'], st(('B', d4), *w), [])]
    op = {'op': 'graft', 'id': 2, 'guard': pos_key(N[2]), 'under': 1, 'guard_under': pos_key(N[1]), 'moves': [[t6, 'W', 9, 1.5]]}
    if flag:
        op['t'] = True
    (tmp_path / 'treefix_g.json').write_text(json.dumps({'ops': [op]}), encoding='utf-8')
    monkeypatch.setattr(orch2, 'W', str(tmp_path))
    orch2.apply_treefix(N, 'g', [9])
    return N, t6


def test_graft_accepts_a_start_read_without_column_t(tmp_path, monkeypatch):
    N, t6 = graft_tree(tmp_path, monkeypatch, True)
    assert N[2]['dead'] and N[3]['par'] == 4 and N[4]['mv'] == [t6, 'W']
    assert 'W%d' % t6 in N[3]['pos']   # the continuation gets the stone too


def test_graft_stays_strict_without_the_flag(tmp_path, monkeypatch):
    N, _ = graft_tree(tmp_path, monkeypatch, False)
    assert not N[2]['dead'] and N[3]['par'] == 2
