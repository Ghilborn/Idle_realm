"""Meadow Cemetery Undead Humanoids — Shared Tactile Voxel Sculpting Helpers.

Canonical Coordinate Contract (1 unit = 1 voxel, VOX_SIZE = 0.012u -> ~138v = 1.656u):
    - -Y: front facing viewer
    - +Y: back
    - +X: character's anatomical left (viewer's right in front view)
    - -X: character's anatomical right (viewer's left in front view)
    - +Z: up (Z = 0 ground plane)
"""

from __future__ import annotations

import math
import os
import sys
import numpy as np

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(os.path.dirname(_THIS_DIR))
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
from meadow_neon_v2.animals.voxel_sculpt import (
    value_noise_3d,
    fbm_fur_noise,
    palette_lookup,
    palette_quantized,
)

# Unified tactile voxel size for Meadow Undead Humanoids (~83.3 voxels per world unit)
# 1.65u Skeleton -> ~138 voxels; 1.62u hunched Zombie -> ~135 voxels;
# 1.70u Shade (hovering 0.18u = 15v above Z=0) -> ~127 body/tendril voxels.
VOX_SIZE = 0.012

# Semantic Material Aliases (mapped cleanly to HeroV6 Principled BSDF materials)
MAT_BONE = MAT_LEATHER      # Weathered semi-matte ivory bone (roughness 0.60, subtle edge sheen)
MAT_FLESH = MAT_SKIN        # Necrotic decaying zombie flesh (soft matte SSS)
MAT_IRON = MAT_STEEL        # Battered dark-medieval iron/steel (metallic 0.88)
MAT_BRONZE = MAT_GOLD       # Tarnished bronze rivets/buckles
MAT_WOOD = MAT_LEATHER      # Weathered dark oak shield/bow/quiver
MAT_RAG = MAT_CLOTH         # Matte tattered cloth/robes (roughness 0.85)
MAT_GLOW = MAT_EMISSIVE     # Real Cycles emission (Shade glowing eyes & spectral violet wisps)
MAT_DARK_VOID = MAT_CLOTH   # Deep recessed eye/rib/mouth cavities


# -----------------------------------------------------------------------------
# Dark-Medieval Undead Palettes
# -----------------------------------------------------------------------------

BONE_PAL = ["#7a6b54", "#9e8e72", "#bfb093", "#d8ccb0", "#ebe2cc"]
BONE_DARK_PAL = ["#4b4032", "#675945", "#86765d", "#a59579"]
IRON_PAL = ["#22252b", "#32363f", "#454b56", "#5d6472", "#7c8494"]
BLADE_PAL = ["#383d46", "#555c68", "#747d8c", "#959fae", "#bcc6d4"]
BRONZE_PAL = ["#584326", "#7a5d34", "#9e7c48", "#bfa064"]
LEATHER_PAL = ["#241810", "#352317", "#4a3222", "#61442f"]
WOOD_PAL = ["#22160e", "#342216", "#4a3220", "#61442e"]
CRIMSON_RAG_PAL = ["#2a0e12", "#44151a", "#631e24", "#7d2930"]
CHARCOAL_RAG_PAL = ["#16161b", "#222229", "#31313a", "#43434e"]

SHADE_ROBE_PAL = ["#12101a", "#1c1829", "#2a233d", "#3c3156", "#544278"]
SHADE_SKULL_PAL = ["#211b2e", "#382f4c", "#584a75", "#7f6ea3", "#a898c9"]
SHADE_FLAME_PAL = ["#5b1fc2", "#8b38eb", "#b660ff", "#dc9dff", "#f6e4ff"]

ZOMBIE_FLESH_PAL = ["#484f44", "#626b5c", "#7c8674", "#959f8c", "#adb6a3"]
ZOMBIE_BLOOD_PAL = ["#2b0c0e", "#491416", "#6b1d1f", "#872628"]
ZOMBIE_LINEN_PAL = ["#4d463a", "#6c6252", "#8d816c", "#aca089", "#c7bc9f"]
ZOMBIE_LOIN_PAL = ["#281c18", "#3d2620", "#542a22", "#6b3329"]


