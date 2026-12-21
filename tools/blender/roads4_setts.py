"""Kit v4 round of the town ground (owner 2026-12-20: "the old ones actually look better, use them as a starting point and see
if you can improve upon them"): ground_town.py's setts, unchanged in method and look (voxel columns at 1/84 u, flat-topped stones
with the stepped bevel, the same palettes and lights), with more depth and wear in each stone:

  * stones sit at more varied heights and tilts, so each one catches the light on its own
  * chipped rims: voxels knocked off the bevel here and there, so the outlines are not cut by a compass
  * a worn face: a soft mottle per stone, a few darker and lighter flecks, the middle a shade paler where feet wear it
  * hairline cracks across a few stones; grit in the joints, the mortar a little deeper and darker

Same jobs, names and tile format as ground_town.py (setts = COBBLE, market = MARKET_COBBLE, mask_setts = PAVE_MASKS grade 0):

  KIT_ART_SCALE=2 ~/bpyenv/bin/python tools/blender/roads4_setts.py -- <out dir> --job=setts,market,mask_setts [--samples=24]
"""
import math
import os
import sys
import time

os.environ["GROUND_V4_NO_MAIN"] = "1"
os.environ["GROUND_V5_NO_MAIN"] = "1"
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402

import common as C  # noqa: E402
import ground_v4 as G  # noqa: E402
import ground_v5 as V5  # noqa: E402
import kit3_roads as R  # noqa: E402

VOX = 1.0 / 84.0
N = 84               # voxels per cell side
P = 3                # torus period in cells
M = N * P
HALF = N // 2        # 42
RING = 38            # holdout rim (0.45 cell)
T0 = time.time()


def lin(h):
    return np.array(R.lin(h), dtype=np.float32)


def pal(hexes):
    return np.array([R.lin(h) for h in hexes], dtype=np.float32)


# ---- palettes (linear). Setts stay in the road kit's blue-grey cobble family (R.PAL["cobble"]) but finer and paler. -------------------
PAL_SETT = {
    "main": (pal(["#b4b7bd", "#aeb2ba", "#babbbd", "#b1b4bb", "#b8b5af", "#a8abb3"]), [3, 3, 2, 2, 1.5, 1.5], lin("#92949b")),
    "side": (pal(["#b1b4ba", "#aba9a3", "#b9b6ac", "#a5aab2", "#b4b3ad", "#a39f96"]), [3, 2, 2, 2, 1.5, 1.5], lin("#7f8289")),
    "market": (pal(["#b6b4b0", "#aeacaa", "#bab6ae", "#a9a9a9", "#b3b0aa", "#a7a49e"]), [3, 3, 2, 2, 1.5, 1.5], lin("#8a8782")),
    "rough": (pal(["#a9a7a3", "#a2a2a3", "#aeaaa0", "#9b9b9d", "#a6a298", "#b0aca3"]), [2, 2, 2, 1.5, 1.5, 1], lin("#858890")),
}
MORTAR = lin("#5f5d60")
KERB_PAL = pal(["#d3cdbf", "#c9c6bb", "#d8d3c6", "#c0beb4", "#cec9bb"])
# meadow dirt (sampled from the meadow dirt tile of terrain.png: mean #b8a285, p10 #897150, p90 #decaad)
DIRT_PAL = pal(["#c3ad8e", "#b8a285", "#ad9776", "#c9b698", "#a58f6c", "#b4a07f"])
DIRT_DARK = lin("#8d7655")
GRIT = pal(["#a49d90", "#8f8a80", "#b3a995", "#7d7c78"])


# ---- helpers -----------------------------------------------------------------------------------------------------------------------
def hh(*a):
    """Vectorised 32-bit integer hash of the arguments (scalars or int arrays) -> floats in [0, 1)."""
    h = np.uint64(2166136261)
    for v in a:
        h = ((h ^ (np.asarray(v).astype(np.int64) & 0xFFFFFFFF).astype(np.uint64)) * np.uint64(16777619)) & np.uint64(0xFFFFFFFF)
    h = (h ^ (h >> np.uint64(15))) * np.uint64(2246822519) & np.uint64(0xFFFFFFFF)
    h = (h ^ (h >> np.uint64(13))) & np.uint64(0xFFFFFFFF)
    return (h.astype(np.float64) / 4294967296.0)


