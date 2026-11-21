"""Kit v2 landmark stills (gate G5, tier 1): castle complex, throne room cut-away, temple, guild hall, market square,
city gate. One model, one SE direction, game size at 1.5x, samples 16. Built from the kit2_pieces voxel library.

  blender -b --python tools/blender/kit2_landmarks.py -- --still=castle|throne|temple|guild|market|gate
  blender -b --python tools/blender/kit2_landmarks.py -- --montage        (g5_landmarks.png)
Output: build/mockups/kit2/g5_<name>.png (+ _glow / _pool for the lit ones). Nothing goes to assets/.
"""
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import kit2_pieces as K  # noqa: E402
import kit2_assemble_mockup as AM  # noqa: E402  (night(), font helpers, resize)

OUT = "A:/IdleRealm/build/mockups/kit2"
REFDIR = "A:/IdleRealm/reference_art/cities/"
hsh = K.hsh

GLASS = ("#4a5a6e", "#384758", "#2a3644")
DGLASS = ("#2c3340", "#222833", "#1b2029")
IRON = ("#4a4545", "#2e2b2b", "#242224")
RED = ("#b8433c", "#962f2f", "#7a2a30")
BLUE = ("#5a7fb0", "#46699a", "#385580")
OCHRE = ("#dba847", "#bc8a30", "#966b28")
CREAM = ("#ece1c6", "#d4c8a8", "#aa9f84")
WOODD = ("#7a5a38", "#5e4428", "#4a3622")
ROPE = ("#c8b27a", "#a8935c", "#85744a")
WATER = ("#9cc4d4", "#7ab0cc", "#6393b0")
GOLD = ("#f0c860", "#d8a838", "#a88028")


def std(S):
    M = S.m
    return dict(glass=S.rgb("glass", GLASS), dark=S.rgb("dglass", DGLASS), iron=S.rgb("iron", IRON), red=S.rgb("red", RED),
                blue=S.rgb("blue", BLUE), ochre=S.rgb("ochre", OCHRE), cream=S.rgb("cream", CREAM),
                wood=S.rgb("woodd", WOODD), rope=S.rgb("rope", ROPE), water=S.rgb("water2", WATER), gold=S.rgb("gold", GOLD),
                fire=M("shared", "fire"),
                leaf=[M("shared", "foliage_1"), M("shared", "foliage_2"), M("shared", "foliage_3")],
                cob=[M("shared", "cobble_1"), M("shared", "cobble_2")],
                fl=[M("shared", "flower_red"), M("shared", "flower_gold"), M("shared", "flower_rose"), M("shared", "flower_lavender")])


# =====================================================================================================
# Helpers
# =====================================================================================================
def cobbles(S, x0, x1, y0, y1, mats, z=0.06, seed=1, z0=0.0):
    s = S.sub(x0, x1, y0, y1, z0, z)
    cx = np.floor(s.X / 0.2)
    cy = np.floor((s.Y + (cx % 2) * 0.1) / 0.2)
    hv = hsh(cx * 1.9, cy * 0.77 + seed)
    mm = np.where(hv > 0.5, mats[0], mats[1])
    gap = (((s.X / 0.2) % 1) < 0.14) | ((((s.Y + (cx % 2) * 0.1) / 0.2) % 1) < 0.14)
    S.put(s, np.ones(s.shape, bool), mm, 0.1, jit=(hv - 0.5) * 0.2 - gap * 0.1)


def flags_floor(S, x0, x1, y0, y1, z0, z1, a, b, seed=3, sz=0.5):
    s = S.sub(x0, x1, y0, y1, z0, z1)
    cx, cy = np.floor(s.X / sz), np.floor(s.Y / sz)
    hv = hsh(cx * 1.7, cy * 2.3 + seed)
    gap = (((s.X / sz) % 1) < 0.07) | (((s.Y / sz) % 1) < 0.07)
    mm = np.where(gap | (hv > 0.5), b, a)
    S.put(s, np.ones(s.shape, bool), mm, 0.06, jit=(hv - 0.5) * 0.12 - gap * 0.07)


def barrel(S, cx, cy, mat, iron, r=0.22, h=0.55, z0=0.0):
    v = S.v
    zz = lambda Z: r + 0.035 * np.sin(np.pi * np.clip((Z - z0) / h, 0, 1))
    s = K.cyl(S, cx, cy, r + 0.04, z0, z0 + h, mat, rfn=zz)
    hoop = (np.abs(s.Z - (z0 + h * 0.2)) < v * 0.8) | (np.abs(s.Z - (z0 + h * 0.8)) < v * 0.8)
    m = hoop & (np.hypot(s.X - cx, s.Y - cy) <= zz(s.Z)) & (np.hypot(s.X - cx, s.Y - cy) > zz(s.Z) - v * 1.3)
    S.put(s, m, iron, 0.05)


def crate(S, x, y, z0, w, h, mat, dark):
    K.box(S, x - w / 2, x + w / 2, y - w / 2, y + w / 2, z0, z0 + h, mat, 0.1)
    v = S.v
    K.box(S, x - w / 2, x + w / 2, y - w / 2 - 0.0, y - w / 2 + v, z0 + h * 0.45, z0 + h * 0.55, dark, 0.05)


def merlons(S, x0, x1, y0, y1, z0, hm, a, b, axis, pitch=0.62, duty=0.52, off=0.0, seed=1):
    s = S.sub(x0, x1, y0, y1, z0, z0 + hm)
    u = (s.X - x0 if axis == "x" else s.Y - y0) + off
    mer = ((u / pitch) % 1) < duty
    bid = np.floor(u / pitch)
    S.put(s, mer, np.where(hsh(bid, seed) > 0.5, a, b), 0.08)


def curtain(S, x0, x1, y0, y1, z0, h, mh, a, b, axis, seed=1, rowh=0.17, bw=0.36):
    K.stone_block(S, x0, x1, y0, y1, z0, z0 + h, a, b, rowh=rowh, blockw=bw, seed=seed)
    merlons(S, x0, x1, y0, y1, z0 + h, mh, a, b, axis, seed=seed)
    # a thin coping line under the merlons
    K.box(S, x0, x1, y0, y1, z0 + h - 0.05, z0 + h, b, 0.06)


def round_tower(S, cx, cy, r, z0, z1, wa, wb, pa, pb, seed=1, T=0.22, rows=0.17):
    """Coursed round tower with a stepped corbel ring under z1; voxels are cut by the roof underside (S.roofh)."""
    s = S.sub(cx - r - 0.35, cx + r + 0.35, cy - r - 0.35, cy + r + 0.35, z0, z1)
    X, Y = s.X - cx, s.Y - cy
    rad = np.hypot(X, Y)
    rr = r + np.where(s.Z > z1 - 0.26, 0.17, np.where(s.Z > z1 - 0.5, 0.09, 0.0)) + np.where(s.Z < z0 + 0.4, 0.1, 0.0)
    row = np.floor((s.Z - z0) / rows)
    ang = np.arctan2(Y, X)
    n = np.round(2 * math.pi * np.maximum(rad, 0.3) / 0.34)
    u = (ang + math.pi) / (2 * math.pi) * n + (row % 2) * 0.5
    bid = np.floor(u) + row * 7
    mm = np.where(hsh(bid, seed) > 0.45, wa, wb)
    mort = (((s.Z - z0) / rows) % 1 < 0.2) | (u % 1 < 0.1)
    mm = np.where(mort, wb, mm)
    mm = np.where(s.Z < z0 + 0.4, np.where(hsh(bid, seed + 5) > 0.5, pa, pb), mm)
    hh = S.roofh[s.sl[0], s.sl[1]][:, :, None]
    lim = np.where(np.isfinite(hh), hh - T, 99.0)
    S.put(s, (rad <= rr) & (s.Z <= lim), mm, 0.07, jit=(hsh(bid, seed + 1) - 0.5) * 0.16 - mort * 0.07)


def slit(S, cx, cy, r, z, ang, h=0.5, dark=None, w=0.05):
    """Arrow slit cut into the tower skin at angle `ang` (radians, world frame)."""
    s = S.sub(cx - r - 0.3, cx + r + 0.3, cy - r - 0.3, cy + r + 0.3, z, z + h)
    X, Y = s.X - cx, s.Y - cy
    rad = np.hypot(X, Y)
    d = np.abs(X * math.sin(ang) - Y * math.cos(ang))
    fwd = X * math.cos(ang) + Y * math.sin(ang)
    m = (d < w) & (fwd > r * 0.55) & (rad > r - 0.14) & S.occ[s.sl]
    S.put(s, m, dark, 0.0)


def banner(S, face, plane, uc, ztop, w, h, cloth, iron, trim=None, emblem=None, notch=True):
    v = S.v
    s, U, D, Z = K.fsub(S, face, plane, uc - w / 2, uc + w / 2, ztop - h, ztop, 0, 2 * v)
    f = (ztop - Z) / h
    du = U - uc
    m = (D > 0) & np.ones(s.shape, bool)
    if notch:
        m &= ~((f > 0.8) & (np.abs(du) < (f - 0.8) / 0.2 * w * 0.32))
    S.put(s, m, cloth, 0.08)
    if trim is not None:
        S.put(s, m & (np.abs(du) > w / 2 - 2.2 * v), trim, 0.05)
    if emblem is not None:
        zc = ztop - h * 0.4
        dm = (np.abs(du) + np.abs(Z - zc) * 0.62 < w * 0.27)
        S.put(s, m & dm, emblem, 0.05)
    rod = fsub_box(S, face, plane, uc - w / 2 - 0.07, uc + w / 2 + 0.07, ztop, ztop + 2.2 * v, 0, 4 * v)
    S.put(rod[0], np.ones(rod[0].shape, bool), iron, 0.04)


