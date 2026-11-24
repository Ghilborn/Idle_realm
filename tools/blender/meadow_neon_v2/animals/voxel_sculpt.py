"""Tactile Voxel Animal Sculpting Toolkit (Meadow Neon V2).

Built fresh on top of `hero_v6.sdf_core.VoxelCanvas` to achieve the crisp,
stepped cubic-voxel craft, directional tufted fur/bristle ridges, and
high-contrast mottled palettes of the dark-medieval animal reference.

Canonical Coordinate Contract (1 unit = 1 voxel, world voxel size = 0.0125u):
    - -Y: front (head / snout / nose)
    - +Y: back (rump / tail)
    - +X: animal's anatomical left (viewer's left in front view)
    - -X: animal's anatomical right
    - +Z: up (Z = 0 ground plane)
"""

from __future__ import annotations

import math
import os
import sys
import numpy as np

# Ensure tools/blender is importable so hero_v6.sdf_core resolves cleanly
_BLENDER_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from hero_v6.sdf_core import (
    VoxelCanvas,
    MAT_EMPTY,
    MAT_SKIN,
    MAT_HAIR,
    MAT_EYE,
    MAT_CLOTH,
    MAT_LEATHER,
    MAT_STEEL,
    MAT_GOLD,
    MAT_EMISSIVE,
    hex_to_lin,
    srgb_to_lin,
    lin_to_srgb,
    smin,
    smax,
    sd_sphere,
    sd_ellipsoid,
    sd_rotated_ellipsoid,
    sd_capsule,
    sd_tapered_capsule,
    sd_elliptic_capsule,
    sd_box,
    sd_rounded_box,
    sd_curved_tuft,
    face_neighbor_count,
    box_sum_3d,
    gaussian_smooth_3d,
)

# Unified tactile voxel size across all Meadow animals (~80 voxels per world unit)
# Wolf shoulder 0.85u -> 68v (hackles/ears 1.05u -> 84v, length 1.40u -> 112v)
# Boar crest 0.82u -> 66v (length 1.25u -> 100v)
# Deer shoulder 1.05u -> 84v (antler tips 1.68u -> 134v, length 1.30u -> 104v)
VOX_SIZE = 0.0125

# Material semantic aliases mapped to HeroV6 materials
MAT_FUR = MAT_CLOTH       # Matte tactile fur (roughness 0.85, low spec)
MAT_BRISTLE = MAT_HAIR    # Slightly sheen bristle/hackle/mane hair
MAT_HORN = MAT_LEATHER    # Semi-matte weathered bone / antler / tusk / hoof
MAT_NOSE = MAT_LEATHER    # Moist-matte snout / nose leather
MAT_FLESH = MAT_SKIN      # Inner mouth / tongue / pinkish snout tip
MAT_GLOW_EYE = MAT_EMISSIVE  # Piercing luminous eye pupil/iris accent


# -----------------------------------------------------------------------------
# Deterministic Pure-NumPy 3D Value Noise & Fur-Cluster Mottling
# -----------------------------------------------------------------------------

def _hash3(ix: np.ndarray, iy: np.ndarray, iz: np.ndarray, seed: int = 0) -> np.ndarray:
    """Fast deterministic uint32 spatial hash mapped to float32 [0, 1]."""
    h = (
        ix.astype(np.uint32) * np.uint32(374761393)
        + iy.astype(np.uint32) * np.uint32(668265263)
        + iz.astype(np.uint32) * np.uint32(2147483647)
        + np.uint32((int(seed) * 1597334677) & 0xFFFFFFFF)
    )
    h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177)
    h = h ^ (h >> np.uint32(16))
    return (h & np.uint32(0x00FFFFFF)).astype(np.float32) * np.float32(1.0 / 16777215.0)


