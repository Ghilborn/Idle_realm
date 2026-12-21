"""Sprite production, step 2: render the layers voxelised by sprite_vox.py into game layer sheets.

KIT_ART_SCALE=1 blender -b --factory-startup --python tools/blender/char_pipeline/sprite_render.py -- <sex> <outfit>
        [--anims=stance:8,run:16,slash:12] [--layers=body,legs,...] [--engine=cycles|eevee] [--samples=16]
        [--prefix=meshy_f_common] [--out=A:/IdleRealm/assets/rendered/layers] [--work=<dir>] [--limit=N]
        [--src=<voxel dir under sprites/>] [--art=1.5] [--zoom=1.055] [--suffix=] [--keep=run,slash]
Then `python tools/blender/char_pipeline/meshy_imports.py` (after a Godot --import) sets the sheets to WebP 0.75.

Size plan A+B+D (owner 2026-12-14, docs/plans/sprite_production.md): the arms are their own layer (sprite_vox.py),
so legs, feet, waist and hair never depend on a weapon class's arms; 192 px frames; lossy WebP 0.75.
Game order: body, feet, legs, chest, waist, hair, arm_r, arm_l, hands, head, weapon.

Per pose: one culled-cube mesh per layer (voxel = 1/168 u, world units = game units, floor at z 0), the game
camera of render_layers.py (the world area of its 256 px frames drawn into 192 px, feet at (96, 147)), the 8 game directions made by turning
the camera AND the lights round the hero (the meshes stay put, so nothing is rebuilt between directions).
Each layer is drawn with the body as a holdout (what the body hides is cut out of the layer, as the game's other
hero layers), except the body within HOLD_GAP voxels of the layer: the skin the layer covers never cuts it.
A flat second pass (Workbench, no anti-aliasing) gives each pixel's dye zone (hero_base/rig.py MARKERS) for the
alpha markers. Sheets are packed like render_layers.pack (the game's format).
"""
import os, sys, math, json, time, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE)
sys.path[:0] = [BL, HERE]
import numpy as np, bpy, mathutils
import common as CM
import render_characters as RC
import cpkit as K

a = sys.argv[sys.argv.index("--") + 1:]
sex, outfit = a[0], a[1]
opt = {x.split("=")[0][2:]: x.split("=", 1)[1] for x in a if x.startswith("--") and "=" in x}
ANIMS = [(x.split(":")[0], int(x.split(":")[1])) for x in opt.get("anims", "stance:8,run:16,slash:12").split(",")]
ENGINE = opt.get("engine", "cycles")
SAMPLES = int(opt.get("samples", 16))
PREFIX = opt.get("prefix", f"meshy_{sex[0]}_{outfit}")
OUT = opt.get("out", "A:/IdleRealm/assets/rendered/layers")
SRC = os.path.join(K.paths(sex)["working"], "sprites", opt.get("src", outfit))
WORK = opt.get("work", f"A:/IdleRealm/build/sprites/{sex}_{outfit}_{ENGINE}")
LIMIT = int(opt.get("limit", 0))
YAW_OFF = math.radians(float(opt.get("yaw_off", 45.0)))    # measured 2026-12-14 on Run_03: row 6 (S) runs at the camera
# drawn size: 1.055 matches today's hero (owner 2026-12-14 "feels shorter": bald body head to sole 139 vs 146 sheet
# px front, 137 vs 145 back); the voxels themselves stay at 1/168 u, the render scales them about the feet (origin)
ZOOM = float(opt.get("zoom", 1.055))
VOX = 1.0 / 168.0 * ZOOM     # voxel edge in game units (the hero 1.65 u tall)
SHARED = ("legs", "feet", "waist", "hair")      # layers shared by the weapon classes (size plan A)
ARM_HIDERS = ("legs", "feet", "chest", "waist", "hair")   # drawn before the arms (game order with the arms split)
# pieces whose sleeves / gloves are the layers <slot>_arm_l and _arm_r (sprite_vox*.py). Game order: the torso part,
# then each arm (owner 2026-12-20: what you see of an arm in the unsplit look is one layer). A chest's arm layer holds
# the sleeve AND the bare skin the sleeve does not cover (so no skin of the shared arm layer is drawn over cloth): it
# replaces arm_l / arm_r in game while that chest is worn.
SPLIT = ("chest", "hands", "ring")
# anims with one-arm pose sheets (offhand.py): their arm layers are not held out by the other arm (the game orders the
# two arms by direction, HeroLook.arm_order)
POSE_ANIMS = ("stance", "walk", "run", "slash", "focus")
ARM_LAYERS = ("arm_l", "arm_r")      # left = off hand. Drawn arm_r then arm_l: arm_l is held out by arm_r, arm_r by neither,
# so arm_r of one class sheet set can be paired with arm_l of another (torch) without holes
# --arm_hiders= (empty): the arms are held out by the arm-less body ONLY. Review fix 2026-12-16: the shared per-sex arms
# layer rendered from b_common with the default lost every voxel the COMMON outfit's sleeves (and trousers, hair) hide,
# so every other outfit showed a shoulder stub and floating hands. Shared arms need the game order
# body, feet, legs, ARM_R, ARM_L, chest, waist, hair, hands, head (sleeves drawn over the arms; the chest is held out by the arms).
if "arm_hiders" in opt:
    ARM_HIDERS = tuple(x for x in opt["arm_hiders"].split(",") if x)