def fsub_box(S, face, plane, u0, u1, z0, z1, d0, d1):
    r = K.fsub(S, face, plane, u0, u1, z0, z1, d0, d1)
    return r


def flag(S, x, y, z0, z1, cloth, iron, L=0.62, Hh=0.34):
    K.box(S, x - 0.025, x + 0.025, y - 0.025, y + 0.025, z0, z1, iron, 0.02)
    zb = z1 - Hh - 0.05
    s = S.sub(x + 0.02, x + 0.02 + L, y, y + 0.9 * S.v, zb, zb + Hh)
    f = (s.X - (x + 0.02)) / L
    hh = (s.Z - zb) / Hh
    S.put(s, np.abs(hh - 0.5) < 0.5 * (1 - f) + 0.02, cloth, 0.1)


def arch_window(S, face, plane, uc, zc, w, h, pa, glass, glow=True):
    K.window(S, face, plane, uc, zc, w, h, pa, glass, sill_mat=pa, arch=True, glow=glow, panes=(2, 3))


def brazier(S, cx, cy, z0, iron, fire, h=0.7, r=0.3):
    v = S.v
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.5
        lx, ly = cx + 0.17 * math.cos(a), cy + 0.17 * math.sin(a)
        K.box(S, lx - 0.03, lx + 0.03, ly - 0.03, ly + 0.03, z0, z0 + h * 0.55, iron, 0.04)
    rfn = lambda Z: 0.1 + (r - 0.1) * np.clip((Z - (z0 + h * 0.5)) / (h * 0.5), 0, 1) ** 0.8
    s = S.sub(cx - r - 0.05, cx + r + 0.05, cy - r - 0.05, cy + r + 0.05, z0 + h * 0.5, z0 + h)
    rad = np.hypot(s.X - cx, s.Y - cy)
    S.put(s, (rad <= rfn(s.Z)) & ((rad > rfn(s.Z) - 0.05) | (s.Z < z0 + h * 0.56)), iron, 0.05)
    f = S.sub(cx - r * 0.85, cx + r * 0.85, cy - r * 0.85, cy + r * 0.85, z0 + h * 0.56, z0 + h + 0.35)
    rad = np.hypot(f.X - cx, f.Y - cy)
    zt = z0 + h * 0.8 + 0.3 * (1 - rad / (r * 0.85)) + (hsh(np.floor(f.X / 0.06), np.floor(f.Y / 0.06)) - 0.5) * 0.22
    S.put(f, (rad <= r * 0.85) & (f.Z <= zt), fire, 0.2, glow=True)


# =====================================================================================================
# 1. Castle keep complex
# =====================================================================================================
def castle():
    S = K.Scene(-5.2, 5.0, -4.0, 4.0, 11.0)
    P = "castle"
    M = S.m
    D = std(S)
    wa, wb = M(P, "wall"), M(P, "wall", -0.07)
    pa, pb, acc = M(P, "plinth_light"), M(P, "plinth_dark"), M(P, "accent")
    civ = "civic"
    TB, TW = -3.0, 3.0            # tower centres: y front/back
    towers = [(-4.1, -2.6, 0.95, 5.6), (4.1, 2.6, 0.95, 5.0), (-4.1, 2.6, 1.05, 6.6)]
    specs = [K.gable(-2.75, 2.75, -1.5, 2.3, 3.5, 1.3, "x", T=0.22, style="slate", pal=civ, seed=5)]
    for i, (tx, ty, r, z1) in enumerate(towers):
        specs.append(K.cone(tx, ty, r + 0.32, z1 - 0.12, (r + 0.32) * 2.1, T=0.22, style="tile", pal=P, seed=3 + i))
    K.roofs(S, specs)
    # --- platform: cobbled terrace with a plinth edge ---------------------------------------------------------------
    K.plinth(S, -4.9, 4.7, -3.7, 3.7, 0.5, pa, pb, pb, seed=2)
    flags_floor(S, -4.7, 4.5, -3.5, 3.5, 0.5, 0.55, M("shared", "cobble_2"), M("shared", "cobble_1"), seed=4, sz=0.4)
    z0 = 0.55
    # --- great hall ---------------------------------------------------------------------------------------------------
    K.stone_block(S, -2.3, 2.3, -1.0, 1.8, z0, 7.0, wa, wb, rowh=0.17, blockw=0.4, seed=7, under=True, T=0.22)
    K.box(S, -2.34, 2.34, -1.04, 1.84, z0 + 1.2, z0 + 1.28, pb, 0.06) if False else None
    for bx in (-2.3, 2.3):                                  # corner quoins
        s = S.sub(bx - 0.17, bx + 0.17, -1.0 - 0.04, -1.0 + 3 * S.v, z0, 3.3)
        row = np.floor((s.Z - z0) / 0.2)
        S.put(s, S.occ[s.sl] & (((row % 2) == 0) | (np.abs(s.X - bx) < 0.1)), pa, 0.05)
    s = S.sub(2.3 - 3 * S.v, 2.3 + 0.04, -1.2, -0.8, z0, 3.3)
    S.put(s, S.occ[s.sl] & (np.floor((s.Z - z0) / 0.2) % 2 == 0), pa, 0.05)
    # buttress pilasters on the lit face
    for bx in (-2.15, -1.15, -0.2, 1.7):
        K.stone_block(S, bx - 0.15, bx + 0.15, -1.3, -0.98, z0, 2.9, pa, pb, rowh=0.2, blockw=0.4, seed=4)
        K.stone_block(S, bx - 0.15, bx + 0.15, -1.18, -0.98, 2.9, 3.4, pa, pb, rowh=0.2, blockw=0.4, seed=5)
        K.box(S, bx - 0.18, bx + 0.18, -1.33, -0.95, 2.86, 2.94, pb)
    for u in (-1.65, -0.7):
        arch_window(S, "-y", -1.0, u, 2.3, 0.42, 1.45, pa, D["glass"])
    K.door(S, "-y", -1.0, 1.0, 1.0, 2.1, M(P, "trim_door"), pa, D["iron"], z0=z0, arch=True, step_mat=pa)
    for yy in (0.0, 1.0):
        arch_window(S, "+x", 2.3, yy, 2.35, 0.4, 1.3, pa, D["glass"])
    arch_window(S, "+x", 2.3, 0.5, 4.5, 0.3, 0.55, pa, D["glass"])
    for yy in (-0.4, 1.4):
        K.window(S, "+x", 2.3, yy, 4.0, 0.14, 0.4, pa, D["dark"], glow=False)
    # --- curtain walls: low on the near sides, tall on the far sides ----------------------------------------------
    curtain(S, -4.4, -3.8, -2.6, 2.6, z0, 2.9, 0.45, wa, wb, "y", seed=11)                 # left, far
    curtain(S, -4.1, 4.1, 2.35, 2.95, z0, 2.9, 0.45, wa, wb, "x", seed=12)                  # back, far
    curtain(S, 3.8, 4.4, -2.6, 2.6, z0, 1.1, 0.4, wa, wb, "y", seed=13)                     # right, near (low)
    curtain(S, -4.1, -0.35, -3.0, -2.4, z0, 1.1, 0.4, wa, wb, "x", seed=14)                 # front, near (low)
    curtain(S, 1.0 + 0.35, 4.1, -3.0, -2.4, z0, 1.1, 0.4, wa, wb, "x", seed=15)
    # gate piers and arch lintel in the front wall
    for gx in (-0.35, 1.35):
        K.stone_block(S, gx - 0.2, gx + 0.2, -3.08, -2.32, z0, 1.9, pa, pb, rowh=0.17, blockw=0.4, seed=6)
        K.box(S, gx - 0.24, gx + 0.24, -3.12, -2.28, 1.9, 2.0, pb)
    K.box(S, -0.35 - 0.2, 1.35 + 0.2, -3.08, -2.32, 1.9, 2.0, pb)
    # steps down from the gate
    K.box(S, -0.2, 1.2, -3.4, -3.0, 0.3, 0.5, pa, 0.08)
    K.box(S, -0.2, 1.2, -3.7, -3.4, 0.1, 0.3, pa, 0.08)
    # --- towers ---------------------------------------------------------------------------------------------------
    for i, (tx, ty, r, z1) in enumerate(towers):
        round_tower(S, tx, ty, r, z0 - 0.05, z1, wa, wb, pa, pb, seed=3 + i)
    # the front-left tower: door and slits; windows on all
    tx, ty, r, z1 = towers[0]
    for k, (zz, a) in enumerate(((2.2, -0.9), (3.4, -0.35), (4.3, -0.75))):
        slit(S, tx, ty, r, zz, a - math.pi / 2 + 0.7, 0.5, D["dark"])
    gl = lambda cx_, cy_, r_, z_, a_: None
    for (tx, ty, r, z1) in towers:
        slit(S, tx, ty, r, 2.4, -math.pi / 2 - 0.5, 0.55, D["dark"])
        slit(S, tx, ty, r, 3.7, -0.15, 0.55, D["dark"])
        slit(S, tx, ty, r, z1 - 1.35, -math.pi / 2 + 0.25, 0.5, D["dark"])
    K.paint_roofs(S)
    # flags on the cone tips
    for (tx, ty, r, z1) in towers:
        ztip = z1 - 0.12 + (r + 0.32) * 2.1
        flag(S, tx, ty, ztip - 0.25, ztip + 0.75, D["red"], D["iron"])
    flag(S, 0.0, 0.4, 5.1, 6.1, acc, D["iron"], L=0.7, Hh=0.4)   # hall ridge flag (set after roofs)
    # --- banners ------------------------------------------------------------------------------------------------
    banner(S, "-y", -1.0, 0.18, 3.5, 0.5, 1.5, D["red"], D["iron"], trim=D["gold"], emblem=D["gold"])
    banner(S, "-y", -1.0, 2.0, 3.4, 0.4, 1.2, D["blue"], D["iron"], trim=D["cream"], emblem=D["cream"])
    for bx in (-2.7, 1.0):
        banner(S, "-y", -2.4, bx, z0 + 2.2, 0.38, 1.2, D["red"], D["iron"], trim=D["gold"])
    banner(S, "-y", -2.95, -2.8, z0 + 2.3, 0.42, 1.3, D["red"], D["iron"], trim=D["gold"]) if False else None
    banner(S, "+x", -3.8, 0.0, z0 + 2.5, 0.5, 1.5, D["red"], D["iron"], trim=D["gold"], emblem=D["gold"])
    banner(S, "+x", -3.8, -1.7, z0 + 2.5, 0.4, 1.2, D["blue"], D["iron"], trim=D["cream"])
    # --- courtyard dressing ----------------------------------------------------------------------------------------
    barrel(S, 3.2, -1.9, D["wood"], D["iron"], z0=z0)
    barrel(S, 3.55, -1.55, D["wood"], D["iron"], r=0.19, h=0.46, z0=z0)
    crate(S, 3.1, -1.3, z0, 0.34, 0.34, D["wood"], D["iron"])
    brazier(S, 0.2, -2.1, z0, D["iron"], D["fire"], h=0.7, r=0.25)
    brazier(S, 3.0, 0.3, z0, D["iron"], D["fire"], h=0.7, r=0.25)
    K.blob(S, -3.3, -0.4, z0, 0.3, 0.3, 0.35, D["leaf"], seed=2, flowers=D["fl"], fprob=0.2)
    K.blob(S, 3.4, -2.1, z0, 0.25, 0.25, 0.3, D["leaf"], seed=5)
    S.pools = [(0.2, -2.1, 0.8), (3.0, 0.3, 0.8), (1.0, -1.6, 0.8)]
    return S


