"""Swamp Enemies — Giant Serpent Procedural Voxel Builder, Armature Rig & Animations (A 2.0, VOX_SIZE = 0.012).

Matches the fierce spiky heavy-coiled swamp viper / hooded cobra silhouette in
`reference_art/enemies/swamp/swamp_enemies_reference.jpg`:
    - Massive grounded double coil base (~108v = ~1.30u coil diameter, solidly flat on Z = 0)
      with a sinuous tapering tail sweeping cleanly out to +X.
    - Dramatic thick muscular S-curved reared neck with a wide cupped cobra hood (~140v = ~1.68u
      reared height at crown horns).
    - Menacing triangular viper head facing -Y with wide open crimson-pink jaws, twin long
      curved ivory venom fangs, dark flicking forked tongue, recessed glowing amber-gold slit
      eyes, overhanging spiky brow ridges, and swept-back occipital/crown horns.
    - Prominent jagged swept-back dark dorsal ridge spines, hood-edge spikes, and keeled scale
      spurs bristling along the head, neck, flared hood, both coils, and tail.
    - Realistic mottled viper diamond/saddle banding (dark charcoal-espresso & warm ochre-amber)
      contrasting with warm cream-tan horizontally-ribbed ventral belly scutes.

Canonical Coordinate Contract (1 unit = 1 voxel, VOX_SIZE = 0.012u):
    - -Y: front facing viewer
    - +Y: back
    - +X: anatomical left (viewer's right in front view)
    - -X: anatomical right (viewer's left in front view)
    - +Z: up (Z = 0 ground plane)

Exports:
    - build_giant_serpent() -> VoxelCanvas
    - build_giant_serpent_slither(phase: float = 0.0) -> VoxelCanvas
    - SERPENT_ANIMS = [("stance", 4), ("run", 8), ("swing", 4), ("block", 2), ("die", 6)]
    - rig_serpent(root, mesh_objs, canvas, vox_size) -> armature_obj
    - pose_serpent(arm, anim: str, frame_idx: int, n_frames: int) -> None
"""

from __future__ import annotations

import math
import os
import sys
import numpy as np

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from swamp_enemies.swamp_common import (
    VOX_SIZE,
    VoxelCanvas,
    MAT_SCALE,
    MAT_HORN,
    MAT_FLESH,
    MAT_EYE,
    hex_to_lin,
    smin,
    smax,
    sd_sphere,
    sd_ellipsoid,
    sd_rotated_ellipsoid,
    sd_capsule,
    sd_tapered_capsule,
    sd_curved_tuft,
    value_noise_3d,
    palette_lookup,
    add_curved_spike,
    mottled_fill,
    bake_undead_tactile_shading,
    SERPENT_DARK_SCALE_PAL,
    SERPENT_OCHRE_SCALE_PAL,
    SERPENT_BELLY_PAL,
    SERPENT_SPINE_PAL,
    SERPENT_MOUTH_PAL,
    SERPENT_FANG_PAL,
    SERPENT_TONGUE_PAL,
    SERPENT_EYE_HEX,
)

# -----------------------------------------------------------------------------
# Canonical Semantic Part IDs & Animation Specs
# -----------------------------------------------------------------------------

PART_LOWER_COIL = 1
PART_UPPER_COIL = 2
PART_NECK_LOWER = 3
PART_NECK_UPPER_HOOD = 4
PART_HEAD = 5
PART_LOWER_JAW = 6
PART_TAIL_TIP = 7
PART_DORSAL_SPINES = 8

SERPENT_ANIMS: list[tuple[str, int]] = [
    ("stance", 4),
    ("run", 8),
    ("swing", 4),
    ("block", 2),
    ("die", 6),
]

# Non-metallic glossy enamel material for gleaming ivory fangs/teeth & amber eyes
# (note: MAT_EYE is also skipped by pocket AO in bake_undead_tactile_shading,
# keeping fangs bright inside the shadowed crimson mouth and eyes vivid under brows).
_MAT_FANG = MAT_EYE

# Canvas dimensions (176 x 168 x 160 voxels, centered symmetrically on X/Y, grounded at Z = 0)
_CANVAS_SHAPE = (176, 168, 160)


# -----------------------------------------------------------------------------
# Continuous 3D Serpentine Centerline & Frame Computation
# -----------------------------------------------------------------------------

# Control points from tail tip -> lower grounded coil -> upper stacked coil ->
# reared S-curved lower neck -> flared cobra hood upper neck -> head base.
# Tuple format: (x, y, z, radius, part_id)
_BODY_CTRL: list[tuple[float, float, float, float, int]] = [
    # --- Tail Tip (PART_TAIL_TIP = 7): sinuous outward whip sweeping to +X ---
    ( 64.0,  10.0,   5.8,  1.6, PART_TAIL_TIP),
    ( 59.5,  18.5,   4.2,  3.2, PART_TAIL_TIP),
    ( 49.5,  26.5,   4.8,  5.2, PART_TAIL_TIP),
    ( 37.5,  34.5,   6.6,  7.5, PART_TAIL_TIP),
    # --- Lower Grounded Coil (PART_LOWER_COIL = 1): heavy ~108v wide floor coil ---
    ( 18.0,  41.5,   8.6,  9.8, PART_LOWER_COIL),
    (-10.0,  43.0,  10.2, 11.4, PART_LOWER_COIL),
    (-34.0,  30.0,  11.2, 12.4, PART_LOWER_COIL),
    (-42.5,   4.0,  11.8, 13.0, PART_LOWER_COIL),
    (-33.5, -24.0,  12.2, 13.4, PART_LOWER_COIL),
    (-10.0, -37.0,  12.6, 13.8, PART_LOWER_COIL),
    ( 16.0, -35.0,  13.0, 14.0, PART_LOWER_COIL),
    ( 36.5, -18.0,  13.6, 14.0, PART_LOWER_COIL),
    ( 41.0,   7.5,  16.2, 13.8, PART_LOWER_COIL),
    # --- Upper Stacked Coil (PART_UPPER_COIL = 2): terraced second coil ---
    ( 29.0,  26.5,  22.2, 13.4, PART_UPPER_COIL),
    (  4.0,  34.0,  26.6, 13.2, PART_UPPER_COIL),
    (-23.0,  25.0,  29.5, 13.0, PART_UPPER_COIL),
    (-33.0,   2.0,  31.5, 13.0, PART_UPPER_COIL),
    (-24.0, -22.0,  33.5, 12.8, PART_UPPER_COIL),
    ( -4.0, -31.0,  37.2, 12.6, PART_UPPER_COIL),
    # --- Lower Reared S-Curve Neck (PART_NECK_LOWER = 3) ---
    (  4.0, -26.0,  46.5, 12.2, PART_NECK_LOWER),
    (  3.0, -19.0,  58.5, 11.8, PART_NECK_LOWER),
    (  1.0,  -9.0,  72.5, 11.4, PART_NECK_LOWER),
    # --- Upper Neck & Flared Cobra Hood (PART_NECK_UPPER_HOOD = 4) ---
    (  0.0,   5.0,  86.5, 11.0, PART_NECK_UPPER_HOOD),
    (  0.0,  14.0, 101.5, 10.6, PART_NECK_UPPER_HOOD),
    (  0.0,  11.0, 115.5, 10.2, PART_NECK_UPPER_HOOD),
    (  0.0,  -2.0, 124.2,  9.5, PART_NECK_UPPER_HOOD),
    (  0.0, -14.0, 125.0,  8.8, PART_NECK_UPPER_HOOD),
]


def _smoothstep_scalar(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / max(edge1 - edge0, 1e-6)))
    return t * t * (3.0 - 2.0 * t)


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - np.float32(edge0)) / np.float32(max(edge1 - edge0, 1e-6)), np.float32(0.0), np.float32(1.0))
    return (t * t * (np.float32(3.0) - np.float32(2.0) * t)).astype(np.float32)


def _sample_serpent_centerline(samples_per_seg: int = 5) -> dict[str, np.ndarray]:
    """Interpolate the continuous 3D serpent centerline with arc length & orthonormal T/V/L frames."""
    pts = [_BODY_CTRL[0]] + list(_BODY_CTRL) + [_BODY_CTRL[-1]]
    pos_list: list[tuple[float, float, float]] = []
    rad_list: list[float] = []
    part_list: list[int] = []

    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for k in range(samples_per_seg):
            t = k / float(samples_per_seg)
            t2 = t * t
            t3 = t2 * t
            vals = []
            for c in range(4):
                v = 0.5 * (
                    (2.0 * p1[c])
                    + (-p0[c] + p2[c]) * t
                    + (2.0 * p0[c] - 5.0 * p1[c] + 4.0 * p2[c] - p3[c]) * t2
                    + (-p0[c] + 3.0 * p1[c] - 3.0 * p2[c] + p3[c]) * t3
                )
                vals.append(v)
            pos_list.append((vals[0], vals[1], vals[2]))
            rad_list.append(max(1.2, vals[3]))
            part_list.append(p1[4] if t < 0.5 else p2[4])

    last = _BODY_CTRL[-1]
    pos_list.append((last[0], last[1], last[2]))
    rad_list.append(max(1.2, last[3]))
    part_list.append(last[4])

    pos = np.asarray(pos_list, dtype=np.float32)
    rad = np.asarray(rad_list, dtype=np.float32)
    part = np.asarray(part_list, dtype=np.uint8)
    n = len(pos)

    # Cumulative arc length s from tail tip (0) to head base (S_max)
    s = np.zeros(n, dtype=np.float32)
    diffs = np.linalg.norm(pos[1:] - pos[:-1], axis=1)
    s[1:] = np.cumsum(diffs)

    # Unit forward tangent T (tail -> head)
    T = np.zeros_like(pos)
    T[1:-1] = pos[2:] - pos[:-2]
    T[0] = pos[1] - pos[0]
    T[-1] = pos[-1] - pos[-2]
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), np.float32(1e-6))

    # Smooth singularity-free ventral direction V (belly scutes) & lateral direction L = T x V
    V = np.zeros_like(pos)
    L = np.zeros_like(pos)
    for i in range(n):
        px, py, pz = float(pos[i, 0]), float(pos[i, 1]), float(pos[i, 2])
        tx, ty, tz = float(T[i, 0]), float(T[i, 1]), float(T[i, 2])

        # Coiled body: belly faces downward & slightly outward-forward so cream scutes peek out
        # cleanly along the lower-front rims of both stacked coils (matching reference art).
        rx, ry = px, py - 4.0
        rln = math.sqrt(rx * rx + ry * ry) + 1e-6
        rad_x, rad_y = rx / rln, ry / rln
        vcx = 0.42 * rad_x
        vcy = 0.42 * rad_y - 0.34
        vcz = -0.84
        vcln = math.sqrt(vcx * vcx + vcy * vcy + vcz * vcz) + 1e-6
        vcx, vcy, vcz = vcx / vcln, vcy / vcln, vcz / vcln

        # Reared neck/hood: belly faces forward (-Y), smoothly rotating to downward (-Z)
        # under the throat as the nape curves forward into the skull.
        t_nape = _smoothstep_scalar(104.0, 125.0, pz)
        vnx = 0.0
        vny = -(1.0 - 0.80 * t_nape)
        vnz = -0.08 - 0.90 * t_nape
        vnln = math.sqrt(vnx * vnx + vny * vny + vnz * vnz) + 1e-6
        vnx, vny, vnz = vnx / vnln, vny / vnln, vnz / vnln

        t_rear = _smoothstep_scalar(32.0, 52.0, pz)
        vhx = (1.0 - t_rear) * vcx + t_rear * vnx
        vhy = (1.0 - t_rear) * vcy + t_rear * vny
        vhz = (1.0 - t_rear) * vcz + t_rear * vnz

        # Orthogonalize V against tangent T
        dot_vt = vhx * tx + vhy * ty + vhz * tz
        vx, vy, vz = vhx - dot_vt * tx, vhy - dot_vt * ty, vhz - dot_vt * tz
        vln = math.sqrt(vx * vx + vy * vy + vz * vz) + 1e-6
        vx, vy, vz = vx / vln, vy / vln, vz / vln

        # Lateral axis L = T x V
        lx = ty * vz - tz * vy
        ly = tz * vx - tx * vz
        lz = tx * vy - ty * vx
        lln = math.sqrt(lx * lx + ly * ly + lz * lz) + 1e-6
        lx, ly, lz = lx / lln, ly / lln, lz / lln

        V[i] = (vx, vy, vz)
        L[i] = (lx, ly, lz)

    return {
        "pos": pos,
        "rad": rad,
        "part": part,
        "s": s,
        "T": T,
        "V": V,
        "L": L,
    }


def _hood_half_width(z: float) -> float:
    """Flared cobra hood half-width in voxels along reared upper neck (z in [68, 125])."""
    if z <= 68.0 or z >= 125.5:
        return 0.0
    u = max(0.0, min(1.0, (z - 68.0) / 57.5))
    bell = math.sin(math.pi * (u ** 0.78)) ** 0.84
    return 23.0 * bell


# -----------------------------------------------------------------------------
# Voxel Sculpting Helpers
# -----------------------------------------------------------------------------

def _add_tapered_seg(
    canvas: VoxelCanvas,
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    ra: float,
    rb: float,
    pal: list[str],
    mat: int,
    part: int,
    seed: int = 11,
    scale=(2.8, 2.8, 2.8),
    overwrite: bool = True,
):
    """Fill a mottled tapered capsule between 3D points `a` and `b`."""
    r_max = max(ra, rb) + 1.8
    sl, x, y, z = canvas.bbox_slice(
        min(a[0], b[0]) - r_max, max(a[0], b[0]) + r_max,
        min(a[1], b[1]) - r_max, max(a[1], b[1]) + r_max,
        min(a[2], b[2]) - r_max, max(a[2], b[2]) + r_max,
    )
    if sl is None:
        return
    d = sd_tapered_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], ra, rb)
    mottled_fill(canvas, sl, x, y, z, d <= 0.0, pal, mat=mat, part=part, scale=scale, seed=seed, overwrite=overwrite)


def _add_dark_spine(
    canvas: VoxelCanvas,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    p2: tuple[float, float, float],
    r0: float,
    r1: float,
    r2: float,
    part: int = PART_DORSAL_SPINES,
    pal: list[str] = SERPENT_SPINE_PAL,
    mat: int = MAT_HORN,
    seed: int = 701,
    rx_ratio: float = 0.72,
):
    """Sculpt a sharp curved dark dorsal spike / horn with mottled scale shading."""
    max_r = max(r0, r1, r2) * max(1.0, rx_ratio) + 2.2
    pts = np.asarray([p0, p1, p2], dtype=np.float32)
    lo = pts.min(axis=0) - max_r
    hi = pts.max(axis=0) + max_r
    z_lo = max(0.0, float(lo[2]))
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], z_lo, hi[2], pad=1.0)
    if sl is None:
        return
    d = sd_curved_tuft(
        x, y, z,
        p0, p1, p2,
        r0 * rx_ratio, r0,
        r1 * rx_ratio, r1,
        r2 * rx_ratio, r2,
        tip_sharp=1.25,
        segments=8,
        bbox_pad=1.8,
    )
    mask = (d <= np.float32(0.0)) & (z >= np.float32(0.0))
    mottled_fill(
        canvas, sl, x, y, z, mask, pal,
        mat=mat, part=part,
        scale=(2.4, 2.4, 2.4), seed=seed,
        z_grad=0.008, z_ref=float(p0[2]),
    )


def _paint_viper_pattern(
    canvas: VoxelCanvas,
    sl,
    x: np.ndarray,
    y: np.ndarray,
    z: np.ndarray,
    mask: np.ndarray,
    best_s: np.ndarray,
    best_vdot: np.ndarray,
    best_lat: np.ndarray,
    best_r: np.ndarray,
    part_id: int,
    seed: int = 101,
):
    """Paint mottled viper diamond/saddle dorsal bands & ribbed cream ventral belly scutes."""
    if not np.any(mask):
        return

    bx, by, bz = np.broadcast_arrays(x, y, z)
    n_coarse = value_noise_3d(bx, by, bz, scale=(4.6, 4.6, 4.0), seed=seed)
    n_fine = value_noise_3d(bx, by, bz, scale=(1.9, 1.9, 1.9), seed=seed + 53)
    n_scale = value_noise_3d(bx, by, bz, scale=(2.6, 2.6, 2.4), seed=seed + 113)

    # 1. Warm cream-tan horizontally-ribbed ventral belly scutes
    belly_mask = mask & (best_vdot >= np.float32(0.44)) & (best_lat <= np.float32(0.76))
    scute_pitch = np.clip(np.float32(2.4) + best_r * np.float32(0.14), np.float32(2.6), np.float32(4.4))
    plate_phase = np.mod(best_s + np.float32(1.35) * (best_lat ** 2), scute_pitch)
    groove = belly_mask & (plate_phase < np.float32(0.95))
    plate_hi = belly_mask & (~groove) & (plate_phase > (scute_pitch - np.float32(1.1)))
    plate_mid = belly_mask & (~groove) & (~plate_hi)

    # 2. Dorsal & lateral mottled viper diamond / chevron saddle pattern
    dorsal_mask = mask & (~belly_mask)
    band_len = np.clip(np.float32(7.0) + best_r * np.float32(0.72), np.float32(8.0), np.float32(17.5))
    # Diamond chevron wave: shifts phase by |lat| so dark saddles taper into viper diamonds on flanks
    diamond_phase = (
        (best_s / band_len) * np.float32(2.0 * math.pi)
        + best_lat * np.float32(1.65)
        + (n_coarse - np.float32(0.5)) * np.float32(1.45)
    )
    saddle_wave = np.sin(diamond_phase)
    # Secondary lateral dark ocelli spots along the flanks
    flank_spot_wave = np.cos(
        (best_s / (band_len * np.float32(0.52))) * np.float32(2.0 * math.pi)
        + (n_coarse - np.float32(0.5)) * np.float32(1.2)
    )
    # Dark charcoal-espresso saddles on back + spotted dark flank blotches + crisp scale mottling
    dark_score = (
        saddle_wave
        - np.float32(0.32) * best_vdot
        + np.float32(0.28) * np.where(best_lat > np.float32(0.52), flank_spot_wave, np.float32(0.0))
        + (n_fine - np.float32(0.5)) * np.float32(0.55)
    )
    dark_mask = dorsal_mask & (dark_score > np.float32(0.08))
    ochre_mask = dorsal_mask & (~dark_mask)

    # Crisp dark spine stripe running down the dorsal crest for dramatic contrast
    crest_stripe = dorsal_mask & (best_vdot < np.float32(-0.62)) & (best_lat < np.float32(0.30))
    dark_mask = dark_mask | crest_stripe
    ochre_mask = dorsal_mask & (~dark_mask)

    # Paint ochre scales
    if np.any(ochre_mask):
        t_och = np.clip(
            n_scale * np.float32(0.62) + n_fine * np.float32(0.38)
            + np.float32(0.14) * (np.float32(0.15) - dark_score),
            np.float32(0.0), np.float32(1.0),
        )
        canvas.fill_mask(
            sl, ochre_mask,
            color=palette_lookup(t_och, SERPENT_OCHRE_SCALE_PAL),
            mat=MAT_SCALE, part=part_id,
        )

    # Paint dark espresso-charcoal scales
    if np.any(dark_mask):
        t_dk = np.clip(
            n_scale * np.float32(0.58) + n_fine * np.float32(0.42),
            np.float32(0.0), np.float32(1.0),
        )
        canvas.fill_mask(
            sl, dark_mask,
            color=palette_lookup(t_dk, SERPENT_DARK_SCALE_PAL),
            mat=MAT_SCALE, part=part_id,
        )

    # Paint cream ventral belly scutes & transverse seam grooves
    if np.any(plate_mid):
        t_bm = np.clip(n_scale * np.float32(0.55) + n_fine * np.float32(0.45), np.float32(0.0), np.float32(1.0))
        canvas.fill_mask(
            sl, plate_mid,
            color=palette_lookup(t_bm, SERPENT_BELLY_PAL[1:4]),
            mat=MAT_SCALE, part=part_id,
        )
    if np.any(plate_hi):
        t_bh = np.clip(np.float32(0.45) + n_fine * np.float32(0.55), np.float32(0.0), np.float32(1.0))
        canvas.fill_mask(
            sl, plate_hi,
            color=palette_lookup(t_bh, SERPENT_BELLY_PAL[2:]),
            mat=MAT_SCALE, part=part_id,
        )
    if np.any(groove):
        canvas.fill_mask(
            sl, groove,
            color=hex_to_lin(SERPENT_BELLY_PAL[0]),
            mat=MAT_SCALE, part=part_id,
        )


