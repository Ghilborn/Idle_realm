"""Kit v3 native Bandit Camp module (A 2.0 standard):
  - `camp` (3 pieces, batch `c22`):
      1. `tent_SE` (2x2 cell, facing +x / SE toward campfire & camera):
         Weathered medieval bandit A-frame tent (~1.52u deep x 1.34u wide, ridge ~1.38u) in patched
         weathered tan canvas with muted forest-olive & dark-ochre stitched patches, visible ridge seam,
         gently sagging eaves, tied-back open triangular front flaps revealing a shaded dark interior
         with a rolled muted-crimson wool bedroll & small leather pack, crossed rough-bark timber poles
         with hemp rope lashings, and wooden peg stakes with taut diagonal guy-ropes.
      2. `tent_SW` (2x2 cell, facing -y / SW toward campfire & camera):
         Matching weathered A-frame tent rotated to face -y (SW), with distinct patch layout, subtle
         paler weathered canvas shift, and olive/ochre rolled bedroll so a Large Camp's two tents look
         handcrafted rather than identical clones.
      3. `campfire` (1x1 cell, lit=True):
         Organic irregular ring of weathered fieldstones around charred ash & dirt, stacked crossed
         charred firewood logs over a glowing orange-red-amber ember bed (real Cycles emission ->
         crisp additive `camp_glow.png`), and a 3-legged lashed timber tripod (~0.95u tall) with an
         iron link chain suspending a blackened cast-iron stew kettle with rim handles, stew surface,
         and wooden ladle sticking out.

Visual target: Kit v3 medieval grounding + `reference_art/enemies/bandits_reference.jpg`.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import kit3_style as ST  # noqa: E402
from kit3_style import Vox, sub, put, erase, box, rot, hsh, GV  # noqa: E402

# --------------------------------------------------------------------------------------------------------------
# Bandit Camp Palette (weathered canvas, olive/ochre patches, rough bark, hemp rope, fieldstone, embers, iron)
# --------------------------------------------------------------------------------------------------------------
CAMP_PAL = {
    # Weathered canvas (variant 0: warm weathered tan; variant 1: slightly cooler weathered flax/oatmeal)
    "canvas_base":      "#b89f78",
    "canvas_light":     "#cbb58e",
    "canvas_mid":       "#9f8660",
    "canvas_dark":      "#786245",
    "canvas_flax":      "#bdb39b",
    "canvas_flax_lt":   "#cdc4ad",
    "canvas_flax_mid":  "#9e957f",
    "canvas_flax_dk":   "#78705e",
    "canvas_interior":  "#34291f",
    "stitch_thread":    "#4c3e2d",
    # Rough-bark timber & split firewood
    "timber_mid":       "#4c3929",
    "timber_dark":      "#322419",
    "timber_light":     "#664e39",
    "wood_split":       "#8c6a45",
    "char_wood":        "#231d19",
    # Hemp rope & lashings
    "rope_mid":         "#9e8559",
    "rope_dark":        "#6e5a3b",
    # Interior bedroll & leather pack
    "bedroll_red":      "#702c2a",
    "bedroll_red_dk":   "#4c1c1b",
    "bedroll_olive":    "#4f5c39",
    "bedroll_ochre":    "#8f6b36",
    "leather_mid":      "#5a3922",
    "leather_dark":     "#3b2314",
    "brass_buckle":     "#b89346",
    "floor_dirt":       "#4d4234",
    # Campfire fieldstones, ash, embers, flames
    "stone_mid":        "#6e6a62",
    "stone_light":      "#858076",
    "stone_dark":       "#4d4943",
    "stone_soot":       "#302d2a",
    "ash_dark":         "#25221f",
    "ash_grey":         "#48443f",
    "ember_core":       "#ffc94d",
    "ember_orange":     "#ff6f1a",
    "ember_red":        "#c92d0e",
    # Cast-iron kettle, chain, stew & ladle
    "iron_black":       "#282a2d",
    "iron_highlight":   "#464a50",
    "stew_broth":       "#754322",
    "stew_chunk":       "#a16e3a",
    "stew_herb":        "#596b36",
    "ladle_wood":       "#825e3a",
}
_MIDX = {}


def cm(name):
    """Material index into kit3_style.TONES for camp palette entries."""
    if name not in _MIDX:
        c = ST.hexrgb(CAMP_PAL[name])
        ST.TONES.append(np.stack([c, c, c]))
        _MIDX[name] = len(ST.TONES) - 1
    return _MIDX[name]


# --------------------------------------------------------------------------------------------------------------
# Shared geometric helpers (A 2.0 voxel density)
# --------------------------------------------------------------------------------------------------------------
def _taper_rod(S, p0, p1, r0, r1, mat_id, tone=0.0, noise=0.035, bark=False, seed=1):
    """Tapered round rod from p0 (radius r0) to p1 (radius r1), optional rough bark texture."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    rmax = max(r0, r1) + GV * 1.5
    lo, hi = np.minimum(p0, p1) - rmax, np.maximum(p0, p1) + rmax
    s = sub(S, lo[0], hi[0], lo[1], hi[1], max(0.0, lo[2]), hi[2])
    if s is None:
        return
    d = p1 - p0
    L = max(float(np.linalg.norm(d)), 1e-6)
    L2 = L * L
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    t = np.clip(((X - p0[0]) * d[0] + (Y - p0[1]) * d[1] + (Z - p0[2]) * d[2]) / L2, 0.0, 1.0)
    dx = X - (p0[0] + t * d[0])
    dy = Y - (p0[1] + t * d[1])
    dz = Z - (p0[2] + t * d[2])
    dist = np.sqrt(dx * dx + dy * dy + dz * dz)
    rad = r0 + (r1 - r0) * t
    if bark:
        # Subtle organic bark grain ridges along the pole
        nz = hsh(np.floor(X / 0.035), np.floor(Y / 0.035), np.floor(Z / 0.065), seed)
        rad = rad + (nz - 0.5) * 0.008
        mk = dist <= rad
        mm = np.where(nz < 0.28, cm("timber_dark"),
             np.where(nz > 0.78, cm("timber_light"), mat_id))
        put(S, s, mk, mm, tone + (nz - 0.5) * 0.12, noise=noise)
    else:
        put(S, s, dist <= rad, mat_id, tone, noise=noise)


