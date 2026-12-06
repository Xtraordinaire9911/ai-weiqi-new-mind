"""tools/sync_private_data.ps1 must never replace a fuller private file with a shorter public one. Throw-away folders only."""
import json
import os
import shutil
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "tools", "sync_private_data.ps1")
PS = shutil.which("powershell")
pytestmark = pytest.mark.skipif(os.name != "nt" or not PS, reason="needs Windows PowerShell")

FULL = "(;GM[1]C[【老师讲解 @BV1|0:07】\n这里黑棋先挡住]MN[old];B[dd])"
STRIPPED = "(;GM[1]C[【老师讲解 @BV1|0:07】\n(讲解文字已省略,按时间点看原视频)]MN[new];B[dd])"
NEW_NOTE = FULL.replace("MN[old]", "MN[new note]")
SGF = "data/sgf/x/甲.sgf"
KP = "pipeline/kp_甲.json"


def put(root, rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode("utf-8"))


def lib(*sgfs):
    return "window.LIB=" + json.dumps([{"id": str(i), "sgf": s} for i, s in enumerate(sgfs)], ensure_ascii=False, separators=(",", ":")) + ";"


def fill(root, sgf, kp):
    put(root, SGF, sgf)
    put(root, "data/library.js", lib(sgf))
    put(root, KP, json.dumps(kp, ensure_ascii=False))


@pytest.fixture
def dirs(tmp_path):
    src, dst, work = tmp_path / "src", tmp_path / "private", tmp_path / "work"
    fill(dst, FULL, {"2": "一", "5": "二"})
    work.mkdir()
    for a in (["init", "-q"], ["remote", "add", "origin", "https://example.invalid/x-data.git"]):
        subprocess.run(["git", "-C", str(dst)] + a, check=True)
    return src, dst, work


def sync(dirs, *extra, work=None):
    src, dst, w = dirs
    return subprocess.run([PS, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", SCRIPT, "-Source", str(src), "-Destination", str(dst),
                           "-WorkDir", str(work or w), "-NoCommit", *extra], capture_output=True)


def state(dst):
    return {p.relative_to(dst).as_posix(): p.read_bytes() for p in dst.rglob("*") if p.is_file() and ".git" not in p.parts}


def test_a_new_note_in_a_full_file_is_copied(dirs):
    fill(dirs[0], NEW_NOTE, {"2": "改", "5": "二", "7": "三"})
    r = sync(dirs)
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(dirs[1])[SGF].decode("utf-8") == NEW_NOTE
    assert "7" in json.loads(state(dirs[1])[KP])


@pytest.mark.parametrize("what", ["sgf", "library", "entries", "kp"])
def test_a_shorter_file_is_refused_and_nothing_at_all_is_written(dirs, what):
    src, dst, _ = dirs
    if what == "entries":
        put(dst, "data/library.js", lib(FULL, FULL.replace("甲", "乙")))
    fill(src, NEW_NOTE, {"2": "改", "5": "二", "7": "三"})
    if what == "sgf":
        put(src, SGF, STRIPPED)
    elif what == "library":
        put(src, "data/library.js", lib(STRIPPED))
    elif what == "entries":
        put(src, "data/library.js", lib(FULL + "老师讲解" + FULL * 2))
    else:
        put(src, KP, json.dumps({"2": "这一条写得很长很长很长很长很长很长"}, ensure_ascii=False))
    before = state(dst)
    r = sync(dirs)
    assert r.returncode == 3, r.stdout + r.stderr
    assert state(dst) == before


def test_the_work_folder_supplies_the_full_key_points(dirs):
    fill(dirs[0], NEW_NOTE, {"2": "一"})
    put(dirs[2], "kp_甲.json", json.dumps({"2": "一", "5": "二", "9": "四"}, ensure_ascii=False))
    assert sync(dirs).returncode == 0
    assert set(json.loads(state(dirs[1])[KP])) == {"2", "5", "9"}


def test_a_missing_work_folder_is_an_error(dirs):
    """The incident: a mistyped work folder was skipped in silence and the short public notes won."""
    fill(dirs[0], NEW_NOTE, {"2": "一"})
    before = state(dirs[1])
    assert sync(dirs, work=dirs[2].parent / "typo").returncode not in (0, 3)
    assert state(dirs[1]) == before


def test_one_named_file_can_be_let_through(dirs):
    fill(dirs[0], NEW_NOTE, {"2": "一"})
    assert sync(dirs, "-AllowShorter", KP.replace("/", "\\")).returncode == 0
    assert set(json.loads(state(dirs[1])[KP])) == {"2"}
