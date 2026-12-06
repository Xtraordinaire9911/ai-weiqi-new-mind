"""Per move notes and the folded start position (pipeline/startnotes.py)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'pipeline'))
import startnotes as sn  # noqa: E402

TOY = '(;GM[1]SZ[19]C[intro](;B[dp];W[cq]C[the 3-3]AN[x];B[dq](;W[cp])(;W[dr]))(;B[pd];W[qc]))'


def test_round_trip_is_exact():
    assert sn.dump(sn.parse(TOY)) == TOY


def test_notes_land_on_their_node_as_section_and_mn():
    out = sn.finish(TOY, {'notes': {'Bdp.Wcq.Bdq': 'block'}, 'start': {'fold': 0}})
    assert ';B[dq]C[【本手讲解】block]MN[block]' in out


def test_start_folds_to_two_stones_and_keeps_other_starts():
    root = sn.parse(sn.finish(TOY, {}))
    assert sn.position_after(root, {}) == {'dp': 'B', 'cq': 'W'}
    assert root.props['PL'] == ['B'] and root.props['AN'] == ['x']
    alt = [k for k in root.kids if k.props.get('N') == ['另一起手']]
    assert len(alt) == 1 and alt[0].props['AE'] == ['cq', 'dp'] and sn.move(alt[0].kids[0]) == ('B', 'pd')


def test_stones_in_different_corners_are_not_a_start():
    root = sn.parse(sn.finish('(;GM[1];B[pd];W[dd];B[dc];W[cc])', {}))
    assert len(sn.position_after(root, {})) == 3


def test_path_picks_the_reviewed_line():
    root = sn.parse(sn.finish('(;GM[1](;B[dp](;W[fq])(;W[gq])))', {'start': {'path': 'Bdp.Wgq'}}))
    assert sn.position_after(root, {}) == {'dp': 'B', 'gq': 'W'}
