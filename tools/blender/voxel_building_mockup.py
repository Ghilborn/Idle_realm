"""Mock-up of a voxel building with a real 3D tiled roof (several faces at different
angles: an L of two gables, a dormer, a chimney), with the voxel hero beside it for scale.

    blender -b --python tools/blender/voxel_building_mockup.py -- <out.png> <sheets_dir>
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
import voxelize as V  # noqa: E402

V3 = mathutils.Vector
VOXEL = 0.022727
K = 2
W_PX, H_PX = 768, 768
rng = C.rng(42)

argv = sys.argv[sys.argv.index("--") + 1:]
out, sheets = argv[0], argv[1]

C.reset()
scene = bpy.context.scene
scene.cycles.samples = 16
cam = C.camera(W_PX, H_PX, base_from_bottom=200, ss=1)
cam.data.ortho_scale /= K
C.lights()
C.shadow_catcher(size=14.0)

M = {
    "plaster": C.noise_material("plaster", [(0.0, "#bfb294"), (1.0, "#ddd2b6")], scale=6.0, bump=0.0),
    "timber": C.noise_material("timber", [(0.0, "#2a1a10"), (1.0, "#4a3020")], scale=8.0, bump=0.0),
    "stone": C.noise_material("stone", [(0.0, "#4e4b45"), (0.5, "#6e6a62"), (1.0, "#8c877c")], scale=9.0, bump=0.0),
    "door": C.noise_material("door", [(0.0, "#3a2414"), (1.0, "#5e3c22")], scale=10.0, bump=0.0),
    "glass": C.flat_material("glass", "#1a2228", 0.2),
    "board": C.flat_material("board", "#2a1e16", 0.9),
    "tiles": [C.noise_material(f"tile{k}", cols, scale=12.0, bump=0.0) for k, cols in enumerate((
        [(0.0, "#6e2a1c"), (1.0, "#9a4430")], [(0.0, "#7a3422"), (1.0, "#a85238")], [(0.0, "#5e2618"), (1.0, "#8a3c2a")]))],
}


def box(size, at, mat, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    o = bpy.context.active_object
    o.scale = size
    o.location = at
    o.rotation_euler = rot
    if parent:
        o.parent = parent
    C.assign(o, mat)
    return o


def prism(pts, depth, mat, parent=None):
    """A gable end: polygon `pts` in local XZ, extruded `depth` along Y."""
    bm_verts = [(x, -depth / 2, z) for x, z in pts] + [(x, depth / 2, z) for x, z in pts]
    n = len(pts)
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    me = bpy.data.meshes.new("prism")
    me.from_pydata(bm_verts, [], faces)
    o = bpy.data.objects.new("prism", me)
    scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    C.assign(o, mat)
    return o


def wing(at, rot_z, length, depth, wall_h, rise, door=False):
    """One timber-framed block with a tiled gable roof, built along its local X."""
    g = bpy.data.objects.new("wing", None)
    scene.collection.objects.link(g)
    g.location = at
    g.rotation_euler = (0, 0, rot_z)
    # Stone footing, plaster walls, timber frame.
    box((length + 0.1, depth + 0.1, 0.4), (0, 0, 0.2), M["stone"], parent=g)
    box((length, depth, wall_h - 0.4), (0, 0, 0.4 + (wall_h - 0.4) / 2), M["plaster"], parent=g)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((0.16, 0.16, wall_h - 0.4), (sx * length / 2, sy * depth / 2, 0.4 + (wall_h - 0.4) / 2), M["timber"], parent=g)
    for sy in (-1, 1):
        box((length + 0.1, 0.12, 0.14), (0, sy * (depth / 2 + 0.02), 1.45), M["timber"], parent=g)
        box((length + 0.1, 0.12, 0.16), (0, sy * (depth / 2 + 0.02), wall_h - 0.05), M["timber"], parent=g)
        for k in range(int(length / 0.9) + 1):
            x = -length / 2 + 0.45 + k * 0.9
            if x > length / 2 - 0.2:
                break
            box((0.11, 0.1, wall_h - 0.5), (x, sy * (depth / 2 + 0.02), 0.4 + (wall_h - 0.4) / 2), M["timber"], parent=g)
    # Windows on the front (-Y) wall; a door in the middle if asked.
    for x in (-length / 2 + 0.7, length / 2 - 0.7):
        box((0.5, 0.06, 0.6), (x, -depth / 2 - 0.03, 1.95), M["glass"], parent=g)
        box((0.62, 0.1, 0.08), (x, -depth / 2 - 0.05, 1.62), M["timber"], parent=g)
        box((0.08, 0.1, 0.62), (x, -depth / 2 - 0.05, 1.95), M["timber"], parent=g)
    if door:
        box((0.7, 0.08, 1.45), (0, -depth / 2 - 0.04, 0.4 + 0.72), M["door"], parent=g)
        box((0.86, 0.12, 0.12), (0, -depth / 2 - 0.05, 1.92), M["timber"], parent=g)
    # Gable ends.
    half = depth / 2 + 0.05
    for sx in (-1, 1):
        p = prism([(-half, wall_h), (half, wall_h), (0, wall_h + rise)], 0.14, M["plaster"], parent=g)
        p.rotation_euler = (0, 0, math.pi / 2)
        p.location = (sx * length / 2, 0, 0)
    # The roof: boards, then overlapping rows of tiles on both slopes, ridge caps.
    over = 0.28
    run = depth / 2 + over
    slope = math.atan2(rise + over * rise / (depth / 2), run)
    span = math.hypot(run, rise + over * rise / (depth / 2))
    eave_z = wall_h - over * rise / (depth / 2)
    for sy in (-1, 1):
        mid = V3((0, sy * run / 2, eave_z + (wall_h + rise - eave_z) / 2))
        box((length + 2 * over, span, 0.05), mid, M["board"], rot=(-sy * slope, 0, 0), parent=g)
        tl, tw, tt = 0.3, 0.22, 0.045
        rows = int(span / (tl * 0.72))
        for rw in range(rows):
            v = 0.15 + rw * tl * 0.72
            if v > span - 0.05:
                break
            cols = int((length + 2 * over) / tw)
            for cl in range(cols):
                x = -(length + 2 * over) / 2 + tw / 2 + cl * tw + (tw / 2 if rw % 2 else 0.0)
                if x > (length + 2 * over) / 2 - tw / 2:
                    continue
                y = sy * (run - v * math.cos(slope))
                z = eave_z + v * math.sin(slope) + 0.05
                tilt = -sy * (slope - math.radians(6) + rng.uniform(-0.03, 0.03))
                box((tw * 0.94, tl, tt), (x, y, z), rng.choice(M["tiles"]), rot=(tilt, 0, rng.uniform(-0.03, 0.03)), parent=g)
    for k in range(int((length + 2 * over) / 0.26)):
        x = -(length + 2 * over) / 2 + 0.13 + k * 0.26
        c = C.cylinder(0.07, 0.24, (x, 0, wall_h + rise + 0.04), rotation=(0, math.pi / 2, 0), verts=8)
        c.parent = g
        C.assign(c, M["tiles"][0])
    return g


# An L-shaped house: a long main block, a lower wing coming toward the viewer.
main = wing((0, 0, 0), 0.0, 3.4, 2.2, 2.6, 1.5, door=True)
wing((1.25, -1.9, 0), math.pi / 2, 1.8, 1.9, 2.4, 1.25)
# A dormer on the main roof's back-left slope and a stone chimney.
box((0.12, 0.12, 0.12), (0, 0, 0), M["board"])  # keeps the scene non-empty if trimmed
dorm = bpy.data.objects.new("dormer", None)
scene.collection.objects.link(dorm)
dorm.location = (-0.9, -0.55, 3.0)
box((0.7, 0.6, 0.6), (0, 0, 0), M["plaster"], parent=dorm)
box((0.4, 0.06, 0.38), (0, -0.31, 0.0), M["glass"], parent=dorm)
for sy in (-1, 1):
    for k in range(4):
        box((0.9, 0.22, 0.04), (0, sy * (0.16 + k * 0.05) - 0.0, 0.36 + (3 - k) * 0.06 - 0.02 * k), M["tiles"][k % 3],
            rot=(-sy * math.radians(35), 0, 0), parent=dorm)
box((0.5, 0.5, 1.9), (-1.2, 0.55, 3.6), M["stone"])
box((0.6, 0.6, 0.12), (-1.2, 0.55, 4.58), M["stone"])

V.voxelize([o for o in bpy.data.objects if o.type == "MESH" and not o.is_shadow_catcher], VOXEL, world=True)
path = out + ".raw.png"
scene.render.filepath = path
bpy.ops.render.render(write_still=True)

# Paste the hero (facing SE, standing) by the door, in front of the house.
img = C.load_rgba(path)
f = 256
hero = None
for name in ("clothes", "male_head1", "longsword"):
    layer = C.load_rgba(os.path.join(sheets, f"{name}.png"))[5 * f:6 * f, 0:f]
    if hero is None:
        hero = layer.copy()
    else:
        a = layer[..., 3:4]
        hero[..., 0:3] = layer[..., 0:3] * a + hero[..., 0:3] * (1.0 - a)
        hero[..., 3:4] = a + hero[..., 3:4] * (1.0 - a)
uv = world_to_camera_view(scene, cam, V3((0.2, -3.2, 0.0)))
px, py = int(uv.x * W_PX), int((1.0 - uv.y) * H_PX)
x0, y0 = px - 128, py - 196
a = hero[..., 3:4]
region = img[y0:y0 + f, x0:x0 + f]
region[..., 0:3] = hero[..., 0:3] * a + region[..., 0:3] * (1.0 - a)
region[..., 3:4] = a + region[..., 3:4] * (1.0 - a)
bg = np.zeros_like(img)
bg[..., 0:3] = (0.12, 0.11, 0.09)
bg[..., 3] = 1.0
al = img[..., 3:4]
bg[..., 0:3] = img[..., 0:3] * al + bg[..., 0:3] * (1.0 - al)
C.save_rgba(bg, out)
print("building ->", out, flush=True)
