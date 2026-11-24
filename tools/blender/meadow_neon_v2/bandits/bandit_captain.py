"""IdleRealm Meadow Neon V2 — Bandit Captain V2 (`bandit_captain`) Dark-Medieval Outlaw Warlord.

Built cleanly on Hero V6 Male Base (300-voxel canonical contract, VOX_SIZE=0.0055u).
Grounded gritty dark-medieval outlaw warlord matching Bandit Archer's world (ZERO pirate vibes!):
- Headgear: Weathered blackened-iron riveted outlaw skullcap / nasal-brow raider helm with
  riveted iron spangen straps & studded leather ear/neck guards (NO wide brim, NO feathers!).
- Face: NO lower-face mask — rugged bearded Hero V6 male face clearly visible under iron brow.
- Shoulders: Heavy shaggy grey-brown wolf-pelt fur mantle draped over broad blackened-iron
  & riveted leather shingled pauldrons.
- Torso: Dark charcoal-slate & muted weathered oxblood-brown battered brigandine surcoat with
  hammered blackened-iron studs, dark cross-chest leather baldric straps, faded burgundy neck wrap.
- Lower: Heavy leather war-belt with battered iron rectangular buckle & pouches, split
  dark-charcoal/weathered-brown reinforced skirt tassets, blackened-iron plated knee cops,
  dark trousers & heavy strapped leather war boots.
- Hands: 100% EMPTY (zero sword, zero scabbard — in-game weapon layers stack at runtime).
"""

from __future__ import annotations

import math
import numpy as np

from hero_v6.body_physique import sculpt_male_body
from hero_v6.head_hair import PART_BROW, PART_EYE, PART_HAIR, PART_HEAD, sculpt_male_head_and_hair
from hero_v6.sdf_core import (
    MAT_CLOTH,
    MAT_EYE,
    MAT_HAIR,
    MAT_LEATHER,
    MAT_STEEL,
    VoxelCanvas,
    bake_stylized_shading,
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
    PART_BEARD,
    PART_FUR_MANTLE,
    PART_HAT,
    PART_KNEE_GUARD,
    PART_POUCH,
    PART_SCARF,
    PART_SKIRT,
    PART_TUNIC,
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
    sculpt_bandit_sleeves_bracers_gloves,
    sculpt_bandit_trousers,
    sculpt_layered_pauldrons,
    tuck_hair_for_headgear,
    weathering_noise,
)

# Dark-Medieval Outlaw Warlord Linear RGB Ramps (Gritty, Weathered, Cohesive with Archer)
RAMP_BLACKENED_IRON = make_ramp("#121418", "#242830", "#3E4550", "#646E7E")
RAMP_WARLORD_CHARCOAL = make_ramp("#15171B", "#252930", "#393E48", "#505663")
RAMP_OXBLOOD_RUST = make_ramp("#271110", "#471F1C", "#6A2F2A", "#8B433B")
RAMP_FADED_BURGUNDY = make_ramp("#2A0E13", "#4E1B22", "#722932", "#923C46")
RAMP_FUR_MANTLE = make_ramp("#26221E", "#4E463E", "#7B7267", "#AEA497")
RAMP_BEARD = make_ramp("#160D08", "#2B1910", "#462A1A", "#643E28")


def _sculpt_warlord_beard_and_mustache(canvas: VoxelCanvas) -> None:
    """Sculpt rugged dark-brown trimmed warlord beard & mustache on Hero V6 Male face (NO mask!)."""
    sl, x, y, z = canvas.bbox_slice(-22.0, 22.0, -23.0, 8.0, 219.0, 248.0)
    if sl is None:
        return

    ax = np.abs(x)

    # Full weathered warlord chin & jawline beard (slightly fuller than a neat goatee)
    d_chin_b = sd_rotated_ellipsoid(x, y, z, 0.0, -13.6, 227.2, 9.4, 6.6, 7.2, rot=(-8.0, 0.0, 0.0))
    d_goatee = sd_tapered_capsule(x, y, z, 0.0, -15.8, 229.8, 0.0, -17.0, 221.6, 5.6, 3.2)
    d_jaw_b = sd_tapered_capsule(ax, y, z, 15.8, -1.8, 244.5, 9.8, -9.2, 230.8, 3.8, 4.6)
    d_jaw_low = sd_tapered_capsule(ax, y, z, 11.4, -5.8, 233.2, 4.6, -14.2, 225.8, 4.4, 4.4)
    d_stache = sd_tapered_capsule(ax, y, z, 0.8, -18.5, 238.0, 8.6, -15.6, 235.2, 2.2, 1.8)

    d_beard = smin(d_chin_b, d_goatee, 2.0)
    d_beard = smin(d_beard, smin(d_jaw_b, d_jaw_low, 2.0), 2.2)
    d_beard = smin(d_beard, d_stache, 1.4)

    # Subtle mouth crease opening beneath mustache so grim expression reads clearly
    d_mouth_gap = sd_ellipsoid(x, y, z, 0.0, -18.4, 234.4, 3.4, 2.0, 1.0)
    d_beard = smax(d_beard, -d_mouth_gap, 0.4)
    d_beard = smax(d_beard, z - np.float32(246.0), 0.5)
    d_beard = smax(d_beard, np.float32(220.8) - z, 0.5)

    m_beard = (
        (d_beard <= np.float32(0.0))
        & (canvas.mat[sl] != np.uint8(MAT_EYE))
        & (canvas.part[sl] != np.uint8(PART_BROW))
    )
    if not np.any(m_beard):
        return

    ix, iy, iz = np.where(m_beard)
    px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
    strand = np.float32(0.5) + np.float32(0.5) * np.sin(px * np.float32(1.45) + py * np.float32(0.6))
    wn = weathering_noise(px, py, pz, seed=71.0)
    top_hi = np.clip((pz - np.float32(222.0)) * np.float32(1.0 / 18.0), np.float32(0.0), np.float32(1.0))
    tone = np.float32(0.18) + np.float32(0.32) * strand + np.float32(0.28) * top_hi + np.float32(0.18) * wn

    canvas.occ[sl][m_beard] = True
    canvas.mat[sl][m_beard] = np.uint8(MAT_HAIR)
    canvas.part[sl][m_beard] = np.uint8(PART_BEARD)
    canvas.rgb[sl][m_beard] = sample_ramp(RAMP_BEARD, tone)


