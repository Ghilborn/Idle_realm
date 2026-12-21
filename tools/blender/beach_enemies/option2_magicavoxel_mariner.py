"""Option 2 High-Detail — 128v Discrete Micro-Beveled Chunky Voxel Drowned Mariner.

Directly matched to `reference_art/enemies/beach/drowned_mariner_v1_ref.png`:
  - 128-voxel-tall discrete micro-beveled cubes (0.0129u/vox = 1.65u) — sharp enough for
    crisp skull sockets/nose/jaw, belt buckle frame, lantern mullions, and barbed anchor flukes,
    while preserving unmistakable stepped voxel edges.
  - Exact concept silhouette & proportions: wide open-lapel tattered dark coat, full visible
    tan laced undershirt + leather belt + brass buckle + green kelp, chunky cuffed right boot,
    bare pale-blue drowned left shin & 4-toed foot, overhanging pointed medieval canvas hood,
    weathered rusty-bronze ship's anchor held out to viewer's left, and saturated teal lantern
    with real cyan bounce light onto coat hem & splayed left hand.

Outputs:
    build/mockups/beach/option2_magicavoxel_comparison.png
"""

from __future__ import annotations

import math
import os
import sys
import numpy as np

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_REPO_ROOT = os.path.dirname(os.path.dirname(_BLENDER_DIR))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy
import bmesh
import mathutils

import common as C
from hero_v6.sdf_core import (
    VoxelCanvas,
    MAT_CLOTH,
    MAT_LEATHER,
    MAT_SKIN,
    MAT_STEEL,
    MAT_GOLD,
    MAT_EMISSIVE,
    sd_ellipsoid,
    sd_tapered_capsule,
    sd_rounded_box,
)
from hero_v6.render_engine import setup_dark_studio_scene, render_view
from meadow_neon_v2.animals.voxel_sculpt import value_noise_3d, palette_lookup
from meadow_neon_v2.animals.render_animals import draw_text_centered

OUT_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "beach")
REF_PNG = os.path.join(_REPO_ROOT, "reference_art", "enemies", "beach", "drowned_mariner_v1_ref.png")
VOX_SIZE = 1.65 / 128.0  # Crisp 128v height -> 1.65u

# Concept-matched palettes
P_SKULL = ["#8aa4b0", "#aac2cc", "#cadce3", "#e2eff2"]
P_SKIN = ["#5a7c8f", "#759cb0", "#95bcd1", "#b5d8ea"]
P_VOID = ["#090c10", "#11161d", "#1a212b"]
P_HOOD = ["#4d5956", "#64726e", "#7e8e88", "#97a69f"]
P_COAT = ["#1e2429", "#2a3238", "#38424a", "#48545e"]
P_COAT_RUST = ["#4d3522", "#69482e", "#875e3c", "#a3744c"]
P_SHIRT = ["#786f5c", "#948a74", "#b0a68e", "#c9bfa6"]
P_PANTS = ["#4f4a3f", "#696354", "#827b69", "#99917d"]
P_BOOT = ["#2b1c12", "#422c1c", "#593c26", "#704d32"]
P_BELT = ["#452918", "#613a22", "#7d4c2e"]
P_BRASS = ["#876c34", "#b39148", "#dbba67"]
P_KELP = ["#183314", "#244d1e", "#346929", "#478538"]
P_ANCHOR = ["#54301c", "#734226", "#915532", "#ab673e", "#614c3f"]
P_LANTERN = ["#16b8a8", "#2ce8d5", "#6affef"]


def _fill(canvas: VoxelCanvas, sl, x, y, z, mask, pal, mat=MAT_CLOTH, seed=11, scale=(4.0, 4.0, 4.0)):
    if not np.any(mask):
        return
    bx, by, bz = np.broadcast_arrays(x, y, z)
    n = value_noise_3d(bx, by, bz, scale=scale, seed=seed)
    cols = palette_lookup(np.clip(n, 0.0, 1.0), pal)
    canvas.fill_mask(sl, mask, color=cols, mat=mat, part=1, overwrite=True)


