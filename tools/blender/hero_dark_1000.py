"""1024-voxel-tall articulated dark medieval RPG hero (naked base + IdleRealm sprite sheet).

Built from scratch for IdleRealm:
- ~1,035 cubic voxels tall (vox_size = 0.00165 world units, height ~1.71u)
- Dark, gritty medieval warrior aesthetic: lean sinewy musculature, weathered northern skin,
  subtle battle scars & stubble, brooding handsome gaunt face, medium-length flowing dark
  layered hair with tapered wind-swept locks, low-profile dark medieval linen smallclothes.
- Articulated onto IdleRealm's exact render_characters.Rig(hero_model.HERO) skeleton so
  every animation in hero_anims.py works out of the box and future modular equipment layers
  (headpiece, torso, pants, gloves, boots, cape, weapon) stack cleanly via HeroSprites._build_voxel.

Usage:
  Studio preview & closeups:
    blender -b --python tools/blender/hero_dark_1000.py -- --mode=studio --out=build/mockups/hero_dark_1000
  Full IdleRealm character sheet (trimmed atlas PNG + JSON + visual contact sheet):
    blender -b --python tools/blender/hero_dark_1000.py -- --mode=sheet --out=build/mockups/hero_dark_1000 --art-scale=2
"""
import gc
import json
import math
import os
import shutil
import sys
import time

import bpy
import mathutils
import numpy as np

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import hero_anims as H  # noqa: E402
import hero_model as M  # noqa: E402
import render_characters as R  # noqa: E402


# ---------------------------------------------------------------------------
# Constants & Exact Joint World Origins (matching render_characters.Rig(M.HERO))
# ---------------------------------------------------------------------------
VOX = 0.00165  # 1.71u / 0.00165u ~= 1,036 voxels tall
PAGE = 4096
BODY_ANIMS = [
    "stance", "run", "die", "block", "throw",
    "slash", "stab", "heavy", "chop", "mine", "bash", "shoot", "fish",
]
DIR_NAMES = ["w", "nw", "n", "ne", "e", "se", "s", "sw"]

# Material slot indices stored per voxel
MAT_SKIN = 0
MAT_HAIR = 1
MAT_CLOTH = 2
MAT_EYE = 3


def hero_joint_world_origins(b):
    """Rest-pose world coordinates of every Rig joint for Build `b`."""
    hip_z = b.hip_z              # 0.88
    chest_z = hip_z + b.spine    # 1.00
    neck_z = chest_z + b.chest_h # 1.36
    sh_z = chest_z + b.chest_h - 0.05  # 1.31
    el_z = sh_z - b.upper_arm    # 1.02
    ha_z = el_z - b.forearm      # 0.76
    hp_z = hip_z - 0.02          # 0.86
    kn_z = hp_z - b.thigh        # 0.45
    an_z = kn_z - b.shin         # 0.05
    return {
        "pelvis": (0.0, 0.0, hip_z),
        "chest": (0.0, 0.0, chest_z),
        "neck": (0.0, 0.0, neck_z),
        "shoulder_l": (-b.shoulder_w, 0.0, sh_z),
        "shoulder_r": (b.shoulder_w, 0.0, sh_z),
        "elbow_l": (-b.shoulder_w, 0.0, el_z),
        "elbow_r": (b.shoulder_w, 0.0, el_z),
        "hand_l": (-b.shoulder_w, 0.0, ha_z),
        "hand_r": (b.shoulder_w, 0.0, ha_z),
        "hip_l": (-b.hip_w, 0.0, hp_z),
        "hip_r": (b.hip_w, 0.0, hp_z),
        "knee_l": (-b.hip_w, 0.0, kn_z),
        "knee_r": (b.hip_w, 0.0, kn_z),
        "ankle_l": (-b.hip_w, 0.0, an_z),
        "ankle_r": (b.hip_w, 0.0, an_z),
    }


# ---------------------------------------------------------------------------
# Vectorized Float32 SDF Primitives
# ---------------------------------------------------------------------------
def smin(a, b, k):
    if k <= 1e-7:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / np.float32(k), 0.0, 1.0)
    return b * (np.float32(1.0) - h) + a * h - np.float32(k) * h * (np.float32(1.0) - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def sd_sphere(x, y, z, cx, cy, cz, r):
    return np.sqrt((x - np.float32(cx)) ** 2 + (y - np.float32(cy)) ** 2 + (z - np.float32(cz)) ** 2 + np.float32(1e-12)) - np.float32(r)


def sd_ellipsoid(x, y, z, cx, cy, cz, rx, ry, rz):
    px = (x - np.float32(cx)) / np.float32(rx)
    py = (y - np.float32(cy)) / np.float32(ry)
    pz = (z - np.float32(cz)) / np.float32(rz)
    k0 = np.sqrt(px * px + py * py + pz * pz + np.float32(1e-12))
    k1 = np.sqrt(
        (px / np.float32(rx)) ** 2
        + (py / np.float32(ry)) ** 2
        + (pz / np.float32(rz)) ** 2
        + np.float32(1e-12)
    )
    return k0 * (k0 - np.float32(1.0)) / k1


def sd_capsule(x, y, z, ax, ay, az, bx, by, bz, ra, rb=None):
    if rb is None:
        rb = ra
    abx, aby, abz = np.float32(bx - ax), np.float32(by - ay), np.float32(bz - az)
    ab2 = abx * abx + aby * aby + abz * abz + np.float32(1e-12)
    t = np.clip(((x - np.float32(ax)) * abx + (y - np.float32(ay)) * aby + (z - np.float32(az)) * abz) / ab2, 0.0, 1.0)
    dx = (x - np.float32(ax)) - abx * t
    dy = (y - np.float32(ay)) - aby * t
    dz = (z - np.float32(az)) - abz * t
    r = np.float32(ra) + (np.float32(rb) - np.float32(ra)) * t
    return np.sqrt(dx * dx + dy * dy + dz * dz + np.float32(1e-12)) - r


def sd_ellip_capsule(x, y, z, ax, ay, az, bx, by, bz, rxa, rya, rxb, ryb):
    """Tapered elliptical capsule along a segment."""
    abx, aby, abz = np.float32(bx - ax), np.float32(by - ay), np.float32(bz - az)
    ab2 = abx * abx + aby * aby + abz * abz + np.float32(1e-12)
    t = np.clip(((x - np.float32(ax)) * abx + (y - np.float32(ay)) * aby + (z - np.float32(az)) * abz) / ab2, 0.0, 1.0)
    dx = (x - np.float32(ax)) - abx * t
    dy = (y - np.float32(ay)) - aby * t
    dz = (z - np.float32(az)) - abz * t
    rx = np.float32(rxa) + np.float32(rxb - rxa) * t
    ry = np.float32(rya) + np.float32(ryb - rya) * t
    rm = np.float32(0.5) * (rx + ry)
    q = np.sqrt((dx / rx) ** 2 + (dy / ry) ** 2 + (dz / rm) ** 2 + np.float32(1e-12))
    return (q - np.float32(1.0)) * np.minimum(rx, ry)


def sd_box(x, y, z, cx, cy, cz, bx, by, bz, r=0.0):
    qx = np.abs(x - np.float32(cx)) - np.float32(bx)
    qy = np.abs(y - np.float32(cy)) - np.float32(by)
    qz = np.abs(z - np.float32(cz)) - np.float32(bz)
    out = np.sqrt(
        np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2 + np.maximum(qz, 0.0) ** 2
    )
    ins = np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0.0)
    return out + ins - np.float32(r)


def smoothstep(e0, e1, v):
    t = np.clip((v - np.float32(e0)) / np.float32(e1 - e0), 0.0, 1.0)
    return t * t * (np.float32(3.0) - np.float32(2.0) * t)


def hash_noise(x, y, z, freq=1.0):
    fx = x * np.float32(freq)
    fy = y * np.float32(freq)
    fz = z * np.float32(freq)
    v = (
        np.sin(fx * np.float32(12.9898) + fy * np.float32(78.233) + fz * np.float32(37.719))
        * np.float32(43758.5453)
    )
    return v - np.floor(v)


def smooth_fbm(x, y, z, scale=18.0):
    sx, sy, sz = x * np.float32(scale), y * np.float32(scale), z * np.float32(scale)
    n1 = np.sin(sx * 1.1 + sy * 0.7) * np.cos(sz * 1.3 - sx * 0.5)
    n2 = np.sin(sy * 2.3 + sz * 1.9 + 1.4) * np.cos(sx * 2.1 + sz * 0.8)
    n3 = np.sin(sx * 4.7 - sz * 3.9 + 2.7) * np.cos(sy * 4.3 + sx * 1.7)
    return np.float32(0.55) * n1 + np.float32(0.30) * n2 + np.float32(0.15) * n3


def box_sum_3d(arr, rad):
    """Exact O(N) separable 3D box sum with zero padding (float32)."""
    k = 2 * rad + 1
    out = arr.astype(np.float32, copy=False)
    for axis in (0, 1, 2):
        pad = [(0, 0), (0, 0), (0, 0)]
        pad[axis] = (rad + 1, rad)
        p = np.pad(out, pad, mode="constant", constant_values=0.0)
        cs = np.cumsum(p, axis=axis, dtype=np.float32)
        sl_hi = [slice(None)] * 3
        sl_lo = [slice(None)] * 3
        sl_hi[axis] = slice(k, None)
        sl_lo[axis] = slice(0, -k)
        out = cs[tuple(sl_hi)] - cs[tuple(sl_lo)]
    return out


