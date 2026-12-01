"""Kit v3 native Grungy Rotting Swamp Cave & Bog Witch Dungeon module (A 2.0 standard, v2 overhaul):
  - `bog_dungeon` (8 pieces, GV = 1/66u, VZ = 1/78.3837u):
      1. `bog_cave_entrance` (2x2 cell overworld POI "Sunken Grotto", facing -Y, lit=True):
         Crumbling jagged dark charcoal-brown wet rock arch reinforced with rotting dark timber
         lintel beams, upright jamb posts & hanging rusted chains, encrusted with sickly
         olive-ochre rotting slime & dead hanging moss, scattered skulls/ribcages in black mire
         at the mouth, and twin rusted iron-cage witch-fire lanterns emitting eerie pale-white &
         void-black flame (`S.glow=True`).
      2. `bog_gibbet_post` (1x1 cell, tall):
         Leaning rotting dark timber gallows / gibbet post braced in black mud & skulls, with a
         rusted iron chain suspending a corroded open-bar iron cage holding a slumped decaying
         skeleton.
      3. `bog_iron_brazier` (1x1 cell, lit=True):
         Squat corroded rusted iron-cage fire basket perched on grimy wet charcoal stones and
         skulls, holding stark black-and-white cursed witch fire (`S.glow=True` pale ghostly
         bone-white flame core ringed by matte void-black charcoal smoke tendrils).
      4. `bog_plank_walkway` (1x1 cell, low/flat, shadow=False):
         Broken, warped, slime-stained rotting timber duckboard planks half-sunk in black mud &
         murky sludge, with short mossy rotted corner posts and a sagging rusted iron chain.
      5. `bog_broken_cart` (1x1..1.2x1.2 cell):
         Collapsed rotting dark timber mine/swamp cart with splintered spoked wheels tilted
         half-submerged in black mire, sickly olive scum, and scattered skulls/bones.
      6. `bog_stalagmite_tall` (1x1 cell, tall):
         Heavily eroded, jagged stepped dark charcoal-brown wet cave stalagmite streaked with
         slimy dark olive-ochre rot/moss drips, crusty mineral grime, and bone fragments at its
         muddy base.
      7. `bog_rot_fungi` (1x1 cell, small, lit=True subtle dim glow):
         Cluster of dark decaying rust-crimson / bruised-ochre cave toadstools sprouting out of
         rotting waterlogged timber, rib bones, and black slime (muted, grungy, sickly).
      8. `bog_skull_sludge` (1x1 cell, low/flat, shadow=False):
         Grimy sunken ribcage, skulls, femurs, and rotting driftwood half-drowned in glistening
         stagnant dark mire & sickly yellow-olive slime scum.

Conventions match Kit v3 (`kit3_style.py`, `kit3_dungeon.py`, `kit3_cemetery.py`):
  - World origin (0, 0, 0), base z = 0, camera looks from (+X, -Y, +Z) toward origin.
  - Facing -Y (SW) puts the primary facade directly toward the isometric viewer.
  - `S.glow=True` marks light-emitting spectral pale-white / dim spore voxels.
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
# Grungy Rotting Swamp Cave Palette (directly inspired by swamp_cave_reference.jpg — ZERO bright clean greens!)
# --------------------------------------------------------------------------------------------------------------
BOG_PAL = {
    # Heavily desaturated dark charcoal-brown wet crumbling cave stone
    "rock_soot":     "#120f0c",
    "rock_deep":     "#1c1713",
    "rock_dark":     "#26201a",
    "rock_mid":      "#362d24",
    "rock_light":    "#483c30",
    "rock_grime":    "#594c3c",
    # Black mud & murky stagnant dark greenish-black mire water with slimy scum
    "mud_deep":      "#120e0b",
    "mud_dark":      "#1d1712",
    "mud_mid":       "#2b2219",
    "mud_wet":       "#3d3225",
    "mire_deep":     "#0d130f",
    "mire_mid":      "#172019",
    "mire_swirl":    "#253224",
    "mire_scum":     "#3e4625",
    "mire_glint":    "#606a49",
    # Sickly rotting olive-ochre / dead-bile slime & moss (ZERO bright emerald green!)
    "rot_deep":      "#1c1f0e",
    "rot_dark":      "#262a14",
    "rot_mid":       "#353a1b",
    "rot_bile":      "#4b4e24",
    "rot_crust":     "#626230",
    # Dark waterlogged rotting timber (high enough grain contrast to read crisply against black mud)
    "wood_deep":     "#18110b",
    "wood_dark":     "#261c14",
    "wood_mid":      "#382a1e",
    "wood_light":    "#4e3c2a",
    "wood_edge":     "#665039",
    # Rusted corroded iron (cages, chains, brazier, brackets, wheel tires)
    "iron_deep":     "#171210",
    "iron_dark":     "#281f1a",
    "iron_mid":      "#382a22",
    "iron_rust":     "#543a2b",
    "iron_crust":    "#704b36",
    # Scattered grimy bleached bog bones, skulls & skeletons
    "bone_grime":    "#534b3d",
    "bone_dark":     "#7c725e",
    "bone_mid":      "#9a8f78",
    "bone_light":    "#b5aa91",
    "void":          "#0a0908",
    "ghost_green":   "#7dff8a",
    "ghost_green_dim": "#3fa85a",
    # Dark rotting rust-crimson / bruised-brown cave fungi (NOT snow-white!)
    "fungi_stem_dk": "#2e241c",
    "fungi_stem":    "#4b3d30",
    "fungi_deep":    "#381915",
    "fungi_dark":    "#4a221d",
    "fungi_mid":     "#662d26",
    "fungi_light":   "#843f32",
    "fungi_gill":    "#6d523d",
    "fungi_spot":    "#9e7a5a",
    # Stark black-and-white Bog Witch cursed fire
    "void_wisp":     "#0b0c0f",
    "char_ash":      "#1e2126",
    "wisp_white":    "#edf3f5",
    "wisp_pale":     "#b8ccd2",
}
_BIDX = {}


def bm(name):
    """Material index into kit3_style.TONES for bog dungeon palette entries."""
    if name not in _BIDX:
        c = ST.hexrgb(BOG_PAL[name])
        ST.TONES.append(np.stack([c, c, c]))
        _BIDX[name] = len(ST.TONES) - 1
    return _BIDX[name]


# --------------------------------------------------------------------------------------------------------------
# Shared grungy rotting cave, timber, iron, bone & slime voxel helpers (vectorized at GV = 1/66u)
# --------------------------------------------------------------------------------------------------------------
def _taper_rod(S, p0, p1, r0, r1, mat_id, tone=0.0, noise=0.035, bark=False, iron=False, seed=1, glow=False):
    """Tapered round rod / branch / rusted iron bar from p0 (r0) to p1 (r1)."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    rmax = max(r0, r1) + GV * 1.6
    lo, hi = np.minimum(p0, p1) - rmax, np.maximum(p0, p1) + rmax
    s = sub(S, lo[0], hi[0], lo[1], hi[1], max(0.0, lo[2]), hi[2])
    if s is None:
        return
    d = p1 - p0
    L2 = max(float(d @ d), 1e-8)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    t = np.clip(((X - p0[0]) * d[0] + (Y - p0[1]) * d[1] + (Z - p0[2]) * d[2]) / L2, 0.0, 1.0)
    dx = X - (p0[0] + t * d[0])
    dy = Y - (p0[1] + t * d[1])
    dz = Z - (p0[2] + t * d[2])
    dist = np.sqrt(dx * dx + dy * dy + dz * dz)
    rad = r0 + (r1 - r0) * t
    nz = hsh(np.floor(X / 0.032), np.floor(Y / 0.032), np.floor(Z / 0.036), seed)
    if bark:
        ang = np.arctan2(dy, dx + 1e-5)
        rad = rad + 0.008 * np.sin(ang * 5.0 + t * 8.0 + seed) + (nz - 0.5) * 0.012
    mk = (dist <= rad) & (s.Z >= 0.0)
    if not mk.any():
        return
    if iron:
        m_out = np.where(nz > 0.74, bm("iron_crust"),
                np.where(nz > 0.46, bm("iron_rust"),
                np.where(nz < 0.24, bm("iron_deep"), bm("iron_mid"))))
        put(S, s, mk, m_out, (nz - 0.5) * 0.12, glow=glow, noise=noise)
    else:
        put(S, s, mk, mat_id, tone, glow=glow, noise=noise)


def _rot_timber_beam(S, p0, p1, hw, hh, seed=1, slime_top=True, splinter_ends=True, slime_thresh=0.60):
    """Waterlogged, splintered, rotting dark timber beam/plank from p0 to p1 with half-width hw & half-height hh."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    L = max(float(np.linalg.norm(d)), 1e-6)
    u = d / L
    # Orthonormal cross-section basis (v roughly horizontal, w roughly upward)
    up = np.array([0.0, 0.0, 1.0]) if abs(u[2]) < 0.92 else np.array([1.0, 0.0, 0.0])
    v = np.cross(u, up)
    v /= max(float(np.linalg.norm(v)), 1e-6)
    w = np.cross(v, u)
    pad = math.hypot(hw, hh) + GV * 2.2
    lo, hi = np.minimum(p0, p1) - pad, np.maximum(p0, p1) + pad
    s = sub(S, lo[0], hi[0], lo[1], hi[1], max(0.0, lo[2]), hi[2])
    if s is None:
        return
    X, Y, Z = np.broadcast_arrays(s.X - p0[0], s.Y - p0[1], s.Z - p0[2])
    lu = X * u[0] + Y * u[1] + Z * u[2]
    lv = X * v[0] + Y * v[1] + Z * v[2]
    lw = X * w[0] + Y * w[1] + Z * w[2]

    # Wood grain grooves along length + rotting chipped edges
    grain = np.sin(lv * 95.0 + lw * 40.0 + seed * 1.7)
    nz = hsh(np.floor(s.X / 0.032), np.floor(s.Y / 0.032), np.floor(s.Z / 0.036), seed)
    chip = (nz - 0.5) * 0.016
    end_jag = (hsh(np.floor(lv / 0.024), np.floor(lw / 0.024), seed + 13) - 0.5) * (0.075 if splinter_ends else 0.012)
    in_len = (lu >= -0.005 + end_jag) & (lu <= L + 0.005 + end_jag)
    in_cs = (np.abs(lv) <= hw + chip) & (np.abs(lw) <= hh + chip)
    mk = in_len & in_cs & (s.Z >= 0.0)
    if not mk.any():
        return

    # Dark wet crevices, lighter splintered ridges, sickly olive-ochre slime on upper exposed faces
    slime_nz = hsh(np.floor(s.X / 0.048), np.floor(s.Y / 0.048), np.floor(s.Z / 0.048), seed + 41)
    on_slime = slime_top & (lw > hh * 0.48) & (slime_nz > slime_thresh) & (s.Z > 0.06)
    is_damp_bot = (s.Z < 0.14) | (lw < -hh * 0.45)
    mm = np.where(on_slime,
                  np.where(slime_nz > 0.78, bm("rot_bile"), np.where(slime_nz > 0.62, bm("rot_mid"), bm("rot_dark"))),
         np.where(is_damp_bot | (grain < -0.55), bm("wood_deep"),
         np.where((grain > 0.55) & (nz > 0.52), bm("wood_light"),
         np.where(nz > 0.80, bm("wood_edge"),
         np.where(nz < 0.35, bm("wood_dark"), bm("wood_mid"))))))
    tone = (nz - 0.5) * 0.14 - 0.10 * np.clip(1.0 - s.Z / 0.24, 0.0, 1.0)
    put(S, s, mk, mm, tone, noise=0.035)


def _iron_chain(S, p0, p1, sag=0.0, link_r=0.024, seed=1):
    """Corroded rusted iron chain of alternating thick links along a sagging catenary curve."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    L = max(float(np.linalg.norm(p1 - p0)), 0.04)
    n_links = max(3, int(round(L / max(link_r * 1.45, 0.025))))
    d = p1 - p0
    u = d / L
    # Perpendicular axes for alternating link tilt
    ref = np.array([0.0, 1.0, 0.0]) if abs(u[1]) < 0.85 else np.array([1.0, 0.0, 0.0])
    v1 = np.cross(u, ref)
    v1 /= max(float(np.linalg.norm(v1)), 1e-6)
    v2 = np.cross(u, v1)

    for i in range(n_links):
        t0 = i / n_links
        t1 = (i + 1) / n_links
        tm = 0.5 * (t0 + t1)
        # Parabolic sag in -Z
        def pt(t):
            return p0 + d * t - np.array([0.0, 0.0, 4.0 * sag * t * (1.0 - t)])
        c = pt(tm)
        tang = pt(min(1.0, tm + 0.03)) - pt(max(0.0, tm - 0.03))
        tang /= max(float(np.linalg.norm(tang)), 1e-6)
        side = v1 if (i % 2 == 0) else v2
        # Local orthonormal basis around link center
        side = side - np.dot(side, tang) * tang
        side /= max(float(np.linalg.norm(side)), 1e-6)
        norm = np.cross(tang, side)

        rad_u = link_r * 1.10
        rad_v = link_r * 0.72
        tube = max(link_r * 0.42, GV * 0.65)
        e = rad_u + tube + GV
        s = sub(S, c[0] - e, c[0] + e, c[1] - e, c[1] + e, max(0.0, c[2] - e), c[2] + e)
        if s is None:
            continue
        X, Y, Z = np.broadcast_arrays(s.X - c[0], s.Y - c[1], s.Z - c[2])
        lu = X * tang[0] + Y * tang[1] + Z * tang[2]
        lv = X * side[0] + Y * side[1] + Z * side[2]
        ln = X * norm[0] + Y * norm[1] + Z * norm[2]
        # Elliptical ring distance approximation
        ell = np.hypot(lu / rad_u, lv / rad_v)
        ring_d = np.hypot((ell - 1.0) * (0.5 * (rad_u + rad_v)), ln)
        mk = (ring_d <= tube) & (s.Z >= 0.0)
        if not mk.any():
            continue
        nz = hsh(np.floor(s.X / 0.022), np.floor(s.Y / 0.022), np.floor(s.Z / 0.022), seed + i * 3)
        mm = np.where(nz > 0.70, bm("iron_crust"),
             np.where(nz > 0.42, bm("iron_rust"),
             np.where(nz < 0.22, bm("iron_deep"), bm("iron_dark"))))
        put(S, s, mk, mm, (nz - 0.5) * 0.12, noise=0.03)