def value_noise_3d(x, y, z, scale=(4.0, 4.0, 4.0), seed: int = 0) -> np.ndarray:
    """Smooth trilinear 3D value noise in [0, 1] with anisotropic scale=(sx, sy, sz)."""
    sx, sy, sz = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
    px = x * np.float32(1.0 / max(float(sx), 1e-4))
    py = y * np.float32(1.0 / max(float(sy), 1e-4))
    pz = z * np.float32(1.0 / max(float(sz), 1e-4))

    ix = np.floor(px).astype(np.int32)
    iy = np.floor(py).astype(np.int32)
    iz = np.floor(pz).astype(np.int32)

    fx = (px - ix).astype(np.float32)
    fy = (py - iy).astype(np.float32)
    fz = (pz - iz).astype(np.float32)
    # Smoothstep
    ux = fx * fx * (np.float32(3.0) - np.float32(2.0) * fx)
    uy = fy * fy * (np.float32(3.0) - np.float32(2.0) * fy)
    uz = fz * fz * (np.float32(3.0) - np.float32(2.0) * fz)

    c000 = _hash3(ix,     iy,     iz,     seed)
    c100 = _hash3(ix + 1, iy,     iz,     seed)
    c010 = _hash3(ix,     iy + 1, iz,     seed)
    c110 = _hash3(ix + 1, iy + 1, iz,     seed)
    c001 = _hash3(ix,     iy,     iz + 1, seed)
    c101 = _hash3(ix + 1, iy,     iz + 1, seed)
    c011 = _hash3(ix,     iy + 1, iz + 1, seed)
    c111 = _hash3(ix + 1, iy + 1, iz + 1, seed)

    c00 = c000 + (c100 - c000) * ux
    c10 = c010 + (c110 - c010) * ux
    c01 = c001 + (c101 - c001) * ux
    c11 = c011 + (c111 - c011) * ux

    c0 = c00 + (c10 - c00) * uy
    c1 = c01 + (c11 - c01) * uy
    return c0 + (c1 - c0) * uz


def fbm_fur_noise(x, y, z, scale=(3.5, 6.5, 3.5), seed: int = 0) -> np.ndarray:
    """Two-octave directional fur-clump noise in [0, 1] (stretched along Y fur flow)."""
    sx, sy, sz = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
    n1 = value_noise_3d(x, y, z, scale=(sx, sy, sz), seed=seed)
    n2 = value_noise_3d(x, y, z, scale=(sx * 0.45, sy * 0.45, sz * 0.45), seed=seed + 137)
    return (n1 * np.float32(0.68) + n2 * np.float32(0.32)).astype(np.float32)


def palette_lookup(t: np.ndarray, hex_stops: list[str]) -> np.ndarray:
    """Map scalar array t in [0, 1] smoothly (or stepped) across hex palette stops -> linear RGB (..., 3)."""
    cols = np.stack([hex_to_lin(h) for h in hex_stops], axis=0)  # (K, 3)
    k = len(cols)
    if k == 1:
        return np.broadcast_to(cols[0], (*t.shape, 3)).astype(np.float32)
    tc = np.clip(t, np.float32(0.0), np.float32(0.9999)) * np.float32(k - 1)
    idx0 = np.floor(tc).astype(np.int32)
    idx1 = np.minimum(idx0 + 1, k - 1)
    frac = (tc - idx0)[..., None]
    return (cols[idx0] * (np.float32(1.0) - frac) + cols[idx1] * frac).astype(np.float32)


def palette_quantized(t: np.ndarray, hex_stops: list[str]) -> np.ndarray:
    """Quantized crisp voxel-block palette lookup -> linear RGB (..., 3)."""
    cols = np.stack([hex_to_lin(h) for h in hex_stops], axis=0)
    k = len(cols)
    idx = np.clip(np.floor(np.clip(t, 0.0, 0.9999) * k).astype(np.int32), 0, k - 1)
    return cols[idx].astype(np.float32)


# -----------------------------------------------------------------------------
# High-Level Tactile Sculpting Primitives on VoxelCanvas
# -----------------------------------------------------------------------------