def _rope_lashing(S, cx, cy, cz, r, h, seed=1):
    """Coiled hemp rope lashing cluster around a pole intersection."""
    s = sub(S, cx - r - 0.03, cx + r + 0.03, cy - r - 0.03, cy + r + 0.03,
            max(0.0, cz - h - 0.02), cz + h + 0.02)
    if s is None:
        return
    X, Y, Z = s.X - cx, s.Y - cy, s.Z - cz
    # Bulged barrel shape with diagonal cord ribs
    rr = np.sqrt(X * X + Y * Y)
    zz = Z / max(h, 0.01)
    bulge = r * (1.0 - 0.28 * zz * zz)
    ang = np.arctan2(Y, X)
    rib = 0.009 * np.sin(Z * 155.0 + ang * 2.0 + seed)
    mk = (np.abs(Z) <= h) & (rr <= bulge + rib)
    mm = np.where(rib < -0.002, cm("rope_dark"), cm("rope_mid"))
    put(S, s, mk, mm, rib * 8.0, noise=0.04)


def _fieldstone(S, cx, cy, cz, rx, ry, rz, yaw=0.0, mat_name="stone_mid", soot_toward=(0.0, 0.0), seed=1):
    """Organic faceted weathered fieldstone with optional soot darkening facing the fire."""
    rmax = max(rx, ry, rz) + 0.05
    s = sub(S, cx - rmax, cx + rmax, cy - rmax, cy + rmax, max(0.0, cz - rz - 0.03), cz + rz + 0.04)
    if s is None:
        return
    c, sn = math.cos(yaw), math.sin(yaw)
    dx, dy, dz = s.X - cx, s.Y - cy, s.Z - cz
    lx = c * dx + sn * dy
    ly = -sn * dx + c * dy
    # Slightly flattened bottom and organically bumpy rock surface
    q = np.sqrt((lx / max(rx, 0.02)) ** 2 + (ly / max(ry, 0.02)) ** 2 + (dz / max(rz, 0.02)) ** 2)
    nz = hsh(np.floor(s.X / 0.048), np.floor(s.Y / 0.048), np.floor(s.Z / 0.048), seed)
    facet = 0.14 * np.sin(lx * 24.0 + seed) * np.cos(ly * 21.0 - seed)
    mk = (q + (nz - 0.5) * 0.24 + facet <= 1.0) & (s.Z >= 0.0)
    # Soot darkening on the side facing the fire center
    to_fire_x = soot_toward[0] - cx
    to_fire_y = soot_toward[1] - cy
    fl = max(math.hypot(to_fire_x, to_fire_y), 1e-5)
    dot_fire = (dx * to_fire_x + dy * to_fire_y) / (fl * max(rx, ry, 0.02))
    is_soot = (dot_fire > 0.28) & (s.Z < cz + rz * 0.55)
    mm = np.where(is_soot, cm("stone_soot"),
         np.where(dz > rz * 0.32, cm("stone_light"),
         np.where(nz < 0.25, cm("stone_dark"), cm(mat_name))))
    put(S, s, mk, mm, (nz - 0.5) * 0.12 + (0.04 if mat_name == "stone_light" else 0.0), noise=0.035)


