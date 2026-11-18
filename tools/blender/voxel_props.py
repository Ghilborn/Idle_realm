"""Voxel props (sized against the hero, 1.75 tall; a tile is 1 unit; centre of the tile
at the origin): outdoor and town pieces. Each builder adds its shapes to the scene.

    OUTDOOR: name -> builder()
"""
import math

import bpy
import mathutils

import common as C
import voxel_buildings as B

V3 = mathutils.Vector
_m = {}
COLS = {
    "iron": [(0.0, "#2a2a2e"), (1.0, "#4a4a50")], "bronze": [(0.0, "#5a3e1a"), (1.0, "#9a7030")],
    "straw": [(0.0, "#8a7036"), (1.0, "#c0a050")], "soil": [(0.0, "#2a1e14"), (1.0, "#3e2c1c")],
    "leaf": [(0.0, "#1e3214"), (1.0, "#3a5a22")], "canvas": [(0.0, "#a89a7a"), (1.0, "#cabd9c")],
    "rope": [(0.0, "#6a5634"), (1.0, "#8e7650")], "water": [(0.0, "#1a3040"), (1.0, "#2e5068")],
    "moss": [(0.0, "#2a3a1c"), (1.0, "#46582c")], "copper": [(0.0, "#6a3a18"), (1.0, "#c07838")],
    "dark": [(0.0, "#0c0a08"), (1.0, "#16120e")], "bone": [(0.0, "#a89c84"), (1.0, "#d0c4a8")],
    "red": [(0.0, "#6a1c1c"), (1.0, "#9a2a2a")], "gold": [(0.0, "#8a6a1e"), (1.0, "#d8b040")],
}


def mat(name):
    if name in ("glow", "flame"):
        key = name
        if key not in _m:
            m, nt, bsdf = C._nodes(key)
            col = (1.0, 0.55, 0.15, 1.0) if name == "flame" else (0.45, 0.75, 1.0, 1.0)
            bsdf.inputs["Base Color"].default_value = col
            bsdf.inputs["Emission Color"].default_value = col
            bsdf.inputs["Emission Strength"].default_value = 8.0
            _m[key] = m
        return _m[key]
    if name in COLS:
        if name not in _m:
            _m[name] = C.noise_material("p_" + name, COLS[name], scale=9.0, bump=0.0)
        return _m[name]
    return B.mat(name)


def box(m, c, s, rz=0.0, rx=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=c, rotation=(rx, 0, rz))
    o = bpy.context.active_object
    o.scale = s
    C.assign(o, mat(m))
    return o


def cyl(m, c, r, h, r2=None, rot=(0, 0, 0), verts=16):
    o = C.cone(r, r if r2 is None else r2, h, c, verts=verts, rotation=rot)
    C.assign(o, mat(m))
    return o


def ball(m, c, r, s=(1, 1, 1)):
    o = C.ico(r, c, 2)
    o.scale = s
    C.assign(o, mat(m))
    return o


def rod(m, a, b, r):
    C.assign(C.branch(a, b, r, r, mat(m)), mat(m))


def flame(c, s=1.0):
    cyl("flame", c, 0.09 * s, 0.25 * s, 0.0, verts=8)


# --- Builders ------------------------------------------------------------------------

def torch():
    cyl("wood", (0, 0, 0.75), 0.05, 1.5)
    cyl("iron", (0, 0, 1.52), 0.09, 0.12, 0.12)
    flame((0, 0, 1.7))


def brazier():
    for a in range(3):
        t = a * math.tau / 3
        rod("iron", (math.cos(t) * 0.3, math.sin(t) * 0.3, 0), (math.cos(t) * 0.18, math.sin(t) * 0.18, 0.8), 0.035)
    cyl("iron", (0, 0, 0.88), 0.22, 0.2, 0.34)
    for k in range(5):
        flame((math.cos(k) * 0.12, math.sin(k) * 0.12, 1.05), 1.4)


def lantern():
    cyl("iron", (0, 0, 1.1), 0.05, 2.2)
    rod("iron", (0, 0, 2.1), (0.4, 0, 2.1), 0.03)
    box("iron", (0.4, 0, 1.92), (0.2, 0.2, 0.28))
    box("flame", (0.4, 0, 1.92), (0.14, 0.22, 0.2))


