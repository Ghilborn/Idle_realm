"""Kit v4 road ground (owner 2026-12-20: "update the quality of road (all types) tiles"): the game's road and street ground
tiles rebuilt as height fields on the kit's voxel lattice (kit3_pieces: GV = 1/66 unit across, VZ = 1 sheet px high) and
rendered through the kit's own voxel path (kit3_render.make_objects, the kit lighting), the same way kit4_floor3d makes the
kit v4 floors, so streets, floors and walls read as one set.

Every kind is a P = 3 torus (3 x 3 cells, 198 x 198 voxels): the game picks the variant by cell (TerrainArt._tp: index
x mod 3 + 3 * (y mod 3)), and stones cross cell edges the way they do on a real street. Tiles are terrain-sheet tiles:
128 x 128 px, the cell diamond in the bottom 64 px (anchor (64, 96)), art scale 2.0.

    setts   COBBLE (row 10, 0-8): town streets and squares (owner 2026-12-10: one town stone, pale cool grey setts)
    trade   MARKET_COBBLE (row 21, 0-8): the trade roads; also the source of the in-game PAVED curve pictures
    dirt    ROAD_DIRT (row 10, 9-17): lanes, alleys, village and town streets, country trails, cave floors (so: no grass)
    mask    PAVE_MASKS grade 0 (rows 22+): town setts ending in a ragged meadow verge; slots E W S N, the corners ES WS EN WN,
            the concave corners NE NW SE SW; 12 slots x 9 phases

    ~/bpyenv/bin/python tools/blender/kit4_roads.py -- <out dir> [--kinds=setts,trade,dirt,mask] [--samples=48]
                                                         [--only=<substring of tile name>]
Writes <out dir>/<kind>_<k>.png (k = the game's variant index 0..8) and mask_<slot>_<k>.png; `kit4_roads_install.py`
packs them into terrain.png.
"""
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import bpy  # noqa: E402,F401
import kit3_render as KR  # noqa: E402
import kit3_pieces as P  # noqa: E402

GV, VZ = P.GV, P.VZ
N = 66                       # voxels per cell
PER = 3                      # torus period in cells
M = N * PER                  # 198
AREA = 1.5                   # field: the cell and a ring of context
T0 = time.time()


def log(*a):
    print("[%5.0fs]" % (time.time() - T0), *a, flush=True)


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float64) / 255.0


def pal(hs):
    return np.array([rgb(h) for h in hs])


def noise(seed, freqs=((1, 3), (3, 6), (6, 11)), amp=(1.0, 0.5, 0.25), n=M):
    """Smooth periodic noise on the n x n torus (whole-period waves), about -1..1."""
    rng = np.random.default_rng(seed)
    u = np.arange(n)[:, None] / n * 2 * np.pi
    v = np.arange(n)[None, :] / n * 2 * np.pi
    out = np.zeros((n, n))
    tot = 0.0
    for (f0, f1), a in zip(freqs, amp):
        for _ in range(3):
            fx, fy = rng.integers(-f1, f1 + 1, 2)
            if fx == 0 and fy == 0:
                fx = f0
            out += a * np.sin(fx * u + fy * v + rng.uniform(0, 2 * np.pi))
            tot += a
    return out / tot * 1.7


def hash2(seed, n=M):
    return np.random.default_rng(seed).random((n, n))


