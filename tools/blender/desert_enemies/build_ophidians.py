"""Desert Enemies — Ophidian Procedural Voxel Builders (A 2.0, VOX_SIZE = 0.012).

Exports:
    - build_ophidian_warrior() -> VoxelCanvas
    - build_ophidian_slinger() -> VoxelCanvas
    - build_ophidian_shaman()  -> VoxelCanvas

All 3 variants share a 2-armed muscular reptilian base (~1.70u = ~142v tall,
coiled tail ~1.30u = ~108v wide) grounded solidly on Z = 0:
    - Part 1: Coiled olive-green serpentine tail with overlapping tan/gold ventral plates
    - Part 2: Muscular green-scaled torso, ventral belly/chest plates, armor/sash/belt
    - Part 3: Crested reptilian lizard/serpent head with dorsal spine ridge & amber slit eyes
    - Part 4: Anatomical right arm (-X), forearm gear & held primary weapon
    - Part 5: Anatomical left arm (+X), forearm gear & clawed hand

Coordinate convention (1 unit = 1 voxel, VOX_SIZE = 0.012u):
    - -Y: front facing viewer
    - +Y: back
    - +X: anatomical left (viewer's right in front view)
    - -X: anatomical right (viewer's left in front view)
    - +Z: up (Z = 0 ground plane)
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

from desert_enemies.desert_common import (
    VOX_SIZE,
    VoxelCanvas,
    MAT_SCALE,
    MAT_LEATHER,
    MAT_RAG,
    MAT_IRON,
    MAT_BRONZE,
    MAT_WOOD,
    MAT_VENOM,
    MAT_EYE,
    hex_to_lin,
    smin,
    smax,
    sd_sphere,
    sd_ellipsoid,
    sd_rotated_ellipsoid,
    sd_capsule,
    sd_tapered_capsule,
    sd_box,
    sd_rounded_box,
    mottled_fill,
    OPHID_SCALE_PAL,
    OPHID_DARK_SCALE_PAL,
    OPHID_BELLY_PAL,
    OPHID_ARMOR_PAL,
    BRONZE_GOLD_PAL,
    SILVER_SCALE_PAL,
    CRIMSON_SASH_PAL,
    STAFF_WOOD_PAL,
    SLING_PAL,
    STONE_PAL,
    SCORP_VENOM_PAL,
    SAND_TUNIC_PAL,
    SCIMITAR_PAL,
    LEATHER_DARK_PAL,
)
from meadow_undead.humanoids.undead_common import (
    value_noise_3d,
    bake_undead_tactile_shading,
)

# Canonical Part IDs
PART_TAIL = 1
PART_TORSO = 2
PART_HEAD = 3
PART_RIGHT_ARM = 4
PART_LEFT_ARM = 5


# -----------------------------------------------------------------------------
# Spline & Geometric Helpers
# -----------------------------------------------------------------------------

def _catmull_rom_chain(
    ctrl: list[tuple[float, float, float, float]],
    samples_per_seg: int = 5,
) -> list[tuple[float, float, float, float]]:
    """Interpolate a smooth 3D centerline + radius chain (x, y, z, r)."""
    pts = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    out: list[tuple[float, float, float, float]] = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        n = samples_per_seg
        for k in range(n):
            t = k / float(n)
            t2 = t * t
            t3 = t2 * t
            row = []
            for c in range(4):
                v = 0.5 * (
                    (2.0 * p1[c])
                    + (-p0[c] + p2[c]) * t
                    + (2.0 * p0[c] - 5.0 * p1[c] + 4.0 * p2[c] - p3[c]) * t2
                    + (-p0[c] + 3.0 * p1[c] - 3.0 * p2[c] + p3[c]) * t3
                )
                row.append(v)
            out.append((row[0], row[1], row[2], max(1.0, row[3])))
    out.append(ctrl[-1])
    return out


def _cap(x, y, z, a: tuple[float, float, float], b: tuple[float, float, float], ra: float, rb: float):
    """Tuple-endpoint wrapper around sd_tapered_capsule."""
    return sd_tapered_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], ra, rb)


def _add_segment(
    canvas: VoxelCanvas,
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    ra: float,
    rb: float,
    pal: list[str],
    mat: int,
    part: int,
    seed: int = 11,
    scale=(3.2, 3.2, 3.2),
    overwrite: bool = True,
):
    """Fill a tapered capsule between 3D points `a` and `b`."""
    r_max = max(ra, rb) + 1.5
    sl, x, y, z = canvas.bbox_slice(
        min(a[0], b[0]) - r_max, max(a[0], b[0]) + r_max,
        min(a[1], b[1]) - r_max, max(a[1], b[1]) + r_max,
        min(a[2], b[2]) - r_max, max(a[2], b[2]) + r_max,
    )
    if sl is None:
        return
    d = _cap(x, y, z, a, b, ra, rb)
    mottled_fill(canvas, sl, x, y, z, d <= 0.0, pal, mat=mat, part=part, scale=scale, seed=seed, overwrite=overwrite)


def _add_ring_band(
    canvas: VoxelCanvas,
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    t_frac: float,
    r_outer: float,
    half_len: float,
    pal: list[str],
    mat: int,
    part: int,
    seed: int = 31,
):
    """Add a sculpted cuff/band/armlet around limb segment a->b at parameter t_frac."""
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    ln = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-6
    ux, uy, uz = dx / ln, dy / ln, dz / ln
    cx = a[0] + dx * t_frac
    cy = a[1] + dy * t_frac
    cz = a[2] + dz * t_frac
    p0 = (cx - ux * half_len, cy - uy * half_len, cz - uz * half_len)
    p1 = (cx + ux * half_len, cy + uy * half_len, cz + uz * half_len)
    _add_segment(canvas, p0, p1, r_outer, r_outer, pal, mat=mat, part=part, seed=seed, scale=(2.5, 2.5, 2.5))


# -----------------------------------------------------------------------------
# Shared Ophidian Anatomy: Coiled Tail (Part 1)
# -----------------------------------------------------------------------------

def _arch_belly_offset(z: float) -> tuple[float, float]:
    """Return (dx, dy) centerline offset of the smooth vertical-to-horizontal lower-torso/belly arch."""
    if z >= 85.0:
        return (0.0, 0.0)
    t = max(0.0, min(1.0, (85.0 - z) / 57.0))
    dy = -24.5 * (t ** 1.55)
    t_x = max(0.0, min(1.0, (56.0 - z) / 28.0))
    dx = -5.0 * (t_x ** 1.7)
    return (dx, dy)


def _build_coiled_tail(
    canvas: VoxelCanvas,
    waist_shift: tuple[float, float, float] = (0.0, 0.0, 0.0),
    seed: int = 100,
):
    """Build thick muscular coiled serpentine tail grounded at Z = 0 with smooth sweeping belly arch & prominent +X/-Y tail whip."""
    wx, wy, wz = waist_shift
    # Control points: (x, y, z, radius).
    # Starts smoothly inside the lower torso (Z=82) and sweeps continuously forward (-Y)
    # into a wide graceful arc onto the ground coil (ZERO abrupt vertical-to-horizontal junction),
    # then wraps behind and extends boldly out into open +X / -Y space with an S-curved lifted tip.
    ctrl = [
        (wx + 0.0,   wy - 0.6,  wz + 82.0, 11.4),  # Seamless lower-torso overlap
        (wx + 0.0,   wy - 3.2,  wz + 70.0, 12.2),  # Waist easing forward
        (wx - 0.3,   wy - 9.5,  wz + 56.0, 13.1),  # Upper belly sweeping forward
        (wx - 1.8,   wy - 17.5, wz + 42.0, 13.8),  # Mid belly continuous forward arch
        (wx - 5.2,   wy - 24.5, 28.0,      14.1),  # Lower sweeping belly curve
        (wx - 14.5,  wy - 27.5, 17.0,      13.7),  # Graceful touchdown onto ground
        (wx - 27.5,  wy - 24.5, 12.4,      13.1),  # Front-right ground sweep (-X)
        (-40.0,      -14.0,     11.0,      12.3),  # Right outer coil
        (-44.5,      3.5,       10.2,      11.6),  # Far right coil
        (-34.0,      21.5,      9.6,       10.9),  # Back-right coil
        (-12.5,      31.5,      9.0,       10.2),  # Back center coil
        (12.0,       29.5,      8.4,       9.5),   # Back-left coil (+X)
        (30.5,       17.5,      7.8,       8.8),   # Left coil
        (36.5,       2.0,       7.2,       8.1),   # Front-left coil sweep
        (30.5,       -11.5,     6.6,       7.4),   # Exiting coil toward front-left (+X / -Y)
        (44.0,       -20.0,     6.0,       6.4),   # Boldly extending into open +X / -Y space
        (59.0,       -26.0,     5.3,       5.4),   # Wide outward S-curve
        (73.0,       -21.5,     4.7,       4.3),   # Graceful S-wave flex
        (85.5,       -27.5,     5.8,       3.2),   # Long tapering tail with gentle organic lift
        (94.5,       -34.5,     8.6,       2.15),  # Upward-curling visible tail whip
        (99.5,       -36.5,     12.4,      1.25),  # Sharp prominent lifted tail tip
    ]
    chain = _catmull_rom_chain(ctrl, samples_per_seg=6)

    # Evaluate tail in overlapping chunks for speed & smooth union
    chunk_sz = 10
    total_segs = len(chain) - 1
    for start in range(0, total_segs, chunk_sz):
        end = min(total_segs, start + chunk_sz)
        sub = chain[start : end + 1]
        xs_c = [p[0] for p in sub]
        ys_c = [p[1] for p in sub]
        zs_c = [p[2] for p in sub]
        rmax = max(p[3] for p in sub) + 2.5

        sl, x, y, z = canvas.bbox_slice(
            min(xs_c) - rmax, max(xs_c) + rmax,
            min(ys_c) - rmax, max(ys_c) + rmax,
            max(0.0, min(zs_c) - rmax), max(zs_c) + rmax,
        )
        if sl is None:
            continue

        d_tail = np.full((x.shape[0], y.shape[1], z.shape[2]), np.float32(1e4), dtype=np.float32)
        for i in range(len(sub) - 1):
            a = sub[i][:3]
            b = sub[i + 1][:3]
            ra, rb = sub[i][3], sub[i + 1][3]
            d_seg = _cap(x, y, z, a, b, ra, rb)
            d_tail = np.minimum(d_tail, d_seg)

        body_mask = d_tail <= 0.0

        # Subtle organic scale banding along the tail
        n_band = value_noise_3d(x, y, z, scale=(4.5, 4.5, 3.6), seed=seed + start)
        dark_ridge = body_mask & (d_tail >= np.float32(-2.2)) & (n_band < np.float32(0.32))

        mottled_fill(
            canvas, sl, x, y, z,
            body_mask,
            OPHID_SCALE_PAL,
            mat=MAT_SCALE,
            part=PART_TAIL,
            scale=(3.2, 3.2, 2.8),
            seed=seed + 13,
            z_grad=0.0025,
            z_ref=30.0,
        )
        # Darker dorsal/lateral scale mottling for depth & contrast
        mottled_fill(
            canvas, sl, x, y, z,
            dark_ridge,
            OPHID_DARK_SCALE_PAL,
            mat=MAT_SCALE,
            part=PART_TAIL,
            scale=(2.8, 2.8, 2.6),
            seed=seed + 29,
        )

    # Dorsal dark-olive spine ridge along the upper back of the coil & extended tip
    for i in range(0, len(chain) - 1):
        p0, p1 = chain[i], chain[i + 1]
        if p0[2] > 66.0:
            continue
        if p0[2] > 24.0:
            a_r = (p0[0], p0[1] + p0[3] * 0.88, p0[2])
            b_r = (p1[0], p1[1] + p1[3] * 0.88, p1[2])
        else:
            a_r = (p0[0], p0[1], p0[2] + p0[3] * 0.86)
            b_r = (p1[0], p1[1], p1[2] + p1[3] * 0.86)
        rr = max(0.85, p0[3] * 0.22)
        _add_segment(canvas, a_r, b_r, rr, rr * 0.96, OPHID_DARK_SCALE_PAL, mat=MAT_SCALE, part=PART_TAIL, seed=seed + 71)

    # Overlapping tan/gold ventral belly plates following the exact Catmull-Rom curve seamlessly
    # from waist (ctrl[1], idx=6) down the sweeping front arch through the ground transition (ctrl[7], idx=42)
    arch_pts = chain[4:43]
    arc_cum = [0.0]
    for i in range(1, len(arch_pts)):
        dx_a = arch_pts[i][0] - arch_pts[i - 1][0]
        dy_a = arch_pts[i][1] - arch_pts[i - 1][1]
        dz_a = arch_pts[i][2] - arch_pts[i - 1][2]
        arc_cum.append(arc_cum[-1] + math.sqrt(dx_a * dx_a + dy_a * dy_a + dz_a * dz_a))

    xs_a = [p[0] for p in arch_pts]
    ys_a = [p[1] for p in arch_pts]
    zs_a = [p[2] for p in arch_pts]
    sl_v, x, y, z = canvas.bbox_slice(
        min(xs_a) - 16.0, max(xs_a) + 16.0,
        min(ys_a) - 18.0, max(ys_a) + 4.0,
        1.0, min(wz + 76.0, max(zs_a) + 4.0),
    )
    if sl_v is not None:
        tail_occ = canvas.occ[sl_v] & (canvas.part[sl_v] == PART_TAIL)
        if np.any(tail_occ):
            best_d2 = np.full(tail_occ.shape, np.float32(1e9), dtype=np.float32)
            best_s = np.zeros(tail_occ.shape, dtype=np.float32)
            best_vdot = np.full(tail_occ.shape, np.float32(-1.0), dtype=np.float32)
            best_lat = np.full(tail_occ.shape, np.float32(99.0), dtype=np.float32)
            best_r = np.full(tail_occ.shape, np.float32(12.0), dtype=np.float32)

            # Sample every 2nd point along the front arch (~20 samples, fast & exact)
            for idx in range(0, len(arch_pts), 2):
                px, py, pz, pr = arch_pts[idx]
                p_prev = arch_pts[max(0, idx - 1)]
                p_next = arch_pts[min(len(arch_pts) - 1, idx + 1)]
                tx, ty, tz = p_next[0] - p_prev[0], p_next[1] - p_prev[1], p_next[2] - p_prev[2]
                tln = math.sqrt(tx * tx + ty * ty + tz * tz) + 1e-6
                tx, ty, tz = tx / tln, ty / tln, tz / tln

                # Ventral outward direction: start with front-downward (-Y, slightly -Z as it nears ground),
                # then orthogonalize against spine tangent T so it wraps cleanly along the belly underside
                t_frac = idx / float(max(1, len(arch_pts) - 1))
                v0x, v0y, v0z = 0.0, -1.0, -0.35 * t_frac
                dot_vt = v0x * tx + v0y * ty + v0z * tz
                vx, vy, vz = v0x - dot_vt * tx, v0y - dot_vt * ty, v0z - dot_vt * tz
                vln = math.sqrt(vx * vx + vy * vy + vz * vz) + 1e-6
                vx, vy, vz = vx / vln, vy / vln, vz / vln

                # Lateral axis L = T x V
                lx = ty * vz - tz * vy
                ly = tz * vx - tx * vz
                lz = tx * vy - ty * vx

                dx = x - np.float32(px)
                dy = y - np.float32(py)
                dz = z - np.float32(pz)
                d2 = dx * dx + dy * dy + dz * dz
                closer = d2 < best_d2
                if np.any(closer):
                    vdot = (dx * np.float32(vx) + dy * np.float32(vy) + dz * np.float32(vz)) / np.float32(pr)
                    lat = np.abs(dx * np.float32(lx) + dy * np.float32(ly) + dz * np.float32(lz)) / np.float32(pr)
                    best_d2 = np.where(closer, d2, best_d2)
                    best_s = np.where(closer, np.float32(arc_cum[idx]), best_s)
                    best_vdot = np.where(closer, vdot, best_vdot)
                    best_lat = np.where(closer, lat, best_lat)
                    best_r = np.where(closer, np.float32(pr), best_r)

            front_strip = (
                tail_occ
                & (best_d2 <= (best_r + np.float32(1.6)) ** 2)
                & (best_vdot >= np.float32(0.42))
                & (best_lat <= np.float32(0.76))
                & (z >= np.float32(2.0))
                & (z <= np.float32(wz + 72.0))
            )
            plate_phase = np.mod(best_s + np.float32(1.4) * (best_lat ** 2), np.float32(4.4))
            groove = front_strip & (plate_phase < np.float32(0.95))
            plate_body = front_strip & (~groove)

            mottled_fill(
                canvas, sl_v, x, y, z,
                plate_body,
                OPHID_BELLY_PAL[1:],
                mat=MAT_SCALE,
                part=PART_TAIL,
                scale=(4.0, 4.0, 2.2),
                seed=seed + 41,
            )
            canvas.paint_mask(sl_v, groove, color=hex_to_lin(OPHID_BELLY_PAL[0]), mat=MAT_SCALE, part=PART_TAIL)


# -----------------------------------------------------------------------------
# Shared Ophidian Anatomy: Muscular Torso & Neck (Part 2)
# -----------------------------------------------------------------------------

def _build_torso(
    canvas: VoxelCanvas,
    lean_y: float = 0.0,
    seed: int = 200,
) -> dict[str, tuple[float, float, float]]:
    """Build muscular V-tapered reptilian torso with smooth forward-sweeping waist & thick muscular neck."""
    # Lean shifts upper chest & shoulders forward (-Y) for athletic poses
    sl, x, y, z = canvas.bbox_slice(-26.0, 26.0, -26.0 + lean_y, 20.0, 64.0, 128.0)
    if sl is None:
        return {}

    # Progressive forward lean from waist (z=68) to neck (z=120)
    t_lean = np.clip((z - np.float32(68.0)) / np.float32(48.0), np.float32(0.0), np.float32(1.0))
    # Smooth C1-continuous forward curve below z=85 to flow seamlessly into the sweeping tail belly arch
    t_arch = np.clip((np.float32(85.0) - z) / np.float32(17.0), np.float32(0.0), np.float32(1.0))
    y_arch = np.float32(-3.4) * (t_arch ** 2)
    yl = y - np.float32(lean_y) * t_lean - y_arch

    # Waist core -> ribcage -> broad upper chest
    d_waist = sd_ellipsoid(x, yl, z, 0.0, -0.5, 73.0, 11.8, 9.6, 12.0)
    d_mid = sd_ellipsoid(x, yl, z, 0.0, -0.8, 88.0, 14.0, 10.0, 13.5)
    d_chest = sd_ellipsoid(x, yl, z, 0.0, -0.6, 101.0, 17.5, 10.8, 11.2)
    d_torso = smin(smin(d_waist, d_mid, k=4.5), d_chest, k=4.5)

    # Sculpted pectorals
    d_pec_l = sd_ellipsoid(x, yl, z, 6.8, -7.4, 100.0, 7.2, 4.6, 5.4)
    d_pec_r = sd_ellipsoid(x, yl, z, -6.8, -7.4, 100.0, 7.2, 4.6, 5.4)
    d_torso = smin(d_torso, np.minimum(d_pec_l, d_pec_r), k=2.2)

    # Lats / obliques flaring into shoulders
    d_lat_l = _cap(x, yl, z, (9.5, 1.5, 78.0), (15.8, 0.5, 102.0), 4.8, 6.5)
    d_lat_r = _cap(x, yl, z, (-9.5, 1.5, 78.0), (-15.8, 0.5, 102.0), 4.8, 6.5)
    d_torso = smin(d_torso, np.minimum(d_lat_l, d_lat_r), k=2.6)

    # Strong trapezius sloping up to the thick muscular neck
    d_trap_l = _cap(x, yl, z, (14.8, 0.5, 104.5), (6.2, 0.2, 114.5), 5.6, 4.9)
    d_trap_r = _cap(x, yl, z, (-14.8, 0.5, 104.5), (-6.2, 0.2, 114.5), 5.6, 4.9)
    d_torso = smin(d_torso, np.minimum(d_trap_l, d_trap_r), k=2.6)

    # Thick muscular reptilian neck angling forward to support the bold ~1.76x head
    d_neck = _cap(x, yl, z, (0.0, -0.2, 106.0), (0.0, -3.8, 124.0), 9.6, 8.8)
    d_torso = smin(d_torso, d_neck, k=2.8)

    # Subtle spine ridge along back (+Y)
    d_spine = _cap(x, yl, z, (0.0, 9.0, 70.0), (0.0, 7.6, 115.0), 2.5, 2.2)
    d_torso = smin(d_torso, d_spine, k=1.4)

    body_mask = d_torso <= 0.0
    mottled_fill(
        canvas, sl, x, y, z,
        body_mask,
        OPHID_SCALE_PAL,
        mat=MAT_SCALE,
        part=PART_TORSO,
        scale=(3.0, 3.0, 3.0),
        seed=seed,
        z_grad=0.0022,
        z_ref=90.0,
    )

    # Darker green dorsal back & shoulder scale accents
    back_dark = body_mask & (yl > np.float32(5.0)) & (np.abs(x) < np.float32(10.0))
    mottled_fill(
        canvas, sl, x, y, z,
        back_dark,
        OPHID_DARK_SCALE_PAL,
        mat=MAT_SCALE,
        part=PART_TORSO,
        scale=(2.6, 2.6, 2.6),
        seed=seed + 19,
    )

    # Tan/gold overlapping ventral belly & chest plates (front -Y)
    half_w = np.where(
        z < np.float32(96.0),
        np.float32(7.0) + np.float32(1.4) * np.clip((z - np.float32(72.0)) / np.float32(24.0), np.float32(0.0), np.float32(1.0)),
        np.where(
            z < np.float32(107.0),
            np.float32(8.8),
            np.float32(5.2),
        ),
    )
    belly_mask = body_mask & (yl < np.float32(-4.5)) & (np.abs(x) <= half_w) & (z >= np.float32(68.0)) & (z <= np.float32(120.0))
    # Horizontal overlapping scale seams + subtle center linea alba
    plate_mod = np.mod(z, np.float32(4.4))
    belly_groove = belly_mask & (
        (plate_mod < np.float32(0.9))
        | ((np.abs(x) < np.float32(0.85)) & (z > np.float32(73.0)) & (z < np.float32(104.0)))
    )
    belly_plate = belly_mask & (~belly_groove)
    mottled_fill(
        canvas, sl, x, y, z,
        belly_plate,
        OPHID_BELLY_PAL[1:],
        mat=MAT_SCALE,
        part=PART_TORSO,
        scale=(3.8, 3.8, 2.4),
        seed=seed + 37,
    )
    canvas.paint_mask(sl, belly_groove, color=hex_to_lin(OPHID_BELLY_PAL[0]), mat=MAT_SCALE, part=PART_TORSO)

    # Dorsal neck/upper-back crest spines (lower continuation of head crest)
    for idx in range(4):
        z_sp = 108.5 + idx * 3.4
        y_sp = 8.0 - idx * 0.5 + lean_y * ((z_sp - 68.0) / 48.0)
        _add_segment(
            canvas,
            (0.0, y_sp, z_sp),
            (0.0, y_sp + 5.4, z_sp + 1.8),
            2.0, 0.6,
            OPHID_DARK_SCALE_PAL,
            mat=MAT_SCALE,
            part=PART_TORSO,
            seed=seed + 50 + idx,
        )

    sh_y = -0.8 + lean_y * ((105.0 - 68.0) / 48.0)
    hd_y = -3.8 + lean_y * ((121.0 - 68.0) / 48.0)
    return {
        "shoulder_r": (-18.5, sh_y, 105.0),
        "shoulder_l": (18.5, sh_y, 105.0),
        "head_base": (0.0, hd_y, 121.0),
        "chest_front": (0.0, -10.8 + lean_y * 0.65, 98.5),
        "waist_center": (0.0, -3.2, 70.0),
    }


# -----------------------------------------------------------------------------
# Shared Ophidian Anatomy: Crested Reptilian Head (Part 3)
# -----------------------------------------------------------------------------

def _build_head(
    canvas: VoxelCanvas,
    head_base: tuple[float, float, float],
    fierce_horns: bool = False,
    seed: int = 300,
):
    """Build fierce ~1.76x scaled crested reptilian head (~38% bigger than v2) with broad jaw, bold snout, large amber eyes & tall crest."""
    hx, hy, hz = head_base
    S = 1.76
    # Cranium center sits proudly above the thick muscular neck
    cx, cy, cz = hx, hy - 2.4, hz + 12.6

    sl, x, y, z = canvas.bbox_slice(
        cx - 24.0, cx + 24.0,
        cy - 34.0, cy + 28.0,
        hz - 4.0, cz + 26.0,
    )
    if sl is None:
        return

    # Main cranium + broad muscular reptilian jaw cheeks
    d_cran = sd_ellipsoid(x, y, z, cx, cy + 1.2 * S, cz + 0.5 * S, 8.0 * S, 9.0 * S, 7.4 * S)
    d_cheek_l = sd_ellipsoid(x, y, z, cx + 5.5 * S, cy - 0.5 * S, cz - 2.3 * S, 4.0 * S, 5.0 * S, 4.2 * S)
    d_cheek_r = sd_ellipsoid(x, y, z, cx - 5.5 * S, cy - 0.5 * S, cz - 2.3 * S, 4.0 * S, 5.0 * S, 4.2 * S)
    d_head = smin(d_cran, np.minimum(d_cheek_l, d_cheek_r), k=3.0)

    # Boldly projecting reptilian upper snout
    d_snout = _cap(
        x, y, z,
        (cx, cy - 3.4 * S, cz - 0.1 * S),
        (cx, cy - 13.5 * S, cz - 1.2 * S),
        6.1 * S, 3.8 * S,
    )
    d_head = smin(d_head, d_snout, k=2.6)

    # Strong angular lower jaw & chin dewlap
    d_jaw = _cap(
        x, y, z,
        (cx, cy - 1.4 * S, cz - 4.4 * S),
        (cx, cy - 12.6 * S, cz - 4.0 * S),
        5.6 * S, 3.2 * S,
    )
    d_chin = sd_ellipsoid(x, y, z, cx, cy - 5.2 * S, cz - 6.2 * S, 3.8 * S, 4.6 * S, 2.4 * S)
    d_head = smin(d_head, smin(d_jaw, d_chin, k=2.0), k=2.4)

    # Heavy overhanging reptilian brow ridges
    d_brow_l = _cap(x, y, z, (cx + 4.4 * S, cy - 3.5 * S, cz + 3.6 * S), (cx + 6.0 * S, cy - 8.8 * S, cz + 2.8 * S), 2.4 * S, 1.7 * S)
    d_brow_r = _cap(x, y, z, (cx - 4.4 * S, cy - 3.5 * S, cz + 3.6 * S), (cx - 6.0 * S, cy - 8.8 * S, cz + 2.8 * S), 2.4 * S, 1.7 * S)
    d_head = smin(d_head, np.minimum(d_brow_l, d_brow_r), k=1.8)

    # Carve recessed eye sockets & nostrils
    d_sock_l = sd_ellipsoid(x, y, z, cx + 5.8 * S, cy - 7.2 * S, cz + 0.8 * S, 2.3 * S, 2.7 * S, 2.1 * S)
    d_sock_r = sd_ellipsoid(x, y, z, cx - 5.8 * S, cy - 7.2 * S, cz + 0.8 * S, 2.3 * S, 2.7 * S, 2.1 * S)
    d_nost_l = sd_sphere(x, y, z, cx + 2.4 * S, cy - 13.5 * S, cz - 0.1 * S, 1.05 * S)
    d_nost_r = sd_sphere(x, y, z, cx - 2.4 * S, cy - 13.5 * S, cz - 0.1 * S, 1.05 * S)
    d_head = smax(d_head, -np.minimum(d_sock_l, d_sock_r), k=0.6)
    d_head = smax(d_head, -np.minimum(d_nost_l, d_nost_r), k=0.3)

    head_mask = d_head <= 0.0
    mottled_fill(
        canvas, sl, x, y, z,
        head_mask,
        OPHID_SCALE_PAL,
        mat=MAT_SCALE,
        part=PART_HEAD,
        scale=(3.2, 3.2, 3.2),
        seed=seed,
        z_grad=0.004,
        z_ref=cz,
    )

    # Lighter jaw/throat ventral tint under chin
    chin_mask = head_mask & (z < np.float32(cz - 4.4 * S)) & (y < np.float32(cy - 1.5 * S)) & (np.abs(x - cx) < np.float32(4.6 * S))
    mottled_fill(canvas, sl, x, y, z, chin_mask, OPHID_BELLY_PAL[1:4], mat=MAT_SCALE, part=PART_HEAD, seed=seed + 11)

    # Dark crown & brow shading for fierce expression
    crown_dark = head_mask & (z > np.float32(cz + 3.2 * S)) & (np.abs(x - cx) < np.float32(6.0 * S))
    mottled_fill(canvas, sl, x, y, z, crown_dark, OPHID_DARK_SCALE_PAL, mat=MAT_SCALE, part=PART_HEAD, seed=seed + 17)

    # Crisp dark mouth seam along snout
    mouth_line = (
        head_mask
        & (y < np.float32(cy - 4.2 * S))
        & (np.abs(z - (cz - 2.8 * S)) < np.float32(1.15))
    )
    canvas.paint_mask(sl, mouth_line, color=hex_to_lin("#131a11"), mat=MAT_SCALE, part=PART_HEAD)

    # Large glowing amber slit eyes (MAT_EYE) unmistakably readable at 1:1 256px
    amber_col = hex_to_lin("#f5ae1e")
    amber_hi = hex_to_lin("#ffe675")
    slit_col = hex_to_lin("#100d09")
    for side in (-1.0, 1.0):
        ex = cx + side * 5.7 * S
        ey = cy - 7.1 * S
        ez = cz + 0.8 * S
        d_eye = sd_ellipsoid(x, y, z, ex, ey, ez, 2.1 * S, 2.35 * S, 1.85 * S)
        eye_mask = d_eye <= 0.0
        canvas.fill_mask(sl, eye_mask, color=amber_col, mat=MAT_EYE, part=PART_HEAD)
        hi_mask = eye_mask & (z > np.float32(ez + 0.7 * S))
        canvas.paint_mask(sl, hi_mask, color=amber_hi, mat=MAT_EYE, part=PART_HEAD)
        slit_mask = (
            eye_mask
            & (np.abs(y - np.float32(ey - 0.55 * S)) <= np.float32(0.58 * S))
            & (np.abs(x - np.float32(ex + side * 0.75 * S)) <= np.float32(1.25 * S))
        )
        canvas.paint_mask(sl, slit_mask, color=slit_col, mat=MAT_EYE, part=PART_HEAD)

    # Bold dorsal reptilian spine crest running from crown down back of skull
    crest_pts = [
        ((cx, cy - 3.2 * S, cz + 6.4 * S), (cx, cy - 0.6 * S, cz + 12.2 * S), 1.75 * S, 0.65),
        ((cx, cy + 0.2 * S, cz + 6.8 * S), (cx, cy + 3.6 * S, cz + 13.0 * S), 1.95 * S, 0.65),
        ((cx, cy + 3.5 * S, cz + 6.0 * S), (cx, cy + 7.8 * S, cz + 11.4 * S), 2.0 * S, 0.65),
        ((cx, cy + 6.0 * S, cz + 3.8 * S), (cx, cy + 10.8 * S, cz + 7.8 * S), 1.9 * S, 0.65),
        ((cx, cy + 7.2 * S, cz + 1.0 * S), (cx, cy + 12.0 * S, cz + 3.6 * S), 1.8 * S, 0.65),
        ((cx, cy + 7.4 * S, cz - 2.0 * S), (cx, cy + 12.0 * S, cz - 0.2 * S), 1.7 * S, 0.65),
        ((cx, cy + 7.0 * S, cz - 5.2 * S), (cx, cy + 11.4 * S, cz - 3.6 * S), 1.6 * S, 0.65),
    ]
    for idx, (a_sp, b_sp, ra, rb) in enumerate(crest_pts):
        _add_segment(canvas, a_sp, b_sp, ra, rb, OPHID_DARK_SCALE_PAL, mat=MAT_SCALE, part=PART_HEAD, seed=seed + 60 + idx)

    # Swept-back shaman brow horns (scaled with the larger head)
    if fierce_horns:
        for side in (-1.0, 1.0):
            _add_segment(
                canvas,
                (cx + side * 4.8 * S, cy - 1.0 * S, cz + 4.8 * S),
                (cx + side * 9.0 * S, cy + 7.2 * S, cz + 11.8 * S),
                2.0 * S, 0.70,
                OPHID_DARK_SCALE_PAL,
                mat=MAT_SCALE,
                part=PART_HEAD,
                seed=seed + 90 + int(side > 0),
            )


# -----------------------------------------------------------------------------
# Shared Ophidian Anatomy: Muscular Arm & Sculpted Clawed Hand (Part 4 / Part 5)
# -----------------------------------------------------------------------------

def _build_arm(
    canvas: VoxelCanvas,
    shoulder: tuple[float, float, float],
    elbow: tuple[float, float, float],
    wrist: tuple[float, float, float],
    part: int,
    side: int,
    hand_pose: str = "fist",
    seed: int = 400,
) -> tuple[float, float, float]:
    """Build lengthened muscular reptilian arm & chunky sculpted palm/thumb/4-clawed hand. Returns grip/palm center."""
    # Deltoid cap
    sl_d, x, y, z = canvas.bbox_slice(
        shoulder[0] - 9.0, shoulder[0] + 9.0,
        shoulder[1] - 9.0, shoulder[1] + 9.0,
        shoulder[2] - 9.0, shoulder[2] + 9.0,
    )
    if sl_d is not None:
        d_del = sd_ellipsoid(x, y, z, shoulder[0], shoulder[1], shoulder[2], 6.0, 5.8, 6.2)
        mottled_fill(canvas, sl_d, x, y, z, d_del <= 0.0, OPHID_SCALE_PAL, mat=MAT_SCALE, part=part, seed=seed)

    # Upper arm with muscular bicep swell & tapering forearm to crisp wrist
    mid_upper = (
        0.5 * (shoulder[0] + elbow[0]),
        0.5 * (shoulder[1] + elbow[1]) - 0.8,
        0.5 * (shoulder[2] + elbow[2]),
    )
    _add_segment(canvas, shoulder, mid_upper, 5.4, 5.2, OPHID_SCALE_PAL, mat=MAT_SCALE, part=part, seed=seed + 2)
    _add_segment(canvas, mid_upper, elbow, 5.2, 4.2, OPHID_SCALE_PAL, mat=MAT_SCALE, part=part, seed=seed + 4)
    _add_segment(canvas, elbow, wrist, 4.5, 2.8, OPHID_SCALE_PAL, mat=MAT_SCALE, part=part, seed=seed + 7)

    # Distinct elbow joint rounding
    sl_e, x, y, z = canvas.bbox_slice(
        elbow[0] - 6.0, elbow[0] + 6.0,
        elbow[1] - 6.0, elbow[1] + 6.0,
        elbow[2] - 6.0, elbow[2] + 6.0,
    )
    if sl_e is not None:
        mottled_fill(canvas, sl_e, x, y, z, sd_sphere(x, y, z, elbow[0], elbow[1], elbow[2], 4.3) <= 0.0, OPHID_SCALE_PAL, mat=MAT_SCALE, part=part, seed=seed + 11)

    # Local orthonormal hand frame from forearm direction u (wrist -> fingertips)
    dx, dy, dz = wrist[0] - elbow[0], wrist[1] - elbow[1], wrist[2] - elbow[2]
    ln = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-6
    ux, uy, uz = dx / ln, dy / ln, dz / ln

    # Palm-facing inward normal `in_dir` (roughly toward character midline & front -Y)
    # and spread axis `sp_dir` across the knuckles
    ref_x, ref_y, ref_z = -float(side) * 0.75, -0.66, 0.0
    dot_ru = ref_x * ux + ref_y * uy + ref_z * uz
    ix, iy, iz = ref_x - dot_ru * ux, ref_y - dot_ru * uy, ref_z - dot_ru * uz
    iln = math.sqrt(ix * ix + iy * iy + iz * iz) + 1e-6
    ix, iy, iz = ix / iln, iy / iln, iz / iln
    # Spread axis across knuckles = u x in_dir
    sx_h = uy * iz - uz * iy
    sy_h = uz * ix - ux * iz
    sz_h = ux * iy - uy * ix
    sln = math.sqrt(sx_h * sx_h + sy_h * sy_h + sz_h * sz_h) + 1e-6
    sx_h, sy_h, sz_h = sx_h / sln, sy_h / sln, sz_h / sln

    def hpt(du: float, ds: float, di: float) -> tuple[float, float, float]:
        return (
            wrist[0] + ux * du + sx_h * ds + ix * di,
            wrist[1] + uy * du + sy_h * ds + iy * di,
            wrist[2] + uz * du + sz_h * ds + iz * di,
        )

    # Broad sculpted reptilian palm (~7v wide across knuckles, clearly flaring out from wrist)
    palm_c = hpt(3.8, 0.0, 0.3)
    knuckle_a = hpt(6.6, -3.5, 0.3)
    knuckle_b = hpt(6.6, 3.5, 0.3)
    _add_segment(canvas, wrist, hpt(5.8, -2.5, 0.2), 2.7, 2.3, OPHID_SCALE_PAL, mat=MAT_SCALE, part=part, seed=seed + 15)
    _add_segment(canvas, wrist, hpt(5.8, 2.5, 0.2), 2.7, 2.3, OPHID_SCALE_PAL, mat=MAT_SCALE, part=part, seed=seed + 16)
    _add_segment(canvas, wrist, hpt(6.2, 0.0, 0.2), 2.7, 2.3, OPHID_SCALE_PAL, mat=MAT_SCALE, part=part, seed=seed + 17)
    _add_segment(canvas, knuckle_a, knuckle_b, 2.2, 2.2, OPHID_SCALE_PAL, mat=MAT_SCALE, part=part, seed=seed + 18)
    sl_h, x, y, z = canvas.bbox_slice(
        palm_c[0] - 7.0, palm_c[0] + 7.0,
        palm_c[1] - 7.0, palm_c[1] + 7.0,
        palm_c[2] - 7.0, palm_c[2] + 7.0,
    )
    if sl_h is not None:
        mottled_fill(canvas, sl_h, x, y, z, sd_ellipsoid(x, y, z, palm_c[0], palm_c[1], palm_c[2], 3.8, 3.6, 3.6) <= 0.0, OPHID_SCALE_PAL, mat=MAT_SCALE, part=part, seed=seed + 19)

    claw_col = ["#181c16", "#252b22", "#343b30"]

    if hand_pose == "open":
        # 4 chunky, distinctly splayed clawed fingers (~5-6v long) clearly readable at 1:1 256px
        for idx, s_off in enumerate((-3.6, -1.2, 1.2, 3.6)):
            f_len = 5.4 if idx in (1, 2) else 4.5
            base = hpt(6.4, s_off, 0.2)
            mid = hpt(6.4 + f_len * 0.62, s_off * 1.32, 1.5)
            tip = hpt(6.4 + f_len * 1.18, s_off * 1.50, 3.2)
            claw = hpt(6.4 + f_len * 1.52, s_off * 1.56, 5.4)
            _add_segment(canvas, base, mid, 1.45, 1.22, OPHID_SCALE_PAL, mat=MAT_SCALE, part=part, seed=seed + 20 + idx)
            _add_segment(canvas, mid, tip, 1.18, 0.98, OPHID_SCALE_PAL, mat=MAT_SCALE, part=part, seed=seed + 25 + idx)
            _add_segment(canvas, tip, claw, 0.92, 0.45, claw_col, mat=MAT_LEATHER, part=part, seed=seed + 30 + idx)
        # Bold opposable thumb splayed wide inward/upward with sharp talon
        th_base = hpt(2.6, -3.3 * float(side), 1.3)
        th_mid = hpt(5.2, -6.2 * float(side), 3.4)
        th_claw = hpt(7.2, -7.2 * float(side), 5.6)
        _add_segment(canvas, th_base, th_mid, 1.65, 1.25, OPHID_SCALE_PAL, mat=MAT_SCALE, part=part, seed=seed + 36)
        _add_segment(canvas, th_mid, th_claw, 1.10, 0.48, claw_col, mat=MAT_LEATHER, part=part, seed=seed + 37)
        return hpt(6.8, 0.0, 2.2)
    else:
        # Gripping hand: 4 bold curled fingers wrapping around weapon grip + opposing thumb
        for idx, s_off in enumerate((-3.4, -1.15, 1.15, 3.4)):
            base = hpt(6.4, s_off, 0.3)
            mid = hpt(9.0, s_off * 1.06, 2.8)
            curl = hpt(6.6, s_off * 1.06, 5.8)
            claw = hpt(4.4, s_off * 1.04, 5.2)
            _add_segment(canvas, base, mid, 1.48, 1.25, OPHID_SCALE_PAL, mat=MAT_SCALE, part=part, seed=seed + 40 + idx)
            _add_segment(canvas, mid, curl, 1.20, 1.02, OPHID_SCALE_PAL, mat=MAT_SCALE, part=part, seed=seed + 45 + idx)
            _add_segment(canvas, curl, claw, 0.95, 0.48, claw_col, mat=MAT_LEATHER, part=part, seed=seed + 50 + idx)
        # Opposing gripping thumb locking across the front of the fingers
        th_base = hpt(2.6, -3.2 * float(side), 1.6)
        th_mid = hpt(4.8, -2.0 * float(side), 5.0)
        th_tip = hpt(5.8, 0.8 * float(side), 5.8)
        _add_segment(canvas, th_base, th_mid, 1.68, 1.30, OPHID_SCALE_PAL, mat=MAT_SCALE, part=part, seed=seed + 56)
        _add_segment(canvas, th_mid, th_tip, 1.15, 0.58, claw_col, mat=MAT_LEATHER, part=part, seed=seed + 57)
        return hpt(5.8, 0.0, 3.2)


# -----------------------------------------------------------------------------
# Variant 1: Ophidian Warrior (Ref: ophidian_warrior_ref.jpg)
# -----------------------------------------------------------------------------

def _add_warrior_pauldron(
    canvas: VoxelCanvas,
    side: int,
    shoulder: tuple[float, float, float],
    seed: int = 510,
):
    """Layered brown segmented leather pauldron with collar flange & brass rivets."""
    sx, sy, sz = shoulder
    s = float(side)
    sl, x, y, z = canvas.bbox_slice(
        sx - 12.0, sx + 12.0,
        sy - 11.0, sy + 11.0,
        sz - 12.0, sz + 11.0,
        pad=1.0,
    )
    if sl is None:
        return

    # Raised inner collar flange
    d_col = sd_ellipsoid(x, y, z, sx - s * 3.2, sy, sz + 5.8, 2.2, 6.2, 3.6)
    d_col_in = sd_ellipsoid(x, y, z, sx - s * 4.4, sy, sz + 5.2, 1.8, 5.2, 3.0)
    mottled_fill(canvas, sl, x, y, z, (d_col <= 0.0) & (d_col_in > 0.0), OPHID_ARMOR_PAL, mat=MAT_LEATHER, part=PART_TORSO, seed=seed)

    # 3 overlapping segmented curved brown leather lames
    for idx in range(3):
        z_off = 3.4 - idx * 3.5
        x_off = s * (0.8 + idx * 1.9)
        rx = 6.4 + idx * 0.7
        ry = 7.4 - idx * 0.4
        rz = 3.5
        outer = sd_ellipsoid(x, y, z, sx + x_off, sy, sz + z_off, rx, ry, rz)
        inner = sd_ellipsoid(x, y, z, sx + x_off - s * 1.5, sy, sz + z_off - 1.7, rx - 1.5, ry - 1.5, rz - 0.6)
        shell = (outer <= 0.0) & (inner > 0.0) & (z >= np.float32(sz + z_off - 2.6))
        shell &= (x * np.float32(s)) >= np.float32(abs(sx) - 5.2 + idx * 1.2)
        mottled_fill(canvas, sl, x, y, z, shell, OPHID_ARMOR_PAL, mat=MAT_LEATHER, part=PART_TORSO, scale=(2.8, 2.8, 2.8), seed=seed + idx * 11)

        # Warm beveled edge highlight on each lame bottom lip
        lip = shell & (z <= np.float32(sz + z_off - 1.6))
        canvas.paint_mask(sl, lip, color=hex_to_lin(OPHID_ARMOR_PAL[-1]), mat=MAT_LEATHER, part=PART_TORSO)

        # Brass rivets
        for ry_r in (-3.2, 3.2):
            riv = sd_sphere(x, y, z, sx + x_off + s * (rx * 0.56), sy + ry_r, sz + z_off - 0.6, 0.9) <= 0.0
            canvas.fill_mask(sl, riv, color=hex_to_lin(BRONZE_GOLD_PAL[3]), mat=MAT_BRONZE, part=PART_TORSO)


def _add_warrior_armor_and_gear(
    canvas: VoxelCanvas,
    anchors: dict[str, tuple[float, float, float]],
    elbow_r: tuple[float, float, float],
    wrist_r: tuple[float, float, float],
    elbow_l: tuple[float, float, float],
    wrist_l: tuple[float, float, float],
):
    """Equip Warrior with pauldrons, X-harness with brass ring, bracers, belt, tasset, silver scales & waist sword."""
    sh_r = anchors["shoulder_r"]
    sh_l = anchors["shoulder_l"]
    _add_warrior_pauldron(canvas, -1, sh_r, seed=510)
    _add_warrior_pauldron(canvas, +1, sh_l, seed=525)

    # Crossed leather chest harness straps (front & back) + brass center ring
    ring_c = (0.0, -10.8, 98.5)
    harness_segs = [
        ((-14.5, -7.8, 105.0), ring_c),
        ((14.5, -7.8, 105.0), ring_c),
        (ring_c, (-13.5, -7.2, 89.0)),
        (ring_c, (13.5, -7.2, 89.0)),
        # Side wrap to back
        ((-13.5, -7.2, 89.0), (-11.5, 8.2, 89.0)),
        ((13.5, -7.2, 89.0), (11.5, 8.2, 89.0)),
        ((-14.0, 7.6, 104.0), (11.5, 8.2, 89.0)),
        ((14.0, 7.6, 104.0), (-11.5, 8.2, 89.0)),
    ]
    for idx, (a, b) in enumerate(harness_segs):
        _add_segment(canvas, a, b, 1.55, 1.55, LEATHER_DARK_PAL, mat=MAT_LEATHER, part=PART_TORSO, seed=540 + idx)

    # Hollow brass chest ring at sternum
    sl_r, x, y, z = canvas.bbox_slice(-6.0, 6.0, -14.5, -8.5, 93.0, 104.0)
    if sl_r is not None:
        rad_xz = np.sqrt((x - np.float32(ring_c[0])) ** 2 + (z - np.float32(ring_c[2])) ** 2)
        d_torus = np.sqrt((rad_xz - np.float32(3.1)) ** 2 + (y - np.float32(ring_c[1])) ** 2) - np.float32(1.05)
        mottled_fill(canvas, sl_r, x, y, z, d_torus <= 0.0, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_TORSO, seed=555)

    # Wrapped leather bracer on right forearm (part=4) & wrist guard on left forearm (part=5)
    for t_w in (0.18, 0.34, 0.50, 0.66, 0.80):
        _add_ring_band(canvas, elbow_r, wrist_r, t_w, 4.6 - t_w * 0.8, 1.4, OPHID_ARMOR_PAL, mat=MAT_LEATHER, part=PART_RIGHT_ARM, seed=560 + int(t_w * 10))
    _add_ring_band(canvas, elbow_l, wrist_l, 0.72, 4.1, 2.2, OPHID_ARMOR_PAL, mat=MAT_LEATHER, part=PART_LEFT_ARM, seed=572)

    # Ornate waist belt + golden wave trim + silver buckle + layered leather front tasset + silver scale hip guards
    # Conforms smoothly to the forward-sweeping belly arch (waist center at y=-3.2, curving forward as z drops)
    sl_b, x, y, z = canvas.bbox_slice(-18.0, 18.0, -34.0, 14.0, 38.0, 77.0)
    if sl_b is not None:
        # Wide brown leather waist belt (z = 65..74) shifted to match forward-sweeping waist (y=-3.2)
        d_belt_out = sd_ellipsoid(x, y, z, 0.0, -3.4, 69.5, 13.8, 11.8, 5.4)
        d_belt_in = sd_ellipsoid(x, y, z, 0.0, -3.4, 69.5, 10.8, 8.8, 6.2)
        belt_mask = (d_belt_out <= 0.0) & (d_belt_in > 0.0) & (z >= np.float32(65.0)) & (z <= np.float32(74.2))
        mottled_fill(canvas, sl_b, x, y, z, belt_mask, OPHID_ARMOR_PAL, mat=MAT_LEATHER, part=PART_TORSO, seed=580)

        # Dark leather upper trim band with golden serpentine wave pattern
        trim_band = belt_mask & (z >= np.float32(70.5)) & (z <= np.float32(73.6)) & (y < np.float32(-4.5))
        canvas.paint_mask(sl_b, trim_band, color=hex_to_lin(LEATHER_DARK_PAL[0]), mat=MAT_LEATHER, part=PART_TORSO)
        wave_z = np.float32(72.0) + np.float32(0.85) * np.sin(x * np.float32(0.75))
        gold_wave = trim_band & (np.abs(z - wave_z) < np.float32(0.65))
        canvas.paint_mask(sl_b, gold_wave, color=hex_to_lin(BRONZE_GOLD_PAL[3]), mat=MAT_BRONZE, part=PART_TORSO)

        # Ornate silver triangular front belt clasp
        clasp = (
            (y >= np.float32(-17.0)) & (y <= np.float32(-13.2))
            & (z >= np.float32(61.5)) & (z <= np.float32(67.5))
            & (np.abs(x) <= np.float32(0.8) + (z - np.float32(61.5)) * np.float32(0.78))
        )
        mottled_fill(canvas, sl_b, x, y, z, clasp, SILVER_SCALE_PAL, mat=MAT_IRON, part=PART_TORSO, seed=584)

        # 4 overlapping chevron-pointed brown leather front tasset plates hugging the sweeping belly arch (z = 40..64)
        for idx in range(4):
            z_top = 63.5 - idx * 5.2
            z_bot = z_top - 7.8
            z_mid = 0.5 * (z_top + z_bot)
            # Match sweeping belly front surface: centerline y_c + radius
            t_b = max(0.0, min(1.0, (85.0 - z_mid) / 57.0))
            y_center = -0.6 - 24.5 * (t_b ** 1.55)
            r_belly = 12.2 + 1.8 * t_b
            y_front = y_center - r_belly - 0.6 - idx * 0.25
            half_w = 8.6 - idx * 0.65
            # Chevron tip drops lower at x=0 and curves smoothly forward with lower z
            z_edge = np.float32(z_bot) + np.abs(x) * np.float32(0.48)
            y_surf = np.float32(y_front) + (x ** 2) * np.float32(0.032) - (np.float32(z_mid) - z) * np.float32(0.45)
            plate = (
                (np.abs(x) <= np.float32(half_w))
                & (z <= np.float32(z_top))
                & (z >= z_edge)
                & (np.abs(y - y_surf) <= np.float32(1.55))
            )
            mottled_fill(canvas, sl_b, x, y, z, plate, OPHID_ARMOR_PAL, mat=MAT_LEATHER, part=PART_TORSO, seed=590 + idx)
            # Highlighted bottom chevron rim
            rim = plate & (z <= z_edge + np.float32(1.1))
            canvas.paint_mask(sl_b, rim, color=hex_to_lin(OPHID_ARMOR_PAL[-1]), mat=MAT_LEATHER, part=PART_TORSO)

        # Silver scale hip guards flanking left & right hips along the sweeping arch
        for side in (-1.0, 1.0):
            for row in range(5):
                z_sc = 63.0 - row * 3.4
                t_sc = max(0.0, min(1.0, (85.0 - z_sc) / 57.0))
                y_c_sc = -0.6 - 24.5 * (t_sc ** 1.55)
                for col in range(3):
                    ang = (0.35 + col * 0.34) * side
                    sx_sc = math.sin(ang) * 13.4
                    sy_sc = y_c_sc - math.cos(ang) * 11.8
                    d_sc = sd_ellipsoid(x, y, z, sx_sc, sy_sc, z_sc, 2.0, 1.7, 2.1)
                    mottled_fill(canvas, sl_b, x, y, z, d_sc <= 0.0, SILVER_SCALE_PAL, mat=MAT_IRON, part=PART_TORSO, seed=600 + row * 7 + col)

    # Curved waist sword & dark scabbard tucked across right hip (part=2)
    scab_tip = (-26.0, -8.5, 60.5)
    scab_mid = (-13.5, -13.5, 65.5)
    scab_top = (-3.5, -16.0, 70.0)
    hilt_end = (3.0, -17.2, 74.5)
    _add_segment(canvas, scab_tip, scab_mid, 1.3, 1.7, LEATHER_DARK_PAL, mat=MAT_LEATHER, part=PART_TORSO, seed=620)
    _add_segment(canvas, scab_mid, scab_top, 1.7, 1.9, LEATHER_DARK_PAL, mat=MAT_LEATHER, part=PART_TORSO, seed=621)
    # Bronze chape tip
    _add_segment(canvas, (-27.5, -7.8, 60.0), scab_tip, 0.8, 1.4, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_TORSO, seed=622)
    # Bronze crossguard, leather grip & gold pommel
    _add_segment(canvas, (-5.0, -16.5, 72.5), (-1.5, -15.5, 67.8), 1.2, 1.2, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_TORSO, seed=623)
    _add_segment(canvas, scab_top, hilt_end, 1.35, 1.25, OPHID_ARMOR_PAL, mat=MAT_LEATHER, part=PART_TORSO, seed=624)
    sl_p, x, y, z = canvas.bbox_slice(hilt_end[0] - 3.5, hilt_end[0] + 3.5, hilt_end[1] - 3.5, hilt_end[1] + 3.5, hilt_end[2] - 3.5, hilt_end[2] + 3.5)
    if sl_p is not None:
        mottled_fill(canvas, sl_p, x, y, z, sd_sphere(x, y, z, hilt_end[0], hilt_end[1], hilt_end[2], 1.75) <= 0.0, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_TORSO, seed=625)


def _add_double_ended_spear(
    canvas: VoxelCanvas,
    hand_pos: tuple[float, float, float],
):
    """Double-ended bronze/steel spear/glaive gripped diagonally in right hand (-X, part=4)."""
    # Diagonal angle matching ophidian_warrior_ref.jpg, clearing the forward-sweeping belly arch cleanly
    ux, uy, uz = -0.58, 0.44, 0.68
    ln = math.sqrt(ux * ux + uy * uy + uz * uz)
    ux, uy, uz = ux / ln, uy / ln, uz / ln

    def pt(s: float) -> tuple[float, float, float]:
        return (hand_pos[0] + ux * s, hand_pos[1] + uy * s, hand_pos[2] + uz * s)

    # Dark-wood shaft from s=-36 to s=+34
    _add_segment(canvas, pt(-36.0), pt(34.0), 1.45, 1.45, STAFF_WOOD_PAL, mat=MAT_WOOD, part=PART_RIGHT_ARM, seed=640)
    # Leather grip wrap in hand
    _add_segment(canvas, pt(-6.0), pt(6.0), 1.75, 1.75, LEATHER_DARK_PAL, mat=MAT_LEATHER, part=PART_RIGHT_ARM, seed=641)

    # Both spear/glaive ends: bronze winged collar + sleek double-edged steel/bronze leaf blade
    for sign in (1.0, -1.0):
        base = pt(sign * 34.0)
        collar = pt(sign * 38.5)
        blade_mid = pt(sign * 47.0)
        blade_tip = pt(sign * 60.0)

        # Bronze socket & flared winged lugs
        _add_segment(canvas, base, collar, 1.8, 2.3, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_RIGHT_ARM, seed=645 + int(sign > 0))
        # Perpendicular lug vector
        lx, ly, lz = -uz, 0.0, ux
        lug_a = (collar[0] - lx * 3.0, collar[1], collar[2] - lz * 3.0)
        lug_b = (collar[0] + lx * 3.0, collar[1], collar[2] + lz * 3.0)
        _add_segment(canvas, lug_a, lug_b, 1.1, 1.1, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_RIGHT_ARM, seed=647 + int(sign > 0))

        # Flattened diamond-section glaive blade aligned with winged lugs
        sl, x, y, z = canvas.bbox_slice(
            min(collar[0], blade_tip[0]) - 5.0, max(collar[0], blade_tip[0]) + 5.0,
            min(collar[1], blade_tip[1]) - 5.0, max(collar[1], blade_tip[1]) + 5.0,
            min(collar[2], blade_tip[2]) - 5.0, max(collar[2], blade_tip[2]) + 5.0,
        )
        if sl is None:
            continue
        # Blade thickness normal = normalize(u x lug_axis)
        lln = math.sqrt(lx * lx + ly * ly + lz * lz) + 1e-6
        lux, luy, luz = lx / lln, ly / lln, lz / lln
        nx_b = uy * luz - uz * luy
        ny_b = uz * lux - ux * luz
        nz_b = ux * luy - uy * lux
        nln = math.sqrt(nx_b * nx_b + ny_b * ny_b + nz_b * nz_b) + 1e-6
        nx_b, ny_b, nz_b = nx_b / nln, ny_b / nln, nz_b / nln

        d_b1 = _cap(x, y, z, collar, blade_mid, 2.0, 2.6)
        d_b2 = _cap(x, y, z, blade_mid, blade_tip, 2.6, 0.5)
        d_blade = np.minimum(d_b1, d_b2)
        dist_plane = np.abs(
            (x - np.float32(collar[0])) * np.float32(nx_b)
            + (y - np.float32(collar[1])) * np.float32(ny_b)
            + (z - np.float32(collar[2])) * np.float32(nz_b)
        )
        blade_mask = (d_blade <= 0.0) & (dist_plane <= np.float32(1.15))
        mottled_fill(canvas, sl, x, y, z, blade_mask, SCIMITAR_PAL, mat=MAT_IRON, part=PART_RIGHT_ARM, seed=650 + int(sign > 0))
        # Bronze central fuller ridge
        ridge = (_cap(x, y, z, collar, pt(sign * 52.0), 1.05, 0.45) <= 0.0)
        canvas.fill_mask(sl, ridge, color=hex_to_lin(BRONZE_GOLD_PAL[3]), mat=MAT_BRONZE, part=PART_RIGHT_ARM)


def build_ophidian_warrior() -> VoxelCanvas:
    """Build Tier 1 A 2.0 Ophidian Warrior (faithful to ophidian_warrior_ref.jpg)."""
    canvas = VoxelCanvas.from_bounds(-78.0, 106.0, -58.0, 50.0, 0.0, 168.0)

    _build_coiled_tail(canvas, waist_shift=(0.0, 0.0, 0.0), seed=100)
    anchors = _build_torso(canvas, lean_y=0.0, seed=200)
    _build_head(canvas, anchors["head_base"], fierce_horns=False, seed=300)

    sh_r = anchors["shoulder_r"]
    sh_l = anchors["shoulder_l"]
    # Balanced v2 arm lengths (~50v shoulder-to-wrist) with chunky sculpted reptilian hands
    elbow_r = (-28.5, 2.0, 82.5)
    wrist_r = (-28.5, -14.5, 63.5)
    elbow_l = (29.5, 3.5, 82.5)
    wrist_l = (33.0, -7.5, 60.5)

    grip_r = _build_arm(canvas, sh_r, elbow_r, wrist_r, part=PART_RIGHT_ARM, side=-1, hand_pose="fist", seed=410)
    _build_arm(canvas, sh_l, elbow_l, wrist_l, part=PART_LEFT_ARM, side=+1, hand_pose="open", seed=420)

    _add_warrior_armor_and_gear(canvas, anchors, elbow_r, wrist_r, elbow_l, wrist_l)
    # Grip locked directly inside the curled fingers of the lengthened right hand
    _add_double_ended_spear(canvas, hand_pos=grip_r)

    canvas.clean(passes=1)
    bake_undead_tactile_shading(
        canvas,
        ao_radius=5,
        pocket_strength=0.26,
        underside_strength=0.14,
        top_lift=0.10,
        crevice_tint=(0.82, 0.90, 1.02),
    )
    return canvas


# -----------------------------------------------------------------------------
# Variant 2: Ophidian Slinger (Agile Desert Scout)
# -----------------------------------------------------------------------------

def _add_slinger_gear_and_sling(
    canvas: VoxelCanvas,
    anchors: dict[str, tuple[float, float, float]],
    elbow_r: tuple[float, float, float],
    wrist_r: tuple[float, float, float],
    elbow_l: tuple[float, float, float],
    wrist_l: tuple[float, float, float],
    grip_r: tuple[float, float, float],
):
    """Equip Slinger with asymmetric leather shoulder strap, forearm wraps, stone pouch & taut sling."""
    sh_l = anchors["shoulder_l"]

    # Streamlined single leather shoulder guard on left shoulder (+X) only (right throwing arm unencumbered)
    sl_p, x, y, z = canvas.bbox_slice(
        sh_l[0] - 9.0, sh_l[0] + 10.0,
        sh_l[1] - 9.0, sh_l[1] + 9.0,
        sh_l[2] - 7.0, sh_l[2] + 8.0,
    )
    if sl_p is not None:
        outer = sd_ellipsoid(x, y, z, sh_l[0] + 1.4, sh_l[1], sh_l[2] + 2.4, 6.2, 6.6, 3.6)
        inner = sd_ellipsoid(x, y, z, sh_l[0] + 0.0, sh_l[1], sh_l[2] + 0.8, 4.8, 5.2, 3.0)
        pad = (outer <= 0.0) & (inner > 0.0) & (z >= np.float32(sh_l[2] - 0.5))
        mottled_fill(canvas, sl_p, x, y, z, pad, OPHID_ARMOR_PAL, mat=MAT_LEATHER, part=PART_TORSO, seed=710)

    # Diagonal scout leather bandolier strap from left shoulder to right waist
    strap_pts = [
        (sh_l[0] - 4.0, sh_l[1] - 5.0, sh_l[2] + 1.0),
        (4.0, -12.6, 92.0),
        (-11.5, -11.5, 74.0),
        (-12.5, 5.5, 75.0),
        (5.0, 8.2, 92.0),
        (sh_l[0] - 4.0, sh_l[1] + 5.5, sh_l[2] + 1.0),
    ]
    for i in range(len(strap_pts) - 1):
        _add_segment(canvas, strap_pts[i], strap_pts[i + 1], 1.6, 1.6, SLING_PAL, mat=MAT_LEATHER, part=PART_TORSO, seed=715 + i)

    # Bronze bandolier buckle on chest
    sl_bk, x, y, z = canvas.bbox_slice(-1.0, 9.0, -16.0, -9.0, 88.0, 96.0)
    if sl_bk is not None:
        bk = sd_rounded_box(x, y, z, 4.0, -12.8, 92.0, 2.0, 1.1, 2.0, r=0.4) <= 0.0
        mottled_fill(canvas, sl_bk, x, y, z, bk, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_TORSO, seed=725)

    # Light woven forearm wraps on both arms (stopped before wrist so palm flare & fingers read clearly)
    for t_w in (0.28, 0.48, 0.66):
        _add_ring_band(canvas, elbow_r, wrist_r, t_w, 4.1 - t_w * 0.7, 1.2, SLING_PAL, mat=MAT_RAG, part=PART_RIGHT_ARM, seed=730 + int(t_w * 10))
        _add_ring_band(canvas, elbow_l, wrist_l, t_w, 4.1 - t_w * 0.7, 1.2, SLING_PAL, mat=MAT_RAG, part=PART_LEFT_ARM, seed=740 + int(t_w * 10))

    # Scout waist belt + light desert cloth hip wrap + buckled stone pouch on left hip (+X)
    # Conforms smoothly to forward-sweeping waist (y=-4.2 with Slinger waist_shift wy=-1.0)
    sl_b, x, y, z = canvas.bbox_slice(-17.0, 21.0, -28.0, 12.0, 48.0, 76.0)
    if sl_b is not None:
        d_b_out = sd_ellipsoid(x, y, z, 0.0, -4.2, 69.5, 13.4, 11.4, 3.8)
        d_b_in = sd_ellipsoid(x, y, z, 0.0, -4.2, 69.5, 10.6, 8.8, 4.5)
        belt = (d_b_out <= 0.0) & (d_b_in > 0.0) & (z >= np.float32(66.2)) & (z <= np.float32(72.8))
        mottled_fill(canvas, sl_b, x, y, z, belt, LEATHER_DARK_PAL, mat=MAT_LEATHER, part=PART_TORSO, seed=750)

        # Bronze center belt buckle
        bk2 = sd_rounded_box(x, y, z, 0.0, -15.2, 69.5, 2.4, 1.2, 2.2, r=0.4) <= 0.0
        mottled_fill(canvas, sl_b, x, y, z, bk2, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_TORSO, seed=752)

        # Light asymmetric desert linen waist wrap flap hugging forward-sweeping belly
        y_flap_surf = np.float32(-16.2) + (x ** 2) * np.float32(0.03) - (np.float32(66.5) - z) * np.float32(0.45)
        flap = (
            (x >= np.float32(-6.0)) & (x <= np.float32(9.5))
            & (z >= np.float32(52.0) + np.abs(x - np.float32(2.0)) * np.float32(0.5))
            & (z <= np.float32(66.5))
            & (np.abs(y - y_flap_surf) <= np.float32(1.3))
        )
        mottled_fill(canvas, sl_b, x, y, z, flap, SAND_TUNIC_PAL, mat=MAT_RAG, part=PART_TORSO, seed=755)

        # Plump leather ammo pouch on left hip (+X) with desert stones peeking out
        d_pouch = sd_ellipsoid(x, y, z, 12.8, -8.5, 63.5, 4.2, 4.4, 5.2)
        mottled_fill(canvas, sl_b, x, y, z, d_pouch <= 0.0, OPHID_ARMOR_PAL, mat=MAT_LEATHER, part=PART_TORSO, seed=760)
        # Pouch flap lip
        d_flap = sd_ellipsoid(x, y, z, 13.6, -9.1, 66.8, 3.8, 3.8, 1.8)
        mottled_fill(canvas, sl_b, x, y, z, d_flap <= 0.0, LEATHER_DARK_PAL, mat=MAT_LEATHER, part=PART_TORSO, seed=762)
        # Two smooth sling stones peeking from top of pouch
        for st_c in ((12.4, -7.3, 68.2), (13.6, -9.8, 67.8)):
            st = sd_sphere(x, y, z, st_c[0], st_c[1], st_c[2], 1.85) <= 0.0
            mottled_fill(canvas, sl_b, x, y, z, st, STONE_PAL, mat=MAT_LEATHER, part=PART_TORSO, seed=765)

    # Taut woven leather sling gripped inside right hand (-X, part=4) with loaded throwing stone
    hand = grip_r
    pouch_c = (hand[0] - 11.0, hand[1] - 6.0, hand[2] - 26.0)

    # Twin taut braided cords bowing slightly apart into the leather cradle
    cord_a_mid = (0.5 * (hand[0] + pouch_c[0]) - 2.6, 0.5 * (hand[1] + pouch_c[1]) - 1.8, 0.5 * (hand[2] + pouch_c[2]))
    cord_b_mid = (0.5 * (hand[0] + pouch_c[0]) + 2.4, 0.5 * (hand[1] + pouch_c[1]) + 1.8, 0.5 * (hand[2] + pouch_c[2]))
    _add_segment(canvas, hand, cord_a_mid, 1.05, 0.95, SLING_PAL, mat=MAT_LEATHER, part=PART_RIGHT_ARM, seed=770)
    _add_segment(canvas, cord_a_mid, (pouch_c[0] - 2.2, pouch_c[1] - 1.0, pouch_c[2] + 2.0), 0.95, 1.0, SLING_PAL, mat=MAT_LEATHER, part=PART_RIGHT_ARM, seed=771)
    _add_segment(canvas, hand, cord_b_mid, 1.05, 0.95, SLING_PAL, mat=MAT_LEATHER, part=PART_RIGHT_ARM, seed=772)
    _add_segment(canvas, cord_b_mid, (pouch_c[0] + 2.2, pouch_c[1] + 1.0, pouch_c[2] + 2.0), 0.95, 1.0, SLING_PAL, mat=MAT_LEATHER, part=PART_RIGHT_ARM, seed=773)

    # Leather sling cradle + chunky loaded stone
    sl_s, x, y, z = canvas.bbox_slice(
        pouch_c[0] - 7.0, pouch_c[0] + 7.0,
        pouch_c[1] - 7.0, pouch_c[1] + 7.0,
        pouch_c[2] - 7.0, pouch_c[2] + 7.0,
    )
    if sl_s is not None:
        d_cup = sd_ellipsoid(x, y, z, pouch_c[0], pouch_c[1], pouch_c[2] - 1.0, 4.4, 3.6, 3.4)
        d_cup_in = sd_ellipsoid(x, y, z, pouch_c[0], pouch_c[1], pouch_c[2] + 0.8, 3.3, 2.8, 2.8)
        cup = (d_cup <= 0.0) & (d_cup_in > 0.0)
        mottled_fill(canvas, sl_s, x, y, z, cup, OPHID_ARMOR_PAL, mat=MAT_LEATHER, part=PART_RIGHT_ARM, seed=776)

        # Loaded desert river stone nestled in cradle
        d_stone = sd_ellipsoid(x, y, z, pouch_c[0], pouch_c[1], pouch_c[2] + 0.6, 3.1, 2.8, 2.7)
        mottled_fill(canvas, sl_s, x, y, z, d_stone <= 0.0, STONE_PAL, mat=MAT_LEATHER, part=PART_RIGHT_ARM, seed=779)


def build_ophidian_slinger() -> VoxelCanvas:
    """Build Tier 1 A 2.0 Ophidian Slinger (agile forward-leaning desert scout)."""
    canvas = VoxelCanvas.from_bounds(-78.0, 106.0, -62.0, 50.0, 0.0, 168.0)

    _build_coiled_tail(canvas, waist_shift=(0.0, -1.0, 0.0), seed=120)
    # Athletic forward-leaning stance
    anchors = _build_torso(canvas, lean_y=-4.0, seed=220)
    _build_head(canvas, anchors["head_base"], fierce_horns=False, seed=320)

    sh_r = anchors["shoulder_r"]
    sh_l = anchors["shoulder_l"]
    # Relaxed natural combat posture tucked close to torso (matching Warrior, ~47v shoulder-to-wrist)
    elbow_r = (-28.5, -1.0, 83.5)
    wrist_r = (-31.0, -14.0, 64.5)
    elbow_l = (28.5, -0.5, 83.5)
    wrist_l = (30.5, -12.0, 63.0)

    grip_r = _build_arm(canvas, sh_r, elbow_r, wrist_r, part=PART_RIGHT_ARM, side=-1, hand_pose="fist", seed=430)
    _build_arm(canvas, sh_l, elbow_l, wrist_l, part=PART_LEFT_ARM, side=+1, hand_pose="open", seed=440)

    _add_slinger_gear_and_sling(canvas, anchors, elbow_r, wrist_r, elbow_l, wrist_l, grip_r)

    canvas.clean(passes=1)
    bake_undead_tactile_shading(
        canvas,
        ao_radius=5,
        pocket_strength=0.26,
        underside_strength=0.14,
        top_lift=0.10,
        crevice_tint=(0.82, 0.90, 1.02),
    )
    return canvas


# -----------------------------------------------------------------------------
# Variant 3: Ophidian Shaman (Crimson/Gold Mystic from ophidian_ornate_ref.jpg)
# -----------------------------------------------------------------------------

def _add_shaman_ornaments_and_staff(
    canvas: VoxelCanvas,
    anchors: dict[str, tuple[float, float, float]],
    sh_r: tuple[float, float, float],
    elbow_r: tuple[float, float, float],
    wrist_r: tuple[float, float, float],
    sh_l: tuple[float, float, float],
    elbow_l: tuple[float, float, float],
    wrist_l: tuple[float, float, float],
    grip_r: tuple[float, float, float],
    palm_l: tuple[float, float, float],
):
    """Equip Shaman with ornate gold/emerald collar, tattered crimson sash, gold armlets & serpent venom staff."""
    # 1. Ornate gold/bronze collar necklace with glowing emerald gem at sternum (part=2)
    sl_n, x, y, z = canvas.bbox_slice(-16.0, 16.0, -17.0, 12.0, 94.0, 114.0)
    if sl_n is not None:
        # Crescent pectoral collar sweeping around neck base & upper chest
        d_col_out = sd_ellipsoid(x, y, z, 0.0, -2.8, 105.0, 14.6, 11.0, 6.2)
        d_col_in = sd_ellipsoid(x, y, z, 0.0, -1.8, 107.2, 9.6, 8.0, 5.4)
        # Drop slightly lower in front (-Y) like an Egyptian/desert pectoral
        z_floor = np.where(y < np.float32(-3.0), np.float32(99.5) + np.abs(x) * np.float32(0.35), np.float32(103.5))
        collar = (d_col_out <= 0.0) & (d_col_in > 0.0) & (z >= z_floor) & (z <= np.float32(110.5))
        mottled_fill(canvas, sl_n, x, y, z, collar, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_TORSO, seed=810)

        # Tiered embossed gold rim beads along front collar edge
        rim = collar & (z <= z_floor + np.float32(1.2)) & (y < np.float32(-3.0))
        canvas.paint_mask(sl_n, rim, color=hex_to_lin(BRONZE_GOLD_PAL[-1]), mat=MAT_BRONZE, part=PART_TORSO)

        # Gold bezel + faceted glowing emerald gem at center chest
        bezel = sd_ellipsoid(x, y, z, 0.0, -11.8, 100.8, 3.0, 1.8, 3.4) <= 0.0
        mottled_fill(canvas, sl_n, x, y, z, bezel, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_TORSO, seed=812)
        gem = sd_ellipsoid(x, y, z, 0.0, -12.8, 100.8, 1.9, 1.3, 2.3) <= 0.0
        mottled_fill(canvas, sl_n, x, y, z, gem, SCORP_VENOM_PAL[1:], mat=MAT_VENOM, part=PART_TORSO, seed=814)

    # 2. Gold bicep armlets & wrapped leather/gold forearms (part=4 and part=5)
    _add_ring_band(canvas, sh_r, elbow_r, 0.45, 5.4, 2.1, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_RIGHT_ARM, seed=820)
    _add_ring_band(canvas, sh_l, elbow_l, 0.45, 5.4, 2.1, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_LEFT_ARM, seed=821)
    for t_w in (0.24, 0.46, 0.66):
        _add_ring_band(canvas, elbow_r, wrist_r, t_w, 4.3 - t_w * 0.7, 1.4, OPHID_ARMOR_PAL, mat=MAT_LEATHER, part=PART_RIGHT_ARM, seed=824)
        _add_ring_band(canvas, elbow_l, wrist_l, t_w, 4.3 - t_w * 0.7, 1.4, OPHID_ARMOR_PAL, mat=MAT_LEATHER, part=PART_LEFT_ARM, seed=825)
    # Sleek gold wrist cuffs
    _add_ring_band(canvas, elbow_r, wrist_r, 0.78, 3.7, 1.1, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_RIGHT_ARM, seed=828)
    _add_ring_band(canvas, elbow_l, wrist_l, 0.78, 3.7, 1.1, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_LEFT_ARM, seed=829)

    # 3. Tattered crimson waist sash + ornate diamond gold clasp + hanging crimson cloth panels (part=2)
    # Conforms smoothly to forward-sweeping belly arch
    sl_s, x, y, z = canvas.bbox_slice(-18.0, 18.0, -34.0, 14.0, 34.0, 77.0)
    if sl_s is not None:
        # Wrapped crimson waist sash (shifted to waist y=-3.4)
        d_s_out = sd_ellipsoid(x, y, z, 0.0, -3.4, 69.5, 13.8, 11.8, 5.4)
        d_s_in = sd_ellipsoid(x, y, z, 0.0, -3.4, 69.5, 10.8, 8.8, 6.2)
        sash = (d_s_out <= 0.0) & (d_s_in > 0.0) & (z >= np.float32(64.5)) & (z <= np.float32(74.2))
        mottled_fill(canvas, sl_s, x, y, z, sash, CRIMSON_SASH_PAL, mat=MAT_RAG, part=PART_TORSO, seed=830)

        # Gold cord trim wrapping waist sash
        cord = sash & (np.abs(z - np.float32(72.6)) < np.float32(0.75))
        canvas.paint_mask(sl_s, cord, color=hex_to_lin(BRONZE_GOLD_PAL[3]), mat=MAT_BRONZE, part=PART_TORSO)

        # Ornate diamond-shaped gold belt buckle (matching ophidian_ornate_ref.jpg)
        dx_c = np.abs(x)
        dz_c = np.abs(z - np.float32(67.8))
        diamond = (
            (dx_c * np.float32(0.85) + dz_c <= np.float32(4.6))
            & (y >= np.float32(-17.4)) & (y <= np.float32(-13.4))
        )
        mottled_fill(canvas, sl_s, x, y, z, diamond, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_TORSO, seed=834)

        # Tattered crimson front & side loincloth/sash tails cascading down the sweeping belly arch
        n_tat = value_noise_3d(x, y, z, scale=(2.5, 2.5, 4.5), seed=838)
        z_tatter_front = np.float32(38.0) + np.abs(x) * np.float32(0.9) + (n_tat - np.float32(0.5)) * np.float32(7.0)
        y_front_surf = np.float32(-15.8) + (x ** 2) * np.float32(0.032) - (np.float32(65.0) - z) * np.float32(0.50)
        front_tail = (
            (np.abs(x) <= np.float32(9.2))
            & (z <= np.float32(65.0))
            & (z >= z_tatter_front)
            & (np.abs(y - y_front_surf) <= np.float32(1.5))
        )
        mottled_fill(canvas, sl_s, x, y, z, front_tail, CRIMSON_SASH_PAL, mat=MAT_RAG, part=PART_TORSO, seed=840)

        # Secondary billowing crimson side drape on left hip (+X)
        z_tatter_side = np.float32(42.0) + (n_tat - np.float32(0.5)) * np.float32(6.5)
        side_tail = (
            (x >= np.float32(8.0)) & (x <= np.float32(15.5))
            & (y >= np.float32(-18.0)) & (y <= np.float32(-1.0))
            & (z <= np.float32(65.5)) & (z >= z_tatter_side)
            & (np.abs((x - np.float32(12.4)) - (np.float32(65.5) - z) * np.float32(0.08)) <= np.float32(1.6))
        )
        mottled_fill(canvas, sl_s, x, y, z, side_tail, CRIMSON_SASH_PAL, mat=MAT_RAG, part=PART_TORSO, seed=844)

        # Small reagent pouch on right hip (-X)
        pouch = sd_ellipsoid(x, y, z, -12.6, -7.2, 63.0, 3.2, 3.6, 4.2) <= 0.0
        mottled_fill(canvas, sl_s, x, y, z, pouch, OPHID_ARMOR_PAL, mat=MAT_LEATHER, part=PART_TORSO, seed=848)

    # 4. Gnarled dark-wood & bronze serpent-headed staff with glowing emerald-venom orb (part=4)
    # Planted solidly on Z = 0 outside front coil, rising cleanly through right hand (grip_r) to crown at Z=166
    gx, gy, gz = grip_r
    base_x, base_y = gx - 8.5, gy - 5.5
    neck_x, neck_y, neck_z = gx + 3.0, gy + 0.5, 145.0
    staff_ctrl = [
        (base_x,                     base_y,                     0.5,        2.2),
        (base_x + 1.5,               base_y + 0.5,               34.0,       2.0),
        (base_x + 3.2,               base_y + 1.2,               68.0,       1.95),
        (gx,                         gy,                         gz,         1.95),  # Gripped firmly inside right hand
        (0.5 * (gx + neck_x) - 0.5,  0.5 * (gy + neck_y) + 0.4,  122.0,      2.05),
        (neck_x,                     neck_y,                     neck_z,     2.3),   # Neck of serpent crown
    ]
    staff_chain = _catmull_rom_chain(staff_ctrl, samples_per_seg=4)
    for i in range(len(staff_chain) - 1):
        a = staff_chain[i][:3]
        b = staff_chain[i + 1][:3]
        _add_segment(canvas, a, b, staff_chain[i][3], staff_chain[i + 1][3], STAFF_WOOD_PAL, mat=MAT_WOOD, part=PART_RIGHT_ARM, seed=860 + i)

    # Bronze ferrule at ground base & decorative bronze rings + crimson wrap along shaft
    _add_segment(canvas, (base_x, base_y, 0.5), (base_x + 0.3, base_y + 0.1, 7.5), 2.4, 2.2, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_RIGHT_ARM, seed=875)
    _add_segment(canvas, (gx - 0.4, gy - 0.1, gz - 7.0), (gx + 0.5, gy + 0.1, gz + 8.0), 2.25, 2.25, CRIMSON_SASH_PAL, mat=MAT_RAG, part=PART_RIGHT_ARM, seed=876)
    for rz_ring in (64.0, gz + 9.0, 138.0):
        t_r = rz_ring / neck_z
        rx_r = base_x + (neck_x - base_x) * t_r
        ry_r = base_y + (neck_y - base_y) * t_r
        _add_segment(canvas, (rx_r, ry_r, rz_ring - 1.2), (rx_r, ry_r, rz_ring + 1.2), 2.65, 2.65, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_RIGHT_ARM, seed=878)

    # Ornate bronze serpent-head cradle curling around the glowing emerald-venom orb (Z = 145..167)
    orb_c = (neck_x + 0.2, neck_y, neck_z + 11.5)
    serp_ctrl = [
        (neck_x,        neck_y,        neck_z,        2.4),
        (neck_x + 5.8,  neck_y,        neck_z + 4.5,  2.2),
        (neck_x + 7.8,  neck_y,        neck_z + 12.0, 2.3),
        (neck_x + 5.2,  neck_y,        neck_z + 19.0, 2.6),
        (neck_x - 0.3,  neck_y - 0.6,  neck_z + 20.5, 2.8),  # Serpent head arching over orb
        (neck_x - 5.0,  neck_y - 1.4,  neck_z + 17.8, 1.8),  # Upper fanged snout pointing toward orb
    ]
    serp_chain = _catmull_rom_chain(serp_ctrl, samples_per_seg=3)
    for i in range(len(serp_chain) - 1):
        _add_segment(
            canvas,
            serp_chain[i][:3], serp_chain[i + 1][:3],
            serp_chain[i][3], serp_chain[i + 1][3],
            BRONZE_GOLD_PAL,
            mat=MAT_BRONZE,
            part=PART_RIGHT_ARM,
            seed=882 + i,
        )
    # Counter-balancing lower bronze claw/fang cradle on opposite side of orb
    _add_segment(canvas, (neck_x, neck_y, neck_z), (neck_x - 6.0, neck_y, neck_z + 5.0), 2.1, 1.6, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_RIGHT_ARM, seed=892)
    _add_segment(canvas, (neck_x - 6.0, neck_y, neck_z + 5.0), (neck_x - 6.8, neck_y, neck_z + 11.0), 1.6, 0.9, BRONZE_GOLD_PAL, mat=MAT_BRONZE, part=PART_RIGHT_ARM, seed=893)

    # Glowing emerald-venom orb floating inside the bronze serpent head (MAT_VENOM)
    sl_o, x, y, z = canvas.bbox_slice(
        orb_c[0] - 6.5, orb_c[0] + 6.5,
        orb_c[1] - 6.5, orb_c[1] + 6.5,
        orb_c[2] - 6.5, orb_c[2] + 6.5,
    )
    if sl_o is not None:
        d_orb = sd_sphere(x, y, z, orb_c[0], orb_c[1], orb_c[2], 4.7)
        mottled_fill(canvas, sl_o, x, y, z, d_orb <= 0.0, SCORP_VENOM_PAL, mat=MAT_VENOM, part=PART_RIGHT_ARM, scale=(2.4, 2.4, 2.4), seed=895)
        core = sd_sphere(x, y, z, orb_c[0], orb_c[1] - 1.2, orb_c[2] + 1.0, 2.5) <= 0.0
        canvas.paint_mask(sl_o, core, color=hex_to_lin(SCORP_VENOM_PAL[-1]), mat=MAT_VENOM, part=PART_RIGHT_ARM)

    # Subtle glowing emerald-venom spell wisp hovering over the raised clawed left hand (part=5)
    wisp_c = (palm_l[0] - 0.5, palm_l[1] - 2.0, palm_l[2] + 6.5)
    sl_w, x, y, z = canvas.bbox_slice(
        wisp_c[0] - 5.0, wisp_c[0] + 5.0,
        wisp_c[1] - 5.0, wisp_c[1] + 5.0,
        wisp_c[2] - 5.0, wisp_c[2] + 5.5,
    )
    if sl_w is not None:
        d_w = sd_ellipsoid(x, y, z, wisp_c[0], wisp_c[1], wisp_c[2], 2.7, 2.7, 3.6)
        mottled_fill(canvas, sl_w, x, y, z, d_w <= 0.0, SCORP_VENOM_PAL[1:], mat=MAT_VENOM, part=PART_LEFT_ARM, seed=898)


def build_ophidian_shaman() -> VoxelCanvas:
    """Build Tier 1 A 2.0 Ophidian Shaman (crimson/gold mystic with emerald-venom serpent staff)."""
    canvas = VoxelCanvas.from_bounds(-76.0, 106.0, -58.0, 50.0, 0.0, 174.0)

    _build_coiled_tail(canvas, waist_shift=(0.0, 0.0, 0.0), seed=140)
    anchors = _build_torso(canvas, lean_y=-1.0, seed=240)
    _build_head(canvas, anchors["head_base"], fierce_horns=True, seed=340)

    sh_r = anchors["shoulder_r"]
    sh_l = anchors["shoulder_l"]
    # Balanced v2 arm lengths (~45-46v shoulder-to-wrist) with chunky sculpted reptilian hands
    elbow_r = (-31.0, 2.0, 84.5)
    wrist_r = (-34.5, -16.5, 95.5)
    elbow_l = (30.0, -3.0, 85.0)
    wrist_l = (31.0, -19.5, 99.5)

    grip_r = _build_arm(canvas, sh_r, elbow_r, wrist_r, part=PART_RIGHT_ARM, side=-1, hand_pose="fist", seed=450)
    palm_l = _build_arm(canvas, sh_l, elbow_l, wrist_l, part=PART_LEFT_ARM, side=+1, hand_pose="open", seed=460)

    _add_shaman_ornaments_and_staff(canvas, anchors, sh_r, elbow_r, wrist_r, sh_l, elbow_l, wrist_l, grip_r, palm_l)

    canvas.clean(passes=1)
    bake_undead_tactile_shading(
        canvas,
        ao_radius=5,
        pocket_strength=0.26,
        underside_strength=0.14,
        top_lift=0.10,
        crevice_tint=(0.82, 0.90, 1.02),
    )
    return canvas


if __name__ == "__main__":
    for name, fn in [
        ("ophidian_warrior", build_ophidian_warrior),
        ("ophidian_slinger", build_ophidian_slinger),
        ("ophidian_shaman", build_ophidian_shaman),
    ]:
        c = fn()
        st = c.stats()
        bb = st["bbox_voxels"]
        print(
            f"{name}: canvas={c.shape}, solid={st['solid_voxels']}, exposed={st['exposed_voxels']}, "
            f"height={bb['height_v']}v ({bb['height_v'] * VOX_SIZE:.3f}u), "
            f"width={bb['width_v']}v ({bb['width_v'] * VOX_SIZE:.3f}u), "
            f"zmin={bb['zmin']:.1f}, zmax={bb['zmax']:.1f}, "
            f"parts={st['part_counts']}, mats={st['mat_counts']}"
        )
