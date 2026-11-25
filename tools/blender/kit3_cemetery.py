"""Kit v3 native above-ground Cemetery & Gothic Crypt Mausoleum module (A 2.0 standard):
  - `cemetery` (13 pieces, zero duplication with existing `buildings3/` sheets):
      1. `crypt_mausoleum` (5x3 cell hero centerpiece, lit + fire): weathered grey-slate coursed stone
         gothic mausoleum facing -Y with stepped stone gable roof, stone cross finial, 4 corner spires,
         side arched window & buttresses, olive-moss/ivy vine drapes, sculpted stone skull keystone,
         wide vaulted voussoir archway, deep descending interior stone staircase with arched wall niches
         and 3 warm glowing hanging iron lanterns, 2 crimson-and-gold cross banners, 2 hanging iron
         bracket lanterns, wide front stone steps, and 2 blazing carved stone pedestal braziers.
      2. `grave_1..4` (1x1 cell gothic headstones facing -Y): rounded stepped headstone, carved stone
         cross monument, tall weathered skull headstone, low carved ledger tomb slab.
      3. `iron_fence_L/R` (edge), `iron_fence_post` (vertex), `iron_gate_L/R` (3x1 / 1x3 cell):
         wrought-iron spiked gothic cemetery perimeter on weathered stone curb + open scrolled archway gate.
      4. `dead_tree_1..2` (1x1 cell gnarled leafless dead trees), `standing_stone` (1x1 cell runic monolith).

Visual target: `reference_art/dungeons/crypt_entrance_reference.jpg` (real Cycles + OIDN lighting,
weathered grey-slate masonry matching `kit3_dungeon.py`, olive moss/ivy drapes, crimson-gold banners,
warm glowing lanterns & pedestal braziers).
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import kit3_style as ST  # noqa: E402
import kit3_dungeon as DG  # noqa: E402
from kit3_style import Vox, sub, put, erase, box, rot, hsh, GV  # noqa: E402
from kit3_dungeon import dm, _paint_masonry_face, _stone_chunk, _iron_ring, _rod  # noqa: E402

# --------------------------------------------------------------------------------------------------------------
# Cemetery extension palette (olive moss/ivy, crimson banners, gold trim, dead-tree bark, flame highlights)
# --------------------------------------------------------------------------------------------------------------
CPAL = {
    "moss_mid":     "#58682f",
    "moss_dark":    "#3e4a21",
    "moss_light":   "#6f803c",
    "moss_deep":    "#2c3518",
    "banner_red":   "#7d1f26",
    "banner_dark":  "#561319",
    "banner_gold":  "#c69c3c",
    "bark_mid":     "#3d352f",
    "bark_dark":    "#2a2420",
    "bark_light":   "#524840",
    "flame_white":  "#ffe499",
    "flame_core":   "#ffaf38",
    "flame_tip":    "#e8661c",
    "rune_recess":  "#32373a",
    "dirt_mid":     "#4a4337",
    "dirt_dark":    "#373228",
}
_CIDX = {}


def cm(name):
    """Material index into kit3_style.TONES for cemetery palette entries (falls back to dungeon palette)."""
    if name in CPAL:
        if name not in _CIDX:
            c = ST.hexrgb(CPAL[name])
            ST.TONES.append(np.stack([c, c, c]))
            _CIDX[name] = len(ST.TONES) - 1
        return _CIDX[name]
    return dm(name)


# --------------------------------------------------------------------------------------------------------------
# Shared organic & architectural helpers
# --------------------------------------------------------------------------------------------------------------
def _taper_rod(S, p0, p1, r0, r1, mat_id, tone=0.0, noise=0.03):
    """Tapered round rod from p0 (radius r0) to p1 (radius r1)."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    rmax = max(r0, r1) + GV
    lo, hi = np.minimum(p0, p1) - rmax, np.maximum(p0, p1) + rmax
    s = sub(S, lo[0], hi[0], lo[1], hi[1], max(0.0, lo[2]), hi[2])
    if s is None:
        return
    d = p1 - p0
    L2 = max(float(d @ d), 1e-8)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    t = np.clip(((X - p0[0]) * d[0] + (Y - p0[1]) * d[1] + (Z - p0[2]) * d[2]) / L2, 0.0, 1.0)
    dist = np.sqrt((X - p0[0] - t * d[0]) ** 2 + (Y - p0[1] - t * d[1]) ** 2 + (Z - p0[2] - t * d[2]) ** 2)
    rad = r0 + (r1 - r0) * t
    put(S, s, dist <= rad, mat_id, tone, noise=noise)


def _moss_blob(S, cx, cy, cz, rx, ry, rz, seed=1):
    """Organic olive-moss / ivy voxel clump."""
    s = sub(S, cx - rx - 0.05, cx + rx + 0.05, cy - ry - 0.05, cy + ry + 0.05,
            max(0.0, cz - rz - 0.05), cz + rz + 0.05)
    if s is None:
        return
    X, Y, Z = s.X - cx, s.Y - cy, s.Z - cz
    d = np.sqrt((X / max(rx, 0.02)) ** 2 + (Y / max(ry, 0.02)) ** 2 + (Z / max(rz, 0.02)) ** 2)
    nz = hsh(np.floor(s.X / 0.042), np.floor(s.Y / 0.042), np.floor(s.Z / 0.042), seed)
    mk = (d + (nz - 0.5) * 0.58) <= 1.0
    h2 = hsh(np.floor(s.X / 0.03), np.floor(s.Y / 0.03), np.floor(s.Z / 0.03), seed + 17)
    mm = np.where(Z > rz * 0.25, np.where(h2 > 0.45, cm("moss_light"), cm("moss_mid")),
         np.where(h2 < 0.35, cm("moss_deep"), cm("moss_dark")))
    put(S, s, mk, mm, (nz - 0.5) * 0.14, noise=0.04)


def _ivy_drape(S, x0, x1, y_plane, sign_out, z_top, z_bot, seed=1, thick=0.055):
    """Cascading olive-moss & ivy tendrils hanging down a masonry face."""
    ya = y_plane + sign_out * thick
    yb = y_plane - sign_out * 0.02
    y0, y1 = min(ya, yb), max(ya, yb)
    s = sub(S, x0, x1, y0, y1, max(0.0, z_bot), z_top)
    if s is None:
        return
    # Multiple wavy hanging tendril columns
    u = s.X
    w = max(x1 - x0, 0.1)
    t_z = np.clip((z_top - s.Z) / max(z_top - z_bot, 0.1), 0.0, 1.0)
    wave = 0.5 + 0.5 * np.sin(u * 19.0 + seed * 1.7 + np.sin(s.Z * 9.0 + seed) * 0.8)
    wave2 = hsh(np.floor(u / 0.055), seed + 3)
    reach = 0.28 + 0.72 * (0.55 * wave + 0.45 * wave2)
    # Taper near edges of [x0, x1]
    edge = np.clip(np.minimum(u - x0, x1 - u) / (0.18 * w), 0.0, 1.0)
    reach = reach * (0.35 + 0.65 * edge)
    nz = hsh(np.floor(s.X / 0.035), np.floor(s.Y / 0.035), np.floor(s.Z / 0.035), seed + 9)
    d_out = (s.Y - y_plane) * sign_out
    max_d = thick * (1.0 - 0.55 * t_z) * (0.55 + 0.45 * nz)
    mk = (t_z <= reach) & (d_out >= -0.015) & (d_out <= max_d) & ((nz > 0.22) | (t_z < 0.25))
    mm = np.where(nz > 0.72, cm("moss_light"),
         np.where(nz < 0.36, cm("moss_dark"), cm("moss_mid")))
    put(S, s, mk, mm, (nz - 0.5) * 0.14 - 0.05 * t_z, noise=0.04)


def _hanging_lantern(S, cx, cy, z_hang, z_bot, bracket_y=None, scale=1.0):
    """Wrought-iron hanging cage lantern with warm glowing amber core (glow=True)."""
    mi, mhi = dm("iron"), dm("iron_hi")
    # Optional wall bracket arm from bracket_y to cy at z_hang
    if bracket_y is not None:
        _rod(S, (cx, bracket_y, z_hang), (cx, cy, z_hang), 0.018 * scale, mi, 0.02)
        _rod(S, (cx, bracket_y, z_hang - 0.14 * scale), (cx, (bracket_y + cy) * 0.5, z_hang), 0.014 * scale, mi, 0.02)
        box(S, cx - 0.03 * scale, cx + 0.03 * scale, min(bracket_y, bracket_y - 0.02), max(bracket_y, bracket_y + 0.02),
            z_hang - 0.18 * scale, z_hang + 0.04 * scale, mi, tone=0.02)
        _iron_ring(S, cx, (bracket_y + cy) * 0.55, z_hang - 0.05 * scale, 0.028 * scale, 0.008 * scale, "yz", mhi)

    # Suspension chain from z_hang down to lantern cap
    cap_top = z_bot + 0.25 * scale
    if z_hang > cap_top + 0.01:
        _rod(S, (cx, cy, z_hang), (cx, cy, cap_top), 0.010 * scale, mi, 0.02)

    # Stepped pyramidal iron lantern cap
    r_body = 0.075 * scale
    box(S, cx - r_body * 1.15, cx + r_body * 1.15, cy - r_body * 1.15, cy + r_body * 1.15,
        z_bot + 0.17 * scale, z_bot + 0.20 * scale, mi, tone=0.03)
    box(S, cx - r_body * 0.72, cx + r_body * 0.72, cy - r_body * 0.72, cy + r_body * 0.72,
        z_bot + 0.20 * scale, z_bot + 0.24 * scale, mhi, tone=0.04)
    # Lantern bottom base cup & finial drop
    box(S, cx - r_body * 1.05, cx + r_body * 1.05, cy - r_body * 1.05, cy + r_body * 1.05,
        z_bot + 0.01 * scale, z_bot + 0.04 * scale, mi, tone=0.02)
    box(S, cx - 0.02 * scale, cx + 0.02 * scale, cy - 0.02 * scale, cy + 0.02 * scale,
        z_bot - 0.02 * scale, z_bot + 0.01 * scale, mi, tone=0.02)

    # Warm glowing amber glass core (glow=True)
    r_g = r_body * 0.72
    s = sub(S, cx - r_g, cx + r_g, cy - r_g, cy + r_g, z_bot + 0.04 * scale, z_bot + 0.17 * scale)
    if s is not None:
        t = (s.Z - (z_bot + 0.04 * scale)) / max(0.13 * scale, 1e-4)
        rad = np.hypot(s.X - cx, s.Y - cy)
        mm = np.where((t > 0.25) & (t < 0.78) & (rad < r_g * 0.65), cm("flame_white"),
             np.where(t > 0.15, dm("glow_core"), dm("glow_ember")))
        put(S, s, np.ones(s.shape, bool), mm, 0.0, glow=True, noise=0.03)

    # 4 corner wrought-iron cage bars
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx = cx + sx * r_body * 0.92
            by = cy + sy * r_body * 0.92
            box(S, bx - 0.011 * scale, bx + 0.011 * scale, by - 0.011 * scale, by + 0.011 * scale,
                z_bot + 0.03 * scale, z_bot + 0.18 * scale, mi, tone=0.02)


def _sculpt_flame(S, cx, cy, z0, height=0.38, radius=0.125, seed=1):
    """Rich sculpted voxel flame with bright white-yellow core, warm orange body, and ember tips (glow=True)."""
    s = sub(S, cx - radius * 1.25, cx + radius * 1.25, cy - radius * 1.25, cy + radius * 1.25,
            z0, z0 + height + 0.02)
    if s is None:
        return
    t = np.clip((s.Z - z0) / max(height, 1e-4), 0.0, 1.0)
    ang = np.arctan2(s.Y - cy, s.X - cx)
    rad = np.hypot(s.X - cx, s.Y - cy)
    # Multi-tongue flicker profile
    flick = 0.24 * radius * np.sin(ang * 3.0 + t * 7.5 + seed) * t + \
            0.14 * radius * np.cos(ang * 5.0 - t * 11.0 + seed * 2) * (t ** 0.7)
    prof = radius * np.where(t < 0.22, 0.85 + 0.65 * t, (1.0 - (t - 0.22) / 0.78) ** 0.78) + flick
    mk = rad <= np.maximum(prof, 0.0)
    mm = np.where((t < 0.42) & (rad < radius * 0.48), cm("flame_white"),
         np.where(t < 0.68, cm("flame_core"), cm("flame_tip")))
    put(S, s, mk, mm, 0.0, glow=True, noise=0.04)


