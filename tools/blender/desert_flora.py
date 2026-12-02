"""Desert vegetation, cacti, airy fine-twigged shrubs, deadwood, and unified sandstone rocks (v3).

Exact 1/84u voxel density (VOX_SIZE = 1/84 ≈ 0.0119048 u/vox, HERO_VOX = 139 = 1.6548u) with
ss=2 supersampling (samples=20 + OIDN at --tier=1; samples=128 + OIDN at --tier=3) so 1-voxel
cactus spines, deep accordion cactus pleats, razor-spikey Joshua tree daggers, and crisp
unified-sandstone rock strata render razor-sharp.

30 models total (exact desert_flora.json key contract), Cycles-rendered via tools/blender/common.py
and shelf-packed into:
  - assets/rendered/desert_flora.png  (<= 2048x2048, 128-px grid)
  - assets/rendered/desert_flora.json (scale 2.0, cell 128)
  - build/mockups/desert/flora_rocks_v3_montage.png (full 30-asset 1:1 visual QA montage)
  - build/mockups/desert/flora_rocks_v3_detail2x.png (2x zoomed detail crop for 1-voxel QA)

Usage:
    A:/Tools/blender/blender.exe -b --python tools/blender/desert_flora.py -- [--tier=1|--tier=3] [--samples=20] [--only=a,b]
"""
from __future__ import annotations

import gc
import json
import math
import os
import sys
import tempfile
import time

os.environ.setdefault("KIT_ART_SCALE", "2")

_THIS = os.path.dirname(os.path.abspath(__file__))
if _THIS not in sys.path:
    sys.path.insert(0, _THIS)
_REPO = os.path.dirname(os.path.dirname(_THIS))
OUT_DIR = os.path.join(_REPO, "assets", "rendered")
MONTAGE_PATH = os.path.join(_REPO, "build", "mockups", "desert", "flora_rocks_v5_montage.png")
DETAIL2X_PATH = os.path.join(_REPO, "build", "mockups", "desert", "flora_v7_saguaro2x.png")

import numpy as np

VOX_SIZE = 1.0 / 84.0   # Exact 1/84u ≈ 0.0119048 u/vox
HERO_VOX = 139          # 139 / 84 = 1.6548u canonical hero height
MAT_CLOTH = 4           # matte Principled BSDF (roughness 0.85, specular 0.25)
CELL = 128
SHEET_W = 16            # max 16 * 128 = 2048 px wide


# ---------------------------------------------------------------------------------------
# Colour palettes (linear RGB for Cycles vertex colour attributes)
# ---------------------------------------------------------------------------------------
def _lin(h: str) -> np.ndarray:
    h = h.lstrip("#")
    c = np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def P(*hexes: str) -> np.ndarray:
    return np.stack([_lin(h) for h in hexes])


def pick(pal: np.ndarray, v) -> np.ndarray:
    k = len(pal)
    return pal[np.clip((np.asarray(v) * k).astype(np.int32), 0, k - 1)]


# Date palm: stout warm cinnamon stepped-ring bark + lush sunlit serrated fronds + amber date clusters
PALM_BARK = P("#341c0d", "#4e2d16", "#6b4022", "#885630", "#a66f42", "#bf8858")
PALM_STUB = P("#422814", "#5b3a1d", "#744e28", "#8d6436")
PALM_FROND = P("#21380f", "#314e17", "#466a21", "#5e862d", "#7aa33a", "#98be4c", "#b5d262")
PALM_DATE = P("#7a3c0c", "#a45814", "#cb791e", "#e89d2e", "#f7be4a")

# V5 Botanical Palettes (dedicated to the 4 rewritten hero families — approved assets untouched)
PALM_BARK_V5 = P("#4e3824", "#6e5136", "#8d6b49", "#ac8760", "#c8a37a", "#dec09b")
PALM_DEAD_FROND = P("#5b442d", "#7a5d3f", "#9b7a56", "#ba9870", "#d4b58d")
PALM_FROND_V5 = P("#1a2d13", "#28421c", "#3a5b27", "#4f7434", "#688e44", "#84a958", "#a4c472", "#c3dc92", "#dfecc0")
PALM_RACHIS_V5 = P("#445225", "#607234", "#7f9147", "#9fae60")

JOSHUA_BARK_V5 = P("#211812", "#31241b", "#453428", "#5b4637", "#725b49", "#89715d")
JOSHUA_COLLAR_V5 = P("#6c563a", "#8a704d", "#a88d65", "#c4aa80", "#dcc69e")
JOSHUA_DAGGER_V5 = P("#1f2816", "#2f3d21", "#445430", "#5c6d42", "#768758", "#91a070", "#aeb98a")

SAGUARO_SKIN = P("#213324", "#2f4632", "#405b42", "#547255", "#6b8a6b", "#83a181", "#9db89a")
SAGUARO_CALLUS = P("#4f483b", "#665e4d", "#7f7561", "#978d77")
SAGUARO_SPINE = P("#b4ad92", "#ccc5aa", "#e2dcc4", "#f4f0de")
SAGUARO_BLOOM = P("#968868", "#b9ab88", "#d7cbb0", "#ece4d0", "#faf5e8")
SAGUARO_BLOOM_CORE = P("#bfa04a", "#dcc068", "#f2dc8e")

PEAR_PAD = P("#283d29", "#395439", "#4e6d4b", "#64855f", "#7c9d75", "#96b48e", "#afc8a6")
PEAR_BASE = P("#363d28", "#495136", "#5e6547", "#747a5a")
PEAR_AREOLE = P("#253020", "#38452e")
PEAR_SPINE = P("#bab496", "#d2ccb0", "#e8e3ca", "#f7f4e4")
PEAR_FRUIT_CRIMSON = P("#6e0d2e", "#991744", "#c4295e", "#e2477a", "#f5729c")
PEAR_FRUIT_ORANGE = P("#b03a06", "#d85d0c", "#f58518", "#ffab32", "#ffcc58")
PEAR_FRUIT_GOLD = P("#b86e08", "#de9414", "#f8bb24", "#ffdb4c", "#ffef80")

# Joshua tree: gnarled dark chocolate-umber bark + shaggy tan dead-leaf collar + sunlit spiky bayonets
JOSHUA_BARK = P("#1e140e", "#2d1f16", "#402d20", "#553d2d", "#6c503c")
JOSHUA_SHEATH = P("#503c25", "#6a5235", "#866a47", "#a2835a")
JOSHUA_LEAF = P("#233810", "#385419", "#547624", "#749732", "#96b544", "#bacc5a", "#d6de74")

# Cacti: rich sunlit desert-green contrast (deep forest-olive troughs -> vibrant sage -> warm sunlit crests)
CACTUS_SAGE = P("#192e12", "#27441c", "#3a6028", "#507b35", "#6a9544", "#84ad56", "#a0c16b")
CACTUS_CREST = P("#94b660", "#acc876", "#c4d990")
CACTUS_SPINE = P("#a49768", "#bfb27e", "#d6ca96", "#e8dfb4")
CACTUS_AREOLE = P("#19220f", "#273318")
CACTUS_CALLUS = P("#493d27", "#615236", "#7a6948", "#907e5b")

# Sculpted multi-petal desert cactus flowers
FLW_PINK = P("#9a1646", "#ca2c66", "#f05490", "#ff84b4", "#ffb8d6")
FLW_ORANGE = P("#b23808", "#de5d12", "#ff8a2a", "#ffb652", "#ffd680")
FLW_BLUE = P("#3c469a", "#5e6bc6", "#8896ec", "#b4c0ff", "#d8e0ff")
FLW_RED = P("#9a1612", "#cc3024", "#f45a44", "#ff8870", "#ffb4a0")
FLW_CORE = P("#d4a418", "#f2cc3a", "#ffe870")

# Airy desert shrubs & dry grass
SHRUB_SAGE = P("#465040", "#5d6854", "#76826c", "#8f9b84", "#aab69e")
SHRUB_STRAW = P("#68512e", "#866b3f", "#a68854", "#c2a46c", "#d9be86")
SHRUB_OLIVE = P("#44451d", "#5c5c28", "#767436", "#908d46", "#aaa458")
SHRUB_TWIG = P("#3a2b1f", "#533f2f", "#6e5641", "#8a6f56", "#a68a6f")
DRY_GRASS = P("#6c522c", "#8c6e3e", "#ac8c54", "#c8aa6e", "#dfc48a")

# Fallen deadwood
DEADWOOD = P("#34261c", "#4b392b", "#644f3d", "#7e6751", "#988068", "#b29a82")

# ONE UNIFIED warm golden-ochre/terracotta desert sandstone palette for ALL 9 rocks
ROCK_SANDSTONE = P(
    "#4e2a14",  # deep crevices
    "#66391b",
    "#7d4722",  # shaded strata
    "#94572b",
    "#ab6835",  # mid ochre-sandstone
    "#bc7942",
    "#cc8a4e",  # sunlit face
    "#d89c5e",
    "#e2ae6e",  # sunlit top rim
    "#efd098",  # bright sandstone crest
)


# ---------------------------------------------------------------------------------------
# Noise & vector helpers
# ---------------------------------------------------------------------------------------
_NOISE_CACHE: dict[int, np.ndarray] = {}


def noise3(p: np.ndarray, scale, seed: int = 0) -> np.ndarray:
    seed = int(seed) & 0xFFFF
    L = _NOISE_CACHE.get(seed)
    if L is None:
        L = np.random.RandomState(seed * 7919 + 13).rand(32, 32, 32).astype(np.float32)
        _NOISE_CACHE[seed] = L
    q = np.asarray(p, dtype=np.float32) / np.asarray(scale, dtype=np.float32)
    i0 = np.floor(q).astype(np.int32)
    f = q - i0
    f = f * f * (3.0 - 2.0 * f)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (
                    (f[:, 0] if dx else 1.0 - f[:, 0])
                    * (f[:, 1] if dy else 1.0 - f[:, 1])
                    * (f[:, 2] if dz else 1.0 - f[:, 2])
                )
                out = out + w * L[(i0[:, 0] + dx) & 31, (i0[:, 1] + dy) & 31, (i0[:, 2] + dz) & 31]
    return out


def v3(*a) -> np.ndarray:
    return np.array(a, dtype=np.float32)


def norm3(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-6 else v3(0, 0, 1)


# Screen-aligned isometric basis in world XY (camera Euler=(60°, 0°, 45°) XYZ):
# Screen RIGHT = (+1, +1, 0) / sqrt(2) -> azimuth +45°
# Screen LEFT  = (-1, -1, 0) / sqrt(2) -> azimuth 225°
# Toward CAM   = (+1, -1, 0) / sqrt(2) -> azimuth -45°
ISO_R = v3(math.sqrt(0.5), math.sqrt(0.5), 0.0)
ISO_F = v3(math.sqrt(0.5), -math.sqrt(0.5), 0.0)


# ---------------------------------------------------------------------------------------
# Fast NumPy Voxel Grid + 6-connected needle/twig primitives + voxel AO
# ---------------------------------------------------------------------------------------
_BALLS: dict[float, np.ndarray] = {}


def _ball(r: float) -> np.ndarray:
    key = round(r * 4) / 4
    o = _BALLS.get(key)
    if o is None:
        if key < 0.75:
            o = np.zeros((1, 3), dtype=np.int32)
        else:
            n = int(math.ceil(key + 0.5))
            g = np.arange(-n, n + 1)
            X, Y, Z = np.meshgrid(g, g, g, indexing="ij")
            m = X * X + Y * Y + Z * Z <= (key + 0.25) ** 2
            o = np.stack([X[m], Y[m], Z[m]], axis=1).astype(np.int32)
        _BALLS[key] = o
    return o


def _densify(pts: np.ndarray, radii: np.ndarray, step: float):
    out, ro = [], []
    for a in range(len(pts) - 1):
        n = max(1, int(math.ceil(np.linalg.norm(pts[a + 1] - pts[a]) / step)))
        f = np.linspace(0, 1, n, endpoint=False, dtype=np.float32)[:, None]
        out.append(pts[a] * (1 - f) + pts[a + 1] * f)
        ro.append(radii[a] * (1 - f[:, 0]) + radii[a + 1] * f[:, 0])
    out.append(pts[-1:])
    ro.append(radii[-1:])
    return np.concatenate(out), np.concatenate(ro)


def _catmull(pts: np.ndarray, radii: np.ndarray, step: float):
    p = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    r = np.concatenate([[radii[0]], radii, [radii[-1]]])
    out, ro = [], []
    for a in range(1, len(p) - 2):
        n = max(2, int(math.ceil(np.linalg.norm(p[a + 1] - p[a]) / step)))
        u = np.linspace(0, 1, n, endpoint=False, dtype=np.float32)[:, None]
        p0, p1, p2, p3 = p[a - 1], p[a], p[a + 1], p[a + 2]
        out.append(
            0.5 * (
                (2 * p1)
                + (-p0 + p2) * u
                + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2
                + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3
            )
        )
        ro.append(r[a] * (1 - u[:, 0]) + r[a + 1] * u[:, 0])
    out.append(p[-2:-1])
    ro.append(r[-2:-1])
    return np.concatenate(out).astype(np.float32), np.concatenate(ro).astype(np.float32)


class Grid:
    """Voxels around origin: x,y in [-nx/2, nx/2), z in [0, nz). 1 unit = 1 voxel."""

    def __init__(self, nx: int, ny: int, nz: int):
        self.nx, self.ny, self.nz = int(nx), int(ny), int(nz)
        self.occ = np.zeros((self.nx, self.ny, self.nz), dtype=bool)
        self.rgb = np.zeros((self.nx, self.ny, self.nz, 3), dtype=np.float16)
        self.mat = np.zeros((self.nx, self.ny, self.nz), dtype=np.uint8)
        self.x0 = -(self.nx - 1) * 0.5
        self.y0 = -(self.ny - 1) * 0.5
        self.z0 = 0.5

    @property
    def origin(self):
        return (self.x0, self.y0, self.z0)

    def despeckle(self):
        o = self.occ
        pd = np.pad(o, 1)
        nb = (
            pd[:-2, 1:-1, 1:-1].astype(np.uint8) + pd[2:, 1:-1, 1:-1]
            + pd[1:-1, :-2, 1:-1] + pd[1:-1, 2:, 1:-1]
            + pd[1:-1, 1:-1, :-2] + pd[1:-1, 1:-1, 2:]
        )
        o &= ~(o & (nb == 0))

    def apply_voxel_ao(self, strength: float = 0.24):
        """26-neighbor crevice AO baked into vertex RGB for crisp miniature-diorama depth."""
        if strength <= 0.0:
            return
        o = self.occ
        pd = np.pad(o, 1).astype(np.uint8)
        sx = pd[:-2, :, :] + pd[1:-1, :, :] + pd[2:, :, :]
        sxy = sx[:, :-2, :] + sx[:, 1:-1, :] + sx[:, 2:, :]
        nb26 = sxy[:, :, :-2] + sxy[:, :, 1:-1] + sxy[:, :, 2:] - o.astype(np.uint8)
        ao_t = np.clip((nb26.astype(np.float32) - 13.0) / 11.0, 0.0, 1.0)
        fac = (1.0 - strength * ao_t).astype(np.float32)
        ii, jj, kk = np.where(o)
        self.rgb[ii, jj, kk] = (self.rgb[ii, jj, kk].astype(np.float32) * fac[ii, jj, kk, None]).astype(np.float16)

    def height_voxels(self):
        z = np.where(self.occ.any(axis=(0, 1)))[0]
        if len(z) == 0:
            return 0, 0, -1
        return int(z[-1] - z[0] + 1), int(z[0]), int(z[-1])

    def count(self) -> int:
        return int(self.occ.sum())

    def _put(self, ijk: np.ndarray, col: np.ndarray, mat: int = MAT_CLOTH):
        i = ijk[:, 0] + self.nx // 2
        j = ijk[:, 1] + self.ny // 2
        k = ijk[:, 2]
        ok = (i >= 0) & (i < self.nx) & (j >= 0) & (j < self.ny) & (k >= 0) & (k < self.nz)
        i, j, k = i[ok], j[ok], k[ok]
        self.occ[i, j, k] = True
        self.rgb[i, j, k] = col[ok]
        self.mat[i, j, k] = mat

    def carve_idx(self, ijk: np.ndarray):
        i = ijk[:, 0] + self.nx // 2
        j = ijk[:, 1] + self.ny // 2
        k = ijk[:, 2]
        ok = (i >= 0) & (i < self.nx) & (j >= 0) & (j < self.ny) & (k >= 0) & (k < self.nz)
        self.occ[i[ok], j[ok], k[ok]] = False
        self.mat[i[ok], j[ok], k[ok]] = 0

    def stroke(self, pts, radii, colfn, mat: int = MAT_CLOTH, smooth: bool = True, step: float = 0.65):
        pts = np.asarray(pts, dtype=np.float32)
        radii = np.asarray(radii, dtype=np.float32)
        if len(pts) == 1:
            pts = np.vstack([pts, pts + 0.01])
            radii = np.array([radii[0], radii[0]], dtype=np.float32)
        if smooth and len(pts) >= 3:
            pts, radii = _catmull(pts, radii, step)
        else:
            pts, radii = _densify(pts, radii, step)
        n = len(pts)
        t = np.linspace(0, 1, n, dtype=np.float32)
        keep_every = np.maximum(1, (radii * 0.28 / step).astype(np.int32))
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

    def fine_twig(self, pts, colfn, r0: float = 0.55, r1: float = 0.55, smooth: bool = True,
                  mat: int = MAT_CLOTH, rads=None):
        """Strictly 6-connected 1-to-2 voxel slender twig/needle stroke (never broken by despeckle)."""
        pts = np.asarray(pts, dtype=np.float32)
        if rads is None:
            rads_arr = np.linspace(r0, r1, len(pts), dtype=np.float32)
        else:
            rads_arr = np.asarray(rads, dtype=np.float32)
        if smooth and len(pts) >= 3:
            sp, sr = _catmull(pts, rads_arr, 0.35)
        else:
            sp, sr = _densify(pts, rads_arr, 0.35)
        n = len(sp)
        tt = np.linspace(0, 1, n, dtype=np.float32)
        cells = np.floor(sp).astype(np.int32)
        out_ijk = []
        out_t = []
        out_r = []
        prev = cells[0]
        out_ijk.append(prev)
        out_t.append(tt[0])
        out_r.append(sr[0])
        for idx in range(1, n):
            cur = cells[idx]
            diff = cur - prev
            if diff[0] == 0 and diff[1] == 0 and diff[2] == 0:
                continue
            p = prev.copy()
            for ax in (2, 0, 1):
                while p[ax] != cur[ax]:
                    p[ax] += 1 if cur[ax] > p[ax] else -1
                    out_ijk.append(p.copy())
                    out_t.append(tt[idx])
                    out_r.append(sr[idx])
            prev = cur
        ijk_arr = np.asarray(out_ijk, dtype=np.int32)
        t_arr = np.asarray(out_t, dtype=np.float32)
        r_arr = np.asarray(out_r, dtype=np.float32)
        rq = np.round(np.maximum(r_arr, 0.5) * 4) / 4
        for rv in np.unique(rq):
            m = rq == rv
            off = _ball(float(rv))
            c = ijk_arr[m]
            ijk = (c[:, None, :] + off[None, :, :]).reshape(-1, 3)
            tr = np.repeat(t_arr[m], len(off))
            col = colfn(ijk.astype(np.float32) + 0.5, tr)
            self._put(ijk, col, mat)

    def blob(self, c, r, colfn, amp: float = 0.15, seed: int = 0, mat: int = MAT_CLOTH, nscale: float = 8.0, flat_bottom=None):
        cx, cy, cz = [float(v) for v in c]
        rx, ry, rz = [float(v) for v in r]
        pad = 1.0 + amp
        x0, x1 = int(math.floor(cx - rx * pad)), int(math.ceil(cx + rx * pad))
        y0, y1 = int(math.floor(cy - ry * pad)), int(math.ceil(cy + ry * pad))
        z0, z1 = int(math.floor(cz - rz * pad)), int(math.ceil(cz + rz * pad))
        z0 = max(z0, 0 if flat_bottom is None else int(flat_bottom))
        X, Y, Z = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1), np.arange(z0, z1 + 1), indexing="ij")
        pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1).astype(np.float32) + 0.5
        rel = (pos - np.array([cx, cy, cz], dtype=np.float32)) / np.array([rx, ry, rz], dtype=np.float32)
        d = np.sqrt((rel ** 2).sum(axis=1))
        if amp > 0:
            d = d + amp * (noise3(pos, nscale, seed) - 0.5) * 2.0
        m = d < 1.0
        if not m.any():
            return
        ijk = np.stack([X.ravel()[m], Y.ravel()[m], Z.ravel()[m]], axis=1).astype(np.int32)
        self._put(ijk, colfn(pos[m], rel[m]), mat)


def solid(pal, seed=0, scale=2.5):
    def f(pos, t=None):
        return pick(pal, noise3(pos, scale, seed))
    return f


