"""IdleRealm Meadow Neon V2 — Bandit Archer (`bandit_archer`) on Hero V6 Male Base.

Visual cues guided by A:/IdleRealm/reference_art/enemies/bandits_reference.jpg (Row 1):
- Weathered olive-slate frayed hood & lower-face cloth mask (Hero V6 eyes clearly visible)
- Layered weathered dark-brown leather shoulder pauldrons & riveted chest harness/straps
- Strapped leather forearm bracers & fingerless wraps (hands 100% EMPTY — zero bow!)
- Ragged dark olive-grey split coat-tails/skirt over dark trousers, small crimson-rust waist accent
- Wide dark leather waist belt with silver-iron rectangular buckle & side utility pouches
- Strapped weathered leather back quiver with fletched wooden arrows slung diagonally across back
- Heavy cuffed/strapped dark brown outlaw boots with riveted dark knee guards
"""

from __future__ import annotations

import numpy as np

from hero_v6.body_physique import sculpt_male_body
from hero_v6.head_hair import sculpt_male_head_and_hair
from hero_v6.sdf_core import (
    MAT_CLOTH,
    MAT_EYE,
    MAT_GOLD,
    MAT_HAIR,
    MAT_LEATHER,
    MAT_STEEL,
    VoxelCanvas,
    bake_stylized_shading,
    hex_to_lin,
    sd_capsule,
    sd_curved_tuft,
    sd_ellipsoid,
    sd_elliptic_capsule,
    sd_rotated_ellipsoid,
    sd_rounded_box,
    sd_tapered_capsule,
    smax,
    smin,
    tuft_bbox,
)
from bandit_common import (
    PART_BELT,
    PART_QUIVER,
    PART_SKIRT,
    PART_TUNIC,
    RAMP_DARK_LEATHER,
    RAMP_IRON,
    RAMP_WORN_LEATHER,
    global_slice,
    local_slice,
    make_ramp,
    sample_ramp,
    sculpt_bandit_belt_and_pouches,
    sculpt_bandit_boots_and_knees,
    sculpt_bandit_hood_and_mask,
    sculpt_bandit_sleeves_bracers_gloves,
    sculpt_bandit_trousers,
    sculpt_layered_pauldrons,
    smoothstep,
    weathering_noise,
)

# Bandit Archer Curated Linear RGB Ramps (Weathered Gritty Olive-Slate + Dark Brown Leather)
RAMP_OLIVE_SLATE = make_ramp("#1E211D", "#333830", "#4D5347", "#697062")
RAMP_OLIVE_TRIM = make_ramp("#36382E", "#5A5D4C", "#82846E", "#A4A68E")
RAMP_ARCHER_MASK = make_ramp("#1A1C1A", "#2B2F2B", "#3F453F", "#545B54")
RAMP_ARCHER_DARK = make_ramp("#171A18", "#262A26", "#383D38", "#4D534D")
RAMP_ARCHER_LEATHER = make_ramp("#22140D", "#402719", "#643E28", "#88583B")
RAMP_RUST_ACCENT = make_ramp("#3B1411", "#6A231D", "#96362C", "#BC5042")
RAMP_ARROW_WOOD = make_ramp("#46311F", "#725236", "#9E7852", "#C49E74")
RAMP_FLETCH_CREAM = make_ramp("#6D665B", "#A69E8E", "#D6CEBD", "#F0E9DA")


