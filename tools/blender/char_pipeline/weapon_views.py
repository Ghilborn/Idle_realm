"""Review shots of every held item: front, side and back, in the combat stance and mid-stride, plus a close-up at rest.

blender -b --factory-startup --python tools/blender/char_pipeline/weapon_views.py -- <sex> [--items=a,b] [--res=300]

Reads  items/working/held_<sex>.blend (hold_items.py)
Writes review/weapons/raw/<sex>_<item>_<pose>_<view>.png; compose with weapon_views_compose.py (system Python).
Read-only on the blend.
"""
import bpy, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
from mathutils import Vector

a = C.args(); sex = a[0]; tag = sex[0]
opt = {k: v for k, v in (x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)}
res = int(opt.get("res", 300))
ROOT = "A:/IdleRealm/art_src/characters"
OUT = f"{ROOT}/review/weapons/raw"; os.makedirs(OUT, exist_ok=True)
held = json.load(open(f"{ROOT}/items/working/held_{sex}.json"))
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/items/working/held_{sex}.blend")
rig = bpy.data.objects[f"rig_{tag}"]
names = opt["items"].split(",") if "items" in opt else list(held)
C.setup_preview(res=(res, int(res * 1.5)), color="TEXTURE")
sc = bpy.context.scene
VIEWS = {"front": C.VIEWS["front"], "side": C.VIEWS["right"], "back": C.VIEWS["back"]}
for n in names:
    for o in bpy.data.objects:
        if o.name in held: o.hide_render = o.name != n
    # close-up at rest round the item and its bone
    C.rest(rig); bpy.context.view_layer.update()
    it = bpy.data.objects[n]
    bb = [it.matrix_world @ Vector(c) for c in it.bound_box]; ic = sum(bb, Vector()) / 8
    bone = held[n]["bone"]; tgt = (ic + rig.matrix_world @ rig.pose.bones[C.PREFIX + bone].head) / 2
    span = max((b - ic).length for b in bb) * 2.4
    for v, d in VIEWS.items():
        C.shoot(f"{OUT}/{sex}_{n}_rest_{v}.png", tgt, d, max(0.6, span), res=(res, res))
    for clip, frac in (("Combat_Stance", 0.5), ("Walking", 0.25)):
        act = C.set_clip(rig, clip); f0, f1 = act.frame_range
        sc.frame_set(int(f0 + (f1 - f0) * frac)); bpy.context.view_layer.update()
        hips = rig.matrix_world @ rig.pose.bones[C.PREFIX + "Hips"].head
        for v, d in VIEWS.items():
            C.shoot(f"{OUT}/{sex}_{n}_{clip}_{v}.png", Vector((hips.x, hips.y, 0.95)), d, 2.5, res=(res, int(res * 1.5)))
    print("VIEWS", sex, n, flush=True)
print("WEAPON VIEWS OK")