# ---------------------------------------------------------------------------
# Shared Anatomical SDF Helpers (Evaluated in Unified Rest-Pose World Space)
# ---------------------------------------------------------------------------
def _torso_core_sdf(x, y, z):
    """Unified lean muscular warrior torso + pelvis core SDF in rest-pose world coords.

    z = 0.78 (crotch) .. 1.415 (trapezius-to-neck sweep).
    """
    ax = np.abs(x)

    # Athletic ribcage tapering cleanly into a narrow lean waist
    # IMPORTANT: End ribcage capsule at z=1.225 (so its spherical top cap never domes up into the neck!)
    # and bridge the upper shoulder shelf cleanly with a horizontal torso bar at z=1.305!
    d_rib = sd_ellip_capsule(x, y, z, 0.0, -0.006, 1.065, 0.0, -0.008, 1.225, 0.118, 0.084, 0.162, 0.094)
    d_sh_bar = sd_capsule(ax, y, z, 0.0, -0.006, 1.298, 0.155, -0.008, 1.305, 0.058, 0.044)
    d_rib = smin(d_rib, d_sh_bar, 0.028)
    # Trim top of upper chest cleanly at collarbone height (sloping gently downward toward shoulders)
    chest_roof = np.float32(1.348) - np.float32(0.08) * ax
    d_rib = smax(d_rib, z - chest_roof, 0.020)

    d_waist = sd_ellip_capsule(x, y, z, 0.0, -0.004, 0.895, 0.0, -0.005, 1.100, 0.136, 0.088, 0.118, 0.080)
    d = smin(d_rib, d_waist, 0.034)

    # Pelvis basin & hip sockets
    d_pelvis = sd_ellipsoid(x, y, z, 0.0, -0.008, 0.868, 0.144, 0.092, 0.090)
    d_pubis = sd_ellipsoid(x, y, z, 0.0, 0.018, 0.816, 0.070, 0.064, 0.062)
    d = smin(d, d_pelvis, 0.026)
    d = smin(d, d_pubis, 0.022)

    # Lean firm glutes (rear pelvis)
    d_glute = sd_ellipsoid(ax, y, z, 0.066, -0.044, 0.858, 0.072, 0.058, 0.076)
    d = smin(d, d_glute, 0.020)
    cleft = sd_capsule(x, y, z, 0.0, -0.098, 0.795, 0.0, -0.095, 0.916, 0.013, 0.010)
    d = smax(d, -cleft, 0.010)

    # Broad, organic, athletic male pectorals (curved angled warrior chest — NOT flat bricks!)
    # Gently tilted backward toward collarbone with crisp lower-outer muscular shelf
    pec_z = np.float32(1.258) + np.float32(0.014) * smoothstep(0.04, 0.16, ax)
    y_pec_tilt = y + np.float32(0.28) * (z - np.float32(1.250))
    d_pec = sd_ellipsoid(ax, y_pec_tilt, z, 0.080, 0.056, pec_z, 0.084, 0.044, 0.050)
    # Subtle pectoral sweep extending out into anterior deltoid
    d_pec_tie = sd_capsule(ax, y, z, 0.118, 0.054, 1.278, 0.184, 0.022, 1.312, 0.032, 0.028)
    d = smin(d, smin(d_pec, d_pec_tie, 0.018), 0.020)
    # Subtle natural sternal furrow & lower pectoral crease
    d_stern = sd_capsule(x, y, z, 0.0, 0.104, 1.216, 0.0, 0.096, 1.314, 0.008, 0.007)
    d = smax(d, -d_stern, 0.018)
    d_underpec = sd_capsule(ax, y, z, 0.022, 0.100, 1.208, 0.145, 0.076, 1.224, 0.009, 0.008)
    d = smax(d, -d_underpec, 0.012)

    # Crisp sculpted clavicles (naturally framing the shallow suprasternal dip)
    d_clav = sd_capsule(ax, y, z, 0.022, 0.056, 1.334, 0.178, 0.004, 1.334, 0.012, 0.014)
    d = smin(d, d_clav, 0.014)

    # Lean athletic trapezius sloping smoothly (~20 deg) from neck base out to deltoid cap (NO dip!)
    d_trap_hi = sd_capsule(ax, y, z, 0.042, -0.014, 1.388, 0.182, -0.006, 1.334, 0.031, 0.029)
    d_trap_mid = sd_capsule(ax, y, z, 0.028, -0.032, 1.368, 0.122, -0.038, 1.275, 0.035, 0.032)
    d = smin(d, d_trap_hi, 0.026)
    d = smin(d, d_trap_mid, 0.022)

    # Latissimus dorsi (V-taper wings)
    d_lat = sd_capsule(ax, y, z, 0.156, -0.034, 1.268, 0.102, -0.044, 1.045, 0.042, 0.026)
    d = smin(d, d_lat, 0.024)

    # Sculpted dorsal anatomy: scapulae ridges & erector spinae + spinal furrow
    d_scap = sd_ellipsoid(ax, y, z, 0.082, -0.072, 1.258, 0.056, 0.030, 0.066)
    d_erector = sd_capsule(ax, y, z, 0.038, -0.066, 0.960, 0.044, -0.070, 1.225, 0.032, 0.030)
    d = smin(d, d_scap, 0.018)
    d = smin(d, d_erector, 0.018)
    d_spine = sd_capsule(x, y, z, 0.0, -0.104, 0.935, 0.0, -0.112, 1.345, 0.016, 0.014)
    d = smax(d, -d_spine, 0.012)

    # Lean warrior rectus abdominis (flat, recessed behind pecs, subtle natural separation!)
    for (az, arx, ary, arz, ay) in (
        (1.162, 0.035, 0.019, 0.027, 0.075),  # upper abs
        (1.096, 0.033, 0.019, 0.027, 0.076),  # mid abs
        (1.030, 0.031, 0.018, 0.027, 0.074),  # lower-mid abs
        (0.956, 0.032, 0.017, 0.042, 0.068),  # lower tapered rectus
    ):
        d_ab = sd_ellipsoid(ax, y, z, 0.036, ay, az, arx, ary, arz)
        d = smin(d, d_ab, 0.014)
    # Gentle linea alba & semilunaris
    d_alba = sd_capsule(x, y, z, 0.0, 0.095, 0.945, 0.0, 0.097, 1.195, 0.008, 0.008)
    d = smax(d, -d_alba, 0.010)
    d_semi = sd_capsule(ax, y, z, 0.076, 0.084, 0.975, 0.080, 0.088, 1.175, 0.009, 0.009)
    d = smax(d, -d_semi, 0.010)
    # Subtle navel
    d_navel = sd_sphere(x, y, z, 0.0, 0.092, 0.992, 0.007)
    d = smax(d, -d_navel, 0.005)

    # Tight lean external obliques & Apollo's belt (iliac V-cut)
    d_obl = sd_capsule(ax, y, z, 0.114, 0.020, 1.075, 0.124, 0.024, 0.955, 0.028, 0.030)
    d = smin(d, d_obl, 0.018)
    d_vcut = sd_capsule(ax, y, z, 0.114, 0.062, 0.942, 0.044, 0.082, 0.855, 0.009, 0.008)
    d = smax(d, -d_vcut, 0.008)

    # Very subtle serratus anterior rib hint (barely 2mm ripple, natural not gill-bars!)
    for idx, rz in enumerate((1.176, 1.146, 1.116)):
        d_ser = sd_capsule(
            ax, y, z,
            0.104 + idx * 0.003, 0.052 - idx * 0.003, rz + 0.004,
            0.136 - idx * 0.004, 0.018 - idx * 0.003, rz - 0.004,
            0.0075, 0.007,
        )
        d = smin(d, d_ser, 0.014)

    # Natural armpit hollow
    d_pit = sd_ellipsoid(ax, y, z, 0.192, 0.006, 1.242, 0.032, 0.052, 0.042)
    d = smax(d, -d_pit, 0.016)

    # Clean groin arch underneath pelvis
    d_groin = sd_ellipsoid(ax, y, z, 0.105, 0.0, 0.775, 0.062, 0.095, 0.066)
    d = smax(d, -d_groin, 0.012)

    return d


def _neck_core_sdf(x, y, z):
    """Strong athletic neck column with subtle SCM tendons & Adam's apple (z = 1.325..1.500)."""
    ax = np.abs(x)
    d = sd_ellip_capsule(x, y, z, 0.0, -0.002, 1.325, 0.0, 0.006, 1.500, 0.050, 0.050, 0.045, 0.047)
    # Integrated sternocleidomastoid V-tendons from behind ears down to clavicles
    d_scm = sd_capsule(ax, y, z, 0.032, -0.006, 1.468, 0.013, 0.044, 1.342, 0.010, 0.009)
    d = smin(d, d_scm, 0.014)
    # Rear nuchal column
    d_nape = sd_capsule(ax, y, z, 0.026, -0.024, 1.344, 0.018, -0.024, 1.472, 0.024, 0.020)
    d = smin(d, d_nape, 0.016)
    # Subtle Adam's apple
    d_adam = sd_ellipsoid(x, y, z, 0.0, 0.046, 1.426, 0.009, 0.008, 0.012)
    d = smin(d, d_adam, 0.010)
    return d


# ---------------------------------------------------------------------------
# Individual Articulated Part Builders
# ---------------------------------------------------------------------------
def build_part_grid(origin, bounds, vox):
    ox, oy, oz = origin
    (x0, x1), (y0, y1), (z0, z1) = bounds
    xs = np.arange(x0, x1 + vox * 0.5, vox, dtype=np.float32) + np.float32(ox)
    ys = np.arange(y0, y1 + vox * 0.5, vox, dtype=np.float32) + np.float32(oy)
    zs = np.arange(z0, z1 + vox * 0.5, vox, dtype=np.float32) + np.float32(oz)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    return X, Y, Z, (float(xs[0] - ox), float(ys[0] - oy), float(zs[0] - oz))


def _skin_color(X, Y, Z, occ, part_tag="body", seed_offset=0.0):
    """Dark gritty medieval warrior skin RGB (uint8) with clean, artifact-free AO."""
    # Scale-invariant 3D ambient occlusion:
    # Tight threshold >= 0.72 eliminates topographic contour rings on gentle slopes!
    n_tight = box_sum_3d(occ, 2) / np.float32(125.0)
    n_wide = box_sum_3d(occ, 7) / np.float32(3375.0)
    ao_t = np.clip((n_tight - np.float32(0.72)) / np.float32(0.26), 0.0, 1.0)
    ao_w = np.clip((n_wide - np.float32(0.54)) / np.float32(0.38), 0.0, 1.0)
    ao = np.float32(1.0) - np.float32(0.20) * ao_w - np.float32(0.08) * ao_t

    # Subtle grime/road-dust darkening toward ankles & feet
    z_norm = np.clip(Z / np.float32(1.71), 0.0, 1.0)
    dirt_low = smoothstep(0.26, 0.0, z_norm)

    # Very subtle organic skin warmth variation (NO harsh wood-grain streaks!)
    fbm = smooth_fbm(X + np.float32(seed_offset), Y, Z, scale=14.0)
    micro = (hash_noise(X, Y, Z, freq=600.0) - np.float32(0.5)) * np.float32(0.010)

    ax = np.abs(X)
    ruddy = np.zeros_like(X)
    scar_val = np.zeros_like(X)
    if part_tag in ("shin", "thigh"):
        ruddy += np.float32(0.35) * np.exp(-((Z - 0.455) ** 2 / 0.0020 + (Y - 0.03) ** 2 / 0.003))
    elif part_tag in ("upper_arm", "forearm"):
        ruddy += np.float32(0.30) * np.exp(-((Z - 1.020) ** 2 / 0.0020 + (Y + 0.03) ** 2 / 0.003))
    elif part_tag == "hand":
        ruddy += np.float32(0.35) * smoothstep(0.75, 0.63, Z)
    elif part_tag == "foot":
        ruddy += np.float32(0.30) * smoothstep(0.08, 0.14, Y)
    elif part_tag == "chest":
        # Understated anatomical areola/nipple tone
        nip = np.exp(-((ax - 0.104) ** 2 + (Z - 1.230) ** 2) / np.float32(0.00009)) * smoothstep(0.08, 0.102, Y)
        ruddy += np.float32(0.55) * nip
        # Faint weathered diagonal sword scar across right chest/ribs
        sc_line = np.abs((X - 0.058) * 0.72 + (Z - 1.215) * 0.69)
        sc_len = smoothstep(0.072, 0.018, np.abs((X - 0.058) * 0.69 - (Z - 1.215) * 0.72))
        scar_val = np.exp(-(sc_line ** 2) / np.float32(0.000008)) * sc_len * smoothstep(0.06, 0.095, Y)
        # Very faint sternum hair shadow haze
        chst = (
            np.exp(-((ax / 0.090) ** 2 + ((Z - 1.245) / 0.080) ** 2))
            * smoothstep(0.078, 0.104, Y)
            * np.clip(fbm + np.float32(0.45), 0.0, 1.0)
        )
        ao = ao - np.float32(0.040) * chst

    # Weathered dark-medieval northern warrior skin (desaturated olive-tan, realistic)
    r = np.float32(0.695) + np.float32(0.016) * fbm + micro + np.float32(0.035) * ruddy - np.float32(0.09) * dirt_low
    g = np.float32(0.535) + np.float32(0.013) * fbm + micro - np.float32(0.012) * ruddy - np.float32(0.08) * dirt_low
    b = np.float32(0.440) + np.float32(0.011) * fbm + micro - np.float32(0.016) * ruddy - np.float32(0.07) * dirt_low

    # Pale scar highlight
    r = r + np.float32(0.11) * scar_val
    g = g + np.float32(0.09) * scar_val
    b = b + np.float32(0.08) * scar_val

    # Deepen crevices with cool-umber shadow shift
    sh = np.clip((np.float32(1.0) - ao) * np.float32(2.2), 0.0, 1.0)
    r = r * ao - np.float32(0.035) * sh
    g = g * ao - np.float32(0.042) * sh
    b = b * ao - np.float32(0.030) * sh

    rgb = np.stack([
        np.clip(r * 255.0, 0, 255).astype(np.uint8),
        np.clip(g * 255.0, 0, 255).astype(np.uint8),
        np.clip(b * 255.0, 0, 255).astype(np.uint8),
    ], axis=-1)
    return rgb, ao


