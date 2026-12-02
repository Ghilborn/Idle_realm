"""Vibrant Fantasy Pastoral Meadow Grass — Serpent-Detail Procedural Voxel Asset Builder.

Sculpts and renders 28 redesigned meadow grass tiles at Ophidian/Serpent voxel detail
(VOX_SIZE = 1.0 / 84.0 ~= 0.0119u/vox, 84x84 footprint per 1.0u x 1.0u isometric tile),
plus a 2x/1:1 labeled Asset Sheet and a 5x5 tiled Before-vs-After comparison with the
Ophidian Warrior composited at exact 1:1 world scale.

Categories (28 tiles total):
    1. turf    (4): Seamlessly tiling base turf diamonds (torus-periodic moss, loam, clover)
    2. plain   (6): Lush ankle-high curved grass tufts (6-14v), clover cushions & mossy pebbles
    3. flowers (6): Vibrant pastoral wildflower drifts (Buttercup, Daisy, Poppy, Violet, Bluebell, Mixed)
    4. sparse  (4): Organic clustered edge tufts & mossy pebbles for paths/roads/shores
    5. short   (4): Dense velvety short grazed lawn (3-7v) with sunlit warmth & white clover specks
    6. long    (4): Tall waving shin-high meadow plumes (14-28v) with wheat-gold seedheads

Outputs in a:/IdleRealm/build/mockups/meadow_grass/ (NEVER touches assets/rendered/):
    - tiles/<tile_id>.png                 (native 128x128 RGBA A 2.0 renders)
    - meadow_grass_asset_sheet.png        (2x display cells + 1:1 native bottom strip)
    - meadow_grass_tiled_comparison.png   (5x5 Before vs After at 1:1 & 2x zoom + Ophidian Warrior)

Usage:
    A:/Tools/blender/blender.exe -b --python tools/blender/meadow_grass/build_meadow_grass.py -- --art-scale=2
    A:/Tools/blender/blender.exe -b --python tools/blender/meadow_grass/build_meadow_grass.py -- --art-scale=2 --fast
    A:/Tools/blender/blender.exe -b --python tools/blender/meadow_grass/build_meadow_grass.py -- --art-scale=2 --only=flowers
    A:/Tools/blender/blender.exe -b --python tools/blender/meadow_grass/build_meadow_grass.py -- --art-scale=2 --smoke
    A:/Tools/blender/blender.exe -b --python tools/blender/meadow_grass/build_meadow_grass.py -- --art-scale=2 --compose-only
"""

from __future__ import annotations

import math
import os
import sys
import time
import numpy as np

# Ensure KIT_ART_SCALE=2 before importing common
os.environ.setdefault("KIT_ART_SCALE", "2")

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_REPO_ROOT = os.path.dirname(os.path.dirname(_BLENDER_DIR))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy
import mathutils

import common as C
from hero_v6.sdf_core import (
    VoxelCanvas,
    hex_to_lin,
    lin_to_srgb,
    sd_ellipsoid,
    sd_rotated_ellipsoid,
    sd_sphere,
    smin,
    face_neighbor_count,
    box_sum_3d,
    gaussian_smooth_3d,
)
from meadow_neon_v2.animals.render_animals import (
    draw_text,
    draw_text_centered,
)

# -----------------------------------------------------------------------------
# Canonical Voxel & Output Constants
# -----------------------------------------------------------------------------

TILE_VOX = 84
VOX_SIZE = 1.0 / float(TILE_VOX)  # 0.01190476u/vox (~84 vox/u, matching Ophidian 0.012u/vox)

OUT_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "meadow_grass")
TILES_DIR = os.path.join(OUT_DIR, "tiles")

LIVE_TERRAIN_PATH = os.path.join(_REPO_ROOT, "assets", "rendered", "terrain.png")
LIVE_GRASS_PATH = os.path.join(_REPO_ROOT, "assets", "rendered", "grass.png")
OPHIDIAN_SE_PATH = os.path.join(_REPO_ROOT, "build", "mockups", "desert", "ophidian_warrior_se.png")

DEFAULT_SAMPLES = 16

# Meadow Material IDs
MAT_TURF_SOIL = 1
MAT_GRASS = 2
MAT_CLOVER = 3
MAT_PETAL = 4
MAT_PEBBLE = 5
MAT_SEEDHEAD = 6

# Exact 1:1:1 Cubic Voxel Face Definitions (counter-clockwise outward winding)
_FACE_DEFS = [
    (( 1,  0,  0), (( 0.5, -0.5, -0.5), ( 0.5,  0.5, -0.5), ( 0.5,  0.5,  0.5), ( 0.5, -0.5,  0.5))),
    ((-1,  0,  0), ((-0.5, -0.5, -0.5), (-0.5, -0.5,  0.5), (-0.5,  0.5,  0.5), (-0.5,  0.5, -0.5))),
    (( 0,  1,  0), ((-0.5,  0.5, -0.5), (-0.5,  0.5,  0.5), ( 0.5,  0.5,  0.5), ( 0.5,  0.5, -0.5))),
    (( 0, -1,  0), ((-0.5, -0.5, -0.5), ( 0.5, -0.5, -0.5), ( 0.5, -0.5,  0.5), (-0.5, -0.5,  0.5))),
    (( 0,  0,  1), ((-0.5, -0.5,  0.5), ( 0.5, -0.5,  0.5), ( 0.5,  0.5,  0.5), (-0.5,  0.5,  0.5))),
    (( 0,  0, -1), ((-0.5, -0.5, -0.5), (-0.5,  0.5, -0.5), ( 0.5,  0.5, -0.5), ( 0.5, -0.5, -0.5))),
]

_MEADOW_MAT_SPECS = {
    MAT_TURF_SOIL: {
        "name": "Meadow_TurfSoil",
        "roughness": 0.88,
        "metallic": 0.0,
        "specular": 0.20,
        "sss_weight": 0.06,
        "sss_scale": 0.005,
        "sss_radius": (0.40, 0.85, 0.25),
    },
    MAT_GRASS: {
        "name": "Meadow_GrassBlade",
        "roughness": 0.56,
        "metallic": 0.0,
        "specular": 0.36,
        "sss_weight": 0.18,
        "sss_scale": 0.008,
        "sss_radius": (0.48, 1.00, 0.22),
    },
    MAT_CLOVER: {
        "name": "Meadow_Clover",
        "roughness": 0.62,
        "metallic": 0.0,
        "specular": 0.34,
        "sss_weight": 0.15,
        "sss_scale": 0.007,
        "sss_radius": (0.35, 1.00, 0.26),
    },
    MAT_PETAL: {
        "name": "Meadow_FlowerPetal",
        "roughness": 0.44,
        "metallic": 0.0,
        "specular": 0.42,
        "sss_weight": 0.22,
        "sss_scale": 0.008,
        "sss_radius": (1.00, 0.86, 0.55),
    },
    MAT_PEBBLE: {
        "name": "Meadow_MossyPebble",
        "roughness": 0.72,
        "metallic": 0.0,
        "specular": 0.30,
    },
    MAT_SEEDHEAD: {
        "name": "Meadow_Seedhead",
        "roughness": 0.64,
        "metallic": 0.0,
        "specular": 0.32,
        "sss_weight": 0.14,
        "sss_scale": 0.007,
        "sss_radius": (1.00, 0.85, 0.32),
    },
}

# -----------------------------------------------------------------------------
# Vibrant Fantasy Pastoral Palettes (Preconverted Linear RGB Arrays)
# -----------------------------------------------------------------------------

def _pal(hexes: list[str]) -> np.ndarray:
    return np.stack([hex_to_lin(h) for h in hexes], axis=0).astype(np.float32)


SOIL_PAL = _pal(["#2b2419", "#3c3221", "#4e412b", "#615236"])
ROOT_MOSS_PAL = _pal(["#193818", "#234d1d", "#2f6322"])
BLADE_SUNLIT_PAL = _pal(["#3c7824", "#52962a", "#72b532", "#9ad13f", "#c2e354"])
BLADE_FULL_PAL = _pal([
    "#193818", "#234d1d", "#2f6322", "#3c7824",
    "#52962a", "#72b532", "#9ad13f", "#c2e354",
])
CLOVER_PAL = _pal(["#225926", "#327d32", "#4ba344", "#6bc259"])
PEBBLE_PAL = _pal(["#5c5850", "#7a756b", "#9c968a", "#bab4a8"])
SEEDHEAD_PAL = _pal(["#a87e24", "#cfa032", "#e8c454", "#fae282"])

FLOWER_SPECS = {
    "buttercup": {
        "label": "BUTTERCUP GOLD",
        "petals": _pal(["#e6ac17", "#ffd230", "#fff078"]),
        "center": hex_to_lin("#b86b14"),
        "style": "cup",
        "n_petals": 5,
    },
    "daisy": {
        "label": "SNOW DAISY",
        "petals": _pal(["#d8ded0", "#f2f5eb", "#ffffff"]),
        "center": hex_to_lin("#f5be20"),
        "style": "star",
        "n_petals": 5,
    },
    "poppy": {
        "label": "SCARLET POPPY",
        "petals": _pal(["#a81b1b", "#de2c26", "#ff594a"]),
        "center": hex_to_lin("#241714"),
        "style": "broad",
        "n_petals": 4,
    },
    "violet": {
        "label": "WILD VIOLET",
        "petals": _pal(["#5d2aa8", "#8448d9", "#b380ff"]),
        "center": hex_to_lin("#ffe052"),
        "style": "cup",
        "n_petals": 5,
    },
    "bluebell": {
        "label": "MEADOW BLUEBELL",
        "petals": _pal(["#2962bf", "#4c90eb", "#8ac2ff"]),
        "center": hex_to_lin("#fff5a8"),
        "style": "bell",
        "n_petals": 4,
    },
}