# =====================================================================================================
# 2. Throne room (cut-away of the great hall)
# =====================================================================================================
def throne():
    S = K.Scene(-2.6, 2.5, -4.0, 4.0, 4.3)
    P = "castle"
    M = S.m
    D = std(S)
    wa, wb = M(P, "wall"), M(P, "wall", -0.07)
    pa, pb = M(P, "plinth_light"), M(P, "plinth_dark")
    sect = S.rgb("section", ("#3a2c22", "#2c2018", "#241a14"))
    iw = S.rgb("int_stone", ("#a8a49c", "#8e8a84", "#6e6c70"))
    iw2 = S.rgb("int_stone2", ("#9a968e", "#7e7b78", "#625f64"))
    v = S.v
    HW_, HL = 1.8, 3.3
    zf = 0.3
    # floor slab and outer plinth
    K.plinth(S, -2.25, 2.25, -3.65, 3.65, zf, pa, pb, pb, seed=3)
    flags_floor(S, -HW_, HW_, -HL, HL, zf - 0.02, zf, M("shared", "cobble_2"), M("shared", "cobble_1"), seed=2, sz=0.45)
    H = 3.7
    # far walls (interior faces visible): -x and +y
    K.stone_block(S, -2.1, -HW_, -3.65, 3.65, zf, H, iw, iw2, rowh=0.2, blockw=0.45, seed=3)
    K.stone_block(S, -2.1, 2.1, HL, 3.65, zf, H, iw, iw2, rowh=0.2, blockw=0.45, seed=4)
    K.box(S, -2.12, 2.12, HL - 0.02, HL + 0.0, 0.0, 0.0, iw) if False else None
    # wall-top coping and a stone string course
    K.box(S, -2.14, -HW_ + 0.02, -3.65, 3.67, H, H + 0.08, pb, 0.06)
    K.box(S, -2.14, 2.14, HL - 0.02, 3.69, H, H + 0.08, pb, 0.06)
    K.box(S, -HW_, -HW_ + 0.1, -3.3, HL, 2.9, 3.0, pb, 0.05)
    K.box(S, -HW_, 1.8, HL - 0.1, HL, 2.9, 3.0, pb, 0.05)
    # near walls: stubs, cut off at 0.55 with a dark section top
    stub = zf + 0.55
    K.stone_block(S, HW_, 2.1, -3.65, 3.3, zf, stub, wa, wb, rowh=0.2, blockw=0.45, seed=5)
    K.stone_block(S, -2.1, HW_, -3.65, -HL, zf, stub, wa, wb, rowh=0.2, blockw=0.45, seed=6)
    K.box(S, HW_, 2.1, -3.65, 3.3, stub - v, stub, sect, 0.0)
    K.box(S, -2.1, HW_, -3.65, -HL, stub - v, stub, sect, 0.0)
    K.box(S, -0.65, 0.65, -3.66, -HL + 0.01, zf, stub + 0.1, iw, 0.0) if False else None
    s = S.sub(-0.7, 0.7, -3.7, -3.2, zf, 4.3)          # entrance gap in the near front stub
    S.erase(s, np.ones(s.shape, bool))
    for gx in (-0.7, 0.7):
        K.stone_block(S, gx - 0.12, gx + 0.12, -3.65, -HL, zf, stub + 0.15, pa, pb, rowh=0.2, blockw=0.4, seed=7)
    # corner post at the far corner (a thick stone pier)
    K.stone_block(S, -2.15, -1.65, 3.2, 3.7, zf, H + 0.15, pa, pb, rowh=0.2, blockw=0.5, seed=8)
    # --- windows in the far walls (glow) and banners ----------------------------------------------------------------
    for yy in (-2.1, 0.0, 2.1):
        arch_window(S, "+x", -HW_, yy, 2.15, 0.5, 1.7, pa, D["glass"])
    for xx in (-1.35, 1.35):
        arch_window(S, "-y", HL, xx, 2.15, 0.5, 1.7, pa, D["glass"])
    for yy in (-1.05, 1.05):
        banner(S, "+x", -HW_, yy, 3.5, 0.55, 1.9, D["red"], D["iron"], trim=D["gold"], emblem=D["gold"])
    # --- dais, carpet, throne -------------------------------------------------------------------------------------
    K.stone_block(S, -1.55, 1.55, 1.55, HL, zf, zf + 0.2, pa, pb, rowh=0.2, blockw=0.4, seed=2)
    K.stone_block(S, -1.2, 1.2, 2.05, HL, zf + 0.2, zf + 0.4, pa, pb, rowh=0.2, blockw=0.4, seed=3)
    carpet = lambda x0, x1, y0, y1, z: (K.box(S, x0, x1, y0, y1, z, z + v, D["red"], 0.06),
                                         K.box(S, x0, x0 + 0.1, y0, y1, z, z + v, D["gold"], 0.04),
                                         K.box(S, x1 - 0.1, x1, y0, y1, z, z + v, D["gold"], 0.04))
    carpet(-0.45, 0.45, -HL, 1.55, zf)
    carpet(-0.45, 0.45, 1.55, 2.05, zf + 0.2)
    carpet(-0.45, 0.45, 2.05, HL, zf + 0.4)
    zt = zf + 0.4
    ty = 2.95
    K.box(S, -0.34, 0.34, ty - 0.2, ty + 0.1, zt, zt + 0.5, D["wood"], 0.08)            # seat block
    K.box(S, -0.3, 0.3, ty - 0.2, ty + 0.1, zt + 0.5, zt + 0.58, D["red"], 0.06)       # cushion
    K.box(S, -0.34, -0.22, ty - 0.2, ty + 0.1, zt + 0.5, zt + 0.85, D["wood"], 0.08)   # arms
    K.box(S, 0.22, 0.34, ty - 0.2, ty + 0.1, zt + 0.5, zt + 0.85, D["wood"], 0.08)
    s = S.sub(-0.36, 0.36, ty + 0.1, ty + 0.25, zt, zt + 2.0)                         # tall back with a pointed top
    top = zt + 1.55 + (0.36 - np.abs(s.X)) * 1.4
    S.put(s, s.Z <= top, D["wood"], 0.08)
    s = S.sub(-0.3, 0.3, ty + 0.06, ty + 0.1, zt + 0.62, zt + 1.7)                    # padded panel
    S.put(s, s.Z <= zt + 1.35 + (0.3 - np.abs(s.X)) * 1.4, D["red"], 0.05)
    K.box(S, -0.05, 0.05, ty + 0.06, ty + 0.1, zt + 1.9, zt + 2.05, D["gold"], 0.03)
    # great banner behind the throne
    banner(S, "-y", HL, 0.0, 3.5, 1.5, 2.3, D["red"], D["iron"], trim=D["gold"], emblem=D["gold"])
    # --- pillars, braziers --------------------------------------------------------------------------------------
    for px_ in (-1.15, 1.15):
        for py_ in (-2.3, -1.0, 0.3):
            K.box(S, px_ - 0.24, px_ + 0.24, py_ - 0.24, py_ + 0.24, zf, zf + 0.22, pb, 0.06)
            K.cyl(S, px_, py_, 0.17, zf + 0.22, 3.3, pa, jamt=0.08)
            K.box(S, px_ - 0.26, px_ + 0.26, py_ - 0.26, py_ + 0.26, 3.3, 3.5, pb, 0.06)
    brazier(S, -1.2, 1.3, zf, D["iron"], D["fire"], h=0.8, r=0.28)
    brazier(S, 1.2, 1.3, zf, D["iron"], D["fire"], h=0.8, r=0.28)
    brazier(S, -0.95, -3.0, zf, D["iron"], D["fire"], h=0.8, r=0.28)
    brazier(S, 0.95, -3.0, zf, D["iron"], D["fire"], h=0.8, r=0.28)
    # side details: a long bench on the far wall and torch sconces
    K.box(S, -1.7, -1.35, -2.7, -0.5, zf, zf + 0.35, D["wood"], 0.08)
    K.box(S, -1.7, -1.35, 0.5, 1.4, zf, zf + 0.35, D["wood"], 0.08)
    S.pools = [(-1.2, 1.3, 0.9), (1.2, 1.3, 0.9), (-0.95, -3.0, 0.9), (0.95, -3.0, 0.9)]
    return S