def pnoise(n, seed, size=M):
    """Smooth periodic value noise on the torus: n lattice points per period."""
    lat = hh(np.arange(n)[None, :].repeat(n, 0), np.arange(n)[:, None].repeat(n, 1), seed)
    u = (np.arange(size) + 0.5) * n / size
    i0 = np.floor(u).astype(int)
    f = u - i0
    f = f * f * (3 - 2 * f)
    i1 = (i0 + 1) % n
    i0 %= n
    r0 = lat[i0][:, i0] * (1 - f)[None, :] + lat[i0][:, i1] * f[None, :]
    r1 = lat[i1][:, i0] * (1 - f)[None, :] + lat[i1][:, i1] * f[None, :]
    return r0 * (1 - f)[:, None] + r1 * f[:, None]


def pick_pal(pal_arr, w, r):
    cw = np.cumsum(np.array(w, dtype=np.float64))
    idx = np.searchsorted(cw / cw[-1], r).clip(0, len(pal_arr) - 1)
    return pal_arr[idx]


def voronoi(nx, ny, jitter, seed, size=M, wt=0.0, warp=0.0):
    """Torus Voronoi of a staggered jittered grid (ny even). Returns per column: stone id, distance to the stone's border (voxels),
    and the offset (dx, dy) from the column to its seed (voxels, wrapped)."""
    sx, sy = size / nx, size / ny
    gi, gj = np.meshgrid(np.arange(nx), np.arange(ny))
    gi, gj = gi.ravel(), gj.ravel()
    rowoff = (0.5 + (hh(gj, seed, 3) - 0.5) * 0.5) * sx * (gj % 2) + (hh(gj, seed, 5) - 0.5) * 0.4 * sx  # hand-laid rows: uneven stagger
    px = ((gi + 0.5) * sx + rowoff + (hh(gi, gj, seed, 1) - 0.5) * 2 * jitter * sx) % size
    py = ((gj + 0.5) * sy + (hh(gi, gj, seed, 2) - 0.5) * 2 * jitter * sy) % size
    wgt = (hh(gi, gj, seed, 4) - 0.5) * wt * sx * sx  # bigger and smaller stones (power diagram)
    X, Y = np.meshgrid(np.arange(size) + 0.5, np.arange(size) + 0.5)
    if warp:
        X = X + warp * (pnoise(5, seed + 7, size) - 0.5) * 2
        Y = Y + warp * (pnoise(5, seed + 8, size) - 0.5) * 2
    cgi = np.floor(X / sx).astype(int)
    cgj = np.floor(Y / sy).astype(int)
    d1 = np.full(X.shape, 1e9)
    d2 = np.full(X.shape, 1e9)
    i1 = np.zeros(X.shape, int)
    i2 = np.zeros(X.shape, int)
    for dj in range(-2, 3):
        for di in range(-2, 3):
            sid = ((cgj + dj) % ny) * nx + ((cgi + di) % nx)
            dx = X - px[sid]
            dy = Y - py[sid]
            dx -= size * np.round(dx / size)
            dy -= size * np.round(dy / size)
            d = dx * dx + dy * dy - wgt[sid]
            better1 = d < d1
            better2 = (~better1) & (d < d2)
            d2 = np.where(better1, d1, np.where(better2, d, d2))
            i2 = np.where(better1, i1, np.where(better2, sid, i2))
            d1 = np.where(better1, d, d1)
            i1 = np.where(better1, sid, i1)
    # distance to the bisector between the nearest and second nearest seed
    s1x, s1y, s2x, s2y = px[i1], py[i1], px[i2], py[i2]
    ddx, ddy = s2x - s1x, s2y - s1y
    ddx -= size * np.round(ddx / size)
    ddy -= size * np.round(ddy / size)
    sep = np.sqrt(ddx * ddx + ddy * ddy) + 1e-6
    e = (d2 - d1) / (2 * sep)
    sdx = px[i1] - X
    sdy = py[i1] - Y
    sdx -= size * np.round(sdx / size)
    sdy -= size * np.round(sdy / size)
    return i1, np.maximum(e, 0), sdx, sdy


# ---- the torus fields: height (voxels, 0 = none) and top colour per column -------------------------------------------------------------
class Field:
    def __init__(self, h, col, sid=None, sdx=None, sdy=None):
        self.h, self.col, self.sid, self.sdx, self.sdy = h, col, sid, sdx, sdy


