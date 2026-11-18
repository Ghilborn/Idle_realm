"""Voxel interior furniture, sized against the hero (1.75 tall; a tile is 1 unit). Pieces
that stand against a wall have their back at +Y (the far side from the camera).

    INTERIOR: name -> builder()
"""
import math

import common as C
from voxel_props import ball, box, cyl, flame, rod


def wall_torch():
    box("wood_d", (0, 0.45, 1.6), (0.3, 0.06, 0.3))
    rod("wood", (0, 0.42, 1.55), (0, 0.2, 1.85), 0.035)
    flame((0, 0.2, 1.98))


def candles():
    box("wood", (0, 0, 0.375), (0.4, 0.4, 0.75))
    for k in range(3):
        cyl("bone", (-0.1 + k * 0.1, 0, 0.8 + k * 0.03), 0.025, 0.12 + k * 0.06)
        flame((-0.1 + k * 0.1, 0, 0.9 + k * 0.06), 0.4)


def bar_counter():
    box("wood_d", (0, 0, 0.5), (1.0, 0.6, 1.0))
    box("wood", (0, 0, 1.03), (1.05, 0.7, 0.07))
    cyl("bone", (0.25, 0, 1.13), 0.05, 0.14)


def stool():
    cyl("wood", (0, 0, 0.6), 0.18, 0.05)
    for k in range(3):
        t = k * math.tau / 3
        rod("wood_d", (math.cos(t) * 0.15, math.sin(t) * 0.15, 0), (math.cos(t) * 0.1, math.sin(t) * 0.1, 0.58), 0.025)


def chair():
    box("wood", (0, 0, 0.45), (0.45, 0.45, 0.05))
    for x in (-0.19, 0.19):
        for y in (-0.19, 0.19):
            box("wood_d", (x, y, 0.22), (0.05, 0.05, 0.45))
    box("wood_d", (0, 0.2, 0.75), (0.45, 0.05, 0.6))


def booth():
    box("wood_d", (0, 0.3, 0.6), (1.0, 0.12, 1.2))
    box("cloth_r", (0, 0.05, 0.45), (1.0, 0.45, 0.12))
    box("wood_d", (0, 0.05, 0.2), (1.0, 0.45, 0.4))


def round_table():
    cyl("wood", (0, 0, 0.75), 0.5, 0.06)
    cyl("wood_d", (0, 0, 0.37), 0.06, 0.72)
    cyl("wood_d", (0, 0, 0.03), 0.25, 0.06)


def keg():
    cyl("wood", (0, 0, 0.45), 0.3, 0.9)
    for z in (0.15, 0.75):
        cyl("iron", (0, 0, z), 0.315, 0.05)
    box("wood_d", (0, -0.31, 0.25), (0.06, 0.06, 0.06))


def rug():
    box("cloth_r", (0, 0, 0.01), (1.0, 0.7, 0.02))
    box("gold", (0, 0, 0.02), (0.8, 0.5, 0.02))
    box("cloth_r", (0, 0, 0.03), (0.6, 0.3, 0.02))


def painting():
    box("wood_d", (0, 0.45, 1.55), (0.8, 0.05, 0.6))
    box("cloth_g", (0, 0.42, 1.55), (0.66, 0.03, 0.46))
    box("gold", (0.15, 0.4, 1.6), (0.15, 0.02, 0.15))


def curtains():
    rod("iron", (-0.5, 0.42, 2.0), (0.5, 0.42, 2.0), 0.025)
    for k in range(8):
        box("cloth_r", (-0.44 + k * 0.125, 0.42 + (0.03 if k % 2 else 0.0), 1.15), (0.12, 0.04, 1.7))