# =====================================================================================================
# 3. Temple
# =====================================================================================================
def rose(S, face, plane, uc, zc, r, frame, glass):
    v = S.v
    s, U, D, Z = K.fsub(S, face, plane, uc - r - 0.2, uc + r + 0.2, zc - r - 0.2, zc + r + 0.2, -2 * v, 3 * v)
    d = np.hypot(U - uc, Z - zc)
    ang = np.arctan2(Z - zc, U - uc)
    inner = d <= r
    outer = d <= r + 0.12
    S.put(s, outer & ~inner & (D > -0.5 * v), frame, 0.08)
    S.erase(s, inner & (D > 0.5 * v))
    gl = inner & (D > -2 * v) & (D <= 0.5 * v)
    S.put(s, gl, glass, 0.12, glow=True)
    petal = (np.abs(np.sin(ang * 4) * d) < 0.04) | (np.abs(d - r * 0.55) < 0.035) | (d < 0.1)
    S.put(s, gl & petal, frame, 0.06, glow=False)


def pinnacle(S, x, y, z0, h, pa, pb, w=0.16):
    K.box(S, x - w, x + w, y - w, y + w, z0, z0 + h * 0.55, pa, 0.08)
    s = S.sub(x - w, x + w, y - w, y + w, z0 + h * 0.55, z0 + h)
    f = (s.Z - (z0 + h * 0.55)) / (h * 0.45)
    S.put(s, np.maximum(np.abs(s.X - x), np.abs(s.Y - y)) <= w * (1 - f) + 0.02, pb, 0.08)


def temple():
    S = K.Scene(-4.1, 2.6, -4.3, 3.0, 12.6)
    P = "civic"
    M = S.m
    D = std(S)
    wall, wall2 = M(P, "wall"), M(P, "wall", -0.06)
    pa, pb = M(P, "plinth_light"), M(P, "plinth_dark")
    trimd = M(P, "trim_door")
    v = S.v
    NX, NY0, NY1 = 1.3, -3.0, 2.6                 # nave half width, front and back
    TX0, TX1, TY0, TY1 = -3.4, -1.3, -3.0, -0.9   # tower beside the facade
    TC = ((TX0 + TX1) / 2, (TY0 + TY1) / 2)
    zp = 0.4
    SP = 6.0                                      # tower stone top
    K.roofs(S, [K.gable(-NX - 0.4, NX + 0.4, NY0 - 0.22, NY1 + 0.1, 3.3, 1.35, "y", T=0.22, style="slate", pal=P, seed=5),
                K.cone(TC[0], TC[1], 1.55, 7.15, 4.2, T=0.2, style="slate", pal=P, seed=8)])
    K.plinth(S, -NX - 0.1, NX + 0.1, NY0 - 0.1, NY1, zp, pa, pb, pb, seed=2)
    K.stone_block(S, -NX, NX, NY0, NY1, zp, 8.0, wall, wall2, rowh=0.2, blockw=0.45, seed=7, under=True, T=0.22)
    K.box(S, -NX - 0.03, NX + 0.03, NY0 - 0.03, NY1, 3.0, 3.08, pa, 0.05) if False else None
    K.paint_roofs(S)
    # ---- tower (built after the roofs, so it cuts clean through the nave's eave) -------------------------------------
    K.plinth(S, TX0 - 0.15, TX1 + 0.02, TY0 - 0.1, TY1 + 0.1, zp, pa, pb, pb, seed=3)
    K.stone_block(S, TX0, TX1, TY0, TY1, zp, SP, wall, wall2, rowh=0.2, blockw=0.45, seed=9)
    for cx_, cy_ in ((TX0, TY0), (TX0, TY1), (TX1, TY0), (TX1, TY1)):
        K.stone_block(S, cx_ - 0.22, cx_ + 0.22, cy_ - 0.22, cy_ + 0.22, zp, 3.4, pa, pb, rowh=0.2, blockw=0.4, seed=4)
        K.stone_block(S, cx_ - 0.16, cx_ + 0.16, cy_ - 0.16, cy_ + 0.16, 3.4, SP + 0.3, pa, pb, rowh=0.2, blockw=0.4, seed=5)
        K.box(S, cx_ - 0.25, cx_ + 0.25, cy_ - 0.25, cy_ + 0.25, 3.36, 3.44, pb, 0.05)
    K.box(S, TX0 - 0.05, TX1 + 0.05, TY0 - 0.05, TY1 + 0.05, SP - 0.1, SP + 0.05, pb, 0.05)
    BZ0, BZ1 = SP + 0.05, SP + 1.15
    for cx_, cy_ in ((TX0 + 0.17, TY0 + 0.17), (TX0 + 0.17, TY1 - 0.17), (TX1 - 0.17, TY0 + 0.17), (TX1 - 0.17, TY1 - 0.17)):
        K.stone_block(S, cx_ - 0.17, cx_ + 0.17, cy_ - 0.17, cy_ + 0.17, BZ0, BZ1, wall, wall2, rowh=0.2, blockw=0.45, seed=12)
    K.box(S, TX0 + 0.3, TX1 - 0.3, TY0 + 0.3, TY1 - 0.3, BZ0, BZ1, D["dark"], 0.0)       # dark inside the open belfry
    K.cyl(S, TC[0], TC[1], 0.17, BZ0 + 0.2, BZ0 + 0.75, D["gold"], rfn=lambda Z: 0.06 + 0.13 * np.clip((BZ0 + 0.75 - Z) / 0.5, 0, 1))
    K.box(S, TX0 - 0.1, TX1 + 0.1, TY0 - 0.1, TY1 + 0.1, BZ1 - 0.05, BZ1 + 0.1, pa, 0.05)
    arch_window(S, "-y", TY0, TC[0], 3.7, 0.4, 1.3, pa, D["glass"])
    arch_window(S, "-y", TY0, TC[0], 5.3, 0.3, 0.55, pa, D["dark"], glow=False)
    for cx_, cy_ in ((TX0 + 0.12, TY0 + 0.12), (TX1 - 0.12, TY0 + 0.12), (TX1 - 0.12, TY1 - 0.12), (TX0 + 0.12, TY1 - 0.12)):
        pinnacle(S, cx_, cy_, BZ1 + 0.05, 1.05, pa, pb, w=0.14)
    ztip = 7.15 + 4.2
    K.box(S, TC[0] - 0.03, TC[0] + 0.03, TC[1] - 0.03, TC[1] + 0.03, ztip - 0.2, ztip + 0.75, D["iron"], 0.02)
    K.box(S, TC[0] - 0.2, TC[0] + 0.2, TC[1] - 0.03, TC[1] + 0.03, ztip + 0.4, ztip + 0.48, D["iron"], 0.02)
    # ---- facade: portal, rose window, lancets ----------------------------------------------------------------------
    K.door(S, "-y", NY0, 0.0, 0.9, 1.9, trimd, pa, D["iron"], z0=zp, arch=True, step_mat=pa)
    s, U, Dd, Z = K.fsub(S, "-y", NY0, -0.7, 0.7, zp, zp + 2.6, 0, 4 * v)
    top = zp + 1.9 - 0.45
    ring = (np.abs(U) <= 0.64) & ((Z <= top) | (np.hypot(U, Z - top) <= 0.64)) & ~((np.abs(U) <= 0.5) & ((Z <= top) | (np.hypot(U, Z - top) <= 0.5)))
    S.put(s, ring & (Dd > 0), pa, 0.06)
    for ux in (-0.95, 0.95):
        arch_window(S, "-y", NY0, ux, 2.25, 0.3, 1.25, pa, D["glass"])
    rose(S, "-y", NY0, 0.0, 3.7, 0.55, pa, D["glass"])
    for sx_ in (-NX, NX):                                                                  # facade quoin pilasters
        K.stone_block(S, sx_ - 0.2, sx_ + 0.2, NY0 - 0.26, NY0 + 0.02, zp, 2.7, pa, pb, rowh=0.2, blockw=0.4, seed=4)
        K.stone_block(S, sx_ - 0.16, sx_ + 0.16, NY0 - 0.2, NY0 + 0.02, 2.7, 3.4, pa, pb, rowh=0.2, blockw=0.4, seed=5)
        pinnacle(S, sx_, NY0 - 0.1, 3.35, 0.7, pa, pb, w=0.12)
    K.box(S, -0.04, 0.04, NY0 - 0.5, NY0 - 0.4, 5.2, 5.3, D["iron"], 0.0) if False else None
    # ---- shaded flank: buttresses with pinnacles, lancets between (glow) ------------------------------------------
    for by in (-2.2, -0.8, 0.6, 2.0):
        K.stone_block(S, NX - 0.02, NX + 0.42, by - 0.19, by + 0.19, zp, 2.7, pa, pb, rowh=0.2, blockw=0.4, seed=4)
        K.stone_block(S, NX - 0.02, NX + 0.26, by - 0.15, by + 0.15, 2.7, 3.4, pa, pb, rowh=0.2, blockw=0.4, seed=5)
        K.box(S, NX - 0.02, NX + 0.45, by - 0.2, by + 0.2, 2.64, 2.72, pb, 0.04)
        pinnacle(S, NX + 0.12, by, 3.35, 0.7, pa, pb, w=0.12)
    for uy in (-1.5, -0.1, 1.3):
        arch_window(S, "+x", NX, uy, 1.95, 0.42, 1.65, pa, D["glass"])
    # steps, path, shrubs
    K.box(S, -0.8, 0.8, NY0 - 0.6, NY0 - 0.3, 0.0, 0.2, pa, 0.06)
    K.box(S, -0.65, 0.65, NY0 - 0.3, NY0 - 0.0, 0.0, 0.4, pa, 0.06)
    cobbles(S, -0.8, 0.8, -4.1, NY0 - 0.6, [M("shared", "cobble_1"), M("shared", "cobble_2")], z=0.06)
    K.blob(S, 1.9, -2.6, 0.0, 0.34, 0.3, 0.32, D["leaf"], seed=2, flowers=D["fl"], fprob=0.2)
    K.blob(S, 1.9, -0.3, 0.0, 0.3, 0.3, 0.3, D["leaf"], seed=7)
    K.blob(S, -1.4, -3.5, 0.0, 0.3, 0.28, 0.32, D["leaf"], seed=4, flowers=D["fl"], fprob=0.15)
    S.pools = [(0.0, -3.7, 1.0), (-0.95, -3.4, 0.6), (0.95, -3.4, 0.6), (-2.35, -3.5, 0.7), (1.9, -1.5, 0.6)]
    return S


