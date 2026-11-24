"""Meadow Cemetery Undead — Skeleton Warrior & Skeleton Archer Voxel Builders.

Both share the crisp tactile 1.65u (~138v @ 0.012u/vox) dark-medieval skeletal base:
    - Cracked weathered ivory skull with hollow dark sockets, nasal cavity & teeth
    - Distinct segmented spine + curved hollow ribcage + sternum + clavicles + scapulae
    - Layered battered dark-iron shoulder pauldrons with bronze rivets
    - Iron-buckled leather belt + tattered dark-crimson & charcoal loincloth flaps
    - Skeletal arms/legs with dark arm & shin straps + bony feet grounded at Z=0

Variants:
    1. Skeleton Warrior: notched dark-iron broadsword (right hand) + cracked dark-wood &
       iron-rimmed round shield with spiked boss (left arm).
    2. Skeleton Archer: leather/bone quiver with fletched arrows slung across back +
       darkwood recurve bow held in left hand with nocked arrow & poised draw arm.
"""

from __future__ import annotations

import math
import numpy as np

from meadow_undead.humanoids.undead_common import (
    VoxelCanvas,
    VOX_SIZE,
    MAT_BONE,
    MAT_IRON,
    MAT_BRONZE,
    MAT_WOOD,
    MAT_RAG,
    MAT_LEATHER,
    BONE_PAL,
    BONE_DARK_PAL,
    IRON_PAL,
    BLADE_PAL,
    BRONZE_PAL,
    LEATHER_PAL,
    WOOD_PAL,
    CRIMSON_RAG_PAL,
    CHARCOAL_RAG_PAL,
    hex_to_lin,
    smin,
    sd_sphere,
    sd_ellipsoid,
    sd_capsule,
    sd_tapered_capsule,
    sd_box,
    sd_rounded_box,
    value_noise_3d,
    mottled_fill,
    add_bone_segment,
    add_curved_rib,
    add_skull,
    add_tattered_flap,
    add_bony_hand,
    add_skeletal_foot,
    bake_undead_tactile_shading,
)


# -----------------------------------------------------------------------------
# Shared Skeletal Body & Armor Helpers
# -----------------------------------------------------------------------------

def _add_pauldron(
    canvas: VoxelCanvas,
    side: int,
    shoulder: tuple[float, float, float],
    heavy: bool = True,
    seed: int = 200,
):
    """Layered battered dark-iron shoulder pauldron with stepped overlapping lames & bronze rivets."""
    sx, sy, sz = shoulder
    s = float(side)
    n_lames = 3 if heavy else 2

    sl, x, y, z = canvas.bbox_slice(
        sx - 12.0, sx + 12.0,
        sy - 11.0, sy + 11.0,
        sz - 12.0, sz + 11.0,
        pad=1.5,
    )
    if sl is None:
        return

    # Base leather shoulder strap pad under iron lames
    d_pad = sd_ellipsoid(x, y, z, sx + s * 1.2, sy, sz + 2.0, 6.2, 6.4, 4.2)
    d_pad_in = sd_ellipsoid(x, y, z, sx + s * 0.4, sy, sz - 0.5, 4.4, 4.6, 4.0)
    mottled_fill(canvas, sl, x, y, z, (d_pad <= 0.0) & (d_pad_in > 0.0), LEATHER_PAL, mat=MAT_LEATHER, part=15, seed=seed)

    for idx in range(n_lames):
        z_off = 3.8 - idx * 3.4
        x_off = s * (1.2 + idx * 2.2)
        rx = 6.2 + idx * 0.9
        ry = 7.4 - idx * 0.4
        rz = 3.4
        # Curved shell = outer ellipsoid minus inner cavity, clipped to upper-outer dome
        outer = sd_ellipsoid(x, y, z, sx + x_off, sy, sz + z_off, rx, ry, rz)
        inner = sd_ellipsoid(x, y, z, sx + x_off - s * 1.6, sy, sz + z_off - 1.8, rx - 1.4, ry - 1.5, rz - 0.6)
        # Subtle battle-damaged jagged notches on lower outer rim
        n_edge = value_noise_3d(x, y, z, scale=(2.4, 2.4, 2.4), seed=seed + idx * 17)
        notch = (z < np.float32(sz + z_off - 1.2)) & (n_edge < np.float32(0.24))
        shell = (outer <= 0.0) & (inner > 0.0) & (z >= np.float32(sz + z_off - 2.6)) & (~notch)
        # Only on outer side of shoulder
        shell &= (x * np.float32(s)) >= np.float32(abs(sx) - 4.8 + idx * 1.4)
        mottled_fill(canvas, sl, x, y, z, shell, IRON_PAL, mat=MAT_IRON, part=16, scale=(2.8, 2.8, 2.8), seed=seed + idx * 13)

        # Worn steel ridge highlight on top crest of each lame
        ridge = shell & (outer >= np.float32(-1.1)) & (z >= np.float32(sz + z_off + rz - 1.6))
        canvas.fill_mask(sl, ridge, color=hex_to_lin("#7f8796"), mat=MAT_IRON, part=16)

        # Bronze rivets along front/back of lame
        for ry_r in (-3.6, 0.0, 3.6):
            rx_r = sx + x_off + s * (rx * 0.62)
            rz_r = sz + z_off - 0.5
            riv = sd_sphere(x, y, z, rx_r, sy + ry_r, rz_r, 0.95) <= 0.0
            canvas.fill_mask(sl, riv, color=hex_to_lin("#a8854c"), mat=MAT_BRONZE, part=16)

    # Top spiked/ridged dark-iron collar flange on heavy pauldrons
    if heavy:
        d_fin = sd_rounded_box(x, y, z, sx - s * 2.2, sy, sz + 7.0, 1.4, 4.6, 2.2, r=0.5)
        mottled_fill(canvas, sl, x, y, z, d_fin <= 0.0, IRON_PAL, mat=MAT_IRON, part=16, seed=seed + 55)


