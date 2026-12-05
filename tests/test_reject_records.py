"""A retry of rejected videos must ignore the old verdict without throwing the record away."""
import json

import orch2


def _record(tmp_path):
    rj = tmp_path / "b.rej.json"
    rj.write_text(json.dumps({"reasons": ["grid lines do not line up"]}), encoding="utf-8")
    return rj


def test_old_verdict_is_reported_by_default(tmp_path, monkeypatch):
    monkeypatch.delenv("WEIQI_RETRY_REJECTED", raising=False)
    rj = _record(tmp_path)
    assert orch2.rejected(str(tmp_path / "b.json")) == "grid lines do not line up"
    assert rj.exists()


def test_retry_ignores_the_verdict_and_keeps_the_record(tmp_path, monkeypatch):
    monkeypatch.setenv("WEIQI_RETRY_REJECTED", "1")
    rj = _record(tmp_path)
    before = rj.read_bytes()
    assert orch2.rejected(str(tmp_path / "b.json")) == ""
    assert rj.read_bytes() == before, "the reasons stay on disk"
