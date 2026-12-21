"""Beach Enemies — 3 High-Detail 300-Voxel Drowned Mariner Variants (Hero V6 Base).

Built on IdleRealm's canonical 300-voxel Hero V6 Male anatomical base
(`VOX_SIZE_V6 = 0.0055 u/vox`, `Z = 0..300`), transformed into dark gothic
drowned medieval sailors/fishermen with region-isolated layered clothing,
hollow barnacles, kelp drapes, and bespoke maritime weapons gripped cleanly
in Hero V6's sculpted fists.

Exports:
    - `build_drowned_mariner_deckhand() -> VoxelCanvas`
    - `build_drowned_mariner_fisher() -> VoxelCanvas`
    - `build_drowned_mariner_boatswain() -> VoxelCanvas`
"""

from __future__ import annotations

import math
import os
import sys
import numpy as np

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from hero_v6.body_physique import PART_BODY, sculpt_male_body
from hero_v6.head_hair import PART_EYE, PART_HEAD, sculpt_male_head_and_hair
from hero_v6.clothing.dye_system import PART_GLOVES, PART_HAT, PART_PANTS, PART_SHIRT
from hero_v6.clothing.desert_outfits import PART_BOOTS
from hero_v6.sdf_core import (
    MAT_CLOTH,
    MAT_EMISSIVE,
    MAT_EYE,
    MAT_GOLD,
    MAT_LEATHER,
    MAT_STEEL,
    VoxelCanvas,
    bake_stylized_shading,
    sd_ellipsoid,
    sd_rounded_box,
)
from beach_enemies.beach_common import (
    MAT_FLESH,
    MAT_RAG,
    MAT_LEATH,
    MAT_IRON,
    MAT_BRASS,
    MAT_GLOW,
    MAT_WOOD,
    DROWNED_SKIN_PAL,
    OILSKIN_PAL,
    SEA_COAT_TEAL_PAL,
    WOOL_TUNIC_PAL,
    SALT_HOOD_PAL,
    TROUSER_WET_PAL,
    LEATHER_WET_PAL,
    ROPE_PAL,
    WOOD_WET_PAL,
    KELP_PAL,
    RUST_IRON_PAL,
    DARK_IRON_PAL,
    BRASS_PAL,
    LANTERN_GLOW_PAL,
    mottled_fill_v6,
    add_capsule_v6,
    add_ellipsoid_v6,
    add_barnacle_cluster_v6,
    add_mussel_cluster_v6,
    add_kelp_drape_v6,
    add_chain_v6,
    apply_drowned_undead_face_and_skin,
    darken_crevices_v6,
)
from meadow_neon_v2.animals.voxel_sculpt import value_noise_3d

PART_WEAPON = 48
PART_PROP = 49

# Hero V6 canonical palm grip centers
RIGHT_HAND = (-42.2, -9.0, 116.5)
LEFT_HAND = (42.2, -9.0, 116.5)


def _init_drowned_hero_v6(seed: int = 10) -> tuple[VoxelCanvas, dict]:
    """Create 300v canvas with Hero V6 anatomy transformed into a drowned sailor corpse."""
    canvas = VoxelCanvas.from_bounds(
        xmin=-124.0,
        xmax=104.0,
        ymin=-78.0,
        ymax=76.0,
        zmin=0.0,
        zmax=316.0,
    )
    rig = sculpt_male_body(canvas, underwear=False, return_sdfs=True)
    sculpt_male_head_and_hair(canvas)
    apply_drowned_undead_face_and_skin(canvas, seed=seed)
    return canvas, rig


def _slice_coords(canvas: VoxelCanvas, sl):
    xs, ys, zs = canvas.coords()
    return xs[sl[0], :, :], ys[:, sl[1], :], zs[:, :, sl[2]]


