"""Texture sheets for the female outfits (original art, numpy + scipy only; no PIL in Blender's Python).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/texkit.py -- <tex dir> [--palette=<json>] [sheet ...]

Fitted to the female nomad's shapes: bodice, skirt, scarf, veil, slipper. For anything: trim_sheet (writes "trim": coins, braids, cords, leather
strap, tassels, amber, lace) and the seamless tiles gauze, leather, leather2 (darker, for contrast panels), linen, metal, velvet (MAIN),
cloth_main (rough weave in MAIN), brocade (SECOND with gold vines), pattern (SECOND print), stripe (sash cloth). Sizes: TILE in shapes.py.
More seamless tiles, made only when named: steel (worn plate), mail, straw, fur, scale, hide, wood, wool, wool2, bone (horn, claws), glass, paper; trim2 (the trim sheet with its metal in METAL2);
border (eight embroidered bands on MAIN, SECOND and GOLD, for gear.hem_band). embroidery() makes a sheet for one garment from your own drawing function.
Each writes <name>_col.png (RGBA), <name>_nrm.png, <name>_orm.png (R occlusion, G roughness, B metallic). A tile takes about 10 s, trim 30 s, skirt or scarf 40 s.
--palette: a JSON object that replaces colours, sRGB 0..1, e.g. {"MAIN": [0.10, 0.25, 0.12], "SECOND": [0.45, 0.30, 0.08]}
  MAIN (velvet, skirt, veil, cord), SECOND (hem band, scarf, second gore), BLEND (between them), SHEER (gauze, lace),
  GOLD (all metal on the trim sheet and the embroidery: set it to steel or iron for plain fittings), LEATHER, LINEN, STEEL, and MAIL, METAL2, FUR, STRAW, SCALE, HIDE, WOOD, WOOL, WOOL2, BONE, GLASS, PAPER for the sheets of those names. The light and dark tones follow each colour unless given as <NAME>_HI / <NAME>_LO.
Row 0 of every array is the BOTTOM of the picture (UV v = 0), as Blender stores images.
"""
import json
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

RNG = np.random.default_rng(20261221)

GOLD = np.array([0.60, 0.465, 0.265])
GOLD_HI = np.array([0.88, 0.755, 0.50])
GOLD_LO = np.array([0.17, 0.115, 0.06])
BURG = np.array([0.36, 0.04, 0.095])
BURG_HI = np.array([0.56, 0.12, 0.175])
BURG_LO = np.array([0.165, 0.014, 0.045])
TEAL = np.array([0.045, 0.285, 0.335])
TEAL_HI = np.array([0.13, 0.47, 0.50])
TEAL_LO = np.array([0.01, 0.095, 0.125])
PLUM = np.array([0.29, 0.135, 0.245])
CREAM = np.array([0.80, 0.715, 0.545])
LEATHER = np.array([0.36, 0.205, 0.115])
LINEN = np.array([0.62, 0.55, 0.43])
STEEL = np.array([0.56, 0.57, 0.585])
MAIL = np.array([0.40, 0.40, 0.395]); METAL2 = np.array([0.42, 0.42, 0.43]); FUR = np.array([0.245, 0.170, 0.115]); STRAW = np.array([0.74, 0.58, 0.34]); SCALE = np.array([0.27, 0.165, 0.105])
HIDE = np.array([0.42, 0.31, 0.21]); WOOD = np.array([0.36, 0.23, 0.135]); WOOL = np.array([0.36, 0.30, 0.235]); WOOL2 = np.array([0.20, 0.175, 0.16]); BONE = np.array([0.78, 0.67, 0.48])
GLASS = np.array([0.07, 0.24, 0.20]); PAPER = np.array([0.76, 0.66, 0.49])


def noise(h, w, s, seed, sx=None):
    r = np.random.default_rng(seed).standard_normal((h, w))
    n = gaussian_filter(r, (s, sx or s), mode="wrap")
    return n / (n.std() + 1e-9)


def fbm(h, w, s, seed, octaves=4):
    out = np.zeros((h, w)); amp = 1.0
    for i in range(octaves):
        out += amp * noise(h, w, max(s / 2 ** i, 0.6), seed + i); amp *= 0.55
    return out / out.std()


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    t = np.asarray(t)[..., None]
    return a * (1 - t) + b * t


def ramp(lo, mid, hi, t):
    """t -1..1 around mid."""
    t = np.clip(t, -1, 1)
    return np.where(t[..., None] < 0, lerp(mid, lo, np.clip(-t, 0, 1)), lerp(mid, hi, np.clip(t, 0, 1)))