def _stone_cross_finial(S, cx, cy, z0, h=0.64, w=0.36, thick=0.11, facing_y=True):
    """Carved weathered stone gothic cross finial (mounted on roof apex or grave monument)."""
    # Stepped square plinth
    box(S, cx - 0.15, cx + 0.15, cy - 0.13, cy + 0.13, z0, z0 + 0.09, dm("stone_dark"), tone=-0.04, noise=0.03)
    box(S, cx - 0.11, cx + 0.11, cy - 0.10, cy + 0.10, z0 + 0.09, z0 + 0.16, dm("stone_mid"), tone=0.0, noise=0.03)
    # Vertical shaft
    ht = thick * 0.5
    if facing_y:
        box(S, cx - ht, cx + ht, cy - ht * 0.9, cy + ht * 0.9, z0 + 0.14, z0 + h, dm("stone_light"), tone=0.02, noise=0.03)
        # Horizontal crossbar at ~66% height
        zc = z0 + h * 0.64
        box(S, cx - w * 0.5, cx + w * 0.5, cy - ht * 0.88, cy + ht * 0.88,
            zc - ht * 0.92, zc + ht * 0.92, dm("stone_light"), tone=0.03, noise=0.03)
        # Subtle carved center boss & flared arm tips
        box(S, cx - ht * 1.25, cx + ht * 1.25, cy - ht * 1.05, cy + ht * 1.05,
            zc - ht * 1.15, zc + ht * 1.15, dm("stone_cap"), tone=0.04, noise=0.02)
        for sx in (-1, 1):
            box(S, cx + sx * (w * 0.5 - 0.03), cx + sx * (w * 0.5 + 0.015), cy - ht * 0.95, cy + ht * 0.95,
                zc - ht * 1.1, zc + ht * 1.1, dm("stone_cap"), tone=0.02, noise=0.02)
    else:
        box(S, cx - ht * 0.9, cx + ht * 0.9, cy - ht, cy + ht, z0 + 0.14, z0 + h, dm("stone_light"), tone=0.02, noise=0.03)
        zc = z0 + h * 0.64
        box(S, cx - ht * 0.88, cx + ht * 0.88, cy - w * 0.5, cy + w * 0.5,
            zc - ht * 0.92, zc + ht * 0.92, dm("stone_light"), tone=0.03, noise=0.03)


def _corner_spire(S, cx, cy, z0, h=0.86, base_r=0.17):
    """Stepped gothic stone corner spire/pinnacle finial."""
    # Base pedestal block
    box(S, cx - base_r, cx + base_r, cy - base_r, cy + base_r, z0, z0 + 0.18, dm("stone_mid"), tone=-0.02, noise=0.03)
    # Recessed gothic neck
    r1 = base_r * 0.72
    box(S, cx - r1, cx + r1, cy - r1, cy + r1, z0 + 0.18, z0 + 0.44, dm("stone_dark"), tone=-0.03, noise=0.03)
    # Projecting collar cornice
    r2 = base_r * 0.94
    box(S, cx - r2, cx + r2, cy - r2, cy + r2, z0 + 0.42, z0 + 0.50, dm("stone_cap"), tone=0.04, noise=0.02)
    # Tapered stepped spire tip
    s = sub(S, cx - r1, cx + r1, cy - r1, cy + r1, z0 + 0.50, z0 + h)
    if s is not None:
        t = np.clip((s.Z - (z0 + 0.50)) / max(h - 0.50, 1e-4), 0.0, 1.0)
        hr = r1 * (1.0 - 0.78 * t)
        mk = (np.abs(s.X - cx) <= hr) & (np.abs(s.Y - cy) <= hr)
        mm = np.where(t > 0.72, dm("stone_cap"), dm("stone_light"))
        put(S, s, mk, mm, 0.02 * t, noise=0.03)


def _stone_skull(S, cx, y_face, cz, scale=1.0):
    """Sculpted voxel stone skull keystone mounted on the -Y facade."""
    rw, rh, rd = 0.25 * scale, 0.30 * scale, 0.16 * scale
    s = sub(S, cx - rw - 0.03, cx + rw + 0.03, y_face - rd - 0.03, y_face + 0.06,
            cz - rh - 0.03, cz + rh + 0.03)
    if s is None:
        return
    X = (s.X - cx) / scale
    Y = (s.Y - y_face) / scale     # negative = proud outward toward -Y
    Z = (s.Z - cz) / scale

    # Rounded cranium dome (upper half)
    cran = ((X / 0.23) ** 2 + ((Y + 0.02) / 0.15) ** 2 + ((Z - 0.07) / 0.21) ** 2) <= 1.0
    # Slightly protruding brow ridge
    brow = (np.abs(X) <= 0.19) & (Z >= 0.02) & (Z <= 0.09) & (Y >= -0.155) & (Y <= 0.02)
    # Cheekbones / zygomatic arch
    cheek = (np.abs(X) >= 0.08) & (np.abs(X) <= 0.21) & (Z >= -0.09) & (Z <= 0.02) & (Y >= -0.14) & (Y <= 0.02)
    # Tapered upper jaw / teeth block
    jaw = (np.abs(X) <= 0.135) & (Z >= -0.25) & (Z <= -0.06) & (Y >= -0.135) & (Y <= 0.02)

    solid = (cran | brow | cheek | jaw) & (Y <= 0.04)

    # Carve deep dark eye sockets
    eye_l = ((X + 0.085) / 0.058) ** 2 + ((Z - 0.005) / 0.055) ** 2 <= 1.0
    eye_r = ((X - 0.085) / 0.058) ** 2 + ((Z - 0.005) / 0.055) ** 2 <= 1.0
    eyes = (eye_l | eye_r) & (Y < -0.055)

    # Carve triangular nasal cavity
    nose = (np.abs(X) <= 0.038 * np.clip(1.0 - (Z + 0.115) / 0.09, 0.2, 1.0)) & \
           (Z >= -0.125) & (Z <= -0.035) & (Y < -0.065)

    # Vertical carved teeth slots along lower jaw
    teeth_gap = (Z <= -0.15) & (Z >= -0.25) & (Y < -0.085) & (
        (np.abs(np.abs(X) - 0.032) < 0.011) | (np.abs(np.abs(X) - 0.088) < 0.011)
    )
    # Hollow socket back
    carve = eyes | nose | teeth_gap
    keep = solid & (~carve)

    # Dark cavity backdrop inside eyes & nose so sockets read crisply from isometric camera
    cavity_back = (eye_l | eye_r | nose) & (Y >= -0.06) & (Y <= -0.02)
    mm = np.where(cavity_back, dm("void"),
         np.where(Z > 0.10, dm("stone_cap"),
         np.where(Z < -0.14, dm("stone_mid"), dm("stone_light"))))
    tone = np.where(cavity_back, -0.15, np.where(Y < -0.11, 0.05, 0.0))
    erase(S, s, solid & carve)
    put(S, s, keep | cavity_back, mm, tone, noise=0.025)


def _banner(S, cx, y_face, z_top, height=0.88, width=0.28):
    """Hanging crimson-and-gold gothic cross banner with iron crossbar and swallowtail hem."""
    hw = width * 0.5
    # Iron mounting crossbar & finial knobs
    box(S, cx - hw - 0.05, cx + hw + 0.05, y_face - 0.045, y_face + 0.01,
        z_top - 0.025, z_top + 0.025, dm("iron"), tone=0.03)
    for sx in (-1, 1):
        box(S, cx + sx * (hw + 0.04), cx + sx * (hw + 0.075), y_face - 0.055, y_face + 0.01,
            z_top - 0.035, z_top + 0.035, dm("iron_hi"), tone=0.04)

    # Banner cloth with gentle vertical folds & pointed swallowtail bottom
    s = sub(S, cx - hw, cx + hw, y_face - 0.06, y_face + 0.01, z_top - height, z_top - 0.015)
    if s is None:
        return
    u = (s.X - cx) / hw                # -1..+1
    v = (z_top - s.Z) / height         # 0 (top) .. 1 (bottom)
    # Swallowtail / pointed gothic hem
    hem_v = 1.0 - 0.16 * np.abs(u)
    wave_y = y_face - 0.025 - 0.014 * np.cos(u * math.pi * 2.0) * (0.3 + 0.7 * v)
    in_cloth = (v <= hem_v) & (np.abs(s.Y - wave_y) <= 0.018)

    # Gold border & centered gothic cross emblem
    gold_border = (np.abs(u) > 0.84) | (v < 0.06) | (np.abs(v - hem_v) < 0.055)
    cz_v = 0.44
    cross_v = (np.abs(u) < 0.14) & (np.abs(v - cz_v) < 0.21)
    cross_h = (np.abs(u) < 0.48) & (np.abs(v - (cz_v - 0.04)) < 0.055)
    # Small gold flare bars at cross ends
    cross_tips = ((np.abs(np.abs(u) - 0.44) < 0.08) & (np.abs(v - (cz_v - 0.04)) < 0.10)) | \
                 ((np.abs(u) < 0.22) & (np.abs(v - (cz_v - 0.20)) < 0.045)) | \
                 ((np.abs(u) < 0.22) & (np.abs(v - (cz_v + 0.20)) < 0.045))
    is_gold = gold_border | cross_v | cross_h | cross_tips

    mm = np.where(is_gold, cm("banner_gold"),
         np.where(np.cos(u * math.pi * 2.0) < -0.25, cm("banner_dark"), cm("banner_red")))
    tone = np.where(is_gold, 0.04, -0.06 * v + 0.03 * np.cos(u * math.pi * 2.0))
    put(S, s, in_cloth, mm, tone, noise=0.025)


