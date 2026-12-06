"""Naturalistic medieval coastal beach props for IdleRealm (A 2.0, scale 2.0).

8 procedural fine-voxel models (VOX_SIZE = 1/84u ≈ 0.0119048 u/vox, HERO_VOX = 139):
  - Shells (3 variants, 1-tile footprint <= 128x128 @ scale 2.0):
      shell_conch, shell_scallop, shell_cluster
  - Washed-up Seaweed (3 variants, 1-tile footprint <= 128x128 @ scale 2.0):
      seaweed_kelp_a, seaweed_kelp_b, seaweed_ribbon
  - Washed-up Boat Wreckage (2 variants, 2-tile-wide hero-scale prop <= 256x256 @ scale 2.0):
      boat_wreck_prow, boat_wreck_stern

Usage:
    # Tier 1 fast mock-up (samples=12, ss=1, <2 min, does NOT write to assets/rendered/):
    A:/Tools/blender/blender.exe -b --python tools/blender/beach_props.py -- --mockup

    # Tier 3 full production batch (samples=64, ss=2, writes assets/rendered/beach_props.{png,json}):
    A:/Tools/blender/blender.exe -b --python tools/blender/beach_props.py -- --tier=3
"""
from __future__ import annotations

import gc
import json
import math
import os
import shutil
import sys
import tempfile
import time

os.environ.setdefault("KIT_ART_SCALE", "2")

_THIS = os.path.dirname(os.path.abspath(__file__))
if _THIS not in sys.path:
    sys.path.insert(0, _THIS)
_REPO = os.path.dirname(os.path.dirname(_THIS))
OUT_DIR = os.path.join(_REPO, "assets", "rendered")
MOCKUP_OUT = os.path.join(_REPO, "build", "mockups", "beach_props_t1.png")
BRAIN_COPY = r"C:\Users\Rioht\.gemini\antigravity\brain\c0bfb625-14a8-4389-b463-ec4fef421e02\beach_props_t1.png"

import numpy as np

VOX_SIZE = 1.0 / 84.0   # Exact A 2.0 fine voxel density
HERO_VOX = 139          # Canonical hero height in voxels (1.6548u)
CELL = 128
SHEET_W = 8             # max 8 * 128 = 1024 px wide

# Material IDs from hero_v6.render_engine
MAT_WET = 3             # MAT_EYE: glossy wet coat (roughness 0.15, coat 0.35)
MAT_MATTE = 4           # MAT_CLOTH: matte weathered wood / dry shell (roughness 0.85)
MAT_SATIN = 5           # MAT_LEATHER: satin shell lip / damp kelp (roughness 0.60)
MAT_IRON = 6            # MAT_STEEL: dark rusted iron nails (metallic 0.88)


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


# Shells: ivory/cream conch, pale coral/peach scallop, crisp white/cream clams
SHELL_IVORY = P("#a8967d", "#c2b198", "#d8cab4", "#ebe0ce", "#f7f1e6")
SHELL_APERTURE = P("#b8725e", "#d48d78", "#e8aa96", "#f4c8b8")
SHELL_CORAL = P("#a86250", "#c47b66", "#dc9680", "#edb39e", "#f7cfc0")
SHELL_CLAM = P("#b4aa9a", "#ccc4b6", "#e2dcd0", "#f2eee6", "#faf8f4")

# Seaweed: fresher, lighter sea-green / olive-emerald kelp & bladderwrack so it reads clearly green on warm sand
KELP_DARK = P("#2a4d22", "#3a662c", "#4d8038", "#629c46", "#7cb858")
KELP_BROWN = P("#3c5624", "#506e2e", "#66883a", "#7ea248", "#98bc5a")
KELP_BLADDER = P("#587e2e", "#709a3c", "#8ab64c", "#a6d260")

# Boat wreckage: weathered bleached-oak, grey-brown timber, dark crevices, rusted iron
OAK_BLEACHED = P("#4c4338", "#62584b", "#7a6f60", "#948878", "#aea291", "#c5baaa")
OAK_TIMBER = P("#382c22", "#4d3e30", "#645240", "#7c6853", "#947e68", "#ab967f")
OAK_DARK = P("#241b14", "#33281e", "#45372b", "#574739")
IRON_NAIL = P("#1c1816", "#2c2420", "#42322a", "#584236")


# ---------------------------------------------------------------------------------------
# Fast 3D value noise & Voxel Grid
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

    def idx(self, x: float, y: float, z: float) -> tuple[int, int, int]:
        return (
            int(round(x - self.x0)),
            int(round(y - self.y0)),
            int(round(z - self.z0)),
        )

    def set_vox(self, i: int, j: int, k: int, col: np.ndarray, mat: int = MAT_MATTE):
        if 0 <= i < self.nx and 0 <= j < self.ny and 0 <= k < self.nz:
            self.occ[i, j, k] = True
            self.rgb[i, j, k] = col
            self.mat[i, j, k] = mat

    def set_pts(self, pts: np.ndarray, cols: np.ndarray, mat: int | np.ndarray = MAT_MATTE):
        if len(pts) == 0:
            return
        ii = np.rint(pts[:, 0] - self.x0).astype(np.int32)
        jj = np.rint(pts[:, 1] - self.y0).astype(np.int32)
        kk = np.rint(pts[:, 2] - self.z0).astype(np.int32)
        m = (
            (ii >= 0) & (ii < self.nx)
            & (jj >= 0) & (jj < self.ny)
            & (kk >= 0) & (kk < self.nz)
        )
        ii, jj, kk = ii[m], jj[m], kk[m]
        self.occ[ii, jj, kk] = True
        self.rgb[ii, jj, kk] = cols[m] if cols.ndim == 2 else cols
        self.mat[ii, jj, kk] = mat[m] if isinstance(mat, np.ndarray) else mat

    def despeckle(self):
        o = self.occ
        pd = np.pad(o, 1)
        nb = (
            pd[2:, 1:-1, 1:-1].astype(np.int8)
            + pd[:-2, 1:-1, 1:-1].astype(np.int8)
            + pd[1:-1, 2:, 1:-1].astype(np.int8)
            + pd[1:-1, :-2, 1:-1].astype(np.int8)
            + pd[1:-1, 1:-1, 2:].astype(np.int8)
            + pd[1:-1, 1:-1, :-2].astype(np.int8)
        )
        self.occ &= nb >= 1

    def apply_voxel_ao(self, strength: float = 0.22):
        o = self.occ
        pd = np.pad(o, 1)
        nb = np.zeros_like(o, dtype=np.float32)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (0, 1):
                    if dx == 0 and dy == 0 and dz == 0:
                        continue
                    nb += pd[
                        1 + dx:1 + dx + self.nx,
                        1 + dy:1 + dy + self.ny,
                        1 + dz:1 + dz + self.nz,
                    ]
        ao = 1.0 - strength * np.clip(nb / 17.0, 0.0, 1.0)
        self.rgb[o] = (self.rgb[o].astype(np.float32) * ao[o, None]).astype(np.float16)

    def count(self) -> int:
        return int(self.occ.sum())

    def height_voxels(self) -> tuple[int, int, int]:
        kk = np.where(self.occ)[2]
        if len(kk) == 0:
            return 1, 0, 0
        k0, k1 = int(kk.min()), int(kk.max())
        return k1 - k0 + 1, k0, k1