def normal_map(h, strength, wrap=True):
    m = "wrap" if wrap else "nearest"
    p = np.pad(h, 1, mode=m if wrap else "edge")
    dx = (p[1:-1, 2:] - p[1:-1, :-2]) * 0.5 * strength
    dy = (p[2:, 1:-1] - p[:-2, 1:-1]) * 0.5 * strength
    n = np.dstack([-dx, -dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


class Strokes:
    """Embroidery drawn as strokes: nearest-sample distance, length along the thread and side of it."""

    def __init__(self):
        self.p, self.w, self.t, self.d = [], [], [], []

    def add(self, pts, width):
        pts = np.asarray(pts, float)
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        L = np.concatenate([[0], np.cumsum(seg)])
        n = max(int(L[-1] / 0.7), 3)
        s = np.linspace(0, L[-1], n)
        x = np.interp(s, L, pts[:, 0]); y = np.interp(s, L, pts[:, 1])
        width = np.asarray(width, float)
        w = np.full(n, float(width)) if width.ndim == 0 else np.interp(s / L[-1], np.linspace(0, 1, len(width)), width)
        q = np.column_stack([x, y]); d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
        self.p.append(q); self.w.append(w); self.t.append(s); self.d.append(d)

    def raster(self, h, w):
        """returns mask 0..1, thread height 0..1"""
        P = np.vstack(self.p); W = np.concatenate(self.w); T = np.concatenate(self.t); D = np.vstack(self.d)
        yy, xx = np.mgrid[0:h, 0:w]
        q = np.column_stack([xx.ravel() + 0.5, yy.ravel() + 0.5])
        d, i = cKDTree(P).query(q, distance_upper_bound=W.max() + 2, workers=-1)
        ok = np.isfinite(d)
        mask = np.zeros(h * w); hgt = np.zeros(h * w)
        ii = i[ok]; dd = d[ok]; ww = W[ii]
        e = q[ok] - P[ii]; side = D[ii][:, 0] * e[:, 1] - D[ii][:, 1] * e[:, 0]
        mask[ok] = np.clip(ww - dd + 0.5, 0, 1)
        dome = np.sqrt(np.clip(1 - (dd / (ww + 0.5)) ** 2, 0, 1))
        twist = 0.5 + 0.5 * np.sin(2 * np.pi * (T[ii] / 5.2 + side / (ww + 0.5) * 0.45))
        hgt[ok] = dome * (0.62 + 0.38 * twist)
        return mask.reshape(h, w), hgt.reshape(h, w)


def spiral(cx, cy, r, a0, turns, hand=1, n=60):
    """curl that starts on the rim at angle a0 and winds in"""
    t = np.linspace(0, 1, n)
    rr = r * (1 - 0.86 * t ** 0.85)
    a = a0 + hand * turns * 2 * np.pi * t
    return np.column_stack([cx + rr * np.cos(a), cy + rr * np.sin(a)])


def leaf(st, x, y, ang, ln, wd):
    t = np.linspace(0, 1, 14)
    bend = 0.25 * np.sin(np.pi * t) * ln * 0.35
    c, s = np.cos(ang), np.sin(ang)
    px = x + c * t * ln - s * bend; py = y + s * t * ln + c * bend
    st.add(np.column_stack([px, py]), [0.15 * wd, 0.8 * wd, wd, 0.7 * wd, 0.1 * wd])


def scroll_band(st, x0, x1, yc, amp, period, th):
    """running vine with a curl and leaves in every half wave"""
    n = int(round((x1 - x0) / period)); period = (x1 - x0) / n
    x = np.linspace(x0, x1, n * 40)
    st.add(np.column_stack([x, yc + amp * 0.55 * np.sin(2 * np.pi * (x - x0) / period)]), th)
    for k in range(2 * n):
        up = 1 if k % 2 == 0 else -1
        cx = x0 + (k + 0.5) * period / 2
        r = amp * 0.62
        st.add(spiral(cx, yc - up * amp * 0.18, r, np.pi * (0.5 if up > 0 else 1.5), 1.35, up), [th, th, th * 0.7])
        leaf(st, cx + r * 0.75, yc + up * amp * 0.5, up * 0.9, amp * 0.55, th * 1.7)
        leaf(st, cx - r * 0.85, yc - up * amp * 0.62, np.pi + up * 0.7, amp * 0.42, th * 1.5)


def plant(st, x, y, hgt, flip, th, lean=0.0):
    """a rising scroll plant with paired curls, as on a bodice cup"""
    t = np.linspace(0, 1, 60)
    stem = np.column_stack([x + flip * (lean * t + 0.10 * np.sin(t * 5.0) * (1 - t * 0.3)) * hgt, y + t * hgt])
    st.add(stem, [th * 1.2, th, th * 0.7])
    for i, (u, side, r) in enumerate([(0.16, 1, 0.17), (0.24, -1, 0.15), (0.42, 1, 0.145), (0.52, -1, 0.135),
                                      (0.68, 1, 0.11), (0.78, -1, 0.10)]):
        k = int(u * 59); sx, sy = stem[k]; R = r * hgt; s = side * flip
        cx, cy = sx + s * R * 1.15, sy + R * 0.55
        st.add(spiral(cx, cy, R, np.pi if s > 0 else 0.0, 1.4, -s), [th, th, th * 0.65])
        st.add([[sx, sy - R * 0.35], [sx + s * R * 0.08, sy + R * 0.1], [cx - s * R, cy]], th)
        leaf(st, cx + s * R * 0.7, cy + R * 0.7, np.pi / 2 - s * 0.7, R * 0.9, th * 1.8)
        leaf(st, cx + s * R * 0.9, cy - R * 0.4, -s * 0.5 + (0 if s > 0 else np.pi), R * 0.8, th * 1.6)
    for a in (-0.7, -0.25, 0.25, 0.7):
        leaf(st, stem[-1, 0], stem[-1, 1], np.pi / 2 + a, hgt * 0.12, th * 1.7)


def gold_thread(hgt, seed):
    t = (hgt - 0.55) * 1.7 + 0.12 * noise(*hgt.shape, 9, seed)
    return ramp(GOLD_LO, GOLD, GOLD_HI, t)


def save(img, path, alpha=False):
    import bpy
    h, w = img.shape[:2]
    if img.shape[2] == 3:
        img = np.dstack([img, np.ones((h, w))])
    im = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    im.alpha_mode = "CHANNEL_PACKED"
    im.pixels.foreach_set(np.clip(img, 0, 1).astype(np.float32).ravel())
    im.filepath_raw = path; im.file_format = "PNG"; im.save()
    bpy.data.images.remove(im)
    print("tex", os.path.basename(path), w, h)


def write(d, name, col, nrm, occ, rough, metal):
    save(col, f"{d}/{name}_col.png")
    save(nrm, f"{d}/{name}_nrm.png")
    save(np.dstack([occ, rough, metal]), f"{d}/{name}_orm.png")


# ---------------------------------------------------------------- trim sheet

def polar(n):
    c = (np.arange(n) + 0.5) / n * 2 - 1
    x, y = np.meshgrid(c, c)
    return x, y, np.hypot(x, y), np.arctan2(y, x)


def coin(n, kind, seed):
    x, y, r, a = polar(n)
    h = np.zeros((n, n))
    h += 0.55 * sstep(0.84, 0.88, r) * (1 - sstep(0.97, 1.0, r))              # rim
    beads = 0.5 + 0.5 * np.cos(a * 34)
    h += 0.34 * np.exp(-((r - 0.76) / 0.035) ** 2) * sstep(0.35, 0.75, beads)    # pearl ring
    if kind == 0:      # eight-petal star
        pet = np.abs(np.cos(a * 4)) ** 0.7
        h += 0.42 * sstep(0.0, 0.10, 0.60 * pet + 0.06 - r)
        h -= 0.20 * np.exp(-((np.abs(np.sin(a * 4))) / 0.10) ** 2) * (r < 0.56)
        h += 0.35 * np.sqrt(np.clip(1 - (r / 0.17) ** 2, 0, 1))
    elif kind == 1:    # crescent and rays
        cres = (r < 0.44) & (np.hypot(x - 0.17, y - 0.05) > 0.36)
        h += 0.45 * gaussian_filter(cres.astype(float), n * 0.007)
        h += 0.30 * np.exp(-((r - 0.59) / 0.075) ** 2) * sstep(0.2, 0.7, np.cos(a * 16))
        h += 0.35 * np.sqrt(np.clip(1 - (np.hypot(x - 0.22, y - 0.05) / 0.10) ** 2, 0, 1))
    else:              # script-like bars round a knot
        h += 0.28 * np.exp(-((r - 0.58) / 0.06) ** 2) * (np.sin(a * 11 + 3 * np.sin(a * 5)) > -0.1)
        kn = np.abs(np.sin(3 * a + 7 * r))
        h += 0.38 * sstep(0.45, 0.8, kn) * (r < 0.44)
    h = gaussian_filter(h, n / 512 * 1.6)
    wear = fbm(n, n, n / 14, seed)
    h += 0.030 * wear
    return h, wear


def medallion(n, seed):
    x, y, r, a = polar(n)
    h = 0.5 * np.exp(-((r - 0.93) / 0.045) ** 2)
    h += 0.45 * np.exp(-((r - 0.80) / 0.05) ** 2) * sstep(0.1, 0.6, np.cos(a * 28))
    for k in range(12):       # filigree petals
        t = a - k * np.pi / 6
        t = (t + np.pi) % (2 * np.pi) - np.pi
        px = r * np.cos(t) - 0.55; py = r * np.sin(t)
        d = np.hypot(px * 0.85, py)
        h += 0.42 * np.exp(-((d - 0.105) / 0.022) ** 2)
        h += 0.40 * np.sqrt(np.clip(1 - (d / 0.045) ** 2, 0, 1))
    h += 0.55 * np.exp(-((r - 0.37) / 0.045) ** 2)
    h += 0.30 * (r < 0.33)
    h = gaussian_filter(h, n / 512 * 1.3)
    return h, fbm(n, n, n / 14, seed)


def braid(h, w, strands, period):
    """flat plait: three-over look from crossing sine strands"""
    y = (np.arange(h) + 0.5) / h * 2 - 1
    x = np.arange(w)
    X, Y = np.meshgrid(x, y)
    best = np.zeros((h, w)); fib = np.zeros((h, w))
    for s in range(strands):
        ph = 2 * np.pi * (X / period + s / strands)
        yc = 0.62 * np.sin(ph)
        over = 0.5 + 0.5 * np.cos(2 * ph + (0 if s % 2 else 0.4))
        slope = 0.62 * np.cos(ph)
        d = (Y - yc) / 0.36
        z = np.sqrt(np.clip(1 - d * d, 0, 1)) * (0.55 + 0.45 * over)
        m = z > best
        best = np.where(m, z, best)
        fib = np.where(m, 0.5 + 0.5 * np.sin(d * 13 + X * 2 * np.pi / (period / 26) * 0.35 * np.sign(slope)), fib)
    return best, fib


def rope(h, w, period, strands=1):
    y = (np.arange(h) + 0.5) / h * 2 - 1
    X, Y = np.meshgrid(np.arange(w), y)
    ph = X / period + Y * 0.55
    f = np.abs(((ph * strands) % 1) - 0.5) * 2
    lob = np.sqrt(np.clip(1 - f ** 2.2, 0, 1))
    fib = 0.5 + 0.5 * np.sin((ph * strands % 1) * 2 * np.pi * 5 - Y * 6)
    return lob, fib


def trim_sheet(d, name="trim"):
    N = 2048
    H = np.zeros((N, N)); C = np.zeros((N, N, 3)); R = np.full((N, N), 0.42); M = np.ones((N, N)); O = np.ones((N, N))

    def metal(y, x, h, wear, dirt=1.0, hi=GOLD_HI, mid=GOLD, lo=GOLD_LO):
        n0, n1 = h.shape
        cav = h - gaussian_filter(h, max(n0, 64) / 40)
        t = cav * 3.4 + 0.12 * wear - 0.10
        C[y:y + n0, x:x + n1] = ramp(lo, mid, hi, t * dirt)
        H[y:y + n0, x:x + n1] = h
        R[y:y + n0, x:x + n1] = np.clip(0.40 - t * 0.16 + 0.05 * wear, 0.22, 0.75)
        O[y:y + n0, x:x + n1] = np.clip(1 + cav * 1.8, 0.45, 1)

    b, f = braid(256, N, 3, 256.0)                                             # 0: plaited gold braid
    metal(0, 0, b * (0.86 + 0.14 * f) * 1.0, noise(256, N, 12, 1))
    M[0:256] = 0.62; R[0:256] += 0.12
    b, f = rope(128, N, 64)                                                    # 1: gold rope
    metal(256, 0, b * (0.84 + 0.16 * f), noise(128, N, 10, 2)); M[256:384] = 0.65; R[256:384] += 0.1
    b, f = rope(128, N, 64)                                                    # 2: wine cord
    t = (b * (0.8 + 0.2 * f) - 0.62) * 1.8 + 0.08 * noise(128, N, 8, 3)
    C[384:512] = ramp(BURG_LO, BURG * 1.05, BURG_HI, t); H[384:512] = b * (0.84 + 0.16 * f)
    R[384:512] = 0.72; M[384:512] = 0
    v = np.arange(256) / 256                                                   # 3: tassel threads (hang along v)
    X, V = np.meshgrid(np.arange(N), v)
    wob = X + 5 * np.sin(V * 5 + noise(1, N, 20, 4) * 1.5)
    th = 0.5 + 0.5 * np.sin(wob * 2 * np.pi / 16)
    th = th ** 0.7 * (0.75 + 0.25 * np.sin((V * 60 + X / 16) * 2 * np.pi / 6))
    col_n = gaussian_filter(np.random.default_rng(5).standard_normal(N), 5, mode="wrap"); col_n /= col_n.std()
    C[512:768] = ramp(GOLD_LO, GOLD, GOLD_HI, (th - 0.6) * 1.5 + 0.22 * col_n[None])
    H[512:768] = th * 0.8; R[512:768] = 0.55; M[512:768] = 0.35
    grain = fbm(128, N, 7, 6, 4)                                               # 4: leather strap, stitched
    Y = np.abs((np.arange(128) + 0.5) / 64 - 1)[:, None]
    edge = sstep(0.86, 1.0, Y)
    st = np.exp(-((Y - 0.70) / 0.06) ** 2) * ((np.arange(N) % 32) < 21)[None]
    LE = LEATHER
    C[768:896] = ramp(LE * 0.35, LE, LE * 1.55, 0.16 * grain - 0.7 * edge)
    C[768:896] = lerp(C[768:896], GOLD * 0.8, st * 0.85)
    H[768:896] = 0.06 * grain - 0.35 * edge + 0.25 * st + 0.4; R[768:896] = 0.58 + 0.05 * grain; M[768:896] = 0
    w = fbm(128, N, 16, 7, 5)                                                  # 5: plain aged bronze
    scr = noise(128, N, 0.7, 8, 14)
    metal(896, 0, 0.5 + 0.05 * w + 0.02 * scr, w * 1.4)
    for k in range(3):                                                         # coins
        h, wr = coin(512, k, 20 + k); metal(1024, 512 * k, h, wr)
    h, wr = medallion(512, 30); metal(1024, 1536, h, wr)
    x, y, r, a = polar(512)                                                    # amber
    glow = np.clip(1 - np.hypot(x + 0.15, y + 0.30) / 1.1, 0, 1)
    inc = fbm(512, 512, 34, 31)
    C[1536:, :512] = ramp(np.array([0.30, 0.07, 0.01]), np.array([0.80, 0.30, 0.03]), np.array([1.0, 0.66, 0.16]),
                          glow * 1.9 - 0.9 + 0.10 * inc)
    H[1536:, :512] = 0.5; R[1536:, :512] = 0.10; M[1536:, :512] = 0
    x, y, r, a = polar(512)                                                    # filigree link (round)
    h = 0.6 * np.exp(-((r - 0.86) / 0.07) ** 2) * (0.7 + 0.3 * np.cos(a * 30))
    h += 0.6 * np.sqrt(np.clip(1 - (r / 0.30) ** 2, 0, 1))
    h += 0.45 * np.exp(-((r - 0.56) / 0.055) ** 2) * sstep(0.0, 0.5, np.cos(a * 10))
    metal(1536, 512, gaussian_filter(h, 1.3), fbm(512, 512, 36, 32))
    b, f = rope(256, 512, 512 / 8)                                             # fringe of cream lace ruffle
    lace_n = fbm(512, 512, 10, 33)
    X, Y = np.meshgrid(np.arange(512), np.arange(512))
    holes = sstep(0.55, 0.85, np.sin(X * 2 * np.pi / 32) * np.sin(Y * 2 * np.pi / 32) * 0.5 + 0.5)
    C[1536:, 1024:1536] = ramp(CREAM * 0.45, CREAM * 1.0, CREAM * 1.2, 0.15 * lace_n - 0.9 * holes + 0.1)
    H[1536:, 1024:1536] = 0.5 - 0.35 * holes; R[1536:, 1024:1536] = 0.85; M[1536:, 1024:1536] = 0
    DB = np.array([0.20, 0.06, 0.05])                                          # dark garnet bead
    C[1536:, 1536:] = ramp(DB * 0.4, DB, DB * 2.2, 0.35 * fbm(512, 512, 60, 34))
    H[1536:, 1536:] = 0.5; R[1536:, 1536:] = 0.18; M[1536:, 1536:] = 0
    nrm = normal_map(H, 14.0)
    nrm[0:1024] = normal_map(H[0:1024], 26.0)
    write(d, name, C, nrm, O, np.clip(R, 0.05, 1), M)


# ---------------------------------------------------------------- cloths

def weave(h, w, p, seed):
    yy, xx = np.mgrid[0:h, 0:w]
    return (np.sin(xx * 2 * np.pi / p) * 0.5 + np.sin(yy * 2 * np.pi / p) * 0.5) * 0.5 + 0.25 * noise(h, w, 0.8, seed)


def bodice(d):
    """u = angle -180..180 (0.5 = front), v = 0 hem .. 1 neckline. Teal hem band to v 0.36, teal lacing strips
    each side of the front opening; the strap has its own patch at the top."""
    W, Hh = 4096, 1024
    body_h = 820                                                              # rows of the bodice; above: straps
    n = fbm(Hh, W, 60, 40, 5); pile = noise(Hh, W, 1.3, 41, 0.8); crush = fbm(Hh, W, 26, 42, 3)
    V = (np.arange(Hh)[:, None] / body_h); U = (np.arange(W)[None] + 0.5) / W
    deg = (U - 0.5) * 360
    front = np.abs(deg)
    # crushed velvet: broad light patches with a fine pile
    tv = 0.20 * crush + 0.12 * n + 0.13 * pile
    col = ramp(BURG_LO, BURG, BURG_HI, tv)
    teal = ramp(TEAL_LO, TEAL, TEAL_HI, 0.18 * crush + 0.10 * n + 0.12 * pile)
    band_top = 0.345 + 0.055 * np.exp(-((front - 34) / 26) ** 2) - 0.03 * sstep(90, 180, front)
    lace_strip = 1 - sstep(11.0, 11.4, front + 0 * V)
    tm = np.maximum(1 - sstep(band_top - 0.004, band_top + 0.004, V + 0 * U), lace_strip) * (V < 1.0)
    col = lerp(col, teal, tm)
    hgt = 0.05 * pile + 0.10 * crush
    # painted gold cord on the panel borders
    s = Strokes()
    th = 3.0
    xs = np.linspace(0, W, 500)
    fr = np.abs((xs / W - 0.5) * 360)
    yb = (0.345 + 0.055 * np.exp(-((fr - 34) / 26) ** 2) - 0.03 * sstep(90, 180, fr)) * body_h
    for off in (-5, 5):
        m = fr > 11.2
        for side in (xs < W / 2, xs > W / 2):
            s.add(np.column_stack([xs[m & side], yb[m & side] + off]), th)
    for sx in (-1, 1):
        for off in (0, 9):
            x = W / 2 + sx * (11.2 / 360 * W + off)
            s.add([[x, 6], [x, body_h * 0.985]], th)
    # hem band vine
    yc = body_h * 0.185
    for a, b in ((0.0, 0.5 - 13.5 / 360), (0.5 + 13.5 / 360, 1.0)):
        scroll_band(s, a * W + 6, b * W - 6, yc, body_h * 0.125, 235, 3.6)
    # cups: a tall plant each side, a smaller one toward the arm, and a back pair
    for sx in (-1, 1):
        plant(s, W / 2 + sx * W * 29 / 360, body_h * 0.45, body_h * 0.43, sx, 4.0, lean=0.12)
        plant(s, W / 2 + sx * W * 62 / 360, body_h * 0.42, body_h * 0.36, sx, 3.6, lean=-0.10)
        plant(s, W / 2 + sx * W * 150 / 360, body_h * 0.40, body_h * 0.30, sx, 3.4, lean=-0.10)
    # straps: rows 840-1010, vine all along
    y0, y1 = 840, 1012
    col[y0 - 10:y1 + 12] = ramp(BURG_LO, BURG, BURG_HI, tv)[y0 - 10:y1 + 12]
    scroll_band(s, 0, W, (y0 + y1) / 2, 46, 210, 3.6)
    m, g = s.raster(Hh, W)
    col = lerp(col, gold_thread(g, 43), m)
    shade = gaussian_filter(m, 5)
    col *= (1 - 0.35 * np.clip(shade - m, 0, 1))[..., None]
    hgt = hgt * (1 - m) + (0.35 + 0.75 * g) * m
    rough = np.clip(0.80 - 0.10 * tv, 0.55, 0.95) * (1 - m) + 0.46 * m
    write(d, "bodice", col, normal_map(hgt, 3.6), np.ones((Hh, W)), rough, 0.55 * m)


def gauze(d):
    """tileable sheer cream crepe with fine crinkles running along v; alpha = cover"""
    N = 1024
    warp = noise(N, N, 130, 50, 60) * 5
    xx = np.arange(N)[None] + warp
    crk = noise(N, N, 90, 51, 1.7); crk2 = noise(N, N, 60, 52, 9)
    w = weave(N, N, 4, 53)
    t = 0.13 * crk + 0.13 * crk2 + 0.22 * w
    glint = sstep(1.9, 2.6, noise(N, N, 5, 54, 0.8))
    col = ramp(CREAM * 0.60, CREAM, np.minimum(CREAM * 1.22, 1), t)
    col = lerp(col, GOLD_HI, glint * 0.6)
    a = np.clip(0.60 + 0.05 * crk + 0.08 * crk2 + 0.08 * w + 0.2 * glint, 0.40, 0.92)
    write(d, "gauze", np.dstack([col, a]), normal_map(0.32 * crk + 0.35 * crk2 + 0.10 * w, 0.6), np.ones((N, N)),
          np.clip(0.70 - 0.05 * crk, 0.4, 0.9), 0.15 * glint)


def tint_field(kind, h, w, seed):
    """colour washes of the hand-dyed skirt: kind = wine, teal, mix (wine to teal across), plum"""
    U, V = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    n = fbm(h, w, 90, seed, 4); st = noise(h, w, 150, seed + 9, 14)
    t = 0.20 * n + 0.07 * st
    wine = ramp(BURG_LO * 1.5, BURG * 1.04, BURG_HI, t)
    rust = np.array([0.56, 0.17, 0.10])
    wine = lerp(wine, rust, np.clip(0.30 * sstep(0.7, 2.2, noise(h, w, 110, seed + 3, 40)), 0, 1))
    teal = ramp(TEAL_LO * 1.4, TEAL * 1.08, TEAL_HI, t)
    plum = ramp(PLUM * 0.5, PLUM, PLUM * 1.5, t)
    if kind == "wine":
        return wine, t
    if kind == "teal":
        k = np.clip(0.55 * sstep(0.62, 1.0, V + 0.05 * n) + 0.12 * sstep(1.0, 2.2, st), 0, 1)
        return lerp(teal, plum, k), t
    if kind == "plum":
        k = sstep(0.15, 0.95, U * 0.75 + 0.18 * V + 0.07 * n)
        return np.where((k < 0.5)[..., None], lerp(wine, plum, np.clip(k * 2, 0, 1)), lerp(plum, teal, np.clip(k * 2 - 1, 0, 1))), t
    if kind == "mix":
        k = sstep(0.05, 0.55, U + 0.06 * n)
        return lerp(teal, wine, k), t


SKIRT_CELLS = {          # name: (column, row, kind); 4 x 2 cells, u across the panel, v 0 hem .. 1 waist
    "wine_a": (0, 0, "wine"), "wine_b": (1, 0, "wine"), "teal": (2, 0, "teal"), "mix": (3, 0, "mix"),
    "plum": (0, 1, "plum"), "wine_c": (1, 1, "wine"), "yoke": (2, 1, "wine"), "waistband": (3, 1, "wine"),
}


def skirt(d):
    N = 4096; cw, ch = N // 4, N // 2
    C = np.zeros((N, N, 3)); Hh = np.zeros((N, N)); R = np.full((N, N), 0.62); M = np.zeros((N, N))
    w = weave(ch, cw, 6, 60)
    for i, (name, (cx, cy, kind)) in enumerate(SKIRT_CELLS.items()):
        col, t = tint_field(kind, ch, cw, 61 + 10 * i)
        crk = noise(ch, cw, 60, 65 + 10 * i, 3.0)
        col = col * (1 + 0.030 * crk + 0.015 * w)[..., None]
        h = 0.34 * crk + 0.10 * w
        r = np.clip(0.60 - 0.05 * crk, 0.4, 0.8); m = np.zeros((ch, cw))
        if name == "waistband":                                                # embroidered, tiles along u
            s = Strokes()
            for y in (0.10, 0.90):
                s.add([[0, y * 512], [cw, y * 512]], 9); s.add([[0, y * 512 + (22 if y < .5 else -22)], [cw, y * 512 + (22 if y < .5 else -22)]], 4)
            scroll_band(s, 0, cw, 256, 130, cw / 4, 8.0)
            mk, g = s.raster(ch, cw)
            col = lerp(col, gold_thread(g, 66), mk); h = h * (1 - mk) + 3.0 * g * mk; r = r * (1 - mk) + 0.45 * mk; m = 0.5 * mk
        y, x = cy * ch, cx * cw
        C[y:y + ch, x:x + cw] = col; Hh[y:y + ch, x:x + cw] = h; R[y:y + ch, x:x + cw] = r; M[y:y + ch, x:x + cw] = m
    write(d, "skirt", C, normal_map(Hh, 0.75), np.ones((N, N)), R, M)


def scarf(d):
    """u along the wrap from the knot and round, v 0 lower edge .. 1 top edge; lower half of the sheet = wrap,
    upper half = the two hanging tails (u along the tail, v across)."""
    W, Hh = 4096, 2048
    n = fbm(Hh, W, 80, 70, 4); st = noise(Hh, W, 10, 71, 130); w = weave(Hh, W, 6, 72)
    U, V = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(Hh) + 0.5) / Hh)
    t = 0.18 * n + 0.20 * st + 0.07 * w
    teal = ramp(TEAL_LO, TEAL, TEAL_HI, t); plum = ramp(PLUM * 0.45, PLUM, PLUM * 1.45, t); wine = ramp(BURG_LO, BURG, BURG_HI, t)
    v = np.where(V < 0.5, V * 2, 1.0)
    k = np.clip(0.95 - v + 0.10 * n, 0, 1)                                     # teal at the top, wine at the lower edge
    col = lerp(teal, plum, sstep(0.18, 0.55, k)); col = lerp(col, wine, sstep(0.62, 0.95, k))
    tail = V >= 0.5
    kt = np.clip(sstep(0.0, 0.16, 0.22 - U + 0.05 * n), 0, 1) * 0.8            # plum near the knot
    col = np.where(tail[..., None], lerp(teal, plum, kt), col)
    s = Strokes()
    scroll_band(s, 0, W, 150, 74, 300, 5.5)                                   # lower border
    for y in (54, 244):
        s.add([[0, y], [W, y]], 4.5)
    s.add([[0, 985], [W, 985]], 4)                                           # top edge
    for x in np.arange(40, W, 90):                                             # scattered sprigs higher up
        y = 420 + 380 * RNG.random(); a = RNG.random() * 6.28
        for q in range(5):
            leaf(s, x, y, a + q * 1.256, 15, 4.0)
    for base in (1024, 1536):                                                  # tails: border vines both long edges
        for y in (base + 52, base + 460):
            scroll_band(s, 0, W, y, 34, 230, 4.0)
        for y in (base + 10, base + 502, base + 96, base + 416):
            s.add([[0, y], [W, y]], 3.6)
        for x in np.arange(2000, W - 100, 330):
            for q in (0, 1):
                s.add(spiral(x + 90 * q, base + 256, 62, np.pi * q, 1.4, 1 if q else -1), 4.2)
            for a in range(6):
                leaf(s, x + 45, base + 256, a * 1.047, 70, 5)
    m, g = s.raster(Hh, W)
    rust = np.array([0.62, 0.24, 0.12])
    thread = gold_thread(g, 73)
    fl = (sstep(0.6, 1.4, noise(Hh, W, 45, 74)) * (V < 0.12))[..., None]
    thread = thread * (1 - 0.7 * fl) + rust * (0.5 + 0.6 * g[..., None]) * 0.7 * fl
    col = lerp(col, thread, m)
    h = (0.35 * st + 0.10 * w) * (1 - m) + 2.4 * g * m
    write(d, "scarf", col, normal_map(h, 0.9), np.ones((Hh, W)), (0.52 - 0.04 * st) * (1 - m) + 0.44 * m, 0.5 * m)


