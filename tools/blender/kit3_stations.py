"""Kit v3 trade stations (A 2.0): forge, anvil, smelter, carpenter bench. Plan: docs/plans/station_art.md.

Sheet `stations`; frames as the furniture sheet: built facing -Y (S); multi-cell pieces extend toward +X / +Y from
the origin cell centre. Footprints (owner, 2026-12-05): forge 2x2, anvil 1x1 (beside it, the hero stands at it),
smelter 2x2, benches 2x1. Look: reference_art/stations/ (dark weathered stone and wood, fire the only bright accent).

    blender -b --python tools/blender/kit3_render.py -- stations <out_dir> --samples=16 --only=forge
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import kit3_style as ST  # noqa: E402
from kit3_style import Vox, sub, put, erase, box, hsh, rot, GV  # noqa: E402

PAL = {
    "slab": "#6b4a3a", "stone_warm": "#8a5836", "stone_a": "#4a3c33", "stone_b": "#5a4638", "stone_c": "#382d27", "mortar": "#241f1c", "soot": "#1d1a18",
    "flag_a": "#4d433a", "flag_b": "#3b322b", "dirt": "#33291f", "ash": "#2a2522",
    "brick_a": "#80503a", "brick_b": "#683f2e", "brick_hot": "#d0662a",
    "iron": "#2c2d30", "iron_hi": "#4b4c52", "anvil": "#2f2d2e", "anvil_hi": "#4a423e", "iron_rust": "#5b3a2a",
    "ember_core": "#ffb43a", "ember": "#ff7a1c", "ember_red": "#c8300e",
    "wood_a": "#45342a", "wood_b": "#33261d", "wood_c": "#58443a", "plank": "#6a4a32", "plank_lt": "#86603f",
    "shaving": "#b98a58", "cloth": "#5a3a28", "rope": "#a08a58", "steel": "#8a9098", "grip": "#3c2a1c",
}
_MIDX = {}


def mt(name):
    if name not in _MIDX:
        c = ST.hexrgb(PAL[name])
        ST.TONES.append(np.stack([c, c, c]))
        _MIDX[name] = len(ST.TONES) - 1
    return _MIDX[name]


def masonry(S, x0, x1, y0, y1, z0, z1, mats=("stone_a", "stone_b", "stone_c"), rowh=0.1, bw=0.19, seed=1, keep=None):
    """Courses of blocks with dark recessed mortar lines; `keep(X, Y, Z)` trims the volume to a shape."""
    s = sub(S, x0, x1, y0, y1, z0, z1)
    if s is None:
        return None
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    row = np.floor(Z / rowh)
    u = X + Y                                   # runs along whichever face is seen
    off = (hsh(row, seed) * bw)
    col = np.floor((u + off) / bw)
    fz = (Z / rowh) - row
    fu = ((u + off) / bw) - col
    mortar = (fz < 0.14) | (fu < 0.07)
    h = hsh(row, col, seed + 3)
    mat = np.where(h < 0.34, mt(mats[0]), np.where(h < 0.68, mt(mats[1]), mt(mats[2])))
    mat = np.where(mortar, mt("mortar"), mat)
    mask = np.ones(X.shape, bool) if keep is None else keep(X, Y, Z)
    put(S, s, mask, mat, np.where(mortar, 0.0, (h - 0.5) * 0.16), noise=0.05)
    return s


def flags(S, x0, x1, y0, y1, seed=2, z=0.045):
    """Cracked flagstone patch with a ragged edge, soot and debris."""
    s = sub(S, x0, x1, y0, y1, 0.0, z)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    d = np.maximum(np.abs(X - cx) / ((x1 - x0) / 2), np.abs(Y - cy) / ((y1 - y0) / 2))
    edge = 0.96 - hsh(np.floor(X / 0.07), np.floor(Y / 0.07), seed) * 0.1
    gx, gy = np.floor((X + 0.31 * np.floor(Y / 0.36)) / 0.36), np.floor(Y / 0.36)
    h = hsh(gx, gy, seed + 1)
    crack = (np.abs(((X + 0.31 * gy * 0.36) % 0.36)) < 0.012) | (np.abs(Y % 0.36) < 0.012)
    mat = np.where(h > 0.5, mt("flag_a"), mt("flag_b"))
    mat = np.where(crack, mt("soot"), mat)
    zz = 0.03 + (h - 0.5) * 0.025
    put(S, s, (d < edge) & (Z <= zz), mat, (h - 0.5) * 0.14, noise=0.05)


def debris(S, x0, x1, y0, y1, n, mats, seed=5, z=0.04, sz=0.025):
    for i in range(n):
        x = x0 + hsh(i, seed) * (x1 - x0)
        y = y0 + hsh(i, seed + 7) * (y1 - y0)
        k = hsh(i, seed + 13)
        box(S, x, x + sz * (0.7 + k), y, y + sz * (0.7 + 0.8 * hsh(i, 3)), z, z + sz * (0.6 + k),
            mt(mats[i % len(mats)]), noise=0.05)


def glowing_coals(S, x0, x1, y0, y1, z, hgt=0.07):
    s = sub(S, x0, x1, y0, y1, z, z + hgt + 0.03)
    if s is None:
        return
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    r = np.hypot((X - cx) / ((x1 - x0) / 2), (Y - cy) / ((y1 - y0) / 2))
    n = hsh(np.floor(X / 0.035), np.floor(Y / 0.035))
    top = z + hgt * np.clip(1.0 - r * r, 0, 1) + 0.025 * n
    mk = (r < 1.0) & (Z <= top)
    mat = np.where((r < 0.45) & (n > 0.3), mt("ember_core"), np.where(r < 0.8, mt("ember"), mt("ember_red")))
    put(S, s, mk, mat, 0.05, glow=True, noise=0.05)


# ---------------------------------------------------------------------------------------------------------------
# Dimensions below were read off reference_art/stations/blacksmith/*.jpg on a 3x3 iso lattice (grid overlay,
# docs/plans/station_art.md): forge 2x2 incl. the front ledge, chimney about 3.3 units tall, stump 0.85 across.
# Forge pieces are built facing +X (the hearth on the +X face, as the reference), width along Y.

def blocks(S, x0, x1, y0, y1, z0, z1, mats, bw=0.2, rowh=0.1, seed=1, keep=None, joint=0.03, soot=None, warm=None, depth=None):
    """Chunky cut-stone: every block its own tone, thin dark recessed joints on all faces."""
    s = sub(S, x0, x1, y0, y1, z0, z1)
    if s is None:
        return None
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    rowh0 = rowh
    row0 = np.floor(Z / rowh0)
    rowh = rowh0 * (0.93 + 0.14 * hsh(np.floor(row0 / 2), seed + 3))      # courses of slightly different height
    row = np.floor(Z / rowh)
    bwr = bw * (0.82 + 0.36 * hsh(row, seed + 2))                         # stones of different lengths per course
    off = hsh(row, seed) * bwr
    cx, cy = np.floor((X + off) / bwr), np.floor((Y + off * 0.7) / bwr)
    fx, fy, fz = ((X + off) / bwr) % 1.0, ((Y + off * 0.7) / bwr) % 1.0, (Z / rowh) % 1.0
    bw = bwr
    jt = joint / bw
    mortar = (fx < jt) | (fy < jt) | ((fz < joint / rowh) & (Z < z1 - 0.045))   # (never a mortar top face)
    h = hsh(cx, cy, row, seed + 5)
    k = len(mats)
    mat = np.choose(np.minimum((h * k).astype(int), k - 1), [mt(m) for m in mats])
    mat = np.where(mortar, mt("mortar"), mat)
    mask = np.ones(X.shape, bool) if keep is None else keep(X, Y, Z)
    # chipped corners: voxels at a block's corner go missing now and then (worn, broken stone)
    ed = ((fx < jt * 2.2) | (fx > 1 - jt * 2.2)).astype(int) + ((fy < jt * 2.2) | (fy > 1 - jt * 2.2)).astype(int)         + ((fz < joint / rowh * 2.2) | (fz > 1 - joint / rowh * 2.2)).astype(int)
    mask = mask & ~((ed >= 3) & (hsh(np.floor(X / 0.03), np.floor(Y / 0.03), np.floor(Z / 0.03)) > 0.7))   # rounded stone corners
    # cracks: a thin diagonal fissure runs through some stones
    diag = ((fx * 1.3 + fz * 0.9 + hsh(cx, cy, row, seed + 17) * 3.0) % 1.0)
    crack = (np.abs(diag - 0.5) < 0.012) & (hsh(cx, cy, row, seed + 19) > 0.94) & ~mortar & (fx > 0.15) & (fx < 0.85)
    mask_crack = crack
    # relief: joints sit back from the face, every block stands out by its own small amount
    d = np.minimum.reduce([x1 - X, Y - y0, z1 - Z]) if depth is None else depth(X, Y, Z)
    inset = np.where(mortar, 0.05, 0.0) + np.floor(hsh(cx, cy, row, seed + 11) * 3.0) * 0.016
    mask = mask & ~(d < inset) & ~(mask_crack & (d < inset + 0.02))
    tone = np.where(mortar, -0.02, (h - 0.5) * 0.28 - np.where(mask_crack, 0.15, 0.0))
    if soot is not None:
        tone = tone - soot(X, Y, Z)
    if warm is not None:                                  # firelight: stones near the coals glow orange-brown
        wx, wy, wz, wr = warm
        w = np.clip(1.0 - np.sqrt((X - wx) ** 2 + (Y - wy) ** 2 + (Z - wz) ** 2) / wr, 0, 1)
        use = (w * 1.3 > hsh(np.floor(X / 0.05), np.floor(Y / 0.05), np.floor(Z / 0.05))) & ~mortar
        mat = np.where(use, mt("stone_warm"), mat)
        tone = np.where(use, tone + 0.12 * w, tone)
    put(S, s, mask, mat, tone, noise=0.07)
    return s


def molten(S, s, mask, cx, cy, seed=3):
    """Swirling molten metal: bright cores, orange flows, dark crust patches (glowing voxels)."""
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    a = np.arctan2(Y - cy, X - cx) + 3.0 * np.hypot(X - cx, Y - cy)
    n = 0.5 + 0.5 * np.sin(a * 2.0 + hsh(np.floor(X / 0.08), np.floor(Y / 0.08), seed) * 2.0)
    m = np.where(n > 0.78, mt("ember_core"), np.where(n > 0.3, mt("ember"), mt("ember_red")))
    put(S, s, mask, m, 0.1, glow=True, noise=0.06)


def coal_heap(S, x0, x1, y0, y1, z, hgt, n, seed, dark=0.0):
    """A mound of glowing coal lumps (each its own little cube, hot ones brighter)."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    n = int(min(n * 5, 5000))
    for i in range(n):
        u, v = hsh(i, seed) * 2 - 1, hsh(i, seed + 9) * 2 - 1
        if u * u + v * v > 1:
            continue
        top = z + hgt * (1 - (u * u + v * v)) ** 0.7 * (0.55 + 0.45 * hsh(i, 5))
        sz = 0.007 + 0.009 * hsh(i, seed + 3)
        x, y = cx + u * (x1 - x0) / 2, cy + v * (y1 - y0) / 2
        k = hsh(i, seed + 1)
        k = k * (1.0 - dark)
        m = mt("ember_core") if (k > 0.55 and top > z + hgt * 0.35) else (mt("ember") if k > 0.25 else (mt("ember_red") if k > dark * 0.9 else mt("soot")))
        box(S, x - sz, x + sz, y - sz, y + sz, z, top + sz, m, tone=0.04, glow=True, noise=0.05)
    box(S, x0 + (x1 - x0) * 0.2, x1 - (x1 - x0) * 0.2, y0 + (y1 - y0) * 0.2, y1 - (y1 - y0) * 0.2, z, z + 0.05, mt("ember_red"), glow=True)