# ---------------------------------------------------------------------------------------
# Shared Sculpted Multi-Petal Voxel Flower Helper (for Barrel & Prickly Pear Cacti)
# ---------------------------------------------------------------------------------------
def _sculpted_flower(g: Grid, pos: np.ndarray, pal: np.ndarray, radius: float,
                     n_petals: int = 7, axis: np.ndarray = None, seed: int = 1,
                     core: bool = True, cup_open: float = 0.85):
    """Crisp sculpted multi-petal lotus/cup cactus blossom with distinct flared petals & pollen core."""
    rng = np.random.RandomState(seed)
    ax = norm3(axis if axis is not None else v3(0, 0, 1))
    ref = v3(1, 0, 0) if abs(ax[0]) < 0.8 else v3(0, 1, 0)
    u = norm3(np.cross(ax, ref))
    v = norm3(np.cross(ax, u))

    # Small calyx base anchoring petals cleanly to cactus surface
    g.blob(
        pos + ax * (0.4 * radius / 4.0),
        (radius * 0.42, radius * 0.42, radius * 0.36),
        lambda p, r: pick(pal, np.clip(0.12 + 0.25 * noise3(p, 2.0, seed), 0, 1)),
        amp=0.10, seed=seed,
    )

    # Outer ring of distinct flared thin voxel petals with clear gaps between pointed tips
    a0 = rng.uniform(0, 2 * math.pi)
    for k in range(n_petals):
        a = a0 + k / n_petals * 2 * math.pi + rng.uniform(-0.10, 0.10)
        pdir = u * math.cos(a) + v * math.sin(a)
        plen = radius * rng.uniform(0.95, 1.18)
        p0 = pos + pdir * (radius * 0.18)
        p1 = pos + pdir * (plen * 0.56) + ax * (plen * 0.42 * cup_open)
        p2 = pos + pdir * plen + ax * (plen * 0.54 * cup_open)
        # Taper cleanly from 1.2v wide mid-petal to crisp 1-voxel flared petal tip!
        r_mid = max(0.85, min(1.35, radius * 0.26))

        def pcol(p, t, k=k):
            n = noise3(p, 2.2, seed + k)
            return pick(pal, np.clip(0.12 + 0.72 * t + 0.18 * n, 0.0, 1.0))

        g.fine_twig([p0, p1, p2], pcol, rads=[0.78, r_mid, 0.55], smooth=True)

    # Secondary inner ruffled petal ring offset by half a step for lush multi-layered petals
    if n_petals >= 6 and radius >= 3.8:
        n_in = max(4, n_petals - 2)
        for k in range(n_in):
            a = a0 + (k + 0.5) / n_in * 2 * math.pi + rng.uniform(-0.12, 0.12)
            pdir = u * math.cos(a) + v * math.sin(a)
            plen = radius * 0.68
            p0 = pos + pdir * (radius * 0.12) + ax * (radius * 0.12)
            p1 = pos + pdir * (plen * 0.55) + ax * (plen * 0.65)
            p2 = pos + pdir * plen + ax * (plen * 0.85)
            g.fine_twig(
                [p0, p1, p2],
                lambda p, t, k=k: pick(pal, np.clip(0.28 + 0.64 * t + 0.15 * noise3(p, 2.0, seed + 50 + k), 0, 1)),
                rads=[0.55, 0.82, 0.55], smooth=True,
            )

    # Bright golden-yellow pollen stamen crown nestled inside the open petals
    if core:
        g.blob(
            pos + ax * (radius * 0.40),
            (max(1.2, radius * 0.34), max(1.2, radius * 0.34), max(1.0, radius * 0.28)),
            lambda p, r: pick(FLW_CORE, np.clip(0.28 + 0.45 * r[:, 2] + 0.32 * noise3(p, 1.8, seed + 99), 0, 1)),
            amp=0.12, seed=seed + 99,
        )


# ---------------------------------------------------------------------------------------
# Fast Vectorized 6-Connected Quadratic Bezier Strand Rasterizer (Feathers, Needles, Spines)
# ---------------------------------------------------------------------------------------
def _put_bezier_strands(g: Grid, p0: np.ndarray, p1: np.ndarray, p2: np.ndarray,
                        pal: np.ndarray, val_base: np.ndarray, val_tip_gain: float,
                        seed: int, noise_amp: float = 0.14, n_steps: int | None = None):
    """Rasterize K quadratic Bezier 1-voxel strands with strict 6-connectivity in pure NumPy."""
    p0 = np.asarray(p0, dtype=np.float32)
    p1 = np.asarray(p1, dtype=np.float32)
    p2 = np.asarray(p2, dtype=np.float32)
    if len(p0) == 0:
        return
    if n_steps is None:
        chord = np.linalg.norm(p1 - p0, axis=1) + np.linalg.norm(p2 - p1, axis=1)
        max_len = float(chord.max()) if len(chord) else 4.0
        n_steps = max(8, int(math.ceil(max_len * 2.5)) + 2)

    u = np.linspace(0.0, 1.0, n_steps, dtype=np.float32)[None, :, None]
    om = 1.0 - u
    pts = (om * om) * p0[:, None, :] + (2.0 * om * u) * p1[:, None, :] + (u * u) * p2[:, None, :]
    cells = np.floor(pts).astype(np.int32)  # (K, M, 3)

    u_grid = np.broadcast_to(u[0, :, 0][None, :], (len(p0), n_steps))
    vb_grid = np.broadcast_to(np.asarray(val_base, dtype=np.float32)[:, None], (len(p0), n_steps))

    # Strictly 6-connected Manhattan bridge voxels for every diagonal step (|dc| <= 1 per axis)
    c0 = cells[:, :-1, :]
    c1 = cells[:, 1:, :]
    dc = np.clip(c1 - c0, -1, 1)
    dx, dy, dz = dc[..., 0], dc[..., 1], dc[..., 2]
    u_mid = u_grid[:, 1:]
    vb_mid = vb_grid[:, 1:]

    need_b1 = (dx != 0) & ((dy != 0) | (dz != 0))
    need_b2 = (dz != 0) & ((dx != 0) | (dy != 0))

    ijk_parts = [cells.reshape(-1, 3)]
    u_parts = [u_grid.reshape(-1)]
    vb_parts = [vb_grid.reshape(-1)]

    if need_b1.any():
        b1 = c0[need_b1].copy()
        b1[:, 0] += dx[need_b1]
        ijk_parts.append(b1)
        u_parts.append(u_mid[need_b1])
        vb_parts.append(vb_mid[need_b1])
    if need_b2.any():
        b2 = c0[need_b2].copy()
        b2[:, 0] += dx[need_b2]
        b2[:, 1] += dy[need_b2]
        ijk_parts.append(b2)
        u_parts.append(u_mid[need_b2])
        vb_parts.append(vb_mid[need_b2])

    ijk_all = np.concatenate(ijk_parts, axis=0)
    u_all = np.concatenate(u_parts, axis=0)
    vb_all = np.concatenate(vb_parts, axis=0)
    pos = ijk_all.astype(np.float32) + 0.5
    n = noise3(pos, 3.8, seed)
    val = np.clip(vb_all + val_tip_gain * u_all + noise_amp * (n - 0.5), 0.0, 1.0)
    g._put(ijk_all, pick(pal, val), MAT_CLOTH)


# ---------------------------------------------------------------------------------------
# 1. DATE PALMS (palm_tall_a, palm_tall_b, palm_med, palm_short) — V5 Botanical Rebuild
#    Massive 360° multi-tier feathery pinnate crown (28-38 fronds), individually separated
#    1-voxel parallel leaflets (pinnae), withered tan-brown hanging dead-frond skirt,
#    shaggy diamond-scaled fibrous trunk & gnarled surface roots (matching ref_palm.jpg).
# ---------------------------------------------------------------------------------------
def _feathery_palm_frond(g: Grid, base: np.ndarray, ang: float, length: float, peak_z: float, tip_z: float,
                         max_pinna: float, n_pairs: int, seed: int, tier_lift: float = 0.0,
                         dead: bool = False):
    """True pinnate date-palm frond: slender curving rachis + individually separated 1v feather pinnae."""
    rng = np.random.RandomState(seed)
    d = v3(math.cos(ang), math.sin(ang), 0.0)
    side_h = v3(-d[1], d[0], 0.0)

    if dead:
        # Withered hanging dead frond: arches tightly out past trunk neck then drapes downward
        p0 = base + d * 2.0
        p1 = base + d * (length * 0.45) + v3(0, 0, peak_z)
        p2 = base + d * (length * 0.82) + v3(0, 0, tip_z * 0.50)
        p3 = base + d * length + v3(0, 0, tip_z)
    else:
        # Graceful date-palm arch from crown heart -> bold sweeping mid-arch -> pointed tip
        p0 = base + d * 1.8
        p1 = base + d * (length * 0.35) + v3(0, 0, peak_z * 0.72)
        p2 = base + d * (length * 0.72) + v3(0, 0, peak_z * 0.96 + (tip_z - peak_z) * 0.24)
        p3 = base + d * length + v3(0, 0, tip_z)

    sp, _ = _catmull(np.array([p0, p1, p2, p3], dtype=np.float32), np.ones(4, dtype=np.float32), 0.65)
    n_sp = len(sp)
    if n_sp < 4:
        return

    # 1) Slender curving central rachis (midrib)
    rach_pal = PALM_DEAD_FROND if dead else PALM_RACHIS_V5
    rads = [0.95, 0.78, 0.55, 0.55] if dead else [1.35, 1.00, 0.72, 0.55]
    g.fine_twig(
        [p0, p1, p2, p3],
        lambda pos, t: pick(rach_pal, np.clip(0.22 + 0.54 * t + 0.16 * (noise3(pos, 3.0, seed) - 0.5), 0.0, 1.0)),
        rads=rads, smooth=True,
    )

    # 2) 22-34 pairs of crisp, individually separated 1-voxel parallel feather leaflets (pinnae)
    sun_dir = norm3(v3(-0.62, -0.52, 0.58))
    p0_list, p1_list, p2_list, vb_list = [], [], [], []
    u_start = 0.12 if dead else 0.08
    u_end = 0.97

    for k in range(n_pairs):
        u_base = u_start + (u_end - u_start) * (k / max(1, n_pairs - 1))
        u = float(np.clip(u_base + rng.uniform(-0.007, 0.007), 0.05, 0.985))
        idx = int(round(u * (n_sp - 1)))
        pt = sp[idx]
        p_prev = sp[max(0, idx - 1)]
        p_next = sp[min(n_sp - 1, idx + 1)]
        tang = norm3(p_next - p_prev)
        side = norm3(np.cross(v3(0, 0, 1), tang))
        if float(np.dot(side, side_h)) < 0.0:
            side = -side
        up_loc = norm3(np.cross(tang, side))
        if up_loc[2] < 0.0:
            up_loc = -up_loc

        if dead:
            env = (math.sin(math.pi * (0.10 + 0.88 * u)) ** 0.68) * (1.0 - 0.10 * u)
        else:
            env = (math.sin(math.pi * (0.07 + 0.91 * u)) ** 0.54) * (1.0 - 0.06 * u)

        for sgn in (-1.0, 1.0):
            llen = max(3.6, max_pinna * env * rng.uniform(0.92, 1.08))
            if dead:
                d_mid = norm3(tang * 0.48 + side * (sgn * 0.68) + v3(0, 0, -0.45))
                d_tip = norm3(tang * 0.54 + side * (sgn * 0.52) + v3(0, 0, -0.74))
                q0 = pt
                q1 = pt + d_mid * (llen * 0.52)
                q2 = pt + d_tip * llen
                vb = 0.24 + 0.36 * u + rng.uniform(-0.07, 0.07)
            else:
                # Crisp date-palm V-folded feather pinna: angled forward (~34°) & boldly outward
                v_lift = 0.28 + 0.12 * (1.0 - u)
                fwd_w = 0.48 + 0.18 * u
                out_w = 0.90 - 0.08 * u
                d_mid = norm3(tang * (fwd_w * 0.80) + side * (sgn * out_w) + up_loc * v_lift)
                d_tip = norm3(tang * fwd_w + side * (sgn * (out_w * 0.98)) + up_loc * (v_lift * 0.28) + v3(0, 0, -0.18 - 0.10 * u))
                q0 = pt
                q1 = pt + d_mid * (llen * 0.54)
                q2 = pt + d_tip * llen
                sun_dot = float(np.dot(norm3(q2 - base), sun_dir))
                vb = (
                    0.10
                    + 0.42 * (u ** 0.90)
                    + tier_lift
                    + 0.14 * max(0.0, sun_dot)
                    + rng.uniform(-0.04, 0.04)
                )
            p0_list.append(q0)
            p1_list.append(q1)
            p2_list.append(q2)
            vb_list.append(vb)

    pal = PALM_DEAD_FROND if dead else PALM_FROND_V5
    tip_gain = 0.28 if dead else 0.26
    _put_bezier_strands(
        g,
        np.asarray(p0_list, dtype=np.float32),
        np.asarray(p1_list, dtype=np.float32),
        np.asarray(p2_list, dtype=np.float32),
        pal=pal,
        val_base=np.asarray(vb_list, dtype=np.float32),
        val_tip_gain=tip_gain,
        seed=seed + 17,
        noise_amp=0.12,
    )