# --------------------------------------------------------------------------------------------------------------
# Piece 1 & 2: Weathered Medieval Bandit A-Frame Tent (tent_SE & tent_SW)
# --------------------------------------------------------------------------------------------------------------
def _build_aframe_tent(variant=0):
    """Build A-frame bandit tent facing +x (SE).
    Footprint: 2x2 cells (x, y in [-1.0, 1.0]), depth ~1.52u along X, width ~1.34u along Y,
    ridge height ~1.38u (poles cross to ~1.54u).
    variant=0 -> tent_SE (warm tan canvas, crimson bedroll)
    variant=1 -> tent_SW before rot(S, 3) (slightly paler weathered linen, olive/ochre bedroll, distinct patches)
    """
    S = Vox(-1.0, 1.0, -1.0, 1.0, 1.62)

    x_back = -0.75
    x_front = 0.75
    y_base = 0.67
    z_ridge = 1.38
    shell_t = 0.044  # ~2.9 voxels thick -> zero pinholes on sloped walls

    # Material palette selection per variant (subtle natural canvas tone distinction, no patchwork)
    m_base = cm("canvas_base") if variant == 0 else cm("canvas_flax")
    m_light = cm("canvas_light") if variant == 0 else cm("canvas_flax_lt")
    m_mid = cm("canvas_mid") if variant == 0 else cm("canvas_flax_mid")
    m_dark = cm("canvas_dark") if variant == 0 else cm("canvas_flax_dk")
    m_in = cm("canvas_interior")
    m_stitch = cm("stitch_thread")

    # ---- 1. Packed dirt / woven mat floor inside the tent ----------------------------------------------------
    s_fl = sub(S, x_back + 0.04, x_front - 0.04, -y_base + 0.06, y_base - 0.06, 0.0, 0.032)
    if s_fl is not None:
        nz = hsh(np.floor(s_fl.X / 0.05), np.floor(s_fl.Y / 0.05), 31 + variant)
        mk = (s_fl.Z <= 0.022 + 0.008 * nz)
        put(S, s_fl, mk, cm("floor_dirt"), (nz - 0.5) * 0.12, noise=0.04)

    # ---- 2. Main A-frame pitched canvas slopes (gently sagging eaves + cloth folds + stitched patches) --------
    s = sub(S, x_back - 0.05, x_front + 0.05, -y_base - 0.06, y_base + 0.06, 0.0, z_ridge + 0.06)
    if s is not None:
        X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
        u_x = np.clip((X - x_back) / (x_front - x_back), 0.0, 1.0)
        u_z = np.clip(Z / z_ridge, 0.0, 1.0)

        # Gentle catenary sag between front and back poles + soft cloth drape ripples
        sag = 0.034 * np.sin(math.pi * u_x) * np.sin(math.pi * u_z)
        ripple = 0.011 * np.sin(X * 15.0 + variant * 2.1 + Z * 2.2) * (1.0 - 0.5 * u_z)
        # Slight scalloped flare right at ground hem between stake tie points (x = -0.62, 0.0, +0.62)
        hem = np.clip(1.0 - Z / 0.16, 0.0, 1.0)
        scallop = 0.014 * hem * np.cos((X / 0.62) * math.pi)
        y_surf = y_base * (1.0 - u_z) - sag + ripple + scallop

        abs_y = np.abs(Y)
        # Normal distance to slope (slope angle ~ 64 deg, cos ~ 0.44 -> multiply horizontal thickness by ~1.12)
        h_thick = shell_t * 1.15
        in_x = (X >= x_back) & (X <= x_front)
        in_z = (Z >= 0.0) & (Z <= z_ridge + 0.02)
        on_slope = in_x & in_z & (abs_y <= y_surf) & (abs_y >= np.maximum(0.0, y_surf - h_thick))

        # Smooth organic canvas weave, soft vertical drape folds & gradual bottom-hem weathering (no blocky grid)
        fine_weave = (hsh(np.floor(X / 0.025), np.floor(Z / 0.025), 11 + variant) - 0.5) * 0.045
        # Smooth multi-frequency cloth drape & subtle natural weathering (continuous, zero rectangular artifacts)
        drape = (0.038 * np.sin(X * 15.0 + variant * 2.1 + Z * 2.2)
                 + 0.022 * np.sin(X * 6.5 - Z * 4.2 + variant * 1.3)
                 + 0.016 * np.cos(X * 10.5 + Z * 7.8 + variant * 0.7)) * (1.0 - 0.35 * u_z)
        hem_fade = np.clip(1.0 - Z / 0.24, 0.0, 1.0)
        hem_dirt = (Z < 0.09 + 0.035 * np.sin(X * 8.5 + variant) + 0.02 * np.cos(X * 17.0))
        # Natural canvas base with smooth tone modulation (no harsh material-swap blocks)
        is_inner = abs_y < (y_surf - h_thick * 0.52)
        mm = np.where(is_inner, m_in,
             np.where(hem_dirt, m_dark,
             np.where(Z > z_ridge - 0.18, m_light, m_base)))
        tone = np.where(is_inner, -0.08, fine_weave + drape - 0.11 * hem_fade + 0.04 * u_z - 0.02)

        # Ridge seam strip along top peak (visible stitched ridge cap)
        on_ridge = in_x & (Z >= z_ridge - 0.055) & (Z <= z_ridge + 0.032) & (abs_y <= 0.052)
        ridge_stitch = on_ridge & (Z < z_ridge - 0.030) & ((np.floor((X + 1.0) / 0.045) % 2) == 0)
        mm = np.where(ridge_stitch, m_stitch, np.where(on_ridge & (~is_inner), m_mid, mm))

        put(S, s, on_slope | on_ridge, mm, tone, noise=0.025)

    # ---- 3. Closed rear triangular wall (x = x_back) ---------------------------------------------------------
    s_bk = sub(S, x_back - 0.02, x_back + 0.05, -y_base, y_base, 0.0, z_ridge)
    if s_bk is not None:
        X, Y, Z = np.broadcast_arrays(s_bk.X, s_bk.Y, s_bk.Z)
        y_lim = y_base * (1.0 - np.clip(Z / z_ridge, 0.0, 1.0))
        mk = (np.abs(Y) <= y_lim) & (X >= x_back) & (X <= x_back + 0.042)
        is_inner = X > x_back + 0.022
        seam = (np.abs(Y) < 0.016) & (~is_inner)
        mm = np.where(is_inner, m_in, np.where(seam, m_stitch, np.where(Z < 0.14, m_dark, m_mid)))
        put(S, s_bk, mk, mm, -0.03, noise=0.03)

    # ---- 4. Tied-back open triangular front flaps (x = x_front) ----------------------------------------------
    s_fr = sub(S, x_front - 0.08, x_front + 0.09, -y_base - 0.04, y_base + 0.04, 0.0, z_ridge)
    if s_fr is not None:
        X, Y, Z = np.broadcast_arrays(s_fr.X, s_fr.Y, s_fr.Z)
        u_z = np.clip(Z / z_ridge, 0.0, 1.0)
        y_outer = y_base * (1.0 - u_z)
        # Sweeping tied-back doorway arch: cinched tight at z ~ 0.56, flaring slightly toward base and peak
        cinch = np.exp(-((Z - 0.56) / 0.30) ** 2)
        # Doorway half-width opens cleanly so interior bedroll/pack are clearly visible
        y_door = np.maximum(0.0, y_outer - (0.085 + 0.105 * cinch))
        # Above z = 1.12, the triangular peak closes nicely under the ridgepole
        y_door = np.where(Z > 1.12, 0.0, y_door)

        # Draped flap curls slightly outward (+x) where cinched
        x_flap = x_front + 0.035 * cinch * np.clip((np.abs(Y) - y_door) / 0.16, 0.0, 1.0)
        mk = (np.abs(Y) <= y_outer + 0.015) & (np.abs(Y) >= y_door) & (X >= x_flap - 0.036) & (X <= x_flap + 0.024)
        # Fold shadow near doorway edge & rope tie-back band at z ~ 0.56
        is_tie = (np.abs(Z - 0.56) < 0.024) & (np.abs(Y) >= y_door) & (np.abs(Y) <= y_outer + 0.02)
        is_edge = (np.abs(Y) - y_door) < 0.032
        mm = np.where(is_tie, cm("rope_mid"),
             np.where(is_edge, m_dark,
             np.where(Z < 0.14, m_dark, m_base)))
        put(S, s_fr, mk, mm, np.where(is_edge, -0.07, 0.02), noise=0.03)

    # ---- 5. Crossed rough-bark timber A-frame poles, ridgepole & hemp rope lashings --------------------------
    # Front crossed A-frame poles (protruding slightly above the peak)
    _taper_rod(S, (x_front + 0.025, -y_base + 0.01, 0.0), (x_front + 0.025,  0.11, 1.54),
               0.044, 0.032, cm("timber_mid"), bark=True, seed=21 + variant)
    _taper_rod(S, (x_front + 0.025,  y_base - 0.01, 0.0), (x_front + 0.025, -0.11, 1.54),
               0.044, 0.032, cm("timber_mid"), bark=True, seed=22 + variant)
    # Back crossed A-frame poles
    _taper_rod(S, (x_back - 0.025, -y_base + 0.01, 0.0), (x_back - 0.025,  0.10, 1.52),
               0.042, 0.031, cm("timber_mid"), bark=True, seed=23 + variant)
    _taper_rod(S, (x_back - 0.025,  y_base - 0.01, 0.0), (x_back - 0.025, -0.10, 1.52),
               0.042, 0.031, cm("timber_mid"), bark=True, seed=24 + variant)
    # Ridgepole resting in the crossed V-cradle
    _taper_rod(S, (x_back - 0.14, 0.0, z_ridge - 0.01), (x_front + 0.15, 0.0, z_ridge - 0.01),
               0.038, 0.038, cm("timber_mid"), bark=True, seed=25 + variant)
    # Hemp rope lashings at front and back peak intersections
    _rope_lashing(S, x_front + 0.025, 0.0, z_ridge - 0.01, 0.068, 0.058, seed=31 + variant)
    _rope_lashing(S, x_back - 0.025,  0.0, z_ridge - 0.01, 0.064, 0.054, seed=32 + variant)

    # ---- 6. Wooden peg stakes & taut diagonal guy-ropes on both sides ----------------------------------------
    for side_s in (-1, 1):
        for idx, sx in enumerate((-0.60, 0.0, 0.60)):
            # Angled wooden peg stake driven into ground
            stake_bot = (sx, side_s * 0.85, 0.0)
            stake_top = (sx, side_s * 0.90, 0.17)
            _taper_rod(S, stake_bot, stake_top, 0.026, 0.021, cm("timber_mid"), bark=True, seed=40 + idx + side_s)
            # Taut diagonal guy-rope from eave grommet down to stake notch
            eave_pt = (sx, side_s * 0.62, 0.21)
            tie_pt = (sx, side_s * 0.88, 0.11)
            _taper_rod(S, eave_pt, tie_pt, 0.016, 0.016, cm("rope_mid"), noise=0.02)
            # Small rope knot loop on stake
            _rope_lashing(S, tie_pt[0], tie_pt[1], tie_pt[2], 0.029, 0.018, seed=50 + idx)

    # ---- 7. Interior rolled wool bedroll & small leather pack (clearly visible through open doorway) ---------
    # Bedroll color differs between variant 0 (muted crimson) and variant 1 (olive + ochre)
    m_bed = cm("bedroll_red") if variant == 0 else cm("bedroll_olive")
    m_bed_dk = cm("bedroll_red_dk") if variant == 0 else cm("bedroll_ochre")
    # Place bedroll angled gently inside doorway, shifted slightly so it's framed cleanly from camera
    y_bed_sign = -1.0 if variant == 0 else 1.0
    # Unrolled wool blanket edge extending toward doorway
    s_bl = sub(S, -0.35, 0.42, -0.36, 0.36, 0.02, 0.085)
    if s_bl is not None:
        X, Y, Z = np.broadcast_arrays(s_bl.X, s_bl.Y, s_bl.Z)
        # Slightly organic rectangular blanket mat
        wob = 0.018 * np.sin(X * 14.0 + Y * 11.0)
        mk = (X >= -0.30) & (X <= 0.34 + wob) & (Y >= -0.28 + wob) & (Y <= 0.28 + wob) & (Z <= 0.062)
        stripe = (np.abs(X - 0.22) < 0.035) | (np.abs(X + 0.18) < 0.030)
        mm = np.where(stripe, m_bed_dk, m_bed)
        put(S, s_bl, mk, mm, -0.04, noise=0.035)

    # Rolled bedroll pillow/cylinder at the back-center of the blanket
    p_b0 = (-0.20, -0.27, 0.145)
    p_b1 = (-0.12,  0.27, 0.145)
    _taper_rod(S, p_b0, p_b1, 0.115, 0.115, m_bed, tone=-0.02, noise=0.035)
    # Two dark leather cinch straps around the rolled bedroll
    for frac in (0.28, 0.72):
        cx = p_b0[0] + (p_b1[0] - p_b0[0]) * frac
        cy = p_b0[1] + (p_b1[1] - p_b0[1]) * frac
        _taper_rod(S, (cx - 0.005, cy - 0.022, 0.145), (cx + 0.005, cy + 0.022, 0.145),
                   0.124, 0.124, cm("leather_dark"), noise=0.02)

    # Small leather pack leaning near the front-side inside the tent
    px, py = 0.24, y_bed_sign * 0.25
    s_pk = sub(S, px - 0.16, px + 0.16, py - 0.15, py + 0.15, 0.02, 0.28)
    if s_pk is not None:
        X, Y, Z = s_pk.X - px, s_pk.Y - py, s_pk.Z - 0.13
        q = np.sqrt((X / 0.115) ** 2 + (Y / 0.105) ** 2 + (Z / 0.115) ** 2)
        mk = (q <= 1.0) & (s_pk.Z >= 0.025)
        # Top flap seam & straps + tiny brass buckle facing doorway (+x)
        is_strap = (np.abs(Y) < 0.022) & (X > 0.03) & (Z < 0.05)
        is_buckle = (np.abs(Y) < 0.024) & (X > 0.075) & (np.abs(Z - 0.01) < 0.022)
        mm = np.where(is_buckle, cm("brass_buckle"),
             np.where(is_strap, cm("leather_dark"),
             np.where(Z > 0.02, cm("leather_mid"), cm("leather_dark"))))
        put(S, s_pk, mk, mm, 0.0, noise=0.03)

    return S


