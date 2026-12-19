"""Sprite production (docs/plans/sprite_production.md), step 1: voxelise every LAYER of an outfit in every pose.

blender -b --factory-startup --python tools/blender/char_pipeline/sprite_vox.py -- <sex> <outfit>
        [--hair=loose_ponytail] [--cls=1h] [--items=sword]
        [--anims=stance:Combat_Stance:8:loop,run:Run_03:16:loop,slash:Right_Hand_Sword_Slash:12:once]
        [--slots=legs,feet,...] [--pieces=f_legs_blacksmith,...] [--bare=1] [--out=<dir under sprites/>]

Single-piece runs (2026-12-15, kept-pieces batch): the body is always voxelised (the holdout and the covered skin need
it); `--slots=` keeps only the layers of those slots (head chest waist legs feet hands neck ring, `hair`, and an item's
name) and `--pieces=` only those piece names (`.L`/`.R` share one name); with either, other pieces are not sampled.
`--bare=1` fits the hair as if no head piece were worn (the bare hair layer). `--hair=none` drops the hair. A filtered run
writes npz files that hold ONLY its layers (plus body, arms): give it its own `--out=`.

Skirt cloth (2026-12-16, handoff_cloth.md "Sprite voxels"): `--cloth=kin` solves cloth_bake.py's kinematic skirt for the
outfit's cloth piece (cloth_rules.json; magic, fancy3, brothel) at every sprite pose, on the very action voxelised (grip
actions too), via cloth_vox.py; `--cloth=<dir>` uses cloth_bake npz files instead (clips without one keep the skin).
`--cloth_like=Dead:Roll_Dodge,...` gives a clip another clip's `kin.clips` override. Without `--cloth` nothing changes.

Reads  working/outfit_<outfit>_rigged.blend, working/hair_<style>_rigged.blend, working/grip_<cls>.blend (the
       grip-posed actions `<clip>__<cls>` and the items' actions `<item>__<clip>__<cls>`, made by
       meshy_anim/grip_poses.py --save), art_src/characters/items/working/items_sized.blend (the items)
Writes working/sprites/<outfit>/<anim>_<i>.npz: per layer `<layer>__idx` (int16 voxel indices, 1/168 u voxels,
       origin at the floor under the anim's first-frame hips) and `<layer>__rgb` (uint8 sRGB), plus `vpm`.

Unlike voxelise_pilot.py (one grid, each voxel to the OUTERMOST object), every layer keeps all of its own voxels,
also those another piece covers: layers are drawn and swapped one by one in the game (per-piece layers, owner
2026-12-14). The body is the WHOLE body (its worn-skin mask off): any outfit may be worn over it.
"""
import bpy, sys, os, json, glob, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
import torch_flame as TF

a = C.args()
sex, outfit = a[0], a[1]
opt = {k: v for k, v in (x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)}
hair_style = opt.get("hair", "loose_ponytail" if sex == "female" else "short")
cls = opt.get("cls", "1h")
items = [x for x in opt.get("items", "sword").split(",") if x]
ANIMS = [x.split(":") for x in opt.get(
    "anims", "stance:Combat_Stance:8:loop,run:Run_03:16:loop,slash:Right_Hand_Sword_Slash:12:once").split(",")]
VOX_PER_U, HEIGHT_U = 168.0, 1.65
tag = sex[0]
P = C.paths(sex)
OUT = os.path.join(P["working"], "sprites", opt.get("out", outfit)); os.makedirs(OUT, exist_ok=True)
GRIP = opt.get("grip_file", P["working"] + f"/grip_{cls}.blend")
SLOTS = [x for x in opt.get("slots", "").split(",") if x]
PIECES = [x for x in opt.get("pieces", "").split(",") if x]
BARE = opt.get("bare", "0") != "0"
HELD = [x for x in opt.get("held", "").split(",") if x]     # items on a bone as hold_items.py put them (quiver, book)

bpy.ops.wm.open_mainfile(filepath=P["working"] + f"/outfit_{outfit}_rigged.blend")
rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
FISTK = C.add_fist_keys(body, sex)
pieces = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig and o is not body]
for m in body.modifiers:            # the whole body: the worn-skin mask off
    if m.type == "MASK":
        m.show_render = m.show_viewport = False

