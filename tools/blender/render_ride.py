"""The hero's legs astride a horse: for every body, leg and boot layer one frame in each of 8 directions
("ride_hero_<sex>_<piece>"), drawn over the horse in game under the upper body of the standing sheets.
The far leg is hidden by a stand-in for the horse's barrel (a holdout).
KIT_ART_SCALE=1 blender -b --python tools/blender/render_ride.py -- assets/rendered/layers <work dir> [piece ...]"""
import math
import os
import shutil
import sys

import bpy
from mathutils import Vector

os.environ["RL_NO_MAIN"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
sys.path.append(os.path.join(HERE, "hero_base"))
import common as C  # noqa: E402
import render_characters as R  # noqa: E402
import render_layers as RL  # noqa: E402
import hero_model as OLD  # noqa: E402
import rig as HR  # noqa: E402
import voxelize as V  # noqa: E402

F = 256
LOWER = ("pelvis", "hip_l", "hip_r", "knee_l", "knee_r", "ankle_l", "ankle_r")
PREFIXES = ("base", "clothes", "legs_", "boots_", "robe_")
RIDE = {"hip_l": (46, 31, 0), "hip_r": (46, -31, 0), "knee_l": (-66, -12, 0), "knee_r": (-66, 12, 0),
        "ankle_l": (12, -6, 0), "ankle_r": (12, 6, 0)}


def barrel(z, radius=0.235):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=1.2, location=(0, 0, z), rotation=(math.pi / 2, 0, 0), vertices=24)
    o = bpy.context.active_object
    return o


def lower_only(rig):
    """Hides everything that hangs from the chest and above."""
    joints = {e: name for name, e in rig.j.items()}
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        p = o.parent
        while p is not None and p not in joints:
            p = p.parent
        if p is None or joints[p] not in LOWER:
            o.hide_render = True


def render(name, sex, piece, job, out_dir, work):
    R._mats.clear()
    OLD._mats.clear()
    if hasattr(HR.M, "_mats"):
        HR.M._mats.clear()
    C.reset()
    scene = bpy.context.scene
    scene.cycles.samples = 16
    cam = C.camera(F, F, base_from_bottom=60, ss=1)
    cam.data.ortho_scale *= C.ART_SCALE / 2.0
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(18.0)
    OLD.set_metal(None)
    rig = RL.build(job)
    V.voxelize([o for o in bpy.data.objects if o.type == "MESH" and not o.get("vox")], 0.0225)
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.is_holdout = o.get("role") == "hold"
    lower_only(rig)
    stand_in = barrel(rig.b.hip_z - 0.27)
    stand_in.is_holdout = True
    yaws = R.row_yaws(cam)
    d = os.path.join(work, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)

    def pose(row):
        rig.pose(RIDE, yaws[row])
        stand_in.rotation_euler = (math.pi / 2, 0, yaws[row])

    def shoot(prefix):
        for row in range(8):
            pose(row)
            scene.render.filepath = os.path.join(d, f"{prefix}_{row + 1:04d}.png")
            bpy.ops.render.render(write_still=True)

    order = [(row, "ride", 0, row + 1) for row in range(8)]
    shoot("f")
    anchor = (F // 2, F - 60)
    if job.get("zones"):
        RL.id_pass()
        shoot("m")
        RL.pack(name, order, d, out_dir, anchor, "zones", masks_too=True)
    elif job.get("mask"):
        keys = job["mask"] if isinstance(job["mask"], tuple) else ("plate", "mail", "sabaton")
        for o in bpy.data.objects:
            if o.type == "MESH" and o != stand_in:
                o.is_holdout = not any(m and any(k in m.name for k in keys) for m in o.data.materials)
        shoot("m")
        RL.pack(name, order, d, out_dir, anchor, job.get("mask"), job.get("marker") or (253 if isinstance(job.get("mask"), tuple) else 254),
                masks_too=isinstance(job.get("mask"), tuple))
    else:
        RL.pack(name, order, d, out_dir, anchor, None)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir, work = argv[0], argv[1]
    jobs = RL.jobs()
    wanted = []
    for key in sorted(jobs):
        for sex in "mf":
            piece = key[len("hero_%s_" % sex):] if key.startswith("hero_%s_" % sex) else ""
            if piece.startswith(PREFIXES) and os.path.exists(os.path.join(out_dir, key + ".json")) and (not argv[2:] or piece in argv[2:]):
                wanted.append((sex, piece, key))
    for sex, piece, key in wanted:
        render("ride_" + key, sex, piece, jobs[key], out_dir, work)
        print("ride", key, flush=True)


main()