def _equip_trousers_and_boots(canvas: VoxelCanvas, rig: dict, bare_left_foot: bool = False, seed: int = 20):
    """Wrap wet dark trousers & rolled-cuff leather sea-boots onto Hero V6's legs SDF."""
    sl = rig["sl_core"]
    d = rig["d_core"]
    x, y, z = _slice_coords(canvas, sl)

    # Wet medieval sailor trousers (Z = 22..156), radial inflation +2.4v
    z_min_l = np.float32(34.0 if bare_left_foot else 22.0)
    z_leg_min = np.where(x > np.float32(0.0), z_min_l, np.float32(22.0))
    m_pants = (d <= np.float32(2.6)) & (d >= np.float32(-1.5)) & (z >= z_leg_min) & (z <= np.float32(156.0))
    mottled_fill_v6(canvas, sl, x, y, z, m_pants, TROUSER_WET_PAL, MAT_RAG, part=PART_PANTS, scale=(6.0, 6.0, 6.0), seed=seed)

    # Heavy leather sea-boots (Z = 0..64) with turned-down cuff (Z = 54..66)
    boot_side = (x < np.float32(0.0)) if bare_left_foot else np.ones_like(x, dtype=bool)
    m_boot = boot_side & (d <= np.float32(4.2)) & (d >= np.float32(-2.0)) & (z >= np.float32(0.0)) & (z <= np.float32(62.0))
    m_cuff = boot_side & (d <= np.float32(5.8)) & (d >= np.float32(1.0)) & (z >= np.float32(52.0)) & (z <= np.float32(65.0))
    mottled_fill_v6(canvas, sl, x, y, z, m_boot, LEATHER_WET_PAL, MAT_LEATH, part=PART_BOOTS, scale=(5.5, 5.5, 5.5), seed=seed + 2)
    mottled_fill_v6(canvas, sl, x, y, z, m_cuff, LEATHER_WET_PAL, MAT_LEATH, part=PART_BOOTS, scale=(4.5, 4.5, 4.5), seed=seed + 3)


def _equip_undershirt_and_belt(canvas: VoxelCanvas, rig: dict, shirt_pal: list[str], seed: int = 30):
    """Wrap salt-stained medieval undershirt & brass-buckled leather belt onto Hero V6 torso."""
    sl = rig["sl_core"]
    d = rig["d_core"]
    x, y, z = _slice_coords(canvas, sl)

    # Undershirt torso shell (Z = 146..225)
    m_shirt = (d <= np.float32(2.6)) & (d >= np.float32(-1.5)) & (z >= np.float32(146.0)) & (z <= np.float32(224.0))
    mottled_fill_v6(canvas, sl, x, y, z, m_shirt, shirt_pal, MAT_RAG, part=PART_SHIRT, scale=(6.0, 6.0, 6.0), seed=seed)

    # Thick leather waist belt (Z = 148..161)
    m_belt = (d <= np.float32(5.2)) & (d >= np.float32(0.5)) & (z >= np.float32(148.0)) & (z <= np.float32(161.0))
    mottled_fill_v6(canvas, sl, x, y, z, m_belt, LEATHER_WET_PAL, MAT_LEATH, part=PART_SHIRT, scale=(5.0, 5.0, 5.0), seed=seed + 1)

    # Ornate tarnished brass belt buckle at front center
    sl_b, xb, yb, zb = canvas.bbox_slice(-12, 12, -30, -14, 146, 164)
    if sl_b is not None:
        d_out = sd_rounded_box(xb, yb, zb, 0.0, -21.5, 154.5, 7.2, 2.8, 7.2, 1.4)
        d_in = sd_rounded_box(xb, yb, zb, 0.0, -21.5, 154.5, 3.8, 5.0, 3.8, 0.8)
        m_buck = (d_out <= np.float32(0.0)) & (d_in > np.float32(0.0))
        mottled_fill_v6(canvas, sl_b, xb, yb, zb, m_buck, BRASS_PAL, MAT_BRASS, part=PART_SHIRT, scale=(4.0, 4.0, 4.0), seed=seed + 2)


