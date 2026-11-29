"""Download, CPU work and KataGo work in separate queues, for one or more series, resumable.

Usage: python run_queue.py --series WORKDIR:SEASON [--series WORKDIR:SEASON ...] [--no-cpu] [--partial] [--dry-run]
  e.g. python run_queue.py --series D:\\tmp\\work:1500387 --series OTHER_WORKDIR:2020332

Why: orch2.py builds groups in a fixed order (one slow video holds back every later group, the GPU waits), a throttled
download keeps a worker asleep, and KataGo is started once per group (17..82 s of model loading each time). Here one
engine stays loaded and takes the queries of several groups at once. Engine settings, visits, region and the score
perspective handling are those of analyze2.py, unchanged.

Everything is reused from orch2.py (download, child, rejected, stageB) and analyze2.py (analyze). What is done is decided
by the files on disk (v.mp4, b.json, t.json, g_*.a2.json and .part), so a stopped run continues where it was.
Each series takes the same lock as orch2.py, so the two can never work on one series at the same time.

Env: WEIQI_GPU_GROUPS (3), WEIQI_WINDOW (8 per group), WEIQI_STALL_S (3600), WEIQI_TR_WORKERS (2),
     WEIQI_BOARD_WORKERS (1), WEIQI_DL_ROUNDS (8), WEIQI_MAX_IDX (99), plus everything orch2.py reads.
"""
import argparse
import ctypes
import heapq
import importlib.util
import itertools
import json
import os
import queue
import sys
import threading
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze2                                    # noqa: E402
from treesync import check_analysis, USABLE        # noqa: E402
from wqutil import read_json, setup_stdio, single_instance   # noqa: E402

OrigEngine = analyze2.Engine
MIN_FREE_GB = 3.0   # one engine takes about 2 GB; a 5 GB floor left the queue idle while other programs held the memory


def free_gb():
    if os.name != 'nt':
        return 999.0

    class M(ctypes.Structure):
        _fields_ = [('n', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in 'abcdefg']
    m = M()
    m.n = ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.b / 2 ** 30


def on_battery():
    if os.name != 'nt':
        return False

    class P(ctypes.Structure):
        _fields_ = [('ac', ctypes.c_ubyte), ('flag', ctypes.c_ubyte), ('pct', ctypes.c_ubyte), ('s', ctypes.c_ubyte),
                    ('a', ctypes.c_ulong), ('b', ctypes.c_ulong)]
    p = P()
    ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(p))
    return p.ac == 0


# ---------------------------------------------------------------- one engine shared by several analyze() calls

class SharedEngine:
    """Owns one analysis engine. Answers are routed back to the caller by an id prefix; analyze2.py stays unchanged."""

    def __init__(self, errpath, stall):
        c = analyze2.cfg()
        self.err = open(errpath, 'ab')
        self.eng = OrigEngine(analyze2.engine_cmd(c), self.err, stall)
        self.stall = stall
        self.last = time.time()   # last sign of life: any answer for anyone
        self.dead = False
        self.lock = threading.Lock()
        self.boxes = {}
        self.n = itertools.count()
        threading.Thread(target=self._route, daemon=True).start()

    def _route(self):
        try:
            while True:
                line = self.eng.q.get()   # filled by the reader thread of the original Engine
                if line is None:
                    break
                self.last = time.time()
                try:
                    d = json.loads(line)
                    cid, d['id'] = d['id'].split('|', 1)
                    self.boxes[cid].put(d)
                except (ValueError, KeyError, AttributeError, TypeError):
                    # a crashing engine prints board diagrams on stdout; a bare number parses as json but is no answer
                    print('engine: %s' % line.strip()[:160], file=sys.stderr)
        finally:   # whatever ends this thread, the waiting groups must hear it, or they sit until the stall timeout
            self.dead = True
            for b in list(self.boxes.values()):
                b.put(None)

    def client(self):
        return Client(self, 'c%d' % next(self.n))

    def close(self):
        self.eng.close()
        self.err.close()