# =====================================================================================================
# 4. Guild hall (civic set with belfry and banner; the G3 civic still, with the belfry opened up)
# =====================================================================================================
def guild():
    S = K.Scene(-2.9, 3.0, -3.1, 2.0, 10.5)
    P = "civic"
    M = S.m
    D = std(S)
    wall, quoin, trim = M(P, "wall"), M(P, "quoin"), M(P, "trim_door")
    pa, pb = M(P, "plinth_light"), M(P, "plinth_dark")
    acc = M(P, "accent")
    v = S.v
    K.roofs(S, [K.gable(-2.45, 2.45, -1.7, 1.7, 3.0, 1.4, "x", T=0.22, style="slate", pal=P, seed=5),
                K.cone(-1.2, 0.0, 0.85, 7.35, 1.9, T=0.16, style="slate", pal=P, seed=6)])
    K.stone_block(S, -2.0, 2.0, -1.3, 1.3, 0.0, 5.4, wall, M(P, "wall", -0.06), rowh=0.2, blockw=0.4, seed=7, under=True, T=0.22)
    # G5 fix: the body ashlar rose through the slate inside the spire's circle (roofh there is the cone): a round drum.
    # Cut the body back to the main gable's underside there; the square belfry base below stands in its place.
    s = S.sub(-2.1, -0.3, -1.0, 1.0, 3.0, 6.0)
    hg = 3.0 + (1.7 - np.abs(s.Y)) * 1.4 - 0.22
    S.erase(s, (np.hypot(s.X + 1.2, s.Y) <= 0.95) & (s.Z > hg))
    for cx in (-2.0, 2.0):
        s = S.sub(cx - 0.32, cx + 0.32, -1.3, -1.3 + 3 * v, 0.3, 2.9)
        row = np.floor(s.Z / 0.2)
        m = ((row % 2 == 0) | (np.abs(s.X - cx) < 0.16)) & (np.abs(s.X - cx) <= np.where(row % 2 == 0, 0.32, 0.16))
        S.put(s, m & S.occ[s.sl], quoin, 0.05)
    s = S.sub(2.0 - 3 * v, 2.0, -1.62, -0.98, 0.3, 2.9)
    row = np.floor(s.Z / 0.2)
    S.put(s, (((row % 2) == 0) | (np.abs(s.Y + 1.3) < 0.16)) & S.occ[s.sl], quoin, 0.05)
    K.plinth(S, -2.1, 2.1, -1.4, 1.4, 0.4, pa, pb, pb, seed=2)
    for bx in (-1.0, 1.0):
        K.stone_block(S, bx - 0.2, bx + 0.2, -1.62, -1.28, 0.0, 1.6, pa, pb, rowh=0.2, blockw=0.4, seed=4)
        K.stone_block(S, bx - 0.2, bx + 0.2, -1.45, -1.28, 1.6, 2.5, pa, pb, rowh=0.2, blockw=0.4, seed=5)
        K.box(S, bx - 0.22, bx + 0.22, -1.64, -1.26, 1.58, 1.66, pb)
    K.frame(S, "-y", -1.3, -2.0, 2.0, 2.65, 2.9, [], [2.8], pb, th=3, depth=3)
    K.door(S, "-y", -1.3, 0.0, 0.9, 1.9, trim, pa, D["iron"], z0=0.4, arch=True, step_mat=pa)
    for u in (-1.6, 1.6):
        arch_window(S, "-y", -1.3, u, 1.6, 0.5, 1.2, pa, D["glass"])
    for y in (-0.7, 0.7):
        arch_window(S, "+x", 2.0, y, 1.6, 0.5, 1.2, pa, D["glass"])
    K.window(S, "+x", 2.0, 0.0, 3.5, 0.4, 0.6, pa, D["glass"], arch=True)
    # belfry: solid stage through the roof, then an open stage (corner piers, dark inside, bell) under the spire
    bx0, bx1, by0, by1 = -1.65, -0.75, -0.45, 0.45
    # G5 fix: a framed square base instead of a plain drum: ashlar footing through the roof, then a timber-framed
    # louvred stage (corner posts, rails, braces, slanted louvre boards on the visible faces) under the open stage
    K.stone_block(S, bx0, bx1, by0, by1, 4.0, 5.45, wall, M(P, "wall", -0.06), rowh=0.18, blockw=0.4, seed=9)
    K.box(S, bx0 - 0.04, bx1 + 0.04, by0 - 0.04, by1 + 0.04, 5.4, 5.49, pb, 0.05)
    tim = S.m("common", "timber")
    K.box(S, bx0 + 0.04, bx1 - 0.04, by0 + 0.04, by1 - 0.04, 5.49, 6.2, D["dark"], 0.0)
    for (face, plane) in (("-y", by0), ("+x", bx1), ("+y", by1), ("-x", bx0)):
        u0, u1 = (bx0, bx1) if face in ("-y", "+y") else (by0, by1)
        sv, U, Dd, Z = K.fsub(S, face, plane, u0, u1, 5.49, 6.2, -2 * v, 2 * v)
        um = (U - u0) / (u1 - u0)
        post = (np.abs(U - u0) < 2 * v) | (np.abs(U - u1) < 2 * v) | (np.abs(U - (u0 + u1) / 2) < 1.2 * v)
        rail = (np.abs(Z - 5.52) < 1.5 * v) | (np.abs(Z - 6.17) < 1.5 * v)
        S.put(sv, (post | rail) & (Dd > -2 * v) & (Dd <= v), tim, 0.1)
        lz = ((Z - 5.56) / 0.09) % 1                      # louvre boards: one every 2 voxels, slanting out at the foot
        lv = ~post & ~rail & (lz < 0.55) & (Dd > -v * 1.5) & (Dd <= v * (1.0 - 2 * lz)) & (Z > 5.55) & (Z < 6.14)
        S.put(sv, lv, tim, 0.12, jit=(K.hsh(np.floor((Z - 5.56) / 0.09), um) - 0.5) * 0.1 + 0.06)
    K.box(S, bx0 - 0.06, bx1 + 0.06, by0 - 0.06, by1 + 0.06, 6.2, 6.33, pa, 0.05)
    for px_ in (bx0 + 0.09, bx1 - 0.09):
        for py_ in (by0 + 0.09, by1 - 0.09):
            K.stone_block(S, px_ - 0.09, px_ + 0.09, py_ - 0.09, py_ + 0.09, 6.3, 7.25, wall, M(P, "wall", -0.06), rowh=0.18, blockw=0.4, seed=10)
    K.box(S, bx0 + 0.14, bx1 - 0.14, by0 + 0.14, by1 - 0.14, 6.3, 7.2, D["dark"], 0.0)
    K.cyl(S, -1.2, 0.0, 0.14, 6.5, 7.05, D["gold"], rfn=lambda Z: 0.05 + 0.11 * np.clip((7.05 - Z) / 0.5, 0, 1))
    K.box(S, -1.2 - 0.02, -1.2 + 0.02, -0.02, 0.02, 7.05, 7.23, D["iron"], 0.02)
    K.box(S, bx0 - 0.08, bx1 + 0.08, by0 - 0.08, by1 + 0.08, 7.2, 7.43, pa, 0.05)
    K.paint_roofs(S)
    flag(S, -1.2, 0.0, 9.0, 9.95, acc, D["iron"], L=0.6, Hh=0.34)
    banner(S, "-y", -1.62, -1.0, 2.4, 0.42, 1.5, D["red"], D["iron"], trim=D["gold"], emblem=D["gold"])
    banner(S, "-y", -1.62, 1.0, 2.4, 0.42, 1.5, D["blue"], D["iron"], trim=D["cream"], emblem=D["cream"])
    # hanging guild sign over the door
    K.box(S, 0.0 - 0.02, 0.02, -1.62, -1.42, 3.0, 3.04, D["iron"], 0.02) if False else None
    cobbles(S, -1.6, 1.6, -2.9, -1.7, D["cob"], z=0.1)
    K.blob(S, -2.3, -1.9, 0.1, 0.3, 0.28, 0.3, D["leaf"], seed=3, flowers=D["fl"], fprob=0.2)
    S.pools = [(0.0, -2.2, 0.9), (-1.6, -1.8, 0.6), (1.6, -1.8, 0.6), (2.5, -0.7, 0.6), (2.5, 0.7, 0.6)]
    return S


