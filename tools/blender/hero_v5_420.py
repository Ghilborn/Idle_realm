"""IdleRealm Hero V5 — Ultra-High-Detail 420-Voxel-Tall Realistic Male Hero Base.

Engineered specifically for 420 voxels tall (~160k exposed surface voxels,
~0.00393 world units/voxel at 1.65u hero height — zero Android runtime/APK cost
because IdleRealm pre-renders to 2D A 2.0 sprite sheets!).

Sculptural upgrades unlocked at 420-voxel resolution (bringing it even closer
to reference_art/characters/hero_progression_reference.jpg Figure A):
- Anatomical Face (~56 voxels tall): smooth curved orbital sockets, sculpted 3D
  upper & lower eyelids, warm-brown iris + dark pupil + shaded sclera under brow
  shadow, classical straight nose with rounded tip & nostril alae (zero step cross),
  sculpted Cupid's-bow upper lip & full lower lip with soft parting line, clean
  chiseled chin & jawline, sculpted ears with helix & concha, and rich layered
  chestnut-brown hair with zero stray forehead gaps.
- Organic Heroic Musculature: smooth broad masculine pectorals sweeping seamlessly
  into 3-headed deltoids (no sharp box-plate corners), smooth clavicle-to-trap
  collar transition, organic rounded-taper 6-pack abs recessed cleanly under chest,
  serratus anterior, lats, scapulae, erector spinae, athletic biceps/triceps/forearms
  with subtle natural elbow bend, sculpted knuckles/fingers, fuller athletic quads
  with vastus medialis teardrop, natural dual-head calves tapering into Achilles,
  and strictly parallel grounded feet with 5 crisp articulated toes.
- Tailored Khaki Linen Boxer Shorts: clean flat olive-taupe waistband, crisp
  horizontal hem cuff, subtle vertical fly placket, and soft organic cloth folds.
- Full modular rig-part tagging & world-space landmarks ready for layering
  headpiece, torso, pants, gloves, boots, and jewelry (progressions B-E).

Usage:
    blender -b --python tools/blender/hero_v5_420.py -- <out_dir> [--height=420] [--samples=40] [--underwear=1]
"""

import gc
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


# Rich warm heroic bronze-peach skin matching Figure A
COL_SKIN_BASE   = hex_to_lin("#d99a72")
COL_SKIN_BLUSH  = hex_to_lin("#cc8665")
COL_SKIN_LIP_U  = hex_to_lin("#c78869")
COL_SKIN_LIP_L  = hex_to_lin("#d29373")
COL_SKIN_MOUTH  = hex_to_lin("#9e634c")
COL_SKIN_NAIL   = hex_to_lin("#e6bd9d")

# Stoic heavy-lidded eyes nested under brow shadow (NO bright startled sclera!)
COL_EYE_SOCKET  = hex_to_lin("#a26a4c")
COL_EYE_SCLERA  = hex_to_lin("#ad9682")
COL_EYE_IRIS    = hex_to_lin("#382012")
COL_EYE_PUPIL   = hex_to_lin("#190e08")
COL_EYE_LID     = hex_to_lin("#8a563c")
COL_BROW        = hex_to_lin("#442614")

# Rich layered medieval dark chestnut hair (Figure A palette)
COL_HAIR_ROOT   = hex_to_lin("#2a160a")
COL_HAIR_BASE   = hex_to_lin("#3e2211")
COL_HAIR_MID    = hex_to_lin("#4e2c16")
COL_HAIR_HIGH   = hex_to_lin("#5e371d")

# Tailored khaki-linen shorts & olive-taupe waistband (Figure A palette)
COL_SHORT_LIGHT = hex_to_lin("#cec298")
COL_SHORT_BASE  = hex_to_lin("#c0b286")
COL_SHORT_FOLD  = hex_to_lin("#a89a71")
COL_SHORT_TRIM  = hex_to_lin("#8f815c")
COL_BAND_BASE   = hex_to_lin("#726348")
COL_BAND_EDGE   = hex_to_lin("#665840")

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
# Vectorized SDF Primitives (pure float32 NumPy — memory-efficient at 420 tall)
# -----------------------------------------------------------------------------

def smin(a, b, k=1.5):
    h = np.maximum(k - np.abs(a - b), np.float32(0.0)) / np.float32(k)
    return np.minimum(a, b) - h * h * np.float32(k * 0.25)


def smax(a, b, k=1.0):
    return -smin(-a, -b, k)


def sd_sphere(x, y, z, cx, cy, cz, r):
    return np.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2) - np.float32(r)


def sd_ellipsoid(x, y, z, cx, cy, cz, rx, ry, rz):
    px = (x - cx) * np.float32(1.0 / rx)
    py = (y - cy) * np.float32(1.0 / ry)
    pz = (z - cz) * np.float32(1.0 / rz)
    k0 = np.sqrt(px * px + py * py + pz * pz)
    qx = px * np.float32(1.0 / rx)
    qy = py * np.float32(1.0 / ry)
    qz = pz * np.float32(1.0 / rz)
    k1 = np.sqrt(qx * qx + qy * qy + qz * qz) + np.float32(1e-7)
    return k0 * (k0 - np.float32(1.0)) / k1


def sd_capsule(x, y, z, ax, ay, az, bx, by, bz, r):
    pax, pay, paz = x - ax, y - ay, z - az
    bax, bay, baz = np.float32(bx - ax), np.float32(by - ay), np.float32(bz - az)
    lsq = np.float32(bax * bax + bay * bay + baz * baz + 1e-8)
    t = np.clip((pax * bax + pay * bay + paz * baz) / lsq, np.float32(0.0), np.float32(1.0))
    dx = pax - t * bax
    dy = pay - t * bay
    dz = paz - t * baz
    return np.sqrt(dx * dx + dy * dy + dz * dz) - np.float32(r)


def sd_tapered_capsule(x, y, z, ax, ay, az, bx, by, bz, ra, rb):
    pax, pay, paz = x - ax, y - ay, z - az
    bax, bay, baz = np.float32(bx - ax), np.float32(by - ay), np.float32(bz - az)
    lsq = np.float32(bax * bax + bay * bay + baz * baz + 1e-8)
    t = np.clip((pax * bax + pay * bay + paz * baz) / lsq, np.float32(0.0), np.float32(1.0))
    dx = pax - t * bax
    dy = pay - t * bay
    dz = paz - t * baz
    r = np.float32(ra) + t * np.float32(rb - ra)
    return np.sqrt(dx * dx + dy * dy + dz * dz) - r


def sd_elliptic_capsule(x, y, z, ax, ay, az, bx, by, bz, rxa, rya, rxb, ryb):
    pax, pay, paz = x - ax, y - ay, z - az
    bax, bay, baz = np.float32(bx - ax), np.float32(by - ay), np.float32(bz - az)
    lsq = np.float32(bax * bax + bay * bay + baz * baz + 1e-8)
    t = np.clip((pax * bax + pay * bay + paz * baz) / lsq, np.float32(0.0), np.float32(1.0))
    dx = pax - t * bax
    dy = pay - t * bay
    dz = paz - t * baz
    rx = np.float32(rxa) + t * np.float32(rxb - rxa)
    ry = np.float32(rya) + t * np.float32(ryb - rya)
    rm = np.minimum(rx, ry)
    nx = dx / rx
    ny = dy / ry
    nz = dz / rm
    return (np.sqrt(nx * nx + ny * ny + nz * nz) - np.float32(1.0)) * rm