def _rot_z(pts: np.ndarray, ang: float) -> np.ndarray:
    c, s = math.cos(ang), math.sin(ang)
    out = pts.copy()
    out[:, 0] = pts[:, 0] * c - pts[:, 1] * s
    out[:, 1] = pts[:, 0] * s + pts[:, 1] * c
    return out


# ---------------------------------------------------------------------------------------
# 1. SHELL PRIMITIVES & VARIANTS
# ---------------------------------------------------------------------------------------
def _add_conch(g: Grid, cx: float, cy: float, yaw: float = 0.0, scale: float = 1.0, seed: int = 10):
    """Sculpted ivory/cream spiral conch shell with ribbed whorls and coral-peach aperture."""
    n_t = 90
    n_u = 28
    ts = np.linspace(0.0, 1.0, n_t, dtype=np.float32)
    us = np.linspace(0.0, 2.0 * math.pi, n_u, endpoint=False, dtype=np.float32)

    pts_list = []
    col_list = []
    mat_list = []

    for t in ts:
        # Logarithmic taper from sharp apex (t=0) to wide body whorl (t=1)
        x_axis = (t - 0.45) * 22.0 * scale
        base_r = (0.7 + 6.8 * (t ** 1.45)) * scale
        # Spiral ridge along whorls
        whorl_phase = t * 4.5 * 2.0 * math.pi
        for u in us:
            ridge = 0.5 + 0.5 * math.sin(whorl_phase + u)
            rib = 0.5 + 0.5 * math.sin(u * 6.0 + t * 14.0)
            r = base_r * (0.86 + 0.14 * ridge + 0.06 * rib)
            # Flared aperture lip at the wide end
            is_lip = (t > 0.72) and (math.sin(u) < -0.25)
            if is_lip:
                r *= 1.18
            y = r * math.cos(u)
            z = r * math.sin(u) + base_r * 0.78
            if z < 0.3:
                continue
            pts_list.append((x_axis, y, z))
            if is_lip and math.sin(u) < -0.45:
                shade = np.clip(0.35 + 0.45 * (z / (base_r * 1.8 + 1e-4)) + 0.15 * ridge, 0.0, 0.99)
                col_list.append(pick(SHELL_APERTURE, shade))
                mat_list.append(MAT_SATIN)
            else:
                shade = np.clip(0.25 + 0.45 * (z / (base_r * 1.9 + 1e-4)) + 0.20 * ridge + 0.10 * rib, 0.0, 0.99)
                col_list.append(pick(SHELL_IVORY, shade))
                mat_list.append(MAT_MATTE if ridge < 0.7 else MAT_SATIN)

    pts = np.array(pts_list, dtype=np.float32)
    pts = _rot_z(pts, yaw)
    pts[:, 0] += cx
    pts[:, 1] += cy
    g.set_pts(pts, np.array(col_list, dtype=np.float32), np.array(mat_list, dtype=np.uint8))


def _add_scallop(g: Grid, cx: float, cy: float, yaw: float = 0.0, scale: float = 1.0, coral: bool = True, seed: int = 20):
    """Fan-shaped ribbed scallop shell with fluted radial ridges and hinge ears."""
    rx = int(math.ceil(11.0 * scale))
    xs = np.arange(-rx, rx + 1, dtype=np.float32)
    ys = np.arange(-rx, rx + 1, dtype=np.float32)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    X = X.ravel()
    Y = Y.ravel()

    # Shift hinge to y = -6*scale
    hy = Y + 5.5 * scale
    dist = np.sqrt(X * X + hy * hy)
    ang = np.arctan2(X, hy)

    # Fan shape: angle in [-0.95, 0.95], radius <= 13*scale, plus hinge ears near hy in [-1.5, 2.0]
    in_fan = (np.abs(ang) <= 0.98) & (dist <= 12.5 * scale) & (hy >= -0.5 * scale)
    in_ears = (np.abs(X) <= 4.2 * scale) & (hy >= -1.8 * scale) & (hy <= 1.6 * scale)
    m = in_fan | in_ears

    X, Y, dist, ang = X[m], Y[m], dist[m], ang[m]
    u_r = np.clip(dist / (12.5 * scale), 0.0, 1.0)
    # 11 radial fluted ribs
    flute = 0.5 + 0.5 * np.cos(ang * 11.0)
    dome = np.sin(u_r * math.pi) * (3.6 * scale)
    z_top = 0.8 + dome + flute * (1.25 * scale) * np.clip(u_r * 1.4, 0.2, 1.0)

    pts_all, col_all, mat_all = [], [], []
    pal = SHELL_CORAL if coral else SHELL_IVORY
    for layer in (0.0, 0.7, 1.3):
        z = np.maximum(0.5, z_top - layer)
        pts = np.stack([X, Y, z], axis=1)
        pts = _rot_z(pts, yaw)
        pts[:, 0] += cx
        pts[:, 1] += cy
        # Coral/peach gradient: deeper near hinge, paler cream toward scalloped rim
        tone = np.clip(0.22 + 0.40 * u_r + 0.28 * flute - 0.12 * layer, 0.0, 0.99)
        pts_all.append(pts)
        col_all.append(pick(pal, tone))
        mat_all.append(np.full(len(pts), MAT_SATIN if layer == 0.0 else MAT_MATTE, dtype=np.uint8))

    g.set_pts(np.concatenate(pts_all), np.concatenate(col_all), np.concatenate(mat_all))