def _equip_sleeves(canvas: VoxelCanvas, rig: dict, pal: list[str], mat: int = MAT_RAG, z_min: float = 132.0, cuff_pal: list[str] | None = None, seed: int = 40):
    """Wrap wet cloth/oilskin sleeves cleanly onto Hero V6's left and right arms without touching fists."""
    for idx, (sl_key, d_key) in enumerate((("sl_arm_l", "d_arm_l"), ("sl_arm_r", "d_arm_r"))):
        sl = rig[sl_key]
        d = rig[d_key]
        x, y, z = _slice_coords(canvas, sl)
        m_slv = (d <= np.float32(3.6)) & (d >= np.float32(-1.2)) & (z >= np.float32(z_min)) & (z <= np.float32(226.0))
        mottled_fill_v6(canvas, sl, x, y, z, m_slv, pal, mat, part=PART_SHIRT, scale=(6.0, 6.0, 6.0), seed=seed + idx)
        if cuff_pal is not None:
            m_cuff = (d <= np.float32(4.8)) & (d >= np.float32(0.5)) & (z >= np.float32(z_min - 2.0)) & (z <= np.float32(z_min + 10.0))
            mottled_fill_v6(canvas, sl, x, y, z, m_cuff, cuff_pal, MAT_LEATH, part=PART_GLOVES, scale=(4.5, 4.5, 4.5), seed=seed + 10 + idx)


def _equip_open_oilskin_coat(canvas: VoxelCanvas, rig: dict, pal: list[str], z_bot: float = 64.0, seed: int = 50):
    """Layered open-front gothic oilskin coat with flared tattered hem & thick folded lapels."""
    sl = rig["sl_core"]
    d = rig["d_core"]
    x, y, z = _slice_coords(canvas, sl)

    # Upper coat wraps torso SDF (+5.8v); lower coat flares smoothly below waist (Z=152 -> z_bot)
    t_skirt = np.clip((np.float32(154.0) - z) / np.float32(max(154.0 - z_bot, 1.0)), np.float32(0.0), np.float32(1.0))
    bx, by, bz = np.broadcast_arrays(x, y, z)
    n_hem = value_noise_3d(bx, by, np.zeros_like(bz), scale=(9.0, 9.0, 9.0), seed=seed)
    z_cut = np.float32(z_bot) + n_hem * np.float32(20.0)

    # Upper torso jacket shell
    m_up = (d <= np.float32(6.2)) & (d >= np.float32(2.4)) & (z >= np.float32(148.0)) & (z <= np.float32(226.0))
    # Flared skirt shell wrapping hips & thighs
    rx = np.float32(27.0) + np.float32(11.5) * t_skirt
    ry = np.float32(19.5) + np.float32(8.5) * t_skirt
    yc = np.float32(1.0) + np.float32(3.5) * t_skirt
    ell = np.sqrt((x / rx) ** 2 + ((y - yc) / ry) ** 2)
    m_sk = (ell <= np.float32(1.06)) & (ell >= np.float32(0.86)) & (z < np.float32(156.0)) & (z >= z_cut)

    # Open V-front gap so undershirt, belt, buckle & kelp remain clearly visible!
    gap_w = np.where(
        z >= np.float32(154.0),
        np.float32(11.5) + np.float32(3.5) * np.clip((z - np.float32(154.0)) / np.float32(70.0), np.float32(0.0), np.float32(1.0)),
        np.float32(11.5) + np.float32(14.0) * t_skirt,
    )
    open_front = (y < yc - np.float32(4.0)) & (np.abs(x) < gap_w)

    m_coat = (m_up | m_sk) & (~open_front)
    mottled_fill_v6(canvas, sl, x, y, z, m_coat, pal, MAT_RAG, part=PART_SHIRT, scale=(6.5, 6.5, 6.5), seed=seed)

    # Thick folded coat lapels along the V-opening (Z = 152..224)
    for sx in (-1.0, 1.0):
        add_capsule_v6(
            canvas,
            (sx * 12.5, -18.5, 156.0),
            (sx * 15.5, -16.5, 222.0),
            3.6, 4.4, pal=pal, mat=MAT_RAG, part=PART_SHIRT, seed=seed + int(sx * 5),
        )