# --------------------------------------------------------------------------------------------------------------
# 1. Hero Piece: Gothic Crypt Mausoleum (`crypt_mausoleum`, 5x3 cells, facing -Y)
# --------------------------------------------------------------------------------------------------------------
def crypt_mausoleum():
    """Chunky weathered grey-slate Gothic Crypt Mausoleum matching `crypt_entrance_reference.jpg`.
    Facing -Y (bottom-left L front) with visible +X arched window side wall, stepped stone gable roof,
    stone cross apex, 4 corner spires, olive-moss/ivy drapes, sculpted skull keystone, wide vaulted
    voussoir archway, deep descending interior staircase with arched wall niches & 3 hanging glowing
    lanterns, 2 crimson-gold cross banners, 2 hanging bracket lanterns, wide front stone steps,
    and 2 blazing carved stone pedestal braziers."""
    S = Vox(-2.08, 2.08, -1.72, 1.24, 4.22)

    bx0, bx1 = -1.84, 1.84
    by0, by1 = -1.12, 1.04
    z_wall = 2.30
    z_apex = 3.52

    # --- 1. Main masonry body ---
    box(S, bx0, bx1, by0, by1, 0.0, z_wall, dm("stone_mid"), tone=-0.04, noise=0.03)
    # Paint coursed weathered stone faces on all 4 sides
    _paint_masonry_face(S, "-y", by0, bx0, bx1, 0.0, z_wall, seed=301, proud_prob=0.38, chip_prob=0.20)
    _paint_masonry_face(S, "+y", by1, bx0, bx1, 0.0, z_wall, seed=311, proud_prob=0.25, chip_prob=0.14)
    _paint_masonry_face(S, "+x", bx1, by0, by1, 0.0, z_wall, seed=321, proud_prob=0.38, chip_prob=0.20)
    _paint_masonry_face(S, "-x", bx0, by0, by1, 0.0, z_wall, seed=331, proud_prob=0.30, chip_prob=0.16)

    # Heavy stepped base plinth around the body
    box(S, bx0 - 0.07, bx1 + 0.07, by0 - 0.07, by1 + 0.07, 0.0, 0.34, dm("stone_dark"), tone=-0.06, noise=0.03)
    box(S, bx0 - 0.04, bx1 + 0.04, by0 - 0.04, by1 + 0.04, 0.34, 0.42, dm("stone_cap"), tone=-0.02, noise=0.02)

    # Corner pilasters / buttresses (front & back corners)
    for sx in (-1, 1):
        px0 = bx0 - 0.06 if sx < 0 else bx1 - 0.34
        px1 = bx0 + 0.34 if sx < 0 else bx1 + 0.06
        for sy in (-1, 1):
            py0 = by0 - 0.08 if sy < 0 else by1 - 0.34
            py1 = by0 + 0.34 if sy < 0 else by1 + 0.08
            box(S, px0, px1, py0, py1, 0.0, z_wall, dm("stone_mid"), tone=-0.02, noise=0.03)
            # Pilaster base plinth & capital molding
            box(S, px0 - 0.03, px1 + 0.03, py0 - 0.03, py1 + 0.03, 0.0, 0.42, dm("stone_dark"), tone=-0.05, noise=0.03)
            box(S, px0 - 0.04, px1 + 0.04, py0 - 0.04, py1 + 0.04, z_wall - 0.22, z_wall - 0.12,
                dm("stone_cap"), tone=0.02, noise=0.02)
        # Sculpt masonry joints on front pilaster faces
        _paint_masonry_face(S, "-y", by0 - 0.08, px0, px1, 0.42, z_wall - 0.22, seed=341 + (sx > 0) * 7,
                            depth=0.04, proud_prob=0.35, chip_prob=0.16)
        _paint_masonry_face(S, "+x" if sx > 0 else "-x", bx1 + 0.06 if sx > 0 else bx0 - 0.06,
                            by0 - 0.08, by0 + 0.34, 0.42, z_wall - 0.22, seed=351 + (sx > 0) * 7,
                            depth=0.04, proud_prob=0.35, chip_prob=0.16)

    # --- 2. Side wall gothic arched windows & buttresses (+X and -X) ---
    for sx in (1, -1):
        x_wall = bx1 if sx > 0 else bx0
        # Flanking side buttresses at y = -0.54 and y = +0.44
        for by_c in (-0.54, 0.44):
            bx_a = x_wall - 0.04 if sx > 0 else x_wall - 0.14
            bx_b = x_wall + 0.14 if sx > 0 else x_wall + 0.04
            box(S, bx_a, bx_b, by_c - 0.12, by_c + 0.12, 0.0, z_wall - 0.14, dm("stone_mid"), tone=-0.02, noise=0.03)
            box(S, bx_a - (0.0 if sx > 0 else 0.03), bx_b + (0.03 if sx > 0 else 0.0),
                by_c - 0.14, by_c + 0.14, 0.0, 0.56, dm("stone_dark"), tone=-0.05, noise=0.03)
        # Recessed gothic arched window centered at y = -0.05
        wy_c, wr_in, wz_sill, wz_spr = -0.05, 0.34, 0.72, 1.56
        wx0 = x_wall - 0.26 if sx > 0 else x_wall - 0.04
        wx1 = x_wall + 0.04 if sx > 0 else x_wall + 0.26
        sw = sub(S, wx0, wx1, wy_c - wr_in, wy_c + wr_in, wz_sill, wz_spr + wr_in + 0.02)
        if sw is not None:
            op = (sw.Z < wz_spr) | (np.hypot(sw.Y - wy_c, sw.Z - wz_spr) <= wr_in)
            erase(S, sw, op)
            # Dark recessed window backing
            back_x = (sw.X <= x_wall - 0.18) if sx > 0 else (sw.X >= x_wall + 0.18)
            put(S, sw, op & back_x, dm("void"), -0.08, noise=0.02)
        # Window stone mullion & horizontal transom + sill
        xm0 = x_wall - 0.16 if sx > 0 else x_wall + 0.06
        xm1 = x_wall - 0.06 if sx > 0 else x_wall + 0.16
        box(S, xm0, xm1, wy_c - 0.04, wy_c + 0.04, wz_sill, wz_spr + wr_in - 0.02, dm("stone_mid"), tone=-0.02, noise=0.02)
        box(S, xm0, xm1, wy_c - wr_in, wy_c + wr_in, 1.34, 1.42, dm("stone_mid"), tone=-0.02, noise=0.02)
        # Projecting stone sill & arch hood molding
        xs0 = x_wall - 0.04 if sx > 0 else x_wall - 0.09
        xs1 = x_wall + 0.09 if sx > 0 else x_wall + 0.04
        box(S, xs0, xs1, wy_c - wr_in - 0.08, wy_c + wr_in + 0.08, wz_sill - 0.08, wz_sill + 0.02,
            dm("stone_cap"), tone=0.02, noise=0.02)
        sa = sub(S, xs0, xs1, wy_c - wr_in - 0.12, wy_c + wr_in + 0.12, wz_spr - 0.02, wz_spr + wr_in + 0.14)
        if sa is not None:
            dist = np.hypot(sa.Y - wy_c, sa.Z - wz_spr)
            put(S, sa, (sa.Z >= wz_spr) & (dist >= wr_in) & (dist <= wr_in + 0.11),
                dm("stone_light"), 0.02, noise=0.03)

    # --- 3. Stepped Stone Entablature Cornice ---
    box(S, bx0 - 0.11, bx1 + 0.11, by0 - 0.14, by1 + 0.10, z_wall - 0.14, z_wall - 0.02,
        dm("stone_dark"), tone=-0.02, noise=0.02)
    box(S, bx0 - 0.16, bx1 + 0.16, by0 - 0.19, by1 + 0.14, z_wall - 0.02, z_wall + 0.11,
        dm("stone_cap"), tone=0.03, noise=0.03)

    # --- 4. Stepped Stone Gable Roof & Front/Rear Pediments ---
    # Solid stepped stone gable roof spanning y in [by0 - 0.08, by1 + 0.08] with weathered hand-laid stone blocks
    n_tiers = 8
    roof_h = z_apex - (z_wall + 0.08)
    tier_h = roof_h / n_tiers
    for ti in range(n_tiers):
        zt0 = z_wall + 0.08 + ti * tier_h
        zt1 = zt0 + tier_h + 0.01
        hw = 1.92 * (1.0 - ti / (n_tiers + 0.35))
        # Stepped stone roof blocks with staggered Y-joints, X-course joints, beveled edges & weathered chips
        sr = sub(S, -hw, hw, by0 - 0.06, by1 + 0.06, zt0, zt1)
        if sr is not None:
            stag = (ti % 3) * 0.13
            uy = (sr.Y + 1.5 + stag) / 0.32
            iy = np.floor(uy)
            fy = uy - iy
            ux = (sr.X + 2.0) / 0.42
            ix = np.floor(ux)
            fx = ux - ix
            dy_e = np.minimum(fy, 1.0 - fy)
            dx_e = np.minimum(fx, 1.0 - fx)
            top_band = sr.Z >= zt1 - 2.2 * GV
            edge_band = np.abs(np.abs(sr.X) - hw) < 3.0 * GV
            is_j = ((fy < 0.075) | (fx < 0.065)) & (top_band | edge_band)
            bh = hsh(ix, iy, ti + 401)
            chip = (hsh(np.floor(sr.X / 0.05), np.floor(sr.Y / 0.05), ti + 431) < 0.18) & \
                   ((dy_e < 0.14) | (dx_e < 0.14) | edge_band) & (sr.Z >= zt1 - 1.5 * GV)
            carve = (is_j & (sr.Z >= zt1 - 1.2 * GV)) | chip
            mm = np.where(is_j, dm("mortar"),
                 np.where(bh > 0.65, dm("stone_cap"),
                 np.where(bh < 0.30, dm("stone_dark"),
                 np.where(bh > 0.48, dm("stone_light"), dm("stone_mid")))))
            tone = np.where(is_j, -0.08, (bh - 0.5) * 0.18 + np.where(top_band, 0.02, 0.0))
            put(S, sr, ~carve, mm, tone, noise=0.035)

    # Front pediment recessed tympanum & projecting raking stone cornice
    sp = sub(S, -1.96, 1.96, by0 - 0.24, by0 + 0.04, z_wall + 0.06, z_apex + 0.14)
    if sp is not None:
        slope_z = z_apex - np.abs(sp.X) * ((z_apex - (z_wall + 0.10)) / 1.92)
        # Step the slope into crisp masonry blocks
        step_z = z_wall + 0.10 + np.floor((slope_z - (z_wall + 0.10)) / 0.11) * 0.11 + 0.11
        in_tri = (sp.Z >= z_wall + 0.10) & (sp.Z <= step_z)
        # Raking outer cornice band
        raking = in_tri & (sp.Z >= step_z - 0.18) & (sp.Y >= by0 - 0.22) & (sp.Y <= by0 + 0.02)
        # Recessed tympanum wall
        tymp = in_tri & (~raking) & (sp.Y >= by0 - 0.08) & (sp.Y <= by0 + 0.02)
        # Carve recessed decorative frieze slots in left/right tympanum wings
        frieze = tymp & (sp.Y < by0 - 0.01) & (np.abs(sp.X) >= 0.44) & (np.abs(sp.X) <= 1.15) & \
                 (sp.Z >= z_wall + 0.16) & (sp.Z <= z_wall + 0.46) & \
                 ((((sp.X + 2.0) / 0.16) % 1.0) > 0.35)
        erase(S, sp, in_tri & (sp.Y < by0 - 0.08) & (~raking))
        erase(S, sp, frieze)
        put(S, sp, raking, dm("stone_cap"), 0.04, noise=0.03)
        put(S, sp, tymp & (~frieze), dm("stone_dark"), -0.05, noise=0.03)

    # Central stone cross finial at front gable apex + smaller rear apex pinnacle + 4 corner spires
    _stone_cross_finial(S, 0.0, by0 - 0.14, z_apex - 0.02, h=0.72, w=0.44, thick=0.135, facing_y=True)
    _corner_spire(S, 0.0, by1 - 0.08, z_apex - 0.04, h=0.58, base_r=0.14)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _corner_spire(S, sx * 1.66, by0 + 0.06 if sy < 0 else by1 - 0.10, z_wall + 0.08, h=0.88, base_r=0.17)

    # --- 5. Wide Vaulted Stone Archway & Deep Descending Interior Staircase ---
    r_arch = 0.76
    z_spring = 1.32
    z_thresh = 0.44
    # Carve deep barrel-vaulted interior chamber from front face (y = by0 - 0.16) back to y = +0.86
    si = sub(S, -r_arch, r_arch, by0 - 0.16, 0.86, 0.02, z_spring + r_arch + 0.02)
    if si is not None:
        in_arch_prof = (np.abs(si.X) <= r_arch) & ((si.Z < z_spring) | (np.hypot(si.X, si.Z - z_spring) <= r_arch))
        erase(S, si, in_arch_prof)

    # Dark back wall at y = +0.84..+1.02 so interior has crisp dark depth
    box(S, -r_arch - 0.06, r_arch + 0.06, 0.82, 0.96, 0.0, z_spring + r_arch + 0.06, dm("void"), tone=-0.10, noise=0.02)

    # Interior descending stone staircase (9 wide worn steps descending from y=-0.95, z=0.46 down to y=+0.76, z=0.03)
    n_in_steps = 9
    y_st_start, y_st_end = -0.96, 0.78
    step_dy = (y_st_end - y_st_start) / n_in_steps
    for k in range(n_in_steps):
        yk0 = y_st_start + k * step_dy
        yk1 = yk0 + step_dy + 0.02
        zk = z_thresh - k * ((z_thresh - 0.04) / n_in_steps)
        box(S, -r_arch, r_arch, yk0, yk1, 0.0, zk,
            dm("flag_mid") if (k % 2 == 0) else dm("flag_dark"), tone=-0.05 - 0.015 * k, noise=0.03)
        # Worn step nosing lip
        box(S, -r_arch, r_arch, yk0 - 0.01, yk0 + 0.03, max(0.0, zk - 0.03), zk,
            dm("flag_light"), tone=-0.04 - 0.012 * k, noise=0.02)

    # Low stone stairwell side balustrade/banister descending along left interior wall (as in reference!)
    for k in range(n_in_steps - 1):
        yk0 = y_st_start + k * step_dy
        yk1 = yk0 + step_dy + 0.01
        zk = z_thresh - k * ((z_thresh - 0.04) / n_in_steps)
        box(S, -r_arch, -r_arch + 0.12, yk0, yk1, zk, zk + 0.34, dm("stone_dark"), tone=-0.06, noise=0.03)
        box(S, -r_arch - 0.01, -r_arch + 0.14, yk0, yk1, zk + 0.32, zk + 0.38, dm("stone_mid"), tone=-0.02, noise=0.02)

    # Recessed gothic arched wall niches along the left (-X) and right (+X) interior stairwell walls
    for ni, ny_c in enumerate((-0.58, -0.04, 0.48)):
        nz_base = z_thresh - ni * 0.14 + 0.22
        for sx in (-1, 1):
            nx0 = -r_arch - 0.14 if sx < 0 else r_arch
            nx1 = -r_arch + 0.02 if sx < 0 else r_arch + 0.14
            sn = sub(S, nx0, nx1, ny_c - 0.18, ny_c + 0.18, nz_base, nz_base + 0.68)
            if sn is not None:
                op = (sn.Z < nz_base + 0.44) | (np.hypot(sn.Y - ny_c, sn.Z - (nz_base + 0.44)) <= 0.18)
                erase(S, sn, op)
                back = (sn.X <= -r_arch - 0.10) if sx < 0 else (sn.X >= r_arch + 0.10)
                put(S, sn, op & back, dm("stone_deep"), -0.10, noise=0.02)
            # Small arched trim molding around niche
            box(S, nx0, nx1, ny_c - 0.21, ny_c - 0.17, nz_base, nz_base + 0.50, dm("stone_mid"), tone=-0.04)
            box(S, nx0, nx1, ny_c + 0.17, ny_c + 0.21, nz_base, nz_base + 0.50, dm("stone_mid"), tone=-0.04)

    # 4 warm glowing hanging iron lanterns descending inside the vaulted stairwell for rich amber interior glow!
    _hanging_lantern(S, -0.46, -0.74, 1.64, 1.06, scale=1.12)
    _hanging_lantern(S, -0.18, -0.34, 1.52, 0.86, scale=1.10)
    _hanging_lantern(S,  0.10,  0.06, 1.38, 0.66, scale=1.06)
    _hanging_lantern(S,  0.34,  0.42, 1.22, 0.46, scale=1.00)

    # Bold projecting radial stone voussoir archway surround on front (-Y) face
    sv = sub(S, -1.02, 1.02, by0 - 0.16, by0 + 0.04, z_thresh, z_spring + 1.02)
    if sv is not None:
        dist = np.hypot(sv.X, sv.Z - z_spring)
        ang = np.arctan2(sv.Z - z_spring, sv.X)
        r_out = r_arch + 0.22
        in_ring = (sv.Z >= z_spring) & (dist >= r_arch) & (dist <= r_out)
        n_v = 15
        vi = np.floor(ang / math.pi * n_v)
        vf = (ang / math.pi * n_v) - vi
        vj = (vf < 0.08) | (vf > 0.92)
        vh = hsh(vi, 501)
        proud_v = 0.09 + 0.04 * (vi % 2) + 0.02 * (vh > 0.5)
        d_out = by0 - sv.Y
        keep_ring = in_ring & (d_out <= proud_v) & (~(vj & (d_out > 0.04)))
        # Vertical jamb stones below springline
        in_jamb = (sv.Z < z_spring) & (sv.Z >= z_thresh) & (np.abs(sv.X) >= r_arch) & (np.abs(sv.X) <= r_out - 0.02)
        ji = np.floor((sv.Z - z_thresh) / 0.19)
        jf = ((sv.Z - z_thresh) / 0.19) - ji
        jj = jf < 0.08
        keep_jamb = in_jamb & (d_out <= 0.08) & (~(jj & (d_out > 0.03)))
        mm = np.where((in_ring & vj) | (in_jamb & jj), dm("mortar"),
             np.where(vh > 0.62, dm("stone_cap"), np.where(vh < 0.30, dm("stone_dark"), dm("stone_light"))))
        put(S, sv, keep_ring | keep_jamb, mm, (vh - 0.5) * 0.14 + 0.02, noise=0.03)

    # Projecting stone impost capitals at arch springline
    for sx in (-1, 1):
        ix0 = sx * r_arch - (0.24 if sx < 0 else 0.01)
        ix1 = sx * r_arch + (0.01 if sx < 0 else 0.24)
        box(S, ix0, ix1, by0 - 0.14, by0 + 0.02, z_spring - 0.07, z_spring + 0.02,
            dm("stone_cap"), tone=0.03, noise=0.02)

    # --- 6. Sculpted Voxel Stone Skull Keystone in Pediment Tympanum ---
    _stone_skull(S, 0.0, by0 - 0.10, 2.74, scale=1.08)

    # --- 7. Two Hanging Crimson-and-Gold Cross Banners & Two Hanging Bracket Lanterns ---
    for sx in (-1, 1):
        _banner(S, sx * 1.34, by0 - 0.14, 2.08, height=0.90, width=0.30)
        _hanging_lantern(S, sx * 0.98, by0 - 0.24, 1.76, 1.36, bracket_y=by0 - 0.02, scale=1.0)

    # --- 8. Wide Weathered Front Stone Steps & Twin Blazing Stone Pedestal Braziers ---
    # 4 wide weathered front stone steps rising from z=0.0 to z_thresh=0.44 with staggered beveled slabs & chips
    for k in range(4):
        yk0 = -1.62 + k * 0.14
        yk1 = by0 + 0.18
        zk = 0.11 * (k + 1)
        ss = sub(S, -1.12, 1.12, yk0, yk1, 0.0, zk + GV)
        if ss is not None:
            ux = (ss.X + 1.5 + k * 0.19) / 0.34
            ix = np.floor(ux)
            fx = ux - ix
            dx_e = np.minimum(fx, 1.0 - fx)
            bh = hsh(ix, k + 551)
            front_lip = ss.Y < yk0 + 0.03
            top_slab = ss.Z >= zk - 0.115
            is_j = (fx < 0.065) & (top_slab | front_lip)
            chip = (hsh(np.floor(ss.X / 0.045), np.floor(ss.Y / 0.045), k + 571) < 0.16) & \
                   ((dx_e < 0.14) | front_lip) & (ss.Z >= zk - 1.5 * GV)
            carve = (is_j & (ss.Z >= zk - 1.2 * GV)) | chip
            mm = np.where(is_j, dm("mortar"),
                 np.where(bh > 0.65, dm("flag_light"),
                 np.where(bh < 0.30, dm("flag_dark"), dm("flag_mid"))))
            tone = np.where(is_j, -0.08, (bh - 0.5) * 0.16 - 0.03 + np.where(front_lip & (ss.Z > zk - 0.03), 0.03, 0.0))
            put(S, ss, (~carve) & (ss.Z <= zk), mm, tone, noise=0.035)

    # Flanking stone pedestal braziers (x = ±1.44, y = -1.36) + low cheek walls
    for sx in (-1, 1):
        px, py = sx * 1.44, -1.36
        # Low stone cheek wall connecting pedestal back to mausoleum corner pilaster
        box(S, px - 0.18, px + 0.18, py + 0.12, by0 + 0.04, 0.0, 0.72, dm("stone_mid"), tone=-0.04, noise=0.03)
        box(S, px - 0.21, px + 0.21, py + 0.10, by0 + 0.02, 0.70, 0.78, dm("stone_cap"), tone=0.02, noise=0.02)

        # Stepped pedestal plinth
        box(S, px - 0.30, px + 0.30, py - 0.30, py + 0.30, 0.0, 0.18, dm("stone_dark"), tone=-0.05, noise=0.03)
        box(S, px - 0.25, px + 0.25, py - 0.25, py + 0.25, 0.18, 0.88, dm("stone_mid"), tone=-0.02, noise=0.03)
        # Recessed decorative panel on front & outer side of pedestal
        erase(S, sub(S, px - 0.15, px + 0.15, py - 0.26, py - 0.21, 0.30, 0.76),
              np.ones(sub(S, px - 0.15, px + 0.15, py - 0.26, py - 0.21, 0.30, 0.76).shape, bool))
        # Overhanging pedestal cornice cap
        box(S, px - 0.31, px + 0.31, py - 0.31, py + 0.31, 0.88, 1.02, dm("stone_cap"), tone=0.03, noise=0.02)

        # Carved dark stone/iron brazier bowl
        box(S, px - 0.14, px + 0.14, py - 0.14, py + 0.14, 1.02, 1.09, dm("iron"), tone=0.01, noise=0.02)
        box(S, px - 0.22, px + 0.22, py - 0.22, py + 0.22, 1.09, 1.22, dm("iron_hi"), tone=0.02, noise=0.02)
        # Hollow ember bed & blazing fire (glow=True)
        box(S, px - 0.16, px + 0.16, py - 0.16, py + 0.16, 1.16, 1.24, cm("flame_tip"), tone=0.0, glow=True, noise=0.04)
        _sculpt_flame(S, px, py, 1.20, height=0.42, radius=0.14, seed=601 + (sx > 0) * 19)

    # --- 9. Rich Olive-Moss & Ivy Voxel Vine Drapes (matching reference!) ---
    # Front pediment & cornice ivy cascades (kept clear of crimson-gold banners below z=2.08!)
    _ivy_drape(S, -1.52, -0.78, by0 - 0.17, -1, 2.95, 2.12, seed=701, thick=0.072)
    _ivy_drape(S,  0.56,  1.20, by0 - 0.17, -1, 3.05, 2.08, seed=713, thick=0.072)
    _ivy_drape(S,  1.52,  1.86, by0 - 0.14, -1, 2.55, 1.78, seed=717, thick=0.065)
    # Roof slope & ridge moss clumps
    for mx, my, mz, rx, ry, rz, sd in (
        (-1.15, -0.92, 2.86, 0.34, 0.24, 0.14, 721),
        (-0.55, -0.68, 3.22, 0.28, 0.28, 0.12, 722),
        ( 0.82, -0.96, 2.98, 0.36, 0.22, 0.14, 723),
        ( 1.28, -0.42, 2.66, 0.28, 0.36, 0.13, 724),
        ( 0.42,  0.18, 3.30, 0.30, 0.32, 0.12, 725),
        (-0.92,  0.34, 2.92, 0.32, 0.28, 0.12, 726),
        ( 1.62,  0.22, 2.40, 0.24, 0.34, 0.12, 727),
        # Side wall (+X) mossy eaves & plinth tufts
        ( 1.88, -0.18, 2.14, 0.10, 0.38, 0.28, 728),
        ( 1.88,  0.36, 1.75, 0.08, 0.22, 0.34, 729),
        ( 1.88, -0.78, 0.16, 0.12, 0.22, 0.12, 730),
        (-1.86, -0.58, 0.16, 0.12, 0.24, 0.12, 731),
        # Subtle moss tufts near front pedestal bases & steps
        (-1.68, -1.22, 0.10, 0.14, 0.16, 0.09, 732),
        ( 1.68, -1.24, 0.10, 0.14, 0.16, 0.09, 733),
        (-1.18, -1.52, 0.08, 0.12, 0.12, 0.07, 734),
        ( 1.18, -1.50, 0.08, 0.12, 0.12, 0.07, 735),
    ):
        _moss_blob(S, mx, my, mz, rx, ry, rz, seed=sd)

    return S


