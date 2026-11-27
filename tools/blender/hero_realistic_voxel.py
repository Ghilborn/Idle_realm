"""Realistic 3D Voxel Hero generator for Idle Realm (V2 - High Detail Sculpted Anatomy).
Features:
- Precision anatomical sculpting: Asaro planar facial structure, athletic heroic V-taper,
  chiseled pectorals, 6-pack abs with linea alba, serratus anterior, lats, traps, erector spinae,
  3-headed deltoids, bicep/tricep definition, hands with 5 articulated fingers & knuckles,
  glutes, quadriceps with vastus medialis teardrop, twin calf gastrocnemius, malleoli ankles,
  and feet with plantar arch and 5 articulated toes.
- Procedural multi-lock styled hair with natural volume and strand highlights.
- 3D Voxel Ambient Occlusion (VAO) contact shading for dramatic muscle and facial depth.
- Multi-tone skin palette with subcutaneous warmth, highlights, and realistic facial features.
- Calibrated to ~20,000 active voxels.
"""
import math
import os
import sys
import time
import numpy as np

# -----------------------------------------------------------------------------
# Color Utilities
# -----------------------------------------------------------------------------

def hex_to_lin(h):
    h = h.lstrip("#")
    srgb = [int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]

def lin_to_srgb(c):
    return [12.92 * x if x <= 0.0031308 else 1.055 * (x ** (1.0 / 2.4)) - 0.055 for x in c]

# Rich heroic palette
SKIN_BASE = hex_to_lin("#e2ae8c")
SKIN_LIGHT = hex_to_lin("#eed0bd")
SKIN_WARM = hex_to_lin("#d88d6b")
SKIN_ROSE = hex_to_lin("#cd765d")
SKIN_SHADOW = hex_to_lin("#b26748")
SKIN_DEEP = hex_to_lin("#8e4b30")

LIPS_UPPER = hex_to_lin("#9e4f45")
LIPS_LOWER = hex_to_lin("#be6458")
EYE_WHITE = hex_to_lin("#f7f4ee")
EYE_IRIS = hex_to_lin("#385d85")
EYE_PUPIL = hex_to_lin("#0d0d0f")
EYE_SPEC = hex_to_lin("#ffffff")
EYEBROW = hex_to_lin("#2e1c12")

HAIR_ROOT = hex_to_lin("#20120a")
HAIR_BASE = hex_to_lin("#422716")
HAIR_MID = hex_to_lin("#583620")
HAIR_HIGH = hex_to_lin("#754b2d")
HAIR_TIP = hex_to_lin("#8f5e39")

NAIL_COLOR = hex_to_lin("#eed4c7")

# -----------------------------------------------------------------------------
# SDF Modeling Primitives
# -----------------------------------------------------------------------------

def smin(a, b, k=1.8):
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25

def smax(a, b, k=1.5):
    return -smin(-a, -b, k)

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

# -----------------------------------------------------------------------------
# High-Detail Realistic Anatomy Generator
# -----------------------------------------------------------------------------