def _add_limb_strap(
    canvas: VoxelCanvas,
    center: tuple[float, float, float],
    rx: float, ry: float, hz: float,
    with_iron_plate: bool = True,
    seed: int = 300,
):
    """Wrap a dark leather strap & optional battered iron cuff/knee-plate around a limb."""
    cx, cy, cz = center
    sl, x, y, z = canvas.bbox_slice(cx - rx - 3, cx + rx + 3, cy - ry - 3, cy + ry + 3, cz - hz - 2, cz + hz + 2)
    if sl is None:
        return
    d_out = sd_ellipsoid(x, y, z, cx, cy, cz, rx, ry, hz * 1.4)
    d_in = sd_ellipsoid(x, y, z, cx, cy, cz, max(0.8, rx - 1.4), max(0.8, ry - 1.4), hz * 2.0)
    band = (d_out <= 0.0) & (d_in > 0.0) & (np.abs(z - np.float32(cz)) <= np.float32(hz))
    mottled_fill(canvas, sl, x, y, z, band, LEATHER_PAL, mat=MAT_LEATHER, part=17, seed=seed)

    if with_iron_plate:
        # Small iron guard plate on front (-Y) side
        plate = (
            (sd_rounded_box(x, y, z, cx, cy - ry + 0.3, cz, rx * 0.72, 1.2, hz * 1.15, r=0.45) <= 0.0)
        )
        mottled_fill(canvas, sl, x, y, z, plate, IRON_PAL, mat=MAT_IRON, part=17, seed=seed + 19)


