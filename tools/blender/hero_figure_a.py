"""3D Voxel Hero matching Figure A from the Gemini reference concept.
Features:
- Exact Figure A contrapposto stance (natural athletic weight shift, arms relaxed, head turned).
- Exact Figure A Boxer Briefs in khaki/tan with dark waistband and seams.
- Exact Figure A tousled multi-lock voxel hair styling.
- Defined athletic musculature (pectorals, 6-pack abs, serratus, deltoids, quads, calves).
- Pedestal display plinth at the base, matching the studio concept.
- Calibrated to ~20,000 active voxels.
"""
import math
import os
import sys
import time
import numpy as np

def hex_to_lin(h):
    h = h.lstrip("#")
    srgb = [int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]

# Exact palette sampled directly from Figure A reference
SKIN_BASE = hex_to_lin("#dfa27d")
SKIN_LIGHT = hex_to_lin("#ebd0be")
SKIN_WARM = hex_to_lin("#cf8a67")
SKIN_SHADOW = hex_to_lin("#a86849")
SKIN_DEEP = hex_to_lin("#874b32")

# Boxer briefs
BOXER_BASE = hex_to_lin("#c6ba98")
BOXER_LIGHT = hex_to_lin("#d6cbb0")
BOXER_SHADOW = hex_to_lin("#a89b78")
BOXER_BAND = hex_to_lin("#827455")
BOXER_SEAM = hex_to_lin("#6d6044")

# Hair
HAIR_BASE = hex_to_lin("#3f2416")
HAIR_MID = hex_to_lin("#563520")
HAIR_HIGH = hex_to_lin("#6e452a")
HAIR_TIP = hex_to_lin("#885735")
HAIR_DARK = hex_to_lin("#27160d")

# Face & Eyes
EYE_WHITE = hex_to_lin("#f5f2eb")
EYE_PUPIL = hex_to_lin("#161414")
EYE_IRIS = hex_to_lin("#4a3224")
EYEBROW = hex_to_lin("#321c11")
LIPS = hex_to_lin("#b56557")

# Pedestal
PLINTH_TOP = hex_to_lin("#9c9892")
PLINTH_SIDE = hex_to_lin("#84807a")
PLINTH_BEVEL = hex_to_lin("#6e6a64")

def smin(a, b, k=1.8):
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25

def sd_sphere(X, Y, Z, cx, cy, cz, r):
    return np.sqrt((X - cx)**2 + (Y - cy)**2 + (Z - cz)**2) - r

def sd_ellipsoid(X, Y, Z, cx, cy, cz, rx, ry, rz):
    d = np.sqrt(((X - cx) / rx)**2 + ((Y - cy) / ry)**2 + ((Z - cz) / rz)**2)
    return (d - 1.0) * min(rx, min(ry, rz))

def sd_capsule(X, Y, Z, ax, ay, az, bx, by, bz, r):
    pax, pay, paz = X - ax, Y - ay, Z - az
    bax, bay, baz = bx - ax, by - ay, bz - az
    len_sq = bax*bax + bay*bay + baz*baz + 1e-9
    t = np.clip((pax*bax + pay*bay + paz*baz) / len_sq, 0.0, 1.0)
    dx = pax - t * bax
    dy = pay - t * bay
    dz = paz - t * baz
    return np.sqrt(dx*dx + dy*dy + dz*dz) - r

def sd_tapered_capsule(X, Y, Z, ax, ay, az, bx, by, bz, ra, rb):
    pax, pay, paz = X - ax, Y - ay, Z - az
    bax, bay, baz = bx - ax, by - ay, bz - az
    len_sq = bax*bax + bay*bay + baz*baz + 1e-9
    t = np.clip((pax*bax + pay*bay + paz*baz) / len_sq, 0.0, 1.0)
    dx = pax - t * bax
    dy = pay - t * bay
    dz = paz - t * baz
    r = ra + t * (rb - ra)
    return np.sqrt(dx*dx + dy*dy + dz*dz) - r

def sd_box(X, Y, Z, cx, cy, cz, sx, sy, sz, r=0.5):
    dx = np.abs(X - cx) - sx + r
    dy = np.abs(Y - cy) - sy + r
    dz = np.abs(Z - cz) - sz + r
    qx, qy, qz = np.maximum(dx, 0.0), np.maximum(dy, 0.0), np.maximum(dz, 0.0)
    outside = np.sqrt(qx*qx + qy*qy + qz*qz)
    inside = np.minimum(np.maximum(dx, np.maximum(dy, dz)), 0.0)
    return outside + inside - r

