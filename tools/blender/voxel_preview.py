"""Preview a voxelized character in all 8 directions (stance), for approval.

    blender -b --python tools/blender/voxel_preview.py -- <out.png> <work_dir> <voxel_size>

Top strip: game size (128px frames). Bottom strip: the same, 3x larger.
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import render_characters as R  # noqa: E402
import voxelize as V  # noqa: E402


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, work, size = argv[0], argv[1], float(argv[2])
    k = int(argv[3]) if len(argv) > 3 else 1  # character size multiplier
    f = R.FRAME * k
    R._mats.clear()
    C.reset()
    scene = bpy.context.scene
    scene.cycles.samples = 32
    cam = C.camera(f, f, base_from_bottom=(R.FRAME - R.ANCHOR_Y) * k, ss=R.SS)
    cam.data.ortho_scale /= k  # same world view, k times the pixels
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(18.0)
    job = dict(build=R.HUMAN, parts=[(R.body_clothes, "body"), (R.head_hair, "body"), (R.weapon_longsword, "body")])
    rig = R.build_job(job)
    V.voxelize([o for o in bpy.data.objects if o.type == "MESH"], size)
    yaws = R.row_yaws(cam)
    for row in range(R.ROWS):
        rig.pose(R.ANIM_FUNCS["stance"](R.HUMAN, 0), yaws[row])
        rig.key(row + 1)
    scene.frame_start = 1
    scene.frame_end = R.ROWS
    os.makedirs(work, exist_ok=True)
    scene.render.filepath = os.path.join(work, "p_")
    bpy.ops.render.render(animation=True)

    small = np.zeros((f, f * R.ROWS, 4), dtype=np.float32)
    for row in range(R.ROWS):
        small[:, row * f:(row + 1) * f] = C.downsample(C.load_rgba(os.path.join(work, f"p_{row + 1:04d}.png")), R.SS)
    z = 3 if k == 1 else 2
    big = np.repeat(np.repeat(small, z, axis=0), z, axis=1)
    sheet = np.zeros((f * (1 + z), f * R.ROWS * z, 4), dtype=np.float32)
    sheet[..., 0:3] = (0.12, 0.11, 0.09)
    sheet[..., 3] = 1.0
    for img, y in ((small, 0), (big, f)):
        h, w = img.shape[:2]
        a = img[..., 3:4]
        sheet[y:y + h, 0:w, 0:3] = img[..., 0:3] * a + sheet[y:y + h, 0:w, 0:3] * (1.0 - a)
    C.save_rgba(sheet, out)
    print("preview ->", out, flush=True)


main()
