"""Mock-up of a voxel mine chamber: rough rock walls around the floor (full height at the
back, cut low at the front so the hero stays in view), ore veins, timber props, torches.

    blender -b --python tools/blender/voxel_mine_mockup.py -- <out.png> <sheets_dir>
"""
import math
import os
import sys

import bpy
import mathutils
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import voxel_props as P  # noqa: E402
import voxel_props_interior as PI  # noqa: E402
import voxelize as V  # noqa: E402

V3 = mathutils.Vector
argv = sys.argv[sys.argv.index("--") + 1:]
out, sheets = argv[0], argv[1]
MODE = argv[2] if len(argv) > 2 else "low"  # low: cut-down front walls; open: none; full: full height
W_PX, H_PX = 1600, 1200
N = 13
r = C.rng(9)

C.reset()
scene = bpy.context.scene
scene.cycles.samples = 16
cam = C.camera(W_PX, H_PX, base_from_bottom=H_PX // 2 - 60, ss=1)
cam.data.ortho_scale /= 2
C.lights(strength=0.35)
P.COLS["gravel"] = [(0.0, "#1e1a16"), (0.5, "#2e2822"), (1.0, "#433a30")]
P.COLS["mine_rock"] = [(0.0, "#24211d"), (0.5, "#3a3530"), (1.0, "#5a524a")]
P.COLS["mine_rock2"] = [(0.0, "#2a2620"), (0.5, "#433c34"), (1.0, "#625848")]

# The chamber: a lumpy blob of floor cells.
floor = set()
for x in range(N):
    for y in range(N):
        d = math.hypot((x - 6) / 5.0, (y - 6) / 4.2) + r.uniform(-0.12, 0.12)
        if d < 1.0:
            floor.add((x, y))
off = (-6.0, -6.0)


def place(fn, x, y, rz=0.0):
    before = set(bpy.data.objects)
    fn()
    for o in set(bpy.data.objects) - before:
        if o.parent is None:
            o.location = o.location + V3((x + off[0], y + off[1], 0))
            if rz:
                o.rotation_euler.z += rz


for (x, y) in floor:
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(x + off[0], y + off[1], 0))
    C.assign(bpy.context.active_object, P.mat("gravel"))
walls = set()
for (x, y) in floor:
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            c = (x + dx, y + dy)
            if c not in floor:
                walls.add(c)
for (x, y) in walls:
    # Faces the camera (seen from +x, -y) when floor lies on its +x or -y side: keep it tall.
    back = (x + 1, y) in floor or (x, y - 1) in floor or (x + 1, y - 1) in floor
    front = (x - 1, y) in floor or (x, y + 1) in floor
    tall = 1.5 + r.uniform(-0.2, 0.35)
    low = 0.45 + r.uniform(0, 0.2)
    if back and not front:
        h = tall
    elif MODE == "open":
        continue
    else:
        h = tall if MODE == "full" else low
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x + off[0], y + off[1], h / 2))
    o = bpy.context.active_object
    o.scale = (1.05, 1.05, h)
    C.roughen(o, amount=0.18, scale=3.5, seed=x * 31 + y, levels=2, simple=True)
    C.assign(o, P.mat(r.choice(("mine_rock", "mine_rock2"))))
    if back and not front and r.random() < 0.3:
        for k in range(6):
            P.ball("copper", (x + off[0] + r.uniform(-0.3, 0.3), y + off[1] - 0.5, r.uniform(0.4, h - 0.3)), r.uniform(0.07, 0.13))

# Props: ore rocks, timber supports, torches, a cart of ore on rails, crates.
place(P.ore_vein, 4, 6)
place(P.ore_vein, 8, 4)
place(P.stalagmite, 9, 8)
place(PI.crates, 3, 8)
for (x, y) in ((3, 4), (9, 3)):
    place(P.torch, x, y)
    lamp = bpy.data.lights.new("lamp", "POINT")
    lamp.energy = 260.0
    lamp.color = (1.0, 0.6, 0.3)
    lo = bpy.data.objects.new("lamp", lamp)
    lo.location = (x + off[0], y + off[1], 1.8)
    scene.collection.objects.link(lo)
for k in range(6):
    P.box("iron", (6 + off[0] - 0.3, 3 + k * 0.5 + off[1], 0.04), (0.06, 0.5, 0.06))
    P.box("iron", (6 + off[0] + 0.3, 3 + k * 0.5 + off[1], 0.04), (0.06, 0.5, 0.06))
    P.box("wood_d", (6 + off[0], 3 + k * 0.5 + off[1], 0.02), (0.8, 0.1, 0.04))
P.box("wood_d", (6 + off[0], 4.2 + off[1], 0.45), (0.7, 1.0, 0.5))
for k in range(5):
    P.ball("copper", (6 + off[0] + r.uniform(-0.2, 0.2), 4.2 + off[1] + r.uniform(-0.35, 0.35), 0.75), 0.12)
for (x, y) in ((2, 6), (5, 2)):
    P.box("wood", (x + off[0], y + off[1], 1.2), (0.16, 0.16, 2.4))

V.voxelize([o for o in bpy.data.objects if o.type == "MESH"], 0.022727, world=True)
path = out + ".raw.png"
scene.render.filepath = path
bpy.ops.render.render(write_still=True)

img = C.load_rgba(path)
f = 256
hero = None
for name in ("clothes", "male_head1", "pickaxe"):
    layer = C.load_rgba(os.path.join(sheets, f"{name}.png"))[5 * f:6 * f, 0:f]
    if hero is None:
        hero = layer.copy()
    else:
        a = layer[..., 3:4]
        hero[..., 0:3] = layer[..., 0:3] * a + hero[..., 0:3] * (1.0 - a)
uv = world_to_camera_view(scene, cam, V3((5.5 + off[0], 6.5 + off[1], 0.0)))
px, py = int(uv.x * W_PX), int((1.0 - uv.y) * H_PX)
region = img[py - 196:py - 196 + f, px - 128:px - 128 + f]
a = hero[..., 3:4]
region[..., 0:3] = hero[..., 0:3] * a + region[..., 0:3] * (1.0 - a)
bg = np.zeros_like(img)
bg[..., 3] = 1.0
al = img[..., 3:4]
bg[..., 0:3] = img[..., 0:3] * al
C.save_rgba(bg, out)
print("mine ->", out, flush=True)
