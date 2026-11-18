"""Gallery of voxel props, each with the hero beside it for scale.

    blender -b --python tools/blender/voxel_props_gallery.py -- <out.png> <work_dir> <sheets_dir> <set>
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import voxel_buildings as B  # noqa: E402
import voxel_props as P  # noqa: E402
import voxelize as V  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
out, work, sheets, which = argv[0], argv[1], argv[2], argv[3]
if which == "extra":
    import voxel_props_extra as PE  # noqa: E402
    props = PE.EXTRA
elif which == "interior":
    import voxel_props_interior as PI  # noqa: E402
    props = PI.INTERIOR
else:
    props = getattr(P, which.upper())
only = argv[4:]
if only:
    props = {k: v for k, v in props.items() if k in only}
CW, CH, BASE = 448, 640, 120
os.makedirs(work, exist_ok=True)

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

cells = []
for name, fn in props.items():
    C.reset()
    P._m.clear()
    B._mats.clear()
    scene = bpy.context.scene
    scene.cycles.samples = 16
    cam = C.camera(CW, CH, base_from_bottom=BASE, ss=1)
    cam.data.ortho_scale /= 2
    C.lights()
    C.shadow_catcher(size=6.0)
    fn()
    V.voxelize([o for o in bpy.data.objects if o.type == "MESH" and not o.is_shadow_catcher], 0.022727, world=True)
    path = os.path.join(work, f"{name}.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = C.load_rgba(path)
    # Hero to the left of the prop, standing on the same ground line, drawn behind it.
    canvas = np.zeros_like(img)
    hx, hy = 30, CH - BASE - 196 + 20
    canvas[hy:hy + f, hx:hx + f] = hero[:min(f, CH - hy), :]
    a = img[..., 3:4]
    canvas[..., 0:3] = img[..., 0:3] * a + canvas[..., 0:3] * (1.0 - a)
    canvas[..., 3:4] = a + canvas[..., 3:4] * (1.0 - a)
    cells.append(canvas)
    print("prop", name, flush=True)

cols = 8
rows = math.ceil(len(cells) / cols)
sheet = np.zeros((CH * rows, CW * cols, 4), dtype=np.float32)
sheet[..., 0:3] = (0.12, 0.11, 0.09)
sheet[..., 3] = 1.0
for i, img in enumerate(cells):
    y, x = (i // cols) * CH, (i % cols) * CW
    a = img[..., 3:4]
    sheet[y:y + CH, x:x + CW, 0:3] = img[..., 0:3] * a + sheet[y:y + CH, x:x + CW, 0:3] * (1.0 - a)
C.save_rgba(sheet, out)
print("props ->", out, flush=True)
