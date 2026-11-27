"""Swamp Cannibal — Tier 1 A 2.0 Crouching / Crawling Feral Human Model & Rig.

Matches the leftmost crouching / all-fours Swamp Cannibal in BOTH rows of
`reference_art/enemies/swamp/swamp_enemies_reference.jpg`.

CRITICAL POSTURE & ANATOMY CONTRACT:
  - ALWAYS a crouching / crawling feral HUMAN on hands and feet — NEVER standing upright,
    and NEVER a hunched quadruped beast/gorilla!
  - Torso angles upward ~38 deg from a low deep-squatting human pelvis to lean human shoulders,
    with NO oversized monster back hump.
  - Clearly human bald skull/head perched in front of and ABOVE the shoulders on a distinct
    lean human neck, with warmer pale-human skin tones, dark charcoal eye/jaw warpaint,
    and human-proportioned snarling mouth.
  - All 5 animations (`stance`, `run`, `swing`, `block`, `die`) preserve the low crouching/
    crawling human posture (or collapse flat face-down in `die`) grounded cleanly at Z = 0.0.

Target world scale (VOX_SIZE = 0.012u/vox; Hero = 1.65u / 138v):
  - Crouching head height: ~89v (~1.068u), shoulders ~70v (~0.840u)
  - Length (fingertips to squatting haunch): ~78v (~0.936u)
  - Lean splayed stance width: ~64v (~0.768u)
  - All 4 limbs (bare human hands + bare human feet) planted solidly at Z = 0.0.

Canonical Coordinate Contract:
  - -Y: front facing viewer
  - +Y: back
  - +X: anatomical left (viewer's right in front view)
  - -X: anatomical right (viewer's left in front view)
  - +Z: up (Z = 0 ground plane)

Required Exports:
  1. `build_cannibal() -> VoxelCanvas`
  2. `CANNIBAL_ANIMS = [("stance", 4), ("run", 8), ("swing", 4), ("block", 2), ("die", 6)]`
  3. `rig_cannibal(root, mesh_objs, canvas, vox_size) -> armature_obj`
  4. `pose_cannibal(arm, anim: str, frame_idx: int, n_frames: int) -> None`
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
    VoxelCanvas,
    VOX_SIZE,
    MAT_SKIN,
    MAT_HAIR,
    MAT_EYE,
    MAT_CLOTH,
    MAT_LEATHER,
    MAT_BONE,
    MAT_HORN,
    MAT_RAG,
    MAT_FLESH,
    CANNIBAL_SKIN_PAL,
    CANNIBAL_SCAR_PAL,
    CANNIBAL_PAINT_PAL,
    CANNIBAL_RAG_PAL,
    CANNIBAL_WRAP_PAL,
    CANNIBAL_TOOTH_PAL,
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
    mottled_fill,
    bake_undead_tactile_shading,
    value_noise_3d,
)
from meadow_undead.humanoids.undead_common import (
    add_tattered_flap,
)

# -----------------------------------------------------------------------------
# Semantic Part IDs (Region-Isolated Animation & Clean Weighting)
# -----------------------------------------------------------------------------

PART_PELVIS = 1    # Squatting human pelvis, waist belt & wrapped tattered loincloth
PART_TORSO = 2     # Lean upward-angled gaunt human torso, ribs, clavicles & scapulae
PART_NECK = 3      # Slender forward-up human neck & sparse nape wisps
PART_HEAD = 4      # Bald pale-human skull/head, charcoal warpaint & snarling human jaw
PART_L_UPPER = 5   # Left (+X) human deltoid & lean upper arm
PART_L_LOWER = 6   # Left (+X) bowed elbow, slender forearm & dark wrist bracer
PART_L_HAND = 7    # Left (+X) planted bare human hand & splayed fingers
PART_R_UPPER = 8   # Right (-X) human deltoid & lean upper arm
PART_R_LOWER = 9   # Right (-X) bowed elbow, slender forearm & dark wrist bracer
PART_R_HAND = 10   # Right (-X) planted bare human hand & splayed fingers
PART_L_THIGH = 11  # Left (+X) deeply squatting human thigh
PART_L_SHIN = 12   # Left (+X) bent knee, lean calf & dark shin/ankle wrap
PART_L_FOOT = 13   # Left (+X) grounded bare human foot & toes
PART_R_THIGH = 14  # Right (-X) deeply squatting human thigh
PART_R_SHIN = 15   # Right (-X) bent knee, lean calf & dark shin/ankle wrap
PART_R_FOOT = 16   # Right (-X) grounded bare human foot & toes

# Exported animation table (192 frames across 8 directions)
CANNIBAL_ANIMS = [
    ("stance", 4),
    ("run", 8),
    ("swing", 4),
    ("block", 2),
    ("die", 6),
]

# Warmer gaunt pale-human flesh palettes (matched directly to reference art!)
_HUMAN_SKIN_PAL = ["#735c50", "#8c7264", "#ab8e7d", "#c4a694", "#d8beac"]
_HUMAN_BONY_PAL = ["#ab8e7d", "#c4a694", "#d8beac", "#e5d0c0"]
_HUMAN_FURROW_PAL = ["#59453b", "#6e564a", "#856b5d", "#9c8071"]

# -----------------------------------------------------------------------------
# Canonical Human Crouched Joint Coordinates (in Voxel Coords, Z = 0 Ground)
# Torso slopes cleanly UP ~38 deg from low squat pelvis (Y=25, Z=34.5)
# to lean human shoulders (Y=-10.5, Z=64.5); head perches ABOVE at (Y=-23.5, Z=79).
# -----------------------------------------------------------------------------

CANNIBAL_JOINTS_V: dict[str, tuple[float, float, float]] = {
    "root":    (  0.0,   0.0,  0.0),
    "pelvis":  (  0.0,  25.0, 34.5),
    "chest":   (  0.0,   6.0, 49.5),
    "neck":    (  0.0, -14.5, 68.5),
    "head":    (  0.0, -23.5, 79.0),
    "l_upper": ( 15.5, -11.0, 64.5),
    "l_lower": ( 22.0, -10.5, 38.0),
    "l_hand":  ( 24.5, -22.5,  8.0),
    "r_upper": (-15.5,  -9.5, 64.5),
    "r_lower": (-22.0,  -8.5, 38.0),
    "r_hand":  (-24.5, -19.5,  8.0),
    "l_thigh": (  8.5,  24.0, 33.5),
    "l_shin":  ( 15.0,  -1.5, 38.0),
    "l_foot":  ( 13.5,  14.5,  6.5),
    "r_thigh": ( -8.5,  25.5, 33.5),
    "r_shin":  (-15.0,   0.5, 38.0),
    "r_foot":  (-13.5,  16.5,  6.5),
}

# Topological parent-before-child bone hierarchy: (name, parent, tail_offset_world)
CANNIBAL_BONE_HIERARCHY = (
    ("root",    None,      ( 0.00,  0.00,  0.08)),
    ("pelvis",  "root",    ( 0.00, -0.07,  0.06)),
    ("chest",   "pelvis",  ( 0.00, -0.08,  0.07)),
    ("neck",    "chest",   ( 0.00, -0.05,  0.05)),
    ("head",    "neck",    ( 0.00, -0.04,  0.08)),
    ("l_upper", "chest",   ( 0.02,  0.00, -0.09)),
    ("l_lower", "l_upper", ( 0.00, -0.03, -0.09)),
    ("l_hand",  "l_lower", ( 0.02, -0.07, -0.02)),
    ("r_upper", "chest",   (-0.02,  0.00, -0.09)),
    ("r_lower", "r_upper", ( 0.00, -0.03, -0.09)),
    ("r_hand",  "r_lower", (-0.02, -0.07, -0.02)),
    ("l_thigh", "pelvis",  ( 0.02, -0.08,  0.02)),
    ("l_shin",  "l_thigh", (-0.01,  0.05, -0.08)),
    ("l_foot",  "l_shin",  ( 0.02, -0.07, -0.02)),
    ("r_thigh", "pelvis",  (-0.02, -0.08,  0.02)),
    ("r_shin",  "r_thigh", ( 0.01,  0.05, -0.08)),
    ("r_foot",  "r_shin",  (-0.02, -0.07, -0.02)),
)

CANNIBAL_BONE_NAMES = tuple(b[0] for b in CANNIBAL_BONE_HIERARCHY)

# Module-level rig cache keyed by armature object name
_RIG_REGISTRY: dict[str, dict] = {}


# -----------------------------------------------------------------------------
# Local Voxel Sculpting Helpers
# -----------------------------------------------------------------------------

def _add_sinewy_segment(
    canvas: VoxelCanvas,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    r0: float,
    r1: float,
    part: int,
    pal: list[str] = _HUMAN_SKIN_PAL,
    mat: int = MAT_FLESH,
    seed: int = 11,
    joint_cap_a: float = 0.0,
    joint_cap_b: float = 0.0,
    muscle_bulge: tuple[float, float, float, float] | None = None,
    clip_ground: bool = False,
):
    """Sculpt a lean gaunt human limb segment with optional joint caps & muscle belly."""
    rmax = max(r0, r1, joint_cap_a, joint_cap_b) + 3.5
    lo = np.minimum(p0, p1) - rmax
    hi = np.maximum(p0, p1) + rmax
    z_lo = max(0.0, float(lo[2])) if clip_ground else float(lo[2])
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], z_lo, hi[2], pad=1.2)
    if sl is None:
        return

    ax, ay, az = p0
    bx, by, bz = p1
    d = sd_tapered_capsule(x, y, z, ax, ay, az, bx, by, bz, r0, r1)

    if joint_cap_a > 0.1:
        d = smin(d, sd_sphere(x, y, z, ax, ay, az, joint_cap_a), k=1.2)
    if joint_cap_b > 0.1:
        d = smin(d, sd_sphere(x, y, z, bx, by, bz, joint_cap_b), k=1.2)

    if muscle_bulge is not None:
        t_pos, off_x, off_y, m_rad = muscle_bulge
        mx = ax + (bx - ax) * t_pos + off_x
        my = ay + (by - ay) * t_pos + off_y
        mz = az + (bz - az) * t_pos
        d = smin(d, sd_sphere(x, y, z, mx, my, mz, m_rad), k=1.7)

    # Subtle weathered skin texture
    n_s = value_noise_3d(x, y, z, scale=(3.4, 3.4, 4.0), seed=seed + 5) - np.float32(0.5)
    d = d + n_s * np.float32(0.36)

    mask = d <= np.float32(0.0)
    if clip_ground:
        mask = mask & (z >= np.float32(0.0))

    mottled_fill(
        canvas, sl, x, y, z, mask, pal,
        mat=mat, part=part,
        scale=(3.2, 3.2, 3.8), seed=seed,
        z_grad=0.008, z_ref=40.0,
    )


def _add_leather_wrap(
    canvas: VoxelCanvas,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    t_start: float,
    t_end: float,
    r_start: float,
    r_end: float,
    part: int,
    n_bands: int = 4,
    seed: int = 201,
):
    """Add stepped dark leather/cloth wrist bracer or ankle/shin wrap along a limb."""
    a = np.asarray(p0, dtype=np.float32)
    b = np.asarray(p1, dtype=np.float32)
    ab = b - a
    ab_len2 = float(np.dot(ab, ab)) + 1e-6

    w0 = a + ab * t_start
    w1 = a + ab * t_end
    rmax = max(r_start, r_end) + 2.5
    lo = np.minimum(w0, w1) - rmax
    hi = np.maximum(w0, w1) + rmax
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], max(0.0, float(lo[2])), hi[2], pad=1.0)
    if sl is None:
        return

    px = x - np.float32(a[0])
    py = y - np.float32(a[1])
    pz = z - np.float32(a[2])
    t = (px * np.float32(ab[0]) + py * np.float32(ab[1]) + pz * np.float32(ab[2])) / np.float32(ab_len2)

    u = (t - np.float32(t_start)) / np.float32(max(t_end - t_start, 1e-4))
    ang = np.arctan2(py, px)
    band_phase = u * np.float32(n_bands * math.tau) + ang * np.float32(0.65)
    ridge = np.sin(band_phase) * np.float32(0.38)

    cx = np.float32(a[0]) + t * np.float32(ab[0])
    cy = np.float32(a[1]) + t * np.float32(ab[1])
    cz = np.float32(a[2]) + t * np.float32(ab[2])
    rad = np.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2)

    r_target = np.float32(r_start) * (np.float32(1.0) - u) + np.float32(r_end) * u + ridge
    fray = (value_noise_3d(x, y, z, scale=(2.6, 2.6, 2.6), seed=seed + 7) - np.float32(0.5)) * np.float32(0.14)
    in_band = (u >= fray) & (u <= np.float32(1.0) + fray) & (rad <= r_target) & (z >= np.float32(0.5))

    mottled_fill(
        canvas, sl, x, y, z, in_band,
        CANNIBAL_WRAP_PAL, mat=MAT_HORN, part=part,
        scale=(2.6, 2.6, 2.8), seed=seed,
    )


def _paint_scar_streak(
    canvas: VoxelCanvas,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    radius: float,
    seed: int = 301,
):
    """Paint reddish-brown grime/scar streaks onto already-occupied human flesh voxels."""
    rmax = radius + 2.0
    lo = np.minimum(p0, p1) - rmax
    hi = np.maximum(p0, p1) + rmax
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return

    d = sd_capsule(x, y, z, p0[0], p0[1], p0[2], p1[0], p1[1], p1[2], radius)
    n = value_noise_3d(x, y, z, scale=(2.4, 2.4, 2.4), seed=seed)
    mask = (d <= (n - np.float32(0.45)) * np.float32(1.15)) & canvas.occ[sl] & (canvas.mat[sl] == np.uint8(MAT_FLESH))
    if not np.any(mask):
        return

    parts_old = canvas.part[sl].copy()
    mottled_fill(
        canvas, sl, x, y, z, mask,
        CANNIBAL_SCAR_PAL, mat=MAT_FLESH, part=1,
        scale=(2.4, 2.4, 2.4), seed=seed + 13,
    )
    canvas.part[sl] = np.where(mask, parts_old, canvas.part[sl])


# -----------------------------------------------------------------------------
# 1. Low Squatting Human Pelvis, Waist Belt & Full Wrapped Loincloth (PART_PELVIS)
# -----------------------------------------------------------------------------

def _build_pelvis_and_loincloth(canvas: VoxelCanvas):
    sl, x, y, z = canvas.bbox_slice(-18.0, 18.0, 10.0, 42.0, 18.0, 48.0, pad=1.5)
    if sl is not None:
        # Lean human pelvis tilted forward into deep human squat (Y ~ 25, Z ~ 34)
        d_pelv = sd_rotated_ellipsoid(x, y, z, 0.0, 24.5, 34.0, 10.2, 8.8, 7.6, rot=(46.0, 0.0, 0.0))
        d_il_l = sd_rotated_ellipsoid(x, y, z,  8.6, 21.5, 37.5, 3.4, 5.0, 3.6, rot=(38.0, -10.0, 8.0))
        d_il_r = sd_rotated_ellipsoid(x, y, z, -8.6, 21.5, 37.5, 3.4, 5.0, 3.6, rot=(38.0,  10.0, -8.0))
        # Realistic human buttocks tucked low behind pelvis
        d_gl_l = sd_rotated_ellipsoid(x, y, z,  5.6, 29.8, 30.8, 5.4, 6.2, 5.8, rot=(32.0, 0.0, 6.0))
        d_gl_r = sd_rotated_ellipsoid(x, y, z, -5.6, 29.8, 30.8, 5.4, 6.2, 5.8, rot=(32.0, 0.0, -6.0))

        d_all = smin(d_pelv, np.minimum(d_il_l, d_il_r), k=2.0)
        d_all = smin(d_all, np.minimum(d_gl_l, d_gl_r), k=2.2)

        mottled_fill(
            canvas, sl, x, y, z, d_all <= 0.0,
            _HUMAN_SKIN_PAL, mat=MAT_FLESH, part=PART_PELVIS,
            scale=(3.2, 3.2, 3.2), seed=101,
            z_grad=0.008, z_ref=34.0,
        )

        # Full Wrapped Ragged Charcoal Breechcloth covering waist, hips & rear buttocks!
        n_cloth = value_noise_3d(x, y, z, scale=(2.8, 2.8, 3.0), seed=111)
        d_wrap_shell = d_all - np.float32(1.40) - (n_cloth - np.float32(0.5)) * np.float32(0.85)
        waist_top_z = np.float32(39.8) - (y - np.float32(22.0)) * np.float32(0.24) + (n_cloth - np.float32(0.5)) * np.float32(2.0)
        hem_bot_z = np.float32(23.5) - (y - np.float32(26.0)) * np.float32(0.14) + np.sin(x * np.float32(0.70) + y * np.float32(0.25)) * np.float32(1.8)
        loin_wrap = (
            (d_wrap_shell <= np.float32(0.0))
            & (d_all > np.float32(-2.2))
            & (z <= waist_top_z)
            & (z >= hem_bot_z)
            & (y >= np.float32(15.0))
        )
        mottled_fill(
            canvas, sl, x, y, z, loin_wrap,
            CANNIBAL_RAG_PAL, mat=MAT_RAG, part=PART_PELVIS,
            scale=(2.8, 2.8, 3.0), seed=113,
            z_grad=0.008, z_ref=32.0,
        )

        # Rough dark leather waist belt / cord sash cinching full human waist & lower back
        d_belt_shell = d_all - np.float32(2.05) - (n_cloth - np.float32(0.5)) * np.float32(0.55)
        belt_mid_z = np.float32(37.6) - (y - np.float32(22.0)) * np.float32(0.26)
        belt_band = (
            (d_belt_shell <= np.float32(0.0))
            & (d_all > np.float32(-1.6))
            & (z >= belt_mid_z - np.float32(2.3))
            & (z <= belt_mid_z + np.float32(2.3))
            & (y >= np.float32(14.8))
        )
        d_knot = sd_ellipsoid(x, y, z, 0.0, 15.8, 35.8, 3.2, 2.4, 2.5)
        d_rear_cinch = sd_ellipsoid(x, y, z, 0.0, 33.8, 33.8, 3.6, 2.3, 2.4)
        mottled_fill(
            canvas, sl, x, y, z, belt_band | (d_knot <= 0.0) | (d_rear_cinch <= 0.0),
            CANNIBAL_WRAP_PAL, mat=MAT_HORN, part=PART_PELVIS,
            scale=(2.4, 2.4, 2.4), seed=115,
        )

    # Tattered dark charcoal loincloth strips hanging between squatting thighs & over rear hips
    add_tattered_flap(
        canvas,
        top_center=(0.0, 16.2, 34.5),
        width_top=7.4,
        width_bot=5.4,
        length=21.5,
        thickness=2.4,
        tilt_y=-2.6,
        tilt_x=0.0,
        pal=CANNIBAL_RAG_PAL,
        mat=MAT_RAG,
        part=PART_PELVIS,
        seed=121,
        notch_freq=0.66,
    )
    add_tattered_flap(
        canvas,
        top_center=(-0.8, 15.4, 33.8),
        width_top=3.8,
        width_bot=2.2,
        length=23.5,
        thickness=2.0,
        tilt_y=-3.2,
        tilt_x=0.6,
        pal=CANNIBAL_RAG_PAL,
        mat=MAT_RAG,
        part=PART_PELVIS,
        seed=127,
        notch_freq=0.88,
    )
    for sx, sd_i in ((1.0, 131), (-1.0, 137)):
        add_tattered_flap(
            canvas,
            top_center=(sx * 8.4, 21.0, 35.0),
            width_top=3.8,
            width_bot=2.4,
            length=15.0,
            thickness=2.2,
            tilt_y=-0.6,
            tilt_x=sx * 1.8,
            pal=CANNIBAL_RAG_PAL,
            mat=MAT_RAG,
            part=PART_PELVIS,
            seed=sd_i,
            notch_freq=0.72,
        )
        add_tattered_flap(
            canvas,
            top_center=(sx * 5.8, 33.5, 32.5),
            width_top=4.6,
            width_bot=2.8,
            length=14.5 + (2.0 if sx > 0 else 0.0),
            thickness=2.4,
            tilt_y=3.2,
            tilt_x=sx * 1.1,
            pal=CANNIBAL_RAG_PAL,
            mat=MAT_RAG,
            part=PART_PELVIS,
            seed=sd_i + 20,
            notch_freq=0.70,
        )
    add_tattered_flap(
        canvas,
        top_center=(0.0, 34.8, 33.2),
        width_top=7.6,
        width_bot=4.8,
        length=18.0,
        thickness=2.5,
        tilt_y=3.8,
        tilt_x=0.0,
        pal=CANNIBAL_RAG_PAL,
        mat=MAT_RAG,
        part=PART_PELVIS,
        seed=143,
        notch_freq=0.66,
    )


# -----------------------------------------------------------------------------
# 2. Lean Upward-Angled Gaunt Human Torso, Ribs & Clavicles (PART_TORSO)
#    Angles ~38 deg UP from low squat pelvis (Y=25, Z=34.5) to shoulders (Y=-10.5, Z=64.5)
#    with a realistic lean human back (NO oversized monster hump!).
# -----------------------------------------------------------------------------

def _build_human_torso(canvas: VoxelCanvas):
    sl, x, y, z = canvas.bbox_slice(-20.0, 20.0, -22.0, 30.0, 30.0, 74.0, pad=1.5)
    if sl is None:
        return

    # A. Lean upward-sloping gaunt human waist & abdomen
    d_waist = sd_tapered_capsule(x, y, z, 0.0, 21.0, 37.5, 0.0, 7.5, 49.0, 7.6, 8.2)
    # Sunken emaciated human belly tucked beneath ribcage
    c_belly = sd_rotated_ellipsoid(x, y, z, 0.0, 9.5, 39.5, 9.5, 9.5, 6.2, rot=(-42.0, 0.0, 0.0))
    d_waist = smax(d_waist, -c_belly, k=2.0)

    # B. Realistic lean human ribcage angled ~38 deg upward (rx = 11.4 -> slender human chest!)
    d_ribcage = sd_rotated_ellipsoid(x, y, z, 0.0, -2.5, 56.5, 11.4, 13.5, 8.4, rot=(-40.0, 0.0, 0.0))
    # Lean human pectoral plates
    d_pec_l = sd_rotated_ellipsoid(x, y, z,  5.8, -10.0, 56.8, 5.8, 4.8, 4.0, rot=(-36.0, -8.0, -10.0))
    d_pec_r = sd_rotated_ellipsoid(x, y, z, -5.8, -10.0, 56.8, 5.8, 4.8, 4.0, rot=(-36.0,  8.0,  10.0))

    # C. Clean human shoulder girdle & realistic human trapezius (NO monster hump!)
    d_sh_yoke = sd_tapered_capsule(x, y, z, 14.5, -11.0, 64.5, -14.5, -9.5, 64.5, 4.6, 4.6)
    d_trap_l = sd_tapered_capsule(x, y, z,  3.2, -13.5, 68.5,  14.2, -11.0, 65.5, 3.8, 3.6)
    d_trap_r = sd_tapered_capsule(x, y, z, -3.2, -13.5, 68.5, -14.2,  -9.5, 65.5, 3.8, 3.6)

    # Subtle realistic human shoulder blades (flat lean scapulae flush with upper back)
    d_scap_l = sd_rotated_ellipsoid(x, y, z,  6.5, -2.8, 63.2, 3.6, 6.0, 2.4, rot=(-42.0, -14.0, -8.0))
    d_scap_r = sd_rotated_ellipsoid(x, y, z, -6.5, -2.0, 63.2, 3.6, 6.0, 2.4, rot=(-42.0,  14.0,  8.0))

    # Lean back erector muscles flanking a subtle human spinal groove
    d_er_l = sd_tapered_capsule(x, y, z,  3.6, 18.5, 43.0,  3.8, -5.0, 65.0, 2.8, 3.1)
    d_er_r = sd_tapered_capsule(x, y, z, -3.6, 18.5, 43.0, -3.8, -5.0, 65.0, 2.8, 3.1)

    d_torso = smin(d_waist, d_ribcage, k=3.0)
    d_torso = smin(d_torso, np.minimum(d_pec_l, d_pec_r), k=2.0)
    d_torso = smin(d_torso, d_sh_yoke, k=2.4)
    d_torso = smin(d_torso, np.minimum(d_trap_l, d_trap_r), k=2.0)
    d_torso = smin(d_torso, np.minimum(d_scap_l, d_scap_r), k=1.8)
    d_torso = smin(d_torso, np.minimum(d_er_l, d_er_r), k=1.8)

    # Subtle gaunt human waist hollow on lateral flanks
    c_fl_l = sd_ellipsoid(x, y, z,  11.0, 11.5, 45.0, 3.5, 6.0, 5.5)
    c_fl_r = sd_ellipsoid(x, y, z, -11.0, 11.5, 45.0, 3.5, 6.0, 5.5)
    d_torso = smax(d_torso, -np.minimum(c_fl_l, c_fl_r), k=1.8)

    # Subtle realistic human dorsal spine furrow
    c_sp_groove = sd_capsule(x, y, z, 0.0, 17.0, 44.5, 0.0, -7.0, 67.5, 1.55)
    d_torso = smax(d_torso, -c_sp_groove, k=0.9)

    # Subtle gaunt human rib ripples along lower lateral ribcage
    rib_wave = np.sin((y * np.float32(0.72) + z * np.float32(0.68)) * np.float32(1.55)) * np.float32(0.58)
    in_rib = (np.abs(x) > np.float32(6.5)) & (y > np.float32(-10.0)) & (y < np.float32(10.0)) & (z > np.float32(43.0)) & (z < np.float32(59.0))
    d_torso = d_torso + np.where(in_rib, rib_wave, np.float32(0.0))

    mottled_fill(
        canvas, sl, x, y, z, d_torso <= 0.0,
        _HUMAN_SKIN_PAL, mat=MAT_FLESH, part=PART_TORSO,
        scale=(3.5, 3.5, 3.5), seed=201,
        z_grad=0.010, z_ref=54.0,
    )

    # Subtle intercostal rib shading & spinal groove shading (reads like reference's gaunt human back!)
    furrow_mask = (d_torso <= 0.0) & (
        (in_rib & (rib_wave > np.float32(0.24)))
        | (c_sp_groove <= np.float32(0.95))
    )
    mottled_fill(
        canvas, sl, x, y, z, furrow_mask,
        _HUMAN_FURROW_PAL, mat=MAT_FLESH, part=PART_TORSO,
        scale=(2.6, 2.6, 2.6), seed=209,
    )

    # Prominent gaunt human collarbones (clavicles) framing the neck base
    d_cl_l = sd_tapered_capsule(x, y, z,  1.0, -14.8, 62.5,  14.2, -11.8, 65.5, 1.35, 1.55)
    d_cl_r = sd_tapered_capsule(x, y, z, -1.0, -14.8, 62.5, -14.2, -10.4, 65.5, 1.35, 1.55)
    mottled_fill(
        canvas, sl, x, y, z, np.minimum(d_cl_l, d_cl_r) <= 0.0,
        _HUMAN_BONY_PAL, mat=MAT_FLESH, part=PART_TORSO,
        scale=(2.6, 2.6, 2.6), seed=215,
    )

    # Subtle realistic human vertebrae bumps tucked cleanly along back (NOT a giant monster crest!)
    d_sp = np.full(np.broadcast_shapes(x.shape, y.shape, z.shape), np.float32(1e4), dtype=np.float32)
    for t_v in (0.14, 0.28, 0.42, 0.56, 0.70, 0.84, 0.96):
        vy = 19.0 + (-10.5 - 19.0) * t_v
        vz = 42.5 + (68.0 - 42.5) * t_v
        d_sp = np.minimum(d_sp, sd_ellipsoid(x, y, z, 0.0, vy, vz, 1.10, 1.25, 1.20))
    mottled_fill(
        canvas, sl, x, y, z, d_sp <= 0.0,
        _HUMAN_BONY_PAL, mat=MAT_FLESH, part=PART_TORSO,
        scale=(2.4, 2.4, 2.4), seed=223,
    )

    # Gaunt curved human ventral rib arcs below pecs
    rib_arcs = [
        (49.5, 55.5, -8.5,  1.5, 11.4, 1.15),
        (46.8, 52.2, -5.0,  5.0, 10.9, 1.10),
        (44.2, 49.0, -1.5,  8.5, 10.1, 1.02),
    ]
    for idx_r, (zf, zb, yf, yb, xw, rad) in enumerate(rib_arcs):
        for sx in (1.0, -1.0):
            p_a = (sx * 3.8, yb, zb)
            p_m = (sx * xw, 0.5 * (yf + yb), 0.5 * (zf + zb))
            p_b = (sx * 3.0, yf, zf)
            d_r1 = sd_tapered_capsule(x, y, z, p_a[0], p_a[1], p_a[2], p_m[0], p_m[1], p_m[2], rad, rad * 1.05)
            d_r2 = sd_tapered_capsule(x, y, z, p_m[0], p_m[1], p_m[2], p_b[0], p_b[1], p_b[2], rad * 1.05, rad * 0.85)
            mottled_fill(
                canvas, sl, x, y, z, np.minimum(d_r1, d_r2) <= 0.0,
                _HUMAN_SKIN_PAL[1:], mat=MAT_FLESH, part=PART_TORSO,
                scale=(2.6, 2.6, 2.6), seed=240 + idx_r * 7,
            )


# -----------------------------------------------------------------------------
# 3. Lean Human Neck rising Forward & Up above the Shoulders (PART_NECK)
# -----------------------------------------------------------------------------

def _build_neck(canvas: VoxelCanvas):
    sl, x, y, z = canvas.bbox_slice(-10.0, 10.0, -28.0, -8.0, 61.0, 81.0, pad=1.2)
    if sl is None:
        return

    # Slender human neck rising forward & UP from upper thorax into base of human skull
    d_core = sd_tapered_capsule(x, y, z, 0.0, -12.0, 66.0, 0.0, -22.0, 75.5, 4.5, 3.8)
    # Taut human sternocleidomastoid tendons framing the throat
    d_ten_l = sd_tapered_capsule(x, y, z,  3.2, -14.5, 64.0,  3.1, -22.5, 73.5, 1.55, 1.35)
    d_ten_r = sd_tapered_capsule(x, y, z, -3.2, -14.5, 64.0, -3.1, -22.5, 73.5, 1.55, 1.35)
    # Lean nape line
    d_nape = sd_tapered_capsule(x, y, z, 0.0, -11.5, 69.0, 0.0, -20.5, 77.5, 2.0, 1.7)

    d_neck = smin(d_core, np.minimum(d_ten_l, d_ten_r), k=1.1)
    d_neck = smin(d_neck, d_nape, k=1.1)

    mottled_fill(
        canvas, sl, x, y, z, d_neck <= 0.0,
        _HUMAN_SKIN_PAL, mat=MAT_FLESH, part=PART_NECK,
        scale=(3.0, 3.0, 3.0), seed=301,
    )

    # Sparse dark matted wisps at rear nape (keeps pale bald human cranium clean!)
    wisps = [
        (( 2.2, -20.5, 76.8), ( 3.2, -17.0, 75.0), ( 3.8, -14.5, 71.5)),
        ((-2.2, -20.5, 76.8), (-3.2, -17.0, 75.0), (-3.8, -14.5, 71.5)),
    ]
    for idx_w, (p0, p1, p2) in enumerate(wisps):
        dw = sd_curved_tuft(
            x, y, z, p0, p1, p2,
            rx0=1.0, rx1=0.75, rx2=0.45,
            ry0=1.0, ry1=0.75, ry2=0.45,
            segments=6, tip_sharp=1.2,
        )
        mottled_fill(
            canvas, sl, x, y, z, dw <= 0.0,
            CANNIBAL_PAINT_PAL, mat=MAT_HAIR, part=PART_NECK,
            scale=(2.2, 2.2, 2.2), seed=315 + idx_w * 5,
        )


# -----------------------------------------------------------------------------
# 4. Clearly Human Bald Head, Charcoal Warpaint & Snarling Human Mouth (PART_HEAD)
#    Perched cleanly in front of and ABOVE the shoulders (top at Z ~ 89v)!
# -----------------------------------------------------------------------------

def _build_head(canvas: VoxelCanvas):
    cx, cy, cz = 0.0, -24.0, 79.0
    head_sc = 1.12  # True human head proportion relative to 31v-wide human shoulders
    inv_sc = np.float32(1.0 / head_sc)
    sl, x, y, z = canvas.bbox_slice(cx - 13.0, cx + 13.0, cy - 14.0, cy + 13.0, cz - 15.0, cz + 14.0, pad=1.5)
    if sl is None:
        return

    # Local head coordinates facing cleanly forward (-Y) with slight +6 deg upward gaze
    lx = (x - np.float32(cx)) * inv_sc
    dy = (y - np.float32(cy)) * inv_sc
    dz = (z - np.float32(cz)) * inv_sc
    pr = math.radians(6.0)
    cp, sp = np.float32(math.cos(pr)), np.float32(math.sin(pr))
    ly = dy * cp - dz * sp
    lz = dy * sp + dz * cp

    # 1. Narrower rounded oval human cranium (taller than wide, realistic human forehead & occiput!)
    d_cran = sd_ellipsoid(lx, ly, lz, 0.0, 0.8, 2.8, 5.7, 7.1, 6.8)
    # Natural subtle human brow ridge (NOT a heavy ape ridge!)
    d_brow = sd_rounded_box(lx, ly, lz, 0.0, -5.4, 2.4, 4.9, 1.8, 1.15, r=0.75)
    # Realistic lean human cheekbones tapering smoothly down to jaw
    d_ck_l = sd_ellipsoid(lx, ly, lz,  4.4, -4.0, -1.2, 2.2, 2.8, 2.2)
    d_ck_r = sd_ellipsoid(lx, ly, lz, -4.4, -4.0, -1.2, 2.2, 2.8, 2.2)
    # Distinct human nose (clean bridge + realistic nasal tip)
    d_nose = sd_tapered_capsule(lx, ly, lz, 0.0, -6.2, 2.0, 0.0, -7.6, -1.6, 1.05, 1.20)
    # Human upper face / maxilla (narrower & rounded — NOT a wide boxy monster muzzle!)
    d_maxilla = sd_ellipsoid(lx, ly, lz, 0.0, -4.6, -3.5, 3.9, 3.1, 2.2)
    # Human lower jaw / mandible (tapering cleanly to a human chin, mouth open in feral snarl)
    d_chin = sd_ellipsoid(lx, ly, lz, 0.0, -4.5, -8.3, 3.0, 2.7, 1.8)
    d_ram_l = sd_capsule(lx, ly, lz,  3.1, -3.0, -7.8,  4.4, 0.4, -2.2, 1.55)
    d_ram_r = sd_capsule(lx, ly, lz, -3.1, -3.0, -7.8, -4.4, 0.4, -2.2, 1.55)
    d_jaw = smin(d_chin, np.minimum(d_ram_l, d_ram_r), k=0.95)

    # Distinct realistic human ears on the sides of the head
    d_ear_l = sd_rotated_ellipsoid(lx, ly, lz,  5.8, 0.4, -0.3, 1.1, 1.7, 2.3, rot=(0.0, 0.0, -12.0))
    d_ear_r = sd_rotated_ellipsoid(lx, ly, lz, -5.8, 0.4, -0.3, 1.1, 1.7, 2.3, rot=(0.0, 0.0,  12.0))

    d_head = smin(d_cran, d_brow, k=1.2)
    d_head = smin(d_head, np.minimum(d_ck_l, d_ck_r), k=1.1)
    d_head = smin(d_head, d_nose, k=0.75)
    d_head = smin(d_head, d_maxilla, k=1.0)
    d_head = smin(d_head, d_jaw, k=0.85)
    d_head = smin(d_head, np.minimum(d_ear_l, d_ear_r), k=0.65)

    # Subtle weathered skin micro-variation
    n_h = value_noise_3d(lx, ly, lz, scale=(3.2, 3.2, 3.2), seed=401) - np.float32(0.5)
    d_head = d_head + n_h * np.float32(0.30)

    # Gentle gaunt human cheek hollows (keeps silhouette unmistakably human)
    c_chk_l = sd_ellipsoid(lx, ly, lz,  4.4, -4.2, -4.8, 1.7, 2.0, 1.9)
    c_chk_r = sd_ellipsoid(lx, ly, lz, -4.4, -4.2, -4.8, 1.7, 2.0, 1.9)
    d_head = smax(d_head, -np.minimum(c_chk_l, c_chk_r), k=0.8)

    # Carve two cleanly separated human eye orbits, subtle underside nostrils & human snarling mouth!
    c_eye_l = sd_ellipsoid(lx, ly, lz,  2.45, -6.2, 0.45, 1.65, 3.2, 1.45)
    c_eye_r = sd_ellipsoid(lx, ly, lz, -2.45, -6.2, 0.45, 1.65, 3.2, 1.45)
    c_nostr_l = sd_sphere(lx, ly, lz,  0.65, -7.4, -2.35, 0.62)
    c_nostr_r = sd_sphere(lx, ly, lz, -0.65, -7.4, -2.35, 0.62)
    # Human-proportioned oval snarling open mouth (narrower & rounded, NOT a boxy monster square!)
    c_mouth = sd_ellipsoid(lx, ly, lz, 0.0, -6.3, -5.85, 2.95, 3.2, 1.85)

    carve = np.minimum(
        np.minimum(c_eye_l, c_eye_r),
        np.minimum(np.minimum(c_nostr_l, c_nostr_r), c_mouth),
    )
    skin_mask = (d_head <= np.float32(0.0)) & (carve > np.float32(0.0))

    # Dark backing inside human eye sockets & open mouth
    void_eye_l = sd_ellipsoid(lx, ly, lz,  2.45, -4.3, 0.45, 1.65, 1.9, 1.45) <= 0.0
    void_eye_r = sd_ellipsoid(lx, ly, lz, -2.45, -4.3, 0.45, 1.65, 1.9, 1.45) <= 0.0
    void_mouth = sd_ellipsoid(lx, ly, lz, 0.0, -4.2, -5.85, 2.85, 2.2, 2.05) <= 0.0
    canvas.fill_mask(sl, void_eye_l | void_eye_r, color=hex_to_lin("#0b080a"), mat=MAT_EYE, part=PART_HEAD)
    canvas.fill_mask(sl, void_mouth, color=hex_to_lin("#260a0d"), mat=MAT_RAG, part=PART_HEAD)

    # Fill warmer pale-human flesh across bald human head
    mottled_fill(
        canvas, sl, x, y, z, skin_mask,
        _HUMAN_SKIN_PAL, mat=MAT_FLESH, part=PART_HEAD,
        scale=(3.0, 3.0, 3.0), seed=409,
        z_grad=0.012, z_ref=cz,
    )

    # Bright pale-peach highlights on forehead, nasal bridge & cheekbones
    bony_face = skin_mask & (
        ((d_brow <= np.float32(0.45)) & (lz > np.float32(1.8)))
        | ((d_nose <= np.float32(0.35)) & (lz > np.float32(-2.2)))
        | ((np.minimum(d_ck_l, d_ck_r) <= np.float32(0.35)) & (ly < np.float32(-3.5)) & (lz > np.float32(-2.8)))
    )
    mottled_fill(
        canvas, sl, x, y, z, bony_face,
        _HUMAN_BONY_PAL, mat=MAT_FLESH, part=PART_HEAD,
        scale=(2.6, 2.6, 2.6), seed=415,
    )

    # Dark charcoal cannibal warpaint: tight eye-shadows around the two human eyes + smeared mouth/chin streaks
    n_p = value_noise_3d(lx, ly, lz, scale=(2.2, 2.2, 2.2), seed=419)
    ring_l = sd_ellipsoid(lx, ly, lz,  2.45, -6.0, 0.45, 2.15, 2.6, 1.80) <= (n_p - np.float32(0.5)) * np.float32(0.45)
    ring_r = sd_ellipsoid(lx, ly, lz, -2.45, -6.0, 0.45, 2.15, 2.6, 1.80) <= (n_p - np.float32(0.5)) * np.float32(0.45)
    paint_eyes = (ring_l | ring_r) & (np.abs(lx) > np.float32(0.95)) & (lz < np.float32(2.05))
    # Smeared dark charcoal warpaint tightly framing the human snarling mouth & chin
    paint_jaw = (
        (ly < np.float32(-4.2))
        & (lz < np.float32(-4.25) + (n_p - np.float32(0.5)) * np.float32(0.85))
        & (np.abs(lx) < np.float32(3.65))
    )
    paint_mask = skin_mask & (paint_eyes | paint_jaw)
    mottled_fill(
        canvas, sl, x, y, z, paint_mask,
        CANNIBAL_PAINT_PAL, mat=MAT_FLESH, part=PART_HEAD,
        scale=(2.2, 2.2, 2.2), seed=423,
    )

    # Dried reddish-brown blood/paint streaks running down the chin & lower jaw
    blood_chin = (
        skin_mask
        & (ly < np.float32(-4.4))
        & (lz < np.float32(-6.8) + (n_p - np.float32(0.5)) * np.float32(1.4))
        & (np.abs(lx) < np.float32(3.1))
        & (n_p > np.float32(0.32))
    )
    mottled_fill(
        canvas, sl, x, y, z, blood_chin,
        CANNIBAL_SCAR_PAL, mat=MAT_FLESH, part=PART_HEAD,
        scale=(2.0, 2.0, 2.0), seed=431,
    )

    # Crisp human-proportioned pale teeth along upper & lower snarling lips
    tooth_bright = hex_to_lin(CANNIBAL_TOOTH_PAL[-1])
    tooth_mid = hex_to_lin(CANNIBAL_TOOTH_PAL[1])
    for tx in (-2.05, -0.95, 0.0, 0.95, 2.05):
        is_canine = abs(tx) > 1.5
        t_up = sd_box(lx, ly, lz, tx, -6.95, -4.55 - (0.12 if is_canine else 0.0), 0.44, 0.80, 0.68 if is_canine else 0.56) <= 0.0
        t_lo = sd_box(lx, ly, lz, tx, -6.65, -7.05 + (0.10 if is_canine else 0.0), 0.42, 0.76, 0.62 if is_canine else 0.52) <= 0.0
        canvas.fill_mask(sl, t_up | t_lo, color=(tooth_bright if is_canine else tooth_mid), mat=MAT_BONE, part=PART_HEAD)

    # Two clear piercing human eyes (pale sclera/iris glint inside dark eye-shadowed orbits)
    for sx in (1.0, -1.0):
        d_eye_w = sd_ellipsoid(lx, ly, lz, sx * 2.45, -5.85, 0.45, 0.96, 0.72, 0.68) <= 0.0
        d_pupil = sd_sphere(lx, ly, lz, sx * 2.45, -6.28, 0.45, 0.42) <= 0.0
        canvas.fill_mask(sl, d_eye_w, color=hex_to_lin("#e2d7c8"), mat=MAT_EYE, part=PART_HEAD)
        canvas.fill_mask(sl, d_pupil, color=hex_to_lin("#120e0f"), mat=MAT_EYE, part=PART_HEAD)


# -----------------------------------------------------------------------------
# 5. Lean Muscular Human Arms, Dark Wrist Bracers & Grounded Human Hands (PARTS 5-10)
# -----------------------------------------------------------------------------

def _build_arms_and_hands(canvas: VoxelCanvas):
    for side in (1, -1):
        sx = float(side)
        p_sh = CANNIBAL_JOINTS_V["l_upper" if side > 0 else "r_upper"]
        p_el = CANNIBAL_JOINTS_V["l_lower" if side > 0 else "r_lower"]
        p_wr = CANNIBAL_JOINTS_V["l_hand" if side > 0 else "r_hand"]

        part_up = PART_L_UPPER if side > 0 else PART_R_UPPER
        part_lo = PART_L_LOWER if side > 0 else PART_R_LOWER
        part_hd = PART_L_HAND if side > 0 else PART_R_HAND
        sd_b = 500 if side > 0 else 560

        # A. Lean Human Upper Arm: sculpted human deltoid + slender bicep/tricep + natural bowed elbow
        lo_u = np.minimum(p_sh, p_el) - 7.0
        hi_u = np.maximum(p_sh, p_el) + 7.0
        sl_u, xu, yu, zu = canvas.bbox_slice(lo_u[0], hi_u[0], lo_u[1], hi_u[1], lo_u[2], hi_u[2], pad=1.2)
        if sl_u is not None:
            d_core = sd_tapered_capsule(xu, yu, zu, p_sh[0], p_sh[1], p_sh[2], p_el[0], p_el[1], p_el[2], 3.7, 2.55)
            d_delt = sd_rotated_ellipsoid(
                xu, yu, zu,
                p_sh[0] + sx * 1.1, p_sh[1] + 0.3, p_sh[2] - 2.0,
                4.3, 4.3, 5.2,
                rot=(0.0, sx * -14.0, 0.0),
            )
            bm = (
                p_sh[0] + (p_el[0] - p_sh[0]) * 0.48 + sx * 0.3,
                p_sh[1] + (p_el[1] - p_sh[1]) * 0.48 - 1.4,
                p_sh[2] + (p_el[2] - p_sh[2]) * 0.48 + 0.4,
            )
            tm = (
                p_sh[0] + (p_el[0] - p_sh[0]) * 0.42 + sx * 1.0,
                p_sh[1] + (p_el[1] - p_sh[1]) * 0.42 + 1.5,
                p_sh[2] + (p_el[2] - p_sh[2]) * 0.42 + 1.0,
            )
            d_bi = sd_rotated_ellipsoid(xu, yu, zu, bm[0], bm[1], bm[2], 2.7, 2.9, 6.4, rot=(8.0, sx * -12.0, 0.0))
            d_tri = sd_rotated_ellipsoid(xu, yu, zu, tm[0], tm[1], tm[2], 2.6, 2.9, 6.0, rot=(-6.0, sx * -12.0, 0.0))
            d_el_cap = sd_ellipsoid(xu, yu, zu, p_el[0] + sx * 0.5, p_el[1] + 1.0, p_el[2], 2.9, 3.2, 2.8)

            d_up = smin(d_core, d_delt, k=1.5)
            d_up = smin(d_up, d_bi, k=1.4)
            d_up = smin(d_up, d_tri, k=1.4)
            d_up = smin(d_up, d_el_cap, k=1.1)
            n_u = value_noise_3d(xu, yu, zu, scale=(3.2, 3.2, 4.0), seed=sd_b + 5) - np.float32(0.5)
            d_up = d_up + n_u * np.float32(0.32)

            mottled_fill(
                canvas, sl_u, xu, yu, zu, d_up <= np.float32(0.0),
                _HUMAN_SKIN_PAL, mat=MAT_FLESH, part=part_up,
                scale=(3.2, 3.2, 3.8), seed=sd_b + 1,
                z_grad=0.008, z_ref=52.0,
            )

        # B. Slender Human Forearm tapering down to lean human wrist
        lo_f = np.minimum(p_el, p_wr) - 6.0
        hi_f = np.maximum(p_el, p_wr) + 6.0
        sl_f, xf, yf, zf = canvas.bbox_slice(lo_f[0], hi_f[0], lo_f[1], hi_f[1], max(0.0, float(lo_f[2])), hi_f[2], pad=1.2)
        if sl_f is not None:
            d_fc = sd_tapered_capsule(xf, yf, zf, p_el[0], p_el[1], p_el[2], p_wr[0], p_wr[1], p_wr[2], 2.9, 2.05)
            fm = (
                p_el[0] + (p_wr[0] - p_el[0]) * 0.25 + sx * 0.8,
                p_el[1] + (p_wr[1] - p_el[1]) * 0.25 - 1.2,
                p_el[2] + (p_wr[2] - p_el[2]) * 0.25 + 0.3,
            )
            d_brach = sd_rotated_ellipsoid(xf, yf, zf, fm[0], fm[1], fm[2], 3.1, 3.2, 5.8, rot=(-22.0, sx * 4.0, 0.0))
            d_el_j = sd_sphere(xf, yf, zf, p_el[0], p_el[1], p_el[2], 2.8)
            d_wr_j = sd_sphere(xf, yf, zf, p_wr[0], p_wr[1], p_wr[2], 2.3)

            d_lo = smin(d_fc, d_brach, k=1.5)
            d_lo = smin(d_lo, d_el_j, k=1.0)
            d_lo = smin(d_lo, d_wr_j, k=0.9)
            n_f = value_noise_3d(xf, yf, zf, scale=(3.2, 3.2, 3.8), seed=sd_b + 15) - np.float32(0.5)
            d_lo = d_lo + n_f * np.float32(0.30)

            mottled_fill(
                canvas, sl_f, xf, yf, zf, (d_lo <= np.float32(0.0)) & (zf >= np.float32(0.0)),
                _HUMAN_SKIN_PAL, mat=MAT_FLESH, part=part_lo,
                scale=(3.0, 3.0, 3.6), seed=sd_b + 11,
                z_grad=0.008, z_ref=24.0,
            )

        # C. Dark Leather / Cloth Wrist Bracer (iconic dark lower-forearm wrap!)
        _add_leather_wrap(
            canvas, p_el, p_wr,
            t_start=0.45, t_end=0.95,
            r_start=3.10, r_end=2.75,
            part=part_lo, n_bands=4, seed=sd_b + 21,
        )

        # D. Grounded Bare Human Hand planted firmly at Z = 0.0!
        yaw_h = math.radians(side * -18.0)
        fwd_x, fwd_y = -math.sin(yaw_h), -math.cos(yaw_h)
        lat_x, lat_y = math.cos(yaw_h), -math.sin(yaw_h)

        palm_base = (p_wr[0] + fwd_x * 2.4, p_wr[1] + fwd_y * 2.4, 3.8)
        palm_knuck = (p_wr[0] + fwd_x * 6.8, p_wr[1] + fwd_y * 6.8, 2.3)

        segs = [
            (p_wr, palm_base, 2.25, 2.55),
            (palm_base, palm_knuck, 2.65, 2.80),
        ]

        # 4 distinct human fingers pressing naturally onto ground at Z = 0.0
        finger_specs = [
            (-2.3 * sx, -22.0 * sx, 7.6, 0.96),  # Index
            (-0.7 * sx,  -6.0 * sx, 8.6, 1.00),  # Middle
            ( 0.9 * sx,   9.0 * sx, 8.2, 0.96),  # Ring
            ( 2.4 * sx,  24.0 * sx, 6.8, 0.86),  # Pinky
        ]
        for s_off, fan_deg, flen, r_f in finger_specs:
            fa = yaw_h + math.radians(fan_deg)
            fx, fy = -math.sin(fa), -math.cos(fa)
            k0 = (palm_knuck[0] + lat_x * s_off, palm_knuck[1] + lat_y * s_off, 2.4)
            k1 = (k0[0] + fx * (flen * 0.50), k0[1] + fy * (flen * 0.50), 2.5)
            k2 = (k0[0] + fx * flen, k0[1] + fy * flen, 0.5)
            segs.append((k0, k1, r_f, r_f * 0.88))
            segs.append((k1, k2, r_f * 0.88, r_f * 0.72))

        # Human opposable thumb braced inward on ground
        th_a = yaw_h + math.radians(side * 46.0)
        tx, ty = -math.sin(th_a), -math.cos(th_a)
        th0 = (palm_base[0] - lat_x * sx * 2.1, palm_base[1] - lat_y * sx * 2.1, 2.6)
        th1 = (th0[0] + tx * 3.6, th0[1] + ty * 3.6, 1.9)
        th2 = (th0[0] + tx * 6.4, th0[1] + ty * 6.4, 0.5)
        segs.append((th0, th1, 1.05, 0.90))
        segs.append((th1, th2, 0.90, 0.72))

        pts = [p for s in segs for p in (s[0], s[1])]
        arr = np.asarray(pts, dtype=np.float32)
        lo = arr.min(axis=0) - 3.5
        hi = arr.max(axis=0) + 3.5
        sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], 0.0, hi[2], pad=1.0)
        if sl is not None:
            sdf = np.full(np.broadcast_shapes(x.shape, y.shape, z.shape), np.float32(1e4), dtype=np.float32)
            for a_pt, b_pt, r0, r1 in segs:
                sdf = smin(sdf, sd_tapered_capsule(x, y, z, a_pt[0], a_pt[1], a_pt[2], b_pt[0], b_pt[1], b_pt[2], r0, r1), k=0.48)
            d_pad = sd_ellipsoid(x, y, z, palm_knuck[0], palm_knuck[1], 1.4, 3.2, 3.4, 1.9)
            sdf = smin(sdf, d_pad, k=0.7)

            hand_mask = (sdf <= np.float32(0.0)) & (z >= np.float32(0.0))
            mottled_fill(
                canvas, sl, x, y, z, hand_mask,
                _HUMAN_SKIN_PAL, mat=MAT_FLESH, part=part_hd,
                scale=(2.6, 2.6, 2.6), seed=sd_b + 31,
            )


# -----------------------------------------------------------------------------
# 6. Deep Squatting Human Legs, Dark Ankle Wraps & Bare Human Feet (PARTS 11-16)
# -----------------------------------------------------------------------------

def _build_legs_and_feet(canvas: VoxelCanvas):
    for side in (1, -1):
        sx = float(side)
        p_hip = CANNIBAL_JOINTS_V["l_thigh" if side > 0 else "r_thigh"]
        p_kn = CANNIBAL_JOINTS_V["l_shin" if side > 0 else "r_shin"]
        p_an = CANNIBAL_JOINTS_V["l_foot" if side > 0 else "r_foot"]

        part_th = PART_L_THIGH if side > 0 else PART_R_THIGH
        part_sh = PART_L_SHIN if side > 0 else PART_R_SHIN
        part_ft = PART_L_FOOT if side > 0 else PART_R_FOOT
        sd_b = 600 if side > 0 else 660

        # A. Deep Squatting Human Thigh (low hips -> high forward-tucked knees!)
        _add_sinewy_segment(
            canvas, p_hip, p_kn,
            r0=5.3, r1=3.6,
            part=part_th, seed=sd_b + 1,
            joint_cap_a=5.4,
            joint_cap_b=3.8,   # Lean human knee & patella
            muscle_bulge=(0.45, sx * 1.0, -0.6, 4.8),
        )

        # B. Lean Human Calf / Shin (angled down & back from bent knee to ankle)
        _add_sinewy_segment(
            canvas, p_kn, p_an,
            r0=3.6, r1=2.3,
            part=part_sh, seed=sd_b + 11,
            joint_cap_a=3.7,
            joint_cap_b=2.6,
            muscle_bulge=(0.30, sx * 0.3, 1.8, 3.8),
        )

        # C. Dark Leather / Cloth Shin & Ankle Wrap (matching reference!)
        _add_leather_wrap(
            canvas, p_kn, p_an,
            t_start=0.52, t_end=0.95,
            r_start=3.20, r_end=2.95,
            part=part_sh, n_bands=4, seed=sd_b + 21,
        )

        # D. Grounded Bare Human Foot planted flat at Z = 0.0!
        yaw_f = math.radians(side * -16.0)
        fwd_x, fwd_y = -math.sin(yaw_f), -math.cos(yaw_f)
        lat_x, lat_y = math.cos(yaw_f), -math.sin(yaw_f)

        heel = (p_an[0] - fwd_x * 4.0, p_an[1] - fwd_y * 4.0, 1.6)
        instep = (p_an[0] + fwd_x * 3.4, p_an[1] + fwd_y * 3.4, 2.7)
        ball = (p_an[0] + fwd_x * 7.6, p_an[1] + fwd_y * 7.6, 1.6)

        segs = [
            (p_an, (p_an[0], p_an[1], 2.3), 2.4, 2.5),
            ((p_an[0], p_an[1], 2.2), heel, 2.4, 2.0),
            ((p_an[0], p_an[1], 2.6), instep, 2.5, 2.4),
            (instep, ball, 2.4, 2.3),
        ]

        # 5 bare human toes resting flat on Z = 0.0
        toe_specs = [
            (-2.0 * sx, 5.2, 1.05),
            (-0.7 * sx, 5.5, 0.90),
            ( 0.5 * sx, 5.0, 0.85),
            ( 1.6 * sx, 4.4, 0.80),
            ( 2.5 * sx, 3.6, 0.74),
        ]
        for s_off, t_len, r_t in toe_specs:
            t0 = (ball[0] + lat_x * s_off, ball[1] + lat_y * s_off, 1.4)
            t1 = (t0[0] + fwd_x * t_len + lat_x * (s_off * 0.2), t0[1] + fwd_y * t_len + lat_y * (s_off * 0.2), 0.6)
            segs.append((t0, t1, r_t, r_t * 0.80))

        pts = [p for s in segs for p in (s[0], s[1])]
        arr = np.asarray(pts, dtype=np.float32)
        lo = arr.min(axis=0) - 3.0
        hi = arr.max(axis=0) + 3.0
        sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], 0.0, hi[2], pad=1.0)
        if sl is not None:
            sdf = np.full(np.broadcast_shapes(x.shape, y.shape, z.shape), np.float32(1e4), dtype=np.float32)
            for a_pt, b_pt, r0, r1 in segs:
                sdf = smin(sdf, sd_tapered_capsule(x, y, z, a_pt[0], a_pt[1], a_pt[2], b_pt[0], b_pt[1], b_pt[2], r0, r1), k=0.48)
            d_sole = sd_tapered_capsule(x, y, z, heel[0], heel[1], 1.1, ball[0], ball[1], 1.1, 2.2, 2.6)
            sdf = smin(sdf, d_sole, k=0.65)

            foot_mask = (sdf <= np.float32(0.0)) & (z >= np.float32(0.0))
            mottled_fill(
                canvas, sl, x, y, z, foot_mask,
                _HUMAN_SKIN_PAL, mat=MAT_FLESH, part=part_ft,
                scale=(2.6, 2.6, 2.6), seed=sd_b + 31,
            )


# -----------------------------------------------------------------------------
# 7. Subtle Reddish-Brown Grime, Scars & Floating-Speck Cleanup
# -----------------------------------------------------------------------------

def _add_scars_and_grime(canvas: VoxelCanvas):
    """Paint subtle dark reddish-brown grime & battle scar streaks across pale human skin."""
    streaks = [
        # Shoulder blades & lean upper back
        ((  8.5,  -7.0, 65.0), (  2.5,   1.0, 60.0), 1.15, 701),
        (( -7.5,  -5.5, 64.5), (-12.0,   1.5, 58.0), 1.10, 707),
        # Gaunt ribs & flanks
        ((-10.0,  -2.0, 54.0), ( -8.8,   5.0, 47.0), 1.15, 719),
        (( 10.0,  -4.5, 54.5), (  8.5,   2.5, 47.5), 1.10, 727),
        # Upper arms & forearms
        (( 18.5, -11.0, 54.0), ( 20.5, -10.5, 44.0), 1.10, 733),
        ((-18.5,  -9.5, 52.0), (-20.5,  -9.0, 42.0), 1.10, 739),
        # Outer squatting thighs
        (( 13.0,  12.0, 36.5), ( 15.0,   4.0, 38.5), 1.15, 743),
        ((-13.0,  14.0, 36.5), (-15.0,   6.0, 38.5), 1.15, 751),
    ]
    for p0, p1, rad, sd in streaks:
        _paint_scar_streak(canvas, p0, p1, rad, seed=sd)


def _prune_floating_specks(canvas: VoxelCanvas) -> None:
    """Remove any tiny disconnected voxel specks (e.g. from ragged loincloth slits)."""
    occ = canvas.occ
    if not np.any(occ):
        return
    nx, ny, nz = occ.shape
    gx0, gy0, gz0 = canvas.origin
    seed_i = int(np.clip(round(0.0 - gx0), 0, nx - 1))
    seed_j = int(np.clip(round(-2.0 - gy0), 0, ny - 1))
    seed_k = int(np.clip(round(56.0 - gz0), 0, nz - 1))
    if not occ[seed_i, seed_j, seed_k]:
        return
    visited = np.zeros_like(occ, dtype=bool)
    visited[seed_i, seed_j, seed_k] = True
    front = visited.copy()
    while np.any(front):
        nxt = np.zeros_like(occ, dtype=bool)
        nxt[1:, :, :] |= front[:-1, :, :]
        nxt[:-1, :, :] |= front[1:, :, :]
        nxt[:, 1:, :] |= front[:, :-1, :]
        nxt[:, :-1, :] |= front[:, 1:, :]
        nxt[:, :, 1:] |= front[:, :, :-1]
        nxt[:, :, :-1] |= front[:, :, 1:]
        front = nxt & occ & (~visited)
        visited |= front
    drop = occ & (~visited)
    if np.any(drop):
        canvas.occ[drop] = False
        canvas.mat[drop] = 0
        canvas.part[drop] = 0
        canvas.rgb[drop] = 0.0


# -----------------------------------------------------------------------------
# Public Builder: build_cannibal() -> VoxelCanvas
# -----------------------------------------------------------------------------

def build_cannibal() -> VoxelCanvas:
    """Build the A 2.0 4x-voxel crouching/crawling feral human Swamp Cannibal."""
    canvas = VoxelCanvas.from_bounds(
        xmin=-42.0, xmax=42.0,
        ymin=-48.0, ymax=46.0,
        zmin=0.0, zmax=98.0,
    )

    _build_pelvis_and_loincloth(canvas)
    _build_human_torso(canvas)
    _build_neck(canvas)
    _build_head(canvas)
    _build_arms_and_hands(canvas)
    _build_legs_and_feet(canvas)
    _add_scars_and_grime(canvas)
    _prune_floating_specks(canvas)

    # Tactile crevice AO & warm pale-human rim lift
    bake_undead_tactile_shading(
        canvas,
        ao_radius=4,
        pocket_strength=0.32,
        underside_strength=0.16,
        top_lift=0.11,
        crevice_tint=(0.82, 0.88, 0.94),
    )

    return canvas


# -----------------------------------------------------------------------------
# Region-Isolated Smooth Skinning Weights (Zero Joint Tearing!)
# -----------------------------------------------------------------------------

def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    inv = np.float32(1.0 / max(abs(float(edge1 - edge0)), 1e-6))
    t = np.clip((x - np.float32(edge0)) * inv, np.float32(0.0), np.float32(1.0))
    return (t * t * (np.float32(3.0) - np.float32(2.0) * t)).astype(np.float32)


def _compute_cannibal_weights(
    xv: np.ndarray,
    yv: np.ndarray,
    zv: np.ndarray,
    parts: np.ndarray,
) -> dict[str, np.ndarray]:
    """Compute strictly normalized region-isolated weights for every visible quad."""
    n = len(xv)
    bone_names = [b for b in CANNIBAL_BONE_NAMES if b != "root"]
    w = {b: np.zeros(n, dtype=np.float32) for b in bone_names}

    # 1. Pelvis + Wrapped Loincloth (pelvis, smooth lumbar edge blend into chest)
    m_pelv = parts == np.uint8(PART_PELVIS)
    if np.any(m_pelv):
        t_ch = (np.float32(1.0) - _smoothstep(10.0, 20.0, yv[m_pelv])) * _smoothstep(36.0, 44.0, zv[m_pelv])
        w["chest"][m_pelv] = t_ch * np.float32(0.50)
        w["pelvis"][m_pelv] = np.float32(1.0) - t_ch * np.float32(0.50)

    # 2. Lean Human Torso (pelvis -> chest -> neck)
    m_torso = parts == np.uint8(PART_TORSO)
    if np.any(m_torso):
        ty = yv[m_torso]
        tz = zv[m_torso]
        tx = xv[m_torso]
        # Blend along diagonal torso axis (pelvis Y=25,Z=34.5 -> chest Y=6,Z=49.5 -> neck Y=-14.5,Z=68.5)
        t_ch = _smoothstep(39.0, 51.0, tz)
        t_nk = _smoothstep(63.0, 70.0, tz) * (np.float32(1.0) - _smoothstep(4.5, 8.5, np.abs(tx)))
        w["pelvis"][m_torso] = np.float32(1.0) - t_ch
        w["chest"][m_torso] = t_ch * (np.float32(1.0) - t_nk)
        w["neck"][m_torso] = t_ch * t_nk

    # 3. Lean Human Neck (chest -> neck -> head)
    m_neck = parts == np.uint8(PART_NECK)
    if np.any(m_neck):
        nz = zv[m_neck]
        t_nk = _smoothstep(63.5, 69.5, nz)
        t_hd = _smoothstep(72.0, 77.5, nz)
        w["chest"][m_neck] = np.float32(1.0) - t_nk
        w["neck"][m_neck] = t_nk * (np.float32(1.0) - t_hd)
        w["head"][m_neck] = t_nk * t_hd

    # 4. Human Head + Face + Teeth (rigid on `head` so human features & teeth never distort!)
    m_head = parts == np.uint8(PART_HEAD)
    if np.any(m_head):
        t_h = _smoothstep(71.0, 76.0, zv[m_head])
        w["head"][m_head] = np.float32(0.70) + np.float32(0.30) * t_h
        w["neck"][m_head] = np.float32(0.30) * (np.float32(1.0) - t_h)

    # 5. Left & Right Human Arms + Grounded Hands (region-isolated by semantic part ID!)
    for p_up, p_lo, p_hd, b_up, b_lo, b_hd, sx in (
        (PART_L_UPPER, PART_L_LOWER, PART_L_HAND, "l_upper", "l_lower", "l_hand", 1.0),
        (PART_R_UPPER, PART_R_LOWER, PART_R_HAND, "r_upper", "r_lower", "r_hand", -1.0),
    ):
        m_up = parts == np.uint8(p_up)
        if np.any(m_up):
            ax = xv[m_up] * np.float32(sx)
            az = zv[m_up]
            t_sh = _smoothstep(11.0, 17.5, ax)
            t_el = np.float32(1.0) - _smoothstep(35.0, 42.0, az)
            w["chest"][m_up] = np.float32(1.0) - t_sh
            w[b_up][m_up] = t_sh * (np.float32(1.0) - t_el)
            w[b_lo][m_up] = t_sh * t_el

        m_lo = parts == np.uint8(p_lo)
        if np.any(m_lo):
            az = zv[m_lo]
            t_el = np.float32(1.0) - _smoothstep(34.5, 41.5, az)
            t_wr = np.float32(1.0) - _smoothstep(6.5, 11.5, az)
            w[b_up][m_lo] = np.float32(1.0) - t_el
            w[b_lo][m_lo] = t_el * (np.float32(1.0) - t_wr)
            w[b_hd][m_lo] = t_el * t_wr

        m_hd = parts == np.uint8(p_hd)
        if np.any(m_hd):
            az = zv[m_hd]
            t_wr = np.float32(1.0) - _smoothstep(6.5, 10.5, az)
            w[b_lo][m_hd] = np.float32(1.0) - t_wr
            w[b_hd][m_hd] = t_wr

    # 6. Left & Right Squatting Human Legs + Grounded Feet (region-isolated by semantic part ID!)
    for p_th, p_sh, p_ft, b_th, b_sh, b_ft, sx, kn_y in (
        (PART_L_THIGH, PART_L_SHIN, PART_L_FOOT, "l_thigh", "l_shin", "l_foot", 1.0, -1.5),
        (PART_R_THIGH, PART_R_SHIN, PART_R_FOOT, "r_thigh", "r_shin", "r_foot", -1.0, 0.5),
    ):
        m_th = parts == np.uint8(p_th)
        if np.any(m_th):
            ly = yv[m_th]
            lx = xv[m_th] * np.float32(sx)
            t_hip_y = np.float32(1.0) - _smoothstep(17.5, 27.5, ly)
            t_hip_x = _smoothstep(6.5, 12.5, lx)
            t_hip = np.maximum(t_hip_y, t_hip_x)
            t_kn = np.float32(1.0) - _smoothstep(kn_y - 1.5, kn_y + 6.0, ly)
            w["pelvis"][m_th] = np.float32(1.0) - t_hip
            w[b_th][m_th] = t_hip * (np.float32(1.0) - t_kn)
            w[b_sh][m_th] = t_hip * t_kn

        m_sh = parts == np.uint8(p_sh)
        if np.any(m_sh):
            lz = zv[m_sh]
            t_kn = np.float32(1.0) - _smoothstep(33.5, 40.5, lz)
            t_an = np.float32(1.0) - _smoothstep(4.5, 9.5, lz)
            w[b_th][m_sh] = np.float32(1.0) - t_kn
            w[b_sh][m_sh] = t_kn * (np.float32(1.0) - t_an)
            w[b_ft][m_sh] = t_kn * t_an

        m_ft = parts == np.uint8(p_ft)
        if np.any(m_ft):
            lz = zv[m_ft]
            t_an = np.float32(1.0) - _smoothstep(4.5, 8.5, lz)
            w[b_sh][m_ft] = np.float32(1.0) - t_an
            w[b_ft][m_ft] = t_an

    # Strict normalization so every vertex sums exactly to 1.0
    total = np.zeros(n, dtype=np.float32)
    for arr in w.values():
        total += arr
    zero_m = total <= np.float32(1e-5)
    if np.any(zero_m):
        w["chest"][zero_m] = np.float32(1.0)
        total[zero_m] = np.float32(1.0)
    inv_t = np.float32(1.0) / total
    for b in w:
        w[b] *= inv_t

    return w


def _assign_quad_weights_fast(obj, quad_weights: dict[str, np.ndarray], quant_steps: int = 50) -> None:
    """Batch-assign quantized weights (identical across all 4 vertices of each voxel face)."""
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
# Public Rigger: rig_cannibal(root, mesh_objs, canvas, vox_size) -> armature_obj
# -----------------------------------------------------------------------------

def rig_cannibal(root, mesh_objs, canvas: VoxelCanvas, vox_size: float = VOX_SIZE):
    """Attach the 17-bone crouching-human Armature & smooth quantized weights to `mesh_objs`."""
    import bpy
    import mathutils

    vs = float(vox_size)
    gx0, gy0, gz0 = canvas.origin
    nx, ny, nz = canvas.occ.shape
    _height_v, k_min, _k_max = canvas.height_voxels()
    z_shift_v = float(k_min) + float(gz0)

    arm_data = bpy.data.armatures.new("Cannibal_Armature")
    arm_obj = bpy.data.objects.new("Cannibal_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    if root is not None:
        arm_obj.parent = root
    arm_obj.location = (0.0, 0.0, 0.0)
    arm_obj.rotation_euler = (0.0, 0.0, 0.0)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    edit_bones = {}
    for bname, parent_name, tail_off in CANNIBAL_BONE_HIERARCHY:
        eb = arm_data.edit_bones.new(bname)
        jx, jy, jz = CANNIBAL_JOINTS_V[bname]
        head = mathutils.Vector((jx * vs, jy * vs, max(0.0, jz - z_shift_v) * vs))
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
    for bname in CANNIBAL_BONE_NAMES:
        ml = arm_data.bones[bname].matrix_local.copy()
        rest_ml[bname] = ml
        rest_ml_inv[bname] = ml.inverted()
        pb = arm_obj.pose.bones[bname]
        pb.rotation_mode = "QUATERNION"

    skinned_objs = []
    for obj in (mesh_objs or []):
        if obj is None or obj.type != "MESH":
            continue
        mesh = obj.data
        n_verts = len(mesh.vertices)
        if n_verts == 0 or (n_verts % 4) != 0:
            continue

        obj.parent = arm_obj
        obj.location = (0.0, 0.0, 0.0)
        obj.rotation_euler = (0.0, 0.0, 0.0)

        for m in list(obj.modifiers):
            if m.type == "ARMATURE":
                obj.modifiers.remove(m)
        obj.vertex_groups.clear()

        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_vertex_groups = True

        co = np.empty(n_verts * 3, dtype=np.float32)
        mesh.vertices.foreach_get("co", co)
        q = co.reshape(-1, 4, 3)
        fc = q.mean(axis=1)
        nrm = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        nrm_len = np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), np.float32(1e-8))
        nrm = nrm / nrm_len

        vc = (fc - np.float32(0.5 * vs) * nrm) / np.float32(vs)
        ii = np.clip(np.rint(vc[:, 0] - np.float32(gx0)).astype(np.int32), 0, nx - 1)
        jj = np.clip(np.rint(vc[:, 1] - np.float32(gy0)).astype(np.int32), 0, ny - 1)
        kk = np.clip(np.rint(vc[:, 2] - np.float32(0.5) + np.float32(k_min)).astype(np.int32), 0, nz - 1)

        xv = ii.astype(np.float32) + np.float32(gx0)
        yv = jj.astype(np.float32) + np.float32(gy0)
        zv = kk.astype(np.float32) + np.float32(gz0)
        parts = canvas.part[ii, jj, kk]

        q_weights = _compute_cannibal_weights(xv, yv, zv, parts)
        _assign_quad_weights_fast(obj, q_weights, quant_steps=50)
        skinned_objs.append(obj)

    _RIG_REGISTRY[arm_obj.name] = {
        "rest_ml": rest_ml,
        "rest_ml_inv": rest_ml_inv,
        "mesh_objs": skinned_objs,
        "vox_size": vs,
    }
    return arm_obj


# -----------------------------------------------------------------------------
# Crouching / Crawling Feral Human Animations (ALWAYS Low & Crouched!)
#
# Canonical Axis Sign Reference (-Y front, +X left, +Z up):
#   +rx: forward/upward torso (-Y,+Z) pitches FORWARD/DOWN; downward arm swings BACK (+Y);
#        backward-downward shin folds heel UP/BACK tighter.
#   -rx: torso lifts slightly UP; downward arm swings FORWARD (-Y);
#        backward-downward shin extends DOWN/FORWARD.
#   +ry: torso rolls LEFT (+X); right arm (-X) abducts OUTWARD (-X).
#   -ry: torso rolls RIGHT (-X); left arm (+X) abducts OUTWARD (+X).
#   +rz: body/head turns toward anatomical LEFT (+X).
#   -rz: body/head turns toward anatomical RIGHT (-X).
# -----------------------------------------------------------------------------

def _lerp_pose_dict(p0: dict, p1: dict, alpha: float) -> dict:
    keys = set(p0.keys()) | set(p1.keys())
    out = {}
    a0 = 1.0 - alpha
    for k in keys:
        v0 = p0.get(k, (0.0, 0.0, 0.0))
        v1 = p1.get(k, (0.0, 0.0, 0.0))
        out[k] = (
            v0[0] * a0 + v1[0] * alpha,
            v0[1] * a0 + v1[1] * alpha,
            v0[2] * a0 + v1[2] * alpha,
        )
    return out


def _sample_keyframes(frames: list[dict], frame_idx: int, n_frames: int) -> dict:
    if n_frames == len(frames) and 0 <= frame_idx < len(frames):
        return frames[frame_idx]
    if len(frames) == 1:
        return frames[0]
    u = max(0.0, min(1.0, float(frame_idx) / max(float(n_frames - 1), 1.0)))
    pos = u * (len(frames) - 1)
    i0 = int(math.floor(pos))
    i1 = min(i0 + 1, len(frames) - 1)
    return _lerp_pose_dict(frames[i0], frames[i1], pos - i0)


def _get_cannibal_pose(anim: str, frame_idx: int, n_frames: int) -> tuple[dict, str]:
    """Return `(pose_dict, ground_mode)` for the crouching/crawling feral human Cannibal."""
    nf = max(int(n_frames), 1)
    fi = int(frame_idx) % nf if anim in ("stance", "run") else max(0, min(int(frame_idx), nf - 1))

    if anim == "stance":
        # Tense crouched feral human breathing & alert predatory head scan on all fours
        ph = (fi / float(nf)) * math.tau
        s = math.sin(ph)
        c = math.cos(ph)
        return ({
            "pelvis_loc": (0.0, 0.0, 0.008 * s),
            "pelvis":  ( 2.2 * s,  0.0,     1.4 * c),
            "chest":   (-2.8 * s,  0.8 * c, -1.8 * c),
            "neck":    ( 2.0 * s,  1.2 * c,  3.5 * c),
            "head":    ( 2.2 * s,  2.5 * c,  5.0 * c),
            "l_upper": ( 2.0 * s, -1.5 * s,  0.0),
            "l_lower": (-2.4 * s,  0.0,      0.0),
            "r_upper": ( 2.0 * s,  1.5 * s,  0.0),
            "r_lower": (-2.4 * s,  0.0,      0.0),
            "l_thigh": (-2.2 * s,  0.0,      0.0),
            "l_shin":  ( 2.6 * s,  0.0,      0.0),
            "r_thigh": (-2.2 * s,  0.0,      0.0),
            "r_shin":  ( 2.6 * s,  0.0,      0.0),
        }, "snap_zero")

    if anim == "run":
        # Fast feral human all-fours bounding scramble (ALWAYS low crouched, NEVER upright!)
        ph = (fi / float(nf)) * math.tau
        sf1 = math.sin(ph)
        cf1 = math.cos(ph)
        sf2 = math.sin(ph - 0.72)
        cf2 = math.cos(ph - 0.72)
        sh1 = math.sin(ph + math.pi)
        ch1 = math.cos(ph + math.pi)
        sh2 = math.sin(ph + math.pi - 0.65)
        ch2 = math.cos(ph + math.pi - 0.65)

        stretch = math.cos(ph - 0.30)
        bound = max(0.0, math.sin(ph * 2.0 - 0.45)) * 0.038
        p = {
            "root_loc": (0.0, -0.022 * stretch, bound),
            # Lean forward low when sprinting on all fours (+rx drops shoulders slightly lower!)
            "pelvis":  (  6.0 - 6.0 * stretch,  2.2 * sf1,  3.5 * sf1),
            "chest":   (  8.0 + 7.0 * stretch, -2.5 * sf1, -5.0 * sf1),
            # Human head stays lifted looking ahead at prey
            "neck":    ( -8.0 - 4.0 * stretch, 0.0, 2.5 * sf1),
            "head":    ( -6.0 - 3.0 * stretch, 0.0, 2.0 * sf1),
            # Human arms reach forward (-rx) then pull powerfully back (+rx)
            "l_upper": (-32.0 * sf1 - 6.0, -5.0 * max(0.0, cf1), 0.0),
            "l_lower": ( 26.0 * max(0.0, cf1) + 4.0, 0.0, 0.0),
            "l_hand":  ( 14.0 * max(0.0, cf1) - 10.0 * max(0.0, -sf1), 0.0, 0.0),
            "r_upper": (-32.0 * sf2 - 6.0,  5.0 * max(0.0, cf2), 0.0),
            "r_lower": ( 26.0 * max(0.0, cf2) + 4.0, 0.0, 0.0),
            "r_hand":  ( 14.0 * max(0.0, cf2) - 10.0 * max(0.0, -sf2), 0.0, 0.0),
            # Squatting human legs pump forward & push off low
            "l_thigh": ( 18.0 * sh1 - 2.0, -3.0 * max(0.0, -sh1), 0.0),
            "l_shin":  (-16.0 * max(0.0, sh1) + 20.0 * max(0.0, -ch1), 0.0, 0.0),
            "l_foot":  ( 14.0 * max(0.0, sh1) - 10.0 * max(0.0, -sh1), 0.0, 0.0),
            "r_thigh": ( 18.0 * sh2 - 2.0,  3.0 * max(0.0, -sh2), 0.0),
            "r_shin":  (-16.0 * max(0.0, sh2) + 20.0 * max(0.0, -ch2), 0.0, 0.0),
            "r_foot":  ( 14.0 * max(0.0, sh2) - 10.0 * max(0.0, -sh2), 0.0, 0.0),
        }
        return p, ("clamp_zero" if bound > 0.015 else "snap_zero")

    if anim == "swing":
        # Savage low crouching lunge & raking claw-slash — stays LOW & CROUCHED throughout!
        frames = [
            # f0: Coiled deep squat windup — left hand anchors low, right arm cocks wide & low
            {
                "root_loc": (0.0, 0.06, -0.01),
                "pelvis":  (  4.0,  0.0, -10.0),
                "chest":   ( 10.0,  4.0, -16.0),
                "neck":    ( -8.0,  0.0,  12.0),
                "head":    ( -6.0, -4.0,  14.0),
                "l_upper": (-14.0, -8.0,   6.0),
                "l_lower": ( 18.0,  0.0,   0.0),
                "l_hand":  ( -6.0,  0.0,   0.0),
                "r_upper": ( 20.0, 30.0, -18.0),
                "r_lower": (-24.0,  0.0, -12.0),
                "r_hand":  ( 20.0,  0.0, -10.0),
                "l_thigh": (-12.0, -4.0,   0.0),
                "l_shin":  ( 18.0,  0.0,   0.0),
                "r_thigh": (-14.0,  4.0,   0.0),
                "r_shin":  ( 20.0,  0.0,   0.0),
            },
            # f1: Explosive low crouching lunge + vicious horizontal raking swipe + snap bite!
            {
                "root_loc": (0.0, -0.10, 0.012),
                "pelvis":  ( 12.0,  0.0,  12.0),
                "chest":   ( 10.0, -5.0,  22.0),
                "neck":    (-10.0,  0.0, -12.0),
                "head":    ( -4.0,  5.0, -10.0),
                "l_upper": ( 12.0, -10.0, -8.0),
                "l_lower": ( 12.0,   0.0,  0.0),
                "l_hand":  ( -8.0,   0.0,  0.0),
                "r_upper": (-56.0,  14.0, 28.0),
                "r_lower": (-14.0,   0.0, 14.0),
                "r_hand":  ( 18.0,   0.0, 10.0),
                "l_thigh": ( 18.0,  -4.0,  0.0),
                "l_shin":  (-14.0,   0.0,  0.0),
                "l_foot":  ( 12.0,   0.0,  0.0),
                "r_thigh": ( 14.0,   4.0,  0.0),
                "r_shin":  (-10.0,   0.0,  0.0),
                "r_foot":  ( 10.0,   0.0,  0.0),
            },
            # f2: Follow-through low rake & recoil
            {
                "root_loc": (0.0, -0.05, 0.0),
                "pelvis":  (  8.0,  0.0,   8.0),
                "chest":   (  8.0, -3.0,  14.0),
                "neck":    ( -6.0,  0.0,  -8.0),
                "head":    ( -2.0,  3.0,  -6.0),
                "l_upper": (  6.0, -6.0,  -4.0),
                "l_lower": (  8.0,  0.0,   0.0),
                "r_upper": (-26.0, -10.0, 30.0),
                "r_lower": (-14.0,   0.0, 10.0),
                "r_hand":  ( 10.0,   0.0,  8.0),
                "l_thigh": ( 10.0,  -2.0,  0.0),
                "l_shin":  ( -8.0,   0.0,  0.0),
                "r_thigh": (  8.0,   2.0,  0.0),
                "r_shin":  ( -6.0,   0.0,  0.0),
            },
            # f3: Settle smoothly back onto all fours
            {
                "root_loc": (0.0, -0.02, 0.0),
                "pelvis":  (  2.0,  0.0,  2.0),
                "chest":   (  3.0,  0.0,  4.0),
                "neck":    ( -2.0,  0.0, -2.0),
                "head":    (  0.0,  0.0, -2.0),
                "l_upper": (  2.0, -2.0,  0.0),
                "l_lower": (  4.0,  0.0,  0.0),
                "r_upper": ( -8.0,  2.0,  8.0),
                "r_lower": (  4.0,  0.0,  2.0),
                "l_thigh": (  3.0,  0.0,  0.0),
                "l_shin":  ( -2.0,  0.0,  0.0),
                "r_thigh": (  3.0,  0.0,  0.0),
                "r_shin":  ( -2.0,  0.0,  0.0),
            },
        ]
        pose = _sample_keyframes(frames, fi, nf)
        return pose, ("clamp_zero" if fi == 1 and nf == 4 else "snap_zero")

    if anim == "block":
        # Hunkered ultra-low defensive human flinch / cower behind braced forearms
        t = 0.0 if fi == 0 else 1.0
        return ({
            "root_loc": (0.0, 0.04 + 0.012 * t, -0.02),
            "pelvis":  (  6.0 + 2.0 * t,  0.0, -6.0),
            "chest":   ( 16.0 + 3.0 * t,  2.0 * t, -6.0 - 2.0 * t),
            "neck":    (  8.0 + 2.0 * t,  0.0,  4.0),
            "head":    ( 10.0 + 2.5 * t, -5.0,  8.0),
            "l_upper": (-24.0 - 4.0 * t, -14.0 - 3.0 * t,  10.0),
            "l_lower": ( 34.0 + 5.0 * t,   0.0,            -8.0),
            "l_hand":  (-10.0,             0.0,             0.0),
            "r_upper": (-28.0 - 4.0 * t,  16.0 + 3.0 * t, -12.0),
            "r_lower": ( 38.0 + 5.0 * t,   0.0,            10.0),
            "r_hand":  (-10.0,             0.0,             0.0),
            "l_thigh": (-14.0 - 3.0 * t, -5.0, 0.0),
            "l_shin":  ( 20.0 + 4.0 * t,  0.0, 0.0),
            "r_thigh": (-14.0 - 3.0 * t,  5.0, 0.0),
            "r_shin":  ( 20.0 + 4.0 * t,  0.0, 0.0),
        }, "snap_zero")

    if anim == "die":
        # Smooth collapse from ~38-deg crouched human squat flat face-down onto swamp mud!
        frames = [
            # f0: Hit jolt — torso flinches, head snaps, knees/elbows begin giving way
            {
                "root_loc": (0.0, 0.02, 0.0),
                "pelvis":  (  4.0,  3.0,  4.0),
                "chest":   ( -6.0,  3.0, -6.0),
                "neck":    ( -8.0,  4.0, -6.0),
                "head":    (-10.0,  6.0, -8.0),
                "l_upper": (-14.0, -14.0, 0.0),
                "l_lower": ( 14.0,   0.0, 0.0),
                "r_upper": (-10.0,  16.0, 0.0),
                "r_lower": ( 12.0,   0.0, 0.0),
                "l_thigh": ( -6.0,  -6.0, 0.0),
                "l_shin":  ( 12.0,   0.0, 0.0),
                "r_thigh": ( -4.0,   6.0, 0.0),
                "r_shin":  ( 10.0,   0.0, 0.0),
            },
            # f1: Arms buckle forward/outward, chest plunges down toward ground
            {
                "root_loc": (0.0, -0.02, 0.0),
                "pelvis":  ( 16.0,  6.0,  6.0),
                "chest":   (  6.0,  4.0,  4.0),
                "neck":    (  4.0,  6.0,  8.0),
                "head":    (  4.0, 10.0, 12.0),
                "l_upper": (-38.0, -22.0, 12.0),
                "l_lower": ( 14.0,   0.0, -6.0),
                "r_upper": (-32.0,  24.0, -10.0),
                "r_lower": ( 12.0,   0.0,  6.0),
                "l_thigh": (-14.0, -14.0,  6.0),
                "l_shin":  ( 28.0,   0.0,  0.0),
                "r_thigh": (-12.0,  16.0, -6.0),
                "r_shin":  ( 26.0,   0.0,  0.0),
            },
            # f2: Crashing forward face-down, limbs splaying wide
            {
                "root_loc": (0.0, -0.05, 0.0),
                "pelvis":  ( 30.0,  8.0,  8.0),
                "chest":   (  8.0,  4.0,  6.0),
                "neck":    (  2.0,  6.0, 12.0),
                "head":    (  0.0, 14.0, 20.0),
                "l_upper": (-76.0, -24.0, 18.0),
                "l_lower": (  8.0,   0.0, -6.0),
                "l_hand":  (  8.0,   0.0,  0.0),
                "r_upper": (-70.0,  26.0, -16.0),
                "r_lower": (  6.0,   0.0,  6.0),
                "r_hand":  (  8.0,   0.0,  0.0),
                "l_thigh": (-26.0, -22.0, 12.0),
                "l_shin":  ( 52.0,   0.0,  0.0),
                "l_foot":  (-24.0,   0.0,  0.0),
                "r_thigh": (-24.0,  24.0, -12.0),
                "r_shin":  ( 50.0,   0.0,  0.0),
                "r_foot":  (-24.0,   0.0,  0.0),
            },
            # f3: Chest & cheek hit swamp mud, arms & legs flattened
            {
                "root_loc": (0.0, -0.07, 0.0),
                "pelvis":  ( 40.0, 10.0, 10.0),
                "chest":   (  6.0,  4.0,  6.0),
                "neck":    ( -2.0,  8.0, 16.0),
                "head":    ( -4.0, 20.0, 28.0),
                "l_upper": (-104.0, -24.0, 20.0),
                "l_lower": (   4.0,   0.0, -4.0),
                "l_hand":  (  10.0,   0.0,  0.0),
                "r_upper": ( -98.0,  26.0, -18.0),
                "r_lower": (   4.0,   0.0,  4.0),
                "r_hand":  (  10.0,   0.0,  0.0),
                "l_thigh": ( -38.0, -26.0, 16.0),
                "l_shin":  (  70.0,   0.0,  0.0),
                "l_foot":  ( -34.0,   0.0,  0.0),
                "r_thigh": ( -36.0,  28.0, -16.0),
                "r_shin":  (  68.0,   0.0,  0.0),
                "r_foot":  ( -34.0,   0.0,  0.0),
            },
            # f4: Settling flat prone onto mud
            {
                "root_loc": (0.0, -0.08, 0.0),
                "pelvis":  ( 45.0, 12.0, 10.0),
                "chest":   (  5.0,  3.0,  6.0),
                "neck":    ( -4.0,  8.0, 18.0),
                "head":    ( -6.0, 24.0, 32.0),
                "l_upper": (-118.0, -24.0, 20.0),
                "l_lower": (   2.0,   0.0, -4.0),
                "l_hand":  (  12.0,   0.0,  0.0),
                "r_upper": (-112.0,  26.0, -18.0),
                "r_lower": (   2.0,   0.0,  4.0),
                "r_hand":  (  12.0,   0.0,  0.0),
                "l_thigh": ( -44.0, -30.0, 18.0),
                "l_shin":  (  78.0,   0.0,  0.0),
                "l_foot":  ( -40.0,   0.0,  0.0),
                "r_thigh": ( -42.0,  32.0, -18.0),
                "r_shin":  (  76.0,   0.0,  0.0),
                "r_foot":  ( -40.0,   0.0,  0.0),
            },
            # f5: Final motionless corpse splayed flat face-down on swamp mud
            {
                "root_loc": (0.0, -0.085, 0.0),
                "pelvis":  ( 47.0, 12.0, 10.0),
                "chest":   (  4.0,  3.0,  6.0),
                "neck":    ( -4.0,  8.0, 18.0),
                "head":    ( -6.0, 26.0, 34.0),
                "l_upper": (-124.0, -24.0, 20.0),
                "l_lower": (   0.0,   0.0, -4.0),
                "l_hand":  (  12.0,   0.0,  0.0),
                "r_upper": (-118.0,  26.0, -18.0),
                "r_lower": (   0.0,   0.0,  4.0),
                "r_hand":  (  12.0,   0.0,  0.0),
                "l_thigh": ( -48.0, -32.0, 18.0),
                "l_shin":  (  82.0,   0.0,  0.0),
                "l_foot":  ( -44.0,   0.0,  0.0),
                "r_thigh": ( -46.0,  34.0, -18.0),
                "r_shin":  (  80.0,   0.0,  0.0),
                "r_foot":  ( -44.0,   0.0,  0.0),
            },
        ]
        return _sample_keyframes(frames, fi, nf), "snap_zero"

    raise ValueError(f"Unknown cannibal animation: {anim!r}")


# -----------------------------------------------------------------------------
# Public Poser: pose_cannibal(arm, anim, frame_idx, n_frames) -> None
# -----------------------------------------------------------------------------

def _ensure_rig_cache(arm) -> dict:
    info = _RIG_REGISTRY.get(arm.name)
    if info is not None:
        return info

    rest_ml = {}
    rest_ml_inv = {}
    for bname in CANNIBAL_BONE_NAMES:
        if bname in arm.data.bones:
            ml = arm.data.bones[bname].matrix_local.copy()
            rest_ml[bname] = ml
            rest_ml_inv[bname] = ml.inverted()
    mesh_objs = [o for o in arm.children if o.type == "MESH"]
    info = {
        "rest_ml": rest_ml,
        "rest_ml_inv": rest_ml_inv,
        "mesh_objs": mesh_objs,
        "vox_size": VOX_SIZE,
    }
    _RIG_REGISTRY[arm.name] = info
    return info


def pose_cannibal(arm, anim: str, frame_idx: int, n_frames: int) -> None:
    """Apply canonical crouching/crawling human pose to `arm` with exact Z = 0 grounding."""
    import bpy
    import mathutils

    info = _ensure_rig_cache(arm)
    rest_ml = info["rest_ml"]
    rest_ml_inv = info["rest_ml_inv"]
    mesh_objs = info["mesh_objs"]
    pose_bones = arm.pose.bones

    pose, ground_mode = _get_cannibal_pose(anim, frame_idx, n_frames)

    rloc = pose.get("root_loc", (0.0, 0.0, 0.0))
    arm.location = mathutils.Vector((float(rloc[0]), float(rloc[1]), float(rloc[2])))

    for bname in CANNIBAL_BONE_NAMES:
        if bname not in pose_bones or bname not in rest_ml:
            continue
        pb = pose_bones[bname]
        pb.rotation_mode = "QUATERNION"
        deg = pose.get(bname, (0.0, 0.0, 0.0))
        R_can = mathutils.Euler(
            (math.radians(deg[0]), math.radians(deg[1]), math.radians(deg[2])),
            "XYZ",
        ).to_matrix().to_4x4()

        if bname == "pelvis" and "pelvis_loc" in pose:
            px, py, pz = pose["pelvis_loc"]
            T_can = mathutils.Matrix.Translation((px, py, pz)) @ R_can
        else:
            T_can = R_can

        head_p = rest_ml[bname].translation
        T_world = mathutils.Matrix.Translation(head_p) @ T_can @ mathutils.Matrix.Translation(-head_p)
        mb = rest_ml_inv[bname] @ T_world @ rest_ml[bname]
        loc, rot_q, _scl = mb.decompose()
        pb.location = loc
        pb.rotation_quaternion = rot_q

    bpy.context.view_layer.update()

    if ground_mode in ("snap_zero", "clamp_zero") and mesh_objs:
        deps = bpy.context.evaluated_depsgraph_get()
        min_z = 1e9
        for obj in mesh_objs:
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
            if ground_mode == "snap_zero":
                arm.location.z -= min_z
                bpy.context.view_layer.update()
            elif ground_mode == "clamp_zero" and min_z < 0.0:
                arm.location.z -= min_z
                bpy.context.view_layer.update()
