"""Swamp flora (trees + plants): voxel models at 1/84u (VOX_SIZE 0.012, like swamp_enemies), A 2.0.

Tier 1 = ONE still per model (SE, standing, samples 8-16, ss=1, KIT_ART_SCALE=2) + a 1:1 montage with
the hero, the current swamp trees (terrain.png slots) and a downsized reference strip.

    A:/Tools/blender/blender.exe -b --python tools/blender/swamp_flora.py -- [--only=a,b] [--samples=12] [--montage | --montage-only]

Output: build/mockups/swamp_flora/<name>_se.png (+ <name>_glow.png for glowing plants) and montage.png.

Model coordinates: 1 unit = 1 voxel, origin on the ground in the middle of the grid, +z up.
Everything is built by stamping into numpy arrays (strokes = tapered tubes, blobs = noisy ellipsoids);
one mesh of culled quads per material comes from hero_v6.render_engine.build_blender_mesh.
"""
from __future__ import annotations

import math
import os
import sys
import time

os.environ.setdefault("KIT_ART_SCALE", "2")

_THIS = os.path.dirname(os.path.abspath(__file__))
if _THIS not in sys.path:
    sys.path.insert(0, _THIS)
_REPO = os.path.dirname(os.path.dirname(_THIS))
OUT_DIR = os.path.join(_REPO, "build", "mockups", "swamp_flora")

import numpy as np

VOX_SIZE = 0.012  # same as swamp_enemies.swamp_common.VOX_SIZE (hero = 138 voxels)
MAT_CLOTH, MAT_EMISSIVE = 4, 8  # hero_v6 material ids (rough matte / emissive)
HERO_VOX = 138


# ---------------------------------------------------------------------------------------
# colour + noise helpers
# ---------------------------------------------------------------------------------------
def _lin(h):
    h = h.lstrip("#")
    c = np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def P(*hexes):
    return np.stack([_lin(h) for h in hexes])


def pick(pal, v):
    """Palette entry for scalar array v in [0, 1] (stepped, so it reads as voxel art)."""
    k = len(pal)
    return pal[np.clip((np.asarray(v) * k).astype(np.int32), 0, k - 1)]


BARK = P("#2e2118", "#443122", "#5a4430", "#71583f", "#876c4e")  # plain warm brown (low saturation: orange reads rust in the cool in-game light)
TWIG = P("#5e4733", "#725a42", "#876f55", "#9c846a")  # plain brown twigs
BARK_WARM = P("#33241a", "#4a3626", "#614833", "#79604a", "#907657")  # lighter thin twig tips
BARK_GREY = P("#3b342c", "#51483c", "#6a5e4e", "#85796a", "#9d917f")  # weathered / dead wood
MOSS_G = P("#35501d", "#4b6d26", "#628a2d", "#7ba538")
CLUMP = P("#34441b", "#465a21", "#5a7229", "#728a32", "#8a9f40")
HANG = P("#5c7344", "#6e8754", "#829a66", "#96ad7b", "#a9bf90")  # pale sage-green (darker than before: it read near-white in game)
LIVELY = P("#2f7a22", "#46a02c", "#62c23a", "#85dc4a", "#a8ee62")  # bright healthy leaf green
LIVELY_DEEP = P("#1f5f1c", "#2f7f26", "#46a02f", "#62bf3e")
LIME = P("#6a9c1c", "#8ac226", "#aedd36", "#cdf050", "#e2fa7a")
STEM = P("#35501d", "#4a6d27", "#628a2f", "#7ba63b")
STEM_DRY = P("#5f6b2d", "#8a8a3d", "#a89a4e")
CATTAIL = P("#2a160e", "#3c2214", "#4d2d1a")
SHROOM_PALE = P("#cfc29b", "#e2d7b4", "#efe6ca")
SHROOM_RED = P("#6b2a1a", "#8a3a22", "#a64e2e")
CAP_TEAL = P("#123f48", "#1a5964", "#237482")
GLOW_CYAN = P("#58e8f0", "#8ff4f8", "#d2ffff")
STEM_PALE_TEAL = P("#5d7a76", "#7f9c95", "#a2bab0")
FLOWER = P("#4f2480", "#6b34a4", "#8c4fc8", "#b07de6")
DARKHOLE = P("#140d08", "#1d130b", "#2a1c10")


_NOISE_CACHE = {}


def noise3(p, scale, seed=0):
    """Smooth value noise in [0,1] for (n,3) float positions; scale is a float or a 3-vector."""
    seed = int(seed) & 0xFFFF
    L = _NOISE_CACHE.get(seed)
    if L is None:
        L = np.random.RandomState(seed * 7919 + 13).rand(32, 32, 32).astype(np.float32)
        _NOISE_CACHE[seed] = L
    q = np.asarray(p, dtype=np.float32) / np.asarray(scale, dtype=np.float32)
    i0 = np.floor(q).astype(np.int32)
    f = q - i0
    f = f * f * (3 - 2 * f)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * L[(i0[:, 0] + dx) & 31, (i0[:, 1] + dy) & 31, (i0[:, 2] + dz) & 31]
    return out


def fbm(p, scale, seed=0):
    return 0.65 * noise3(p, scale, seed) + 0.35 * noise3(p, np.asarray(scale) * 0.45, seed + 1)


# ---------------------------------------------------------------------------------------
# the voxel grid
# ---------------------------------------------------------------------------------------
_BALLS = {}


def _ball(r):
    key = round(r * 4) / 4
    o = _BALLS.get(key)
    if o is None:
        n = int(math.ceil(key + 0.5))
        g = np.arange(-n, n + 1)
        X, Y, Z = np.meshgrid(g, g, g, indexing="ij")
        m = X * X + Y * Y + Z * Z <= (key + 0.3) ** 2 if key >= 0.9 else (X == 0) & (Y == 0) & (Z == 0)
        o = np.stack([X[m], Y[m], Z[m]], axis=1).astype(np.int32)
        _BALLS[key] = o
    return o


