"""IdleRealm Hero V2 — High-Detail Realistic ~20,000-Voxel Male Hero Base.

Built from scratch on a strict 1:1:1 cubic voxel grid calibrated to IdleRealm's
A 2.0 voxel density (~112 voxels tall -> ~0.0147 world units/voxel at 1.65u hero
height, matching the 1/66 world-unit building kit standard).

Architecture highlights:
- Pure 3D anatomical SDF sculpting with natural spinal S-curve, classical heroic
  7.3-head proportions, balanced athletic musculature, and relaxed grounded stance
  (muscle definition comes purely from real sculpted 3D voxel geometry + Cycles
  lighting — zero fake painted muscle stripes).
- Strict per-voxel body-part and equipment-slot tagging, plus exact anatomical
  landmark anchors exported for modular equipment layers:
    headpiece, torso, pants, gloves, boots, jewelry (amulet, rings, bracelets,
    circlet/earrings).
- Clean culled-face 1:1:1 cubic mesh generation in Blender with subtle 3D voxel
  ambient occlusion and per-material Cycles Principled BSDF shading.

Usage:
    blender -b --python tools/blender/hero_v2_voxel.py -- <out_dir> [--samples=32] [--underwear=1]
"""

import json
import math
import os
import sys
import time
import numpy as np

# -----------------------------------------------------------------------------
# Color Helpers (sRGB hex -> linear RGB for Blender vertex color attributes)
# -----------------------------------------------------------------------------

def hex_to_lin(h):
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return np.array(
        [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb],
        dtype=np.float32,
    )


# Cohesive, natural heroic skin palette — tight realistic value range so 3D
# Cycles lighting and sculpted geometry define every muscle plane cleanly.
COL_SKIN_BASE   = hex_to_lin("#dfa782")
COL_SKIN_BLUSH  = hex_to_lin("#d48d72")
COL_SKIN_LIP_U  = hex_to_lin("#be7b66")
COL_SKIN_LIP_L  = hex_to_lin("#cc8974")
COL_SKIN_NIPPLE = hex_to_lin("#c6866c")
COL_SKIN_NAIL   = hex_to_lin("#ecc4ac")

# Realistic deep-set eye & brow palette (subtle, never cartoonish)
COL_EYE_SCLERA  = hex_to_lin("#eae4da")
COL_EYE_IRIS    = hex_to_lin("#2b4257")
COL_BROW        = hex_to_lin("#3d2516")

# Layered chestnut-brown heroic hair palette
COL_HAIR_ROOT   = hex_to_lin("#2a170c")
COL_HAIR_BASE   = hex_to_lin("#482b18")
COL_HAIR_MID    = hex_to_lin("#613c22")
COL_HAIR_HIGH   = hex_to_lin("#7c5130")

# Modest fitted neutral linen undergarments (standard RPG unequipped hero base)
COL_LINEN_BASE  = hex_to_lin("#cdc3ac")
COL_LINEN_SHADE = hex_to_lin("#b4a990")
COL_BAND_BASE   = hex_to_lin("#7b705c")
COL_BAND_DARK   = hex_to_lin("#5e5444")

# Material IDs (maps to separate Blender materials for accurate roughness/SSS)
MAT_SKIN  = 1
MAT_HAIR  = 2
MAT_EYE   = 3
MAT_LINEN = 4

# Body part / rig-region IDs (ready for future animation + modular equipment)
PART_NAMES = {
    0: "empty",
    1: "head",
    2: "hair",
    3: "neck",
    4: "torso",
    5: "pelvis",
    6: "upper_arm_l",
    7: "upper_arm_r",
    8: "forearm_l",
    9: "forearm_r",
    10: "hand_l",
    11: "hand_r",
    12: "thigh_l",
    13: "thigh_r",
    14: "shin_l",
    15: "shin_r",
    16: "foot_l",
    17: "foot_r",
    18: "underwear",
}


# -----------------------------------------------------------------------------
# Vectorized SDF Primitives (pure NumPy)
# -----------------------------------------------------------------------------

def smin(a, b, k=1.2):
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k=1.0):
    return -smin(-a, -b, k)


def sd_sphere(x, y, z, cx, cy, cz, r):
    return np.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2) - r


def sd_ellipsoid(x, y, z, cx, cy, cz, rx, ry, rz):
    px = (x - cx) / rx
    py = (y - cy) / ry
    pz = (z - cz) / rz
    k0 = np.sqrt(px * px + py * py + pz * pz)
    qx = px / rx
    qy = py / ry
    qz = pz / rz
    k1 = np.sqrt(qx * qx + qy * qy + qz * qz) + 1e-8
    return k0 * (k0 - 1.0) / k1


def sd_capsule(x, y, z, ax, ay, az, bx, by, bz, r):
    pax, pay, paz = x - ax, y - ay, z - az
    bax, bay, baz = bx - ax, by - ay, bz - az
    lsq = bax * bax + bay * bay + baz * baz + 1e-9
    t = np.clip((pax * bax + pay * bay + paz * baz) / lsq, 0.0, 1.0)
    dx = pax - t * bax
    dy = pay - t * bay
    dz = paz - t * baz
    return np.sqrt(dx * dx + dy * dy + dz * dz) - r


def sd_tapered_capsule(x, y, z, ax, ay, az, bx, by, bz, ra, rb):
    pax, pay, paz = x - ax, y - ay, z - az
    bax, bay, baz = bx - ax, by - ay, bz - az
    lsq = bax * bax + bay * bay + baz * baz + 1e-9
    t = np.clip((pax * bax + pay * bay + paz * baz) / lsq, 0.0, 1.0)
    dx = pax - t * bax
    dy = pay - t * bay
    dz = paz - t * baz
    r = ra + t * (rb - ra)
    return np.sqrt(dx * dx + dy * dy + dz * dz) - r


def sd_elliptic_capsule(x, y, z, ax, ay, az, bx, by, bz, rxa, rya, rxb, ryb):
    pax, pay, paz = x - ax, y - ay, z - az
    bax, bay, baz = bx - ax, by - ay, bz - az
    lsq = bax * bax + bay * bay + baz * baz + 1e-9
    t = np.clip((pax * bax + pay * bay + paz * baz) / lsq, 0.0, 1.0)
    dx = pax - t * bax
    dy = pay - t * bay
    dz = paz - t * baz
    rx = rxa + t * (rxb - rxa)
    ry = rya + t * (ryb - rya)
    rm = np.minimum(rx, ry)
    nx = dx / rx
    ny = dy / ry
    nz = dz / rm
    return (np.sqrt(nx * nx + ny * ny + nz * nz) - 1.0) * rm


def sd_box(x, y, z, cx, cy, cz, sx, sy, sz, r=0.5):
    dx = np.abs(x - cx) - sx + r
    dy = np.abs(y - cy) - sy + r
    dz = np.abs(z - cz) - sz + r
    qx = np.maximum(dx, 0.0)
    qy = np.maximum(dy, 0.0)
    qz = np.maximum(dz, 0.0)
    return np.sqrt(qx * qx + qy * qy + qz * qz) + np.minimum(np.maximum(dx, np.maximum(dy, dz)), 0.0) - r


def rot_pt_z(x, y, cx, cy, angle_rad):
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    dx, dy = x - cx, y - cy
    return cx + c * dx - s * dy, cy + s * dx + c * dy


def hash3(ix, iy, iz):
    h = (ix * 374761393 + iy * 668265263 + iz * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFF) / 65535.0


# -----------------------------------------------------------------------------
# Anatomical Landmarks (Canonical Space: Z=0 sole, Z=112.5 hair crown)
# -----------------------------------------------------------------------------