def _build_skeleton_core(
    canvas: VoxelCanvas,
    head_yaw: float = -6.0,
    heavy_right_pauldron: bool = True,
    archer_strap: bool = False,
    seed_offset: int = 0,
):
    """Build the full crisp skeletal torso, spine, ribcage, pelvis, legs, feet, belt & loincloth."""
    # --- 1. Feet & Legs (grounded at Z = 0) ---
    r_ankle = (-10.2,  2.2, 4.5)
    l_ankle = ( 10.2, -3.2, 4.5)
    r_knee  = (-10.0, -1.2, 34.5)
    l_knee  = ( 10.0, -5.2, 34.5)
    r_hip   = ( -8.4,  0.8, 66.0)
    l_hip   = (  8.4,  0.2, 66.0)

    add_skeletal_foot(canvas, r_ankle, yaw_deg=-12.0, pal=BONE_PAL, part=9, seed=10 + seed_offset)
    add_skeletal_foot(canvas, l_ankle, yaw_deg= 14.0, pal=BONE_PAL, part=9, seed=11 + seed_offset)

    # Tibiae (main shin bones) + slender fibulae (lateral shin bones) for authentic skeleton readability!
    add_bone_segment(canvas, r_ankle, r_knee, r_mid=2.1, r_end_a=2.7, r_end_b=3.3, pal=BONE_PAL, part=7, seed=12 + seed_offset)
    add_bone_segment(canvas, l_ankle, l_knee, r_mid=2.1, r_end_a=2.7, r_end_b=3.3, pal=BONE_PAL, part=7, seed=13 + seed_offset)
    add_bone_segment(canvas, (-12.4, 3.0, 6.5), (-12.4, -0.2, 31.5), r_mid=1.05, r_end_a=1.2, r_end_b=1.3, pal=BONE_DARK_PAL, part=7, seed=14 + seed_offset)
    add_bone_segment(canvas, ( 12.4, -2.4, 6.5), ( 12.4, -4.2, 31.5), r_mid=1.05, r_end_a=1.2, r_end_b=1.3, pal=BONE_DARK_PAL, part=7, seed=15 + seed_offset)

    # Femurs (thigh bones)
    add_bone_segment(canvas, r_knee, r_hip, r_mid=2.35, r_end_a=3.3, r_end_b=3.4, pal=BONE_PAL, part=7, seed=16 + seed_offset)
    add_bone_segment(canvas, l_knee, l_hip, r_mid=2.35, r_end_a=3.3, r_end_b=3.4, pal=BONE_PAL, part=7, seed=17 + seed_offset)

    # Patellae (bony kneecaps) + dark shin/knee straps
    for kx, ky, kz, sd in ((r_knee[0], r_knee[1], r_knee[2], 301), (l_knee[0], l_knee[1], l_knee[2], 302)):
        sl, x, y, z = canvas.bbox_slice(kx - 4, kx + 4, ky - 5, ky + 3, kz - 4, kz + 4)
        if sl is not None:
            mottled_fill(canvas, sl, x, y, z, sd_ellipsoid(x, y, z, kx, ky - 2.6, kz, 2.2, 1.5, 2.3) <= 0.0, BONE_PAL, MAT_BONE, part=7, seed=sd)
    _add_limb_strap(canvas, (r_ankle[0], (r_ankle[1] + r_knee[1]) * 0.5, 19.0), 3.6, 3.5, 2.8, with_iron_plate=True, seed=310 + seed_offset)
    _add_limb_strap(canvas, (l_ankle[0], (l_ankle[1] + l_knee[1]) * 0.5, 19.0), 3.6, 3.5, 2.8, with_iron_plate=True, seed=311 + seed_offset)
    _add_limb_strap(canvas, (r_knee[0], r_knee[1] + 0.5, 31.0), 3.7, 3.8, 1.6, with_iron_plate=False, seed=312 + seed_offset)
    _add_limb_strap(canvas, (l_knee[0], l_knee[1] + 0.5, 31.0), 3.7, 3.8, 1.6, with_iron_plate=False, seed=313 + seed_offset)

    # --- 2. Pelvis (iliac blades, sacrum, pubic arch) ---
    sl, x, y, z = canvas.bbox_slice(-16, 16, -9, 10, 61, 78)
    if sl is not None:
        il_l = sd_ellipsoid(x, y, z,  8.5,  0.4, 70.5, 5.2, 5.0, 5.5)
        il_r = sd_ellipsoid(x, y, z, -8.5,  0.4, 70.5, 5.2, 5.0, 5.5)
        sac  = sd_ellipsoid(x, y, z,  0.0,  3.8, 69.0, 5.0, 3.2, 5.2)
        pub  = sd_capsule(x, y, z, -6.5, -2.5, 65.0, 6.5, -2.5, 65.0, 2.0)
        d_pel = smin(np.minimum(il_l, il_r), smin(sac, pub, k=1.0), k=1.2)
        # Carve obturator pelvic hollows so it looks unmistakably bony
        c_l = sd_ellipsoid(x, y, z,  4.8, -0.5, 68.5, 2.5, 4.5, 2.6)
        c_r = sd_ellipsoid(x, y, z, -4.8, -0.5, 68.5, 2.5, 4.5, 2.6)
        pel_mask = (d_pel <= 0.0) & (np.minimum(c_l, c_r) > 0.0)
        mottled_fill(canvas, sl, x, y, z, pel_mask, BONE_PAL, mat=MAT_BONE, part=4, seed=21 + seed_offset)

    # --- 3. Segmented Spine (lumbar -> thoracic -> cervical) ---
    # Slight realistic S-curve from pelvis (Z=70) to skull base (Z=118); thicker lumbar discs bridge belt->ribs cleanly
    for idx, vz in enumerate(range(70, 119, 3)):
        t = (vz - 70.0) / 48.0
        vy = 3.2 + 2.4 * math.sin(t * math.pi) - (1.8 if vz > 110 else 0.0)
        vr = 3.6 if vz < 84 else (2.9 if vz < 108 else 2.5)
        sl, x, y, z = canvas.bbox_slice(-6, 6, vy - 5, vy + 7, vz - 3, vz + 3)
        if sl is None:
            continue
        disc = sd_ellipsoid(x, y, z, 0.0, vy, vz, vr, vr * 0.92, 1.55)
        # Protruding dorsal spinous process (+Y) for awesome back-3/4 silhouette!
        spur = sd_tapered_capsule(x, y, z, 0.0, vy + 1.4, vz, 0.0, vy + 4.4, vz - 1.2, 1.20, 0.72)
        mottled_fill(canvas, sl, x, y, z, np.minimum(disc, spur) <= 0.0, BONE_PAL, mat=MAT_BONE, part=3, seed=30 + idx + seed_offset)

    # --- 4. Hollow Curved Ribcage + Sternum + Clavicles + Scapulae ---
    rib_rows = [
        # (z_back, z_front, y_back, y_front, x_width, radius, front_gap)
        (108.5, 106.5, 5.2, -6.2, 11.8, 1.20, 1.4),
        (104.0, 101.2, 5.6, -7.2, 13.4, 1.22, 1.5),
        ( 99.5,  96.2, 5.8, -7.5, 13.8, 1.22, 1.6),
        ( 95.0,  91.5, 5.6, -7.2, 13.0, 1.18, 2.2),
        ( 90.5,  87.2, 5.2, -6.4, 11.6, 1.12, 3.6),
        ( 86.2,  83.5, 4.7, -4.8,  9.8, 1.05, 5.8),
    ]
    for r_i, (zb, zf, yb, yf, xw, rr, fg) in enumerate(rib_rows):
        add_curved_rib(canvas, zb, zf, yb, yf, xw, radius=rr, side= 1, pal=BONE_PAL, part=3, seed=40 + r_i * 2 + seed_offset, front_gap=fg)
        add_curved_rib(canvas, zb, zf, yb, yf, xw, radius=rr, side=-1, pal=BONE_PAL, part=3, seed=41 + r_i * 2 + seed_offset, front_gap=fg)

    # Sternum breastbone (front vertical rib connector)
    sl, x, y, z = canvas.bbox_slice(-5, 5, -10, -3, 89, 112)
    if sl is not None:
        st_top = sd_rounded_box(x, y, z, 0.0, -6.6, 107.5, 2.7, 1.4, 2.6, r=0.6)
        st_mid = sd_tapered_capsule(x, y, z, 0.0, -7.0, 106.0, 0.0, -6.8, 92.0, 2.0, 1.3)
        mottled_fill(canvas, sl, x, y, z, smin(st_top, st_mid, k=0.8) <= 0.0, BONE_PAL, mat=MAT_BONE, part=3, seed=55 + seed_offset)

    # Clavicles (collarbones) & Scapulae (shoulder blades on back)
    for side in (-1, 1):
        add_bone_segment(
            canvas,
            (side * 2.0, -6.4, 110.0),
            (side * 16.5, 0.2, 109.5),
            r_mid=1.45, r_end_a=1.8, r_end_b=2.1,
            pal=BONE_PAL, part=3, seed=60 + side + seed_offset,
        )
        # Triangular scapula blade on back
        sl, x, y, z = canvas.bbox_slice(side * 2 if side > 0 else -15, 15 if side > 0 else side * 2, 3, 10, 93, 111)
        if sl is not None:
            sc1 = sd_tapered_capsule(x, y, z, side * 5.0, 6.8, 108.0, side * 13.0, 5.2, 107.5, 1.6, 2.0)
            sc2 = sd_tapered_capsule(x, y, z, side * 5.2, 6.6, 107.0, side * 7.8, 6.2, 96.0, 1.8, 1.1)
            sc3 = sd_tapered_capsule(x, y, z, side * 12.5, 5.4, 107.0, side * 7.8, 6.2, 96.0, 1.6, 1.1)
            mottled_fill(canvas, sl, x, y, z, smin(sc1, smin(sc2, sc3, k=1.2), k=1.2) <= 0.0, BONE_DARK_PAL, mat=MAT_BONE, part=3, seed=65 + side + seed_offset)

    # --- 5. Battered Dark-Iron Pauldrons ---
    _add_pauldron(canvas,  1, ( 17.5, 0.5, 109.5), heavy=True, seed=210 + seed_offset)
    _add_pauldron(canvas, -1, (-17.5, 0.5, 109.5), heavy=heavy_right_pauldron, seed=220 + seed_offset)

    # Optional diagonal leather chest strap (baldric)
    if archer_strap:
        pts_front = [(-11.5, -5.0, 111.0), (-4.0, -8.2, 98.0), (4.5, -7.8, 84.0), (10.5, -4.5, 72.0)]
        pts_back  = [(-11.5,  6.5, 110.5), (-3.5,  8.5, 97.0), (5.0,  7.5, 84.0), (10.5,  4.8, 72.0)]
        for chain in (pts_front, pts_back):
            for i in range(len(chain) - 1):
                a, b = chain[i], chain[i + 1]
                lo = np.minimum(a, b) - 3.5
                hi = np.maximum(a, b) + 3.5
                sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
                if sl is not None:
                    d = sd_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], 1.75)
                    mottled_fill(canvas, sl, x, y, z, d <= 0.0, LEATHER_PAL, mat=MAT_LEATHER, part=18, seed=260 + i)

    # --- 6. Heavy Iron-Buckled Leather Belt + Tattered Crimson & Charcoal Loincloth ---
    sl, x, y, z = canvas.bbox_slice(-16, 16, -12, 11, 67, 77)
    if sl is not None:
        d_b_out = sd_ellipsoid(x, y, z, 0.0, 0.3, 72.0, 12.6, 8.2, 8.0)
        d_b_in  = sd_ellipsoid(x, y, z, 0.0, 0.3, 72.0, 10.6, 6.2, 10.0)
        belt_m = (d_b_out <= 0.0) & (d_b_in > 0.0) & (z >= 69.2) & (z <= 75.0)
        mottled_fill(canvas, sl, x, y, z, belt_m, LEATHER_PAL, mat=MAT_LEATHER, part=19, seed=240 + seed_offset)

        # Iron/bronze rectangular buckle on front center
        b_out = sd_rounded_box(x, y, z, 0.0, -7.8, 72.1, 3.4, 1.5, 3.1, r=0.5) <= 0.0
        b_hole = sd_box(x, y, z, 0.0, -8.3, 72.1, 1.5, 2.0, 1.4) <= 0.0
        b_pin = sd_box(x, y, z, 0.0, -8.2, 72.1, 0.55, 1.4, 1.8) <= 0.0
        canvas.fill_mask(sl, b_out & (~b_hole), color=hex_to_lin("#8a7e6e"), mat=MAT_IRON, part=19)
        canvas.fill_mask(sl, b_pin, color=hex_to_lin("#b89552"), mat=MAT_BRONZE, part=19)

        # Small iron belt studs around waist
        for ang_deg in (-145, -105, -60, 60, 105, 145):
            ar = math.radians(ang_deg)
            sx_r = math.sin(ar) * 12.2
            sy_r = -math.cos(ar) * 7.8
            stud = sd_sphere(x, y, z, sx_r, sy_r, 72.1, 0.9) <= 0.0
            canvas.fill_mask(sl, stud, color=hex_to_lin("#9a7b48"), mat=MAT_BRONZE, part=19)

    # Tattered Crimson & Charcoal Loincloth Flaps (front, back, sides)
    # Dark charcoal under-flaps (slightly wider)
    add_tattered_flap(canvas, ( 0.0, -6.5, 70.5), 7.8, 9.2, 27.0, 1.8, tilt_y=-2.8, tilt_x= 0.0, pal=CHARCOAL_RAG_PAL, part=20, seed=401 + seed_offset, notch_freq=0.62)
    add_tattered_flap(canvas, ( 0.0,  6.8, 70.5), 8.2, 9.6, 29.0, 1.9, tilt_y= 2.6, tilt_x= 0.0, pal=CHARCOAL_RAG_PAL, part=20, seed=402 + seed_offset, notch_freq=0.58)
    # Dark crimson main hanging banner flaps layered slightly outside
    add_tattered_flap(canvas, ( 0.0, -7.8, 70.0), 5.6, 6.8, 25.5, 1.7, tilt_y=-3.2, tilt_x=-0.3, pal=CRIMSON_RAG_PAL, part=20, seed=403 + seed_offset, notch_freq=0.72)
    add_tattered_flap(canvas, ( 0.0,  8.1, 70.0), 6.0, 7.2, 26.5, 1.7, tilt_y= 3.0, tilt_x= 0.3, pal=CRIMSON_RAG_PAL, part=20, seed=404 + seed_offset, notch_freq=0.68)
    # Jagged hip side-strips
    for side in (-1, 1):
        add_tattered_flap(canvas, (side * 11.4, 0.2, 70.0), 3.4, 4.4, 19.0, 1.8, tilt_y=0.5, tilt_x=side * 2.2, pal=CHARCOAL_RAG_PAL, part=20, seed=408 + side + seed_offset)

    # --- 7. Cracked Weathered Skull ---
    add_skull(
        canvas,
        cx=0.0, cy=-1.4, cz=127.0,
        scale=1.08,
        pitch_deg=-6.0,
        yaw_deg=head_yaw,
        jaw_open=0.18,
        pal=BONE_PAL,
        mat=MAT_BONE,
        eye_glow_hex=None,
        part=10,
        seed=500 + seed_offset,
    )


