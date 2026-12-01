"""Meadow grass v5 (ground redesign, track A): ONE grass system (shared green palette, shading, blade style, density family) for
base, short, flowering and long grass, in two builds the owner compares:
  A = mesh blades (ground_v4's tapered ribbons, tuned to the swamp enemies' level of detail),
  B = voxels at exactly 1/84 u (VOX_SIZE of the swamp enemies, swamp_common.py: 0.012 u; 1/84 = 0.0119 u): blades one voxel wide
      with a wider foot, stepped lean, 1-voxel tips.
Same torus / owned-and-holdout method as ground_v4 (seamless variants by (x mod P, y mod P)). Long grass ramps its height and
density down over a full cell towards each edge flagged in the mask (bit0 -x, bit1 +x, bit2 -y, bit3 +y), so it fades into
short grass with no step. Flowers are large, saturated and sit above the blades.

    blender -b --python tools/blender/ground_v5.py -- <out_dir> --build=A|B --kind=grass,short,flower,long [--phases=all]
            [--masks=0,1,2,4,8,5,6,9,10] [--samples=24] --art-scale=2.0
Writes <out_dir>/v5<build>_<kind>_<i>_<j>[_m<mask>].png.
"""
import math
import os
import sys
import time

import bpy
import numpy as np

os.environ["GROUND_V4_NO_MAIN"] = "1"
sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import ground_v4 as G  # noqa: E402

lin = G.lin
VOX = 1.0 / 84.0
EDGE_CLEAR = 0.10 if os.environ.get("GROUND_V5_EDGE_CLEAR") else 0.0  # (town ground: no blades within this of a flagged edge)
RAMP = 1.0  # cells over which long grass falls to short at a flagged edge

# One palette for every kind (root, tip), linear.
PALETTE = [(lin(a), lin(b)) for a, b in (("#1f3a14", "#79a83a"), ("#244818", "#8cb840"), ("#2a501a", "#6fa036"),
                                         ("#1d3412", "#94c04a"), ("#26461a", "#82b23c"), ("#2c5420", "#9cc650"))]
SHORT_H = (0.035, 0.10)
LONG_H = (0.16, 0.36)
N_SHORT = 2400
N_LONG = 2700
# bright, saturated flower colours: (petal base, petal tip, heart)
BRIGHT = [("#f4f4f0", "#ffffff", "#ffc61a"), ("#ffc800", "#ffe14a", "#e07a00"), ("#7a2ee0", "#b878ff", "#ffe060"), ("#e83a96", "#ff86c8", "#ffe060")]
G.FLOWER_COLS = BRIGHT


def hf_green(P):
    c0, c1, c2 = lin("#1c3414"), lin("#2c4a1a"), lin("#3e5e24")

    def f(tx, ty):
        n = G.pfbm(tx, ty, P, 11, (1.5, 4, 9), (1.0, 0.6, 0.4))
        z = 0.008 * n
        col = np.where(n[..., None] < 0.5, c0 + (c1 - c0) * (n[..., None] * 2), c1 + (c2 - c1) * (n[..., None] * 2 - 1))
        return z, np.clip(col, 0, 1)
    return f