def veil(d):
    W, Hh = 1024, 1024
    n = fbm(Hh, W, 60, 80, 4); w = weave(Hh, W, 5, 81); st = noise(Hh, W, 70, 82, 5)
    col = ramp(BURG_LO, BURG, BURG_HI, 0.25 * n + 0.25 * st + 0.08 * w)
    s = Strokes()
    for x in (18, 104, W - 18, W - 104):
        s.add([[x, 0], [x, Hh]], 4)
    s2 = Strokes()
    scroll_band(s2, 0, Hh, 61, 36, 190, 4.4); scroll_band(s2, 0, Hh, W - 61, 36, 190, 4.4)
    for p, wd, t, dd in zip(s2.p, s2.w, s2.t, s2.d):
        s.p.append(p[:, ::-1]); s.w.append(wd); s.t.append(t); s.d.append(dd[:, ::-1])
    scroll_band(s, 120, W - 120, 70, 44, 190, 4.6)
    for y in (16, 124):
        s.add([[104, y], [W - 104, y]], 4)
    for gy in range(3):
        for gx in range(4):
            x = 230 + gx * 190 + (gy % 2) * 60; y = 260 + gy * 230
            for q in range(6):
                leaf(s, x, y, q * 1.047, 26, 4.5)
    m, g = s.raster(Hh, W)
    col = lerp(col, gold_thread(g, 83), m)
    a = np.clip(0.90 + 0.05 * st + m, 0.8, 1)
    write(d, "veil", np.dstack([col, a]), normal_map((0.4 * st + 0.1 * w) * (1 - m) + 2.0 * g * m, 1.0), np.ones((Hh, W)),
          0.62 * (1 - m) + 0.45 * m, 0.5 * m)


