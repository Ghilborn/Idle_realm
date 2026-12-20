"""Farm fields and crops as voxel models (Garrett 2026-12-20: "a 3d model of the plantable field, along with these
plantable crops ... Model trellises or anything else that is logical ... Fields should be upgradable to a 100x100
tile farm").

Built straight on a voxel lattice like the kit v4 floors (kit4_floor3d): 1/84 unit across (the ground skill's crop
density), 1 sheet px high (kit3_pieces.VZ), drawn by kit3_render.make_objects with the kit's Cycles rig. Nothing is
sampled down from smooth solids: stems, wires and strings are drawn as 1-voxel lines, leaves and fruit as small
filled shapes, canopies as ellipsoids with a dithered leafy shell.

The ground is tilled soil in ridges (rows) along x or y. Every pattern repeats on whole cells (a crop's own period
in cells along and across its rows), so a field of any size, up to the 100 x 100 farm, is a grid of the same
tiles: the game picks the tile of a cell by (x mod period, y mod period).

    patch(crop, cells_u, cells_v, stage="ripe")    a Vox of `crop` planted over cells_u x cells_v cells
    CROPS                                          the crop table (rows per cell, periods, heights)

Crops: field (bare tilled soil), wheat, barley, flax, jute, tomatoes, potatoes, cotton, apple, peach, mulberry,
hops (poles, top wire and strings), grapes (posts and three wires).
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import kit3_pieces as P  # noqa: E402

GX = 1.0 / 84.0          # footprint voxel (ground skill: 1/84 u)
VZ = P.VZ                 # height voxel (1 sheet px at art scale 2.0)
VS = np.array([GX, GX, VZ])


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255.0


def mix(a, b, t):
    t = np.asarray(t, np.float32)
    if t.ndim:
        t = t[..., None]
    return a + (b - a) * t


def hash3(i, j, k, s=0):
    """A float in [0, 1) per integer triple (vectorised)."""
    h = (np.asarray(i, np.int64) * 73856093) ^ (np.asarray(j, np.int64) * 19349663) ^ (np.asarray(k, np.int64) * 83492791) ^ (s * 2654435761)
    h = (h ^ (h >> 13)) * 1274126177
    h = h ^ (h >> 16)
    return (h & 0xFFFFFF).astype(np.float32) / float(0x1000000)


# -------------------------------------------------------------------------------------------------------------------
# The voxel canvas
# -------------------------------------------------------------------------------------------------------------------
class Vox:
    """Occupancy and colour (sRGB uint8) over a box of the lattice; voxel (i, j, k) covers
    [ (i0+i)*GX, (i0+i+1)*GX ) in x, the same in y, and [ (k0+k)*VZ, ... ) in z."""

    def __init__(self, x0, x1, y0, y1, z0, z1):
        self.i0 = np.array([int(round(x0 / GX)), int(round(y0 / GX)), int(math.floor(z0 / VZ))])
        self.n = (int(round((x1 - x0) / GX)), int(round((y1 - y0) / GX)), int(math.ceil((z1 - z0) / VZ)) + 1)
        self.occ = np.zeros(self.n, bool)
        self.rgb = np.zeros(self.n + (3,), np.uint8)
        self._offs = {}

    def _q(self, pts):
        q = np.floor(np.asarray(pts, np.float64) / VS).astype(np.int64) - self.i0
        ok = np.all((q >= 0) & (q < np.array(self.n)), axis=1)
        return q, ok

    def put(self, pts, col, jit=0.06, seed=0):
        """Set the voxels holding `pts` (n, 3) to `col` ((3,) or (n, 3), sRGB 0..1), with a small per-voxel tone."""
        pts = np.asarray(pts, np.float64).reshape(-1, 3)
        q, ok = self._q(pts)
        col = np.broadcast_to(np.asarray(col, np.float32), (len(pts), 3))[ok]
        q = q[ok]
        if not len(q):
            return
        if jit:
            h = hash3(q[:, 0] + self.i0[0], q[:, 1] + self.i0[1], q[:, 2] + self.i0[2], seed)
            col = col * (1.0 + jit * (h[:, None] - 0.5) * 2.0)
        t = (q[:, 0], q[:, 1], q[:, 2])
        self.occ[t] = True
        self.rgb[t] = np.round(np.clip(col, 0, 1) * 255).astype(np.uint8)

    def offs(self, r):
        """Lattice offsets of a ball of radius r (world units); r below half a voxel is one voxel."""
        key = int(round(r / GX * 4))
        if key not in self._offs:
            rr = max(key / 4.0 * GX, 0.5 * GX)
            a = int(math.ceil(rr / GX))
            c = int(math.ceil(rr / VZ))
            g = np.mgrid[-a:a + 1, -a:a + 1, -c:c + 1].reshape(3, -1).T
            d2 = (g[:, 0] * GX) ** 2 + (g[:, 1] * GX) ** 2 + (g[:, 2] * VZ) ** 2
            self._offs[key] = g[d2 <= rr * rr + 1e-12]
        return self._offs[key]

    def dab(self, pts, r, col, jit=0.06, seed=0):
        """Balls of radius r round each point."""
        pts = np.asarray(pts, np.float64).reshape(-1, 3)
        if not len(pts):
            return
        o = self.offs(r).astype(np.float64) * VS
        col = np.broadcast_to(np.asarray(col, np.float32), (len(pts), 3))
        P2 = (pts[:, None, :] + o[None, :, :]).reshape(-1, 3)
        C2 = np.repeat(col, len(o), axis=0)
        self.put(P2, C2, jit, seed)

    def path(self, pts, r0, r1, col0, col1=None, jit=0.06, seed=0):
        """A tapering tube along a polyline (pts (m, 3)), radius r0 at the start to r1 at the end."""
        pts = np.asarray(pts, np.float64)
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        L = float(seg.sum())
        if L <= 0:
            return
        n = max(2, int(L / (0.45 * GX)) + 1)
        s = np.linspace(0, L, n)
        cum = np.concatenate([[0.0], np.cumsum(seg)])
        P2 = np.stack([np.interp(s, cum, pts[:, a]) for a in range(3)], 1)
        t = s / L
        r = r0 + (r1 - r0) * t
        c0 = np.asarray(col0, np.float32)
        c1 = c0 if col1 is None else np.asarray(col1, np.float32)
        C2 = mix(c0, c1, t)
        key = np.round(r / GX * 2) / 2
        for k in np.unique(key):
            m = key == k
            self.dab(P2[m], k * GX, C2[m], jit, seed)

    def line(self, p0, p1, r0, r1, col0, col1=None, bend=(0, 0, 0), jit=0.06, seed=0, n=8):
        p0, p1, b = (np.asarray(v, np.float64) for v in (p0, p1, bend))
        t = np.linspace(0, 1, n)[:, None]
        pts = p0 + (p1 - p0) * t + b * np.sin(np.pi * t)
        self.path(pts, r0, r1, col0, col1, jit, seed)

    def blob(self, c, rad, col, col_dark=None, shell=0.0, dens=1.0, seed=0, jit=0.1, keep=None):
        """A filled ellipsoid (radii rad); with shell > 0 its outer `shell` (fraction of the radius) is dithered to
        `dens`, a leafy surface. Colour fades from col_dark (inside, below) to col (outside, on top)."""
        c = np.asarray(c, np.float64)
        rad = np.asarray(rad, np.float64)
        lo, ok = self._q((c - rad)[None])
        hi, _ = self._q((c + rad)[None])
        lo = np.clip(lo[0], 0, np.array(self.n) - 1)
        hi = np.clip(hi[0] + 1, 0, np.array(self.n))
        if np.any(hi <= lo):
            return
        g = np.mgrid[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]].reshape(3, -1).T
        w = (g + self.i0 + 0.5) * VS
        d = np.sqrt((((w - c) / rad) ** 2).sum(1))
        m = d <= 1.0
        if shell > 0:
            h = hash3(g[:, 0] + self.i0[0], g[:, 1] + self.i0[1], g[:, 2] + self.i0[2], seed + 7)
            m &= (d < 1.0 - shell) | (h < dens)
        if keep is not None:
            m &= keep(w)
        g, w, d = g[m], w[m], d[m]
        if not len(g):
            return
        up = np.clip(((w[:, 2] - c[2]) / rad[2] + 1) / 2, 0, 1)
        t = np.clip(0.55 * d + 0.45 * up, 0, 1)
        cd = np.asarray(col if col_dark is None else col_dark, np.float32)
        C2 = mix(cd, np.asarray(col, np.float32), t)
        self.put(w, C2, jit, seed)

    def ground(self, hgt, col, z_bot):
        """Columns from z_bot up to hgt(x, y), coloured col(x, y, z) (both vectorised over the lattice)."""
        X = (np.arange(self.n[0]) + self.i0[0] + 0.5) * GX
        Y = (np.arange(self.n[1]) + self.i0[1] + 0.5) * GX
        XX, YY = np.meshgrid(X, Y, indexing="ij")
        top = np.floor(hgt(XX, YY) / VZ).astype(np.int64) - self.i0[2]
        bot = int(math.floor(z_bot / VZ)) - self.i0[2]
        kk = np.arange(self.n[2])[None, None, :]
        occ = (kk >= bot) & (kk <= top[..., None])
        self.occ |= occ
        Z = (np.arange(self.n[2]) + self.i0[2] + 0.5) * VZ
        for k in range(self.n[2]):
            s = occ[:, :, k]
            if s.any():
                cc = col(XX[s], YY[s], np.full(s.sum(), Z[k]))
                h = hash3(np.nonzero(s)[0] + self.i0[0], np.nonzero(s)[1] + self.i0[1], k + self.i0[2], 3)
                cc = cc * (1.0 + 0.05 * (h[:, None] - 0.5) * 2.0)
                self.rgb[:, :, k][s] = np.round(np.clip(cc, 0, 1) * 255).astype(np.uint8)
        return top

    def field(self, own_rects=None, offset=(0.0, 0.0, 0.0)):
        return VField(self, own_rects, offset)


class VField:
    """What kit3_pieces.faces, Field.bounds and kit4_voxel.cut_object read: lab, col, cls, o, vs, n, i0."""

    bounds = P.Field.bounds

    def __init__(self, V, own_rects, offset):
        lab = V.occ.astype(np.uint8)
        if own_rects is not None:
            X = (np.arange(V.n[0]) + V.i0[0] + 0.5) * GX + offset[0]
            Y = (np.arange(V.n[1]) + V.i0[1] + 0.5) * GX + offset[1]
            XX, YY = np.meshgrid(X, Y, indexing="ij")
            own = np.zeros(XX.shape, bool)
            for (x0, x1, y0, y1) in own_rects:
                own |= (XX >= x0) & (XX < x1) & (YY >= y0) & (YY < y1)
            lab = np.where(V.occ, np.where(own[..., None], 1, 2), 0).astype(np.uint8)
        self.lab = lab
        self.col = V.rgb
        self.cls = np.where(lab > 0, P.CLS_SOLID, 0).astype(np.uint8)
        self.i0 = V.i0
        self.vs = VS.copy()
        self.o = V.i0 * VS + np.asarray(offset, float)
        self.n = lab.shape


# -------------------------------------------------------------------------------------------------------------------
# Palette
# -------------------------------------------------------------------------------------------------------------------
C = {k: rgb(v) for k, v in dict(
    soil="#6b4a2e", soil_dk="#4a3220", soil_lt="#86603c", clod="#5a3d26", straw_mulch="#b89a5a",
    wheat="#d8ad52", wheat_dk="#a97f34", wheat_ear="#e9c164", wheat_awn="#f0d488",
    barley="#d4b868", barley_dk="#a08446", barley_ear="#dcc278", barley_awn="#e4cf92",
    flax="#6f9468", flax_dk="#4f6e4a", flax_bloom="#6f8ee0", flax_bloom_dk="#4f68b8", flax_boll="#b89858",
    jute="#4f8a32", jute_dk="#3a5e24", jute_red="#7a4a30", jute_leaf="#5c9a3a",
    leaf="#4f8a34", leaf_dk="#2f5a22", leaf_lt="#78ac4a",
    tomato="#d2361e", tomato_dk="#8e1e12", tomato_hi="#ff6a4a", tomato_green="#8cb44a", tomato_or="#e8782a",
    stake="#8a6a48", stake_dk="#5e4630", twine="#d8c8a0",
    potato_leaf="#4a7e30", potato_leaf_lt="#6e9e44", potato_flower="#efe6f2", potato_eye="#f2d24a", tuber="#c49a62",
    cotton_stem="#6e4a30", cotton_leaf="#4a7030", cotton_leaf_red="#8a4a2a", boll="#f4f1e8", boll_dk="#cfc8b8",
    bract="#6a4a30",
    bark="#6e5844", bark_dk="#4a3a2c", apple_leaf="#4a7e30", apple_leaf_dk="#2c5220", apple_leaf_lt="#6ea242",
    apple="#c8281e", apple_dk="#86160f", apple_hi="#f05a3a", apple_yel="#d8b23a",
    peach_leaf="#5e9a38", peach_leaf_dk="#3a6a26", peach="#f09a5a", peach_dk="#c85a32", peach_hi="#ffc88a",
    mul_leaf="#4c8c2c", mul_leaf_dk="#2e5c1e", mul_leaf_lt="#72ae44", mulberry="#3a1430", mulberry_red="#a8243a",
    pole="#8a7258", pole_dk="#5e4c3a", wire="#7a7a78", string="#c8b88a",
    hop_leaf="#3e7a2a", hop_leaf_dk="#285220", hop_leaf_lt="#5e9a3a", hop_cone="#b8d870", hop_cone_dk="#86a84a",
    post="#8e7c66", post_dk="#5e5244", vine="#6a5038", vine_dk="#4a3826",
    grape_leaf="#4e8a30", grape_leaf_dk="#2e5a20", grape_leaf_lt="#76ae46", grape="#4a1e54", grape_hi="#7a4a8e",
    grape_bloom="#8a7aa8",
).items()}


# -------------------------------------------------------------------------------------------------------------------
# Crops
# -------------------------------------------------------------------------------------------------------------------
# rows: rows per cell (across); per_u / per_v: pattern period in cells along / across rows; ridge: furrow depth (u);
# hill: the ridge tops' extra height for hilled crops; label and height (u) for the previews.
CROPS = {
    "field":    dict(rows=4, per_u=1, per_v=1, ridge=0.045, label="Tilled field"),
    "wheat":    dict(rows=4, per_u=1, per_v=1, ridge=0.04, label="Wheat"),
    "barley":   dict(rows=4, per_u=1, per_v=1, ridge=0.04, label="Barley"),
    "flax":     dict(rows=5, per_u=1, per_v=1, ridge=0.035, label="Flax (in flower)"),
    "jute":     dict(rows=3, per_u=1, per_v=1, ridge=0.04, label="Jute"),
    "tomatoes": dict(rows=1, per_u=1, per_v=1, ridge=0.05, hill=0.03, label="Tomatoes on stakes"),
    "potatoes": dict(rows=1, per_u=1, per_v=1, ridge=0.04, hill=0.1, label="Potatoes in hills"),
    "cotton":   dict(rows=1, per_u=1, per_v=1, ridge=0.045, label="Cotton"),
    "apple":    dict(rows=1, per_u=3, per_v=3, ridge=0.02, label="Apple tree"),
    "peach":    dict(rows=1, per_u=3, per_v=3, ridge=0.02, label="Peach tree"),
    "mulberry": dict(rows=1, per_u=3, per_v=3, ridge=0.02, label="Mulberry"),
    "hops":     dict(rows=0.5, per_u=3, per_v=2, ridge=0.04, hill=0.03, label="Hops on poles"),
    "grapes":   dict(rows=0.5, per_u=2, per_v=2, ridge=0.035, hill=0.02, label="Grapes on a trellis"),
}


class Plot:
    """A crop planted over cells [0, cu) x [0, cv) (cell (a, b) centred on (a + 0.5, b + 0.5)), rows along x."""

    def __init__(self, crop, cu, cv, stage="ripe", seed=1):
        self.crop, self.cu, self.cv, self.stage, self.seed = crop, cu, cv, stage, seed
        self.spec = CROPS[crop]
        self.sp = 1.0 / self.spec["rows"]          # row spacing (u)

    # rows run along x; row centres across (y) at (j + 0.5) * sp
    def row_centres(self):
        n = int(round(self.cv / self.sp))
        return [(j + 0.5) * self.sp for j in range(n)]

    def soil_h(self, X, Y):
        sp, a = self.sp, self.spec["ridge"]
        hill = self.spec.get("hill", 0.0)
        ph = (Y / sp) % 1.0
        prof = np.cos(np.pi * (ph - 0.5)) ** 2                     # 1 on the ridge, 0 in the furrow
        if hill and sp >= 1.0:                                     # one wide bed a row: flat-topped ridge
            prof = np.clip(1.6 * np.cos(np.pi * (ph - 0.5)) ** 2, 0, 1)
        # periodic clod noise (whole cells)
        tau = 2 * np.pi
        n = (0.5 * np.sin(tau * (3 * X + 2 * Y) + 1.3) + 0.35 * np.sin(tau * (5 * X - 4 * Y) + 0.4)
             + 0.25 * np.sin(tau * (11 * X + 7 * Y) + 2.1) + 0.2 * np.sin(tau * (17 * X - 13 * Y)))
        h = (a + hill) * prof + 0.008 * n
        # small clods: a hash per 3-voxel block
        bi, bj = np.floor(X / (3 * GX)).astype(np.int64), np.floor(Y / (3 * GX)).astype(np.int64)
        cl = hash3(bi % (84 * self.spec["per_u"] // 3 + 1000), bj, 0, 11)
        h = h + np.where(cl > 0.93, 0.012, 0.0)
        return h

    def soil_col(self, X, Y, Z):
        h = self.soil_h(X, Y)
        a = self.spec["ridge"] + self.spec.get("hill", 0.0)
        t = np.clip(h / max(a, 1e-3), 0, 1)
        c = mix(C["soil_dk"], C["soil_lt"], 0.25 + 0.6 * t)
        under = np.clip((h - Z) / 0.03, 0, 1)                      # darker below the surface (cut faces)
        return mix(c, C["soil_dk"] * 0.85, under)

    def gz(self, x, y):
        return float(self.soil_h(np.array([x]), np.array([y]))[0])

    def rng(self, *k):
        return np.random.default_rng([abs(int(v)) for v in (self.seed,) + k])

    def draw(self, V):
        V.ground(self.soil_h, self.soil_col, -0.08)
        f = getattr(self, "_" + self.crop, None)
        if f is not None:
            f(V)

    # --- small grains -------------------------------------------------------------------------------------------
    def _grain(self, V, kind):
        barley = kind == "barley"
        H = 0.78 if barley else 0.92
        per_row = 48 if barley else 52
        for j, v in enumerate(self.row_centres()):
            for a in range(self.cu):
                R = self.rng(1, a % self.spec["per_u"], j)
                for s in range(per_row):
                    u = a + (s + R.uniform(0.1, 0.9)) / per_row
                    vv = v + R.normal(0, 0.035)
                    z0 = self.gz(u, vv) - 0.01
                    h = H * R.uniform(0.86, 1.06)
                    lean = R.normal(0, 0.05, 2)
                    top = np.array([u + lean[0], vv + lean[1], z0 + h])
                    base = np.array([u, vv, z0])
                    mid = (base + top) / 2 + np.array([lean[0] * 0.3, lean[1] * 0.3, 0])
                    sc = C["barley" if barley else "wheat"]
                    sd = C["barley_dk" if barley else "wheat_dk"]
                    V.path(np.array([base, mid, top]), 0.0, 0.0, sd, sc, jit=0.08, seed=1)
                    if R.uniform() < 0.5:     # a dry leaf blade off the stem
                        b0 = base + (top - base) * R.uniform(0.3, 0.6)
                        d = R.normal(0, 1, 2)
                        d = d / (np.linalg.norm(d) + 1e-6) * 0.12
                        V.line(b0, b0 + np.array([d[0], d[1], -0.04]), 0, 0, sd, sc, bend=(0, 0, 0.04), seed=2)
                    if barley:            # nodding ear with long awns
                        d = np.array([lean[0], lean[1], 0.0])
                        d = d / (np.linalg.norm(d) + 1e-6)
                        e0 = top
                        e1 = top + d * 0.07 + np.array([0, 0, -0.05])
                        V.line(e0, e1, 0.011, 0.007, C["barley_ear"], C["barley"], bend=(0, 0, 0.02), seed=3)
                        for k in range(4):
                            p = e0 + (e1 - e0) * (k / 3)
                            aw = p + d * 0.09 + R.normal(0, 0.025, 3) + np.array([0, 0, -0.07])
                            V.line(p, aw, 0, 0, C["barley_awn"], C["barley_awn"], n=4, seed=4)
                    else:                 # upright ear, short awns
                        e1 = top + np.array([lean[0] * 0.12, lean[1] * 0.12, 0.085])
                        V.line(top, e1, 0.013, 0.009, C["wheat_ear"], C["wheat_ear"], seed=3, jit=0.1)
                        for k in range(3):
                            p = top + (e1 - top) * (0.4 + 0.3 * k)
                            aw = p + np.array([*R.normal(0, 0.018, 2), 0.04])
                            V.line(p, aw, 0, 0, C["wheat_awn"], C["wheat_awn"], n=3, seed=4)

    def _wheat(self, V):
        self._grain(V, "wheat")

    def _barley(self, V):
        self._grain(V, "barley")

    # --- flax ------------------------------------------------------------------------------------------------------
    def _flax(self, V):
        for j, v in enumerate(self.row_centres()):
            for a in range(self.cu):
                R = self.rng(2, a, j)
                for s in range(22):
                    u = a + (s + R.uniform(0.1, 0.9)) / 22
                    vv = v + R.normal(0, 0.03)
                    z0 = self.gz(u, vv) - 0.01
                    h = R.uniform(0.62, 0.78)
                    lean = R.normal(0, 0.03, 2)
                    top = np.array([u + lean[0], vv + lean[1], z0 + h])
                    V.line((u, vv, z0), top, 0, 0, C["flax_dk"], C["flax"], seed=5)
                    # fine leaves up the stem
                    for k in range(4):
                        p = np.array([u, vv, z0]) + (top - np.array([u, vv, z0])) * R.uniform(0.2, 0.8)
                        d = R.normal(0, 1, 2)
                        d = d / (np.linalg.norm(d) + 1e-6) * 0.035
                        V.line(p, p + np.array([d[0], d[1], 0.03]), 0, 0, C["flax"], C["flax"], n=3, seed=6)
                    # branching top with flowers
                    for k in range(R.integers(2, 5)):
                        d = R.normal(0, 1, 2)
                        d = d / (np.linalg.norm(d) + 1e-6) * R.uniform(0.03, 0.06)
                        fp = top + np.array([d[0], d[1], R.uniform(0.02, 0.07)])
                        V.line(top, fp, 0, 0, C["flax"], C["flax"], n=4, seed=6)
                        if self.stage == "ripe":
                            V.dab([fp], 0.012, C["flax_boll"], seed=7)
                        else:
                            V.dab([fp], 0.019, C["flax_bloom_dk"], seed=7)
                            V.dab([fp + np.array([0, 0, 0.008])], 0.016, C["flax_bloom"], jit=0.08, seed=8)

    # --- jute --------------------------------------------------------------------------------------------------------
    def _jute(self, V):
        for j, v in enumerate(self.row_centres()):
            for a in range(self.cu):
                R = self.rng(3, a, j)
                for s in range(9):
                    u = a + (s + R.uniform(0.15, 0.85)) / 9
                    vv = v + R.normal(0, 0.03)
                    z0 = self.gz(u, vv) - 0.01
                    h = R.uniform(1.55, 1.85)
                    lean = R.normal(0, 0.03, 2)
                    base = np.array([u, vv, z0])
                    top = np.array([u + lean[0], vv + lean[1], z0 + h])
                    V.line(base, top, 0.011, 0.006, C["jute_red"], C["jute"], seed=9)
                    # leaves along the upper 60%: long ovals pointing out and up, drooping tips
                    nl = 9
                    for k in range(nl):
                        t = 0.4 + 0.6 * k / nl
                        p = base + (top - base) * t
                        ang = R.uniform(0, 2 * np.pi)
                        L = 0.16 * (1.1 - 0.5 * t) + 0.04
                        d = np.array([np.cos(ang), np.sin(ang), 0.0])
                        tip = p + d * L + np.array([0, 0, -0.02])
                        mid = (p + tip) / 2 + np.array([0, 0, 0.035])
                        w = 0.022
                        V.path(np.array([p, mid, tip]), w * 0.6, 0.0, C["jute_dk"], C["jute_leaf"], jit=0.12, seed=10)
                    # tuft at the top
                    V.blob(top + np.array([0, 0, 0.02]), (0.05, 0.05, 0.06), C["jute_leaf"], C["jute_dk"], shell=0.5,
                           dens=0.5, seed=11)

    # --- tomatoes ---------------------------------------------------------------------------------------------------
    def _tomatoes(self, V):
        for j, v in enumerate(self.row_centres()):
            for a in range(self.cu):
                R = self.rng(4, a, j)
                for s in range(2):
                    u = a + 0.25 + 0.5 * s + R.uniform(-0.03, 0.03)
                    z0 = self.gz(u, v)
                    # stake: a square cane, a little out of true, tied with twine
                    st = np.array([u + 0.05, v + 0.04, z0 - 0.05])
                    stt = st + np.array([R.normal(0, 0.01), R.normal(0, 0.01), 1.3])
                    V.line(st, stt, 0.016, 0.014, C["stake_dk"], C["stake"], seed=12)
                    for tz in (0.35, 0.7, 1.0):
                        tp = st + (stt - st) * (tz / 1.35)
                        V.dab([tp], 0.024, C["twine"], seed=13)
                    # main stem winding up the stake
                    pts = []
                    for k in range(14):
                        t = k / 13
                        ang = t * 4.0
                        pts.append((u + 0.05 * np.cos(ang) * 0.4, v + 0.05 * np.sin(ang) * 0.4, z0 + 1.15 * t))
                    V.path(np.array(pts), 0.012, 0.007, C["leaf_dk"], C["leaf"], seed=14)
                    # leaf clusters out from the stem
                    for k in range(12):
                        t = 0.12 + 0.85 * k / 12
                        c0 = np.array([u, v, z0 + 1.15 * t])
                        ang = R.uniform(0, 2 * np.pi)
                        rr = R.uniform(0.1, 0.22) * (1.15 - 0.6 * t)
                        c1 = c0 + np.array([np.cos(ang) * rr, np.sin(ang) * rr, R.uniform(-0.02, 0.05)])
                        V.line(c0, c1, 0.004, 0.0, C["leaf_dk"], C["leaf"], seed=15)
                        V.blob(c1, (0.075, 0.075, 0.05), C["leaf_lt"], C["leaf_dk"], shell=0.6, dens=0.55, seed=16 + k)
                    # fruit trusses
                    for k in range(5):
                        t = R.uniform(0.2, 0.75)
                        ang = R.uniform(0, 2 * np.pi)
                        c1 = np.array([u + np.cos(ang) * 0.12, v + np.sin(ang) * 0.12, z0 + 1.15 * t - 0.04])
                        for f in range(R.integers(2, 5)):
                            fp = c1 + np.array([*R.normal(0, 0.035, 2), -f * 0.05])
                            ripe = R.uniform()
                            col = C["tomato"] if ripe < 0.7 else (C["tomato_or"] if ripe < 0.85 else C["tomato_green"])
                            dk = C["tomato_dk"] if ripe < 0.85 else C["leaf_dk"]
                            V.blob(fp, (0.036, 0.036, 0.032), col, dk, seed=30 + f)
                            V.dab([fp + np.array([0, 0, 0.034])], 0.008, C["leaf_dk"], seed=31)

    # --- potatoes ---------------------------------------------------------------------------------------------------
    def _potatoes(self, V):
        for j, v in enumerate(self.row_centres()):
            for a in range(self.cu):
                R = self.rng(5, a, j)
                for s in range(3):
                    u = a + (s + 0.5) / 3 + R.uniform(-0.04, 0.04)
                    z0 = self.gz(u, v)
                    # a low bushy mound of compound leaves
                    for k in range(16):
                        ang = R.uniform(0, 2 * np.pi)
                        rr = R.uniform(0.0, 0.17)
                        c = np.array([u + np.cos(ang) * rr, v + np.sin(ang) * rr, z0 + R.uniform(0.12, 0.36) - rr * 0.5])
                        V.line((u, v, z0), c, 0.006, 0.003, C["leaf_dk"], C["potato_leaf"], seed=40)
                        V.blob(c, (0.07, 0.07, 0.045), C["potato_leaf_lt"], C["leaf_dk"], shell=0.6, dens=0.55, seed=41 + k)
                    for k in range(R.integers(3, 6)):    # flower clusters on top
                        ang = R.uniform(0, 2 * np.pi)
                        rr = R.uniform(0.0, 0.12)
                        fp = np.array([u + np.cos(ang) * rr, v + np.sin(ang) * rr, z0 + R.uniform(0.38, 0.44)])
                        for f in range(4):
                            q = fp + np.array([*R.normal(0, 0.014, 2), R.normal(0, 0.006)])
                            V.dab([q], 0.011, C["potato_flower"], seed=42)
                            V.dab([q + np.array([0, 0, 0.007])], 0.0, C["potato_eye"], jit=0, seed=43)
                    if self.stage == "ripe" and R.uniform() < 0.6:   # a tuber showing at the ridge's side
                        side = R.choice([-1, 1])
                        tp = np.array([u + R.uniform(-0.1, 0.1), v + side * 0.25, 0])
                        tp[2] = self.gz(tp[0], tp[1]) + 0.01
                        V.blob(tp, (0.04, 0.03, 0.028), C["tuber"], C["tuber"] * 0.75, seed=44)

    # --- cotton -----------------------------------------------------------------------------------------------------
    def _cotton(self, V):
        for j, v in enumerate(self.row_centres()):
            for a in range(self.cu):
                R = self.rng(6, a, j)
                for s in range(3):
                    u = a + (s + 0.5) / 3 + R.uniform(-0.04, 0.04)
                    z0 = self.gz(u, v)
                    H = R.uniform(0.85, 1.0)
                    top = np.array([u + R.normal(0, 0.02), v + R.normal(0, 0.02), z0 + H])
                    V.line((u, v, z0), top, 0.013, 0.005, C["cotton_stem"], C["cotton_stem"] * 1.15, seed=50)
                    for k in range(8):                    # side branches, longer low down: a cone
                        t = 0.25 + 0.7 * k / 8
                        p = np.array([u, v, z0]) + (top - np.array([u, v, z0])) * t
                        ang = R.uniform(0, 2 * np.pi)
                        L = 0.22 * (1.1 - t)
                        e = p + np.array([np.cos(ang) * L, np.sin(ang) * L, 0.08 + 0.05 * (1 - t)])
                        V.line(p, e, 0.006, 0.003, C["cotton_stem"], C["cotton_stem"], bend=(0, 0, 0.02), seed=51)
                        # a few leaves (some reddening) and bolls
                        if R.uniform() < 0.9:
                            lc = C["cotton_leaf"] if R.uniform() < 0.7 else C["cotton_leaf_red"]
                            V.blob(p + (e - p) * 0.6 + np.array([0, 0, 0.02]), (0.045, 0.045, 0.02), lc, lc * 0.7,
                                   shell=0.5, dens=0.7, seed=52 + k)
                        for b in range(R.integers(1, 3)):
                            bp = p + (e - p) * R.uniform(0.6, 1.0) + np.array([0, 0, 0.03])
                            V.dab([bp - np.array([0, 0, 0.02])], 0.016, C["bract"], seed=53)
                            V.blob(bp, (0.04, 0.04, 0.035), C["boll"], C["boll_dk"], shell=0.4, dens=0.8, seed=54 + b, jit=0.04)
                    V.blob(top + np.array([0, 0, 0.03]), (0.04, 0.04, 0.035), C["boll"], C["boll_dk"], seed=55, jit=0.04)

    # --- orchard trees -----------------------------------------------------------------------------------------------
    def _trees(self, V, kind):
        pu, pv = self.spec["per_u"], self.spec["per_v"]
        for a in range(self.cu):
            for b in range(self.cv):
                if a % pu != pu // 2 or b % pv != pv // 2:
                    continue
                R = self.rng(7, a // pu, b // pv, len(kind))
                x, y = a + 0.5, b + 0.5
                z0 = self.gz(x, y)
                if kind == "apple":
                    trunk_h, crown_r, crown_h, limbs = 0.75, 1.05, 1.55, 5
                    leaf, leaf_dk, leaf_lt = C["apple_leaf"], C["apple_leaf_dk"], C["apple_leaf_lt"]
                elif kind == "peach":
                    trunk_h, crown_r, crown_h, limbs = 0.55, 1.0, 1.25, 4
                    leaf, leaf_dk, leaf_lt = C["peach_leaf"], C["peach_leaf_dk"], C["peach_leaf"] * 1.18
                else:
                    trunk_h, crown_r, crown_h, limbs = 0.4, 0.95, 1.75, 6
                    leaf, leaf_dk, leaf_lt = C["mul_leaf"], C["mul_leaf_dk"], C["mul_leaf_lt"]
                # mulch ring
                V.blob((x, y, z0 - 0.02), (0.55, 0.55, 0.04), C["straw_mulch"] * 0.8, C["soil_dk"], shell=0.4,
                       dens=0.6, seed=60)
                base = np.array([x, y, z0 - 0.03])
                fork = base + np.array([R.normal(0, 0.04), R.normal(0, 0.04), trunk_h])
                V.line(base, fork, 0.085, 0.065, C["bark_dk"], C["bark"], bend=(0.02, -0.02, 0), seed=61, jit=0.12)
                V.dab([base + np.array([0, 0, 0.03])], 0.11, C["bark_dk"], seed=62)          # root flare
                tips = []
                for k in range(limbs):
                    ang = 2 * np.pi * k / limbs + R.uniform(-0.3, 0.3)
                    spread = crown_r * (0.75 if kind != "peach" else 0.9)
                    rise = crown_h * (0.55 if kind != "peach" else 0.6)
                    tip = fork + np.array([np.cos(ang) * spread, np.sin(ang) * spread, rise * R.uniform(0.8, 1.05)])
                    V.line(fork, tip, 0.05, 0.02, C["bark"], C["bark"] * 1.1,
                           bend=(0, 0, 0.12 if kind != "peach" else -0.05), seed=63, jit=0.12)
                    tips.append(tip)
                    for t2 in range(2):        # twigs
                        tw = fork + (tip - fork) * R.uniform(0.5, 0.9)
                        te = tw + np.array([*R.normal(0, 0.18, 2), R.uniform(0.1, 0.25)])
                        V.line(tw, te, 0.02, 0.008, C["bark"], C["bark"], seed=64)
                        tips.append(te)
                # canopy clumps round the limb ends and over the top (an open vase for peach)
                ctr = fork + np.array([0, 0, crown_h * 0.55])
                n_cl = 48 if kind != "peach" else 36
                clumps = []
                for k in range(n_cl):
                    if k < len(tips):
                        c = tips[k] + np.array([0, 0, 0.08])
                    else:
                        d = R.normal(0, 1, 3)
                        d[2] = abs(d[2]) * 0.8
                        d = d / (np.linalg.norm(d) + 1e-6)
                        c = ctr + d * np.array([crown_r * 0.75, crown_r * 0.75, crown_h * 0.42])
                        if kind == "peach" and np.hypot(c[0] - x, c[1] - y) < 0.35:
                            continue
                    r = R.uniform(0.2, 0.31) * (0.85 if kind == "peach" else 1.0)
                    V.blob(c, (r, r, r * 0.8), leaf_lt, leaf_dk, shell=0.6, dens=0.42, seed=70 + k, jit=0.16)
                    clumps.append((c, r))
                # fruit on the clumps' outer faces
                n_fr = {"apple": 80, "peach": 60, "mulberry": 200}[kind]
                for k in range(n_fr):
                    c, r = clumps[R.integers(len(clumps))]
                    d = R.normal(0, 1, 3)
                    d[2] = -abs(d[2]) * 0.3 + 0.2 * R.normal()
                    d = d / (np.linalg.norm(d) + 1e-6)
                    fp = c + d * np.array([r, r, r * 0.8]) * 1.0
                    if kind == "apple":
                        col = C["apple"] if R.uniform() < 0.8 else C["apple_yel"]
                        V.blob(fp, (0.052, 0.052, 0.046), col, C["apple_dk"], seed=80, jit=0.05)
                        V.dab([fp + np.array([-0.012, -0.012, 0.025])], 0.012, C["apple_hi"], seed=81, jit=0.03)
                    elif kind == "peach":
                        V.blob(fp, (0.054, 0.054, 0.05), C["peach"], C["peach_dk"], seed=82, jit=0.05)
                        V.dab([fp + np.array([-0.014, -0.014, 0.024])], 0.014, C["peach_hi"], seed=83, jit=0.03)
                    else:
                        col = C["mulberry"] if R.uniform() < 0.7 else C["mulberry_red"]
                        V.blob(fp, (0.017, 0.017, 0.03), col, col * 0.7, seed=84, jit=0.05)
                # a few windfalls
                if kind != "mulberry":
                    for k in range(5):
                        ang = R.uniform(0, 2 * np.pi)
                        rr = R.uniform(0.3, 0.8)
                        fp = np.array([x + np.cos(ang) * rr, y + np.sin(ang) * rr, 0])
                        fp[2] = self.gz(fp[0], fp[1]) + 0.03
                        col = C["apple"] if kind == "apple" else C["peach"]
                        V.blob(fp, (0.045, 0.045, 0.038), col, col * 0.6, seed=85, jit=0.05)

    def _apple(self, V):
        self._trees(V, "apple")

    def _peach(self, V):
        self._trees(V, "peach")

    def _mulberry(self, V):
        self._trees(V, "mulberry")

    # --- hops: poles every 3 cells along the row, a top wire, two strings a plant ------------------------------------
    def _hops(self, V):
        H = 3.2
        for j, v in enumerate(self.row_centres()):
            # poles at cell starts a = 0, 3, 6 ... and at the plot's end
            poles = [a for a in range(0, self.cu + 1, 3)]
            for a in poles:
                R = self.rng(8, a % 3, j)
                z0 = self.gz(a, v)
                V.line((a, v, z0 - 0.05), (a + R.normal(0, 0.01), v, z0 + H), 0.04, 0.032, C["pole_dk"], C["pole"],
                       seed=90, jit=0.12)
            # top wire with a slight sag between poles
            for a0, a1 in zip(poles[:-1], poles[1:]):
                V.line((a0, v, H - 0.02), (a1, v, H - 0.02), 0, 0, C["wire"], C["wire"], bend=(0, 0, -0.05), n=24,
                       jit=0.02, seed=91)
            for a in range(self.cu):
                R = self.rng(9, a % 3, j)
                u = a + 0.5
                z0 = self.gz(u, v)
                for side in (-1, 1):                      # two strings to the wire in a V
                    top = np.array([u + side * 0.22, v + side * 0.06, H - 0.06])
                    bot = np.array([u, v, z0])
                    V.line(bot, top, 0, 0, C["string"], C["string"], n=6, jit=0.04, seed=92)
                    # the bine twining up the string
                    pts = []
                    for k in range(60):
                        t = k / 59
                        ang = t * 26 + side
                        p = bot + (top - bot) * t * 0.97
                        pts.append(p + np.array([np.cos(ang) * 0.022, np.sin(ang) * 0.022, 0]))
                    V.path(np.array(pts), 0.008, 0.005, C["hop_leaf_dk"], C["hop_leaf"], seed=93)
                    # leaves and cone clusters, fuller up high
                    for k in range(26):
                        t = 0.08 + 0.9 * (k / 26) ** 0.8
                        p = bot + (top - bot) * t
                        d = R.normal(0, 1, 2)
                        d = d / (np.linalg.norm(d) + 1e-6)
                        lr = 0.085 + 0.05 * t
                        V.blob(p + np.array([d[0] * 0.05, d[1] * 0.05, 0]), (lr, lr, lr * 0.75), C["hop_leaf_lt"],
                               C["hop_leaf_dk"], shell=0.6, dens=0.5, seed=94 + k, jit=0.12)
                        if t > 0.35 and R.uniform() < 0.75:
                            for f in range(R.integers(2, 5)):
                                cp = p + np.array([d[0] * 0.14 + R.normal(0, 0.03), d[1] * 0.14 + R.normal(0, 0.03),
                                                   -0.05 - 0.035 * f])
                                V.blob(cp, (0.025, 0.025, 0.04), C["hop_cone"], C["hop_cone_dk"], seed=95, jit=0.06)

    # --- grapes: posts every 2 cells, three wires, a trunk and cordons, a leafy curtain, bunches below -------------
    def _grapes(self, V):
        wires = (0.75, 1.1, 1.45)
        for j, v in enumerate(self.row_centres()):
            posts = list(range(0, self.cu + 1, 2))
            for a in posts:
                z0 = self.gz(a, v)
                V.line((a, v, z0 - 0.05), (a, v, z0 + 1.6), 0.03, 0.028, C["post_dk"], C["post"], seed=100, jit=0.12)
            for wz in wires:
                V.line((posts[0], v, wz), (posts[-1], v, wz), 0, 0, C["wire"], C["wire"], bend=(0, 0, -0.01), n=40,
                       jit=0.02, seed=101)
            for a in range(self.cu):
                R = self.rng(10, a % 2, j)
                u = a + 0.5
                z0 = self.gz(u, v)
                # gnarled trunk to the low wire, then cordons both ways along it
                V.line((u, v, z0 - 0.03), (u + 0.02, v, wires[0]), 0.045, 0.03, C["vine_dk"], C["vine"],
                       bend=(0.04, 0.03, 0), seed=102, jit=0.12)
                for side in (-1, 1):
                    V.line((u, v, wires[0]), (u + side * 0.5, v, wires[0] + 0.01), 0.026, 0.016, C["vine"],
                           C["vine"], bend=(0, 0, 0.02), seed=103)
                # the curtain: leaf clumps from the cordon to above the top wire
                for k in range(44):
                    uu = u + R.uniform(-0.5, 0.5)
                    zz = R.uniform(wires[0] + 0.05, wires[2] + 0.2)
                    vv = v + R.normal(0, 0.05)
                    V.blob((uu, vv, zz), (0.1, 0.075, 0.085), C["grape_leaf_lt"], C["grape_leaf_dk"], shell=0.6,
                           dens=0.45, seed=104 + k, jit=0.13)
                # bunches hanging below the cordon, out of the leaves
                for k in range(4):
                    uu = u + R.uniform(-0.42, 0.42)
                    side = R.choice([-1, 1])
                    top = np.array([uu, v + side * 0.07, wires[0] - 0.03])
                    V.line(top + np.array([0, 0, 0.06]), top, 0.004, 0.003, C["vine"], C["vine"], n=3, seed=105)
                    nb = 26
                    for b in range(nb):
                        t = b / nb
                        rr = 0.05 * (1 - t) + 0.012
                        ang = R.uniform(0, 2 * np.pi)
                        bp = top + np.array([np.cos(ang) * rr * R.uniform(0.3, 1), side * 0.02 + np.sin(ang) * rr * R.uniform(0.3, 1),
                                             -0.2 * t])
                        V.blob(bp, (0.017, 0.017, 0.017), C["grape_hi"], C["grape"], seed=106 + b, jit=0.06)
                        V.dab([bp + np.array([-0.006, -0.006, 0.01])], 0.0, C["grape_bloom"], jit=0, seed=107)


def patch(crop, cu, cv, stage="ripe", seed=1, margin=0.0):
    """The Vox of a crop planted over cu x cv cells (cells [0, cu) x [0, cv)), with `margin` of bare edge."""
    p = Plot(crop, cu, cv, stage, seed)
    top = {"hops": 3.4, "apple": 2.9, "peach": 2.5, "mulberry": 2.7, "jute": 2.0, "grapes": 1.9, "tomatoes": 1.45,
           "cotton": 1.15, "wheat": 1.15, "barley": 1.0, "flax": 0.95, "potatoes": 0.6, "field": 0.2}[crop]
    V = Vox(-margin, cu + margin, -margin, cv + margin, -0.09, top)
    p.draw(V)
    return V, p
