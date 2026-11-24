"""IdleRealm Meadow Neon V2 — Bandit Rogue (`bandit_rogue`) on Hero V6 Male Base.

Visual cues guided by A:/IdleRealm/reference_art/enemies/bandits_reference.jpg (Row 2):
- Deep dark charcoal-slate tattered hood & black cloth face mask (Hero V6 eyes gleaming underneath)
- Flowing jagged tattered dark charcoal-slate cloak/cape draping down the back
- Rich crimson/deep-red bunched neck scarf contrasting the dark hood & armor
- Dark charcoal-black reinforced leather jerkin with brass/bronze-trimmed layered pauldrons
- Diagonal leather chest straps, forearm bracers, silver waist belt buckle & utility pouches
- Jagged tattered charcoal & muted-burgundy waist skirt flaps over dark trousers
- Rugged brown buckled boots with knee guards
- Hands 100% EMPTY (zero daggers!)
"""

from __future__ import annotations

import numpy as np

from hero_v6.body_physique import sculpt_male_body
from hero_v6.head_hair import sculpt_male_head_and_hair
from hero_v6.sdf_core import (
    MAT_CLOTH,
    MAT_EYE,
    MAT_GOLD,
    MAT_LEATHER,
    MAT_STEEL,
    VoxelCanvas,
    bake_stylized_shading,
    sd_ellipsoid,
    sd_rotated_ellipsoid,
    sd_rounded_box,
    sd_tapered_capsule,
    smax,
    smin,
)
from bandit_common import (
    PART_CLOAK,
    PART_MASK,
    PART_SCARF,
    PART_SKIRT,
    PART_TUNIC,
    RAMP_BRONZE,
    RAMP_CHARCOAL_LEATHER,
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

# Bandit Rogue Curated Linear RGB Ramps (Shadow Charcoal + Crimson Scarf + Bronze Trim)
RAMP_ROGUE_SLATE = make_ramp("#171A20", "#292E37", "#3F4653", "#5A6373")
RAMP_ROGUE_MASK = make_ramp("#101216", "#1D2026", "#2D313A", "#414652")
RAMP_ROGUE_CRIMSON = make_ramp("#460D12", "#7E1920", "#B42730", "#DC434C")
RAMP_ROGUE_BURGUNDY = make_ramp("#351016", "#5E1D26", "#882C38", "#AD424F")
RAMP_ROGUE_TROUSERS = make_ramp("#15171B", "#23262D", "#343943", "#484E5B")


def _sculpt_rogue_jerkin_and_straps(canvas: VoxelCanvas, rig: dict) -> None:
    """Sculpt dark charcoal-black reinforced leather jerkin with diagonal chest straps & crimson accents."""
    sl_core, d_core = rig["sl_core"], rig["d_core"]
    cx, cy, cz = canvas.xs[sl_core[0]], canvas.ys[sl_core[1]], canvas.zs[sl_core[2]]

    sub, ux, uy, uz = local_slice(cx, cy, cz, -36.0, 36.0, -25.0, 25.0, 146.0, 226.0)
    if sub is None:
        return
    g_sl = global_slice(sl_core, sub)
    d_body = d_core[sub]
    ax = np.abs(ux)

    # Sleek fitted charcoal-black leather jerkin (Z = 148..221)
    d_torso_hull = sd_rounded_box(ux, uy, uz, 0.0, -0.8, 187.5, 26.2, 16.4, 29.0, r=6.8)
    d_jerkin = smin(d_body - np.float32(3.15), d_torso_hull, 2.2)
    d_jerkin = smax(d_jerkin, np.maximum(np.float32(148.0) - uz, uz - np.float32(221.0)), 0.45)

    # Subtle sculpted V-chevron armored leather rib plates on chest
    v_rib = np.float32(0.75) * np.maximum(
        np.cos((uz - np.float32(182.0) - ax * np.float32(0.45)) * np.float32(0.45)), np.float32(0.0)
    ) * (uy < np.float32(-11.0)).astype(np.float32) * (ax < np.float32(21.0)).astype(np.float32)
    d_jerkin = d_jerkin - v_rib

    m_jerk = d_jerkin <= np.float32(0.0)
    if np.any(m_jerk):
        ix, iy, iz = np.where(m_jerk)
        px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=41.2)
        chev = np.float32(0.5) + np.float32(0.5) * np.cos((pz - np.float32(182.0) - np.abs(px) * np.float32(0.45)) * np.float32(0.45))
        lift = np.clip((pz - np.float32(158.0)) * np.float32(1.0 / 56.0), np.float32(0.0), np.float32(1.0))
        tone = np.float32(0.24) + np.float32(0.32) * lift + np.float32(0.18) * chev + np.float32(0.24) * wn

        col = sample_ramp(RAMP_CHARCOAL_LEATHER, tone)
        # Subtle deep-crimson quilted inset stitching along upper-center chest V
        is_crimson_v = (
            (py < np.float32(-14.0))
            & (pz >= np.float32(184.0))
            & (pz <= np.float32(204.0))
            & (np.abs(np.abs(px) - (pz - np.float32(180.0)) * np.float32(0.58)) < np.float32(1.8))
        )
        if np.any(is_crimson_v):
            col[is_crimson_v] = sample_ramp(RAMP_ROGUE_CRIMSON, np.float32(0.55))

        canvas.occ[g_sl][ix, iy, iz] = True
        canvas.mat[g_sl][ix, iy, iz] = np.uint8(MAT_LEATHER)
        canvas.part[g_sl][ix, iy, iz] = np.uint8(PART_TUNIC)
        canvas.rgb[g_sl][ix, iy, iz] = col

    # Diagonal brown leather chest cross-straps with bronze buckles/rivets
    d_s1 = sd_tapered_capsule(ux, uy, uz, -18.5, -13.5, 213.0, 18.5, -18.2, 156.0, 3.0, 2.9)
    d_s2 = sd_tapered_capsule(ux, uy, uz,  18.5, -13.5, 213.0, -18.5, -18.2, 156.0, 3.0, 2.9)
    d_straps = np.minimum(d_s1, d_s2)
    d_straps = smax(d_straps, d_body - np.float32(6.4), 0.5)

    m_st = d_straps <= np.float32(0.0)
    if np.any(m_st):
        ix, iy, iz = np.where(m_st)
        px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=45.0)
        canvas.occ[g_sl][m_st] = True
        canvas.mat[g_sl][m_st] = np.uint8(MAT_LEATHER)
        canvas.part[g_sl][m_st] = np.uint8(PART_TUNIC)
        canvas.rgb[g_sl][m_st] = sample_ramp(RAMP_DARK_LEATHER, np.float32(0.32) + np.float32(0.32) * wn)

    # Center chest bronze cross-ring & strap studs
    d_brz = sd_rounded_box(ux, uy, uz, 0.0, -20.6, 184.5, 3.2, 1.5, 3.2, r=0.8)
    for rx_p, ry_p, rz_p in ((-11.5, -18.2, 202.0), (11.5, -18.2, 202.0), (-11.0, -20.0, 168.0), (11.0, -20.0, 168.0)):
        d_brz = np.minimum(d_brz, sd_ellipsoid(ux, uy, uz, rx_p, ry_p, rz_p, 1.2, 1.2, 1.2))
    m_brz = d_brz <= np.float32(0.0)
    if np.any(m_brz):
        canvas.occ[g_sl][m_brz] = True
        canvas.mat[g_sl][m_brz] = np.uint8(MAT_GOLD)
        canvas.part[g_sl][m_brz] = np.uint8(PART_TUNIC)
        canvas.rgb[g_sl][m_brz] = sample_ramp(RAMP_BRONZE, np.float32(0.74))


