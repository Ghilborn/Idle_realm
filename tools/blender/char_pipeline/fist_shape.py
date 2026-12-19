"""Fist shape keys for a body without finger bones (the Meshy male): fist_L / fist_R on body_<tag>.

blender -b --factory-startup --python tools/blender/char_pipeline/fist_shape.py -- male [--save] [--shots=<png prefix>]

Writes <working>/fist_<sex>.npz (per side the moved vertices and their fist positions in the body's own space);
cpkit.add_fist_keys(body, sex) turns it into the shape keys fist_L / fist_R on any copy of the body (hold_items,
anim tests), so the working body_ref.blend is only changed with --save.

Owner 2026-12-12: the male closes his hand with a shape key, used only when he holds something; his skeleton is
not changed. How: per hand, the fingers and thumb are found in the mesh (connected parts past the finger webs), a
TEMPORARY chain of bones is laid along each one, the hand part of the mesh is weighted to them by Blender's bone
heat, the chains are curled round a handle (MCP / PIP / DIP like a power grip), and the moved vertices are written
into a shape key. The temporary armature and mesh are deleted; only the shape keys stay.
Also writes <working>/fist_<sex>.json: per side the handle centre and axis in the rest pose (for hold_items.py).
Reads/writes <sex>/working/body_ref.blend (with --save; a copy is kept as body_ref_before_fist.blend).
"""
import bpy, bmesh, sys, os, json, math, shutil
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
import numpy as np
from mathutils import Vector, Matrix

a = C.args(); sex = a[0]; tag = sex[0]; P = C.paths(sex)
opt = {k: v for k, v in (x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)}
SRC = P["working"] + "/body_ref.blend"
bpy.ops.wm.open_mainfile(filepath=SRC)
rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
rig.data.pose_position = "REST"; bpy.context.view_layer.update()
B = lambda n: np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + n].head_local)
T = lambda n: np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + n].tail_local)
nz = lambda v: np.asarray(v, float) / np.linalg.norm(v)
co = np.array([body.matrix_world @ v.co for v in body.data.vertices])
bm = bmesh.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
# the imported mesh is split along its texture seams: weld by position (the same point = one vertex) for the
# topology (finger parts) and for bone heat, then map back
keyp = {}
REP = np.empty(len(co), int)
for i, c in enumerate(np.round(co / 1e-5).astype(np.int64)):
    REP[i] = keyp.setdefault(tuple(c), i)
nbr = [set() for _ in range(len(co))]
for e in bm.edges:
    a_, b_ = REP[e.verts[0].index], REP[e.verts[1].index]
    if a_ != b_: nbr[a_].add(b_); nbr[b_].add(a_)

CURL = {"mcp": 58, "pip": 84, "dip": 48}           # degrees, a power grip round a ~3 cm handle (a channel left)
# thumb segment directions as (along the hand, toward the palm side, across toward the fingers)
THUMB = {"t0": (0.75, 0.45, 0.35), "t1": (0.35, 0.55, 0.75), "t2": (-0.1, 0.35, 0.9)}


def components(idx):
    s = set(idx); seen = set(); out = []
    for i in idx:
        if i in seen: continue
        st = [i]; seen.add(i); comp = []
        while st:
            j = st.pop(); comp.append(j)
            for k in nbr[j]:
                if k in s and k not in seen: seen.add(k); st.append(k)
        out.append(comp)
    return sorted(out, key=len, reverse=True)


if body.data.shape_keys is None:
    body.shape_key_add(name="Basis", from_mix=False)
