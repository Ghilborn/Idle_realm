"""Ground v6 (ground redesign, track A): dirt, shore sand, wheat field (furrows along x and along y) and lakebed as voxels at exactly
1/84 u (the chosen v5 build B method), same lighting, same torus / owned-and-holdout variants as ground_v4/v5.
The ground itself is a heightfield of voxel columns (furrow ridges, ripples, crumbs), with voxel stones, clods, twigs, shells, weed,
and wheat (stalks, ears, awns, leaves) standing on it.

    blender -b --python tools/blender/ground_v6.py -- <out_dir> --kind=dirt,sand,lakebed,fieldx,fieldy [--phases=all] [--samples=24]
            --art-scale=2.0
Writes <out_dir>/v6_<kind>_<i>_<j>.png (128 px cell, diamond in the bottom 64 px).
"""
import math
import os
import sys
import time

import bpy
import numpy as np

os.environ["GROUND_V4_NO_MAIN"] = "1"
os.environ["GROUND_V5_NO_MAIN"] = "1"
sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import ground_v4 as G  # noqa: E402
import ground_v5 as V5  # noqa: E402

VOX = V5.VOX
lin = G.lin
TAU = math.tau
PER = {"dirt": 3, "sand": 3, "sandp": 3, "lakebed": 3, "fieldx": 2, "fieldy": 2}


def snap(v):
    return np.rint(v / VOX).astype(int)


def top_of(hf):
    """Number of voxels in the ground column at torus (x, y) (snapped to the 1/84 grid)."""
    def f(x, y):
        z = hf(snap(x) * VOX, snap(y) * VOX)[0]
        return (np.rint(z / VOX) + 1) * VOX  # units, a whole number of voxels
    return f


class Shapes:
    """Items made of small precomputed voxel offset lists (stones, clods, shells, ears, twigs)."""
    veg = False

    def __init__(self, x, y, gz0, offs):
        self.x, self.y, self.gz0, self.offs = x, y, gz0, offs

    def roots(self):
        return self.x, self.y

    def vox(self, idx, shift, hmul):
        gx, gy, gz, col = [], [], [], []
        bx, by = snap(self.x[idx] + shift[0]), snap(self.y[idx] + shift[1])
        for q, i in enumerate(idx):
            dx, dy, dz, c = self.offs[i]
            gx.append(dx + bx[q])
            gy.append(dy + by[q])
            gz.append(dz + self.gz0[i])
            col.append(c)
        if not gx:
            return np.zeros(0, int), np.zeros(0, int), np.zeros(0, int), np.zeros((0, 3))
        return np.concatenate(gx), np.concatenate(gy), np.concatenate(gz), np.concatenate(col)


def lumps(rng, P, n, size, squash, lo, hi, hf=None, xy=None, zbase=None, bump=0.2, sink=0.35, elong=1.0, up=False, dry=None, shade=(0.86, 0.30)):
    """Noisy ellipsoids (size in units, radius). `up`: stands upright (ears)."""
    x = rng.uniform(0, P, n) if xy is None else xy[0]
    y = rng.uniform(0, P, n) if xy is None else xy[1]
    n = len(x)
    r = rng.uniform(size[0], size[1], n) / VOX
    h = (top_of(hf)(x, y) / VOX) if zbase is None else zbase
    offs, gz0 = [], np.zeros(n, int)
    for i in range(n):
        rx, ry = max(1.0, r[i] * rng.uniform(1.0, 1.5) * elong), max(1.0, r[i])
        rz = max(1.0, r[i] * squash) if not up else max(1.0, r[i] * squash)
        if up:
            rx, ry = r[i], r[i]
        m = int(math.ceil(max(rx, ry, rz))) + 1
        ax = np.arange(-m, m + 1)
        X, Y, Z = np.meshgrid(ax, ax, ax, indexing="ij")
        a = rng.uniform(0, TAU)
        u, v = X * math.cos(a) + Y * math.sin(a), -X * math.sin(a) + Y * math.cos(a)
        d = (u / rx) ** 2 + (v / ry) ** 2 + (Z / rz) ** 2
        d = d * (1.0 + bump * rng.uniform(-1, 1, d.shape))
        inside = d <= 1.0
        dx, dy, dz = X[inside], Y[inside], Z[inside]
        base = lo + (hi - lo) * rng.random()
        zn = (dz + rz) / (2 * rz)
        col = base[None, :] * (shade[0] + shade[1] * zn)[:, None] * rng.uniform(0.94, 1.06, (len(dz), 1))
        if dry is not None:  # lighter, dried tops
            col = col + (dry - col) * np.clip((zn - 0.62) * 3.0, 0, 1)[:, None] * 0.8
        offs.append((dx, dy, dz, np.clip(col, 0, 1)))
        gz0[i] = int(round(h[i] if zbase is not None else h[i])) + int(round(rz * (1 - 2 * sink)))
    return Shapes(x, y, gz0, offs)