def sample_palette(pal: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Linearly interpolate a (K, 3) linear-RGB palette at scalar/array t in [0, 1]."""
    tc = np.clip(np.asarray(t, dtype=np.float32), np.float32(0.0), np.float32(1.0))
    n = pal.shape[0] - 1
    scaled = tc * np.float32(n)
    idx0 = np.floor(scaled).astype(np.int32)
    idx1 = np.minimum(idx0 + 1, n)
    frac = (scaled - idx0.astype(np.float32))[..., None]
    return (pal[idx0] * (np.float32(1.0) - frac) + pal[idx1] * frac).astype(np.float32)


# -----------------------------------------------------------------------------
# Pure-NumPy Torus-Periodic 2D Value & Cellular Noise (100% Seamless Tiling)
# -----------------------------------------------------------------------------

def _periodic_value_noise_2d(u: np.ndarray, v: np.ndarray, freq: int, seed: int) -> np.ndarray:
    """Smooth C1 torus-periodic 2D value noise on u, v in [0, 1) with integer frequency."""
    rng = np.random.default_rng(seed)
    grid = rng.random((freq, freq), dtype=np.float32)
    su = (u * float(freq)) % float(freq)
    sv = (v * float(freq)) % float(freq)
    iu0 = np.floor(su).astype(np.int32) % freq
    iv0 = np.floor(sv).astype(np.int32) % freq
    iu1 = (iu0 + 1) % freq
    iv1 = (iv0 + 1) % freq
    fu = su - np.floor(su)
    fv = sv - np.floor(sv)
    # Quintic smoothstep for zero grid artifacts
    wu = fu * fu * fu * (fu * (fu * np.float32(6.0) - np.float32(15.0)) + np.float32(10.0))
    wv = fv * fv * fv * (fv * (fv * np.float32(6.0) - np.float32(15.0)) + np.float32(10.0))

    c00 = grid[iu0, iv0]
    c10 = grid[iu1, iv0]
    c01 = grid[iu0, iv1]
    c11 = grid[iu1, iv1]
    c0 = c00 * (np.float32(1.0) - wu) + c10 * wu
    c1 = c01 * (np.float32(1.0) - wu) + c11 * wu
    return (c0 * (np.float32(1.0) - wv) + c1 * wv).astype(np.float32)


def periodic_fbm_2d(u: np.ndarray, v: np.ndarray, freqs=(3, 6, 12, 24), weights=(0.45, 0.28, 0.17, 0.10), seed: int = 101) -> np.ndarray:
    """Multi-octave torus-periodic FBM in [0, 1]."""
    acc = np.zeros_like(u, dtype=np.float32)
    wsum = 0.0
    for idx, (f, w) in enumerate(zip(freqs, weights)):
        acc += np.float32(w) * _periodic_value_noise_2d(u, v, int(f), seed + idx * 7919)
        wsum += float(w)
    return (acc / np.float32(max(wsum, 1e-6))).astype(np.float32)


def periodic_voronoi_2d(u: np.ndarray, v: np.ndarray, n_pts: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Torus-periodic Voronoi (distance to nearest cell center, cell random value) on [0,1)^2."""
    rng = np.random.default_rng(seed)
    # Stratified jittered grid for organic clump distribution without harsh clumping
    side = max(2, int(round(math.sqrt(n_pts))))
    gx, gy = np.meshgrid(np.arange(side), np.arange(side), indexing="ij")
    px = (gx.ravel() + 0.18 + 0.64 * rng.random(side * side)) / float(side)
    py = (gy.ravel() + 0.18 + 0.64 * rng.random(side * side)) / float(side)
    vals = rng.random(side * side, dtype=np.float32)

    u_flat = u.ravel().astype(np.float32)
    v_flat = v.ravel().astype(np.float32)
    # Compute wrapped Manhattan/Euclidean distance in chunks for low RAM
    min_d2 = np.full(u_flat.shape, np.float32(1e9), dtype=np.float32)
    best_id = np.zeros(u_flat.shape, dtype=np.int32)
    chunk = 48
    for s in range(0, len(px), chunk):
        cx = px[s:s + chunk].astype(np.float32)[None, :]
        cy = py[s:s + chunk].astype(np.float32)[None, :]
        dx = np.abs(u_flat[:, None] - cx)
        dx = np.minimum(dx, np.float32(1.0) - dx)
        dy = np.abs(v_flat[:, None] - cy)
        dy = np.minimum(dy, np.float32(1.0) - dy)
        d2 = dx * dx + dy * dy
        loc_idx = np.argmin(d2, axis=1)
        loc_d2 = d2[np.arange(len(u_flat)), loc_idx]
        better = loc_d2 < min_d2
        min_d2 = np.where(better, loc_d2, min_d2)
        best_id = np.where(better, s + loc_idx, best_id)

    dist = np.sqrt(min_d2).reshape(u.shape) * np.float32(side)
    cell_v = vals[best_id].reshape(u.shape)
    return dist.astype(np.float32), cell_v.astype(np.float32)


def hash_noise_3d(x: np.ndarray, y: np.ndarray, z: np.ndarray, seed: int = 17) -> np.ndarray:
    """Fast deterministic 3D per-voxel hash noise in [0, 1] for crisp organic micro-mottle."""
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    iz = np.floor(z).astype(np.int64)
    s = np.int64(int(seed) & 0x7FFFFFFF)
    h = (ix * np.int64(374761393) + iy * np.int64(668265263) + iz * np.int64(2147483647) + s * np.int64(1274126177)) & np.int64(0x7FFFFFFF)
    h = ((h ^ (h >> np.int64(13))) * np.int64(1274126177)) & np.int64(0x7FFFFFFF)
    h = h ^ (h >> np.int64(16))
    return (h.astype(np.float32) / np.float32(0x7FFFFFFF)).astype(np.float32)


# -----------------------------------------------------------------------------
# Fast Vectorized SDF Sculpting Primitives (Blades, Tufts, Clover, Flowers, Pebbles)
# -----------------------------------------------------------------------------

def sculpt_curved_blade(
    canvas: VoxelCanvas,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    p2: tuple[float, float, float],
    rx0: float,
    ry0: float,
    rx2: float = 0.45,
    ry2: float = 0.40,
    segments: int = 6,
    pal: np.ndarray = BLADE_FULL_PAL,
    mat: int = MAT_GRASS,
    part: int = 1,
    t_color_lo: float = 0.05,
    t_color_hi: float = 0.96,
    warm_shift: float = 0.0,
    seed: int = 11,
    overwrite: bool = True,
):
    """Sculpt a gracefully curving, tapered ribbon-like grass blade via Quadratic Bezier SDF.

    Simultaneously tracks exact curve parameter `t` in [0, 1] along the blade so every voxel
    receives a natural root-to-tip sunlit height gradient (deep cool moss root -> vibrant
    sunlit golden-green tip) plus subtle per-voxel organic tonal variation.
    """
    P0 = np.asarray(p0, dtype=np.float32)
    P1 = np.asarray(p1, dtype=np.float32)
    P2 = np.asarray(p2, dtype=np.float32)

    max_r = max(rx0, ry0, rx2, ry2) + 1.2
    lo = np.minimum(np.minimum(P0, P1), P2) - max_r
    hi = np.maximum(np.maximum(P0, P1), P2) + max_r

    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], max(0.0, lo[2]), hi[2], pad=0.5)
    if sl is None:
        return

    ts = np.linspace(0.0, 1.0, segments + 1, dtype=np.float32)
    om = np.float32(1.0) - ts
    pts = (
        (om * om)[:, None] * P0[None, :]
        + (np.float32(2.0) * om * ts)[:, None] * P1[None, :]
        + (ts * ts)[:, None] * P2[None, :]
    ).astype(np.float32)

    # Ribbon lateral orientation perpendicular to lean direction so blade catches light crisply
    lean_xy = P2[:2] - P0[:2]
    ln = float(math.hypot(float(lean_xy[0]), float(lean_xy[1])))
    if ln > 1e-4:
        # Ribbon face perpendicular to lean direction (flat face visible as it arches)
        lat = np.array([-lean_xy[1] / ln, lean_xy[0] / ln, 0.0], dtype=np.float32)
    else:
        ang = (seed % 360) * (math.pi / 180.0)
        lat = np.array([math.cos(ang), math.sin(ang), 0.0], dtype=np.float32)

    shape = np.broadcast_shapes(x.shape, y.shape, z.shape)
    d_min = np.full(shape, np.float32(1e4), dtype=np.float32)
    t_best = np.zeros(shape, dtype=np.float32)

    # Smooth profile radii (fuller mid-blade, crisp tapered tip)
    rxs = rx0 + (rx2 - rx0) * np.power(ts, np.float32(1.35))
    rys = ry0 + (ry2 - ry0) * np.power(ts, np.float32(1.25))

    for k in range(segments):
        a = pts[k]
        b = pts[k + 1]
        ab = b - a
        lsq = float(ab[0] * ab[0] + ab[1] * ab[1] + ab[2] * ab[2])
        if lsq < 1e-6:
            continue
        inv_lsq = np.float32(1.0 / lsq)
        tm = ab / np.float32(math.sqrt(lsq))

        # Orthonormal frame (um = ribbon width, vm = ribbon thickness)
        um = lat - np.float32(np.dot(lat, tm)) * tm
        un = float(np.linalg.norm(um))
        if un < 1e-4:
            um = np.array([1.0, 0.0, 0.0], dtype=np.float32)
            um = um - np.float32(np.dot(um, tm)) * tm
            un = float(np.linalg.norm(um))
        um = (um / np.float32(max(un, 1e-6))).astype(np.float32)
        vm = np.cross(um, tm).astype(np.float32)

        pax = x - a[0]
        pay = y - a[1]
        paz = z - a[2]
        loc_t = np.clip((pax * ab[0] + pay * ab[1] + paz * ab[2]) * inv_lsq, np.float32(0.0), np.float32(1.0))

        dx = pax - loc_t * ab[0]
        dy = pay - loc_t * ab[1]
        dz = paz - loc_t * ab[2]

        du = dx * um[0] + dy * um[1] + dz * um[2]
        dv = dx * vm[0] + dy * vm[1] + dz * vm[2]
        dt = dx * tm[0] + dy * tm[1] + dz * tm[2]

        rx = rxs[k] + loc_t * (rxs[k + 1] - rxs[k])
        ry = rys[k] + loc_t * (rys[k + 1] - rys[k])
        rm = np.minimum(rx, ry)

        nx = du / np.maximum(rx, np.float32(0.20))
        ny = dv / np.maximum(ry, np.float32(0.20))
        nt = dt / np.maximum(rm, np.float32(0.20))
        d_seg = (np.sqrt(nx * nx + ny * ny + nt * nt) - np.float32(1.0)) * rm

        better = d_seg < d_min
        d_min = np.where(better, d_seg, d_min)
        seg_t = ts[k] + loc_t * (ts[k + 1] - ts[k])
        t_best = np.where(better, seg_t, t_best)

    mask = d_min <= np.float32(0.0)
    if not overwrite:
        mask = mask & (~canvas.occ[sl])
    if not np.any(mask):
        return

    # Root-to-tip sunlit gradient + organic per-voxel noise + subtle blade warmth shift
    bx, by, bz = np.broadcast_arrays(x, y, z)
    vn = hash_noise_3d(bx[mask], by[mask], bz[mask], seed=seed)
    t_col = (
        np.float32(t_color_lo)
        + np.power(t_best[mask], np.float32(0.92)) * np.float32(t_color_hi - t_color_lo)
        + np.float32(warm_shift)
        + (vn - np.float32(0.5)) * np.float32(0.10)
    )
    cols = sample_palette(pal, t_col)
    canvas.occ[sl][mask] = True
    canvas.rgb[sl][mask] = cols
    canvas.mat[sl][mask] = np.uint8(mat)
    canvas.part[sl][mask] = np.uint8(part)


def clamp_tip_in_tile(tx: float, ty: float, tz: float = 8.0, margin: float = 47.0) -> tuple[float, float]:
    """Allow blades to arch naturally past +-0.50u (+-42v) to +-0.56u (+-47v) across seams,
    while staying cleanly inside the 128x128 isometric cell viewport (zero frame clipping)."""
    tx = max(-margin, min(margin, tx))
    ty = max(-margin, min(margin, ty))
    # Screen X stays inside 128px width when |x + y| <= 83.2
    if abs(tx + ty) > 83.2:
        s = 83.2 / abs(tx + ty)
        tx *= s
        ty *= s
    # Screen bottom stays inside 128px height when (x - y) - tz * 1.45 <= 83.2
    max_diff = 83.2 + max(0.0, float(tz)) * 1.45
    if (tx - ty) > max_diff:
        excess = (tx - ty - max_diff) * 0.5
        tx -= excess
        ty += excess
    return tx, ty


def add_grass_tuft(
    canvas: VoxelCanvas,
    cx: float,
    cy: float,
    rng: np.random.Generator,
    n_blades: int = 7,
    h_range: tuple[float, float] = (7.5, 14.0),
    lean_scale: float = 0.42,
    breeze: tuple[float, float] = (0.0, 0.0),
    rx0_range: tuple[float, float] = (1.15, 1.55),
    ry0_range: tuple[float, float] = (0.72, 0.98),
    t_lo: float = 0.04,
    t_hi: float = 0.94,
    segments: int = 6,
    add_root_mound: bool = True,
    seed_base: int = 100,
):
    """Sculpt a radiating natural tuft cluster of 5-9 arching grass blades from a mossy root."""
    # Keep root mounds tucked inside the tile interior so edges fuse cleanly with zero dark rim
    if add_root_mound and abs(cx) < 39.5 and abs(cy) < 39.5:
        rm_r = min(2.6, 1.4 + 0.14 * n_blades)
        sl, x, y, z = canvas.bbox_slice(cx - rm_r - 1, cx + rm_r + 1, cy - rm_r - 1, cy + rm_r + 1, 0.0, 2.5)
        if sl is not None:
            d = sd_ellipsoid(x, y, z, cx, cy, 0.35, rm_r, rm_r * 0.92, 1.35)
            m = (d <= 0.0) & (~canvas.occ[sl])
            if np.any(m):
                bx, by, bz = np.broadcast_arrays(x, y, z)
                nv = hash_noise_3d(bx[m], by[m], bz[m], seed=seed_base)
                cols = sample_palette(ROOT_MOSS_PAL, 0.25 + 0.65 * nv)
                canvas.occ[sl][m] = True
                canvas.rgb[sl][m] = cols
                canvas.mat[sl][m] = np.uint8(MAT_TURF_SOIL)
                canvas.part[sl][m] = np.uint8(1)

    base_ang = float(rng.uniform(0.0, 2.0 * math.pi))
    tuft_warm = float(rng.uniform(-0.08, 0.09))

    for i in range(n_blades):
        ang = base_ang + (2.0 * math.pi * i) / float(n_blades) + float(rng.uniform(-0.36, 0.36))
        # Inner blades taller & gently arching; outer blades gracefully splayed outward
        is_inner = (i % 3 == 0)
        h = float(rng.uniform(h_range[0], h_range[1])) * (1.08 if is_inner else 0.90)
        root_r = float(rng.uniform(0.20, 1.35))
        rx = cx + math.cos(ang) * root_r
        ry = cy + math.sin(ang) * root_r

        radial_lean = h * lean_scale * (0.52 if is_inner else float(rng.uniform(0.88, 1.32)))
        dx = math.cos(ang) * radial_lean + breeze[0] * h
        dy = math.sin(ang) * radial_lean + breeze[1] * h

        mz = h * float(rng.uniform(0.68, 0.80))
        tz = h * float(rng.uniform(0.76, 0.94))
        tx, ty = clamp_tip_in_tile(rx + dx, ry + dy, tz=tz, margin=47.0)
        # Graceful botanical arch: rises swiftly near root, then bows outward at the sunlit tip
        mx = rx + (tx - rx) * 0.44
        my = ry + (ty - ry) * 0.44

        rx0 = float(rng.uniform(*rx0_range))
        ry0 = float(rng.uniform(*ry0_range))
        blade_warm = tuft_warm + float(rng.uniform(-0.06, 0.07))

        sculpt_curved_blade(
            canvas,
            p0=(rx, ry, 0.15),
            p1=(mx, my, mz),
            p2=(tx, ty, tz),
            rx0=rx0,
            ry0=ry0,
            rx2=0.38,
            ry2=0.34,
            segments=segments,
            pal=BLADE_FULL_PAL,
            mat=MAT_GRASS,
            part=2,
            t_color_lo=t_lo,
            t_color_hi=t_hi,
            warm_shift=blade_warm,
            seed=seed_base + i * 31,
            overwrite=True,
        )


