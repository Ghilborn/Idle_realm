"""Keeps the hand torch's flame end up: post-process of a grip file (grip_poses.py --save) so that in every frame of every
`torch__<clip>__<cls>` action the torch's long axis (item +Z, flame end) leans at most MAX degrees from world up (owner
2026-12-18: flame end up in stance, run and slash; the run and the slash swing the fist so far that the held torch ends up
level). The torch turns about its grip point (its own origin) like a wrist cock; frames already within the limit are untouched,
so the stance grip is unchanged. Idempotent.

blender -b --python tools/blender/char_pipeline/torch_upright.py -- <grip.blend> [<out.blend>] [--max=22]
"""
import bpy, sys, math, os
from mathutils import Vector, Quaternion

a = sys.argv[sys.argv.index("--") + 1:]
src = a[0]; dst = a[1] if len(a) > 1 and not a[1].startswith("--") else src
MAXT = float(next((x.split("=")[1] for x in a if x.startswith("--max=")), 22.0))
if not os.path.exists(src):
    print("TORCH_UPRIGHT no file", src); sys.exit(0)
bpy.ops.wm.open_mainfile(filepath=src)
Z = Vector((0, 0, 1))
tot = 0
for act in bpy.data.actions:
    if not act.name.startswith("torch__"):
        continue
    cb = act.layers[0].strips[0].channelbags[0]
    q = [next(f for f in cb.fcurves if f.data_path == "rotation_quaternion" and f.array_index == k) for k in range(4)]
    worst = 0.0; fixed = 0
    for i in range(len(q[0].keyframe_points)):
        fr = q[0].keyframe_points[i].co[0]
        qu = Quaternion([f.keyframe_points[i].co[1] for f in q]).normalized()
        ax = qu @ Z
        th = math.degrees(ax.angle(Z))
        worst = max(worst, th)
        if th <= MAXT + 1e-3:
            continue
        rot_axis = ax.cross(Z)
        r = Quaternion(rot_axis.normalized(), math.radians(th - MAXT))
        nq = r @ qu
        for k, f in enumerate(q):
            kp = f.keyframe_points[i]; d = nq[k] - kp.co[1]
            kp.co[1] = nq[k]; kp.handle_left[1] += d; kp.handle_right[1] += d
        fixed += 1
    for f in q:
        f.update()
    print("TORCH_UPRIGHT", act.name, "keys", len(q[0].keyframe_points), "worst tilt before %.0f" % worst, "limited", fixed)
    tot += fixed
bpy.ops.wm.save_as_mainfile(filepath=dst)
print("TORCH_UPRIGHT saved", dst, "limited keys", tot)