LANDMARKS = {
    "sole_z": 0.0,
    "ankle_l": (-6.8, -0.6, 5.5),
    "ankle_r": (6.8, -0.6, 5.5),
    "knee_l": (-6.5, 0.7, 31.5),
    "knee_r": (6.5, 0.7, 31.5),
    "hip_l": (-5.9, -0.2, 56.0),
    "hip_r": (5.9, -0.2, 56.0),
    "pelvis_center": (0.0, -0.3, 57.5),
    "waist_center": (0.0, 0.3, 66.5),
    "navel": (0.0, 6.4, 66.5),
    "chest_center": (0.0, 0.2, 80.5),
    "sternum_amulet": (0.0, 7.2, 85.0),
    "clavicle_notch": (0.0, 4.6, 89.2),
    "shoulder_l": (-12.6, -0.8, 86.2),
    "shoulder_r": (12.6, -0.8, 86.2),
    "elbow_l": (-16.4, -1.2, 69.5),
    "elbow_r": (16.4, -1.2, 69.5),
    "wrist_l": (-17.2, 2.2, 55.2),
    "wrist_r": (17.2, 2.2, 55.2),
    "ring_finger_l": (-17.0, 2.0, 46.8),
    "ring_finger_r": (17.0, 2.0, 46.8),
    "neck_base": (0.0, 0.2, 89.8),
    "neck_top": (0.0, 1.0, 96.0),
    "ear_l": (-6.3, 0.2, 102.0),
    "ear_r": (6.3, 0.2, 102.0),
    "brow_circlet": (0.0, 6.4, 106.0),
    "head_center": (0.0, 0.9, 103.5),
    "crown": (0.0, 0.2, 112.5),
}


# -----------------------------------------------------------------------------
# Hero V2 Sculpted Anatomy Builder (Iteration 2 — Balanced 7.3-Head Proportions)
# -----------------------------------------------------------------------------