class Field(G.Blades):
    """Blade field; geom() is the mesh blade (build A), vox() the 1/84 voxel blade (build B)."""

    def vox(self, idx, shift, hmul):
        hmul = np.broadcast_to(hmul, (len(idx),))
        n = np.maximum(2, np.rint(self.h[idx] * hmul / VOX).astype(int))
        cx, cy, _, _ = self.centerline(idx, hmul)  # lean path from the mesh blade
        lx, ly = cx[:, -1] / VOX, cy[:, -1] / VOX
        bi = np.repeat(np.arange(len(idx)), n)
        k = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
        t = k / np.maximum(1, (n[bi] - 1))
        ox = np.rint(lx[bi] * t ** 1.6).astype(int)
        oy = np.rint(ly[bi] * t ** 1.6).astype(int)
        gx = np.rint((self.x[idx][bi] + shift[0]) / VOX).astype(int) + ox
        gy = np.rint((self.y[idx][bi] + shift[1]) / VOX).astype(int) + oy
        gz = k + np.rint(self.z0[idx][bi] / VOX).astype(int)
        root, tip = self.root[self.tone[idx]][bi], np.clip(self.tip[self.tone[idx]] * self.jit[idx], 0, 1)[bi]
        col = root + (tip - root) * (t ** 0.85)[:, None]
        col = col * np.minimum(1.0, 0.6 + 0.4 * np.minimum(1.0, k / 2.5))[:, None]
        # a wider foot: the lower 40 % is two voxels wide across the blade
        wa = self.wa[idx][bi]
        wx, wy = np.cos(wa), np.sin(wa)
        sx = np.where(np.abs(wx) >= np.abs(wy), np.sign(wx), 0).astype(int)
        sy = np.where(np.abs(wx) < np.abs(wy), np.sign(wy), 0).astype(int)
        foot = (t < 0.4) & (n[bi] >= 5)
        gx2, gy2, gz2, col2 = gx[foot] + sx[foot], gy[foot] + sy[foot], gz[foot], col[foot] * 0.92
        return (np.concatenate([gx, gx2]), np.concatenate([gy, gy2]), np.concatenate([gz, gz2]), np.concatenate([col, col2]))


def hfun(mask):
    def H(x, y):
        h = np.ones_like(x)
        for bit, (axis, sign) in enumerate((("x", -1), ("x", 1), ("y", -1), ("y", 1))):
            if mask >> bit & 1:
                a = x if axis == "x" else y
                d = (a + 0.5) if sign < 0 else (0.5 - a)
                h = h * G.smooth(np.maximum(d - EDGE_CLEAR, 0.0) / (RAMP - EDGE_CLEAR))
        return h
    return H


def make_world(kind, build, seed=7):
    rng = np.random.RandomState(seed + sum(ord(c) for c in kind))
    W = dict(kind=kind, ring=0.45, diamond=False, build=build)
    z0 = None
    if kind == "grass":
        P = 3
        hf = hf_green(P)
        W.update(P=P, hf=hf, items=[Field(np.random.RandomState(seed + 1), P, N_SHORT * P * P, SHORT_H, 0.011, PALETTE, z0=G.hf_ground(hf))])
    elif kind == "shortm":  # short carpet that fades out (thins and shortens) towards the flagged edges: carpet meeting paving
        P = 3
        W.update(P=P, items=[Field(np.random.RandomState(seed + 5), P, N_SHORT * P * P, SHORT_H, 0.011, PALETTE, role="L")])
    elif kind in ("short", "flower"):
        P = 3
        if kind == "flower":  # the long carpet's own base (same blades, density and palette as long m0), flowers on top of the tips
            items = [Field(np.random.RandomState(seed + 5), P, N_LONG * P * P, LONG_H, 0.017, PALETTE),
                     Field(np.random.RandomState(seed + 6), P, int(N_SHORT * 0.28) * P * P, SHORT_H, 0.011, PALETTE)]
        else:
            items = [Field(np.random.RandomState(seed + 5), P, N_SHORT * P * P, SHORT_H, 0.011, PALETTE)]
        if kind == "flower":
            n = 18 * P * P
            stems = Field(rng, P, n, (0.30, 0.46), 0.010, [(lin("#244818"), lin("#6fa036"))], k=(0.05, 0.35), th=(0.0, 0.12), tall=0.0)
            stems.veg = True
            items.append(stems)
            if build == "A":
                items.append(G.Heads(rng, P, stems.tips(np.arange(n)), (0.065, 0.09)))
            else:
                items.append(VoxHeads(rng, P, stems))
        W.update(P=P, items=items)
    elif kind == "long":
        P = 2
        W.update(P=P, items=[Field(rng, P, N_LONG * P * P, LONG_H, 0.017, PALETTE, role="L"),
                             Field(np.random.RandomState(seed + 9), P, N_SHORT * P * P, SHORT_H, 0.011, PALETTE, role="S")])
    return W