def twigs(rng, P, n, length, lo, hi, hf):
    x, y = rng.uniform(0, P, n), rng.uniform(0, P, n)
    h = top_of(hf)(x, y) / VOX
    offs, gz0 = [], np.zeros(n, int)
    for i in range(n):
        L = rng.uniform(*length) / VOX
        a, cv = rng.uniform(0, TAU), rng.uniform(-0.25, 0.25)
        t = np.linspace(-0.5, 0.5, int(L * 2))
        dx = np.rint(t * L * math.cos(a) - cv * L * np.sin(math.pi * (t + 0.5)) * math.sin(a)).astype(int)
        dy = np.rint(t * L * math.sin(a) + cv * L * np.sin(math.pi * (t + 0.5)) * math.cos(a)).astype(int)
        pts = np.unique(np.stack([dx, dy], 1), axis=0)
        thick = rng.random() < 0.5
        if thick:
            pts = np.unique(np.concatenate([pts, pts + [1, 0]]), axis=0)
        col = (lo + (hi - lo) * rng.random())[None, :] * rng.uniform(0.85, 1.1, (len(pts), 1))
        offs.append((pts[:, 0], pts[:, 1], np.zeros(len(pts), int), np.clip(col, 0, 1)))
        gz0[i] = int(h[i])
    return Shapes(x, y, gz0, offs)


# --- ground height fields (as ground_v4, whole-voxel quantised later) ---------------------------------------------------

def hf_field6(P, along_y):
    soil_d, soil_r, soil_l = lin("#3a2a1c"), lin("#6a5038"), lin("#8c704c")

    def f(tx, ty):
        u = tx if along_y else ty  # across the furrows
        ridge = 0.5 + 0.5 * np.cos(TAU * 4 * u)
        n = G.pfbm(tx, ty, P, 51, (3, 8, 18), (1.0, 0.8, 0.6))
        z = 0.05 * ridge ** 1.3 + 0.014 * n
        col = soil_d + (soil_r - soil_d) * np.clip(ridge * 1.2 + 0.25 * (n - 0.5), 0, 1)[..., None]
        col = col + (soil_l - col) * np.clip((n - 0.6) * 3, 0, 1)[..., None] * ridge[..., None]
        return z, np.clip(col, 0, 1)
    return f


def hf_dirt6(P):
    pit, mid, light = lin("#6a4a2c"), lin("#8c6538"), lin("#a98050")

    def f(tx, ty):
        n = G.pfbm(tx, ty, P, 21, (2, 5, 11), (1.0, 0.8, 0.6))
        z = 0.02 * n + 0.01 * G.pfbm(tx, ty, P, 23, (24,), (1.0,))
        col = pit + (mid - pit) * np.clip(n * 1.4 - 0.1, 0, 1)[..., None]
        col = col + (light - col) * np.clip((n - 0.62) * 3.0, 0, 1)[..., None] * 0.6
        return z, np.clip(col, 0, 1)
    return f