def slipper(d):
    """u 0 heel .. 1 toe, v 0..1 round the foot (0.5 = top, 0/1 = sole)"""
    N = 1024
    LE = LEATHER * np.array([1.167, 1.146, 1.13])
    g1 = fbm(N, N, 5, 90, 3); g2 = fbm(N, N, 60, 91, 4)
    U, V = np.meshgrid((np.arange(N) + 0.5) / N, (np.arange(N) + 0.5) / N)
    sole = 1 - sstep(0.13, 0.20, np.minimum(V, 1 - V))
    toe = sstep(0.86, 1.0, U)
    t = 0.10 * g1 + 0.24 * g2 - 0.55 * sole - 0.30 * toe
    col = ramp(LE * 0.28, LE, LE * 1.6, t)
    s = Strokes(); cx = 0.80 * N; cy = 0.5 * N
    for sg in (-1, 1):
        s.add(spiral(cx - 28, cy + sg * 62, 42, -sg * np.pi / 2, 1.4, sg), 5)
        s.add(spiral(cx - 115, cy + sg * 128, 46, -sg * np.pi / 2, 1.4, sg), 5)
        s.add([[cx + 42, cy], [cx - 28, cy + sg * 20], [cx - 80, cy + sg * 70], [cx - 210, cy + sg * 178]], 4.5)
        for a, (lx, ly) in enumerate([(30, 40), (-70, 105), (-160, 175), (-60, 40)]):
            leaf(s, cx + lx, cy + sg * ly, sg * (0.5 + 0.35 * a), 50, 8)
    for a in range(7):
        leaf(s, cx + 30, cy, a * 0.8976, 46, 8)
    m, g = s.raster(N, N)
    th = np.array([0.66, 0.47, 0.26])
    col = lerp(col, ramp(th * 0.35, th, th * 1.35, (g - 0.55) * 1.6), m)
    write(d, "slipper", col, normal_map((0.10 * g1 + 0.1 * g2) * (1 - m) + 1.5 * g * m, 1.6), np.ones((N, N)),
          np.clip(0.50 + 0.05 * g1 + 0.2 * sole, 0.3, 0.9), np.zeros((N, N)))