def add_tapered_limb(
    canvas: VoxelCanvas,
    points: list[tuple[float, float, float]],
    radii: list[float],
    color,
    mat: int = MAT_FUR,
    part: int = 1,
    joint_bulge: float = 0.0,
    x_scale: float = 1.0,
    rough_amp: float = 0.0,
    rough_seed: int = 11,
    overwrite: bool = True,
):
    """Add an articulated multi-segment limb (capsule chain) with optional joint bulges & fur roughness."""
    assert len(points) == len(radii) and len(points) >= 2
    pts = np.asarray(points, dtype=np.float32)
    r_max = float(max(radii)) + max(0.0, float(joint_bulge)) + abs(float(rough_amp)) + 2.0
    lo = pts.min(axis=0) - r_max
    hi = pts.max(axis=0) + r_max

    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return

    d = np.full(np.broadcast_shapes(x.shape, y.shape, z.shape), np.float32(1e4), dtype=np.float32)
    for i in range(len(points) - 1):
        ax, ay, az = points[i]
        bx, by, bz = points[i + 1]
        ra, rb = float(radii[i]), float(radii[i + 1])
        if abs(x_scale - 1.0) > 1e-3:
            seg = sd_elliptic_capsule(x, y, z, ax, ay, az, bx, by, bz, ra * x_scale, ra, rb * x_scale, rb)
        else:
            seg = sd_tapered_capsule(x, y, z, ax, ay, az, bx, by, bz, ra, rb)
        d = smin(d, seg, k=1.2)
        if joint_bulge > 0.0 and i > 0:
            jb = sd_sphere(x, y, z, ax, ay, az, ra + joint_bulge)
            d = smin(d, jb, k=1.0)

    if rough_amp > 0.0:
        n = value_noise_3d(x, y, z, scale=(2.8, 4.2, 2.8), seed=rough_seed) - np.float32(0.5)
        d = d + n * np.float32(rough_amp * 2.0)

    canvas.fill_mask(sl, d <= np.float32(0.0), color=color, mat=mat, part=part, overwrite=overwrite)


def add_curved_spike(
    canvas: VoxelCanvas,
    p0, p1, p2,
    r0: float, r1: float, r2: float,
    color,
    mat: int = MAT_BRISTLE,
    part: int = 2,
    rx_ratio: float = 0.72,
    tip_sharp: float = 1.15,
    segments: int = 10,
    roll: float = 0.0,
    up_hint=(0.0, 0.0, 1.0),
    overwrite: bool = True,
):
    """Add a sculpted curved voxel fur tuft, bristle spike, horn, tusk, or antler tine."""
    max_r = max(r0, r1, r2) * max(1.0, rx_ratio) + 2.5
    pts = np.asarray([p0, p1, p2], dtype=np.float32)
    lo = pts.min(axis=0) - max_r
    hi = pts.max(axis=0) + max_r

    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return

    d = sd_curved_tuft(
        x, y, z,
        p0, p1, p2,
        r0 * rx_ratio, r0,
        r1 * rx_ratio, r1,
        r2 * rx_ratio, r2,
        tip_sharp=tip_sharp,
        segments=segments,
        roll=roll,
        up_hint=up_hint,
        bbox_pad=2.0,
    )
    canvas.fill_mask(sl, d <= np.float32(0.0), color=color, mat=mat, part=part, overwrite=overwrite)


def add_voxel_polyline(
    canvas: VoxelCanvas,
    points: list[tuple[float, float, float]],
    radii: list[float],
    color,
    mat: int = MAT_HORN,
    part: int = 5,
    overwrite: bool = True,
):
    """Add a crisp branching structure (antler beam, tine, curved tusk) as a sharp union of tapered capsules."""
    pts = np.asarray(points, dtype=np.float32)
    rmax = float(max(radii)) + 2.0
    lo = pts.min(axis=0) - rmax
    hi = pts.max(axis=0) + rmax
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return
    d = np.full(np.broadcast_shapes(x.shape, y.shape, z.shape), np.float32(1e4), dtype=np.float32)
    for i in range(len(points) - 1):
        ax, ay, az = points[i]
        bx, by, bz = points[i + 1]
        d = np.minimum(d, sd_tapered_capsule(x, y, z, ax, ay, az, bx, by, bz, radii[i], radii[i + 1]))
    canvas.fill_mask(sl, d <= np.float32(0.0), color=color, mat=mat, part=part, overwrite=overwrite)


