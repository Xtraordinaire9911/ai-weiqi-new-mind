"""A group split off its parent must keep the parent's key point notes (found by position, not by node id)."""
import os
import sys

import treesync as ts

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools', 'review'))
import regroup  # noqa: E402


def node(i, par, mv, pos):
    return {'id': i, 'par': par, 'mv': mv, 'ch': [], 'dead': False, 'setup': False, 'pos': pos}


def test_split_copy_keeps_notes_by_position():
    parent = [node(0, None, None, 'e'), node(1, 0, [60, 'B'], 'a'), node(2, 0, [61, 'B'], 'b'), node(3, 2, [80, 'W'], 'c')]
    kp = {'2': 'note b', '3': 'note c', '_meta': ts.kp_ident(parent)}
    # the split group only has the second line, so its node ids differ from the parent's
    child = [node(0, None, None, 'e'), node(1, 0, [61, 'B'], 'b'), node(2, 1, [80, 'W'], 'c')]
    notes, status, _, _ = ts.check_kp(child, regroup.copy_kp(kp))
    assert status == 'remapped'
    assert notes == {'1': 'note b', '2': 'note c'}