def table_chairs():
    box("wood", (0, 0, 0.75), (1.2, 0.7, 0.06))
    for x in (-0.52, 0.52):
        for y in (-0.28, 0.28):
            box("wood_d", (x, y, 0.37), (0.06, 0.06, 0.74))
    for x in (-0.3, 0.3):
        box("wood", (x, -0.55, 0.45), (0.4, 0.4, 0.05))
        box("wood_d", (x, -0.73, 0.72), (0.4, 0.05, 0.55))
    ball("bone", (-0.2, 0, 0.82), 0.08, (1, 1, 0.4))


def forge():
    box("stone", (0, 0.1, 0.45), (1.0, 0.8, 0.9))
    box("dark", (0, 0.1, 0.92), (0.75, 0.55, 0.06))
    for k in range(5):
        box("flame", (-0.25 + k * 0.12, 0.1 + math.sin(k) * 0.12, 0.96), (0.1, 0.1, 0.05))
    box("stone_l", (0, 0.25, 1.75), (0.9, 0.5, 0.18))
    box("stone", (0, 0.3, 2.3), (0.45, 0.4, 1.0))
    for x in (-0.4, 0.4):
        box("stone", (x, 0.38, 1.3), (0.14, 0.14, 0.8))


def anvil():
    cyl("wood_d", (0, 0, 0.25), 0.22, 0.5)
    box("iron", (0, 0, 0.6), (0.55, 0.2, 0.18))
    cyl("iron", (0.35, 0, 0.62), 0.09, 0.22, 0.0, rot=(0, math.pi / 2, 0), verts=8)
    box("iron", (0, 0, 0.48), (0.25, 0.15, 0.08))


def tool_rack():
    box("wood_d", (0, 0.4, 1.2), (1.0, 0.08, 0.9))
    for k, m in enumerate(("iron", "wood", "iron", "wood")):
        rod(m, (-0.35 + k * 0.23, 0.35, 0.8), (-0.35 + k * 0.23, 0.35, 1.6), 0.025)
        box("iron", (-0.35 + k * 0.23, 0.35, 1.6), (0.14, 0.04, 0.08))


def ingot_pile():
    for row in range(3):
        for k in range(4 - row):
            box(("copper", "iron", "gold")[row], (-0.25 + k * 0.17 + row * 0.08, 0, 0.05 + row * 0.1), (0.15, 0.3, 0.09))


def grindstone():
    box("wood_d", (0, 0, 0.3), (0.7, 0.3, 0.6))
    cyl("stone_l", (0, 0, 0.75), 0.32, 0.12, rot=(math.pi / 2, 0, 0), verts=20)
    rod("wood", (0, -0.15, 0.75), (0, 0.3, 0.75), 0.03)


def counter():
    box("wood", (0, 0, 0.5), (1.0, 0.6, 1.0))
    box("wood_d", (0, 0, 1.02), (1.06, 0.66, 0.06))
    for k in range(3):
        box("wood_d", (-0.3 + k * 0.3, -0.31, 0.5), (0.04, 0.02, 0.85))
    box("gold", (0.3, 0, 1.08), (0.12, 0.12, 0.06))


def strongbox():
    box("iron", (0, 0, 0.3), (0.7, 0.5, 0.6))
    for x in (-0.25, 0.0, 0.25):
        box("stone_l", (x, -0.26, 0.3), (0.05, 0.02, 0.58))
    box("gold", (0, -0.27, 0.42), (0.12, 0.03, 0.14))


def bookshelf():
    box("wood_d", (0, 0.3, 1.0), (1.0, 0.35, 2.0))
    r = C.rng(3)
    for sh in range(4):
        z = 0.15 + sh * 0.48
        box("wood", (0, 0.28, z), (0.94, 0.33, 0.04))
        x = -0.42
        while x < 0.4:
            w = r.uniform(0.04, 0.08)
            box(r.choice(("cloth_r", "cloth_g", "blue0", "wood", "canvas")), (x + w / 2, 0.2, z + 0.17), (w, 0.22, r.uniform(0.22, 0.32)))
            x += w + 0.01


