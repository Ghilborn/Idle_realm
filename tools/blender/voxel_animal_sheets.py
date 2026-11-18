"""Animal sprite sheets: 8 rows (facing w, nw, n, ne, e, se, s, sw, like the hero) x
columns: stand 0, walk 1-6, graze 7-9 (the riding horse: stand and walk only).
Frames are 384px for cows and horses, 256px for sheep and chickens; the ground point sits
at (size/2, size - 60 * size/256).

    blender -b --python tools/blender/voxel_animal_sheets.py -- <out_dir> [kind ...]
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

BIG = ("cow", "cow_brown", "horse", "horse_grey", "mount")


def is_big(kind):
    return kind in BIG or kind.startswith("h_")


def frames_for(kind):
    out = [("stand", 0.0, 0.0)] + [("walk", k / 6.0, 0.0) for k in range(6)]
    if kind != "mount" and not kind.startswith("h_"):
        out += [("graze", 0.0, g) for g in (0.4, 0.75, 1.0)]
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = argv[0]
    kinds = argv[1:] or list(A.KINDS)
    os.makedirs(out_dir, exist_ok=True)
    for kind in kinds:
        size = 384 if is_big(kind) else 256
        base = int(60 * size / 256)
        cols = frames_for(kind)
        sheet = np.zeros((size * 8, size * len(cols), 4), dtype=np.float32)
        for row in range(8):
            for col, (_name, phase, graze) in enumerate(cols):
                C.reset()
                A._m.clear()
                scene = bpy.context.scene
                scene.cycles.samples = 16
                cam = C.camera(size, size, base_from_bottom=base, ss=1)
                cam.data.ortho_scale /= 2
                C.lights()
                yaw = R.row_yaws(cam)[row] + math.pi / 2  # animals face +X; characters +Y
                A.build(kind, phase, yaw, graze)
                V.voxelize([o for o in bpy.data.objects if o.type == "MESH"], 0.022727, world=True)
                path = os.path.join(out_dir, f"_{kind}.png")
                scene.render.filepath = path
                bpy.ops.render.render(write_still=True)
                sheet[row * size:(row + 1) * size, col * size:(col + 1) * size] = C.load_rgba(path)
            print(f"{kind} row {row}", flush=True)
        C.save_rgba(sheet, os.path.join(out_dir, f"{kind}.png"))
        print("sheet", kind, flush=True)


main()
