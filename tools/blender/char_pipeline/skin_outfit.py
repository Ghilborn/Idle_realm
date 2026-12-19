"""Skin fitted outfit pieces to the master skeleton.

blender -b --python tools/blender/char_pipeline/skin_outfit.py -- <sex> <outfit>

Reads  working/outfit_<outfit>_fit.blend, skin_rules.json (this folder)
Writes working/outfit_<outfit>_rigged.blend (pieces skinned to rig_<f|m>, tucked shape key kept),
       working/outfit_<outfit>_skin.json (influence stats per piece)

Weights per garment vertex = the body's weights at the nearest body surface point (barycentric over the
face), then: bones outside the piece's allowed set are dropped, a vertex never takes the other side's bones
(Left* at x < 0 or Right* at x > 0 in the T-pose), weights are smoothed over the cloth (so a fold or a pouch
moves as one), kept to the 4 strongest and normalised.  `rigid` pieces take one bone only (belt, headband).
The body's own weights and skeleton are never changed.
"""
import bpy, bmesh, sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import fit_outfit_lib as F

a = C.args()
sex, outfit = a[0], a[1]
tag = sex[0]
P = C.paths(sex)
rules = json.load(open(C.rules_file("skin_rules.json")))[f"{tag}_{outfit}"]
bpy.ops.wm.open_mainfile(filepath=P["working"] + f"/outfit_{outfit}_fit.blend")
rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
C.rest(rig)
bones = [b.name for b in rig.data.bones]
B = len(bones)
short = [b.replace(C.PREFIX, "") for b in bones]

# ---- body weights as a dense array, body faces as a BVH (rest pose, no modifiers)
bme = body.data
W = np.zeros((len(bme.vertices), B))
gidx = {g.index: bones.index(g.name) for g in body.vertex_groups if g.name in bones}
for v in bme.vertices:
    for g in v.groups:
        if g.group in gidx:
            W[v.index, gidx[g.group]] = g.weight
bm = bmesh.new(); bm.from_mesh(bme); bm.transform(body.matrix_world); bm.faces.ensure_lookup_table()
bvh = BVHTree.FromBMesh(bm)
faces = [[v.index for v in f.verts] for f in bm.faces]
fco = [[v.co.copy() for v in f.verts] for f in bm.faces]


def bary_weights(p, fi):
    """weights at point p on face fi: barycentric on the face's first triangle fan."""
    vs, cs = faces[fi], fco[fi]
    best = None
    for k in range(1, len(vs) - 1):
        a_, b_, c_ = cs[0], cs[k], cs[k + 1]
        v0, v1, v2 = b_ - a_, c_ - a_, p - a_
        d00, d01, d11 = v0.dot(v0), v0.dot(v1), v1.dot(v1)
        d20, d21 = v2.dot(v0), v2.dot(v1)
        den = d00 * d11 - d01 * d01 or 1e-12
        v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; u = 1 - v - w
        bc = np.clip([u, v, w], 0, None); s = bc.sum() or 1
        err = abs(min(u, v, w))
        if best is None or err < best[0]:
            best = (err, (vs[0], vs[k], vs[k + 1]), bc / s)
    _, tri, bc = best
    return W[list(tri)].T @ bc