# -----------------------------------------------------------------------------
# 1. Coiled Body, Tail Tip & Reared S-Curve Neck
# -----------------------------------------------------------------------------

def _build_serpent_body(canvas: VoxelCanvas, cl: dict[str, np.ndarray]) -> None:
    """Sculpt continuous heavy double-coil body, tapering tail, and reared S-curve neck."""
    pos = cl["pos"]
    rad = cl["rad"]
    part_arr = cl["part"]
    s_arr = cl["s"]
    V_arr = cl["V"]
    L_arr = cl["L"]

    n_segs = len(pos) - 1
    chunk_sz = 9
    for start in range(0, n_segs, chunk_sz):
        end = min(n_segs, start + chunk_sz)
        sub_p = pos[start : end + 1]
        sub_r = rad[start : end + 1]
        sub_s = s_arr[start : end + 1]
        sub_v = V_arr[start : end + 1]
        sub_l = L_arr[start : end + 1]
        sub_part = part_arr[start : end + 1]

        rmax = float(sub_r.max()) + 3.0
        lo = sub_p.min(axis=0) - rmax
        hi = sub_p.max(axis=0) + rmax
        z_lo = max(0.0, float(lo[2]))
        sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], z_lo, hi[2], pad=1.0)
        if sl is None:
            continue

        shape = (x.shape[0], y.shape[1], z.shape[2])
        d_body = np.full(shape, np.float32(1e4), dtype=np.float32)

        for i in range(len(sub_p) - 1):
            a = sub_p[i]
            b = sub_p[i + 1]
            ra = float(sub_r[i])
            rb = float(sub_r[i + 1])
            d_seg = sd_tapered_capsule(
                x, y, z,
                float(a[0]), float(a[1]), float(a[2]),
                float(b[0]), float(b[1]), float(b[2]),
                ra, rb,
            )
            d_body = np.minimum(d_body, d_seg)

        # Quick skip if chunk shell empty
        near = d_body <= np.float32(2.2)
        if not np.any(near):
            continue

        # Compute closest centerline frame per voxel in chunk for pattern & keeled relief
        best_d2 = np.full(shape, np.float32(1e9), dtype=np.float32)
        best_s = np.zeros(shape, dtype=np.float32)
        best_vdot = np.zeros(shape, dtype=np.float32)
        best_lat = np.zeros(shape, dtype=np.float32)
        best_r = np.full(shape, np.float32(10.0), dtype=np.float32)
        best_part = np.full(shape, sub_part[0], dtype=np.uint8)

        for i in range(len(sub_p)):
            px, py, pz = float(sub_p[i, 0]), float(sub_p[i, 1]), float(sub_p[i, 2])
            pr = float(sub_r[i])
            dx = x - np.float32(px)
            dy = y - np.float32(py)
            dz = z - np.float32(pz)
            d2 = dx * dx + dy * dy + dz * dz
            closer = near & (d2 < best_d2)
            if np.any(closer):
                vx, vy, vz = float(sub_v[i, 0]), float(sub_v[i, 1]), float(sub_v[i, 2])
                lx, ly, lz = float(sub_l[i, 0]), float(sub_l[i, 1]), float(sub_l[i, 2])
                inv_r = np.float32(1.0 / max(pr, 1.0))
                vdot = (dx * np.float32(vx) + dy * np.float32(vy) + dz * np.float32(vz)) * inv_r
                lat = np.abs(dx * np.float32(lx) + dy * np.float32(ly) + dz * np.float32(lz)) * inv_r
                best_d2 = np.where(closer, d2, best_d2)
                best_s = np.where(closer, np.float32(sub_s[i]), best_s)
                best_vdot = np.where(closer, vdot, best_vdot)
                best_lat = np.where(closer, lat, best_lat)
                best_r = np.where(closer, np.float32(pr), best_r)
                best_part = np.where(closer, sub_part[i], best_part)

        # Tactile 1-2 voxel keeled viper scale relief on dorsal/lateral flanks
        # + subtle stepped shingle relief on ventral belly scutes!
        bx, by, bz = np.broadcast_arrays(x, y, z)
        keel_wave = np.sin(best_s * np.float32(0.85) + best_lat * np.float32(4.2)) * np.cos(best_s * np.float32(0.42) - best_lat * np.float32(3.6))
        keel_noise = value_noise_3d(bx, by, bz, scale=(2.5, 2.5, 2.5), seed=211 + start) - np.float32(0.5)
        is_dorsal = best_vdot < np.float32(0.36)
        keel_disp = np.where(
            is_dorsal,
            np.float32(0.75) * keel_wave + np.float32(0.95) * keel_noise,
            np.float32(0.0),
        )
        # Ventral scute shingle step
        scute_pitch = np.clip(np.float32(2.4) + best_r * np.float32(0.14), np.float32(2.6), np.float32(4.4))
        scute_saw = (np.mod(best_s, scute_pitch) / scute_pitch) - np.float32(0.5)
        belly_disp = np.where(~is_dorsal, np.float32(0.55) * scute_saw, np.float32(0.0))

        # Slight ventral flattening at ground contact Z = 0 so lower coil looks heavy & seated
        d_sculpt = d_body - keel_disp - belly_disp
        body_mask = (d_sculpt <= np.float32(0.0)) & (z >= np.float32(0.0))
        if not np.any(body_mask):
            continue

        # Paint per semantic part ID present in this chunk
        for pid in np.unique(best_part[body_mask]):
            pm = body_mask & (best_part == pid)
            _paint_viper_pattern(
                canvas, sl, x, y, z, pm,
                best_s, best_vdot, best_lat, best_r,
                part_id=int(pid),
                seed=101 + int(pid) * 19,
            )


# -----------------------------------------------------------------------------
# 2. Wide Flared Cobra Hood (PART_NECK_UPPER_HOOD = 4)
# -----------------------------------------------------------------------------

def _build_cobra_hood(canvas: VoxelCanvas, cl: dict[str, np.ndarray]) -> None:
    """Build dramatic cupped cobra hood wings flanking the upper S-curved reared neck."""
    pos = cl["pos"]
    s_arr = cl["s"]
    V_arr = cl["V"]
    L_arr = cl["L"]

    # Extract upper-neck samples inside hood vertical span [68, 125]
    hood_idx = [i for i in range(len(pos)) if 68.0 <= float(pos[i, 2]) <= 125.0]
    if len(hood_idx) < 4:
        return

    sl, x, y, z = canvas.bbox_slice(-34.0, 34.0, -26.0, 30.0, 66.0, 128.0, pad=1.0)
    if sl is None:
        return

    shape = (x.shape[0], y.shape[1], z.shape[2])
    d_hood = np.full(shape, np.float32(1e4), dtype=np.float32)
    best_d2 = np.full(shape, np.float32(1e9), dtype=np.float32)
    best_s = np.zeros(shape, dtype=np.float32)
    best_vdot = np.zeros(shape, dtype=np.float32)
    best_lat_frac = np.zeros(shape, dtype=np.float32)

    # Sweep paired cupped lateral wing capsules along each upper-neck slice
    for k in range(len(hood_idx) - 1):
        i0 = hood_idx[k]
        i1 = hood_idx[k + 1]
        p0, p1 = pos[i0], pos[i1]
        z0, z1 = float(p0[2]), float(p1[2])
        w0 = _hood_half_width(z0)
        w1 = _hood_half_width(z1)
        if w0 < 4.0 and w1 < 4.0:
            continue

        # Cup wings slightly forward along V (cobra hood curves forward to frame the belly!)
        v0, v1 = V_arr[i0], V_arr[i1]
        for side in (-1.0, 1.0):
            # Inner thick muscular hood rib -> outer curved armored rim
            in0 = (float(p0[0]) + side * w0 * 0.48, float(p0[1]) + float(v0[1]) * 1.4, z0 + float(v0[2]) * 1.0)
            in1 = (float(p1[0]) + side * w1 * 0.48, float(p1[1]) + float(v1[1]) * 1.4, z1 + float(v1[2]) * 1.0)
            out0 = (float(p0[0]) + side * w0, float(p0[1]) + float(v0[1]) * 4.8, z0 + float(v0[2]) * 3.4)
            out1 = (float(p1[0]) + side * w1, float(p1[1]) + float(v1[1]) * 4.8, z1 + float(v1[2]) * 3.4)

            # Transverse wing rib across the slice + longitudinal rim beam for watertight hood sheet
            d_rib = sd_tapered_capsule(
                x, y, z,
                in0[0], in0[1], in0[2],
                out0[0], out0[1], out0[2],
                6.2, 3.0,
            )
            d_rim = sd_tapered_capsule(
                x, y, z,
                out0[0], out0[1], out0[2],
                out1[0], out1[1], out1[2],
                3.1, 3.1,
            )
            d_mid = sd_tapered_capsule(
                x, y, z,
                in0[0], in0[1], in0[2],
                in1[0], in1[1], in1[2],
                6.4, 6.2,
            )
            d_hood = np.minimum(d_hood, np.minimum(d_rib, np.minimum(d_rim, d_mid)))

    near = d_hood <= np.float32(2.0)
    if not np.any(near):
        return

    # Map each hood voxel to nearest spine slice for hood markings & scale texture
    for idx in hood_idx:
        px, py, pz = float(pos[idx, 0]), float(pos[idx, 1]), float(pos[idx, 2])
        wh = max(10.0, _hood_half_width(pz))
        dx = x - np.float32(px)
        dy = y - np.float32(py)
        dz = z - np.float32(pz)
        d2 = dy * dy + dz * dz + np.float32(0.18) * dx * dx
        closer = near & (d2 < best_d2)
        if np.any(closer):
            vx, vy, vz = float(V_arr[idx, 0]), float(V_arr[idx, 1]), float(V_arr[idx, 2])
            vdot = (dx * np.float32(vx) + dy * np.float32(vy) + dz * np.float32(vz)) * np.float32(1.0 / 6.5)
            lat_f = np.abs(dx) * np.float32(1.0 / wh)
            best_d2 = np.where(closer, d2, best_d2)
            best_s = np.where(closer, np.float32(s_arr[idx]), best_s)
            best_vdot = np.where(closer, vdot, best_vdot)
            best_lat_frac = np.where(closer, lat_f, best_lat_frac)

    bx, by, bz = np.broadcast_arrays(x, y, z)
    n_k = value_noise_3d(bx, by, bz, scale=(2.6, 2.6, 2.6), seed=317) - np.float32(0.5)
    # Keeled relief on back & outer hood rims
    d_hood = d_hood - np.where(best_vdot < np.float32(0.25), np.float32(0.85) * n_k, np.float32(0.25) * n_k)
    hood_mask = d_hood <= np.float32(0.0)
    # Don't overwrite central front belly scutes already sculpted cleanly on the neck core
    existing_belly = canvas.occ[sl] & (np.abs(bx) < np.float32(7.6)) & (best_vdot > np.float32(0.25))
    hood_mask = hood_mask & (~existing_belly)
    if not np.any(hood_mask):
        return

    n_pat = value_noise_3d(bx, by, bz, scale=(3.4, 3.4, 3.0), seed=331)
    n_fine = value_noise_3d(bx, by, bz, scale=(1.8, 1.8, 1.8), seed=347)

    front_face = hood_mask & (best_vdot >= np.float32(0.05))
    back_face = hood_mask & (~front_face)

    # Front of flared hood: warm ochre-amber wings with dramatic dark espresso cobra spots & dark outer rim
    front_rim = front_face & (best_lat_frac > np.float32(0.76))
    front_spots = (
        front_face
        & (~front_rim)
        & (best_lat_frac > np.float32(0.40))
        & (np.sin(best_s * np.float32(0.46) + (n_pat - np.float32(0.5)) * np.float32(1.1)) > np.float32(0.22))
    )
    front_dark = front_rim | front_spots
    front_ochre = front_face & (~front_dark)

    # Back of flared hood: bold dark charcoal-espresso & ochre viper chevrons
    back_wave = np.sin(best_s * np.float32(0.42) + best_lat_frac * np.float32(2.6) + (n_pat - np.float32(0.5)) * np.float32(1.2))
    back_dark = back_face & ((back_wave > np.float32(-0.08)) | (best_lat_frac > np.float32(0.78)))
    back_ochre = back_face & (~back_dark)

    all_dark = front_dark | back_dark
    all_ochre = front_ochre | back_ochre

    if np.any(all_ochre):
        t_o = np.clip(n_pat * np.float32(0.6) + n_fine * np.float32(0.4), np.float32(0.0), np.float32(1.0))
        canvas.fill_mask(sl, all_ochre, color=palette_lookup(t_o, SERPENT_OCHRE_SCALE_PAL), mat=MAT_SCALE, part=PART_NECK_UPPER_HOOD)
    if np.any(all_dark):
        t_d = np.clip(n_pat * np.float32(0.55) + n_fine * np.float32(0.45), np.float32(0.0), np.float32(1.0))
        canvas.fill_mask(sl, all_dark, color=palette_lookup(t_d, SERPENT_DARK_SCALE_PAL), mat=MAT_SCALE, part=PART_NECK_UPPER_HOOD)


# -----------------------------------------------------------------------------
# 3. Triangular Viper Head (PART_HEAD = 5) & Hinged Open Jaw (PART_LOWER_JAW = 6)
# -----------------------------------------------------------------------------