def build_pelvis(origins, vox, with_loincloth=True):
    """Pelvis + waist transition + dark weathered medieval linen smallclothes/loinwrap."""
    orig = origins["pelvis"]  # (0, 0, 0.88)
    # Generous X bounds (-0.200..0.200) so smallclothes wrap 100% cleanly around outer hips/thighs!
    X, Y, Z, local_min = build_part_grid(orig, ((-0.200, 0.200), (-0.130, 0.130), (-0.155, 0.145)), vox)
    d_torso = _torso_core_sdf(X, Y, Z)
    d = d_torso.copy()

    # Smooth curved upper split bowl + inner core ball at waist joint (z = 1.00)
    r_core = np.sqrt(X * X + Y * Y + (Z - np.float32(1.000)) ** 2)
    d_cut_top = Z - np.float32(1.004) - np.float32(0.018) * smoothstep(0.09, 0.02, np.sqrt(X * X + Y * Y))
    d = smax(d, d_cut_top, 0.006)
    d_joint_core = r_core - np.float32(0.072)
    d = np.minimum(d, np.maximum(d_joint_core, d_torso + np.float32(0.004)))

    # Cut cleanly below hip sockets
    ax = np.abs(X)
    d_leg_cut = np.float32(0.818) - Z - np.float32(0.048) * smoothstep(0.055, 0.015, ax)
    d = smax(d, d_leg_cut, 0.008)

    occ = d <= 0.0
    mat = np.full(occ.shape, MAT_SKIN, dtype=np.uint8)

    # Gritty medieval dark linen smallclothes / loincloth wrap (low-profile, medieval RPG silhouette!)
    cloth_mask = np.zeros_like(occ)
    if with_loincloth:
        # Include short upper-thigh wraps (so it looks like rugged medieval smallclothes/loinwrap, NOT briefs!)
        d_leg_l = sd_ellip_capsule(X, Y, Z, -0.105, -0.002, 0.860, -0.105, 0.0, 0.720, 0.076, 0.080, 0.068, 0.072)
        d_leg_r = sd_ellip_capsule(X, Y, Z, 0.105, -0.002, 0.860, 0.105, 0.0, 0.720, 0.076, 0.080, 0.068, 0.072)
        d_wrap_base = smin(d_torso, np.minimum(d_leg_l, d_leg_r), 0.016)

        fold = (
            np.float32(0.0022) * np.sin(X * 48.0 + Z * 24.0)
            + np.float32(0.0016) * np.cos(X * 32.0 - Z * 36.0 + Y * 20.0)
        )
        hem_top = np.float32(0.942) + np.float32(0.004) * np.cos(X * 16.0)
        # Straight-ish weathered medieval shorts hem around upper thigh (z = 0.765) + slight center loin-drape
        hem_bot = (
            np.float32(0.768)
            + np.float32(0.006) * np.sin(X * 36.0 + Y * 22.0)
            - np.float32(0.022) * smoothstep(0.070, 0.035, ax) * smoothstep(0.01, 0.07, Y)
        )
        d_shell = d_wrap_base - (np.float32(0.0042) + fold)
        d_band = np.maximum(Z - hem_top, hem_bot - Z)
        d_cloth = smax(d_shell, d_band, 0.003)

        # Worn dark leather/hemp belt cord at waist
        d_cord = np.maximum(
            np.abs(d_torso - np.float32(0.0052)) - np.float32(0.0040),
            np.abs(Z - (hem_top - np.float32(0.006))) - np.float32(0.0070),
        )
        d_knot = sd_ellipsoid(X, Y, Z, 0.036, 0.092, hem_top - 0.007, 0.011, 0.010, 0.010)
        d_cloth = np.minimum(d_cloth, np.minimum(d_cord, d_knot))

        cloth_mask = d_cloth <= 0.0
        occ = occ | cloth_mask
        mat[cloth_mask] = MAT_CLOTH

    rgb, ao = _skin_color(X, Y, Z, occ, part_tag="pelvis")
    if with_loincloth:
        # Dark weathered medieval roughspun charcoal-umber cloth (#342b23 .. #4c4034)
        weave = (
            np.float32(0.025) * np.sin(X * 320.0) * np.sin(Z * 320.0)
            + np.float32(0.045) * smooth_fbm(X, Y, Z, scale=28.0)
        )
        fray = smoothstep(0.805, 0.750, Z)
        is_cord = (Z > 0.924) & (Z < 0.946) & cloth_mask
        cr = np.clip((np.float32(0.255) + weave - np.float32(0.045) * fray) * ao, 0.05, 0.95)
        cg = np.clip((np.float32(0.215) + weave * 0.85 - np.float32(0.038) * fray) * ao, 0.04, 0.95)
        cb = np.clip((np.float32(0.180) + weave * 0.75 - np.float32(0.030) * fray) * ao, 0.04, 0.95)
        cr = np.where(is_cord, cr * np.float32(0.62), cr)
        cg = np.where(is_cord, cg * np.float32(0.58), cg)
        cb = np.where(is_cord, cb * np.float32(0.54), cb)
        rgb[cloth_mask, 0] = (cr[cloth_mask] * 255.0).astype(np.uint8)
        rgb[cloth_mask, 1] = (cg[cloth_mask] * 255.0).astype(np.uint8)
        rgb[cloth_mask, 2] = (cb[cloth_mask] * 255.0).astype(np.uint8)

    return occ, rgb, mat, local_min


def build_chest(origins, vox):
    """Muscular upper torso flowing organically into traps/neck base with smooth shoulder sockets."""
    orig = origins["chest"]  # (0, 0, 1.00)
    # Taller top bound (z_world up to 1.445) so sloping trapezius is NEVER flat-clipped!
    X, Y, Z, local_min = build_part_grid(orig, ((-0.220, 0.220), (-0.135, 0.135), (-0.065, 0.445)), vox)
    d = _torso_core_sdf(X, Y, Z)

    # Blend smoothly into the lower neck base so chest-to-neck is completely seamless!
    d_n = _neck_core_sdf(X, Y, Z)
    neck_top = np.float32(1.375) - np.float32(0.012) * smoothstep(-0.04, 0.05, Y)
    d = smin(d, smax(d_n, Z - neck_top, 0.016), 0.018)

    # Lower cut at waist joint (z = 1.00) with rounded belly overlap socket
    d_bot = np.float32(0.986) - Z - np.float32(0.022) * smoothstep(0.10, 0.03, np.sqrt(X * X + Y * Y))
    d = smax(d, d_bot, 0.008)

    # Smooth rounded shoulder socket so upper_arm deltoid sits flush over the acromion
    ax = np.abs(X)
    sh_dist = np.sqrt((ax - np.float32(0.195)) ** 2 + Y * Y + (Z - np.float32(1.310)) ** 2)
    d_sh_trim = ax - np.float32(0.194) - np.float32(0.022) * smoothstep(0.072, 0.028, sh_dist)
    d = smax(d, d_sh_trim, 0.014)

    occ = d <= 0.0
    mat = np.full(occ.shape, MAT_SKIN, dtype=np.uint8)
    rgb, _ = _skin_color(X, Y, Z, occ, part_tag="chest")
    return occ, rgb, mat, local_min


def build_neck(origins, vox):
    """Strong visible athletic neck (z = 1.33..1.505, parented to neck joint at z = 1.36)."""
    orig = origins["neck"]  # (0, 0, 1.36)
    X, Y, Z, local_min = build_part_grid(orig, ((-0.088, 0.088), (-0.088, 0.088), (-0.045, 0.155)), vox)
    d = _neck_core_sdf(X, Y, Z)
    # Rounded base plug seated inside chest collar
    d_cap = sd_sphere(X, Y, Z, 0.0, -0.004, 1.352, 0.056)
    d = smin(d, d_cap, 0.012)
    d = smax(d, np.float32(1.325) - Z, 0.008)
    d = smax(d, Z - np.float32(1.500), 0.008)

    occ = d <= 0.0
    mat = np.full(occ.shape, MAT_SKIN, dtype=np.uint8)
    rgb, _ = _skin_color(X, Y, Z, occ, part_tag="neck")
    return occ, rgb, mat, local_min


def _eval_strand_chain(X, Y, Z, pts, radii):
    """Evaluate union of tapered capsules along a 3D polyline."""
    d = None
    for i in range(len(pts) - 1):
        ax, ay, az = pts[i]
        bx, by, bz = pts[i + 1]
        seg = sd_capsule(X, Y, Z, ax, ay, az, bx, by, bz, radii[i], radii[i + 1])
        d = seg if d is None else np.minimum(d, seg)
    return d


