"""IdleRealm Hero V4 — Lean, Chiseled, Gallery-Clean Voxel Male Base (Figure A Fidelity).

Rebuilt from the ground up implementing every fix from the owner and independent
Voxel Art Director review:
- Strictly grid-aligned parallel feet (ang=0) and vertical leg columns (hip->knee->ankle)
  with 5 razor-clean parallel toes (zero duck-foot/pigeon-toe twist or diagonal aliasing).
- Strictly grid-aligned head (head_turn=0) with bold planar Asaro facial sculpting
  (>= 1.2-vox features, zero sub-voxel noise), clean 3.5-vox open forehead between
  hairline and brows, deep shadowed orbital sockets with compact realistic dark eyes
  (zero white-pixel sclera glitch), crisp 2-vox straight nose bridge, sculpted subtle
  mouth crease (no pink lipstick block), and clean tapered nape hair (no mullet stub).
- Lean heroic V-taper physique: broad rounded deltoids & lats, ~30% narrower waist,
  flat chiseled 6-pack abs cleanly recessed under a fuller athletic chest (~3-vox
  overhang), lean tightly-tailored khaki linen boxer shorts with straight horizontal hem
  and clean olive-taupe waistband, and properly proportioned athletic calves (no ballooning).
- Zero "voxel rash / staircase speckle": 3D morphological surface cleanup removes
  isolated 1-voxel pimples and pinholes; AO triggers only on deep crevices + wide
  anatomical pockets; softer 20-deg Cycles KeySun + balanced bounce fill + AgX Base Contrast.

Usage:
    blender -b --python tools/blender/hero_v4_sculpt.py -- <out_dir> [--samples=40] [--underwear=1]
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


# Rich warm peach-bronze skin matching Figure A's heroic gallery tone
COL_SKIN_BASE   = hex_to_lin("#d7976f")
COL_SKIN_BLUSH  = hex_to_lin("#cb8564")
COL_SKIN_MOUTH  = hex_to_lin("#b27358")
COL_SKIN_NAIL   = hex_to_lin("#e4b998")

# Deep-set realistic shadowed human eyes (compact warm-dark eyes under brow)
COL_EYE_SOCKET  = hex_to_lin("#a26a4c")
COL_EYE_DARK    = hex_to_lin("#2b180e")
COL_BROW        = hex_to_lin("#3a2010")

# Rich cohesive dark chestnut-brown hair matching Figure A's full medieval cut
COL_HAIR_ROOT   = hex_to_lin("#2c170b")
COL_HAIR_BASE   = hex_to_lin("#3f2312")
COL_HAIR_MID    = hex_to_lin("#4f2d17")
COL_HAIR_HIGH   = hex_to_lin("#5e371d")

# Tailored khaki-linen shorts & clean olive-taupe waistband (Figure A!)
COL_SHORT_LIGHT = hex_to_lin("#ccc096")
COL_SHORT_BASE  = hex_to_lin("#beb084")
COL_SHORT_FOLD  = hex_to_lin("#a6986f")
COL_SHORT_TRIM  = hex_to_lin("#8e805b")
COL_BAND_BASE   = hex_to_lin("#726348")
COL_BAND_EDGE   = hex_to_lin("#5d503a")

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


def sd_box(x, y, z, cx, cy, cz, sx, sy, sz, r=0.8):
    dx = np.abs(x - cx) - sx + r
    dy = np.abs(y - cy) - sy + r
    dz = np.abs(z - cz) - sz + r
    qx = np.maximum(dx, 0.0)
    qy = np.maximum(dy, 0.0)
    qz = np.maximum(dz, 0.0)
    return np.sqrt(qx * qx + qy * qy + qz * qz) + np.minimum(np.maximum(dx, np.maximum(dy, dz)), 0.0) - r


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


def face_neighbor_count(mask):
    """Count 6-connected face neighbors for every cell in a 3D boolean grid."""
    p = np.pad(mask.astype(np.uint8), 1, mode="constant", constant_values=0)
    return (
        p[2:, 1:-1, 1:-1] + p[:-2, 1:-1, 1:-1]
        + p[1:-1, 2:, 1:-1] + p[1:-1, :-2, 1:-1]
        + p[1:-1, 1:-1, 2:] + p[1:-1, 1:-1, :-2]
    )


def clean_voxel_surface(mask, protect_mask=None, passes=2):
    """Remove isolated 1-voxel staircase pimples (<=2 face neighbors) and fill
    1-voxel pinholes (>=5 face neighbors) outside delicate protected features."""
    out = mask.copy()
    for _ in range(passes):
        fn = face_neighbor_count(out)
        # Strip isolated protruding 1-voxel spurs
        kill = out & (fn <= 2)
        if protect_mask is not None:
            kill &= (~protect_mask)
        out[kill] = False
        # Fill 1-voxel surface pinholes
        fn2 = face_neighbor_count(out)
        fill = (~out) & (fn2 >= 5)
        if protect_mask is not None:
            fill &= (~protect_mask)
        out[fill] = True
    return out


# -----------------------------------------------------------------------------
# Anatomical Landmarks (Canonical Space: Z=0 sole, Z=190.0 hair crown)
# Lean athletic male (~7.2 heads tall, crisp V-taper, parallel feet!)
# -----------------------------------------------------------------------------

LANDMARKS = {
    "sole_z": 0.0,
    "ankle_l": (-9.2, -0.8, 9.5),
    "ankle_r": (9.2, -0.8, 9.5),
    "knee_l": (-9.2, 0.8, 53.5),
    "knee_r": (9.2, 0.8, 53.5),
    "hip_l": (-8.8, -0.2, 95.5),
    "hip_r": (8.8, -0.2, 95.5),
    "pelvis_center": (0.0, -0.4, 97.5),
    "waist_center": (0.0, 0.2, 113.0),
    "navel": (0.0, 9.6, 112.0),
    "chest_center": (0.0, 0.4, 136.5),
    "sternum_amulet": (0.0, 12.2, 144.0),
    "clavicle_notch": (0.0, 7.6, 150.5),
    "shoulder_l": (-21.8, -1.0, 146.0),
    "shoulder_r": (21.8, -1.0, 146.0),
    "elbow_l": (-27.8, -2.2, 117.0),
    "elbow_r": (27.8, -2.2, 117.0),
    "wrist_l": (-28.0, 3.6, 92.5),
    "wrist_r": (28.0, 3.6, 92.5),
    "ring_finger_l": (-27.0, 3.2, 79.0),
    "ring_finger_r": (27.0, 3.2, 79.0),
    "neck_base": (0.0, 0.3, 151.5),
    "neck_top": (0.0, 1.2, 162.0),
    "ear_l": (-10.6, 0.2, 173.2),
    "ear_r": (10.6, 0.2, 173.2),
    "brow_circlet": (0.0, 10.6, 179.6),
    "head_center": (0.0, 1.2, 175.5),
    "crown": (0.0, 0.2, 190.0),
}


# -----------------------------------------------------------------------------
# Hero V4 Lean Chiseled Anatomy Builder
# -----------------------------------------------------------------------------

def build_hero_voxels(scale=1.0, underwear=True):
    """Evaluate the lean, chiseled, grid-aligned Hero V4 anatomy on a 1:1:1 voxel grid."""
    gx0, gx1 = int(math.floor(-38 * scale)), int(math.ceil(38 * scale)) + 1
    gy0, gy1 = int(math.floor(-20 * scale)), int(math.ceil(24 * scale)) + 1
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
    # 1. LEAN HEROIC V-TAPER TORSO & PELVIS (Broad chest/lats -> narrow waist!)
    # =========================================================================
    # Broad athletic upper ribcage with fuller chest/back profile depth (Figure A V-taper!)
    d_ribcage = sd_ellipsoid(x, y, z, 0.0, -0.3, 137.5, 16.4, 12.6, 17.4)
    # Crisp sweeping latissimus dorsi V-taper (narrow at waist, flaring boldly under armpits!)
    d_lats = sd_elliptic_capsule(
        ax, y, z,
        9.0, -2.0, 114.0,
        16.2, -2.5, 141.5,
        4.5, 4.3, 6.9, 6.2,
    )
    # Lean tapered abdomen & waist (keeps crisp V-taper & flat stomach!)
    d_abdomen = sd_elliptic_capsule(
        x, y, z,
        0.0, -0.1, 103.0,
        0.0,  0.3, 127.0,
        11.8, 8.3, 14.0, 9.4,
    )
    # Lean sculpted external obliques (strictly inside ribcage width)
    d_obliques = sd_tapered_capsule(ax, y, z, 11.0, 0.3, 123.0, 11.2, 0.1, 104.5, 2.9, 3.2)

    # Subtle serratus ribs along lower lateral ribcage
    d_serr1 = sd_ellipsoid(ax, y, z, 12.8, 3.8, 128.0, 2.3, 1.9, 1.45)
    d_serr2 = sd_ellipsoid(ax, y, z, 12.4, 3.9, 124.2, 2.2, 1.8, 1.40)
    d_serratus = smin(d_serr1, d_serr2, k=1.2)

    # Lean athletic pelvis & fuller athletic glutes (strong side profile!)
    d_pelvis = sd_ellipsoid(x, y, z, 0.0, -0.5, 97.5, 14.2, 9.8, 10.4)
    d_glute = sd_ellipsoid(ax, y, z, 7.1, -5.8, 93.8, 7.3, 7.4, 8.9)

    # Pectoralis major — broad, fuller flat-fronted masculine chest slabs (Figure A!)
    d_pec_main = sd_box(ax, y, z, 8.2, 8.8, 139.0, 6.8, 4.8, 5.2, r=2.0)
    d_pec_tail = sd_tapered_capsule(ax, y, z, 13.0, 7.6, 141.5, 20.4, 2.4, 144.4, 4.5, 3.7)
    d_pecs = smin(d_pec_main, d_pec_tail, k=2.4)
    # Crisp lower pectoral shelf & gentle sternal cleavage
    d_pec_under = sd_capsule(ax, y, z, 1.8, 14.2, 132.4, 14.8, 10.8, 133.4, 1.65)
    d_sternum_cut = sd_capsule(x, y, z, 0.0, 14.4, 144.8, 0.0, 14.2, 132.6, 1.55)

    # Clavicles & sturdy warrior trapezius slope into broad deltoids
    d_clavicle = sd_tapered_capsule(ax, y, z, 2.6, 7.8, 150.0, 19.6, 0.0, 148.6, 2.1, 2.3)
    d_trap_upper = sd_tapered_capsule(ax, y, z, 4.8, -2.0, 158.2, 19.8, -2.2, 148.2, 4.2, 4.8)
    d_trap_mid = sd_ellipsoid(ax, y, z, 6.6, -7.6, 139.5, 6.6, 4.2, 9.0)
    d_traps = smin(d_trap_upper, d_trap_mid, k=2.8)

    # Lean athletic back (scapulae, erector spinae, subtle natural spinal furrow)
    d_scapula = sd_ellipsoid(ax, y, z, 9.0, -8.2, 138.8, 5.6, 4.0, 7.4)
    d_erector = sd_tapered_capsule(ax, y, z, 3.9, -7.2, 131.0, 3.5, -5.8, 105.0, 3.5, 3.0)
    d_spine_groove = sd_capsule(x, y, z, 0.0, -11.6, 146.0, 0.0, -8.7, 105.0, 1.5)

    # Lean, sculpted 6-pack abs (smooth flat broad masculine pads — zero stray top bumps!)
    d_ab1 = sd_box(ax, y, z, 4.1, 8.6, 126.4, 3.2, 1.9, 2.7, r=1.4)
    d_ab2 = sd_box(ax, y, z, 4.1, 8.8, 119.4, 3.2, 2.1, 2.7, r=1.4)
    d_ab3 = sd_box(ax, y, z, 3.8, 8.5, 112.0, 3.0, 2.0, 3.0, r=1.4)
    d_ab_low = sd_ellipsoid(x, y, z, 0.0, 7.8, 104.8, 6.4, 2.5, 4.0)
    d_abs = smin(smin(d_ab1, d_ab2, k=1.6), smin(d_ab3, d_ab_low, k=1.8), k=1.6)
    d_linea = sd_capsule(x, y, z, 0.0, 11.2, 130.5, 0.0, 10.8, 106.5, 1.25)
    d_ab_g1 = sd_capsule(ax, y, z, 0.5, 11.2, 123.0, 7.2, 9.8, 123.2, 1.05)
    d_ab_g2 = sd_capsule(ax, y, z, 0.5, 11.2, 115.8, 7.0, 9.8, 116.0, 1.05)
    d_navel = sd_sphere(x, y, z, 0.0, 10.7, 112.2, 1.25)
    d_semilunaris = sd_capsule(ax, y, z, 8.3, 8.8, 128.0, 7.5, 8.8, 108.0, 1.2)

    # Tight, chiseled smin radii (1.8-2.8, zero marshmallow bloat!)
    d_torso = smin(d_ribcage, d_abdomen, k=2.8)
    d_torso = smin(d_torso, d_lats, k=2.6)
    d_torso = smin(d_torso, d_obliques, k=2.2)
    d_torso = smin(d_torso, d_serratus, k=1.8)
    d_torso = smin(d_torso, d_pelvis, k=2.6)
    d_torso = smin(d_torso, d_glute, k=2.6)
    d_torso = smin(d_torso, d_pecs, k=2.4)
    d_torso = smax(d_torso, -d_pec_under, k=1.0)
    d_torso = smax(d_torso, -d_sternum_cut, k=0.9)
    d_torso = smin(d_torso, d_abs, k=1.8)
    d_torso = smax(d_torso, -d_linea, k=0.8)
    d_torso = smax(d_torso, -d_ab_g1, k=0.8)
    d_torso = smax(d_torso, -d_ab_g2, k=0.8)
    d_torso = smax(d_torso, -d_semilunaris, k=0.9)
    d_torso = smax(d_torso, -d_navel, k=0.5)
    d_torso = smin(d_torso, d_clavicle, k=2.4)
    d_torso = smin(d_torso, d_traps, k=2.6)
    d_torso = smin(d_torso, d_scapula, k=2.0)
    d_torso = smin(d_torso, d_erector, k=2.0)
    d_torso = smax(d_torso, -d_spine_groove, k=1.2)

    # =========================================================================
    # 2. STURDY WARRIOR NECK (Clean forward cervical line + subtle SCM V-muscles)
    # =========================================================================
    d_neck_core = sd_tapered_capsule(x, y, z, 0.0, -0.2, 149.5, 0.0, 1.2, 164.0, 6.3, 5.7)
    d_scm = sd_tapered_capsule(ax, y, z, 5.2, -0.2, 163.5, 1.8, 6.2, 150.8, 1.9, 1.7)
    d_nape = sd_tapered_capsule(ax, y, z, 3.2, -3.5, 164.0, 3.7, -4.1, 151.0, 2.4, 3.0)
    d_neck = smin(d_neck_core, d_scm, k=1.8)
    d_neck = smin(d_neck, d_nape, k=2.0)

    # =========================================================================
    # 3. CRISP, GRID-ALIGNED, PLANAR ASARO MALE FACE (0-deg alignment!)
    #    Every feature is >= 1.2 voxels for razor-clean symmetry & readability
    #    even at full-body distance — matching Figure A!
    #    Chin ~163, Mouth ~167.2, Nose tip ~171.2, Eyes ~175.0, Brow ~178.0, Hairline ~181.5
    # =========================================================================
    # Full skull cranium & clean planar forehead (3.5+ vox open forehead above brows!)
    d_cranium = sd_ellipsoid(x, y, z, 0.0, -0.4, 178.2, 9.8, 11.4, 11.0)
    d_forehead = sd_box(x, y, z, 0.0, 5.6, 180.6, 7.8, 4.8, 4.6, r=2.2)

    # Clean planar cheeks & strong zygomatic cheekbones (flat front/side planes -> zero pitting!)
    d_face_block = sd_box(x, y, z, 0.0, 4.6, 172.2, 7.6, 5.6, 6.2, r=2.8)
    d_cheekbone = sd_box(ax, y, z, 6.2, 7.2, 172.8, 2.4, 2.4, 2.0, r=1.2)

    # Bold overhanging brow ridge (projects cleanly ~1.8 vox over deep eye orbits!)
    d_brow_ridge = sd_box(x, y, z, 0.0, 9.2, 178.0, 7.2, 2.0, 1.4, r=0.9)
    # Deep clean orbital eye sockets (2.5 vox deep -> unmistakable Figure A eyes!)
    d_orbit = sd_box(ax, y, z, 4.1, 10.6, 175.1, 2.5, 2.4, 1.5, r=0.9)

    # Strong chiseled male jawline tapering cleanly to a crisp chin
    d_jaw_ramus = sd_tapered_capsule(ax, y, z, 8.0, 0.6, 173.5, 6.8, 3.0, 166.5, 2.6, 2.4)
    d_jaw_body = sd_tapered_capsule(ax, y, z, 6.8, 3.0, 166.5, 2.4, 8.8, 164.0, 2.6, 2.3)
    d_chin = sd_box(x, y, z, 0.0, 8.4, 164.5, 3.0, 2.6, 2.2, r=1.2)

    # Iconic crisp vertical male nose bridge (2+ vox wide, projects ~2.8 vox proud of cheeks!)
    d_nose_bridge = sd_box(x, y, z, 0.0, 10.4, 173.8, 1.35, 2.1, 3.4, r=0.6)
    d_nose_lower = sd_tapered_capsule(x, y, z, 0.0, 10.8, 176.2, 0.0, 12.8, 171.0, 1.3, 1.55)
    d_nostril_wing = sd_ellipsoid(ax, y, z, 1.9, 11.2, 170.8, 1.35, 1.25, 1.0)
    d_nose = smin(smin(d_nose_bridge, d_nose_lower, k=0.7), d_nostril_wing, k=0.7)

    # Clean mouth barrel + continuous sculpted shadow crease (zero center tooth gap!)
    d_muzzle = sd_ellipsoid(x, y, z, 0.0, 8.4, 167.8, 4.8, 3.2, 2.8)
    d_mouth_cut = sd_capsule(ax, y, z, 0.0, 11.5, 167.4, 2.7, 10.9, 167.4, 1.0)

    # Sculpted ears (brow to nose-base, cleanly recessed concha)
    d_ear_outer = sd_ellipsoid(ax, y, z, 10.1, 0.1, 173.8, 1.6, 2.6, 3.8)
    d_ear_concha = sd_ellipsoid(ax, y, z, 11.2, 0.6, 173.8, 1.15, 1.3, 1.9)
    d_ear = smax(d_ear_outer, -d_ear_concha, k=0.5)

    # Assemble clean planar face
    d_head = smin(d_cranium, d_forehead, k=2.0)
    d_head = smin(d_head, d_face_block, k=2.2)
    d_head = smin(d_head, d_cheekbone, k=1.4)
    d_head = smin(d_head, d_jaw_ramus, k=2.0)
    d_head = smin(d_head, d_jaw_body, k=2.0)
    d_head = smin(d_head, d_chin, k=1.6)
    d_head = smin(d_head, d_muzzle, k=1.8)
    d_head = smax(d_head, -d_orbit, k=0.8)
    d_head = smin(d_head, d_brow_ridge, k=1.0)
    d_head = smin(d_head, d_nose, k=0.8)
    d_head = smax(d_head, -d_mouth_cut, k=0.5)
    d_head = smin(d_head, d_ear, k=0.8)

    # Recessed eyeball surface nested cleanly inside orbital socket
    d_eyeball = sd_sphere(ax, y, z, 4.1, 8.9, 175.0, 1.75)
    d_head_full = np.minimum(d_head, d_eyeball)

    # =========================================================================
    # 4. FULL MEDIEVAL CHESTNUT HAIR DOME (Figure A's fuller rounded cut,
    #    hugging the back of the skull cleanly down to occipital base — NO buzzcut,
    #    NO receding temples, NO mullet spike, ~2.5-3 vox clean forehead above brows!)
    # =========================================================================
    d_hair_cap = sd_ellipsoid(x, y, z, 0.0, -0.5, 180.0, 12.3, 13.7, 11.9)
    # Full continuous hairline framing forehead & temples cleanly (zero 1-vox forehead notch!)
    hairline_y = 8.9 - 0.042 * (x * x)
    d_hair_face_cut = y - hairline_y
    # Hugs back of skull smoothly down to z=169.5 (matches Figure A's full back hair!)
    d_hair_low_cut = (169.5 + 0.62 * np.maximum(y + 5.0, 0.0)) - z
    d_hair = smax(d_hair_cap, d_hair_face_cut, k=1.5)
    d_hair = smax(d_hair, d_hair_low_cut, k=1.5)

    # Full rounded dome + continuous soft frontal fringe above the forehead
    locks = [
        (-5.6,  3.2, 187.2,  5.2,  1.0, 187.8, 3.7, 3.3),
        (-2.2,  6.5, 186.0,  6.5,  4.0, 186.4, 3.3, 2.9),
        (-7.2,  0.0, 186.2,  3.6, -4.4, 187.2, 3.8, 3.3),
        ( 1.2, -2.4, 187.0,  7.6, -6.2, 184.4, 3.6, 3.0),
        # Continuous soft frontal fringe (~2.5-3 vox above brows, zero forehead notches!)
        (-5.2,  9.2, 184.2, -8.2,  7.4, 180.8, 2.3, 1.75),
        (-2.2, 10.3, 184.4, -4.6,  9.8, 181.2, 2.2, 1.65),
        ( 0.0, 10.5, 184.4,  2.8, 10.0, 181.3, 2.2, 1.65),
        ( 4.0,  9.5, 184.2,  8.0,  7.4, 180.8, 2.3, 1.75),
        # Full side hair & neat sideburns framing ears
        (-10.6, 3.4, 181.2, -10.2, 3.6, 172.0, 2.3, 1.5),
        ( 10.6, 3.4, 181.2,  10.2, 3.6, 172.0, 2.3, 1.5),
    ]
    for a1, a2, a3, b1, b2, b3, ra, rb in locks:
        d_hair = smin(d_hair, sd_tapered_capsule(x, y, z, a1, a2, a3, b1, b2, b3, ra, rb), k=1.6)

    # Protect ears & forehead below z=180.0 completely
    d_ear_protect = sd_ellipsoid(ax, y, z, 10.6, 0.2, 173.6, 2.3, 3.1, 4.0)
    d_hair = smax(d_hair, -d_ear_protect, k=0.8)

    # =========================================================================
    # 5. HEROIC MUSCULAR DELTOIDS, BICEPS, FOREARMS & HANDS (Figure A mass!)
    # =========================================================================
    # Broad rounded warrior deltoids & fuller upper arms with clean air gap from waist!
    d_delt_lat = sd_ellipsoid(ax, y, z, 24.5, -1.0, 144.2, 8.0, 7.8, 8.8)
    d_delt_ant = sd_ellipsoid(ax, y, z, 22.1, 2.6, 143.8, 6.2, 6.1, 6.9)
    d_delt_post = sd_ellipsoid(ax, y, z, 22.1, -4.6, 144.0, 6.2, 6.1, 6.7)
    d_delt = smin(smin(d_delt_lat, d_delt_ant, k=2.8), d_delt_post, k=2.8)

    # Fuller muscular upper arm (biceps + triceps matching Figure A's warrior arms!)
    d_uarm_core = sd_tapered_capsule(ax, y, z, 23.6, -1.0, 144.2, 28.8, -2.2, 117.0, 7.0, 6.0)
    d_bicep = sd_ellipsoid(ax, y, z, 26.7, 1.6, 130.5, 5.8, 6.4, 9.2)
    d_tricep = sd_ellipsoid(ax, y, z, 27.5, -4.5, 131.5, 5.7, 6.0, 9.0)
    d_uarm = smin(d_uarm_core, smin(d_bicep, d_tricep, k=2.4), k=2.4)
    d_uarm = smin(d_uarm, d_delt, k=2.8)

    # Strong muscular forearm tapering smoothly to wrist
    d_farm_core = sd_tapered_capsule(ax, y, z, 29.0, -2.2, 117.0, 29.0, 3.8, 92.5, 6.1, 4.3)
    d_brachio = sd_ellipsoid(ax, y, z, 29.9, 1.0, 110.5, 5.3, 5.9, 8.0)
    d_elbow_tip = sd_sphere(ax, y, z, 29.2, -4.2, 116.8, 3.6)
    d_farm = smin(smin(d_farm_core, d_brachio, k=2.4), d_elbow_tip, k=2.0)

    # Crisp strong warrior hands hanging cleanly outside hips/shorts
    d_palm = sd_elliptic_capsule(
        ax, y, z,
        29.1, 4.0, 92.4,
        29.4, 5.0, 84.4,
        3.4, 5.0, 3.2, 5.3,
    )
    d_thenar = sd_ellipsoid(ax, y, z, 27.5, 7.4, 87.8, 2.7, 3.0, 3.5)
    d_thumb_1 = sd_tapered_capsule(ax, y, z, 27.1, 8.2, 87.4, 25.6, 9.8, 83.2, 1.95, 1.65)
    d_thumb_2 = sd_tapered_capsule(ax, y, z, 25.6, 9.8, 83.2, 25.0, 9.4, 79.8, 1.65, 1.32)

    finger_specs = [
        (7.8, 3.8, 2.6, 2.0, 1.36, 2.3),
        (5.4, 4.2, 2.9, 2.2, 1.40, 2.6),
        (3.0, 3.8, 2.6, 2.0, 1.32, 2.7),
        (0.7, 3.0, 2.1, 1.7, 1.18, 2.6),
    ]
    d_fingers = np.full_like(x, 1e3)
    for yk, lp, lm, ld, rb, curl in finger_specs:
        x0, y0, z0 = 29.4, yk, 84.4
        x1, y1, z1 = 29.1 - 0.30 * curl, yk + 0.3, 84.4 - lp
        x2, y2, z2 = 28.2 - 0.85 * curl, yk + 0.2, 84.4 - lp - lm
        x3, y3, z3 = 26.9 - 1.50 * curl, yk + 0.0, 84.4 - lp - lm - ld
        f1 = sd_tapered_capsule(ax, y, z, x0, y0, z0, x1, y1, z1, rb, rb * 0.90)
        f2 = sd_tapered_capsule(ax, y, z, x1, y1, z1, x2, y2, z2, rb * 0.88, rb * 0.78)
        f3 = sd_tapered_capsule(ax, y, z, x2, y2, z2, x3, y3, z3, rb * 0.76, rb * 0.65)
        df = smin(smin(f1, f2, k=0.45), f3, k=0.4)
        d_fingers = np.minimum(d_fingers, df)

    d_hand = smin(d_palm, d_thenar, k=1.6)
    d_hand = smin(d_hand, smin(d_thumb_1, d_thumb_2, k=0.6), k=1.1)
    d_hand = smin(d_hand, d_fingers, k=0.8)

    d_arm = smin(smin(d_uarm, d_farm, k=2.2), d_hand, k=1.4)

    # =========================================================================
    # 6. STRONG ATHLETIC LEGS, SCULPTED CALVES & PARALLEL 5-TOE FEET!
    #    Vertical column: hip_x=9.0 -> knee_x=9.4 -> ankle_x=9.4 (NO splay!)
    #    Feet strictly parallel (ang=0 -> razor-clean grid-aligned 5 toes!)
    # =========================================================================
    leg_y_shift = np.where(x >= 0.0, 1.0, -1.0) * np.clip((96.0 - z) / 86.0, 0.0, 1.0)
    ly = y - leg_y_shift

    # Muscular warrior thighs (full athletic quads & hamstrings, clean inner-thigh gap!)
    d_thigh_core = sd_tapered_capsule(ax, ly, z, 9.0, -0.2, 96.0, 9.4, 0.7, 53.5, 9.4, 7.1)
    d_rectus = sd_ellipsoid(ax, ly, z, 9.4, 4.7, 75.0, 6.0, 6.7, 16.2)
    d_vast_lat = sd_ellipsoid(ax, ly, z, 13.7, 0.2, 76.5, 5.5, 6.7, 15.8)
    d_vast_med = sd_ellipsoid(ax, ly, z, 6.6, 3.3, 62.5, 4.3, 4.9, 8.4)
    d_hamstring = sd_ellipsoid(ax, ly, z, 9.2, -5.2, 75.0, 6.3, 5.9, 15.8)
    d_thigh = smin(d_thigh_core, smin(d_rectus, d_vast_lat, k=2.8), k=2.6)
    d_thigh = smin(d_thigh, smin(d_vast_med, d_hamstring, k=2.6), k=2.4)

    # Sculpted athletic knee
    d_patella = sd_ellipsoid(ax, ly, z, 9.4, 5.4, 54.4, 3.6, 2.9, 3.9)
    d_knee_tendon = sd_tapered_capsule(ax, ly, z, 9.4, 5.1, 52.0, 9.4, 4.2, 46.5, 2.4, 2.2)
    d_knee_back = sd_ellipsoid(ax, ly, z, 9.4, -6.5, 53.0, 2.5, 2.0, 3.0)

    # Well-proportioned athletic calves (strong sculpted gastrocnemius, smooth soleus taper!)
    d_shin_core = sd_tapered_capsule(ax, ly, z, 9.4, 0.6, 53.0, 9.4, -0.8, 9.5, 6.1, 4.2)
    d_calf_med = sd_ellipsoid(ax, ly, z, 7.9, -4.2, 37.5, 4.0, 4.8, 10.0)
    d_calf_lat = sd_ellipsoid(ax, ly, z, 11.3, -4.0, 39.5, 3.9, 4.7, 9.5)
    d_soleus = sd_tapered_capsule(ax, ly, z, 9.4, -3.4, 34.0, 9.4, -3.0, 15.0, 4.4, 2.6)
    d_achilles = sd_tapered_capsule(ax, ly, z, 9.4, -3.2, 22.0, 9.4, -3.4, 7.5, 2.5, 2.0)
    d_tibia = sd_tapered_capsule(ax, ly, z, 9.3, 3.4, 48.0, 9.4, 1.2, 12.5, 2.8, 2.0)
    d_mal_in = sd_sphere(ax, ly, z, 6.8, -0.6, 10.8, 1.9)
    d_mal_out = sd_sphere(ax, ly, z, 12.1, -1.2, 9.2, 1.85)

    d_shin = smin(d_shin_core, smin(d_calf_med, d_calf_lat, k=1.8), k=2.0)
    d_shin = smin(d_shin, d_soleus, k=2.0)
    d_shin = smin(d_shin, d_achilles, k=1.8)
    d_shin = smin(d_shin, d_tibia, k=1.8)
    d_shin = smin(d_shin, smin(d_mal_in, d_mal_out, k=0.9), k=1.2)

    # STRICTLY PARALLEL GRID-ALIGNED FEET (ang=0 -> zero duck-foot / pigeon-toe!)
    fx, fy = ax, ly
    d_heel = sd_ellipsoid(fx, fy, z, 9.2, -3.0, 3.6, 3.5, 3.9, 3.6)
    d_midfoot = sd_tapered_capsule(fx, fy, z, 9.2, -1.2, 4.2, 9.2, 9.2, 2.8, 3.8, 4.3)
    d_instep = sd_tapered_capsule(fx, fy, z, 9.2, 0.5, 7.6, 9.2, 8.8, 3.6, 3.5, 3.0)
    d_forefoot = sd_ellipsoid(fx, fy, z, 9.2, 10.0, 2.5, 4.5, 4.6, 2.5)
    d_arch_cut = sd_ellipsoid(fx, fy, z, 6.0, 3.8, 0.2, 2.6, 4.4, 1.7)

    # 5 razor-clean axis-aligned parallel toes (exact integer column alignment!)
    toe_specs = [
        ( 5.8, 11.2, 17.6, 1.32),  # Big toe (hallux)
        ( 8.0, 11.6, 17.5, 0.96),  # 2nd toe
        ( 9.7, 11.4, 16.5, 0.88),  # 3rd toe
        (11.3, 10.8, 15.2, 0.82),  # 4th toe
        (12.8, 10.0, 13.8, 0.74),  # Little toe
    ]
    d_toes = np.full_like(x, 1e3)
    for tx, ty0, ty1, tr in toe_specs:
        dt = sd_tapered_capsule(fx, fy, z, tx, ty0, tr * 1.15, tx, ty1, tr * 0.96, tr * 1.02, tr * 0.86)
        d_toes = np.minimum(d_toes, dt)

    d_foot = smin(d_heel, d_midfoot, k=1.8)
    d_foot = smin(d_foot, d_instep, k=1.8)
    d_foot = smin(d_foot, d_forefoot, k=1.6)
    d_foot = smax(d_foot, -d_arch_cut, k=0.8)
    d_foot = smin(d_foot, d_toes, k=0.45)
    d_foot = np.maximum(d_foot, -z + 0.05)

    d_leg = smin(d_thigh, smin(d_patella, d_knee_tendon, k=1.4), k=1.8)
    d_leg = smax(d_leg, -d_knee_back, k=1.0)
    d_leg = smin(d_leg, d_shin, k=2.2)
    d_leg = smin(d_leg, d_foot, k=1.6)

    # =========================================================================
    # 7. FULL SKIN BODY UNION
    # =========================================================================
    d_core_legs = smin(d_torso, d_leg, k=2.8)
    d_body = smin(d_core_legs, d_neck, k=2.4)
    d_body = smin(d_body, d_head_full, k=2.0)
    d_body = smin(d_body, d_arm, k=2.4)
    d_body = np.maximum(d_body, -z + 0.05)

    # =========================================================================
    # 8. TAILORED LEAN KHAKI LINEN SHORTS (Flat horizontal waistband & hem!)
    # =========================================================================
    if underwear:
        waist_top = 103.5  # Strictly flat horizontal waistband (zero jagged stair-step speckle!)
        hem_bot = 75.5     # Strictly flat horizontal tailored hem!
        # Tightly tailored hip & upper-thigh wrap (~1.3 vox outside muscular thighs/hips)
        d_hip_wrap = sd_elliptic_capsule(
            x, y, z,
            0.0, -0.5, 88.5,
            0.0, -0.1, 104.5,
            15.6, 10.9, 14.4, 10.1,
        )
        d_leg_sleeve = sd_tapered_capsule(ax, ly, z, 9.1, -0.2, 96.5, 9.3, 0.3, 74.0, 9.9, 9.3)
        d_short_smooth = smin(d_hip_wrap, d_leg_sleeve, k=2.2)
        # Subtle non-mirrored vertical fabric drape (uses signed x -> ZERO crotch Rorschach!)
        fold_amp = np.clip((waist_top - 4.0 - z) / 14.0, 0.0, 1.0)
        cloth_folds = (0.28 * np.sin(x * 0.48 + 0.6) + 0.18 * np.cos(y * 0.45 - z * 0.12)) * fold_amp
        fly_ridge = sd_capsule(x, y, z, 0.0, 10.2, 101.0, 0.0, 10.1, 89.5, 0.95)
        d_short_core = np.minimum(d_short_smooth + cloth_folds, d_core_legs - 0.95)
        d_short_core = smin(d_short_core, fly_ridge, k=1.0)
        # Clean slightly raised olive-taupe waistband
        band_mask = (z >= waist_top - 3.2) & (z <= waist_top)
        thick = np.where(band_mask, 0.45, 0.0)
        d_underwear = d_short_core - thick
        d_underwear = np.maximum(d_underwear, hem_bot - z)
        d_underwear = np.maximum(d_underwear, z - waist_top)
        d_underwear = np.maximum(d_underwear, ax - 19.0)
    else:
        d_underwear = np.full_like(x, 10.0)

    # =========================================================================
    # 9. OCCUPANCY + 3D MORPHOLOGICAL SURFACE CLEANUP (Eliminates voxel pimples!)
    # =========================================================================
    skin_raw = d_body <= 0.0
    hair_raw = (d_hair <= 0.0) & (~((z < 179.8) & (y > 7.6)))
    uw_raw = (d_underwear <= 0.0) & (~hair_raw)

    # Protect delicate fine geometry (fingers, toes, nose/eyes/ears) from cleanup erosion
    protect_skin = (
        ((z < 86.0) & (ax > 22.0))         # hands & fingers
        | (z < 6.0)                         # toes & sole
        | ((z >= 169.0) & (z <= 179.0) & (y > 8.5))  # nose & eye sockets
        | ((z >= 170.0) & (z <= 178.0) & (ax > 9.2)) # ears
    )
    skin_occ = clean_voxel_surface(skin_raw, protect_mask=protect_skin, passes=2)
    hair_occ = clean_voxel_surface(hair_raw, protect_mask=None, passes=1)
    uw_occ = clean_voxel_surface(uw_raw, protect_mask=None, passes=2) if underwear else uw_raw

    occ = skin_occ | hair_occ | uw_occ
    mats = np.zeros(occ.shape, dtype=np.uint8)
    parts = np.zeros(occ.shape, dtype=np.uint8)
    colors = np.zeros(occ.shape + (3,), dtype=np.float32)

    ix = np.round(X).astype(np.int64)
    iy = np.round(Y).astype(np.int64)
    iz = np.round(Z).astype(np.int64)
    rnd = hash3(ix, iy, iz)

    # --- SKIN base (clean smooth Figure A peach-bronze — minimal noise!) ---
    mats[skin_occ] = MAT_SKIN
    jitter = (rnd - 0.5) * 0.012
    colors[skin_occ] = COL_SKIN_BASE[None, :] * (1.0 + jitter[skin_occ, None])

    # Very subtle anatomical warmth at cheeks, ears, knees, elbows
    blush_cheek = np.exp(-(((ax - 5.4) / 3.8) ** 2 + ((y - 9.0) / 3.4) ** 2 + ((z - 172.0) / 3.0) ** 2))
    blush_ear = np.exp(-(((ax - 10.2) / 2.2) ** 2 + ((y - 0.1) / 3.2) ** 2 + ((z - 173.8) / 3.8) ** 2))
    blush_knee = np.exp(-(((ax - 9.2) / 3.6) ** 2 + ((ly - 4.8) / 3.4) ** 2 + ((z - 54.4) / 4.0) ** 2))
    blush_w = np.clip(0.18 * blush_cheek + 0.22 * blush_ear + 0.10 * blush_knee, 0.0, 0.24)
    colors[skin_occ] = (
        colors[skin_occ] * (1.0 - blush_w[skin_occ, None])
        + COL_SKIN_BLUSH[None, :] * blush_w[skin_occ, None]
    )

    # Subtle sculpted mouth crease tint ONLY inside crease (NO painted pink rectangle!)
    mouth_crease_col = skin_occ & (ax <= 2.4) & (y > 9.8) & (np.abs(z - 167.35) <= 0.55)
    colors[mouth_crease_col] = COL_SKIN_MOUTH

    # Crisp deep-set shadowed eyes (Figure A style: warm orbital shadow + compact dark iris,
    # ZERO stray white sclera pixels!)
    socket_shade = skin_occ & (ax >= 2.0) & (ax <= 6.4) & (y > 8.0) & (z >= 173.8) & (z <= 176.8)
    colors[socket_shade] = colors[socket_shade] * 0.80 + COL_EYE_SOCKET[None, :] * 0.20

    eye_dark = skin_occ & (ax >= 3.2) & (ax <= 5.0) & (y > 8.0) & (z >= 174.5) & (z <= 175.6)
    colors[eye_dark] = COL_EYE_DARK
    mats[eye_dark] = MAT_EYE

    # Clean bold masculine dark-brown eyebrows sitting cleanly on the overhanging brow ridge
    brow_z = 178.1 + 0.18 * np.sin((ax - 1.8) * 0.55) - 0.14 * np.maximum(ax - 5.2, 0.0)
    brow_mask = skin_occ & (ax >= 1.7) & (ax <= 6.8) & (y > 8.2) & (np.abs(z - brow_z) <= 0.85)
    colors[brow_mask] = COL_BROW
    mats[brow_mask] = MAT_HAIR

    # Subtle big-toe nail
    toenail_mask = skin_occ & (z >= 1.6) & (z <= 3.2) & (fy > 16.0) & (fx < 7.0)
    colors[toenail_mask] = COL_SKIN_NAIL

    # --- HAIR (cohesive warm chestnut dome, clean layered tones, minimal noise!) ---
    mats[hair_occ] = MAT_HAIR
    strand = np.sin(x * 0.72 - y * 0.48 + z * 0.30) * 0.5 + 0.5
    crown_h = np.clip((z - 174.0) / 16.0, 0.0, 1.0)
    h_val = 0.52 * crown_h + 0.42 * strand + 0.06 * rnd
    h_col = np.where(
        h_val[..., None] > 0.74,
        COL_HAIR_HIGH,
        np.where(
            h_val[..., None] > 0.46,
            COL_HAIR_MID,
            np.where(h_val[..., None] > 0.20, COL_HAIR_BASE, COL_HAIR_ROOT),
        ),
    )
    colors[hair_occ] = h_col[hair_occ]

    # --- UNDERWEAR (clean tailored khaki linen + flat smooth olive-taupe waistband) ---
    if underwear:
        mats[uw_occ] = MAT_LINEN
        waist_top = 103.5
        is_band = uw_occ & (z >= waist_top - 3.2)
        is_hem = uw_occ & (~is_band) & (z <= 76.6)
        is_fly = uw_occ & (~is_band) & (np.abs(x) <= 0.75) & (y > 7.5) & (z >= 89.5)
        weave = ((ix + iz) & 1) * 0.015 + (rnd - 0.5) * 0.012
        fold_shade = np.clip(0.5 + 0.5 * np.sin(x * 0.48 + 0.6), 0.0, 1.0)
        short_col = COL_SHORT_FOLD[None, :] * (1.0 - fold_shade[..., None]) + COL_SHORT_LIGHT[None, :] * fold_shade[..., None]
        colors[uw_occ] = short_col[uw_occ] * (1.0 + weave[uw_occ, None])
        colors[is_hem] = COL_SHORT_TRIM
        colors[is_fly] = COL_SHORT_TRIM
        colors[is_band] = COL_BAND_BASE[None, :] * (1.0 + (rnd[is_band, None] - 0.5) * 0.025)
        band_edge = is_band & ((z >= waist_top - 0.9) | (z <= waist_top - 2.5))
        colors[band_edge] = COL_BAND_EDGE

    # --- BODY PART IDs (for future animation rig & modular equipment layers B-E) ---
    parts[occ & (z >= 162.0)] = 1  # head
    parts[hair_occ] = 2            # hair
    parts[occ & (z >= 151.0) & (z < 162.0) & (ax < 9.0)] = 3   # neck
    parts[occ & (z >= 104.0) & (z < 151.5) & (ax < 18.5)] = 4  # torso
    parts[occ & (z >= 91.0) & (z < 104.0) & (ax < 18.0)] = 5   # pelvis
    is_arm = occ & (ax >= 17.5) & (z >= 72.0) & (z < 154.0) & (~uw_occ)
    parts[is_arm & (z >= 117.0) & (x < 0)] = 6   # upper_arm_l
    parts[is_arm & (z >= 117.0) & (x >= 0)] = 7  # upper_arm_r
    parts[is_arm & (z >= 92.5) & (z < 117.0) & (x < 0)] = 8   # forearm_l
    parts[is_arm & (z >= 92.5) & (z < 117.0) & (x >= 0)] = 9  # forearm_r
    parts[is_arm & (z < 92.5) & (x < 0)] = 10   # hand_l
    parts[is_arm & (z < 92.5) & (x >= 0)] = 11  # hand_r
    is_leg = occ & (z < 92.0) & (ax < 18.5) & (~uw_occ)
    parts[is_leg & (z >= 53.5) & (x < 0)] = 12  # thigh_l
    parts[is_leg & (z >= 53.5) & (x >= 0)] = 13  # thigh_r
    parts[is_leg & (z >= 9.5) & (z < 53.5) & (x < 0)] = 14   # shin_l
    parts[is_leg & (z >= 9.5) & (z < 53.5) & (x >= 0)] = 15  # shin_r
    parts[is_leg & (z < 9.5) & (x < 0)] = 16    # foot_l
    parts[is_leg & (z < 9.5) & (x >= 0)] = 17   # foot_r
    if underwear:
        parts[uw_occ] = 18

    # =========================================================================
    # 10. SPECKLE-FREE ANATOMICAL AO (Deep crevices + scale-invariant wide AO!)
    #     Triggers tight AO ONLY when n3 >= 19 (true deep folds/armpits/orbits),
    #     and scales wide AO window with voxel resolution so 160/220/340 match!
    # =========================================================================
    occ_f = occ.astype(np.float32)
    n3 = box_sum_3d(occ_f, 1) - occ_f
    r_wide = max(3, int(round(4.0 * scale / 0.8377)))
    n_wide = box_sum_3d(occ_f, r_wide) - occ_f
    max_wide = float((2 * r_wide + 1) ** 3 - 1)

    ao_crevice = np.clip((n3 - 19.0) / 6.0, 0.0, 1.0)
    ao_wide = np.clip((n_wide / max_wide - 0.33) / 0.44, 0.0, 1.0)
    ao_strength = 0.06 * ao_crevice + 0.14 * ao_wide
    ao_rgb = np.stack([
        1.0 - 0.85 * ao_strength,
        1.0 - 1.02 * ao_strength,
        1.0 - 1.12 * ao_strength,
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


def calibrate_hero_height(target_height=160, underwear=True):
    """Calibrate uniform 1:1:1 voxel grid to exact target height in voxels
    (~160 vox tall ~= 20,000-23,000 surface voxels, matching Figure A's crisp cadence!)."""
    probe = build_hero_voxels(scale=1.0, underwear=underwear)
    ratio = target_height / max(probe["height_v"], 1)
    return build_hero_voxels(scale=ratio, underwear=underwear)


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
        MAT_SKIN:  ("HeroV4_Skin",  0.68, 0.00, 0.05),
        MAT_HAIR:  ("HeroV4_Hair",  0.66, 0.00, 0.00),
        MAT_EYE:   ("HeroV4_Eye",   0.35, 0.00, 0.00),
        MAT_LINEN: ("HeroV4_Linen", 0.90, 0.00, 0.00),
    }

    root = bpy.data.objects.new("HeroV4_Root", None)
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
                bsdf.inputs["Subsurface Scale"].default_value = 0.005
        nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
        mesh.materials.append(mat)

        obj = bpy.data.objects.new(mname, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = root
        objs.append(obj)

    return root, objs, vox_size, total_faces


# -----------------------------------------------------------------------------
# Clean Gallery Studio Setup (Soft 20-deg KeySun -> Zero Voxel Rash!)
# -----------------------------------------------------------------------------

def setup_studio_scene(samples=40):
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
    scene.view_settings.exposure = 0.0

    # Rich sculptural gallery studio lighting matching Figure A's warm chiaroscuro!
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.74, 0.74, 0.73, 1.0)
    bg.inputs["Strength"].default_value = 0.39

    # Matte neutral studio floor cleanly below the pedestal
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, -0.056))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    fmat = bpy.data.materials.new("StudioFloorMat")
    fmat.use_nodes = True
    bsdf = fmat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.60, 0.60, 0.59, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.96
    floor.data.materials.append(fmat)

    # Compact warm stone-taupe stepped plinth matching Figure A's display stand
    pmat_top = bpy.data.materials.new("PlinthTopMat")
    pmat_top.use_nodes = True
    pmat_top.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.40, 0.38, 0.34, 1.0)
    pmat_top.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88

    pmat_base = bpy.data.materials.new("PlinthBaseMat")
    pmat_base.use_nodes = True
    pmat_base.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.26, 0.25, 0.22, 1.0)
    pmat_base.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.90

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -0.013))
    p_top = bpy.context.active_object
    p_top.scale = (0.48, 0.50, 0.026)
    p_top.data.materials.append(pmat_top)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -0.041))
    p_base = bpy.context.active_object
    p_base.scale = (0.54, 0.56, 0.030)
    p_base.data.materials.append(pmat_base)

    # Balanced sculptural lighting (13-deg warm key + 0.48 cool fill -> rich muscle
    # planes matching Figure A without harsh 1-voxel stippling!)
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

    add_sun("KeySun", 4.0, (1.0, 0.96, 0.88), 13.0, (0.64, -0.38, -0.66))
    add_sun("FillSun", 0.28, (0.80, 0.86, 1.0), 38.0, (-0.65, -0.35, -0.55))
    add_sun("RimSun", 0.50, (0.98, 0.94, 0.88), 22.0, (-0.25, 0.85, -0.45))

    return scene