def add_clover_cushion(
    canvas: VoxelCanvas,
    cx: float,
    cy: float,
    rng: np.random.Generator,
    n_clovers: int = 4,
    with_white_specks: bool = False,
    seed_base: int = 200,
):
    """Sculpt a lush cushion of stylized 3-leaf clover clusters at 2-5v height."""
    for c_idx in range(n_clovers):
        ang0 = float(rng.uniform(0.0, 2.0 * math.pi))
        off_r = float(rng.uniform(0.0, 4.2)) if c_idx > 0 else 0.0
        px = max(-38.0, min(38.0, cx + math.cos(ang0) * off_r))
        py = max(-38.0, min(38.0, cy + math.sin(ang0) * off_r))
        hz = float(rng.uniform(2.0, 4.6))

        # Tiny vertical petiole stem
        sl_s, xs, ys, zs = canvas.bbox_slice(px - 1.5, px + 1.5, py - 1.5, py + 1.5, 0.0, hz + 0.5)
        if sl_s is not None:
            ds = np.sqrt((xs - np.float32(px)) ** 2 + (ys - np.float32(py)) ** 2) - np.float32(0.68)
            ms = (ds <= 0.0) & (zs <= np.float32(hz)) & (~canvas.occ[sl_s])
            if np.any(ms):
                canvas.occ[sl_s][ms] = True
                canvas.rgb[sl_s][ms] = ROOT_MOSS_PAL[1]
                canvas.mat[sl_s][ms] = np.uint8(MAT_CLOVER)
                canvas.part[sl_s][ms] = np.uint8(3)

        # 3-leaf trefoil
        leaf_base = float(rng.uniform(0.0, 2.0 * math.pi))
        leaf_scale = float(rng.uniform(0.85, 1.18))
        sl, x, y, z = canvas.bbox_slice(px - 5.0, px + 5.0, py - 5.0, py + 5.0, max(0.0, hz - 2.0), hz + 3.0)
        if sl is None:
            continue
        bx, by, bz = np.broadcast_arrays(x, y, z)
        for li in range(3):
            la = leaf_base + li * (2.0 * math.pi / 3.0) + float(rng.uniform(-0.18, 0.18))
            lx = px + math.cos(la) * 1.85 * leaf_scale
            ly = py + math.sin(la) * 1.85 * leaf_scale
            lz = hz + float(rng.uniform(-0.25, 0.35))
            d_leaf = sd_rotated_ellipsoid(
                x, y, z,
                lx, ly, lz,
                1.75 * leaf_scale, 1.38 * leaf_scale, 0.85 * leaf_scale,
                rot=(float(rng.uniform(-12, 12)), float(rng.uniform(-12, 12)), math.degrees(la)),
            )
            m = d_leaf <= 0.0
            if np.any(m):
                # Subtle paler clover chevron/rim lift toward outer edge
                r_dist = np.sqrt((bx[m] - np.float32(px)) ** 2 + (by[m] - np.float32(py)) ** 2)
                nv = hash_noise_3d(bx[m], by[m], bz[m], seed=seed_base + c_idx * 17 + li)
                t_c = np.clip(0.18 + 0.24 * r_dist + (nv - 0.5) * 0.16, 0.0, 1.0)
                canvas.occ[sl][m] = True
                canvas.rgb[sl][m] = sample_palette(CLOVER_PAL, t_c)
                canvas.mat[sl][m] = np.uint8(MAT_CLOVER)
                canvas.part[sl][m] = np.uint8(3)

        # Optional tiny white clover blossom speck
        if with_white_specks and rng.random() < 0.42:
            wx = px + float(rng.uniform(-1.5, 1.5))
            wy = py + float(rng.uniform(-1.5, 1.5))
            wz = hz + float(rng.uniform(1.0, 2.2))
            sl_w, xw, yw, zw = canvas.bbox_slice(wx - 2.2, wx + 2.2, wy - 2.2, wy + 2.2, max(0.0, wz - 2.2), wz + 2.2)
            if sl_w is not None:
                dw = sd_ellipsoid(xw, yw, zw, wx, wy, wz, 1.25, 1.25, 1.05)
                mw = dw <= 0.0
                if np.any(mw):
                    bxw, byw, bzw = np.broadcast_arrays(xw, yw, zw)
                    nvw = hash_noise_3d(bxw[mw], byw[mw], bzw[mw], seed=seed_base + c_idx * 53)
                    canvas.occ[sl_w][mw] = True
                    canvas.rgb[sl_w][mw] = sample_palette(FLOWER_SPECS["daisy"]["petals"], 0.35 + 0.60 * nvw)
                    canvas.mat[sl_w][mw] = np.uint8(MAT_PETAL)
                    canvas.part[sl_w][mw] = np.uint8(4)


def add_mossy_pebble(
    canvas: VoxelCanvas,
    cx: float,
    cy: float,
    rng: np.random.Generator,
    scale: float = 1.0,
    seed: int = 300,
):
    """Sculpt a smooth river stone pebble with mottled stone tones and a clinging emerald moss cap."""
    rx = float(rng.uniform(3.2, 5.2)) * scale
    ry = float(rng.uniform(2.5, 4.2)) * scale
    rz = float(rng.uniform(2.0, 3.2)) * scale
    yaw = float(rng.uniform(0.0, 180.0))

    rad = max(rx, ry) + 2.5
    sl, x, y, z = canvas.bbox_slice(cx - rad, cx + rad, cy - rad, cy + rad, 0.0, rz * 2.0 + 2.5)
    if sl is None:
        return

    # Asymmetric compound river pebble (two smoothly blended rotated ellipsoids)
    d1 = sd_rotated_ellipsoid(x, y, z, cx, cy, rz * 0.55, rx, ry, rz, rot=(0.0, 0.0, yaw))
    ox = math.cos(math.radians(yaw + 35.0)) * rx * 0.35
    oy = math.sin(math.radians(yaw + 35.0)) * ry * 0.35
    d2 = sd_rotated_ellipsoid(x, y, z, cx + ox, cy + oy, rz * 0.48, rx * 0.72, ry * 0.76, rz * 0.82, rot=(6.0, -5.0, yaw + 40.0))
    d = smin(d1, d2, k=1.2)
    mask = d <= 0.0
    if not np.any(mask):
        return

    bx, by, bz = np.broadcast_arrays(x, y, z)
    nv = hash_noise_3d(bx[mask], by[mask], bz[mask], seed=seed)
    nv2 = hash_noise_3d(bx[mask] * 0.45, by[mask] * 0.45, bz[mask] * 0.45, seed=seed + 71)
    # Sunlit top of stone lighter, grounded underside darker
    zt = np.clip(bz[mask] / np.float32(max(rz * 1.4, 1.0)), np.float32(0.0), np.float32(1.0))
    t_stone = np.clip(0.15 + 0.55 * zt + (nv2 - 0.5) * 0.35 + (nv - 0.5) * 0.12, 0.0, 1.0)
    cols = sample_palette(PEBBLE_PAL, t_stone)

    # Clinging emerald moss cap on upper shaded (-X, +Y) shoulder of the stone
    rel_x = (bx[mask] - np.float32(cx)) / np.float32(max(rx, 1.0))
    rel_y = (by[mask] - np.float32(cy)) / np.float32(max(ry, 1.0))
    moss_score = zt * 0.72 + (-rel_x * 0.22 + rel_y * 0.28) + nv2 * 0.32
    is_moss = moss_score > 0.74
    if np.any(is_moss):
        moss_t = np.clip(0.25 + 0.65 * nv[is_moss], 0.0, 1.0)
        cols[is_moss] = sample_palette(CLOVER_PAL, moss_t)

    canvas.occ[sl][mask] = True
    canvas.rgb[sl][mask] = cols
    mat_arr = np.where(is_moss, np.uint8(MAT_CLOVER), np.uint8(MAT_PEBBLE))
    canvas.mat[sl][mask] = mat_arr
    canvas.part[sl][mask] = np.uint8(5)


def add_wildflower(
    canvas: VoxelCanvas,
    cx: float,
    cy: float,
    species: str,
    rng: np.random.Generator,
    height: float | None = None,
    size_scale: float = 1.0,
    seed: int = 400,
):
    """Sculpt a pastoral wildflower: arching green stem, basal leaves, sculpted petals & center."""
    spec = FLOWER_SPECS[species]
    style = spec["style"]
    h = float(height) if height is not None else float(rng.uniform(11.5, 19.5))
    lean_ang = float(rng.uniform(0.0, 2.0 * math.pi))
    lean_dist = float(rng.uniform(2.2, 5.2)) * (1.25 if style == "bell" else 1.0)

    tx, ty = clamp_tip_in_tile(cx + math.cos(lean_ang) * lean_dist, cy + math.sin(lean_ang) * lean_dist, margin=37.5)
    mx = cx + (tx - cx) * 0.45
    my = cy + (ty - cy) * 0.45
    mz = h * (0.82 if style == "bell" else 0.62)
    tz = h * (0.90 if style == "bell" else 1.0)

    # 1. Slender arching stem
    sculpt_curved_blade(
        canvas,
        p0=(cx, cy, 0.2),
        p1=(mx, my, mz),
        p2=(tx, ty, tz),
        rx0=0.88,
        ry0=0.82,
        rx2=0.68,
        ry2=0.68,
        segments=7,
        pal=BLADE_FULL_PAL,
        mat=MAT_GRASS,
        part=6,
        t_color_lo=0.14,
        t_color_hi=0.62,
        seed=seed,
        overwrite=True,
    )

    # 2. Two tiny arching basal/stem leaves near root
    for li in range(2):
        la = lean_ang + (1.35 if li == 0 else -1.45) + float(rng.uniform(-0.3, 0.3))
        lh = float(rng.uniform(4.2, 6.8))
        ltx, lty = clamp_tip_in_tile(cx + math.cos(la) * lh * 0.85, cy + math.sin(la) * lh * 0.85, margin=40.0)
        sculpt_curved_blade(
            canvas,
            p0=(cx, cy, 0.8),
            p1=(cx + (ltx - cx) * 0.5, cy + (lty - cy) * 0.5, lh * 0.65),
            p2=(ltx, lty, lh * 0.78),
            rx0=1.05,
            ry0=0.58,
            rx2=0.45,
            ry2=0.36,
            segments=5,
            pal=CLOVER_PAL,
            mat=MAT_CLOVER,
            part=6,
            t_color_lo=0.15,
            t_color_hi=0.88,
            seed=seed + 13 + li * 7,
            overwrite=False,
        )

    petal_pal = spec["petals"]
    center_col = spec["center"]

    if style == "bell":
        # Meadow Bluebell: 3 nodding azure bell florets hanging along upper stem arch
        P0 = np.array([cx, cy, 0.2], dtype=np.float32)
        P1 = np.array([mx, my, mz], dtype=np.float32)
        P2 = np.array([tx, ty, tz], dtype=np.float32)
        for fi, ft in enumerate((0.68, 0.85, 1.00)):
            om = 1.0 - ft
            fp = om * om * P0 + 2.0 * om * ft * P1 + ft * ft * P2
            # Drop floret slightly below & outward from arch
            fx = float(fp[0]) + math.cos(lean_ang) * (1.2 + 0.5 * fi)
            fy = float(fp[1]) + math.sin(lean_ang) * (1.2 + 0.5 * fi)
            fz = float(fp[2]) - (1.0 + 0.35 * fi)
            sc = size_scale * (1.05 if fi == 1 else 0.92)
            sl, x, y, z = canvas.bbox_slice(fx - 3.5 * sc, fx + 3.5 * sc, fy - 3.5 * sc, fy + 3.5 * sc, max(0.0, fz - 3.5 * sc), fz + 3.0 * sc)
            if sl is None:
                continue
            bx, by, bz = np.broadcast_arrays(x, y, z)
            # Flared bell silhouette (narrower upper crown, wider flared lower rim)
            d_top = sd_ellipsoid(x, y, z, fx, fy, fz + 0.6 * sc, 1.35 * sc, 1.35 * sc, 1.55 * sc)
            d_rim = sd_ellipsoid(x, y, z, fx, fy, fz - 0.75 * sc, 2.05 * sc, 2.05 * sc, 1.15 * sc)
            d_bell = smin(d_top, d_rim, k=0.8)
            # Hollow out bottom inner bell slightly for stamen peek
            d_inner = sd_sphere(x, y, z, fx, fy, fz - 1.45 * sc, 1.05 * sc)
            m_bell = (d_bell <= 0.0) & (d_inner > 0.0)
            if np.any(m_bell):
                zt = np.clip((np.float32(fz + 1.8 * sc) - bz[m_bell]) / np.float32(3.2 * sc), np.float32(0.0), np.float32(1.0))
                nv = hash_noise_3d(bx[m_bell], by[m_bell], bz[m_bell], seed=seed + 100 + fi)
                canvas.occ[sl][m_bell] = True
                canvas.rgb[sl][m_bell] = sample_palette(petal_pal, np.clip(zt * 0.85 + nv * 0.20, 0.0, 1.0))
                canvas.mat[sl][m_bell] = np.uint8(MAT_PETAL)
                canvas.part[sl][m_bell] = np.uint8(7)
            m_cen = sd_sphere(x, y, z, fx, fy, fz - 1.15 * sc, 0.85 * sc) <= 0.0
            if np.any(m_cen):
                canvas.occ[sl][m_cen] = True
                canvas.rgb[sl][m_cen] = center_col
                canvas.mat[sl][m_cen] = np.uint8(MAT_PETAL)
                canvas.part[sl][m_cen] = np.uint8(7)
        return

    # 3. Radial sculpted blossom head tilted slightly toward iso camera (+X, -Y, +Z) so every petal reads crisply
    n_petals = int(spec["n_petals"])
    sc = size_scale * float(rng.uniform(0.92, 1.12))
    # Blossom normal tilted gently toward camera (+0.38, -0.38, +0.84) plus small organic jitter
    nx = 0.34 + float(rng.uniform(-0.18, 0.18))
    ny = -0.34 + float(rng.uniform(-0.18, 0.18))
    nz = 0.88
    n_vec = np.array([nx, ny, nz], dtype=np.float32)
    n_vec /= float(np.linalg.norm(n_vec))
    ref = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    u_ax = np.cross(n_vec, ref)
    u_ax /= float(np.linalg.norm(u_ax))
    v_ax = np.cross(n_vec, u_ax)

    if style == "broad":  # Scarlet Poppy: wide lush overlapping petals
        p_dist, p_rlen, p_rwid, p_rthk, cen_r = 2.05 * sc, 2.25 * sc, 1.85 * sc, 0.82 * sc, 1.45 * sc
    elif style == "star":  # Snow Daisy: crisp radiating bright white petals
        p_dist, p_rlen, p_rwid, p_rthk, cen_r = 2.35 * sc, 2.20 * sc, 1.25 * sc, 0.78 * sc, 1.55 * sc
    else:  # Buttercup / Wild Violet: charming cupped petals
        p_dist, p_rlen, p_rwid, p_rthk, cen_r = 1.95 * sc, 1.95 * sc, 1.45 * sc, 0.82 * sc, 1.35 * sc

    b_rad = p_dist + p_rlen + 2.0
    sl, x, y, z = canvas.bbox_slice(tx - b_rad, tx + b_rad, ty - b_rad, ty + b_rad, max(0.0, tz - b_rad), tz + b_rad)
    if sl is None:
        return
    bx, by, bz = np.broadcast_arrays(x, y, z)

    # Local flower-plane coordinates (lu, lv, ln)
    dx = x - np.float32(tx)
    dy = y - np.float32(ty)
    dz = z - np.float32(tz)
    lu = dx * u_ax[0] + dy * u_ax[1] + dz * u_ax[2]
    lv = dx * v_ax[0] + dy * v_ax[1] + dz * v_ax[2]
    ln_c = dx * n_vec[0] + dy * n_vec[1] + dz * n_vec[2]

    ang_offset = float(rng.uniform(0.0, 2.0 * math.pi))
    for pi in range(n_petals):
        pa = ang_offset + pi * (2.0 * math.pi / float(n_petals)) + float(rng.uniform(-0.12, 0.12))
        ca, sa = np.float32(math.cos(pa)), np.float32(math.sin(pa))
        # Rotate (lu, lv) into petal's radial/tangential axes
        pr = lu * ca + lv * sa
        pt = -lu * sa + lv * ca
        # Cup petal gently upward (+ln_c) as it extends outward
        cup_z = ln_c - np.float32(0.28) * np.maximum(pr, np.float32(0.0))
        d_pet = sd_ellipsoid(pr, pt, cup_z, p_dist, 0.0, 0.25 * sc, p_rlen, p_rwid, p_rthk)
        m = d_pet <= 0.0
        if np.any(m):
            # Gradient from rich base near center -> luminous sunlit outer tip
            pr_b = np.broadcast_to(pr, bx.shape)[m]
            t_p = np.clip((pr_b - np.float32(0.5 * sc)) / np.float32(max(p_dist + p_rlen - 0.5 * sc, 1.0)), np.float32(0.0), np.float32(1.0))
            nv = hash_noise_3d(bx[m], by[m], bz[m], seed=seed + 200 + pi * 19)
            canvas.occ[sl][m] = True
            canvas.rgb[sl][m] = sample_palette(petal_pal, np.clip(0.12 + 0.82 * t_p + (nv - 0.5) * 0.12, 0.0, 1.0))
            canvas.mat[sl][m] = np.uint8(MAT_PETAL)
            canvas.part[sl][m] = np.uint8(7)

    # Raised contrasting blossom center button
    d_cen = sd_ellipsoid(lu, lv, ln_c, 0.0, 0.0, 0.55 * sc, cen_r, cen_r, cen_r * 0.78)
    m_cen = d_cen <= 0.0
    if np.any(m_cen):
        nv_c = hash_noise_3d(bx[m_cen], by[m_cen], bz[m_cen], seed=seed + 303)
        shade = (np.float32(0.86) + np.float32(0.28) * nv_c)[:, None]
        canvas.occ[sl][m_cen] = True
        canvas.rgb[sl][m_cen] = np.clip(center_col[None, :] * shade, np.float32(0.0), np.float32(1.0))
        canvas.mat[sl][m_cen] = np.uint8(MAT_PETAL)
        canvas.part[sl][m_cen] = np.uint8(8)