def _poly_root(S, pts, radii, mat_main=None, mat_dk=None, mat_hi=None, seed=1, slime_top=False):
    """Gnarled rotting timber/driftwood/root strand with dark waterlogged bark & optional olive slime."""
    mm = bm("wood_mid") if mat_main is None else mat_main
    md = bm("wood_deep") if mat_dk is None else mat_dk
    mh = bm("wood_light") if mat_hi is None else mat_hi
    for i in range(len(pts) - 1):
        p0, p1 = np.array(pts[i], float), np.array(pts[i + 1], float)
        r0, r1 = radii[i], radii[i + 1]
        rmax = max(r0, r1) + GV * 2.0
        lo, hi = np.minimum(p0, p1) - rmax, np.maximum(p0, p1) + rmax
        s = sub(S, lo[0], hi[0], lo[1], hi[1], max(0.0, lo[2]), hi[2])
        if s is None:
            continue
        d = p1 - p0
        L2 = max(float(d @ d), 1e-8)
        X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
        t = np.clip(((X - p0[0]) * d[0] + (Y - p0[1]) * d[1] + (Z - p0[2]) * d[2]) / L2, 0.0, 1.0)
        dx = X - (p0[0] + t * d[0])
        dy = Y - (p0[1] + t * d[1])
        dz = Z - (p0[2] + t * d[2])
        dist = np.sqrt(dx * dx + dy * dy + dz * dz)
        ang = np.arctan2(dy, dx + 1e-5)
        nz = hsh(np.floor(X / 0.036), np.floor(Y / 0.036), np.floor(Z / 0.042), seed + i * 7)
        rad = r0 + (r1 - r0) * t + 0.007 * np.sin(ang * 5.0 + t * 9.0 + seed + i) + (nz - 0.5) * 0.011
        mk = (dist <= rad) & (s.Z >= 0.0)
        if not mk.any():
            continue
        m_out = np.where(dz < -rad * 0.25, md, np.where((dz > rad * 0.30) & (nz > 0.55), mh, mm))
        if slime_top:
            mnz = hsh(np.floor(X / 0.045), np.floor(Y / 0.045), np.floor(Z / 0.045), seed + 91)
            on_top = (dz > rad * 0.35) & (mnz > 0.46) & (s.Z > 0.06)
            m_out = np.where(on_top, np.where(mnz > 0.72, bm("rot_bile"), bm("rot_mid")), m_out)
        tone = (nz - 0.5) * 0.14 - 0.09 * np.clip(1.0 - s.Z / 0.24, 0.0, 1.0)
        put(S, s, mk, m_out, tone, noise=0.04)


def _slime_blob(S, cx, cy, cz, rx, ry, rz, seed=1):
    """Sickly rotting olive-ochre slime & dead-bile moss mound (ZERO bright green)."""
    s = sub(S, cx - rx - 0.04, cx + rx + 0.04, cy - ry - 0.04, cy + ry + 0.04,
            max(0.0, cz - rz - 0.04), cz + rz + 0.04)
    if s is None:
        return
    X, Y, Z = s.X - cx, s.Y - cy, s.Z - cz
    d = np.sqrt((X / max(rx, 0.02)) ** 2 + (Y / max(ry, 0.02)) ** 2 + (Z / max(rz, 0.02)) ** 2)
    nz = hsh(np.floor(s.X / 0.036), np.floor(s.Y / 0.036), np.floor(s.Z / 0.036), seed)
    mk = (d + (nz - 0.5) * 0.58 <= 1.0) & (s.Z >= 0.0)
    if not mk.any():
        return
    h2 = hsh(np.floor(s.X / 0.028), np.floor(s.Y / 0.028), np.floor(s.Z / 0.028), seed + 19)
    mm = np.where(Z > rz * 0.25,
         np.where(h2 > 0.70, bm("rot_crust"), np.where(h2 > 0.36, bm("rot_bile"), bm("rot_mid"))),
         np.where(h2 < 0.34, bm("rot_deep"), np.where(h2 < 0.66, bm("rot_dark"), bm("rot_mid"))))
    put(S, s, mk, mm, (nz - 0.5) * 0.14, noise=0.04)


def _slime_curtain(S, x0, x1, y_plane, sign_out, z_top, z_bot, seed=1, thick=0.068, density=0.74):
    """Dripping curtains of sickly olive-ochre slime & dead hanging moss."""
    ya = y_plane + sign_out * thick
    yb = y_plane - sign_out * 0.02
    y0, y1 = min(ya, yb), max(ya, yb)
    s = sub(S, x0, x1, y0, y1, max(0.0, z_bot), z_top)
    if s is None:
        return
    u = s.X
    w = max(x1 - x0, 0.08)
    t_z = np.clip((z_top - s.Z) / max(z_top - z_bot, 0.08), 0.0, 1.0)
    strand = 0.5 + 0.5 * np.sin(u * 24.0 + seed * 1.9 + np.sin(s.Z * 10.0 + seed) * 0.55)
    strand2 = hsh(np.floor(u / 0.038), seed + 5)
    reach = 0.22 + 0.78 * (0.50 * strand + 0.50 * strand2)
    edge = np.clip(np.minimum(u - x0, x1 - u) / (0.14 * w), 0.0, 1.0)
    reach = reach * (0.28 + 0.72 * edge)
    nz = hsh(np.floor(s.X / 0.028), np.floor(s.Y / 0.028), np.floor(s.Z / 0.030), seed + 13)
    d_out = (s.Y - y_plane) * sign_out
    max_d = thick * (1.0 - 0.54 * t_z) * (0.50 + 0.50 * nz)
    mk = (t_z <= reach) & (d_out >= -0.015) & (d_out <= max_d) & ((nz > (1.0 - density)) | (t_z < 0.20))
    if not mk.any():
        return
    mm = np.where(t_z > reach - 0.14, bm("rot_crust"),
         np.where(nz > 0.68, bm("rot_bile"),
         np.where(nz > 0.42, bm("rot_mid"),
         np.where(nz < 0.24, bm("rot_deep"), bm("rot_dark")))))
    put(S, s, mk, mm, (nz - 0.5) * 0.14 - 0.06 * t_z, noise=0.04)


def _crumbling_rock(S, cx, cy, cz, rx, ry, rz, yaw=0.0, pitch=0.0, seed=1, slime_cap=True):
    """Heavily eroded, chipped, crumbling dark charcoal-brown wet stone with sickly olive-ochre slime cap."""
    rad = max(rx, ry, rz) * 1.50 + GV
    s = sub(S, cx - rad, cx + rad, cy - rad, cy + rad, max(0.0, cz - rad), cz + rad)
    if s is None:
        return
    X, Y, Z = np.broadcast_arrays(s.X - cx, s.Y - cy, s.Z - cz)
    cyw, syw = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    x1 = X * cyw + Y * syw
    y1 = -X * syw + Y * cyw
    x2 = x1 * cp - Z * sp
    z2 = x1 * sp + Z * cp

    # Stepped angular crumbling limestone blocks (high L-norm + quantized shelf ledges)
    d = (np.abs(x2 / max(rx, 0.02)) ** 3.6 + np.abs(y1 / max(ry, 0.02)) ** 3.6 +
         np.abs(z2 / max(rz, 0.02)) ** 3.6) ** (1.0 / 3.6)
    step_z = np.floor((s.Z + 0.02) / 0.075)
    shelf = (hsh(step_z, np.floor(x2 / 0.09), seed + 3) - 0.5) * 0.20
    strata = 0.085 * np.sin(z2 * 26.0 + x2 * 7.0 + seed)
    chip = (hsh(np.floor(s.X / 0.042), np.floor(s.Y / 0.042), np.floor(s.Z / 0.042), seed) - 0.5) * 0.24
    mk = (d + shelf + strata + chip <= 1.0) & (s.Z >= 0.0)
    if not mk.any():
        return

    nz = hsh(np.floor(s.X / 0.032), np.floor(s.Y / 0.032), np.floor(s.Z / 0.032), seed + 23)
    is_crevice = (strata < -0.045) | (z2 < -rz * 0.35) | (nz < 0.16)
    is_grime = (z2 > rz * 0.08) & ((x2 - y1) < 0.04) & (nz > 0.72) & (d > 0.70)
    mm = np.where(is_crevice, bm("rock_soot"),
         np.where(is_grime, bm("rock_grime"),
         np.where(nz > 0.64, bm("rock_light"),
         np.where(nz < 0.36, bm("rock_deep"), bm("rock_mid")))))
    if slime_cap:
        mnz = hsh(np.floor(s.X / 0.040), np.floor(s.Y / 0.040), seed + 59)
        on_cap = (z2 > rz * (0.36 + 0.28 * (mnz - 0.5))) & (d > 0.56) & (mnz > 0.38)
        mm = np.where(on_cap, np.where(mnz > 0.74, bm("rot_bile"),
                      np.where(mnz > 0.54, bm("rot_mid"), bm("rot_dark"))), mm)
    damp = -0.12 * np.clip(1.0 - s.Z / 0.24, 0.0, 1.0)
    put(S, s, mk, mm, (nz - 0.5) * 0.14 + damp, noise=0.035)


def _bog_skull(S, cx, cy, cz, scale=1.0, yaw=0.0, pitch=0.0, seed=1, sunken_z=0.0):
    """Grimy bleached bog skull with deep carved eye sockets, nasal cavity & mud-stained base."""
    rad = 0.128 * scale + GV
    s = sub(S, cx - rad, cx + rad, cy - rad, cy + rad, max(0.0, cz - rad), cz + rad)
    if s is None:
        return
    X, Y, Z = np.broadcast_arrays(s.X - cx, s.Y - cy, s.Z - cz)
    cyw, syw = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    lx = (X * cyw + Y * syw) / scale
    ly0 = (-X * syw + Y * cyw) / scale
    lz0 = Z / scale
    ly = ly0 * cp - lz0 * sp
    lz = ly0 * sp + lz0 * cp

    cran = ((lx / 0.072) ** 2 + ((ly - 0.006) / 0.082) ** 2 + ((lz - 0.015) / 0.070) ** 2) <= 1.0
    cheek = (np.abs(lx) <= 0.064) & (ly <= -0.015) & (ly >= -0.074) & (lz >= -0.032) & (lz <= 0.016)
    jaw = (np.abs(lx) <= 0.044) & (ly <= -0.025) & (ly >= -0.082) & (lz >= -0.064) & (lz <= -0.012)
    solid = (cran | cheek | jaw) & (s.Z >= sunken_z)
    if not solid.any():
        return

    eye_l = ((lx + 0.028) / 0.021) ** 2 + ((lz - 0.002) / 0.021) ** 2 <= 1.0
    eye_r = ((lx - 0.028) / 0.021) ** 2 + ((lz - 0.002) / 0.021) ** 2 <= 1.0
    eyes = (eye_l | eye_r) & (ly < -0.038)
    nose = (np.abs(lx) <= 0.012) & (lz >= -0.034) & (lz <= -0.010) & (ly < -0.046)
    teeth = (lz <= -0.046) & (ly < -0.062) & (np.abs(np.abs(lx) - 0.018) < 0.006)

    nz = hsh(np.floor(s.X / 0.024), np.floor(s.Y / 0.024), np.floor(s.Z / 0.024), seed)
    peat = s.Z < (sunken_z + 0.035 * scale)
    mm = np.where(eyes | nose | teeth, bm("void"),
         np.where(peat, bm("bone_grime"),
         np.where(lz < -0.022, bm("bone_dark"),
         np.where((lz > 0.026) & (nz > 0.35), bm("bone_light"), bm("bone_mid")))))
    tone = np.where(eyes | nose | teeth, -0.15, (nz - 0.5) * 0.14)
    put(S, s, solid, mm, tone, noise=0.025)