class Grid:
    """Voxels around the origin: x,y in [-n/2, n/2), z in [0, nz). Quacks like VoxelCanvas for build_blender_mesh."""

    def __init__(self, nx, ny, nz, S=1.0):
        self.S = S
        nx, ny, nz = int(nx * S), int(ny * S), int(nz * S)
        self.nx, self.ny, self.nz = nx, ny, nz
        self.occ = np.zeros((nx, ny, nz), dtype=bool)
        self.rgb = np.zeros((nx, ny, nz, 3), dtype=np.float16)
        self.mat = np.zeros((nx, ny, nz), dtype=np.uint8)
        self.x0 = -(nx - 1) * 0.5
        self.y0 = -(ny - 1) * 0.5
        self.z0 = 0.5
        self.rng = np.random.RandomState(1)

    origin = property(lambda s: (s.x0, s.y0, s.z0))

    def despeckle(self):
        o = self.occ
        pd = np.pad(o, 1)
        nb = (pd[:-2, 1:-1, 1:-1].astype(np.uint8) + pd[2:, 1:-1, 1:-1] + pd[1:-1, :-2, 1:-1] + pd[1:-1, 2:, 1:-1] + pd[1:-1, 1:-1, :-2] + pd[1:-1, 1:-1, 2:])
        o &= ~(o & (nb == 0))

    def height_voxels(self):
        z = np.where(self.occ.any(axis=(0, 1)))[0]
        if len(z) == 0:
            return 0, 0, -1
        return int(z[-1] - z[0] + 1), int(z[0]), int(z[-1])

    def count(self):
        return int(self.occ.sum())

    # -- raw stamping of integer cell indices (model coords: cell i covers x in [i-nx/2, i-nx/2+1)) --
    def _put(self, ijk, col, mat):
        i = ijk[:, 0] + self.nx // 2
        j = ijk[:, 1] + self.ny // 2
        k = ijk[:, 2]
        ok = (i >= 0) & (i < self.nx) & (j >= 0) & (j < self.ny) & (k >= 0) & (k < self.nz)
        i, j, k = i[ok], j[ok], k[ok]
        self.occ[i, j, k] = True
        self.rgb[i, j, k] = col[ok]
        self.mat[i, j, k] = mat

    def carve_idx(self, ijk):
        i = ijk[:, 0] + self.nx // 2
        j = ijk[:, 1] + self.ny // 2
        k = ijk[:, 2]
        ok = (i >= 0) & (i < self.nx) & (j >= 0) & (j < self.ny) & (k >= 0) & (k < self.nz)
        self.occ[i[ok], j[ok], k[ok]] = False
        self.mat[i[ok], j[ok], k[ok]] = 0

    def stroke(self, pts, radii, colfn, mat=MAT_CLOTH, smooth=True):
        """Tapered tube through control points (model coords) with a radius per point.
        colfn(pos (n,3) cell centres, t (n,) 0..1 along the stroke) -> (n,3) linear colours."""
        pts = np.asarray(pts, dtype=np.float32) * self.S
        radii = np.asarray(radii, dtype=np.float32) * self.S
        if len(pts) == 1:
            pts = np.vstack([pts, pts + 0.01])
            radii = np.array([radii[0], radii[0]], dtype=np.float32)
        if smooth and len(pts) >= 3:
            pts, radii = _catmull(pts, radii, 0.6)
        else:
            pts, radii = _densify(pts, radii, 0.6)
        n = len(pts)
        t = np.linspace(0, 1, n, dtype=np.float32)
        keep_every = np.maximum(1, (radii * 0.28 / 0.6).astype(np.int32))
        sel = (np.arange(n) % keep_every == 0) | (np.arange(n) == n - 1)
        pts, radii, t = pts[sel], radii[sel], t[sel]
        rq = np.round(np.maximum(radii, 0.5) * 4) / 4
        for rv in np.unique(rq):
            m = rq == rv
            off = _ball(float(rv))
            cen = np.floor(pts[m]).astype(np.int32)
            tt = t[m]
            chunk = max(1, 1_500_000 // len(off))
            for s in range(0, len(cen), chunk):
                c = cen[s:s + chunk]
                ijk = (c[:, None, :] + off[None, :, :]).reshape(-1, 3)
                tr = np.repeat(tt[s:s + chunk], len(off))
                col = colfn(ijk.astype(np.float32) + 0.5, tr)
                self._put(ijk, col, mat)

    def blob(self, c, r, colfn, amp=0.2, seed=0, mat=MAT_CLOTH, nscale=9.0, flat_bottom=None, only_above=None):
        """Noisy ellipsoid centred at c with radii r. colfn(pos, rel (n,3) -1..1 inside the ellipsoid)."""
        cx, cy, cz = (np.asarray(c, dtype=np.float32) * self.S).tolist()
        rx, ry, rz = (np.asarray(r, dtype=np.float32) * self.S).tolist()
        pad = 1.0 + amp
        x0, x1 = int(math.floor(cx - rx * pad)), int(math.ceil(cx + rx * pad))
        y0, y1 = int(math.floor(cy - ry * pad)), int(math.ceil(cy + ry * pad))
        z0, z1 = int(math.floor(cz - rz * pad)), int(math.ceil(cz + rz * pad))
        z0 = max(z0, 0)
        if flat_bottom is not None:
            z0 = max(z0, int(flat_bottom))
        if only_above is not None:
            z0 = max(z0, int(only_above))
        X, Y, Z = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1), np.arange(z0, z1 + 1), indexing="ij")
        pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1).astype(np.float32) + 0.5
        rel = (pos - np.array([cx, cy, cz], dtype=np.float32)) / np.array([rx, ry, rz], dtype=np.float32)
        d = np.sqrt((rel ** 2).sum(axis=1))
        d = d + amp * (noise3(pos, nscale, seed) - 0.5) * 2.0
        m = d < 1.0
        if not m.any():
            return
        ijk = np.stack([X.ravel()[m], Y.ravel()[m], Z.ravel()[m]], axis=1).astype(np.int32)
        self._put(ijk, colfn(pos[m], rel[m]), mat)

    def carve_ball(self, c, r):
        off = _ball(r * self.S)
        self.carve_idx(np.floor(np.asarray(c, dtype=np.float32) * self.S).astype(np.int32)[None, :] + off)

    def carve_cylinder(self, cx, cy, z0, z1, r, jag=0.0, seed=0):
        """Carve a vertical hole (model coords); jag roughens the wall."""
        cx, cy, z0, z1, r, jag = (v * self.S for v in (cx, cy, z0, z1, r, jag))
        X, Y, Z = np.meshgrid(np.arange(int(cx - r - 3), int(cx + r + 4)), np.arange(int(cy - r - 3), int(cy + r + 4)),
                              np.arange(int(z0), int(z1) + 1), indexing="ij")
        pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1).astype(np.float32) + 0.5
        d = np.hypot(pos[:, 0] - cx, pos[:, 1] - cy) + jag * (noise3(pos, 5.0, seed) - 0.5) * 2
        m = d < r
        self.carve_idx(np.stack([X.ravel()[m], Y.ravel()[m], Z.ravel()[m]], axis=1).astype(np.int32))

    def recolor(self, mask_fn, colfn):
        """Recolour existing voxels where mask_fn(pos) is true (positions of all occupied voxels)."""
        ii, jj, kk = np.nonzero(self.occ)
        pos = np.stack([ii - self.nx // 2, jj - self.ny // 2, kk], axis=1).astype(np.float32) + 0.5
        m = mask_fn(pos)
        self.rgb[ii[m], jj[m], kk[m]] = colfn(pos[m])

    def surface_up(self, pos_fn_thr=None):
        pass


def _densify(pts, radii, step):
    out, ro = [], []
    for a in range(len(pts) - 1):
        n = max(1, int(math.ceil(np.linalg.norm(pts[a + 1] - pts[a]) / step)))
        f = np.linspace(0, 1, n, endpoint=False, dtype=np.float32)[:, None]
        out.append(pts[a] * (1 - f) + pts[a + 1] * f)
        ro.append(radii[a] * (1 - f[:, 0]) + radii[a + 1] * f[:, 0])
    out.append(pts[-1:])
    ro.append(radii[-1:])
    return np.concatenate(out), np.concatenate(ro)


def _catmull(pts, radii, step):
    p = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    r = np.concatenate([[radii[0]], radii, [radii[-1]]])
    out, ro = [], []
    for a in range(1, len(p) - 2):
        n = max(2, int(math.ceil(np.linalg.norm(p[a + 1] - p[a]) / step)))
        u = np.linspace(0, 1, n, endpoint=False, dtype=np.float32)[:, None]
        p0, p1, p2, p3 = p[a - 1], p[a], p[a + 1], p[a + 2]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
        ro.append(r[a] * (1 - u[:, 0]) + r[a + 1] * u[:, 0])
    out.append(p[-2:-1])
    ro.append(r[-2:-1])
    return np.concatenate(out).astype(np.float32), np.concatenate(ro).astype(np.float32)


# ---------------------------------------------------------------------------------------
# colour functions
# ---------------------------------------------------------------------------------------
def bark_fn(seed, height, moss=0.35, grey=False, warm=False):
    pal = BARK_GREY if grey else (BARK_WARM if warm else BARK)

    def f(pos, t=None):
        streak = noise3(pos, (2.0, 2.0, 34.0), seed)
        fine = noise3(pos, 2.2, seed + 3)
        v = 0.55 * streak + 0.45 * fine
        col = pick(pal, v)
        if moss > 0:
            m = fbm(pos, 20.0, seed + 5) - (pos[:, 2] / max(height, 1)) * 0.3 - (1 - moss) * 0.5 + 0.1 - 0.25 * (np.hypot(pos[:, 0], pos[:, 1]) > 55)
            mv = noise3(pos, 2.4, seed + 9)
            mc = pick(MOSS_G, 0.2 + 0.8 * mv)
            col = np.where((m > 0.42)[:, None], mc, col)
        return col
    return f


def clump_fn(seed, top_boost=0.25):
    def f(pos, rel=None):
        n = fbm(pos, 7.0, seed)
        if rel is not None:
            n = n * 0.7 + (rel[:, 2] * 0.5 + 0.5) * top_boost + (-rel[:, 0] * 0.08 + rel[:, 1] * 0.06)
        else:
            n = n * 0.8 + 0.1
        return pick(CLUMP, n)
    return f


def stem_fn(seed, dry=0.0, pal=STEM):
    def f(pos, t=None):
        n = noise3(pos, 3.0, seed)
        col = pick(pal, 0.25 + 0.75 * (t if t is not None else 0.5) * 0.7 + 0.3 * n)
        if dry > 0:
            col = np.where((n + 0.5 * (t if t is not None else 0) > 1.0 - dry)[:, None], pick(STEM_DRY, n), col)
        return col
    return f


def solid(pal, seed=0, scale=2.5):
    def f(pos, t=None):
        return pick(pal, noise3(pos, scale, seed))
    return f


def hang_fn(seed):
    def f(pos, t=None):
        n = noise3(pos, (3.0, 3.0, 9.0), seed)
        tt = t if t is not None else 0.5
        return pick(HANG, 0.15 + 0.55 * n + 0.3 * tt)
    return f


# ---------------------------------------------------------------------------------------
# building blocks
# ---------------------------------------------------------------------------------------
def v3(*a):
    return np.array(a, dtype=np.float32)


def add_roots(g, rng, n, zat, trunk_r, reach, thick, col, arch=1.0, forks=True, jitter=0.35, base_ang=0.0):
    """Stilt roots: arch out of the trunk at height zat, come down to the ground `reach` away."""
    for a in range(n):
        ang = base_ang + (a + rng.uniform(-jitter, jitter)) / n * 2 * math.pi
        d = v3(math.cos(ang), math.sin(ang), 0)
        reach_a = reach * rng.uniform(0.7, 1.15)
        z0 = zat * rng.uniform(0.7, 1.15)
        p0 = d * trunk_r * 0.5 + v3(0, 0, z0)
        p1 = d * (trunk_r + reach_a * 0.35) + v3(0, 0, z0 * 0.95 + 8 * arch)
        p2 = d * (trunk_r + reach_a * 0.75) + v3(0, 0, z0 * 0.42)
        p3 = d * (trunk_r + reach_a) + v3(rng.uniform(-3, 3), rng.uniform(-3, 3), 0)
        g.stroke([p0, p1, p2, p3], [thick, thick * 0.78, thick * 0.55, max(1.4, thick * 0.3)], col)
        if forks and rng.rand() < 0.6:  # a thin side root that also reaches the ground
            side = ang + rng.choice([-1, 1]) * 0.35
            ds = v3(math.cos(side), math.sin(side), 0)
            q0 = p1 * 0.82 + d * 0
            q1 = ds * (trunk_r + reach_a * 0.7) + v3(0, 0, z0 * 0.5)
            q2 = ds * (trunk_r + reach_a * 1.0) + v3(0, 0, 0)
            g.stroke([q0, q1, q2], [thick * 0.5, thick * 0.35, 1.2], col)


def low_roots(g, rng, n, trunk_r, reach, thick, col, jitter=0.3, base_ang=0.0):
    """Low buttress roots: knuckles that hug the ground close to the trunk and sink into it (no stilts)."""
    for a in range(n):
        ang = base_ang + (a + rng.uniform(-jitter, jitter)) / n * 2 * math.pi
        d = v3(math.cos(ang), math.sin(ang), 0)
        rch = reach * rng.uniform(0.7, 1.2)
        k = thick * rng.uniform(0.8, 1.15)
        side = v3(-d[1], d[0], 0) * rng.uniform(-4, 4)
        p0 = d * trunk_r * 0.6 + v3(0, 0, thick * 1.8)
        p1 = d * (trunk_r + rch * 0.35) + side + v3(0, 0, thick * 0.55)
        p2 = d * (trunk_r + rch * 0.7) + side * 1.5 + v3(0, 0, thick * 0.1)
        p3 = d * (trunk_r + rch) + side * 2 + v3(0, 0, -thick * 0.3)
        g.stroke([p0, p1, p2, p3], [k, k * 0.85, k * 0.65, max(1.6, k * 0.45)], col)


def flare(g, r0, r1, h, col):
    """Buttressed trunk foot: wide at the ground, narrowing quickly into the trunk."""
    g.stroke([v3(0, 0, 0), v3(0, 0, h * 0.4), v3(0, 0, h)], [r0, (r0 + r1) * 0.5 * 1.0, r1], col)


def moss_curtain(g, rng, c, rx, ry, z, n, lo, hi, seed, arc=(0, 2 * math.pi), width=(4, 8), floor=34):
    """Pale-sage moss slabs hanging under a pad rim: each slab is a row of vertical strands with ragged bottoms."""
    for a in range(n):
        ang = arc[0] + (arc[1] - arc[0]) * (a + rng.rand() * 0.8) / n
        rr = rng.uniform(0.35, 1.0)
        p = v3(c[0] + math.cos(ang) * rx * rr, c[1] + math.sin(ang) * ry * rr, z + rng.uniform(-1, 3))
        L = min(rng.uniform(lo, hi), p[2] - floor)
        if L < 8:
            continue
        tang = v3(-math.sin(ang), math.cos(ang), 0)
        w = v3(rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 2.5), 0)
        L *= rng.uniform(0.55, 1.0)  # each slab has its own length
        for q in range(rng.randint(width[0], width[1] + 1)):
            s0 = p + tang * (q * 2.3)
            ll = L * rng.uniform(0.45, 1.0) * (1.0 if rng.rand() > 0.15 else 0.4)
            k1 = v3(rng.uniform(-1.8, 1.8), rng.uniform(-1.8, 1.8), 0)  # slight kinks and sway
            k2 = v3(rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 2.5), 0)
            g.stroke([s0, s0 + k1 + v3(0, 0, -ll * 0.35), s0 + w * 0.5 + k2 + v3(0, 0, -ll * 0.7), s0 + w + v3(0, 0, -ll)],
                     [2.3, 1.9, 1.3, 0.6], hang_fn(seed + a * 7 + q))