def generate_sculpted_voxel_hero(target_voxels=20000, scale=1.12):
    """Generates an anatomically sculpted realistic voxel character."""
    # Base coordinate grid
    gx = np.arange(round(-24 * scale), round(25 * scale))
    gy = np.arange(round(-15 * scale), round(17 * scale))
    gz = np.arange(0, round(106 * scale))

    X, Y, Z = np.meshgrid(gx, gy, gz, indexing='ij')
    x = X / scale
    y = Y / scale
    z = Z / scale
    abs_x = np.abs(x)

    # =========================================================================
    # 1. HEAD & FACIAL ANATOMY (Asaro planar sculpting)
    # =========================================================================
    # Cranium (skull dome & occiput)
    d_cranium = sd_ellipsoid(x, y, z, 0.0, -0.6, 95.0, 5.0, 5.8, 5.8)
    # Forehead / Temples (squarer frontal bone with temple flats)
    d_forehead = sd_box(x, y, z, 0.0, 1.6, 95.5, 4.4, 3.4, 3.4, r=1.2)
    # Temporal recession (cuts into sides of forehead)
    d_temple_cut = sd_capsule(abs_x, y, z, 5.2, 1.5, 99.0, 5.0, 1.2, 93.5, 1.4)
    d_forehead = np.maximum(d_forehead, -d_temple_cut)

    # Brow ridge shelf (supraorbital ridge & glabella)
    d_brow_center = sd_box(x, y, z, 0.0, 3.4, 94.2, 1.6, 1.2, 0.9, r=0.4)
    d_brow_arches = sd_box(abs_x, y, z, 2.6, 3.2, 94.4, 2.0, 1.3, 0.8, r=0.4)
    d_brow = np.minimum(d_brow_center, d_brow_arches)

    # Cheekbones (Zygomatic arches - crisp high cheekbones)
    d_cheeks = sd_box(abs_x, y, z, 4.0, 2.2, 92.0, 1.4, 1.6, 1.4, r=0.5)

    # Eye orbits (deep orbital cavity indentation)
    d_eye_orbit = sd_ellipsoid(abs_x, y, z, 2.4, 3.2, 93.5, 1.6, 1.2, 1.1)

    # Nose (high nasal bone bridge, cartilage, defined tip, and nostril alae)
    d_nose_bridge = sd_tapered_capsule(x, y, z, 0.0, 3.4, 94.5, 0.0, 4.4, 91.5, 0.6, 0.85)
    d_nose_tip = sd_sphere(x, y, z, 0.0, 4.9, 91.0, 0.9)
    d_nostril_wings = sd_ellipsoid(abs_x, y, z, 1.1, 4.2, 90.8, 0.75, 0.8, 0.65)
    d_nose = smin(d_nose_bridge, d_nose_tip, k=0.5)
    d_nose = smin(d_nose, d_nostril_wings, k=0.4)

    # Philtrum groove (dip between nose and upper lip)
    d_philtrum = sd_capsule(x, y, z, 0.0, 4.6, 91.0, 0.0, 4.4, 89.5, 0.4)

    # Mouth & Lips (Cupid's bow upper lip, central tubercle lower lip)
    d_lip_upper = sd_box(x, y, z, 0.0, 4.0, 89.7, 2.2, 0.9, 0.55, r=0.25)
    d_lip_lower = sd_box(x, y, z, 0.0, 3.8, 88.7, 2.0, 1.0, 0.65, r=0.3)
    d_mouth_line = sd_capsule(x, y, z, -2.4, 4.2, 89.2, 2.4, 4.2, 89.2, 0.3)

    # Jawline (mandibular angle gonion -> mental protuberance)
    d_jaw_ramus = sd_capsule(abs_x, y, z, 4.6, -0.6, 92.5, 4.4, 0.8, 88.0, 1.4)
    d_jaw_body = sd_capsule(abs_x, y, z, 4.4, 0.8, 88.0, 1.8, 3.6, 87.2, 1.5)
    d_jaw = smin(d_jaw_ramus, d_jaw_body, k=0.8)

    # Chin (heroic square chin with subtle mental cleft)
    d_chin = sd_box(x, y, z, 0.0, 3.8, 87.0, 1.8, 1.4, 1.3, r=0.5)
    d_chin_cleft = sd_capsule(x, y, z, 0.0, 5.0, 88.0, 0.0, 5.0, 86.0, 0.3)
    d_chin = np.maximum(d_chin, -d_chin_cleft)

    # Ears (auricle, helix rim, antihelix, concha cavity, lobe)
    d_ear_rim = sd_ellipsoid(abs_x, y, z, 5.2, -0.6, 93.0, 0.6, 1.6, 2.4)
    d_ear_concha = sd_ellipsoid(abs_x, y, z, 5.3, -0.2, 93.0, 0.5, 0.9, 1.2)
    d_ear = np.maximum(d_ear_rim, -d_ear_concha)

    # Combine face base
    d_face = smin(d_cranium, d_forehead, k=1.4)
    d_face = np.maximum(d_face, -d_eye_orbit) # carve orbital cavities
    d_face = smin(d_face, d_brow, k=0.8)
    d_face = smin(d_face, d_cheeks, k=1.0)
    d_face = smin(d_face, d_jaw, k=1.2)
    d_face = smin(d_face, d_chin, k=0.8)
    d_face = smin(d_face, d_nose, k=0.6)
    d_face = smin(d_face, d_lip_upper, k=0.5)
    d_face = smin(d_face, d_lip_lower, k=0.5)
    d_face = np.maximum(d_face, -d_philtrum)
    d_face = np.minimum(d_face, d_ear)

    # Eyeballs (placed inside the orbits)
    d_eyeball = sd_sphere(abs_x, y, z, 2.4, 3.2, 93.4, 1.1)
    d_head = np.minimum(d_face, d_eyeball)

    # Styled Heroic Hair (multi-lock volumetric styling with side-part and bangs)
    d_hair_cap = sd_ellipsoid(x, y, z, 0.0, -0.8, 95.8, 5.4, 6.0, 5.6)
    # Swept top locks
    d_hair_lock1 = sd_capsule(x, y, z, -2.0, 0.0, 99.5, 3.5, 1.5, 98.0, 2.2)
    d_hair_lock2 = sd_capsule(x, y, z, -3.5, 1.0, 98.0, 1.0, 3.0, 96.5, 1.8)
    # Swept bangs framing face
    d_bang_left = sd_capsule(x, y, z, -1.0, 3.2, 97.5, -3.8, 3.2, 94.0, 1.2)
    d_bang_right = sd_capsule(x, y, z, 0.5, 3.4, 97.2, 3.2, 3.0, 94.5, 1.1)
    # Temples and sideburns
    d_sideburn_l = sd_capsule(x, y, z, -5.0, 0.6, 95.0, -4.8, 1.2, 91.0, 0.9)
    d_sideburn_r = sd_capsule(x, y, z, 5.0, 0.6, 95.0, 4.8, 1.2, 91.0, 0.9)
    # Nape / back of neck taper
    d_nape = sd_box(x, y, z, 0.0, -3.5, 90.0, 3.6, 2.2, 2.5, r=0.8)

    d_hair = smin(d_hair_cap, d_hair_lock1, k=1.0)
    d_hair = smin(d_hair, d_hair_lock2, k=1.0)
    d_hair = smin(d_hair, d_bang_left, k=0.8)
    d_hair = smin(d_hair, d_bang_right, k=0.8)
    d_hair = smin(d_hair, d_sideburn_l, k=0.6)
    d_hair = smin(d_hair, d_sideburn_r, k=0.6)
    d_hair = smin(d_hair, d_nape, k=1.0)

    # =========================================================================
    # 2. NECK & TRAPEZIUS
    # =========================================================================
    d_neck_cyl = sd_tapered_capsule(x, y, z, 0.0, 0.2, 88.0, 0.0, 0.6, 80.0, 3.0, 3.6)
    # Thyroid cartilage / Adam's apple
    d_adams = sd_sphere(x, y, z, 0.0, 3.0, 85.0, 1.0)
    # Sternocleidomastoid columns (mastoid process -> sternal notch)
    d_scm = sd_capsule(abs_x, y, z, 4.2, -0.6, 89.0, 1.4, 2.8, 80.5, 1.0)
    # Trapezius muscle slope (neck -> acromion process)
    d_traps = sd_tapered_capsule(abs_x, y, z, 2.0, -1.2, 87.0, 10.5, -0.6, 80.0, 2.4, 3.2)

    d_neck = smin(d_neck_cyl, d_adams, k=0.6)
    d_neck = smin(d_neck, d_scm, k=0.8)
    d_neck = smin(d_neck, d_traps, k=1.4)

    # =========================================================================
    # 3. ATHLETIC TORSO & HEROIC V-TAPER
    # =========================================================================
    # Thoracic cage (ribcage barrel)
    d_ribcage = sd_ellipsoid(x, y, z, 0.0, 0.6, 75.0, 10.2, 6.4, 7.8)

    # Clavicles (S-curve collarbones)
    d_clav_med = sd_capsule(abs_x, y, z, 1.0, 2.6, 81.0, 6.0, 2.4, 80.6, 0.85)
    d_clav_lat = sd_capsule(abs_x, y, z, 6.0, 2.4, 80.6, 11.0, 0.8, 80.2, 0.85)
    d_clavicle = smin(d_clav_med, d_clav_lat, k=0.5)

    # Pectoralis Major (chiseled plates with sternal gap and lower pectoral crease)
    d_pec_plate = sd_box(abs_x, y, z, 5.2, 3.8, 76.5, 4.4, 2.5, 3.5, r=1.0)
    d_pec_clavicular = sd_box(abs_x, y, z, 4.8, 3.2, 79.5, 4.0, 2.2, 1.5, r=0.8)
    d_pecs = smin(d_pec_plate, d_pec_clavicular, k=0.8)
    # Sternal cleavage cleft
    d_sternal_cleft = sd_capsule(x, y, z, 0.0, 5.5, 81.0, 0.0, 5.5, 72.0, 1.0)
    d_pecs = np.maximum(d_pecs, -d_sternal_cleft)
    # Lower pectoral line cut
    d_pec_undercut = sd_capsule(abs_x, y, z, 1.0, 5.0, 72.8, 10.0, 3.5, 74.8, 0.8)
    d_pecs = np.maximum(d_pecs, -d_pec_undercut)

    # Core & Abdominal wall
    d_core = sd_tapered_capsule(x, y, z, 0.0, 0.4, 75.0, 0.0, 0.2, 57.0, 7.8, 7.2)

    # Rectus Abdominis (defined 6-pack with transverse intersections)
    d_abs_1 = sd_box(abs_x, y, z, 2.4, 3.6, 70.5, 2.0, 1.4, 1.6, r=0.6)
    d_abs_2 = sd_box(abs_x, y, z, 2.3, 3.5, 66.5, 2.0, 1.4, 1.6, r=0.6)
    d_abs_3 = sd_box(abs_x, y, z, 2.2, 3.3, 62.2, 2.0, 1.4, 1.6, r=0.6)
    d_abs = np.minimum(d_abs_1, np.minimum(d_abs_2, d_abs_3))
    # Linea alba (center vertical furrow)
    d_linea_alba = sd_capsule(x, y, z, 0.0, 5.0, 73.0, 0.0, 4.6, 56.5, 0.75)
    d_abs = np.maximum(d_abs, -d_linea_alba)
    # Umbilicus (navel depression)
    d_navel = sd_sphere(x, y, z, 0.0, 3.8, 64.5, 0.8)

    # Serratus anterior (ribcage muscle teeth)
    d_serratus_1 = sd_box(abs_x, y, z, 8.4, 2.0, 72.0, 1.4, 1.8, 0.9, r=0.4)
    d_serratus_2 = sd_box(abs_x, y, z, 8.2, 1.6, 69.5, 1.4, 1.8, 0.9, r=0.4)
    d_serratus_3 = sd_box(abs_x, y, z, 8.0, 1.2, 67.0, 1.4, 1.8, 0.9, r=0.4)
    d_serratus = np.minimum(d_serratus_1, np.minimum(d_serratus_2, d_serratus_3))

    # External Obliques (flank contouring)
    d_obliques = sd_tapered_capsule(abs_x, y, z, 7.2, 0.6, 67.0, 7.8, 0.4, 58.0, 1.8, 2.2)
    # Inguinal furrow ("Adonis belt")
    d_adonis = sd_capsule(abs_x, y, z, 7.6, 1.0, 58.5, 2.2, 3.4, 54.0, 0.8)

    # Back musculature: Spine groove, Erector Spinae, Scapulae, Latissimus Dorsi
    d_spine_furrow = sd_capsule(x, y, z, 0.0, -5.8, 81.0, 0.0, -5.2, 54.0, 0.9)
    d_erector_spinae = sd_capsule(abs_x, y, z, 2.4, -4.6, 78.0, 2.2, -4.4, 57.0, 2.0)
    d_scapulae = sd_box(abs_x, y, z, 5.4, -4.8, 76.0, 3.6, 1.6, 4.0, r=0.9)
    d_lats = sd_tapered_capsule(abs_x, y, z, 9.4, -2.4, 76.5, 6.8, -2.6, 62.5, 2.4, 1.9)

    # Combine torso
    d_torso = smin(d_ribcage, d_core, k=1.8)
    d_torso = smin(d_torso, d_pecs, k=1.2)
    d_torso = smin(d_torso, d_clavicle, k=0.8)
    d_torso = smin(d_torso, d_abs, k=1.0)
    d_torso = np.maximum(d_torso, -d_navel)
    d_torso = smin(d_torso, d_serratus, k=1.0)
    d_torso = smin(d_torso, d_obliques, k=1.2)
    d_torso = smin(d_torso, d_adonis, k=0.8)
    d_torso = smin(d_torso, d_erector_spinae, k=1.2)
    d_torso = smin(d_torso, d_scapulae, k=1.2)
    d_torso = smin(d_torso, d_lats, k=1.8)
    d_torso = np.maximum(d_torso, -d_spine_furrow)

    # =========================================================================
    # 4. PELVIS & GLUTEAL ANATOMY
    # =========================================================================
    d_pelvis_core = sd_tapered_capsule(x, y, z, 0.0, 0.0, 58.0, 0.0, -0.2, 51.5, 7.6, 7.0)
    # Gluteus Maximus (muscular buttocks with cleft)
    d_glute_cheeks = sd_box(abs_x, y, z, 4.0, -3.4, 53.0, 3.8, 3.2, 4.0, r=1.4)
    d_glute_cleft = sd_capsule(x, y, z, 0.0, -6.5, 57.0, 0.0, -6.0, 48.5, 0.95)
    d_glutes = np.maximum(d_glute_cheeks, -d_glute_cleft)
    # Gluteus Medius (lateral hip shelf)
    d_hip_shelf = sd_ellipsoid(abs_x, y, z, 7.5, -0.6, 53.5, 1.8, 3.2, 3.0)

    d_pelvis = smin(d_pelvis_core, d_glutes, k=1.4)
    d_pelvis = smin(d_pelvis, d_hip_shelf, k=1.2)

    # =========================================================================
    # 5. LOWER LIMBS & FEET (Natural athletic stance, 5 distinct toes)
    # =========================================================================
    # Thighs
    thigh_top_x, thigh_top_y, thigh_top_z = 4.8, 0.2, 51.5
    knee_x, knee_y, knee_z = 5.4, 0.4, 30.5

    d_thigh_bone = sd_tapered_capsule(abs_x, y, z, thigh_top_x, thigh_top_y, thigh_top_z, knee_x, knee_y, knee_z, 4.4, 3.2)
    # Rectus femoris (anterior midline)
    d_rec_fem = sd_tapered_capsule(abs_x, y, z, thigh_top_x, thigh_top_y + 1.4, thigh_top_z - 3.0, knee_x, knee_y + 1.1, knee_z + 4.0, 2.3, 1.9)
    # Vastus lateralis (outer muscular sweep)
    d_vast_lat = sd_tapered_capsule(abs_x, y, z, thigh_top_x + 2.2, thigh_top_y - 0.2, thigh_top_z - 4.0, knee_x + 1.5, knee_y + 0.2, knee_z + 4.0, 2.4, 1.8)
    # Vastus medialis (distinct teardrop muscle above inner knee!)
    d_vast_med = sd_box(abs_x, y, z, knee_x - 1.5, knee_y + 1.1, knee_z + 3.4, 1.9, 1.8, 2.6, r=0.8)
    # Hamstrings (back of thigh)
    d_hamstring = sd_tapered_capsule(abs_x, y, z, thigh_top_x, thigh_top_y - 2.0, thigh_top_z - 2.0, knee_x, knee_y - 1.6, knee_z + 3.0, 2.9, 2.2)

    d_thigh = smin(d_thigh_bone, d_rec_fem, k=1.1)
    d_thigh = smin(d_thigh, d_vast_lat, k=1.1)
    d_thigh = smin(d_thigh, d_vast_med, k=0.9)
    d_thigh = smin(d_thigh, d_hamstring, k=1.3)

    # Knee (Patella, tendon, condyles)
    d_patella = sd_box(abs_x, y, z, knee_x, knee_y + 2.3, knee_z, 1.4, 1.1, 1.7, r=0.4)
    d_patellar_tendon = sd_capsule(abs_x, y, z, knee_x, knee_y + 2.0, knee_z, knee_x, knee_y + 1.8, knee_z - 3.0, 0.7)
    d_condyles = sd_box(abs_x, y, z, knee_x, knee_y - 0.2, knee_z, 2.9, 2.6, 2.2, r=0.8)
    d_knee = smin(d_patella, d_patellar_tendon, k=0.4)
    d_knee = smin(d_knee, d_condyles, k=0.9)

    # Shins & Calves
    ankle_x, ankle_y, ankle_z = 5.6, -0.4, 6.8
    d_shin_bone = sd_tapered_capsule(abs_x, y, z, knee_x, knee_y, knee_z, ankle_x, ankle_y, ankle_z, 2.9, 1.8)
    # Tibial crest (sharp anterior shin)
    d_tibia = sd_tapered_capsule(abs_x, y, z, knee_x, knee_y + 1.9, knee_z - 2.0, ankle_x, ankle_y + 1.3, ankle_z + 2.0, 1.2, 0.85)
    # Gastrocnemius (twin calf bellies: medial hangs lower!)
    d_calf_outer = sd_box(abs_x, y, z, knee_x + 1.3, knee_y - 2.0, knee_z - 6.5, 2.2, 2.4, 4.2, r=1.0)
    d_calf_inner = sd_box(abs_x, y, z, knee_x - 1.2, knee_y - 1.9, knee_z - 8.4, 2.3, 2.4, 4.5, r=1.0)
    # Achilles tendon
    d_achilles = sd_tapered_capsule(abs_x, y, z, ankle_x, ankle_y - 2.0, ankle_z + 8.0, ankle_x, ankle_y - 2.0, ankle_z, 1.4, 1.2)

    d_lower_leg = smin(d_shin_bone, d_tibia, k=0.7)
    d_lower_leg = smin(d_lower_leg, d_calf_outer, k=1.3)
    d_lower_leg = smin(d_lower_leg, d_calf_inner, k=1.3)
    d_lower_leg = smin(d_lower_leg, d_achilles, k=0.9)

    # Ankle malleoli (inner higher and forward, outer lower and back)
    d_malleolus_inner = sd_sphere(abs_x, y, z, ankle_x - 1.7, ankle_y + 0.3, ankle_z + 0.9, 1.1)
    d_malleolus_outer = sd_sphere(abs_x, y, z, ankle_x + 1.7, ankle_y - 0.4, ankle_z - 0.5, 1.1)
    d_ankle = np.minimum(d_malleolus_inner, d_malleolus_outer)

    # Foot (calcaneus, high medial arch, metatarsal ball, 5 distinct articulated toes)
    d_heel = sd_box(abs_x, y, z, ankle_x, ankle_y - 3.4, 2.4, 1.8, 2.6, 2.2, r=0.7)
    d_midfoot = sd_box(abs_x, y, z, ankle_x, ankle_y + 1.2, 2.2, 1.9, 3.2, 1.8, r=0.6)
    # Medial arch cut (carves out high instep on inner side)
    d_arch_cut = sd_ellipsoid(abs_x, y, z, ankle_x - 1.8, ankle_y + 0.5, 0.5, 1.2, 2.5, 1.4)
    d_foot_body = smin(d_heel, d_midfoot, k=1.0)
    d_foot_body = np.maximum(d_foot_body, -d_arch_cut)

    # 5 Articulated Toes with defined joints
    d_toe_1 = sd_tapered_capsule(abs_x, y, z, ankle_x - 1.3, ankle_y + 4.8, 1.4, ankle_x - 1.3, ankle_y + 7.4, 1.2, 1.0, 0.9) # Big toe
    d_toe_2 = sd_tapered_capsule(abs_x, y, z, ankle_x - 0.3, ankle_y + 4.9, 1.3, ankle_x - 0.3, ankle_y + 7.6, 1.1, 0.8, 0.75)
    d_toe_3 = sd_tapered_capsule(abs_x, y, z, ankle_x + 0.6, ankle_y + 4.8, 1.2, ankle_x + 0.6, ankle_y + 7.2, 1.0, 0.75, 0.7)
    d_toe_4 = sd_tapered_capsule(abs_x, y, z, ankle_x + 1.4, ankle_y + 4.6, 1.1, ankle_x + 1.4, ankle_y + 6.6, 0.9, 0.7, 0.65)
    d_toe_5 = sd_tapered_capsule(abs_x, y, z, ankle_x + 2.0, ankle_y + 4.3, 1.0, ankle_x + 2.0, ankle_y + 5.9, 0.8, 0.65, 0.6) # Pinky toe
    d_toes = np.minimum(d_toe_1, np.minimum(d_toe_2, np.minimum(d_toe_3, np.minimum(d_toe_4, d_toe_5))))

    d_foot = smin(d_foot_body, d_toes, k=0.8)
    d_foot = np.maximum(d_foot, -z) # flat ground plane contact

    d_leg = smin(d_thigh, d_knee, k=1.0)
    d_leg = smin(d_leg, d_lower_leg, k=1.1)
    d_leg = np.minimum(d_leg, d_ankle)
    d_leg = smin(d_leg, d_foot, k=0.9)

    # =========================================================================
    # 6. ARMS & DETAILED HANDS (5 fingers with knuckles, athletic grip)
    # =========================================================================
    sh_x, sh_y, sh_z = 11.6, 0.2, 78.5
    # Deltoid 3 heads
    d_delt_ant = sd_box(abs_x, y, z, sh_x, sh_y + 1.4, sh_z, 2.2, 1.8, 2.8, r=0.7)
    d_delt_lat = sd_box(abs_x, y, z, sh_x + 1.5, sh_y, sh_z, 1.8, 2.2, 3.2, r=0.8)
    d_delt_post = sd_box(abs_x, y, z, sh_x, sh_y - 1.4, sh_z, 2.0, 1.8, 2.8, r=0.7)
    d_deltoid = smin(d_delt_ant, smin(d_delt_lat, d_delt_post, k=0.8), k=0.8)

    # Upper Arm: Biceps peak & Triceps Horseshoe (relaxed athletic angle)
    elb_x, elb_y, elb_z = 14.8, -0.4, 63.8
    d_humerus = sd_tapered_capsule(abs_x, y, z, sh_x, sh_y, sh_z, elb_x, elb_y, elb_z, 2.8, 2.4)
    d_bicep_peak = sd_box(abs_x, y, z, (sh_x + elb_x)*0.5 - 0.2, (sh_y + elb_y)*0.5 + 1.5, (sh_z + elb_z)*0.5, 1.9, 2.2, 4.4, r=0.9)
    d_tricep_horseshoe = sd_box(abs_x, y, z, (sh_x + elb_x)*0.5 + 0.3, (sh_y + elb_y)*0.5 - 1.5, (sh_z + elb_z)*0.5, 2.1, 2.3, 4.8, r=0.9)
    d_upper_arm = smin(d_humerus, d_bicep_peak, k=0.9)
    d_upper_arm = smin(d_upper_arm, d_tricep_horseshoe, k=1.0)

    # Elbow olecranon bone point
    d_olecranon = sd_sphere(abs_x, y, z, elb_x + 0.3, elb_y - 1.7, elb_z, 1.3)

    # Forearm: Brachioradialis sweep & wrist taper
    wri_x, wri_y, wri_z = 16.6, 1.6, 50.8
    d_forearm_core = sd_tapered_capsule(abs_x, y, z, elb_x, elb_y, elb_z, wri_x, wri_y, wri_z, 2.4, 1.6)
    d_brachioradialis = sd_box(abs_x, y, z, elb_x + 1.3, elb_y + 0.9, elb_z - 2.6, 1.8, 1.9, 4.0, r=0.8)
    d_forearm = smin(d_forearm_core, d_brachioradialis, k=1.0)

    # Hands: Palm, thenar/hypothenar pads, 5 articulated fingers with natural curl
    palm_x, palm_y, palm_z = wri_x + 0.2, wri_y + 0.2, wri_z - 3.4
    d_palm_core = sd_box(abs_x, y, z, palm_x, palm_y, palm_z, 1.8, 1.3, 2.5, r=0.5)
    d_thenar_pad = sd_sphere(abs_x, y, z, palm_x - 0.8, palm_y + 0.9, palm_z + 0.8, 1.3) # thumb base
    d_hypothenar = sd_sphere(abs_x, y, z, palm_x + 0.8, palm_y + 0.4, palm_z + 0.2, 1.1)
    d_palm = smin(d_palm_core, d_thenar_pad, k=0.6)
    d_palm = smin(d_palm, d_hypothenar, k=0.6)

    # Knuckles across back of hand
    d_knuckle_1 = sd_sphere(abs_x, y, z, palm_x - 1.0, palm_y - 0.4, palm_z - 1.5, 0.75)
    d_knuckle_2 = sd_sphere(abs_x, y, z, palm_x - 0.3, palm_y - 0.5, palm_z - 1.6, 0.78)
    d_knuckle_3 = sd_sphere(abs_x, y, z, palm_x + 0.4, palm_y - 0.5, palm_z - 1.5, 0.75)
    d_knuckle_4 = sd_sphere(abs_x, y, z, palm_x + 1.1, palm_y - 0.4, palm_z - 1.4, 0.7)
    d_knuckles = np.minimum(d_knuckle_1, np.minimum(d_knuckle_2, np.minimum(d_knuckle_3, d_knuckle_4)))

    # 5 Fingers with realistic curved phalanges
    # Thumb (opposed, forward/medial)
    d_thumb_p1 = sd_capsule(abs_x, y, z, palm_x - 0.9, palm_y + 1.1, palm_z + 0.9, palm_x - 1.5, palm_y + 2.3, palm_z + 0.1, 0.75)
    d_thumb_p2 = sd_capsule(abs_x, y, z, palm_x - 1.5, palm_y + 2.3, palm_z + 0.1, palm_x - 1.6, palm_y + 2.6, palm_z - 1.0, 0.65)
    d_thumb = smin(d_thumb_p1, d_thumb_p2, k=0.4)

    # Index finger (3 phalanges, slight curl)
    d_fin_index = sd_tapered_capsule(abs_x, y, z, palm_x - 1.0, palm_y + 0.1, palm_z - 2.0, palm_x - 1.1, palm_y + 0.4, palm_z - 5.8, 0.68, 0.52)
    # Middle finger (longest)
    d_fin_mid = sd_tapered_capsule(abs_x, y, z, palm_x - 0.3, palm_y + 0.0, palm_z - 2.2, palm_x - 0.3, palm_y + 0.3, palm_z - 6.6, 0.7, 0.54)
    # Ring finger
    d_fin_ring = sd_tapered_capsule(abs_x, y, z, palm_x + 0.4, palm_y - 0.1, palm_z - 2.1, palm_x + 0.4, palm_y + 0.2, palm_z - 6.0, 0.68, 0.5)
    # Pinky finger
    d_fin_pinky = sd_tapered_capsule(abs_x, y, z, palm_x + 1.1, palm_y - 0.2, palm_z - 1.8, palm_x + 1.1, palm_y + 0.1, palm_z - 4.8, 0.6, 0.45)

    d_fingers = np.minimum(d_thumb, np.minimum(d_fin_index, np.minimum(d_fin_mid, np.minimum(d_fin_ring, d_fin_pinky))))
    d_hand = smin(d_palm, d_knuckles, k=0.5)
    d_hand = np.minimum(d_hand, d_fingers)

    d_arm = smin(d_deltoid, d_upper_arm, k=1.0)
    d_arm = smin(d_arm, d_olecranon, k=0.7)
    d_arm = smin(d_arm, d_forearm, k=0.9)
    d_arm = smin(d_arm, d_hand, k=0.8)

    # =========================================================================
    # 7. COMBINE FULL ATHLETIC BODY
    # =========================================================================
    d_body = smin(d_head, d_neck, k=1.3)
    d_body = smin(d_body, d_torso, k=1.8)
    d_body = smin(d_body, d_pelvis, k=1.8)
    d_body = smin(d_body, d_leg, k=1.6)
    d_body = smin(d_body, d_arm, k=1.4)

    # Union body and hair
    d_total = np.minimum(d_body, d_hair)
    active = d_total <= 0.0

    # Coordinate arrays of active voxels
    voxels_idx = np.argwhere(active)
    gx_act = gx[voxels_idx[:, 0]]
    gy_act = gy[voxels_idx[:, 1]]
    gz_act = gz[voxels_idx[:, 2]]

    x_act = gx_act / scale
    y_act = gy_act / scale
    z_act = gz_act / scale
    abs_x_act = np.abs(x_act)

    voxel_coords = list(zip(gx_act.tolist(), gy_act.tolist(), gz_act.tolist()))
    coord_set = set(voxel_coords)

    # =========================================================================
    # 8. VOXEL AMBIENT OCCLUSION (VAO) CALCULATION
    # =========================================================================
    # For every surface voxel, count how many of its 26 neighborhood voxels are filled
    ao_values = {}
    offsets_26 = [(dx, dy, dz) for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1) if not (dx == 0 and dy == 0 and dz == 0)]

    for (vx, vy, vz) in voxel_coords:
        # Check if surface voxel (at least one direct 6-face neighbor is empty)
        is_surface = any((vx + dx, vy + dy, vz + dz) not in coord_set for dx, dy, dz in [(1,0,0), (-1,0,0), (0,1,0), (0,-1,0), (0,0,1), (0,0,-1)])
        if is_surface:
            filled_neighbors = sum(1 for dx, dy, dz in offsets_26 if (vx + dx, vy + dy, vz + dz) in coord_set)
            # 6 neighbors = exposed corner/crest (AO = 1.0)
            # 22 neighbors = deep crevice/recess (AO = 0.65)
            ao = 1.0 - np.clip((filled_neighbors - 7) / 16.0, 0.0, 1.0) * 0.35
            ao_values[(vx, vy, vz)] = ao
        else:
            ao_values[(vx, vy, vz)] = 0.65

    # =========================================================================
    # 9. ADVANCED SHADING & FEATURE COLORING
    # =========================================================================
    voxel_colors = {}
    voxel_tags = {}

    d_hair_act = d_hair[active]
    is_hair = d_hair_act <= 0.05

    region_counts = {
        "head": 0, "hair": 0, "torso": 0, "arms_upper": 0, "arms_lower": 0,
        "hands": 0, "pelvis": 0, "legs_upper": 0, "legs_lower": 0, "feet": 0
    }

    for i in range(len(voxel_coords)):
        pt = voxel_coords[i]
        px, py, pz = x_act[i], y_act[i], z_act[i]
        p_abs_x = abs_x_act[i]
        ao = ao_values.get(pt, 1.0)

        # ---------------------------------------------------------------------
        # Hair Coloring
        # ---------------------------------------------------------------------
        if is_hair[i]:
            reg = "hair"
            # Height and strand hue variation
            if pz > 98.0 or (py > 2.2 and pz > 96.0):
                col = HAIR_HIGH if (int(px * 3 + pz) % 2 == 0) else HAIR_TIP
            elif pz < 92.0 and py < -1.0:
                col = HAIR_ROOT
            else:
                col = HAIR_MID if (int(px * 2 + py) % 3 != 0) else HAIR_BASE
            # Apply AO darkening in crevices
            col = [c * ao for c in col]

        # ---------------------------------------------------------------------
        # Head & Facial Features
        # ---------------------------------------------------------------------
        elif pz >= 87.0:
            reg = "head"
            # Eye socket and eyeballs
            if (pz >= 92.5 and pz <= 94.2) and (p_abs_x >= 1.6 and p_abs_x <= 3.3) and py >= 2.6:
                # Eyeball surface
                if py >= 3.0:
                    if pz >= 93.8 and p_abs_x >= 2.5: # tiny specular highlight
                        col = EYE_SPEC
                    elif p_abs_x >= 2.2 and p_abs_x <= 2.7 and pz >= 93.0 and pz <= 93.6:
                        col = EYE_PUPIL
                    elif p_abs_x >= 1.9 and p_abs_x <= 2.9:
                        col = EYE_IRIS
                    else:
                        col = EYE_WHITE
                else:
                    col = SKIN_SHADOW
            # Eyebrows
            elif (pz >= 94.4 and pz <= 95.4) and (p_abs_x >= 1.2 and p_abs_x <= 3.8) and py >= 2.8:
                col = EYEBROW
            # Lips
            elif (pz >= 88.2 and pz <= 90.2) and p_abs_x <= 2.4 and py >= 3.4:
                col = LIPS_UPPER if pz >= 89.3 else LIPS_LOWER
            # Nose tip & alae (warm peach/rose tone)
            elif py >= 4.0 and pz <= 92.5:
                col = [c * 1.05 for c in SKIN_ROSE]
            # Ears (warm peach)
            elif p_abs_x >= 4.8 and py < 0.5:
                col = SKIN_WARM
            # Forehead highlight
            elif pz >= 95.0 and py >= 2.0:
                col = SKIN_LIGHT
            # Cheeks
            elif pz >= 91.0 and pz <= 93.0 and p_abs_x >= 2.8 and py >= 2.0:
                col = SKIN_WARM
            # Jawline / chin
            elif pz <= 88.0 and py >= 3.2:
                col = SKIN_LIGHT if p_abs_x < 1.4 else SKIN_BASE
            else:
                col = SKIN_BASE
            col = [c * ao for c in col]

        # ---------------------------------------------------------------------
        # Neck & Traps
        # ---------------------------------------------------------------------
        elif pz >= 80.0 and p_abs_x < 9.5:
            reg = "torso"
            col = SKIN_SHADOW if (pz < 83.0 or py < -1.0) else SKIN_WARM
            col = [c * ao for c in col]

        # ---------------------------------------------------------------------
        # Torso (Chest, Abs, Back)
        # ---------------------------------------------------------------------
        elif pz >= 56.0 and p_abs_x < 10.0:
            reg = "torso"
            # Clavicles (bright bony highlight)
            if pz >= 79.5 and py >= 2.0:
                col = SKIN_LIGHT
            # Pectoral plates (highlight on chest swell, shadow in cleft and undercut)
            elif pz >= 74.0 and py >= 3.0:
                if p_abs_x <= 1.2 or pz <= 74.5: # cleft / crease
                    col = SKIN_SHADOW
                elif p_abs_x >= 4.5 and p_abs_x <= 6.5 and pz >= 76.0 and pz <= 78.0 and py >= 4.2: # areola
                    col = SKIN_ROSE
                else:
                    col = SKIN_LIGHT
            # 6-Pack Abs (crests highlight, tendinous intersections shadow)
            elif pz >= 60.0 and pz < 73.0 and py >= 2.6:
                if p_abs_x <= 0.9 or (abs(pz - 64.5) < 0.8) or (abs(pz - 68.5) < 0.8): # linea alba / horizontal cuts
                    col = SKIN_SHADOW
                else:
                    col = SKIN_LIGHT
            # Inguinal groove ("Adonis belt")
            elif pz >= 55.0 and pz < 60.0 and py >= 2.0:
                col = SKIN_SHADOW if p_abs_x < 2.0 else SKIN_WARM
            # Back & Spine
            elif py < -2.0:
                col = SKIN_SHADOW if p_abs_x <= 1.2 else SKIN_BASE
            else:
                col = SKIN_BASE
            col = [c * ao for c in col]

        # ---------------------------------------------------------------------
        # Pelvis & Glutes
        # ---------------------------------------------------------------------
        elif pz >= 49.0 and p_abs_x < 9.0:
            reg = "pelvis"
            # Gluteal fold & intergluteal cleft
            if py < -2.0 and p_abs_x <= 1.2:
                col = SKIN_DEEP
            elif py < -1.5:
                col = SKIN_WARM
            else:
                col = SKIN_BASE
            col = [c * ao for c in col]

        # ---------------------------------------------------------------------
        # Upper Arms (Deltoid, Bicep, Tricep)
        # ---------------------------------------------------------------------
        elif p_abs_x >= 9.5 and pz >= 63.0:
            reg = "arms_upper"
            # Deltoid highlight on outer shoulder
            if pz >= 77.0 and p_abs_x >= 12.0:
                col = SKIN_LIGHT
            # Bicep anterior swell
            elif py >= 1.2 and pz >= 67.0 and pz <= 75.0:
                col = SKIN_LIGHT
            # Tricep posterior
            elif py <= -1.2 and pz >= 67.0 and pz <= 75.0:
                col = SKIN_BASE
            else:
                col = SKIN_BASE
            col = [c * ao for c in col]

        # ---------------------------------------------------------------------
        # Forearms (Brachioradialis, Wrist)
        # ---------------------------------------------------------------------
        elif p_abs_x >= 12.0 and pz >= 50.0 and pz < 63.0:
            reg = "arms_lower"
            # Brachioradialis crest
            if py >= 0.8 and pz >= 58.0:
                col = SKIN_LIGHT
            # Elbow point
            elif p_abs_x >= 14.0 and py <= -1.2 and pz >= 62.0:
                col = SKIN_ROSE
            else:
                col = SKIN_BASE
            col = [c * ao for c in col]

        # ---------------------------------------------------------------------
        # Hands (Palms, Fingers, Nails)
        # ---------------------------------------------------------------------
        elif p_abs_x >= 13.0 and pz < 50.0:
            reg = "hands"
            # Fingernails (tips of fingers facing forward/down)
            if pz <= 46.2 and py >= 0.4:
                col = NAIL_COLOR
            # Knuckles (warm pinkish highlights on knuckles)
            elif py <= -0.2 and pz >= 47.0 and pz <= 49.0:
                col = SKIN_ROSE
            # Palm / thenar pad
            elif py >= 0.6:
                col = SKIN_WARM
            else:
                col = SKIN_BASE
            col = [c * ao for c in col]

        # ---------------------------------------------------------------------
        # Thighs (Quads, Vastus Medialis, Hamstrings)
        # ---------------------------------------------------------------------
        elif pz >= 30.5 and p_abs_x < 12.0:
            reg = "legs_upper"
            # Vastus medialis teardrop (warm highlight on inner knee)
            if pz >= 32.0 and pz <= 37.0 and p_abs_x <= 4.6 and py >= 1.2:
                col = SKIN_LIGHT
            # Rectus femoris crest
            elif py >= 2.0 and pz >= 36.0:
                col = SKIN_LIGHT
            # Hamstrings back
            elif py <= -1.5:
                col = SKIN_BASE
            else:
                col = SKIN_BASE
            col = [c * ao for c in col]

        # ---------------------------------------------------------------------
        # Lower Legs (Shins, Calves, Ankles)
        # ---------------------------------------------------------------------
        elif pz >= 6.8 and pz < 30.5 and p_abs_x < 12.0:
            reg = "legs_lower"
            # Patella / kneecap (bony highlight & warm tendon)
            if pz >= 28.5 and pz <= 32.5 and py >= 2.0:
                col = SKIN_LIGHT if pz >= 30.0 else SKIN_ROSE
            # Tibial shin crest (sharp highlight down anterior leg)
            elif py >= 1.4 and pz < 27.0:
                col = SKIN_LIGHT
            # Calf muscle swell
            elif py <= -1.4 and pz >= 16.0 and pz <= 25.0:
                col = SKIN_BASE
            # Malleoli ankle bones
            elif pz <= 9.0 and (p_abs_x >= 7.0 or p_abs_x <= 4.2):
                col = SKIN_LIGHT
            else:
                col = SKIN_BASE
            col = [c * ao for c in col]

        # ---------------------------------------------------------------------
        # Feet (Heel, Arch, Toes, Nails)
        # ---------------------------------------------------------------------
        else:
            reg = "feet"
            # Toenails
            if pz <= 2.2 and py >= 6.0:
                col = NAIL_COLOR
            # Toe tips
            elif py >= 5.5:
                col = SKIN_ROSE
            # Heel
            elif py <= -2.0:
                col = SKIN_WARM
            else:
                col = SKIN_BASE
            col = [c * ao for c in col]

        region_counts[reg] += 1
        voxel_tags[pt] = reg
        voxel_colors[pt] = tuple(col)

    stats = {
        "total_voxels": len(voxel_coords),
        "scale": scale,
        "height_voxels": int(np.max(gz_act) + 1),
        "regions": region_counts
    }

    return voxel_coords, voxel_colors, voxel_tags, stats