# ---------------------------------------------------------------------------------------------------------------
# Stones: a jittered Voronoi on the torus
# ---------------------------------------------------------------------------------------------------------------
def voronoi(spacing, jitter, seed, stretch=1.0):
    """(label per voxel, distance to the stone's edge in voxels, seed points (k, 2)). `stretch` > 1 makes stones longer in x."""
    rng = np.random.default_rng(seed)
    nx = max(3, int(round(M / (spacing * stretch))))
    ny = max(3, int(round(M / spacing)))
    sx, sy = M / nx, M / ny
    a, b = np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij")
    off = np.where(b % 2 == 1, 0.5, 0.0)          # brick-like stagger of the rows, then jitter
    px = (a + 0.5 + off + jitter * rng.uniform(-0.5, 0.5, a.shape)) * sx
    py = (b + 0.5 + jitter * rng.uniform(-0.5, 0.5, b.shape)) * sy
    pts = np.stack([px.ravel() % M, py.ravel() % M], 1)
    X, Y = np.meshgrid(np.arange(M) + 0.5, np.arange(M) + 0.5, indexing="ij")
    best = np.full((M, M), 1e9)
    sec = np.full((M, M), 1e9)
    lab = np.zeros((M, M), np.int32)
    bx = np.zeros((M, M))
    by = np.zeros((M, M))
    for k, (qx, qy) in enumerate(pts):
        dx = (X - qx + M / 2) % M - M / 2
        dy = (Y - qy + M / 2) % M - M / 2
        d = np.hypot(dx / stretch, dy)
        closer = d < best
        sec = np.where(closer, best, np.minimum(sec, d))
        bx = np.where(closer, qx, bx)
        by = np.where(closer, qy, by)
        lab = np.where(closer, k, lab)
        best = np.where(closer, d, best)
    # distance to the bisector with the second nearest point, approximately (d2 - d1) / 2 in the stretched metric
    edge = (sec - best) * 0.5
    return lab, edge, pts


def stones(kind, seed):
    """(top px, colour rgb, floor px, stone label or -1 in joints) for a paved kind."""
    if kind == "setts":
        spacing, jit, joint, stretch = 13.5, 0.8, 1.7, 1.15
        P_ = pal(["#b6b9c0", "#b0b4bc", "#bbbcc0", "#adb1b9", "#b9b8b5", "#a9adb5"])
        mortar, sink = rgb("#6b6a6c"), -4
        dome, tilt, wear = 1.6, 0.03, 0.5
    else:  # trade: larger, worn, warmer field stone of the country roads
        spacing, jit, joint, stretch = 17.0, 0.95, 2.1, 1.0
        P_ = pal(["#b7b3ab", "#ada9a1", "#bcb5a8", "#a8a6a2", "#b3aea4", "#a29e95", "#c1baab"])
        mortar, sink = rgb("#7d6f5a"), -4
        dome, tilt, wear = 1.4, 0.05, 0.9
    rng = np.random.default_rng(seed)
    lab, edge, pts = voronoi(spacing, jit, seed, stretch)
    K = len(pts)
    h0 = rng.choice([-1, 0, 0, 0, 1, 1], K) if kind == "trade" else rng.choice([0, 0, 0, 1], K)
    tx, ty = rng.uniform(-tilt, tilt, K), rng.uniform(-tilt, tilt, K)
    tone = rng.uniform(0.93, 1.06, K) if kind == "setts" else rng.uniform(0.9, 1.08, K)
    pc = P_[rng.integers(0, len(P_), K)] * tone[:, None]
    rare = rng.random(K)
    warm = 0.03 if kind == "setts" else 0.06
    pc[rare < warm] *= np.array([1.05, 1.02, 0.95])           # a few warmer stones
    pc[(rare >= warm) & (rare < warm + 0.05)] *= 0.88          # a few darker ones
    X, Y = np.meshgrid(np.arange(M) + 0.5, np.arange(M) + 0.5, indexing="ij")
    dx = (X - pts[lab, 0] + M / 2) % M - M / 2
    dy = (Y - pts[lab, 1] + M / 2) % M - M / 2
    wn = noise(seed + 3, freqs=((4, 9), (8, 15), (12, 21)))
    rough = noise(seed + 4, freqs=((9, 17), (15, 27), (21, 33)), amp=(1.0, 0.7, 0.5))
    pit = hash2(seed + 5)
    # joint width wavers a little along its length
    jw = joint * (1.0 + 0.25 * wn)
    is_joint = edge < jw * 0.5
    e = edge - jw * 0.5                                         # voxels inside the stone from its rim
    w = wear * (1.0 + 0.6 * wn)
    rim = np.where(e < 0.8 + w, -2, np.where(e < 1.8 + 2.0 * w, -1, 0))
    cap = np.clip(e / 6.0, 0, 1)
    ra = 0.18 if kind == "setts" else 0.35
    top = h0[lab] + np.round(tx[lab] * dx + ty[lab] * dy + dome * cap + ra * rough) + rim
    top = np.where(pit > (0.993 if kind == "setts" else 0.985), top - 1, top)
    col = pc[lab] * (1.0 + 0.03 * rough)[..., None]
    col = col * np.where(rim < 0, 0.94, 1.0)[..., None]         # (the shader adds the crevice grime)
    # cracked stones (trade): a dark line through a few
    if kind == "trade":
        crack = (rare[lab] > 0.93) & (np.abs(dx * math.cos(1.0) + dy * math.sin(1.0) + 1.5 * wn) < 0.7)
        top = np.where(crack, top - 2, top)
        col = np.where(crack[..., None], col * 0.6, col)
    # joints: sand-and-grit mortar (town) or packed earth with grit (trade)
    g = hash2(seed + 6)
    grit = np.where(g < 0.25, 1, 0)
    mcol = mortar * (0.86 + 0.24 * hash2(seed + 7))[..., None]
    if kind == "trade":
        mcol = np.where((g > 0.85)[..., None], rgb("#8f8a80") * 0.9, mcol)
    top = np.where(is_joint, sink + grit + np.round(0.6 * wn), top)
    col = np.where(is_joint[..., None], mcol, col)
    floor = np.full((M, M), sink - 2, np.int32)
    stone = np.where(is_joint, -1, lab)
    return top.astype(np.int32), col, floor, stone, pts, edge


