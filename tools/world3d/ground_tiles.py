#!/usr/bin/env python3
"""The ground of the existing game carried over into 3D. Paving: its own stones, laid by its own generator (tools/blender/roads4_setts.py:
the same layout, sizes, colours, chips and cracks), but as smooth stones with a height instead of voxels. Grass: blades one by one in the
colours and measures of tools/blender/ground_v5.py. Needs only numpy and Pillow.

  python3 tools/world3d/ground_tiles.py [--only=lawn]   -> assets/world3d/ground/tiles_albedo.png, _shape.png, _stone.png and .import files

The tiles stand one above the other in the order of TILES (data/world3d/ground.json: "tile"), each without a seam. The camera of the game
never turns, so the pictures show stones and blades as it sees them, sides and all: each point of the level ground holds what lies
on the camera's line through it (trace). That is as good as modelled ones and costs no triangle.
  albedo: colour; of a stone only its light and dark (half of 1 = its own colour, which the shader gives it from Ground3D's list).
  shape: r, g: the way the surface faces in x and z (unit length), b: height / HIGH, a: how open the place is.
  stone (paving only, half as fine, read without a filter): r, g: whole steps to the middle of the stone (128 = 0), b, a: two dice.
"""
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/world3d/ground"
OLD = 84  # voxels a cell in the old tiles: their measures are kept
PX = 1024  # px of a picture


def measure(span, fine):
    """Sets the measures for the tile in work. TIMES: old periods of three cells in it, VOX: px of an old voxel, UNIT: px of a cell."""
    global SPAN, FINE, TIMES, SIZE, VOX, UNIT
    SPAN, FINE, TIMES, SIZE = span, fine, span / 3, PX * fine
    VOX, UNIT = SIZE / (span * OLD), SIZE / span


HIGH = 0.12  # units: b = 1 on paving,
HIGH_GRASS = 0.30  # on grass
HIGH_DUNES = 0.60  # on dunes
LEVEL_GRASS = 0.0
LEVEL = 0.050  # units: this height lies where the level ground of the mesh is
TAN = 1.2247449  # how far the camera's line runs in x and in z while it climbs one unit (Iso3D: 30 degrees, turned by 45)


def lin(h):
    v = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def pal(hexes):
    return np.array([lin(h) for h in hexes])


# --- From roads4_setts.py ------------------------------------------------------------------------------------------------

SETTS = {
    "town": dict(nx=11, ny=12, jit=0.28, wt=0.40, warp=4.0, hs=(5, 2.6), er=5.0, gap=1.25, tilt=0.38, crack=0.04, seed=101),
}
MORTAR = lin("#5c5f6b")
GRIT = pal(["#a49d90", "#8f8a80", "#b3a995", "#7d7c78"])


def hh(*a):
    """Hash of whole numbers -> [0, 1)."""
    h = np.uint64(2166136261)
    for v in a:
        h = ((h ^ (np.asarray(v).astype(np.int64) & 0xFFFFFFFF).astype(np.uint64)) * np.uint64(16777619)) & np.uint64(0xFFFFFFFF)
    h = (h ^ (h >> np.uint64(15))) * np.uint64(2246822519) & np.uint64(0xFFFFFFFF)
    h = (h ^ (h >> np.uint64(13))) & np.uint64(0xFFFFFFFF)
    return (h.astype(np.float64) / 4294967296.0).astype(np.float32)


def pnoise(n, seed):
    """Smooth noise, 0 to 1, with n waves to one old period."""
    n = max(1, round(n * TIMES))
    lat = hh(np.arange(n)[None, :].repeat(n, 0), np.arange(n)[:, None].repeat(n, 1), seed)
    u = (np.arange(SIZE) + 0.5) * n / SIZE
    i0 = np.floor(u).astype(int)
    f = (u - i0).astype(np.float32)
    f = f * f * (3 - 2 * f)
    i1 = (i0 + 1) % n
    r0 = lat[i0][:, i0] * (1 - f)[None, :] + lat[i0][:, i1] * f[None, :]
    r1 = lat[i1][:, i0] * (1 - f)[None, :] + lat[i1][:, i1] * f[None, :]
    return r0 * (1 - f)[:, None] + r1 * f[:, None]


def voronoi(nx, ny, jitter, seed, wt, warp):
    """The old staggered hand-laid rows. Per point: stone, distance to its border and the way to its middle, both in old voxels."""
    size, times = SPAN * OLD, round(TIMES)
    nx, ny = nx * times, ny * times
    sx, sy = size / nx, size / ny
    gi, gj = [a.ravel() for a in np.meshgrid(np.arange(nx), np.arange(ny))]
    rowoff = (0.5 + (hh(gj, seed, 3) - 0.5) * 0.5) * sx * (gj % 2) + (hh(gj, seed, 5) - 0.5) * 0.4 * sx
    px = (((gi + 0.5) * sx + rowoff + (hh(gi, gj, seed, 1) - 0.5) * 2 * jitter * sx) % size).astype(np.float32)
    py = (((gj + 0.5) * sy + (hh(gi, gj, seed, 2) - 0.5) * 2 * jitter * sy) % size).astype(np.float32)
    wgt = ((hh(gi, gj, seed, 4) - 0.5) * wt * sx * sx).astype(np.float32)
    X, Y = np.meshgrid((np.arange(SIZE, dtype=np.float32) + 0.5) / VOX, (np.arange(SIZE, dtype=np.float32) + 0.5) / VOX)
    X = X + warp * (pnoise(5, seed + 7) - 0.5) * 2
    Y = Y + warp * (pnoise(5, seed + 8) - 0.5) * 2
    cgi, cgj = np.floor(X / sx).astype(np.int32), np.floor(Y / sy).astype(np.int32)
    d1, d2 = np.full(X.shape, 1e9, np.float32), np.full(X.shape, 1e9, np.float32)
    i1, i2 = np.zeros(X.shape, np.int32), np.zeros(X.shape, np.int32)
    for dj in range(-2, 3):
        for di in range(-2, 3):
            sid = ((cgj + dj) % ny) * nx + ((cgi + di) % nx)
            dx, dy = X - px[sid], Y - py[sid]
            dx -= size * np.round(dx / size)
            dy -= size * np.round(dy / size)
            d = dx * dx + dy * dy - wgt[sid]
            one = d < d1
            two = ~one & (d < d2)
            d2 = np.where(one, d1, np.where(two, d, d2))
            i2 = np.where(one, i1, np.where(two, sid, i2))
            d1 = np.where(one, d, d1)
            i1 = np.where(one, sid, i1)
    wrap = lambda a: a - size * np.round(a / size)  # noqa: E731
    sep = np.hypot(wrap(px[i2] - px[i1]), wrap(py[i2] - py[i1])) + 1e-6
    return i1, np.maximum((d2 - d1) / (2 * sep), 0), wrap(px[i1] - X), wrap(py[i1] - Y), px, py