def build_hero_voxels(scale=1.0, underwear=True):
    """Evaluate the sculpted anatomical SDF on a strict 1:1:1 integer voxel grid."""
    gx0, gx1 = int(math.floor(-24 * scale)), int(math.ceil(24 * scale)) + 1
    gy0, gy1 = int(math.floor(-13 * scale)), int(math.ceil(15 * scale)) + 1
    gz0, gz1 = 0, int(math.ceil(116 * scale)) + 1

    gx = np.arange(gx0, gx1, dtype=np.float32)
    gy = np.arange(gy0, gy1, dtype=np.float32)
    gz = np.arange(gz0, gz1, dtype=np.float32)

    X, Y, Z = np.meshgrid(gx, gy, gz, indexing="ij")
    x = X / scale
    y = Y / scale
    z = Z / scale
    ax = np.abs(x)

    # =========================================================================
    # 1. TORSO & PELVIS (Natural S-curve, athletic V-taper, clean smooth planes)
    # =========================================================================
    # Full thoracic ribcage (deeper front-to-back for a strong side profile!)
    d_ribcage = sd_ellipsoid(x, y, z, 0.0, -0.3, 80.2, 9.6, 7.2, 10.6)
    # Upper back lats flaring gently to underarms
    d_lats = sd_elliptic_capsule(
        ax, y, z,
        6.0, -1.6, 68.0,
        9.1, -1.9, 83.2,
        3.5, 3.2, 4.3, 4.0,
    )
    # Waist & core column (slight inward lumbar curve at back)
    d_abdomen = sd_elliptic_capsule(
        x, y, z,
        0.0, 0.2, 61.2,
        0.0, 0.5, 74.5,
        8.6, 5.9, 9.0, 6.3,
    )
    # Athletic external obliques
    d_obliques = sd_tapered_capsule(ax, y, z, 7.5, 0.3, 72.8, 7.8, 0.3, 61.8, 2.6, 3.1)

    # Pelvis & hips (natural pelvic tilt + full rounded athletic glutes)
    d_pelvis = sd_ellipsoid(x, y, z, 0.0, -0.2, 57.8, 9.9, 6.4, 6.4)
    d_glute_max = sd_ellipsoid(ax, y, z, 4.8, -3.9, 55.4, 5.0, 4.8, 5.6)
    d_glute_med = sd_ellipsoid(ax, y, z, 6.9, -2.0, 59.6, 3.6, 4.0, 3.8)
    d_glutes = smin(d_glute_max, d_glute_med, k=2.4)

    # Pectoralis major — broad, smooth athletic chest sweeping into anterior deltoid
    d_pec_main = sd_ellipsoid(ax, y, z, 4.7, 4.4, 82.0, 5.3, 3.9, 4.0)
    d_pec_tail = sd_tapered_capsule(ax, y, z, 7.4, 4.0, 83.2, 11.4, 1.5, 84.8, 2.6, 2.1)
    d_pecs = smin(d_pec_main, d_pec_tail, k=2.2)
    # Gentle lower pectoral contour & soft sternal separation (no harsh jagged cut!)
    d_pec_under = sd_capsule(ax, y, z, 1.5, 7.3, 77.6, 8.2, 5.8, 78.2, 0.75)
    d_sternum_cut = sd_capsule(x, y, z, 0.0, 8.0, 85.8, 0.0, 7.8, 78.5, 0.85)

    # Smooth athletic clavicles & graceful trapezius slope (clean continuous ridge, zero bumps!)
    d_clavicle = sd_tapered_capsule(ax, y, z, 1.8, 4.3, 88.2, 10.8, 0.0, 87.6, 1.45, 1.55)
    d_trap_upper = sd_tapered_capsule(ax, y, z, 2.8, -1.5, 92.5, 10.6, -1.6, 87.4, 2.5, 2.6)
    d_trap_mid = sd_ellipsoid(ax, y, z, 4.1, -4.8, 82.5, 4.2, 2.7, 5.4)
    d_traps = smin(d_trap_upper, d_trap_mid, k=2.6)

    # Scapulae & erector spinae (clean muscular back relief)
    d_scapula = sd_ellipsoid(ax, y, z, 5.4, -5.0, 81.8, 3.5, 2.5, 4.5)
    d_erector = sd_tapered_capsule(ax, y, z, 2.5, -4.8, 78.0, 2.3, -3.7, 62.0, 2.4, 2.0)
    d_spine_groove = sd_capsule(x, y, z, 0.0, -7.2, 86.5, 0.0, -5.4, 61.5, 1.2)

    # Rectus Abdominis — refined smooth athletic relief (natural sculpted planes)
    d_ab1 = sd_ellipsoid(ax, y, z, 2.3, 5.1, 74.6, 2.5, 1.7, 2.0)
    d_ab2 = sd_ellipsoid(ax, y, z, 2.3, 5.3, 70.6, 2.5, 1.8, 2.0)
    d_ab3 = sd_ellipsoid(ax, y, z, 2.1, 5.1, 66.2, 2.4, 1.8, 2.2)
    d_ab_low = sd_ellipsoid(x, y, z, 0.0, 4.8, 62.0, 4.2, 2.0, 2.6)
    d_abs = smin(smin(d_ab1, d_ab2, k=2.0), smin(d_ab3, d_ab_low, k=2.1), k=2.0)
    d_linea = sd_capsule(x, y, z, 0.0, 7.2, 76.5, 0.0, 6.9, 63.0, 0.60)
    d_navel = sd_sphere(x, y, z, 0.0, 6.65, 66.2, 0.72)
    d_apollo = sd_capsule(ax, y, z, 7.2, 2.6, 63.2, 2.4, 5.2, 57.4, 1.45)

    # Smooth torso union
    d_torso = smin(d_ribcage, d_abdomen, k=3.5)
    d_torso = smin(d_torso, d_lats, k=3.0)
    d_torso = smin(d_torso, d_obliques, k=2.8)
    d_torso = smin(d_torso, d_pelvis, k=3.2)
    d_torso = smin(d_torso, d_glutes, k=2.8)
    d_torso = smin(d_torso, d_pecs, k=2.8)
    d_torso = smax(d_torso, -d_pec_under, k=0.7)
    d_torso = smax(d_torso, -d_sternum_cut, k=0.6)
    d_torso = smin(d_torso, d_abs, k=2.4)
    d_torso = smax(d_torso, -d_linea, k=0.5)
    d_torso = smax(d_torso, -d_navel, k=0.4)
    d_torso = smin(d_torso, d_apollo, k=2.0)
    d_torso = smin(d_torso, d_clavicle, k=3.2)
    d_torso = smin(d_torso, d_traps, k=3.2)
    d_torso = smin(d_torso, d_scapula, k=2.2)
    d_torso = smin(d_torso, d_erector, k=2.2)
    d_torso = smax(d_torso, -d_spine_groove, k=0.9)

    # =========================================================================
    # 2. NECK (Shorter, cleaner, athletic forward tilt: z = 88.5..96.8)
    # =========================================================================
    d_neck_core = sd_tapered_capsule(x, y, z, 0.0, -0.1, 88.5, 0.0, 0.9, 97.2, 3.7, 3.35)
    d_scm = sd_tapered_capsule(ax, y, z, 3.3, -0.1, 96.8, 1.2, 3.7, 89.2, 1.25, 1.15)
    d_nape = sd_tapered_capsule(ax, y, z, 1.9, -2.2, 97.2, 2.3, -2.7, 89.5, 1.5, 2.0)
    d_neck = smin(d_neck_core, d_scm, k=1.5)
    d_neck = smin(d_neck, d_nape, k=1.6)

    # =========================================================================
    # 3. HEAD & HANDSOME REALISTIC MALE FACE (7.3-head ratio: 15.5 vox tall!)
    #    Chin ~95.5, Mouth ~98.4, Nose tip ~100.6, Eyes ~103.0, Brow ~104.5, Crown ~111.2
    # =========================================================================
    # Full realistic cranium (11.8 vox wide x 13.6 vox deep x 13.2 vox tall)
    d_cranium = sd_ellipsoid(x, y, z, 0.0, -0.2, 104.8, 5.85, 6.8, 6.6)
    # Broad flat-angled male forehead
    d_forehead = sd_box(x, y, z, 0.0, 3.2, 106.2, 4.75, 3.0, 3.0, r=1.6)
    d_temple_cut = sd_ellipsoid(ax, y, z, 6.2, 3.0, 105.5, 1.25, 2.1, 2.2)

    # Facial mass & sculpted zygomatic cheekbones
    d_midface = sd_ellipsoid(x, y, z, 0.0, 2.9, 101.6, 5.05, 4.1, 4.0)
    d_cheekbone = sd_ellipsoid(ax, y, z, 3.9, 4.1, 101.8, 1.85, 1.8, 1.55)

    # Strong male brow ridge (casts real shadow into eye sockets!)
    d_brow_ridge = sd_capsule(ax, y, z, 0.0, 6.1, 104.6, 3.9, 5.4, 104.7, 1.0)
    # Clean orbital sockets under brow ridge
    d_orbit = sd_ellipsoid(ax, y, z, 2.4, 6.0, 103.1, 1.65, 1.35, 1.1)

    # Clean strong male jawline & smooth defined chin (no jagged sawtooth!)
    d_jaw_angle = sd_tapered_capsule(ax, y, z, 4.8, 0.4, 102.0, 4.2, 1.7, 97.9, 1.65, 1.65)
    d_jaw_body = sd_tapered_capsule(ax, y, z, 4.2, 1.7, 97.9, 1.4, 5.2, 96.5, 1.75, 1.65)
    d_chin = sd_ellipsoid(x, y, z, 0.0, 5.2, 96.6, 2.55, 2.05, 1.65)
    # Gentle cheek plane taper (NOT gaunt/pitted!)
    d_cheek_hollow = sd_ellipsoid(ax, y, z, 5.8, 3.8, 99.6, 1.0, 1.35, 1.3)

    # Classical straight male nose (refined profile projection, clean tip + nostrils)
    d_nose_bridge = sd_tapered_capsule(x, y, z, 0.0, 5.8, 104.0, 0.0, 7.15, 100.7, 0.75, 0.90)
    d_nose_tip = sd_ellipsoid(x, y, z, 0.0, 7.25, 100.6, 0.88, 0.85, 0.74)
    d_nostrils = sd_ellipsoid(ax, y, z, 1.05, 6.4, 100.4, 0.78, 0.72, 0.62)
    d_nose = smin(smin(d_nose_bridge, d_nose_tip, k=0.45), d_nostrils, k=0.45)

    # Subtle realistic mouth & lips (clean philtrum gap below nose!)
    d_muzzle = sd_ellipsoid(x, y, z, 0.0, 5.0, 98.7, 2.85, 2.1, 1.85)
    d_lip_u = sd_capsule(ax, y, z, 0.0, 6.65, 98.9, 1.55, 6.2, 98.8, 0.48)
    d_lip_l = sd_capsule(ax, y, z, 0.0, 6.55, 98.0, 1.35, 6.1, 98.1, 0.52)
    d_mouth_crease = sd_capsule(x, y, z, 0.0, 7.1, 98.45, 1.65, 6.6, 98.45, 0.28)
    d_mentolabial = sd_capsule(x, y, z, -1.4, 6.75, 97.3, 1.4, 6.75, 97.3, 0.40)

    # Sculpted ears (brow to nose-base height, tucked close to sides of skull)
    d_ear_outer = sd_ellipsoid(ax, y, z, 6.05, 0.1, 102.2, 0.95, 1.55, 2.35)
    d_ear_inner = sd_ellipsoid(ax, y, z, 6.6, 0.4, 102.2, 0.7, 0.8, 1.1)
    d_ear = smax(d_ear_outer, -d_ear_inner, k=0.35)

    # Assemble face seamlessly
    d_head = smin(d_cranium, d_forehead, k=1.6)
    d_head = smax(d_head, -d_temple_cut, k=0.7)
    d_head = smin(d_head, d_midface, k=2.0)
    d_head = smin(d_head, d_cheekbone, k=1.4)
    d_head = smin(d_head, d_jaw_angle, k=1.8)
    d_head = smin(d_head, d_jaw_body, k=1.8)
    d_head = smin(d_head, d_chin, k=1.5)
    d_head = smin(d_head, d_muzzle, k=1.4)
    d_head = smax(d_head, -d_cheek_hollow, k=0.8)
    d_head = smax(d_head, -d_orbit, k=0.6)
    d_head = smin(d_head, d_brow_ridge, k=0.8)
    d_head = smin(d_head, d_nose, k=0.55)
    d_head = smin(d_head, d_lip_u, k=0.45)
    d_head = smin(d_head, d_lip_l, k=0.45)
    d_head = smax(d_head, -d_mouth_crease, k=0.25)
    d_head = smax(d_head, -d_mentolabial, k=0.35)
    d_head = smin(d_head, d_ear, k=0.55)

    # Eyeballs nestled cleanly inside orbital sockets
    d_eyeball = sd_sphere(ax, y, z, 2.4, 5.5, 103.05, 1.15)
    d_head_full = np.minimum(d_head, d_eyeball)

    # =========================================================================
    # 4. VOLUMETRIC HEROIC HAIR (Fuller crown, natural swept bangs, clean nape)
    # =========================================================================
    d_hair_cap = sd_ellipsoid(x, y, z, 0.0, -0.5, 106.4, 6.65, 7.65, 6.95)
    # Natural curved hairline leaving clean forehead with subtle soft sweep
    hairline_y = 4.2 - 0.11 * (x * x) + 0.45 * np.sin(x * 0.65)
    d_hair_face_cut = y - hairline_y
    # Clean tapered back neckline
    d_hair_low_cut = (99.4 + 0.50 * np.maximum(y + 2.5, 0.0)) - z
    d_hair = smax(d_hair_cap, d_hair_face_cut, k=1.0)
    d_hair = smax(d_hair, d_hair_low_cut, k=1.0)

    # Layered swept locks for authentic heroic silhouette from all 8 angles
    locks = [
        # Full swept crown waves (left-parted, sweeping right & slightly back)
        (-3.6, 2.5, 110.6,  3.2, 0.8, 111.6, 2.25, 2.0),
        (-1.6, 4.2, 109.8,  4.4, 2.4, 110.0, 1.95, 1.65),
        (-4.6, 0.2, 110.0,  2.2, -2.8, 111.0, 2.4, 2.05),
        ( 0.8, -1.4, 110.8, 4.8, -4.0, 108.8, 2.2, 1.75),
        # Soft asymmetric swept frontal bangs breaking up the hairline naturally
        (-1.8, 5.7, 108.6, -4.8, 4.5, 106.1, 1.45, 1.05),
        (-0.4, 6.1, 108.4,  2.4, 5.8, 107.0, 1.35, 1.05),
        ( 1.8, 5.6, 108.6,  4.6, 4.5, 106.4, 1.4, 1.05),
        ( 3.2, 4.9, 108.2,  5.7, 3.2, 105.4, 1.35, 1.0),
        # Tapered temples & neat sideburns in front of ears
        (-6.0, 2.0, 106.6, -5.8, 2.2, 101.6, 1.25, 0.85),
        ( 6.0, 2.0, 106.6,  5.8, 2.2, 101.6, 1.25, 0.85),
        # Back volume tapering smoothly into nape
        (-3.8, -5.2, 106.4, -3.2, -6.0, 99.8, 2.0, 1.3),
        ( 0.0, -5.8, 106.8,  0.2, -6.2, 99.2, 2.15, 1.35),
        ( 3.8, -5.2, 106.4,  3.2, -6.0, 99.8, 2.0, 1.3),
    ]
    for a1, a2, a3, b1, b2, b3, ra, rb in locks:
        d_hair = smin(d_hair, sd_tapered_capsule(x, y, z, a1, a2, a3, b1, b2, b3, ra, rb), k=1.0)

    # Protect ears & lower face from hair overlap
    d_ear_protect = sd_ellipsoid(ax, y, z, 6.3, 0.2, 102.0, 1.45, 1.85, 2.4)
    d_hair = smax(d_hair, -d_ear_protect, k=0.55)

    # =========================================================================
    # 5. ARMS & BARE SCULPTED HANDS (Natural heroic hang, clear torso gap!)
    # =========================================================================
    # Shoulder (12.6, -0.8, 86.2) -> Elbow (16.4, -1.2, 69.5) -> Wrist (17.2, 2.2, 55.2)
    d_delt_lat = sd_ellipsoid(ax, y, z, 13.4, -0.8, 84.8, 3.6, 3.8, 4.4)
    d_delt_ant = sd_ellipsoid(ax, y, z, 12.2, 1.2, 84.4, 2.9, 3.0, 3.5)
    d_delt_post = sd_ellipsoid(ax, y, z, 12.2, -2.6, 84.6, 2.9, 3.0, 3.4)
    d_delt = smin(smin(d_delt_lat, d_delt_ant, k=2.0), d_delt_post, k=2.0)

    # Muscular upper arm (biceps + horseshoe triceps)
    d_uarm_core = sd_tapered_capsule(ax, y, z, 13.1, -0.8, 85.0, 16.3, -1.2, 69.5, 3.4, 2.9)
    d_bicep = sd_ellipsoid(ax, y, z, 14.8, 0.5, 77.0, 2.55, 2.95, 4.9)
    d_tricep = sd_ellipsoid(ax, y, z, 15.0, -2.4, 78.0, 2.65, 2.95, 4.9)
    d_uarm = smin(d_uarm_core, smin(d_bicep, d_tricep, k=1.8), k=1.8)
    d_uarm = smin(d_uarm, d_delt, k=2.2)

    # Full athletic forearm tapering cleanly to wrist
    d_farm_core = sd_tapered_capsule(ax, y, z, 16.4, -1.2, 69.5, 17.2, 2.2, 55.2, 3.05, 2.15)
    d_brachio = sd_ellipsoid(ax, y, z, 17.0, 0.5, 65.5, 2.65, 3.1, 4.4)
    d_elbow_tip = sd_sphere(ax, y, z, 16.6, -2.2, 69.3, 2.0)
    d_farm = smin(smin(d_farm_core, d_brachio, k=1.8), d_elbow_tip, k=1.3)

    # Sculpted bare hands: palm facing gently inward, thumb forward-inward, 4 curled fingers
    d_palm = sd_elliptic_capsule(
        ax, y, z,
        17.3, 2.3, 55.0,
        17.7, 2.9, 50.2,
        1.75, 2.65, 1.65, 2.85,
    )
    d_thenar = sd_ellipsoid(ax, y, z, 16.4, 4.2, 52.3, 1.45, 1.65, 1.95)
    d_thumb_1 = sd_tapered_capsule(ax, y, z, 16.2, 4.6, 52.2, 15.5, 5.5, 49.6, 1.08, 0.92)
    d_thumb_2 = sd_tapered_capsule(ax, y, z, 15.5, 5.5, 49.6, 15.2, 5.3, 47.6, 0.92, 0.74)

    finger_specs = [
        # (y_knuckle, len_prox, len_dist, r_base, curl_in)
        ( 4.4, 2.8, 2.2, 0.80, 1.4),  # Index
        ( 3.0, 3.2, 2.4, 0.82, 1.6),  # Middle
        ( 1.6, 2.9, 2.2, 0.78, 1.6),  # Ring
        ( 0.3, 2.3, 1.8, 0.70, 1.5),  # Pinky
    ]
    d_fingers = np.full_like(x, 1e3)
    for yk, lp, ld, rb, curl in finger_specs:
        x0, y0, z0 = 17.7, yk, 50.2
        x1, y1, z1 = 17.5 - 0.38 * curl, yk + 0.15, 50.2 - lp
        x2, y2, z2 = 16.9 - 0.90 * curl, yk + 0.05, 50.2 - lp - ld
        fp = sd_tapered_capsule(ax, y, z, x0, y0, z0, x1, y1, z1, rb, rb * 0.88)
        fd = sd_tapered_capsule(ax, y, z, x1, y1, z1, x2, y2, z2, rb * 0.86, rb * 0.72)
        d_fingers = np.minimum(d_fingers, smin(fp, fd, k=0.4))

    d_hand = smin(d_palm, d_thenar, k=1.2)
    d_hand = smin(d_hand, smin(d_thumb_1, d_thumb_2, k=0.45), k=0.8)
    d_hand = smin(d_hand, d_fingers, k=0.6)

    d_arm = smin(smin(d_uarm, d_farm, k=1.8), d_hand, k=1.1)

    # =========================================================================
    # 6. ATHLETIC LEGS & ARCHED FEET (~18% fuller quads/calves/ankles!)
    # =========================================================================
    # Thigh: hip (5.9, -0.2, 56.0) -> knee (6.5, 0.6, 31.5)
    d_thigh_core = sd_tapered_capsule(ax, y, z, 5.8, -0.2, 56.5, 6.5, 0.5, 31.5, 5.45, 3.95)
    d_rectus = sd_ellipsoid(ax, y, z, 6.1, 2.5, 44.2, 3.4, 3.6, 9.5)
    d_vast_lat = sd_ellipsoid(ax, y, z, 8.7, 0.2, 44.8, 3.1, 3.8, 9.2)
    d_vast_med = sd_ellipsoid(ax, y, z, 4.4, 1.8, 37.0, 2.5, 2.8, 4.8)
    d_hamstring = sd_ellipsoid(ax, y, z, 6.1, -2.8, 44.2, 3.8, 3.4, 9.2)
    d_thigh = smin(d_thigh_core, smin(d_rectus, d_vast_lat, k=2.5), k=2.2)
    d_thigh = smin(d_thigh, smin(d_vast_med, d_hamstring, k=2.2), k=2.0)

    # Sculpted knees
    d_patella = sd_ellipsoid(ax, y, z, 6.5, 3.0, 32.0, 2.1, 1.8, 2.4)
    d_knee_back = sd_ellipsoid(ax, y, z, 6.5, -3.6, 31.2, 1.6, 1.3, 2.0)

    # Muscular calves & sturdy ankles: knee (6.5, 0.5, 31.5) -> ankle (6.8, -0.6, 5.5)
    d_shin_core = sd_tapered_capsule(ax, y, z, 6.5, 0.4, 31.2, 6.8, -0.6, 5.5, 3.65, 2.4)
    d_calf_med = sd_ellipsoid(ax, y, z, 5.4, -2.9, 21.8, 2.75, 3.25, 6.2)
    d_calf_lat = sd_ellipsoid(ax, y, z, 7.9, -2.7, 23.0, 2.75, 3.25, 5.9)
    d_achilles = sd_tapered_capsule(ax, y, z, 6.7, -2.4, 17.5, 6.8, -2.3, 4.5, 1.85, 1.35)
    d_tibia = sd_tapered_capsule(ax, y, z, 6.4, 1.9, 28.5, 6.7, 0.6, 7.5, 1.85, 1.35)
    d_mal_in = sd_sphere(ax, y, z, 5.0, -0.4, 6.3, 1.25)
    d_mal_out = sd_sphere(ax, y, z, 8.6, -0.9, 5.4, 1.2)

    d_shin = smin(d_shin_core, smin(d_calf_med, d_calf_lat, k=2.0), k=1.8)
    d_shin = smin(d_shin, d_achilles, k=1.6)
    d_shin = smin(d_shin, d_tibia, k=1.5)
    d_shin = smin(d_shin, smin(d_mal_in, d_mal_out, k=0.7), k=1.0)

    # Sculpted grounded feet angled ~11 degrees outward
    ang = math.radians(-11.0)
    fx, fy = rot_pt_z(ax, y, 6.8, -0.6, ang)
    d_heel = sd_ellipsoid(fx, fy, z, 6.8, -1.9, 2.2, 2.4, 2.55, 2.25)
    d_midfoot = sd_tapered_capsule(fx, fy, z, 6.9, -0.8, 2.6, 6.8, 5.4, 1.75, 2.6, 2.85)
    d_instep = sd_tapered_capsule(fx, fy, z, 6.8, 0.3, 4.6, 6.8, 5.0, 2.3, 2.3, 1.95)
    d_forefoot = sd_ellipsoid(fx, fy, z, 6.8, 6.0, 1.55, 3.05, 2.9, 1.55)
    d_arch_cut = sd_ellipsoid(fx, fy, z, 4.7, 2.2, 0.2, 1.9, 2.7, 1.15)

    toe_specs = [
        (4.75, 10.0, 0.96),
        (6.10,  9.9, 0.72),
        (7.20,  9.3, 0.66),
        (8.20,  8.6, 0.60),
        (9.05,  7.7, 0.54),
    ]
    d_toes = np.full_like(x, 1e3)
    for tx, ty, tr in toe_specs:
        dt = sd_tapered_capsule(fx, fy, z, tx, 6.8, tr * 1.05, tx, ty, tr * 0.92, tr * 1.05, tr * 0.85)
        d_toes = np.minimum(d_toes, dt)

    d_foot = smin(d_heel, d_midfoot, k=1.4)
    d_foot = smin(d_foot, d_instep, k=1.4)
    d_foot = smin(d_foot, d_forefoot, k=1.3)
    d_foot = smax(d_foot, -d_arch_cut, k=0.55)
    d_foot = smin(d_foot, d_toes, k=0.5)
    d_foot = np.maximum(d_foot, -z + 0.05)

    d_leg = smin(d_thigh, d_patella, k=1.4)
    d_leg = smax(d_leg, -d_knee_back, k=0.8)
    d_leg = smin(d_leg, d_shin, k=2.0)
    d_leg = smin(d_leg, d_foot, k=1.4)

    # =========================================================================
    # 7. FULL SKIN BODY UNION (separate pelvis+legs SDF so underwear NEVER hits hands!)
    # =========================================================================
    d_core_legs = smin(d_torso, d_leg, k=2.4)
    d_body = smin(d_core_legs, d_neck, k=2.2)
    d_body = smin(d_body, d_head_full, k=1.6)
    d_body = smin(d_body, d_arm, k=2.0)
    d_body = np.maximum(d_body, -z + 0.05)

    # =========================================================================
    # 8. TAILORED FITTED LINEN UNDERWEAR SHORTS (smooth woven cloth drape!)
    # =========================================================================
    if underwear:
        waist_top = 62.0 - 0.45 * np.clip(y / 6.5, 0.0, 1.0)
        hem_bot = 48.8
        # Build from smooth pelvic wrap + smooth upper-thigh sleeves so fabric
        # drapes cleanly over the hips without inheriting abdominal crease lumps!
        d_hip_wrap = sd_elliptic_capsule(
            x, y, z,
            0.0, -0.35, 53.5,
            0.0,  0.05, 62.2,
            10.7, 7.1, 10.1, 6.9,
        )
        d_leg_sleeve = sd_tapered_capsule(ax, y, z, 5.85, -0.2, 57.2, 6.1, 0.1, 48.0, 5.95, 5.65)
        d_short_smooth = smin(d_hip_wrap, d_leg_sleeve, k=2.2)
        # Ensure shorts always clear the underlying glutes/pelvis cleanly
        d_short_core = np.minimum(d_short_smooth, d_core_legs - 0.55)
        band_mask = (z >= waist_top - 1.9) & (z <= waist_top)
        thick = np.where(band_mask, 0.30, 0.0)
        d_underwear = d_short_core - thick
        d_underwear = np.maximum(d_underwear, hem_bot - z)
        d_underwear = np.maximum(d_underwear, z - waist_top)
        d_underwear = np.maximum(d_underwear, ax - 13.0)
    else:
        d_underwear = np.full_like(x, 10.0)

    # =========================================================================
    # 9. VOXEL CLASSIFICATION (Materials, Body Parts & Subtle Natural Coloring)
    # =========================================================================
    skin_occ = d_body <= 0.0
    hair_occ = (d_hair <= 0.0) & (~((z < 105.2) & (y > 4.6)))
    uw_occ = (d_underwear <= 0.0) & (~hair_occ)

    occ = skin_occ | hair_occ | uw_occ
    mats = np.zeros(occ.shape, dtype=np.uint8)
    parts = np.zeros(occ.shape, dtype=np.uint8)
    colors = np.zeros(occ.shape + (3,), dtype=np.float32)

    ix = np.round(X).astype(np.int64)
    iy = np.round(Y).astype(np.int64)
    iz = np.round(Z).astype(np.int64)
    rnd = hash3(ix, iy, iz)

    # --- SKIN base (cohesive warm skin with ultra-subtle micro-variation) ---
    mats[skin_occ] = MAT_SKIN
    jitter = (rnd - 0.5) * 0.042
    colors[skin_occ] = COL_SKIN_BASE[None, :] * (1.0 + jitter[skin_occ, None])

    # Gentle subsurface warmth at cheeks, ears, knees, elbows
    blush_cheek = np.exp(-(((ax - 3.3) / 2.2) ** 2 + ((y - 5.3) / 2.2) ** 2 + ((z - 101.2) / 1.8) ** 2))
    blush_ear = np.exp(-(((ax - 6.1) / 1.5) ** 2 + ((y - 0.1) / 2.0) ** 2 + ((z - 102.2) / 2.4) ** 2))
    blush_knee = np.exp(-(((ax - 6.5) / 2.4) ** 2 + ((y - 3.0) / 2.2) ** 2 + ((z - 32.0) / 2.6) ** 2))
    blush_elbow = np.exp(-(((ax - 16.6) / 2.2) ** 2 + ((y + 2.0) / 2.2) ** 2 + ((z - 69.3) / 2.6) ** 2))
    blush_w = np.clip(0.24 * blush_cheek + 0.24 * blush_ear + 0.14 * blush_knee + 0.12 * blush_elbow, 0.0, 0.30)
    colors[skin_occ] = (
        colors[skin_occ] * (1.0 - blush_w[skin_occ, None])
        + COL_SKIN_BLUSH[None, :] * blush_w[skin_occ, None]
    )

    # Subtle 1-voxel pectoral areolae
    nipple_mask = skin_occ & (np.abs(ax - 5.0) <= 0.48) & (y > 6.6) & (np.abs(z - 79.6) <= 0.48)
    colors[nipple_mask] = COL_SKIN_NIPPLE

    # Subtle realistic lips (1-voxel thin, natural warm tone)
    lip_u_mask = skin_occ & (ax <= 1.55) & (y > 6.0) & (z >= 98.55) & (z <= 99.10)
    lip_l_mask = skin_occ & (ax <= 1.30) & (y > 5.95) & (z >= 97.85) & (z < 98.55)
    colors[lip_u_mask] = COL_SKIN_LIP_U
    colors[lip_l_mask] = COL_SKIN_LIP_L

    # Crisp realistic deep-set eyes (NO black bar colliding with eyebrows!)
    eye_region = skin_occ & (ax >= 1.3) & (ax <= 3.7) & (y > 4.9) & (z >= 102.5) & (z <= 103.55)
    iris_mask = eye_region & (np.abs(ax - 2.35) <= 0.62) & (np.abs(z - 103.0) <= 0.52)
    sclera_mask = eye_region & (~iris_mask) & (ax >= 1.35) & (ax <= 3.55) & (np.abs(z - 103.0) <= 0.48)
    colors[sclera_mask] = COL_EYE_SCLERA
    colors[iris_mask] = COL_EYE_IRIS
    mats[iris_mask | sclera_mask] = MAT_EYE

    # Clean separated masculine eyebrows spanning full brow arch (3 vox wide each)
    brow_z = 104.85 + 0.12 * np.sin((ax - 1.2) * 0.85) - 0.10 * np.maximum(ax - 3.2, 0.0)
    brow_mask = skin_occ & (ax >= 1.2) & (ax <= 4.1) & (y > 4.6) & (np.abs(z - brow_z) <= 0.52)
    colors[brow_mask] = COL_BROW
    mats[brow_mask] = MAT_HAIR

    # Subtle big-toe nails
    toenail_mask = skin_occ & (z >= 1.2) & (z <= 2.3) & (fy > 9.0) & (fx < 5.5)
    colors[toenail_mask] = COL_SKIN_NAIL

    # --- HAIR (rich layered chestnut tones following swept lock flow) ---
    mats[hair_occ] = MAT_HAIR
    strand = np.sin(x * 1.35 - y * 0.9 + z * 0.55) * 0.5 + 0.5
    crown_h = np.clip((z - 102.0) / 10.5, 0.0, 1.0)
    h_val = 0.50 * crown_h + 0.35 * strand + 0.15 * rnd
    h_col = np.where(
        h_val[..., None] > 0.72,
        COL_HAIR_HIGH,
        np.where(
            h_val[..., None] > 0.45,
            COL_HAIR_MID,
            np.where(h_val[..., None] > 0.22, COL_HAIR_BASE, COL_HAIR_ROOT),
        ),
    )
    colors[hair_occ] = h_col[hair_occ]

    # --- UNDERWEAR (tailored neutral woven linen + darker waistband) ---
    if underwear:
        mats[uw_occ] = MAT_LINEN
        waist_top = 62.0 - 0.65 * np.clip(y / 6.5, 0.0, 1.0)
        is_band = uw_occ & (z >= waist_top - 1.9)
        is_seam = uw_occ & (~is_band) & (
            (np.abs(z - 49.0) <= 0.7)
            | ((np.abs(x) <= 0.55) & (y > 4.0) & (z >= 54.0))
        )
        weave = ((ix + iz) & 1) * 0.032 + (rnd - 0.5) * 0.025
        colors[uw_occ] = COL_LINEN_BASE[None, :] * (1.0 + weave[uw_occ, None])
        colors[is_seam] = COL_LINEN_SHADE
        colors[is_band] = COL_BAND_BASE[None, :] * (1.0 + (rnd[is_band, None] - 0.5) * 0.05)
        band_top_edge = is_band & (z >= waist_top - 0.75)
        colors[band_top_edge] = COL_BAND_DARK

    # --- BODY PART IDs (for rig joints & modular equipment slots) ---
    parts[occ & (z >= 95.5)] = 1  # head
    parts[hair_occ] = 2           # hair
    parts[occ & (z >= 89.2) & (z < 95.5) & (ax < 5.5)] = 3   # neck
    parts[occ & (z >= 62.0) & (z < 89.5) & (ax < 11.2)] = 4  # torso
    parts[occ & (z >= 54.0) & (z < 62.0) & (ax < 11.5)] = 5  # pelvis
    # Arms (strictly outside torso/pelvis)
    is_arm = occ & (ax >= 11.0) & (z >= 44.0) & (z < 90.0) & (~uw_occ)
    parts[is_arm & (z >= 69.5) & (x < 0)] = 6   # upper_arm_l
    parts[is_arm & (z >= 69.5) & (x >= 0)] = 7  # upper_arm_r
    parts[is_arm & (z >= 55.2) & (z < 69.5) & (x < 0)] = 8   # forearm_l
    parts[is_arm & (z >= 55.2) & (z < 69.5) & (x >= 0)] = 9  # forearm_r
    parts[is_arm & (z < 55.2) & (x < 0)] = 10   # hand_l
    parts[is_arm & (z < 55.2) & (x >= 0)] = 11  # hand_r
    # Legs & feet
    is_leg = occ & (z < 54.5) & (ax < 12.5) & (~uw_occ)
    parts[is_leg & (z >= 31.5) & (x < 0)] = 12  # thigh_l
    parts[is_leg & (z >= 31.5) & (x >= 0)] = 13  # thigh_r
    parts[is_leg & (z >= 5.5) & (z < 31.5) & (x < 0)] = 14   # shin_l
    parts[is_leg & (z >= 5.5) & (z < 31.5) & (x >= 0)] = 15  # shin_r
    parts[is_leg & (z < 5.5) & (x < 0)] = 16    # foot_l
    parts[is_leg & (z < 5.5) & (x >= 0)] = 17   # foot_r
    if underwear:
        parts[uw_occ] = 18

    # =========================================================================
    # 10. GENTLE 3D VOXEL AMBIENT OCCLUSION (26-neighbor cavity shading)
    # =========================================================================
    pad = np.pad(occ.astype(np.float32), 1, mode="constant", constant_values=0.0)
    nbrs = np.zeros_like(pad[1:-1, 1:-1, 1:-1])
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if dx == 0 and dy == 0 and dz == 0:
                    continue
                nbrs += pad[1 + dx:pad.shape[0] - 1 + dx,
                            1 + dy:pad.shape[1] - 1 + dy,
                            1 + dz:pad.shape[2] - 1 + dz]
    ao_factor = 1.0 - 0.13 * np.clip((nbrs - 10.0) / 14.0, 0.0, 1.0)
    colors[occ] *= ao_factor[occ, None]

    zs_occ = np.where(occ.any(axis=(0, 1)))[0]
    height_v = int(zs_occ[-1] - zs_occ[0] + 1) if len(zs_occ) else 0
    total_v = int(occ.sum())
    surface_v = int((occ & (nbrs < 26)).sum())

    return {
        "occ": occ,
        "colors": colors,
        "mats": mats,
        "parts": parts,
        "origin": (gx0, gy0, gz0),
        "scale": scale,
        "height_v": height_v,
        "count": total_v,
        "surface_count": surface_v,
    }


