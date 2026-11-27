"""IdleRealm Hero V3 — Ultra-Detailed Realistic Voxel Male Base (Figure A Fidelity).

Built on a strict 1:1:1 cubic voxel grid at ~190 voxels tall (~26,000-30,000
exposed surface voxels, matching the exact sculptural voxel density and visual
detail of reference_art/characters/hero_progression_reference.jpg Figure A).

Key upgrades over V2:
- ~1.75x linear resolution (~3x surface voxel detail, ~5x volume precision):
  head is ~26 voxels tall (realistic shadowed deep-set eyes, eyelids, straight
  nose with nostrils, sculpted lips & jawline, realistic ears, dense tousled
  chestnut-brown hair with fine swept strands); hands have crisp separated
  thumbs and 4 curled fingers; feet have 5 articulated toes.
- Authentic Figure A anatomy & relaxed heroic contrapposto stance: subtle head
  turn, broad sculpted deltoids, crisp pectorals, realistic 6-pack abs &
  serratus/obliques, muscular quads/knees/calves, and tailored khaki-linen
  shorts with natural 3D sculpted cloth folds, fly placket, and dark waistband.
- Multi-scale 3D voxel ambient occlusion (tight 3x3x3 crevice + soft 5x5x5
  anatomical pocket AO) combined with warm-key Cycles GI for crisp voxel depth.
- Full modular body-part & equipment-slot tagging + world-space landmarks ready
  to layer headpiece, torso, pants, gloves, boots, and jewelry (progressions B-E).

Usage:
    blender -b --python tools/blender/hero_v3_detailed.py -- <out_dir> [--samples=36] [--underwear=1]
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


# Figure A warm athletic skin palette — rich warm bronze-peach tone; strong
# directional Cycles key + multi-scale AO sculpt every muscle cleanly.
COL_SKIN_BASE   = hex_to_lin("#d7966e")
COL_SKIN_WARM   = hex_to_lin("#cc8760")
COL_SKIN_BLUSH  = hex_to_lin("#c87f62")
COL_SKIN_LIP_U  = hex_to_lin("#b4725a")
COL_SKIN_LIP_L  = hex_to_lin("#c48268")
COL_SKIN_NIPPLE = hex_to_lin("#ba795e")
COL_SKIN_NAIL   = hex_to_lin("#e2b494")

# Realistic deep-set human eyes (subtle warm dark-brown iris in orbital shadow)
COL_EYE_SOCKET  = hex_to_lin("#9f6647")
COL_EYE_SCLERA  = hex_to_lin("#cfc3b4")
COL_EYE_IRIS    = hex_to_lin("#321d12")
COL_BROW        = hex_to_lin("#3a2011")

# Dense cohesive dark chestnut-brown hair (Figure A palette, subtle natural depth)
COL_HAIR_DEEP   = hex_to_lin("#221208")
COL_HAIR_ROOT   = hex_to_lin("#311a0c")
COL_HAIR_BASE   = hex_to_lin("#422412")
COL_HAIR_MID    = hex_to_lin("#512d17")
COL_HAIR_HIGH   = hex_to_lin("#5f371d")

# Tailored warm khaki-linen boxer shorts & dark olive-brown waistband (Figure A!)
COL_SHORT_LIGHT = hex_to_lin("#cbb98f")
COL_SHORT_BASE  = hex_to_lin("#baa77c")
COL_SHORT_FOLD  = hex_to_lin("#9e8c65")
COL_SHORT_DEEP  = hex_to_lin("#82724f")
COL_BAND_BASE   = hex_to_lin("#5d4f38")
COL_BAND_DARK   = hex_to_lin("#453a28")

MAT_SKIN  = 1
MAT_HAIR  = 2
MAT_EYE   = 3
MAT_LINEN = 4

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

def smin(a, b, k=1.5):
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k=1.2):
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


def sd_box(x, y, z, cx, cy, cz, sx, sy, sz, r=0.8):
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


def box_sum_3d(arr, r):
    """Exact separable O(N) 3D sliding-window sum with radius r (window 2r+1)."""
    out = arr.astype(np.float32)
    for axis in (0, 1, 2):
        pad_cfg = [(0, 0), (0, 0), (0, 0)]
        pad_cfg[axis] = (r + 1, r)
        p = np.pad(out, pad_cfg, mode="constant", constant_values=0.0)
        cs = np.cumsum(p, axis=axis)
        sl_hi = [slice(None)] * 3
        sl_lo = [slice(None)] * 3
        sl_hi[axis] = slice(2 * r + 1, None)
        sl_lo[axis] = slice(0, -(2 * r + 1))
        out = cs[tuple(sl_hi)] - cs[tuple(sl_lo)]
    return out


# -----------------------------------------------------------------------------
# Anatomical Landmarks (Canonical Space: Z=0 sole, Z=190.0 hair crown)
# Scaled 1.68x from V2 (~190 voxels tall -> ~27,000-30,000 surface voxels!)
# -----------------------------------------------------------------------------

LANDMARKS = {
    "sole_z": 0.0,
    "ankle_l": (-11.2, -1.0, 9.5),
    "ankle_r": (11.2, -1.0, 9.5),
    "knee_l": (-10.8, 1.2, 53.5),
    "knee_r": (10.8, 1.2, 53.5),
    "hip_l": (-9.8, -0.3, 95.0),
    "hip_r": (9.8, -0.3, 95.0),
    "pelvis_center": (0.0, -0.5, 97.5),
    "waist_center": (0.0, 0.5, 113.0),
    "navel": (0.0, 10.6, 112.5),
    "chest_center": (0.0, 0.4, 136.5),
    "sternum_amulet": (0.0, 12.2, 144.0),
    "clavicle_notch": (0.0, 7.8, 151.0),
    "shoulder_l": (-21.4, -1.2, 146.2),
    "shoulder_r": (21.4, -1.2, 146.2),
    "elbow_l": (-27.8, -1.8, 117.5),
    "elbow_r": (27.8, -1.8, 117.5),
    "wrist_l": (-28.6, 4.4, 93.2),
    "wrist_r": (28.6, 4.4, 93.2),
    "ring_finger_l": (-28.0, 4.2, 79.5),
    "ring_finger_r": (28.0, 4.2, 79.5),
    "neck_base": (0.0, 0.4, 152.0),
    "neck_top": (0.0, 1.7, 162.5),
    "ear_l": (-10.6, 0.2, 173.2),
    "ear_r": (10.6, 0.2, 173.2),
    "brow_circlet": (0.0, 10.8, 179.8),
    "head_center": (0.0, 1.5, 175.5),
    "crown": (0.0, 0.2, 190.5),
}


# -----------------------------------------------------------------------------
# Hero V3 High-Resolution Sculpted Anatomy (~190 vox tall, ~28k surface vox)
# -----------------------------------------------------------------------------

def build_hero_voxels(scale=1.0, underwear=True, head_turn_deg=0.0):
    """Evaluate the high-resolution sculpted anatomical SDF on a 1:1:1 voxel grid."""
    gx0, gx1 = int(math.floor(-40 * scale)), int(math.ceil(40 * scale)) + 1
    gy0, gy1 = int(math.floor(-22 * scale)), int(math.ceil(26 * scale)) + 1
    gz0, gz1 = 0, int(math.ceil(196 * scale)) + 1

    gx = np.arange(gx0, gx1, dtype=np.float32)
    gy = np.arange(gy0, gy1, dtype=np.float32)
    gz = np.arange(gz0, gz1, dtype=np.float32)

    X, Y, Z = np.meshgrid(gx, gy, gz, indexing="ij")
    x = X / scale
    y = Y / scale
    z = Z / scale
    ax = np.abs(x)

    # =========================================================================
    # 1. TORSO & PELVIS (Sculpted athletic Figure A physique, natural S-curve)
    # =========================================================================
    # Core thoracic ribcage (strong chest depth & natural upper-back curve)
    d_ribcage = sd_ellipsoid(x, y, z, 0.0, -0.5, 136.0, 16.2, 12.0, 18.0)
    # Sweeping latissimus dorsi V-taper
    d_lats = sd_elliptic_capsule(
        ax, y, z,
        10.2, -2.6, 115.0,
        15.6, -3.1, 141.0,
        5.8, 5.4, 7.4, 6.8,
    )
    # Tapered athletic waist & abdominal wall
    d_abdomen = sd_elliptic_capsule(
        x, y, z,
        0.0, 0.3, 103.5,
        0.0, 0.8, 126.5,
        14.4, 9.9, 15.2, 10.6,
    )
    # Defined external obliques (flank pads tapering cleanly to iliac crest)
    d_obliques = sd_tapered_capsule(ax, y, z, 12.6, 0.8, 123.5, 13.0, 0.6, 104.5, 4.3, 5.1)

    # Subtle serratus anterior ribs on sides of ribcage (3 rhythmic diagonal pads!)
    d_serr1 = sd_ellipsoid(ax, y, z, 13.6, 4.2, 127.8, 2.8, 2.2, 1.55)
    d_serr2 = sd_ellipsoid(ax, y, z, 13.4, 4.4, 124.2, 2.7, 2.1, 1.50)
    d_serr3 = sd_ellipsoid(ax, y, z, 13.0, 4.5, 120.8, 2.5, 2.0, 1.45)
    d_serratus = smin(smin(d_serr1, d_serr2, k=1.6), d_serr3, k=1.6)

    # Pelvis & Hips + full athletic glutes
    d_pelvis = sd_ellipsoid(x, y, z, 0.0, -0.4, 98.0, 16.6, 10.8, 10.8)
    d_glute_max = sd_ellipsoid(ax, y, z, 8.0, -6.5, 93.8, 8.4, 8.0, 9.4)
    d_glute_med = sd_ellipsoid(ax, y, z, 11.6, -3.3, 100.8, 6.0, 6.7, 6.4)
    d_glutes = smin(d_glute_max, d_glute_med, k=3.8)

    # Pectoralis major — broad, crisp athletic square-angled pecs (fuller projection!)
    d_pec_main = sd_box(ax, y, z, 8.2, 8.4, 138.8, 6.9, 4.9, 5.4, r=3.2)
    d_pec_upper = sd_ellipsoid(ax, y, z, 8.0, 7.0, 143.2, 7.8, 4.9, 4.4)
    d_pec_tail = sd_tapered_capsule(ax, y, z, 13.0, 7.2, 141.2, 20.5, 2.6, 144.4, 4.6, 3.7)
    d_pecs = smin(smin(d_pec_main, d_pec_upper, k=3.4), d_pec_tail, k=3.2)
    # Crisp lower pectoral shelf & sternal valley (Figure A's sculpted chest!)
    d_pec_under = sd_capsule(ax, y, z, 2.0, 13.4, 131.6, 14.8, 10.2, 132.8, 1.75)
    d_sternum_cut = sd_capsule(x, y, z, 0.0, 13.8, 145.5, 0.0, 13.6, 132.0, 1.75)

    # Sculpted Clavicles (collarbones) & smooth suprasternal hollow
    d_clavicle = sd_tapered_capsule(ax, y, z, 2.8, 8.0, 150.2, 19.4, 0.2, 148.8, 2.3, 2.5)
    d_throat_notch = sd_sphere(x, y, z, 0.0, 9.8, 151.8, 1.6)

    # Trapezius — strong athletic slope from neck into broad deltoids
    d_trap_upper = sd_tapered_capsule(ax, y, z, 5.0, -2.0, 157.5, 19.2, -2.5, 148.2, 4.3, 4.8)
    d_trap_mid = sd_ellipsoid(ax, y, z, 7.0, -8.0, 139.5, 7.2, 4.5, 9.2)
    d_traps = smin(d_trap_upper, d_trap_mid, k=4.2)

    # Back sculpting: scapulae, infraspinatus, erector spinae, spinal furrow
    d_scapula = sd_ellipsoid(ax, y, z, 9.4, -8.4, 138.8, 6.0, 4.3, 7.8)
    d_erector = sd_tapered_capsule(ax, y, z, 4.3, -8.0, 132.0, 3.9, -6.2, 105.0, 4.1, 3.5)
    d_spine_groove = sd_capsule(x, y, z, 0.0, -12.3, 147.0, 0.0, -9.3, 104.0, 2.0)

    # Sculpted 6-Pack Rectus Abdominis (Figure A's prominent athletic 3-tier abs!)
    d_ab1 = sd_ellipsoid(ax, y, z, 4.3, 9.6, 126.4, 4.1, 3.2, 3.2)
    d_ab2 = sd_ellipsoid(ax, y, z, 4.3, 9.9, 119.5, 4.1, 3.3, 3.3)
    d_ab3 = sd_ellipsoid(ax, y, z, 4.0, 9.6, 112.0, 3.9, 3.2, 3.6)
    d_ab_low = sd_ellipsoid(x, y, z, 0.0, 8.7, 104.8, 7.0, 3.4, 4.2)
    d_abs = smin(smin(d_ab1, d_ab2, k=2.0), smin(d_ab3, d_ab_low, k=2.4), k=2.1)
    # Crisp linea alba, tendinous intersections, navel, and semilunaris flanks
    d_linea = sd_capsule(x, y, z, 0.0, 12.6, 130.5, 0.0, 12.2, 106.5, 1.35)
    d_ab_groove1 = sd_capsule(ax, y, z, 0.5, 12.4, 123.0, 7.8, 10.8, 123.3, 1.05)
    d_ab_groove2 = sd_capsule(ax, y, z, 0.5, 12.5, 115.8, 7.6, 10.9, 116.0, 1.05)
    d_navel = sd_sphere(x, y, z, 0.0, 11.9, 112.2, 1.45)
    d_semilunaris = sd_capsule(ax, y, z, 8.9, 9.8, 128.0, 8.0, 10.0, 108.0, 1.25)
    # Apollo's belt / iliac furrow
    d_apollo = sd_capsule(ax, y, z, 12.2, 4.4, 106.8, 4.2, 8.8, 97.5, 2.4)

    # Combine torso organically
    d_torso = smin(d_ribcage, d_abdomen, k=5.8)
    d_torso = smin(d_torso, d_lats, k=5.0)
    d_torso = smin(d_torso, d_obliques, k=4.5)
    d_torso = smin(d_torso, d_serratus, k=2.8)
    d_torso = smin(d_torso, d_pelvis, k=5.2)
    d_torso = smin(d_torso, d_glutes, k=4.5)
    d_torso = smin(d_torso, d_pecs, k=4.0)
    d_torso = smax(d_torso, -d_pec_under, k=1.2)
    d_torso = smax(d_torso, -d_sternum_cut, k=1.0)
    d_torso = smin(d_torso, d_abs, k=3.0)
    d_torso = smax(d_torso, -d_linea, k=0.9)
    d_torso = smax(d_torso, -d_ab_groove1, k=0.7)
    d_torso = smax(d_torso, -d_ab_groove2, k=0.7)
    d_torso = smax(d_torso, -d_semilunaris, k=0.8)
    d_torso = smax(d_torso, -d_navel, k=0.6)
    d_torso = smin(d_torso, d_apollo, k=3.0)
    d_torso = smin(d_torso, d_clavicle, k=4.2)
    d_torso = smax(d_torso, -d_throat_notch, k=1.0)
    d_torso = smin(d_torso, d_traps, k=4.8)
    d_torso = smin(d_torso, d_scapula, k=3.6)
    d_torso = smin(d_torso, d_erector, k=3.6)
    d_torso = smax(d_torso, -d_spine_groove, k=1.4)

    # =========================================================================
    # 2. NECK (Sturdy athletic neck with subtle SCM V-muscles & larynx contour)
    # =========================================================================
    d_neck_core = sd_tapered_capsule(x, y, z, 0.0, -0.2, 149.5, 0.0, 1.5, 164.5, 6.2, 5.65)
    d_scm = sd_tapered_capsule(ax, y, z, 5.5, -0.2, 164.0, 2.0, 6.4, 151.0, 2.0, 1.8)
    d_nape = sd_tapered_capsule(ax, y, z, 3.2, -3.8, 164.5, 3.8, -4.5, 151.5, 2.5, 3.3)
    d_adam = sd_ellipsoid(x, y, z, 0.0, 6.6, 157.8, 1.5, 1.2, 1.4)
    d_neck = smin(d_neck_core, d_scm, k=2.4)
    d_neck = smin(d_neck, d_nape, k=2.6)
    d_neck = smin(d_neck, d_adam, k=1.2)

    # =========================================================================
    # 3. HEAD & HIGH-DETAIL REALISTIC MALE FACE (~26 VOXELS TALL — FIGURE A!)
    #    Optional slight natural head turn (`head_turn_deg`)
    #    Chin ~162.5, Mouth ~167.2, Nose tip ~171.2, Eyes ~175.2, Brow ~177.8, Crown ~189
    # =========================================================================
    if abs(head_turn_deg) > 1e-3:
        hx, hy = rot_pt_z(x, y, 0.0, 1.4, math.radians(-head_turn_deg))
    else:
        hx, hy = x, y
    ahx = np.abs(hx)

    # Full anatomical skull cranium (20 vox wide x 23 vox deep x 22 vox tall)
    d_cranium = sd_ellipsoid(hx, hy, z, 0.0, -0.3, 178.0, 9.9, 11.4, 11.1)
    # Frontal bone (clean masculine forehead plane)
    d_forehead = sd_box(hx, hy, z, 0.0, 5.4, 180.4, 8.0, 5.0, 5.0, r=2.6)
    d_temple_cut = sd_ellipsoid(ahx, hy, z, 10.6, 5.2, 179.2, 2.1, 3.5, 3.6)

    # Midface & prominent zygomatic cheekbones (Asaro planar sculpting!)
    d_midface = sd_ellipsoid(hx, hy, z, 0.0, 4.9, 172.6, 8.6, 7.0, 6.8)
    d_cheekbone = sd_ellipsoid(ahx, hy, z, 6.6, 7.0, 173.0, 3.1, 3.0, 2.6)

    # Strong sculpted brow ridge (casts real natural Cycles shadow into eye orbits!)
    d_brow_center = sd_ellipsoid(hx, hy, z, 0.0, 10.6, 177.6, 2.8, 1.8, 1.5)
    d_brow_arch = sd_tapered_capsule(ahx, hy, z, 1.4, 10.6, 177.8, 6.9, 9.1, 177.9, 1.75, 1.55)
    d_brow_ridge = smin(d_brow_center, d_brow_arch, k=1.2)

    # Deep orbital eye sockets (creates Figure A's grounded heroic expression!)
    d_orbit = sd_ellipsoid(ahx, hy, z, 4.1, 10.4, 175.2, 2.9, 2.5, 1.95)
    # Upper & lower eyelid ridges framing the eyeballs naturally
    d_eyelid_u = sd_capsule(ahx, hy, z, 2.2, 9.7, 176.2, 5.8, 8.9, 176.1, 0.72)
    d_eyelid_l = sd_capsule(ahx, hy, z, 2.3, 9.6, 174.1, 5.6, 8.8, 174.2, 0.65)

    # Strong classical male jaw & handsomely tapered chin (matching Figure A!)
    d_jaw_ramus = sd_tapered_capsule(ahx, hy, z, 8.0, 0.6, 173.5, 6.8, 2.9, 166.4, 2.65, 2.55)
    d_jaw_body = sd_tapered_capsule(ahx, hy, z, 6.8, 2.9, 166.4, 2.2, 9.0, 164.0, 2.7, 2.45)
    d_chin = sd_ellipsoid(hx, hy, z, 0.0, 9.2, 164.1, 3.6, 3.3, 2.75)
    d_cheek_taper = sd_ellipsoid(ahx, hy, z, 9.5, 6.4, 169.0, 1.7, 2.3, 2.1)

    # Classical straight male nose: nasion -> clean nasal bridge -> defined tip + nostrils
    d_nose_bridge = sd_tapered_capsule(hx, hy, z, 0.0, 9.9, 177.0, 0.0, 12.6, 171.2, 1.28, 1.52)
    d_nose_tip = sd_ellipsoid(hx, hy, z, 0.0, 12.8, 171.0, 1.48, 1.48, 1.25)
    d_nostril_wing = sd_ellipsoid(ahx, hy, z, 1.85, 11.1, 170.6, 1.35, 1.25, 1.05)
    d_nostril_pit = sd_sphere(ahx, hy, z, 1.25, 11.7, 169.8, 0.68)
    d_nose = smin(smin(d_nose_bridge, d_nose_tip, k=0.75), d_nostril_wing, k=0.75)
    d_nose = smax(d_nose, -d_nostril_pit, k=0.35)

    # Subtle realistic mouth (clean closed heroic expression, smooth lower lip -> chin!)
    d_muzzle = sd_ellipsoid(hx, hy, z, 0.0, 8.6, 167.8, 4.7, 3.6, 3.1)
    d_philtrum = sd_capsule(hx, hy, z, 0.0, 11.7, 170.2, 0.0, 11.5, 168.5, 0.50)
    d_lip_u = sd_tapered_capsule(ahx, hy, z, 0.0, 11.3, 167.9, 2.5, 10.5, 167.7, 0.78, 0.58)
    d_lip_l = sd_tapered_capsule(ahx, hy, z, 0.0, 11.15, 166.8, 2.2, 10.4, 167.0, 0.85, 0.60)
    d_mouth_line = sd_capsule(ahx, hy, z, 0.0, 12.15, 167.35, 2.5, 11.1, 167.35, 0.32)
    d_chin_fold = sd_capsule(hx, hy, z, -2.0, 11.8, 165.6, 2.0, 11.8, 165.6, 0.42)

    # Sculpted ears (helix rim + recessed concha + earlobe, brow to nose-base!)
    d_ear_outer = sd_ellipsoid(ahx, hy, z, 10.2, 0.1, 173.8, 1.65, 2.65, 4.0)
    d_ear_concha = sd_ellipsoid(ahx, hy, z, 11.2, 0.7, 173.8, 1.2, 1.4, 2.0)
    d_ear = smax(d_ear_outer, -d_ear_concha, k=0.55)

    # Assemble face seamlessly
    d_head = smin(d_cranium, d_forehead, k=2.6)
    d_head = smax(d_head, -d_temple_cut, k=1.2)
    d_head = smin(d_head, d_midface, k=3.2)
    d_head = smin(d_head, d_cheekbone, k=2.2)
    d_head = smin(d_head, d_jaw_ramus, k=2.8)
    d_head = smin(d_head, d_jaw_body, k=2.8)
    d_head = smin(d_head, d_chin, k=2.4)
    d_head = smin(d_head, d_muzzle, k=2.4)
    d_head = smax(d_head, -d_cheek_taper, k=1.4)
    d_head = smax(d_head, -d_orbit, k=1.0)
    d_head = smin(d_head, d_brow_ridge, k=1.3)
    d_head = smin(d_head, d_eyelid_u, k=0.55)
    d_head = smin(d_head, d_eyelid_l, k=0.55)
    d_head = smin(d_head, d_nose, k=0.9)
    d_head = smax(d_head, -d_philtrum, k=0.45)
    d_head = smin(d_head, d_lip_u, k=0.7)
    d_head = smin(d_head, d_lip_l, k=0.7)
    d_head = smax(d_head, -d_mouth_line, k=0.4)
    d_head = smax(d_head, -d_chin_fold, k=0.55)
    d_head = smin(d_head, d_ear, k=0.9)

    # Eyeballs nestled naturally deep inside orbital sockets
    d_eyeball = sd_sphere(ahx, hy, z, 4.05, 9.25, 175.15, 1.85)
    d_head_full = np.minimum(d_head, d_eyeball)

    # =========================================================================
    # 4. DENSE ROUNDED HEROIC HAIR (Figure A's fuller rounded dome + clean fringe!)
    # =========================================================================
    d_hair_cap = sd_ellipsoid(hx, hy, z, 0.0, -0.5, 180.0, 12.2, 13.6, 11.3)
    # Natural slightly uneven fringe above the eyebrows (Figure A!)
    hairline_y = 7.4 - 0.055 * (hx * hx) + 0.7 * np.sin(hx * 0.45)
    d_hair_face_cut = hy - hairline_y
    d_hair_low_cut = (168.8 + 0.52 * np.maximum(hy + 4.2, 0.0)) - z
    d_hair = smax(d_hair_cap, d_hair_face_cut, k=1.6)
    d_hair = smax(d_hair, d_hair_low_cut, k=1.6)

    # Rounded, cohesive layered locks (less spiky crown, fuller sides & clean bangs)
    locks = [
        # Smooth rounded dome & subtle layered sweep
        (-5.8,  3.5, 186.6,  5.2,  1.0, 187.4, 3.6, 3.2),
        (-2.5,  6.8, 185.4,  6.8,  4.0, 185.8, 3.2, 2.7),
        (-7.4,  0.2, 185.6,  3.6, -4.6, 186.8, 3.8, 3.3),
        ( 1.2, -2.4, 186.6,  7.8, -6.6, 183.8, 3.6, 2.9),
        (-5.2, -5.5, 185.4,  2.5, -8.4, 183.8, 3.5, 2.9),
        # Clean short frontal bangs resting above the brow ridge
        (-5.2,  9.2, 183.8, -8.0,  7.2, 179.8, 2.1, 1.55),
        (-2.4, 10.2, 183.8, -4.2,  9.8, 180.2, 2.0, 1.45),
        ( 0.4, 10.4, 183.6,  2.6, 10.0, 180.4, 1.9, 1.45),
        ( 3.2,  9.8, 183.6,  6.0,  8.5, 179.8, 2.0, 1.50),
        ( 5.8,  8.2, 183.2,  9.4,  5.5, 178.6, 2.1, 1.55),
        # Full side temples & neat sideburns in front of ears
        (-10.5, 3.4, 181.0, -10.1, 3.7, 172.0, 2.2, 1.45),
        ( 10.5, 3.4, 181.0,  10.1, 3.7, 172.0, 2.2, 1.45),
        # Full back hair tapering smoothly into nape
        (-6.8, -8.8, 180.0, -5.6, -10.2, 169.8, 3.5, 2.2),
        (-2.2, -9.8, 180.6, -1.8, -10.6, 168.8, 3.6, 2.2),
        ( 2.4, -9.8, 180.6,  2.0, -10.6, 168.8, 3.6, 2.2),
        ( 6.8, -8.8, 180.0,  5.6, -10.2, 169.8, 3.5, 2.2),
    ]
    for a1, a2, a3, b1, b2, b3, ra, rb in locks:
        d_hair = smin(d_hair, sd_tapered_capsule(hx, hy, z, a1, a2, a3, b1, b2, b3, ra, rb), k=1.8)

    # Subtle micro-tuft texture (gentler than before for cleaner dome silhouette)
    hair_wave = 0.28 * np.sin(hx * 0.90 - hy * 0.62 + z * 0.42) * np.cos(hy * 0.72 + z * 0.35)
    d_hair = d_hair + hair_wave

    # Keep ears & lower face completely clear of hair
    d_ear_protect = sd_ellipsoid(ahx, hy, z, 10.8, 0.2, 173.4, 2.4, 3.2, 4.1)
    d_hair = smax(d_hair, -d_ear_protect, k=0.9)

    # =========================================================================
    # 5. MUSCULAR ARMS & ARTICULATED BARE HANDS (Fuller Figure A deltoids/arms!)
    # =========================================================================
    # Shoulder (22.2, -1.2, 146.2) -> Elbow (29.2, -1.8, 117.5) -> Wrist (29.8, 4.8, 93.2)
    d_delt_lat = sd_ellipsoid(ax, y, z, 23.8, -1.2, 143.8, 7.0, 7.1, 8.2)
    d_delt_ant = sd_ellipsoid(ax, y, z, 21.6, 2.3, 143.2, 5.6, 5.7, 6.5)
    d_delt_post = sd_ellipsoid(ax, y, z, 21.6, -4.6, 143.6, 5.6, 5.7, 6.3)
    d_delt = smin(smin(d_delt_lat, d_delt_ant, k=3.4), d_delt_post, k=3.4)

    # Upper arm shaft + fuller biceps peak + muscular triceps
    d_uarm_core = sd_tapered_capsule(ax, y, z, 23.0, -1.2, 144.2, 29.0, -1.8, 117.5, 6.4, 5.4)
    d_bicep = sd_ellipsoid(ax, y, z, 26.2, 1.5, 130.5, 5.0, 5.7, 8.8)
    d_tricep_lat = sd_ellipsoid(ax, y, z, 27.6, -4.0, 133.0, 4.9, 5.3, 8.2)
    d_tricep_long = sd_ellipsoid(ax, y, z, 25.6, -4.4, 130.0, 4.5, 4.8, 8.0)
    d_uarm = smin(d_uarm_core, smin(d_bicep, smin(d_tricep_lat, d_tricep_long, k=3.0), k=3.0), k=3.0)
    d_uarm = smin(d_uarm, d_delt, k=3.6)

    # Athletic forearm (prominent brachioradialis tapering to strong wrist)
    d_farm_core = sd_tapered_capsule(ax, y, z, 29.2, -1.8, 117.5, 29.8, 4.8, 93.2, 5.8, 4.0)
    d_brachio = sd_ellipsoid(ax, y, z, 30.3, 1.5, 111.0, 5.0, 5.8, 7.8)
    d_flexor = sd_ellipsoid(ax, y, z, 28.5, 0.3, 108.5, 4.3, 4.7, 7.2)
    d_elbow_tip = sd_sphere(ax, y, z, 29.5, -3.7, 117.2, 3.6)
    d_farm = smin(smin(d_farm_core, smin(d_brachio, d_flexor, k=2.8), k=3.0), d_elbow_tip, k=2.4)

    # Articulated bare hands (strong athletic hands hanging cleanly outside thighs!)
    d_palm = sd_elliptic_capsule(
        ax, y, z,
        29.9, 4.9, 93.0,
        30.4, 6.0, 84.8,
        3.25, 4.8, 3.0, 5.1,
    )
    d_thenar = sd_ellipsoid(ax, y, z, 28.3, 8.2, 88.4, 2.65, 3.0, 3.5)
    d_thumb_1 = sd_tapered_capsule(ax, y, z, 27.9, 9.0, 88.0, 26.5, 10.6, 83.6, 1.92, 1.65)
    d_thumb_2 = sd_tapered_capsule(ax, y, z, 26.5, 10.6, 83.6, 25.9, 10.2, 80.2, 1.65, 1.32)

    finger_specs = [
        ( 8.6, 3.8, 2.6, 2.0, 1.32, 2.3),
        ( 6.2, 4.3, 3.0, 2.2, 1.38, 2.6),
        ( 3.8, 3.9, 2.7, 2.0, 1.30, 2.7),
        ( 1.6, 3.1, 2.2, 1.7, 1.15, 2.6),
    ]
    d_fingers = np.full_like(x, 1e3)
    for yk, lp, lm, ld, rb, curl in finger_specs:
        x0, y0, z0 = 30.4, yk, 84.8
        x1, y1, z1 = 30.1 - 0.30 * curl, yk + 0.35, 84.8 - lp
        x2, y2, z2 = 29.2 - 0.85 * curl, yk + 0.25, 84.8 - lp - lm
        x3, y3, z3 = 27.9 - 1.50 * curl, yk + 0.05, 84.8 - lp - lm - ld
        f1 = sd_tapered_capsule(ax, y, z, x0, y0, z0, x1, y1, z1, rb, rb * 0.90)
        f2 = sd_tapered_capsule(ax, y, z, x1, y1, z1, x2, y2, z2, rb * 0.88, rb * 0.78)
        f3 = sd_tapered_capsule(ax, y, z, x2, y2, z2, x3, y3, z3, rb * 0.76, rb * 0.65)
        df = smin(smin(f1, f2, k=0.45), f3, k=0.4)
        d_fingers = np.minimum(d_fingers, df)

    d_hand = smin(d_palm, d_thenar, k=1.8)
    d_hand = smin(d_hand, smin(d_thumb_1, d_thumb_2, k=0.65), k=1.2)
    d_hand = smin(d_hand, d_fingers, k=0.85)

    d_arm = smin(smin(d_uarm, d_farm, k=3.0), d_hand, k=1.8)

    # =========================================================================
    # 6. SCULPTED ATHLETIC LEGS & 5-TOE ARCHED FEET (Fuller Figure A quads/calves!)
    # =========================================================================
    # Subtle natural athletic stance (left leg -x slightly forward +1.4 like Figure A!)
    leg_y_shift = np.where(x < 0.0, 1.5, -1.5) * np.clip((96.0 - z) / 86.0, 0.0, 1.0)
    ly = y - leg_y_shift

    # Thigh: hip (9.8, -0.3, 95.5) -> knee (10.9, 0.9, 53.5)
    d_thigh_core = sd_tapered_capsule(ax, ly, z, 9.8, -0.3, 96.0, 10.9, 0.8, 53.5, 9.9, 7.3)
    d_rectus = sd_ellipsoid(ax, ly, z, 10.4, 4.8, 75.0, 6.2, 6.7, 16.5)
    d_vast_lat = sd_ellipsoid(ax, ly, z, 15.2, 0.3, 76.0, 5.8, 7.0, 16.0)
    d_vast_med = sd_ellipsoid(ax, ly, z, 7.4, 3.6, 62.6, 4.6, 5.2, 8.6)
    d_hamstring = sd_ellipsoid(ax, ly, z, 10.3, -5.2, 75.0, 6.8, 6.3, 16.0)
    d_thigh = smin(d_thigh_core, smin(d_rectus, d_vast_lat, k=4.2), k=3.8)
    d_thigh = smin(d_thigh, smin(d_vast_med, d_hamstring, k=3.8), k=3.6)

    # Detailed anatomical knee
    d_patella = sd_ellipsoid(ax, ly, z, 10.9, 5.6, 54.4, 3.8, 3.1, 4.0)
    d_knee_tendon = sd_tapered_capsule(ax, ly, z, 10.9, 5.4, 52.0, 11.0, 4.5, 46.5, 2.5, 2.3)
    d_knee_back = sd_ellipsoid(ax, ly, z, 10.9, -6.7, 53.0, 2.8, 2.2, 3.4)

    # Muscular sweeping calves & sturdy ankles
    d_shin_core = sd_tapered_capsule(ax, ly, z, 10.9, 0.7, 53.0, 11.3, -1.0, 9.5, 6.7, 4.4)
    d_calf_med = sd_ellipsoid(ax, ly, z, 9.0, -5.4, 37.0, 5.2, 6.1, 11.0)
    d_calf_lat = sd_ellipsoid(ax, ly, z, 13.7, -4.9, 39.0, 5.2, 6.1, 10.5)
    d_achilles = sd_tapered_capsule(ax, ly, z, 11.2, -4.4, 29.5, 11.3, -4.1, 7.5, 3.4, 2.5)
    d_tibia = sd_tapered_capsule(ax, ly, z, 10.7, 3.6, 48.0, 11.2, 1.1, 12.5, 3.4, 2.4)
    d_mal_in = sd_sphere(ax, ly, z, 8.2, -0.7, 10.8, 2.3)
    d_mal_out = sd_sphere(ax, ly, z, 14.6, -1.5, 9.2, 2.2)

    d_shin = smin(d_shin_core, smin(d_calf_med, d_calf_lat, k=3.2), k=3.0)
    d_shin = smin(d_shin, d_achilles, k=2.6)
    d_shin = smin(d_shin, d_tibia, k=2.5)
    d_shin = smin(d_shin, smin(d_mal_in, d_mal_out, k=1.2), k=1.6)

    # Articulated 5-toe grounded feet angled ~12 deg outward (matches Figure A's crisp toes!)
    ang = math.radians(-12.0)
    fx, fy = rot_pt_z(ax, ly, 11.2, -1.0, ang)
    d_heel = sd_ellipsoid(fx, fy, z, 11.2, -3.2, 3.7, 4.0, 4.3, 3.8)
    d_midfoot = sd_tapered_capsule(fx, fy, z, 11.3, -1.4, 4.4, 11.2, 9.2, 2.9, 4.4, 4.8)
    d_instep = sd_tapered_capsule(fx, fy, z, 11.2, 0.5, 7.8, 11.2, 8.6, 3.8, 3.9, 3.3)
    d_forefoot = sd_ellipsoid(fx, fy, z, 11.2, 10.2, 2.6, 5.2, 4.9, 2.65)
    d_arch_cut = sd_ellipsoid(fx, fy, z, 7.6, 3.8, 0.3, 3.2, 4.6, 1.9)

    # 5 distinctly separated toes (crisp inter-toe shadow grooves matching Figure A!)
    toe_specs = [
        # (local_x, y_base, y_tip, r_toe)
        ( 7.3, 11.2, 17.8, 1.42),  # Big toe (hallux)
        ( 9.7, 11.6, 17.6, 1.02),  # 2nd toe
        (11.6, 11.4, 16.5, 0.94),  # 3rd toe
        (13.4, 10.8, 15.1, 0.86),  # 4th toe
        (15.0, 10.0, 13.5, 0.78),  # Little toe
    ]
    d_toes = np.full_like(x, 1e3)
    for tx, ty0, ty1, tr in toe_specs:
        dt = sd_tapered_capsule(fx, fy, z, tx, ty0, tr * 1.15, tx, ty1, tr * 0.96, tr * 1.05, tr * 0.88)
        d_toes = np.minimum(d_toes, dt)

    d_foot = smin(d_heel, d_midfoot, k=2.2)
    d_foot = smin(d_foot, d_instep, k=2.2)
    d_foot = smin(d_foot, d_forefoot, k=2.0)
    d_foot = smax(d_foot, -d_arch_cut, k=0.9)
    d_foot = smin(d_foot, d_toes, k=0.50)
    d_foot = np.maximum(d_foot, -z + 0.05)

    d_leg = smin(d_thigh, smin(d_patella, d_knee_tendon, k=1.8), k=2.4)
    d_leg = smax(d_leg, -d_knee_back, k=1.3)
    d_leg = smin(d_leg, d_shin, k=3.2)
    d_leg = smin(d_leg, d_foot, k=2.2)

    # =========================================================================
    # 7. FULL SKIN BODY UNION (pelvis+legs kept clean for shorts wrap)
    # =========================================================================
    d_core_legs = smin(d_torso, d_leg, k=4.0)
    d_body = smin(d_core_legs, d_neck, k=3.6)
    d_body = smin(d_body, d_head_full, k=2.6)
    d_body = smin(d_body, d_arm, k=3.4)
    d_body = np.maximum(d_body, -z + 0.05)

    # =========================================================================
    # 8. TAILORED KHAKI LINEN SHORTS WITH SCULPTED CLOTH FOLDS (FIGURE A CUT!)
    # =========================================================================
    if underwear:
        waist_top = 104.5 - 1.2 * np.clip(y / 11.0, 0.0, 1.0)
        hem_bot = 74.5 + 0.55 * np.sin(ax * 0.35)  # Figure A's longer mid-upper-thigh trunks!
        d_hip_wrap = sd_elliptic_capsule(
            x, y, z,
            0.0, -0.5, 88.0,
            0.0,  0.1, 105.0,
            18.5, 12.4, 17.3, 11.7,
        )
        d_leg_sleeve = sd_tapered_capsule(ax, ly, z, 10.0, -0.3, 96.5, 10.5, 0.4, 73.0, 10.9, 10.5)
        d_short_smooth = smin(d_hip_wrap, d_leg_sleeve, k=3.2)
        fold_amp = np.clip((waist_top - 3.5 - z) / 16.0, 0.0, 1.0)
        cloth_folds = (
            0.55 * np.sin(ax * 0.55 - z * 0.18)
            + 0.35 * np.cos(y * 0.50 + z * 0.24)
        ) * fold_amp
        fly_ridge = sd_capsule(x, y, z, 0.0, 11.9, 101.2, 0.0, 11.8, 88.5, 1.15)
        d_short_core = np.minimum(d_short_smooth + cloth_folds, d_core_legs - 0.95)
        d_short_core = smin(d_short_core, fly_ridge, k=1.2)
        band_mask = (z >= waist_top - 3.5) & (z <= waist_top)
        thick = np.where(band_mask, 0.60, 0.0)
        d_underwear = d_short_core - thick
        d_underwear = np.maximum(d_underwear, hem_bot - z)
        d_underwear = np.maximum(d_underwear, z - waist_top)
        d_underwear = np.maximum(d_underwear, ax - 22.5)
    else:
        d_underwear = np.full_like(x, 10.0)

    # =========================================================================
    # 9. VOXEL CLASSIFICATION (Materials, Body Parts & Subtle Realistic Shading)
    # =========================================================================
    skin_occ = d_body <= 0.0
    hair_occ = (d_hair <= 0.0) & (~((z < 178.0) & (hy > 7.8)))
    uw_occ = (d_underwear <= 0.0) & (~hair_occ)

    occ = skin_occ | hair_occ | uw_occ
    mats = np.zeros(occ.shape, dtype=np.uint8)
    parts = np.zeros(occ.shape, dtype=np.uint8)
    colors = np.zeros(occ.shape + (3,), dtype=np.float32)

    ix = np.round(X).astype(np.int64)
    iy = np.round(Y).astype(np.int64)
    iz = np.round(Z).astype(np.int64)
    rnd = hash3(ix, iy, iz)

    # --- SKIN base (cohesive Figure A warm natural tone + ultra-subtle micro-grain) ---
    mats[skin_occ] = MAT_SKIN
    jitter = (rnd - 0.5) * 0.038
    colors[skin_occ] = COL_SKIN_BASE[None, :] * (1.0 + jitter[skin_occ, None])

    # Gentle anatomical warmth (cheeks, ears, knuckles, knees, elbows)
    blush_cheek = np.exp(-(((ahx - 5.5) / 3.8) ** 2 + ((hy - 9.0) / 3.6) ** 2 + ((z - 172.0) / 3.0) ** 2))
    blush_ear = np.exp(-(((ahx - 10.4) / 2.4) ** 2 + ((hy - 0.1) / 3.4) ** 2 + ((z - 173.8) / 4.0) ** 2))
    blush_knee = np.exp(-(((ax - 10.8) / 4.0) ** 2 + ((ly - 5.2) / 3.6) ** 2 + ((z - 54.4) / 4.2) ** 2))
    blush_elbow = np.exp(-(((ax - 28.0) / 3.6) ** 2 + ((y + 3.4) / 3.6) ** 2 + ((z - 117.2) / 4.2) ** 2))
    blush_w = np.clip(0.24 * blush_cheek + 0.25 * blush_ear + 0.15 * blush_knee + 0.14 * blush_elbow, 0.0, 0.30)
    colors[skin_occ] = (
        colors[skin_occ] * (1.0 - blush_w[skin_occ, None])
        + COL_SKIN_BLUSH[None, :] * blush_w[skin_occ, None]
    )

    # Subtle natural pectoral areolae (tiny 2x1 realistic detail at 190-vox scale)
    nipple_mask = skin_occ & (np.abs(ax - 8.5) <= 0.9) & (y > 11.0) & (np.abs(z - 135.2) <= 0.8)
    colors[nipple_mask] = COL_SKIN_NIPPLE

    # Subtle realistic lips (natural warm tone, never lipstick)
    lip_u_mask = skin_occ & (ahx <= 2.6) & (hy > 10.2) & (z >= 167.4) & (z <= 168.3)
    lip_l_mask = skin_occ & (ahx <= 2.2) & (hy > 10.1) & (z >= 166.2) & (z < 167.4)
    colors[lip_u_mask] = COL_SKIN_LIP_U
    colors[lip_l_mask] = COL_SKIN_LIP_L

    # Figure A realistic deep-set shadowed eyes (subtle compact dark-brown iris
    # in warm orbital shadow — NO heavy rectangular lash bars!)
    socket_shade = skin_occ & (ahx >= 1.9) & (ahx <= 6.5) & (hy > 8.4) & (z >= 173.8) & (z <= 176.8)
    colors[socket_shade] = colors[socket_shade] * 0.84 + COL_EYE_SOCKET[None, :] * 0.16

    eye_region = skin_occ & (ahx >= 2.4) & (ahx <= 5.8) & (hy > 8.4) & (z >= 174.6) & (z <= 175.8)
    iris_mask = eye_region & (np.abs(ahx - 4.0) <= 0.78) & (np.abs(z - 175.15) <= 0.65)
    sclera_mask = eye_region & (~iris_mask) & (ahx >= 2.6) & (ahx <= 5.5) & (np.abs(z - 175.15) <= 0.55)
    colors[sclera_mask] = COL_EYE_SCLERA
    colors[iris_mask] = COL_EYE_IRIS
    mats[iris_mask | sclera_mask] = MAT_EYE

    # Sculpted masculine dark-brown eyebrows sitting cleanly on the brow ridge
    brow_z = 177.9 + 0.22 * np.sin((ahx - 2.0) * 0.55) - 0.16 * np.maximum(ahx - 5.2, 0.0)
    brow_mask = skin_occ & (ahx >= 1.9) & (ahx <= 6.9) & (hy > 8.0) & (np.abs(z - brow_z) <= 0.78)
    colors[brow_mask] = COL_BROW
    mats[brow_mask] = MAT_HAIR

    # Subtle realistic toenails
    toenail_mask = skin_occ & (z >= 1.8) & (z <= 3.6) & (fy > 15.8) & (fx < 9.0)
    colors[toenail_mask] = COL_SKIN_NAIL

    # --- HAIR (rich dense chestnut-brown strands matching Figure A!) ---
    mats[hair_occ] = MAT_HAIR
    strand = np.sin(hx * 0.85 - hy * 0.58 + z * 0.36) * 0.5 + 0.5
    crown_h = np.clip((z - 172.0) / 18.0, 0.0, 1.0)
    h_val = 0.42 * crown_h + 0.40 * strand + 0.18 * rnd
    h_col = np.where(
        h_val[..., None] > 0.78,
        COL_HAIR_HIGH,
        np.where(
            h_val[..., None] > 0.54,
            COL_HAIR_MID,
            np.where(
                h_val[..., None] > 0.30,
                COL_HAIR_BASE,
                np.where(h_val[..., None] > 0.14, COL_HAIR_ROOT, COL_HAIR_DEEP),
            ),
        ),
    )
    colors[hair_occ] = h_col[hair_occ]

    # --- UNDERWEAR (tailored khaki linen shorts with subtle fold shading & waistband) ---
    if underwear:
        mats[uw_occ] = MAT_LINEN
        waist_top = 104.5 - 1.2 * np.clip(y / 11.0, 0.0, 1.0)
        is_band = uw_occ & (z >= waist_top - 3.5)
        is_hem = uw_occ & (~is_band) & (z <= 75.8)
        is_fly = uw_occ & (~is_band) & (np.abs(x) <= 0.9) & (y > 8.5) & (z >= 88.5)
        weave = ((ix + iz) & 1) * 0.032 + (rnd - 0.5) * 0.030
        fold_shade = np.clip(0.5 + 0.5 * np.sin(ax * 0.55 - z * 0.18), 0.0, 1.0)
        short_col = COL_SHORT_FOLD[None, :] * (1.0 - fold_shade[..., None]) + COL_SHORT_LIGHT[None, :] * fold_shade[..., None]
        colors[uw_occ] = short_col[uw_occ] * (1.0 + weave[uw_occ, None])
        colors[is_hem] = COL_SHORT_DEEP
        colors[is_fly] = COL_SHORT_DEEP
        colors[is_band] = COL_BAND_BASE[None, :] * (1.0 + (rnd[is_band, None] - 0.5) * 0.06)
        band_edge = is_band & ((z >= waist_top - 1.1) | (z <= waist_top - 2.6))
        colors[band_edge] = COL_BAND_DARK

    # --- BODY PART IDs (for future animation rig + modular equipment layers B-E) ---
    parts[occ & (z >= 162.0)] = 1  # head
    parts[hair_occ] = 2            # hair
    parts[occ & (z >= 151.0) & (z < 162.0) & (ax < 9.5)] = 3   # neck
    parts[occ & (z >= 104.0) & (z < 151.5) & (ax < 19.0)] = 4  # torso
    parts[occ & (z >= 91.0) & (z < 104.0) & (ax < 19.5)] = 5   # pelvis
    is_arm = occ & (ax >= 18.8) & (z >= 72.0) & (z < 154.0) & (~uw_occ)
    parts[is_arm & (z >= 117.5) & (x < 0)] = 6   # upper_arm_l
    parts[is_arm & (z >= 117.5) & (x >= 0)] = 7  # upper_arm_r
    parts[is_arm & (z >= 93.2) & (z < 117.5) & (x < 0)] = 8   # forearm_l
    parts[is_arm & (z >= 93.2) & (z < 117.5) & (x >= 0)] = 9  # forearm_r
    parts[is_arm & (z < 93.2) & (x < 0)] = 10   # hand_l
    parts[is_arm & (z < 93.2) & (x >= 0)] = 11  # hand_r
    is_leg = occ & (z < 92.0) & (ax < 21.5) & (~uw_occ)
    parts[is_leg & (z >= 53.5) & (x < 0)] = 12  # thigh_l
    parts[is_leg & (z >= 53.5) & (x >= 0)] = 13  # thigh_r
    parts[is_leg & (z >= 9.5) & (z < 53.5) & (x < 0)] = 14   # shin_l
    parts[is_leg & (z >= 9.5) & (z < 53.5) & (x >= 0)] = 15  # shin_r
    parts[is_leg & (z < 9.5) & (x < 0)] = 16    # foot_l
    parts[is_leg & (z < 9.5) & (x >= 0)] = 17   # foot_r
    if underwear:
        parts[uw_occ] = 18

    # =========================================================================
    # 10. MULTI-SCALE 3D VOXEL AMBIENT OCCLUSION (3x3x3 tight + 7x7x7 pocket)
    #     Gives crisp muscle crevices (pecs, 6-pack, ribs, eye sockets, fingers,
    #     toes, shorts folds) natural warm sculptural depth without painted lines!
    # =========================================================================
    occ_f = occ.astype(np.float32)
    n3 = box_sum_3d(occ_f, 1) - occ_f           # 0..26 immediate neighbors
    n7 = box_sum_3d(occ_f, 3) - occ_f           # 0..342 wider anatomical pocket

    ao_tight = np.clip((n3 - 11.0) / 14.0, 0.0, 1.0)
    ao_wide = np.clip((n7 - 110.0) / 160.0, 0.0, 1.0)
    # Warm-shifted sculptural AO (crisp muscle valleys & voxel depth like Figure A!)
    ao_strength = 0.20 * ao_tight + 0.16 * ao_wide
    ao_rgb = np.stack([
        1.0 - 0.82 * ao_strength,
        1.0 - 1.04 * ao_strength,
        1.0 - 1.20 * ao_strength,
    ], axis=-1)
    colors[occ] *= ao_rgb[occ]

    zs_occ = np.where(occ.any(axis=(0, 1)))[0]
    height_v = int(zs_occ[-1] - zs_occ[0] + 1) if len(zs_occ) else 0
    total_v = int(occ.sum())
    surface_v = int((occ & (n3 < 26)).sum())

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


def calibrate_hero_surface(target_surface_voxels=28000, underwear=True, head_turn_deg=0.0):
    """Calibrate uniform 1:1:1 voxel grid to target exposed surface voxel count
    (~28k surface voxels ~= 190 voxels tall, matching Figure A's exact detail!)."""
    probe = build_hero_voxels(scale=1.0, underwear=underwear, head_turn_deg=head_turn_deg)
    # Surface area scales as scale^2
    ratio = (target_surface_voxels / max(probe["surface_count"], 1)) ** 0.5
    best = build_hero_voxels(scale=ratio, underwear=underwear, head_turn_deg=head_turn_deg)
    if abs(best["surface_count"] - target_surface_voxels) / target_surface_voxels > 0.04:
        ratio2 = ratio * ((target_surface_voxels / max(best["surface_count"], 1)) ** 0.5)
        best = build_hero_voxels(scale=ratio2, underwear=underwear, head_turn_deg=head_turn_deg)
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
        MAT_SKIN:  ("HeroV3_Skin",  0.66, 0.00, 0.06),
        MAT_HAIR:  ("HeroV3_Hair",  0.62, 0.00, 0.00),
        MAT_EYE:   ("HeroV3_Eye",   0.25, 0.00, 0.00),
        MAT_LINEN: ("HeroV3_Linen", 0.90, 0.00, 0.00),
    }

    root = bpy.data.objects.new("HeroV3_Root", None)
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
                bsdf.inputs["Subsurface Scale"].default_value = 0.006
        nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
        mesh.materials.append(mat)

        obj = bpy.data.objects.new(mname, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = root
        objs.append(obj)

    return root, objs, vox_size, total_faces


# -----------------------------------------------------------------------------
# Studio Setup (Matching Figure A Light-Gray Backdrop + Warm Stone Plinth)
# -----------------------------------------------------------------------------

def setup_studio_scene(samples=36):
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
    scene.view_settings.exposure = -0.10

    # Clean neutral gallery studio world with crisp sculptural contrast (Figure A!)
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.72, 0.72, 0.71, 1.0)
    bg.inputs["Strength"].default_value = 0.42

    # Matte neutral studio floor positioned cleanly below the pedestal
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, -0.064))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    fmat = bpy.data.materials.new("StudioFloorMat")
    fmat.use_nodes = True
    bsdf = fmat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.58, 0.58, 0.57, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.96
    floor.data.materials.append(fmat)

    # Warm stone stepped square plinth matching Figure A's display stand
    pmat_top = bpy.data.materials.new("PlinthTopMat")
    pmat_top.use_nodes = True
    pmat_top.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.37, 0.35, 0.32, 1.0)
    pmat_top.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88

    pmat_base = bpy.data.materials.new("PlinthBaseMat")
    pmat_base.use_nodes = True
    pmat_base.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.24, 0.23, 0.20, 1.0)
    pmat_base.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.90

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -0.015))
    p_top = bpy.context.active_object
    p_top.scale = (0.56, 0.56, 0.030)
    p_top.data.materials.append(pmat_top)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -0.047))
    p_base = bpy.context.active_object
    p_base.scale = (0.62, 0.62, 0.034)
    p_base.data.materials.append(pmat_base)

    # Crisp sculptural lighting matching Figure A (strong directional key casting
    # rich side-plane shading on deltoids, chest, abs, thighs, and calves!)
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

    # Strong warm key from screen upper-right/front -> carves dramatic arm/rib/chest
    # chiaroscuro and casts grounded shadow to back-left matching Figure A!
    add_sun("KeySun", 4.2, (1.0, 0.95, 0.88), 7.5, (0.56, -0.48, -0.76))
    add_sun("FillSun", 0.35, (0.78, 0.84, 1.0), 35.0, (-0.65, -0.35, -0.55))
    add_sun("RimSun", 0.65, (0.98, 0.93, 0.86), 18.0, (-0.30, 0.85, -0.45))

    return scene