def add_wheat_seedhead_plume(
    canvas: VoxelCanvas,
    cx: float,
    cy: float,
    rng: np.random.Generator,
    breeze: tuple[float, float] = (0.28, 0.18),
    h_range: tuple[float, float] = (20.0, 29.0),
    seed: int = 500,
):
    """Sculpt a tall arching meadow grass stalk crowned with a golden wheat/foxtail seedhead."""
    h = float(rng.uniform(*h_range))
    ang = float(rng.uniform(0.0, 2.0 * math.pi))
    lean_x = math.cos(ang) * h * 0.14 + breeze[0] * h
    lean_y = math.sin(ang) * h * 0.14 + breeze[1] * h
    tx, ty = clamp_tip_in_tile(cx + lean_x, cy + lean_y, margin=39.5)

    mx = cx + (tx - cx) * 0.44
    my = cy + (ty - cy) * 0.44
    mz = h * 0.72
    tz = h * 0.94

    # Lower green arching stalk (up to 74% height)
    P0 = np.array([cx, cy, 0.2], dtype=np.float32)
    P1 = np.array([mx, my, mz], dtype=np.float32)
    P2 = np.array([tx, ty, tz], dtype=np.float32)

    def bez(t: float) -> tuple[float, float, float]:
        om = 1.0 - t
        p = om * om * P0 + 2.0 * om * t * P1 + t * t * P2
        return (float(p[0]), float(p[1]), float(p[2]))

    sculpt_curved_blade(
        canvas,
        p0=bez(0.0),
        p1=bez(0.38),
        p2=bez(0.74),
        rx0=1.05,
        ry0=0.88,
        rx2=0.62,
        ry2=0.62,
        segments=7,
        pal=BLADE_FULL_PAL,
        mat=MAT_GRASS,
        part=2,
        t_color_lo=0.08,
        t_color_hi=0.88,
        seed=seed,
        overwrite=True,
    )

    # Golden beaded foxtail / wheat seedhead plume along t in [0.70, 1.0]
    n_beads = 5
    for bi in range(n_beads):
        bt = 0.72 + (bi / float(n_beads - 1)) * 0.28
        bp = bez(bt)
        # Drop slightly at tip like heavy ripe grain
        bz_off = -0.35 * (bi / float(n_beads - 1)) ** 2 * 2.4
        # Spindle taper: widest in middle of seedhead, pointed at tip
        env = math.sin(math.pi * (0.18 + 0.74 * (bi / float(n_beads - 1))))
        br = 0.85 + 0.58 * env
        sl, x, y, z = canvas.bbox_slice(bp[0] - br - 1.5, bp[0] + br + 1.5, bp[1] - br - 1.5, bp[1] + br + 1.5, max(0.0, bp[2] + bz_off - br - 1.5), bp[2] + bz_off + br + 1.5)
        if sl is None:
            continue
        d = sd_ellipsoid(x, y, z, bp[0], bp[1], bp[2] + bz_off, br * 1.05, br * 0.92, br * 1.15)
        m = d <= 0.0
        if np.any(m):
            bx, by, bz = np.broadcast_arrays(x, y, z)
            nv = hash_noise_3d(bx[m], by[m], bz[m], seed=seed + 50 + bi)
            t_s = np.clip(0.22 + 0.58 * (bi / float(n_beads - 1)) + (nv - 0.5) * 0.22, 0.0, 1.0)
            canvas.occ[sl][m] = True
            canvas.rgb[sl][m] = sample_palette(SEEDHEAD_PAL, t_s)
            canvas.mat[sl][m] = np.uint8(MAT_SEEDHEAD)
            canvas.part[sl][m] = np.uint8(9)


# -----------------------------------------------------------------------------
# Tactile Voxel Micro-AO & Sunlit Tip Lift (Matching Ophidian Shading Depth)
# -----------------------------------------------------------------------------

def bake_meadow_tactile_shading(
    canvas: VoxelCanvas,
    is_turf: bool = False,
) -> None:
    """Apply subtle crevice ambient occlusion (cool emerald shadow) & warm sunlit tip lift.

    Preserves flower petal vibrancy while giving dense grass roots and mossy turf crevices
    genuine tactile 3D separation matching IdleRealm's Ophidian/Hero V6 voxel standard.
    """
    occ = canvas.occ
    if not np.any(occ):
        return
    fn = face_neighbor_count(occ)
    surf = occ & (fn < 6)
    if not np.any(surf):
        return

    occ_f = occ.astype(np.float32)
    si, sj, sk = np.where(surf)

    r_med = 3 if not is_turf else 2
    vol_med = np.float32((2 * r_med + 1) ** 3)
    dens_med = box_sum_3d(occ_f, r_med)[si, sj, sk] / vol_med

    r_sm = 1
    vol_sm = np.float32((2 * r_sm + 1) ** 3)
    dens_sm = box_sum_3d(occ_f, r_sm)[si, sj, sk] / vol_sm

    pocket = np.clip((dens_med - np.float32(0.22)) * np.float32(1.0 / 0.45), np.float32(0.0), np.float32(1.0))
    tip_expose = np.clip((np.float32(0.45) - dens_sm) * np.float32(1.0 / 0.30), np.float32(0.0), np.float32(1.0))

    smooth = gaussian_smooth_3d(occ_f, sigma=1.2)
    sp = np.pad(smooth, 1, mode="constant", constant_values=0.0)
    gx = (sp[si + 2, sj + 1, sk + 1] - sp[si, sj + 1, sk + 1]) * np.float32(0.5)
    gy = (sp[si + 1, sj + 2, sk + 1] - sp[si + 1, sj, sk + 1]) * np.float32(0.5)
    gz = (sp[si + 1, sj + 1, sk + 2] - sp[si + 1, sj + 1, sk]) * np.float32(0.5)
    inv_g = np.float32(1.0) / np.sqrt(gx * gx + gy * gy + gz * gz + np.float32(1e-8))
    nz_s = -gz * inv_g

    up = np.clip(nz_s, np.float32(0.0), np.float32(1.0))
    down = np.clip(-nz_s, np.float32(0.0), np.float32(1.0))

    mat_s = canvas.mat[si, sj, sk]
    w = np.ones(len(si), dtype=np.float32)
    # Keep flower petals bright and jewel-like (gentle AO only)
    w[mat_s == MAT_PETAL] = np.float32(0.35)
    w[mat_s == MAT_SEEDHEAD] = np.float32(0.45)

    p_str = np.float32(0.22 if is_turf else 0.26)
    u_str = np.float32(0.10 if is_turf else 0.14)
    sh = w * (p_str * pocket + u_str * down * (np.float32(0.5) + np.float32(0.5) * pocket))

    # Cool emerald crevice shadow tint (darkens red more than green/blue so roots never turn muddy)
    mul_r = np.clip(np.float32(1.0) - np.float32(1.16) * sh, np.float32(0.52), np.float32(1.0))
    mul_g = np.clip(np.float32(1.0) - np.float32(0.86) * sh, np.float32(0.58), np.float32(1.0))
    mul_b = np.clip(np.float32(1.0) - np.float32(0.82) * sh, np.float32(0.56), np.float32(1.0))

    # Warm pastoral sunlit tip lift
    lift_str = np.float32(0.10 if is_turf else 0.12)
    lift = w * (lift_str * up + np.float32(0.07) * tip_expose * (np.float32(0.4) + np.float32(0.6) * up))
    mul_r = mul_r * (np.float32(1.0) + lift * np.float32(1.12))
    mul_g = mul_g * (np.float32(1.0) + lift * np.float32(1.04))
    mul_b = mul_b * (np.float32(1.0) + lift * np.float32(0.84))

    cols = canvas.rgb[si, sj, sk]
    cols[:, 0] *= mul_r
    cols[:, 1] *= mul_g
    cols[:, 2] *= mul_b
    canvas.rgb[si, sj, sk] = np.clip(cols, np.float32(0.0), np.float32(1.0))


# -----------------------------------------------------------------------------
# Stratified Blue-Noise Scatter Helper
# -----------------------------------------------------------------------------

def scatter_points(
    rng: np.random.Generator,
    n_target: int,
    half_ext: float = 38.5,
    min_dist: float = 5.0,
) -> list[tuple[float, float]]:
    """Organic jittered Poisson-like point scatter inside [-half_ext, +half_ext]^2."""
    side = max(2, int(math.ceil(math.sqrt(n_target * 1.15))))
    cell = (2.0 * half_ext) / float(side)
    pts: list[tuple[float, float]] = []
    cells = [(ix, iy) for ix in range(side) for iy in range(side)]
    rng.shuffle(cells)
    min_d2 = min_dist * min_dist
    for ix, iy in cells:
        if len(pts) >= n_target:
            break
        px = -half_ext + (ix + float(rng.uniform(0.12, 0.88))) * cell
        py = -half_ext + (iy + float(rng.uniform(0.12, 0.88))) * cell
        if all((px - qx) ** 2 + (py - qy) ** 2 >= min_d2 for qx, qy in pts):
            pts.append((px, py))
    return pts


