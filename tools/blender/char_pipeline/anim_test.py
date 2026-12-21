"""Deformation test: play the test clips on the dressed, skinned character and render contact sheets.

blender -b --python tools/blender/char_pipeline/anim_test.py -- <sex> <outfit> [--clips=Run_03,..] [--frames=8]
        [--views=front,left,iso] [--res=300] [--hair]

Reads  working/outfit_<outfit>_rigged.blend (+ working/hair_*_rigged.blend with --hair)
Writes working/preview/anim_<outfit>_<clip>.png (rows = views, columns = frames through the whole clip)
       working/anim_<outfit>.json: per piece and clip the worst edge stretch/squash against the rest pose
       (p99.5 and max of edge-length ratio) and the frame where it happens.
"""
import json
import bpy, sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
import fit_outfit_lib as F
from mathutils import Vector

a = C.args()
sex, outfit = a[0], a[1]
opt = {k: v for k, v in (x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)}
clips = opt.get("clips", ",".join(C.TEST_CLIPS)).split(",")
nfr = int(opt.get("frames", 8))
views = opt.get("views", "front,left,iso").split(",")
res = int(opt.get("res", 300))
focus = opt.get("focus")            # bone:ortho, e.g. LeftArm:0.45 -> close-up on that joint
at = [float(x) for x in opt["at"].split(",")] if "at" in opt else None
tag = sex[0]
P = C.paths(sex)
bpy.ops.wm.open_mainfile(filepath=P["working"] + f"/outfit_{outfit}_rigged.blend")
rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
pieces = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig and o is not body]
if "show" in opt:          # --show=legs,waist : only these slots (debugging one piece)
    keep = opt["show"].split(",")
    for o in list(pieces):
        if o.name.split("_")[1] not in keep:
            bpy.data.objects.remove(o); pieces.remove(o)
    # the bare body shows wherever a removed piece covered it: the mask hides only what the shown pieces cover
    # (owner 2026-12-12: each piece reviewed alone on the body)
    import numpy as np
    grp = {g.index: g.name for g in body.vertex_groups}
    shown = {"hide." + o.name for o in pieces}
    wv = body.vertex_groups["hide.worn"]
    for v in body.data.vertices:
        on = any(grp.get(g.group) in shown and g.weight > 0.5 for g in v.groups)
        if on:
            wv.add([v.index], 1.0, "REPLACE")
        else:
            wv.remove([v.index])
if "--hair" in a or "hair" in opt:
    import glob
    hs = opt.get("hair", "*")          # --hair = every fitted style, --hair=short = that one
    for hb in glob.glob(P["working"] + f"/hair_{hs}_rigged.blend"):
        with bpy.data.libraries.load(hb) as (src, dst):
            dst.objects = [n for n in src.objects if n.startswith("hair_")]
        for o in dst.objects:
            bpy.context.scene.collection.objects.link(o); o.parent = rig
            for m in o.modifiers:
                if m.type == "ARMATURE": m.object = rig
            pieces.append(o)
            # headgear worn -> the hair's variant for that kind of gear: band "hat", helmet "helm", hood: no hair
            sk = o.data.shape_keys
            if sk:      # r20: the hair files are saved with every key at 1; start from the fitted hair, bare head
                for kb in sk.key_blocks[1:]: kb.value = 0.0
            hg = json.loads(o.get("headgear", "{}"))
            worn = [p.name.split(".")[0] for p in pieces if p.name.startswith(f"{tag}_head_")]
            for wn in worn:
                if wn in hg.get("hides_hair", []):
                    o.hide_render = True
                for kn in ("hat", "helm"):
                    if wn in hg.get(kn, []) and sk and kn in sk.key_blocks:
                        sk.key_blocks[kn].value = 1.0
                if wn in hg.get("on", []) and sk and "on_" + wn in sk.key_blocks:   # r20: the piece's own key wins
                    for kb in sk.key_blocks[1:]: kb.value = 0.0                        # (as hair_check.py does)
                    sk.key_blocks["on_" + wn].value = 1.0
            if not hg and sk and "hat" in sk.key_blocks and worn:
                sk.key_blocks["hat"].value = 1.0

rest_len = {}
for o in pieces:
    co = F.basis_co(o); e = F.edges(o)
    sk = o.data.shape_keys
    if sk and "tucked" in sk.key_blocks and sk.key_blocks["tucked"].value > 0:
        t = np.empty(len(co) * 3); sk.key_blocks["tucked"].data.foreach_get("co", t); co = t.reshape(-1, 3)
    L0 = np.linalg.norm(co[e[:, 0]] - co[e[:, 1]], axis=1)
    Lb = np.linalg.norm(F.basis_co(o)[e[:, 0]] - F.basis_co(o)[e[:, 1]], axis=1)
    keep = (L0 > 0.3 * Lb) & (L0 > 1e-5)          # edges squeezed by the boot tuck are hidden: not measured
    rest_len[o.name] = (e[keep], L0[keep])

sc = bpy.context.scene
C.setup_preview(res=(res, int(res * 1.5)))
if focus:
    C.setup_preview(res=(res, int(res * 1.5)))