def _sculpt_archer_torso_and_harness(canvas: VoxelCanvas, rig: dict) -> None:
    """Sculpt dark olive under-tunic, weathered brown leather vest, and riveted chest cross-harness."""
    sl_core, d_core = rig["sl_core"], rig["d_core"]
    cx, cy, cz = canvas.xs[sl_core[0]], canvas.ys[sl_core[1]], canvas.zs[sl_core[2]]

    sub, ux, uy, uz = local_slice(cx, cy, cz, -36.0, 36.0, -25.0, 25.0, 146.0, 226.0)
    if sub is None:
        return
    g_sl = global_slice(sl_core, sub)
    d_body = d_core[sub]
    ax = np.abs(ux)

    # 1. Under-tunic + Fitted Weathered Brown Leather Jerkin (Z = 148..221)
    # Bridges bare anatomy smoothly (+3.2v) with layered armored vest plates over chest
    d_chest_box = sd_rounded_box(ux, uy, uz, 0.0, -1.0, 188.0, 26.5, 16.5, 29.0, r=6.5)
    d_vest = smin(d_body - np.float32(3.15), d_chest_box, 2.2)
    d_vest = smax(d_vest, np.maximum(np.float32(148.0) - uz, uz - np.float32(221.0)), 0.45)

    # Raised horizontal layered leather lames across front torso (Z = 160, 174, 189, 203)
    rib_wave = np.float32(0.85) * np.maximum(
        np.cos((uz - np.float32(189.0)) * np.float32(0.42)), np.float32(0.0)
    ) * (uy < np.float32(-10.0)).astype(np.float32) * (ax < np.float32(23.0)).astype(np.float32)
    d_vest = d_vest - rib_wave

    m_vest = d_vest <= np.float32(0.0)
    if np.any(m_vest):
        ix, iy, iz = np.where(m_vest)
        px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=10.3)
        lame = np.float32(0.5) + np.float32(0.5) * np.cos((pz - np.float32(189.0)) * np.float32(0.42))
        chest_hi = np.clip((pz - np.float32(160.0)) * np.float32(1.0 / 55.0), np.float32(0.0), np.float32(1.0))
        tone = np.float32(0.22) + np.float32(0.30) * chest_hi + np.float32(0.20) * lame + np.float32(0.26) * wn

        # Dark charcoal-olive inner chest panels vs weathered brown leather outer vest
        is_side_cloth = (np.abs(px) > np.float32(22.5)) & (pz < np.float32(190.0))
        col = sample_ramp(RAMP_ARCHER_LEATHER, tone)
        mat_arr = np.full(len(ix), np.uint8(MAT_LEATHER), dtype=np.uint8)
        if np.any(is_side_cloth):
            col[is_side_cloth] = sample_ramp(RAMP_ARCHER_DARK, tone[is_side_cloth])
            mat_arr[is_side_cloth] = np.uint8(MAT_CLOTH)

        canvas.occ[g_sl][ix, iy, iz] = True
        canvas.mat[g_sl][ix, iy, iz] = mat_arr
        canvas.part[g_sl][ix, iy, iz] = np.uint8(PART_TUNIC)
        canvas.rgb[g_sl][ix, iy, iz] = col

    # 2. Riveted Diagonal Leather Chest Harness & Quiver Baldric Strap (Front + Back!)
    # Primary strap: right shoulder (-18, 217) diagonally across chest to left waist (+20, 154)
    # Secondary cross-strap: left shoulder (+18, 215) to right waist (-19, 156)
    d_strap = np.full_like(d_body, np.float32(1e4))
    d_s1_f = sd_tapered_capsule(ux, uy, uz, -18.0, -14.8, 216.0, 19.5, -19.2, 155.0, 4.1, 3.8)
    d_s1_b = sd_tapered_capsule(ux, uy, uz, -18.0, 15.2, 216.0, 19.5, 18.0, 155.0, 4.0, 3.8)
    d_s1_top = sd_tapered_capsule(ux, uy, uz, -18.0, -14.8, 216.0, -18.0, 15.2, 216.0, 4.0, 4.0)
    d_s2_f = sd_tapered_capsule(ux, uy, uz, 17.5, -14.2, 214.0, -18.5, -19.0, 157.0, 3.2, 3.2)
    d_strap = np.minimum(np.minimum(d_s1_f, d_s1_b), np.minimum(d_s1_top, d_s2_f))
    d_strap = smax(d_strap, d_body - np.float32(7.6), 0.5)

    m_strap = d_strap <= np.float32(0.0)
    if np.any(m_strap):
        ix, iy, iz = np.where(m_strap)
        px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=14.1)
        tone = np.float32(0.18) + np.float32(0.32) * wn
        canvas.occ[g_sl][m_strap] = True
        canvas.mat[g_sl][m_strap] = np.uint8(MAT_LEATHER)
        canvas.part[g_sl][m_strap] = np.uint8(PART_TUNIC)
        canvas.rgb[g_sl][m_strap] = sample_ramp(RAMP_DARK_LEATHER, tone)

    # Crisp Iron Harness Buckle & Rivets on front chest straps
    d_metal = sd_rounded_box(ux, uy, uz, -5.5, -21.2, 194.0, 3.4, 1.8, 3.6, r=0.5)
    for rx_p, ry_p, rz_p in (
        (-13.5, -18.4, 206.0),
        (  2.0, -21.2, 181.0),
        ( 10.5, -21.0, 168.0),
        ( 11.5, -19.0, 203.0),
        (-10.5, -20.8, 169.0),
    ):
        d_metal = np.minimum(d_metal, sd_ellipsoid(ux, uy, uz, rx_p, ry_p, rz_p, 1.4, 1.4, 1.4))
    m_metal = d_metal <= np.float32(0.0)
    if np.any(m_metal):
        canvas.occ[g_sl][m_metal] = True
        canvas.mat[g_sl][m_metal] = np.uint8(MAT_STEEL)
        canvas.part[g_sl][m_metal] = np.uint8(PART_TUNIC)
        canvas.rgb[g_sl][m_metal] = sample_ramp(RAMP_IRON, np.float32(0.76))