def _build_viper_head_and_jaw(canvas: VoxelCanvas) -> None:
    """Build menacing wide-open viper head with ivory fangs, crimson mouth, glowing amber eyes & forked tongue."""
    # --- A. Upper Triangular Viper Skull (PART_HEAD = 5) ---
    sl, x, y, z = canvas.bbox_slice(-22.0, 22.0, -48.0, -4.0, 106.0, 138.0, pad=1.0)
    if sl is None:
        return

    # Broad rear venom-gland temporal cheeks giving unmistakable triangular pit-viper silhouette
    d_cran = sd_ellipsoid(x, y, z, 0.0, -21.0, 126.4, 9.6, 11.8, 6.2)
    d_cheek_l = sd_rotated_ellipsoid(x, y, z,  8.6, -18.0, 124.4, 6.8, 9.0, 5.4, rot=(0.0, 0.0, -22.0))
    d_cheek_r = sd_rotated_ellipsoid(x, y, z, -8.6, -18.0, 124.4, 6.8, 9.0, 5.4, rot=(0.0, 0.0,  22.0))
    d_skull = smin(d_cran, np.minimum(d_cheek_l, d_cheek_r), k=2.8)

    # Muscular angular upper snout thrusting forward (-Y)
    d_snout = sd_tapered_capsule(x, y, z, 0.0, -22.5, 125.2, 0.0, -40.5, 123.6, 8.2, 4.9)
    d_nose = sd_ellipsoid(x, y, z, 0.0, -41.5, 123.4, 5.6, 4.4, 3.6)
    d_skull = smin(d_skull, smin(d_snout, d_nose, k=1.8), k=2.4)

    # Heavy overhanging dark brow ridges framing the recessed amber eyes
    d_brow_l = sd_tapered_capsule(x, y, z,  4.4, -37.2, 126.8,  10.8, -22.5, 130.6, 2.2, 3.0)
    d_brow_r = sd_tapered_capsule(x, y, z, -4.4, -37.2, 126.8, -10.8, -22.5, 130.6, 2.2, 3.0)
    d_skull = smin(d_skull, np.minimum(d_brow_l, d_brow_r), k=1.4)

    # Upper lip ridges along maxilla sides
    d_lip_l = sd_tapered_capsule(x, y, z,  8.2, -21.0, 120.8,  4.8, -40.5, 120.8, 2.1, 1.8)
    d_lip_r = sd_tapered_capsule(x, y, z, -8.2, -21.0, 120.8, -4.8, -40.5, 120.8, 2.1, 1.8)
    d_skull = smin(d_skull, np.minimum(d_lip_l, d_lip_r), k=1.0)

    # Subtle keeled head-scale relief on top/cheeks
    bx, by, bz = np.broadcast_arrays(x, y, z)
    n_h = value_noise_3d(bx, by, bz, scale=(2.4, 2.4, 2.4), seed=401) - np.float32(0.5)
    d_skull = d_skull - np.where(bz > np.float32(122.0), np.float32(0.75) * n_h, np.float32(0.0))

    # Carve hollow arched upper mouth cavity (palate) cleanly underneath the snout!
    d_palate_cut = sd_ellipsoid(x, y, z, 0.0, -32.0, 116.8, 6.2, 13.5, 5.2)
    d_throat_cut = sd_ellipsoid(x, y, z, 0.0, -22.5, 117.2, 6.8, 7.5, 5.0)
    d_mouth_void = np.minimum(d_palate_cut, d_throat_cut)
    d_skull = smax(d_skull, -d_mouth_void, k=0.7)
    # Clean bottom cutoff of upper jaw so mouth stays wide open
    d_skull = smax(d_skull, np.float32(119.2) - z - np.float32(0.08) * np.maximum(np.float32(0.0), y + np.float32(20.0)), k=0.6)

    # Carve recessed eye sockets & nostril/loreal heat pits
    d_sock_l = sd_ellipsoid(x, y, z,  8.8, -28.8, 125.6, 2.3, 2.9, 2.2)
    d_sock_r = sd_ellipsoid(x, y, z, -8.8, -28.8, 125.6, 2.3, 2.9, 2.2)
    d_nost_l = sd_sphere(x, y, z,  3.8, -41.6, 124.2, 1.15)
    d_nost_r = sd_sphere(x, y, z, -3.8, -41.6, 124.2, 1.15)
    d_pit_l = sd_sphere(x, y, z,  5.5, -36.5, 123.2, 1.05)
    d_pit_r = sd_sphere(x, y, z, -5.5, -36.5, 123.2, 1.05)
    d_skull = smax(d_skull, -np.minimum(d_sock_l, d_sock_r), k=0.4)
    d_skull = smax(d_skull, -np.minimum(d_nost_l, d_nost_r), k=0.25)
    d_skull = smax(d_skull, -np.minimum(d_pit_l, d_pit_r), k=0.25)

    skull_mask = d_skull <= np.float32(0.0)
    # Base mottled dark charcoal-espresso viper skull
    mottled_fill(
        canvas, sl, x, y, z, skull_mask,
        SERPENT_DARK_SCALE_PAL, mat=MAT_SCALE, part=PART_HEAD,
        scale=(2.6, 2.6, 2.4), seed=409, z_grad=0.008, z_ref=125.0,
    )

    # Warm ochre-amber cheek & snout-side viper blotches (high contrast against dark crown/brows)
    n_face = value_noise_3d(bx, by, bz, scale=(3.4, 3.6, 3.0), seed=419)
    ochre_face = (
        skull_mask
        & (bz < np.float32(127.6))
        & (
            ((np.abs(bx) > np.float32(4.2)) & (by < np.float32(-14.0)) & (n_face > np.float32(0.40)))
            | ((by < np.float32(-33.5)) & (bz < np.float32(125.2)) & (n_face > np.float32(0.36)))
        )
    )
    mottled_fill(
        canvas, sl, x, y, z, ochre_face,
        SERPENT_OCHRE_SCALE_PAL, mat=MAT_SCALE, part=PART_HEAD,
        scale=(2.4, 2.4, 2.4), seed=421,
    )

    # Crimson-pink arched upper palate & dark maroon recessed throat lining
    palate_shell = skull_mask & (d_mouth_void <= np.float32(2.3)) & (bz < np.float32(122.4))
    mottled_fill(
        canvas, sl, x, y, z, palate_shell,
        SERPENT_MOUTH_PAL[1:], mat=MAT_FLESH, part=PART_HEAD,
        scale=(2.6, 2.6, 2.6), seed=433,
    )
    deep_throat = palate_shell & (by > np.float32(-26.5)) & (np.abs(bx) < np.float32(5.2))
    canvas.paint_mask(sl, deep_throat, color=hex_to_lin(SERPENT_MOUTH_PAL[0]), mat=MAT_FLESH, part=PART_HEAD)

    # Recessed fierce glowing amber-gold viper eyes with vertical black slit pupils (MAT_EYE)
    eye_col = hex_to_lin(SERPENT_EYE_HEX)
    eye_hi = hex_to_lin("#ffe67a")
    slit_col = hex_to_lin("#120a05")
    for side in (-1.0, 1.0):
        ex, ey, ez = side * 8.6, -28.9, 125.6
        d_eye = sd_ellipsoid(x, y, z, ex, ey, ez, 2.15, 2.55, 1.95)
        eye_m = d_eye <= np.float32(0.0)
        canvas.fill_mask(sl, eye_m, color=eye_col, mat=MAT_EYE, part=PART_HEAD)
        hi_m = eye_m & (bz > np.float32(ez + 0.65)) & (by < np.float32(ey + 0.4))
        canvas.paint_mask(sl, hi_m, color=eye_hi, mat=MAT_EYE, part=PART_HEAD)
        # Vertical slit pupil facing outward & slightly forward
        slit_m = (
            eye_m
            & (np.abs(by - np.float32(ey - 0.55)) <= np.float32(0.62))
            & (np.abs(bx - np.float32(ex + side * 0.85)) <= np.float32(1.45))
        )
        canvas.paint_mask(sl, slit_m, color=slit_col, mat=MAT_EYE, part=PART_HEAD)

    # Twin prominent curved ivory venom fangs protruding cleanly from upper maxilla!
    for side in (-1.0, 1.0):
        _add_dark_spine(
            canvas,
            (side * 4.6, -38.6, 120.4),
            (side * 4.5, -39.4, 114.6),
            (side * 4.3, -36.8, 108.6),
            1.75, 1.15, 0.50,
            part=PART_HEAD, pal=SERPENT_FANG_PAL, mat=_MAT_FANG,
            seed=451 + int(side > 0), rx_ratio=0.90,
        )
        # Smaller secondary upper viper teeth behind the main fangs
        _add_tapered_seg(
            canvas,
            (side * 5.9, -31.8, 119.6),
            (side * 5.6, -30.8, 115.6),
            1.05, 0.45,
            SERPENT_FANG_PAL, mat=_MAT_FANG, part=PART_HEAD, seed=461,
        )
        _add_tapered_seg(
            canvas,
            (side * 6.6, -26.2, 119.4),
            (side * 6.3, -25.4, 116.2),
            0.95, 0.42,
            SERPENT_FANG_PAL, mat=_MAT_FANG, part=PART_HEAD, seed=463,
        )

    # Upper half of rear fleshy crimson mouth commissures (connecting upper jaw to hinge)
    for side in (-1.0, 1.0):
        _add_tapered_seg(
            canvas,
            (side * 7.4, -20.5, 120.2),
            (side * 7.2, -22.2, 116.2),
            2.1, 1.9,
            SERPENT_MOUTH_PAL[:3], mat=MAT_FLESH, part=PART_HEAD, seed=470 + int(side > 0),
        )

    # --- B. Hinged Open Lower Jaw (PART_LOWER_JAW = 6) ---
    # Pivots cleanly from (0, -17.0, 118.0) and opens down to chin at (0, -39.8, 102.8)
    sl_j, xj, yj, zj = canvas.bbox_slice(-16.0, 16.0, -56.0, -12.0, 88.0, 122.0, pad=1.0)
    if sl_j is not None:
        # Left & right V-shaped mandible rami + rounded chin tip
        d_ram_l = sd_tapered_capsule(xj, yj, zj,  7.4, -17.8, 117.0,  3.2, -38.8, 103.2, 3.2, 2.3)
        d_ram_r = sd_tapered_capsule(xj, yj, zj, -7.4, -17.8, 117.0, -3.2, -38.8, 103.2, 3.2, 2.3)
        d_chin = sd_ellipsoid(xj, yj, zj, 0.0, -39.4, 103.0, 4.6, 3.6, 2.4)
        # Concave floor/throat pouch between left & right mandibles
        d_floor = sd_tapered_capsule(xj, yj, zj, 0.0, -18.5, 114.8, 0.0, -37.2, 102.6, 5.8, 3.6)
        d_jaw = smin(smin(np.minimum(d_ram_l, d_ram_r), d_chin, k=1.4), d_floor, k=1.8)

        # Carve recessed concave crimson mouth bed along top of lower jaw
        d_bed_cut = sd_tapered_capsule(xj, yj, zj, 0.0, -21.0, 117.0, 0.0, -36.0, 106.4, 4.8, 2.6)
        d_jaw = smax(d_jaw, -d_bed_cut, k=0.6)

        jaw_mask = d_jaw <= np.float32(0.0)
        bxj, byj, bzj = np.broadcast_arrays(xj, yj, zj)

        # Outer lower jaw rim: dark charcoal-espresso viper scales
        mottled_fill(
            canvas, sl_j, xj, yj, zj, jaw_mask,
            SERPENT_DARK_SCALE_PAL, mat=MAT_SCALE, part=PART_LOWER_JAW,
            scale=(2.6, 2.6, 2.4), seed=501,
        )

        # Underside chin/throat: warm cream-tan ventral scales
        # Slope plane along the underside of the angled open jaw
        jaw_mid_z = np.float32(117.0) + (byj + np.float32(17.8)) * np.float32(0.65)
        under_chin = jaw_mask & (bzj < (jaw_mid_z - np.float32(1.4))) & (np.abs(bxj) < np.float32(5.4))
        mottled_fill(
            canvas, sl_j, xj, yj, zj, under_chin,
            SERPENT_BELLY_PAL[1:], mat=MAT_SCALE, part=PART_LOWER_JAW,
            scale=(3.0, 3.0, 2.4), seed=507,
        )

        # Interior crimson-pink fleshy mouth floor & gum lining
        inner_mouth = jaw_mask & (bzj > (jaw_mid_z - np.float32(0.4))) & (d_bed_cut <= np.float32(2.4))
        mottled_fill(
            canvas, sl_j, xj, yj, zj, inner_mouth,
            SERPENT_MOUTH_PAL, mat=MAT_FLESH, part=PART_LOWER_JAW,
            scale=(2.4, 2.4, 2.4), seed=515,
        )

    # Lower half of rear jaw commissure muscles
    for side in (-1.0, 1.0):
        _add_tapered_seg(
            canvas,
            (side * 7.2, -22.2, 116.2),
            (side * 6.8, -24.5, 112.0),
            1.9, 1.7,
            SERPENT_MOUTH_PAL[:3], mat=MAT_FLESH, part=PART_LOWER_JAW, seed=520 + int(side > 0),
        )

    # Small curved pale ivory lower mandibular teeth along jaw rim
    lower_teeth = [
        (5.5, -27.2, 110.8, 113.8),
        (4.5, -32.4, 107.6, 110.6),
        (3.3, -36.8, 105.0, 108.0),
    ]
    for side in (-1.0, 1.0):
        for idx, (tx, ty, tz0, tz1) in enumerate(lower_teeth):
            _add_tapered_seg(
                canvas,
                (side * tx, ty, tz0),
                (side * tx * 0.94, ty + 0.6, tz1),
                0.88, 0.38,
                SERPENT_FANG_PAL, mat=_MAT_FANG, part=PART_LOWER_JAW,
                seed=530 + idx * 3 + int(side > 0),
            )

    # --- C. Long Dark Forked Tongue (PART_LOWER_JAW = 6) ---
    # Emerges from crimson mouth center, arches over chin lip & flicks forward-downward!
    tongue_pts = [
        (0.0, -25.0, 112.4, 1.45),
        (0.0, -33.5, 107.4, 1.25),
        (0.0, -41.5, 104.2, 1.10),
        (0.0, -46.8, 100.0, 0.98),
        (0.0, -49.6,  96.2, 0.90),
    ]
    for i in range(len(tongue_pts) - 1):
        p0, p1 = tongue_pts[i], tongue_pts[i + 1]
        _add_tapered_seg(
            canvas, p0[:3], p1[:3], p0[3], p1[3],
            SERPENT_TONGUE_PAL, mat=MAT_FLESH, part=PART_LOWER_JAW,
            seed=550 + i,
        )
    # Crisp Y-fork split tines flicking forward-downward
    fork_base = (0.0, -49.6, 96.2)
    for side in (-1.0, 1.0):
        _add_tapered_seg(
            canvas,
            fork_base,
            (side * 2.9, -53.6, 91.2),
            0.85, 0.45,
            SERPENT_TONGUE_PAL, mat=MAT_FLESH, part=PART_LOWER_JAW,
            seed=560 + int(side > 0),
        )


# -----------------------------------------------------------------------------
# 4. Swept-Back Spiky Dorsal Crest, Brow/Crown Horns & Hood Spikes (PART_DORSAL_SPINES = 8)
# -----------------------------------------------------------------------------

def _build_all_serpent_spines(canvas: VoxelCanvas, cl: dict[str, np.ndarray]) -> None:
    """Bristle the head, hood margins, reared neck, both coils & tail with fierce dark swept-back spikes."""
    # --- A. Head Brow Horns, Crown Crest Spines & Cheek Spurs ---
    # 1. Twin swept-back supraorbital brow horns (iconic horned viper silhouette!)
    for side in (-1.0, 1.0):
        _add_dark_spine(
            canvas,
            (side * 7.6, -26.0, 129.2),
            (side * 11.4, -18.5, 134.8),
            (side * 14.0, -10.5, 138.2),
            2.1, 1.3, 0.52,
            part=PART_DORSAL_SPINES, seed=601 + int(side > 0),
        )
        # Secondary smaller brow thorn forward of main brow horn
        _add_dark_spine(
            canvas,
            (side * 6.2, -32.8, 127.6),
            (side * 8.6, -28.6, 131.6),
            (side * 10.0, -24.2, 134.0),
            1.5, 0.95, 0.45,
            part=PART_DORSAL_SPINES, seed=605 + int(side > 0),
        )
        # Twin tall swept-back occipital crown horns reaching ~140v (~1.68u world height!)
        _add_dark_spine(
            canvas,
            (side * 4.8, -16.2, 130.6),
            (side * 6.5,  -8.5, 136.4),
            (side * 7.4,  -1.0, 139.6),
            2.2, 1.35, 0.55,
            part=PART_DORSAL_SPINES, seed=610 + int(side > 0),
        )
        # Jagged temporal / cheek jaw-angle spurs flaring off rear triangular viper head
        _add_dark_spine(
            canvas,
            (side * 12.2, -16.5, 124.2),
            (side * 15.8, -12.0, 126.2),
            (side * 18.6,  -7.5, 127.5),
            1.9, 1.15, 0.48,
            part=PART_DORSAL_SPINES, seed=615 + int(side > 0),
        )
        _add_dark_spine(
            canvas,
            (side * 11.4, -19.5, 121.2),
            (side * 14.6, -15.8, 121.8),
            (side * 16.8, -12.0, 122.4),
            1.55, 0.95, 0.45,
            part=PART_DORSAL_SPINES, seed=620 + int(side > 0),
        )

    # 2. Central spiky crown ridge marching from nose bridge over skull crown to nape
    crown_spikes = [
        ((0.0, -34.0, 127.6), (0.0, -30.8, 131.2), (0.0, -27.2, 133.2), 1.5, 0.95, 0.45),
        ((0.0, -27.5, 129.6), (0.0, -23.2, 134.5), (0.0, -18.2, 137.0), 1.9, 1.15, 0.50),
        ((0.0, -20.5, 130.8), (0.0, -15.2, 136.4), (0.0,  -9.5, 139.2), 2.1, 1.30, 0.52),
        ((0.0, -13.0, 130.6), (0.0,  -7.2, 136.0), (0.0,  -1.5, 138.8), 2.1, 1.30, 0.52),
    ]
    for idx, (p0, p1, p2, r0, r1, r2) in enumerate(crown_spikes):
        _add_dark_spine(canvas, p0, p1, p2, r0, r1, r2, part=PART_DORSAL_SPINES, seed=630 + idx)

    # --- B. Flared Cobra Hood Outer-Rim Spikes ---
    pos = cl["pos"]
    T_arr = cl["T"]
    V_arr = cl["V"]
    L_arr = cl["L"]
    rad = cl["rad"]
    s_arr = cl["s"]

    # Place 7 jagged swept-back spikes along both +X and -X outer margins of the flared hood
    hood_z_targets = [76.0, 84.0, 92.0, 100.0, 108.0, 115.0, 121.0]
    for hi, zt in enumerate(hood_z_targets):
        # Find closest upper-neck sample to zt
        best_i = min(
            (i for i in range(len(pos)) if float(pos[i, 2]) >= 68.0),
            key=lambda i: abs(float(pos[i, 2]) - zt),
        )
        p = pos[best_i]
        v = V_arr[best_i]
        t = T_arr[best_i]
        wh = _hood_half_width(float(p[2]))
        if wh < 5.0:
            continue
        sp_len = 5.4 + 2.4 * math.sin(math.pi * (hi + 0.5) / len(hood_z_targets))
        for side in (-1.0, 1.0):
            bx = float(p[0]) + side * (wh - 0.6)
            by = float(p[1]) + float(v[1]) * 4.4
            bz = float(p[2]) + float(v[2]) * 3.0
            # Sweep outward (+-X), backward (-V), and slightly down-back (-T)
            dx = side * 0.78
            dy = -float(v[1]) * 0.56 - float(t[1]) * 0.25
            dz = -float(v[2]) * 0.42 - float(t[2]) * 0.25 + 0.18
            dln = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-6
            dx, dy, dz = dx / dln, dy / dln, dz / dln
            p0 = (bx, by, bz)
            p1 = (bx + dx * sp_len * 0.54, by + dy * sp_len * 0.54, bz + dz * sp_len * 0.54)
            p2 = (bx + dx * sp_len, by + dy * sp_len + 1.2, bz + dz * sp_len)
            _add_dark_spine(
                canvas, p0, p1, p2,
                1.75, 1.05, 0.46,
                part=PART_DORSAL_SPINES, seed=650 + hi * 4 + int(side > 0),
            )

    # --- C. Continuous Bristling Dorsal Spine Ridge along Entire Body (Nape -> Coils -> Tail Tip) ---
    s_total = float(s_arr[-1])
    # Step evenly along arc length from tail tip (s=7) up to nape (s_total - 3)
    s_cur = 7.5
    sp_idx = 0
    while s_cur <= s_total - 2.5:
        # Locate sample index closest to s_cur
        idx = int(np.searchsorted(s_arr, s_cur))
        idx = max(1, min(len(pos) - 2, idx))
        p = pos[idx]
        r = float(rad[idx])
        t = T_arr[idx]
        v = V_arr[idx]
        l = L_arr[idx]
        # Dorsal outward normal: on reared neck/hood use -V (sweeping off back crest);
        # on horizontal coils & tail blend toward upward + radially outward so coil spines
        # bristle dramatically around the outer silhouette instead of tucking inside the coil!
        pz = float(p[2])
        rx_c, ry_c = float(p[0]), float(p[1]) - 4.0
        rln_c = math.sqrt(rx_c * rx_c + ry_c * ry_c) + 1e-6
        d_coil = np.array([0.56 * (rx_c / rln_c), 0.56 * (ry_c / rln_c), 0.83], dtype=np.float32)
        d_coil /= np.maximum(np.linalg.norm(d_coil), np.float32(1e-6))
        t_rear_sp = np.float32(_smoothstep_scalar(34.0, 52.0, pz))
        d_vec = (np.float32(1.0) - t_rear_sp) * d_coil + t_rear_sp * (-v)
        d_vec /= np.maximum(np.linalg.norm(d_vec), np.float32(1e-6))

        # Spine size scales dramatically on reared neck crest & heavy coils, tapering cleanly to tail tip
        if pz >= 52.0:
            sp_len = 8.4 + 2.4 * _smoothstep_scalar(70.0, 118.0, pz)
            r0 = 2.25
            step = 4.6
        elif pz >= 16.0:
            sp_len = 6.2 + 0.16 * r
            r0 = 2.05
            step = 5.0
        else:
            sp_len = max(3.0, 2.2 + 0.42 * r)
            r0 = max(1.05, 0.62 + 0.11 * r)
            step = max(3.6, 3.0 + 0.18 * r)

        # Base embedded slightly inside dorsal surface so spines weld solidly
        base = p + d_vec * np.float32(r * 0.84)
        # Sweep direction: strongly outward along D and swept backward along -T!
        mid_dir = d_vec * np.float32(0.84) - t * np.float32(0.54)
        mid_dir /= np.maximum(np.linalg.norm(mid_dir), np.float32(1e-6))
        tip_dir = d_vec * np.float32(0.56) - t * np.float32(0.83)
        tip_dir /= np.maximum(np.linalg.norm(tip_dir), np.float32(1e-6))

        p0 = tuple(float(c) for c in base)
        p1 = tuple(float(c) for c in (base + mid_dir * np.float32(sp_len * 0.54)))
        p2 = tuple(float(c) for c in (base + mid_dir * np.float32(sp_len * 0.54) + tip_dir * np.float32(sp_len * 0.52)))
        _add_dark_spine(
            canvas, p0, p1, p2,
            r0, r0 * 0.60, max(0.42, r0 * 0.25),
            part=PART_DORSAL_SPINES, seed=700 + sp_idx,
        )

        # Paired staggered keeled flank/sub-dorsal spurs on the heavy coils & reared back
        # (creates the rich bristling jagged silhouette of the reference serpents from every angle!)
        if r >= 6.5 and (sp_idx % 2 == 0):
            flank_len = sp_len * 0.64
            flank_r0 = r0 * 0.74
            for side in (-1.0, 1.0):
                fd = d_vec * np.float32(0.68) + l * np.float32(side * 0.73)
                fd /= np.maximum(np.linalg.norm(fd), np.float32(1e-6))
                f_base = p + fd * np.float32(r * 0.86)
                f_mid = fd * np.float32(0.75) - t * np.float32(0.66)
                f_mid /= np.maximum(np.linalg.norm(f_mid), np.float32(1e-6))
                fp0 = tuple(float(c) for c in f_base)
                fp1 = tuple(float(c) for c in (f_base + f_mid * np.float32(flank_len * 0.55)))
                fp2 = tuple(float(c) for c in (f_base + f_mid * np.float32(flank_len * 0.55) - t * np.float32(flank_len * 0.50) + fd * np.float32(flank_len * 0.25)))
                # Keep ground coil spurs safely above Z=2.0
                if fp0[2] >= 2.5 and fp2[2] >= 1.5:
                    _add_dark_spine(
                        canvas, fp0, fp1, fp2,
                        flank_r0, flank_r0 * 0.58, 0.42,
                        part=PART_DORSAL_SPINES, seed=900 + sp_idx * 3 + int(side > 0),
                    )

        s_cur += step
        sp_idx += 1