def _bone_rod(S, p0, p1, r=0.016, seed=1):
    """Grimy bleached femur/long-bone with knobby condyle ends."""
    _taper_rod(S, p0, p1, r, r * 0.92, bm("bone_mid"), tone=0.01, noise=0.03, seed=seed)
    for k, p in enumerate((p0, p1)):
        s = sub(S, p[0] - r * 2.2, p[0] + r * 2.2, p[1] - r * 2.2, p[1] + r * 2.2,
                max(0.0, p[2] - r * 2.0), p[2] + r * 2.0)
        if s is not None:
            d = np.sqrt((s.X - p[0]) ** 2 + (s.Y - p[1]) ** 2 + (s.Z - p[2]) ** 2)
            put(S, s, (d <= r * 1.48) & (s.Z >= 0.0), bm("bone_light") if k == 0 else bm("bone_dark"), 0.0, noise=0.03)


def _rib_arc(S, cx, cy, cz, R, r_tube, yaw=0.0, tilt=0.0, arc=(0.15, 2.75), seed=1):
    """Curved grimy rib bone arching in local YZ plane rotated by yaw."""
    e = R + r_tube + 0.03
    s = sub(S, cx - e, cx + e, cy - e, cy + e, max(0.0, cz - e), cz + e)
    if s is None:
        return
    X, Y, Z = np.broadcast_arrays(s.X - cx, s.Y - cy, s.Z - cz)
    cyw, syw = math.cos(yaw), math.sin(yaw)
    lx = X * cyw + Y * syw
    ly = -X * syw + Y * cyw
    ct, st = math.cos(tilt), math.sin(tilt)
    lx2 = lx * ct - Z * st
    lz2 = lx * st + Z * ct
    ang = np.arctan2(lz2, ly)
    d = np.hypot(np.hypot(ly, lz2) - R, lx2)
    mk = (d <= r_tube) & (ang >= arc[0]) & (ang <= arc[1]) & (s.Z >= 0.0)
    if not mk.any():
        return
    mm = np.where(s.Z < 0.05, bm("bone_grime"),
         np.where(s.Z > cz + R * 0.45, bm("bone_light"), bm("bone_mid")))
    put(S, s, mk, mm, 0.01, noise=0.03)


def _mire_puddle(S, cx, cy, rx, ry, z_top=0.044, seed=1, bubbles=True, slime_rim=True):
    """Stagnant dark greenish-black mire puddle with churned black mud bank & sickly yellow-olive surface scum."""
    rmx, rmy = rx + 0.14, ry + 0.14
    s = sub(S, cx - rmx, cx + rmx, cy - rmy, cy + rmy, 0.0, z_top + 0.07)
    if s is None:
        return
    dx, dy = s.X - cx, s.Y - cy
    ang = np.arctan2(dy, dx + 1e-6)
    lobe = 1.0 + 0.22 * np.sin(ang * 3.0 + seed) + 0.14 * np.cos(ang * 5.0 - seed * 1.7)
    r_norm = np.hypot(dx / (rx * lobe), dy / (ry * lobe))
    nz = hsh(np.floor(s.X / 0.034), np.floor(s.Y / 0.034), seed + 11)

    in_mud = (r_norm <= 1.12 + (nz - 0.5) * 0.16) & (r_norm >= 0.76)
    in_pool = r_norm <= 0.88 + (nz - 0.5) * 0.08

    rim_h = z_top * (0.72 + 0.78 * np.exp(-((r_norm - 0.96) / 0.16) ** 2)) * (0.78 + 0.44 * nz)
    mk_mud = in_mud & (s.Z <= rim_h)
    if mk_mud.any():
        mm_mud = np.where(slime_rim & (nz > 0.58) & (s.Z > rim_h - 2.2 * GV),
                 np.where(nz > 0.80, bm("rot_bile"), bm("rot_dark")),
                 np.where(nz < 0.34, bm("mud_deep"), np.where(nz > 0.76, bm("mud_wet"), bm("mud_dark"))))
        put(S, s, mk_mud, mm_mud, (nz - 0.5) * 0.14, noise=0.035)

    swirl = np.sin(dx * 15.0 + np.cos(dy * 13.0 + seed) * 1.5 + seed)
    mk_pool = in_pool & (s.Z <= z_top)
    if mk_pool.any():
        is_glint = (swirl > 0.86) & (nz > 0.60) & (s.Z >= z_top - 1.5 * GV)
        is_bile = (swirl > 0.36) & (r_norm > 0.32) & (nz > 0.46)
        is_swirl = (swirl > 0.0) & (r_norm > 0.42)
        mm_pool = np.where(is_glint, bm("mire_glint"),
                  np.where(is_bile, bm("mire_scum"),
                  np.where(is_swirl, bm("mire_swirl"),
                  np.where(r_norm < 0.46, bm("mire_deep"), bm("mire_mid")))))
        put(S, s, mk_pool, mm_pool, (nz - 0.5) * 0.08, noise=0.025)

    if bubbles:
        for bi in range(6):
            ba = seed * 1.7 + bi * 1.15
            br = 0.18 + 0.46 * ((bi * 37 + seed) % 10) / 10.0
            bx = cx + math.cos(ba) * rx * br * 0.76
            by = cy + math.sin(ba) * ry * br * 0.76
            rad_b = 0.026 + 0.020 * ((bi + seed) % 3) * 0.5
            sb = sub(S, bx - rad_b - GV, bx + rad_b + GV, by - rad_b - GV, by + rad_b + GV,
                     z_top - GV, z_top + rad_b + GV)
            if sb is None:
                continue
            d_b = np.sqrt((sb.X - bx) ** 2 + (sb.Y - by) ** 2 + ((sb.Z - (z_top - 0.005)) / 0.85) ** 2)
            if bi % 3 == 2:
                mk_b = (d_b <= rad_b) & (np.hypot(sb.X - bx, sb.Y - by) >= rad_b * 0.42) & (sb.Z <= z_top + rad_b * 0.55)
                put(S, sb, mk_b, bm("rot_bile"), 0.03, noise=0.02)
            else:
                mk_b = (d_b <= rad_b) & (sb.Z >= z_top - GV)
                hi_b = (sb.Z > z_top + rad_b * 0.48) & ((sb.X - bx) - (sb.Y - by) < 0.01)
                put(S, sb, mk_b, np.where(hi_b, bm("mire_glint"), bm("mire_scum")), 0.03, noise=0.02)


def _cursed_flame(S, cx, cy, z0, height=0.52, radius=0.145, seed=1):
    """Stark black-and-white Bog Witch cursed flame: luminous pale ghostly bone-white core (`glow=True`)
    ringed & crowned by curling matte void-black charcoal smoke tendrils (`glow=False`)."""
    s = sub(S, cx - radius * 1.65, cx + radius * 1.65, cy - radius * 1.65, cy + radius * 1.65,
            z0, z0 + height + 0.05)
    if s is None:
        return
    t = np.clip((s.Z - z0) / max(height, 0.05), 0.0, 1.0)
    dx, dy = s.X - cx, s.Y - cy
    ang = np.arctan2(dy, dx + 1e-6)
    rad = np.hypot(dx, dy)

    flick = 0.22 * radius * np.sin(ang * 3.0 + t * 8.5 + seed) * t + \
            0.12 * radius * np.cos(ang * 5.0 - t * 12.0 + seed * 2) * (t ** 0.7)
    r_core = radius * 0.78 * np.where(t < 0.22, 0.80 + 0.9 * t, (1.0 - (t - 0.22) / 0.78) ** 0.72) + flick * 0.68
    mk_core = (rad <= np.maximum(r_core, 0.0)) & (t <= 0.88)

    helix = np.sin(ang * 3.0 - t * 9.8 + seed * 1.3)
    wisp_outer = radius * 1.34 * np.where(t < 0.24, 0.86 + 0.6 * t, (1.0 - (t - 0.24) / 0.76) ** 0.58) + flick
    wisp_inner = np.maximum(r_core * 0.95, radius * 0.26 * (1.0 - t))
    nz = hsh(np.floor(s.X / 0.024), np.floor(s.Y / 0.024), np.floor(s.Z / 0.028), seed + 17)
    is_ribbon = (rad > wisp_inner) & (rad <= wisp_outer) & (helix > (0.06 - 0.36 * t)) & (nz > 0.22)
    is_crown = (t > 0.70) & (rad <= radius * 0.52 * (1.0 - (t - 0.70) / 0.30) + 0.018 * np.sin(ang * 2 + t * 14))
    mk_black = (is_ribbon | is_crown) & (~mk_core)

    if mk_black.any():
        m_blk = np.where((rad > wisp_outer - 1.8 * GV) | (nz > 0.68), bm("char_ash"), bm("void_wisp"))
        put(S, s, mk_black, m_blk, (nz - 0.5) * 0.08, glow=False, noise=0.03)
    if mk_core.any():
        m_wht = np.where((t < 0.58) & (rad < r_core * 0.68), bm("wisp_white"), bm("wisp_pale"))
        put(S, s, mk_core, m_wht, 0.0, glow=True, noise=0.03)


def _iron_lantern_cage(S, cx, cy, z_bot, rad=0.115, h=0.25, seed=1):
    """Hanging corroded rusted iron-cage lantern holding stark black-and-white Bog Witch fire."""
    # Bottom rusted iron pan & pointed top hood cap
    sb = sub(S, cx - rad - 0.04, cx + rad + 0.04, cy - rad - 0.04, cy + rad + 0.04,
             max(0.0, z_bot - 0.04), z_bot + h + 0.14)
    if sb is not None:
        dx, dy = sb.X - cx, sb.Y - cy
        r = np.hypot(dx, dy)
        nz = hsh(np.floor(sb.X / 0.022), np.floor(sb.Y / 0.022), np.floor(sb.Z / 0.022), seed)
        # Bottom pan + lower hoop
        pan = (r <= rad * 0.92) & (sb.Z >= z_bot) & (sb.Z <= z_bot + 0.036)
        rim_lo = (r <= rad * 1.06) & (r >= rad * 0.74) & (sb.Z >= z_bot + 0.02) & (sb.Z <= z_bot + 0.052)
        rim_hi = (r <= rad * 1.12) & (r >= rad * 0.78) & (sb.Z >= z_bot + h - 0.035) & (sb.Z <= z_bot + h)
        # Conical rusted cap
        t_cap = np.clip((sb.Z - (z_bot + h)) / 0.10, 0.0, 1.0)
        cap = (sb.Z >= z_bot + h) & (sb.Z <= z_bot + h + 0.10) & (r <= rad * 1.12 * (1.0 - 0.84 * t_cap))
        # Hanging iron finial spike underneath
        spike = (sb.Z < z_bot) & (sb.Z >= z_bot - 0.038) & (r <= 0.026 * (1.0 - (z_bot - sb.Z) / 0.04))
        mk = pan | rim_lo | rim_hi | cap | spike
        mm = np.where(nz > 0.68, bm("iron_crust"),
             np.where(nz > 0.42, bm("iron_rust"),
             np.where(nz < 0.24, bm("iron_deep"), bm("iron_dark"))))
        put(S, sb, mk, mm, (nz - 0.5) * 0.12, noise=0.03)

    # 4 corner corroded vertical iron bars (angled at 45 deg so front-facing flame shines cleanly through!)
    for k in range(4):
        a = k * (math.pi * 0.5) + math.radians(15)
        bx, by = cx + rad * 0.96 * math.cos(a), cy + rad * 0.96 * math.sin(a)
        _taper_rod(S, (bx, by, z_bot + 0.03), (bx, by, z_bot + h), 0.015, 0.015,
                   bm("iron_dark"), iron=True, seed=seed + 11 + k)

    # Blazing black-and-white cursed witch fire inside the iron cage!
    _cursed_flame(S, cx, cy, z_bot + 0.04, height=h * 1.05, radius=rad * 0.76, seed=seed + 29)


