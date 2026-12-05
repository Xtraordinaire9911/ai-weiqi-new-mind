"""Board recognition for a PHOTOGRAPHED board (still camera looking down, stones placed by hand).

Usage: board_photo.py video.mp4 out.json ["x1,y1 x2,y2 x3,y3 x4,y4"]

The optional argument gives the four outermost grid crossings in frame pixels (top left, top right, bottom right,
bottom left), as one quoted argument or four separate ones. Without it the wooden board is searched for. In both
cases the corners are only a start value: the homography is fitted to the grid lines themselves, and it is fitted
again on every frame, because a hand placed board (or a camera) drifts by many pixels during a lesson.

Output is the format of board.py: [[t_seconds, "<342 chars of . B W>" or null], ...] at 6 fps, index = row*18+col,
row 0 = the top line of the picture, col 0 = the left line. The format has 18 columns, so the right hand line (T)
is appended after them (index 342 + row), as board.py does.

A sample is null when a hand is over the board (a skin coloured patch on it, or any change on the wooden margin,
which an arm has to cross), or when the reading did not stay the same for STABLE consecutive samples. One exception: a position seen without a hand on STABLE-1
samples, which a pointing finger then covers, is kept when the following samples read exactly the same on all 361
points (see confirm). Also writes out.meta.json; a video that cannot be read gets out.rej.json and exit code 3.
"""
import os
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # sibling modules, also under python -I

import numpy as np

import layout
from board import FPS, FfmpegFrames, probe_info
from wqutil import atomic_write_json, find_ffmpeg, setup_stdio

N = 19                     # lines of the board
COLS = 18                  # columns stored in b.json (as board.py)
SAMPLES = 60               # frames spread over the video: calibration and background
CANVAS = 1000              # side of the square the rough board quad is warped to for the line search
STEP = 12                  # samples per grid step in the rectified picture
EDGE = 0.75                # rectified picture reaches this far beyond the outer lines (board margin is about 0.8)
RIM = 0.57                 # beyond this distance from the outer lines no stone reaches: only a hand can change it
DISK = 0.30                # radius (grid steps) of the disk that decides a point
STONE_MIN = 0.62           # share of the disk with stone colour
DOUBT_MIN = 0.40           # between DOUBT_MIN and STONE_MIN the point is unclear and the frame is skipped
BLACK_LUM = int(os.environ.get('WEIQI_PHOTO_BLACK_LUM', '60'))   # wood ~150, black ~0; glossy filmed stones need ~90
WHITE_LUM, WHITE_SAT = 170, 45
CHANGE = 70                # sum of |RGB - background| above this = not the bare margin
SKIN_HUE = 38              # skin: (G-B) below this percent of (R-B). Bare wood is 47..59, hands about 20..35
STABLE = 3                 # identical readings in a row needed (0.5 s)
MARGIN = os.environ.get('WEIQI_PHOTO_MARGIN', '1') != '0'   # 0: skip the margin test (a margin band that reaches the table flickers with the camera drift); skin and STABLE still guard
PARTIAL = os.environ.get('WEIQI_PHOTO_PARTIAL', '1') != '0'   # read the board around a hand that covers part of it
PARTIAL_MAX = 0.35         # ... unless it covers more than this share of the points
SLEEVE = int(os.environ.get('WEIQI_PHOTO_SLEEVE', '0'))   # >0: pixels this much bluer than red count as an arm (light blue sleeve)
SUBTITLES = os.environ.get('WEIQI_PHOTO_SUBTITLES', '0') != '0'   # 1: burned-in yellow subtitles cross the board
EDGE_DOUBT = os.environ.get('WEIQI_PHOTO_EDGE_DOUBT', '1') != '0'   # 0: an unclear point on the outer lines reads empty
MAX_RMS_PX = 1.5           # grid fit
MIN_LINE_SHARE = 0.60      # share of the line samples that must agree with the fitted grid


# ------------------------------------------------------------------ geometry