def setts_field(kind, seed):
    cfg = {"main": dict(nx=11, ny=12, jit=0.28, wt=0.40, warp=4.0, hs=(5, 2.6), er=5.0, gap=1.25, tilt=0.38, dark=0.03, crack=0.04),
           "side": dict(nx=9, ny=10, jit=0.30, wt=0.40, warp=4.0, hs=(5, 2.6), er=5.0, gap=1.4, tilt=0.4, dark=0.04, crack=0.05),
           "market": dict(nx=8, ny=10, jit=0.34, wt=0.45, warp=5.0, hs=(4, 3.4), er=6.0, gap=1.5, tilt=0.6, dark=0.05, crack=0.07),
           "rough": dict(nx=6, ny=8, jit=0.42, wt=0.8, warp=6.0, hs=(3, 4.5), er=6.0, gap=3.6, tilt=0.4, dark=0.06, crack=0.0)}[kind]
    sid, e, sdx, sdy = voronoi(cfg["nx"], cfg["ny"], cfg["jit"], seed, wt=cfg.get("wt", 0.0), warp=cfg.get("warp", 0.0))
    p, w, dark = PAL_SETT[kind]
    nst = cfg["nx"] * cfg["ny"]
    ids = np.arange(nst)
    s_col = pick_pal(p, w, hh(ids, seed, 3))
    s_col = np.where((hh(ids, seed, 4) < cfg["dark"])[:, None], dark[None] * (0.9 + 0.2 * hh(ids, seed, 5))[:, None], s_col)
    s_tone = 0.96 + 0.08 * hh(ids, seed, 6)
    s_h = cfg["hs"][0] + cfg["hs"][1] * hh(ids, seed, 7)
    s_tx = (hh(ids, seed, 8) - 0.5) * 2 * cfg["tilt"]
    s_ty = (hh(ids, seed, 9) - 0.5) * 2 * cfg["tilt"]
    X, Y = np.meshgrid(np.arange(M) + 0.5, np.arange(M) + 0.5)
    XI, YI = np.meshgrid(np.arange(M), np.arange(M))
    f = np.sqrt(np.clip(e / cfg["er"], 0, 1))
    rad = 12.0
    tilt = -(s_tx[sid] * sdx + s_ty[sid] * sdy) / rad
    top = s_h[sid] * (0.35 + 0.65 * f) + tilt
    # chipped rims: on the bevel, a voxel knocked off here and there (in clusters, along the edge)
    chip = (e < cfg["er"] * 0.75) & (pnoise(23, seed + 31) > 0.62) & (hh(XI, YI, seed, 32) < 0.7)
    top = top - chip * 1.0
    h = np.maximum(2, np.rint(top)).astype(int)
    # hairline cracks across a few stones: a line through the stone's seed, one voxel down
    ca = hh(sid, seed, 33) * math.pi
    cd = np.abs(sdx * np.sin(ca) - sdy * np.cos(ca)) + 0.8 * (pnoise(17, seed + 34) - 0.5)
    crack = (hh(sid, seed, 35) < cfg["crack"]) & (cd < 0.55) & (e > 1.5)
    h = np.where(crack, np.maximum(2, h - 1), h)
    gapw = cfg["gap"]
    mort = e < gapw
    h = np.where(mort, 1, h)
    # the face: a soft mottle per stone, flecks, a paler worn middle
    mott = pnoise(29, seed + 36) - 0.5
    col = s_col[sid] * (s_tone[sid] * (0.90 + 0.10 * f) * (1.0 + 0.07 * mott) * (1.0 + 0.025 * np.clip((e - 6.0) / 6.0, 0, 1)))[..., None]
    n2 = 0.98 + 0.04 * hh(XI, YI, seed, 11)
    col = col * n2[..., None]
    fl = hh(XI, YI, seed, 37)
    col = np.where((fl < 0.018)[..., None], col * 0.84, np.where((fl > 0.986)[..., None], np.minimum(col * 1.08, 1.0), col))
    col = np.where(chip[..., None], col * 0.95, col)
    col = np.where(crack[..., None], col * 0.62, col)
    mcol = MORTAR[None, None] * (0.72 + 0.36 * hh(XI, YI, seed, 12))[..., None]
    grit = mort & (hh(XI, YI, seed, 38) < 0.14)
    mcol = np.where(grit[..., None], GRIT[(hh(XI, YI, seed, 39) * len(GRIT)).astype(int)] * 0.9, mcol)
    if kind == "rough":  # gaps are filled with meadow dirt; the odd stone is missing altogether
        patch = pnoise(5, seed + 21)[:, :] > 0.66
        missing = (hh(sid, seed, 13) < 0.14) | (patch & (hh(sid, seed, 17) < 0.8))
        mcol = DIRT_PAL[(hh(X.astype(int), Y.astype(int), seed, 14) * len(DIRT_PAL)).astype(int)] * 0.82
        h = np.where(missing & ~mort, 1 + (hh(X.astype(int), Y.astype(int), seed, 15) > 0.8), h)
        col = np.where((missing & ~mort)[..., None], DIRT_PAL[(hh(X.astype(int), Y.astype(int), seed, 16) * len(DIRT_PAL)).astype(int)] * 0.9, col)
    col = np.where(mort[..., None], mcol, col)
    h = np.where(grit, 2, h)
    return Field(h, col.astype(np.float32), sid, sdx, sdy)