def _hanging_skeleton_cage(S, cx, cy, z_bot, rad=0.195, h=0.64, seed=1):
    """Corroded open-bar hanging iron gibbet cage containing a slumped decaying skeleton."""
    sc = sub(S, cx - rad - 0.05, cx + rad + 0.05, cy - rad - 0.05, cy + rad + 0.05,
             max(0.0, z_bot - 0.06), z_bot + h + 0.18)
    if sc is not None:
        dx, dy = sc.X - cx, sc.Y - cy
        r = np.hypot(dx, dy)
        nz = hsh(np.floor(sc.X / 0.024), np.floor(sc.Y / 0.024), np.floor(sc.Z / 0.024), seed)
        # Bottom rusted iron grate platform + bottom/mid/top iron hoops
        floor_ring = (r <= rad * 1.05) & (sc.Z >= z_bot) & (sc.Z <= z_bot + 0.036)
        grate_x = (r <= rad * 0.96) & (np.abs(dx) <= 0.018) & (sc.Z >= z_bot) & (sc.Z <= z_bot + 0.030)
        grate_y = (r <= rad * 0.96) & (np.abs(dy) <= 0.018) & (sc.Z >= z_bot) & (sc.Z <= z_bot + 0.030)
        hoop_lo = (r <= rad * 1.08) & (r >= rad * 0.84) & (sc.Z >= z_bot) & (sc.Z <= z_bot + 0.042)
        hoop_md = (r <= rad * 1.08) & (r >= rad * 0.86) & (sc.Z >= z_bot + h * 0.48) & (sc.Z <= z_bot + h * 0.48 + 0.032)
        hoop_hi = (r <= rad * 1.08) & (r >= rad * 0.84) & (sc.Z >= z_bot + h - 0.038) & (sc.Z <= z_bot + h)
        # Pointed iron crown ribs & finial cap
        t_cap = np.clip((sc.Z - (z_bot + h)) / 0.14, 0.0, 1.0)
        cap_shell = (sc.Z >= z_bot + h) & (sc.Z <= z_bot + h + 0.14) & \
                    (r <= rad * 1.05 * (1.0 - 0.84 * t_cap)) & (r >= rad * 0.72 * (1.0 - 0.84 * t_cap))
        cap_knob = (sc.Z >= z_bot + h + 0.12) & (sc.Z <= z_bot + h + 0.17) & (r <= 0.035)
        mk_iron = floor_ring | grate_x | grate_y | hoop_lo | hoop_md | hoop_hi | cap_shell | cap_knob
        mm = np.where(nz > 0.72, bm("iron_crust"),
             np.where(nz > 0.44, bm("iron_rust"),
             np.where(nz < 0.24, bm("iron_deep"), bm("iron_dark"))))
        put(S, sc, mk_iron, mm, (nz - 0.5) * 0.12, noise=0.03)

    # 6 vertical corroded iron bars spaced around the cage (skip angle directly blocking face at -45 deg!)
    bar_angles = [math.radians(a) for a in (0, 60, 120, 180, 235, 290)]
    for k, a in enumerate(bar_angles):
        bx, by = cx + rad * 0.96 * math.cos(a), cy + rad * 0.96 * math.sin(a)
        _taper_rod(S, (bx, by, z_bot + 0.02), (bx, by, z_bot + h + 0.01), 0.015, 0.015,
                   bm("iron_dark"), iron=True, seed=seed + 17 + k)
        # Curved cap rib up to top ring
        _taper_rod(S, (bx, by, z_bot + h), (cx, cy, z_bot + h + 0.14), 0.014, 0.012,
                   bm("iron_dark"), iron=True, seed=seed + 31 + k)

    # --- Slumped decaying skeleton inside the cage (facing toward camera (+X, -Y)!) ---
    # Skull slumped slightly forward/down staring straight out through the open cage bars toward camera!
    _bog_skull(S, cx + 0.018, cy - 0.022, z_bot + h * 0.78, scale=0.88, yaw=0.68, pitch=-0.20, seed=seed + 41)
    # Spine column running down behind chest
    _taper_rod(S, (cx - 0.02, cy + 0.03, z_bot + h * 0.68), (cx - 0.03, cy + 0.03, z_bot + h * 0.30),
               0.020, 0.018, bm("bone_dark"), seed=seed + 45)
    # Distinct curved bleached ribcage (4 stacked rib rings)
    for rk in range(4):
        zr = z_bot + h * (0.62 - rk * 0.072)
        rr = 0.068 - abs(rk - 1.2) * 0.008
        _rib_arc(S, cx, cy + 0.01, zr, rr, 0.011, yaw=0.35, tilt=0.06, arc=(-1.1, 1.9), seed=seed + 51 + rk)
        _rib_arc(S, cx, cy + 0.01, zr, rr, 0.011, yaw=0.35 + math.pi, tilt=-0.06, arc=(-1.1, 1.9), seed=seed + 61 + rk)
    # Pelvis block
    box(S, cx - 0.055, cx + 0.045, cy - 0.025, cy + 0.055, z_bot + h * 0.25, z_bot + h * 0.33, bm("bone_dark"), 0.0)
    # Two bony slumped arms dangling downward inside bars
    _bone_rod(S, (cx - 0.07, cy + 0.01, z_bot + h * 0.64), (cx - 0.09, cy - 0.04, z_bot + h * 0.36), r=0.013, seed=seed + 71)
    _bone_rod(S, (cx + 0.07, cy - 0.02, z_bot + h * 0.64), (cx + 0.08, cy - 0.07, z_bot + h * 0.35), r=0.013, seed=seed + 72)
    # Two bent skeletal legs resting on the bottom iron grate
    _bone_rod(S, (cx - 0.04, cy + 0.01, z_bot + h * 0.26), (cx - 0.06, cy - 0.07, z_bot + 0.04), r=0.015, seed=seed + 73)
    _bone_rod(S, (cx + 0.04, cy + 0.00, z_bot + h * 0.26), (cx + 0.05, cy - 0.06, z_bot + 0.04), r=0.015, seed=seed + 74)

    # Clinging sickly olive slime rag hanging off cage bottom edge
    _slime_blob(S, cx - rad * 0.65, cy - rad * 0.55, z_bot + 0.02, 0.055, 0.055, 0.065, seed=seed + 83)


# --------------------------------------------------------------------------------------------------------------
# 1. `bog_cave_entrance` — Grungy Timber-Braced Rotting Swamp Cave Mouth (2x2 footprint, facing -Y, lit=True)
# --------------------------------------------------------------------------------------------------------------
def _bog_cave_entrance_base():
    """Crumbling jagged dark charcoal-brown wet rock arch reinforced with rotting dark timber lintel
    beams & hanging rusted chains, encrusted with sickly olive-ochre slime & dead hanging moss,
    scattered skulls/ribcages in black mire at the mouth, and twin rusted iron-cage witch-fire lanterns."""
    S = Vox(-1.28, 1.28, -1.16, 0.98, 2.38)

    # --- 1. Black mire & stagnant olive-scum puddle pooling out of the cave mouth ---
    _mire_puddle(S, 0.0, -0.80, 0.92, 0.34, z_top=0.044, seed=101, bubbles=True, slime_rim=True)
    for mx, my, rx, ry, rz, sd in (
        (-0.92, -0.44, 0.36, 0.42, 0.28, 102),
        ( 0.92, -0.42, 0.36, 0.42, 0.30, 103),
        (-0.68,  0.54, 0.56, 0.42, 0.52, 104),
        ( 0.68,  0.54, 0.56, 0.42, 0.50, 105),
    ):
        _crumbling_rock(S, mx, my, rz * 0.6, rx, ry, rz, yaw=sd * 0.3, seed=sd, slime_cap=True)

    # --- 2. Crumbling, terraced dark charcoal-brown wet rock cliff arch body ---
    sm = sub(S, -1.14, 1.14, -0.62, 0.94, 0.0, 2.18)
    if sm is not None:
        X, Y, Z = sm.X, sm.Y, sm.Z
        nx_r = X / 1.08
        ny_r = (Y - 0.14) / 0.78
        nz_r = Z / 1.98
        ang = np.arctan2(Y - 0.14, X + 1e-5)
        # Stepped eroded limestone terraces & jagged crags
        step_z = np.floor(Z / 0.14)
        terrace = (hsh(step_z, np.floor(X / 0.16), 109) - 0.5) * 0.15
        crag_wob = 0.13 * np.sin(ang * 5.0 + Z * 2.4) + 0.08 * np.cos(ang * 9.0 - Z * 3.8)
        strata = 0.065 * np.sin(Z * 20.0 + X * 4.5)
        nz_j = (hsh(np.floor(X / 0.050), np.floor(Y / 0.050), np.floor(Z / 0.050), 111) - 0.5) * 0.18
        d_hill = (np.abs(nx_r) ** 2.8 + np.abs(ny_r) ** 2.8 + np.maximum(nz_r, 0.0) ** 2.2) ** 0.44
        in_rock = (d_hill + terrace + crag_wob + strata + nz_j <= 1.0) & (Z >= 0.0)
        in_rock &= (Y >= -0.58 - 0.07 * np.sin(Z * 10.0 + X * 5.0))

        nz2 = hsh(np.floor(X / 0.036), np.floor(Y / 0.036), np.floor(Z / 0.036), 117)
        top_slime = (Z > 1.48 + 0.24 * np.sin(X * 4.2 + Y * 3.0)) & (d_hill > 0.76) & (nz2 > 0.46)
        side_slime = (Z > 0.22) & (Z < 1.38) & (d_hill > 0.82) & (
            hsh(np.floor(X / 0.068), np.floor(Y / 0.068), np.floor(Z / 0.078), 123) > 0.72
        )
        grime_hi = (strata > 0.035) & (nz2 > 0.58) & (Z > 0.30) & ((X - Y) < 0.38)
        crev = (strata < -0.036) | (Z < 0.16) | (nz2 < 0.16)
        mm = np.where(top_slime | side_slime,
             np.where(nz2 > 0.74, bm("rot_bile"), np.where(nz2 > 0.48, bm("rot_mid"), bm("rot_dark"))),
             np.where(crev, bm("rock_soot"),
             np.where(grime_hi, bm("rock_grime"),
             np.where(nz2 > 0.66, bm("rock_light"), np.where(nz2 < 0.36, bm("rock_deep"), bm("rock_mid"))))))
        tone = (nz2 - 0.5) * 0.14 - 0.12 * np.clip(1.0 - Z / 0.30, 0.0, 1.0)
        put(S, sm, in_rock, mm, tone, noise=0.035)

    # Extra jagged crumbling crag buttresses & overhanging stone teeth
    for cx, cy, cz, rx, ry, rz, yaw, sd in (
        (-0.88, -0.34, 0.56, 0.34, 0.30, 0.60,  0.25, 131),
        ( 0.88, -0.32, 0.60, 0.34, 0.32, 0.64, -0.28, 132),
        (-0.56, -0.40, 1.54, 0.38, 0.28, 0.36,  0.18, 133),
        ( 0.56, -0.38, 1.56, 0.38, 0.28, 0.38, -0.22, 134),
        ( 0.00, -0.34, 1.84, 0.54, 0.34, 0.30,  0.04, 135),
        (-0.30,  0.12, 1.98, 0.46, 0.38, 0.28,  0.38, 136),
        ( 0.36,  0.16, 1.94, 0.44, 0.36, 0.28, -0.32, 137),
        ( 0.98,  0.20, 0.84, 0.30, 0.42, 0.62,  0.12, 138),
    ):
        _crumbling_rock(S, cx, cy, cz, rx, ry, rz, yaw=yaw, seed=sd, slime_cap=(cz > 0.92 or abs(cx) > 0.80))

    # --- 3. Carve deep jagged cave mouth & crumbling wet stone/mud steps ---
    r_arch = 0.50
    z_spr = 0.88
    sc = sub(S, -0.62, 0.62, -0.74, 0.62, 0.02, 1.58)
    if sc is not None:
        ang_a = np.arctan2(sc.Z - z_spr, sc.X + 1e-5)
        jag = 0.060 * np.sin(ang_a * 7.0 + sc.Y * 4.0) + 0.032 * np.cos(ang_a * 11.0)
        taper = 1.0 - 0.14 * np.clip((sc.Y + 0.50) / 1.10, 0.0, 1.0)
        r_eff = (r_arch + jag) * taper
        op_low = (sc.Z < z_spr) & (np.abs(sc.X) <= r_eff)
        op_hi = (sc.Z >= z_spr) & (np.hypot(sc.X, (sc.Z - z_spr) * 0.94) <= r_eff)
        erase(S, sc, op_low | op_hi)

    # Pitch-black cavernous interior backing & wet floor
    box(S, -0.52, 0.52, 0.46, 0.64, 0.0, 1.46, bm("void"), tone=-0.10, noise=0.01)
    box(S, -0.52, 0.52, -0.52, 0.52, 0.0, 0.025, bm("void"), tone=-0.05, noise=0.01)

    # Sickly green witch-light welling out of the cave mouth: a soft glowing mist on the back wall and
    # a thin pool on the cave floor (glow voxels -> additive green glow sprite; faint green albedo by day).
    sg = sub(S, -0.52, 0.52, 0.28, 0.52, 0.02, 1.46)
    if sg is not None:
        ex = (sg.X / 0.52) ** 2 + ((sg.Z - 0.70) / 0.95) ** 2
        ng = hsh(np.floor(sg.X / 0.030), np.floor(sg.Z / 0.030), 181)
        core = (ex < 0.80 - 0.25 * ng) & (sg.Y > 0.36)
        halo = (ex < 1.6 - 0.30 * ng) & (sg.Y > 0.32) & ~core
        put(S, sg, core, bm("ghost_green"), -0.05, glow=True, noise=0.03)
        put(S, sg, halo, bm("ghost_green_dim"), 0.0, glow=True, noise=0.03)

    # 5 crumbling wet charcoal-stone & black-mud steps descending into pitch darkness
    step_specs = [
        (-0.92, -0.68, 0.135, 0.52, "mud_mid",   "rock_mid"),
        (-0.68, -0.44, 0.110, 0.48, "rock_dark", "mud_dark"),
        (-0.44, -0.18, 0.085, 0.45, "rock_deep", "rock_soot"),
        (-0.18,  0.10, 0.060, 0.43, "rock_soot", "mire_deep"),
        ( 0.10,  0.42, 0.036, 0.42, "mire_deep", "void"),
    ]
    for k, (y0, y1, zk, hw, m_a, m_b) in enumerate(step_specs):
        st = sub(S, -hw, hw, y0, y1 + 0.02, 0.0, zk + GV)
        if st is not None:
            nz = hsh(np.floor(st.X / 0.055), np.floor(st.Y / 0.055), 151 + k)
            edge_wob = (hsh(np.floor(st.Y / 0.048), 161 + k) - 0.5) * 0.065
            in_st = (np.abs(st.X) <= hw + edge_wob) & (st.Z <= zk - (0.018 if k == 0 else 0.0) * (nz < 0.28))
            lip = (st.Y < y0 + 0.035) & (st.Z > zk - 0.024)
            puddle = (np.abs(st.X - (0.12 if k % 2 == 0 else -0.10)) < 0.15) & (st.Z > zk - 1.5 * GV)
            mm = np.where(puddle & (k <= 2), bm("mire_scum") if k == 0 else bm("mire_mid"),
                 np.where(lip & (k <= 2), bm("rock_grime") if k == 1 else bm("mud_wet"),
                 np.where(nz > 0.55, bm(m_a), bm(m_b))))
            put(S, st, in_st, mm, -0.04 * k + (nz - 0.5) * 0.10, noise=0.03)

    # Green light pooling on the inner step treads (only voxels that exist: the top skin of the steps)
    for (y0, y1, zk) in ((-0.18, 0.10, 0.060), (0.10, 0.42, 0.036)):
        st = sub(S, -0.34, 0.34, y0, y1, max(zk - 0.03, 0.0), zk + GV)
        if st is not None:
            nz = hsh(np.floor(st.X / 0.04), np.floor(st.Y / 0.04), 191)
            rr = (st.X / 0.34) ** 2
            put(S, st, S.occ[st.sl] & (rr < 0.9 - 0.4 * nz), bm("ghost_green_dim"), 0.0, glow=True, noise=0.03)

    # --- 4. Heavy rotting dark timber lintel beams, crooked jamb posts & knee braces ---
    # Left & right vertical rotting jamb posts framing the jagged mouth (proud of the rock face!)
    _rot_timber_beam(S, (-0.56, -0.64, 0.02), (-0.54, -0.62, 1.48), 0.078, 0.078, seed=201, slime_top=False)
    _rot_timber_beam(S, ( 0.58, -0.62, 0.02), ( 0.55, -0.60, 1.44), 0.078, 0.078, seed=202, slime_top=False)
    # Massive sagging cantilevered lintel beam spanning proudly above the mouth
    _rot_timber_beam(S, (-1.02, -0.66, 1.48), (0.00, -0.66, 1.43), 0.084, 0.088, seed=203, slime_top=True, slime_thresh=0.72)
    _rot_timber_beam(S, ( 0.00, -0.66, 1.43), (1.02, -0.64, 1.45), 0.084, 0.088, seed=204, slime_top=True, slime_thresh=0.72)
    # Forward-jutting timber lantern brackets so both iron-cage lanterns hang 100% clear of the rock jambs!
    _rot_timber_beam(S, (-0.82, -0.58, 1.44), (-0.86, -0.88, 1.42), 0.052, 0.054, seed=211, slime_top=True, slime_thresh=0.75)
    _rot_timber_beam(S, ( 0.82, -0.56, 1.42), ( 0.86, -0.86, 1.40), 0.052, 0.054, seed=212, slime_top=True, slime_thresh=0.75)
    # Diagonal timber knee braces under the lintel
    _rot_timber_beam(S, (-0.55, -0.64, 1.02), (-0.28, -0.65, 1.42), 0.052, 0.052, seed=205, slime_top=False)
    _rot_timber_beam(S, ( 0.56, -0.62, 1.00), ( 0.28, -0.64, 1.41), 0.052, 0.052, seed=206, slime_top=False)
    # Broken protruding shoring timbers sticking out of the crumbling crown
    _rot_timber_beam(S, (-0.42, 0.16, 1.90), (-0.64, -0.26, 2.26), 0.050, 0.048, seed=209, slime_top=True)
    _rot_timber_beam(S, ( 0.36, 0.12, 1.92), ( 0.58, -0.22, 2.20), 0.046, 0.046, seed=210, slime_top=True)
    # Rusted iron bracket collars bolted onto the jamb-to-lintel joints
    for bx, by, bz in ((-0.55, -0.64, 1.44), (0.56, -0.62, 1.42)):
        box(S, bx - 0.10, bx + 0.10, by - 0.095, by + 0.095, bz - 0.09, bz + 0.09, bm("iron_rust"), -0.02, noise=0.04)

    # --- 5. Sickly olive-ochre rotting slime & dead hanging moss curtains ---
    _slime_curtain(S, -0.68,  0.66, -0.68, -1, 1.56, 1.12, seed=241, thick=0.064, density=0.66)
    _slime_curtain(S, -0.96, -0.58, -0.52, -1, 1.32, 0.78, seed=247, thick=0.055, density=0.62)
    _slime_curtain(S,  0.58,  0.96, -0.50, -1, 1.34, 0.80, seed=253, thick=0.055, density=0.62)
    for mx, my, mz, rx, ry, rz, sd in (
        (-0.44, -0.32, 1.92, 0.30, 0.22, 0.12, 261),
        ( 0.28, -0.26, 1.96, 0.30, 0.24, 0.12, 262),
        ( 0.74, -0.18, 1.52, 0.22, 0.22, 0.11, 263),
        (-0.84, -0.18, 1.24, 0.20, 0.20, 0.12, 264),
        (-0.68, -0.82, 0.10, 0.16, 0.14, 0.07, 266),
        ( 0.68, -0.80, 0.10, 0.16, 0.14, 0.07, 267),
    ):
        _slime_blob(S, mx, my, mz, rx, ry, rz, seed=sd)

    # --- 6. Hanging rusted iron chains & twin unobstructed rusted iron-cage witch-fire lanterns ---
    _iron_chain(S, (-0.54, -0.72, 1.38), (0.54, -0.70, 1.36), sag=0.17, link_r=0.024, seed=221)
    _iron_chain(S, (-0.84, -0.84, 1.40), (-0.84, -0.84, 1.06), sag=0.0, link_r=0.022, seed=225)
    _iron_lantern_cage(S, -0.84, -0.84, z_bot=0.70, rad=0.125, h=0.26, seed=231)

    _iron_chain(S, ( 0.84, -0.82, 1.38), ( 0.84, -0.82, 1.04), sag=0.0, link_r=0.022, seed=227)
    _iron_lantern_cage(S,  0.84, -0.82, z_bot=0.68, rad=0.125, h=0.26, seed=235)

    # --- 7. Scattered grimy skulls, ribcage & bones in black mire at the mouth ---
    _bog_skull(S, -0.56, -0.84, 0.095, scale=1.08, yaw=0.42, pitch=-0.18, seed=271, sunken_z=0.02)
    _bog_skull(S,  0.54, -0.86, 0.090, scale=1.04, yaw=-0.50, pitch=-0.22, seed=272, sunken_z=0.02)
    _bog_skull(S, -0.72, -0.66, 0.16,  scale=0.92, yaw=0.25, pitch=0.10, seed=273, sunken_z=0.05)
    _bog_skull(S,  0.74, -0.64, 0.14,  scale=0.90, yaw=-0.32, pitch=-0.12, seed=274, sunken_z=0.04)
    _bone_rod(S, (-0.42, -0.96, 0.045), (-0.66, -0.90, 0.055), r=0.016, seed=275)
    for rk in range(3):
        _rib_arc(S, 0.42 + rk * 0.04, -0.94 + rk * 0.02, 0.025, 0.092, 0.012,
                 yaw=-0.42, tilt=0.24, arc=(0.2, 2.35), seed=277 + rk)
    return S


