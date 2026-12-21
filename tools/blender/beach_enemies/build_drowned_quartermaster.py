"""Beach Enemies — Bespoke 330-Voxel Drowned Quartermaster Heavy Tank (VOX_SIZE = 0.0055).

Matches the approved Reef-Clad Quartermaster concept at full Hero V6 voxel resolution
(`VOX_SIZE_V6 = 0.0055 u/vox`, ~330v tall = 1.82u):
  - Brand-new bespoke hulking ancient sailor body (broad hunched shoulders, barrel chest,
    thick sea-boots, sculpted bearded drowned head with barnacled crown).
  - Open dark-teal ancient sea-coat with folded lapels over strapped leather brigandine
    and crossed rusted chains.
  - Massive hollow-cratered pale limestone barnacle pauldrons, wet violet-black mussel
    clusters, and jagged dark reef-rock spires jutting from his back.
  - Crisp 300v barnacle-crusted wooden Ship's Wheel Shield (8 turned handles + iron collars)
    on left arm and Spiked Capstan Timber Club in right hand.

Exports:
    - `build_drowned_quartermaster() -> VoxelCanvas`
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

from hero_v6.sdf_core import (
    MAT_EMISSIVE,
    MAT_GOLD,
    MAT_STEEL,
    VoxelCanvas,
    bake_stylized_shading,
    sd_rounded_box,
)
from beach_enemies.beach_common import (
    MAT_FLESH,
    MAT_RAG,
    MAT_LEATH,
    MAT_IRON,
    MAT_WOOD,
    MAT_BONE,
    DROWNED_SKIN_PAL,
    DROWNED_DARK_SKIN_PAL,
    DROWNED_VOID_PAL,
    SEA_COAT_TEAL_PAL,
    TROUSER_WET_PAL,
    LEATHER_WET_PAL,
    WOOD_WET_PAL,
    RUST_IRON_PAL,
    DARK_IRON_PAL,
    REEF_STONE_PAL,
    BEARD_SALT_PAL,
    mottled_fill_v6,
    add_capsule_v6,
    add_ellipsoid_v6,
    add_barnacle_cluster_v6,
    add_mussel_cluster_v6,
    add_kelp_drape_v6,
    add_chain_v6,
    darken_crevices_v6,
)
from meadow_neon_v2.animals.voxel_sculpt import value_noise_3d

PART_PELVIS = 1
PART_TORSO = 2
PART_HEAD = 3
PART_L_ARM = 4
PART_R_ARM = 5
PART_L_LEG = 6
PART_R_LEG = 7
PART_CLUB = 8
PART_WHEEL = 9


def _sculpt_ships_wheel_shield_v6(
    canvas: VoxelCanvas,
    center: tuple[float, float, float],
    normal: tuple[float, float, float],
    radius: float = 44.0,
    seed: int = 510,
):
    """High-detail 300v barnacle-encrusted wooden ship's wheel shield with 8 turned handles."""
    cx, cy, cz = center
    nx, ny, nz = normal
    nl = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nx, ny, nz = nx / nl, ny / nl, nz / nl

    up = (0.0, 0.0, 1.0)
    ux = ny * up[2] - nz * up[1]
    uy = nz * up[0] - nx * up[2]
    uz = nx * up[1] - ny * up[0]
    ul = math.sqrt(ux * ux + uy * uy + uz * uz) + 1e-6
    ux, uy, uz = ux / ul, uy / ul, uz / ul
    vx = ny * uz - nz * uy
    vy = nz * ux - nx * uz
    vz = nx * uy - ny * ux

    # Smooth 24-segment weathered oak wheel rim
    n_rim = 24
    for i in range(n_rim):
        a0 = (i / n_rim) * 2.0 * math.pi
        a1 = ((i + 1) / n_rim) * 2.0 * math.pi
        p0 = (
            cx + (ux * math.cos(a0) + vx * math.sin(a0)) * radius,
            cy + (uy * math.cos(a0) + vy * math.sin(a0)) * radius,
            cz + (uz * math.cos(a0) + vz * math.sin(a0)) * radius,
        )
        p1 = (
            cx + (ux * math.cos(a1) + vx * math.sin(a1)) * radius,
            cy + (uy * math.cos(a1) + vy * math.sin(a1)) * radius,
            cz + (uz * math.cos(a1) + vz * math.sin(a1)) * radius,
        )
        add_capsule_v6(canvas, p0, p1, 5.8, 5.8, WOOD_WET_PAL, MAT_WOOD, PART_WHEEL, seed=seed + i)

    # Central iron-banded wooden hub
    hub_f = (cx + nx * 5.8, cy + ny * 5.8, cz + nz * 5.8)
    hub_b = (cx - nx * 5.8, cy - ny * 5.8, cz - nz * 5.8)
    add_capsule_v6(canvas, hub_b, hub_f, 11.5, 10.5, WOOD_WET_PAL, MAT_WOOD, PART_WHEEL, seed=seed + 30)
    add_capsule_v6(canvas, (cx + nx * 4.0, cy + ny * 4.0, cz + nz * 4.0), (cx + nx * 8.5, cy + ny * 8.5, cz + nz * 8.5), 7.2, 6.4, RUST_IRON_PAL, MAT_IRON, PART_WHEEL, seed=seed + 31)

    # 8 turned spokes extending past the rim as ship's wheel handles
    for i in range(8):
        ang = (i / 8.0) * 2.0 * math.pi + math.pi / 8.0
        du = ux * math.cos(ang) + vx * math.sin(ang)
        dv = uy * math.cos(ang) + vy * math.sin(ang)
        dw = uz * math.cos(ang) + vz * math.sin(ang)
        p_in = (cx + du * 8.0, cy + dv * 8.0, cz + dw * 8.0)
        p_rim = (cx + du * radius, cy + dv * radius, cz + dw * radius)
        p_mid = (cx + du * (radius + 9.0), cy + dv * (radius + 9.0), cz + dw * (radius + 9.0))
        p_out = (cx + du * (radius + 14.5), cy + dv * (radius + 14.5), cz + dw * (radius + 14.5))
        add_capsule_v6(canvas, p_in, p_rim, 3.4, 3.0, WOOD_WET_PAL, MAT_WOOD, PART_WHEEL, seed=seed + 40 + i)
        add_capsule_v6(canvas, p_rim, p_mid, 3.4, 3.8, WOOD_WET_PAL, MAT_WOOD, PART_WHEEL, seed=seed + 50 + i)
        add_capsule_v6(canvas, p_mid, p_out, 3.8, 2.2, WOOD_WET_PAL, MAT_WOOD, PART_WHEEL, seed=seed + 60 + i)
        # Rusted iron collar at rim joint
        add_ellipsoid_v6(canvas, p_rim, (4.6, 4.6, 4.6), RUST_IRON_PAL, MAT_IRON, PART_WHEEL, seed=seed + 70 + i)

    # Hollow pale volcanic barnacles encrusted on hub & rim
    add_barnacle_cluster_v6(canvas, hub_f, (nx, ny, nz), count=5, r_base=4.2, height=6.4, spread=6.5, part=PART_WHEEL, seed=seed + 80)
    rim_top = (cx + vx * radius + nx * 4.0, cy + vy * radius + ny * 4.0, cz + vz * radius + nz * 4.0)
    rim_bot = (cx - vx * radius + nx * 4.0, cy - vy * radius + ny * 4.0, cz - vz * radius + nz * 4.0)
    add_barnacle_cluster_v6(canvas, rim_top, (nx, ny, nz), count=4, r_base=4.0, height=5.8, spread=7.5, part=PART_WHEEL, seed=seed + 85)
    add_barnacle_cluster_v6(canvas, rim_bot, (nx, ny, nz), count=4, r_base=3.8, height=5.5, spread=7.0, part=PART_WHEEL, seed=seed + 90)