def hf_sand6(P):
    crest, trough = lin("#f0cd86"), lin("#d4a362")
    waves = [(0, 7 * P), (1 * P, 6 * P + 1), (-1 * P, 6 * P - 2)]  # three ripple directions (integer wave vectors on the torus)

    def f(tx, ty):
        warp = G.pfbm(tx, ty, P, 31, (0.8, 2.0, 4.5), (1.0, 0.7, 0.4)) - 0.5
        a = G.smooth((G.pfbm(tx, ty, P, 35, (0.6, 1.4), (1.0, 0.6)) - 0.35) * 2.5)
        b = G.smooth((G.pfbm(tx, ty, P, 36, (0.6, 1.4), (1.0, 0.6)) - 0.35) * 2.5)
        w0, w1, w2 = (1 - a) * (1 - b) + 0.05, a * (1 - b) + 0.05, b + 0.05
        tot = w0 + w1 + w2
        rip = 0.0
        for (kx, ky), w in zip(waves, (w0, w1, w2)):
            ph = TAU * (kx * tx + ky * ty) / P + 4.0 * warp + 6.28 * G.pfbm(tx, ty, P, 37 + kx, (1.0,), (1.0,))
            rip = rip + w / tot * (np.sin(ph) * 0.5 + 0.5)
        grain = G.pfbm(tx, ty, P, 32, (28, 46), (1.0, 0.7)) - 0.5
        z = 0.016 * rip + 0.004 * grain
        col = trough[None, None, :] + (crest - trough)[None, None, :] * (rip[..., None] ** 0.8)
        col = col * (1.0 + 0.22 * grain[..., None])
        return z, np.clip(col, 0, 1)
    return f


def hf_lake6(P):
    silt, pale, dark = lin("#b09c70"), lin("#cdbb90"), lin("#8a7650")

    def f(tx, ty):
        warp = G.pfbm(tx, ty, P, 41, (1.5, 3.5), (1.0, 0.5)) - 0.5
        m = int(round(6 * P))
        rip = np.sin(TAU * m * (ty + 0.12 * warp + 0.05 * tx) / P) * 0.5 + 0.5
        n = G.pfbm(tx, ty, P, 42, (2, 5, 14), (1.0, 0.7, 0.5))
        z = 0.014 * rip + 0.008 * n
        col = silt + (pale - silt) * np.clip(n * 1.4 - 0.3, 0, 1)[..., None]
        col = col + (dark - col) * np.clip((0.4 - n) * 2.5, 0, 1)[..., None]
        col = col * (0.92 + 0.16 * rip[..., None])
        return z, np.clip(col, 0, 1)
    return f


WHEAT = [(lin(a), lin(b)) for a, b in (("#7a7a34", "#d8b458"), ("#847a38", "#e0be60"), ("#707230", "#c8a64a"))]
WEED = [(lin(a), lin(b)) for a, b in (("#2e4220", "#6a8040"), ("#34482a", "#7a9048"), ("#2a3c1c", "#62783a"))]