def _sculpt_cowl_hood_v6(canvas: VoxelCanvas, pal: list[str], seed: int = 60):
    """Deep medieval rain-hood & draped shoulder cowl over Hero V6 head (Z=220..286)."""
    sl, x, y, z = canvas.bbox_slice(-32, 32, -30, 34, 214, 290)
    if sl is None:
        return
    d_out = sd_ellipsoid(x, y, z, 0.0, 2.5, 258.5, 24.5, 25.5, 26.5)
    d_in = sd_ellipsoid(x, y, z, 0.0, -0.5, 257.0, 19.2, 20.5, 21.5)
    # Clean open cowl window showing the drowned face & glowing sockets
    face_win = (y < np.float32(-10.0)) & (np.abs(x) < np.float32(15.5)) & (z < np.float32(268.0)) & (z > np.float32(226.0))
    m_hood = (d_out <= np.float32(0.0)) & (d_in > np.float32(0.0)) & (~face_win) & (z >= np.float32(224.0))
    mottled_fill_v6(canvas, sl, x, y, z, m_hood, pal, MAT_RAG, part=PART_HAT, scale=(5.5, 5.5, 5.5), seed=seed)

    # Hood shoulder capelet drape
    add_ellipsoid_v6(canvas, (0.0, 4.0, 224.0), (31.0, 20.0, 8.5), pal, MAT_RAG, PART_HAT, seed=seed + 4)


def _sculpt_storm_lantern_v6(canvas: VoxelCanvas, anchor: tuple[float, float, float], seed: int = 70):
    """Crisp 300v hanging brass storm-lantern with glowing ghostly teal glass core."""
    lx, ly, lz = anchor[0] + 6.0, anchor[1] - 4.0, anchor[2] - 24.0
    add_capsule_v6(canvas, anchor, (lx, ly, lz + 13.5), 1.8, 1.8, BRASS_PAL, MAT_BRASS, PART_PROP, seed=seed)
    add_ellipsoid_v6(canvas, (lx, ly, lz + 11.5), (9.0, 9.0, 3.8), BRASS_PAL, MAT_BRASS, PART_PROP, seed=seed + 1)
    add_ellipsoid_v6(canvas, (lx, ly, lz - 11.5), (9.4, 9.4, 3.5), BRASS_PAL, MAT_BRASS, PART_PROP, seed=seed + 2)
    add_capsule_v6(canvas, (lx, ly, lz - 8.5), (lx, ly, lz + 8.5), 6.8, 6.8, LANTERN_GLOW_PAL, MAT_GLOW, PART_PROP, seed=seed + 3)
    for ang in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
        bx = lx + math.cos(ang) * 8.2
        by = ly + math.sin(ang) * 8.2
        add_capsule_v6(canvas, (bx, by, lz - 10.5), (bx, by, lz + 10.5), 1.5, 1.5, DARK_IRON_PAL, MAT_IRON, PART_PROP, seed=seed + 4)


def _sculpt_anchor_v6(canvas: VoxelCanvas, hand: tuple[float, float, float], seed: int = 80):
    """High-detail 300v rusted iron ship's anchor gripped in Hero V6 right fist & dragging low."""
    hx, hy, hz = hand
    top = (hx + 3.0, hy - 3.0, hz + 14.0)
    bot = (hx - 24.0, hy - 22.0, 14.0)
    # Main iron shank
    add_capsule_v6(canvas, top, bot, 4.2, 5.4, RUST_IRON_PAL, MAT_IRON, PART_WEAPON, seed=seed)
    # Iron ring at crown
    for i in range(12):
        a0 = (i / 12.0) * 2.0 * math.pi
        a1 = ((i + 1) / 12.0) * 2.0 * math.pi
        p0 = (top[0] + math.cos(a0) * 6.5, top[1], top[2] + 6.5 + math.sin(a0) * 6.5)
        p1 = (top[0] + math.cos(a1) * 6.5, top[1], top[2] + 6.5 + math.sin(a1) * 6.5)
        add_capsule_v6(canvas, p0, p1, 1.8, 1.8, RUST_IRON_PAL, MAT_IRON, PART_WEAPON, seed=seed + 1 + i)
    # Heavy iron-bound wooden stock crossbar
    add_capsule_v6(canvas, (top[0] - 18.0, top[1] + 9.0, top[2] - 8.0), (top[0] + 18.0, top[1] - 9.0, top[2] - 8.0), 3.6, 3.6, WOOD_WET_PAL, MAT_WOOD, PART_WEAPON, seed=seed + 20)
    # Sweeping crescent anchor arms & sharp barbed flukes
    mid_l = (bot[0] - 19.0, bot[1] - 5.0, bot[2] + 6.0)
    tip_l = (bot[0] - 32.0, bot[1] - 8.0, bot[2] + 31.0)
    mid_r = (bot[0] + 18.0, bot[1] - 12.0, bot[2] + 5.0)
    tip_r = (bot[0] + 30.0, bot[1] - 19.0, bot[2] + 27.0)
    add_capsule_v6(canvas, bot, mid_l, 5.4, 4.6, RUST_IRON_PAL, MAT_IRON, PART_WEAPON, seed=seed + 21)
    add_capsule_v6(canvas, mid_l, tip_l, 4.6, 2.4, RUST_IRON_PAL, MAT_IRON, PART_WEAPON, seed=seed + 22)
    add_capsule_v6(canvas, bot, mid_r, 5.4, 4.6, RUST_IRON_PAL, MAT_IRON, PART_WEAPON, seed=seed + 23)
    add_capsule_v6(canvas, mid_r, tip_r, 4.6, 2.4, RUST_IRON_PAL, MAT_IRON, PART_WEAPON, seed=seed + 24)
    # Barbed spade flukes
    add_ellipsoid_v6(canvas, tip_l, (6.5, 3.4, 8.2), RUST_IRON_PAL, MAT_IRON, PART_WEAPON, seed=seed + 25)
    add_ellipsoid_v6(canvas, tip_r, (6.5, 3.4, 8.2), RUST_IRON_PAL, MAT_IRON, PART_WEAPON, seed=seed + 26)