def build_head_and_hair(origins, vox):
    """Gritty handsome medieval warrior head + lush, seamless, medium-length flowing dark hair!

    Parented to `neck` (origin = (0, 0, 1.36)).
    Head lifted cleanly onto the neck: chin at z = 1.462, crown at z = 1.702 (~145 voxels tall for head alone!),
    flowing layered dark hair cascades naturally down over the nape & upper shoulders (z = 1.325..1.712)
    with ZERO bald temple patches and sharp tapered wind-swept tips!
    """
    orig = origins["neck"]  # (0, 0, 1.36)
    # Local z: -0.055 .. +0.365 -> world z = 1.305 .. 1.725
    X, Y, Z, local_min = build_part_grid(
        orig,
        ((-0.148, 0.148), (-0.175, 0.145), (-0.055, 0.365)),
        vox,
    )
    ax = np.abs(X)

    # Vertical shift dz = +0.014 -> textbook ~9.5 cm heroic male neck (7.5-head proportions!)
    DZ = 0.014

    # --- 1. Sculpted Handsome Gritty Medieval Face & Skull ---
    # Clean cranial dome + noble forehead vault
    d_cranium = sd_ellipsoid(X, Y, Z, 0.0, -0.004, 1.580 + DZ, 0.077, 0.094, 0.096)
    d_forehead = sd_ellipsoid(X, Y, Z, 0.0, 0.034, 1.578 + DZ, 0.067, 0.062, 0.066)
    d_head = smin(d_cranium, d_forehead, 0.022)

    # Clean, chiseled masculine face & jaw plane (handsome Witcher/Aragorn bone structure — NO gaunt holes!)
    d_midface = sd_ellip_capsule(X, Y, Z, 0.0, 0.026, 1.462 + DZ, 0.0, 0.020, 1.556 + DZ, 0.050, 0.066, 0.067, 0.072)
    d_jaw_line = sd_capsule(ax, Y, Z, 0.056, 0.014, 1.498 + DZ, 0.024, 0.074, 1.448 + DZ, 0.022, 0.019)
    d_chin = sd_ellipsoid(X, Y, Z, 0.0, 0.078, 1.448 + DZ, 0.025, 0.025, 0.020)
    d_head = smin(d_head, d_midface, 0.020)
    d_head = smin(d_head, d_jaw_line, 0.016)
    d_head = smin(d_head, d_chin, 0.014)

    # Smooth integrated cheekbone plane (subtle, flush, natural)
    d_cheek = sd_ellipsoid(ax, Y, Z, 0.042, 0.054, 1.518 + DZ, 0.032, 0.022, 0.028)
    d_head = smin(d_head, d_cheek, 0.028)

    # Strong brooding supraorbital brow ridge casting natural shadow over deep-set eyes
    d_brow = sd_capsule(ax, Y, Z, 0.007, 0.091, 1.564 + DZ, 0.056, 0.074, 1.559 + DZ, 0.013, 0.011)
    d_head = smin(d_head, d_brow, 0.012)

    # Smooth recessed orbital sockets
    d_socket = sd_ellipsoid(ax, Y, Z, 0.030, 0.095, 1.545 + DZ, 0.020, 0.018, 0.0115)
    d_head = smax(d_head, -d_socket, 0.010)

    # Eyeballs nestled deep in sockets + HEAVY-LIDDED brooding upper eyelids (overlapping top 30% of iris!)
    d_eyeball = sd_sphere(ax, Y, Z, 0.0295, 0.0805, 1.5450 + DZ, 0.0126)
    d_ulid = sd_capsule(ax, Y, Z, 0.014, 0.090, 1.5498 + DZ, 0.045, 0.082, 1.5512 + DZ, 0.0062, 0.0052)
    d_llid = sd_capsule(ax, Y, Z, 0.017, 0.087, 1.5382 + DZ, 0.043, 0.081, 1.5390 + DZ, 0.0044, 0.0040)
    d_head = smin(d_head, d_ulid, 0.0055)
    d_head = smin(d_head, d_llid, 0.0055)

    # Straight, noble, rugged medieval nose
    d_nbridge = sd_capsule(X, Y, Z, 0.0, 0.090, 1.558 + DZ, 0.0, 0.112, 1.512 + DZ, 0.0095, 0.0088)
    d_ntip = sd_ellipsoid(X, Y, Z, 0.0, 0.113, 1.511 + DZ, 0.0098, 0.0098, 0.0082)
    d_nala = sd_ellipsoid(ax, Y, Z, 0.0115, 0.102, 1.509 + DZ, 0.0072, 0.0078, 0.0062)
    d_nose = smin(smin(d_nbridge, d_ntip, 0.007), d_nala, 0.006)
    d_head = smin(d_head, d_nose, 0.008)
    d_nostril = sd_ellipsoid(ax, Y, Z, 0.0076, 0.105, 1.504 + DZ, 0.0036, 0.0048, 0.0034)
    d_head = smax(d_head, -d_nostril, 0.0025)

    # Sculpted stoic masculine lips (full organic upper & lower lip forms — ZERO harsh puppet slit!)
    d_muzzle = sd_ellipsoid(X, Y, Z, 0.0, 0.074, 1.482 + DZ, 0.036, 0.028, 0.025)
    d_head = smin(d_head, d_muzzle, 0.018)
    d_ulip = sd_capsule(ax, Y, Z, 0.002, 0.0975, 1.4848 + DZ, 0.022, 0.088, 1.4818 + DZ, 0.0052, 0.0032)
    d_llip = sd_capsule(ax, Y, Z, 0.002, 0.0970, 1.4776 + DZ, 0.020, 0.088, 1.4786 + DZ, 0.0056, 0.0032)
    d_head = smin(d_head, d_ulip, 0.005)
    d_head = smin(d_head, d_llip, 0.005)
    # Ultra-gentle lip parting indentation (barely 0.5mm, never a dark carved trench!)
    d_mline = sd_capsule(ax, Y, Z, 0.0, 0.1025, 1.4812 + DZ, 0.023, 0.092, 1.4802 + DZ, 0.0012, 0.0010)
    d_head = smax(d_head, -d_mline, 0.004)
    # Soft organic chin-to-lip contour (shallow curve, NO dark slot above chin!)
    d_mento = sd_capsule(ax, Y, Z, 0.0, 0.1035, 1.467 + DZ, 0.018, 0.095, 1.466 + DZ, 0.0042, 0.0038)
    d_head = smax(d_head, -d_mento, 0.012)

    # Sculpted ears
    d_ear = sd_ellipsoid(ax, Y, Z, 0.077, -0.004, 1.532 + DZ, 0.010, 0.018, 0.026)
    d_ear_in = sd_ellipsoid(ax, Y, Z, 0.084, 0.000, 1.532 + DZ, 0.007, 0.009, 0.015)
    d_ear = smax(d_ear, -d_ear_in, 0.003)
    d_head = smin(d_head, d_ear, 0.006)

    # Clean upper neck collar inside head so tilting never opens a gap under jaw/occiput
    d_neck_plug = sd_ellip_capsule(X, Y, Z, 0.0, -0.002, 1.435, 0.0, 0.005, 1.488 + DZ, 0.044, 0.046, 0.044, 0.046)
    d_head = smin(d_head, d_neck_plug, 0.012)

    # --- 2. Lush, Seamless, Medium-Length Flowing Dark Medieval Hair ---
    wave_scalp = (
        np.float32(0.0026) * np.sin(X * 72.0 + Y * 30.0)
        + np.float32(0.0016) * np.cos(X * 130.0 - Z * 35.0)
    )
    d_crown = sd_ellipsoid(X, Y, Z, 0.0, -0.008, 1.588 + DZ, 0.090, 0.107, 0.097) + wave_scalp

    # Natural masculine squared-oval hairline (NO rigid triangular tent!) + irregular organic brow edge
    part_dip = np.float32(0.006) * np.exp(-((X + np.float32(0.022)) ** 2) / np.float32(0.0005))
    brow_irreg = np.float32(0.0055) * np.sin(X * 95.0 + 0.7) + np.float32(0.0035) * np.cos(X * 185.0)
    d_face_open = sd_ellipsoid(X, Y, Z + part_dip, 0.0, 0.090, 1.526 + DZ, 0.078, 0.072, 0.102)
    # Flatten upper hairline gently across the forehead so it never forms a sharp triangle peak
    d_face_open = smax(d_face_open, Z - (np.float32(1.608 + DZ) + brow_irreg), 0.014)
    d_crown = smax(d_crown, -d_face_open, 0.010)
    d_crown = smax(d_crown, np.float32(1.488 + DZ) - Z, 0.016)

    # Continuous Flowing Layered Back & Side Hair Curtain (soft natural wave drape, not stiff spikes!)
    z_top_m = np.float32(1.620 + DZ)
    z_bot_m = np.float32(1.355) + np.float32(0.068) * smoothstep(0.02, 0.125, ax)
    u_flow = np.clip((z_top_m - Z) / np.maximum(np.float32(0.04), z_top_m - z_bot_m), 0.0, 1.0)
    sway_y = np.float32(-0.088) - np.float32(0.032) * u_flow + np.float32(0.010) * np.sin(u_flow * 4.2 + X * 14.0)
    curtain_rx = np.float32(0.088) + np.float32(0.030) * np.sin(u_flow * 2.1) - np.float32(0.014) * u_flow * u_flow
    curtain_thick = np.float32(0.026) * (np.float32(1.0) - np.float32(0.58) * u_flow * u_flow)
    wrap_y = sway_y + np.float32(0.086) * (ax / np.maximum(curtain_rx, np.float32(0.05))) ** 2
    lock_wave = (
        np.float32(0.0048) * np.sin(X * 118.0 + np.float32(2.8) * np.sin(Z * 24.0))
        + np.float32(0.0028) * np.cos(X * 195.0 - Z * 18.0)
    )
    d_y_shell = np.abs(Y - wrap_y) - (curtain_thick + lock_wave)
    d_x_shell = ax - (curtain_rx + np.float32(0.006) * np.sin(Z * 28.0 + X * 18.0))
    feather = np.float32(0.018) * np.sin(X * 98.0 + 0.5) + np.float32(0.010) * np.cos(X * 185.0)
    d_z_shell = np.maximum(Z - z_top_m, (z_bot_m + feather) - Z)
    d_curtain = smax(smax(d_y_shell, d_x_shell, 0.014), d_z_shell, 0.012)
    d_curtain = smax(d_curtain, Y - (np.float32(0.012) - np.float32(0.035) * u_flow), 0.014)

    d_hair = smin(d_crown, d_curtain, 0.014)

    # Organic Swept-Back Waves + Irregular Tousled Forehead/Temple Wisps (breaks hairline naturally!)
    flowing_locks = [
        ([(-0.024, 0.034, 1.644 + DZ), (-0.050, -0.010, 1.656 + DZ), (-0.070, -0.066, 1.634 + DZ), (-0.086, -0.106, 1.545 + DZ), (-0.094, -0.122, 1.430)],
         [0.013, 0.015, 0.014, 0.012, 0.003]),
        ([(0.018, 0.036, 1.646 + DZ), (0.046, -0.008, 1.658 + DZ), (0.068, -0.064, 1.636 + DZ), (0.086, -0.104, 1.545 + DZ), (0.096, -0.120, 1.425)],
         [0.013, 0.015, 0.014, 0.012, 0.003]),
        ([(-0.002, 0.018, 1.652 + DZ), (0.002, -0.038, 1.658 + DZ), (-0.006, -0.098, 1.630 + DZ), (-0.012, -0.128, 1.500), (-0.004, -0.136, 1.355)],
         [0.014, 0.016, 0.015, 0.013, 0.003]),
        # Irregular tousled forehead wisps (break up the geometric hairline!)
        ([(-0.022, 0.072, 1.618 + DZ), (-0.002, 0.086, 1.598 + DZ), (0.018, 0.090, 1.584 + DZ)],
         [0.010, 0.0075, 0.003]),
        ([(-0.026, 0.074, 1.616 + DZ), (-0.046, 0.082, 1.592 + DZ), (-0.056, 0.078, 1.572 + DZ)],
         [0.009, 0.0068, 0.0028]),
        ([(0.016, 0.078, 1.616 + DZ), (0.044, 0.084, 1.590 + DZ), (0.062, 0.074, 1.564 + DZ)],
         [0.009, 0.0065, 0.0028]),
        # Left temple & jawline curved flowing locks
        ([(-0.028, 0.060, 1.636 + DZ), (-0.066, 0.056, 1.600 + DZ), (-0.086, 0.026, 1.540 + DZ), (-0.092, -0.014, 1.468 + DZ), (-0.086, -0.052, 1.402)],
         [0.015, 0.014, 0.012, 0.009, 0.0028]),
        ([(-0.048, 0.066, 1.616 + DZ), (-0.072, 0.054, 1.572 + DZ), (-0.080, 0.032, 1.515 + DZ), (-0.074, 0.012, 1.466)],
         [0.010, 0.009, 0.007, 0.0024]),
        # Right temple & brow curved flowing locks
        ([(-0.010, 0.062, 1.640 + DZ), (0.040, 0.068, 1.614 + DZ), (0.078, 0.046, 1.560 + DZ), (0.092, 0.004, 1.484 + DZ), (0.090, -0.042, 1.400)],
         [0.015, 0.014, 0.013, 0.010, 0.0028]),
        ([(0.020, 0.072, 1.622 + DZ), (0.060, 0.066, 1.584 + DZ), (0.078, 0.040, 1.526 + DZ), (0.076, 0.018, 1.472)],
         [0.010, 0.009, 0.007, 0.0024]),
        # Soft curved back-shoulder cascading locks (flowing organically outward!)
        ([(-0.032, -0.104, 1.555 + DZ), (-0.048, -0.122, 1.460), (-0.054, -0.126, 1.365)], [0.013, 0.010, 0.0028]),
        ([(0.034, -0.104, 1.555 + DZ), (0.050, -0.120, 1.455), (0.058, -0.124, 1.360)], [0.013, 0.010, 0.0028]),
        ([(-0.068, -0.084, 1.550 + DZ), (-0.090, -0.100, 1.465), (-0.100, -0.102, 1.390)], [0.012, 0.009, 0.0028]),
        ([(0.068, -0.084, 1.550 + DZ), (0.092, -0.098, 1.462), (0.102, -0.100, 1.386)], [0.012, 0.009, 0.0028]),
        ([(0.002, -0.110, 1.550 + DZ), (0.008, -0.130, 1.448), (0.004, -0.134, 1.345)], [0.014, 0.011, 0.0028]),
    ]
    for pts, rads in flowing_locks:
        d_s = _eval_strand_chain(X, Y, Z, pts, rads)
        d_hair = smin(d_hair, d_s, 0.005)

    # Combine head skin, eyeballs, and hair cleanly
    skin_occ = d_head <= 0.0
    eye_occ = (d_eyeball <= 0.0) & (~skin_occ)
    hair_occ = (d_hair <= 0.0) & (~eye_occ)
    # Keep eyes, nose, and mouth strictly unobstructed
    face_protect = (Y > 0.056) & (ax < 0.054) & (Z > 1.440 + DZ) & (Z < 1.582 + DZ)
    hair_occ = hair_occ & (~face_protect)

    occ = skin_occ | eye_occ | hair_occ
    mat = np.full(occ.shape, MAT_SKIN, dtype=np.uint8)
    mat[eye_occ] = MAT_EYE
    mat[hair_occ] = MAT_HAIR

    # --- 3. Gritty Medieval Face & Hair Coloring ---
    rgb, ao = _skin_color(X, Y, Z, occ, part_tag="head")

    # A. Realistic dark 5-o'clock warrior stubble across jaw, chin, and upper lip
    stubble_jaw = (
        smoothstep(1.506 + DZ, 1.482 + DZ, Z)
        * smoothstep(1.425 + DZ, 1.444 + DZ, Z)
        * smoothstep(0.015, 0.052, Y)
        * smoothstep(0.072, 0.044, ax)
    )
    stubble_stache = (
        smoothstep(0.026, 0.016, ax)
        * smoothstep(1.502 + DZ, 1.492 + DZ, Z)
        * smoothstep(1.482 + DZ, 1.488 + DZ, Z)
        * smoothstep(0.078, 0.094, Y)
    )
    stubble_tex = np.float32(0.65) + np.float32(0.35) * hash_noise(X, Y, Z, freq=520.0)
    stubble = np.clip((stubble_jaw + stubble_stache) * stubble_tex, 0.0, 1.0)

    # B. Natural tapered dark-umber eyebrows following the supraorbital ridge
    brow_y = smoothstep(0.068, 0.085, Y)
    brow_curve = np.float32(1.564 + DZ) + np.float32(0.0025) * smoothstep(0.012, 0.036, ax) - np.float32(0.005) * smoothstep(0.036, 0.054, ax)
    brow_half_h = np.float32(0.0046) * (np.float32(1.0) - np.float32(0.55) * smoothstep(0.026, 0.052, ax))
    brow_w = (
        smoothstep(0.009, 0.013, ax)
        * smoothstep(0.054, 0.048, ax)
        * smoothstep(brow_half_h + 0.002, brow_half_h * 0.4, np.abs(Z - brow_curve))
        * brow_y
    )

    # C. Natural weathered masculine lips (tapered softly at corners — NO hard black bar!)
    lip_w = (
        smoothstep(0.026, 0.016, ax)
        * smoothstep(0.080, 0.090, Y)
        * smoothstep(1.473 + DZ, 1.478 + DZ, Z)
        * smoothstep(1.488 + DZ, 1.484 + DZ, Z)
    )
    mouth_seam_w = (
        smoothstep(0.024, 0.010, ax)
        * smoothstep(0.084, 0.092, Y)
        * smoothstep(0.0024, 0.0006, np.abs(Z - np.float32(1.4812 + DZ)))
    )

    # D. Brooding orbital eye shadow
    eye_shadow = np.exp(-((ax - 0.030) ** 2 / 0.00026 + (Z - (1.545 + DZ)) ** 2 / 0.00014)) * smoothstep(0.070, 0.092, Y)

    # E. Thin pale battle scar across left brow & cheekbone (x < 0)
    sc_d = np.abs((X + 0.036) * 0.85 - (Z - (1.548 + DZ)) * 0.52)
    sc_l = smoothstep(0.034, 0.010, np.abs((X + 0.036) * 0.52 + (Z - (1.548 + DZ)) * 0.85))
    face_scar = skin_occ & (sc_d < 0.0018) & (sc_l > 0.35) & (Y > 0.068) & (~eye_occ)

    rf = rgb[..., 0].astype(np.float32) / 255.0
    gf = rgb[..., 1].astype(np.float32) / 255.0
    bf = rgb[..., 2].astype(np.float32) / 255.0

    # Stubble (gritty dark medieval 5-o'clock jaw/chin shadow)
    rf = rf * (1.0 - 0.34 * stubble) + 0.12 * 0.34 * stubble
    gf = gf * (1.0 - 0.36 * stubble) + 0.10 * 0.36 * stubble
    bf = bf * (1.0 - 0.34 * stubble) + 0.09 * 0.34 * stubble

    # Orbital fatigue shadow
    rf *= (1.0 - 0.18 * eye_shadow)
    gf *= (1.0 - 0.22 * eye_shadow)
    bf *= (1.0 - 0.20 * eye_shadow)

    # Warm muted masculine lips & soft subtle center parting line
    rf = rf * (1.0 - 0.24 * lip_w) + 0.50 * 0.24 * lip_w
    gf = gf * (1.0 - 0.32 * lip_w) + 0.32 * 0.32 * lip_w
    bf = bf * (1.0 - 0.32 * lip_w) + 0.28 * 0.32 * lip_w
    rf = rf * (1.0 - 0.26 * mouth_seam_w)
    gf = gf * (1.0 - 0.30 * mouth_seam_w)
    bf = bf * (1.0 - 0.30 * mouth_seam_w)

    # Subtle healed scar
    rf = np.where(face_scar, np.minimum(0.76, rf * 1.09 + 0.02), rf)
    gf = np.where(face_scar, np.minimum(0.62, gf * 1.07 + 0.015), gf)
    bf = np.where(face_scar, np.minimum(0.54, bf * 1.06 + 0.015), bf)

    # Tapered dark eyebrows (blended cleanly into skin)
    rf = rf * (1.0 - 0.82 * brow_w) + (0.12 * ao) * 0.82 * brow_w
    gf = gf * (1.0 - 0.82 * brow_w) + (0.095 * ao) * 0.82 * brow_w
    bf = bf * (1.0 - 0.82 * brow_w) + (0.080 * ao) * 0.82 * brow_w

    # Detailed brooding eyes (deeply shadowed sclera + dark steel-umber iris + subtle catchlight)
    if np.any(eye_occ):
        ex = ax - np.float32(0.0295)
        ez = Z - np.float32(1.5450 + DZ)
        er = np.sqrt(ex * ex + ez * ez)
        lid_sh = smoothstep(1.5495 + DZ, 1.543 + DZ, Z)
        sr = np.float32(0.46) * (0.55 + 0.45 * lid_sh)
        sg = np.float32(0.41) * (0.55 + 0.45 * lid_sh)
        sb = np.float32(0.38) * (0.55 + 0.45 * lid_sh)
        is_iris = eye_occ & (er < 0.0060)
        is_limbal = eye_occ & (er >= 0.0048) & (er < 0.0062)
        is_pupil = eye_occ & (er < 0.0028)
        is_glint = eye_occ & (np.sqrt((ex - 0.0014) ** 2 + (ez - 0.0010) ** 2) < 0.0012)
        er_c = np.where(is_pupil, 0.04, np.where(is_limbal, 0.10, np.where(is_iris, 0.21, sr)))
        eg_c = np.where(is_pupil, 0.04, np.where(is_limbal, 0.11, np.where(is_iris, 0.23, sg)))
        eb_c = np.where(is_pupil, 0.05, np.where(is_limbal, 0.12, np.where(is_iris, 0.24, sb)))
        er_c = np.where(is_glint, 0.58, er_c)
        eg_c = np.where(is_glint, 0.60, eg_c)
        eb_c = np.where(is_glint, 0.62, eb_c)
        rf = np.where(eye_occ, er_c, rf)
        gf = np.where(eye_occ, eg_c, gf)
        bf = np.where(eye_occ, eb_c, bf)

    # Rich dark raven-espresso flowing hair with subtle flowing strand highlights
    if np.any(hair_occ):
        strand_tex = (
            np.float32(0.55) * np.sin(X * 195.0 + np.float32(2.2) * np.sin(Z * 24.0))
            + np.float32(0.45) * smooth_fbm(X, Y, Z, scale=28.0)
        )
        sheen = smoothstep(1.36, 1.70, Z) * np.float32(0.060) + np.float32(0.032) * np.clip(strand_tex, 0.0, 1.0)
        tip_dark = smoothstep(1.46, 1.33, Z) * np.float32(0.028)
        hr = np.clip((np.float32(0.145) + sheen - tip_dark) * ao, 0.025, 0.42)
        hg = np.clip((np.float32(0.112) + sheen * 0.86 - tip_dark * 0.8) * ao, 0.020, 0.34)
        hb = np.clip((np.float32(0.094) + sheen * 0.76 - tip_dark * 0.7) * ao, 0.018, 0.30)
        rf = np.where(hair_occ, hr, rf)
        gf = np.where(hair_occ, hg, gf)
        bf = np.where(hair_occ, hb, bf)

    rgb[..., 0] = np.clip(rf * 255.0, 0, 255).astype(np.uint8)
    rgb[..., 1] = np.clip(gf * 255.0, 0, 255).astype(np.uint8)
    rgb[..., 2] = np.clip(bf * 255.0, 0, 255).astype(np.uint8)
    return occ, rgb, mat, local_min


