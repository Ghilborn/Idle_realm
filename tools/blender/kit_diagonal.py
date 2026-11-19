"""Tier-1 still: 45-degree buildings at a crossroads of two diagonal streets, built from the 14.11
kit (the slum house and timber shop of kit_mockup.py, rotated 45 degrees as whole groups and
voxelized on the world grid), same camera and light, hero for scale.

    blender -b --python tools/blender/kit_diagonal.py -- <out.png> <characters_dir>

Screen geometry: +x goes down-right, +y up-right, so a street along (1,1) (x - y = c) runs
screen-horizontal and its fronts face the viewer; a street along (1,-1) (x + y = c) runs
screen-vertical and its fronts face screen-left/right, edge-on. Mitigations shown on the
screen-vertical street: plain edge-on (control), projecting porch with a face-on door, door hood
with a lantern, and a gable-turned house (door on the face-on end).
"""
import math
import os
import sys
import time

import bpy
import mathutils
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import kit_common as KC  # noqa: E402
import kit_pieces as K  # noqa: E402
import kit_slum as SL  # noqa: E402
import voxelize as V  # noqa: E402

V3 = mathutils.Vector
VOXEL = 0.022727
W_PX, H_PX, BASE = 768, 768, 300
argv = sys.argv[sys.argv.index("--") + 1:]
out, sheets = argv[0], argv[1]
t0 = time.time()

C.reset()
scene = bpy.context.scene
scene.cycles.samples = 8
scene.cycles.use_denoising = False
cam = C.camera(W_PX, H_PX, base_from_bottom=BASE, ss=1)
C.lights()
S = K.STOREY

# Reuse the approved tier-1 builders (storey, slum_house, shack, shop) from kit_mockup.py without
# running that script: exec their source in this namespace.
src = open(os.path.join(os.path.dirname(__file__), "kit_mockup.py"), encoding="utf-8").read()
exec(src[src.index("def storey("):src.index("def hall():")], globals())

D1 = V3((1, 1, 0)).normalized()   # screen-horizontal street direction
D2 = V3((1, -1, 0)).normalized()  # screen-vertical street direction


def place(builder, t_axis, t, s, theta):
    """Build a group at the origin, turn it by theta about Z and move it to t along one street
    and s across it. Returns the hero point the builder gave, transformed."""
    along, across = (D1, V3((-1, 1, 0)).normalized()) if t_axis == 1 else (D2, D1)
    pos = along * t + across * s
    snap = SL.snapshot()
    hero = builder()
    M = mathutils.Matrix.Translation(pos) @ mathutils.Matrix.Rotation(math.radians(theta), 4, "Z")
    for o in SL.since(snap):
        o.matrix_world = M @ o.matrix_world
    return (M @ V3((hero[0], hero[1], 0.0))) if hero else None


def porch_house():
    m = SL.mats()
    slum_house("P", -0.9, -0.9, 0.9, 0.9, m, jut=(0.35, 0.0), lean_deg=(0.0, 1.5))
    # Projecting porch on the street front; its door is in the side that faces the viewer once
    # the house is turned -45 degrees (local +X).
    SL.box_room("Pp", -0.5, -1.75, 0.4, -0.9, 0.0, S * 0.88, m, windows=("-y",), door="+x", low="-y")
    return (0.95, -1.4)


def hood_house():
    m = SL.mats()
    slum_house("Hh", -0.9, -0.9, 0.9, 0.9, m, jut=(0.35, 0.0), lean_deg=(0.0, -1.5))
    # Door hood on brackets with a hanging lantern, over the street door (local x = -0.45).
    z = 0.3 + K.DOOR_H + 0.12
    for x in (-0.82, -0.08):
        SL.strut(f"hb{x}", (x, -0.91, z - 0.45), (x, -1.45, z), m["frame"])
    SL.mono_roof("hood", -0.85, -1.5, -0.05, -0.9, z + 0.3, z, m, low="-y", over=0.08)
    K.box("lantern", -0.12, -1.5, z - 0.4, -0.02, -1.4, z - 0.25, m["glow"])
    return None


