"""Corrupted Oasis Dungeon & Sinkhole Entrance Kit — A 2.0 voxel art (VOX_SIZE = 1/84 u).

Builds and renders the 12-piece Corrupted Oasis Dungeon & Sinkhole Entrance Kit via Cycles
(common.py warm upper-left key, cool fill, OIDN denoise, scale 2.0) into:
  - assets/rendered/buildings3/corrupted_oasis.png      (<= 2048x2048 px)
  - assets/rendered/buildings3/corrupted_oasis.json     (Kit v3 / BuildingKit schema, matching bog_dungeon.json)
  - assets/rendered/buildings3/corrupted_oasis_glow.png (exact same dimensions & frame offsets as base sheet)
  - assets/rendered/buildings3/corrupted_oasis_glow.json(Kit v3 glow companion matching bog_dungeon_glow.json)
And generates a labeled review contact montage:
  - build/mockups/desert_dungeon/corrupted_kit_tier1_montage.png

Exact 12-piece contract (3 lit glow pieces: crater_pit, obsidian_fin_cyan_a, obsidian_fin_cyan_b):
  1. crater_pit              (12x12, lit=True) - massive jagged blackened sinkhole crater + blazing crimson abyssal pit
  2. scorched_earth_a        (2x2, flat)      - cracked dark charcoal/ash scorched ground plates
  3. scorched_earth_b        (2x2, flat)      - cracked charcoal plates with creeping purple crack tendrils
  4. obsidian_fin_cyan_a     (2x2, lit=True)  - leaning ~40 deg blackened obsidian fins + glowing cyan fissures (R)
  5. obsidian_fin_cyan_b     (2x2, lit=True)  - leaning ~40 deg blackened obsidian fins + glowing cyan fissures (L)
  6. purple_vines_a          (2x1)            - gnarled thorny dark-purple/magenta-violet vines (+X sprawl)
  7. purple_vines_b          (2x1)            - gnarled thorny dark-purple/magenta-violet vines (+Y sprawl)
  8. purple_vines_c          (1x1)            - coiled thorny dark-purple corruption vine cluster curling upward
  9. sandstone_balustrade_x  (2x1)            - weathered carved golden-sandstone balustrade along +X axis
 10. sandstone_balustrade_y  (2x1)            - weathered carved golden-sandstone balustrade along +Y axis
 11. cavern_pillar_a         (1x1)            - tall intact weathered carved golden-sandstone temple column
 12. cavern_pillar_b         (2x1)            - broken half-ruined sandstone column + fallen drum + purple vines

Usage:
    A:/Tools/blender/blender.exe -b --python tools/blender/corrupted_oasis_kit.py -- [--tier=1|--tier=3] [--samples=16] [--ss=2] [--only=a,b] [--montage-only]
"""
from __future__ import annotations

import gc
import glob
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

OUT_DIR = os.path.join(_REPO, "assets", "rendered", "buildings3")
MONTAGE_PATH = os.path.join(_REPO, "build", "mockups", "desert_dungeon", "corrupted_kit_tier1_montage.png")

import numpy as np

VOX_SIZE = 1.0 / 84.0  # exact 0.01190476... u/vox (84 voxels = 1 game cell = 1.0u)
CELL_VOX = 84
HERO_VOX = 139         # ~1.65u hero height in voxels
CELL_PX = 128          # 1 cell = 128x64 iso diamond at scale 2.0
MAX_SHEET = 2048

# Material IDs
MAT_STONE = 1          # matte sandstone / charred scorched rock
MAT_OBSIDIAN = 2       # dark volcanic blackened obsidian (crisp low-roughness facets)
MAT_VINE = 3           # gnarled corrupting purple-violet vine bark
MAT_EMISSIVE_RED = 4   # blazing crimson-red abyssal pit & boss portal (NO GREEN!)
MAT_EMISSIVE_CYAN = 5  # glowing cyan/teal crystal fissures in obsidian fins


# ---------------------------------------------------------------------------------------
# Color palettes (sRGB hex -> linear RGB for Blender Principled BSDF)
# ---------------------------------------------------------------------------------------
def _lin(h: str) -> np.ndarray:
    h = h.lstrip("#")
    c = np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def _srgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def P(*hexes: str) -> np.ndarray:
    return np.stack([_lin(h) for h in hexes])


def pick(pal: np.ndarray, v) -> np.ndarray:
    k = len(pal)
    return pal[np.clip((np.asarray(v) * k).astype(np.int32), 0, k - 1)]


# Scorched blackened earth & charred crater rock (ref_entrance_cyan.jpg / ref_entrance_vines.jpg)
SCORCH_DEEP = P("#100e10", "#171416", "#1f1b1d")
SCORCH_DARK = P("#262223", "#302b2c", "#3a3435")
SCORCH_MID = P("#443d3d", "#504847", "#5c5351")
SCORCH_ASH = P("#675e5a", "#756a64", "#84786e")
PIT_CHAR_RED = P("#2d0f10", "#421312", "#591815", "#6e1d16")

# Volcanic blackened obsidian fins (ref_entrance_cyan.jpg)
OBS_DEEP = P("#0d1016", "#141820", "#1b212b")
OBS_MID = P("#232b37", "#2d3645", "#384354")
OBS_EDGE = P("#495668", "#5a697d")

# Glowing cyan/teal crystal fissures (ref_entrance_cyan.jpg)
CYAN_DEEP = P("#049e9c", "#0ac7c2")
CYAN_MID = P("#1cf2e4", "#48fff1")
CYAN_CORE = P("#a2fff8", "#e2fffd")

# Blazing crimson abyssal pit & boss portal (CRIMSON & SHADOW ONLY - ZERO GREEN!)
CRIM_DEEP = P("#680307", "#99050a")
CRIM_MID = P("#cc0a0d", "#ed1410")
CRIM_HOT = P("#ff2b14", "#ff5224")

# Corrupting purple-violet vines (darker, richer aubergine-violet matching ref_entrance_vines.jpg)
VINE_DEEP = P("#13071c", "#1f0b2e", "#2d1042")
VINE_MID = P("#3e165c", "#521d78", "#682696")
VINE_HI = P("#7e30b0", "#963ec9")

# Weathered golden-ochre temple sandstone (ref_interior.jpg / desert_ruins.py calibrated)
SAND_LIGHT = P("#d8a454", "#e4b464", "#efc374", "#f6cf82")
SAND_MID = P("#b8823c", "#c8934a", "#d6a357", "#e2b266")
SAND_DARK = P("#7e5324", "#94652f", "#a8763a")
SAND_MORTAR = P("#523415", "#67421c", "#7b5226")
DARK_VOID = P("#0d0808", "#160d0c", "#1f1210")


# ---------------------------------------------------------------------------------------
# Fast deterministic 3D value noise & 2D Voronoi mudcracks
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
    out = np.zeros(len(q), dtype=np.float32)
    for dx in (0, 1):
        wx = f[:, 0] if dx else 1.0 - f[:, 0]
        ix = (i0[:, 0] + dx) & 31
        for dy in (0, 1):
            wxy = wx * (f[:, 1] if dy else 1.0 - f[:, 1])
            iy = (i0[:, 1] + dy) & 31
            for dz in (0, 1):
                w = wxy * (f[:, 2] if dz else 1.0 - f[:, 2])
                out += w * L[ix, iy, (i0[:, 2] + dz) & 31]
    return out


def noise2(x: np.ndarray, y: np.ndarray, scale: float, seed: int = 0) -> np.ndarray:
    sh = x.shape
    xr, yr = x.ravel(), y.ravel()
    p = np.stack([xr, yr, np.zeros_like(xr)], axis=-1).astype(np.float32)
    return noise3(p, scale, seed).reshape(sh)


def voronoi_cracks_2d(X: np.ndarray, Y: np.ndarray, cell_sz: float, seed: int = 1):
    """Return (edge_dist, cell_hash, cell_d1) in voxel units for organic polygonal mudcrack plates."""
    sh = X.shape
    gx = X / cell_sz
    gy = Y / cell_sz
    ix = np.floor(gx).astype(np.int32)
    iy = np.floor(gy).astype(np.int32)

    rng = np.random.RandomState(seed * 1009 + 37)
    tab_x = rng.uniform(0.14, 0.86, (32, 32)).astype(np.float32)
    tab_y = rng.uniform(0.14, 0.86, (32, 32)).astype(np.float32)
    tab_h = rng.uniform(0.0, 1.0, (32, 32)).astype(np.float32)

    d1 = np.full(sh, 1e9, dtype=np.float32)
    d2 = np.full(sh, 1e9, dtype=np.float32)
    best_h = np.zeros(sh, dtype=np.float32)

    for ox in (-1, 0, 1):
        nx = ix + ox
        tx = nx & 31
        for oy in (-1, 0, 1):
            ny = iy + oy
            ty = ny & 31
            px = nx.astype(np.float32) + tab_x[tx, ty]
            py = ny.astype(np.float32) + tab_y[tx, ty]
            d = np.hypot(gx - px, gy - py)
            m1 = d < d1
            d2 = np.where(m1, d1, np.minimum(d2, d))
            d1 = np.where(m1, d, d1)
            best_h = np.where(m1, tab_h[tx, ty], best_h)

    # Distance to nearest Voronoi bisector edge, converted back to voxel units
    edge_dist = (d2 - d1) * cell_sz * 0.5
    return edge_dist, best_h, d1 * cell_sz