def build_upper_arm(origins, side, vox):
    """Seamless 3-head deltoid cap + lean biceps/triceps (NO artificial carved side slot!)."""
    s = -1.0 if side == "l" else 1.0
    orig = origins[f"shoulder_{side}"]  # (s*0.195, 0, 1.31)
    X, Y, Z, local_min = build_part_grid(orig, ((-0.082, 0.082), (-0.076, 0.076), (-0.325, 0.075)), vox)
    lx = (X - np.float32(orig[0])) * np.float32(s)
    ly = Y
    lz = Z - np.float32(orig[2])  # 0 at shoulder, -0.29 at elbow

    # Core humerus taper
    d = sd_ellip_capsule(lx, ly, lz, 0.0, 0.0, 0.006, 0.0, -0.002, -0.290, 0.047, 0.047, 0.036, 0.035)

    # Sculpted 3-head deltoid flowing smoothly downward from trapezius/acromion (NO shoulder hump!)
    d_delt_lat = sd_ellipsoid(lx, ly, lz, 0.006, -0.002, -0.020, 0.046, 0.046, 0.062)
    d_delt_ant = sd_capsule(lx, ly, lz, -0.024, 0.014, 0.008, 0.012, 0.016, -0.092, 0.034, 0.024)
    d_delt_post = sd_capsule(lx, ly, lz, -0.022, -0.020, 0.006, 0.010, -0.016, -0.092, 0.034, 0.024)
    d = smin(d, d_delt_lat, 0.016)
    d = smin(d, d_delt_ant, 0.014)
    d = smin(d, d_delt_post, 0.014)

    # Inner shoulder ball tucked cleanly inside chest socket
    d_sh_ball = sd_sphere(lx, ly, lz, -0.016, 0.0, 0.002, 0.046)
    d = smin(d, d_sh_ball, 0.012)

    # Lean biceps peak (front) & horseshoe triceps (back) — natural muscle contours!
    d_bi = sd_ellipsoid(lx, ly, lz, 0.002, 0.015, -0.158, 0.033, 0.033, 0.072)
    d_tri = sd_ellipsoid(lx, ly, lz, 0.004, -0.017, -0.152, 0.035, 0.033, 0.076)
    d = smin(d, d_bi, 0.016)
    d = smin(d, d_tri, 0.016)

    # Rounded elbow condyle core
    d_el = sd_sphere(lx, ly, lz, 0.0, -0.004, -0.290, 0.034)
    d = smin(d, d_el, 0.010)

    occ = d <= 0.0
    mat = np.full(occ.shape, MAT_SKIN, dtype=np.uint8)
    rgb, _ = _skin_color(X, Y, Z, occ, part_tag="upper_arm", seed_offset=1.7 if side == "l" else 3.1)
    return occ, rgb, mat, local_min


def build_forearm(origins, side, vox):
    """Brachioradialis muscular flare tapering cleanly into a sleek oval wrist."""
    s = -1.0 if side == "l" else 1.0
    orig = origins[f"elbow_{side}"]  # (s*0.195, 0, 1.02)
    X, Y, Z, local_min = build_part_grid(orig, ((-0.062, 0.062), (-0.062, 0.062), (-0.285, 0.045)), vox)
    lx = (X - np.float32(orig[0])) * np.float32(s)
    ly = Y
    lz = Z - np.float32(orig[2])  # 0 at elbow, -0.26 at wrist

    d_cap = sd_sphere(lx, ly, lz, 0.0, -0.003, 0.0, 0.034)
    d = sd_ellip_capsule(lx, ly, lz, 0.0, -0.002, 0.002, 0.0, 0.004, -0.262, 0.036, 0.035, 0.020, 0.026)
    d = smin(d, d_cap, 0.010)

    d_brach = sd_ellipsoid(lx, ly, lz, 0.009, 0.011, -0.072, 0.033, 0.033, 0.070)
    d_flex = sd_ellipsoid(lx, ly, lz, -0.007, -0.009, -0.088, 0.031, 0.031, 0.074)
    d = smin(d, d_brach, 0.016)
    d = smin(d, d_flex, 0.016)

    d_olec = sd_sphere(lx, ly, lz, 0.0, -0.024, -0.006, 0.016)
    d = smin(d, d_olec, 0.010)

    d_wrist = sd_ellipsoid(lx, ly, lz, 0.0, 0.004, -0.260, 0.019, 0.025, 0.018)
    d = smin(d, d_wrist, 0.008)

    occ = d <= 0.0
    mat = np.full(occ.shape, MAT_SKIN, dtype=np.uint8)
    rgb, _ = _skin_color(X, Y, Z, occ, part_tag="forearm", seed_offset=2.3 if side == "l" else 4.9)
    return occ, rgb, mat, local_min


def build_hand(origins, side, vox):
    """Sleek anatomical 5-fingered hand tapering seamlessly from wrist (NO boxy cuff!)."""
    s = -1.0 if side == "l" else 1.0
    orig = origins[f"hand_{side}"]  # (s*0.195, 0, 0.76)
    X, Y, Z, local_min = build_part_grid(orig, ((-0.052, 0.052), (-0.062, 0.072), (-0.165, 0.032)), vox)
    lx = (X - np.float32(orig[0])) * np.float32(s)
    ly = Y
    lz = Z - np.float32(orig[2])  # 0 at wrist, -0.035 at grip, -0.145 at fingertips

    # Tapered organic carpal/metacarpal palm matching distal wrist radius identically (ZERO wrist seam!)
    d = sd_ellip_capsule(lx, ly, lz, 0.0, 0.004, 0.014, 0.001, 0.004, -0.068, 0.020, 0.026, 0.014, 0.032)
    # Thenar & hypothenar palm muscle pads
    d_thenar = sd_ellipsoid(lx, ly, lz, -0.007, 0.022, -0.034, 0.014, 0.016, 0.024)
    d_hypo = sd_ellipsoid(lx, ly, lz, -0.004, -0.018, -0.044, 0.012, 0.013, 0.024)
    d = smin(d, d_thenar, 0.010)
    d = smin(d, d_hypo, 0.010)

    # 4 sculpted slightly-curled fingers (index -> pinky)
    finger_specs = [
        (0.024, 0.066, 0.0070),   # index
        (0.009, 0.072, 0.0072),   # middle
        (-0.007, 0.066, 0.0068),  # ring
        (-0.022, 0.052, 0.0060),  # pinky
    ]
    for fy, flen, fr in finger_specs:
        d_kn = sd_sphere(lx, ly, lz, 0.006, fy, -0.072, fr * 1.15)
        p0 = (0.003, fy, -0.072)
        p1 = (-0.004, fy, -0.072 - flen * 0.55)
        p2 = (-0.017, fy, -0.072 - flen * 0.96)
        d_f = np.minimum(
            sd_capsule(lx, ly, lz, *p0, *p1, fr, fr * 0.92),
            sd_capsule(lx, ly, lz, *p1, *p2, fr * 0.90, fr * 0.72),
        )
        d = smin(d, np.minimum(d_kn, d_f), 0.004)

    # Opposable thumb curving naturally forward-inward
    t0 = (-0.005, 0.026, -0.036)
    t1 = (-0.015, 0.046, -0.062)
    t2 = (-0.022, 0.044, -0.088)
    d_thumb = np.minimum(
        sd_capsule(lx, ly, lz, *t0, *t1, 0.0098, 0.0086),
        sd_capsule(lx, ly, lz, *t1, *t2, 0.0084, 0.0070),
    )
    d = smin(d, d_thumb, 0.005)

    occ = d <= 0.0
    mat = np.full(occ.shape, MAT_SKIN, dtype=np.uint8)
    rgb, _ = _skin_color(X, Y, Z, occ, part_tag="hand", seed_offset=5.1 if side == "l" else 6.4)
    return occ, rgb, mat, local_min