ENTRANCE_SCALE = 2          # owner 2026-12-01: the overworld cave mouth is twice the size (footprint 4x4 cells)


def bog_cave_entrance():
    """The cave mouth at ENTRANCE_SCALE x its design size: the design is built on a voxel lattice 1/k as fine
    and then read at the kit voxel (GV), so every feature is k times larger with the A 2.0 voxel density."""
    k = ENTRANCE_SCALE
    g0, g1 = ST.GV, GV
    ST.GV = BD_GV = g0 / k
    globals()["GV"] = BD_GV
    try:
        S = _bog_cave_entrance_base()
    finally:
        ST.GV = g0
        globals()["GV"] = g1
    S.org = S.org * k
    return S


# --------------------------------------------------------------------------------------------------------------
# 2. `bog_gibbet_post` — Leaning Rotting Gallows Post & Hanging Skeleton Iron Cage (1x1 tall)
# --------------------------------------------------------------------------------------------------------------
def bog_gibbet_post():
    """Leaning rotting dark timber gallows / gibbet post braced in black mud & skulls, with a
    rusted iron chain suspending a corroded open-bar iron cage containing a slumped decaying skeleton."""
    # Main post at screen-left (-X, -Y) cantilevers crossbeam cleanly toward screen-right (+X, +Y)
    # so the hanging iron skeleton cage has 100% unobstructed isometric silhouette!
    S = Vox(-0.58, 0.58, -0.58, 0.58, 2.38)
    _mire_puddle(S, 0.00, 0.00, 0.46, 0.42, z_top=0.042, seed=301, bubbles=True, slime_rim=True)
    _crumbling_rock(S, -0.26, -0.20, 0.10, 0.19, 0.17, 0.13, yaw=0.4, seed=305, slime_cap=True)
    _crumbling_rock(S, -0.10, -0.32, 0.08, 0.14, 0.13, 0.10, yaw=-0.6, seed=306, slime_cap=True)
    _crumbling_rock(S, -0.34, -0.02, 0.08, 0.13, 0.13, 0.10, yaw=0.2, seed=307, slime_cap=False)

    # Leaning main timber post on screen-left (-X, -Y), leaning slightly inward toward the weight of the cage
    p_base = (-0.26, -0.20, 0.0)
    p_top  = (-0.19, -0.15, 2.26)
    _rot_timber_beam(S, p_base, p_top, 0.072, 0.072, seed=311, slime_top=False)
    # Diagonal timber foot braces staked into mud around base
    _rot_timber_beam(S, (-0.44, -0.04, 0.01), (-0.24, -0.18, 0.58), 0.042, 0.042, seed=312, slime_top=True)
    _rot_timber_beam(S, (-0.06, -0.38, 0.01), (-0.23, -0.18, 0.56), 0.042, 0.042, seed=313, slime_top=True)
    _rot_timber_beam(S, (-0.12, -0.02, 0.01), (-0.24, -0.18, 0.48), 0.038, 0.038, seed=314, slime_top=True)

    # Heavy overhanging gibbet crossbeam extending cleanly toward screen-right (+X, +Y)!
    beam_l = (-0.34, -0.26, 2.14)
    beam_r = ( 0.34,  0.24, 2.04)
    _rot_timber_beam(S, beam_l, beam_r, 0.066, 0.072, seed=315, slime_top=True)
    # Diagonal timber knee-brace supporting the overhanging arm
    _rot_timber_beam(S, (-0.20, -0.16, 1.54), (0.10, 0.06, 2.06), 0.048, 0.048, seed=316, slime_top=False)
    # Rusted iron strap bands bolted around the main joint & post
    for zb in (0.62, 1.54, 2.10):
        t = zb / 2.26
        bx = p_base[0] + (p_top[0] - p_base[0]) * t
        by = p_base[1] + (p_top[1] - p_base[1]) * t
        box(S, bx - 0.088, bx + 0.088, by - 0.088, by + 0.088, zb - 0.035, zb + 0.035, bm("iron_rust"), -0.03, noise=0.04)

    # Rusted iron chain suspending the corroded iron skeleton cage from the far tip of the beam!
    cage_x, cage_y = 0.24, 0.16
    _iron_chain(S, (cage_x, cage_y, 2.04), (cage_x, cage_y, 1.56), sag=0.0, link_r=0.024, seed=321)
    _hanging_skeleton_cage(S, cage_x, cage_y, z_bot=0.76, rad=0.195, h=0.64, seed=325)

    # Secondary dangling rusted iron chain & empty shackle hanging closer to the post
    _iron_chain(S, (-0.02, -0.03, 2.06), (-0.04, -0.05, 1.48), sag=0.0, link_r=0.020, seed=331)

    # Sickly olive-ochre slime drips hanging off the timber arm & post base
    _slime_blob(S, -0.24, -0.18, 0.16, 0.14, 0.13, 0.08, seed=341)
    _slime_blob(S, -0.06, -0.04, 2.14, 0.12, 0.10, 0.06, seed=342)
    _slime_blob(S,  0.18,  0.12, 2.11, 0.10, 0.09, 0.06, seed=343)

    # Grimy skulls & bones half-buried in the black mud beneath the gibbet
    _bog_skull(S,  0.10, -0.24, 0.085, scale=1.02, yaw=0.35, pitch=-0.20, seed=351, sunken_z=0.02)
    _bog_skull(S, -0.06,  0.22, 0.080, scale=0.96, yaw=-0.55, pitch=-0.24, seed=352, sunken_z=0.02)
    _bog_skull(S,  0.28, -0.06, 0.072, scale=0.90, yaw=-0.18, pitch=-0.30, seed=353, sunken_z=0.02)
    _bone_rod(S, (0.04, -0.08, 0.042), (0.30, 0.08, 0.050), r=0.015, seed=355)
    _rib_arc(S, 0.18, 0.24, 0.025, 0.095, 0.012, yaw=-0.5, tilt=0.22, arc=(0.2, 2.2), seed=357)
    return S