def _sculpt_warlord_raider_helm(canvas: VoxelCanvas) -> None:
    """Sculpt weathered blackened-iron riveted outlaw skullcap / nasal-brow raider helm (Z = 232..288).

    NO wide pirate brim, NO feathers — pure gritty dark-medieval spangenhelm / raider skullcap
    with forged brow band, short nasal guard, riveted crown straps, and studded leather ear/neck flaps!
    """
    tuck_hair_for_headgear(canvas, mode="hat", hair_tint_ramp=RAMP_BEARD)

    sl, x, y, z = canvas.bbox_slice(-28.0, 28.0, -28.0, 28.0, 232.0, 294.0)
    if sl is None:
        return

    ax = np.abs(x)
    # 1. Forged Blackened-Iron Skullcap Dome (hugs cranium snugly, slight conical medieval peak at Z=285)
    d_dome = sd_ellipsoid(x, y, z, 0.0, 1.6, 261.0, 21.8, 22.8, 23.2)
    # Subtle medieval conical/spangen crest tapering cleanly above Z = 272
    t_top = np.clip((z - np.float32(270.0)) * np.float32(1.0 / 16.0), np.float32(0.0), np.float32(1.0))
    d_dome = d_dome + np.float32(0.22) * t_top * np.sqrt(x * x + (y - np.float32(1.6)) ** 2)
    # Lower rim edge sits right above eyebrows in front (Z ~ 256.5), sweeping lower at sides/nape (Z ~ 250)
    z_rim = np.float32(256.8) - np.float32(0.16) * np.clip(y + np.float32(16.0), np.float32(0.0), np.float32(36.0))
    d_dome = smax(d_dome, z_rim - z, 0.55)
    # Hollow underside above eyes so brows/face never clip
    d_inner = sd_ellipsoid(x, y, z, 0.0, 1.2, 256.5, 18.6, 19.6, 19.8)
    d_helm = smax(d_dome, -d_inner, 0.5)

    # 2. Raised Riveted Iron Brow Band + Crossed Spangen Crown Straps (+1.2v proud)
    d_brow_band = sd_ellipsoid(x, y, z, 0.0, 1.6, 259.5, 23.0, 24.0, 22.8)
    d_brow_band = smax(d_brow_band, np.maximum(z_rim - z, z - (z_rim + np.float32(5.2))), 0.25)
    d_brow_band = smax(d_brow_band, -d_inner, 0.4)

    # Front-to-back forged iron crest ridge strap (|x| <= 2.4) + side-to-side band (|y-1.6| <= 2.4)
    d_band_fb = smax(sd_ellipsoid(x, y, z, 0.0, 1.6, 261.0, 22.8, 23.8, 24.3), np.abs(x) - np.float32(2.3), 0.3)
    d_band_fb = smax(d_band_fb, z_rim - z, 0.4)
    d_band_lr = smax(sd_ellipsoid(x, y, z, 0.0, 1.6, 261.0, 22.8, 23.8, 24.1), np.abs(y - np.float32(1.6)) - np.float32(2.3), 0.3)
    d_band_lr = smax(d_band_lr, z_rim - z, 0.4)
    d_straps = np.minimum(d_brow_band, np.minimum(d_band_fb, d_band_lr))

    # 3. Bold Medieval Iron Nasal Guard dipping crisply over nose bridge (Z = 243.5..258.5, |x| <= 2.1)
    # Keeps Hero V6's blue eyes at |x| = 4.6..13.6 100% open and intense!
    d_nasal = sd_tapered_capsule(x, y, z, 0.0, -21.2, 258.5, 0.0, -20.8, 244.2, 2.2, 1.65)
    d_nasal = smax(d_nasal, np.float32(-22.2) - y, 0.35)
    d_nasal = smax(d_nasal, y + np.float32(18.2), 0.35)

    # 4. Short Weathered Riveted Dark Leather Side-Cheek & Nape Guard Flaps (Z = 234..256)
    # Covers ears & rear nape cleanly while leaving bearded jaw/face completely open!
    d_nape = sd_elliptic_capsule(x, y, z, 0.0, 10.5, 254.0, 0.0, 12.5, 236.0, 21.8, 12.2, 23.2, 13.5)
    d_nape = smax(d_nape, np.float32(0.0) - y, 1.2)
    d_nape = smax(d_nape, -sd_ellipsoid(x, y, z, 0.0, 1.5, 246.0, 18.2, 18.8, 18.0), 0.6)
    # Lateral ear-guard tabs hanging beside ears (|x| = 19..23, y = -3..+8, Z = 237..254)
    d_ear_flap = sd_rounded_box(ax, y, z, 21.4, 2.0, 245.5, 2.1, 6.2, 8.8, r=1.2)
    d_leather_flaps = smin(d_nape, d_ear_flap, 1.4)
    d_leather_flaps = smax(d_leather_flaps, np.maximum(np.float32(235.5) - z, z - np.float32(256.5)), 0.4)

    # Stamp leather ear/nape flaps first
    m_flap = (
        (d_leather_flaps <= np.float32(0.0))
        & (canvas.mat[sl] != np.uint8(MAT_EYE))
        & (canvas.part[sl] != np.uint8(PART_BEARD))
    )
    if np.any(m_flap):
        ix, iy, iz = np.where(m_flap)
        px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=112.0)
        canvas.occ[sl][m_flap] = True
        canvas.mat[sl][m_flap] = np.uint8(MAT_LEATHER)
        canvas.part[sl][m_flap] = np.uint8(PART_HAT)
        canvas.rgb[sl][m_flap] = sample_ramp(RAMP_DARK_LEATHER, np.float32(0.24) + np.float32(0.32) * wn)

    # Stamp forged blackened-iron skullcap dome
    m_helm = (
        (d_helm <= np.float32(0.0))
        & (canvas.mat[sl] != np.uint8(MAT_EYE))
        & (canvas.part[sl] != np.uint8(PART_BROW))
    )
    if np.any(m_helm):
        ix, iy, iz = np.where(m_helm)
        px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=115.4)
        # Subtle hammered-iron specular highlights & battle scratch lines
        scratch = np.exp(-((px - pz * np.float32(0.35) + np.float32(84.0)) * np.float32(0.75)) ** 2) * np.float32(0.28)
        dome_hi = np.clip((pz - np.float32(256.0)) * np.float32(1.0 / 28.0), np.float32(0.0), np.float32(1.0))
        tone = np.float32(0.18) + np.float32(0.38) * dome_hi + np.float32(0.24) * wn + scratch
        canvas.occ[sl][m_helm] = True
        canvas.mat[sl][m_helm] = np.uint8(MAT_STEEL)
        canvas.part[sl][m_helm] = np.uint8(PART_HAT)
        canvas.rgb[sl][m_helm] = sample_ramp(RAMP_BLACKENED_IRON, tone)

    # Stamp slightly brighter forged iron spangen straps, brow band & nasal guard
    m_straps = (
        ((d_straps <= np.float32(0.0)) | (d_nasal <= np.float32(0.0)))
        & (canvas.mat[sl] != np.uint8(MAT_EYE))
    )
    if np.any(m_straps):
        ix, iy, iz = np.where(m_straps)
        px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=119.0)
        tone = np.float32(0.45) + np.float32(0.32) * wn
        canvas.occ[sl][m_straps] = True
        canvas.mat[sl][m_straps] = np.uint8(MAT_STEEL)
        canvas.part[sl][m_straps] = np.uint8(PART_HAT)
        canvas.rgb[sl][m_straps] = sample_ramp(RAMP_BLACKENED_IRON, tone)

    # Crisp iron rivets around brow band & crown apex
    d_riv = np.full(x.shape[:1] + y.shape[1:2] + z.shape[2:], np.float32(1e4), dtype=np.float32)
    for ang_deg in range(0, 360, 45):
        rad = math.radians(ang_deg)
        rx_r = 22.8 * math.sin(rad)
        ry_r = 1.6 - 23.6 * math.cos(rad)
        rz_r = 259.2 - 0.14 * max(0.0, ry_r + 16.0)
        d_riv = np.minimum(d_riv, sd_ellipsoid(x, y, z, rx_r, ry_r, rz_r, 1.15, 1.15, 1.15))
    # Crown center iron boss rivet
    d_riv = np.minimum(d_riv, sd_ellipsoid(x, y, z, 0.0, 1.6, 284.8, 2.2, 2.2, 1.5))
    m_riv = d_riv <= np.float32(0.0)
    if np.any(m_riv):
        canvas.occ[sl][m_riv] = True
        canvas.mat[sl][m_riv] = np.uint8(MAT_STEEL)
        canvas.part[sl][m_riv] = np.uint8(PART_HAT)
        canvas.rgb[sl][m_riv] = sample_ramp(RAMP_IRON, np.float32(0.80))