def apply_h(h, pts):
    p = np.asarray(pts, float)
    q = p @ h[:, :2].T + h[:, 2]
    return q[..., :2] / q[..., 2:]


def solve_h(rows):
    """Homography from linear equations rows @ h = 0 (smallest singular vector)."""
    return np.linalg.svd(np.asarray(rows, float), full_matrices=False)[2][-1].reshape(3, 3)


def four_point_h(src, dst):
    src, dst = np.asarray(src, float), np.asarray(dst, float)
    t = np.array([[1e-3, 0, 0], [0, 1e-3, 0], [0, 0, 1.0]])   # pixel numbers scaled for conditioning
    s, d = apply_h(t, src), apply_h(t, dst)
    rows = []
    for (x, y), (u, v) in zip(s, d):
        rows.append([x, y, 1, 0, 0, 0, -u * x, -u * y, -u])
        rows.append([0, 0, 0, x, y, 1, -v * x, -v * y, -v])
    rows.append([0] * 9)   # keeps the reduced SVD square
    return np.linalg.inv(t) @ solve_h(rows) @ t


def bilinear(img, pts):
    h, w = img.shape[:2]
    x = np.clip(pts[..., 0], 0, w - 1.001)
    y = np.clip(pts[..., 1], 0, h - 1.001)
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = x - x0, y - y0
    if img.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    return ((img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx) * (1 - fy)
            + (img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx) * fy)


def largest_component(mask):
    """Pixel coordinates (x, y) of the largest 4-connected region of a small boolean image."""
    seen = ~mask
    h, w = mask.shape
    best = []
    for sy, sx in zip(*np.nonzero(mask)):
        if seen[sy, sx]:
            continue
        seen[sy, sx] = True
        todo, got = deque([(sy, sx)]), []
        while todo:
            y, x = todo.popleft()
            got.append((x, y))
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < h and 0 <= xx < w and not seen[yy, xx]:
                    seen[yy, xx] = True
                    todo.append((yy, xx))
        if len(got) > len(best):
            best = got
    return np.array(best)


def find_board(img):
    """Rough grid homography (image -> grid) of the wooden board in a hand free picture, or None."""
    k = 4
    small = img[::k, ::k].astype(float)
    r, g, b = small[..., 0], small[..., 1], small[..., 2]
    wood = (r > 120) & (r - b > 60) & (g > 0.55 * r) & (g < 0.88 * r)
    for _ in range(2):   # erode, so that a lid or bowl close to the board is not joined to it
        wood = wood & np.roll(wood, 1, 0) & np.roll(wood, -1, 0) & np.roll(wood, 1, 1) & np.roll(wood, -1, 1)
    pts = largest_component(wood)
    if len(pts) < 0.05 * wood.size:
        return None
    s, d = pts[:, 0] + pts[:, 1], pts[:, 0] - pts[:, 1]
    quad = np.array([pts[s.argmin()], pts[d.argmax()], pts[s.argmax()], pts[d.argmin()]], float)
    quad = (quad + [(-2, -2), (2, -2), (2, 2), (-2, 2)]) * k   # undo the erosion
    square = [(0, 0), (CANVAS, 0), (CANVAS, CANVAS), (0, CANVAS)]
    to_canvas = four_point_h(quad, square)
    yy, xx = np.mgrid[0:CANVAS, 0:CANVAS]
    pic = apply_h(np.linalg.inv(to_canvas), np.stack([xx, yy], -1))
    lum = bilinear(img.astype(np.float32).mean(2), pic)
    dmin, dmax = 0.84 * CANVAS / 18, 0.96 * CANVAS / 18
    band = slice(int(0.1 * CANVAS), int(0.9 * CANVAS))
    comb = []
    for axis in (0, 1):
        dips = layout._dips(np.median(lum[band] if axis == 0 else lum[:, band], axis=axis))
        _, c0, d = layout._coarse(dips, dmin, dmax)   # a rough comb is enough, refine() does the precise fit
        if d <= 0 or len(layout._centres(dips, c0, d)[0]) < layout.MIN_LINES:
            return None
        comb.append((c0, d))
    (x0, dx), (y0, dy) = comb
    fixed = layout._fix_shifts(lum, x0, y0, dx, dy)
    if fixed is None:
        return None
    x0, y0 = fixed
    return np.array([[1 / dx, 0, -x0 / dx], [0, 1 / dy, -y0 / dy], [0, 0, 1.0]]) @ to_canvas