def forge_body(S):
    St = ("stone_a", "stone_b", "stone_c", "stone_a")
    # hearth block (stone) and the front ledge
    soot = lambda X, Y, Z: (0.09 + 0.1 * (hsh(np.floor(Y / 0.07), 3) > 0.62)) * np.clip((Z - 0.7) / 1.2, 0, 1) * np.exp(-((Y - 1.35) / 0.9) ** 2)
    warm = (1.6, 1.35, 0.9, 0.85)
    blocks(S, 0.0, 1.5, 0.15, 2.15, 0.0, 1.35, St, bw=0.24, rowh=0.12, seed=11, soot=soot, warm=warm)
    blocks(S, 1.5, 1.98, 0.15, 2.15, 0.0, 0.66, St, bw=0.22, rowh=0.12, seed=12, warm=warm)
    box(S, 1.46, 2.02, 0.12, 2.18, 0.66, 0.75, mt("slab"), tone=lambda s: (hsh(np.floor(s.Y / 0.25), 4) - 0.5) * 0.16 + 0.35 * np.exp(-((s.Y - 1.35) / 0.5) ** 2) * np.exp(-((s.X - 1.5) / 0.5) ** 2))
    # shoulders and the tapering flue, a square cap on top

    def flue(X, Y, Z):
        t = np.clip((Z - 1.65) / 1.0, 0, 1)
        h = 0.4 - 0.1 * t
        cap = Z > 2.64
        h = np.where(cap, 0.34, h)
        hole = (Z > 2.7) & (np.abs(X - 0.55) < h - 0.11) & (np.abs(Y - 1.3) < h - 0.11)
        return (np.abs(X - 0.55) < h) & (np.abs(Y - 1.3) < h) & ~hole
    blocks(S, -0.1, 1.62, 0.5, 2.1, 1.35, 2.15, St, bw=0.24, rowh=0.12, seed=13, soot=lambda X, Y, Z: 0.04 + 0.03 * (Z - 1.35),
           keep=lambda X, Y, Z: (X < np.minimum(1.42, 1.62 - 0.74 * np.clip((Z - 1.35) / 0.8, 0, 1))) & (Y > 0.5 + 0.1 * np.clip((Z - 1.35) / 0.8, 0, 1)) & (Y < 2.1 - 0.14 * np.clip((Z - 1.35) / 0.8, 0, 1)))
    blocks(S, 0.0, 1.1, 0.6, 1.9, 1.65, 2.78, ("stone_c", "stone_c", "stone_a"), bw=0.23, rowh=0.115, seed=14, keep=flue, soot=lambda X, Y, Z: 0.05 + 0.06 * np.clip((Z - 1.95) / 1.1, 0, 1))
    # arched hearth opening cut into the +X face, brick lining hot
    s = sub(S, 0.8, 1.52, 0.86, 1.84, 0.66, 1.8)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    arch = (np.abs(Y - 1.35) < 0.46) & ((Z < 1.2) | (np.hypot((Y - 1.35) / 0.46, (Z - 1.2) / 0.4) < 1.0))
    erase(S, s, arch & (X > 0.8))
    lin = arch & (X >= 0.8) & (X < 0.9)
    blk = hsh(np.floor(Y / 0.07), np.floor(Z / 0.055))
    put(S, s, lin, np.where(blk > 0.3, mt("brick_hot"), mt("brick_hot")), 0.45, glow=True, noise=0.05)
    # arch ring (dressed voussoirs), keystone, iron straps
    s = sub(S, 1.46, 1.58, 0.78, 1.92, 0.66, 1.9)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    q = np.hypot((Y - 1.35) / 0.46, (Z - 1.2) / 0.4)
    ring = ((np.abs(Y - 1.35) < 0.56) & (Z < 1.2) & (np.abs(Y - 1.35) > 0.46)) | ((Z >= 1.2) & (q > 1.0) & (q < 1.3))
    seg = hsh(np.floor(np.arctan2(Z - 1.2, Y - 1.35) * 5))
    put(S, s, ring, np.where(seg > 0.5, mt("stone_b"), mt("brick_b")), (seg - 0.5) * 0.2, noise=0.05)
    box(S, 1.52, 1.62, 1.28, 1.42, 1.62, 1.8, mt("brick_a"), tone=0.1)               # keystone
    for y in (0.35, 2.05):
        box(S, 1.44, 1.5, y - 0.04, y + 0.04, 0.0, 1.3, mt("iron"))                  # corner straps
        box(S, 1.44, 1.5, y - 0.05, y + 0.05, 0.58, 0.64, mt("iron_hi"))
    for y in (0.35, 2.05):                                                            # rivets on the straps
        for zz in (0.14, 0.34, 0.8, 1.05, 1.24):
            box(S, 1.5, 1.53, y - 0.012, y + 0.012, zz - 0.012, zz + 0.012, mt("iron_hi"))
    for k in range(6):                                                                # ingots stacked on the ledge corner
        box(S, 1.62 + 0.02 * (k % 2), 1.86 + 0.02 * (k % 2), 0.28 + 0.0, 0.42, 0.75 + 0.04 * k, 0.79 + 0.04 * k, mt("steel"), tone=0.05 * k)
    box(S, 1.0, 1.9, 1.3, 1.34, 0.86, 0.9, mt("ember"), glow=True)                    # an iron bar heating in the coals
    box(S, 1.9, 2.05, 1.3, 1.34, 0.86, 0.9, mt("iron_hi"))
    for y in (1.9, 2.0):                                                              # tongs hanging on the rail
        box(S, 0.98, 1.02, y, y + 0.025, 0.82, 1.22, mt("iron"))
    # ash door under the ledge (front face, dark arch, glow behind bars)
    s = sub(S, 1.97, 2.03, 0.9, 1.8, 0.02, 0.6)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    door = (np.abs(Y - 1.35) < 0.24) & ((Z < 0.34) | (np.hypot((Y - 1.35) / 0.24, (Z - 0.34) / 0.2) < 1.0))
    put(S, s, door, mt("soot"), noise=0.03)
    bars = door & (((Y - 1.35 + 0.24) % 0.1) < 0.025)
    put(S, s, door & ~bars & (Z < 0.5), mt("soot"), 0.0)
    put(S, s, door & ~bars & (Z < 0.3) & (hsh(np.floor(Y / 0.04), np.floor(Z / 0.04)) > 0.55), mt("ember_red"), 0.0, glow=True)
    put(S, s, bars, mt("iron"), 0.0)
    # chimney vent grate
    box(S, 0.05, 0.12, 1.1, 1.5, 2.35, 2.65, mt("iron"))
    # coals filling the hearth bed, glowing
    coal_heap(S, 0.95, 1.5, 0.98, 1.72, 0.7, 0.38, 520, 3)
    coal_heap(S, 1.5, 1.95, 1.05, 1.65, 0.75, 0.05, 70, 4)
    # tool rail on the right flank with hammer head and tongs
    box(S, 0.9, 1.6, 2.2, 2.26, 0.72, 0.78, mt("wood_a"))
    box(S, 0.9, 0.96, 2.14, 2.2, 0.0, 0.78, mt("wood_b"))
    box(S, 1.54, 1.6, 2.14, 2.2, 0.0, 0.78, mt("wood_b"))
    box(S, 1.0, 1.28, 2.22, 2.3, 0.78, 0.84, mt("iron"))
    box(S, 1.0, 1.14, 2.17, 2.34, 0.78, 0.94, mt("iron_hi"))
    box(S, 1.3, 1.5, 2.23, 2.26, 0.78, 0.81, mt("grip"))