def _sculpt_rogue_crimson_neck_scarf(canvas: VoxelCanvas) -> None:
    """Sculpt thick bunched rich-crimson neck scarf contrasting the dark hood & armor (Z = 200..228)."""
    sl, x, y, z = canvas.bbox_slice(-26.0, 26.0, -24.0, 20.0, 196.0, 232.0)
    if sl is None:
        return

    # 3 stacked draped torus-like cloth folds hugging throat & dipping to a V over upper chest
    d_f1 = sd_ellipsoid(x, y, z, 0.0, -2.0, 221.5, 18.8, 16.4, 5.8)
    d_f2 = sd_rotated_ellipsoid(x, y, z, 0.0, -3.8, 215.0, 20.6, 17.5, 6.4, rot=(10.0, 0.0, 0.0))
    d_f3 = sd_rotated_ellipsoid(x, y, z, 0.0, -10.2, 208.0, 15.8, 11.4, 8.6, rot=(18.0, 0.0, 0.0))
    # Front draped scarf V-bib tongue resting cleanly over sternum
    d_bib = sd_rotated_ellipsoid(x, y, z, 0.5, -17.6, 203.5, 9.6, 4.6, 9.2, rot=(8.0, 0.0, 0.0))
    d_sc = smin(d_f1, smin(d_f2, smin(d_f3, d_bib, 2.0), 2.2), 2.0)

    # Sculpted bunched cloth wrinkle ribs wrapping diagonally around neck
    wrinkle = np.float32(1.15) * np.sin((z - np.float32(214.0)) * np.float32(0.85) + x * np.float32(0.18))
    d_sc = d_sc - wrinkle
    d_sc = smax(d_sc, z - np.float32(226.5), 0.5)
    d_sc = smax(d_sc, np.float32(197.5) - z, 0.5)

    m_sc = (d_sc <= np.float32(0.0)) & (canvas.part[sl] != np.uint8(PART_MASK))
    if not np.any(m_sc):
        return

    ix, iy, iz = np.where(m_sc)
    px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
    wn = weathering_noise(px, py, pz, seed=51.0)
    fold_c = np.float32(0.5) + np.float32(0.5) * np.sin((pz - np.float32(214.0)) * np.float32(0.85) + px * np.float32(0.18))
    front_hi = np.clip((-py - np.float32(6.0)) * np.float32(1.0 / 16.0), np.float32(0.0), np.float32(1.0))
    tone = np.float32(0.22) + np.float32(0.38) * fold_c + np.float32(0.26) * front_hi + np.float32(0.14) * wn

    canvas.occ[sl][m_sc] = True
    canvas.mat[sl][m_sc] = np.uint8(MAT_CLOTH)
    canvas.part[sl][m_sc] = np.uint8(PART_SCARF)
    canvas.rgb[sl][m_sc] = sample_ramp(RAMP_ROGUE_CRIMSON, tone)