# -----------------------------------------------------------------------------
# Weapons & Gear: Broadsword, Round Shield, Recurve Bow, Quiver
# -----------------------------------------------------------------------------

def _add_broadsword(
    canvas: VoxelCanvas,
    grip_pos: tuple[float, float, float],
    blade_dir: tuple[float, float, float],
    edge_axis: tuple[float, float, float],
    blade_len: float = 42.0,
    seed: int = 600,
):
    """Build a battered, notched dark-iron medieval broadsword with leather hilt & pommel."""
    g = np.asarray(grip_pos, dtype=np.float32)
    f = np.asarray(blade_dir, dtype=np.float32)
    f = f / max(float(np.linalg.norm(f)), 1e-6)
    e = np.asarray(edge_axis, dtype=np.float32)
    e = e - f * float(np.dot(e, f))
    e = e / max(float(np.linalg.norm(e)), 1e-6)
    n = np.cross(f, e)
    n = n / max(float(np.linalg.norm(n)), 1e-6)

    p_pommel = g - f * 7.5
    p_tip = g + f * (blade_len + 4.0)
    pts = np.stack([p_pommel, p_tip, g + e * 9.0, g - e * 9.0], axis=0)
    lo = pts.min(axis=0) - 5.0
    hi = pts.max(axis=0) + 5.0
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return

    dx = x - g[0]
    dy = y - g[1]
    dz = z - g[2]
    # Local sword coordinates: u along blade (+ forward), v across blade width, w blade thickness
    u = dx * f[0] + dy * f[1] + dz * f[2]
    v = dx * e[0] + dy * e[1] + dz * e[2]
    w = dx * n[0] + dy * n[1] + dz * n[2]

    # 1. Leather-wrapped grip (u in [-6.5, 2.5])
    grip_m = (u >= -6.5) & (u <= 2.5) & ((v * v + w * w) <= np.float32(1.65 ** 2))
    mottled_fill(canvas, sl, x, y, z, grip_m, LEATHER_PAL, mat=MAT_LEATHER, part=30, seed=seed)

    # 2. Heavy iron pommel (u around -7.2)
    pom_m = ((u + 7.4) ** 2 + v * v + w * w) <= np.float32(2.4 ** 2)
    mottled_fill(canvas, sl, x, y, z, pom_m, IRON_PAL, mat=MAT_IRON, part=30, seed=seed + 1)

    # 3. Crossguard (u around 3.2, wide along v)
    guard_m = (np.abs(u - 3.4) <= 1.5) & (np.abs(v) <= 7.8) & (np.abs(w) <= 1.7)
    # Slightly flared quillon tips
    q_tips = (np.abs(u - 3.8) <= 1.7) & (np.abs(v) >= 6.4) & (np.abs(v) <= 8.4) & (np.abs(w) <= 1.9)
    mottled_fill(canvas, sl, x, y, z, guard_m | q_tips, IRON_PAL, mat=MAT_IRON, part=30, seed=seed + 2)

    # 4. Tapered double-edged iron blade (u from 4.5 to blade_len + 3.0)
    u_rel = np.clip((u - 4.5) / np.float32(blade_len), np.float32(0.0), np.float32(1.0))
    # Broad base tapering gently, then sharp point on last 18%
    half_w = np.where(
        u_rel < 0.80,
        np.float32(3.4) - u_rel * np.float32(0.85),
        (np.float32(1.0) - u_rel) * np.float32(13.6),
    )
    # Diamond cross-section thickness: thickest at spine v=0, razor edge at |v|=half_w
    edge_frac = np.clip(np.abs(v) / np.maximum(half_w, np.float32(0.2)), np.float32(0.0), np.float32(1.0))
    half_t = np.float32(1.35) * (np.float32(1.0) - edge_frac * np.float32(0.62))
    # Central darker fuller groove on lower 65% of blade
    fuller = (u_rel > 0.04) & (u_rel < 0.65) & (np.abs(v) < 1.1)

    # Dramatic battle notches chipped out of blade edges!
    notch1 = (np.abs(u - 17.5) < 1.3) & (v > (half_w - 1.5))
    notch2 = (np.abs(u - 28.5) < 1.4) & (v < -(half_w - 1.6))
    notch3 = (np.abs(u - 35.0) < 1.0) & (v > (half_w - 1.2))
    notched = notch1 | notch2 | notch3

    blade_m = (u >= 4.5) & (u <= 4.5 + blade_len) & (np.abs(v) <= half_w) & (np.abs(w) <= half_t) & (~notched)
    mottled_fill(canvas, sl, x, y, z, blade_m, BLADE_PAL, mat=MAT_IRON, part=31, scale=(3.5, 3.5, 3.5), seed=seed + 5)

    # Darken central fuller & brighten sharpened outer edge bevels for crisp medieval contrast
    canvas.fill_mask(sl, blade_m & fuller, color=hex_to_lin("#323842"), mat=MAT_IRON, part=31)
    canvas.fill_mask(sl, blade_m & (edge_frac > 0.56), color=hex_to_lin("#ced8e6"), mat=MAT_IRON, part=31)