def lane_field(seed):
    """Village lane: road-kit dirt (clods, pebbles, tufts) in the meadow dirt palette."""
    X, Y = np.meshgrid(np.arange(M), np.arange(M))
    n1, n2 = pnoise(9, seed + 1), pnoise(27, seed + 2)
    t = 0.6 * n1 + 0.4 * n2
    h = 2 + np.rint(t * 2.4 + hh(X, Y, seed, 3) * 0.8).astype(int)
    ci = np.clip((t * 6 + (hh(X, Y, seed, 4) - 0.5) * 1.6).astype(int), 0, 5)
    col = DIRT_PAL[ci] * (0.76 + 0.10 * hh(X, Y, seed, 5))[..., None]
    rng = np.random.RandomState(seed)
    for _ in range(int(M * M * 0.0016)):  # pebbles
        cx, cy = rng.randint(0, M), rng.randint(0, M)
        r = rng.choice([1, 1, 2, 2, 3])
        c = GRIT[rng.randint(len(GRIT))] * (0.7 + 0.2 * rng.rand())
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                dd = dx * dx + dy * dy
                if dd <= r * r:
                    x, y = (cx + dx) % M, (cy + dy) % M
                    h[y, x] = max(h[y, x], 2 + int(r * 1.2 * (1 - dd / (r * r + 1))) + 1)
                    col[y, x] = c * (0.8 + 0.2 * (1 - dd / (r * r + 1)))
    return Field(h, col.astype(np.float32))


# ---- tile assembly ---------------------------------------------------------------------------------------------------------------------
EDGE = {1: (1, 0), 2: (-1, 0), 4: (0, -1), 8: (0, 1)}  # mask bit -> outward direction in Blender x, y (E +x, W -x, S -y, N +y)


def ragged(t, seed):
    """Verge width in voxels, periodic along the edge with period 1 cell (so it continues into the next cell)."""
    u = (np.asarray(t, dtype=float) % N) / N
    n = 0.0
    for k, (fq, amp) in enumerate(((3, 0.5), (7, 0.3), (13, 0.2))):
        ph = hh(fq, seed, k) * 6.283
        n = n + amp * np.sin(6.283 * fq * u + ph)
    return 9.0 + 6.0 * n


def kerb_profile(d, t, course_seed, L=36):
    """Straight/curved kerb: d = voxels in from the kerb's outer edge, t = voxels along it (world, period 3 cells). Returns height and
    top colour. Two courses of cream-grey blocks, the joints of the upper one half a block off the lower; a bevelled top edge."""
    KW = 15
    inside = (d >= 0) & (d < KW)
    k_lo = np.floor(t / L).astype(int)
    k_hi = np.floor((t + L / 2) / L).astype(int)
    j_lo = (t % L) < 1.0
    j_hi = ((t + L / 2) % L) < 1.0
    rim = (d < 1) | (d >= KW - 1)
    bevel = (d < 2) | (d >= KW - 2)
    h = np.where(rim, np.where(j_lo, 3, 6), np.where(bevel, np.where(j_hi, 6, 11), np.where(j_hi, 6, 12)))
    h = h + (hh(k_hi, course_seed, 21) * 1.99).astype(int) * ((d >= 1) & (d < KW - 1) & ~j_hi) * 0  # (blocks are level: no jitter in height)
    c_lo = KERB_PAL[(hh(k_lo, course_seed, 22) * len(KERB_PAL)).astype(int)]
    c_hi = KERB_PAL[(hh(k_hi, course_seed, 23) * len(KERB_PAL)).astype(int)]
    col = np.where(rim[..., None], c_lo * 0.93, c_hi * 1.0)
    col = np.where((j_hi & ~rim)[..., None], c_lo * 0.7, col)
    col = np.where((j_lo & rim)[..., None], col * 0.6, col)
    col = col * (0.97 + 0.06 * hh(np.rint(d * 3).astype(int), np.rint(t).astype(int), course_seed, 24))[..., None]
    return inside, h, col