def bench():
    box("wood", (0, 0, 0.45), (1.4, 0.4, 0.07))
    for x in (-0.55, 0.55):
        box("wood_d", (x, 0, 0.22), (0.08, 0.36, 0.44))


def woodpile():
    for row in range(4):
        for k in range(5 - row):
            cyl("wood", (0, -0.44 + k * 0.22 + row * 0.11, 0.1 + row * 0.19), 0.1, 0.9, rot=(0, math.pi / 2, 0), verts=10)


def birdbath():
    cyl("stone", (0, 0, 0.45), 0.12, 0.9, 0.09)
    cyl("stone", (0, 0, 0.95), 0.18, 0.12, 0.4)
    cyl("water", (0, 0, 1.0), 0.34, 0.02)


def scarecrow():
    rod("wood", (0, 0, 0), (0, 0, 1.9), 0.05)
    rod("wood", (-0.6, 0, 1.45), (0.6, 0, 1.45), 0.04)
    box("canvas", (0, 0, 1.3), (0.45, 0.25, 0.55))
    ball("straw", (0, 0, 1.75), 0.18)
    cyl("straw", (0, 0, 1.92), 0.3, 0.06, 0.12)
    for x in (-0.55, 0.55):
        ball("straw", (x, 0, 1.4), 0.08)


def veg_patch():
    box("soil", (0, 0, 0.05), (0.9, 0.9, 0.1))
    for i in range(3):
        for j in range(3):
            ball("leaf", (-0.3 + i * 0.3, -0.3 + j * 0.3, 0.18), 0.12, (1, 1, 0.7))


def well():
    cyl("stone", (0, 0, 0.4), 0.55, 0.8)
    cyl("water", (0, 0, 0.75), 0.4, 0.04)
    for x in (-0.5, 0.5):
        box("wood_d", (x, 0, 1.3), (0.1, 0.1, 1.4))
    for s in (-1, 1):
        box("red0", (0, s * 0.3, 2.05), (1.4, 0.7, 0.05), rx=-s * 0.6)
    cyl("wood", (0, 0, 1.6), 0.06, 1.0, rot=(0, math.pi / 2, 0))
    rod("rope", (0, 0, 1.6), (0, 0, 1.0), 0.015)
    box("wood", (0, 0, 0.95), (0.2, 0.2, 0.2))


def stall():
    box("wood", (0, 0, 0.85), (1.6, 0.8, 0.08))
    box("wood_d", (0, 0.1, 0.45), (1.5, 0.6, 0.7))
    for x in (-0.75, 0.75):
        for y in (-0.35, 0.35):
            box("wood_d", (x, y, 1.15), (0.07, 0.07, 2.3))
    for k in range(7):
        box("cloth_r" if k % 2 == 0 else "cloth_w", (-0.75 + 0.11 + k * 0.22, 0, 2.35), (0.22, 1.0, 0.04), rx=0.2)
    for k in range(5):
        ball(("red", "leaf", "straw")[k % 3], (-0.55 + k * 0.27, -0.15, 0.95), 0.08)


def crop():
    box("soil", (0, 0, 0.04), (0.95, 0.95, 0.08))
    for i in range(4):
        for j in range(4):
            x, y = -0.36 + i * 0.24, -0.36 + j * 0.24
            rod("leaf", (x, y, 0.05), (x, y, 0.6), 0.02)
            ball("straw", (x, y, 0.65), 0.05, (1, 1, 2.2))


def grave():
    box("soil", (0, 0.15, 0.06), (0.5, 1.0, 0.12))
    box("stone", (0, -0.4, 0.4), (0.55, 0.14, 0.8))
    cyl("stone", (0, -0.4, 0.8), 0.275, 0.14, rot=(math.pi / 2, 0, 0))


def fence():
    for x in (-0.45, 0.0, 0.45):
        box("wood_d", (x, 0, 0.5), (0.09, 0.09, 1.0))
    for z in (0.4, 0.8):
        box("wood", (0, 0, z), (1.0, 0.05, 0.1))