def tent_SE():
    """Weathered bandit A-frame tent facing +x (SE)."""
    return _build_aframe_tent(variant=0)


def tent_SW():
    """Weathered bandit A-frame tent facing -y (SW) — distinct variant rotated 90 deg CW."""
    return rot(_build_aframe_tent(variant=1), 3)


# --------------------------------------------------------------------------------------------------------------
# Piece 3: Bandit Campfire with Fieldstone Ring, Glowing Embers, Tripod & Cast-Iron Stew Kettle
# --------------------------------------------------------------------------------------------------------------
def campfire():
    """1x1 cell lit campfire: irregular fieldstone ring, charred ash, crossed firewood logs over
    a glowing Cycles-emissive ember bed, 3-legged lashed timber tripod (~0.95u tall), iron chain,
    blackened cast-iron stew kettle with rim handles, hearty stew, and wooden ladle."""
    S = Vox(-0.50, 0.50, -0.50, 0.50, 1.06)

    # ---- 1. Charred ash & packed dirt pit bed ----------------------------------------------------------------
    s_ash = sub(S, -0.40, 0.40, -0.40, 0.40, 0.0, 0.09)
    if s_ash is not None:
        rr = np.sqrt(s_ash.X ** 2 + s_ash.Y ** 2)
        nz = hsh(np.floor(s_ash.X / 0.04), np.floor(s_ash.Y / 0.04), 71)
        h_ash = np.clip(0.065 * (1.0 - (rr / 0.36) ** 2) + (nz - 0.5) * 0.018, 0.0, 0.08)
        mk = (rr <= 0.35 + (nz - 0.5) * 0.04) & (s_ash.Z <= h_ash)
        mm = np.where(nz > 0.55, cm("ash_grey"), cm("ash_dark"))
        put(S, s_ash, mk, mm, (nz - 0.5) * 0.10, noise=0.04)

    # ---- 2. Organic irregular ring of weathered fieldstones --------------------------------------------------
    stones = [
        # (angle_deg, radius, rx, ry, rz, mat_name, seed)
        (  8, 0.33, 0.105, 0.088, 0.088, "stone_mid",   101),
        ( 42, 0.34, 0.095, 0.082, 0.078, "stone_light", 102),
        ( 75, 0.32, 0.110, 0.086, 0.092, "stone_dark",  103),
        (108, 0.34, 0.096, 0.084, 0.082, "stone_mid",   104),
        (140, 0.33, 0.108, 0.092, 0.095, "stone_light", 105),
        (174, 0.32, 0.098, 0.084, 0.084, "stone_mid",   106),
        (206, 0.35, 0.106, 0.088, 0.088, "stone_dark",  107),
        (238, 0.33, 0.094, 0.082, 0.078, "stone_mid",   108),
        (270, 0.34, 0.112, 0.090, 0.094, "stone_light", 109),
        (304, 0.33, 0.100, 0.084, 0.082, "stone_mid",   110),
        (336, 0.32, 0.096, 0.082, 0.080, "stone_dark",  111),
    ]
    for ang_d, rad, rx, ry, rz, mn, sd in stones:
        a = math.radians(ang_d)
        cx, cy = rad * math.cos(a), rad * math.sin(a)
        _fieldstone(S, cx, cy, rz * 0.68, rx, ry, rz, yaw=a + 0.3, mat_name=mn, soot_toward=(0.0, 0.0), seed=sd)

    # ---- 3. Rich glowing orange-red-amber ember bed & licking flame tongues (real Cycles glow=True) ----------
    s_em = sub(S, -0.26, 0.26, -0.26, 0.26, 0.03, 0.29)
    if s_em is not None:
        X, Y, Z = np.broadcast_arrays(s_em.X, s_em.Y, s_em.Z)
        rr = np.sqrt(X * X + Y * Y)
        nz = hsh(np.floor(X / 0.032), np.floor(Y / 0.032), np.floor(Z / 0.032), 201)
        # Domed bed of glowing coals (z = 0.04..0.14)
        coal_h = 0.135 * np.clip(1.0 - (rr / 0.23) ** 2, 0.0, 1.0) + 0.025 * nz
        is_coal = (rr <= 0.22) & (Z >= 0.04) & (Z <= coal_h)

        # Stylized small flame licks rising under the stew kettle (z = 0.12..0.27)
        ang = np.arctan2(Y, X)
        flame_r = (0.115 * np.clip(1.0 - (Z - 0.11) / 0.16, 0.0, 1.0)
                   * (0.65 + 0.35 * np.sin(ang * 3.0 + Z * 14.0)))
        is_flame = (Z >= 0.11) & (Z <= 0.265) & (rr <= flame_r + (nz - 0.5) * 0.025)

        mk = is_coal | is_flame
        # Hot amber-yellow core -> glowing orange mid -> deep red-orange outer coals
        mm = np.where((rr < 0.085) & (Z > 0.085) & (nz > 0.35), cm("ember_core"),
             np.where((rr < 0.155) | is_flame, cm("ember_orange"), cm("ember_red")))
        put(S, s_em, mk, mm, 0.08, glow=True, noise=0.04)

    # ---- 4. Stacked crossed charred firewood logs ------------------------------------------------------------
    logs = [
        # (p0_outer, p1_inner, radius, seed)
        ((-0.27, -0.14, 0.08), ( 0.14,  0.09, 0.16), 0.044, 301),
        (( 0.26, -0.16, 0.08), (-0.12,  0.11, 0.17), 0.042, 302),
        ((-0.18,  0.24, 0.08), ( 0.11, -0.11, 0.15), 0.043, 303),
        (( 0.22,  0.21, 0.08), (-0.13, -0.09, 0.16), 0.040, 304),
        (( 0.02, -0.28, 0.09), (-0.04,  0.12, 0.18), 0.039, 305),
    ]
    for p0, p1, rad, sd in logs:
        p0a, p1a = np.array(p0, float), np.array(p1, float)
        # Outer half: weathered wood/bark; inner half: charred black with glowing red-orange tip
        pmid = p0a * 0.45 + p1a * 0.55
        _taper_rod(S, p0a, pmid, rad, rad * 0.94, cm("timber_mid"), bark=True, seed=sd)
        _taper_rod(S, pmid, p1a, rad * 0.94, rad * 0.80, cm("char_wood"), tone=-0.05, noise=0.04)
        # Glowing charred ember tip right where the log sits in the coals
        ptip0 = p0a * 0.18 + p1a * 0.82
        s_tp = sub(S, min(ptip0[0], p1a[0]) - rad, max(ptip0[0], p1a[0]) + rad,
                   min(ptip0[1], p1a[1]) - rad, max(ptip0[1], p1a[1]) + rad,
                   max(0.04, min(ptip0[2], p1a[2]) - rad), max(ptip0[2], p1a[2]) + rad)
        if s_tp is not None:
            d = p1a - ptip0
            L2 = max(float(d @ d), 1e-6)
            X, Y, Z = np.broadcast_arrays(s_tp.X, s_tp.Y, s_tp.Z)
            t = np.clip(((X - ptip0[0]) * d[0] + (Y - ptip0[1]) * d[1] + (Z - ptip0[2]) * d[2]) / L2, 0.0, 1.0)
            dist = np.sqrt((X - ptip0[0] - t * d[0]) ** 2 + (Y - ptip0[1] - t * d[1]) ** 2 +
                           (Z - ptip0[2] - t * d[2]) ** 2)
            # Only underside / tip glows
            mk = (dist <= rad * 0.82) & (t > 0.45) & (Z < p1a[2] + 0.01)
            put(S, s_tp, mk, cm("ember_red"), 0.04, glow=True, noise=0.03)

    # ---- 5. Rustic 3-legged lashed timber tripod (~0.95u tall) -----------------------------------------------
    # Leg bases positioned for a clean open isometric silhouette (none blocks the kettle from camera (+x, -y))
    apex = np.array([0.0, 0.0, 0.89])
    leg_bases = [
        np.array([-0.31,  0.31, 0.0]),   # NW back center
        np.array([ 0.37,  0.17, 0.0]),   # E-NE right
        np.array([-0.17, -0.37, 0.0]),   # W-SW left
    ]
    for idx, base in enumerate(leg_bases):
        # Extend each leg slightly past the apex so the 3 crossed tips protrude naturally
        vec = apex - base
        tip = apex + vec * 0.115
        _taper_rod(S, base, tip, 0.032, 0.022, cm("timber_mid"), bark=True, seed=401 + idx)
    # Coiled hemp rope lashing around the tripod apex
    _rope_lashing(S, 0.0, 0.0, 0.89, 0.056, 0.048, seed=410)

    # ---- 6. Iron link chain suspending the stew kettle -------------------------------------------------------
    # Vertical alternating oval iron chain links from tripod apex (z=0.86) down to bail handle (z=0.58)
    for i, lz in enumerate(np.linspace(0.60, 0.84, 6)):
        s_ch = sub(S, -0.05, 0.05, -0.05, 0.05, lz - 0.032, lz + 0.032)
        if s_ch is None:
            continue
        X, Y, Z = np.broadcast_arrays(s_ch.X, s_ch.Y, s_ch.Z)
        # Alternate link plane between X-Z and Y-Z
        u = X if (i % 2 == 0) else Y
        v = Y if (i % 2 == 0) else X
        dz = Z - lz
        ring_d = np.sqrt((np.sqrt((u / 0.022) ** 2 + (dz / 0.028) ** 2) - 1.0) ** 2 * 0.024 ** 2 + v * v)
        mk = ring_d <= 0.0115
        mm = np.where(dz > 0.01, cm("iron_highlight"), cm("iron_black"))
        put(S, s_ch, mk, mm, 0.0, noise=0.02)

    # ---- 7. Blackened cast-iron stew kettle, rim handles, hearty stew & wooden ladle -------------------------
    kz = 0.38
    s_kt = sub(S, -0.22, 0.22, -0.22, 0.22, 0.23, 0.52)
    if s_kt is not None:
        X, Y, Z = np.broadcast_arrays(s_kt.X, s_kt.Y, s_kt.Z)
        rr = np.sqrt(X * X + Y * Y)
        dz = Z - kz
        # Rounded cauldron belly (r=0.175 at z=0.38), slightly narrowed neck (z=0.45), flared rim (z=0.47..0.50)
        q_out = np.sqrt((rr / 0.172) ** 2 + (dz / 0.135) ** 2)
        q_in = np.sqrt((rr / 0.142) ** 2 + (dz / 0.112) ** 2)
        is_belly = (q_out <= 1.0) & (q_in >= 1.0) & (Z <= 0.465)
        # Flared iron lip / rim
        is_rim = (Z >= 0.455) & (Z <= 0.495) & (rr >= 0.130) & (rr <= 0.168)
        # Subtle cast-iron highlight on upper rim & outer shoulder
        mk_iron = is_belly | is_rim
        mm_iron = np.where(is_rim & (Z > 0.478), cm("iron_highlight"), cm("iron_black"))
        put(S, s_kt, mk_iron, mm_iron, 0.0, noise=0.025)

        # Hearty stew surface inside the kettle (z = 0.42..0.46)
        is_stew = (Z >= 0.42) & (Z <= 0.458) & (rr <= 0.136)
        nz_st = hsh(np.floor(X / 0.028), np.floor(Y / 0.028), 501)
        mm_stew = np.where(nz_st > 0.80, cm("stew_chunk"),
                  np.where(nz_st < 0.14, cm("stew_herb"), cm("stew_broth")))
        put(S, s_kt, is_stew, mm_stew, (nz_st - 0.5) * 0.10, noise=0.03)

    # Rim ear lugs & arched iron bail handle connecting kettle to the hanging chain
    for side_s in (-1, 1):
        # Place lugs along the diagonal perpendicular to camera view: (-1, -1) and (+1, +1) -> screen left & right
        lx, ly = side_s * 0.120, side_s * 0.120
        box(S, lx - 0.022, lx + 0.022, ly - 0.022, ly + 0.022, 0.46, 0.52, cm("iron_highlight"), noise=0.02)
    # Arched bail handle from (-0.12, -0.12, 0.50) over (0, 0, 0.60) to (+0.12, +0.12, 0.50)
    bail_pts = []
    for k in range(11):
        th = math.pi * k / 10.0
        r_b = 0.168 * math.cos(th)
        z_b = 0.49 + 0.115 * math.sin(th)
        bail_pts.append((r_b * 0.707, r_b * 0.707, z_b))
    for k in range(len(bail_pts) - 1):
        _taper_rod(S, bail_pts[k], bail_pts[k + 1], 0.013, 0.013, cm("iron_black"), noise=0.02)

    # Wooden ladle dipping into the stew and sticking diagonally out over the rim
    _taper_rod(S, (-0.03, 0.02, 0.43), (0.16, -0.09, 0.63), 0.016, 0.014, cm("ladle_wood"), tone=0.04, noise=0.03)
    # Ladle scoop bowl partially submerged in stew
    s_ld = sub(S, -0.08, 0.02, -0.03, 0.07, 0.42, 0.48)
    if s_ld is not None:
        q = np.sqrt(((s_ld.X + 0.03) / 0.038) ** 2 + ((s_ld.Y - 0.02) / 0.038) ** 2 + ((s_ld.Z - 0.45) / 0.022) ** 2)
        put(S, s_ld, q <= 1.0, cm("ladle_wood"), 0.02, noise=0.02)

    return S


# --------------------------------------------------------------------------------------------------------------
# Sheet catalogue & Kit v3 dispatcher
# --------------------------------------------------------------------------------------------------------------
SHEETS = ("camp",)

_PIECES_CACHE = {}


def pieces(sheet):
    """Return [(pid, builder_fn, meta)] for `camp` (3 pieces)."""
    if sheet in _PIECES_CACHE:
        return _PIECES_CACHE[sheet]
    out = []
    if sheet == "camp":
        out.append(("tent_SE", tent_SE, {"kind": "cell", "cells": [2, 2], "facing": "SE"}))
        out.append(("tent_SW", tent_SW, {"kind": "cell", "cells": [2, 2], "facing": "SW"}))
        out.append(("campfire", campfire, {"kind": "cell", "cells": [1, 1], "lit": True}))
    _PIECES_CACHE[sheet] = out
    return out


def has(sheet):
    return sheet in SHEETS


def builder(sheet, pid):
    if sheet not in SHEETS:
        return None
    return {p[0]: p[1] for p in pieces(sheet)}.get(pid)