def _sculpt_archer_ragged_coat_tails(canvas: VoxelCanvas, rig: dict) -> None:
    """Sculpt ragged weathered olive-slate split coat-tails + crimson-rust waist cloth accent (Z = 74..150)."""
    sl, x, y, z = canvas.bbox_slice(-36.0, 36.0, -26.0, 28.0, 72.0, 152.0)
    if sl is None:
        return

    ax = np.abs(x)
    # Tapered flaring skirt cone centered on pelvis (Z = 150 down to Z = 76)
    t_down = np.clip((np.float32(149.0) - z) * np.float32(1.0 / 73.0), np.float32(0.0), np.float32(1.0))
    rx_out = np.float32(25.8) + np.float32(7.6) * t_down
    ry_out = np.float32(17.5) + np.float32(6.5) * t_down
    phi = np.arctan2(x, -y)

    # Organic cloth billow wave around circumference
    wave = (
        np.float32(1.25) * np.sin(phi * np.float32(5.0) + np.float32(0.4))
        + np.float32(0.85) * np.cos(phi * np.float32(9.0) - t_down * np.float32(1.6))
    ) * t_down
    r_el = np.sqrt((x / rx_out) ** 2 + (y / ry_out) ** 2)
    r_mid = np.float32(1.0) + wave * np.float32(0.032)
    # Shell thickness ~3.2 voxels
    d_shell = np.abs(r_el - r_mid) * np.minimum(rx_out, ry_out) - np.float32(1.75)

    # Ragged frayed uneven bottom hem (longer on outer sides & back, higher & split at front)
    fray = (
        np.float32(7.5) * np.sin(phi * np.float32(7.0) + np.float32(1.1))
        + np.float32(4.8) * np.cos(phi * np.float32(13.0) - np.float32(0.5))
        + np.float32(2.8) * np.sin(phi * np.float32(19.0))
    )
    z_bot = np.float32(84.0) + fray
    d_skirt = smax(d_shell, np.maximum(z_bot - z, z - np.float32(150.0)), 0.35)

    # Crisp inverted-V front center split so legs/boots + crimson-rust center cloth read sharply!
    front_split_w = np.float32(5.5) + np.float32(12.5) * t_down
    d_front_cut = np.maximum(ax - front_split_w, y + np.float32(3.0))
    d_skirt = smax(d_skirt, -d_front_cut, 0.5)

    # Subtle narrow back tail split (|x| < 2.2..6.5 for y > 8)
    back_split_w = np.float32(1.8) + np.float32(5.0) * t_down
    d_back_cut = np.maximum(ax - back_split_w, np.float32(6.0) - y)
    d_skirt = smax(d_skirt, -d_back_cut, 0.5)

    # Keep clear of arms (|x| <= 33)
    m_skirt = (d_skirt <= np.float32(0.0)) & (ax <= np.float32(33.5))
    if np.any(m_skirt):
        ix, iy, iz = np.where(m_skirt)
        px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
        p_phi = np.arctan2(px, -py)
        p_fray = (
            np.float32(7.5) * np.sin(p_phi * np.float32(7.0) + np.float32(1.1))
            + np.float32(4.8) * np.cos(p_phi * np.float32(13.0) - np.float32(0.5))
            + np.float32(2.8) * np.sin(p_phi * np.float32(19.0))
        )
        p_zbot = np.float32(84.0) + p_fray
        wn = weathering_noise(px, py, pz, seed=21.7)
        folds = np.float32(0.5) + np.float32(0.5) * np.sin(p_phi * np.float32(5.0) + np.float32(0.4))
        tone = np.float32(0.24) + np.float32(0.32) * folds + np.float32(0.28) * wn

        col = sample_ramp(RAMP_OLIVE_SLATE, tone)
        # Lighter worn woven trim near front split edges & bottom ragged hem
        p_tdown = np.clip((np.float32(149.0) - pz) * np.float32(1.0 / 73.0), np.float32(0.0), np.float32(1.0))
        p_fsplit = np.float32(5.5) + np.float32(12.5) * p_tdown
        near_front_edge = (py < np.float32(-6.0)) & (np.abs(np.abs(px) - p_fsplit) < np.float32(2.6))
        near_bot = (pz - p_zbot) < np.float32(3.0)
        is_trim = near_front_edge | near_bot
        if np.any(is_trim):
            col[is_trim] = sample_ramp(RAMP_OLIVE_TRIM, tone[is_trim])

        canvas.occ[sl][ix, iy, iz] = True
        canvas.mat[sl][ix, iy, iz] = np.uint8(MAT_CLOTH)
        canvas.part[sl][ix, iy, iz] = np.uint8(PART_SKIRT)
        canvas.rgb[sl][ix, iy, iz] = col

    # Small Crimson-Rust Waist Cloth Flap Accent tucked neatly at front center-hip (Z = 104..148)
    d_rust = sd_rotated_ellipsoid(x, y, z, 0.5, -18.5, 130.0, 8.2, 3.0, 21.0, rot=(-5.0, 0.0, 0.0))
    # Jagged tapered triangular bottom point
    z_rust_bot = np.float32(107.0) + np.float32(1.6) * ax + np.float32(2.4) * np.sin(x * np.float32(0.75))
    d_rust = smax(d_rust, np.maximum(z_rust_bot - z, z - np.float32(148.0)), 0.35)
    d_rust = smax(d_rust, y + np.float32(14.5), 0.5)
    m_rust = d_rust <= np.float32(0.0)
    if np.any(m_rust):
        ix, iy, iz = np.where(m_rust)
        px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=25.0)
        fold_r = np.float32(0.5) + np.float32(0.5) * np.sin(px * np.float32(0.55) + pz * np.float32(0.12))
        tone = np.float32(0.28) + np.float32(0.36) * fold_r + np.float32(0.24) * wn
        canvas.occ[sl][m_rust] = True
        canvas.mat[sl][m_rust] = np.uint8(MAT_CLOTH)
        canvas.part[sl][m_rust] = np.uint8(PART_SKIRT)
        canvas.rgb[sl][m_rust] = sample_ramp(RAMP_RUST_ACCENT, tone)


