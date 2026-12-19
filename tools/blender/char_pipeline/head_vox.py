"""Head sprite (phase 1, docs/plans/handoff_head.md), step 1: voxelise every HEAD layer of one sex, rigid at the Head
joint, at each pitch of head_rules.json `pitches`.

blender -b --factory-startup --python tools/blender/char_pipeline/head_vox.py -- <sex> [--only=bald,hair_short,...]

In the rest pose (head upright, facing -Y), around the Head joint: the bald head (the body above a plane `cut_below_joint`
m under the joint), every kept head piece (docs/plans/piece_manifest.json, whole piece), every hair style bare and under
each head piece that shows hair (`hair_<style>_on_<outfit>`, shape keys as sprite_vox.py). Each is sampled once and
turned about the joint's side axis for each pitch (+ = face up), then floored into 1/168 u voxels (axis aligned, like the
body's). Also the rest torso (body below the cut, no arms) unturned, the hair and head pieces' holdout in head_render.py.
Writes working/sprites/head3/<layer>.npz: `p<k>__idx` (int16, voxel units, origin at the joint) and `p<k>__rgb`; `_torso.npz`;
`_meta.json` (vpm, joint, pitches, layers).
"""
import bpy, sys, os, json, glob, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
from voxkit import samples

a = C.args(); sex = a[0]; tag = sex[0]
opt = {k: v for k, v in (x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)}
ONLY = [x for x in opt.get("only", "").split(",") if x]
P = C.paths(sex); W = P["working"]
HERE = os.path.dirname(os.path.abspath(__file__))
RULES = json.load(open(os.path.join(HERE, "head_rules.json")))
MAN = json.load(open(os.path.join(HERE, "..", "..", "..", "docs", "plans", "piece_manifest.json")))["sexes"][sex]
PITCHES = RULES["pitches"]; CUT = RULES["cut_below_joint"]
OUT = W + "/sprites/head3"; os.makedirs(OUT, exist_ok=True)
VOX_PER_U, HEIGHT_U = 168.0, 1.65
T0 = time.time()


def want(name):
    return not ONLY or name in ONLY


def open_outfit(o):
    bpy.ops.wm.open_mainfile(filepath=f"{W}/outfit_{o}_rigged.blend")
    rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
    for m in body.modifiers:
        if m.type == "MASK": m.show_render = m.show_viewport = False
    C.rest(rig)
    return rig, body


def joint(rig):
    return np.array(rig.matrix_world @ rig.pose.bones[C.PREFIX + "Head"].head)


def turned(Pp, col, k):
    """Pp (voxel units round the joint) turned by PITCHES[k] (+ up) about X, floored, colours averaged"""
    a_ = math.radians(PITCHES[k])
    # face -Y up by a: rotate about +X by -a (y' = y cos + z sin ... for -a)
    c, s = math.cos(-a_), math.sin(-a_)
    Rx = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    Q = Pp @ Rx.T
    ijk = np.floor(Q).astype(np.int32)
    u, inv, cnt = np.unique(ijk, axis=0, return_inverse=True, return_counts=True); inv = inv.reshape(-1)
    rgb = np.stack([np.bincount(inv, col[:, j], minlength=len(u)) for j in range(3)], 1) / cnt[:, None]
    return u.astype(np.int16), np.clip(np.round(rgb * 255), 0, 255).astype(np.uint8)


def save(name, Pp, col):
    out = {}
    for k in range(len(PITCHES)):
        out[f"p{k}__idx"], out[f"p{k}__rgb"] = turned(Pp, col, k)
    np.savez_compressed(f"{OUT}/{name}.npz", **out)
    print("HVOX", name, len(Pp), "samples", len(out["p2__idx"] if len(PITCHES) > 2 else out["p0__idx"]), "voxels", round(time.time() - T0), "s", flush=True)


# ---- the body: vpm, joint, bald head, torso
rig, body = open_outfit("common")
vv = np.empty(len(body.data.vertices) * 3); body.data.vertices.foreach_get("co", vv)
vv = (np.c_[vv.reshape(-1, 3), np.ones(len(body.data.vertices))] @ np.array(body.matrix_world).T)[:, :3]
vpm = VOX_PER_U * HEIGHT_U / float(vv[:, 2].max() - vv[:, 2].min())
HJ = joint(rig)
gi = {g.index: g.name for g in body.vertex_groups}
ARM_W = np.zeros(len(body.data.vertices))
for v in body.data.vertices:
    for g in v.groups:
        b = gi[g.group].split(":")[-1]
        if b.startswith(("LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand")):
            ARM_W[v.index] += g.weight