# -----------------------------------------------------------------------------
# Public Model Builder Export
# -----------------------------------------------------------------------------

def build_giant_serpent() -> VoxelCanvas:
    """Build the ultra-detailed 4x-voxel Giant Serpent (~140v = ~1.68u tall, grounded at Z = 0)."""
    canvas = VoxelCanvas(nx=_CANVAS_SHAPE[0], ny=_CANVAS_SHAPE[1], nz=_CANVAS_SHAPE[2])
    cl = _sample_serpent_centerline(samples_per_seg=5)

    # 1. Heavy double-coiled body, sinuous tail tip & reared S-curve neck
    _build_serpent_body(canvas, cl)
    # 2. Flared cupped cobra hood wings along upper reared neck
    _build_cobra_hood(canvas, cl)
    # 3. Menacing triangular viper head, crimson jaws, ivory fangs, glowing eyes & forked tongue
    _build_viper_head_and_jaw(canvas)
    # 4. Prominent swept-back dark dorsal spines, brow/crown horns & hood-edge spikes
    _build_all_serpent_spines(canvas, cl)

    # 5. Crisp dark-medieval tactile AO, crevice depth & sunlit ridge lift (preserves MAT_EYE fangs/eyes)
    bake_undead_tactile_shading(
        canvas,
        ao_radius=5,
        pocket_strength=0.28,
        underside_strength=0.14,
        top_lift=0.09,
        crevice_tint=(0.82, 0.90, 1.02),
    )
    return canvas


# -----------------------------------------------------------------------------
# True Uncoiled Elongated Sinusoidal Slither Builder (for `run` animation)
# -----------------------------------------------------------------------------

_SLITHER_CANVAS_SHAPE = (128, 224, 80)
_SLITHER_BODY_LEN = 252.0
_SLITHER_HEAD_Y0 = -52.0
_SLITHER_HEAD_Z0 = 50.0


def _slither_radius(s: float) -> float:
    """Smooth giant-viper body girth profile by arc length `s` from head base (0) to tail tip (252v)."""
    knots = (
        (  0.0,  8.8),
        ( 22.0, 10.6),
        ( 46.0, 12.4),
        ( 86.0, 13.5),
        (135.0, 13.0),
        (172.0, 11.4),
        (206.0,  8.2),
        (234.0,  4.4),
        (252.0,  1.8),
    )
    if s <= knots[0][0]:
        return knots[0][1]
    if s >= knots[-1][0]:
        return knots[-1][1]
    for i in range(len(knots) - 1):
        s0, r0 = knots[i]
        s1, r1 = knots[i + 1]
        if s0 <= s <= s1:
            t = _smoothstep_scalar(s0, s1, s)
            return r0 + (r1 - r0) * t
    return knots[-1][1]


def _slither_hood_half_width(s: float) -> float:
    """Flared cobra hood half-width along raised slithering neck (physical arc length `s` in [1.5, 39.0])."""
    if s <= 1.5 or s >= 39.0:
        return 0.0
    u = max(0.0, min(1.0, (39.0 - s) / 37.5))
    bell = math.sin(math.pi * (u ** 0.78)) ** 0.84
    return 20.5 * bell


def _sample_slither_centerline(phase: float, n_samples: int = 136) -> dict[str, np.ndarray]:
    """Build an inextensible, elongated ground-hugging serpenoid S-wave centerline from tail (0) to head (N-1).

    Uses a true biological serpenoid heading curve `psi(w) = psi_max(w) * cos(freq * w - phase)` with
    ~1.72 full S-waves along `_SLITHER_BODY_LEN = 252v`, propagating rearward from neck (w=0) toward
    tail (w=1) as `phase` increases in [0, 2*pi). Guarantees exact constant arc length `s_head` across
    all 8 frames so scales, diamond markings, and dorsal spines deform with zero swimming or stretching.
    """
    n = int(n_samples)
    ds = _SLITHER_BODY_LEN / float(n - 1)
    freq = 3.45 * math.pi  # ~1.725 full S-waves -> 3 dramatic alternating S-bends!

    xs = np.empty(n, dtype=np.float32)
    ys = np.empty(n, dtype=np.float32)
    zs = np.empty(n, dtype=np.float32)
    rads = np.empty(n, dtype=np.float32)
    ws = np.empty(n, dtype=np.float32)
    s_head = np.empty(n, dtype=np.float32)
    parts = np.empty(n, dtype=np.uint8)

    neck_bob = 1.0 * math.cos(2.0 * phase)
    z_head_base = _SLITHER_HEAD_Z0 + neck_bob

    # 1. Precompute radius, vertical Z profile, and semantic part IDs by invariant arc length `s`
    for i in range(n):
        w = i / float(n - 1)
        s = w * _SLITHER_BODY_LEN
        ws[i] = w
        s_head[i] = s
        r = _slither_radius(s)
        rads[i] = r

        # Ground-hugging belly flat on Z = 0 for s >= 48v; sleek raised hooded neck for s < 48v
        z_ground = max(1.6, r - 1.5) + 2.6 * _smoothstep_scalar(_SLITHER_BODY_LEN - 14.0, _SLITHER_BODY_LEN, s)
        t_up = 1.0 - _smoothstep_scalar(0.0, 48.0, s)
        zs[i] = z_ground * (1.0 - t_up) + z_head_base * t_up + 5.0 * math.sin(math.pi * t_up)

        if s >= 198.0:
            parts[i] = PART_TAIL_TIP
        elif s >= 120.0:
            parts[i] = PART_LOWER_COIL
        elif s >= 54.0:
            parts[i] = PART_UPPER_COIL
        elif s >= 38.0:
            parts[i] = PART_NECK_LOWER
        else:
            parts[i] = PART_NECK_UPPER_HOOD

    # 2. Integrate true inextensible serpenoid XY trajectory (exact dx^2 + dy^2 + dz^2 = ds^2!)
    xs[0] = 0.0
    ys[0] = _SLITHER_HEAD_Y0
    for i in range(1, n):
        w_mid = (i - 0.5) / float(n - 1)
        s_mid = w_mid * _SLITHER_BODY_LEN
        dz = float(zs[i] - zs[i - 1])
        ds_xy = math.sqrt(max(0.15 * ds * ds, ds * ds - dz * dz))

        # Heading angle amplitude ramps from subtle neck weave (~0.24 rad) to bold ~1.34 rad (~77 deg)
        # S-bends across the long muscular torso & whipping tail!
        t_ramp = _smoothstep_scalar(0.0, 56.0, s_mid)
        t_tail_damp = _smoothstep_scalar(215.0, _SLITHER_BODY_LEN, s_mid)
        psi_max = 0.24 + 1.12 * t_ramp - 0.14 * t_tail_damp
        psi = psi_max * math.cos(freq * w_mid - phase)

        xs[i] = xs[i - 1] + ds_xy * math.sin(psi)
        ys[i] = ys[i - 1] + ds_xy * math.cos(psi)

    # Smoothly center lateral S-wave around X = 0 across all phases while preserving subtle head sway
    body_mask_c = s_head >= np.float32(36.0)
    x_center = float(xs[body_mask_c].mean())
    xs = xs - np.float32(x_center)

    # Smoothly keep longitudinal Y centered near [-92, +100] across phases (minimal drift < 1v)
    y_mid = 0.5 * (float(ys[0]) - 36.0 + float(ys[-1]))
    ys = ys - np.float32(y_mid - 4.0)

    # Reverse order so index 0 = tail tip, index N-1 = head base (tangent T points tail -> head)
    pos = np.stack([xs[::-1], ys[::-1], zs[::-1]], axis=1).astype(np.float32)
    rad = rads[::-1].copy()
    w_arr = ws[::-1].copy()
    s_from_head = s_head[::-1].copy()
    part = parts[::-1].copy()

    T = np.zeros_like(pos)
    T[1:-1] = pos[2:] - pos[:-2]
    T[0] = pos[1] - pos[0]
    T[-1] = pos[-1] - pos[-2]
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), np.float32(1e-6))

    V = np.zeros_like(pos)
    L = np.zeros_like(pos)
    for i in range(n):
        s = float(s_from_head[i])
        tx, ty, tz = float(T[i, 0]), float(T[i, 1]), float(T[i, 2])
        t_up = 1.0 - _smoothstep_scalar(0.0, 48.0, s)
        # Ventral faces straight down on ground, tilting forward-down along raised cobra chest
        vhx = 0.0
        vhy = -0.58 * math.sin(math.pi * t_up) - 0.16 * t_up
        vhz = -1.0
        dot_vt = vhx * tx + vhy * ty + vhz * tz
        vx, vy, vz = vhx - dot_vt * tx, vhy - dot_vt * ty, vhz - dot_vt * tz
        vln = math.sqrt(vx * vx + vy * vy + vz * vz) + 1e-6
        vx, vy, vz = vx / vln, vy / vln, vz / vln

        lx = ty * vz - tz * vy
        ly = tz * vx - tx * vz
        lz = tx * vy - ty * vx
        lln = math.sqrt(lx * lx + ly * ly + lz * lz) + 1e-6
        lx, ly, lz = lx / lln, ly / lln, lz / lln

        V[i] = (vx, vy, vz)
        L[i] = (lx, ly, lz)

    # Stabilized subtle head yaw following the approaching neck tangent
    tx_h, ty_h = float(T[-1, 0]), float(T[-1, 1])
    head_yaw = 0.30 * math.atan2(tx_h, max(0.15, -ty_h))

    return {
        "pos": pos,
        "rad": rad,
        "w": w_arr,
        "s_head": s_from_head,
        "part": part,
        "T": T,
        "V": V,
        "L": L,
        "head_base": (float(pos[-1, 0]), float(pos[-1, 1]), float(pos[-1, 2])),
        "head_yaw": float(head_yaw),
    }


def _add_local_spine(
    canvas: VoxelCanvas,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    p2: tuple[float, float, float],
    r0: float,
    r1: float,
    r2: float,
    part: int = PART_DORSAL_SPINES,
    pal: list[str] = SERPENT_SPINE_PAL,
    mat: int = MAT_HORN,
    seed: int = 701,
    rx_ratio: float = 0.72,
):
    """Add a sharp curved spine with spine-local noise (zero texture swimming across slither phases)."""
    max_r = max(r0, r1, r2) * max(1.0, rx_ratio) + 2.2
    pts = np.asarray([p0, p1, p2], dtype=np.float32)
    lo = pts.min(axis=0) - max_r
    hi = pts.max(axis=0) + max_r
    z_lo = max(0.0, float(lo[2]))
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], z_lo, hi[2], pad=1.0)
    if sl is None:
        return
    d = sd_curved_tuft(
        x, y, z,
        p0, p1, p2,
        r0 * rx_ratio, r0,
        r1 * rx_ratio, r1,
        r2 * rx_ratio, r2,
        tip_sharp=1.25,
        segments=7,
        bbox_pad=1.6,
    )
    mask = (d <= np.float32(0.0)) & (z >= np.float32(0.0))
    if not np.any(mask):
        return
    bx, by, bz = np.broadcast_arrays(x - np.float32(p0[0]), y - np.float32(p0[1]), z - np.float32(p0[2]))
    n = value_noise_3d(bx, by, bz, scale=(2.4, 2.4, 2.4), seed=seed)
    t = np.clip(n * np.float32(0.85) + bz * np.float32(0.025) + np.float32(0.10), np.float32(0.0), np.float32(1.0))
    canvas.fill_mask(sl, mask, color=palette_lookup(t, pal), mat=mat, part=part)


def _add_local_tapered_seg(
    canvas: VoxelCanvas,
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    ra: float,
    rb: float,
    pal: list[str],
    mat: int,
    part: int,
    seed: int = 11,
):
    """Fill a tapered capsule with segment-local noise (zero texture swimming across slither phases)."""
    r_max = max(ra, rb) + 1.8
    sl, x, y, z = canvas.bbox_slice(
        min(a[0], b[0]) - r_max, max(a[0], b[0]) + r_max,
        min(a[1], b[1]) - r_max, max(a[1], b[1]) + r_max,
        max(0.0, min(a[2], b[2]) - r_max), max(a[2], b[2]) + r_max,
    )
    if sl is None:
        return
    d = sd_tapered_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], ra, rb)
    mask = (d <= np.float32(0.0)) & (z >= np.float32(0.0))
    if not np.any(mask):
        return
    bx, by, bz = np.broadcast_arrays(x - np.float32(a[0]), y - np.float32(a[1]), z - np.float32(a[2]))
    n = value_noise_3d(bx, by, bz, scale=(2.6, 2.6, 2.6), seed=seed)
    canvas.fill_mask(sl, mask, color=palette_lookup(n, pal), mat=mat, part=part)


