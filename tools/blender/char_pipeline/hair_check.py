"""Hair under headgear check (owner 2026-12-13, strict: no hair may cover any outfit's head piece).

blender -b --factory-startup --python tools/blender/char_pipeline/hair_check.py -- <sex> <outfit> [--styles=a,b]
        [--frames=REST,Run_03@0.1,Run_03@0.35,Run_03@0.6,Run_03@0.85] [--shots=0]

For every hair style of the sex, worn with the outfit's head piece exactly as the game will (anim_test's rules: a hood
or closed helmet hides the hair, a band uses the "hat" shape, a helmet the "helm" shape), it measures, per frame:
  over_verts  hair vertices lying OUTSIDE the head piece where the piece is (a ray from the head centre to the hair
              vertex passes through the piece more than `eps` before reaching it): hair covering the piece
  over_mm     the farthest such vertex outside the piece's surface
PASS only when over_verts == 0 in every frame. Close-up shots (front, left, back, iso) of the rest pose go to
build/outfit_review/hair_check/<sex>_<outfit>_<style>.png. Numbers: build/outfit_review/hair_check/<sex>_<outfit>.json
"""
import bpy, sys, os, json, glob
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
from mathutils import Vector
from mathutils.bvhtree import BVHTree

a = C.args()
sex, outfit = a[0], a[1]
opt = {k: v for k, v in (x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)}
frames = opt.get("frames", "REST,Run_03@0.1,Run_03@0.35,Run_03@0.6,Run_03@0.85").split(",")
EPS = float(opt.get("eps", 0.001))
tag = sex[0]; P = C.paths(sex)
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(REPO, "build", "outfit_review", "hair_check"); os.makedirs(OUT, exist_ok=True)
styles = opt["styles"].split(",") if "styles" in opt else sorted(
    os.path.basename(p)[5:-13] for p in glob.glob(P["working"] + "/hair_*_rigged.blend"))

bpy.ops.wm.open_mainfile(filepath=P["working"] + f"/outfit_{outfit}_rigged.blend")
rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
head = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(f"{tag}_head_")]
if not head:
    print("HAIRCHECK", outfit, "no head piece"); json.dump({"head": None}, open(os.path.join(OUT, f"{sex}_{outfit}.json"), "w"))
    raise SystemExit
gear = head[0]; gname = gear.name.split(".")[0]


def head_centre():
    pb = rig.pose.bones[C.PREFIX + "Head"]; h = rig.matrix_world @ pb.head
    t = rig.matrix_world @ (rig.pose.bones[C.PREFIX + "HeadTop_End"].head if C.PREFIX + "HeadTop_End" in rig.pose.bones else pb.tail)
    return h + (t - h) * 0.45


def world_co(o, dg):
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    M = np.array(oe.matrix_world); v = v @ M[:3, :3].T + M[:3, 3]
    tris = None
    me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t)
    tris = t.reshape(-1, 3)
    oe.to_mesh_clear(); return v, tris


def set_frame(fr):
    if fr == "REST":
        C.rest(rig); return
    clip, at = fr.split("@"); act = C.set_clip(rig, clip); f0, f1 = act.frame_range
    x = f0 + (f1 - f0) * float(at); bpy.context.scene.frame_set(int(x), subframe=x - int(x))


