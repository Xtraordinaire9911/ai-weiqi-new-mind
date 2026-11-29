"""The shared engine of run_queue.py: answers are routed to the right group, junk and a dead engine are survived.

Everything runs against tests/fake_katago.py: no GPU, no model, no video.
"""
import os
import sys

import pytest

import analyze2 as an
import run_queue as rq
import treesync as ts
from wqutil import read_json


@pytest.fixture
def gpu_env(eng, monkeypatch):
    """GpuStage replaces two names in analyze2, monkeypatch puts them back. No RAM or lock checks of the real machine."""
    monkeypatch.setattr(an, "Engine", an.Engine)
    monkeypatch.setattr(an, "detect_report_as", an.detect_report_as)
    monkeypatch.setattr(rq, "free_gb", lambda: 999.0)
    return eng


def test_router_survives_noise_and_answers_each_client(eng, monkeypatch):
    monkeypatch.setenv("FAKE_NOISE", "1")
    shared = rq.SharedEngine(str(eng / "k.err"), 30)
    try:
        a, b = shared.client(), shared.client()
        for client in (a, b, a):
            client.send(an.selftest_query())   # the same id from both: the client prefix keeps them apart
        for client in (a, b, a):
            assert client.get_for("selftest", 30)["moveInfos"]
        assert not shared.dead and a.q.empty() and b.q.empty()
    finally:
        shared.close()


def test_router_tells_every_client_when_the_engine_dies(eng, monkeypatch):
    monkeypatch.setenv("FAKE_NOISE", "1")
    monkeypatch.setenv("FAKE_CRASH_AFTER", "1")
    shared = rq.SharedEngine(str(eng / "k.err"), 60)
    try:
        a, waiting = shared.client(), shared.client()
        a.send(an.selftest_query())
        assert a.get_for("selftest", 30)["moveInfos"]
        with pytest.raises(an.EngineError, match="exited"):
            waiting.get(30)
        with pytest.raises(an.EngineError, match="exited"):
            shared.client().get(30)   # joined after the death
    finally:
        shared.close()


def test_a_dead_shared_engine_is_started_again(gpu_env):
    gpu = rq.GpuStage(str(gpu_env / "k.err"), 0)
    first = None
    try:
        first = gpu.get_engine()
        assert gpu.get_engine() is first
        first.eng.p.kill()   # the test's own fake engine
        first.eng.p.wait(timeout=30)
        second = gpu.get_engine()
        assert second is not first and second.eng.p.poll() is None
    finally:
        gpu.close()
        if first:
            first.close()


def test_run_queue_analyses_and_merges_a_group_through_the_shared_engine(toy, gpu_env, monkeypatch):
    monkeypatch.setenv("FAKE_NOISE", "1")
    monkeypatch.setenv("WEIQI_STALL_S", "30")  # run_queue waits an hour by default, too long for a test that goes wrong
    monkeypatch.setenv("NOAN", "")             # main() sets these two, monkeypatch puts the environment back
    monkeypatch.setenv("WEIQI_MAX_IDX", "99")
    monkeypatch.setattr(sys, "argv", ["run_queue.py", "--series", "%s:7" % toy.W, "--no-cpu"])
    assert rq.main() == 0
    A = read_json(os.path.join(toy.W, "g_toy-group.a2.json"))
    assert ts.check_analysis(toy.N, A) == ("ok", "") and A["_meta"]["report_as"] == "BLACK"
    assert A["_meta"]["report_as_source"] == "selftest"
    with open(toy.sgf_file, encoding="utf-8") as f:
        assert "AN[" in f.read()
    assert not os.path.exists(os.path.join(toy.W, "g_toy-pair.a2.json")), "its second video is not processed"
