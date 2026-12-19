"""Head sprite (phase 1, docs/plans/handoff_head.md), step 2: render the head layers of head_vox.py into game sheets.

KIT_ART_SCALE=1 blender -b --factory-startup --python tools/blender/char_pipeline/head_render.py -- <sex>
        [--only=bald,hair_short,...] [--samples=16] [--out=A:/IdleRealm/assets/rendered/layers] [--skip_done=1]

sprite_render.py's camera, lights, Cycles and zone pass, at head_rules.json `art` (4.5 = 3x the body's 1.5 pixel density,
JSON art_scale 2.25: the game draws it at a third of the size, linear filtered), the Head joint at the frame's anchor.
Per layer `meshy_<s>_head3_<layer>`: anims `p0`..`p<n>` (one per pitch of head_rules `pitches`), each 8 rows (the game's
directions W..SW, rendered at the body's row yaws) x 1 frame; exact zone markers (no dither): bald 248, hair 247,
head piece 254. Hair and head pieces are held out by the bald head (same pitch) and the rest torso (head_vox _torso),
so hair behind the head or the back is cut; the bald head is drawn whole.
"""
import os, sys, math, json, time, shutil, glob
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE)
sys.path[:0] = [BL, HERE]
import numpy as np, bpy
import common as CM, render_characters as RC, cpkit as K, voxkit as VK