def forge():
    """2x2 stone forge (+ ledge) facing +X: chimney stack with an arched glowing hearth and an ash door."""
    S = Vox(-0.3, 2.3, -0.1, 2.6, 3.5)
    forge_body(S)
    return S


def anvil_body(S, cx, cy):
    """Anvil on a log stump, long axis along Y with the horn to +Y, the face toward the forge."""
    s = sub(S, cx - 0.56, cx + 0.56, cy - 0.56, cy + 0.56, 0.0, 0.54)
    X, Y, Z = np.broadcast_arrays(s.X - cx, s.Y - cy, s.Z)
    r = np.hypot(X, Y)
    ang = np.arctan2(Y, X)
    rr = 0.5 + 0.012 * np.sin(ang * 9) * np.sin(Z * 11 + 1.0) + (hsh(np.floor(Z / 0.05), np.floor(ang * 6)) - 0.5) * 0.025
    bark = r > rr - 0.035
    ring = np.abs(((r * 9) % 1.0) - 0.5) < 0.07
    crack = (np.abs(np.sin(ang * 9)) < 0.05) & (r < rr - 0.05) & (Z > 0.44)
    furrow = np.sin(ang * 11 + np.sin(Z * 7) * 1.5) > 0.7
    mat = np.where(bark, np.where(furrow, mt("wood_b"), mt("wood_a")), np.where(ring | crack, mt("wood_c"), mt("wood_a")))
    put(S, s, (r < rr) & (Z < 0.5 + 0.015 * np.sin(ang * 5)), mat, (hsh(np.floor(ang * 16), np.floor(Z / 0.04)) - 0.5) * 0.24, noise=0.06)
    z = 0.5
    SC = 1.2
    # one continuous cast shape: foot, concave waist, flared face, a long tapering horn curving up to a point, a stepped tail
    s = sub(S, cx - 0.24 * SC, cx + 0.24 * SC, cy - 0.46 * SC, cy + 0.98 * SC, z, z + 0.52)
    X, Y, Z = np.broadcast_arrays(s.X - cx, s.Y - cy, s.Z - z)
    X, Y = X / SC, Y / SC
    foot = (Z < 0.07) & (np.abs(X) < 0.2) & (np.abs(Y) < 0.23)
    t = np.clip((Z - 0.07) / 0.15, 0, 1)
    waist = (Z >= 0.07) & (Z < 0.19) & (np.abs(X) < 0.15 - 0.07 * np.sin(t * math.pi)) & (np.abs(Y) < 0.2 - 0.05 * np.sin(t * math.pi))
    f = np.clip((Z - 0.17) / 0.1, 0, 1)
    hw = 0.09 + 0.11 * f * f * (3 - 2 * f)
    k = np.clip((Y - 0.3) / 0.65, 0, 1)
    top_z = 0.36 + 0.06 * k * k - 0.05 * k                       # horn rises slightly to its tip
    body = (Z >= 0.18) & (Z < top_z) & (Y > -0.36) & (Y < 0.3) & (np.abs(X) < hw)
    tail = (Z >= 0.18) & (Z < 0.3) & (Y <= -0.3) & (Y > -0.44) & (np.abs(X) < 0.13)       # stepped tail with hardy hole
    zc = 0.27 + 0.05 * k * k
    hh = 0.1 * (1 - k) + 0.008
    horn = (Y >= 0.3) & (((X / np.maximum(hw * (1 - k) ** 0.9, 0.012)) ** 2 + ((Z - zc) / hh) ** 2) < 1.0)
    shape = foot | waist | body | tail | horn
    face = (Z > top_z - 0.03) & (np.abs(Y) < 0.3)
    mat = np.where(face, mt("anvil_hi"), np.where(hsh(np.floor(Y / 0.05), np.floor(Z / 0.05)) > 0.7, mt("iron_hi"), mt("anvil")))
    put(S, s, shape & ~((np.abs(X) < 0.035) & (np.abs(Y + 0.12) < 0.035) & (Z > 0.3)), mat,
        (hsh(np.floor(X / 0.02), np.floor(Y / 0.04), np.floor(Z / 0.02)) - 0.5) * 0.2 + np.where(face, 0.06, 0.0), noise=0.05)


