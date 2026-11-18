"""Mock-up of a voxel mountain massif (rock strata, moss low down, snow on the peaks) with
the hero at its foot for scale.

    blender -b --python tools/blender/voxel_mountain_mockup.py -- <out.png> <sheets_dir>
"""
import math
import os
import sys

import bmesh
import bpy
import mathutils
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import voxel_props as P  # noqa: E402
import voxelize as V  # noqa: E402

V3 = mathutils.Vector
argv = sys.argv[sys.argv.index("--") + 1:]
out, sheets = argv[0], argv[1]
W_PX, H_PX = 2000, 1600
S = 14.0  # footprint, units
G = 160  # grid steps

C.reset()
scene = bpy.context.scene
scene.cycles.samples = 16
cam = C.camera(W_PX, H_PX, base_from_bottom=420, ss=1)
cam.data.ortho_scale /= 2
C.lights()
P.COLS["strata"] = [(0.0, "#3a352e"), (0.4, "#5a5248"), (0.7, "#6e665a"), (1.0, "#8a8070")]
P.COLS["snow"] = [(0.0, "#c8ccd4"), (1.0, "#f2f4f8")]
P.COLS["moss2"] = [(0.0, "#26351c"), (1.0, "#3e5228")]
noise = mathutils.noise


def height(x, y):
    """Several peaks, ridged noise for crags and gullies, then terraced into cliff steps."""
    u, v = x / S, y / S
    mask = max(0.0, 1.0 - math.hypot(u, v) * 1.9)
    peaks = [(0.0, 0.0, 6.6), (0.2, -0.15, 5.6), (-0.2, 0.1, 5.2), (0.05, 0.25, 4.5), (-0.1, -0.25, 3.5)]
    h = 0.0
    for pu, pv, ph in peaks:
        h = max(h, ph * max(0.0, 1.0 - math.hypot(u - pu, v - pv) / 0.4) ** 0.95)
    ridged = 0.0
    for fr, amp in ((0.18, 2.4), (0.36, 1.2), (0.75, 0.55), (1.5, 0.25)):
        ridged += (1.0 - abs(noise.noise(V3((x * fr, y * fr, 1.7 + fr))))) ** 2 * amp
    h = (h + ridged * mask * 1.3) * min(1.0, mask * 3.0)
    if h > 5.6:
        h = 5.6 + (h - 5.6) * 0.3  # rugged crown, not a needle
    t = 0.42
    q = h / t
    s = max(0.0, min(1.0, ((q - math.floor(q)) - 0.55) / 0.45))
    return max(0.0, (math.floor(q) + s * s * (3 - 2 * s)) * t)


def field(name, zfn, keep, m, lift=0.0):
    """A closed heightfield solid (top surface + flat bottom) over the cells `keep` accepts."""
    bm = bmesh.new()
    step = S / G
    verts = {}
    for i in range(G + 1):
        for j in range(G + 1):
            x, y = -S / 2 + i * step, -S / 2 + j * step
            verts[(i, j)] = (bm.verts.new((x, y, zfn(x, y) + lift)), bm.verts.new((x, y, -0.01)))
    for i in range(G):
        for j in range(G):
            x, y = -S / 2 + (i + 0.5) * step, -S / 2 + (j + 0.5) * step
            if not keep(x, y):
                continue
            a, b, c, d = verts[(i, j)], verts[(i + 1, j)], verts[(i + 1, j + 1)], verts[(i, j + 1)]
            bm.faces.new((a[0], b[0], c[0], d[0]))
            bm.faces.new((d[1], c[1], b[1], a[1]))
    # Close the sides along the edge of the kept area.
    for e in [e for e in bm.edges if len(e.link_faces) == 1]:
        pass
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    C.assign(o, P.mat(m))
    return o


inside = lambda x, y: height(x, y) > 0.05  # noqa: E731
field("rock", height, inside, "strata")
field("snow", lambda x, y: height(x, y), lambda x, y: height(x, y) > 5.3, "snow", lift=0.06)
field("moss", lambda x, y: min(height(x, y), 1.4), lambda x, y: 0.05 < height(x, y) < 3.0, "moss2", lift=0.05)
bpy.ops.mesh.primitive_plane_add(size=S + 6, location=(0, 0, 0))
C.assign(bpy.context.active_object, P.mat("moss2"))

V.voxelize([o for o in bpy.data.objects if o.type == "MESH" and o.name != "Plane"], 0.022727, world=True)
path = out + ".raw.png"
scene.render.filepath = path
bpy.ops.render.render(write_still=True)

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
uv = world_to_camera_view(scene, cam, V3((3.5, -6.5, 0.0)))
px, py = int(uv.x * W_PX), int((1.0 - uv.y) * H_PX)
region = img[py - 196:py - 196 + f, px - 128:px - 128 + f]
a = hero[..., 3:4]
region[..., 0:3] = hero[..., 0:3] * a + region[..., 0:3] * (1.0 - a)
bg = np.zeros_like(img)
bg[..., 0:3] = (0.12, 0.11, 0.09)
bg[..., 3] = 1.0
al = img[..., 3:4]
bg[..., 0:3] = img[..., 0:3] * al + bg[..., 0:3] * (1.0 - al)
C.save_rgba(bg, out)
print("mountain ->", out, flush=True)