def pad(g, rng, c, rx, ry, seed, layers=3):
    """Flat layered foliage pad (tree-sheet style): wide thin stepped layers, light top, dark underside."""
    for i in range(layers):
        sc = 1.0 - 0.2 * i
        cc = v3(c[0] + rng.uniform(-4, 4) * i, c[1] + rng.uniform(-4, 4) * i, c[2] + i * 5.0)

        def col(pos, rel=None, i=i):
            n = fbm(pos, 6.0, seed + i)
            return pick(CLUMP, 0.02 + 0.34 * n + 0.5 * i / max(1, layers - 1))
        g.blob(cc, (rx * sc, ry * sc, 3.4), col, amp=0.5, seed=seed + i, nscale=6.0)
    for _ in range(3):  # little lumps on the top layer break the outline
        o = v3(rng.uniform(-0.5, 0.5) * rx, rng.uniform(-0.5, 0.5) * ry, 0)
        g.blob(c + o + v3(0, 0, layers * 5.0 + 1), (rx * 0.22, ry * 0.22, 3.2), lambda pos, rel=None: pick(CLUMP, 0.65 + 0.3 * noise3(pos, 3.0, seed)), amp=0.4, seed=seed + 8)
    for _ in range(4):
        o = v3(rng.uniform(-1, 1) * rx, rng.uniform(-1, 1) * ry, 5)
        if (o[0] / rx) ** 2 + (o[1] / ry) ** 2 > 0.45:
            g.carve_ball(c + o, rng.uniform(2.5, 5.0))


def clump(g, rng, c, rx, ry, rz, seed, amp=0.28, holes=3):
    """A flat voxel foliage clump with a lumpy rim (and a few notches)."""
    g.blob(c, (rx, ry, rz), clump_fn(seed), amp=amp, seed=seed, nscale=7.0)
    for _ in range(2):  # extra lumps give the cauliflower rim
        o = v3(rng.uniform(-0.55, 0.55) * rx, rng.uniform(-0.55, 0.55) * ry, rng.uniform(0.0, 0.5) * rz)
        g.blob(c + o, (rx * 0.5, ry * 0.5, rz * 0.8), clump_fn(seed + 7), amp=amp, seed=seed + 4, nscale=5.0)
    for _ in range(holes):
        o = v3(rng.uniform(-0.9, 0.9) * rx, rng.uniform(-0.9, 0.9) * ry, rng.uniform(-0.7, 0.2) * rz)
        g.carve_ball(c + o, rng.uniform(2.0, 4.0))


def trunk(g, pts, radii, seed, height, moss=0.35, grey=False):
    g.stroke(pts, radii, bark_fn(seed, height, moss, grey))