# --------------------------------------------------------------------------------------------------------------
# 3. `bog_iron_brazier` — Corroded Rusted Iron-Cage Brazier with Black-and-White Cursed Fire (lit=True)
# --------------------------------------------------------------------------------------------------------------
def bog_iron_brazier():
    """Squat, corroded rusted iron-cage fire basket perched on grimy wet stones and skulls,
    holding stark black-and-white cursed witch fire (`S.glow=True` pale ghostly bone-white core
    ringed by matte void-black charcoal smoke tendrils)."""
    S = Vox(-0.48, 0.48, -0.48, 0.48, 1.42)

    # Churned black mud, mire skirt & low crumbling wet stone pedestal mound
    _mire_puddle(S, 0.0, 0.0, 0.39, 0.37, z_top=0.040, seed=401, bubbles=False, slime_rim=True)
    for k in range(6):
        a = k * (math.pi / 3.0) + 0.25
        _crumbling_rock(S, 0.23 * math.cos(a), 0.23 * math.sin(a), 0.09, 0.125, 0.115, 0.095,
                        yaw=a, seed=405 + k, slime_cap=(k % 2 == 0))
    _crumbling_rock(S, 0.0, 0.0, 0.11, 0.22, 0.21, 0.12, yaw=0.5, seed=415, slime_cap=False)

    # Scattered grimy skulls & bones piled around the muddy wet stone base
    _bog_skull(S,  0.22, -0.24, 0.085, scale=0.96, yaw=-0.35, pitch=-0.18, seed=421, sunken_z=0.02)
    _bog_skull(S, -0.24, -0.20, 0.088, scale=0.98, yaw= 0.55, pitch=-0.20, seed=422, sunken_z=0.02)
    _bog_skull(S,  0.30,  0.04, 0.076, scale=0.90, yaw=-0.80, pitch=-0.26, seed=423, sunken_z=0.02)
    _bone_rod(S, (-0.14, -0.32, 0.044), (0.14, -0.30, 0.052), r=0.015, seed=425)
    _rib_arc(S, -0.26, 0.12, 0.04, 0.09, 0.011, yaw=0.7, tilt=0.22, arc=(0.2, 2.3), seed=426)

    # 4 sturdy splayed corroded iron legs planted firmly into the stone pedestal
    for k in range(4):
        a = k * (math.pi * 0.5) + math.radians(45)
        _taper_rod(S, (0.24 * math.cos(a), 0.24 * math.sin(a), 0.12),
                   (0.17 * math.cos(a), 0.17 * math.sin(a), 0.36),
                   0.028, 0.024, bm("iron_dark"), iron=True, seed=431 + k)

    # Corroded rusted iron fire dish + lower & upper riveted iron hoops (z = 0.28..0.76)
    sb = sub(S, -0.28, 0.28, -0.28, 0.28, 0.26, 0.80)
    if sb is not None:
        r = np.hypot(sb.X, sb.Y)
        nz = hsh(np.floor(sb.X / 0.024), np.floor(sb.Y / 0.024), np.floor(sb.Z / 0.024), 441)
        # Heavy forged iron bottom ash pan
        pan = (r <= 0.195 + (nz - 0.5) * 0.015) & (sb.Z >= 0.28) & (sb.Z <= 0.36)
        # Flared corroded iron hoops binding the cage basket
        hoop_lo = (r <= 0.215) & (r >= 0.165) & (sb.Z >= 0.34) & (sb.Z <= 0.40)
        hoop_md = (r <= 0.235) & (r >= 0.190) & (sb.Z >= 0.53) & (sb.Z <= 0.575)
        hoop_hi = (r <= 0.255) & (r >= 0.205) & (sb.Z >= 0.70) & (sb.Z <= 0.755)
        mk_iron = pan | hoop_lo | hoop_md | hoop_hi
        mm = np.where(nz > 0.72, bm("iron_crust"),
             np.where(nz > 0.44, bm("iron_rust"),
             np.where(nz < 0.22, bm("iron_deep"), bm("iron_mid"))))
        put(S, sb, mk_iron, mm, (nz - 0.5) * 0.12, noise=0.03)

        # Blackened charcoal & glowing pale bone-white ember bed inside the basket
        embers = (r <= 0.175) & (sb.Z >= 0.36) & (sb.Z <= 0.47 + (nz - 0.5) * 0.04)
        is_wht = (r < 0.13) & (nz > 0.34)
        put(S, sb, embers, np.where(is_wht, bm("wisp_pale"), bm("void_wisp")), 0.0, glow=is_wht, noise=0.04)

    # 8 flared vertical rusted iron cage bars + jagged spike finials crowning the rim!
    for k in range(8):
        a = k * (math.pi * 0.25) + math.radians(14)
        ca, sa = math.cos(a), math.sin(a)
        _taper_rod(S, (0.185 * ca, 0.185 * sa, 0.33), (0.235 * ca, 0.235 * sa, 0.75),
                   0.017, 0.016, bm("iron_dark"), iron=True, seed=451 + k)
        # Jagged iron spike finial above upper hoop
        _taper_rod(S, (0.235 * ca, 0.235 * sa, 0.74), (0.248 * ca, 0.248 * sa, 0.85),
                   0.016, 0.006, bm("iron_rust"), iron=True, seed=461 + k)

    # Short sagging rusted chain draped along the front-right rim
    _iron_chain(S, (0.24, -0.02, 0.71), (0.04, -0.24, 0.71), sag=0.09, link_r=0.017, seed=471)

    # Stark black-and-white cursed witch fire blazing through the iron bars & curling upward!
    _cursed_flame(S, 0.0, 0.0, 0.44, height=0.90, radius=0.175, seed=481)
    return S


# --------------------------------------------------------------------------------------------------------------
# 4. `bog_plank_walkway` — Broken Slime-Stained Rotting Timber Duckboard Walkway (1x1 low, shadow=False)
# --------------------------------------------------------------------------------------------------------------
def bog_plank_walkway():
    """Broken, warped, slime-stained rotting timber duckboard planks half-sunk in black mud & murky
    sludge, spanning SW-to-NE (along Y axis) with short mossy rotted corner posts & a sagging rusted chain."""
    S = Vox(-0.56, 0.56, -0.56, 0.56, 0.64)

    # Murky stagnant mire & black mud pooling underneath and around the sunken boardwalk
    _mire_puddle(S, 0.0, 0.0, 0.48, 0.48, z_top=0.040, seed=501, bubbles=True, slime_rim=True)

    # Two heavy waterlogged longitudinal stringer beams running along Y (y in [-0.52, +0.52])
    _rot_timber_beam(S, (-0.27, -0.52, 0.055), (-0.27, 0.52, 0.055), 0.052, 0.046, seed=511, slime_top=True, splinter_ends=False)
    _rot_timber_beam(S, ( 0.27, -0.52, 0.055), ( 0.27, 0.52, 0.055), 0.052, 0.046, seed=512, slime_top=True, splinter_ends=False)

    # 7 warped, uneven, slime-stained rotting duckboard cross-planks spanning across X
    plank_specs = [
        # (y_center, x0, x1, z0, z1, half_w_y, seed)
        (-0.44, -0.39,  0.38, 0.115, 0.112, 0.055, 521),
        (-0.29, -0.38,  0.40, 0.118, 0.105, 0.054, 522),
        # Broken/snapped plank revealing dark mire channel in the gap!
        (-0.14, -0.39, -0.05, 0.116, 0.088, 0.052, 523),
        (-0.14,  0.14,  0.39, 0.102, 0.116, 0.050, 524),
        # Intact slightly warped central planks
        ( 0.02, -0.40,  0.39, 0.112, 0.126, 0.058, 525),
        ( 0.17, -0.38,  0.38, 0.122, 0.110, 0.054, 526),
        # Tilted sinking plank near far end
        ( 0.32, -0.39,  0.37, 0.115, 0.095, 0.052, 527),
        ( 0.45, -0.38,  0.39, 0.112, 0.114, 0.050, 528),
    ]
    for yc, x0, x1, z0, z1, hwy, sd in plank_specs:
        _rot_timber_beam(S, (x0, yc, z0), (x1, yc, z1), hwy, 0.026, seed=sd, slime_top=True, splinter_ends=True, slime_thresh=0.76)
        # Rusted iron nail heads anchoring each plank to the stringers
        for nx in (-0.27, 0.27):
            if x0 + 0.04 < nx < x1 - 0.04:
                zt = z0 + (z1 - z0) * ((nx - x0) / max(x1 - x0, 0.05))
                box(S, nx - 0.015, nx + 0.015, yc - 0.015, yc + 0.015, zt + 0.018, zt + 0.034, bm("iron_rust"), 0.0)

    # Short crooked rotting mooring/railing posts on left edge (-X) + one broken stub on right edge (+X)
    _rot_timber_beam(S, (-0.39, -0.36, 0.0), (-0.42, -0.37, 0.54), 0.054, 0.054, seed=541, slime_top=True, slime_thresh=0.68)
    _rot_timber_beam(S, (-0.39,  0.36, 0.0), (-0.36,  0.38, 0.50), 0.054, 0.054, seed=542, slime_top=True, slime_thresh=0.68)
    # Shorter broken rotten stub post on the opposite side (so it never blocks walking readability!)
    _rot_timber_beam(S, ( 0.39, -0.22, 0.0), ( 0.42, -0.24, 0.26), 0.050, 0.050, seed=543, slime_top=True, slime_thresh=0.68)
    _rot_timber_beam(S, ( 0.39,  0.34, 0.0), ( 0.40,  0.35, 0.20), 0.048, 0.048, seed=544, slime_top=True, slime_thresh=0.68)

    # Sagging rusted iron chain linking the two left-side posts!
    _iron_chain(S, (-0.41, -0.35, 0.44), (-0.37, 0.36, 0.41), sag=0.14, link_r=0.021, seed=551)

    # Sickly olive-ochre slime & rot moss clinging to post caps and dripping off plank edges
    _slime_blob(S, -0.41, -0.37, 0.53, 0.075, 0.075, 0.045, seed=561)
    _slime_blob(S, -0.36,  0.38, 0.49, 0.070, 0.070, 0.045, seed=562)
    _slime_blob(S,  0.36,  0.02, 0.13, 0.10,  0.14,  0.045, seed=563)
    _slime_blob(S, -0.32,  0.18, 0.13, 0.09,  0.12,  0.042, seed=564)
    _slime_curtain(S, -0.38, 0.36, -0.49, -1, 0.12, 0.01, seed=569, thick=0.042, density=0.68)
    return S