report = {}
for clip in clips:
    if clip == "REST":           # the bind pose itself, for before/after comparisons
        C.rest(rig); f0, f1 = 0.0, 1.0
    else:
        act = C.set_clip(rig, clip)
        f0, f1 = act.frame_range
    frames = at or [f0 + (f1 - f0) * i / nfr for i in range(nfr)]
    cloth_now = None          # --cloth=<dir>: the skirt's baked simulation (cloth_bake.py) replaces its armature skin
    if "cloth" in opt and clip != "REST":
        import cloth_bake as CB
        pth = os.path.join(opt["cloth"], f"{outfit}_{clip}_cloth.npz")
        if os.path.exists(pth):
            bk = CB.load_baked(pth); cp = bpy.data.objects[bk["piece"]]
            for m_ in cp.modifiers:
                if m_.type == "ARMATURE": m_.show_viewport = False; m_.show_render = False
            cloth_now = (CB, bk, cp)
            if "drv" in opt:      # show the simulated driver cone instead of the detailed skirt (debug)
                z_ = np.load(pth, allow_pickle=True); nr, ns = int(z_["driver_rest"].shape[0] // 64), 64
                fq = [(j * ns + i, j * ns + (i + 1) % ns, (j + 1) * ns + (i + 1) % ns, (j + 1) * ns + i) for j in range(nr - 1) for i in range(ns)]
                me_ = bpy.data.meshes.new("drv"); me_.from_pydata([tuple(v) for v in z_["driver_rest"]], [], fq); me_.update()
                ob_ = bpy.data.objects.new("drv", me_); sc.collection.objects.link(ob_); cp.hide_render = True; cp.hide_viewport = True
                drv_ = (ob_, z_["driver"], z_["frames"])
        else:
            for m_ in bpy.data.objects[next(iter(pieces)).name].modifiers: pass
    nfr_c = len(frames)
    tiles = []
    for fi, fr in enumerate(frames):
        sc.frame_set(int(fr), subframe=fr - int(fr))
        if cloth_now: cloth_now[0].apply_frame(cloth_now[2], cloth_now[1], fr)
        if cloth_now and "drv" in opt:
            ob_, dd_, ff_ = drv_; k_ = int(np.argmin(np.abs(ff_ - fr)))
            ob_.data.vertices.foreach_set("co", dd_[k_].astype(np.float32).reshape(-1)); ob_.data.update()
        dg = bpy.context.evaluated_depsgraph_get()
        for o in pieces:
            e, L0 = rest_len[o.name]
            oe = o.evaluated_get(dg); me = oe.to_mesh()
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
            oe.to_mesh_clear()
            r = np.linalg.norm(co[e[:, 0]] - co[e[:, 1]], axis=1) / L0
            hi, lo = float(np.percentile(r, 99.5)), float(np.percentile(r, 0.5))
            R = report.setdefault(o.name, {}).setdefault(clip, {"stretch_p995": 0, "squash_p005": 9, "max": 0})
            if hi > R["stretch_p995"]:
                R["stretch_p995"] = round(hi, 3); R["stretch_frame"] = round(fr, 1)
            if lo < R["squash_p005"]:
                R["squash_p005"] = round(lo, 3); R["squash_frame"] = round(fr, 1)
            R["max"] = max(R["max"], round(float(r.max()), 2))
        hips = rig.matrix_world @ rig.pose.bones[C.PREFIX + "Hips"].head
        tgt = Vector((hips.x, hips.y, 0.9)); ortho = 2.05
        if "frame" in opt:                   # --frame=<ortho>,<z>: wider framing (whole T-pose with hats and hands)
            fo, fz = (float(x) for x in opt["frame"].split(",")); ortho = fo; tgt = Vector((hips.x, hips.y, fz))
        if focus:
            fb, ortho = focus.split(":"); ortho = float(ortho)
            tgt = rig.matrix_world @ rig.pose.bones[C.PREFIX + fb].head
        for v in views:
            # one folder per process: review_renders runs several jobs of one body at once, and a shared
            # folder let them overwrite each other's frames (sheets with pieces from another job)
            path = f"{P['working']}/preview/_anim_tmp/{os.getpid()}/{clip}_{fi}_{v}.png"
            C.shoot(path, tgt, C.VIEWS[v], ortho)
            tiles.append((fi, v, path))
    # contact sheet
    try:
        img = bpy.data.images.new("sheet", res * nfr_c, int(res * 1.5) * len(views))
        px = np.zeros((int(res * 1.5) * len(views), res * nfr_c, 4), np.float32)
        for fi, v, path in tiles:
            im = bpy.data.images.load(path)
            arr = np.array(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], 4)
            row = len(views) - 1 - views.index(v)
            px[row * int(res * 1.5):(row + 1) * int(res * 1.5), fi * res:(fi + 1) * res] = arr
            bpy.data.images.remove(im)
        img.pixels[:] = px.reshape(-1)
        img.filepath_raw = f"{P['working']}/preview/anim_{outfit}_{clip}" + (f"_{focus.split(':')[0]}" if focus else "") + (f"_hair_{opt['hair']}" if "hair" in opt else "") + (f"_only_{opt['show'].replace(',', '+')}" if "show" in opt else "") + ".png"; img.file_format = "PNG"; img.save()
        bpy.data.images.remove(img)
    except Exception as ex:
        print("SHEET FAIL", ex)
    print("CLIP", clip, {k: v[clip] for k, v in report.items()})
C.save_json(P["working"] + f"/anim_{outfit}" + (f"_only_{opt['show'].replace(',', '+')}" if "show" in opt else "") + ".json", report)
print("ANIM OK")