def _leather(d, name, base, seed, cloud=0.20):
    """seamless hide, 0.5 m a side: pebbled grain, creases, rubbed high spots, a few scars"""
    N = 2048
    cell = noise(N, N, 3.2, seed) ; peb = np.abs(cell); big = fbm(N, N, 120, seed + 1, 4); mid = fbm(N, N, 26, seed + 2, 3)
    crease = np.exp(-(np.abs(noise(N, N, 34, seed + 3, 18)) / 0.045) ** 1.0) * sstep(0.2, 1.6, big)
    scar = np.exp(-(np.abs(noise(N, N, 60, seed + 4, 9)) / 0.012)) * sstep(1.3, 2.2, noise(N, N, 40, seed + 5))
    t = 0.10 * mid + cloud * big + 0.10 * (peb - 0.8) - 0.40 * crease + 0.35 * scar
    col = ramp(base * 0.32, base, np.minimum(base * 1.75, 1), t)
    h = 0.42 * np.minimum(peb, 1.6) - 1.0 * crease - 0.5 * scar + 0.25 * mid
    write(d, name, col, normal_map(h, 1.5), np.clip(1 - 0.5 * crease, 0.4, 1), np.clip(0.56 - 0.10 * mid + 0.16 * crease - 0.10 * scar, 0.3, 0.9), np.zeros((N, N)))


def leather(d):
    _leather(d, "leather", LEATHER, 200)


def leather2(d):
    _leather(d, "leather2", LEATHER * 0.55, 230)