def render_camera_view(scene, out_path, cam_loc, target_loc, res=(640, 960), ortho_scale=None, lens=75.0):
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
    """Render all 8 IdleRealm A 2.0 isometric directions at exact game scale (~132px tall)."""
    import bpy
    sys.path.append(os.path.dirname(__file__))
    import common as C
    import render_characters as R

    scene = C.reset()
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    F = 256
    cam = C.camera(F, F, base_from_bottom=44, ss=1)
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(16.0)

    root, _, _, _ = build_blender_mesh(hero, target_world_height=target_world_height)
    yaws = R.row_yaws(cam)

    frames = []
    for row in range(8):
        root.rotation_euler = (0.0, 0.0, yaws[row])
        tmp = os.path.join(out_dir, f"_dir_{row}.png")
        scene.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        px = C.load_rgba(tmp)
        if row == 5:
            C.save_rgba(px, os.path.join(out_dir, "ingame_iso_se_256.png"))
        frames.append(px[54:230, 70:186])
        os.remove(tmp)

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


def make_boards(out_dir, ref_path):
    """Assemble (1) direct Figure A side-by-side comparison and (2) 5-panel studio board."""
    import bpy
    sys.path.append(os.path.dirname(__file__))
    import common as C

    # 1. 5-panel studio turntable + close-up board
    files = ["iso_fig_a.png", "front.png", "side.png", "iso_back.png", "closeup_face.png"]
    imgs = [C.load_rgba(os.path.join(out_dir, fn)) for fn in files if os.path.exists(os.path.join(out_dir, fn))]
    if imgs:
        h = imgs[0].shape[0]
        pad = 14
        total_w = sum(im.shape[1] for im in imgs) + pad * (len(imgs) + 1)
        board = np.zeros((h + pad * 2, total_w, 4), dtype=np.float32)
        board[..., :3] = np.array([0.10, 0.11, 0.13], dtype=np.float32)
        board[..., 3] = 1.0
        x_cur = pad
        for im in imgs:
            ih, iw = im.shape[:2]
            board[pad:pad + ih, x_cur:x_cur + iw] = im
            x_cur += iw + pad
        p_board = os.path.join(out_dir, "hero_v3_showcase.png")
        C.save_rgba(board, p_board)
        print(f"saved {p_board}", flush=True)

    # 2. Direct side-by-side comparison: Reference Figure A (cropped) vs Our Hero V3
    iso_p = os.path.join(out_dir, "iso_fig_a.png")
    if os.path.exists(ref_path) and os.path.exists(iso_p):
        ref_im = C.load_rgba(ref_path)
        rh, rw = ref_im.shape[:2]
        # Crop Figure A cleanly (leftmost ~21% of the 5-figure lineup)
        ref_a = ref_im[int(rh * 0.05):int(rh * 0.92), int(rw * 0.01):int(rw * 0.215)]
        ours = C.load_rgba(iso_p)
        # Resize ref_a to match ours height using simple bilinear-like nearest/bpy resize
        th = ours.shape[0]
        tw = int(round(ref_a.shape[1] * (th / ref_a.shape[0])))
        # Use numpy coordinate sampling (bilinear) for clean scaling
        ys = np.linspace(0, ref_a.shape[0] - 1, th)
        xs = np.linspace(0, ref_a.shape[1] - 1, tw)
        yi = np.floor(ys).astype(int)
        xi = np.floor(xs).astype(int)
        yi1 = np.minimum(yi + 1, ref_a.shape[0] - 1)
        xi1 = np.minimum(xi + 1, ref_a.shape[1] - 1)
        wy = (ys - yi)[:, None, None]
        wx = (xs - xi)[None, :, None]
        ref_rs = (
            ref_a[yi][:, xi] * (1 - wy) * (1 - wx)
            + ref_a[yi1][:, xi] * wy * (1 - wx)
            + ref_a[yi][:, xi1] * (1 - wy) * wx
            + ref_a[yi1][:, xi1] * wy * wx
        ).astype(np.float32)

        pad = 16
        comp = np.zeros((th + pad * 2, tw + ours.shape[1] + pad * 3, 4), dtype=np.float32)
        comp[..., :3] = np.array([0.12, 0.13, 0.15], dtype=np.float32)
        comp[..., 3] = 1.0
        comp[pad:pad + th, pad:pad + tw] = ref_rs
        comp[pad:pad + th, pad * 2 + tw:pad * 2 + tw + ours.shape[1]] = ours
        p_comp = os.path.join(out_dir, "hero_v3_vs_fig_a.png")
        C.save_rgba(comp, p_comp)
        print(f"saved {p_comp}", flush=True)


