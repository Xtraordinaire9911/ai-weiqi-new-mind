"""KataGo analysis of every group of one series, without building SGFs.

Usage: python analyse_only.py WORKDIR SEASON

Only g_<name>.a2.json (and its .part and progress logs) are written: no key point file and no SGF is touched, so the
analysis can run while a decision about those files is still open. The SGFs are merged later by orch2.py or run_queue.py,
which find the cached analysis. Takes the same lock as orch2.py and resumes from the files on disk. Groups above
WEIQI_MAX_IDX (default 49) are left out, as in orch2.py.
"""
import os
import sys

import analyze2
import run_queue
from treesync import USABLE, check_analysis
from wqutil import read_json, setup_stdio, single_instance


def main():
    setup_stdio()
    work, season = sys.argv[1], int(sys.argv[2])
    m = run_queue.load_orch(work, season)
    lock = single_instance(os.path.join(m.W, 'orch2.lock'))   # never run next to orch2.py or run_queue.py on the same folder
    if lock is None:
        sys.exit('orch2.py or run_queue.py is already working on %s: not starting' % m.W)
    todo = []
    for name, _ in m.groups():
        base = os.path.join(m.W, 'g_' + m.safe_name(name))
        if not os.path.exists(base + '.n.json'):
            print('no tree yet:', name, flush=True)
            continue
        N = read_json(base + '.n.json')
        if check_analysis(N, read_json(base + '.a2.json', default=None))[0] not in USABLE:
            todo.append((name, base, N))
    print('%d groups to analyse' % len(todo), flush=True)
    failed = []
    gpu = run_queue.GpuStage(os.path.join(m.W, 'run_queue_katago.err'), int(os.environ.get('WEIQI_GPU_GROUPS', '3')))

    def job(name, base, N):
        rc = analyze2.analyze(N, base + '.a2.json', 220, 100)
        print(name, 'done' if not rc else 'exit code %s' % rc, flush=True)
        if rc:
            failed.append(name)

    for item in todo:
        gpu.todo.put(lambda item=item: job(*item))
    gpu.todo.join()
    gpu.close()
    left = [n for n, b, N in todo if check_analysis(N, read_json(b + '.a2.json', default=None))[0] not in USABLE]
    print('ALL DONE, still without analysis: %s' % (', '.join(left) or 'none'), flush=True)
    return 1 if left or failed else 0


if __name__ == '__main__':
    sys.exit(main())
