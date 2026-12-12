"""Mock-up still of the tavern seen from outside (for approval only), after reference_art/tavern/: half-timbered
plaster walls, a shingle gable roof with a stone chimney, lit windows, a hanging sign, steps, a lantern-lit cobbled yard.
Reuses the helpers of tavern_mockup.py (the same footprint, 12 x 9 tiles).
KIT_ART_SCALE=1 blender -b --python tools/blender/tavern_exterior_mockup.py -- <out.png>"""
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "tavern_mockup.py"), encoding="utf-8").read().rsplit("\nmain()", 1)[0]
exec(compile(src, "tavern_mockup.py", "exec"))  # noqa: S102  (its helpers: tbox, cyl, box, glow, flame, C, V ...)

R2 = random.Random(5)
HX, HY = W / 2, D / 2  # half sizes: walls at x = -6..6, y = -4.5..4.5
EAVE, RIDGE = 2.7, 5.3


def pane(x, y, z, face_x, w=0.8, h=0.9):
    """A lit window (face_x: on a wall facing +x, else facing -y)."""
    s = (0.1, w, h) if face_x else (w, 0.1, h)
    tbox("3a2412", (x, y, z), (s[0] + (0.08 if face_x else 0.16), s[1] + (0.16 if not face_x else 0.0), s[2] + 0.16))
    o = tbox("ffcf80", (x + (0.03 if face_x else 0), y - (0.03 if not face_x else 0), z), s)
    C.assign(o, mat("flame"))
    glow((x + (0.7 if face_x else 0), y - (0.7 if not face_x else 0), z), 16.0)