def _sculpt_rogue_tattered_skirt(canvas: VoxelCanvas) -> None:
    """Sculpt jagged tattered dark charcoal outer skirt flaps + muted-burgundy front loincloth (Z = 68..150)."""
    sl, x, y, z = canvas.bbox_slice(-36.0, 36.0, -26.0, 28.0, 66.0, 152.0)
    if sl is None:
        return

    ax = np.abs(x)
    t_down = np.clip((np.float32(149.0) - z) * np.float32(1.0 / 81.0), np.float32(0.0), np.float32(1.0))
    rx_out = np.float32(25.6) + np.float32(8.2) * t_down
    ry_out = np.float32(17.4) + np.float32(7.0) * t_down
    phi = np.arctan2(x, -y)

    wave = (
        np.float32(1.5) * np.sin(phi * np.float32(6.0) - np.float32(0.6))
        + np.float32(1.0) * np.cos(phi * np.float32(10.0) + t_down * np.float32(2.0))
    ) * t_down
    r_el = np.sqrt((x / rx_out) ** 2 + (y / ry_out) ** 2)
    d_shell = np.abs(r_el - (np.float32(1.0) + wave * np.float32(0.032))) * np.minimum(rx_out, ry_out) - np.float32(1.75)

    # Dramatic sharp jagged torn hem spikes (deeper tatters than Archer!)
    tatter = (
        np.float32(11.0) * np.sin(phi * np.float32(6.0) + np.float32(0.4))
        + np.float32(6.5) * np.cos(phi * np.float32(11.0) - np.float32(1.2))
        + np.float32(4.0) * np.sin(phi * np.float32(17.0) + np.float32(0.9))
    )
    z_bot = np.float32(82.0) + tatter
    d_skirt = smax(d_shell, np.maximum(z_bot - z, z - np.float32(150.0)), 0.35)

    # Front center opening framing the burgundy loincloth flap
    front_gap = np.float32(7.5) + np.float32(9.5) * t_down
    d_fcut = np.maximum(ax - front_gap, y + np.float32(3.0))
    d_skirt = smax(d_skirt, -d_fcut, 0.5)

    m_skirt = (d_skirt <= np.float32(0.0)) & (ax <= np.float32(33.5))
    if np.any(m_skirt):
        ix, iy, iz = np.where(m_skirt)
        px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
        p_phi = np.arctan2(px, -py)
        wn = weathering_noise(px, py, pz, seed=57.2)
        folds = np.float32(0.5) + np.float32(0.5) * np.sin(p_phi * np.float32(6.0) - np.float32(0.6))
        tone = np.float32(0.20) + np.float32(0.36) * folds + np.float32(0.28) * wn
        canvas.occ[sl][m_skirt] = True
        canvas.mat[sl][m_skirt] = np.uint8(MAT_CLOTH)
        canvas.part[sl][m_skirt] = np.uint8(PART_SKIRT)
        canvas.rgb[sl][m_skirt] = sample_ramp(RAMP_ROGUE_SLATE, tone)

    # Muted-Burgundy Jagged Front Loincloth Flap (Z = 88..148)
    d_burg = sd_rotated_ellipsoid(x, y, z, 0.0, -18.8, 122.0, 10.6, 3.2, 29.0, rot=(-6.0, 0.0, 0.0))
    z_burg_bot = (
        np.float32(90.0)
        + np.float32(1.9) * ax
        + np.float32(4.5) * np.sin(x * np.float32(0.68) + np.float32(0.5))
    )
    d_burg = smax(d_burg, np.maximum(z_burg_bot - z, z - np.float32(148.0)), 0.35)
    d_burg = smax(d_burg, y + np.float32(14.5), 0.5)
    m_burg = d_burg <= np.float32(0.0)
    if np.any(m_burg):
        ix, iy, iz = np.where(m_burg)
        px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=61.4)
        fold_b = np.float32(0.5) + np.float32(0.5) * np.sin(px * np.float32(0.52) - pz * np.float32(0.08))
        tone = np.float32(0.24) + np.float32(0.38) * fold_b + np.float32(0.24) * wn
        canvas.occ[sl][m_burg] = True
        canvas.mat[sl][m_burg] = np.uint8(MAT_CLOTH)
        canvas.part[sl][m_burg] = np.uint8(PART_SKIRT)
        canvas.rgb[sl][m_burg] = sample_ramp(RAMP_ROGUE_BURGUNDY, tone)