def make_world(kind, seed=7):
    rng = np.random.RandomState(seed + 31 + sum(ord(c) for c in kind))
    W = dict(kind=kind, ring=0.45, build="B")
    if kind == "dirt":
        P = 3
        hf = hf_dirt6(P)
        dry = lin("#cfae7c")
        W.update(P=P, hf=hf, items=[
            lumps(rng, P, 46 * P * P, (0.035, 0.06), 0.75, lin("#80592f"), lin("#a9793f"), hf, bump=0.3, dry=dry),
            lumps(rng, P, 120 * P * P, (0.02, 0.035), 0.75, lin("#86602f"), lin("#b07f44"), hf, bump=0.3, dry=dry),
            lumps(rng, P, 300 * P * P, (0.008, 0.018), 0.8, lin("#8a6434"), lin("#b8864a"), hf, bump=0.3, dry=dry),
            lumps(rng, P, 10 * P * P, (0.012, 0.03), 0.6, lin("#9a9080"), lin("#c8bea8"), hf, bump=0.25),
            twigs(rng, P, 6 * P * P, (0.1, 0.22), lin("#6a4a2a"), lin("#9a7448"), hf)])
    elif kind in ("sand", "sandp"):
        P = 3
        hf = hf_sand6(P)
        items = []
        if kind == "sandp":  # variant: pebbles and shells
            items = [lumps(rng, P, 14 * P * P, (0.012, 0.03), 0.6, lin("#a89880"), lin("#d8c8aa"), hf, bump=0.2),
                     lumps(rng, P, 3 * P * P, (0.03, 0.05), 0.25, lin("#f0dcc8"), lin("#fff0e0"), hf, bump=0.15, sink=0.6)]
        W.update(P=P, hf=hf, items=items)
    elif kind == "lakebed":
        P = 3
        hf = hf_lake6(P)
        nc = 2 * P * P
        wx, wy = [], []
        for _ in range(nc):  # a few clumps, each its own size and spread: not regular
            m, sp = rng.randint(3, 10), rng.uniform(0.03, 0.1)
            cx, cy = rng.uniform(0, P), rng.uniform(0, P)
            wx.append((cx + rng.normal(0, sp, m)) % P)
            wy.append((cy + rng.normal(0, sp, m)) % P)
        weed = V5.Field(rng, P, 0, (0.06, 0.18), 0.02, WEED, k=(0.3, 1.1), z0=top_of(hf), xy=(np.concatenate(wx), np.concatenate(wy)), tall=0.0)
        W.update(P=P, hf=hf, items=[
            lumps(rng, P, 24 * P * P, (0.018, 0.05), 0.62, lin("#9a8e72"), lin("#cfc2a0"), hf, bump=0.2),
            lumps(rng, P, 36 * P * P, (0.008, 0.02), 0.7, lin("#a09478"), lin("#c4b898"), hf, bump=0.2),
            lumps(rng, P, 3 * P * P, (0.025, 0.04), 0.25, lin("#d6cab0"), lin("#efe6d0"), hf, bump=0.15, sink=0.6),
            weed])
    else:
        P = 2
        ay = kind == "fieldy"
        hf = hf_field6(P, ay)
        rows = np.arange(4 * P) / 4.0
        along = (np.arange(18 * P)[None, :] / 18.0 + rng.uniform(-0.015, 0.015, (len(rows), 18 * P))).ravel() % P
        across = (np.repeat(rows[:, None], 18 * P, 1) + rng.uniform(-0.012, 0.012, (len(rows), 18 * P))).ravel() % P
        a3 = np.repeat(along, 3) + rng.uniform(-0.02, 0.02, len(along) * 3)
        c3 = np.repeat(across, 3) + rng.uniform(-0.015, 0.015, len(along) * 3)
        sx, sy = (c3, a3) if ay else (a3, c3)
        z0 = top_of(hf)
        stalks = V5.Field(rng, P, 0, (0.45, 0.7), 0.011, WHEAT, k=(0.1, 0.55), th=(0.0, 0.12), z0=z0, xy=(sx % P, sy % P), tall=0.0)
        idx = np.arange(len(sx))
        tx_, ty_, tz_, _ = stalks.tips(idx)
        zb = tz_ / VOX
        ears = lumps(rng, P, 0, (0.012, 0.015), 3.6, lin("#c8a040"), lin("#e8c460"), None, xy=(tx_ % P, ty_ % P), zbase=zb - 1, bump=0.15, sink=0.0, up=True)
        awns = V5.Field(rng, P, 0, (0.04, 0.07), 0.005, [(lin("#c8a848"), lin("#f4e6a8"))], k=(0.05, 0.3), th=(0.0, 0.15), xy=(tx_ % P, ty_ % P), tall=0.0)
        awns.z0 = tz_ + 0.03
        lx, ly = np.repeat(sx, 2) + rng.uniform(-0.03, 0.03, len(sx) * 2), np.repeat(sy, 2) + rng.uniform(-0.03, 0.03, len(sx) * 2)
        leaves = V5.Field(rng, P, 0, (0.16, 0.3), 0.03, [(lin("#3e5a1e"), lin("#8a9a3a"))], k=(0.9, 1.5), th=(0.15, 0.5), z0=z0, xy=(lx % P, ly % P), tall=0.0)
        W.update(P=P, hf=hf, items=[stalks, ears, awns, leaves])
    return W