def _add_clam(g: Grid, cx: float, cy: float, yaw: float = 0.0, scale: float = 1.0):
    """Tiny smooth white/ivory oval clam shell nestled on sand."""
    r = int(math.ceil(5.5 * scale))
    xs = np.arange(-r, r + 1, dtype=np.float32)
    ys = np.arange(-r, r + 1, dtype=np.float32)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    X, Y = X.ravel(), Y.ravel()
    el = (X / (4.8 * scale)) ** 2 + (Y / (3.8 * scale)) ** 2
    m = el <= 1.0
    X, Y, el = X[m], Y[m], el[m]
    z = 0.6 + np.sqrt(np.maximum(0.0, 1.0 - el)) * (2.6 * scale)
    # Concentric growth rings
    ring = 0.5 + 0.5 * np.sin(np.sqrt(el) * 10.0)
    pts = _rot_z(np.stack([X, Y, z], axis=1), yaw)
    pts[:, 0] += cx
    pts[:, 1] += cy
    tone = np.clip(0.30 + 0.45 * (1.0 - el) + 0.20 * ring, 0.0, 0.99)
    g.set_pts(pts, pick(SHELL_CLAM, tone), MAT_SATIN)


def shell_conch() -> Grid:
    g = Grid(56, 52, 22)
    _add_conch(g, -3.0, -1.0, yaw=0.45, scale=1.05, seed=101)
    _add_scallop(g, 13.0, 8.0, yaw=-0.85, scale=0.68, coral=True, seed=102)
    _add_clam(g, 11.0, -9.0, yaw=0.9, scale=0.85)
    _add_clam(g, -14.0, 9.0, yaw=-0.4, scale=0.72)
    return g


def shell_scallop() -> Grid:
    g = Grid(52, 48, 16)
    _add_scallop(g, -5.0, -2.0, yaw=0.35, scale=1.05, coral=True, seed=201)
    _add_scallop(g, 10.0, 6.0, yaw=-1.25, scale=0.82, coral=False, seed=202)
    _add_clam(g, 9.0, -10.0, yaw=0.5, scale=0.90)
    _add_clam(g, -13.0, 10.0, yaw=1.4, scale=0.75)
    return g


def shell_cluster() -> Grid:
    g = Grid(62, 54, 18)
    _add_conch(g, -10.0, 4.0, yaw=-0.65, scale=0.82, seed=301)
    _add_scallop(g, 8.0, -4.0, yaw=0.95, scale=0.88, coral=True, seed=302)
    _add_clam(g, -2.0, -11.0, yaw=0.2, scale=0.92)
    _add_clam(g, 16.0, 8.0, yaw=-0.7, scale=0.78)
    _add_clam(g, -16.0, -7.0, yaw=1.1, scale=0.70)
    return g