def anvil():
    """1x1 anvil on a stump, hero stands at its face (+X side)."""
    S = Vox(-0.6, 0.6, -0.6, 1.0, 1.2)
    anvil_body(S, 0.0, 0.0)
    return S


def forge_set():
    """Forge with the anvil beside it, as arranged in the reference (preview only)."""
    S = Vox(-0.3, 3.2, -0.1, 3.7, 3.5)
    forge_body(S)
    anvil_body(S, 2.2, 2.55)
    return S


def smelter():
    """2x2 round-cornered brick furnace around a crucible of molten metal, tongs leaning out the front."""
    S = Vox(-0.8, 2.4, -0.8, 2.0, 1.3)
    cx = cy = 0.4

    def sq(X, Y, n=2.4):
        rc = 0.45                                         # rounded square: offsets of it keep one wall thickness all round
        qx, qy = np.abs(X - cx) - (0.96 - rc), np.abs(Y - cy) - (0.96 - rc)
        return 0.96 + np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rc
    Br = ("brick_a", "brick_b", "stone_c", "brick_a")

    def ring(X, Y, Z):
        d = sq(X, Y)
        outer = 0.96 - 0.03 * np.clip((Z - 0.4) / 0.15, 0, 1)
        inner = 0.78 - 0.1 * np.clip((Z - 0.5) / 0.1, 0, 1)
        zcap = 0.64 - 0.26 * np.clip(((X - cx) - (Y - cy) - 0.3) / 0.45, 0, 1)
        return (((d < outer) & (d > inner)) | ((Z < 0.2) & (d < outer))) & (Z < zcap)
    blocks(S, -0.6, 1.6, -0.6, 1.6, 0.0, 0.64, Br, bw=0.4, rowh=0.1, seed=31, keep=ring,
           depth=lambda X, Y, Z: np.full(X.shape, 9.0), warm=(0.5, 0.5, 0.6, 0.9),
           soot=lambda X, Y, Z: 0.04 * np.clip((Z - 0.3) / 0.4, 0, 1) - 0.12 * ((Z > 0.54) & (sq(X, Y) > 0.7)) + 0.1 * (sq(X, Y) < 0.8))
    s = sub(S, -0.6, 1.6, -0.6, 1.6, 0.54, 0.64)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    erase(S, s, (hsh(np.floor(X / 0.12), np.floor(Y / 0.12)) > 0.78) & (Z > 0.58))
    coal_heap(S, -0.2, 1.2, -0.2, 1.2, 0.18, 0.3, 1000, 6, dark=0.4)
    s = sub(S, -0.1, 1.1, -0.1, 1.1, 0.2, 0.88)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    r = np.hypot(X - cx - 0.1, Y - cy + 0.12)
    t = np.clip((Z - 0.22) / 0.56, 0, 1)
    R = 0.16 + 0.22 * np.sin(t * 1.2)
    put(S, s, ((r < R) & (r > R - 0.05)) | ((Z < 0.26) & (r < 0.3)), mt("iron"), 0.0, noise=0.05)
    molten(S, s, (r < R - 0.05) & (np.abs(Z - 0.7) < 0.03), cx + 0.1, cy - 0.12)
    put(S, s, (np.abs(r - R) < 0.03) & (Z > 0.72) & (Z < 0.8), mt("iron_hi"), 0.05)
    box(S, cx + 0.4, cx + 0.56, cy - 0.21, cy - 0.03, 0.68, 0.78, mt("iron"))

    def rod(p0, p1, th):
        for t in np.linspace(0, 1, 160):
            c = [p0[i] + (p1[i] - p0[i]) * t for i in range(3)]
            box(S, c[0] - th, c[0] + th, c[1] - th, c[1] + th, c[2] - th, c[2] + th, mt("iron"))
    rod((cx + 0.5, cy - 0.02, 0.74), (cx + 1.75, cy + 0.45, 0.04), 0.016)
    rod((cx + 0.5, cy + 0.05, 0.74), (cx + 1.78, cy + 0.62, 0.04), 0.016)
    s = sub(S, -0.6, 1.6, -0.6, 1.6, 0.0, 0.6)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    d = sq(X, Y)
    for zb in (0.12, 0.42):                                                           # two iron hoops with rivets
        band = (np.abs(Z - zb) < 0.035) & (d < 0.95) & (d > 0.915)
        put(S, s, band, mt("iron"), (hsh(np.floor(X / 0.12), np.floor(Y / 0.12)) - 0.5) * 0.1, noise=0.04)
        riv = band & (hsh(np.floor(X / 0.09), np.floor(Y / 0.09), 5) > 0.7) & (np.abs(Z - zb) < 0.015)
        put(S, s, riv, mt("iron_hi"), 0.1)
    rod((cx - 0.2, cy - 0.98, 0.04), (cx - 0.55, cy - 0.35, 0.68), 0.014)            # skimmer leaning on the rim
    box(S, cx - 0.62, cx - 0.5, cy - 0.4, cy - 0.3, 0.76, 0.82, mt("iron"))
    for k in range(3):                                                          # a few spilled ingots by the foot
        box(S, cx + 0.9 + 0.1 * k, cx + 1.0 + 0.1 * k, cy - 0.75, cy - 0.65, 0.0, 0.05, mt("steel"), tone=0.04 * k)
    return S