def ground_part(W, i, j):
    n = 44
    ax = np.arange(-n, n + 1)
    GX, GY = np.meshgrid(ax, ax, indexing="ij")
    tx, ty = (GX + 84 * i) * VOX, (GY + 84 * j) * VOX
    z, col = W["hf"](tx, ty)
    h = (np.rint(z / VOX) + 1).astype(int)
    gx, gy, gz, cl = [], [], [], []
    for k in range(int(h.max())):
        sel = h > k
        top = h == k + 1
        c = col[sel] * np.where(top[sel], 1.0, 0.86)[:, None]
        gx.append(GX[sel]); gy.append(GY[sel]); gz.append(np.full(sel.sum(), k)); cl.append(c)
    return (np.concatenate(gx), np.concatenate(gy), np.concatenate(gz), np.concatenate(cl))


def collect(W, i, j):
    P, ring = W["P"], W["ring"]
    owned, rim = [], []
    for it in W["items"]:
        x, y = it.roots()
        for sx in (-P, 0, P):
            for sy in (-P, 0, P):
                xw, yw = x + sx - i, y + sy - j
                own = (np.abs(xw) <= 0.5) & (np.abs(yw) <= 0.5)
                near = (np.abs(xw) <= 0.5 + ring) & (np.abs(yw) <= 0.5 + ring) & ~own
                for sel, dst in ((own, owned), (near, rim)):
                    idx = np.nonzero(sel)[0]
                    if len(idx):
                        dst.append((it.vox(idx, (sx - i, sy - j), 1.0), it.veg))
    return owned, rim


def render(W, i, j, out, samples):
    C.reset()
    G._mats.clear()
    scene = bpy.context.scene
    scene.cycles.samples = samples
    cam = C.camera(round(128 * C.ART_SCALE), round(128 * C.ART_SCALE), base_from_bottom=round(32 * C.ART_SCALE), ss=2)
    cam.data.ortho_scale /= 2
    C.lights()
    owned, rim = collect(W, i, j)
    owned.append((ground_part(W, i, j), False))
    for name, parts, hold in (("own", owned, False), ("rim", rim, True)):
        for veg in (True, False):
            sel = [p[0] for p in parts if p[1] == veg and len(p[0][0])]
            if not sel:
                continue
            V, Cc, F = V5.vox_mesh(sel)
            o = G.build_obj(f"{name}{veg}", V, Cc, F, G.mat(veg), False)
            if hold:  # neighbours only cast shadows: a holdout would cut away our own pixels behind dense tall wheat
                o.visible_camera = False
            o.data.polygons.foreach_set("use_smooth", np.zeros(len(F), dtype=bool))
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    C.save_rgba(C.downsample(C.load_rgba(out), 4), out)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = argv[0]
    os.makedirs(out_dir, exist_ok=True)
    arg = lambda k, d: next((a[len(k) + 3:] for a in argv if a.startswith(f"--{k}=")), d)  # noqa: E731
    samples = int(arg("samples", "24"))
    for kind in arg("kind", "dirt").split(","):
        W = make_world(kind)
        W["ring"] = float(arg("ring", W["ring"]))
        P = W["P"]
        ph = arg("phases", "all")
        phases = [(a, b) for a in range(P) for b in range(P)] if ph == "all" else [tuple(int(v) for v in s.split(",")) for s in ph.split(";")]
        for (i, j) in phases:
            t = time.time()
            name = f"v6_{kind}_{i}_{j}.png"
            render(W, i, j, os.path.join(out_dir, name), samples)
            print(f"v6 {name} {time.time() - t:.1f}s", flush=True)


if os.environ.get("GROUND_V6_NO_MAIN") != "1":
    main()