def _sculpt_spiked_capstan_club_v6(canvas: VoxelCanvas, hand: tuple[float, float, float], seed: int = 610):
    """High-detail 300v shipwreck timber club bristling with iron bands & spikes."""
    hx, hy, hz = hand
    grip_bot = (hx + 10.0, hy + 10.0, hz + 12.0)
    club_tip = (hx - 48.0, hy - 56.0, hz - 48.0)

    add_capsule_v6(canvas, grip_bot, club_tip, 5.2, 12.0, WOOD_WET_PAL, MAT_WOOD, PART_CLUB, seed=seed)

    dx, dy, dz = club_tip[0] - grip_bot[0], club_tip[1] - grip_bot[1], club_tip[2] - grip_bot[2]
    for t in (0.60, 0.84):
        bx = grip_bot[0] + dx * t
        by = grip_bot[1] + dy * t
        bz = grip_bot[2] + dz * t
        r_b = 5.2 + (12.0 - 5.2) * t + 1.4
        add_ellipsoid_v6(canvas, (bx, by, bz), (r_b, r_b, r_b * 0.72), RUST_IRON_PAL, MAT_IRON, PART_CLUB, seed=seed + int(t * 100))

    for t_idx, t in enumerate((0.66, 0.80, 0.93)):
        bx = grip_bot[0] + dx * t
        by = grip_bot[1] + dy * t
        bz = grip_bot[2] + dz * t
        r_loc = 5.2 + (12.0 - 5.2) * t
        for k in range(4):
            ang = k * math.pi * 0.5 + t_idx * 0.65
            sx = math.cos(ang)
            sy = math.sin(ang) * 0.6
            sz = math.sin(ang) * 0.8
            sl_n = math.sqrt(sx * sx + sy * sy + sz * sz) + 1e-6
            sx, sy, sz = sx / sl_n, sy / sl_n, sz / sl_n
            p0 = (bx + sx * (r_loc - 1.0), by + sy * (r_loc - 1.0), bz + sz * (r_loc - 1.0))
            p1 = (bx + sx * (r_loc + 11.0), by + sy * (r_loc + 11.0), bz + sz * (r_loc + 11.0))
            add_capsule_v6(canvas, p0, p1, 3.0, 1.0, RUST_IRON_PAL, MAT_IRON, PART_CLUB, seed=seed + 20 + t_idx * 10 + k)