# =====================================================================================================
# 5. Market square
# =====================================================================================================
def awning(S, x0, x1, y0, y1, zfront, zback, ca, cb, D, scallop=True):
    """Striped cloth awning sloping from the front (-y, high) to the back (+y, low), with a scalloped valance."""
    v = S.v
    s = S.sub(x0, x1, y0, y1, min(zfront, zback) - 0.05, max(zfront, zback) + 0.12)
    f = (s.Y - y0) / (y1 - y0)
    h = zfront + (zback - zfront) * f
    stripe = (np.floor((s.X - x0) / 0.2) % 2) == 0
    m = (s.Z <= h) & (s.Z > h - 2.5 * v)
    S.put(s, m, np.where(stripe, ca, cb), 0.07)
    if scallop:
        s2 = S.sub(x0, x1, y0, y0 + 2 * v, zfront - 0.2, zfront)
        st2 = (np.floor((s2.X - x0) / 0.2) % 2) == 0
        sc = (s2.Z > zfront - 0.07 - 0.06 * np.sin(((s2.X - x0) / 0.2 % 1) * math.pi))
        S.put(s2, sc, np.where(st2, ca, cb), 0.07)


def stall(S, cx, cy, ca, D, goods="red", seed=1):
    """Open market stall facing -y: 4 posts, counter, striped awning, goods."""
    v = S.v
    w, d = 1.7, 1.0
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
    for px_, py_, zh in ((x0, y0, 1.95), (x1, y0, 1.95), (x0, y1, 1.65), (x1, y1, 1.65)):
        K.box(S, px_ - 2 * v, px_ + 2 * v, py_ - 2 * v, py_ + 2 * v, 0.0, zh, D["wood"], 0.1)
    K.box(S, x0, x1, y1 - 2 * v, y1, 0.0, 1.6, D["wood"], 0.1)                  # back board
    K.box(S, x0 + 0.05, x1 - 0.05, y0 + 0.1, y0 + 0.5, 0.0, 0.62, D["wood"], 0.1)  # counter
    K.box(S, x0 + 0.02, x1 - 0.02, y0 + 0.08, y0 + 0.52, 0.62, 0.7, D["wood"], 0.06)
    awning(S, x0 - 0.12, x1 + 0.12, y0 - 0.2, y1 + 0.12, 1.98, 1.62, ca, D["cream"], D)
    # goods on the counter
    if goods == "red":     # apples in crates
        for k in range(3):
            gx = x0 + 0.3 + k * 0.5
            K.box(S, gx - 0.17, gx + 0.17, y0 + 0.17, y0 + 0.45, 0.7, 0.82, D["wood"], 0.08)
            K.blob(S, gx, y0 + 0.31, 0.84, 0.15, 0.13, 0.1, [S.m("shared", "flower_red"), S.m("shared", "flower_rose")], seed=seed + k, rough=0.2)
    elif goods == "gold":  # bread and wheat
        for k in range(4):
            gx = x0 + 0.25 + k * 0.4
            K.blob(S, gx, y0 + 0.3, 0.78, 0.13, 0.1, 0.07, [S.m("shared", "flower_gold"), S.m("village", "wheat")], seed=seed + k, rough=0.2)
    else:                  # cloth bolts
        for k in range(4):
            gx = x0 + 0.25 + k * 0.4
            K.box(S, gx - 0.13, gx + 0.13, y0 + 0.2, y0 + 0.45, 0.7, 0.9, [D["red"], D["blue"], D["ochre"], D["cream"]][k % 4], 0.08)
    # barrels and crates beside
    barrel(S, x1 + 0.28, y0 + 0.2, D["wood"], D["iron"], r=0.17, h=0.42)
    crate(S, x0 - 0.3, y0 + 0.25, 0.0, 0.3, 0.3, D["wood"], D["iron"])


def fountain(S, cx, cy, M, D):
    v = S.v
    pa, pb = M("civic", "plinth_light"), M("civic", "plinth_dark")
    R = 1.35
    s = S.sub(cx - R - 0.2, cx + R + 0.2, cy - R - 0.2, cy + R + 0.2, 0.0, 0.62)
    rad = np.hypot(s.X - cx, s.Y - cy)
    ang = np.arctan2(s.Y - cy, s.X - cx)
    blk = np.floor((ang + math.pi) / (2 * math.pi) * 20)
    row = np.floor(s.Z / 0.2)
    wallm = (rad <= R) & (rad > R - 0.22) & (s.Z <= 0.58)
    S.put(s, wallm, np.where(hsh(blk, row) > 0.5, pa, pb), 0.08)
    S.put(s, (rad <= R + 0.04) & (rad > R - 0.26) & (s.Z >= 0.54) & (s.Z < 0.62), pa, 0.05)   # coping
    S.put(s, (rad <= R - 0.2) & (s.Z < 0.44), D["water"], 0.05)
    # central pedestal and upper bowl
    K.cyl(S, cx, cy, 0.34, 0.0, 1.05, pa, rfn=lambda Z: 0.28 + 0.06 * (np.floor(Z / 0.18) % 2), jamt=0.08)
    s = S.sub(cx - 0.85, cx + 0.85, cy - 0.85, cy + 0.85, 1.0, 1.4)
    rad = np.hypot(s.X - cx, s.Y - cy)
    rb = 0.3 + 0.5 * np.clip((s.Z - 1.0) / 0.35, 0, 1)
    S.put(s, (rad <= rb) & (rad > rb - 0.12) & (s.Z < 1.38), pa, 0.08)
    S.put(s, (rad <= rb - 0.1) & (s.Z < 1.26), D["water"], 0.05)
    K.cyl(S, cx, cy, 0.1, 1.3, 1.95, pa, rfn=lambda Z: 0.1 - 0.05 * np.clip((Z - 1.3) / 0.65, 0, 1), jamt=0.08)
    # water jets falling from the bowl rim into the basin
    for k in range(8):
        a = k * math.pi / 4 + 0.2
        for t in np.linspace(0, 1, 9):
            rr = 0.78 + t * 0.4
            z = 1.26 - 0.8 * t ** 2 * 1.2
            if z > 0.42:
                x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
                K.box(S, x - 0.03, x + 0.03, y - 0.03, y + 0.03, z, z + 0.06, D["water"], 0.05)
    # flower beds around
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        bx, by = cx + 2.0 * math.cos(a), cy + 1.75 * math.sin(a)
        K.box(S, bx - 0.33, bx + 0.33, by - 0.28, by + 0.28, 0.0, 0.16, pb, 0.06)
        K.blob(S, bx, by, 0.2, 0.27, 0.23, 0.12, D["leaf"], seed=k + 1, flowers=D["fl"], fprob=0.4)


def gallows(S, x, y, D):
    v = S.v
    # G5 fix: an open timber stage instead of a solid block: posts and braces under a planked deck, a stair with
    # stringers and treads, an outlined trapdoor
    tim = S.m("common", "timber")
    for px_ in (x - 0.98, x - 0.33, x + 0.33, x + 0.98):
        for py_ in (y - 0.78, y + 0.78):
            K.box(S, px_ - 0.06, px_ + 0.06, py_ - 0.06, py_ + 0.06, 0.0, 0.62, tim, 0.1)
    for py_ in (y - 0.78, y + 0.78):                         # skirt beams and X braces between the posts
        K.box(S, x - 1.02, x + 1.02, py_ - 0.05, py_ + 0.05, 0.5, 0.62, tim, 0.1)
        s = S.sub(x - 0.98, x + 0.98, py_ - 0.04, py_ + 0.04, 0.05, 0.5)
        f = ((s.X - (x - 0.98)) / 0.65) % 1
        S.put(s, (np.abs(f * 0.45 - (s.Z - 0.05)) < 0.045) | (np.abs((1 - f) * 0.45 - (s.Z - 0.05)) < 0.045), tim, 0.1)
    for px_ in (x - 0.98, x + 0.98):
        K.box(S, px_ - 0.05, px_ + 0.05, y - 0.82, y + 0.82, 0.5, 0.62, tim, 0.1)
    s = S.sub(x - 1.04, x + 1.04, y - 0.84, y + 0.84, 0.62, 0.72)    # deck boards along X with dark joints
    bd = np.floor((s.Y - (y - 0.84)) / 0.16)
    joint = (((s.Y - (y - 0.84)) / 0.16) % 1) < 0.2
    S.put(s, np.ones(s.shape, bool), np.where(joint, tim, D["wood"]), 0.1,
          jit=(K.hsh(bd * 2.3, np.floor((s.X + K.hsh(bd) * 0.7) / 0.7)) - 0.5) * 0.16 - joint * 0.06)
    for sx_ in (x - 0.32, x + 0.32):                          # stair: stringers + 4 treads
        s = S.sub(sx_ - 0.04, sx_ + 0.04, y - 1.64, y - 0.8, 0.0, 0.72)
        S.put(s, np.abs((s.Z) - (s.Y - (y - 1.64)) * 0.86) < 0.08, tim, 0.1)
    for k in range(4):
        y1 = y - 0.8 - 0.2 * k
        zt = 0.72 - 0.18 * (k + 1)
        K.box(S, x - 0.3, x + 0.3, y1 - 0.2, y1, zt - 0.05, zt, D["wood"], 0.1)
    K.box(S, x + 0.05, x + 0.65, y - 0.25, y + 0.25, 0.71, 0.73, tim, 0.0)          # trapdoor rim
    K.box(S, x + 0.08, x + 0.62, y - 0.22, y + 0.22, 0.71, 0.74, D["wood"], 0.12)    # trapdoor leaf
    K.box(S, x + 0.3, x + 0.36, y - 0.22, y + 0.22, 0.73, 0.75, D["iron"], 0.0)
    # upright, beam and brace
    K.box(S, x - 0.92, x - 0.68, y - 0.12, y + 0.12, 0.72, 3.5, D["wood"], 0.1)
    K.box(S, x - 0.98, x + 0.9, y - 0.09, y + 0.09, 3.22, 3.42, D["wood"], 0.1)
    s = S.sub(x - 0.7, x + 0.1, y - 0.07, y + 0.07, 2.4, 3.3)
    t = (s.X - (x - 0.7)) / 0.8
    zline = 2.5 + t * 0.75
    S.put(s, np.abs(s.Z - zline) < 0.08, D["wood"], 0.1)
    # noose
    rx = x + 0.35
    K.box(S, rx - 0.045, rx + 0.045, y - 0.045, y + 0.045, 2.2, 3.22, D["rope"], 0.06)
    s = S.sub(rx - 0.15, rx + 0.15, y - 0.045, y + 0.045, 1.85, 2.25)
    d = np.hypot(s.X - rx, s.Z - 2.05)
    S.put(s, (d < 0.17) & (d > 0.08), D["rope"], 0.06)


