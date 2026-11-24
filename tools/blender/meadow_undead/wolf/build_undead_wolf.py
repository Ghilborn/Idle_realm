"""Undead Wolf Boss — Fresh Tier 1 A 2.0 Tactile Voxel Model (3x Normal Wolf Scale — Pass 2 Polish).

Guided by `A:/IdleRealm/reference_art/enemies/meadow_cemetery_undead_reference.jpg`
(bottom-right Undead Wolf). Sculpted fresh with hulking predatory direwolf proportions,
exposed curved ribcage over a dark recessed necrotic cavity, gnarled erupting dorsal
vertebrae spikes, thick articulated bone limbs with tattered dark-purple rotting hide
cuffs & 4-toe skeletal paws, ragged dark charcoal-purple fur mantle, skull-pelt-framed
exposed wolf skull & hinged snarling jaw with wicked ivory fangs, and rich electric
violet-purple Cycles Emission eyes and inner maw/throat.

Scale Contract (3x Normal Meadow Timber Wolf `0.45W x 1.525L x 1.038H u`):
  - VOX_SIZE = 0.024 world units / voxel (~41.67 voxels per world unit)
  - Target height: ~123–127v (~2.95–3.05H u; shoulder ~2.35u, dorsal bone-hackles ~2.98u)
  - Target length: ~178–184v (~4.27–4.42L u; nose-to-tail)
  - Target width:  ~54–58v  (~1.30–1.39W u)

Canonical Coordinate Contract (1 unit = 1 voxel):
  - -Y: front (snarling skull / snout / fangs)
  - +Y: back (pelvis / skeletal-tufted tail)
  - +X: animal's anatomical left (viewer's right in front view)
  - -X: animal's anatomical right
  - +Z: up (Z = 0 grounded skeletal paws)
"""

from __future__ import annotations

import os
import sys
import numpy as np

# Ensure tools/blender is importable
_BLENDER_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from meadow_neon_v2.animals.voxel_sculpt import (
    VoxelCanvas,
    MAT_FUR,
    MAT_BRISTLE,
    MAT_HORN,
    MAT_NOSE,
    MAT_GLOW_EYE,
    hex_to_lin,
    smin,
    smax,
    sd_sphere,
    sd_ellipsoid,
    sd_rotated_ellipsoid,
    sd_tapered_capsule,
    sd_elliptic_capsule,
    sd_rounded_box,
    fbm_fur_noise,
    value_noise_3d,
    palette_lookup,
    add_curved_spike,
    add_voxel_polyline,
    add_stepped_fur_shell,
    bake_animal_tactile_shading,
)

# 3x Boss tactile voxel resolution: 0.024u/voxel -> ~125v tall (~3.00u), ~181v long (~4.34u)
BOSS_VOX_SIZE = 0.024

# Semantic material aliases (all non-emissive use Principled BSDF; eyes & maw use Cycles Emission)
MAT_BONE = MAT_HORN       # Weathered skull, ribs, vertebrae, limb bones, fangs (Principled BSDF)
MAT_HIDE = MAT_FUR        # Matte ragged decaying fur & rotting hide (Principled BSDF)
MAT_HACKLE = MAT_BRISTLE  # Stepped shaggy dorsal hackles & fur tufts (Principled BSDF)
MAT_CAVITY = MAT_FUR      # Dark recessed necrotic chest cavity & orbital shadow (Principled BSDF)
MAT_GLOW = MAT_GLOW_EYE   # Luminous electric violet-purple eyes & inner maw (Cycles Emission)

# Part IDs for targeted shading / protection & exact region-isolated armature skinning
PART_CAVITY = 1
PART_BONE = 2
PART_FANG = 3
PART_FUR = 4
PART_HACKLE = 5
PART_PAW_CLAW = 6
PART_SKULL_FUR = 7
PART_GLOW = 8
PART_TAIL = 9
PART_NOSE = 10
PART_LEG_FL = 11
PART_LEG_FR = 12
PART_LEG_BL = 13
PART_LEG_BR = 14
PART_HEAD_BONE = 15
PART_TAIL_BONE = 16


def _add_bone_segment(
    c: VoxelCanvas,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    r0: float,
    r1: float,
    col_bone: np.ndarray,
    bulge0: float = 1.2,
    bulge1: float = 1.2,
    x_scale: float = 1.0,
    part: int = PART_BONE,
    overwrite: bool = True,
) -> None:
    """Sculpt a thick anatomical bone shaft with flared knobby epiphyses/condyles at both ends."""
    ax, ay, az = p0
    bx, by, bz = p1
    rmax = max(r0 + bulge0, r1 + bulge1) + 2.5
    lo_x, hi_x = min(ax, bx) - rmax, max(ax, bx) + rmax
    lo_y, hi_y = min(ay, by) - rmax, max(ay, by) + rmax
    lo_z, hi_z = min(az, bz) - rmax, max(az, bz) + rmax

    sl, x, y, z = c.bbox_slice(lo_x, hi_x, lo_y, hi_y, lo_z, hi_z, pad=1.0)
    if sl is None:
        return

    mx, my, mz = (ax + bx) * 0.5, (ay + by) * 0.5, (az + bz) * 0.5
    r_mid = min(r0, r1) * 0.84
    if abs(x_scale - 1.0) > 1e-3:
        s1 = sd_elliptic_capsule(x, y, z, ax, ay, az, mx, my, mz, r0 * x_scale, r0, r_mid * x_scale, r_mid)
        s2 = sd_elliptic_capsule(x, y, z, mx, my, mz, bx, by, bz, r_mid * x_scale, r_mid, r1 * x_scale, r1)
    else:
        s1 = sd_tapered_capsule(x, y, z, ax, ay, az, mx, my, mz, r0, r_mid)
        s2 = sd_tapered_capsule(x, y, z, mx, my, mz, bx, by, bz, r_mid, r1)
    d = smin(s1, s2, k=1.2)

    if bulge0 > 0.0:
        k0 = sd_ellipsoid(x, y, z, ax, ay, az, (r0 + bulge0) * x_scale, r0 + bulge0 * 0.9, r0 + bulge0 * 0.85)
        d = smin(d, k0, k=1.1)
    if bulge1 > 0.0:
        k1 = sd_ellipsoid(x, y, z, bx, by, bz, (r1 + bulge1) * x_scale, r1 + bulge1 * 0.9, r1 + bulge1 * 0.85)
        d = smin(d, k1, k=1.1)

    c.fill_mask(sl, d <= np.float32(0.0), color=col_bone, mat=MAT_BONE, part=part, overwrite=overwrite)