def _add_round_shield(
    canvas: VoxelCanvas,
    center: tuple[float, float, float],
    normal: tuple[float, float, float],
    radius: float = 17.5,
    seed: int = 640,
):
    """Build a cracked dark-wood & iron-rimmed round shield with riveted rim & spiked iron boss."""
    c = np.asarray(center, dtype=np.float32)
    n = np.asarray(normal, dtype=np.float32)
    n = n / max(float(np.linalg.norm(n)), 1e-6)
    up = np.array([0.0, 0.0, 1.0], dtype=np.float32)
    right = np.cross(up, n)
    right = right / max(float(np.linalg.norm(right)), 1e-6)
    u_vec = np.cross(n, right)
    u_vec = u_vec / max(float(np.linalg.norm(u_vec)), 1e-6)

    pad_r = radius + 4.5
    sl, x, y, z = canvas.bbox_slice(c[0] - pad_r, c[0] + pad_r, c[1] - pad_r, c[1] + pad_r, c[2] - pad_r, c[2] + pad_r)
    if sl is None:
        return

    dx = x - c[0]
    dy = y - c[1]
    dz = z - c[2]
    # Local coords: px (horizontal across shield), pz (vertical across shield), dn (outward normal)
    px = dx * right[0] + dy * right[1] + dz * right[2]
    pz = dx * u_vec[0] + dy * u_vec[1] + dz * u_vec[2]
    dn = dx * n[0] + dy * n[1] + dz * n[2]

    rad = np.sqrt(px * px + pz * pz)
    # Slight domed convex curve (center bows slightly outward along +dn)
    dome = np.float32(2.2) * (np.float32(1.0) - np.clip(rad / np.float32(radius), 0.0, 1.0) ** 2)

    # Battle-chopped wedge crack on upper-outer edge of shield!
    chop = (pz > 6.5) & (np.abs(px - 7.5 - (pz - 11.0) * 0.45) < 1.35) & (rad > 8.5)
    # Plank seams (subtle dark recessed vertical grooves every 5.5 voxels)
    plank_seam = (np.abs(((px + 2.75) % 5.5) - 2.75) < 0.42) & (dn > dome + 0.3)

    # 1. Weathered dark-oak wooden plank disc
    wood_m = (rad <= radius - 1.6) & (np.abs(dn - dome) <= 1.35) & (~chop)
    mottled_fill(canvas, sl, x, y, z, wood_m, WOOD_PAL, mat=MAT_WOOD, part=32, scale=(2.2, 2.2, 7.5), seed=seed)
    canvas.fill_mask(sl, wood_m & plank_seam, color=hex_to_lin("#170f09"), mat=MAT_WOOD, part=32)

    # Subtle weathered crimson war-band / painted heraldic stripe across upper wood
    band_m = wood_m & (dn > dome - 0.1) & (np.abs(pz + px * 0.25) < 3.4) & (rad > 5.2)
    mottled_fill(canvas, sl, x, y, z, band_m, CRIMSON_RAG_PAL, mat=MAT_WOOD, part=32, scale=(2.6, 2.6, 2.6), seed=seed + 9)

    # 2. Riveted battered dark-iron outer rim
    rim_m = (rad >= radius - 2.3) & (rad <= radius) & (np.abs(dn - dome) <= 1.85) & (~chop)
    mottled_fill(canvas, sl, x, y, z, rim_m, IRON_PAL, mat=MAT_IRON, part=33, scale=(3.0, 3.0, 3.0), seed=seed + 2)
    # Bright worn iron highlight on outer rim edge
    rim_hi = rim_m & (rad >= radius - 0.9) & (dn > dome)
    canvas.fill_mask(sl, rim_hi, color=hex_to_lin("#858e9e"), mat=MAT_IRON, part=33)

    # 8 bronze rivets around the iron rim
    for k in range(8):
        ang = k * (math.pi * 2.0 / 8.0) + 0.2
        rx_r = math.cos(ang) * (radius - 1.1)
        rz_r = math.sin(ang) * (radius - 1.1)
        riv = ((px - rx_r) ** 2 + (pz - rz_r) ** 2 + (dn - dome - 1.6) ** 2) <= np.float32(1.05 ** 2)
        canvas.fill_mask(sl, riv & (~chop), color=hex_to_lin("#ad8b52"), mat=MAT_BRONZE, part=33)

    # 3. Central domed iron shield boss + short blunt iron spike
    boss_m = ((px * px + pz * pz) <= np.float32(4.8 ** 2)) & (dn >= dome - 0.5) & (
        (px * px + pz * pz + (dn - dome) ** 2 * 1.4) <= np.float32(4.8 ** 2)
    )
    mottled_fill(canvas, sl, x, y, z, boss_m, BLADE_PAL, mat=MAT_IRON, part=33, seed=seed + 4)
    # Short iron center spike
    spike_t = np.clip((dn - (dome + 3.2)) / np.float32(3.6), np.float32(0.0), np.float32(1.0))
    spike_r = np.float32(1.6) * (np.float32(1.0) - spike_t * np.float32(0.85))
    spike_m = (dn >= dome + 2.8) & (dn <= dome + 6.8) & (rad <= spike_r)
    mottled_fill(canvas, sl, x, y, z, spike_m, BLADE_PAL, mat=MAT_IRON, part=33, seed=seed + 6)

    # 4. Leather forearm grip straps on the back (-dn) of the shield (visible in Back 3/4!)
    for sx_off in (-5.5, 4.5):
        strap = (np.abs(px - sx_off) <= 1.3) & (np.abs(pz) <= 8.5) & (dn <= dome - 1.1) & (dn >= dome - 3.6)
        mottled_fill(canvas, sl, x, y, z, strap, LEATHER_PAL, mat=MAT_LEATHER, part=32, seed=seed + 11)