def build_thigh(origins, side, vox):
    """Athletic lean muscular thigh (quad teardrop, hamstring, NO artificial side slot!)."""
    s = -1.0 if side == "l" else 1.0
    orig = origins[f"hip_{side}"]  # (s*0.105, 0, 0.86)
    X, Y, Z, local_min = build_part_grid(orig, ((-0.095, 0.095), (-0.105, 0.105), (-0.445, 0.075)), vox)
    lx = (X - np.float32(orig[0])) * np.float32(s)
    ly = Y
    lz = Z - np.float32(orig[2])  # 0 at hip (0.86), -0.41 at knee (0.45)

    d = sd_sphere(lx, ly, lz, -0.008, -0.004, 0.005, 0.064)
    d_shaft = sd_ellip_capsule(lx, ly, lz, 0.002, -0.002, 0.0, 0.0, 0.0, -0.410, 0.073, 0.077, 0.047, 0.049)
    d = smin(d, d_shaft, 0.018)

    d_rf = sd_ellipsoid(lx, ly, lz, 0.004, 0.030, -0.195, 0.041, 0.040, 0.145)
    d_vl = sd_ellipsoid(lx, ly, lz, 0.028, 0.006, -0.175, 0.041, 0.046, 0.135)
    d_vm = sd_ellipsoid(lx, ly, lz, -0.021, 0.022, -0.335, 0.031, 0.033, 0.062)
    d_ham = sd_ellipsoid(lx, ly, lz, 0.0, -0.028, -0.185, 0.048, 0.045, 0.140)
    d = smin(d, d_rf, 0.018)
    d = smin(d, d_vl, 0.018)
    d = smin(d, d_vm, 0.016)
    d = smin(d, d_ham, 0.018)

    d_knee = sd_sphere(lx, ly, lz, 0.0, -0.002, -0.410, 0.045)
    d_pat = sd_ellipsoid(lx, ly, lz, 0.0, 0.040, -0.398, 0.023, 0.015, 0.025)
    d = smin(d, d_knee, 0.012)
    d = smin(d, d_pat, 0.009)

    occ = d <= 0.0
    mat = np.full(occ.shape, MAT_SKIN, dtype=np.uint8)
    rgb, _ = _skin_color(X, Y, Z, occ, part_tag="thigh", seed_offset=7.2 if side == "l" else 8.6)
    return occ, rgb, mat, local_min


def build_shin(origins, side, vox):
    """Lean athletic lower leg: high-set gastrocnemius, crisp shin crest, Achilles."""
    s = -1.0 if side == "l" else 1.0
    orig = origins[f"knee_{side}"]  # (s*0.105, 0, 0.45)
    X, Y, Z, local_min = build_part_grid(orig, ((-0.072, 0.072), (-0.088, 0.072), (-0.425, 0.055)), vox)
    lx = (X - np.float32(orig[0])) * np.float32(s)
    ly = Y
    lz = Z - np.float32(orig[2])  # 0 at knee (0.45), -0.40 at ankle (0.05)

    d = sd_sphere(lx, ly, lz, 0.0, -0.002, 0.0, 0.044)
    d_col = sd_ellip_capsule(lx, ly, lz, 0.0, 0.0, 0.0, 0.0, -0.004, -0.400, 0.045, 0.046, 0.028, 0.032)
    d = smin(d, d_col, 0.014)

    d_med = sd_ellipsoid(lx, ly, lz, -0.016, -0.026, -0.148, 0.030, 0.033, 0.078)
    d_lat = sd_ellipsoid(lx, ly, lz, 0.018, -0.024, -0.128, 0.029, 0.031, 0.072)
    d_ach = sd_capsule(lx, ly, lz, 0.0, -0.030, -0.220, 0.0, -0.026, -0.398, 0.022, 0.014)
    d_tib = sd_capsule(lx, ly, lz, -0.004, 0.026, -0.045, -0.002, 0.020, -0.375, 0.018, 0.014)
    d = smin(d, d_med, 0.015)
    d = smin(d, d_lat, 0.015)
    d = smin(d, d_ach, 0.012)
    d = smin(d, d_tib, 0.010)

    d_mal_m = sd_sphere(lx, ly, lz, -0.026, 0.0, -0.392, 0.015)
    d_mal_l = sd_sphere(lx, ly, lz, 0.027, -0.004, -0.398, 0.014)
    d = smin(d, d_mal_m, 0.007)
    d = smin(d, d_mal_l, 0.007)

    occ = d <= 0.0
    mat = np.full(occ.shape, MAT_SKIN, dtype=np.uint8)
    rgb, _ = _skin_color(X, Y, Z, occ, part_tag="shin", seed_offset=9.1 if side == "l" else 10.4)
    return occ, rgb, mat, local_min


def build_foot(origins, side, vox):
    """Grounded parallel anatomical 5-toe foot (sole flush at world z = 0.000!)."""
    s = -1.0 if side == "l" else 1.0
    orig = origins[f"ankle_{side}"]  # (s*0.105, 0, 0.05)
    X, Y, Z, local_min = build_part_grid(orig, ((-0.058, 0.058), (-0.072, 0.175), (-0.052, 0.052)), vox)
    lx = (X - np.float32(orig[0])) * np.float32(s)
    ly = Y
    lz = Z - np.float32(orig[2])  # 0 at ankle (0.05), -0.050 at ground plane (z=0.0)

    # Ankle collar extending smoothly into lower shin (exact radius match -> ZERO ankle seam!)
    d = sd_ellip_capsule(lx, ly, lz, 0.0, -0.004, 0.018, 0.0, -0.004, -0.018, 0.027, 0.031, 0.029, 0.033)
    d = smax(d, lz - np.float32(0.020), 0.010)
    d_heel = sd_ellipsoid(lx, ly, lz, 0.0, -0.024, -0.028, 0.028, 0.032, 0.025)
    d_instep = sd_ellip_capsule(lx, ly, lz, 0.0, -0.008, -0.012, 0.002, 0.095, -0.034, 0.030, 0.034, 0.038, 0.018)
    d_ball = sd_ellipsoid(lx, ly, lz, 0.002, 0.092, -0.035, 0.040, 0.034, 0.016)
    d = smin(d, d_heel, 0.010)
    d = smin(d, d_instep, 0.010)
    d = smin(d, d_ball, 0.008)

    toe_specs = [
        (-0.024, 0.112, 0.152, 0.0105),
        (-0.008, 0.114, 0.151, 0.0076),
        (0.006, 0.110, 0.143, 0.0072),
        (0.019, 0.104, 0.134, 0.0068),
        (0.031, 0.096, 0.121, 0.0062),
    ]
    for tx, ty0, ty1, tr in toe_specs:
        d_t = sd_capsule(lx, ly, lz, tx, ty0, -0.037, tx, ty1, -0.041, tr, tr * 0.85)
        d = smin(d, d_t, 0.0025)

    d_arch = sd_ellipsoid(lx, ly, lz, -0.024, 0.032, -0.056, 0.022, 0.036, 0.014)
    d = smax(d, -d_arch, 0.004)
    d = np.maximum(d, np.float32(-0.050) - lz)

    occ = d <= 0.0
    mat = np.full(occ.shape, MAT_SKIN, dtype=np.uint8)
    rgb, _ = _skin_color(X, Y, Z, occ, part_tag="foot", seed_offset=11.3 if side == "l" else 12.7)
    return occ, rgb, mat, local_min