CORNER = {16: (1, 1), 32: (-1, 1), 64: (1, -1), 128: (-1, -1)}  # concave corner bits (NE, NW, SE, SW in the Godot view) -> Blender x, y signs
G_BASE = np.array([0.20, 0.29, 0.115], np.float32)
G_TIPS = np.array([V5.PALETTE[k][1] for k in range(6)], np.float32) * 0.82


def grass_fill(zone, h, col, wx, wy, seed):
    """The verge where stones are gone: short meadow grass (a green base and 1-voxel blades in the meadow palette), as the grass
    cell beside it, so a street edge is ragged and soft."""
    r = hh(wx, wy, seed, 61)
    blade = zone & (r < 0.42)
    bh = 3 + (hh(wx, wy, seed, 62) * 6).astype(int)
    tip = G_TIPS[(hh(wx, wy, seed, 63) * 6).astype(int)] * (0.8 + 0.3 * hh(wx, wy, seed, 64))[..., None]
    base = G_BASE[None, None] * (0.85 + 0.3 * hh(wx, wy, seed, 65))[..., None]
    h = np.where(zone, np.where(blade, bh, 2), h)
    col = np.where(blade[..., None], tip, np.where(zone[..., None], base, col))
    return h, col


def tile_columns(spec, i, j, mask=0, kerb=0, extent=RING):
    """Columns (local voxel offsets from the cell centre) of tile (i, j): returns gx, gy, h, col arrays over the window
    [-HALF-1-extent, HALF+extent)^2 and the owned flag."""
    lo, hi = -HALF - extent, HALF + extent
    gl = np.arange(lo, hi)
    GXL, GYL = np.meshgrid(gl, gl)
    wx = i * N + GXL
    wy = j * N + GYL
    ix, iy = (wx + HALF) % M, (wy + HALF) % M
    F = spec["field"]
    h = F.h[iy, ix].copy()
    col = F.col[iy, ix].copy()
    present = np.ones(h.shape, bool)
    seed = spec["seed"]
    # the verge: flagged sides. The neighbour across a flagged side is grass, so nothing there; inside, ragged removal by stone
    for bit, (dx, dy) in EDGE.items():
        if not (mask & bit):
            continue
        d = (HALF - 0.5 - (GXL * dx + GYL * dy))        # voxel centres in from the edge (E: 41.5 - gx)
        along = GYL if dx else GXL
        wal = (j * N + along) if dx else (i * N + along)
        w = ragged(wal, seed + bit)
        present &= d >= 0
        if F.sid is not None:
            sx = GXL + F.sdx[iy, ix]
            sy = GYL + F.sdy[iy, ix]
            sd = HALF - 0.5 - (sx * dx + sy * dy)
            salong = (sy if dx else sx)
            sw = ragged((j * N if dx else i * N) + salong, seed + bit)
            gone = sd < sw
            sunk = (sd < sw + 5)
            h = np.where(sunk & ~gone, np.maximum(1, h - 1 - (hh(F.sid[iy, ix], seed, 31) * 2).astype(int)), h)
            col = np.where((sunk & ~gone)[..., None], col * 0.93 + DIRT_PAL[2][None, None] * 0.07, col)
            h, col = grass_fill((gone | (d < w + 3.0)) & (d >= 0), h, col, GXL + i * N, GYL + j * N, seed)
        else:  # lane etc.: the surface thins out
            gone = d < w
            r = hh(GXL + i * N, GYL + j * N, seed, 34)
            h = np.where(gone, np.where(r < 0.25, 1, 0), h)
    # concave corners: the street goes on along both sides but the diagonal neighbour is grass
    for bit, (cx, cy) in CORNER.items():
        if not (mask & bit) or F.sid is None:
            continue
        ccx, ccy = cx * (HALF - 0.5), cy * (HALF - 0.5)
        dcol = np.hypot(GXL - ccx, GYL - ccy)
        sx = GXL + F.sdx[iy, ix]
        sy = GYL + F.sdy[iy, ix]
        dseed = np.hypot(sx - ccx, sy - ccy)
        wc = 15.0 + 7.0 * (pnoise(5, seed + bit, M)[iy, ix] - 0.5) * 2
        gone = dseed < wc
        sunk = dseed < wc + 5
        h = np.where(sunk & ~gone, np.maximum(1, h - 1 - (hh(F.sid[iy, ix], seed, 31) * 2).astype(int)), h)
        h, col = grass_fill(gone & present & (dcol >= 0), h, col, GXL + i * N, GYL + j * N, seed + bit)
    # the kerb
    for bit, (dx, dy) in EDGE.items():
        if not (kerb & bit):
            continue
        d = (HALF - 0.5 - (GXL * dx + GYL * dy))
        t = (j * N + GYL) if dx else (i * N + GXL)
        ins, kh, kc = kerb_profile(np.floor(d + 0.5), t.astype(float), seed + bit)
        ins &= present
        h = np.where(ins, kh, h)
        col = np.where(ins[..., None], kc, col)
    # tufts of meadow grass in the verge strips of lanes (and sparsely in worn setts)
    own = (GXL >= -HALF - 2) & (GXL < HALF + 2) & (GYL >= -HALF - 2) & (GYL < HALF + 2)
    h = np.where(present, h, 0)
    return GXL, GYL, h, col, own