def calibrate_hero(target_voxels=20000, underwear=True):
    """Find exact uniform 1:1:1 grid scale so active solid voxels ~= target_voxels."""
    probe = build_hero_voxels(scale=1.0, underwear=underwear)
    ratio = (target_voxels / max(probe["count"], 1)) ** (1.0 / 3.0)
    best = build_hero_voxels(scale=ratio, underwear=underwear)
    if abs(best["count"] - target_voxels) / target_voxels > 0.025:
        ratio2 = ratio * ((target_voxels / max(best["count"], 1)) ** (1.0 / 3.0))
        best = build_hero_voxels(scale=ratio2, underwear=underwear)
    return best


# -----------------------------------------------------------------------------
# Fast Culled-Face Cubic Voxel Mesh Builder (strict 1:1:1 cubes in Blender)
# -----------------------------------------------------------------------------

_FACE_DEFS = [
    (( 1,  0,  0), (( 0.5, -0.5, -0.5), ( 0.5,  0.5, -0.5), ( 0.5,  0.5,  0.5), ( 0.5, -0.5,  0.5))),
    ((-1,  0,  0), ((-0.5, -0.5, -0.5), (-0.5, -0.5,  0.5), (-0.5,  0.5,  0.5), (-0.5,  0.5, -0.5))),
    (( 0,  1,  0), ((-0.5,  0.5, -0.5), (-0.5,  0.5,  0.5), ( 0.5,  0.5,  0.5), ( 0.5,  0.5, -0.5))),
    (( 0, -1,  0), ((-0.5, -0.5, -0.5), ( 0.5, -0.5, -0.5), ( 0.5, -0.5,  0.5), (-0.5, -0.5,  0.5))),
    (( 0,  0,  1), ((-0.5, -0.5,  0.5), ( 0.5, -0.5,  0.5), ( 0.5,  0.5,  0.5), (-0.5,  0.5,  0.5))),
    (( 0,  0, -1), ((-0.5, -0.5, -0.5), (-0.5,  0.5, -0.5), ( 0.5,  0.5, -0.5), ( 0.5, -0.5, -0.5))),
]