def _build_palm(seed: int, trunk_h: float, lean_xy: tuple[float, float], s_bend: tuple[float, float],
                r_base: float, r_top: float, crown_scale: float = 1.0,
                n_dead: int = 11, n_low: int = 9, n_mid: int = 12, n_up: int = 9):
    """Lush 360° multi-tier feathery date palm with dead-frond skirt, shaggy diamond trunk & gnarled roots."""
    rng = np.random.RandomState(seed)
    lx, ly = lean_xy
    sx, sy = s_bend
    reach_est = max(abs(lx), abs(ly)) + 148.0 * crown_scale
    nx = int(max(260, min(410, reach_est * 2 + 28)))
    ny = nx
    nz = int(trunk_h + 125.0 * crown_scale)
    g = Grid(nx, ny, nz)

    # 1) Organic slightly-curving fibrous palm trunk centerline
    pts = [
        v3(0, 0, 0),
        v3(lx * 0.16 + sx * 0.55, ly * 0.16 + sy * 0.55, trunk_h * 0.24),
        v3(lx * 0.46 + sx, ly * 0.46 + sy, trunk_h * 0.52),
        v3(lx * 0.78 - sx * 0.20, ly * 0.78 - sy * 0.20, trunk_h * 0.78),
        v3(lx, ly, trunk_h),
    ]
    rads = [r_base * 1.08, r_base * 0.90, (r_base + r_top) * 0.49, r_top * 1.02, r_top * 1.08]
    sp, sr = _catmull(np.array(pts, dtype=np.float32), np.array(rads, dtype=np.float32), 0.85)

    diffs = np.diff(sp, axis=0, prepend=sp[:1])
    arc = np.cumsum(np.linalg.norm(diffs, axis=1))

    # Shaggy, rough, diamond-scaled fibrous bark cross-section sweep
    pad_r = int(math.ceil(r_base * 1.85)) + 5
    gx_off = np.arange(-pad_r, pad_r + 1)
    OX, OY = np.meshgrid(gx_off, gx_off, indexing="ij")
    OX_f = OX.ravel().astype(np.float32)
    OY_f = OY.ravel().astype(np.float32)
    OR = np.hypot(OX_f, OY_f)
    OA = np.arctan2(OY_f, OX_f)

    for idx in range(len(sp)):
        p = sp[idx]
        s = float(arc[idx])
        t = idx / max(1, len(sp) - 1)
        foot = 1.0 + 0.46 * max(0.0, 1.0 - s / 28.0) ** 1.85
        d1 = np.cos(7.0 * OA + s * 0.34 + seed * 0.7)
        d2 = np.cos(7.0 * OA - s * 0.34 - seed * 0.4)
        diamond = np.maximum(0.0, d1 * d2)
        ledge_p = (s % 5.8) / 5.8
        ledge = 0.90 + 0.18 * (ledge_p ** 1.4)
        rough = 1.0 + 0.10 * np.cos(11.0 * OA + int(s // 3) * 1.9 + seed)
        rmax = float(sr[idx] * foot) * ledge * rough * (0.94 + 0.24 * diamond)
        m = OR <= rmax
        if not m.any():
            continue
        iz = int(math.floor(p[2]))
        cx, cy = int(round(p[0])), int(round(p[1]))
        ijk = np.stack([OX.ravel()[m] + cx, OY.ravel()[m] + cy, np.full(int(m.sum()), iz, dtype=np.int32)], axis=1)
        pos = ijk.astype(np.float32) + 0.5
        n_bark = noise3(pos, 3.6, seed + 5)
        n_fiber = noise3(pos * np.array([1.2, 1.2, 0.35], dtype=np.float32), 2.8, seed + 6)
        groove = -0.22 if ledge_p < 0.22 else 0.0
        shade = 0.26 + 0.32 * diamond[m] + 0.22 * n_bark + 0.16 * n_fiber + 0.08 * t + groove
        shade -= 0.14 * max(0.0, 1.0 - s / 24.0)
        g._put(ijk, pick(PALM_BARK_V5, np.clip(shade, 0.0, 1.0)), MAT_CLOTH)

    # Protruding shaggy diamond petiole-stub shards all along trunk silhouette
    n_stubs = int(round(trunk_h * 0.36))
    for k in range(n_stubs):
        idx = rng.randint(max(2, int(len(sp) * 0.08)), len(sp) - 2)
        p = sp[idx]
        r_loc = float(sr[idx])
        a = rng.uniform(0, 2 * math.pi)
        d_out = v3(math.cos(a), math.sin(a), 0.0)
        q0 = p + d_out * (r_loc * 0.85)
        q1 = p + d_out * (r_loc + rng.uniform(2.0, 3.8)) + v3(0, 0, rng.uniform(0.8, 2.4))
        g.fine_twig(
            [q0, q1],
            lambda pos, t, k=k: pick(PALM_BARK_V5, np.clip(0.30 + 0.50 * t + 0.20 * (noise3(pos, 2.5, seed + 30 + k) - 0.5), 0, 1)),
            rads=[0.95, 0.55], smooth=False,
        )

    # 2) 7 Gnarled shallow surface roots flaring naturally into the desert sand (NO artificial gravel disc!)
    n_roots = 7
    for k in range(n_roots):
        a = k / n_roots * 2 * math.pi + rng.uniform(-0.24, 0.24)
        d = v3(math.cos(a), math.sin(a), 0.0)
        side_r = v3(-d[1], d[0], 0.0)
        rlen = r_base * rng.uniform(2.1, 2.8)
        bend = rng.uniform(-0.28, 0.28)
        rp0 = d * (r_base * 0.65) + v3(0, 0, rng.uniform(11.0, 15.0))
        rp1 = d * (rlen * 0.48) + side_r * (bend * rlen * 0.25) + v3(0, 0, rng.uniform(4.5, 6.8))
        rp2 = d * (rlen * 0.82) + side_r * (bend * rlen * 0.45) + v3(0, 0, rng.uniform(1.8, 3.2))
        rp3 = d * rlen + side_r * (bend * rlen * 0.55) + v3(0, 0, 0.8)
        g.stroke(
            [rp0, rp1, rp2, rp3],
            [r_base * 0.30, r_base * 0.22, r_base * 0.14, 1.1],
            lambda pos, t, k=k: pick(PALM_BARK_V5, np.clip(0.18 + 0.46 * noise3(pos, 3.0, seed + 80 + k) + 0.16 * (1.0 - t), 0, 1)),
            smooth=True, step=0.65,
        )
        if k % 2 == 0:
            fa = a + rng.choice([-1.0, 1.0]) * rng.uniform(0.35, 0.65)
            fd = v3(math.cos(fa), math.sin(fa), 0.0)
            fp1 = rp1 + fd * (r_base * rng.uniform(0.75, 1.15)) + v3(0, 0, -rp1[2] + 0.9)
            g.fine_twig(
                [rp1, (rp1 + fp1) * 0.5 + v3(0, 0, 0.8), fp1],
                lambda pos, t, k=k: pick(PALM_BARK_V5, np.clip(0.20 + 0.44 * noise3(pos, 2.8, seed + 95 + k), 0, 1)),
                rads=[1.8, 1.1, 0.65], smooth=True,
            )

    crown = sp[-1].copy()

    # Compact fibrous dark-brown crown heart tucked deep inside frond bases
    g.blob(
        crown + v3(0, 0, 3),
        (r_top * 1.18, r_top * 1.18, 9.0 * crown_scale),
        lambda pos, rel: pick(PALM_BARK_V5, np.clip(0.16 + 0.40 * noise3(pos, 3.0, seed + 9) + 0.18 * rel[:, 2], 0, 1)),
        amp=0.22, seed=seed + 11,
    )

    # 3) Hanging dried warm tan-brown dead-frond skirt clearly visible beneath live green crown (ref_palm.jpg!)
    a_dead0 = rng.uniform(0, 2 * math.pi)
    for k in range(n_dead):
        a = a_dead0 + k / n_dead * 2 * math.pi + rng.uniform(-0.14, 0.14)
        _feathery_palm_frond(
            g, crown + v3(0, 0, rng.uniform(-10.0, -3.0)), a,
            length=rng.uniform(32.0, 44.0) * crown_scale,
            peak_z=rng.uniform(2.0, 7.0) * crown_scale,
            tip_z=-rng.uniform(56.0, 76.0) * crown_scale,
            max_pinna=rng.uniform(11.0, 14.5) * crown_scale,
            n_pairs=19,
            seed=seed + 50 + k * 7,
            dead=True,
        )

    # 4) Tier 1: Lower older green fronds arching out & gracefully downward (with windows showing dead skirt!)
    a0 = rng.uniform(0, 2 * math.pi)
    for k in range(n_low):
        a = a0 + k / n_low * 2 * math.pi + rng.uniform(-0.13, 0.13)
        _feathery_palm_frond(
            g, crown + v3(0, 0, rng.uniform(-1.0, 3.0)), a,
            length=rng.uniform(86.0, 102.0) * crown_scale,
            peak_z=rng.uniform(16.0, 26.0) * crown_scale,
            tip_z=-rng.uniform(44.0, 60.0) * crown_scale,
            max_pinna=rng.uniform(21.0, 25.0) * crown_scale,
            n_pairs=int(round(27 * (0.80 + 0.20 * crown_scale))),
            seed=seed + 120 + k * 7,
            tier_lift=-0.10,
        )

    # 5) Tier 2: HUGE wide-arching graceful feather fronds sweeping broadly outward in 360° (ref_palm.jpg star!)
    a1 = a0 + math.pi / n_mid
    for k in range(n_mid):
        a = a1 + k / n_mid * 2 * math.pi + rng.uniform(-0.11, 0.11)
        _feathery_palm_frond(
            g, crown + v3(0, 0, rng.uniform(5.0, 9.0)), a,
            length=rng.uniform(106.0, 126.0) * crown_scale,
            peak_z=rng.uniform(38.0, 52.0) * crown_scale,
            tip_z=rng.uniform(-14.0, 10.0) * crown_scale,
            max_pinna=rng.uniform(24.0, 28.0) * crown_scale,
            n_pairs=int(round(32 * (0.80 + 0.20 * crown_scale))),
            seed=seed + 240 + k * 7,
            tier_lift=0.05,
        )

    # 6) Tier 3: Bold young starburst fronds shooting steeply UPWARD-and-OUTWARD from crown heart!
    a2 = a1 + 0.38
    for k in range(n_up):
        a = a2 + k / n_up * 2 * math.pi + rng.uniform(-0.14, 0.14)
        is_inner = (k % 3 == 0)
        _feathery_palm_frond(
            g, crown + v3(0, 0, rng.uniform(10.0, 14.0)), a,
            length=rng.uniform(56.0, 74.0 if is_inner else 92.0) * crown_scale,
            peak_z=rng.uniform(76.0 if is_inner else 62.0, 92.0 if is_inner else 80.0) * crown_scale,
            tip_z=rng.uniform(72.0 if is_inner else 54.0, 88.0 if is_inner else 74.0) * crown_scale,
            max_pinna=rng.uniform(18.0, 22.0) * crown_scale,
            n_pairs=int(round(25 * (0.80 + 0.20 * crown_scale))),
            seed=seed + 380 + k * 7,
            tier_lift=0.14,
        )
    return g


def palm_tall_a():
    """Tall stately date palm (~300v) with massive 32-frond starburst feathery crown & dead-frond skirt."""
    return _build_palm(
        seed=101, trunk_h=204, lean_xy=(10, -6), s_bend=(-6, 5),
        r_base=16.0, r_top=10.8, crown_scale=1.00,
        n_dead=12, n_low=9, n_mid=13, n_up=10,
    )


def palm_tall_b():
    """Stout curving tall date palm (~280v) with 31-frond starburst feathery crown & shaggy trunk."""
    return _build_palm(
        seed=102, trunk_h=188, lean_xy=(-12, -7), s_bend=(8, 6),
        r_base=16.6, r_top=11.2, crown_scale=0.96,
        n_dead=11, n_low=9, n_mid=13, n_up=9,
    )


def palm_med():
    """Medium wind-leaning date palm (~224v) with 30-frond starburst feathery crown & dead-frond skirt."""
    return _build_palm(
        seed=103, trunk_h=142, lean_xy=(16, 10), s_bend=(-6, -4),
        r_base=13.8, r_top=9.5, crown_scale=0.83,
        n_dead=10, n_low=9, n_mid=12, n_up=9,
    )


def palm_short():
    """Compact lush young date palm (~170v) with 28-frond starburst feathery crown & shaggy trunk."""
    return _build_palm(
        seed=104, trunk_h=96, lean_xy=(-8, 7), s_bend=(4, -3),
        r_base=11.8, r_top=8.4, crown_scale=0.71,
        n_dead=9, n_low=8, n_mid=12, n_up=8,
    )


# ---------------------------------------------------------------------------------------
# 2. JOSHUA TREES (joshua_a, joshua_b) — V5 Botanical Rebuild
#    Sprawling gnarled surface roots, deeply fissured craggy warm-umber bark, bare broken
#    dead stubs, shaggy tan-ochre collars & wide razor-spikey dusty-sage dagger starbursts
#    (matching ref_joshua.jpg).
# ---------------------------------------------------------------------------------------
def _joshua_craggy_limb(g: Grid, pts: list[np.ndarray], r0: float, r1: float, seed: int,
                        dead_tip: bool = False):
    """Deeply fissured, jagged, flaky-bark Joshua tree trunk/limb/root (NOT smooth tubes!)."""
    rng = np.random.RandomState(seed)
    pts_arr = np.asarray(pts, dtype=np.float32)
    rads = np.linspace(r0, r1, len(pts_arr), dtype=np.float32)
    sp, sr = _densify(pts_arr, rads, 0.72)
    n_sp = len(sp)
    if n_sp < 2:
        return

    diffs = np.diff(sp, axis=0, prepend=sp[:1])
    arc = np.cumsum(np.linalg.norm(diffs, axis=1))

    max_r = float(max(r0, r1))
    pad = int(math.ceil(max_r * 1.48)) + 3
    ug = np.arange(-pad, pad + 1)
    UG, VG = np.meshgrid(ug, ug, indexing="ij")
    UF = UG.ravel().astype(np.float32)
    VF = VG.ravel().astype(np.float32)
    RG = np.hypot(UF, VF)
    AG = np.arctan2(VF, UF)

    # Persistent parallel-transport frame along the crooked limb
    t0 = norm3(sp[1] - sp[0])
    ref = v3(0, 0, 1) if abs(t0[2]) < 0.85 else v3(1, 0, 0)
    u_ax = norm3(np.cross(t0, ref))
    v_ax = norm3(np.cross(t0, u_ax))

    for idx in range(n_sp):
        p = sp[idx]
        p_prev = sp[max(0, idx - 1)]
        p_next = sp[min(n_sp - 1, idx + 1)]
        tang = norm3(p_next - p_prev)
        u_ax = norm3(u_ax - tang * float(np.dot(u_ax, tang)))
        v_ax = norm3(np.cross(tang, u_ax))

        s = float(arc[idx])
        t = idx / max(1, n_sp - 1)
        r_loc = float(sr[idx])
        if dead_tip and t > 0.78:
            # Splintered ragged broken deadwood end
            r_loc *= max(0.32, 1.0 - (t - 0.78) * 2.8)

        # Deep vertical/spiral bark fissures + stepped angular bark flakes
        fiss = 0.20 * np.cos(6.0 * AG + s * 0.08 + seed * 0.7) + 0.12 * np.cos(11.0 * AG - s * 0.05 + seed)
        # Quantized 2-voxel bark chunk step along arc length for authentic jagged voxel bark scales
        s_q = math.floor(s / 2.6) * 2.6
        flake_ang = 0.16 * np.sin(5.0 * AG + s_q * 0.65 + seed)
        r_lim = r_loc * (0.88 + fiss + flake_ang)
        m = RG <= np.maximum(0.85, r_lim)
        if not m.any():
            continue

        pts_w = p[None, :] + u_ax[None, :] * UF[m, None] + v_ax[None, :] * VF[m, None]
        ijk = np.floor(pts_w).astype(np.int32)
        pm = ijk.astype(np.float32) + 0.5
        # Quantized bark-flake shading + deep dark vertical fissure crevices
        q_pos = np.floor(pm / 2.0) * 2.0
        n_flake = noise3(q_pos, 4.5, seed + 3)
        n_fine = noise3(pm, 2.4, seed + 5)
        f_m = fiss[m]
        deep_crevice = (f_m < -0.14).astype(np.float32)
        shade = 0.18 + 0.36 * n_flake + 0.22 * n_fine + 0.30 * np.clip((f_m + 0.25) / 0.50, 0.0, 1.0) - 0.24 * deep_crevice + 0.08 * t
        g._put(ijk, pick(JOSHUA_BARK_V5, np.clip(shade, 0.0, 1.0)), MAT_CLOTH)

    # Scatter jagged protruding 1-2 voxel shaggy bark flake splinters along trunk & main branches
    if max_r >= 3.2:
        n_chips = max(4, int(round(float(arc[-1]) * 0.42)))
        for k in range(n_chips):
            idx = rng.randint(1, n_sp - 1)
            p = sp[idx]
            r_loc = float(sr[idx])
            a = rng.uniform(0, 2 * math.pi)
            d_rad = norm3(v3(math.cos(a), math.sin(a), rng.uniform(-0.35, 0.45)))
            q0 = p + d_rad * (r_loc * 0.72)
            q1 = p + d_rad * (r_loc + rng.uniform(1.0, 2.4)) + v3(0, 0, rng.uniform(-1.5, 1.5))
            g.fine_twig(
                [q0, q1],
                lambda pos, tt, k=k: pick(JOSHUA_BARK_V5, np.clip(0.20 + 0.48 * noise3(pos, 2.2, seed + 40 + k) + 0.18 * tt, 0, 1)),
                rads=[0.78, 0.55], smooth=False,
            )


def _joshua_rosette(g: Grid, tip: np.ndarray, axis: np.ndarray, scale: float, seed: int):
    """Shaggy tan-ochre dried-leaf collar + huge wide-spreading 3D starburst of 38-42 dusty-sage daggers."""
    rng = np.random.RandomState(seed)
    ax = norm3(axis)
    ref = v3(1, 0, 0) if abs(ax[0]) < 0.8 else v3(0, 1, 0)
    u = norm3(np.cross(ax, ref))
    v = norm3(np.cross(ax, u))

    # 1) Shaggy tan-ochre dried-leaf collar hanging downward around the upper branch neck
    collar_c = tip - ax * (5.6 * scale)
    g.blob(
        collar_c, (4.0 * scale, 4.0 * scale, 5.0 * scale),
        lambda pos, rel: pick(JOSHUA_COLLAR_V5, np.clip(0.24 + 0.50 * noise3(pos, 2.4, seed + 1), 0, 1)),
        amp=0.32, seed=seed + 1, nscale=3.0,
    )
    n_dead = 20
    for k in range(n_dead):
        phi = k / n_dead * 2 * math.pi + rng.uniform(-0.16, 0.16)
        rdir = u * math.cos(phi) + v * math.sin(phi)
        dlen = rng.uniform(8.5, 14.0) * scale
        dp0 = collar_c + rdir * (1.6 * scale) + ax * (3.0 * scale)
        dp1 = collar_c + rdir * (dlen * 0.44) - ax * (dlen * 0.45)
        dp2 = collar_c + rdir * (dlen * 0.52) - ax * (dlen * 0.98)
        g.fine_twig(
            [dp0, dp1, dp2],
            lambda pos, tt, k=k: pick(JOSHUA_COLLAR_V5, np.clip(0.22 + 0.64 * tt + 0.18 * (noise3(pos, 2.2, seed + 30 + k) - 0.5), 0, 1)),
            rads=[0.90, 0.58, 0.55], smooth=True,
        )

    # 2) Tight dark dusty-olive central heart anchoring every dagger blade
    g.blob(
        tip, (3.1 * scale, 3.1 * scale, 3.1 * scale),
        lambda pos, rel: pick(JOSHUA_DAGGER_V5, np.clip(0.05 + 0.16 * noise3(pos, 2.0, seed + 2), 0, 1)),
        amp=0.14, seed=seed + 2,
    )

    # 3) HUGE, FIERCE, WIDE-SPREADING 3D STARBURST of 42 LONG STRAIGHT NEEDLE-SHARP DAGGER BLADES!
    #    Each blade: 16-27v long, tapering cleanly from bold 2v base -> razor-sharp 1v tip!
    rings = [
        # (count, theta_lo, theta_hi, len_lo, len_hi)
        (6,  0.14, 0.48, 20.0, 26.0),
        (12, 0.56, 1.12, 21.0, 27.5),
        (14, 1.20, 1.72, 19.0, 25.5),
        (10, 1.78, 2.18, 15.0, 20.0),
    ]
    blade_idx = 0
    for count, th_lo, th_hi, l_lo, l_hi in rings:
        phi0 = rng.uniform(0, 2 * math.pi)
        for k in range(count):
            blade_idx += 1
            phi = phi0 + k / count * 2 * math.pi + rng.uniform(-0.13, 0.13)
            theta = rng.uniform(th_lo, th_hi)
            bdir = norm3(ax * math.cos(theta) + (u * math.cos(phi) + v * math.sin(phi)) * math.sin(theta))
            blen = rng.uniform(l_lo, l_hi) * scale
            p0 = tip + bdir * (1.0 * scale)
            p1 = tip + bdir * (blen * 0.28)
            p2 = tip + bdir * (blen * 0.50)
            p3 = tip + bdir * blen

            def blade_col(pos, tt, bi=blade_idx):
                n = noise3(pos, 2.6, seed + bi * 5)
                return pick(JOSHUA_DAGGER_V5, np.clip(0.05 + 0.87 * (tt ** 0.86) + 0.14 * (n - 0.5), 0.0, 1.0))

            # Clean 2v base tapering sharply to strictly 1-voxel razor dagger blade over outer 60%!
            g.fine_twig([p0, p1, p2, p3], blade_col, rads=[1.05, 0.78, 0.55, 0.55], smooth=False)


def _joshua_sprawling_roots(g: Grid, p_base: np.ndarray, n_roots: int, seed: int):
    """5-6 long twisted gnarled surface roots crawling outward across z=0..8 (NO pebble disc!)."""
    rng = np.random.RandomState(seed)
    a0 = rng.uniform(0, 2 * math.pi)
    for k in range(n_roots):
        a = a0 + k / n_roots * 2 * math.pi + rng.uniform(-0.26, 0.26)
        d = v3(math.cos(a), math.sin(a), 0.0)
        sd = v3(-d[1], d[0], 0.0)
        rlen = rng.uniform(28.0, 42.0)
        w1 = rng.uniform(-5.5, 5.5)
        w2 = rng.uniform(-7.5, 7.5)
        rp0 = p_base + d * 4.0 + v3(0, 0, rng.uniform(11.0, 16.0))
        rp1 = p_base + d * (rlen * 0.36) + sd * w1 + v3(0, 0, rng.uniform(4.2, 6.8))
        rp2 = p_base + d * (rlen * 0.72) + sd * w2 + v3(0, 0, rng.uniform(1.8, 3.2))
        rp3 = p_base + d * rlen + sd * (w2 * 1.15) + v3(0, 0, 0.8)
        _joshua_craggy_limb(g, [rp0, rp1, rp2, rp3], 4.6, 1.2, seed=seed + 10 + k * 3, dead_tip=True)
        # Forked gnarled secondary root finger on longer roots
        if k % 2 == 0:
            fa = a + rng.choice([-1.0, 1.0]) * rng.uniform(0.38, 0.72)
            fd = v3(math.cos(fa), math.sin(fa), 0.0)
            fp1 = rp1 + fd * rng.uniform(10.0, 16.0) + v3(0, 0, -rp1[2] + 1.0)
            _joshua_craggy_limb(g, [rp1, (rp1 + fp1) * 0.5 + v3(0, 0, 1.0), fp1], 2.4, 0.9, seed=seed + 50 + k, dead_tip=True)


def joshua_a():
    """Dramatic wide-forked sculptural Joshua tree (~218v) matching ref_joshua.jpg silhouette:
    sprawling gnarled roots, leaning fissured trunk, 7 wide razor-spikey rosettes & 3 bare dead stubs."""
    g = Grid(276, 276, 256)
    p_base = v3(0, 0, 0) + ISO_R * 12

    # 1) 6 Sprawling gnarled surface roots crawling along the desert sand
    _joshua_sprawling_roots(g, p_base, n_roots=6, seed=150)

    # 2) Leaning twisted craggy lower trunk -> primary fork
    p_k1 = p_base - ISO_R * 6 + ISO_F * 3 + v3(0, 0, 32)
    p_fork = p_base - ISO_R * 18 + ISO_F * 4 + v3(0, 0, 66)
    _joshua_craggy_limb(g, [p_base + v3(0, 0, 2), p_k1, p_fork], 10.6, 7.6, seed=151)

    rosettes = []

    # 3) Main Left-Center Ascending Crooked Trunk (matching ref_joshua.jpg)
    m1 = p_fork - ISO_R * 16 + ISO_F * 2 + v3(0, 0, 34)
    m2 = m1 + ISO_R * 4 - ISO_F * 6 + v3(0, 0, 38)
    m3 = m2 - ISO_R * 6 - ISO_F * 4 + v3(0, 0, 42)
    _joshua_craggy_limb(g, [p_fork, m1, m2, m3], 7.4, 4.4, seed=160)

    # Twin high crown rosettes at top of main trunk (like ref_joshua.jpg apex pair!)
    top_a = m3 - ISO_R * 14 + ISO_F * 6 + v3(0, 0, 14)
    _joshua_craggy_limb(g, [m3 - v3(0, 0, 12), top_a], 4.2, 3.0, seed=161)
    rosettes.append((top_a, norm3(-ISO_R * 0.45 + v3(0, 0, 0.90)), 1.02))

    top_b = m3 + ISO_R * 2 - ISO_F * 2 + v3(0, 0, 16)
    _joshua_craggy_limb(g, [m3, top_b], 4.4, 3.2, seed=162)
    rosettes.append((top_b, norm3(v3(0.05, 0.05, 1.0)), 1.12))

    # Right-upper side sub-branch off main trunk
    top_r = m2 + ISO_R * 24 - ISO_F * 8 + v3(0, 0, 30)
    _joshua_craggy_limb(g, [m2, m2 + ISO_R * 12 - ISO_F * 4 + v3(0, 0, 12), top_r], 4.5, 3.0, seed=163)
    rosettes.append((top_r, norm3(ISO_R * 0.42 + v3(0, 0, 0.90)), 0.98))

    # 4) Far-Left Crooked Elbow Branch + BARE BROKEN UPWARD DEAD STUB!
    l1 = m1 - ISO_R * 28 + ISO_F * 4 + v3(0, 0, 12)
    l2 = l1 - ISO_R * 26 + ISO_F * 8 + v3(0, 0, 22)
    _joshua_craggy_limb(g, [m1, l1, l2], 5.6, 3.4, seed=164)
    rosettes.append((l2, norm3(-ISO_R * 0.65 + v3(0, 0, 0.78)), 1.12))

    # Bare broken dead stub poking upward off the left elbow (signature ref_joshua.jpg detail!)
    l_stub = l1 - ISO_R * 4 - ISO_F * 4 + v3(0, 0, 18)
    _joshua_craggy_limb(g, [l1, l1 - ISO_R * 2 + v3(0, 0, 9), l_stub], 3.4, 1.5, seed=165, dead_tip=True)

    # 5) Lower-Left Forward Twin-Rosette Crooked Limb
    lf1 = m1 - ISO_R * 16 + ISO_F * 20 + v3(0, 0, -14)
    lf2 = lf1 - ISO_R * 16 + ISO_F * 14 + v3(0, 0, -8)
    _joshua_craggy_limb(g, [m1, lf1, lf2], 5.0, 3.2, seed=166)
    rosettes.append((lf2, norm3(-ISO_R * 0.55 + ISO_F * 0.48 + v3(0, 0, 0.55)), 1.04))

    lf_b = lf1 + ISO_R * 4 + ISO_F * 18 + v3(0, 0, -12)
    _joshua_craggy_limb(g, [lf1, lf_b], 3.8, 2.8, seed=167)
    rosettes.append((lf_b, norm3(ISO_F * 0.72 + v3(0, 0, 0.58)), 0.94))

    # 6) Dramatic Wide-Right Crooked Limb -> splits into 2 BARE DEAD STUBS + Far-Right Starburst!
    r1 = p_fork + ISO_R * 26 - ISO_F * 6 + v3(0, 0, 26)
    r2 = r1 + ISO_R * 16 - ISO_F * 10 + v3(0, 0, 24)
    r3 = r2 + ISO_R * 32 - ISO_F * 2 + v3(0, 0, 8)
    _joshua_craggy_limb(g, [p_fork, r1, r2, r3], 6.4, 3.4, seed=168)
    rosettes.append((r3, norm3(ISO_R * 0.78 + v3(0, 0, 0.62)), 1.14))

    # Bare downward-hooked crooked dead branch beneath right limb (exact ref_joshua.jpg detail!)
    rd1 = r1 + ISO_R * 22 + ISO_F * 10 + v3(0, 0, 8)
    rd2 = rd1 + ISO_R * 10 + ISO_F * 6 + v3(0, 0, -12)
    _joshua_craggy_limb(g, [r1, rd1, rd2], 4.2, 1.5, seed=169, dead_tip=True)

    # Short bare jagged upward stub on right elbow
    ru_stub = r2 + ISO_R * 10 - ISO_F * 8 + v3(0, 0, 18)
    _joshua_craggy_limb(g, [r2, ru_stub], 3.2, 1.4, seed=170, dead_tip=True)

    for i, (tp, ax, sc) in enumerate(rosettes):
        _joshua_rosette(g, tp, ax, sc, seed=180 + i * 13)
    return g


def joshua_b():
    """Asymmetric crooked wind-swept Joshua tree (~190v): 5 sprawling gnarled roots,
    opposite lean, 6 wide dusty-sage razor starbursts & 2 bare broken dead stubs."""
    g = Grid(256, 256, 234)
    p_base = v3(0, 0, 0) - ISO_R * 10

    _joshua_sprawling_roots(g, p_base, n_roots=5, seed=190)

    # Leaning crooked trunk leaning toward screen-right
    p_k1 = p_base + ISO_R * 8 - ISO_F * 3 + v3(0, 0, 30)
    p_fork = p_base + ISO_R * 18 + ISO_F * 2 + v3(0, 0, 62)
    _joshua_craggy_limb(g, [p_base + v3(0, 0, 2), p_k1, p_fork], 10.2, 7.2, seed=191)

    rosettes = []

    # 1) High Right-Leaning Main Stem -> forks into 2 tall crown starbursts + bare stub
    r1 = p_fork + ISO_R * 14 - ISO_F * 8 + v3(0, 0, 36)
    r2 = r1 - ISO_R * 4 - ISO_F * 6 + v3(0, 0, 42)
    _joshua_craggy_limb(g, [p_fork, r1, r2], 6.8, 4.2, seed=200)

    ra = r2 - ISO_R * 16 + ISO_F * 4 + v3(0, 0, 26)
    _joshua_craggy_limb(g, [r2, ra], 4.2, 3.0, seed=201)
    rosettes.append((ra, norm3(-ISO_R * 0.35 + v3(0, 0, 0.94)), 1.06))

    rb = r2 + ISO_R * 20 - ISO_F * 6 + v3(0, 0, 22)
    _joshua_craggy_limb(g, [r2, r2 + ISO_R * 10 + v3(0, 0, 10), rb], 4.2, 3.0, seed=202)
    rosettes.append((rb, norm3(ISO_R * 0.48 + v3(0, 0, 0.86)), 1.10))

    # Far-right low sweeping arm + bare dead fork stub
    ro1 = r1 + ISO_R * 28 + ISO_F * 12 + v3(0, 0, 10)
    ro2 = ro1 + ISO_R * 18 + ISO_F * 10 + v3(0, 0, 14)
    _joshua_craggy_limb(g, [r1, ro1, ro2], 5.0, 3.1, seed=203)
    rosettes.append((ro2, norm3(ISO_R * 0.65 + ISO_F * 0.35 + v3(0, 0, 0.68)), 1.02))

    # Bare dead stub jutting down-right off ro1
    _joshua_craggy_limb(g, [ro1, ro1 + ISO_R * 12 + ISO_F * 16 + v3(0, 0, -10)], 3.2, 1.4, seed=204, dead_tip=True)

    # 2) Dramatic Sweeping Left Limb -> wide left starburst + lower front starburst + bare upward stub
    l1 = p_fork - ISO_R * 26 + ISO_F * 6 + v3(0, 0, 20)
    l2 = l1 - ISO_R * 28 - ISO_F * 4 + v3(0, 0, 28)
    _joshua_craggy_limb(g, [p_fork, l1, l2], 6.0, 3.3, seed=205)
    rosettes.append((l2, norm3(-ISO_R * 0.68 + v3(0, 0, 0.74)), 1.10))

    # Bare broken upward stub off left limb elbow
    _joshua_craggy_limb(g, [l1, l1 - ISO_R * 6 - ISO_F * 8 + v3(0, 0, 24)], 3.6, 1.5, seed=206, dead_tip=True)

    # Lower front-left rosette branch
    lf = l1 - ISO_R * 12 + ISO_F * 24 + v3(0, 0, -8)
    _joshua_craggy_limb(g, [l1, lf], 4.2, 2.9, seed=207)
    rosettes.append((lf, norm3(-ISO_R * 0.35 + ISO_F * 0.70 + v3(0, 0, 0.62)), 0.96))

    # Central-front mid accent branch
    cf = p_fork + ISO_R * 6 + ISO_F * 26 + v3(0, 0, 22)
    _joshua_craggy_limb(g, [p_fork, p_fork + ISO_F * 14 + v3(0, 0, 10), cf], 4.4, 3.0, seed=208)
    rosettes.append((cf, norm3(ISO_F * 0.55 + v3(0, 0, 0.82)), 0.96))

    for i, (tp, ax, sc) in enumerate(rosettes):
        _joshua_rosette(g, tp, ax, sc, seed=215 + i * 13)
    return g


# ---------------------------------------------------------------------------------------
# 3. CLASSIC SAGUARO (saguaro_a) — V5 Botanical Rebuild
#    Majestic 3D 4-arm specimen (~180v = 1.30x hero), 16-18 fine deep architectural pleats,
#    dusty cool-sage skin with weathered woody base, dense halo of 1v pale ivory spines,
#    and signature creamy-white trumpet blossom crowns on EVERY apex (matching ref_saguaro.jpg).
# ---------------------------------------------------------------------------------------
def _saguaro_blossom_crown(g: Grid, apex: np.ndarray, r_crown: float, n_buds: int, seed: int):
    """Sculpted cluster of pale creamy-ivory/warm-blond trumpet blossom buds crowning a saguaro apex."""
    rng = np.random.RandomState(seed)

    # Subtle felty pale-blond floral cushion right on the rounded apex cap
    g.blob(
        apex + v3(0, 0, -0.5),
        (r_crown * 0.62, r_crown * 0.62, 2.2),
        lambda p, r: pick(SAGUARO_BLOOM, np.clip(0.18 + 0.40 * noise3(p, 2.0, seed), 0.0, 1.0)),
        amp=0.16, seed=seed,
    )

    def _trumpet_bud(center: np.ndarray, axis: np.ndarray, rad: float, height: float, bseed: int):
        ax = norm3(axis)
        ref = v3(1, 0, 0) if abs(ax[0]) < 0.8 else v3(0, 1, 0)
        u = norm3(np.cross(ax, ref))
        v = norm3(np.cross(ax, u))
        # Narrow calyx base flaring into a sculpted trumpet cup
        pad = int(math.ceil(rad + height)) + 2
        x0, x1 = int(math.floor(center[0] - pad)), int(math.ceil(center[0] + pad))
        y0, y1 = int(math.floor(center[1] - pad)), int(math.ceil(center[1] + pad))
        z0, z1 = max(0, int(math.floor(center[2] - pad))), int(math.ceil(center[2] + pad))
        X, Y, Z = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1), np.arange(z0, z1 + 1), indexing="ij")
        pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1).astype(np.float32) + 0.5
        rel = pos - center[None, :]
        lh = rel @ ax
        lu = rel @ u
        lv = rel @ v
        lr = np.hypot(lu, lv)
        ang = np.arctan2(lv, lu)

        t = np.clip(lh / max(1.0, height), 0.0, 1.0)
        # Flared trumpet silhouette with 6 scalloped creamy petal notches along top rim
        scallop = 1.0 + 0.16 * (t ** 1.4) * np.cos(6.0 * ang + bseed)
        r_out = rad * (0.58 + 0.44 * (t ** 0.72)) * scallop
        # Open top cup dimple inside rim
        r_in = rad * 0.46 * np.clip((t - 0.55) / 0.45, 0.0, 1.0)
        m = (lh >= -0.8) & (lh <= height + 0.4 * np.cos(6.0 * ang + bseed)) & (lr <= r_out) & ~((t > 0.65) & (lr < r_in))
        if m.any():
            ijk = np.stack([X.ravel()[m], Y.ravel()[m], Z.ravel()[m]], axis=1).astype(np.int32)
            pm = pos[m]
            tm = t[m]
            n = noise3(pm, 2.0, bseed)
            val = np.clip(0.12 + 0.76 * tm + 0.18 * (n - 0.5), 0.0, 1.0)
            g._put(ijk, pick(SAGUARO_BLOOM, val), MAT_CLOTH)

        # Warm pale-gold stamen button nestled inside trumpet cup
        g.blob(
            center + ax * (height * 0.68),
            (max(1.0, rad * 0.36), max(1.0, rad * 0.36), max(0.9, rad * 0.30)),
            lambda p, r: pick(SAGUARO_BLOOM_CORE, np.clip(0.25 + 0.45 * r[:, 2] + 0.30 * noise3(p, 1.8, bseed + 5), 0, 1)),
            amp=0.10, seed=bseed + 5,
        )

    # Outer ring of tilted creamy-ivory trumpet buds crowning the dome perimeter
    b_sc = max(0.46, min(1.0, r_crown / 8.8))
    a0 = rng.uniform(0, 2 * math.pi)
    for k in range(n_buds):
        a = a0 + k / n_buds * 2 * math.pi + rng.uniform(-0.14, 0.14)
        rr = r_crown * rng.uniform(0.44, 0.62)
        bpos = apex + v3(math.cos(a) * rr, math.sin(a) * rr, rng.uniform(-0.4, 0.4))
        bax = norm3(v3(math.cos(a) * 0.54, math.sin(a) * 0.54, 1.0))
        _trumpet_bud(bpos, bax, rad=rng.uniform(2.5, 3.1) * b_sc, height=rng.uniform(4.8, 6.2) * b_sc, bseed=seed + 10 + k * 7)

    # Central erect creamy blossom bud right at apex center
    _trumpet_bud(apex + v3(0, 0, 0.6), v3(0, 0, 1), rad=2.9 * b_sc, height=5.4 * b_sc, bseed=seed + 99)