# ---------------------------------------------------------------------------------------
# Fast vectorized VoxelGrid (supports z_offset < 0 for recessed crater pit!)
# ---------------------------------------------------------------------------------------
class VoxelGrid:
    """Voxel grid centered on X,Y around 0; Z spans [z_offset, z_offset + nz)."""

    def __init__(self, nx: int, ny: int, nz: int, z_offset: int = 0, vox_scale: float = 1.0):
        self.nx, self.ny, self.nz = int(nx), int(ny), int(nz)
        self.z_offset = int(z_offset)
        self.vox_scale = float(vox_scale)
        self.occ = np.zeros((self.nx, self.ny, self.nz), dtype=bool)
        self.rgb = np.zeros((self.nx, self.ny, self.nz, 3), dtype=np.float16)
        self.mat = np.zeros((self.nx, self.ny, self.nz), dtype=np.uint8)
        self.lights: list[dict] = []  # optional Cycles lights: {pos, color, energy_day, energy_glow, radius}

    def count(self) -> int:
        return int(self.occ.sum())

    def despeckle(self):
        o = self.occ
        pd = np.pad(o, 1)
        nb = (
            pd[:-2, 1:-1, 1:-1].astype(np.uint8) + pd[2:, 1:-1, 1:-1]
            + pd[1:-1, :-2, 1:-1] + pd[1:-1, 2:, 1:-1]
            + pd[1:-1, 1:-1, :-2] + pd[1:-1, 1:-1, 2:]
        )
        o &= ~(o & (nb == 0))

    def _ix(self, x0, x1):
        i0 = max(0, int(math.floor(x0)) + self.nx // 2)
        i1 = min(self.nx, int(math.ceil(x1)) + self.nx // 2)
        return i0, i1

    def _iy(self, y0, y1):
        j0 = max(0, int(math.floor(y0)) + self.ny // 2)
        j1 = min(self.ny, int(math.ceil(y1)) + self.ny // 2)
        return j0, j1

    def _iz(self, z0, z1):
        k0 = max(0, int(math.floor(z0)) - self.z_offset)
        k1 = min(self.nz, int(math.ceil(z1)) - self.z_offset)
        return k0, k1

    def coords(self, i0, i1, j0, j1, k0, k1):
        xs = np.arange(i0, i1, dtype=np.float32) - self.nx // 2 + 0.5
        ys = np.arange(j0, j1, dtype=np.float32) - self.ny // 2 + 0.5
        zs = np.arange(k0, k1, dtype=np.float32) + self.z_offset + 0.5
        return np.meshgrid(xs, ys, zs, indexing="ij")

    def put_slice(self, i0, i1, j0, j1, k0, k1, mask, col, mat_id=MAT_STONE):
        if i0 >= i1 or j0 >= j1 or k0 >= k1:
            return
        if mask is None:
            self.occ[i0:i1, j0:j1, k0:k1] = True
            self.rgb[i0:i1, j0:j1, k0:k1] = col
            self.mat[i0:i1, j0:j1, k0:k1] = mat_id
        else:
            if not np.any(mask):
                return
            so = self.occ[i0:i1, j0:j1, k0:k1]
            sr = self.rgb[i0:i1, j0:j1, k0:k1]
            sm = self.mat[i0:i1, j0:j1, k0:k1]
            so[mask] = True
            sr[mask] = col[mask] if getattr(col, "ndim", 1) == 4 else col
            sm[mask] = mat_id[mask] if getattr(mat_id, "ndim", 0) == 3 else mat_id

    def carve_box(self, x0, x1, y0, y1, z0, z1):
        i0, i1 = self._ix(x0, x1)
        j0, j1 = self._iy(y0, y1)
        k0, k1 = self._iz(z0, z1)
        if i0 < i1 and j0 < j1 and k0 < k1:
            self.occ[i0:i1, j0:j1, k0:k1] = False
            self.mat[i0:i1, j0:j1, k0:k1] = 0

    def fill_sandstone(self, x0, x1, y0, y1, z0, z1, seed=1, pal=SAND_MID,
                       course_h=12, block_w=24, ashlar=True, erode=0.25, darken=1.0):
        """Fill a weathered carved golden-sandstone ashlar block."""
        i0, i1 = self._ix(x0, x1)
        j0, j1 = self._iy(y0, y1)
        k0, k1 = self._iz(z0, z1)
        if i0 >= i1 or j0 >= j1 or k0 >= k1:
            return
        X, Y, Z = self.coords(i0, i1, j0, j1, k0, k1)
        pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
        sx, sy, sz = X.shape

        grain = noise3(pos, 4.2, seed).reshape(sx, sy, sz)
        macro = noise3(pos, 18.0, seed + 5).reshape(sx, sy, sz)
        chip = noise3(pos, 5.5, seed + 19).reshape(sx, sy, sz)

        mask = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1) & (Z >= z0) & (Z <= z1)
        if erode > 0.0:
            dx_e = np.minimum(X - x0, x1 - X)
            dy_e = np.minimum(Y - y0, y1 - Y)
            dz_e = np.minimum(Z - z0, z1 - Z)
            near_edge = ((dx_e < 2.2).astype(np.int32) + (dy_e < 2.2).astype(np.int32) + (dz_e < 2.2).astype(np.int32)) >= 2
            mask &= ~(near_edge & (chip < erode))
        if not np.any(mask):
            return

        val = np.clip(0.32 + 0.40 * grain + 0.28 * macro, 0.0, 0.999)
        col = pick(pal, val)

        if ashlar:
            cid = np.floor((Z - z0) / max(course_h, 1)).astype(np.int32)
            cz = (Z - z0) % max(course_h, 1)
            bx = (X + (cid & 1) * (block_w * 0.5)) % max(block_w, 1)
            by = (Y + ((cid + 1) & 1) * (block_w * 0.5)) % max(block_w, 1)
            # Subtle per-block tonal shift
            bh = np.sin(np.floor((X + (cid & 1) * block_w * 0.5) / block_w) * 12.98 + cid * 78.23 + seed) * 0.5 + 0.5
            col = col * (0.90 + 0.20 * bh[..., None])
            # Recessed mortar grooves on outer skin
            on_skin = (np.minimum(X - x0, x1 - X) < 1.6) | (np.minimum(Y - y0, y1 - Y) < 1.6)
            mortar = on_skin & ((cz < 1.15) | ((bx < 1.15) & (np.minimum(Y - y0, y1 - Y) < 1.6)) |
                                ((by < 1.15) & (np.minimum(X - x0, x1 - X) < 1.6)))
            mcol = pick(SAND_MORTAR, grain)
            col = np.where(mortar[..., None], mcol, col)

        # Warm base grounding / slight soot shadow near z=0
        z_sh = 0.84 + 0.16 * np.clip(Z / 22.0, 0.0, 1.0)
        col = np.clip(col * (z_sh * darken)[..., None], 0.0, 1.0)
        self.put_slice(i0, i1, j0, j1, k0, k1, mask, col, MAT_STONE)

    def add_vine_curve(self, pts: list[tuple[float, float, float]], radii: list[float],
                       seed: int = 1, thorns: bool = True, thorn_step: float = 13.0,
                       thorn_len: float = 6.5, clamp_z_zero: bool = True):
        """Sculpt a gnarled, helically-ribbed, thorny dark-purple corruption vine along a 3D polyline."""
        # Catmull-Rom smooth subdivision for organic writhing curves
        P_arr = np.asarray(pts, dtype=np.float32)
        R_arr = np.asarray(radii, dtype=np.float32)
        if len(P_arr) < 2:
            return
        dense_p = []
        dense_r = []
        n = len(P_arr)
        for i in range(n - 1):
            p0 = P_arr[max(0, i - 1)]
            p1 = P_arr[i]
            p2 = P_arr[i + 1]
            p3 = P_arr[min(n - 1, i + 2)]
            r1, r2 = float(R_arr[i]), float(R_arr[i + 1])
            seg_len = float(np.linalg.norm(p2 - p1))
            steps = max(4, int(math.ceil(seg_len / 5.0)))
            for s in range(steps):
                t = s / steps
                t2 = t * t
                t3 = t2 * t
                q = 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 +
                           (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)
                if clamp_z_zero:
                    q[2] = max(0.5, q[2])
                dense_p.append(q)
                dense_r.append(r1 + (r2 - r1) * t)
        dense_p.append(P_arr[-1].copy())
        dense_r.append(float(R_arr[-1]))

        accum_len = 0.0
        next_thorn = thorn_step * 0.65
        rng = np.random.RandomState(seed * 911 + 17)

        for i in range(len(dense_p) - 1):
            a = dense_p[i]
            b = dense_p[i + 1]
            ra, rb = dense_r[i], dense_r[i + 1]
            d = b - a
            L = float(np.linalg.norm(d))
            if L < 1e-4:
                continue
            rmax = max(ra, rb) + 2.5
            lo = np.minimum(a, b) - rmax
            hi = np.maximum(a, b) + rmax
            i0, i1 = self._ix(lo[0], hi[0])
            j0, j1 = self._iy(lo[1], hi[1])
            k0, k1 = self._iz(max(0.0, lo[2]) if clamp_z_zero else lo[2], hi[2])
            if i0 >= i1 or j0 >= j1 or k0 >= k1:
                accum_len += L
                continue

            X, Y, Z = self.coords(i0, i1, j0, j1, k0, k1)
            t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1] + (Z - a[2]) * d[2]) / (L * L), 0.0, 1.0)
            dx = X - (a[0] + t * d[0])
            dy = Y - (a[1] + t * d[1])
            dz = Z - (a[2] + t * d[2])
            dist = np.sqrt(dx * dx + dy * dy + dz * dz)

            ang = np.arctan2(dy, dx + 1e-5)
            arc_s = accum_len + t * L
            # Helical gnarled vine ribs
            rib = np.sin(ang * 3.0 + arc_s * 0.16 + seed * 1.3)
            r_eff = (ra + (rb - ra) * t) * (1.0 + 0.16 * rib)
            mask = dist <= r_eff
            if clamp_z_zero:
                mask &= (Z >= 0.0)
            if np.any(mask):
                pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
                nz = noise3(pos, 4.0, seed + 3).reshape(X.shape)
                # Rich dark-violet underside, vivid magenta-purple sunlit upper ridges
                up_fac = np.clip((dz / np.maximum(r_eff, 0.5)) * 0.5 + 0.5, 0.0, 1.0)
                v_col = np.where(
                    ((up_fac > 0.62) & ((rib > 0.25) | (nz > 0.62)))[..., None],
                    pick(VINE_HI, np.clip(0.35 + 0.65 * nz, 0.0, 0.99)),
                    np.where(
                        (up_fac < 0.30)[..., None],
                        pick(VINE_DEEP, nz),
                        pick(VINE_MID, np.clip(0.25 + 0.75 * nz, 0.0, 0.99)),
                    ),
                )
                self.put_slice(i0, i1, j0, j1, k0, k1, mask, v_col, MAT_VINE)

            # Periodic sharp outward/upward thorn barbs
            if thorns and accum_len + L >= next_thorn and max(ra, rb) >= 1.8:
                u = d / L
                ref = np.array([0.0, 0.0, 1.0], dtype=np.float32) if abs(u[2]) < 0.85 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
                v1 = np.cross(u, ref)
                v1 /= max(float(np.linalg.norm(v1)), 1e-5)
                v2 = np.cross(u, v1)
                th_ang = float(rng.uniform(0.0, math.tau))
                side = math.cos(th_ang) * v1 + math.sin(th_ang) * v2
                # Bias thorns slightly upward so they read clearly in iso view
                tdir = side * 0.78 + np.array([0.0, 0.0, 0.55], dtype=np.float32) + u * 0.25
                tdir /= max(float(np.linalg.norm(tdir)), 1e-5)
                base_pt = 0.5 * (a + b) + side * (0.45 * ra)
                tip_pt = base_pt + tdir * (thorn_len * float(rng.uniform(0.75, 1.25)))
                self._add_thorn(base_pt, tip_pt, max(1.5, ra * 0.55), seed + int(next_thorn))
                next_thorn += thorn_step * float(rng.uniform(0.75, 1.25))

            accum_len += L

    def _add_thorn(self, p0: np.ndarray, p1: np.ndarray, r0: float, seed: int):
        d = p1 - p0
        L = float(np.linalg.norm(d))
        if L < 1.0:
            return
        lo = np.minimum(p0, p1) - (r0 + 1.5)
        hi = np.maximum(p0, p1) + (r0 + 1.5)
        i0, i1 = self._ix(lo[0], hi[0])
        j0, j1 = self._iy(lo[1], hi[1])
        k0, k1 = self._iz(max(0.0, lo[2]), hi[2])
        if i0 >= i1 or j0 >= j1 or k0 >= k1:
            return
        X, Y, Z = self.coords(i0, i1, j0, j1, k0, k1)
        t = np.clip(((X - p0[0]) * d[0] + (Y - p0[1]) * d[1] + (Z - p0[2]) * d[2]) / (L * L), 0.0, 1.0)
        dx = X - (p0[0] + t * d[0])
        dy = Y - (p0[1] + t * d[1])
        dz = Z - (p0[2] + t * d[2])
        dist = np.sqrt(dx * dx + dy * dy + dz * dz)
        rad = r0 * (1.0 - 0.78 * t)
        mask = (dist <= rad) & (Z >= 0.0)
        if np.any(mask):
            col = np.where(t[..., None] > 0.55, pick(VINE_HI, np.full_like(t, 0.75)), pick(VINE_DEEP, np.full_like(t, 0.5)))
            self.put_slice(i0, i1, j0, j1, k0, k1, mask, col, MAT_VINE)

    def add_rubble_chunk(self, cx, cy, cz, rx, ry, rz, pal=SCORCH_DARK, mat_id=MAT_STONE, seed=1):
        i0, i1 = self._ix(cx - rx - 3, cx + rx + 3)
        j0, j1 = self._iy(cy - ry - 3, cy + ry + 3)
        k0, k1 = self._iz(max(0.0, cz - rz - 2), cz + rz + 3)
        if i0 >= i1 or j0 >= j1 or k0 >= k1:
            return
        X, Y, Z = self.coords(i0, i1, j0, j1, k0, k1)
        pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
        nz = noise3(pos, max(3.5, min(rx, ry) * 0.7), seed).reshape(X.shape)
        d = np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2 + ((Z - cz) / rz) ** 2)
        mask = (d <= 0.92 + (nz - 0.5) * 0.45) & (Z >= 0.0)
        if np.any(mask):
            self.put_slice(i0, i1, j0, j1, k0, k1, mask, pick(pal, nz), mat_id)