def build_blender_mesh(hero, target_world_height=1.65):
    """Creates per-material crisp 1:1:1 cubic voxel meshes in Blender."""
    import bpy

    occ = hero["occ"]
    colors = hero["colors"]
    mats = hero["mats"]
    gx0, gy0, gz0 = hero["origin"]
    vox_size = target_world_height / max(hero["height_v"], 1)

    pad = np.pad(occ, 1, mode="constant", constant_values=False)
    nx, ny, nz = occ.shape

    mat_defs = {
        MAT_SKIN:  ("HeroV2_Skin",  0.64, 0.00, 0.08),
        MAT_HAIR:  ("HeroV2_Hair",  0.56, 0.00, 0.00),
        MAT_EYE:   ("HeroV2_Eye",   0.18, 0.00, 0.00),
        MAT_LINEN: ("HeroV2_Linen", 0.90, 0.00, 0.00),
    }

    root = bpy.data.objects.new("HeroV2_Root", None)
    bpy.context.scene.collection.objects.link(root)

    objs = []
    total_faces = 0

    for mat_id, (mname, rough, metal, sss) in mat_defs.items():
        mat_mask = occ & (mats == mat_id)
        if not mat_mask.any():
            continue

        verts_list = []
        cols_list = []
        n_quads = 0

        for (dx, dy, dz), corners in _FACE_DEFS:
            nbr = pad[1 + dx:nx + 1 + dx, 1 + dy:ny + 1 + dy, 1 + dz:nz + 1 + dz]
            vis = mat_mask & (~nbr)
            if not vis.any():
                continue
            ii, jj, kk = np.where(vis)
            m = len(ii)
            cx = (ii.astype(np.float32) + gx0) * vox_size
            cy = (jj.astype(np.float32) + gy0) * vox_size
            cz = (kk.astype(np.float32) + gz0 + 0.5) * vox_size
            centers = np.stack([cx, cy, cz], axis=1)

            c_arr = np.array(corners, dtype=np.float32) * vox_size
            quad_v = (centers[:, None, :] + c_arr[None, :, :]).reshape(-1, 3)
            verts_list.append(quad_v)

            rgb = colors[ii, jj, kk]
            rgba = np.concatenate([rgb, np.ones((m, 1), dtype=np.float32)], axis=1)
            quad_c = np.repeat(rgba[:, None, :], 4, axis=1).reshape(-1, 4)
            cols_list.append(quad_c)
            n_quads += m

        if n_quads == 0:
            continue

        all_verts = np.concatenate(verts_list, axis=0)
        all_cols = np.concatenate(cols_list, axis=0)
        total_faces += n_quads

        mesh = bpy.data.meshes.new(mname + "_Mesh")
        mesh.vertices.add(len(all_verts))
        mesh.vertices.foreach_set("co", all_verts.ravel())

        mesh.loops.add(n_quads * 4)
        mesh.loops.foreach_set("vertex_index", np.arange(n_quads * 4, dtype=np.int32))

        mesh.polygons.add(n_quads)
        mesh.polygons.foreach_set("loop_start", np.arange(0, n_quads * 4, 4, dtype=np.int32))
        mesh.polygons.foreach_set("loop_total", np.full(n_quads, 4, dtype=np.int32))
        mesh.update()

        col_attr = mesh.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
        col_attr.data.foreach_set("color", all_cols.ravel())

        mat = bpy.data.materials.new(mname)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        attr_n = nt.nodes.new("ShaderNodeAttribute")
        attr_n.attribute_name = "Col"
        nt.links.new(attr_n.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if sss > 0.0 and "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = sss
            if "Subsurface Scale" in bsdf.inputs:
                bsdf.inputs["Subsurface Scale"].default_value = 0.008
        nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
        mesh.materials.append(mat)

        obj = bpy.data.objects.new(mname, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = root
        objs.append(obj)

    return root, objs, vox_size, total_faces


# -----------------------------------------------------------------------------
# Studio & IdleRealm Game-Scale Rendering
# -----------------------------------------------------------------------------

def setup_studio_scene(samples=32):
    import bpy
    import mathutils
    sys.path.append(os.path.dirname(__file__))
    import common as C

    scene = C.reset()
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.15

    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.55, 0.61, 0.72, 1.0)
    bg.inputs["Strength"].default_value = 0.52

    # Clean matte studio backdrop floor positioned cleanly BELOW the plinth (no Z-fighting!)
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, -0.075))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    fmat = bpy.data.materials.new("StudioFloorMat")
    fmat.use_nodes = True
    bsdf = fmat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.14, 0.155, 0.185, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.94
    floor.data.materials.append(fmat)

    # Crisp 2-tier stone turntable pedestal resting flush at z = 0.0 (feet stand on top!)
    pmat_top = bpy.data.materials.new("PlinthTopMat")
    pmat_top.use_nodes = True
    pmat_top.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.34, 0.35, 0.38, 1.0)
    pmat_top.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85

    pmat_base = bpy.data.materials.new("PlinthBaseMat")
    pmat_base.use_nodes = True
    pmat_base.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.22, 0.23, 0.26, 1.0)
    pmat_base.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -0.018))
    p_top = bpy.context.active_object
    p_top.scale = (0.68, 0.68, 0.036)
    p_top.data.materials.append(pmat_top)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -0.056))
    p_base = bpy.context.active_object
    p_base.scale = (0.78, 0.78, 0.040)
    p_base.data.materials.append(pmat_base)

    # IdleRealm-consistent 3-point lighting: warm upper-left key, cool sky fill, warm rim
    def add_sun(name, energy, color, angle_deg, direction):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy = energy
        ld.color = color
        ld.angle = math.radians(angle_deg)
        lo = bpy.data.objects.new(name, ld)
        v = mathutils.Vector(direction).normalized()
        lo.rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)
        return lo

    add_sun("KeySun", 3.5, (1.0, 0.94, 0.86), 8.0, (0.55, -0.60, -0.82))
    add_sun("FillSun", 0.68, (0.72, 0.82, 1.0), 28.0, (-0.70, -0.30, -0.55))
    add_sun("RimSun", 1.15, (0.96, 0.90, 0.84), 14.0, (-0.35, 0.82, -0.45))

    return scene