# -----------------------------------------------------------------------------
# Mottled Texture Fill Helpers
# -----------------------------------------------------------------------------

def mottled_fill(
    canvas: VoxelCanvas,
    sl,
    x, y, z,
    mask: np.ndarray,
    hex_stops: list[str],
    mat: int,
    part: int = 1,
    scale=(3.2, 3.2, 3.2),
    seed: int = 7,
    quantized: bool = False,
    z_grad: float = 0.0,
    z_ref: float = 70.0,
    overwrite: bool = True,
):
    """Fill a boolean SDF mask with crisp mottled dark-medieval voxel coloration."""
    if not np.any(mask):
        return
    # Broadcast coordinates only inside bbox slice
    bx, by, bz = np.broadcast_arrays(x, y, z)
    n = value_noise_3d(bx, by, bz, scale=scale, seed=seed)
    n2 = value_noise_3d(bx, by, bz, scale=(scale[0] * 0.42, scale[1] * 0.42, scale[2] * 0.42), seed=seed + 91)
    t = n * np.float32(0.68) + n2 * np.float32(0.32)
    if abs(z_grad) > 1e-5:
        t = t + (bz - np.float32(z_ref)) * np.float32(z_grad)
    t = np.clip(t, np.float32(0.0), np.float32(1.0))
    cols = palette_quantized(t, hex_stops) if quantized else palette_lookup(t, hex_stops)
    canvas.fill_mask(sl, mask, color=cols, mat=mat, part=part, overwrite=overwrite)


def add_bone_segment(
    canvas: VoxelCanvas,
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    r_mid: float,
    r_end_a: float | None = None,
    r_end_b: float | None = None,
    pal: list[str] = BONE_PAL,
    part: int = 2,
    seed: int = 11,
    overwrite: bool = True,
):
    """Sculpt a realistic long bone (slightly narrower shaft + flared knobby condyles at both ends)."""
    ra = r_mid * 1.38 if r_end_a is None else r_end_a
    rb = r_mid * 1.38 if r_end_b is None else r_end_b
    rmax = max(r_mid, ra, rb) + 2.0
    lo = np.minimum(a, b) - rmax
    hi = np.maximum(a, b) + rmax
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return

    ax, ay, az = a
    bx, by, bz = b
    d_shaft = sd_capsule(x, y, z, ax, ay, az, bx, by, bz, r_mid)
    d_a = sd_sphere(x, y, z, ax, ay, az, ra)
    d_b = sd_sphere(x, y, z, bx, by, bz, rb)
    d = smin(d_shaft, smin(d_a, d_b, k=0.8), k=1.0)
    mottled_fill(canvas, sl, x, y, z, d <= 0.0, pal, mat=MAT_BONE, part=part, scale=(2.8, 2.8, 4.2), seed=seed, overwrite=overwrite)


def add_curved_rib(
    canvas: VoxelCanvas,
    z_back: float,
    z_front: float,
    y_back: float,
    y_front: float,
    x_width: float,
    radius: float = 1.15,
    side: int = 1,
    pal: list[str] = BONE_PAL,
    part: int = 3,
    seed: int = 21,
    front_gap: float = 1.6,
):
    """Add one crisp curved rib sweeping from dorsal spine (+Y) around flank (+-X) toward sternum (-Y)."""
    # 5-point rib arc
    s = float(side)
    pts = [
        (s * 1.4, y_back, z_back),
        (s * x_width * 0.72, y_back - 1.5, z_back - (z_back - z_front) * 0.22),
        (s * x_width, (y_back + y_front) * 0.50, (z_back + z_front) * 0.50),
        (s * x_width * 0.76, y_front + 1.4, z_front + (z_back - z_front) * 0.16),
        (s * front_gap, y_front, z_front),
    ]
    arr = np.asarray(pts, dtype=np.float32)
    lo = arr.min(axis=0) - radius - 2.0
    hi = arr.max(axis=0) + radius + 2.0
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return
    d = np.full(np.broadcast_shapes(x.shape, y.shape, z.shape), np.float32(1e4), dtype=np.float32)
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        r0 = radius * (0.95 if i == 0 else 1.0)
        r1 = radius * (0.88 if i == len(pts) - 2 else 1.0)
        d = np.minimum(d, sd_tapered_capsule(x, y, z, p0[0], p0[1], p0[2], p1[0], p1[1], p1[2], r0, r1))
    mottled_fill(canvas, sl, x, y, z, d <= 0.0, pal, mat=MAT_BONE, part=part, scale=(3.0, 3.0, 3.0), seed=seed)


