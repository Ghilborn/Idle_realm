"""Close shots of both hands (top and front) per fitted outfit, to check glove handedness and finger cover.

blender -b --python tools/blender/char_pipeline/qa_hand_shots.py -- <sex> <out dir> <outfit> [...]
Writes <out dir>/<sex>_<outfit>_hands_{L,R}_{top,front}.png (rest pose, workbench, texture colours).
"""
import bpy, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
from mathutils import Vector

a = C.args(); sex, out = a[0], a[1]; outfits = a[2:]
tag = sex[0]; P = C.paths(sex)
os.makedirs(out, exist_ok=True)
for outfit in outfits:
    bpy.ops.wm.open_mainfile(filepath=P["working"] + f"/outfit_{outfit}_fit.blend")
    rig = bpy.data.objects[f"rig_{tag}"]; C.rest(rig)
    C.setup_preview(res=(320, 320))
    for side in ("Left", "Right"):
        h = rig.matrix_world @ rig.data.bones[C.PREFIX + side + "Hand"].head_local
        f = rig.matrix_world @ rig.data.bones[C.PREFIX + side + "ForeArm"].head_local
        tgt = Vector(h) + (Vector(h) - Vector(f)).normalized() * 0.06
        for vn, d in (("top", (0, -0.02, 1)), ("front", (0, -1, 0.0))):
            C.shoot(f"{out}/{sex}_{outfit}_hands_{side[0]}_{vn}.png", tgt, d, float(os.environ.get("HAND_ORTHO", "0.30")))
print("HANDS DONE")
