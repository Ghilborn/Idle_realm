"""Mock-up of a town street of varied voxel buildings at game sizes, hero for scale.

    blender -b --python tools/blender/voxel_town_mockup.py -- <out.png> <sheets_dir>
"""
import os
import sys

import bpy
import mathutils
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import voxel_buildings as B  # noqa: E402
import voxelize as V  # noqa: E402

V3 = mathutils.Vector
argv = sys.argv[sys.argv.index("--") + 1:]
out, sheets = argv[0], argv[1]
W_PX, H_PX = 3000, 2000
SHIFT = (-6.0, -5.0)

C.reset()
scene = bpy.context.scene
scene.cycles.samples = 16
cam = C.camera(W_PX, H_PX, base_from_bottom=H_PX // 2 - 150, ss=1)
cam.data.ortho_scale /= 2
C.lights()


def plane(x0, y0, x1, y1, z, m):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=((x0 + x1) / 2 + SHIFT[0], (y0 + y1) / 2 + SHIFT[1], z))
    o = bpy.context.active_object
    o.scale = (x1 - x0, y1 - y0, 1)
    C.assign(o, B.mat(m))


plane(-14, -8, 26, 20, 0.0, "grass")
plane(-14, -1, 26, 1, 0.01, "road")
plane(-2.6, 1, -0.6, 20, 0.01, "road")

TOWN = [
    (dict(name="tavern", w=7, d=5, storeys=2, walls="timber", roof="red", style="cross", jetty=True, chimneys=[(0.2, 0.6), (0.85, 0.6)],
          sign=True, shutters="wood_d", seed=1), (0, 1.6)),
    (dict(name="shop", w=6, d=4, storeys=2, walls="plaster", roof="blue", style="gable", awning="g", sign=True, seed=2), (8.2, 1.6)),
    (dict(name="smithy", w=5, d=4, storeys=1, walls="stone", roof="slate", style="hip", chimneys=[(0.75, 0.5)], awning="r", seed=3, rise=0.9),
     (15.4, 1.6)),
    (dict(name="townhouse", w=5, d=3, storeys=2, walls="ochre", roof="red", style="hip", chimneys=[(0.3, 0.5)], shutters="cloth_g", seed=4),
     (2.0, -4.8)),
    (dict(name="cottage", w=4, d=3, storeys=1, walls="wood", roof="thatch", style="gable", door="x", chimneys=[(0.3, 0.5)], seed=5, rise=1.1),
     (-7.0, 2.0)),
    (dict(name="cottage2", w=4, d=3, storeys=1, walls="timber", roof="thatch", style="hip", door="x", seed=6, rise=1.1), (-7.0, 6.4)),
    (dict(name="chapel", w=6, d=4, storeys=1, walls="stone", roof="slate", style="gable", door="x", tower=(0.85, 0.15), seed=7, rise=1.3),
     (-9.0, 10.8)),
    (dict(name="barn", w=6, d=5, storeys=1, walls="wood", roof="red", style="gable", door_w=1.6, seed=8, rise=1.0), (9.0, 8.4)),
]
for spec, (x, y) in TOWN:
    B.build(spec, (x + SHIFT[0], y + SHIFT[1]))
    print("built", spec["name"], flush=True)
V.voxelize([o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("Plane")], 0.022727, world=True)
print("voxelized", flush=True)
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
        hero[..., 3:4] = a + hero[..., 3:4] * (1.0 - a)
for hx, hy in ((11.5, -0.2), (19.0, -0.4)):
    uv = world_to_camera_view(scene, cam, V3((hx + SHIFT[0], hy + SHIFT[1], 0.0)))
    px, py = int(uv.x * W_PX), int((1.0 - uv.y) * H_PX)
    x0, y0 = px - 128, py - 196
    region = img[y0:y0 + f, x0:x0 + f]
    a = hero[..., 3:4]
    region[..., 0:3] = hero[..., 0:3] * a + region[..., 0:3] * (1.0 - a)
bg = np.zeros_like(img)
bg[..., 0:3] = (0.12, 0.11, 0.09)
bg[..., 3] = 1.0
al = img[..., 3:4]
bg[..., 0:3] = img[..., 0:3] * al + bg[..., 0:3] * (1.0 - al)
C.save_rgba(bg, out)
print("town ->", out, flush=True)