# -----------------------------------------------------------------------------
# Blender Mesh & Cycles Scene Generation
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

    mesh = bpy.data.meshes.new("SculptedVoxelHeroMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    mat = bpy.data.materials.new("SculptedVoxelHeroMat")
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        attr = nt.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = "Col"
        nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.68
    mesh.materials.append(mat)

    ca = mesh.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    flat_colors = []
    for c in face_colors:
        flat_colors.extend((c[0], c[1], c[2], 1.0) * 4)
    ca.data.foreach_set("color", flat_colors)

    return mesh, len(faces)

def setup_blender_scene(w=512, h=512, view="iso"):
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

    world = bpy.data.worlds.new("VoxelWorld")
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.04, 0.04, 0.06, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.45
    sc.world = world

    cd = bpy.data.cameras.new("HeroCam")
    cd.type = "ORTHO"
    cd.ortho_scale = 2.4
    cd.clip_end = 100.0
    cam = bpy.data.objects.new("HeroCam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam

    elev = math.radians(30.0) # 2:1 isometric diamond
    if view == "iso":
        yaw = math.radians(45.0)
        cd.shift_y = -0.08
    elif view == "front":
        elev = math.radians(8.0)
        yaw = math.radians(0.0)
        cd.shift_y = -0.05
    elif view == "side":
        elev = math.radians(8.0)
        yaw = math.radians(90.0)
        cd.shift_y = -0.05
    elif view == "back":
        elev = math.radians(12.0)
        yaw = math.radians(180.0)
        cd.shift_y = -0.05
    elif view == "iso_sw":
        yaw = math.radians(135.0)
        cd.shift_y = -0.08
    elif view == "closeup_face":
        elev = math.radians(10.0)
        yaw = math.radians(25.0) # 3/4 face portrait
        cd.ortho_scale = 0.65
        cd.shift_y = 0.38
    elif view == "closeup_torso":
        elev = math.radians(10.0)
        yaw = math.radians(20.0)
        cd.ortho_scale = 1.0
        cd.shift_y = 0.16

    rot = mathutils.Euler((math.pi / 2 - elev, 0.0, yaw), "XYZ")
    cam.rotation_euler = rot
    cam.location = rot.to_matrix() @ mathutils.Vector((0.0, 0.0, 20.0)) + mathutils.Vector((0.0, 0.0, 0.9))

    m = rot.to_matrix()
    to_key = (m @ mathutils.Vector((-0.7, 0.5, 0.6))).normalized()
    to_fill = (m @ mathutils.Vector((0.7, 0.2, 0.5))).normalized()
    to_rim = (m @ mathutils.Vector((0.0, -0.9, 0.4))).normalized()

    lights = [
        ("KeySun", "SUN", 3.4, (1.0, 0.96, 0.90), to_key),
        ("FillSun", "SUN", 0.95, (0.75, 0.85, 1.0), to_fill),
        ("RimSun", "SUN", 1.4, (1.0, 0.92, 0.86), to_rim),
    ]
    for lname, ltype, nrg, col, dir_vec in lights:
        ld = bpy.data.lights.new(lname, ltype)
        ld.energy, ld.color = nrg, col
        ld.angle = math.radians(8.0)
        lo = bpy.data.objects.new(lname, ld)
        lo.rotation_euler = (-dir_vec).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lo)

    return sc

def render_hero_view(out_path, coords, colors, view="iso", samples=32, res=512):
    import bpy
    sc = setup_blender_scene(w=res, h=res, view=view)
    mesh, num_faces = build_blender_mesh(coords, colors)
    obj = bpy.data.objects.new("VoxelHero", mesh)
    sc.collection.objects.link(obj)

    sc.cycles.samples = samples
    sc.render.filepath = out_path
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    return num_faces

def main():
    print("=== Generating High-Detail Sculpted Voxel Hero ===")
    t0 = time.time()
    coords, colors, tags, stats = generate_sculpted_voxel_hero(scale=1.122)
    dt = time.time() - t0

    print(f"Total voxels: {stats['total_voxels']} (target: ~20,000) generated in {dt:.3f}s")
    print(f"Character height: {stats['height_voxels']} voxels tall")
    print("Region breakdown:")
    for reg, cnt in stats["regions"].items():
        print(f"  - {reg:12s}: {cnt:5d} voxels ({cnt/stats['total_voxels']*100:.1f}%)")

    out_dir = "A:/IdleRealm/build/mockups/hero_voxel_realistic"
    os.makedirs(out_dir, exist_ok=True)

    views = [
        ("iso", "hero_iso_game.png"),
        ("front", "hero_front.png"),
        ("side", "hero_side.png"),
        ("back", "hero_back.png"),
        ("closeup_face", "hero_closeup_face.png"),
        ("closeup_torso", "hero_closeup_torso.png"),
    ]

    for vname, fname in views:
        out_file = os.path.join(out_dir, fname)
        t_v0 = time.time()
        faces = render_hero_view(out_file, coords, colors, view=vname, samples=32, res=512)
        print(f"Rendered {vname:14s} -> {fname} ({faces} surface quads) in {time.time()-t_v0:.2f}s")

if __name__ == "__main__":
    main()