def generate_figure_a_hero(scale=1.06, include_pedestal=True):
    """Generates the 3D voxel model matching Figure A in pose, proportions, and style."""
    H = 108.0 * scale
    gx = np.arange(round(-24 * scale), round(25 * scale))
    gy = np.arange(round(-20 * scale), round(20 * scale))
    gz = np.arange(round(-6 * scale if include_pedestal else 0), round(H + 4 * scale))

    X, Y, Z = np.meshgrid(gx, gy, gz, indexing='ij')
    x = X / scale
    y = Y / scale
    z = Z / scale

    # =========================================================================
    # 1. PEDESTAL / PLINTH (Square stepped stone base matching Figure A)
    # =========================================================================
    if include_pedestal:
        d_plinth_lower = sd_box(x, y, z, 0.0, 0.0, -4.5, 15.0, 15.0, 1.5, r=0.5)
        d_plinth_mid = sd_box(x, y, z, 0.0, 0.0, -2.5, 13.8, 13.8, 1.2, r=0.4)
        d_plinth_top = sd_box(x, y, z, 0.0, 0.0, -0.6, 12.8, 12.8, 0.9, r=0.3)
        d_pedestal = np.minimum(d_plinth_lower, np.minimum(d_plinth_mid, d_plinth_top))
    else:
        d_pedestal = np.full(X.shape, 100.0)

    # =========================================================================
    # 2. CONTRAPPOSTO LEGS & FEET (Matching Figure A's natural stance)
    # =========================================================================
    # Left Leg (viewer's left / character's right leg - straight, weight-bearing):
    l_hip_x, l_hip_y, l_hip_z = -4.4, 0.6, 51.5
    l_knee_x, l_knee_y, l_knee_z = -4.8, 0.6, 30.0
    l_ankle_x, l_ankle_y, l_ankle_z = -5.0, 0.2, 6.5

    d_l_thigh_bone = sd_tapered_capsule(x, y, z, l_hip_x, l_hip_y, l_hip_z, l_knee_x, l_knee_y, l_knee_z, 4.3, 3.2)
    d_l_rec_fem = sd_tapered_capsule(x, y, z, l_hip_x, l_hip_y + 1.2, l_hip_z - 3.0, l_knee_x, l_knee_y + 1.1, l_knee_z + 4.0, 2.2, 1.8)
    d_l_vast_lat = sd_tapered_capsule(x, y, z, l_hip_x - 1.8, l_hip_y, l_hip_z - 4.0, l_knee_x - 1.4, l_knee_y + 0.2, l_knee_z + 4.0, 2.3, 1.7)
    d_l_vast_med = sd_box(x, y, z, l_knee_x + 1.4, l_knee_y + 1.0, l_knee_z + 3.2, 1.8, 1.7, 2.5, r=0.7) # teardrop
    d_l_thigh = smin(d_l_thigh_bone, d_l_rec_fem, k=1.0)
    d_l_thigh = smin(d_l_thigh, d_l_vast_lat, k=1.0)
    d_l_thigh = smin(d_l_thigh, d_l_vast_med, k=0.8)

    d_l_patella = sd_box(x, y, z, l_knee_x, l_knee_y + 2.2, l_knee_z, 1.3, 1.1, 1.6, r=0.4)
    d_l_knee = smin(d_l_thigh, d_l_patella, k=0.6)

    d_l_shin_bone = sd_tapered_capsule(x, y, z, l_knee_x, l_knee_y, l_knee_z, l_ankle_x, l_ankle_y, l_ankle_z, 2.8, 1.8)
    d_l_tibia = sd_tapered_capsule(x, y, z, l_knee_x, l_knee_y + 1.8, l_knee_z - 2.0, l_ankle_x, l_ankle_y + 1.2, l_ankle_z + 2.0, 1.2, 0.8)
    d_l_calf_outer = sd_box(x, y, z, l_knee_x - 1.2, l_knee_y - 1.8, l_knee_z - 6.5, 2.1, 2.3, 4.0, r=0.9)
    d_l_calf_inner = sd_box(x, y, z, l_knee_x + 1.1, l_knee_y - 1.7, l_knee_z - 8.2, 2.2, 2.3, 4.2, r=0.9)
    d_l_shin = smin(d_l_shin_bone, d_l_tibia, k=0.7)
    d_l_shin = smin(d_l_shin, d_l_calf_outer, k=1.2)
    d_l_shin = smin(d_l_shin, d_l_calf_inner, k=1.2)

    # Left Foot (planted straight / slightly angled out)
    d_l_heel = sd_box(x, y, z, l_ankle_x, l_ankle_y - 3.0, 2.2, 1.7, 2.5, 2.0, r=0.6)
    d_l_midfoot = sd_box(x, y, z, l_ankle_x - 0.2, l_ankle_y + 1.4, 2.0, 1.8, 3.2, 1.7, r=0.6)
    d_l_toes = sd_box(x, y, z, l_ankle_x - 0.3, l_ankle_y + 5.5, 1.2, 1.9, 2.2, 1.1, r=0.4)
    d_l_foot = smin(d_l_heel, d_l_midfoot, k=0.9)
    d_l_foot = smin(d_l_foot, d_l_toes, k=0.7)
    d_l_foot = np.maximum(d_l_foot, -z)

    d_l_leg = smin(d_l_knee, d_l_shin, k=1.0)
    d_l_leg = smin(d_l_leg, d_l_foot, k=0.8)

    # Right Leg (viewer's right / character's left leg - relaxed, knee slightly turned out):
    r_hip_x, r_hip_y, r_hip_z = 4.4, -0.4, 51.5
    r_knee_x, r_knee_y, r_knee_z = 6.0, -0.2, 29.5
    r_ankle_x, r_ankle_y, r_ankle_z = 7.4, -1.0, 6.5

    d_r_thigh_bone = sd_tapered_capsule(x, y, z, r_hip_x, r_hip_y, r_hip_z, r_knee_x, r_knee_y, r_knee_z, 4.3, 3.2)
    d_r_rec_fem = sd_tapered_capsule(x, y, z, r_hip_x + 0.3, r_hip_y + 1.2, r_hip_z - 3.0, r_knee_x + 0.3, r_knee_y + 1.1, r_knee_z + 4.0, 2.2, 1.8)
    d_r_vast_lat = sd_tapered_capsule(x, y, z, r_hip_x + 2.0, r_hip_y, r_hip_z - 4.0, r_knee_x + 1.6, r_knee_y + 0.2, r_knee_z + 4.0, 2.3, 1.7)
    d_r_vast_med = sd_box(x, y, z, r_knee_x - 1.4, r_knee_y + 1.0, r_knee_z + 3.2, 1.8, 1.7, 2.5, r=0.7)
    d_r_thigh = smin(d_r_thigh_bone, d_r_rec_fem, k=1.0)
    d_r_thigh = smin(d_r_thigh, d_r_vast_lat, k=1.0)
    d_r_thigh = smin(d_r_thigh, d_r_vast_med, k=0.8)

    d_r_patella = sd_box(x, y, z, r_knee_x, r_knee_y + 2.2, r_knee_z, 1.3, 1.1, 1.6, r=0.4)
    d_r_knee = smin(d_r_thigh, d_r_patella, k=0.6)

    d_r_shin_bone = sd_tapered_capsule(x, y, z, r_knee_x, r_knee_y, r_knee_z, r_ankle_x, r_ankle_y, r_ankle_z, 2.8, 1.8)
    d_r_tibia = sd_tapered_capsule(x, y, z, r_knee_x + 0.3, r_knee_y + 1.8, r_knee_z - 2.0, r_ankle_x + 0.3, r_ankle_y + 1.2, r_ankle_z + 2.0, 1.2, 0.8)
    d_r_calf_outer = sd_box(x, y, z, r_knee_x + 1.4, r_knee_y - 1.8, r_knee_z - 6.5, 2.1, 2.3, 4.0, r=0.9)
    d_r_calf_inner = sd_box(x, y, z, r_knee_x - 1.1, r_knee_y - 1.7, r_knee_z - 8.2, 2.2, 2.3, 4.2, r=0.9)
    d_r_shin = smin(d_r_shin_bone, d_r_tibia, k=0.7)
    d_r_shin = smin(d_r_shin, d_r_calf_outer, k=1.2)
    d_r_shin = smin(d_r_shin, d_r_calf_inner, k=1.2)

    # Right Foot (angled outward ~20 degrees matching Figure A)
    # Rotate foot coordinates
    r_ang = math.radians(20.0)
    cos_a, sin_a = math.cos(r_ang), math.sin(r_ang)
    rx_rel = x - r_ankle_x
    ry_rel = y - r_ankle_y
    r_foot_x = cos_a * rx_rel - sin_a * ry_rel
    r_foot_y = sin_a * rx_rel + cos_a * ry_rel

    d_r_heel = sd_box(r_foot_x, r_foot_y, z, 0.0, -3.0, 2.2, 1.7, 2.5, 2.0, r=0.6)
    d_r_midfoot = sd_box(r_foot_x, r_foot_y, z, 0.0, 1.4, 2.0, 1.8, 3.2, 1.7, r=0.6)
    d_r_toes = sd_box(r_foot_x, r_foot_y, z, 0.0, 5.5, 1.2, 1.9, 2.2, 1.1, r=0.4)
    d_r_foot = smin(d_r_heel, d_r_midfoot, k=0.9)
    d_r_foot = smin(d_r_foot, d_r_toes, k=0.7)
    d_r_foot = np.maximum(d_r_foot, -z)

    d_r_leg = smin(d_r_knee, d_r_shin, k=1.0)
    d_r_leg = smin(d_r_leg, d_r_foot, k=0.8)

    d_legs = np.minimum(d_l_leg, d_r_leg)

    # =========================================================================
    # 3. PELVIS & FIGURE A BOXER BRIEFS
    # =========================================================================
    d_pelvis_core = sd_tapered_capsule(x, y, z, 0.0, 0.1, 58.0, 0.0, 0.0, 50.0, 7.8, 7.2)
    d_glutes = sd_box(x, y, z, 0.0, -3.4, 52.5, 7.4, 3.2, 4.0, r=1.4)
    d_glute_cleft = sd_capsule(x, y, z, 0.0, -6.5, 57.0, 0.0, -6.0, 48.0, 0.9)
    d_glutes = np.maximum(d_glutes, -d_glute_cleft)
    d_pelvis = smin(d_pelvis_core, d_glutes, k=1.2)

    # Boxers mask / outer volume
    d_boxer_core = sd_box(x, y, z, 0.0, 0.0, 49.5, 7.8, 5.8, 5.2, r=1.4)
    # Boxer leg tubes
    d_boxer_l_leg = sd_tapered_capsule(x, y, z, l_hip_x, l_hip_y, l_hip_z, l_knee_x * 0.4 + l_hip_x * 0.6, l_hip_y, 44.0, 4.6, 4.2)
    d_boxer_r_leg = sd_tapered_capsule(x, y, z, r_hip_x, r_hip_y, r_hip_z, r_knee_x * 0.4 + r_hip_x * 0.6, r_hip_y, 44.0, 4.6, 4.2)
    d_boxers = smin(d_boxer_core, d_boxer_l_leg, k=1.0)
    d_boxers = smin(d_boxers, d_boxer_r_leg, k=1.0)

    # =========================================================================
    # 4. TORSO (Figure A broad athletic chest, 6-pack abs, V-taper)
    # =========================================================================
    d_torso_core = sd_tapered_capsule(x, y, z, 0.0, 0.4, 76.0, 0.0, 0.2, 57.0, 8.2, 7.4)
    d_ribcage = sd_ellipsoid(x, y, z, 0.0, 0.6, 75.0, 10.5, 6.6, 7.8)

    # Pectorals (broad sculpted plates matching Figure A)
    d_pec_l = sd_box(x, y, z, -5.2, 3.8, 76.0, 4.5, 2.5, 3.6, r=1.0)
    d_pec_r = sd_box(x, y, z, 5.2, 3.8, 76.0, 4.5, 2.5, 3.6, r=1.0)
    d_pecs = np.minimum(d_pec_l, d_pec_r)
    # Sternal cleavage
    d_sternum_cut = sd_capsule(x, y, z, 0.0, 5.5, 81.0, 0.0, 5.5, 71.0, 1.1)
    d_pecs = np.maximum(d_pecs, -d_sternum_cut)
    # Lower pectoral line undercut
    d_pec_undercut = sd_capsule(abs(x), y, z, 0.8, 5.2, 72.2, 10.5, 3.5, 74.5, 0.8)
    d_pecs = np.maximum(d_pecs, -d_pec_undercut)

    # Clavicles (S-curve collarbone)
    d_clav_l = sd_capsule(x, y, z, -1.0, 2.8, 80.8, -11.0, 0.8, 80.2, 0.85)
    d_clav_r = sd_capsule(x, y, z, 1.0, 2.8, 80.8, 11.0, 0.8, 80.2, 0.85)
    d_clavicles = np.minimum(d_clav_l, d_clav_r)

    # 6-Pack Abs (3 rows matching Figure A)
    abs_x = np.abs(x)
    d_abs_1 = sd_box(abs_x, y, z, 2.4, 3.6, 70.0, 2.0, 1.4, 1.6, r=0.6)
    d_abs_2 = sd_box(abs_x, y, z, 2.3, 3.5, 66.0, 2.0, 1.4, 1.6, r=0.6)
    d_abs_3 = sd_box(abs_x, y, z, 2.2, 3.3, 61.8, 2.0, 1.4, 1.6, r=0.6)
    d_sixpack = np.minimum(d_abs_1, np.minimum(d_abs_2, d_abs_3))
    d_linea_alba = sd_capsule(x, y, z, 0.0, 5.0, 72.5, 0.0, 4.6, 56.5, 0.75)
    d_sixpack = np.maximum(d_sixpack, -d_linea_alba)

    # Serratus anterior & External obliques
    d_serratus = sd_box(abs_x, y, z, 8.4, 1.8, 70.0, 1.4, 2.2, 3.0, r=0.6)
    d_obliques = sd_tapered_capsule(abs_x, y, z, 7.4, 0.6, 67.0, 7.8, 0.4, 57.5, 1.8, 2.2)

    # Back: Spine furrow, erector spinae, lats, scapulae
    d_spine = sd_capsule(x, y, z, 0.0, -5.8, 81.0, 0.0, -5.2, 54.0, 0.9)
    d_erector = sd_capsule(abs_x, y, z, 2.4, -4.6, 78.0, 2.2, -4.4, 57.0, 2.0)
    d_scapulae = sd_box(abs_x, y, z, 5.6, -4.8, 76.0, 3.6, 1.6, 4.0, r=0.9)
    d_lats = sd_tapered_capsule(abs_x, y, z, 9.6, -2.4, 76.5, 6.8, -2.6, 62.0, 2.5, 1.9)

    d_torso = smin(d_ribcage, d_torso_core, k=1.8)
    d_torso = smin(d_torso, d_pecs, k=1.2)
    d_torso = smin(d_torso, d_clavicles, k=0.8)
    d_torso = smin(d_torso, d_sixpack, k=1.0)
    d_torso = smin(d_torso, d_serratus, k=1.0)
    d_torso = smin(d_torso, d_obliques, k=1.2)
    d_torso = smin(d_torso, d_erector, k=1.2)
    d_torso = smin(d_torso, d_scapulae, k=1.2)
    d_torso = smin(d_torso, d_lats, k=1.8)
    d_torso = np.maximum(d_torso, -d_spine)

    # =========================================================================
    # 5. SHOULDERS & ARMS (Figure A relaxed athletic posture)
    # =========================================================================
    # Left Arm (viewer's left / character's right arm):
    l_sh_x, l_sh_y, l_sh_z = -12.0, 0.6, 78.5
    l_elb_x, l_elb_y, l_elb_z = -14.2, 0.4, 63.5
    l_wri_x, l_wri_y, l_wri_z = -14.6, 1.2, 50.5

    d_l_delt = sd_box(x, y, z, l_sh_x - 0.5, l_sh_y, l_sh_z, 2.4, 2.4, 3.2, r=0.9)
    d_l_bicep = sd_tapered_capsule(x, y, z, l_sh_x, l_sh_y, l_sh_z, l_elb_x, l_elb_y, l_elb_z, 2.8, 2.3)
    d_l_bicep_swell = sd_box(x, y, z, (l_sh_x + l_elb_x)*0.5 - 0.2, (l_sh_y + l_elb_y)*0.5 + 1.2, (l_sh_z + l_elb_z)*0.5, 1.8, 2.0, 4.0, r=0.8)
    d_l_upper_arm = smin(d_l_bicep, d_l_bicep_swell, k=0.8)
    d_l_upper_arm = smin(d_l_upper_arm, d_l_delt, k=1.0)

    d_l_forearm = sd_tapered_capsule(x, y, z, l_elb_x, l_elb_y, l_elb_z, l_wri_x, l_wri_y, l_wri_z, 2.4, 1.7)
    d_l_brachio = sd_box(x, y, z, l_elb_x - 1.2, l_elb_y + 0.8, l_elb_z - 2.5, 1.7, 1.8, 3.8, r=0.8)
    d_l_arm_lower = smin(d_l_forearm, d_l_brachio, k=0.9)

    # Left Hand (relaxed curled fingers matching Figure A)
    l_palm_x, l_palm_y, l_palm_z = l_wri_x - 0.2, l_wri_y + 0.2, l_wri_z - 3.4
    d_l_palm = sd_box(x, y, z, l_palm_x, l_palm_y, l_palm_z, 1.8, 1.4, 2.4, r=0.5)
    d_l_fingers = sd_box(x, y, z, l_palm_x, l_palm_y + 0.4, l_palm_z - 2.8, 1.7, 1.5, 2.0, r=0.5)
    d_l_hand = smin(d_l_palm, d_l_fingers, k=0.6)

    d_l_arm = smin(d_l_upper_arm, d_l_arm_lower, k=1.0)
    d_l_arm = smin(d_l_arm, d_l_hand, k=0.8)

    # Right Arm (viewer's right / character's left arm):
    r_sh_x, r_sh_y, r_sh_z = 12.0, -0.4, 78.5
    r_elb_x, r_elb_y, r_elb_z = 14.4, -0.6, 63.5
    r_wri_x, r_wri_y, r_wri_z = 15.0, 0.4, 50.5

    d_r_delt = sd_box(x, y, z, r_sh_x + 0.5, r_sh_y, r_sh_z, 2.4, 2.4, 3.2, r=0.9)
    d_r_bicep = sd_tapered_capsule(x, y, z, r_sh_x, r_sh_y, r_sh_z, r_elb_x, r_elb_y, r_elb_z, 2.8, 2.3)
    d_r_bicep_swell = sd_box(x, y, z, (r_sh_x + r_elb_x)*0.5 + 0.2, (r_sh_y + r_elb_y)*0.5 + 1.2, (r_sh_z + r_elb_z)*0.5, 1.8, 2.0, 4.0, r=0.8)
    d_r_upper_arm = smin(d_r_bicep, d_r_bicep_swell, k=0.8)
    d_r_upper_arm = smin(d_r_upper_arm, d_r_delt, k=1.0)

    d_r_forearm = sd_tapered_capsule(x, y, z, r_elb_x, r_elb_y, r_elb_z, r_wri_x, r_wri_y, r_wri_z, 2.4, 1.7)
    d_r_brachio = sd_box(x, y, z, r_elb_x + 1.2, r_elb_y + 0.8, r_elb_z - 2.5, 1.7, 1.8, 3.8, r=0.8)
    d_r_arm_lower = smin(d_r_forearm, d_r_brachio, k=0.9)

    r_palm_x, r_palm_y, r_palm_z = r_wri_x + 0.2, r_wri_y + 0.2, r_wri_z - 3.4
    d_r_palm = sd_box(x, y, z, r_palm_x, r_palm_y, r_palm_z, 1.8, 1.4, 2.4, r=0.5)
    d_r_fingers = sd_box(x, y, z, r_palm_x, r_palm_y + 0.4, r_palm_z - 2.8, 1.7, 1.5, 2.0, r=0.5)
    d_r_hand = smin(d_r_palm, d_r_fingers, k=0.6)

    d_r_arm = smin(d_r_upper_arm, d_r_arm_lower, k=1.0)
    d_r_arm = smin(d_r_arm, d_r_hand, k=0.8)

    d_arms = np.minimum(d_l_arm, d_r_arm)

    # =========================================================================
    # 6. HEAD, FACE & FIGURE A TOUSLED VOXEL HAIR
    # =========================================================================
    # Head turned slightly (~15 degrees towards screen-left, like Figure A)
    h_ang = math.radians(-12.0)
    h_cos, h_sin = math.cos(h_ang), math.sin(h_ang)
    hx = h_cos * x - h_sin * y
    hy = h_sin * x + h_cos * y
    hz = z

    # Neck
    d_neck_cyl = sd_tapered_capsule(x, y, z, 0.0, 0.2, 88.0, 0.0, 0.6, 80.0, 3.1, 3.7)
    d_adams = sd_sphere(x, y, z, 0.0, 3.0, 85.0, 1.0)
    d_scm = sd_capsule(abs(x), y, z, 4.2, -0.6, 89.0, 1.4, 2.8, 80.5, 1.0)
    d_traps = sd_tapered_capsule(abs(x), y, z, 2.0, -1.2, 87.0, 10.5, -0.6, 80.0, 2.4, 3.2)
    d_neck = smin(d_neck_cyl, d_adams, k=0.6)
    d_neck = smin(d_neck, d_scm, k=0.8)
    d_neck = smin(d_neck, d_traps, k=1.4)

    # Cranium
    d_cranium = sd_ellipsoid(hx, hy, hz, 0.0, -0.6, 95.0, 5.0, 5.8, 5.8)
    d_forehead = sd_box(hx, hy, hz, 0.0, 1.6, 95.5, 4.4, 3.4, 3.4, r=1.2)
    d_temple_cut = sd_capsule(abs(hx), hy, hz, 5.2, 1.5, 99.0, 5.0, 1.2, 93.5, 1.4)
    d_forehead = np.maximum(d_forehead, -d_temple_cut)

    d_brow = sd_box(hx, hy, hz, 0.0, 3.2, 94.2, 3.8, 1.3, 0.85, r=0.4)
    d_cheeks = sd_box(abs(hx), hy, hz, 4.0, 2.2, 92.0, 1.4, 1.6, 1.4, r=0.5)

    d_eye_orbit = sd_ellipsoid(abs(hx), hy, hz, 2.4, 3.2, 93.5, 1.6, 1.2, 1.1)

    # Nose (matching Figure A's strong defined profile)
    d_nose_bridge = sd_tapered_capsule(hx, hy, hz, 0.0, 3.4, 94.5, 0.0, 4.5, 91.5, 0.6, 0.9)
    d_nose_tip = sd_sphere(hx, hy, hz, 0.0, 5.0, 91.0, 0.9)
    d_nostrils = sd_ellipsoid(abs(hx), hy, hz, 1.1, 4.2, 90.8, 0.75, 0.8, 0.65)
    d_nose = smin(d_nose_bridge, d_nose_tip, k=0.5)
    d_nose = smin(d_nose, d_nostrils, k=0.4)

    # Mouth & Lips
    d_lip_upper = sd_box(hx, hy, hz, 0.0, 4.0, 89.7, 2.2, 0.9, 0.55, r=0.25)
    d_lip_lower = sd_box(hx, hy, hz, 0.0, 3.8, 88.7, 2.0, 1.0, 0.65, r=0.3)

    # Jaw & Chin
    d_jaw = sd_tapered_capsule(abs(hx), hy, hz, 4.5, 0.0, 91.5, 1.8, 3.6, 87.2, 1.5, 1.3)
    d_chin = sd_box(hx, hy, hz, 0.0, 3.8, 87.0, 1.8, 1.4, 1.3, r=0.5)
    d_chin_cleft = sd_capsule(hx, hy, hz, 0.0, 5.0, 88.0, 0.0, 5.0, 86.0, 0.3)
    d_chin = np.maximum(d_chin, -d_chin_cleft)

    # Ears
    d_ears = sd_ellipsoid(abs(hx), hy, hz, 5.2, -0.6, 93.0, 0.6, 1.5, 2.2)

    d_face = smin(d_cranium, d_forehead, k=1.4)
    d_face = np.maximum(d_face, -d_eye_orbit)
    d_face = smin(d_face, d_brow, k=0.8)
    d_face = smin(d_face, d_cheeks, k=1.0)
    d_face = smin(d_face, d_jaw, k=1.2)
    d_face = smin(d_face, d_chin, k=0.8)
    d_face = smin(d_face, d_nose, k=0.6)
    d_face = smin(d_face, d_lip_upper, k=0.5)
    d_face = smin(d_face, d_lip_lower, k=0.5)
    d_face = np.minimum(d_face, d_ears)

    # Eyeballs
    d_eyeball = sd_sphere(abs(hx), hy, hz, 2.4, 3.2, 93.4, 1.1)
    d_head_base = np.minimum(d_face, d_eyeball)

    # Figure A Tousled Voxel Hair:
    d_hair_cap = sd_ellipsoid(hx, hy, hz, 0.0, -0.8, 95.8, 5.4, 6.0, 5.6)
    # Layered clumps and tufts
    d_h_tuft1 = sd_box(hx, hy, hz, -1.8, 1.2, 99.2, 2.2, 2.4, 1.8, r=0.6)
    d_h_tuft2 = sd_box(hx, hy, hz, 1.6, 1.0, 98.8, 2.2, 2.4, 1.8, r=0.6)
    d_h_bangs1 = sd_capsule(hx, hy, hz, -1.2, 3.4, 97.5, -3.6, 3.0, 94.0, 1.2)
    d_h_bangs2 = sd_capsule(hx, hy, hz, 0.8, 3.6, 97.2, 3.4, 2.8, 94.5, 1.1)
    d_h_side_l = sd_box(hx, hy, hz, -5.0, 0.4, 94.0, 1.2, 3.2, 3.0, r=0.6)
    d_h_side_r = sd_box(hx, hy, hz, 5.0, 0.4, 94.0, 1.2, 3.2, 3.0, r=0.6)
    d_h_back = sd_box(hx, hy, hz, 0.0, -3.8, 91.5, 4.0, 2.2, 2.8, r=0.8)

    d_hair = smin(d_hair_cap, d_h_tuft1, k=0.8)
    d_hair = smin(d_hair, d_h_tuft2, k=0.8)
    d_hair = smin(d_hair, d_h_bangs1, k=0.7)
    d_hair = smin(d_hair, d_h_bangs2, k=0.7)
    d_hair = smin(d_hair, d_h_side_l, k=0.7)
    d_hair = smin(d_hair, d_h_side_r, k=0.7)
    d_hair = smin(d_hair, d_h_back, k=0.9)

    # =========================================================================
    # 7. ASSEMBLE FULL BODY
    # =========================================================================
    d_body = smin(d_head_base, d_neck, k=1.3)
    d_body = smin(d_body, d_torso, k=1.8)
    d_body = smin(d_body, d_pelvis, k=1.8)
    d_body = smin(d_body, d_legs, k=1.6)
    d_body = smin(d_body, d_arms, k=1.4)

    # Combine body, hair, boxers, and pedestal
    d_figure = np.minimum(d_body, d_hair)
    d_total = np.minimum(d_figure, d_pedestal)

    active = d_total <= 0.0

    voxels_idx = np.argwhere(active)
    gx_act = gx[voxels_idx[:, 0]]
    gy_act = gy[voxels_idx[:, 1]]
    gz_act = gz[voxels_idx[:, 2]]

    x_act = gx_act / scale
    y_act = gy_act / scale
    z_act = gz_act / scale

    hx_act = h_cos * x_act - h_sin * y_act
    hy_act = h_sin * x_act + h_cos * y_act

    voxel_coords = list(zip(gx_act.tolist(), gy_act.tolist(), gz_act.tolist()))
    coord_set = set(voxel_coords)

    # Compute Voxel Ambient Occlusion (VAO)
    ao_values = {}
    offsets_26 = [(dx, dy, dz) for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1) if not (dx == 0 and dy == 0 and dz == 0)]
    for (vx, vy, vz) in voxel_coords:
        is_surface = any((vx + dx, vy + dy, vz + dz) not in coord_set for dx, dy, dz in [(1,0,0), (-1,0,0), (0,1,0), (0,-1,0), (0,0,1), (0,0,-1)])
        if is_surface:
            filled_n = sum(1 for dx, dy, dz in offsets_26 if (vx + dx, vy + dy, vz + dz) in coord_set)
            ao = 1.0 - np.clip((filled_n - 7) / 16.0, 0.0, 1.0) * 0.32
            ao_values[(vx, vy, vz)] = ao
        else:
            ao_values[(vx, vy, vz)] = 0.68

    # =========================================================================
    # 8. PRECISE COLORING MATCHING FIGURE A
    # =========================================================================
    voxel_colors = {}
    voxel_tags = {}

    d_hair_act = d_hair[active]
    is_hair = d_hair_act <= 0.04

    d_pedestal_act = d_pedestal[active]
    is_pedestal = d_pedestal_act <= 0.01

    d_boxer_act = d_boxers[active]
    is_boxers = (z_act >= 44.0) & (z_act <= 55.5) & (d_boxer_act <= 0.3) & (~is_pedestal)

    for i in range(len(voxel_coords)):
        pt = voxel_coords[i]
        px, py, pz = x_act[i], y_act[i], z_act[i]
        ao = ao_values.get(pt, 1.0)

        # ---------------------------------------------------------------------
        # Pedestal
        # ---------------------------------------------------------------------
        if is_pedestal[i]:
            reg = "pedestal"
            if pz >= -0.5:
                col = PLINTH_TOP
            elif (abs(px) > 13.0 or abs(py) > 13.0):
                col = PLINTH_BEVEL
            else:
                col = PLINTH_SIDE
            col = [c * ao for c in col]

        # ---------------------------------------------------------------------
        # Boxer Briefs (Figure A khaki shorts with dark waistband and seams)
        # ---------------------------------------------------------------------
        elif is_boxers[i]:
            reg = "pants"
            # Waistband
            if pz >= 53.5:
                col = BOXER_BAND
            # Center fly seam
            elif abs(px) <= 0.6 and py >= 3.0:
                col = BOXER_SEAM
            # Bottom hem
            elif pz <= 45.0:
                col = BOXER_BAND
            # Creases and shading
            elif (abs(px) <= 1.0) or (py < -2.0 and abs(px) <= 1.0):
                col = BOXER_SHADOW
            elif py >= 3.0:
                col = BOXER_LIGHT
            else:
                col = BOXER_BASE
            col = [c * ao for c in col]

        # ---------------------------------------------------------------------
        # Hair (Figure A rich dark brown tousled locks)
        # ---------------------------------------------------------------------
        elif is_hair[i]:
            reg = "hair"
            if pz > 98.0 or (hy_act[i] > 2.0 and pz > 96.0):
                col = HAIR_HIGH if (int(px * 3 + pz) % 2 == 0) else HAIR_TIP
            elif pz < 92.0 and hy_act[i] < -1.0:
                col = HAIR_DARK
            else:
                col = HAIR_MID if (int(px * 2 + py) % 3 != 0) else HAIR_BASE
            col = [c * ao for c in col]

        # ---------------------------------------------------------------------
        # Head & Face
        # ---------------------------------------------------------------------
        elif pz >= 87.0:
            reg = "head"
            phx, phy = hx_act[i], hy_act[i]
            # Eyes
            if (pz >= 92.5 and pz <= 94.2) and (abs(phx) >= 1.6 and abs(phx) <= 3.3) and phy >= 2.6:
                if phy >= 3.0:
                    if abs(phx) >= 2.1 and abs(phx) <= 2.7:
                        col = EYE_PUPIL
                    else:
                        col = EYE_WHITE
                else:
                    col = SKIN_SHADOW
            # Eyebrows
            elif (pz >= 94.4 and pz <= 95.4) and (abs(phx) >= 1.2 and abs(phx) <= 3.8) and phy >= 2.8:
                col = EYEBROW
            # Lips
            elif (pz >= 88.2 and pz <= 90.0) and abs(phx) <= 2.2 and phy >= 3.4:
                col = LIPS
            # Nose bridge / tip
            elif phy >= 4.0 and pz <= 93.0:
                col = SKIN_WARM
            # Ears
            elif abs(phx) >= 4.8 and phy < 0.5:
                col = SKIN_WARM
            elif pz >= 95.0 and phy >= 2.0:
                col = SKIN_LIGHT
            else:
                col = SKIN_BASE
            col = [c * ao for c in col]

        # ---------------------------------------------------------------------
        # Torso & Musculature
        # ---------------------------------------------------------------------
        elif pz >= 55.5 and abs(px) < 10.0:
            reg = "torso"
            # Clavicles
            if pz >= 79.5 and py >= 2.0:
                col = SKIN_LIGHT
            # Pectorals (warm highlight on chest, shadow in cleft)
            elif pz >= 73.5 and py >= 2.8:
                if abs(px) <= 1.2 or pz <= 74.0:
                    col = SKIN_SHADOW
                else:
                    col = SKIN_LIGHT
            # 6-Pack Abs (matching Figure A)
            elif pz >= 59.0 and pz < 73.0 and py >= 2.4:
                if abs(px) <= 0.9 or (abs(pz - 64.0) < 0.8) or (abs(pz - 68.0) < 0.8):
                    col = SKIN_SHADOW
                else:
                    col = SKIN_LIGHT
            elif py < -2.0:
                col = SKIN_SHADOW if abs(px) <= 1.2 else SKIN_BASE
            else:
                col = SKIN_BASE
            col = [c * ao for c in col]

        # ---------------------------------------------------------------------
        # Arms & Hands
        # ---------------------------------------------------------------------
        elif abs(px) >= 9.5 and pz >= 63.0:
            reg = "arms_upper"
            col = SKIN_LIGHT if (pz >= 77.0 and abs(px) >= 12.0) else SKIN_BASE
            col = [c * ao for c in col]
        elif abs(px) >= 12.0 and pz >= 50.0 and pz < 63.0:
            reg = "arms_lower"
            col = SKIN_LIGHT if (py >= 0.8 and pz >= 58.0) else SKIN_BASE
            col = [c * ao for c in col]
        elif abs(px) >= 12.5 and pz < 50.0 and pz >= 38.0:
            reg = "hands"
            col = SKIN_WARM if py >= 0.5 else SKIN_BASE
            col = [c * ao for c in col]

        # ---------------------------------------------------------------------
        # Legs & Bare Feet
        # ---------------------------------------------------------------------
        elif pz >= 30.0:
            reg = "legs_upper"
            col = SKIN_LIGHT if (py >= 1.5 and pz >= 33.0) else SKIN_BASE
            col = [c * ao for c in col]
        elif pz >= 6.5:
            reg = "legs_lower"
            if pz >= 28.5 and pz <= 32.5 and py >= 1.8: # Patella
                col = SKIN_LIGHT
            elif py >= 1.4 and pz < 27.0: # Tibia shin
                col = SKIN_LIGHT
            else:
                col = SKIN_BASE
            col = [c * ao for c in col]
        else:
            reg = "feet"
            col = SKIN_LIGHT if py >= 4.0 else SKIN_WARM if pz < 1.0 else SKIN_BASE
            col = [c * ao for c in col]

        voxel_tags[pt] = reg
        voxel_colors[pt] = tuple(col)

    # Exclude pedestal from character voxel count to check character density
    char_voxels = sum(1 for pt in voxel_coords if voxel_tags[pt] != "pedestal")

    stats = {
        "total_voxels": len(voxel_coords),
        "character_voxels": char_voxels,
        "height_voxels": int(np.max(gz_act) + 1),
    }

    return voxel_coords, voxel_colors, voxel_tags, stats