for hb in glob.glob(P["working"] + f"/hair_{hair_style}_rigged.blend"):
    with bpy.data.libraries.load(hb) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("hair_")]
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o); o.parent = rig
        for m in o.modifiers:
            if m.type == "ARMATURE": m.object = rig
        sk = o.data.shape_keys; hg = json.loads(o.get("headgear", "{}"))
        if sk:                      # the hair files are saved with every key at 1: start from the fitted hair
            for kb in sk.key_blocks[1:]: kb.value = 0.0
        worn = [] if BARE else [p.name.split(".")[0] for p in pieces if p.name.startswith(f"{tag}_head_")]
        for wn in worn:             # the same headgear rules as anim_test / hair_check
            if wn in hg.get("hides_hair", []): o.hide_render = True
            for kn in ("hat", "helm"):
                if wn in hg.get(kn, []) and sk and kn in sk.key_blocks: sk.key_blocks[kn].value = 1.0
            if wn in hg.get("on", []) and sk and "on_" + wn in sk.key_blocks:
                for kb in sk.key_blocks[1:]: kb.value = 0.0
                sk.key_blocks["on_" + wn].value = 1.0
        if not o.hide_render:
            pieces.append(o)

# grip-posed actions and the held items
if os.path.exists(GRIP):
    with bpy.data.libraries.load(GRIP) as (src, dst):
        dst.actions = [n for n in src.actions if n.endswith("__" + cls) or n.endswith("__" + cls + "__fist")]
item_objs = []
if items:
    with bpy.data.libraries.load("A:/IdleRealm/art_src/characters/items/working/items_sized.blend") as (src, dst):
        dst.objects = [n for n in items if n in src.objects]
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o); o.parent = None; o.rotation_mode = "QUATERNION"
        if o.animation_data is None: o.animation_data_create()
        item_objs.append(o)


if HELD:
    with bpy.data.libraries.load("A:/IdleRealm/art_src/characters/items/working/held_%s.blend" % sex) as (src, dst):
        dst.objects = [n for n in HELD if n in src.objects]
    for o in dst.objects:
        mpi, pb, mb = o.matrix_parent_inverse.copy(), o.parent_bone, o.matrix_basis.copy()
        bpy.context.scene.collection.objects.link(o)
        o.parent = rig; o.parent_type = "BONE"; o.parent_bone = pb if pb in rig.data.bones else C.PREFIX + pb.split(":")[-1]
        o.matrix_parent_inverse = mpi; o.matrix_basis = mb
        item_objs.append(o); print("SPRITE held", o.name, "on", o.parent_bone, flush=True)
BEND = json.load(open(opt["bend"])) if opt.get("bend") else {}
if BEND:
    for o in item_objs:
        if o.name == "fishing_rod":
            ico = [v.co.copy() for v in o.data.vertices]; zmax = max(c.z for c in ico); xc = -0.055; z0 = 0.32; kk_ = 1.0 / (zmax - z0)
            from mathutils import Vector as V_
            o.shape_key_add(name="Basis", from_mix=False)
            for nm_, dv_ in (("px", V_((1, 0, 0))), ("nx", V_((-1, 0, 0))), ("py", V_((0, 1, 0))), ("ny", V_((0, -1, 0)))):
                kb_ = o.shape_key_add(name="bend_" + nm_, from_mix=False)
                for i_, c_ in enumerate(ico):
                    if c_.z <= z0: continue
                    ph_ = kk_ * (c_.z - z0); off_ = V_((c_.x - xc, c_.y, 0.0)); od_ = off_.dot(dv_); perp_ = off_ - dv_ * od_
                    ce_ = V_((xc, 0, z0)) + dv_ * (1 - math.cos(ph_)) / kk_ + V_((0, 0, 1)) * math.sin(ph_) / kk_
                    kb_.data[i_].co = ce_ + perp_ + od_ * (dv_ * math.cos(ph_) - V_((0, 0, 1)) * math.sin(ph_))
                kb_.value = 0.0
HELD_OBJS = set(o.name for o in item_objs if o.name in HELD)