def _cap(canvas, a, b, ra, rb, pal, mat=MAT_CLOTH, seed=11):
    rm = max(ra, rb) + 2.5
    sl, x, y, z = canvas.bbox_slice(
        min(a[0], b[0]) - rm, max(a[0], b[0]) + rm,
        min(a[1], b[1]) - rm, max(a[1], b[1]) + rm,
        min(a[2], b[2]) - rm, max(a[2], b[2]) + rm,
    )
    if sl is not None:
        d = sd_tapered_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], ra, rb)
        _fill(canvas, sl, x, y, z, d <= 0.0, pal, mat, seed=seed)


def _ell(canvas, c, r, pal, mat=MAT_CLOTH, seed=11):
    sl, x, y, z = canvas.bbox_slice(c[0]-r[0]-2.5, c[0]+r[0]+2.5, c[1]-r[1]-2.5, c[1]+r[1]+2.5, c[2]-r[2]-2.5, c[2]+r[2]+2.5)
    if sl is not None:
        d = sd_ellipsoid(x, y, z, c[0], c[1], c[2], r[0], r[1], r[2])
        _fill(canvas, sl, x, y, z, d <= 0.0, pal, mat, seed=seed)


def _box(canvas, c, half_ext, r_round, pal, mat=MAT_CLOTH, seed=11):
    sl, x, y, z = canvas.bbox_slice(
        c[0]-half_ext[0]-3, c[0]+half_ext[0]+3,
        c[1]-half_ext[1]-3, c[1]+half_ext[1]+3,
        c[2]-half_ext[2]-3, c[2]+half_ext[2]+3,
    )
    if sl is not None:
        d = sd_rounded_box(x, y, z, c[0], c[1], c[2], half_ext[0], half_ext[1], half_ext[2], r_round)
        _fill(canvas, sl, x, y, z, d <= 0.0, pal, mat, seed=seed)