OFFS = np.linspace(-0.3, 0.3, 49)        # search range across a line, grid steps
PROBE_AXIS = np.repeat([0, 1], N * (N - 1))   # 0: lines of constant column, 1: of constant row
PROBE_LINE = np.tile(np.repeat(np.arange(N), N - 1), 2).astype(float)
PROBE_ALONG = np.tile(np.arange(N - 1) + 0.5, 2 * N)   # halfway between two crossings


def probe_grid():
    g = np.empty((len(PROBE_LINE), len(OFFS), 2))
    m = np.arange(len(PROBE_LINE))
    g[m, :, PROBE_AXIS] = PROBE_LINE[:, None] + OFFS[None, :]
    g[m, :, 1 - PROBE_AXIS] = PROBE_ALONG[:, None]
    return g


PROBE = probe_grid()


def refine(lum, h, passes=3):
    """Fit the homography to the grid lines. Returns (h, rms in pixels, share of line samples used).

    Each line is looked for between two crossings; a found point only has to lie ON its line."""
    total, n = len(PROBE_LINE), len(OFFS)
    t = np.array([[1 / 640, 0, -1.0], [0, 1 / 640, -0.5625], [0, 0, 1.0]])
    idx = np.arange(n)[None, :]
    rms, share = 99.0, 0.0
    for _ in range(passes):
        hi = np.linalg.inv(h)
        p = bilinear(lum, apply_h(hi, PROBE))
        base = np.partition(p, 3 * n // 4, axis=1)[:, 3 * n // 4]
        low, at = p.min(1), p.argmin(1)
        w = np.clip(base[:, None] - p - 0.5 * (base - low)[:, None], 0, None) * (np.abs(idx - at[:, None]) <= 4)
        ok = (base - low >= 30) & (at >= 3) & (at <= n - 4) & (w.sum(1) > 0)
        if ok.sum() < 0.4 * total:
            return h, 99.0, float(ok.sum() / total)
        axis, line, along = PROBE_AXIS[ok], PROBE_LINE[ok], PROBE_ALONG[ok]
        m = np.arange(len(line))
        grid = np.empty((len(line), 2))
        grid[m, axis] = line + (w[ok] * OFFS).sum(1) / w[ok].sum(1)
        grid[m, 1 - axis] = along
        pts = apply_h(hi, grid)
        hom = np.c_[apply_h(t, pts), np.ones(len(pts))]
        rows = np.zeros((len(pts), 9))
        for a in (0, 1):
            sel = axis == a
            rows[sel, 3 * a:3 * a + 3] = hom[sel]
            rows[sel, 6:] = -line[sel, None] * hom[sel]
        keep = np.ones(len(pts), bool)
        for limit in (0.15, 0.10, 0.07, 0.05, 0.05):
            if keep.sum() < 0.2 * total:
                return h, 99.0, float(keep.sum() / total)
            h = solve_h(rows[keep]) @ t
            res = apply_h(h, pts)[m, axis] - line
            keep = np.abs(res) < limit
        if not keep.any():
            return h, 99.0, 0.0
        step = np.linalg.norm(apply_h(np.linalg.inv(h), [(10, 9)]) - apply_h(np.linalg.inv(h), [(9, 9)]))
        rms, share = float(np.sqrt(np.mean(res[keep] ** 2)) * step), float(keep.sum() / total)
    return h, rms, share


def corners_of(h):
    return apply_h(np.linalg.inv(h), [(0, 0), (18, 0), (18, 18), (0, 18)])


def good_fit(rms, share):
    return rms <= MAX_RMS_PX and share >= MIN_LINE_SHARE


def first_fit(sample, corners):
    """Start homography: the best of a few sample frames (or of the given corners). Returns (h, rms, share) or None."""
    best = None
    for f in sample[::max(1, len(sample) // 8)]:
        h = four_point_h(corners, [(0, 0), (18, 0), (18, 18), (0, 18)]) if corners is not None else find_board(f)
        if h is None:
            continue
        h, rms, share = refine(f.astype(np.float32).mean(2), h, 5)
        if good_fit(rms, share) and (best is None or share > best[2]):
            best = (h, rms, share)
    return best


class Tracker:
    """Fit the grid on every frame, starting from the previous fit (then from the start fit, then from scratch)."""

    def __init__(self, h0):
        self.h0 = self.h = h0
        self.lost = 0

    def __call__(self, f):
        """(h, rms, share) for this frame, or None when the grid cannot be found."""
        lum = f.astype(np.float32).mean(2)
        for start, passes in ((self.h, 2), (self.h0, 4), (None, 4)):
            if start is None:
                self.lost += 1
                if self.lost % FPS != 1:   # a full search is slow: once a second while the board is lost
                    break
                start = find_board(f)
                if start is None:
                    break
            h, rms, share = refine(lum, start, passes)
            if good_fit(rms, share):
                self.h, self.lost = h, 0
                return h, rms, share
        return None


# ------------------------------------------------------------------ reading

class Reader:
    def __init__(self, size):
        self.w, self.ht = size
        u = np.arange(-EDGE, 18 + EDGE + 1e-9, 1 / STEP)
        uu, vv = np.meshgrid(u, u)
        self.grid = np.stack([uu, vv], -1)
        self.rim = (uu < -RIM) | (uu > 18 + RIM) | (vv < -RIM) | (vv > 18 + RIM)
        r = int(np.ceil(DISK * STEP))
        yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
        m = np.hypot(yy, xx) <= DISK * STEP
        at = np.rint((np.arange(N) + EDGE) * STEP).astype(int)
        self.dy = at[:, None, None] + yy[m][None, None, :]
        self.dx = at[None, :, None] + xx[m][None, None, :]
        self.bg = None

    def rectify(self, f, h):
        """The board seen straight from above: STEP samples per grid step."""
        pic = apply_h(np.linalg.inv(h), self.grid)
        ix = np.clip(np.rint(pic[..., 0]), 0, self.w - 1).astype(int)
        iy = np.clip(np.rint(pic[..., 1]), 0, self.ht - 1).astype(int)
        return f[iy, ix].astype(np.int16)

    @staticmethod
    def colours(v):
        lum = v.sum(-1, dtype=np.int32) / 3
        sat = v.max(-1) - v.min(-1)
        return lum, sat

    @staticmethod
    def skin(v):
        """Pixels with the colour of a hand (redder than wood, between black and white stones in brightness) or of a sleeve."""
        r, g, b = v[..., 0].astype(np.int32), v[..., 1].astype(np.int32), v[..., 2].astype(np.int32)
        total = r + g + b
        hand = (r - b > 30) & (total > 3 * 55) & (total < 3 * 215) & (100 * (g - b) < SKIN_HUE * (r - b))
        if SLEEVE:   # a bright bluish sleeve: wood and stones are never bluer than red by this much
            hand |= (b - r > SLEEVE) & (total > 3 * 120)
        return hand

    def set_background(self, rectified):
        """Bare margin of the board per pixel: median over the rectified samples, skin coloured values left out."""
        stack = np.stack([v[self.rim] for v in rectified]).astype(np.float32)
        stack[self.skin(stack.astype(np.int16))] = np.nan
        known = (~np.isnan(stack[..., 0])).sum(0) >= max(5, len(rectified) // 10)
        stack[:, ~known] = 0
        self.known = known
        self.bg = np.nanmedian(stack, axis=0)

    def hand(self, v):
        """True when a hand (or anything else that does not belong there) is over the board."""
        skin = self.skin(v)
        # inside: a solid skin coloured patch (grid lines and stone shadows are thin, fingers are wide)
        if (box_sum(skin, 5) >= 20).any():
            return True
        if not MARGIN:
            return False
        # margin: stones cannot reach it, the arm has to cross it, so any change counts
        odd = np.zeros(skin.shape, bool)
        odd[self.rim] = skin[self.rim] | (self.known & (np.abs(v[self.rim] - self.bg).sum(-1) > CHANGE))
        return bool((box_sum(odd, 6) >= 10).any())

    @staticmethod
    def black_share(v):
        """Share of each point's disk darker than BLACK_LUM."""
        # black is decided on a 3x3 mean: otherwise the dark grid cross alone fills over a third of an empty disk
        soft = box_sum(np.pad(v.sum(-1, dtype=np.int32), 1, mode='edge'), 3) / 27
        return soft < BLACK_LUM

    def read(self, v):
        """19x19 characters and the number of unclear points."""
        lum, sat = self.colours(v)
        black = self.black_share(v)[self.dy, self.dx].mean(-1)
        white = ((lum > WHITE_LUM) & (sat < WHITE_SAT))[self.dy, self.dx].mean(-1)
        g = np.full((N, N), '.')
        g[black >= STONE_MIN] = 'B'
        g[white >= STONE_MIN] = 'W'
        best = np.maximum(black, white)
        self.doubt = (best >= DOUBT_MIN) & (best < STONE_MIN)
        if not EDGE_DOUBT:   # the shadowed rim of a filmed board darkens the outer lines: there only a clear stone counts
            self.doubt[[0, -1], :] = self.doubt[:, [0, -1]] = False
        return g, int(self.doubt.sum())

    def subtitle(self, v):
        """Points whose disk shows burned-in subtitle text (saturated yellow), N x N bool."""
        r, g, b = v[..., 0].astype(np.int32), v[..., 1].astype(np.int32), v[..., 2].astype(np.int32)
        yellow = (r > 190) & (g > 170) & (b < 110)
        m = yellow[self.dy, self.dx].sum(-1) >= 4
        # the black outline of the letters reaches points with little yellow: a subtitle line masks its whole row
        m[m.any(1)] = True
        return m

    def covered(self, v, reach=2):
        """Points under or within `reach` points of a skin coloured patch (N x N bool)."""
        ys, xs = np.nonzero(box_sum(self.skin(v), 5) >= 20)
        m = np.zeros((N, N), bool)
        if len(ys):
            gx = np.rint((xs + 2) / STEP - EDGE).astype(int)
            gy = np.rint((ys + 2) / STEP - EDGE).astype(int)
            for x, y in set(zip(gx.tolist(), gy.tolist())):
                m[max(0, y - reach):max(0, y + reach + 1), max(0, x - reach):max(0, x + reach + 1)] = True
        return m


def box_sum(m, k):
    c = np.zeros((m.shape[0] + 1, m.shape[1] + 1), np.int32)
    c[1:, 1:] = m.cumsum(0, dtype=np.int32).cumsum(1, dtype=np.int32)
    return c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]


def stable_only(seq, need=STABLE):
    """Keep only runs of at least `need` identical readings; everything else becomes None."""
    out = [None] * len(seq)
    i = 0
    while i < len(seq):
        j = i + 1
        while j < len(seq) and seq[j] == seq[i]:
            j += 1
        if seq[i] is not None and j - i >= need:
            out[i:j] = seq[i:j]
        i = j
    return out


def confirm(clean, pointed, out, need=STABLE, reach=FPS):
    """Rescue a position that was shown for a moment and then pointed at.

    clean[i] = reading of a sample without a hand, pointed[i] = reading of a sample with a hand and no unclear point.
    A clean run of need-1 samples is accepted when samples with a hand within `reach` after it, before any different
    clean reading, read exactly the same and bring the total to `need`. Those samples are kept as well (the finger
    covers no stone in them). A hand sample can only repeat a hand free reading, never introduce one."""
    n, i, saved = len(clean), 0, []
    while i < n:
        j = i + 1
        while j < n and clean[j] == clean[i]:
            j += 1
        s = clean[i]
        if s is not None and j - i == need - 1 and out[i] is None:
            more = []
            for k in range(j, min(n, j + reach)):
                if clean[k] is not None and clean[k] != s:
                    break
                if clean[k] is None and pointed[k] == s:
                    more.append(k)
            if j - i + len(more) >= need:
                for k in list(range(i, j)) + more:
                    out[k] = s
                saved.append(i)
        i = j
    return saved


def dead_groups(s):
    """Groups without a liberty on a 19x19 string (captured stones still lying on the board would show up here)."""
    seen, dead = set(), []
    for p, c in enumerate(s):
        if c == '.' or p in seen:
            continue
        group, todo, libs = {p}, [p], 0
        while todo:
            q = todo.pop()
            r, k = divmod(q, N)
            for rr, kk in ((r - 1, k), (r + 1, k), (r, k - 1), (r, k + 1)):
                if 0 <= rr < N and 0 <= kk < N:
                    n = rr * N + kk
                    if s[n] == '.':
                        libs += 1
                    elif s[n] == c and n not in group:
                        group.add(n)
                        todo.append(n)
        seen |= group
        if not libs:
            dead.append(sorted(group))
    return dead


# ------------------------------------------------------------------ one video

def parse_corners(args):
    nums = [float(x) for x in ' '.join(args).replace(',', ' ').replace(';', ' ').split()]
    if len(nums) != 8:
        raise ValueError('need four corners x,y (top left, top right, bottom right, bottom left), got %d numbers' % len(nums))
    return np.array(nums).reshape(4, 2)


def run(video, out_path, corners=None):
    base = os.path.splitext(out_path)[0]

    def reject(why, stats):
        atomic_write_json(base + '.rej.json', {'reasons': [why], 'stats': stats}, ensure_ascii=False, indent=1)
        print('REJECTED %s: %s' % (video, why), file=sys.stderr)
        return 3

    ff = find_ffmpeg()
    if not ff:
        print('ffmpeg not found (set FFMPEG=path)', file=sys.stderr)
        return 1
    size, dur = probe_info(ff, video)
    if size is None:
        return reject('no video stream found', {})
    src = FfmpegFrames(ff, video, size, dur, legacy=False)
    sample = [np.array(f) for f in src.sample(SAMPLES)]
    if len(sample) < 10:
        return reject('only %d sample frames could be decoded' % len(sample), {})
    start = first_fit(sample, corners)
    if start is None:
        return reject('the 19x19 grid of a wooden board was not found; give the four corner crossings as an argument', {})
    h0, rms, share = start
    cs = corners_of(h0)
    stats = {'size': list(size), 'corners': np.round(cs, 1).tolist(), 'grid_rms_px': round(rms, 2), 'grid_share': round(share, 3)}
    print('corners (TL TR BR BL):', ' '.join('%.1f,%.1f' % tuple(c) for c in cs), '| grid rms %.2f px, %d%% of line samples' % (rms, 100 * share))

    rd = Reader(size)
    track = Tracker(h0)
    views = []
    for f in sample:   # in time order, so the tracker follows the drift
        fit = track(f)
        if fit:
            views.append(rd.rectify(f, fit[0]))
    if len(views) < len(sample) // 2:
        return reject('the grid was found in only %d of %d sample frames' % (len(views), len(sample)), stats)
    rd.set_background(views)

    track = Tracker(h0)
    raw, pointed, why, path, fits = [], [], {'grid': 0, 'hand': 0, 'unclear': 0, 'partial': 0}, [], []
    last = None   # last reading without a hand (N x N)
    for f in src:
        raw.append(None)
        pointed.append(None)
        fit = track(f)
        if fit is None:
            why['grid'] += 1
            continue
        path.append(corners_of(fit[0]))
        fits.append(fit[1:])
        v = rd.rectify(f, fit[0])
        hand = rd.hand(v)
        g, doubt = rd.read(v)
        if SUBTITLES:   # points under subtitle text keep the last clean reading (empty before the first one)
            sub = rd.subtitle(v)
            if sub.any():
                g = np.where(sub, last if last is not None else '.', g)
                rd.doubt &= ~sub
                doubt = int(rd.doubt.sum())
        if hand and PARTIAL and last is not None:
            # a hand over part of the board: the points it covers keep the last clean reading, the rest is read
            cov = rd.covered(v)
            if cov.mean() < PARTIAL_MAX and not (rd.doubt & ~cov).any():
                g = np.where(cov, last, g)
                raw[-1] = ''.join(g.ravel())
                why['partial'] += 1
                continue
        if hand:
            why['hand'] += 1
            if not doubt:
                pointed[-1] = ''.join(g.ravel())
        elif doubt:
            why['unclear'] += 1
        else:
            raw[-1] = ''.join(g.ravel())
            last = g
    if src.rc:
        return reject('ffmpeg exited with code %d: %s' % (src.rc, src.err.strip()[-200:]), stats)
    final = stable_only(raw)
    saved = confirm(raw, pointed, final)

    on_t, dead = [], []
    for i, s in enumerate(final):
        if s is None:
            continue
        if any(s[r * N + N - 1] != '.' for r in range(N)):
            on_t.append(round(i / FPS, 2))
        if dead_groups(s) and (not dead or dead[-1][1] != s):
            dead.append((round(i / FPS, 2), s))
    out = [[i / FPS, None if s is None else ''.join(s[r * N:r * N + COLS] for r in range(N)) + ''.join(s[r * N + COLS] for r in range(N))] for i, s in enumerate(final)]   # the T line after the 342 points (index 342 + row), as board.py
    good = [s for _, s in out if s is not None]
    used_cols = sorted({p % N for s in final if s for p, c in enumerate(s) if c != '.'})
    if path:
        stats.update(drift_px=round(float(np.ptp(np.array(path), axis=0).max()), 1),
                     worst_rms_px=round(max(r for r, _ in fits), 2), worst_share=round(min(q for _, q in fits), 3))
    stats.update(frames=len(out), board_frames=len(good), skipped_grid=why['grid'], skipped_hand=why['hand'], skipped_unclear=why['unclear'], read_around_hand=why['partial'],
                 skipped_unstable=sum(1 for a, b in zip(raw, final) if a is not None and b is None),
                 confirmed_under_finger=[round(i / FPS, 2) for i in saved],
                 stones_max=max((len(s) - s.count('.') for s in good), default=0),
                 columns_used=''.join('ABCDEFGHJKLMNOPQRST'[c] for c in used_cols),
                 frames_with_stone_on_T=len(on_t), times_without_liberty=[t for t, _ in dead])
    if len(good) < 0.1 * len(out) or not stats['stones_max']:
        return reject('only %d of %d samples are usable, at most %d stones seen' % (len(good), len(out), stats['stones_max']), stats)
    atomic_write_json(out_path, out)
    atomic_write_json(base + '.meta.json', stats, indent=1)
    for k in ('frames', 'board_frames', 'read_around_hand', 'skipped_grid', 'skipped_hand', 'skipped_unclear', 'skipped_unstable', 'confirmed_under_finger', 'drift_px', 'stones_max', 'columns_used'):
        print(k, stats.get(k))
    if on_t:
        print('WARNING: stones on column T in %d samples (first at %.1f s); b.json cannot hold them' % (len(on_t), on_t[0]), file=sys.stderr)
    if dead:
        print('WARNING: groups without a liberty at', stats['times_without_liberty'][:10], '(captured stones not yet removed?)', file=sys.stderr)
    return 0


def main(argv=None):
    setup_stdio()
    a = argv if argv is not None else sys.argv
    if len(a) < 3:
        print(__doc__, file=sys.stderr)
        return 1
    return run(a[1], a[2], parse_corners(a[3:]) if len(a) > 3 else None)


if __name__ == '__main__':
    sys.exit(main())