class VoxHeads:
    """Flower heads for the voxel build: a disc of petals (3-4 voxels radius) with a darker centre, on the stem tips."""

    def __init__(self, rng, P, stems):
        self.P = P
        self.stems = stems
        n = len(stems.x)
        self.r = rng.randint(3, 5, n)
        self.pick = rng.randint(0, len(BRIGHT), n)
        self.x, self.y = stems.x, stems.y
        self.cols = [(lin(a), lin(b), lin(c)) for a, b, c in BRIGHT]
        self.veg = True

    def roots(self):
        return self.x, self.y

    def vox(self, idx, shift, hmul):
        tx, ty, tz, _ = self.stems.tips(idx, shift)
        out = [[], [], [], []]
        for q, i in enumerate(idx):
            r = int(self.r[i])
            cx, cy, cz = int(round(tx[q] / VOX)), int(round(ty[q] / VOX)), int(round(tz[q] / VOX))
            base, tip, heart = self.cols[self.pick[i]][0], self.cols[self.pick[i]][1], self.cols[self.pick[i]][2]
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    d = math.hypot(dx, dy)
                    if d > r + 0.3:
                        continue
                    if d < 1.2:
                        c, z = heart, cz
                    else:
                        c, z = base + (tip - base) * (d / r), cz + (1 if d > r - 1.1 else 0)
                    out[0].append(cx + dx)
                    out[1].append(cy + dy)
                    out[2].append(z)
                    out[3].append(c)
        if not out[0]:
            return np.zeros(0, int), np.zeros(0, int), np.zeros(0, int), np.zeros((0, 3))
        return np.array(out[0]), np.array(out[1]), np.array(out[2]), np.array(out[3])


# --- build A (mesh): ground_v4's pipeline with the wider long ramp ----------------------------------------------------

def collect_a(W, i, j, mask):
    P, ring = W["P"], W["ring"]
    H = hfun(mask) if W["kind"] in ("long", "shortm") else None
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
                    if len(idx) == 0:
                        continue
                    hmul = 1.0
                    if H is not None and getattr(it, "role", None):
                        idx, hmul = ramp(it, idx, H(xw[idx], yw[idx]))
                        if len(idx) == 0:
                            continue
                    V, Cc, F = it.geom(idx, (sx - i, sy - j), hmul)
                    dst.append((V.reshape(-1, 3), Cc.reshape(-1, 4), F, V.shape[1], it.veg))
    return owned, rim


def ramp(it, idx, hv):
    """Long (L) blades thin out and shorten where hv falls; short (S) blades fill in. Returns kept idx and height multiplier."""
    keep = it.u[idx] < hv ** 0.8 if it.role == "L" else it.v[idx] < 0.28 + 0.72 * (1 - hv)
    idx, hv = idx[keep], hv[keep]
    return idx, (0.30 + 0.70 * hv if it.role == "L" else 1.0)


# --- build B (voxels) -------------------------------------------------------------------------------------------------

_DIRS = [((1, 0, 0), [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)]), ((-1, 0, 0), [(-1, -1, -1), (-1, 1, -1), (-1, 1, 1), (-1, -1, 1)]),
         ((0, 1, 0), [(-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)]), ((0, -1, 0), [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)]),
         ((0, 0, 1), [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]), ((0, 0, -1), [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1)])]