def _finalize_mariner(canvas: VoxelCanvas) -> VoxelCanvas:
    _, _, gz = canvas.coords()
    protect = (
        (canvas.mat == np.uint8(MAT_EYE))
        | (canvas.mat == np.uint8(MAT_STEEL))
        | (canvas.mat == np.uint8(MAT_GOLD))
        | (canvas.mat == np.uint8(MAT_EMISSIVE))
        | (canvas.part == np.uint8(PART_HAT))
        | (canvas.part == np.uint8(PART_SHIRT))
        | (canvas.part == np.uint8(PART_PANTS))
        | (canvas.part == np.uint8(PART_GLOVES))
        | (canvas.part == np.uint8(PART_BOOTS))
        | (canvas.part == np.uint8(PART_WEAPON))
        | (canvas.part == np.uint8(PART_PROP))
        | (gz < np.float32(10.0))
        | ((gz >= np.float32(106.0)) & (gz <= np.float32(132.0)))
        | ((gz >= np.float32(224.0)) & (gz <= np.float32(262.0)))
    )
    canvas.clean(protect_mask=protect, passes=1)
    bake_stylized_shading(canvas)
    darken_crevices_v6(canvas, strength=0.30)
    return canvas


# -----------------------------------------------------------------------------
# Variant 1: Drowned Deckhand (300v Hero V6 — Hooded Oilskin, Anchor, Lantern)
# -----------------------------------------------------------------------------

def build_drowned_mariner_deckhand() -> VoxelCanvas:
    canvas, rig = _init_drowned_hero_v6(seed=101)
    _equip_trousers_and_boots(canvas, rig, bare_left_foot=True, seed=105)
    _equip_undershirt_and_belt(canvas, rig, WOOL_TUNIC_PAL, seed=110)
    _equip_sleeves(canvas, rig, OILSKIN_PAL, MAT_RAG, z_min=132.0, cuff_pal=LEATHER_WET_PAL, seed=115)
    _equip_open_oilskin_coat(canvas, rig, OILSKIN_PAL, z_bot=64.0, seed=120)
    _sculpt_cowl_hood_v6(canvas, SALT_HOOD_PAL, seed=125)

    # Kelp spilling from torn ribs & shoulders
    add_kelp_drape_v6(canvas, (-7.0, -21.0, 198.0), length=52.0, drift=(-4.0, -4.0), radius=2.8, part=PART_PROP, seed=131)
    add_kelp_drape_v6(canvas, (6.5, -20.5, 188.0), length=44.0, drift=(4.0, -3.5), radius=2.4, part=PART_PROP, seed=132)
    add_kelp_drape_v6(canvas, (-32.0, -6.0, 222.0), length=42.0, drift=(-5.0, -2.0), radius=2.6, part=PART_PROP, seed=133)

    # Crisp hollow volcanic barnacles on coat shoulders
    add_barnacle_cluster_v6(canvas, (-32.0, 2.0, 225.0), (-0.55, 0.0, 0.84), count=5, r_base=4.8, height=7.8, spread=9.0, part=PART_PROP, seed=135)
    add_barnacle_cluster_v6(canvas, (32.0, 3.0, 224.0), (0.55, 0.1, 0.83), count=4, r_base=4.4, height=7.0, spread=8.5, part=PART_PROP, seed=136)

    # Glowing teal storm-lantern at left hip + dragged rusted iron anchor in right fist
    _sculpt_storm_lantern_v6(canvas, (28.0, -14.0, 152.0), seed=141)
    _sculpt_anchor_v6(canvas, RIGHT_HAND, seed=145)

    return _finalize_mariner(canvas)