def crates():
    for p, s in (((-0.2, 0.1, 0.3), 0.6), ((0.3, -0.15, 0.2), 0.4), ((-0.15, 0.05, 0.8), 0.4)):
        box("wood", p, (s, s, s))
        box("wood_d", (p[0], p[1], p[2] + s / 2 - 0.08), (s + 0.02, s + 0.02, 0.06))


def sacks():
    for p in ((-0.2, 0.1, 0.3), (0.25, 0.0, 0.28), (0.0, -0.2, 0.7)):
        ball("canvas", p, 0.3, (1.0, 0.9, 1.2))
        ball("rope", (p[0], p[1], p[2] + 0.36), 0.08)


def barrel():
    cyl("wood", (0, 0, 0.5), 0.32, 1.0)
    for z in (0.15, 0.85):
        cyl("iron", (0, 0, z), 0.335, 0.05)
    cyl("wood_d", (0, 0, 0.97), 0.3, 0.04)


def table():
    box("wood", (0, 0, 0.75), (1.4, 0.8, 0.06))
    for x in (-0.6, 0.6):
        for y in (-0.32, 0.32):
            box("wood_d", (x, y, 0.37), (0.07, 0.07, 0.74))


def workbench():
    table()
    box("wood_d", (0, 0, 0.25), (1.3, 0.7, 0.05))
    box("iron", (-0.4, 0.1, 0.83), (0.3, 0.1, 0.1))
    box("wood", (0.3, 0, 0.82), (0.5, 0.15, 0.08))


def lumber():
    for row in range(3):
        for k in range(4):
            box("wood" if (k + row) % 2 else "wood_d", (0, -0.36 + k * 0.24, 0.07 + row * 0.13), (1.6, 0.22, 0.12))


def sawhorse():
    for x in (-0.45, 0.45):
        for s in (-1, 1):
            rod("wood_d", (x, s * 0.2, 0), (x, 0, 0.7), 0.035)
    box("wood", (0, 0, 0.72), (1.1, 0.1, 0.1))
    box("wood", (0.1, 0.05, 0.85), (1.3, 0.25, 0.06))


def loom():
    for x in (-0.6, 0.6):
        box("wood_d", (x, 0, 0.9), (0.08, 0.6, 1.8))
    for z in (0.5, 1.7):
        box("wood", (0, 0, z), (1.2, 0.08, 0.08))
    box("cloth_r", (0, 0.03, 1.1), (1.0, 0.02, 1.0))
    box("wood", (0, -0.35, 0.45), (1.0, 0.25, 0.05))


def cloth_bolts():
    for k, m in enumerate(("cloth_r", "cloth_g", "blue0", "canvas", "gold")):
        cyl(m, (-0.35 + k * 0.18, 0, 0.5), 0.08, 1.0)


def spinning_wheel():
    cyl("wood", (0, 0, 0.75), 0.38, 0.05, rot=(0, math.pi / 2, 0), verts=24)
    cyl("wood_d", (0, 0, 0.75), 0.06, 0.12, rot=(0, math.pi / 2, 0))
    box("wood_d", (0, 0.1, 0.3), (0.12, 0.8, 0.08))
    for y in (-0.25, 0.4):
        rod("wood_d", (0, y, 0), (0, y * 0.4, 0.6), 0.03)
    ball("canvas", (0, 0.45, 0.65), 0.1)


def bed():
    box("wood_d", (0, 0, 0.25), (1.0, 2.0, 0.3))
    box("canvas", (0, 0.05, 0.45), (0.92, 1.9, 0.14))
    box("cloth_r", (0, -0.3, 0.53), (0.94, 1.2, 0.06))
    box("cloth_w", (0, 0.75, 0.56), (0.6, 0.3, 0.12))
    box("wood_d", (0, 0.98, 0.55), (1.0, 0.06, 0.9))