def market():
    S = K.Scene(-4.3, 4.2, -3.5, 3.4, 4.4)
    M = S.m
    D = std(S)
    pa, pb = M("civic", "plinth_light"), M("civic", "plinth_dark")
    cobbles(S, -4.0, 4.0, -3.2, 3.2, D["cob"], z=0.1, seed=3)
    # a paved ring around the fountain in paler stone
    s = S.sub(-2.2, 2.2, -2.1, 2.1, 0.0, 0.12)
    rad = np.hypot(s.X / 1.0, s.Y / 0.95)
    sz = 0.3
    gap = (((s.X / sz) % 1) < 0.08) | (((s.Y / sz) % 1) < 0.08)
    S.put(s, (rad <= 2.1) & (rad > 1.4), np.where(gap, pb, pa), 0.05, jit=-gap.astype(np.float32) * 0.06)
    fountain(S, 0.0, 0.0, M, D)
    stall(S, -3.0, -1.1, D["red"], D, "red", 1)
    stall(S, 2.5, -2.3, D["blue"], D, "gold", 5)
    stall(S, 3.0, 1.9, D["ochre"], D, "cloth", 9)
    gallows(S, -2.6, 2.1, D)
    barrel(S, -0.9, -2.5, D["wood"], D["iron"])
    barrel(S, -0.55, -2.65, D["wood"], D["iron"], r=0.19, h=0.46)
    crate(S, 0.2, -2.7, 0.1, 0.34, 0.34, D["wood"], D["iron"])
    return S


# =====================================================================================================
# 6. City gate
# =====================================================================================================
def gate():
    S = K.Scene(-4.7, 7.5, -2.9, 1.9, 8.0)
    P = "castle"
    M = S.m
    D = std(S)
    v = S.v
    # town stone: the castle grey lifted a little warmer/lighter than the keep
    wa, wb = M(P, "wall", 0.02), M(P, "wall", -0.05)
    pa, pb, acc = M(P, "plinth_light"), M(P, "plinth_dark"), M(P, "accent")
    civ = "civic"
    WZ, MH = 2.05, 0.6            # wall body and merlons: 2.65 u = 104 px
    GY0, GY1 = -0.6, 0.6
    TXS = (-2.25, 2.25)
    TR, TZ = 0.95, 4.7
    c = "common"
    cw, ctim, ctrim = M(c, "wall"), M(c, "timber"), M(c, "trim_door")
    cpa, cpb = M(c, "plinth_light"), M(c, "plinth_dark")
    specs = [K.cone(tx, 0.0, TR + 0.32, TZ - 0.12, (TR + 0.32) * 1.9, T=0.2, style="slate", pal="wealthy", seed=4 + i) for i, tx in enumerate(TXS)]
    specs.append(K.gable(4.55, 7.1, -1.6, 1.6, 2.4, 1.4, "x", T=0.2, style="tile", pal=c, seed=4))
    K.roofs(S, specs)
    # wall body + plinth
    K.plinth(S, -4.5, 4.5, -0.7, 0.7, 0.3, pa, pb, pb, seed=3)
    curtain(S, -4.4, 4.4, GY0, GY1, 0.0, WZ, MH, wa, wb, "x", seed=21)
    # gatehouse block between the towers, a storey higher, with a machicolated parapet
    K.stone_block(S, -1.4, 1.4, GY0, GY1, 0.0, 3.2, wa, wb, rowh=0.17, blockw=0.36, seed=22)
    merlons(S, -1.4, 1.4, GY0 - 0.32, GY1, 3.2, 0.5, wa, wb, "x", pitch=0.56, duty=0.5, off=0.05, seed=23)
    K.box(S, -1.4, 1.4, GY0 - 0.32, GY0, 3.0, 3.2, wb, 0.06)                                   # projecting parapet floor
    for k in range(7):                                                                          # corbels
        cx = -1.2 + k * 0.4
        for t in range(3):
            K.box(S, cx - 0.1, cx + 0.1, GY0 - 0.1 * (t + 1), GY0 - 0.1 * t + 0.01, 2.9 - 0.12 * t + 0.1 + 0.0, 3.0 - 0.1 * t, wb if t % 2 else wa, 0.08)
    # passage through everything
    pw = 0.72
    s = S.sub(-pw, pw, GY0 - 0.5, GY1 + 0.1, 0.0, 3.5)
    top = 1.35
    inside = (np.abs(s.X) <= pw) & ((s.Z <= top) | (np.hypot(s.X, s.Z - top) <= pw))
    S.erase(s, inside)
    K.box(S, -pw, pw, GY0, GY1, 0.0, 0.05, D["dark"], 0.0)                                      # tunnel floor
    # dark back of the tunnel so it reads as depth
    s2 = S.sub(-pw, pw, GY1 - 0.1, GY1 - 0.05, 0.05, 3.5)
    top = 1.35
    S.put(s2, (np.abs(s2.X) <= pw) & ((s2.Z <= top) | (np.hypot(s2.X, s2.Z - top) <= pw)), D["dark"], 0.0)
    # arch voussoirs (a stone ring around the opening on the front face)
    s, U, Dd, Z = K.fsub(S, "-y", GY0, -pw - 0.2, pw + 0.2, 0.0, 2.3, -0.02, 0.1)
    inner = (np.abs(U) <= pw) & ((Z <= top) | (np.hypot(U, Z - top) <= pw))
    outer = (np.abs(U) <= pw + 0.17) & ((Z <= top) | (np.hypot(U, Z - top) <= pw + 0.17))
    ang = np.arctan2(Z - top, U)
    S.put(s, outer & ~inner & (Dd > 0), np.where(hsh(np.floor(ang * 7), 3) > 0.5, pa, pb), 0.08)
    # portcullis: lowered half way, spiked tips
    s, U, Dd, Z = K.fsub(S, "-y", GY0 + 0.25, -pw, pw, 0.0, 2.2, 0, 3 * v)
    inside = (np.abs(U) <= pw) & ((Z <= top) | (np.hypot(U, Z - top) <= pw))
    vb = (((U + 0.03) / 0.2) % 1) < 0.42
    hb = (((Z + 0.05) / 0.38) % 1) < 0.2
    zlow = 0.95 - (np.floor((U + 0.03) / 0.2) % 2) * 0.12
    S.put(s, inside & (Z >= zlow) & (vb | hb) & (Dd > 0), D["iron"], 0.06)
    # gate leaves swung open against the passage sides, planks and straps
    for sg in (-1, 1):
        xa = sg * (pw - 0.01)
        s = S.sub(min(xa, xa - sg * 0.12), max(xa, xa - sg * 0.12), -0.05, GY1 - 0.1, 0.05, 1.7)
        plank = np.floor((s.Y + 0.05) / 0.14)
        S.put(s, np.ones(s.shape, bool), D["wood"], 0.1, jit=(hsh(plank * 3.1) - 0.5) * 0.18)
        K.box(S, min(xa, xa - sg * 0.14), max(xa, xa - sg * 0.14), -0.05, GY1 - 0.1, 0.5, 0.6, D["iron"], 0.04)
        K.box(S, min(xa, xa - sg * 0.14), max(xa, xa - sg * 0.14), -0.05, GY1 - 0.1, 1.2, 1.3, D["iron"], 0.04)
    # lanterns on the piers (glow) and arrow slits
    for lx in (-1.12, 1.12):
        K.box(S, lx - 0.07, lx + 0.07, GY0 - 0.12, GY0, 1.65, 1.74, D["iron"], 0.02)
        K.box(S, lx - 0.06, lx + 0.06, GY0 - 0.1, GY0 - 0.01, 1.74, 1.98, D["gold"], 0.03, glow=True)
        K.box(S, lx - 0.08, lx + 0.08, GY0 - 0.13, GY0 + 0.0, 1.98, 2.04, D["iron"], 0.02)
    for sx_ in (-0.55, 0.55):
        K.window(S, "-y", GY0, sx_, 2.45, 0.1, 0.4, wb, D["dark"], glow=False)
    # towers
    for i, tx in enumerate(TXS):
        round_tower(S, tx, 0.0, TR, 0.0, TZ, wa, wb, pa, pb, seed=5 + i)
        slit(S, tx, 0.0, TR, 1.4, -math.pi / 2 - 0.3, 0.5, D["dark"])
        slit(S, tx, 0.0, TR, 2.9, -math.pi / 2 + 0.3, 0.5, D["dark"])
        slit(S, tx, 0.0, TR, 3.5, -0.3, 0.5, D["dark"])
        slit(S, tx, 0.0, TR, 3.8, -math.pi / 2 + 0.2, 0.5, D["dark"])
    K.paint_roofs(S)
    for i, tx in enumerate(TXS):
        ztip = TZ - 0.12 + (TR + 0.32) * 1.9
        flag(S, tx, 0.0, ztip - 0.2, ztip + 0.7, D["red"] if i == 0 else D["blue"], D["iron"])
    banner(S, "-y", GY0 - 0.32, 0.0, 3.0, 0.5, 0.0 + 0.0001, D["red"], D["iron"]) if False else None
    banner(S, "-y", GY0 - 0.32, -2.9, 2.0, 0.4, 1.2, D["red"], D["iron"], trim=D["gold"]) if False else None
    # --- common house for scale: one storey, red tile -------------------------------------------------------------
    K.fill_under(S, 4.75, 6.95, -1.2, 1.2, 0.0, 5.0, cw, T=0.2, crack=M(c, "wall", -0.1))
    K.plinth(S, 4.65, 7.05, -1.3, 1.3, 0.3, cpa, cpb, cpb, seed=6)
    K.frame(S, "-y", -1.2, 4.75, 6.95, 0.3, 2.45, [4.75, 5.85, 6.95], [0.45, 2.35], ctim, peg=ctrim)
    K.frame(S, "+x", 6.95, -1.2, 1.2, 0.3, 2.45, [-1.2, 0.0, 1.2], [0.45, 2.35], ctim, peg=ctrim)
    K.door(S, "-y", -1.2, 5.3, 0.7, 1.7, ctrim, ctim, D["iron"], z0=0.3, step_mat=cpa)
    K.window(S, "-y", -1.2, 6.4, 1.35, 0.5, 0.75, ctim, D["glass"], sill_mat=cpa)
    K.window(S, "+x", 6.95, 0.0, 1.35, 0.5, 0.75, ctim, D["glass"], sill_mat=cpa)
    K.flower_box(S, "-y", -1.2, 6.4, 0.78, 0.7, ctrim, D["leaf"], D["fl"], seed=2)
    K.chimney(S, 6.1, 0.6, 0.5, 0.45, 3.0, 4.4, cpa, cpb, ctim)
    cobbles(S, -1.4, 1.4, -2.7, -0.7, D["cob"], z=0.07)
    cobbles(S, 3.2, 7.0, -2.7, -1.4, D["cob"], z=0.07)
    barrel(S, 4.2, -1.6, D["wood"], D["iron"], r=0.18, h=0.45)
    S.pools = [(-1.12, -1.1, 0.7), (1.12, -1.1, 0.7), (5.3, -1.7, 0.7), (6.4, -1.7, 0.6)]
    return S