def add_stepped_fur_shell(
    canvas: VoxelCanvas,
    base_sdf_fn,
    bounds: tuple[float, float, float, float, float, float],
    color,
    mat: int = MAT_FUR,
    part: int = 1,
    tuft_amp: float = 1.6,
    tuft_scale=(2.6, 5.2, 2.8),
    ridge_amp: float = 0.0,
    ridge_freq: float = 0.45,
    seed: int = 7,
    overwrite: bool = True,
):
    """Sculpt a body mass with directional stepped voxel fur-tuft relief (NOT smooth clay!)."""
    xmin, xmax, ymin, ymax, zmin, zmax = bounds
    sl, x, y, z = canvas.bbox_slice(xmin, xmax, ymin, ymax, zmin, zmax, pad=tuft_amp + 2.0)
    if sl is None:
        return
    d = base_sdf_fn(x, y, z)

    # Directional clumped fur ridges: combine directional value noise with subtle backward-swept step ridges
    if tuft_amp > 0.0:
        # Skew coordinate slightly so fur clumps sweep backward (+Y) and downward (-Z)
        ys = y - np.float32(0.35) * z
        n = fbm_fur_noise(x, ys, z, scale=tuft_scale, seed=seed)
        # Push sharp stepped ridges outward where n > 0.55 and recess grooves where n < 0.40
        disp = (n - np.float32(0.48)) * np.float32(tuft_amp * 2.1)
        d = d - disp

    if ridge_amp > 0.0:
        # Layered fur shingle stepping along Y-Z diagonal
        phase = (y * np.float32(0.75) + z * np.float32(0.65)) * np.float32(ridge_freq)
        saw = (phase - np.floor(phase)) - np.float32(0.5)
        d = d - saw * np.float32(ridge_amp)

    canvas.fill_mask(sl, d <= np.float32(0.0), color=color, mat=mat, part=part, overwrite=overwrite)


def add_paw_or_hoof(
    canvas: VoxelCanvas,
    cx: float, cy: float,
    width: float, length: float, height: float,
    color,
    claw_color=None,
    kind: str = "paw",
    mat: int = MAT_FUR,
    part: int = 3,
):
    """Build either a wide sculpted 3-toe wolf paw or a crisp cloven ungulate hoof grounded at Z=0."""
    sl, x, y, z = canvas.bbox_slice(cx - width - 3, cx + width + 3, cy - length - 3, cy + length + 3, 0.0, height + 4.0)
    if sl is None:
        return

    if kind == "paw":
        # Central pad + 3 stepped front toes extending toward -Y
        d = sd_rounded_box(x, y, z, cx, cy + 0.5, height * 0.45, width * 0.85, length * 0.65, height * 0.48, r=1.0)
        toe_xs = (-width * 0.62, 0.0, width * 0.62)
        toe_ys = (cy - length * 0.55, cy - length * 0.82, cy - length * 0.55)
        toe_r = max(1.2, width * 0.34)
        for tx, ty in zip(toe_xs, toe_ys):
            toe = sd_tapered_capsule(x, y, z, tx, cy, height * 0.38, tx, ty, height * 0.28, toe_r, toe_r * 0.82)
            d = np.minimum(d, toe)
        mask = (d <= np.float32(0.0)) & (z >= np.float32(0.0))
        canvas.fill_mask(sl, mask, color=color, mat=mat, part=part)
        if claw_color is not None:
            for tx, ty in zip(toe_xs, toe_ys):
                cd = sd_box(x, y, z, tx, ty - toe_r * 0.75, 0.8, 0.65, 0.9, 0.8)
                canvas.fill_mask(sl, (cd <= 0.0) & (z >= 0.0), color=claw_color, mat=MAT_HORN, part=part)
    else:
        # Cloven hoof (boar / deer): sharp wedge with split front cleft
        d = sd_tapered_capsule(x, y, z, cx, cy + length * 0.15, height, cx, cy - length * 0.25, 0.8, width * 0.85, width * 0.92)
        d_base = sd_box(x, y, z, cx, cy - length * 0.1, height * 0.42, width * 0.95, length * 0.85, height * 0.46)
        d = np.maximum(d, d_base - np.float32(0.8))
        # Subtle front split groove
        cleft = sd_box(x, y, z, cx, cy - length * 0.65, height * 0.35, 0.55, length * 0.45, height * 0.55)
        mask = (d <= np.float32(0.0)) & (cleft > np.float32(0.0)) & (z >= np.float32(0.0))
        canvas.fill_mask(sl, mask, color=color, mat=MAT_HORN, part=part)