# ---------------------------------------------------------------------------------------
# PIECE 1: crater_pit (12x12 cell footprint, 2.0x of v4 = 3.0x original, lit=True, crimson abyssal chasm)
# Uses vox_scale=5/3 (1/50.4 u -> 0.63 screen px/vox at 1x) on a 756x756x208 grid for exact 15.0u span
# (~1260x630 px sprite) with fast build & bounded RAM while keeping razor-crisp volcanic wall detail!
# ---------------------------------------------------------------------------------------
def build_crater_pit() -> VoxelGrid:
    g = VoxelGrid(756, 756, 208, z_offset=-164, vox_scale=5.0 / 3.0)

    xs = np.arange(g.nx, dtype=np.float32) - g.nx // 2 + 0.5
    ys = np.arange(g.ny, dtype=np.float32) - g.ny // 2 + 0.5
    X2, Y2 = np.meshgrid(xs, ys, indexing="ij")
    R2 = np.hypot(X2, Y2)
    TH = np.arctan2(Y2, X2)

    # Massive jagged irregular crater rim radius (~194..242 vox * 5/3 = 3.85..4.80u -> ~8.5-cell gaping abyss!)
    n_rim = noise2(X2, Y2, 42.0, seed=101)
    n_fine = noise2(X2, Y2, 13.0, seed=102)
    R_pit = (212.0
             + 21.5 * np.sin(TH * 3.0 + 0.6)
             + 16.5 * np.cos(TH * 5.0 - 1.1)
             + 11.5 * np.sin(TH * 9.0 + 0.3)
             + (n_rim - 0.5) * 36.0
             + (n_fine - 0.5) * 13.0)

    # Irregular broken outer scorched crust radius (~318..370 vox * 5/3 = 6.31..7.34u -> full 12x12 footprint!)
    n_out = noise2(X2, Y2, 52.0, seed=103)
    R_outer = np.minimum(
        343.0
        + 19.0 * np.cos(TH * 4.0 + 0.4)
        + 14.5 * np.sin(TH * 7.0 - 0.8)
        + (n_out - 0.5) * 42.0,
        370.0,
    )

    # Polygonal Voronoi mudcrack plates across the upheaved volcanic rim plateau
    edge_d, plate_h, _ = voronoi_cracks_2d(X2, Y2, cell_sz=44.0, seed=107)
    edge_d2, _, _ = voronoi_cracks_2d(X2, Y2, cell_sz=22.0, seed=108)
    # Radial fracture lines emanating from the gaping crater rim
    rad_crack = np.abs(np.sin(TH * 15.0 + n_rim * 3.6)) * R2 * 0.12
    in_crack = (edge_d < 2.6 + 0.75 * n_fine) | ((edge_d2 < 1.45) & (plate_h > 0.55)) | (
        (rad_crack < 2.5) & (R2 > R_pit - 3.5) & (R2 < R_pit + 94.0)
    )

    # Drop outermost broken plates stochastically for organic blend onto continuous scorched crater floor
    outer_zone = R2 > (R_outer - 40.0)
    drop_plate = outer_zone & (plate_h < (R2 - (R_outer - 42.0)) / 42.0)

    # Dramatic upheaved jagged basalt rim lip tapering down to flat cracked plates
    rim_prox = np.clip(1.0 - (R2 - R_pit) / 72.0, 0.0, 1.0)
    plat_top = (6.0
                + 6.2 * plate_h
                + 20.5 * (rim_prox ** 1.65) * (0.65 + 0.72 * n_fine)
                - np.where(outer_zone, 3.0, 0.0))
    plat_top = np.clip(plat_top, 3.0, 38.0)

    # 1) Build cracked scorched crust plateau (z >= 0)
    in_plat = (R2 >= R_pit) & (R2 <= R_outer) & (~drop_plate)
    for k in range(-g.z_offset, -g.z_offset + 41):
        z = float(k + g.z_offset) + 0.5
        crack_cut = in_crack & ((z > 2.2) | (R2 > R_outer - 62.0))
        bevel = (edge_d < 4.4) & (z > plat_top - 2.4)
        mk = in_plat & (z <= plat_top) & (~crack_cut) & (~bevel)
        if not np.any(mk):
            continue
        nz = noise2(X2 + z * 0.7, Y2 - z * 0.5, 9.5, seed=115 + k)
        is_top = z > (plat_top - 2.6)
        is_outer_ash = (R2 > R_outer - 46.0) & is_top & (nz > 0.55)
        is_rim_heat = (R2 < R_pit + 15.0) & (z < 10.5)
        base_col = pick(SCORCH_DEEP, nz) if (z < 2.8) else pick(SCORCH_DARK, nz)
        col = np.where(
            is_outer_ash[..., None],
            pick(SCORCH_ASH, nz),
            np.where(
                is_rim_heat[..., None],
                pick(PIT_CHAR_RED, nz),
                np.where(
                    (is_top & (nz > 0.44))[..., None],
                    pick(SCORCH_MID, np.clip(0.2 + 0.7 * nz + 0.15 * plate_h, 0.0, 0.99)),
                    base_col,
                ),
            ),
        )
        g.occ[:, :, k][mk] = True
        g.rgb[:, :, k][mk] = col[mk]
        g.mat[:, :, k][mk] = MAT_STONE

    # 2) Build plunging multi-tiered terraced jagged blackened cliff walls + blazing crimson abyssal core (z < 0)
    CAM_K = math.sqrt(3.0 / 2.0)  # cos(30)/sin(30)/sqrt(2) = 1.224745
    rib_n = noise2(X2 * 0.85, Y2 * 0.85, 17.0, seed=131)
    vert_ribs = (np.sin(TH * 21.0 + rib_n * 2.6) * 11.0
                 + np.cos(TH * 13.0 - 0.5) * 9.0
                 + np.sin(TH * 7.0 + 1.2) * 6.5)
    diag_back = (-X2 + Y2) * 0.7071
    abyss_floor_z = -132.0 + 34.0 * np.clip((diag_back + 78.0) / 280.0, 0.0, 1.0) + (rib_n - 0.5) * 22.0

    for k in range(0, -g.z_offset + 2):
        z = float(k + g.z_offset) + 0.5
        depth = max(0.0, -z)
        xh = X2 + depth * CAM_K
        yh = Y2 - depth * CAM_K
        rh = np.hypot(xh, yh)
        thh = np.arctan2(yh, xh)
        r_open = (209.0
                  + 21.5 * np.sin(thh * 3.0 + 0.6)
                  + 16.5 * np.cos(thh * 5.0 - 1.1)
                  + 11.5 * np.sin(thh * 9.0 + 0.3))
        vis_ok = rh <= (r_open + 6.0)
        if not np.any(vis_ok):
            continue

        # Dramatic stepped volcanic terraces & craggy jagged basalt cliff shelves descending into the chasm
        terrace_idx = math.floor(depth / 26.0)
        terrace_in = terrace_idx * 11.5 + (depth % 26.0) * 0.14
        strata = np.sin(z * 0.26 + rib_n * 3.8) * 5.2
        r_wall_in = (R_pit - 6.0 - terrace_in + vert_ribs + strata)
        r_wall_out = R_pit + 18.0

        wall_mk = vis_ok & (R2 >= r_wall_in) & (R2 <= r_wall_out)

        fissure_ang = np.abs(np.sin(TH * 11.0 + rib_n * 3.2 + z * 0.025))
        wall_fissure = wall_mk & (z < -38.0) & (fissure_ang < 0.16) & (R2 < r_wall_in + 7.5)
        core_mk = vis_ok & (R2 < r_wall_in + 3.5) & (z <= abyss_floor_z) & (z >= abyss_floor_z - 22.0)

        if np.any(wall_mk):
            nz = noise2(X2 + z * 0.3, Y2 - z * 0.3, 10.0, seed=140 + (k & 31))
            heat = float(np.clip((depth - 28.0) / 92.0, 0.0, 1.0))
            is_ledge = ((depth % 26.0) < 3.4) & (R2 < r_wall_in + 12.0)
            if heat > 0.42:
                wcol = pick(PIT_CHAR_RED, np.clip(heat * 0.72 + nz * 0.38, 0.0, 0.99))
            else:
                wcol = np.where(
                    is_ledge[..., None],
                    pick(SCORCH_MID, nz),
                    np.where((nz > 0.54)[..., None], pick(SCORCH_DARK, nz), pick(SCORCH_DEEP, nz)),
                )
            g.occ[:, :, k][wall_mk] = True
            g.rgb[:, :, k][wall_mk] = wcol[wall_mk]
            g.mat[:, :, k][wall_mk] = MAT_STONE

        em_mk = core_mk | wall_fissure
        if np.any(em_mk):
            nz = noise2(X2 * 1.05 + z * 0.45, Y2 * 1.05 - z * 0.35, 16.5, seed=170 + (k & 31))
            center_hot = np.clip(1.0 - R2 / 182.0, 0.0, 1.0)
            inten = np.clip(center_hot * 0.76 + nz * 0.44 - np.where(wall_fissure, 0.32, 0.0), 0.0, 0.99)
            ecol = np.where(
                (inten > 0.72)[..., None],
                pick(CRIM_HOT, (inten - 0.72) / 0.28),
                np.where((inten > 0.32)[..., None], pick(CRIM_MID, (inten - 0.32) / 0.40), pick(CRIM_DEEP, inten / 0.32)),
            )
            g.occ[:, :, k][em_mk] = True
            g.rgb[:, :, k][em_mk] = ecol[em_mk]
            g.mat[:, :, k][em_mk] = MAT_EMISSIVE_RED

    # 3) Jagged dark volcanic rim teeth & scattered broken charcoal rubble around the massive crater lip
    rng = np.random.RandomState(2026)
    for i in range(40):
        ang = i * (math.tau / 40.0) + rng.uniform(-0.10, 0.10)
        rr = rng.uniform(224.0, 314.0)
        cx, cy = math.cos(ang) * rr, math.sin(ang) * rr
        sz = rng.uniform(7.5, 15.5)
        g.add_rubble_chunk(cx, cy, rng.uniform(6.0, 14.0), sz * 1.25, sz * 0.92, sz * 0.72,
                           pal=SCORCH_MID if i % 3 == 0 else SCORCH_DARK, seed=300 + i)

    # 4) Writhing dark-purple corruption vines radiating from the massive crater lip & dipping over the edge
    vine_angles = [i * (math.tau / 14.0) + 0.14 for i in range(14)]
    for vi, ang in enumerate(vine_angles):
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = -sa, ca
        w1 = rng.uniform(-28.0, 28.0)
        w2 = rng.uniform(-38.0, 38.0)
        pts = [
            (ca * 195.0, sa * 195.0, -8.0),
            (ca * 224.0 + px * 7.0, sa * 224.0 + py * 7.0, 26.0 + rng.uniform(0.0, 7.0)),
            (ca * 264.0 + px * w1, sa * 264.0 + py * w1, 16.5 + rng.uniform(0.0, 6.0)),
            (ca * 308.0 + px * w2, sa * 308.0 + py * w2, 10.5),
            (ca * 346.0 + px * (w2 * 0.7), sa * 346.0 + py * (w2 * 0.7), 4.0),
        ]
        g.add_vine_curve(pts, [3.6, 6.0, 5.0, 3.8, 2.2], seed=400 + vi, thorns=True,
                         thorn_step=20.0, thorn_len=7.6, clamp_z_zero=False)
        if vi % 2 == 0:
            bpts = [
                pts[1],
                (ca * 246.0 - px * (w1 * 0.6), sa * 246.0 - py * (w1 * 0.6), 28.0),
                (ca * 260.0 - px * (w1 * 0.9), sa * 260.0 - py * (w1 * 0.9), 42.0),
            ]
            g.add_vine_curve(bpts, [3.8, 2.8, 1.7], seed=450 + vi, thorns=False, clamp_z_zero=True)

    g.lights = [
        {"pos": (0.0, 0.0, -1.40), "color": (1.0, 0.06, 0.04), "energy_day": 54.0, "energy_glow": 320.0, "radius": 1.35},
        {"pos": (-1.05, 1.05, -0.88), "color": (1.0, 0.10, 0.05), "energy_day": 36.0, "energy_glow": 215.0, "radius": 0.98},
        {"pos": (0.88, -0.70, -0.96), "color": (0.95, 0.05, 0.04), "energy_day": 28.0, "energy_glow": 170.0, "radius": 0.88},
    ]
    return g


# ---------------------------------------------------------------------------------------
# PIECES 2 & 3: scorched_earth_a, scorched_earth_b (2x2 flat cracked scorched ground slabs)
# ---------------------------------------------------------------------------------------
def _build_scorched_earth(seed: int, with_vines: bool = False) -> VoxelGrid:
    g = VoxelGrid(224, 224, 24, z_offset=0)
    xs = np.arange(g.nx, dtype=np.float32) - g.nx // 2 + 0.5
    ys = np.arange(g.ny, dtype=np.float32) - g.ny // 2 + 0.5
    X2, Y2 = np.meshgrid(xs, ys, indexing="ij")
    R2 = np.hypot(X2, Y2)
    TH = np.arctan2(Y2, X2)

    n_shape = noise2(X2, Y2, 24.0, seed=seed)
    n_fine = noise2(X2, Y2, 6.5, seed=seed + 7)
    R_edge = 96.0 + 10.0 * np.sin(TH * 3.0 + seed) + 7.5 * np.cos(TH * 5.0 - seed * 0.7) + (n_shape - 0.5) * 20.0

    edge_d, plate_h, _ = voronoi_cracks_2d(X2, Y2, cell_sz=24.0 if not with_vines else 20.5, seed=seed + 21)
    edge_d2, _, _ = voronoi_cracks_2d(X2, Y2, cell_sz=12.5, seed=seed + 29)
    in_crack = (edge_d < 2.1 + 0.6 * n_fine) | ((edge_d2 < 1.15) & (plate_h > 0.62))

    # Irregular outer silhouette broken along natural Voronoi plate seams (organic onto golden sand!)
    outer_band = R2 > (R_edge - 20.0)
    drop = outer_band & (plate_h < (R2 - (R_edge - 21.0)) / 20.0)
    in_slab = (R2 <= R_edge) & (~drop)

    # Gently undulating flat plate height (4..8 voxels, slightly thinner at outer edges)
    h_top = np.clip(4.2 + 3.4 * plate_h + (n_fine - 0.5) * 1.4 - np.where(outer_band, 1.5, 0.0), 2.5, 8.5)

    for k in range(11):
        z = float(k) + 0.5
        # Inner fissures retain 1.5v deep soot bed; outer fissures split completely open to transparent
        crack_cut = in_crack & ((z > 1.5) | (R2 > R_edge - 28.0))
        bevel = (edge_d < 3.4) & (z > h_top - 1.6)
        mk = in_slab & (z <= h_top) & (~crack_cut) & (~bevel)
        if not np.any(mk):
            continue
        nz = noise2(X2 + z * 0.6, Y2 - z * 0.4, 5.5, seed=seed + 40 + k)
        is_top = z > (h_top - 1.9)
        outer_dust = outer_band & is_top & (nz > 0.54)
        base_col = pick(SCORCH_DEEP, nz) if (z < 1.9) else pick(SCORCH_DARK, nz)
        col = np.where(
            outer_dust[..., None],
            pick(SCORCH_ASH, nz),
            np.where(
                (is_top & (nz > 0.42))[..., None],
                pick(SCORCH_MID, np.clip(0.2 + 0.7 * nz + 0.15 * plate_h, 0.0, 0.99)),
                base_col,
            ),
        )
        g.occ[:, :, k][mk] = True
        g.rgb[:, :, k][mk] = col[mk]
        g.mat[:, :, k][mk] = MAT_STONE

    # Scattered small detached scorched rock shards & ash pebbles around perimeter
    rng = np.random.RandomState(seed * 31 + 9)
    for i in range(12):
        ang = i * (math.tau / 12.0) + rng.uniform(-0.22, 0.22)
        rr = rng.uniform(74.0, 90.0)
        g.add_rubble_chunk(math.cos(ang) * rr, math.sin(ang) * rr, 2.0,
                           rng.uniform(3.2, 6.0), rng.uniform(2.8, 5.2), rng.uniform(1.8, 3.2),
                           pal=SCORCH_MID if i % 2 == 0 else SCORCH_DARK, seed=seed + 80 + i)

    if with_vines:
        # Thin dark-purple corruption tendrils threading out of cracks
        g.add_vine_curve([(-42, -16, 4), (-14, -4, 7), (18, 12, 8), (48, 22, 5), (66, 14, 2)],
                         [2.4, 3.0, 2.6, 2.0, 1.3], seed=seed + 110, thorns=True, thorn_step=18.0, thorn_len=4.5)
        g.add_vine_curve([(-8, 44, 3), (4, 18, 7), (22, -12, 7), (38, -38, 4)],
                         [2.0, 2.6, 2.2, 1.3], seed=seed + 120, thorns=True, thorn_step=20.0, thorn_len=4.2)
    return g