a = sys.argv[sys.argv.index("--") + 1:]
sex = a[0]; tag = sex[0]
opt = {x.split("=")[0][2:]: x.split("=", 1)[1] for x in a if x.startswith("--") and "=" in x}
RULES = json.load(open(os.path.join(HERE, "head_rules.json")))
SRC = K.paths(sex)["working"] + "/sprites/head3"
META = json.load(open(SRC + "/_meta.json"))
ONLY = [x for x in opt.get("only", "").split(",") if x]
OUT = opt.get("out", "A:/IdleRealm/assets/rendered/layers")
WORK = opt.get("work", f"A:/IdleRealm/build/sprites/head3_{sex}")
SAMPLES = int(opt.get("samples", 16)); SKIP = opt.get("skip_done", "1") != "0"
ART = float(opt.get("art", RULES["art"])); F, BASE = int(round(128 * ART)), int(round(30 * ART)); ANCHOR = (F // 2, F - BASE)
VOX = 1.0 / 168.0 * float(opt.get("zoom", 1.055)); YAW_OFF = math.radians(45.0)
MARKERS = (254, 253, 252, 247, 248)
NP = len(META["pitches"])

CM.reset(); scene = bpy.context.scene
cam = CM.camera(256, 256, base_from_bottom=60, ss=1); cam.data.ortho_scale *= CM.ART_SCALE / 2.0
scene.render.resolution_x = scene.render.resolution_y = F
CM.lights(); bpy.data.lights["Sun"].angle = math.radians(18.0)
yaws = RC.row_yaws(cam)
orbit = bpy.data.objects.new("Orbit", None); scene.collection.objects.link(orbit); bpy.context.view_layer.update()
for n in ("Cam", "Sun", "Fill"):
    o = bpy.data.objects.get(n)
    if o is not None:
        mw = o.matrix_world.copy(); o.parent = orbit; o.matrix_world = mw
for r in range(8):
    orbit.rotation_euler = (0.0, 0.0, -(yaws[r] + math.pi + YAW_OFF)); orbit.keyframe_insert("rotation_euler", frame=r + 1)
act = orbit.animation_data.action
for fc in (act.fcurves if hasattr(act, "fcurves") else []):
    for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
scene.frame_start, scene.frame_end = 1, 8
scene.render.use_persistent_data = True; scene.render.image_settings.color_depth = "8"
mat = bpy.data.materials.new("vox_col"); mat.use_nodes = True
nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "col"; at.attribute_type = "GEOMETRY"
nt.links.new(at.outputs["Color"], bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = 0.85
if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.15


def set_engine(marker):
    scene.render.dither_intensity = 0.0 if marker else 1.0      # exact zone markers (review fix 2026-12-16)
    if marker:
        scene.render.engine = "BLENDER_WORKBENCH"; scene.display.shading.light = "FLAT"
        scene.display.shading.color_type = "VERTEX"; scene.display.render_aa = "OFF"; scene.view_settings.view_transform = "Standard"
        return
    scene.view_settings.view_transform = "AgX"
    scene.render.engine = "CYCLES"; scene.cycles.samples = SAMPLES; scene.cycles.use_denoising = False
    scene.render.filter_size = 0.9


try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"; prefs.get_devices()
    for d in prefs.devices: d.use = True
    scene.cycles.device = "GPU"
except Exception:
    pass

torso = np.load(SRC + "/_torso.npz")["idx"].astype(np.int32)
bald = np.load(SRC + "/bald.npz")
layers = [n for n in META["layers"] if (not ONLY or n in ONLY)]
layers.sort(key=lambda n: (n != "bald", n))
T0 = time.time()
for ly in layers:
    name = f"meshy_{tag}_head3_{ly}"
    if SKIP and os.path.exists(f"{OUT}/{name}.json") and os.path.getmtime(f"{OUT}/{name}.json") > os.path.getmtime(f"{SRC}/{ly}.npz"):
        print("HREND skip", name, flush=True); continue
    d = np.load(f"{SRC}/{ly}.npz"); zone = META["layers"][ly]["zone"]
    wd = os.path.join(WORK, ly); shutil.rmtree(wd, ignore_errors=True); os.makedirs(wd)
    for k in range(NP):
        for o in list(bpy.data.objects):
            if o.type == "MESH": bpy.data.objects.remove(o, do_unlink=True)
        for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
        ob = VK.make_obj(ly, d[f"p{k}__idx"].astype(np.int32), d[f"p{k}__rgb"], zone, mat, VOX)[0]
        if ly != "bald":
            bi = bald[f"p{k}__idx"].astype(np.int32)
            h = VK.make_obj("hold", np.r_[bi, torso], np.zeros((len(bi) + len(torso), 3), np.uint8), 0, mat, VOX)[0]
            h.is_holdout = True
        set_engine(False)
        scene.render.filepath = os.path.join(wd, f"p{k}_f_"); bpy.ops.render.render(animation=True)
        for o in bpy.data.objects:
            if o.type == "MESH": o.hide_render = o is not ob
        ca = ob.data.color_attributes; ca.active_color_name = "zone"; ca.render_color_index = ca.find("zone")
        set_engine(True)
        scene.render.filepath = os.path.join(wd, f"p{k}_m_"); bpy.ops.render.render(animation=True)
    # pack (sprite_render.py's format): anims p<k>, 8 rows x 1 frame
    crops = []
    for k in range(NP):
        for r in range(8):
            px = CM.load_rgba(os.path.join(wd, f"p{k}_f_{r + 1:04d}.png"))
            z = np.round(CM.load_rgba(os.path.join(wd, f"p{k}_m_{r + 1:04d}.png"))[..., 0] * 255.0)
            z = np.where(np.isin(z, MARKERS), z, 0)
            px[..., 3] = np.where((z > 0) & (px[..., 3] > .95), z / 255.0, np.where(px[..., 3] > .9, 1.0, px[..., 3]))
            al = px[..., 3] > 0.004
            if not al.any():
                crops.append((r, k, None, 0, 0)); continue
            ys, xs = np.where(al); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            crops.append((r, k, px[y0:y1, x0:x1], int(x0 - ANCHOR[0]), int(y0 - ANCHOR[1])))
    PAGE = 4096; pages, x, y, shelf, placed = [[]], 0, 0, 0, []
    for r, k, img, ox, oy in crops:
        if img is None:
            placed.append((r, k, [0, 0, 0, 0, 0, 0, 0])); continue
        h_, w_ = img.shape[:2]
        if x + w_ + 2 > PAGE: x, y, shelf = 0, y + shelf + 2, 0
        if y + h_ > PAGE: pages.append([]); x, y, shelf = 0, 0, 0
        pages[-1].append((x, y, img)); placed.append((r, k, [len(pages) - 1, x, y, w_, h_, ox, oy]))
        x += w_ + 2; shelf = max(shelf, h_)
    names, masks = [], []
    for pi, its in enumerate(pages):
        H_ = max(yy + im.shape[0] for xx, yy, im in its) if its else 1
        sheet = np.zeros((H_, PAGE if len(pages) > 1 else max(xx + im.shape[1] for xx, yy, im in its) if its else 1, 4), np.float32)
        for xx, yy, im in its: sheet[yy:yy + im.shape[0], xx:xx + im.shape[1]] = im
        fn = f"{name}.png" if pi == 0 else f"{name}_{pi}.png"
        CM.save_rgba(sheet, os.path.join(OUT, fn)); names.append(fn)
        mk = np.zeros_like(sheet); mk[..., 3] = np.isin(np.round(sheet[..., 3] * 255.0), MARKERS)
        if mk[..., 3].any():
            mfn = f"{name}_mask.png" if pi == 0 else f"{name}_mask_{pi}.png"
            CM.save_rgba(mk, os.path.join(OUT, mfn)); masks.append(mfn)
    anims = {}
    for r, k, e in placed:
        anims.setdefault(f"p{k}", [[] for _ in range(8)])[r].append(e)
    js = {"scale": 2, "art_scale": ART / 2.0, "pages": names, "anims": anims, "head3": True,
          "pitches": META["pitches"], "row_yaw_deg": [round(math.degrees(y_), 3) for y_ in yaws]}
    if masks: js["masks"] = masks
    json.dump(js, open(os.path.join(OUT, f"{name}.json"), "w"), separators=(",", ":"))
    print("HREND layer", name, len(names), "page(s)", round(time.time() - T0), "s", flush=True)
print("HREND DONE", round(time.time() - T0), "s", flush=True)