def add_skull(
    canvas: VoxelCanvas,
    cx: float, cy: float, cz: float,
    scale: float = 1.0,
    pitch_deg: float = 0.0,
    yaw_deg: float = 0.0,
    jaw_open: float = 0.0,
    pal: list[str] = BONE_PAL,
    mat: int = MAT_BONE,
    eye_glow_hex: str | None = None,
    part: int = 10,
    seed: int = 41,
    eye_core_hex: str = "#f5e3ff",
):
    """Sculpt a crisp, iconic dark-medieval voxel skull with brow ridge, hollow sockets, nasal cavity & teeth."""
    # Local skull coordinate frame: center at (cx, cy, cz), -Y forward, +Z up
    r_pad = 15.0 * scale
    sl, x, y, z = canvas.bbox_slice(cx - r_pad, cx + r_pad, cy - r_pad, cy + r_pad, cz - r_pad, cz + r_pad, pad=2.0)
    if sl is None:
        return

    # Transform into local skull space (inverse yaw then inverse pitch)
    dx = x - np.float32(cx)
    dy = y - np.float32(cy)
    dz = z - np.float32(cz)

    if abs(yaw_deg) > 1e-3:
        yr = math.radians(-yaw_deg)
        cyw, syw = np.float32(math.cos(yr)), np.float32(math.sin(yr))
        nx = dx * cyw - dy * syw
        ny = dx * syw + dy * cyw
        dx, dy = nx, ny
    if abs(pitch_deg) > 1e-3:
        pr = math.radians(-pitch_deg)
        cp, sp = np.float32(math.cos(pr)), np.float32(math.sin(pr))
        ny = dy * cp - dz * sp
        nz = dy * sp + dz * cp
        dy, dz = ny, nz

    inv_s = np.float32(1.0 / scale)
    lx = dx * inv_s
    ly = dy * inv_s
    lz = dz * inv_s

    # 1. Cranium dome (slightly elongated front-to-back, full occipital back)
    d_cran = sd_ellipsoid(lx, ly, lz, 0.0, 0.8, 3.0, 7.6, 8.6, 7.4)
    # Prominent brow ridge overhanging the eye sockets
    d_brow = sd_rounded_box(lx, ly, lz, 0.0, -5.8, 2.5, 6.4, 2.2, 1.5, r=0.8)
    # Sculpted cheekbones / zygomatic arches flaring outward
    d_cheek_l = sd_ellipsoid(lx, ly, lz,  5.6, -4.2, -1.6, 2.8, 3.4, 2.5)
    d_cheek_r = sd_ellipsoid(lx, ly, lz, -5.6, -4.2, -1.6, 2.8, 3.4, 2.5)
    # Upper jaw / maxilla
    d_maxilla = sd_rounded_box(lx, ly, lz, 0.0, -5.2, -4.1, 4.3, 3.2, 2.2, r=0.9)
    # Lower jaw / mandible (can drop open for Zombie or grinning Shade)
    jz = -7.6 - jaw_open * 1.8
    jy = -4.2 - jaw_open * 0.4
    d_chin = sd_rounded_box(lx, ly, lz, 0.0, jy, jz, 3.7, 2.9, 1.6, r=0.8)
    d_ramus_l = sd_capsule(lx, ly, lz,  4.2, -2.5, jz + 0.4,  5.5, 0.2, -2.5, 1.5)
    d_ramus_r = sd_capsule(lx, ly, lz, -4.2, -2.5, jz + 0.4, -5.5, 0.2, -2.5, 1.5)
    d_jaw = smin(d_chin, np.minimum(d_ramus_l, d_ramus_r), k=0.8)

    d_skull = smin(d_cran, d_brow, k=1.2)
    d_skull = smin(d_skull, np.minimum(d_cheek_l, d_cheek_r), k=1.1)
    d_skull = smin(d_skull, d_maxilla, k=0.9)
    d_skull = smin(d_skull, d_jaw, k=0.7)

    # Subtle stepped bone weathering on cranium
    n_cr = value_noise_3d(lx, ly, lz, scale=(3.4, 3.4, 3.4), seed=seed) - np.float32(0.5)
    d_skull = d_skull + n_cr * np.float32(0.7)

    # Carve temple hollows on sides behind brow
    c_temp_l = sd_ellipsoid(lx, ly, lz,  7.2, -1.5, 1.5, 2.0, 3.0, 2.8)
    c_temp_r = sd_ellipsoid(lx, ly, lz, -7.2, -1.5, 1.5, 2.0, 3.0, 2.8)
    d_skull = np.maximum(d_skull, -np.minimum(c_temp_l, c_temp_r))

    # Carve deep eye sockets (angular sunken cavities)
    eye_l = sd_ellipsoid(lx, ly, lz,  3.1, -6.4, 0.0, 2.4, 3.6, 2.25)
    eye_r = sd_ellipsoid(lx, ly, lz, -3.1, -6.4, 0.0, 2.4, 3.6, 2.25)
    c_eyes = np.minimum(eye_l, eye_r)

    # Carve nasal cavity (inverted dark triangle)
    c_nose = sd_ellipsoid(lx, ly, lz, 0.0, -7.2, -2.4, 1.25, 2.8, 1.65)

    # Carve mouth/teeth gap between maxilla & mandible
    gap_z = -5.75 - jaw_open * 0.9
    gap_h = 0.85 + jaw_open * 1.15
    c_mouth = sd_box(lx, ly, lz, 0.0, -6.6, gap_z, 3.6, 3.2, gap_h)

    # Subtle hollow cheek under zygomatic arch
    c_sub_l = sd_ellipsoid(lx, ly, lz,  4.8, -4.5, -5.2, 2.2, 2.4, 2.0)
    c_sub_r = sd_ellipsoid(lx, ly, lz, -4.8, -4.5, -5.2, 2.2, 2.4, 2.0)

    carve_all = np.minimum(np.minimum(c_eyes, c_nose), np.minimum(c_mouth, np.minimum(c_sub_l, c_sub_r)))
    bone_mask = (d_skull <= np.float32(0.0)) & (carve_all > np.float32(0.0))

    # Fill dark backing inside eye sockets, nasal cavity, and mouth so sockets read pitch-dark!
    void_eye_l = sd_ellipsoid(lx, ly, lz,  3.1, -3.9, 0.0, 2.3, 2.0, 2.1) <= 0.0
    void_eye_r = sd_ellipsoid(lx, ly, lz, -3.1, -3.9, 0.0, 2.3, 2.0, 2.1) <= 0.0
    void_nose = sd_ellipsoid(lx, ly, lz, 0.0, -5.0, -2.4, 1.2, 1.6, 1.5) <= 0.0
    void_mouth = sd_box(lx, ly, lz, 0.0, -4.2, gap_z, 3.4, 1.9, gap_h + 0.6) <= 0.0
    void_mask = void_eye_l | void_eye_r | void_nose | void_mouth

    canvas.fill_mask(sl, void_mask, color=hex_to_lin("#0d0b10"), mat=MAT_DARK_VOID, part=part)
    mottled_fill(canvas, sl, x, y, z, bone_mask, pal, mat=mat, part=part, scale=(3.0, 3.0, 3.0), seed=seed)

    # Crisp upper & lower teeth stubs (3–4 distinct bony voxel teeth with 1v dark gaps)
    tooth_col = hex_to_lin(pal[-1])
    for tx in (-2.6, -0.9, 0.9, 2.6):
        t_up = sd_box(lx, ly, lz, tx, -7.2, -5.35, 0.55, 0.85, 0.72) <= 0.0
        t_lo = sd_box(lx, ly, lz, tx, -6.9 - jaw_open * 0.35, jz + 1.35, 0.52, 0.78, 0.62) <= 0.0
        canvas.fill_mask(sl, t_up | t_lo, color=tooth_col, mat=mat, part=part)

    # Optional glowing spectral eyes inside the sockets (Shade!)
    if eye_glow_hex is not None:
        g_l = sd_ellipsoid(lx, ly, lz,  3.0, -5.3, 0.1, 1.35, 1.15, 1.05) <= 0.0
        g_r = sd_ellipsoid(lx, ly, lz, -3.0, -5.3, 0.1, 1.35, 1.15, 1.05) <= 0.0
        core_l = sd_sphere(lx, ly, lz,  3.0, -5.7, 0.1, 0.78) <= 0.0
        core_r = sd_sphere(lx, ly, lz, -3.0, -5.7, 0.1, 0.78) <= 0.0
        canvas.fill_mask(sl, g_l | g_r, color=hex_to_lin(eye_glow_hex), mat=MAT_GLOW, part=part)
        canvas.fill_mask(sl, core_l | core_r, color=hex_to_lin(eye_core_hex), mat=MAT_GLOW, part=part)