report = {}
npz = {"n_verts": np.array([len(co)], np.int32)}
for side in ("Left", "Right"):
    w = B(side + "Hand"); d = nz(T(side + "Hand") - w)
    palm = np.array([0, 0, -1.0])                                  # T-pose: palms down (checked: render)
    lat = nz(np.cross(palm, d))                                     # across the hand
    s_all = (co - w) @ d
    near = np.linalg.norm((co - w) - np.outer(s_all, d), axis=1) < 0.12
    hand_all = np.nonzero((s_all > -0.03) & near)[0]
    hand = np.unique(REP[hand_all])                                  # welded representatives
    s = s_all[hand]
    # the fingers are fanned out in the T-pose and joined by webbing far out (low-poly hand), so they are found by
    # angle round the palm in the hand plane: the thumb is the part apart from the fan, the four fingers are four
    # even groups of the fan (1-D k-means on the angle)
    P0 = w + d * 0.04
    v_ = co[hand] - P0; x_ = v_ @ d; y_ = v_ @ lat; z_ = v_[:, 2]
    r_ = np.hypot(x_, y_); th_ = np.degrees(np.arctan2(y_, x_))
    sel = (np.abs(z_) < 0.05) & (r_ > 0.09) & (r_ < 0.3)
    t = np.sort(th_[sel]); cuts = np.nonzero(np.diff(t) > 3.0)[0]
    groups = sorted(np.split(t, cuts + 1), key=len, reverse=True)
    fan, thg = groups[0], groups[1]
    cen = np.percentile(fan, [12.5, 37.5, 62.5, 87.5])
    for _ in range(30):
        lab = np.argmin(np.abs(fan[:, None] - cen[None, :]), 1)
        cen = np.array([fan[lab == k].mean() if (lab == k).any() else cen[k] for k in range(4)])
    cut = 0.0
    info = []
    for c_ in list(cen) + [float(np.mean(thg))]:
        isth = c_ == float(np.mean(thg))
        lo, hi = (thg.min() - 2, thg.max() + 2) if isth else (c_ - 4, c_ + 4)
        m = sel & (th_ >= lo) & (th_ <= hi) | ((r_ > 0.05) & (np.abs(z_) < 0.05) & (th_ >= lo) & (th_ <= hi))
        Pc = co[hand][m]; rr = r_[m]
        tip = Pc[np.argmax(rr)]; base = Pc[rr < np.percentile(rr, 12)].mean(0)
        info.append({"idx": list(hand[m]), "base": base, "tip": tip, "y": 0, "th": c_, "thumb": isth})
    th = [f for f in info if f["thumb"]][0]
    fingers = sorted([f for f in info if not f["thumb"]], key=lambda f: f["th"])
    print("FIST fan", side, [round(float(f["th"]), 1) for f in fingers], "thumb", round(float(th["th"]), 1), flush=True)
    # temporary armature: a palm bone and a 3-bone chain per finger / thumb
    arm_d = bpy.data.armatures.new("tmp_fist"); ao = bpy.data.objects.new("tmp_fist", arm_d)
    bpy.context.scene.collection.objects.link(ao); bpy.context.view_layer.objects.active = ao
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_d.edit_bones
    pb_ = eb.new("palm"); pb_.head = Vector(w - d * 0.03); pb_.tail = Vector(w + d * 0.05)
    chains = {}
    for k, f in enumerate(fingers + [th]):
        isth = f is th
        ax = nz(f["tip"] - f["base"])
        root = f["base"] - ax * (0.02 if isth else 0.0)              # base: the part's start nearest the palm
        L = np.linalg.norm(f["tip"] - root)
        fr = (0.0, 0.40, 0.72, 1.0) if not isth else (0.0, 0.38, 0.70, 1.0)
        names = []
        prev = pb_
        for j in range(3):
            b = eb.new(f"f{k}_{j}"); b.head = Vector(root + ax * L * fr[j]); b.tail = Vector(root + ax * L * fr[j + 1])
            b.parent = prev; b.use_connect = j > 0; prev = b; names.append(b.name)
        chains[k] = (names, ax, isth)
    bpy.ops.object.mode_set(mode="OBJECT")
    # the hand part of the mesh as its own object, weighted by bone heat
    hb = bmesh.new(); vmap = {}
    for i in hand:
        vmap[int(i)] = hb.verts.new(co[i])
    for f_ in bm.faces:
        vs = [int(REP[v.index]) for v in f_.verts]
        if len(set(vs)) == len(vs) and all(v in vmap for v in vs):
            try: hb.faces.new([vmap[v] for v in vs])
            except ValueError: pass
    hm = bpy.data.meshes.new("tmp_hand"); hb.to_mesh(hm); hb.free()
    ho = bpy.data.objects.new("tmp_hand", hm); bpy.context.scene.collection.objects.link(ho)
    order = list(vmap.keys())                                       # hand vertex k <- body vertex order[k]
    bpy.ops.object.select_all(action="DESELECT"); ho.select_set(True); ao.select_set(True)
    bpy.context.view_layer.objects.active = ao
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    nw = sum(1 for v in hm.vertices if v.groups)
    # curl: each finger joint about the finger's own across axis, toward the palm
    for k, (names, ax, isth) in chains.items():
        if not isth:
            axis = nz(np.cross(ax, palm))                            # rotation that turns ax toward the palm
            for j, n in enumerate(names):
                ang = math.radians((CURL["mcp"], CURL["pip"], CURL["dip"])[j])
                p = ao.pose.bones[n]; p.rotation_mode = "QUATERNION"
                bone_m = ao.data.bones[n].matrix_local.to_3x3()
                p.rotation_quaternion = (bone_m.inverted() @ Matrix.Rotation(ang, 3, Vector(axis)) @ bone_m).to_quaternion()
        else:
            # thumb: each segment is aimed at a direction (the thumb lies across the curled index and middle
            # fingers on the palm side): metacarpal along the palm and toward it, the two phalanges across
            fb = np.mean([f["base"] for f in fingers], 0)
            acr = fb - th["base"]; acr = nz(acr - acr.dot(d) * d - acr.dot(palm) * palm)
            tg = [nz(THUMB["t0"][0] * d + THUMB["t0"][1] * palm + THUMB["t0"][2] * acr),
                  nz(THUMB["t1"][0] * d + THUMB["t1"][1] * palm + THUMB["t1"][2] * acr),
                  nz(THUMB["t2"][0] * d + THUMB["t2"][1] * palm + THUMB["t2"][2] * acr)]
            R_acc = Matrix.Identity(3)
            for j, n in enumerate(names):
                bone = ao.data.bones[n]
                rest = Vector(nz(np.array(bone.tail_local - bone.head_local)))
                Rw = rest.rotation_difference(Vector(tg[j])).to_matrix()
                local = R_acc.inverted() @ Rw
                p = ao.pose.bones[n]; p.rotation_mode = "QUATERNION"
                bone_m = bone.matrix_local.to_3x3()
                p.rotation_quaternion = (bone_m.inverted() @ local @ bone_m).to_quaternion()
                R_acc = Rw
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    ev = ho.evaluated_get(dg); em = ev.to_mesh()
    new = np.array([ho.matrix_world @ v.co for v in em.vertices]); ev.to_mesh_clear()
    key = body.shape_key_add(name=f"fist_{side[0]}", from_mix=False)
    mwi = body.matrix_world.inverted()
    pos = {bi: k_ for k_, bi in enumerate(order)}
    for bi in hand_all:                                              # every split copy follows its welded vertex
        key.data[int(bi)].co = mwi @ Vector(new[pos[int(REP[bi])]])
    keep = [int(bi) for bi in hand_all]
    npz[f"{side[0]}_idx"] = np.array(keep, np.int32)
    npz[f"{side[0]}_co"] = np.array([tuple(key.data[bi].co) for bi in keep], np.float32)
    moved = np.linalg.norm(new - co[order], axis=1)
    # the handle: across the closed fingers, its centre between the palm and the curled middle phalanges
    mids = []
    for k, (names, ax, isth) in chains.items():
        if isth: continue
        f = fingers[k]; ids = [order.index(i) for i in f["idx"][:: max(1, len(f["idx"]) // 40)]]
        mids.append(new[ids].mean(0))
    mids = np.array(mids)
    knuck = np.mean([f["base"] for f in fingers], 0)
    centre = 0.5 * (mids.mean(0) + (knuck + palm * 0.012))
    report[side] = {"hand_verts": len(order), "weighted": nw,
                    "moved_max": round(float(moved.max()), 3), "handle_centre": [round(float(v), 4) for v in centre],
                    "handle_axis": [round(float(v), 4) for v in lat]}
    print("FIST", side, json.dumps(report[side]), flush=True)
    for o in (ho, ao):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.meshes.remove(hm); bpy.data.armatures.remove(arm_d)
bm.free()
C.save_json(P["working"] + f"/fist_{sex}.json", report)
np.savez(P["working"] + f"/fist_{sex}.npz", **npz)
if "shots" in opt:
    for kb in body.data.shape_keys.key_blocks:
        kb.value = 1.0 if kb.name.startswith("fist_") else kb.value
    C.setup_preview(res=(500, 500), color="TEXTURE")
    for side in ("Right", "Left"):
        h = Vector(B(side + "Hand")) + Vector(((-1 if side == "Right" else 1) * 0.09, 0, 0))
        for v, dv in (("top", (0, 0, 1)), ("front", (0, -1, 0.0001)), ("under", (0, 0.0001, -1)), ("side", ((-1 if side == "Right" else 1), 0, 0.0001))):
            C.shoot(f"{opt['shots']}_{side}_{v}.png", h, dv, 0.3)
    for kb in body.data.shape_keys.key_blocks:
        if kb.name.startswith("fist_"): kb.value = 0.0
if "--save" in a:
    shutil.copy2(SRC, P["working"] + "/body_ref_before_fist.blend")
    rig.data.pose_position = "POSE"
    bpy.ops.wm.save_mainfile(filepath=SRC)
    print("FIST SAVED", SRC)
print("FIST OK")