def stack(gx, gy, h, col, sel):
    """Voxel list of the selected columns (each filled from z = 0 to its height; lower voxels a little darker)."""
    sel = sel & (h > 0)
    gx, gy, h, col = gx[sel], gy[sel], h[sel], col[sel]
    hm = int(h.max()) if len(h) else 0
    xs, ys, zs, cs = [], [], [], []
    for k in range(hm):
        m = h > k
        top = (h[m] - 1 - k)
        tone = np.where(top == 0, 1.0, np.where(top < 3, 0.86, 0.72))
        xs.append(gx[m]); ys.append(gy[m]); zs.append(np.full(m.sum(), k))
        cs.append(np.clip(col[m] * tone[:, None], 0, 1))
    if not xs:
        return None
    return (np.concatenate(xs), np.concatenate(ys), np.concatenate(zs), np.concatenate(cs))


def render_tile(GXL, GYL, h, col, own, out, samples, solid_ground=True):
    C.reset()
    G._mats.clear()
    scene = bpy.context.scene
    scene.cycles.samples = samples
    cam = C.camera(round(128 * C.ART_SCALE), round(128 * C.ART_SCALE), base_from_bottom=round(32 * C.ART_SCALE), ss=2)
    cam.data.ortho_scale /= 2
    C.lights()
    for name, sel, hold in (("own", own, False), ("rim", ~own, True)):
        v = stack(GXL, GYL, h, col, sel)
        if v is None:
            continue
        V, Cc, F = V5.vox_mesh([v])
        o = G.build_obj(name, V, Cc, F, G.mat(False), hold)
        o.data.polygons.foreach_set("use_smooth", np.zeros(len(F), dtype=bool))
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    px = C.downsample(C.load_rgba(out), 4)
    # Ground must be opaque inside its diamond: pixels the holdout rim hid (behind the front neighbour's stones) are filled with a
    # mortar tone, else a neighbour that is flat (floor, grass) leaves a void line along the diamond edge.
    yy, xx = np.mgrid[0:px.shape[0], 0:px.shape[1]]
    dm = np.abs(xx + 0.5 - 64) / 64 + np.abs(yy + 0.5 - 96) / 32
    if solid_ground:  # a ~1.5 px bleed past the diamond (edge colours pulled out) so neighbours never leave a seam line
        fr = (dm > 1.0) & (dm <= 1.04)
        k = 0.985 / np.maximum(dm, 1e-6)
        sxp = np.clip(np.rint(64 + (xx + 0.5 - 64) * k - 0.5).astype(int), 0, 127)
        syp = np.clip(np.rint(96 + (yy + 0.5 - 96) * k - 0.5).astype(int), 0, 127)
        px = np.where(fr[..., None], px[syp, sxp], px)
        dm = np.where(fr, 1.0, dm)
    inside = (dm <= 1.0) if solid_ground else np.zeros(dm.shape, bool)
    solid = px[..., 3] > 0.9
    fill = px[..., :3][solid & (dm < 0.8)].mean(0) * 0.72 if (solid & (dm < 0.8)).any() else np.array([0.2, 0.2, 0.2])
    a = px[..., 3:4]
    m = inside[..., None]
    px[..., :3] = np.where(m, px[..., :3] * a + fill[None, None] * (1 - a), px[..., :3])
    px[..., 3:4] = np.where(m, 1.0, a)
    C.save_rgba(px, out)
    return px