def dirt(seed):
    """Beaten earth with real relief (owner 2026-12-20: "make it more 3d"): low swells and hollows, worn wheel tracks, raised
    clods with crumbled edges, half-buried stones standing proud, fine grit, a net of shallow dried cracks in the hollows.
    No grass: the tile is also the cave floor."""
    rng = np.random.default_rng(seed)
    base = pal(["#c3ad8e", "#b8a285", "#ad9776", "#c9b698", "#a58f6c", "#b4a07f"])
    low = noise(seed + 1, freqs=((1, 2), (2, 4), (3, 6)))
    mid = noise(seed + 2, freqs=((5, 9), (8, 14), (12, 19)))
    fine = noise(seed + 3, freqs=((14, 25), (22, 35), (30, 45)), amp=(1.0, 0.8, 0.6))
    X, Y = np.meshgrid(np.arange(M) + 0.5, np.arange(M) + 0.5, indexing="ij")
    top = 2.2 * low + 1.2 * mid + 0.5 * fine
    ci = (hash2(seed + 4) * len(base)).astype(int)
    col = base[ci] * (0.93 + 0.07 * hash2(seed + 5))[..., None]
    col = col * (1.0 + 0.06 * low - 0.05 * np.clip(mid, 0, 1))[..., None]
    # worn tracks along both axes (wavering, a little lower and darker, compacted smooth)
    track = np.zeros((M, M))
    for ax in (0, 1):
        for k in range(2):
            ph = rng.uniform(0, M)
            t = (X if ax == 1 else Y)
            s_ = (Y if ax == 1 else X)
            wob = 4.0 * np.sin(2 * np.pi * s_ / M * (1 + k) + rng.uniform(0, 6.28))
            d = np.abs(((t - ph - wob) + M / 2) % M - M / 2)
            track = np.maximum(track, np.clip(1.0 - d / 4.5, 0, 1) ** 1.5 * (0.6 + 0.4 * (low > -0.4)))
    top = top - 2.2 * track
    top = top * (1.0 - 0.5 * track) + 0.0
    col = col * (1.0 - 0.08 * track)[..., None]
    # dried cracks in the hollows: a Voronoi net, one voxel down, darker
    nx = 14
    pts = rng.uniform(0, M, (nx * nx, 2))
    d1 = np.full((M, M), 1e9)
    d2 = np.full((M, M), 1e9)
    for qx, qy in pts:
        dd = np.hypot((X - qx + M / 2) % M - M / 2, (Y - qy + M / 2) % M - M / 2)
        d2 = np.where(dd < d1, d1, np.minimum(d2, dd))
        d1 = np.minimum(d1, dd)
    crack = ((d2 - d1) < 0.9) & (low < -0.15) & (track < 0.3)
    top = np.where(crack, top - 1.5, top)
    col = np.where(crack[..., None], col * 0.72, col)
    top = np.round(top)
    # grit: single voxels of lighter and darker gravel, some a voxel proud
    g = hash2(seed + 6)
    gr = pal(["#a49d90", "#8f8a80", "#b3a995", "#7d7c78", "#d2c4a8"])
    gi = (hash2(seed + 7) * len(gr)).astype(int)
    gm = g < 0.14
    col = np.where(gm[..., None], gr[gi] * (0.9 + 0.2 * hash2(seed + 8))[..., None], col)
    top = np.where(g < 0.06, top + 1, top)
    # clods: raised lumps of earth, crumbled edges
    for _ in range(34):
        cx, cy = rng.uniform(0, M, 2)
        r = rng.uniform(2.0, 4.5)
        dx = (X - cx + M / 2) % M - M / 2
        dy = (Y - cy + M / 2) % M - M / 2
        d = np.hypot(dx, dy) / r * (1.0 + 0.35 * (hash2(seed + 11) - 0.5))
        m = d < 1.0
        hgt = rng.uniform(1.5, 3.0)
        top = np.where(m, np.maximum(top, np.round(top + hgt * (1.0 - d ** 2))), top)
        col = np.where(m[..., None], col * (1.0 + 0.06 * (1.0 - d))[..., None], col)
    # half-buried stones, standing proud, rounded
    sp = pal(["#9c968b", "#8a8478", "#aaa294", "#7f7a72", "#b1a690", "#a39a8a"])
    for _ in range(40):
        cx, cy = rng.uniform(0, M, 2)
        r = rng.uniform(1.4, 3.8)
        el = rng.uniform(0.7, 1.35)
        dx = (X - cx + M / 2) % M - M / 2
        dy = (Y - cy + M / 2) % M - M / 2
        d = np.hypot(dx * el, dy / el) / r
        m = d < 1.0
        hgt = rng.integers(2, 6)
        c = sp[rng.integers(0, len(sp))] * rng.uniform(0.9, 1.1)
        top = np.where(m, np.maximum(top, np.round(top + hgt * np.sqrt(np.clip(1.0 - d * d, 0, 1)))), top)
        col = np.where(m[..., None], c * (1.0 + 0.14 * (0.5 - d))[..., None], col)
        ring_ = (d >= 1.0) & (d < 1.35)           # a darker ring of earth round its foot
        col = np.where(ring_[..., None], col * 0.9, col)
    floor = np.full((M, M), int(top.min()) - 2, np.int32)
    return top.astype(np.int32), col, floor