# -----------------------------------------------------------------------------
# Blender Mesh & Rendering Setup
# -----------------------------------------------------------------------------

QUADS = {
    (1, 0, 0):  [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)],
    (-1, 0, 0): [(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)],
    (0, 1, 0):  [(-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)],
    (0, -1, 0): [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)],
    (0, 0, 1):  [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)],
    (0, 0, -1): [(-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)],
}

def build_blender_mesh(coords, colors, vox_size=0.016):
    import bpy
    coord_set = set(coords)
    verts = []
    faces = []
    face_colors = []
    v_dict = {}

    def get_vert(p):
        if p not in v_dict:
            v_dict[p] = len(verts)
            verts.append((p[0] * vox_size * 0.5, p[1] * vox_size * 0.5, p[2] * vox_size * 0.5))
        return v_dict[p]

    for (x, y, z) in coords:
        col = colors.get((x, y, z), (0.8, 0.6, 0.5))
        for (dx, dy, dz), corners in QUADS.items():
            neighbor = (x + dx, y + dy, z + dz)
            if neighbor in coord_set:
                continue
            f_indices = [get_vert((2*x + a, 2*y + b, 2*z + c)) for a, b, c in corners]
            faces.append(f_indices)
            face_colors.append(col)

    mesh = bpy.data.meshes.new("FigureAMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    mat = bpy.data.materials.new("FigureAMat")
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        attr = nt.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = "Col"
        nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.65
    mesh.materials.append(mat)

    ca = mesh.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    flat_colors = []
    for c in face_colors:
        flat_colors.extend((c[0], c[1], c[2], 1.0) * 4)
    ca.data.foreach_set("color", flat_colors)

    return mesh, len(faces)

def setup_figure_a_scene(w=600, h=800, view="reference"):
    """Sets up camera and studio lighting to match Figure A's presentation exactly."""
    import bpy
    import mathutils

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        pr.compute_device_type = "CUDA"
        pr.get_devices()
        for d in pr.devices:
            d.use = True
        sc.cycles.device = "GPU"
    except Exception:
        sc.render.threads_mode = "FIXED"
        sc.render.threads = max(1, (os.cpu_count() or 4) - 2)

    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"

    # Studio neutral grey world background matching Figure A
    world = bpy.data.worlds.new("StudioWorld")
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.75, 0.75, 0.77, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4
    sc.world = world

    cd = bpy.data.cameras.new("FigACam")
    cd.type = "ORTHO"
    cd.ortho_scale = 2.45
    cd.clip_end = 100.0
    cam = bpy.data.objects.new("FigACam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam

    if view == "reference":
        # Figure A presentation angle: ~20 deg elevation, ~32 deg yaw
        elev = math.radians(22.0)
        yaw = math.radians(34.0)
        cd.shift_y = -0.06
    elif view == "iso_game":
        # In-game isometric: 30 deg elevation, 45 deg yaw
        elev = math.radians(30.0)
        yaw = math.radians(45.0)
        cd.shift_y = -0.08
    elif view == "front":
        elev = math.radians(8.0)
        yaw = math.radians(0.0)
        cd.shift_y = -0.05
    elif view == "closeup":
        elev = math.radians(15.0)
        yaw = math.radians(28.0)
        cd.ortho_scale = 1.05
        cd.shift_y = 0.24

    rot = mathutils.Euler((math.pi / 2 - elev, 0.0, yaw), "XYZ")
    cam.rotation_euler = rot
    cam.location = rot.to_matrix() @ mathutils.Vector((0.0, 0.0, 20.0)) + mathutils.Vector((0.0, 0.0, 0.85))

    # Studio 3-point lighting matching Figure A
    m = rot.to_matrix()
    to_key = (m @ mathutils.Vector((-0.75, 0.45, 0.65))).normalized()
    to_fill = (m @ mathutils.Vector((0.7, 0.25, 0.45))).normalized()
    to_rim = (m @ mathutils.Vector((0.0, -0.95, 0.35))).normalized()

    lights = [
        ("KeySun", "SUN", 3.6, (1.0, 0.97, 0.92), to_key, 6.0),
        ("FillSun", "SUN", 1.1, (0.8, 0.88, 1.0), to_fill, 25.0),
        ("RimSun", "SUN", 1.5, (1.0, 0.94, 0.88), to_rim, 15.0),
    ]
    for lname, ltype, nrg, col, dir_vec, ang in lights:
        ld = bpy.data.lights.new(lname, ltype)
        ld.energy, ld.color = nrg, col
        ld.angle = math.radians(ang)
        lo = bpy.data.objects.new(lname, ld)
        lo.rotation_euler = (-dir_vec).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lo)

    return sc

def render_view(out_path, coords, colors, view="reference", samples=32, w=600, h=800):
    import bpy
    sc = setup_figure_a_scene(w=w, h=h, view=view)
    mesh, num_faces = build_blender_mesh(coords, colors)
    obj = bpy.data.objects.new("FigureAHero", mesh)
    sc.collection.objects.link(obj)

    sc.cycles.samples = samples
    sc.render.filepath = out_path
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    return num_faces

def main():
    print("=== Generating Figure A 3D Voxel Hero ===")
    t0 = time.time()
    coords, colors, tags, stats = generate_figure_a_hero(scale=1.06, include_pedestal=True)
    dt = time.time() - t0

    print(f"Character voxels: {stats['character_voxels']} (total with plinth: {stats['total_voxels']}) generated in {dt:.3f}s")
    print(f"Height: {stats['height_voxels']} voxels tall")

    out_dir = "A:/IdleRealm/build/mockups/hero_voxel_realistic"
    os.makedirs(out_dir, exist_ok=True)

    views = [
        ("reference", "hero_fig_a_match.png", 600, 800),
        ("iso_game", "hero_fig_a_iso.png", 600, 800),
        ("closeup", "hero_fig_a_closeup.png", 600, 600),
        ("front", "hero_fig_a_front.png", 600, 800),
    ]

    for vname, fname, w, h in views:
        out_file = os.path.join(out_dir, fname)
        t_v0 = time.time()
        faces = render_view(out_file, coords, colors, view=vname, samples=32, w=w, h=h)
        print(f"Rendered {vname:12s} -> {fname} ({faces} surface quads) in {time.time()-t_v0:.2f}s")

if __name__ == "__main__":
    main()