def gable_house():
    m = SL.mats()
    slum_house("G", -0.8, -1.0, 0.8, 1.0, m, jut=(0.35, 0.3), ridge="y", lean_deg=(1.0, 1.0))
    return None


def plain_house():
    m = SL.mats()
    slum_house("E", -0.9, -0.9, 0.9, 0.9, m, jut=(0.35, 0.0), lean_deg=(0.0, 2.0))
    return None


heroes = []
# Screen-horizontal street (t along D1): fronts face-on (turned 45 degrees).
heroes.append(place(shop, 1, -3.8, 3.1, 45.0))
place(shack, 1, 3.6, 2.7, 45.0)
# Screen-vertical street (t along D2, screen down): right side faces screen-left (-45).
# Spaced ~5 tiles apart: closer, each house hides the face-on wall of the one behind it.
place(gable_house, 2, 3.4, 2.4, 45.0)          # gable to the street, door on the face-on end
heroes.append(place(porch_house, 2, 8.6, 2.5, -45.0))  # porch, door face-on
place(hood_house, 2, 4.6, -2.6, 135.0)         # left side, faces screen-right: hood + lantern
place(plain_house, 2, 9.6, -2.6, 135.0)        # control: front door edge-on
heroes.append(V3((0.2, -0.3, 0)))              # at the crossroads

# Ground and streets (smooth: never voxelized).
ground = K.banded("diag_ground", [(0.0, "#231b12"), (1.0, "#3d3020")], scale=3.0)
street = K.banded("diag_street", [(0.0, "#3a342a"), (1.0, "#5e5646")], scale=40.0)
K.smooth(K.box("ground", -14, -14, -0.03, 14, 14, -0.01, ground))
for i, d in enumerate((D1, D2)):
    o = K.smooth(K.box(f"street{i}", -13, -1.5, -0.01, 13, 1.5, 0.004 + 0.004 * i, street))
    o.matrix_world = mathutils.Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z") @ o.matrix_world

t1 = time.time()
V.FILL = False
V.voxelize([o for o in bpy.data.objects if o.type == "MESH" and not o.get("smooth")], VOXEL, world=True)
for o in bpy.data.objects:
    if o.get("smooth"):
        K.recalc(o)
t2 = time.time()
tmp = out + ".raw.png"
C.render(tmp)
t3 = time.time()

img = C.load_rgba(tmp)
os.remove(tmp)
f = 128
hero = None
for name in ("clothes", "male_head1", "shortsword"):
    p = os.path.join(sheets, f"{name}.png")
    if os.path.exists(p):
        layer = C.load_rgba(p)[5 * f:6 * f, 0:f]
        if hero is None:
            hero = layer.copy()
        else:
            a = layer[..., 3:4]
            hero[..., 0:3] = layer[..., 0:3] * a + hero[..., 0:3] * (1.0 - a)
            hero[..., 3:4] = a + hero[..., 3:4] * (1.0 - a)
for hp in sorted([h for h in heroes if h is not None], key=lambda v: v.x - v.y):
    uv = world_to_camera_view(scene, cam, hp)
    px, py = int(uv.x * W_PX), int((1.0 - uv.y) * H_PX)
    x0, y0 = px - 64, py - 98
    if 0 <= x0 and x0 + f <= W_PX and 0 <= y0 and y0 + f <= H_PX:
        region = img[y0:y0 + f, x0:x0 + f]
        a = hero[..., 3:4]
        region[..., 0:3] = hero[..., 0:3] * a + region[..., 0:3] * (1.0 - a)
        region[..., 3:4] = a + region[..., 3:4] * (1.0 - a)
bg = np.zeros_like(img)
bg[..., 0:3] = (0.075, 0.066, 0.05)
bg[..., 3] = 1.0
al = img[..., 3:4]
bg[..., 0:3] = img[..., 0:3] * al + bg[..., 0:3] * (1.0 - al)
C.save_rgba(bg, out)
print(f"saved {out}  build {t1 - t0:.1f}s voxelize {t2 - t1:.1f}s render {t3 - t2:.1f}s", flush=True)