def build_scorched_earth_a() -> VoxelGrid:
    return _build_scorched_earth(seed=201, with_vines=False)


def build_scorched_earth_b() -> VoxelGrid:
    return _build_scorched_earth(seed=257, with_vines=True)


# ---------------------------------------------------------------------------------------
# PIECES 4 & 5: obsidian_fin_cyan_a, obsidian_fin_cyan_b (2x2 leaning ~40 deg + cyan fissures)
# ---------------------------------------------------------------------------------------
def _add_obsidian_fin(g: VoxelGrid, base: tuple[float, float, float], axis: tuple[float, float, float],
                      length: float, rx0: float, ry0: float, seed: int,
                      fissure_locs: list[tuple[float, float, float]]):
    """Sculpt a sharp, angular, stratified volcanic obsidian fin leaning along `axis` with glowing cyan fissures."""
    p0 = np.array(base, dtype=np.float32)
    u = np.array(axis, dtype=np.float32)
    u /= max(float(np.linalg.norm(u)), 1e-6)
    # Build orthonormal cross-section frame (v1 broad blade face, v2 thin edge)
    up = np.array([0.0, 0.0, 1.0], dtype=np.float32)
    v1 = np.cross(u, up)
    if np.linalg.norm(v1) < 1e-4:
        v1 = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    v1 /= float(np.linalg.norm(v1))
    v2 = np.cross(u, v1)

    p1 = p0 + u * length
    pad = max(rx0, ry0) + 8.0
    lo = np.minimum(p0, p1) - pad
    hi = np.maximum(p0, p1) + pad
    i0, i1 = g._ix(lo[0], hi[0])
    j0, j1 = g._iy(lo[1], hi[1])
    k0, k1 = g._iz(max(0.0, lo[2]), hi[2])
    if i0 >= i1 or j0 >= j1 or k0 >= k1:
        return

    X, Y, Z = g.coords(i0, i1, j0, j1, k0, k1)
    dx, dy, dz = X - p0[0], Y - p0[1], Z - p0[2]
    lu = dx * u[0] + dy * u[1] + dz * u[2]
    lv = dx * v1[0] + dy * v1[1] + dz * v1[2]
    lw = dx * v2[0] + dy * v2[1] + dz * v2[2]

    t = lu / max(length, 1.0)
    pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
    nz = noise3(pos, 7.0, seed).reshape(X.shape)
    nz_fine = noise3(pos, 3.2, seed + 11).reshape(X.shape)

    # Tapered broad stratified obsidian rock slab with stepped shale shelves (matches ref_entrance_cyan.jpg!)
    strata_step = np.floor(lu / 11.0)
    strata_off = np.sin(strata_step * 2.1 + seed) * 0.15 + ((lu % 11.0) / 11.0 - 0.5) * 0.16
    t_pos = np.maximum(t, 0.0)
    taper = np.clip(1.0 - (t_pos ** 1.45) * 0.92, 0.06, 1.0)
    rx = rx0 * taper * (1.0 + strata_off + (nz - 0.5) * 0.28)
    ry = ry0 * taper * (1.0 + 0.75 * strata_off + (nz - 0.5) * 0.24)

    # Chunky stratified volcanic rock wedge SDF (broader faceted rock blade, NOT needle-thin icicle)
    av = np.abs(lv) / np.maximum(rx, 1.0)
    aw = np.abs(lw) / np.maximum(ry, 1.0)
    blade_d = 0.50 * (av + aw) + 0.50 * np.hypot(av, aw)

    # Jagged chisel tip cut
    tip_cut = length + (lv * 0.38 + (nz - 0.5) * 16.0)
    in_fin = (lu >= -6.0) & (lu <= tip_cut) & (blade_d <= 1.0) & (Z >= 0.0)
    if not np.any(in_fin):
        return

    # Deep volcanic obsidian-charcoal rock (85%+ dark matte-sheen blackened stone, subtle cool slate ridges!)
    on_ridge = (blade_d > 0.80) & ((av > 0.68) | (aw > 0.68)) & (nz_fine > 0.54)
    in_groove = ((lu % 11.0) < 2.4) | (nz < 0.36)
    col = np.where(
        on_ridge[..., None],
        pick(OBS_EDGE, nz_fine),
        np.where(in_groove[..., None], pick(OBS_DEEP, nz), pick(OBS_MID, nz)),
    )
    mat_arr = np.full(X.shape, MAT_OBSIDIAN, dtype=np.uint8)

    # Compact, sharp glowing cyan/teal crystal fissures recessed inside the dark obsidian cracks!
    cam_dot = (X - (p0[0] + lu * u[0])) * 0.65 - (Y - (p0[1] + lu * u[1])) * 0.65 + (Z - (p0[2] + lu * u[2])) * 0.35
    for fi, (ft, fv_f, fsz) in enumerate(fissure_locs):
        fu = ft * length
        fv = fv_f * rx0 * (1.0 - ft * 0.82)
        du_f = (lu - fu) * 0.72 + (lv - fv) * 0.68
        dv_f = -(lu - fu) * 0.68 + (lv - fv) * 0.72
        fd = np.hypot(du_f / (fsz * 1.15), dv_f / (fsz * 0.42))
        f_mk = in_fin & (fd < 1.0 + (nz_fine - 0.5) * 0.25) & (blade_d > 0.74) & (cam_dot > 0.0)
        if np.any(f_mk):
            core_c = fd < 0.38
            mid_c = fd < 0.75
            ccol = np.where(core_c[..., None], pick(CYAN_CORE, nz_fine),
                            np.where(mid_c[..., None], pick(CYAN_MID, nz_fine), pick(CYAN_DEEP, nz_fine)))
            col = np.where(f_mk[..., None], ccol, col)
            mat_arr = np.where(f_mk, MAT_EMISSIVE_CYAN, mat_arr)

    g.put_slice(i0, i1, j0, j1, k0, k1, in_fin, col, mat_arr)


def build_obsidian_fin_cyan_a() -> VoxelGrid:
    """Leaning ~40 deg toward screen-right/up-right (matches right-side dark obsidian fins in ref_entrance_cyan.jpg)."""
    g = VoxelGrid(210, 210, 196, z_offset=0)
    for i, (cx, cy, rx, ry, rz) in enumerate([
        (-16, -6, 52, 46, 16), (-38, -14, 34, 32, 13), (18, 14, 40, 36, 14),
        (8, -26, 28, 24, 11), (-28, 24, 30, 26, 12),
    ]):
        g.add_rubble_chunk(cx, cy, 4.0, rx, ry, rz, pal=SCORCH_DARK if i % 2 == 0 else OBS_DEEP,
                           mat_id=MAT_STONE, seed=500 + i)

    # Chunkier, broader stratified blackened obsidian rock fins (~40 deg lean) with crisp cyan fissure pockets
    _add_obsidian_fin(
        g, base=(-28, -18, 2), axis=(0.56, 0.44, 0.70), length=196.0, rx0=38.0, ry0=25.0, seed=511,
        fissure_locs=[(0.26, -0.16, 5.4), (0.48, 0.18, 6.2), (0.68, -0.06, 4.4)],
    )
    _add_obsidian_fin(
        g, base=(-46, 14, 2), axis=(0.46, 0.50, 0.73), length=152.0, rx0=31.0, ry0=21.0, seed=522,
        fissure_locs=[(0.38, 0.14, 4.8), (0.64, -0.08, 4.0)],
    )
    _add_obsidian_fin(
        g, base=(8, -30, 2), axis=(0.64, 0.36, 0.68), length=126.0, rx0=26.0, ry0=18.0, seed=533,
        fissure_locs=[(0.36, -0.08, 4.6), (0.62, 0.14, 3.6)],
    )
    _add_obsidian_fin(
        g, base=(-8, 28, 2), axis=(0.52, 0.52, 0.68), length=82.0, rx0=20.0, ry0=14.0, seed=544,
        fissure_locs=[(0.48, 0.0, 3.4)],
    )
    g.add_vine_curve([(-56, -28, 4), (-28, -24, 13), (0, -34, 11), (28, -24, 4)],
                     [3.2, 3.6, 2.8, 1.8], seed=555, thorns=True, thorn_step=16.0, thorn_len=5.0)

    # Subtle localized cyan rim bounce (low energy so the blackened rock stays menacingly black!)
    g.lights = [
        {"pos": (0.28, -0.14, 0.85), "color": (0.08, 1.0, 0.94), "energy_day": 0.0, "energy_glow": 2.8, "radius": 0.12},
        {"pos": (0.44, -0.32, 0.45), "color": (0.08, 1.0, 0.94), "energy_day": 0.0, "energy_glow": 2.2, "radius": 0.12},
    ]
    return g


def build_obsidian_fin_cyan_b() -> VoxelGrid:
    """Leaning ~40 deg toward screen-left/up-left (matches left-side dark obsidian fins in ref_entrance_cyan.jpg)."""
    g = VoxelGrid(210, 210, 188, z_offset=0)
    for i, (cx, cy, rx, ry, rz) in enumerate([
        (16, -6, 50, 44, 16), (34, -18, 32, 28, 12), (-18, 10, 38, 34, 13),
        (-10, -26, 28, 22, 11), (24, 22, 28, 24, 12),
    ]):
        g.add_rubble_chunk(cx, cy, 4.0, rx, ry, rz, pal=SCORCH_DARK if i % 2 == 0 else OBS_DEEP,
                           mat_id=MAT_STONE, seed=600 + i)

    _add_obsidian_fin(
        g, base=(30, 14, 2), axis=(-0.56, -0.44, 0.70), length=184.0, rx0=37.0, ry0=24.0, seed=611,
        fissure_locs=[(0.26, 0.12, 5.4), (0.48, -0.16, 6.0), (0.70, 0.10, 4.2)],
    )
    _add_obsidian_fin(
        g, base=(12, -22, 2), axis=(-0.48, -0.46, 0.75), length=144.0, rx0=30.0, ry0=20.0, seed=622,
        fissure_locs=[(0.34, -0.10, 4.6), (0.62, 0.14, 3.8)],
    )
    _add_obsidian_fin(
        g, base=(40, -10, 2), axis=(-0.62, -0.34, 0.70), length=112.0, rx0=24.0, ry0=17.0, seed=633,
        fissure_locs=[(0.42, 0.05, 4.2)],
    )
    g.add_vine_curve([(52, -26, 4), (24, -28, 12), (-6, -26, 10), (-32, -16, 3)],
                     [3.0, 3.4, 2.5, 1.6], seed=655, thorns=True, thorn_step=16.0, thorn_len=5.0)

    g.lights = [
        {"pos": (-0.12, -0.24, 0.80), "color": (0.08, 1.0, 0.94), "energy_day": 0.0, "energy_glow": 2.8, "radius": 0.12},
        {"pos": (0.12, -0.36, 0.44), "color": (0.08, 1.0, 0.94), "energy_day": 0.0, "energy_glow": 2.2, "radius": 0.12},
    ]
    return g