# --------------------------------------------------------------------------------------------------------------
# 5. `bog_broken_cart` — Collapsed Rotting Timber Cart & Splintered Spoked Wheel (~1.15x1.15)
# --------------------------------------------------------------------------------------------------------------
def bog_broken_cart():
    """Collapsed rotting dark timber mine/swamp cart with splintered spoked wheels tilted
    half-submerged in black mire, sickly olive scum, and scattered skulls/bones."""
    S = Vox(-0.62, 0.62, -0.62, 0.62, 1.10)

    # Churned black mire & sickly olive scum pool underneath the wreckage
    _mire_puddle(S, 0.0, 0.0, 0.52, 0.48, z_top=0.044, seed=601, bubbles=True, slime_rim=True)

    # Helper to map cart-local coords (u along length, v across width, w up) into world space
    # Cart yawed slightly (~28 deg) and pitched/rolled askew as if one wheel collapsed into the mud!
    cyw, syw = math.cos(math.radians(-26)), math.sin(math.radians(-26))
    roll = math.radians(17)   # tilts down toward +v (sinking side)
    pitch = math.radians(-11) # nose dipped slightly into mud
    cr, sr = math.cos(roll), math.sin(roll)
    cp, sp = math.cos(pitch), math.sin(pitch)
    base_o = np.array([-0.02, 0.02, 0.24])

    def cw(u, v, w):
        # Roll around u, pitch around v, then yaw around z
        v1 = v * cr - w * sr
        w1 = v * sr + w * cr
        u2 = u * cp + w1 * sp
        w2 = -u * sp + w1 * cp
        wx = u2 * cyw - v1 * syw + base_o[0]
        wy = u2 * syw + v1 * cyw + base_o[1]
        wz = w2 + base_o[2]
        return (wx, wy, wz)

    # --- 1. Broken rotting timber cart chassis & bed planks ---
    for k in range(5):
        vv = -0.22 + k * 0.11
        u_end = 0.38 if k != 3 else 0.24  # one floorboard snapped short!
        _rot_timber_beam(S, cw(-0.40, vv, 0.0), cw(u_end, vv, 0.0), 0.048, 0.022, seed=611 + k, slime_top=True)
    # Cross-beams & axle underneath
    _rot_timber_beam(S, cw(-0.32, -0.28, -0.05), cw(-0.32, 0.28, -0.05), 0.036, 0.034, seed=618, slime_top=False)
    _rot_timber_beam(S, cw( 0.26, -0.28, -0.05), cw( 0.26, 0.28, -0.05), 0.036, 0.034, seed=619, slime_top=False)
    _taper_rod(S, cw(-0.02, -0.36, -0.06), cw(-0.02, 0.36, -0.06), 0.032, 0.032, bm("iron_dark"), iron=True, seed=620)

    # --- 2. Corner upright posts & slanted rotting wooden side-rails (front-right side smashed open!) ---
    posts = [
        (-0.38, -0.26, 0.44, 621),
        (-0.38,  0.26, 0.40, 622),
        ( 0.00, -0.27, 0.42, 623),
        ( 0.00,  0.27, 0.36, 624),
        ( 0.36, -0.26, 0.28, 625),  # snapped shorter corner post!
        ( 0.36,  0.26, 0.38, 626),
    ]
    for pu, pv, ph, sd in posts:
        _rot_timber_beam(S, cw(pu, pv, -0.02), cw(pu, pv, ph), 0.036, 0.036, seed=sd, slime_top=True)

    # Back headboard slats (u = -0.38)
    for zs in (0.12, 0.26, 0.38):
        _rot_timber_beam(S, cw(-0.38, -0.27, zs), cw(-0.38, 0.27, zs), 0.022, 0.044, seed=631 + int(zs * 30), slime_top=(zs > 0.30))
    # Far side-rail slats (v = +0.26, mostly intact)
    for zs in (0.11, 0.24, 0.35):
        _rot_timber_beam(S, cw(-0.38, 0.27, zs), cw(0.36, 0.27, zs), 0.022, 0.042, seed=641 + int(zs * 30), slime_top=(zs > 0.30))
    # Near camera-facing side-rail slats (v = -0.26, cracked & splintered in half so cargo & wheel show!)
    _rot_timber_beam(S, cw(-0.38, -0.27, 0.12), cw(0.34, -0.27, 0.12), 0.022, 0.042, seed=651, slime_top=False)
    _rot_timber_beam(S, cw(-0.38, -0.27, 0.26), cw(0.08, -0.27, 0.24), 0.022, 0.042, seed=652, slime_top=True)
    _rot_timber_beam(S, cw(-0.38, -0.27, 0.38), cw(-0.04, -0.27, 0.34), 0.022, 0.040, seed=653, slime_top=True)

    # Two splintered wooden pull-shafts jutting forward down into the black mud!
    _rot_timber_beam(S, cw(0.34, -0.22, 0.02), cw(0.72, -0.26, -0.14), 0.032, 0.030, seed=656, slime_top=True)
    _rot_timber_beam(S, cw(0.34,  0.22, 0.02), cw(0.64,  0.24, -0.10), 0.032, 0.030, seed=657, slime_top=True)

    # Rusted iron corner reinforcement straps
    for cu, cv in ((-0.38, -0.27), (-0.38, 0.27), (0.36, 0.27)):
        p_a, p_b = cw(cu, cv, 0.08), cw(cu, cv, 0.36)
        _taper_rod(S, p_a, p_b, 0.024, 0.024, bm("iron_rust"), iron=True, seed=659)

    # --- 3. Prominent splintered spoked wooden wheels (one big camera-facing wheel + one sunken back wheel) ---
    def _spoked_wheel(center, normal, r_wheel=0.29, broken_spokes=(2, 5), seed=660):
        c = np.array(center, float)
        n = np.array(normal, float)
        n /= max(float(np.linalg.norm(n)), 1e-6)
        up = np.array([0.0, 0.0, 1.0]) if abs(n[2]) < 0.92 else np.array([1.0, 0.0, 0.0])
        a1 = np.cross(n, up)
        a1 /= max(float(np.linalg.norm(a1)), 1e-6)
        a2 = np.cross(n, a1)
        e = r_wheel + 0.06
        sw = sub(S, c[0] - e, c[0] + e, c[1] - e, c[1] + e, max(0.0, c[2] - e), c[2] + e)
        if sw is not None:
            X, Y, Z = np.broadcast_arrays(sw.X - c[0], sw.Y - c[1], sw.Z - c[2])
            dn = X * n[0] + Y * n[1] + Z * n[2]
            d1 = X * a1[0] + Y * a1[1] + Z * a1[2]
            d2 = X * a2[0] + Y * a2[1] + Z * a2[2]
            rad = np.hypot(d1, d2)
            ang = np.arctan2(d2, d1)
            nz = hsh(np.floor(sw.X / 0.026), np.floor(sw.Y / 0.026), np.floor(sw.Z / 0.026), seed)
            # Wooden felloe rim + outer rusted iron tire band + central iron-bound hub
            in_tire = (rad <= r_wheel + 0.016) & (rad >= r_wheel - 0.008) & (np.abs(dn) <= 0.032)
            in_rim = (rad < r_wheel - 0.006) & (rad >= r_wheel - 0.056) & (np.abs(dn) <= 0.030)
            # Small broken gap on the top-front rim if desired
            if len(broken_spokes) > 1:
                chip_gap = (ang > 0.65) & (ang < 0.95) & (rad > r_wheel - 0.045)
                in_rim &= ~chip_gap
            in_hub = (rad <= 0.062) & (np.abs(dn) <= 0.052)
            mk_tire = (in_tire | (in_hub & (rad > 0.044))) & (sw.Z >= 0.0)
            mk_wood = (in_rim | (in_hub & (rad <= 0.044))) & (sw.Z >= 0.0)
            if mk_tire.any():
                m_i = np.where(nz > 0.68, bm("iron_crust"), np.where(nz > 0.40, bm("iron_rust"), bm("iron_dark")))
                put(S, sw, mk_tire, m_i, (nz - 0.5) * 0.12, noise=0.03)
            if mk_wood.any():
                m_w = np.where((sw.Z < 0.08) | (nz < 0.22), bm("wood_dark"),
                      np.where(nz > 0.58, bm("wood_edge"), bm("wood_light")))
                put(S, sw, mk_wood, m_w, (nz - 0.5) * 0.14, noise=0.035)
        # 8 wooden spokes (skip or snap broken_spokes!)
        for sk in range(8):
            ang_s = sk * (math.pi * 0.25) + 0.18
            dir_s = math.cos(ang_s) * a1 + math.sin(ang_s) * a2
            frac = 0.48 if sk in broken_spokes else 0.92
            _taper_rod(S, c + dir_s * 0.04, c + dir_s * (r_wheel * frac),
                       0.019, 0.017, bm("wood_light"), bark=True, seed=seed + 10 + sk)

    # Big prominent wheel leaning on the camera-facing side (-v side)!
    w_front_c = cw(-0.02, -0.36, 0.03)
    w_front_n = np.array(cw(-0.02, -1.0, 0.10)) - np.array(cw(-0.02, 0.0, 0.0))
    _spoked_wheel(w_front_c, w_front_n, r_wheel=0.32, broken_spokes=(1, 5), seed=661)

    # Second cracked wheel half-submerged on the back (+v) side
    w_back_c = cw(-0.02, 0.34, -0.06)
    w_back_n = np.array(cw(-0.02, 1.0, -0.15)) - np.array(cw(-0.02, 0.0, 0.0))
    _spoked_wheel(w_back_c, w_back_n, r_wheel=0.28, broken_spokes=(0, 3, 6), seed=675)

    # --- 4. Spilled skulls, bones, rubble rocks & sickly olive slime inside/around the wreck ---
    _crumbling_rock(S, *cw(-0.16, 0.02, 0.14), 0.16, 0.14, 0.12, yaw=0.4, seed=681, slime_cap=True)
    _bog_skull(S, *cw( 0.10, -0.06, 0.12), scale=1.02, yaw= 0.35, pitch=-0.16, seed=683, sunken_z=0.02)
    _bog_skull(S, *cw(-0.06,  0.10, 0.16), scale=0.96, yaw=-0.45, pitch=-0.12, seed=684, sunken_z=0.02)
    _bog_skull(S,  0.34, -0.26, 0.082, scale=0.98, yaw=-0.25, pitch=-0.24, seed=685, sunken_z=0.02)
    _bone_rod(S, cw(0.16, -0.16, 0.08), (0.44, -0.14, 0.045), r=0.015, seed=686)
    _rib_arc(S, 0.32, -0.06, 0.03, 0.095, 0.012, yaw=-0.4, tilt=0.20, arc=(0.2, 2.3), seed=687)
    _slime_blob(S, *cw(-0.26, -0.24, 0.34), 0.11, 0.09, 0.07, seed=691)
    _slime_blob(S, *cw( 0.18,  0.24, 0.32), 0.10, 0.09, 0.06, seed=692)
    return S


# --------------------------------------------------------------------------------------------------------------
# 6. `bog_stalagmite_tall` — Heavily Eroded Jagged Stepped Dark Limestone Stalagmite with Slime Drips
# --------------------------------------------------------------------------------------------------------------
def bog_stalagmite_tall():
    """Heavily eroded, jagged stepped dark charcoal-brown wet cave stalagmite streaked with slimy
    dark olive-ochre rot/moss drips, crusty mineral grime, and bone fragments at its muddy base."""
    S = Vox(-0.50, 0.50, -0.50, 0.50, 2.24)

    # Dark mire & churned mud base with scattered rubble & bone fragments
    _mire_puddle(S, 0.02, -0.02, 0.40, 0.38, z_top=0.042, seed=701, bubbles=True, slime_rim=True)

    def _jagged_spire(cx, cy, z0, height, r_base, r_tip, seed, lean=(0.0, 0.0), slime_amt=0.60):
        rmax = r_base * 1.55 + max(abs(lean[0]), abs(lean[1])) + 0.06
        s = sub(S, cx - rmax, cx + rmax, cy - rmax, cy + rmax, max(0.0, z0), z0 + height + 0.04)
        if s is None:
            return
        t = np.clip((s.Z - z0) / max(height, 0.05), 0.0, 1.0)
        ox = cx + lean[0] * (t ** 1.2)
        oy = cy + lean[1] * (t ** 1.2)
        dx, dy = s.X - ox, s.Y - oy
        rad = np.hypot(dx, dy)
        ang = np.arctan2(dy, dx + 1e-6)

        # Heavily eroded stepped limestone shelves (quantized horizontal ledges + sharp eroded ribs!)
        tier = np.floor((s.Z - z0) / 0.13)
        step_shelf = 1.0 + (hsh(tier, np.floor(ang / 0.78), seed + 3) - 0.5) * 0.32 * (1.0 - 0.4 * t)
        flare = 1.0 + 0.42 * np.exp(-t * 6.8)
        crag_rib = 1.0 + 0.22 * np.cos(ang * 5.0 + seed * 1.4 + tier * 0.35) + 0.12 * np.sin(ang * 8.0 - seed)
        nz = hsh(np.floor(s.X / 0.032), np.floor(s.Y / 0.032), np.floor(s.Z / 0.044), seed + 7)
        prof = (r_tip + (r_base - r_tip) * ((1.0 - t) ** 0.78)) * flare * step_shelf * crag_rib + (nz - 0.5) * 0.020
        mk = (rad <= np.maximum(prof, 0.0)) & (s.Z >= z0) & (s.Z <= z0 + height)
        if not mk.any():
            return

        # Deep sooty fissures, crusty mineral ridges, and slimy olive-ochre rot drips oozing down ledges
        crest = np.cos(ang * 5.0 + seed * 1.4 + tier * 0.35)
        is_fissure = (crest < -0.38) | (nz < 0.18)
        is_crust = (crest > 0.56) & ((dx - dy) < 0.04) & (nz > 0.58)
        ledge_top = ((s.Z - z0) % 0.13) > 0.088
        m_col = hsh(np.floor(ang / 0.52), seed + 37)
        m_patch = hsh(np.floor(s.X / 0.038), np.floor(s.Y / 0.038), np.floor(s.Z / 0.055), seed + 41)
        on_slime = (t > 0.08) & (t < 0.82) & (m_col < slime_amt) & (
            (ledge_top & (m_patch > 0.36)) | ((m_patch > 0.58) & (crest > -0.15))
        )
        at_foot = t < 0.10
        mm = np.where(at_foot, np.where(nz > 0.5, bm("mud_dark"), bm("mire_mid")),
             np.where(on_slime, np.where(m_patch > 0.76, bm("rot_crust"),
                                np.where(m_patch > 0.56, bm("rot_bile"), bm("rot_dark"))),
             np.where(is_fissure, bm("rock_soot"),
             np.where(is_crust, bm("rock_grime"),
             np.where(nz > 0.66, bm("rock_light"),
             np.where(nz < 0.36, bm("rock_deep"), bm("rock_mid")))))))
        tone = (nz - 0.5) * 0.14 + 0.04 * t - 0.11 * np.clip(1.0 - t / 0.18, 0.0, 1.0)
        put(S, s, mk, mm, tone, noise=0.035)

    # Primary jagged stepped pinnacle (~2.16u) + 3 fused eroded side crags
    _jagged_spire(-0.02,  0.02, 0.0, 2.16, 0.25, 0.022, 711, lean=( 0.05, -0.03), slime_amt=0.66)
    _jagged_spire( 0.21, -0.11, 0.0, 1.14, 0.15, 0.018, 717, lean=( 0.06, -0.04), slime_amt=0.58)
    _jagged_spire(-0.20, -0.13, 0.0, 0.82, 0.14, 0.016, 723, lean=(-0.05, -0.03), slime_amt=0.55)
    _jagged_spire( 0.04,  0.22, 0.0, 0.64, 0.13, 0.016, 729, lean=( 0.02,  0.04), slime_amt=0.50)

    # Clinging sickly olive-ochre slime caps & dripping strands on the stepped rock shoulders
    _slime_blob(S,  0.12, -0.08, 0.44, 0.12, 0.11, 0.08, seed=731)
    _slime_blob(S, -0.12, -0.10, 0.32, 0.11, 0.10, 0.08, seed=732)
    _slime_blob(S, -0.04, -0.15, 1.06, 0.10, 0.09, 0.11, seed=733)
    _slime_curtain(S, -0.14, 0.16, -0.16, -1, 1.12, 0.58, seed=737, thick=0.052, density=0.68)

    # Grimy skull & rib fragments wedged in the black mud at the stalagmite's foot
    _bog_skull(S,  0.14, -0.28, 0.080, scale=0.94, yaw=-0.35, pitch=-0.22, seed=741, sunken_z=0.02)
    _bone_rod(S, (-0.28, -0.24, 0.042), (-0.04, -0.32, 0.050), r=0.014, seed=743)
    return S