BUILDERS = dict(castle=castle, throne=throne, temple=temple, guild=guild, market=market, gate=gate)
REFS = dict(castle=["Castle Example 2.jfif", "Castle Example 3.jfif"], throne=["Castle Example.jfif"],
            temple=["Temple Example.jfif"], guild=["Temple Example.jfif"], market=["Garden District.png"],
            gate=["Castle Example 3.jfif"])


# =====================================================================================================
# Render (same as the G3 stills: one camera, emissive voxels, optional glow layer and ground pools)
# =====================================================================================================
def render_still(name, ws=1.5):
    t0 = time.time()
    S = BUILDERS[name]()
    t1 = time.time()
    idx = np.where(S.occ.any((1, 2)))[0], np.where(S.occ.any((0, 2)))[0], np.where(S.occ.any((0, 1)))[0]
    lo = np.array([idx[0][0], idx[1][0], idx[2][0]]) * S.v + S.org
    hi = (np.array([idx[0][-1], idx[1][-1], idx[2][-1]]) + 1) * S.v + S.org
    sx, up = [], []
    for x in (lo[0], hi[0]):
        for y in (lo[1], hi[1]):
            for z in (lo[2], hi[2]):
                sx.append(32 * (x + y))
                up.append(16 * (y - x) + 39.19 * z)
    pools = getattr(S, "pools", None) or []
    for (px, py, r) in pools:
        sx += [32 * (px + py) - r * 56, 32 * (px + py) + r * 56]
        up += [16 * (py - px) - r * 28, 16 * (py - px) + r * 28]
    sxc = (min(sx) + max(sx)) / 2
    Wp = int((max(sx) - min(sx)) * ws) + 24
    Hp = int((max(up) - min(up)) * ws) + 24
    base = int(-min(up) * ws) + 12
    scene = C.reset()
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.filter_size = 0.6
    cam = C.camera(Wp, Hp, base, ss=1)
    big = max(Wp, Hp)
    cam.data.ortho_scale = big / (C.PX_PER_UNIT * ws)
    cam.data.shift_x = sxc * ws / big
    cam.data.shift_y = (Hp / 2.0 - base) / big
    ob = S.build_mesh("day", bpy)
    t2 = time.time()
    C.render(f"{OUT}/g5_{name}.png")
    t3 = time.time()
    bpy.data.objects.remove(ob)
    ng = int((S.occ & S.glow).sum())
    if pools:
        yy, xx = np.mgrid[0:Hp, 0:Wp].astype(np.float32)
        pl = np.zeros((Hp, Wp), np.float32)
        for (px, py, r) in pools:
            cx = Wp / 2 + (32 * (px + py) - sxc) * ws
            cy = Hp - base - 16 * (py - px) * ws
            rx, ry = r * 45.25 * ws, r * 22.6 * ws
            pl += np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) * 1.6)
        o = np.zeros((Hp, Wp, 4), np.float32)
        o[..., 0], o[..., 1], o[..., 2], o[..., 3] = 1.0, 0.70, 0.32, np.clip(pl, 0, 1) * 0.38
        C.save_rgba(o, f"{OUT}/g5_{name}_pool.png")
    if ng:
        S.build_mesh("glow", bpy, occ=S.occ & S.glow, emit=0.0, ao=False, colour_fn=K.glow_colour)
        C.render(f"{OUT}/g5_{name}_glow.png")
    print(f"saved g5_{name}: voxels {S.count()} glow {ng} grid {S.n} canvas {Wp}x{Hp} build {t1 - t0:.1f}s "
          f"render {t3 - t2:.1f}s Time total {time.time() - t0:.1f}s", flush=True)


def ld(n):
    return C.load_rgba(f"{OUT}/{n}.png")


def fit(img, mx=300):
    h, w = img.shape[:2]
    f = int(math.ceil(max(h, w) / mx))
    if f > 1:
        img = C.downsample(np.concatenate([img[..., :3], np.ones_like(img[..., :1])], -1), f)
    return img


def montage():
    names = [("castle", "A1 CASTLE KEEP"), ("throne", "A2 THRONE ROOM CUT-AWAY"), ("temple", "A3 TEMPLE"),
             ("guild", "A4 GUILD HALL"), ("market", "A5 MARKET SQUARE"), ("gate", "A6 CITY GATE")]
    panels = []
    for n, lab in names:
        b = AM.bbox_crop(ld(f"g5_{n}"))
        refs = [fit(C.load_rgba(REFDIR + r)) for r in REFS[n]]
        panels.append((lab, b, refs))
    for n, lab in (("temple", "A3 TEMPLE AT NIGHT"), ("gate", "A6 GATE AT NIGHT")):
        day, gl = ld(f"g5_{n}"), ld(f"g5_{n}_glow")
        pl = ld(f"g5_{n}_pool")
        nt = AM.night(day, gl, pl)
        panels.append((lab, AM.bbox_crop(nt), []))
    gap, lab_h, MAXW = 14, 20, 1600
    order = ["A1 CASTLE KEEP", "A3 TEMPLE", "A3 TEMPLE AT NIGHT", "A4 GUILD HALL", "A6 CITY GATE", "A6 GATE AT NIGHT",
             "A2 THRONE ROOM CUT-AWAY", "A5 MARKET SQUARE"]
    pm = {p[0].split(" 7")[0].split(" 8")[0]: p for p in panels}
    rects = []
    for key in order:
        lab, b, refs = next(p for p in panels if p[0].startswith(key))
        rects.append((lab, b))
        for k, rf in enumerate(refs):
            rects.append((f"{lab.split(' ')[0]} REF {k + 1}", rf))
    rows, cur, curw = [], [], gap
    for r in rects:
        w = r[1].shape[1] + gap
        if cur and curw + w > MAXW:
            rows.append(cur)
            cur, curw = [], gap
        cur.append(r)
        curw += w
    rows.append(cur)
    heights = [max(r[1].shape[0] for r in row) + lab_h + gap for row in rows]
    m = AM.blank(MAXW, sum(heights), (0.12, 0.11, 0.10))
    y = 0
    for row, hrow in zip(rows, heights):
        x = gap
        for lab, b in row:
            AM.text(m, lab, x, y + 4, 2)
            AM.paste(m, b, x, y + lab_h)
            x += b.shape[1] + gap
        y += hrow
    # trim unused height / width
    C.save_rgba(m, f"{OUT}/g5_landmarks.png")
    print("saved g5_landmarks", m.shape, [[p[0] for p in r] for r in rows], flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    opt = {a.split("=")[0].lstrip("-"): (a.split("=")[1] if "=" in a else "1") for a in argv}
    os.makedirs(OUT, exist_ok=True)
    if "still" in opt:
        for n in opt["still"].split(","):
            render_still(n)
    if "montage" in opt:
        montage()


if __name__ == "__main__":
    main()
