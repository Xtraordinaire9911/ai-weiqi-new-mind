"""One AN entry per point, and no score for a teacher move of the side not to move.

Hand written analysis entries and tests/fake_katago.py: no GPU, no model, no video.
"""
import json

import pytest

import analyze2 as an
import orch2
import sgfcheck as sc
from setup_trees import run_analysis, tree
from wqutil import read_json


def cand(move, score, visits=100, forced=False):
    m = {"m": move, "v": visits, "s": score, "wr": 0.5, "p": -1 if forced else 0.2, "pv": [move]}
    if forced:
        m["f"] = 1
    return m


D4, Q16 = orch2.L.index("D") + 15 * orch2.C, orch2.L.index("Q") + 3 * orch2.C   # point indexes as build_tree uses them


# ------------------------------------------------------------------ forced entries of the side not to move

def kept(entries, kids, turn="B"):
    return [(m["m"], m["s"]) for m in orch2.drop_other_colour(entries, kids, turn)]


def test_forced_entry_of_the_other_colour_is_dropped_and_searched_entries_stay():
    entries = [cand("Q3", 3.0), cand("D4", 1.0, visits=9), cand("D4", 9.0, forced=True), cand("Q16", 2.0, forced=True)]
    assert kept(entries, [(D4, "W"), (Q16, "B")]) == [("Q3", 3.0), ("D4", 1.0), ("Q16", 2.0)]


@pytest.mark.parametrize("order", ["BW", "WB"])
def test_both_colours_at_one_point(order):
    """Different variations play the same point with different colours. Older analysis files hold one forced entry per child,
    in the order of the children; newer ones only the entry of the side to move."""
    kids = [(D4, c) for c in order]
    old = [cand("D4", 1.0 if c == "B" else 9.0, forced=True) for c in order]
    assert kept(old, kids) == [("D4", 1.0)]
    assert kept([cand("D4", 1.0, forced=True)], kids) == [("D4", 1.0)]


# ------------------------------------------------------------------ what merge() writes

def merged(toy, N, entries, turn):
    """AN entries and comment of node 1 of the toy tree, whose two children are the teacher's replies."""
    A = {"1": {"turn": turn, "score": 3.0, "wr": 0.5, "cand": entries}}
    nodes, problems = sc.parse(toy.o.merge(N, A, [1], "toy-group"))
    assert not problems
    node = next(n for n in nodes if "AN" in n)
    an_entries = [e.split(":") for e in node["AN"][0].split(";")]
    return {e[0]: float(e[1]) for e in an_entries}, [e[0] for e in an_entries], node["C"][0]


def test_merge_writes_one_entry_per_point_and_the_forced_search_wins(toy):
    first = toy.N[toy.N[1]["ch"][0]]["mv"][0]
    m = toy.o.gtp(first)
    entries = [cand("Q3", 3.0), cand(m, 0.5, visits=8), cand(m, -2.0, forced=True)]   # 8 visits pass the 8% filter
    loss, points, text = merged(toy, toy.N, entries, "W")
    assert points.count(toy.o.sg(first)) == 1
    assert loss[toy.o.sg(first)] == -5.0, "the forced search, not the few visit entry"
    assert "视频变化⟨%s⟩:比局部最优差5.0目" % m in text
    assert text.count("⟨%s⟩-5.0目" % m) == 1 and "⟨%s⟩-2.5目" % m not in text


def test_merge_does_not_score_a_teacher_move_of_the_side_not_to_move(toy):
    N = json.loads(json.dumps(toy.N))
    same, other = N[1]["ch"]
    N[other]["mv"] = [N[other]["mv"][0], "B"]   # one side played elsewhere: Black moves again where White is to move
    s, o = toy.o.gtp(N[same]["mv"][0]), toy.o.gtp(N[other]["mv"][0])
    # an older analysis file holds a forced entry for both; the one for the Black move has the sign of the wrong side
    entries = [cand("Q3", 3.0), cand(s, 1.0, forced=True), cand(o, 9.0, forced=True)]
    loss, points, text = merged(toy, N, entries, "W")
    assert toy.o.sg(N[other]["mv"][0]) not in points
    assert loss[toy.o.sg(N[same]["mv"][0])] == -2.0, "the wrong 9.0 did not become the local best"
    assert "视频变化⟨%s⟩:这是黑棋的着法,这里按白先分析,未评估" % o in text


# ------------------------------------------------------------------ what analyze2 asks the engine

def test_analyze2_does_not_force_a_search_for_the_side_not_to_move(eng):
    """Setup nodes of setup_trees.tree(): node 9 has Black children 10, 11 and a White child 12, node 14 a tie 15 (W), 16 (B)."""
    log = str(eng / "q.log")
    rc, out = run_analysis(eng, tree(), FAKE_QUERY_LOG=log)
    assert rc == 0
    with open(log, encoding="utf-8") as f:
        asked = set(f.read().split())
    assert {"f10", "f11", "f16"} <= asked
    assert not {"f12", "f15"} & asked
    A, N = read_json(out), tree()
    for node, children in (("9", [10, 11]), ("14", [16])):
        forced = [m["m"] for m in A[node]["cand"] if m.get("f")]
        assert forced == [an.gtp(N[c]["mv"][0] % an.C, N[c]["mv"][0] // an.C) for c in children]


# ------------------------------------------------------------------ teacher moves ranked low, local priors

def test_merge_keeps_a_forced_teacher_move_ranked_below_the_first_ten(toy):
    """Incident: AN was cut at the 10 best candidates by score, so 548 of 6211 teacher moves lost their score."""
    first = toy.N[toy.N[1]["ch"][0]]["mv"][0]
    m = toy.o.gtp(first)
    spots = [p for p in ("Q3", "R3", "Q4", "R4", "P3", "P4", "O3", "O4", "S3", "S4", "N3", "N4") if p != m]
    entries = [dict(cand(p, 5.0 - i * 0.1), p=0.001) for i, p in enumerate(spots)] + [cand(m, -4.0, forced=True)]
    loss, points, text = merged(toy, toy.N, entries, "W")
    assert toy.o.sg(first) in points and len(points) == 11
    assert "⟨%s⟩-9.0目(老师走的)" % m in text


def test_merge_writes_priors_as_share_among_local_candidates(toy):
    entries = [dict(cand("Q3", 3.0), p=0.003), dict(cand("R3", 2.0), p=0.001)]
    A = {"1": {"turn": "W", "score": 3.0, "wr": 0.5, "cand": entries}}
    nodes, problems = sc.parse(toy.o.merge(toy.N, A, [1], "toy-group"))
    node = next(n for n in nodes if "AN" in n)
    priors = {e.split(":")[0]: e.split(":")[2] for e in node["AN"][0].split(";")}
    assert priors == {"pq": "0.75", "qq": "0.25"}   # Q3, R3


def test_merge_keeps_a_searched_teacher_move_ranked_below_the_first_ten(toy):
    """The teacher move had enough visits to skip the forced search but ranked 11th: it must still be in AN."""
    first = toy.N[toy.N[1]["ch"][0]]["mv"][0]
    m = toy.o.gtp(first)
    spots = [p for p in ("Q3", "R3", "Q4", "R4", "P3", "P4", "O3", "O4", "S3", "S4", "N3", "N4") if p != m]
    entries = [cand(p, 5.0 - i * 0.1) for i, p in enumerate(spots)] + [cand(m, -4.0)]
    loss, points, text = merged(toy, toy.N, entries, "W")
    assert toy.o.sg(first) in points