def _sculpt_archer_back_quiver(canvas: VoxelCanvas) -> None:
    """Sculpt diagonal weathered leather back quiver WITH 6 fletched wooden arrows.

    Slung from upper-right back shoulder (-16, +24, 222) down to lower-left back hip (+14, +24, 144).
    Fletched arrow feathers fan crisply above right shoulder (Z = 224..252) so they read clearly
    in Front 3/4, Back 3/4, and Isometric SE views! (Quiver IS clothing/gear, NOT a held weapon.)
    """
    sl, x, y, z = canvas.bbox_slice(-38.0, 28.0, 10.0, 44.0, 136.0, 260.0)
    if sl is None:
        return

    # Quiver tube axis: bottom (+13.5, +24.5, 144.0) -> mouth (-19.0, +22.0, 226.0)
    p_bot = np.array([13.5, 24.5, 144.0], dtype=np.float32)
    p_top = np.array([-19.0, 22.0, 226.0], dtype=np.float32)
    axis = p_top - p_bot
    axis_len = float(np.linalg.norm(axis))
    u_ax = axis / np.float32(axis_len)

    # Tapered leather quiver body
    d_q_outer = sd_tapered_capsule(
        x, y, z,
        float(p_bot[0]), float(p_bot[1]), float(p_bot[2]),
        float(p_top[0]), float(p_top[1]), float(p_top[2]),
        5.8, 7.6,
    )
    # Slice mouth cleanly perpendicular to quiver axis at t = 1.0
    proj = (x - p_bot[0]) * u_ax[0] + (y - p_bot[1]) * u_ax[1] + (z - p_bot[2]) * u_ax[2]
    d_q_body = smax(d_q_outer, proj - np.float32(axis_len), 0.35)
    # Hollow mouth recess (top 8 voxels) so arrows visibly emerge from inside the quiver!
    d_q_hollow = sd_tapered_capsule(
        x, y, z,
        float(p_bot[0] + u_ax[0] * (axis_len - 10.0)),
        float(p_bot[1] + u_ax[1] * (axis_len - 10.0)),
        float(p_bot[2] + u_ax[2] * (axis_len - 10.0)),
        float(p_top[0] + u_ax[0] * 4.0),
        float(p_top[1] + u_ax[1] * 4.0),
        float(p_top[2] + u_ax[2] * 4.0),
        5.2, 5.6,
    )
    d_q_body = smax(d_q_body, -d_q_hollow, 0.25)

    # Raised leather rim collar at mouth + 2 leather cinch rings along tube
    d_rings = np.full_like(d_q_body, np.float32(1e4))
    for t_ring, half_w, rad_add in ((0.96, 2.4, 1.15), (0.64, 2.0, 1.05), (0.28, 2.0, 1.05)):
        c_pt = p_bot + u_ax * np.float32(t_ring * axis_len)
        rad_r = 5.8 + (7.6 - 5.8) * t_ring + rad_add
        d_r = sd_capsule(
            x, y, z,
            float(c_pt[0] - u_ax[0] * half_w), float(c_pt[1] - u_ax[1] * half_w), float(c_pt[2] - u_ax[2] * half_w),
            float(c_pt[0] + u_ax[0] * half_w), float(c_pt[1] + u_ax[1] * half_w), float(c_pt[2] + u_ax[2] * half_w),
            rad_r,
        )
        d_r = smax(d_r, np.abs(proj - np.float32(t_ring * axis_len)) - np.float32(half_w), 0.2)
        d_rings = np.minimum(d_rings, d_r)

    m_qbody = d_q_body <= np.float32(0.0)
    if np.any(m_qbody):
        ix, iy, iz = np.where(m_qbody)
        px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=31.0)
        tone = np.float32(0.28) + np.float32(0.32) * wn + np.float32(0.22) * np.clip((py - np.float32(20.0)) * np.float32(1.0 / 12.0), np.float32(0.0), np.float32(1.0))
        canvas.occ[sl][m_qbody] = True
        canvas.mat[sl][m_qbody] = np.uint8(MAT_LEATHER)
        canvas.part[sl][m_qbody] = np.uint8(PART_QUIVER)
        canvas.rgb[sl][m_qbody] = sample_ramp(RAMP_ARCHER_LEATHER, tone)

    m_qring = d_rings <= np.float32(0.0)
    if np.any(m_qring):
        ix, iy, iz = np.where(m_qring)
        px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=34.0)
        canvas.occ[sl][m_qring] = True
        canvas.mat[sl][m_qring] = np.uint8(MAT_LEATHER)
        canvas.part[sl][m_qring] = np.uint8(PART_QUIVER)
        canvas.rgb[sl][m_qring] = sample_ramp(RAMP_DARK_LEATHER, np.float32(0.22) + np.float32(0.30) * wn)

    # Iron rivets on quiver cinch bands
    d_qstud = np.full_like(d_q_body, np.float32(1e4))
    for t_ring in (0.96, 0.64, 0.28):
        c_pt = p_bot + u_ax * np.float32(t_ring * axis_len)
        rad_r = 5.8 + (7.6 - 5.8) * t_ring + 1.4
        d_qstud = np.minimum(d_qstud, sd_ellipsoid(x, y, z, float(c_pt[0]), float(c_pt[1] + rad_r), float(c_pt[2]), 1.2, 1.2, 1.2))
    m_qstud = d_qstud <= np.float32(0.0)
    if np.any(m_qstud):
        canvas.occ[sl][m_qstud] = True
        canvas.mat[sl][m_qstud] = np.uint8(MAT_STEEL)
        canvas.part[sl][m_qstud] = np.uint8(PART_QUIVER)
        canvas.rgb[sl][m_qstud] = sample_ramp(RAMP_IRON, np.float32(0.78))

    # 6 Fletched Wooden Arrows fanning crisply out of the quiver mouth (Z = 216..252)
    # Positioned slightly splayed so every arrow shaft & cream/rust feather vane reads unmistakably!
    arrow_specs = (
        # (dx_mouth, dy_mouth, dx_tip, dy_tip, length)
        (-2.2, -2.0, -10.5, -3.5, 28.0),
        ( 0.6, -2.4,  -6.5, -5.0, 30.0),
        ( 2.8, -1.2,  -2.8, -2.2, 27.0),
        (-2.6,  1.6, -12.8,  4.2, 29.5),
        ( 0.2,  2.2,  -8.5,  5.5, 31.0),
        ( 2.6,  1.8,  -4.2,  4.8, 26.5),
    )
    for dxm, dym, dxt, dyt, alen in arrow_specs:
        a0 = np.array([p_top[0] + dxm - u_ax[0] * 6.0, p_top[1] + dym - u_ax[1] * 6.0, p_top[2] - u_ax[2] * 6.0], dtype=np.float32)
        a1 = np.array([p_top[0] + dxt, p_top[1] + dyt, p_top[2] + alen * 0.90], dtype=np.float32)

        # Crisp wooden arrow shaft (radius 1.05v)
        d_shaft = sd_capsule(x, y, z, float(a0[0]), float(a0[1]), float(a0[2]), float(a1[0]), float(a1[1]), float(a1[2]), 1.05)
        m_sh = d_shaft <= np.float32(0.0)
        if np.any(m_sh):
            canvas.occ[sl][m_sh] = True
            canvas.mat[sl][m_sh] = np.uint8(MAT_LEATHER)
            canvas.part[sl][m_sh] = np.uint8(PART_QUIVER)
            canvas.rgb[sl][m_sh] = sample_ramp(RAMP_ARROW_WOOD, np.float32(0.62))

        # Cream/ivory & rust-accented feathered fletching vanes near arrow nock (top 11 voxels)
        v_dir = a1 - a0
        v_dir = v_dir / np.float32(max(float(np.linalg.norm(v_dir)), 1e-5))
        f_mid = a1 - v_dir * np.float32(6.5)
        d_vane_a = sd_rotated_ellipsoid(
            x, y, z, float(f_mid[0]), float(f_mid[1]), float(f_mid[2]),
            3.2, 1.0, 6.2, rot=(0.0, 20.0, 20.0),
        )
        d_vane_b = sd_rotated_ellipsoid(
            x, y, z, float(f_mid[0]), float(f_mid[1]), float(f_mid[2]),
            1.0, 3.2, 6.2, rot=(0.0, 20.0, 20.0),
        )
        d_fletch = np.minimum(d_vane_a, d_vane_b)
        m_fl = (d_fletch <= np.float32(0.0)) & (~m_sh)
        if np.any(m_fl):
            ix, iy, iz = np.where(m_fl)
            pz = z[0, 0, iz]
            # Subtle rust stripe at base of cream fletching
            is_rust_band = pz < np.float32(float(f_mid[2]) - 2.6)
            col = sample_ramp(RAMP_FLETCH_CREAM, np.clip((pz - np.float32(float(f_mid[2]) - 5.0)) * np.float32(1.0 / 11.0), np.float32(0.2), np.float32(1.0)))
            if np.any(is_rust_band):
                col[is_rust_band] = sample_ramp(RAMP_RUST_ACCENT, np.float32(0.65))
            canvas.occ[sl][ix, iy, iz] = True
            canvas.mat[sl][ix, iy, iz] = np.uint8(MAT_CLOTH)
            canvas.part[sl][ix, iy, iz] = np.uint8(PART_QUIVER)
            canvas.rgb[sl][ix, iy, iz] = col