def add_tattered_flap(
    canvas: VoxelCanvas,
    top_center: tuple[float, float, float],
    width_top: float,
    width_bot: float,
    length: float,
    thickness: float,
    tilt_y: float,
    tilt_x: float,
    pal: list[str],
    mat: int = MAT_RAG,
    part: int = 20,
    seed: int = 101,
    notch_freq: float = 0.55,
    overwrite: bool = True,
):
    """Add a ragged, jagged-hemmed hanging cloth flap with stepped voxel tears and organic curl."""
    tx, ty, tz = top_center
    max_w = max(width_top, width_bot) + abs(tilt_x) + 4.0
    max_y = abs(tilt_y) + thickness + 4.0
    sl, x, y, z = canvas.bbox_slice(
        tx - max_w, tx + max_w,
        ty - max_y, ty + max_y,
        tz - length - 3.0, tz + 2.0,
        pad=1.0,
    )
    if sl is None:
        return

    # Fractional progress down the flap: u = 0 at top, 1 at bottom
    u = np.clip((np.float32(tz) - z) / np.float32(max(length, 1.0)), np.float32(0.0), np.float32(1.2))
    # Slight wave/flutter in Y
    wave = np.sin(u * np.float32(4.2) + np.float32(seed * 0.7)) * np.float32(1.1) * u
    cy = np.float32(ty) + np.float32(tilt_y) * u + wave
    cx = np.float32(tx) + np.float32(tilt_x) * u
    half_w = np.float32(width_top) * (np.float32(1.0) - u) + np.float32(width_bot) * u

    # Jagged hem profile along X so bottom has dramatic stepped V-tears
    nx_rel = (x - cx) * np.float32(notch_freq)
    jag = (
        np.abs(np.sin(nx_rel + np.float32(seed))) * np.float32(0.22)
        + np.abs(np.cos(nx_rel * np.float32(2.3) + np.float32(seed * 1.9))) * np.float32(0.14)
    )
    max_u = np.float32(1.0) - jag

    # Occasional narrow vertical fray slits near bottom
    slit_noise = value_noise_3d(x, y * np.float32(0.1), z * np.float32(0.25), scale=(2.2, 8.0, 6.0), seed=seed + 33)
    in_slit = (u > np.float32(0.55)) & (slit_noise < np.float32(0.22))

    # Slight cloth fold ripples in thickness
    fold = (value_noise_3d(x, y, z, scale=(2.8, 5.0, 5.0), seed=seed + 7) - np.float32(0.5)) * np.float32(1.0)

    mask = (
        (z <= np.float32(tz))
        & (u <= max_u)
        & (np.abs(x - cx) <= half_w)
        & (np.abs(y - cy - fold) <= np.float32(thickness * 0.5))
        & (~in_slit)
    )
    mottled_fill(
        canvas, sl, x, y, z, mask, pal, mat=mat, part=part,
        scale=(3.0, 3.0, 4.5), seed=seed, z_grad=0.008, z_ref=tz - length * 0.5, overwrite=overwrite,
    )


