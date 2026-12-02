"""Sunken and fallen carved sandstone desert ruins: A 2.0 voxel art (VOX_SIZE = 0.012u).

Renders all 5 sunken/fallen sandstone ruin landmarks via Cycles (common.py lighting, OIDN denoise)
with warm golden buff-ochre sandstone and sunlit SHORE_SAND-matched banked sand drifts,
shelf-packed into:
  - assets/rendered/desert_ruins.png  (<= 2048x2048, 128-px grid)
  - assets/rendered/desert_ruins.json (swamp_flora.json schema: scale 2.0, cell 128)
Also builds the combined review contact sheet:
  - build/mockups/desert/flora_ruins_montage.png (<= 1600 px wide)

Models (5):
  - ruin_tower:         mausoleum sunk ~45% in a high dune drift, leaning ~12 deg
  - ruin_arch_gate:     grand carved arch portal, lower ~35% buried with sand spilling into doorway
  - ruin_pyramid:       stepped ziggurat pyramid half-submerged in sweeping golden dune sand
  - ruin_colonnade:     toppled classical colonnade & pediment fallen at ~32 deg, half-buried
  - ruin_fallen_shrine: carved sandstone shrine/obelisk toppled at ~38 deg, half-buried with rubble

Usage:
    A:/Tools/blender/blender.exe -b --python tools/blender/desert_ruins.py -- [--tier=1|--tier=3] [--samples=14] [--only=a,b] [--montage-only]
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
OUT_DIR = os.path.join(_REPO, "assets", "rendered")
MONTAGE_PATH = os.path.join(_REPO, "build", "mockups", "desert", "flora_ruins_montage.png")

import numpy as np

VOX_SIZE = 0.012  # same as swamp_flora.py (hero = 138 voxels = 1.656u)
HERO_VOX = 138
MAT_CLOTH = 4  # matte Principled BSDF (roughness 0.85, specular 0.25)
CELL = 128


# ---------------------------------------------------------------------------------------
# Colour palettes (linear RGB calibrated to render warm golden under common.py's cool sky fill)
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


# Warm golden buff-ochre carved sandstone (matching ruins_reference.jpg under common.py Cycles light)
STONE_LIGHT = P("#d8a454", "#e4b464", "#efc374", "#f8d286")
STONE_MID = P("#b9843e", "#ca954b", "#d8a558", "#e5b568")
STONE_RELIEF = P("#a67334", "#ba8642", "#cc9950", "#ddac60")
STONE_DARK = P("#805626", "#956630", "#aa783c")
STONE_MORTAR = P("#593918", "#6d4820", "#805729")

# Warm sunlit golden SHORE_SAND-matched sand drifts (renders #c59b62..#f7d38f under Cycles)
SAND_DRIFT = P("#c69044", "#d49f4f", "#e1ae5c", "#ecbc68", "#f4ca76", "#fad584", "#ffe094")

# Deep shadowed portal / doorway interior
DARK_PORTAL = P("#160e07", "#20150b", "#2b1c0f")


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
                w = (f[:, 0] if dx else 1.0 - f[:, 0]) * (f[:, 1] if dy else 1.0 - f[:, 1]) * (f[:, 2] if dz else 1.0 - f[:, 2])
                out = out + w * L[(i0[:, 0] + dx) & 31, (i0[:, 1] + dy) & 31, (i0[:, 2] + dz) & 31]
    return out


def noise2(x: np.ndarray, y: np.ndarray, scale: float, seed: int = 0) -> np.ndarray:
    sh = x.shape
    xr, yr = x.ravel(), y.ravel()
    p = np.stack([xr, yr, np.zeros_like(xr)], axis=-1).astype(np.float32)
    return noise3(p, scale, seed).reshape(sh)


# ---------------------------------------------------------------------------------------
# 3D rotation helper (Rodrigues axis-angle for clean isometric-plane tilting)
# ---------------------------------------------------------------------------------------
def _rot_axis_angle(axis: tuple[float, float, float], deg: float) -> np.ndarray:
    ax = np.array(axis, dtype=np.float32)
    ax = ax / (np.linalg.norm(ax) + 1e-8)
    th = math.radians(deg)
    c, s = math.cos(th), math.sin(th)
    ux, uy, uz = float(ax[0]), float(ax[1]), float(ax[2])
    K = np.array([[0, -uz, uy], [uz, 0, -ux], [-uy, ux, 0]], dtype=np.float32)
    return (c * np.eye(3, dtype=np.float32) + s * K + (1.0 - c) * np.outer(ax, ax)).astype(np.float32)


def tilt_and_sink(src: "RuinGrid", dst_shape: tuple[int, int, int],
                  screen_tilt_deg: float, pitch_deg: float = 0.0,
                  sink_z: float = 0.0, shift_xy: tuple[float, float] = (0.0, 0.0),
                  pivot_z: float = 80.0) -> "RuinGrid":
    """Backward-resample an upright voxel ruin into a tilted, sunken destination grid with zero holes.

    In IdleRealm's iso camera (+X,-Y,+Z looking toward origin):
      - Axis (1, -1, 0)/sqrt(2) tilts vertical +Z cleanly left/right on screen!
      - Axis (1,  1, 0)/sqrt(2) pitches forward/backward toward/away from camera!
    """
    dst = RuinGrid(*dst_shape)
    R_tilt = _rot_axis_angle((1.0, -1.0, 0.0), screen_tilt_deg)
    R_pitch = _rot_axis_angle((1.0, 1.0, 0.0), pitch_deg)
    R = R_pitch @ R_tilt  # src -> dst rotation
    R_inv = R.T           # dst -> src inverse rotation

    # Compute source occupied bounding box transformed into destination to avoid scanning empty space
    si, sj, sk = np.nonzero(src.occ)
    if len(si) == 0:
        return dst
    sx_min, sx_max = float(si.min() - src.nx // 2), float(si.max() - src.nx // 2)
    sy_min, sy_max = float(sj.min() - src.ny // 2), float(sj.max() - src.ny // 2)
    sz_min, sz_max = float(sk.min()), float(sk.max())
    corners = np.array([
        [x, y, z]
        for x in (sx_min, sx_max)
        for y in (sy_min, sy_max)
        for z in (sz_min, sz_max)
    ], dtype=np.float32)
    piv_src = np.array([0.0, 0.0, pivot_z], dtype=np.float32)
    piv_dst = np.array([shift_xy[0], shift_xy[1], pivot_z - sink_z], dtype=np.float32)
    dst_corners = (corners - piv_src) @ R.T + piv_dst

    di0 = max(0, int(math.floor(dst_corners[:, 0].min())) + dst.nx // 2 - 2)
    di1 = min(dst.nx, int(math.ceil(dst_corners[:, 0].max())) + dst.nx // 2 + 2)
    dj0 = max(0, int(math.floor(dst_corners[:, 1].min())) + dst.ny // 2 - 2)
    dj1 = min(dst.ny, int(math.ceil(dst_corners[:, 1].max())) + dst.ny // 2 + 2)
    dk0 = max(0, int(math.floor(dst_corners[:, 2].min())) - 2)
    dk1 = min(dst.nz, int(math.ceil(dst_corners[:, 2].max())) + 2)
    if di0 >= di1 or dj0 >= dj1 or dk0 >= dk1:
        return dst

    # Vectorized backward slice-by-slice lookup along Z (low peak memory, super fast)
    dx_v = np.arange(di0, di1, dtype=np.float32) - dst.nx // 2 - piv_dst[0]
    dy_v = np.arange(dj0, dj1, dtype=np.float32) - dst.ny // 2 - piv_dst[1]
    DX, DY = np.meshgrid(dx_v, dy_v, indexing="ij")
    base_x = R_inv[0, 0] * DX + R_inv[0, 1] * DY + (piv_src[0] + src.nx // 2)
    base_y = R_inv[1, 0] * DX + R_inv[1, 1] * DY + (piv_src[1] + src.ny // 2)
    base_z = R_inv[2, 0] * DX + R_inv[2, 1] * DY + piv_src[2]

    for k in range(dk0, dk1):
        dz = float(k) - piv_dst[2]
        qi = np.rint(base_x + R_inv[0, 2] * dz).astype(np.int32)
        qj = np.rint(base_y + R_inv[1, 2] * dz).astype(np.int32)
        qk = np.rint(base_z + R_inv[2, 2] * dz).astype(np.int32)
        ok = (qi >= 0) & (qi < src.nx) & (qj >= 0) & (qj < src.ny) & (qk >= 0) & (qk < src.nz)
        if not ok.any():
            continue
        oi, oj = np.nonzero(ok)
        si_v, sj_v, sk_v = qi[oi, oj], qj[oi, oj], qk[oi, oj]
        occ_v = src.occ[si_v, sj_v, sk_v]
        if not occ_v.any():
            continue
        oi, oj = oi[occ_v] + di0, oj[occ_v] + dj0
        si_v, sj_v, sk_v = si_v[occ_v], sj_v[occ_v], sk_v[occ_v]
        dst.occ[oi, oj, k] = True
        dst.rgb[oi, oj, k] = src.rgb[si_v, sj_v, sk_v]
        dst.mat[oi, oj, k] = src.mat[si_v, sj_v, sk_v]
    return dst


# ---------------------------------------------------------------------------------------
# Fast vectorized architectural Voxel Grid
# ---------------------------------------------------------------------------------------
class RuinGrid:
    """Centered voxel grid (x,y in [-nx/2, nx/2), z in [0, nz)), 1 unit = 1 voxel (0.012u)."""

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

    def height_voxels(self):
        z = np.where(self.occ.any(axis=(0, 1)))[0]
        if len(z) == 0:
            return 0, 0, -1
        return int(z[-1] - z[0] + 1), int(z[0]), int(z[-1])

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
        k0 = max(0, int(math.floor(z0)))
        k1 = min(self.nz, int(math.ceil(z1)))
        return k0, k1

    def _put_slice(self, i0, i1, j0, j1, k0, k1, mask, col):
        if i0 >= i1 or j0 >= j1 or k0 >= k1:
            return
        if mask is None:
            self.occ[i0:i1, j0:j1, k0:k1] = True
            self.rgb[i0:i1, j0:j1, k0:k1] = col
            self.mat[i0:i1, j0:j1, k0:k1] = MAT_CLOTH
        else:
            sub_occ = self.occ[i0:i1, j0:j1, k0:k1]
            sub_rgb = self.rgb[i0:i1, j0:j1, k0:k1]
            sub_mat = self.mat[i0:i1, j0:j1, k0:k1]
            sub_occ[mask] = True
            sub_rgb[mask] = col[mask] if col.ndim == 4 else col
            sub_mat[mask] = MAT_CLOTH

    def carve_box(self, x0, x1, y0, y1, z0, z1):
        i0, i1 = self._ix(x0, x1)
        j0, j1 = self._iy(y0, y1)
        k0, k1 = self._iz(z0, z1)
        if i0 < i1 and j0 < j1 and k0 < k1:
            self.occ[i0:i1, j0:j1, k0:k1] = False
            self.mat[i0:i1, j0:j1, k0:k1] = 0

    def fill_dark_box(self, x0, x1, y0, y1, z0, z1, seed=1):
        i0, i1 = self._ix(x0, x1)
        j0, j1 = self._iy(y0, y1)
        k0, k1 = self._iz(z0, z1)
        if i0 >= i1 or j0 >= j1 or k0 >= k1:
            return
        xs = np.arange(i0, i1, dtype=np.float32) - self.nx // 2 + 0.5
        ys = np.arange(j0, j1, dtype=np.float32) - self.ny // 2 + 0.5
        zs = np.arange(k0, k1, dtype=np.float32) + 0.5
        X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
        pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
        col = pick(DARK_PORTAL, noise3(pos, 5.0, seed)).reshape(i1 - i0, j1 - j0, k1 - k0, 3)
        self._put_slice(i0, i1, j0, j1, k0, k1, None, col)

    def fill_stone(self, x0, x1, y0, y1, z0, z1, seed=1, pal=STONE_MID,
                   course_h=12, block_w=24, ashlar=True, erode_edges=0.0):
        """Fill an ashlar carved sandstone box with coursed masonry joints and weathering."""
        i0, i1 = self._ix(x0, x1)
        j0, j1 = self._iy(y0, y1)
        k0, k1 = self._iz(z0, z1)
        if i0 >= i1 or j0 >= j1 or k0 >= k1:
            return
        sx, sy, sz = i1 - i0, j1 - j0, k1 - k0
        xs = np.arange(i0, i1, dtype=np.float32) - self.nx // 2 + 0.5
        ys = np.arange(j0, j1, dtype=np.float32) - self.ny // 2 + 0.5
        zs = np.arange(k0, k1, dtype=np.float32) + 0.5
        X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
        pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)

        grain = noise3(pos, 4.5, seed)
        macro = noise3(pos, 18.0, seed + 5)

        if ashlar:
            cz = np.floor((pos[:, 2] - z0) / course_h).astype(np.int32)
            stagger = (cz & 1) * (block_w // 2)
            bx = np.floor((pos[:, 0] + stagger) / block_w).astype(np.int32)
            by = np.floor((pos[:, 1] + stagger) / block_w).astype(np.int32)
            bhash = ((bx * 374761393 + by * 668265263 + cz * 2147483647) & 255) / 255.0
            h_seam = ((pos[:, 2] - z0) % course_h) < 1.15
            vx_seam = ((pos[:, 0] + stagger) % block_w) < 1.15
            vy_seam = ((pos[:, 1] + stagger) % block_w) < 1.15
            on_x_face = (pos[:, 0] < x0 + 2.0) | (pos[:, 0] > x1 - 2.0)
            on_y_face = (pos[:, 1] < y0 + 2.0) | (pos[:, 1] > y1 - 2.0)
            seam = h_seam | (vx_seam & on_y_face) | (vy_seam & on_x_face)
            val = np.clip(0.20 + 0.35 * grain + 0.23 * macro + 0.22 * bhash, 0.0, 1.0)
            col = pick(pal, val)
            col = np.where(seam[:, None], pick(STONE_MORTAR, grain), col)
        else:
            val = np.clip(0.18 + 0.48 * grain + 0.34 * macro, 0.0, 1.0)
            col = pick(pal, val)

        top_f = pos[:, 2] >= (z1 - 2.2)
        col = np.where(top_f[:, None], pick(STONE_LIGHT, np.clip(0.28 + 0.52 * grain + 0.2 * macro, 0, 1)), col)
        col = col.reshape(sx, sy, sz, 3)

        if erode_edges > 0.0:
            dx_e = np.minimum(X - x0, x1 - X)
            dy_e = np.minimum(Y - y0, y1 - Y)
            dz_t = z1 - Z
            near_edge = (dx_e < 4.0) | (dy_e < 4.0) | (dz_t < 5.0)
            en = noise3(pos, 6.5, seed + 19).reshape(sx, sy, sz)
            keep = ~(near_edge & (en < erode_edges))
            self._put_slice(i0, i1, j0, j1, k0, k1, keep, col)
        else:
            self._put_slice(i0, i1, j0, j1, k0, k1, None, col)

    def erode_top_irregular(self, x0, x1, y0, y1, z_base, depth, seed=10, bias_fn=None):
        """Carve an irregular ruined crumbling top silhouette across a box region."""
        i0, i1 = self._ix(x0, x1)
        j0, j1 = self._iy(y0, y1)
        k0, k1 = self._iz(z_base - depth, z_base + depth + 4)
        if i0 >= i1 or j0 >= j1 or k0 >= k1:
            return
        xs = np.arange(i0, i1, dtype=np.float32) - self.nx // 2 + 0.5
        ys = np.arange(j0, j1, dtype=np.float32) - self.ny // 2 + 0.5
        X2, Y2 = np.meshgrid(xs, ys, indexing="ij")
        n = 0.65 * noise2(X2, Y2, 16.0, seed) + 0.35 * noise2(X2, Y2, 6.0, seed + 3)
        n_step = np.floor(n * 5.0) / 5.0
        z_lim = z_base - depth * (1.0 - n_step)
        if bias_fn is not None:
            z_lim = z_lim + bias_fn(X2, Y2)
        zs = np.arange(k0, k1, dtype=np.float32) + 0.5
        cut = zs[None, None, :] > z_lim[:, :, None]
        self.occ[i0:i1, j0:j1, k0:k1] &= ~cut

    def carve_arch_y(self, cx, y0, y1, z_bot, z_spring, half_w):
        """Carve a vertical passage + semicircular arch along the Y axis."""
        self.carve_box(cx - half_w, cx + half_w, y0, y1, z_bot, z_spring)
        i0, i1 = self._ix(cx - half_w - 1, cx + half_w + 1)
        j0, j1 = self._iy(y0, y1)
        k0, k1 = self._iz(z_spring, z_spring + half_w + 1)
        if i0 >= i1 or j0 >= j1 or k0 >= k1:
            return
        xs = np.arange(i0, i1, dtype=np.float32) - self.nx // 2 + 0.5
        zs = np.arange(k0, k1, dtype=np.float32) + 0.5
        X, Z = np.meshgrid(xs, zs, indexing="ij")
        m = ((X - cx) ** 2 + (Z - z_spring) ** 2) <= (half_w ** 2)
        self.occ[i0:i1, j0:j1, k0:k1] &= ~m[:, None, :]

    def add_arch_ring_y(self, cx, y0, y1, z_spring, r_in, r_out, seed=7):
        """Raised carved voussoir arch rim around a semicircular Y-axis arch."""
        i0, i1 = self._ix(cx - r_out - 1, cx + r_out + 1)
        j0, j1 = self._iy(y0, y1)
        k0, k1 = self._iz(z_spring, z_spring + r_out + 2)
        if i0 >= i1 or j0 >= j1 or k0 >= k1:
            return
        xs = np.arange(i0, i1, dtype=np.float32) - self.nx // 2 + 0.5
        ys = np.arange(j0, j1, dtype=np.float32) - self.ny // 2 + 0.5
        zs = np.arange(k0, k1, dtype=np.float32) + 0.5
        X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
        dist = np.hypot(X - cx, Z - z_spring)
        m = (dist >= r_in) & (dist <= r_out) & (Z >= z_spring)
        if not m.any():
            return
        ang = np.arctan2(Z - z_spring, X - cx)
        voussoir = np.floor(ang / (math.pi / 11.0))
        seam = np.abs((ang % (math.pi / 11.0)) - 0.04) < 0.035
        pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
        grain = noise3(pos, 4.0, seed).reshape(X.shape)
        val = np.clip(0.30 + 0.40 * grain + 0.18 * ((voussoir.astype(np.int32) & 1) * 0.6), 0, 1)
        col = pick(STONE_LIGHT, val)
        col = np.where(seam[..., None], pick(STONE_MORTAR, grain), col)
        self._put_slice(i0, i1, j0, j1, k0, k1, m, col)

    def add_pillar(self, cx, cy, z0, z1, r, seed=1, capital=True, broken_top=False):
        """Carved fluted sandstone column with stepped square plinth and flared capital."""
        bw = r * 1.42
        self.fill_stone(cx - bw, cx + bw, cy - bw, cy + bw, z0, z0 + 10, seed=seed, pal=STONE_MID, course_h=10, block_w=20)
        self.fill_stone(cx - bw * 0.86, cx + bw * 0.86, cy - bw * 0.86, cy + bw * 0.86, z0 + 10, z0 + 18, seed=seed + 1, pal=STONE_LIGHT, course_h=8, block_w=18)

        shaft_z0 = z0 + 18
        shaft_z1 = z1 - (18 if capital and not broken_top else 0)
        if shaft_z1 > shaft_z0:
            i0, i1 = self._ix(cx - r - 2, cx + r + 2)
            j0, j1 = self._iy(cy - r - 2, cy + r + 2)
            k0, k1 = self._iz(shaft_z0, shaft_z1)
            xs = np.arange(i0, i1, dtype=np.float32) - self.nx // 2 + 0.5
            ys = np.arange(j0, j1, dtype=np.float32) - self.ny // 2 + 0.5
            zs = np.arange(k0, k1, dtype=np.float32) + 0.5
            X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
            dx, dy = X - cx, Y - cy
            ang = np.arctan2(dy, dx)
            t = np.clip((Z - shaft_z0) / max(1.0, shaft_z1 - shaft_z0), 0.0, 1.0)
            r_eff = r * (1.0 - 0.10 * t) * (0.93 + 0.08 * np.cos(12 * ang))
            m = np.hypot(dx, dy) <= r_eff
            if broken_top:
                frac = shaft_z1 - 12.0 + (dx[:, :, 0] * 0.45 - dy[:, :, 0] * 0.35) + (noise2(X[:, :, 0], Y[:, :, 0], 6.0, seed + 9) - 0.5) * 14.0
                m &= (Z <= frac[:, :, None])
            if m.any():
                pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
                grain = noise3(pos, 4.0, seed + 2).reshape(X.shape)
                drum_seam = ((Z - shaft_z0) % 18.0) < 1.2
                val = np.clip(0.32 + 0.36 * grain + 0.22 * np.cos(12 * ang), 0, 1)
                col = pick(STONE_MID, val)
                col = np.where(drum_seam[..., None], pick(STONE_MORTAR, grain), col)
                self._put_slice(i0, i1, j0, j1, k0, k1, m, col)

        if capital and not broken_top:
            self.fill_stone(cx - r * 1.15, cx + r * 1.15, cy - r * 1.15, cy + r * 1.15, shaft_z1, shaft_z1 + 6, seed=seed + 3, pal=STONE_RELIEF, ashlar=False)
            self.fill_stone(cx - r * 1.38, cx + r * 1.38, cy - r * 1.38, cy + r * 1.38, shaft_z1 + 6, shaft_z1 + 12, seed=seed + 4, pal=STONE_LIGHT, ashlar=False)
            self.fill_stone(cx - r * 1.52, cx + r * 1.52, cy - r * 1.52, cy + r * 1.52, shaft_z1 + 12, z1, seed=seed + 5, pal=STONE_LIGHT, course_h=8, block_w=20)

    def add_statue(self, cx, cy, z0, h=82, seed=1):
        """Weathered ancient desert guardian statue on a carved pedestal (facing -Y)."""
        self.fill_stone(cx - 16, cx + 16, cy - 15, cy + 15, z0, z0 + 18, seed=seed, pal=STONE_MID, course_h=9, block_w=16)
        self.fill_stone(cx - 14, cx + 14, cy - 13, cy + 13, z0 + 18, z0 + 23, seed=seed + 1, pal=STONE_LIGHT, ashlar=False)
        bz = z0 + 23
        sh = h - 23
        self.fill_stone(cx - 11, cx + 11, cy + 4, cy + 12, bz, bz + sh * 0.88, seed=seed + 2, pal=STONE_DARK, ashlar=False)
        self.fill_stone(cx - 11, cx + 11, cy - 11, cy + 6, bz, bz + sh * 0.42, seed=seed + 3, pal=STONE_RELIEF, ashlar=False, erode_edges=0.14)
        self.fill_stone(cx - 12, cx + 12, cy - 7, cy + 7, bz + sh * 0.40, bz + sh * 0.72, seed=seed + 4, pal=STONE_MID, ashlar=False, erode_edges=0.14)
        self.fill_stone(cx - 9, cx + 9, cy - 10, cy - 4, bz + sh * 0.46, bz + sh * 0.58, seed=seed + 5, pal=STONE_LIGHT, ashlar=False)
        self.fill_stone(cx - 10, cx + 10, cy - 6, cy + 8, bz + sh * 0.70, bz + sh * 0.94, seed=seed + 6, pal=STONE_LIGHT, ashlar=False, erode_edges=0.18)
        self.fill_stone(cx - 6, cx + 6, cy - 9, cy + 5, bz + sh * 0.75, bz + sh * 1.00, seed=seed + 7, pal=STONE_LIGHT, ashlar=False, erode_edges=0.20)

    def add_fallen_block(self, cx, cy, z0, sx, sy, sz, yaw=0.4, tilt=0.0, seed=1):
        """Rotated & optionally tilted weathered ashlar stone block resting half-buried in sand."""
        rad = math.hypot(sx, sy) * 0.7 + sz * 0.5 + 4
        i0, i1 = self._ix(cx - rad, cx + rad)
        j0, j1 = self._iy(cy - rad, cy + rad)
        k0, k1 = self._iz(max(0, z0 - sz * 0.4), z0 + sz + 6)
        if i0 >= i1 or j0 >= j1 or k0 >= k1:
            return
        xs = np.arange(i0, i1, dtype=np.float32) - self.nx // 2 + 0.5
        ys = np.arange(j0, j1, dtype=np.float32) - self.ny // 2 + 0.5
        zs = np.arange(k0, k1, dtype=np.float32) + 0.5
        X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
        ca, sa = math.cos(yaw), math.sin(yaw)
        ct, st = math.cos(tilt), math.sin(tilt)
        rx = (X - cx) * ca + (Y - cy) * sa
        ry = -(X - cx) * sa + (Y - cy) * ca
        rz = Z - (z0 + sz * 0.4)
        lx = rx * ct + rz * st
        ly = ry
        lz = -rx * st + rz * ct
        pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
        n = noise3(pos, 5.0, seed).reshape(X.shape)
        m = (np.abs(lx) <= sx * 0.5 + (n - 0.5) * 2.5) & (np.abs(ly) <= sy * 0.5 + (n - 0.5) * 2.5) & (np.abs(lz) <= sz * 0.5 + (n - 0.5) * 2.5)
        if not m.any():
            return
        col = pick(STONE_MID, np.clip(0.28 + 0.52 * n + 0.2 * (lz / max(1.0, sz) + 0.5), 0, 1))
        self._put_slice(i0, i1, j0, j1, k0, k1, m, col)

    def add_fallen_column(self, cx, cy, z0, length, r, yaw=0.3, pitch=0.18, seed=1):
        """Toppled fluted sandstone column shaft lying diagonally half-buried in sand."""
        rad = length * 0.6 + r + 5
        i0, i1 = self._ix(cx - rad, cx + rad)
        j0, j1 = self._iy(cy - rad, cy + rad)
        k0, k1 = self._iz(0, z0 + length * abs(math.sin(pitch)) + r + 8)
        if i0 >= i1 or j0 >= j1 or k0 >= k1:
            return
        xs = np.arange(i0, i1, dtype=np.float32) - self.nx // 2 + 0.5
        ys = np.arange(j0, j1, dtype=np.float32) - self.ny // 2 + 0.5
        zs = np.arange(k0, k1, dtype=np.float32) + 0.5
        X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
        ca, sa = math.cos(yaw), math.sin(yaw)
        cp, sp = math.cos(pitch), math.sin(pitch)
        rx = (X - cx) * ca + (Y - cy) * sa
        ry = -(X - cx) * sa + (Y - cy) * ca
        rz = Z - z0
        lx = rx * cp + rz * sp
        ly = ry
        lz = -rx * sp + rz * cp
        ang = np.arctan2(lz, ly)
        r_eff = r * (0.93 + 0.08 * np.cos(12 * ang))
        m = (np.abs(lx) <= length * 0.5) & (np.hypot(ly, lz) <= r_eff)
        if not m.any():
            return
        pos = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
        grain = noise3(pos, 4.0, seed).reshape(X.shape)
        drum_seam = ((lx + length * 0.5) % 18.0) < 1.2
        col = pick(STONE_MID, np.clip(0.32 + 0.36 * grain + 0.22 * np.cos(12 * ang), 0, 1))
        col = np.where(drum_seam[..., None], pick(STONE_MORTAR, grain), col)
        self._put_slice(i0, i1, j0, j1, k0, k1, m, col)

    def add_sand_drift(self, height_fn, seed=1, overwrite_stone=False):
        """Warm golden sunlit wind-rippled sand drift matching terrain.png SHORE_SAND tone."""
        xs = np.arange(self.nx, dtype=np.float32) - self.nx // 2 + 0.5
        ys = np.arange(self.ny, dtype=np.float32) - self.ny // 2 + 0.5
        X2, Y2 = np.meshgrid(xs, ys, indexing="ij")
        H = height_fn(X2, Y2).astype(np.float32)
        # Organic feathered wind-blown rim so skirt melts softly into desert dunes (no circular cookie-cutter edge!)
        edge_n = noise2(X2, Y2, 26.0, seed + 17)
        H = np.where(H > 0.1, H - (1.0 - edge_n) * 3.8, 0.0)
        H = np.maximum(0.0, H)
        # Subtle wind-sculpted sand ripples running diagonally across dune flanks
        rip = np.sin((X2 * 0.52 + Y2 * 0.85) * 0.36 + noise2(X2, Y2, 24.0, seed) * 2.4)
        H = H + np.where(H > 3.0, rip * 0.55, 0.0)
        max_h = int(math.ceil(float(H.max())))
        if max_h <= 0:
            return
        k1 = min(self.nz, max_h + 1)
        zs = np.arange(0, k1, dtype=np.float32) + 0.5
        m = zs[None, None, :] <= H[:, :, None]
        if not overwrite_stone:
            m &= ~self.occ[:, :, :k1]
        if not m.any():
            return
        g2 = noise2(X2, Y2, 10.0, seed + 3)
        fine2 = noise2(X2, Y2, 3.0, seed + 9)
        # Silky warm golden dune shading with subtle wind ripples (never zebra-striped!)
        h_norm = np.clip(H / max(1.0, float(max_h)), 0.0, 1.0)
        val2 = np.clip(0.36 + 0.09 * rip + 0.24 * g2 + 0.10 * fine2 + 0.26 * h_norm, 0.0, 1.0)
        col2 = pick(SAND_DRIFT, val2)
        for k in range(k1):
            mk = m[:, :, k]
            if mk.any():
                self.occ[:, :, k][mk] = True
                self.rgb[:, :, k][mk] = col2[mk]
                self.mat[:, :, k][mk] = MAT_CLOTH


# ---------------------------------------------------------------------------------------
# 1. RUIN TOWER (sunk ~45% into a sweeping golden dune drift, leaning ~12 deg off vertical)
# ---------------------------------------------------------------------------------------
def ruin_tower() -> RuinGrid:
    # Build complete upright mausoleum first, then tilt 12 deg & sink deeply into dune!
    src = RuinGrid(180, 180, 272)
    src.fill_stone(-70, 70, -70, 70, 0, 34, seed=501, pal=STONE_MID, course_h=12, block_w=24)
    src.fill_stone(-64, 64, -64, 64, 34, 162, seed=502, pal=STONE_MID, course_h=12, block_w=22)

    for sign in (-1, 1):
        y0, y1 = (-65, -56) if sign < 0 else (56, 65)
        src.carve_box(-42, 42, y0, y1, 44, 150)
        if sign < 0:
            src.fill_stone(-30, 30, -59, -54, 56, 138, seed=505, pal=STONE_RELIEF, course_h=10, block_w=16)
            src.carve_box(-22, 22, -60, -56, 64, 130)
            src.fill_stone(-14, 14, -59, -54, 84, 112, seed=506, pal=STONE_LIGHT, ashlar=False, erode_edges=0.12)
            src.fill_stone(-8, 8, -61, -56, 90, 106, seed=507, pal=STONE_LIGHT, ashlar=False)
            # Half-buried dark tomb doorway slit
            src.carve_box(-16, 16, -71, -46, 0, 62)
            src.fill_dark_box(-16, 16, -54, -46, 0, 62, seed=508)
            src.fill_stone(-24, 24, -71, -60, 60, 70, seed=509, pal=STONE_LIGHT, course_h=10, block_w=16)

        x0, x1 = (56, 65) if sign > 0 else (-65, -56)
        src.carve_box(x0, x1, -42, 42, 44, 150)
        if sign > 0:
            src.fill_stone(54, 59, -32, -8, 56, 138, seed=510, pal=STONE_RELIEF, course_h=10, block_w=16)
            src.fill_stone(54, 59, 8, 32, 56, 138, seed=511, pal=STONE_RELIEF, course_h=10, block_w=16)
            src.carve_box(56, 60, -26, -14, 66, 128)
            src.carve_box(56, 60, 14, 26, 66, 128)

    # Projecting stepped mid cornice & dentil frieze band
    src.fill_stone(-68, 68, -68, 68, 158, 166, seed=512, pal=STONE_LIGHT, course_h=8, block_w=18)
    for d in range(-64, 64, 14):
        src.fill_stone(d, d + 7, -72, 72, 166, 174, seed=513 + d, pal=STONE_LIGHT, ashlar=False)
        src.fill_stone(-72, 72, d, d + 7, 166, 174, seed=514 + d, pal=STONE_LIGHT, ashlar=False)
    src.fill_stone(-74, 74, -74, 74, 172, 184, seed=515, pal=STONE_LIGHT, course_h=10, block_w=20, erode_edges=0.12)

    # Upper attic story & crumbling parapet
    src.fill_stone(-54, 54, -54, 54, 184, 242, seed=516, pal=STONE_MID, course_h=11, block_w=20)
    src.carve_box(-32, 32, -55, -48, 194, 232)
    src.carve_box(48, 55, -32, 32, 194, 232)
    src.carve_box(-32, 32, 48, 55, 194, 232)
    src.carve_box(-55, -48, -32, 32, 194, 232)
    src.fill_stone(-60, 60, -60, 60, 240, 254, seed=517, pal=STONE_LIGHT, course_h=8, block_w=18, erode_edges=0.16)
    src.fill_stone(-52, 52, -52, 52, 254, 266, seed=518, pal=STONE_MID, course_h=8, block_w=18)
    src.erode_top_irregular(-62, 62, -62, 62, z_base=264, depth=26, seed=519,
                            bias_fn=lambda x, y: -12.0 * np.clip((x + y) / 90.0, 0.0, 1.0))

    # Lean ~12 deg toward screen-right (-12 deg around viewer axis) & sink deeply (~78v below z=0!)
    g = tilt_and_sink(src, dst_shape=(268, 268, 236), screen_tilt_deg=-12.5, pitch_deg=4.0,
                      sink_z=76.0, shift_xy=(8.0, 4.0), pivot_z=110.0)
    del src

    # Fallen carved blocks half-buried in the dune apron
    g.add_fallen_block(-80, -48, 10, 24, 16, 14, yaw=0.38, tilt=0.22, seed=521)
    g.add_fallen_block(74, -64, 6, 20, 18, 13, yaw=-0.52, tilt=-0.18, seed=522)

    # High sweeping golden dune drift piled high up the windward side (~45% of tower buried!)
    def drift_h(X, Y):
        r_sq = (X / 128.0) ** 2 + (Y / 126.0) ** 2
        skirt = np.clip(1.0 - r_sq, 0.0, 1.0) ** 1.15
        # Massive golden dune piled high up the left/back (-X, +Y) flank pushing the tower over!
        dune_high = 104.0 * np.exp(-((X + 54.0) ** 2 / 3600.0 + (Y - 26.0) ** 2 / 4600.0))
        dune_ridge = 76.0 * np.exp(-((X + 26.0) ** 2 / 4200.0 + (Y + 46.0) ** 2 / 3400.0))
        dune_right = 56.0 * np.exp(-((X - 60.0) ** 2 / 3200.0 + (Y + 18.0) ** 2 / 3600.0))
        apron = 30.0 * np.exp(-((X / 96.0) ** 2 + (Y / 96.0) ** 2))
        return (dune_high + dune_ridge + dune_right + apron) * skirt

    g.add_sand_drift(drift_h, seed=530)
    return g


# ---------------------------------------------------------------------------------------
# 2. RUIN ARCH GATE (lower ~35% buried, golden sand spilling right through the dark doorway!)
# ---------------------------------------------------------------------------------------
def ruin_arch_gate() -> RuinGrid:
    g = RuinGrid(316, 248, 268)

    # Sunken podium & lower piers (shifted down so lower ~35% is submerged in dunes!)
    # Base floor sits at z = 0..14, wing walls & central pylon rise cleanly out of high dunes
    g.fill_stone(-116, 116, -64, 62, 0, 16, seed=601, pal=STONE_MID, course_h=10, block_w=24)

    # Flanking stepped wing walls (partially swallowed by high flanking dunes)
    g.fill_stone(-132, -82, -40, 44, 0, 102, seed=606, pal=STONE_MID, course_h=12, block_w=22)
    g.fill_stone(-136, -80, -44, 48, 98, 110, seed=607, pal=STONE_LIGHT, course_h=10, block_w=20, erode_edges=0.14)
    g.erode_top_irregular(-138, -82, -46, 50, z_base=108, depth=28, seed=608,
                          bias_fn=lambda x, y: (x + 115.0) * 0.45)

    g.fill_stone(82, 132, -40, 44, 0, 96, seed=609, pal=STONE_MID, course_h=12, block_w=22)
    g.fill_stone(80, 136, -44, 48, 92, 104, seed=610, pal=STONE_LIGHT, course_h=10, block_w=20, erode_edges=0.14)
    g.erode_top_irregular(82, 138, -46, 50, z_base=102, depth=30, seed=611,
                          bias_fn=lambda x, y: -(x - 115.0) * 0.45)

    # Monumental central gatehouse pylon
    g.fill_stone(-88, 88, -48, 48, 0, 170, seed=612, pal=STONE_MID, course_h=12, block_w=24)

    # Grand semicircular arched gateway facing -Y (lower ~35% will be filled with drifting sand, leaving a bold dark arch portal!)
    g.carve_arch_y(cx=0, y0=-52, y1=18, z_bot=0, z_spring=86, half_w=35)
    g.fill_dark_box(-37, 37, 6, 24, 0, 126, seed=613)
    g.carve_arch_y(cx=0, y0=-52, y1=-38, z_bot=0, z_spring=86, half_w=40)
    g.add_arch_ring_y(cx=0, y0=-53, y1=-44, z_spring=86, r_in=35, r_out=46, seed=614)
    g.fill_stone(-7, 7, -56, -44, 126, 140, seed=615, pal=STONE_LIGHT, ashlar=False)

    # Engaged monumental pilasters framing the archway
    for sgn in (-1, 1):
        px = sgn * 56
        g.fill_stone(px - 15, px + 15, -55, -42, 0, 158, seed=616 + sgn, pal=STONE_LIGHT, course_h=12, block_w=18)
        g.carve_box(px - 8, px + 8, -56, -51, 24, 144)
        g.fill_stone(px - 19, px + 19, -58, -40, 156, 170, seed=618 + sgn, pal=STONE_LIGHT, ashlar=False)

    # Two weathered carved sandstone guardian statues (pedestals half-buried in golden sand!)
    g.add_statue(cx=-58, cy=-64, z0=4, h=86, seed=620)
    g.add_statue(cx=58, cy=-64, z0=4, h=86, seed=625)

    # Ornate entablature & carved relief frieze above the arch
    g.fill_stone(-94, 94, -54, 52, 168, 180, seed=630, pal=STONE_LIGHT, course_h=10, block_w=22)
    g.fill_stone(-86, 86, -50, 48, 180, 204, seed=631, pal=STONE_RELIEF, course_h=10, block_w=18)
    for gx in range(-66, 68, 26):
        g.carve_box(gx - 8, gx + 8, -51, -46, 184, 200)
        g.fill_stone(gx - 4, gx + 4, -49, -45, 187, 197, seed=632 + gx, pal=STONE_LIGHT, ashlar=False)

    # Heavy projecting stepped cornice with dentils
    for dx in range(-90, 92, 12):
        g.fill_stone(dx, dx + 6, -58, -50, 202, 210, seed=640 + dx, pal=STONE_LIGHT, ashlar=False)
    g.fill_stone(-98, 98, -60, 56, 208, 220, seed=641, pal=STONE_LIGHT, course_h=10, block_w=22, erode_edges=0.12)

    # Crumbling upper attic crown
    g.fill_stone(-76, 76, -42, 42, 220, 260, seed=642, pal=STONE_MID, course_h=11, block_w=20)
    g.carve_box(-52, 52, -43, -37, 226, 248)
    g.erode_top_irregular(-80, 80, -46, 46, z_base=260, depth=34, seed=643,
                          bias_fn=lambda x, y: -14.0 * np.clip(np.abs(x) / 76.0, 0.0, 1.0))

    # Half-buried fallen blocks near the wing walls
    g.add_fallen_block(-112, -74, 12, 24, 18, 15, yaw=0.45, tilt=0.2, seed=645)
    g.add_fallen_block(104, -76, 10, 22, 16, 14, yaw=-0.35, tilt=-0.16, seed=646)

    # High golden dunes burying lower ~35% & spilling a sand tongue right through the dark arched doorway!
    def drift_h(X, Y):
        r_sq = (X / 154.0) ** 2 + (Y / 118.0) ** 2
        skirt = np.clip(1.0 - r_sq, 0.0, 1.0) ** 1.15
        bank_l = 96.0 * np.exp(-((X + 104.0) ** 2 / 3200.0 + (Y - 8.0) ** 2 / 3800.0))
        bank_r = 88.0 * np.exp(-((X - 104.0) ** 2 / 3200.0 + (Y + 10.0) ** 2 / 3600.0))
        bank_back = 66.0 * np.exp(-((X / 106.0) ** 2 + ((Y - 54.0) / 42.0) ** 2))
        # Sweeping sand tongue spilling through the doorway threshold (higher at sides, sloping into dark entrance!)
        door_spill = 38.0 * np.exp(-((X / 48.0) ** 2 + ((Y + 56.0) / 44.0) ** 2))
        # Subtle lower threshold right inside the dark arch so portal stays tall, deep, and dramatic
        arch_dip = 1.0 - 0.42 * np.exp(-((X / 24.0) ** 2 + ((Y + 18.0) / 28.0) ** 2))
        front_l = 42.0 * np.exp(-(((X + 58.0) / 48.0) ** 2 + ((Y + 68.0) / 36.0) ** 2))
        front_r = 38.0 * np.exp(-(((X - 60.0) / 46.0) ** 2 + ((Y + 70.0) / 34.0) ** 2))
        return (bank_l + bank_r + bank_back + door_spill * arch_dip + front_l + front_r) * skirt

    g.add_sand_drift(drift_h, seed=650)
    return g


# ---------------------------------------------------------------------------------------
# 3. RUIN PYRAMID (half-buried stepped sandstone pyramid swallowed by golden dune sand)
# ---------------------------------------------------------------------------------------
def ruin_pyramid() -> RuinGrid:
    # Build full stepped ziggurat sunken ~36v down so the entire lower half is buried in shifting dunes!
    src = RuinGrid(210, 210, 232)
    src.fill_stone(-92, 92, -92, 92, 0, 52, seed=701, pal=STONE_MID, course_h=11, block_w=22)
    src.fill_stone(-96, 96, -96, 96, 50, 60, seed=702, pal=STONE_LIGHT, course_h=8, block_w=20, erode_edges=0.10)

    tiers = [
        (82, 60, 84),
        (72, 84, 108),
        (62, 108, 130),
        (52, 130, 152),
        (42, 152, 174),
        (32, 174, 196),
        (23, 196, 218),
    ]
    for idx, (hw, z0, z1) in enumerate(tiers):
        pal = STONE_LIGHT if idx % 2 == 1 else STONE_MID
        src.fill_stone(-hw, hw, -hw, hw, z0, z1, seed=710 + idx, pal=pal, course_h=10, block_w=20, erode_edges=0.09)
        if hw >= 42:
            src.carve_box(-hw + 14, hw - 14, -hw - 1, -hw + 3, z0 + 4, z1 - 5)
            src.carve_box(hw - 3, hw + 1, -hw + 14, hw - 14, z0 + 4, z1 - 5)

    src.erode_top_irregular(-26, 26, -26, 26, z_base=218, depth=14, seed=725)
    src.carve_box(32, 66, -66, -30, 112, 138)

    # Central worn staircase climbing out of the sand up to the mid-upper shrine doorway
    for s in range(13):
        sz0 = s * 6
        sz1 = sz0 + 8
        sy0 = -106 + s * 4.2
        sy1 = -44
        src.fill_stone(-20, 20, sy0, sy1, sz0, sz1, seed=730 + s, pal=STONE_LIGHT, course_h=6, block_w=16)
    for sgn in (-1, 1):
        bx = sgn * 24
        for s in range(11):
            src.fill_stone(bx - 5, bx + 5, -104 + s * 4.8, -50, 0, 14 + s * 6, seed=745 + s, pal=STONE_MID, course_h=8, block_w=14)

    # Dark recessed shrine portal emerging right above the sand drift
    src.fill_stone(-26, 26, -86, -66, 72, 128, seed=750, pal=STONE_LIGHT, course_h=10, block_w=16)
    src.carve_box(-14, 14, -88, -64, 74, 116)
    src.fill_dark_box(-14, 14, -72, -62, 74, 116, seed=751)
    src.fill_stone(-28, 28, -90, -68, 118, 130, seed=752, pal=STONE_LIGHT, ashlar=False)

    # Sink pyramid down by 42 voxels (with a subtle 3.5 deg settling tilt!)
    g = tilt_and_sink(src, dst_shape=(268, 268, 206), screen_tilt_deg=3.5, pitch_deg=-2.0,
                      sink_z=42.0, shift_xy=(0.0, 0.0), pivot_z=100.0)
    del src

    g.add_fallen_block(82, -78, 8, 22, 16, 14, yaw=0.55, tilt=0.25, seed=755)

    # Massive sweeping golden dune swallowing the entire lower half and climbing high up the windward side!
    def drift_h(X, Y):
        r_sq = (X / 130.0) ** 2 + (Y / 130.0) ** 2
        skirt = np.clip(1.0 - r_sq, 0.0, 1.0) ** 1.12
        # High windward dune crest climbing halfway up the left/back pyramid steps!
        windward = 114.0 * np.exp(-((X + 58.0) ** 2 / 4200.0 + (Y - 40.0) ** 2 / 4600.0))
        # Secondary high sand ridge engulfing right & lower-front terraces
        right_dune = 84.0 * np.exp(-((X - 66.0) ** 2 / 3400.0 + (Y + 34.0) ** 2 / 3800.0))
        front_bank = 62.0 * np.exp(-((X + 42.0) ** 2 / 3600.0 + (Y + 62.0) ** 2 / 2800.0))
        # Sweeping sand blanket wrapping around the lower half (dipping slightly at the upper shrine entrance)
        shrine_clear = 1.0 - 0.35 * np.exp(-((X / 28.0) ** 2 + ((Y + 62.0) / 30.0) ** 2))
        base_blanket = 52.0 * np.exp(-((X / 102.0) ** 2 + (Y / 102.0) ** 2)) * shrine_clear
        return (windward + right_dune + front_bank + base_blanket) * skirt

    g.add_sand_drift(drift_h, seed=760)
    return g


# ---------------------------------------------------------------------------------------
# 4. RUIN COLONNADE (FALLEN OVER & half-buried at ~32 deg — toppled columns, pediment & wall!)
# ---------------------------------------------------------------------------------------
def ruin_colonnade() -> RuinGrid:
    # Build upright classical desert colonnade + triangular broken pediment + wall, then topple ~32 deg!
    src = RuinGrid(236, 176, 228)

    # Flagstone podium base (will tilt sideways into the sand!)
    src.fill_stone(-104, 104, -54, 54, 0, 18, seed=801, pal=STONE_MID, course_h=10, block_w=24)

    # Fractured carved back wall with recessed niches
    src.fill_stone(-96, 86, 24, 46, 16, 108, seed=805, pal=STONE_MID, course_h=11, block_w=22)
    for wx in (-66, -22, 22, 62):
        src.carve_box(wx - 13, wx + 13, 23, 29, 28, 80)
    src.erode_top_irregular(-98, 88, 22, 48, z_base=106, depth=44, seed=806,
                            bias_fn=lambda x, y: -(x + 16.0) * 0.25)

    # 3 intact tall fluted columns supporting a grand broken entablature & triangular pediment + 1 broken column
    src.add_pillar(cx=-72, cy=-20, z0=16, z1=158, r=13.5, seed=811, capital=True, broken_top=False)
    src.add_pillar(cx=-14, cy=-20, z0=16, z1=158, r=13.5, seed=812, capital=True, broken_top=False)
    src.add_pillar(cx=44, cy=-20, z0=16, z1=158, r=13.5, seed=813, capital=True, broken_top=False)
    src.add_pillar(cx=90, cy=-16, z0=16, z1=96, r=13.0, seed=814, capital=False, broken_top=True)

    # Carved architrave & stepped cornice lintel across the 3 columns
    src.fill_stone(-94, 66, -38, -2, 158, 178, seed=820, pal=STONE_MID, course_h=10, block_w=24, erode_edges=0.10)
    src.fill_stone(-98, 70, -42, 2, 178, 190, seed=821, pal=STONE_LIGHT, course_h=8, block_w=22, erode_edges=0.14)
    # Stepped triangular broken pediment crowning the colonnade!
    for step in range(5):
        hw = 78 - step * 14
        sz0 = 190 + step * 7
        src.fill_stone(-14 - hw, -14 + hw, -38, -4, sz0, sz0 + 8, seed=822 + step, pal=STONE_LIGHT, course_h=8, block_w=20, erode_edges=0.12)
    # Fracture off the right side of the pediment & entablature dramatically!
    src.erode_top_irregular(-100, 74, -44, 4, z_base=224, depth=42, seed=829,
                            bias_fn=lambda x, y: -38.0 * np.clip((x - 10.0) / 52.0, 0.0, 1.0))

    # TOPPLE THE ENTIRE COLONNADE AT ~32 DEGREES sideways & sink its fallen lower half into the sand!
    g = tilt_and_sink(src, dst_shape=(296, 248, 224), screen_tilt_deg=31.0, pitch_deg=6.0,
                      sink_z=34.0, shift_xy=(-6.0, 4.0), pivot_z=92.0)
    del src

    # Extra snapped fluted column shaft rolled onto the foreground dune + broken pediment blocks!
    g.add_fallen_column(cx=68, cy=-52, z0=18, length=74, r=12.5, yaw=0.62, pitch=0.22, seed=831)
    g.add_fallen_block(-64, -64, 10, 28, 18, 15, yaw=0.42, tilt=0.30, seed=832)
    g.add_fallen_block(24, -70, 8, 22, 16, 13, yaw=-0.35, tilt=-0.22, seed=833)

    # Sweeping golden dune sand burying the lower half while clearly revealing the tilted columns & pediment!
    def drift_h(X, Y):
        r_sq = (X / 144.0) ** 2 + (Y / 116.0) ** 2
        skirt = np.clip(1.0 - r_sq, 0.0, 1.0) ** 1.15
        # High dune crest piled behind/left, sweeping lower across the tilted front column shafts
        bank_l = 66.0 * np.exp(-((X + 74.0) ** 2 / 3400.0 + (Y - 6.0) ** 2 / 3400.0))
        bank_r = 48.0 * np.exp(-((X - 72.0) ** 2 / 3400.0 + (Y - 22.0) ** 2 / 3200.0))
        bank_back = 58.0 * np.exp(-((X / 96.0) ** 2 + ((Y - 48.0) / 40.0) ** 2))
        front_roll = 26.0 * np.exp(-(((X - 10.0) / 86.0) ** 2 + ((Y + 52.0) / 36.0) ** 2))
        return (bank_l + bank_r + bank_back + front_roll) * skirt

    g.add_sand_drift(drift_h, seed=840)
    return g


# ---------------------------------------------------------------------------------------
# 5. RUIN FALLEN SHRINE (NEW! Carved sandstone shrine/obelisk toppled at ~38 deg & half-buried)
# ---------------------------------------------------------------------------------------
def ruin_fallen_shrine() -> RuinGrid:
    # Build tall carved ancient desert shrine-tower / truncated obelisk upright, then topple ~38 deg!
    src = RuinGrid(176, 176, 276)

    # Stepped shrine plinth
    src.fill_stone(-64, 64, -64, 64, 0, 28, seed=901, pal=STONE_MID, course_h=10, block_w=20)

    # Gently battered square shrine shaft (tapers inward slightly as it rises like an ancient temple pylon/obelisk!)
    shaft_steps = [
        (56, 28, 72),
        (52, 72, 118),
        (48, 118, 166),
        (44, 166, 206),
    ]
    for idx, (hw, z0, z1) in enumerate(shaft_steps):
        src.fill_stone(-hw, hw, -hw, hw, z0, z1, seed=902 + idx, pal=STONE_MID, course_h=11, block_w=20)
        # Carved recessed relief panels on all 4 sides
        if z1 - z0 >= 36:
            src.carve_box(-hw + 14, hw - 14, -hw - 1, -hw + 5, z0 + 6, z1 - 6)
            src.carve_box(hw - 5, hw + 1, -hw + 14, hw - 14, z0 + 6, z1 - 6)
            src.carve_box(-hw + 14, hw - 14, hw - 5, hw + 1, z0 + 6, z1 - 6)
            src.carve_box(-hw - 1, -hw + 5, -hw + 14, hw - 14, z0 + 6, z1 - 6)
            # Carved horizontal relief band & central glyph emblem inside the lit -Y panel
            src.fill_stone(-hw + 22, hw - 22, -hw + 2, -hw + 6, z0 + 14, z1 - 14, seed=910 + idx, pal=STONE_RELIEF, ashlar=False)
            src.fill_stone(-10, 10, -hw, -hw + 5, (z0 + z1) * 0.5 - 8, (z0 + z1) * 0.5 + 8, seed=915 + idx, pal=STONE_LIGHT, ashlar=False)

    # Dark recessed sanctuary doorway on the front (-Y) face (will emerge half-submerged at a dramatic 38 deg tilt!)
    src.carve_box(-18, 18, -58, -24, 34, 116)
    src.fill_dark_box(-18, 18, -36, -24, 34, 116, seed=920)
    # Carved stepped doorway lintel & flanking jambs
    src.fill_stone(-28, 28, -60, -48, 114, 128, seed=921, pal=STONE_LIGHT, course_h=8, block_w=16)
    src.fill_stone(-26, -18, -58, -48, 34, 116, seed=922, pal=STONE_LIGHT, course_h=10, block_w=14)
    src.fill_stone(18, 26, -58, -48, 34, 116, seed=923, pal=STONE_LIGHT, course_h=10, block_w=14)

    # Ornate winged cornice & dentils near the top (z = 204..226)
    for d in range(-44, 46, 12):
        src.fill_stone(d, d + 6, -52, 52, 204, 212, seed=925 + d, pal=STONE_LIGHT, ashlar=False)
        src.fill_stone(-52, 52, d, d + 6, 204, 212, seed=926 + d, pal=STONE_LIGHT, ashlar=False)
    src.fill_stone(-54, 54, -54, 54, 212, 224, seed=927, pal=STONE_LIGHT, course_h=8, block_w=18, erode_edges=0.14)

    # Stepped obelisk-shrine pyramidion roof cap (partially broken off!)
    for step in range(4):
        hw = 40 - step * 8
        sz0 = 224 + step * 11
        src.fill_stone(-hw, hw, -hw, hw, sz0, sz0 + 12, seed=930 + step, pal=STONE_LIGHT if step % 2 == 0 else STONE_MID, course_h=10, block_w=16, erode_edges=0.14)
    # Fracture off one side of the pyramidion cap cleanly
    src.erode_top_irregular(-46, 46, -46, 46, z_base=264, depth=38, seed=938,
                            bias_fn=lambda x, y: -24.0 * np.clip((x - 4.0) / 36.0, 0.0, 1.0))

    # TOPPLE THE SHRINE ONTO ITS SIDE AT ~38 DEGREES & sink bottom half cleanly into the sand!
    g = tilt_and_sink(src, dst_shape=(284, 268, 224), screen_tilt_deg=-38.0, pitch_deg=8.0,
                      sink_z=52.0, shift_xy=(-14.0, 4.0), pivot_z=108.0)
    del src

    # Broken roof & cornice blocks tumbled downhill from the toppled shrine cap, half-buried in sand!
    g.add_fallen_block(78, 34, 16, 28, 24, 18, yaw=0.45, tilt=0.35, seed=941)
    g.add_fallen_block(94, -12, 10, 22, 18, 15, yaw=-0.4, tilt=-0.28, seed=942)
    g.add_fallen_block(52, -62, 10, 24, 16, 14, yaw=0.72, tilt=0.22, seed=943)
    g.add_fallen_block(-74, -52, 12, 22, 18, 14, yaw=-0.55, tilt=0.18, seed=944)

    # Sweeping golden dune sand half-burying the toppled shrine while showing the tilted doorway & relief panels!
    def drift_h(X, Y):
        r_sq = (X / 138.0) ** 2 + (Y / 128.0) ** 2
        skirt = np.clip(1.0 - r_sq, 0.0, 1.0) ** 1.15
        bank_l = 78.0 * np.exp(-((X + 64.0) ** 2 / 3600.0 + (Y - 18.0) ** 2 / 3800.0))
        bank_r = 56.0 * np.exp(-((X - 62.0) ** 2 / 3400.0 + (Y + 14.0) ** 2 / 3200.0))
        bank_front = 30.0 * np.exp(-((X + 14.0) ** 2 / 4000.0 + (Y + 62.0) ** 2 / 2400.0))
        apron = 24.0 * np.exp(-((X / 104.0) ** 2 + (Y / 98.0) ** 2))
        return (bank_l + bank_r + bank_front + apron) * skirt

    g.add_sand_drift(drift_h, seed=950)
    return g


# ---------------------------------------------------------------------------------------
# Model registry: name -> (builder, render_frame (w, h), base_from_bottom)
# ---------------------------------------------------------------------------------------
MODELS = {
    "ruin_tower": (ruin_tower, (528, 512), 166),
    "ruin_arch_gate": (ruin_arch_gate, (576, 544), 174),
    "ruin_pyramid": (ruin_pyramid, (528, 480), 166),
    "ruin_colonnade": (ruin_colonnade, (544, 480), 162),
    "ruin_fallen_shrine": (ruin_fallen_shrine, (544, 480), 166),
}


# ---------------------------------------------------------------------------------------
# Cycles rendering & shelf packing
# ---------------------------------------------------------------------------------------
def _render_model(grid: RuinGrid, frame: tuple[int, int], base: int, path: str, samples: int, ss: int) -> tuple[np.ndarray, int]:
    import common as C
    from hero_v6.render_engine import build_blender_mesh

    scene = C.reset()
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    C.camera(frame[0], frame[1], base_from_bottom=base, ss=ss)
    C.lights()
    grid.despeckle()
    hv, _, _ = grid.height_voxels()
    root, _objs, _vs, quads = build_blender_mesh(grid, target_world_height=hv * VOX_SIZE, canonical_height=hv)
    root.rotation_euler = (0.0, 0.0, 0.0)
    C.render(path)
    img = C.load_rgba(path)
    if ss > 1:
        img = C.downsample(img, ss)
    return img, quads


def _pack_sheet(rendered: list[tuple[str, np.ndarray, int]], out_png: str, out_json: str, max_sheet_w: int = 12):
    import common as C

    items = []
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

    # Shelf packing, tallest first (exact swamp_flora_sheet.py schema)
    items.sort(key=lambda it: (-math.ceil(it[1].shape[0] / CELL), -math.ceil(it[1].shape[1] / CELL)))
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
    print(f"saved desert_ruins sheet {sheet_w_px}x{sheet_h_px} frames={len(frames)}", flush=True)


# ---------------------------------------------------------------------------------------
# Combined review montage (<= 1600 px wide, reading directly from packed PNG + JSON sheets)
# ---------------------------------------------------------------------------------------
def _srgb(h: str) -> np.ndarray:
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (1, 3, 5)], dtype=np.float32)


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


def _extract_sheet_sprites(sheet_png: str, sheet_json: str, order: list[str]):
    import common as C
    sheet = C.load_rgba(sheet_png)
    with open(sheet_json, encoding="utf-8") as fh:
        meta = json.load(fh)
    cell = meta["cell"]
    out = []
    for name in order:
        if name not in meta["frames"]:
            continue
        f = meta["frames"][name]
        cx, cy = f["cell"]
        tw, th = f["size"]
        gx, gy = f["ground"]
        tile = sheet[cy * cell:(cy + th) * cell, cx * cell:(cx + tw) * cell]
        a = tile[..., 3] > 0.03
        ys, xs = np.where(a)
        if len(ys) == 0:
            continue
        y0, y1, x0, x1 = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
        crop = tile[y0:y1, x0:x1]
        out.append((name.upper(), crop, int(gy - y0), int(y1 - gy), int(gx - x0)))
    return out


def _downsample_half(img: np.ndarray, scale: float) -> np.ndarray:
    h, w = img.shape[:2]
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    yi = np.clip((np.arange(nh) * h / nh).astype(np.int32), 0, h - 1)
    xi = np.clip((np.arange(nw) * w / nw).astype(np.int32), 0, w - 1)
    return img[yi][:, xi]


def make_montage():
    import common as C
    from meadow_neon_v2.animals.render_animals import draw_text_centered

    flora_png = os.path.join(OUT_DIR, "desert_flora.png")
    flora_json = os.path.join(OUT_DIR, "desert_flora.json")
    ruins_png = os.path.join(OUT_DIR, "desert_ruins.png")
    ruins_json = os.path.join(OUT_DIR, "desert_ruins.json")

    flora_order = [
        "palm_tall_a", "palm_tall_b", "palm_lean", "palm_short",
        "saguaro_a", "saguaro_b", "barrel_cactus_a", "barrel_cactus_b",
        "prickly_pear_a", "prickly_pear_b", "desert_scrub_a", "desert_scrub_b",
        "sandstone_outcrop_a", "sandstone_outcrop_b",
    ]
    ruins_order = ["ruin_tower", "ruin_arch_gate", "ruin_pyramid", "ruin_colonnade", "ruin_fallen_shrine"]

    flora_items = _extract_sheet_sprites(flora_png, flora_json, flora_order) if os.path.exists(flora_json) else []
    ruins_items = _extract_sheet_sprites(ruins_png, ruins_json, ruins_order) if os.path.exists(ruins_json) else []
    hero = _load_hero_ref()

    W = 1560
    SCALE = 0.72
    GAP = 22
    BG = _srgb("#e6bd7c")      # warm sunlit golden SHORE_SAND background matching terrain.png row 15!
    BAR = _srgb("#3b2612")     # dark warm sandstone label bar
    LINE = _srgb("#a87e42")    # subtle ground-line reference
    TXT = _srgb("#f8ecd4")

    def scale_entry(e):
        label, img, ab, bl, gx = e
        simg = _downsample_half(img, SCALE)
        return (label, simg, int(round(ab * SCALE)), int(round(bl * SCALE)), int(round(gx * SCALE)))

    hero_s = None
    if hero is not None:
        himg, hab, hbl = hero
        shimg = _downsample_half(himg, SCALE)
        hero_s = ("HERO", shimg, int(round(hab * SCALE)), int(round(hbl * SCALE)), shimg.shape[1] // 2)

    sections = []
    if flora_items:
        palms = [scale_entry(e) for e in flora_items[:4]]
        cacti_scrub = [scale_entry(e) for e in flora_items[4:12]]
        outcrops = [scale_entry(e) for e in flora_items[12:]]
        sections.append(("DESERT PALMS (0.72X SHEET SCALE)", palms))
        sections.append(("CACTI AND DESERT SCRUB (0.72X SHEET SCALE)", cacti_scrub))
        sections.append(("LAYERED TERRACOTTA OUTCROPS (0.72X SHEET SCALE)", outcrops))
    if ruins_items:
        sections.append(("SUNKEN AND FALLEN SANDSTONE RUINS (0.72X SHEET SCALE)", [scale_entry(e) for e in ruins_items]))

    packed_sections = []
    total_h = 20
    for title, items in sections:
        rows, cur, cur_w = [], [], 0
        h_w = (hero_s[1].shape[1] + GAP) if hero_s else 0
        for it in items:
            iw = max(it[1].shape[1], 110)
            if cur and h_w + cur_w + iw + GAP * 2 > W:
                rows.append(cur)
                cur, cur_w = [], 0
            cur.append(it)
            cur_w += iw + GAP
        if cur:
            rows.append(cur)
        row_meta = []
        total_h += 38
        for r in rows:
            row_all = ([hero_s] if hero_s else []) + r
            max_ab = max(e[2] for e in row_all)
            max_bl = max(e[3] for e in row_all)
            rh = max_ab + max_bl + 42
            row_meta.append((row_all, max_ab, rh))
            total_h += rh + 14
        packed_sections.append((title, row_meta))

    canvas = np.zeros((total_h, W, 4), dtype=np.float32)
    canvas[..., :3] = BG
    canvas[..., 3] = 1.0

    y = 14
    for title, row_meta in packed_sections:
        canvas[y:y + 30, 12:W - 12, :3] = BAR
        draw_text_centered(canvas, title, W // 2, y + 7, scale=2, color=tuple(TXT))
        y += 38
        for row_all, max_ab, rh in row_meta:
            gline = y + 10 + max_ab
            canvas[gline:gline + 1, 16:W - 16, :3] = LINE
            x = 22
            for label, img, ab, bl, gx in row_all:
                ih, iw = img.shape[:2]
                slot_w = max(iw, 110)
                px = x + (slot_w - iw) // 2
                py = gline - ab
                dst = canvas[py:py + ih, px:px + iw]
                a = img[..., 3:4]
                dst[..., :3] = img[..., :3] * a + dst[..., :3] * (1.0 - a)
                ly = y + rh - 24
                canvas[ly:ly + 20, x:x + slot_w, :3] = BAR
                draw_text_centered(canvas, label, x + slot_w // 2, ly + 4, scale=1, color=tuple(TXT))
                x += slot_w + GAP
            y += rh + 14

    os.makedirs(os.path.dirname(MONTAGE_PATH), exist_ok=True)
    C.save_rgba(canvas, MONTAGE_PATH)
    print(f"saved montage {W}x{total_h} -> {MONTAGE_PATH}", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    tier = 1
    samples_override = None
    only = None
    montage_only = False
    for a in argv:
        if a.startswith("--tier="):
            tier = int(a.split("=", 1)[1])
        elif a.startswith("--samples="):
            samples_override = int(a.split("=", 1)[1])
        elif a.startswith("--only="):
            only = a.split("=", 1)[1].split(",")
        elif a == "--montage-only":
            montage_only = True

    if tier == 3:
        samples, ss = 128, 2
    else:
        samples, ss = 14, 1
    if samples_override is not None:
        samples = samples_override

    t_total = time.perf_counter()
    if not montage_only:
        names = [n for n in (only or list(MODELS)) if n in MODELS]
        rendered = []
        with tempfile.TemporaryDirectory(prefix="desert_ruins_") as tmpdir:
            for name in names:
                builder, frame, base = MODELS[name]
                t0 = time.perf_counter()
                g = builder()
                t1 = time.perf_counter()
                hv, _, _ = g.height_voxels()
                vox_cnt = g.count()
                tmp_png = os.path.join(tmpdir, f"{name}.png")
                img, quads = _render_model(g, frame, base, tmp_png, samples, ss)
                t2 = time.perf_counter()
                rendered.append((name, img, base))
                print(f"saved {name}: voxels={vox_cnt} height={hv}v ({hv / HERO_VOX:.2f} heroes) quads={quads} "
                      f"Time build={t1 - t0:.1f}s render={t2 - t1:.1f}s", flush=True)
                del g
                gc.collect()

        out_png = os.path.join(OUT_DIR, "desert_ruins.png")
        out_json = os.path.join(OUT_DIR, "desert_ruins.json")
        _pack_sheet(rendered, out_png, out_json, max_sheet_w=12)

    make_montage()
    print(f"Time total={time.perf_counter() - t_total:.1f}s", flush=True)


if __name__ == "__main__":
    main()