def _sculpt_warlord_brigandine_and_baldrics(canvas: VoxelCanvas, rig: dict) -> None:
    """Sculpt battered dark-charcoal & muted oxblood-brown brigandine surcoat + iron studs + cross baldrics."""
    sl_core, d_core = rig["sl_core"], rig["d_core"]
    cx, cy, cz = canvas.xs[sl_core[0]], canvas.ys[sl_core[1]], canvas.zs[sl_core[2]]

    sub, ux, uy, uz = local_slice(cx, cy, cz, -36.0, 36.0, -25.0, 25.0, 146.0, 226.0)
    if sub is None:
        return
    g_sl = global_slice(sl_core, sub)
    d_body = d_core[sub]
    ax = np.abs(ux)

    # Heavy broad-shouldered Brigandine Cuirass / Surcoat (Z = 148..221)
    d_box = sd_rounded_box(ux, uy, uz, 0.0, -0.8, 188.0, 27.6, 17.2, 29.2, r=6.6)
    d_brig = smin(d_body - np.float32(3.65), d_box, 2.2)
    d_brig = smax(d_brig, np.maximum(np.float32(148.0) - uz, uz - np.float32(221.0)), 0.45)

    # Subtle horizontal riveted brigandine plate seams across torso
    plate_rib = np.float32(0.75) * np.maximum(
        np.cos((uz - np.float32(186.0)) * np.float32(0.46)), np.float32(0.0)
    ) * (ax < np.float32(24.0)).astype(np.float32)
    d_brig = d_brig - plate_rib

    m_brig = d_brig <= np.float32(0.0)
    if np.any(m_brig):
        ix, iy, iz = np.where(m_brig)
        px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=121.0)
        plate_s = np.float32(0.5) + np.float32(0.5) * np.cos((pz - np.float32(186.0)) * np.float32(0.46))
        lift = np.clip((pz - np.float32(156.0)) * np.float32(1.0 / 56.0), np.float32(0.0), np.float32(1.0))
        tone = np.float32(0.20) + np.float32(0.32) * lift + np.float32(0.18) * plate_s + np.float32(0.26) * wn

        # Dark charcoal-slate main brigandine front/back with muted weathered oxblood-brown side/under panels!
        is_oxblood = (np.abs(px) > np.float32(16.5)) | ((py > np.float32(9.0)) & (np.abs(px) < np.float32(12.0)))
        col = sample_ramp(RAMP_WARLORD_CHARCOAL, tone)
        mat_arr = np.full(len(ix), np.uint8(MAT_LEATHER), dtype=np.uint8)
        if np.any(is_oxblood):
            col[is_oxblood] = sample_ramp(RAMP_OXBLOOD_RUST, tone[is_oxblood])
            mat_arr[is_oxblood] = np.uint8(MAT_CLOTH)

        canvas.occ[g_sl][ix, iy, iz] = True
        canvas.mat[g_sl][ix, iy, iz] = mat_arr
        canvas.part[g_sl][ix, iy, iz] = np.uint8(PART_TUNIC)
        canvas.rgb[g_sl][ix, iy, iz] = col

    # Hammered Blackened-Iron Brigandine Studs in crisp medieval grid across front & back cuirass!
    d_studs = np.full_like(d_body, np.float32(1e4))
    for rz_s in (198.0, 187.5, 177.0, 166.5):
        for rx_s in (-14.0, -7.0, 0.0, 7.0, 14.0):
            # Front stud seated flush on chest plane
            fy = -20.0 if rz_s >= 186.0 else -19.2
            d_studs = np.minimum(d_studs, sd_ellipsoid(ux, uy, uz, rx_s, fy, rz_s, 1.15, 1.25, 1.15))
            # Back brigandine studs
            by = 19.6 if rz_s >= 186.0 else 18.8
            d_studs = np.minimum(d_studs, sd_ellipsoid(ux, uy, uz, rx_s, by, rz_s, 1.15, 1.25, 1.15))
    m_st = d_studs <= np.float32(0.0)
    if np.any(m_st):
        canvas.occ[g_sl][m_st] = True
        canvas.mat[g_sl][m_st] = np.uint8(MAT_STEEL)
        canvas.part[g_sl][m_st] = np.uint8(PART_TUNIC)
        canvas.rgb[g_sl][m_st] = sample_ramp(RAMP_IRON, np.float32(0.70))

    # Heavy Weathered Dark-Brown Cross-Chest Leather Baldrics (Front X + Heavy Back Diagonal Strap)
    d_b1_f = sd_tapered_capsule(ux, uy, uz, -18.5, -15.2, 214.0, 19.5, -19.8, 154.0, 4.0, 3.8)
    d_b2_f = sd_tapered_capsule(ux, uy, uz,  18.5, -15.2, 214.0, -19.5, -19.8, 154.0, 3.5, 3.5)
    d_b1_b = sd_tapered_capsule(ux, uy, uz,  18.0, 16.0, 214.0, -19.5, 18.8, 154.0, 4.4, 4.2)
    d_bald = np.minimum(np.minimum(d_b1_f, d_b2_f), d_b1_b)
    d_bald = smax(d_bald, d_body - np.float32(7.8), 0.5)

    m_bald = d_bald <= np.float32(0.0)
    if np.any(m_bald):
        ix, iy, iz = np.where(m_bald)
        px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=125.0)
        canvas.occ[g_sl][m_bald] = True
        canvas.mat[g_sl][m_bald] = np.uint8(MAT_LEATHER)
        canvas.part[g_sl][m_bald] = np.uint8(PART_TUNIC)
        canvas.rgb[g_sl][m_bald] = sample_ramp(RAMP_DARK_LEATHER, np.float32(0.24) + np.float32(0.32) * wn)

    # Heavy Battered Iron Chest Cross-Ring & Back Baldric Buckle + Back Satchel Pouch (ZERO sword/scabbard!)
    d_ring_out = sd_rounded_box(ux, uy, uz, 0.0, -21.6, 184.0, 3.8, 1.8, 3.8, r=0.8)
    d_ring_in = sd_rounded_box(ux, uy, uz, 0.0, -22.0, 184.0, 1.8, 2.4, 1.8, r=0.4)
    d_iron_acc = smax(d_ring_out, -d_ring_in, 0.15)
    d_bbk = sd_rounded_box(ux, uy, uz, 1.5, 21.0, 186.0, 3.6, 1.6, 3.6, r=0.5)
    d_iron_acc = np.minimum(d_iron_acc, d_bbk)
    m_iacc = d_iron_acc <= np.float32(0.0)
    if np.any(m_iacc):
        canvas.occ[g_sl][m_iacc] = True
        canvas.mat[g_sl][m_iacc] = np.uint8(MAT_STEEL)
        canvas.part[g_sl][m_iacc] = np.uint8(PART_TUNIC)
        canvas.rgb[g_sl][m_iacc] = sample_ramp(RAMP_IRON, np.float32(0.72))

    d_bpouch = sd_rounded_box(ux, uy, uz, -6.8, 21.2, 168.0, 5.6, 3.8, 6.6, r=1.4)
    m_bp = d_bpouch <= np.float32(0.0)
    if np.any(m_bp):
        ix, iy, iz = np.where(m_bp)
        px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=128.0)
        canvas.occ[g_sl][m_bp] = True
        canvas.mat[g_sl][m_bp] = np.uint8(MAT_LEATHER)
        canvas.part[g_sl][m_bp] = np.uint8(PART_POUCH)
        canvas.rgb[g_sl][m_bp] = sample_ramp(RAMP_WORN_LEATHER, np.float32(0.26) + np.float32(0.30) * wn)