def sd_box(x, y, z, cx, cy, cz, sx, sy, sz, r=0.8):
    dx = np.abs(x - cx) - np.float32(sx - r)
    dy = np.abs(y - cy) - np.float32(sy - r)
    dz = np.abs(z - cz) - np.float32(sz - r)
    qx = np.maximum(dx, np.float32(0.0))
    qy = np.maximum(dy, np.float32(0.0))
    qz = np.maximum(dz, np.float32(0.0))
    return (
        np.sqrt(qx * qx + qy * qy + qz * qz)
        + np.minimum(np.maximum(dx, np.maximum(dy, dz)), np.float32(0.0))
        - np.float32(r)
    )


def hash3(ix, iy, iz):
    h = (ix * 374761393 + iy * 668265263 + iz * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return ((h & 0xFFFF) / 65535.0).astype(np.float32)


def box_sum_3d(arr, r):
    """Exact separable O(N) 3D sliding-window sum with radius r (window 2r+1)."""
    out = arr.astype(np.float32, copy=True)
    for axis in (0, 1, 2):
        pad_cfg = [(0, 0), (0, 0), (0, 0)]
        pad_cfg[axis] = (r + 1, r)
        p = np.pad(out, pad_cfg, mode="constant", constant_values=0.0)
        cs = np.cumsum(p, axis=axis, dtype=np.float32)
        del p
        sl_hi = [slice(None)] * 3
        sl_lo = [slice(None)] * 3
        sl_hi[axis] = slice(2 * r + 1, None)
        sl_lo[axis] = slice(0, -(2 * r + 1))
        out = cs[tuple(sl_hi)] - cs[tuple(sl_lo)]
        del cs
    return out


def face_neighbor_count(mask):
    p = np.pad(mask.astype(np.uint8), 1, mode="constant", constant_values=0)
    return (
        p[2:, 1:-1, 1:-1] + p[:-2, 1:-1, 1:-1]
        + p[1:-1, 2:, 1:-1] + p[1:-1, :-2, 1:-1]
        + p[1:-1, 1:-1, 2:] + p[1:-1, 1:-1, :-2]
    )


def clean_voxel_surface(mask, protect_mask=None, passes=2):
    out = mask.copy()
    for _ in range(passes):
        fn = face_neighbor_count(out)
        kill = out & (fn <= 2)
        if protect_mask is not None:
            kill &= (~protect_mask)
        out[kill] = False
        fn2 = face_neighbor_count(out)
        fill = (~out) & (fn2 >= 5)
        if protect_mask is not None:
            fill &= (~protect_mask)
        out[fill] = True
    return out


# -----------------------------------------------------------------------------
# Anatomical Landmarks (Canonical Space: Z=0 sole, Z=192.0 hair crown)
# -----------------------------------------------------------------------------

LANDMARKS = {
    "sole_z": 0.0,
    "ankle_l": (-9.4, -0.8, 9.5),
    "ankle_r": (9.4, -0.8, 9.5),
    "knee_l": (-9.4, 0.8, 53.5),
    "knee_r": (9.4, 0.8, 53.5),
    "hip_l": (-9.0, -0.2, 95.5),
    "hip_r": (9.0, -0.2, 95.5),
    "pelvis_center": (0.0, -0.4, 97.5),
    "waist_center": (0.0, 0.2, 113.0),
    "navel": (0.0, 10.6, 112.0),
    "chest_center": (0.0, 0.4, 136.5),
    "sternum_amulet": (0.0, 13.0, 144.0),
    "clavicle_notch": (0.0, 7.8, 150.5),
    "shoulder_l": (-22.6, -1.0, 146.0),
    "shoulder_r": (22.6, -1.0, 146.0),
    "elbow_l": (-29.2, -2.6, 117.0),
    "elbow_r": (29.2, -2.6, 117.0),
    "wrist_l": (-28.4, 3.8, 92.5),
    "wrist_r": (28.4, 3.8, 92.5),
    "ring_finger_l": (-26.8, 3.2, 79.0),
    "ring_finger_r": (26.8, 3.2, 79.0),
    "neck_base": (0.0, 0.3, 151.5),
    "neck_top": (0.0, 1.2, 162.0),
    "ear_l": (-10.6, 0.2, 173.4),
    "ear_r": (10.6, 0.2, 173.4),
    "brow_circlet": (0.0, 10.8, 179.8),
    "head_center": (0.0, 1.2, 175.5),
    "crown": (0.0, 0.0, 191.5),
}


# -----------------------------------------------------------------------------
# Hero V5 Ultra-Detailed Sculpted Anatomy Builder (Calibrated to 420 Vox Tall)
# -----------------------------------------------------------------------------

def build_hero_voxels(scale=2.19, underwear=True):
    """Evaluate the high-resolution organic anatomical SDF on a 1:1:1 cubic grid.
    At scale=2.19, height ~= 420 voxels (~160k exposed surface voxels)."""
    gx0, gx1 = int(math.floor(-38 * scale)), int(math.ceil(38 * scale)) + 1
    gy0, gy1 = int(math.floor(-20 * scale)), int(math.ceil(24 * scale)) + 1
    gz0, gz1 = 0, int(math.ceil(196 * scale)) + 1

    gx = np.arange(gx0, gx1, dtype=np.float32)
    gy = np.arange(gy0, gy1, dtype=np.float32)
    gz = np.arange(gz0, gz1, dtype=np.float32)

    # Evaluate canonical 1D axes first, broadcast cleanly via meshgrid
    inv_s = np.float32(1.0 / scale)
    X, Y, Z = np.meshgrid(gx, gy, gz, indexing="ij")
    x = X * inv_s
    y = Y * inv_s
    z = Z * inv_s
    ax = np.abs(x)

    # =========================================================================
    # 1. ORGANIC HEROIC V-TAPER TORSO & PELVIS (Figure A Warrior Silhouette)
    # =========================================================================
    d_ribcage = sd_ellipsoid(x, y, z, 0.0, -0.3, 137.5, 16.5, 12.6, 17.5)
    d_lats = sd_elliptic_capsule(
        ax, y, z,
        9.0, -2.0, 114.0,
        16.4, -2.5, 141.5,
        4.6, 4.4, 7.0, 6.2,
    )
    d_abdomen = sd_elliptic_capsule(
        x, y, z,
        0.0, -0.1, 103.0,
        0.0,  0.3, 127.0,
        11.9, 8.4, 14.1, 9.5,
    )
    d_obliques = sd_tapered_capsule(ax, y, z, 11.1, 0.3, 123.0, 11.3, 0.1, 104.5, 2.9, 3.2)
    # Subtle natural serratus anterior ribs on flanks
    d_serr1 = sd_ellipsoid(ax, y, z, 12.8, 3.8, 128.0, 2.3, 1.9, 1.45)
    d_serr2 = sd_ellipsoid(ax, y, z, 12.4, 3.9, 124.2, 2.2, 1.8, 1.40)
    d_serratus = smin(d_serr1, d_serr2, k=1.3)

    d_pelvis = sd_ellipsoid(x, y, z, 0.0, -0.5, 97.5, 14.3, 9.8, 10.4)
    d_glute = sd_ellipsoid(ax, y, z, 7.1, -5.8, 93.8, 7.4, 7.5, 9.0)

    # Organic curved athletic pectorals (natural light roll-off, NO flat box-plate stickers!)
    d_pec_main = sd_ellipsoid(ax, y, z, 8.2, 7.6, 138.6, 7.6, 6.1, 5.9)
    d_pec_upper = sd_ellipsoid(ax, y, z, 7.9, 6.9, 142.8, 7.8, 5.1, 4.6)
    d_pec_tail = sd_tapered_capsule(ax, y, z, 13.0, 7.3, 141.4, 20.6, 2.4, 144.4, 4.5, 3.8)
    d_pecs = smin(smin(d_pec_main, d_pec_upper, k=3.2), d_pec_tail, k=3.2)
    # Clean pectoral lower shelf & natural sternal valley
    d_pec_under = sd_capsule(ax, y, z, 1.9, 14.0, 132.2, 14.8, 10.6, 133.2, 1.65)
    d_sternum_cut = sd_capsule(x, y, z, 0.0, 14.1, 144.2, 0.0, 14.0, 132.4, 1.55)

    # Smooth anatomical clavicles (blended seamlessly so zero triangular stair wedges!)
    d_clavicle = sd_tapered_capsule(ax, y, z, 2.6, 7.5, 149.8, 19.8, 0.0, 148.5, 2.2, 2.5)
    d_trap_upper = sd_tapered_capsule(ax, y, z, 4.8, -2.0, 158.0, 20.0, -2.2, 148.2, 4.3, 4.9)
    d_trap_mid = sd_ellipsoid(ax, y, z, 6.6, -7.6, 139.5, 6.7, 4.2, 9.0)
    d_traps = smin(d_trap_upper, d_trap_mid, k=3.2)

    d_scapula = sd_ellipsoid(ax, y, z, 9.0, -8.2, 138.8, 5.6, 4.0, 7.4)
    d_erector = sd_tapered_capsule(ax, y, z, 3.9, -7.2, 131.0, 3.5, -5.8, 105.0, 3.5, 3.0)
    d_spine_groove = sd_capsule(x, y, z, 0.0, -11.6, 146.0, 0.0, -8.7, 105.0, 1.55)

    # Organic sculpted 6-pack abs (smooth rounded-oval muscle pads — zero boxy corners at 420!)
    d_ab1 = sd_ellipsoid(ax, y, z, 3.9, 8.5, 126.4, 3.7, 2.4, 3.1)
    d_ab2 = sd_ellipsoid(ax, y, z, 3.9, 8.7, 119.5, 3.7, 2.5, 3.1)
    d_ab3 = sd_ellipsoid(ax, y, z, 3.6, 8.4, 112.2, 3.5, 2.4, 3.5)
    d_ab_low = sd_ellipsoid(x, y, z, 0.0, 7.8, 104.8, 6.5, 2.6, 4.1)
    d_abs = smin(smin(d_ab1, d_ab2, k=1.9), smin(d_ab3, d_ab_low, k=2.1), k=1.9)
    d_linea = sd_capsule(x, y, z, 0.0, 11.4, 130.5, 0.0, 11.0, 106.5, 1.25)
    d_ab_g1 = sd_capsule(ax, y, z, 0.5, 11.4, 123.0, 7.2, 9.8, 123.2, 1.0)
    d_ab_g2 = sd_capsule(ax, y, z, 0.5, 11.4, 115.8, 7.0, 9.8, 116.0, 1.0)
    d_navel = sd_sphere(x, y, z, 0.0, 10.9, 112.2, 1.2)
    d_semilunaris = sd_capsule(ax, y, z, 8.4, 8.8, 128.0, 7.6, 8.8, 108.0, 1.2)

    d_torso = smin(d_ribcage, d_abdomen, k=3.0)
    d_torso = smin(d_torso, d_lats, k=2.8)
    d_torso = smin(d_torso, d_obliques, k=2.4)
    d_torso = smin(d_torso, d_serratus, k=1.8)
    d_torso = smin(d_torso, d_pelvis, k=2.8)
    d_torso = smin(d_torso, d_glute, k=2.8)
    d_torso = smin(d_torso, d_pecs, k=3.2)
    d_torso = smax(d_torso, -d_pec_under, k=1.4)
    d_torso = smax(d_torso, -d_sternum_cut, k=1.3)
    d_torso = smin(d_torso, d_abs, k=2.0)
    d_torso = smax(d_torso, -d_linea, k=0.9)
    d_torso = smax(d_torso, -d_ab_g1, k=0.85)
    d_torso = smax(d_torso, -d_ab_g2, k=0.85)
    d_torso = smax(d_torso, -d_semilunaris, k=0.95)
    d_torso = smax(d_torso, -d_navel, k=0.55)
    d_torso = smin(d_torso, d_clavicle, k=3.4)
    d_torso = smin(d_torso, d_traps, k=3.2)
    d_torso = smin(d_torso, d_scapula, k=2.2)
    d_torso = smin(d_torso, d_erector, k=2.2)
    d_torso = smax(d_torso, -d_spine_groove, k=1.2)

    del (d_ribcage, d_lats, d_abdomen, d_obliques, d_serr1, d_serr2, d_serratus,
         d_pelvis, d_glute, d_pec_main, d_pec_upper, d_pec_tail, d_pecs,
         d_pec_under, d_sternum_cut, d_clavicle, d_trap_upper, d_trap_mid,
         d_traps, d_scapula, d_erector, d_spine_groove, d_ab1, d_ab2, d_ab3,
         d_ab_low, d_abs, d_linea, d_ab_g1, d_ab_g2, d_navel, d_semilunaris)

    # =========================================================================
    # 2. STURDY WARRIOR NECK (Clean SCM V-muscles & natural throat contour)
    # =========================================================================
    d_neck_core = sd_tapered_capsule(x, y, z, 0.0, -0.2, 149.5, 0.0, 1.2, 164.0, 6.4, 5.75)
    d_scm = sd_tapered_capsule(ax, y, z, 5.3, -0.2, 163.5, 1.8, 6.2, 150.8, 1.9, 1.7)
    d_nape = sd_tapered_capsule(ax, y, z, 3.2, -3.5, 164.0, 3.7, -4.1, 151.0, 2.4, 3.1)
    d_neck = smin(smin(d_neck_core, d_scm, k=2.0), d_nape, k=2.2)
    del d_neck_core, d_scm, d_nape

    # =========================================================================
    # 3. MASTERWORK HIGH-DETAIL MALE FACE (~56 VOXELS TALL AT 420 HEIGHT!)
    #    Smooth curved orbital sockets, sculpted 3D eyelids, straight classical
    #    nose (no step cross), sculpted Cupid's-bow upper & full lower lips,
    #    smooth chiseled chin & jawline, realistic ears!
    # =========================================================================
    d_cranium = sd_ellipsoid(x, y, z, 0.0, -0.4, 178.2, 9.9, 11.4, 11.0)
    d_forehead = sd_box(x, y, z, 0.0, 5.6, 180.6, 7.8, 4.9, 4.6, r=2.5)
    d_face_core = sd_ellipsoid(x, y, z, 0.0, 4.7, 171.4, 8.4, 6.7, 7.4)
    d_cheekbone = sd_ellipsoid(ax, y, z, 5.6, 6.9, 172.8, 2.6, 2.9, 2.5)

    # Strong sculpted masculine brow ridge (smooth curved arch!)
    d_brow_c = sd_ellipsoid(x, y, z, 0.0, 10.3, 178.0, 2.8, 1.75, 1.5)
    d_brow_a = sd_tapered_capsule(ax, y, z, 1.4, 10.4, 178.2, 6.9, 8.9, 178.1, 1.70, 1.50)
    d_brow_ridge = smin(d_brow_c, d_brow_a, k=1.4)

    # Smooth curved anatomical eye sockets + heavy-lidded stoic upper eyelid!
    d_orbit = sd_ellipsoid(ax, y, z, 4.1, 10.6, 175.05, 2.95, 2.6, 1.80)
    d_eyelid_u = sd_tapered_capsule(ax, y, z, 2.2, 9.85, 175.55, 5.8, 9.15, 175.50, 0.82, 0.70)
    d_eyelid_l = sd_tapered_capsule(ax, y, z, 2.4, 9.7, 174.15, 5.7, 9.0, 174.25, 0.62, 0.55)

    # Smooth strong male jawline & continuous chiseled chin
    d_jaw_ramus = sd_tapered_capsule(ax, y, z, 8.0, 0.6, 173.5, 6.8, 3.0, 166.5, 2.7, 2.55)
    d_jaw_body = sd_tapered_capsule(ax, y, z, 6.8, 3.0, 166.5, 2.2, 9.0, 164.0, 2.75, 2.55)
    d_chin = sd_ellipsoid(x, y, z, 0.0, 9.1, 164.3, 3.8, 3.2, 2.8)

    # Prouder classical straight male nose (strong bridge start + trim nostril alae!)
    d_nose_bridge = sd_tapered_capsule(x, y, z, 0.0, 10.5, 177.2, 0.0, 12.6, 171.2, 1.38, 1.50)
    d_nose_tip = sd_ellipsoid(x, y, z, 0.0, 12.75, 171.1, 1.42, 1.38, 1.20)
    d_nostril_wing = sd_ellipsoid(ax, y, z, 1.65, 11.15, 170.7, 1.22, 1.20, 0.98)
    d_nostril_pit = sd_sphere(ax, y, z, 1.15, 11.75, 169.9, 0.58)
    d_nose = smin(smin(d_nose_bridge, d_nose_tip, k=0.85), d_nostril_wing, k=0.8)
    d_nose = smax(d_nose, -d_nostril_pit, k=0.35)

    # Stoic wider masculine mouth (flatter natural lips, higher gentle philtrum -> ZERO cross notch!)
    d_muzzle = sd_ellipsoid(x, y, z, 0.0, 8.5, 167.8, 5.0, 3.5, 3.0)
    d_philtrum = sd_capsule(x, y, z, 0.0, 11.95, 170.3, 0.0, 11.85, 168.9, 0.40)
    d_lip_u = sd_tapered_capsule(ax, y, z, 0.0, 11.30, 167.95, 3.05, 10.35, 167.65, 0.56, 0.40)
    d_lip_l = sd_tapered_capsule(ax, y, z, 0.0, 11.20, 166.85, 2.75, 10.25, 167.05, 0.62, 0.42)
    d_mouth_cut = sd_capsule(ax, y, z, 0.0, 11.82, 167.38, 3.10, 10.75, 167.38, 0.36)
    d_mentolabial = sd_capsule(x, y, z, -2.2, 11.75, 165.65, 2.2, 11.75, 165.65, 0.48)

    # Sculpted ears (helix rim + recessed concha + tragus)
    d_ear_outer = sd_ellipsoid(ax, y, z, 10.1, 0.1, 173.8, 1.65, 2.65, 3.85)
    d_ear_concha = sd_ellipsoid(ax, y, z, 11.25, 0.6, 173.8, 1.2, 1.35, 1.95)
    d_ear = smax(d_ear_outer, -d_ear_concha, k=0.55)

    d_head = smin(d_cranium, d_forehead, k=2.4)
    d_head = smin(d_head, d_face_core, k=2.8)
    d_head = smin(d_head, d_cheekbone, k=2.0)
    d_head = smin(d_head, d_jaw_ramus, k=2.4)
    d_head = smin(d_head, d_jaw_body, k=2.4)
    d_head = smin(d_head, d_chin, k=2.2)
    d_head = smin(d_head, d_muzzle, k=2.2)
    d_head = smax(d_head, -d_orbit, k=1.0)
    d_head = smin(d_head, d_brow_ridge, k=1.2)
    d_head = smin(d_head, d_eyelid_u, k=0.45)
    d_head = smin(d_head, d_eyelid_l, k=0.45)
    d_head = smin(d_head, d_nose, k=0.95)
    d_head = smax(d_head, -d_philtrum, k=0.45)
    d_head = smin(d_head, d_lip_u, k=0.65)
    d_head = smin(d_head, d_lip_l, k=0.65)
    d_head = smax(d_head, -d_mouth_cut, k=0.32)
    d_head = smax(d_head, -d_mentolabial, k=0.45)
    d_head = smin(d_head, d_ear, k=0.9)

    # Spherical eyeball nested cleanly beneath sculpted eyelids
    d_eyeball = sd_sphere(ax, y, z, 4.1, 9.15, 175.0, 1.75)
    d_head_full = np.minimum(d_head, d_eyeball)

    del (d_cranium, d_forehead, d_face_core, d_cheekbone, d_brow_c, d_brow_a,
         d_brow_ridge, d_orbit, d_eyelid_u, d_eyelid_l, d_jaw_ramus, d_jaw_body,
         d_chin, d_nose_bridge, d_nose_tip, d_nostril_wing, d_nostril_pit,
         d_nose, d_muzzle, d_philtrum, d_lip_u, d_lip_l, d_mouth_cut,
         d_mentolabial, d_ear_outer, d_ear_concha, d_ear, d_head, d_eyeball)

    # =========================================================================
    # 4. SLEEK FULL SHORT-CROPPED MEDIEVAL HAIR DOME (Hugs skull cleanly like
    #    Figure A with 100% solid forehead crown coverage — ZERO bald spots,
    #    ZERO 1970s bouffant puff!)
    # =========================================================================
    d_hair_cap = sd_ellipsoid(x, y, z, 0.0, -0.2, 179.8, 11.4, 12.8, 11.2)
    # Sleek frontal crown blanket extending smoothly past d_forehead (y=10.5) above z=181.2
    d_hair_front = sd_box(x, y, z, 0.0, 6.4, 184.4, 8.8, 5.0, 3.2, r=2.2)
    d_hair_base = smin(d_hair_cap, d_hair_front, k=1.8)
    hairline_y = 10.8 - 0.036 * (x * x)
    d_hair_face_cut = y - hairline_y
    d_hair_low_cut = (168.6 + 0.50 * np.maximum(y + 4.5, 0.0)) - z
    d_hair = smax(d_hair_base, d_hair_face_cut, k=1.4)
    d_hair = smax(d_hair, d_hair_low_cut, k=1.6)
    del d_hair_front, d_hair_base

    # Compact sleek layered hair locks sitting close to the cranium (Figure A!)
    locks = [
        (-4.8,  3.0, 186.2,  4.6,  1.2, 186.6, 2.5, 2.3),
        (-2.0,  6.4, 185.6,  5.6,  4.2, 185.8, 2.4, 2.1),
        (-6.2,  0.0, 185.4,  3.2, -4.0, 186.2, 2.6, 2.3),
        ( 1.0, -2.2, 186.0,  6.8, -5.8, 183.8, 2.5, 2.1),
        # Sleek close-lying short medieval bangs cleanly covering upper forehead (y~10.4!)
        (-5.6,  9.4, 183.6, -8.2,  7.4, 180.6, 1.85, 1.40),
        (-2.6, 10.3, 183.8, -4.8, 10.0, 181.0, 1.75, 1.35),
        ( 0.0, 10.5, 183.8,  2.6, 10.1, 181.1, 1.75, 1.35),
        ( 3.6,  9.9, 183.6,  7.8,  7.4, 180.6, 1.85, 1.40),
        # Sleek side hair & tapered sideburns framing ears + clean nape taper
        (-10.2, 3.2, 180.8, -9.9,  3.5, 172.0, 1.85, 1.25),
        ( 10.2, 3.2, 180.8,  9.9,  3.5, 172.0, 1.85, 1.25),
        (-5.2, -8.8, 176.5, -4.6, -9.4, 169.2, 2.2, 1.4),
        ( 0.0, -9.6, 176.8,  0.0, -9.8, 168.8, 2.4, 1.5),
        ( 5.2, -8.8, 176.5,  4.6, -9.4, 169.2, 2.2, 1.4),
    ]
    for a1, a2, a3, b1, b2, b3, ra, rb in locks:
        d_hair = smin(d_hair, sd_tapered_capsule(x, y, z, a1, a2, a3, b1, b2, b3, ra, rb), k=1.5)

    hair_relief = np.float32(0.16) * np.sin(x * np.float32(1.05) - y * np.float32(0.65) + z * np.float32(0.42))
    d_hair = d_hair + hair_relief
    d_ear_protect = sd_ellipsoid(ax, y, z, 10.6, 0.2, 173.6, 2.2, 3.0, 3.9)
    d_hair = smax(d_hair, -d_ear_protect, k=0.8)
    del d_hair_cap, d_hair_face_cut, d_hair_low_cut, hair_relief, d_ear_protect

    # =========================================================================
    # 5. MUSCULAR ARMS & ARTICULATED HANDS (Natural Slight Athletic Elbow Bend!)
    # =========================================================================
    d_delt_lat = sd_ellipsoid(ax, y, z, 24.6, -1.0, 144.2, 8.1, 7.9, 8.9)
    d_delt_ant = sd_ellipsoid(ax, y, z, 22.1, 2.6, 143.8, 6.2, 6.2, 7.0)
    d_delt_post = sd_ellipsoid(ax, y, z, 22.1, -4.6, 144.0, 6.2, 6.2, 6.8)
    d_delt = smin(smin(d_delt_lat, d_delt_ant, k=2.8), d_delt_post, k=2.8)

    # Upper arm sloping slightly out to elbow (29.2, -2.6, 117.0), forearm curving
    # subtly forward & slightly inward toward wrist (28.4, 3.8, 92.5) — Figure A pose!
    d_uarm_core = sd_tapered_capsule(ax, y, z, 23.6, -1.0, 144.2, 29.2, -2.6, 117.0, 7.1, 6.0)
    d_bicep = sd_ellipsoid(ax, y, z, 26.9, 1.5, 130.5, 5.8, 6.4, 9.2)
    d_tricep = sd_ellipsoid(ax, y, z, 27.8, -4.8, 131.5, 5.7, 6.0, 9.0)
    d_uarm = smin(smin(d_uarm_core, smin(d_bicep, d_tricep, k=2.4), k=2.4), d_delt, k=2.8)

    d_farm_core = sd_tapered_capsule(ax, y, z, 29.2, -2.6, 117.0, 28.4, 3.8, 92.5, 6.2, 4.3)
    d_brachio = sd_ellipsoid(ax, y, z, 30.0, 0.7, 110.5, 5.3, 5.9, 8.1)
    d_elbow_tip = sd_sphere(ax, y, z, 29.5, -4.6, 116.8, 3.6)
    d_farm = smin(smin(d_farm_core, d_brachio, k=2.4), d_elbow_tip, k=2.0)

    # Sculpted warrior hands (40 vox long at 420 tall: knuckles, thumb, 4 curved fingers!)
    d_palm = sd_elliptic_capsule(
        ax, y, z,
        28.5, 4.0, 92.4,
        28.6, 5.0, 84.4,
        3.4, 5.0, 3.2, 5.3,
    )
    d_thenar = sd_ellipsoid(ax, y, z, 26.8, 7.4, 87.8, 2.7, 3.0, 3.5)
    d_thumb_1 = sd_tapered_capsule(ax, y, z, 26.4, 8.2, 87.4, 24.9, 9.8, 83.2, 1.95, 1.65)
    d_thumb_2 = sd_tapered_capsule(ax, y, z, 24.9, 9.8, 83.2, 24.3, 9.4, 79.8, 1.65, 1.30)

    finger_specs = [
        (7.8, 3.8, 2.6, 2.0, 1.32, 2.3),
        (5.4, 4.2, 2.9, 2.2, 1.36, 2.6),
        (3.0, 3.8, 2.6, 2.0, 1.28, 2.7),
        (0.7, 3.0, 2.1, 1.7, 1.14, 2.6),
    ]
    d_fingers = np.full_like(x, np.float32(1e3))
    for yk, lp, lm, ld, rb, curl in finger_specs:
        x0, y0, z0 = 28.6, yk, 84.4
        x1, y1, z1 = 28.3 - 0.30 * curl, yk + 0.3, 84.4 - lp
        x2, y2, z2 = 27.4 - 0.85 * curl, yk + 0.2, 84.4 - lp - lm
        x3, y3, z3 = 26.1 - 1.50 * curl, yk + 0.0, 84.4 - lp - lm - ld
        f1 = sd_tapered_capsule(ax, y, z, x0, y0, z0, x1, y1, z1, rb, rb * 0.90)
        f2 = sd_tapered_capsule(ax, y, z, x1, y1, z1, x2, y2, z2, rb * 0.88, rb * 0.78)
        f3 = sd_tapered_capsule(ax, y, z, x2, y2, z2, x3, y3, z3, rb * 0.76, rb * 0.65)
        df = smin(smin(f1, f2, k=0.45), f3, k=0.4)
        d_fingers = np.minimum(d_fingers, df)

    d_hand = smin(d_palm, d_thenar, k=1.6)
    d_hand = smin(d_hand, smin(d_thumb_1, d_thumb_2, k=0.6), k=1.1)
    d_hand = smin(d_hand, d_fingers, k=0.8)
    d_arm = smin(smin(d_uarm, d_farm, k=2.2), d_hand, k=1.4)
    del (d_delt_lat, d_delt_ant, d_delt_post, d_delt, d_uarm_core, d_bicep,
         d_tricep, d_uarm, d_farm_core, d_brachio, d_elbow_tip, d_farm,
         d_palm, d_thenar, d_thumb_1, d_thumb_2, d_fingers, d_hand)

    # =========================================================================
    # 6. STRONG ATHLETIC LEGS, PROPORTIONATE CALVES & PARALLEL 5-TOE FEET
    # =========================================================================
    leg_y_shift = np.where(x >= 0.0, np.float32(1.0), np.float32(-1.0)) * np.clip(
        (np.float32(96.0) - z) * np.float32(1.0 / 86.0), np.float32(0.0), np.float32(1.0)
    )
    ly = y - leg_y_shift

    d_thigh_core = sd_tapered_capsule(ax, ly, z, 9.0, -0.2, 96.0, 9.4, 0.7, 53.5, 9.5, 7.1)
    d_rectus = sd_ellipsoid(ax, ly, z, 9.4, 4.7, 75.0, 6.0, 6.7, 16.2)
    d_vast_lat = sd_ellipsoid(ax, ly, z, 13.7, 0.2, 76.5, 5.5, 6.7, 15.8)
    d_vast_med = sd_ellipsoid(ax, ly, z, 6.6, 3.3, 62.5, 4.3, 4.9, 8.4)
    d_hamstring = sd_ellipsoid(ax, ly, z, 9.2, -5.2, 75.0, 6.3, 5.9, 15.8)
    d_thigh = smin(d_thigh_core, smin(d_rectus, d_vast_lat, k=2.8), k=2.6)
    d_thigh = smin(d_thigh, smin(d_vast_med, d_hamstring, k=2.6), k=2.4)

    d_patella = sd_ellipsoid(ax, ly, z, 9.4, 5.4, 54.4, 3.6, 2.9, 3.9)
    d_knee_tendon = sd_tapered_capsule(ax, ly, z, 9.4, 5.1, 52.0, 9.4, 4.2, 46.5, 2.4, 2.2)
    d_knee_back = sd_ellipsoid(ax, ly, z, 9.4, -6.5, 53.0, 2.5, 2.0, 3.0)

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

    # Strictly parallel grounded 5-toe feet (razor-clean at 420 tall!)
    fx, fy = ax, ly
    d_heel = sd_ellipsoid(fx, fy, z, 9.4, -3.0, 3.6, 3.6, 4.0, 3.6)
    d_midfoot = sd_tapered_capsule(fx, fy, z, 9.4, -1.2, 4.2, 9.4, 9.2, 2.8, 3.9, 4.4)
    d_instep = sd_tapered_capsule(fx, fy, z, 9.4, 0.5, 7.6, 9.4, 8.8, 3.6, 3.6, 3.1)
    d_forefoot = sd_ellipsoid(fx, fy, z, 9.4, 10.0, 2.5, 4.6, 4.6, 2.5)
    d_arch_cut = sd_ellipsoid(fx, fy, z, 6.1, 3.8, 0.2, 2.6, 4.4, 1.7)

    toe_specs = [
        ( 6.0, 11.2, 17.6, 1.32),
        ( 8.2, 11.6, 17.5, 0.96),
        ( 9.9, 11.4, 16.5, 0.88),
        (11.5, 10.8, 15.2, 0.82),
        (13.0, 10.0, 13.8, 0.74),
    ]
    d_toes = np.full_like(x, np.float32(1e3))
    for tx, ty0, ty1, tr in toe_specs:
        dt = sd_tapered_capsule(fx, fy, z, tx, ty0, tr * 1.15, tx, ty1, tr * 0.96, tr * 1.02, tr * 0.86)
        d_toes = np.minimum(d_toes, dt)

    d_foot = smin(d_heel, d_midfoot, k=1.8)
    d_foot = smin(d_foot, d_instep, k=1.8)
    d_foot = smin(d_foot, d_forefoot, k=1.6)
    d_foot = smax(d_foot, -d_arch_cut, k=0.8)
    d_foot = smin(d_foot, d_toes, k=0.45)
    d_foot = np.maximum(d_foot, -z + np.float32(0.05))

    d_leg = smin(d_thigh, smin(d_patella, d_knee_tendon, k=1.4), k=1.8)
    d_leg = smax(d_leg, -d_knee_back, k=1.0)
    d_leg = smin(d_leg, d_shin, k=2.2)
    d_leg = smin(d_leg, d_foot, k=1.6)

    del (d_thigh_core, d_rectus, d_vast_lat, d_vast_med, d_hamstring, d_thigh,
         d_patella, d_knee_tendon, d_knee_back, d_shin_core, d_calf_med,
         d_calf_lat, d_soleus, d_achilles, d_tibia, d_mal_in, d_mal_out,
         d_shin, d_heel, d_midfoot, d_instep, d_forefoot, d_arch_cut, d_toes, d_foot)

    # =========================================================================
    # 7. FULL SKIN BODY UNION
    # =========================================================================
    d_core_legs = smin(d_torso, d_leg, k=2.8)
    d_body = smin(d_core_legs, d_neck, k=2.4)
    d_body = smin(d_body, d_head_full, k=2.0)
    d_body = smin(d_body, d_arm, k=2.4)
    d_body = np.maximum(d_body, -z + np.float32(0.05))
    del d_torso, d_leg, d_neck, d_head_full, d_arm

    # =========================================================================
    # 8. TAILORED LEAN KHAKI LINEN SHORTS (Flat waistband & crisp hem cuff!)
    # =========================================================================
    if underwear:
        waist_top = np.float32(103.5)
        hem_bot = np.float32(75.5)
        d_hip_wrap = sd_elliptic_capsule(
            x, y, z,
            0.0, -0.5, 88.5,
            0.0, -0.1, 104.5,
            15.6, 11.0, 14.4, 10.2,
        )
        d_leg_sleeve = sd_tapered_capsule(ax, ly, z, 9.1, -0.2, 96.5, 9.3, 0.3, 74.0, 9.9, 9.3)
        d_short_smooth = smin(d_hip_wrap, d_leg_sleeve, k=2.2)
        fold_amp = np.clip((waist_top - np.float32(4.0) - z) * np.float32(1.0 / 14.0), np.float32(0.0), np.float32(1.0))
        cloth_folds = (
            np.float32(0.28) * np.sin(x * np.float32(0.48) + np.float32(0.6))
            + np.float32(0.18) * np.cos(y * np.float32(0.45) - z * np.float32(0.12))
        ) * fold_amp
        fly_ridge = sd_capsule(x, y, z, 0.0, 9.95, 101.0, 0.0, 9.85, 89.5, 0.62)
        d_short_core = np.minimum(d_short_smooth + cloth_folds, d_core_legs - np.float32(0.95))
        d_short_core = smin(d_short_core, fly_ridge, k=1.0)
        band_mask = (z >= waist_top - np.float32(3.2)) & (z <= waist_top)
        hem_cuff = (z >= hem_bot) & (z <= hem_bot + np.float32(1.6))
        thick = np.where(band_mask, np.float32(0.48), np.where(hem_cuff, np.float32(0.20), np.float32(0.0)))
        d_underwear = d_short_core - thick
        d_underwear = np.maximum(d_underwear, hem_bot - z)
        d_underwear = np.maximum(d_underwear, z - waist_top)
        d_underwear = np.maximum(d_underwear, ax - np.float32(19.5))
        del d_hip_wrap, d_leg_sleeve, d_short_smooth, fold_amp, cloth_folds, fly_ridge, d_short_core, band_mask, hem_cuff, thick
    else:
        d_underwear = np.full_like(x, np.float32(10.0))
    del d_core_legs

    # =========================================================================
    # 9. OCCUPANCY + MORPHOLOGICAL CLEANUP
    # =========================================================================
    skin_raw = d_body <= 0.0
    hair_raw = (d_hair <= 0.0) & (~((z < 180.0) & (y > 7.8)))
    uw_raw = (d_underwear <= 0.0) & (~hair_raw)
    del d_body, d_hair, d_underwear

    protect_skin = (
        ((z < 86.0) & (ax > 22.0))
        | (z < 6.0)
        | ((z >= 166.0) & (z <= 179.0) & (y > 8.5))
        | ((z >= 170.0) & (z <= 178.0) & (ax > 9.2))
    )
    skin_occ = clean_voxel_surface(skin_raw, protect_mask=protect_skin, passes=2)
    hair_occ = clean_voxel_surface(hair_raw, protect_mask=None, passes=1)
    uw_occ = clean_voxel_surface(uw_raw, protect_mask=None, passes=2) if underwear else uw_raw
    del skin_raw, hair_raw, uw_raw, protect_skin

    occ = skin_occ | hair_occ | uw_occ
    mats = np.zeros(occ.shape, dtype=np.uint8)
    parts = np.zeros(occ.shape, dtype=np.uint8)
    colors = np.zeros(occ.shape + (3,), dtype=np.float32)

    ix = np.round(X).astype(np.int64)
    iy = np.round(Y).astype(np.int64)
    iz = np.round(Z).astype(np.int64)
    rnd = hash3(ix, iy, iz)

    # --- SKIN base (clean Figure A warm bronze-peach) ---
    mats[skin_occ] = MAT_SKIN
    jitter = (rnd - np.float32(0.5)) * np.float32(0.010)
    colors[skin_occ] = COL_SKIN_BASE[None, :] * (np.float32(1.0) + jitter[skin_occ, None])
    del jitter

    # Subtle realistic warmth at cheeks, ears, knees
    blush_cheek = np.exp(-(((ax - 5.4) / 3.8) ** 2 + ((y - 9.0) / 3.4) ** 2 + ((z - 172.0) / 3.0) ** 2))
    blush_ear = np.exp(-(((ax - 10.2) / 2.2) ** 2 + ((y - 0.1) / 3.2) ** 2 + ((z - 173.8) / 3.8) ** 2))
    blush_knee = np.exp(-(((ax - 9.4) / 3.6) ** 2 + ((ly - 5.4) / 3.4) ** 2 + ((z - 54.4) / 4.0) ** 2))
    blush_w = np.clip(0.18 * blush_cheek + 0.22 * blush_ear + 0.10 * blush_knee, 0.0, 0.24).astype(np.float32)
    colors[skin_occ] = (
        colors[skin_occ] * (np.float32(1.0) - blush_w[skin_occ, None])
        + COL_SKIN_BLUSH[None, :] * blush_w[skin_occ, None]
    )
    del blush_cheek, blush_ear, blush_knee, blush_w

    # Subtle stoic masculine lips + crisp thin mouth parting line (NO puffy pink fish lips!)
    lip_u = skin_occ & (ax <= 2.95) & (y > 9.95) & (z >= 167.50) & (z <= 168.15)
    lip_l = skin_occ & (ax <= 2.65) & (y > 9.90) & (z >= 166.55) & (z < 167.25)
    mouth_line = skin_occ & (ax <= 3.05) & (y > 9.80) & (z >= 167.25) & (z <= 167.50)
    colors[lip_u] = COL_SKIN_LIP_U
    colors[lip_l] = COL_SKIN_LIP_L
    colors[mouth_line] = COL_SKIN_MOUTH
    del lip_u, lip_l, mouth_line

    # Heavy-lidded stoic heroic eyes nested under brow shadow (NO bug-eyed wide stare!)
    socket_shade = skin_occ & (ax >= 2.0) & (ax <= 6.4) & (y > 8.2) & (z >= 173.8) & (z <= 176.8)
    colors[socket_shade] = colors[socket_shade] * np.float32(0.80) + COL_EYE_SOCKET[None, :] * np.float32(0.20)

    # Upper eyelid shadow line resting cleanly over top ~25% of iris
    eyelid_crease = skin_occ & (ax >= 2.55) & (ax <= 5.65) & (y > 8.6) & (z >= 175.35) & (z <= 175.85)
    colors[eyelid_crease] = COL_EYE_LID

    # Calm stoic iris + pupil + muted shadowed sclera
    eye_open = skin_occ & (ax >= 2.75) & (ax <= 5.35) & (y > 8.4) & (z >= 174.55) & (z <= 175.38)
    eye_dist = np.sqrt((ax - np.float32(4.08)) ** 2 + ((z - np.float32(175.18)) * np.float32(1.05)) ** 2)
    sclera_m = eye_open & (eye_dist >= 1.05)
    iris_m = eye_open & (eye_dist < 1.05) & (eye_dist >= 0.48)
    pupil_m = eye_open & (eye_dist < 0.48)
    colors[sclera_m] = COL_EYE_SCLERA
    colors[iris_m] = COL_EYE_IRIS
    colors[pupil_m] = COL_EYE_PUPIL
    mats[sclera_m | iris_m | pupil_m] = MAT_EYE
    del socket_shade, eyelid_crease, eye_open, eye_dist, sclera_m, iris_m, pupil_m

    # Tapered realistic masculine eyebrows (thicker inner -> sleek tapered outer tail!)
    brow_z = np.float32(178.15) + np.float32(0.20) * np.sin((ax - np.float32(1.8)) * np.float32(0.55)) - np.float32(0.18) * np.maximum(ax - np.float32(5.0), np.float32(0.0))
    brow_t = np.clip((ax - np.float32(1.8)) * np.float32(1.0 / 4.8), np.float32(0.0), np.float32(1.0))
    brow_half_h = np.float32(0.56) - np.float32(0.26) * brow_t
    brow_mask = skin_occ & (ax >= 1.75) & (ax <= 6.65) & (y > 8.4) & (np.abs(z - brow_z) <= brow_half_h)
    colors[brow_mask] = COL_BROW
    mats[brow_mask] = MAT_HAIR
    del brow_z, brow_t, brow_half_h, brow_mask

    # Subtle toenails
    toenail_mask = skin_occ & (z >= 1.6) & (z <= 3.1) & (fy > 16.0) & (fx < 7.2)
    colors[toenail_mask] = COL_SKIN_NAIL
    del toenail_mask

    # --- HAIR (rich layered chestnut dome, directional strand shading) ---
    mats[hair_occ] = MAT_HAIR
    strand = np.sin(x * np.float32(0.75) - y * np.float32(0.50) + z * np.float32(0.32)) * np.float32(0.5) + np.float32(0.5)
    crown_h = np.clip((z - np.float32(174.0)) * np.float32(1.0 / 16.0), np.float32(0.0), np.float32(1.0))
    h_val = np.float32(0.50) * crown_h + np.float32(0.44) * strand + np.float32(0.06) * rnd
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
    del strand, crown_h, h_val, h_col

    # --- UNDERWEAR (tailored khaki linen + flat olive-taupe waistband + crisp hem cuff) ---
    if underwear:
        mats[uw_occ] = MAT_LINEN
        waist_top = np.float32(103.5)
        is_band = uw_occ & (z >= waist_top - np.float32(3.2))
        is_hem = uw_occ & (~is_band) & (z <= 76.8)
        is_fly = uw_occ & (~is_band) & (ax <= 0.40) & (y > 7.5) & (z >= 89.5)
        weave = ((ix + iz) & 1).astype(np.float32) * np.float32(0.014) + (rnd - np.float32(0.5)) * np.float32(0.012)
        fold_shade = np.clip(np.float32(0.5) + np.float32(0.5) * np.sin(x * np.float32(0.48) + np.float32(0.6)), np.float32(0.0), np.float32(1.0))
        short_col = COL_SHORT_FOLD[None, :] * (np.float32(1.0) - fold_shade[..., None]) + COL_SHORT_LIGHT[None, :] * fold_shade[..., None]
        colors[uw_occ] = short_col[uw_occ] * (np.float32(1.0) + weave[uw_occ, None])
        colors[is_hem] = COL_SHORT_TRIM
        colors[is_fly] = COL_SHORT_FOLD
        colors[is_band] = COL_BAND_BASE[None, :] * (np.float32(1.0) + (rnd[is_band, None] - np.float32(0.5)) * np.float32(0.025))
        band_edge = is_band & ((z >= waist_top - np.float32(0.85)) | (z <= waist_top - np.float32(2.55)))
        colors[band_edge] = COL_BAND_EDGE
        del is_band, is_hem, is_fly, weave, fold_shade, short_col, band_edge

    # --- BODY PART IDs ---
    parts[occ & (z >= 162.0)] = 1
    parts[hair_occ] = 2
    parts[occ & (z >= 151.0) & (z < 162.0) & (ax < 9.0)] = 3
    parts[occ & (z >= 104.0) & (z < 151.5) & (ax < 18.8)] = 4
    parts[occ & (z >= 91.0) & (z < 104.0) & (ax < 18.0)] = 5
    is_arm = occ & (ax >= 17.5) & (z >= 72.0) & (z < 154.0) & (~uw_occ)
    parts[is_arm & (z >= 117.0) & (x < 0)] = 6
    parts[is_arm & (z >= 117.0) & (x >= 0)] = 7
    parts[is_arm & (z >= 92.5) & (z < 117.0) & (x < 0)] = 8
    parts[is_arm & (z >= 92.5) & (z < 117.0) & (x >= 0)] = 9
    parts[is_arm & (z < 92.5) & (x < 0)] = 10
    parts[is_arm & (z < 92.5) & (x >= 0)] = 11
    is_leg = occ & (z < 92.0) & (ax < 18.5) & (~uw_occ)
    parts[is_leg & (z >= 53.5) & (x < 0)] = 12
    parts[is_leg & (z >= 53.5) & (x >= 0)] = 13
    parts[is_leg & (z >= 9.5) & (z < 53.5) & (x < 0)] = 14
    parts[is_leg & (z >= 9.5) & (z < 53.5) & (x >= 0)] = 15
    parts[is_leg & (z < 9.5) & (x < 0)] = 16
    parts[is_leg & (z < 9.5) & (x >= 0)] = 17
    if underwear:
        parts[uw_occ] = 18
    del is_arm, is_leg, skin_occ, hair_occ, uw_occ, X, Y, Z, x, y, z, ax, ly, fx, fy, ix, iy, iz, rnd
    gc.collect()

    # =========================================================================
    # 10. SCALE-INVARIANT SPECKLE-FREE ANATOMICAL AO (O(N) separable!)
    # =========================================================================
    occ_f = occ.astype(np.float32)
    n3 = box_sum_3d(occ_f, 1) - occ_f
    r_wide = max(3, int(round(4.0 * scale / 0.8377)))
    n_wide = box_sum_3d(occ_f, r_wide) - occ_f
    max_wide = np.float32((2 * r_wide + 1) ** 3 - 1)
    del occ_f

    ao_crevice = np.clip((n3 - np.float32(19.0)) * np.float32(1.0 / 6.0), np.float32(0.0), np.float32(1.0))
    ao_wide = np.clip((n_wide / max_wide - np.float32(0.33)) * np.float32(1.0 / 0.44), np.float32(0.0), np.float32(1.0))
    ao_strength = np.float32(0.06) * ao_crevice + np.float32(0.14) * ao_wide
    del n_wide, ao_crevice, ao_wide

    colors[occ, 0] *= np.float32(1.0) - np.float32(0.85) * ao_strength[occ]
    colors[occ, 1] *= np.float32(1.0) - np.float32(1.02) * ao_strength[occ]
    colors[occ, 2] *= np.float32(1.0) - np.float32(1.12) * ao_strength[occ]
    del ao_strength

    zs_occ = np.where(occ.any(axis=(0, 1)))[0]
    height_v = int(zs_occ[-1] - zs_occ[0] + 1) if len(zs_occ) else 0
    total_v = int(occ.sum())
    surface_v = int((occ & (n3 < 26)).sum())
    del n3
    gc.collect()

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


def calibrate_hero_height(target_height=420, underwear=True):
    """Exact calibration to target height in voxels (canonical height = 191.5 -> 1 fast pass!)."""
    # Canonical model spans z = 0..191.5; exact ratio avoids a double 420-grid build!
    scale = target_height / 189.6
    return build_hero_voxels(scale=scale, underwear=underwear)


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
    import bpy

    occ = hero["occ"]
    colors = hero["colors"]
    mats = hero["mats"]
    gx0, gy0, gz0 = hero["origin"]
    vox_size = target_world_height / max(hero["height_v"], 1)

    pad = np.pad(occ, 1, mode="constant", constant_values=False)
    nx, ny, nz = occ.shape

    mat_defs = {
        MAT_SKIN:  ("HeroV5_Skin",  0.66, 0.00, 0.05),
        MAT_HAIR:  ("HeroV5_Hair",  0.64, 0.00, 0.00),
        MAT_EYE:   ("HeroV5_Eye",   0.22, 0.00, 0.00),
        MAT_LINEN: ("HeroV5_Linen", 0.90, 0.00, 0.00),
    }

    root = bpy.data.objects.new("HeroV5_Root", None)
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
            cx = (ii.astype(np.float32) + gx0) * np.float32(vox_size)
            cy = (jj.astype(np.float32) + gy0) * np.float32(vox_size)
            cz = (kk.astype(np.float32) + gz0 + np.float32(0.5)) * np.float32(vox_size)
            centers = np.stack([cx, cy, cz], axis=1)

            c_arr = np.array(corners, dtype=np.float32) * np.float32(vox_size)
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
# Studio Setup & Rendering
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

    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.74, 0.74, 0.73, 1.0)
    bg.inputs["Strength"].default_value = 0.40

    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, -0.056))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    fmat = bpy.data.materials.new("StudioFloorMat")
    fmat.use_nodes = True
    bsdf = fmat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.60, 0.60, 0.59, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.96
    floor.data.materials.append(fmat)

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

    # Crisp sculptural lighting (14-deg warm key + balanced fill -> Figure A chiaroscuro!)
    add_sun("KeySun", 4.0, (1.0, 0.96, 0.88), 14.0, (0.64, -0.38, -0.66))
    add_sun("FillSun", 0.30, (0.80, 0.86, 1.0), 38.0, (-0.65, -0.35, -0.55))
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
        p_board = os.path.join(out_dir, "hero_v5_showcase.png")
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
        p_comp = os.path.join(out_dir, "hero_v5_vs_fig_a.png")
        C.save_rgba(comp, p_comp)
        print(f"saved {p_comp}", flush=True)