def build_bandit_archer(return_rig: bool = False):
    """Build complete Hero V6 Bandit Archer (weapon-free, with back quiver)."""
    canvas = VoxelCanvas.from_bounds(
        xmin=-76.0, xmax=76.0,
        ymin=-58.0, ymax=64.0,
        zmin=0.0, zmax=316.0,
    )

    rig = sculpt_male_body(canvas, underwear=False, return_sdfs=True)
    sculpt_male_head_and_hair(canvas)

    # Layer strictly from inside out on canonical Hero V6 Male base
    sculpt_bandit_trousers(canvas, rig, RAMP_ARCHER_DARK, seed=1.1)
    sculpt_bandit_boots_and_knees(
        canvas, rig,
        boot_ramp=RAMP_ARCHER_LEATHER,
        cuff_ramp=RAMP_WORN_LEATHER,
        knee_ramp=RAMP_DARK_LEATHER,
        metal_ramp=RAMP_IRON,
        metal_mat=MAT_STEEL,
        seed=2.2,
    )
    _sculpt_archer_torso_and_harness(canvas, rig)
    _sculpt_archer_ragged_coat_tails(canvas, rig)
    sculpt_bandit_belt_and_pouches(
        canvas, rig,
        belt_ramp=RAMP_DARK_LEATHER,
        pouch_ramp=RAMP_WORN_LEATHER,
        buckle_ramp=RAMP_IRON,
        buckle_mat=MAT_STEEL,
        buckle_scale=1.0,
        z_center=152.0,
        seed=3.3,
    )
    sculpt_bandit_sleeves_bracers_gloves(
        canvas, rig,
        sleeve_ramp=RAMP_ARCHER_DARK,
        bracer_ramp=RAMP_ARCHER_LEATHER,
        glove_ramp=RAMP_DARK_LEATHER,
        metal_ramp=RAMP_IRON,
        metal_mat=MAT_STEEL,
        fingerless=True,
        sleeve_mat=MAT_CLOTH,
        seed=4.4,
    )
    sculpt_layered_pauldrons(
        canvas, rig,
        leather_ramp=RAMP_ARCHER_LEATHER,
        trim_ramp=RAMP_DARK_LEATHER,
        metal_ramp=RAMP_IRON,
        trim_mat=MAT_LEATHER,
        metal_mat=MAT_STEEL,
        scale=1.0,
        seed=5.5,
    )
    sculpt_bandit_hood_and_mask(
        canvas,
        hood_ramp=RAMP_OLIVE_SLATE,
        mask_ramp=RAMP_ARCHER_MASK,
        fray_amount=1.15,
        peak_back_shift=13.5,
        seed=6.6,
    )
    _sculpt_archer_back_quiver(canvas)

    # Protect crisp details during single-voxel spur cleanup
    _, _, gz = canvas.coords()
    protect = (
        (canvas.mat == MAT_EYE)
        | (canvas.mat == MAT_STEEL)
        | (canvas.mat == MAT_GOLD)
        | (canvas.part == PART_QUIVER)
        | (gz < 10.0)
        | ((gz >= 106.0) & (gz <= 132.0))
        | ((gz >= 224.0) & (gz <= 258.0))
    )
    canvas.clean(protect_mask=protect, passes=1)
    bake_stylized_shading(canvas)
    return (canvas, rig) if return_rig else canvas