def render_camera_view(scene, out_path, cam_loc, target_loc, res=(640, 860), ortho_scale=None, lens=65.0):
    import bpy
    import mathutils

    cam_data = bpy.data.cameras.new("RenderCam")
    if ortho_scale is not None:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho_scale
    else:
        cam_data.type = "PERSP"
        cam_data.lens = lens
    cam_data.clip_start = 0.1
    cam_data.clip_end = 100.0

    cam_obj = bpy.data.objects.new("RenderCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = mathutils.Vector(cam_loc)
    direction = mathutils.Vector(target_loc) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    scene.camera = cam_obj
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)

    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data, do_unlink=True)


def render_ingame_8dirs(out_dir, hero, target_world_height=1.65, samples=24):
    """Render all 8 IdleRealm A 2.0 isometric directions (W, NW, N, NE, E, SE, S, SW)
    at exact game scale (~132px tall in 256x256) and pack them into an 8-dir strip."""
    import bpy
    sys.path.append(os.path.dirname(__file__))
    import common as C
    import render_characters as R

    scene = C.reset()
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    # ART_SCALE=2.0 in data/art.json sets PX_PER_UNIT = 90.51 px/unit
    F = 256
    cam = C.camera(F, F, base_from_bottom=44, ss=1)
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(16.0)

    root, _, _, _ = build_blender_mesh(hero, target_world_height=target_world_height)
    yaws = R.row_yaws(cam)

    # Render all 8 rows (w, nw, n, ne, e, se, s, sw) cropped cleanly to 128x180
    frames = []
    for row in range(8):
        root.rotation_euler = (0.0, 0.0, yaws[row])
        tmp = os.path.join(out_dir, f"_dir_{row}.png")
        scene.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        px = C.load_rgba(tmp)
        if row == 5:
            C.save_rgba(px, os.path.join(out_dir, "ingame_iso_se_256.png"))
        # Crop centered 116x176 around character
        frames.append(px[54:230, 70:186])
        os.remove(tmp)

    # Pack into 8-direction strip on subtle dark neutral slate backdrop so silhouette pops
    pad = 8
    fh, fw = frames[0].shape[:2]
    strip = np.zeros((fh + pad * 2, 8 * fw + pad * 9, 4), dtype=np.float32)
    bg = np.array([0.14, 0.16, 0.19], dtype=np.float32)
    strip[..., :3] = bg
    strip[..., 3] = 1.0
    for i, fr in enumerate(frames):
        x0 = pad + i * (fw + pad)
        a = fr[..., 3:4]
        strip[pad:pad + fh, x0:x0 + fw, :3] = fr[..., :3] * a + bg * (1.0 - a)
    out_strip = os.path.join(out_dir, "ingame_8dir_strip.png")
    C.save_rgba(strip, out_strip)
    print(f"saved {out_strip}", flush=True)