def _paint_slither_pattern(
    canvas: VoxelCanvas,
    sl,
    mask: np.ndarray,
    best_s: np.ndarray,
    best_vdot: np.ndarray,
    best_lat: np.ndarray,
    best_r: np.ndarray,
    ux: np.ndarray,
    uy: np.ndarray,
    uz: np.ndarray,
    part_id: int,
    seed: int = 101,
) -> None:
    """Paint tube-local skin-locked viper diamond bands & ribbed cream ventral belly scutes."""
    if not np.any(mask):
        return

    # All noise is driven strictly by tube-local (s, cos(theta)*10, sin(theta)*10) -> ZERO swimming!
    n_coarse = value_noise_3d(ux, uy, uz, scale=(4.6, 4.6, 4.6), seed=seed)
    n_fine = value_noise_3d(ux, uy, uz, scale=(2.0, 2.0, 2.0), seed=seed + 53)
    n_scale = value_noise_3d(ux, uy, uz, scale=(2.7, 2.7, 2.7), seed=seed + 113)

    # 1. Warm cream-tan horizontally-ribbed ventral belly scutes
    belly_mask = mask & (best_vdot >= np.float32(0.42)) & (best_lat <= np.float32(0.76))
    scute_pitch = np.clip(np.float32(2.4) + best_r * np.float32(0.14), np.float32(2.6), np.float32(4.4))
    plate_phase = np.mod(best_s + np.float32(1.35) * (best_lat ** 2), scute_pitch)
    groove = belly_mask & (plate_phase < np.float32(0.95))
    plate_hi = belly_mask & (~groove) & (plate_phase > (scute_pitch - np.float32(1.1)))
    plate_mid = belly_mask & (~groove) & (~plate_hi)

    # 2. Dorsal & lateral mottled viper diamond / chevron saddles
    dorsal_mask = mask & (~belly_mask)
    band_len = np.clip(np.float32(7.0) + best_r * np.float32(0.72), np.float32(8.0), np.float32(17.0))
    diamond_phase = (
        (best_s / band_len) * np.float32(2.0 * math.pi)
        + best_lat * np.float32(1.65)
        + (n_coarse - np.float32(0.5)) * np.float32(1.40)
    )
    saddle_wave = np.sin(diamond_phase)
    flank_spot_wave = np.cos(
        (best_s / (band_len * np.float32(0.52))) * np.float32(2.0 * math.pi)
        + (n_coarse - np.float32(0.5)) * np.float32(1.15)
    )
    dark_score = (
        saddle_wave
        - np.float32(0.32) * best_vdot
        + np.float32(0.28) * np.where(best_lat > np.float32(0.52), flank_spot_wave, np.float32(0.0))
        + (n_fine - np.float32(0.5)) * np.float32(0.52)
    )
    crest_stripe = dorsal_mask & (best_vdot < np.float32(-0.62)) & (best_lat < np.float32(0.30))
    dark_mask = (dorsal_mask & (dark_score > np.float32(0.08))) | crest_stripe
    ochre_mask = dorsal_mask & (~dark_mask)

    if np.any(ochre_mask):
        t_och = np.clip(
            n_scale * np.float32(0.62) + n_fine * np.float32(0.38)
            + np.float32(0.14) * (np.float32(0.15) - dark_score),
            np.float32(0.0), np.float32(1.0),
        )
        canvas.fill_mask(sl, ochre_mask, color=palette_lookup(t_och, SERPENT_OCHRE_SCALE_PAL), mat=MAT_SCALE, part=part_id)

    if np.any(dark_mask):
        t_dk = np.clip(n_scale * np.float32(0.58) + n_fine * np.float32(0.42), np.float32(0.0), np.float32(1.0))
        canvas.fill_mask(sl, dark_mask, color=palette_lookup(t_dk, SERPENT_DARK_SCALE_PAL), mat=MAT_SCALE, part=part_id)

    if np.any(plate_mid):
        t_bm = np.clip(n_scale * np.float32(0.55) + n_fine * np.float32(0.45), np.float32(0.0), np.float32(1.0))
        canvas.fill_mask(sl, plate_mid, color=palette_lookup(t_bm, SERPENT_BELLY_PAL[1:4]), mat=MAT_SCALE, part=part_id)
    if np.any(plate_hi):
        t_bh = np.clip(np.float32(0.45) + n_fine * np.float32(0.55), np.float32(0.0), np.float32(1.0))
        canvas.fill_mask(sl, plate_hi, color=palette_lookup(t_bh, SERPENT_BELLY_PAL[2:]), mat=MAT_SCALE, part=part_id)
    if np.any(groove):
        canvas.fill_mask(sl, groove, color=hex_to_lin(SERPENT_BELLY_PAL[0]), mat=MAT_SCALE, part=part_id)


def _build_slither_body(canvas: VoxelCanvas, cl: dict[str, np.ndarray]) -> None:
    """Sculpt ground-hugging sinusoidal slithering body with tube-local skin-locked scales & relief."""
    pos = cl["pos"]
    rad = cl["rad"]
    s_arr = cl["s_head"]
    V_arr = cl["V"]
    L_arr = cl["L"]
    part_arr = cl["part"]

    n_segs = len(pos) - 1
    chunk_sz = 10
    for start in range(0, n_segs, chunk_sz):
        end = min(n_segs, start + chunk_sz)
        sub_p = pos[start : end + 1]
        sub_r = rad[start : end + 1]
        sub_s = s_arr[start : end + 1]
        sub_v = V_arr[start : end + 1]
        sub_l = L_arr[start : end + 1]
        sub_part = part_arr[start : end + 1]

        rmax = float(sub_r.max()) + 2.8
        lo = sub_p.min(axis=0) - rmax
        hi = sub_p.max(axis=0) + rmax
        z_lo = max(0.0, float(lo[2]))
        sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], z_lo, hi[2], pad=1.0)
        if sl is None:
            continue

        shape = (x.shape[0], y.shape[1], z.shape[2])
        d_body = np.full(shape, np.float32(1e4), dtype=np.float32)
        for i in range(len(sub_p) - 1):
            a = sub_p[i]
            b = sub_p[i + 1]
            d_seg = sd_tapered_capsule(
                x, y, z,
                float(a[0]), float(a[1]), float(a[2]),
                float(b[0]), float(b[1]), float(b[2]),
                float(sub_r[i]), float(sub_r[i + 1]),
            )
            d_body = np.minimum(d_body, d_seg)

        near = d_body <= np.float32(2.2)
        if not np.any(near):
            continue

        best_d2 = np.full(shape, np.float32(1e9), dtype=np.float32)
        best_s = np.zeros(shape, dtype=np.float32)
        best_vdot = np.zeros(shape, dtype=np.float32)
        best_ldot = np.zeros(shape, dtype=np.float32)
        best_r = np.full(shape, np.float32(10.0), dtype=np.float32)
        best_part = np.full(shape, sub_part[0], dtype=np.uint8)

        for i in range(len(sub_p)):
            px, py, pz = float(sub_p[i, 0]), float(sub_p[i, 1]), float(sub_p[i, 2])
            pr = float(sub_r[i])
            dx = x - np.float32(px)
            dy = y - np.float32(py)
            dz = z - np.float32(pz)
            d2 = dx * dx + dy * dy + dz * dz
            closer = near & (d2 < best_d2)
            if np.any(closer):
                vx, vy, vz = float(sub_v[i, 0]), float(sub_v[i, 1]), float(sub_v[i, 2])
                lx, ly, lz = float(sub_l[i, 0]), float(sub_l[i, 1]), float(sub_l[i, 2])
                inv_r = np.float32(1.0 / max(pr, 1.0))
                vdot = (dx * np.float32(vx) + dy * np.float32(vy) + dz * np.float32(vz)) * inv_r
                ldot = (dx * np.float32(lx) + dy * np.float32(ly) + dz * np.float32(lz)) * inv_r
                best_d2 = np.where(closer, d2, best_d2)
                best_s = np.where(closer, np.float32(sub_s[i]), best_s)
                best_vdot = np.where(closer, vdot, best_vdot)
                best_ldot = np.where(closer, ldot, best_ldot)
                best_r = np.where(closer, np.float32(pr), best_r)
                best_part = np.where(closer, sub_part[i], best_part)

        # Seamless periodic tube-local coordinates (s, cos(theta)*10, sin(theta)*10)
        best_lat = np.abs(best_ldot)
        theta = np.arctan2(best_ldot, best_vdot)
        ux = best_s
        uy = np.cos(theta) * np.float32(10.0)
        uz = np.sin(theta) * np.float32(10.0)

        # Tube-local keeled scale micro-relief + ventral belly shingle relief
        keel_wave = np.sin(best_s * np.float32(0.85) + best_lat * np.float32(4.2)) * np.cos(
            best_s * np.float32(0.42) - best_lat * np.float32(3.6)
        )
        keel_noise = value_noise_3d(ux, uy, uz, scale=(2.6, 2.6, 2.6), seed=223) - np.float32(0.5)
        is_dorsal = best_vdot < np.float32(0.36)
        keel_disp = np.where(is_dorsal, np.float32(0.72) * keel_wave + np.float32(0.85) * keel_noise, np.float32(0.0))

        scute_pitch = np.clip(np.float32(2.4) + best_r * np.float32(0.14), np.float32(2.6), np.float32(4.4))
        scute_saw = (np.mod(best_s, scute_pitch) / scute_pitch) - np.float32(0.5)
        belly_disp = np.where(~is_dorsal, np.float32(0.50) * scute_saw, np.float32(0.0))

        body_mask = ((d_body - keel_disp - belly_disp) <= np.float32(0.0)) & (z >= np.float32(0.0))
        if not np.any(body_mask):
            continue

        # Single consistent seed across chunks so skin pattern never shows chunk seams
        for pid in np.unique(best_part[body_mask]):
            pm = body_mask & (best_part == pid)
            _paint_slither_pattern(
                canvas, sl, pm,
                best_s, best_vdot, best_lat, best_r,
                ux, uy, uz,
                part_id=int(pid),
                seed=137,
            )


def _build_slither_hood(canvas: VoxelCanvas, cl: dict[str, np.ndarray]) -> None:
    """Build sleek flared cobra hood wings on the raised slithering neck (tube-local pattern)."""
    pos = cl["pos"]
    s_arr = cl["s_head"]
    V_arr = cl["V"]
    L_arr = cl["L"]

    hood_idx = [i for i in range(len(pos)) if 1.5 <= float(s_arr[i]) <= 39.0]
    if len(hood_idx) < 4:
        return

    pts_h = pos[hood_idx]
    lo = pts_h.min(axis=0) - np.array([26.0, 14.0, 12.0], dtype=np.float32)
    hi = pts_h.max(axis=0) + np.array([26.0, 14.0, 12.0], dtype=np.float32)
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], max(0.0, float(lo[2])), hi[2], pad=1.0)
    if sl is None:
        return

    shape = (x.shape[0], y.shape[1], z.shape[2])
    d_hood = np.full(shape, np.float32(1e4), dtype=np.float32)
    best_d2 = np.full(shape, np.float32(1e9), dtype=np.float32)
    best_s = np.zeros(shape, dtype=np.float32)
    best_vdot = np.zeros(shape, dtype=np.float32)
    best_lat_frac = np.zeros(shape, dtype=np.float32)

    for k in range(len(hood_idx) - 1):
        i0, i1 = hood_idx[k], hood_idx[k + 1]
        p0, p1 = pos[i0], pos[i1]
        v0, v1 = V_arr[i0], V_arr[i1]
        l0, l1 = L_arr[i0], L_arr[i1]
        wh0 = _slither_hood_half_width(float(s_arr[i0]))
        wh1 = _slither_hood_half_width(float(s_arr[i1]))
        if wh0 < 3.5 and wh1 < 3.5:
            continue

        for side in (-1.0, 1.0):
            s32 = np.float32(side)
            in0 = p0 + l0 * (s32 * np.float32(wh0 * 0.48)) + v0 * np.float32(1.2)
            in1 = p1 + l1 * (s32 * np.float32(wh1 * 0.48)) + v1 * np.float32(1.2)
            out0 = p0 + l0 * (s32 * np.float32(wh0)) + v0 * np.float32(3.8)
            out1 = p1 + l1 * (s32 * np.float32(wh1)) + v1 * np.float32(3.8)

            d_rib = sd_tapered_capsule(
                x, y, z,
                float(in0[0]), float(in0[1]), float(in0[2]),
                float(out0[0]), float(out0[1]), float(out0[2]),
                5.6, 2.8,
            )
            d_rim = sd_tapered_capsule(
                x, y, z,
                float(out0[0]), float(out0[1]), float(out0[2]),
                float(out1[0]), float(out1[1]), float(out1[2]),
                2.9, 2.9,
            )
            d_mid = sd_tapered_capsule(
                x, y, z,
                float(in0[0]), float(in0[1]), float(in0[2]),
                float(in1[0]), float(in1[1]), float(in1[2]),
                5.8, 5.6,
            )
            d_hood = np.minimum(d_hood, np.minimum(d_rib, np.minimum(d_rim, d_mid)))

    near = d_hood <= np.float32(2.0)
    if not np.any(near):
        return

    for idx in hood_idx:
        px, py, pz = float(pos[idx, 0]), float(pos[idx, 1]), float(pos[idx, 2])
        wh = max(9.0, _slither_hood_half_width(float(s_arr[idx])))
        vx, vy, vz = float(V_arr[idx, 0]), float(V_arr[idx, 1]), float(V_arr[idx, 2])
        lx, ly, lz = float(L_arr[idx, 0]), float(L_arr[idx, 1]), float(L_arr[idx, 2])
        dx = x - np.float32(px)
        dy = y - np.float32(py)
        dz = z - np.float32(pz)
        lat_abs = np.abs(dx * np.float32(lx) + dy * np.float32(ly) + dz * np.float32(lz))
        v_proj = dx * np.float32(vx) + dy * np.float32(vy) + dz * np.float32(vz)
        d2 = dx * dx + dy * dy + dz * dz - np.float32(0.80) * lat_abs * lat_abs
        closer = near & (d2 < best_d2)
        if np.any(closer):
            best_d2 = np.where(closer, d2, best_d2)
            best_s = np.where(closer, np.float32(s_arr[idx]), best_s)
            best_vdot = np.where(closer, v_proj * np.float32(1.0 / 6.0), best_vdot)
            best_lat_frac = np.where(closer, lat_abs * np.float32(1.0 / wh), best_lat_frac)

    # Tube-local hood noise -> zero swimming across frames!
    hx = best_s
    hy = best_lat_frac * np.float32(14.0)
    hz = best_vdot * np.float32(6.0)
    n_k = value_noise_3d(hx, hy, hz, scale=(2.6, 2.6, 2.6), seed=317) - np.float32(0.5)
    d_hood = d_hood - np.where(best_vdot < np.float32(0.25), np.float32(0.80) * n_k, np.float32(0.25) * n_k)
    hood_mask = (d_hood <= np.float32(0.0)) & (z >= np.float32(0.0))
    existing_belly = canvas.occ[sl] & (best_lat_frac < np.float32(0.38)) & (best_vdot > np.float32(0.25))
    hood_mask = hood_mask & (~existing_belly)
    if not np.any(hood_mask):
        return

    n_pat = value_noise_3d(hx, hy, hz, scale=(3.4, 3.4, 3.0), seed=331)
    n_fine = value_noise_3d(hx, hy, hz, scale=(1.8, 1.8, 1.8), seed=347)

    front_face = hood_mask & (best_vdot >= np.float32(0.05))
    back_face = hood_mask & (~front_face)

    front_rim = front_face & (best_lat_frac > np.float32(0.76))
    front_spots = (
        front_face
        & (~front_rim)
        & (best_lat_frac > np.float32(0.40))
        & (np.sin(best_s * np.float32(0.46) + (n_pat - np.float32(0.5)) * np.float32(1.1)) > np.float32(0.22))
    )
    front_dark = front_rim | front_spots
    front_ochre = front_face & (~front_dark)

    back_wave = np.sin(best_s * np.float32(0.42) + best_lat_frac * np.float32(2.6) + (n_pat - np.float32(0.5)) * np.float32(1.2))
    back_dark = back_face & ((back_wave > np.float32(-0.08)) | (best_lat_frac > np.float32(0.78)))
    back_ochre = back_face & (~back_dark)

    all_dark = front_dark | back_dark
    all_ochre = front_ochre | back_ochre

    if np.any(all_ochre):
        t_o = np.clip(n_pat * np.float32(0.6) + n_fine * np.float32(0.4), np.float32(0.0), np.float32(1.0))
        canvas.fill_mask(sl, all_ochre, color=palette_lookup(t_o, SERPENT_OCHRE_SCALE_PAL), mat=MAT_SCALE, part=PART_NECK_UPPER_HOOD)
    if np.any(all_dark):
        t_d = np.clip(n_pat * np.float32(0.55) + n_fine * np.float32(0.45), np.float32(0.0), np.float32(1.0))
        canvas.fill_mask(sl, all_dark, color=palette_lookup(t_d, SERPENT_DARK_SCALE_PAL), mat=MAT_SCALE, part=PART_NECK_UPPER_HOOD)


