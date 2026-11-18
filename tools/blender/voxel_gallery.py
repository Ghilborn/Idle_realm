"""Gallery of voxel gear models for approval: one stance frame (facing SE) per item.

    blender -b --python tools/blender/voxel_gallery.py -- <out.png> <work_dir> <voxel> <scale>

Order: bodies (clothes, leather, steel), heads (hair, bald, hood), then each weapon.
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

ROW = 5  # facing SE


def items(kind="gear"):
    out = []
    if kind == "monsters":
        import render_monsters as M
        for name, job in M.jobs(R).items():
            out.append((name, job))
        return out
    for name, fn in R.BODIES.items():
        out.append((name, [R.head_hair, fn]))
    for name, fn in R.HEADS.items():
        out.append((name, [R.body_clothes, fn]))
    for name, fn in R.WEAPONS.items():
        out.append((name, [R.body_clothes, R.head_hair, fn]))
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, work, size, k = argv[0], argv[1], float(argv[2]), int(argv[3])
    kind = argv[4] if len(argv) > 4 else "gear"
    f = R.FRAME * k
    os.makedirs(work, exist_ok=True)
    frames = []
    for name, parts in items(kind):
        job = parts if isinstance(parts, dict) else dict(build=R.HUMAN, parts=[(p, "body") for p in parts])
        R._mats.clear()
        C.reset()
        scene = bpy.context.scene
        scene.cycles.samples = 32
        cam = C.camera(f, f, base_from_bottom=(R.FRAME - R.ANCHOR_Y) * k, ss=R.SS)
        cam.data.ortho_scale /= k
        C.lights()
        bpy.data.lights["Sun"].angle = math.radians(18.0)
        rig = R.build_job(job)
        V.voxelize([o for o in bpy.data.objects if o.type == "MESH"], size)
        rig.pose(R.ANIM_FUNCS["stance"](job["build"], 0), R.row_yaws(cam)[ROW])
        path = os.path.join(work, f"g_{name}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        frames.append(C.downsample(C.load_rgba(path), R.SS))
        print("gallery", name, flush=True)
    cols = 6
    rows = (len(frames) + cols - 1) // cols
    sheet = np.zeros((f * rows, f * cols, 4), dtype=np.float32)
    sheet[..., 0:3] = (0.12, 0.11, 0.09)
    sheet[..., 3] = 1.0
    for i, img in enumerate(frames):
        y, x = (i // cols) * f, (i % cols) * f
        a = img[..., 3:4]
        sheet[y:y + f, x:x + f, 0:3] = img[..., 0:3] * a + sheet[y:y + f, x:x + f, 0:3] * (1.0 - a)
    C.save_rgba(sheet, out)
    print("gallery ->", out, flush=True)


main()