# ---------------------------------------------------------------------------------------
# PIECES 6, 7, 8: purple_vines_a, purple_vines_b, purple_vines_c (gnarled thorny vines)
# ---------------------------------------------------------------------------------------
def build_purple_vines_a() -> VoxelGrid:
    """2x1 sprawling gnarled dark-purple/magenta-violet vine roots creeping along +X & curling up."""
    g = VoxelGrid(192, 116, 72, z_offset=0)
    # Main thick undulating trunk across X
    g.add_vine_curve(
        [(-84, -6, 3), (-52, 8, 12), (-18, -10, 7), (16, 12, 15), (48, -4, 8), (82, 6, 3)],
        [3.4, 5.2, 4.8, 4.4, 3.4, 1.8], seed=701, thorns=True, thorn_step=12.0, thorn_len=6.5,
    )
    # Second braided root weaving over & under
    g.add_vine_curve(
        [(-74, 18, 3), (-38, -4, 15), (-4, 16, 9), (32, -14, 14), (66, 14, 5), (84, 24, 2)],
        [2.6, 4.0, 3.8, 3.4, 2.5, 1.5], seed=702, thorns=True, thorn_step=13.0, thorn_len=6.0,
    )
    # Dramatic upward-curling thorny tentacle-shoot near center-left
    g.add_vine_curve(
        [(-26, 2, 9), (-16, 12, 26), (-22, 18, 44), (-10, 12, 56), (4, 6, 50)],
        [3.8, 3.2, 2.6, 2.0, 1.4], seed=703, thorns=True, thorn_step=10.0, thorn_len=5.8,
    )
    # Secondary curling shoot on right
    g.add_vine_curve(
        [(24, 4, 11), (36, -8, 26), (46, -14, 39), (38, -22, 46)],
        [3.2, 2.6, 2.0, 1.3], seed=704, thorns=True, thorn_step=11.0, thorn_len=5.2,
    )
    # Splayed ground rootlets
    g.add_vine_curve([(-42, 6, 7), (-50, -24, 5), (-62, -38, 2)], [2.8, 2.1, 1.3], seed=705, thorns=False)
    g.add_vine_curve([(8, 8, 8), (18, 32, 6), (30, 44, 2)], [2.6, 2.0, 1.2], seed=706, thorns=False)
    g.add_vine_curve([(44, -4, 6), (56, -28, 4), (68, -40, 2)], [2.4, 1.8, 1.2], seed=707, thorns=False)
    return g


def build_purple_vines_b() -> VoxelGrid:
    """2x1 sprawling gnarled dark-purple/magenta-violet vine roots creeping along +Y & curling up."""
    g = VoxelGrid(116, 192, 68, z_offset=0)
    # Main writhing vine along Y
    g.add_vine_curve(
        [(8, -82, 3), (-10, -48, 13), (12, -14, 8), (-12, 20, 14), (10, 52, 8), (-4, 82, 3)],
        [3.2, 5.0, 4.6, 4.3, 3.3, 1.8], seed=721, thorns=True, thorn_step=12.0, thorn_len=6.4,
    )
    # Cross-braided companion vine
    g.add_vine_curve(
        [(-18, -72, 3), (6, -34, 15), (-14, 4, 9), (16, 36, 13), (-14, 68, 5)],
        [2.5, 3.8, 3.6, 3.1, 1.7], seed=722, thorns=True, thorn_step=13.0, thorn_len=5.8,
    )
    # Upward-curling claw tendril
    g.add_vine_curve(
        [(4, -18, 9), (16, -8, 25), (12, 6, 42), (0, 14, 53), (-12, 8, 46)],
        [3.6, 3.0, 2.4, 1.9, 1.3], seed=723, thorns=True, thorn_step=10.5, thorn_len=5.5,
    )
    # Secondary curling shoot
    g.add_vine_curve(
        [(-8, 26, 10), (-22, 34, 24), (-26, 44, 37), (-18, 52, 42)],
        [3.0, 2.4, 1.9, 1.3], seed=724, thorns=True, thorn_step=11.0, thorn_len=5.0,
    )
    # Ground tendrils branching outward
    g.add_vine_curve([(-8, -42, 7), (-30, -52, 4), (-44, -60, 2)], [2.6, 2.0, 1.2], seed=725, thorns=False)
    g.add_vine_curve([(10, -6, 7), (34, -16, 5), (46, -26, 2)], [2.5, 1.9, 1.2], seed=726, thorns=False)
    g.add_vine_curve([(-6, 44, 6), (26, 58, 4), (40, 68, 2)], [2.3, 1.8, 1.2], seed=727, thorns=False)
    return g


def build_purple_vines_c() -> VoxelGrid:
    """1x1 compact writhing thorny dark-purple vine coil rearing upward."""
    g = VoxelGrid(108, 108, 74, z_offset=0)
    # Tangled basal knot
    g.add_vine_curve(
        [(-42, -16, 3), (-16, -24, 11), (14, -18, 13), (30, 6, 9), (16, 28, 11), (-16, 26, 9), (-36, 10, 3)],
        [2.6, 4.4, 4.8, 4.4, 4.0, 3.4, 2.0], seed=741, thorns=True, thorn_step=11.0, thorn_len=5.8,
    )
    # 3 rearing spiral thorny tendrils
    g.add_vine_curve(
        [(-8, -8, 10), (-16, 4, 28), (-4, 16, 46), (12, 8, 60), (4, -6, 65)],
        [4.2, 3.5, 2.8, 2.1, 1.4], seed=742, thorns=True, thorn_step=9.5, thorn_len=6.0,
    )
    g.add_vine_curve(
        [(12, -10, 10), (24, -18, 26), (28, -4, 42), (18, 12, 50)],
        [3.6, 2.9, 2.2, 1.4], seed=743, thorns=True, thorn_step=10.0, thorn_len=5.4,
    )
    g.add_vine_curve(
        [(-14, 12, 9), (-28, 22, 24), (-32, 8, 38), (-24, -8, 44)],
        [3.4, 2.7, 2.0, 1.3], seed=744, thorns=True, thorn_step=10.5, thorn_len=5.0,
    )
    # Small radiating floor tendrils
    for ai, ang in enumerate([0.4, 1.8, 3.2, 4.9]):
        ca, sa = math.cos(ang), math.sin(ang)
        g.add_vine_curve([(ca * 16, sa * 16, 6), (ca * 32, sa * 32, 4), (ca * 46, sa * 46, 2)],
                         [2.6, 1.9, 1.2], seed=750 + ai, thorns=False)
    return g


# ---------------------------------------------------------------------------------------
# PIECES 9 & 10: sandstone_balustrade_x, sandstone_balustrade_y (2x1 carved temple railings)
# ---------------------------------------------------------------------------------------
def _build_balustrade(along_y: bool, seed: int) -> VoxelGrid:
    """Weathered carved golden-sandstone low temple balustrade matching ref_interior.jpg."""
    # Build canonically along X (length 168v = 2.0u, thickness 34v, height 68v), then transpose if along_y
    nx, ny, nz = (72, 188, 76) if along_y else (188, 72, 76)
    g = VoxelGrid(nx, ny, nz, z_offset=0)

    def box_oriented(u0, u1, v0, v1, z0, z1, **kw):
        if along_y:
            g.fill_sandstone(v0, v1, u0, u1, z0, z1, **kw)
        else:
            g.fill_sandstone(u0, u1, v0, v1, z0, z1, **kw)

    def carve_oriented(u0, u1, v0, v1, z0, z1):
        if along_y:
            g.carve_box(v0, v1, u0, u1, z0, z1)
        else:
            g.carve_box(u0, u1, v0, v1, z0, z1)

    # 1) Stepped weathered plinth base (u in [-84, 84], v in [-17, 17], z in [0, 14])
    box_oriented(-84, 84, -17, 17, 0, 9, seed=seed + 1, pal=SAND_DARK, course_h=9, block_w=28, erode=0.22)
    box_oriented(-82, 82, -14, 14, 9, 15, seed=seed + 2, pal=SAND_MID, course_h=6, block_w=26, erode=0.22)

    # 2) Twin square carved end newel piers (u in [-84,-56] and [56,84], height up to z = 68)
    for su in (-1, 1):
        u0, u1 = (56, 84) if su > 0 else (-84, -56)
        box_oriented(u0, u1, -15, 15, 14, 56, seed=seed + 10 + su, pal=SAND_MID, course_h=14, block_w=16, erode=0.22)
        # Subtle recessed vertical side panel on pier
        carve_oriented(u0 + 6, u1 - 6, -16, -12, 22, 48)
        carve_oriented(u0 + 6, u1 - 6, 12, 16, 22, 48)
        # Projecting stepped pier capstone
        box_oriented(u0 - 3, u1 + 3, -18, 18, 56, 62, seed=seed + 14 + su, pal=SAND_LIGHT, ashlar=False, erode=0.24)
        box_oriented(u0 + 3, u1 - 3, -12, 12, 62, 68, seed=seed + 16 + su, pal=SAND_LIGHT, ashlar=False, erode=0.28)

    # 3) Heavy molded top handrail coping beam (z = 48..57)
    box_oriented(-58, 58, -14, 14, 48, 54, seed=seed + 20, pal=SAND_MID, course_h=6, block_w=28, erode=0.26)
    box_oriented(-58, 58, -16, 16, 54, 59, seed=seed + 21, pal=SAND_LIGHT, course_h=5, block_w=28, erode=0.30)

    # 4) 5 sculpted waisted/turned sandstone balusters between the piers (open gaps between!)
    bal_u = [-42, -21, 0, 21, 42]
    for bi, bu in enumerate(bal_u):
        # Base foot of baluster
        box_oriented(bu - 6, bu + 6, -7, 7, 15, 21, seed=seed + 30 + bi, pal=SAND_DARK, ashlar=False, erode=0.18)
        # Lower swollen belly
        box_oriented(bu - 7, bu + 7, -8, 8, 21, 30, seed=seed + 40 + bi, pal=SAND_MID, ashlar=False, erode=0.18)
        # Narrow waist neck
        box_oriented(bu - 5, bu + 5, -5, 5, 30, 41, seed=seed + 50 + bi, pal=SAND_LIGHT, ashlar=False, erode=0.15)
        # Upper collar under rail
        box_oriented(bu - 6, bu + 6, -7, 7, 41, 48, seed=seed + 60 + bi, pal=SAND_MID, ashlar=False, erode=0.18)

    # Weathering notch on handrail (different spot per axis)
    notch_u = 11 if not along_y else -16
    carve_oriented(notch_u - 5, notch_u + 5, -17, 17, 55, 61)

    # Subtle creeping dark-purple vine clinging to one end pier
    if not along_y:
        pts = [(-86, -20, 3), (-74, -18, 18), (-66, -16, 38), (-56, -15, 56), (-36, -14, 59)]
    else:
        pts = [(20, 84, 3), (18, 70, 19), (16, 58, 40), (14, 48, 58), (12, 28, 57)]
    g.add_vine_curve(pts, [2.8, 2.6, 2.2, 1.9, 1.3], seed=seed + 80, thorns=True, thorn_step=16.0, thorn_len=4.2)
    return g


def build_sandstone_balustrade_x() -> VoxelGrid:
    return _build_balustrade(along_y=False, seed=900)


def build_sandstone_balustrade_y() -> VoxelGrid:
    return _build_balustrade(along_y=True, seed=960)


# ---------------------------------------------------------------------------------------
# PIECES 12 & 13: cavern_pillar_a (intact tall column), cavern_pillar_b (broken + fallen drum + vines)
# ---------------------------------------------------------------------------------------
def _add_fluted_drum(g: VoxelGrid, cx, cy, z0, z1, r0, r1, seed=1, fracture_plane=None):
    """Build a vertical fluted sandstone temple column shaft section."""
    rmax = max(r0, r1) + 3.0
    i0, i1 = g._ix(cx - rmax, cx + rmax)
    j0, j1 = g._iy(cy - rmax, cy + rmax)
    k0, k1 = g._iz(z0, z1)
    if i0 >= i1 or j0 >= j1 or k0 >= k1:
        return
    X, Y, Z = g.coords(i0, i1, j0, j1, k0, k1)
    pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
    grain = noise3(pos, 4.5, seed).reshape(X.shape)
    macro = noise3(pos, 16.0, seed + 5).reshape(X.shape)

    dx, dy = X - cx, Y - cy
    rr = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    t = np.clip((Z - z0) / max(z1 - z0, 1.0), 0.0, 1.0)
    rad = (r0 + (r1 - r0) * t) - 1.65 * np.maximum(0.0, np.cos(ang * 12.0))
    # Horizontal ashlar drum joint grooves every 30 voxels
    seam = ((Z - z0) % 30.0) < 1.5
    rad = np.where(seam, rad - 1.2, rad)
    mask = (rr <= rad) & (Z >= z0) & (Z <= z1)
    if fracture_plane is not None:
        # fracture_plane = (z_base, slope_x, slope_y, jag_amp)
        zb, sx_p, sy_p, ja = fracture_plane
        nz_f = noise3(pos, 7.5, seed + 33).reshape(X.shape)
        z_cut = zb + dx * sx_p + dy * sy_p + (nz_f - 0.5) * ja
        mask &= (Z <= z_cut)
    if not np.any(mask):
        return
    val = np.clip(0.30 + 0.42 * grain + 0.28 * macro, 0.0, 0.99)
    col = pick(SAND_MID, val)
    # Darken drum seams & flute hollows slightly for sculptural relief
    in_flute = (np.cos(ang * 12.0) > 0.35) & (rr > rad - 2.2)
    col = np.where(seam[..., None], pick(SAND_MORTAR, grain),
                   np.where(in_flute[..., None], col * 0.86, col))
    g.put_slice(i0, i1, j0, j1, k0, k1, mask, col, MAT_STONE)