class Client:
    """What analyze2.analyze() expects of an Engine: send, get, get_for, close."""

    def __init__(self, shared, cid):
        self.s, self.cid = shared, cid
        self.q = shared.boxes[cid] = queue.Queue()

    def send(self, req):
        with self.s.lock:
            self.s.eng.send(dict(req, id='%s|%s' % (self.cid, req['id'])))
            self.s.last = time.time()

    def get(self, timeout=None):
        wait = max(timeout or 0, self.s.stall)   # other groups are served first sometimes: judge the engine, not this caller
        while True:
            try:
                d = self.q.get(timeout=5)
            except queue.Empty:
                if self.s.dead:   # died before this client existed: no end marker will ever arrive
                    raise analyze2.EngineError('KataGo exited (code %s)' % self.s.eng.p.poll())
                if time.time() - self.s.last > wait:
                    self.s.eng.p.kill()   # our own child, it is hung
                    raise analyze2.EngineError('no answer from KataGo for %d s (stalled?)' % wait)
                continue
            if d is None:
                raise analyze2.EngineError('KataGo exited (code %s)' % self.s.eng.p.poll())
            return d

    def get_for(self, qid, timeout):
        while True:
            d = self.get(timeout)
            if d.get('id') == qid:
                return d

    def close(self):
        self.s.boxes.pop(self.cid, None)


class GpuStage:
    def __init__(self, errpath, groups):
        self.errpath, self.engine, self.report = errpath, None, None
        self.lock = threading.Lock()
        self.stall = float(os.environ.get('WEIQI_STALL_S', '3600'))
        self.todo = queue.Queue()
        analyze2.Engine = lambda cmd, errfile, stall=900: self.get_engine().client()
        self.orig_detect = analyze2.detect_report_as
        analyze2.detect_report_as = self.detect
        self.threads = [threading.Thread(target=self.work, daemon=True) for _ in range(groups)]
        for t in self.threads:
            t.start()

    def get_engine(self):
        with self.lock:
            if self.engine is None or self.engine.dead or self.engine.eng.p.poll() is not None:
                while free_gb() < MIN_FREE_GB:
                    print('waiting: only %.1f GB RAM free, an engine needs %.0f' % (free_gb(), MIN_FREE_GB), file=sys.stderr)
                    time.sleep(60)
                engine = SharedEngine(self.errpath, self.stall)
                client = engine.client()   # score perspective: asked once per engine, before the queue fills up
                try:
                    report = self.orig_detect(client, analyze2.cfg()['config'], lambda s: print(s, file=sys.stderr))
                except BaseException:
                    engine.eng.p.kill()   # our own child; never keep an engine whose score perspective is unknown
                    raise
                finally:
                    client.close()
                self.engine, self.report = engine, report
            return self.engine

    def detect(self, eng, cfg_file, log):
        return self.report

    def work(self):
        while True:
            job = self.todo.get()
            if job is None:
                return
            try:
                job()
            except Exception:
                traceback.print_exc()
            finally:
                self.todo.task_done()

    def close(self):
        for _ in self.threads:
            self.todo.put(None)
        for t in self.threads:
            t.join()
        if self.engine:
            self.engine.close()


# ---------------------------------------------------------------- series, videos, groups

