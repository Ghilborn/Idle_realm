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
PER = {"dirt": 3, "sand": 3, "lakebed": 3, "fieldx": 2, "fieldy": 2}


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


def lumps(rng, P, n, size, squash, lo, hi, hf=None, xy=None, zbase=None, bump=0.2, sink=0.35, elong=1.0, up=False):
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
        col = base[None, :] * (0.76 + 0.34 * zn)[:, None] * rng.uniform(0.93, 1.07, (len(dz), 1))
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


WHEAT = [(lin(a), lin(b)) for a, b in (("#7a7a34", "#d8b458"), ("#847a38", "#e0be60"), ("#707230", "#c8a64a"))]
WEED = [(lin(a), lin(b)) for a, b in (("#1c2a12", "#4a5e2e"), ("#22301a", "#58683a"), ("#1a2810", "#44582a"))]


def make_world(kind, seed=7):
    rng = np.random.RandomState(seed + 31 + sum(ord(c) for c in kind))
    W = dict(kind=kind, ring=0.45, build="B")
    if kind == "dirt":
        P = 3
        hf = G.hf_dirt(P)
        W.update(P=P, hf=hf, items=[
            lumps(rng, P, 340 * P * P, (0.012, 0.04), 0.55, lin("#3a2a1c"), lin("#6c5a42"), hf, bump=0.35),
            lumps(rng, P, 12 * P * P, (0.012, 0.034), 0.6, lin("#5c5850"), lin("#9c9484"), hf, bump=0.25),
            lumps(rng, P, 1 * P * P, (0.045, 0.07), 0.55, lin("#585248"), lin("#8c8474"), hf, bump=0.2),
            twigs(rng, P, 8 * P * P, (0.1, 0.26), lin("#3a2a1a"), lin("#6a5238"), hf)])
    elif kind == "sand":
        P = 3
        hf = G.hf_sand(P)
        W.update(P=P, hf=hf, items=[
            lumps(rng, P, 16 * P * P, (0.012, 0.034), 0.6, lin("#78726a"), lin("#b4aa98"), hf, bump=0.2),
            lumps(rng, P, 3 * P * P, (0.03, 0.05), 0.25, lin("#d8c8b0"), lin("#f0e2d0"), hf, bump=0.15, sink=0.6),
            lumps(rng, P, 60 * P * P, (0.006, 0.012), 0.8, lin("#b8a074"), lin("#d4be90"), hf, bump=0.2)])
    elif kind == "lakebed":
        P = 3
        hf = G.hf_lake(P)
        cx, cy = rng.uniform(0, P, 5 * P * P), rng.uniform(0, P, 5 * P * P)
        wx = (np.repeat(cx, 14) + rng.normal(0, 0.06, len(cx) * 14)) % P
        wy = (np.repeat(cy, 14) + rng.normal(0, 0.06, len(cx) * 14)) % P
        weed = V5.Field(rng, P, 0, (0.08, 0.2), 0.02, WEED, k=(0.3, 1.0), z0=top_of(hf), xy=(wx, wy), tall=0.0)
        W.update(P=P, hf=hf, items=[
            lumps(rng, P, 36 * P * P, (0.018, 0.055), 0.62, lin("#625c50"), lin("#9a8e78"), hf, bump=0.2),
            lumps(rng, P, 40 * P * P, (0.008, 0.02), 0.7, lin("#6a6252"), lin("#8c8068"), hf, bump=0.2),
            lumps(rng, P, 3 * P * P, (0.025, 0.04), 0.25, lin("#a89c86"), lin("#c8bca4"), hf, bump=0.15, sink=0.6),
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
        c = col[sel] * np.where(top[sel], 1.0, 0.72)[:, None]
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


main()