def build_cavern_pillar_a() -> VoxelGrid:
    """1x1 intact tall weathered carved golden-sandstone temple-cavern column (~2.68u tall)."""
    g = VoxelGrid(104, 104, 236, z_offset=0)
    # Stepped square sandstone pedestal plinth (z = 0..26)
    g.fill_sandstone(-37, 37, -37, 37, 0, 14, seed=1001, pal=SAND_DARK, course_h=14, block_w=24, erode=0.24)
    g.fill_sandstone(-32, 32, -32, 32, 14, 26, seed=1002, pal=SAND_MID, course_h=12, block_w=22, erode=0.22)
    # Molded torus base rings (z = 26..38)
    _add_fluted_drum(g, 0.0, 0.0, 26, 33, 29.0, 29.0, seed=1003)
    _add_fluted_drum(g, 0.0, 0.0, 33, 39, 26.5, 25.5, seed=1004)
    # Tall fluted column shaft (z = 39..190)
    _add_fluted_drum(g, 0.0, 0.0, 39, 190, 24.5, 21.5, seed=1005)
    # Carved necking collar ring
    _add_fluted_drum(g, 0.0, 0.0, 186, 194, 24.5, 25.5, seed=1006)
    # Flared carved temple capital (echinus + heavy square abacus, z = 194..226)
    _add_fluted_drum(g, 0.0, 0.0, 194, 206, 24.0, 31.0, seed=1007)
    g.fill_sandstone(-33, 33, -33, 33, 206, 216, seed=1008, pal=SAND_MID, course_h=10, block_w=22, erode=0.26)
    g.fill_sandstone(-37, 37, -37, 37, 216, 226, seed=1009, pal=SAND_LIGHT, course_h=10, block_w=24, erode=0.30)

    # Dark-purple corruption vine spiraling around plinth and lower shaft
    g.add_vine_curve(
        [(-40, -24, 3), (-26, -28, 18), (6, -28, 40), (26, -12, 66), (24, 16, 94), (2, 26, 118), (-18, 16, 134)],
        [3.4, 3.6, 3.2, 2.8, 2.5, 2.1, 1.4], seed=1015, thorns=True, thorn_step=16.0, thorn_len=4.8,
    )
    return g


def build_cavern_pillar_b() -> VoxelGrid:
    """2x1 broken half-ruined sandstone temple column + fallen fluted drum & tangled purple vines."""
    g = VoxelGrid(192, 108, 136, z_offset=0)
    cx = -36.0
    # Standing broken column plinth & fractured lower shaft (z = 0..118)
    g.fill_sandstone(cx - 36, cx + 36, -36, 36, 0, 14, seed=1051, pal=SAND_DARK, course_h=14, block_w=24, erode=0.26)
    g.fill_sandstone(cx - 31, cx + 31, -31, 31, 14, 25, seed=1052, pal=SAND_MID, course_h=11, block_w=22, erode=0.24)
    _add_fluted_drum(g, cx, 0.0, 25, 34, 28.0, 26.0, seed=1053)
    _add_fluted_drum(g, cx, 0.0, 34, 122, 24.5, 22.5, seed=1054, fracture_plane=(98.0, -0.58, 0.30, 18.0))

    # Fallen fluted column drum lying on its side at (+34, -4) angled slightly toward camera!
    # Drum axis u = (0.94, -0.32, 0.12)
    p0 = np.array([6.0, 4.0, 21.0], dtype=np.float32)
    u = np.array([0.93, -0.34, 0.11], dtype=np.float32)
    u /= float(np.linalg.norm(u))
    v1 = np.cross(u, np.array([0.0, 0.0, 1.0], dtype=np.float32))
    v1 /= float(np.linalg.norm(v1))
    v2 = np.cross(u, v1)
    drum_len = 66.0
    i0, i1 = g._ix(-4, 88)
    j0, j1 = g._iy(-44, 34)
    k0, k1 = g._iz(0, 52)
    X, Y, Z = g.coords(i0, i1, j0, j1, k0, k1)
    dx, dy, dz = X - p0[0], Y - p0[1], Z - p0[2]
    lu = dx * u[0] + dy * u[1] + dz * u[2]
    lv = dx * v1[0] + dy * v1[1] + dz * v1[2]
    lw = dx * v2[0] + dy * v2[1] + dz * v2[2]
    rr = np.hypot(lv, lw)
    ang = np.arctan2(lw, lv)
    pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
    grain = noise3(pos, 4.5, 1060).reshape(X.shape)
    nz_end = noise3(pos, 7.0, 1061).reshape(X.shape)
    rad = 22.0 - 1.5 * np.maximum(0.0, np.cos(ang * 12.0))
    seam = np.abs(lu - 34.0) < 1.3
    rad = np.where(seam, rad - 1.2, rad)
    # Jagged snapped ends of the fallen drum
    in_drum = (lu >= (nz_end - 0.5) * 10.0) & (lu <= drum_len + (nz_end - 0.5) * 12.0) & (rr <= rad) & (Z >= 0.0)
    if np.any(in_drum):
        dcol = pick(SAND_MID, np.clip(0.30 + 0.60 * grain, 0.0, 0.99))
        dcol = np.where(seam[..., None], pick(SAND_MORTAR, grain), dcol)
        g.put_slice(i0, i1, j0, j1, k0, k1, in_drum, dcol, MAT_STONE)

    # Broken sandstone rubble chunks around base & fallen drum
    for ri, (rx, ry, sz) in enumerate([
        (-68, -28, 7.0), (-6, -32, 8.5), (14, 24, 7.5), (72, -14, 9.0),
        (56, 18, 6.5), (36, -34, 6.0), (-12, 32, 5.5),
    ]):
        g.add_rubble_chunk(rx, ry, sz * 0.5, sz * 1.25, sz * 0.95, sz * 0.72,
                           pal=SAND_MID if ri % 2 == 0 else SAND_DARK, seed=1070 + ri)

    # Tangled dark-purple corruption vines bursting from fractured stump & twining over fallen drum!
    g.add_vine_curve(
        [(-72, -20, 4), (-52, -26, 28), (-28, -24, 58), (-24, -8, 90), (-34, 12, 108), (-18, 16, 122)],
        [4.0, 3.8, 3.5, 3.2, 2.8, 1.7], seed=1080, thorns=True, thorn_step=13.0, thorn_len=5.8,
    )
    g.add_vine_curve(
        [(-26, -18, 64), (-8, -12, 42), (16, -6, 44), (44, -14, 46), (68, -26, 22), (82, -22, 4)],
        [3.4, 3.2, 3.0, 2.8, 2.4, 1.6], seed=1081, thorns=True, thorn_step=14.0, thorn_len=5.5,
    )
    g.add_vine_curve(
        [(24, 18, 4), (36, 4, 24), (48, -10, 44), (40, -24, 54)],
        [3.0, 2.8, 2.3, 1.5], seed=1082, thorns=True, thorn_step=12.0, thorn_len=5.0,
    )
    return g


# ---------------------------------------------------------------------------------------
# Registry: exact 12-piece contract (3 lit glow pieces)
# name -> (builder, (frame_w, frame_h), base_from_bottom, meta)
# ---------------------------------------------------------------------------------------
PIECES = {
    "crater_pit": (
        build_crater_pit, (1600, 1020), 480,
        {"kind": "cell", "cells": [12, 12], "lit": True, "shadow": False},
    ),
    "scorched_earth_a": (
        build_scorched_earth_a, (360, 220), 104,
        {"kind": "cell", "cells": [2, 2], "shadow": False},
    ),
    "scorched_earth_b": (
        build_scorched_earth_b, (360, 220), 104,
        {"kind": "cell", "cells": [2, 2], "shadow": False},
    ),
    "obsidian_fin_cyan_a": (
        build_obsidian_fin_cyan_a, (400, 360), 116,
        {"kind": "cell", "cells": [2, 2], "lit": True, "shadow": True},
    ),
    "obsidian_fin_cyan_b": (
        build_obsidian_fin_cyan_b, (400, 350), 116,
        {"kind": "cell", "cells": [2, 2], "lit": True, "shadow": True},
    ),
    "purple_vines_a": (
        build_purple_vines_a, (300, 220), 86,
        {"kind": "cell", "cells": [2, 1], "shadow": True},
    ),
    "purple_vines_b": (
        build_purple_vines_b, (300, 220), 86,
        {"kind": "cell", "cells": [2, 1], "shadow": True},
    ),
    "purple_vines_c": (
        build_purple_vines_c, (220, 190), 68,
        {"kind": "cell", "cells": [1, 1], "shadow": True},
    ),
    "sandstone_balustrade_x": (
        build_sandstone_balustrade_x, (290, 230), 86,
        {"kind": "cell", "cells": [2, 1], "shadow": True},
    ),
    "sandstone_balustrade_y": (
        build_sandstone_balustrade_y, (290, 230), 86,
        {"kind": "cell", "cells": [2, 1], "shadow": True},
    ),
    "cavern_pillar_a": (
        build_cavern_pillar_a, (230, 360), 76,
        {"kind": "cell", "cells": [1, 1], "shadow": True},
    ),
    "cavern_pillar_b": (
        build_cavern_pillar_b, (310, 260), 88,
        {"kind": "cell", "cells": [2, 1], "shadow": True},
    ),
}


# ---------------------------------------------------------------------------------------
# Fast culled-quad Blender mesh builder & Cycles day + additive glow renderer
# ---------------------------------------------------------------------------------------
_FACE_DEFS = [
    (( 1,  0,  0), (( 0.5, -0.5, -0.5), ( 0.5,  0.5, -0.5), ( 0.5,  0.5,  0.5), ( 0.5, -0.5,  0.5))),
    ((-1,  0,  0), ((-0.5, -0.5, -0.5), (-0.5, -0.5,  0.5), (-0.5,  0.5,  0.5), (-0.5,  0.5, -0.5))),
    (( 0,  1,  0), ((-0.5,  0.5, -0.5), (-0.5,  0.5,  0.5), ( 0.5,  0.5,  0.5), ( 0.5,  0.5, -0.5))),
    (( 0, -1,  0), ((-0.5, -0.5, -0.5), ( 0.5, -0.5, -0.5), ( 0.5, -0.5,  0.5), (-0.5, -0.5,  0.5))),
    (( 0,  0,  1), ((-0.5, -0.5,  0.5), ( 0.5, -0.5,  0.5), ( 0.5,  0.5,  0.5), (-0.5,  0.5,  0.5))),
    (( 0,  0, -1), ((-0.5, -0.5, -0.5), (-0.5,  0.5, -0.5), ( 0.5,  0.5, -0.5), ( 0.5, -0.5, -0.5))),
]

_MAT_SPECS = {
    MAT_STONE:         {"name": "CO_Stone",        "roughness": 0.86, "specular": 0.22, "em_day": 0.0, "em_glow": 0.0},
    MAT_OBSIDIAN:      {"name": "CO_Obsidian",     "roughness": 0.58, "specular": 0.30, "em_day": 0.0, "em_glow": 0.0},
    MAT_VINE:          {"name": "CO_Vine",         "roughness": 0.68, "specular": 0.26, "em_day": 0.0, "em_glow": 0.0},
    MAT_EMISSIVE_RED:  {"name": "CO_EmissiveRed",  "roughness": 0.25, "specular": 0.20, "em_day": 1.8, "em_glow": 4.4},
    MAT_EMISSIVE_CYAN: {"name": "CO_EmissiveCyan", "roughness": 0.18, "specular": 0.40, "em_day": 2.0, "em_glow": 4.8},
}