def _build_slither_head_and_jaw(
    canvas: VoxelCanvas,
    head_base: tuple[float, float, float],
    head_yaw: float,
    phase: float,
) -> None:
    """Build exact coiled-matching viper head, crimson jaws, fangs, eyes, tongue & crown horns in head-local coords."""
    hx, hy, hz = head_base
    cy_yaw = math.cos(head_yaw)
    sy_yaw = math.sin(head_yaw)
    cy32 = np.float32(cy_yaw)
    sy32 = np.float32(sy_yaw)

    # Canonical head-base reference in `_build_viper_head_and_jaw` is (0.0, -14.0, 125.0)
    def h2w(cx: float, cy: float, cz: float) -> tuple[float, float, float]:
        rx = cx
        ry = cy + 14.0
        rz = cz - 125.0
        return (
            hx + rx * cy_yaw - ry * sy_yaw,
            hy + rx * sy_yaw + ry * cy_yaw,
            hz + rz,
        )

    # --- A. Upper Triangular Viper Skull (PART_HEAD = 5) ---
    sl, x, y, z = canvas.bbox_slice(
        hx - 24.0, hx + 24.0,
        hy - 36.0, hy + 12.0,
        max(0.0, hz - 20.0), hz + 16.0,
        pad=1.0,
    )
    if sl is not None:
        dx = x - np.float32(hx)
        dy = y - np.float32(hy)
        dz = z - np.float32(hz)
        # Map world coords -> exact canonical head-local (lx, ly, lz) (zero noise swimming!)
        lx = dx * cy32 + dy * sy32
        ly = -dx * sy32 + dy * cy32 - np.float32(14.0)
        lz = dz + np.float32(125.0)

        d_cran = sd_ellipsoid(lx, ly, lz, 0.0, -21.0, 126.4, 9.6, 11.8, 6.2)
        d_cheek_l = sd_rotated_ellipsoid(lx, ly, lz,  8.6, -18.0, 124.4, 6.8, 9.0, 5.4, rot=(0.0, 0.0, -22.0))
        d_cheek_r = sd_rotated_ellipsoid(lx, ly, lz, -8.6, -18.0, 124.4, 6.8, 9.0, 5.4, rot=(0.0, 0.0,  22.0))
        d_skull = smin(d_cran, np.minimum(d_cheek_l, d_cheek_r), k=2.8)

        d_snout = sd_tapered_capsule(lx, ly, lz, 0.0, -22.5, 125.2, 0.0, -40.5, 123.6, 8.2, 4.9)
        d_nose = sd_ellipsoid(lx, ly, lz, 0.0, -41.5, 123.4, 5.6, 4.4, 3.6)
        d_skull = smin(d_skull, smin(d_snout, d_nose, k=1.8), k=2.4)

        d_brow_l = sd_tapered_capsule(lx, ly, lz,  4.4, -37.2, 126.8,  10.8, -22.5, 130.6, 2.2, 3.0)
        d_brow_r = sd_tapered_capsule(lx, ly, lz, -4.4, -37.2, 126.8, -10.8, -22.5, 130.6, 2.2, 3.0)
        d_skull = smin(d_skull, np.minimum(d_brow_l, d_brow_r), k=1.4)

        d_lip_l = sd_tapered_capsule(lx, ly, lz,  8.2, -21.0, 120.8,  4.8, -40.5, 120.8, 2.1, 1.8)
        d_lip_r = sd_tapered_capsule(lx, ly, lz, -8.2, -21.0, 120.8, -4.8, -40.5, 120.8, 2.1, 1.8)
        d_skull = smin(d_skull, np.minimum(d_lip_l, d_lip_r), k=1.0)

        blx, bly, blz = np.broadcast_arrays(lx, ly, lz)
        n_h = value_noise_3d(blx, bly, blz, scale=(2.4, 2.4, 2.4), seed=401) - np.float32(0.5)
        d_skull = d_skull - np.where(blz > np.float32(122.0), np.float32(0.75) * n_h, np.float32(0.0))

        d_palate_cut = sd_ellipsoid(lx, ly, lz, 0.0, -32.0, 116.8, 6.2, 13.5, 5.2)
        d_throat_cut = sd_ellipsoid(lx, ly, lz, 0.0, -22.5, 117.2, 6.8, 7.5, 5.0)
        d_mouth_void = np.minimum(d_palate_cut, d_throat_cut)
        d_skull = smax(d_skull, -d_mouth_void, k=0.7)
        d_skull = smax(d_skull, np.float32(119.2) - lz - np.float32(0.08) * np.maximum(np.float32(0.0), ly + np.float32(20.0)), k=0.6)

        d_sock_l = sd_ellipsoid(lx, ly, lz,  8.8, -28.8, 125.6, 2.3, 2.9, 2.2)
        d_sock_r = sd_ellipsoid(lx, ly, lz, -8.8, -28.8, 125.6, 2.3, 2.9, 2.2)
        d_nost_l = sd_sphere(lx, ly, lz,  3.8, -41.6, 124.2, 1.15)
        d_nost_r = sd_sphere(lx, ly, lz, -3.8, -41.6, 124.2, 1.15)
        d_pit_l = sd_sphere(lx, ly, lz,  5.5, -36.5, 123.2, 1.05)
        d_pit_r = sd_sphere(lx, ly, lz, -5.5, -36.5, 123.2, 1.05)
        d_skull = smax(d_skull, -np.minimum(d_sock_l, d_sock_r), k=0.4)
        d_skull = smax(d_skull, -np.minimum(d_nost_l, d_nost_r), k=0.25)
        d_skull = smax(d_skull, -np.minimum(d_pit_l, d_pit_r), k=0.25)

        skull_mask = d_skull <= np.float32(0.0)
        mottled_fill(
            canvas, sl, lx, ly, lz, skull_mask,
            SERPENT_DARK_SCALE_PAL, mat=MAT_SCALE, part=PART_HEAD,
            scale=(2.6, 2.6, 2.4), seed=409, z_grad=0.008, z_ref=125.0,
        )

        n_face = value_noise_3d(blx, bly, blz, scale=(3.4, 3.6, 3.0), seed=419)
        ochre_face = (
            skull_mask
            & (blz < np.float32(127.6))
            & (
                ((np.abs(blx) > np.float32(4.2)) & (bly < np.float32(-14.0)) & (n_face > np.float32(0.40)))
                | ((bly < np.float32(-33.5)) & (blz < np.float32(125.2)) & (n_face > np.float32(0.36)))
            )
        )
        mottled_fill(
            canvas, sl, lx, ly, lz, ochre_face,
            SERPENT_OCHRE_SCALE_PAL, mat=MAT_SCALE, part=PART_HEAD,
            scale=(2.4, 2.4, 2.4), seed=421,
        )

        palate_shell = skull_mask & (d_mouth_void <= np.float32(2.3)) & (blz < np.float32(122.4))
        mottled_fill(
            canvas, sl, lx, ly, lz, palate_shell,
            SERPENT_MOUTH_PAL[1:], mat=MAT_FLESH, part=PART_HEAD,
            scale=(2.6, 2.6, 2.6), seed=433,
        )
        deep_throat = palate_shell & (bly > np.float32(-26.5)) & (np.abs(blx) < np.float32(5.2))
        canvas.paint_mask(sl, deep_throat, color=hex_to_lin(SERPENT_MOUTH_PAL[0]), mat=MAT_FLESH, part=PART_HEAD)

        eye_col = hex_to_lin(SERPENT_EYE_HEX)
        eye_hi = hex_to_lin("#ffe67a")
        slit_col = hex_to_lin("#120a05")
        for side in (-1.0, 1.0):
            ex, ey, ez = side * 8.6, -28.9, 125.6
            d_eye = sd_ellipsoid(lx, ly, lz, ex, ey, ez, 2.15, 2.55, 1.95)
            eye_m = d_eye <= np.float32(0.0)
            canvas.fill_mask(sl, eye_m, color=eye_col, mat=MAT_EYE, part=PART_HEAD)
            hi_m = eye_m & (blz > np.float32(ez + 0.65)) & (bly < np.float32(ey + 0.4))
            canvas.paint_mask(sl, hi_m, color=eye_hi, mat=MAT_EYE, part=PART_HEAD)
            slit_m = (
                eye_m
                & (np.abs(bly - np.float32(ey - 0.55)) <= np.float32(0.62))
                & (np.abs(blx - np.float32(ex + side * 0.85)) <= np.float32(1.45))
            )
            canvas.paint_mask(sl, slit_m, color=slit_col, mat=MAT_EYE, part=PART_HEAD)

    # Twin curved ivory venom fangs + secondary teeth + upper commissures
    for side in (-1.0, 1.0):
        _add_local_spine(
            canvas,
            h2w(side * 4.6, -38.6, 120.4),
            h2w(side * 4.5, -39.4, 114.6),
            h2w(side * 4.3, -36.8, 108.6),
            1.75, 1.15, 0.50,
            part=PART_HEAD, pal=SERPENT_FANG_PAL, mat=_MAT_FANG,
            seed=451 + int(side > 0), rx_ratio=0.90,
        )
        _add_local_tapered_seg(
            canvas,
            h2w(side * 5.9, -31.8, 119.6),
            h2w(side * 5.6, -30.8, 115.6),
            1.05, 0.45,
            SERPENT_FANG_PAL, mat=_MAT_FANG, part=PART_HEAD, seed=461,
        )
        _add_local_tapered_seg(
            canvas,
            h2w(side * 6.6, -26.2, 119.4),
            h2w(side * 6.3, -25.4, 116.2),
            0.95, 0.42,
            SERPENT_FANG_PAL, mat=_MAT_FANG, part=PART_HEAD, seed=463,
        )
        _add_local_tapered_seg(
            canvas,
            h2w(side * 7.4, -20.5, 120.2),
            h2w(side * 7.2, -22.2, 116.2),
            2.1, 1.9,
            SERPENT_MOUTH_PAL[:3], mat=MAT_FLESH, part=PART_HEAD, seed=470 + int(side > 0),
        )

    # --- B. Hinged Open Lower Jaw (PART_LOWER_JAW = 6) ---
    sl_j, xj, yj, zj = canvas.bbox_slice(
        hx - 18.0, hx + 18.0,
        hy - 42.0, hy + 4.0,
        max(0.0, hz - 38.0), hz - 1.0,
        pad=1.0,
    )
    if sl_j is not None:
        dxj = xj - np.float32(hx)
        dyj = yj - np.float32(hy)
        dzj = zj - np.float32(hz)
        lxj = dxj * cy32 + dyj * sy32
        lyj = -dxj * sy32 + dyj * cy32 - np.float32(14.0)
        lzj = dzj + np.float32(125.0)

        d_ram_l = sd_tapered_capsule(lxj, lyj, lzj,  7.4, -17.8, 117.0,  3.2, -38.8, 103.2, 3.2, 2.3)
        d_ram_r = sd_tapered_capsule(lxj, lyj, lzj, -7.4, -17.8, 117.0, -3.2, -38.8, 103.2, 3.2, 2.3)
        d_chin = sd_ellipsoid(lxj, lyj, lzj, 0.0, -39.4, 103.0, 4.6, 3.6, 2.4)
        d_floor = sd_tapered_capsule(lxj, lyj, lzj, 0.0, -18.5, 114.8, 0.0, -37.2, 102.6, 5.8, 3.6)
        d_jaw = smin(smin(np.minimum(d_ram_l, d_ram_r), d_chin, k=1.4), d_floor, k=1.8)

        d_bed_cut = sd_tapered_capsule(lxj, lyj, lzj, 0.0, -21.0, 117.0, 0.0, -36.0, 106.4, 4.8, 2.6)
        d_jaw = smax(d_jaw, -d_bed_cut, k=0.6)

        jaw_mask = d_jaw <= np.float32(0.0)
        blxj, blyj, blzj = np.broadcast_arrays(lxj, lyj, lzj)
        mottled_fill(
            canvas, sl_j, lxj, lyj, lzj, jaw_mask,
            SERPENT_DARK_SCALE_PAL, mat=MAT_SCALE, part=PART_LOWER_JAW,
            scale=(2.6, 2.6, 2.4), seed=501,
        )
        jaw_mid_z = np.float32(117.0) + (blyj + np.float32(17.8)) * np.float32(0.65)
        under_chin = jaw_mask & (blzj < (jaw_mid_z - np.float32(1.4))) & (np.abs(blxj) < np.float32(5.4))
        mottled_fill(
            canvas, sl_j, lxj, lyj, lzj, under_chin,
            SERPENT_BELLY_PAL[1:], mat=MAT_SCALE, part=PART_LOWER_JAW,
            scale=(3.0, 3.0, 2.4), seed=507,
        )
        inner_mouth = jaw_mask & (blzj > (jaw_mid_z - np.float32(0.4))) & (d_bed_cut <= np.float32(2.4))
        mottled_fill(
            canvas, sl_j, lxj, lyj, lzj, inner_mouth,
            SERPENT_MOUTH_PAL, mat=MAT_FLESH, part=PART_LOWER_JAW,
            scale=(2.4, 2.4, 2.4), seed=515,
        )

    for side in (-1.0, 1.0):
        _add_local_tapered_seg(
            canvas,
            h2w(side * 7.2, -22.2, 116.2),
            h2w(side * 6.8, -24.5, 112.0),
            1.9, 1.7,
            SERPENT_MOUTH_PAL[:3], mat=MAT_FLESH, part=PART_LOWER_JAW, seed=520 + int(side > 0),
        )
    lower_teeth = [
        (5.5, -27.2, 110.8, 113.8),
        (4.5, -32.4, 107.6, 110.6),
        (3.3, -36.8, 105.0, 108.0),
    ]
    for side in (-1.0, 1.0):
        for idx, (tx, ty, tz0, tz1) in enumerate(lower_teeth):
            _add_local_tapered_seg(
                canvas,
                h2w(side * tx, ty, tz0),
                h2w(side * tx * 0.94, ty + 0.6, tz1),
                0.88, 0.38,
                SERPENT_FANG_PAL, mat=_MAT_FANG, part=PART_LOWER_JAW,
                seed=530 + idx * 3 + int(side > 0),
            )

    # Long dark forked tongue with subtle live slither flick
    flick_x = 1.4 * math.sin(2.0 * phase)
    flick_z = 1.1 * math.cos(2.0 * phase)
    tongue_pts = [
        (0.0,            -25.0, 112.4,                1.45),
        (0.0,            -33.5, 107.4,                1.25),
        (0.35 * flick_x, -41.5, 104.2 + 0.3 * flick_z, 1.10),
        (0.70 * flick_x, -46.8, 100.0 + 0.7 * flick_z, 0.98),
        (flick_x,        -49.6,  96.2 + flick_z,       0.90),
    ]
    for i in range(len(tongue_pts) - 1):
        p0, p1 = tongue_pts[i], tongue_pts[i + 1]
        _add_local_tapered_seg(
            canvas, h2w(*p0[:3]), h2w(*p1[:3]), p0[3], p1[3],
            SERPENT_TONGUE_PAL, mat=MAT_FLESH, part=PART_LOWER_JAW, seed=550 + i,
        )
    fork_base = h2w(flick_x, -49.6, 96.2 + flick_z)
    for side in (-1.0, 1.0):
        _add_local_tapered_seg(
            canvas,
            fork_base,
            h2w(flick_x + side * 2.9, -53.6, 91.2 + flick_z),
            0.85, 0.45,
            SERPENT_TONGUE_PAL, mat=MAT_FLESH, part=PART_LOWER_JAW, seed=560 + int(side > 0),
        )

    # --- C. Head Brow Horns, Crown Crest Spines & Cheek Spurs (PART_DORSAL_SPINES = 8) ---
    for side in (-1.0, 1.0):
        _add_local_spine(
            canvas,
            h2w(side * 7.6, -26.0, 129.2),
            h2w(side * 11.4, -18.5, 134.8),
            h2w(side * 14.0, -10.5, 138.2),
            2.1, 1.3, 0.52,
            part=PART_DORSAL_SPINES, seed=601 + int(side > 0),
        )
        _add_local_spine(
            canvas,
            h2w(side * 6.2, -32.8, 127.6),
            h2w(side * 8.6, -28.6, 131.6),
            h2w(side * 10.0, -24.2, 134.0),
            1.5, 0.95, 0.45,
            part=PART_DORSAL_SPINES, seed=605 + int(side > 0),
        )
        _add_local_spine(
            canvas,
            h2w(side * 4.8, -16.2, 130.6),
            h2w(side * 6.5,  -8.5, 136.4),
            h2w(side * 7.4,  -1.0, 139.6),
            2.2, 1.35, 0.55,
            part=PART_DORSAL_SPINES, seed=610 + int(side > 0),
        )
        _add_local_spine(
            canvas,
            h2w(side * 12.2, -16.5, 124.2),
            h2w(side * 15.8, -12.0, 126.2),
            h2w(side * 18.6,  -7.5, 127.5),
            1.9, 1.15, 0.48,
            part=PART_DORSAL_SPINES, seed=615 + int(side > 0),
        )
        _add_local_spine(
            canvas,
            h2w(side * 11.4, -19.5, 121.2),
            h2w(side * 14.6, -15.8, 121.8),
            h2w(side * 16.8, -12.0, 122.4),
            1.55, 0.95, 0.45,
            part=PART_DORSAL_SPINES, seed=620 + int(side > 0),
        )

    crown_spikes = [
        ((0.0, -34.0, 127.6), (0.0, -30.8, 131.2), (0.0, -27.2, 133.2), 1.5, 0.95, 0.45),
        ((0.0, -27.5, 129.6), (0.0, -23.2, 134.5), (0.0, -18.2, 137.0), 1.9, 1.15, 0.50),
        ((0.0, -20.5, 130.8), (0.0, -15.2, 136.4), (0.0,  -9.5, 139.2), 2.1, 1.30, 0.52),
        ((0.0, -13.0, 130.6), (0.0,  -7.2, 136.0), (0.0,  -1.5, 138.8), 2.1, 1.30, 0.52),
    ]
    for idx, (p0, p1, p2, r0, r1, r2) in enumerate(crown_spikes):
        _add_local_spine(canvas, h2w(*p0), h2w(*p1), h2w(*p2), r0, r1, r2, part=PART_DORSAL_SPINES, seed=630 + idx)