def layer_of(o):
    if o is body: return "body"
    if o in item_objs: return o.name
    if o.name.startswith("hair_"): return "hair"
    return o.name.split("_")[1].split(".")[0]          # f_feet_common.L -> feet (L and R share one layer)


from voxkit import base_image, tex_of, flat_colour, samples, rng


def set_action(ob, name):
    act = bpy.data.actions.get(name)
    if act is None: return None
    C.set_clip(ob, name)
    return act


C.rest(rig)
vv = np.empty(len(body.data.vertices) * 3); body.data.vertices.foreach_get("co", vv)
vv = (np.c_[vv.reshape(-1, 3), np.ones(len(body.data.vertices))] @ np.array(body.matrix_world).T)[:, :3]
vpm = VOX_PER_U * HEIGHT_U / float(vv[:, 2].max() - vv[:, 2].min())
hips = rig.pose.bones[C.PREFIX + "Hips"]
# the skin each layer covers (the body's hide.<piece> groups): drawn in that layer as its lining, so an opening in
# the garment (the Meshy trousers' crotch) shows cloth, never the shared body layer's skin
gi = {g.index: g.name for g in body.vertex_groups}
COVER = {}
for v in body.data.vertices:
    for g in v.groups:
        nm = gi[g.group]
        if nm.startswith("hide.") and nm != "hide.worn" and g.weight > 0.5:
            ob_ = bpy.data.objects.get(nm[5:])
            if ob_ is not None: COVER.setdefault(layer_of(ob_), set()).add(v.index)
COVER = {k: np.isin(np.arange(len(body.data.vertices)), list(v)) for k, v in COVER.items()}
print("SPRITE cover verts", {k: int(v.sum()) for k, v in COVER.items()}, flush=True)
# the arms (upper arm, forearm, hand and fingers; not the clavicle) as their own layer `arms` (size plan A,
# 2026-12-14): the rest of the body, the lower pieces and the hair then never depend on the arms, so a weapon class's
# arm pose can share them; --arms=0 keeps one body layer
ARMS = opt.get("arms", "1") != "0"
ARM_W = np.zeros(len(body.data.vertices))
for v in body.data.vertices:
    for g in v.groups:
        b = gi[g.group].split(":")[-1]
        if b.startswith(("LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand")):
            ARM_W[v.index] += g.weight
ARM = ARM_W > 0.5
print("SPRITE arm verts", int(ARM.sum()), "split", ARMS, flush=True)
objs = [body] + pieces + item_objs
if SLOTS or PIECES:            # single-piece run: only the named layers (the body stays: holdout and covered skin)
    objs = [o for o in objs if o is body
            or ((not SLOTS or layer_of(o) in SLOTS) and (not PIECES or o.name.split(".")[0] in PIECES or layer_of(o) in PIECES))]
print("SPRITE layers", sorted({layer_of(o) for o in objs}), "vpm", round(vpm, 2), flush=True)
CLOTH = None
if opt.get("cloth"):           # the skirt follows the kinematic cloth solve (or a bake) instead of its armature skin
    import cloth_vox as CV
    like = dict(x.split(":") for x in opt.get("cloth_like", "").split(",") if x)
    CLOTH = CV.make(opt["cloth"], outfit, rig, body, like)
    if CLOTH is not None and CLOTH.o not in objs:
        CLOTH = None           # the cloth piece is not voxelised in this run
    if CLOTH is not None:
        CLOTH.prepare([c for _, c, _, _ in ANIMS])     # at rest (C.rest above)
    print("SPRITE cloth", opt["cloth"], CLOTH.name if CLOTH else "none", like, flush=True)