def add_bony_hand(
    canvas: VoxelCanvas,
    wrist: tuple[float, float, float],
    fwd_dir: tuple[float, float, float],
    down_dir: tuple[float, float, float],
    pal: list[str] = BONE_PAL,
    mat: int = MAT_BONE,
    scale: float = 1.0,
    claw_curl: float = 0.35,
    part: int = 8,
    seed: int = 77,
):
    """Build an articulated gaunt skeletal/clawed hand with 4 splayed fingers + thumb."""
    w = np.asarray(wrist, dtype=np.float32)
    f = np.asarray(fwd_dir, dtype=np.float32)
    f = f / max(float(np.linalg.norm(f)), 1e-6)
    d = np.asarray(down_dir, dtype=np.float32)
    d = d - f * float(np.dot(d, f))
    d = d / max(float(np.linalg.norm(d)), 1e-6)
    side = np.cross(f, d)
    side = side / max(float(np.linalg.norm(side)), 1e-6)

    palm_end = w + f * (3.2 * scale)
    pts = [w, palm_end]
    # 4 fingers + thumb
    finger_specs = [
        (-1.5, 4.4, 0.85),
        (-0.5, 5.1, 0.90),
        ( 0.6, 4.9, 0.88),
        ( 1.6, 4.0, 0.80),
    ]
    all_segs = [(w, palm_end, 1.85 * scale, 1.7 * scale)]
    for s_off, f_len, r_f in finger_specs:
        base = palm_end + side * (s_off * scale)
        knuckle = base + f * (f_len * 0.52 * scale) + d * (claw_curl * 1.4 * scale)
        tip = knuckle + f * (f_len * 0.48 * scale) + d * (claw_curl * 2.8 * scale)
        all_segs.append((base, knuckle, r_f * scale, r_f * 0.85 * scale))
        all_segs.append((knuckle, tip, r_f * 0.82 * scale, r_f * 0.62 * scale))
        pts.extend([base, knuckle, tip])

    # Thumb
    t_base = w + f * (1.4 * scale) - side * (1.8 * scale)
    t_tip = t_base + f * (2.4 * scale) - side * (1.3 * scale) + d * (claw_curl * 1.4 * scale)
    all_segs.append((t_base, t_tip, 0.95 * scale, 0.72 * scale))
    pts.extend([t_base, t_tip])

    arr = np.asarray(pts, dtype=np.float32)
    lo = arr.min(axis=0) - 3.5 * scale
    hi = arr.max(axis=0) + 3.5 * scale
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return

    sdf = np.full(np.broadcast_shapes(x.shape, y.shape, z.shape), np.float32(1e4), dtype=np.float32)
    for p0, p1, r0, r1 in all_segs:
        sdf = np.minimum(sdf, sd_tapered_capsule(x, y, z, p0[0], p0[1], p0[2], p1[0], p1[1], p1[2], r0, r1))
    mottled_fill(canvas, sl, x, y, z, sdf <= 0.0, pal, mat=mat, part=part, scale=(2.5, 2.5, 2.5), seed=seed)