# ---------------------------------------------------------------------------------------
# TREES
# ---------------------------------------------------------------------------------------
def cypress(variant=0):
    """Big, mostly dead cypress: flared buttressed trunk on low knuckle roots, gnarled bare limbs stepping down to
    1-voxel twig tips, a few sparse leaf tufts, sage moss hanging from the limbs."""
    rng = np.random.RandomState(100 + variant)
    H = (410, 470)[variant]
    S = 1.5
    g = Grid(340, 340, H + 40, S=S)
    seed = 20 + variant
    bark = bark_fn(seed, H, 0.08)
    twig = lambda pos, t=None: pick(TWIG, 0.15 + 0.6 * (t if t is not None else 0.5) + 0.25 * noise3(pos, 2.0, seed))
    sw = (1, -1)[variant]
    pts = [v3(0, 0, 4), v3(0, 0, 44), v3(2 * sw, 1, 90), v3(3 * sw, 2, H * 0.3), v3(-4 * sw, -3, H * 0.55), v3(2 * sw, 3, H * 0.78), v3(0, 0, H * 0.92)]
    rad = [34, 30, 26, 22, 19, 14, 8] if variant == 0 else [31, 27, 23, 20, 16, 12, 7]
    g.stroke(pts, rad, bark)
    flare(g, 46 if variant == 0 else 42, rad[1], 46, bark)
    low_roots(g, rng, 8, 34, 40, 11, bark, jitter=0.25, base_ang=0.3 * variant)
    tw = _twigs(g, rng, twig, seed)
    nb = 7 if variant == 0 else 6
    ends = []
    for b in range(nb):
        t = b / (nb - 1)
        z = H * (0.36 + 0.46 * t)
        ang = b * 2.39996 + variant * 1.1
        reach = (118 - 40 * t) if variant == 0 else (104 - 36 * t)
        d = v3(math.cos(ang), math.sin(ang), 0)
        p0 = d * 4 + v3(0, 0, z - 10)
        p1 = d * reach * 0.45 + v3(rng.uniform(-6, 6), rng.uniform(-6, 6), z + rng.uniform(-6, 14))  # gnarled kink
        p2 = d * reach * 0.8 + v3(rng.uniform(-8, 8), rng.uniform(-8, 8), z + 16 + rng.uniform(-8, 10))
        p3 = d * reach + v3(0, 0, z + 28 + rng.uniform(-12, 12))
        r0 = 13 - 4 * t
        g.stroke([p0, p1, p2, p3], [r0, r0 * 0.66, r0 * 0.42, 2.6], bark)
        tw(p3, p3 - p2 + v3(0, 0, 8), 3.0, 3, 62 - 14 * t)
        tw(p2, v3(math.cos(ang + 0.7), math.sin(ang + 0.7), 0.5), 2.8, 3, 52 - 10 * t)
        tw(p1, v3(math.cos(ang - 0.6), math.sin(ang - 0.6), 0.6), 2.6, 2, 40)
        ends.append((p0, p1, p2, p3))
    top = v3(0, 0, H * 0.92)
    for k in range(3):  # the leader forks into crooked dead tops
        ang = k * 2.1 + variant
        e = top + v3(math.cos(ang) * 30, math.sin(ang) * 30, 42 + 22 * k)
        g.stroke([top, (top + e) * 0.5 + v3(rng.uniform(-6, 6), rng.uniform(-6, 6), 4), e], [8, 5, 2.4], bark)
        tw(e, e - top, 3.0, 3, 56)
    # a few small leaf tufts on some limb ends (the rest is dead wood)
    for k in rng.choice(len(ends), 3, replace=False):
        e = ends[k][3]
        clump(g, rng, e + v3(0, 0, 3), rng.uniform(9, 14), rng.uniform(9, 14), 4.0, seed + 40 + int(k), holes=2)
    for k, (p0, p1, p2, p3) in enumerate(ends):  # sage moss hangs off the bare limbs
        for f in (0.45, 0.8, 1.0):
            if rng.rand() < 0.62:
                p = p0 * (1 - f) + p3 * f
                moss_curtain(g, rng, p, 5, 5, p[2] - 3, 2, H * 0.1, H * 0.34, seed + 30 + k, width=(2, 5))
    return g


def twisted(variant=0):
    """Half-bare twisted tree: corkscrew buttressed trunk, light-tipped forking twigs, long moss strands off the limbs."""
    rng = np.random.RandomState(200 + variant)
    H = (340, 390)[variant]
    g = Grid(320, 320, H + 60, S=1.5)
    seed = 40 + variant
    bark = bark_fn(seed, H, 0.3, warm=True)
    twig = lambda pos, t=None: pick(TWIG, 0.2 + 0.6 * (t if t is not None else 0.5) + 0.2 * noise3(pos, 2.0, seed))
    turns = (1.1, 1.6)[variant]
    n = 12
    pts, rad = [v3(0, 0, 12)], [34]
    for i in range(n):
        t = i / (n - 1)
        z = 30 + t * (H * 0.6 - 30)
        a = t * turns * 2 * math.pi + variant
        r = 13 * (1 - t) + 2
        pts.append(v3(math.cos(a) * r * 0.9, math.sin(a) * r * 0.9, z))
        rad.append(max(6.5, 30 * (1 - t) ** 1.5 + 8 * (1 - t) + 5))
    pts[0] = v3(0, 0, 4)
    g.stroke(pts, rad, bark)
    flare(g, 44, 30, 44, bark)
    low_roots(g, rng, 7, 31, 38, 10, bark, jitter=0.3, base_ang=variant)
    pts = pts[1:]
    crown = pts[-1].copy()
    tw = _twigs(g, rng, twig, seed)
    nl = 6
    ends = []
    for b in range(nl):
        ang = b * 2.4 + variant * 0.7
        z = H * (0.38 + 0.5 * b / (nl - 1))
        i = min(n - 1, max(0, int((z - 28) / (H * 0.6 - 28) * (n - 1))))
        base = pts[i] if z < H * 0.6 else crown
        up = rng.uniform(0.7, 1.4)
        end = base + v3(math.cos(ang) * (95 - 20 * b / nl), math.sin(ang) * (95 - 20 * b / nl), H * 0.17 * up + 14)
        mid = (base + end) * 0.5 + v3(rng.uniform(-8, 8), rng.uniform(-8, 8), 12)
        r0 = 10.5 - 5.5 * b / nl
        g.stroke([base, mid, end], [r0, r0 * 0.62, 3.0], bark)
        tw(end, end - mid, 2.8, 4, 44)
        tw(mid, v3(math.cos(ang + 0.6), math.sin(ang + 0.6), 0.6), 3.0, 3, 40)
        ends.append((base, mid, end))
    tw(crown, v3(0, 0, 1), 7, 4, 70)
    for k, (base, mid, end) in enumerate(ends):  # long moss strands hang straight off the limbs (no clumps)
        for f, w0 in ((0.55, (3, 6)), (1.0, (2, 4))):
            p = base * (1 - f) + end * f if f < 1 else end
            if rng.rand() < 0.5:
                moss_curtain(g, rng, p, 5, 5, p[2] - 3, 2, 40, 150, seed + 20 + k, width=w0)
    return g


def _twigs(g, rng, col, seed):
    """Returns a recursive twig grower tw(start, direction, radius, depth, length)."""
    def tw(p, d, r, depth, length):
        d = np.asarray(d, dtype=np.float32)
        d = d / (np.linalg.norm(d) + 1e-6)
        pts = [p]
        cur = p.copy()
        dd = d.copy()
        segs = 4
        for s in range(segs):
            dd = dd + v3(rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(-0.1, 0.35))
            dd = dd / (np.linalg.norm(dd) + 1e-6)
            cur = cur + dd * length / segs
            pts.append(cur.copy())
        rad = np.linspace(r, 0.5, len(pts))
        g.stroke(pts, rad, col)
        if depth > 0:
            for _ in range(3):
                k = rng.randint(1, len(pts))
                side = v3(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.0, 0.8))
                tw(pts[k], dd * 0.5 + side, max(0.55, r * 0.55), depth - 1, length * 0.62)
    return tw


def sapling(variant=0):
    """Thin stilt-root sapling: slender trunk, few spindly roots, a few small leaf clumps."""
    rng = np.random.RandomState(300 + variant)
    H = (215, 265)[variant]
    g = Grid(200, 200, H + 40, S=1.5)
    seed = 60 + variant
    bark = bark_fn(seed, H, 0.12)
    s = (1, -1)[variant]
    pts = [v3(0, 0, 2), v3(2 * s, 1, H * 0.35), v3(-3 * s, 0, H * 0.65), v3(1 * s, 2, H * 0.97)]
    g.stroke(pts, [5.2, 3.6, 2.8, 1.2], bark)
    flare(g, 11, 5.2, 16, bark)
    low_roots(g, rng, 5, 5, 16, 3.6, bark, base_ang=variant * 0.8)
    for b in range(3 + variant):
        t = 0.45 + 0.5 * b / (3 + variant)
        ang = b * 2.2 + variant
        z = H * t
        base = v3(rng.uniform(-2, 2), rng.uniform(-2, 2), z)
        end = base + v3(math.cos(ang) * 28, math.sin(ang) * 28, 12 + 8 * b)
        g.stroke([base, (base + end) * 0.5 + v3(0, 0, 5), end], [2.0, 1.6, 0.8], bark)
        pad(g, rng, end + v3(0, 0, 1), 22 + 3 * rng.rand(), 20, seed + b, layers=2)
    pad(g, rng, v3(0, 0, H * 0.99), 28, 26, seed + 20, layers=3)
    return g