# -----------------------------------------------------------------------------
# Variant 2: Drowned Net-Fisher (300v Hero V6 — Apron, Net, Gaff-Hook & Cleaver)
# -----------------------------------------------------------------------------

def build_drowned_mariner_fisher() -> VoxelCanvas:
    canvas, rig = _init_drowned_hero_v6(seed=201)
    _equip_trousers_and_boots(canvas, rig, bare_left_foot=False, seed=205)
    _equip_undershirt_and_belt(canvas, rig, WOOL_TUNIC_PAL, seed=210)
    _equip_sleeves(canvas, rig, WOOL_TUNIC_PAL, MAT_RAG, z_min=156.0, cuff_pal=None, seed=215)  # Rolled sleeves showing pale drowned forearms!

    # Medieval wool tunic hem
    sl = rig["sl_core"]
    d = rig["d_core"]
    x, y, z = _slice_coords(canvas, sl)
    m_tun = (d <= np.float32(4.0)) & (d >= np.float32(-1.0)) & (z >= np.float32(98.0)) & (z <= np.float32(224.0))
    mottled_fill_v6(canvas, sl, x, y, z, m_tun, WOOL_TUNIC_PAL, MAT_RAG, part=PART_SHIRT, scale=(6.0, 6.0, 6.0), seed=218)

    # Proud stitched leather fisherman's apron down front (Z = 68..208)
    sl_a, xa, ya, za = canvas.bbox_slice(-28, 28, -36, -14, 64, 214)
    if sl_a is not None:
        d_apron = sd_rounded_box(xa, ya, za, 0.0, -24.5, 138.0, 21.5, 3.8, 68.0, 2.5)
        mottled_fill_v6(canvas, sl_a, xa, ya, za, d_apron <= np.float32(0.0), LEATHER_WET_PAL, MAT_LEATH, part=PART_SHIRT, scale=(5.5, 5.5, 5.5), seed=220)
    # Apron leather neck straps
    add_capsule_v6(canvas, (-16.0, -23.0, 204.0), (-11.0, -14.0, 230.0), 2.8, 2.6, LEATHER_WET_PAL, MAT_LEATH, PART_SHIRT, seed=221)
    add_capsule_v6(canvas, (16.0, -23.0, 204.0), (11.0, -14.0, 230.0), 2.8, 2.6, LEATHER_WET_PAL, MAT_LEATH, PART_SHIRT, seed=222)

    # Sodden medieval sou'wester fisherman's hat
    add_ellipsoid_v6(canvas, (0.0, 2.5, 272.0), (21.5, 22.5, 13.0), SALT_HOOD_PAL, MAT_RAG, PART_HAT, seed=225)
    add_ellipsoid_v6(canvas, (0.0, 6.5, 265.0), (28.5, 30.5, 3.6), LEATHER_WET_PAL, MAT_LEATH, PART_HAT, seed=226)

    # Crisscrossed rope fishing net sash & cork floats over left shoulder (+X) -> right hip (-X)
    for off in (-6.0, 0.0, 6.0):
        add_capsule_v6(canvas, (26.0 + off, -18.0, 225.0), (-22.0 + off, -29.0, 146.0), 2.5, 2.3, ROPE_PAL, MAT_RAG, PART_PROP, seed=230 + int(off))
        add_capsule_v6(canvas, (28.0 + off, 18.0, 224.0), (-20.0 + off, 25.0, 146.0), 2.5, 2.3, ROPE_PAL, MAT_RAG, PART_PROP, seed=235 + int(off))
    for zf in (204.0, 184.0, 164.0):
        xf = (zf - 184.0) * 0.72
        add_ellipsoid_v6(canvas, (xf + 4.0, -29.8, zf), (4.5, 3.6, 4.0), WOOD_WET_PAL, MAT_WOOD, PART_PROP, seed=240 + int(zf))
    add_kelp_drape_v6(canvas, (28.0, -14.0, 220.0), length=60.0, drift=(6.0, -4.0), radius=2.8, part=PART_PROP, seed=245)

    # Right-hand long iron gaff-hook polearm gripped in RIGHT_HAND
    rx, ry, rz = RIGHT_HAND
    s_bot = (rx + 10.0, ry + 18.0, 26.0)
    s_top = (rx - 22.0, ry - 32.0, 276.0)
    add_capsule_v6(canvas, s_bot, s_top, 3.8, 3.5, WOOD_WET_PAL, MAT_WOOD, PART_WEAPON, seed=250)
    add_capsule_v6(canvas, (s_top[0] + 3.0, s_top[1] + 5.0, s_top[2] - 18.0), s_top, 4.8, 4.4, RUST_IRON_PAL, MAT_IRON, PART_WEAPON, seed=251)
    h1 = (s_top[0] - 8.0, s_top[1] - 14.0, s_top[2] + 18.0)
    h2 = (s_top[0] - 24.0, s_top[1] - 24.0, s_top[2] + 12.0)
    h3 = (s_top[0] - 28.0, s_top[1] - 20.0, s_top[2] - 8.0)
    add_capsule_v6(canvas, s_top, h1, 4.0, 3.6, RUST_IRON_PAL, MAT_IRON, PART_WEAPON, seed=252)
    add_capsule_v6(canvas, h1, h2, 3.6, 3.0, RUST_IRON_PAL, MAT_IRON, PART_WEAPON, seed=253)
    add_capsule_v6(canvas, h2, h3, 3.0, 1.5, RUST_IRON_PAL, MAT_IRON, PART_WEAPON, seed=254)

    # Left-hand beveled rusted fish-gutting cleaver gripped in LEFT_HAND
    lx, ly, lz = LEFT_HAND
    add_capsule_v6(canvas, (lx - 2.0, ly + 8.0, lz + 4.0), (lx + 6.0, ly - 44.0, lz - 14.0), 3.0, 2.6, WOOD_WET_PAL, MAT_WOOD, PART_WEAPON, seed=260)
    sl_c, xc, yc, zc = canvas.bbox_slice(lx - 6, lx + 22, ly - 54, ly - 8, lz - 34, lz + 10)
    if sl_c is not None:
        d_cl = sd_rounded_box(xc, yc, zc, lx + 4.5, ly - 31.0, lz - 12.5, 2.4, 19.0, 10.5, 1.4)
        mottled_fill_v6(canvas, sl_c, xc, yc, zc, d_cl <= np.float32(0.0), DARK_IRON_PAL, MAT_IRON, part=PART_WEAPON, scale=(5.0, 5.0, 5.0), seed=261)

    return _finalize_mariner(canvas)