def add_skeletal_foot(
    canvas: VoxelCanvas,
    ankle: tuple[float, float, float],
    yaw_deg: float = 0.0,
    pal: list[str] = BONE_PAL,
    mat: int = MAT_BONE,
    part: int = 9,
    seed: int = 88,
):
    """Build a crisp bony foot grounded strictly at Z=0 with ankle arch, heel spur, and 4 splayed bony toes."""
    ax, ay, az = ankle
    yr = math.radians(yaw_deg)
    fwd = np.array([-math.sin(yr), -math.cos(yr)], dtype=np.float32)  # -Y forward
    right = np.array([math.cos(yr), -math.sin(yr)], dtype=np.float32)

    heel = (ax - fwd[0] * 3.0, ay - fwd[1] * 3.0, 1.5)
    mid = (ax + fwd[0] * 3.4, ay + fwd[1] * 3.4, 2.0)
    segs = [
        ((ax, ay, az), (ax, ay, 2.8), 2.1, 2.2),
        ((ax, ay, 2.4), heel, 2.1, 1.7),
        ((ax, ay, 2.6), mid, 2.2, 2.0),
    ]
    for s_off, t_len in ((-2.0, 5.2), (-0.7, 6.0), (0.7, 5.8), (2.0, 4.8)):
        b = (mid[0] + right[0] * s_off, mid[1] + right[1] * s_off, 1.5)
        e = (b[0] + fwd[0] * t_len, b[1] + fwd[1] * t_len, 1.0)
        segs.append((b, e, 1.05, 0.82))

    pts = [p for s in segs for p in (s[0], s[1])]
    arr = np.asarray(pts, dtype=np.float32)
    lo = arr.min(axis=0) - 3.5
    hi = arr.max(axis=0) + 3.5
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], 0.0, hi[2], pad=1.0)
    if sl is None:
        return

    sdf = np.full(np.broadcast_shapes(x.shape, y.shape, z.shape), np.float32(1e4), dtype=np.float32)
    for p0, p1, r0, r1 in segs:
        sdf = np.minimum(sdf, sd_tapered_capsule(x, y, z, p0[0], p0[1], p0[2], p1[0], p1[1], p1[2], r0, r1))
    mask = (sdf <= 0.0) & (z >= np.float32(0.0))
    mottled_fill(canvas, sl, x, y, z, mask, pal, mat=mat, part=part, scale=(2.6, 2.6, 2.6), seed=seed)