# --------------------------------------------------------------------------------------------------------------
# 1b. Smaller Gothic Family Mausoleums (`mausoleum_small_L` 3x2, `mausoleum_small_R` 2x3, lit=False)
# --------------------------------------------------------------------------------------------------------------
def mausoleum_small_L():
    """Compact weathered grey-slate gothic family mausoleum (`cells=[3, 2]`, facing -Y, lit=False):
    Stepped gabled stone roof with carved stone cross finial, corner pilasters & spirelets, olive moss,
    weathered front stone step, and a CLOSED recessed dark iron-barred gothic arched door."""
    S = Vox(-1.42, 1.42, -1.06, 0.92, 2.86)
    bx0, bx1 = -1.28, 1.28
    by0, by1 = -0.78, 0.78
    z_wall = 1.60
    z_apex = 2.34

    # Main coursed stone body
    box(S, bx0, bx1, by0, by1, 0.0, z_wall, dm("stone_mid"), tone=-0.04, noise=0.03)
    _paint_masonry_face(S, "-y", by0, bx0, bx1, 0.0, z_wall, seed=1201, proud_prob=0.36, chip_prob=0.18)
    _paint_masonry_face(S, "+y", by1, bx0, bx1, 0.0, z_wall, seed=1207, proud_prob=0.25, chip_prob=0.14)
    _paint_masonry_face(S, "+x", bx1, by0, by1, 0.0, z_wall, seed=1213, proud_prob=0.36, chip_prob=0.18)
    _paint_masonry_face(S, "-x", bx0, by0, by1, 0.0, z_wall, seed=1219, proud_prob=0.28, chip_prob=0.15)

    # Stepped base plinth & corner pilasters
    box(S, bx0 - 0.06, bx1 + 0.06, by0 - 0.06, by1 + 0.06, 0.0, 0.24, dm("stone_dark"), tone=-0.05, noise=0.03)
    for sx in (-1, 1):
        px0 = bx0 - 0.05 if sx < 0 else bx1 - 0.22
        px1 = bx0 + 0.22 if sx < 0 else bx1 + 0.05
        for sy in (-1, 1):
            py0 = by0 - 0.05 if sy < 0 else by1 - 0.22
            py1 = by0 + 0.22 if sy < 0 else by1 + 0.05
            box(S, px0, px1, py0, py1, 0.0, z_wall, dm("stone_mid"), tone=-0.02, noise=0.03)
            box(S, px0 - 0.02, px1 + 0.02, py0 - 0.02, py1 + 0.02, z_wall - 0.14, z_wall - 0.06,
                dm("stone_cap"), tone=0.02, noise=0.02)

    # Small recessed lancet slit windows on +X and -X side walls
    for sx in (-1, 1):
        xw = bx1 if sx > 0 else bx0
        wx0, wx1 = (xw - 0.16, xw + 0.03) if sx > 0 else (xw - 0.03, xw + 0.16)
        sw = sub(S, wx0, wx1, -0.14, 0.14, 0.64, 1.24)
        if sw is not None:
            op = (sw.Z < 1.08) | (np.hypot(sw.Y, sw.Z - 1.08) <= 0.14)
            erase(S, sw, op)
            back = (sw.X <= xw - 0.10) if sx > 0 else (sw.X >= xw + 0.10)
            put(S, sw, op & back, dm("void"), -0.08)
        # Iron vertical bar in side lancet
        box(S, xw - 0.06 if sx > 0 else xw + 0.04, xw - 0.04 if sx > 0 else xw + 0.06,
            -0.015, 0.015, 0.64, 1.22, dm("iron"), tone=0.02)

    # Overhanging stone cornice
    box(S, bx0 - 0.10, bx1 + 0.10, by0 - 0.12, by1 + 0.09, z_wall - 0.06, z_wall + 0.07,
        dm("stone_cap"), tone=0.03, noise=0.025)

    # Stepped gabled stone roof (6 weathered tiers)
    n_tiers = 6
    tier_h = (z_apex - (z_wall + 0.05)) / n_tiers
    for ti in range(n_tiers):
        zt0 = z_wall + 0.05 + ti * tier_h
        zt1 = zt0 + tier_h + 0.01
        hw = 1.34 * (1.0 - ti / (n_tiers + 0.4))
        sr = sub(S, -hw, hw, by0 - 0.06, by1 + 0.06, zt0, zt1)
        if sr is not None:
            uy = (sr.Y + 1.0 + (ti % 2) * 0.14) / 0.30
            iy = np.floor(uy)
            fy = uy - iy
            ux = (sr.X + 1.5) / 0.36
            ix = np.floor(ux)
            fx = ux - ix
            top_b = sr.Z >= zt1 - 2.0 * GV
            is_j = ((fy < 0.07) | (fx < 0.065)) & top_b
            bh = hsh(ix, iy, ti + 1231)
            mm = np.where(is_j, dm("mortar"),
                 np.where(bh > 0.62, dm("stone_cap"), np.where(bh < 0.30, dm("stone_dark"), dm("stone_mid"))))
            put(S, sr, ~(is_j & (sr.Z >= zt1 - 1.2 * GV)), mm, np.where(is_j, -0.08, (bh - 0.5) * 0.16), noise=0.03)

    # Front gable pediment raking cornice & recessed tympanum
    sp = sub(S, -1.36, 1.36, by0 - 0.16, by0 + 0.03, z_wall + 0.04, z_apex + 0.08)
    if sp is not None:
        slope_z = z_apex - np.abs(sp.X) * ((z_apex - (z_wall + 0.06)) / 1.32)
        step_z = z_wall + 0.06 + np.floor((slope_z - (z_wall + 0.06)) / 0.10) * 0.10 + 0.10
        in_tri = (sp.Z >= z_wall + 0.06) & (sp.Z <= step_z)
        raking = in_tri & (sp.Z >= step_z - 0.14) & (sp.Y >= by0 - 0.15)
        tymp = in_tri & (~raking) & (sp.Y >= by0 - 0.05)
        erase(S, sp, in_tri & (sp.Y < by0 - 0.05) & (~raking))
        put(S, sp, raking, dm("stone_cap"), 0.03, noise=0.025)
        put(S, sp, tymp, dm("stone_dark"), -0.05, noise=0.03)

    # Carved stone cross finial at front gable apex + 4 small gothic corner spirelets
    _stone_cross_finial(S, 0.0, by0 - 0.08, z_apex - 0.02, h=0.46, w=0.28, thick=0.09, facing_y=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _corner_spire(S, sx * 1.16, by0 + 0.06 if sy < 0 else by1 - 0.08, z_wall + 0.05, h=0.44, base_r=0.11)

    # CLOSED recessed dark iron-barred gothic arched door on -Y face
    r_d = 0.44
    z_spr = 0.96
    sd = sub(S, -r_d, r_d, by0 - 0.10, by0 + 0.22, 0.16, z_spr + r_d + 0.02)
    if sd is not None:
        op = (sd.Z < z_spr) | (np.hypot(sd.X, sd.Z - z_spr) <= r_d)
        erase(S, sd, op)
        # Dark closed interior recess backing
        put(S, sd, op & (sd.Y >= by0 + 0.12), dm("void"), -0.10, noise=0.02)
    # Recessed wrought-iron barred gate door (closed!)
    yd = by0 + 0.04
    mi, mhi = dm("iron"), dm("iron_hi")
    for ix in (-0.34, -0.22, -0.11, 0.0, 0.11, 0.22, 0.34):
        top_z = z_spr + math.sqrt(max(0.0, r_d * r_d - ix * ix))
        box(S, ix - 0.016, ix + 0.016, yd - 0.016, yd + 0.016, 0.16, top_z, mi, tone=0.02)
    for iz in (0.28, 0.64, 0.94):
        box(S, -r_d, r_d, yd - 0.018, yd + 0.018, iz - 0.018, iz + 0.018, mi, tone=0.02)
    # Center lockplate & twin iron ring handles
    box(S, -0.05, 0.05, yd - 0.025, yd + 0.02, 0.56, 0.72, mhi, tone=0.03)
    _iron_ring(S, -0.08, yd - 0.022, 0.62, 0.035, 0.010, "xz", mhi)
    _iron_ring(S,  0.08, yd - 0.022, 0.62, 0.035, 0.010, "xz", mhi)

    # Projecting stone voussoir arch ring around door
    sv = sub(S, -r_d - 0.16, r_d + 0.16, by0 - 0.10, by0 + 0.03, 0.16, z_spr + r_d + 0.16)
    if sv is not None:
        dist = np.hypot(sv.X, sv.Z - z_spr)
        ang = np.arctan2(sv.Z - z_spr, sv.X)
        in_ring = (sv.Z >= z_spr) & (dist >= r_d) & (dist <= r_d + 0.14)
        vi = np.floor(ang / math.pi * 11)
        vf = (ang / math.pi * 11) - vi
        vj = (vf < 0.08) | (vf > 0.92)
        in_jamb = (sv.Z < z_spr) & (np.abs(sv.X) >= r_d) & (np.abs(sv.X) <= r_d + 0.13)
        put(S, sv, (in_ring & (~vj)) | in_jamb,
            np.where(in_ring & (vi % 2 == 0), dm("stone_cap"), dm("stone_light")), 0.02, noise=0.03)

    # Weathered front stone step (2 low steps)
    box(S, -0.64, 0.64, by0 - 0.24, by0 + 0.06, 0.0, 0.10, dm("flag_mid"), tone=-0.04, noise=0.03)
    box(S, -0.54, 0.54, by0 - 0.14, by0 + 0.06, 0.10, 0.18, dm("flag_light"), tone=-0.02, noise=0.03)

    # Olive-moss patches & subtle eave ivy
    _ivy_drape(S, -1.10, -0.58, by0 - 0.11, -1, 1.92, 1.38, seed=1251, thick=0.055)
    for mx, my, mz, rx, ry, rz, sd in (
        ( 0.62, -0.52, 2.02, 0.26, 0.20, 0.10, 1261),
        (-0.54,  0.22, 2.08, 0.24, 0.22, 0.10, 1262),
        ( 1.28,  0.10, 1.54, 0.09, 0.24, 0.18, 1263),
        (-1.26, -0.58, 0.12, 0.12, 0.14, 0.08, 1264),
        ( 1.24, -0.56, 0.12, 0.12, 0.14, 0.08, 1265),
    ):
        _moss_blob(S, mx, my, mz, rx, ry, rz, seed=sd)
    return S


def _mausoleum_small_R_base():
    """Companion gothic family mausoleum built facing -Y (rotated 90 deg CCW -> `mausoleum_small_R` facing +X):
    Hipped/stepped stone vault roof with gothic corner finials & ridge urn, mossy eaves, carved skull crest
    over a CLOSED heavy stone-and-iron arched crypt door, and weathered front stone step."""
    S = Vox(-1.42, 1.42, -1.06, 0.92, 2.74)
    bx0, bx1 = -1.26, 1.26
    by0, by1 = -0.78, 0.78
    z_wall = 1.62
    z_top = 2.28

    # Coursed weathered stone body
    box(S, bx0, bx1, by0, by1, 0.0, z_wall, dm("stone_mid"), tone=-0.04, noise=0.03)
    _paint_masonry_face(S, "-y", by0, bx0, bx1, 0.0, z_wall, seed=1301, proud_prob=0.36, chip_prob=0.18)
    _paint_masonry_face(S, "+y", by1, bx0, bx1, 0.0, z_wall, seed=1307, proud_prob=0.25, chip_prob=0.14)
    _paint_masonry_face(S, "+x", bx1, by0, by1, 0.0, z_wall, seed=1313, proud_prob=0.36, chip_prob=0.18)
    _paint_masonry_face(S, "-x", bx0, by0, by1, 0.0, z_wall, seed=1319, proud_prob=0.30, chip_prob=0.16)

    # Stepped base plinth & corner buttresses
    box(S, bx0 - 0.07, bx1 + 0.07, by0 - 0.07, by1 + 0.07, 0.0, 0.26, dm("stone_dark"), tone=-0.05, noise=0.03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            px0 = bx0 - 0.08 if sx < 0 else bx1 - 0.20
            px1 = bx0 + 0.20 if sx < 0 else bx1 + 0.08
            py0 = by0 - 0.07 if sy < 0 else by1 - 0.20
            py1 = by0 + 0.20 if sy < 0 else by1 + 0.07
            box(S, px0, px1, py0, py1, 0.0, z_wall - 0.08, dm("stone_dark"), tone=-0.03, noise=0.03)

    # Heavy stepped eaves cornice
    box(S, bx0 - 0.12, bx1 + 0.12, by0 - 0.12, by1 + 0.12, z_wall - 0.08, z_wall + 0.08,
        dm("stone_cap"), tone=0.03, noise=0.025)

    # Hipped stepped stone vault roof (5 pyramidal-hipped masonry tiers)
    n_tiers = 5
    tier_h = (z_top - (z_wall + 0.06)) / n_tiers
    for ti in range(n_tiers):
        zt0 = z_wall + 0.06 + ti * tier_h
        zt1 = zt0 + tier_h + 0.01
        hx = 1.28 - ti * 0.17
        hy = 0.80 - ti * 0.135
        sr = sub(S, -hx, hx, -hy, hy, zt0, zt1)
        if sr is not None:
            ux = (sr.X + 1.5 + (ti % 2) * 0.15) / 0.34
            uy = (sr.Y + 1.0) / 0.30
            ix, iy = np.floor(ux), np.floor(uy)
            fx, fy = ux - ix, uy - iy
            top_b = sr.Z >= zt1 - 2.0 * GV
            is_j = ((fx < 0.07) | (fy < 0.07)) & top_b
            bh = hsh(ix, iy, ti + 1331)
            mm = np.where(is_j, dm("mortar"),
                 np.where(bh > 0.62, dm("stone_cap"), np.where(bh < 0.30, dm("stone_dark"), dm("stone_mid"))))
            put(S, sr, ~(is_j & (sr.Z >= zt1 - 1.2 * GV)), mm, np.where(is_j, -0.08, (bh - 0.5) * 0.16), noise=0.03)

    # Carved gothic stone urn/obelisk crest on ridge top + 4 corner finials
    box(S, -0.16, 0.16, -0.14, 0.14, z_top - 0.02, z_top + 0.12, dm("stone_mid"), tone=0.0, noise=0.02)
    _corner_spire(S, 0.0, 0.0, z_top + 0.10, h=0.34, base_r=0.12)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _corner_spire(S, sx * 1.18, sy * 0.72, z_wall + 0.06, h=0.46, base_r=0.115)

    # Carved front lintel pediment tablet & sculpted stone skull crest over the door
    box(S, -0.58, 0.58, by0 - 0.14, by0 + 0.02, 1.38, 1.72, dm("stone_mid"), tone=-0.02, noise=0.03)
    box(S, -0.64, 0.64, by0 - 0.18, by0 + 0.02, 1.70, 1.80, dm("stone_cap"), tone=0.03, noise=0.02)
    _stone_skull(S, 0.0, by0 - 0.13, 1.54, scale=0.62)

    # CLOSED heavy stone-and-iron arched crypt door on -Y face
    r_d = 0.42
    z_spr = 0.90
    sd = sub(S, -r_d, r_d, by0 - 0.08, by0 + 0.14, 0.16, z_spr + r_d + 0.02)
    if sd is not None:
        op = (sd.Z < z_spr) | (np.hypot(sd.X, sd.Z - z_spr) <= r_d)
        erase(S, sd, op & (sd.Y < by0 + 0.05))
        # Closed heavy dark stone-slab double doors recessed at y = by0 + 0.05..0.12
        door = op & (sd.Y >= by0 + 0.05) & (sd.Y <= by0 + 0.13)
        seam = np.abs(sd.X) < 0.015
        put(S, sd, door, np.where(seam, dm("void"), dm("stone_deep")), np.where(seam, -0.14, -0.06), noise=0.03)
    # Wrought-iron horizontal strap hinges, center seam bar, & twin iron ring handles
    yd = by0 + 0.04
    mi, mhi = dm("iron"), dm("iron_hi")
    box(S, -0.02, 0.02, yd - 0.018, yd + 0.018, 0.16, z_spr + r_d - 0.02, mi, tone=0.02)
    for hz in (0.34, 0.78):
        box(S, -r_d + 0.02, r_d - 0.02, yd - 0.018, yd + 0.018, hz - 0.024, hz + 0.024, mi, tone=0.03)
    _iron_ring(S, -0.11, yd - 0.02, 0.56, 0.040, 0.011, "xz", mhi)
    _iron_ring(S,  0.11, yd - 0.02, 0.56, 0.040, 0.011, "xz", mhi)

    # Projecting stone arch surround around door
    sv = sub(S, -r_d - 0.14, r_d + 0.14, by0 - 0.10, by0 + 0.03, 0.16, z_spr + r_d + 0.14)
    if sv is not None:
        dist = np.hypot(sv.X, sv.Z - z_spr)
        in_ring = (sv.Z >= z_spr) & (dist >= r_d) & (dist <= r_d + 0.13)
        in_jamb = (sv.Z < z_spr) & (np.abs(sv.X) >= r_d) & (np.abs(sv.X) <= r_d + 0.12)
        put(S, sv, in_ring | in_jamb, dm("stone_light"), 0.02, noise=0.03)

    # Weathered front stone step
    box(S, -0.62, 0.62, by0 - 0.24, by0 + 0.06, 0.0, 0.10, dm("flag_mid"), tone=-0.04, noise=0.03)
    box(S, -0.52, 0.52, by0 - 0.14, by0 + 0.06, 0.10, 0.18, dm("flag_light"), tone=-0.02, noise=0.03)

    # Mossy eaves & base tufts
    _ivy_drape(S,  0.58,  1.12, by0 - 0.11, -1, 1.74, 1.24, seed=1351, thick=0.055)
    for mx, my, mz, rx, ry, rz, sd in (
        (-0.72, -0.44, 1.94, 0.26, 0.20, 0.10, 1361),
        ( 0.58,  0.34, 2.02, 0.24, 0.20, 0.10, 1362),
        (-1.24, -0.62, 0.12, 0.12, 0.14, 0.08, 1363),
        ( 1.24,  0.54, 0.12, 0.12, 0.14, 0.08, 1364),
    ):
        _moss_blob(S, mx, my, mz, rx, ry, rz, seed=sd)
    return S


def mausoleum_small_R():
    """Companion gothic family mausoleum (`cells=[2, 3]`, facing +X / down-right, lit=False)."""
    return rot(_mausoleum_small_R_base(), 1)


# --------------------------------------------------------------------------------------------------------------
# 2. Gothic Headstones (`grave_1..4`, 1x1 cell, facing -Y)
# --------------------------------------------------------------------------------------------------------------
def grave_1():
    """Stepped rounded gothic headstone + low mossy grave curb/mound (~0.86u tall)."""
    S = Vox(-0.46, 0.46, -0.46, 0.46, 0.94)
    # Low mossy earth/curb grave mound in front of headstone
    box(S, -0.28, 0.28, -0.36, 0.16, 0.0, 0.08, dm("stone_dark"), tone=-0.06, noise=0.03)
    box(S, -0.22, 0.22, -0.30, 0.10, 0.06, 0.12, cm("dirt_mid"), tone=-0.04, noise=0.04)
    _moss_blob(S, -0.14, -0.20, 0.11, 0.13, 0.12, 0.06, seed=801)
    _moss_blob(S,  0.15, -0.06, 0.10, 0.11, 0.13, 0.05, seed=802)

    # Stepped headstone plinth at y = +0.18
    yc = 0.18
    box(S, -0.26, 0.26, yc - 0.12, yc + 0.12, 0.0, 0.14, dm("stone_dark"), tone=-0.04, noise=0.03)
    box(S, -0.22, 0.22, yc - 0.09, yc + 0.09, 0.14, 0.22, dm("stone_mid"), tone=-0.02, noise=0.03)

    # Rounded gothic arched headstone tablet (z = 0.22..0.86)
    s = sub(S, -0.20, 0.20, yc - 0.075, yc + 0.075, 0.22, 0.88)
    if s is not None:
        in_body = (np.abs(s.X) <= 0.19) & (s.Z <= 0.68)
        in_arch = (s.Z > 0.68) & (np.hypot(s.X, (s.Z - 0.68) * 1.05) <= 0.19)
        mk = in_body | in_arch
        # Slight carved border & inscribed horizontal lines on front (-Y) face
        front = s.Y < yc - 0.05
        inscr = front & (np.abs(s.X) <= 0.12) & (
            (np.abs(s.Z - 0.56) < 0.012) | (np.abs(s.Z - 0.48) < 0.012) | (np.abs(s.Z - 0.40) < 0.012)
        )
        # Small chipped corner on upper left
        chip = (s.X < -0.13) & (s.Z > 0.72)
        mm = np.where(inscr, dm("mortar"), np.where(s.Z > 0.70, dm("stone_cap"), dm("stone_light")))
        put(S, s, mk & (~chip), mm, -0.02, noise=0.03)
    _moss_blob(S, 0.12, yc - 0.04, 0.78, 0.08, 0.06, 0.05, seed=803)
    return S


def grave_2():
    """Carved weathered stone cross monument + mossy curb slab (~1.08u tall)."""
    S = Vox(-0.46, 0.46, -0.46, 0.46, 1.14)
    # Low weathered curb slab
    box(S, -0.28, 0.28, -0.34, 0.24, 0.0, 0.08, dm("flag_dark"), tone=-0.05, noise=0.03)
    # 2-tier stepped stone pedestal + gothic cross
    yc = 0.08
    box(S, -0.24, 0.24, yc - 0.18, yc + 0.18, 0.06, 0.20, dm("stone_dark"), tone=-0.04, noise=0.03)
    box(S, -0.18, 0.18, yc - 0.14, yc + 0.14, 0.20, 0.34, dm("stone_mid"), tone=-0.01, noise=0.03)
    _stone_cross_finial(S, 0.0, yc, 0.32, h=0.76, w=0.46, thick=0.12, facing_y=True)
    _moss_blob(S, -0.18, -0.16, 0.09, 0.12, 0.11, 0.05, seed=811)
    _moss_blob(S,  0.14,  0.04, 0.35, 0.09, 0.08, 0.05, seed=812)
    return S


def grave_3():
    """Tall weathered/chipped gravestone with subtle skull relief (~1.00u tall)."""
    S = Vox(-0.46, 0.46, -0.46, 0.46, 1.06)
    yc = 0.12
    # Rough stone base & small scattered rubble chunks
    box(S, -0.28, 0.28, yc - 0.14, yc + 0.14, 0.0, 0.16, dm("stone_dark"), tone=-0.05, noise=0.03)
    _stone_chunk(S, -0.24, -0.14, 0.05, 0.09, 0.07, 0.05, yaw=0.4, mat_name="stone_mid", seed=821)
    _stone_chunk(S,  0.22, -0.18, 0.04, 0.07, 0.06, 0.04, yaw=-0.5, mat_name="stone_dark", seed=822)

    # Tall gothic pointed/stepped tablet with slight lean & chipped top-right corner
    s = sub(S, -0.25, 0.25, yc - 0.10, yc + 0.10, 0.14, 1.02)
    if s is not None:
        # Subtle 3-deg lean to the left for old cemetery character
        lx = s.X + (s.Z - 0.14) * 0.045
        in_body = (np.abs(lx) <= 0.21) & (s.Z <= 0.78)
        in_gable = (s.Z > 0.78) & (np.abs(lx) <= 0.21 * np.clip(1.0 - (s.Z - 0.78) / 0.24, 0.0, 1.0))
        chip = (lx > 0.09) & (s.Z > 0.80)
        mk = (in_body | in_gable) & (np.abs(s.Y - yc) <= 0.075) & (~chip)
        # Weathered crack & recessed border
        crack = (s.Y < yc - 0.05) & (np.abs(lx - 0.04 + (s.Z - 0.50) * 0.25) < 0.012) & (s.Z > 0.52) & (s.Z < 0.84)
        mm = np.where(crack, dm("mortar"), np.where(s.Z > 0.76, dm("stone_cap"), dm("stone_mid")))
        put(S, s, mk, mm, -0.02, noise=0.03)

    # Subtle carved stone skull relief near upper center of front face
    _stone_skull(S, -0.02, yc - 0.065, 0.62, scale=0.44)
    _moss_blob(S, -0.15, yc - 0.06, 0.18, 0.10, 0.08, 0.07, seed=823)
    return S


def grave_4():
    """Low carved weathered stone ledger tomb slab (~0.34u tall)."""
    S = Vox(-0.46, 0.46, -0.48, 0.48, 0.40)
    # Stepped lower base
    box(S, -0.34, 0.34, -0.44, 0.44, 0.0, 0.14, dm("stone_dark"), tone=-0.05, noise=0.03)
    # Upper beveled ledger slab
    s = sub(S, -0.30, 0.30, -0.40, 0.40, 0.14, 0.34)
    if s is not None:
        t = np.clip((s.Z - 0.14) / 0.20, 0.0, 1.0)
        hx = 0.29 - 0.04 * t
        hy = 0.39 - 0.04 * t
        mk = (np.abs(s.X) <= hx) & (np.abs(s.Y) <= hy)
        # Raised carved cross relief on top face
        cross = (s.Z >= 0.30) & (
            ((np.abs(s.X) <= 0.045) & (np.abs(s.Y) <= 0.26)) |
            ((np.abs(s.X) <= 0.15) & (np.abs(s.Y - 0.07) <= 0.042))
        )
        # Recessed border groove around top edge
        groove = (s.Z >= 0.31) & (
            ((np.abs(np.abs(s.X) - 0.21) < 0.015) & (np.abs(s.Y) <= 0.31)) |
            ((np.abs(np.abs(s.Y) - 0.31) < 0.015) & (np.abs(s.X) <= 0.21))
        )
        mm = np.where(groove, dm("mortar"), np.where(cross, dm("stone_cap"), dm("stone_mid")))
        put(S, s, mk & (~groove), mm, np.where(cross, 0.04, -0.01), noise=0.03)
        put(S, s, mk & groove & (s.Z < 0.325), dm("mortar"), -0.06, noise=0.02)
    _moss_blob(S, -0.22, -0.26, 0.24, 0.11, 0.10, 0.06, seed=831)
    _moss_blob(S,  0.22,  0.24, 0.14, 0.10, 0.11, 0.06, seed=832)
    return S


# --------------------------------------------------------------------------------------------------------------
# 3. Wrought-Iron Cemetery Perimeter & Gate (`iron_fence_L/R`, `iron_fence_post`, `iron_gate_L/R`)
# --------------------------------------------------------------------------------------------------------------
def iron_fence():
    """Tall spiked gothic wrought-iron fence (~1.36u tall) on a low weathered stone curb wall (~0.38u tall).
    Edge L: along X in [-0.5, +0.5], facing -Y; tiles seamlessly with adjacent runs & posts."""
    S = Vox(-0.5, 0.5, -0.18, 0.18, 1.44)
    # Low weathered coursed stone curb wall (z = 0.0..0.38)
    box(S, -0.5, 0.5, -0.13, 0.13, 0.0, 0.32, dm("stone_mid"), tone=-0.04, noise=0.03)
    _paint_masonry_face(S, "-y", -0.13, -0.5, 0.5, 0.0, 0.32, seed=901, depth=0.03, proud_prob=0.30, chip_prob=0.14)
    _paint_masonry_face(S, "+y",  0.13, -0.5, 0.5, 0.0, 0.32, seed=907, depth=0.03, proud_prob=0.25, chip_prob=0.12)
    # Beveled overhanging stone curb coping cap (z = 0.32..0.39)
    box(S, -0.5, 0.5, -0.155, 0.155, 0.32, 0.385, dm("stone_cap"), tone=0.01, noise=0.025)

    # Wrought-iron rails & vertical spiked gothic pickets (z = 0.38..1.38)
    mi, mhi = dm("iron"), dm("iron_hi")
    # Horizontal bottom, upper-frieze, and top rails (span exact [-0.5, 0.5] for seamless tiling)
    for rz in (0.46, 1.06, 1.22):
        box(S, -0.5, 0.5, -0.024, 0.024, rz - 0.018, rz + 0.018, mi, tone=0.02, noise=0.02)
    # 6 vertical pickets per 1.0u cell + forged diamond spearhead finials
    for px in (-0.416, -0.250, -0.083, 0.083, 0.250, 0.416):
        box(S, px - 0.016, px + 0.016, -0.016, 0.016, 0.38, 1.26, mi, tone=0.01, noise=0.02)
        # Spearhead finial (z = 1.25..1.39)
        sp = sub(S, px - 0.04, px + 0.04, -0.025, 0.025, 1.24, 1.40)
        if sp is not None:
            t = np.clip((sp.Z - 1.24) / 0.15, 0.0, 1.0)
            hw = np.where(t < 0.35, 0.016 + 0.06 * t, 0.037 * (1.0 - (t - 0.35) / 0.65))
            mk = (np.abs(sp.X - px) <= hw) & (np.abs(sp.Y) <= 0.018)
            put(S, sp, mk, mhi, 0.04, noise=0.02)
    # Decorative wrought-iron rings in the upper frieze band (z = 1.06..1.22)
    for rx in (-0.333, -0.166, 0.0, 0.166, 0.333):
        _iron_ring(S, rx, 0.0, 1.14, 0.058, 0.013, "xz", mhi)
    # Subtle olive moss tuft along curb base
    _moss_blob(S, -0.22, -0.13, 0.06, 0.11, 0.05, 0.06, seed=911)
    return S


def iron_fence_post():
    """Weathered stone pier (~1.56u tall) with stepped gothic cap finial for corners & fence intervals."""
    S = Vox(-0.28, 0.28, -0.28, 0.28, 1.62)
    # Heavy stepped base plinth
    box(S, -0.23, 0.23, -0.23, 0.23, 0.0, 0.24, dm("stone_dark"), tone=-0.05, noise=0.03)
    # Main coursed stone pier shaft
    box(S, -0.18, 0.18, -0.18, 0.18, 0.24, 1.16, dm("stone_mid"), tone=-0.02, noise=0.03)
    for face, pl in (("-y", -0.18), ("+y", 0.18), ("-x", -0.18), ("+x", 0.18)):
        _paint_masonry_face(S, face, pl, -0.18, 0.18, 0.24, 1.16, seed=921, depth=0.03, proud_prob=0.30, chip_prob=0.14)
    # Overhanging stepped gothic cap & finial spire
    box(S, -0.24, 0.24, -0.24, 0.24, 1.16, 1.28, dm("stone_cap"), tone=0.03, noise=0.02)
    box(S, -0.17, 0.17, -0.17, 0.17, 1.28, 1.38, dm("stone_light"), tone=0.02, noise=0.02)
    s = sub(S, -0.12, 0.12, -0.12, 0.12, 1.38, 1.58)
    if s is not None:
        t = np.clip((s.Z - 1.38) / 0.19, 0.0, 1.0)
        hr = 0.11 * (1.0 - 0.78 * t)
        put(S, s, (np.abs(s.X) <= hr) & (np.abs(s.Y) <= hr), dm("stone_cap"), 0.03, noise=0.02)
    _moss_blob(S, -0.16, -0.18, 0.10, 0.09, 0.07, 0.06, seed=929)
    return S


def iron_gate():
    """3-tile gothic cemetery entrance gate (`cells=[3, 1]`, facing -Y, x in [-1.5, +1.5]):
    Flanking grand stone piers with short curb stubs, overhead gothic wrought-iron scrolled archway
    with apex cross, and two open wrought-iron gate leaves swung inward (+Y)."""
    S = Vox(-1.5, 1.5, -0.34, 1.08, 2.66)
    mi, mhi = dm("iron"), dm("iron_hi")

    # Short stone curb stubs at x in [-1.5, -1.26] and [+1.26, +1.5] to seamlessly join `iron_fence_L`
    for sx in (-1, 1):
        xa = -1.5 if sx < 0 else 1.26
        xb = -1.26 if sx < 0 else 1.5
        box(S, xa, xb, -0.13, 0.13, 0.0, 0.32, dm("stone_mid"), tone=-0.04, noise=0.03)
        box(S, xa, xb, -0.155, 0.155, 0.32, 0.385, dm("stone_cap"), tone=0.01, noise=0.02)

    # Grand flanking stone gate piers at x = ±1.18
    for sx in (-1, 1):
        px = sx * 1.18
        box(S, px - 0.27, px + 0.27, -0.27, 0.27, 0.0, 0.28, dm("stone_dark"), tone=-0.05, noise=0.03)
        box(S, px - 0.22, px + 0.22, -0.22, 0.22, 0.28, 1.58, dm("stone_mid"), tone=-0.02, noise=0.03)
        _paint_masonry_face(S, "-y", -0.22, px - 0.22, px + 0.22, 0.28, 1.58, seed=941 + (sx > 0) * 7,
                            depth=0.03, proud_prob=0.35, chip_prob=0.14)
        _paint_masonry_face(S, "+x" if sx > 0 else "-x", px + sx * 0.22, -0.22, 0.22, 0.28, 1.58,
                            seed=951 + (sx > 0) * 7, depth=0.03, proud_prob=0.30, chip_prob=0.14)
        box(S, px - 0.28, px + 0.28, -0.28, 0.28, 1.58, 1.72, dm("stone_cap"), tone=0.03, noise=0.02)
        _corner_spire(S, px, 0.0, 1.72, h=0.52, base_r=0.16)
        _moss_blob(S, px + sx * 0.18, -0.20, 0.14, 0.11, 0.09, 0.08, seed=961 + (sx > 0))

    # Overhead gothic wrought-iron archway scroll cresting (x in [-1.02, +1.02], z = 1.68..2.46)
    sa = sub(S, -1.04, 1.04, -0.05, 0.05, 1.62, 2.64)
    if sa is not None:
        # Double parallel gothic arch ribs
        arch_z_in = 1.68 + 0.56 * np.cos(np.clip(sa.X / 1.02, -1.0, 1.0) * (math.pi * 0.5))
        arch_z_out = arch_z_in + 0.16
        rib = ((np.abs(sa.Z - arch_z_in) <= 0.022) | (np.abs(sa.Z - arch_z_out) <= 0.022)) & \
              (np.abs(sa.Y) <= 0.022) & (np.abs(sa.X) <= 1.02)
        put(S, sa, rib, mi, 0.02, noise=0.02)
    # Decorative scroll rings nestled between the two arch ribs
    for rx in (-0.82, -0.62, -0.42, -0.22, 0.0, 0.22, 0.42, 0.62, 0.82):
        rz = 1.68 + 0.56 * math.cos(rx / 1.02 * math.pi * 0.5) + 0.08
        _iron_ring(S, rx, 0.0, rz, 0.062, 0.014, "xz", mhi)
    # Small wrought-iron gothic cross crowning the arch apex
    box(S, -0.018, 0.018, -0.018, 0.018, 2.38, 2.64, mhi, tone=0.04)
    box(S, -0.09, 0.09, -0.016, 0.016, 2.50, 2.54, mhi, tone=0.04)

    # Two open wrought-iron gate leaves hinged at x = ±0.96, swung inward (+Y) at 62 degrees
    leaf_len = 0.86
    ang = math.radians(62.0)
    for sx in (-1, 1):
        hx, hy = sx * 0.96, 0.0
        dx = -sx * math.cos(ang)
        dy = math.sin(ang)
        ex, ey = hx + dx * leaf_len, hy + dy * leaf_len
        # Gate rails (bottom, mid, top)
        for rz in (0.18, 0.78, 1.24):
            _rod(S, (hx, hy, rz), (ex, ey, rz), 0.019, mi, 0.02)
        # Diagonal brace
        _rod(S, (hx, hy, 0.18), (ex, ey, 1.24), 0.015, mi, 0.02)
        # Vertical gate pickets + spear tips
        for k in range(6):
            frac = k / 5.0
            px = hx + dx * leaf_len * frac
            py = hy + dy * leaf_len * frac
            # Gently arched top profile of gate leaf
            top_z = 1.26 + 0.18 * math.sin(frac * math.pi * 0.75)
            _rod(S, (px, py, 0.16), (px, py, top_z), 0.015, mi, 0.01)
            _taper_rod(S, (px, py, top_z), (px, py, top_z + 0.11), 0.026, 0.004, mhi, 0.04)

    return S


# --------------------------------------------------------------------------------------------------------------
# 4. Cemetery Atmosphere (`dead_tree_1..2`, `standing_stone`)
# --------------------------------------------------------------------------------------------------------------
def _tree_branch(S, pts, radii, mat_main, mat_dk, seed=1):
    """Build a gnarled polyline branch from a sequence of (x, y, z) points & radii."""
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        r0, r1 = radii[i], radii[i + 1]
        _taper_rod(S, p0, p1, r0, r1, mat_main if (i % 2 == 0) else mat_dk, tone=(i % 2 - 0.5) * 0.04, noise=0.05)


def dead_tree(var=1):
    """Gnarled leafless dark-bark dead cemetery tree (~2.5-2.8u tall, matching reference left tree)."""
    S = Vox(-1.12, 1.12, -1.12, 1.12, 2.90)
    mb, mbd, mbl = cm("bark_mid"), cm("bark_dark"), cm("bark_light")

    if var == 1:
        # Twisted furrowed trunk with flared gnarled roots
        _tree_branch(S, [
            (0.02, 0.0, 0.0), (-0.04, 0.02, 0.45), (-0.10, -0.02, 0.95),
            (-0.04, 0.04, 1.42), (0.06, 0.06, 1.85)
        ], [0.22, 0.16, 0.135, 0.11, 0.075], mb, mbd, seed=1001)
        # 5 flared surface roots
        for a, L in ((0.2, 0.46), (1.45, 0.42), (2.6, 0.48), (3.8, 0.44), (5.1, 0.40)):
            _taper_rod(S, (0.02, 0.0, 0.24), (L * math.cos(a), L * math.sin(a), 0.02), 0.11, 0.03, mbd, -0.04)
        # Major skeletal reaching limbs & forked twigs
        limbs = [
            # Left dramatic upward-sweeping limb
            ([(-0.08, -0.01, 1.12), (-0.38, -0.10, 1.46), (-0.64, -0.08, 1.88), (-0.76, -0.12, 2.28)],
             [0.095, 0.068, 0.042, 0.018]),
            ([(-0.38, -0.10, 1.46), (-0.68, -0.26, 1.62), (-0.88, -0.32, 1.84)], [0.052, 0.032, 0.015]),
            ([(-0.64, -0.08, 1.88), (-0.48, -0.14, 2.24)], [0.032, 0.014]),
            # Right crooked upper crown limb
            ([(0.02, 0.04, 1.56), (0.34, 0.10, 1.92), (0.58, 0.04, 2.32), (0.68, 0.08, 2.60)],
             [0.082, 0.056, 0.034, 0.015]),
            ([(0.34, 0.10, 1.92), (0.62, -0.14, 2.08), (0.82, -0.22, 2.24)], [0.045, 0.028, 0.014]),
            # Central tall jagged fork
            ([(0.06, 0.06, 1.85), (0.04, 0.12, 2.26), (-0.12, 0.16, 2.58)], [0.068, 0.042, 0.016]),
            ([(0.04, 0.12, 2.26), (0.24, 0.18, 2.52)], [0.034, 0.014]),
            # Lower front-right gnarled snag
            ([(-0.06, 0.01, 0.92), (0.26, -0.22, 1.14), (0.48, -0.34, 1.32)], [0.062, 0.038, 0.016]),
            # Back-left limb for 3D depth
            ([(-0.04, 0.04, 1.38), (-0.28, 0.34, 1.72), (-0.42, 0.50, 2.08)], [0.064, 0.040, 0.016]),
            # Fine spooky forked twig tips
            ([(-0.76, -0.12, 2.28), (-0.90, -0.16, 2.48)], [0.018, 0.008]),
            ([(-0.76, -0.12, 2.28), (-0.64, -0.04, 2.50)], [0.016, 0.008]),
            ([(-0.88, -0.32, 1.84), (-1.02, -0.36, 1.98)], [0.015, 0.008]),
            ([(0.58, 0.04, 2.32), (0.78, 0.14, 2.48)], [0.022, 0.009]),
            ([(0.68, 0.08, 2.60), (0.60, 0.10, 2.78)], [0.015, 0.008]),
            ([(-0.12, 0.16, 2.58), (-0.24, 0.18, 2.76)], [0.016, 0.008]),
            ([(0.48, -0.34, 1.32), (0.62, -0.40, 1.48)], [0.016, 0.008]),
        ]
        for pts, rads in limbs:
            _tree_branch(S, pts, rads, mb, mbl, seed=1011)
        _moss_blob(S, -0.14, -0.18, 0.07, 0.16, 0.14, 0.07, seed=1021)
    else:
        # Variant 2: Taller leaning dead tree with sweeping forked crown
        _tree_branch(S, [
            (0.0, 0.0, 0.0), (0.08, -0.02, 0.52), (0.16, 0.02, 1.08),
            (0.10, 0.06, 1.62), (0.0, 0.04, 2.12)
        ], [0.23, 0.17, 0.135, 0.105, 0.070], mb, mbd, seed=1031)
        for a, L in ((0.5, 0.48), (1.9, 0.42), (3.1, 0.50), (4.5, 0.44)):
            _taper_rod(S, (0.0, 0.0, 0.25), (L * math.cos(a), L * math.sin(a), 0.02), 0.11, 0.03, mbd, -0.04)
        limbs = [
            ([(0.14, 0.02, 1.24), (0.48, -0.12, 1.62), (0.76, -0.18, 2.02), (0.88, -0.22, 2.38)],
             [0.090, 0.060, 0.038, 0.016]),
            ([(0.48, -0.12, 1.62), (0.72, 0.12, 1.82), (0.90, 0.20, 2.06)], [0.046, 0.028, 0.014]),
            ([(0.10, 0.06, 1.62), (-0.28, -0.10, 1.98), (-0.58, -0.16, 2.34), (-0.72, -0.12, 2.66)],
             [0.082, 0.054, 0.032, 0.015]),
            ([(0.0, 0.04, 2.12), (-0.12, 0.16, 2.52), (-0.04, 0.22, 2.80)], [0.062, 0.036, 0.014]),
            ([(0.0, 0.04, 2.12), (0.28, 0.12, 2.48), (0.42, 0.16, 2.74)], [0.052, 0.030, 0.014]),
            ([(0.12, -0.01, 0.94), (-0.24, -0.24, 1.18), (-0.44, -0.36, 1.38)], [0.058, 0.034, 0.015]),
            # Fine spooky forked twig tips
            ([(0.88, -0.22, 2.38), (1.02, -0.26, 2.58)], [0.016, 0.008]),
            ([(0.88, -0.22, 2.38), (0.76, -0.14, 2.60)], [0.015, 0.008]),
            ([(-0.58, -0.16, 2.34), (-0.82, -0.24, 2.50)], [0.022, 0.009]),
            ([(-0.72, -0.12, 2.66), (-0.64, -0.08, 2.84)], [0.015, 0.008]),
            ([(0.42, 0.16, 2.74), (0.56, 0.18, 2.86)], [0.014, 0.008]),
            ([(-0.44, -0.36, 1.38), (-0.58, -0.44, 1.54)], [0.015, 0.008]),
        ]
        for pts, rads in limbs:
            _tree_branch(S, pts, rads, mb, mbl, seed=1041)
        _moss_blob(S, 0.16, -0.16, 0.08, 0.15, 0.14, 0.07, seed=1051)
    return S


def standing_stone():
    """Tall weathered runic cemetery monolith/obelisk (~1.88u tall) with carved runes & mossy base stones."""
    S = Vox(-0.48, 0.48, -0.48, 0.48, 1.96)
    # Tapered rough-hewn gothic monolith shaft (z = 0.0..1.88)
    s = sub(S, -0.30, 0.30, -0.26, 0.26, 0.0, 1.92)
    if s is not None:
        t = np.clip(s.Z / 1.88, 0.0, 1.0)
        # Slight taper upward + chisel-beveled corners + pointed apex crown
        hx = np.where(t < 0.84, 0.25 - 0.06 * t, 0.20 * np.clip(1.0 - (t - 0.84) / 0.16, 0.0, 1.0))
        hy = np.where(t < 0.84, 0.19 - 0.05 * t, 0.15 * np.clip(1.0 - (t - 0.84) / 0.16, 0.0, 1.0))
        # Octagonal chamfered profile
        d_box = np.maximum(np.abs(s.X) / np.maximum(hx, 0.01), np.abs(s.Y) / np.maximum(hy, 0.01))
        d_diag = (np.abs(s.X) / np.maximum(hx, 0.01) + np.abs(s.Y) / np.maximum(hy, 0.01)) * 0.74
        nz = (hsh(np.floor(s.X / 0.06), np.floor(s.Y / 0.06), np.floor(s.Z / 0.08), 1101) - 0.5) * 0.10
        mk = (np.maximum(d_box, d_diag) + nz <= 1.0) & (s.Z <= 1.88)

        # Carved runic glyphs recessed on front (-Y) face
        front = (s.Y < -hy + 0.032) & (s.Z >= 0.48) & (s.Z <= 1.48) & (np.abs(s.X) <= 0.12)
        rune_v = front & (np.abs(s.X) < 0.015)
        rune_d1 = front & (np.abs(s.X - (s.Z - 1.24) * 0.8) < 0.015) & (s.Z >= 1.14) & (s.Z <= 1.36)
        rune_d2 = front & (np.abs(s.X + (s.Z - 1.02) * 0.8) < 0.015) & (s.Z >= 0.90) & (s.Z <= 1.12)
        rune_d3 = front & (np.abs(np.abs(s.X) - 0.065) < 0.015) & (s.Z >= 0.62) & (s.Z <= 0.82)
        rune_h = front & (np.abs(s.Z - 0.72) < 0.015) & (np.abs(s.X) <= 0.075)
        is_rune = rune_v | rune_d1 | rune_d2 | rune_d3 | rune_h

        # Horizontal weathered strata & chipped notch
        chip = (s.X > 0.11) & (s.Z > 1.56) & (s.Z < 1.72)
        mm = np.where(is_rune, cm("rune_recess"),
             np.where(t > 0.78, dm("stone_cap"), np.where(t < 0.16, dm("stone_dark"), dm("stone_mid"))))
        tone = np.where(is_rune, -0.14, (nz * 1.4) + 0.04 * t - 0.05)
        put(S, s, mk & (~chip), mm, tone, noise=0.03)

    # Ring of weathered mossy base stones around the monolith foot
    for cx, cy, rx, ry, rz, yaw, mn, sd in (
        (-0.24, -0.16, 0.13, 0.10, 0.11, 0.35, "stone_dark", 1111),
        ( 0.22, -0.18, 0.12, 0.09, 0.09, -0.4, "stone_mid",  1112),
        (-0.22,  0.18, 0.11, 0.10, 0.10, 0.75, "stone_mid",  1113),
        ( 0.25,  0.14, 0.12, 0.10, 0.12, -0.2, "stone_dark", 1114),
        ( 0.02, -0.24, 0.11, 0.08, 0.07, 0.12, "stone_light", 1115),
    ):
        _stone_chunk(S, cx, cy, rz * 0.85, rx, ry, rz, yaw=yaw, mat_name=mn, seed=sd)
    _moss_blob(S, -0.18, -0.18, 0.14, 0.13, 0.11, 0.08, seed=1121)
    _moss_blob(S,  0.16, -0.12, 0.22, 0.10, 0.09, 0.08, seed=1122)
    _moss_blob(S,  0.08,  0.12, 1.54, 0.09, 0.08, 0.06, seed=1123)
    return S


# --------------------------------------------------------------------------------------------------------------
# Sheet catalogue & Kit v3 dispatcher
# --------------------------------------------------------------------------------------------------------------
SHEETS = ("cemetery",)


def _lr(prefix, fn, meta):
    return [
        (f"{prefix}_L", fn, dict(meta, facing="L")),
        (f"{prefix}_R", lambda fn=fn: rot(fn(), 1), dict(meta, facing="R")),
    ]


_PIECES_CACHE = {}


def pieces(sheet):
    """Return [(pid, builder_fn, meta)] for `cemetery` (15 pieces)."""
    if sheet in _PIECES_CACHE:
        return _PIECES_CACHE[sheet]
    out = []
    if sheet == "cemetery":
        # 1. Hero centerpiece: Gothic Crypt Mausoleum (5x3 cells, lit + fire)
        out.append(("crypt_mausoleum", crypt_mausoleum, {
            "kind": "cell", "cells": [5, 3], "lit": True, "fire": "fire_small",
        }))
        # 1b. Smaller decorative Gothic Family Mausoleums (3x2 L and 2x3 R, closed doors, lit=False)
        out.append(("mausoleum_small_L", mausoleum_small_L, {
            "kind": "cell", "cells": [3, 2], "facing": "L",
        }))
        out.append(("mausoleum_small_R", mausoleum_small_R, {
            "kind": "cell", "cells": [2, 3], "facing": "R",
        }))
        # 2. Gothic Headstones (4 variants)
        out.append(("grave_1", grave_1, {"kind": "cell", "variant": 1}))
        out.append(("grave_2", grave_2, {"kind": "cell", "variant": 2}))
        out.append(("grave_3", grave_3, {"kind": "cell", "variant": 3}))
        out.append(("grave_4", grave_4, {"kind": "cell", "variant": 4}))
        # 3. Wrought-Iron Cemetery Perimeter & Gate
        out += _lr("iron_fence", iron_fence, {"kind": "edge"})
        out.append(("iron_fence_post", iron_fence_post, {"kind": "vertex"}))
        out.append(("iron_gate_L", iron_gate, {"kind": "cell", "cells": [3, 1], "facing": "L"}))
        out.append(("iron_gate_R", lambda: rot(iron_gate(), 1), {"kind": "cell", "cells": [1, 3], "facing": "R"}))
        # 4. Cemetery Atmosphere
        out.append(("dead_tree_1", lambda: dead_tree(1), {"kind": "cell", "variant": 1}))
        out.append(("dead_tree_2", lambda: dead_tree(2), {"kind": "cell", "variant": 2}))
        out.append(("standing_stone", standing_stone, {"kind": "cell"}))
    _PIECES_CACHE[sheet] = out
    return out


def has(sheet):
    return sheet in SHEETS


def builder(sheet, pid):
    if sheet not in SHEETS:
        return None
    return {p[0]: p[1] for p in pieces(sheet)}.get(pid)