def blur(a, px):
    fy, fx = np.fft.fftfreq(a.shape[0]), np.fft.rfftfreq(a.shape[1])
    return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (np.pi * px) ** 2 * (fy[:, None] ** 2 + fx[None, :] ** 2)), a.shape).astype(np.float32)


def setts(name):
    """Heights (units), colours and stones of a paving, seen from straight above."""
    q = SETTS[name]
    seed = q["seed"]
    sid, e, sdx, sdy, px, py = voronoi(q["nx"], q["ny"], q["jit"], seed, q["wt"], q["warp"])
    many = len(px)
    # every stone of the old tiles has the number it had there, so three by three cells are the old tile stone by stone
    times = round(TIMES)
    gi, gj = np.arange(many) % (q["nx"] * times), np.arange(many) // (q["nx"] * times)
    ids = gj % q["ny"] * q["nx"] + gi % q["nx"] + (gi // q["nx"] + (times - 1 - gj // q["ny"]) * times) * 1000
    s_tone = 0.96 + 0.08 * hh(ids, seed, 6)
    s_h = q["hs"][0] + q["hs"][1] * hh(ids, seed, 7)
    s_tx, s_ty = [(hh(ids, seed, k) - 0.5) * 2 * q["tilt"] for k in (8, 9)]
    # the outline: corners a little round, and edges that were hit by hammers and wheels
    rough = pnoise(46, seed + 40) - 0.5
    fine = pnoise(84, seed + 41) - 0.5
    grain = pnoise(168, seed + 42) - 0.5
    e = blur(e, 0.45 * VOX) + rough * 0.6 + fine * 0.35
    chip = np.clip((pnoise(23, seed + 31) - 0.60) * 6, 0, 1) * np.clip(1 - e / (q["er"] * 0.9), 0, 1)
    f = np.sqrt(np.clip((e - q["gap"] * 0.6) / (q["er"] * 0.6), 0, 1))
    top = s_h[sid] * (0.55 + 0.45 * f) - (s_tx[sid] * sdx + s_ty[sid] * sdy) / 12.0 * 1.6
    mott = pnoise(29, seed + 36) - 0.5
    top += -chip * 1.5 + mott * 0.55 * f + rough * 0.40 * f + fine * 0.18 + grain * 0.10  # a hewn face, not a table top
    ca = hh(ids, seed, 33)[sid] * np.pi
    cd = np.abs(sdx * np.sin(ca) - sdy * np.cos(ca) + 2.2 * (pnoise(17, seed + 34) - 0.5))
    crack = (hh(ids, seed, 35)[sid] < q["crack"]) * np.clip(1 - cd / 0.7, 0, 1) * (e > 1.0)
    top -= crack * 1.6
    wall = np.clip((e - q["gap"] - 0.35) / 0.8, 0, 1)  # the side of a stone is steep
    grit = np.clip((pnoise(60, seed + 38) - 0.62) * 5, 0, 1)
    floor = 0.8 + 0.8 * grit + 0.3 * grain
    h = floor * (1 - wall) + np.maximum(top, 1.6) * wall
    col = 0.5 * np.ones(3) * (s_tone[sid] * (0.90 + 0.10 * f) * (0.70 + 0.30 * np.clip((e - 1.3) / 1.8, 0, 1)) * (1 + 0.16 * mott + 0.10 * rough + 0.10 * fine + 0.10 * grain) * (1 + 0.025 * np.clip((e - 6) / 6, 0, 1)))[..., None]
    fleck = pnoise(84, seed + 37)
    col = col * (1 - 0.16 * np.clip((fleck - 0.86) * 12, 0, 1))[..., None] * (1 - 0.05 * chip)[..., None] * (1 - 0.45 * crack)[..., None]
    mcol = MORTAR[None, None] * (0.62 + 0.4 * fine)[..., None]
    mcol = mcol * (1 - grit[..., None]) + GRIT[(pnoise(40, seed + 39) * 3.99).astype(int)] * 0.62 * grit[..., None]
    col = mcol * (1 - wall[..., None]) + col * wall[..., None]
    # (the old rows run from south to north)
    return blur(h, 0.45 * VOX)[::-1] / OLD, col.astype(np.float32)[::-1], sid[::-1], px * VOX, SIZE - py * VOX


# --- Grass ------------------------------------------------------------------------------------------------------------------

# how high (units), how many a square unit, how wide, how far they lean
GRASS = {"lawn": dict(high=(0.06, 0.17), many=800, wide=0.027, lean=0.60, seed=5)}
GREENS = [(lin(a), lin(b)) for a, b in (("#1f3a14", "#79a83a"), ("#244818", "#8cb840"), ("#2a501a", "#6fa036"), ("#1d3412", "#94c04a"),
                                        ("#26461a", "#82b23c"), ("#2c5420", "#9cc650"))]  # ground_v5.py: root and tip


def grass(name):
    """Blades one by one: a bent strip with a fold along its middle. On one of the camera's lines the higher point is the nearer one."""
    q = GRASS[name]
    rng = np.random.default_rng(q["seed"])
    n = int(q["many"] * SPAN * SPAN)
    x, z = rng.uniform(0, SPAN, n), rng.uniform(0, SPAN, n)
    at = lambda f: f[(z * UNIT).astype(int) % SIZE, (x * UNIT).astype(int) % SIZE]  # noqa: E731
    clump, flow, flow2, warm = [at(pnoise(w, q["seed"] + 60 + i)) for i, w in enumerate((5, 2, 3, 2))]
    tall = rng.uniform(0, 1, n) ** 1.4
    high = (q["high"][0] + (q["high"][1] - q["high"][0]) * tall) * (0.65 + 0.7 * clump)
    way = (flow + flow2 - 1) * 9.0 + rng.normal(0, 1.7, n)
    lean = q["lean"] * high * rng.uniform(0.3, 1.3, n)
    dx, dz = np.cos(way), np.sin(way)
    greens = np.array([[a, b] for a, b in GREENS])
    pick = np.clip((warm * 0.8 + rng.uniform(-0.35, 0.55, n)) * 6, 0, 5).astype(int)
    root, tip = greens[pick, 0], greens[pick, 1] * rng.uniform(0.82, 1.15, n)[:, None]
    shape = np.zeros((SIZE * SIZE, 4), np.float32)
    shape[:, 3] = 0.45
    grain = pnoise(84, q["seed"] + 70)
    color = (lin("#3e5e24") * (0.75 + 0.5 * grain[..., None])).reshape(-1, 3).astype(np.float32)
    top = np.zeros(SIZE * SIZE, np.float32)
    steps, across = int(q["high"][1] * 1.35 * (TAN * 1.5 + q["lean"]) * UNIT * 1.1), max(3, int(q["wide"] * UNIT * 1.3))
    t, s = np.meshgrid(np.linspace(0, 1, steps), np.linspace(-1, 1, across), indexing="ij")
    t, s = t.ravel()[None, :], s.ravel()[None, :]
    wide = q["wide"] * 0.5 * np.minimum(1.0, 1.15 - t ** 2.2 * 1.05)
    for part in np.array_split(np.arange(n), max(1, n * t.size // 6_000_000)):
        g = lambda a: a[part, None]  # noqa: E731
        up = g(high) * (t - 0.18 * t * t)
        out = g(lean) * t ** 1.7
        # the strip turns its face to the side, more or less towards the camera
        px = g(x) + g(dx) * out - g(dz) * s * wide - TAN * (up - LEVEL_GRASS)
        pz = g(z) + g(dz) * out + g(dx) * s * wide - TAN * (up - LEVEL_GRASS)
        i = ((pz * UNIT).astype(int) % SIZE) * SIZE + (px * UNIT).astype(int) % SIZE
        i, up = i.ravel(), up.ravel().astype(np.float32)
        order = np.argsort(up, kind="stable")
        i, up = i[order], up[order]
        last = np.zeros(SIZE * SIZE, np.int32)
        last[i] = np.arange(1, len(i) + 1)  # (the last word is the highest)
        spots = np.nonzero(last)[0]
        won = last[spots] - 1
        better = up[won] > top[spots]
        spots, won = spots[better], won[better]
        top[spots] = up[won]
        b, k = np.divmod(order[won], t.size)
        b = part[b]
        tt, ss = t[0, k], s[0, k]
        bend = (lean[b] / high[b] * 1.7 * tt ** 0.7)
        nx = -dx[b] * -bend * 0.6 - dz[b] * ss * 0.55
        nz = -dz[b] * -bend * 0.6 + dx[b] * ss * 0.55
        long = np.sqrt(nx * nx + nz * nz + 0.75)
        shape[spots, 0], shape[spots, 1] = nx / long, nz / long
        shape[spots, 3] = 0.55 + 0.45 * tt ** 0.6
        color[spots] = root[b] * 1.25 + (tip[b] - root[b] * 1.25) * (tt ** 0.75)[:, None]
    top = top.reshape(SIZE, SIZE)
    hid = 1 - np.clip((blur(top, 0.03 * UNIT) - top) * 7, 0, 0.45)
    out = np.stack([shape[:, 0] * 0.5 + 0.5, shape[:, 1] * 0.5 + 0.5, top.ravel() / HIGH_GRASS, shape[:, 3] * hid.ravel()], -1).reshape(SIZE, SIZE, 4)
    c = shrink(color.reshape(SIZE, SIZE, 3), FINE)
    print("%s: %d blades, heights to %.3f, mean colour %s" % (name, n, top.max(), c.mean((0, 1)).round(3)))
    return {"albedo": srgb(c) * 255 + 0.5, "shape": shrink(out, FINE).clip(0, 1) * 255 + 0.5, "stone": np.full((PX // 2, PX // 2, 4), 128.0)}


# --- Earth ------------------------------------------------------------------------------------------------------------------

# The trodden paths of tools/blender/kit4_roads.py: pale fine earth, hairline cracks, grey-blue pebbles.
EARTH = {
    "path": dict(seed=404, colors=["#8d7655", "#ad9776", "#c3ad8e", "#c9b698"], cracks=0.8, crumbs=700, pebbles=12.0, stones=["#747b84", "#82878d", "#97958f", "#a49d90", "#8f8372"]),
    # bare soil: the crumbs and clods of tools/blender/ground_v6.py
    "soil": dict(seed=606, colors=["#5d4a37", "#766048", "#927a5b", "#aa9271"], cracks=0.0, crumbs=500, pebbles=1.5, stones=["#7d7468", "#8a8072", "#77705f"], clods=330),
}


def splat(rng, h, c, n, size, flat, colors, sink, where=None, at=None):
    """n round stones, half sunk, on the height field `h` with the colours `c`. at: their places, else anywhere."""
    x, z = (rng.uniform(0, SPAN, n), rng.uniform(0, SPAN, n)) if at is None else at
    n = len(x)
    if where is not None:
        keep = where[(z * UNIT).astype(int) % SIZE, (x * UNIT).astype(int) % SIZE] > rng.uniform(0, 1, n)
        x, z, n = x[keep], z[keep], int(keep.sum())
    r = size[0] + (size[1] - size[0]) * rng.uniform(0, 1, n) ** 2.5
    turn, thin = rng.uniform(0, np.pi, n), rng.uniform(0.62, 1.0, n)
    tone = pal(colors)[rng.integers(0, len(colors), n)] * rng.uniform(0.8, 1.15, n)[:, None]
    bump = rng.uniform(0, 6.28, (n, 3))
    base = h[(z * UNIT).astype(int) % SIZE, (x * UNIT).astype(int) % SIZE]
    for i in np.argsort(r):
        m = int(np.ceil(r[i] * UNIT * 1.15)) + 1
        cx, cz = x[i] * UNIT, z[i] * UNIT
        gx, gz = np.meshgrid(np.arange(-m, m + 1), np.arange(-m, m + 1))
        ix, iz = (int(cx) + gx) % SIZE, (int(cz) + gz) % SIZE
        u, v = (gx + int(cx) - cx) / UNIT / r[i], (gz + int(cz) - cz) / UNIT / r[i]
        a, b = u * np.cos(turn[i]) + v * np.sin(turn[i]), (v * np.cos(turn[i]) - u * np.sin(turn[i])) / thin[i]
        way = np.arctan2(b, a)
        d = a * a + b * b
        d = d * (1 + 0.14 * np.sin(2 * way + bump[i, 0]) + 0.10 * np.sin(3 * way + bump[i, 1]) + 0.06 * np.sin(5 * way + bump[i, 2]))
        top = base[i] + r[i] * flat * (np.sqrt(np.clip(1 - d, 0, 1)) - sink)
        on = (d < 1) & (top > h[iz, ix])
        h[iz[on], ix[on]] = top[on]
        c[iz[on], ix[on]] = tone[i] * (0.86 + 0.2 * np.sqrt(np.clip(1 - d[on], 0, 1)))[:, None]


def earth(name):
    q = EARTH[name]
    seed = q["seed"]
    rng = np.random.default_rng(seed)
    a, b, c, d, e = [pnoise(w, seed + i) for i, w in enumerate((2, 6, 17, 43, 84))]
    h = 0.016 * a + 0.018 * b + 0.020 * c + 0.020 * d + 0.014 * e
    ramp = pal(q["colors"])
    t = np.clip((0.30 * a + 0.30 * b + 0.25 * c + 0.35 * d + 0.3 * e - 0.38) * 2.0, 0, 1) * (len(ramp) - 1)
    i = np.minimum(t.astype(int), len(ramp) - 2)
    col = (ramp[i] + (ramp[i + 1] - ramp[i]) * (t - i)[..., None]).astype(np.float32)
    _sid, edge, *_ = voronoi(9, 9, 0.42, seed + 9, 0.6, 14.0)
    line = np.clip(1 - (edge + (d - 0.5) * 1.6) / 0.75, 0, 1) * np.clip((pnoise(3, seed + 11) - 1 + q["cracks"]) * 5, 0, 1)
    h -= 0.012 * line
    col *= (1 - 0.45 * line)[..., None]
    h = h.astype(np.float32)
    drift = np.clip((pnoise(2, seed + 12) - 0.25) * 1.5, 0.25, 1)
    area = SPAN * SPAN
    splat(rng, h, col, int(q["crumbs"] * area), (0.008, 0.024), 0.9, q["colors"][1:], 0.35)
    if q.get("clods"):
        splat(rng, h, col, int(q["clods"] * area), (0.022, 0.060), 0.85, q["colors"][1:], 0.40, np.clip(pnoise(4, seed + 13) * 1.8 - 0.3, 0.25, 1))
    splat(rng, h, col, int(q["pebbles"] * 5 * area), (0.014, 0.034), 0.8, q["stones"] + q["colors"][1:3], 0.35, drift)
    splat(rng, h, col, int(q["pebbles"] * area), (0.035, 0.085), 0.72, q["stones"], 0.38, drift ** 2)
    print("%s: heights %.3f to %.3f" % (name, h.min(), h.max()))
    return h, col


# --- Sand ------------------------------------------------------------------------------------------------------------------

SAND = {"colors": ["#bd914c", "#d8b064", "#ecc97c", "#f7de9b"], "length": 0.185, "turn": 9.0, "high": 0.034, "seed": 71}


def ripples(length, turn, seed, wild=(0.13, 0.20)):
    """Wind ripples that fork and join: noise of one wave length and roughly one direction. Gives where on its wave a point is (0 to 1,
    the crest at 0.7) and how strong the wave is there. `turn`: degrees off lying level on the screen."""
    n = SIZE
    noise = np.random.default_rng(seed).standard_normal((n, n))
    fz, fx = np.meshgrid(np.fft.fftfreq(n, SPAN / n), np.fft.fftfreq(n, SPAN / n), indexing="ij")
    way, k = np.radians(45.0 + turn), 1.0 / length
    along, across = fx * np.cos(way) + fz * np.sin(way), fz * np.cos(way) - fx * np.sin(way)
    out = np.exp(-((along - k) / (wild[0] * k)) ** 2 - (across / (wild[1] * k)) ** 2)
    wave = np.fft.ifft2(np.fft.fft2(noise) * out)
    size = np.abs(wave)
    return (np.angle(wave) / (2 * np.pi)) % 1.0, np.clip(size / size.mean(), 0, 1.6)


def sand(name):
    """Sand one can feel: grain in clumps of every size, ripples in stretches with bare coarse ground between, small stones, shells and bits
    of wood in drifts, dents where something was."""
    q = SAND
    seed = q["seed"]
    at, strong = ripples(q["length"], q["turn"], seed)
    up = np.clip(at / 0.68, 0, 1)  # the long side the wind blows up, then the short steep one
    down = np.clip((1.0 - at) / 0.32, 0, 1)
    wave = np.minimum(up * up * (3 - 2 * up) * 0.5 + up * 0.5, down * down * (3 - 2 * down))
    a, b, c, d, e, f = [pnoise(w, seed + 1 + i) for i, w in enumerate((2, 5, 14, 70, 120, 34))]
    blown = np.clip((0.55 * a + 0.35 * b + 0.10 * f - 0.44) * 7.0 + 0.5, 0, 1)  # 1 = rippled, 0 = coarse and bare
    strong = np.clip(strong * 1.1, 0, 1) * (0.10 + 0.90 * blown)

    def grains(fine, soft, s):  # clumps `fine` px across
        n = np.random.default_rng(s).standard_normal((SIZE // fine, SIZE // fine)).repeat(fine, 0).repeat(fine, 1)
        n = blur(n.astype(np.float32), soft)
        return (n / n.std()).clip(-2.5, 2.5)
    g1, g2, g3 = grains(2, 0.8, seed + 7), grains(4, 1.8, seed + 17), grains(8, 3.4, seed + 27)
    rough = 1.0 - 0.55 * blown
    h = q["high"] * wave * strong + 0.014 * a + 0.014 * b + 0.007 * c + 0.0045 * (f - 0.5) * rough * 2 \
        + 0.0009 * g1 + 0.0021 * g2 * rough + 0.0026 * g3 * rough
    ramp = pal(q["colors"])
    # (one colour all over, as in the owner's picture of dunes: only ripples and grain are lighter or darker, never a whole patch)
    t = np.clip(0.44 + 0.34 * (wave - 0.5) * strong + 0.10 * (e - 0.5) + 0.07 * g1
                + (0.055 + 0.055 * rough) * g2 + 0.075 * rough * g3, 0, 1) * (len(ramp) - 1)
    i = np.minimum(t.astype(int), len(ramp) - 2)
    col = (ramp[i] + (ramp[i + 1] - ramp[i]) * (t - i)[..., None]).astype(np.float32)
    h = h.astype(np.float32)
    rng = np.random.default_rng(seed + 9)
    area = SPAN * SPAN
    for _ in range(int(0.9 * area)):  # dents, each with a low rim
        r = rng.uniform(0.06, 0.15) * UNIT
        cy, cx = rng.integers(0, SIZE, 2)
        k = int(r * 1.7)
        yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
        turn = rng.uniform(0, np.pi)
        u, v = (xx * np.cos(turn) + yy * np.sin(turn)) / r, (yy * np.cos(turn) - xx * np.sin(turn)) / (r * 0.7)
        w = np.sqrt(u * u + v * v)
        dent = (-0.030 * np.clip(1 - w * w, 0, 1) + 0.008 * np.exp(-((w - 1.1) / 0.18) ** 2)) * r / UNIT / 0.12
        h[np.ix_((cy + yy[:, 0]) % SIZE, (cx + xx[0]) % SIZE)] += dent.astype(np.float32)
    open_ = 1.0 - blown
    splat(rng, h, col, int(60 * area), (0.008, 0.016), 0.9, ["#b08a4e", "#c29c5e", "#f9ecc8", "#eed8a4", "#a07c46"], 0.35, 0.55 + 0.25 * open_)  # coarse grains
    where = np.clip(pnoise(3, seed + 20) * 3.2 - 1.6, 0, 1) * (0.4 + 0.6 * open_)  # pebbles, bits of shell and wood lie in drifts
    splat(rng, h, col, int(34 * area), (0.014, 0.034), 0.7, ["#8f7655", "#b59a78", "#d9c6a2", "#7a6a55", "#f1e6cf"], 0.35, where)
    splat(rng, h, col, int(6.5 * area), (0.034, 0.070), 0.62, ["#9b8566", "#b8a07c", "#7f705c", "#efe2c8", "#6d6152"], 0.35, where)
    strands(rng, h, col, int(0.9 * area), (0.10, 0.34), (0.006, 0.012), ["#5d4429", "#7c6040", "#94785a"], 0.2, 0.7)
    print("%s: heights %.3f to %.3f" % (name, h.min(), h.max()))
    return h, col


def dunes(name):
    """Backs of sand that wind and join, the long side to the wind, the steep one with a sharp crest to the camera. Colour: only light and dark."""
    at, strong = ripples(4.4, 20.0, 5, (0.34, 0.55))
    at2, strong2 = ripples(1.9, -14.0, 8, (0.25, 0.40))
    a = pnoise(0.4, 90)

    def back(t, crest):
        up, down = np.clip(t / crest, 0, 1), np.clip((1 - t) / (1 - crest), 0, 1)
        return np.minimum(up ** 1.6, down * down * (3 - 2 * down) * 0.35 + 0.65 * down)
    h = 0.50 * back(at, 0.70) * np.clip(strong, 0.15, 1.15) * (0.55 + 0.6 * a) + 0.055 * back(at2, 0.66) * np.clip(strong2, 0, 1)
    h = blur(h.astype(np.float32), 0.7)
    slip = np.clip((at - 0.70) / 0.05, 0, 1) * np.clip((1 - at) / 0.04, 0, 1) * np.clip(strong * 1.5 - 0.3, 0, 1)
    col = np.stack([0.5 + 0.5 * (h / h.max()), slip, back(at2, 0.66) * np.clip(strong2, 0, 1)], -1).astype(np.float32)
    print("%s: heights %.3f to %.3f" % (name, h.min(), h.max()))
    return h, col


# --- Swamp -----------------------------------------------------------------------------------------------------------------

def strands(rng, h, c, n, long, thick, colors, bend=0.35, up=0.6, where=None):
    """Roots and twigs: rows of small round lumps along a line that wanders."""
    for _ in range(n):
        x, z = rng.uniform(0, SPAN, 2)
        if where is not None and where[int(z * UNIT) % SIZE, int(x * UNIT) % SIZE] < rng.uniform(0, 1):
            continue
        r, way = rng.uniform(*thick), rng.uniform(0, 6.283)
        steps = int(rng.uniform(*long) / (r * 0.45))
        turn = way + bend * (np.sin(np.linspace(0, rng.uniform(2, 7), steps) + rng.uniform(0, 6.3)) + 0.4 * np.sin(np.linspace(0, rng.uniform(9, 20), steps)))
        px, pz = x + np.cumsum(np.cos(turn)) * r * 0.45, z + np.cumsum(np.sin(turn)) * r * 0.45
        taper = np.linspace(1.0, 0.45, steps) * r
        tone = pal([colors[rng.integers(0, len(colors))]])[0] * rng.uniform(0.8, 1.15)
        ground = np.convolve(np.pad(h[(pz * UNIT).astype(int) % SIZE, (px * UNIT).astype(int) % SIZE], 6, "edge"), np.ones(13) / 13, "valid")
        for X, Z, R, g in zip(px, pz, taper, ground):
            m = int(np.ceil(R * UNIT)) + 1
            gx, gz = np.meshgrid(np.arange(-m, m + 1), np.arange(-m, m + 1))
            ix, iz = (int(X * UNIT) + gx) % SIZE, (int(Z * UNIT) + gz) % SIZE
            u, v = (gx + int(X * UNIT) - X * UNIT) / UNIT / R, (gz + int(Z * UNIT) - Z * UNIT) / UNIT / R
            d = u * u + v * v
            top = g + R * (np.sqrt(np.clip(1 - d, 0, 1)) - 1 + 2 * up)
            on = (d < 1) & (top > h[iz, ix])
            h[iz[on], ix[on]] = top[on]
            c[iz[on], ix[on]] = tone * (0.55 + 0.6 * np.sqrt(np.clip(1 - d[on], 0, 1)))[:, None]


MUD = {"colors": ["#1c1812", "#2a2319", "#3a3022", "#4c4130"], "stones": ["#4f5047", "#5e5c50", "#3f433a"], "seed": 131}
WOOD = ["#4a3a29", "#5b4a35", "#3a2e22", "#6a5a44"]
LITTER = ["#7a4a1e", "#8c6426", "#5e3a1c", "#a07c34", "#54501f"]
MOSS = ["#2b3a18", "#374a1d", "#465a23", "#566628", "#66692c", "#6b5c28", "#3d4a20", "#4f5f2a"]


def mud(name):
    seed = MUD["seed"]
    rng = np.random.default_rng(seed)
    a, b, c, d, e = [pnoise(w, seed + i) for i, w in enumerate((2, 6, 17, 43, 84))]
    h = (0.075 * a + 0.045 * b + 0.020 * c + 0.012 * d + 0.006 * e).astype(np.float32)
    ramp = pal(MUD["colors"])
    t = np.clip((0.45 * a + 0.30 * b + 0.20 * c + 0.20 * d + 0.15 * e - 0.38) * 2.0, 0, 1) * (len(ramp) - 1)
    i = np.minimum(t.astype(int), len(ramp) - 2)
    col = (ramp[i] + (ramp[i + 1] - ramp[i]) * (t - i)[..., None]).astype(np.float32)
    area = SPAN * SPAN
    splat(rng, h, col, int(60 * area), (0.010, 0.030), 0.8, MUD["colors"][1:], 0.4)
    splat(rng, h, col, int(1.3 * area), (0.05, 0.13), 0.6, MUD["stones"], 0.35, np.clip(b * 2 - 0.6, 0, 1))
    strands(rng, h, col, int(0.75 * area), (0.7, 2.2), (0.022, 0.055), WOOD, 0.42, 0.30)
    strands(rng, h, col, int(2.5 * area), (0.12, 0.40), (0.008, 0.015), WOOD, 0.20, 0.7)
    splat(rng, h, col, int(9 * area), (0.022, 0.045), 0.25, LITTER, 0.1, np.clip(c * 2.2 - 0.7, 0, 1))
    moss_on(rng, h, col, seed, int(2.2 * area), (0.05, 0.16), np.clip(b * 3.0 - 1.5, 0, 1))
    print("%s: heights %.3f to %.3f" % (name, h.min(), h.max()))
    return h, col


def moss_on(rng, h, col, seed, n, size, where=None, round_=0.62):
    """Cushions of moss: round backs, rough with little shoots, darker at their foot."""
    flat = h.copy()
    splat(rng, h, col, n, size, round_, MOSS, 0.12, where)
    on = np.clip((h - flat) / 0.02, 0, 1)
    d, e = pnoise(120, seed + 31), pnoise(230, seed + 32)
    shoots = np.clip((0.55 * d + 0.45 * e - 0.40) * 3.0, 0, 1)
    h += (on * (0.013 * shoots + 0.006 * e)).astype(np.float32)
    col *= (1 + on * (0.95 * shoots - 0.42))[..., None]
    col += (on * np.clip(shoots - 0.65, 0, 1))[..., None] * lin("#7f8c3c").astype(np.float32) * 0.5


def moss(name):
    seed = 151
    rng = np.random.default_rng(seed)
    h, col = mud(name)
    area = SPAN * SPAN
    a, b = pnoise(2, seed + 1), pnoise(5, seed + 2)
    where = np.clip((0.6 * a + 0.4 * b - 0.27) * 4.5, 0, 1)  # bare mud stays in the hollows
    h += 0.07 * where
    moss_on(rng, h, col, seed, int(17 * area), (0.10, 0.42), where)
    moss_on(rng, h, col, seed + 5, int(30 * area), (0.03, 0.09), np.clip(where + 0.15, 0, 1))
    strands(rng, h, col, int(0.30 * area), (0.8, 2.6), (0.030, 0.070), WOOD, 0.45, 0.42)
    strands(rng, h, col, int(1.6 * area), (0.15, 0.55), (0.009, 0.017), WOOD, 0.20, 0.8)
    splat(rng, h, col, int(14 * area), (0.020, 0.044), 0.25, LITTER, 0.05, np.clip(pnoise(4, seed + 6) * 2.6 - 1.1, 0, 1))
    splat(rng, h, col, int(1.2 * area), (0.016, 0.034), 1.0, ["#c9b48a", "#b0532a", "#d8cfae"], 0.0, np.clip(b * 3 - 1.6, 0, 1))  # small caps
    print("%s: heights %.3f to %.3f" % (name, h.min(), h.max()))
    return h, col


# --- Wood -------------------------------------------------------------------------------------------------------------------

# [outline, palette, share, length]: fallen leaves of the realm's own trees
FALLEN = [("oak", ["#6b4322", "#80532a", "#94683a", "#5a3a20", "#a07a48"], 0.62, (0.115, 0.175)),
          ("birch", ["#a8842f", "#bd9a42", "#8c6d2c", "#7a5c2a"], 0.23, (0.075, 0.110)),
          ("willow", ["#8b8440", "#77713a", "#a0934c"], 0.15, (0.10, 0.15))]
HUMUS = ["#17110b", "#231a11", "#322518", "#43321f"]


def fallen(rng, h, c, n, layer, where=None):
    """n leaves dropped one by one on the height field: each lobed or toothed after its kind, curled, with its midrib and veins."""
    x, z = rng.uniform(0, SPAN, n), rng.uniform(0, SPAN, n)
    if where is not None:
        keep = where[(z * UNIT).astype(int) % SIZE, (x * UNIT).astype(int) % SIZE] > rng.uniform(0, 1, n)
        x, z, n = x[keep], z[keep], int(keep.sum())
    kinds = rng.choice(len(FALLEN), n, p=[f[2] for f in FALLEN])
    for i in range(n):
        name, colors, _, long = FALLEN[kinds[i]]
        L = rng.uniform(*long)
        turn, tilt, roll, curl, cup = rng.uniform(0, 6.283), rng.normal(0, 0.16), rng.normal(0, 0.20), rng.uniform(-0.9, 1.5), rng.uniform(-0.5, 1.6)
        m = int(np.ceil(L * 0.62 * UNIT)) + 1
        cx, cz = x[i] * UNIT, z[i] * UNIT
        gx, gz = np.meshgrid(np.arange(-m, m + 1), np.arange(-m, m + 1))
        ix, iz = (int(cx) + gx) % SIZE, (int(cz) + gz) % SIZE
        u, v = (gx + int(cx) - cx) / UNIT / L, (gz + int(cz) - cz) / UNIT / L
        a, b = u * np.cos(turn) + v * np.sin(turn), v * np.cos(turn) - u * np.sin(turn)
        b = b + 0.10 * np.sin(turn * 7) * (a * a - 0.08)
        t = np.clip(a + 0.5, 0, 1)
        if name == "oak":
            half = 0.30 * np.sin(np.pi * t ** 0.80) ** 0.75 * (0.76 + 0.24 * np.cos(t * 6.283 * 4.2 + 0.6))
            veins = 4.2
        elif name == "birch":
            half = 0.36 * np.clip(np.sin(np.pi * np.clip(t, 0, 1) ** 0.62), 0, 1) ** 0.9 * (1 + 0.07 * np.sign(np.sin(t * 60)))
            veins = 6.0
        else:
            half = 0.085 * np.sin(np.pi * t ** 0.8) ** 0.7
            veins = 9.0
        w = np.abs(b) / np.maximum(half, 1e-4)
        stalk = (np.abs(b) < 0.016) & (a > -0.60) & (a < -0.40)
        on = ((w < 1) & (a > -0.5) & (a < 0.5)) | stalk
        if not on.any():
            continue
        base = np.quantile(h[iz[on], ix[on]], 0.72)
        top = base + layer + L * (tilt * a + roll * b + 0.30 * curl * a * a + 0.62 * cup * b * b) + 0.004
        rib = np.exp(-(b / 0.018) ** 2)
        vein = np.exp(-(((t * veins - w * 0.55) % 1 - 0.5) / 0.13) ** 2) * (w < 0.92)
        top = top - 0.0035 * rib + 0.0016 * vein
        on &= top > h[iz, ix]
        tone = pal([colors[rng.integers(0, len(colors))]])[0] * rng.uniform(0.62, 1.12)
        shade = (1.0 - 0.22 * rib + 0.10 * vein) * (0.82 + 0.20 * (1 - np.clip(w, 0, 1)) + 0.10 * np.sin(a * 21 + turn * 9) * np.sin(b * 26))
        spot = np.clip(1 - np.hypot(a - 0.2 * np.sin(turn * 5), b - 0.1 * np.cos(turn * 3)) / 0.10, 0, 1) * (rng.uniform() < 0.35)
        h[iz[on], ix[on]] = top[on]
        c[iz[on], ix[on]] = tone * (shade * (1 - 0.5 * spot))[on][:, None]


def litter(name):
    """The floor of a wood: dark earth under leaves of oak, birch and willow, needles in drifts, twigs, acorns, moss where it stays damp."""
    seed = 211
    rng = np.random.default_rng(seed)
    a, b, c, d, e = [pnoise(w, seed + i) for i, w in enumerate((2, 5, 15, 43, 84))]
    h = (0.070 * a + 0.040 * b + 0.016 * c + 0.010 * d + 0.006 * e).astype(np.float32)
    ramp = pal(HUMUS)
    t = np.clip((0.35 * a + 0.30 * b + 0.25 * c + 0.25 * d + 0.2 * e - 0.38) * 2.0, 0, 1) * (len(ramp) - 1)
    i = np.minimum(t.astype(int), len(ramp) - 2)
    col = (ramp[i] + (ramp[i + 1] - ramp[i]) * (t - i)[..., None]).astype(np.float32)
    area = SPAN * SPAN
    splat(rng, h, col, int(120 * area), (0.008, 0.024), 0.85, HUMUS[1:], 0.35)
    damp = np.clip((0.55 * pnoise(3, seed + 11) + 0.45 * pnoise(7, seed + 12) - 0.62) * 7, 0, 1)  # moss
    dry = np.clip((0.6 * pnoise(2, seed + 13) + 0.4 * pnoise(6, seed + 14) - 0.30) * 4.0, 0.10, 1) * (1 - 0.93 * damp)  # leaves lie thick here, thin there
    strands(rng, h, col, int(0.35 * area), (0.7, 1.9), (0.018, 0.040), WOOD, 0.42, 0.25)
    old = col.copy()
    fallen(rng, h, col, int(150 * area), -0.004, dry)
    col[:] = col * 0.45 + 0.10 * old  # last year's, nearly earth again
    moss_on(rng, h, col, seed, int(60 * area), (0.05, 0.15), damp, 0.42)
    moss_on(rng, h, col, seed + 5, int(90 * area), (0.02, 0.06), damp, 0.42)
    fallen(rng, h, col, int(95 * area), 0.0, dry)
    pine = np.clip((pnoise(3, seed + 15) - 0.52) * 5, 0, 1)
    strands(rng, h, col, int(46 * area), (0.07, 0.13), (0.0042, 0.0058), ["#7d5a2c", "#94703a", "#64461f"], 0.05, 0.9, pine)
    strands(rng, h, col, int(1.7 * area), (0.16, 0.62), (0.008, 0.017), WOOD, 0.22, 0.85)
    fallen(rng, h, col, int(17 * area), 0.006, np.clip(dry + 0.12, 0, 1))
    splat(rng, h, col, int(1.5 * area), (0.018, 0.026), 0.9, ["#7c5a2a", "#8f6d34", "#5e4420"], 0.1, dry)  # acorns
    splat(rng, h, col, int(0.7 * area), (0.035, 0.085), 0.7, MUD["stones"], 0.35)
    near = col.copy()  # quieter: each leaf closer in colour to those about it, so that what stands on the floor stands out
    for k in (9, 17, 31):
        for ax in (0, 1):
            m = np.cumsum(np.concatenate([near.take(range(-k, 0), ax), near, near.take(range(0, k), ax)], ax), ax)
            near = (np.take(m, range(2 * k, 2 * k + near.shape[ax]), ax) - np.take(m, range(0, near.shape[ax]), ax)) / (2 * k)
    col[:] = 0.52 * col + 0.48 * near * np.array([0.94, 0.98, 1.02], np.float32)
    print("%s: heights %.3f to %.3f, mean colour %s" % (name, h.min(), h.max(), srgb(col.mean((0, 1))).round(3)))
    return h, col


# --- As the camera sees it -------------------------------------------------------------------------------------------------

def shrink(a, k):
    s = a.shape[0] // k
    return a.reshape(s, k, s, k, -1).mean((1, 3)).squeeze()


def trace(h, level, *more):
    """What the camera's line through every point of the plane at `level` meets first."""
    step = 1.0 / (TAN * UNIT)  # units of height for one px along both ways
    first, last = int(np.ceil((h.max() - level) / step)), int(np.floor((h.min() - level) / step))
    out = [np.zeros_like(a) for a in (h,) + more]
    free = np.ones(h.shape, bool)
    for s in range(first, last - 1, -1):
        hit = free & (np.roll(h, (-s, -s), (0, 1)) >= level + s * step)
        for o, a in zip(out, (h,) + more):
            o[hit] = np.roll(a, (-s, -s), (0, 1))[hit]
        free &= ~hit
    assert not free.any()
    return out


LOOSE = {"earth": earth, "sand": sand, "dunes": dunes, "mud": mud, "moss": moss, "litter": litter}


def bake(name):
    kind, span, fine = TILES[name]
    measure(span, fine)
    if kind == "grass":
        return grass(name)
    if kind in LOOSE:
        h, col = LOOSE[kind](name)
        h -= h.min()
        sid, px, py, level, high = np.zeros(h.shape, np.int32), np.zeros(1), np.zeros(1), 0.0, HIGH_DUNES if kind == "dunes" else HIGH_GRASS
    else:
        h, col, sid, px, py = setts(name)
        level, high = LEVEL, HIGH
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * UNIT / 2
    gz = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * UNIT / 2
    long = np.sqrt(1 + gx * gx + gz * gz)
    open_ = np.ones_like(h)
    for r in (2.0, 5.0):  # how much of the sky the stones round about hide
        open_ *= 1 - np.clip((blur(h, r * VOX) - h) * OLD / r, 0, 1) * 0.55
    h2, nx, nz, o2, r_, g_, b_, sid2 = trace(h, level, -gx / long, -gz / long, open_, *[col[..., i] for i in range(3)], sid)
    shape = np.stack([shrink(nx, FINE) * 0.5 + 0.5, shrink(nz, FINE) * 0.5 + 0.5, shrink(h2, FINE) / high, shrink(o2, FINE)], -1)
    c = srgb(shrink(np.stack([r_, g_, b_], -1), FINE))
    if kind == "dunes":  # (its colour says how high, how steep and how rippled, not what colour)
        c = shrink(np.stack([r_, g_, b_], -1), FINE)
    if kind in LOOSE:
        return {"albedo": c * 255 + 0.5, "shape": shape.clip(0, 1) * 255 + 0.5, "stone": np.full((PX // 2, PX // 2, 4), 128.0)}
    k = FINE * 2
    low = sid2[k // 2::k, k // 2::k]
    s = low.shape[0]
    ty, tx = np.mgrid[0:s, 0:s]
    ox = (np.round(px[low] / k) - tx + s // 2) % s - s // 2
    oz = (np.round(py[low] / k) - ty + s // 2) % s - s // 2
    assert max(np.abs(ox).max(), np.abs(oz).max()) < 127
    dice = np.random.default_rng(SETTS[name]["seed"]).integers(0, 256, (len(px), 2))
    stone = np.stack([ox + 128, oz + 128, dice[low, 0], dice[low, 1]], -1)
    print("%s: %d stones, heights %.3f to %.3f, mean colour %s" % (name, len(px), h.min(), h.max(), shrink(np.stack([r_, g_, b_], -1), FINE).mean((0, 1)).round(3)))
    return {"albedo": c * 255 + 0.5, "shape": shape.clip(0, 1) * 255 + 0.5, "stone": stone.astype(float)}


IMPORT = """[remap]

importer="2d_array_texture"
type="CompressedTexture2DArray"

[deps]

source_file="res://%s"

[params]

compress/mode=%d
compress/high_quality=true
compress/lossy_quality=0.7
compress/uastc_level=0
compress/rdo_quality_loss=0.0
compress/hdr_compression=0
compress/channel_pack=0
mipmaps/generate=%s
mipmaps/limit=-1
slices/horizontal=1
slices/vertical=%d
"""


# name: how it is made, units across, how many times finer it is worked out
TILES = {"town": ("setts", 6, 3), "lawn": ("grass", 8, 2), "path": ("earth", 8, 2), "soil": ("earth", 8, 2),
         "sand": ("sand", 8, 2), "dunes": ("dunes", 24, 1), "moss": ("moss", 8, 2), "mud": ("mud", 8, 2), "litter": ("litter", 8, 2)}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    only = [a[7:].split(",") for a in sys.argv if a.startswith("--only=")]
    names = [name for name in TILES if not only or name in only[0]]
    with Pool(min(4, len(names))) as pool:
        made = dict(zip(names, pool.map(bake, names)))
    for what in ("albedo", "shape", "stone"):
        path = OUT / f"tiles_{what}.png"
        parts = []
        for i, name in enumerate(TILES):
            if name in made:
                parts.append(made[name][what].astype(np.uint8))
            else:  # as it was
                old = np.asarray(Image.open(path))
                parts.append(old[i * old.shape[1]:(i + 1) * old.shape[1]])
        Image.fromarray(np.concatenate(parts)).save(path)
        text = path.with_name(path.name + ".import")
        if not text.exists() or f"slices/vertical={len(TILES)}\n" not in text.read_text():
            text.write_text(IMPORT % (path.relative_to(ROOT).as_posix(), 0 if what == "stone" else 2, "false" if what == "stone" else "true", len(TILES)))
