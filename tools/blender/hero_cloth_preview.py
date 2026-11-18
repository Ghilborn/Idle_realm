"""Preview of capes and robes: for each outfit, standing front (SE) and back (NW), then
8 frames of the run (SE) to show the cloth moving.

    blender -b --python tools/blender/hero_cloth_preview.py -- <out.png> <work_dir>
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import hero_anims as H  # noqa: E402
import hero_cloth as CL  # noqa: E402
import hero_model as M  # noqa: E402
import render_characters as R  # noqa: E402
import voxelize as V  # noqa: E402

F = 256
OUTFITS = [
    ("clothes", "male_head1", "travel", "longsword"),
    ("robe_mage", "male_head1", "mage", "greatstaff"),
    ("leather_armor", "male_head3", "ranger", "longbow"),
    ("robe_mage", "male_head2", None, None),
    ("robe_priest", "male_head1", "capelet", "staff"),
]


def row(body, head, cape_style, weapon, work, tag):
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
    M.BODIES[body](rig)
    M.HEADS[head](rig)
    if weapon:
        R.WEAPONS[weapon](rig)
    cape = CL.build_cape(rig, cape_style) if cape_style else None
    V.voxelize([o for o in bpy.data.objects if o.type == "MESH"], 0.0225)
    yaws = R.row_yaws(cam)
    plan = [("stance", 5, 0), ("stance", 1, 0)] + [("run", 5, i) for i in range(0, 16, 2)]
    sims = {}
    for anim, r in {(a, r) for a, r, _ in plan}:
        n, fn = H.ANIMS[anim]

        def pose_frame(i, fn=fn, r=r):
            rig.pose(fn(M.HERO, i), yaws[r])
            M.drive_robe(rig)
        sims[(anim, r)] = cape.simulate(rig, pose_frame, n, loop=True, run=anim == "run") if cape else None
    for f, (anim, r, i) in enumerate(plan):
        n, fn = H.ANIMS[anim]
        rig.pose(fn(M.HERO, i), yaws[r])
        M.drive_robe(rig)
        rig.key(f + 1)
        if cape:
            cape.apply(rig, sims[(anim, r)][i])
            cape.key(f + 1)
    scene.frame_start, scene.frame_end = 1, len(plan)
    scene.render.filepath = os.path.join(work, f"{tag}_")
    bpy.ops.render.render(animation=True)
    return np.concatenate([C.load_rgba(os.path.join(work, f"{tag}_{k + 1:04d}.png")) for k in range(len(plan))], axis=1)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, work = argv[0], argv[1]
    os.makedirs(work, exist_ok=True)
    rows = [row(*o, work, f"r{k}") for k, o in enumerate(OUTFITS)]
    sheet = np.zeros((F * len(rows), rows[0].shape[1], 4), dtype=np.float32)
    sheet[..., 0:3] = (0.12, 0.11, 0.09)
    sheet[..., 3] = 1.0
    for k, r in enumerate(rows):
        reg = sheet[k * F:(k + 1) * F]
        a = r[..., 3:4]
        reg[..., 0:3] = r[..., 0:3] * a + reg[..., 0:3] * (1.0 - a)
    C.save_rgba(sheet, out)
    print("cloth ->", out, flush=True)


main()