# -----------------------------------------------------------------------------
# Category Builders (6 Categories, 28 Tiles Total)
# -----------------------------------------------------------------------------

def scatter_perimeter_points(
    rng: np.random.Generator,
    per_edge: int = 8,
    edge_pos: float = 41.4,
    jitter_in: float = 2.6,
) -> list[tuple[float, float]]:
    """Place organically jittered tuft roots right along all 4 tile edges & corners
    so arching blades weave & interlock seamlessly across diamond borders."""
    pts: list[tuple[float, float]] = []
    span = edge_pos - 2.0
    step = (2.0 * span) / float(max(per_edge, 1))
    # 4 edges
    for i in range(per_edge):
        u = -span + (i + float(rng.uniform(0.18, 0.82))) * step
        # +X and -X edges
        pts.append((edge_pos - float(rng.uniform(0.0, jitter_in)), u))
        pts.append((-edge_pos + float(rng.uniform(0.0, jitter_in)), u))
        # +Y and -Y edges
        pts.append((u, edge_pos - float(rng.uniform(0.0, jitter_in))))
        pts.append((u, -edge_pos + float(rng.uniform(0.0, jitter_in))))
    # 4 corners so diamond vertices never show a tiny gap
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            pts.append((
                sx * (edge_pos - float(rng.uniform(0.4, 2.2))),
                sy * (edge_pos - float(rng.uniform(0.4, 2.2))),
            ))
    return pts


def build_turf_tile(variant: int, seed: int) -> VoxelCanvas:
    """Category 1: Seamlessly tiling Flush Base Turf Diamond (86x86, period-84 torus noise).

    1v thick flush ground plane sitting strictly at Z = 0.0 (z0 = -0.5, top face = Z = 0.0)
    with a 1-voxel periodic bleed (1.024u total) and ZERO dark outer side walls. Tiny scattered
    interior-only 1v moss/clover dots add tactile micro-relief without ever creating a step
    along tile edges. Purely torus-periodic tonal shading guarantees zero diagonal seams!
    """
    # 86x86x2 footprint: x,y in [-43, +43], k=0 spans z in [-1, 0] (top strictly Z=0), k=1 interior micro-dots
    canvas = VoxelCanvas(nx=86, ny=86, nz=2, x0=-42.5, y0=-42.5, z0=-0.5)

    # Periodic coordinates u, v in [0, 1) with exact period TILE_VOX (84 voxels)
    ix = np.arange(86, dtype=np.float32) - np.float32(1.0)
    iy = np.arange(86, dtype=np.float32) - np.float32(1.0)
    u1d = np.mod(ix, np.float32(TILE_VOX)) / np.float32(TILE_VOX)
    v1d = np.mod(iy, np.float32(TILE_VOX)) / np.float32(TILE_VOX)
    u, v = np.meshgrid(u1d, v1d, indexing="ij")

    # Shared border-continuous noise (identical across all 4 turf variants on all 4 edges)
    macro_shared = periodic_fbm_2d(u, v, freqs=(2, 4, 8, 16), weights=(0.36, 0.28, 0.20, 0.16), seed=7001)
    grain_shared = periodic_fbm_2d(u, v, freqs=(14, 28, 42), weights=(0.42, 0.34, 0.24), seed=7019)
    vor_d_sh, vor_c_sh = periodic_voronoi_2d(u, v, n_pts=144, seed=7033)

    # Variant-specific interior sunlight dapples & micro-grain
    macro_var = periodic_fbm_2d(u, v, freqs=(2, 4, 8, 16), weights=(0.36, 0.28, 0.20, 0.16), seed=seed * 97 + 13)
    micro_var = periodic_fbm_2d(u, v, freqs=(14, 28, 42), weights=(0.42, 0.34, 0.24), seed=seed * 131 + 29)
    vor_d_v, vor_c_v = periodic_voronoi_2d(u, v, n_pts=144, seed=seed * 53 + 7)

    # Smooth interior blend window: strictly 0.0 (and zero derivative) at all 4 edges
    w_int = np.power(np.sin(np.pi * u) * np.sin(np.pi * v), np.float32(1.4)).astype(np.float32)

    macro = macro_shared * (np.float32(1.0) - w_int) + macro_var * w_int
    micro = grain_shared * (np.float32(1.0) - w_int) + micro_var * w_int
    vor_d = vor_d_sh * (np.float32(1.0) - w_int) + vor_d_v * w_int
    vor_c = vor_c_sh * (np.float32(1.0) - w_int) + vor_c_v * w_int

    # Periodic per-voxel fine turf grain (exact period 84 so edges wrap bit-for-bit identically)
    px_per = np.mod(np.arange(86, dtype=np.int64) - 1, TILE_VOX)
    py_per = np.mod(np.arange(86, dtype=np.int64) - 1, TILE_VOX)
    gx_p, gy_p = np.meshgrid(px_per, py_per, indexing="ij")
    vox_grain = (
        hash_noise_3d(gx_p, gy_p, np.zeros_like(gx_p), seed=7109) * (np.float32(1.0) - w_int)
        + hash_noise_3d(gx_p, gy_p, np.ones_like(gx_p), seed=seed * 41 + 3) * w_int
    )

    tuft_dome = np.clip(np.float32(1.0) - vor_d * np.float32(1.16), np.float32(0.0), np.float32(1.0))
    sun_patch = np.clip((macro - np.float32(0.28)) * np.float32(1.85), np.float32(0.0), np.float32(1.0))

    # Rich grounded emerald-moss turf palette (consistent across all 4 variants on border; subtle interior warmth shift)
    turf_moss_pal = _pal(["#193818", "#234d1d", "#2f6322", "#3c7824", "#52962a", "#6aa82e"])
    warm_offsets = (0.00, 0.04, -0.03, 0.025)
    v_warm = np.float32(warm_offsets[variant % len(warm_offsets)]) * w_int

    # Layer k=0: completely continuous flush 1v ground plane at Z=0
    t_turf = np.clip(
        np.float32(0.20)
        + np.float32(0.34) * sun_patch
        + np.float32(0.24) * tuft_dome
        + np.float32(0.16) * micro
        + np.float32(0.14) * (vox_grain - np.float32(0.5))
        + v_warm,
        np.float32(0.04),
        np.float32(0.92),
    )
    col0 = sample_palette(turf_moss_pal, t_turf)

    # Subtle periodic dark root/loam micro-crevices along Voronoi moss seams (zero dark edge rings!)
    crevice_m = (tuft_dome < 0.14) & (micro < 0.44)
    if np.any(crevice_m):
        soil_c = sample_palette(SOIL_PAL, np.clip(micro[crevice_m] * 0.7 + vox_grain[crevice_m] * 0.3, 0.0, 1.0))
        root_c = sample_palette(ROOT_MOSS_PAL, np.clip(vox_grain[crevice_m] * 0.8, 0.0, 1.0))
        col0[crevice_m] = root_c * np.float32(0.68) + soil_c * np.float32(0.32)

    # Periodic clover flecks woven into the flush turf
    clover_base = (vor_c > 0.72) & (tuft_dome > 0.40) & (micro > 0.46)
    if np.any(clover_base):
        col0[clover_base] = sample_palette(CLOVER_PAL, np.clip(0.20 + 0.55 * micro[clover_base] + 0.20 * vox_grain[clover_base], 0.0, 1.0))

    canvas.occ[:, :, 0] = True
    canvas.rgb[:, :, 0] = col0
    mat0 = np.full((86, 86), np.uint8(MAT_TURF_SOIL), dtype=np.uint8)
    mat0[clover_base] = np.uint8(MAT_CLOVER)
    canvas.mat[:, :, 0] = mat0
    canvas.part[:, :, 0] = np.uint8(1)

    # Layer k=1: tiny scattered interior-only 1v moss/clover dots (strictly >= 5v inside border -> zero edge steps!)
    ii_g, jj_g = np.meshgrid(np.arange(86), np.arange(86), indexing="ij")
    interior_safe = (ii_g >= 6) & (ii_g <= 79) & (jj_g >= 6) & (jj_g <= 79)
    dot_mask = interior_safe & (
        ((tuft_dome > 0.78) & (micro > 0.58) & (vox_grain > 0.55))
        | (clover_base & (tuft_dome > 0.68) & (vox_grain > 0.62))
    )
    if np.any(dot_mask):
        canvas.occ[:, :, 1] = dot_mask
        dot_cols = sample_palette(CLOVER_PAL, np.clip(0.28 + 0.52 * sun_patch[dot_mask] + 0.18 * vox_grain[dot_mask], 0.0, 1.0))
        canvas.rgb[:, :, 1][dot_mask] = dot_cols
        canvas.mat[:, :, 1][dot_mask] = np.uint8(MAT_CLOVER)
        canvas.part[:, :, 1][dot_mask] = np.uint8(1)

    # NOTE: Intentionally NO zero-padded 3D AO on turf so opposing tile borders match bit-for-bit!
    return canvas


def _new_carpet_canvas(nz: int = 38) -> VoxelCanvas:
    """Allocate a wider 100x100xnz canvas spanning [-50, +50] (~+-0.595u) so arching perimeter
    blades extend naturally past +-0.50u to +-0.56u without hard voxel clipping."""
    return VoxelCanvas(nx=100, ny=100, nz=nz, x0=-49.5, y0=-49.5, z0=0.5)


def build_plain_tile(variant: int, seed: int) -> VoxelCanvas:
    """Category 2: Plain Ankle Meadow (6 variants) — lush ankle-high tufts (6-14v), clover & mossy pebbles."""
    rng = np.random.default_rng(seed)
    canvas = _new_carpet_canvas(nz=24)

    # Gentle pastoral breeze varies slightly per variant
    breeze = (float(rng.uniform(0.05, 0.14)), float(rng.uniform(-0.04, 0.08)))
    n_tufts = (84, 90, 96, 80, 92, 86)[variant % 6]
    pts = scatter_points(rng, n_tufts, half_ext=41.6, min_dist=4.2)
    pts.extend(scatter_perimeter_points(rng, per_edge=8, edge_pos=41.5, jitter_in=2.4))

    for idx, (px, py) in enumerate(pts):
        nb = int(rng.integers(6, 10))
        h_lo = float(rng.uniform(5.8, 7.6))
        h_hi = float(rng.uniform(10.8, 14.4))
        add_grass_tuft(
            canvas, px, py, rng,
            n_blades=nb,
            h_range=(h_lo, h_hi),
            lean_scale=float(rng.uniform(0.58, 0.74)),
            breeze=breeze,
            rx0_range=(0.98, 1.32),
            ry0_range=(0.64, 0.84),
            t_lo=0.05,
            t_hi=0.96,
            segments=6,
            seed_base=seed * 100 + idx * 17,
        )

    # Lush clover cushions nestled between grass tufts
    n_clovers = (4, 5, 3, 4, 6, 4)[variant % 6]
    clv_pts = scatter_points(rng, n_clovers, half_ext=35.0, min_dist=12.0)
    for idx, (cx, cy) in enumerate(clv_pts):
        add_clover_cushion(
            canvas, cx, cy, rng,
            n_clovers=int(rng.integers(3, 6)),
            with_white_specks=(variant in (1, 4)),
            seed_base=seed * 200 + idx * 31,
        )

    # Occasional mossy river pebbles on select plain variants
    n_pebbles = (0, 1, 0, 2, 0, 3)[variant % 6]
    if n_pebbles > 0:
        peb_pts = scatter_points(rng, n_pebbles, half_ext=29.0, min_dist=15.0)
        for idx, (px, py) in enumerate(peb_pts):
            add_mossy_pebble(canvas, px, py, rng, scale=float(rng.uniform(0.85, 1.18)), seed=seed * 300 + idx * 43)

    bake_meadow_tactile_shading(canvas, is_turf=False)
    return canvas