def _add_skeletal_paw(
    c: VoxelCanvas,
    cx: float,
    cy: float,
    col_bone: np.ndarray,
    col_claw: np.ndarray,
    col_dark_joint: np.ndarray,
    is_front: bool = True,
    leg_part: int = PART_BONE,
) -> None:
    """Build a heavy grounded 4-toe skeletal canine paw (knuckles, phalanges, hooked claws) at Z=0."""
    w = 8.0 if is_front else 7.2
    l = 11.0 if is_front else 10.0
    sl, x, y, z = c.bbox_slice(cx - w - 3.5, cx + w + 3.5, cy - l - 4.0, cy + 7.5, 0.0, 13.0)
    if sl is None:
        return

    # Dark tendon/carpal base pad recessed under the skeletal arch
    pad_d = sd_rounded_box(x, y, z, cx, cy + 1.0, 3.0, w * 0.65, 4.2, 2.5, r=1.0)
    c.fill_mask(sl, (pad_d <= 0.0) & (z >= 0.0), color=col_dark_joint, mat=MAT_HIDE, part=leg_part)

    # Central bony tarsal/carpal bridge
    bridge = sd_ellipsoid(x, y, z, cx, cy + 1.2, 5.6, w * 0.72, 4.6, 3.3)
    c.fill_mask(sl, (bridge <= 0.0) & (z >= 0.0), color=col_bone, mat=MAT_BONE, part=leg_part)

    # 4 distinct splayed skeletal toe phalanges
    toe_specs = [
        (-w * 0.72, -l * 0.62, 1.95),
        (-w * 0.25, -l * 0.86, 2.15),
        ( w * 0.25, -l * 0.86, 2.15),
        ( w * 0.72, -l * 0.62, 1.95),
    ]
    for dx, dy_tip, tr in toe_specs:
        tx0 = cx + dx * 0.65
        ty0 = cy + 0.8
        tx1 = cx + dx * 0.92
        ty1 = cy + dy_tip * 0.55
        tx2 = cx + dx
        ty2 = cy + dy_tip

        ph1 = sd_tapered_capsule(x, y, z, tx0, ty0, 5.3, tx1, ty1, 3.3, tr * 0.98, tr * 0.90)
        ph2 = sd_tapered_capsule(x, y, z, tx1, ty1, 3.3, tx2, ty2, 2.2, tr * 0.90, tr * 0.80)
        kn1 = sd_sphere(x, y, z, tx1, ty1, 3.7, tr * 1.06)
        kn2 = sd_sphere(x, y, z, tx2, ty2, 2.3, tr * 0.88)
        toe_d = smin(np.minimum(ph1, ph2), np.minimum(kn1, kn2), k=0.6)
        c.fill_mask(sl, (toe_d <= 0.0) & (z >= 0.0), color=col_bone, mat=MAT_BONE, part=leg_part)

        # Sharp hooked dark claw gripping Z=0
        claw = sd_tapered_capsule(
            x, y, z,
            tx2, ty2 - 0.6, 2.4,
            tx2 + dx * 0.06, ty2 - 3.4, 0.7,
            1.2, 0.44,
        )
        c.fill_mask(sl, (claw <= 0.0) & (z >= 0.0), color=col_claw, mat=MAT_BONE, part=PART_PAW_CLAW)


def _add_curved_rib(
    c: VoxelCanvas,
    sx: float,
    y_spine: float,
    z_spine: float,
    x_peak: float,
    y_mid: float,
    z_mid: float,
    x_tip: float,
    y_tip: float,
    z_tip: float,
    r_base: float,
    r_mid: float,
    r_tip: float,
    col_bone: np.ndarray,
) -> None:
    """Sculpt one bold curved 3D rib arching out from spine around the recessed chest cavity."""
    p0 = (sx * 4.0, y_spine, z_spine)
    p1 = (sx * (x_peak * 0.64), y_spine * 0.65 + y_mid * 0.35, z_spine * 0.65 + z_mid * 0.35 + 2.5)
    p2 = (sx * x_peak, y_mid, z_mid)
    p3 = (sx * (x_peak * 0.78 + x_tip * 0.22), y_mid * 0.45 + y_tip * 0.55, z_mid * 0.42 + z_tip * 0.58 - 1.5)
    p4 = (sx * x_tip, y_tip, z_tip)
    add_voxel_polyline(
        c,
        [p0, p1, p2, p3, p4],
        [r_base, r_mid * 1.06, r_mid, r_mid * 0.92, r_tip],
        color=col_bone,
        mat=MAT_BONE,
        part=PART_BONE,
        overwrite=True,
    )


