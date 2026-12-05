"""Mock-up still of the bigger tavern (for approval only), after reference_art/tavern/: booths with red leather,
a bar with bottle shelves and stools, a hearth, and seated patrons.
KIT_ART_SCALE=1 blender -b --python tools/blender/tavern_mockup.py -- <out.png>"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

os.environ["RL_NO_MAIN"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
sys.path.append(os.path.join(HERE, "hero_base"))
import common as C  # noqa: E402
import hero_model as OLD  # noqa: E402
import rig as HR  # noqa: E402
import voxelize as V  # noqa: E402
from voxel_props import ball, box, cyl, flame, mat  # noqa: E402

RNG = random.Random(11)
W, D = 12.0, 9.0  # the taproom, in tiles
X0, Y1 = -W / 2, D / 2  # the two far walls
SEAT = 0.52
LIGHTS = []


def tint(name, hex_, rough=0.7):
    if name not in bpy.data.materials:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*[(int(hex_[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4)], 1.0)
        b.inputs["Roughness"].default_value = rough
    return bpy.data.materials[name]


def tbox(hex_, c, s):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=c)
    o = bpy.context.active_object
    o.scale = s
    C.assign(o, tint("t" + hex_, hex_))
    return o


def glow(at, power=14.0, colour=(1.0, 0.56, 0.2)):
    LIGHTS.append((at, power, colour))


def candle(x, y, z):
    cyl("bone", (x, y, z + 0.07), 0.025, 0.14)
    flame((x, y, z + 0.19), 0.45)
    glow((x, y, z + 0.34), 9.0)


def floor_and_walls():
    tones = ["6e4628", "7a4f2e", "633f24", "744a2b"]
    n = int(D / 0.28)
    for j in range(n):
        x = X0
        while x < W / 2:
            length = min(RNG.uniform(1.2, 2.8), W / 2 - x)
            tbox(RNG.choice(tones), (x + length / 2, -D / 2 + (j + 0.5) * D / n, -0.05), (length - 0.025, D / n - 0.02, 0.1))
            x += length
    tbox("241710", (0, 0, -0.14), (W, D, 0.06))
    tbox("5d5852", (0, -D / 2 - 0.08, -0.4), (W + 0.3, 0.2, 0.6))  # stone footing at the near edges
    tbox("5d5852", (W / 2 + 0.08, 0, -0.4), (0.2, D + 0.3, 0.6))
    for axis in ("x", "y"):
        length = D if axis == "x" else W
        at = (lambda u, z, off=0.0: (X0 - 0.1 + off, u, z)) if axis == "x" else (lambda u, z, off=0.0: (u, Y1 + 0.1 - off, z))
        size = (lambda a, t, h: (t, a, h)) if axis == "x" else (lambda a, t, h: (a, t, h))
        tbox("6a655e", at(0, 0.3), size(length, 0.2, 0.6))  # stone
        tbox("c79a62", at(0, 1.55), size(length, 0.18, 1.9))  # plaster
        tbox("4a2c18", at(0, 2.55, 0.05), size(length, 0.26, 0.16))
        tbox("4a2c18", at(0, 0.66, 0.05), size(length, 0.26, 0.12))
        k = -length / 2
        while k <= length / 2 + 0.01:
            tbox("4a2c18", at(k, 1.3, 0.05), size(0.16, 0.26, 2.6))
            k += 1.5


def booth(y):
    """Two high-backed benches with red leather and a table between, against the left wall."""
    x = X0 + 1.05
    for side in (-1, 1):
        by = y + side * 0.78
        tbox("4f2f1a", (x, by, SEAT / 2 - 0.05), (1.9, 0.5, SEAT - 0.1))
        tbox("8c2a24", (x, by, SEAT - 0.05), (1.82, 0.46, 0.12))
        tbox("4f2f1a", (x, by + side * 0.3, 0.75), (1.96, 0.14, 1.5))
        for i in range(6):
            tbox("9a3129" if i % 2 else "862620", (x - 0.75 + i * 0.3, by + side * 0.21, 0.95), (0.28, 0.07, 0.66))
        tbox("6a4426", (x + 0.98, by + side * 0.12, 0.72), (0.1, 0.62, 1.44))
    tbox("7d5430", (x, y, 0.78), (1.7, 0.72, 0.09))
    tbox("4a2c18", (x, y, 0.38), (0.18, 0.4, 0.74))
    for dx in (-0.5, 0.1, 0.55):
        cyl("bronze", (x + dx, y + RNG.uniform(-0.2, 0.2), 0.9), 0.07, 0.16)
    cyl("bone", (x - 0.15, y + 0.12, 0.84), 0.17, 0.03)
    candle(x + 0.3, y - 0.05, 0.83)


def bar():
    y = Y1 - 1.75
    x0, x1 = 0.3, 5.0
    tbox("5a3720", ((x0 + x1) / 2, y, 0.55), (x1 - x0, 0.55, 1.1))
    tbox("8a5a30", ((x0 + x1) / 2, y - 0.04, 1.15), (x1 - x0 + 0.16, 0.74, 0.11))
    tbox("5a3720", (x0 + 0.1, y + 0.7, 0.55), (0.55, 0.9, 1.1))  # the return of the L
    tbox("8a5a30", (x0 + 0.1, y + 0.7, 1.15), (0.74, 0.96, 0.11))
    k = x0 + 0.35
    while k < x1 - 0.2:
        tbox("442814", (k, y - 0.3, 0.55), (0.1, 0.06, 0.96))
        tbox("6e4426", (k + 0.38, y - 0.29, 0.55), (0.52, 0.03, 0.62))
        k += 0.76
    for z in (0.95, 1.5, 2.05):  # shelves of bottles
        tbox("4a2c18", (2.65, Y1 - 0.18, z), (4.5, 0.32, 0.07))
        k = 0.55
        while k < 4.8:
            h = RNG.uniform(0.2, 0.34)
            col = RNG.choice(["2f5a34", "6a3a18", "9a6a20", "334a5e", "7a2a22"])
            tbox(col, (k, Y1 - 0.2, z + 0.035 + h / 2), (0.1, 0.1, h))
            tbox(col, (k, Y1 - 0.2, z + 0.08 + h), (0.045, 0.045, 0.1))
            k += RNG.uniform(0.15, 0.26)
    for x in (1.2, 4.1):
        glow((x, Y1 - 0.65, 2.3), 26.0)
    for i in range(3):  # casks
        for j in range(2 - (i == 2)):
            cyl("wood", (5.55, Y1 - 0.55 - j * 0.75, 0.35 + i * 0.62), 0.3, 0.62, rot=(math.pi / 2, 0, 0))
            cyl("iron", (5.55, Y1 - 0.87 - j * 0.75, 0.35 + i * 0.62), 0.31, 0.04, rot=(math.pi / 2, 0, 0))
    for x in (1.1, 2.2, 3.3, 4.4):
        stool(x, y - 0.72)
    candle(x0 + 0.4, y, 1.2)
    candle(x1 - 0.4, y, 1.2)
    for x in (1.7, 2.8, 3.7):
        cyl("bronze", (x, y - 0.1, 1.29), 0.07, 0.16)


def stool(x, y):
    cyl("wood", (x, y, 0.72), 0.2, 0.08)
    for k in range(4):
        t = k * math.tau / 4 + 0.6
        box("wood_d", (x + math.cos(t) * 0.12, y + math.sin(t) * 0.12, 0.35), (0.05, 0.05, 0.7))
    cyl("wood_d", (x, y, 0.24), 0.16, 0.03)


def hearth():
    x = -2.0
    tbox("6a655e", (x, Y1 - 0.25, 1.4), (2.0, 0.5, 2.8))
    for i in range(70):
        tbox(RNG.choice(["777168", "5d5852", "837c70"]), (x + RNG.uniform(-0.85, 0.85), Y1 - 0.51, RNG.uniform(0.1, 2.6)), (0.26, 0.06, 0.15))
    tbox("140d0a", (x, Y1 - 0.53, 0.5), (1.1, 0.06, 0.95))
    for k in range(5):
        flame((x - 0.36 + k * 0.18, Y1 - 0.64, 0.12 + 0.06 * (k % 2)), 1.5)
    tbox("4a2c18", (x, Y1 - 0.58, 1.2), (1.8, 0.26, 0.13))
    for dx in (-0.6, -0.25, 0.55):
        candle(x + dx, Y1 - 0.6, 1.26)
    glow((x, Y1 - 1.1, 0.6), 110.0, (1.0, 0.45, 0.12))


def chair(x, y, face):
    """face: the way the sitter looks (0 = +Y)."""
    r = Matrix.Rotation(face, 4, "Z")
    p = lambda dx, dy, z: tuple(Vector((x, y, 0)) + r @ Vector((dx, dy, 0)) + Vector((0, 0, z)))  # noqa: E731
    box("wood", p(0, 0, SEAT - 0.04), (0.48, 0.48, 0.07), rz=face)
    for dx in (-0.2, 0.2):
        for dy in (-0.2, 0.2):
            box("wood_d", p(dx, dy, (SEAT - 0.08) / 2), (0.06, 0.06, SEAT - 0.08), rz=face)
        box("wood_d", p(dx, -0.21, 0.85), (0.06, 0.06, 0.66), rz=face)
    box("wood", p(0, -0.21, 1.08), (0.46, 0.05, 0.18), rz=face)


def table(x, y):
    cyl("wood", (x, y, 0.8), 0.62, 0.08)
    cyl("wood_d", (x, y, 0.4), 0.09, 0.76)
    cyl("wood_d", (x, y, 0.05), 0.3, 0.08)
    candle(x, y, 0.84)
    for k in range(3):
        cyl("bronze", (x + math.cos(k * 2.2) * 0.36, y + math.sin(k * 2.2) * 0.36, 0.92), 0.07, 0.16)


def patron(x, y, face, sex, outfit, hairdo, seat=SEAT, arms=40):
    """A seated figure: hips and knees bent, put down so the thighs rest on the seat."""
    rig = HR.hero_rig(sex)
    HR.show(rig, sex, outfit)
    HR.hair(rig, sex, hairdo, "show")
    rig.pose({"hip_l": (88, 3, 0), "hip_r": (88, -3, 0), "knee_l": (-86, 0, 0), "knee_r": (-86, 0, 0),
              "shoulder_l": (arms, 5, 0), "shoulder_r": (arms, -5, 0), "elbow_l": (70, 0, 0), "elbow_r": (70, 0, 0),
              "neck": (-4, 0, RNG.uniform(-12, 12))}, 0.0)
    rig.j["root"].matrix_basis = Matrix.Translation((x, y, seat + 0.1 - rig.b.hip_z)) @ Matrix.Rotation(face, 4, "Z")


def main():
    out = sys.argv[sys.argv.index("--") + 1]
    C.reset()
    OLD.set_metal(None)
    s = bpy.context.scene
    s.cycles.samples = 40
    s.cycles.use_denoising = True
    cam = C.camera(1480, 1160, base_from_bottom=540, ss=1)
    cam.data.ortho_scale /= 2
    C.lights(strength=1.5, warm=True)
    floor_and_walls()
    booth(-2.9)
    booth(-0.5)
    booth(1.9)
    bar()
    hearth()
    tables = [(-0.4, -2.2), (2.9, -1.4)]
    for tx, ty in tables:
        table(tx, ty)
        for dx, dy, face in ((-0.9, 0, -math.pi / 2), (0.9, 0, math.pi / 2), (0, 0.9, math.pi), (0, -0.9, 0)):
            chair(tx + dx, ty + dy, face)
    for x, y in ((X0 + 0.25, -4.1), (-3.3, Y1 - 0.4), (-0.5, Y1 - 0.4)):
        cyl("wood", (x, y, 0.4), 0.3, 0.8)
    V.voxelize([o for o in bpy.data.objects if o.type == "MESH" and not o.is_shadow_catcher], 0.03, world=True)
    # People after the room (the figures are voxel models already).
    patron(X0 + 0.75, -2.9 - 0.76, 0.0, "m", "clothes", "short")
    patron(X0 + 1.35, -2.9 + 0.76, math.pi, "f", "shirt_noble", "long")
    patron(X0 + 0.75, -0.5 + 0.76, math.pi, "m", "shirt_traveller", "shoulder")
    patron(X0 + 1.3, 1.9 - 0.76, 0.0, "f", "clothes", "braid")
    bar_y = Y1 - 1.75
    patron(2.2, bar_y - 0.72, 0.0, "m", "armor_leather", "tousled", seat=0.76, arms=55)
    patron(4.4, bar_y - 0.72, 0.0, "f", "clothes", "bob", seat=0.76, arms=55)
    patron(-1.3, -2.2, -math.pi / 2, "m", "clothes", "topknot")
    patron(2.9, -0.5, math.pi, "f", "shirt_mage", "ponytail")
    patron(2.0, -1.4, -math.pi / 2, "m", "shirt_noble", "short")
    barman = HR.hero_rig("m")
    HR.show(barman, "m", "clothes")
    HR.hair(barman, "m", "shoulder", "show")
    barman.pose({"shoulder_l": (35, 6, 0), "shoulder_r": (35, -6, 0), "elbow_l": (65, 0, 0), "elbow_r": (65, 0, 0)}, 0.0)
    barman.j["root"].matrix_basis = Matrix.Translation((2.9, bar_y + 0.7, 0.0)) @ Matrix.Rotation(math.pi, 4, "Z")
    for k in range(15):  # a string of lamps along each far wall
        sag = 0.18 * abs(math.sin(k * math.pi / 3.5))
        for at in ((X0 + 0.2, -D / 2 + 0.3 + k * 0.6, 2.42 - sag), (X0 + 0.5 + k * 0.78, Y1 - 0.2, 2.5 - sag)):
            bpy.ops.mesh.primitive_cube_add(size=0.07, location=at)
            C.assign(bpy.context.active_object, mat("flame"))
        if k % 3 == 1:
            glow((X0 + 0.7, -D / 2 + 0.3 + k * 0.6, 2.0), 22.0)
    glow((0.5, -1.0, 3.2), 150.0, (1.0, 0.68, 0.38))
    for at, power, colour in LIGHTS:
        light = bpy.data.lights.new("l", "POINT")
        light.energy, light.color, light.shadow_soft_size = power * 2.4, colour, 0.12
        o = bpy.data.objects.new("l", light)
        o.location = at
        s.collection.objects.link(o)
    s.render.film_transparent = False
    s.world = bpy.data.worlds.new("night")
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.012, 0.016, 0.03, 1.0)
    bg.inputs[1].default_value = 1.0
    s.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("saved", out)


main()
