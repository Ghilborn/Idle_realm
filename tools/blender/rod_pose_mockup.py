"""Tier-1 mock-up: the hero's fishing-rod pose (hold up like an angler), 8 facings.

Rows: the current stance, then the proposed wait / nibble / fight / hoist, for the male hero,
then the proposed wait and fight for the female hero. The rod is built bent in segments here
(mock-up only; the real rod would get one bent variant per animation).

    blender -b --python tools/blender/rod_pose_mockup.py -- <out.png> <work_dir>
"""
import math
import os
import sys

import bpy
import mathutils
import numpy as np

sys.path.append(os.path.dirname(__file__))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hero_base"))
import common as C  # noqa: E402
import hero_anims as H  # noqa: E402
import render_characters as R  # noqa: E402
import rig as HR  # noqa: E402
import voxelize as V  # noqa: E402

F = 512
BEND_SIGN = -1.0

# name: (right arm shoulder/elbow/hand X degrees, left-hand reach, rod bend radians, chest lean)
# The rod points along the grip's +Y; forward-and-up angle ~ shoulder + elbow + hand.
POSES = {
    "current": None,
    "wait": dict(sr=(34, -6), er=72, hr=-56, bend=0.30, lean=-3),
    "nibble": dict(sr=(34, -6), er=72, hr=-52, bend=0.50, lean=-2),
    "fight": dict(sr=(40, -6), er=80, hr=-52, bend=1.00, lean=-10),
    "hoist": dict(sr=(75, -6), er=70, hr=-40, bend=0.45, lean=-14),
}


def rod(rig, bend):
    """The cane rod in the right grip's frame, bent toward the water in segments; returns its objects."""
    g = rig.j["grip_r"]
    cane = C.bark_material("cane", ("#6a4a1e", "#9a7438", "#c09a52", "#d8b870"))
    objs = [R.cyl(g, 0.026, 0.2, R.cloth("grip", R.BELT), loc=(0, 0.04, 0), rot=(math.radians(-90), 0, 0), tag="weapon"),
            R.cyl(g, 0.036, 0.045, R.metal("reel", "#8a8e94", roughness=0.35), loc=(0.045, 0.14, 0), rot=(0, math.radians(90), 0), tag="weapon")]
    n, y, z, s0 = 14, 0.15, 0.0, 0.0
    total = 1.78
    seg = total / n
    for k in range(n):
        s = (k + 0.5) / n
        th = BEND_SIGN * bend * s * s * 1.6  # the bend grows toward the tip
        rad = 0.018 - 0.008 * s
        cy, cz = math.cos(th), math.sin(th)
        objs.append(R.cyl(g, rad, seg * 1.08, cane, loc=(0, y + cy * seg / 2, z + cz * seg / 2), rot=(th - math.radians(90), 0, 0), tag="weapon", verts=8))
        y += cy * seg
        z += cz * seg
    return objs


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, work = argv[0], argv[1]
    os.makedirs(work, exist_ok=True)
    sheets = []
    for sex, names in (("m", list(POSES)), ("f", ["wait", "fight"])):
        R._mats.clear()
        C.reset()
        scene = bpy.context.scene
        scene.cycles.samples = 16
        cam = C.camera(F, F, base_from_bottom=120, ss=1)
        cam.data.ortho_scale /= 2
        C.lights()
        bpy.data.lights["Sun"].angle = math.radians(18.0)
        rig = HR.hero_rig(sex)
        HR.body(rig, sex, "clothes", "show")
        HR.hair(rig, sex, "tousled", "show")
        variants = {}
        for nm in names:
            if nm == "current":
                before = set(bpy.data.objects)
                R.weapon_fishing_rod(rig)
                variants[nm] = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
            else:
                variants[nm] = rod(rig, POSES[nm]["bend"])
        allm = [o for o in bpy.data.objects if o.type == "MESH"]
        V.voxelize(allm, 0.0225)
        yaws = R.row_yaws(cam)
        order, f = [], 1
        for nm in names:
            for row in range(8):
                if nm == "current":
                    p = H.ANIMS["stance"][1](rig.b, 0)
                else:
                    c = POSES[nm]
                    p = H._base(rig.b)
                    p.update(shoulder_r=(c["sr"][0], c["sr"][1], 0), elbow_r=(c["er"], 0, 0), hand_r=(c["hr"], 0, 0),
                             chest=(-(rig.b.hunch + c["lean"]), 0, 0), neck=(-(-rig.b.hunch * 0.7 + 4), 0, 0))
                rig.pose(p, yaws[row])
                if nm != "current":
                    bpy.context.view_layer.update()
                    target = rig.j["grip_r"].matrix_world @ mathutils.Vector((0, 0.24, 0))
                    H.solve_left_hand(rig, target)
                rig.key(f)
                for k, objs in variants.items():
                    for o in objs:
                        o.hide_render = k != nm
                        o.keyframe_insert("hide_render", frame=f)
                order.append((nm, row, f))
                f += 1
        scene.frame_start, scene.frame_end = 1, f - 1
        scene.render.filepath = os.path.join(work, sex + "_")
        bpy.ops.render.render(animation=True)
        rows = []
        for nm in names:
            fr = [C.load_rgba(os.path.join(work, f"{sex}_{ff:04d}.png")) for n2, r, ff in order if n2 == nm]
            rows.append((sex + " " + nm, np.concatenate(fr, axis=1)))
        sheets += rows
    W = sheets[0][1].shape[1]
    sheet = np.zeros((F * len(sheets), W, 4), dtype=np.float32)
    sheet[..., 0:3] = (0.58, 0.62, 0.66)
    sheet[..., 3] = 1.0
    for k, (label, arr) in enumerate(sheets):
        a = arr[..., 3:4]
        reg = sheet[k * F:(k + 1) * F]
        reg[..., 0:3] = arr[..., 0:3] * a + reg[..., 0:3] * (1.0 - a)
    C.save_rgba(sheet, out)
    print("saved", out, [s[0] for s in sheets], flush=True)


main()