# ---------------------------------------------------------------------------------------------------------------
# Verge masks (town setts into meadow grass)
# ---------------------------------------------------------------------------------------------------------------
G_BASE = rgb("#3c5222")
G_TIPS = pal(["#79a83a", "#8cb840", "#6fa036", "#94c04a", "#82b23c", "#9cc650"]) * 0.68
SIDES = {1: "E", 2: "W", 4: "S", 8: "N"}
CONCAVE = {16: (1, 1), 32: (-1, 1), 64: (1, -1), 128: (-1, -1)}    # Godot NE NW SE SW as Blender corner signs (x, y)
SLOTS = [1, 2, 4, 8, 5, 6, 9, 10, 16, 32, 64, 128]


def ragged(t, seed, base=12.0, amp=8.0):
    """Verge depth in voxels, periodic along the edge with period 1 cell (continues into the next cell)."""
    u = (np.asarray(t, float) % N) / N
    rng = np.random.default_rng(seed)
    n = 0.0
    for fq, a in ((2, 0.5), (5, 0.3), (11, 0.2)):
        n = n + a * np.sin(2 * np.pi * fq * u + rng.uniform(0, 2 * np.pi))
    return base + amp * n


def verge_zone(slot, XL, YL, GX, GY, seed):
    """True where the verge is, over local cell coords XL, YL (voxels from the cell centre, Blender axes)."""
    z = np.zeros(XL.shape, bool)
    for bit, s in SIDES.items():
        if not (slot & bit):
            continue
        if s == "E":
            z |= XL > N / 2 - ragged(GY, seed + 1)
        elif s == "W":
            z |= XL < -N / 2 + ragged(GY, seed + 2)
        elif s == "S":     # Godot +y = Blender -y
            z |= YL < -N / 2 + ragged(GX, seed + 3)
        elif s == "N":
            z |= YL > N / 2 - ragged(GX, seed + 4)
    if slot in CONCAVE:
        sx, sy = CONCAVE[slot]
        dx, dy = XL - sx * N / 2, YL - sy * N / 2
        ang = np.arctan2(dy, dx)
        z |= np.hypot(dx, dy) < 15.0 + 4.0 * np.sin(3 * ang + seed)
    return z