# ---- island kerb (non-torus): a ring of kerb blocks round a grass disc centred on the centre of cell (0, 0) -------------------------------
ISLAND_R = 1.55 * N       # grass disc radius (voxels)


def island_columns(spec, ci, cj, extent=RING):
    lo, hi = -HALF - extent, HALF + extent
    gl = np.arange(lo, hi)
    GXL, GYL = np.meshgrid(gl, gl)
    wx, wy = ci * N + GXL, cj * N + GYL
    ix, iy = (wx + HALF) % M, (wy + HALF) % M
    F = spec["field"]
    h, col = F.h[iy, ix].copy(), F.col[iy, ix].copy()
    r = np.sqrt((wx + 0.0) ** 2 + (wy + 0.0) ** 2)
    ring_r = ISLAND_R
    d = (r - ring_r)                           # kerb outer edge is at the grass side here: d measured from the disc outwards
    KW = 15
    nblk = int(round(2 * math.pi * (ring_r + KW / 2) / 36))
    ang = np.arctan2(wy, wx)
    t = (ang % (2 * math.pi)) / (2 * math.pi) * nblk * 36
    ins, kh, kc = kerb_profile(np.floor(KW - 1 - d + 0.5) , t, spec["seed"] + 7)   # outer rim of the profile faces the paving
    ins = ins & (d >= 0) & (d < KW)
    h = np.where(ins, kh, h)
    col = np.where(ins[..., None], kc, col)
    inner = d < 0
    h = np.where(inner, 0, h)
    own = (GXL >= -HALF - 2) & (GXL < HALF + 2) & (GYL >= -HALF - 2) & (GYL < HALF + 2)
    return GXL, GYL, h, col, own


# ---- jobs ---------------------------------------------------------------------------------------------------------------------------------
def fields():
    return {"setts": dict(field=setts_field("main", 101), seed=101),
            "side": dict(field=setts_field("side", 202), seed=202),
            "market": dict(field=setts_field("market", 505), seed=505),
            "rough": dict(field=setts_field("rough", 303), seed=303),
            "lane": dict(field=lane_field(404), seed=404)}


MASK_SLOTS = [1, 2, 4, 8, 5, 6, 9, 10, 16, 32, 64, 128]