def fence_half(sign):
    """Half a fence along +x (sign 1) or -x (-1): the post at the cell's middle and its two rails
    reaching to the cell's edge, so neighbouring halves join into one fence (the game turns and
    mirrors them for fences along y and at corners)."""
    def build():
        box("wood_d", (0, 0, 0.5), (0.09, 0.09, 1.0))
        for z in (0.4, 0.8):
            box("wood", (sign * 0.25, 0, z), (0.52, 0.05, 0.1))
    return build


def fence_post():
    box("wood_d", (0, 0, 0.5), (0.09, 0.09, 1.0))

def tent():
    for s in (-1, 1):
        box("canvas", (0, s * 0.55, 1.0), (1.8, 1.4, 0.04), rx=s * 0.88)
    rod("wood", (-0.9, 0, 0), (-0.9, 0, 2.0), 0.04)
    rod("wood", (0.9, 0, 0), (0.9, 0, 2.0), 0.04)
    rod("wood", (-0.95, 0, 2.0), (0.95, 0, 2.0), 0.035)


def campfire():
    for k in range(9):
        t = k * math.tau / 9
        ball("stone", (math.cos(t) * 0.35, math.sin(t) * 0.35, 0.06), 0.09)
    for k in range(3):
        t = k * math.pi / 3
        rod("wood", (math.cos(t) * 0.28, math.sin(t) * 0.28, 0.05), (-math.cos(t) * 0.28, -math.sin(t) * 0.28, 0.12), 0.05)
    for k in range(4):
        flame((math.cos(k * 1.6) * 0.07, math.sin(k * 1.6) * 0.07, 0.2), 1.8)


def altar():
    box("stone", (0, 0, 0.45), (1.2, 0.7, 0.9))
    box("stone_l", (0, 0, 0.95), (1.35, 0.8, 0.1))
    box("cloth_r", (0, -0.36, 0.7), (0.5, 0.05, 0.5))
    for x in (-0.45, 0.45):
        cyl("bone", (x, 0, 1.1), 0.04, 0.2)
        flame((x, 0, 1.28), 0.6)


def standing_stone():
    box("stone", (0, 0, 1.4), (0.75, 0.5, 2.8), rz=0.3)
    ball("moss", (0.1, -0.1, 0.15), 0.35, (1.3, 1, 0.4))


def palisade():
    for x in (-0.38, -0.13, 0.12, 0.37):
        cyl("wood", (x, 0, 1.15), 0.12, 2.3)
        cyl("wood", (x, 0, 2.45), 0.12, 0.3, 0.0, verts=8)
    box("wood_d", (0, 0.12, 1.6), (1.0, 0.06, 0.14))


def flowerbed():
    box("soil", (0, 0, 0.08), (0.95, 0.5, 0.16))
    for k in range(10):
        x = -0.4 + k * 0.09
        rod("leaf", (x, 0, 0.12), (x, 0, 0.42), 0.015)
        ball(("red", "gold", "cloth_w", "blue0")[k % 4], (x, 0, 0.45), 0.05)


def waystone_portal():
    for x in (-0.8, 0.8):
        box("stone", (x, 0, 1.4), (0.4, 0.45, 2.8))
    box("stone_l", (0, 0, 2.95), (2.1, 0.5, 0.35))
    box("glow", (0, 0, 1.4), (1.2, 0.06, 2.6))
    for k in range(4):
        box("glow", (0, 0, 2.9), (0.15, 0.55, 0.15))


def cellar_hatch():
    box("stone", (0, 0, 0.05), (1.0, 1.0, 0.1))
    for k in range(5):
        box("wood" if k % 2 else "wood_d", (-0.36 + k * 0.18, 0, 0.14), (0.17, 0.85, 0.06))
    box("iron", (0, -0.2, 0.19), (0.2, 0.05, 0.04))


def stairs_down():
    box("stone", (0, 0, 0.1), (1.0, 1.0, 0.2))
    for k in range(5):
        box("dark", (0, -0.3 + k * 0.15, 0.17 - k * 0.0), (0.8, 0.15, 0.08 - k * 0.012))