def linen(d):
    """seamless woven cloth, 0.25 m a side, slubs in both thread directions"""
    N = 1024; yy, xx = np.mgrid[0:N, 0:N]; p = 8
    a = np.sin(xx * np.pi / p) ** 2; b = np.sin(yy * np.pi / p) ** 2; over = ((xx // p + yy // p) % 2).astype(float)
    th = np.where(over > 0, a * (0.6 + 0.4 * b), b * (0.6 + 0.4 * a)); sl = noise(N, N, 0.8, 240, 60) * (over == 0) + noise(N, N, 60, 241, 0.8) * (over > 0)
    dirt = fbm(N, N, 90, 242, 4)
    col = ramp(LINEN * 0.42, LINEN, np.minimum(LINEN * 1.4, 1), 0.55 * (th - 0.55) + 0.10 * sl + 0.13 * dirt)
    write(d, "linen", col, normal_map(th + 0.12 * sl, 1.4), 0.7 + 0.3 * th, np.clip(0.86 - 0.04 * dirt, 0.6, 1), np.zeros((N, N)))


def metal(d):
    """seamless worked steel, 0.5 m a side: hammer marks, fine scratches, dark patina in the hollows"""
    N = 2048; ham = noise(N, N, 22, 250); scr = noise(N, N, 0.7, 251, 30) + noise(N, N, 30, 252, 0.7); pat = fbm(N, N, 70, 253, 5)
    t = 0.10 * ham + 0.05 * scr + 0.20 * pat; col = ramp(STEEL * 0.30, STEEL, np.minimum(STEEL * 1.45, 1), t)
    write(d, "metal", col, normal_map(1.3 * ham + 0.06 * scr, 1.2), np.ones((N, N)), np.clip(0.36 - 0.07 * pat + 0.03 * scr, 0.18, 0.7), np.full((N, N), 0.95))


def velvet(d):
    """seamless crushed velvet in MAIN, 0.4 m a side"""
    N = 2048; pile = noise(N, N, 1.2, 260); crush = fbm(N, N, 34, 261, 3); big = fbm(N, N, 130, 262, 3); t = 0.085 * crush + 0.075 * big + 0.12 * pile
    write(d, "velvet", ramp(BURG_LO, BURG, BURG_HI, t), normal_map(0.05 * pile + 0.16 * crush, 1.6), np.ones((N, N)), np.clip(0.82 - 0.09 * crush, 0.55, 0.95), np.zeros((N, N)))


def _weave(d, name, col, seed, extra=0.0):
    N = col.shape[0]; yy, xx = np.mgrid[0:N, 0:N]; p = 8; a = np.sin(xx * np.pi / p) ** 2; b = np.sin(yy * np.pi / p) ** 2; over = (xx // p + yy // p) % 2
    th = np.where(over > 0, a * (0.6 + 0.4 * b), b * (0.6 + 0.4 * a)); sl = noise(N, N, 0.8, seed, 60) * (over == 0) + noise(N, N, 60, seed + 1, 0.8) * (over > 0); dirt = fbm(N, N, 110, seed + 2, 4)
    col = col * (1 + 0.42 * (th - 0.55) + 0.07 * sl + 0.10 * dirt)[..., None]
    write(d, name, col, normal_map(th + 0.12 * sl + extra, 1.2), 0.7 + 0.3 * th, np.clip(0.86 - 0.04 * dirt, 0.6, 1), np.zeros((N, N)))


def cloth_main(d):
    """seamless rough weave in MAIN, 0.25 m a side"""
    _weave(d, "cloth_main", np.broadcast_to(BURG * 1.05, (1024, 1024, 3)), 270)


def _tile_vines(N, n, th):
    s = Strokes(); c = N / n
    for i in range(-1, n + 1):
        for j in range(-1, n + 1):
            x, y = (i + 0.5) * c, (j + 0.5 + 0.5 * (i % 2)) * c
            for q in range(4):
                a = q * np.pi / 2 + np.pi / 4; s.add(spiral(x + 0.21 * c * np.cos(a), y + 0.21 * c * np.sin(a), 0.15 * c, a + np.pi, 1.3, 1 if q % 2 else -1), th); leaf(s, x, y, a - np.pi / 4, 0.27 * c, th * 2.1)
                leaf(s, x + 0.36 * c * np.cos(a), y + 0.36 * c * np.sin(a), a + 0.6, 0.15 * c, th * 1.7)
    return s.raster(N, N)


def brocade(d):
    """seamless SECOND silk with a woven gold vine, 0.16 m a side"""
    N = 1024; m, g = _tile_vines(N, 2, 7.0); n = fbm(N, N, 80, 280, 4); w = weave(N, N, 6, 281); base = ramp(TEAL_LO, TEAL, TEAL_HI, 0.18 * n + 0.10 * w); gold = gold_thread(g, 282) * 0.80
    write(d, "brocade", lerp(base, gold, m * 0.92), normal_map(0.10 * w * (1 - m) + 1.6 * g * m, 1.2), np.ones((N, N)), 0.60 * (1 - m) + 0.48 * m, 0.40 * m)


def pattern(d):
    """seamless printed cloth, SECOND ground with BLEND and MAIN rosettes, 0.25 m a side"""
    N = 1024; m, g = _tile_vines(N, 4, 4.5); n = fbm(N, N, 60, 290, 4); base = lerp(TEAL * 0.78, PLUM * 0.9, sstep(-0.6, 1.8, n)); _weave(d, "pattern", lerp(base, lerp(BURG * 1.25, PLUM * 1.5, sstep(-1, 1, noise(N, N, 70, 291))), m * 0.75), 292)


def stripe(d):
    """seamless woven sash cloth, stripes along u, 0.24 m a side across"""
    N = 1024; y = (np.arange(N) + 0.5) / N; seq = [(0.10, BURG), (0.025, GOLD * 0.8), (0.07, TEAL), (0.02, GOLD * 0.8), (0.09, PLUM), (0.03, BURG_HI), (0.10, BURG * 0.8), (0.02, GOLD * 0.8), (0.045, TEAL_HI * 0.8), (0.0, BURG)]
    col = np.zeros((N, 3)); pos = 0.0
    for r in range(2):
        for w, c in seq:
            col[(y >= pos) & (y < pos + w)] = c; pos += w
    col = np.repeat(col[:, None], N, 1); X, Y = np.meshgrid(np.arange(N), np.arange(N)); zig = np.abs(((X / 32 + 0.5 * (Y // 16 % 2)) % 1) - 0.5) * 2; band = np.isin((Y / N * 1000).astype(int) // 5 % 20, (4, 5, 6)); col = lerp(col, GOLD * 0.75, (zig > 0.72) * band * 0.8)
    _weave(d, "stripe", gaussian_filter(col, (0.8, 0.8, 0)), 300)


# ---------------------------------------------------------------- general materials (each one hue, seamless; tile sizes in shapes.TILE)

def trim2(d):
    """the trim sheet once more with all its metal in METAL2: for fittings in a second metal (Piece.trim = "trim2")"""
    g = globals(); old = {k: g[k] for k in ("GOLD", "GOLD_HI", "GOLD_LO")}; g["GOLD"], g["GOLD_HI"], g["GOLD_LO"] = METAL2, np.minimum(METAL2 * 1.55, 1), METAL2 * 0.26
    trim_sheet(d, "trim2"); g.update(old)


def steel(d):
    """seamless worn steel plate, 0.5 m a side: smooth, brushed, with nicks, a few longer scratches and darker rubbed-in grime"""
    N = 2048; r = np.random.default_rng(400); big = fbm(N, N, 150, 401, 3); mid = fbm(N, N, 34, 402, 4); br = noise(N, N, 0.7, 403, 46) + 0.6 * noise(N, N, 40, 404, 0.7); s = Strokes()
    for i in range(150):                                           # nicks and scratches
        x, y, a = r.uniform(60, N - 60), r.uniform(60, N - 60), r.normal(0.8, 0.5); l = r.uniform(8, 34) if i % 6 else r.uniform(60, 150); k = np.linspace(-0.5, 0.5, 5); x, y = np.clip(x, l + 4, N - l - 4), np.clip(y, l + 4, N - l - 4)
        s.add(np.column_stack([x + np.cos(a) * l * k, y + np.sin(a) * l * k]), np.array([0.3, 1.0, 1.0, 0.3]) * r.uniform(0.9, 2.0))
    m, _ = s.raster(N, N); pit = sstep(1.5, 2.6, mid - 0.5 * big); t = 0.08 * big + 0.06 * mid + 0.045 * br - 0.42 * pit - 0.40 * m + 0.45 * np.roll(m, (2, 1), (0, 1)) * (1 - m)
    write(d, "steel", ramp(STEEL * 0.30, STEEL, np.minimum(STEEL * 1.5, 1), t), normal_map(0.25 * mid + 0.05 * br - 1.0 * gaussian_filter(m, 0.8, mode="wrap") - 0.5 * pit, 1.0), np.ones((N, N)), np.clip(0.34 - 0.05 * big + 0.03 * br + 0.22 * pit, 0.2, 0.75), np.full((N, N), 0.95))


def mail(d):
    """seamless chainmail in MAIL, 0.16 m a side: 16 x 24 linked rings, rows leaning left and right in turn"""
    N = 1536; nx, ny = 16, 24; px, py = N / nx, N / ny; Y, X = np.mgrid[0:N, 0:N] + 0.5; H = np.full((N, N), -1.0); K = np.zeros((N, N)); j0 = np.floor(Y / py); R, wr = 0.50 * px, 0.135 * px; r = np.random.default_rng(410).uniform(-1, 1, (ny, nx))
    for dj in (-1, 0, 1, 2):
        j = j0 + dj; ln = np.where(j % 2 == 0, 1.0, -1.0); off = np.where(j % 2 == 0, 0.0, 0.5); i0 = np.round(X / px - off)
        for di in (-1, 0, 1):
            i = i0 + di; x = X - (i + off) * px; y = Y - j * py; x = x / 0.92; e = np.hypot(x, y) - R; z = np.sqrt(np.clip(1 - (e / wr) ** 2, 0, 1)); h = np.where(np.abs(e) < wr, 0.55 * z + 0.34 * ln * x / R + 0.10 * y / R + 0.5, -1.0); t = h > H
            H = np.where(t, h, H); K = np.where(t, z - 0.55 + 0.10 * r[(j % ny).astype(int), (i % nx).astype(int)], K)
    on = H > -0.5; base = np.where(on, H, -0.15); hgt = gaussian_filter(base, 1.2, mode="wrap"); g = fbm(N, N, 120, 411, 3); t = np.where(on, 0.75 * K + 0.55 * (H - 0.75) + 0.05 * g, -0.92)
    write(d, "mail", ramp(MAIL * 0.16, MAIL, np.minimum(MAIL * 1.9, 1), t), normal_map(hgt, 11.0), np.clip(0.40 + 0.75 * base, 0.25, 1), np.clip(np.where(on, 0.36 - 0.05 * g, 0.85), 0.2, 1), np.where(on, 0.92, 0.2))


def straw(d):
    """seamless plaited straw, 0.12 m a side: 6 plaits lying side by side (v across them, u along)"""
    N = 1152; h = N // 6; Y, X = np.mgrid[0:N, 0:N] + 0.5; row = (Y // h).astype(int); y = (Y % h) / h * 2 - 1; p = 72.0; sg = np.where(y > 0, 1.0, -1.0); q = X + np.abs(y) * p * 0.95 + row * 29.0 + (y > 0) * p / 2; f = q / p; k = np.floor(f); c = (f - k) * 2 - 1
    r = np.random.default_rng(420).normal(0, 1, (6, 2, N)); tone = r[row, (y > 0).astype(int), (k.astype(int) % int(N / p))]; fib = np.sin(c * 13 + tone * 3) * 0.5 + noise(N, N, 0.9, 421, 5); dome = np.sqrt(np.clip(1 - np.abs(c) ** 2.6, 0, 1)); prof = np.sqrt(np.clip(1 - np.abs(y) ** 5, 0, 1)); mid = np.exp(-(y / 0.07) ** 2); hgt = dome * prof * (1 - 0.35 * mid)
    t = 0.95 * (hgt - 0.80) + 0.13 * tone + 0.07 * fib + 0.04 * fbm(N, N, 90, 422, 3); write(d, "straw", ramp(STRAW * 0.32, STRAW, np.minimum(STRAW * 1.35, 1), t), normal_map(gaussian_filter(hgt + 0.03 * fib, 0.8, mode="wrap"), 9.0), np.clip(0.35 + 0.75 * hgt, 0.3, 1), np.clip(0.72 - 0.08 * fib, 0.5, 0.95), np.zeros((N, N)))


def fur(d):
    """seamless fur in FUR, 0.12 m a side, the hairs lying along v"""
    N = 1024; lock = noise(N, N, 60, 430, 13); X = np.arange(N)[None]; hair = np.zeros((N, N)); wob = (3.5 * noise(N, N, 70, 431, 30)).astype(int); a, b = noise(N, N, 42, 432, 1.0), noise(N, N, 26, 433, 2.2); ix = (X + wob) % N; iy = np.arange(N)[:, None]; hair = 0.6 * a[iy, ix] + 0.55 * b[iy, ix]
    t = 0.30 * hair + 0.24 * lock; write(d, "fur", ramp(FUR * 0.26, FUR, np.minimum(FUR * 2.1, 1), t), normal_map(0.5 * hair + 0.8 * lock, 1.6), np.clip(0.78 + 0.16 * lock, 0.45, 1), np.clip(0.86 - 0.05 * hair, 0.6, 1), np.zeros((N, N)))


def scale(d):
    """seamless overlapping scales in SCALE, 0.24 m a side, 8 across and 12 rows, tips toward v = 0. For small or far scales; big ones are geometry (gear.scales, with this or hide on them)"""
    N = 1536; nx, ny = 8, 12; px, py = N / nx, N / ny; Y, X = np.mgrid[0:N, 0:N] + 0.5; H = np.full((N, N), -9.0); E = np.zeros((N, N)); T = np.zeros((N, N)); r = np.random.default_rng(440).normal(0, 1, (ny, nx)); j0 = np.floor(Y / py)
    for dj in (0, -1, -2):                                         # row j hangs from (j + 1.75) py down to j py; higher rows lie on top at their tips
        j = j0 + dj; off = 0.5 * (j % 2)
        for di in (-1, 0, 1):
            i = np.floor(X / px - off) + di; x = (X - (i + 0.5 + off) * px) / (0.53 * px); y = (Y - j * py) / (1.75 * py); w = np.clip(1 - np.clip(1 - y / 0.62, 0, 1) ** 2.0, 0, 1) ** 0.62; ins = (np.abs(x) < w) & (y > 0) & (y < 1); d_ = np.where(ins, np.minimum((w - np.abs(x)) * 0.8, y * 2.4), 0); h = (1 - y) * 1.0 + 0.30 * np.sqrt(np.clip(1 - x ** 2, 0, 1)) + 0.12 * np.exp(-(x / 0.10) ** 2); h = np.where(ins, h, -9); t = h > H; H = np.where(t, h, H); E = np.where(t, d_, E); T = np.where(t, r[(j % ny).astype(int), (i % nx).astype(int)], T)
    g = fbm(N, N, 9, 441, 4); b = fbm(N, N, 110, 442, 3); rim = sstep(0.10, 0.0, E); t = 0.10 * T + 0.10 * g + 0.10 * b + 0.75 * (H - 0.95) + 0.28 * sstep(0.02, 0.07, E) * sstep(0.17, 0.09, E) - 0.65 * rim
    write(d, "scale", ramp(SCALE * 0.26, SCALE, np.minimum(SCALE * 1.8, 1), t), normal_map(gaussian_filter(1.0 * H - 0.25 * rim, 1.0, mode="wrap") + 0.03 * g, 9.0), np.clip(1 - 0.55 * rim, 0.4, 1), np.clip(0.55 - 0.06 * g + 0.15 * rim, 0.3, 0.9), np.zeros((N, N)))


def hide(d):
    """seamless raw hide or suede in HIDE, 0.5 m a side"""
    _leather(d, "hide", HIDE, 330, 0.08)


def wood(d):
    """seamless wood in WOOD, 0.30 m a side, the grain along v"""
    N = 1024; X = np.arange(N)[None] / N; w = X + 0.035 * noise(N, N, 190, 450, 60); ring = np.sin(2 * np.pi * (w * 11 + 0.7 * noise(1, N, 60, 451))); po = sstep(1.3, 2.4, noise(N, N, 34, 452, 0.9)); fine = noise(N, N, 60, 453, 1.0)
    t = 0.26 * ring + 0.13 * fine - 0.45 * po; write(d, "wood", ramp(WOOD * 0.35, WOOD, np.minimum(WOOD * 1.6, 1), t), normal_map(0.15 * ring + 0.2 * fine - 0.9 * po, 1.2), 1 - 0.4 * po, np.clip(0.62 + 0.05 * fine + 0.1 * po, 0.4, 0.9), np.zeros((N, N)))


def _wool(d, name, base, seed):
    """soft fulled twill: the weave shows faintly under short fibres"""
    N = 1024; Y, X = np.mgrid[0:N, 0:N]; tw = np.sin(2 * np.pi * (X + Y) / 16) * 0.5 + 0.25 * np.sin(2 * np.pi * (X - Y) / 16); f = noise(N, N, 0.8, seed, 7) + noise(N, N, 7, seed + 1, 0.8) + 0.8 * noise(N, N, 2.0, seed + 2); big = fbm(N, N, 130, seed + 3, 3)
    t = 0.10 * tw + 0.055 * f + 0.075 * big; write(d, name, ramp(base * 0.40, base, np.minimum(base * 1.7 + 0.02, 1), t), normal_map(0.30 * tw + 0.14 * f, 1.3), np.clip(0.92 + 0.05 * tw, 0, 1), np.clip(0.90 - 0.03 * f, 0.7, 1), np.zeros((N, N)))


def wool(d):
    """seamless plain wool in WOOL, 0.25 m a side"""
    _wool(d, "wool", WOOL, 460)


def wool2(d):
    """the same in WOOL2: linings, second garments"""
    _wool(d, "wool2", WOOL2, 470)


def bone(d):
    """seamless horn, claw or ivory in BONE, 0.12 m a side, streaks along v"""
    N = 512; s = noise(N, N, 80, 480, 4); f = noise(N, N, 40, 481, 1.0); c = sstep(1.7, 2.5, noise(N, N, 60, 482, 1.6)); t = 0.20 * s + 0.10 * f - 0.6 * c; write(d, "bone", ramp(BONE * 0.42, BONE, np.minimum(BONE * 1.25, 1), t), normal_map(0.4 * s + 0.2 * f - 0.8 * c, 1.0), 1 - 0.4 * c, np.clip(0.42 + 0.06 * f, 0.3, 0.7), np.zeros((N, N)))


def glass(d):
    """opaque coloured glass or glaze in GLASS, 0.25 m a side"""
    N = 512; b = fbm(N, N, 80, 490, 3); write(d, "glass", ramp(GLASS * 0.5, GLASS, np.minimum(GLASS * 1.6, 1), 0.22 * b), normal_map(0.10 * b, 1.0), np.ones((N, N)), np.full((N, N), 0.10), np.zeros((N, N)))


def paper(d):
    """parchment in PAPER, 0.25 m a side"""
    N = 512; b = fbm(N, N, 70, 495, 4); f = noise(N, N, 1.0, 496, 9) + noise(N, N, 9, 497, 1.0); write(d, "paper", ramp(PAPER * 0.55, PAPER, np.minimum(PAPER * 1.2, 1), 0.16 * b + 0.08 * f), normal_map(0.25 * f + 0.3 * b, 1.0), np.ones((N, N)), np.full((N, N), 0.85), np.zeros((N, N)))


# ---------------------------------------------------------------- embroidery

def ring(st, x, y, r, th, a0=0.0, a1=360.0):
    a = np.radians(np.linspace(a0, a1, max(12, int(abs(a1 - a0) / 6)))); st.add(np.column_stack([x + r * np.cos(a), y + r * np.sin(a)]), th)


def star(st, x, y, r, n, th, inner=0.45, rot=90.0):
    """n-pointed star or sun rays"""
    a = np.radians(rot + np.arange(2 * n + 1) * 180.0 / n); q = np.where(np.arange(2 * n + 1) % 2 == 0, r, r * inner); st.add(np.column_stack([x + q * np.cos(a), y + q * np.sin(a)]), th)


def knot_band(st, x0, x1, yc, amp, period, th):
    """two or three strands plaited along a band"""
    n = max(1, round((x1 - x0) / period)); x = np.linspace(x0, x1, n * 40)
    for k in range(3):
        st.add(np.column_stack([x, yc + amp * np.sin(2 * np.pi * (n * (x - x0) / (x1 - x0) + k / 3))]), th)


def glyph(st, x, y, s, th, r):
    """an invented sign in a box of size s: a stem, one or two arms, sometimes a ring or a dot"""
    k = r.integers(0, 5); h = s * 0.5; st.add([[x, y - h], [x, y + h]], th)
    if k in (0, 3):
        st.add([[x - h * 0.6, y + h * r.uniform(0.2, 0.9)], [x, y + h * 0.1], [x + h * 0.6, y + h * r.uniform(0.2, 0.9)]], th)
    if k in (1, 4):
        st.add([[x - h * 0.6, y - h * 0.35], [x + h * 0.6, y - h * 0.35 + h * r.choice([0, 0.5])]], th)
    if k in (2, 3):
        ring(st, x, y + h * r.uniform(-0.2, 0.3), h * 0.42, th)
    if k in (0, 1):
        st.add([[x - h * 0.5, y + h], [x + h * 0.5, y + h]], th)


def embroidery(d, name, w, h, draw, ground=None, thread=None, pile="wool", seed=500, hem_dirt=0.0):
    """A garment's own sheet: write <OUTFIT>_tex.py beside the outfit script, call this with draw(st, w, h), which adds the design to the Strokes st in pixels (row 0 = bottom, v = 0) with scroll_band, plant,
    spiral, leaf, ring, star, knot_band, glyph or st.add(points, half width). ground, thread: colours (default MAIN, GOLD); pile: "wool", "velvet" or "silk"; hem_dirt 0..1 darkens the lowest fifth.
    Lay the garment's UVs 0..1 over the sheet; about 2 px per mm is enough. Threads under 3 px half width vanish in the game"""
    ground = BURG if ground is None else np.asarray(ground, float); thread = GOLD if thread is None else np.asarray(thread, float); Y, X = np.mgrid[0:h, 0:w]; big = fbm(h, w, 90, seed, 3); f = noise(h, w, 0.8, seed + 4, 6) + noise(h, w, 6, seed + 5, 0.8)
    tw = np.sin(2 * np.pi * (X + Y) / 8) if pile == "wool" else (noise(h, w, 1.2, seed + 6) if pile == "velvet" else np.sin(2 * np.pi * Y / 5)); cr = fbm(h, w, 30, seed + 7, 3) if pile == "velvet" else 0 * big; t = 0.07 * big + 0.05 * f + 0.07 * tw + 0.08 * cr
    if hem_dirt:
        t = t - hem_dirt * 0.55 * np.clip(sstep(0.20, 0.0, Y / h + 0.03 * big), 0, 1)
    s = Strokes(); draw(s, w, h); m, g = s.raster(h, w); col = lerp(ramp(ground * 0.40, ground, np.minimum(ground * 1.7 + 0.02, 1), t), ramp(thread * 0.30, thread, np.minimum(thread * 1.6, 1), (g - 0.55) * 1.7 + 0.08 * f), m); sh = gaussian_filter(m, 4); col = col * (1 - 0.35 * np.clip(sh - m, 0, 1))[..., None]
    write(d, name, col, normal_map((0.12 * tw + 0.08 * f) * (1 - m) + 1.6 * g * m, 1.4), np.ones((h, w)), np.clip(0.88 - 0.10 * (pile != "wool") - 0.40 * m, 0.4, 1), 0.45 * m)


BORDERS = ("b_vine", "b_vine2", "b_knot", "b_knot2", "b_lozenge", "b_glyph", "b_plain", "b_stitch")      # rows from the bottom; parts.ROW holds their v


def border(d):
    """eight embroidered bands, each repeating along u (1 u = 8 band widths): vine on MAIN, vine on SECOND, knot on MAIN, knot on SECOND, lozenges, signs on SECOND, plain woven GOLD cloth, MAIN with stitched edges"""
    N = 2048; h = N // 8; C, H, R, M = np.zeros((N, N, 3)), np.zeros((N, N)), np.zeros((N, N)), np.zeros((N, N)); r = np.random.default_rng(520); Y, X = np.mgrid[0:h, 0:N]
    for i, b in enumerate(BORDERS):
        base = {0: BURG, 1: TEAL, 2: BURG, 3: TEAL, 4: GOLD * 0.62, 5: TEAL, 6: GOLD * 0.80, 7: BURG}[i]; f = noise(h, N, 0.8, 530 + i, 7); wv = np.sin(2 * np.pi * X / 8) * np.sin(2 * np.pi * Y / 8); t = 0.05 * f + 0.10 * wv + 0.05 * fbm(h, N, 50, 540 + i, 3); s = Strokes(); c = h / 2
        if i != 6:
            for y in (16, h - 16):
                s.add([[-8, y], [N + 8, y]], 6.0 if i != 7 else 3.0)
        if i in (0, 1):
            scroll_band(s, 0, N, c, 74, N / 8, 6.0)
        elif i in (2, 3):
            knot_band(s, 0, N, c, 58, N / 12, 8.0)
        elif i == 4:
            for k in range(-1, 17):
                x = (k + 0.5) * N / 16; s.add([[x - 56, c], [x, c + 70], [x + 56, c], [x, c - 70], [x - 56, c]], 6); star(s, x, c, 26, 4, 5)
        elif i == 5:
            for k in range(16):
                glyph(s, (k + 0.5) * N / 16, c, 118, 6.5, r)
        elif i == 7:
            for y in (40, h - 40):
                for x in np.arange(0, N, 32):
                    s.add([[x + 5, y], [x + 23, y]], 3.5)
        if s.p:
            m, g = s.raster(h, N)
        else:                                                      # heavy herringbone in metal thread
            z = np.abs(((X + np.abs((Y % 32) - 16) * 1.0) / 16) % 1 - 0.5) * 2; m, g = np.full((h, N), 0.55), 0.5 + 0.5 * z
        y0 = i * h; q = np.arange(y0, y0 + h); C[q] = lerp(ramp(base * 0.40, base, np.minimum(base * 1.7 + 0.02, 1), t), gold_thread(g, 550 + i), m); H[q] = (0.10 * wv + 0.06 * f) * (1 - m) + 1.5 * g * m; R[q] = 0.85 * (1 - m) + 0.46 * m; M[q] = 0.45 * m
    write(d, "border", C, normal_map(H, 1.4), np.ones((N, N)), R, M)


def set_palette(pal):
    """MAIN, SECOND, BLEND, SHEER, GOLD (+ _HI, _LO) -> the module's colours"""
    g = globals(); names = {"MAIN": "BURG", "SECOND": "TEAL", "BLEND": "PLUM", "SHEER": "CREAM", "GOLD": "GOLD", "LEATHER": "LEATHER", "LINEN": "LINEN", "STEEL": "STEEL",
                              **{n: n for n in ("MAIL", "METAL2", "FUR", "STRAW", "SCALE", "HIDE", "WOOD", "WOOL", "WOOL2", "BONE", "GLASS", "PAPER")}}
    bad = [k for k in pal if k.replace("_HI", "").replace("_LO", "") not in names]
    if bad:
        raise SystemExit(f"FAIL unknown palette names {bad}; use {list(names)} with optional _HI / _LO")
    for k, v in names.items():
        if k in pal:
            old = {t: g[v + t].copy() for t in ("_HI", "_LO") if v + t in g}; base = g[v].copy(); g[v] = np.array(pal[k], float)
            for t, o in old.items():                             # keep how much lighter / darker the tone was
                g[v + t] = np.clip(np.array(pal[k + t], float) if k + t in pal else g[v] * (o.mean() / base.mean()) ** 0.9, 0, 1)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]; pal = next((a.split("=", 1)[1] for a in args if a.startswith("--palette=")), None)
    args = [a for a in args if not a.startswith("--")]; out, only = args[0], args[1:]
    if pal:
        set_palette(json.load(open(pal, encoding="utf-8")))
    fns = (trim_sheet, gauze, leather, leather2, linen, metal, velvet, cloth_main, brocade, pattern, stripe, bodice, skirt, scarf, veil, slipper)
    more = (trim2, steel, mail, straw, fur, scale, hide, wood, wool, wool2, bone, glass, paper, border); known = [f.__name__ for f in fns + more]      # these only when named
    if set(only) - set(known):
        raise SystemExit(f"FAIL unknown sheet {sorted(set(only) - set(known))}; choose from {known}")
    os.makedirs(out, exist_ok=True)
    for fn in fns + more:
        if fn.__name__ in only or (not only and fn in fns):
            fn(out)
    print("TEX PASS")