# -----------------------------------------------------------------------------
# Main CLI Entry Point
# -----------------------------------------------------------------------------

def main():
    t0 = time.time()
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_dir = argv[0] if argv else "A:/IdleRealm/build/mockups/hero_v5"
    samples = 40
    underwear = True
    target_height = 420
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
        f"HeroV5 generated in {time.time() - t0:.2f}s: "
        f"{hero['surface_count']:,} surface voxels ({hero['count']:,} solid), "
        f"height={hero['height_v']} vox, scale={hero['scale']:.4f}",
        flush=True,
    )
    print("Parts:", json.dumps(part_counts), flush=True)

    scene = setup_studio_scene(samples=samples)
    root, objs, vox_size, n_faces = build_blender_mesh(hero, target_world_height=1.65)
    print(f"Blender mesh: {n_faces:,} exposed faces, vox_size={vox_size:.5f}u", flush=True)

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
    with open(os.path.join(out_dir, "hero_v5_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)

    r_iso = 6.2
    el = math.radians(19.5)
    az_fig_a = math.radians(34.0)
    render_camera_view(
        scene,
        os.path.join(out_dir, "iso_fig_a.png"),
        (r_iso * math.cos(el) * math.sin(az_fig_a), r_iso * math.cos(el) * math.cos(az_fig_a), 0.79 + r_iso * math.sin(el)),
        (0.0, 0.0, 0.79),
        res=(620, 960),
        ortho_scale=1.94,
    )

    render_camera_view(
        scene,
        os.path.join(out_dir, "front.png"),
        (0.0, 6.2, 0.82),
        (0.0, 0.0, 0.82),
        res=(560, 960),
        ortho_scale=1.94,
    )

    render_camera_view(
        scene,
        os.path.join(out_dir, "side.png"),
        (6.2, 0.0, 0.82),
        (0.0, 0.0, 0.82),
        res=(500, 960),
        ortho_scale=1.94,
    )

    az_back = math.radians(-144.0)
    render_camera_view(
        scene,
        os.path.join(out_dir, "iso_back.png"),
        (r_iso * math.cos(el) * math.sin(az_back), r_iso * math.cos(el) * math.cos(az_back), 0.79 + r_iso * math.sin(el)),
        (0.0, 0.0, 0.79),
        res=(620, 960),
        ortho_scale=1.94,
    )

    render_camera_view(
        scene,
        os.path.join(out_dir, "closeup_face.png"),
        (0.56, 1.48, 1.54),
        (0.0, 0.02, 1.32),
        res=(620, 960),
        ortho_scale=None,
        lens=85.0,
    )

    render_ingame_8dirs(out_dir, hero, target_world_height=1.65, samples=24)

    ref_path = "A:/IdleRealm/reference_art/characters/hero_progression_reference.jpg"
    make_boards(out_dir, ref_path)
    print(f"All Hero V5 renders complete in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