# --------------------------------------------------------------------------------------------------------------
# 7. `bog_rot_fungi` — Dark Decaying Rust-Crimson / Bruised-Ochre Cave Toadstools (lit=True, subtle dim glow)
# --------------------------------------------------------------------------------------------------------------
def bog_rot_fungi():
    """Cluster of dark decaying rust-crimson / bruised-ochre cave toadstools sprouting out of rotting
    waterlogged wood, rib bones, and black slime (muted, grungy, sickly — NOT bright snow-white!)."""
    S = Vox(-0.46, 0.46, -0.46, 0.46, 0.78)

    # Black mire puddle, wet charcoal stone, rotting split timber log & skeletal ribs
    _mire_puddle(S, 0.0, 0.0, 0.38, 0.36, z_top=0.038, seed=801, bubbles=False, slime_rim=True)
    _crumbling_rock(S, -0.15,  0.12, 0.11, 0.19, 0.17, 0.13, yaw=0.45, seed=805, slime_cap=True)
    _rot_timber_beam(S, (-0.34, -0.16, 0.08), (0.30, 0.12, 0.10), 0.085, 0.075, seed=811, slime_top=True)
    _slime_blob(S,  0.04, -0.09, 0.10, 0.17, 0.14, 0.07, seed=815)
    _slime_blob(S, -0.16, -0.09, 0.09, 0.14, 0.12, 0.06, seed=816)

    # Half-buried rib bones & skull fragment caught under the rotting log
    for rk in range(3):
        _rib_arc(S, 0.12 + rk * 0.04, -0.18 + rk * 0.03, 0.025, 0.10, 0.012,
                 yaw=-0.55, tilt=0.22, arc=(0.2, 2.3), seed=817 + rk)
    _bog_skull(S, -0.22, -0.22, 0.075, scale=0.88, yaw=0.45, pitch=-0.26, seed=820, sunken_z=0.02)

    def _rot_toadstool(bx, by, bz, h, cap_r, cap_h, lean_x, lean_y, seed):
        # Gnarled, thick, mottled dark rotting stalk
        tx, ty, tz = bx + lean_x, by + lean_y, bz + h
        mx, my, mz = bx + lean_x * 0.44, by + lean_y * 0.44, bz + h * 0.52
        _poly_root(S, [(bx, by, bz), (mx, my, mz), (tx, ty, tz)],
                   [cap_r * 0.32, cap_r * 0.25, cap_r * 0.22],
                   bm("fungi_stem"), bm("fungi_stem_dk"), bm("fungi_gill"), seed=seed)
        # Wide, undulating, ragged decaying rust-crimson / bruised-ochre toadstool cap
        sc = sub(S, tx - cap_r - 0.04, tx + cap_r + 0.04, ty - cap_r - 0.04, ty + cap_r + 0.04,
                 tz - cap_h * 0.50, tz + cap_h + 0.04)
        if sc is None:
            return
        dx, dy, dz = sc.X - tx, sc.Y - ty, sc.Z - tz
        ang = np.arctan2(dy, dx + 1e-6)
        # Ragged, undulating organic rim (like decaying cave shelf/umbrella fungi in reference!)
        wob = 1.0 + 0.14 * np.sin(ang * 5.0 + seed) + 0.08 * np.cos(ang * 9.0 - seed * 1.4)
        rn = np.hypot(dx, dy) / (cap_r * wob)
        curl = 0.024 * np.sin(ang * 4.0 + seed) * (rn ** 1.6)
        z_top = cap_h * np.clip(1.0 - rn * rn, 0.0, 1.0) ** 0.58 + curl
        z_bot = -cap_h * 0.22 * np.clip(1.0 - rn * 1.05, 0.0, 1.0) + curl + 0.014 * np.sin(ang * 14.0) * (rn > 0.25)
        in_cap = (rn <= 1.0) & (dz >= z_bot) & (dz <= z_top)
        if not in_cap.any():
            return
        nz = hsh(np.floor(sc.X / 0.024), np.floor(sc.Y / 0.024), np.floor(sc.Z / 0.024), seed + 7)
        is_rim = (rn > 0.80) & (dz < z_top - 1.0 * GV)
        is_gill = (dz < z_bot + 1.8 * GV) & (~is_rim)
        is_spot = (rn < 0.78) & (dz > z_top - 1.8 * GV) & (nz > 0.80)
        is_bruise = (rn < 0.42) & (dz > z_top - 2.0 * GV) & (nz < 0.40)
        # Very sparse subtle dim spore-glow ONLY on select underside gills & decay speckles
        is_dim_glow = (is_gill & (nz > 0.62)) | (is_spot & (nz > 0.87))
        mm = np.where(is_gill, bm("fungi_gill"),
             np.where(is_spot, bm("fungi_spot"),
             np.where(is_bruise, bm("fungi_deep"),
             np.where(is_rim, bm("fungi_light"),
             np.where(nz < 0.38, bm("fungi_dark"), bm("fungi_mid"))))))
        tone = (nz - 0.5) * 0.14 - 0.06 * rn
        put(S, sc, in_cap, mm, tone, glow=is_dim_glow, noise=0.03)

    # 7 staggered dark rust-crimson / bruised-ochre cave toadstools
    fungi_specs = [
        (-0.04,  0.04, 0.14, 0.48, 0.185, 0.130,  0.03, -0.05, 821),
        ( 0.14, -0.04, 0.11, 0.34, 0.145, 0.105,  0.07, -0.05, 827),
        (-0.20, -0.03, 0.12, 0.28, 0.125, 0.090, -0.06, -0.04, 833),
        ( 0.02, -0.17, 0.07, 0.20, 0.100, 0.072,  0.02, -0.06, 839),
        ( 0.22,  0.12, 0.10, 0.25, 0.110, 0.080,  0.05,  0.03, 845),
        (-0.14, -0.17, 0.06, 0.14, 0.072, 0.054, -0.04, -0.03, 851),
        ( 0.12, -0.22, 0.05, 0.12, 0.062, 0.046,  0.04, -0.03, 857),
    ]
    for args in fungi_specs:
        _rot_toadstool(*args)
    return S


# --------------------------------------------------------------------------------------------------------------
# 8. `bog_skull_sludge` — Grimy Sunken Ribcage, Skulls, Femurs & Driftwood in Stagnant Mire (shadow=False)
# --------------------------------------------------------------------------------------------------------------
def bog_skull_sludge():
    """Grimy sunken ribcage, skulls, femurs, and rotting driftwood half-drowned in glistening
    stagnant dark mire & sickly yellow-olive slime scum (floor accent piece, shadow=False)."""
    S = Vox(-0.52, 0.52, -0.52, 0.52, 0.34)

    # Broad stagnant greenish-black mire pool with churned black mud lip & sickly olive scum
    _mire_puddle(S, -0.02, 0.02, 0.44, 0.40, z_top=0.045, seed=901, bubbles=True, slime_rim=False)
    _mire_puddle(S,  0.22, -0.15, 0.22, 0.18, z_top=0.040, seed=907, bubbles=True, slime_rim=False)

    # Swirling sickly yellow-olive surface scum ribbons & dim wet ripples
    sp = sub(S, -0.40, 0.40, -0.38, 0.38, 0.032, 0.056)
    if sp is not None:
        r = np.hypot(sp.X / 0.36, sp.Y / 0.32)
        rip = np.sin(r * 17.0 + sp.X * 7.0 - sp.Y * 5.0)
        nz = hsh(np.floor(sp.X / 0.03), np.floor(sp.Y / 0.03), 909)
        scum = (r < 0.86) & (rip > 0.58) & (nz > 0.42) & (sp.Z >= 0.036) & (sp.Z <= 0.048)
        glint = (r < 0.82) & (rip > 0.88) & (nz > 0.62) & (sp.Z >= 0.038) & (sp.Z <= 0.048)
        put(S, sp, scum, np.where(glint, bm("mire_glint"), bm("rot_bile")), 0.02, noise=0.02)

    # Compact outer slime clumps & wet charcoal pebbles tucked along the ragged rim
    for mx, my, rx, ry, rz, sd in (
        (-0.38,  0.18, 0.11, 0.09, 0.055, 911),
        ( 0.36,  0.22, 0.10, 0.09, 0.052, 912),
        (-0.34, -0.24, 0.10, 0.09, 0.050, 913),
        ( 0.16,  0.34, 0.11, 0.08, 0.052, 914),
    ):
        _slime_blob(S, mx, my, 0.035, rx, ry, rz, seed=sd)
    _crumbling_rock(S, -0.36, -0.04, 0.052, 0.095, 0.085, 0.062, yaw=0.4, seed=917, slime_cap=True)
    _crumbling_rock(S,  0.33,  0.24, 0.048, 0.085, 0.075, 0.055, yaw=-0.5, seed=918, slime_cap=False)

    # Half-drowned sunken skeletal ribcage (curved spine + 5 arched bleached ribs rising out of the scum!)
    _taper_rod(S, (-0.06, 0.14, 0.042), (0.24, -0.02, 0.046), 0.022, 0.018, bm("bone_dark"), seed=920)
    for rk in range(5):
        t = rk / 4.0
        rx_c = -0.02 + t * 0.22
        ry_c =  0.12 - t * 0.12
        rr = 0.115 - abs(t - 0.45) * 0.035
        _rib_arc(S, rx_c, ry_c, 0.024, rr, 0.012, yaw=-0.52, tilt=0.18, arc=(0.18, 2.38), seed=921 + rk)

    # 3 grimy half-sunk bog skulls & scattered femurs
    _bog_skull(S, -0.14,  0.04, 0.072, scale=1.04, yaw= 0.46, pitch=-0.26, seed=931, sunken_z=0.035)
    _bog_skull(S,  0.14, -0.22, 0.064, scale=0.96, yaw=-0.38, pitch=-0.32, seed=932, sunken_z=0.035)
    _bog_skull(S, -0.12, -0.24, 0.058, scale=0.88, yaw= 0.85, pitch=-0.35, seed=933, sunken_z=0.035)
    _bone_rod(S, (-0.28, -0.14, 0.040), (0.02, -0.28, 0.052), r=0.015, seed=935)
    _bone_rod(S, ( 0.08,  0.18, 0.044), (0.30,  0.12, 0.058), r=0.014, seed=936)

    # Jagged rotting waterlogged driftwood snag piercing out of the scummed mire
    _rot_timber_beam(S, (-0.36, 0.08, 0.03), (-0.08, 0.26, 0.22), 0.032, 0.028, seed=941, slime_top=True)
    _poly_root(S, [(-0.22, 0.17, 0.12), (-0.16, 0.30, 0.28)], [0.022, 0.010],
               bm("wood_dark"), bm("wood_deep"), bm("wood_mid"), seed=942, slime_top=True)
    return S


# --------------------------------------------------------------------------------------------------------------
# Sheet catalogue & Kit v3 dispatcher (ready for kit3_families.py integration)
# --------------------------------------------------------------------------------------------------------------
SHEETS = ("bog_dungeon",)

_PIECES_CACHE = {}


def pieces(sheet="bog_dungeon"):
    """Return [(pid, builder_fn, meta)] for `bog_dungeon` (8 grungy rotting swamp cave pieces)."""
    if sheet in _PIECES_CACHE:
        return _PIECES_CACHE[sheet]
    out = []
    if sheet == "bog_dungeon":
        out.append(("bog_cave_entrance", bog_cave_entrance, {
            "kind": "cell", "cells": [4, 4], "facing": "L", "lit": True,
        }))
        out.append(("bog_gibbet_post", bog_gibbet_post, {"kind": "cell"}))
        out.append(("bog_iron_brazier", bog_iron_brazier, {"kind": "cell", "lit": True}))
        out.append(("bog_plank_walkway", bog_plank_walkway, {"kind": "cell", "shadow": False}))
        out.append(("bog_broken_cart", bog_broken_cart, {"kind": "cell"}))
        out.append(("bog_stalagmite_tall", bog_stalagmite_tall, {"kind": "cell"}))
        out.append(("bog_rot_fungi", bog_rot_fungi, {"kind": "cell", "lit": True}))
        out.append(("bog_skull_sludge", bog_skull_sludge, {"kind": "cell", "shadow": False}))
    _PIECES_CACHE[sheet] = out
    return out


def has(sheet):
    return sheet in SHEETS


def builder(sheet, pid):
    if sheet not in SHEETS:
        return None
    return {p[0]: p[1] for p in pieces(sheet)}.get(pid)