def build_flower_tile(variant: int, seed: int) -> VoxelCanvas:
    """Category 3: Wildflower Drifts (6 variants) — Buttercup, Daisy, Poppy, Violet, Bluebell, Mixed."""
    rng = np.random.default_rng(seed)
    canvas = _new_carpet_canvas(nz=30)

    species_order = ["buttercup", "daisy", "poppy", "violet", "bluebell", "mixed"]
    mode = species_order[variant % 6]
    breeze = (float(rng.uniform(0.05, 0.12)), float(rng.uniform(-0.03, 0.06)))

    # Lush overlapping ankle-high grass carpet bed all the way to tile edges + perimeter interlock
    pts = scatter_points(rng, 78, half_ext=41.6, min_dist=4.4)
    pts.extend(scatter_perimeter_points(rng, per_edge=8, edge_pos=41.5, jitter_in=2.4))
    for idx, (px, py) in enumerate(pts):
        add_grass_tuft(
            canvas, px, py, rng,
            n_blades=int(rng.integers(5, 9)),
            h_range=(5.5, 12.6),
            lean_scale=0.62,
            breeze=breeze,
            rx0_range=(0.95, 1.28),
            ry0_range=(0.62, 0.82),
            t_lo=0.05,
            t_hi=0.92,
            segments=6,
            seed_base=seed * 100 + idx * 19,
        )

    # Clover cushions anchoring the wildflower drifts
    clv_pts = scatter_points(rng, 5, half_ext=34.0, min_dist=11.5)
    for idx, (cx, cy) in enumerate(clv_pts):
        add_clover_cushion(canvas, cx, cy, rng, n_clovers=int(rng.integers(3, 5)), with_white_specks=False, seed_base=seed * 250 + idx * 29)

    # Dense lively pastoral drifts (5 clusters x 2-3 blooms = ~14-15 sculpted flowers per tile!)
    all_species = ["buttercup", "daisy", "poppy", "violet", "bluebell"]
    n_drifts = 5
    drift_centers = scatter_points(rng, n_drifts, half_ext=30.0, min_dist=13.0)

    fl_idx = 0
    for d_i, (dcx, dcy) in enumerate(drift_centers):
        cluster_n = 3 if (d_i < 4 or mode == "mixed") else 2
        drift_sp = all_species[d_i % len(all_species)] if mode == "mixed" else mode
        for b_i in range(cluster_n):
            if b_i == 0:
                fx, fy = dcx, dcy
                h_fl = float(rng.uniform(14.5, 19.5))
                sc_fl = float(rng.uniform(1.02, 1.16))
            else:
                a = float(rng.uniform(0.0, 2.0 * math.pi))
                r = float(rng.uniform(4.8, 8.8))
                fx = max(-35.0, min(35.0, dcx + math.cos(a) * r))
                fy = max(-35.0, min(35.0, dcy + math.sin(a) * r))
                h_fl = float(rng.uniform(11.0, 16.0))
                sc_fl = float(rng.uniform(0.86, 1.04))
            sp = drift_sp
            if mode == "mixed" and b_i == 2:
                sp = all_species[(d_i + 2) % len(all_species)]
            add_wildflower(canvas, fx, fy, sp, rng, height=h_fl, size_scale=sc_fl, seed=seed * 400 + fl_idx * 47)
            fl_idx += 1

    bake_meadow_tactile_shading(canvas, is_turf=False)
    return canvas


def build_sparse_tile(variant: int, seed: int) -> VoxelCanvas:
    """Category 4: Sparse Edge Tufts (4 variants) — open clusters + weathered mossy pebbles."""
    rng = np.random.default_rng(seed)
    canvas = _new_carpet_canvas(nz=22)

    # 4-5 organic scattered multi-tuft grass clumps clustered near interior so path/dirt borders show through cleanly
    n_clumps = (4, 4, 5, 4)[variant % 4]
    clump_centers = scatter_points(rng, n_clumps, half_ext=28.0, min_dist=15.0)

    t_idx = 0
    for ccx, ccy in clump_centers:
        # Each clump has 3-4 tightly grouped overlapping tufts so it reads lush yet open
        sub_n = int(rng.integers(3, 5))
        for si in range(sub_n):
            a = float(rng.uniform(0.0, 2.0 * math.pi))
            r = 0.0 if si == 0 else float(rng.uniform(3.0, 6.2))
            px = max(-34.0, min(34.0, ccx + math.cos(a) * r))
            py = max(-34.0, min(34.0, ccy + math.sin(a) * r))
            h_max = 13.0 if si == 0 else 9.4
            add_grass_tuft(
                canvas, px, py, rng,
                n_blades=int(rng.integers(5, 9)),
                h_range=(4.8, h_max),
                lean_scale=0.64,
                breeze=(0.05, 0.03),
                rx0_range=(0.98, 1.32),
                ry0_range=(0.64, 0.84),
                t_lo=0.06,
                t_hi=0.93,
                segments=6,
                seed_base=seed * 100 + t_idx * 23,
            )
            t_idx += 1

    # Weathered mossy pebbles scattered organically near tufts
    n_peb = (2, 3, 2, 2)[variant % 4]
    peb_pts = scatter_points(rng, n_peb, half_ext=27.0, min_dist=14.0)
    for idx, (px, py) in enumerate(peb_pts):
        add_mossy_pebble(canvas, px, py, rng, scale=float(rng.uniform(0.84, 1.24)), seed=seed * 300 + idx * 51)

    # Tiny clover patch & optional stray buttercup bud on one variant
    add_clover_cushion(canvas, float(rng.uniform(-20, 20)), float(rng.uniform(-20, 20)), rng, n_clovers=3, with_white_specks=(variant == 2), seed_base=seed * 220)
    if variant == 3:
        add_wildflower(canvas, clump_centers[0][0] + 2.5, clump_centers[0][1] - 2.0, "buttercup", rng, height=11.5, size_scale=0.88, seed=seed * 410)

    bake_meadow_tactile_shading(canvas, is_turf=False)
    return canvas


def build_short_tile(variant: int, seed: int) -> VoxelCanvas:
    """Category 5: Short Grazed Lawn (4 variants) — velvety 3-7v tufts, sunlit warmth & white clover."""
    rng = np.random.default_rng(seed)
    canvas = _new_carpet_canvas(nz=16)

    # Dense velvety carpet of low tufts (3-7v tall) reaching all the way to tile edges
    n_tufts = (112, 106, 116, 108)[variant % 4]
    pts = scatter_points(rng, n_tufts, half_ext=41.6, min_dist=3.6)
    pts.extend(scatter_perimeter_points(rng, per_edge=10, edge_pos=41.6, jitter_in=2.2))

    for idx, (px, py) in enumerate(pts):
        add_grass_tuft(
            canvas, px, py, rng,
            n_blades=int(rng.integers(5, 9)),
            h_range=(3.2, 7.2),
            lean_scale=0.56,
            breeze=(0.04, 0.02),
            rx0_range=(0.94, 1.24),
            ry0_range=(0.64, 0.84),
            t_lo=0.16,  # Warmer sunlit lawn tone
            t_hi=0.98,
            segments=5,
            add_root_mound=True,
            seed_base=seed * 100 + idx * 13,
        )

    # Abundant clover cushions with delicate white clover specks
    clv_pts = scatter_points(rng, 6, half_ext=35.0, min_dist=11.0)
    for idx, (cx, cy) in enumerate(clv_pts):
        add_clover_cushion(
            canvas, cx, cy, rng,
            n_clovers=int(rng.integers(3, 5)),
            with_white_specks=True,
            seed_base=seed * 200 + idx * 37,
        )

    if variant == 2:
        add_mossy_pebble(canvas, float(rng.uniform(-22, 22)), float(rng.uniform(-22, 22)), rng, scale=0.82, seed=seed * 333)

    bake_meadow_tactile_shading(canvas, is_turf=False)
    return canvas


def build_long_tile(variant: int, seed: int) -> VoxelCanvas:
    """Category 6: Lush Long Grass (4 variants) — tall waving shin-high plumes (14-28v) + wheat-gold seedheads."""
    rng = np.random.default_rng(seed)
    canvas = _new_carpet_canvas(nz=36)

    # Coherent pastoral breeze sweeping gracefully across the waving meadow
    breezes = [(0.28, 0.14), (0.24, 0.18), (0.32, 0.10), (0.26, 0.16)]
    breeze = breezes[variant % 4]

    # Dense lush overlapping meadow plumes waving in unison all the way across edges
    pts = scatter_points(rng, 78, half_ext=41.5, min_dist=4.4)
    pts.extend(scatter_perimeter_points(rng, per_edge=8, edge_pos=41.4, jitter_in=2.4))
    for idx, (px, py) in enumerate(pts):
        add_grass_tuft(
            canvas, px, py, rng,
            n_blades=int(rng.integers(6, 9)),
            h_range=(13.5, 25.5),
            lean_scale=0.50,
            breeze=breeze,
            rx0_range=(1.05, 1.42),
            ry0_range=(0.68, 0.90),
            t_lo=0.02,
            t_hi=0.99,
            segments=8,
            add_root_mound=True,
            seed_base=seed * 100 + idx * 29,
        )

    # Warm wheat-gold seedheads / foxtail plumes arching above the sunlit meadow
    n_seeds = (14, 16, 13, 17)[variant % 4]
    seed_pts = scatter_points(rng, n_seeds, half_ext=36.0, min_dist=9.2)
    for idx, (sx, sy) in enumerate(seed_pts):
        add_wheat_seedhead_plume(
            canvas, sx, sy, rng,
            breeze=breeze,
            h_range=(20.5, 29.5),
            seed=seed * 500 + idx * 41,
        )

    bake_meadow_tactile_shading(canvas, is_turf=False)
    return canvas


# -----------------------------------------------------------------------------
# Master Tile Manifest (28 Tiles across 6 Categories)
# -----------------------------------------------------------------------------

CATEGORIES = [
    ("turf",    "BASE TURF DIAMONDS (4)",     4, build_turf_tile,   ["TURF 0", "TURF 1", "TURF 2", "TURF 3"]),
    ("plain",   "PLAIN ANKLE MEADOW (6)",     6, build_plain_tile,  ["PLAIN 0", "PLAIN 1", "PLAIN 2", "PLAIN 3", "PLAIN 4", "PLAIN 5"]),
    ("flowers", "WILDFLOWER DRIFTS (6)",      6, build_flower_tile, ["BUTTERCUP", "SNOW DAISY", "SCARLET POPPY", "WILD VIOLET", "BLUEBELL", "STORYBOOK MIX"]),
    ("sparse",  "SPARSE EDGE TUFTS (4)",      4, build_sparse_tile, ["SPARSE 0", "SPARSE 1", "SPARSE 2", "SPARSE 3"]),
    ("short",   "SHORT GRAZED LAWN (4)",      4, build_short_tile,  ["SHORT 0", "SHORT 1", "SHORT 2", "SHORT 3"]),
    ("long",    "LUSH LONG GRASS (4)",        4, build_long_tile,   ["LONG 0", "LONG 1", "LONG 2", "LONG 3"]),
]

def all_tile_specs() -> list[dict]:
    specs = []
    for cat_idx, (cat_key, cat_title, count, builder, labels) in enumerate(CATEGORIES):
        for v in range(count):
            specs.append({
                "id": f"{cat_key}_{v}",
                "category": cat_key,
                "cat_title": cat_title,
                "variant": v,
                "label": labels[v],
                "builder": builder,
                "seed": 1000 + cat_idx * 100 + v * 17,
                "is_turf": (cat_key == "turf"),
            })
    return specs


# -----------------------------------------------------------------------------
# Blender Culled-Quad Mesh Builder & Persistent Cycles Rig
# -----------------------------------------------------------------------------