def build_drowned_quartermaster() -> VoxelCanvas:
    canvas = VoxelCanvas.from_bounds(
        xmin=-164.0,
        xmax=164.0,
        ymin=-144.0,
        ymax=118.0,
        zmin=0.0,
        zmax=354.0,
    )

    # ------------------------------------------------------------------
    # 1. Wide, Grounded Heavy Legs & Lead-Weighted Barnacled Sea-Boots
    # ------------------------------------------------------------------
    r_foot = (-30.0, -11.0, 10.0)
    l_foot = (30.0, 7.0, 10.0)
    r_knee = (-31.0, -15.0, 82.0)
    l_knee = (32.0, -3.0, 82.0)
    r_hip = (-26.0, 2.0, 150.0)
    l_hip = (26.0, 5.0, 150.0)

    add_capsule_v6(canvas, r_hip, r_knee, 19.5, 16.0, TROUSER_WET_PAL, MAT_RAG, PART_R_LEG, seed=401)
    add_capsule_v6(canvas, r_knee, (r_foot[0], r_foot[1] + 2.0, 24.0), 16.0, 14.5, TROUSER_WET_PAL, MAT_RAG, PART_R_LEG, seed=402)
    add_capsule_v6(canvas, l_hip, l_knee, 19.5, 16.0, TROUSER_WET_PAL, MAT_RAG, PART_L_LEG, seed=403)
    add_capsule_v6(canvas, l_knee, (l_foot[0], l_foot[1] + 2.0, 24.0), 16.0, 14.5, TROUSER_WET_PAL, MAT_RAG, PART_L_LEG, seed=404)

    # Heavy cuffed sea-boots grounded cleanly at Z=0
    for fx, fy, pt, sd in ((r_foot[0], r_foot[1], PART_R_LEG, 405), (l_foot[0], l_foot[1], PART_L_LEG, 408)):
        add_capsule_v6(canvas, (fx, fy + 3.0, 54.0), (fx, fy + 2.0, 12.0), 16.8, 15.2, LEATHER_WET_PAL, MAT_LEATH, pt, seed=sd)
        add_ellipsoid_v6(canvas, (fx, fy + 3.0, 52.0), (18.4, 18.4, 6.2), LEATHER_WET_PAL, MAT_LEATH, pt, seed=sd + 1)
        add_ellipsoid_v6(canvas, (fx, fy - 8.0, 10.5), (15.8, 24.5, 10.8), LEATHER_WET_PAL, MAT_LEATH, pt, seed=sd + 2)

    add_barnacle_cluster_v6(canvas, (r_foot[0] - 6.0, r_foot[1] - 12.0, 28.0), (-0.4, -0.8, 0.4), count=4, r_base=4.4, height=6.4, spread=9.0, part=PART_R_LEG, seed=412)
    add_barnacle_cluster_v6(canvas, (l_foot[0] + 6.0, l_foot[1] - 10.0, 24.0), (0.5, -0.7, 0.4), count=4, r_base=4.4, height=6.4, spread=9.0, part=PART_L_LEG, seed=413)

    # ------------------------------------------------------------------
    # 2. Hulking Barrel Torso, Leather Brigandine & Open Dark-Teal Sea-Coat
    # ------------------------------------------------------------------
    add_ellipsoid_v6(canvas, (0.0, 3.0, 154.0), (41.0, 28.0, 27.0), LEATHER_WET_PAL, MAT_LEATH, PART_PELVIS, seed=415)
    add_capsule_v6(canvas, (0.0, 3.0, 160.0), (0.0, -7.0, 240.0), 38.0, 45.0, LEATHER_WET_PAL, MAT_LEATH, PART_TORSO, seed=416)
    add_ellipsoid_v6(canvas, (0.0, -5.0, 232.0), (52.0, 32.0, 31.0), LEATHER_WET_PAL, MAT_LEATH, PART_TORSO, seed=417)

    # Wide iron-buckled waist belt
    add_ellipsoid_v6(canvas, (0.0, 0.0, 166.0), (44.0, 31.5, 8.8), LEATHER_WET_PAL, MAT_LEATH, PART_PELVIS, seed=418)
    sl_bk, xbk, ybk, zbk = canvas.bbox_slice(-14, 14, -40, -24, 156, 178)
    if sl_bk is not None:
        d_bo = sd_rounded_box(xbk, ybk, zbk, 0.0, -32.0, 166.0, 10.5, 3.5, 9.5, 1.8)
        d_bi = sd_rounded_box(xbk, ybk, zbk, 0.0, -32.0, 166.0, 5.5, 6.0, 5.0, 1.0)
        mottled_fill_v6(canvas, sl_bk, xbk, ybk, zbk, (d_bo <= np.float32(0.0)) & (d_bi > np.float32(0.0)), DARK_IRON_PAL, MAT_IRON, part=PART_PELVIS, seed=419)

    # Heavy tattered dark-teal ancient sea-coat with open front & ragged hem
    sl, x, y, z = canvas.bbox_slice(-68, 68, -52, 58, 64, 256)
    if sl is not None:
        t = np.clip((np.float32(252.0) - z) / np.float32(184.0), np.float32(0.0), np.float32(1.0))
        rx = np.float32(52.0) + np.float32(12.5) * t
        ry = np.float32(34.5) + np.float32(10.0) * t
        yc = np.float32(-5.0) + np.float32(8.5) * t
        ell = np.sqrt((x / rx) ** 2 + ((y - yc) / ry) ** 2)
        shell = (ell <= np.float32(1.07)) & (ell >= np.float32(0.86))
        bx, by, bz = np.broadcast_arrays(x, y, z)
        n_hem = value_noise_3d(bx, by, np.zeros_like(bz), scale=(10.0, 10.0, 10.0), seed=420)
        z_cut = np.float32(72.0) + n_hem * np.float32(22.0)
        gap_w = np.float32(18.0) + np.float32(15.0) * t
        open_cut = (y < yc - np.float32(8.0)) & (np.abs(x) < gap_w)
        mask = shell & (z <= np.float32(252.0)) & (z >= z_cut) & (~open_cut)
        mottled_fill_v6(canvas, sl, x, y, z, mask, SEA_COAT_TEAL_PAL, MAT_RAG, part=PART_TORSO, scale=(7.0, 7.0, 7.0), seed=421)

    # Thick folded coat lapels framing the open front
    for sx in (-1.0, 1.0):
        add_capsule_v6(canvas, (sx * 21.0, -33.0, 168.0), (sx * 26.0, -29.0, 248.0), 5.2, 6.2, SEA_COAT_TEAL_PAL, MAT_RAG, PART_TORSO, seed=422 + int(sx * 3))

    # Crossed 300v rusted chains across brigandine chest
    add_chain_v6(canvas, (-32.0, -32.0, 236.0), (28.0, -35.0, 174.0), link_r=3.6, part=PART_TORSO, seed=424)
    add_chain_v6(canvas, (32.0, -32.0, 236.0), (-28.0, -35.0, 174.0), link_r=3.6, part=PART_TORSO, seed=425)

    # ------------------------------------------------------------------
    # 3. Bald Barnacled Drowned Head & Thick Braided Salt-Grey Beard
    # ------------------------------------------------------------------
    hx, hy, hz = 0.0, -24.0, 288.0
    add_ellipsoid_v6(canvas, (hx, hy, hz + 6.0), (21.5, 22.8, 24.0), DROWNED_SKIN_PAL, MAT_FLESH, PART_HEAD, seed=430)
    # Heavy scowling brow ridge & cheekbones
    add_capsule_v6(canvas, (hx - 14.5, hy - 18.5, hz + 9.5), (hx + 14.5, hy - 18.5, hz + 9.5), 5.2, 5.2, DROWNED_SKIN_PAL, MAT_FLESH, PART_HEAD, seed=431)
    add_ellipsoid_v6(canvas, (hx - 11.0, hy - 15.0, hz + 1.0), (6.5, 5.5, 5.0), DROWNED_DARK_SKIN_PAL, MAT_FLESH, PART_HEAD, seed=432)
    add_ellipsoid_v6(canvas, (hx + 11.0, hy - 15.0, hz + 1.0), (6.5, 5.5, 5.0), DROWNED_DARK_SKIN_PAL, MAT_FLESH, PART_HEAD, seed=433)
    # Deep dark eye sockets
    add_ellipsoid_v6(canvas, (hx - 8.0, hy - 19.8, hz + 3.8), (5.2, 4.8, 4.4), DROWNED_VOID_PAL, MAT_RAG, PART_HEAD, seed=434)
    add_ellipsoid_v6(canvas, (hx + 8.0, hy - 19.8, hz + 3.8), (5.2, 4.8, 4.4), DROWNED_VOID_PAL, MAT_RAG, PART_HEAD, seed=435)
    # Strong nose bridge
    add_capsule_v6(canvas, (hx, hy - 20.5, hz + 5.0), (hx, hy - 22.8, hz - 3.5), 3.6, 3.0, DROWNED_DARK_SKIN_PAL, MAT_FLESH, PART_HEAD, seed=436)
    # Thick salt-grey sailor's beard & braided tendrils cascading cleanly in front of chest
    add_ellipsoid_v6(canvas, (hx, hy - 15.5, hz - 14.0), (18.5, 13.5, 15.5), BEARD_SALT_PAL, MAT_RAG, PART_HEAD, seed=437)
    add_capsule_v6(canvas, (hx - 8.0, hy - 20.5, hz - 20.0), (hx - 10.5, hy - 24.5, hz - 46.0), 7.4, 4.2, BEARD_SALT_PAL, MAT_RAG, PART_HEAD, seed=438)
    add_capsule_v6(canvas, (hx + 8.0, hy - 20.5, hz - 20.0), (hx + 10.5, hy - 24.5, hz - 46.0), 7.4, 4.2, BEARD_SALT_PAL, MAT_RAG, PART_HEAD, seed=439)
    add_capsule_v6(canvas, (hx, hy - 22.5, hz - 20.0), (hx, hy - 26.0, hz - 52.0), 8.2, 4.8, BEARD_SALT_PAL, MAT_RAG, PART_HEAD, seed=440)
    # Hollow pale barnacles growing on bald skull crown
    add_barnacle_cluster_v6(canvas, (hx - 9.0, hy + 4.0, hz + 26.5), (-0.4, 0.2, 0.9), count=4, r_base=4.8, height=7.2, spread=8.0, part=PART_HEAD, seed=441)

    # ------------------------------------------------------------------
    # 4. Towering Hollow Barnacle Pauldrons, Reef Spires & Mussel Clusters
    # ------------------------------------------------------------------
    add_barnacle_cluster_v6(canvas, (-52.0, -5.0, 260.0), (-0.55, -0.1, 0.82), count=8, r_base=9.6, height=19.0, spread=18.0, part=PART_TORSO, seed=450)
    add_barnacle_cluster_v6(canvas, (51.0, -5.0, 258.0), (0.55, -0.1, 0.82), count=7, r_base=9.2, height=17.5, spread=17.0, part=PART_TORSO, seed=451)

    # Jagged dark reef-rock spires jutting from behind upper back
    add_capsule_v6(canvas, (30.0, 20.0, 240.0), (42.0, 32.0, 310.0), 12.5, 4.0, REEF_STONE_PAL, MAT_BONE, PART_TORSO, seed=455)
    add_capsule_v6(canvas, (16.0, 24.0, 236.0), (22.0, 34.0, 294.0), 10.5, 3.5, REEF_STONE_PAL, MAT_BONE, PART_TORSO, seed=456)
    add_capsule_v6(canvas, (-28.0, 22.0, 236.0), (-38.0, 32.0, 288.0), 10.5, 3.8, REEF_STONE_PAL, MAT_BONE, PART_TORSO, seed=457)

    # Wet violet-black mussel clusters & coat-front barnacles
    add_mussel_cluster_v6(canvas, (-32.0, -26.0, 222.0), count=6, spread=9.5, part=PART_TORSO, seed=460)
    add_mussel_cluster_v6(canvas, (-28.0, -30.0, 156.0), count=6, spread=9.5, part=PART_TORSO, seed=461)
    add_mussel_cluster_v6(canvas, (30.0, -26.0, 210.0), count=5, spread=9.0, part=PART_TORSO, seed=462)
    add_barnacle_cluster_v6(canvas, (-28.0, -33.0, 190.0), (-0.3, -0.9, 0.2), count=4, r_base=4.6, height=6.4, spread=9.0, part=PART_TORSO, seed=465)
    add_barnacle_cluster_v6(canvas, (27.0, -33.0, 130.0), (0.3, -0.9, 0.1), count=4, r_base=4.6, height=6.4, spread=9.0, part=PART_TORSO, seed=466)

    # Hanging wet kelp drapes
    add_kelp_drape_v6(canvas, (-50.0, -8.0, 244.0), length=56.0, drift=(-5.0, -3.0), radius=3.2, part=PART_TORSO, seed=470)
    add_kelp_drape_v6(canvas, (46.0, 8.0, 242.0), length=60.0, drift=(5.0, 4.0), radius=3.2, part=PART_TORSO, seed=471)

    # ------------------------------------------------------------------
    # 5. Hulking Arms, Barnacle Gauntlet, Spiked Club & Ship's Wheel Shield
    # ------------------------------------------------------------------
    r_sh = (-52.0, -5.0, 242.0)
    r_el = (-70.0, -9.0, 184.0)
    r_ha = (-72.0, -32.0, 136.0)
    add_capsule_v6(canvas, r_sh, r_el, 18.0, 15.2, SEA_COAT_TEAL_PAL, MAT_RAG, PART_R_ARM, seed=480)
    add_capsule_v6(canvas, r_el, r_ha, 15.2, 13.0, LEATHER_WET_PAL, MAT_LEATH, PART_R_ARM, seed=481)
    add_ellipsoid_v6(canvas, r_ha, (11.8, 11.8, 11.2), DROWNED_SKIN_PAL, MAT_FLESH, PART_R_ARM, seed=482)
    add_barnacle_cluster_v6(canvas, (-72.0, -22.0, 160.0), (-0.8, -0.5, 0.2), count=6, r_base=5.4, height=8.6, spread=10.5, part=PART_R_ARM, seed=483)
    _sculpt_spiked_capstan_club_v6(canvas, r_ha, seed=610)

    l_sh = (52.0, -5.0, 242.0)
    l_el = (69.0, -10.0, 184.0)
    l_ha = (64.0, -40.0, 150.0)
    add_capsule_v6(canvas, l_sh, l_el, 18.0, 15.2, SEA_COAT_TEAL_PAL, MAT_RAG, PART_L_ARM, seed=485)
    add_capsule_v6(canvas, l_el, l_ha, 15.2, 12.6, LEATHER_WET_PAL, MAT_LEATH, PART_L_ARM, seed=486)
    add_ellipsoid_v6(canvas, l_ha, (11.4, 11.4, 11.0), DROWNED_SKIN_PAL, MAT_FLESH, PART_L_ARM, seed=487)

    # Iconic Barnacle-Crusted Ship's Wheel Shield
    wheel_c = (70.0, -49.0, 154.0)
    wheel_n = (0.48, -0.84, 0.14)
    _sculpt_ships_wheel_shield_v6(canvas, wheel_c, wheel_n, radius=44.0, seed=510)

    # Final Hero V6 polish + crisp crevice AO darkening
    _, _, gz = canvas.coords()
    protect = (
        (canvas.mat == np.uint8(MAT_STEEL))
        | (canvas.mat == np.uint8(MAT_GOLD))
        | (canvas.mat == np.uint8(MAT_EMISSIVE))
        | (canvas.part == np.uint8(PART_CLUB))
        | (canvas.part == np.uint8(PART_WHEEL))
        | (gz < np.float32(12.0))
    )
    canvas.clean(protect_mask=protect, passes=1)
    bake_stylized_shading(canvas)
    darken_crevices_v6(canvas, strength=0.34)
    return canvas