dg = bpy.context.evaluated_depsgraph_get()
Pp, col, sv = samples(body, dg, vpm, HJ)
cutv = -CUT * vpm
headm = (Pp[:, 2] > cutv) & (np.abs(Pp[:, 0]) < 0.16 * vpm) & (np.abs(Pp[:, 1]) < 0.2 * vpm)
if want("bald"):
    save("bald", Pp[headm], col[headm])
torso = (~headm) & (ARM_W[sv] <= 0.5) & (Pp[:, 2] > -0.55 * vpm) & (Pp[:, 2] <= cutv + 1)
tq = np.unique(np.floor(Pp[torso]).astype(np.int32), axis=0).astype(np.int16)
np.savez_compressed(f"{OUT}/_torso.npz", idx=tq)
meta = {"vpm": vpm, "joint_m": HJ.tolist(), "pitches": PITCHES, "cut": CUT, "layers": {}, "worn": {}}
mp = f"{OUT}/_meta.json"
if os.path.exists(mp):
    old = json.load(open(mp)); meta["layers"].update(old.get("layers", {})); meta["worn"].update(old.get("worn", {}))
meta["layers"]["bald"] = {"zone": 248}

# ---- head pieces
for p in MAN["slots"].get("head", []):
    o, game = p["src_outfit"], p["game"]
    rig, body = open_outfit(o)
    pcs = [x for x in bpy.data.objects if x.type == "MESH" and x.parent == rig and x.name.startswith(f"{tag}_head_")]
    meta["worn"][o] = sorted({x.name.split(".")[0] for x in pcs})
    j = joint(rig)
    if np.abs(j - HJ).max() > 1e-4: print("HVOX WARNING joint differs in", o, j - HJ, flush=True)
    if not want(game) or not pcs: continue
    dg = bpy.context.evaluated_depsgraph_get()
    parts = [samples(x, dg, vpm, HJ) for x in pcs]
    save(game, np.concatenate([q[0] for q in parts]), np.concatenate([q[1] for q in parts]))
    meta["layers"][game] = {"zone": 254, "src": o}

# ---- hair: each style bare and under each head piece that shows it (sprite_vox.py's headgear rules)
hair_on = MAN["hair"]["worn_under_head_outfits"]
for st in MAN["hair"]["styles"]:
    names = [f"hair_{st}"] + [f"hair_{st}_on_{o}" for o in hair_on]
    if not any(want(n) for n in names): continue
    rig, body = open_outfit("common")
    with bpy.data.libraries.load(f"{W}/hair_{st}_rigged.blend") as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("hair_")]
    hair = []
    for ob in dst.objects:
        bpy.context.scene.collection.objects.link(ob); ob.parent = rig
        for m in ob.modifiers:
            if m.type == "ARMATURE": m.object = rig
        hair.append(ob)
    for o in [None] + hair_on:
        name = f"hair_{st}" + (f"_on_{o}" if o else "")
        if not want(name): continue
        worn = meta["worn"].get(o, []) if o else []
        parts = []
        for ob in hair:
            sk = ob.data.shape_keys; hg = json.loads(ob.get("headgear", "{}"))
            if sk:
                for kb in sk.key_blocks[1:]: kb.value = 0.0
            hidden = False
            for wn in worn:
                if wn in hg.get("hides_hair", []): hidden = True
                for kn in ("hat", "helm"):
                    if wn in hg.get(kn, []) and sk and kn in sk.key_blocks: sk.key_blocks[kn].value = 1.0
                if wn in hg.get("on", []) and sk and "on_" + wn in sk.key_blocks:
                    for kb in sk.key_blocks[1:]: kb.value = 0.0
                    sk.key_blocks["on_" + wn].value = 1.0
            if hidden: continue
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            parts.append(samples(ob, dg, vpm, HJ))
        if not parts:
            print("HVOX", name, "hidden by", worn, flush=True); continue
        save(name, np.concatenate([q[0] for q in parts]), np.concatenate([q[1] for q in parts]))
        meta["layers"][name] = {"zone": 247, "style": st, "on": o or ""}
meta["vpm"] = vpm
json.dump(meta, open(mp, "w"), indent=1)
print("HVOX DONE", len(meta["layers"]), "layers", round(time.time() - T0), "s", flush=True)