def build_128v_drowned_mariner() -> tuple[VoxelCanvas, tuple[float, float, float]]:
    canvas = VoxelCanvas.from_bounds(xmin=-76, xmax=56, ymin=-46, ymax=42, zmin=0, zmax=138)

    # ------------------------------------------------------------------
    # 1. Wide Contrapposto Legs, Chunky Cuffed Right Boot & Bare Left Foot
    # ------------------------------------------------------------------
    # Right leg (-X): stepped slightly forward, tan trousers + chunky dark-brown cuffed boot
    _cap(canvas, (-9.5, 1.0, 62.0), (-11.2, -4.5, 34.0), 6.8, 5.8, P_PANTS, MAT_CLOTH, 1)
    _cap(canvas, (-11.2, -4.5, 34.0), (-11.5, -3.5, 7.0), 6.2, 5.6, P_BOOT, MAT_LEATHER, 2)
    # Prominent thick folded boot cuff at Z=22..30
    _ell(canvas, (-11.5, -3.8, 26.5), (7.6, 7.6, 4.2), P_BOOT, MAT_LEATHER, 3)
    # Chunky square-toed medieval sea-boot sole & vamp
    _box(canvas, (-11.5, -9.2, 4.5), (6.0, 10.5, 4.5), 1.6, P_BOOT, MAT_LEATHER, 4)

    # Left leg (+X): torn trousers ending mid-calf -> bare pale-blue drowned shin & 4-toed foot!
    _cap(canvas, (9.5, 2.0, 62.0), (11.5, 0.5, 32.0), 6.8, 5.6, P_PANTS, MAT_CLOTH, 5)
    _cap(canvas, (11.5, 0.5, 26.0), (12.0, 1.5, 5.0), 4.2, 3.6, P_SKIN, MAT_SKIN, 6)
    _box(canvas, (12.0, -3.2, 3.2), (5.0, 8.2, 3.0), 1.2, P_SKIN, MAT_SKIN, 7)
    for ti, tx in enumerate((-3.2, -1.1, 1.1, 3.2)):
        _box(canvas, (12.0 + tx, -11.5, 2.2), (0.85, 2.2, 1.8), 0.4, P_SKIN, MAT_SKIN, 8 + ti)

    # ------------------------------------------------------------------
    # 2. Inner Tan Laced Tunic, Leather Belt, Hollow Brass Buckle & Green Kelp
    # ------------------------------------------------------------------
    _ell(canvas, (0.0, 1.5, 63.0), (15.0, 10.5, 11.0), P_PANTS, MAT_CLOTH, 9)
    _cap(canvas, (0.0, 1.0, 64.0), (0.0, -3.0, 99.0), 13.5, 15.5, P_SHIRT, MAT_CLOTH, 10)
    # Medieval V-lacing collar slit at upper chest
    _cap(canvas, (0.0, -15.8, 98.0), (0.0, -16.5, 86.0), 2.2, 1.3, P_VOID, MAT_CLOTH, 11)
    for zl in (94.0, 90.0):
        _cap(canvas, (-2.8, -16.6, zl), (2.8, -16.6, zl), 0.9, 0.9, P_BELT, MAT_LEATHER, 12 + int(zl))

    # Leather belt & crisp hollow brass buckle (clearly visible in front!)
    _ell(canvas, (0.0, -0.5, 65.5), (15.4, 12.0, 3.6), P_BELT, MAT_LEATHER, 14)
    sl_b, xb, yb, zb = canvas.bbox_slice(-7, 7, -17, -9, 60, 72)
    d_bo = sd_rounded_box(xb, yb, zb, 0.0, -12.8, 65.5, 4.8, 1.8, 4.4, 0.8)
    d_bi = sd_rounded_box(xb, yb, zb, 0.0, -12.8, 65.5, 2.4, 3.5, 2.2, 0.4)
    _fill(canvas, sl_b, xb, yb, zb, (d_bo <= 0.0) & (d_bi > 0.0), P_BRASS, MAT_GOLD, seed=15)

    # Thick tangled green kelp spilling down right-of-center over the belt & trousers
    _cap(canvas, (4.0, -14.2, 82.0), (6.5, -15.5, 50.0), 2.4, 1.6, P_KELP, MAT_CLOTH, 16)
    _cap(canvas, (6.0, -13.8, 76.0), (9.2, -14.8, 46.0), 2.0, 1.4, P_KELP, MAT_CLOTH, 17)
    _cap(canvas, (2.2, -14.5, 74.0), (5.5, -15.2, 56.0), 1.8, 1.2, P_KELP, MAT_CLOTH, 18)

    # ------------------------------------------------------------------
    # 3. Wide Open-Front Tattered Dark Oilskin Coat with Folded Lapels & Rust Shoulders
    # ------------------------------------------------------------------
    sl, x, y, z = canvas.bbox_slice(-32, 32, -24, 28, 18, 104)
    t = np.clip((np.float32(101.0) - z) / np.float32(78.0), 0.0, 1.0)
    rx = np.float32(16.8) + np.float32(8.8) * t
    ry = np.float32(12.2) + np.float32(6.5) * t
    yc = np.float32(-2.0) + np.float32(4.0) * t
    ell = np.sqrt((x / rx) ** 2 + ((y - yc) / ry) ** 2)
    bx, by, bz = np.broadcast_arrays(x, y, z)
    n_hem = value_noise_3d(bx, by, np.zeros_like(bz), scale=(4.8, 4.8, 4.8), seed=21)
    z_cut = np.float32(22.0) + n_hem * np.float32(12.0)
    # Wide open front so shirt, belt, buckle, kelp & trousers read cleanly!
    gap_w = np.float32(9.2) + np.float32(6.5) * t
    open_front = (y < yc - np.float32(2.5)) & (np.abs(x) < gap_w)
    m_coat = (ell <= 1.08) & (ell >= 0.84) & (z <= 101.0) & (z >= z_cut) & (~open_front)
    _fill(canvas, sl, x, y, z, m_coat, P_COAT, MAT_CLOTH, seed=22)

    # Crisp thick stepped coat lapels & warm rusty-brown weathered shoulder patches
    for sx in (-1.0, 1.0):
        _cap(canvas, (sx * 10.5, -13.5, 67.0), (sx * 14.0, -11.0, 100.0), 3.0, 4.2, P_COAT_RUST, MAT_CLOTH, 25 + int(sx))
        _ell(canvas, (sx * 17.5, -2.5, 99.0), (7.0, 8.2, 5.2), P_COAT_RUST, MAT_CLOTH, 28 + int(sx))

    # ------------------------------------------------------------------
    # 4. Gaunt Skull-Like Pale-Blue Face & Overhanging Pointed Canvas Hood
    # ------------------------------------------------------------------
    hc = (0.0, -7.2, 113.0)
    _ell(canvas, hc, (7.2, 7.8, 8.6), P_SKULL, MAT_SKIN, 40)
    # Cheekbones & gaunt jaw
    _ell(canvas, (-4.5, -12.0, 112.0), (2.6, 2.4, 2.6), P_SKULL, MAT_SKIN, 41)
    _ell(canvas, (4.5, -12.0, 112.0), (2.6, 2.4, 2.6), P_SKULL, MAT_SKIN, 42)
    _ell(canvas, (0.0, -10.5, 105.5), (4.6, 4.4, 3.6), P_SKIN, MAT_SKIN, 43)
    # Deep pitch-black skull eye sockets, triangular nose cavity & open mouth
    _ell(canvas, (-3.2, -14.2, 114.2), (2.4, 2.4, 2.4), P_VOID, MAT_CLOTH, 44)
    _ell(canvas, (3.2, -14.2, 114.2), (2.4, 2.4, 2.4), P_VOID, MAT_CLOTH, 45)
    _ell(canvas, (0.0, -14.6, 110.8), (1.3, 1.5, 1.8), P_VOID, MAT_CLOTH, 46)
    _ell(canvas, (0.0, -13.8, 107.2), (3.8, 2.2, 2.2), P_VOID, MAT_CLOTH, 47)
    # Kelp strip hanging from open jaw + two wet bangs under hood brow!
    _cap(canvas, (1.8, -14.6, 107.5), (2.2, -15.2, 99.5), 1.2, 0.9, P_KELP, MAT_CLOTH, 48)
    _cap(canvas, (-4.8, -14.0, 119.0), (-5.2, -14.5, 112.0), 1.1, 0.8, P_COAT_RUST, MAT_CLOTH, 49)
    _cap(canvas, (4.4, -14.0, 119.0), (4.8, -14.5, 113.0), 1.1, 0.8, P_COAT_RUST, MAT_CLOTH, 50)

    # Pointed overhanging medieval canvas hood (NOT a round sphere!)
    sl_h, xh, yh, zh = canvas.bbox_slice(-16, 16, -21, 14, 101, 134)
    d_ho = sd_ellipsoid(xh, yh, zh, 0.0, -5.0, 116.5, 11.4, 13.0, 13.8)
    d_hi = sd_ellipsoid(xh, yh, zh, 0.0, -8.0, 114.0, 8.2, 9.6, 9.8)
    face_cut = (yh < -10.5) & (np.abs(xh) < 7.4) & (zh < 120.5) & (zh > 103.5)
    _fill(canvas, sl_h, xh, yh, zh, (d_ho <= 0.0) & (d_hi > 0.0) & (~face_cut) & (zh >= 103.0), P_HOOD, MAT_CLOTH, seed=51)
    # Pointed peak & back drape of hood
    _cap(canvas, (0.0, -4.0, 126.0), (0.0, 7.5, 118.0), 6.2, 4.0, P_HOOD, MAT_CLOTH, 52)

    # ------------------------------------------------------------------
    # 5. Wide Angled Arms, Turned Coat Cuffs & Sculpted Pale-Blue Hands
    # ------------------------------------------------------------------
    # Right arm (-X) angled clearly outward so anchor sits cleanly beside right boot!
    r_sh = (-18.0, -2.0, 97.0)
    r_el = (-25.5, -5.0, 77.0)
    r_ha = (-29.5, -10.5, 58.0)
    _cap(canvas, r_sh, r_el, 5.4, 4.6, P_COAT, MAT_CLOTH, 55)
    _cap(canvas, r_el, r_ha, 4.6, 4.2, P_COAT_RUST, MAT_CLOTH, 56)
    _ell(canvas, (-28.5, -9.2, 62.5), (5.4, 5.2, 3.0), P_COAT_RUST, MAT_CLOTH, 57)  # Ragged sleeve cuff
    _ell(canvas, r_ha, (3.8, 3.8, 3.8), P_SKIN, MAT_SKIN, 58)

    # Left arm (+X) angled out with wide splayed pale-blue fingers beside lantern
    l_sh = (18.0, -2.0, 97.0)
    l_el = (25.0, -4.5, 77.0)
    l_ha = (29.5, -9.0, 58.5)
    _cap(canvas, l_sh, l_el, 5.4, 4.6, P_COAT, MAT_CLOTH, 59)
    _cap(canvas, l_el, l_ha, 4.6, 4.2, P_COAT, MAT_CLOTH, 60)
    _ell(canvas, (28.5, -8.0, 63.0), (5.4, 5.2, 3.0), P_COAT_RUST, MAT_CLOTH, 61)
    _ell(canvas, l_ha, (3.8, 3.4, 3.8), P_SKIN, MAT_SKIN, 62)
    for fi, (fx, fz) in enumerate(((-2.4, -5.2), (-0.4, -6.0), (1.8, -5.5), (4.2, -3.2))):
        _cap(canvas, l_ha, (l_ha[0] + fx, l_ha[1] - 1.2, l_ha[2] + fz), 1.25, 0.85, P_SKIN, MAT_SKIN, 63 + fi)

    # ------------------------------------------------------------------
    # 6. Saturated Emerald-Teal Brass Storm-Lantern at Left Hip (+X)
    # ------------------------------------------------------------------
    lan_c = (18.5, -13.5, 49.0)
    # Hanging ring from belt
    _cap(canvas, (15.5, -11.5, 64.0), (lan_c[0], lan_c[1], lan_c[2] + 8.5), 1.4, 1.4, P_BRASS, MAT_GOLD, 70)
    # Stepped brass dome roof & octagonal base
    _ell(canvas, (lan_c[0], lan_c[1], lan_c[2] + 7.2), (6.0, 6.0, 2.4), P_BRASS, MAT_GOLD, 71)
    _ell(canvas, (lan_c[0], lan_c[1], lan_c[2] + 9.2), (3.4, 3.4, 1.8), P_BRASS, MAT_GOLD, 72)
    _ell(canvas, (lan_c[0], lan_c[1], lan_c[2] - 7.0), (6.4, 6.4, 2.2), P_BRASS, MAT_GOLD, 73)
    # Glowing emerald-teal lantern core
    _cap(canvas, (lan_c[0], lan_c[1], lan_c[2] - 5.2), (lan_c[0], lan_c[1], lan_c[2] + 5.2), 4.6, 4.6, P_LANTERN, MAT_EMISSIVE, 74)
    # Crisp thin vertical brass cage mullions
    for ang in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
        mx = lan_c[0] + math.cos(ang) * 5.2
        my = lan_c[1] + math.sin(ang) * 5.2
        _cap(canvas, (mx, my, lan_c[2] - 6.5), (mx, my, lan_c[2] + 6.5), 1.0, 1.0, P_BRASS, MAT_GOLD, 75)

    # ------------------------------------------------------------------
    # 7. Large Weathered Rusty-Bronze Ship's Anchor with Sharp Triangular Flukes
    # ------------------------------------------------------------------
    a_top = (r_ha[0] - 1.0, r_ha[1] - 1.5, r_ha[2] + 2.0)
    a_bot = (-46.0, -18.0, 8.0)
    # Anchor eye ring gripped in right fist
    _ell(canvas, (a_top[0] + 0.5, a_top[1], a_top[2] + 4.5), (4.2, 2.4, 5.2), P_ANCHOR, MAT_STEEL, 80)
    # Clean straight tapered anchor shank
    _cap(canvas, a_top, a_bot, 2.5, 3.4, P_ANCHOR, MAT_STEEL, 81)
    # Straight thick wooden/iron crossbar stock
    stock_c = (a_top[0] - 5.5, a_top[1] - 2.0, a_top[2] - 11.5)
    _cap(canvas, (stock_c[0] - 13.0, stock_c[1] + 5.0, stock_c[2] + 2.5),
         (stock_c[0] + 11.0, stock_c[1] - 6.0, stock_c[2] - 2.5), 2.3, 2.3, P_ANCHOR, MAT_STEEL, 82)
    # Sweeping crescent arms
    ml = (a_bot[0] - 13.5, a_bot[1] - 1.0, a_bot[2] + 6.5)
    tl = (a_bot[0] - 19.0, a_bot[1] - 2.5, a_bot[2] + 26.0)
    mr = (a_bot[0] + 13.5, a_bot[1] - 6.0, a_bot[2] + 4.5)
    tr = (a_bot[0] + 20.5, a_bot[1] - 9.0, a_bot[2] + 21.5)
    _cap(canvas, a_bot, ml, 3.5, 2.9, P_ANCHOR, MAT_STEEL, 83)
    _cap(canvas, ml, tl, 2.9, 1.5, P_ANCHOR, MAT_STEEL, 84)
    _cap(canvas, a_bot, mr, 3.5, 2.9, P_ANCHOR, MAT_STEEL, 85)
    _cap(canvas, mr, tr, 2.9, 1.5, P_ANCHOR, MAT_STEEL, 86)
    # Sharp spear-head barbed flukes at both tips
    _cap(canvas, (tl[0] + 2.0, tl[1], tl[2] - 6.0), (tl[0] - 1.5, tl[1], tl[2] + 6.0), 4.6, 0.8, P_ANCHOR, MAT_STEEL, 87)
    _cap(canvas, (tr[0] - 2.5, tr[1] + 1.0, tr[2] - 5.5), (tr[0] + 2.0, tr[1] - 1.0, tr[2] + 5.5), 4.6, 0.8, P_ANCHOR, MAT_STEEL, 88)

    return canvas, lan_c