def _saguaro_trunk(g: Grid, z1: float, radius: float = 17.4, n_ribs: int = 18, seed: int = 221):
    """Tall 18-pleat architectural dusty-sage saguaro main column with woody base & dense 1v spine halo."""
    rng = np.random.RandomState(seed)
    pad = int(math.ceil(radius * 1.25)) + 4
    X, Y, Z = np.meshgrid(np.arange(-pad, pad + 1), np.arange(-pad, pad + 1), np.arange(0, int(math.ceil(z1)) + 2), indexing="ij")
    pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1).astype(np.float32) + 0.5
    dx, dy, z = pos[:, 0], pos[:, 1], pos[:, 2]
    r = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)

    t = np.clip(z / max(1.0, z1), 0.0, 1.0)
    # Slight natural water-column taper: subtly narrower at soil base, gently full through upper-mid trunk
    taper = 0.85 + 0.15 * np.minimum(1.0, t * 3.8) + 0.05 * np.sin(math.pi * (t ** 0.88))
    dome_z = z1 - radius * 0.84
    dome_h = np.maximum(0.0, (z - dome_z) / max(1.0, radius * 0.86))
    dome_scale = np.sqrt(np.maximum(0.0, 1.0 - dome_h * dome_h))

    # 18 fine, deep, architectural vertical accordion pleats!
    rc = np.cos(n_ribs * ang)
    ridge01 = ((rc * 0.5 + 0.5) ** 1.50)
    rib_depth = 0.27 * np.clip(1.0 - 0.72 * (dome_h ** 2), 0.12, 1.0)
    r_max = radius * taper * dome_scale * ((1.0 - rib_depth) + rib_depth * ridge01)

    m = (r <= r_max) & (dome_h < 1.0)
    if m.any():
        ijk = np.stack([X.ravel()[m], Y.ravel()[m], Z.ravel()[m]], axis=1).astype(np.int32)
        pm = pos[m]
        r01 = ridge01[m]
        tm = t[m]
        n = noise3(pm, 4.0, seed)
        # Dusty cool-sage contrast: deep blue-olive shadowed pleats -> muted sunlit sage ridges!
        val = np.clip(0.05 + 0.78 * r01 + 0.12 * tm + 0.12 * (n - 0.5), 0.0, 1.0)
        col = pick(SAGUARO_SKIN, val)
        # Subtle weathered tan-grey woody bark cracking creeping irregularly near soil base
        zm = pm[:, 2]
        crack_n = noise3(pm * np.array([1.2, 1.2, 0.35], dtype=np.float32), 4.5, seed + 3)
        bark_h = 18.0 + (crack_n - 0.5) * 14.0
        bark_mask = (zm < bark_h) & ((r01 < 0.72) | (zm < 9.5 + (n - 0.5) * 6.0))
        bark_col = pick(SAGUARO_CALLUS, np.clip(0.18 + 0.54 * crack_n + 0.24 * r01, 0.0, 1.0))
        col = np.where(bark_mask[:, None], bark_col, col)
        g._put(ijk, col, MAT_CLOTH)

    # Dense halo of crisp 1-voxel pale ivory needle spines along EVERY single vertical rib ridge!
    p0_l, p1_l, p2_l, vb_l = [], [], [], []
    z_start, z_end, step_z = 8.0, z1 - 3.0, 4.2
    n_lv = int((z_end - z_start) / step_z) + 1
    for k in range(n_ribs):
        ak = k * 2.0 * math.pi / n_ribs
        ca, sa = math.cos(ak), math.sin(ak)
        rad_d = v3(ca, sa, 0.0)
        for lv in range(n_lv):
            zk = z_start + lv * step_z + (k % 2) * (step_z * 0.5)
            if zk > z_end:
                continue
            tk = min(1.0, max(0.0, zk / max(1.0, z1)))
            taper_k = 0.85 + 0.15 * min(1.0, tk * 3.8) + 0.05 * math.sin(math.pi * (tk ** 0.88))
            dh = max(0.0, (zk - dome_z) / max(1.0, radius * 0.86))
            if dh >= 0.90:
                continue
            ds = math.sqrt(max(0.0, 1.0 - dh * dh))
            rc_k = radius * taper_k * ds
            pb = v3(ca * (rc_k - 0.8), sa * (rc_k - 0.8), zk)
            ndir = norm3(rad_d * max(0.35, ds) + v3(0, 0, 0.18 + 0.75 * dh))
            slen = rng.uniform(1.4, 1.9)
            p0_l.append(pb)
            p1_l.append(pb + ndir * (slen * 0.5 + 0.40))
            p2_l.append(pb + ndir * (slen + 0.75))
            vb_l.append(0.34 + rng.uniform(-0.08, 0.08))

    _put_bezier_strands(
        g, np.asarray(p0_l), np.asarray(p1_l), np.asarray(p2_l),
        pal=SAGUARO_SPINE, val_base=np.asarray(vb_l, dtype=np.float32),
        val_tip_gain=0.52, seed=seed + 20, noise_amp=0.08, n_steps=8,
    )
    _saguaro_blossom_crown(g, v3(0, 0, z1 - 0.5), r_crown=radius * 0.70, n_buds=5, seed=seed + 50)


def _saguaro_continuous_arm(g: Grid, z_attach: float, ang: float, reach: float, top_z: float,
                            r_arm: float, n_ribs: int = 8, seed: int = 222):
    """ONE continuous swept pleated saguaro arm from trunk junction -> curved elbow -> upright
    shaft -> domed tip + continuous spine halo + creamy blossom crown (ZERO junction seam!)."""
    rng = np.random.RandomState(seed)
    d = v3(math.cos(ang), math.sin(ang), 0.0)
    side = v3(-d[1], d[0], 0.0)

    # Continuous J-curve centerline from inside main trunk -> pinched collar -> sweeping elbow -> vertical dome
    elbow_rise = max(18.0, r_arm * 3.2)
    ctrl_pts = np.array([
        d * 3.0 + v3(0, 0, z_attach + 1.0),
        d * (reach * 0.48) + v3(0, 0, z_attach - 1.6),
        d * (reach * 0.85) + v3(0, 0, z_attach + elbow_rise * 0.34),
        d * reach + v3(0, 0, z_attach + elbow_rise * 0.92),
        d * (reach * 1.02) + v3(0, 0, (z_attach + elbow_rise + top_z) * 0.52),
        d * reach + v3(0, 0, top_z),
    ], dtype=np.float32)
    ctrl_rads = np.array([
        r_arm * 0.60,
        r_arm * 0.78,
        r_arm * 0.96,
        r_arm * 1.02,
        r_arm * 1.03,
        r_arm * 0.98,
    ], dtype=np.float32)
    sp, sr = _catmull(ctrl_pts, ctrl_rads, 0.55)
    n_sp = len(sp)
    diffs = np.diff(sp, axis=0, prepend=sp[:1])
    arc = np.cumsum(np.linalg.norm(diffs, axis=1))
    total_arc = float(arc[-1])
    dome_len = r_arm * 0.92

    pad = int(math.ceil(r_arm * 1.25)) + 2
    ug = np.arange(-pad, pad + 1)
    UG, VG = np.meshgrid(ug, ug, indexing="ij")
    UF = UG.ravel().astype(np.float32)
    VF = VG.ravel().astype(np.float32)
    RG = np.hypot(UF, VF)
    AG = np.arctan2(VF, UF)
    RIDGE = ((np.cos(n_ribs * AG) * 0.5 + 0.5) ** 1.50)

    p0_l, p1_l, p2_l, vb_l = [], [], [], []
    next_spine_s = 12.0

    for idx in range(n_sp):
        p = sp[idx]
        p_prev = sp[max(0, idx - 1)]
        p_next = sp[min(n_sp - 1, idx + 1)]
        tang = norm3(p_next - p_prev)
        # Smooth continuous normal rotating cleanly around elbow from +Z to -d
        n_arm = norm3(np.cross(side, tang))

        s = float(arc[idx])
        t_arm = s / max(1.0, total_arc)
        dh = max(0.0, (s - (total_arc - dome_len)) / max(1.0, dome_len))
        if dh >= 1.0:
            continue
        ds = math.sqrt(max(0.0, 1.0 - dh * dh))
        r_loc = float(sr[idx]) * ds
        rib_depth = 0.27 * max(0.12, 1.0 - 0.72 * (dh ** 2))
        rmax = r_loc * ((1.0 - rib_depth) + rib_depth * RIDGE)

        m = RG <= rmax
        if m.any():
            pts_w = p[None, :] + n_arm[None, :] * UF[m, None] + side[None, :] * VF[m, None]
            ijk = np.floor(pts_w).astype(np.int32)
            pm = ijk.astype(np.float32) + 0.5
            r01 = RIDGE[m]
            n = noise3(pm, 3.8, seed)
            val = np.clip(0.05 + 0.78 * r01 + 0.12 * t_arm + 0.12 * (n - 0.5), 0.0, 1.0)
            g._put(ijk, pick(SAGUARO_SKIN, val), MAT_CLOTH)

        # Continuous dense 1-voxel pale ivory spines along ALL ribs around elbow & up shaft!
        if s >= next_spine_s and dh < 0.86:
            next_spine_s += 4.2
            ring_parity = int(round(s / 4.2)) & 1
            for rk in range(n_ribs):
                ak = rk * 2.0 * math.pi / n_ribs
                rdir = norm3(n_arm * math.cos(ak) + side * math.sin(ak))
                ndir = norm3(rdir * max(0.45, ds) + tang * (0.14 + 0.65 * dh))
                pb = p + rdir * max(0.8, r_loc - 0.75)
                slen = rng.uniform(1.2, 1.7)
                p0_l.append(pb)
                p1_l.append(pb + ndir * (slen * 0.5 + 0.38))
                p2_l.append(pb + ndir * (slen + 0.70))
                vb_l.append(0.34 + (0.04 if ring_parity else -0.04))

    _put_bezier_strands(
        g, np.asarray(p0_l), np.asarray(p1_l), np.asarray(p2_l),
        pal=SAGUARO_SPINE, val_base=np.asarray(vb_l, dtype=np.float32),
        val_tip_gain=0.52, seed=seed + 30, noise_amp=0.08, n_steps=8,
    )
    # Signature creamy-white trumpet blossom crown perched on every arm apex!
    _saguaro_blossom_crown(g, sp[-1] + v3(0, 0, -0.4), r_crown=r_arm * 0.74, n_buds=4, seed=seed + 70)


def saguaro_a():
    """Ultra-slender graceful 3D 4-arm saguaro (~180v = 1.30x hero, 30% skinnier than v6!)
    with 11 crisp trunk pleats, 8 arm pleats, fine 1v ivory spines & creamy blossom crowns."""
    g = Grid(136, 136, 208)
    _saguaro_trunk(g, z1=176.0, radius=8.8, n_ribs=11, seed=221)
    # 4 staggered sleek 3D arms with graceful spacing & generous air gaps:
    # 1) Screen-left sweeping arm
    _saguaro_continuous_arm(g, z_attach=50.0, ang=math.radians(234), reach=22.0, top_z=118.0, r_arm=5.5, n_ribs=8, seed=222)
    # 2) Front-right lower arm curving toward camera for 3D foreground depth
    _saguaro_continuous_arm(g, z_attach=44.0, ang=math.radians(332), reach=16.5, top_z=94.0, r_arm=5.3, n_ribs=8, seed=223)
    # 3) Mid-back-right tall arm rising cleanly between trunk and far-right arm
    _saguaro_continuous_arm(g, z_attach=74.0, ang=math.radians(88), reach=19.5, top_z=152.0, r_arm=5.4, n_ribs=8, seed=224)
    # 4) Outer-right sweeping tall arm curving gracefully outward and up
    _saguaro_continuous_arm(g, z_attach=56.0, ang=math.radians(34), reach=31.0, top_z=138.0, r_arm=5.6, n_ribs=8, seed=225)
    return g


# ---------------------------------------------------------------------------------------
# 4. PRICKLY PEAR CACTI (prickly_pear_a, prickly_pear_b, prickly_pear_c) — V5 Botanical Rebuild
#    Rich multi-tiered sprawling clusters of 7-16 overlapping flattened oval paddles rotated
#    in full 3D (yaw/pitch/roll), dusty sage-green textured skin, crisp 2-4v pale ivory spines
#    on BOTH faces & rims, and plump fiery-orange/golden/crimson tuna fruit clusters on top pads
#    (matching ref_prickly_pear.jpg).
# ---------------------------------------------------------------------------------------
def _tuna_fruit(g: Grid, base: np.ndarray, axis: np.ndarray, rx: float, rz: float,
                pal: np.ndarray, seed: int, crown_gold: bool = True):
    """Plump sculpted fig/egg-shaped prickly-pear tuna fruit with dimpled sunlit golden apex."""
    ax = norm3(axis)
    ref = v3(1, 0, 0) if abs(ax[0]) < 0.8 else v3(0, 1, 0)
    u = norm3(np.cross(ax, ref))
    v = norm3(np.cross(ax, u))

    center = base + ax * (rz * 0.62)
    pad = int(math.ceil(max(rx, rz) * 1.45)) + 2
    x0, x1 = int(math.floor(center[0] - pad)), int(math.ceil(center[0] + pad))
    y0, y1 = int(math.floor(center[1] - pad)), int(math.ceil(center[1] + pad))
    z0, z1 = max(0, int(math.floor(center[2] - pad))), int(math.ceil(center[2] + pad))
    X, Y, Z = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1), np.arange(z0, z1 + 1), indexing="ij")
    pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1).astype(np.float32) + 0.5
    rel = pos - center[None, :]
    lu = rel @ u
    lv = rel @ v
    lh = rel @ ax

    t = np.clip((lh / max(1.0, rz) + 1.0) * 0.5, 0.0, 1.0)
    # Plump pear/fig silhouette: slightly tapered base swelling full toward rounded top shoulder
    r_prof = rx * (0.74 + 0.34 * np.sin(math.pi * (t ** 0.78)))
    d = np.sqrt((lu / np.maximum(0.8, r_prof)) ** 2 + (lv / np.maximum(0.8, r_prof)) ** 2 + (lh / max(1.0, rz)) ** 2)
    d = d + 0.06 * (noise3(pos, 2.2, seed) - 0.5)
    # Subtle concave navel dimple right at fruit apex
    navel = (t > 0.86) & (np.hypot(lu, lv) < rx * 0.38)
    m = (d < 1.0) & (~navel)
    if not m.any():
        return

    ijk = np.stack([X.ravel()[m], Y.ravel()[m], Z.ravel()[m]], axis=1).astype(np.int32)
    pm = pos[m]
    tm = t[m]
    n = noise3(pm, 2.2, seed + 3)
    val = np.clip(0.14 + 0.66 * tm + 0.24 * (n - 0.5), 0.0, 1.0)
    col = pick(pal, val)
    if crown_gold:
        rim = (tm > 0.80) & (np.hypot(lu[m], lv[m]) >= rx * 0.28)
        col = np.where(rim[:, None], pick(PEAR_FRUIT_GOLD, np.clip(0.45 + 0.45 * n, 0, 1)), col)
    g._put(ijk, col, MAT_CLOTH)


