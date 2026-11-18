"""Preview of the redesigned hero (tools/blender/hero_model.py), standing, at game size.
Row 1: clothes + hair + longsword from all 8 directions. Row 2: each outfit front (SE) and
back (NW), and the other heads.

    blender -b --python tools/blender/hero_model_preview.py -- <out.png> <work_dir>
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import hero_anims as H  # noqa: E402
import hero_model as M  # noqa: E402
import render_characters as R  # noqa: E402
import voxelize as V  # noqa: E402

F = 256


def render(parts, row, path):
    R._mats.clear()
    M._mats.clear()
    C.reset()
    scene = bpy.context.scene
    scene.cycles.samples = 16
    cam = C.camera(F, F, base_from_bottom=F - 196, ss=1)
    cam.data.ortho_scale /= 2
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(18.0)
    rig = R.Rig(M.HERO)
    M.add_skirt(rig)
    for fn in parts:
        fn(rig)
    V.voxelize([o for o in bpy.data.objects if o.type == "MESH"], 0.0225)
    rig.pose(H.ANIMS["stance"][1](M.HERO, 0), R.row_yaws(cam)[row])
    M.drive_skirt(rig)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return C.load_rgba(path)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, work = argv[0], argv[1]
    os.makedirs(work, exist_ok=True)
    base = [M.body_clothes, M.head_hair, R.weapon_longsword]
    row1 = [render(base, r, os.path.join(work, f"d{r}.png")) for r in range(8)]
    combos = [([M.body_clothes, M.head_hair], 5), ([M.body_clothes, M.head_hair], 1),
              ([M.body_leather, M.head_hair, R.weapon_shortsword], 5), ([M.body_leather, M.head_hair], 1),
              ([M.body_steel, M.head_hair, R.weapon_longsword], 5), ([M.body_steel, M.head_hair], 1),
              ([M.body_clothes, M.head_bald], 5), ([M.body_clothes, M.head_hood], 5)]
    row2 = [render(p, r, os.path.join(work, f"c{k}.png")) for k, (p, r) in enumerate(combos)]
    sheet = np.zeros((F * 2, F * 8, 4), dtype=np.float32)
    sheet[..., 0:3] = (0.12, 0.11, 0.09)
    sheet[..., 3] = 1.0
    for y, row in ((0, row1), (F, row2)):
        for i, img in enumerate(row):
            reg = sheet[y:y + F, i * F:(i + 1) * F]
            a = img[..., 3:4]
            reg[..., 0:3] = img[..., 0:3] * a + reg[..., 0:3] * (1.0 - a)
    C.save_rgba(sheet, out)
    print("hero ->", out, flush=True)


main()