def _build_slither_spines(canvas: VoxelCanvas, cl: dict[str, np.ndarray]) -> None:
    """Place skin-locked swept-back dorsal ridge spines, hood-edge spikes & flank spurs at invariant s stations."""
    pos = cl["pos"]
    rad = cl["rad"]
    s_arr = cl["s_head"]  # monotonically decreasing from tail (_SLITHER_BODY_LEN) to head (0)
    T_arr = cl["T"]
    V_arr = cl["V"]
    L_arr = cl["L"]

    # 1. Hood outer-rim spikes at 6 fixed invariant arc-length stations per side
    hood_s_targets = (5.5, 11.2, 17.0, 23.0, 29.0, 34.8)
    for hi, st_s in enumerate(hood_s_targets):
        idx = int(np.argmin(np.abs(s_arr - np.float32(st_s))))
        p = pos[idx]
        v = V_arr[idx]
        t = T_arr[idx]
        l = L_arr[idx]
        wh = _slither_hood_half_width(float(s_arr[idx]))
        if wh < 4.0:
            continue
        sp_len = 5.2 + 2.2 * math.sin(math.pi * (hi + 0.5) / len(hood_s_targets))
        for side in (-1.0, 1.0):
            s32 = np.float32(side)
            base = p + l * (s32 * np.float32(wh - 0.6)) + v * np.float32(3.4)
            # Sweep outward along +-L, backward along -T, and slightly up along -V
            out_dir = l * (s32 * np.float32(0.76)) - t * np.float32(0.46) - v * np.float32(0.44)
            out_dir /= np.maximum(np.linalg.norm(out_dir), np.float32(1e-6))
            tip_dir = l * (s32 * np.float32(0.54)) - t * np.float32(0.74) - v * np.float32(0.40)
            tip_dir /= np.maximum(np.linalg.norm(tip_dir), np.float32(1e-6))
            p0 = tuple(float(c) for c in base)
            p1 = tuple(float(c) for c in (base + out_dir * np.float32(sp_len * 0.54)))
            p2 = tuple(float(c) for c in (base + out_dir * np.float32(sp_len * 0.54) + tip_dir * np.float32(sp_len * 0.50)))
            _add_local_spine(
                canvas, p0, p1, p2,
                1.70, 1.02, 0.45,
                part=PART_DORSAL_SPINES, seed=650 + hi * 4 + int(side > 0),
            )

    # 2. Continuous bristling central dorsal spine ridge + staggered flank spurs from nape to tail tip
    # Placed at fixed invariant arc-length stations `s_head` -> zero popping across frames!
    s_cur = 3.5
    sp_idx = 0
    while s_cur <= _SLITHER_BODY_LEN - 4.5:
        idx = int(np.argmin(np.abs(s_arr - np.float32(s_cur))))
        idx = max(1, min(len(pos) - 2, idx))
        p = pos[idx]
        r = float(rad[idx])
        s_val = float(s_arr[idx])
        t = T_arr[idx]
        v = V_arr[idx]
        l = L_arr[idx]
        d_vec = -v  # straight dorsal crest (upward on grounded body, up-back on raised neck!)

        if s_val < 46.0:
            sp_len = 8.4 + 2.0 * (1.0 - _smoothstep_scalar(6.0, 46.0, s_val))
            r0 = 2.25
            step = 4.4
        elif s_val < 195.0:
            sp_len = 6.4 + 0.18 * r
            r0 = 2.10
            step = 4.8
        else:
            sp_len = max(3.0, 2.2 + 0.44 * r)
            r0 = max(1.00, 0.62 + 0.12 * r)
            step = max(3.6, 3.0 + 0.18 * r)

        base = p + d_vec * np.float32(r * 0.84)
        mid_dir = d_vec * np.float32(0.82) - t * np.float32(0.57)
        mid_dir /= np.maximum(np.linalg.norm(mid_dir), np.float32(1e-6))
        tip_dir = d_vec * np.float32(0.52) - t * np.float32(0.85)
        tip_dir /= np.maximum(np.linalg.norm(tip_dir), np.float32(1e-6))

        p0 = tuple(float(c) for c in base)
        p1 = tuple(float(c) for c in (base + mid_dir * np.float32(sp_len * 0.54)))
        p2 = tuple(float(c) for c in (base + mid_dir * np.float32(sp_len * 0.54) + tip_dir * np.float32(sp_len * 0.52)))
        _add_local_spine(
            canvas, p0, p1, p2,
            r0, r0 * 0.60, max(0.42, r0 * 0.25),
            part=PART_DORSAL_SPINES, seed=700 + sp_idx,
        )

        # Paired staggered keeled flank spurs along muscular body & neck
        if r >= 6.0 and (sp_idx % 2 == 0):
            flank_len = sp_len * 0.64
            flank_r0 = r0 * 0.74
            for side in (-1.0, 1.0):
                fd = d_vec * np.float32(0.66) + l * np.float32(side * 0.75)
                fd /= np.maximum(np.linalg.norm(fd), np.float32(1e-6))
                f_base = p + fd * np.float32(r * 0.86)
                f_mid = fd * np.float32(0.74) - t * np.float32(0.67)
                f_mid /= np.maximum(np.linalg.norm(f_mid), np.float32(1e-6))
                fp0 = tuple(float(c) for c in f_base)
                fp1 = tuple(float(c) for c in (f_base + f_mid * np.float32(flank_len * 0.54)))
                fp2 = tuple(float(c) for c in (f_base + f_mid * np.float32(flank_len * 0.54) - t * np.float32(flank_len * 0.48) + fd * np.float32(flank_len * 0.26)))
                if fp0[2] >= 2.2 and fp2[2] >= 1.5:
                    _add_local_spine(
                        canvas, fp0, fp1, fp2,
                        flank_r0, flank_r0 * 0.58, 0.42,
                        part=PART_DORSAL_SPINES, seed=900 + sp_idx * 3 + int(side > 0),
                    )

        s_cur += step
        sp_idx += 1


def build_giant_serpent_slither(phase: float = 0.0) -> VoxelCanvas:
    """Build an uncoiled, ground-hugging sinusoidal S-curve slithering Giant Serpent at `phase` in [0, 2*pi).

    Uses invariant arc-length centerline propulsion (`sin(freq * w - phase)`) and strictly
    tube-local / head-local skin coordinates so scale diamond markings, belly scutes, and
    dorsal spines deform coherently with zero texture swimming or flickering across all 8 `run` frames.
    """
    canvas = VoxelCanvas(
        nx=_SLITHER_CANVAS_SHAPE[0],
        ny=_SLITHER_CANVAS_SHAPE[1],
        nz=_SLITHER_CANVAS_SHAPE[2],
    )
    cl = _sample_slither_centerline(float(phase), n_samples=136)

    # 1. Elongated ground-hugging S-wave body & tapering tail (skin-locked pattern)
    _build_slither_body(canvas, cl)
    # 2. Flared cupped cobra hood wings along raised forward-hunting neck
    _build_slither_hood(canvas, cl)
    # 3. Exact coiled-matching viper head, crimson jaws, ivory fangs, glowing eyes, forked tongue & crown horns
    _build_slither_head_and_jaw(canvas, cl["head_base"], cl["head_yaw"], float(phase))
    # 4. Persistent skin-locked spiky dorsal ridge, hood-edge spikes & flank spurs
    _build_slither_spines(canvas, cl)

    # 5. Identical tactile AO & sunlit ridge lift (preserves MAT_EYE fangs & glowing amber eyes)
    bake_undead_tactile_shading(
        canvas,
        ao_radius=5,
        pocket_strength=0.28,
        underside_strength=0.14,
        top_lift=0.09,
        crevice_tint=(0.82, 0.90, 1.02),
    )
    return canvas


# -----------------------------------------------------------------------------
# Articulated Armature Rig & Smooth Part-Aware Skinning
# -----------------------------------------------------------------------------

SERPENT_HIERARCHY: tuple[tuple[str, str | None, tuple[float, float, float]], ...] = (
    ("root",       None,         (0.0,   0.0,  0.10)),
    ("lower_coil", "root",       (0.0,   0.0,  0.12)),
    ("tail_tip",   "lower_coil", (0.14,  0.0,  0.00)),
    ("upper_coil", "lower_coil", (0.0,   0.0,  0.12)),
    ("neck_lower", "upper_coil", (0.0,   0.0,  0.14)),
    ("neck_upper", "neck_lower", (0.0,   0.0,  0.14)),
    ("head",       "neck_upper", (0.0,  -0.14, 0.00)),
    ("lower_jaw",  "head",       (0.0,  -0.12, -0.06)),
)

SERPENT_BONE_NAMES: tuple[str, ...] = tuple(b[0] for b in SERPENT_HIERARCHY)

SERPENT_JOINTS_V: dict[str, tuple[float, float, float]] = {
    "root":       ( 0.0,   0.0,   0.0),
    "lower_coil": ( 0.0,   0.0,  12.0),
    "tail_tip":   (36.0,  33.0,   6.8),
    "upper_coil": ( 0.0,   0.0,  29.0),
    "neck_lower": ( 1.0, -24.0,  45.0),
    "neck_upper": ( 0.0,   3.0,  84.0),
    "head":       ( 0.0, -14.0, 124.5),
    "lower_jaw":  ( 0.0, -17.0, 117.5),
}

# Precomputed per-pose ground-Z shift cache keyed by (arm.name, anim, frame_idx, n_frames)
_GROUND_Z_CACHE: dict[tuple[str, str, int, int], float] = {}


def _normalize_weights(weights: dict[str, np.ndarray], fallback_bone: str) -> dict[str, np.ndarray]:
    total = None
    for arr in weights.values():
        total = arr.copy() if total is None else (total + arr)
    assert total is not None
    zero_m = total <= np.float32(1e-5)
    if np.any(zero_m):
        weights[fallback_bone][zero_m] = np.float32(1.0)
        total[zero_m] = np.float32(1.0)
    inv = np.float32(1.0) / total
    for k in weights:
        weights[k] *= inv
    return weights


def _assign_quad_weights_fast(obj, quad_weights: dict[str, np.ndarray], quant_steps: int = 50) -> None:
    """Batch-assign quantized bone vertex-group weights to 4-vertex culled voxel quads."""
    for bone_name, w_arr in quad_weights.items():
        nz = np.where(w_arr > np.float32(1e-4))[0]
        if len(nz) == 0:
            continue
        vg = obj.vertex_groups.get(bone_name) or obj.vertex_groups.new(name=bone_name)
        q = np.clip(np.rint(w_arr[nz] * quant_steps).astype(np.int32), 1, quant_steps)
        for qv in np.unique(q):
            q_quads = nz[q == qv]
            v_idx = (q_quads[:, None] * 4 + np.arange(4, dtype=np.int64)[None, :]).ravel().tolist()
            vg.add(v_idx, float(qv) / float(quant_steps), "REPLACE")


def _assign_vert_weights_fast(obj, vert_weights: dict[str, np.ndarray], quant_steps: int = 50) -> None:
    """Fallback per-vertex batch weight assignment for non-quad/welded meshes."""
    for bone_name, w_arr in vert_weights.items():
        nz = np.where(w_arr > np.float32(1e-4))[0]
        if len(nz) == 0:
            continue
        vg = obj.vertex_groups.get(bone_name) or obj.vertex_groups.new(name=bone_name)
        q = np.clip(np.rint(w_arr[nz] * quant_steps).astype(np.int32), 1, quant_steps)
        for qv in np.unique(q):
            v_idx = nz[q == qv].tolist()
            vg.add(v_idx, float(qv) / float(quant_steps), "REPLACE")


def _compute_serpent_weights(
    xv: np.ndarray,
    yv: np.ndarray,
    zv: np.ndarray,
    parts: np.ndarray,
) -> dict[str, np.ndarray]:
    """Compute smooth, tear-free, part-aware bone weights for every serpent voxel/quad."""
    deform_bones = [b for b in SERPENT_BONE_NAMES if b != "root"]
    n = len(xv)
    w = {b: np.zeros(n, dtype=np.float32) for b in deform_bones}
    if n == 0:
        return w

    # 1. Rigid lower jaw & forked tongue (100% lower_jaw -> crisp jaw snap, zero distortion)
    m_jaw = parts == np.uint8(PART_LOWER_JAW)
    w["lower_jaw"][m_jaw] = np.float32(1.0)

    # 2. Rigid viper skull, eyes & upper fangs (100% head -> zero eye/fang warping)
    m_head = parts == np.uint8(PART_HEAD)
    w["head"][m_head] = np.float32(1.0)

    # 3. Assign PART_DORSAL_SPINES to their exact parent anatomical region via centerline proximity
    #    (crown/brow/cheek horns -> head; hood/neck/coil/tail spikes -> underlying body segment!)
    eff_part = parts.copy()
    m_sp = parts == np.uint8(PART_DORSAL_SPINES)
    if np.any(m_sp):
        sx, sy, sz = xv[m_sp], yv[m_sp], zv[m_sp]
        # Head brow/crown/occipital/cheek spines sit above Z=118 and forward of Y=-2
        sp_head = (sz >= np.float32(118.0)) & (sy <= np.float32(-1.0))
        sp_assign = np.full(len(sx), np.uint8(PART_LOWER_COIL), dtype=np.uint8)
        sp_assign[sp_head] = np.uint8(PART_HEAD)

        rem_sp = ~sp_head
        if np.any(rem_sp):
            cl = _sample_serpent_centerline(samples_per_seg=3)
            cpos = cl["pos"]   # (M, 3)
            cpart = cl["part"] # (M,)
            rx, ry, rz = sx[rem_sp], sy[rem_sp], sz[rem_sp]
            best_d2 = np.full(len(rx), np.float32(1e9), dtype=np.float32)
            best_p = np.full(len(rx), np.uint8(PART_LOWER_COIL), dtype=np.uint8)
            for ci in range(len(cpos)):
                dx = rx - cpos[ci, 0]
                dy = ry - cpos[ci, 1]
                dz = rz - cpos[ci, 2]
                d2 = dx * dx + dy * dy + dz * dz
                closer = d2 < best_d2
                if np.any(closer):
                    best_d2 = np.where(closer, d2, best_d2)
                    best_p = np.where(closer, cpart[ci], best_p)
            sp_assign[rem_sp] = best_p
        eff_part[m_sp] = sp_assign

    # Any head-crown spine assigned to PART_HEAD gets 100% head weight (rigid with skull!)
    m_sp_head = m_sp & (eff_part == np.uint8(PART_HEAD))
    w["head"][m_sp_head] = np.float32(1.0)

    # 4. Tail Tip (PART_TAIL_TIP): smooth blend from lower_coil at tail exit (36, 33) out to tip
    m_tail = (eff_part == np.uint8(PART_TAIL_TIP)) & (~m_jaw) & (~m_head) & (~m_sp_head)
    if np.any(m_tail):
        t_tip = _smoothstep(32.0, 44.0, xv[m_tail])
        w["tail_tip"][m_tail] = t_tip
        w["lower_coil"][m_tail] = np.float32(1.0) - t_tip

    # 5. Lower Coil (PART_LOWER_COIL): solid grounded coil, gentle blend into upper_coil at climbing ramp
    m_lc = (eff_part == np.uint8(PART_LOWER_COIL)) & (~m_jaw) & (~m_head) & (~m_sp_head)
    if np.any(m_lc):
        t_up = _smoothstep(16.0, 25.0, zv[m_lc]) * _smoothstep(24.0, 38.0, xv[m_lc])
        t_ta = _smoothstep(28.0, 39.0, xv[m_lc]) * _smoothstep(28.0, 38.0, yv[m_lc]) * (np.float32(1.0) - _smoothstep(10.0, 16.0, zv[m_lc]))
        w["upper_coil"][m_lc] = t_up
        w["tail_tip"][m_lc] = t_ta * (np.float32(1.0) - t_up)
        w["lower_coil"][m_lc] = np.maximum(np.float32(0.0), np.float32(1.0) - t_up - w["tail_tip"][m_lc])

    # 6. Upper Coil (PART_UPPER_COIL): blends bottom seam into lower_coil, front-rise seam into neck_lower
    m_uc = (eff_part == np.uint8(PART_UPPER_COIL)) & (~m_jaw) & (~m_head) & (~m_sp_head)
    if np.any(m_uc):
        t_from_lc = _smoothstep(18.0, 26.0, zv[m_uc])
        t_to_nl = _smoothstep(35.0, 46.0, zv[m_uc]) * (np.float32(1.0) - _smoothstep(-22.0, -10.0, yv[m_uc]))
        w["lower_coil"][m_uc] = np.float32(1.0) - t_from_lc
        w["neck_lower"][m_uc] = t_from_lc * t_to_nl
        w["upper_coil"][m_uc] = t_from_lc * (np.float32(1.0) - t_to_nl)

    # 7. Lower Reared Neck (PART_NECK_LOWER): smooth chain upper_coil -> neck_lower -> neck_upper
    m_nl = (eff_part == np.uint8(PART_NECK_LOWER)) & (~m_jaw) & (~m_head) & (~m_sp_head)
    if np.any(m_nl):
        nz = zv[m_nl]
        t_from_uc = _smoothstep(38.0, 50.0, nz)
        t_to_nu = _smoothstep(74.0, 88.0, nz)
        w["upper_coil"][m_nl] = np.float32(1.0) - t_from_uc
        w["neck_lower"][m_nl] = t_from_uc * (np.float32(1.0) - t_to_nu)
        w["neck_upper"][m_nl] = t_from_uc * t_to_nu

    # 8. Upper Reared Neck & Flared Cobra Hood (PART_NECK_UPPER_HOOD): neck_lower -> neck_upper -> head
    m_nu = (eff_part == np.uint8(PART_NECK_UPPER_HOOD)) & (~m_jaw) & (~m_head) & (~m_sp_head)
    if np.any(m_nu):
        hz = zv[m_nu]
        hy = yv[m_nu]
        t_from_nl = _smoothstep(74.0, 88.0, hz)
        t_to_hd = _smoothstep(118.0, 126.0, hz) * (np.float32(1.0) - _smoothstep(-14.0, -2.0, hy))
        w["neck_lower"][m_nu] = np.float32(1.0) - t_from_nl
        w["neck_upper"][m_nu] = t_from_nl * (np.float32(1.0) - t_to_hd)
        w["head"][m_nu] = t_from_nl * t_to_hd

    return _normalize_weights(w, "lower_coil")


def _extract_mesh_voxel_coords(obj, canvas: VoxelCanvas, vox_size: float, k_min: int):
    """Map every culled voxel quad (or vertex fallback) of `obj` back to canonical canvas coords & part IDs."""
    me = obj.data
    n_verts = len(me.vertices)
    n_polys = len(me.polygons)
    if n_verts == 0:
        return None

    gx0, gy0, _gz0 = canvas.origin
    nx, ny, nz = canvas.occ.shape
    vs = float(vox_size)
    inv_vs = np.float32(1.0 / max(vs, 1e-8))

    co = np.empty(n_verts * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    verts = co.reshape(-1, 3)

    if n_polys > 0 and n_polys * 4 == n_verts:
        # Exact culled-quad mapping from hero_v6.render_engine.build_blender_mesh:
        # voxel_center = quad_center - 0.5 * vox_size * outward_unit_normal
        q = verts.reshape(n_polys, 4, 3)
        q_center = q.mean(axis=1)
        e1 = q[:, 1, :] - q[:, 0, :]
        e2 = q[:, 2, :] - q[:, 0, :]
        nrm = np.cross(e1, e2)
        nlen = np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), np.float32(1e-8))
        nrm = nrm / nlen
        vc = q_center - np.float32(0.5 * vs) * nrm

        ii = np.clip(np.rint(vc[:, 0] * inv_vs - np.float32(gx0)).astype(np.int32), 0, nx - 1)
        jj = np.clip(np.rint(vc[:, 1] * inv_vs - np.float32(gy0)).astype(np.int32), 0, ny - 1)
        kk = np.clip(np.rint(vc[:, 2] * inv_vs - np.float32(0.5) + np.float32(k_min)).astype(np.int32), 0, nz - 1)

        xv = ii.astype(np.float32) + np.float32(gx0)
        yv = jj.astype(np.float32) + np.float32(gy0)
        zv = kk.astype(np.float32) + np.float32(0.5)
        parts = canvas.part[ii, jj, kk]
        return ("quad", xv, yv, zv, parts)

    # Generic vertex fallback
    ii = np.clip(np.rint(verts[:, 0] * inv_vs - np.float32(gx0)).astype(np.int32), 0, nx - 1)
    jj = np.clip(np.rint(verts[:, 1] * inv_vs - np.float32(gy0)).astype(np.int32), 0, ny - 1)
    kk = np.clip(np.rint(verts[:, 2] * inv_vs - np.float32(0.5) + np.float32(k_min)).astype(np.int32), 0, nz - 1)
    xv = ii.astype(np.float32) + np.float32(gx0)
    yv = jj.astype(np.float32) + np.float32(gy0)
    zv = kk.astype(np.float32) + np.float32(0.5)
    parts = canvas.part[ii, jj, kk]
    return ("vert", xv, yv, zv, parts)