def _prickly_pad_v5(g: Grid, base: np.ndarray, yaw: float, pitch: float, roll: float,
                    w: float, h: float, thick: float, seed: int,
                    is_basal: bool = False, fruit_spec: list[tuple[float, np.ndarray, float]] | None = None):
    """Flattened oval/teardrop dusty-sage prickly-pear pad rotated in full 3D (yaw/pitch/roll),
    with raised/dimpled areole bumps, long crisp pale-ivory face & rim spines, and top tuna fruits."""
    rng = np.random.RandomState(seed)

    # Full 3D orthonormal frame (u=pad width, v=pad face normal, w_ax=pad long axis)
    # 1) Yaw around Z
    cy, sy = math.cos(yaw), math.sin(yaw)
    u0 = v3(cy, sy, 0.0)
    v0 = v3(-sy, cy, 0.0)
    w0 = v3(0.0, 0.0, 1.0)
    # 2) Pitch (tilt face forward/backward around u0)
    cp, sp_ = math.cos(pitch), math.sin(pitch)
    v1 = v0 * cp + w0 * sp_
    w1 = -v0 * sp_ + w0 * cp
    # 3) Roll (positive roll leans pad top toward +u0 = screen RIGHT!)
    cr, sr = math.cos(roll), math.sin(roll)
    w_ax = norm3(w1 * cr + u0 * sr)
    u = norm3(u0 * cr - w1 * sr)
    v = norm3(np.cross(w_ax, u))

    center = base + w_ax * (h * 0.45)
    rad_b = max(w, h) * 0.62 + thick + 4.0
    x0, x1 = int(math.floor(center[0] - rad_b)), int(math.ceil(center[0] + rad_b))
    y0, y1 = int(math.floor(center[1] - rad_b)), int(math.ceil(center[1] + rad_b))
    z0, z1 = max(0, int(math.floor(center[2] - rad_b))), int(math.ceil(center[2] + rad_b))
    X, Y, Z = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1), np.arange(z0, z1 + 1), indexing="ij")
    pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1).astype(np.float32) + 0.5
    rel = pos - center[None, :]
    lu = rel @ u
    lv = rel @ v
    lw = rel @ w_ax

    # Obovate/teardrop paddle profile: slightly narrower base tapering into full rounded oval top
    wn = np.clip((lw / max(1.0, h * 0.5) + 0.72) * 0.62, 0.0, 1.0)
    w_eff = (w * 0.5) * (0.66 + 0.38 * (wn ** 0.75))
    # Crisp flattened oval cross-section (slightly fuller center, rounded beveled edge)
    th_eff = (thick * 0.5) * (1.06 - 0.20 * wn)

    # Subtle diamond-grid areole bumps on both flat surfaces
    sp_u, sp_w = 5.8, 6.2
    row_id = np.floor((lw + 30.0) / sp_w)
    cu = ((lu + row_id * (sp_u * 0.5) + 30.0) % sp_u) - (sp_u * 0.5)
    cw = ((lw + 30.0) % sp_w) - (sp_w * 0.5)
    ar_dist = np.hypot(cu, cw)
    bump = np.exp(-((ar_dist / 1.35) ** 2)) * 0.065

    n_surf = noise3(pos, 4.4, seed)
    d = np.sqrt((lu / np.maximum(1.5, w_eff)) ** 2 + (lv / np.maximum(1.2, th_eff)) ** 2 + (lw / max(1.5, h * 0.5)) ** 2)
    d = d + 0.045 * (n_surf - 0.5) - bump
    m = d < 1.0
    if m.any():
        ijk = np.stack([X.ravel()[m], Y.ravel()[m], Z.ravel()[m]], axis=1).astype(np.int32)
        pm = pos[m]
        lvm, lwm = lv[m], lw[m]
        dm = d[m]
        adm = ar_dist[m]
        n = noise3(pm, 3.6, seed + 1)
        h_frac = np.clip(lwm / max(1.0, h * 0.5) * 0.5 + 0.5, 0.0, 1.0)
        rim_lift = np.clip((dm - 0.74) / 0.26, 0.0, 1.0) * 0.14
        val = np.clip(0.22 + 0.36 * h_frac + rim_lift + 0.24 * (n - 0.5), 0.0, 1.0)
        col = pick(PEAR_PAD, val)
        if is_basal:
            # Weathered woody-olive tone near lower half of grounded basal pads
            wood_m = (pm[:, 2] < 16.0 + (n - 0.5) * 8.0)
            wood_col = pick(PEAR_BASE, np.clip(0.18 + 0.50 * n + 0.20 * h_frac, 0.0, 1.0))
            col = np.where(wood_m[:, None], wood_col, col)
        # Subtle dark areole pinpricks on outer pad faces
        is_face = np.abs(lvm) > (th_eff[m] * 0.62)
        areole = is_face & (adm < 0.85)
        col = np.where(areole[:, None], pick(PEAR_AREOLE, n), col)
        g._put(ijk, col, MAT_CLOTH)

    # CRISP LONG 2.5-4.0 VOXEL PALE IVORY NEEDLES on BOTH pad rims AND pad faces!
    p0_l, p1_l, p2_l, vb_l = [], [], [], []

    # 1) Rim spines radiating cleanly all around the paddle silhouette (11-13 crisp needles)
    n_rim = max(10, int(round((w + h) * 0.21)))
    for k in range(n_rim):
        ar = -1.62 + k / max(1, n_rim - 1) * 3.24 + rng.uniform(-0.07, 0.07)
        lw_s = math.cos(ar) * (h * 0.49)
        wn_s = min(1.0, max(0.0, (lw_s / max(1.0, h * 0.5) + 0.72) * 0.62))
        we_s = (w * 0.5) * (0.66 + 0.38 * (wn_s ** 0.75))
        lu_s = math.sin(ar) * we_s
        rdir = norm3(u * math.sin(ar) + w_ax * math.cos(ar) + v * rng.uniform(-0.22, 0.22))
        p_in = center + u * (lu_s * 0.85) + w_ax * (lw_s * 0.85)
        slen = rng.uniform(2.6, 3.8)
        p0_l.append(p_in)
        p1_l.append(p_in + rdir * (slen * 0.55 + 0.5))
        p2_l.append(p_in + rdir * (slen + 0.9))
        vb_l.append(0.32 + rng.uniform(-0.08, 0.08))

    # 2) Face spines emerging cleanly from diamond-grid areoles on BOTH front and back faces!
    n_rows = max(3, int(round(h / 8.2)))
    for ri in range(n_rows):
        wf = -0.56 + (ri + 0.5) / n_rows * 1.20
        lw_f = wf * (h * 0.48)
        wn_f = min(1.0, max(0.0, (lw_f / max(1.0, h * 0.5) + 0.72) * 0.62))
        we_f = (w * 0.5) * (0.66 + 0.38 * (wn_f ** 0.75))
        n_cols = max(2, int(round(we_f * 2.0 / 7.8)))
        for ci in range(n_cols):
            uf = -0.66 + (ci + 0.5 + (0.25 if ri % 2 else -0.15)) / n_cols * 1.32
            if abs(uf) > 0.74 or (uf * uf + wf * wf) > 0.72:
                continue
            lu_f = uf * we_f
            for sgn in (-1.0, 1.0):
                if rng.rand() > 0.58:
                    continue
                th_loc = (thick * 0.5) * (1.06 - 0.20 * wn_f) * math.sqrt(max(0.15, 1.0 - uf * uf - wf * wf))
                p_in = center + u * lu_f + w_ax * lw_f + v * (sgn * max(0.6, th_loc - 0.8))
                ndir = norm3(v * sgn + w_ax * rng.uniform(0.10, 0.34) + u * rng.uniform(-0.20, 0.20))
                slen = rng.uniform(2.3, 3.4)
                p0_l.append(p_in)
                p1_l.append(p_in + ndir * (slen * 0.55 + 0.45))
                p2_l.append(p_in + ndir * (slen + 0.85))
                vb_l.append(0.34 + rng.uniform(-0.08, 0.08))

    if p0_l:
        _put_bezier_strands(
            g, np.asarray(p0_l), np.asarray(p1_l), np.asarray(p2_l),
            pal=PEAR_SPINE, val_base=np.asarray(vb_l, dtype=np.float32),
            val_tip_gain=0.52, seed=seed + 25, noise_amp=0.08, n_steps=10,
        )

    # 3) Plump sculpted multi-colored tuna fruits & blossoms perched along the upper pad rim!
    if fruit_spec:
        for fk, (ar, fpal, fsc) in enumerate(fruit_spec):
            lw_fr = math.cos(ar) * (h * 0.49)
            wn_fr = min(1.0, max(0.0, (lw_fr / max(1.0, h * 0.5) + 0.72) * 0.62))
            we_fr = (w * 0.5) * (0.66 + 0.38 * (wn_fr ** 0.75))
            lu_fr = math.sin(ar) * we_fr
            fbase = center + u * (lu_fr * 0.92) + w_ax * (lw_fr * 0.92)
            faxis = norm3(w_ax * 0.82 + u * (math.sin(ar) * 0.42) + v3(0, 0, 0.45))
            _tuna_fruit(
                g, fbase, faxis,
                rx=2.7 * fsc, rz=4.8 * fsc,
                pal=fpal, seed=seed + 60 + fk * 9,
                crown_gold=(fpal is not PEAR_FRUIT_CRIMSON or fk % 2 == 0),
            )

    # Return handy attachment anchors on this paddle (top center, upper-left, upper-right, mid-left, mid-right)
    anc = {
        "top": center + w_ax * (h * 0.44),
        "ul": center - u * (w * 0.34) + w_ax * (h * 0.30),
        "ur": center + u * (w * 0.34) + w_ax * (h * 0.30),
        "ml": center - u * (w * 0.42) + w_ax * (h * 0.04),
        "mr": center + u * (w * 0.42) + w_ax * (h * 0.04),
    }
    return anc


def prickly_pear_a():
    """Lush wide sprawling multi-stemmed prickly pear (~104v tall x ~105v wide, 16 overlapping
    3D-rotated flattened paddles, wide open V-split twin fruiting peaks & sprawling left/right arms,
    matching ref_prickly_pear.jpg)."""
    g = Grid(184, 184, 134)

    # 3 Grounded woody-sage basal pads anchoring naturally into the desert sand
    b_mid = _prickly_pad_v5(g, v3(-2, 0, 0), yaw=0.76, pitch=0.06, roll=-0.04, w=23, h=29, thick=8.0, seed=240, is_basal=True)
    b_right = _prickly_pad_v5(g, ISO_R * 17 + ISO_F * 2, yaw=1.02, pitch=0.14, roll=0.22, w=22, h=27, thick=7.8, seed=241, is_basal=True)
    b_left = _prickly_pad_v5(g, -ISO_R * 19 + ISO_F * 5, yaw=0.52, pitch=-0.12, roll=-0.28, w=22, h=26, thick=7.6, seed=242, is_basal=True)

    # --- Chain 1: Tall Central Peak (4 tiers high -> topped with 5 vibrant crimson/orange/gold fruits!) ---
    c1 = _prickly_pad_v5(g, b_mid["top"] - v3(0, 0, 2), yaw=0.92, pitch=-0.08, roll=-0.04, w=22, h=27, thick=6.8, seed=243)
    c2 = _prickly_pad_v5(g, c1["top"] - v3(0, 0, 2), yaw=0.38, pitch=0.18, roll=0.06, w=21, h=25, thick=6.4, seed=244)
    c3 = _prickly_pad_v5(g, c2["top"] - v3(0, 0, 2), yaw=0.78, pitch=-0.06, roll=-0.05, w=21, h=26, thick=6.2, seed=245)
    _prickly_pad_v5(
        g, c3["top"] - v3(0, 0, 2), yaw=0.68, pitch=0.08, roll=-0.02, w=19, h=24, thick=5.8, seed=246,
        fruit_spec=[
            (-0.56, PEAR_FRUIT_ORANGE, 1.04),
            (-0.24, PEAR_FRUIT_GOLD, 0.94),
            ( 0.04, PEAR_FRUIT_CRIMSON, 1.18),
            ( 0.34, PEAR_FRUIT_ORANGE, 0.96),
            ( 0.56, PEAR_FRUIT_GOLD, 0.86),
        ],
    )

    # --- Chain 2: Tall Wide-Right Leaning Spire (clear open daylight V-split from Chain 1!) ---
    r1 = _prickly_pad_v5(g, b_right["ur"] - v3(0, 0, 2), yaw=0.58, pitch=0.14, roll=0.28, w=22, h=27, thick=6.8, seed=247)
    r2 = _prickly_pad_v5(g, r1["ur"] - v3(0, 0, 2), yaw=0.98, pitch=-0.10, roll=0.20, w=22, h=27, thick=6.4, seed=248)
    # Inner side pad branching slightly inward toward center off r2 (exact ref_prickly_pear.jpg detail!)
    _prickly_pad_v5(g, r2["ul"] - v3(0, 0, 1), yaw=0.28, pitch=0.18, roll=-0.16, w=18, h=24, thick=5.8, seed=249)
    r3 = _prickly_pad_v5(g, r2["ur"] - v3(0, 0, 2), yaw=0.72, pitch=0.10, roll=0.16, w=20, h=25, thick=6.0, seed=250)
    _prickly_pad_v5(
        g, r3["top"] - v3(0, 0, 2), yaw=0.82, pitch=-0.08, roll=0.14, w=19, h=24, thick=5.6, seed=251,
        fruit_spec=[
            (-0.52, PEAR_FRUIT_ORANGE, 1.06),
            (-0.20, PEAR_FRUIT_CRIMSON, 1.12),
            ( 0.12, PEAR_FRUIT_CRIMSON, 1.16),
            ( 0.42, PEAR_FRUIT_CRIMSON, 1.02),
            ( 0.64, PEAR_FRUIT_ORANGE, 0.90),
        ],
    )

    # --- Chain 3: HUGE Sprawling Left Cascading Tier (5 overlapping paddles fanning wide left!) ---
    l1 = _prickly_pad_v5(g, b_left["ul"] - v3(0, 0, 2), yaw=0.98, pitch=0.16, roll=-0.38, w=22, h=26, thick=6.6, seed=252)
    l2 = _prickly_pad_v5(g, l1["ul"] - v3(0, 0, 2), yaw=0.60, pitch=-0.14, roll=-0.22, w=20, h=24, thick=6.2, seed=253)
    _prickly_pad_v5(g, l2["top"] - v3(0, 0, 2), yaw=0.84, pitch=0.10, roll=-0.08, w=18, h=23, thick=5.8, seed=254)
    # Low far-left sprawling pad
    _prickly_pad_v5(g, b_left["ml"] + ISO_F * 6 - v3(0, 0, 4), yaw=0.70, pitch=0.20, roll=-0.48, w=21, h=24, thick=6.2, seed=255)
    # Mid-left camera-facing bridging pad
    _prickly_pad_v5(g, b_mid["ul"] + ISO_F * 6 - v3(0, 0, 2), yaw=0.78, pitch=0.18, roll=-0.24, w=21, h=25, thick=6.2, seed=256)

    # --- Chain 4: Lower-Right Foreground Sprawling Accents (2 overlapping paddles) ---
    rf1 = _prickly_pad_v5(g, b_right["mr"] + ISO_F * 6 - v3(0, 0, 3), yaw=0.66, pitch=0.22, roll=0.38, w=21, h=24, thick=6.4, seed=257)
    _prickly_pad_v5(g, rf1["ur"] + ISO_F * 2 - v3(0, 0, 2), yaw=1.14, pitch=-0.14, roll=0.26, w=18, h=22, thick=5.8, seed=258)
    return g


def prickly_pear_b():
    """Wide sprawling asymmetric prickly pear clump (~78v tall x ~94v wide, 12 overlapping 3D paddles,
    crisp ivory face/rim spines & twin separated clusters of fiery-orange/crimson/gold tuna fruits)."""
    g = Grid(172, 172, 114)

    # 2 Sturdy grounded basal pads spaced nicely apart
    b1 = _prickly_pad_v5(g, -ISO_R * 10, yaw=0.80, pitch=0.08, roll=-0.16, w=22, h=26, thick=7.6, seed=260, is_basal=True)
    b2 = _prickly_pad_v5(g, ISO_R * 14 + ISO_F * 3, yaw=0.60, pitch=-0.12, roll=0.22, w=21, h=25, thick=7.4, seed=261, is_basal=True)

    # Wide Left sweeping 3-pad branch topped with orange/gold/crimson tuna fruits
    l1 = _prickly_pad_v5(g, b1["ul"] - v3(0, 0, 2), yaw=0.52, pitch=0.16, roll=-0.36, w=21, h=24, thick=6.4, seed=262)
    l2 = _prickly_pad_v5(g, l1["ul"] - v3(0, 0, 2), yaw=0.92, pitch=-0.14, roll=-0.20, w=19, h=23, thick=6.0, seed=263)
    _prickly_pad_v5(
        g, l2["top"] - v3(0, 0, 2), yaw=0.72, pitch=0.10, roll=-0.12, w=18, h=22, thick=5.6, seed=264,
        fruit_spec=[
            (-0.44, PEAR_FRUIT_ORANGE, 1.00),
            ( 0.00, PEAR_FRUIT_GOLD, 1.04),
            ( 0.44, PEAR_FRUIT_CRIMSON, 1.02),
        ],
    )
    # Low foreground left sprawling paddle
    _prickly_pad_v5(g, b1["ml"] + ISO_F * 7 - v3(0, 0, 4), yaw=0.74, pitch=0.24, roll=-0.46, w=20, h=22, thick=6.2, seed=265)

    # Center-right taller peak (3 tiers -> 4 vibrant crimson/orange/gold fruits)
    c1 = _prickly_pad_v5(g, b1["ur"] - v3(0, 0, 1), yaw=1.04, pitch=-0.08, roll=0.12, w=21, h=25, thick=6.4, seed=266)
    c2 = _prickly_pad_v5(g, c1["top"] - v3(0, 0, 2), yaw=0.66, pitch=0.12, roll=0.06, w=20, h=24, thick=6.0, seed=267)
    _prickly_pad_v5(
        g, c2["top"] - v3(0, 0, 2), yaw=0.80, pitch=-0.06, roll=0.08, w=18, h=23, thick=5.6, seed=268,
        fruit_spec=[
            (-0.50, PEAR_FRUIT_ORANGE, 1.00),
            (-0.14, PEAR_FRUIT_CRIMSON, 1.12),
            ( 0.22, PEAR_FRUIT_CRIMSON, 1.08),
            ( 0.54, PEAR_FRUIT_GOLD, 0.94),
        ],
    )

    # Right sprawling cascade (3 overlapping paddles fanning boldly outward)
    r1 = _prickly_pad_v5(g, b2["ur"] - v3(0, 0, 2), yaw=0.90, pitch=0.16, roll=0.34, w=20, h=24, thick=6.4, seed=269)
    _prickly_pad_v5(g, r1["ur"] - v3(0, 0, 2), yaw=0.46, pitch=-0.16, roll=0.26, w=18, h=22, thick=5.8, seed=270)
    _prickly_pad_v5(g, b2["mr"] + ISO_F * 6 - v3(0, 0, 3), yaw=0.68, pitch=0.22, roll=0.42, w=19, h=21, thick=6.0, seed=271)
    return g


def prickly_pear_c():
    """Compact younger multi-tiered prickly pear cluster (~56v tall x ~68v wide, 7 overlapping 3D paddles,
    crisp ivory spines & fiery-orange/crimson/gold tuna fruit cluster on tallest pad)."""
    g = Grid(148, 148, 92)

    # 2 Grounded low basal pads
    b1 = _prickly_pad_v5(g, -ISO_R * 6, yaw=0.76, pitch=0.10, roll=-0.18, w=20, h=23, thick=7.0, seed=280, is_basal=True)
    b2 = _prickly_pad_v5(g, ISO_R * 12 + ISO_F * 3, yaw=1.00, pitch=-0.12, roll=0.26, w=19, h=22, thick=6.8, seed=281, is_basal=True)

    # Left angled tier
    l1 = _prickly_pad_v5(g, b1["ul"] - v3(0, 0, 2), yaw=0.50, pitch=0.18, roll=-0.34, w=19, h=21, thick=6.0, seed=282)
    _prickly_pad_v5(g, l1["ul"] - v3(0, 0, 2), yaw=0.88, pitch=-0.10, roll=-0.20, w=17, h=20, thick=5.6, seed=283)

    # Central-tall fruiting pad (3 jewel-like tuna fruits!)
    c1 = _prickly_pad_v5(g, b1["ur"] - v3(0, 0, 2), yaw=0.68, pitch=-0.06, roll=0.06, w=19, h=22, thick=6.0, seed=284)
    _prickly_pad_v5(
        g, c1["top"] - v3(0, 0, 2), yaw=0.84, pitch=0.10, roll=-0.04, w=17, h=21, thick=5.6, seed=285,
        fruit_spec=[
            (-0.44, PEAR_FRUIT_ORANGE, 0.98),
            ( 0.00, PEAR_FRUIT_CRIMSON, 1.10),
            ( 0.44, PEAR_FRUIT_GOLD, 0.94),
        ],
    )

    # Right overlapping foreground pad fanning wide
    _prickly_pad_v5(g, b2["ur"] + ISO_F * 2 - v3(0, 0, 2), yaw=0.60, pitch=0.18, roll=0.34, w=18, h=21, thick=5.8, seed=286)
    return g


# ---------------------------------------------------------------------------------------
# 5. BARREL CACTI (barrel_pink, barrel_orange, barrel_blue, barrel_red)
#    Natural nestled clusters of 2 and 3 star-pleated barrel cacti (34% deep clefts!) +
#    bristling 1v golden needle spines + sculpted multi-petal lotus flower crowns!
# ---------------------------------------------------------------------------------------
def _place_barrel(g: Grid, cx: float, cy: float, rx: float, rz: float, n_ribs: int,
                  flw_pal: np.ndarray, n_blooms: int, spine_len: float, seed: int):
    """Stamp one deeply star-pleated barrel cactus with bristling 1v spines & sculpted blooms at (cx, cy)."""
    rng = np.random.RandomState(seed)
    cz = rz * 0.84
    pad_xy = int(math.ceil(rx * 1.18)) + 3
    x0, x1 = int(math.floor(cx - pad_xy)), int(math.ceil(cx + pad_xy))
    y0, y1 = int(math.floor(cy - pad_xy)), int(math.ceil(cy + pad_xy))
    z1 = int(math.ceil(rz * 2.05)) + 2
    X, Y, Z = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1), np.arange(0, z1 + 1), indexing="ij")
    pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1).astype(np.float32) + 0.5
    dx, dy, dz = pos[:, 0] - cx, pos[:, 1] - cy, pos[:, 2] - cz
    ang = np.arctan2(dy, dx)
    r_h = np.hypot(dx, dy)

    # DRAMATIC STAR-SHAPED CROSS-SECTION: narrow sharp rib fins separated by 34% deep dark V-clefts!
    c_raw = np.cos(n_ribs * ang + seed * 0.37)
    ridge = (c_raw * 0.5 + 0.5) ** 1.75
    top_fac = np.clip((pos[:, 2] - cz) / rz, 0.0, 1.0)
    depth_mask = 1.0 - 0.28 * (top_fac ** 2.6)
    rib_scale = (1.0 - 0.35 * depth_mask) + (0.35 * depth_mask) * ridge

    d = np.sqrt((r_h / (rx * rib_scale)) ** 2 + (dz / rz) ** 2)
    # Recessed crown dimple for the multi-petal flower ring
    dimple = (r_h < rx * 0.38) & (pos[:, 2] > cz + rz * 0.74)
    m = (d < 1.0) & (~(dimple & (pos[:, 2] > cz + rz * 0.84)))
    if m.any():
        ijk = np.stack([X.ravel()[m], Y.ravel()[m], Z.ravel()[m]], axis=1).astype(np.int32)
        pm = pos[m]
        rg = ridge[m]
        dm = d[m]
        tf = top_fac[m]
        n = noise3(pm, 3.6, seed)
        # Dramatic crevice-to-crest contrast: deep dark forest-olive clefts -> vibrant sunlit crests!
        val = np.clip(0.04 + 0.82 * rg + 0.10 * tf + 0.10 * (n - 0.5), 0.0, 1.0)
        col = pick(CACTUS_SAGE, val)
        crest = (rg > 0.88) & (dm > 0.84)
        col = np.where(crest[:, None], pick(CACTUS_CREST, np.clip(0.30 + 0.45 * tf + 0.25 * n, 0, 1)), col)
        g._put(ijk, col, MAT_CLOTH)

    # BRISTLING 1-VOXEL-THIN PALE GOLDEN/IVORY NEEDLE SPINES along EVERY rib crest!
    n_elev = max(4, int(round(rz / 4.2)))
    elevs = np.linspace(-0.52, 1.02, n_elev)
    ang_off = -(seed * 0.37) / n_ribs
    for k in range(n_ribs):
        a_rib = k * 2.0 * math.pi / n_ribs + ang_off
        ca, sa = math.cos(a_rib), math.sin(a_rib)
        tan_h = v3(-sa, ca, 0.0)
        for ei, el in enumerate(elevs):
            el_j = float(el) + (0.045 if (k % 2 == 1) else 0.0)
            if el_j > 1.08:
                continue
            r_c = rx * math.cos(el_j)
            z_c = cz + rz * math.sin(el_j)
            if z_c < 2.5 or r_c < rx * 0.36:
                continue
            n_out = norm3(v3(ca * math.cos(el_j), sa * math.cos(el_j), math.sin(el_j) * 0.85))
            p_base = v3(cx + ca * (r_c - 1.0), cy + sa * (r_c - 1.0), z_c)
            ar_ijk = np.floor(v3(cx + ca * (r_c - 0.1), cy + sa * (r_c - 0.1), z_c)).astype(np.int32)[None, :]
            g._put(ar_ijk, pick(CACTUS_AREOLE, np.array([0.4])), MAT_CLOTH)

            sl = spine_len * rng.uniform(0.92, 1.16)
            d_main = norm3(n_out + v3(0, 0, 0.22))
            g.fine_twig(
                [p_base, p_base + d_main * (sl + 1.0)],
                lambda pos, tt, ei=ei: pick(CACTUS_SPINE, np.clip(0.28 + 0.68 * tt, 0, 1)),
                rads=[0.55, 0.55], smooth=False,
            )
            if rx >= 24.0 or (ei + k) % 2 == 0:
                for sgn in (-1.0, 1.0):
                    d_side = norm3(n_out + tan_h * (0.56 * sgn) + v3(0, 0, 0.14))
                    g.fine_twig(
                        [p_base, p_base + d_side * (sl * 0.78 + 0.9)],
                        lambda pos, tt, ei=ei: pick(CACTUS_SPINE, np.clip(0.22 + 0.65 * tt, 0, 1)),
                        rads=[0.55, 0.55], smooth=False,
                    )

    # SCULPTED MULTI-PETAL VOXEL FLOWER CROWN nestled in central top dimple
    top_z = cz + rz * 0.84
    sc = max(0.60, rx / 28.0)
    for k in range(n_blooms):
        a = k / n_blooms * 2 * math.pi + rng.uniform(-0.14, 0.14)
        rr = rx * rng.uniform(0.22, 0.34)
        fc = v3(cx + math.cos(a) * rr, cy + math.sin(a) * rr, top_z + rng.uniform(0.5, 2.0) * sc)
        f_ax = norm3(v3(math.cos(a) * 0.38, math.sin(a) * 0.38, 1.0))
        _sculpted_flower(
            g, fc, flw_pal, radius=rng.uniform(4.2, 5.2) * sc,
            n_petals=6, axis=f_ax, seed=seed + 40 + k * 7,
            core=(k % 2 == 0), cup_open=0.80,
        )
    _sculpted_flower(
        g, v3(cx, cy, top_z + 2.0 * sc), flw_pal, radius=6.8 * sc,
        n_petals=8, axis=v3(0, 0, 1), seed=seed + 99, core=True, cup_open=0.72,
    )


