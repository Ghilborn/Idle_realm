"""Plate armour (and the longsword hero) in every ore colour from data/gear.json, from the front
(SE) and the back (NW), at game size, in ladder order.

    blender -b --python tools/blender/ore_armor_preview.py -- <out.png> <work_dir>
"""
import json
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


def render(row, path):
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
    for fn in (M.body_steel, M.head_hair, R.weapon_longsword):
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
    gear = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "data", "gear.json")))
    metals = [(k, v) for k, v in gear.get("materials", {}).items() if isinstance(v, dict) and v.get("family") == "metal"]
    if not metals:
        for key, val in gear.items():
            if isinstance(val, dict):
                for k, v in val.items():
                    if isinstance(v, dict) and v.get("family") == "metal":
                        metals.append((k, v))
    metals = [(k, v) for k, v in metals if v.get("color")]
    print("ores:", [k for k, _ in metals], flush=True)
    rows = {0: [], 1: []}
    for k, v in metals:
        M.set_metal(v["color"], v.get("color2"))
        rows[0].append(render(5, os.path.join(work, f"{k}_f.png")))
        rows[1].append(render(1, os.path.join(work, f"{k}_b.png")))
    n = len(metals)
    sheet = np.zeros((F * 2, F * n, 4), dtype=np.float32)
    sheet[..., 0:3] = (0.12, 0.11, 0.09)
    sheet[..., 3] = 1.0
    for r in (0, 1):
        for i, img in enumerate(rows[r]):
            reg = sheet[r * F:(r + 1) * F, i * F:(i + 1) * F]
            a = img[..., 3:4]
            reg[..., 0:3] = img[..., 0:3] * a + reg[..., 0:3] * (1.0 - a)
    C.save_rgba(sheet, out)
    print("ore armour ->", out, flush=True)


main()
