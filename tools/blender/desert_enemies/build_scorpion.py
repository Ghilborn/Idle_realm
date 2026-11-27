"""Giant Scorpion — Tier 1 A 2.0 Procedural Voxel Model (Desert Enemies).

Target world scale (VOX_SIZE = 0.012u/vox; Hero = 1.65u / 138v):
  - Height at arching tail / venom gland crest: ~1.30u (~108v)
  - Nose-to-tail length (pincer tips to rear tail arch): ~1.90u (~158v)
  - Pincer / leg spread width: ~1.44u (~120v)
  - Fits cleanly inside a 256x256 A 2.0 frame with anchor=(128, 196)

Coordinate Contract:
  - -Y: front facing viewer
  - +Y: back
  - +X: anatomical left (viewer's right in front view)
  - -X: anatomical right (viewer's left in front view)
  - +Z: up (Z = 0 ground plane)

Part IDs (animation-ready):
  1 = body (prosoma, 7 segmented carapace tergites, ochre belly, eyes, chelicerae)
  2 = left_pincer (+X pedipalp & serrated crusher claw)
  3 = right_pincer (-X pedipalp & serrated crusher claw)
  4 = tail (5-segment arching metasoma, bulbous venom gland, glowing emerald stinger)
  5 = left_legs (4 articulated arachnid legs on +X, grounded at Z = 0)
  6 = right_legs (4 articulated arachnid legs on -X, grounded at Z = 0)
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
    VoxelCanvas,
    VOX_SIZE,
    MAT_CHITIN,
    MAT_EYE,
    MAT_VENOM,
    SCORP_CARAPACE_PAL,
    SCORP_JOINT_PAL,
    SCORP_BELLY_PAL,
    SCORP_VENOM_PAL,
    hex_to_lin,
    smin,
    smax,
    sd_sphere,
    sd_ellipsoid,
    sd_rotated_ellipsoid,
    sd_capsule,
    sd_tapered_capsule,
    sd_elliptic_capsule,
    sd_curved_tuft,
    mottled_fill,
)
from meadow_undead.humanoids.undead_common import (
    bake_undead_tactile_shading,
)

# Canonical animation part IDs
PART_BODY = 1
PART_LEFT_PINCER = 2
PART_RIGHT_PINCER = 3
PART_TAIL = 4
PART_LEFT_LEGS = 5
PART_RIGHT_LEGS = 6

# Warm burnt-amber highlight palette for raised dorsal keels & plate bevel rims
_AMBER_RIDGE_PAL = ["#472916", "#63381c", "#824b24", "#9e5e2e"]
# Dark obsidian chitin for sharp claw tips, spines & stinger base
_OBSIDIAN_PAL = ["#120c09", "#1c130e", "#2b1b12", "#3d2517"]


# -----------------------------------------------------------------------------
# Local Geometry Helpers
# -----------------------------------------------------------------------------

def _add_armored_limb_segment(
    canvas: VoxelCanvas,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    r0: float,
    r1: float,
    part: int,
    pal: list[str] = SCORP_CARAPACE_PAL,
    joint_pal: list[str] = SCORP_JOINT_PAL,
    seed: int = 10,
    dorsal_ridge: float = 0.0,
    joint_cap_a: bool = True,
    joint_cap_b: bool = False,
    clip_ground: bool = False,
):
    """Sculpt a segmented chitinous limb tube with optional dorsal ridge & joint rings."""
    rmax = max(r0, r1) + dorsal_ridge + 2.5
    lo = np.minimum(p0, p1) - rmax
    hi = np.maximum(p0, p1) + rmax
    z_lo = max(0.0, float(lo[2])) if clip_ground else float(lo[2])
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], z_lo, hi[2], pad=1.0)
    if sl is None:
        return

    ax, ay, az = p0
    bx, by, bz = p1
    d = sd_tapered_capsule(x, y, z, ax, ay, az, bx, by, bz, r0, r1)

    if dorsal_ridge > 0.05:
        d_ridge = sd_tapered_capsule(
            x, y, z,
            ax, ay, az + r0 * 0.65,
            bx, by, bz + r1 * 0.65,
            r0 * 0.42 + dorsal_ridge * 0.35,
            r1 * 0.42 + dorsal_ridge * 0.35,
        )
        d = smin(d, d_ridge, k=0.9)

    mask = d <= 0.0
    if clip_ground:
        mask = mask & (z >= np.float32(0.0))

    mottled_fill(
        canvas, sl, x, y, z, mask, pal,
        mat=MAT_CHITIN, part=part,
        scale=(2.8, 2.8, 2.8), seed=seed,
        z_grad=0.012, z_ref=22.0,
    )

    if joint_cap_a:
        dj = sd_sphere(x, y, z, ax, ay, az, r0 * 1.12)
        mj = dj <= 0.0
        if clip_ground:
            mj = mj & (z >= np.float32(0.0))
        mottled_fill(
            canvas, sl, x, y, z, mj, joint_pal,
            mat=MAT_CHITIN, part=part,
            scale=(2.2, 2.2, 2.2), seed=seed + 31,
        )

    if joint_cap_b:
        dj = sd_sphere(x, y, z, bx, by, bz, r1 * 1.14)
        mj = dj <= 0.0
        if clip_ground:
            mj = mj & (z >= np.float32(0.0))
        mottled_fill(
            canvas, sl, x, y, z, mj, joint_pal,
            mat=MAT_CHITIN, part=part,
            scale=(2.2, 2.2, 2.2), seed=seed + 53,
        )


def _add_spine(
    canvas: VoxelCanvas,
    base: tuple[float, float, float],
    tip: tuple[float, float, float],
    r_base: float,
    r_tip: float,
    part: int,
    pal: list[str] = _AMBER_RIDGE_PAL,
    seed: int = 77,
):
    """Add a sharp chitinous spur or ridge tooth."""
    rmax = max(r_base, r_tip) + 2.0
    lo = np.minimum(base, tip) - rmax
    hi = np.maximum(base, tip) + rmax
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return
    d = sd_tapered_capsule(x, y, z, base[0], base[1], base[2], tip[0], tip[1], tip[2], r_base, r_tip)
    mottled_fill(canvas, sl, x, y, z, d <= 0.0, pal, mat=MAT_CHITIN, part=part, scale=(2.0, 2.0, 2.0), seed=seed)


# -----------------------------------------------------------------------------
# 1. Body: Ventral Belly, Prosoma, 7 Segmented Carapace Plates, Eyes & Jaws
# -----------------------------------------------------------------------------

def _build_body(canvas: VoxelCanvas):
    # A. Sandy-ochre ventral belly & lateral pleural flanks (soft under-armor)
    sl, x, y, z = canvas.bbox_slice(-26.0, 26.0, -37.0, 42.0, 12.0, 32.0, pad=1.5)
    if sl is not None:
        belly_main = sd_ellipsoid(x, y, z, 0.0, 1.0, 20.5, 20.5, 32.0, 7.6)
        belly_front = sd_ellipsoid(x, y, z, 0.0, -21.0, 20.8, 16.5, 13.0, 6.4)
        belly_rear = sd_ellipsoid(x, y, z, 0.0, 27.0, 22.8, 12.0, 12.5, 6.2)
        d_belly = smin(smin(belly_main, belly_front, k=4.0), belly_rear, k=4.0)
        # Flatten bottom ventral sternite plane slightly around Z=14.5
        d_belly = smax(d_belly, np.float32(14.5) - z, k=1.2)
        # Subtle transverse ventral sternite grooves
        groove = np.sin(y * np.float32(0.65)) * np.float32(0.45)
        d_belly = d_belly + np.where(z < np.float32(19.5), groove, np.float32(0.0))

        mottled_fill(
            canvas, sl, x, y, z, d_belly <= 0.0,
            SCORP_BELLY_PAL, mat=MAT_CHITIN, part=PART_BODY,
            scale=(3.5, 3.5, 3.0), seed=101,
            z_grad=-0.015, z_ref=20.0,
        )

        # Lateral dark-amber pleural band (recessed membrane between tergites & belly)
        d_flank = sd_ellipsoid(x, y, z, 0.0, 3.0, 24.5, 22.2, 33.5, 5.2)
        flank_mask = (d_flank <= 0.0) & (z >= np.float32(20.5)) & (z <= np.float32(28.5))
        mottled_fill(
            canvas, sl, x, y, z, flank_mask,
            SCORP_JOINT_PAL, mat=MAT_CHITIN, part=PART_BODY,
            scale=(2.8, 3.2, 2.4), seed=107,
        )

    # B. Pectines (comb-like ventral sensory organs tucked under front-mid belly)
    for sx in (1.0, -1.0):
        _add_armored_limb_segment(
            canvas,
            (sx * 4.0, -10.0, 15.0),
            (sx * 14.5, -5.0, 14.2),
            1.6, 1.1,
            part=PART_BODY, pal=SCORP_BELLY_PAL, joint_pal=SCORP_BELLY_PAL,
            seed=112 + int(sx > 0), joint_cap_a=False,
        )

    # C. Cephalothorax / Prosoma (heavy armored head shield)
    sl, x, y, z = canvas.bbox_slice(-26.0, 26.0, -40.0, -4.0, 18.0, 44.0, pad=1.5)
    if sl is not None:
        pros_main = sd_rotated_ellipsoid(x, y, z, 0.0, -21.5, 27.5, 20.5, 14.5, 9.2, rot=(-10.0, 0.0, 0.0))
        pros_snout = sd_rotated_ellipsoid(x, y, z, 0.0, -30.0, 25.0, 14.5, 8.2, 6.2, rot=(-14.0, 0.0, 0.0))
        d_pros = smin(pros_main, pros_snout, k=3.5)

        # Carve distinct anterior median frontal notch
        notch = sd_ellipsoid(x, y, z, 0.0, -37.2, 26.5, 3.4, 3.2, 5.5)
        d_pros = smax(d_pros, -notch, k=0.8)

        # Keep lower hollow clear above chelicerae/mouth
        d_pros = smax(d_pros, np.float32(21.0) - z, k=1.2)

        # Raised ocular tubercle & twin brow carinae (superciliary ridges)
        brow_l = sd_tapered_capsule(x, y, z, 2.2, -31.0, 29.5, 3.2, -16.0, 35.8, 1.8, 2.4)
        brow_r = sd_tapered_capsule(x, y, z, -2.2, -31.0, 29.5, -3.2, -16.0, 35.8, 1.8, 2.4)
        ocular_mound = sd_ellipsoid(x, y, z, 0.0, -22.5, 34.8, 5.6, 5.8, 3.2)
        d_pros = smin(d_pros, ocular_mound, k=1.8)
        d_pros = smin(d_pros, np.minimum(brow_l, brow_r), k=1.2)

        # Lateral armored cheek flanges
        flange_l = sd_tapered_capsule(x, y, z, 13.0, -31.5, 25.8, 20.5, -12.0, 28.5, 2.4, 3.2)
        flange_r = sd_tapered_capsule(x, y, z, -13.0, -31.5, 25.8, -20.5, -12.0, 28.5, 2.4, 3.2)
        d_pros = smin(d_pros, np.minimum(flange_l, flange_r), k=1.4)

        mottled_fill(
            canvas, sl, x, y, z, d_pros <= 0.0,
            SCORP_CARAPACE_PAL, mat=MAT_CHITIN, part=PART_BODY,
            scale=(3.2, 3.2, 2.8), seed=120,
            z_grad=0.025, z_ref=28.0,
        )

        # Warm burnt-amber highlight along brow carinae & lateral cheek ridges
        ridge_mask = (np.minimum(brow_l, brow_r) <= 0.25) | (
            (np.minimum(flange_l, flange_r) <= 0.2) & (z >= np.float32(27.0))
        )
        mottled_fill(
            canvas, sl, x, y, z, ridge_mask,
            _AMBER_RIDGE_PAL, mat=MAT_CHITIN, part=PART_BODY,
            scale=(2.4, 2.4, 2.4), seed=125,
        )

    # D. Dark glossy predator eyes (2 large median eyes + 2x3 lateral eyes)
    col_eye_dark = hex_to_lin("#120d0b")
    col_eye_glint = hex_to_lin("#d97b24")
    sl, x, y, z = canvas.bbox_slice(-18.0, 18.0, -36.0, -18.0, 26.0, 40.0, pad=1.0)
    if sl is not None:
        # Median eyes perched on the ocular tubercle
        for sx in (1.0, -1.0):
            d_eye = sd_sphere(x, y, z, sx * 3.1, -24.5, 36.4, 2.15)
            canvas.fill_mask(sl, d_eye <= 0.0, color=col_eye_dark, mat=MAT_EYE, part=PART_BODY)
            # Subtle warm amber catch-light on the upper-front facet
            d_glint = sd_sphere(x, y, z, sx * 3.5, -26.0, 37.3, 0.78)
            canvas.fill_mask(sl, (d_glint <= 0.0) & (d_eye <= 0.0), color=col_eye_glint, mat=MAT_EYE, part=PART_BODY)

            # Cluster of 3 lateral eyes along the anterolateral carapace rim
            lat_coords = [
                (sx * 13.8, -32.2, 27.6, 1.15),
                (sx * 15.2, -30.2, 28.0, 1.05),
                (sx * 16.4, -28.0, 28.3, 0.95),
            ]
            for ex, ey, ez, er in lat_coords:
                d_le = sd_sphere(x, y, z, ex, ey, ez, er)
                canvas.fill_mask(sl, d_le <= 0.0, color=col_eye_dark, mat=MAT_EYE, part=PART_BODY)

    # E. Chelicerae (paired stout serrated mouthpart pincers tucked under front lip)
    for sx in (1.0, -1.0):
        # Basal joint
        _add_armored_limb_segment(
            canvas,
            (sx * 4.8, -33.0, 22.8),
            (sx * 5.6, -39.5, 21.8),
            3.0, 2.5,
            part=PART_BODY, pal=_OBSIDIAN_PAL, joint_pal=SCORP_JOINT_PAL,
            seed=135 + int(sx > 0), joint_cap_a=True,
        )
        # Upper & lower chelicera fang tips
        _add_spine(canvas, (sx * 5.6, -39.5, 22.6), (sx * 3.6, -44.2, 21.8), 1.5, 0.65, part=PART_BODY, pal=SCORP_BELLY_PAL, seed=140)
        _add_spine(canvas, (sx * 5.6, -39.5, 20.8), (sx * 4.2, -43.5, 19.6), 1.3, 0.60, part=PART_BODY, pal=SCORP_BELLY_PAL, seed=142)

    # F. 7 Segmented Overlapping Mesosoma Carapace Plates (Tergites)
    # Each plate: (y_center, z_center, rx, ry, rz, tilt_x_deg, ridge_height)
    tergites = [
        (-8.5,  30.2, 22.5, 5.4, 8.8,  -8.0, 2.2),
        (-1.2,  32.2, 24.4, 5.6, 9.4,  -4.0, 2.5),
        ( 6.4,  33.6, 25.0, 5.8, 9.6,   0.0, 2.7),
        (14.0,  33.8, 23.6, 5.7, 9.4,   5.0, 2.6),
        (21.4,  33.0, 20.8, 5.5, 8.8,  10.0, 2.4),
        (28.4,  31.4, 16.8, 5.3, 8.2,  14.0, 2.1),
        (34.8,  29.6, 12.6, 5.2, 7.6,  17.0, 1.8),
    ]

    for idx, (yc, zc, rx, ry, rz, tilt, rh) in enumerate(tergites):
        sl, x, y, z = canvas.bbox_slice(
            -rx - 4.0, rx + 4.0,
            yc - ry - 4.0, yc + ry + 5.0,
            zc - rz - 2.0, zc + rz + rh + 4.0,
            pad=1.5,
        )
        if sl is None:
            continue

        # Outer armored dome shell
        outer = sd_rotated_ellipsoid(x, y, z, 0.0, yc, zc, rx, ry, rz, rot=(tilt, 0.0, 0.0))
        # Crisp undercut along the lower rim so plates sit like overlapping armor lames
        d_plate = smax(outer, np.float32(zc - rz * 0.56) - z, k=1.0)
        # Subtle stepped anterior overlap bevel
        d_plate = smax(d_plate, np.float32(yc - ry * 0.92) - y, k=0.8)

        # Central dorsal keel spine (median carina)
        keel_z = zc + rz * 0.86
        d_keel = sd_tapered_capsule(
            x, y, z,
            0.0, yc - ry * 0.60, keel_z - 0.5,
            0.0, yc + ry * 0.72, keel_z + rh * 0.55,
            1.7, 2.2,
        )
        # Paired sub-median armored ridges
        sub_x = rx * 0.44
        sub_z = zc + rz * 0.62
        d_sub_l = sd_tapered_capsule(
            x, y, z,
            sub_x, yc - ry * 0.55, sub_z,
            sub_x * 0.94, yc + ry * 0.65, sub_z + 0.8,
            1.4, 1.7,
        )
        d_sub_r = sd_tapered_capsule(
            x, y, z,
            -sub_x, yc - ry * 0.55, sub_z,
            -sub_x * 0.94, yc + ry * 0.65, sub_z + 0.8,
            1.4, 1.7,
        )

        d_all = smin(d_plate, d_keel, k=1.1)
        d_all = smin(d_all, np.minimum(d_sub_l, d_sub_r), k=1.0)

        mottled_fill(
            canvas, sl, x, y, z, d_all <= 0.0,
            SCORP_CARAPACE_PAL, mat=MAT_CHITIN, part=PART_BODY,
            scale=(3.2, 2.8, 2.8), seed=150 + idx * 13,
            z_grad=0.022, z_ref=30.0,
        )

        # Highlighted warm burnt-amber posterior plate rim & keel crest (reads crisply at 256px)
        rim_mask = (d_all <= 0.0) & (
            (d_keel <= 0.35)
            | (np.minimum(d_sub_l, d_sub_r) <= 0.25)
            | ((y >= np.float32(yc + ry * 0.52)) & (z >= np.float32(zc + 1.5)))
        )
        mottled_fill(
            canvas, sl, x, y, z, rim_mask,
            _AMBER_RIDGE_PAL, mat=MAT_CHITIN, part=PART_BODY,
            scale=(2.4, 2.4, 2.4), seed=180 + idx * 11,
        )


# -----------------------------------------------------------------------------
# 2. Twin Pedipalps & Heavy Serrated Crusher Pincers (Parts 2 & 3)
# -----------------------------------------------------------------------------

def _build_pincer(canvas: VoxelCanvas, side: int):
    """Build one heavy articulated pedipalp + serrated crusher claw.

    side = +1 -> Left (+X, PART_LEFT_PINCER = 2), raised slightly higher in strike pose
    side = -1 -> Right (-X, PART_RIGHT_PINCER = 3), reaching slightly further forward
    """
    sx = float(side)
    part = PART_LEFT_PINCER if side > 0 else PART_RIGHT_PINCER
    seed_base = 220 if side > 0 else 280

    # Subtle heroic combat asymmetry
    z_lift = 4.0 if side > 0 else -1.5
    y_reach = 0.0 if side > 0 else -2.5

    # Articulation joints
    p_coxa = (sx * 16.5, -26.0, 23.0)
    p_troch = (sx * 24.5, -31.5, 24.5 + z_lift * 0.25)
    p_femur_end = (sx * 43.0, -41.5 + y_reach * 0.3, 27.5 + z_lift * 0.55)
    p_patella_end = (sx * 48.0, -55.0 + y_reach * 0.6, 29.5 + z_lift * 0.8)
    p_manus_base = (sx * 46.5, -59.5 + y_reach * 0.7, 30.0 + z_lift * 0.9)
    p_manus_tip = (sx * 40.5, -71.5 + y_reach, 31.0 + z_lift)

    # 1. Coxa / Trochanter & Femur
    _add_armored_limb_segment(
        canvas, p_coxa, p_troch, 4.4, 4.0,
        part=part, pal=SCORP_JOINT_PAL, joint_pal=SCORP_JOINT_PAL,
        seed=seed_base + 1, joint_cap_a=True, joint_cap_b=True,
    )
    _add_armored_limb_segment(
        canvas, p_troch, p_femur_end, 4.5, 4.8,
        part=part, pal=SCORP_CARAPACE_PAL, joint_pal=SCORP_JOINT_PAL,
        seed=seed_base + 5, dorsal_ridge=1.2, joint_cap_a=False, joint_cap_b=True,
    )
    # Armored serrated nodules along anterior edge of femur
    for t_i in (0.28, 0.55, 0.80):
        fx = p_troch[0] + (p_femur_end[0] - p_troch[0]) * t_i
        fy = p_troch[1] + (p_femur_end[1] - p_troch[1]) * t_i
        fz = p_troch[2] + (p_femur_end[2] - p_troch[2]) * t_i
        _add_spine(
            canvas,
            (fx, fy - 2.2, fz + 1.2),
            (fx + sx * 0.8, fy - 5.2, fz + 2.4),
            1.6, 0.65, part=part, pal=_AMBER_RIDGE_PAL, seed=seed_base + int(t_i * 20),
        )

    # 2. Patella (thick armored elbow) + inner spur spine
    _add_armored_limb_segment(
        canvas, p_femur_end, p_patella_end, 5.2, 5.8,
        part=part, pal=SCORP_CARAPACE_PAL, joint_pal=SCORP_JOINT_PAL,
        seed=seed_base + 11, dorsal_ridge=1.4, joint_cap_a=True, joint_cap_b=True,
    )
    _add_spine(
        canvas,
        (p_patella_end[0] - sx * 3.5, p_patella_end[1] + 2.0, p_patella_end[2] + 1.0),
        (p_patella_end[0] - sx * 9.5, p_patella_end[1] - 2.0, p_patella_end[2] + 2.2),
        2.3, 0.7, part=part, pal=_AMBER_RIDGE_PAL, seed=seed_base + 15,
    )

    # 3. Massive Bulbous Chela Manus (Crusher Palm)
    mx = 0.5 * (p_manus_base[0] + p_manus_tip[0])
    my = 0.5 * (p_manus_base[1] + p_manus_tip[1])
    mz = 0.5 * (p_manus_base[2] + p_manus_tip[2])

    sl, x, y, z = canvas.bbox_slice(
        mx - 14.0, mx + 14.0,
        my - 15.0, my + 14.0,
        mz - 12.0, mz + 13.0,
        pad=1.5,
    )
    if sl is not None:
        # Angled bulbous crusher palm
        d_manus = sd_rotated_ellipsoid(
            x, y, z, mx, my, mz,
            8.4, 10.8, 7.8,
            rot=(6.0, sx * -14.0, sx * -24.0),
        )
        # Dorsal armored keel ridge along outer/upper face of palm
        d_keel = sd_tapered_capsule(
            x, y, z,
            p_manus_base[0] + sx * 2.5, p_manus_base[1], p_manus_base[2] + 5.2,
            p_manus_tip[0] + sx * 1.5, p_manus_tip[1], p_manus_tip[2] + 4.8,
            2.4, 2.0,
        )
        d_outer_ridge = sd_tapered_capsule(
            x, y, z,
            p_manus_base[0] + sx * 5.8, p_manus_base[1], p_manus_base[2] + 0.5,
            p_manus_tip[0] + sx * 5.2, p_manus_tip[1], p_manus_tip[2] + 0.2,
            2.2, 1.8,
        )
        d_palm = smin(smin(d_manus, d_keel, k=1.4), d_outer_ridge, k=1.4)

        mottled_fill(
            canvas, sl, x, y, z, d_palm <= 0.0,
            SCORP_CARAPACE_PAL, mat=MAT_CHITIN, part=part,
            scale=(3.0, 3.0, 3.0), seed=seed_base + 21,
            z_grad=0.025, z_ref=mz,
        )
        # Warm amber bevel highlights on palm ridges
        ridge_mask = (d_palm <= 0.0) & ((d_keel <= 0.3) | (d_outer_ridge <= 0.3))
        mottled_fill(
            canvas, sl, x, y, z, ridge_mask,
            _AMBER_RIDGE_PAL, mat=MAT_CHITIN, part=part,
            scale=(2.2, 2.2, 2.2), seed=seed_base + 27,
        )

    # 4. Fixed Finger (Upper-Inner Curved Blade) + Movable Finger (Lower-Outer Curved Blade)
    # Clean open V-jaw silhouette so the pincer reads unmistakably as a fierce open claw!
    jaw_open = 1.15 if side > 0 else 0.95  # Left claw slightly wider open

    # Upper / inner fixed finger
    uf_p0 = (p_manus_tip[0] - sx * 2.2, p_manus_tip[1] + 1.5, p_manus_tip[2] + 2.8)
    uf_p1 = (p_manus_tip[0] - sx * 8.0, p_manus_tip[1] - 6.2, p_manus_tip[2] + 5.6 * jaw_open)
    uf_p2 = (p_manus_tip[0] - sx * 15.8, p_manus_tip[1] - 9.5, p_manus_tip[2] + 3.0 * jaw_open)

    # Lower / outer movable finger
    lf_p0 = (p_manus_tip[0] + sx * 2.2, p_manus_tip[1] + 1.0, p_manus_tip[2] - 2.6)
    lf_p1 = (p_manus_tip[0] - sx * 1.8, p_manus_tip[1] - 7.5, p_manus_tip[2] - 5.0 * jaw_open)
    lf_p2 = (p_manus_tip[0] - sx * 11.5, p_manus_tip[1] - 11.2, p_manus_tip[2] - 1.2 * jaw_open)

    # Bounding box for both curved fingers
    pts_f = np.array([uf_p0, uf_p1, uf_p2, lf_p0, lf_p1, lf_p2], dtype=np.float32)
    lo = pts_f.min(axis=0) - 6.0
    hi = pts_f.max(axis=0) + 6.0
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is not None:
        d_uf = sd_curved_tuft(
            x, y, z, uf_p0, uf_p1, uf_p2,
            rx0=3.4, rx1=2.4, rx2=0.85,
            ry0=3.6, ry1=2.5, ry2=0.85,
            segments=10, tip_sharp=1.25,
        )
        d_lf = sd_curved_tuft(
            x, y, z, lf_p0, lf_p1, lf_p2,
            rx0=3.3, rx1=2.3, rx2=0.85,
            ry0=3.4, ry1=2.4, ry2=0.85,
            segments=10, tip_sharp=1.25,
        )
        d_fingers = np.minimum(d_uf, d_lf)
        mottled_fill(
            canvas, sl, x, y, z, d_fingers <= 0.0,
            _OBSIDIAN_PAL, mat=MAT_CHITIN, part=part,
            scale=(2.6, 2.6, 2.6), seed=seed_base + 33,
            z_grad=0.02, z_ref=mz,
        )

    # 5. Crisp Serrated Teeth lining the inner biting edges of both pincer fingers
    def _qbez(p0, p1, p2, t):
        u = 1.0 - t
        return (
            u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
            u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1],
            u * u * p0[2] + 2 * u * t * p1[2] + t * t * p2[2],
        )

    for idx_t, t in enumerate((0.26, 0.46, 0.66, 0.82)):
        # Upper finger tooth pointing down/outward toward lower finger
        pu = _qbez(uf_p0, uf_p1, uf_p2, t)
        pl = _qbez(lf_p0, lf_p1, lf_p2, t)
        vx, vy, vz = pl[0] - pu[0], pl[1] - pu[1], pl[2] - pu[2]
        vn = math.sqrt(vx * vx + vy * vy + vz * vz) + 1e-6
        dx, dy, dz = vx / vn, vy / vn, vz / vn

        tooth_len = 2.6 if idx_t < 2 else 2.1
        _add_spine(
            canvas,
            (pu[0] + dx * 1.2, pu[1] + dy * 1.2, pu[2] + dz * 1.2),
            (pu[0] + dx * (1.2 + tooth_len), pu[1] + dy * (1.2 + tooth_len), pu[2] + dz * (1.2 + tooth_len)),
            1.25, 0.55, part=part, pal=SCORP_BELLY_PAL, seed=seed_base + 40 + idx_t,
        )
        # Lower finger tooth pointing up/inward toward upper finger (offset slightly)
        t2 = min(0.88, t + 0.08)
        pu2 = _qbez(uf_p0, uf_p1, uf_p2, t2)
        pl2 = _qbez(lf_p0, lf_p1, lf_p2, t2)
        vx2, vy2, vz2 = pu2[0] - pl2[0], pu2[1] - pl2[1], pu2[2] - pl2[2]
        vn2 = math.sqrt(vx2 * vx2 + vy2 * vy2 + vz2 * vz2) + 1e-6
        dx2, dy2, dz2 = vx2 / vn2, vy2 / vn2, vz2 / vn2
        _add_spine(
            canvas,
            (pl2[0] + dx2 * 1.2, pl2[1] + dy2 * 1.2, pl2[2] + dz2 * 1.2),
            (pl2[0] + dx2 * (1.2 + tooth_len), pl2[1] + dy2 * (1.2 + tooth_len), pl2[2] + dz2 * (1.2 + tooth_len)),
            1.20, 0.55, part=part, pal=SCORP_BELLY_PAL, seed=seed_base + 50 + idx_t,
        )


# -----------------------------------------------------------------------------
# 3. Eight Articulated Arachnid Walking Legs (Parts 5 & 6, Grounded at Z = 0)
# -----------------------------------------------------------------------------

def _build_legs(canvas: VoxelCanvas):
    """Build 4 pairs of arched, articulated legs firmly grounded at Z = 0."""
    # Each leg spec: (hip_x, hip_y, hip_z, knee_x, knee_y, knee_z, ankle_x, ankle_y, ankle_z, foot_x, foot_y, scale)
    leg_specs = [
        # Pair 1: Front legs (reach forward-outward)
        (17.5, -20.0, 20.5,  31.5, -29.5, 29.5,  39.5, -36.5, 13.5,  44.5, -42.5, 0.92),
        # Pair 2: Mid-front legs (wide stance)
        (20.5,  -7.5, 21.0,  37.5, -12.0, 32.0,  48.0, -15.5, 14.0,  54.5, -18.5, 1.00),
        # Pair 3: Mid-rear legs (widest bracing stance)
        (20.5,   6.0, 21.5,  39.0,   9.0, 33.5,  50.0,  11.5, 14.5,  56.5,  13.0, 1.06),
        # Pair 4: Rear legs (longest, swept back to counterbalance the massive tail)
        (16.5,  19.0, 21.5,  33.0,  29.5, 32.5,  43.5,  37.5, 14.0,  50.0,  43.5, 1.08),
    ]

    for side in (1, -1):
        sx = float(side)
        part = PART_LEFT_LEGS if side > 0 else PART_RIGHT_LEGS
        for leg_idx, (hx, hy, hz, kx, ky, kz, ax, ay, az, fx, fy, sc) in enumerate(leg_specs):
            seed = 320 + leg_idx * 23 + (0 if side > 0 else 100)

            p_hip = (sx * hx, hy, hz)
            p_troch = (sx * (hx + 4.0), hy + (ky - hy) * 0.18, hz + 1.5)
            p_knee = (sx * kx, ky, kz)
            p_ankle = (sx * ax, ay, az)
            p_tarsus_end = (sx * fx, fy, 1.5)

            # 1. Coxa / Trochanter socket
            _add_armored_limb_segment(
                canvas, p_hip, p_troch, 3.6 * sc, 3.1 * sc,
                part=part, pal=SCORP_JOINT_PAL, joint_pal=SCORP_JOINT_PAL,
                seed=seed + 1, joint_cap_a=True, joint_cap_b=True,
            )
            # 2. Femur rising upward-outward to high arachnid knee
            _add_armored_limb_segment(
                canvas, p_troch, p_knee, 3.2 * sc, 2.9 * sc,
                part=part, pal=SCORP_CARAPACE_PAL, joint_pal=SCORP_JOINT_PAL,
                seed=seed + 3, dorsal_ridge=0.8, joint_cap_a=False, joint_cap_b=True,
            )
            # Small spiky knee crest nodule
            _add_spine(
                canvas,
                (p_knee[0], p_knee[1], p_knee[2] + 1.5 * sc),
                (p_knee[0] + sx * 1.4, p_knee[1] + (ky - hy) * 0.08, p_knee[2] + 4.4 * sc),
                1.5 * sc, 0.55, part=part, pal=_AMBER_RIDGE_PAL, seed=seed + 5,
            )
            # 3. Tibia descending steeply outward
            _add_armored_limb_segment(
                canvas, p_knee, p_ankle, 2.7 * sc, 2.3 * sc,
                part=part, pal=SCORP_CARAPACE_PAL, joint_pal=SCORP_JOINT_PAL,
                seed=seed + 7, dorsal_ridge=0.6, joint_cap_a=False, joint_cap_b=True,
            )
            # 4. Basitarsus / Tarsus reaching firmly down to Z = 0
            _add_armored_limb_segment(
                canvas, p_ankle, p_tarsus_end, 2.2 * sc, 1.8 * sc,
                part=part, pal=_OBSIDIAN_PAL, joint_pal=SCORP_JOINT_PAL,
                seed=seed + 9, joint_cap_a=False, joint_cap_b=False,
                clip_ground=True,
            )

            # 5. Grounded Foot Pad & Twin Splayed Tarsal Claws resting flush at Z = 0.0
            dir_x = fx - ax
            dir_y = fy - ay
            dn = math.sqrt(dir_x * dir_x + dir_y * dir_y) + 1e-6
            ux, uy = sx * (dir_x / dn), dir_y / dn
            # Perpendicular in XY
            px, py = -uy, ux

            sl, x, y, z = canvas.bbox_slice(
                p_tarsus_end[0] - 6.0, p_tarsus_end[0] + 6.0,
                p_tarsus_end[1] - 6.0, p_tarsus_end[1] + 6.0,
                0.0, 5.5, pad=1.0,
            )
            if sl is not None:
                # Grounded tarsal heel pad (extends below Z=0 and clipped at z >= 0 so k=0 is solid!)
                d_pad = sd_ellipsoid(x, y, z, p_tarsus_end[0], p_tarsus_end[1], 1.2, 2.3 * sc, 2.3 * sc, 2.0)
                # Twin splayed gripping claws touching Z = 0
                c1_tip = (p_tarsus_end[0] + (ux * 3.4 + px * 1.7) * sc, p_tarsus_end[1] + (uy * 3.4 + py * 1.7) * sc, 0.3)
                c2_tip = (p_tarsus_end[0] + (ux * 3.4 - px * 1.7) * sc, p_tarsus_end[1] + (uy * 3.4 - py * 1.7) * sc, 0.3)
                d_c1 = sd_tapered_capsule(x, y, z, p_tarsus_end[0], p_tarsus_end[1], 1.4, c1_tip[0], c1_tip[1], c1_tip[2], 1.25 * sc, 0.72 * sc)
                d_c2 = sd_tapered_capsule(x, y, z, p_tarsus_end[0], p_tarsus_end[1], 1.4, c2_tip[0], c2_tip[1], c2_tip[2], 1.25 * sc, 0.72 * sc)
                d_foot = np.minimum(d_pad, np.minimum(d_c1, d_c2))
                foot_mask = (d_foot <= 0.0) & (z >= np.float32(0.0))
                mottled_fill(
                    canvas, sl, x, y, z, foot_mask,
                    _OBSIDIAN_PAL, mat=MAT_CHITIN, part=part,
                    scale=(2.2, 2.2, 2.2), seed=seed + 13,
                )


# -----------------------------------------------------------------------------
# 4. Five-Segment Arching Tail + Bulbous Venom Gland + Emerald Stinger (Part 4)
# -----------------------------------------------------------------------------

def _build_tail(canvas: VoxelCanvas):
    """Build 5-segment armored arching metasoma + bulbous venom gland + glowing emerald stinger."""
    # 5 interlocking metasomal segments sweeping back (+Y up to ~74) then arching high forward (Z up to ~109)
    # Each waypoint: (y, z, rx, rz)
    waypoints = [
        (37.0,  28.5, 9.2, 7.6),  # Seg 1 base (joins mesosoma plate 7)
        (52.5,  35.0, 8.0, 6.8),  # Seg 1 -> Seg 2
        (65.5,  50.5, 7.2, 6.2),  # Seg 2 -> Seg 3
        (67.5,  71.5, 6.4, 5.7),  # Seg 3 -> Seg 4 (rearmost apex)
        (54.5,  91.5, 5.7, 5.2),  # Seg 4 -> Seg 5
        (33.0, 102.0, 5.0, 4.6),  # Seg 5 distal collar (joins telson)
    ]

    for seg_idx in range(5):
        y0, z0, rx0, rz0 = waypoints[seg_idx]
        y1, z1, rx1, rz1 = waypoints[seg_idx + 1]

        # Segment direction & outward normal (pointing away from inner curve center (0, 22, 62))
        dy, dz = y1 - y0, z1 - z0
        seg_len = math.sqrt(dy * dy + dz * dz) + 1e-6
        ty, tz = dy / seg_len, dz / seg_len
        # Outward normal along the convex outer arch of the C-curve:
        # As segment travels (+Y, +Z) -> (0, +Z) -> (-Y, +Z), outward normal is (+tz, -ty)
        ny_out, nz_out = tz, -ty

        rmax = max(rx0, rz0, rx1, rz1) + 5.5
        sl, x, y, z = canvas.bbox_slice(
            -rmax - 2.0, rmax + 2.0,
            min(y0, y1) - rmax, max(y0, y1) + rmax,
            min(z0, z1) - rmax, max(z0, z1) + rmax,
            pad=1.0,
        )
        if sl is None:
            continue

        # Core armored tube (slightly pinched mid-segment with flared distal collar)
        ym, zm = 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        d_tube = sd_elliptic_capsule(x, y, z, 0.0, y0, z0, 0.0, y1, z1, rx0, rz0, rx1, rz1)

        # Flared distal armor cuff at 85% along segment so segments read as interlocking plates
        yc = y0 + dy * 0.84
        zc = z0 + dz * 0.84
        d_cuff = sd_ellipsoid(x, y, z, 0.0, yc, zc, rx1 * 1.14, rz1 * 1.05, rz1 * 1.08)

        # Paired lateral dorsal keels running along the inner-top edge of the tail segment
        # Inner-top normal is (-ny_out, -nz_out)
        in_y, in_z = -ny_out, -nz_out
        kx0, kx1 = rx0 * 0.52, rx1 * 0.52
        d_kl = sd_tapered_capsule(
            x, y, z,
            kx0, y0 + in_y * rz0 * 0.72, z0 + in_z * rz0 * 0.72,
            kx1, y1 + in_y * rz1 * 0.72, z1 + in_z * rz1 * 0.72,
            1.6, 1.5,
        )
        d_kr = sd_tapered_capsule(
            x, y, z,
            -kx0, y0 + in_y * rz0 * 0.72, z0 + in_z * rz0 * 0.72,
            -kx1, y1 + in_y * rz1 * 0.72, z1 + in_z * rz1 * 0.72,
            1.6, 1.5,
        )
        # Outer central spine ridge along convex arch
        d_out_k = sd_tapered_capsule(
            x, y, z,
            0.0, y0 + ny_out * rz0 * 0.78, z0 + nz_out * rz0 * 0.78,
            0.0, y1 + ny_out * rz1 * 0.78, z1 + nz_out * rz1 * 0.78,
            1.7, 1.5,
        )

        d_seg = smin(d_tube, d_cuff, k=1.4)
        d_seg = smin(d_seg, np.minimum(d_kl, d_kr), k=1.0)
        d_seg = smin(d_seg, d_out_k, k=1.0)

        mottled_fill(
            canvas, sl, x, y, z, d_seg <= 0.0,
            SCORP_CARAPACE_PAL, mat=MAT_CHITIN, part=PART_TAIL,
            scale=(3.0, 3.0, 3.0), seed=410 + seg_idx * 17,
            z_grad=0.015, z_ref=58.0,
        )

        # Warm amber highlight on the keels & flared distal armor cuff rim
        ridge_mask = (d_seg <= 0.0) & (
            (np.minimum(d_kl, d_kr) <= 0.25)
            | (d_out_k <= 0.25)
            | (d_cuff <= -0.2)
        )
        mottled_fill(
            canvas, sl, x, y, z, ridge_mask,
            _AMBER_RIDGE_PAL, mat=MAT_CHITIN, part=PART_TAIL,
            scale=(2.4, 2.4, 2.4), seed=450 + seg_idx * 11,
        )

        # Inter-segmental joint ball in SCORP_JOINT_PAL at segment base
        d_joint = sd_ellipsoid(x, y, z, 0.0, y0, z0, rx0 * 0.88, rz0 * 0.85, rz0 * 0.85)
        mottled_fill(
            canvas, sl, x, y, z, (d_joint <= 0.0) & (d_cuff > 0.0),
            SCORP_JOINT_PAL, mat=MAT_CHITIN, part=PART_TAIL,
            scale=(2.4, 2.4, 2.4), seed=470 + seg_idx * 7,
        )

        # Paired serrated dorsal spikes jutting from the flared distal collar
        for sx in (1.0, -1.0):
            base_sp = (sx * kx1 * 1.05, yc + in_y * rz1 * 0.72, zc + in_z * rz1 * 0.72)
            tip_sp = (sx * (kx1 * 1.25 + 0.8), yc + (in_y * 3.4 + ty * 1.8), zc + (in_z * 3.4 + tz * 1.8))
            _add_spine(canvas, base_sp, tip_sp, 1.45, 0.55, part=PART_TAIL, pal=_AMBER_RIDGE_PAL, seed=490 + seg_idx * 5)

        # Single outer-arch dorsal barb at mid-segment
        out_base = (0.0, ym + ny_out * rz0 * 0.82, zm + nz_out * rz0 * 0.82)
        out_tip = (0.0, ym + ny_out * (rz0 * 0.82 + 3.2) + ty * 1.6, zm + nz_out * (rz0 * 0.82 + 3.2) + tz * 1.6)
        _add_spine(canvas, out_base, out_tip, 1.5, 0.55, part=PART_TAIL, pal=_AMBER_RIDGE_PAL, seed=510 + seg_idx * 5)

    # -------------------------------------------------------------------------
    # Bulbous Venom Gland (Telson / Vesicle) + Glowing Emerald Venom Sac
    # -------------------------------------------------------------------------
    telson_center = (0.0, 17.5, 101.0)
    sl, x, y, z = canvas.bbox_slice(-12.0, 12.0, 2.0, 36.0, 88.0, 114.0, pad=1.5)
    if sl is not None:
        # Neck joint from Seg 5 into telson
        d_neck = sd_tapered_capsule(x, y, z, 0.0, 33.0, 102.0, 0.0, 25.0, 102.5, 4.4, 5.2)
        # Plump bulbous teardrop vesicle
        d_bulb = sd_rotated_ellipsoid(
            x, y, z,
            telson_center[0], telson_center[1], telson_center[2],
            7.4, 11.2, 7.6,
            rot=(14.0, 0.0, 0.0),
        )
        d_telson = smin(d_neck, d_bulb, k=2.2)

        # Armored dark obsidian-amber upper carapace shell of the telson
        mottled_fill(
            canvas, sl, x, y, z, d_telson <= 0.0,
            _OBSIDIAN_PAL, mat=MAT_CHITIN, part=PART_TAIL,
            scale=(2.6, 2.6, 2.6), seed=540,
            z_grad=0.02, z_ref=102.0,
        )

        # Glowing emerald venom gland sac & lateral pulsing venom veins on underside/flanks of telson!
        d_sac = sd_rotated_ellipsoid(
            x, y, z,
            0.0, 16.5, 98.2,
            6.5, 8.8, 5.6,
            rot=(14.0, 0.0, 0.0),
        )
        # Side venom vein ribs wrapping upward slightly
        d_vein_l = sd_tapered_capsule(x, y, z, 5.6, 22.0, 100.5, 5.4, 11.5, 99.5, 1.8, 1.5)
        d_vein_r = sd_tapered_capsule(x, y, z, -5.6, 22.0, 100.5, -5.4, 11.5, 99.5, 1.8, 1.5)
        venom_gland_mask = (d_telson <= 0.0) & (
            (d_sac <= 0.25) | (d_vein_l <= 0.0) | (d_vein_r <= 0.0)
        )
        mottled_fill(
            canvas, sl, x, y, z, venom_gland_mask,
            SCORP_VENOM_PAL, mat=MAT_VENOM, part=PART_TAIL,
            scale=(2.4, 2.4, 2.4), seed=555,
        )

    # -------------------------------------------------------------------------
    # Curved Glowing Emerald-Venom Stinger (Aculeus) + Dripping Venom Bead
    # -------------------------------------------------------------------------
    st_p0 = (0.0,   7.5, 100.5)   # Root emerging from front of telson
    st_p1 = (0.0,  -9.5,  99.0)   # High forward sweep
    st_p2 = (0.0, -17.5,  81.5)   # Razor-sharp downward-curved venom tip

    sl, x, y, z = canvas.bbox_slice(-8.0, 8.0, -23.0, 12.0, 74.0, 106.0, pad=1.0)
    if sl is not None:
        d_sting = sd_curved_tuft(
            x, y, z, st_p0, st_p1, st_p2,
            rx0=3.4, rx1=2.1, rx2=0.55,
            ry0=3.6, ry1=2.2, ry2=0.55,
            segments=12, tip_sharp=1.35,
        )
        sting_mask = d_sting <= 0.0

        # Basal dark chitin collar transitioning into brilliant glowing emerald stinger
        base_mask = sting_mask & (y >= np.float32(2.0))
        glow_mask = sting_mask & (y < np.float32(2.0))

        mottled_fill(
            canvas, sl, x, y, z, base_mask,
            _OBSIDIAN_PAL, mat=MAT_CHITIN, part=PART_TAIL,
            scale=(2.2, 2.2, 2.2), seed=570,
        )
        mottled_fill(
            canvas, sl, x, y, z, glow_mask,
            SCORP_VENOM_PAL, mat=MAT_VENOM, part=PART_TAIL,
            scale=(2.0, 2.0, 2.0), seed=575,
            z_grad=-0.025, z_ref=92.0,  # Brightest neon-mint at the sharp lower tip
        )

        # Tiny glowing venom bead clinging right at the stinger tip (connected to tip!)
        d_drop = sd_ellipsoid(x, y, z, 0.0, -17.6, 80.5, 1.35, 1.35, 1.85)
        col_bright_venom = hex_to_lin("#9effa8") * np.float32(1.35)
        canvas.fill_mask(sl, d_drop <= 0.0, color=col_bright_venom, mat=MAT_VENOM, part=PART_TAIL)

        # Boost emissive radiance slightly on the stinger glow voxels for crisp bloom
        sub_mat = canvas.mat[sl]
        sub_rgb = canvas.rgb[sl]
        em_boost = glow_mask & (sub_mat == MAT_VENOM)
        sub_rgb[em_boost] *= np.float32(1.28)


# -----------------------------------------------------------------------------
# Public Builder Entrypoint
# -----------------------------------------------------------------------------

def build_giant_scorpion() -> VoxelCanvas:
    """Build the Giant Scorpion Tier 1 A 2.0 VoxelCanvas (VOX_SIZE = 0.012u)."""
    # Span X:[-66, 66] (132v), Y:[-90, 82] (172v), Z:[0, 118] (118v)
    canvas = VoxelCanvas.from_bounds(-66.0, 66.0, -90.0, 82.0, 0.0, 118.0)

    _build_body(canvas)
    _build_pincer(canvas, side=1)
    _build_pincer(canvas, side=-1)
    _build_legs(canvas)
    _build_tail(canvas)

    # Tactile desert-chitin AO & warm top-edge rim lift (leaves MAT_VENOM & MAT_EYE untouched)
    bake_undead_tactile_shading(
        canvas,
        ao_radius=4,
        pocket_strength=0.32,
        underside_strength=0.18,
        top_lift=0.14,
        crevice_tint=(0.88, 0.94, 1.04),
    )

    return canvas


if __name__ == "__main__":
    c = build_giant_scorpion()
    occ = c.occ
    xs, ys, zs = np.where(occ)
    x_min, x_max = float(c.xs[xs.min()] - 0.5), float(c.xs[xs.max()] + 0.5)
    y_min, y_max = float(c.ys[ys.min()] - 0.5), float(c.ys[ys.max()] + 0.5)
    z_min, z_max = float(c.zs[zs.min()] - 0.5), float(c.zs[zs.max()] + 0.5)
    print(f"Canvas shape: {c.shape}, occupied voxels: {int(occ.sum()):,}")
    print(
        f"Bounds (vox): X=[{x_min:.1f}, {x_max:.1f}] ({x_max - x_min:.1f}v = {(x_max - x_min) * VOX_SIZE:.3f}u), "
        f"Y=[{y_min:.1f}, {y_max:.1f}] ({y_max - y_min:.1f}v = {(y_max - y_min) * VOX_SIZE:.3f}u), "
        f"Z=[{z_min:.1f}, {z_max:.1f}] ({z_max - z_min:.1f}v = {(z_max - z_min) * VOX_SIZE:.3f}u)"
    )
    for pid in range(1, 7):
        cnt = int(((c.part == pid) & occ).sum())
        ground_cnt = int(((c.part == pid) & occ[:, :, 0:1]).sum())
        print(f"  part {pid}: {cnt:,} vox (ground k=0: {ground_cnt})")