def _build_barrel_cluster(specs: list[tuple[np.ndarray, float, float, int, np.ndarray, int, float, int]]) -> Grid:
    """Build a naturally nestled 2- or 3-barrel cactus cluster with generous zero-clip grid margins."""
    max_xy = 0.0
    max_z = 0.0
    for pos, rx, rz, _nr, _pal, _nb, sl, _sd in specs:
        max_xy = max(max_xy, abs(float(pos[0])) + rx + sl + 12.0, abs(float(pos[1])) + rx + sl + 12.0)
        max_z = max(max_z, rz * 2.35 + 22.0)
    side = int(math.ceil(max_xy * 2.0)) + 8
    g = Grid(side, side, int(math.ceil(max_z)))
    for pos, rx, rz, nr, pal, nb, sl, sd in specs:
        _place_barrel(g, float(pos[0]), float(pos[1]), rx, rz, nr, pal, nb, sl, sd)
    return g


def barrel_pink():
    """Group of 3 barrels: large pink-crowned main + medium coral-pink side + baby barrel at base."""
    return _build_barrel_cluster([
        (-ISO_R * 6 - ISO_F * 7,  27.5, 25.5, 14, FLW_PINK, 6, 3.5, 271),
        ( ISO_R * 28 + ISO_F * 6, 19.5, 18.0, 12, FLW_RED,  5, 3.0, 272),
        (-ISO_R * 25 + ISO_F * 18, 13.5, 12.5, 11, FLW_PINK, 3, 2.4, 273),
    ])


def barrel_orange():
    """Group of 2 barrels: large orange-crowned barrel + smaller orange-crowned barrel nestled beside it."""
    return _build_barrel_cluster([
        (-ISO_R * 12 - ISO_F * 4, 26.5, 24.5, 13, FLW_ORANGE, 5, 3.3, 274),
        ( ISO_R * 21 + ISO_F * 10, 18.5, 17.0, 12, FLW_ORANGE, 4, 2.8, 275),
    ])


def barrel_blue():
    """Group of 3 barrels: medium violet-blue main + two smaller side barrels with pale-blue & pink buds."""
    return _build_barrel_cluster([
        (-ISO_R * 2 - ISO_F * 7,  23.5, 22.0, 12, FLW_BLUE, 5, 3.0, 276),
        (-ISO_R * 25 + ISO_F * 10, 16.0, 15.0, 11, FLW_BLUE, 4, 2.5, 277),
        ( ISO_R * 21 + ISO_F * 14, 14.0, 13.0, 11, FLW_PINK, 3, 2.4, 278),
    ])


def barrel_red():
    """Group of 2 barrels: medium coral-red-crowned barrel + smaller red-crowned pup nestled beside it."""
    return _build_barrel_cluster([
        (-ISO_R * 10 - ISO_F * 3, 21.5, 20.0, 12, FLW_RED, 4, 2.9, 279),
        ( ISO_R * 16 + ISO_F * 10, 14.5, 13.5, 11, FLW_RED, 3, 2.4, 280),
    ])


# ---------------------------------------------------------------------------------------
# 6. DELICATE AIRY FINE-TWIGGED DESERT SHRUBS & DRY GRASSES (5 models)
#    Strictly 6-connected 1-voxel slender branching stems — ZERO chunky blobs!
# ---------------------------------------------------------------------------------------
def _add_micro_sprigs(g: Grid, pts: np.ndarray, pal: np.ndarray, rng: np.random.RandomState,
                      density: float = 0.35, sprig_len: float = 3.2, seed: int = 0):
    """Add ultra-fine 1-voxel leaf/bristle ticks along upper portion of a slender twig."""
    n = len(pts)
    for i in range(max(1, n // 3), n):
        if rng.rand() > density:
            continue
        p = pts[i]
        ang = rng.uniform(0, 2 * math.pi)
        d = v3(math.cos(ang) * 0.85, math.sin(ang) * 0.85, rng.uniform(0.3, 1.1))
        tip = p + norm3(d) * rng.uniform(1.8, sprig_len)
        g.fine_twig(
            [p, tip],
            lambda pos, t, i=i: pick(pal, np.clip(0.35 + 0.45 * t + 0.25 * noise3(pos, 2.2, seed + i), 0, 1)),
            r0=0.55, r1=0.55, smooth=False,
        )


def shrub_sage():
    """Airy multi-stemmed wispy pale sage-grey fine-twigged desert brush."""
    rng = np.random.RandomState(301)
    g = Grid(112, 112, 92)

    def col_fn(pos, t):
        h_f = np.clip(pos[:, 2] / 72.0, 0.0, 1.0)
        n = noise3(pos, 3.0, 301)
        return pick(SHRUB_SAGE, np.clip(0.10 + 0.50 * h_f + 0.22 * t + 0.24 * n, 0.0, 1.0))

    g.blob(v3(0, 0, 2.5), (7.5, 7.5, 4.0), lambda p, r: pick(SHRUB_SAGE, np.clip(0.08 + 0.25 * noise3(p, 2.0, 301), 0, 1)),
           amp=0.35, seed=301, flat_bottom=0)

    n_stems = 28
    for k in range(n_stems):
        a = k / n_stems * 2 * math.pi + rng.uniform(-0.22, 0.22)
        ring = rng.uniform(0.25, 1.0)
        h = rng.uniform(46.0, 80.0) * (1.0 - 0.16 * ring)
        sp = rng.uniform(22.0, 46.0) * (0.48 + 0.52 * ring)
        p0 = v3(math.cos(a) * rng.uniform(1.0, 5.5), math.sin(a) * rng.uniform(1.0, 5.5), 1.0)
        pts = [p0]
        for s in range(1, 5):
            f = s / 4.0
            da = a + rng.uniform(-0.28, 0.28)
            r_cur = sp * (f ** 1.15)
            z_cur = h * (f ** 0.88) + rng.uniform(-2.0, 2.0)
            pts.append(v3(math.cos(da) * r_cur, math.sin(da) * r_cur, max(2.0, z_cur)))
        pts_arr = np.asarray(pts, dtype=np.float32)
        g.fine_twig(pts_arr, col_fn, r0=0.95 if k % 3 == 0 else 0.55, r1=0.55, smooth=True)
        for fk in (2, 3):
            if rng.rand() < 0.72:
                fa = a + rng.choice([-1, 1]) * rng.uniform(0.35, 0.85)
                fp0 = pts_arr[fk]
                fp1 = fp0 + v3(math.cos(fa) * rng.uniform(7, 15), math.sin(fa) * rng.uniform(7, 15), rng.uniform(10, 20))
                g.fine_twig([fp0, (fp0 + fp1) * 0.5 + v3(0, 0, 2), fp1], col_fn, r0=0.55, r1=0.55, smooth=False)
        _add_micro_sprigs(g, pts_arr, SHRUB_SAGE, rng, density=0.45, sprig_len=3.6, seed=310 + k)
    return g


def shrub_straw():
    """Airy spreading sun-bleached golden-straw fine-twigged brush."""
    rng = np.random.RandomState(321)
    g = Grid(134, 134, 98)

    def col_fn(pos, t):
        h_f = np.clip(pos[:, 2] / 78.0, 0.0, 1.0)
        n = noise3(pos, 3.2, 321)
        return pick(SHRUB_STRAW, np.clip(0.10 + 0.52 * h_f + 0.20 * t + 0.24 * n, 0.0, 1.0))

    g.blob(v3(0, 0, 2.5), (8.5, 8.5, 4.0), lambda p, r: pick(SHRUB_STRAW, np.clip(0.08 + 0.25 * noise3(p, 2.0, 321), 0, 1)),
           amp=0.35, seed=321, flat_bottom=0)

    n_stems = 26
    for k in range(n_stems):
        a = k / n_stems * 2 * math.pi + rng.uniform(-0.20, 0.20)
        outer = (k % 3) != 0
        h = rng.uniform(46.0, 82.0) if not outer else rng.uniform(36.0, 72.0)
        sp = rng.uniform(28.0, 54.0) if outer else rng.uniform(14.0, 30.0)
        p0 = v3(math.cos(a) * rng.uniform(1.0, 6.0), math.sin(a) * rng.uniform(1.0, 6.0), 1.0)
        pts = [p0]
        for s in range(1, 5):
            f = s / 4.0
            da = a + rng.uniform(-0.25, 0.25)
            r_cur = sp * (f ** 1.1)
            z_cur = h * (f ** 0.82)
            pts.append(v3(math.cos(da) * r_cur, math.sin(da) * r_cur, max(2.0, z_cur)))
        pts_arr = np.asarray(pts, dtype=np.float32)
        g.fine_twig(pts_arr, col_fn, r0=0.95 if k % 4 == 0 else 0.55, r1=0.55, smooth=True)
        for fk in (1, 2, 3):
            if rng.rand() < 0.65:
                fa = a + rng.choice([-1, 1]) * rng.uniform(0.30, 0.80)
                fp0 = pts_arr[fk]
                fp1 = fp0 + v3(math.cos(fa) * rng.uniform(8, 17), math.sin(fa) * rng.uniform(8, 17), rng.uniform(10, 22))
                g.fine_twig([fp0, fp1], col_fn, r0=0.55, r1=0.55, smooth=False)
        _add_micro_sprigs(g, pts_arr, SHRUB_STRAW, rng, density=0.35, sprig_len=3.2, seed=330 + k)
    return g


def shrub_olive():
    """Compact low wispy olive-ochre sagebrush tuft."""
    rng = np.random.RandomState(341)
    g = Grid(96, 96, 70)

    def col_fn(pos, t):
        h_f = np.clip(pos[:, 2] / 52.0, 0.0, 1.0)
        n = noise3(pos, 2.8, 341)
        return pick(SHRUB_OLIVE, np.clip(0.08 + 0.50 * h_f + 0.22 * t + 0.26 * n, 0.0, 1.0))

    g.blob(v3(0, 0, 2.5), (9.0, 9.0, 4.5), lambda p, r: pick(SHRUB_OLIVE, np.clip(0.08 + 0.22 * noise3(p, 2.0, 341), 0, 1)),
           amp=0.40, seed=341, flat_bottom=0)

    n_stems = 28
    for k in range(n_stems):
        a = k / n_stems * 2 * math.pi + rng.uniform(-0.22, 0.22)
        h = rng.uniform(26.0, 54.0)
        sp = rng.uniform(14.0, 34.0)
        p0 = v3(math.cos(a) * rng.uniform(1.0, 6.0), math.sin(a) * rng.uniform(1.0, 6.0), 1.0)
        pts = [
            p0,
            v3(math.cos(a + rng.uniform(-0.2, 0.2)) * sp * 0.45, math.sin(a + rng.uniform(-0.2, 0.2)) * sp * 0.45, h * 0.52),
            v3(math.cos(a + rng.uniform(-0.25, 0.25)) * sp, math.sin(a + rng.uniform(-0.25, 0.25)) * sp, h),
        ]
        pts_arr = np.asarray(pts, dtype=np.float32)
        g.fine_twig(pts_arr, col_fn, r0=0.55, r1=0.55, smooth=True)
        if rng.rand() < 0.70:
            fa = a + rng.choice([-1, 1]) * rng.uniform(0.35, 0.9)
            fp0 = pts_arr[1]
            fp1 = fp0 + v3(math.cos(fa) * rng.uniform(6, 13), math.sin(fa) * rng.uniform(6, 13), rng.uniform(8, 16))
            g.fine_twig([fp0, fp1], col_fn, r0=0.55, r1=0.55, smooth=False)
        _add_micro_sprigs(g, pts_arr, SHRUB_OLIVE, rng, density=0.62, sprig_len=3.8, seed=350 + k)
    return g


def shrub_twig():
    """Sparse gnarled dark-brown forked dry desert twigs (bare dead brush)."""
    rng = np.random.RandomState(361)
    g = Grid(102, 102, 74)

    def col_fn(pos, t):
        n = noise3(pos, 2.8, 361)
        return pick(SHRUB_TWIG, np.clip(0.14 + 0.48 * t + 0.36 * n, 0.0, 1.0))

    g.blob(v3(0, 0, 2.0), (5.5, 5.5, 3.0), lambda p, r: pick(SHRUB_TWIG, np.clip(0.10 + 0.25 * noise3(p, 2.0, 361), 0, 1)),
           amp=0.35, seed=361, flat_bottom=0)

    def grow_bare(p0: np.ndarray, d: np.ndarray, length: float, r0: float, depth: int):
        d = norm3(d)
        pts = [p0]
        cur = p0.copy()
        dd = d.copy()
        for _ in range(3):
            dd = norm3(dd + v3(rng.uniform(-0.48, 0.48), rng.uniform(-0.48, 0.48), rng.uniform(0.05, 0.45)))
            cur = cur + dd * (length / 3.0)
            cur[2] = max(cur[2], 2.0)
            pts.append(cur.copy())
        g.fine_twig(pts, col_fn, r0=r0, r1=max(0.55, r0 * 0.55), smooth=False)
        if depth <= 0:
            return
        for _ in range(2):
            idx = rng.randint(1, len(pts))
            side = v3(rng.uniform(-1.0, 1.0), rng.uniform(-1.0, 1.0), rng.uniform(0.25, 0.9))
            grow_bare(pts[idx], dd * 0.45 + side * 0.75, length * rng.uniform(0.52, 0.72), 0.55, depth - 1)

    n_main = 10
    for k in range(n_main):
        a = k / n_main * 2 * math.pi + rng.uniform(-0.25, 0.25)
        start = v3(math.cos(a) * rng.uniform(1.0, 4.5), math.sin(a) * rng.uniform(1.0, 4.5), 1.5)
        d0 = v3(math.cos(a) * rng.uniform(0.70, 1.15), math.sin(a) * rng.uniform(0.70, 1.15), rng.uniform(0.72, 1.18))
        grow_bare(start, d0, length=rng.uniform(24.0, 38.0), r0=1.25 if k % 2 == 0 else 0.85, depth=2)
    return g


def dry_grass_tuft():
    """Slender vertical clump of sun-bleached golden dry desert grass/reed stalks."""
    rng = np.random.RandomState(381)
    g = Grid(72, 72, 92)

    def col_fn(pos, t):
        h_f = np.clip(pos[:, 2] / 76.0, 0.0, 1.0)
        n = noise3(pos, 3.0, 381)
        return pick(DRY_GRASS, np.clip(0.08 + 0.58 * h_f + 0.18 * t + 0.20 * n, 0.0, 1.0))

    n_stalks = 24
    for k in range(n_stalks):
        a = k * 2.39996 + rng.uniform(-0.2, 0.2)
        rb = rng.uniform(0.0, 9.5)
        h = rng.uniform(36.0, 78.0) * (1.0 - 0.025 * rb)
        flare = rb * rng.uniform(1.35, 2.25) + rng.uniform(2.0, 8.0)
        p0 = v3(math.cos(a) * rb, math.sin(a) * rb, 0.5)
        p1 = v3(math.cos(a) * (rb + flare * 0.25), math.sin(a) * (rb + flare * 0.25), h * 0.50)
        p2 = v3(math.cos(a + rng.uniform(-0.15, 0.15)) * (rb + flare), math.sin(a + rng.uniform(-0.15, 0.15)) * (rb + flare), h)
        g.fine_twig([p0, p1, p2], col_fn, r0=0.95 if k % 3 == 0 else 0.55, r1=0.55, smooth=True)
    return g


# ---------------------------------------------------------------------------------------
# 7. FALLEN DRY DESERT DEADWOOD (desert_branch, desert_log)
# ---------------------------------------------------------------------------------------
def desert_branch():
    """Gnarled branched dry grey-brown desert stick lying on sand."""
    g = Grid(150, 140, 44)

    def wood_col(pos, t):
        n = noise3(pos, 3.2, 401)
        streak = noise3(pos * np.array([0.35, 0.35, 1.8], dtype=np.float32), 3.0, 402)
        return pick(DEADWOOD, np.clip(0.10 + 0.45 * n + 0.35 * streak + 0.10 * (pos[:, 2] / 22.0), 0.0, 1.0))

    pts = [
        -ISO_R * 52 + ISO_F * 6 + v3(0, 0, 4),
        -ISO_R * 26 - ISO_F * 4 + v3(0, 0, 5),
        v3(0, 0, 6) + ISO_F * 5,
        ISO_R * 28 - ISO_F * 2 + v3(0, 0, 4.5),
        ISO_R * 56 + ISO_F * 4 + v3(0, 0, 3.5),
    ]
    g.stroke(pts, [2.2, 3.3, 3.8, 3.0, 1.6], wood_col, smooth=False, step=0.6)

    b1 = [pts[1], pts[1] - ISO_R * 18 - ISO_F * 18 + v3(0, 0, 7), pts[1] - ISO_R * 30 - ISO_F * 24 + v3(0, 0, 12)]
    g.stroke(b1, [2.5, 1.8, 0.9], wood_col, smooth=False, step=0.55)
    g.fine_twig([b1[1], b1[1] - ISO_R * 6 - ISO_F * 14 + v3(0, 0, 13)], wood_col, r0=1.2, r1=0.55, smooth=False)

    b2 = [pts[2], pts[2] - ISO_R * 12 + ISO_F * 22 + v3(0, 0, 5), pts[2] - ISO_R * 24 + ISO_F * 32 + v3(0, 0, 9)]
    g.stroke(b2, [2.8, 2.0, 0.9], wood_col, smooth=False, step=0.55)
    g.fine_twig([b2[1], b2[1] + ISO_R * 8 + ISO_F * 14 + v3(0, 0, 10)], wood_col, r0=1.2, r1=0.55, smooth=False)

    b3 = [pts[3], pts[3] + ISO_R * 12 - ISO_F * 16 + v3(0, 0, 10), pts[3] + ISO_R * 20 - ISO_F * 22 + v3(0, 0, 18)]
    g.stroke(b3, [2.2, 1.5, 0.8], wood_col, smooth=False, step=0.55)

    b4 = [pts[3], pts[3] + ISO_R * 16 + ISO_F * 14 + v3(0, 0, 3.5)]
    g.fine_twig(b4, wood_col, r0=1.6, r1=0.55, smooth=False)
    return g


def desert_log():
    """Weathered split sun-bleached desert deadwood log with broken stub."""
    g = Grid(160, 150, 68)

    axis = norm3(ISO_R * 0.95 - ISO_F * 0.30)
    side = norm3(np.cross(v3(0, 0, 1), axis))
    p0 = -axis * 54 + v3(0, 0, 7.5)
    p1 = axis * 56 + v3(0, 0, 6.8)

    X, Y, Z = np.meshgrid(np.arange(-68, 69), np.arange(-64, 65), np.arange(0, 24), indexing="ij")
    pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1).astype(np.float32) + 0.5
    rel = pos - p0[None, :]
    t_ax = rel @ axis
    l_s = rel @ side
    l_z = pos[:, 2] - (7.5 - 0.006 * t_ax)
    length = float(np.linalg.norm(p1 - p0))
    u = t_ax / length

    ang = np.arctan2(l_z, l_s)
    r_base = 8.8 - 1.8 * u + 1.2 * (noise3(pos * np.array([0.3, 0.3, 1.0], dtype=np.float32), 4.5, 411) - 0.5)
    end_n = (noise3(pos, 5.5, 412) - 0.5) * 14.0
    in_len = (t_ax >= end_n) & (t_ax <= length + end_n)
    r_cur = np.hypot(l_s, l_z)
    fissure = (np.sin(ang * 7.0 + t_ax * 0.04) < -0.78) & (r_cur > r_base - 2.2)
    top_split = (np.abs(l_s - 1.5 * np.sin(t_ax * 0.08)) < 1.8) & (l_z > 1.0) & (u > 0.15) & (u < 0.82)
    m = in_len & (r_cur <= r_base) & (~fissure) & (~top_split)
    if m.any():
        ijk = np.stack([X.ravel()[m], Y.ravel()[m], Z.ravel()[m]], axis=1).astype(np.int32)
        pm = pos[m]
        n = noise3(pm, 3.0, 413)
        grain = noise3(pm * np.array([0.22, 0.22, 1.4], dtype=np.float32), 2.8, 414)
        top_b = np.clip((pm[:, 2] - 4.0) / 14.0, 0.0, 1.0)
        col = pick(DEADWOOD, np.clip(0.12 + 0.38 * grain + 0.25 * n + 0.25 * top_b, 0.0, 1.0))
        g._put(ijk, col, MAT_CLOTH)

    def stub_col(pos, t):
        n = noise3(pos, 3.0, 415)
        return pick(DEADWOOD, np.clip(0.18 + 0.42 * t + 0.35 * n, 0.0, 1.0))

    s0 = p0 + axis * 30 + v3(0, 0, 3)
    s1 = s0 - axis * 20 - side * 14 + v3(0, 0, 18)
    s2 = s1 - axis * 18 - side * 10 + v3(0, 0, 17)
    g.stroke([s0, s1, s2], [4.2, 2.8, 1.4], stub_col, smooth=False, step=0.6)
    g.fine_twig([s1, s1 - axis * 6 - side * 14 + v3(0, 0, 12)], stub_col, r0=1.8, r1=0.65, smooth=False)

    st2 = p0 + axis * 72 + side * 6 + v3(0, 0, 4)
    g.stroke([st2, st2 + axis * 10 + side * 10 + v3(0, 0, 6)], [2.8, 1.3], stub_col, smooth=False, step=0.6)
    return g


# ---------------------------------------------------------------------------------------
# 8. UNIFIED WARM-SANDSTONE COMPACT DESERT ROCKS (9 models — ONE color family & SMALLER!)
#    Sharp angular strata, crisp vertical fractures & bevels at 1/84u with ROCK_SANDSTONE.
# ---------------------------------------------------------------------------------------
def _cleaved_column(g: Grid, cx: float, cy: float, z0: float, z1: float, rx: float, ry: float,
                    seed: int, n_sides: int = 5, taper: float = 0.56, step_h: float = 4.0,
                    top_tilt: tuple[float, float] = (0.28, -0.18), rot: float = 0.0,
                    flute_amp: float = 0.14):
    """Crisp angular faceted sandstone column with fine stepped strata ledges & cleaved angled peak."""
    rng = np.random.RandomState(seed)
    angs = np.linspace(0, 2 * math.pi, n_sides, endpoint=False) + rot + rng.uniform(-0.18, 0.18, n_sides)
    r_facs = rng.uniform(0.82, 1.18, n_sides)

    pad_x = int(math.ceil(rx * 1.45)) + 3
    pad_y = int(math.ceil(ry * 1.45)) + 3
    x0, x1 = int(math.floor(cx - pad_x)), int(math.ceil(cx + pad_x))
    y0, y1 = int(math.floor(cy - pad_y)), int(math.ceil(cy + pad_y))
    iz0, iz1 = max(0, int(math.floor(z0))), int(math.ceil(z1 + max(rx, ry) * 0.45))
    iz1 = min(iz1, g.nz - 1)
    if iz0 > iz1:
        return

    X, Y, Z = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1), np.arange(iz0, iz1 + 1), indexing="ij")
    pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1).astype(np.float32) + 0.5
    dx = pos[:, 0] - cx
    dy = pos[:, 1] - cy
    z = pos[:, 2]

    h_span = max(1.0, z1 - z0)
    step_idx = np.floor((z - z0) / step_h)
    n_steps = max(1.0, math.ceil(h_span / step_h))
    step_t = np.clip(step_idx / n_steps, 0.0, 1.0)
    stratum_jut = 1.0 + 0.075 * np.sin(step_idx * 2.37 + seed)
    scale_z = (1.0 - (1.0 - taper) * (step_t ** 1.08)) * stratum_jut

    d_poly = np.zeros(len(pos), dtype=np.float32)
    for a, rf in zip(angs, r_facs):
        nx_f, ny_f = math.cos(a), math.sin(a)
        proj = (dx / (rx * rf)) * nx_f + (dy / (ry * rf)) * ny_f
        d_poly = np.maximum(d_poly, proj)

    # Fine vertical fracture flutes scaled to column size for razor-crisp sandstone facets
    q_xy = max(1.5, min(2.5, rx * 0.14))
    v_pos = np.stack([np.floor(pos[:, 0] / q_xy) * q_xy, np.floor(pos[:, 1] / q_xy) * q_xy, pos[:, 2] * 0.10], axis=1)
    flute = (noise3(v_pos, max(4.5, rx * 0.45), seed + 3) - 0.5) * 2.0 * flute_amp

    # Sharp cleaved angled top roof plane (1v crisp beveled peak)
    tx, ty = top_tilt
    top_plane = z1 + dx * tx + dy * ty
    top_step = np.floor(top_plane)

    m = (d_poly / np.maximum(0.18, scale_z) + flute < 1.0) & (z <= top_step) & (z >= z0)
    if not m.any():
        return
    ijk = np.stack([X.ravel()[m], Y.ravel()[m], Z.ravel()[m]], axis=1).astype(np.int32)
    g._put(ijk, np.full((len(ijk), 3), 0.5, dtype=np.float32), MAT_CLOTH)