def wood_box(S, x0, x1, y0, y1, z0, z1, axis, seed=1, mats=("wood_a", "wood_c", "wood_b"), board=0.1, groove=True, round_edges=True):
    """A piece of timber: boards of different shades, carved grain grooves along its length, worn rounded edges."""
    s = sub(S, x0, x1, y0, y1, z0, z1)
    if s is None:
        return
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    a, b = {"x": (Y, Z), "y": (X, Z), "z": (X, Y)}[axis]
    along = {"x": X, "y": Y, "z": Z}[axis]
    sel = np.minimum(np.floor(hsh(np.floor(a / board), seed) * len(mats)).astype(int), len(mats) - 1)
    mat = np.choose(sel, [mt(m) for m in mats])
    ring = np.sin(a * 55 + np.sin(along * 6 + hsh(np.floor(a / board), seed + 2) * 6) * 1.4 + b * 9)
    tone = ring * 0.22 + (hsh(np.floor(a / 0.035), seed + 4) - 0.5) * 0.3 + (hsh(np.floor(a / board), seed) - 0.5) * 0.25
    knot = hsh(np.floor(a / 0.1), np.floor(along / 0.35), seed + 6) > 0.96
    tone = tone - np.where(knot, 0.35, 0.0)
    d = np.minimum.reduce([X - x0, x1 - X, Y - y0, y1 - Y, Z - z0, z1 - Z])
    mask = np.ones(X.shape, bool)
    if groove:                                                   # grain lines cut a voxel deep, longer cracks now and then
        gl = (np.sin(a * 140 + hsh(np.floor(a / 0.07), seed + 8) * 6.28) > 0.93) & (hsh(np.floor(along / 0.25), np.floor(a / 0.02), seed) > 0.5)
        mask &= ~(gl & (d < 0.032))
    if round_edges:                                              # worn corners: chamfer where two faces meet
        near = ((X - x0 < 0.03).astype(int) + (x1 - X < 0.03) + (Y - y0 < 0.03) + (y1 - Y < 0.03) + (Z - z0 < 0.03) + (z1 - Z < 0.03))
        mask &= ~(near >= 3)
    put(S, s, mask, mat, tone, noise=0.06)