def stairs_up():
    for k in range(6):
        box("stone_l" if k % 2 else "stone", (0, 0.4 - k * 0.15, 0.1 + k * 0.2), (0.9, 0.2, 0.2 + k * 0.4))


def cave_mouth():
    ball("stone", (0, 0.2, 0.9), 1.4, (1.1, 0.8, 0.75))
    ball("dark", (0, -0.45, 0.6), 0.75, (0.9, 0.4, 0.9))
    ball("moss", (0.4, 0, 1.75), 0.5, (1.4, 1, 0.3))


def mine_entrance():
    ball("stone", (0, 0.3, 1.0), 1.5, (1.0, 0.75, 0.8))
    box("dark", (0, -0.35, 0.8), (1.1, 0.2, 1.6))
    for x in (-0.6, 0.6):
        box("wood", (x, -0.45, 0.85), (0.16, 0.16, 1.7))
    box("wood", (0, -0.45, 1.75), (1.45, 0.18, 0.18))
    for x in (-0.25, 0.25):
        box("iron", (x, -0.8, 0.03), (0.06, 0.8, 0.06))


def tomb_entrance():
    box("stone", (0, 0.2, 1.0), (2.0, 1.2, 2.0))
    box("stone_l", (0, 0.2, 2.1), (2.3, 1.4, 0.2))
    box("dark", (0, -0.42, 0.8), (0.9, 0.1, 1.6))
    for x in (-0.65, 0.65):
        cyl("stone_l", (x, -0.5, 1.0), 0.14, 2.0)
    ball("bone", (0, -0.45, 1.9), 0.13)


def wall_x():
    box("stone", (0, 0, 1.6), (1.02, 0.7, 3.2))
    for x in (-0.3, 0.3):
        box("stone_l", (x, 0, 3.4), (0.3, 0.75, 0.4))


def tower():
    cyl("stone", (0, 0, 2.5), 1.0, 5.0, verts=24)
    for k in range(8):
        t = k * math.tau / 8
        box("stone_l", (math.cos(t) * 0.95, math.sin(t) * 0.95, 5.2), (0.32, 0.32, 0.45), rz=t)
    for z in (1.8, 3.4):
        box("dark", (0.3, -0.97, z), (0.12, 0.08, 0.45))


def gate_x():
    for x in (-1.1, 1.1):
        box("stone", (x, 0, 2.0), (0.8, 0.9, 4.0))
    box("stone", (0, 0, 3.6), (1.4, 0.9, 0.8))
    for x in (-0.5, 0.0, 0.5):
        box("stone_l", (x, 0, 4.2), (0.3, 0.95, 0.4))
    for x in (-0.36, 0.36):
        box("door", (x, -0.3, 1.6), (0.68, 0.1, 3.2))
    for z in (0.8, 2.4):
        box("iron", (0, -0.36, z), (1.4, 0.04, 0.08))


def crate():
    box("wood", (0, 0, 0.35), (0.7, 0.7, 0.7))
    for z in (0.04, 0.66):
        box("wood_d", (0, 0, z), (0.74, 0.74, 0.08))
    box("wood_d", (0, -0.36, 0.35), (0.08, 0.04, 0.7), rx=0.0)


def chest():
    box("wood", (0, 0, 0.25), (0.8, 0.5, 0.5))
    cyl("wood_d", (0, 0, 0.5), 0.25, 0.8, rot=(0, math.pi / 2, 0))
    for x in (-0.3, 0.3):
        box("iron", (x, 0, 0.4), (0.06, 0.54, 0.78))
    box("gold", (0, -0.27, 0.45), (0.12, 0.04, 0.14))


def ore_vein():
    ball("stone", (0, 0, 0.35), 0.6, (1.1, 0.9, 0.8))
    for k in range(9):
        t = k * 0.8
        ball("copper", (math.cos(t) * 0.45, math.sin(t) * 0.4 - 0.1, 0.35 + math.sin(k) * 0.2), 0.12)


def stalagmite():
    cyl("stone", (0, 0, 0.75), 0.32, 1.5, 0.02, verts=10)
    cyl("stone_l", (0.35, 0.1, 0.4), 0.16, 0.8, 0.01, verts=8)


