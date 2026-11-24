"""Kit v3 native weathered-stone dungeon module (A 2.0 standard):
  - `dungeon_stone`: thick (~0.44u) weathered grey-slate masonry walls with stepped/chipped parapet caps
    (tall 224 sheet px = 112 map px; cutaway stubs 68 sheet px = 34 map px), vaulted alcoves (plain & lit),
    wrought-iron wall torch sconces, vaulted doorway arches, corners, pillars, and worn beveled flagstones.
  - `dungeon_props`: missing A 2.0 crypt props without duplicating existing `buildings3/` sheets —
    1-cell crypt stairwells (`stairs_up`, `stairs_down`), open chests matching `furniture.json`'s `chest_N/E/S/W`,
    carved stone sarcophagi (closed & open), wrought-iron crypt railings, angular rubble piles, bones, cobwebs.

Visual target: `reference_art/cities/dungeon example 2.jfif` (real Cycles + OIDN lighting, uniform weathered
slate-grey masonry with deep recessed mortar, warm recessed amber glow, zero moss/green).

Frames match Kit v3 (`kit3_style.py` / `kit3_furn.py`):
  - Edge pieces: built as `L` (along X in [-0.5, 0.5], facing -Y toward camera), turned 90 deg CCW for `R`.
  - 4-way props: built as `S` (facing -Y), turned CCW for `E` (1), `N` (2), `W` (3).
  - Anchors: world origin (0, 0, 0), base z = 0.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import kit3_pieces as P  # noqa: E402
import kit3_style as ST  # noqa: E402
import kit3_props as PR  # noqa: E402
from kit3_style import Vox, sub, put, erase, box, rot, hsh, GV  # noqa: E402

# --------------------------------------------------------------------------------------------------------------
# Exact Kit v3 heights & dimensions
# --------------------------------------------------------------------------------------------------------------
# 189 * GV = 2.863636u -> P.zcount = 224 sheet px (= 112 map px, ~1.65-1.75x hero)
#  57 * GV = 0.863636u -> P.zcount =  68 sheet px (=  34 map px)
WALL_T = 0.22                # half wall thickness -> 0.44u total masonry thickness
H_TALL = 189 * GV            # 224 sheet px (top of stepped parapet cap)
H_BODY = H_TALL - 9 * GV     # ~2.727u (inner wall ledge / coping top)
H_STUB = 57 * GV             # 68 sheet px (cutaway stub top)

# --------------------------------------------------------------------------------------------------------------
# Palette (weathered grey-slate stone, deep mortar, flagstones, wrought iron, warm candle/torch glow, bone)
# --------------------------------------------------------------------------------------------------------------
DPAL = {
    "stone_mid":   "#7d807e",
    "stone_dark":  "#6c706e",
    "stone_light": "#8f928e",
    "stone_cap":   "#969893",
    "stone_deep":  "#525658",
    "mortar":      "#3c3f41",
    "mortar_dark": "#272a2d",
    "section":     "#2c2f33",
    "section_rim": "#494d50",
    "flag_light":  "#898a84",
    "flag_mid":    "#777974",
    "flag_dark":   "#636562",
    "flag_mortar": "#494a48",
    "flag_deep":   "#343638",
    "iron":        "#272628",
    "iron_hi":     "#3d3c40",
    "candle":      "#d8ccb4",
    "candle_drip": "#c4b69c",
    "torch_wood":  "#4c3626",
    "glow_core":   "#ffbe66",
    "glow_ember":  "#ff9d3b",
    "bone":        "#ccc4b2",
    "bone_dark":   "#9d9685",
    "web":         "#a6aaa7",
    "void":        "#17191c",
    "sarc_stone":  "#787b79",
    "sarc_trim":   "#8a8d89",
    "sarc_dark":   "#4e5254",
}
_DIDX = {}


def dm(name):
    """Material index into kit3_style.TONES for dungeon palette entries."""
    if name not in _DIDX:
        c = ST.hexrgb(DPAL[name])
        ST.TONES.append(np.stack([c, c, c]))
        _DIDX[name] = len(ST.TONES) - 1
    return _DIDX[name]


# --------------------------------------------------------------------------------------------------------------
# Weathered stone masonry helpers
# --------------------------------------------------------------------------------------------------------------
def _course_layout(Z, z0, seed=1):
    """Variable-height stone courses (~0.15..0.21u) with clean horizontal mortar joints."""
    # Pre-baked repeating 8-course pattern of varied heights (sum = 1.44u) so vertical rhythm looks hand-laid
    hs = np.array([0.19, 0.16, 0.21, 0.15, 0.18, 0.20, 0.16, 0.19], dtype=np.float32)
    edges = np.concatenate([[0.0], np.cumsum(hs)])
    per = float(edges[-1])
    zz = np.maximum(Z - z0, 0.0)
    cyc = np.floor(zz / per)
    rem = zz - cyc * per
    ci = np.clip(np.searchsorted(edges[1:], rem, side="right"), 0, len(hs) - 1)
    row = cyc * len(hs) + ci
    row_z0 = cyc * per + edges[ci]
    row_h = hs[ci]
    fz = (zz - row_z0) / np.maximum(row_h, 1e-4)
    return row, zz - row_z0, row_h, fz


def _block_grid(U, Z, z0=0.0, seed=1):
    """Periodic (period 1.0 along U) irregular coursed stone blocks.
    Returns (row, block_id, is_mortar, edge_dist_u, edge_dist_z, block_hash)."""
    row, dz, rh, fz = _course_layout(Z, z0, seed)
    # Periodic counts per 1.0u: 3, 4, or 5 stones per unit depending on course
    r_int = row.astype(np.int32)
    nb_lut = np.array([3, 4, 3, 5, 4, 3, 4, 3], dtype=np.int32)
    nb = nb_lut[(r_int + seed) % len(nb_lut)]
    bw = 1.0 / nb
    # Stagger each row by a deterministic fraction of a block
    stagger = hsh(row, seed + 13) * 0.65
    uu = (U + 0.5) * nb + stagger
    b_raw = np.floor(uu)
    b = np.mod(b_raw, nb)
    fu = (uu - b_raw) * bw         # distance from left joint in world units
    du = np.minimum(fu, bw - fu)
    dz_edge = np.minimum(dz, rh - dz)
    jw = 1.25 * GV
    is_m = (dz < jw) | (fu < jw)
    bh = hsh(row, b, seed + 3)
    return row, b, is_m, du, dz_edge, bh, fz


def _stone_mat_tone(bh, row, b, fz, Z, seed=1, dark_bias=0.0):
    """Choose slate-grey stone material + weathered per-block tone (no green/moss)."""
    m_mid, m_dk, m_lt = dm("stone_mid"), dm("stone_dark"), dm("stone_light")
    mm = np.where(bh > 0.68, m_lt, np.where(bh < 0.32, m_dk, m_mid))
    # Subtle micro-variation per stone + slight darkening near floor damp zone & bottom of each stone
    damp = -0.10 * np.clip(1.0 - Z / 0.36, 0.0, 1.0)
    wear = (hsh(row * 1.3, b * 2.7, seed + 19) - 0.5) * 0.16 - 0.04 * (1.0 - fz)
    tone = wear + damp + dark_bias
    return mm, tone


def _paint_masonry_face(S, face, plane, u0, u1, z0, z1, seed=1, depth=0.06, proud_prob=0.35, chip_prob=0.18,
                        dark_bias=0.0):
    """Sculpt weathered grey-slate blocks with 2-voxel recessed mortar, beveled edges, proud bosses & chips."""
    s, U, D = ST.fsub(S, face, plane, u0, u1, z0, z1, -depth, 2.0 * GV)
    if s is None:
        return
    row, b, is_m, du, dz_e, bh, fz = _block_grid(U, s.Z, z0=0.0, seed=seed)
    mm, tone = _stone_mat_tone(bh, row, b, fz, s.Z, seed=seed, dark_bias=dark_bias)

    # Corner/edge bevel: blocks pull back 1 GV right next to mortar joints for crisp Cycles highlights
    near_edge = (du < 2.2 * GV) | (dz_e < 2.2 * GV)
    # Random proud blocks (+1 GV) and slight chipped corners
    proud_h = hsh(row, b, seed + 31)
    is_proud = (~is_m) & (~near_edge) & (proud_h > (1.0 - proud_prob))
    chip = (hsh(np.floor(U / 0.05), np.floor(s.Z / 0.05), seed + 47) < chip_prob) & near_edge

    # Surface outward coordinate D_surf:
    #   mortar -> -2*GV, chipped edge -> -GV, beveled edge -> -0.6*GV, normal -> 0, proud -> +GV
    d_surf = np.where(is_m, -2.0 * GV,
             np.where(chip, -1.2 * GV,
             np.where(near_edge, -0.5 * GV,
             np.where(is_proud, 1.0 * GV, 0.0))))

    solid = D <= d_surf
    # Carve out air in front of d_surf (up to +2*GV)
    erase(S, s, ~solid & (D >= -2.2 * GV))
    mat_out = np.where(is_m, dm("mortar"), mm)
    tone_out = np.where(is_m, -0.06, tone + np.where(is_proud, 0.03, 0.0))
    put(S, s, solid, mat_out, tone_out, noise=0.035)


def _paint_parapet_cap(S, x0, x1, y0, y1, z_base, z_top, seed=1, raised_fn=None):
    """Stepped/chipped weathered parapet cap blocks matching `dungeon example 2.jfif`.
    `raised_fn(X, Y)` returns True for the higher outer parapet course (reaching `z_top`) and False for the
    slightly lower inner coping ledge (reaching `z_base`)."""
    s = sub(S, x0, x1, y0, y1, z_base - 0.14, z_top + GV)
    if s is None:
        return
    if raised_fn is None:
        raised = s.Y >= 0.02
    else:
        raised = raised_fn(s.X, s.Y)

    # Periodic coping stone joints along X and Y (period 1.0 so walls tile cleanly)
    # Use 4 stones per unit along each axis for chunky parapet cap stones
    n_cap = 4
    bw = 1.0 / n_cap
    ux = (s.X + 0.5) * n_cap + np.where(raised, 0.0, 0.5)
    uy = (s.Y + 0.5) * n_cap
    ix = np.mod(np.floor(ux), n_cap)
    iy = np.mod(np.floor(uy), n_cap)
    fx = (ux - np.floor(ux)) * bw
    fy = (uy - np.floor(uy)) * bw
    dx_e = np.minimum(fx, bw - fx)
    dy_e = np.minimum(fy, bw - fy)

    # Also detect the step boundary at Y ~ 0.02 (or X ~ -0.02 for corners)
    jw = 1.3 * GV
    joint = (fx < jw) | (np.abs(s.Y - 0.02) < jw)
    if raised_fn is not None:
        # Corner cap has joints along both X = -0.02 and Y = 0.02
        joint = (fx < jw) | (fy < jw) | (np.abs(s.Y - 0.02) < jw) | (np.abs(s.X + 0.02) < jw)

    ch = hsh(ix, iy, raised.astype(np.float32), seed + 71)
    # Uneven weathered cap height: 0..-2.5 GV variation on raised blocks, chipped edges near joints
    bevel = (dx_e < 2.2 * GV) | (dy_e < 2.2 * GV) | (np.abs(s.Y - y0) < 2.0 * GV) | (np.abs(s.Y - y1) < 2.0 * GV)
    chip = (hsh(np.floor(s.X / 0.045), np.floor(s.Y / 0.045), seed + 83) < 0.22) & bevel

    target_z = np.where(raised, z_top - np.floor(ch * 2.5) * GV, z_base - np.floor(ch * 1.5) * GV)
    target_z = np.where(joint, target_z - 2.5 * GV, np.where(chip, target_z - 2.0 * GV, np.where(bevel, target_z - 0.8 * GV, target_z)))
    # Clamp max height to exact z_top so overall sheet height stays exact 224 px
    target_z = np.minimum(target_z, z_top)

    keep = s.Z <= target_z
    erase(S, s, ~keep)
    mm = np.where(joint & (s.Z > target_z - 2.0 * GV), dm("mortar"),
         np.where(ch > 0.55, dm("stone_cap"), np.where(ch < 0.25, dm("stone_dark"), dm("stone_light"))))
    tone = (ch - 0.5) * 0.16 + np.where(s.Z > target_z - 2.0 * GV, 0.04, -0.02)
    put(S, s, keep & (s.Z >= z_base - 0.14), mm, tone, noise=0.03)


def _base_wall(seed=1, variant=0):
    """Build a solid 0.44u-thick tall weathered dungeon wall (L: along X in [-0.5, 0.5], facing -Y)."""
    S = Vox(-0.5, 0.5, -WALL_T - 0.22, WALL_T + 0.08, H_TALL + 2 * GV)
    # Solid masonry core up to H_TALL (cap function carves the stepped profile cleanly)
    box(S, -0.5, 0.5, -WALL_T, WALL_T, 0.0, H_TALL, dm("stone_mid"), tone=-0.04, noise=0.03)
    # Front (-Y) and back (+Y) coursed masonry faces
    _paint_masonry_face(S, "-y", -WALL_T, -0.5, 0.5, 0.0, H_BODY, seed=seed, proud_prob=0.35, chip_prob=0.20)
    _paint_masonry_face(S, "+y", WALL_T, -0.5, 0.5, 0.0, H_TALL, seed=seed + 10, proud_prob=0.25, chip_prob=0.15)
    # Raised back parapet's front-facing step (-Y face at y = 0.02, z = H_BODY..H_TALL)
    _paint_masonry_face(S, "-y", 0.02, -0.5, 0.5, H_BODY - 0.04, H_TALL, seed=seed + 20, depth=0.04, proud_prob=0.2)

    # Subtle weathered base plinth foot on variant 2 (heavy rough-hewn bottom course)
    if variant == 2:
        _paint_masonry_face(S, "-y", -WALL_T - GV, -0.5, 0.5, 0.0, 0.34, seed=seed + 55, depth=0.04,
                            proud_prob=0.45, chip_prob=0.12, dark_bias=-0.06)
        # Beveled weathered stringcourse ledge above plinth
        box(S, -0.5, 0.5, -WALL_T - 1.5 * GV, -WALL_T + GV, 0.34, 0.37, dm("stone_light"), tone=-0.02, noise=0.03)
    elif variant == 1:
        # Subtle recessed weathered iron ring mounted on mid-wall
        box(S, -0.035, 0.035, -WALL_T - 0.02, -WALL_T + 0.01, 1.38, 1.46, dm("iron"), tone=0.02)
        PR.ring(S, 0.0, -WALL_T - 0.035, 1.35, 0.055, 0.012, "xz", dm("iron"), tone=0.04) if False else None
        # Build iron ring directly with dm("iron")
        _iron_ring(S, 0.0, -WALL_T - 0.03, 1.35, 0.052, 0.012, "xz")

    # Stepped, chipped stone parapet cap
    _paint_parapet_cap(S, -0.5, 0.5, -WALL_T - 2 * GV, WALL_T + 2 * GV, H_BODY, H_TALL, seed=seed)
    return S


def _iron_ring(S, cx, cy, cz, R, r, plane="xz", mat_id=None, arc=None):
    """Torus ring using dungeon iron material."""
    mi = dm("iron") if mat_id is None else mat_id
    e = R + r + GV
    ex = {"xy": (e, e, r + GV), "xz": (e, r + GV, e), "yz": (r + GV, e, e)}[plane]
    s = sub(S, cx - ex[0], cx + ex[0], cy - ex[1], cy + ex[1], cz - ex[2], cz + ex[2])
    if s is None:
        return
    X, Y, Z = np.broadcast_arrays(s.X - cx, s.Y - cy, s.Z - cz)
    if plane == "xy":
        a, bq, c = X, Y, Z
    elif plane == "xz":
        a, bq, c = X, Z, Y
    else:
        a, bq, c = Y, Z, X
    d = np.hypot(np.hypot(a, bq) - R, c)
    mk = d <= r
    if arc is not None:
        ang = np.arctan2(bq, a) % (2 * math.pi)
        a0, a1 = arc[0] % (2 * math.pi), arc[1] % (2 * math.pi)
        mk &= (ang >= a0) & (ang <= a1) if a0 <= a1 else ((ang >= a0) | (ang <= a1))
    put(S, s, mk, mi, 0.02, noise=0.02)


def _rod(S, p0, p1, r, mat_id, tone=0.0):
    """Round rod from p0 to p1 using explicit material id."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    lo, hi = np.minimum(p0, p1) - r - GV, np.maximum(p0, p1) + r + GV
    s = sub(S, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
    if s is None:
        return
    d = p1 - p0
    L2 = max(float(d @ d), 1e-8)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    t = np.clip(((X - p0[0]) * d[0] + (Y - p0[1]) * d[1] + (Z - p0[2]) * d[2]) / L2, 0, 1)
    dist = np.sqrt((X - p0[0] - t * d[0]) ** 2 + (Y - p0[1] - t * d[1]) ** 2 + (Z - p0[2] - t * d[2]) ** 2)
    put(S, s, dist <= r, mat_id, tone, noise=0.02)


def _stone_chunk(S, cx, cy, cz, rx, ry, rz, yaw=0.0, pitch=0.0, mat_name="stone_mid", seed=1, tone=0.0):
    """Angular fractured stone block (superquadric / faceted box) for authentic crypt rubble."""
    rad = max(rx, ry, rz) * 1.45 + GV
    s = sub(S, cx - rad, cx + rad, cy - rad, cy + rad, max(0.0, cz - rad), cz + rad)
    if s is None:
        return
    X, Y, Z = np.broadcast_arrays(s.X - cx, s.Y - cy, s.Z - cz)
    cyw, syw = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    x1 = X * cyw + Y * syw
    y1 = -X * syw + Y * cyw
    z1 = Z
    x2 = x1 * cp - z1 * sp
    z2 = x1 * sp + z1 * cp
    # L-4 superellipsoid gives crisp chiseled flat faces with slightly worn beveled edges
    d = (np.abs(x2 / rx) ** 4 + np.abs(y1 / ry) ** 4 + np.abs(z2 / rz) ** 4) ** 0.25
    chip = (hsh(np.floor(s.X / 0.035), np.floor(s.Y / 0.035), np.floor(s.Z / 0.035), seed) - 0.5) * 0.14
    mk = (d + chip <= 1.0) & (s.Z >= 0.0)
    put(S, s, mk, dm(mat_name), tone + chip * 0.6, noise=0.03)


def _voussoir_arch(S, plane_y, sign_out, z_sill, z_spring, r_in, r_out, seed=1, proud=0.025):
    """Carved stone arch surround (radial wedge voussoirs + keystone + vertical jamb stones)."""
    # sign_out = -1 for -Y front face, +1 for +Y back face
    y_a = plane_y + sign_out * proud
    y_b = plane_y - sign_out * 0.04
    y0, y1 = min(y_a, y_b), max(y_a, y_b)
    s = sub(S, -r_out - 0.04, r_out + 0.04, y0, y1, z_sill, z_spring + r_out + 0.05)
    if s is None:
        return
    X, Z = s.X, s.Z
    dist = np.hypot(X, Z - z_spring)
    ang = np.arctan2(Z - z_spring, X)  # 0..pi across top arch

    # Arch ring above springline (9 radial voussoirs, center keystone slightly proud/tall)
    in_arch = (Z >= z_spring) & (dist >= r_in) & (dist <= r_out + 0.035 * (np.abs(ang - math.pi / 2) < 0.20))
    n_v = 9
    vi = np.floor(ang / math.pi * n_v)
    vf = (ang / math.pi * n_v) - vi
    v_joint = (vf < 0.075) | (vf > 0.925)
    is_key = (vi == 4)

    # Vertical stone jamb blocks below springline
    in_jamb = (Z < z_spring) & (Z >= z_sill) & (np.abs(X) >= r_in) & (np.abs(X) <= r_out)
    ji = np.floor((Z - z_sill) / 0.19)
    jf = ((Z - z_sill) / 0.19) - ji
    j_joint = jf < 0.08
    # Alternating long/short jamb quoin widths
    j_wide = np.where((ji % 2) == 0, r_out + 0.025, r_out - 0.01)
    in_jamb = in_jamb & (np.abs(X) <= j_wide)

    ring_mk = in_arch | in_jamb
    joint_mk = (in_arch & v_joint) | (in_jamb & j_joint)
    # Recessed joints cut 1.5 GV back from proud outer face
    d_out = (plane_y - s.Y) * (-sign_out)  # positive going outward from wall plane
    outer_cut = joint_mk & (d_out > 0.0)
    key_boost = np.where(is_key & in_arch, 0.015, 0.0)
    keep = ring_mk & (~outer_cut) & (d_out <= proud + key_boost)

    hv = hsh(np.where(in_arch, vi + 20, ji + (X > 0) * 10), seed + 61)
    mm = np.where(joint_mk, dm("mortar"),
         np.where(is_key & in_arch, dm("stone_cap"),
         np.where(hv > 0.55, dm("stone_light"), dm("stone_mid"))))
    tone = np.where(joint_mk, -0.06, (hv - 0.5) * 0.16 + 0.02)
    put(S, s, keep, mm, tone, noise=0.025)


# --------------------------------------------------------------------------------------------------------------
# dungeon_stone builders
# --------------------------------------------------------------------------------------------------------------
def wall_plain(variant=1):
    return _base_wall(seed=3 + variant * 19, variant=variant - 1)


def wall_alcove(lit=False):
    """Deep vaulted arched stone alcove recessed into the 0.44u masonry wall, with rubble & optional candles."""
    S = _base_wall(seed=41 if not lit else 53, variant=0)
    r_in = 0.29
    z_sill = 0.16
    z_spring = 1.18
    y_back = 0.08   # 0.30u deep recess from y=-0.22 to y=+0.08, leaving 0.14u solid stone back

    # Carve the deep vaulted niche cavity
    s = sub(S, -r_in, r_in, -WALL_T - 0.06, y_back, z_sill, z_spring + r_in + GV)
    op = (np.abs(s.X) <= r_in) & (s.Z >= z_sill) & ((s.Z < z_spring) | (np.hypot(s.X, s.Z - z_spring) <= r_in))
    erase(S, s, op)

    # Sculpt shadowed masonry on the recessed back wall of the alcove
    _paint_masonry_face(S, "-y", y_back, -r_in - 0.02, r_in + 0.02, z_sill, z_spring + r_in + 0.02,
                        seed=77, depth=0.05, proud_prob=0.25, chip_prob=0.15, dark_bias=-0.10)

    # Recessed stone sill slab protruding slightly at alcove bottom
    box(S, -r_in - 0.05, r_in + 0.05, -WALL_T - 0.03, y_back + 0.02, z_sill - 0.06, z_sill,
        dm("stone_light"), tone=-0.02, noise=0.03)
    # Carved stone voussoirs around the vaulted arch
    _voussoir_arch(S, -WALL_T, -1, z_sill, z_spring, r_in, r_in + 0.11, seed=43, proud=0.025)

    # Small weathered stone rubble chunks tucked in the alcove corners (like reference!)
    _stone_chunk(S, -0.19, -0.09, z_sill + 0.045, 0.075, 0.065, 0.05, yaw=0.4, mat_name="stone_mid", seed=2)
    _stone_chunk(S, -0.12, -0.15, z_sill + 0.03, 0.055, 0.045, 0.035, yaw=-0.5, mat_name="stone_dark", seed=3)
    _stone_chunk(S, 0.20, -0.05, z_sill + 0.04, 0.065, 0.055, 0.042, yaw=0.8, mat_name="stone_light", seed=4)

    if lit:
        # Warm glowing candle cluster seated on a small dark iron tray inside the vaulted alcove
        cz = z_sill
        box(S, -0.11, 0.11, -0.08, 0.05, cz, cz + 0.025, dm("iron"), tone=0.02)
        candles = [
            (0.00, -0.01, 0.21, 0.032),
            (-0.06, -0.03, 0.15, 0.026),
            (0.065, -0.02, 0.12, 0.024),
        ]
        for ci, (cx, cy, ch, cr) in enumerate(candles):
            # Melted wax pillar
            sc = sub(S, cx - cr - GV, cx + cr + GV, cy - cr - GV, cy + cr + GV, cz + 0.02, cz + 0.02 + ch)
            if sc is not None:
                rad = np.hypot(sc.X - cx, sc.Y - cy)
                drip = 0.006 * np.sin(np.arctan2(sc.Y - cy, sc.X - cx) * 5 + ci) * (sc.Z > cz + 0.02 + ch * 0.5)
                put(S, sc, rad <= cr + drip, dm("candle"), (hsh(ci, np.floor(sc.Z / 0.04)) - 0.5) * 0.08, noise=0.02)
            # Teardrop glowing flame (warm amber/gold core)
            fz0 = cz + 0.02 + ch
            fh = 0.14 if ci == 0 else 0.105
            fr = 0.032 if ci == 0 else 0.025
            sf = sub(S, cx - fr - GV, cx + fr + GV, cy - fr - GV, cy + fr + GV, fz0, fz0 + fh)
            if sf is not None:
                t = (sf.Z - fz0) / fh
                rad = np.hypot(sf.X - cx, sf.Y - cy)
                prof = fr * np.sin(np.clip(t, 0, 1) * math.pi * 0.85 + 0.15) * (1.0 - 0.60 * t)
                put(S, sf, rad <= prof, np.where(t < 0.45, dm("glow_core"), dm("glow_ember")), 0.0, glow=True, noise=0.04)
        # Warm glowing ember/wax-pool accent around the candle base so Cycles diffuse bounce warms the vault deeply
        sg = sub(S, -0.09, 0.09, -0.07, 0.04, cz + 0.02, cz + 0.06)
        if sg is not None:
            put(S, sg, np.hypot(sg.X, sg.Y + 0.015) <= 0.075, dm("glow_ember"), 0.0, glow=True, noise=0.05)
    return S


def wall_torch():
    """Tall weathered masonry wall with a forged wrought-iron wall sconce and lit torch."""
    S = _base_wall(seed=67, variant=0)
    yw = -WALL_T
    mi, mhi = dm("iron"), dm("iron_hi")

    # Ornate wrought-iron wall mount plate with rivets
    box(S, -0.055, 0.055, yw - 0.03, yw + 0.01, 1.24, 1.66, mi, tone=0.02)
    box(S, -0.07, 0.07, yw - 0.035, yw - 0.01, 1.28, 1.33, mhi, tone=0.04)
    box(S, -0.07, 0.07, yw - 0.035, yw - 0.01, 1.58, 1.63, mhi, tone=0.04)

    # Diagonal support bracket + horizontal arm + decorative forged scroll (tucked close to masonry for rich glow bounce)
    ty = yw - 0.115
    _rod(S, (0.0, yw - 0.02, 1.28), (0.0, ty + 0.015, 1.54), 0.016, mi, 0.03)
    _rod(S, (0.0, yw - 0.02, 1.56), (0.0, ty, 1.56), 0.016, mi, 0.03)
    _iron_ring(S, 0.0, yw - 0.06, 1.44, 0.036, 0.010, "yz")

    # Torch iron collar ring & basket cup
    _iron_ring(S, 0.0, ty, 1.56, 0.055, 0.014, "xy", mhi)
    _iron_ring(S, 0.0, ty, 1.66, 0.070, 0.014, "xy", mhi)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        _rod(S, (0.045 * math.cos(a), ty + 0.045 * math.sin(a), 1.54),
                (0.070 * math.cos(a), ty + 0.070 * math.sin(a), 1.69), 0.012, mi, 0.02)

    # Wooden torch shaft angled slightly outward
    _rod(S, (0.0, yw - 0.06, 1.26), (0.0, ty, 1.68), 0.030, dm("torch_wood"), -0.02)
    # Pitch-soaked burning torch head + rich sculpted flame (glow=True)
    sf = sub(S, -0.10, 0.10, ty - 0.10, ty + 0.10, 1.63, 2.02)
    if sf is not None:
        rad = np.hypot(sf.X, sf.Y - ty)
        t = np.clip((sf.Z - 1.63) / 0.39, 0.0, 1.0)
        flick = 0.018 * np.sin(np.arctan2(sf.Y - ty, sf.X) * 3.0 + sf.Z * 16.0) * t
        prof = np.where(t < 0.24, 0.068 + 0.012 * t, 0.076 * ((1.0 - (t - 0.24) / 0.76) ** 0.72)) + flick
        mk = rad <= prof
        mm = np.where(t < 0.14, dm("torch_wood"), np.where(t < 0.56, dm("glow_core"), dm("glow_ember")))
        put(S, sf, mk, mm, 0.0, glow=(t >= 0.12), noise=0.05)
    return S


def wall_arch():
    """Tall vaulted stone doorway archway pierced cleanly through the 0.44u masonry wall."""
    S = _base_wall(seed=89, variant=0)
    r_in = 0.33
    z_spring = 1.50
    z_thresh = 0.045

    # Cut full through-archway opening
    s = sub(S, -r_in, r_in, -WALL_T - 0.08, WALL_T + 0.08, z_thresh, z_spring + r_in + GV)
    op = (np.abs(s.X) <= r_in) & ((s.Z < z_spring) | (np.hypot(s.X, s.Z - z_spring) <= r_in))
    erase(S, s, op)

    # Dark weathered flagstone threshold slab at floor level
    box(S, -r_in - 0.04, r_in + 0.04, -WALL_T - 0.015, WALL_T + 0.015, 0.0, z_thresh,
        dm("flag_mid"), tone=-0.04, noise=0.03)

    # Sculpt coursed joints inside the thick barrel-vaulted intrados & side jamb reveals
    sv = sub(S, -r_in - 0.04, r_in + 0.04, -WALL_T, WALL_T, z_thresh, z_spring + r_in + 0.04)
    if sv is not None:
        dist = np.hypot(sv.X, sv.Z - z_spring)
        on_jamb = (sv.Z < z_spring) & (np.abs(sv.X) >= r_in) & (np.abs(sv.X) <= r_in + 2.5 * GV)
        on_vault = (sv.Z >= z_spring) & (dist >= r_in) & (dist <= r_in + 2.5 * GV)
        jy = ((sv.Y + WALL_T) / 0.15) % 1 < 0.09
        jz = ((sv.Z - z_thresh) / 0.20) % 1 < 0.09
        ang = np.arctan2(sv.Z - z_spring, sv.X)
        ja = ((ang / math.pi * 9) % 1) < 0.08
        mortar = (on_jamb & (jy | jz)) | (on_vault & (jy | ja))
        put(S, sv, mortar & S.occ[sv.sl], dm("mortar"), -0.06, noise=0.02)

    # Projecting weathered impost moldings at springline on both faces
    for sx in (-1, 1):
        x0 = sx * r_in - (0.14 if sx < 0 else 0.01)
        x1 = sx * r_in + (0.01 if sx < 0 else 0.14)
        box(S, x0, x1, -WALL_T - 0.035, WALL_T + 0.035, z_spring - 0.06, z_spring + 0.01,
            dm("stone_cap"), tone=0.02, noise=0.02)

    # Carved voussoir arch surrounds on both front (-Y) and back (+Y) faces
    _voussoir_arch(S, -WALL_T, -1, z_thresh, z_spring, r_in, r_in + 0.12, seed=91, proud=0.028)
    _voussoir_arch(S, WALL_T, +1, z_thresh, z_spring, r_in, r_in + 0.12, seed=97, proud=0.022)
    return S


def stub_plain(variant=1):
    """Low cut-away dungeon wall stub (exact 68 sheet px) with dark beveled cut-stone cap."""
    S = Vox(-0.5, 0.5, -WALL_T - 0.06, WALL_T + 0.06, H_STUB + 2 * GV)
    seed = 101 + variant * 17
    box(S, -0.5, 0.5, -WALL_T, WALL_T, 0.0, H_STUB - 2 * GV, dm("stone_mid"), tone=-0.04, noise=0.03)
    _paint_masonry_face(S, "-y", -WALL_T, -0.5, 0.5, 0.0, H_STUB - 2 * GV, seed=seed, proud_prob=0.32, chip_prob=0.18)
    _paint_masonry_face(S, "+y", WALL_T, -0.5, 0.5, 0.0, H_STUB - 2 * GV, seed=seed + 11, proud_prob=0.25, chip_prob=0.15)
    # Dark beveled cut-stone cap (top 2 GV)
    s = sub(S, -0.5, 0.5, -WALL_T, WALL_T, H_STUB - 2 * GV, H_STUB)
    if s is not None:
        rim = np.abs(s.Y) >= WALL_T - 3.0 * GV
        bevel_cut = (np.abs(s.Y) > WALL_T - 1.5 * GV) & (s.Z >= H_STUB - GV)
        mm = np.where(rim, dm("section_rim"), dm("section"))
        tone = np.where(rim, 0.03, (hsh(np.floor(s.X / 0.18), np.floor(s.Y / 0.18), seed) - 0.5) * 0.06)
        put(S, s, ~bevel_cut, mm, tone, noise=0.02)
    return S


def stub_rubble():
    """Crumbled low dungeon wall stub with jagged broken stone top and spilled rubble blocks."""
    S = stub_plain(variant=2)
    # Carve a natural jagged breach dip across the middle of the stub
    s = sub(S, -0.5, 0.5, -WALL_T - 0.06, WALL_T + 0.06, 0.30, H_STUB + GV)
    if s is not None:
        bx = np.floor((s.X + 0.5) / 0.125)
        dip = 0.28 * np.exp(-((s.X / 0.28) ** 2)) + 0.07 * (hsh(bx, np.floor((s.Y + 0.25) / 0.14), 123) - 0.5)
        cut_z = np.where(np.abs(s.X) > 0.42, H_STUB, H_STUB - np.maximum(dip, 0.0))
        erase(S, s, s.Z > cut_z)
        # Re-color newly exposed rough fractured stone top (instead of architectural cut cap inside the breach)
        breach_top = (np.abs(s.X) <= 0.42) & (s.Z <= cut_z) & (s.Z > cut_z - 3.5 * GV)
        put(S, s, breach_top & S.occ[s.sl], dm("stone_light"),
            (hsh(bx, 127) - 0.5) * 0.16, noise=0.035)
    # Spill angular rubble chunks along the front/back foot
    _stone_chunk(S, -0.14, -WALL_T - 0.07, 0.055, 0.08, 0.065, 0.055, yaw=0.35, mat_name="stone_mid", seed=201)
    _stone_chunk(S, 0.04, -WALL_T - 0.09, 0.04, 0.065, 0.055, 0.04, yaw=-0.45, mat_name="stone_dark", seed=202)
    _stone_chunk(S, 0.16, -WALL_T - 0.05, 0.045, 0.055, 0.05, 0.045, yaw=0.7, mat_name="stone_light", seed=203)
    return S


def corner_tall():
    """Tall vertex corner pier ([-T, +T] x [-T, +T], exact 224 sheet px) matching both L and R wall runs.
    Raised parapet follows (x <= -0.02) | (y >= 0.02), seamlessly connecting inner corners & run ends."""
    S = Vox(-WALL_T - 0.06, WALL_T + 0.06, -WALL_T - 0.06, WALL_T + 0.06, H_TALL + 2 * GV)
    box(S, -WALL_T, WALL_T, -WALL_T, WALL_T, 0.0, H_TALL, dm("stone_mid"), tone=-0.04, noise=0.03)
    # Coursed stone masonry on all four vertical faces (especially camera-facing -Y and +X)
    _paint_masonry_face(S, "-y", -WALL_T, -WALL_T, WALL_T, 0.0, H_BODY, seed=131, proud_prob=0.30, chip_prob=0.18)
    _paint_masonry_face(S, "+x", WALL_T, -WALL_T, WALL_T, 0.0, H_BODY, seed=137, proud_prob=0.30, chip_prob=0.18)
    _paint_masonry_face(S, "+y", WALL_T, -WALL_T, WALL_T, 0.0, H_TALL, seed=143, proud_prob=0.20, chip_prob=0.12)
    _paint_masonry_face(S, "-x", -WALL_T, -WALL_T, WALL_T, 0.0, H_TALL, seed=149, proud_prob=0.20, chip_prob=0.12)
    # Also paint the upper raised-parapet vertical faces on -Y (for x <= -0.02) and +X (for y >= 0.02)
    _paint_masonry_face(S, "-y", -WALL_T, -WALL_T, -0.02, H_BODY - 0.04, H_TALL, seed=151, depth=0.04, proud_prob=0.15)
    _paint_masonry_face(S, "+x", WALL_T, 0.02, WALL_T, H_BODY - 0.04, H_TALL, seed=157, depth=0.04, proud_prob=0.15)
    # Stepped corner cap matching both wall_L (raised y >= 0.02) and wall_R (raised x <= -0.02)
    _paint_parapet_cap(S, -WALL_T - 2 * GV, WALL_T + 2 * GV, -WALL_T - 2 * GV, WALL_T + 2 * GV,
                       H_BODY, H_TALL, seed=163, raised_fn=lambda X, Y: (X <= -0.02) | (Y >= 0.02))
    return S


def corner_stub():
    """Cutaway vertex corner stub ([-T, +T] x [-T, +T], exact 68 sheet px) with dark beveled cut-stone cap."""
    S = Vox(-WALL_T - 0.06, WALL_T + 0.06, -WALL_T - 0.06, WALL_T + 0.06, H_STUB + 2 * GV)
    box(S, -WALL_T, WALL_T, -WALL_T, WALL_T, 0.0, H_STUB - 2 * GV, dm("stone_mid"), tone=-0.04, noise=0.03)
    _paint_masonry_face(S, "-y", -WALL_T, -WALL_T, WALL_T, 0.0, H_STUB - 2 * GV, seed=171, proud_prob=0.28)
    _paint_masonry_face(S, "+x", WALL_T, -WALL_T, WALL_T, 0.0, H_STUB - 2 * GV, seed=177, proud_prob=0.28)
    _paint_masonry_face(S, "+y", WALL_T, -WALL_T, WALL_T, 0.0, H_STUB - 2 * GV, seed=181, proud_prob=0.20)
    _paint_masonry_face(S, "-x", -WALL_T, -WALL_T, WALL_T, 0.0, H_STUB - 2 * GV, seed=187, proud_prob=0.20)
    s = sub(S, -WALL_T, WALL_T, -WALL_T, WALL_T, H_STUB - 2 * GV, H_STUB)
    if s is not None:
        d_edge = np.minimum(WALL_T - np.abs(s.X), WALL_T - np.abs(s.Y))
        rim = d_edge <= 3.0 * GV
        bevel_cut = (d_edge < 1.5 * GV) & (s.Z >= H_STUB - GV)
        mm = np.where(rim, dm("section_rim"), dm("section"))
        put(S, s, ~bevel_cut, mm, np.where(rim, 0.03, 0.0), noise=0.02)
    return S


def pillar_tall(broken=False):
    """Freestanding heavy weathered crypt stone column (tall 224 sheet px or snapped broken stub)."""
    hmax = 1.45 if broken else H_TALL
    S = Vox(-0.36, 0.36, -0.36, 0.36, hmax + 2 * GV)
    # Stepped chamfered plinth base (z = 0..0.32)
    for (r, z0, z1, mn) in ((0.29, 0.0, 0.16, "stone_dark"), (0.25, 0.16, 0.28, "stone_mid"), (0.22, 0.28, 0.34, "stone_light")):
        s = sub(S, -r, r, -r, r, z0, z1)
        ch = (np.abs(s.X) + np.abs(s.Y)) <= (2 * r - 0.07)
        put(S, s, ch, dm(mn), (hsh(np.floor(s.X / 0.12), np.floor(s.Y / 0.12), int(z0 * 20)) - 0.5) * 0.14, noise=0.03)
    # Horizontal mortar groove between plinth & shaft
    box(S, -0.20, 0.20, -0.20, 0.20, 0.33, 0.35, dm("mortar"), tone=-0.04)

    # Coursed octagonal-chamfered stone shaft
    z_top_shaft = 1.32 if broken else (H_TALL - 0.42)
    s = sub(S, -0.20, 0.20, -0.20, 0.20, 0.34, z_top_shaft)
    if s is not None:
        r = 0.195
        oct_ok = (np.abs(s.X) <= r) & (np.abs(s.Y) <= r) & ((np.abs(s.X) + np.abs(s.Y)) <= 2 * r - 0.085)
        rowh = 0.22
        ci = np.floor((s.Z - 0.34) / rowh)
        fz = ((s.Z - 0.34) - ci * rowh)
        joint = fz < 1.3 * GV
        d_out = np.maximum(np.maximum(np.abs(s.X), np.abs(s.Y)), (np.abs(s.X) + np.abs(s.Y) + 0.085) * 0.5)
        recess = joint & (d_out > r - 1.5 * GV)
        # Subtle vertical fluting/chiseled relief on flat cardinal faces
        ch = hsh(ci, np.floor((s.X + s.Y) / 0.22), 211)
        mm = np.where(joint, dm("mortar"), np.where(ch > 0.62, dm("stone_light"), np.where(ch < 0.32, dm("stone_dark"), dm("stone_mid"))))
        tone = (ch - 0.5) * 0.16 - 0.04 * (fz / rowh)
        keep = oct_ok & ~recess
        if broken:
            # Diagonal jagged fracture plane across z = 0.88..1.28
            frac_z = 1.06 + 0.45 * s.X - 0.30 * s.Y + 0.09 * (hsh(np.floor(s.X / 0.07), np.floor(s.Y / 0.07), 223) - 0.5)
            keep = keep & (s.Z <= frac_z)
        put(S, s, keep, mm, tone, noise=0.03)

    if not broken:
        # Corbelled capital & chipped weathered abacus slab reaching exact H_TALL (matching weathered wall stone)
        for (r, z0, z1, mn) in ((0.22, z_top_shaft, z_top_shaft + 0.08, "stone_dark"),
                                (0.26, z_top_shaft + 0.08, z_top_shaft + 0.20, "stone_mid"),
                                (0.30, z_top_shaft + 0.20, H_TALL, "stone_light")):
            s = sub(S, -r, r, -r, r, z0, z1)
            ch = (np.abs(s.X) + np.abs(s.Y)) <= (2 * r - 0.07)
            groove = (np.abs(s.Z - z0) < 1.3 * GV) & (np.maximum(np.abs(s.X), np.abs(s.Y)) > r - 2.0 * GV)
            chip = (s.Z > H_TALL - 2.5 * GV) & (np.maximum(np.abs(s.X), np.abs(s.Y)) > r - 2.5 * GV) & (
                hsh(np.floor(s.X / 0.06), np.floor(s.Y / 0.06), 229) < 0.35)
            # Mortar cross-joint across abacus top so it reads as heavy dressed blocks, not flat concrete
            top_j = (s.Z > H_TALL - 2.2 * GV) & ((np.abs(s.X) < 1.1 * GV) | (np.abs(s.Y) < 1.1 * GV))
            mm = np.where(groove | top_j, dm("mortar"), dm(mn))
            tone = np.where(groove | top_j, -0.08, (hsh(np.floor(s.X / 0.14), np.floor(s.Y / 0.14), 233) - 0.5) * 0.14 - 0.03)
            put(S, s, ch & ~chip & ~(top_j & (s.Z > H_TALL - 1.2 * GV)), mm, tone, noise=0.03)
    else:
        # Fallen fractured column drums & stone rubble around broken base
        _stone_chunk(S, 0.22, -0.22, 0.065, 0.09, 0.075, 0.065, yaw=0.5, mat_name="stone_mid", seed=241)
        _stone_chunk(S, -0.20, -0.25, 0.045, 0.075, 0.06, 0.045, yaw=-0.6, mat_name="stone_light", seed=242)
        _stone_chunk(S, 0.06, -0.28, 0.035, 0.055, 0.05, 0.035, yaw=0.2, mat_name="stone_dark", seed=243)
    return S


# Hand-crafted seamless irregular flagstone cell layouts (u, v in [0, 1); list of (u0, v0, u1, v1) rects tiling [0,1)^2)
_FLAG_LAYOUTS = [
    # Variant 1: mixed large & medium weathered crypt flagstones (7 stones covering [0,1)^2 exactly)
    [
        (0.00, 0.00, 0.44, 0.36),
        (0.44, 0.00, 1.00, 0.28),
        (0.00, 0.36, 0.30, 0.68),
        (0.30, 0.36, 0.68, 0.68),
        (0.68, 0.28, 1.00, 0.68),
        (0.00, 0.68, 0.56, 1.00),
        (0.56, 0.68, 1.00, 1.00),
    ],
    # Variant 2: offset ashlar-flagstone mix with smaller keystone insert (8 stones)
    [
        (0.00, 0.00, 0.36, 0.34),
        (0.36, 0.00, 0.72, 0.34),
        (0.72, 0.00, 1.00, 0.46),
        (0.00, 0.34, 0.52, 0.66),
        (0.52, 0.34, 0.72, 0.66),
        (0.72, 0.46, 1.00, 0.76),
        (0.00, 0.66, 0.42, 1.00),
        (0.42, 0.66, 0.72, 1.00),
        (0.72, 0.76, 1.00, 1.00),
    ],
    # Variant 3: broad worn tomb slabs with narrow transverse filler stones (7 stones)
    [
        (0.00, 0.00, 0.54, 0.40),
        (0.54, 0.00, 1.00, 0.40),
        (0.00, 0.40, 0.26, 0.72),
        (0.26, 0.40, 0.74, 0.72),
        (0.74, 0.40, 1.00, 0.72),
        (0.00, 0.72, 0.46, 1.00),
        (0.46, 0.72, 1.00, 1.00),
    ],
]


def floor_crypt(var=1):
    """Worn beveled irregular weathered flagstones matching `dungeon example 2.jfif` (height 0.07u = terrain.json)."""
    S = Vox(-0.5, 0.5, -0.5, 0.5, 0.10)
    s = sub(S, -0.5, 0.5, -0.5, 0.5, 0.0, 0.09)
    u = s.X + 0.5   # 0..1
    v = s.Y + 0.5   # 0..1
    rects = _FLAG_LAYOUTS[(var - 1) % len(_FLAG_LAYOUTS)]
    sd = 301 + var * 29

    # Assign each (x, y) to its stone index and distance to nearest stone edge
    sid = np.zeros(s.shape, np.int32)
    edge_d = np.full(s.shape, 1.0, np.float32)
    corner_d = np.full(s.shape, 1.0, np.float32)
    for idx, (u0, v0, u1, v1) in enumerate(rects):
        in_r = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
        du = np.minimum(u - u0, u1 - u)
        dv = np.minimum(v - v0, v1 - v)
        ed = np.minimum(du, dv)
        cd = np.hypot(du, dv)
        sid = np.where(in_r, idx, sid)
        edge_d = np.where(in_r, ed, edge_d)
        corner_d = np.where(in_r, cd, corner_d)

    # Slight organic wobble on mortar edges (zero at cell boundary u/v in {0, 1} so adjacent tiles meet seamlessly!)
    bd_fade = np.clip(np.minimum(np.minimum(u, 1.0 - u), np.minimum(v, 1.0 - v)) / 0.05, 0.0, 1.0)
    wob = (hsh(np.floor(u / 0.045), np.floor(v / 0.045), sd) - 0.5) * 0.012 * bd_fade
    ed_w = edge_d + wob

    # Deep recessed mortar joints (~1.3 GV half-width -> ~2.6 GV total crevice), beveled rim (~2.6 GV), rounded corners
    joint = (ed_w < 1.35 * GV) | (corner_d < 2.2 * GV)
    bevel = (~joint) & ((ed_w < 2.9 * GV) | (corner_d < 3.8 * GV))

    # Occasional fine diagonal hairline crack across 1 stone in variant 2/3
    crack = np.zeros(s.shape, bool)
    if var >= 2:
        c_ang = 0.65 if var == 2 else -0.55
        cx0, cy0 = (0.48, 0.52) if var == 2 else (0.50, 0.55)
        cdist = np.abs((u - cx0) * math.cos(c_ang) + (v - cy0) * math.sin(c_ang) + 0.01 * np.sin((u + v) * 28.0))
        crack = (sid == 3) & (cdist < 0.75 * GV) & (~joint)

    hv = hsh(sid, sd + 5)
    base = 0.070
    # Per-stone slight height undulation + smooth bevel drop into deep mortar crevice
    stone_h = base + (hv - 0.5) * 0.008
    top = np.where(joint, 0.028,
          np.where(crack, 0.045,
          np.where(bevel, stone_h - 1.35 * GV, stone_h)))

    # Slate-grey flagstone palette (#898a84 / #777974 / #636562 with #494a48 / #343638 recessed mortar)
    # Balanced contrast so even a single variant tiles seamlessly 3x3 without a bright hotspot repeating
    m_lt, m_md, m_dk = dm("flag_light"), dm("flag_mid"), dm("flag_dark")
    m_stone = np.where(hv > 0.78, m_lt, np.where(hv < 0.24, m_dk, m_md))
    mm = np.where(joint, np.where(s.Z < 0.032, dm("flag_deep"), dm("flag_mortar")),
         np.where(crack, dm("flag_mortar"), m_stone))
    wear = (hsh(np.floor(u / 0.08), np.floor(v / 0.08), sd + 11) - 0.5) * 0.08
    tone = np.where(joint | crack, -0.06,
                    (hv - 0.5) * 0.11 + wear + np.where(bevel, -0.045, 0.015))
    put(S, s, s.Z <= top, mm, tone, noise=0.025)
    return S


# --------------------------------------------------------------------------------------------------------------
# dungeon_props builders
# --------------------------------------------------------------------------------------------------------------
def stairs_down():
    """1-cell recessed crypt stairwell descending into underground shadow (entry from -Y, descending toward +Y)."""
    S = Vox(-0.5, 0.5, -0.5, 0.5, 0.42)
    # Base flagstone surround rim around the stairwell opening
    box(S, -0.49, 0.49, -0.49, 0.49, 0.0, 0.07, dm("flag_mid"), tone=-0.02, noise=0.025)
    # Recessed stairwell opening cavity (x in [-0.34, 0.34], y in [-0.36, 0.36])
    erase(S, sub(S, -0.34, 0.34, -0.36, 0.36, 0.0, 0.10))

    # Pitch-dark crypt shaft floor at the deep end (+Y)
    box(S, -0.35, 0.35, -0.36, 0.36, 0.0, 0.02, dm("void"), tone=0.0, noise=0.0)

    # 6 descending stone steps stepping down & progressively darkening into crypt depth
    n_steps = 6
    step_mats = ["flag_light", "flag_mid", "stone_dark", "stone_deep", "mortar", "void"]
    step_tones = [0.02, -0.03, -0.08, -0.14, -0.20, -0.25]
    for k in range(n_steps):
        y0 = -0.38 + k * (0.64 / n_steps)
        y1 = y0 + (0.64 / n_steps)
        # Visual step height steps down slightly while keeping solid risers; deep end drops into void
        z1 = max(0.02, 0.072 - k * 0.009)
        s = sub(S, -0.34, 0.34, y0, y1, 0.0, z1)
        if s is not None:
            # Dark riser line at the front edge of each tread
            riser = (s.Y - y0) < 1.4 * GV
            joint_x = (np.abs(s.X) < 1.1 * GV) & ((k % 2) == 0)
            mm = np.where(riser | joint_x, dm("mortar_dark"), dm(step_mats[k]))
            put(S, s, True, mm, step_tones[k], noise=0.02)

    # Thick carved stone stairwell curb walls framing left (-X), right (+X), and back (+Y)
    curb_h = 0.25
    # Back curb (+Y)
    box(S, -0.48, 0.48, 0.34, 0.48, 0.0, curb_h, dm("stone_mid"), tone=-0.02, noise=0.03)
    _paint_masonry_face(S, "-y", 0.34, -0.46, 0.46, 0.0, curb_h - 0.04, seed=401, depth=0.04, proud_prob=0.2)
    # Left (-X) & Right (+X) stepped side curbs tapering down toward entry (-Y)
    for sx in (-1, 1):
        x0, x1 = (-0.48, -0.34) if sx < 0 else (0.34, 0.48)
        s = sub(S, x0, x1, -0.38, 0.48, 0.0, curb_h + 0.03)
        if s is not None:
            # Two neat masonry steps down toward the front entry
            hz = np.where(s.Y < -0.12, 0.14, np.where(s.Y < 0.14, 0.20, curb_h))
            cap = s.Z > hz - 2.5 * GV
            jb = ((s.Y + 0.4) / 0.22) % 1 < 0.08
            mm = np.where(jb, dm("mortar"), np.where(cap, dm("stone_cap"), dm("stone_mid")))
            put(S, s, s.Z <= hz, mm, np.where(cap, 0.04, -0.02), noise=0.025)
    # Back curb beveled stone cap
    box(S, -0.48, 0.48, 0.33, 0.49, curb_h - 0.035, curb_h + 0.015, dm("stone_cap"),
        tone=lambda s: (hsh(np.floor((s.X + 0.5) * 3), 409) - 0.5) * 0.12 + 0.03, noise=0.02)

    # Low wrought-iron handrail posts at the stairwell mouth
    for sx in (-0.41, 0.41):
        _rod(S, (sx, -0.30, 0.14), (sx, -0.30, 0.36), 0.016, dm("iron"), 0.02)
        _rod(S, (sx, -0.30, 0.35), (sx, 0.36, 0.38), 0.014, dm("iron_hi"), 0.03)
        _rod(S, (sx, 0.36, curb_h), (sx, 0.36, 0.40), 0.016, dm("iron"), 0.02)
    return S


def stairs_up():
    """1-cell stone crypt staircase ascending from -Y up to +Y with heavy stone cheek walls."""
    rise = 1.15
    S = Vox(-0.5, 0.5, -0.5, 0.5, rise + 0.35)
    # 6 weathered stone steps ascending toward +Y
    n = 6
    for k in range(n):
        z1 = rise * (k + 1) / n
        y0 = -0.48 + k * (0.96 / n)
        s = sub(S, -0.36, 0.36, y0 - 0.015, 0.48, 0.0, z1)
        if s is not None:
            nose = (s.Y < y0) & (s.Z > z1 - 0.045)
            body = (s.Y >= y0) | nose
            tread = s.Z > z1 - 2.0 * GV
            jb = np.floor((s.X + 0.36) / 0.24)
            jline = (((s.X + 0.36) / 0.24) % 1 < 0.06) & (s.Z > z1 - 0.16)
            hv = hsh(jb, k, 431)
            mm = np.where(jline, dm("mortar"), np.where(tread, dm("flag_light"),
                 np.where(hv > 0.5, dm("stone_mid"), dm("stone_dark"))))
            put(S, s, body, mm, (hv - 0.5) * 0.14 + np.where(tread, 0.04, -0.04), noise=0.025)
    # Stepped weathered stone cheek walls flanking left & right
    for sx in (-1, 1):
        x0, x1 = (-0.49, -0.36) if sx < 0 else (0.36, 0.49)
        s = sub(S, x0, x1, -0.48, 0.48, 0.0, rise + 0.28)
        if s is not None:
            step_z = 0.24 + np.clip((s.Y + 0.48) / 0.96, 0, 1) * rise
            # Quantize cheek wall top into 3 bold masonry steps
            step_z = 0.32 + np.floor(np.clip((s.Y + 0.48) / 0.96, 0, 0.999) * 3.0) * 0.38
            cap = s.Z > step_z - 2.5 * GV
            mm = np.where(cap, dm("stone_cap"), dm("stone_mid"))
            put(S, s, s.Z <= step_z, mm, np.where(cap, 0.04, -0.03), noise=0.03)
    return S


def chest_open():
    """Open looted chest matching `kit3_furn.py`'s `F_chest` exact dimensions & materials (built facing -Y = S)."""
    S = Vox(-0.55, 0.55, -0.45, 0.65, 0.95)
    # Exact same base body as F_chest: x in [-0.3, 0.3], y in [-0.18, 0.20], z in [0.0, 0.32]
    PR.planks(S, -0.3, 0.3, -0.18, 0.2, 0.0, 0.32, "wood", run="x", pw=0.08, seed=4)
    # Hollow out the interior cavity (leaving sturdy 0.045u walls & 0.09u floor)
    erase(S, sub(S, -0.255, 0.255, -0.135, 0.155, 0.09, 0.33))
    # Dark shadowed interior lining on floor & inner walls
    box(S, -0.255, 0.255, -0.135, 0.155, 0.08, 0.11, PR.m("woodd"), tone=-0.10, noise=0.02)
    box(S, -0.255, 0.255, 0.135, 0.155, 0.11, 0.31, PR.m("woodd"), tone=-0.08, noise=0.02)
    box(S, -0.255, -0.235, -0.135, 0.155, 0.11, 0.31, PR.m("woodd"), tone=-0.08, noise=0.02)

    # Matching iron corner brackets & iron straps on base body (from F_chest)
    for x in (-0.2, 0.2):
        box(S, x - 0.016, x + 0.016, -0.205, 0.225, 0.0, 0.32, PR.m("iron"), tone=0.03)
    for (x, y) in ((-0.3, -0.18), (0.3, -0.18), (-0.3, 0.2), (0.3, 0.2)):
        box(S, x - 0.02, x + 0.02, y - 0.02, y + 0.02, 0.0, 0.32, PR.m("iron"), tone=0.02)
    # Unlatched gold lockplate on front face
    box(S, -0.022, 0.022, -0.21, -0.19, 0.22, 0.31, PR.m("gold"), tone=0.0)
    box(S, -0.008, 0.008, -0.215, -0.205, 0.25, 0.28, PR.m("coal"), tone=0.0)

    # Hinged vaulted lid swung OPEN ~102 deg backward around hinge (y_h = 0.20, z_h = 0.32)
    yh, zh = 0.20, 0.32
    ang = math.radians(102.0)
    ca, sa = math.cos(ang), math.sin(ang)
    # In lid-local coordinates (ly in [-0.21, +0.21], lz in [0, 0.14]):
    #   ly = -0.21 is the hinged back edge (attached to yh, zh), ly = +0.21 is the swung-open front lip!
    #   Transform world (y, z) back to lid-local (ly_from_hinge, lz_out):
    #     dy = y - yh, dz = z - zh
    #     Along lid chord (from hinge toward front lip): u_lid = dy * (-ca) + dz * sa
    #     Outward from lid underside toward arched back: v_lid = dy * sa + dz * ca
    sl = sub(S, -0.33, 0.33, 0.14, 0.48, 0.29, 0.78)
    if sl is not None:
        dy = sl.Y - yh
        dz = sl.Z - zh
        u_lid = dy * (-ca) + dz * sa     # 0 at hinge .. 0.42 at open front lip
        v_lid = dy * sa + dz * ca        # 0 at flat rim .. +0.14 at vault apex
        ly_c = u_lid - 0.21              # -0.21 .. +0.21 centered on lid vault
        outer_e = np.hypot(ly_c / 0.215, v_lid / 0.145)
        inner_e = np.hypot(ly_c / 0.175, v_lid / 0.105)
        in_x = np.abs(sl.X) <= 0.315
        end_cap = np.abs(sl.X) >= 0.275
        lid_shell = in_x & (v_lid >= 0.0) & (outer_e <= 1.0) & ((inner_e >= 1.0) | end_cap)
        # Iron straps wrapping the vaulted lid at x = +-0.20
        is_strap = ((np.abs(sl.X + 0.20) <= 0.018) | (np.abs(sl.X - 0.20) <= 0.018)) & (v_lid >= -0.005) & (
            np.hypot(ly_c / 0.222, v_lid / 0.155) <= 1.0) & (inner_e >= 0.98)
        # Small gold hasp tab dangling from the open front lip
        hasp = (np.abs(sl.X) <= 0.02) & (u_lid >= 0.39) & (u_lid <= 0.43) & (v_lid >= -0.025) & (v_lid <= 0.02)
        mm = np.where(hasp, PR.m("gold"), np.where(is_strap, PR.m("iron"), PR.m("woodd")))
        tone = np.where(is_strap | hasp, 0.03, (hsh(np.floor(sl.X / 0.09), np.floor(u_lid / 0.08), 5) - 0.5) * 0.12)
        put(S, sl, lid_shell | is_strap | hasp, mm, tone, noise=0.02)
    return S


def sarcophagus(opened=False):
    """Carved weathered stone crypt sarcophagus (built facing -Y = S, long axis along X in [-0.46, 0.46])."""
    S = Vox(-0.56, 0.56, -0.44, 0.48, 0.80)
    # Stepped carved stone plinth base (z = 0..0.12)
    box(S, -0.46, 0.46, -0.28, 0.28, 0.0, 0.07, dm("sarc_dark"), tone=-0.02, noise=0.025)
    box(S, -0.43, 0.43, -0.25, 0.25, 0.07, 0.13, dm("sarc_stone"), tone=0.0, noise=0.025)

    # Carved stone coffin body (z = 0.13..0.48) with recessed architectural panels & corner pilasters
    box(S, -0.40, 0.40, -0.22, 0.22, 0.13, 0.48, dm("sarc_stone"), tone=0.0, noise=0.025)
    # Recessed decorative panels on front (-Y) and back (+Y) walls
    for py in (-0.22, 0.22):
        y0, y1 = (-0.22, -0.19) if py < 0 else (0.19, 0.22)
        for px in (-0.21, 0.0, 0.21):
            erase(S, sub(S, px - 0.075, px + 0.075, y0, y1, 0.19, 0.41))
            # Dark recessed panel backing
            yb = -0.19 if py < 0 else 0.18
            box(S, px - 0.075, px + 0.075, yb, yb + 0.015, 0.19, 0.41, dm("sarc_dark"), tone=-0.04)
    # Recessed end panels on -X and +X
    for px in (-0.40, 0.40):
        x0, x1 = (-0.40, -0.37) if px < 0 else (0.37, 0.40)
        erase(S, sub(S, x0, x1, -0.11, 0.11, 0.19, 0.41))
        xb = -0.37 if px < 0 else 0.36
        box(S, xb, xb + 0.015, -0.11, 0.11, 0.19, 0.41, dm("sarc_dark"), tone=-0.04)
    # Upper body cornice molding
    box(S, -0.42, 0.42, -0.24, 0.24, 0.45, 0.50, dm("sarc_trim"), tone=0.03, noise=0.02)

    if not opened:
        # Heavy beveled stone slab lid (z = 0.50..0.68) with raised carved crypt cross/sword relief
        sl = sub(S, -0.44, 0.44, -0.26, 0.26, 0.50, 0.68)
        if sl is not None:
            t = np.clip((sl.Z - 0.50) / 0.14, 0.0, 1.0)
            in_lid = (np.abs(sl.X) <= 0.44 - 0.06 * t) & (np.abs(sl.Y) <= 0.26 - 0.06 * t) & (sl.Z <= 0.64)
            # Carved cross/sword effigy relief along top centerline
            sword = (sl.Z >= 0.63) & (sl.Z <= 0.675) & (
                ((np.abs(sl.Y) <= 0.032) & (sl.X >= -0.30) & (sl.X <= 0.30)) |
                ((np.abs(sl.X + 0.14) <= 0.032) & (np.abs(sl.Y) <= 0.11))
            )
            # Subtle weathered crack across one corner of the lid
            crack = (np.abs((sl.X - 0.18) + (sl.Y - 0.02) * 0.7) < 0.011) & (sl.Z > 0.61)
            mm = np.where(crack, dm("mortar"), np.where(sword, dm("sarc_trim"), dm("sarc_stone")))
            tone = np.where(crack, -0.08, np.where(sword, 0.05, (hsh(np.floor(sl.X / 0.15), np.floor(sl.Y / 0.15), 501) - 0.5) * 0.10))
            put(S, sl, (in_lid | sword) & ~(crack & (sl.Z > 0.63)), mm, tone, noise=0.025)
    else:
        # Hollow out dark tomb interior
        erase(S, sub(S, -0.34, 0.34, -0.16, 0.16, 0.16, 0.52))
        box(S, -0.34, 0.34, -0.16, 0.16, 0.14, 0.18, dm("void"), tone=0.0, noise=0.0)
        # Dusty skeletal remains faintly resting inside the open sarcophagus
        _rod(S, (-0.18, 0.02, 0.21), (0.14, -0.02, 0.21), 0.022, dm("bone_dark"), -0.02)
        _rod(S, (-0.06, -0.07, 0.22), (0.12, 0.05, 0.22), 0.018, dm("bone"), 0.0)
        # Skull at head end (-X)
        _stone_chunk(S, -0.24, 0.01, 0.24, 0.055, 0.050, 0.052, yaw=0.2, mat_name="bone", seed=505)

        # Heavy beveled lid pushed askew (rotated ~18 deg & slid back toward +Y/+X)
        ang = math.radians(17.0)
        ca, sa = math.cos(ang), math.sin(ang)
        ox, oy = 0.06, 0.16
        sl = sub(S, -0.52, 0.54, -0.30, 0.47, 0.50, 0.69)
        if sl is not None:
            lx = (sl.X - ox) * ca + (sl.Y - oy) * sa
            ly = -(sl.X - ox) * sa + (sl.Y - oy) * ca
            t = np.clip((sl.Z - 0.50) / 0.14, 0.0, 1.0)
            in_lid = (np.abs(lx) <= 0.44 - 0.06 * t) & (np.abs(ly) <= 0.26 - 0.06 * t) & (sl.Z <= 0.64)
            sword = (sl.Z >= 0.63) & (sl.Z <= 0.675) & (
                ((np.abs(ly) <= 0.032) & (lx >= -0.30) & (lx <= 0.30)) |
                ((np.abs(lx + 0.14) <= 0.032) & (np.abs(ly) <= 0.11))
            )
            mm = np.where(sword, dm("sarc_trim"), dm("sarc_stone"))
            put(S, sl, in_lid | sword, mm, np.where(sword, 0.05, 0.0), noise=0.025)
    return S


def iron_rail():
    """Wrought-iron crypt railing (`dungeon example 2.jfif`, edge L: along X in [-0.5, 0.5], facing -Y)."""
    S = Vox(-0.5, 0.5, -0.10, 0.10, 0.85)
    mi, mhi = dm("iron"), dm("iron_hi")

    # Low weathered stone curb strip at railing base
    box(S, -0.5, 0.5, -0.055, 0.055, 0.0, 0.055, dm("stone_dark"),
        tone=lambda s: (hsh(np.floor((s.X + 0.5) * 4), 521) - 0.5) * 0.12, noise=0.025)

    # Bottom, mid, and top forged iron horizontal rails (spanning exact [-0.5, 0.5] for seamless runs)
    box(S, -0.5, 0.5, -0.018, 0.018, 0.11, 0.145, mi, tone=0.02)
    box(S, -0.5, 0.5, -0.016, 0.016, 0.50, 0.53, mi, tone=0.02)
    box(S, -0.5, 0.5, -0.024, 0.024, 0.64, 0.68, mhi, tone=0.04)

    # Sturdy vertical newel posts at x = -0.47, 0.0, +0.47 with pointed forged finials
    for px in (-0.48, 0.0, 0.48):
        box(S, px - 0.024, px + 0.024, -0.024, 0.024, 0.05, 0.72, mi, tone=0.03)
        # Finial collar + spear point
        box(S, px - 0.032, px + 0.032, -0.032, 0.032, 0.68, 0.71, mhi, tone=0.05)
        sp = sub(S, px - 0.024, px + 0.024, -0.024, 0.024, 0.72, 0.81)
        if sp is not None:
            f = (sp.Z - 0.72) / 0.09
            put(S, sp, np.maximum(np.abs(sp.X - px), np.abs(sp.Y)) <= 0.024 * (1.0 - f), mhi, 0.05, noise=0.02)

    # Vertical iron pickets & decorative wrought-iron rings / diagonal cross-bars (matching reference!)
    for px in (-0.36, -0.24, -0.12, 0.12, 0.24, 0.36):
        box(S, px - 0.011, px + 0.011, -0.011, 0.011, 0.13, 0.65, mi, tone=0.01)
    # Decorative rings in the upper frieze band (z = 0.53..0.64)
    for rx in (-0.42, -0.30, -0.18, -0.06, 0.06, 0.18, 0.30, 0.42):
        _iron_ring(S, rx, 0.0, 0.585, 0.042, 0.010, "xz", mhi)
    # Subtle diagonal X-brace in each bay (as in reference railing)
    for (xa, xb) in ((-0.46, -0.02), (0.02, 0.46)):
        _rod(S, (xa, 0.0, 0.14), (xb, 0.0, 0.50), 0.010, mi, 0.02)
        _rod(S, (xa, 0.0, 0.50), (xb, 0.0, 0.14), 0.010, mi, 0.02)
    return S


def rubble(var=1):
    """Angular weathered crypt stone rubble piles (3 distinct variants)."""
    S = Vox(-0.48, 0.48, -0.48, 0.48, 0.52)
    if var == 1:
        # Medium corner/wall-side masonry heap of angular fractured stones
        chunks = [
            (-0.08, 0.06, 0.08, 0.15, 0.11, 0.085, 0.30, 0.08, "stone_mid"),
            (0.11, -0.04, 0.07, 0.13, 0.10, 0.075, -0.45, -0.10, "stone_light"),
            (-0.02, -0.13, 0.055, 0.11, 0.085, 0.06, 0.85, 0.05, "stone_dark"),
            (0.02, 0.04, 0.18, 0.11, 0.09, 0.075, -0.25, 0.18, "stone_cap"),
            (-0.22, -0.03, 0.045, 0.085, 0.07, 0.048, 0.55, 0.0, "stone_dark"),
            (0.22, 0.09, 0.04, 0.075, 0.065, 0.045, -0.7, 0.1, "stone_mid"),
            (0.09, 0.14, 0.06, 0.095, 0.08, 0.06, 0.15, -0.1, "stone_dark"),
            (-0.15, -0.18, 0.028, 0.055, 0.045, 0.03, 0.4, 0.0, "stone_light"),
            (0.24, -0.14, 0.025, 0.05, 0.04, 0.028, -0.3, 0.0, "stone_mid"),
        ]
    elif var == 2:
        # Low scattered broken flagstone slabs & smaller stone chunks
        chunks = [
            (-0.12, -0.04, 0.035, 0.16, 0.12, 0.038, 0.22, 0.04, "flag_light"),
            (0.14, 0.07, 0.042, 0.14, 0.11, 0.044, -0.38, -0.08, "flag_mid"),
            (0.02, -0.16, 0.035, 0.10, 0.08, 0.038, 0.72, 0.05, "stone_mid"),
            (-0.04, 0.14, 0.05, 0.10, 0.085, 0.052, -0.15, 0.12, "stone_dark"),
            (0.06, -0.01, 0.085, 0.08, 0.07, 0.05, 0.45, -0.15, "stone_cap"),
            (-0.26, 0.08, 0.028, 0.06, 0.05, 0.03, -0.5, 0.0, "stone_dark"),
            (0.25, -0.10, 0.028, 0.06, 0.045, 0.03, 0.6, 0.0, "stone_light"),
        ]
    else:
        # Taller collapsed masonry mound
        chunks = [
            (0.0, 0.02, 0.10, 0.19, 0.16, 0.105, 0.15, 0.05, "stone_dark"),
            (-0.16, -0.08, 0.075, 0.13, 0.10, 0.08, 0.55, -0.08, "stone_mid"),
            (0.16, -0.06, 0.075, 0.13, 0.11, 0.08, -0.40, 0.10, "stone_mid"),
            (0.03, 0.16, 0.08, 0.14, 0.10, 0.085, -0.20, 0.0, "stone_light"),
            (-0.06, 0.04, 0.21, 0.13, 0.11, 0.085, 0.35, 0.14, "stone_light"),
            (0.08, -0.02, 0.22, 0.10, 0.09, 0.08, -0.60, -0.12, "stone_mid"),
            (0.0, 0.03, 0.31, 0.095, 0.08, 0.07, 0.25, 0.18, "stone_cap"),
            (-0.26, 0.05, 0.038, 0.075, 0.06, 0.04, 0.8, 0.0, "stone_dark"),
            (0.24, -0.18, 0.032, 0.065, 0.055, 0.035, -0.25, 0.0, "stone_light"),
        ]
    # Subtle dusty gravel base under the pile
    s = sub(S, -0.34, 0.34, -0.34, 0.34, 0.0, 0.03)
    if s is not None:
        r = np.hypot(s.X, s.Y)
        nz = hsh(np.floor(s.X / 0.03), np.floor(s.Y / 0.03), 600 + var)
        put(S, s, (r < 0.28 + 0.06 * nz) & (s.Z < 0.018 * (1.0 - r / 0.36) + 0.01 * nz),
            dm("flag_mortar"), (nz - 0.5) * 0.12, noise=0.03)
    for ci, (cx, cy, cz, rx, ry, rz, yaw, pitch, mn) in enumerate(chunks):
        _stone_chunk(S, cx, cy, cz, rx, ry, rz, yaw=yaw, pitch=pitch, mat_name=mn, seed=610 + var * 20 + ci)
    return S


def bones(var=1):
    """Scattered crypt bones & weathered skull (2 variants)."""
    S = Vox(-0.42, 0.42, -0.42, 0.42, 0.24)
    mb, mbd = dm("bone"), dm("bone_dark")

    def _femur(p0, p1):
        _rod(S, p0, p1, 0.017, mb, 0.0)
        for p in (p0, p1):
            _stone_chunk(S, p[0], p[1], p[2], 0.028, 0.024, 0.022, yaw=0.4, mat_name="bone", seed=701)

    def _skull(cx, cy, cz, yaw=0.0):
        # Cranium
        s = sub(S, cx - 0.09, cx + 0.09, cy - 0.09, cy + 0.09, max(0.0, cz - 0.07), cz + 0.09)
        if s is not None:
            X, Y, Z = s.X - cx, s.Y - cy, s.Z - cz
            cyw, syw = math.cos(yaw), math.sin(yaw)
            lx = X * cyw + Y * syw
            ly = -X * syw + Y * cyw
            cran = np.sqrt((lx / 0.062) ** 2 + (ly / 0.072) ** 2 + ((Z - 0.01) / 0.062) ** 2) <= 1.0
            jaw = (np.abs(lx) <= 0.042) & (ly <= -0.02) & (ly >= -0.075) & (Z >= -0.05) & (Z <= 0.01)
            # Dark eye sockets on the -ly face
            eyes = (ly < -0.045) & (np.abs(Z - 0.005) < 0.018) & ((np.abs(lx - 0.022) < 0.015) | (np.abs(lx + 0.022) < 0.015))
            mm = np.where(eyes, dm("void"), np.where(Z < -0.01, mbd, mb))
            put(S, s, (cran | jaw) & (s.Z >= 0.0), mm, 0.0, noise=0.025)

    if var == 1:
        _skull(-0.08, -0.05, 0.065, yaw=0.45)
        _femur((-0.22, 0.10, 0.025), (0.16, 0.04, 0.025))
        _femur((-0.02, -0.18, 0.025), (0.24, 0.14, 0.03))
        # Curved rib fragments
        for k in range(4):
            rx = 0.08 + k * 0.038
            _iron_ring(S, rx, -0.06, 0.02, 0.075, 0.011, "yz", mat_id=mbd, arc=(0.15, math.pi * 0.85))
    else:
        _femur((-0.20, -0.08, 0.025), (0.14, 0.12, 0.025))
        _femur((-0.14, 0.14, 0.025), (0.18, -0.10, 0.032))
        _skull(0.14, 0.06, 0.06, yaw=-0.65)
        _stone_chunk(S, -0.18, 0.04, 0.035, 0.06, 0.05, 0.035, yaw=0.3, mat_name="stone_dark", seed=711)
    return S


def cobweb():
    """Delicate dusty cobweb draped in the upper corner of a crypt wall (edge L: along X, facing -Y)."""
    S = Vox(-0.5, 0.5, -WALL_T - 0.14, -WALL_T + 0.02, H_BODY + 0.05, 1.35)
    mw = dm("web")
    yw = -WALL_T - 0.02
    # Anchor corner at top-left of the wall segment (-0.48, yw, 2.58)
    ax, az = -0.48, 2.58
    # 6 radial silk spokes fanning down-right across the stone wall face
    angles = [-0.08, -0.32, -0.58, -0.84, -1.12, -1.42]
    lengths = [0.64, 0.62, 0.58, 0.54, 0.50, 0.46]
    pts = []
    for a, L in zip(angles, lengths):
        ex = ax + L * math.cos(a)
        ez = az + L * math.sin(a)
        _rod(S, (ax, yw, az), (ex, yw - 0.02, ez), 0.0085, mw, 0.02)
        pts.append((a, L))
    # 5 concentric catenary silk strands connecting the spokes
    for frac in (0.24, 0.42, 0.60, 0.78, 0.94):
        for i in range(len(pts) - 1):
            a0, L0 = pts[i]
            a1, L1 = pts[i + 1]
            p0 = np.array([ax + L0 * frac * math.cos(a0), yw - 0.02 * frac, az + L0 * frac * math.sin(a0)])
            p1 = np.array([ax + L1 * frac * math.cos(a1), yw - 0.02 * frac, az + L1 * frac * math.sin(a1)])
            mid = 0.5 * (p0 + p1) + np.array([0.0, 0.0, -0.022 * frac])
            _rod(S, p0, mid, 0.0075, mw, -0.04)
            _rod(S, mid, p1, 0.0075, mw, -0.04)
    return S


# --------------------------------------------------------------------------------------------------------------
# Sheet catalogue & Kit v3 dispatcher
# --------------------------------------------------------------------------------------------------------------
SHEETS = ("dungeon_stone", "dungeon_props")
FACE4 = (("S", 0), ("E", 1), ("N", 2), ("W", 3))


def _lr(prefix, fn, meta):
    return [
        (f"{prefix}_L", fn, dict(meta, facing="L")),
        (f"{prefix}_R", lambda fn=fn: rot(fn(), 1), dict(meta, facing="R")),
    ]


def _four(prefix, fn, meta):
    return [
        (f"{prefix}_{sf}", (fn if k == 0 else (lambda fn=fn, k=k: rot(fn(), k))), dict(meta, facing=sf))
        for sf, k in FACE4
    ]


_PIECES_CACHE = {}


def pieces(sheet):
    """Return [(pid, builder_fn, meta)] for `dungeon_stone` or `dungeon_props`."""
    if sheet in _PIECES_CACHE:
        return _PIECES_CACHE[sheet]
    out = []
    if sheet == "dungeon_stone":
        # Tall back walls (224 sheet px = 112 map px)
        for v in (1, 2, 3):
            out += _lr(f"wall_plain_{v}", lambda v=v: wall_plain(v), {"kind": "edge", "variant": v})
        out += _lr("wall_alcove", lambda: wall_alcove(False), {"kind": "edge"})
        out += _lr("wall_alcove_lit", lambda: wall_alcove(True), {"kind": "edge", "lit": True})
        out += _lr("wall_torch", wall_torch, {"kind": "edge", "lit": True, "fire": "fire_small"})
        out += _lr("wall_arch", wall_arch, {"kind": "edge"})
        # Low front cut-away stubs (68 sheet px = 34 map px)
        for v in (1, 2):
            out += _lr(f"stub_plain_{v}", lambda v=v: stub_plain(v), {"kind": "edge", "cutaway": True, "variant": v})
        out += _lr("stub_rubble", stub_rubble, {"kind": "edge", "cutaway": True})
        # Corners & pillars
        out.append(("corner_tall", corner_tall, {"kind": "vertex"}))
        out.append(("corner_stub", corner_stub, {"kind": "vertex", "cutaway": True}))
        out.append(("pillar_tall", lambda: pillar_tall(False), {"kind": "cell"}))
        out.append(("pillar_broken", lambda: pillar_tall(True), {"kind": "cell"}))
        # Worn beveled crypt flagstones
        for v in (1, 2, 3):
            out.append((f"floor_crypt_{v}", lambda v=v: floor_crypt(v), {"kind": "cell", "variant": v}))
    elif sheet == "dungeon_props":
        out.append(("stairs_up", stairs_up, {"kind": "cell"}))
        out.append(("stairs_down", stairs_down, {"kind": "cell"}))
        out += _four("chest_open", chest_open, {"kind": "furniture", "cells": [1, 1], "tag": "chest_open"})
        out += _four("sarcophagus", lambda: sarcophagus(False), {"kind": "furniture", "cells": [1, 1], "tag": "sarcophagus"})
        out += _four("sarcophagus_open", lambda: sarcophagus(True), {"kind": "furniture", "cells": [1, 1], "tag": "sarcophagus_open"})
        out += _lr("iron_rail", iron_rail, {"kind": "edge"})
        for v in (1, 2, 3):
            out.append((f"rubble_{v}", lambda v=v: rubble(v), {"kind": "cell", "variant": v}))
        for v in (1, 2):
            out.append((f"bones_{v}", lambda v=v: bones(v), {"kind": "cell", "variant": v}))
        out += _lr("cobweb", cobweb, {"kind": "edge"})
    _PIECES_CACHE[sheet] = out
    return out


def has(sheet):
    return sheet in SHEETS


def builder(sheet, pid):
    if sheet not in SHEETS:
        return None
    return {p[0]: p[1] for p in pieces(sheet)}.get(pid)