def vox_mesh(parts):
    """Union of voxel lists -> exposed-face triangles (V, C, F)."""
    gx = np.concatenate([p[0] for p in parts])
    gy = np.concatenate([p[1] for p in parts])
    gz = np.concatenate([p[2] for p in parts])
    col = np.concatenate([p[3] for p in parts])
    B, Bz = 2048, 256

    def key(x, y, z):
        return ((x + 1024) * B + (y + 1024)) * Bz + (z + 8)
    k = key(gx, gy, gz)
    k, first = np.unique(k, return_index=True)
    gx, gy, gz, col = gx[first], gy[first], gz[first], col[first]
    Vs, Cs = [], []
    for (dx, dy, dz), corners in _DIRS:
        nb = key(gx + dx, gy + dy, gz + dz)
        pos = np.searchsorted(k, nb)
        pos = np.minimum(pos, len(k) - 1)
        free = k[pos] != nb
        if not free.any():
            continue
        c = np.stack([gx[free] * VOX, gy[free] * VOX, (gz[free] + 0.5) * VOX], 1)
        V = c[:, None, :] + np.array(corners)[None] * (VOX / 2)
        Vs.append(V.reshape(-1, 3))
        Cs.append(np.repeat(col[free], 4, axis=0))
    V = np.concatenate(Vs)
    Cc = np.ones((len(V), 4))
    Cc[:, :3] = np.concatenate(Cs)
    nq = len(V) // 4
    q = np.arange(nq)[:, None] * 4
    F = np.concatenate([q + [0, 1, 2], q + [0, 2, 3]]).reshape(-1, 3) if False else np.stack([q + np.array([0, 1, 2]), q + np.array([0, 2, 3])], 1).reshape(-1, 3)
    return V, Cc, F


def collect_b(W, i, j, mask):
    P, ring = W["P"], W["ring"]
    H = hfun(mask) if W["kind"] == "long" else None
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
                    if len(idx) == 0:
                        continue
                    hmul = 1.0
                    if H is not None and getattr(it, "role", None):
                        idx, hmul = ramp(it, idx, H(xw[idx], yw[idx]))
                        if len(idx) == 0:
                            continue
                    dst.append(it.vox(idx, (sx - i, sy - j), hmul))
    return owned, rim


def render(W, i, j, mask, out, samples):
    C.reset()
    G._mats.clear()
    scene = bpy.context.scene
    scene.cycles.samples = samples
    cam = C.camera(round(128 * C.ART_SCALE), round(128 * C.ART_SCALE), base_from_bottom=round(32 * C.ART_SCALE), ss=2)
    cam.data.ortho_scale /= 2
    C.lights()
    if "hf" in W:
        G.height_object(W, i, j)
    if W["build"] == "A":
        owned, rim = collect_a(W, i, j, mask)
        for veg in (True, False):
            G.make_obj(f"own{veg}", owned, veg)
            G.make_obj(f"rim{veg}", rim, veg, holdout=True)
    else:
        owned, rim = collect_b(W, i, j, mask)
        for name, parts, hold in (("own", owned, False), ("rim", rim, True)):
            parts = [p for p in parts if len(p[0])]
            if parts:
                V, Cc, F = vox_mesh(parts)
                o = G.build_obj(name, V, Cc, F, G.mat(True), hold)
                o.data.polygons.foreach_set("use_smooth", np.zeros(len(F), dtype=bool))
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    px = C.downsample(C.load_rgba(out), 4)
    C.save_rgba(px, out)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = argv[0]
    os.makedirs(out_dir, exist_ok=True)
    arg = lambda k, d: next((a[len(k) + 3:] for a in argv if a.startswith(f"--{k}=")), d)  # noqa: E731
    build = arg("build", "B")  # B (1/84 voxels) is the chosen method; A (mesh blades) stays behind --build=A
    samples = int(arg("samples", "24"))
    masks = [int(m) for m in arg("masks", "0").split(",")]
    for kind in arg("kind", "grass").split(","):
        W = make_world(kind, build)
        P = W["P"]
        ph = arg("phases", "all")
        phases = [(a, b) for a in range(P) for b in range(P)] if ph == "all" else [tuple(int(v) for v in s.split(",")) for s in ph.split(";")]
        for (i, j) in phases:
            for m in (masks if kind in ("long", "shortm") else [0]):
                t = time.time()
                name = f"v5{build}_{kind}_{i}_{j}" + (f"_m{m}" if kind in ("long", "shortm") else "") + ".png"
                render(W, i, j, m, os.path.join(out_dir, name), samples)
                print(f"v5 {name} {time.time() - t:.1f}s", flush=True)


if os.environ.get("GROUND_V5_NO_MAIN") != "1":
    main()