def build_beveled_voxel_mesh(canvas: VoxelCanvas, vox_size: float):
    """Build crisp discrete micro-beveled voxel cubes (solid + emissive) with Cycles AO shader."""
    xs, ys, zs = canvas.coords()
    idx = np.where(canvas.occ)
    zmin_v = float(zs[0, 0, idx[2].min()])
    cx_v = 0.5 * (float(xs[idx[0].min(), 0, 0]) + float(xs[idx[0].max(), 0, 0]))
    cy_v = 0.5 * (float(ys[0, idx[1].min(), 0]) + float(ys[0, idx[1].max(), 0]))

    def _make_obj(name: str, mask: np.ndarray, is_emissive: bool):
        bm = bmesh.new()
        col_layer = bm.loops.layers.color.new("Col")
        nx, ny, nz = mask.shape
        pts = np.argwhere(mask)
        half = vox_size * 0.5
        dirs = (
            ((1, 0, 0),  ((half, -half, -half), (half, half, -half), (half, half, half), (half, -half, half))),
            ((-1, 0, 0), ((-half, half, -half), (-half, -half, -half), (-half, -half, half), (-half, half, half))),
            ((0, 1, 0),  ((half, half, -half), (-half, half, -half), (-half, half, half), (half, half, half))),
            ((0, -1, 0), ((-half, -half, -half), (half, -half, -half), (half, -half, half), (-half, -half, half))),
            ((0, 0, 1),  ((-half, -half, half), (half, -half, half), (half, half, half), (-half, half, half))),
            ((0, 0, -1), ((-half, half, -half), (half, half, -half), (half, -half, -half), (-half, -half, -half))),
        )
        for ix, iy, iz in pts:
            px = (float(xs[ix, 0, 0]) - cx_v) * vox_size
            py = (float(ys[0, iy, 0]) - cy_v) * vox_size
            pz = (float(zs[0, 0, iz]) - zmin_v) * vox_size
            rgba = (float(canvas.rgb[ix, iy, iz, 0]), float(canvas.rgb[ix, iy, iz, 1]), float(canvas.rgb[ix, iy, iz, 2]), 1.0)
            for (dx, dy, dz), corners in dirs:
                nx_i, ny_i, nz_i = ix + dx, iy + dy, iz + dz
                if 0 <= nx_i < nx and 0 <= ny_i < ny and 0 <= nz_i < nz and mask[nx_i, ny_i, nz_i]:
                    continue
                vs = [bm.verts.new((px + c[0], py + c[1], pz + c[2])) for c in corners]
                f = bm.faces.new(vs)
                for loop in f.loops:
                    loop[col_layer] = rgba

        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=vox_size * 0.01)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)

        if not is_emissive:
            bev = obj.modifiers.new("VoxelBevel", "BEVEL")
            bev.width = vox_size * 0.09
            bev.segments = 1
            bev.limit_method = "ANGLE"
            bev.angle_limit = math.radians(30.0)

        mat = bpy.data.materials.new(f"{name}_Mat")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        attr = nt.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = "Col"

        if is_emissive:
            bsdf.inputs["Base Color"].default_value = (0.12, 0.92, 0.84, 1.0)
            nt.links.new(attr.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 2.4
        else:
            bsdf.inputs["Roughness"].default_value = 0.64
            bsdf.inputs["Specular IOR Level"].default_value = 0.38
            ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
            ao.samples = 16
            ao.inputs["Distance"].default_value = vox_size * 7.5
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position = 0.16
            ramp.color_ramp.elements[0].color = (0.18, 0.20, 0.26, 1.0)
            ramp.color_ramp.elements[1].position = 0.90
            ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 0.92
            nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
            nt.links.new(attr.outputs["Color"], mix.inputs[6])
            nt.links.new(ramp.outputs["Color"], mix.inputs[7])
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

        nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
        obj.data.materials.append(mat)
        return obj

    m_em = canvas.occ & (canvas.mat == np.uint8(MAT_EMISSIVE))
    m_sol = canvas.occ & (~m_em)
    o_sol = _make_obj("Mariner128Solid", m_sol, False)
    o_em = _make_obj("Mariner128Glow", m_em, True)
    return (o_sol, o_em), (cx_v, cy_v, zmin_v)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    canvas, lan_v = build_128v_drowned_mariner()

    scene = setup_dark_studio_scene(samples=32)
    if "KeySun" in bpy.data.lights:
        bpy.data.lights["KeySun"].energy = 3.85
        bpy.data.lights["KeySun"].color = (1.0, 0.93, 0.82)
        bpy.data.lights["KeySun"].angle = math.radians(9.0)
    if "FillSun" in bpy.data.lights:
        bpy.data.lights["FillSun"].energy = 0.85
        bpy.data.lights["FillSun"].color = (0.58, 0.75, 0.96)
    if "RimSun" in bpy.data.lights:
        bpy.data.lights["RimSun"].energy = 1.90
        bpy.data.lights["RimSun"].color = (0.72, 0.94, 1.0)

    _objs, (cx_v, cy_v, zmin_v) = build_beveled_voxel_mesh(canvas, VOX_SIZE)

    # Saturated emerald-teal lantern point light casting eerie glow onto coat hem & left hand
    lx = (lan_v[0] - cx_v) * VOX_SIZE
    ly = (lan_v[1] - cy_v) * VOX_SIZE
    lz = (lan_v[2] - zmin_v) * VOX_SIZE
    pt_data = bpy.data.lights.new("LanternGlowLight", type="POINT")
    pt_data.energy = 16.0
    pt_data.color = (0.14, 1.0, 0.88)
    pt_data.shadow_soft_size = 0.09
    pt_obj = bpy.data.objects.new("LanternGlowLight", pt_data)
    pt_obj.location = (lx + 0.02, ly - 0.05, lz)
    bpy.context.collection.objects.link(pt_obj)

    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.0, 0.0))
    bpy.context.active_object.is_shadow_catcher = True

    p_render = os.path.join(OUT_DIR, "option2_mariner_front34.png")
    # Match concept art camera angle (~22 deg azimuth, ~21 deg elevation) so torso/belt/anchor/lantern all read cleanly!
    r, az, el = 6.5, math.radians(22.0), math.radians(21.0)
    z_tgt = 0.83
    cam = (-r * math.cos(el) * math.sin(az), -r * math.cos(el) * math.cos(az), z_tgt + r * math.sin(el))
    render_view(scene, p_render, cam, (0.0, 0.0, z_tgt), res=(540, 540), ortho_scale=1.96)

    ren = C.load_rgba(p_render)
    ref = C.load_rgba(REF_PNG)
    H, W = 540, 540 * 2 + 24
    board = np.zeros((H + 44, W, 4), dtype=np.float32)
    board[..., :3] = np.array([0.11, 0.125, 0.145], dtype=np.float32)
    board[..., 3] = 1.0

    rh, rw = ref.shape[:2]
    y0 = 44 + (540 - rh) // 2
    x0 = (540 - rw) // 2
    board[y0:y0 + rh, x0:x0 + rw] = ref
    board[44:44 + 540, 540 + 24:] = ren

    draw_text_centered(board, "CONCEPT ART TARGET", 270, 14, scale=2, color=(0.90, 0.93, 0.95))
    draw_text_centered(board, "OPTION 2 - 128V MICRO-BEVELED BLENDER", 540 + 24 + 270, 14, scale=2, color=(0.75, 0.96, 0.92))

    out_cmp = os.path.join(OUT_DIR, "option2_magicavoxel_comparison.png")
    C.save_rgba(board, out_cmp)
    print(f"[option2_128v] DONE -> {out_cmp}")


if __name__ == "__main__":
    main()