def apply_verge(top, col, stone, pts, slot, phase, seed):
    """Setts whose seed falls in the verge (or which come within 3 voxels of a verge edge line) are gone, the verge grows short
    meadow grass; the pattern is the torus's, the zone the cell's (so the context ring beyond a verge side is grass)."""
    pi, pj = phase
    # pattern coords of the cell centre for this phase
    cx, cy = pi * N + N / 2, pj * N + N / 2
    X, Y = np.meshgrid(np.arange(M) + 0.5, np.arange(M) + 0.5, indexing="ij")
    XL = (X - cx + M / 2) % M - M / 2
    YL = (Y - cy + M / 2) % M - M / 2
    z = verge_zone(slot, XL, YL, X, Y, seed)
    # a stone is gone where its seed is in the verge, or where much of it is
    K = len(pts)
    sxl = (pts[:, 0] - cx + M / 2) % M - M / 2
    syl = (pts[:, 1] - cy + M / 2) % M - M / 2
    gone = verge_zone(slot, sxl, syl, pts[:, 0], pts[:, 1], seed)
    tot = np.bincount(stone[stone >= 0], minlength=K)
    inz = np.bincount(stone[(stone >= 0) & z], minlength=K)
    gone |= inz > 0.35 * np.maximum(tot, 1)
    grass = z.copy()
    grass |= (stone >= 0) & gone[np.maximum(stone, 0)]
    # joints touching a gone stone or the verge turn to grass too
    near = grass.copy()
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        near |= np.roll(np.roll(grass, d[0], 0), d[1], 1)
    grass |= (stone < 0) & near
    r = hash2(seed + 61)
    blade = grass & (r < 0.45)
    bh = 1 + (hash2(seed + 62) ** 2 * 3).astype(int)     # (short: as low as the meadow grass tile beside it)
    tip = G_TIPS[(hash2(seed + 63) * len(G_TIPS)).astype(int)] * (0.8 + 0.3 * hash2(seed + 64))[..., None]
    base = G_BASE * (0.85 + 0.3 * hash2(seed + 65))[..., None]
    # the grass sits on earth a pixel above the joints, rising to the setts' level
    top = np.where(grass, np.where(blade, bh, -1), top)
    col = np.where(blade[..., None], tip, np.where(grass[..., None], base, col))
    # (moss creeps into the joints by the verge)
    moss = (stone < 0) & ~grass & np.roll(near, 1, 0) & (r < 0.55)
    col = np.where(moss[..., None], G_BASE * 1.2, col)
    return top, col


# ---------------------------------------------------------------------------------------------------------------
# Field and render
# ---------------------------------------------------------------------------------------------------------------
class HField:
    bounds = P.Field.bounds

    def __init__(self, lab, col, o, i0):
        self.i0 = np.asarray(i0, int)
        self.lab = lab
        self.col = col
        self.cls = np.where(lab > 0, P.CLS_SOLID, 0).astype(np.uint8)
        self.o = np.asarray(o, float)
        self.vs = np.array([GV, GV, VZ])
        self.n = lab.shape