def build_undead_wolf() -> VoxelCanvas:
    """Build the 3x-scale Meadow Crypt Boss — Undead Wolf VoxelCanvas (Pass 2 Polish)."""
    # Bounding volume: X:[-36, 36], Y:[-92, 102], Z:[0, 134]
    c = VoxelCanvas.from_bounds(-36.0, 36.0, -92.0, 102.0, 0.0, 134.0)

    col_bone = hex_to_lin("#d6cab2")
    col_fang = hex_to_lin("#f2ece0")
    col_claw = hex_to_lin("#332b32")
    col_fur = hex_to_lin("#2a2338")
    col_fur_dark = hex_to_lin("#191424")
    col_cavity = hex_to_lin("#120d1c")
    col_nose = hex_to_lin("#121017")

    # Deep, richly saturated electric violet-purple emission (stays VIVID purple under BOTH AgX & Standard!)
    # MAT_GLOW already multiplies by emission_strength=3.0 in render_engine.py, so keep base linear RGB
    # well-saturated rather than >1.0 which washes out to white!
    col_glow_deep = hex_to_lin("#5808d4") * np.float32(0.75)
    col_glow_mid = hex_to_lin("#8522ff") * np.float32(0.92)
    col_glow_core = hex_to_lin("#bf6bff") * np.float32(1.08)

    # =========================================================================
    # 1. DEEP LOW-SLUNG RECESSED NECROTIC TORSO CORE (Deep shadows behind ribs)
    # =========================================================================
    sl_c, xc, yc, zc = c.bbox_slice(-20.0, 20.0, -52.0, 44.0, 38.0, 96.0)
    # Deep heavy predatory chest cavity (drops down to Z~45v -> powerful non-stilted silhouette!)
    thorax_in = sd_rotated_ellipsoid(xc, yc, zc, 0.0, -15.0, 66.0, 12.6, 23.0, 17.0, rot=(-10.0, 0.0, 0.0))
    abdomen_in = sd_elliptic_capsule(xc, yc, zc, 0.0, 4.0, 69.0, 0.0, 28.0, 69.0, 9.6, 10.2, 8.8, 9.4)
    neck_in = sd_elliptic_capsule(xc, yc, zc, 0.0, -26.0, 74.0, 0.0, -49.0, 76.0, 11.8, 14.0, 9.5, 11.0)
    core_d = smin(thorax_in, abdomen_in, k=4.5)
    core_d = smin(core_d, neck_in, k=4.2)
    # Clean athletic canine tuck behind ribcage
    waist_cut = sd_ellipsoid(xc, yc, zc, 0.0, 15.0, 46.0, 18.0, 16.0, 14.5)
    core_d = smax(core_d, -waist_cut, k=2.5)
    n_core = value_noise_3d(xc, yc, zc, scale=(3.5, 4.5, 3.5), seed=19) - np.float32(0.5)
    core_d = core_d + n_core * np.float32(2.4)
    c.fill_mask(sl_c, core_d <= 0.0, color=col_cavity, mat=MAT_CAVITY, part=PART_CAVITY)

    # =========================================================================
    # 2. SPINAL COLUMN, DEEP EXPOSED CURVED RIBCAGE, STERNUM, SCAPULAE & PELVIS
    # =========================================================================
    spine_pts = [
        (0.0, -47.0, 82.0),
        (0.0, -34.0, 90.0),
        (0.0, -20.0, 94.0),  # Massive hunched thoracic shoulder arch
        (0.0,  -4.0, 91.0),
        (0.0,  11.0, 86.0),
        (0.0,  24.0, 82.5),
        (0.0,  37.0, 77.5),  # Sloping powerful canine rump / sacrum
    ]
    spine_rads = [5.4, 6.0, 6.2, 5.8, 5.3, 5.2, 5.4]
    add_voxel_polyline(c, spine_pts, spine_rads, col_bone, mat=MAT_BONE, part=PART_BONE)

    for vy, vz in [
        (-38.0, 88.5), (-30.0, 92.5), (-22.0, 94.5), (-14.0, 93.8),
        ( -6.0, 91.5), (  2.0, 89.0), ( 10.0, 86.5), ( 18.0, 84.5),
        ( 26.0, 82.0), ( 34.0, 79.0),
    ]:
        sl_v, xv, yv, zv = c.bbox_slice(-9.5, 9.5, vy - 5.0, vy + 5.0, vz - 6.0, vz + 8.0)
        if sl_v is not None:
            vd = sd_ellipsoid(xv, yv, zv, 0.0, vy, vz, 6.6, 2.9, 5.4)
            c.fill_mask(sl_v, vd <= 0.0, color=col_bone, mat=MAT_BONE, part=PART_BONE)

    # Sternum keel along lower front chest (joins deep curved ribs)
    add_voxel_polyline(
        c,
        [(0.0, -36.0, 52.5), (0.0, -26.0, 45.5), (0.0, -14.0, 44.0), (0.0, -2.0, 47.0)],
        [3.6, 3.3, 2.9, 2.3],
        col_bone, mat=MAT_BONE, part=PART_BONE,
    )

    # 6 pairs of BOLD DEEP CURVED RIBS wrapping around the dark recessed chest cavity!
    rib_specs = [
        (-30.0, 91.0, 18.5, -32.5, 67.5,  5.8, -35.0, 51.5, 2.55),
        (-22.5, 93.0, 20.8, -24.5, 66.0,  5.4, -26.0, 46.2, 2.65),
        (-15.0, 92.5, 21.4, -16.5, 65.0,  5.5, -18.0, 44.8, 2.65),
        ( -7.5, 90.5, 20.6,  -8.5, 65.0,  6.5,  -9.5, 46.5, 2.55),
        (  0.0, 88.5, 19.0,  -0.5, 66.0,  8.2,  -1.0, 50.5, 2.40),  # floating rib
        (  7.5, 86.5, 16.8,   7.5, 68.0, 10.2,   7.0, 56.5, 2.20),  # short jagged rear rib
    ]
    for sx in (-1.0, 1.0):
        for (ys, zs, xp, ym, zm, xt, yt, zt, rm) in rib_specs:
            _add_curved_rib(c, sx, ys, zs, xp, ym, zm, xt, yt, zt, rm * 1.05, rm, rm * 0.78, col_bone)

    # Exposed Pale-Bone Scapulae & Iconic Circular Hip-Socket Pelvis Ring
    for sx in (-1.0, 1.0):
        add_voxel_polyline(
            c,
            [
                (sx * 13.5, -19.0, 89.0),
                (sx * 18.2, -23.5, 78.5),
                (sx * 19.2, -27.5, 67.5),
            ],
            [3.6, 4.4, 5.2],
            col_bone, mat=MAT_BONE, part=PART_BONE,
        )
        sl_p, xp, yp, zp = c.bbox_slice(
            min(sx * 6.0, sx * 25.0), max(sx * 6.0, sx * 25.0),
            18.0, 47.0, 57.0, 87.0,
        )
        if sl_p is not None:
            ilium = sd_rotated_ellipsoid(xp, yp, zp, sx * 14.5, 31.5, 76.0, 4.8, 12.0, 6.5, rot=(-18.0, sx * 15.0, 0.0))
            ischium = sd_tapered_capsule(xp, yp, zp, sx * 15.5, 33.0, 69.5, sx * 13.0, 44.0, 70.0, 4.5, 3.2)
            hip_ring = sd_ellipsoid(xp, yp, zp, sx * 18.0, 33.5, 69.0, 3.8, 7.0, 6.8)
            hip_hole = sd_ellipsoid(xp, yp, zp, sx * 18.8, 33.5, 69.0, 2.4, 3.5, 3.3)
            pelv = smin(ilium, ischium, k=1.8)
            pelv = smin(pelv, smax(hip_ring, -hip_hole, k=0.5), k=1.2)
            c.fill_mask(sl_p, pelv <= 0.0, color=col_bone, mat=MAT_BONE, part=PART_BONE)
            c.fill_mask(sl_p, (hip_hole <= 0.2) & (np.abs(xp - sx * 17.5) < 2.4), color=col_cavity, mat=MAT_CAVITY, part=PART_CAVITY)

    # =========================================================================
    # 3. BEEFY ARTICULATED SKELETAL LIMBS & HEAVY 4-TOE CLAWED SKELETAL PAWS
    # =========================================================================
    # Wider, stockier, lower-slung predatory boss stance!
    front_legs = [
        ( 1.0, -27.5, -40.5, PART_LEG_FL),  # anatomical left (+X) stepped forward
        (-1.0, -24.5, -30.0, PART_LEG_FR),  # anatomical right (-X) planted back
    ]
    for sx, y_sh, y_paw, leg_part in front_legs:
        p_sh = (sx * 18.2, y_sh, 67.5)
        p_el = (sx * 19.2, y_sh + 11.5, 45.5)   # Strong backward-bent muscular/bony elbow
        p_wr = (sx * 17.2, y_paw + 6.5, 19.5)   # Chunky bony wrist/carpus
        p_an = (sx * 17.0, y_paw + 1.8,  7.0)   # Metacarpal into heavy skeletal paw

        # Thick sturdy humerus + forearm + metacarpals (NOT spindly!)
        _add_bone_segment(c, p_sh, p_el, 5.0, 4.6, col_bone, bulge0=1.5, bulge1=1.7, x_scale=0.94, part=leg_part)
        # Protruding olecranon elbow bone spur
        add_curved_spike(
            c,
            p_el,
            (sx * 20.0, y_sh + 16.0, 47.5),
            (sx * 19.4, y_sh + 20.0, 50.0),
            r0=2.8, r1=2.0, r2=0.75,
            color=col_bone, mat=MAT_BONE, part=leg_part,
        )
        _add_bone_segment(c, p_el, p_wr, 4.3, 3.8, col_bone, bulge0=1.3, bulge1=1.6, x_scale=0.92, part=leg_part)
        # Rear ulna ridge
        add_voxel_polyline(
            c,
            [(sx * 19.4, y_sh + 13.5, 44.0), (sx * 18.0, y_paw + 8.8, 20.5)],
            [1.9, 1.5],
            col_bone, mat=MAT_BONE, part=leg_part,
        )
        _add_bone_segment(c, p_wr, p_an, 3.6, 3.9, col_bone, bulge0=1.3, bulge1=0.9, x_scale=0.96, part=leg_part)
        # Outer wrist bone spur
        add_curved_spike(
            c,
            (sx * 17.5, y_paw + 7.5, 19.5),
            (sx * 19.2, y_paw + 10.5, 18.5),
            (sx * 19.0, y_paw + 12.8, 16.5),
            r0=1.9, r1=1.3, r2=0.55,
            color=col_bone, mat=MAT_BONE, part=leg_part,
        )
        _add_skeletal_paw(c, sx * 17.0, y_paw, col_bone, col_claw, col_fur_dark, is_front=True, leg_part=leg_part)

    hind_legs = [
        ( 1.0, 33.5, 36.5, PART_LEG_BL),
        (-1.0, 35.5, 44.5, PART_LEG_BR),
    ]
    for sx, y_hip, y_paw, leg_part in hind_legs:
        p_hip = (sx * 17.8, y_hip, 67.5)
        p_kn  = (sx * 19.0, y_hip - 11.0, 46.0)  # Forward-angled bulky stifle/knee
        p_hk  = (sx * 17.0, y_paw + 13.5, 28.5)  # Sharp backward hock joint
        p_an  = (sx * 16.4, y_paw + 2.0,   7.0)  # Metatarsus into paw

        _add_bone_segment(c, p_hip, p_kn, 5.2, 4.6, col_bone, bulge0=1.5, bulge1=1.7, x_scale=0.94, part=leg_part)
        _add_bone_segment(c, p_kn, p_hk, 4.3, 3.7, col_bone, bulge0=1.4, bulge1=1.5, x_scale=0.92, part=leg_part)
        # Prominent backward-pointing calcaneus / hock bone spur
        add_curved_spike(
            c,
            p_hk,
            (sx * 17.6, y_paw + 17.8, 31.0),
            (sx * 17.2, y_paw + 21.5, 33.5),
            r0=2.9, r1=2.1, r2=0.8,
            color=col_bone, mat=MAT_BONE, part=leg_part,
        )
        _add_bone_segment(c, p_hk, p_an, 3.5, 3.8, col_bone, bulge0=1.2, bulge1=0.9, x_scale=0.96, part=leg_part)
        _add_skeletal_paw(c, sx * 16.4, y_paw, col_bone, col_claw, col_fur_dark, is_front=False, leg_part=leg_part)

    # =========================================================================
    # 4. MASSIVE HUNCHED DARK CHARCOAL-PURPLE FUR MANTLE, HACKLES & HIDE WRAPS
    # =========================================================================
    def undead_mantle_sdf(x, y, z):
        # Massive hunched upper shoulder / neck mantle
        hump = sd_rotated_ellipsoid(x, y, z, 0.0, -23.0, 92.5, 19.0, 23.0, 16.5, rot=(-16.0, 0.0, 0.0))
        # Wide heavy shaggy neck ruff framing the larger skull
        ruff = sd_rotated_ellipsoid(x, y, z, 0.0, -43.5, 86.0, 20.5, 17.0, 17.0, rot=(14.0, 0.0, 0.0))
        # Ragged dorsal back-saddle (stops above ribs so pale ribcage shines through!)
        saddle = sd_elliptic_capsule(x, y, z, 0.0, -8.0, 88.5, 0.0, 34.0, 80.5, 14.5, 10.5, 14.0, 10.0)
        # Heavy tattered haunch / rump pelt draping down outer back thighs (matches Back view!)
        rump = sd_rotated_ellipsoid(x, y, z, 0.0, 34.5, 76.5, 18.2, 15.5, 12.5, rot=(15.0, 0.0, 0.0))

        d = smin(hump, ruff, k=5.0)
        d = smin(d, saddle, k=4.5)
        d = smin(d, rump, k=4.5)

        # Carve side ribcage windows so exposed curved ribs stand out in stark 3D relief!
        rib_win_l = sd_rotated_ellipsoid(x, y, z,  18.5, -10.0, 62.0, 11.2, 23.5, 18.0, rot=(0.0, 0.0, 0.0))
        rib_win_r = sd_rotated_ellipsoid(x, y, z, -18.5, -10.0, 62.0, 11.2, 23.5, 18.0, rot=(0.0, 0.0, 0.0))
        d = smax(d, -np.minimum(rib_win_l, rib_win_r), k=2.5)

        # Carve side hip-ring windows so exposed pelvis ring peeks through tattered haunch!
        hip_win_l = sd_ellipsoid(x, y, z,  19.0, 33.5, 68.5, 7.5, 8.5, 7.5)
        hip_win_r = sd_ellipsoid(x, y, z, -19.0, 33.5, 68.5, 7.5, 8.5, 7.5)
        d = smax(d, -np.minimum(hip_win_l, hip_win_r), k=2.0)
        return d

    add_stepped_fur_shell(
        c, undead_mantle_sdf,
        bounds=(-29.0, 29.0, -60.0, 50.0, 56.0, 116.0),
        color=col_fur, mat=MAT_HIDE, part=PART_FUR,
        tuft_amp=2.8, tuft_scale=(3.4, 5.8, 3.4),
        ridge_amp=1.3, ridge_freq=0.32, seed=211,
        overwrite=False,
    )

    # 4b. Dense Chunky Swept-Back Dark Charcoal-Purple Hackle Plates
    hackle_rows = [
        (-47.0, 95.0,  11.0, 15.0, 5.2, 3.5, [-8.0, 8.0, -14.5, 14.5]),
        (-38.0, 99.5, 14.5, 18.5, 5.8, 4.0, [-5.0, 5.0, -12.0, 12.0, -18.0, 18.0]),
        (-28.0, 102.0, 17.0, 20.0, 6.0, 4.2, [-7.0, 7.0, -14.5, 14.5, -19.5, 19.5]),
        (-18.0, 100.5, 16.5, 18.0, 5.6, 3.9, [-5.5, 5.5, -13.0, 13.0, -18.5, 18.5]),
        ( -8.0,  97.0, 15.0, 14.5, 5.2, 3.5, [-6.5, 6.5, -13.5, 13.5]),
        (  2.0,  92.5, 13.5, 11.0, 4.8, 3.2, [-5.5, 5.5, -12.0, 12.0]),
        ( 12.0,  89.0, 12.5,  8.5, 4.4, 2.9, [-6.0, 6.0, -12.0, 12.0]),
        ( 22.0,  86.0, 11.5,  7.0, 4.2, 2.7, [-5.5, 5.5, -11.5, 11.5]),
        ( 32.0,  83.0, 11.0,  5.5, 4.0, 2.5, [-6.0, 6.0, -11.5, 11.5]),
    ]
    for ri, (yr, zr, dyt, dzt, r0, r1, xs) in enumerate(hackle_rows):
        for xi, x_off in enumerate(xs):
            side_drop = abs(x_off) * 0.48
            out_flare = np.sign(x_off) * (3.2 + 0.16 * abs(x_off))
            jy = ((ri * 7 + xi * 11) % 5 - 2) * 0.8
            p0 = (x_off, yr + jy, zr - side_drop)
            p1 = (x_off + out_flare * 0.55, yr + dyt * 0.55 + jy, zr - side_drop + dzt * 0.65)
            p2 = (x_off + out_flare, yr + dyt + jy, zr - side_drop + dzt)
            add_curved_spike(
                c, p0, p1, p2,
                r0=r0, r1=r1, r2=1.0,
                color=col_fur, mat=MAT_HACKLE, part=PART_HACKLE,
                rx_ratio=0.84, tip_sharp=1.18,
            )

    # 4c. GNARLED JAGGED DORSAL VERTEBRAE & BROKEN BONE HACKLE SPIKES (Peaks ~Z=124v = 2.98u!)
    # Varied lengths & angles for feral gnarled undead silhouette (NOT a uniform comb!)
    dorsal_bone_spikes = [
        # (y_root, z_root, dy_tip, dz_tip, r0, r1)
        (-44.0, 94.0,   9.0, 17.5, 2.8, 1.9),
        (-35.0, 98.5,  13.0, 24.5, 3.2, 2.1),  # High neck bone spire
        (-25.0, 100.5, 15.0, 24.0, 3.3, 2.2),  # Peak shoulder crest (~Z=124.5v = 2.99u!)
        (-16.0, 99.5,  12.0, 19.5, 2.9, 1.9),
        ( -6.0, 95.5,  14.0, 19.5, 3.0, 2.0),  # Secondary jagged mid-back spire
        (  3.0, 92.0,  11.0, 14.0, 2.6, 1.7),
        ( 12.0, 89.0,  12.5, 15.0, 2.6, 1.7),
        ( 21.0, 86.0,  10.5, 11.5, 2.4, 1.6),
        ( 30.0, 83.0,  10.0, 10.5, 2.3, 1.5),
    ]
    for yr, zr, dyt, dzt, r0, r1 in dorsal_bone_spikes:
        add_curved_spike(
            c,
            (0.0, yr, zr),
            (0.0, yr + dyt * 0.52, zr + dzt * 0.68),
            (0.0, yr + dyt, zr + dzt),
            r0=r0, r1=r1, r2=0.65,
            color=col_bone, mat=MAT_BONE, part=PART_BONE,
            rx_ratio=0.72, tip_sharp=1.28,
            overwrite=True,
        )

    # Twin lateral jagged bone-rib/shoulder crests bursting through the dark mantle
    for sx in (-1.0, 1.0):
        for yr, zr, xr, dyt, dzt in [
            (-35.0, 94.0, 10.5, 11.0, 14.5),
            (-23.0, 95.5, 12.8, 12.5, 15.5),
            (-11.0, 92.5, 12.0, 11.5, 12.5),
            (  1.0, 88.5, 10.5, 10.0,  9.5),
            ( 23.0, 82.0, 10.8,  9.5,  7.5),
        ]:
            add_curved_spike(
                c,
                (sx * xr, yr, zr),
                (sx * (xr + 2.6), yr + dyt * 0.55, zr + dzt * 0.65),
                (sx * (xr + 4.4), yr + dyt, zr + dzt),
                r0=2.3, r1=1.6, r2=0.58,
                color=col_bone, mat=MAT_BONE, part=PART_BONE,
                rx_ratio=0.75, tip_sharp=1.22,
                overwrite=True,
            )

    # 4d. Heavy Tattered Hanging Chest / Throat Mane & Shredded Belly Pelt
    for x_off, yr, zr, dz in [
        (  0.0, -47.5, 65.0, -23.0),
        ( -7.5, -45.0, 66.5, -22.0),
        (  7.5, -45.0, 66.5, -22.0),
        (-13.5, -39.5, 68.0, -20.0),
        ( 13.5, -39.5, 68.0, -20.0),
        ( -9.5, -32.0, 54.0, -15.5),
        (  9.5, -32.0, 54.0, -15.5),
        (  0.0, -22.0, 48.0, -13.0),  # Shredded hanging belly-hide beneath ribs
        ( -6.0, -10.0, 48.0, -12.0),
        (  6.0, -10.0, 48.0, -12.0),
    ]:
        add_curved_spike(
            c,
            (x_off, yr, zr),
            (x_off * 1.08, yr - 2.5, zr + dz * 0.55),
            (x_off * 1.12, yr + 3.0, zr + dz),
            r0=4.6, r1=3.2, r2=0.9,
            color=col_fur, mat=MAT_HACKLE, part=PART_HACKLE,
            rx_ratio=0.86,
        )

    # 4e. Rich Tattered Dark-Purple Hide Cuffs, Elbow Tufts & Thigh Pelt Shreds on Limbs!
    for sx, y_sh, y_paw, leg_part in front_legs:
        # Heavy ragged shoulder & upper-arm hide/fur drapers framing the exposed humerus/elbow
        for dy_o, dz_o, len_z in ((-3.0, 2.0, -19.0), (3.5, -2.0, -18.0), (8.5, -8.0, -15.0)):
            add_curved_spike(
                c,
                (sx * 19.5, y_sh + dy_o, 73.0 + dz_o),
                (sx * 23.0, y_sh + dy_o + 5.5, 73.0 + dz_o + len_z * 0.55),
                (sx * 21.8, y_sh + dy_o + 9.5, 73.0 + dz_o + len_z),
                r0=4.0, r1=2.9, r2=0.9,
                color=col_fur, mat=MAT_HACKLE, part=leg_part,
            )
        # Torn rotting elbow strap & hanging forearm tendon tuft
        add_curved_spike(
            c,
            (sx * 19.0, y_sh + 11.0, 45.0),
            (sx * 20.5, y_sh + 14.5, 38.0),
            (sx * 19.2, y_sh + 16.5, 31.0),
            r0=2.8, r1=2.0, r2=0.7,
            color=col_fur_dark, mat=MAT_HACKLE, part=leg_part,
        )
        # Torn rotting wrist cuff with jagged hanging strips (iconic detail in ref!)
        sl_w, xw, yw, zw = c.bbox_slice(
            sx * 17.2 - 7.5, sx * 17.2 + 7.5,
            y_paw + 0.5, y_paw + 13.5, 16.0, 29.0,
        )
        if sl_w is not None:
            cuff = sd_tapered_capsule(
                xw, yw, zw,
                sx * 17.5, y_paw + 7.5, 26.5,
                sx * 17.2, y_paw + 6.4, 18.5,
                4.8, 4.6,
            )
            nw = value_noise_3d(xw, yw, zw, scale=(2.5, 2.5, 2.5), seed=71) - np.float32(0.5)
            c.fill_mask(sl_w, (cuff + nw * np.float32(2.0)) <= 0.0, color=col_fur, mat=MAT_HIDE, part=leg_part)

    for sx, y_hip, y_paw, leg_part in hind_legs:
        # Heavy ragged dark-purple thigh/haunch hide draping down outer femur & back of thigh
        for dy_o, dz_o in ((2.0, 2.0), (7.5, -3.5), (11.5, -10.0)):
            add_curved_spike(
                c,
                (sx * 18.5, y_hip + dy_o, 68.0 + dz_o),
                (sx * 21.8, y_hip + dy_o + 6.0, 60.0 + dz_o),
                (sx * 20.0, y_hip + dy_o + 9.5, 50.0 + dz_o),
                r0=4.2, r1=3.0, r2=0.95,
                color=col_fur, mat=MAT_HACKLE, part=leg_part,
            )
        # Torn rotting cuff above ankle / hock
        sl_a, xa, ya, za = c.bbox_slice(
            sx * 16.6 - 7.0, sx * 16.6 + 7.0,
            y_paw + 0.5, y_paw + 14.5, 14.0, 27.0,
        )
        if sl_a is not None:
            cuff = sd_tapered_capsule(
                xa, ya, za,
                sx * 16.8, y_paw + 9.5, 24.5,
                sx * 16.5, y_paw + 5.5, 16.5,
                4.4, 4.2,
            )
            na = value_noise_3d(xa, ya, za, scale=(2.5, 2.5, 2.5), seed=83) - np.float32(0.5)
            c.fill_mask(sl_a, (cuff + na * np.float32(1.9)) <= 0.0, color=col_fur, mat=MAT_HIDE, part=leg_part)

    # =========================================================================
    # 5. BIGGER FIERCER SKULL-PELT-FRAMED WOLF HEAD, FANGS & RICH VIOLET GLOW
    # =========================================================================
    sl_h, xh, yh, zh = c.bbox_slice(-32.0, 32.0, -90.0, -36.0, 44.0, 122.0)

    # 5a. Broader, Larger Weathered-Bone Wolf Skull (carried lower & aggressively forward!)
    cranium = sd_rotated_ellipsoid(xh, yh, zh, 0.0, -56.5, 83.5, 14.2, 15.2, 12.0, rot=(10.0, 0.0, 0.0))
    # Prominent exposed pale sagittal forehead/crown bone ridge
    crest = sd_elliptic_capsule(xh, yh, zh, 0.0, -49.5, 95.0, 0.0, -68.5, 90.0, 2.8, 3.8, 2.4, 3.0)
    # Heavy angular scowling brow ridges overhanging deep eye sockets
    brow_l = sd_rotated_ellipsoid(xh, yh, zh,  8.0, -66.5, 88.2, 5.8, 6.5, 3.3, rot=(-12.0, -18.0, -16.0))
    brow_r = sd_rotated_ellipsoid(xh, yh, zh, -8.0, -66.5, 88.2, 5.8, 6.5, 3.3, rot=(-12.0,  18.0,  16.0))
    # Flared zygomatic cheekbones
    cheek_l = sd_rotated_ellipsoid(xh, yh, zh,  13.2, -62.0, 77.8, 3.8, 7.8, 3.6, rot=(6.0, 0.0, 14.0))
    cheek_r = sd_rotated_ellipsoid(xh, yh, zh, -13.2, -62.0, 77.8, 3.8, 7.8, 3.6, rot=(6.0, 0.0, -14.0))
    # Fierce long tapered wolf maxilla / upper snout
    snout = sd_elliptic_capsule(xh, yh, zh, 0.0, -64.5, 79.0, 0.0, -84.5, 75.5, 9.2, 7.2, 5.2, 4.6)
    lip_l = sd_elliptic_capsule(xh, yh, zh,  6.8, -68.5, 74.6,  4.6, -82.5, 72.8, 2.7, 2.4, 2.2, 2.0)
    lip_r = sd_elliptic_capsule(xh, yh, zh, -6.8, -68.5, 74.6, -4.6, -82.5, 72.8, 2.7, 2.4, 2.2, 2.0)

    skull_d = smin(cranium, crest, k=1.8)
    skull_d = smin(skull_d, smin(brow_l, brow_r, k=1.2), k=2.2)
    skull_d = smin(skull_d, smin(cheek_l, cheek_r, k=1.0), k=2.0)
    skull_d = smin(skull_d, snout, k=2.6)
    skull_d = smin(skull_d, smin(lip_l, lip_r, k=0.8), k=1.4)

    # Carve deep dark hollow orbital sockets!
    sock_l = sd_ellipsoid(xh, yh, zh,  8.6, -67.8, 82.8, 4.6, 5.0, 4.2)
    sock_r = sd_ellipsoid(xh, yh, zh, -8.6, -67.8, 82.8, 4.6, 5.0, 4.2)
    skull_d = smax(skull_d, -np.minimum(sock_l, sock_r), k=0.7)

    # Carve wide gaping snarling mouth cavity
    mouth_cut = sd_rotated_ellipsoid(xh, yh, zh, 0.0, -72.0, 68.0, 6.8, 13.0, 5.6, rot=(-16.0, 0.0, 0.0))
    skull_d = smax(skull_d, -mouth_cut, k=0.5)

    c.fill_mask(sl_h, skull_d <= 0.0, color=col_bone, mat=MAT_BONE, part=PART_HEAD_BONE)

    # Crisp dark charcoal wolf nose pad at the snout tip (matches ref Front & 3/4!)
    nose_d = sd_rounded_box(xh, yh, zh, 0.0, -85.2, 76.2, 3.6, 2.2, 2.6, r=0.8)
    c.fill_mask(sl_h, nose_d <= 0.0, color=col_nose, mat=MAT_NOSE, part=PART_NOSE)

    # Deep black-charcoal orbital socket ring & back-wall so glowing violet eyes pop fiercely!
    for sx in (-1.0, 1.0):
        sock_rim = sd_ellipsoid(xh, yh, zh, sx * 8.4, -67.0, 82.8, 4.2, 4.2, 3.7)
        c.fill_mask(sl_h, (sock_rim <= 0.0) & (skull_d <= 1.2), color=col_nose, mat=MAT_CAVITY, part=PART_CAVITY)
        sock_back = sd_ellipsoid(xh, yh, zh, sx * 8.0, -66.0, 82.6, 3.6, 3.4, 3.3)
        c.fill_mask(sl_h, sock_back <= 0.0, color=col_nose, mat=MAT_CAVITY, part=PART_CAVITY)

    # 5b. Hinged Wide-Open Snarling Pale-Bone Lower Jaw (Mandible)
    jaw_l = sd_tapered_capsule(xh, yh, zh,  8.6, -58.5, 73.0,  4.0, -80.0, 57.5, 3.2, 2.4)
    jaw_r = sd_tapered_capsule(xh, yh, zh, -8.6, -58.5, 73.0, -4.0, -80.0, 57.5, 3.2, 2.4)
    chin  = sd_ellipsoid(xh, yh, zh, 0.0, -80.2, 57.8, 4.8, 3.8, 2.6)
    jaw_d = smin(np.minimum(jaw_l, jaw_r), chin, k=1.4)
    # Solid lower jaw floor so zero glowing maw leaks below the chin!
    jaw_floor = sd_elliptic_capsule(xh, yh, zh, 0.0, -62.0, 68.5, 0.0, -78.5, 58.0, 6.2, 2.2, 3.8, 1.9)
    jaw_d = smin(jaw_d, jaw_floor, k=1.0)
    c.fill_mask(sl_h, jaw_d <= 0.0, color=col_bone, mat=MAT_BONE, part=PART_HEAD_BONE)

    # 5c. RICH ELECTRIC VIOLET-PURPLE GLOWING INNER MAW & THROAT (Strictly inside jaws!)
    # Clip strictly above the jaw floor plane so zero purple leaks under the chin in side profile!
    jaw_plane_z = np.float32(59.6) + (yh - np.float32(-79.0)) * np.float32(0.55)
    inside_maw = (zh > jaw_plane_z) & (zh < np.float32(73.8)) & (yh < np.float32(-61.5)) & (yh > np.float32(-80.0))

    maw_outer = sd_rotated_ellipsoid(xh, yh, zh, 0.0, -69.5, 67.5, 5.4, 10.2, 5.0, rot=(-22.0, 0.0, 0.0))
    c.fill_mask(sl_h, (maw_outer <= 0.0) & inside_maw, color=col_glow_deep, mat=MAT_GLOW, part=PART_GLOW)
    maw_mid = sd_rotated_ellipsoid(xh, yh, zh, 0.0, -71.0, 66.8, 3.9, 8.6, 3.8, rot=(-22.0, 0.0, 0.0))
    c.fill_mask(sl_h, (maw_mid <= 0.0) & inside_maw, color=col_glow_mid, mat=MAT_GLOW, part=PART_GLOW)
    maw_core = sd_elliptic_capsule(xh, yh, zh, 0.0, -67.5, 68.2, 0.0, -76.5, 63.2, 2.2, 1.8, 1.7, 1.4)
    c.fill_mask(sl_h, (maw_core <= 0.0) & inside_maw, color=col_glow_core, mat=MAT_GLOW, part=PART_GLOW)

    # 5d. RICH ELECTRIC VIOLET-PURPLE GLOWING EYES (Vibrant purple, zero whiteout!)
    for sx in (-1.0, 1.0):
        eye_outer = sd_ellipsoid(xh, yh, zh, sx * 8.6, -68.2, 82.8, 2.8, 2.5, 2.3)
        c.fill_mask(sl_h, eye_outer <= 0.0, color=col_glow_deep, mat=MAT_GLOW, part=PART_GLOW)
        eye_mid = sd_ellipsoid(xh, yh, zh, sx * 8.9, -69.1, 82.9, 2.0, 1.9, 1.7)
        c.fill_mask(sl_h, eye_mid <= 0.0, color=col_glow_mid, mat=MAT_GLOW, part=PART_GLOW)
        eye_core = sd_sphere(xh, yh, zh, sx * 9.1, -69.8, 83.0, 1.05)
        c.fill_mask(sl_h, eye_core <= 0.0, color=col_glow_core, mat=MAT_GLOW, part=PART_GLOW)

    # 5e. WICKED CRISP IVORY FANGS & SERRATED JAW TEETH
    for sx in (-1.0, 1.0):
        # Long curved upper saber-canine
        uf = sd_tapered_capsule(xh, yh, zh, sx * 4.9, -81.0, 72.4, sx * 5.0, -82.0, 65.2, 1.55, 0.55)
        c.fill_mask(sl_h, uf <= 0.0, color=col_fang, mat=MAT_BONE, part=PART_FANG)
        # Long curved lower saber-canine
        lf = sd_tapered_capsule(xh, yh, zh, sx * 4.1, -79.2, 59.5, sx * 4.3, -80.2, 66.0, 1.45, 0.52)
        c.fill_mask(sl_h, lf <= 0.0, color=col_fang, mat=MAT_BONE, part=PART_FANG)

        # Row of jagged serrated upper & lower premolars/molars along jaw sides
        for ti, (ty, uz, lz) in enumerate([(-76.2, 72.6, 61.5), (-71.5, 73.0, 64.2), (-66.8, 73.5, 67.0)]):
            tx = sx * (5.8 + ti * 0.7)
            ut = sd_tapered_capsule(xh, yh, zh, tx, ty, uz, tx, ty - 0.3, uz - 3.6, 1.15, 0.45)
            lt = sd_tapered_capsule(xh, yh, zh, tx * 0.92, ty + 0.8, lz, tx * 0.92, ty + 0.5, lz + 3.3, 1.05, 0.44)
            c.fill_mask(sl_h, (ut <= 0.0) | (lt <= 0.0), color=col_fang, mat=MAT_BONE, part=PART_FANG)

    # Front upper & lower incisors
    for ix in (-2.2, 0.0, 2.2):
        ui = sd_tapered_capsule(xh, yh, zh, ix, -82.8, 72.2, ix, -83.2, 69.2, 0.9, 0.45)
        li = sd_tapered_capsule(xh, yh, zh, ix * 0.85, -80.6, 59.4, ix * 0.85, -81.0, 62.2, 0.85, 0.42)
        c.fill_mask(sl_h, (ui <= 0.0) | (li <= 0.0), color=col_fang, mat=MAT_BONE, part=PART_FANG)

    # 5f. RAGGED DARK CHARCOAL-PURPLE SKULL-PELT, WIDE CHEEK RUFFS & TALL POINTED EARS!
    # Matches ref_undead_wolf.png Front & 3/4: dark decaying pelt frames forehead, brows & cheeks
    # while leaving the pale-bone central forehead stripe, snout bridge, cheekbones & jaw exposed!
    for sx in (-1.0, 1.0):
        # Dark decaying forehead & temple skull-pelt flanking the pale sagittal bone crest!
        pelt_f = sd_rotated_ellipsoid(xh, yh, zh, sx * 7.8, -61.5, 91.5, 6.2, 10.5, 5.2, rot=(-8.0, sx * 16.0, sx * 10.0))
        pelt_n = value_noise_3d(xh, yh, zh, scale=(3.0, 3.5, 3.0), seed=91) - np.float32(0.5)
        # Keep center pale sagittal stripe (|X| < 3.0) and eye socket cutouts clear!
        pelt_mask = ((pelt_f + pelt_n * np.float32(2.2)) <= 0.0) & (np.abs(xh) > 2.6) & (sock_l > 0.5) & (sock_r > 0.5)
        c.fill_mask(sl_h, pelt_mask, color=col_fur, mat=MAT_HIDE, part=PART_SKULL_FUR)

        # Jagged swept crown fur tufts behind brows
        add_curved_spike(
            c,
            (sx * 5.8, -61.0, 93.0),
            (sx * 8.2, -53.0, 98.5),
            (sx * 9.5, -45.5, 102.5),
            r0=4.2, r1=3.2, r2=1.0,
            color=col_fur, mat=MAT_HACKLE, part=PART_SKULL_FUR,
        )
        # Wide flared jagged cheek/jowl ruffs (pushes overall width right to ~1.34W!)
        for dz, dy, r0 in ((5.0, 1.5, 4.4), (0.0, 0.0, 4.8), (-5.5, 1.5, 4.4), (-10.5, 3.5, 3.8)):
            add_curved_spike(
                c,
                (sx * 12.8, -56.5 + dy, 79.0 + dz),
                (sx * 21.0, -50.5 + dy, 77.0 + dz),
                (sx * 26.8, -44.0 + dy, 73.5 + dz),
                r0=r0, r1=r0 * 0.72, r2=0.95,
                color=col_fur, mat=MAT_HACKLE, part=PART_SKULL_FUR,
            )

        # Tall pointed ragged wolf ears
        add_curved_spike(
            c,
            (sx * 9.8, -53.5, 92.0),
            (sx * 13.0, -52.0, 105.0),
            (sx * 15.0, -49.5, 117.0),
            r0=5.8, r1=3.8, r2=0.95,
            color=col_fur_dark, mat=MAT_HIDE, part=PART_SKULL_FUR,
            rx_ratio=0.68, tip_sharp=1.18,
        )
        # Secondary ragged ear-base fur spike
        add_curved_spike(
            c,
            (sx * 12.8, -52.5, 94.0),
            (sx * 16.8, -50.5, 100.5),
            (sx * 19.2, -48.0, 105.5),
            r0=3.0, r1=2.0, r2=0.7,
            color=col_fur, mat=MAT_HACKLE, part=PART_SKULL_FUR,
        )

    # =========================================================================
    # 6. FULLER JAGGED SKELETAL-AND-TUFTED DARK TAIL (Length ~180v = 4.32L u)
    # =========================================================================
    tail_pts = [
        (0.0, 40.0, 76.5),
        (0.0, 51.0, 71.5),
        (0.0, 62.5, 62.5),
        (0.0, 73.5, 51.0),
        (0.0, 83.5, 41.0),
        (0.0, 92.0, 34.0),  # Bony skeletal tail tip -> total nose-to-tail ~180v = 4.32u!
    ]
    tail_rads = [4.4, 4.0, 3.4, 2.8, 2.2, 1.2]
    add_voxel_polyline(c, tail_pts, tail_rads, col_bone, mat=MAT_BONE, part=PART_TAIL_BONE)

    # Bold segmented bony vertebrae ridges riding down dorsal center of tail (matches ref Back view!)
    for ti in range(len(tail_pts) - 1):
        ax, ay, az = tail_pts[ti]
        bx, by, bz = tail_pts[ti + 1]
        for f in (0.25, 0.75):
            px = ax + (bx - ax) * f
            py = ay + (by - ay) * f
            pz = az + (bz - az) * f
            r_seg = tail_rads[ti] * (1.0 - f) + tail_rads[ti + 1] * f
            add_curved_spike(
                c,
                (px, py, pz + r_seg * 0.4),
                (px, py + 3.2, pz + r_seg * 0.9 + 2.4),
                (px, py + 6.0, pz + r_seg * 0.5 + 3.6),
                r0=r_seg * 0.78, r1=r_seg * 0.52, r2=0.6,
                color=col_bone, mat=MAT_BONE, part=PART_TAIL_BONE,
                rx_ratio=0.88,
            )

    # Fuller shaggy dark charcoal-purple fur tufts flanking sides & underside of tail
    for ti in range(len(tail_pts) - 1):
        ax, ay, az = tail_pts[ti]
        bx, by, bz = tail_pts[ti + 1]
        mx, my, mz = (ax + bx) * 0.5, (ay + by) * 0.5, (az + bz) * 0.5
        r_tuft = max(2.6, 5.4 - ti * 0.65)
        for sx in (-1.0, 1.0):
            add_curved_spike(
                c,
                (sx * (r_tuft * 0.68), my, mz - 1.2),
                (sx * (r_tuft * 1.48), my + 5.5, mz - 5.2),
                (sx * (r_tuft * 1.72), my + 10.0, mz - 9.0),
                r0=r_tuft, r1=r_tuft * 0.74, r2=0.9,
                color=col_fur, mat=MAT_HACKLE, part=PART_TAIL,
                rx_ratio=0.88,
            )
        if ti < 4:
            add_curved_spike(
                c,
                (0.0, my, mz - 2.4),
                (0.0, my + 4.8, mz - 7.2),
                (0.0, my + 9.0, mz - 12.2),
                r0=r_tuft * 0.95, r1=r_tuft * 0.70, r2=0.85,
                color=col_fur_dark, mat=MAT_HACKLE, part=PART_TAIL,
            )

    # =========================================================================
    # 7. HIGH-CONTRAST WEATHERED BONE & DECAYING CHARCOAL-PURPLE FUR MOTTLING
    # =========================================================================
    X, Y, Z = c.coords()

    n_macro = fbm_fur_noise(X, Y - np.float32(0.35) * Z, Z, scale=(6.0, 10.5, 6.0), seed=313)
    n_micro = value_noise_3d(X, Y, Z, scale=(2.6, 3.8, 2.6), seed=419)
    mottle = np.clip(n_macro * np.float32(0.68) + n_micro * np.float32(0.32), 0.0, 1.0)

    # 7a. Weathered Pale-Bone Shading (Skull, Ribs, Vertebrae, Limb Bones & Paws)
    bone_mask = c.occ & (c.mat == MAT_BONE) & (c.part != PART_FANG) & (c.part != PART_PAW_CLAW)
    bone_lift = (
        np.clip((Z - np.float32(16.0)) * np.float32(1.0 / 100.0), 0.0, 1.0) * np.float32(0.20)
        + np.where(Y < -55.0, np.float32(0.18), np.float32(0.0))
        + np.where(np.abs(X) > 14.0, np.float32(0.12), np.float32(0.0))
    )
    t_bone = np.clip(
        np.float32(0.45) + bone_lift + (mottle - np.float32(0.5)) * np.float32(0.50),
        0.0, 1.0,
    )
    bone_stops = [
        "#615448",  # deep weathered crypt-grime bone
        "#8a7a67",  # aged warm ochre-taupe bone
        "#b2a189",  # antique parchment bone
        "#d4c7b0",  # pale weathered ivory
        "#ece4d5",  # sun-bleached bone ridge highlight
    ]
    c.rgb[bone_mask] = palette_lookup(t_bone[bone_mask], bone_stops)

    # Subtle dark necrotic grime rings right around skeletal limb joints for extra articulation read!
    joint_zones = (
        bone_mask
        & (np.abs(X) > 12.0)
        & (
            ((Z > 42.0) & (Z < 49.0))     # elbows / knees
            | ((Z > 26.0) & (Z < 31.0))   # hocks
            | ((Z > 16.0) & (Z < 21.0))   # wrists
        )
        & (mottle < np.float32(0.48))
    )
    c.rgb[joint_zones] *= np.float32(0.68)

    # 7b. Crisp Wicked Ivory Fangs
    fang_mask = c.occ & (c.part == PART_FANG)
    t_fang = np.clip(np.float32(0.76) + (n_micro - np.float32(0.5)) * np.float32(0.24), 0.56, 1.0)
    c.rgb[fang_mask] = palette_lookup(t_fang[fang_mask], ["#c8bca6", "#e6dfd0", "#f8f4ea"])

    # 7c. Decaying Dark Charcoal-Purple, Iron-Grey & Dried-Hide Fur Palette
    fur_mask = c.occ & ((c.mat == MAT_HIDE) | (c.mat == MAT_HACKLE)) & (c.part != PART_CAVITY)
    ridge_frost = (
        np.clip((Z - np.float32(88.0)) * np.float32(1.0 / 28.0), 0.0, 1.0) * np.float32(0.30)
        + np.where((Y < -42.0) & (np.abs(X) > 15.0), np.float32(0.24), np.float32(0.0))
        + np.where((c.part == PART_TAIL) & (Y > 54.0), np.float32(0.16), np.float32(0.0))
    )
    t_fur = np.clip(
        np.float32(0.35) + ridge_frost + (mottle - np.float32(0.5)) * np.float32(0.64),
        0.0, 1.0,
    )
    fur_stops = [
        "#191522",  # deep crypt charcoal-violet
        "#262034",  # dark iron-plum
        "#38304a",  # weathered slate-violet
        "#4f4565",  # medium iron-purple fur
        "#6b6080",  # dusty lavender-slate
        "#8a7f9c",  # pale iron-ash hackle tip highlight
    ]
    fur_painted = palette_lookup(t_fur, fur_stops)

    # Organic patches of dark dried brownish-umber rotting hide near flanks/haunches (matches ref!)
    decay_n = value_noise_3d(X, Y, Z, scale=(9.0, 11.0, 9.0), seed=607)
    decay_mask = fur_mask & (decay_n > np.float32(0.64)) & (Z > 30.0) & (Z < 90.0)
    col_decay = hex_to_lin("#5c423f")
    fur_painted[decay_mask] = fur_painted[decay_mask] * np.float32(0.52) + col_decay * np.float32(0.48)

    c.rgb[fur_mask] = fur_painted[fur_mask]

    # Subtle dusty pale-ash inner ear hollow (framing dark tattered ear rims)
    inner_ear = (
        fur_mask
        & (c.part == PART_SKULL_FUR)
        & (Y < -53.0) & (Y > -59.5)
        & (Z > 94.0) & (Z < 110.0)
        & (np.abs(X) > 9.5) & (np.abs(X) < 14.5)
    )
    c.rgb[inner_ear] = hex_to_lin("#9f928b")

    # Dark mottled shadow inside recessed ribcage cavity
    cav_mask = c.occ & (c.part == PART_CAVITY)
    c.rgb[cav_mask] = palette_lookup(mottle[cav_mask], ["#0c0814", "#150f22", "#211635"])

    # =========================================================================
    # 8. CLEAN FLOATING SPECKS & BAKE TACTILE VOXEL CREVICE AO
    # =========================================================================
    protect = (
        (c.mat == MAT_GLOW)
        | (c.part == PART_FANG)
        | (c.part == PART_BONE)
        | (c.part == PART_HACKLE)
        | (c.part == PART_SKULL_FUR)
        | (c.part == PART_PAW_CLAW)
        | (c.part == PART_TAIL)
        | (c.part == PART_NOSE)
        | (c.part == PART_LEG_FL)
        | (c.part == PART_LEG_FR)
        | (c.part == PART_LEG_BL)
        | (c.part == PART_LEG_BR)
        | (c.part == PART_HEAD_BONE)
        | (c.part == PART_TAIL_BONE)
    )
    c.clean(protect_mask=protect, passes=1)

    bake_animal_tactile_shading(
        c,
        ao_radius=5,
        pocket_strength=0.31,
        underside_strength=0.14,
        top_lift=0.11,
        crevice_warmth=(0.86, 0.90, 0.80),
    )
    return c