# -----------------------------------------------------------------------------
# Tactile Dark-Medieval Voxel AO & Rim Lift (Preserves Emissive & Metal Crispness)
# -----------------------------------------------------------------------------

def bake_undead_tactile_shading(
    canvas: VoxelCanvas,
    ao_radius: int = 4,
    pocket_strength: float = 0.30,
    underside_strength: float = 0.16,
    top_lift: float = 0.10,
    crevice_tint: tuple[float, float, float] = (0.85, 0.92, 1.04),
) -> None:
    """Enhance tactile bone/iron/tatter relief with crevice AO and crisp top edge lift.

    Leaves MAT_EMISSIVE untouched so spectral violet flames and glowing eyes retain pure radiance.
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

    r_med = max(3, int(ao_radius))
    vol_med = np.float32((2 * r_med + 1) ** 3)
    dens_med = box_sum_3d(occ_f, r_med)[si, sj, sk] / vol_med

    r_sm = 2
    vol_sm = np.float32((2 * r_sm + 1) ** 3)
    dens_sm = box_sum_3d(occ_f, r_sm)[si, sj, sk] / vol_sm

    pocket_med = np.clip((dens_med - np.float32(0.38)) * np.float32(1.0 / 0.38), np.float32(0.0), np.float32(1.0))
    pocket_sm = np.clip((dens_sm - np.float32(0.42)) * np.float32(1.0 / 0.36), np.float32(0.0), np.float32(1.0))
    pocket = np.power(pocket_med * np.float32(0.62) + pocket_sm * np.float32(0.38), np.float32(1.15))
    tip_expose = np.clip((np.float32(0.32) - dens_sm) * np.float32(1.0 / 0.22), np.float32(0.0), np.float32(1.0))

    smooth = gaussian_smooth_3d(occ_f, sigma=1.8)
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
    cr, cg, cb = crevice_tint
    mul_r = np.clip(np.float32(1.0) - np.float32(cr) * sh, np.float32(0.42), np.float32(1.0))
    mul_g = np.clip(np.float32(1.0) - np.float32(cg) * sh, np.float32(0.38), np.float32(1.0))
    mul_b = np.clip(np.float32(1.0) - np.float32(cb) * sh, np.float32(0.36), np.float32(1.0))

    lift = w * (np.float32(top_lift) * up + np.float32(0.07) * tip_expose * (np.float32(0.45) + np.float32(0.55) * up))
    mul_r = mul_r * (np.float32(1.0) + lift * np.float32(1.04))
    mul_g = mul_g * (np.float32(1.0) + lift * np.float32(1.00))
    mul_b = mul_b * (np.float32(1.0) + lift * np.float32(0.94))

    cols = canvas.rgb[si, sj, sk]
    cols[:, 0] *= mul_r
    cols[:, 1] *= mul_g
    cols[:, 2] *= mul_b

    non_em = mat_s != MAT_EMISSIVE
    cols[non_em] = np.clip(cols[non_em], np.float32(0.0), np.float32(1.0))
    canvas.rgb[si, sj, sk] = cols
