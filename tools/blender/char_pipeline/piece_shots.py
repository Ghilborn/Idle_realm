"""Every outfit piece alone on the body, front and back (owner 2026-12-13: each piece reviewed independently).

blender -b --factory-startup --python tools/blender/char_pipeline/piece_shots.py -- <sex> <outfit> [<outfit> ...] [--res=420]

Reads  working/outfit_<outfit>_rigged.blend (bind pose)
Writes build/outfit_review/pieces/<sex>_<outfit>/<piece>_<view>.png: one piece shown, the body's mask hiding
       only the skin that piece covers (so nothing another piece covers can hide a fault), two framings per view:
       "full" (the whole body) and "near" (fitted to the piece). Sheets: piece_sheets.py.
"""
import bpy, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
from mathutils import Vector

a = C.args()
sex = a[0]; outfits = [x for x in a[1:] if not x.startswith("--")]
opt = {k: v for k, v in (x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)}
res = int(opt.get("res", 420))
tag = sex[0]
P = C.paths(sex)
OUT = "A:/IdleRealm/build/outfit_review/pieces"

for outfit in outfits:
    bpy.ops.wm.open_mainfile(filepath=P["working"] + f"/outfit_{outfit}_rigged.blend")
    rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
    C.rest(rig)
    pieces = sorted([o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig and o is not body],
                    key=lambda o: o.name)
    for o in bpy.data.objects:          # hair or extras left in the file: never shown
        if o.type == "MESH" and o not in pieces and o is not body:
            o.hide_render = True
    C.setup_preview(res=(res, int(res * 1.5)))
    grp = {g.index: g.name for g in body.vertex_groups}
    wv = body.vertex_groups["hide.worn"]
    allv = list(range(len(body.data.vertices)))
    od = f"{OUT}/{sex}_{outfit}"; os.makedirs(od, exist_ok=True)
    dg = bpy.context.evaluated_depsgraph_get()
    hips = rig.matrix_world @ rig.pose.bones[C.PREFIX + "Hips"].head
    for p in pieces:
        for o in pieces:
            o.hide_render = o is not p
        g = "hide." + p.name
        on = [v.index for v in body.data.vertices if any(grp.get(x.group) == g and x.weight > 0.5 for x in v.groups)]
        wv.remove(allv)
        if on:
            wv.add(on, 1.0, "REPLACE")
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        pe = p.evaluated_get(dg); me = pe.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        pe.to_mesh_clear()
        M = np.array(p.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]
        lo, hi = co.min(0), co.max(0); ctr = (lo + hi) / 2
        # portrait frame (w:h = 1:1.5): the ortho scale spans the height
        near = max(hi[2] - lo[2], (hi[0] - lo[0]) * 1.5) * 1.25 + 0.06
        for v in ("front", "back"):
            C.shoot(f"{od}/{p.name}_{v}_full.png", Vector((hips.x, hips.y, 0.92)), C.VIEWS[v], 2.05)
            C.shoot(f"{od}/{p.name}_{v}_near.png", Vector(ctr.tolist()), C.VIEWS[v], near)
        print("PIECE", sex, outfit, p.name, "skin hidden", len(on), "box", np.round(hi - lo, 3).tolist())
    print("PIECES DONE", sex, outfit)