OUTDOOR = {k: v for k, v in [
    ("torch", torch), ("brazier", brazier), ("lantern", lantern), ("bench", bench), ("woodpile", woodpile),
    ("birdbath", birdbath), ("scarecrow", scarecrow), ("veg_patch", veg_patch), ("well", well), ("stall", stall),
    ("crop", crop), ("grave", grave), ("fence", fence), ("tent", tent), ("campfire", campfire), ("altar", altar),
    ("standing_stone", standing_stone), ("palisade", palisade), ("flowerbed", flowerbed),
    ("waystone_portal", waystone_portal), ("cellar_hatch", cellar_hatch), ("stairs_down", stairs_down),
    ("stairs_up", stairs_up), ("cave_mouth", cave_mouth), ("mine_entrance", mine_entrance),
    ("tomb_entrance", tomb_entrance), ("wall", wall_x), ("tower", tower), ("gate", gate_x), ("crate", crate),
    ("chest", chest), ("ore_vein", ore_vein), ("stalagmite", stalagmite)]}


# --- Revised builders (override the first versions above) ---------------------------

def _outcrop(c, count, spread, size, seed):
    """A rocky mound of several rough stones (not one smooth ball)."""
    r = C.rng(seed)
    for k in range(count):
        p = (c[0] + r.uniform(-spread, spread), c[1] + r.uniform(0.0, spread * 0.7), c[2] + r.uniform(0, spread * 0.8))
        o = C.ico(size * r.uniform(0.6, 1.1), p, 2)
        o.scale = (r.uniform(0.9, 1.3), r.uniform(0.8, 1.1), r.uniform(0.6, 0.9))
        C.roughen(o, amount=size * 0.25, scale=2.0 / size, seed=seed * 10 + k, levels=1, simple=True)
        C.assign(o, mat(r.choice(("stone", "stone_l", "stone"))))


def tent():
    for s in (-1, 1):
        box("canvas", (0, s * 0.55, 1.0), (1.8, 0.04, 2.28), rx=s * 0.503)
    for x in (-0.92, 0.92):
        rod("wood", (x, 0, 0), (x, 0, 2.05), 0.04)
    rod("wood", (-0.95, 0, 2.02), (0.95, 0, 2.02), 0.035)
    box("dark", (0.0, -0.3, 0.55), (0.5, 0.02, 1.0), rx=0.503)


def cave_mouth():
    _outcrop((0, 0.4, 0.4), 9, 1.0, 0.7, 11)
    box("dark", (0, -0.35, 0.65), (1.0, 0.3, 1.3))
    for x in (-0.65, 0.65):
        box("stone", (x, -0.45, 0.6), (0.35, 0.4, 1.2))
    box("stone", (0, -0.45, 1.35), (1.6, 0.4, 0.35))


def mine_entrance():
    _outcrop((0, 0.45, 0.5), 10, 1.1, 0.75, 12)
    box("dark", (0, -0.3, 0.85), (1.1, 0.3, 1.7))
    for x in (-0.62, 0.62):
        box("wood", (x, -0.48, 0.9), (0.18, 0.18, 1.8))
    box("wood", (0, -0.48, 1.86), (1.5, 0.2, 0.2))
    for x in (-0.25, 0.25):
        box("iron", (x, -0.9, 0.03), (0.06, 1.0, 0.06))
    for y in (-1.2, -0.9, -0.6):
        box("wood_d", (0, y, 0.01), (0.7, 0.1, 0.03))


def crate():
    box("wood", (0, 0, 0.35), (0.7, 0.7, 0.7))
    for z in (0.08, 0.62):
        for y in (-0.36, 0.36):
            box("wood_d", (0, y, z), (0.72, 0.03, 0.09))
        for x in (-0.36, 0.36):
            box("wood_d", (x, 0, z), (0.03, 0.72, 0.09))


OUTDOOR.update(tent=tent, cave_mouth=cave_mouth, mine_entrance=mine_entrance, crate=crate)
OUTDOOR.update({"fencep_x": fence_half(1), "fencen_x": fence_half(-1), "fence_post": fence_post})