# -----------------------------------------------------------------------------
# Main CLI Entry Point
# -----------------------------------------------------------------------------

def main():
    t0 = time.time()
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_dir = argv[0] if argv else "A:/IdleRealm/build/mockups/hero_v3"
    samples = 36
    underwear = True
    target_surface = 28000
    head_turn = -7.0  # slight natural turn toward viewer's right matching Figure A!
    for a in argv[1:]:
        if a.startswith("--samples="):
            samples = int(a.split("=")[1])
        elif a.startswith("--underwear="):
            underwear = bool(int(a.split("=")[1]))
        elif a.startswith("--surface="):
            target_surface = int(a.split("=")[1])
        elif a.startswith("--turn="):
            head_turn = float(a.split("=")[1])

    os.makedirs(out_dir, exist_ok=True)
    hero = calibrate_hero_surface(target_surface_voxels=target_surface, underwear=underwear, head_turn_deg=head_turn)

    part_counts = {}
    for pid, pname in PART_NAMES.items():
        if pid == 0:
            continue
        c = int((hero["parts"] == pid).sum())
        if c > 0:
            part_counts[pname] = c

    print(
        f"HeroV3 generated in {time.time() - t0:.2f}s: "
        f"{hero['surface_count']} surface voxels ({hero['count']} solid), "
        f"height={hero['height_v']} vox, scale={hero['scale']:.4f}",
        flush=True,
    )
    print("Parts:", json.dumps(part_counts), flush=True)

    scene = setup_studio_scene(samples=samples)
    root, objs, vox_size, n_faces = build_blender_mesh(hero, target_world_height=1.65)
    print(f"Blender mesh: {n_faces} exposed faces, vox_size={vox_size:.5f}u", flush=True)

    meta = {
        "surface_count": hero["surface_count"],
        "solid_count": hero["count"],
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
    with open(os.path.join(out_dir, "hero_v3_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)

    # 1. Exact Figure A Isometric Front-3/4 View (facing down-right on screen!)
    r_iso = 6.0
    el = math.radians(24.0)
    az_fig_a = math.radians(38.0)  # camera at (+X, +Y) -> character faces down-right like Figure A!
    render_camera_view(
        scene,
        os.path.join(out_dir, "iso_fig_a.png"),
        (r_iso * math.cos(el) * math.sin(az_fig_a), r_iso * math.cos(el) * math.cos(az_fig_a), 0.79 + r_iso * math.sin(el)),
        (0.0, 0.0, 0.79),
        res=(580, 920),
        ortho_scale=1.98,
    )

    # 2. Front Orthographic Anatomy
    render_camera_view(
        scene,
        os.path.join(out_dir, "front.png"),
        (0.0, 6.0, 0.82),
        (0.0, 0.0, 0.82),
        res=(540, 920),
        ortho_scale=1.96,
    )

    # 3. Side Profile
    render_camera_view(
        scene,
        os.path.join(out_dir, "side.png"),
        (6.0, 0.0, 0.82),
        (0.0, 0.0, 0.82),
        res=(480, 920),
        ortho_scale=1.96,
    )

    # 4. Isometric Back-3/4
    az_back = math.radians(-142.0)
    render_camera_view(
        scene,
        os.path.join(out_dir, "iso_back.png"),
        (r_iso * math.cos(el) * math.sin(az_back), r_iso * math.cos(el) * math.cos(az_back), 0.79 + r_iso * math.sin(el)),
        (0.0, 0.0, 0.79),
        res=(580, 920),
        ortho_scale=1.98,
    )

    # 5. Face & Upper Torso Close-up (matching Figure A down-right 3/4 angle!)
    render_camera_view(
        scene,
        os.path.join(out_dir, "closeup_face.png"),
        (0.62, 1.48, 1.56),
        (0.0, 0.02, 1.32),
        res=(580, 920),
        ortho_scale=None,
        lens=85.0,
    )

    # 6. IdleRealm A 2.0 8-Direction Game-Scale Strip (neutral straight head)
    hero_game = calibrate_hero_surface(target_surface_voxels=target_surface, underwear=underwear, head_turn_deg=0.0)
    render_ingame_8dirs(out_dir, hero_game, target_world_height=1.65, samples=24)

    # 7. Assemble side-by-side Figure A comparison + 5-panel studio board
    ref_path = "A:/IdleRealm/reference_art/characters/hero_progression_reference.jpg"
    make_boards(out_dir, ref_path)
    print(f"All Hero V3 renders complete in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