def saw_v2(S, cx, y, z0, w=0.1, h=0.4, toothed=True):
    """Hand saw hung by its handle: a wooden handle with a hole at the top, a thin steel blade below it that narrows to
    the tip, a dark spine and a row of chunky teeth along the +X edge."""
    s = sub(S, cx - w - 0.05, cx + w + 0.05, y, y + 0.06, z0, z0 + h)
    X, Y, Z = np.broadcast_arrays(s.X - cx, s.Y - y, s.Z - z0)
    blade_top = h * 0.7
    t = np.clip(Z / blade_top, 0, 1)                      # 0 at the tip (bottom), 1 at the heel
    half = w * (0.55 + 0.45 * t)
    front = Y < 0.034                                     # one voxel thick, on the visible face
    blade = (Z < blade_top) & (np.abs(X) < half) & front
    tooth = (np.abs(X) >= half - 0.034) & (np.abs(X) < half + 0.034) & (X > 0) & (((Z / 0.06) % 1.0) < 0.55) & (Z < blade_top - 0.02) & front
    put(S, s, blade & ~((X > half - 0.034) & (((Z / 0.06) % 1.0) >= 0.55)), mt("steel"), (hsh(np.floor(X / 0.03), np.floor(Z / 0.03)) - 0.5) * 0.25, noise=0.04)
    put(S, s, tooth, mt("steel"), 0.12)
    put(S, s, blade & (X < -half + 0.034), mt("iron"), 0.0)                  # spine
    hdl = (Z >= blade_top - 0.02) & (np.abs(X) < 0.07 - 0.02 * np.clip((Z - blade_top) / (h - blade_top), 0, 1)) & (Y < 0.06)
    hole = (np.abs(X) < 0.03) & (np.abs(Z - (h - 0.1)) < 0.045)
    put(S, s, hdl & ~hole, mt("wood_c"), (hsh(np.floor(Z / 0.02)) - 0.5) * 0.3 - 0.1)
    put(S, s, (np.abs(Z - blade_top) < 0.02) & (np.abs(X) < 0.075) & (Y < 0.05), mt("iron_hi"), 0.0)   # ferrule


def saw(S, cx, y, z0, w=0.1, h=0.34, toothed=True):
    """Hand saw hanging on the rack: a thin tapered steel blade with a row of teeth and a wooden handle."""
    s = sub(S, cx - w, cx + w, y, y + 0.032, z0, z0 + h)
    X, Y, Z = np.broadcast_arrays(s.X - cx, s.Y, s.Z - z0)
    blade = (Z > 0.09) & (np.abs(X) < w * (1.0 - 0.45 * np.clip((0.2 - Z) / 0.2, 0, 1)))
    teeth = ((np.abs(X) / 0.028) % 1.0) < (1.0 - np.clip((Z - 0.09) / 0.045, 0, 1))
    put(S, s, blade & (Z > 0.135) | (blade & teeth & (Z <= 0.135)), mt("steel"), (hsh(np.floor(X / 0.03), np.floor(Z / 0.03)) - 0.5) * 0.2, noise=0.04)
    hdl = (Z < 0.095) & (np.abs(X) < 0.045)
    put(S, s, hdl & ~((np.abs(X) < 0.015) & (Z > 0.03) & (Z < 0.07)), mt("grip"), (hsh(np.floor(Z / 0.02)) - 0.5) * 0.3)
    put(S, s, (np.abs(Z - 0.095) < 0.012) & (np.abs(X) < 0.05), mt("iron"), 0.0)


def wood_grain(s, axis):
    """Tone of real wood: long streaks along the grain, each board its own shade, now and then a dark knot."""
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    a, b = {"x": (Y, Z), "y": (X, Z), "z": (X, Y)}[axis]
    along = {"x": X, "y": Y, "z": Z}[axis]
    streak = np.sin(a * 95 + hsh(np.floor(a / 0.05), 9) * 6.28) * 0.5 + np.sin(a * 41 + b * 7) * 0.25
    board = hsh(np.floor(a / 0.12), np.floor(along / 0.9)) - 0.5
    knot = hsh(np.floor(a / 0.09), np.floor(along / 0.3), 5) > 0.965
    return streak * 0.2 + board * 0.3 - np.where(knot, 0.32, 0.0)


