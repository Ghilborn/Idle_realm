"""The three riding horses (pony, riding horse, destrier with war dress) and the riding horse
in each of the seven coats, each facing SE mid-stride beside the hero for scale.

    blender -b --python tools/blender/horse_styles_preview.py -- <out.png> <sheets_dir>
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import render_characters as R  # noqa: E402
import voxel_animals as A  # noqa: E402
import voxelize as V  # noqa: E402

CW = 512
argv = sys.argv[sys.argv.index("--") + 1:]
out, sheets = argv[0], argv[1]
f = 256
hero = None
for name in ("clothes", "male_head1", "longsword"):
    layer = C.load_rgba(os.path.join(sheets, f"{name}.png"))[5 * f:6 * f, 0:f]
    if hero is None:
        hero = layer.copy()
    else:
        a = layer[..., 3:4]
        hero[..., 0:3] = layer[..., 0:3] * a + hero[..., 0:3] * (1.0 - a)
        hero[..., 3:4] = np.maximum(hero[..., 3:4], a)


def cell(build, name):
    C.reset()
    A._m.clear()
    scene = bpy.context.scene
    scene.cycles.samples = 16
    cam = C.camera(CW, CW, base_from_bottom=110, ss=1)
    cam.data.ortho_scale /= 2
    C.lights()
    C.shadow_catcher(size=6.0)
    yaw = R.row_yaws(cam)[5] + math.pi / 2
    build(yaw)
    V.voxelize([o for o in bpy.data.objects if o.type == "MESH" and not o.is_shadow_catcher], 0.022727, world=True)
    path = out + f".{name}.png"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = C.load_rgba(path)
    canvas = np.zeros_like(img)
    hy = CW - 110 - 196
    canvas[hy:hy + f, 0:f] = hero
    a = img[..., 3:4]
    canvas[..., 0:3] = img[..., 0:3] * a + canvas[..., 0:3] * (1.0 - a)
    canvas[..., 3:4] = np.maximum(canvas[..., 3:4], a)
    return canvas


row1 = [cell(lambda yaw, k=k: A.build(k, 0.15, yaw), k) for k in ("pony", "riding_horse", "destrier")]
row2 = [cell(lambda yaw, c=c: A.horse(A.Poser(yaw), 0.15, 0.0, c, saddle=True), "coat_" + c) for c in A.COATS]
sheet = np.zeros((CW * 2, CW * len(row2), 4), dtype=np.float32)
sheet[..., 0:3] = (0.12, 0.11, 0.09)
sheet[..., 3] = 1.0
for r, row in enumerate((row1, row2)):
    for i, img in enumerate(row):
        reg = sheet[r * CW:(r + 1) * CW, i * CW:(i + 1) * CW]
        a = img[..., 3:4]
        reg[..., 0:3] = img[..., 0:3] * a + reg[..., 0:3] * (1.0 - a)
C.save_rgba(sheet, out)
print("horses ->", out, flush=True)