T0 = time.time(); n_done = 0
for game, clip, n, mode in ANIMS:
    n = int(n)
    name = f"{clip}__{cls}" if bpy.data.actions.get(f"{clip}__{cls}") else clip
    act = set_action(rig, name)
    if act is None:
        print("SPRITE missing clip", name, flush=True); continue
    if FISTK:
        sk_ = body.data.shape_keys
        if sk_.animation_data is None: sk_.animation_data_create()
        fa_ = bpy.data.actions.get(name + "__fist")
        sk_.animation_data.action = fa_
        if fa_ is not None and hasattr(sk_.animation_data, "action_slot") and fa_.slots: sk_.animation_data.action_slot = fa_.slots[0]
        if fa_ is None:
            for k_ in FISTK: sk_.key_blocks[k_].value = 0.0
        print("SPRITE fist action", name, fa_.name if fa_ else None, flush=True)
    if BEND:
        for it in item_objs:
            if it.name == "fishing_rod" and it.data.shape_keys: print("SPRITE rod bend", name, flush=True)
    for it in item_objs:
        if it.name in HELD_OBJS: continue
        ia = bpy.data.actions.get(f"{it.name}__{name}")
        it.hide_render = ia is None
        if ia is not None: C.set_clip(it, ia.name)
    f0, f1 = act.frame_range
    bpy.context.scene.frame_set(int(f0))
    h0 = rig.matrix_world @ hips.head
    off = np.array([h0.x, h0.y, 0.0])             # the floor under the first frame's hips
    for i in range(n):
        fr = f0 + (f1 - f0) * (i / n if mode == "loop" else i / max(n - 1, 1))
        bpy.context.scene.frame_set(int(fr), subframe=fr - int(fr))
        if CLOTH is not None:
            push = CLOTH.apply(name)
            print("SPRITE cloth push", round(push, 3), flush=True)
        if BEND and name in BEND:
            bl_ = BEND[name]; i0_ = min(int(fr), len(bl_) - 1); i1_ = min(i0_ + 1, len(bl_) - 1); w_ = fr - int(fr)
            for it in item_objs:
                if it.name == "fishing_rod" and it.data.shape_keys:
                    for j_, nm_ in enumerate(("px", "nx", "py", "ny")):
                        it.data.shape_keys.key_blocks["bend_" + nm_].value = bl_[i0_][j_] * (1 - w_) + bl_[i1_][j_] * w_
        dg = bpy.context.evaluated_depsgraph_get()
        out = {"vpm": np.float32(vpm)}
        acc = {}
        for o in objs:
            if o.hide_render: continue
            Pp, col, sv = samples(o, dg, vpm, off)
            if len(Pp) == 0: continue
            if o is body and opt.get("shoulder_fix", "1") != "0": col = TF.fix_dark_shoulder(rig, C, Pp, col, off, vpm)     # black shoulder gap (torch_flame.py)
            if o is body and ARMS:
                a_ = ARM[sv]
                acc.setdefault("arms", []).append((Pp[a_], col[a_]))
                acc.setdefault("body", []).append((Pp[~a_], col[~a_]))
            else:
                if o in item_objs and "flame_top" in o.keys(): col = TF.brighten(col)     # torch albedo lift (torch_flame.py)
                acc.setdefault(layer_of(o), []).append((Pp, col))
                if o in item_objs and "flame_top" in o.keys(): TF.add_flame(acc, o, dg, off, vpm, i)     # flame voxels: own layer (torch_flame.py)
            if o is body:
                for ly_, m_ in COVER.items():
                    sel = m_[sv]
                    if sel.any():
                        out[ly_ + "__cover"] = np.unique(np.floor(Pp[sel]).astype(np.int32), axis=0).astype(np.int16)
        for ly, parts in acc.items():
            Pp = np.concatenate([p for p, _ in parts]); col = np.concatenate([c for _, c in parts])
            ijk = np.floor(Pp).astype(np.int32)
            u, inv, cnt = np.unique(ijk, axis=0, return_inverse=True, return_counts=True)
            inv = inv.reshape(-1)
            rgb = np.stack([np.bincount(inv, col[:, k], minlength=len(u)) for k in range(3)], 1) / cnt[:, None]
            out[ly + "__idx"] = u.astype(np.int16)
            out[ly + "__rgb"] = np.clip(np.round(rgb * 255), 0, 255).astype(np.uint8)
        np.savez_compressed(os.path.join(OUT, f"{game}_{i:02d}.npz"), **out)
        n_done += 1
        print("SPRITE pose", game, i, "frame", round(fr, 2), {k[:-5]: len(v) for k, v in out.items() if k.endswith("__idx")}, flush=True)
print("SPRITE DONE", n_done, "poses", round(time.time() - T0, 1), "s", flush=True)