def _add_quiver_with_arrows(canvas: VoxelCanvas, seed: int = 700):
    """Build a weathered leather & bone-rimmed quiver packed with fletched arrows slung across the back."""
    p_bot = np.array([ 8.5, 11.8, 74.5], dtype=np.float32)
    p_top = np.array([-10.5, 11.2, 112.5], dtype=np.float32)
    axis = p_top - p_bot
    q_len = float(np.linalg.norm(axis))
    u_ax = axis / max(q_len, 1e-6)
    # Orthonormal basis around quiver tube
    tmp = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    v_ax = np.cross(u_ax, tmp)
    v_ax = v_ax / max(float(np.linalg.norm(v_ax)), 1e-6)
    w_ax = np.cross(u_ax, v_ax)

    p_fletch_max = p_top + u_ax * 17.0
    pts = np.stack([p_bot, p_fletch_max], axis=0)
    lo = pts.min(axis=0) - 9.0
    hi = pts.max(axis=0) + 9.0
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
    if sl is None:
        return

    dx = x - p_bot[0]
    dy = y - p_bot[1]
    dz = z - p_bot[2]
    t = dx * u_ax[0] + dy * u_ax[1] + dz * u_ax[2]
    pv = dx * v_ax[0] + dy * v_ax[1] + dz * v_ax[2]
    pw = dx * w_ax[0] + dy * w_ax[1] + dz * w_ax[2]
    rad = np.sqrt(pv * pv + pw * pw)

    # Tapered leather quiver body (narrower base r=3.5, wider mouth r=5.2)
    r_outer = np.float32(3.5) + np.clip(t / np.float32(q_len), 0.0, 1.0) * np.float32(1.7)
    body_m = (t >= 0.0) & (t <= q_len) & (rad <= r_outer)
    # Hollow mouth slightly at top so arrows visibly emerge from inside
    hollow_m = (t >= q_len - 4.0) & (rad <= r_outer - 1.35)
    mottled_fill(canvas, sl, x, y, z, body_m & (~hollow_m), LEATHER_PAL, mat=MAT_LEATHER, part=34, scale=(3.0, 3.0, 3.0), seed=seed)

    # Weathered bone/ivory top & bottom trim bands + iron mid-ring
    rim_top = (t >= q_len - 2.6) & (t <= q_len + 0.6) & (rad <= r_outer + 0.6) & (rad >= r_outer - 1.3)
    rim_bot = (t >= 0.0) & (t <= 3.0) & (rad <= r_outer + 0.5)
    iron_band = (np.abs(t - q_len * 0.52) <= 1.4) & (rad <= r_outer + 0.65) & (rad >= r_outer - 0.8)
    mottled_fill(canvas, sl, x, y, z, rim_top | rim_bot, BONE_PAL, mat=MAT_BONE, part=34, seed=seed + 3)
    mottled_fill(canvas, sl, x, y, z, iron_band, IRON_PAL, mat=MAT_IRON, part=34, seed=seed + 5)

    # 6 arrows protruding cleanly out of the quiver with crimson & bone-white voxel fletching!
    arrow_offsets = [
        ( 0.0,  0.0, 14.5, True),
        (-2.2, -1.2, 12.8, False),
        ( 2.2, -1.0, 13.5, True),
        (-1.8,  1.8, 11.8, True),
        ( 1.8,  1.6, 12.2, False),
        ( 0.2, -2.4, 11.0, False),
    ]
    for ai, (ov, ow, ext, is_crimson) in enumerate(arrow_offsets):
        # Slight fan-out angle per arrow
        fan_v = ov * 0.14
        fan_w = ow * 0.14
        p0 = p_top + v_ax * ov + w_ax * ow - u_ax * 5.0
        p1 = p_top + v_ax * (ov + fan_v * ext) + w_ax * (ow + fan_w * ext) + u_ax * ext
        d_shaft = sd_capsule(x, y, z, p0[0], p0[1], p0[2], p1[0], p1[1], p1[2], 0.72)
        canvas.fill_mask(sl, d_shaft <= 0.0, color=hex_to_lin("#7a5c3a"), mat=MAT_WOOD, part=35)

        # Crisp feather fletching fins near arrow nock (last 5.5v of shaft)
        a_dir = (p1 - p0) / max(float(np.linalg.norm(p1 - p0)), 1e-6)
        f_base = p1 - a_dir * 6.0
        f_col = hex_to_lin("#8a282e" if is_crimson else "#d9cfba")
        for fin_vec in (v_ax, w_ax):
            for sgn in (-1.0, 1.0):
                fp0 = f_base + fin_vec * (sgn * 1.45)
                fp1 = p1 - a_dir * 1.2 + fin_vec * (sgn * 2.15)
                d_fin = sd_capsule(x, y, z, fp0[0], fp0[1], fp0[2], fp1[0], fp1[1], fp1[2], 0.65)
                canvas.fill_mask(sl, d_fin <= 0.0, color=f_col, mat=MAT_RAG, part=35)