def _sculpt_rogue_tattered_cloak(canvas: VoxelCanvas) -> None:
    """Sculpt flowing jagged tattered dark charcoal-slate back cloak/cape (Z = 66..226, Y = +13..+38)."""
    sl, x, y, z = canvas.bbox_slice(-38.0, 38.0, 10.0, 44.0, 62.0, 228.0)
    if sl is None:
        return

    # Vertical progress t = 0 at shoulders (Z=222) -> t = 1 at bottom tatters (Z=66)
    t = np.clip((np.float32(222.0) - z) * np.float32(1.0 / 156.0), np.float32(0.0), np.float32(1.0))

    # Half-width sweeps smoothly from shoulders (~29v) flaring dramatically to ~36v across back
    half_w = np.float32(28.5) + np.float32(8.0) * np.sin(t * np.float32(2.35)) - np.float32(3.5) * (t * t)
    # Slight asymmetric drift toward +X for dynamic windswept silhouette
    x_center = np.float32(3.5) * (t * t)
    dx = x - x_center
    u = dx / np.maximum(half_w, np.float32(4.0))

    # Cloak center surface curves back gently away from upper back/hips (+Y = 16 -> 32)
    # with bold deep vertical billowing pleats across the back!
    billow = (
        np.float32(3.2) * np.cos(u * np.float32(3.14159 * 2.5) + np.float32(0.3))
        + np.float32(1.8) * np.sin(u * np.float32(3.14159 * 4.5) - t * np.float32(1.4))
    ) * (np.float32(0.25) + np.float32(0.75) * t)
    # Gently wrap outer cloak edges forward around shoulders/sides
    edge_wrap = np.float32(6.5) * (u * u) * (np.float32(1.0) - np.float32(0.55) * t)
    y_surf = np.float32(17.5) + np.float32(13.5) * np.power(t, np.float32(0.85)) + billow - edge_wrap

    # Cloak wall thickness ~3.2 voxels
    d_thick = np.abs(y - y_surf) - np.float32(1.65)
    # Lateral width boundary with gentle torn side notches
    side_fray = np.float32(2.2) * np.sin(z * np.float32(0.16) + np.sign(dx) * np.float32(1.1)) * t
    d_lat = np.abs(dx) - (half_w + side_fray)

    # Dramatic asymmetric jagged torn bottom hem (sharp hanging tatters & V-cuts!)
    z_bot = (
        np.float32(76.0)
        + np.float32(15.0) * (u * u)
        + np.float32(11.5) * np.sin(u * np.float32(9.2) + np.float32(0.6))
        + np.float32(6.5) * np.cos(u * np.float32(15.5) - np.float32(0.4))
    )
    d_vert = np.maximum(z_bot - z, z - np.float32(224.0))

    d_cloak = smax(d_thick, smax(d_lat, d_vert, 0.8), 0.5)
    # Keep cleanly behind torso core so cloak never clips through front chest
    d_cloak = smax(d_cloak, np.float32(13.0) - y, 0.6)

    m_cloak = d_cloak <= np.float32(0.0)
    if not np.any(m_cloak):
        return

    ix, iy, iz = np.where(m_cloak)
    px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
    pt = np.clip((np.float32(222.0) - pz) * np.float32(1.0 / 156.0), np.float32(0.0), np.float32(1.0))
    phw = np.float32(28.5) + np.float32(8.0) * np.sin(pt * np.float32(2.35)) - np.float32(3.5) * (pt * pt)
    pu = (px - np.float32(3.5) * (pt * pt)) / np.maximum(phw, np.float32(4.0))

    # Rich shadow troughs vs softly lit billow crests across the cape folds!
    crest = np.float32(0.5) + np.float32(0.5) * np.cos(pu * np.float32(3.14159 * 2.5) + np.float32(0.3))
    wn = weathering_noise(px, py, pz, seed=67.3)
    top_lift = np.float32(1.0) - np.float32(0.35) * pt
    tone = np.float32(0.14) + np.float32(0.46) * crest * top_lift + np.float32(0.24) * wn

    canvas.occ[sl][m_cloak] = True
    canvas.mat[sl][m_cloak] = np.uint8(MAT_CLOTH)
    canvas.part[sl][m_cloak] = np.uint8(PART_CLOAK)
    canvas.rgb[sl][m_cloak] = sample_ramp(RAMP_ROGUE_SLATE, tone)


