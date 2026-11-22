"""Kit v3 Garden District remodel of the terrain sheet (floors, stairs, ramps, ladders, hatches, cliffs and retaining
walls) and of the dock pieces of docks_farm (piers, piles, quays, rails, mooring posts). Same ids, footprints,
heights and anchors as kit v2; the pieces tile, so every surface repeats on whole-cell periods.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import kit3_props as PR  # noqa: E402
from kit3_props import m, planks, lathe, post, stone_mass, ball, beam_between, ring  # noqa: E402
from kit3_style import Vox, sub, put, erase, box, rot, hsh, GV  # noqa: E402

FAM = PR.FAM
LEVEL, STOREY = FAM.LEVEL, FAM.STOREY
FACE4 = FAM.FACE4


def _stag(s, n, off_rows=True, seed=0):
    """Cell grid of n cells per unit with staggered rows: (col id, row id, local u, local v in -.5..+.5)."""
    row = np.floor((s.Y + 0.5) * n)
    off = (row % 2) * 0.5 if off_rows else 0.0
    cu = (s.X + 0.5) * n + off
    col = np.floor(cu)
    u = cu - col - 0.5
    v = ((s.Y + 0.5) * n - row) - 0.5
    return col % (n if not off_rows else n), row, u, v


def floor_piece(kind, var):
    S = Vox(-0.5, 0.5, -0.5, 0.5, 0.1)
    s = sub(S, -0.5, 0.5, -0.5, 0.5, 0.0, 0.1)
    sd = 3 + var * 17
    X, Y, Z = s.X, s.Y, s.Z
    base = 0.07
    if kind in ("planks", "rough_planks"):
        n = 6 if kind == "planks" else 4
        bw = 1.0 / n
        b = np.floor((X + 0.5) / bw)
        fr = ((X + 0.5) / bw - b) * bw
        cut = np.floor((Y + 0.5 + hsh(b, sd) * 1.0) / (0.5 if kind == "planks" else 1.0))
        butt = np.abs(((Y + 0.5 + hsh(b, sd) * 1.0) % (0.5 if kind == "planks" else 1.0))) < 1.2 * GV
        seam = (fr < 1.3 * GV) | butt
        top = np.where(seam, base - 2 * GV, base + (hsh(b, cut, sd) - 0.5) * 0.008)
        nail = ((fr > 0.4 * bw) & (fr < 0.4 * bw + 1.5 * GV)) & (np.abs(((Y + 0.5) % 0.25) - 0.04) < 1.5 * GV) & (kind == "planks")
        nm = np.where(nail, m("iron"), m("wood") if kind == "planks" else m("log"))
        t = (hsh(b, cut, sd) - 0.5) * (0.16 if kind == "planks" else 0.26) - seam * 0.1 \
            + (hsh(np.floor(Y / 0.2), b, sd + 4) - 0.5) * 0.06
        put(S, s, Z <= top, nm, t, noise=0.025)
    elif kind in ("flagstone", "ashlar", "castle_pavers", "checker", "tile", "cobble"):
        n = {"flagstone": 3, "ashlar": 2, "castle_pavers": 4, "checker": 4, "tile": 5, "cobble": 7}[kind]
        stag = kind in ("flagstone", "castle_pavers", "cobble")
        col, row, u, v = _stag(s, n, stag, sd)
        gap = (np.abs(u) > 0.5 - (1.0 if kind != "cobble" else 2.2) * GV * n * 0.9) | \
              (np.abs(v) > 0.5 - (1.0 if kind != "cobble" else 2.2) * GV * n * 0.9)
        hv = hsh(col * 1.7 + row * 3.1, sd)
        if kind == "cobble":
            dome = np.sqrt(np.clip(1 - (u * u + v * v) * 3.4, 0, 1))
            top = np.where(gap, 0.034, 0.046 + 0.032 * dome + (hv - 0.5) * 0.008)
            nm = np.where(gap, m("mortar"), m("stonel") if False else np.where(hv > 0.5, m("stone"), m("stoned")))
            t = np.where(gap, -0.05, (hv - 0.5) * 0.24 + 0.05 * dome)
        else:
            top = np.where(gap, base - 2 * GV, base + (hv - 0.5) * 0.01 * (kind in ("flagstone", "ashlar")))
            if kind == "checker":
                nm = np.where((col + row) % 2 == 0, m("cream"), m("coal"))
                t = np.where(gap, -0.1, (hv - 0.5) * 0.06)
                nm = np.where(gap, m("mortar"), nm)
            elif kind == "tile":
                nm = np.where(gap, m("mortar"), np.where(hv > 0.5, m("clay"), m("brick")))
                t = np.where(gap, -0.05, (hv - 0.5) * 0.18)
            elif kind == "castle_pavers":
                nm = np.where(gap, m("mortar"), np.where(hv > 0.5, m("stonel"), m("stoned")))
                t = np.where(gap, -0.06, (hv - 0.5) * 0.16)
            elif kind == "ashlar":
                nm = np.where(gap, m("mortar"), np.where(hv > 0.5, m("stonel"), m("stone")))
                t = np.where(gap, -0.06, (hv - 0.5) * 0.14)
            else:
                nm = np.where(gap, m("mortar"), np.where(hv > 0.5, m("stone"), m("stoned")))
                t = np.where(gap, -0.06, (hv - 0.5) * 0.2)
        put(S, s, Z <= top, nm, t, noise=0.02)
    else:  # earth / rushes
        nz = hsh(np.floor(X / 0.04), np.floor(Y / 0.04), sd)
        peb = hsh(np.floor(X / 0.09), np.floor(Y / 0.09), sd + 2) > 0.93
        top = base + (nz - 0.5) * 0.014 + peb * 0.012
        put(S, s, Z <= top, np.where(peb, m("stone"), m("dirt")), (nz - 0.5) * 0.2, noise=0.04)
        if kind == "rushes":
            r = sub(S, -0.5, 0.5, -0.5, 0.5, base - 0.02, base + 0.05)
            sx = np.floor((r.X + r.Y * 0.4) / GV)
            st = hsh(sx, np.floor(r.Y / 0.1) + sd) > 0.5
            ln = hsh(np.floor(r.Y / 0.1), sd + 5)
            put(S, r, st & (r.Z < base + 0.012 + 0.03 * ln), np.where(hsh(sx, 3) > 0.5, m("straw"), m("hay")), (hsh(sx, 4) - 0.5) * 0.2)
    return S


def stairs_piece(mat, part):
    """Interior straight stair cell (a third of a storey), climbing toward +Y; front (low end) at -Y."""
    rise = STOREY / 3
    S = Vox(-0.5, 0.5, -0.5, 0.5, rise + 0.1)
    sd = 1 + "bmt".index(part[0])
    for k in range(4):
        z1 = rise * (k + 1) / 4
        y0 = -0.5 + k * 0.25
        if mat == "stone":
            s = sub(S, -0.42, 0.42, y0 - 0.025, 0.5, 0, z1)
            nose = (s.Y < y0) & (s.Z > z1 - 0.06)
            body = (s.Y >= y0) | nose
            tread = s.Z > z1 - 1.5 * GV
            jb = np.floor((s.X + 0.42) / 0.28)
            jline = ((s.X + 0.42) / 0.28 % 1 < 0.05) & ~tread & (s.Y < y0 + 0.02) & (s.Z > z1 - 0.17)
            put(S, s, body & ~jline, np.where(tread, m("stonel"), np.where(hsh(jb, k + sd) > 0.5, m("stone"), m("stoned"))),
                (hsh(jb, k, sd) - 0.5) * 0.18 + np.where(tread, 0.04, -0.06 * (s.Z < z1 - 0.1)), noise=0.025)
        else:
            s = sub(S, -0.42, 0.42, y0 - 0.025, 0.5, 0, z1)
            nose = (s.Y < y0) & (s.Z > z1 - 0.05)
            tread = s.Z > z1 - 0.045
            bi = np.floor((s.X + 0.42) / 0.14)
            put(S, s, (s.Y >= y0) | nose, np.where(tread, m("wood"), m("woodd")),
                np.where(tread, (hsh(bi, k, sd) - 0.5) * 0.16 - ((((s.X + 0.42) / 0.14) % 1) < 0.07) * 0.18, (hsh(bi, k + 3) - 0.5) * 0.1), noise=0.02)
    if mat != "stone":
        for x in (-0.44, 0.44):
            s = sub(S, x - 0.04, x + 0.04, -0.5, 0.5, 0, rise + 0.1)
            put(S, s, s.Z <= (s.Y + 0.5) * rise + 0.1, m("woodd"), (hsh(np.floor(s.Y / 0.1), 2) - 0.5) * 0.12)
            for k in range(4):
                box(S, x - 0.045, x + 0.045, -0.5 + k * 0.25 + 0.1, -0.5 + k * 0.25 + 0.115, rise * (k + 1) / 4 - 0.02, rise * (k + 1) / 4 + 0.0, m("iron"), tone=0.04)
    return S


def ramp_piece(mat, stepped):
    S = Vox(-0.5, 0.5, -0.5, 0.5, LEVEL + 0.1)
    s = sub(S, -0.5, 0.5, -0.5, 0.5, 0, LEVEL)
    f = s.Y + 0.5
    X, Y, Z = s.X, s.Y, s.Z
    if stepped:
        k = np.floor(f / 0.25)
        top = (k + 1) * 0.25 * LEVEL
    else:
        top = f * LEVEL + 0.012
    if mat in ("cobble", "stone"):
        if stepped:
            blk = np.floor((X + 0.5) / 0.25)
            hv = hsh(blk, k)
            edge = ((f % 0.25) < 0.02) | (((X + 0.5) / 0.25 % 1) < 0.04)
            tread = Z > top - 2 * GV
            nm = np.where(edge & ~tread, m("mortar"), np.where(tread, m("stonel"), np.where(hv > 0.5, m("stone"), m("stoned"))))
            t = (hv - 0.5) * 0.16 + np.where(tread, 0.04, 0.0)
            top = top + 0.0
        else:
            n = 7
            col, row, u, v = _stag(s, n, True, 1)
            gap = (np.abs(u) > 0.5 - 2.2 * GV * n * 0.9) | (np.abs(v) > 0.5 - 2.2 * GV * n * 0.9)
            hv = hsh(col * 1.9, row * 0.77)
            dome = np.sqrt(np.clip(1 - (u * u + v * v) * 3.4, 0, 1))
            top = top - np.where(gap, 0.01, -0.006 * dome)
            nm = np.where(gap, m("mortar"), np.where(hv > 0.5, m("stone"), m("stoned")))
            t = np.where(gap, -0.05, (hv - 0.5) * 0.24 + 0.04 * dome)
    elif mat == "timber":
        bi = np.floor((X + 0.5) / 0.125)
        seam = ((X + 0.5) / 0.125 % 1) < 0.1
        nm = np.where(seam, m("woodd"), m("wood"))
        t = (hsh(bi, k) - 0.5) * 0.16 if stepped else (hsh(bi) - 0.5) * 0.16
        top = top - seam * 0.012
        if stepped:
            nm = np.where((f % 0.25) < 0.02, m("woodd"), nm)
    else:
        hv = hsh(np.floor(X / 0.04), np.floor(Y / 0.04))
        rut = np.abs(((X + 0.5) % 0.5) - 0.25) < 0.04
        top = top - rut * 0.012 + (hv - 0.5) * 0.012
        nm = np.where(hv > 0.92, m("stone"), m("dirt"))
        t = (hv - 0.5) * 0.2 - rut * 0.05
    put(S, s, Z <= top, nm, t, noise=0.02)
    if mat == "timber":
        for xx in (-0.5, 0.5):
            pass
    return S


def ladder():
    S = Vox(-0.4, 0.4, -0.25, 0.05, STOREY + 0.2)
    for x in (-0.2, 0.2):
        post(S, x, -0.15, 0.0, STOREY + 0.1, 0.028, "wood", seed=int(x * 8))
    for k in range(9):
        z = 0.2 + k * 0.24
        box(S, -0.25, 0.25, -0.17, -0.13, z, z + 0.03, m("woodd"), tone=lambda s: (hsh(np.floor(s.X / 0.1)) - 0.5) * 0.1)
    for z in (0.55, 1.6):
        box(S, -0.235, -0.165, -0.2, -0.1, z, z + 0.03, m("iron"), tone=0.03)
        box(S, 0.165, 0.235, -0.2, -0.1, z, z + 0.03, m("iron"), tone=0.03)
    return S


def trapdoor(opened):
    S = Vox(-0.5, 0.5, -0.5, 0.5, 0.8)
    box(S, -0.38, 0.38, -0.38, 0.38, 0.0, 0.03, m("woodd"), tone=0.0)
    if opened:
        box(S, -0.32, 0.32, -0.32, 0.32, 0.0, 0.03, m("section"), tone=0.0) if False else None
        box(S, -0.32, 0.32, -0.32, 0.32, 0.0, 0.025, m("coal"), tone=0.0)
        planks(S, -0.32, 0.32, 0.3, 0.35, 0.025, 0.68, "wood", run="z", pw=0.1, seed=3)
        box(S, -0.32, 0.32, 0.285, 0.3, 0.03, 0.66, m("woodd"), tone=0.0)
        box(S, -0.3, 0.3, 0.35, 0.37, 0.1, 0.16, m("iron"), tone=0.03)
        box(S, -0.3, 0.3, 0.35, 0.37, 0.5, 0.56, m("iron"), tone=0.03)
    else:
        planks(S, -0.32, 0.32, -0.32, 0.32, 0.0, 0.07, "wood", run="x", pw=0.107, seed=2)
        for x in (-0.22, 0.22):
            box(S, x - 0.02, x + 0.02, -0.3, 0.3, 0.07, 0.085, m("woodd"), tone=0.0)
        for y in (-0.26, 0.26):
            box(S, -0.3, 0.3, y - 0.014, y + 0.014, 0.07, 0.082, m("iron"), tone=0.03)
        ring(S, 0, -0.18, 0.082, 0.04, 0.008, "xy", "iron", tone=0.04)
    return S


# --- cliffs and retaining walls ---------------------------------------------------------------------------------
def _cliff_surface(kind, U, Z):
    """Per-voxel front bulge (>= 0, toward -Y), material index and tone of a cliff face at U along it, Z up."""
    if kind == "retaining":
        rowh = LEVEL / 5.0
        r = np.floor(Z / rowh)
        uu = U + (r % 2) * (1.0 / 6)
        bi = np.floor(uu / (1.0 / 3))
        jz = (Z - r * rowh) < 1.6 * GV
        ju = ((uu / (1.0 / 3)) % 1) * (1.0 / 3) < 1.6 * GV
        mort = jz | ju
        h = hsh(r, bi, 3)
        cap = Z > LEVEL - 0.05
        bul = np.where(cap, 0.05, np.where(mort, 0.0, 0.012 + 0.012 * h))
        nm = np.where(cap, m("stonel"), np.where(mort, m("mortar"), np.where(h > 0.5, m("stone"), m("stoned"))))
        t = np.where(cap, (h - 0.5) * 0.1 + 0.04, np.where(mort, -0.05, (h - 0.5) * 0.18 - 0.04 * np.clip(((Z - r * rowh) / rowh), 0, 1)))
        return bul, nm, t
    if kind == "rock":
        rowh = 0.2
        r = np.floor(Z / rowh)
        uu = U / 0.23 + hsh(r, 9) * 0.6
        bi = np.floor(uu)
        h = hsh(r, bi, 2)
        lu = uu - bi - 0.5
        lv = (Z / rowh - r) - 0.5
        dome = np.sqrt(np.clip(1 - (lu * lu + lv * lv) * 2.6, 0, 1))
        bul = 0.1 * h * (0.3 + 0.7 * dome) * 0.9 + 0.025 * dome
        crack = ((np.abs(lu) > 0.46) | (np.abs(lv) > 0.46))
        nm = np.where(crack, m("coal"), np.where(h > 0.66, m("stonel"), np.where(h > 0.33, m("stone"), m("stoned"))))
        t = np.where(crack, 0.0, (hsh(bi, r, 5) - 0.5) * 0.18 + 0.05 * dome)
        return np.where(crack, 0.0, bul), nm, t
    st = np.floor(Z / 0.12)
    h = hsh(st, np.floor(U / 0.17), 4)
    stone = hsh(np.floor(U / 0.3), np.floor(Z / 0.25), 6) > 0.9
    bul = 0.07 * hsh(np.floor(U / 0.1), np.floor(Z / 0.1), 4) * 0.8 + 0.01 * np.sin(U * 9 + st)
    nm = np.where(stone, m("stone"), np.where(hsh(st, 2) > 0.6, m("clay"), m("dirt")))
    t = np.where(stone, (h - 0.5) * 0.2, (hsh(st * 1.3 + np.floor(U / 0.1), 7) - 0.5) * 0.2 - 0.04 * ((Z / 0.12) % 1 < 0.1))
    return bul, nm, t


def _cliff(S, s, solid_fn, kind, U):
    bul, nm, t = _cliff_surface(kind, U, s.Z)
    solid = solid_fn(bul)
    top_grass = (kind == "earth") & (s.Z > LEVEL - 2.5 * GV)
    nm = np.where(top_grass, m("foliage2"), nm)
    t = np.where(top_grass, (hsh(np.floor(s.X / 0.03), 3) - 0.5) * 0.2, t)
    put(S, s, solid, nm, t, noise=0.025)


def cliff_face(kind):
    S = Vox(-0.5, 0.5, -0.15, 0.3, LEVEL + 0.1)
    s = sub(S, -0.5, 0.5, -0.15, 0.3, 0, LEVEL)
    _cliff(S, s, lambda b: s.Y >= -b, kind, s.X)
    return S


def cliff_corner(kind, outer):
    S = Vox(-0.4, 0.4, -0.4, 0.4, LEVEL + 0.1)
    s = sub(S, -0.35, 0.35, -0.35, 0.35, 0, LEVEL)
    if outer:
        _cliff(S, s, lambda b: (s.Y >= -b) & (s.X <= b), kind, s.X - s.Y)
    else:
        _cliff(S, s, lambda b: (s.Y >= -b) | (s.X <= b), kind, s.X - s.Y)
    return S


def cliff_lip():
    S = Vox(-0.5, 0.5, -0.2, 0.25, 0.2)
    s = sub(S, -0.5, 0.5, -0.2, 0.25, 0, 0.12)
    tuft = hsh(np.floor(s.X / GV * 0.5), 3) * 0.1
    put(S, s, (s.Y >= -0.06 - tuft) & (s.Z < 0.03 + (s.Y > -0.02) * GV * 1.5 + 0.02 * hsh(np.floor(s.X / 0.03), 5)),
        np.array([m("foliage1"), m("foliage2"), m("foliage3")])[(hsh(np.floor(s.X / 0.02), np.floor(s.Y / 0.02)) * 3).astype(int) % 3],
        (hsh(np.floor(s.X / 0.03), 2) - 0.5) * 0.2, noise=0.05)
    return S


# --- docks -----------------------------------------------------------------------------------------------------
def pier_deck(var):
    S = Vox(-0.5, 0.5, -0.5, 0.5, 0.5)
    for x in (-0.38, 0.38):
        for y in ((-0.38, 0.38) if var == 1 else (0.0,)):
            lathe(S, x, y, 0.0, 0.46, lambda Z: 0.075 + 0.006 * np.sin(Z * 20), "log",
                  lambda s, r, a: (hsh(np.floor(a * 2.5), 4) - 0.5) * 0.18)
    s = sub(S, -0.5, 0.5, -0.5, 0.5, 0.28, 0.36)
    bw = 0.125
    b = np.floor((s.Y + 0.5) / bw)
    fr = ((s.Y + 0.5) / bw - b) * bw
    seam = fr < 1.4 * GV
    cut = np.floor((s.X + 0.5 + hsh(b, var) * 1.0) / 1.0)
    put(S, s, ~seam | (s.Z < 0.31), m("wood"), (hsh(b, cut, var * 5) - 0.5) * 0.2 - seam * 0.12
        + (hsh(np.floor(s.X / 0.2), b, 2) - 0.5) * 0.06, noise=0.03)
    for x in (-0.38, 0.38):
        box(S, x - 0.012, x + 0.012, -0.5, 0.5, 0.36, 0.375, m("iron"), tone=0.04) if False else None
    for yy in (-0.44, 0.44):
        box(S, -0.5, 0.5, yy - 0.04, yy + 0.04, 0.34, 0.385, m("woodd"), tone=lambda s: (hsh(np.floor(s.X / 0.2)) - 0.5) * 0.12)
    return S


def mooring_post():
    S = Vox(-0.3, 0.3, -0.3, 0.3, 0.8)
    lathe(S, 0, 0, 0.0, 0.58, lambda Z: 0.115 + 0.03 * (Z > 0.5) - 0.01 * (Z > 0.56), "log",
          lambda s, r, a: (hsh(np.floor(a * 2.5), 5) - 0.5) * 0.18 + 0.05 * (s.Z > 0.57))
    lathe(S, 0, 0, 0.58, 0.62, lambda Z: 0.1, "woodd", 0.0)
    lathe(S, 0, 0, 0.12, 0.34, lambda Z: 0.15, "rope", lambda s, r, a: (hsh(np.floor(s.Z / 0.025), 2) - 0.5) * 0.2 + 0.04 * np.sin(a * 6 + s.Z * 40),
          mask=lambda s, r, a: r > 0.1)
    ring(S, 0, 0, 0.27, 0.13, 0.008, "xy", "iron", tone=0.0) if False else None
    return S


def pile_edge():
    S = Vox(-0.5, 0.5, -0.15, 0.1, 0.5)
    for x in (-0.33, 0.0, 0.33):
        lathe(S, x, -0.05, 0.0, 0.42, lambda Z: 0.08, "log", lambda s, r, a: (hsh(np.floor(a * 2.5), int(abs(x) * 10)) - 0.5) * 0.18,
              rmax=0.1)
    box(S, -0.5, 0.5, -0.14, -0.07, 0.24, 0.32, m("woodd"), tone=lambda s: (hsh(np.floor(s.X / 0.2)) - 0.5) * 0.12)
    for x in (-0.33, 0.0, 0.33):
        box(S, x - 0.014, x + 0.014, -0.15, -0.14, 0.26, 0.3, m("iron"), tone=0.04)
    return S


def pit_rail():
    S = Vox(-0.5, 0.5, -0.1, 0.1, 1.2)
    for z in (0.45, 0.9):
        planks(S, -0.5, 0.5, -0.025, 0.025, z, z + 0.08, "wood", run="x", pw=0.08, seed=int(z * 7))
    post(S, 0, 0, 0.0, 1.0, 0.04, "woodd", seed=2)
    return S


def pit_post():
    S = Vox(-0.15, 0.15, -0.15, 0.15, 1.2)
    post(S, 0, 0, 0.0, 1.05, 0.04, "woodd", seed=5)
    return S


def quay_face():
    S = cliff_face("retaining")
    return S


def builder(sheet, pid):
    f = pid[-1] if pid.endswith(("_L", "_R")) else None
    base = pid[:-2] if f else pid
    if sheet == "terrain":
        if pid.startswith("floor_"):
            k, v = pid[6:].rsplit("_", 1)
            return lambda: floor_piece(k, int(v))
        for mt in ("stone", "wood"):
            for part in ("bottom", "mid", "top"):
                for sf, face in (("S", 0), ("E", 1), ("N", 2), ("W", 3)):
                    if pid == f"stairs_{mt}_{part}_{sf}":
                        return lambda mt=mt, part=part, face=face: rot(stairs_piece(mt, part), face)
        for mt in ("cobble", "dirt"):
            for sf, face in (("S", 0), ("E", 1), ("N", 2), ("W", 3)):
                if pid == f"ramp_{mt}_{sf}":
                    return lambda mt=mt, face=face: rot(ramp_piece(mt, False), face)
        for mt in ("stone", "timber"):
            for sf, face in (("S", 0), ("E", 1), ("N", 2), ("W", 3)):
                if pid == f"steps_{mt}_{sf}":
                    return lambda mt=mt, face=face: rot(ramp_piece(mt, True), face)
        if base == "ladder":
            return (lambda: rot(ladder(), 1)) if f == "R" else ladder
        if pid == "trapdoor_closed":
            return lambda: trapdoor(False)
        if pid == "trapdoor_open":
            return lambda: trapdoor(True)
        for kind in ("earth", "rock", "retaining"):
            if base == f"cliff_{kind}":
                return (lambda: rot(cliff_face(kind), 1)) if f == "R" else (lambda: cliff_face(kind))
            if pid == f"cliff_{kind}_outer":
                return lambda: cliff_corner(kind, True)
            if pid == f"cliff_{kind}_inner":
                return lambda: cliff_corner(kind, False)
        if base == "cliff_earth_lip":
            return (lambda: rot(cliff_lip(), 1)) if f == "R" else cliff_lip
        return None
    # docks_farm
    import kit3_old as OLD
    if pid in OLD.FARM:
        return OLD.FARM[pid]
    one = {"pile_edge": pile_edge, "pit_rail": pit_rail, "quay_edge": quay_face}
    if base in one:
        fn = one[base]
        return (lambda: rot(fn(), 1)) if f == "R" else fn
    cell = {"mooring_post": mooring_post, "pier_deck_1": lambda: pier_deck(1), "pier_deck_2": lambda: pier_deck(2),
            "pit_rail_post": pit_post, "quay_corner_outer": lambda: cliff_corner("retaining", True),
            "quay_corner_inner": lambda: cliff_corner("retaining", False)}
    return cell.get(pid)