def _carve_vertical_crack(g: Grid, cx: float, cy: float, ang: float, length: float, width: float, z0: float, z1: float):
    """Carve a crisp narrow vertical fracture cleft right into a sandstone rock mass."""
    d = v3(math.cos(ang), math.sin(ang), 0.0)
    n_v = v3(-d[1], d[0], 0.0)
    pad = int(math.ceil(length * 0.6 + width + 2))
    x0, x1 = int(math.floor(cx - pad)), int(math.ceil(cx + pad))
    y0, y1 = int(math.floor(cy - pad)), int(math.ceil(cy + pad))
    iz0, iz1 = max(0, int(math.floor(z0))), min(g.nz - 1, int(math.ceil(z1)))
    X, Y, Z = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1), np.arange(iz0, iz1 + 1), indexing="ij")
    dx = X.ravel().astype(np.float32) - cx
    dy = Y.ravel().astype(np.float32) - cy
    along = dx * d[0] + dy * d[1]
    perp = dx * n_v[0] + dy * n_v[1]
    m = (np.abs(along) <= length * 0.5) & (np.abs(perp) <= width * 0.5)
    if m.any():
        ijk = np.stack([X.ravel()[m], Y.ravel()[m], Z.ravel()[m]], axis=1).astype(np.int32)
        g.carve_idx(ijk)


def _shade_rock(g: Grid, strata_h: float = 5.5,
                strata_normal: tuple[float, float, float] = (0.0, 0.0, 1.0),
                seed: int = 1, top_lift: float = 0.25):
    """Unified warm desert sandstone strata shading across ALL 9 rocks (ROCK_SANDSTONE)."""
    ii, jj, kk = np.where(g.occ)
    if len(ii) == 0:
        return
    x = (ii - g.nx // 2).astype(np.float32) + 0.5
    y = (jj - g.ny // 2).astype(np.float32) + 0.5
    z = kk.astype(np.float32) + 0.5
    pos = np.stack([x, y, z], axis=1)

    sn = np.asarray(strata_normal, dtype=np.float32)
    sn = sn / (np.linalg.norm(sn) + 1e-6)
    s_coord = pos @ sn

    # Mild geological warp + crisp alternating sedimentary bands + dark thin bedding seams
    warp = (noise3(pos * np.array([0.8, 0.8, 0.3], dtype=np.float32), 14.0, seed + 1) - 0.5) * 3.0
    sw = s_coord + warp
    band = np.sin(sw * (2.0 * math.pi / strata_h)) * 0.5 + 0.5
    fine = np.sin(sw * (2.0 * math.pi / (strata_h * 0.42)) + 1.1) * 0.5 + 0.5
    seam = (np.abs(np.sin(sw * (math.pi / strata_h))) < 0.16).astype(np.float32)
    grain = noise3(pos, 2.4, seed + 7)
    z_max = max(8.0, float(z.max()))
    base_dark = np.clip(1.0 - z / min(18.0, z_max * 0.35), 0.0, 1.0) * 0.12

    o = g.occ
    is_top = np.ones(len(ii), dtype=bool)
    has_above = kk + 1 < g.nz
    is_top[has_above] = ~o[ii[has_above], jj[has_above], kk[has_above] + 1]

    is_under = np.zeros(len(ii), dtype=bool)
    has_below = kk > 0
    is_under[has_below] = ~o[ii[has_below], jj[has_below], kk[has_below] - 1]

    val = (
        0.26
        + 0.26 * band
        + 0.12 * fine
        + 0.16 * grain
        - 0.24 * seam
        - base_dark
        + top_lift * is_top.astype(np.float32)
        - 0.18 * is_under.astype(np.float32)
    )
    g.rgb[ii, jj, kk] = pick(ROCK_SANDSTONE, np.clip(val, 0.0, 1.0)).astype(np.float16)


def rock_spire_red():
    """Tall jagged sandstone vertical-fracture spire (~112v = 0.81x hero, unified sandstone color)."""
    g = Grid(114, 114, 132)
    _cleaved_column(g, 1, -1, 0, 112, rx=16, ry=15, seed=501, n_sides=5, taper=0.32, step_h=4.6, top_tilt=(-0.36, 0.25), rot=0.3, flute_amp=0.18)
    _cleaved_column(g, -3, 3, 0, 104, rx=13, ry=12, seed=502, n_sides=5, taper=0.36, step_h=4.4, top_tilt=(0.25, -0.30), rot=0.9, flute_amp=0.16)
    # Jagged left-front secondary pinnacle separated by sharp cleft
    _cleaved_column(g, -16, -10, 0, 72, rx=12, ry=11, seed=503, n_sides=5, taper=0.32, step_h=4.0, top_tilt=(0.45, 0.35), rot=0.5, flute_amp=0.18)
    _cleaved_column(g, -22, -6, 0, 44, rx=9, ry=8.5, seed=504, n_sides=5, taper=0.45, step_h=3.6, top_tilt=(0.35, 0.20), rot=1.2, flute_amp=0.16)
    # Right stepped fracture buttress & vertical rib columns
    _cleaved_column(g, 15, 8, 0, 68, rx=13, ry=12, seed=505, n_sides=5, taper=0.44, step_h=4.2, top_tilt=(-0.42, -0.20), rot=0.2, flute_amp=0.18)
    _cleaved_column(g, 22, 12, 0, 36, rx=10, ry=9.5, seed=506, n_sides=5, taper=0.52, step_h=3.5, top_tilt=(-0.30, -0.15), rot=0.8, flute_amp=0.15)
    # Front-right angular stepped cliff shoulder
    _cleaved_column(g, 9, -15, 0, 58, rx=11, ry=10.5, seed=507, n_sides=5, taper=0.42, step_h=3.8, top_tilt=(-0.22, 0.38), rot=0.6, flute_amp=0.18)
    _cleaved_column(g, 16, -11, 0, 30, rx=9, ry=8, seed=508, n_sides=5, taper=0.55, step_h=3.2, top_tilt=(-0.30, 0.20), rot=1.1, flute_amp=0.15)
    # Back-left buttress & low front talus rib
    _cleaved_column(g, -10, 13, 0, 62, rx=12, ry=11, seed=509, n_sides=5, taper=0.46, step_h=4.0, top_tilt=(0.25, -0.35), rot=0.4, flute_amp=0.16)
    _cleaved_column(g, -6, -21, 0, 26, rx=9.5, ry=8, seed=510, n_sides=5, taper=0.55, step_h=3.2, top_tilt=(0.20, 0.40), rot=0.7, flute_amp=0.14)
    # Crisp vertical canyon fractures
    _carve_vertical_crack(g, -8.5, -6.5, ang=math.radians(135), length=22, width=2.2, z0=22, z1=86)
    _carve_vertical_crack(g, 8.5, 3.0, ang=math.radians(125), length=18, width=2.0, z0=24, z1=78)
    _shade_rock(g, strata_h=6.2, seed=501, top_lift=0.25)
    return g


def rock_fin_tilt():
    """Sharp ~40° tilted parallel layered sandstone fin (~90v = 0.65x hero, unified sandstone color)."""
    g = Grid(134, 134, 108)
    tilt_rad = math.radians(40.0)
    u_spine = norm3(ISO_R * math.sin(tilt_rad) + v3(0, 0, math.cos(tilt_rad)))
    n_plate = norm3(-ISO_R * math.cos(tilt_rad) + v3(0, 0, math.sin(tilt_rad)))
    v_depth = ISO_F

    X, Y, Z = np.meshgrid(np.arange(-62, 63), np.arange(-62, 63), np.arange(0, 102), indexing="ij")
    xf = X.ravel().astype(np.float32) + 0.5
    yf = Y.ravel().astype(np.float32) + 0.5
    zf = Z.ravel().astype(np.float32) + 0.5
    ox, oy = -ISO_R[0] * 7.5, -ISO_R[1] * 7.5
    rx, ry, rz = xf - ox, yf - oy, zf

    lu = rx * u_spine[0] + ry * u_spine[1] + rz * u_spine[2]
    ln = rx * n_plate[0] + ry * n_plate[1] + rz * n_plate[2]
    lv = rx * v_depth[0] + ry * v_depth[1] + rz * v_depth[2]

    coarse = (lu >= -10.0) & (lu <= 116.0) & (ln >= -35.0) & (ln <= 21.0) & (np.abs(lv) <= 32.0)
    idx_c = np.where(coarse)[0]
    if len(idx_c) == 0:
        return g

    pos_c = np.stack([xf[idx_c], yf[idx_c], zf[idx_c]], axis=1)
    lu_c, ln_c, lv_c = lu[idx_c], ln[idx_c], lv[idx_c]
    q_pos = np.floor(pos_c / 2.0) * 2.0
    n_brk = (noise3(q_pos, 6.0, 521) - 0.5) * 7.5
    n_fine = (noise3(pos_c, 3.5, 522) - 0.5) * 1.4

    # 7 sheared parallel sedimentary plates tapering sharply to a jagged ~40° diagonal ridge
    slabs = [
        # (ln_c, thick, max_lu, v_center, v_half)
        (12.5,  5.8,  72.0, -4.0, 14.0),
        ( 5.8,  6.4, 108.0, -1.0, 18.0),
        (-1.2,  6.0, 100.0,  2.0, 20.0),
        (-8.0,  5.8,  86.0, -1.0, 22.0),
        (-14.8, 5.6,  70.0,  3.0, 21.0),
        (-21.2, 5.2,  52.0,  5.0, 18.0),
        (-27.2, 5.0,  36.0,  7.0, 14.0),
    ]
    occ_c = np.zeros(len(idx_c), dtype=bool)
    for ln_mid, p_th, max_u, vc, vh in slabs:
        u_step = np.floor(lu_c / 4.2) * 4.2
        u_st = np.clip(u_step / max_u, 0.0, 1.0)
        v_lim = vh * (1.0 - 0.80 * (u_st ** 1.05))
        plate_lim = p_th * 0.5 * (1.0 - 0.36 * (u_st ** 1.3))
        in_slab = (
            (lu_c >= -8.0)
            & (lu_c <= max_u + n_brk * 1.25)
            & (np.abs(ln_c - ln_mid) <= plate_lim + n_fine * 0.40)
            & (np.abs(lv_c - vc) <= np.maximum(1.6, v_lim + n_brk * 0.58))
        )
        occ_c |= in_slab

    if occ_c.any():
        sel = idx_c[occ_c]
        ijk = np.stack([X.ravel()[sel], Y.ravel()[sel], Z.ravel()[sel]], axis=1).astype(np.int32)
        g._put(ijk, np.full((len(ijk), 3), 0.5, dtype=np.float32), MAT_CLOTH)

    _shade_rock(g, strata_h=6.0, strata_normal=tuple(n_plate), seed=521, top_lift=0.26)
    return g


def rock_cluster_tan():
    """Compact stepped vertical sandstone boulder trio (~58v = 0.42x hero)."""
    g = Grid(86, 86, 72)
    _cleaved_column(g, -7, 6, 0, 58, rx=11, ry=10, seed=531, n_sides=5, taper=0.58, step_h=3.8, top_tilt=(-0.18, 0.14), rot=0.4, flute_amp=0.14)
    _cleaved_column(g, 9, 3, 0, 38, rx=11, ry=10, seed=532, n_sides=4, taper=0.68, step_h=3.6, top_tilt=(-0.22, -0.10), rot=0.7, flute_amp=0.14)
    _cleaved_column(g, -11, -8, 0, 28, rx=9, ry=8, seed=533, n_sides=5, taper=0.62, step_h=3.2, top_tilt=(0.24, 0.22), rot=1.0, flute_amp=0.15)
    _cleaved_column(g, 10, -12, 0, 19, rx=9, ry=7.5, seed=534, n_sides=5, taper=0.58, step_h=3.0, top_tilt=(-0.16, 0.25), rot=0.2, flute_amp=0.12)
    _carve_vertical_crack(g, 1, 2, ang=math.radians(135), length=17, width=2.0, z0=10, z1=44)
    _shade_rock(g, strata_h=5.2, seed=531, top_lift=0.25)
    return g


def rock_cluster_red():
    """Compact chiseled sandstone jagged crag pinnacle cluster (~54v = 0.39x hero)."""
    g = Grid(82, 82, 68)
    _cleaved_column(g, 0, 2, 0, 54, rx=11, ry=10, seed=541, n_sides=5, taper=0.42, step_h=3.6, top_tilt=(-0.40, 0.25), rot=0.35, flute_amp=0.18)
    _cleaved_column(g, -11, -5, 0, 31, rx=8.5, ry=8, seed=542, n_sides=5, taper=0.44, step_h=3.2, top_tilt=(0.35, 0.30), rot=0.85, flute_amp=0.17)
    _cleaved_column(g, 12, 1, 0, 26, rx=8.5, ry=7.5, seed=543, n_sides=5, taper=0.48, step_h=3.0, top_tilt=(-0.38, -0.15), rot=0.15, flute_amp=0.16)
    _cleaved_column(g, 2, -11, 0, 22, rx=8, ry=7, seed=544, n_sides=5, taper=0.52, step_h=3.0, top_tilt=(-0.15, 0.35), rot=1.1, flute_amp=0.15)
    _carve_vertical_crack(g, -5.5, -1.0, ang=math.radians(130), length=15, width=2.0, z0=8, z1=40)
    _shade_rock(g, strata_h=5.0, seed=541, top_lift=0.25)
    return g


def rock_cluster_ochre():
    """Compact angular twin sandstone crags split by V-notch + detached front stone (~50v = 0.36x hero)."""
    g = Grid(92, 92, 64)
    _cleaved_column(g, -5, 3, 0, 50, rx=12, ry=10.5, seed=551, n_sides=5, taper=0.46, step_h=3.6, top_tilt=(-0.35, 0.22), rot=0.5, flute_amp=0.16)
    _cleaved_column(g, 14, 6, 0, 38, rx=10.5, ry=9, seed=552, n_sides=5, taper=0.44, step_h=3.4, top_tilt=(-0.42, -0.18), rot=0.95, flute_amp=0.16)
    _cleaved_column(g, -17, -7, 0, 25, rx=8, ry=7, seed=553, n_sides=5, taper=0.48, step_h=3.0, top_tilt=(0.38, 0.25), rot=0.2, flute_amp=0.15)
    _cleaved_column(g, 6, -16, 0, 9, rx=6.5, ry=5.2, seed=554, n_sides=5, taper=0.62, step_h=2.5, top_tilt=(-0.15, 0.22), rot=0.6, flute_amp=0.10)
    _carve_vertical_crack(g, 5.5, 4.0, ang=math.radians(135), length=18, width=2.2, z0=5, z1=44)
    _shade_rock(g, strata_h=5.0, seed=551, top_lift=0.25)
    return g


def rock_blocks_gold():
    """Compact chunky stepped angular sandstone twin boulders (~46v = 0.33x hero)."""
    g = Grid(98, 98, 60)
    _cleaved_column(g, -10, 7, 0, 46, rx=14, ry=12.5, seed=561, n_sides=5, taper=0.45, step_h=3.5, top_tilt=(-0.26, 0.16), rot=0.45, flute_amp=0.13)
    _cleaved_column(g, 19, 6, 0, 26, rx=10.5, ry=9.5, seed=562, n_sides=4, taper=0.68, step_h=3.2, top_tilt=(-0.14, 0.18), rot=0.85, flute_amp=0.12)
    _cleaved_column(g, -1, -13, 0, 19, rx=10.5, ry=9, seed=563, n_sides=5, taper=0.62, step_h=3.0, top_tilt=(0.12, 0.24), rot=0.25, flute_amp=0.12)
    _shade_rock(g, strata_h=4.8, seed=561, top_lift=0.25)
    return g


def rock_pebbles():
    """Loose flat scatter of 9 crisp faceted sandstone pebbles (~18v = 0.13x hero)."""
    g = Grid(122, 122, 30)
    pebbles = [
        (-13, 16, 18, 9.0, 7.8, 0.4, 571),
        (26, -12, 14, 8.5, 6.8, 0.9, 572),
        (-34, -11, 11, 7.2, 6.0, 0.2, 573),
        (19, 20, 12, 6.8, 6.0, 1.1, 574),
        (2, -1, 9, 7.8, 5.6, 0.6, 575),
        (-32, 11, 8, 5.6, 4.8, 0.8, 576),
        (-13, -26, 7, 5.0, 4.4, 1.3, 577),
        (36, 10, 8, 5.4, 4.8, 0.3, 578),
        (10, -28, 7, 4.8, 4.4, 0.5, 579),
    ]
    for cx, cy, h, rx, ry, rot, sd in pebbles:
        _cleaved_column(g, cx, cy, 0, h, rx=rx, ry=ry, seed=sd, n_sides=5, taper=0.56, step_h=2.4,
                        top_tilt=(0.18 * math.cos(rot), 0.18 * math.sin(rot)), rot=rot, flute_amp=0.10)
    _shade_rock(g, strata_h=4.0, seed=571, top_lift=0.26)
    return g


def rock_rubble_mound():
    """Compact jagged sandstone mound ringed by crisp loose rubble stones (~42v = 0.30x hero)."""
    g = Grid(108, 108, 56)
    _cleaved_column(g, 2, 4, 0, 42, rx=14, ry=12.5, seed=581, n_sides=5, taper=0.38, step_h=3.2, top_tilt=(-0.28, 0.22), rot=0.3, flute_amp=0.16)
    _cleaved_column(g, -11, 8, 0, 24, rx=9.5, ry=8.5, seed=582, n_sides=5, taper=0.55, step_h=2.8, top_tilt=(0.25, 0.15), rot=0.9, flute_amp=0.14)
    rubble = [
        (-22, -3, 15, 8.2, 7.2, 0.5, 583),
        (21, 11, 16, 7.8, 6.8, 1.1, 584),
        (20, -9, 13, 7.4, 6.4, 0.2, 585),
        (-14, -16, 11, 6.8, 5.8, 0.8, 586),
        (2, -18, 12, 6.8, 5.8, 0.4, 587),
        (12, -22, 8, 5.2, 4.6, 1.3, 588),
        (-26, 8, 9, 5.6, 4.8, 0.7, 589),
        (26, 0, 8, 5.2, 4.4, 0.1, 590),
    ]
    for cx, cy, h, rx, ry, rot, sd in rubble:
        _cleaved_column(g, cx, cy, 0, h, rx=rx, ry=ry, seed=sd, n_sides=5, taper=0.55, step_h=2.6,
                        top_tilt=(0.20 * math.cos(rot), 0.20 * math.sin(rot)), rot=rot, flute_amp=0.12)
    _shade_rock(g, strata_h=4.6, seed=581, top_lift=0.25)
    return g


def rock_eroded():
    """Compact weathered horseshoe-cratered sandstone cluster + loose chips (~36v = 0.26x hero)."""
    g = Grid(112, 112, 50)
    rim_blocks = [
        (-14, 8, 35, 11.5, 9.8, 0.4, 601),
        (7, 15, 36, 11.5, 9.8, 0.9, 602),
        (-4, 17, 29, 10.8, 9.0, 0.2, 603),
        (19, 4, 23, 9.5, 8.5, 1.2, 604),
        (-18, -5, 21, 9.0, 8.0, 0.6, 605),
    ]
    for cx, cy, h, rx, ry, rot, sd in rim_blocks:
        _cleaved_column(g, cx, cy, 0, h, rx=rx, ry=ry, seed=sd, n_sides=5, taper=0.58, step_h=2.8,
                        top_tilt=(0.22 * math.cos(rot), 0.22 * math.sin(rot)), rot=rot, flute_amp=0.18)

    # Carve open eroded crater bowl facing camera (+X, -Y) + crisp honeycomb pockmarks
    X, Y, Z = np.meshgrid(np.arange(-34, 35), np.arange(-32, 33), np.arange(3, 42), indexing="ij")
    pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1).astype(np.float32) + 0.5
    d_bowl = np.sqrt(((pos[:, 0] - 4.0) / 14.0) ** 2 + ((pos[:, 1] + 4.0) / 13.0) ** 2 + ((pos[:, 2] - 20.0) / 19.0) ** 2)
    pock = noise3(pos, 3.6, 610)
    carve_m = (d_bowl < 1.0) | ((pock > 0.72) & (pos[:, 2] > 5.0))
    if carve_m.any():
        ijk_c = np.stack([X.ravel()[carve_m], Y.ravel()[carve_m], Z.ravel()[carve_m]], axis=1).astype(np.int32)
        g.carve_idx(ijk_c)

    chips = [
        (-24, -15, 9, 5.8, 4.8, 0.3, 611),
        (-9, -21, 8, 5.2, 4.4, 0.8, 612),
        (8, -21, 9, 5.8, 4.8, 0.5, 613),
        (23, -12, 10, 6.2, 5.2, 1.1, 614),
        (29, -1, 7, 4.8, 4.2, 0.2, 615),
        (-28, 3, 8, 4.8, 4.2, 0.9, 616),
        (3, -8, 8, 5.6, 4.6, 0.6, 617),
        (14, -17, 7, 4.4, 3.8, 1.4, 618),
        (-16, -19, 6, 4.4, 3.8, 0.4, 619),
        (-4, -12, 7, 4.8, 4.2, 1.0, 620),
    ]
    for cx, cy, h, rx, ry, rot, sd in chips:
        _cleaved_column(g, cx, cy, 0, h, rx=rx, ry=ry, seed=sd, n_sides=5, taper=0.55, step_h=2.4,
                        top_tilt=(0.15, 0.15), rot=rot, flute_amp=0.10)

    _shade_rock(g, strata_h=4.4, seed=601, top_lift=0.26)
    return g


# ---------------------------------------------------------------------------------------
# EXACT 30-MODEL CONTRACT REGISTRY (unchanged keys for GDScript wiring)
# ---------------------------------------------------------------------------------------
MODELS = {
    # 1. Date Palms (4)
    "palm_tall_a": palm_tall_a,
    "palm_tall_b": palm_tall_b,
    "palm_med": palm_med,
    "palm_short": palm_short,
    # 2. Joshua Trees (2)
    "joshua_a": joshua_a,
    "joshua_b": joshua_b,
    # 3. Classic Saguaro (1)
    "saguaro_a": saguaro_a,
    # 4. Prickly Pear Cacti (3)
    "prickly_pear_a": prickly_pear_a,
    "prickly_pear_b": prickly_pear_b,
    "prickly_pear_c": prickly_pear_c,
    # 5. Barrel Cacti (4)
    "barrel_pink": barrel_pink,
    "barrel_orange": barrel_orange,
    "barrel_blue": barrel_blue,
    "barrel_red": barrel_red,
    # 6. Delicate Airy Fine-Twigged Shrubs & Dry Grasses (5)
    "shrub_sage": shrub_sage,
    "shrub_straw": shrub_straw,
    "shrub_olive": shrub_olive,
    "shrub_twig": shrub_twig,
    "dry_grass_tuft": dry_grass_tuft,
    # 7. Fallen Dry Desert Deadwood (2)
    "desert_branch": desert_branch,
    "desert_log": desert_log,
    # 8. Unified Warm-Sandstone Compact Desert Rocks & Pebble Clusters (9)
    "rock_spire_red": rock_spire_red,
    "rock_fin_tilt": rock_fin_tilt,
    "rock_cluster_tan": rock_cluster_tan,
    "rock_cluster_red": rock_cluster_red,
    "rock_cluster_ochre": rock_cluster_ochre,
    "rock_blocks_gold": rock_blocks_gold,
    "rock_pebbles": rock_pebbles,
    "rock_rubble_mound": rock_rubble_mound,
    "rock_eroded": rock_eroded,
}


# ---------------------------------------------------------------------------------------
# Exact auto-framing, Cycles rendering (ss=2) & shelf packing
# ---------------------------------------------------------------------------------------
def _compute_auto_frame(grid: Grid, px_per_unit: float, margin_px: int = 20) -> tuple[tuple[int, int], int]:
    """Compute exact tight render (width, height) and base_from_bottom with guaranteed zero clipping."""
    ii, jj, kk = np.where(grid.occ)
    if len(ii) == 0:
        return (128, 128), 32
    k_min = int(kk.min())
    cx = (ii.astype(np.float32) + np.float32(grid.x0)) * VOX_SIZE
    cy = (jj.astype(np.float32) + np.float32(grid.y0)) * VOX_SIZE
    cz = (kk.astype(np.float32) - np.float32(k_min) + np.float32(0.5)) * VOX_SIZE

    s2 = math.sqrt(0.5)
    sx = (cx * s2 + cy * s2) * px_per_unit
    sy = (-cx * (s2 * 0.5) + cy * (s2 * 0.5) + cz * 0.8660254) * px_per_unit

    max_abs_x = max(abs(float(sx.min())), abs(float(sx.max())))
    y_min = float(sy.min())
    y_max = float(sy.max())

    def _round16(v: float) -> int:
        return max(64, int(math.ceil(v / 16.0)) * 16)

    w = _round16((max_abs_x + margin_px) * 2.0)
    base = max(16, int(math.ceil(-y_min + margin_px)))
    h = _round16(base + y_max + margin_px)
    return (w, h), base


def _render_model(grid: Grid, path: str, samples: int, ss: int) -> tuple[np.ndarray, int, int]:
    import common as C
    from hero_v6.render_engine import build_blender_mesh

    scene = C.reset()
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.filter_size = 0.75  # crisp pixel filter at ss=2 for 1-voxel spines & sharp strata
    grid.despeckle()
    grid.apply_voxel_ao(strength=0.22)
    frame, base = _compute_auto_frame(grid, C.PX_PER_UNIT, margin_px=20)
    C.camera(frame[0], frame[1], base_from_bottom=base, ss=ss)
    C.lights()
    hv, _, _ = grid.height_voxels()
    root, _objs, _vs, quads = build_blender_mesh(grid, target_world_height=hv * VOX_SIZE, canonical_height=hv)
    root.rotation_euler = (0.0, 0.0, 0.0)
    C.render(path)
    img = C.load_rgba(path)
    if ss > 1:
        img = C.downsample(img, ss)
    return img, base, quads


def _pack_sheet(rendered: list[tuple[str, np.ndarray, int]], out_png: str, out_json: str, max_sheet_w: int = SHEET_W):
    import common as C

    items = []
    cropped_map: dict[str, tuple[np.ndarray, int, int]] = {}
    for name, img, base in rendered:
        a = img[..., 3] > 0.02
        ys, xs = np.where(a)
        if len(ys) == 0:
            raise RuntimeError(f"Empty render for {name}")
        y0, y1, x0, x1 = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
        if y0 <= 1 or y1 >= img.shape[0] - 1 or x0 <= 1 or x1 >= img.shape[1] - 1:
            print(f"WARNING: {name} touches frame edge! bbox=({x0},{y0})-({x1},{y1}) in {img.shape[1]}x{img.shape[0]}", flush=True)
        crop = img[y0:y1, x0:x1]
        gx = img.shape[1] // 2 - x0
        gy = (img.shape[0] - base) - y0
        items.append((name, crop, gx, gy))
        cropped_map[name] = (crop, gx, gy)

    # Shelf packing, tallest first (exact desert_flora.json schema)
    items.sort(key=lambda it: (-math.ceil(it[1].shape[0] / CELL), -math.ceil(it[1].shape[1] / CELL), it[0]))
    rows, cur, x = [], [], 0
    for it in items:
        cw = math.ceil(it[1].shape[1] / CELL)
        if x + cw > max_sheet_w:
            rows.append(cur)
            cur, x = [], 0
        cur.append(it)
        x += cw
    if cur:
        rows.append(cur)

    heights = [max(math.ceil(it[1].shape[0] / CELL) for it in r) for r in rows]
    used_w = max(sum(math.ceil(it[1].shape[1] / CELL) for it in r) for r in rows)
    sheet_w_px = used_w * CELL
    sheet_h_px = sum(heights) * CELL
    if sheet_w_px > 2048 or sheet_h_px > 2048:
        raise RuntimeError(f"Sheet exceeds 2048px limit: {sheet_w_px}x{sheet_h_px}")

    sheet = np.zeros((sheet_h_px, sheet_w_px, 4), dtype=np.float32)
    frames = {}
    cy = 0
    for r, rh in zip(rows, heights):
        cx = 0
        for name, crop, gx, gy in r:
            ch, cw = crop.shape[:2]
            tw, th = math.ceil(cw / CELL), math.ceil(ch / CELL)
            sheet[cy * CELL:cy * CELL + ch, cx * CELL:cx * CELL + cw] = crop
            frames[name] = {"cell": [cx, cy], "size": [tw, th], "ground": [int(gx), int(gy)]}
            cx += tw
        cy += rh

    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    C.save_rgba(sheet, out_png)
    with open(out_json, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"scale": 2.0, "cell": CELL, "frames": frames}, fh, indent=1)
    print(f"saved desert_flora sheet {sheet_w_px}x{sheet_h_px} frames={len(frames)}", flush=True)
    return cropped_map, (sheet_w_px, sheet_h_px)


