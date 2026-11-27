"""Swamp Bull Moose — Ultra-Detailed 4x-Voxel Shaggy Model & 15-Bone Quadruped Rig (A 2.0).

Matched to the rightmost Bull Moose (top 3/4 + bottom front/side/3/4 views) in:
    `reference_art/enemies/swamp/swamp_enemies_reference.jpg`

Target world scale (at VOX_SIZE = 0.012u):
    - Shoulder hump height: ~104v (~1.25u)
    - Antler tip height:    ~150-152v (~1.80-1.82u)
    - Nose-to-rump length:  ~136v (~1.63u)
    - Palmate antler span:  ~108v (~1.30u)

Canonical Coordinate Contract (1 unit = 1 voxel, Z = 0 ground plane):
    - -Y: front (overhanging bulbous moose snout / muzzle)
    - +Y: back (sloped hindquarters & bobbed tail)
    - +X: anatomical left
    - -X: anatomical right
    - +Z: up

Required Exports:
    - `build_moose() -> VoxelCanvas`
    - `MOOSE_ANIMS = [("stance", 4), ("run", 8), ("block", 2), ("die", 6)]`
    - `rig_moose(root, mesh_objs, canvas, vox_size) -> armature_obj`
    - `pose_moose(arm, anim: str, frame_idx: int, n_frames: int) -> None`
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
    MAT_FUR,
    MAT_BONE,
    MAT_HORN,
    MAT_EYE,
    MOOSE_FUR_PAL,
    MOOSE_DARK_PAL,
    MOOSE_ANTLER_PAL,
    MOOSE_HOOF_PAL,
    MOOSE_NOSE_HEX,
    MOOSE_EYE_HEX,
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
    value_noise_3d,
    fbm_fur_noise,
    palette_lookup,
    add_stepped_fur_shell,
    add_tapered_limb,
    add_curved_spike,
    add_voxel_polyline,
    bake_animal_tactile_shading,
)
from meadow_neon_v2.animals.voxel_sculpt import add_paw_or_hoof

# -----------------------------------------------------------------------------
# Semantic Part IDs (Strictly Region-Isolated for 15-Bone Quadruped Skinning)
# -----------------------------------------------------------------------------

PART_TORSO   = 1   # Barrel chest, humped withers, sloped rump, shaggy mane/flank tufts
PART_NECK    = 2   # Thick muscular bull neck, chest ruff, hanging throat bell (dewlap)
PART_HEAD    = 3   # Skull, Roman snout, bulbous overhanging muzzle, nostrils, eyes, ears
PART_ANTLERS = 4   # Broad palmate bone antlers + tines (100% rigid on `head` bone)
PART_LEG_FL  = 5   # Front-left leg
PART_LEG_FR  = 6   # Front-right leg
PART_LEG_BL  = 7   # Back-left leg
PART_LEG_BR  = 8   # Back-right leg
PART_HOOF_FL = 9   # Front-left cloven hoof (100% `fl_lower`)
PART_HOOF_FR = 10  # Front-right cloven hoof (100% `fr_lower`)
PART_HOOF_BL = 11  # Back-left cloven hoof (100% `bl_lower`)
PART_HOOF_BR = 12  # Back-right cloven hoof (100% `br_lower`)
PART_TAIL    = 13  # Short bobbed moose tail

# Timid/huntable animation layout matching `meadow_deer` (20 frames x 8 dirs = 160 frames)
MOOSE_ANIMS = [("stance", 4), ("run", 8), ("block", 2), ("die", 6)]

# Exact 15-bone quadruped armature hierarchy (topological parent-before-child)
MOOSE_BONE_HIERARCHY = (
    ("root",      None,       (0.0,  0.0,  0.10)),
    ("pelvis",    "root",     (0.0,  0.10, 0.0)),
    ("chest",     "pelvis",   (0.0, -0.10, 0.0)),
    ("neck",      "chest",    (0.0, -0.09, 0.04)),
    ("head",      "neck",     (0.0, -0.10, 0.0)),
    ("fl_upper",  "chest",    (0.0,  0.0, -0.10)),
    ("fl_lower",  "fl_upper", (0.0,  0.0, -0.10)),
    ("fr_upper",  "chest",    (0.0,  0.0, -0.10)),
    ("fr_lower",  "fr_upper", (0.0,  0.0, -0.10)),
    ("bl_upper",  "pelvis",   (0.0,  0.0, -0.10)),
    ("bl_lower",  "bl_upper", (0.0,  0.0, -0.10)),
    ("br_upper",  "pelvis",   (0.0,  0.0, -0.10)),
    ("br_lower",  "br_upper", (0.0,  0.0, -0.10)),
    ("tail_base", "pelvis",   (0.0,  0.08, 0.0)),
    ("tail_tip",  "tail_base",(0.0,  0.08, 0.0)),
)

MOOSE_BONE_NAMES = tuple(b[0] for b in MOOSE_BONE_HIERARCHY)

# Exact anatomical joint coordinates in voxel space (Z = 0 ground plane)
MOOSE_JOINTS_V = {
    "root":      (  0.0,   0.0,  0.0),
    "pelvis":    (  0.0,  26.0, 72.0),
    "chest":     (  0.0, -18.0, 76.0),
    "neck":      (  0.0, -34.0, 82.0),
    "head":      (  0.0, -51.0, 96.0),
    "fl_upper":  ( 11.6, -20.5, 69.0),
    "fl_lower":  ( 10.4, -22.0, 32.5),
    "fr_upper":  (-11.6, -18.5, 69.0),
    "fr_lower":  (-10.4, -17.5, 32.5),
    "bl_upper":  ( 11.6,  36.0, 69.0),
    "bl_lower":  ( 10.6,  43.0, 33.5),
    "br_upper":  (-11.6,  37.0, 69.0),
    "br_lower":  (-10.6,  47.5, 33.5),
    "tail_base": (  0.0,  53.0, 76.0),
    "tail_tip":  (  0.0,  59.0, 69.0),
}

# Module-level rig metadata cache keyed by armature object name
_RIG_META: dict[str, dict] = {}


# -----------------------------------------------------------------------------
# Helper: Sculpt Broad Scooped Palmate Antler Shovel + Tines
# -----------------------------------------------------------------------------

def _add_palmate_antler(canvas: VoxelCanvas, sx: float, col_antler) -> None:
    """Sculpt one side (`sx` = +1 left or -1 right) of a massive palmate bull moose antler."""
    asym_z = 1.2 if sx > 0.0 else -0.9
    asym_y = -0.8 if sx > 0.0 else 0.7

    # 1. Thick knobby burr / coronet at skull pedicle + sturdy outward main beam
    sl_b, xb, yb, zb = canvas.bbox_slice(
        min(sx * 7.0, sx * 27.0) - 5.0,
        max(sx * 7.0, sx * 27.0) + 5.0,
        -58.0, -42.0,
        102.0, 122.0,
    )
    if sl_b is not None:
        burr = sd_ellipsoid(xb, yb, zb, sx * 9.2, -51.5, 107.8, 3.6, 4.1, 4.0)
        beam1 = sd_tapered_capsule(
            xb, yb, zb,
            sx * 9.0, -51.5, 107.8,
            sx * 16.5, -51.0 + asym_y * 0.3, 108.4 + asym_z * 0.2,
            3.1, 2.7,
        )
        beam2 = sd_tapered_capsule(
            xb, yb, zb,
            sx * 16.5, -51.0 + asym_y * 0.3, 108.4 + asym_z * 0.2,
            sx * 24.5, -48.5 + asym_y * 0.5, 113.0 + asym_z * 0.4,
            2.75, 3.2,
        )
        d_beam = smin(burr, smin(beam1, beam2, k=1.4), k=1.2)
        canvas.fill_mask(sl_b, d_beam <= np.float32(0.0), color=col_antler, mat=MAT_BONE, part=PART_ANTLERS)

    # 2. Forward brow palm & twin forward-upward brow tines (iconic moose front silhouette!)
    brow_inner = [
        (sx * 16.2, -51.5 + asym_y * 0.3, 108.8 + asym_z * 0.2),
        (sx * 18.0, -58.5 + asym_y * 0.4, 113.5 + asym_z * 0.4),
        (sx * 16.8, -63.5 + asym_y * 0.4, 121.5 + asym_z * 0.6),
    ]
    add_voxel_polyline(canvas, brow_inner, [2.1, 1.65, 0.95], col_antler, mat=MAT_BONE, part=PART_ANTLERS)

    brow_outer = [
        (sx * 21.5, -50.8 + asym_y * 0.4, 111.0 + asym_z * 0.3),
        (sx * 24.8, -58.2 + asym_y * 0.5, 116.5 + asym_z * 0.5),
        (sx * 24.0, -63.2 + asym_y * 0.5, 126.0 + asym_z * 0.7),
    ]
    add_voxel_polyline(canvas, brow_outer, [2.2, 1.75, 0.95], col_antler, mat=MAT_BONE, part=PART_ANTLERS)

    # Small webbed brow-palm bridge connecting the twin brow tines at their base
    sl_bp, xbp, ybp, zbp = canvas.bbox_slice(
        min(sx * 15.0, sx * 26.0) - 3.0,
        max(sx * 15.0, sx * 26.0) + 3.0,
        -61.0, -49.0,
        107.0, 120.0,
    )
    if sl_bp is not None:
        d_bp = sd_elliptic_capsule(
            xbp, ybp, zbp,
            sx * 17.5, -54.8 + asym_y * 0.4, 111.2 + asym_z * 0.3,
            sx * 23.0, -54.6 + asym_y * 0.5, 113.8 + asym_z * 0.4,
            3.2, 2.0, 3.4, 2.2,
        )
        canvas.fill_mask(sl_bp, d_bp <= np.float32(0.0), color=col_antler, mat=MAT_BONE, part=PART_ANTLERS)

    # 3. Massive Broad Scooped / Cupped PALM PLATE (Wide Flat Bone Shovel!)
    x_in, x_out = 20.5, 48.0
    x_lo = min(sx * (x_in - 3.0), sx * (x_out + 4.0))
    x_hi = max(sx * (x_in - 3.0), sx * (x_out + 4.0))
    sl_p, xp, yp, zp = canvas.bbox_slice(x_lo, x_hi, -60.0, -24.0, 108.0, 144.0)
    if sl_p is not None:
        ax = xp * np.float32(sx)  # positive lateral coordinate along this antler
        u = (ax - np.float32(x_in)) * np.float32(1.0 / (x_out - x_in))
        u_c = np.clip(u, np.float32(0.0), np.float32(1.0))

        # Palm centerline sweeps gently backward (+Y) as it extends outward
        y_mid = np.float32(-48.5 + asym_y * 0.7) + np.float32(8.5) * u_c
        # Broad paddle half-width in Y: narrow near pedicle, ~14.5v half-width (29v full width!) across mid-palm
        hy = np.float32(4.2) + np.float32(10.2) * np.sin(np.float32(math.pi) * np.power(u_c, np.float32(0.72)))
        v = (yp - y_mid) / np.maximum(hy, np.float32(1.0))
        v_c = np.clip(v, np.float32(-1.2), np.float32(1.2))

        # Scooped / cupped bone surface curving upward outward and curling up at front & rear rims
        z_surf = (
            np.float32(111.5 + asym_z * 0.5)
            + np.float32(10.5) * u_c
            + np.float32(9.2) * (u_c * u_c)
            + np.float32(4.6) * (v_c * v_c)
            - np.float32(1.6) * v_c
        )

        # Subtle bony fluting / longitudinal palm ridges
        flute = np.sin(v_c * np.float32(10.5) + u_c * np.float32(2.5)) * np.float32(0.45)
        half_thick = (np.float32(2.65) - np.float32(0.75) * u_c) * (np.float32(1.0) - np.float32(0.22) * np.minimum(v_c * v_c, np.float32(1.0))) + flute

        # Smooth organic paddle boundary in (u, v) plane
        u_dist = np.maximum(np.float32(0.0) - u, u - np.float32(1.0)) * np.float32(x_out - x_in)
        v_dist = (np.abs(v) - np.float32(1.0)) * hy
        # Slight rounded outer tip contour
        outer_round = np.maximum(np.float32(0.0), u - np.float32(0.78)) * np.float32(1.0 / 0.22)
        v_limit = np.sqrt(np.maximum(np.float32(0.08), np.float32(1.0) - np.float32(0.68) * outer_round * outer_round))
        v_dist_r = (np.abs(v) - v_limit) * hy

        dz = np.abs(zp - z_surf) - half_thick
        edge_d = np.maximum(u_dist, v_dist_r)
        palm_mask = (dz <= np.float32(0.0)) & (edge_d <= np.float32(0.6))
        canvas.fill_mask(sl_p, palm_mask, color=col_antler, mat=MAT_BONE, part=PART_ANTLERS)

    # 4. Seven Bold Upward-Curving Cream-Bone Tines Rim-Fanning Around Each Palm
    #    Span reaches X = ±54v (~108v = 1.30u), tallest crown tine reaches Z = ~151-152v (~1.82u)
    tines = [
        # (p0_root, p1_mid, p2_tip, radii)
        # 1. Front-inner palm tine
        (
            (sx * 26.5, -53.8 + asym_y * 0.5, 117.5 + asym_z * 0.5),
            (sx * 27.8, -58.2 + asym_y * 0.5, 132.0 + asym_z * 0.7),
            (sx * 26.2, -56.5 + asym_y * 0.5, 143.5 + asym_z * 0.9),
            [2.15, 1.65, 0.95],
        ),
        # 2. Front-mid palm tine
        (
            (sx * 33.5, -54.5 + asym_y * 0.6, 121.0 + asym_z * 0.6),
            (sx * 35.8, -57.2 + asym_y * 0.6, 136.0 + asym_z * 0.8),
            (sx * 34.0, -54.5 + asym_y * 0.6, 148.0 + asym_z * 1.0),
            [2.25, 1.75, 0.95],
        ),
        # 3. Front-outer palm tine
        (
            (sx * 40.5, -51.5 + asym_y * 0.7, 125.0 + asym_z * 0.7),
            (sx * 44.8, -52.5 + asym_y * 0.7, 139.0 + asym_z * 0.9),
            (sx * 43.8, -49.2 + asym_y * 0.7, 150.2 + asym_z * 1.0),
            [2.20, 1.70, 0.95],
        ),
        # 4. Outer-widest crown tine (defines ~108v = 1.30u antler span!)
        (
            (sx * 46.2, -44.2 + asym_y * 0.7, 129.0 + asym_z * 0.7),
            (sx * 51.8, -44.0 + asym_y * 0.7, 139.5 + asym_z * 0.9),
            (sx * 54.0, -42.0 + asym_y * 0.7, 148.8 + asym_z * 1.0),
            [2.15, 1.68, 0.95],
        ),
        # 5. Outer-rear tallest crown tine (defines ~151-152v = 1.82u max height!)
        (
            (sx * 45.8, -36.5 + asym_y * 0.7, 129.5 + asym_z * 0.8),
            (sx * 50.5, -34.2 + asym_y * 0.7, 141.5 + asym_z * 0.9),
            (sx * 48.8, -33.2 + asym_y * 0.7, 151.5 + asym_z * 1.0),
            [2.20, 1.72, 0.95],
        ),
        # 6. Mid-rear palm tine
        (
            (sx * 39.2, -31.8 + asym_y * 0.6, 125.5 + asym_z * 0.7),
            (sx * 42.0, -28.8 + asym_y * 0.6, 138.8 + asym_z * 0.8),
            (sx * 40.2, -29.0 + asym_y * 0.6, 149.2 + asym_z * 0.9),
            [2.15, 1.65, 0.95],
        ),
        # 7. Inner-rear palm tine
        (
            (sx * 31.2, -32.8 + asym_y * 0.5, 120.5 + asym_z * 0.5),
            (sx * 32.5, -29.8 + asym_y * 0.5, 133.5 + asym_z * 0.7),
            (sx * 30.8, -30.5 + asym_y * 0.5, 143.8 + asym_z * 0.8),
            [2.05, 1.55, 0.92],
        ),
    ]
    for p0, p1, p2, rads in tines:
        add_voxel_polyline(canvas, [p0, p1, p2], rads, col_antler, mat=MAT_BONE, part=PART_ANTLERS)


# -----------------------------------------------------------------------------
# Main Voxel Model Builder
# -----------------------------------------------------------------------------

def build_moose() -> VoxelCanvas:
    """Build the ultra-detailed 4x-voxel shaggy Swamp Bull Moose canvas (VOX_SIZE = 0.012u)."""
    # Span X:[-60, 60] (120v), Y:[-84, 68] (152v), Z:[0, 160] (160v)
    c = VoxelCanvas.from_bounds(-60.0, 60.0, -84.0, 68.0, 0.0, 160.0)

    col_base = hex_to_lin(MOOSE_FUR_PAL[3])
    col_dark = hex_to_lin(MOOSE_DARK_PAL[1])
    col_antler = hex_to_lin(MOOSE_ANTLER_PAL[3])
    col_hoof = hex_to_lin(MOOSE_HOOF_PAL[1])
    col_nose = hex_to_lin(MOOSE_NOSE_HEX)
    col_eye = hex_to_lin(MOOSE_EYE_HEX)

    # -------------------------------------------------------------------------
    # 1. Massive Shaggy Humped Torso (High Withers -> Sloping Back -> Heavy Haunches)
    # -------------------------------------------------------------------------
    def moose_torso_sdf(x, y, z):
        # Deep massive barrel chest (belly Z ~ 48v, width ~ 39v)
        chest = sd_rotated_ellipsoid(x, y, z, 0.0, -18.5, 72.5, 19.2, 23.5, 23.8, rot=(-6.0, 0.0, 0.0))
        # Iconic high humped moose withers rising to Z ~ 103-104v above forelegs!
        withers = sd_rotated_ellipsoid(x, y, z, 0.0, -17.5, 91.5, 14.5, 20.0, 12.8, rot=(-12.0, 0.0, 0.0))
        hump_crest = sd_elliptic_capsule(x, y, z, 0.0, -27.0, 92.5, 0.0, 6.0, 89.0, 10.5, 10.2, 11.2, 9.2)
        # Heavy mid-barrel ribcage sloping slightly downward toward hindquarters
        barrel = sd_elliptic_capsule(x, y, z, 0.0, -16.0, 74.5, 0.0, 24.0, 72.0, 18.2, 21.5, 16.0, 17.2)
        # Muscular compact hindquarters / rump (crest Z ~ 88v -> classic moose rear slope)
        rump = sd_rotated_ellipsoid(x, y, z, 0.0, 35.0, 71.5, 17.0, 19.8, 17.4, rot=(12.0, 0.0, 0.0))
        # Broad heavy forward-projecting shaggy brisket
        brisket = sd_rotated_ellipsoid(x, y, z, 0.0, -32.0, 68.5, 15.2, 13.5, 16.5, rot=(16.0, 0.0, 0.0))

        d = smin(chest, barrel, k=6.5)
        d = smin(d, withers, k=6.0)
        d = smin(d, hump_crest, k=5.5)
        d = smin(d, rump, k=6.0)
        d = smin(d, brisket, k=5.5)

        # Gentle natural ungulate abdominal tuck just ahead of the thighs
        tuck = sd_ellipsoid(x, y, z, 0.0, 18.0, 44.0, 16.5, 13.5, 9.5)
        d = smax(d, -tuck, k=3.5)
        return d

    add_stepped_fur_shell(
        c, moose_torso_sdf,
        bounds=(-24.0, 24.0, -48.0, 58.0, 44.0, 108.0),
        color=col_base, mat=MAT_FUR, part=PART_TORSO,
        tuft_amp=2.15, tuft_scale=(3.2, 5.8, 3.2),
        ridge_amp=0.92, ridge_freq=0.34, seed=401,
    )

    # Shaggy stepped mane tufts along the humped withers crest (gives iconic bulky moose silhouette!)
    mane_spine = [
        (-31.0, 96.5, 6.5, 3.2, 4.0, 3.0, [0.0, -5.2, 5.2]),
        (-24.0, 99.5, 7.5, 2.5, 4.4, 3.3, [0.0, -6.2, 6.2]),
        (-16.0, 101.0, 8.0, 1.5, 4.5, 3.4, [0.0, -6.8, 6.8]),
        ( -7.5, 99.0, 8.5, 0.0, 4.2, 3.1, [0.0, -6.4, 6.4]),
        (  1.5, 95.5, 8.5, -1.5, 3.8, 2.8, [0.0, -5.6, 5.6]),
    ]
    for ym, zm, dy, dz, r0, r1, xs in mane_spine:
        for xo in xs:
            add_curved_spike(
                c,
                (xo, ym, zm),
                (xo * 1.06, ym + dy * 0.55, zm + dz * 0.65),
                (xo * 1.08, ym + dy, zm + dz * 0.25 - 1.5),
                r0=r0, r1=r1, r2=1.1,
                color=col_base, mat=MAT_FUR, part=PART_TORSO,
                rx_ratio=0.82, tip_sharp=1.08,
            )

    # Thick cascading shaggy shoulder, chest & flank fur clumps (like reference 3/4 & side views!)
    for sx in (-1.0, 1.0):
        shaggy_rows = [
            # Upper shoulder / withers drape
            (-26.0, 84.0, 14.5, 5.5, -6.5, 3.6, 2.6),
            (-18.0, 86.0, 15.8, 6.0, -7.0, 3.8, 2.8),
            ( -9.0, 84.5, 16.0, 6.5, -6.5, 3.6, 2.6),
            # Heavy mid-shoulder & flank hanging tufts
            (-28.0, 71.0, 16.5, 4.5, -9.5, 3.8, 2.7),
            (-18.0, 70.0, 18.2, 5.5, -9.5, 4.0, 2.9),
            ( -7.0, 70.0, 17.5, 6.5, -8.5, 3.7, 2.7),
            (  5.0, 70.5, 16.5, 7.0, -7.5, 3.5, 2.5),
            ( 17.0, 71.0, 16.0, 7.0, -7.0, 3.4, 2.4),
            ( 29.0, 71.5, 16.2, 6.5, -7.5, 3.5, 2.5),
            # Deep lower chest / brisket shaggy apron
            (-27.0, 57.5, 14.2, 3.5, -9.0, 3.6, 2.5),
            (-17.0, 56.5, 15.5, 4.5, -8.8, 3.7, 2.6),
            ( -6.0, 58.0, 15.0, 5.5, -7.8, 3.4, 2.4),
            (  6.0, 59.5, 14.5, 6.0, -7.0, 3.2, 2.2),
            ( 28.0, 59.5, 15.0, 5.5, -8.5, 3.4, 2.4),
        ]
        for yr, zr, xr, dy, dz, r0, r1 in shaggy_rows:
            x0 = sx * xr
            add_curved_spike(
                c,
                (x0, yr, zr),
                (x0 + sx * 1.9, yr + dy * 0.55, zr + dz * 0.55),
                (x0 + sx * 2.2, yr + dy, zr + dz),
                r0=r0, r1=r1, r2=1.0,
                color=col_base, mat=MAT_FUR, part=PART_TORSO,
                rx_ratio=0.78, tip_sharp=1.10,
            )

    # -------------------------------------------------------------------------
    # 2. Thick Muscular Bull Neck, Shaggy Chest Ruff & Hanging Throat Bell (Dewlap)
    # -------------------------------------------------------------------------
    def moose_neck_sdf(x, y, z):
        # Forward-thrusting massive bull neck
        neck_core = sd_elliptic_capsule(x, y, z, 0.0, -28.0, 79.0, 0.0, -50.5, 92.5, 13.5, 16.5, 9.4, 11.4)
        neck_crest = sd_elliptic_capsule(x, y, z, 0.0, -26.5, 91.0, 0.0, -49.0, 99.5, 9.2, 9.5, 7.6, 8.2)
        throat_base = sd_elliptic_capsule(x, y, z, 0.0, -30.5, 67.5, 0.0, -45.0, 81.5, 11.0, 10.0, 7.2, 7.4)
        d = smin(neck_core, neck_crest, k=4.5)
        d = smin(d, throat_base, k=4.2)
        return d

    add_stepped_fur_shell(
        c, moose_neck_sdf,
        bounds=(-18.0, 18.0, -56.0, -22.0, 58.0, 106.0),
        color=col_base, mat=MAT_FUR, part=PART_NECK,
        tuft_amp=2.0, tuft_scale=(3.0, 5.2, 3.0),
        ridge_amp=0.85, ridge_freq=0.36, seed=417,
    )

    # Signature hanging Moose Throat Bell (Dewlap) dangling cleanly beneath jaw/throat!
    sl_dl, xdl, ydl, zdl = c.bbox_slice(-10.0, 10.0, -60.0, -46.0, 58.0, 90.0)
    if sl_dl is not None:
        bell_core = sd_elliptic_capsule(xdl, ydl, zdl, 0.0, -52.5, 86.0, 0.0, -54.2, 68.0, 4.2, 4.8, 2.6, 3.4)
        bell_tip = sd_ellipsoid(xdl, ydl, zdl, 0.0, -54.5, 66.0, 2.5, 3.2, 4.2)
        d_bell = smin(bell_core, bell_tip, k=2.2)
        n_bell = value_noise_3d(xdl, ydl, zdl, scale=(2.4, 3.2, 3.2), seed=431) - np.float32(0.5)
        d_bell = d_bell - n_bell * np.float32(1.3)
        c.fill_mask(sl_dl, d_bell <= np.float32(0.0), color=col_dark, mat=MAT_FUR, part=PART_NECK)

    # Shaggy dewlap tip tufts + cascading front brisket mane (leaving a crisp throat notch behind bell!)
    dewlap_tufts = [
        (-54.2, 75.0, -0.8, -13.5, 2.8, 2.1, [0.0, -2.0, 2.0]),
        (-40.5, 76.0, -2.0, -10.5, 3.5, 2.6, [0.0, -5.2, 5.2]),
        (-38.0, 68.5, -2.5, -11.0, 3.9, 2.8, [0.0, -6.4, 6.4]),
        (-35.5, 60.5, -2.5, -10.5, 3.9, 2.8, [0.0, -6.8, 6.8]),
        (-33.5, 53.5, -1.8,  -8.5, 3.5, 2.4, [0.0, -5.6, 5.6]),
    ]
    for yr, zr, dy, dz, r0, r1, xs in dewlap_tufts:
        for xo in xs:
            add_curved_spike(
                c,
                (xo, yr, zr),
                (xo * 1.08, yr + dy * 0.75, zr + dz * 0.55),
                (xo * 1.05, yr + dy * 0.45, zr + dz),
                r0=r0, r1=r1, r2=1.0,
                color=col_dark, mat=MAT_FUR, part=PART_NECK,
                rx_ratio=0.82, tip_sharp=1.12,
            )

    # -------------------------------------------------------------------------
    # 3. Four Long, Strong Articulated Moose Legs & Dark Cloven Hooves (Z = 0)
    # -------------------------------------------------------------------------
    # Front Legs (muscular shaggy upper forearms -> crisp knees -> dark shins -> cloven hooves)
    front_legs = [
        ( 1.0, -20.5, -23.5, PART_LEG_FL, PART_HOOF_FL),
        (-1.0, -18.5, -18.5, PART_LEG_FR, PART_HOOF_FR),
    ]
    for sx, y_sh, y_hoof, leg_part, hoof_part in front_legs:
        pts = [
            (sx * 11.8, y_sh + 0.5,   71.5),  # heavy shoulder blending cleanly into chest
            (sx * 11.2, y_sh + 2.2,   51.5),  # muscular elbow/forearm
            (sx * 10.4, y_hoof + 1.5, 32.5),  # crisp carpal knee
            (sx * 10.0, y_hoof + 1.0, 13.5),  # sturdy lower cannon
            (sx * 10.0, y_hoof + 0.0,  6.2),  # fetlock
        ]
        rads = [8.2, 5.9, 4.1, 3.3, 3.5]
        add_tapered_limb(
            c, pts, rads, col_base, mat=MAT_FUR, part=leg_part,
            joint_bulge=0.85, rough_amp=0.55, rough_seed=int(160 + sx * 10),
        )
        # Shaggy elbow feathering tufts
        for tz in (64.0, 56.5):
            add_curved_spike(
                c,
                (sx * 13.5, y_sh + 2.5, tz),
                (sx * 15.2, y_sh + 6.5, tz - 4.0),
                (sx * 14.8, y_sh + 8.5, tz - 8.5),
                r0=3.2, r1=2.3, r2=0.95,
                color=col_base, mat=MAT_FUR, part=leg_part,
                rx_ratio=0.78,
            )
        # Cloven dark hoof strictly grounded at Z = 0
        add_paw_or_hoof(
            c, sx * 10.0, y_hoof - 1.0,
            width=3.8, length=5.0, height=6.4,
            color=col_hoof, kind="hoof", mat=MAT_HORN, part=hoof_part,
        )
        # Subtle dark rear dewclaws above heel
        sl_dc, xdc, ydc, zdc = c.bbox_slice(sx * 10.0 - 4.0, sx * 10.0 + 4.0, y_hoof, y_hoof + 6.5, 5.0, 11.0)
        if sl_dc is not None:
            dc_l = sd_tapered_capsule(xdc, ydc, zdc, sx * 10.0 + 1.6, y_hoof + 2.2, 9.0, sx * 10.0 + 1.8, y_hoof + 3.8, 6.2, 1.1, 0.6)
            dc_r = sd_tapered_capsule(xdc, ydc, zdc, sx * 10.0 - 1.6, y_hoof + 2.2, 9.0, sx * 10.0 - 1.8, y_hoof + 3.8, 6.2, 1.1, 0.6)
            c.fill_mask(sl_dc, np.minimum(dc_l, dc_r) <= np.float32(0.0), color=col_hoof, mat=MAT_HORN, part=hoof_part)

    # Hind Legs (muscular thighs -> stifle -> angled moose hock -> sturdy dark cannon -> cloven hooves)
    hind_legs = [
        ( 1.0, 36.0, 37.0, PART_LEG_BL, PART_HOOF_BL),
        (-1.0, 37.0, 41.5, PART_LEG_BR, PART_HOOF_BR),
    ]
    for sx, y_hip, y_hoof, leg_part, hoof_part in hind_legs:
        pts = [
            (sx * 11.8, y_hip,        72.0),  # powerful upper thigh
            (sx * 11.2, y_hip - 4.5,  53.0),  # muscular stifle
            (sx * 10.6, y_hoof + 6.0, 33.5),  # crisp articulated hind hock
            (sx * 10.2, y_hoof + 1.4, 13.5),  # sturdy hind cannon
            (sx * 10.2, y_hoof + 0.0,  6.2),  # fetlock
        ]
        rads = [9.2, 6.5, 4.3, 3.4, 3.6]
        add_tapered_limb(
            c, pts, rads, col_base, mat=MAT_FUR, part=leg_part,
            joint_bulge=0.85, rough_amp=0.55, rough_seed=int(180 + sx * 10),
        )
        # Shaggy haunch/thigh feathering tufts
        for tz in (64.0, 56.0):
            add_curved_spike(
                c,
                (sx * 13.6, y_hip + 3.5, tz),
                (sx * 15.2, y_hip + 7.5, tz - 4.0),
                (sx * 14.5, y_hip + 9.5, tz - 8.5),
                r0=3.4, r1=2.4, r2=0.95,
                color=col_base, mat=MAT_FUR, part=leg_part,
                rx_ratio=0.78,
            )
        add_paw_or_hoof(
            c, sx * 10.2, y_hoof - 1.0,
            width=3.8, length=5.0, height=6.4,
            color=col_hoof, kind="hoof", mat=MAT_HORN, part=hoof_part,
        )
        sl_dc, xdc, ydc, zdc = c.bbox_slice(sx * 10.2 - 4.0, sx * 10.2 + 4.0, y_hoof, y_hoof + 6.5, 5.0, 11.0)
        if sl_dc is not None:
            dc_l = sd_tapered_capsule(xdc, ydc, zdc, sx * 10.2 + 1.6, y_hoof + 2.2, 9.0, sx * 10.2 + 1.8, y_hoof + 3.8, 6.2, 1.1, 0.6)
            dc_r = sd_tapered_capsule(xdc, ydc, zdc, sx * 10.2 - 1.6, y_hoof + 2.2, 9.0, sx * 10.2 - 1.8, y_hoof + 3.8, 6.2, 1.1, 0.6)
            c.fill_mask(sl_dc, np.minimum(dc_l, dc_r) <= np.float32(0.0), color=col_hoof, mat=MAT_HORN, part=hoof_part)

    # -------------------------------------------------------------------------
    # 4. Iconic Moose Head: Heavy Brow, Convex Roman Snout, Bulbous Overhanging Muzzle, Ears & Eyes
    # -------------------------------------------------------------------------
    sl_h, xh, yh, zh = c.bbox_slice(-24.0, 24.0, -82.0, -40.0, 76.0, 116.0)
    if sl_h is not None:
        # Broad heavy cranium
        skull = sd_rotated_ellipsoid(xh, yh, zh, 0.0, -54.0, 99.0, 9.4, 11.2, 9.2, rot=(20.0, 0.0, 0.0))
        # Prominent supraorbital brow ridge over eyes
        brow = sd_ellipsoid(xh, yh, zh, 0.0, -58.0, 102.2, 8.8, 5.2, 3.8)
        # Long convex Roman nasal bridge sloping down-forward
        snout_bridge = sd_elliptic_capsule(xh, yh, zh, 0.0, -57.0, 98.8, 0.0, -71.8, 90.2, 6.6, 7.0, 5.8, 6.4)
        roman_arch = sd_rotated_ellipsoid(xh, yh, zh, 0.0, -66.5, 94.8, 5.2, 7.5, 4.6, rot=(26.0, 0.0, 0.0))
        # Wide pendulous bulbous overhanging upper lip / moose muzzle!
        muzzle_bulb = sd_rotated_ellipsoid(xh, yh, zh, 0.0, -73.8, 86.2, 6.5, 5.4, 5.8, rot=(14.0, 0.0, 0.0))
        lip_overhang = sd_rounded_box(xh, yh, zh, 0.0, -74.5, 83.6, 5.4, 3.6, 3.2, r=1.8)
        # Flared lateral nostril swells
        nos_l = sd_ellipsoid(xh, yh, zh,  4.0, -75.2, 87.2, 2.8, 2.8, 2.6)
        nos_r = sd_ellipsoid(xh, yh, zh, -4.0, -75.2, 87.2, 2.8, 2.8, 2.6)
        # Recessed lower jaw & shaggy chin beneath overhanging muzzle
        jaw = sd_elliptic_capsule(xh, yh, zh, 0.0, -53.5, 90.8, 0.0, -69.5, 83.0, 6.0, 4.2, 4.0, 2.8)
        # Thick furry pedicle bases on top-sides of skull
        ped_l = sd_tapered_capsule(xh, yh, zh,  5.2, -52.5, 104.0,  9.2, -51.5, 107.8, 3.8, 3.3)
        ped_r = sd_tapered_capsule(xh, yh, zh, -5.2, -52.5, 104.0, -9.2, -51.5, 107.8, 3.8, 3.3)

        hd = smin(skull, brow, k=2.5)
        hd = smin(hd, snout_bridge, k=2.8)
        hd = smin(hd, roman_arch, k=2.5)
        hd = smin(hd, muzzle_bulb, k=2.4)
        hd = smin(hd, lip_overhang, k=2.0)
        hd = smin(hd, np.minimum(nos_l, nos_r), k=1.5)
        hd = smin(hd, jaw, k=2.2)
        hd = smin(hd, np.minimum(ped_l, ped_r), k=1.6)

        # Subtle coarse facial fur roughness (smoother toward velvety nose tip)
        n_hd = value_noise_3d(xh, yh, zh, scale=(2.8, 3.8, 2.8), seed=455) - np.float32(0.5)
        rough_w = np.clip((yh + np.float32(70.0)) * np.float32(1.0 / 12.0), np.float32(0.15), np.float32(1.0))
        hd = hd - n_hd * np.float32(1.1) * rough_w

        # Carve distinct dark nostril slits & mouth crease
        naris_l = sd_ellipsoid(xh, yh, zh,  4.2, -77.6, 87.2, 1.3, 1.4, 1.2)
        naris_r = sd_ellipsoid(xh, yh, zh, -4.2, -77.6, 87.2, 1.3, 1.4, 1.2)
        mouth_slit = sd_box(xh, yh, zh, 0.0, -72.0, 82.0, 5.2, 4.0, 0.75)
        hd = np.maximum(hd, -np.minimum(naris_l, naris_r))
        hd = np.maximum(hd, -mouth_slit)

        c.fill_mask(sl_h, hd <= np.float32(0.0), color=col_base, mat=MAT_FUR, part=PART_HEAD)

        # Dark velvety nose pad & nostril muzzle zone (`MOOSE_NOSE_HEX`, `MAT_HORN`)
        nose_pad = sd_rounded_box(xh, yh, zh, 0.0, -75.8, 86.4, 5.8, 3.6, 4.4, r=1.8)
        nose_mask = c.occ[sl_h] & (c.part[sl_h] == np.uint8(PART_HEAD)) & (nose_pad <= np.float32(0.0))
        c.mat[sl_h] = np.where(nose_mask, np.uint8(MAT_HORN), c.mat[sl_h])
        c.rgb[sl_h] = np.where(nose_mask[..., None], col_nose, c.rgb[sl_h])

        # Small glossy dark moose eyes tucked cleanly under heavy brow ridges (`MAT_EYE`)
        for sx in (-1.0, 1.0):
            eye_socket = sd_sphere(xh, yh, zh, sx * 7.2, -59.5, 98.8, 2.3)
            c.paint_mask(sl_h, eye_socket <= np.float32(0.0), color=hex_to_lin(MOOSE_DARK_PAL[0]))
            eye = sd_sphere(xh, yh, zh, sx * 7.7, -59.8, 98.9, 1.65)
            c.fill_mask(sl_h, eye <= np.float32(0.0), color=col_eye, mat=MAT_EYE, part=PART_HEAD)

    # Shaggy cheek / jaw tufts framing the heavy head
    for sx in (-1.0, 1.0):
        add_curved_spike(
            c,
            (sx * 7.5, -54.5, 92.5),
            (sx * 9.5, -50.0, 89.5),
            (sx * 9.2, -46.5, 86.0),
            r0=2.8, r1=2.1, r2=0.9,
            color=col_base, mat=MAT_FUR, part=PART_HEAD,
        )

    # Prominent large flared moose ears angling outward clearly beneath the antler pedicles
    for sx in (-1.0, 1.0):
        add_curved_spike(
            c,
            (sx * 7.2, -48.5, 99.6),
            (sx * 15.6, -45.8, 103.5),
            (sx * 22.5, -43.8, 106.4),
            r0=4.2, r1=3.9, r2=1.1,
            color=hex_to_lin(MOOSE_FUR_PAL[2]), mat=MAT_FUR, part=PART_HEAD,
            rx_ratio=0.56, tip_sharp=1.08,
        )
        # Concave darker inner-ear fur on the front (-Y) face of each ear
        sl_e, xe, ye, ze = c.bbox_slice(
            min(sx * 7.5, sx * 22.0) - 2.5,
            max(sx * 7.5, sx * 22.0) + 2.5,
            -51.5, -42.0,
            98.0, 108.5,
        )
        if sl_e is not None:
            ie = sd_tapered_capsule(
                xe, ye, ze,
                sx * 9.2, -49.4, 100.8,
                sx * 19.5, -45.6, 105.0,
                2.2, 0.9,
            )
            c.paint_mask(sl_e, ie <= np.float32(0.0), color=hex_to_lin(MOOSE_DARK_PAL[2]))

    # -------------------------------------------------------------------------
    # 5. Massive Broad PALMATE Antlers (Left & Right Shovels + 9 Points Per Side!)
    # -------------------------------------------------------------------------
    for sx in (-1.0, 1.0):
        _add_palmate_antler(c, sx, col_antler)

    # -------------------------------------------------------------------------
    # 6. Short Bobbed Moose Tail (firmly rooted into rear rump)
    # -------------------------------------------------------------------------
    sl_t, xt, yt, zt = c.bbox_slice(-8.0, 8.0, 48.0, 64.0, 62.0, 82.0)
    if sl_t is not None:
        tail_d = sd_elliptic_capsule(xt, yt, zt, 0.0, 50.5, 76.0, 0.0, 59.0, 67.5, 4.2, 4.0, 2.3, 2.5)
        n_t = value_noise_3d(xt, yt, zt, scale=(2.5, 2.5, 2.5), seed=479) - np.float32(0.5)
        tail_d = tail_d - n_t * np.float32(0.85)
        c.fill_mask(sl_t, tail_d <= np.float32(0.0), color=col_dark, mat=MAT_FUR, part=PART_TAIL)

    # -------------------------------------------------------------------------
    # 7. Rich Layered Shaggy Fur & Palmate Antler Palette Shading
    # -------------------------------------------------------------------------
    X, Y, Z = c.coords()
    n_macro = fbm_fur_noise(X, Y - np.float32(0.35) * Z, Z, scale=(4.5, 7.5, 4.5), seed=505)
    n_micro = value_noise_3d(X, Y, Z, scale=(2.2, 3.4, 2.2), seed=606)
    mottle = np.clip(n_macro * np.float32(0.70) + n_micro * np.float32(0.30), np.float32(0.0), np.float32(1.0))

    # A. Shaggy Body / Neck / Head / Leg / Tail Fur
    fur_mask = c.occ & (c.mat == np.uint8(MAT_FUR))

    # Warm umber/chestnut sunlit highlights along the high humped withers, upper back & brow
    withers_lift = (
        np.clip((Z - np.float32(80.0)) * np.float32(1.0 / 20.0), 0.0, 1.0)
        * np.clip(np.float32(1.0) - np.abs(Y + np.float32(14.0)) * np.float32(1.0 / 38.0), 0.25, 1.0)
    )
    upper_flank_lift = (
        np.clip((Z - np.float32(62.0)) * np.float32(1.0 / 24.0), 0.0, 1.0)
        * np.clip(np.abs(X) * np.float32(1.0 / 16.0), 0.0, 1.0)
    )
    # Deep dark-espresso shading on lower legs/shins, deep brisket/dewlap, belly & muzzle tip
    lower_leg_dark = np.clip((np.float32(38.0) - Z) * np.float32(1.0 / 30.0), 0.0, 1.0)
    belly_dark = (
        np.clip((np.float32(60.0) - Z) * np.float32(1.0 / 14.0), 0.0, 1.0)
        * np.where((c.part == np.uint8(PART_TORSO)) | (c.part == np.uint8(PART_NECK)), np.float32(1.0), np.float32(0.0))
    )
    dewlap_dark = np.where(
        (c.part == np.uint8(PART_NECK)) & (Z < np.float32(81.0)) & (Y < np.float32(-37.0)),
        np.float32(0.32),
        np.float32(0.0),
    )
    snout_dark = np.where(
        c.part == np.uint8(PART_HEAD),
        np.clip((-Y - np.float32(62.0)) * np.float32(1.0 / 13.0), 0.0, 1.0) * np.float32(0.36),
        np.float32(0.0),
    )
    tail_dark = np.where(c.part == np.uint8(PART_TAIL), np.float32(0.28), np.float32(0.0))

    t_fur = (
        np.float32(0.46)
        + withers_lift * np.float32(0.28)
        + upper_flank_lift * np.float32(0.14)
        - lower_leg_dark * np.float32(0.38)
        - belly_dark * np.float32(0.24)
        - dewlap_dark
        - snout_dark
        - tail_dark
        + (mottle - np.float32(0.5)) * np.float32(0.46)
    )
    t_fur = np.clip(t_fur, np.float32(0.0), np.float32(1.0))

    # Full Moose dark-to-warm-umber ramp combining MOOSE_DARK_PAL + MOOSE_FUR_PAL
    moose_fur_ramp = [
        MOOSE_DARK_PAL[0],
        MOOSE_DARK_PAL[1],
        MOOSE_FUR_PAL[0],
        MOOSE_FUR_PAL[1],
        MOOSE_FUR_PAL[2],
        MOOSE_FUR_PAL[3],
        MOOSE_FUR_PAL[4],
        MOOSE_FUR_PAL[5],
    ]
    painted_fur = palette_lookup(t_fur, moose_fur_ramp)
    c.rgb[fur_mask] = painted_fur[fur_mask]

    # Re-preserve dark concave inner-ear fur accent & eye socket rim
    ear_inner = (
        fur_mask
        & (c.part == np.uint8(PART_HEAD))
        & (np.abs(X) > np.float32(8.5))
        & (Z > np.float32(98.5))
        & (Y < np.float32(-45.5))
    )
    c.rgb[ear_inner] = palette_lookup(np.clip(mottle[ear_inner] * np.float32(0.7), 0.0, 1.0), MOOSE_DARK_PAL)

    # B. Palmate Antlers — weathered tan burr -> broad warm-tan palm -> pale cream-ivory tine tips!
    ant_mask = c.occ & (c.part == np.uint8(PART_ANTLERS))
    if np.any(ant_mask):
        ax_norm = np.clip((np.abs(X) - np.float32(9.0)) * np.float32(1.0 / 38.0), 0.0, 1.0)
        az_norm = np.clip((Z - np.float32(107.0)) * np.float32(1.0 / 40.0), 0.0, 1.0)
        ant_noise = value_noise_3d(X, Y, Z, scale=(2.8, 4.0, 3.2), seed=707)
        t_ant = np.clip(
            az_norm * np.float32(0.62)
            + ax_norm * np.float32(0.28)
            + (ant_noise - np.float32(0.5)) * np.float32(0.24),
            np.float32(0.0),
            np.float32(1.0),
        )
        c.rgb[ant_mask] = palette_lookup(t_ant[ant_mask], MOOSE_ANTLER_PAL)

    # C. Mottled Dark Cloven Hooves & Nose Pad
    hoof_mask = c.occ & (
        (c.part == np.uint8(PART_HOOF_FL))
        | (c.part == np.uint8(PART_HOOF_FR))
        | (c.part == np.uint8(PART_HOOF_BL))
        | (c.part == np.uint8(PART_HOOF_BR))
    )
    if np.any(hoof_mask):
        t_hoof = np.clip(
            Z * np.float32(1.0 / 8.0) + (n_micro - np.float32(0.5)) * np.float32(0.30),
            np.float32(0.0),
            np.float32(1.0),
        )
        c.rgb[hoof_mask] = palette_lookup(t_hoof[hoof_mask], MOOSE_HOOF_PAL)

    # Clean stray 1-voxel islands while protecting eyes, antlers, hooves, head & tail
    protect = (
        (c.mat == np.uint8(MAT_EYE))
        | (c.part == np.uint8(PART_ANTLERS))
        | (c.part == np.uint8(PART_HEAD))
        | (c.part == np.uint8(PART_TAIL))
        | hoof_mask
    )
    c.clean(protect_mask=protect, passes=1)

    # Tactile dark-medieval AO & directional fur-clump shading bake
    bake_animal_tactile_shading(
        c,
        ao_radius=5,
        pocket_strength=0.26,
        underside_strength=0.14,
        top_lift=0.11,
        crevice_warmth=(0.76, 0.90, 1.06),
    )
    return c


# -----------------------------------------------------------------------------
# Region-Isolated 15-Bone Smooth Skinning Weights
# -----------------------------------------------------------------------------

def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    inv = np.float32(1.0 / max(abs(float(edge1 - edge0)), 1e-6))
    t = np.clip((x - np.float32(edge0)) * inv, np.float32(0.0), np.float32(1.0))
    return (t * t * (np.float32(3.0) - np.float32(2.0) * t)).astype(np.float32)


def compute_moose_weights(
    xv: np.ndarray,
    yv: np.ndarray,
    zv: np.ndarray,
    parts: np.ndarray,
) -> dict[str, np.ndarray]:
    """Compute strictly normalized, region-isolated weights for all 14 deforming bones."""
    n = len(xv)
    weights = {b: np.zeros(n, dtype=np.float32) for b in MOOSE_BONE_NAMES if b != "root"}

    # 1. Palmate Antlers -> 100% rigid on `head`
    is_ant = parts == np.uint8(PART_ANTLERS)
    if np.any(is_ant):
        weights["head"][is_ant] = np.float32(1.0)

    # 2. Head (skull, bulbous snout, eyes, ears) -> `head` with gentle neck blend at rear
    is_head = parts == np.uint8(PART_HEAD)
    if np.any(is_head):
        t_h = np.float32(1.0) - _smoothstep(-52.5, -45.5, yv[is_head])
        weights["head"][is_head] = t_h
        weights["neck"][is_head] = np.float32(1.0) - t_h

    # 3. Neck & Hanging Dewlap -> smooth blend chest -> neck -> head
    is_neck = parts == np.uint8(PART_NECK)
    if np.any(is_neck):
        ny = yv[is_neck]
        t_nk = np.float32(1.0) - _smoothstep(-38.0, -27.0, ny)
        t_hd = (np.float32(1.0) - _smoothstep(-53.0, -47.0, ny)) * t_nk
        weights["chest"][is_neck] = np.float32(1.0) - t_nk
        weights["neck"][is_neck] = t_nk * (np.float32(1.0) - t_hd)
        weights["head"][is_neck] = t_hd

    # 4. Short Bobbed Tail -> pelvis -> tail_base -> tail_tip
    is_tail = parts == np.uint8(PART_TAIL)
    if np.any(is_tail):
        ty = yv[is_tail]
        t_tb = _smoothstep(51.0, 55.0, ty)
        t_tt = _smoothstep(56.0, 60.5, ty)
        weights["pelvis"][is_tail] = np.float32(1.0) - t_tb
        weights["tail_base"][is_tail] = t_tb * (np.float32(1.0) - t_tt)
        weights["tail_tip"][is_tail] = t_tb * t_tt

    # 5. Four Hooves -> 100% rigid on respective lower-leg bones
    for hoof_p, lo_b in (
        (PART_HOOF_FL, "fl_lower"),
        (PART_HOOF_FR, "fr_lower"),
        (PART_HOOF_BL, "bl_lower"),
        (PART_HOOF_BR, "br_lower"),
    ):
        hm = parts == np.uint8(hoof_p)
        if np.any(hm):
            weights[lo_b][hm] = np.float32(1.0)

    # 6. Four Legs -> strictly isolated per-limb (parent torso -> upper -> lower)
    for leg_p, parent_b, up_b, lo_b, sh_lo, sh_hi, kn_lo, kn_hi in (
        (PART_LEG_FL, "chest",  "fl_upper", "fl_lower", 54.0, 72.0, 26.0, 39.0),
        (PART_LEG_FR, "chest",  "fr_upper", "fr_lower", 54.0, 72.0, 26.0, 39.0),
        (PART_LEG_BL, "pelvis", "bl_upper", "bl_lower", 54.0, 72.0, 27.0, 40.0),
        (PART_LEG_BR, "pelvis", "br_upper", "br_lower", 54.0, 72.0, 27.0, 40.0),
    ):
        lm = parts == np.uint8(leg_p)
        if not np.any(lm):
            continue
        lz = zv[lm]
        t_leg = np.float32(1.0) - _smoothstep(sh_lo, sh_hi, lz)
        t_low = np.float32(1.0) - _smoothstep(kn_lo, kn_hi, lz)
        weights[parent_b][lm] = np.float32(1.0) - t_leg
        weights[up_b][lm] = t_leg * (np.float32(1.0) - t_low)
        weights[lo_b][lm] = t_leg * t_low

    # 7. Core Torso (Barrel Chest, Humped Withers, Rump) -> pelvis -> chest -> gentle front neck blend
    is_torso = parts == np.uint8(PART_TORSO)
    if np.any(is_torso):
        ty = yv[is_torso]
        t_ch = np.float32(1.0) - _smoothstep(-10.0, 18.0, ty)
        t_nk = (np.float32(1.0) - _smoothstep(-40.0, -29.0, ty)) * t_ch
        weights["pelvis"][is_torso] = np.float32(1.0) - t_ch
        weights["chest"][is_torso] = t_ch * (np.float32(1.0) - t_nk)
        weights["neck"][is_torso] = t_nk

    # Safety normalization so every vertex sums strictly to 1.0
    total = np.zeros(n, dtype=np.float32)
    for w in weights.values():
        total += w
    inv_t = np.where(total > np.float32(1e-5), np.float32(1.0) / np.maximum(total, np.float32(1e-5)), np.float32(0.0))
    for b in weights:
        weights[b] *= inv_t
    zero_m = total <= np.float32(1e-5)
    if np.any(zero_m):
        weights["chest"][zero_m] = np.float32(1.0)

    return weights


def _assign_quad_weights_fast(obj, quad_weights: dict[str, np.ndarray], quant_steps: int = 50) -> None:
    """Batch-assign quantized weights (identical across all 4 corners of each voxel face)."""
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


# -----------------------------------------------------------------------------
# Blender 15-Bone Armature Binding & Grounded Pose Application
# -----------------------------------------------------------------------------

def rig_moose(root, mesh_objs, canvas: VoxelCanvas, vox_size: float = VOX_SIZE):
    """Attach a 15-bone quadruped Blender Armature + smooth region-isolated weights to `mesh_objs`.

    Parameters
    ----------
    root : bpy.types.Object | None
        Parent root empty (from `build_blender_mesh`), if any.
    mesh_objs : list[bpy.types.Object]
        Culled-quad voxel Blender mesh objects built from `canvas`.
    canvas : VoxelCanvas
        Source voxel canvas carrying semantic `part` IDs and grid origin.
    vox_size : float
        World-space size of one voxel (default `VOX_SIZE = 0.012`).

    Returns
    -------
    bpy.types.Object
        The created 15-bone Blender Armature object (`Moose_Armature`).
    """
    import bpy
    import mathutils

    vs = float(vox_size)
    gx0, gy0, _gz0 = canvas.origin
    _height_v, k_min, _k_max = canvas.height_voxels()
    nx, ny, nz = canvas.occ.shape

    # 1. Build 15-bone quadruped armature at exact rest world coordinates
    arm_data = bpy.data.armatures.new("Moose_Armature")
    arm_obj = bpy.data.objects.new("Moose_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    if root is not None:
        arm_obj.parent = root
        arm_obj.matrix_parent_inverse.identity()
    arm_obj.location = (0.0, 0.0, 0.0)
    arm_obj.rotation_euler = (0.0, 0.0, 0.0)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    edit_bones = {}
    for bname, parent_name, tail_off in MOOSE_BONE_HIERARCHY:
        eb = arm_data.edit_bones.new(bname)
        jx, jy, jz = MOOSE_JOINTS_V[bname]
        # Shift joint Z by k_min so rest Z=0 always matches grounded mesh floor
        head = mathutils.Vector((jx * vs, jy * vs, (jz - float(k_min)) * vs))
        eb.head = head
        eb.tail = head + mathutils.Vector(tail_off)
        eb.roll = 0.0
        eb.use_connect = False
        if parent_name is not None:
            eb.parent = edit_bones[parent_name]
        edit_bones[bname] = eb

    bpy.ops.object.mode_set(mode="OBJECT")

    rest_ml = {}
    rest_ml_inv = {}
    for bname in MOOSE_BONE_NAMES:
        ml = arm_data.bones[bname].matrix_local.copy()
        rest_ml[bname] = ml
        rest_ml_inv[bname] = ml.inverted()
        pb = arm_obj.pose.bones[bname]
        pb.rotation_mode = "QUATERNION"

    # 2. Parent each voxel mesh to the armature & assign exact per-quad smooth weights
    inv_vs = np.float32(1.0 / max(vs, 1e-8))
    for obj in mesh_objs:
        obj.parent = arm_obj
        obj.matrix_parent_inverse.identity()
        obj.location = (0.0, 0.0, 0.0)
        obj.rotation_euler = (0.0, 0.0, 0.0)

        for mod in list(obj.modifiers):
            if mod.type == "ARMATURE":
                obj.modifiers.remove(mod)
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_vertex_groups = True

        obj.vertex_groups.clear()

        me = obj.data
        n_verts = len(me.vertices)
        if n_verts == 0:
            continue

        co = np.empty(n_verts * 3, dtype=np.float32)
        me.vertices.foreach_get("co", co)
        verts = co.reshape(-1, 3)

        if n_verts % 4 == 0 and len(me.polygons) == n_verts // 4:
            # Fast exact culled-quad mapping: recover each quad's parent voxel center via outward normal
            q_verts = verts.reshape(-1, 4, 3)
            q_center = q_verts.mean(axis=1)
            e1 = q_verts[:, 1, :] - q_verts[:, 0, :]
            e2 = q_verts[:, 2, :] - q_verts[:, 0, :]
            nrm = np.cross(e1, e2)
            nrm_len = np.linalg.norm(nrm, axis=1, keepdims=True)
            nrm = nrm / np.maximum(nrm_len, np.float32(1e-8))

            vox_center = q_center - np.float32(0.5 * vs) * nrm
            xv = vox_center[:, 0] * inv_vs
            yv = vox_center[:, 1] * inv_vs
            zv = vox_center[:, 2] * inv_vs

            ii = np.clip(np.rint(xv - np.float32(gx0)).astype(np.int32), 0, nx - 1)
            jj = np.clip(np.rint(yv - np.float32(gy0)).astype(np.int32), 0, ny - 1)
            kk = np.clip(np.rint(zv - np.float32(0.5) + np.float32(k_min)).astype(np.int32), 0, nz - 1)
            parts = canvas.part[ii, jj, kk]

            q_weights = compute_moose_weights(xv, yv, zv + np.float32(k_min), parts)
            _assign_quad_weights_fast(obj, q_weights, quant_steps=50)
        else:
            # Generic per-vertex fallback for any non-quad mesh
            xv = verts[:, 0] * inv_vs
            yv = verts[:, 1] * inv_vs
            zv = verts[:, 2] * inv_vs
            ii = np.clip(np.rint(xv - np.float32(gx0)).astype(np.int32), 0, nx - 1)
            jj = np.clip(np.rint(yv - np.float32(gy0)).astype(np.int32), 0, ny - 1)
            kk = np.clip(np.rint(zv - np.float32(0.5) + np.float32(k_min)).astype(np.int32), 0, nz - 1)
            parts = canvas.part[ii, jj, kk]
            v_weights = compute_moose_weights(xv, yv, zv + np.float32(k_min), parts)
            for bone_name, w_arr in v_weights.items():
                nz_idx = np.where(w_arr > np.float32(1e-4))[0]
                if len(nz_idx) == 0:
                    continue
                vg = obj.vertex_groups.get(bone_name) or obj.vertex_groups.new(name=bone_name)
                for idx in nz_idx:
                    vg.add([int(idx)], float(w_arr[idx]), "REPLACE")

    _RIG_META[arm_obj.name] = {
        "rest_ml": rest_ml,
        "rest_ml_inv": rest_ml_inv,
        "vox_size": vs,
    }
    return arm_obj


# -----------------------------------------------------------------------------
# Bull Moose Timid-Quadruped Animations (`stance`, `run`, `block`, `die`)
# -----------------------------------------------------------------------------

def _get_moose_pose(anim: str, frame_idx: int, n_frames: int) -> tuple[dict, str]:
    """Return `(pose_dict, ground_mode)` tailored to a massive shaggy Bull Moose."""
    nf = max(int(n_frames), 1)
    fi = int(frame_idx) % nf if anim in ("stance", "run") else max(0, min(int(frame_idx), nf - 1))

    if anim == "stance":
        # Heavy calm breathing, subtle regal ear/head/antler shift, tiny bobbed-tail twitch
        ph = (fi / float(nf)) * math.tau
        s = math.sin(ph)
        c = math.cos(ph)
        p = {
            "pelvis":     ( 1.2 * s, 0.0,  0.0),
            "chest":      (-1.8 * s, 0.0,  0.9 * c),
            "neck":       (-1.8 * s, 0.0,  2.4 * c),
            "head":       ( 1.8 * s, 0.8 * s, 3.6 * c),
            "tail_base":  ( 4.0 * s, 0.0,  3.0 * c),
            "tail_tip":   ( 3.5 * c, 0.0,  4.0 * s),
            "pelvis_loc": ( 0.0, 0.0, 0.008 * s),
        }
        return p, "snap_zero"

    if anim == "run":
        # Powerful heavy-striding bull moose trot / lumbering power-gallop!
        ph = (fi / float(nf)) * math.tau
        sf1 = math.sin(ph)
        cf1 = math.cos(ph)
        sf2 = math.sin(ph - 0.55)
        cf2 = math.cos(ph - 0.55)

        sh1 = math.sin(ph + math.pi + 0.20)
        ch1 = math.cos(ph + math.pi + 0.20)
        sh2 = math.sin(ph + math.pi - 0.35)
        ch2 = math.cos(ph + math.pi - 0.35)

        stride = math.cos(ph - 0.25)
        bounce = (max(0.0, math.sin(ph * 2.0 - 0.4)) ** 1.3) * 0.024
        p = {
            "pelvis":    (-8.5 * stride,  1.8 * sf1,  2.2 * sf1),
            "chest":     ( 7.5 * stride, -1.8 * sf1, -2.5 * sf1),
            # Massive neck & palmate antlers held forward & level with heavy counter-bob
            "neck":      ( 6.5 + 4.5 * stride, 0.0, -1.5 * sf1),
            "head":      (-7.5 - 4.0 * stride, 0.0,  1.5 * sf1),
            # Long powerful front legs reaching far & lifting knees cleanly
            "fl_upper":  (-32.0 * sf1 - 2.0, 0.0, 0.0),
            "fl_lower":  ( 42.0 * max(0.0, cf1) + 5.0, 0.0, 0.0),
            "fr_upper":  (-32.0 * sf2 - 2.0, 0.0, 0.0),
            "fr_lower":  ( 42.0 * max(0.0, cf2) + 5.0, 0.0, 0.0),
            # Driving muscular hind legs
            "bl_upper":  ( 30.0 * sh1 + 2.0, 0.0, 0.0),
            "bl_lower":  (-28.0 * max(0.0, -ch1) + 14.0 * max(0.0, ch1), 0.0, 0.0),
            "br_upper":  ( 30.0 * sh2 + 2.0, 0.0, 0.0),
            "br_lower":  (-28.0 * max(0.0, -ch2) + 14.0 * max(0.0, ch2), 0.0, 0.0),
            # Short bobbed tail lifted slightly during flight
            "tail_base": ( 20.0 + 8.0 * stride, 0.0, 4.0 * sf1),
            "tail_tip":  ( 10.0, 0.0, 6.0 * cf1),
            "root_loc":  ( 0.0, -0.022 * stride, bounce - 0.055),
        }
        return p, ("clamp_zero" if bounce > 0.012 else "snap_zero")

    if anim == "block":
        # Startled flinch & sharp defensive antler-toss brace ready to bolt!
        u = 0.0 if nf <= 1 else (fi / float(nf - 1))
        k = 0.55 + 0.45 * u
        toss = -1.0 if fi == 0 else 1.0
        p = {
            "pelvis":    ( -6.5 * k, 0.0, -2.0 * toss),
            "chest":     ( -4.5 * k, 2.5 * toss,  4.0 * toss),
            "neck":      (-11.0 * k, 4.0 * toss,  8.5 * k),
            "head":      ( -8.0 * toss, 8.0 * k, 10.5 * k),
            "fl_upper":  (-12.0 * k, 0.0, 0.0),
            "fl_lower":  ( 18.0 * k, 0.0, 0.0),
            "fr_upper":  ( -9.0 * k, 0.0, 0.0),
            "fr_lower":  ( 15.0 * k, 0.0, 0.0),
            "bl_upper":  (-11.0 * k, 0.0, 0.0),
            "bl_lower":  ( 16.0 * k, 0.0, 0.0),
            "br_upper":  ( -9.0 * k, 0.0, 0.0),
            "br_lower":  ( 14.0 * k, 0.0, 0.0),
            "tail_base": ( 22.0 * k, 0.0, 0.0),
            "tail_tip":  ( 10.0 * k, 0.0, 0.0),
            "root_loc":  ( 0.0, 0.04 * k, -0.018 * k),
        }
        return p, "snap_zero"

    if anim == "die":
        # Heavy 6-frame collapse onto anatomical left side, cleanly grounded at Z = 0.0
        if nf == 6:
            fall = (0.0, 0.24, 0.58, 0.86, 0.97, 1.0)[fi]
            recoil = (1.0, 0.65, 0.20, 0.0, 0.0, 0.0)[fi]
            buck = (0.25, 0.85, 0.95, 0.55, 0.25, 0.15)[fi]
        else:
            u = 1.0 if nf <= 1 else (fi / float(nf - 1))
            fall = min(1.0, max(0.0, (u - 0.05) / 0.85))
            fall = fall * fall * (3.0 - 2.0 * fall)
            recoil = max(0.0, 1.0 - u * 2.2)
            buck = math.sin(min(1.0, u * 1.1) * math.pi) * 0.9 + 0.15 * u

        roll = 85.0 * fall
        p = {
            "root":      (0.0, roll, 0.0),
            "pelvis":    (-7.0 * recoil + 4.0 * fall, 0.0,  6.0 * fall),
            "chest":     (-9.0 * recoil + 6.0 * fall, 0.0, -8.0 * fall),
            # Tilt head forward-down slightly as moose falls so palmate antlers rest naturally on ground
            "neck":      (-14.0 * recoil + 22.0 * fall, 6.0 * fall, -10.0 * fall),
            "head":      (-20.0 * recoil + 24.0 * fall, 8.0 * fall, -12.0 * fall),
            "fl_upper":  (-26.0 * buck - 18.0 * fall, 0.0, 0.0),
            "fl_lower":  ( 46.0 * buck + 24.0 * fall, 0.0, 0.0),
            "fr_upper":  (-14.0 * buck + 12.0 * fall, -14.0 * fall, 0.0),
            "fr_lower":  ( 34.0 * buck + 16.0 * fall, 0.0, 0.0),
            "bl_upper":  (-22.0 * buck - 12.0 * fall, 0.0, 0.0),
            "bl_lower":  ( 30.0 * buck + 20.0 * fall, 0.0, 0.0),
            "br_upper":  (-12.0 * buck + 16.0 * fall, -14.0 * fall, 0.0),
            "br_lower":  ( 22.0 * buck + 14.0 * fall, 0.0, 0.0),
            "tail_base": (-12.0 * fall, 0.0, 10.0 * fall),
            "tail_tip":  ( -8.0 * fall, 0.0, 12.0 * fall),
            # Keep fallen bull & wide palmate antlers cleanly centered over sprite anchor
            "root_loc":  (-0.20 * fall, 0.26 * fall, 0.0),
        }
        return p, "snap_zero"

    raise ValueError(f"Unknown moose animation: {anim!r} (expected one of stance, run, block, die)")


def _ensure_rig_meta(arm) -> dict:
    meta = _RIG_META.get(arm.name)
    if meta is not None:
        return meta
    rest_ml = {}
    rest_ml_inv = {}
    for bname in MOOSE_BONE_NAMES:
        ml = arm.data.bones[bname].matrix_local.copy()
        rest_ml[bname] = ml
        rest_ml_inv[bname] = ml.inverted()
    meta = {"rest_ml": rest_ml, "rest_ml_inv": rest_ml_inv, "vox_size": VOX_SIZE}
    _RIG_META[arm.name] = meta
    return meta


def pose_moose(arm, anim: str, frame_idx: int, n_frames: int) -> None:
    """Apply canonical-axis pose & exact Z = 0 grounding to the rigged Bull Moose armature."""
    import bpy
    import mathutils

    meta = _ensure_rig_meta(arm)
    rest_ml = meta["rest_ml"]
    rest_ml_inv = meta["rest_ml_inv"]

    pose, ground_mode = _get_moose_pose(anim, frame_idx, n_frames)

    # Reset armature local translation in parent (root) canonical frame
    rloc = pose.get("root_loc", (0.0, 0.0, 0.0))
    arm.location = mathutils.Vector((float(rloc[0]), float(rloc[1]), float(rloc[2])))
    arm.rotation_euler = (0.0, 0.0, 0.0)

    pose_bones = arm.pose.bones
    for bname in MOOSE_BONE_NAMES:
        pb = pose_bones[bname]
        pb.rotation_mode = "QUATERNION"
        deg = pose.get(bname, (0.0, 0.0, 0.0))
        r_can = mathutils.Euler(
            (math.radians(deg[0]), math.radians(deg[1]), math.radians(deg[2])),
            "XYZ",
        ).to_matrix().to_4x4()
        if bname == "pelvis" and "pelvis_loc" in pose:
            px, py, pz = pose["pelvis_loc"]
            t_can = mathutils.Matrix.Translation((px, py, pz)) @ r_can
        else:
            t_can = r_can

        head_p = rest_ml[bname].translation
        t_world = mathutils.Matrix.Translation(head_p) @ t_can @ mathutils.Matrix.Translation(-head_p)
        mb = rest_ml_inv[bname] @ t_world @ rest_ml[bname]
        loc, rot_q, _scl = mb.decompose()
        pb.location = loc
        pb.rotation_quaternion = rot_q

    bpy.context.view_layer.update()

    # Exact Z = 0 grounding (respecting any parent `root` Z yaw rotation cleanly)
    mesh_children = [o for o in arm.children if o.type == "MESH"]
    if ground_mode in ("clamp_zero", "snap_zero") and mesh_children:
        deps = bpy.context.evaluated_depsgraph_get()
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
                mz = float(wz.min())
                if mz < min_z:
                    min_z = mz
            ev.to_mesh_clear()

        if min_z < 1e8:
            target_z = float(arm.parent.matrix_world.translation.z) if arm.parent is not None else 0.0
            dz = min_z - target_z
            if ground_mode == "snap_zero":
                arm.location.z -= dz
                bpy.context.view_layer.update()
            elif ground_mode == "clamp_zero" and dz < 0.0:
                arm.location.z -= dz
                bpy.context.view_layer.update()