def make_showcase_board_numpy(out_dir):
    """Assemble a clean 5-panel horizontal showcase board using pure NumPy + common.py."""
    sys.path.append(os.path.dirname(__file__))
    import common as C

    files = ["iso_front.png", "front.png", "side.png", "iso_back.png", "closeup_face.png"]
    imgs = []
    for fn in files:
        p = os.path.join(out_dir, fn)
        if os.path.exists(p):
            imgs.append(C.load_rgba(p))
    if not imgs:
        return

    h = imgs[0].shape[0]
    pad = 14
    total_w = sum(im.shape[1] for im in imgs) + pad * (len(imgs) + 1)
    total_h = h + pad * 2
    board = np.zeros((total_h, total_w, 4), dtype=np.float32)
    board[..., :3] = np.array([0.08, 0.09, 0.11], dtype=np.float32)
    board[..., 3] = 1.0

    x_cur = pad
    for im in imgs:
        ih, iw = im.shape[:2]
        board[pad:pad + ih, x_cur:x_cur + iw] = im
        x_cur += iw + pad

    board_path = os.path.join(out_dir, "hero_v2_showcase.png")
    C.save_rgba(board, board_path)
    print(f"saved {board_path}", flush=True)


# -----------------------------------------------------------------------------
# Main CLI Entry Point
# -----------------------------------------------------------------------------