def build_bandit_rogue() -> VoxelCanvas:
    """Build complete Hero V6 Bandit Rogue (weapon-free, tattered cloak, crimson neck scarf)."""
    canvas = VoxelCanvas.from_bounds(
        xmin=-76.0, xmax=76.0,
        ymin=-58.0, ymax=64.0,
        zmin=0.0, zmax=316.0,
    )

    rig = sculpt_male_body(canvas, underwear=False, return_sdfs=True)
    sculpt_male_head_and_hair(canvas)

    sculpt_bandit_trousers(canvas, rig, RAMP_ROGUE_TROUSERS, seed=11.1)
    sculpt_bandit_boots_and_knees(
        canvas, rig,
        boot_ramp=RAMP_WORN_LEATHER,
        cuff_ramp=RAMP_DARK_LEATHER,
        knee_ramp=RAMP_CHARCOAL_LEATHER,
        metal_ramp=RAMP_BRONZE,
        metal_mat=MAT_GOLD,
        seed=12.2,
    )
    _sculpt_rogue_jerkin_and_straps(canvas, rig)
    _sculpt_rogue_tattered_skirt(canvas)
    sculpt_bandit_belt_and_pouches(
        canvas, rig,
        belt_ramp=RAMP_DARK_LEATHER,
        pouch_ramp=RAMP_WORN_LEATHER,
        buckle_ramp=RAMP_IRON,
        buckle_mat=MAT_STEEL,
        buckle_scale=1.05,
        z_center=152.0,
        seed=13.3,
    )
    sculpt_bandit_sleeves_bracers_gloves(
        canvas, rig,
        sleeve_ramp=RAMP_ROGUE_SLATE,
        bracer_ramp=RAMP_WORN_LEATHER,
        glove_ramp=RAMP_DARK_LEATHER,
        metal_ramp=RAMP_BRONZE,
        metal_mat=MAT_GOLD,
        fingerless=True,
        sleeve_mat=MAT_CLOTH,
        seed=14.4,
    )
    _sculpt_rogue_tattered_cloak(canvas)
    sculpt_layered_pauldrons(
        canvas, rig,
        leather_ramp=RAMP_DARK_LEATHER,
        trim_ramp=RAMP_BRONZE,
        metal_ramp=RAMP_BRONZE,
        trim_mat=MAT_GOLD,
        metal_mat=MAT_GOLD,
        scale=1.02,
        seed=15.5,
    )
    sculpt_bandit_hood_and_mask(
        canvas,
        hood_ramp=RAMP_ROGUE_SLATE,
        mask_ramp=RAMP_ROGUE_MASK,
        fray_amount=1.45,
        peak_back_shift=15.5,
        seed=16.6,
    )
    # Crimson scarf sculpted last over cowl front so its rich bunched red folds pop boldly!
    _sculpt_rogue_crimson_neck_scarf(canvas)

    _, _, gz = canvas.coords()
    protect = (
        (canvas.mat == MAT_EYE)
        | (canvas.mat == MAT_STEEL)
        | (canvas.mat == MAT_GOLD)
        | (canvas.part == PART_CLOAK)
        | (canvas.part == PART_SCARF)
        | (gz < 10.0)
        | ((gz >= 106.0) & (gz <= 132.0))
        | ((gz >= 224.0) & (gz <= 258.0))
    )
    canvas.clean(protect_mask=protect, passes=1)
    bake_stylized_shading(canvas)
    return canvas