# ---------------------------------------------------------------------------
# Ultra-Fast Culled-Face Voxel Mesh Builder (Blender foreach_set)
# ---------------------------------------------------------------------------
_FACE_CORNERS = {
    "+x": np.array([[1, 0, 0], [1, 1, 0], [1, 1, 1], [1, 0, 1]], dtype=np.float32),
    "-x": np.array([[0, 0, 0], [0, 0, 1], [0, 1, 1], [0, 1, 0]], dtype=np.float32),
    "+y": np.array([[0, 1, 0], [0, 1, 1], [1, 1, 1], [1, 1, 0]], dtype=np.float32),
    "-y": np.array([[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]], dtype=np.float32),
    "+z": np.array([[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], dtype=np.float32),
    "-z": np.array([[0, 0, 0], [0, 1, 0], [1, 1, 0], [1, 0, 0]], dtype=np.float32),
}


def build_voxel_mesh_object(name, occ, rgb, mat_arr, local_min, vox, materials):
    """Emit ONLY exposed cubic voxel faces into a Blender Mesh via vectorized foreach_set."""
    ox, oy, oz = local_min
    half = np.float32(0.5 * vox)

    all_verts = []
    all_cols = []
    all_mats = []

    dirs = [
        ("+x", 0, 1), ("-x", 0, -1),
        ("+y", 1, 1), ("-y", 1, -1),
        ("+z", 2, 1), ("-z", 2, -1),
    ]
    for dname, axis, step in dirs:
        nbr = np.zeros_like(occ)
        if step == 1:
            sl_dst = [slice(None)] * 3
            sl_src = [slice(None)] * 3
            sl_dst[axis] = slice(0, -1)
            sl_src[axis] = slice(1, None)
            nbr[tuple(sl_dst)] = occ[tuple(sl_src)]
        else:
            sl_dst = [slice(None)] * 3
            sl_src = [slice(None)] * 3
            sl_dst[axis] = slice(1, None)
            sl_src[axis] = slice(0, -1)
            nbr[tuple(sl_dst)] = occ[tuple(sl_src)]

        exposed = occ & (~nbr)
        ix, iy, iz = np.nonzero(exposed)
        if ix.size == 0:
            continue

        base = np.empty((ix.size, 3), dtype=np.float32)
        base[:, 0] = np.float32(ox) - half + ix.astype(np.float32) * np.float32(vox)
        base[:, 1] = np.float32(oy) - half + iy.astype(np.float32) * np.float32(vox)
        base[:, 2] = np.float32(oz) - half + iz.astype(np.float32) * np.float32(vox)

        corners = _FACE_CORNERS[dname] * np.float32(vox)
        v = base[:, None, :] + corners[None, :, :]
        all_verts.append(v.reshape(-1, 3))

        c_rgb = rgb[ix, iy, iz]
        c_rgba = np.empty((ix.size, 4), dtype=np.uint8)
        c_rgba[:, :3] = c_rgb
        c_rgba[:, 3] = 255
        all_cols.append(np.repeat(c_rgba, 4, axis=0))
        all_mats.append(mat_arr[ix, iy, iz])

    if not all_verts:
        return None, 0, 0

    verts = np.concatenate(all_verts, axis=0)
    cols = np.concatenate(all_cols, axis=0)
    mats = np.concatenate(all_mats, axis=0)
    n_quads = mats.size
    n_verts = verts.shape[0]

    me = bpy.data.meshes.new(name + "_mesh")
    me.vertices.add(n_verts)
    me.vertices.foreach_set("co", verts.ravel())

    me.loops.add(n_verts)
    me.loops.foreach_set("vertex_index", np.arange(n_verts, dtype=np.int32))

    me.polygons.add(n_quads)
    me.polygons.foreach_set("loop_start", np.arange(0, n_verts, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(n_quads, 4, dtype=np.int32))
    me.polygons.foreach_set("material_index", mats.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.zeros(n_quads, dtype=bool))

    col_attr = me.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
    c_srgb = cols.astype(np.float32) / np.float32(255.0)
    c_lin = np.empty_like(c_srgb)
    rgb_s = c_srgb[:, :3]
    c_lin[:, :3] = np.where(rgb_s <= 0.04045, rgb_s / 12.92, ((rgb_s + 0.055) / 1.055) ** 2.4)
    c_lin[:, 3] = 1.0
    col_attr.data.foreach_set("color", c_lin.ravel())

    me.update()
    for m in materials:
        me.materials.append(m)

    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    n_solid = int(occ.sum())
    return obj, n_solid, n_quads


# ---------------------------------------------------------------------------
# Cycles Materials (Dark Medieval Gritty Look: Skin / Hair / Cloth / Eye)
# ---------------------------------------------------------------------------
def make_voxel_materials():
    def _vmat(name, roughness, specular, coat=0.0):
        mat, nt, bsdf = C._nodes(name)
        vcol = nt.nodes.new("ShaderNodeVertexColor")
        vcol.layer_name = "Col"
        nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = roughness
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = specular
        if coat > 0.0 and "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
            bsdf.inputs["Coat Roughness"].default_value = 0.15
        return mat

    return [
        _vmat("DarkHero_Skin", roughness=0.76, specular=0.22),
        _vmat("DarkHero_Hair", roughness=0.86, specular=0.14),
        _vmat("DarkHero_Cloth", roughness=0.95, specular=0.08),
        _vmat("DarkHero_Eye", roughness=0.18, specular=0.60, coat=0.5),
    ]


# ---------------------------------------------------------------------------
# Assemble Complete Articulated 1035-Voxel Hero Rig
# ---------------------------------------------------------------------------
def build_hero_rig(vox=VOX, with_loincloth=True):
    t0 = time.time()
    b = M.HERO
    rig = R.Rig(b)
    origins = hero_joint_world_origins(b)
    mats = make_voxel_materials()

    specs = [
        ("pelvis", "pelvis", lambda: build_pelvis(origins, vox, with_loincloth=with_loincloth)),
        ("chest", "chest", lambda: build_chest(origins, vox)),
        ("neck", "neck", lambda: build_neck(origins, vox)),
        ("head_hair", "neck", lambda: build_head_and_hair(origins, vox)),
        ("upper_arm_l", "shoulder_l", lambda: build_upper_arm(origins, "l", vox)),
        ("upper_arm_r", "shoulder_r", lambda: build_upper_arm(origins, "r", vox)),
        ("forearm_l", "elbow_l", lambda: build_forearm(origins, "l", vox)),
        ("forearm_r", "elbow_r", lambda: build_forearm(origins, "r", vox)),
        ("hand_l", "hand_l", lambda: build_hand(origins, "l", vox)),
        ("hand_r", "hand_r", lambda: build_hand(origins, "r", vox)),
        ("thigh_l", "hip_l", lambda: build_thigh(origins, "l", vox)),
        ("thigh_r", "hip_r", lambda: build_thigh(origins, "r", vox)),
        ("shin_l", "knee_l", lambda: build_shin(origins, "l", vox)),
        ("shin_r", "knee_r", lambda: build_shin(origins, "r", vox)),
        ("foot_l", "ankle_l", lambda: build_foot(origins, "l", vox)),
        ("foot_r", "ankle_r", lambda: build_foot(origins, "r", vox)),
    ]

    stats = {"vox_size": float(vox), "parts": {}, "total_solid_voxels": 0, "total_quads": 0}
    z_min, z_max = 1e9, -1e9
    for pname, jname, builder in specs:
        tp = time.time()
        occ, rgb, mat_arr, local_min = builder()
        obj, n_solid, n_quads = build_voxel_mesh_object(pname, occ, rgb, mat_arr, local_min, vox, mats)
        if obj is not None:
            obj.parent = rig.j[jname]
            obj.location = (0.0, 0.0, 0.0)
            obj["role"] = "show"
            _, _, oz = origins[jname]
            iz = np.nonzero(occ)[2]
            if iz.size > 0:
                p_zmin = float(oz + local_min[2] + (int(iz.min()) - 0.5) * vox)
                p_zmax = float(oz + local_min[2] + (int(iz.max()) + 0.5) * vox)
                z_min = min(z_min, p_zmin)
                z_max = max(z_max, p_zmax)
            stats["parts"][pname] = {
                "solid_voxels": int(n_solid),
                "quads": int(n_quads),
                "sec": round(time.time() - tp, 2),
            }
            stats["total_solid_voxels"] += int(n_solid)
            stats["total_quads"] += int(n_quads)
        del occ, rgb, mat_arr
        gc.collect()

    stats["world_height"] = round(float(z_max - z_min), 5)
    stats["voxels_tall"] = int(round((z_max - z_min) / vox))
    stats["z_min"] = round(float(z_min), 5)
    stats["z_max"] = round(float(z_max), 5)
    stats["build_seconds"] = round(time.time() - t0, 2)
    print(
        f"HERO_BUILD vox={vox} tall={stats['voxels_tall']} "
        f"solid={stats['total_solid_voxels']:,} quads={stats['total_quads']:,} "
        f"height={stats['world_height']:.4f}u time={stats['build_seconds']}s",
        flush=True,
    )
    return rig, stats


# ---------------------------------------------------------------------------
# Moody Dark-Medieval Studio Lighting & Turntable Renders
# ---------------------------------------------------------------------------
def setup_dark_studio_lights(scene, moody=True):
    world = scene.world
    bg = world.node_tree.nodes["Background"]
    if moody:
        bg.inputs["Color"].default_value = (0.08, 0.09, 0.11, 1.0)
        bg.inputs["Strength"].default_value = 0.55
    else:
        bg.inputs["Color"].default_value = (0.50, 0.55, 0.65, 1.0)
        bg.inputs["Strength"].default_value = 0.65

    def _sun(name, energy, color, angle_deg, direction):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy = energy
        ld.color = color
        ld.angle = math.radians(angle_deg)
        lo = bpy.data.objects.new(name, ld)
        lo.rotation_euler = (-mathutils.Vector(direction).normalized()).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)
        return lo

    if moody:
        _sun("KeySun", 4.1, (1.0, 0.91, 0.80), 12.0, (-0.70, 0.52, 0.58))
        _sun("FillSun", 0.60, (0.58, 0.68, 0.88), 26.0, (0.75, 0.35, 0.45))
        _sun("RimSun", 1.95, (0.72, 0.80, 0.96), 14.0, (0.55, -0.78, 0.42))
    else:
        C.lights(strength=3.8, warm=True)
        bpy.data.lights["Sun"].angle = math.radians(14.0)
        cam_m = scene.camera.matrix_world.to_3x3()
        rim_dir = (cam_m @ mathutils.Vector((0.65, 0.35, -0.55))).normalized()
        _sun("GameRim", 0.90, (0.70, 0.78, 0.95), 18.0, rim_dir)


def add_stone_plinth(scene):
    mat = C.flat_material("DarkStonePlinth", "#26282c", roughness=0.92)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -0.024))
    p1 = bpy.context.active_object
    p1.scale = (0.64, 0.64, 0.048)
    C.assign(p1, mat)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -0.056))
    p2 = bpy.context.active_object
    p2.scale = (0.74, 0.74, 0.020)
    C.assign(p2, C.flat_material("DarkStoneBase", "#1b1d20", roughness=0.95))
    return [p1, p2]


def setup_studio_cam(scene, loc, target, ortho_scale, w, h):
    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ortho_scale
    cam_data.clip_start = 0.05
    cam_data.clip_end = 100.0
    cam = bpy.data.objects.new("StudioCam", cam_data)
    cam.location = loc
    d = mathutils.Vector(target) - mathutils.Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    return cam


def composite_on_bg(rgba, bg_rgb=(0.09, 0.10, 0.12)):
    h, w = rgba.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx - w * 0.5) / (w * 0.65)
    dy = (yy - h * 0.45) / (h * 0.65)
    vig = np.clip(1.0 - 0.38 * (dx * dx + dy * dy), 0.55, 1.05)
    bg = np.empty((h, w, 3), dtype=np.float32)
    bg[..., 0] = bg_rgb[0] * vig
    bg[..., 1] = bg_rgb[1] * vig
    bg[..., 2] = bg_rgb[2] * vig
    a = rgba[..., 3:4]
    out = np.ones((h, w, 4), dtype=np.float32)
    out[..., :3] = rgba[..., :3] * a + bg * (1.0 - a)
    return out


def make_grid_board(imgs, cols, pad=12, bg=(0.06, 0.07, 0.085)):
    rows = math.ceil(len(imgs) / cols)
    ch = max(im.shape[0] for im in imgs)
    cw = max(im.shape[1] for im in imgs)
    H_tot = rows * ch + (rows + 1) * pad
    W_tot = cols * cw + (cols + 1) * pad
    board = np.ones((H_tot, W_tot, 4), dtype=np.float32)
    board[..., 0], board[..., 1], board[..., 2] = bg
    for idx, im in enumerate(imgs):
        r, c = divmod(idx, cols)
        y0 = pad + r * (ch + pad) + (ch - im.shape[0]) // 2
        x0 = pad + c * (cw + pad) + (cw - im.shape[1]) // 2
        board[y0:y0 + im.shape[0], x0:x0 + im.shape[1]] = im
    return board


def hero_pose_for(anim, b, i):
    """Animation pose helper: proud combat-ready dark warrior idle + exact hero_anims.py motion."""
    if anim == "stance":
        s = math.sin((i / 2.0) / 4.0 * math.tau)
        p = H.ANIMS["stance"][1](b, i)
        # Upright proud warrior posture (no hunched chest, relaxed bent elbows instead of stiff zombie arm!)
        p["chest"] = (-1.2 - 1.2 * s, 0.0, 0.0)
        p["neck"] = (1.2, 0.0, 1.5 * s)
        p["shoulder_l"] = (3.0 - 2.0 * s, 7.0, 0.0)
        p["elbow_l"] = (18.0 + 3.0 * s, 0.0, 0.0)
        p["hand_l"] = (-16.0, 0.0, 0.0)
        p["shoulder_r"] = (8.0 - 2.0 * s, -8.0, 0.0)
        p["elbow_r"] = (28.0 + 3.0 * s, 0.0, 0.0)
        p["hand_r"] = (-22.0, 0.0, 0.0)
        p["hip_l"] = (2.0, 3.0, 0.0)
        p["knee_l"] = (-4.0, 0.0, 0.0)
        p["ankle_l"] = (2.0, 0.0, 0.0)
        p["hip_r"] = (-2.0, -3.0, 0.0)
        p["knee_r"] = (-4.0, 0.0, 0.0)
        p["ankle_r"] = (2.0, 0.0, 0.0)
        return p
    return H.ANIMS[anim][1](b, i)