# -----------------------------------------------------------------------------
# Variant 3: Drowned Boatswain (300v Hero V6 — Jerkin, Chain, Rope Coil, Oar)
# -----------------------------------------------------------------------------

def build_drowned_mariner_boatswain() -> VoxelCanvas:
    canvas, rig = _init_drowned_hero_v6(seed=301)
    _equip_trousers_and_boots(canvas, rig, bare_left_foot=False, seed=305)
    _equip_undershirt_and_belt(canvas, rig, SEA_COAT_TEAL_PAL, seed=310)
    _equip_sleeves(canvas, rig, SEA_COAT_TEAL_PAL, MAT_RAG, z_min=134.0, cuff_pal=LEATHER_WET_PAL, seed=315)

    # Dark-teal sea-tunic skirt + fitted weathered leather boatswain jerkin over chest
    sl = rig["sl_core"]
    d = rig["d_core"]
    x, y, z = _slice_coords(canvas, sl)
    m_tun = (d <= np.float32(4.2)) & (d >= np.float32(-1.0)) & (z >= np.float32(84.0)) & (z <= np.float32(224.0))
    mottled_fill_v6(canvas, sl, x, y, z, m_tun, SEA_COAT_TEAL_PAL, MAT_RAG, part=PART_SHIRT, scale=(6.0, 6.0, 6.0), seed=318)
    m_jerk = (d <= np.float32(6.4)) & (d >= np.float32(2.6)) & (z >= np.float32(150.0)) & (z <= np.float32(222.0))
    mottled_fill_v6(canvas, sl, x, y, z, m_jerk, LEATHER_WET_PAL, MAT_LEATH, part=PART_SHIRT, scale=(5.5, 5.5, 5.5), seed=319)

    # Tattered sailor knit cap with thick rolled brim
    add_ellipsoid_v6(canvas, (0.0, 3.0, 270.0), (20.8, 22.0, 15.5), OILSKIN_PAL, MAT_RAG, PART_HAT, seed=322)
    add_ellipsoid_v6(canvas, (0.0, 1.5, 263.5), (22.0, 23.0, 4.6), WOOL_TUNIC_PAL, MAT_RAG, PART_HAT, seed=323)

    # Heavy rusted iron chain bandolier across chest & back
    add_chain_v6(canvas, (-28.0, -20.0, 222.0), (26.0, -25.0, 150.0), link_r=3.2, part=PART_PROP, seed=325)
    add_chain_v6(canvas, (-26.0, 20.0, 220.0), (26.0, 22.0, 150.0), link_r=3.2, part=PART_PROP, seed=326)

    # Coiled mooring rope hanging prominently off left hip (+X)
    for rr in (10.5, 15.5):
        for i in range(14):
            a0 = (i / 14.0) * 2.0 * math.pi
            a1 = ((i + 1) / 14.0) * 2.0 * math.pi
            p0 = (35.0, -6.0 + math.cos(a0) * rr, 132.0 + math.sin(a0) * rr * 1.25)
            p1 = (35.0, -6.0 + math.cos(a1) * rr, 132.0 + math.sin(a1) * rr * 1.25)
            add_capsule_v6(canvas, p0, p1, 2.8, 2.8, ROPE_PAL, MAT_RAG, PART_PROP, seed=330 + i)

    # Barnacles & kelp on shoulders
    add_barnacle_cluster_v6(canvas, (32.0, 0.0, 224.0), (0.65, -0.1, 0.75), count=5, r_base=4.5, height=7.4, spread=8.5, part=PART_PROP, seed=340)
    add_kelp_drape_v6(canvas, (-30.0, -8.0, 220.0), length=48.0, drift=(-4.0, -3.0), radius=2.8, part=PART_PROP, seed=341)

    # Splintered iron-bound wooden ship's oar gripped in RIGHT_HAND
    rx, ry, rz = RIGHT_HAND
    oar_bot = (rx + 14.0, ry + 26.0, 22.0)
    oar_neck = (rx - 22.0, ry - 32.0, 218.0)
    oar_tip = (rx - 32.0, ry - 44.0, 294.0)
    add_capsule_v6(canvas, oar_bot, oar_neck, 4.4, 4.8, WOOD_WET_PAL, MAT_WOOD, PART_WEAPON, seed=350)
    for i in range(9):
        t = i / 8.0
        px = oar_neck[0] + (oar_tip[0] - oar_neck[0]) * t
        py = oar_neck[1] + (oar_tip[1] - oar_neck[1]) * t
        pz = oar_neck[2] + (oar_tip[2] - oar_neck[2]) * t
        w = 6.0 + 9.5 * math.sin(t * math.pi * 0.85)
        add_ellipsoid_v6(canvas, (px, py, pz), (w, 3.8, 8.8), WOOD_WET_PAL, MAT_WOOD, PART_WEAPON, seed=355 + i)
    # Rusted iron reinforcement straps across paddle blade
    for t in (0.18, 0.62):
        px = oar_neck[0] + (oar_tip[0] - oar_neck[0]) * t
        py = oar_neck[1] + (oar_tip[1] - oar_neck[1]) * t
        pz = oar_neck[2] + (oar_tip[2] - oar_neck[2]) * t
        add_ellipsoid_v6(canvas, (px, py, pz), (13.0, 4.8, 3.0), RUST_IRON_PAL, MAT_IRON, PART_WEAPON, seed=365 + int(t * 10))

    return _finalize_mariner(canvas)