def herbs():
    rod("wood_d", (-0.5, 0.4, 1.9), (0.5, 0.4, 1.9), 0.025)
    for k in range(6):
        x = -0.4 + k * 0.16
        rod("rope", (x, 0.4, 1.9), (x, 0.4, 1.7), 0.01)
        ball(("leaf", "moss", "straw")[k % 3], (x, 0.4, 1.58), 0.08, (1, 1, 1.8))


def cauldron():
    for k in range(3):
        t = k * math.tau / 3
        rod("iron", (math.cos(t) * 0.35, math.sin(t) * 0.35, 0), (0, 0, 1.3), 0.03)
    ball("iron", (0, 0, 0.45), 0.38, (1, 1, 0.85))
    cyl("leaf", (0, 0, 0.72), 0.3, 0.02)
    for k in range(3):
        flame((math.cos(k * 2) * 0.12, math.sin(k * 2) * 0.12, 0.08), 0.8)


def weapon_rack():
    box("wood_d", (0, 0.2, 0.15), (1.0, 0.3, 0.1))
    box("wood_d", (0, 0.2, 1.4), (1.0, 0.1, 0.08))
    for x in (-0.48, 0.48):
        box("wood_d", (x, 0.2, 0.75), (0.08, 0.1, 1.5))
    for k in range(4):
        x = -0.3 + k * 0.2
        rod("iron", (x, 0.2, 0.2), (x, 0.2, 1.5), 0.025)
        box("gold", (x, 0.2, 0.5), (0.12, 0.04, 0.03))


def dummy():
    rod("wood_d", (0, 0, 0), (0, 0, 1.2), 0.05)
    ball("straw", (0, 0, 1.15), 0.28, (1, 0.8, 1.3))
    ball("canvas", (0, 0, 1.68), 0.17)
    rod("wood", (-0.45, 0, 1.3), (0.45, 0, 1.3), 0.04)


def armor_stand():
    rod("wood_d", (0, 0, 0), (0, 0, 1.6), 0.04)
    box("wood_d", (0, 0, 0.03), (0.5, 0.5, 0.06))
    box("iron", (0, 0, 1.2), (0.5, 0.3, 0.6))
    ball("iron", (0, 0, 1.68), 0.15)
    for x in (-0.3, 0.3):
        ball("iron", (x, 0, 1.45), 0.12)


def orb():
    cyl("wood_d", (0, 0, 0.45), 0.15, 0.9, 0.08)
    ball("glow", (0, 0, 1.05), 0.2)


def target():
    for s in (-1, 1):
        rod("wood_d", (s * 0.3, 0.2, 0), (0, 0, 1.2), 0.035)
    for r, m in ((0.45, "straw"), (0.33, "cloth_w"), (0.22, "red"), (0.1, "gold")):
        cyl(m, (0, -0.02 * (0.45 - r) * 10, 0.9), r, 0.06, rot=(math.pi / 2 - 0.2, 0, 0), verts=24)


def hearth():
    box("stone", (0, 0.25, 0.9), (1.4, 0.5, 1.8))
    box("dark", (0, 0.0, 0.45), (0.8, 0.1, 0.7))
    box("stone_l", (0, -0.05, 0.85), (1.5, 0.3, 0.12))
    for k in range(3):
        flame((-0.15 + k * 0.15, -0.05, 0.12), 1.3)
    box("stone", (0, 0.3, 2.3), (0.8, 0.4, 1.0))


INTERIOR = {f.__name__: f for f in (
    wall_torch, candles, bar_counter, stool, chair, booth, round_table, keg, rug, painting, curtains, table_chairs,
    forge, anvil, tool_rack, ingot_pile, grindstone, counter, strongbox, bookshelf, crates, sacks, barrel, table,
    workbench, lumber, sawhorse, loom, cloth_bolts, spinning_wheel, bed, herbs, cauldron, weapon_rack, dummy,
    armor_stand, orb, target, hearth)}