def carpenter_bench():
    """2x1 carpenter bench: thick plank top and legs with carved grain, vice, saw rack, tools, shavings, plank store."""
    S = Vox(-0.7, 1.7, -0.7, 0.6, 1.7)
    for n, x in enumerate((-0.38, 1.38)):                                  # legs
        for m_, y in enumerate((-0.28, 0.28)):
            wood_box(S, x - 0.17, x + 0.17, y - 0.15, y + 0.15, 0.0, 0.84, "z", seed=10 + n * 2 + m_)
    for n, y in enumerate((-0.28, 0.28)):                                  # stretchers, low and high, with pegs
        wood_box(S, -0.38, 1.38, y - 0.035, y + 0.035, 0.2, 0.28, "x", seed=20 + n)
        wood_box(S, -0.38, 1.38, y - 0.035, y + 0.035, 0.62, 0.7, "x", seed=22 + n)
    for x in (-0.38, 1.38):
        wood_box(S, x - 0.035, x + 0.035, -0.28, 0.28, 0.2, 0.28, "y", seed=26)
        for y in (-0.28, 0.28):
            for zz in (0.24, 0.66):
                box(S, x - 0.11 if y < 0 else x + 0.04, x + 0.04 if y < 0 else x + 0.11, y - 0.03, y + 0.03, zz - 0.02, zz + 0.02, mt("iron"))
    wood_box(S, -0.36, 1.36, -0.27, 0.27, 0.28, 0.32, "x", seed=30)       # lower shelf
    for i in range(9):                                                      # plank store
        wood_box(S, -0.2 + i * 0.01, 0.78 - i * 0.015, -0.2, 0.17, 0.31 + i * 0.045, 0.355 + i * 0.045, "x", seed=40 + i,
                 mats=("plank", "plank_lt", "wood_c"), board=0.07)
    box(S, 0.8, 1.26, -0.2, 0.22, 0.31, 0.58, mt("cloth"), tone=lambda s: (hsh(np.floor(s.X / 0.04), np.floor(s.Z / 0.04)) - 0.5) * 0.3)
    # top: boards with their own height, grain grooves, gaps and nail heads
    for n in range(8):
        y0 = -0.46 + n * 0.115
        wood_box(S, -0.55 + 0.012 * (n % 3), 1.55 - 0.012 * ((n + 1) % 3), y0 + 0.006, y0 + 0.113, 0.84, 0.96 - 0.012 * (n % 3), "x", seed=60 + n, board=0.3,
                 mats=("wood_c", "wood_a", "plank"))
    for n in range(8):
        for xx in (-0.45, 1.45):
            box(S, xx - 0.012, xx + 0.012, -0.46 + n * 0.115 + 0.05, -0.46 + n * 0.115 + 0.07, 0.94 - 0.012 * (n % 3), 0.97 - 0.012 * (n % 3), mt("iron"))
    # vice at the front left: jaw timber, iron jaws, screw and a long handle
    wood_box(S, -0.52, -0.06, -0.58, -0.38, 0.7, 0.98, "x", seed=80, board=0.3)
    box(S, -0.48, -0.1, -0.62, -0.58, 0.74, 0.94, mt("iron"))
    box(S, -0.34, -0.24, -0.66, -0.62, 0.8, 0.9, mt("iron_hi"))
    box(S, -0.32, -0.26, -0.67, -0.58, 0.45, 0.8, mt("grip"))
    box(S, -0.44, -0.16, -0.62, -0.58, 0.5, 0.54, mt("iron"))
    # tool rack at the back: carved uprights and rail, saws with teeth, chisels, a square
    for x in (0.2, 1.05):
        wood_box(S, x - 0.05, x + 0.05, 0.26, 0.35, 0.96, 1.52, "z", seed=90)
    wood_box(S, 0.15, 1.1, 0.25, 0.36, 1.4, 1.52, "x", seed=92)
    saw_v2(S, 0.46, 0.22, 0.9, w=0.12, h=0.62)
    saw_v2(S, 0.82, 0.22, 0.9, w=0.12, h=0.62)
    # on the bench: hammer, hand saw, chisels, rope coil, plane, mallet, shavings
    box(S, -0.05, 0.27, -0.1, -0.04, 0.96, 1.0, mt("grip"))
    box(S, 0.2, 0.36, -0.15, 0.0, 0.96, 1.07, mt("iron_hi"))
    box(S, -0.2, 0.3, 0.05, 0.08, 0.96, 0.975, mt("steel"))
    for i in range(4):
        box(S, 0.44 + i * 0.05, 0.48 + i * 0.05, -0.2, 0.0, 0.96, 0.99, mt("steel"))
        box(S, 0.44 + i * 0.05, 0.48 + i * 0.05, -0.34, -0.2, 0.96, 1.0, mt("grip"))
    s = sub(S, 0.6, 0.95, 0.0, 0.3, 0.96, 1.08)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    rr = np.hypot(X - 0.78, Y - 0.15)
    put(S, s, (rr < 0.14) & (rr > 0.06) & (((Z * 38) % 2) < 1.4) & (Z < 1.07 - 0.2 * rr), mt("rope"), (hsh(np.floor(X / 0.02), np.floor(Y / 0.02)) - 0.5) * 0.3)
    wood_box(S, 1.0, 1.4, -0.16, -0.02, 0.96, 1.03, "x", seed=95, board=0.2, groove=False)     # plane: wood body, iron sole, knob
    box(S, 1.0, 1.4, -0.16, -0.02, 0.96, 0.985, mt("iron"))
    box(S, 1.12, 1.2, -0.12, -0.06, 1.03, 1.1, mt("grip"))
    box(S, 1.2, 1.3, -0.2, 0.0, 1.0, 1.04, mt("steel"))
    wood_box(S, 0.45, 0.66, 0.12, 0.24, 0.96, 1.05, "x", seed=97, board=0.2)                     # mallet head and handle
    box(S, 0.66, 0.9, 0.16, 0.2, 0.98, 1.02, mt("grip"))
    for x0, x1 in ((-0.1, 0.5), (0.6, 1.2)):                                          # two drawers under the top, iron pulls
        wood_box(S, x0, x1, -0.4, -0.34, 0.64, 0.8, "x", seed=110 + int(x0 * 10), board=0.12)
        box(S, (x0 + x1) / 2 - 0.07, (x0 + x1) / 2 + 0.07, -0.43, -0.39, 0.7, 0.73, mt("iron"))
        box(S, (x0 + x1) / 2 - 0.07, (x0 + x1) / 2 - 0.05, -0.41, -0.39, 0.69, 0.74, mt("iron_hi"))
        box(S, (x0 + x1) / 2 + 0.05, (x0 + x1) / 2 + 0.07, -0.41, -0.39, 0.69, 0.74, mt("iron_hi"))
    box(S, 1.1, 1.47, 0.08, 0.13, 0.96, 1.01, mt("iron"))                              # carpenter's square
    box(S, 1.41, 1.45, -0.02, 0.12, 0.96, 1.0, mt("iron"))
    wood_box(S, 0.1, 0.3, 0.12, 0.26, 0.96, 1.01, "x", seed=120, board=0.1, groove=False)  # nail box with nails
    for i in range(7):
        box(S, 0.12 + i * 0.025, 0.13 + i * 0.025, 0.14, 0.15, 1.01, 1.06 + 0.01 * (i % 3), mt("steel"))
    wood_box(S, -0.5, -0.3, 0.06, 0.2, 0.96, 1.0, "x", seed=121, groove=False)        # offcut on the end
    wood_box(S, 1.5, 1.7, -0.5, -0.38, 0.0, 0.1, "x", seed=122)                       # scrap on the floor
    box(S, 0.0, 0.55, -0.32, -0.22, 0.96, 0.975, mt("steel"))                         # a hand saw lying on the top, teeth along one edge
    for k in range(10):
        box(S, 0.02 + k * 0.05, 0.05 + k * 0.05, -0.34, -0.32, 0.96, 0.99, mt("steel"))
    box(S, -0.1, 0.0, -0.34, -0.2, 0.96, 1.0, mt("grip"))
    box(S, 0.62, 0.84, 0.28, 0.42, 0.96, 1.0, mt("iron"))                              # iron clamp
    box(S, 0.62, 0.66, 0.28, 0.4, 1.0, 1.08, mt("iron"))
    box(S, 0.78, 0.82, 0.28, 0.4, 1.0, 1.08, mt("iron"))
    box(S, 0.64, 0.8, 0.32, 0.36, 1.08, 1.11, mt("iron_hi"))
    debris(S, 0.0, 1.4, -0.34, 0.12, 60, ("shaving", "plank_lt"), seed=21, z=0.96, sz=0.026)
    return S