def render_studio_suite(out_dir, vox=VOX, with_loincloth=True):
    os.makedirs(out_dir, exist_ok=True)
    C.reset()
    scene = bpy.context.scene
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.use_persistent_data = True
    scene.render.film_transparent = True

    rig, stats = build_hero_rig(vox=vox, with_loincloth=with_loincloth)
    plinth = add_stone_plinth(scene)
    setup_dark_studio_lights(scene, moody=True)

    stance_pose = H.ANIMS["stance"][1](rig.b, 0)
    hero_pose = dict(stance_pose)
    hero_pose["chest"] = (0.0, 0.0, 0.0)
    hero_pose["neck"] = (0.0, 0.0, 0.0)
    hero_pose["shoulder_l"] = (3.0, 6.0, 0.0)
    hero_pose["elbow_l"] = (12.0, 0.0, 0.0)
    hero_pose["hand_l"] = (-8.0, 0.0, 0.0)
    hero_pose["shoulder_r"] = (3.0, -6.0, 0.0)
    hero_pose["elbow_r"] = (12.0, 0.0, 0.0)
    hero_pose["hand_r"] = (-8.0, 0.0, 0.0)
    hero_pose["hip_l"] = (0.0, 1.5, 0.0)
    hero_pose["knee_l"] = (-2.0, 0.0, 0.0)
    hero_pose["ankle_l"] = (2.0, 0.0, 0.0)
    hero_pose["hip_r"] = (0.0, -1.5, 0.0)
    hero_pose["knee_r"] = (-2.0, 0.0, 0.0)
    hero_pose["ankle_r"] = (2.0, 0.0, 0.0)
    hero_pose["root_loc"] = (0.0, 0.0, 0.0)

    rig.pose(hero_pose, 0.0)
    bpy.context.view_layer.update()

    t_ren = time.time()
    views = [
        ("iso_hero", (-3.2, 3.2, 2.48), (0.0, 0.0, 0.86), 2.05, 760, 960),
        ("front", (0.0, 4.5, 0.92), (0.0, 0.0, 0.87), 2.02, 760, 960),
        ("side", (-4.5, 0.0, 0.92), (0.0, 0.0, 0.87), 2.02, 760, 960),
        ("back", (0.0, -4.5, 0.92), (0.0, 0.0, 0.87), 2.02, 760, 960),
        ("iso_back", (3.2, -3.2, 2.48), (0.0, 0.0, 0.86), 2.05, 760, 960),
        ("closeup_face", (-0.85, 2.6, 1.74), (0.0, 0.0, 1.54), 0.56, 800, 800),
        ("closeup_torso", (-1.1, 2.8, 1.50), (0.0, 0.0, 1.20), 0.90, 800, 800),
    ]
    rendered = {}
    for vname, loc, tgt, sc, w, h in views:
        cam = setup_studio_cam(scene, loc, tgt, sc, w, h)
        p = os.path.join(out_dir, f"{vname}.png")
        C.render(p)
        px = composite_on_bg(C.load_rgba(p))
        C.save_rgba(px, p)
        rendered[vname] = px
        bpy.data.objects.remove(cam, do_unlink=True)

    board = make_grid_board(
        [rendered["iso_hero"], rendered["front"], rendered["side"], rendered["back"]],
        cols=4, pad=14,
    )
    C.save_rgba(board, os.path.join(out_dir, "hero_turnaround.png"))

    cu_board = make_grid_board(
        [rendered["closeup_face"], rendered["closeup_torso"]],
        cols=2, pad=16,
    )
    C.save_rgba(cu_board, os.path.join(out_dir, "hero_closeups.png"))

    # 8-direction in-game stance strip (exact IdleRealm iso camera & lighting)
    for o in plinth:
        o.hide_render = True
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)

    scene.cycles.samples = 20
    F = 512
    cam = C.camera(F, F, base_from_bottom=120, ss=1)
    target_px_mult = 4.0  # TEX_SCALE=2 * art_scale=2
    cam.data.ortho_scale *= C.ART_SCALE / target_px_mult
    setup_dark_studio_lights(scene, moody=False)
    yaws = R.row_yaws(cam)
    game_stance = hero_pose_for("stance", rig.b, 0)

    strips = []
    for row in range(8):
        rig.pose(game_stance, yaws[row])
        bpy.context.view_layer.update()
        p = os.path.join(out_dir, f"_dir_{row}.png")
        C.render(p)
        px = C.load_rgba(p)
        os.remove(p)
        crop = composite_on_bg(px[96:456, 126:386], bg_rgb=(0.14, 0.16, 0.14))
        strips.append(crop)
        if row == 5:
            C.save_rgba(px, os.path.join(out_dir, "ingame_se_512.png"))

    strip_board = make_grid_board(strips, cols=8, pad=8, bg=(0.06, 0.07, 0.06))
    C.save_rgba(strip_board, os.path.join(out_dir, "ingame_8dir_strip.png"))

    stats["studio_render_seconds"] = round(time.time() - t_ren, 2)
    with open(os.path.join(out_dir, "hero_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(stats, fh, indent=2)
    print(f"STUDIO_DONE time={stats['studio_render_seconds']}s out={out_dir}", flush=True)


# ---------------------------------------------------------------------------
# Full IdleRealm Character Sheet Renderer (Drop-In HeroSprites._build_voxel)
# ---------------------------------------------------------------------------
def pack_layer_sheet(name, order, work_dir, out_dir, anchor, art_scale=2):
    crops = []
    for row, anim, i, f in order:
        px = C.load_rgba(os.path.join(work_dir, f"f_{f:04d}.png"))
        a = px[..., 3] > 0.008
        if not a.any():
            crops.append((row, anim, i, None, 0, 0))
            continue
        ys, xs = np.where(a)
        y0, y1, x0, x1 = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
        crops.append((row, anim, i, px[y0:y1, x0:x1], x0 - anchor[0], y0 - anchor[1]))

    pages, x, y, shelf = [[]], 0, 0, 0
    placed = []
    for row, anim, i, img, ox, oy in crops:
        if img is None:
            placed.append((row, anim, i, [0, 0, 0, 0, 0, 0, 0]))
            continue
        h, w = img.shape[:2]
        if x + w + 2 > PAGE:
            x, y, shelf = 0, y + shelf + 2, 0
        if y + h > PAGE:
            pages.append([])
            x, y, shelf = 0, 0, 0
        pages[-1].append((x, y, img))
        placed.append((row, anim, i, [len(pages) - 1, x, y, w, h, ox, oy]))
        x += w + 2
        shelf = max(shelf, h)

    page_names = []
    for k, items in enumerate(pages):
        H_ = max(yy + im.shape[0] for xx, yy, im in items) if items else 1
        sheet = np.zeros((H_, PAGE, 4), dtype=np.float32)
        for xx, yy, im in items:
            sheet[yy:yy + im.shape[0], xx:xx + im.shape[1]] = im
        fn = f"{name}.png" if k == 0 else f"{name}_{k}.png"
        C.save_rgba(sheet, os.path.join(out_dir, fn))
        page_names.append(fn)

    anims = {}
    for row, anim, i, e in placed:
        rows = anims.setdefault(anim, [[] for _ in range(8)])
        rows[row].append(e)

    meta = {"scale": 2, "pages": page_names, "anims": anims}
    if art_scale != 1:
        meta["art_scale"] = art_scale
    with open(os.path.join(out_dir, f"{name}.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, separators=(",", ":"))
    print(f"SHEET_PACKED name={name} frames={len(order)} pages={len(page_names)} art_scale={art_scale}", flush=True)
    return crops, meta


def build_contact_sheet(crops, out_path, anims_list):
    by_key = {(row, anim, i): (img, ox, oy) for (row, anim, i, img, ox, oy) in crops}
    cell_w, cell_h = 240, 380
    rows_imgs = []
    for anim in anims_list:
        n_frames = H.ANIMS[anim][0]
        idxs = [round(k * (n_frames - 1) / 7) for k in range(8)] if n_frames > 8 else list(range(n_frames))
        row_strip = []
        for idx in idxs:
            img, ox, oy = by_key.get((5, anim, idx), (None, 0, 0))
            cell = np.zeros((cell_h, cell_w, 4), dtype=np.float32)
            if img is not None:
                ax_c, ay_c = cell_w // 2, cell_h - 52
                ih, iw = img.shape[:2]
                if ih > cell_h - 10 or iw > cell_w - 10:
                    img = C.downsample(img, 2)
                    ox, oy = ox // 2, oy // 2
                    ih, iw = img.shape[:2]
                x0, y0 = ax_c + ox, ay_c + oy
                sx0, sy0 = max(0, -x0), max(0, -y0)
                dx0, dy0 = max(0, x0), max(0, y0)
                cw = min(iw - sx0, cell_w - dx0)
                ch = min(ih - sy0, cell_h - dy0)
                if cw > 0 and ch > 0:
                    cell[dy0:dy0 + ch, dx0:dx0 + cw] = img[sy0:sy0 + ch, sx0:sx0 + cw]
            row_strip.append(composite_on_bg(cell, bg_rgb=(0.10, 0.11, 0.125)))
        while len(row_strip) < 8:
            row_strip.append(composite_on_bg(np.zeros((cell_h, cell_w, 4), dtype=np.float32), bg_rgb=(0.07, 0.08, 0.09)))
        rows_imgs.extend(row_strip)

    board = make_grid_board(rows_imgs, cols=8, pad=6, bg=(0.05, 0.055, 0.065))
    C.save_rgba(board, out_path)
    print(f"CONTACT_SHEET saved -> {out_path} ({board.shape[1]}x{board.shape[0]})", flush=True)


def render_character_sheet(out_dir, work_dir, name="hero_naked", vox=VOX, with_loincloth=True,
                           art_scale=2, anims=None, dirs=None, samples=16):
    os.makedirs(out_dir, exist_ok=True)
    anims = anims or list(BODY_ANIMS)
    dirs = dirs if dirs is not None else list(range(8))

    C.reset()
    scene = bpy.context.scene
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.use_persistent_data = True
    scene.render.film_transparent = True

    # Generous render canvas (320*art_scale) so die/heavy/fish never clip; pack_layer_sheet trims tight!
    F = 320 * art_scale
    base_from_bottom = 90 * art_scale
    cam = C.camera(F, F, base_from_bottom=base_from_bottom, ss=1)
    target_px_mult = 2.0 * art_scale
    cam.data.ortho_scale *= C.ART_SCALE / target_px_mult

    setup_dark_studio_lights(scene, moody=False)
    rig, stats = build_hero_rig(vox=vox, with_loincloth=with_loincloth)
    yaws = R.row_yaws(cam)

    order = []
    f = 1
    for row in dirs:
        for anim in anims:
            n, _fn = H.ANIMS[anim]
            for i in range(n):
                rig.pose(hero_pose_for(anim, rig.b, i), yaws[row])
                if anim in H.TWO_HAND:
                    bpy.context.view_layer.update()
                    target = rig.j["grip_r"].matrix_world @ mathutils.Vector(H.TWO_HAND[anim])
                    H.solve_left_hand(rig, target)
                rig.key(f)
                order.append((row, anim, i, f))
                f += 1

    scene.frame_start, scene.frame_end = 1, f - 1
    d = os.path.join(work_dir, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d, exist_ok=True)
    scene.render.filepath = os.path.join(d, "f_")

    t_ren = time.time()
    print(f"SHEET_RENDER_START name={name} frames={len(order)} res={F}x{F} samples={samples}", flush=True)
    bpy.ops.render.render(animation=True)
    ren_sec = round(time.time() - t_ren, 2)
    print(f"SHEET_RENDER_DONE frames={len(order)} time={ren_sec}s", flush=True)

    anchor = (F // 2, F - base_from_bottom)
    crops, meta = pack_layer_sheet(name, order, d, out_dir, anchor, art_scale=art_scale)

    if 5 in dirs:
        build_contact_sheet(crops, os.path.join(out_dir, f"{name}_contact_sheet.png"), anims)

    stats["sheet_render_seconds"] = ren_sec
    stats["sheet_frames"] = len(order)
    stats["sheet_art_scale"] = art_scale
    stats["sheet_pages"] = meta["pages"]
    stats["sheet_anims"] = {a: H.ANIMS[a][0] for a in anims}
    with open(os.path.join(out_dir, f"{name}_build_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(stats, fh, indent=2)


# ---------------------------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    mode = "studio"
    out_dir = os.path.join("build", "mockups", "hero_dark_1000")
    work_dir = os.path.join("build", "mockups", "hero_dark_1000_work")
    name = "hero_naked"
    vox = VOX
    with_loincloth = True
    art_scale = 2
    anims = None
    dirs = None
    samples = 16

    for a in argv:
        if a.startswith("--mode="):
            mode = a.split("=", 1)[1]
        elif a.startswith("--out="):
            out_dir = a.split("=", 1)[1]
        elif a.startswith("--work="):
            work_dir = a.split("=", 1)[1]
        elif a.startswith("--name="):
            name = a.split("=", 1)[1]
        elif a.startswith("--vox="):
            vox = float(a.split("=", 1)[1])
        elif a.startswith("--loincloth="):
            with_loincloth = a.split("=", 1)[1] not in ("0", "false", "False")
        elif a.startswith("--art-scale="):
            art_scale = int(float(a.split("=", 1)[1]))
        elif a.startswith("--anims="):
            anims = a.split("=", 1)[1].split(",")
        elif a.startswith("--dirs="):
            dirs = [int(x) for x in a.split("=", 1)[1].split(",")]
        elif a.startswith("--samples="):
            samples = int(a.split("=", 1)[1])

    if mode == "studio":
        render_studio_suite(out_dir, vox=vox, with_loincloth=with_loincloth)
    elif mode == "sheet":
        render_character_sheet(
            out_dir, work_dir, name=name, vox=vox, with_loincloth=with_loincloth,
            art_scale=art_scale, anims=anims, dirs=dirs, samples=samples,
        )
    else:
        raise ValueError(f"Unknown mode: {mode}")


if __name__ == "__main__":
    main()