def render_camera_view(scene, out_path, cam_loc, target_loc, res=(580, 920), ortho_scale=None, lens=85.0):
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
    bpy.data.lights["Sun"].angle = math.radians(18.0)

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
    sys.path.append(os.path.dirname(__file__))
    import common as C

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
        p_board = os.path.join(out_dir, "hero_v4_showcase.png")
        C.save_rgba(board, p_board)
        print(f"saved {p_board}", flush=True)

    iso_p = os.path.join(out_dir, "iso_fig_a.png")
    if os.path.exists(ref_path) and os.path.exists(iso_p):
        ref_im = C.load_rgba(ref_path)
        rh, rw = ref_im.shape[:2]
        ref_a = ref_im[int(rh * 0.05):int(rh * 0.92), int(rw * 0.01):int(rw * 0.215)]
        ours = C.load_rgba(iso_p)
        th = ours.shape[0]
        tw = int(round(ref_a.shape[1] * (th / ref_a.shape[0])))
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
        p_comp = os.path.join(out_dir, "hero_v4_vs_fig_a.png")
        C.save_rgba(comp, p_comp)
        print(f"saved {p_comp}", flush=True)


# -----------------------------------------------------------------------------
# Main CLI Entry Point
# -----------------------------------------------------------------------------

def main():
    t0 = time.time()
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_dir = argv[0] if argv else "A:/IdleRealm/build/mockups/hero_v4"
    samples = 40
    underwear = True
    target_height = 160
    for a in argv[1:]:
        if a.startswith("--samples="):
            samples = int(a.split("=")[1])
        elif a.startswith("--underwear="):
            underwear = bool(int(a.split("=")[1]))
        elif a.startswith("--height="):
            target_height = int(a.split("=")[1])

    os.makedirs(out_dir, exist_ok=True)
    hero = calibrate_hero_height(target_height=target_height, underwear=underwear)

    part_counts = {}
    for pid, pname in PART_NAMES.items():
        if pid == 0:
            continue
        c = int((hero["parts"] == pid).sum())
        if c > 0:
            part_counts[pname] = c

    print(
        f"HeroV4 generated in {time.time() - t0:.2f}s: "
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
    with open(os.path.join(out_dir, "hero_v4_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)

    # 1. Exact Figure A Isometric Front-3/4 View (el=19.5 deg, az=34 deg)
    r_iso = 6.2
    el = math.radians(19.5)
    az_fig_a = math.radians(34.0)
    render_camera_view(
        scene,
        os.path.join(out_dir, "iso_fig_a.png"),
        (r_iso * math.cos(el) * math.sin(az_fig_a), r_iso * math.cos(el) * math.cos(az_fig_a), 0.79 + r_iso * math.sin(el)),
        (0.0, 0.0, 0.79),
        res=(580, 920),
        ortho_scale=1.94,
    )

    # 2. Front Orthographic Anatomy
    render_camera_view(
        scene,
        os.path.join(out_dir, "front.png"),
        (0.0, 6.2, 0.82),
        (0.0, 0.0, 0.82),
        res=(540, 920),
        ortho_scale=1.94,
    )

    # 3. Side Profile
    render_camera_view(
        scene,
        os.path.join(out_dir, "side.png"),
        (6.2, 0.0, 0.82),
        (0.0, 0.0, 0.82),
        res=(480, 920),
        ortho_scale=1.94,
    )

    # 4. Isometric Back-3/4
    az_back = math.radians(-144.0)
    render_camera_view(
        scene,
        os.path.join(out_dir, "iso_back.png"),
        (r_iso * math.cos(el) * math.sin(az_back), r_iso * math.cos(el) * math.cos(az_back), 0.79 + r_iso * math.sin(el)),
        (0.0, 0.0, 0.79),
        res=(580, 920),
        ortho_scale=1.94,
    )

    # 5. Face & Upper Torso Close-up
    render_camera_view(
        scene,
        os.path.join(out_dir, "closeup_face.png"),
        (0.56, 1.48, 1.54),
        (0.0, 0.02, 1.32),
        res=(580, 920),
        ortho_scale=None,
        lens=85.0,
    )

    # 6. IdleRealm A 2.0 8-Direction Game-Scale Strip
    render_ingame_8dirs(out_dir, hero, target_world_height=1.65, samples=24)

    # 7. Assemble direct Figure A comparison + 5-panel studio board
    ref_path = "A:/IdleRealm/reference_art/characters/hero_progression_reference.jpg"
    make_boards(out_dir, ref_path)
    print(f"All Hero V4 renders complete in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