def rotc(S, k):
    """Turn k x 90 deg about the centre of the scene's x/y extent (so the piece stays inside its own frame)."""
    from kit3_style import GV
    cx0 = float(S.org[0]) + S.n[0] * GV / 2
    cy0 = float(S.org[1]) + S.n[1] * GV / 2
    rot(S, k)
    cx1 = float(S.org[0]) + S.n[0] * GV / 2
    cy1 = float(S.org[1]) + S.n[1] * GV / 2
    S.org = S.org + np.array((round((cx0 - cx1) / GV) * GV, round((cy0 - cy1) / GV) * GV, 0.0))
    S.i0 = np.round(S.org / GV).astype(int)
    return S


def shrink(S, f, p):
    """Shrink the finished scene by integer factors f=(fx,fy,fz) about the point p (voxel size stays the same, so the
    piece gets coarser): each block of voxels becomes one, keeping the first occupied voxel's material."""
    from kit3_style import GV
    ip = np.round(np.array(p) / GV).astype(int)
    pad_lo, pad_hi = [], []
    for a in range(3):
        rel = int(S.i0[a]) - int(ip[a])
        lo = (-rel) % f[a]
        n = S.n[a] + lo
        hi = (-n) % f[a]
        pad_lo.append(lo)
        pad_hi.append(hi)
    pw = [(pad_lo[a], pad_hi[a]) for a in range(3)]
    occ = np.pad(S.occ, pw)
    out = {}
    nx, ny, nz = (occ.shape[a] // f[a] for a in range(3))
    def blocks_(arr):
        a = np.pad(arr, pw).reshape(nx, f[0], ny, f[1], nz, f[2])
        return a.transpose(0, 2, 4, 1, 3, 5).reshape(nx, ny, nz, -1)
    ob = blocks_(S.occ)
    idx = ob.argmax(-1)
    for name in ("mat", "jit", "glow"):
        b = blocks_(getattr(S, name))
        setattr(S, name, np.ascontiguousarray(np.take_along_axis(b, idx[..., None], -1)[..., 0]))
    S.occ = np.ascontiguousarray(ob.any(-1))
    S.glow &= S.occ
    i0 = [int(ip[a]) + (int(S.i0[a]) - pad_lo[a] - int(ip[a])) // f[a] for a in range(3)]
    S.i0 = np.array(i0)
    S.org = S.i0 * GV
    S.n = S.occ.shape
    return S


def forge21():
    return shrink(forge(), (2, 1, 1), (2.0, 0.0, 0.0))


def smelter11():
    return shrink(smelter(), (2, 2, 1), (0.4, 0.4, 0.0))


SHEETS = ("stations",)
_C = {}


def pieces(sheet):
    if sheet not in _C:
        _C[sheet] = [
            ("forge", forge21 if os.environ.get("KIT3_SMALL") == "1" else forge, {"kind": "cell", "cells": [2, 1] if os.environ.get("KIT3_SMALL") == "1" else [2, 2], "facing": "E", "lit": True}),
            ("anvil", anvil, {"kind": "cell", "cells": [1, 1], "facing": "E"}),
            ("forge_set", forge_set, {"kind": "cell", "cells": [3, 3], "facing": "E", "lit": True}),
            ("smelter", smelter11 if os.environ.get("KIT3_SMALL") == "1" else smelter, {"kind": "cell", "cells": [1, 1] if os.environ.get("KIT3_SMALL") == "1" else [2, 2], "facing": "S", "lit": True}),
            ("carpenter_bench", carpenter_bench, {"kind": "cell", "cells": [2, 1], "facing": "S"}),
            ("carpenter_bench_E", lambda: rot(carpenter_bench(), 1), {"kind": "cell", "cells": [1, 2], "facing": "E"}),
        ] if sheet == "stations" else []
        if sheet == "stations":
            import kit3_stations2 as K2
            for pid, fn, cells, lit, rk in K2.PIECES2:
                f = (lambda fn=fn, rk=rk: rot(fn(), rk)) if rk else fn
                _C[sheet].append((pid, f, {"kind": "cell", "cells": cells, "facing": "E", **({"lit": True} if lit else {})}))
        if sheet == "stations" and os.environ.get("KIT3_FACINGS") == "1":
            base = [q for q in _C[sheet] if q[0] != "carpenter_bench"]
            for pid, f, meta in base:
                if pid == "carpenter_bench_E":
                    pid = "carpenter_bench"
                for k, F in ((1, "N"), (2, "W"), (3, "S")):
                    m = dict(meta)
                    m["facing"] = F
                    if k % 2:
                        m["cells"] = [meta["cells"][1], meta["cells"][0]]
                    _C[sheet].append((pid + "_" + F, (lambda f=f, k=k: rotc(f(), k)), m))
    return _C[sheet]


def has(sheet):
    return sheet in SHEETS


def builder(sheet, pid):
    return {p[0]: p[1] for p in pieces(sheet)}.get(pid) if sheet in SHEETS else None
