"""Close shots of a fitted outfit (rest pose) for quick checks.
blender -b --python tools/blender/char_pipeline/qa_shot.py -- <sex> <outfit> <out.png> <x,y,z> <ortho> <view>[,<view>...]
views: front back left right iso (cpkit.VIEWS); several views are written as <out>_<view>.png"""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
from mathutils import Vector
a = C.args(); sex, outfit, out = a[0], a[1], a[2]
tgt = Vector([float(v) for v in a[3].split(",")]); ortho = float(a[4]); views = a[5].split(",")
P = C.paths(sex)
bpy.ops.wm.open_mainfile(filepath=P["working"] + f"/outfit_{outfit}_fit.blend")
C.rest(bpy.data.objects[f"rig_{sex[0]}"])
C.setup_preview(res=(400, 400))
for v in views:
    C.shoot(out if len(views) == 1 else out.replace(".png", f"_{v}.png"), tgt, C.VIEWS[v], ortho)
print("SHOT DONE")