HOLD_GAP = 3                 # body voxels this close to a layer do not hold it out (covered skin)
# frame size (owner 2026-12-14, size plan A+B+D adopted): 192 px frames holding the world area of render_layers.py's
# 256 px ones (art 1.5), the JSON says "art_scale" 0.75 (HeroSprites draws it at 1/(TEX_SCALE * art_scale));
# --art=2 renders the old 256 px frames
ART = float(opt.get("art", 1.5))
F, BASE = int(round(128 * ART)), int(round(30 * ART))    # frame size and feet height from the bottom
SUFFIX = opt.get("suffix", "")        # appended to every layer file name (a test set beside the current one)
ANCHOR = (F // 2, F - BASE)
ZONE = {"body": 248, "arm_l": 248, "arm_r": 248, "hair": 247, "legs": 253, "chest": 254, "head": 254, "feet": 252, "waist": 252, "hands": 252,
        "neck": 252, "ring": 252, "torch_flame": 249}     # 249 = flame glow marker (torch_flame.py)
MARKERS = (254, 253, 252, 247, 248, 249)
ONLY = [x for x in opt.get("layers", "").split(",") if x]     # --layers=: render, pack and write ONLY these layers' sheets
LAYER_NAME = {"hair": "hair_" + opt.get("hair", "loose_ponytail")}
# Head sprite (phase 1, docs/plans/handoff_head.md): --head_track=<head_track.py json> renders the body WITHOUT its head
# (the voxels above head_rules `cut_below_joint` in the head's own frame), held out by the raised bald head of
# head_vox.py, and writes per anim/row/frame where the head sprite goes into the body JSON (`head`):
# [dx, dy (the raised Head joint, sheet px from the anchor), head row, pitch index, behind (1: the arms are in front of
# the head: the head sprite is drawn under the body)].
HEAD = None
if opt.get("head_track"):
    HRULES = json.load(open(os.path.join(HERE, "head_rules.json")))
    HEAD = {"track": json.load(open(opt["head_track"])), "cut": HRULES["cut_below_joint"], "pitches": HRULES["pitches"]}
    _hs = np.load(opt.get("head_src", K.paths(sex)["working"] + "/sprites/head3") + "/bald.npz")
    HEAD["bald"] = _hs["p%d__idx" % HEAD["pitches"].index(0)].astype(np.float64) + 0.5
    HEAD["vpm"] = HEAD["track"]["vpm"]
HEAD_INFO = {}


def layer_file(ly):
    return layer_file0(ly) + SUFFIX


def layer_file0(ly):
    if ly == "body": return f"meshy_{sex[0]}_body"
    if ly in ARM_LAYERS: return f"meshy_{sex[0]}_{ly}"
    if ly.endswith(("_arm_l", "_arm_r")): return f"{PREFIX}_{ly}"          # a piece's sleeve / glove
    if ly in ("legs", "feet", "chest", "waist", "hands", "head", "neck", "ring"): return f"{PREFIX}_{ly}"
    if ly == "hair":       # --hair_on=<name> overrides the head piece's outfit; --hair_on= (empty) = the bare hair layer
        on = opt.get("hair_on", outfit)
        return f"meshy_{sex[0]}_{LAYER_NAME['hair']}" + (f"_on_{on}" if on else "")
    return f"meshy_{ly}"                    # an item: meshy_sword


# ---------------------------------------------------------------- scene
CM.reset()
scene = bpy.context.scene
cam = CM.camera(256, 256, base_from_bottom=60, ss=1)     # the world area of a 256 px frame, drawn into F px
cam.data.ortho_scale *= CM.ART_SCALE / 2.0
scene.render.resolution_x = scene.render.resolution_y = F
CM.lights()
bpy.data.lights["Sun"].angle = math.radians(18.0)
yaws = RC.row_yaws(cam)
orbit = bpy.data.objects.new("Orbit", None); scene.collection.objects.link(orbit)
bpy.context.view_layer.update()      # new objects' matrix_world is only set by an update
for n in ("Cam", "Sun", "Fill"):
    o = bpy.data.objects.get(n)
    if o is not None:
        mw = o.matrix_world.copy(); o.parent = orbit; o.matrix_world = mw
for r in range(8):           # frame r+1 = row r: turning the camera and lights by -yaw = turning the hero by +yaw
    orbit.rotation_euler = (0.0, 0.0, -(yaws[r] + math.pi + YAW_OFF))   # the hero faces -Y; row_yaws assumes +Y
    orbit.keyframe_insert("rotation_euler", frame=r + 1)
for fc in (orbit.animation_data.action.fcurves if hasattr(orbit.animation_data.action, "fcurves") else []):
    for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
scene.frame_start, scene.frame_end = 1, 8
scene.render.use_persistent_data = True
scene.render.image_settings.color_depth = "8"

mat_col = bpy.data.materials.new("vox_col"); mat_col.use_nodes = True
nt = mat_col.node_tree; bsdf = nt.nodes["Principled BSDF"]
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "col"; at.attribute_type = "GEOMETRY"
nt.links.new(at.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.85
if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.15

import voxkit as VK
from voxkit import dense, dilate


mat_glow = bpy.data.materials.new("vox_glow"); mat_glow.use_nodes = True       # the torch flame: emissive, no shading
_nt = mat_glow.node_tree
for _n in list(_nt.nodes):
    if _n.type != "OUTPUT_MATERIAL": _nt.nodes.remove(_n)
_em = _nt.nodes.new("ShaderNodeEmission"); _em.inputs["Strength"].default_value = float(opt.get("glow", 1.8))
_at = _nt.nodes.new("ShaderNodeAttribute"); _at.attribute_name = "col"; _at.attribute_type = "GEOMETRY"
_nt.links.new(_at.outputs["Color"], _em.inputs["Color"])
_nt.links.new(_em.outputs["Emission"], [n for n in _nt.nodes if n.type == "OUTPUT_MATERIAL"][0].inputs["Surface"])


def make_obj(name, idx, rgb, zone):
    return VK.make_obj(name, idx, rgb, zone, mat_glow if zone == 249 else mat_col, VOX)


def set_engine(marker):
    # review fix 2026-12-16: the zone pass must be exact. Blender's default dither (1.0) moved ~20 % of the marker
    # alphas by +-1 (254 -> 253 / 255, skin 248 -> hair 247): speckled tints in game. Colour pass unchanged.
    scene.render.dither_intensity = 0.0 if marker else 1.0
    if marker:
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light = "FLAT"; scene.display.shading.color_type = "VERTEX"
        scene.display.render_aa = "OFF"
        scene.view_settings.view_transform = "Standard"
        return
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    if ENGINE == "eevee":
        for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
            try:
                scene.render.engine = e; break
            except TypeError:
                continue
        scene.eevee.taa_render_samples = SAMPLES
    else:
        scene.render.engine = "CYCLES"; scene.cycles.samples = SAMPLES
        scene.cycles.use_denoising = False
    scene.render.filter_size = 0.9


def head_place(tf, hv, arms_idx):
    """per row: [dx, dy, head row, pitch index, behind] (see HEAD above)"""
    from bpy_extras.object_utils import world_to_camera_view
    import mathutils as mu
    jw = mu.Vector(tf["joint_up"]) * VOX
    fu = mu.Matrix(tf["R_up"]) @ mu.Vector((0, -1, 0))
    pk = int(np.argmin([abs(p - tf["pitch_up"]) for p in HEAD["pitches"]]))
    cams = []
    for r in range(8):
        scene.frame_set(r + 1); bpy.context.view_layer.update()
        cams.append(np.array(cam.matrix_world.inverted()))
    out = []
    av = (arms_idx + 0.5) * VOX if len(arms_idx) else np.zeros((0, 3))
    hw = hv * VOX
    cell = 1.5 * VOX
    for r in range(8):
        scene.frame_set(r + 1); bpy.context.view_layer.update()
        v = world_to_camera_view(scene, cam, jw)
        dx, dy = v.x * F - ANCHOR[0], (1.0 - v.y) * F - ANCHOR[1]
        db = cams[r][:3, :3] @ np.array(fu)
        rr = int(np.argmax([np.dot(db, cams[q][:3, :3] @ np.array((0.0, -1.0, 0.0))) for q in range(8)]))
        behind = 0
        if len(av):
            def ras(pts):
                pc = pts @ cams[r][:3, :3].T + cams[r][:3, 3]
                c = np.floor(pc[:, :2] / cell).astype(np.int64); key = c[:, 0] * 100003 + c[:, 1]
                o = np.argsort(-pc[:, 2]); k_, first = np.unique(key[o], return_index=True)
                return dict(zip(k_.tolist(), (-pc[o, 2])[first].tolist()))     # nearest depth (camera looks -Z)
            hd, ad = ras(hw), ras(av)
            nearer = sum(1 for k_, z in ad.items() if k_ in hd and z < hd[k_] - 2 * VOX)
            behind = int(nearer >= 6)
        out.append([round(dx, 2), round(dy, 2), rr, pk, behind])
    scene.frame_set(1)
    return out


view_tf0 = scene.view_settings.view_transform
order, T0, n_frames = [], time.time(), 0
KEEP = set(x for x in opt.get("keep", "").split(",") if x)     # anims whose frames in WORK are reused, not re-rendered
if not KEEP:
    shutil.rmtree(WORK, ignore_errors=True); os.makedirs(WORK)
else:
    import glob as _g
    for fp in _g.glob(os.path.join(WORK, "*", "*.png")):
        if os.path.basename(fp).split("_")[0] not in KEEP: os.remove(fp)
layers_seen = []
for game, n in ANIMS:
    for i in range(n):
        if game in KEEP:
            for ly_ in sorted(os.listdir(WORK)):
                if ly_ not in layers_seen and (not ONLY or ly_ in ONLY): layers_seen.append(ly_)
            order.append((game, i)); continue
        if LIMIT and n_frames >= LIMIT: break
        d = np.load(os.path.join(SRC, f"{game}_{i:02d}.npz"))
        lys = [k[:-5] for k in d.files if k.endswith("__idx")]
        # a chest worn: both arm layers exist, sleeves or not (the bare skin less what the chest covers)
        chest_arms = ["chest_arm_l", "chest_arm_r"] if "chest" in lys else []
        lys += [l for l in chest_arms if l not in lys and l[6:] + "__idx" in d.files]
        if opt.get("ref") and chest_arms:          # skin_check.py: the unsplit look (body, arms and the whole chest as one layer)
            lys.append("ref")
        if ONLY: lys = [l for l in lys if l in ONLY]
        for o in list(bpy.data.objects):
            if o.type == "MESH": bpy.data.objects.remove(o, do_unlink=True)
        for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
        body_idx = d["body__idx"].astype(np.int32); body_rgb = d["body__rgb"]
        arm_ = [a_ for a_ in ARM_LAYERS if a_ + "__idx" in d.files]
        arms_idx = np.concatenate([np.zeros((0, 3), np.int32)] + [d[a_ + "__idx"].astype(np.int32) for a_ in arm_])      # both
        arms_rgb = np.concatenate([np.zeros((0, 3), np.uint8)] + [d[a_ + "__rgb"] for a_ in arm_])
        objs = {}
        for ly in lys:
            if ly == "ref":
                REF = ("chest", "chest_arm_l", "chest_arm_r", "hands", "hands_arm_l", "hands_arm_r")
                pick = lambda ns, k_: [d[n + k_] for n in ns if n + k_ in d.files]
                cl = np.concatenate(pick(REF, "__idx") + pick(REF, "__cover")).astype(np.int32)
                cc_ = np.concatenate(pick(REF, "__rgb") + [np.full((len(x), 3), 90, np.uint8) for x in pick(REF, "__cover")])
                sk = np.r_[body_idx, arms_idx]; skc = np.r_[body_rgb, arms_rgb]
                lo4 = np.minimum(cl.min(0), sk.min(0)) - HOLD_GAP - 1
                shape4 = tuple((np.maximum(cl.max(0), sk.max(0)) - lo4 + HOLD_GAP + 2).tolist())
                near4 = dilate(dense(cl, lo4, shape4), HOLD_GAP)
                q4 = sk - lo4; bare4 = ~near4[q4[:, 0], q4[:, 1], q4[:, 2]]
                objs["ref"] = make_obj("ref", cl, cc_, ZONE["chest"])[0]
                make_obj("ref__skin", sk[bare4], skc[bare4], ZONE["body"])
                continue
            arm_of = ly[-5:] if ly.endswith(("_arm_l", "_arm_r")) else None          # a piece's sleeve / glove layer
            torso = ly[:-6] if arm_of else None
            skin_i = np.zeros((0, 3), np.int32); skin_c = np.zeros((0, 3), np.uint8)
            if ly + "__idx" in d.files:
                idx = d[ly + "__idx"].astype(np.int32); rgb = d[ly + "__rgb"]
            else:
                idx, rgb = skin_i, skin_c          # a sleeveless chest: the arm layer is skin only
            lo = np.minimum(idx.min(0), body_idx.min(0)) - HOLD_GAP - 1 if len(idx) else body_idx.min(0) - 2 * HOLD_GAP
            cov = d[ly + "__cover"].astype(np.int32) if ly + "__cover" in d.files else np.zeros((0, 3), np.int32)
            if len(cov) and len(idx):         # the covered skin as the garment's lining: the nearest cloth colour, darker
                shape = tuple((np.maximum(np.maximum(idx.max(0), body_idx.max(0)), cov.max(0)) - lo + HOLD_GAP + 2).tolist())
                lo_ = np.minimum(lo, cov.min(0) - 1); shape = tuple(int(x) for x in np.array(shape) + (lo - lo_)); lo = lo_
                g = dense(idx, lo, shape)
                qc = cov - lo; cov = cov[~g[qc[:, 0], qc[:, 1], qc[:, 2]]]
                cg = np.zeros(shape + (3,), np.float32); has = g.copy()
                q = idx - lo; cg[q[:, 0], q[:, 1], q[:, 2]] = rgb
                for _ in range(6):        # spread the cloth colour inward a voxel at a time
                    if has.all(): break
                    acc_ = np.zeros_like(cg); n_ = np.zeros(shape, np.float32)
                    for ax in range(3):
                        for sg in (1, -1):
                            acc_ += np.roll(cg * has[..., None], sg, ax); n_ += np.roll(has, sg, ax)
                    new_ = (~has) & (n_ > 0)
                    cg[new_] = acc_[new_] / n_[new_][:, None]; has |= new_
                qc = cov - lo
                cc = np.where(has[qc[:, 0], qc[:, 1], qc[:, 2]][:, None], cg[qc[:, 0], qc[:, 1], qc[:, 2]], rgb.mean(0))
                idx = np.r_[idx, cov]; rgb = np.r_[rgb, np.clip(cc * 0.7, 0, 255).astype(np.uint8)]
            if torso == "chest" and "arm" + ly[-2:] + "__idx" in d.files:          # the bare skin the chest leaves uncovered
                skin_i = d["arm" + ly[-2:] + "__idx"].astype(np.int32); skin_c = d["arm" + ly[-2:] + "__rgb"]
                cloth = np.r_[idx, d["chest__idx"].astype(np.int32)]
                lo3 = np.minimum(cloth.min(0), skin_i.min(0)) - HOLD_GAP - 1
                shape3 = tuple((np.maximum(cloth.max(0), skin_i.max(0)) - lo3 + HOLD_GAP + 2).tolist())
                near3 = dilate(dense(cloth, lo3, shape3), HOLD_GAP)
                qs = skin_i - lo3; bare = ~near3[qs[:, 0], qs[:, 1], qs[:, 2]]
                skin_i, skin_c = skin_i[bare], skin_c[bare]
            if not len(idx) and not len(skin_i):
                continue
            if ly == "body" and HEAD is not None:      # the head goes to the head sprite: cut, held out by the raised head
                tf = HEAD["track"]["anims"][game]["frames"][i]
                Rm = np.array(tf["R"]); jv = np.array(tf["joint"])
                loc = ((idx + 0.5) - jv) @ Rm          # rows of R^T: the voxel in the head's rest frame
                vp = HEAD["vpm"]
                hm = (loc[:, 2] > -HEAD["cut"] * vp) & (np.abs(loc[:, 0]) < 0.16 * vp) & (np.abs(loc[:, 1]) < 0.2 * vp)
                idx, rgb = idx[~hm], rgb[~hm]
                hv = np.array(tf["joint_up"]) + HEAD["bald"] @ np.array(tf["R_up"]).T
                hq = np.unique(np.floor(hv).astype(np.int32), axis=0)
                h = make_obj("body__hold_head", hq, np.zeros((len(hq), 3), np.uint8), 0)[0]; h.is_holdout = True
                HEAD_INFO[(game, i)] = head_place(tf, hv, arms_idx)
            if len(idx):
                objs[ly] = make_obj(ly, idx, rgb, ZONE.get(torso or ly, 0))[0]
            if len(skin_i):
                sk_ = make_obj(ly + "__skin", skin_i, skin_c, ZONE["arm_l"])[0]
                if ly not in objs: objs[ly] = sk_
            if ly != "body":     # its holdout: the body less the skin within HOLD_GAP of the layer (and its lining)
                own = np.r_[idx, skin_i]
                if ly in SHARED or ly in ARM_LAYERS or ly in SPLIT or arm_of or not len(arms_idx):
                    hb, hc = body_idx, body_rgb
                else:
                    hb, hc = np.r_[body_idx, arms_idx], np.r_[body_rgb, arms_rgb]
                lo2 = np.minimum(own.min(0), hb.min(0)) - HOLD_GAP - 1
                shape2 = tuple((np.maximum(np.maximum(own.max(0), hb.max(0)) - lo2 + HOLD_GAP + 2, 1)).tolist())
                near = dilate(dense(own, lo2, shape2), HOLD_GAP)
                qb = hb - lo2
                keep = ~near[qb[:, 0], qb[:, 1], qb[:, 2]]
                if keep.any():
                    h = make_obj(ly + "__hold", hb[keep], hc[keep], 0)[0]
                    h.is_holdout = True
                an = "arm" + ly[-2:]
                if torso == "hands" and an + "__idx" in d.files and opt.get("glove_hold", "1") != "0":
                    # a glove is drawn after the arm: the arm entering its cuff must cut it, else the open cuff reads as a hole
                    ak = d[an + "__idx"].astype(np.int32)
                    lo5 = np.minimum(own.min(0), ak.min(0)) - 3
                    shape5 = tuple((np.maximum(own.max(0), ak.max(0)) - lo5 + 4).tolist())
                    qa = ak - lo5; free = ~dilate(dense(own, lo5, shape5), 1)[qa[:, 0], qa[:, 1], qa[:, 2]]
                    if free.any():
                        h = make_obj(ly + "__hold_skin", ak[free], d[an + "__rgb"][free], 0)[0]
                        h.is_holdout = True
                holds = []
                if ly in ARM_LAYERS:   # drawn after the lower pieces and the hair: those hide it where in front
                    holds = list(ARM_HIDERS)
                if arm_of:             # behind its own torso part
                    holds = [torso]
                if (ly == "arm_l" or arm_of == "arm_l") and game.split("_")[0] not in POSE_ANIMS:
                    holds += ["arm_r", (torso or "arm") + "_arm_r"]          # the right arm in front hides the left
                for p_ in holds:
                    if p_ != ly and p_ + "__idx" in d.files:
                        h = make_obj(ly + "__hold_" + p_, d[p_ + "__idx"].astype(np.int32), d[p_ + "__rgb"], 0)[0]
                        h.is_holdout = True
        if opt.get("debug_blend"):
            bpy.ops.wm.save_as_mainfile(filepath=opt["debug_blend"]); sys.exit(0)
        for ly in lys:
            if ly not in objs: continue
            if ly not in layers_seen: layers_seen.append(ly)
            for o in bpy.data.objects:
                if o.type == "MESH": o.hide_render = not (o.name in (ly, ly + "__skin") or o.name.startswith(ly + "__hold"))
            dd = os.path.join(WORK, ly); os.makedirs(dd, exist_ok=True)
            set_engine(False)
            t = time.time()
            scene.render.filepath = os.path.join(dd, f"{game}_{i:02d}_f_")
            bpy.ops.render.render(animation=True)
            tc = time.time() - t
            for o in bpy.data.objects:          # the zone pass: the layer alone, flat colour, no anti-aliasing
                if o.type == "MESH": o.hide_render = o.name not in (ly, ly + "__skin")
            both_ = [bpy.data.objects[n_] for n_ in (ly, ly + "__skin") if n_ in bpy.data.objects]
            for o in both_:
                ca_ = o.data.color_attributes
                ca_.active_color_name = "zone"; ca_.render_color_index = ca_.find("zone")
            set_engine(True)
            scene.render.filepath = os.path.join(dd, f"{game}_{i:02d}_m_")
            bpy.ops.render.render(animation=True)
            for o in both_:
                ca_ = o.data.color_attributes
                ca_.active_color_name = "col"; ca_.render_color_index = ca_.find("col")
            print("SREND", game, i, ly, "colour", round(tc, 1), "s marker", round(time.time() - t - tc, 1), "s", flush=True)
        order.append((game, i)); n_frames += 1
print("SREND rendered", n_frames, "poses in", round(time.time() - T0, 1), "s", flush=True)


if ONLY and not layers_seen:
    print("SREND WARNING: --layers=%s matched no layer in the voxel files; nothing written" % ",".join(ONLY), flush=True)

def heal_black(px, thr=0.03, grow=0.12):
    """opaque pure-black pixels (seam texels of the body texture shadowed at the shoulder: the owner's 'black gap') and the
    dark pixels touching them take the mean of the nearby normal pixels. A pixel is black when its largest channel is < thr (body 0.03, arms: luma < 0.21); pixels touching those with luma < grow are healed too."""
    rgb = px[..., :3]; a = px[..., 3]
    lum = 0.3 * rgb[..., 0] + 0.59 * rgb[..., 1] + 0.11 * rgb[..., 2]     # dark reds count too (the male's seam texels are dark red-brown)
    black = (a > 0.5) & (np.minimum(rgb.max(-1), lum * 2.0) < thr)
    if not black.any(): return px
    def dil(m):
        p = np.pad(m, 1); return sum(p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) > 0
    bad = black | (dil(black) & (a > 0.5) & (lum < grow))
    good = (a > 0.5) & ~bad
    out = px.copy()
    for _ in range(4):
        w = good.astype(np.float32); acc = np.zeros_like(rgb); n = np.zeros(a.shape, np.float32)
        pr = np.pad(out[..., :3] * w[..., None], ((1, 1), (1, 1), (0, 0))); pw = np.pad(w, 1)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                acc += pr[1 + dy:pr.shape[0] - 1 + dy, 1 + dx:pr.shape[1] - 1 + dx]; n += pw[1 + dy:pw.shape[0] - 1 + dy, 1 + dx:pw.shape[1] - 1 + dx]
        fill = bad & (n > 0)
        out[..., :3][fill] = (acc[fill] / n[fill][:, None])
        good = good | fill; bad = bad & ~fill
        if not bad.any(): break
    return out

# ---------------------------------------------------------------- pack (render_layers.pack, zones path)
PAGE = 4096
for ly in layers_seen:
    crops = []
    for game, i in order:
        for r in range(8):
            fp = os.path.join(WORK, ly, f"{game}_{i:02d}_f_{r + 1:04d}.png")
            if not os.path.exists(fp):
                crops.append((r, game, i, None, 0, 0)); continue
            px = CM.load_rgba(fp)
            if ly in ("body",) + ARM_LAYERS and opt.get("heal", "1") != "0": px = heal_black(px, *((0.42, 0.30) if ly in ARM_LAYERS else (0.03, 0.12)))       # pure-black texel specks at the shoulder (torch_flame.py notes)
            z = np.round(CM.load_rgba(os.path.join(WORK, ly, f"{game}_{i:02d}_m_{r + 1:04d}.png"))[..., 0] * 255.0)
            z = np.where(np.isin(z, MARKERS), z, 0)
            px[..., 3] = np.where((z > 0) & (px[..., 3] > .95), z / 255.0, np.where(px[..., 3] > .9, 1.0, px[..., 3]))
            al = px[..., 3] > 0.004
            if not al.any():
                crops.append((r, game, i, None, 0, 0)); continue
            ys, xs = np.where(al)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            crops.append((r, game, i, px[y0:y1, x0:x1], int(x0 - ANCHOR[0]), int(y0 - ANCHOR[1])))
    pages, x, y, shelf, placed = [[]], 0, 0, 0, []
    for r, game, i, img, ox, oy in crops:
        if img is None:
            placed.append((r, game, [0, 0, 0, 0, 0, 0, 0])); continue
        h, w = img.shape[:2]
        if x + w + 2 > PAGE: x, y, shelf = 0, y + shelf + 2, 0
        if y + h > PAGE: pages.append([]); x, y, shelf = 0, 0, 0
        pages[-1].append((x, y, img)); placed.append((r, game, [len(pages) - 1, x, y, w, h, ox, oy]))
        x += w + 2; shelf = max(shelf, h)
    name = layer_file(ly); names, masks = [], []
    for k, its in enumerate(pages):
        H_ = max(yy + im.shape[0] for xx, yy, im in its) if its else 1
        sheet = np.zeros((H_, PAGE, 4), np.float32)
        for xx, yy, im in its: sheet[yy:yy + im.shape[0], xx:xx + im.shape[1]] = im
        fn = f"{name}.png" if k == 0 else f"{name}_{k}.png"
        CM.save_rgba(sheet, os.path.join(OUT, fn)); names.append(fn)
        mk = np.zeros_like(sheet); mk[..., 3] = np.isin(np.round(sheet[..., 3] * 255.0), MARKERS)
        if mk[..., 3].any():
            mfn = f"{name}_mask.png" if k == 0 else f"{name}_mask_{k}.png"
            CM.save_rgba(mk, os.path.join(OUT, mfn)); masks.append(mfn)
    anims = {}
    # frames in anim order per row (the json's rows are the 8 directions)
    for r, game, e in placed:
        anims.setdefault(game, [[] for _ in range(8)])[r].append(e)
    extra = {}
    if ly == "body" and HEAD_INFO:
        hd_ = {}
        for game, i in order:
            if (game, i) in HEAD_INFO:
                rows_ = hd_.setdefault(game, [[] for _ in range(8)])
                for r in range(8): rows_[r].append(HEAD_INFO[(game, i)][r])
        extra = {"head": hd_, "head_pitches": HEAD["pitches"]}
    with open(os.path.join(OUT, f"{name}.json"), "w") as fh:
        json.dump(dict({"scale": 2, "pages": names, "anims": anims, **extra}, **({"art_scale": ART / 2.0} if ART != 2.0 else {}), **({"masks": masks} if masks else {})), fh, separators=(",", ":"))
    print("SREND layer", name, len(crops), "frames", len(names), "page(s)", flush=True)
print("SREND DONE", round(time.time() - T0, 1), "s", flush=True)