def stump():
    """Hollow stump: wide flared base, ragged rim, hollow core, mossy patches, shooting leaf tuft."""
    rng = np.random.RandomState(400)
    H = 170
    g = Grid(220, 220, H + 50, S=1.2)
    seed = 80
    bark = bark_fn(seed, H, 0.55)
    g.stroke([v3(0, 0, 4), v3(1, 1, 70), v3(0, 0, H - 6)], [34, 29, 27], bark)
    g.blob(v3(0, 0, 22), (46, 44, 24), bark, amp=0.3, seed=seed, flat_bottom=0)
    low_roots(g, rng, 8, 36, 30, 10, bark, jitter=0.4)
    # ragged top: cut by a noisy plane
    S = g.S
    z70 = int(H * 0.7 * S)
    ii, jj, kk = np.nonzero(g.occ[:, :, z70:])
    pos = np.stack([ii - g.nx // 2, jj - g.ny // 2, kk + z70], axis=1).astype(np.float32) + 0.5
    lim = (H - 4) * S + (noise3(pos[:, [0, 1, 0]] * np.array([1, 1, 0]), 6.0, seed) - 0.5) * 38 * S + 8 * S * np.sin(np.arctan2(pos[:, 1], pos[:, 0]) * 3)
    cut = pos[:, 2] > lim
    g.carve_idx(np.stack([ii[cut] - g.nx // 2, jj[cut] - g.ny // 2, kk[cut] + z70], axis=1).astype(np.int32))
    g.carve_cylinder(0, 0, 38, H + 20, 17, jag=3.0, seed=seed)
    # inside of the hollow is dark
    g.recolor(lambda p: (np.hypot(p[:, 0], p[:, 1]) < 21.5 * S) & (p[:, 2] > 30 * S), lambda p: pick(DARKHOLE, noise3(p, 2.0, seed)))
    # moss cap on the rim + a leaf tuft
    g.blob(v3(14, -6, H - 18), (14, 12, 6), clump_fn(seed + 2), amp=0.3, seed=seed + 2)
    g.blob(v3(-20, 12, 62), (11, 9, 7), clump_fn(seed + 3), amp=0.3, seed=seed + 3)
    moss_curtain(g, rng, v3(-14, 0, H - 30), 14, 14, H - 30, 4, 14, 32, seed + 5, arc=(2.2, 4.2))
    return g


def snag():
    """Broken snag: weathered grey-brown trunk, splintered top, stubs, one slit, a few moss patches."""
    rng = np.random.RandomState(500)
    H = 285
    g = Grid(220, 220, H + 40, S=1.5)
    seed = 90
    bark = bark_fn(seed, H, 0.3, grey=True)
    g.stroke([v3(0, 0, 4), v3(3, 2, H * 0.35), v3(-2, 1, H * 0.7), v3(0, 0, H - 40)], [24, 18, 15, 12.5], bark)
    flare(g, 34, 24, 40, bark)
    low_roots(g, rng, 6, 24, 30, 8, bark, jitter=0.4)
    # splintered top: big leaning splinters of different heights around the break
    for s_ in range(11):
        ang = s_ / 11 * 2 * math.pi + rng.uniform(-0.2, 0.2)
        rr = rng.uniform(5, 13)
        base = v3(math.cos(ang) * rr, math.sin(ang) * rr, H - 70)
        top = base + v3(math.cos(ang) * rng.uniform(2, 10), math.sin(ang) * rng.uniform(2, 10), rng.uniform(35, 120))
        g.stroke([base, (base + top) * 0.5 + v3(rng.uniform(-3, 3), rng.uniform(-3, 3), 0), top], [rng.uniform(5.5, 8.0), 4.0, 0.7], bark)
    # broken branch stubs
    for (ang, z, L) in ((0.6, 150, 46), (3.4, 215, 34), (5.0, 95, 28)):
        d = v3(math.cos(ang), math.sin(ang), 0.45)
        b0 = v3(0, 0, z)
        g.stroke([b0, b0 + d * L * 0.5, b0 + d * L], [7, 5.5, 3.2], bark)
        g.stroke([b0 + d * L, b0 + d * (L + 12) + v3(0, 0, 6)], [3, 1.0], bark, smooth=False)
    # hollow slit + dark inside
    g.carve_cylinder(-6, -14, 90, 190, 4.5, jag=1.5, seed=seed)
    g.blob(v3(10, -8, 245), (9, 8, 5), clump_fn(seed + 3), amp=0.3, seed=seed + 3)
    moss_curtain(g, rng, v3(10, -8, 245), 8, 8, 243, 3, 10, 26, seed + 7)
    return g


def log():
    """Fallen mossy log: a long trunk on the ground, root ball with stilt roots at one end, mossy top."""
    rng = np.random.RandomState(600)
    g = Grid(380, 220, 150)
    seed = 100
    L = 118
    bark = bark_fn(seed, 60, 0.7)
    pts = [v3(-L, 4, 24), v3(-L * 0.4, -4, 25), v3(L * 0.35, 3, 23), v3(L * 0.95, -2, 22)]
    g.stroke(pts, [27, 25, 22, 19], bark)
    # broken end: ragged, with a darker cut face
    g.stroke([v3(L * 0.95, -2, 22), v3(L * 1.04, -3, 25)], [15, 6], solid(P("#8d7048", "#a2825a", "#7a5f3c"), seed), smooth=False)
    # root ball at the other end
    g.blob(v3(-L, 4, 30), (24, 30, 28), bark, amp=0.3, seed=seed)
    for a in range(7):
        ang = math.radians(150 + a * 11 + rng.uniform(-6, 6)) if a % 2 == 0 else math.radians(190 + a * 20)
        d = v3(math.cos(ang), math.sin(ang), 0)
        p0 = v3(-L, 4, 30) + d * 8
        g.stroke([p0, p0 + d * 34 + v3(0, 0, 26), p0 + d * 58 + v3(0, 0, 30 + rng.uniform(-8, 18))], [7.5, 5, 1.4], bark)
    # moss on top: lumps on the upper side + draped strands over the lower edge
    for _ in range(14):
        x = rng.uniform(-L * 0.8, L * 0.95)
        g.blob(v3(x, rng.uniform(-6, 6), 46 + rng.uniform(-1, 3)), (rng.uniform(10, 20), rng.uniform(8, 14), 5), clump_fn(seed + int(x) % 7), amp=0.35, seed=seed + int(x) % 5, only_above=34)
    for x in range(-110, 120, 22):
        a = rng.uniform(0, 1)
        p = v3(x, 19, 40)
        g.stroke([p, p + v3(1, 3, -14), p + v3(0, 5, -34 * (0.6 + a))], [2.0, 1.4, 0.5], hang_fn(seed + x))
    return g


# ---------------------------------------------------------------------------------------
# PLANTS
# ---------------------------------------------------------------------------------------
def _blade(g, rng, base, ang, h, bend, r0, col, tip_col=None):
    d = v3(math.cos(ang), math.sin(ang), 0)
    pts = [base, base + d * bend * 0.25 + v3(0, 0, h * 0.4), base + d * bend * 0.7 + v3(0, 0, h * 0.78), base + d * bend + v3(0, 0, h)]
    g.stroke(pts, [r0, r0 * 0.8, r0 * 0.55, 0.5], col)
    return pts[-1]


def cattails():
    rng = np.random.RandomState(700)
    g = Grid(110, 110, 150, S=1.5)
    for k in range(10):  # long strap leaves
        a = rng.uniform(0, 6.28)
        _blade(g, rng, v3(math.cos(a) * 5, math.sin(a) * 5, 0), a, rng.uniform(55, 92), rng.uniform(12, 30), 1.9, stem_fn(k))
    stems = []
    for k in range(7):  # flower stems with brown heads
        a = k * 0.9 + rng.uniform(-0.2, 0.2)
        h = rng.uniform(88, 128)
        base = v3(math.cos(a) * rng.uniform(2, 12), math.sin(a) * rng.uniform(2, 12), 0)
        d = v3(math.cos(a), math.sin(a), 0)
        top = base + d * rng.uniform(4, 12) + v3(0, 0, h)
        g.stroke([base, base + d * 3 + v3(0, 0, h * 0.5), top], [1.9, 1.6, 1.3], stem_fn(k + 20))
        hl = rng.uniform(15, 20)
        g.stroke([top - v3(0, 0, 3), top + v3(d[0] * 1.5, d[1] * 1.5, hl)], [3.3, 3.3], solid(CATTAIL, k, 1.8), smooth=False)
        g.stroke([top + v3(d[0] * 1.5, d[1] * 1.5, hl), top + v3(d[0] * 2, d[1] * 2, hl + 12)], [1.1, 0.5], stem_fn(k + 30), smooth=False)
        stems.append(top)
    return g


def reeds():
    rng = np.random.RandomState(710)
    g = Grid(110, 110, 120, S=1.5)
    for k in range(20):
        a = rng.uniform(0, 6.28)
        r = rng.uniform(1, 12)
        h = rng.uniform(42, 100) * (0.6 if k < 6 else 1.0)
        _blade(g, rng, v3(math.cos(a) * r, math.sin(a) * r, 0), a, h, rng.uniform(5, 26), rng.uniform(1.3, 1.9), stem_fn(k, dry=0.25))
    return g


def glow_reed():
    """Reed tuft where four blades carry a glowing cyan tip (the tips are emissive voxels)."""
    rng = np.random.RandomState(720)
    g = Grid(110, 110, 130, S=1.5)
    tips = []
    for k in range(18):
        a = rng.uniform(0, 6.28)
        r = rng.uniform(1, 10)
        h = rng.uniform(42, 100) * (0.6 if k < 5 else 1.0)
        top = _blade(g, rng, v3(math.cos(a) * r, math.sin(a) * r, 0), a, h, rng.uniform(5, 24), rng.uniform(1.3, 1.8), stem_fn(k + 50))
        if k in (7, 11, 14, 17):
            tips.append(top)
    for t in tips:  # soft glowing bulbs: a round pale core inside a larger cyan bulb
        g.blob(t + v3(0, 0, 3), (3.6, 3.6, 4.6), solid(GLOW_CYAN, 3, 1.5), amp=0.08, mat=MAT_EMISSIVE)
        g.blob(t + v3(0, 0, 3), (1.8, 1.8, 2.4), solid(P("#e8ffff"), 4, 1.5), amp=0.0, mat=MAT_EMISSIVE)
    return g


def fern():
    rng = np.random.RandomState(730)
    g = Grid(150, 150, 90, S=1.5)
    n = 11
    for k in range(n):
        a = k / n * 2 * math.pi + rng.uniform(-0.15, 0.15)
        d = v3(math.cos(a), math.sin(a), 0)
        L = rng.uniform(38, 58)
        up = rng.uniform(26, 44)
        pts = [d * 2 + v3(0, 0, 3), d * L * 0.35 + v3(0, 0, up), d * L * 0.75 + v3(0, 0, up * 0.8), d * L + v3(0, 0, up * 0.3)]
        g.stroke(pts, [1.8, 1.5, 1.1, 0.5], stem_fn(k + 60))
        side = v3(-d[1], d[0], 0)
        m = 9
        sp, _ = _catmull(np.array(pts, dtype=np.float32), np.array([1, 1, 1, 1], dtype=np.float32), 1.0)
        for q in range(m):
            p = sp[int((0.12 + 0.82 * q / m) * (len(sp) - 1))]
            ll = 15 * (1 - q / (m + 1)) + 3
            for sgn in (-1, 1):
                e = p + side * sgn * ll + d * 3 + v3(0, 0, -ll * 0.35)
                g.stroke([p, (p + e) * 0.5 + v3(0, 0, 2), e], [1.2, 1.0, 0.5], stem_fn(k * 20 + q))
    return g


def moss_mound():
    rng = np.random.RandomState(740)
    g = Grid(130, 130, 60, S=1.5)
    mc = lambda pos, rel=None: pick(MOSS_G, 0.15 + 0.85 * fbm(pos, 5.0, 3) * 0.8 + (0.0 if rel is None else rel[:, 2] * 0.3))
    g.blob(v3(0, 0, 8), (38, 33, 20), mc, amp=0.3, seed=7, flat_bottom=0)
    g.blob(v3(-12, 6, 12), (20, 18, 11), mc, amp=0.35, seed=8)
    g.blob(v3(14, -8, 10), (18, 15, 10), mc, amp=0.35, seed=9)
    for k in range(8):  # small mushrooms
        a = rng.uniform(0, 6.28)
        r = rng.uniform(4, 28)
        x, y = math.cos(a) * r, math.sin(a) * r * 0.85
        zt = 21 * max(0.0, 1 - (r / 40) ** 2) + 6
        h = rng.uniform(6, 11)
        pal = SHROOM_PALE if k % 2 == 0 else SHROOM_RED
        g.stroke([v3(x, y, zt - 2), v3(x, y, zt + h)], [1.4, 1.2], solid(SHROOM_PALE, k, 2), smooth=False)
        cr = rng.uniform(3.2, 5.2)
        g.blob(v3(x, y, zt + h), (cr, cr, cr * 0.55), solid(pal, k, 2), amp=0.1, seed=k)
    for k in range(5):  # tiny grass tufts on the mound
        a = rng.uniform(0, 6.28)
        r = rng.uniform(10, 30)
        b = v3(math.cos(a) * r, math.sin(a) * r, 18 * max(0, 1 - (r / 40) ** 2) + 5)
        for j in range(3):
            _blade(g, rng, b, rng.uniform(0, 6.28), rng.uniform(9, 16), rng.uniform(2, 6), 1.0, stem_fn(k * 3 + j))
    return g


def glow_mushroom():
    rng = np.random.RandomState(750)
    g = Grid(110, 110, 95, S=1.5)

    def shroom(x, y, h, cr, seed):
        g.stroke([v3(x, y, 0), v3(x + 1.5, y, h * 0.5), v3(x, y + 1, h)], [cr * 0.28, cr * 0.22, cr * 0.2], solid(STEM_PALE_TEAL, seed, 2.0))
        capz = h + cr * 0.15
        g.blob(v3(x, y, capz), (cr, cr, cr * 0.62), solid(CAP_TEAL, seed, 3.0), amp=0.06, seed=seed, only_above=int(h - cr * 0.05))
        g.blob(v3(x, y, capz - cr * 0.15), (cr * 1.02, cr * 1.02, cr * 0.2), solid(P("#0b2b33", "#103a44"), seed), amp=0.05, seed=seed)
        # glowing dots: emissive voxels dotted over the cap surface
        for q in range(26):
            th = rng.uniform(0, 2 * math.pi)
            ph = math.acos(rng.uniform(0.15, 1))
            p = v3(x + math.sin(ph) * math.cos(th) * cr * 1.01, y + math.sin(ph) * math.sin(th) * cr * 1.01, capz + math.cos(ph) * cr * 0.64)
            g.blob(p, (1.7, 1.7, 1.7), solid(GLOW_CYAN, q, 1.5), amp=0.0, mat=MAT_EMISSIVE)
        # rim ring glow
        for q in range(14):
            th = q / 14 * 2 * math.pi
            p = v3(x + math.cos(th) * cr * 0.97, y + math.sin(th) * cr * 0.97, capz - cr * 0.1)
            g.blob(p, (1.3, 1.3, 1.3), solid(GLOW_CYAN, q, 1.5), amp=0.0, mat=MAT_EMISSIVE)

    shroom(0, 0, 42, 25, 1)
    shroom(-30, 15, 20, 12, 2)
    shroom(24, 24, 14, 8.5, 3)
    return g


def bog_flower():
    rng = np.random.RandomState(760)
    g = Grid(90, 90, 80, S=1.5)
    for k in range(9):  # leaf rosette
        a = k / 9 * 2 * math.pi + rng.uniform(-0.2, 0.2)
        _blade(g, rng, v3(math.cos(a) * 3, math.sin(a) * 3, 0), a, rng.uniform(14, 22), rng.uniform(14, 22), 2.0, stem_fn(k + 80))
    for k, (h, a) in enumerate(((46, 0.3), (36, 2.4), (30, 4.4))):
        d = v3(math.cos(a), math.sin(a), 0)
        top = d * rng.uniform(4, 9) + v3(0, 0, h)
        g.stroke([v3(0, 0, 2), d * 2 + v3(0, 0, h * 0.5), top], [1.5, 1.2, 1.0], stem_fn(k + 90))
        for q in range(5):  # five petals around the centre
            th = q / 5 * 2 * math.pi + k
            pd = v3(math.cos(th), math.sin(th), 0)
            g.stroke([top + pd * 1, top + pd * 5 + v3(0, 0, 3), top + pd * 9 + v3(0, 0, 1.5)], [2.2, 2.6, 1.0], solid(FLOWER, q + k, 2))
        g.blob(top + v3(0, 0, 1), (2.6, 2.6, 2.2), solid(P("#c9d84a", "#e0e86a"), k), amp=0.0)
        g.stroke([top - v3(0, 0, 4), top - v3(-d[0] * 3, -d[1] * 3, 12)], [1.6, 1.0], stem_fn(k), smooth=False)
    return g


def lively_fn(seed, pal=LIVELY, tip=0.0):
    def f(pos, t=None):
        n = noise3(pos, 3.0, seed)
        base = 0.15 + 0.5 * n + (0.3 * (t if t is not None else 0.5))
        return pick(pal, np.clip(base + tip, 0, 1))
    return f


def _frond(g, rng, d, L, up, droop, leaflets, seed, wid=1.0):
    """One arching frond with paired leaflets (bright)."""
    b0 = v3(0, 0, 3)
    pts = [b0 + d * 2, b0 + d * L * 0.35 + v3(0, 0, up), b0 + d * L * 0.75 + v3(0, 0, up * 0.85 - droop * 0.4), b0 + d * L + v3(0, 0, up * 0.5 - droop)]
    g.stroke(pts, [1.7, 1.4, 1.0, 0.5], lively_fn(seed, LIVELY_DEEP))
    side = v3(-d[1], d[0], 0)
    sp, _ = _catmull(np.array(pts, dtype=np.float32), np.array([1, 1, 1, 1], dtype=np.float32), 1.0)
    for q in range(leaflets):
        f = 0.1 + 0.88 * q / leaflets
        p = sp[int(f * (len(sp) - 1))]
        ll = (17 * (1 - f * 0.85) + 3) * wid
        for sgn in (-1, 1):
            e = p + side * sgn * ll + d * 4 + v3(0, 0, -ll * 0.3)
            g.stroke([p, (p + e) * 0.5 + v3(0, 0, 2.5), e], [1.5, 1.4, 0.55], lively_fn(seed + q * 3 + (sgn > 0), LIVELY))


def fern_bright(seed, n, lmin, lmax, upmin, upmax, leaflets, wid=1.0, droop=10.0):
    rng = np.random.RandomState(seed)
    g = Grid(170, 170, 100, S=1.5)
    for k in range(n):
        a = k / n * 2 * math.pi + rng.uniform(-0.2, 0.2)
        d = v3(math.cos(a), math.sin(a), 0)
        _frond(g, rng, d, rng.uniform(lmin, lmax), rng.uniform(upmin, upmax), droop * rng.uniform(0.6, 1.3), leaflets, seed + k * 11, wid)
    return g


def fern_b1():
    return fern_bright(800, 12, 50, 72, 30, 52, 10)


def fern_b2():
    return fern_bright(810, 9, 44, 62, 46, 70, 9, wid=0.85, droop=16.0)  # taller, more upright vase


def fern_b3():
    return fern_bright(820, 15, 36, 66, 14, 34, 8, wid=1.15, droop=6.0)  # low and wide


def fiddlehead():
    """Young fern: a few small open fronds and curled croziers (fiddleheads) in the middle."""
    rng = np.random.RandomState(830)
    g = Grid(120, 120, 100, S=1.5)
    for k in range(6):
        a = k / 6 * 2 * math.pi + rng.uniform(-0.2, 0.2)
        _frond(g, rng, v3(math.cos(a), math.sin(a), 0), rng.uniform(26, 38), rng.uniform(16, 26), 8, 6, 830 + k * 7, wid=0.7)
    for k in range(4):  # croziers: a stem rising and curling into a spiral
        a = k * 1.7 + 0.4
        d = v3(math.cos(a), math.sin(a), 0)
        b = d * rng.uniform(3, 9)
        h = rng.uniform(30, 48)
        pts = [b + v3(0, 0, 2), b + d * 2 + v3(0, 0, h * 0.6), b + d * 5 + v3(0, 0, h)]
        for q in range(1, 9):  # spiral curl at the top
            th = q / 8 * 1.6 * math.pi
            rr = 7.0 * (1 - q / 11)
            pts.append(b + d * (5 + math.sin(th) * rr) + v3(0, 0, h - 1 + (1 - math.cos(th)) * rr))
        g.stroke(pts, [1.8, 1.6, 1.5] + [1.5 - 0.1 * q for q in range(8)], lively_fn(840 + k, LIME))
    return g


def lime_moss(variant=0):
    """Bright lime moss cushion with little sporophyte stalks (thin stems, tiny capsules)."""
    rng = np.random.RandomState(850 + variant)
    g = Grid(110, 110, 80, S=1.5)
    mc = lambda pos, rel=None: pick(LIME, np.clip(0.12 + 0.55 * fbm(pos, 5.0, 11 + variant) + (0.0 if rel is None else 0.3 * np.clip(rel[:, 2], -1, 1)), 0, 1))
    g.blob(v3(0, 0, 6), (34 - 4 * variant, 29, 15), mc, amp=0.3, seed=7 + variant, flat_bottom=0)
    for k in range(3 + variant):
        o = v3(rng.uniform(-18, 18), rng.uniform(-14, 14), 0)
        g.blob(o + v3(0, 0, 8), (rng.uniform(10, 16), rng.uniform(9, 14), 9), mc, amp=0.35, seed=20 + k + variant, flat_bottom=0)
    for k in range((14, 20)[variant]):
        a = rng.uniform(0, 6.28)
        r = rng.uniform(2, 26)
        x, y = math.cos(a) * r, math.sin(a) * r * 0.8
        zt = 14 * max(0.0, 1 - (r / 36) ** 2) + 4
        h = rng.uniform(15, 30)
        lean = v3(rng.uniform(-3, 3), rng.uniform(-3, 3), 0)
        top = v3(x, y, zt + h) + lean
        g.stroke([v3(x, y, zt), v3(x, y, zt) + lean * 0.4 + v3(0, 0, h * 0.5), top], [0.55, 0.5, 0.5], solid(P("#7a8a2a", "#9aa634"), k, 2))
        g.blob(top + v3(0, 0, 1.5), (1.7, 1.7, 2.8), solid(P("#c8a23a", "#e0bb4a"), k, 2), amp=0.0)
    return g


def lime_moss_a():
    return lime_moss(0)


def lime_moss_b():
    return lime_moss(1)


def _leaf(g, base, d, L, W, up, seed):
    """Broad pointed leaf: a fan of veins arching out of the stalk top."""
    side = v3(-d[1], d[0], 0)
    n = 11
    for i in range(n):
        u = (i / (n - 1)) * 2 - 1
        ll = L * math.sqrt(max(0.0, 1 - u * u)) * 0.92 + 3
        e = base + d * ll + side * u * W + v3(0, 0, up * 0.2 - abs(u) * 4 - ll * 0.18)
        mid = base + d * ll * 0.5 + side * u * W * 0.55 + v3(0, 0, up * 0.7 - abs(u) * 2)
        g.stroke([base, mid, e], [1.7, 1.7, 1.3], lively_fn(seed + i, LIVELY, tip=-0.05 + 0.1 * (1 - abs(u))))


def bog_leaf():
    """Broadleaf bog plant (a skunk-cabbage rosette) with big oval leaves on stalks."""
    rng = np.random.RandomState(860)
    g = Grid(180, 180, 100, S=1.5)
    for k in range(7):
        a = k / 7 * 2 * math.pi + rng.uniform(-0.2, 0.2)
        d = v3(math.cos(a), math.sin(a), 0)
        h = rng.uniform(26, 50)
        r0 = rng.uniform(4, 12)
        base = d * r0
        top = d * (r0 + rng.uniform(8, 20)) + v3(0, 0, h)
        g.stroke([base, base + d * 3 + v3(0, 0, h * 0.5), top], [1.9, 1.6, 1.4], lively_fn(870 + k, LIVELY_DEEP))
        _leaf(g, top, d, rng.uniform(32, 46), rng.uniform(15, 21), 6, 880 + k * 13)
    return g


def flower_clump(seed, kind):
    rng = np.random.RandomState(seed)
    g = Grid(100, 100, 70, S=1.5)
    for k in range(10):  # leaf tuft
        a = k / 10 * 2 * math.pi + rng.uniform(-0.2, 0.2)
        _blade(g, rng, v3(math.cos(a) * 3, math.sin(a) * 3, 0), a, rng.uniform(12, 22), rng.uniform(10, 18), 1.8, lively_fn(seed + k))
    petal = P("#e8b811", "#f6d21f", "#ffe84a") if kind == "yellow" else P("#e2e6dc", "#f4f6ef", "#ffffff")
    heart = P("#d8651a", "#f0861f") if kind == "yellow" else P("#e5b81f", "#f5d02f")
    for k in range(7):
        a = rng.uniform(0, 6.28)
        r = rng.uniform(2, 14)
        h = rng.uniform(18, 38)
        d = v3(math.cos(a), math.sin(a), 0)
        base = d * r * 0.5
        top = d * r + v3(0, 0, h)
        g.stroke([base, base + d * 2 + v3(0, 0, h * 0.5), top], [1.0, 0.9, 0.8], lively_fn(seed + 40 + k, LIVELY_DEEP))
        for q in range(6):
            th = q / 6 * 2 * math.pi + k
            pd = v3(math.cos(th), math.sin(th), 0)
            g.stroke([top + pd * 1, top + pd * 3.4 + v3(0, 0, 1.6)], [1.7, 1.4], solid(petal, q + k, 2), smooth=False)
        g.blob(top + v3(0, 0, 1.2), (1.9, 1.9, 1.6), solid(heart, k), amp=0.0)
    return g


def flowers_yellow():
    return flower_clump(890, "yellow")


def flowers_white():
    return flower_clump(900, "white")


def leaf_shrub():
    """Healthy leafy shrub: several thin stems carrying bright, layered leaf clumps."""
    rng = np.random.RandomState(910)
    g = Grid(150, 150, 130, S=1.5)
    bark = bark_fn(910, 80, 0.0)
    cf = lambda sd: (lambda pos, rel=None: pick(LIVELY, np.clip(0.1 + 0.45 * fbm(pos, 6.0, sd) + (0.1 if rel is None else 0.35 * np.clip(rel[:, 2], -1, 1) + 0.1), 0, 1)))
    for k in range(6):
        a = k / 6 * 2 * math.pi + rng.uniform(-0.3, 0.3)
        d = v3(math.cos(a), math.sin(a), 0)
        h = rng.uniform(34, 62)
        r = rng.uniform(10, 30)
        top = d * r + v3(0, 0, h)
        g.stroke([d * 2, d * r * 0.4 + v3(0, 0, h * 0.5), top], [3.0, 2.2, 1.6], bark)
        g.blob(top + v3(0, 0, 4), (rng.uniform(18, 26), rng.uniform(17, 24), rng.uniform(10, 14)), cf(920 + k), amp=0.32, seed=920 + k, nscale=6.0)
        for _ in range(2):
            o = v3(rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(4, 14))
            g.blob(top + o, (9, 9, 6), cf(930 + k), amp=0.35, seed=940 + k, nscale=5.0)
    g.blob(v3(0, 0, 40), (24, 22, 14), cf(950), amp=0.3, seed=951, nscale=6.0)
    return g


# name -> (builder, frame (w, h) in sheet px, anchor px from bottom, label, kind)
MODELS = {
    "cypress_a": (lambda: cypress(0), (672, 864), 110, "CYPRESS A"),
    "cypress_b": (lambda: cypress(1), (672, 960), 110, "CYPRESS B"),
    "twisted_a": (lambda: twisted(0), (672, 768), 110, "TWISTED A"),
    "twisted_b": (lambda: twisted(1), (672, 864), 110, "TWISTED B"),
    "sapling_a": (lambda: sapling(0), (288, 480), 72, "SAPLING A"),
    "sapling_b": (lambda: sapling(1), (288, 528), 72, "SAPLING B"),
    "stump": (stump, (320, 320), 66, "HOLLOW STUMP"),
    "snag": (snag, (336, 576), 84, "BROKEN SNAG"),
    "log": (log, (448, 256), 72, "FALLEN LOG"),
    "cattails": (cattails, (240, 288), 40, "CATTAILS"),
    "reeds": (reeds, (240, 240), 40, "REED TUFT"),
    "fern": (fern, (288, 192), 40, "FERN"),
    "moss_mound": (moss_mound, (240, 176), 40, "MOSS MOUND"),
    "glow_mushroom": (glow_mushroom, (240, 216), 40, "GLOW MUSHROOM"),
    "glow_reed": (glow_reed, (240, 240), 40, "GLOW REED"),
    "fern_b1": (fern_b1, (352, 288), 50, "BRIGHT FERN 1"),
    "fern_b2": (fern_b2, (352, 336), 50, "BRIGHT FERN 2"),
    "fern_b3": (fern_b3, (352, 256), 50, "BRIGHT FERN 3"),
    "fiddlehead": (fiddlehead, (256, 256), 40, "FIDDLEHEAD"),
    "lime_moss_a": (lime_moss_a, (256, 192), 40, "LIME MOSS A"),
    "lime_moss_b": (lime_moss_b, (256, 192), 40, "LIME MOSS B"),
    "bog_leaf": (bog_leaf, (352, 288), 50, "BROADLEAF"),
    "flowers_yellow": (flowers_yellow, (224, 224), 36, "YELLOW FLOWERS"),
    "flowers_white": (flowers_white, (224, 224), 36, "WHITE FLOWERS"),
    "leaf_shrub": (leaf_shrub, (320, 320), 50, "LEAFY SHRUB"),
    "bog_flower": (bog_flower, (192, 192), 36, "BOG FLOWER"),
}
GLOWING = ("glow_mushroom", "glow_reed")


# ---------------------------------------------------------------------------------------
# rendering
# ---------------------------------------------------------------------------------------
def _render(grid, frame, base, path, samples, emissive=1.1, only_glow=False):
    import bpy
    import common as C
    from hero_v6.render_engine import build_blender_mesh

    scene = C.reset()
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    C.camera(frame[0], frame[1], base_from_bottom=base, ss=1)
    C.lights()
    grid.despeckle()
    if only_glow:
        grid = _glow_only(grid)
    hv, _, _ = grid.height_voxels()
    root, _objs, _vs, quads = build_blender_mesh(grid, target_world_height=hv * VOX_SIZE, canonical_height=hv)
    for mat in bpy.data.materials:
        if mat.use_nodes:
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs and mat.name.startswith("HeroV6_Emissive"):
                    node.inputs["Emission Strength"].default_value = emissive
    root.rotation_euler = (0.0, 0.0, math.pi / 2.0)
    C.render(path)
    return quads


def _glow_only(grid):
    g = Grid.__new__(Grid)
    g.__dict__.update(grid.__dict__)
    g.occ = grid.occ & (grid.mat == MAT_EMISSIVE)
    return g


def _blur(px, rad):
    """Separable box blur x3 (~gaussian) of an (h,w,4) float image."""
    out = px.copy()
    for _ in range(3):
        for ax in (0, 1):
            acc = np.zeros_like(out)
            for s in range(-rad, rad + 1):
                acc += np.roll(out, s, axis=ax)
            out = acc / (2 * rad + 1)
    return out


def build_and_render(names, samples):
    os.makedirs(OUT_DIR, exist_ok=True)
    import common as C
    for name in names:
        builder, frame, base, label = MODELS[name]
        t0 = time.perf_counter()
        g = builder()
        t1 = time.perf_counter()
        hv, _, _ = g.height_voxels()
        q = _render(g, frame, base, os.path.join(OUT_DIR, f"{name}_se.png"), samples)
        t2 = time.perf_counter()
        if name in GLOWING:
            # glow sprite: the emissive voxels alone, softened (added over the dusk/night sheet in game)
            _render(g, frame, base, os.path.join(OUT_DIR, f"{name}_glowsrc.png"), max(4, samples // 2), emissive=2.5, only_glow=True)
            px = C.load_rgba(os.path.join(OUT_DIR, f"{name}_glowsrc.png"))
            core = px.copy()
            glow = _blur(core, 4) * 0.9 + _blur(core, 12) * 0.9
            glow[..., 3] = np.clip(glow[..., 3], 0, 1)
            C.save_rgba(glow, os.path.join(OUT_DIR, f"{name}_glow.png"))
        print(f"saved {name}: voxels={g.count()} height={hv}v ({hv / HERO_VOX:.2f} heroes) quads={q} "
              f"Time build={t1 - t0:.1f}s render={time.perf_counter() - t1:.1f}s", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = None
    samples = 12
    do_montage = montage_only = False
    for a in argv:
        if a.startswith("--only="):
            only = a.split("=", 1)[1].split(",")
        elif a.startswith("--samples="):
            samples = int(a.split("=", 1)[1])
        elif a == "--montage":
            do_montage = True
        elif a == "--montage-only":
            do_montage = montage_only = True
    t0 = time.perf_counter()
    names = only or list(MODELS)
    if not montage_only:
        build_and_render([n for n in names if n in MODELS], samples)
    if do_montage:
        import swamp_flora_montage as M
        M.make(OUT_DIR, MODELS, GLOWING)
    print(f"Time total={time.perf_counter() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