# ---------------------------------------------------------------------------------------
# 2. WASHED-UP SEAWEED PRIMITIVES & VARIANTS
# ---------------------------------------------------------------------------------------
def _add_kelp_ribbon(
    g: Grid,
    pts_2d: np.ndarray,
    width_base: float,
    height_base: float,
    pal: np.ndarray,
    seed: int = 1,
    bladders: bool = True,
):
    """Curled organic wet kelp/bladderwrack ribbon with ruffled edges & glossy wet crests."""
    # Densify polyline
    segs = []
    for i in range(len(pts_2d) - 1):
        p0, p1 = pts_2d[i], pts_2d[i + 1]
        n = max(4, int(math.ceil(np.linalg.norm(p1 - p0) * 1.6)))
        u = np.linspace(0.0, 1.0, n, endpoint=False, dtype=np.float32)[:, None]
        segs.append(p0 * (1.0 - u) + p1 * u)
    segs.append(pts_2d[-1:])
    spine = np.concatenate(segs, axis=0)
    m = len(spine)
    t_arr = np.linspace(0.0, 1.0, m, dtype=np.float32)

    # Tangent & normal in XY
    tan = np.gradient(spine, axis=0)
    tn = np.linalg.norm(tan, axis=1, keepdims=True) + 1e-6
    tan /= tn
    nrm = np.stack([-tan[:, 1], tan[:, 0]], axis=1)

    pts_out, col_out, mat_out = [], [], []
    rng = np.random.RandomState(seed)

    for idx in range(m):
        t = float(t_arr[idx])
        taper = math.sin(t * math.pi) ** 0.55
        w = max(0.8, width_base * (0.35 + 0.65 * taper) * (0.85 + 0.25 * math.sin(t * 19.0 + seed)))
        n_w = max(3, int(math.ceil(w * 2.4)))
        s_vals = np.linspace(-w, w, n_w, dtype=np.float32)
        for s in s_vals:
            u_w = abs(s) / (w + 1e-5)
            # Ruffled wavy edges + arched wet spine
            ruffle = 0.85 * math.sin(t * 24.0 + s * 0.9 + seed) * u_w
            z_h = max(0.5, height_base * (0.35 + 0.65 * taper) * (1.0 - 0.55 * u_w * u_w) + ruffle)
            px = spine[idx, 0] + nrm[idx, 0] * s
            py = spine[idx, 1] + nrm[idx, 1] * s
            for kz in range(0, max(1, int(math.ceil(z_h)))):
                zz = 0.6 + kz
                is_crest = (kz >= int(math.ceil(z_h)) - 1) and (u_w < 0.65)
                tone = np.clip(0.18 + 0.45 * (zz / (height_base + 1.5)) + 0.25 * (1.0 - u_w), 0.0, 0.99)
                pts_out.append((px, py, zz))
                col_out.append(pick(pal, tone))
                mat_out.append(MAT_WET if is_crest else MAT_SATIN)

        # Occasional bladderwrack air vesicles along the ribbon
        if bladders and 0.12 < t < 0.88 and (idx % 14 == (seed % 7)):
            side = 1.0 if (idx // 14) % 2 == 0 else -1.0
            bx = spine[idx, 0] + nrm[idx, 0] * side * (w * 0.65 + 0.9)
            by = spine[idx, 1] + nrm[idx, 1] * side * (w * 0.65 + 0.9)
            bz = 1.6 + rng.uniform(0.0, 0.8)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (0, 1):
                        if dx * dx + dy * dy + dz * dz <= 1.5:
                            pts_out.append((bx + dx, by + dy, bz + dz))
                            col_out.append(pick(KELP_BLADDER, 0.65 if dz == 1 else 0.35))
                            mat_out.append(MAT_WET)

    g.set_pts(
        np.array(pts_out, dtype=np.float32),
        np.array(col_out, dtype=np.float32),
        np.array(mat_out, dtype=np.uint8),
    )


def seaweed_kelp_a() -> Grid:
    g = Grid(76, 62, 16)
    s1 = np.array([[-26, -8], [-14, -14], [-2, -4], [10, 6], [22, 2], [28, 10]], dtype=np.float32)
    s2 = np.array([[-20, 6], [-8, 12], [4, 4], [16, -8], [24, -12]], dtype=np.float32)
    s3 = np.array([[-12, -16], [0, -10], [14, -2], [20, 12]], dtype=np.float32)
    _add_kelp_ribbon(g, s1, width_base=3.4, height_base=3.2, pal=KELP_DARK, seed=401, bladders=True)
    _add_kelp_ribbon(g, s2, width_base=2.8, height_base=2.6, pal=KELP_BROWN, seed=402, bladders=True)
    _add_kelp_ribbon(g, s3, width_base=2.2, height_base=2.2, pal=KELP_DARK, seed=403, bladders=False)
    return g


def seaweed_kelp_b() -> Grid:
    g = Grid(68, 60, 16)
    s1 = np.array([[-20, -4], [-10, -12], [4, -10], [14, -2], [12, 10], [-2, 14], [-14, 8]], dtype=np.float32)
    s2 = np.array([[-16, 12], [-4, 2], [8, -4], [20, -10]], dtype=np.float32)
    s3 = np.array([[-22, -12], [-6, -2], [6, 8], [18, 12]], dtype=np.float32)
    _add_kelp_ribbon(g, s1, width_base=3.2, height_base=3.4, pal=KELP_BROWN, seed=501, bladders=True)
    _add_kelp_ribbon(g, s2, width_base=2.6, height_base=2.8, pal=KELP_DARK, seed=502, bladders=True)
    _add_kelp_ribbon(g, s3, width_base=2.0, height_base=2.2, pal=KELP_DARK, seed=503, bladders=False)
    # Two tiny tide-line shells caught in the kelp clump
    _add_clam(g, 16.0, 2.0, yaw=0.6, scale=0.72)
    _add_clam(g, -18.0, 2.0, yaw=-0.5, scale=0.65)
    return g


def seaweed_ribbon() -> Grid:
    g = Grid(80, 56, 14)
    s1 = np.array([[-32, -4], [-18, -10], [-4, -6], [10, 4], [24, 8], [32, 2]], dtype=np.float32)
    s2 = np.array([[-26, 4], [-12, -2], [2, -10], [16, -6], [28, 4]], dtype=np.float32)
    _add_kelp_ribbon(g, s1, width_base=3.0, height_base=2.8, pal=KELP_DARK, seed=601, bladders=True)
    _add_kelp_ribbon(g, s2, width_base=2.3, height_base=2.2, pal=KELP_BROWN, seed=602, bladders=True)
    return g


# ---------------------------------------------------------------------------------------
# 3. WASHED-UP BOAT WRECKAGE (2-TILE-WIDE HERO-SCALE PROPS)
# ---------------------------------------------------------------------------------------
def _timber_col(pts: np.ndarray, pal: np.ndarray, seed: int = 700, plank_id: int = 0) -> np.ndarray:
    """Wood grain along X + plank-to-plank weathered tone variation."""
    n = noise3(pts, scale=(24.0, 3.5, 3.5), seed=seed)
    plank_shift = ((plank_id * 37) % 11) / 11.0 * 0.22 - 0.11
    val = np.clip(0.28 + 0.48 * n + plank_shift + 0.004 * pts[:, 2], 0.0, 0.99)
    return pick(pal, val)


def _transform_hull(pts: np.ndarray, roll: float, pitch: float, yaw: float, z_sink: float) -> np.ndarray:
    """Apply roll (X), pitch (Y), yaw (Z) and sink into sand (Z < 0 clipped)."""
    # Roll around X
    cr, sr = math.cos(roll), math.sin(roll)
    p = pts.copy()
    y1 = p[:, 1] * cr - p[:, 2] * sr
    z1 = p[:, 1] * sr + p[:, 2] * cr
    p[:, 1], p[:, 2] = y1, z1
    # Pitch around Y
    cp, sp = math.cos(pitch), math.sin(pitch)
    x2 = p[:, 0] * cp + p[:, 2] * sp
    z2 = -p[:, 0] * sp + p[:, 2] * cp
    p[:, 0], p[:, 2] = x2, z2
    # Yaw around Z
    p = _rot_z(p, yaw)
    p[:, 2] -= z_sink
    return p


def boat_wreck_prow() -> Grid:
    """Variant A: Half-buried weathered bleached-oak rowboat prow tilted in the sand,
    with curved clinker planks, exposed broken ribs, dark iron nails, and a snapped oar/thwart."""
    g = Grid(148, 112, 68)
    roll = math.radians(24.0)
    pitch = math.radians(-14.0)   # prow (+X) tilted upward out of the sand
    yaw = math.radians(22.0)
    z_sink = 6.5

    # Local hull coordinates: x in [-42, +52] (prow tip at +52), y in [-28, +28], z in [0, 28]
    # Clinker planks: 5 overlapping strakes per side
    plank_pts, plank_cols, plank_mats = [], [], []
    for side in (-1.0, 1.0):
        for strake in range(5):
            z0 = 2.0 + strake * 4.6
            z1 = z0 + 5.0
            # Jagged broken aft edge varies per strake
            x_min_base = -36.0 + (strake % 3) * 7.5 + (4.0 if side < 0 else 0.0)
            xs = np.arange(x_min_base, 51.0, 0.85, dtype=np.float32)
            zs = np.arange(z0, z1, 0.85, dtype=np.float32)
            X, Z = np.meshgrid(xs, zs, indexing="ij")
            X, Z = X.ravel(), Z.ravel()

            # Jagged splintered aft break
            break_x = x_min_base + 5.5 * np.sin(Z * 0.45 + strake * 1.7 + side)
            m = X >= break_x
            X, Z = X[m], Z[m]

            # Pointed prow taper: u=0 at aft, u=1 at prow (+52)
            u = np.clip((X + 42.0) / 94.0, 0.0, 1.0)
            # Half-beam narrows smoothly to 0 at prow
            beam = 25.0 * (1.0 - (u ** 1.75)) * (0.45 + 0.55 * np.clip(Z / 24.0, 0.0, 1.0) ** 0.65)
            # Clinker lap step outward per strake
            lap = 0.7 * strake
            Y = side * (beam + lap)
            # Sheer line rises toward prow
            Z_sheer = Z + 9.5 * (u ** 2.2)

            # Thickness 2.2 voxels inward
            for thick in (0.0, -1.0, -2.0):
                p_loc = np.stack([X, Y + side * thick, Z_sheer], axis=1)
                p_w = _transform_hull(p_loc, roll, pitch, yaw, z_sink)
                above = p_w[:, 2] >= 0.4
                if not np.any(above):
                    continue
                p_w = p_w[above]
                pal = OAK_BLEACHED if thick == 0.0 else OAK_TIMBER
                c = _timber_col(p_loc[above], pal, seed=710 + strake, plank_id=strake + (0 if side > 0 else 5))
                plank_pts.append(p_w)
                plank_cols.append(c)
                plank_mats.append(np.full(len(p_w), MAT_MATTE, dtype=np.uint8))

            # Dark iron nails along clinker plank seam
            nail_xs = np.arange(x_min_base + 6.0, 46.0, 9.0, dtype=np.float32)
            for nx in nail_xs:
                u_n = np.clip((nx + 42.0) / 94.0, 0.0, 1.0)
                z_n = z0 + 1.0 + 9.5 * (u_n ** 2.2)
                beam_n = 25.0 * (1.0 - (u_n ** 1.75)) * (0.45 + 0.55 * np.clip((z0 + 1.0) / 24.0, 0.0, 1.0) ** 0.65)
                y_n = side * (beam_n + 0.7 * strake + 0.5)
                p_n = _transform_hull(np.array([[nx, y_n, z_n]], dtype=np.float32), roll, pitch, yaw, z_sink)
                if p_n[0, 2] >= 0.8:
                    plank_pts.append(p_n)
                    plank_cols.append(pick(IRON_NAIL, np.array([0.45])))
                    plank_mats.append(np.array([MAT_IRON], dtype=np.uint8))

    # Curved stempost (keel rising to prow tip)
    s_u = np.linspace(0.0, 1.0, 80, dtype=np.float32)
    stem_x = -32.0 + s_u * 85.0
    stem_z = 0.5 + 32.0 * (s_u ** 3.2)
    for dx in (-1.0, 0.0, 1.0):
        for dy in (-1.2, 0.0, 1.2):
            for dz in (0.0, 1.0, 2.0):
                p_loc = np.stack([stem_x + dx, np.full_like(stem_x, dy), stem_z + dz], axis=1)
                p_w = _transform_hull(p_loc, roll, pitch, yaw, z_sink)
                above = p_w[:, 2] >= 0.4
                if np.any(above):
                    plank_pts.append(p_w[above])
                    plank_cols.append(_timber_col(p_loc[above], OAK_DARK, seed=720, plank_id=2))
                    plank_mats.append(np.full(int(above.sum()), MAT_MATTE, dtype=np.uint8))

    # Exposed curved interior oak ribs
    for rib_idx, rx in enumerate([-26.0, -14.0, -2.0, 10.0, 22.0, 34.0]):
        u_r = np.clip((rx + 42.0) / 94.0, 0.0, 1.0)
        z_top = 24.0 + 9.5 * (u_r ** 2.2)
        if rib_idx == 0:
            z_top -= 6.0  # broken rib
        for side in (-1.0, 1.0):
            zs = np.linspace(1.5, z_top, 30, dtype=np.float32)
            beam = 25.0 * (1.0 - (u_r ** 1.75)) * (0.45 + 0.55 * np.clip((zs - 9.5 * (u_r ** 2.2)) / 24.0, 0.0, 1.0) ** 0.65)
            for drx in (-1.0, 0.0, 1.0):
                for dry in (-1.5, -2.5):
                    p_loc = np.stack([np.full_like(zs, rx + drx), side * np.maximum(0.0, beam + dry), zs], axis=1)
                    p_w = _transform_hull(p_loc, roll, pitch, yaw, z_sink)
                    above = p_w[:, 2] >= 0.4
                    if np.any(above):
                        plank_pts.append(p_w[above])
                        plank_cols.append(_timber_col(p_loc[above], OAK_TIMBER, seed=730 + rib_idx, plank_id=rib_idx))
                        plank_mats.append(np.full(int(above.sum()), MAT_MATTE, dtype=np.uint8))

    # Snapped wooden thwart (bench) across mid-hull
    tx = np.arange(-8.0, 4.0, 0.9, dtype=np.float32)
    ty = np.arange(-19.0, 16.0, 0.9, dtype=np.float32)
    TX, TY = np.meshgrid(tx, ty, indexing="ij")
    TX, TY = TX.ravel(), TY.ravel()
    # Snapped diagonal break on +Y side
    m_th = TY < (11.0 + 0.6 * TX)
    TX, TY = TX[m_th], TY[m_th]
    for dz in (0.0, 1.0, 2.0):
        p_loc = np.stack([TX, TY, np.full_like(TX, 18.0 + dz)], axis=1)
        p_w = _transform_hull(p_loc, roll, pitch, yaw, z_sink)
        above = p_w[:, 2] >= 0.4
        if np.any(above):
            plank_pts.append(p_w[above])
            plank_cols.append(_timber_col(p_loc[above], OAK_BLEACHED, seed=740, plank_id=4))
            plank_mats.append(np.full(int(above.sum()), MAT_MATTE, dtype=np.uint8))

    # Snapped wooden oar resting across the gunwale onto the sand
    oar_t = np.linspace(0.0, 1.0, 75, dtype=np.float32)
    p0 = np.array([-34.0, -28.0, 1.2], dtype=np.float32)
    p1 = np.array([12.0, 8.0, 22.0], dtype=np.float32)
    oar_pts = p0[None, :] * (1.0 - oar_t[:, None]) + p1[None, :] * oar_t[:, None]
    for idx in range(len(oar_pts)):
        t = float(oar_t[idx])
        # Flat oar blade near sand end (t < 0.32), round shaft elsewhere
        is_blade = t < 0.32
        rw = 3.2 if is_blade else 1.2
        rh = 0.8 if is_blade else 1.2
        for dx in np.linspace(-rw, rw, 5 if is_blade else 3):
            for dz in np.linspace(-rh, rh, 3):
                pt = oar_pts[idx] + np.array([dx * 0.5, dx * 0.8, dz], dtype=np.float32)
                if pt[2] >= 0.4:
                    plank_pts.append(pt[None, :])
                    plank_cols.append(_timber_col(pt[None, :], OAK_BLEACHED, seed=750, plank_id=1))
                    plank_mats.append(np.array([MAT_MATTE], dtype=np.uint8))

    g.set_pts(np.concatenate(plank_pts), np.concatenate(plank_cols), np.concatenate(plank_mats))
    return g


def boat_wreck_stern() -> Grid:
    """Variant B: Broken stern/hull-rib section of a medieval wooden skiff half-buried in sand
    with splintered weathered grey-brown timber planks and a draped scrap of dark seaweed."""
    g = Grid(144, 110, 62)
    roll = math.radians(-28.0)
    pitch = math.radians(10.0)
    yaw = math.radians(-25.0)
    z_sink = 7.5

    plank_pts, plank_cols, plank_mats = [], [], []

    # Broken hull-rib section: x in [-46, +38] (stern transom at -46, splintered break at +38)
    for side in (-1.0, 1.0):
        for strake in range(5):
            z0 = 2.0 + strake * 4.5
            z1 = z0 + 4.8
            x_max_base = 24.0 + ((strake * 7) % 13) - (6.0 if side > 0 else 0.0)
            xs = np.arange(-44.0, x_max_base, 0.85, dtype=np.float32)
            zs = np.arange(z0, z1, 0.85, dtype=np.float32)
            X, Z = np.meshgrid(xs, zs, indexing="ij")
            X, Z = X.ravel(), Z.ravel()

            # Splintered jagged break on +X side
            break_x = x_max_base - 6.0 * np.abs(np.sin(Z * 0.55 + strake * 2.1))
            m = X <= break_x
            X, Z = X[m], Z[m]

            # Stern narrows gently toward transom (-46)
            u = np.clip((X + 46.0) / 84.0, 0.0, 1.0)
            beam = (16.0 + 10.0 * np.sin(u * math.pi * 0.75)) * (0.50 + 0.50 * np.clip(Z / 23.0, 0.0, 1.0) ** 0.7)
            lap = 0.65 * strake
            Y = side * (beam + lap)
            Z_sheer = Z + 4.0 * ((1.0 - u) ** 2.0)

            for thick in (0.0, -1.0, -2.0):
                p_loc = np.stack([X, Y + side * thick, Z_sheer], axis=1)
                p_w = _transform_hull(p_loc, roll, pitch, yaw, z_sink)
                above = p_w[:, 2] >= 0.4
                if not np.any(above):
                    continue
                p_w = p_w[above]
                pal = OAK_TIMBER if (strake % 2 == 0) else OAK_BLEACHED
                c = _timber_col(p_loc[above], pal, seed=810 + strake, plank_id=strake + (0 if side > 0 else 5))
                plank_pts.append(p_w)
                plank_cols.append(c)
                plank_mats.append(np.full(len(p_w), MAT_MATTE, dtype=np.uint8))

            # Iron nails
            for nx in np.arange(-40.0, x_max_base - 6.0, 10.0):
                u_n = np.clip((nx + 46.0) / 84.0, 0.0, 1.0)
                beam_n = (16.0 + 10.0 * np.sin(u_n * math.pi * 0.75)) * (0.50 + 0.50 * np.clip((z0 + 1.0) / 23.0, 0.0, 1.0) ** 0.7)
                y_n = side * (beam_n + 0.65 * strake + 0.5)
                z_n = z0 + 1.0 + 4.0 * ((1.0 - u_n) ** 2.0)
                p_n = _transform_hull(np.array([[nx, y_n, z_n]], dtype=np.float32), roll, pitch, yaw, z_sink)
                if p_n[0, 2] >= 0.8:
                    plank_pts.append(p_n)
                    plank_cols.append(pick(IRON_NAIL, np.array([0.45])))
                    plank_mats.append(np.array([MAT_IRON], dtype=np.uint8))

    # Flat weathered stern transom board at x = -44
    ty = np.arange(-16.0, 16.5, 0.9, dtype=np.float32)
    tz = np.arange(2.0, 26.0, 0.9, dtype=np.float32)
    TY, TZ = np.meshgrid(ty, tz, indexing="ij")
    TY, TZ = TY.ravel(), TZ.ravel()
    max_y = 16.0 * (0.50 + 0.50 * np.clip(TZ / 23.0, 0.0, 1.0) ** 0.7)
    m_tr = np.abs(TY) <= max_y
    TY, TZ = TY[m_tr], TZ[m_tr]
    for dx in (-1.0, 0.0, 1.0):
        p_loc = np.stack([np.full_like(TY, -44.0 + dx), TY, TZ + 4.0], axis=1)
        p_w = _transform_hull(p_loc, roll, pitch, yaw, z_sink)
        above = p_w[:, 2] >= 0.4
        if np.any(above):
            plank_pts.append(p_w[above])
            plank_cols.append(_timber_col(p_loc[above], OAK_BLEACHED, seed=825, plank_id=3))
            plank_mats.append(np.full(int(above.sum()), MAT_MATTE, dtype=np.uint8))

    # Exposed skeletal curved oak ribs extending beyond the broken planking
    for rib_idx, rx in enumerate([-32.0, -18.0, -4.0, 10.0, 24.0, 36.0]):
        u_r = np.clip((rx + 46.0) / 84.0, 0.0, 1.0)
        z_top = 24.0 if rib_idx < 4 else (20.0 - (rib_idx - 4) * 4.0)
        for side in (-1.0, 1.0):
            zs = np.linspace(1.5, z_top, 28, dtype=np.float32)
            beam = (16.0 + 10.0 * np.sin(u_r * math.pi * 0.75)) * (0.50 + 0.50 * np.clip(zs / 23.0, 0.0, 1.0) ** 0.7)
            for drx in (-1.0, 0.0, 1.0):
                for dry in (-1.4, -2.4):
                    p_loc = np.stack([np.full_like(zs, rx + drx), side * np.maximum(0.0, beam + dry), zs], axis=1)
                    p_w = _transform_hull(p_loc, roll, pitch, yaw, z_sink)
                    above = p_w[:, 2] >= 0.4
                    if np.any(above):
                        plank_pts.append(p_w[above])
                        plank_cols.append(_timber_col(p_loc[above], OAK_DARK, seed=830 + rib_idx, plank_id=rib_idx))
                        plank_mats.append(np.full(int(above.sum()), MAT_MATTE, dtype=np.uint8))

    g.set_pts(np.concatenate(plank_pts), np.concatenate(plank_cols), np.concatenate(plank_mats))

    # Draped scrap of dark wet seaweed hanging over the broken gunwale & trailing onto sand
    drape_t = np.linspace(0.0, 1.0, 48, dtype=np.float32)
    sw_pts, sw_cols, sw_mats = [], [], []
    for strand in (-3.0, 0.0, 3.2):
        for t in drape_t:
            # Arch over the upper gunwale (z ~ 24) and hang down to sand (z ~ 1)
            lx = -8.0 + strand + 4.5 * math.sin(t * 5.0 + strand)
            ly = 14.0 + t * 18.0 + 2.0 * math.cos(t * 7.0)
            lz = 24.0 * (1.0 - t ** 1.6) + 1.2
            p_w = _transform_hull(np.array([[lx, ly, lz]], dtype=np.float32), roll, pitch, yaw, z_sink)[0]
            if p_w[2] < 0.5:
                p_w[2] = 0.6 + 0.4 * math.sin(t * 12.0)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if abs(dx) + abs(dy) <= 1:
                        sw_pts.append(p_w + np.array([dx, dy, 0.0], dtype=np.float32))
                        sw_cols.append(pick(KELP_DARK if strand == 0.0 else KELP_BROWN, 0.35 + 0.4 * (1.0 - t)))
                        sw_mats.append(MAT_WET if dx == 0 and dy == 0 else MAT_SATIN)

    g.set_pts(
        np.array(sw_pts, dtype=np.float32),
        np.array(sw_cols, dtype=np.float32),
        np.array(sw_mats, dtype=np.uint8),
    )
    return g


# ---------------------------------------------------------------------------------------
# Model registry
# ---------------------------------------------------------------------------------------
MODELS = {
    "shell_conch": shell_conch,
    "shell_scallop": shell_scallop,
    "shell_cluster": shell_cluster,
    "seaweed_kelp_a": seaweed_kelp_a,
    "seaweed_kelp_b": seaweed_kelp_b,
    "seaweed_ribbon": seaweed_ribbon,
    "boat_wreck_prow": boat_wreck_prow,
    "boat_wreck_stern": boat_wreck_stern,
}


# ---------------------------------------------------------------------------------------
# Auto-framing, Cycles rendering & shelf packing
# ---------------------------------------------------------------------------------------
def _compute_auto_frame(grid: Grid, px_per_unit: float, margin_px: int = 20) -> tuple[tuple[int, int], int]:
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
    scene.render.filter_size = 0.85 if ss == 1 else 0.75
    grid.despeckle()
    grid.apply_voxel_ao(strength=0.22)
    frame, base = _compute_auto_frame(grid, C.PX_PER_UNIT, margin_px=22)
    C.camera(frame[0], frame[1], base_from_bottom=base, ss=ss)
    C.lights()
    C.shadow_catcher(size=6.0)
    hv, _, _ = grid.height_voxels()
    root, _objs, _vs, quads = build_blender_mesh(grid, target_world_height=hv * VOX_SIZE, canonical_height=hv)
    root.rotation_euler = (0.0, 0.0, 0.0)
    C.render(path)
    img = C.load_rgba(path)
    if ss > 1:
        img = C.downsample(img, ss)
    return img, base, quads


def _crop_and_measure(rendered: list[tuple[str, np.ndarray, int]]):
    items = []
    cropped_map: dict[str, tuple[np.ndarray, int, int]] = {}
    for name, img, base in rendered:
        a = img[..., 3] > 0.02
        ys, xs = np.where(a)
        if len(ys) == 0:
            raise RuntimeError(f"Empty render for {name}")
        y0, y1, x0, x1 = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
        crop = img[y0:y1, x0:x1]
        gx = img.shape[1] // 2 - x0
        gy = (img.shape[0] - base) - y0
        items.append((name, crop, gx, gy))
        cropped_map[name] = (crop, gx, gy)
    return items, cropped_map


def _pack_sheet(rendered: list[tuple[str, np.ndarray, int]], out_png: str | None, out_json: str | None):
    import common as C

    items, cropped_map = _crop_and_measure(rendered)
    items.sort(key=lambda it: (-math.ceil(it[1].shape[0] / CELL), -math.ceil(it[1].shape[1] / CELL), it[0]))
    rows, cur, x = [], [], 0
    for it in items:
        cw = math.ceil(it[1].shape[1] / CELL)
        if x + cw > SHEET_W:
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

    if out_png and out_json:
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
        print(f"saved beach_props sheet {sheet_w_px}x{sheet_h_px} frames={len(frames)}", flush=True)

    return cropped_map, (sheet_w_px, sheet_h_px)


# ---------------------------------------------------------------------------------------
# Pure-NumPy Labeled Showcase Montage on IdleRealm Beach Sand (#d8c295)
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
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def _draw_text(canvas: np.ndarray, text: str, x: int, y: int, color=(0.95, 0.92, 0.86), scale: int = 2):
    H, W = canvas.shape[:2]
    cx = x
    for ch in text.upper():
        pat = _FONT5X7.get(ch, _FONT5X7[" "])
        for r, row in enumerate(pat):
            for c, bit in enumerate(row):
                if bit == "1":
                    y0, y1 = y + r * scale, y + (r + 1) * scale
                    x0, x1 = cx + c * scale, cx + (c + 1) * scale
                    if 0 <= y0 and y1 <= H and 0 <= x0 and x1 <= W:
                        canvas[y0:y1, x0:x1, :3] = color
        cx += 6 * scale


def _alpha_blit(canvas: np.ndarray, sprite: np.ndarray, x: int, y: int):
    H, W = canvas.shape[:2]
    sh, sw = sprite.shape[:2]
    sx0, sy0 = max(0, -x), max(0, -y)
    dx0, dy0 = max(0, x), max(0, y)
    cw = min(sw - sx0, W - dx0)
    ch = min(sh - sy0, H - dy0)
    if cw <= 0 or ch <= 0:
        return
    src = sprite[sy0:sy0 + ch, sx0:sx0 + cw]
    dst = canvas[dy0:dy0 + ch, dx0:dx0 + cw]
    a = src[..., 3:4]
    dst[..., :3] = src[..., :3] * a + dst[..., :3] * (1.0 - a)
    dst[..., 3] = 1.0


def _build_showcase_montage(cropped_map: dict[str, tuple[np.ndarray, int, int]], out_path: str):
    """Labeled showcase montage on IdleRealm beach sand (#d8c295) at 1:1 scale + 2x detail crop."""
    import common as C

    # sRGB #d8c295 -> linear-ish float for Blender RGBA save (Blender writes sRGB from linear buffer!)
    # Note: common.save_rgba writes directly to a float image with default sRGB output transform,
    # so sRGB values around (0.847, 0.761, 0.584) look exact when saved via C.save_rgba.
    sand_bg = np.array([0.847, 0.761, 0.584], dtype=np.float32)
    hdr_bg = np.array([0.16, 0.14, 0.12], dtype=np.float32)
    line_col = np.array([0.70, 0.61, 0.45], dtype=np.float32)

    sections = [
        ("1:1 SCALE - SHELLS & SEAWEED (1-TILE, SCALE 2.0)", [
            "shell_conch", "shell_scallop", "shell_cluster",
            "seaweed_kelp_a", "seaweed_kelp_b", "seaweed_ribbon",
        ], 1),
        ("1:1 SCALE - BOAT WRECKAGE (2-TILE HERO-SCALE, SCALE 2.0)", [
            "boat_wreck_prow", "boat_wreck_stern",
        ], 1),
        ("2X DETAIL CROP - SHELLS, SEAWEED & BOAT PROW", [
            "shell_conch", "shell_scallop", "seaweed_kelp_a", "boat_wreck_prow",
        ], 2),
    ]

    pad_x = 28
    header_h = 34
    label_h = 28
    row_layouts = []
    max_w = 900
    total_h = 20

    for title, names, zoom in sections:
        sprites = {}
        for n in names:
            crop, gx, gy = cropped_map[n]
            if zoom > 1:
                crop = np.repeat(np.repeat(crop, zoom, axis=0), zoom, axis=1)
                gx, gy = gx * zoom, gy * zoom
            sprites[n] = (crop, gx, gy)
        above = max(sprites[n][2] for n in names) + 18
        below = max(sprites[n][0].shape[0] - sprites[n][2] for n in names) + 14
        row_w = pad_x
        for n in names:
            sw = sprites[n][0].shape[1]
            lbl_w = len(n) * 12 + 12
            row_w += max(sw, lbl_w) + pad_x
        max_w = max(max_w, row_w)
        row_h = header_h + above + below + label_h + 14
        row_layouts.append((title, names, sprites, above, below, row_h))
        total_h += row_h

    canvas = np.zeros((total_h, max_w, 4), dtype=np.float32)
    # Subtle sandy grain texture on #d8c295 background
    rng = np.random.RandomState(42)
    grain = (rng.rand(total_h, max_w, 1).astype(np.float32) - 0.5) * 0.035
    canvas[..., :3] = np.clip(sand_bg[None, None, :] + grain, 0.0, 1.0)
    canvas[..., 3] = 1.0

    y_cur = 12
    for title, names, sprites, above, below, row_h in row_layouts:
        canvas[y_cur:y_cur + header_h - 4, 14:max_w - 14, :3] = hdr_bg
        _draw_text(canvas, title, 26, y_cur + 8, color=(0.96, 0.91, 0.80), scale=2)

        y_ground = y_cur + header_h + above
        canvas[y_ground:y_ground + 1, 18:max_w - 18, :3] = line_col

        x_cur = pad_x
        for n in names:
            crop, gx, gy = sprites[n]
            sh, sw = crop.shape[:2]
            lbl_w = len(n) * 12 + 12
            slot_w = max(sw, lbl_w)
            sx = x_cur + (slot_w - sw) // 2
            sy = y_ground - gy
            _alpha_blit(canvas, crop, sx, sy)
            lx = x_cur + (slot_w - len(n) * 12) // 2
            ly = y_ground + below + 4
            canvas[ly - 4:ly + 18, x_cur + 2:x_cur + slot_w - 2, :3] = hdr_bg
            _draw_text(canvas, n, lx, ly, color=(0.95, 0.92, 0.86), scale=2)
            x_cur += slot_w + pad_x

        y_cur += row_h

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    C.save_rgba(canvas, out_path)
    print(f"saved montage {out_path} ({max_w}x{total_h})", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    mockup = "--mockup" in argv
    tier = 1 if mockup else 3
    samples_override = None
    for a in argv:
        if a.startswith("--tier="):
            tier = int(a.split("=", 1)[1])
        elif a.startswith("--samples="):
            samples_override = int(a.split("=", 1)[1])

    if mockup or tier == 1:
        samples, ss = 12, 1
    else:
        samples, ss = 64, 2
    if samples_override is not None:
        samples = samples_override

    t_total = time.perf_counter()
    rendered = []
    with tempfile.TemporaryDirectory(prefix="beach_props_") as tmpdir:
        for name, builder in MODELS.items():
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

    if mockup:
        cropped_map, (sw, sh) = _pack_sheet(rendered, None, None)
        _build_showcase_montage(cropped_map, MOCKUP_OUT)
        os.makedirs(os.path.dirname(BRAIN_COPY), exist_ok=True)
        shutil.copy2(MOCKUP_OUT, BRAIN_COPY)
        print(f"saved brain copy {BRAIN_COPY}", flush=True)
        print(f"estimated final sheet: {sw}x{sh} px (~{int(sw * sh * 0.35 / 1024)} KB PNG)", flush=True)
    else:
        out_png = os.path.join(OUT_DIR, "beach_props.png")
        out_json = os.path.join(OUT_DIR, "beach_props.json")
        cropped_map, (sw, sh) = _pack_sheet(rendered, out_png, out_json)
        _build_showcase_montage(cropped_map, MOCKUP_OUT)

    print(f"Time total={time.perf_counter() - t_total:.1f}s", flush=True)


if __name__ == "__main__":
    main()