def _make_material(spec: dict, mode: str = "day"):
    import bpy

    mat = bpy.data.materials.new(f"{spec['name']}_{mode}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    attr_n = nt.nodes.new("ShaderNodeAttribute")
    attr_n.attribute_name = "Col"
    nt.links.new(attr_n.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = spec["roughness"]
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec["specular"]
    em = spec["em_day"] if mode == "day" else spec["em_glow"]
    if em > 0.0:
        if "Emission Color" in bsdf.inputs:
            nt.links.new(attr_n.outputs["Color"], bsdf.inputs["Emission Color"])
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = em
    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
    return mat


def _build_meshes(grid: VoxelGrid):
    """Build culled-quad Blender meshes grouped by material ID at VOX_SIZE * grid.vox_scale."""
    import bpy

    occ = grid.occ
    rgb = grid.rgb
    mats = grid.mat
    nx, ny, nz = occ.shape
    vs32 = np.float32(VOX_SIZE * getattr(grid, "vox_scale", 1.0))
    ox = np.float32(-nx // 2 + 0.5)
    oy = np.float32(-ny // 2 + 0.5)
    oz = np.float32(grid.z_offset + 0.5)

    pad = np.pad(occ, 1, mode="constant", constant_values=False)
    objs = []
    mat_pairs = {}
    total_quads = 0

    for mat_id, spec in _MAT_SPECS.items():
        mat_mask = occ & (mats == mat_id)
        if not np.any(mat_mask):
            continue
        verts_list = []
        cols_list = []
        n_quads = 0
        for (dx, dy, dz), corners in _FACE_DEFS:
            nbr = pad[1 + dx:nx + 1 + dx, 1 + dy:ny + 1 + dy, 1 + dz:nz + 1 + dz]
            vis = mat_mask & (~nbr)
            if not np.any(vis):
                continue
            ii, jj, kk = np.where(vis)
            m = len(ii)
            cx = (ii.astype(np.float32) + ox) * vs32
            cy = (jj.astype(np.float32) + oy) * vs32
            cz = (kk.astype(np.float32) + oz) * vs32
            centers = np.stack([cx, cy, cz], axis=1)
            c_arr = np.array(corners, dtype=np.float32) * vs32
            verts_list.append((centers[:, None, :] + c_arr[None, :, :]).reshape(-1, 3))
            col_rgb = rgb[ii, jj, kk].astype(np.float32)
            rgba = np.concatenate([col_rgb, np.ones((m, 1), dtype=np.float32)], axis=1)
            cols_list.append(np.repeat(rgba[:, None, :], 4, axis=1).reshape(-1, 4))
            n_quads += m
        if n_quads == 0:
            continue

        all_verts = np.ascontiguousarray(np.concatenate(verts_list, axis=0), dtype=np.float32)
        all_cols = np.ascontiguousarray(np.concatenate(cols_list, axis=0), dtype=np.float32)
        total_quads += n_quads

        mesh = bpy.data.meshes.new(spec["name"] + "_Mesh")
        mesh.vertices.add(len(all_verts))
        mesh.vertices.foreach_set("co", all_verts.ravel())
        n_loops = n_quads * 4
        mesh.loops.add(n_loops)
        mesh.loops.foreach_set("vertex_index", np.arange(n_loops, dtype=np.int32))
        mesh.polygons.add(n_quads)
        mesh.polygons.foreach_set("loop_start", np.arange(0, n_loops, 4, dtype=np.int32))
        mesh.polygons.foreach_set("loop_total", np.full(n_quads, 4, dtype=np.int32))
        mesh.update()

        ca = mesh.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
        ca.data.foreach_set("color", all_cols.ravel())

        m_day = _make_material(spec, "day")
        m_glow = _make_material(spec, "glow")
        mesh.materials.append(m_day)

        obj = bpy.data.objects.new(spec["name"], mesh)
        bpy.context.scene.collection.objects.link(obj)
        objs.append((obj, mat_id))
        mat_pairs[mat_id] = (m_day, m_glow)

    return objs, mat_pairs, total_quads


def _gauss_blur_2d(img: np.ndarray, sigma: float) -> np.ndarray:
    """Fast separable 2D Gaussian blur for (H, W, C) float32 array in pure NumPy."""
    if sigma <= 0.1:
        return img
    rad = max(1, int(math.ceil(sigma * 3.0)))
    x = np.arange(-rad, rad + 1, dtype=np.float32)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    k /= k.sum()
    # Pad & convolve along X then Y
    p_x = np.pad(img, ((0, 0), (rad, rad), (0, 0)), mode="constant")
    tmp = np.zeros_like(img)
    for i, w in enumerate(k):
        tmp += w * p_x[:, i:i + img.shape[1], :]
    p_y = np.pad(tmp, ((rad, rad), (0, 0), (0, 0)), mode="constant")
    out = np.zeros_like(img)
    for i, w in enumerate(k):
        out += w * p_y[i:i + img.shape[0], :, :]
    return out


def _srgb_to_lin(c: np.ndarray) -> np.ndarray:
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def _lin_to_srgb(l: np.ndarray) -> np.ndarray:
    l = np.clip(l, 0.0, None)
    return np.where(l <= 0.0031308, l * 12.92, 1.055 * np.power(l, 1.0 / 2.4) - 0.055).astype(np.float32)


def _encode_additive_glow(glow_raw: np.ndarray, bloom_gain: float = 0.65) -> np.ndarray:
    """Convert raw Cycles glow-pass RGBA into kit3 additive glow sprite (encoding: dst += rgb * a)
    with a crisp + soft multi-radius bloom halo."""
    # Premultiply raw sRGB -> linear
    lin_rgb = _srgb_to_lin(glow_raw[..., :3]) * glow_raw[..., 3:4]
    # Add subtle tight + wide bloom halo around intense emissive cores
    b_tight = _gauss_blur_2d(lin_rgb, sigma=2.8)
    b_wide = _gauss_blur_2d(lin_rgb, sigma=10.0)
    lin_total = lin_rgb * 0.92 + b_tight * (0.55 * bloom_gain) + b_wide * (0.38 * bloom_gain)
    g_srgb = np.clip(_lin_to_srgb(lin_total), 0.0, 1.0)

    # Fade smoothly within 4 px of frame border so bloom never clips harshly
    h, w = g_srgb.shape[:2]
    fy = np.minimum(np.arange(h, dtype=np.float32), np.arange(h - 1, -1, -1, dtype=np.float32))
    fx = np.minimum(np.arange(w, dtype=np.float32), np.arange(w - 1, -1, -1, dtype=np.float32))
    border_fade = np.clip(np.minimum(fy[:, None], fx[None, :]) / 6.0, 0.0, 1.0)
    g_srgb *= border_fade[..., None]

    # Kit v3 additive encoding: dst += rgb * a (maximize color precision by setting a = max channel)
    a = g_srgb.max(axis=-1)
    a = np.where(a < 3.0 / 255.0, 0.0, a)
    rgb = g_srgb / np.maximum(a[..., None], 1e-6)
    return np.concatenate([np.clip(rgb, 0.0, 1.0), np.clip(a, 0.0, 1.0)[..., None]], axis=-1).astype(np.float32)


def _render_piece(grid: VoxelGrid, frame: tuple[int, int], base: int, lit: bool,
                  tmp_day: str, tmp_glow: str, samples: int, ss: int):
    import bpy
    import common as C

    scene = C.reset()
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.render.film_transparent = True
    C.camera(frame[0], frame[1], base_from_bottom=base, ss=ss)
    C.lights()

    grid.despeckle()
    objs, mat_pairs, quads = _build_meshes(grid)

    # Add optional local Cycles point lights (crater abyssal fire, portal glow, cyan crystal spill)
    lamp_objs = []
    for li, ld in enumerate(grid.lights):
        ldata = bpy.data.lights.new(f"CO_Lamp_{li}", "POINT")
        ldata.color = ld["color"]
        ldata.energy = ld.get("energy_day", 0.0)
        ldata.shadow_soft_size = ld.get("radius", 0.25)
        lobj = bpy.data.objects.new(f"CO_Lamp_{li}", ldata)
        lobj.location = ld["pos"]
        lobj.hide_render = (ldata.energy <= 0.0)
        scene.collection.objects.link(lobj)
        lamp_objs.append((lobj, ld))

    # 1) Day pass
    C.render(tmp_day)
    day_img = C.load_rgba(tmp_day)
    if ss > 1:
        day_img = C.downsample(day_img, ss)

    # 2) Glow pass (for lit pieces only — exact same camera, resolution & geometry!)
    glow_img = None
    if lit:
        # Turn off sun, fill, and sky background
        for ob in list(scene.collection.objects):
            if ob.type == "LIGHT" and ob.name in ("Sun", "Fill"):
                ob.data.energy = 0.0
                ob.hide_render = True
        bg = scene.world.node_tree.nodes["Background"]
        bg.inputs["Strength"].default_value = 0.0
        # Switch materials to glow mode & enable glow lamps
        for ob, mid in objs:
            ob.data.materials[0] = mat_pairs[mid][1]
        for lobj, ld in lamp_objs:
            eg = ld.get("energy_glow", 0.0)
            lobj.data.energy = eg
            lobj.hide_render = (eg <= 0.0)
        # Render glow pass at ss=1 (fast, denoised, then softly bloomed) at final resolution
        C.camera(frame[0], frame[1], base_from_bottom=base, ss=1)
        scene.cycles.samples = max(16, samples)
        C.render(tmp_glow)
        raw_glow = C.load_rgba(tmp_glow)
        glow_img = _encode_additive_glow(raw_glow, bloom_gain=0.72)

    return day_img, glow_img, quads


# ---------------------------------------------------------------------------------------
# Synchronized Kit v3 shelf packing (base + glow sheets share IDENTICAL dimensions & rects!)
# ---------------------------------------------------------------------------------------
def _pack_sheets(rendered: list[tuple[str, np.ndarray, np.ndarray | None, int, dict]], out_dir: str):
    import common as C

    crops = []
    for name, day_img, glow_img, base, meta in rendered:
        a = day_img[..., 3] > 0.02
        if glow_img is not None:
            a = a | (glow_img[..., 3] > 0.02)
        ys, xs = np.where(a)
        if len(ys) == 0:
            raise RuntimeError(f"Empty render for {name}")
        pad = 2
        y0 = max(0, int(ys.min()) - pad)
        y1 = min(day_img.shape[0], int(ys.max()) + 1 + pad)
        x0 = max(0, int(xs.min()) - pad)
        x1 = min(day_img.shape[1], int(xs.max()) + 1 + pad)
        if y0 <= 0 or y1 >= day_img.shape[0] or x0 <= 0 or x1 >= day_img.shape[1]:
            print(f"WARNING: {name} near frame edge! bbox=({x0},{y0})-({x1},{y1}) in {day_img.shape[1]}x{day_img.shape[0]}", flush=True)
        d_crop = day_img[y0:y1, x0:x1]
        g_crop = glow_img[y0:y1, x0:x1] if glow_img is not None else None
        ax = day_img.shape[1] // 2 - x0
        ay = (day_img.shape[0] - base) - y0
        crops.append((name, d_crop, g_crop, (int(ax), int(ay)), meta))

    # Shelf-pack tallest first into <= 2048x2048 px (exact kit3_render.py pack logic)
    order = sorted(range(len(crops)), key=lambda k: (-crops[k][1].shape[0], -crops[k][1].shape[1]))
    placed = []
    x = y = row_h = 0
    GAP = 2
    for k in order:
        h, w = crops[k][1].shape[:2]
        if x > 0 and x + w > MAX_SHEET:
            x, y, row_h = 0, y + row_h + GAP, 0
        if y + h > MAX_SHEET:
            raise RuntimeError(f"Sheet exceeds {MAX_SHEET}x{MAX_SHEET} px limit!")
        placed.append((k, x, y))
        x += w + GAP
        row_h = max(row_h, h)

    pw = max(px + crops[k][1].shape[1] for k, px, _py in placed)
    ph = max(py + crops[k][1].shape[0] for k, _px, py in placed)
    if pw > MAX_SHEET or ph > MAX_SHEET:
        raise RuntimeError(f"Packed sheet {pw}x{ph} exceeds {MAX_SHEET}x{MAX_SHEET}!")

    day_canvas = np.zeros((ph, pw, 4), dtype=np.float32)
    glow_canvas = np.zeros((ph, pw, 4), dtype=np.float32)

    base_index = {
        "cell": CELL_PX,
        "kit": 3,
        "pages": [["corrupted_oasis.png", int(pw), int(ph)]],
        "pieces": {},
        "scale": 2.0,
        "sheet": "corrupted_oasis",
        "voxel_units": round(VOX_SIZE, 6),
        "z_voxel_units": round(VOX_SIZE, 6),
    }
    glow_index = {
        "cell": CELL_PX,
        "encoding": "dst += rgb * a",
        "kit": 3,
        "of_sheet": "corrupted_oasis",
        "overlay": "additive, night and interiors",
        "pages": [["corrupted_oasis_glow.png", int(pw), int(ph)]],
        "pieces": {},
        "scale": 2.0,
        "sheet": "corrupted_oasis_glow",
        "voxel_units": round(VOX_SIZE, 6),
        "z_voxel_units": round(VOX_SIZE, 6),
    }

    for k, px, py in placed:
        name, d_crop, g_crop, (ax, ay), meta = crops[k]
        h, w = d_crop.shape[:2]
        day_canvas[py:py + h, px:px + w] = d_crop
        entry = {
            "anchor": [ax, ay],
            "ground": [ax, ay],
            "page": "corrupted_oasis.png",
            "rect": [int(px), int(py), int(w), int(h)],
            **meta,
        }
        base_index["pieces"][name] = entry
        if g_crop is not None:
            glow_canvas[py:py + h, px:px + w] = g_crop
            glow_index["pieces"][f"{name}_glow"] = {
                "anchor": [ax, ay],
                "ground": [ax, ay],
                "of": name,
                "overlay": True,
                "page": "corrupted_oasis_glow.png",
                "rect": [int(px), int(py), int(w), int(h)],
                **{mk: mv for mk, mv in meta.items() if mk != "shadow"},
            }

    os.makedirs(out_dir, exist_ok=True)
    day_png = os.path.join(out_dir, "corrupted_oasis.png")
    glow_png = os.path.join(out_dir, "corrupted_oasis_glow.png")
    day_json = os.path.join(out_dir, "corrupted_oasis.json")
    glow_json = os.path.join(out_dir, "corrupted_oasis_glow.json")

    C.save_rgba(day_canvas, day_png)
    C.save_rgba(glow_canvas, glow_png)
    with open(day_json, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(base_index, fh, indent=1, sort_keys=True)
    with open(glow_json, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(glow_index, fh, indent=1, sort_keys=True)

    print(f"SAVED corrupted_oasis.png & corrupted_oasis_glow.png: {pw}x{ph} px, "
          f"pieces={len(base_index['pieces'])}, lit={len(glow_index['pieces'])}", flush=True)
    return pw, ph


# ---------------------------------------------------------------------------------------
# Clean labeled contact montage (day + additive glow composited + isolated glow strip)
# ---------------------------------------------------------------------------------------
def _load_hero_ref():
    import common as C
    ldir = os.path.join(_REPO, "assets", "rendered", "layers")
    if not os.path.exists(os.path.join(ldir, "hero_m_base.json")):
        return None
    out = np.zeros((256, 256, 4), dtype=np.float32)
    names = ["hero_m_base", "hero_m_clothes"]
    hair = sorted(p for p in glob.glob(os.path.join(ldir, "hero_m_hair_*.json")) if not p.endswith("_hat.json"))
    if hair:
        names.append(os.path.basename(hair[0])[:-5])
    for nme in names:
        meta_p = os.path.join(ldir, nme + ".json")
        if not os.path.exists(meta_p):
            continue
        with open(meta_p, encoding="utf-8") as fh:
            meta = json.load(fh)
        pg, x, y, w, h, ox, oy = meta["anims"]["stance"][5][0]
        atlas = C.load_rgba(os.path.join(ldir, meta["pages"][pg]))
        crop = atlas[y:y + h, x:x + w]
        dx, dy = 128 + ox, 196 + oy
        dst = out[dy:dy + h, dx:dx + w]
        a = crop[..., 3:4]
        dst[...] = np.concatenate([crop[..., :3] * a + dst[..., :3] * (1 - a), np.maximum(dst[..., 3:4], a)], axis=2)
    a = out[..., 3] > 0.04
    ys, xs = np.where(a)
    if len(ys) == 0:
        return None
    y0, y1, x0, x1 = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
    return out[y0:y1, x0:x1], 196 - y0, y1 - 196


def _resize_nn(img: np.ndarray, scale: float) -> np.ndarray:
    h, w = img.shape[:2]
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    yi = np.clip((np.arange(nh) * h / nh).astype(np.int32), 0, h - 1)
    xi = np.clip((np.arange(nw) * w / nw).astype(np.int32), 0, w - 1)
    return img[yi][:, xi]


def _draw_text_fallback(canvas, text, cx, y, scale=1, color=(1, 1, 1)):
    try:
        from meadow_neon_v2.animals.render_animals import draw_text_centered
        draw_text_centered(canvas, text, cx, y, scale=scale, color=color)
        return
    except Exception:
        pass
    # Tiny fallback block bar if font helper unavailable
    w = min(canvas.shape[1] - 4, len(text) * 6 * scale)
    x0 = max(0, cx - w // 2)
    canvas[y:y + 4 * scale, x0:x0 + w, :3] = color


def make_montage():
    import common as C

    day_png = os.path.join(OUT_DIR, "corrupted_oasis.png")
    glow_png = os.path.join(OUT_DIR, "corrupted_oasis_glow.png")
    day_json = os.path.join(OUT_DIR, "corrupted_oasis.json")
    if not os.path.exists(day_json):
        print("Montage skipped: corrupted_oasis.json missing", flush=True)
        return

    day_sheet = C.load_rgba(day_png)
    glow_sheet = C.load_rgba(glow_png)
    with open(day_json, encoding="utf-8") as fh:
        meta = json.load(fh)

    SCALE = 0.68
    W = 1560
    GAP = 18
    BG_SAND = _srgb("#ddb472")   # sunlit golden SHORE_SAND
    BG_CAVE = _srgb("#281e18")   # subterranean shadowed cavern
    BG_GLOW = _srgb("#09080a")   # pure dark backdrop for isolated glow verification
    BAR = _srgb("#24171a")
    TXT = _srgb("#f7e8d0")
    LINE_SAND = _srgb("#9c753d")
    LINE_CAVE = _srgb("#594436")

    def extract(name: str, mode: str = "comp"):
        p = meta["pieces"][name]
        x, y, w, h = p["rect"]
        ax, ay = p["anchor"]
        d = day_sheet[y:y + h, x:x + w]
        g = glow_sheet[y:y + h, x:x + w]
        if mode == "glow_only":
            rgb = np.clip(g[..., :3] * g[..., 3:4], 0.0, 1.0)
            a = np.clip(g[..., 3:4], 0.0, 1.0)
            img = np.concatenate([rgb, a], axis=-1)
        else:
            img = d.copy()
            # Keep glow separate for exact additive blend onto backdrop!
        sd = _resize_nn(d, SCALE)
        sg = _resize_nn(g, SCALE)
        return (name.upper(), sd, sg, int(round(ay * SCALE)), int(round((h - ay) * SCALE)), mode)

    hero = _load_hero_ref()
    hero_e = None
    if hero is not None:
        himg, hab, hbl = hero
        sh = _resize_nn(himg, SCALE)
        hero_e = ("HERO", sh, np.zeros_like(sh), int(round(hab * SCALE)), int(round(hbl * SCALE)), "comp")

    ext_row1 = ["crater_pit", "obsidian_fin_cyan_a", "obsidian_fin_cyan_b"]
    ext_row2 = ["scorched_earth_a", "scorched_earth_b", "purple_vines_a", "purple_vines_b", "purple_vines_c"]
    int_row = ["sandstone_balustrade_x", "sandstone_balustrade_y", "cavern_pillar_a", "cavern_pillar_b"]
    glow_row = ["crater_pit", "obsidian_fin_cyan_a", "obsidian_fin_cyan_b"]

    sections = [
        ("EXTERIOR SINKHOLE AND OBSIDIAN FINS (DAY WITH ADDITIVE GLOW ON GOLDEN SAND)", BG_SAND, LINE_SAND, [
            ([hero_e] if hero_e else []) + [extract(n) for n in ext_row1 if n in meta["pieces"]],
            ([hero_e] if hero_e else []) + [extract(n) for n in ext_row2 if n in meta["pieces"]],
        ]),
        ("INTERIOR CAVERN SANDSTONE (DAY WITH ADDITIVE GLOW ON SHADOW)", BG_CAVE, LINE_CAVE, [
            ([hero_e] if hero_e else []) + [extract(n) for n in int_row if n in meta["pieces"]],
        ]),
        ("ISOLATED ADDITIVE GLOW OVERLAYS (CORRUPTED OASIS GLOW ON BLACK)", BG_GLOW, LINE_CAVE, [
            [extract(n, "glow_only") for n in glow_row if n in meta["pieces"]],
        ]),
    ]

    # Compute total canvas height
    total_h = 16
    layout = []
    for title, bg, ln, rows in sections:
        total_h += 36
        rmeta = []
        for r in rows:
            if not r:
                continue
            max_ab = max(e[3] for e in r)
            max_bl = max(e[4] for e in r)
            rh = max_ab + max_bl + 42
            rmeta.append((r, max_ab, rh))
            total_h += rh + 14
        layout.append((title, bg, ln, rmeta))

    canvas = np.zeros((total_h, W, 4), dtype=np.float32)
    canvas[..., :3] = _srgb("#141012")
    canvas[..., 3] = 1.0

    y = 12
    for title, bg, ln, rmeta in layout:
        canvas[y:y + 28, 12:W - 12, :3] = BAR
        _draw_text_fallback(canvas, title, W // 2, y + 7, scale=2, color=tuple(TXT))
        y += 36
        for r, max_ab, rh in rmeta:
            canvas[y:y + rh, 12:W - 12, :3] = bg
            gline = y + 10 + max_ab
            canvas[gline:gline + 1, 16:W - 16, :3] = ln
            # Center row horizontally
            slots = [max(e[1].shape[1], 118) for e in r]
            row_w = sum(slots) + GAP * (len(r) - 1)
            x = max(18, (W - row_w) // 2)
            for (label, sd, sg, ab, bl, mode), slot_w in zip(r, slots):
                ih, iw = sd.shape[:2]
                px = x + (slot_w - iw) // 2
                py = gline - ab
                # Clip safely inside canvas
                if py < 0 or py + ih > total_h or px < 0 or px + iw > W:
                    x += slot_w + GAP
                    continue
                dst = canvas[py:py + ih, px:px + iw, :3]
                if mode == "glow_only":
                    dst[...] = np.clip(dst + sg[..., :3] * sg[..., 3:4], 0.0, 1.0)
                else:
                    a = sd[..., 3:4]
                    dst[...] = sd[..., :3] * a + dst * (1.0 - a)
                    # Additive glow overlay (exact Godot BLEND_MODE_ADD: dst += rgb * a)
                    dst[...] = np.clip(dst + sg[..., :3] * sg[..., 3:4], 0.0, 1.0)
                ly = y + rh - 22
                canvas[ly:ly + 19, x:x + slot_w, :3] = BAR
                _draw_text_fallback(canvas, label, x + slot_w // 2, ly + 4, scale=1, color=tuple(TXT))
                x += slot_w + GAP
            y += rh + 14

    os.makedirs(os.path.dirname(MONTAGE_PATH), exist_ok=True)
    C.save_rgba(canvas, MONTAGE_PATH)
    print(f"SAVED montage {W}x{total_h} -> {MONTAGE_PATH}", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    tier = 1
    samples_ov = None
    ss_ov = None
    only = None
    montage_only = False
    for a in argv:
        if a.startswith("--tier="):
            tier = int(a.split("=", 1)[1])
        elif a.startswith("--samples="):
            samples_ov = int(a.split("=", 1)[1])
        elif a.startswith("--ss="):
            ss_ov = int(a.split("=", 1)[1])
        elif a.startswith("--only="):
            only = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]
        elif a == "--montage-only":
            montage_only = True

    if tier == 3:
        samples, ss = 128, 2
    else:
        samples, ss = 16, 2
    if samples_ov is not None:
        samples = samples_ov
    if ss_ov is not None:
        ss = ss_ov

    t_all = time.perf_counter()
    if not montage_only:
        names = [n for n in (only or list(PIECES)) if n in PIECES]
        rendered = []
        with tempfile.TemporaryDirectory(prefix="corrupted_oasis_") as tmpdir:
            for idx, name in enumerate(names, 1):
                builder, frame, base, meta = PIECES[name]
                t0 = time.perf_counter()
                g = builder()
                t1 = time.perf_counter()
                vcnt = g.count()
                tmp_d = os.path.join(tmpdir, f"{name}_day.png")
                tmp_g = os.path.join(tmpdir, f"{name}_glow.png")
                day_img, glow_img, quads = _render_piece(
                    g, frame, base, bool(meta.get("lit", False)), tmp_d, tmp_g, samples, ss
                )
                t2 = time.perf_counter()
                rendered.append((name, day_img, glow_img, base, meta))
                print(f"[{idx}/{len(names)}] {name}: voxels={vcnt} quads={quads} "
                      f"build={t1 - t0:.1f}s render={t2 - t1:.1f}s", flush=True)
                del g
                gc.collect()

        _pack_sheets(rendered, OUT_DIR)

    make_montage()
    print(f"TOTAL TIME: {time.perf_counter() - t_all:.1f}s (tier={tier}, samples={samples}, ss={ss})", flush=True)


if __name__ == "__main__":
    main()