def job_list(jobs):
    """(file stem, spec name, i, j, mask, kerb) for each tile of the requested jobs."""
    L = []
    ph = [(a, b) for b in range(P) for a in range(P)]
    if "setts" in jobs:
        L += [("setts_%d_%d" % p, "setts", p[0], p[1], 0, 0) for p in ph]
    if "side" in jobs:
        # interior + the masks the 6x6 patch (street along Godot x at rows 2..4) needs: N edge on row 2 (j phase 1), S edge on row 4 (j phase 2)
        L += [("side_%d_%d" % p, "side", p[0], p[1], 0, 0) for p in ph]
        L += [("side_%d_1_m8" % a, "side", a, 1, 8, 0) for a in range(P)]
        L += [("side_%d_2_m4" % a, "side", a, 2, 4, 0) for a in range(P)]
        L += [("side_%d_0_m8" % a, "side", a, 0, 8, 0) for a in range(P)]   # a second set of rows, for the wider mock-ups
        L += [("side_%d_0_m4" % a, "side", a, 0, 4, 0) for a in range(P)]
        L += [("side_%d_1_m4" % a, "side", a, 1, 4, 0) for a in range(P)]
        L += [("side_%d_2_m8" % a, "side", a, 2, 8, 0) for a in range(P)]
    if "market" in jobs:
        L += [("market_%d_%d" % p, "market", p[0], p[1], 0, 0) for p in ph]
    if "rough" in jobs:
        L += [("rough_%d_%d" % p, "rough", p[0], p[1], 0, 0) for p in ph]
    if "kerb" in jobs:
        # straight kerb on the N side (bit 8) and S side (bit 4) of a setts street cell, for the 3 phases of the street row
        for b in range(P):
            L += [("kerb_%d_%d_N" % (a, b), "setts", a, b, 0, 8) for a in range(P)]
            L += [("kerb_%d_%d_S" % (a, b), "setts", a, b, 0, 4) for a in range(P)]
    for gname, kname in (("setts", "setts"), ("market", "market"), ("rough", "rough")):
        if "mask_" + gname in jobs:
            for slot in MASK_SLOTS:
                L += [("%sm%d_%d_%d" % (gname, slot, a, b), kname, a, b, slot, 0) for b in range(P) for a in range(P)]
    if "lane" in jobs:
        L += [("lane_%d_%d" % p, "lane", p[0], p[1], 0, 0) for p in ph]
    if "lanes" in jobs:  # the lane patch (2 cells wide along Godot x): N-edge row and S-edge row, with the wheel ruts
        L += [("lanev_%d_%d_N" % (a, b), "lane", a, b, 8, 0) for a in range(P) for b in range(P)]
        L += [("lanev_%d_%d_S" % (a, b), "lane", a, b, 4, 0) for a in range(P) for b in range(P)]
    return L


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = argv[0]
    os.makedirs(out, exist_ok=True)
    arg = lambda k, d: next((a.split("=", 1)[1] for a in argv if a.startswith("--%s=" % k)), d)  # noqa: E731
    samples = int(arg("samples", "24"))
    jobs = arg("job", "setts").split(",")
    only = arg("only", "")
    F = fields()
    total = 0
    for stem, kind, i, j, mask, kerb in job_list(jobs):
        if only and only not in stem:
            continue
        spec = F[kind]
        t = time.time()
        GXL, GYL, h, col, own = tile_columns(spec, i, j, mask, kerb)
        if stem.startswith(("lane_", "lanev_")):
            h, col = lane_ruts(h, col, GXL, GYL, i, j, spec, ruts=stem.startswith("lanev_"))
        render_tile(GXL, GYL, h, col, own, os.path.join(out, stem + ".png"), samples, solid_ground=True)
        total += 1
        print("[%5.0fs] %s %.1fs" % (time.time() - T0, stem, time.time() - t), flush=True)
    if "island" in jobs:
        spec = F["setts"]
        for cj in range(-2, 3):
            for ci in range(-2, 3):
                GXL, GYL, h, col, own = island_columns(spec, ci, cj)
                ownsel = own & (h > 0)
                # does the ring (kerb) touch this cell? (kerb voxels are those taller than the setts: h > 8)
                if not (h[own] > 7).any():
                    continue
                stem = "island_%d_%d" % (ci, cj)
                if only and only not in stem:
                    continue
                t = time.time()
                render_tile(GXL, GYL, h, col, own, os.path.join(out, stem + ".png"), samples, solid_ground=False)
                total += 1
                print("[%5.0fs] %s %.1fs" % (time.time() - T0, stem, time.time() - t), flush=True)
    print("tiles", total, "in %.0fs" % (time.time() - T0), flush=True)


def lane_ruts(h, col, GXL, GYL, i, j, spec, ruts):
    """Wheel ruts along Blender x at +-0.22 cell from the cell centre, a grass strip between them, tufts along the verge."""
    if ruts:
        for off in (-0.22, 0.22):
            yy = GYL - off * N
            rut = np.abs(yy) < 3.5
            h = np.where(rut & (h > 0), np.maximum(1, h - 2), h)
            col = np.where(rut[..., None], col * 0.78, col)
        mid = (np.abs(GYL) < 3) & (h > 0)
        r = hh(GXL + i * N, GYL + j * N, 41)
        tuft = mid & (r < 0.07)
        h = np.where(tuft, 3 + (hh(GXL + i * N, GYL + j * N, 42) * 4).astype(int), h)
        gcol = np.array([V5.PALETTE[k][1] for k in range(6)])
        gi = (hh(GXL + i * N, GYL + j * N, 43) * 6).astype(int)
        col = np.where(tuft[..., None], gcol[gi], col)
    # a few grass tufts through the dirt anywhere (sparse), so the lane reads as a worn path
    r = hh(GXL + i * N, GYL + j * N, 44)
    tuft = (r < 0.004) & (h > 0)
    h = np.where(tuft, 3 + (hh(GXL + i * N, GYL + j * N, 45) * 3).astype(int), h)
    gcol = np.array([V5.PALETTE[k][1] for k in range(6)])
    col = np.where(tuft[..., None], gcol[(hh(GXL + i * N, GYL + j * N, 46) * 6).astype(int)], col)
    return h, col


main()