def _add_recurve_bow(
    canvas: VoxelCanvas,
    grip: tuple[float, float, float],
    string_pull: tuple[float, float, float],
    seed: int = 740,
):
    """Build a crisp darkwood recurve bow held vertically in the left hand with bone tips, bowstring & nocked arrow."""
    gx, gy, gz = grip
    # Recurve bow centerline points (slight tilt for dynamic silhouette, -Y forward)
    bow_pts = [
        (gx - 2.0, gy + 6.5, gz - 34.0),  # lower recurve tip
        (gx - 1.2, gy + 2.5, gz - 26.0),  # lower limb outer
        (gx - 0.5, gy - 1.5, gz - 14.0),  # lower belly
        (gx,       gy,       gz),         # grip center
        (gx + 0.5, gy - 1.5, gz + 14.0),  # upper belly
        (gx + 1.2, gy + 2.5, gz + 26.0),  # upper limb outer
        (gx + 2.0, gy + 6.5, gz + 34.0),  # upper recurve tip
    ]
    bow_r = [1.15, 1.55, 1.85, 2.05, 1.85, 1.55, 1.15]

    arr = np.asarray(bow_pts + [string_pull], dtype=np.float32)
    lo = arr.min(axis=0) - 6.0
    hi = arr.max(axis=0) + 6.0
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
    if sl is None:
        return

    # 1. Darkwood bow limbs
    d_bow = np.full(np.broadcast_shapes(x.shape, y.shape, z.shape), np.float32(1e4), dtype=np.float32)
    for i in range(len(bow_pts) - 1):
        a, b = bow_pts[i], bow_pts[i + 1]
        d_bow = smin(d_bow, sd_tapered_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], bow_r[i], bow_r[i + 1]), k=0.6)
    mottled_fill(canvas, sl, x, y, z, d_bow <= 0.0, WOOD_PAL, mat=MAT_WOOD, part=36, scale=(2.5, 2.5, 4.5), seed=seed)

    # Leather grip wrap around center
    d_grip = sd_capsule(x, y, z, gx, gy, gz - 4.2, gx, gy, gz + 4.2, 2.35)
    mottled_fill(canvas, sl, x, y, z, d_grip <= 0.0, LEATHER_PAL, mat=MAT_LEATHER, part=36, seed=seed + 2)

    # Pale bone/horn tips at both ends of recurve bow
    for tip_a, tip_b in ((bow_pts[0], bow_pts[1]), (bow_pts[-1], bow_pts[-2])):
        mid_t = tuple((np.asarray(tip_a) * 0.65 + np.asarray(tip_b) * 0.35).tolist())
        d_tip = sd_tapered_capsule(x, y, z, tip_a[0], tip_a[1], tip_a[2], mid_t[0], mid_t[1], mid_t[2], 1.15, 1.55)
        mottled_fill(canvas, sl, x, y, z, d_tip <= 0.0, BONE_PAL, mat=MAT_BONE, part=36, seed=seed + 4)

    # 2. Taut pale hemp bowstring (upper tip -> string_pull -> lower tip)
    s_top = sd_capsule(x, y, z, bow_pts[-1][0], bow_pts[-1][1], bow_pts[-1][2], string_pull[0], string_pull[1], string_pull[2], 0.58)
    s_bot = sd_capsule(x, y, z, bow_pts[0][0],  bow_pts[0][1],  bow_pts[0][2],  string_pull[0], string_pull[1], string_pull[2], 0.58)
    canvas.fill_mask(sl, np.minimum(s_top, s_bot) <= 0.0, color=hex_to_lin("#cfc5b0"), mat=MAT_RAG, part=37)

    # 3. Nocked arrow resting across bow grip, pointing forward (-Y) with steel broadhead!
    sp = np.asarray(string_pull, dtype=np.float32)
    rest = np.array([gx - 1.8, gy - 1.0, gz + 1.8], dtype=np.float32)
    adir = rest - sp
    adir = adir / max(float(np.linalg.norm(adir)), 1e-6)
    a_tip = rest + adir * 15.0

    # Expand bbox for arrow tip forward
    pts_a = np.stack([sp, a_tip], axis=0)
    sl_a, xa, ya, za = canvas.bbox_slice(
        float(pts_a[:, 0].min()) - 4.0, float(pts_a[:, 0].max()) + 4.0,
        float(pts_a[:, 1].min()) - 4.0, float(pts_a[:, 1].max()) + 4.0,
        float(pts_a[:, 2].min()) - 4.0, float(pts_a[:, 2].max()) + 4.0,
    )
    if sl_a is not None:
        d_sh = sd_capsule(xa, ya, za, sp[0], sp[1], sp[2], a_tip[0], a_tip[1], a_tip[2], 0.72)
        canvas.fill_mask(sl_a, d_sh <= 0.0, color=hex_to_lin("#85633e"), mat=MAT_WOOD, part=37)
        # Iron arrowhead cone/wedge at tip
        bh_base = a_tip - adir * 4.5
        d_bh = sd_tapered_capsule(xa, ya, za, bh_base[0], bh_base[1], bh_base[2], a_tip[0] + adir[0] * 1.5, a_tip[1] + adir[1] * 1.5, a_tip[2] + adir[2] * 1.5, 1.85, 0.45)
        mottled_fill(canvas, sl_a, xa, ya, za, d_bh <= 0.0, BLADE_PAL, mat=MAT_IRON, part=37, seed=seed + 8)
        # Crimson fletching near nock
        fl_a = sp + adir * 1.0
        fl_b = sp + adir * 6.0
        d_fl = sd_ellipsoid(xa, ya, za, (fl_a[0] + fl_b[0]) * 0.5, (fl_a[1] + fl_b[1]) * 0.5, (fl_a[2] + fl_b[2]) * 0.5, 1.6, 2.8, 1.9)
        canvas.fill_mask(sl_a, d_fl <= 0.0, color=hex_to_lin("#8c262c"), mat=MAT_RAG, part=37)


# -----------------------------------------------------------------------------
# Public Model Builders
# -----------------------------------------------------------------------------