def make_field(top, col, floor, phase, own):
    pi, pj = phase
    i0 = int(round(-AREA / GV))
    nx = int(round(2 * AREA / GV))
    I = (np.arange(nx) + i0 + N // 2 + pi * N) % M
    J = (np.arange(nx) + i0 + N // 2 + pj * N) % M
    T = top[np.ix_(I, J)]
    B = floor[np.ix_(I, J)]
    C = col[np.ix_(I, J)]
    k0, k1 = int(B.min()), int(T.max()) + 1
    nz = k1 - k0
    kk = np.arange(k0, k1)[None, None, :]
    occ = (kk >= B[..., None]) & (kk < T[..., None] + 1)
    X = (np.arange(nx) + i0 + 0.5) * GV
    XX, YY = np.meshgrid(X, X, indexing="ij")
    x0, x1, y0, y1 = own
    ownm = (XX >= x0) & (XX < x1) & (YY >= y0) & (YY < y1)
    lab = np.where(occ, np.where(ownm[..., None], 1, 2), 0).astype(np.uint8)
    c8 = np.round(np.clip(C, 0, 1) * 255).astype(np.uint8)
    col8 = np.broadcast_to(c8[:, :, None, :], (nx, nx, nz, 3)).copy()
    return HField(lab, col8, (i0 * GV, i0 * GV, k0 * VZ), (i0, i0, k0))


def render_tile(scene, name, F, tmp, samples, low=0.11):
    import kit4_voxel as KV
    objs, _ = KR.make_objects(F)
    for ob in objs:
        if ob.pass_index != 1:
            ob.visible_camera = False
    cut = KV.cut_object(F)
    if cut is not None:
        objs.append(cut)
    lo, hi = F.bounds([1])
    KR.RIG["bounce"].location.z = -low
    KR.RIG["ground"].location.z = -low
    win = KR.win_of(KR.corners(lo, hi))
    KR.set_mode(scene, "day", objs, [])
    KR.RIG["ground"].hide_render, KR.RIG["bounce"].hide_render = True, False
    KR.window(scene, win)
    scene.cycles.samples = samples
    img, dt = KR.rnd(scene, tmp, seed=abs(hash(name)) % 1000, tag=name)
    KR.clear(objs, [])
    r = KR.trim(img, win)
    if r is None:
        return None, dt
    im, (ax, ay) = r
    tile = np.zeros((128, 128, 4), np.float32)
    ox, oy = 64 - ax, 96 - ay
    h, w = im.shape[:2]
    sy0, sx0 = max(0, -oy), max(0, -ox)
    dy0, dx0 = max(0, oy), max(0, ox)
    hh, ww = min(h - sy0, 128 - dy0), min(w - sx0, 128 - dx0)
    tile[dy0:dy0 + hh, dx0:dx0 + ww] = im[sy0:sy0 + hh, sx0:sx0 + ww]
    return tile, dt


def save_png(tile, path):
    from PIL import Image
    a = np.clip(tile, 0, 1)
    Image.fromarray(np.round(a * 255).astype(np.uint8), "RGBA").save(path)


def game_phase(k):
    """Game variant index k = a + 3 b (a = x mod 3, b = y mod 3) -> Blender torus phase (i, j) (Blender y = -Godot y)."""
    a, b = k % 3, k // 3
    return a, (-b) % 3


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(argv[0])
    o = dict((a[2:].split("=", 1) + [""])[:2] for a in argv[1:] if a.startswith("--"))
    samples = int(o.get("samples", 48))
    kinds = o.get("kinds", "setts,trade,dirt,mask").split(",")
    only = o.get("only")
    slots = [int(s) for s in o["slots"].split(",")] if "slots" in o else SLOTS
    phases = [int(s) for s in o["phases"].split(",")] if "phases" in o else list(range(9))
    os.makedirs(out, exist_ok=True)
    scene = KR.setup(samples)
    tmp = os.path.join(out, "_tmp.png")
    q = 0.5 + 0.5 * GV
    own = (-q, q, -q, q)
    pats = {}
    for kind in kinds:
        if kind in ("setts", "mask"):
            pats.setdefault("setts", stones("setts", 71))
        elif kind == "trade":
            pats["trade"] = stones("trade", 83)
        elif kind == "dirt":
            pats["dirt"] = dirt(97)
    for kind in kinds:
        jobs = []
        if kind == "mask":
            for s in slots:
                for k in phases:
                    jobs.append((f"mask_{s}_{k}", s, k))
        else:
            for k in phases:
                jobs.append((f"{kind}_{k}", 0, k))
        for name, slot, k in jobs:
            if only and only not in name:
                continue
            ph = (k % 3, k // 3) if kind == "mask" else game_phase(k)   # (PAVE_MASKS index a + 3 * ((-y) mod 3))
            if kind == "dirt":
                top, col, floor = pats["dirt"]
            else:
                top, col, floor, stone, pts, _e = pats["setts" if kind == "mask" else kind]
                if kind == "mask":
                    top, col = apply_verge(top, col, stone, pts, slot, ph, 101 + slot)
            F = make_field(top, col, floor, ph, own)
            tile, dt = render_tile(scene, name, F, tmp, samples)
            if tile is None:
                log("EMPTY", name)
                continue
            save_png(tile, os.path.join(out, name + ".png"))
            log(f"{name}: render {dt:.1f}s")
    if os.path.exists(tmp):
        os.remove(tmp)
    log("done")


if __name__ == "__main__":
    main()