def _sculpt_warlord_fur_mantle_and_neck_wrap(canvas: VoxelCanvas) -> None:
    """Sculpt muted faded-burgundy neck wrap + heavy shaggy grey-brown wolf-pelt mantle over iron pauldrons."""
    # 1. Dark Faded Burgundy Neck Wrap tucked beneath bearded chin (Z = 198..223)
    sl_s, xs, ys, zs = canvas.bbox_slice(-22.0, 22.0, -24.0, 14.0, 196.0, 226.0)
    if sl_s is not None:
        d_s1 = sd_ellipsoid(xs, ys, zs, 0.0, -4.0, 217.5, 15.2, 13.8, 5.6)
        d_s2 = sd_rotated_ellipsoid(xs, ys, zs, 0.0, -10.8, 210.5, 13.6, 9.6, 8.0, rot=(16.0, 0.0, 0.0))
        d_s3 = sd_rotated_ellipsoid(xs, ys, zs, 0.0, -16.8, 204.0, 8.8, 4.2, 6.8, rot=(10.0, 0.0, 0.0))
        d_sc = smin(d_s1, smin(d_s2, d_s3, 2.0), 2.2)
        wr = np.float32(1.0) * np.sin((zs - np.float32(211.0)) * np.float32(0.85) + xs * np.float32(0.20))
        d_sc = d_sc - wr
        d_sc = smax(d_sc, zs - np.float32(222.5), 0.5)
        d_sc = smax(d_sc, np.float32(197.5) - zs, 0.5)

        m_sc = (d_sc <= np.float32(0.0)) & (canvas.part[sl_s] != np.uint8(PART_BEARD)) & (canvas.part[sl_s] != np.uint8(PART_HEAD))
        if np.any(m_sc):
            ix, iy, iz = np.where(m_sc)
            px, py, pz = xs[ix, 0, 0], ys[0, iy, 0], zs[0, 0, iz]
            fold_c = np.float32(0.5) + np.float32(0.5) * np.sin((pz - np.float32(211.0)) * np.float32(0.85) + px * np.float32(0.20))
            wn = weathering_noise(px, py, pz, seed=131.0)
            tone = np.float32(0.20) + np.float32(0.40) * fold_c + np.float32(0.24) * wn
            canvas.occ[sl_s][m_sc] = True
            canvas.mat[sl_s][m_sc] = np.uint8(MAT_CLOTH)
            canvas.part[sl_s][m_sc] = np.uint8(PART_SCARF)
            canvas.rgb[sl_s][m_sc] = sample_ramp(RAMP_FADED_BURGUNDY, tone)

    # 2. Heavy Shaggy Grey-Brown Wolf-Pelt Fur Shoulder Mantle (Core Pelt + 32 Shaggy Fur Tufts!)
    # Draped proudly across upper shoulders/traps/back (Z = 204..234), leaving lower iron pauldron lames visible!
    sl_f, x, y, z = canvas.bbox_slice(-62.0, 62.0, -28.0, 36.0, 194.0, 240.0)
    if sl_f is None:
        return

    ax = np.abs(x)
    d_pelt_back = sd_ellipsoid(x, y, z, 0.0, 9.5, 219.5, 41.0, 17.8, 14.8)
    d_pelt_sh = sd_rotated_ellipsoid(ax, y, z, 37.5, 1.5, 218.5, 17.8, 17.4, 12.2, rot=(0.0, -15.0, 0.0))
    d_pelt_front = sd_rotated_ellipsoid(ax, y, z, 23.0, -11.5, 215.5, 12.8, 10.6, 10.6, rot=(-10.0, -12.0, 16.0))
    d_pelt = smin(d_pelt_back, smin(d_pelt_sh, d_pelt_front, 3.2), 3.6)

    d_neck_open = sd_ellipsoid(x, y, z, 0.0, -8.0, 219.0, 15.5, 16.0, 18.0)
    d_pelt = smax(d_pelt, -d_neck_open, 1.8)
    shag_z = np.float32(3.6) * np.sin(x * np.float32(0.32) + y * np.float32(0.24)) + np.float32(2.2) * np.cos(x * np.float32(0.62))
    d_pelt = smax(d_pelt, (np.float32(205.5) + shag_z) - z, 0.8)

    m_pelt = (
        (d_pelt <= np.float32(0.0))
        & (canvas.part[sl_f] != np.uint8(PART_HEAD))
        & (canvas.part[sl_f] != np.uint8(PART_BEARD))
        & (canvas.part[sl_f] != np.uint8(PART_SCARF))
    )
    if np.any(m_pelt):
        ix, iy, iz = np.where(m_pelt)
        px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=134.0)
        shag_s = np.float32(0.5) + np.float32(0.5) * np.sin(px * np.float32(0.55) + py * np.float32(0.45) - pz * np.float32(0.35))
        top_hi = np.clip((pz - np.float32(206.0)) * np.float32(1.0 / 24.0), np.float32(0.0), np.float32(1.0))
        tone = np.float32(0.14) + np.float32(0.36) * top_hi + np.float32(0.24) * shag_s + np.float32(0.22) * wn
        canvas.occ[sl_f][m_pelt] = True
        canvas.mat[sl_f][m_pelt] = np.uint8(MAT_CLOTH)
        canvas.part[sl_f][m_pelt] = np.uint8(PART_FUR_MANTLE)
        canvas.rgb[sl_f][m_pelt] = sample_ramp(RAMP_FUR_MANTLE, tone)

    # 30 Rugged Wolf-Pelt Shaggy Tufts crowning shoulders & upper back
    tuft_list = []
    for sx in (-1.0, 1.0):
        for ang_deg, z_base, z_tip, rad_out in (
            (-52.0, 220.5, 229.0, 11.5),
            (-24.0, 222.5, 232.0, 13.5),
            (  4.0, 222.5, 231.0, 14.0),
            ( 32.0, 221.5, 229.5, 13.0),
            ( 58.0, 220.0, 227.0, 12.0),
        ):
            rad = math.radians(ang_deg)
            p0 = (sx * (28.0 + 6.0 * math.cos(rad)), 1.0 + 10.0 * math.sin(rad), z_base)
            p1 = (sx * (36.5 + rad_out * 0.65 * math.cos(rad)), 1.0 + (11.5 + rad_out * 0.5) * math.sin(rad), (z_base + z_tip) * 0.5 + 2.5)
            p2 = (sx * (41.5 + rad_out * math.cos(rad)), 1.5 + (13.0 + rad_out * 0.8) * math.sin(rad), z_tip - 2.0)
            tuft_list.append((p0, p1, p2, 4.8, 3.7, 3.8, 2.9, 0.9, 0.8, 0.14))

        for ang_deg in (-46.0, -16.0, 14.0, 44.0, 74.0):
            rad = math.radians(ang_deg)
            p0 = (sx * (34.0 + 7.0 * math.cos(rad)), 1.5 + 11.5 * math.sin(rad), 215.5)
            p1 = (sx * (41.0 + 9.5 * math.cos(rad)), 1.5 + 14.5 * math.sin(rad), 209.0)
            p2 = (sx * (44.0 + 10.8 * math.cos(rad)), 2.0 + 16.0 * math.sin(rad), 202.0)
            tuft_list.append((p0, p1, p2, 4.6, 3.5, 3.4, 2.7, 0.85, 0.75, -0.02))

    for bx in (-22.0, -14.0, -6.0, 0.0, 6.0, 14.0, 22.0):
        drop = 197.0 + abs(bx) * 0.25
        p0 = (bx, 17.5, 222.0)
        p1 = (bx * 1.08, 24.5, 211.0)
        p2 = (bx * 1.12, 27.5, drop)
        tuft_list.append((p0, p1, p2, 5.0, 3.8, 4.0, 3.0, 0.95, 0.80, 0.04))

    for p0, p1, p2, rx0, ry0, rx1, ry1, rx2, ry2, l_shift in tuft_list:
        max_r = max(rx0, ry0, rx1, ry1, rx2, ry2)
        bbox = tuft_bbox(p0, p1, p2, max_r=max_r, pad=1.2)
        tsl, tx, ty, tz = canvas.bbox_slice(*bbox)
        if tsl is None:
            continue
        d_t = sd_curved_tuft(
            tx, ty, tz, p0, p1, p2,
            rx0, ry0, rx1, ry1, rx2, ry2,
            tip_sharp=1.18, segments=7, up_hint=(0.0, 0.0, 1.0), bbox_pad=1.0,
        )
        mt = (
            (d_t <= np.float32(0.0))
            & (canvas.part[tsl] != np.uint8(PART_HEAD))
            & (canvas.part[tsl] != np.uint8(PART_BEARD))
            & (canvas.part[tsl] != np.uint8(PART_SCARF))
        )
        if not np.any(mt):
            continue
        ii, jj, kk = np.where(mt)
        vx, vy, vz = tx[ii, 0, 0], ty[0, jj, 0], tz[0, 0, kk]
        dx_t = vx - np.float32(p0[0])
        dy_t = vy - np.float32(p0[1])
        dz_t = vz - np.float32(p0[2])
        vx_d = np.float32(p2[0] - p0[0])
        vy_d = np.float32(p2[1] - p0[1])
        vz_d = np.float32(p2[2] - p0[2])
        inv_l2 = np.float32(1.0 / (float(vx_d * vx_d + vy_d * vy_d + vz_d * vz_d) + 1e-4))
        t_along = np.clip((dx_t * vx_d + dy_t * vy_d + dz_t * vz_d) * inv_l2, np.float32(0.0), np.float32(1.0))
        wn = weathering_noise(vx, vy, vz, seed=138.2)
        tone = np.clip(
            np.float32(0.16) + np.float32(0.56) * t_along + np.float32(0.18) * wn + np.float32(l_shift),
            np.float32(0.0),
            np.float32(1.0),
        )
        canvas.occ[tsl][ii, jj, kk] = True
        canvas.mat[tsl][ii, jj, kk] = np.uint8(MAT_CLOTH)
        canvas.part[tsl][ii, jj, kk] = np.uint8(PART_FUR_MANTLE)
        canvas.rgb[tsl][ii, jj, kk] = sample_ramp(RAMP_FUR_MANTLE, tone)


