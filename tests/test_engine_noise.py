"""Junk on the engine's stdout (a crashing KataGo prints board diagrams) must not be taken for an answer.

tests/fake_katago.py prints the junk with FAKE_NOISE=1: no GPU, no model.
"""
import analyze2 as an
from fake_katago import NOISE_LINES
from setup_trees import run_analysis, tree
from wqutil import read_json


def test_engine_get_returns_only_objects_as_answers(eng, monkeypatch):
    monkeypatch.setenv("FAKE_NOISE", "1")
    with open(str(eng / "k.err"), "wb") as err:
        engine = an.Engine(an.engine_cmd(an.cfg()), err, stall=30)
        try:
            engine.send(an.selftest_query())
            got = [engine.get() for _ in range(len(NOISE_LINES) + 1)]
        finally:
            engine.close()
    assert all(isinstance(d, dict) for d in got), got
    assert [list(d) for d in got[:-1]] == [["_raw"]] * len(NOISE_LINES)
    assert {"19", '"MoveNum"', "[1, 2]", "null"} <= {d["_raw"] for d in got[:-1]}
    assert got[-1]["id"] == "selftest"


def test_a_noisy_engine_gives_the_same_analysis(eng):
    rc1, clean = run_analysis(eng, tree(), name="clean")
    rc2, noisy = run_analysis(eng, tree(), name="noisy", FAKE_NOISE=1, WEIQI_STALL_S=30)
    assert rc1 == rc2 == 0
    A, B = read_json(clean), read_json(noisy)
    A.pop("_meta"), B.pop("_meta")
    assert A == B