def rig_serpent(root, mesh_objs, canvas: VoxelCanvas, vox_size: float):
    """Create articulated Giant Serpent Blender Armature, parent `mesh_objs`, and paint smooth skin weights.

    Parameters
    ----------
    root : bpy.types.Object | None
        Optional parent Empty (e.g. from `build_blender_mesh`) so rotating `root` rotates the full rig.
    mesh_objs : list[bpy.types.Object]
        Material-grouped culled-quad mesh objects built from `canvas`.
    canvas : VoxelCanvas
        Source voxel canvas carrying canonical semantic `part` IDs (1..8).
    vox_size : float
        World units per voxel (0.012u for A 2.0).

    Returns
    -------
    arm_obj : bpy.types.Object
        The configured Blender Armature object ready for `pose_serpent(...)`.
    """
    import bpy
    import mathutils

    _height_v, k_min, _k_max = canvas.height_voxels()
    vs = float(vox_size)

    arm_data = bpy.data.armatures.new("GiantSerpent_Armature")
    arm_obj = bpy.data.objects.new("GiantSerpent_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    if root is not None:
        arm_obj.parent = root
        arm_obj.matrix_parent_inverse.identity()
    arm_obj.location = (0.0, 0.0, 0.0)
    arm_obj.rotation_euler = (0.0, 0.0, 0.0)
    arm_obj.scale = (1.0, 1.0, 1.0)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    edit_bones = {}
    for bname, parent_name, tail_off in SERPENT_HIERARCHY:
        eb = arm_data.edit_bones.new(bname)
        jx, jy, jz = SERPENT_JOINTS_V[bname]
        jz_local = max(0.0, float(jz) - float(k_min))
        head = mathutils.Vector((jx * vs, jy * vs, jz_local * vs))
        eb.head = head
        eb.tail = head + mathutils.Vector(tail_off)
        eb.roll = 0.0
        eb.use_connect = False
        if parent_name is not None:
            eb.parent = edit_bones[parent_name]
        edit_bones[bname] = eb

    bpy.ops.object.mode_set(mode="OBJECT")

    for bname in SERPENT_BONE_NAMES:
        pb = arm_obj.pose.bones[bname]
        pb.rotation_mode = "QUATERNION"

    # Bind meshes & paint smooth part-aware skinning weights
    for obj in mesh_objs:
        obj.parent = arm_obj
        obj.matrix_parent_inverse.identity()
        obj.location = (0.0, 0.0, 0.0)
        obj.rotation_euler = (0.0, 0.0, 0.0)
        obj.scale = (1.0, 1.0, 1.0)

        mod = obj.modifiers.get("Armature") or obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_vertex_groups = True

        extracted = _extract_mesh_voxel_coords(obj, canvas, vs, int(k_min))
        if extracted is None:
            continue
        mode, xv, yv, zv, parts = extracted
        weights = _compute_serpent_weights(xv, yv, zv, parts)
        if mode == "quad":
            _assign_quad_weights_fast(obj, weights, quant_steps=50)
        else:
            _assign_vert_weights_fast(obj, weights, quant_steps=50)

    # Clear any stale cached ground offsets for this armature name
    stale = [k for k in _GROUND_Z_CACHE if k[0] == arm_obj.name]
    for k in stale:
        del _GROUND_Z_CACHE[k]

    return arm_obj


# -----------------------------------------------------------------------------
# Procedural Animations (stance(4), run(8), swing(4), block(2), die(6))
# Coordinate contract (-Y front, +X anatomical left, +Z up):
#   +rx: upright neck/body pitches FORWARD (-Y); head looks DOWN; lower jaw OPENS WIDER
#   -rx: upright neck/body rears BACKWARD (+Y); head pitches UP; lower jaw SNAPS SHUT
#   +ry: upright neck leans toward anatomical LEFT (+X)
#   +rz: yaw toward anatomical LEFT (+X)
#   -rz: yaw toward anatomical RIGHT (-X)
# -----------------------------------------------------------------------------

def _lerp_pose(a: dict, b: dict, t: float) -> dict:
    """Linearly interpolate two pose dicts (Euler deg tuples, root_loc, root_scale)."""
    out: dict = {}
    keys = set(a.keys()) | set(b.keys())
    for k in keys:
        default = (1.0, 1.0, 1.0) if k == "root_scale" else (0.0, 0.0, 0.0)
        va = a.get(k, default)
        vb = b.get(k, default)
        out[k] = (
            va[0] + (vb[0] - va[0]) * t,
            va[1] + (vb[1] - va[1]) * t,
            va[2] + (vb[2] - va[2]) * t,
        )
    return out


def _sample_keyframes(frames: list[dict], frame_idx: int, n_frames: int) -> dict:
    """Return exact keyframe when `n_frames == len(frames)`, or smooth interpolated pose otherwise."""
    if len(frames) == 1 or n_frames <= 1:
        return frames[0]
    if n_frames == len(frames):
        return frames[max(0, min(len(frames) - 1, frame_idx))]
    pos = (max(0, min(n_frames - 1, frame_idx)) / float(n_frames - 1)) * float(len(frames) - 1)
    i0 = int(math.floor(pos))
    i1 = min(len(frames) - 1, i0 + 1)
    return _lerp_pose(frames[i0], frames[i1], pos - i0)


def _get_serpent_pose(anim: str, frame_idx: int, n_frames: int) -> dict:
    nf = max(1, int(n_frames))
    fi = int(frame_idx) % nf if anim in ("stance", "run") else max(0, min(nf - 1, int(frame_idx)))

    if anim == "stance":
        # Hypnotic sinuous cobra sway, breathing hood pulse & subtle hissing jaw
        ph = 2.0 * math.pi * (fi / float(nf))
        s = math.sin(ph)
        c = math.cos(ph)
        return {
            "root_loc":   (0.0, 0.0, 0.0),
            "lower_coil": (0.0, 0.8 * c, 2.5 * s),
            "tail_tip":   (0.0, -3.5 * c, 10.5 * s),
            "upper_coil": (2.2 * c, 1.6 * s, -4.2 * s),
            "neck_lower": (3.2 * c, 5.5 * s, 6.2 * s),
            "neck_upper": (-3.6 * c, -4.8 * s, 4.8 * c),
            "head":       (3.4 * c, -1.5 * s, -8.5 * s - 3.5 * c),
            "lower_jaw":  (5.5 * s - 1.0, 0.0, 0.0),
        }

    if anim == "run":
        # Real serpentine slithering: lowered elongated gliding posture, stabilized forward-locked head,
        # and a strong phase-shifted traveling S-wave from neck through coils to a whipping tail!
        ph = 2.0 * math.pi * (fi / float(nf))
        s_hd = math.sin(ph)
        c_hd = math.cos(ph)
        s_nu = math.sin(ph - 0.55)
        c_nu = math.cos(ph - 0.55)
        s_nl = math.sin(ph - 1.15)
        s_up = math.sin(ph - 1.85)
        c_up = math.cos(ph - 1.85)
        s_lo = math.sin(ph - 2.55)
        c_lo = math.cos(ph - 2.55)
        s_tl = math.sin(ph - 3.30)
        return {
            "root_loc":   (0.085 * s_up, -0.045 * math.cos(2.0 * ph), 0.0),
            "root_scale": (0.94 + 0.04 * math.cos(2.0 * ph), 1.12 + 0.05 * math.sin(2.0 * ph), 0.90),
            "lower_coil": (3.0 * c_lo, 6.5 * c_lo, 24.0 * s_lo),
            "tail_tip":   (0.0, -9.0 * s_tl, 42.0 * s_tl),
            "upper_coil": (10.0 + 3.5 * c_up, -7.0 * s_up, 28.0 * s_up),
            "neck_lower": (24.0 + 4.5 * s_nl, 10.0 * s_nl, 22.0 * s_nl),
            "neck_upper": (12.0 + 3.5 * c_nu, -9.0 * s_nu, -20.0 * s_nu),
            "head":       (-28.0 - 3.5 * s_hd, -2.5 * s_hd, -14.0 * s_hd),
            "lower_jaw":  (3.0 + 4.0 * math.sin(2.0 * ph), 0.0, 0.0),
        }

    if anim == "swing":
        # Dramatic coiled-back windup -> explosive lunging fang-strike forward + jaw snap!
        frames = [
            # f0: coil back — rear hood way back, flare jaw wide open, load coils
            {
                "root_loc":   (0.0,  0.07, 0.0),
                "root_scale": (1.03, 1.02, 0.98),
                "lower_coil": (-4.0, 0.0, -6.0),
                "tail_tip":   (0.0, -4.0, -15.0),
                "upper_coil": (-8.0, 0.0, -11.0),
                "neck_lower": (-24.0, -4.0, -8.0),
                "neck_upper": (-26.0,  3.0,  6.0),
                "head":       (16.0,  0.0,  10.0),
                "lower_jaw":  (18.0,  0.0,  0.0),
            },
            # f1: strike impact — explosive lunge forward, whip S-neck straight out, SNAP fangs shut!
            {
                "root_loc":   (0.0, -0.17, 0.0),
                "root_scale": (0.98, 1.04, 1.02),
                "lower_coil": (5.0,  0.0,  7.0),
                "tail_tip":   (0.0,  6.0,  22.0),
                "upper_coil": (13.0, 0.0,  10.0),
                "neck_lower": (36.0, 3.0,  6.0),
                "neck_upper": (28.0, -2.0, -4.0),
                "head":       (-24.0, 0.0, -8.0),
                "lower_jaw":  (-26.0, 0.0, 0.0),
            },
            # f2: bite follow-through — hold venom clamp with fierce lateral head shake
            {
                "root_loc":   (0.0, -0.11, 0.0),
                "root_scale": (0.99, 1.02, 1.00),
                "lower_coil": (3.0,  0.0,  4.0),
                "tail_tip":   (0.0,  4.0,  14.0),
                "upper_coil": (8.0,  0.0,  6.0),
                "neck_lower": (22.0, -4.0, 5.0),
                "neck_upper": (16.0,  5.0, 6.0),
                "head":       (-13.0, 4.0, -12.0),
                "lower_jaw":  (-18.0, 0.0, 0.0),
            },
            # f3: recover — pull smoothly back toward coiled ready stance
            {
                "root_loc":   (0.0, -0.02, 0.0),
                "root_scale": (1.00, 1.00, 1.00),
                "lower_coil": (1.0,  0.0,  1.0),
                "tail_tip":   (0.0,  1.0,  4.0),
                "upper_coil": (2.0,  0.0,  2.0),
                "neck_lower": (6.0,  0.0,  2.0),
                "neck_upper": (4.0,  0.0, -2.0),
                "head":       (-4.0, 0.0, -2.0),
                "lower_jaw":  (-4.0, 0.0,  0.0),
            },
        ]
        return _sample_keyframes(frames, fi, nf)

    if anim == "block":
        # Tightened defensive cobra hood flare & coiled recoil
        frames = [
            # f0: tightened defensive brace — wide planted coils, flared upright hood, tucked head
            {
                "root_loc":   (0.0,  0.02, 0.0),
                "root_scale": (1.06, 1.04, 0.94),
                "lower_coil": (-3.0, 0.0, -6.0),
                "tail_tip":   (0.0, -3.0, -16.0),
                "upper_coil": (-6.0, 0.0,  8.0),
                "neck_lower": (-14.0, -3.0, -4.0),
                "neck_upper": (12.0,  3.0,  4.0),
                "head":       (9.0,   0.0, -5.0),
                "lower_jaw":  (-12.0, 0.0,  0.0),
            },
            # f1: braced impact absorption — deeper hood recoil & tighter coil compression
            {
                "root_loc":   (0.0,  0.05, 0.0),
                "root_scale": (1.08, 1.06, 0.91),
                "lower_coil": (-5.0, 0.0, -8.0),
                "tail_tip":   (0.0, -4.0, -21.0),
                "upper_coil": (-9.0, 0.0,  11.0),
                "neck_lower": (-19.0, 4.0,  5.0),
                "neck_upper": (16.0, -4.0, -5.0),
                "head":       (13.0,  0.0,  6.0),
                "lower_jaw":  (-15.0, 0.0,  0.0),
            },
        ]
        return _sample_keyframes(frames, fi, nf)

    if anim == "die":
        # Collapsing limp flattened coils onto ground
        u = fi / float(max(1, nf - 1))
        u_s = u * u * (3.0 - 2.0 * u)
        # Brief initial mortal recoil on early frames, then full limp collapse flat onto ground
        recoil = math.sin(min(1.0, u * 3.0) * math.pi) * (1.0 - u)
        return {
            "root_loc":   (0.04 * u_s, 0.08 * u_s, 0.0),
            "root_scale": (1.0 + 0.14 * u_s, 1.0 + 0.12 * u_s, 1.0 - 0.34 * u_s),
            "lower_coil": (8.0 * u_s, 14.0 * u_s, -18.0 * u_s),
            "tail_tip":   (4.0 * u_s, -10.0 * u_s, 28.0 * u_s),
            "upper_coil": (18.0 * u_s - 6.0 * recoil, 24.0 * u_s, 14.0 * u_s),
            "neck_lower": (54.0 * u_s - 18.0 * recoil, 38.0 * u_s, 18.0 * u_s),
            "neck_upper": (46.0 * u_s - 16.0 * recoil, 28.0 * u_s, -22.0 * u_s),
            "head":       (26.0 * u_s - 14.0 * recoil, 22.0 * u_s, -18.0 * u_s),
            "lower_jaw":  (14.0 * u_s + 10.0 * recoil, 0.0, 0.0),
        }

    raise ValueError(f"Unknown Giant Serpent animation: {anim!r}")


def _apply_bone_rotations(arm, pose: dict) -> None:
    """Apply canonical Euler XYZ bone rotations via exact rest-basis conjugation."""
    import mathutils

    pose_bones = arm.pose.bones
    data_bones = arm.data.bones
    for bname in SERPENT_BONE_NAMES:
        if bname not in pose_bones:
            continue
        pb = pose_bones[bname]
        pb.rotation_mode = "QUATERNION"
        deg = pose.get(bname, (0.0, 0.0, 0.0))
        if abs(deg[0]) < 1e-6 and abs(deg[1]) < 1e-6 and abs(deg[2]) < 1e-6:
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            continue

        ml = data_bones[bname].matrix_local
        ml_inv = ml.inverted()
        head_p = ml.translation
        r_can = mathutils.Euler(
            (math.radians(deg[0]), math.radians(deg[1]), math.radians(deg[2])),
            "XYZ",
        ).to_matrix().to_4x4()
        t_world = mathutils.Matrix.Translation(head_p) @ r_can @ mathutils.Matrix.Translation(-head_p)
        mb = ml_inv @ t_world @ ml
        loc, rot_q, _scl = mb.decompose()
        pb.location = loc
        pb.rotation_quaternion = rot_q


def _compute_ground_dz(arm, desired_z: float) -> float:
    """Evaluate deformed child mesh min world Z and return vertical shift to ground solidly on Z = desired_z."""
    import bpy

    mesh_children = [c for c in arm.children if c.type == "MESH"]
    if not mesh_children:
        return 0.0

    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    base_z = float(arm.parent.matrix_world.translation.z) if arm.parent is not None else 0.0
    min_z = 1e9
    for obj in mesh_children:
        ev = obj.evaluated_get(deps)
        me = ev.to_mesh()
        if len(me.vertices) > 0:
            co = np.empty(len(me.vertices) * 3, dtype=np.float32)
            me.vertices.foreach_get("co", co)
            pts = co.reshape(-1, 3)
            mw = np.array(ev.matrix_world, dtype=np.float32)
            wz = pts[:, 0] * mw[2, 0] + pts[:, 1] * mw[2, 1] + pts[:, 2] * mw[2, 2] + mw[2, 3]
            mz = float(wz.min()) - base_z
            if mz < min_z:
                min_z = mz
        ev.to_mesh_clear()

    if min_z >= 1e8:
        return 0.0
    return float(desired_z) - min_z


def pose_serpent(arm, anim: str, frame_idx: int, n_frames: int) -> None:
    """Pose the rigged Giant Serpent armature at `(anim, frame_idx, n_frames)` with automatic Z=0 grounding."""
    import bpy

    pose = _get_serpent_pose(anim, frame_idx, n_frames)
    rloc = pose.get("root_loc", (0.0, 0.0, 0.0))
    rscl = pose.get("root_scale", (1.0, 1.0, 1.0))
    desired_z = max(0.0, float(rloc[2]))

    arm.scale = (float(rscl[0]), float(rscl[1]), float(rscl[2]))
    _apply_bone_rotations(arm, pose)

    cache_key = (arm.name, anim, int(frame_idx), int(n_frames))
    if cache_key not in _GROUND_Z_CACHE:
        arm.location = (float(rloc[0]), float(rloc[1]), desired_z)
        _GROUND_Z_CACHE[cache_key] = _compute_ground_dz(arm, desired_z)

    arm.location = (float(rloc[0]), float(rloc[1]), desired_z + _GROUND_Z_CACHE[cache_key])
    bpy.context.view_layer.update()