# -----------------------------------------------------------------------------
# Tactile Dark-Medieval Voxel AO & Directional Lighting Bake
# -----------------------------------------------------------------------------

def bake_animal_tactile_shading(
    canvas: VoxelCanvas,
    ao_radius: int = 5,
    pocket_strength: float = 0.28,
    underside_strength: float = 0.14,
    top_lift: float = 0.09,
    crevice_warmth: tuple[float, float, float] = (0.78, 0.92, 1.05),
) -> None:
    """Enhance tactile voxel depth with crevice AO, underbelly darkening, and crisp sunlit ridge lift.

    Unlike Hero V6's ultra-smooth anime shading, this preserves individual stepped
    voxel fur ridges and adds rich contrast between shadowed under-tufts and
    lit dorsal blocks, matching the dark-medieval animal reference.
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

    # 1. Local + medium AO (captures crevices between fur spikes & under jaw/belly)
    r_med = max(3, int(ao_radius))
    vol_med = np.float32((2 * r_med + 1) ** 3)
    dens_med = box_sum_3d(occ_f, r_med)[si, sj, sk] / vol_med

    r_sm = 2
    vol_sm = np.float32((2 * r_sm + 1) ** 3)
    dens_sm = box_sum_3d(occ_f, r_sm)[si, sj, sk] / vol_sm

    # Pocket darkness when surrounded by dense solid mass
    pocket_med = np.clip((dens_med - np.float32(0.42)) * np.float32(1.0 / 0.36), np.float32(0.0), np.float32(1.0))
    pocket_sm = np.clip((dens_sm - np.float32(0.46)) * np.float32(1.0 / 0.34), np.float32(0.0), np.float32(1.0))
    pocket = np.power(pocket_med * np.float32(0.65) + pocket_sm * np.float32(0.35), np.float32(1.2))

    # Exposed ridge tips (low local density -> sticking out tufts catch crisp top highlight!)
    tip_expose = np.clip((np.float32(0.34) - dens_sm) * np.float32(1.0 / 0.22), np.float32(0.0), np.float32(1.0))

    # 2. Macroscopic normal for top/underside shading
    smooth = gaussian_smooth_3d(occ_f, sigma=2.0)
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
    w[mat_s == MAT_EMISSIVE] = np.float32(0.0)
    w[mat_s == MAT_EYE] = np.float32(0.0)

    sh = w * (
        np.float32(pocket_strength) * pocket
        + np.float32(underside_strength) * down * (np.float32(0.5) + np.float32(0.5) * pocket)
    )
    cr, cg, cb = crevice_warmth
    mul_r = np.clip(np.float32(1.0) - np.float32(cr) * sh, np.float32(0.42), np.float32(1.0))
    mul_g = np.clip(np.float32(1.0) - np.float32(cg) * sh, np.float32(0.38), np.float32(1.0))
    mul_b = np.clip(np.float32(1.0) - np.float32(cb) * sh, np.float32(0.35), np.float32(1.0))

    lift = w * (np.float32(top_lift) * up + np.float32(0.06) * tip_expose * (np.float32(0.4) + np.float32(0.6) * up))
    mul_r = mul_r * (np.float32(1.0) + lift * np.float32(1.05))
    mul_g = mul_g * (np.float32(1.0) + lift * np.float32(1.00))
    mul_b = mul_b * (np.float32(1.0) + lift * np.float32(0.92))

    cols = canvas.rgb[si, sj, sk]
    cols[:, 0] *= mul_r
    cols[:, 1] *= mul_g
    cols[:, 2] *= mul_b

    non_em = mat_s != MAT_EMISSIVE
    cols[non_em] = np.clip(cols[non_em], np.float32(0.0), np.float32(1.0))
    canvas.rgb[si, sj, sk] = cols