def _make_meadow_materials() -> dict[int, bpy.types.Material]:
    mats = {}
    for mat_id, spec in _MEADOW_MAT_SPECS.items():
        mat = bpy.data.materials.new(spec["name"])
        if mat.node_tree is None:
            mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        attr_n = nt.nodes.new("ShaderNodeAttribute")
        attr_n.attribute_name = "Col"

        nt.links.new(attr_n.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = spec.get("roughness", 0.65)
        bsdf.inputs["Metallic"].default_value = spec.get("metallic", 0.0)
        if "specular" in spec and "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec["specular"]

        sss_w = spec.get("sss_weight", 0.0)
        if sss_w > 0.0 and "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = sss_w
            if "Subsurface Scale" in bsdf.inputs:
                bsdf.inputs["Subsurface Scale"].default_value = spec.get("sss_scale", 0.007)
            if "sss_radius" in spec and "Subsurface Radius" in bsdf.inputs:
                bsdf.inputs["Subsurface Radius"].default_value = spec["sss_radius"]

        nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
        mats[mat_id] = mat
    return mats


def build_meadow_mesh(
    canvas: VoxelCanvas,
    materials: dict[int, bpy.types.Material],
    vox_size: float = VOX_SIZE,
    cull_xy_border: bool = False,
) -> tuple[list[bpy.types.Object], int]:
    """Build culled-quad 1:1:1 cubic voxel meshes strictly at canvas world coordinates.

    When `cull_xy_border=True` (used for flush Base Turf diamonds), outer vertical walls along
    the X/Y perimeter are culled so adjacent turf diamonds fuse with zero shadowed border steps!
    """
    occ = canvas.occ
    rgb = canvas.rgb
    mats = canvas.mat
    gx0, gy0, gz0 = canvas.origin
    vs32 = np.float32(vox_size)

    if not np.any(occ):
        return [], 0

    eff_mats = np.where(occ & (mats == 0), np.uint8(MAT_GRASS), mats)
    pad = np.pad(occ, 1, mode="constant", constant_values=False)
    nx, ny, nz = occ.shape

    objs = []
    total_faces = 0

    for mat_id, mat_obj in materials.items():
        mat_mask = occ & (eff_mats == mat_id)
        if not np.any(mat_mask):
            continue

        verts_list = []
        cols_list = []
        n_quads = 0

        for (dx, dy, dz), corners in _FACE_DEFS:
            if cull_xy_border and dz == -1:
                continue
            nbr = pad[1 + dx:nx + 1 + dx, 1 + dy:ny + 1 + dy, 1 + dz:nz + 1 + dz]
            vis = mat_mask & (~nbr)
            if cull_xy_border:
                if dx == 1:
                    vis[-1, :, :] = False
                elif dx == -1:
                    vis[0, :, :] = False
                elif dy == 1:
                    vis[:, -1, :] = False
                elif dy == -1:
                    vis[:, 0, :] = False
            if not np.any(vis):
                continue

            ii, jj, kk = np.where(vis)
            m = len(ii)

            cx = (ii.astype(np.float32) + np.float32(gx0)) * vs32
            cy = (jj.astype(np.float32) + np.float32(gy0)) * vs32
            cz = (kk.astype(np.float32) + np.float32(gz0)) * vs32
            centers = np.stack([cx, cy, cz], axis=1)

            c_arr = np.array(corners, dtype=np.float32) * vs32
            quad_v = (centers[:, None, :] + c_arr[None, :, :]).reshape(-1, 3)
            verts_list.append(quad_v)

            col_rgb = rgb[ii, jj, kk]
            rgba = np.concatenate([col_rgb, np.ones((m, 1), dtype=np.float32)], axis=1)
            quad_c = np.repeat(rgba[:, None, :], 4, axis=1).reshape(-1, 4)
            cols_list.append(quad_c)
            n_quads += m

        if n_quads == 0:
            continue

        all_verts = np.ascontiguousarray(np.concatenate(verts_list, axis=0), dtype=np.float32)
        all_cols = np.ascontiguousarray(np.concatenate(cols_list, axis=0), dtype=np.float32)
        total_faces += n_quads

        mesh = bpy.data.meshes.new(f"TileMesh_{mat_id}")
        mesh.vertices.add(len(all_verts))
        mesh.vertices.foreach_set("co", all_verts.ravel())

        n_loops = n_quads * 4
        mesh.loops.add(n_loops)
        mesh.loops.foreach_set("vertex_index", np.arange(n_loops, dtype=np.int32))

        mesh.polygons.add(n_quads)
        mesh.polygons.foreach_set("loop_start", np.arange(0, n_loops, 4, dtype=np.int32))
        mesh.polygons.foreach_set("loop_total", np.full(n_quads, 4, dtype=np.int32))
        mesh.update()

        col_attr = mesh.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
        col_attr.data.foreach_set("color", all_cols.ravel())
        mesh.materials.append(mat_obj)

        obj = bpy.data.objects.new(f"TileObj_{mat_id}", mesh)
        bpy.context.scene.collection.objects.link(obj)
        objs.append(obj)

    return objs, total_faces


def setup_meadow_render_scene(samples: int = DEFAULT_SAMPLES):
    """Set up persistent Cycles isometric scene matching render_grass.py & Ophidian SE lighting."""
    scene = C.reset()
    scene.cycles.samples = int(samples)
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.render.film_transparent = True
    scene.render.filter_size = 0.9
    scene.render.use_persistent_data = True

    # Exact render_grass.py camera framing at ART_SCALE=2.0:
    # Render 256x256 with ortho_scale /= 2 -> downsample 2x -> 128x128 where 1.0u x 1.0u sits in bottom 128x64!
    cam = C.camera(
        round(128 * C.ART_SCALE),
        round(128 * C.ART_SCALE),
        base_from_bottom=round(32 * C.ART_SCALE),
        ss=1,
    )
    cam.data.ortho_scale /= 2.0

    # Match Ophidian SE sun direction (upper-left key, lower-right shadow) with soft localized contact shadows
    C.lights(strength=3.45, warm=True)
    if "Sun" in bpy.data.lights:
        sun = bpy.data.lights["Sun"]
        sun.angle = math.radians(22.0)  # Soft pastoral sun -> localized tuft contact shadows, zero dark border stripes
        sun.color = (1.0, 0.96, 0.86)
    if "Fill" in bpy.data.lights:
        fill = bpy.data.lights["Fill"]
        fill.energy = 0.66
        fill.angle = math.radians(52.0)
        fill.color = (0.78, 0.88, 1.0)

    # Cool sunlit sky fill so grass roots stay rich emerald rather than dark rings
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.68, 0.76, 0.84, 1.0)
    bg.inputs["Strength"].default_value = 0.90

    # Slightly inset shadow catcher (size=0.98) so soft contact shadows stay directly under blades
    # and never paint a dark seam line along tile diamond boundaries
    sc_plane = C.shadow_catcher(size=0.98)
    sc_plane.name = "MeadowShadowCatcher"

    materials = _make_meadow_materials()
    return scene, sc_plane, materials


def _clear_tile_objs(objs: list[bpy.types.Object]) -> None:
    for obj in objs:
        mesh = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh and mesh.users == 0:
            bpy.data.meshes.remove(mesh)


def render_single_tile(
    spec: dict,
    scene,
    sc_plane,
    materials: dict[int, bpy.types.Material],
    out_png: str,
    tmp_2x_png: str,
) -> dict:
    """Sculpt, mesh, Cycles-render (256x256 -> 2x downsample -> 128x128), and return metrics."""
    t0 = time.perf_counter()
    canvas = spec["builder"](spec["variant"], spec["seed"])
    t_sculpt = time.perf_counter() - t0

    t1 = time.perf_counter()
    sc_plane.hide_render = bool(spec["is_turf"])
    objs, quad_count = build_meadow_mesh(
        canvas, materials, vox_size=VOX_SIZE, cull_xy_border=bool(spec["is_turf"]),
    )
    t_mesh = time.perf_counter() - t1

    t2 = time.perf_counter()
    scene.render.filepath = tmp_2x_png
    bpy.ops.render.render(write_still=True)
    px_2x = C.load_rgba(tmp_2x_png)
    px_1x = C.downsample(px_2x, 2)
    C.save_rgba(px_1x, out_png)
    t_render = time.perf_counter() - t2

    _clear_tile_objs(objs)
    if os.path.exists(tmp_2x_png):
        os.remove(tmp_2x_png)

    solid_vox = int(np.count_nonzero(canvas.occ))
    alpha_cov = float(np.mean(px_1x[..., 3] > 0.05))
    return {
        "id": spec["id"],
        "solid_vox": solid_vox,
        "quads": quad_count,
        "alpha_cov": alpha_cov,
        "shape": px_1x.shape,
        "t_sculpt": t_sculpt,
        "t_mesh": t_mesh,
        "t_render": t_render,
        "t_total": t_sculpt + t_mesh + t_render,
    }


# -----------------------------------------------------------------------------
# Pure-NumPy Image Compositing & Board Generators
# -----------------------------------------------------------------------------

def alpha_over(dst: np.ndarray, src: np.ndarray, x0: int, y0: int) -> None:
    """Composite RGBA float32 `src` onto `dst` at top-left (x0, y0) using straight alpha-over."""
    dh, dw = dst.shape[:2]
    sh, sw = src.shape[:2]

    sx0 = max(0, -x0)
    sy0 = max(0, -y0)
    dx0 = max(0, x0)
    dy0 = max(0, y0)

    cw = min(sw - sx0, dw - dx0)
    ch = min(sh - sy0, dh - dy0)
    if cw <= 0 or ch <= 0:
        return

    s = src[sy0:sy0 + ch, sx0:sx0 + cw]
    d = dst[dy0:dy0 + ch, dx0:dx0 + cw]
    sa = s[..., 3:4]
    da = d[..., 3:4]
    out_a = sa + da * (np.float32(1.0) - sa)
    safe_a = np.maximum(out_a, np.float32(1e-6))
    out_rgb = (s[..., :3] * sa + d[..., :3] * da * (np.float32(1.0) - sa)) / safe_a
    d[..., :3] = np.where(out_a > np.float32(1e-6), out_rgb, np.float32(0.0))
    d[..., 3:4] = out_a


def upscale_nearest(img: np.ndarray, factor: int) -> np.ndarray:
    """Crisp nearest-neighbor integer upscale for pixel-accurate inspection."""
    if factor <= 1:
        return img
    return np.repeat(np.repeat(img, factor, axis=0), factor, axis=1)


def draw_iso_diamond_guide(img: np.ndarray, x0: int, y0: int, cell_size: int, color=(0.32, 0.38, 0.30)) -> None:
    """Draw a subtle isometric diamond outline inside a display cell so boundaries read clearly."""
    cx = x0 + cell_size // 2
    cy = y0 + cell_size - cell_size // 4
    hw = cell_size // 2
    hh = cell_size // 4
    col = np.array(color, dtype=np.float32)
    h, w = img.shape[:2]

    pts = [
        (cx, cy - hh),
        (cx + hw - 1, cy),
        (cx, cy + hh - 1),
        (cx - hw, cy),
    ]
    for i in range(4):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % 4]
        steps = max(abs(bx - ax), abs(by - ay))
        for s in range(steps + 1):
            t = s / float(max(steps, 1))
            px = int(round(ax + (bx - ax) * t))
            py = int(round(ay + (by - ay) * t))
            if 0 <= px < w and 0 <= py < h:
                img[py, px, :3] = img[py, px, :3] * 0.55 + col * 0.45
                img[py, px, 3] = 1.0