def _sculpt_warlord_skirt_tassets(canvas: VoxelCanvas) -> None:
    """Sculpt split dark-charcoal & weathered-brown reinforced leather/iron-studded skirt tassets (Z = 72..150)."""
    sl, x, y, z = canvas.bbox_slice(-38.0, 38.0, -28.0, 30.0, 70.0, 152.0)
    if sl is None:
        return

    ax = np.abs(x)
    t_down = np.clip((np.float32(149.0) - z) * np.float32(1.0 / 77.0), np.float32(0.0), np.float32(1.0))
    rx_out = np.float32(26.5) + np.float32(8.8) * t_down
    ry_out = np.float32(18.0) + np.float32(7.6) * t_down
    phi = np.arctan2(x, -y)

    # Heavy structured armored tasset pleats (less fluttery than a pirate coat!)
    pleat = np.float32(1.1) * np.sin(phi * np.float32(6.0)) * t_down
    r_el = np.sqrt((x / rx_out) ** 2 + (y / ry_out) ** 2)
    d_shell = np.abs(r_el - (np.float32(1.0) + pleat * np.float32(0.030))) * np.minimum(rx_out, ry_out) - np.float32(2.05)

    # Horizontal segmented reinforced tasset ridges
    seg_rib = np.float32(0.65) * np.maximum(np.cos((z - np.float32(130.0)) * np.float32(0.42)), np.float32(0.0))
    d_shell = d_shell - seg_rib

    # Rugged notched war-tasset hem (Z = 76..86)
    fray = (
        np.float32(4.6) * np.sin(phi * np.float32(7.0) + np.float32(0.4))
        + np.float32(2.8) * np.cos(phi * np.float32(13.0))
    )
    z_bot = np.float32(79.0) + fray
    d_tasset = smax(d_shell, np.maximum(z_bot - z, z - np.float32(150.0)), 0.35)

    # Wide front split exposing armored iron knee cops + weathered oxblood center cloth tabard
    front_split_w = np.float32(6.5) + np.float32(13.5) * t_down
    d_fcut = np.maximum(ax - front_split_w, y + np.float32(3.0))
    d_tasset = smax(d_tasset, -d_fcut, 0.5)

    # Back split vent (y > 9)
    back_split_w = np.float32(1.8) + np.float32(5.2) * t_down
    d_bcut = np.maximum(ax - back_split_w, np.float32(8.0) - y)
    d_tasset = smax(d_tasset, -d_bcut, 0.5)

    m_tasset = (d_tasset <= np.float32(0.0)) & (ax <= np.float32(35.0))
    if np.any(m_tasset):
        ix, iy, iz = np.where(m_tasset)
        px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
        p_phi = np.arctan2(px, -py)
        p_tdown = np.clip((np.float32(149.0) - pz) * np.float32(1.0 / 77.0), np.float32(0.0), np.float32(1.0))
        p_fsplit = np.float32(6.5) + np.float32(13.5) * p_tdown
        p_fray = (
            np.float32(4.6) * np.sin(p_phi * np.float32(7.0) + np.float32(0.4))
            + np.float32(2.8) * np.cos(p_phi * np.float32(13.0))
        )
        p_zbot = np.float32(79.0) + p_fray

        wn = weathering_noise(px, py, pz, seed=143.5)
        seg = np.float32(0.5) + np.float32(0.5) * np.cos((pz - np.float32(130.0)) * np.float32(0.42))
        tone = np.float32(0.20) + np.float32(0.32) * seg + np.float32(0.28) * wn

        # Outer armored leather hip tassets (weathered dark brown) layered over dark charcoal-slate war-skirt!
        is_hip_leather = (pz >= np.float32(104.0)) & (np.abs(px) > p_fsplit + np.float32(2.0))
        col = sample_ramp(RAMP_WARLORD_CHARCOAL, tone)
        mat_arr = np.full(len(ix), np.uint8(MAT_CLOTH), dtype=np.uint8)
        if np.any(is_hip_leather):
            col[is_hip_leather] = sample_ramp(RAMP_DARK_LEATHER, np.clip(tone[is_hip_leather] + np.float32(0.08), np.float32(0.0), np.float32(1.0)))
            mat_arr[is_hip_leather] = np.uint8(MAT_LEATHER)

        # Battered blackened-iron border rivets/trim along front tasset edges & hem
        near_fedge = (py < np.float32(-4.0)) & (np.abs(np.abs(px) - p_fsplit) < np.float32(2.0))
        near_hem = (pz - p_zbot) < np.float32(2.2)
        is_iron_trim = near_fedge | near_hem
        if np.any(is_iron_trim):
            col[is_iron_trim] = sample_ramp(RAMP_BLACKENED_IRON, np.clip(tone[is_iron_trim] + np.float32(0.15), np.float32(0.2), np.float32(0.85)))
            mat_arr[is_iron_trim] = np.uint8(MAT_STEEL)

        canvas.occ[sl][ix, iy, iz] = True
        canvas.mat[sl][ix, iy, iz] = mat_arr
        canvas.part[sl][ix, iy, iz] = np.uint8(PART_SKIRT)
        canvas.rgb[sl][ix, iy, iz] = col

    # Muted Weathered Oxblood-Brown Front Center Loincloth Tabard (Z = 94..148)
    d_tab = sd_rotated_ellipsoid(x, y, z, 0.0, -19.2, 125.0, 7.6, 2.6, 26.0, rot=(-5.0, 0.0, 0.0))
    z_tab_bot = np.float32(95.0) + np.float32(1.9) * ax + np.float32(2.4) * np.sin(x * np.float32(0.8))
    d_tab = smax(d_tab, np.maximum(z_tab_bot - z, z - np.float32(148.0)), 0.35)
    d_tab = smax(d_tab, y + np.float32(15.2), 0.5)
    m_tab = d_tab <= np.float32(0.0)
    if np.any(m_tab):
        ix, iy, iz = np.where(m_tab)
        px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=148.0)
        fold = np.float32(0.5) + np.float32(0.5) * np.sin(px * np.float32(0.55) + pz * np.float32(0.10))
        tone = np.float32(0.22) + np.float32(0.36) * fold + np.float32(0.24) * wn
        canvas.occ[sl][m_tab] = True
        canvas.mat[sl][m_tab] = np.uint8(MAT_CLOTH)
        canvas.part[sl][m_tab] = np.uint8(PART_SKIRT)
        canvas.rgb[sl][m_tab] = sample_ramp(RAMP_OXBLOOD_RUST, tone)