def exterior():
    # cobbled yard
    tbox("2c241c", (1.5, -2.0, -0.2), (24.0, 19.0, 0.2))
    for _ in range(420):
        x, y = R2.uniform(-10.2, 13.0), R2.uniform(-11.4, 7.3)
        if abs(x) < HX + 0.4 and abs(y) < HY + 0.4:
            continue
        tbox(R2.choice(["6c665c", "7a7468", "5d5852", "857d70", "4f4a42"]), (x, y, -0.07), (R2.uniform(0.35, 0.7), R2.uniform(0.35, 0.7), 0.1))
    # building: stone footing, plaster, timber frame
    tbox("5d5852", (0, 0, 0.3), (W + 0.3, D + 0.3, 0.6))
    for axis in ("x", "y"):
        for sgn in (-1, 1):
            if axis == "x":
                c, size, length = (sgn * HX, 0, 1.65), (0.2, D, 2.1), D
            else:
                c, size, length = (0, sgn * HY, 1.65), (W, 0.2, 2.1), W
            tbox("d9b27a", c, size)
            k = -length / 2
            while k <= length / 2 + 0.01:
                p = (c[0], k, 1.65) if axis == "x" else (k, c[1], 1.65)
                tbox("4a2c18", p, (0.28, 0.16, 2.3) if axis == "x" else (0.16, 0.28, 2.3))
                k += 1.5
            tbox("4a2c18", (c[0], c[1], 0.75), (0.3, length, 0.16) if axis == "x" else (length, 0.3, 0.16))
            tbox("4a2c18", (c[0], c[1], 2.65), (0.32, length + 0.3, 0.2) if axis == "x" else (length + 0.3, 0.32, 0.2))
    # gable ends (timber and plaster triangles on the +x and -x faces)
    z = EAVE
    while z < RIDGE - 0.05:
        hw = (RIDGE - z) / (RIDGE - EAVE) * (HY + 0.3)
        for sgn in (-1, 1):
            tbox("d9b27a", (sgn * HX, 0, z), (0.2, 2 * hw, 0.11))
        z += 0.1
    for sgn in (-1, 1):
        tbox("4a2c18", (sgn * HX, 0, EAVE + 0.8), (0.3, 0.2, 1.7))
        for s2 in (-1, 1):
            tbox("4a2c18", (sgn * HX, s2 * 1.4, EAVE + 0.55), (0.3, 0.16, 1.2))
    pane(HX + 0.12, 0, EAVE + 1.0, True, 0.7, 0.8)  # loft window in the +x gable
    # roof: two shingle slopes with courses, ridge beam, overhang
    ang = math.atan2(RIDGE - EAVE, HY + 0.5)
    ln = math.hypot(RIDGE - EAVE, HY + 0.5)
    for sgn in (-1, 1):
        for i in range(14):
            f = (i + 0.5) / 14  # 0 at the eaves, 1 at the ridge
            o = tbox(R2.choice(["4a4a52", "55555c", "3f3f47", "5c5a58"]), (0, sgn * (HY + 0.5) * (1 - f), EAVE + (RIDGE - EAVE) * f + 0.08), (W + 1.2, ln / 14 + 0.02, 0.16))
            o.rotation_euler = (ang if sgn < 0 else -ang, 0, 0)
        for j in range(26):  # a few lighter shingles for variety
            x = R2.uniform(-HX, HX)
            f = R2.uniform(0.1, 0.9)
            o = tbox("6b6a70", (x, sgn * (HY + 0.5) * (1 - f), EAVE + (RIDGE - EAVE) * f + 0.18), (R2.uniform(0.3, 0.6), 0.3, 0.05))
            o.rotation_euler = (ang if sgn < 0 else -ang, 0, 0)
    tbox("3a2412", (0, 0, RIDGE + 0.12), (W + 1.3, 0.28, 0.2))
    # chimney over the hearth, with a glow
    tbox("77716a", (-2.0, HY - 0.7, 4.9), (1.1, 1.0, 3.6))
    tbox("5d5852", (-2.0, HY - 0.7, 6.8), (1.3, 1.2, 0.2))
    tbox("140d0a", (-2.0, HY - 0.7, 6.92), (0.7, 0.6, 0.06))
    glow((-2.0, HY - 0.7, 7.3), 30.0, (1.0, 0.4, 0.1))
    # front (-y) face: door with steps and windows; +x face: windows and the hanging sign
    tbox("3a2412", (-2.4, -HY - 0.02, 1.2), (1.5, 0.22, 2.5))
    tbox("6a4426", (-2.4, -HY - 0.12, 1.1), (1.2, 0.1, 2.2))
    for k in range(5):
        tbox("5d5852", (-2.4, -HY - 0.5 - k * 0.32, 0.4 - k * 0.1), (1.7, 0.34, 0.2 + k * 0.0))
    cyl("bronze", (-2.0, -HY - 0.2, 1.1), 0.06, 0.08, rot=(math.pi / 2, 0, 0))
    glow((-2.4, -HY - 1.2, 2.3), 20.0)
    for wx in (0.6, 3.0, 5.0):
        pane(wx, -HY - 0.06, 1.55, False)
    for wy in (-2.6, 0.2, 2.6):
        pane(HX + 0.12, wy, 1.55, True)
    # hanging sign on a bracket at the corner of the +x face
    tbox("3a2412", (HX + 0.7, -HY + 0.15, 2.3), (1.5, 0.12, 0.12))
    tbox("3a2412", (HX + 0.1, -HY + 0.15, 1.9), (0.14, 0.14, 1.0))
    tbox("7b4a24", (HX + 1.2, -HY + 0.15, 1.75), (0.14, 1.1, 0.8))
    cyl("bronze", (HX + 1.3, -HY + 0.15, 1.75), 0.2, 0.4)
    cyl("bone", (HX + 1.3, -HY + 0.15, 1.99), 0.22, 0.08)
    glow((HX + 1.6, -HY + 0.15, 2.5), 14.0)
    # yard: lanterns on posts, a campfire ring, barrels, tables, a log pile
    for px, py in ((HX + 1.6, -HY - 1.2), (-3.5, -HY - 2.8), (HX + 2.6, 3.0), (-HX - 1.5, -3.0)):
        tbox("3a2412", (px, py, 0.8), (0.14, 0.14, 1.6))
        tbox("2a2a2a", (px, py, 1.7), (0.3, 0.3, 0.34))
        C.assign(tbox("ffcf80", (px, py, 1.7), (0.2, 0.2, 0.24)), mat("flame"))
        glow((px, py, 1.9), 30.0)
    fx, fy = 4.0, -8.0
    for k in range(10):
        t = k * math.tau / 10
        tbox("6c665c", (fx + math.cos(t) * 0.8, fy + math.sin(t) * 0.8, 0.12), (0.4, 0.4, 0.3))
    for k in range(6):
        flame((fx + R2.uniform(-0.25, 0.25), fy + R2.uniform(-0.25, 0.25), 0.2 + 0.1 * (k % 3)), 2.4)
    glow((fx, fy, 0.9), 150.0, (1.0, 0.5, 0.15))
    for bx, by in ((HX + 0.8, 1.2), (HX + 0.8, 2.0), (HX + 0.8, 1.6)):
        cyl("wood", (bx, by, 0.4 + (0.62 if by == 1.6 else 0)), 0.3, 0.8, rot=(0, 0, 0))
    table(-6.0, -7.0)
    for dx, dy in ((-0.9, 0), (0.9, 0), (0, 0.9)):
        stool(-6.0 + dx, -7.0 + dy)
    for k in range(4):  # log pile by the wall
        for j in range(3 - (k == 3)):
            cyl("wood", (-HX - 0.5, -2.5 + j * 0.34, 0.2 + k * 0.32), 0.17, 1.4, rot=(math.pi / 2, 0, 0))
    for _ in range(60):  # grass and shrubs
        x, y = R2.uniform(-10, 13), R2.uniform(-11, 7)
        if abs(x) < HX + 1.0 and abs(y) < HY + 1.0:
            continue
        tbox(R2.choice(["2c4a28", "355a2e", "27401f"]), (x, y, 0.1), (R2.uniform(0.3, 0.7), R2.uniform(0.3, 0.7), R2.uniform(0.15, 0.5)))




def main2():
    out = sys.argv[sys.argv.index("--") + 1]
    C.reset()
    OLD.set_metal(None)
    s = bpy.context.scene
    s.cycles.samples = 40
    s.cycles.use_denoising = True
    cam = C.camera(1480, 1160, base_from_bottom=540, ss=1)
    cam.data.ortho_scale *= 0.62
    C.lights(strength=1.2, warm=True)
    exterior()
    V.voxelize([o for o in bpy.data.objects if o.type == "MESH" and not o.is_shadow_catcher], 0.04, world=True)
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


main2()