def build_asset_sheet(out_path: str) -> None:
    """Compose meadow_grass_asset_sheet.png: 28 tiles in 6 labeled rows at 2x (256x256) + 1:1 native strip."""
    cell_2x = 256
    pad = 14
    max_cols = 6
    header_h = 56
    row_hdr_h = 30
    lbl_h = 22
    strip_hdr_h = 34
    strip_h = 128

    W = pad * (max_cols + 1) + cell_2x * max_cols
    rows_h = len(CATEGORIES) * (row_hdr_h + cell_2x + lbl_h + pad)
    H = header_h + rows_h + strip_hdr_h + strip_h + lbl_h + pad * 2

    board = np.zeros((H, W, 4), dtype=np.float32)
    bg_col = np.array([0.105, 0.118, 0.108], dtype=np.float32)
    card_col = np.array([0.145, 0.165, 0.148], dtype=np.float32)
    hdr_col = np.array([0.075, 0.088, 0.078], dtype=np.float32)
    board[..., :3] = bg_col
    board[..., 3] = 1.0
    board[:header_h, :, :3] = hdr_col

    draw_text_centered(
        board,
        "MEADOW GRASS REDESIGN - VIBRANT FANTASY PASTORAL (84 VOX/U, 28 TILES)",
        W // 2, 12, scale=2, color=(0.94, 0.96, 0.82),
    )
    draw_text_centered(
        board,
        "2X CRISP DISPLAY CELLS (256PX FROM 128PX NATIVE A 2.0) - SERPENT DETAIL PARITY",
        W // 2, 34, scale=2, color=(0.68, 0.82, 0.64),
    )

    # Load turf_0 for subtle composited native strip preview
    turf0_path = os.path.join(TILES_DIR, "turf_0.png")
    turf0 = C.load_rgba(turf0_path) if os.path.exists(turf0_path) else None

    y_cur = header_h + pad // 2
    for cat_key, cat_title, count, _builder, labels in CATEGORIES:
        # Category row bar
        board[y_cur:y_cur + row_hdr_h - 4, pad:W - pad, :3] = np.array([0.13, 0.165, 0.135], dtype=np.float32)
        draw_text(board, cat_title, pad + 10, y_cur + 7, scale=2, color=(0.86, 0.95, 0.70))
        y_cur += row_hdr_h

        for v in range(count):
            tid = f"{cat_key}_{v}"
            tp = os.path.join(TILES_DIR, f"{tid}.png")
            x0 = pad + v * (cell_2x + pad)

            # Card backdrop
            board[y_cur:y_cur + cell_2x, x0:x0 + cell_2x, :3] = card_col
            if cat_key != "turf":
                draw_iso_diamond_guide(board, x0, y_cur, cell_2x)

            if os.path.exists(tp):
                im_1x = C.load_rgba(tp)
                im_2x = upscale_nearest(im_1x, 2)
                alpha_over(board, im_2x, x0, y_cur)

            draw_text_centered(board, labels[v], x0 + cell_2x // 2, y_cur + cell_2x + 5, scale=2, color=(0.88, 0.90, 0.84))

        y_cur += cell_2x + lbl_h + pad

    # Bottom 1:1 Native Strip (128x128 pixels — representative samples from every category, composited on turf_0)
    board[y_cur:y_cur + strip_hdr_h - 4, pad:W - pad, :3] = np.array([0.13, 0.165, 0.135], dtype=np.float32)
    draw_text(board, "1:1 NATIVE A 2.0 STRIP (128X128 PX - COMPOSITED ON BASE TURF)", pad + 10, y_cur + 9, scale=2, color=(0.94, 0.90, 0.62))
    y_cur += strip_hdr_h

    native_samples = [
        ("turf_0",    "TURF 0"),
        ("plain_0",   "PLAIN"),
        ("plain_3",   "PEBBLE"),
        ("flowers_0", "B.CUP"),
        ("flowers_1", "DAISY"),
        ("flowers_2", "POPPY"),
        ("flowers_3", "VIOLET"),
        ("flowers_4", "B.BELL"),
        ("flowers_5", "MIXED"),
        ("sparse_0",  "SPARSE"),
        ("short_0",   "SHORT"),
        ("long_0",    "LONG"),
    ]
    n_s = len(native_samples)
    s_gap = 6
    strip_total_w = n_s * 128 + (n_s - 1) * s_gap
    sx_start = max(pad, (W - strip_total_w) // 2)

    for idx, (tid, short_lbl) in enumerate(native_samples):
        x0 = sx_start + idx * (128 + s_gap)
        board[y_cur:y_cur + 128, x0:x0 + 128, :3] = card_col
        if turf0 is not None and not tid.startswith("turf_"):
            alpha_over(board, turf0, x0, y_cur)
        tp = os.path.join(TILES_DIR, f"{tid}.png")
        if os.path.exists(tp):
            alpha_over(board, C.load_rgba(tp), x0, y_cur)
        draw_text_centered(board, short_lbl, x0 + 64, y_cur + 132, scale=2, color=(0.84, 0.88, 0.80))

    C.save_rgba(board, out_path)
    print(f"[SHEET] Saved {out_path} ({W}x{H})", flush=True)


def _render_5x5_iso_patch(
    turf_tiles: list[np.ndarray],
    carpet_map: dict[str, list[np.ndarray]],
    ophidian_img: np.ndarray | None,
    bg_rgb=(0.11, 0.125, 0.112),
) -> np.ndarray:
    """Composite a 5x5 seamlessly tiled isometric meadow patch + Ophidian Warrior at exact 1:1 scale."""
    # 5x5 isometric grid of 128x64 diamonds:
    # Horizontal span = 5 * 128 = 640 px; Vertical diamond span = 5 * 64 = 320 px + 64 px top grass headroom
    patch_w = 664
    patch_h = 416
    origin_x = patch_w // 2
    origin_y = 92  # Diamond center of backmost tile (0, 0)

    patch = np.zeros((patch_h, patch_w, 4), dtype=np.float32)
    patch[..., :3] = np.array(bg_rgb, dtype=np.float32)
    patch[..., 3] = 1.0

    # Shared pastoral meadow layout across both BEFORE and AFTER for true apples-to-apples comparison
    # (gx, gy) in 0..4, with Ophidian Warrior standing squarely on center tile (2, 2)
    layout = [
        # gy = 0 (back-left -> back-right)
        ["long",    "long",    "plain",   "flowers", "plain"],
        # gy = 1
        ["long",    "flowers", "plain",   "plain",   "flowers"],
        # gy = 2 (center row: Ophidian on (2, 2)!)
        ["plain",   "plain",   "plain",   "short",   "flowers"],
        # gy = 3
        ["flowers", "short",   "short",   "plain",   "sparse"],
        # gy = 4 (front)
        ["plain",   "flowers", "plain",   "sparse",  "sparse"],
    ]

    # Deterministic per-cell variant selection
    def cell_pick(gx: int, gy: int, arr: list[np.ndarray], salt: int = 0) -> np.ndarray:
        idx = (gx * 7 + gy * 13 + salt * 5) % len(arr)
        return arr[idx]

    # Pass 1: All 25 Base Turf Diamonds in back-to-front painter's order (gx + gy)
    for diag in range(9):
        for gx in range(5):
            gy = diag - gx
            if 0 <= gy < 5:
                cx = origin_x + (gx - gy) * 64
                cy = origin_y + (gx + gy) * 32
                turf = cell_pick(gx, gy, turf_tiles, salt=1)
                alpha_over(patch, turf, cx - 64, cy - 96)

    # Pass 2: All 25 Grass Carpets in back-to-front painter's order
    fl_counter = 0
    for diag in range(9):
        for gx in range(5):
            gy = diag - gx
            if 0 <= gy < 5:
                cx = origin_x + (gx - gy) * 64
                cy = origin_y + (gx + gy) * 32
                cat = layout[gy][gx]
                pool = carpet_map.get(cat) or carpet_map["plain"]
                if cat == "flowers":
                    carpet = pool[fl_counter % len(pool)]
                    fl_counter += 1
                else:
                    carpet = cell_pick(gx, gy, pool, salt=3)
                alpha_over(patch, carpet, cx - 64, cy - 96)

    # Pass 3: Composite Ophidian Warrior at exact 1:1 world scale on center tile (2, 2)
    # In render_tier1.py: ophidian_warrior_se.png is 256x256 with base_from_bottom=60 -> origin at (128, 196)!
    if ophidian_img is not None:
        cx_mid = origin_x + (2 - 2) * 64
        cy_mid = origin_y + (2 + 2) * 32
        alpha_over(patch, ophidian_img, cx_mid - 128, cy_mid - 196)

    return patch


def build_tiled_comparison(out_path: str) -> None:
    """Compose meadow_grass_tiled_comparison.png: 5x5 BEFORE vs AFTER at 1:1 & 2x zoom + Ophidian."""
    if not (os.path.exists(LIVE_TERRAIN_PATH) and os.path.exists(LIVE_GRASS_PATH)):
        print("[WARN] Missing live terrain.png or grass.png; skipping tiled comparison.", flush=True)
        return

    # Slice BEFORE live tiles (assets/rendered/terrain.png row 1 cols 0..7, assets/rendered/grass.png)
    live_terrain = C.load_rgba(LIVE_TERRAIN_PATH)
    live_grass = C.load_grass(LIVE_GRASS_PATH)
    cell = 128

    before_turf = [live_terrain[cell:2 * cell, c * cell:(c + 1) * cell] for c in range(8)]

    def slice_live_grass(indices: list[int]) -> list[np.ndarray]:
        return [live_grass[0:cell, i * cell:(i + 1) * cell] for i in indices]

    before_carpets = {
        "plain":   slice_live_grass([0, 1, 2, 3, 4, 5, 11]),
        "flowers": slice_live_grass([6, 7, 8, 9, 10]),
        "sparse":  slice_live_grass([12, 13, 14, 15]),
        "short":   slice_live_grass([16, 17, 18, 19, 20, 21]),
        "long":    slice_live_grass([22, 23, 24, 25, 26, 27]),
    }

    # Load AFTER redesigned tiles
    def load_cat(cat_key: str, count: int) -> list[np.ndarray]:
        out = []
        for v in range(count):
            p = os.path.join(TILES_DIR, f"{cat_key}_{v}.png")
            if os.path.exists(p):
                out.append(C.load_rgba(p))
        return out

    after_turf = load_cat("turf", 4)
    after_carpets = {
        "plain":   load_cat("plain", 6),
        "flowers": load_cat("flowers", 6),
        "sparse":  load_cat("sparse", 4),
        "short":   load_cat("short", 4),
        "long":    load_cat("long", 4),
    }
    if not after_turf or not after_carpets["plain"]:
        print("[WARN] Missing redesigned tiles for tiled comparison.", flush=True)
        return

    ophid = C.load_rgba(OPHIDIAN_SE_PATH) if os.path.exists(OPHIDIAN_SE_PATH) else None

    patch_before = _render_5x5_iso_patch(before_turf, before_carpets, ophid)
    patch_after = _render_5x5_iso_patch(after_turf, after_carpets, ophid)

    ph, pw = patch_before.shape[:2]

    # 2x Close-Up Zoom crop centered squarely on the Ophidian Warrior & surrounding meadow (332x240 -> 664x480)
    crop_w, crop_h = pw // 2, 240
    cx0 = (pw - crop_w) // 2
    cy0 = 76
    zoom_before = upscale_nearest(patch_before[cy0:cy0 + crop_h, cx0:cx0 + crop_w], 2)
    zoom_after = upscale_nearest(patch_after[cy0:cy0 + crop_h, cx0:cx0 + crop_w], 2)
    zh, zw = zoom_before.shape[:2]

    pad = 16
    header_h = 56
    sub_h = 28
    W = pad * 3 + pw * 2
    H = header_h + sub_h + ph + pad + sub_h + zh + pad

    board = np.zeros((H, W, 4), dtype=np.float32)
    bg_col = np.array([0.095, 0.105, 0.098], dtype=np.float32)
    hdr_col = np.array([0.068, 0.078, 0.070], dtype=np.float32)
    board[..., :3] = bg_col
    board[..., 3] = 1.0
    board[:header_h, :, :3] = hdr_col

    draw_text_centered(
        board,
        "MEADOW GRASS 5X5 TILED COMPARISON - BEFORE VS. AFTER (WITH OPHIDIAN WARRIOR)",
        W // 2, 12, scale=2, color=(0.94, 0.96, 0.82),
    )
    draw_text_centered(
        board,
        "TOP: 1:1 NATIVE PHONE PIXELS (A 2.0)  -  BOTTOM: 2X CLOSE-UP DETAIL PARITY CHECK",
        W // 2, 34, scale=2, color=(0.68, 0.82, 0.64),
    )

    x_left = pad
    x_right = pad * 2 + pw

    # Top row: 1:1 native 5x5 patches
    y_top_lbl = header_h + 6
    y_top_img = header_h + sub_h
    draw_text_centered(board, "BEFORE: LIVE GRASS.PNG + TERRAIN.PNG (1:1)", x_left + pw // 2, y_top_lbl, scale=2, color=(0.86, 0.72, 0.66))
    draw_text_centered(board, "AFTER: VIBRANT FANTASY PASTORAL 84 VOX/U (1:1)", x_right + pw // 2, y_top_lbl, scale=2, color=(0.74, 0.96, 0.68))

    board[y_top_img:y_top_img + ph, x_left:x_left + pw] = patch_before
    board[y_top_img:y_top_img + ph, x_right:x_right + pw] = patch_after

    # Bottom row: 2x zoomed close-up
    y_bot_lbl = y_top_img + ph + pad + 6
    y_bot_img = y_top_img + ph + pad + sub_h
    draw_text_centered(board, "BEFORE: 2X CLOSE-UP (OPHIDIAN ON LIVE GRASS)", x_left + zw // 2, y_bot_lbl, scale=2, color=(0.86, 0.72, 0.66))
    draw_text_centered(board, "AFTER: 2X CLOSE-UP (OPHIDIAN ON PASTORAL MEADOW)", x_right + zw // 2, y_bot_lbl, scale=2, color=(0.74, 0.96, 0.68))

    board[y_bot_img:y_bot_img + zh, x_left:x_left + zw] = zoom_before
    board[y_bot_img:y_bot_img + zh, x_right:x_right + zw] = zoom_after

    C.save_rgba(board, out_path)
    print(f"[COMPARE] Saved {out_path} ({W}x{H})", flush=True)


# -----------------------------------------------------------------------------
# CLI Entry Point
# -----------------------------------------------------------------------------

def _parse_args(argv: list[str]) -> dict:
    opts = {
        "samples": DEFAULT_SAMPLES,
        "only": None,
        "smoke": None,
        "compose_only": False,
    }
    for a in argv:
        if a == "--fast":
            opts["samples"] = 12
        elif a.startswith("--samples="):
            opts["samples"] = max(4, int(a.split("=", 1)[1]))
        elif a.startswith("--only="):
            opts["only"] = [s.strip().lower() for s in a.split("=", 1)[1].split(",") if s.strip()]
        elif a == "--smoke":
            opts["smoke"] = "flowers_5"
        elif a.startswith("--smoke="):
            opts["smoke"] = a.split("=", 1)[1].strip().lower()
        elif a == "--compose-only":
            opts["compose_only"] = True
    return opts


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = _parse_args(argv)

    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(TILES_DIR, exist_ok=True)

    t0_all = time.perf_counter()
    manifest = all_tile_specs()

    if opts["smoke"]:
        target_id = opts["smoke"]
        matches = [s for s in manifest if s["id"] == target_id or s["category"] == target_id]
        if not matches:
            raise ValueError(f"Unknown --smoke target {target_id!r}")
        spec = matches[0]
        scene, sc_plane, materials = setup_meadow_render_scene(samples=opts["samples"])
        out_png = os.path.join(TILES_DIR, f"{spec['id']}.png")
        tmp_png = os.path.join(OUT_DIR, f"_tmp_smoke_{spec['id']}.png")
        st = render_single_tile(spec, scene, sc_plane, materials, out_png, tmp_png)
        print(
            f"[SMOKE OK] {st['id']}: shape={st['shape']} vox={st['solid_vox']} quads={st['quads']} "
            f"alpha_cov={st['alpha_cov']:.3f} times=(sculpt {st['t_sculpt']:.2f}s, "
            f"mesh {st['t_mesh']:.2f}s, render {st['t_render']:.2f}s, total {st['t_total']:.2f}s) -> {out_png}",
            flush=True,
        )
        return

    if not opts["compose_only"]:
        if opts["only"]:
            wanted = set(opts["only"])
            selected = [s for s in manifest if s["category"] in wanted or s["id"] in wanted]
        else:
            selected = manifest

        scene, sc_plane, materials = setup_meadow_render_scene(samples=opts["samples"])
        tmp_png = os.path.join(OUT_DIR, "_tmp_tile_2x.png")

        for idx, spec in enumerate(selected, 1):
            out_png = os.path.join(TILES_DIR, f"{spec['id']}.png")
            st = render_single_tile(spec, scene, sc_plane, materials, out_png, tmp_png)
            print(
                f"[GRASS {idx:02d}/{len(selected):02d}] {st['id']:10s}: vox={st['solid_vox']:6d} "
                f"quads={st['quads']:6d} cov={st['alpha_cov']:.2f} "
                f"t=({st['t_sculpt']:.2f}s+{st['t_mesh']:.2f}s+{st['t_render']:.2f}s={st['t_total']:.2f}s)",
                flush=True,
            )

    # Compose Asset Sheet & 5x5 Before-vs-After Tiled Comparison
    build_asset_sheet(os.path.join(OUT_DIR, "meadow_grass_asset_sheet.png"))
    build_tiled_comparison(os.path.join(OUT_DIR, "meadow_grass_tiled_comparison.png"))

    total_s = time.perf_counter() - t0_all
    print(f"[DONE] Meadow Grass pipeline finished in {total_s:.2f}s", flush=True)


if __name__ == "__main__":
    main()