def _upgrade_iron_knee_cops(canvas: VoxelCanvas) -> None:
    """Reinforce Captain's knee guards into hammered blackened-iron plate knee cops (MAT_STEEL)."""
    m_knee = canvas.occ & (canvas.part == np.uint8(PART_KNEE_GUARD))
    if not np.any(m_knee):
        return
    ix, iy, iz = np.where(m_knee)
    px = canvas.xs[ix]
    py = canvas.ys[iy]
    pz = canvas.zs[iz]
    front = py < np.float32(-6.0)
    if np.any(front):
        wn = weathering_noise(px[front], py[front], pz[front], seed=152.0)
        crest = np.exp(-((pz[front] - np.float32(83.5)) * np.float32(1.0 / 5.0)) ** 2) * np.float32(0.38)
        tone = np.float32(0.24) + crest + np.float32(0.26) * wn
        canvas.mat[ix[front], iy[front], iz[front]] = np.uint8(MAT_STEEL)
        canvas.rgb[ix[front], iy[front], iz[front]] = sample_ramp(RAMP_BLACKENED_IRON, tone)


def build_bandit_captain(return_rig: bool = False):
    """Build complete Hero V6 Bandit Captain V2 (Dark-Medieval Outlaw Warlord, weapon-free)."""
    canvas = VoxelCanvas.from_bounds(
        xmin=-76.0, xmax=76.0,
        ymin=-58.0, ymax=64.0,
        zmin=0.0, zmax=316.0,
    )

    rig = sculpt_male_body(canvas, underwear=False, return_sdfs=True)
    sculpt_male_head_and_hair(canvas)

    sculpt_bandit_trousers(canvas, rig, RAMP_WARLORD_CHARCOAL, seed=21.1)
    sculpt_bandit_boots_and_knees(
        canvas, rig,
        boot_ramp=RAMP_DARK_LEATHER,
        cuff_ramp=RAMP_WORN_LEATHER,
        knee_ramp=RAMP_BLACKENED_IRON,
        metal_ramp=RAMP_IRON,
        metal_mat=MAT_STEEL,
        seed=22.2,
    )
    _upgrade_iron_knee_cops(canvas)
    _sculpt_warlord_brigandine_and_baldrics(canvas, rig)
    _sculpt_warlord_skirt_tassets(canvas)
    sculpt_bandit_belt_and_pouches(
        canvas, rig,
        belt_ramp=RAMP_DARK_LEATHER,
        pouch_ramp=RAMP_WORN_LEATHER,
        buckle_ramp=RAMP_IRON,
        buckle_mat=MAT_STEEL,
        buckle_scale=1.22,
        z_center=151.0,
        belt_half_h=6.0,
        seed=23.3,
    )
    sculpt_bandit_sleeves_bracers_gloves(
        canvas, rig,
        sleeve_ramp=RAMP_OXBLOOD_RUST,
        bracer_ramp=RAMP_DARK_LEATHER,
        glove_ramp=RAMP_CHARCOAL_LEATHER,
        metal_ramp=RAMP_IRON,
        metal_mat=MAT_STEEL,
        fingerless=False,
        sleeve_mat=MAT_CLOTH,
        seed=24.4,
    )
    # Broad blackened-iron & riveted leather shingled pauldrons peeking below wolf-pelt fur mantle!
    sculpt_layered_pauldrons(
        canvas, rig,
        leather_ramp=RAMP_BLACKENED_IRON,
        trim_ramp=RAMP_IRON,
        metal_ramp=RAMP_IRON,
        trim_mat=MAT_STEEL,
        metal_mat=MAT_STEEL,
        scale=1.08,
        seed=24.8,
    )
    _sculpt_warlord_beard_and_mustache(canvas)
    _sculpt_warlord_fur_mantle_and_neck_wrap(canvas)
    _sculpt_warlord_raider_helm(canvas)

    _, _, gz = canvas.coords()
    protect = (
        (canvas.mat == MAT_EYE)
        | (canvas.mat == MAT_STEEL)
        | (canvas.mat == MAT_HAIR)
        | (canvas.part == PART_HAT)
        | (canvas.part == PART_FUR_MANTLE)
        | (canvas.part == PART_BEARD)
        | (gz < 10.0)
        | ((gz >= 106.0) & (gz <= 132.0))
        | ((gz >= 220.0) & (gz <= 258.0))
    )
    canvas.clean(protect_mask=protect, passes=1)
    bake_stylized_shading(canvas)
    return (canvas, rig) if return_rig else canvas