def main():
    t0 = time.time()
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_dir = argv[0] if argv else "A:/IdleRealm/build/mockups/hero_v2"
    samples = 32
    underwear = True
    target_voxels = 20000
    for a in argv[1:]:
        if a.startswith("--samples="):
            samples = int(a.split("=")[1])
        elif a.startswith("--underwear="):
            underwear = bool(int(a.split("=")[1]))
        elif a.startswith("--voxels="):
            target_voxels = int(a.split("=")[1])

    os.makedirs(out_dir, exist_ok=True)
    hero = calibrate_hero(target_voxels=target_voxels, underwear=underwear)

    part_counts = {}
    for pid, pname in PART_NAMES.items():
        if pid == 0:
            continue
        c = int((hero["parts"] == pid).sum())
        if c > 0:
            part_counts[pname] = c

    print(
        f"HeroV2 generated in {time.time() - t0:.2f}s: "
        f"{hero['count']} solid voxels ({hero['surface_count']} surface), "
        f"height={hero['height_v']} vox, scale={hero['scale']:.4f}",
        flush=True,
    )
    print("Parts:", json.dumps(part_counts), flush=True)

    scene = setup_studio_scene(samples=samples)
    root, objs, vox_size, n_faces = build_blender_mesh(hero, target_world_height=1.65)
    print(f"Blender mesh: {n_faces} exposed faces, vox_size={vox_size:.5f}u", flush=True)

    meta = {
        "count": hero["count"],
        "surface_count": hero["surface_count"],
        "height_v": hero["height_v"],
        "scale": float(hero["scale"]),
        "vox_size_world": float(vox_size),
        "target_world_height": 1.65,
        "exposed_faces": n_faces,
        "part_counts": part_counts,
        "equipment_slots": ["headpiece", "torso", "pants", "gloves", "boots", "jewelry"],
        "landmarks_world": {
            k: (
                [round(c * hero["scale"] * vox_size, 4) for c in v]
                if isinstance(v, tuple)
                else round(v * hero["scale"] * vox_size, 4)
            )
            for k, v in LANDMARKS.items()
        },
    }
    with open(os.path.join(out_dir, "hero_v2_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)

    # 1. Isometric Front-3/4
    r_iso = 5.5
    el = math.radians(26.0)
    az_front = math.radians(38.0)
    render_camera_view(
        scene,
        os.path.join(out_dir, "iso_front.png"),
        (r_iso * math.cos(el) * math.sin(az_front), r_iso * math.cos(el) * math.cos(az_front), 0.80 + r_iso * math.sin(el)),
        (0.0, 0.0, 0.80),
        res=(600, 880),
        ortho_scale=1.96,
    )

    # 2. Front Orthographic Anatomy
    render_camera_view(
        scene,
        os.path.join(out_dir, "front.png"),
        (0.0, 5.5, 0.82),
        (0.0, 0.0, 0.82),
        res=(540, 880),
        ortho_scale=1.94,
    )

    # 3. Side Profile (S-curve, chest, calves, feet)
    render_camera_view(
        scene,
        os.path.join(out_dir, "side.png"),
        (5.5, 0.0, 0.82),
        (0.0, 0.0, 0.82),
        res=(480, 880),
        ortho_scale=1.94,
    )

    # 4. Isometric Back-3/4
    az_back = math.radians(145.0)
    render_camera_view(
        scene,
        os.path.join(out_dir, "iso_back.png"),
        (r_iso * math.cos(el) * math.sin(az_back), r_iso * math.cos(el) * math.cos(az_back), 0.80 + r_iso * math.sin(el)),
        (0.0, 0.0, 0.80),
        res=(600, 880),
        ortho_scale=1.96,
    )

    # 5. Face & Upper Torso Close-up
    render_camera_view(
        scene,
        os.path.join(out_dir, "closeup_face.png"),
        (0.62, 1.48, 1.54),
        (0.0, 0.02, 1.32),
        res=(600, 880),
        ortho_scale=None,
        lens=85.0,
    )

    # 6. Exact IdleRealm A 2.0 Game-Scale 8-Direction Strip (W, NW, N, NE, E, SE, S, SW)
    render_ingame_8dirs(out_dir, hero, target_world_height=1.65, samples=24)

    # Assemble 5-panel studio showcase board
    make_showcase_board_numpy(out_dir)
    print(f"All renders complete in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