result = {"head": gname, "styles": {}}
for st in styles:
    with bpy.data.libraries.load(P["working"] + f"/hair_{st}_rigged.blend") as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("hair_")]
    hair = dst.objects[0]
    bpy.context.scene.collection.objects.link(hair); hair.parent = rig
    for m in hair.modifiers:
        if m.type == "ARMATURE": m.object = rig
    hg = json.loads(hair.get("headgear", "{}")); sk = hair.data.shape_keys
    kind = "none"
    if gname in hg.get("hides_hair", []):
        hair.hide_render = True; kind = "hidden"
    for kn in ("hat", "helm"):
        if gname in hg.get(kn, []) and sk and kn in sk.key_blocks:
            sk.key_blocks[kn].value = 1.0; kind = kn
    if gname in hg.get("on", []) and sk and "on_" + gname in sk.key_blocks:     # the piece's own key wins
        for kb in sk.key_blocks[1:]: kb.value = 0.0
        sk.key_blocks["on_" + gname].value = 1.0; kind = "on"
    known = any(gname in v for v in hg.values())
    R = {"kind": kind, "known_to_hair_fit": known, "frames": {}}
    if kind != "hidden":
        for fr in frames:
            set_frame(fr); dg = bpy.context.evaluated_depsgraph_get()
            hv, _ = world_co(hair, dg); gv, gt = world_co(gear, dg)
            bvh = BVHTree.FromPolygons([Vector(x) for x in gv], gt.tolist())
            # bald spots (owner 2026-12-13): hair pushed inside the head (the whole body, mask off)
            mk = [m for m in body.modifiers if m.type == "MASK"]
            for m in mk: m.show_viewport = False
            dg = bpy.context.evaluated_depsgraph_get(); bv_, bt_ = world_co(body, dg)
            for m in mk: m.show_viewport = True
            dg = bpy.context.evaluated_depsgraph_get()
            BBV = BVHTree.FromPolygons([Vector(x) for x in bv_], bt_.tolist())
            c = head_centre(); n_over = 0; worst = 0.0; n_in = 0
            for p in hv:
                d = Vector(p) - c; L = d.length
                if L < 1e-6: continue
                hit = bvh.ray_cast(c, d / L, L)
                if hit[0] is not None and L - hit[3] > EPS:
                    n_over += 1; worst = max(worst, L - hit[3])
            hn = np.array(hv) - np.array(c); Ln = np.linalg.norm(hn, axis=1)
            for p, L in zip(hv[::4], Ln[::4]):                          # every 4th vertex: inside the head?
                d = (Vector(p) - c) / max(L, 1e-6); sh = BBV.ray_cast(c, d, 1.0)
                if sh[0] is not None and L < sh[3] - EPS: n_in += 1
            R["frames"][fr] = {"over_verts": n_over, "over_mm": round(worst * 1000, 1), "inside_head_verts_x4": n_in}
    R["pass"] = kind == "hidden" or all(f["over_verts"] == 0 and f["inside_head_verts_x4"] == 0 for f in R["frames"].values())
    result["styles"][st] = R
    print("HAIRCHECK", sex, outfit, st, json.dumps(R), flush=True)
    if opt.get("shots", "1") != "0":
        set_frame("REST")
        for o in bpy.data.objects:          # only body, head piece, chest, this hair
            if o.type == "MESH":
                o.hide_render = not (o in (body, gear, hair) or o.name.startswith(f"{tag}_chest_")) or (o is hair and kind == "hidden")
        C.setup_preview(res=(360, 360))
        c = head_centre(); tgt = Vector((c.x, c.y, c.z - 0.03))
        paths = []
        for v in ("front", "left", "back", "iso"):
            pth = os.path.join(OUT, f"_tmp_{sex}_{outfit}_{st}_{v}.png"); C.shoot(pth, tgt, C.VIEWS[v], 0.5); paths.append(pth)
        imgs = [bpy.data.images.load(p) for p in paths]
        W = sum(i.size[0] for i in imgs); H = imgs[0].size[1]
        px = np.zeros((H, W, 4), np.float32); x0 = 0
        for i in imgs:
            arr = np.array(i.pixels[:], np.float32).reshape(i.size[1], i.size[0], 4); px[:, x0:x0 + i.size[0]] = arr; x0 += i.size[0]
        sh = bpy.data.images.new("sheet", W, H); sh.pixels[:] = px.reshape(-1)
        sh.filepath_raw = os.path.join(OUT, f"{sex}_{outfit}_{st}.png"); sh.file_format = "PNG"; sh.save()
        for i in imgs: bpy.data.images.remove(i)
        bpy.data.images.remove(sh)
        for p in paths: os.remove(p)
        for o in bpy.data.objects:
            if o.type == "MESH": o.hide_render = False
    bpy.data.objects.remove(hair)
json.dump(result, open(os.path.join(OUT, f"{sex}_{outfit}.json"), "w"), indent=1)
print("HAIRCHECK DONE", sex, outfit)