def build_skeleton_warrior() -> VoxelCanvas:
    """Build Tier 1 Skeleton Warrior (~1.65u tall): notched broadsword + cracked round shield."""
    canvas = VoxelCanvas(nx=136, ny=136, nz=160)
    _build_skeleton_core(canvas, head_yaw=-8.0, heavy_right_pauldron=True, archer_strap=False, seed_offset=0)

    # --- Right Arm (-X): holding battered broadsword clearly angled outward-forward ---
    r_sh = (-17.5,  0.5, 108.5)
    r_el = (-26.0,  2.5,  88.5)
    r_wr = (-30.5, -8.5,  74.5)
    add_bone_segment(canvas, r_sh, r_el, r_mid=1.9, r_end_a=2.7, r_end_b=2.6, pal=BONE_PAL, part=6, seed=101)
    add_bone_segment(canvas, r_el, r_wr, r_mid=1.6, r_end_a=2.3, r_end_b=2.1, pal=BONE_PAL, part=6, seed=102)
    # Parallel ulna hint on forearm
    add_bone_segment(canvas, (-27.6, 3.2, 87.0), (-32.0, -7.2, 75.7), r_mid=0.95, r_end_a=1.2, r_end_b=1.1, pal=BONE_DARK_PAL, part=6, seed=103)
    _add_limb_strap(canvas, (-28.3, -3.5, 81.2), 3.3, 3.4, 3.0, with_iron_plate=True, seed=104)
    add_bony_hand(canvas, r_wr, fwd_dir=(-0.45, -0.78, -0.42), down_dir=(0.0, -0.4, -0.9), pal=BONE_PAL, scale=0.95, claw_curl=0.55, part=8, seed=105)

    # Battered Notched Broadsword angled outward-down-forward cleanly clear of the right leg!
    _add_broadsword(
        canvas,
        grip_pos=(-31.5, -10.8, 73.0),
        blade_dir=(-0.54, -0.70, -0.47),
        edge_axis=(0.35, -0.62, 0.70),
        blade_len=45.0,
        seed=600,
    )

    # --- Left Arm (+X): holding cracked dark-wood & iron-rimmed round shield ---
    l_sh = (17.5,   0.5, 108.5)
    l_el = (23.0,  -2.5,  88.5)
    l_wr = (20.5, -14.5,  86.5)
    add_bone_segment(canvas, l_sh, l_el, r_mid=1.9, r_end_a=2.7, r_end_b=2.6, pal=BONE_PAL, part=6, seed=111)
    add_bone_segment(canvas, l_el, l_wr, r_mid=1.65, r_end_a=2.3, r_end_b=2.1, pal=BONE_PAL, part=6, seed=112)
    _add_limb_strap(canvas, (21.8, -8.5, 87.5), 3.2, 3.3, 2.8, with_iron_plate=True, seed=113)
    add_bony_hand(canvas, l_wr, fwd_dir=(-0.2, -0.95, 0.1), down_dir=(0.0, 0.0, -1.0), pal=BONE_PAL, scale=0.92, claw_curl=0.5, part=8, seed=114)

    # Round Shield angled forward & slightly toward viewer's right/SE camera so boss & rim read clearly!
    _add_round_shield(
        canvas,
        center=(22.5, -18.0, 86.5),
        normal=(-0.22, -0.95, 0.22),
        radius=17.5,
        seed=640,
    )

    bake_undead_tactile_shading(canvas, ao_radius=4, pocket_strength=0.30, underside_strength=0.16, top_lift=0.11)
    return canvas


def build_skeleton_archer() -> VoxelCanvas:
    """Build Tier 1 Skeleton Archer (~1.65u tall): darkwood recurve bow + back quiver with arrows."""
    canvas = VoxelCanvas(nx=136, ny=136, nz=160)
    _build_skeleton_core(canvas, head_yaw=6.0, heavy_right_pauldron=False, archer_strap=True, seed_offset=100)

    # --- Back Quiver with Fletched Arrows ---
    _add_quiver_with_arrows(canvas, seed=700)

    # --- Left Arm (+X): extended forward holding darkwood recurve bow ---
    l_sh = (17.5,   0.5, 108.5)
    l_el = (21.0, -11.5,  98.5)
    l_wr = (17.5, -24.5,  96.5)
    add_bone_segment(canvas, l_sh, l_el, r_mid=1.85, r_end_a=2.6, r_end_b=2.5, pal=BONE_PAL, part=6, seed=121)
    add_bone_segment(canvas, l_el, l_wr, r_mid=1.55, r_end_a=2.2, r_end_b=2.0, pal=BONE_PAL, part=6, seed=122)
    _add_limb_strap(canvas, (19.2, -18.0, 97.5), 3.1, 3.3, 2.8, with_iron_plate=True, seed=123)
    add_bony_hand(canvas, l_wr, fwd_dir=(-0.1, -0.98, 0.05), down_dir=(0.0, 0.0, -1.0), pal=BONE_PAL, scale=0.92, claw_curl=0.55, part=8, seed=124)

    # --- Right Arm (-X): poised ready at bowstring / arrow nock ---
    r_sh = (-17.5,   0.5, 108.5)
    r_el = (-24.0,   1.5,  95.5)
    r_wr = ( -4.5, -13.5,  96.0)
    add_bone_segment(canvas, r_sh, r_el, r_mid=1.85, r_end_a=2.6, r_end_b=2.5, pal=BONE_PAL, part=6, seed=131)
    add_bone_segment(canvas, r_el, r_wr, r_mid=1.55, r_end_a=2.2, r_end_b=2.0, pal=BONE_PAL, part=6, seed=132)
    _add_limb_strap(canvas, (-14.5, -6.2, 95.8), 3.0, 3.1, 2.4, with_iron_plate=False, seed=133)
    add_bony_hand(canvas, r_wr, fwd_dir=(0.75, -0.65, 0.05), down_dir=(0.0, 0.0, -1.0), pal=BONE_PAL, scale=0.92, claw_curl=0.45, part=8, seed=134)

    # --- Darkwood Recurve Bow + Bowstring + Nocked Arrow ---
    # Bow grip at left hand; string pulled partway toward poised right hand
    _add_recurve_bow(
        canvas,
        grip=(17.0, -26.5, 96.5),
        string_pull=(0.5, -14.5, 96.5),
        seed=740,
    )

    bake_undead_tactile_shading(canvas, ao_radius=4, pocket_strength=0.30, underside_strength=0.16, top_lift=0.11)
    return canvas