def load_orch(work, season):
    """A private copy of the orch2 module per series (it reads the work dir and season when imported)."""
    os.environ['WEIQI_WORK'], os.environ['WEIQI_SEASON'] = work, str(season)
    spec = importlib.util.spec_from_file_location('orch2_%d' % season, os.path.join(HERE, 'orch2.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def missing_outputs(m, i, repair=True):
    """(stage, output) still to do for video i, board first."""
    d = m.D(i)
    out = []
    for stage, name in (('board', 'b.json'), ('transcribe', 't.json')):
        p = os.path.join(d, name)
        if repair and os.path.exists(p):   # as orch2.py: a half written json is moved aside, so its stage runs again
            m.read_json(p, default=None, quarantine=True)
        if not os.path.exists(p):
            out.append((stage, p))
    return out


class Videos:
    """Download queue (one at a time, a throttled video goes to the back with a delay) feeding board and whisper queues."""

    def __init__(self, keys, mods, cpu=True):
        self.mods, self.state = mods, {}   # key -> True (ready) / False (failed for good)
        self.cond = threading.Condition()
        self.dl, self.board, self.tr = [], queue.Queue(), queue.Queue()
        self.seq = itertools.count()
        for key in keys:
            sid, i = key
            m = mods[sid]
            todo = missing_outputs(m, i)
            if not todo:
                self.done(key, True)
            elif not cpu:
                self.done(key, False)
            elif any(m.rejected(p) for _, p in todo):
                self.done(key, False)   # an earlier verdict, same as orch2.py
            elif os.path.exists(os.path.join(m.D(i), 'v.mp4')):
                self.feed(key)
            else:
                heapq.heappush(self.dl, (0.0, next(self.seq), 0, key))
        n_board = int(os.environ.get('WEIQI_BOARD_WORKERS', '1'))
        n_tr = int(os.environ.get('WEIQI_TR_WORKERS', '2'))
        for target, n in ((self.downloader, 1), (lambda: self.cpu_worker(self.board, 'board'), n_board),
                          (lambda: self.cpu_worker(self.tr, 'transcribe'), n_tr)):
            for _ in range(n):
                threading.Thread(target=target, daemon=True).start()

    def done(self, key, ok):
        with self.cond:
            self.state[key] = ok
            self.cond.notify_all()

    def feed(self, key):
        sid, i = key
        todo = missing_outputs(self.mods[sid], i)
        if not todo:
            self.mods[sid].FAILED.clear(i)
            self.mods[sid].log('A done', i, self.mods[sid].vid[i]['title'])
            self.done(key, True)
        else:
            (self.board if todo[0][0] == 'board' else self.tr).put(key)

    def fail(self, key, stage, why):
        sid, i = key
        m = self.mods[sid]
        m.log('A FAIL', i, '|', stage, '|', why)
        v = m.vid.get(i, {})
        m.FAILED.record(i, bvid=v.get('bvid'), title=v.get('title'), stage=stage, reason=why[:400])
        self.done(key, False)

    def downloader(self):
        tries = int(os.environ.get('WEIQI_DL_ROUNDS', '8'))
        while True:
            if not self.dl:
                return
            when, _, k, key = heapq.heappop(self.dl)
            time.sleep(max(0.0, when - time.time()))   # only reached when every other video is waiting too
            sid, i = key
            m = self.mods[sid]
            m.DL_TRIES = 1   # no sleeping inside the download: the wait is done by putting the video back
            try:
                os.makedirs(m.D(i), exist_ok=True)
                m.download(i)
                self.feed(key)
            except Exception as e:
                if k + 1 >= tries:
                    self.fail(key, 'download', str(e))
                else:
                    wait = min(900, 60 * 3 ** k)
                    m.log('A', i, 'download failed (%s), back in the queue for %ds' % (e, wait))
                    heapq.heappush(self.dl, (time.time() + wait, next(self.seq), k + 1, key))

    def cpu_worker(self, q, stage):
        while True:
            key = q.get()
            sid, i = key
            m = self.mods[sid]
            mp4 = os.path.join(m.D(i), 'v.mp4')
            try:
                if stage == 'board':
                    m.child(stage, [m.PY, os.path.join(HERE, 'board.py'), mp4, os.path.join(m.D(i), 'b.json'), m.FF])
                else:
                    m.child(stage, [m.PY, os.path.join(HERE, 'tr.py'), mp4, os.path.join(m.D(i), 't.json')])
                self.feed(key)
            except Exception as e:
                self.fail(key, stage, str(e))


MERGE = threading.Lock()   # stageB uses module globals, one merge at a time


def analyse_group(m, name, use, idxs):
    safe = m.safe_name(name)
    base = os.path.join(m.W, 'g_' + safe)
    a2 = base + '.a2.json'
    N = read_json(base + '.n.json')
    st, msg = check_analysis(N, read_json(a2, default=None))
    if st not in USABLE:
        if st != 'missing':
            os.replace(a2, a2 + '.stale')
        if on_battery():
            m.log('B WARN running on battery: KataGo may run much slower and the battery drains quickly')
        m.log('B analysing', name)
        rc = analyze2.analyze(N, a2, 220, 100)
        if rc:
            m.log('B WARN analysis exit code', rc, name, '- the checkpoint is kept, run again to continue')
    with MERGE:
        m.stageB(name, use, planned=idxs)


def main():
    setup_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument('--series', action='append', required=True, help='WORKDIR:SEASON')
    ap.add_argument('--no-cpu', action='store_true', help='only analyse groups whose videos are already processed')
    ap.add_argument('--partial', action='store_true', help='also build groups with a failed video')
    ap.add_argument('--dry-run', action='store_true', help='list what is left and stop')
    a = ap.parse_args()
    os.environ.setdefault('WEIQI_MAX_IDX', '99')
    os.environ['NOAN'] = '1'   # stageB must never start its own engine here
    mods, locks, groups = [], [], []
    for sid, spec in enumerate(a.series):
        work, season = spec.rsplit(':', 1)
        m = load_orch(work, int(season))
        mods.append(m)
        if not a.dry_run:
            lock = single_instance(os.path.join(m.W, 'orch2.lock'))
            if lock is None:
                sys.exit('orch2.py or run_queue.py is already working on %s: not starting' % m.W)
            locks.append(lock)
        groups += [(sid, name, idxs) for name, idxs in m.groups()]
    if a.dry_run:
        for sid, name, idxs in groups:
            m = mods[sid]
            miss = [i for i in idxs if missing_outputs(m, i, repair=False)]
            has = os.path.exists(os.path.join(m.W, 'g_%s.a2.json' % m.safe_name(name)))
            if miss or not has:
                print(m.SEASON, name, 'videos to process %s' % miss if miss else '', '' if has else 'no analysis')
        return 0
    videos = Videos(list(dict.fromkeys((sid, i) for sid, _, idxs in groups for i in idxs)), mods, cpu=not a.no_cpu)
    gpu = GpuStage(os.path.join(mods[0].W, 'run_queue_katago.err'), int(os.environ.get('WEIQI_GPU_GROUPS', '3')))
    waiting, queued = list(groups), []
    while waiting:
        with videos.cond:
            ready = [g for g in waiting if all((g[0], i) in videos.state for i in g[2])]
            if not ready:
                videos.cond.wait(30)
                continue
        for g in ready:   # whichever group is complete goes first, no fixed order
            waiting.remove(g)
            sid, name, idxs = g
            m = mods[sid]
            use = [i for i in idxs if videos.state[(sid, i)]]
            if not use or (len(use) < len(idxs) and not a.partial):
                m.log('B skip', name, ': videos not ready', sorted(set(idxs) - set(use)))
                continue
            try:
                with MERGE:
                    m.stageB(name, use, planned=idxs)   # SGF first, without analysis (also writes g_<name>.n.json)
            except Exception:
                m.log('B FAIL', name, traceback.format_exc()[-300:])
                continue
            queued.append(g)
            gpu.todo.put(lambda m=m, name=name, use=use, idxs=idxs: analyse_group(m, name, use, idxs))
    gpu.todo.join()
    gpu.close()
    left = []
    for sid, name, idxs in queued:
        m = mods[sid]
        st = read_json(os.path.join(m.W, 'status_%s.json' % m.safe_name(name)), default={})
        if st.get('analysis', {}).get('status') not in USABLE:
            left.append(name)
    for m in mods:
        m.log('ALL DONE (queue)')
    if left:
        print('%d groups still without analysis (run again to continue): %s' % (len(left), ', '.join(left)))
    return 1 if left else 0


if __name__ == '__main__':
    sys.exit(main())
