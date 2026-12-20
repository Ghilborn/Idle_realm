"""Frames for clipping GIFs: one held item played through Combat_Stance, Walking, Run_03 and its own clip.

blender -b --python tools/blender/char_pipeline/gif_frames.py -- <sex> --items=plate_shield,bow [--step=2] [--res=360]

Reads  items/working/held_<sex>.blend (hold_items.py), items_rules.json
Writes items/working/preview/_gif/<item>/<sex>_<n>.png and <sex>.json (clip, frame, deepest point of the item inside
       the body in metres; the handle in the fist and shield straps / book on the palm are left out, as in hold_check.py)
Compose with gif_compose.py (system Python).
"""
import bpy, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

a = C.args(); sex = a[0]; tag = sex[0]
opt = {k: v for k, v in (x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)}
step = int(opt.get("step", 2)); res = int(opt.get("res", 360))
HERE = os.path.dirname(__file__); ROOT = "A:/IdleRealm/art_src/characters/items"
RULES = json.load(open(os.path.join(HERE, "items_rules.json")))["items"]
held = json.load(open(f"{ROOT}/working/held_{sex}.json"))
names = opt["items"].split(",")
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/working/held_{sex}.blend")
rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
C.setup_preview(res=(res, int(res * 1.25)), color="TEXTURE")
dg = bpy.context.evaluated_depsgraph_get()
rng = np.random.default_rng(1)
for n in names:
    for o in bpy.data.objects:
        if o.name in held: o.hide_render = o.name != n
    it = RULES[n]; o = bpy.data.objects[n]
    v = np.array([vv.co[:] for vv in o.data.vertices])
    if it["hold"] in ("R", "L"): v = v[np.linalg.norm(v, axis=1) > 0.10]
    v = v[rng.choice(len(v), min(600, len(v)), replace=False)]
    out = f"{ROOT}/working/preview/_gif/{n}"; os.makedirs(out, exist_ok=True)
    log = []; k = 0
    for clip in ["Combat_Stance", "Walking", "Run_03", it["clip"]]:
        act = C.set_clip(rig, clip)
        if act is None: continue
        f0, f1 = map(int, act.frame_range)
        for f in range(f0, f1 + 1, step):
            bpy.context.scene.frame_set(f); dg.update()
            ev = body.evaluated_get(dg); me = ev.to_mesh(); mw = body.matrix_world
            T = BVHTree.FromPolygons([mw @ vv.co for vv in me.vertices], [tuple(p.vertices) for p in me.polygons])
            ev.to_mesh_clear()
            W = np.array(o.matrix_world); q = v @ W[:3, :3].T + W[:3, 3]
            if it["hold"] in ("forearm", "palm"):
                bn = "LeftForeArm" if it["hold"] == "forearm" else "LeftHand"
                zb = rig.pose.bones[C.PREFIX + bn]
                za = np.array(rig.matrix_world @ zb.head); zt = np.array(rig.matrix_world @ zb.tail)
                if bn == "LeftHand": zt = za + (zt - za) / max(np.linalg.norm(zt - za), 1e-6) * 0.10
                zr = 0.075 if bn == "LeftForeArm" else 0.06
                dv = zt - za; u = np.clip(((q - za) @ dv) / (dv @ dv), 0, 1)
                q = q[np.linalg.norm(q - (za + np.outer(u, dv)), axis=1) > zr]
            deep = 0.0
            for p in q:
                loc, nrm, _, d = T.find_nearest(Vector(p), 0.12)
                if loc is not None and (Vector(p) - loc).dot(nrm) < 0 and d > deep: deep = d
            hips = rig.matrix_world @ rig.pose.bones[C.PREFIX + "Hips"].head
            tgt = Vector((hips.x, hips.y, hips.z + 0.05))
            C.shoot(f"{out}/{sex}_{k:03d}.png", tgt, C.VIEWS["iso"], 2.6 if it["length"] > 1.2 else 2.2)
            log.append({"clip": clip, "frame": f, "deep": round(deep, 4)}); k += 1
    C.save_json(f"{out}/{sex}.json", log)
    print("GIF FRAMES", sex, n, k, "clipping", sum(1 for r in log if r["deep"] > 0.006), flush=True)
