"""Preview of the hero's animations (facing SE), each with its weapon, one row per
animation, the frames side by side, at game size (256px frames).

    blender -b --python tools/blender/hero_anim_preview.py -- <out.png> <work_dir> [anim ...]
"""
import math
import os
import sys

import bpy
import mathutils
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import hero_anims as H  # noqa: E402
import render_characters as R  # noqa: E402
import voxelize as V  # noqa: E402

F = 256
ROW = 5  # facing SE


def add_fish_lines(rig, n):
    """One fishing line (with a red-and-white bobber) per frame that shows one, held in the
    right grip's frame; the caller shows each only on its own frame."""
    bpy.context.view_layer.update()
    g = rig.j["grip_r"]
    m = g.matrix_world.copy()
    line_mat = R.flat("line", "#e8e4d4")
    out = {}
    for i in range(n):
        pts = H.fish_line(i)
        if not pts:
            continue
        before = set(bpy.data.objects)
        w = [m @ mathutils.Vector(p) for p in pts]
        for a, b in zip(w, w[1:]):
            C.assign(C.branch(a, b, 0.006, 0.006, line_mat), line_mat)
        C.assign(C.ico(0.035, w[-1], 2), R.flat("bobber", "#c82a22"))
        C.assign(C.ico(0.022, w[-1] + mathutils.Vector((0, 0, 0.03)), 2), R.flat("bobber_w", "#f0ece0"))
        new = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
        bpy.ops.object.select_all(action="DESELECT")
        for o in new:
            o.select_set(True)
        bpy.context.view_layer.objects.active = new[0]
        bpy.ops.object.join()
        line = bpy.context.view_layer.objects.active
        line.parent = g
        line.matrix_parent_inverse = m.inverted()
        out[i] = line
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, work = argv[0], argv[1]
    global F
    for a in [a for a in argv if a.startswith("--frame=")]:
        F = int(a.split("=")[1])  # e.g. 512 for fishing: the rod and line reach far
    argv = [a for a in argv if not a.startswith("--frame=")]
    names = argv[2:] or list(H.ANIMS)
    os.makedirs(work, exist_ok=True)
    rows = []
    for name in names:
        n, fn = H.ANIMS[name]
        weapon = H.PREVIEW_WEAPON[name]
        R._mats.clear()
        C.reset()
        scene = bpy.context.scene
        scene.cycles.samples = 16
        cam = C.camera(F, F, base_from_bottom=60 * F // 256 if F > 256 else F - 196, ss=1)
        cam.data.ortho_scale /= 2
        C.lights()
        bpy.data.lights["Sun"].angle = math.radians(18.0)
        parts = [(R.body_clothes, "body"), (R.head_hair, "body")]
        if weapon:
            parts.append((R.WEAPONS[weapon], "body"))
        rig = R.build_job(dict(build=R.HUMAN, parts=parts))
        lines = add_fish_lines(rig, n) if name == "fish" else {}
        V.voxelize([o for o in bpy.data.objects if o.type == "MESH"], 0.0225)
        yaw = R.row_yaws(cam)[ROW]
        for i in range(n):
            rig.pose(fn(R.HUMAN, i), yaw)
            if name in H.TWO_HAND:
                bpy.context.view_layer.update()
                target = rig.j["grip_r"].matrix_world @ mathutils.Vector(H.TWO_HAND[name])
                H.solve_left_hand(rig, target)
            rig.key(i + 1)
            for k, o in lines.items():
                o.hide_render = k != i
                o.keyframe_insert("hide_render", frame=i + 1)
        scene.frame_start, scene.frame_end = 1, n
        scene.render.filepath = os.path.join(work, f"{name}_")
        bpy.ops.render.render(animation=True)
        rows.append(np.concatenate([C.load_rgba(os.path.join(work, f"{name}_{i + 1:04d}.png")) for i in range(n)], axis=1))
        print("anim", name, flush=True)
    width = max(r.shape[1] for r in rows)
    sheet = np.zeros((F * len(rows), width, 4), dtype=np.float32)
    sheet[..., 0:3] = (0.12, 0.11, 0.09)
    sheet[..., 3] = 1.0
    for k, r in enumerate(rows):
        reg = sheet[k * F:(k + 1) * F, :r.shape[1]]
        a = r[..., 3:4]
        reg[..., 0:3] = r[..., 0:3] * a + reg[..., 0:3] * (1.0 - a)
    C.save_rgba(sheet, out)
    print("preview ->", out, flush=True)


main()