# ---------------------------------------------------------------------------------------
# Pure-NumPy Visual QA Montage & 2x Detail Crop Builders
# ---------------------------------------------------------------------------------------
_FONT5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "/": ["00001", "00010", "00100", "00100", "01000", "10000", "00000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    ",": ["00000", "00000", "00000", "00000", "00000", "00100", "01000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def _draw_text(canvas: np.ndarray, text: str, x: int, y: int, color=(0.95, 0.93, 0.88), scale: int = 2):
    H, W = canvas.shape[:2]
    cx = x
    for ch in text.upper():
        glyph = _FONT5X7.get(ch, _FONT5X7[" "])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    y0 = y + ry * scale
                    x0 = cx + rx * scale
                    if 0 <= y0 and y0 + scale <= H and 0 <= x0 and x0 + scale <= W:
                        canvas[y0:y0 + scale, x0:x0 + scale, :3] = color
                        canvas[y0:y0 + scale, x0:x0 + scale, 3] = 1.0
        cx += 6 * scale


def _alpha_blit(canvas: np.ndarray, sprite: np.ndarray, x: int, y: int):
    H, W = canvas.shape[:2]
    sh, sw = sprite.shape[:2]
    sx0, sy0 = max(0, -x), max(0, -y)
    dx0, dy0 = max(0, x), max(0, y)
    bw = min(sw - sx0, W - dx0)
    bh = min(sh - sy0, H - dy0)
    if bw <= 0 or bh <= 0:
        return
    src = sprite[sy0:sy0 + bh, sx0:sx0 + bw]
    dst = canvas[dy0:dy0 + bh, dx0:dx0 + bw]
    a = src[..., 3:4]
    dst[..., :3] = src[..., :3] * a + dst[..., :3] * (1.0 - a)
    dst[..., 3] = 1.0


def _build_montage(cropped_map: dict[str, tuple[np.ndarray, int, int]], out_path: str):
    """Build 1:1 visual QA montage mirroring vegetation_reference.jpg & rocks_reference.jpg rows."""
    import common as C

    row_specs = [
        ("ROW 1: DATE PALMS & SPIKEY JOSHUA TREES (1/84U, SS=2)", [
            "palm_tall_a", "palm_short", "palm_med", "palm_tall_b", "joshua_a", "joshua_b",
        ]),
        ("ROW 2: CACTI - DEEP-RIB SAGUARO, PRICKLY PEARS & SPINY BARRELS", [
            "saguaro_a", "prickly_pear_a", "prickly_pear_b", "prickly_pear_c",
            "barrel_pink", "barrel_orange", "barrel_blue", "barrel_red",
        ]),
        ("ROW 3: AIRY FINE-TWIGGED SHRUBS, DRY GRASS & DEADWOOD", [
            "shrub_sage", "shrub_straw", "shrub_olive", "shrub_twig", "dry_grass_tuft",
            "desert_branch", "desert_log",
        ]),
        ("ROW 4: UNIFIED WARM SANDSTONE ROCKS (COMPACT GROUNDED SCALE)", [
            "rock_spire_red", "rock_fin_tilt", "rock_cluster_tan", "rock_cluster_red",
            "rock_cluster_ochre", "rock_blocks_gold", "rock_pebbles", "rock_rubble_mound", "rock_eroded",
        ]),
    ]
    active_rows = [(title, [n for n in names if n in cropped_map]) for title, names in row_specs]
    active_rows = [(t, ns) for t, ns in active_rows if ns]
    if not active_rows:
        return

    pad_x = 28
    header_h = 34
    label_h = 30
    hero_col_w = 56
    hero_px = int(round(HERO_VOX * VOX_SIZE * C.PX_PER_UNIT * 0.8660254))

    row_layouts = []
    max_w = 0
    total_h = 20
    for title, names in active_rows:
        above = max(max(cropped_map[n][2] for n in names), hero_px + 12) + 18
        below = max(cropped_map[n][0].shape[0] - cropped_map[n][2] for n in names) + 16
        row_w = hero_col_w + pad_x
        for n in names:
            sw = cropped_map[n][0].shape[1]
            lbl_w = len(n) * 12 + 12
            row_w += max(sw, lbl_w) + pad_x
        max_w = max(max_w, row_w + pad_x)
        row_h = header_h + above + below + label_h + 14
        row_layouts.append((title, names, above, below, row_h))
        total_h += row_h

    canvas = np.zeros((total_h, max_w, 4), dtype=np.float32)
    bg_col = np.array([0.30, 0.30, 0.31], dtype=np.float32)
    hdr_col = np.array([0.17, 0.17, 0.18], dtype=np.float32)
    line_col = np.array([0.46, 0.45, 0.44], dtype=np.float32)
    hero_col = np.array([0.88, 0.72, 0.42], dtype=np.float32)
    canvas[..., :3] = bg_col
    canvas[..., 3] = 1.0

    y_cur = 12
    for title, names, above, below, row_h in row_layouts:
        canvas[y_cur:y_cur + header_h - 4, 16:max_w - 16, :3] = hdr_col
        _draw_text(canvas, title, 28, y_cur + 8, color=(0.95, 0.90, 0.78), scale=2)

        y_ground = y_cur + header_h + above
        canvas[y_ground:y_ground + 1, 20:max_w - 20, :3] = line_col

        rx = 34
        canvas[y_ground - hero_px:y_ground, rx:rx + 4, :3] = hero_col
        canvas[y_ground - hero_px:y_ground - hero_px + 2, rx - 6:rx + 10, :3] = hero_col
        canvas[y_ground - 1:y_ground + 1, rx - 6:rx + 10, :3] = hero_col
        _draw_text(canvas, "139V", rx - 16, y_ground + 10, color=hero_col, scale=1)

        x_cur = hero_col_w + pad_x
        for n in names:
            crop, gx, gy = cropped_map[n]
            sh, sw = crop.shape[:2]
            lbl_w = len(n) * 12 + 12
            slot_w = max(sw, lbl_w)
            sx = x_cur + (slot_w - sw) // 2
            sy = y_ground - gy
            _alpha_blit(canvas, crop, sx, sy)
            lx = x_cur + (slot_w - len(n) * 12) // 2
            ly = y_ground + below + 4
            canvas[ly - 4:ly + 18, x_cur + 2:x_cur + slot_w - 2, :3] = hdr_col
            _draw_text(canvas, n, lx, ly, color=(0.94, 0.92, 0.88), scale=2)
            x_cur += slot_w + pad_x

        y_cur += row_h

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    C.save_rgba(canvas, out_path)
    print(f"saved montage {out_path} ({max_w}x{total_h})", flush=True)


def _build_detail2x(cropped_map: dict[str, tuple[np.ndarray, int, int]], out_path: str):
    """Build 2x nearest-neighbor zoomed QA crop of v7 slender saguaro next to barrel_pink for scale."""
    import common as C

    detail_rows = [
        ("2X V7 QA - 30% SLIMMER SAGUARO NEXT TO BARREL_PINK (1/84U, SS=2)", [
            "saguaro_a", "barrel_pink",
        ]),
    ]
    active_rows = [(title, [n for n in names if n in cropped_map]) for title, names in detail_rows]
    active_rows = [(t, ns) for t, ns in active_rows if ns]
    if not active_rows:
        return

    zoom = 2
    pad_x = 36
    header_h = 38
    label_h = 34

    zoomed: dict[str, tuple[np.ndarray, int, int]] = {}
    for _, names in active_rows:
        for n in names:
            crop, gx, gy = cropped_map[n]
            zc = np.repeat(np.repeat(crop, zoom, axis=0), zoom, axis=1)
            zoomed[n] = (zc, gx * zoom, gy * zoom)

    row_layouts = []
    max_w = 0
    total_h = 24
    for title, names in active_rows:
        above = max(zoomed[n][2] for n in names) + 22
        below = max(zoomed[n][0].shape[0] - zoomed[n][2] for n in names) + 18
        row_w = pad_x
        for n in names:
            sw = zoomed[n][0].shape[1]
            lbl_w = len(n) * 12 + 18
            row_w += max(sw, lbl_w) + pad_x
        max_w = max(max_w, row_w)
        row_h = header_h + above + below + label_h + 16
        row_layouts.append((title, names, above, below, row_h))
        total_h += row_h

    canvas = np.zeros((total_h, max_w, 4), dtype=np.float32)
    canvas[..., :3] = np.array([0.28, 0.28, 0.29], dtype=np.float32)
    canvas[..., 3] = 1.0
    hdr_col = np.array([0.15, 0.15, 0.16], dtype=np.float32)
    line_col = np.array([0.46, 0.45, 0.44], dtype=np.float32)

    y_cur = 14
    for title, names, above, below, row_h in row_layouts:
        canvas[y_cur:y_cur + header_h - 4, 16:max_w - 16, :3] = hdr_col
        _draw_text(canvas, title, 28, y_cur + 10, color=(0.95, 0.90, 0.78), scale=2)

        y_ground = y_cur + header_h + above
        canvas[y_ground:y_ground + 1, 20:max_w - 20, :3] = line_col

        x_cur = pad_x
        for n in names:
            zc, gx, gy = zoomed[n]
            sh, sw = zc.shape[:2]
            lbl_w = len(n) * 12 + 18
            slot_w = max(sw, lbl_w)
            sx = x_cur + (slot_w - sw) // 2
            sy = y_ground - gy
            _alpha_blit(canvas, zc, sx, sy)
            lx = x_cur + (slot_w - len(n) * 12) // 2
            ly = y_ground + below + 4
            canvas[ly - 4:ly + 20, x_cur + 2:x_cur + slot_w - 2, :3] = hdr_col
            _draw_text(canvas, n, lx, ly, color=(0.94, 0.92, 0.88), scale=2)
            x_cur += slot_w + pad_x

        y_cur += row_h

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    C.save_rgba(canvas, out_path)
    print(f"saved detail2x {out_path} ({max_w}x{total_h})", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    tier = 1
    samples_override = None
    only = None
    no_montage = False
    for a in argv:
        if a.startswith("--tier="):
            tier = int(a.split("=", 1)[1])
        elif a.startswith("--samples="):
            samples_override = int(a.split("=", 1)[1])
        elif a.startswith("--only="):
            only = a.split("=", 1)[1].split(",")
        elif a == "--no-montage":
            no_montage = True

    if tier == 3:
        samples, ss = 128, 2
    else:
        samples, ss = 20, 2
    if samples_override is not None:
        samples = samples_override

    names = [n for n in (only or list(MODELS)) if n in MODELS]
    t_total = time.perf_counter()
    rendered = []
    with tempfile.TemporaryDirectory(prefix="desert_flora_") as tmpdir:
        for name in names:
            builder = MODELS[name]
            t0 = time.perf_counter()
            g = builder()
            t1 = time.perf_counter()
            hv, _, _ = g.height_voxels()
            vox_cnt = g.count()
            tmp_png = os.path.join(tmpdir, f"{name}.png")
            img, base, quads = _render_model(g, tmp_png, samples, ss)
            t2 = time.perf_counter()
            rendered.append((name, img, base))
            print(
                f"saved {name}: voxels={vox_cnt} height={hv}v ({hv / HERO_VOX:.2f} heroes) "
                f"frame={img.shape[1]}x{img.shape[0]} quads={quads} "
                f"Time build={t1 - t0:.1f}s render={t2 - t1:.1f}s",
                flush=True,
            )
            del g
            gc.collect()

    out_png = os.path.join(OUT_DIR, "desert_flora.png")
    out_json = os.path.join(OUT_DIR, "desert_flora.json")
    cropped_map, _ = _pack_sheet(rendered, out_png, out_json)
    if not no_montage:
        _build_montage(cropped_map, MONTAGE_PATH)
        _build_detail2x(cropped_map, DETAIL2X_PATH)
    print(f"Time total={time.perf_counter() - t_total:.1f}s", flush=True)


if __name__ == "__main__":
    main()