report = {}
final = {}
for name, cfg in rules["pieces"].items():
    o = bpy.data.objects.get(name)
    if o is None:          # a slot this outfit has no piece for (male mage: no boots, no belt)
        continue
    me = o.data
    co = F.basis_co(o)
    n = len(co)
    if "rigid" in cfg:
        Wo = np.zeros((n, B)); Wo[:, bones.index(C.PREFIX + cfg["rigid"])] = 1.0
    elif "skirt" in cfg:
        # a skirt / robe: hips at the top, both thighs lower down by side (x), never more than leg_max,
        # so it swings with the stride without tearing between the legs
        sk = cfg["skirt"]
        hz = rig.data.bones[C.PREFIX + "LeftUpLeg"].head_local.z
        kz = rig.data.bones[C.PREFIX + "LeftLeg"].head_local.z
        hw = sk.get("half_width", 0.16)
        a = np.clip((hz - co[:, 2]) / (hz - kz), 0, 1) ** sk.get("power", 1.0) * sk.get("leg_max", 0.6)
        if "centre_width" in sk:
            # the front and back middle of a robe hangs between the legs: it follows the hips more than either
            # thigh, so a stride does not fan it into an accordion (pass-3 review, 2026-12-13)
            cx = rig.data.bones[C.PREFIX + "Hips"].head_local.x
            t_ = np.clip(np.abs(co[:, 0] - cx) / sk["centre_width"], 0, 1); t_ = t_ * t_ * (3 - 2 * t_)
            a = a * (sk.get("centre_keep", 0.35) + (1 - sk.get("centre_keep", 0.35)) * t_)
        side = np.clip(0.5 + co[:, 0] / (2 * hw), 0, 1)
        side = side * side * (3 - 2 * side)
        Wo = np.zeros((n, B))
        Wo[:, bones.index(C.PREFIX + "Hips")] = 1 - a
        Wo[:, bones.index(C.PREFIX + "LeftUpLeg")] = a * side
        Wo[:, bones.index(C.PREFIX + "RightUpLeg")] = a * (1 - side)
        if sk.get("torso_z") is not None:
            # round 6 (owner: the farmer apron keeps its bib and shoulder straps): above torso_z the cloth follows the torso
            # (nearest body weights, only the bones in torso_allow), blended in over `torso_blend` m; below it the skirt rule stands
            Wt = np.zeros((n, B))
            for i, c in enumerate(co):
                if c[2] < sk["torso_z"] - 0.01: continue
                hit = bvh.find_nearest(Vector(c)); Wt[i] = bary_weights(hit[0], hit[2])
            tm = np.array([s_.removeprefix("Left").removeprefix("Right") in sk["torso_allow"] for s_ in short])
            for j in np.nonzero(~tm)[0]:
                Wt[:, bones.index(C.PREFIX + "Spine2") if "Spine2" in short else 0] += Wt[:, j] * (1 if short[j].removeprefix("Left").removeprefix("Right") in ("Arm", "ForeArm", "Hand", "Neck", "Head") else 0)
            Wt[:, ~tm] = 0
            tot = Wt.sum(1, keepdims=True); tot[tot == 0] = 1; Wt = Wt / tot
            tb = np.clip((co[:, 2] - sk["torso_z"]) / sk.get("torso_blend", 0.08), 0, 1); tb = (tb * tb * (3 - 2 * tb))[:, None]
            has = (Wt.sum(1) > 0)[:, None]
            Wo = np.where(has, Wo * (1 - tb) + Wt * tb, Wo)
        lg = o.vertex_groups.get("lining")
        if lg is not None:      # r13: a lining under the robe moves with the body itself
            li = [v.index for v in me.vertices if any(g.group == lg.index and g.weight > 0.5 for g in v.groups)]
            for i in li:
                hit = bvh.find_nearest(Vector(co[i]))
                Wo[i] = bary_weights(hit[0], hit[2])
            print("LINING", name, len(li))
    else:
        Wo = np.zeros((n, B))
        for i, c in enumerate(co):
            hit = bvh.find_nearest(Vector(c))
            Wo[i] = bary_weights(hit[0], hit[2])
        allow = cfg.get("allow")
        if allow:
            mask = np.array([s.removeprefix("Left").removeprefix("Right") in allow for s in short])
            # a bone not allowed hands its weight to its nearest allowed parent (toe -> foot, finger -> hand),
            # never to nothing (a vertex left empty took the Hips fallback: a toe tip stretched to the hips)
            for j in np.nonzero(~mask)[0]:
                bb = rig.data.bones.get(bones[j])
                while bb is not None and bb.parent is not None and not mask[bones.index(bb.parent.name)]:
                    bb = bb.parent
                if bb is not None and bb.parent is not None:
                    Wo[:, bones.index(bb.parent.name)] += Wo[:, j]
            Wo[:, ~mask] = 0
        left = np.array([s.startswith("Left") for s in short]); right = np.array([s.startswith("Right") for s in short])
        if name.endswith(".L"):      # a boot or glove belongs to one side, whatever its cloth touches
            Wo[:, right] = 0
        elif name.endswith(".R"):
            Wo[:, left] = 0
        else:
            Wo[np.ix_(co[:, 0] < -0.01, left)] = 0
            Wo[np.ix_(co[:, 0] > 0.01, right)] = 0
        # smooth over the cloth (edges + links from small loose parts to the cloth under them)
        e, _ = F.adjacency(o, co, cfg.get("link", 0.012))
        deg = np.bincount(e.reshape(-1), minlength=n).astype(float); deg[deg == 0] = 1
        for _ in range(cfg.get("smooth", 12)):
            acc = np.zeros_like(Wo)
            np.add.at(acc, e[:, 0], Wo[e[:, 1]]); np.add.at(acc, e[:, 1], Wo[e[:, 0]])
            Wo = 0.5 * Wo + 0.5 * acc / deg[:, None]
        bl_ = cfg.get("below")
        if bl_:      # r13 (female desert): cloth hanging below the neck joint follows the chest, not the head
            nz = (rig.matrix_world @ rig.data.bones[C.PREFIX + "Neck"].head_local).z + bl_.get("z", 0.0)
            t_ = np.clip((nz - co[:, 2]) / bl_.get("blend", 0.04), 0, 1); t_ = t_ * t_ * (3 - 2 * t_)
            tgt = np.zeros(B); tgt[bones.index(C.PREFIX + bl_.get("bone", "Spine2"))] = 1.0
            Wo = Wo * (1 - t_[:, None]) + tgt[None, :] * t_[:, None]
        # small loose parts (lace ends, buckles, rings) move as one block: no stretched threads
        sr = cfg.get("small_rigid")
        if sr:
            lab = F.loose_labels(n, F.edges(o))
            cnt = np.bincount(lab); sums = np.zeros((len(cnt), Wo.shape[1])); np.add.at(sums, lab, Wo)
            # small in SIZE too (2026-12-12 review: skirts are built of many loose panels and ruffle layers under 3000
            # vertices each; made rigid they stood out as a 2x-hip drum in Run/Slash and rode over the legs)
            ext = np.zeros(len(cnt))
            for li in np.unique(lab):
                pts_ = co[lab == li]; ext[li] = float(np.max(np.ptp(pts_, axis=0)))
            small = (cnt[lab] < sr) & (ext[lab] < cfg.get("small_size", 0.08))
            Wo[small] = sums[lab[small]] / cnt[lab[small], None]
        fl = cfg.get("flaps")
        if fl:
            # cloth hanging between the legs (loincloth, crotch panels): each loose part takes ONE set of weights
            # (hips + both thighs), so it swings as a flap instead of tearing into a sheet between the legs
            lab = F.loose_labels(n, F.edges(o))
            cnt = np.bincount(lab)
            cx = np.zeros(len(cnt)); np.add.at(cx, lab, co[:, 0]); cx /= cnt
            hz = rig.data.bones[C.PREFIX + "Hips"].head_local.z + fl.get("below_hips", -0.05)
            zmax = np.full(len(cnt), -9.0); np.maximum.at(zmax, lab, co[:, 2])
            xs = np.zeros(len(cnt)); xs2 = np.zeros(len(cnt))
            np.minimum.at(xs, lab, co[:, 0]); np.maximum.at(xs2, lab, co[:, 0])
            hit = (np.abs(cx) < fl.get("max_abs_x", 0.04)) & (zmax < hz) & (xs < -0.005) & (xs2 > 0.005)
            wf = np.zeros(Wo.shape[1])
            for bn, wv in fl.get("weights", {"Hips": 0.5, "LeftUpLeg": 0.25, "RightUpLeg": 0.25}).items():
                wf[bones.index(C.PREFIX + bn)] = wv
            m = hit[lab]
            Wo[m] = wf
            report.setdefault("_flaps", {})[name] = int(m.sum())
        lo = cfg.get("loose")
        if lo:
            # cloth hanging well off the legs (coat tails, a cape, a sash over trousers: pass-3 review 2026-12-13,
            # male fancy cape stretch max 267): blend toward skirt weights (hips + both thighs by side, robe centre
            # led by the hips) by distance from the skin, so it swings instead of tearing between the thighs.
            # Cloth on the legs (the trousers) keeps its nearest-skin weights.
            dist = np.array([bvh.find_nearest(Vector(c))[3] for c in co])
            t_ = np.clip((dist - lo.get("from", 0.03)) / lo.get("blend", 0.04), 0, 1); wl = t_ * t_ * (3 - 2 * t_)
            hz_ = rig.data.bones[C.PREFIX + "LeftUpLeg"].head_local.z; kz_ = rig.data.bones[C.PREFIX + "LeftLeg"].head_local.z
            wl = wl * (co[:, 2] < hz_ + lo.get("above_hips", 0.05))        # only from the hips down
            a_ = np.clip((hz_ - co[:, 2]) / (hz_ - kz_), 0, 1) ** lo.get("power", 1.0) * lo.get("leg_max", 0.55)
            cx_ = rig.data.bones[C.PREFIX + "Hips"].head_local.x
            tc = np.clip(np.abs(co[:, 0] - cx_) / lo.get("centre_width", 0.07), 0, 1); tc = tc * tc * (3 - 2 * tc)
            a_ = a_ * (lo.get("centre_keep", 0.35) + (1 - lo.get("centre_keep", 0.35)) * tc)
            sd_ = np.clip(0.5 + (co[:, 0] - cx_) / (2 * lo.get("half_width", 0.14)), 0, 1); sd_ = sd_ * sd_ * (3 - 2 * sd_)
            Ws = np.zeros_like(Wo)
            Ws[:, bones.index(C.PREFIX + "Hips")] = 1 - a_
            Ws[:, bones.index(C.PREFIX + "LeftUpLeg")] = a_ * sd_
            Ws[:, bones.index(C.PREFIX + "RightUpLeg")] = a_ * (1 - sd_)
            sw = Wo.sum(1, keepdims=True); sw[sw < 1e-9] = 1
            Wo = (1 - wl[:, None]) * (Wo / sw) + wl[:, None] * Ws
            report.setdefault("_loose", {})[name] = int((wl > 0.5).sum())
        # keep 4 strongest, normalise; vertices left with nothing take the fallback bone
        order = np.argsort(-Wo, axis=1)
        keep = np.zeros_like(Wo, bool); np.put_along_axis(keep, order[:, :4], True, axis=1)
        Wo = np.where(keep & (Wo > 0.01), Wo, 0)
        s = Wo.sum(1)
        empty = s < 1e-6
        if empty.any():
            Wo[empty, bones.index(C.PREFIX + cfg.get("fallback", "Hips"))] = 1.0; s = Wo.sum(1)
        Wo /= s[:, None]
    # layered cloth: where this piece lies over an inner piece, take the inner piece's weights (fading out
    # with distance) so the two move as one and the inner one cannot come through
    m = cfg.get("match")
    if m and "rigid" not in cfg:
        dist = m.get("dist", 0.04)
        for inner in m["pieces"]:
            if inner not in final:
                continue
            ibvh, ifaces, iW = final[inner]
            for i, c in enumerate(co):
                hit = ibvh.find_nearest(Vector(c), dist)
                if hit[0] is None:
                    continue
                f = 1.0 - hit[3] / dist; f = f * f * (3 - 2 * f)
                tri = ifaces[hit[2]]
                Win = iW[list(tri)].mean(0)
                Wo[i] = (1 - f) * Wo[i] + f * Win
        order = np.argsort(-Wo, axis=1)
        keep = np.zeros_like(Wo, bool); np.put_along_axis(keep, order[:, :4], True, axis=1)
        Wo = np.where(keep & (Wo > 0.01), Wo, 0); Wo /= Wo.sum(1)[:, None]
    bm2 = bmesh.new(); bm2.from_mesh(me)
    if me.shape_keys:   # match against the piece as it is worn under others (rest/basis shape)
        for v, c in zip(bm2.verts, co):
            v.co = Vector(c)
    bm2.faces.ensure_lookup_table()
    final[name] = (BVHTree.FromBMesh(bm2), [[v.index for v in f_.verts] for f_ in bm2.faces], Wo)
    bm2.free()
    # write vertex groups
    o.vertex_groups.clear()
    for j, bn in enumerate(bones):
        idx = np.nonzero(Wo[:, j] > 0)[0]
        if len(idx) == 0:
            continue
        g = o.vertex_groups.new(name=bn)
        for i in idx:
            g.add([int(i)], float(Wo[i, j]), "REPLACE")
    o.parent = rig
    o.matrix_parent_inverse = rig.matrix_world.inverted()
    mod = o.modifiers.get("Armature") or o.modifiers.new("Armature", "ARMATURE")
    mod.object = rig
    if cfg.get("collide"):
        # whimsical round 4 (owner: legs came through skirts and apron in stride): a Geometry Nodes push-out after the armature keeps the
        # cloth OUTSIDE the posed body (it only moves vertices that end up inside, by up to `offset` m beyond the skin).
        # Weight by height: 0 at the top `ztop - fade` .. 1 lower, so the waistband stays as fitted. Sprite note: the
        # modifier is evaluated with the body's own armature, so the body must stay in the depsgraph (not excluded).
        CL = cfg["collide"]
        zt = float(co[:, 2].max()) if CL.get("ztop") is None else CL["ztop"]
        wz = np.clip((zt - co[:, 2] - CL.get("hold", 0.03)) / max(CL.get("fade", 0.08), 1e-3), 0, 1)
        wz = wz * wz * (3 - 2 * wz)
        if CL.get("tail"):       # round 5: only the joined lining cone (the last `tail` vertices) is pushed out of the body
            wz[: n - CL["tail"]] *= CL.get("outer", 0.0)
        gc = o.vertex_groups.new(name="collide")
        for i in range(n):
            if wz[i] > 0.001: gc.add([i], float(wz[i]), "REPLACE")
        import collide_gn
        collide_gn.add_collider(o, body, CL.get("offset", 0.012), "Collide_" + name, blur1=CL.get("blur1", 4), blur2=CL.get("blur2", 3), max_move2=CL.get("max_move2", 0.1))
    used = {short[j]: round(float(Wo[:, j].sum() / n), 3) for j in range(B) if Wo[:, j].sum() > 0}
    report[name] = {"verts": n, "bones": dict(sorted(used.items(), key=lambda kv: -kv[1])),
                    "max_influences": int((Wo > 0).sum(1).max())}
    print("SKIN", name, report[name]["max_influences"], list(report[name]["bones"])[:6])

bm.free()
C.save_json(P["working"] + f"/outfit_{outfit}_skin.json", report)
bpy.ops.wm.save_as_mainfile(filepath=P["working"] + f"/outfit_{outfit}_rigged.blend", compress=True)
print("SKIN OK")
