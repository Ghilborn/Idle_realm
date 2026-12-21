"""Fit a split outfit's pieces onto the master body in its rest (bind) pose.

blender -b --python tools/blender/char_pipeline/fit_outfit.py -- <sex> <outfit> [--only=piece,..] [--nopush]

Reads  working/body_ref.blend, working/outfit_<outfit>_split.blend, fit_rules.json (this folder)
Writes working/outfit_<outfit>_fit.blend (body + rig + fitted pieces, pieces not yet skinned)
       working/outfit_<outfit>_fit.json  (per piece: clearance stats before/after push-out)
       working/preview/fit_<outfit>_<view>.png

Per piece (fit_rules.json):
  base  : similarity  p -> dst + R @ (scale * (p - src))      (R = rows of a 3x3 matrix, default identity)
  aim   : optional [bone, local_axis]: after R, turn the mapped axis onto that bone's rest direction
  limbs : optional regions (sleeves, legs) with their own similarity, blended in by a ramp along one axis
  push  : keep the piece at least `clearance` outside the colliders (body + inner layers), moving the
          violating vertices out along the collider normal and spreading the move over the cloth
          (smoothed displacement, so folds and seams keep their shape; small loose parts follow the cloth).
Pieces are fitted in `order`; each fitted piece joins the colliders of the pieces after it that list it.
"""
import bpy, bmesh, sys, os, json, math, re
import numpy as np
import math
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
import fit_outfit_lib as F
import fit_extras as X
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree

a = C.args()
sex, outfit = a[0], a[1]
only = next((x.split("=", 1)[1].split(",") for x in a if x.startswith("--only=")), None)
nopush = "--nopush" in a
tag = sex[0]
P = C.paths(sex)
rules_all = json.load(open(C.rules_file("fit_rules.json")))
R = rules_all[f"{tag}_{outfit}"]

bpy.ops.wm.open_mainfile(filepath=P["working"] + "/body_ref.blend")
rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
C.rest(rig)
with bpy.data.libraries.load(P["working"] + f"/outfit_{outfit}_split.blend") as (src, dst):
    dst.objects = [n for n in src.objects]
coll = bpy.data.collections.new(f"{tag}_{outfit}"); bpy.context.scene.collection.children.link(coll)
pieces = {}
for o in dst.objects:
    if o is not None and o.type == "MESH":
        coll.objects.link(o); pieces[o.name] = o
for src_o, names_ in R.get("borrow", {}).items():     # r21 (owner 2026-12-14: "use fancy 2 boots for [female fancy]"):
    with bpy.data.libraries.load(P["working"] + f"/outfit_{src_o}_split.blend") as (src, dst2):   # pieces taken
        dst2.objects = [n for n in src.objects if n in names_]                                     # from another
    for o in dst2.objects:                                                                          # outfit's source
        if o is not None and o.type == "MESH":
            coll.objects.link(o); pieces[o.name] = o; print("BORROW", src_o, o.name)
for n_ in R.get("omit", []):      # owner 2026-12-13: pieces left out of the outfit (male beggar hand wraps)
    if n_ in pieces:
        bpy.data.objects.remove(pieces.pop(n_), do_unlink=True); print("OMIT", n_)


def getco(o):
    n = len(o.data.vertices); a = np.empty(n * 3); o.data.vertices.foreach_get("co", a); return a.reshape(n, 3)


def setco(o, a):
    o.data.vertices.foreach_set("co", a.reshape(-1)); o.data.update()


def rot_between(u, v):
    u = Vector(u).normalized(); v = Vector(v).normalized()
    return np.array(u.rotation_difference(v).to_matrix())


def similarity(p, src, dst, scale, Rm):
    return (np.asarray(dst) + ((p - np.asarray(src)) * np.asarray(scale)) @ np.asarray(Rm).T)


def smoothstep(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def bone_dir(name):
    b = C.bone(rig, name); return (b.tail_local - b.head_local).normalized()


def footprint(pts, anchor):
    """sole footprint (points near the floor): its long axis pointing to the toe (the end farther from anchor),
    and the heel/toe extent along it (2nd/98th percentile, relative to anchor)."""
    xy = pts[:, :2] - anchor[:2]
    c = xy - xy.mean(0); _, _, vt = np.linalg.svd(c, full_matrices=False)
    a = vt[0]; s = xy @ a
    if abs(np.percentile(s, 2)) > abs(np.percentile(s, 98)): a = -a; s = -s
    return np.array([a[0], a[1], 0.0]), float(np.percentile(s, 2)), float(np.percentile(s, 98))


def place(o, cfg):
    p = getco(o)
    base = cfg["base"]
    Rm = np.array(base.get("rot", np.eye(3).tolist()), float)
    if "aim" in cfg:          # turn the mapped local axis onto a bone's rest direction
        bone_name, axis = cfg["aim"]
        Rm = rot_between(Rm @ np.array(axis, float), bone_dir(bone_name)) @ Rm
    if "aim_vec" in cfg:      # turn the mapped local axis onto an explicit direction
        axis, target = cfg["aim_vec"]
        Rm = rot_between(Rm @ np.array(axis, float), target) @ Rm
    if "ring_normal" in cfg:  # bands (headband, belt): turn the ring's own plane normal (PCA) onto a direction
        c = p - p.mean(0)
        w, v = np.linalg.eigh(c.T @ c)
        nrm = v[:, 0] * (1 if v[2, 0] >= 0 else -1)
        Rm = rot_between(Rm @ nrm, cfg["ring_normal"]) @ Rm
    dst = np.array(base["dst"], float)
    if "tilt_back" in base:   # lean the piece back by this many degrees about its hem/waist (y up = +Y)
        t = math.radians(base["tilt_back"]); h = base.get("tilt_height", 0.45)
        Rm = np.array([[1, 0, 0], [0, math.cos(t), math.sin(t)], [0, -math.sin(t), math.cos(t)]]) @ Rm
        dst = dst + np.array([0, h * math.sin(t), -h * (1 - math.cos(t))])   # pivot at the hem, not at src
    src = np.array(base["src"], float)
    if "align" in cfg:        # boots: shaft axis -> shin bone, toe -> foot direction, pivot at the ankle joint
        A = cfg["align"]
        z0, z1 = A["shaft_z"]
        cs = [p[(p[:, 2] > z) & (p[:, 2] < z + 0.02)].mean(0) for z in np.arange(z0, z1, 0.02)]
        cs = np.array([c for c in cs if np.all(np.isfinite(c))])
        m = cs.mean(0); u, sv, vt = np.linalg.svd(cs - m)
        up_s = vt[0] * (1 if vt[0][2] > 0 else -1)
        src = m + up_s * ((A["ankle_z"] - m[2]) / up_s[2])           # shaft axis at ankle height
        knee = np.array(C.bone(rig, A["shin"]).head_local); ankle = np.array(C.bone(rig, A["foot"]).head_local)
        toe = np.array(C.bone(rig, A["toe"]).head_local)
        # shin axis from the SKIN (centre of each slice of this leg), not the bone: the bone leans further in
        bco = F.getco(body); side = np.sign(ankle[0])
        legv = bco[(side * bco[:, 0] > 0.03)]
        sl = [legv[(legv[:, 2] > z) & (legv[:, 2] < z + 0.02)] for z in np.arange(*A.get("skin_z", [0.15, 0.42]), 0.02)]
        sc = np.array([(v.min(0) + v.max(0)) / 2 for v in sl if len(v)])
        mk = sc.mean(0); _, _, vk = np.linalg.svd(sc - mk)
        up_d = vk[0] * (1 if vk[0][2] > 0 else -1)
        ankle = mk + up_d * ((ankle[2] - mk[2]) / up_d[2])
        # widen the shaft toward its top (calf), in the boot's own frame, foot part untouched
        fl = A.get("flare")
        if fl:
            top = p[:, 2].max()
            t = np.clip((p[:, 2] - A["ankle_z"]) / (top - A["ankle_z"]), 0, 1)[:, None]
            axis_pt = src + up_s[None, :] * ((p[:, 2] - src[2]) / up_s[2])[:, None]
            off = p - axis_pt
            p = axis_pt + off * (1 + t * np.array([fl[0], fl[1], 0.0]))
        if "toe_src" in A:
            fwd_s = np.array(A["toe_src"], float)
        else:
            # the toe as modelled (2026-12-12: the male beggar boots splay out in their sheet; taking -Y for the toe
            # turned them ~30 deg out on the body): shaft axis -> the farthest 3 % of the foot at sole level
            low = p[p[:, 2] < A["ankle_z"] + 0.02]
            dd = low - src; dd[:, 2] = 0; rr = np.linalg.norm(dd, axis=1)
            fwd_s = dd[rr >= np.percentile(rr, 97)].mean(0); fwd_s /= np.linalg.norm(fwd_s)
            if fwd_s[1] > 0:          # a heel spur longer than the toe: never point the boot backwards
                fwd_s = np.array([0, -1.0, 0])
        if A.get("toe_pca", True) and "toe_src" not in A:
            # r10 (owner 2026-12-13: male boot toes point out): the farthest 3 % picked a wide sole's outer edge.
            # The sole footprint's long axis is the toe line, on the boot and on the body's foot alike.
            sole_ = p[:, 2].min(); lowp_ = p[p[:, 2] < sole_ + 0.25 * (A["ankle_z"] - sole_)]
            fwd_s = footprint(lowp_, src)[0]
            if fwd_s[1] > 0.5: fwd_s = np.array([0, -1.0, 0])
        print("TOE", o.name, np.round(fwd_s, 3))
        fwd_d = toe - ankle; fwd_d[2] = 0
        if "toe_src" not in A:
            # the body's foot measured the same way as the boot (shaft axis -> farthest 3 % at sole level), so any
            # bias of the measure (a wide sole) is the same on both sides and cancels
            fb = bco[(side * bco[:, 0] > 0.03) & (bco[:, 2] < ankle[2] + 0.02)]
            db = fb - ankle; db[:, 2] = 0; rb = np.linalg.norm(db, axis=1)
            fwd_d = db[rb >= np.percentile(rb, 97)].mean(0)
            if A.get("toe_pca", True):
                fwd_d = footprint(fb[fb[:, 2] < 0.03], ankle)[0]
            print("TOE-BODY", o.name, np.round(fwd_d / np.linalg.norm(fwd_d), 3), "bone", np.round((toe - ankle)[:2] / np.linalg.norm((toe - ankle)[:2]), 3))
        ti_ = A.get("toe_in", 14.0 if tag == "m" else 0.0)
        if ti_:
            # r10 (owner 2026-12-13: male boot toes point out too much): turn the boot's toe a little inward of the
            # foot's own line (the boot is roomier than the foot)
            th_ = math.radians(-side * ti_); c_, s_ = math.cos(th_), math.sin(th_)
            fwd_d = np.array([fwd_d[0] * c_ - fwd_d[1] * s_, fwd_d[0] * s_ + fwd_d[1] * c_, 0.0])
        def frame(up, fw):
            fw = fw - up * fw.dot(up); fw /= np.linalg.norm(fw)
            return np.column_stack([np.cross(fw, up), fw, up])
        shin_d = up_d.copy()     # r11: the shin axis, kept for the shaft step after FITLEN
        if z1 - z0 < A.get("sole_below", 0.15):
            # a short shaft (ankle boot, 9 cm on the male beggar) gives a poor axis (25 deg off): plant the SOLE flat
            # instead - its plane (least spread of the lowest 8 %, refined twice) onto the floor
            nrm_s = up_s.copy()
            for _ in range(3):
                hh = p @ nrm_s; lowp = p[hh < np.percentile(hh, 8)]
                _, _, vs = np.linalg.svd(lowp - lowp.mean(0)); nn = vs[2]
                nrm_s = nn if nn @ nrm_s > 0 else -nn
            print("SOLE", o.name, "normal", np.round(nrm_s, 3), "shaft", np.round(up_s, 3))
            up_s, up_d = nrm_s, np.array([0.0, 0.0, 1.0])
        Rm = frame(up_d, fwd_d) @ frame(up_s, fwd_s).T
        dst = ankle + np.array(A.get("offset", [0, 0, 0]), float)
        print("ALIGN", o.name, "up_s", np.round(up_s, 3), "src", np.round(src, 3), "up_d", np.round(up_d, 3),
              "fwd_d", np.round(fwd_d, 3), "Rm", np.round(Rm, 3).tolist())
    q = similarity(p, src, dst, base["scale"], Rm)
    if "align" in cfg and A.get("fit_len", True):
        # r10 (owner 2026-12-13: boots too big on the male alchemist, not fitted on the female alchemist/desert):
        # the boot's sole runs from just behind the body's heel to a little past its toes, sole on the floor
        fb_ = bco[(side * bco[:, 0] > 0.03) & (bco[:, 2] < 0.03)]
        a_b, h_b, t_b = footprint(fb_, ankle)
        qs_ = q[q[:, 2] < q[:, 2].min() + 0.03]
        s_q = (qs_[:, :2] - ankle[:2]) @ a_b[:2]
        h_s, t_s = float(np.percentile(s_q, 2)), float(np.percentile(s_q, 98))
        mh, mt = A.get("heel_margin", 0.008), A.get("toe_margin", 0.018)
        k = float(np.clip(((t_b + mt) - (h_b - mh)) / max(t_s - h_s, 1e-3), *A.get("len_clamp", [0.6, 1.3])))
        piv = np.array([ankle[0], ankle[1], ankle[2]])
        q = piv + (q - piv) * k
        d_ = float(np.clip((h_b - mh) - k * h_s, -0.05, 0.05))
        q[:, :2] += a_b[:2] * d_
        q[:, 2] += A.get("floor", 0.0) - float(np.percentile(q[:, 2], 0.5))
        print("FITLEN", o.name, "k %.3f shift %+.3f body heel/toe %.3f %.3f boot %.3f %.3f" % (k, d_, h_b, t_b, h_s, t_s))
    if "align" in cfg and A.get("shaft_fit", True):
        # r11 (owner 2026-12-13): short boots stood straight up (sole planted, shaft vertical) and tall ones leaned
        # with the shin skin (7.5 deg back on the female); owner: alchemist/desert/beggar "rotate back", leather/
        # fancy2/plate "too far back". Every shaft now leans along the shin axis pitched `pitch_fwd` deg forward,
        # bent in above the ankle (foot untouched), then slimmed (`girth`) and narrowed side to side (`width`).
        # target: from the ankle to the leg's own centre at the boot's top (owner: the leg came out of the back of
        # the cuff), then `pitch_fwd` deg forward (tall boots looked too far back)
        th = math.radians(A.get("pitch_fwd", 0.0))
        Rx_ = np.array([[1, 0, 0], [0, math.cos(th), -math.sin(th)], [0, math.sin(th), math.cos(th)]])
        piv = np.array(ankle, float); az = piv[2]; top = float(q[:, 2].max())
        lz_ = top - 0.03; lv_ = legv[(legv[:, 2] > lz_ - 0.012) & (legv[:, 2] < lz_ + 0.012)]
        tgt = ((lv_.min(0) + lv_.max(0)) / 2 - piv) if len(lv_) > 20 else shin_d
        tgt = Rx_ @ (tgt / np.linalg.norm(tgt)); tgt /= np.linalg.norm(tgt)
        sl_ = [q[(q[:, 2] > z) & (q[:, 2] < z + 0.02)] for z in np.arange(az + 0.05, top - 0.02, 0.02)]
        cs_ = np.array([(v.min(0) + v.max(0)) / 2 for v in sl_ if len(v) > 20])
        w = np.clip((q[:, 2] - az) / A.get("bend_blend", 0.07), 0.0, 1.0); w = w * w * (3 - 2 * w)
        ang = 0.0
        if len(cs_) >= 3:
            m_ = cs_.mean(0); _, _, vv = np.linalg.svd(cs_ - m_); cur = vv[0] * (1 if vv[0][2] > 0 else -1)
            kx = np.cross(cur, tgt); sn = float(np.linalg.norm(kx))
            if sn > 1e-6:
                kx /= sn; ang = math.atan2(sn, float(cur @ tgt))
                a_ = (w * ang)[:, None]; v_ = q - piv
                q = piv + v_ * np.cos(a_) + np.cross(kx, v_) * np.sin(a_) + kx[None, :] * (v_ @ kx)[:, None] * (1 - np.cos(a_))
        g_ = A.get("girth", 0.92); wd_ = A.get("width", 0.95)
        off = q - piv; al = off @ tgt; perp = off - al[:, None] * tgt[None, :]
        q = piv + al[:, None] * tgt[None, :] + perp * (1 + (g_ - 1) * w)[:, None]
        lat = np.cross(np.array([a_b[0], a_b[1], 0.0]), np.array([0, 0, 1.0])); lat /= np.linalg.norm(lat)
        q = q - lat[None, :] * (((q - piv) @ lat) * (1 - wd_))[:, None]
        q[:, 2] += A.get("floor", 0.0) - float(np.percentile(q[:, 2], 0.5))
        print("SHAFT", o.name, "bent %.1f deg, girth %.2f width %.2f, target %s" % (math.degrees(ang), g_, wd_, np.round(tgt, 3)))
    if "align" in cfg and A.get("centre_x", True):
        # r12 (owner 2026-12-13: alchemist/desert boots too far inside the legs): shaft centred on the leg side to side
        q, dx_ = X.boot_centre(q, rig, bco, A["foot"], A)
        print("BOOT-CENTRE", o.name, "moved %+.1f cm in x" % (dx_ * 100))
    for L in cfg.get("limbs", []):
        ax, sg = L["axis"], L["sign"]
        t = (sg * (p[:, ax] - base["src"][ax]) - L["ramp"][0]) / (L["ramp"][1] - L["ramp"][0])
        w = smoothstep(t)
        if "side" in L:       # only one side of the piece (a trouser leg): [axis, sign, centre on the sheet]
            sa, ss, sc = L["side"]
            w = w * (ss * (p[:, sa] - sc) > 0)
        w = w[:, None]
        Rl = rot_between(Rm @ np.array(L["dir_src"], float), L["dir_dst"]) if "dir_src" in L else np.eye(3)
        if "rot_l" in L:      # solved by auto_place.py: the limb's turn about its joint
            Rl = np.array(L["rot_l"], float)
        ql = similarity(p, L["src"], L["dst"], L["scale"], Rl @ Rm)
        q = q * (1 - w) + ql * w
    if cfg.get("post"):
        # r10: owner corrections on top of a kept placement: {"scale_mul", "rot" (deg about world x, y, z; +x = top
        # forward), "pivot" (world, default the piece's middle), "d" (m)}
        P_ = cfg["post"]
        if P_.get("pivot") == "front":     # r14: turn about the front edge (a scarf turned back kept on the forehead)
            fy = q[:, 1].min(); fm = q[:, 1] < fy + 0.01
            pv = np.array([float(np.median(q[fm, 0])), fy, float(np.median(q[fm, 2]))])
        else:
            pv = np.array(P_.get("pivot", ((q.min(0) + q.max(0)) / 2).tolist()), float)
        r_ = [math.radians(a) for a in P_.get("rot", [0, 0, 0])]
        Rx = np.array([[1, 0, 0], [0, math.cos(r_[0]), -math.sin(r_[0])], [0, math.sin(r_[0]), math.cos(r_[0])]])
        Ry = np.array([[math.cos(r_[1]), 0, math.sin(r_[1])], [0, 1, 0], [-math.sin(r_[1]), 0, math.cos(r_[1])]])
        Rz = np.array([[math.cos(r_[2]), -math.sin(r_[2]), 0], [math.sin(r_[2]), math.cos(r_[2]), 0], [0, 0, 1]])
        sa_ = np.array(P_.get("scale_axes", [1, 1, 1]), float)   # r12: stretch/narrow along world x, y, z
        q = pv + ((q - pv) * P_.get("scale_mul", 1.0) * sa_) @ (Rz @ Ry @ Rx).T + np.array(P_.get("d", [0, 0, 0]), float)
        if P_.get("turn_head"):     # r20 (owner 2026-12-14, female beggar hood "10% smaller, 10 deg forward"): scaled
            th_ = P_["turn_head"]       # and turned about the middle of the skull (Head joint + `up` m), not the
            hp_ = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + "Head"].head_local) + np.array([0, 0, th_.get("up", 0.09)])
            a_ = math.radians(th_.get("rot", 0.0))      # piece's middle (near the neck for a draped hood)
            Rx_ = np.array([[1, 0, 0], [0, math.cos(a_), -math.sin(a_)], [0, math.sin(a_), math.cos(a_)]])
            q = hp_ + ((q - hp_) * th_.get("scale", 1.0)) @ Rx_.T
        if P_.get("hem_down"):      # r15 (female desert hood not reaching the shoulders): stretch the part below
            hd_ = P_["hem_down"]        # `from` m above the Neck joint down by up to `by` m at its lowest edge
            nz_ = (rig.matrix_world @ rig.data.bones[C.PREFIX + "Neck"].head_local).z + hd_.get("from", 0.05)
            zm_ = float(q[:, 2].min()); t_ = np.clip((nz_ - q[:, 2]) / max(nz_ - zm_, 1e-3), 0, 1)
            q[:, 2] -= hd_["by"] * t_
        if P_.get("spread"):      # r15 (female desert hood "should follow the shoulders"): the part below `from` m
            sp_ = P_["spread"]        # above the Neck joint widened in x, up to `k` x at its lowest edge
            nz_ = (rig.matrix_world @ rig.data.bones[C.PREFIX + "Neck"].head_local).z + sp_.get("from", 0.04)
            zm_ = float(q[:, 2].min()); t_ = np.clip((nz_ - q[:, 2]) / max(nz_ - zm_, 1e-3), 0, 1); t_ = t_ * t_ * (3 - 2 * t_)
            q[:, 0] = q[:, 0] * (1 + (sp_["k"] - 1) * t_)
        if P_.get("drop_band"):      # r15 (female desert cape floating over the shoulders): one smooth bend, so the
            db_ = P_["drop_band"]        # cloth's layers move together: down by `by` m at `z_hi` m (from the Neck joint)
            nz_ = (rig.matrix_world @ rig.data.bones[C.PREFIX + "Neck"].head_local).z
            tz = np.clip((q[:, 2] - (nz_ + db_["z_lo"])) / (db_["z_hi"] - db_["z_lo"]), 0, 1); tz = tz * tz * (3 - 2 * tz)
            ax = np.abs(q[:, 0]); x0_, x1_ = db_.get("x_lo", 0.05), db_.get("x_hi", 0.28)
            tx = np.clip((ax - x0_) / 0.04, 0, 1) * np.clip((x1_ - ax) / 0.04, 0, 1)
            q[:, 2] -= db_["by"] * tz * tx
        if P_.get("droop"):      # r15 (female desert hood: "fall onto the trapezius"): one smooth bend, no tearing:
            dr_ = P_["droop"]        # cloth out past `x0` m from the middle drops `slope` m per m, in full below `z_full`
            nz_ = (rig.matrix_world @ rig.data.bones[C.PREFIX + "Neck"].head_local).z     # and none above `z_zero` (from Neck)
            gz = np.clip(((nz_ + dr_["z_zero"]) - q[:, 2]) / (dr_["z_zero"] - dr_["z_full"]), 0, 1); gz = gz * gz * (3 - 2 * gz)
            ex_ = np.maximum(np.abs(q[:, 0]) - dr_["x0"], 0)
            q[:, 2] -= dr_["slope"] * ex_ * gz
        for rc_ in P_.get("reach", []):     # r16 (owner 2026-12-14: tops not covering the belly, waistbands too high):
            # the part beyond `pivot` (m over the Hips joint) stretched or squeezed linearly so its far edge is at `to`
            hz_ = (rig.matrix_world @ rig.data.bones[C.PREFIX + "Hips"].head_local).z
            pv_, to_ = hz_ + rc_["pivot"], hz_ + rc_["to"]
            if to_ < pv_ and rc_.get("edge") == "level":   # r17 (owner: "the sides need to reach the waistband"):
                # each of 16 sectors round the torso stretched on its own so its lowest point reaches `to`; sectors
                # already lower (a front point, coat tails) stay; the stretch is blended between sector centres
                hx_ = rig.matrix_world @ rig.data.bones[C.PREFIX + "Hips"].head_local
                tq_ = np.abs(q[:, 0] - hx_.x) < 0.2
                an_ = np.arctan2(q[:, 1] - hx_.y, q[:, 0] - hx_.x)
                cen_ = -np.pi + (np.arange(16) + 0.5) * 2 * np.pi / 16
                sc_ = ((an_ + np.pi) / (2 * np.pi) * 16).astype(int) % 16
                kk_ = np.ones(16)
                for k in range(16):
                    mm_ = tq_ & (sc_ == k)
                    if mm_.sum() > 20:
                        mn_ = float(q[mm_, 2].min())
                        if mn_ > to_ and pv_ - mn_ > 1e-3: kk_[k] = (pv_ - to_) / (pv_ - mn_)
                f_ = (an_ - cen_[0]) / (2 * np.pi / 16); i0_ = np.floor(f_).astype(int); t_ = f_ - i0_
                kv_ = kk_[i0_ % 16] * (1 - t_) + kk_[(i0_ + 1) % 16] * t_
                m_ = q[:, 2] < pv_
                q[m_, 2] = pv_ + (q[m_, 2] - pv_) * kv_[m_]
                print("REACH-LEVEL", o.name, "stretch per sector", np.round(kk_, 2).tolist())
                continue
            if to_ < pv_ and rc_.get("edge") == "hem":     # r17: the hem all round (median of the lowest point of
                # 16 sectors round the torso), not the lowest tip (a V-point reached down while the sides stayed high)
                hx_ = rig.matrix_world @ rig.data.bones[C.PREFIX + "Hips"].head_local
                tq_ = np.abs(q[:, 0] - hx_.x) < 0.2
                an_ = np.arctan2(q[:, 1] - hx_.y, q[:, 0] - hx_.x); sc_ = ((an_ + np.pi) / (2 * np.pi) * 16).astype(int) % 16
                mins_ = [float(q[tq_ & (sc_ == k), 2].min()) for k in range(16) if (tq_ & (sc_ == k)).sum() > 20]
                m_ = q[:, 2] < pv_; ed_ = float(np.median(mins_))
            elif to_ < pv_:
                m_ = q[:, 2] < pv_; ed_ = float(q[:, 2].min())
            else:
                m_ = q[:, 2] > pv_; ed_ = float(q[:, 2].max())
            if m_.any() and abs(ed_ - pv_) > 1e-3:
                q[m_, 2] = pv_ + (q[m_, 2] - pv_) * (to_ - pv_) / (ed_ - pv_)
                print("REACH", o.name, "edge %.3f -> %.3f" % (ed_ - hz_, rc_["to"]))
        if P_.get("close_front"):    # r17 (male fancy2 coat open over the belly): the front edges below `z_top` m over
            cf_ = P_["close_front"]     # the Hips joint drawn `by` m toward the middle, faded in over `blend` m
            hx_ = rig.matrix_world @ rig.data.bones[C.PREFIX + "Hips"].head_local
            wz_ = np.clip((hx_.z + cf_["z_top"] - q[:, 2]) / cf_.get("blend", 0.05), 0, 1); wz_ = wz_ * wz_ * (3 - 2 * wz_)
            fr_ = (q[:, 1] < hx_.y) & (np.abs(q[:, 0] - hx_.x) < 0.15)
            dx_ = np.sign(q[:, 0] - hx_.x) * np.minimum(np.abs(q[:, 0] - hx_.x), cf_["by"]) * wz_ * fr_
            q[:, 0] -= dx_
        if P_.get("x_side"):      # r13 (male gypsy scarf sticking out on one side): {"sign": +1/-1, "k", "about"}
            xs = P_["x_side"]; cx = xs.get("about", 0.0); m_ = (q[:, 0] - cx) * xs["sign"] > 0
            q[m_, 0] = cx + (q[m_, 0] - cx) * xs["k"]
    if cfg.get("shoes"):
        q = shoes(q, cfg["shoes"])
    setco(o, q)


def shoes(q, S):
    """r10 (owner 2026-12-13: female blacksmith / fancy toes show): trousers modelled with their shoes. The part
    under the ankle is turned onto the body's foot, its sole stretched from just behind the heel to past the toes
    and widened to the foot, sole on the floor; blended out above the ankle."""
    bco = F.getco(body)
    for side, fb_name in ((1, "LeftFoot"), (-1, "RightFoot")):
        ankle = np.array(C.bone(rig, fb_name).head_local)
        full, top = ankle[2] + S.get("full", 0.0), ankle[2] + S.get("top", 0.06)
        sel = (side * q[:, 0] > 0.0) & (q[:, 2] < top)
        if sel.sum() < 100: continue
        fb_ = bco[(side * bco[:, 0] > 0.03) & (bco[:, 2] < 0.03)]
        a_b, h_b, t_b = footprint(fb_, ankle)
        qs = q[sel]; low = qs[qs[:, 2] < qs[:, 2].min() + 0.03]
        a_s = footprint(low, ankle)[0]
        ang = math.atan2(a_s[0] * a_b[1] - a_s[1] * a_b[0], a_s @ a_b)
        c_, s_ = math.cos(ang), math.sin(ang)
        Rz = np.array([[c_, -s_, 0], [s_, c_, 0], [0, 0, 1.0]])
        r = (qs - ankle) @ Rz.T                         # the shoe turned onto the foot line (about the ankle)
        n_b = np.array([-a_b[1], a_b[0], 0.0])
        lw = r[r[:, 2] + ankle[2] < qs[:, 2].min() + 0.03]
        al, ac = lw @ a_b, lw @ n_b
        h_s, t_s = np.percentile(al, 2), np.percentile(al, 98)
        bl = (fb_ - ankle) @ a_b; bc = (fb_ - ankle) @ n_b
        mh, mt = S.get("heel_margin", 0.008), S.get("toe_margin", 0.015)
        B = ((t_b + mt) - (h_b - mh)) / max(t_s - h_s, 1e-3); A0 = (h_b - mh) - B * h_s
        ws = np.percentile(ac, 98) - np.percentile(ac, 2); wb = np.percentile(bc, 98) - np.percentile(bc, 2)
        kw = float(np.clip((wb + S.get("width_margin", 0.012)) / max(ws, 1e-3), 1.0, 1.5))
        cc = (np.percentile(ac, 98) + np.percentile(ac, 2)) / 2; cb = (np.percentile(bc, 98) + np.percentile(bc, 2)) / 2
        L_ = r @ a_b; Cc = r @ n_b
        r2 = np.outer(A0 + B * L_, a_b) + np.outer(cb + (Cc - cc) * kw, n_b) + np.outer(r[:, 2], [0, 0, 1.0])
        new = r2 + ankle
        new[:, 2] += S.get("floor", 0.0) - float(np.percentile(new[new[:, 2] < full + 0.02][:, 2], 0.5))
        w = 1 - smoothstep((qs[:, 2] - full) / max(top - full, 1e-3))
        q[sel] = qs * (1 - w[:, None]) + new * w[:, None]
        print("SHOES", fb_name, "turn %.1f deg  len x%.2f (%+.3f)  width x%.2f  body heel/toe %.3f %.3f" % (
            math.degrees(ang), B, A0, kw, h_b, t_b))
    return q


# ---------------------------------------------------------------- push-out
def collider_bvh(objs, body_zmin=None):
    bm = bmesh.new()
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        b2 = bmesh.new(); b2.from_mesh(me); b2.transform(o.matrix_world)
        if body_zmin is not None and o is body:      # e.g. boots: the foot is hidden under them, collide with the shin only
            bmesh.ops.delete(b2, geom=[v for v in b2.verts if v.co.z < body_zmin], context="VERTS")
        tmp = bpy.data.meshes.new("_tmp"); b2.to_mesh(tmp); b2.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        oe.to_mesh_clear()
    bm.normal_update()
    from mathutils.bvhtree import BVHTree
    t = BVHTree.FromBMesh(bm); bm.free(); return t


def clearance_stats(co, bvh, clr, max_d=0.08):
    """signed distance to the collider for each vertex (+ outside); nearest point normal decides the side."""
    sd = np.full(len(co), np.inf); nrm = np.zeros((len(co), 3))
    for i, c in enumerate(co):
        hit = bvh.find_nearest(Vector(c), max_d)
        if hit[0] is None:
            continue
        loc, n, _, d = hit
        s = 1.0 if (Vector(c) - loc).dot(n) >= 0 else -1.0
        sd[i] = s * d; nrm[i] = n
    return sd, nrm


def drop_inside(o, seed_depth, grow_depth=0.005, membranes_only=True):
    """Delete the membranes Meshy stretches across garment openings (waist, neck, belt ring, boot tops):
    seed = faces wholly deeper than seed_depth inside the body (cloth pressed in by the bust or hips is
    never that deep), grown through connected faces that are still grow_depth inside.  Never visible."""
    bvh = collider_bvh([body])
    co = getco(o)
    sd, _ = clearance_stats(co, bvh, 0.0, max_d=0.3)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    inside = np.array([all(sd[v.index] < -grow_depth for v in f.verts) for f in bm.faces])
    seed = [f.index for f in bm.faces if all(sd[v.index] < -seed_depth for v in f.verts)]
    mark = np.zeros(len(bm.faces), bool); mark[seed] = True
    stack = list(seed)
    while stack:
        f = bm.faces[stack.pop()]
        for e in f.edges:
            for g in e.link_faces:
                if not mark[g.index] and inside[g.index]:
                    mark[g.index] = True; stack.append(g.index)
    # keep only MEMBRANES: each connected marked region must be flat (spread across its plane under 1 cm) and lie
    # across the body (plane within ~35 deg of horizontal: waist, neck, belt ring, boot top). A curved or upright
    # region is real cloth the placement left inside (a back panel, 2026-12-12): push moves it out instead.
    region = -np.ones(len(bm.faces), int); nreg = 0; kept_regions = 0
    for f0 in np.nonzero(mark)[0]:
        if region[f0] >= 0: continue
        region[f0] = nreg; st = [int(f0)]
        while st:
            f = bm.faces[st.pop()]
            for e in f.edges:
                for g in e.link_faces:
                    if mark[g.index] and region[g.index] < 0:
                        region[g.index] = nreg; st.append(g.index)
        nreg += 1
    for r_ in range(nreg):
        fs = np.nonzero(region == r_)[0]
        vs = np.array(sorted({v.index for fi in fs for v in bm.faces[int(fi)].verts}))
        P_ = co[vs] - co[vs].mean(0)
        if len(vs) < 4:
            continue
        _, sv_, vt_ = np.linalg.svd(P_, full_matrices=False)
        flat = sv_[2] / math.sqrt(len(vs)) < 0.01
        across = abs(vt_[2][2]) > 0.82
        if membranes_only and not (flat and across):
            mark[fs] = False; kept_regions += 1
    if kept_regions:
        print("DROP-INSIDE", o.name, "kept", kept_regions, "of", nreg, "inside regions (curved or upright: real cloth)")
    kill = [f for f in bm.faces if mark[f.index]]
    if kill:
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(o.data); o.data.update()
    bm.free()
    return len(kill)


def push(o, colliders, cfg):
    clr = cfg.get("clearance", 0.006); iters = cfg.get("smooth", 40)
    co = getco(o)
    bvh = collider_bvh(colliders, cfg.get("body_zmin"))
    e, lab = F.adjacency(o, co, cfg.get("link", 0.012))
    tl = F.thickness_links(o, co, cfg.get("thickness", 0.015))
    e = np.vstack([e, tl])
    n = len(co)
    deg = np.bincount(e.reshape(-1), minlength=n).astype(float); deg[deg == 0] = 1
    stats = {"thickness_links": len(tl)}
    sd, nrm = clearance_stats(co, bvh, clr)
    stats["inside_before"] = int(np.sum(sd < 0)); stats["under_clear_before"] = int(np.sum(sd < clr))
    D = np.zeros_like(co)
    for rnd in range(cfg.get("rounds", 4)):
        need = np.where(sd < clr, clr - sd, 0.0)
        viol = need > 0
        if not viol.any():
            break
        D[viol] += nrm[viol] * need[viol, None]
        vi = np.nonzero(viol)[0]; nv = nrm[vi]; pd = np.einsum("ij,ij->i", D[vi], nv)
        for _ in range(iters):          # spread the move over the cloth; violators keep their push
            acc = np.zeros_like(D)
            np.add.at(acc, e[:, 0], D[e[:, 1]]); np.add.at(acc, e[:, 1], D[e[:, 0]])
            Dn = 0.5 * D + 0.5 * acc / deg[:, None]
            pn = np.einsum("ij,ij->i", Dn[vi], nv)
            short = pn < pd
            Dn[vi[short]] += nv[short] * (pd - pn)[short, None]
            D = Dn
        setco(o, co + D)
        sd, nrm2 = clearance_stats(co + D, bvh, clr)
        nrm = np.where(np.isinf(sd)[:, None], nrm, nrm2)
    stats["inside_after"] = int(np.sum(sd < 0)); stats["under_clear_after"] = int(np.sum(sd < clr * 0.5))
    stats["max_move"] = round(float(np.linalg.norm(D, axis=1).max()), 4)
    stats["mean_move"] = round(float(np.linalg.norm(D, axis=1).mean()), 4)
    mv = np.linalg.norm(D, axis=1)
    stats["moves_over_3cm"] = int((mv > 0.03).sum())
    stats["worst_at"] = [C.v3(co[i], 3) for i in np.argsort(-mv)[:3]]
    return stats


def slim(o, cfg):
    co = getco(o)
    bvh = collider_bvh([body])
    # max_d: how far out cloth is still pulled in (a skirt hem stands 15-20 cm off the thighs)
    sd, nrm = clearance_stats(co, bvh, 0.0, max_d=cfg.get("max_d", 0.12))
    ok = np.isfinite(sd)
    d_in = float(np.percentile(sd[ok], cfg.get("inner_pct", 3)))
    d_out = float(np.percentile(sd[ok], 97))
    fr = cfg.get("from", 0.012)       # the band's inner face as fitted (push clearance); hidden bits under it just shift
    inner, k = cfg.get("inner", 0.004), cfg.get("k", 0.5)
    dnew = np.where(sd >= fr, inner + (sd - fr) * k, sd - (fr - inner))
    D = np.where(ok[:, None], nrm * (dnew - sd)[:, None], 0.0)
    if "z_from" in cfg:   # only above this height over the Head joint (a hood hugged, its scarf below left free)
        hj = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + "Head"].head_local)
        w = np.clip((co[:, 2] - (hj[2] + cfg["z_from"])) / cfg.get("z_blend", 0.04), 0.0, 1.0)
        D = D * (w * w * (3 - 2 * w))[:, None]
    e, _ = F.adjacency(o, co, cfg.get("link", 0.008))
    n = len(co); deg = np.bincount(e.reshape(-1), minlength=n).astype(float); deg[deg == 0] = 1
    for _ in range(cfg.get("smooth", 10)):       # neighbouring folds move together
        acc = np.zeros_like(D)
        np.add.at(acc, e[:, 0], D[e[:, 1]]); np.add.at(acc, e[:, 1], D[e[:, 0]])
        D = 0.5 * D + 0.5 * acc / deg[:, None]
    setco(o, co + D)
    sd2, _ = clearance_stats(co + D, bvh, 0.0, max_d=0.12)
    ok2 = np.isfinite(sd2)
    return {"inner_before": round(d_in, 4), "outer_before": round(d_out, 4),
            "inner_after": round(float(np.percentile(sd2[ok2], 3)), 4), "outer_after": round(float(np.percentile(sd2[ok2], 97)), 4),
            "inside_after": int((sd2[ok2] < 0).sum())}


def hip_hug(o, cfg):
    """Round 11 (owner 2026-12-15: "hug the hips tight at the top and loosen toward the bottom, A-line"): like `slim`
    (inner face `inner` off the skin, the layers above it thinned to k), with full effect above z1 fading to none at z0,
    and only ever inward. The displacement field is smoothed over neighbours so tiers and ruffles move together."""
    co = getco(o)
    bvh = collider_bvh([body])
    sd, nrm = clearance_stats(co, bvh, 0.0, max_d=cfg.get("max_d", 0.25))
    ok = np.isfinite(sd)
    fr, inner, k = cfg.get("from", 0.006), cfg.get("inner", 0.006), cfg.get("k", 0.35)
    dnew = np.where(sd >= fr, inner + (sd - fr) * k, sd)
    z0, z1 = cfg["z0"], cfg["z1"]
    w = np.clip((co[:, 2] - z0) / max(z1 - z0, 1e-6), 0.0, 1.0); w = w * w * (3 - 2 * w)
    amt = np.where(ok, np.minimum(dnew - sd, 0.0) * w, 0.0)
    D = nrm * amt[:, None]
    D[~ok] = 0.0
    e, _ = F.adjacency(o, co, cfg.get("link", 0.008))
    n = len(co); deg = np.bincount(e.reshape(-1), minlength=n).astype(float); deg[deg == 0] = 1
    for _ in range(cfg.get("smooth", 10)):
        acc = np.zeros_like(D)
        np.add.at(acc, e[:, 0], D[e[:, 1]]); np.add.at(acc, e[:, 1], D[e[:, 0]])
        D = 0.5 * D + 0.5 * acc / deg[:, None]
    setco(o, co + D)
    sel = co[:, 2] > z0
    return {"width_before": round(float(np.ptp(co[sel, 0])), 3), "width_after": round(float(np.ptp((co + D)[sel, 0])), 3),
            "moved_max_cm": round(float(np.linalg.norm(D, axis=1).max() * 100), 1)}


def foot_cover(o, name, cfg):
    """r16 (owner 2026-12-14: "make sure they cover toes and feet"): after every other boot step, the boot's foot
    part (below `z` m over the ankle joint, blended out above) is stretched along the foot so it reaches `toe` m past
    the body's toes and `heel` m behind its heel, and widened side to side to the foot's width plus `width` m. Only
    ever lengthened or widened; the body is never changed."""
    side = 1 if name.endswith(".L") else -1
    ank = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + ("Left" if side > 0 else "Right") + "Foot"].head_local)
    bco = getco(body)
    fb = bco[(side * bco[:, 0] > 0.03) & (bco[:, 2] < ank[2])]
    a = footprint(fb[fb[:, 2] < 0.03], ank)[0][:2]; a = a / np.linalg.norm(a); nv = np.array([-a[1], a[0]])
    co = getco(o).copy(); zt = ank[2] + cfg.get("z", 0.02); bl = cfg.get("blend", 0.04)
    w = np.clip((zt + bl - co[:, 2]) / bl, 0, 1); w = w * w * (3 - 2 * w)
    low = co[:, 2] < zt
    sb = (fb[:, :2] - ank[:2]) @ a; cb = (fb[:, :2] - ank[:2]) @ nv
    rel = co[:, :2] - ank[:2]; sq = rel @ a; cq = rel @ nv
    toe_b, heel_b = float(sb.max()) + cfg.get("toe", 0.008), float(sb.min()) - cfg.get("heel", 0.008)
    toe_q, heel_q = float(sq[low].max()), float(sq[low].min())
    kf = max(1.0, toe_b / max(toe_q, 1e-3)); kb = max(1.0, heel_b / min(heel_q, -1e-3))
    s_new = np.where(sq > 0, sq * (1 + (kf - 1) * w), sq * (1 + (kb - 1) * w))
    cmid = (float(cb.max()) + float(cb.min())) / 2
    wb = float(cb.max() - cb.min()) + 2 * cfg.get("width", 0.003); wq = float(cq[low].max() - cq[low].min())
    kw = max(1.0, wb / max(wq, 1e-3)); cq_mid = (float(cq[low].max()) + float(cq[low].min())) / 2
    c_new = cq + ((cq - cq_mid) * (kw - 1) + (cmid - cq_mid) * (1 if kw > 1 else 0)) * w
    co[:, :2] = ank[:2] + np.outer(s_new, a) + np.outer(c_new, nv)
    setco(o, co)
    return {"toe_gap_cm": round((toe_q - (toe_b - cfg.get("toe", 0.008))) * 100, 1), "len_front_k": round(kf, 3),
            "len_back_k": round(kb, 3), "width_k": round(kw, 3)}


def shaft_fit(o, name, cfg):
    """Owner 2026-12-14 ("fit the boots to the legs ... without warping the models"): a boot's shaft is moved in or
    out, ring by ring, so its inner wall lies `clearance` m off whatever is under it: the leg, or the trousers worn
    over the leg (the trousers keep their own shape; nothing is drawn into the body). The boot keeps its own shape
    and thickness: every vertex at one height and side of the leg moves by the same amount, smoothed between rings.
    The foot below `z_from` m over the ankle joint is untouched, blended in over `blend` m."""
    side = "Left" if name.endswith(".L") else "Right"
    ank = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + side + "Foot"].head_local)
    kne = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + side + "Leg"].head_local)
    co = getco(o).copy()
    top = float(co[:, 2].max())
    z0 = ank[2] + cfg.get("z_from", 0.02); bl = cfg.get("blend", 0.04); clr = cfg.get("clearance", 0.004)
    if top < z0 + 0.06:
        return {"skipped": "low shoe"}
    under = [body] + [pieces[n] for n in done if f"{tag}_legs_" in n]
    bvh = collider_bvh(under); bvh_b = collider_bvh([body])
    tight = cfg.get("tight", 0.025)    # r17 (owner: mage / gypsy boots far too wide): baggy trousers (more than
    # `tight` m off the leg) hang over the boot; the boot follows them only where they lie close to the leg
    def axis(z):           # the leg's line (ankle -> knee) at height z
        t = (z - ank[2]) / max(kne[2] - ank[2], 1e-3)
        return ank[:2] + (kne[:2] - ank[:2]) * t
    HZ, NA = 0.01, 16; RP = cfg.get("probe", 0.13)     # probe from 13 cm out: never reaches the other leg
    zs = np.arange(z0 - bl, top + HZ, HZ); nz = len(zs)
    rc = np.full((nz, NA), np.nan); rin = np.full((nz, NA), np.nan)
    ax = np.array([axis(z) for z in co[:, 2]])
    rel = co[:, :2] - ax; r = np.linalg.norm(rel, axis=1); th = np.arctan2(rel[:, 1], rel[:, 0])
    iz = np.clip(np.round((co[:, 2] - zs[0]) / HZ).astype(int), 0, nz - 1)
    ia = np.round((th + np.pi) / (2 * np.pi) * NA).astype(int) % NA
    for k in range(nz):
        a0 = axis(zs[k])
        for j in range(NA):
            t = -np.pi + 2 * np.pi * j / NA; d = np.array([math.cos(t), math.sin(t)])
            org = Vector((a0[0] + d[0] * RP, a0[1] + d[1] * RP, zs[k]))
            hit = bvh.ray_cast(org, Vector((-d[0], -d[1], 0.0)), RP)
            hb_ = bvh_b.ray_cast(org, Vector((-d[0], -d[1], 0.0)), RP)
            if hit[0] is not None:
                rc[k, j] = RP - hit[3]
                if hb_[0] is not None and (RP - hit[3]) - (RP - hb_[3]) > tight:
                    rc[k, j] = RP - hb_[3]
            elif hb_[0] is not None:
                rc[k, j] = RP - hb_[3]
            m = (iz == k) & (ia == j)
            if m.sum() >= 2:
                rin[k, j] = float(np.percentile(r[m], 3))
    dl = (rc + clr) - rin
    ok = np.isfinite(dl)
    if ok.sum() < 10:
        return {"skipped": "no shaft"}
    D = np.where(ok, dl, 0.0); W = ok.astype(float)
    for _ in range(cfg.get("smooth", 6)):        # fill empty bins and smooth: rings move together
        Dp = np.pad(D * W, 1, mode="wrap")[:, :]; Wp = np.pad(W, 1, mode="wrap")
        Dp[0], Dp[-1], Wp[0], Wp[-1] = Dp[1], Dp[-2], Wp[1], Wp[-2]
        acc = sum(np.roll(np.roll(Dp, a_, 0), b_, 1)[1:-1, 1:-1] for a_ in (-1, 0, 1) for b_ in (-1, 0, 1))
        wac = sum(np.roll(np.roll(Wp, a_, 0), b_, 1)[1:-1, 1:-1] for a_ in (-1, 0, 1) for b_ in (-1, 0, 1))
        Dn = np.where(wac > 0, acc / np.maximum(wac, 1e-9), 0.0)
        D = np.where(ok, 0.5 * dl + 0.5 * Dn, Dn); W = np.maximum(W, (wac > 0).astype(float))
    D = np.clip(D, -cfg.get("max_in", 0.06), cfg.get("max_out", 0.05))
    w = np.clip((co[:, 2] - (z0 - bl)) / bl, 0, 1); w = w * w * (3 - 2 * w)
    dv = D[iz, ia] * w
    u = rel / np.maximum(r, 1e-6)[:, None]
    # r17 (owner: mage / gypsy boots "very wide"): flares and fold-over cuffs (wherever they sit on the shaft; on
    # the mage boot 9 cm under the top) are drawn in: whatever stands more than `flare` m out past the leg (or close
    # trousers) under it keeps `flare_k` of that extra. Monotonic in the radius, so layers never cross.
    fl_, fk_ = cfg.get("flare", 0.02), cfg.get("flare_k", 0.3)
    base_ = np.where(np.isfinite(rc[iz, ia]), rc[iz, ia] + clr, r + dv)
    ex_ = r + dv - base_
    over_ = np.maximum(ex_ - fl_, 0.0)
    dv = dv - over_ * (1 - fk_) * w
    co[:, :2] += u * dv[:, None]
    setco(o, co)
    sd, _ = clearance_stats(co, bvh, 0.0, max_d=0.12)
    sh = (co[:, 2] > z0 + 0.01) & np.isfinite(sd)
    return {"top": round(top, 3), "moved_out_cm": round(float(np.nanmax(D)) * 100, 1), "moved_in_cm": round(float(np.nanmin(D)) * 100, 1),
            "inside_after": int((sd[sh] < 0).sum()), "shaft_verts": int(sh.sum())}


def tuck(legs, boot, cfg):
    """Shape key 'tucked' on legwear: inside a tall boot's shaft the cloth is drawn in onto the skin
    (clearance cfg['clearance']), fading out just above the boot top, so the boot keeps its own shape.
    The game uses the tucked legwear whenever tall boots are worn (like the hairstyle's _hat variant)."""
    if legs.data.shape_keys is None:
        legs.shape_key_add(name="Basis")
    key = legs.data.shape_keys.key_blocks.get("tucked") or legs.shape_key_add(name="tucked", from_mix=False)
    bco = getco(boot)
    side = np.sign(bco[:, 0].mean())
    top = float(bco[:, 2].max()) - cfg.get("below_top", 0.01)
    fade = cfg.get("fade", 0.05)
    base = getco(legs)
    cur = np.empty(len(base) * 3); key.data.foreach_get("co", cur); cur = cur.reshape(-1, 3)
    bvh = collider_bvh([body])
    clr = cfg.get("clearance", 0.004)
    sel = np.nonzero((np.sign(base[:, 0]) == side) & (base[:, 2] < top + fade))[0]
    for i in sel:
        hit = bvh.find_nearest(Vector(base[i]), 0.2)
        if hit[0] is None:
            continue
        loc, n, _, d = hit
        target = np.array(loc + n * clr)
        w = smoothstep((top + fade - base[i, 2]) / (2 * fade))
        cur[i] = base[i] * (1 - w) + target * w
    key.data.foreach_set("co", cur.reshape(-1)); legs.data.update()
    return len(sel)


def hemisphere(n):
    """n unit directions spread over the +Z hemisphere (Fibonacci), tilted at most 80 deg from +Z."""
    out = []
    g = math.pi * (3 - math.sqrt(5))
    for k in range(n):
        z = 1 - (k + 0.5) / n * (1 - math.cos(math.radians(80)))
        r = math.sqrt(max(0, 1 - z * z)); t = g * k
        out.append(Vector((r * math.cos(t), r * math.sin(t), z)))
    return out


EXTEND_PATH = C.rules_file("extend_rules.json")
EXT = json.load(open(EXTEND_PATH)).get(f"{tag}_{outfit}", {}) if os.path.exists(EXTEND_PATH) else {}


ARM_K = {"f": 1.24, "m": 1.15}.get(tag, 1.0)          # arm_scale.py factors; the long-arm sleeve end moves by L - L / K
ARM_EXTEND = None                                       # set per arm in sleeve_reach


def sleeve_reach(o, cfg):
    """Owner 2026-12-12 (prototype): sleeves that stop short of the glove are drawn out along the forearm.
    Per arm: the sleeve's last `from` metres are stretched so its end lies `under` metres inside the hand joint
    (under the glove cuff); the cloth's offset from the arm is scaled with the arm's own thickness, so the
    lengthened part tapers with the forearm. Texture stretches lengthwise (barely visible at 1/168 voxels)."""
    co = getco(o); bco_ = F.getco(body); rep = {}
    for sd, sg in (("Left", 1), ("Right", -1)):
        sh = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + sd + "Arm"].head_local)
        hd = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + sd + "Hand"].head_local)
        L = float(np.linalg.norm(hd - sh)); d = (hd - sh) / L
        s_ = (co - sh) @ d
        arm = (sg * co[:, 0] > abs(sh[0]) - 0.02) & (s_ > 0)
        if arm.sum() < 50: continue
        if cfg.get("extend", 0) is None: cfg = dict(cfg, extend=L * (1 - 1 / ARM_K))
        s_end = float(np.percentile(s_[arm], cfg.get("pct", 99.5))); s_t = L - cfg.get("under", 0.02)
        if "extend" in cfg: s_t = s_end + cfg["extend"]      # long-arm refit: the sleeve end follows the lengthened forearm
        elif s_end >= s_t - 0.01: rep[sd] = "long enough"; continue
        s0 = max(0.05, s_end - cfg.get("from", 0.10))
        k = (s_t - s0) / (s_end - s0)
        bs = (bco_ - sh) @ d; brad = np.linalg.norm((bco_ - sh) - np.outer(bs, d), axis=1)
        barm = (sg * bco_[:, 0] > abs(sh[0]) - 0.02) & (brad < 0.09)
        def r_arm(sv):
            m = barm & (np.abs(bs - sv) < 0.012)
            return float(np.percentile(brad[m], 90)) if m.sum() > 5 else 0.04
        mv = arm & (s_ > s0)
        ns = s0 + (s_[mv] - s0) * k
        rad = (co[mv] - sh) - np.outer(s_[mv], d)
        # one thickness ratio per 1 cm step (the arm is sampled, not every vertex)
        cache = {}
        def ra(v):
            if v not in cache: cache[v] = r_arm(v)
            return cache[v]
        ratio = np.array([ra(b) for b in np.round(ns, 2)]) / np.array([max(ra(a), 1e-3) for a in np.round(s_[mv], 2)])
        co[mv] = sh + np.outer(ns, d) + rad * np.clip(ratio, 0.6, 1.1)[:, None]
        rep[sd] = {"end_before": round(s_end, 3), "end_after": round(s_t, 3), "stretch": round(k, 2), "verts": int(mv.sum())}
    setco(o, co)
    return rep


def hand_align(o, name, cfg):
    """Round 3 (owner: gloved hands sharply out of line in the run): the glove's hand part is turned about the wrist
    (Hand joint) so its finger axis lies along the bare hand's own axis, blended in over the cuff
    (s from `s0` to `s1` m along the forearm direction from the joint). Axis = first principal axis of the
    vertices more than 3 cm past the joint, glove and body hand alike."""
    sd = "Left" if name.endswith(".L") else "Right"; xs = 1 if sd == "Left" else -1
    h = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + sd + "Hand"].head_local)
    f = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + sd + "ForeArm"].head_local)
    d = (h - f) / np.linalg.norm(h - f)
    def axis(pts):
        q = pts[(pts - h) @ d > 0.03]
        vt = np.linalg.svd(q - q.mean(0), full_matrices=False)[2]; a = vt[0]
        return a if a @ d > 0 else -a
    co = getco(o); bco_ = F.getco(body)
    bco_ = bco_[(xs * bco_[:, 0] > 0.3) & (np.linalg.norm(bco_ - h, axis=1) < 0.3)]
    ag = axis(co); ab = axis(bco_)
    k = np.cross(ag, ab); sn = float(np.linalg.norm(k)); ang = math.atan2(sn, float(ag @ ab))
    ang *= cfg.get("amount", 1.0)
    if sn < 1e-6: return {"angle": 0.0}
    k /= sn
    s_ = (co - h) @ d; s0 = cfg.get("s0", -0.03); s1 = cfg.get("s1", 0.04)
    t = np.clip((s_ - s0) / (s1 - s0), 0, 1); t = t * t * (3 - 2 * t)
    th = (ang * t)[:, None]; v = co - h
    co = h + v * np.cos(th) + np.cross(k, v) * np.sin(th) + k * (v @ k)[:, None] * (1 - np.cos(th))
    setco(o, co)
    return {"angle": round(math.degrees(ang), 1)}


def despike(o, cfg):
    """Round 8: vertices pushed far off the mean of their neighbours (a spike the push made, e.g. a dark triangle
    on the chainmail's back skirt) are moved to that mean: `dev` m, `iters` passes."""
    co = getco(o); e = F.edges(o); n = len(co); moved = 0
    for _ in range(cfg.get("iters", 3)):
        acc = np.zeros_like(co); cnt = np.zeros(n)
        np.add.at(acc, e[:, 0], co[e[:, 1]]); np.add.at(cnt, e[:, 0], 1)
        np.add.at(acc, e[:, 1], co[e[:, 0]]); np.add.at(cnt, e[:, 1], 1)
        mean = acc / np.maximum(cnt, 1)[:, None]
        d = np.linalg.norm(co - mean, axis=1); m = (d > cfg.get("dev", 0.03)) & (cnt > 2)
        co[m] = mean[m]; moved += int(m.sum())
    setco(o, co)
    return {"moved": moved}


def cuff_tuck(o, name, cfg):
    """Glove opening: the inner lining of the cuff's first `len` metres is drawn in onto the forearm (`gap` off the
    skin, per direction round the arm), so no one sees into the cuff to the hidden hand's cut edge (owner
    2026-12-12). Only faces turned toward the arm move: the cuff's outside shape stays."""
    sd = "Left" if name.endswith(".L") else "Right"
    h = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + sd + "Hand"].head_local)
    f = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + sd + "ForeArm"].head_local)
    d = (h - f) / np.linalg.norm(h - f)
    e1 = np.cross(d, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
    co = getco(o); nrm = np.array([v.normal[:] for v in o.data.vertices])
    s_ = (co - h) @ d; back = float(s_.min()); L = cfg.get("len", 0.025); gap = cfg.get("gap", 0.003)
    rad = (co - h) - np.outer(s_, d); r = np.linalg.norm(rad, axis=1); ang = np.arctan2(rad @ e2, rad @ e1)
    bco_ = F.getco(body); bs = (bco_ - h) @ d
    near = (bs > back - 0.01) & (bs < back + L + 0.01)
    brad = (bco_[near] - h) - np.outer(bs[near], d); br = np.linalg.norm(brad, axis=1)
    near_arm = br < 0.08
    br = br[near_arm]; bang = np.arctan2(brad[near_arm] @ e2, brad[near_arm] @ e1)
    nb = 16; rmax = np.zeros(nb)
    for k in range(nb):
        m = ((bang + np.pi) / (2 * np.pi) * nb).astype(int) % nb == k
        rmax[k] = br[m].max() if m.any() else (br.max() if len(br) else 0.03)
    tgt = rmax[((ang + np.pi) / (2 * np.pi) * nb).astype(int) % nb] + gap
    inward = (nrm * rad).sum(1) < 0
    sel = (s_ < back + L) & inward & (r > tgt)
    w = 1.0 - np.clip((s_[sel] - back) / L, 0, 1)
    newr = r[sel] - (r[sel] - tgt[sel]) * w
    co[sel] = h + np.outer(s_[sel], d) + rad[sel] * (newr / np.maximum(r[sel], 1e-9))[:, None]
    setco(o, co)
    return {"moved": int(sel.sum()), "max_in": round(float((r[sel] - newr).max()) if sel.any() else 0.0, 4)}


def covers(pieces_done):
    """Body skin each piece hides: explicit bone regions (feet under boots, hands under gloves) plus every
    skin vertex whose outward normal ray meets the piece within cover_dist.  One vertex group per piece
    on the body ('hide.<piece>'); the game/renders hide the union of the worn pieces' groups."""
    me = body.data
    co = [body.matrix_world @ v.co for v in me.vertices]
    nr = [(body.matrix_world.to_3x3() @ v.normal).normalized() for v in me.vertices]
    out = {}
    for name in pieces_done:
        cfg = R["pieces"][name].get("hides", {})
        g = body.vertex_groups.get("hide." + name) or body.vertex_groups.new(name="hide." + name)
        idx = set()
        bones = list(cfg.get("regions", []))
        if R["pieces"][name].get("shoes"):      # r10: trousers with their shoes hide the feet (toes poked through)
            bones += ["LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase", "LeftToe_End", "RightToe_End"]
        if bones:
            gi = {body.vertex_groups[b].index for b in (C.PREFIX + n for n in bones) if b in body.vertex_groups}
            zmax = None
            if cfg.get("below_top") is not None:     # boots: the whole shin below the boot top
                pc_ = F.getco(pieces[name]); zmax = float(pc_[:, 2].max()) - cfg["below_top"]
                if f"{tag}_feet_" in name:      # owner 2026-12-14 (male plate "gap between boots and legs"): a cut or
                    # notched top (V at the knee) shows the shin through it: hide only below the rim's lowest point
                    up = pc_[pc_[:, 2] > pc_[:, 2].max() - 0.12]; c_ = up[:, :2].mean(0)
                    an_ = np.arctan2(up[:, 1] - c_[1], up[:, 0] - c_[0]); sec = ((an_ + np.pi) / (2 * np.pi) * 16).astype(int) % 16
                    rims = [float(up[sec == k, 2].max()) for k in range(16) if (sec == k).sum() > 5]
                    if rims: zmax = min(zmax, min(rims) - cfg["below_top"])
            cuff = {}
            if cfg.get("beyond_cuff") is not None:     # gloves: only skin past the cuff opening, per side
                for sd, sx_ in (("Left", ".L"), ("Right", ".R")):
                    gname = re.sub(r"\.[LR]$", sx_, name)
                    if gname not in pieces or gname not in pieces_done: continue
                    h = rig.matrix_world @ rig.data.bones[C.PREFIX + sd + "Hand"].head_local
                    f = rig.matrix_world @ rig.data.bones[C.PREFIX + sd + "ForeArm"].head_local
                    d = (h - f).normalized()
                    gp = F.getco(pieces[gname])
                    back = float(((gp - np.array(h)) @ np.array(d)).min())
                    cuff[1 if sd == "Left" else -1] = (h, d, back + cfg["beyond_cuff"])
            hem = {}
            if f"{tag}_legs_" in name:      # owner 2026-12-14 ("no ankles"): the shins only down to the cloth's hem
                pc_ = F.getco(pieces[name])
                for sx in (1, -1):
                    ps_ = pc_[sx * pc_[:, 0] > 0.03]
                    if not len(ps_): continue
                    # r17 (owner: female gypsy calves invisible): laces hanging below the hem hid the skin down to their
                    # ends; the hem is the median of the lowest cloth in 16 sectors round the leg
                    lo_ = ps_[ps_[:, 2] < float(ps_[:, 2].min()) + 0.25]; c_ = lo_[:, :2].mean(0)
                    an_ = np.arctan2(lo_[:, 1] - c_[1], lo_[:, 0] - c_[0]); sc_ = ((an_ + np.pi) / (2 * np.pi) * 16).astype(int) % 16
                    mins_ = [float(lo_[sc_ == k, 2].min()) for k in range(16) if (sc_ == k).sum() > 5]
                    # r18 (owner: f gypsy leg still missing at the hem): the HIGHEST point of the hem (the median left
                    # a strip of hidden skin under the higher back and sides); lace ends hang lower, never higher
                    hem[sx] = float(max(mins_)) + cfg.get("hem_margin", 0.012)
            for v in me.vertices:
                if hem and co[v.index].z < hem.get(1 if co[v.index].x > 0 else -1, -9):
                    continue
                if sum(gg.weight for gg in v.groups if gg.group in gi) > 0.3 and (zmax is None or co[v.index].z < zmax)                         and (cfg.get("zmin") is None or co[v.index].z > cfg["zmin"]):
                    cs = cuff.get(1 if co[v.index].x > 0 else -1)
                    if cs and (co[v.index] - cs[0]).dot(cs[1]) < cs[2]:
                        continue
                    idx.add(v.index)
        dist = cfg.get("cover_dist", 0.05)
        if dist > 0:
            # hidden = skin within `dist` of the piece that no line of sight can reach past the piece
            # (rays over the whole outward hemisphere all meet it), then the hidden patch is eroded by
            # `erode` so skin at openings (open collar, cuffs, hems) stays drawn when the cloth moves
            bvh = collider_bvh([pieces[name]])
            dirs0 = hemisphere(cfg.get("rays", 26))
            min_el = math.sin(math.radians(cfg.get("min_elevation", -10)))   # game camera looks down 30 deg
            near = []
            for i, c in enumerate(co):
                hit = bvh.find_nearest(c, dist)
                if hit[0] is not None:
                    near.append(i)
            hid = set()
            for i in near:
                c, n = co[i], nr[i]
                Rq = n.to_track_quat("Z", "Y").to_matrix()
                ds = [Rq @ d for d in dirs0]
                ds = [d for d in ds if d.z >= min_el] or ds   # sight lines from below the body never occur
                if all(bvh.ray_cast(c + n * 0.0005, d, 1.0)[0] is not None for d in ds):
                    hid.add(i)
            er = cfg.get("erode", 0.012)
            if er > 0 and hid:
                from mathutils.kdtree import KDTree
                far = [i for i in range(len(co)) if i not in hid]
                kd = KDTree(len(far))
                for k, i in enumerate(far):
                    kd.insert(co[i], k)
                kd.balance()
                hid = {i for i in hid if kd.find(co[i])[2] > er}
            idx |= hid
        g.add(list(idx), 1.0, "REPLACE")
        out[name] = len(idx)
    return out


report = {}
done = []
for name in R["order"]:
    if only and name not in only:
        continue
    cfg = R["pieces"][name]
    o = pieces[name]
    place(o, cfg)
    report[name] = {}
    if "_chest_" in name and (EXT.get("sleeves") or (C.BODY and "sleeve_fit" not in cfg)):
        # long-arm refit: a sleeve that now stops short of the glove is drawn out along the longer forearm
        # (EXT.sleeves wins; the default rim (90th percentile, torn fringes ignored) 1.2 cm past the wrist joint, over the glove cuff)
        report[name]["sleeve_reach"] = sleeve_reach(o, EXT.get("sleeves") or {"from": 0.28, "extend": ARM_EXTEND})
        print("SLEEVES", name, report[name]["sleeve_reach"])
    if "sleeve_fit" in cfg:   # r12: sleeves onto the arm, ending at the wrist, puffs drawn in
        report[name]["sleeve_fit"] = X.sleeve_fit(o, cfg["sleeve_fit"], rig, body)
        print("SLEEVE-FIT", name, report[name]["sleeve_fit"])
    if "sleeve_cuff" in cfg:   # r19: cuffs drawn in to hug the sleeve end
        report[name]["sleeve_cuff"] = X.sleeve_cuff(o, cfg["sleeve_cuff"], rig, body)
        print("SLEEVE-CUFF", name, report[name]["sleeve_cuff"])
    if "_hands_" in name and cfg.get("glove_fit", {}) is not False:   # r12: every glove fitted to the bare hand
        report[name]["glove_fit"] = X.glove_fit(o, name, cfg.get("glove_fit", {}), rig, body)
        print("GLOVE-FIT", name, report[name]["glove_fit"])
    if "fill_front" in cfg:
        report[name]["fill_front"] = X.fill_front(o, cfg["fill_front"], rig, [pieces[n] for n in cfg["fill_front"].get("over", []) if n in done])
        print("FILL-FRONT", name, report[name]["fill_front"])
    if "a_line" in cfg:   # r11 (owner 2026-12-13: male mage robe "more like a skirt, widen as shown"): the cloth
        # below the hips flares out, more toward the hem (x side to side k_x, y front/back k_y at the hem)
        al_ = cfg["a_line"]; co = getco(o)
        hz_ = float((rig.matrix_world @ rig.data.bones[C.PREFIX + "Hips"].head_local)[2]) + al_.get("top", -0.05)
        bot_ = float(co[:, 2].min()); t_ = np.clip((hz_ - co[:, 2]) / max(hz_ - bot_, 1e-3), 0.0, 1.0) ** al_.get("power", 1.0)
        cy_ = float(np.median(co[co[:, 2] < hz_][:, 1])) if (co[:, 2] < hz_).any() else 0.0
        new = co.copy(); new[:, 0] = co[:, 0] * (1 + al_.get("k_x", 0.4) * t_)
        if "bottom" in al_:     # r12 (owner: female mage robe too short): hem lowered to this height, cloth stretched
            low_ = co[:, 2] < hz_
            new[low_, 2] = hz_ - (hz_ - co[low_, 2]) * (hz_ - al_["bottom"]) / max(hz_ - bot_, 1e-3)
        new[:, 1] = cy_ + (co[:, 1] - cy_) * (1 + al_.get("k_y", 0.2) * t_)
        setco(o, new); report[name]["a_line"] = {"width_before": round(float(np.ptp(co[:, 0])), 3), "width_after": round(float(np.ptp(new[:, 0])), 3)}
        print("A-LINE", name, report[name]["a_line"])
    if "neck_wrap" in cfg:   # whimsical round 2: the necklace bent round the neck
        report[name]["neck_wrap"] = X.neck_wrap(o, cfg["neck_wrap"], rig, body)
        print("NECK-WRAP", name, report[name]["neck_wrap"])
    if "bib_squash" in cfg:   # whimsical round 4: farmer apron to a hip-level waist apron
        report[name]["bib_squash"] = X.bib_squash(o, cfg["bib_squash"], rig, body)
        print("BIB-SQUASH", name, report[name]["bib_squash"])
    if "add_tools" in cfg:    # whimsical round 4: hammer and tongs at the hip
        report[name]["add_tools"] = X.add_tools(o, cfg["add_tools"], rig, body)
        print("ADD-TOOLS", name, report[name]["add_tools"])
    if "add_rear" in cfg:     # round 9: rear leather panel (shell from the body's back surface)
        report[name]["add_rear"] = X.add_bib(o, dict(cfg["add_rear"], rear=True), rig, body)
        print("ADD-REAR", name, report[name]["add_rear"])
    for key in ("add_patch", "add_straps", "add_band"):      # round 10: patch over a hole, shoulder straps, chest band
        if key in cfg:
            report[name][key] = X.add_bib(o, dict(cfg[key], any=(key != "add_patch")), rig, body)
            print(key.upper(), name, report[name][key])
    if "add_bib" in cfg:      # whimsical round 7: bib shell over the bust
        report[name]["add_bib"] = X.add_bib(o, cfg["add_bib"], rig, body)
        print("ADD-BIB", name, report[name]["add_bib"])
    if "stretch_z" in cfg:    # whimsical round 7: apron bib up over the bust
        report[name]["stretch_z"] = X.stretch_z(o, cfg["stretch_z"], rig, body)
        print("STRETCH-Z", name, report[name]["stretch_z"])
    if "chest_out" in cfg:    # whimsical round 7: apron bib over the bust
        report[name]["chest_out"] = X.chest_out(o, cfg["chest_out"], rig, body)
        print("CHEST-OUT", name, report[name]["chest_out"])
    if "back_snug" in cfg:    # whimsical round 7: skirt back snug over the glutes
        report[name]["back_snug"] = X.back_snug(o, cfg["back_snug"], rig, body)
        print("BACK-SNUG", name, report[name]["back_snug"])
    if "add_lining" in cfg:   # whimsical round 5: closed under-skirt
        report[name]["add_lining"] = X.add_lining(o, cfg["add_lining"], rig, body)
        print("ADD-LINING", name, report[name]["add_lining"])
    if "ring_band" in cfg:   # whimsical round 4: a band round the finger under the gem
        report[name]["ring_band"] = X.ring_band(o, cfg["ring_band"], rig, body)
        print("RING-BAND", name, report[name]["ring_band"])
    if "ring_trim" in cfg:   # whimsical round 3
        report[name]["ring_trim"] = X.ring_trim(o, cfg["ring_trim"], rig, body)
        print("RING-TRIM", name, report[name]["ring_trim"])
    if "flat_heel" in cfg:   # whimsical round 2: sandal heel brought down onto the flat foot
        report[name]["flat_heel"] = X.flat_heel(o, cfg["flat_heel"], rig, body)
        print("FLAT-HEEL", name, report[name]["flat_heel"])
    if cfg.get("drop_inside", 0.035) > 0:      # 0 for rigid pieces (boots): never pushed, membranes harmless
        # head pieces: cloth 3.5 cm inside the skull is never seen (hood linings, inner wraps); kept, the push threw
        # it out as side wings (male keffiyeh 1.63 -> 1.92 wide, 2026-12-13). Body garments delete flat caps only.
        report[name]["caps_dropped"] = drop_inside(o, cfg.get("drop_inside", 0.035),
                                                   membranes_only=cfg.get("membranes", name.split("_")[1] != "head"))
    for legs_name in (cfg.get("tucks", []) if R.get("allow_tuck") else []):   # owner 2026-12-14: never tuck legwear
        # into boots (it was drawn 1.2 cm inside the skin: warped, skinny legs); the boot is fitted over it (shaft_fit)
        # trousers only (they have trouser legs, `limbs`): a robe or skirt is never tucked into boots
        if legs_name in pieces and R["pieces"].get(legs_name, {}).get("limbs"):
            report[name]["tucked_verts"] = tuck(pieces[legs_name], o, cfg.get("tuck", {}))
            pieces[legs_name].data.shape_keys.key_blocks["tucked"].value = 1.0
    if "drape" in cfg:     # a hood's scarf below the chin drawn in to the neck and shortened (owner 2026-12-12: the
        # male keffiyeh, scaled as one to fit the head, hung 54 cm wide and past the chest; his reference has it on the
        # shoulder tops, ending on the upper chest). Blended in over `blend` m so the hood above is untouched.
        dr = cfg["drape"]; co = getco(o)
        hj = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + "Head"].head_local)
        nk = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + "Neck"].head_local)
        zt = hj[2] + dr.get("below", -0.03)
        w = np.clip((zt - co[:, 2]) / dr.get("blend", 0.06), 0.0, 1.0); w = w * w * (3 - 2 * w)
        kr = 1 + (dr["k_r"] - 1) * w; kz = 1 + (dr["k_z"] - 1) * w
        new = co.copy()
        new[:, 0] = hj[0] + (co[:, 0] - hj[0]) * kr
        new[:, 1] = nk[1] + (co[:, 1] - nk[1]) * kr
        new[:, 2] = np.where(co[:, 2] < zt, zt + (co[:, 2] - zt) * kz, co[:, 2])
        setco(o, new)
        low = co[:, 2] < zt
        report[name]["drape"] = {"width_before": round(float(np.ptp(co[low, 0])), 3), "width_after": round(float(np.ptp(new[low, 0])), 3),
                                 "bottom_before": round(float(co[:, 2].min()), 3), "bottom_after": round(float(new[:, 2].min()), 3)}
        print("DRAPE", name, report[name]["drape"])
    if "narrow" in cfg:    # a band made less tall: offsets along its ring axis scaled about its middle
        nw = cfg["narrow"]; co = getco(o)
        if nw["axis"] == "ring":       # the band's own ring axis (least spread), so a turned band narrows true
            _, _, vt_ = np.linalg.svd(co - co.mean(0), full_matrices=False); ax = vt_[2]
        else:
            ax = np.array(nw["axis"], float); ax /= np.linalg.norm(ax)
        h = co @ ax; mid = float(np.median(h))
        setco(o, co - ax[None, :] * ((h - mid) * (1 - nw["k"]))[:, None])
        report[name]["narrow"] = {"height_before": round(float(np.ptp(h)), 4), "height_after": round(float(np.ptp(h)) * nw["k"], 4)}
    if "shoulder_flat" in cfg:
        report[name]["shoulder_flat"] = X.shoulder_flat(o, cfg["shoulder_flat"], rig, body)
        print("SHOULDER-FLAT", name, report[name]["shoulder_flat"])
    if "tuck_back" in cfg:
        report[name]["tuck_back"] = X.tuck_back(o, cfg["tuck_back"], rig, body)
        print("TUCK-BACK", name, report[name]["tuck_back"])
    if "pull_parts" in cfg:
        report[name]["pull_parts"] = X.pull_parts(o, cfg["pull_parts"], body)
        print("PULL-PARTS", name, report[name]["pull_parts"])
    if "hand_align" in cfg:
        report[name]["hand_align"] = hand_align(o, name, cfg["hand_align"])
        print("HAND-ALIGN", name, report[name]["hand_align"])
    if not nopush and "push" in cfg:
        cols = [body] + [pieces[c] for c in cfg["push"].get("over", [])]
        report[name].update(push(o, cols, cfg["push"]))
        print("PUSH", name, report[name])
    if "add_shorts" in cfg:   # round 14 (farmer): leather shorts under the apron, a body shell skinned like pants
        sc = cfg["add_shorts"]
        if sc.get("lift"):    # first lift the apron clear of the coming shell, so the panel stays on top at rest
            report[name]["shorts_lift"] = push(o, [body], dict(cfg.get("push", {}), clearance=sc["lift"]))
        report[name]["add_shorts"] = X.add_bib(o, dict(sc, any=True), rig, body)
        print("ADD_SHORTS", name, report[name]["add_shorts"])
    if "despike" in cfg:
        report[name]["despike"] = despike(o, cfg["despike"])
        print("DESPIKE", name, report[name]["despike"])
    if "slim" in cfg:      # hug the body: inner face `inner` off the skin, layers thinned to k (headband)
        report[name]["slim"] = slim(o, cfg["slim"])
        print("SLIM", name, report[name]["slim"])
    if "hip_hug" in cfg:   # round 11 (owner: skirts hug the hips, A-line below): slim faded out downwards
        report[name]["hip_hug"] = hip_hug(o, cfg["hip_hug"])
        print("HIP-HUG", name, report[name]["hip_hug"])
    if "drop_parts" in cfg:   # male phase 2: loose ribbon/strap parts of the witch hat
        report[name]["drop_parts"] = X.drop_parts(o, cfg["drop_parts"])
        print("DROP-PARTS", name, report[name]["drop_parts"])
    if "brim_cut" in cfg:  # round 11 (owner: no hanging ribbon on the witch hat): all below the brim plane goes
        report[name]["brim_cut"] = X.brim_cut(o, cfg["brim_cut"])
        print("BRIM-CUT", name, report[name]["brim_cut"])
    if f"{tag}_feet_" in name and cfg.get("shaft_fit", {}) is not False:
        report[name]["shaft_fit"] = shaft_fit(o, name, cfg.get("shaft_fit", {}))
        print("SHAFT-FIT", name, report[name]["shaft_fit"])
    if f"{tag}_feet_" in name and cfg.get("foot_cover", {}) is not False:
        report[name]["foot_cover"] = foot_cover(o, name, cfg.get("foot_cover", {}))
        print("FOOT-COVER", name, report[name]["foot_cover"])
    if "cuff_tuck" in cfg:
        report[name]["cuff_tuck"] = cuff_tuck(o, name, cfg["cuff_tuck"])
        print("CUFF", name, report[name]["cuff_tuck"])
    for legs_name in cfg.get("tucks", []):
        if legs_name in pieces and pieces[legs_name].data.shape_keys and "tucked" in pieces[legs_name].data.shape_keys.key_blocks:
            pieces[legs_name].data.shape_keys.key_blocks["tucked"].value = 0.0
    if "underlay" in cfg:
        report[name]["underlay"] = X.underlay(o, cfg["underlay"], rig, body)
        print("UNDERLAY", name, report[name]["underlay"])
    mn, mx = C.world_bbox([o]); report[name]["bbox"] = [C.v3(mn), C.v3(mx)]
    o.parent = None
    done.append(name)

# r11 (owner 2026-12-13: boots of different sizes and angles, one glove further out): the right piece of a pair
# is the left one mirrored (or the other way: `mirror_from` "R"), moved onto its own joint
for kind in R.get("mirror", ["feet"]):
    src_side = R.get("mirror_from", {}).get(kind, "L")
    pl = next((n for n in done if f"_{kind}_" in n and n.endswith(".L")), None)
    pr = next((n for n in done if f"_{kind}_" in n and n.endswith(".R")), None)
    if not (pl and pr):
        continue
    jn = "Foot" if kind == "feet" else "Hand"
    hl = np.array(C.bone(rig, "Left" + jn).head_local); hr = np.array(C.bone(rig, "Right" + jn).head_local)
    a_n, b_n, ha, hb = (pl, pr, hl, hr) if src_side == "L" else (pr, pl, hr, hl)
    so, do_ = pieces[a_n], pieces[b_n]
    co = getco(so).copy(); cx = (hl[0] + hr[0]) / 2
    co[:, 0] = 2 * cx - co[:, 0]; co[:, 1] += hb[1] - ha[1]; co[:, 2] += hb[2] - ha[2]
    me = so.data.copy(); me.vertices.foreach_set("co", co.ravel())
    bm_ = bmesh.new(); bm_.from_mesh(me); bmesh.ops.reverse_faces(bm_, faces=bm_.faces[:]); bm_.to_mesh(me); bm_.free()
    old = do_.data; nm_ = old.name; do_.data = me; bpy.data.meshes.remove(old); me.name = nm_
    mn, mx = C.world_bbox([do_]); report[b_n]["bbox"] = [C.v3(mn), C.v3(mx)]; report[b_n]["mirrored_from"] = a_n
    print("MIRROR", b_n, "<-", a_n)

def move_islands(src, dst, below):
    """r16 (owner 2026-12-14, male leather: the helmet's shoulder collar belongs to the chest piece): the mesh islands
    of `src` whose middle is more than `below` m under the Head joint are moved, where they were fitted, into `dst`."""
    hz = (rig.matrix_world @ rig.data.bones[C.PREFIX + "Head"].head_local).z
    bm = bmesh.new(); bm.from_mesh(src.data); bm.verts.ensure_lookup_table()
    Mw = src.matrix_world; seen = set(); take = set()
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            x = st.pop(); comp.append(x)
            for e in x.link_edges:
                w = e.other_vert(x)
                if w.index not in seen: seen.add(w.index); st.append(w)
        if np.mean([(Mw @ x.co).z for x in comp]) < hz - below:
            take.update(x.index for x in comp)
    part = src.copy(); part.data = src.data.copy(); bpy.context.scene.collection.objects.link(part)
    for ob, keep in ((src, False), (part, True)):
        b2 = bmesh.new(); b2.from_mesh(ob.data); b2.verts.ensure_lookup_table()
        bmesh.ops.delete(b2, geom=[v for v in b2.verts if (v.index in take) != keep], context="VERTS")
        b2.to_mesh(ob.data); b2.free(); ob.data.update()
    bm.free()
    n = len(part.data.vertices)
    with bpy.context.temp_override(active_object=dst, object=dst, selected_objects=[dst, part], selected_editable_objects=[dst, part]):
        bpy.ops.object.join()
    return {"moved_verts": n, "left_verts": len(src.data.vertices)}


def cut_below(o, above):
    """r18 (owner 2026-12-14: tailor, fancy, fancy2 and male desert trousers "shouldn't cover feet"): the trousers end
    `above` m over each ankle joint; everything lower (the sock-like feet the source modelled) is deleted."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); Mw = o.matrix_world
    az = {s: (rig.matrix_world @ rig.data.bones[C.PREFIX + b].head_local).z for s, b in ((1, "LeftFoot"), (-1, "RightFoot"))}
    gone = [v for v in bm.verts if (Mw @ v.co).z < az[1 if (Mw @ v.co).x > 0 else -1] + above]
    bmesh.ops.delete(bm, geom=gone, context="VERTS")
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return {"deleted_verts": len(gone), "left_verts": len(o.data.vertices)}


for cn_, ab_ in R.get("cut_below", {}).items():
    if cn_ in pieces:
        report.setdefault(cn_, {})["cut_below"] = cut_below(pieces[cn_], ab_)
        print("CUT-BELOW", cn_, ab_, report[cn_]["cut_below"])

def trim_box(o, boxes):
    """Cloth trimmed to a clean edge (r19 male blacksmith apron back, chainmail hems): each box is world [x0,x1,y0,y1,z0,z1]
    (null = open); vertices inside are deleted. `keep_above`: loose islands reaching higher than this m are left alone
    (straps). Only pieces that name `trim_box` in their rules are touched."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); Mw = o.matrix_world
    seen = set(); isl = {}; size = {}
    for v0 in bm.verts:
        if v0.index in seen: continue
        st = [v0]; seen.add(v0.index); comp = []
        while st:
            x = st.pop(); comp.append(x)
            for e in x.link_edges:
                w = e.other_vert(x)
                if w.index not in seen: seen.add(w.index); st.append(w)
        zmax = max((Mw @ v.co).z for v in comp)
        for v in comp: isl[v.index] = zmax; size[v.index] = len(comp)
    gone = set()
    for b_ in boxes:
        lo = [-1e9 if b_["box"][i] is None else b_["box"][i] for i in (0, 2, 4)]
        hi = [1e9 if b_["box"][i] is None else b_["box"][i] for i in (1, 3, 5)]
        ka = b_.get("keep_above"); sm = b_.get("small"); bg = b_.get("big")      # `small`/`big`: only loose islands under / over this many verts
        for v in bm.verts:
            w = Mw @ v.co
            if lo[0] <= w.x <= hi[0] and lo[1] <= w.y <= hi[1] and lo[2] <= w.z <= hi[2] and not (ka is not None and isl[v.index] > ka) and not (sm is not None and size[v.index] >= sm) and not (bg is not None and size[v.index] < bg):
                gone.add(v)
    bmesh.ops.delete(bm, geom=list(gone), context="VERTS")
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return {"deleted_verts": len(gone), "left_verts": len(o.data.vertices)}


def squash(o, ops):
    """r19 (male tailor coat: back and shoulder yoke stand 8-10 cm off the body and balloon when the torso leans):
    each op pulls the cloth beyond `to` on axis x/y/z (0/1/2) back towards it, keeping `k` of the excess, weighted by
    a smoothstep of `ramp` [axis, lo, hi] (world) and limited to `absx` columns >= `x_min`. Only named pieces."""
    co = F.getco(o).copy(); Mw = np.array(o.matrix_world)
    w4 = (co @ Mw[:3, :3].T) + Mw[:3, 3]
    for op in ops:
        ax = op["axis"]; c = w4[:, ax]; ex = c - op["to"]
        w = np.ones(len(c))
        if op.get("ramp"):
            ra, lo, hi = op["ramp"]; w = np.clip((w4[:, ra] - lo) / (hi - lo), 0, 1); w = w * w * (3 - 2 * w)
        if op.get("x_min") is not None:
            w = w * np.clip((np.abs(w4[:, 0]) - op["x_min"]) / 0.02, 0, 1)
        m = ex > 0
        if op.get("z_max") is not None: m = m & (w4[:, 2] < op["z_max"])      # leave anything higher alone (straps)
        if op.get("y_min") is not None: m = m & (w4[:, 1] > op["y_min"])
        w4[m, ax] -= ex[m] * (1 - op["k"]) * w[m]
    co2 = (w4 - Mw[:3, 3]) @ np.linalg.inv(Mw[:3, :3]).T
    F.setco(o, co2)
    return {"ops": len(ops)}


def smooth_box(o, ops):
    """r19: Laplacian smoothing of the vertices inside world boxes [x0,x1,y0,y1,z0,z1] (null = open; `absx` mirrors the x range),
    `iters` times at weight `lam`, only along edges (loose islands stay apart). For crumpled cloth (tailor coat shoulders)."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); Mw = o.matrix_world; Mi = Mw.inverted()
    n = 0
    for op in ops:
        b_ = op["box"]; lo = [-1e9 if b_[i] is None else b_[i] for i in (0, 2, 4)]; hi = [1e9 if b_[i] is None else b_[i] for i in (1, 3, 5)]
        sel = []
        for v in bm.verts:
            w = Mw @ v.co; x = abs(w.x) if op.get("absx") else w.x
            if lo[0] <= x <= hi[0] and lo[1] <= w.y <= hi[1] and lo[2] <= w.z <= hi[2]: sel.append(v)
        for _ in range(op.get("iters", 6)):
            new = {}
            for v in sel:
                nb = [e.other_vert(v).co for e in v.link_edges]
                if nb: new[v] = v.co.lerp(sum(nb, v.co * 0) / len(nb), op.get("lam", 0.6))
            for v, c in new.items(): v.co = c
        n += len(sel)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return {"smoothed_verts": n}


for cn_, so_ in R.get("smooth_box", {}).items():
    if cn_ in pieces:
        report.setdefault(cn_, {})["smooth_box"] = smooth_box(pieces[cn_], so_)
        if so_[0].get("push") is not None:      # smoothing can sink cloth into the skin: out again
            report[cn_]["smooth_push"] = push(pieces[cn_], [body], {"clearance": so_[0]["push"]})
        print("SMOOTH-BOX", cn_, report[cn_]["smooth_box"])

def mirror_patch(o, ops):
    """r19 (chainmail skirt left front shredded, the right one clean): the faces wholly inside world box `src` [x0,x1,y0,y1,z0,z1]
    are copied to the mirrored box (x -> -x, faces turned over, UVs kept) after everything inside the mirrored box is deleted."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); Mw = o.matrix_world; Mi = Mw.inverted()
    rep = []
    for op in ops:
        x0, x1, y0, y1, z0, z1 = op["src"]
        inb = lambda w, a, b: a <= w.x <= b and y0 <= w.y <= y1 and z0 <= w.z <= z1
        bm.faces.ensure_lookup_table()
        src = [f for f in bm.faces if all(inb(Mw @ v.co, x0, x1) for v in f.verts)]
        gone = [v for v in bm.verts if inb(Mw @ v.co, -x1, -x0)]
        bmesh.ops.delete(bm, geom=gone, context="VERTS")
        src = [f for f in src if f.is_valid]
        res = bmesh.ops.duplicate(bm, geom=src)
        nv = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
        nf = [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace)]
        for v in nv:
            w = Mw @ v.co; w.x = -w.x; v.co = Mi @ w
        bmesh.ops.reverse_faces(bm, faces=nf)
        rep.append({"copied_faces": len(nf), "deleted_verts": len(gone)})
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return rep


for cn_, so_ in R.get("mirror_patch", {}).items():
    if cn_ in pieces:
        report.setdefault(cn_, {})["mirror_patch"] = mirror_patch(pieces[cn_], so_)
        print("MIRROR-PATCH", cn_, report[cn_]["mirror_patch"])

def wrap_body(o, body_o, cfg):
    """r19 (male tailor coat: yoke and upper back stand 8-10 cm off the body and balloon in motion): cloth with z above `z0`,
    y above `y0` (world, back side) and |x| under `x_max` is drawn towards the body skin until it lies `clearance` m
    off it (never inside it), faded in over `blend` m in z, y and x. Cloth already nearer than that stays."""
    bm = bmesh.new(); bm.from_mesh(body_o.data); bm.transform(body_o.matrix_world); bvh = BVHTree.FromBMesh(bm); bm.free()
    co = F.getco(o).copy(); Mw = np.array(o.matrix_world); w4 = co @ Mw[:3, :3].T + Mw[:3, 3]
    sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    bl = cfg.get("blend", 0.08); clr = cfg.get("clearance", 0.013)
    w = sm((w4[:, 2] - cfg["z0"]) / bl) * sm((w4[:, 1] - cfg["y0"]) / bl) * sm((cfg["x_max"] - np.abs(w4[:, 0])) / bl)
    if cfg.get("z1") is not None: w = w * sm((cfg["z1"] - w4[:, 2]) / bl)        # not the collar / neck zone
    if cfg.get("x_min") is not None: w = w * sm((np.abs(w4[:, 0]) - cfg["x_min"]) / bl)
    for kb in cfg.get("keep", []):      # [x0, x1, z0, z1, blend]: leave the cloth where it is (no wrap) inside this box
        kk = kb[4]; ins = sm((w4[:, 0].__abs__() - kb[0] + kk) / kk) * sm((kb[1] - np.abs(w4[:, 0]) + kk) / kk) * sm((w4[:, 2] - kb[2] + kk) / kk) * sm((kb[3] - w4[:, 2] + kk) / kk)
        w = w * (1 - ins)
    n = 0; mx = 0.0
    for i in np.where(w > 0.01)[0]:
        loc, nrm, _, d = bvh.find_nearest(Vector(w4[i].tolist()))
        if loc is None or d <= clr: continue
        tgt = np.array(loc) + np.array(nrm) * clr
        w4[i] += (tgt - w4[i]) * w[i] * cfg.get("k", 1.0); n += 1; mx = max(mx, d)
    F.setco(o, (w4 - Mw[:3, 3]) @ np.linalg.inv(Mw[:3, :3]).T)
    return {"moved": n, "max_gap_cm": round(mx * 100, 1)}


for cn_, so_ in R.get("wrap_body", {}).items():
    if cn_ in pieces:
        report.setdefault(cn_, {})["wrap_body"] = wrap_body(pieces[cn_], body, so_)
        print("WRAP-BODY", cn_, report[cn_]["wrap_body"])


def wrap_shift(o, body_o, cfg):
    """redo (male tailor coat, 2026-12-15): draw the whole coat in a zone towards the body WITHOUT collapsing its layers.
    wrap_body sent every vertex to its own nearest skin point, so stacked layers (outer cloth, facing, lining) landed on one
    surface and tore. Here the gap of the INNERMOST layer per (x, z) cell (`cell` m) is measured, the excess over
    `clearance` is smoothed over the cells (`smooth` passes) and every vertex of that column moves by it along the smoothed
    direction to the skin, faded in over `blend`. Layers keep their separation, the surface stays smooth.
    cfg: z0 z1 y0 x_max x_min blend clearance cell smooth max_shift k"""
    bm = bmesh.new(); bm.from_mesh(body_o.data); bm.transform(body_o.matrix_world); bvh = BVHTree.FromBMesh(bm); bm.free()
    co = F.getco(o).copy(); Mw = np.array(o.matrix_world); w4 = co @ Mw[:3, :3].T + Mw[:3, 3]
    sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    bl = cfg.get("blend", 0.08); clr = cfg.get("clearance", 0.015); cell = cfg.get("cell", 0.03)
    w = sm((w4[:, 2] - cfg["z0"]) / bl) * sm((w4[:, 1] - cfg["y0"]) / bl) * sm((cfg["x_max"] - np.abs(w4[:, 0])) / bl)
    if cfg.get("z1") is not None: w = w * sm((cfg["z1"] - w4[:, 2]) / bl)
    if cfg.get("x_min") is not None: w = w * sm((np.abs(w4[:, 0]) - cfg["x_min"]) / bl)
    idx = np.where(w > 0.01)[0]
    if not len(idx): return {"moved": 0}
    xs0 = -cfg["x_max"] - bl; zs0 = cfg["z0"] - bl
    nx = int((2 * (cfg["x_max"] + bl)) / cell) + 2; nz = int((cfg.get("z1", 2.0) + bl - zs0) / cell) + 2
    gap = np.full((nx, nz), np.inf); dirs = np.zeros((nx, nz, 3))
    for i in idx:
        loc, nrm, _, d = bvh.find_nearest(Vector(w4[i].tolist()))
        if loc is None: continue
        ix = int((w4[i, 0] - xs0) / cell); iz = int((w4[i, 2] - zs0) / cell)
        if 0 <= ix < nx and 0 <= iz < nz and d < gap[ix, iz]:
            gap[ix, iz] = d; v = np.array(loc) - w4[i]; dirs[ix, iz] = v / max(1e-9, np.linalg.norm(v))
    sh = np.where(np.isfinite(gap), np.maximum(0.0, gap - clr), 0.0); have = np.isfinite(gap).astype(float)
    def blur(a, m):
        k = np.zeros_like(a); c = np.zeros_like(m)
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                k += np.roll(np.roll(a * (m[..., None] if a.ndim == 3 else m), dx, 0), dz, 1)
                c += np.roll(np.roll(m, dx, 0), dz, 1)
        return k / np.maximum(c[..., None] if a.ndim == 3 else c, 1e-9), (c > 0).astype(float)
    for _ in range(int(cfg.get("smooth", 3))):
        sh2, h2 = blur(sh, have); dirs2, _ = blur(dirs, have)
        sh = np.where(have > 0, 0.5 * sh + 0.5 * sh2, sh2); dirs = np.where(have[..., None] > 0, 0.5 * dirs + 0.5 * dirs2, dirs2)
        have = np.maximum(have, h2)
    mx_ = cfg.get("max_shift", 0.1); n = 0
    for i in idx:
        fx = (w4[i, 0] - xs0) / cell - 0.5; fz = (w4[i, 2] - zs0) / cell - 0.5
        ix = int(np.clip(np.floor(fx), 0, nx - 2)); iz = int(np.clip(np.floor(fz), 0, nz - 2)); tx = np.clip(fx - ix, 0, 1); tz = np.clip(fz - iz, 0, 1)
        W = np.array([(1 - tx) * (1 - tz), tx * (1 - tz), (1 - tx) * tz, tx * tz]); cs = [(ix, iz), (ix + 1, iz), (ix, iz + 1), (ix + 1, iz + 1)]
        s = sum(W[j] * sh[c] for j, c in enumerate(cs)); dv = sum(W[j] * dirs[c] for j, c in enumerate(cs)); nn = np.linalg.norm(dv)
        if nn < 1e-6 or s <= 0: continue
        w4[i] += dv / nn * min(s, mx_) * w[i] * cfg.get("k", 1.0); n += 1
    F.setco(o, (w4 - Mw[:3, 3]) @ np.linalg.inv(Mw[:3, :3]).T)
    return {"moved": n, "max_shift_cm": round(float(sh.max()) * 100, 1)}


for cn_, so_ in R.get("wrap_shift", {}).items():
    if cn_ in pieces:
        report.setdefault(cn_, {})["wrap_shift"] = wrap_shift(pieces[cn_], body, so_)
        print("WRAP-SHIFT", cn_, report[cn_]["wrap_shift"])

for cn_, so_ in R.get("squash", {}).items():
    if cn_ in pieces:
        report.setdefault(cn_, {})["squash"] = squash(pieces[cn_], so_)
        print("SQUASH", cn_, report[cn_]["squash"])

for cn_, bx_ in R.get("trim_box", {}).items():
    if cn_ in pieces:
        report.setdefault(cn_, {})["trim_box"] = trim_box(pieces[cn_], bx_)
        print("TRIM-BOX", cn_, report[cn_]["trim_box"])

for mv_ in R.get("move_islands", []):
    if mv_["from"] in pieces and mv_["to"] in pieces:
        report.setdefault(mv_["to"], {})["moved_in"] = move_islands(pieces[mv_["from"]], pieces[mv_["to"]], mv_.get("below", 0.04))
        print("MOVE-ISLANDS", mv_, report[mv_["to"]]["moved_in"])

report["_covers"] = covers(done)
print("COVERS", report["_covers"])
# preview state: every piece worn, so legwear is tucked when tall boots are on
for name in done:
    for legs_name in R["pieces"][name].get("tucks", []):
        if legs_name in pieces and pieces[legs_name].data.shape_keys and "tucked" in pieces[legs_name].data.shape_keys.key_blocks:
            pieces[legs_name].data.shape_keys.key_blocks["tucked"].value = 1.0
worn = body.vertex_groups.get("hide.worn") or body.vertex_groups.new(name="hide.worn")
for name in done:
    g = body.vertex_groups["hide." + name]
    worn.add([v.index for v in body.data.vertices if any(x.group == g.index for x in v.groups)], 1.0, "REPLACE")
mask = body.modifiers.get("worn_mask") or body.modifiers.new("worn_mask", "MASK")
mask.vertex_group = "hide.worn"; mask.invert_vertex_group = True

C.save_json(P["working"] + f"/outfit_{outfit}_fit.json", report)
for nm, o in pieces.items():
    if only and nm not in only:
        o.hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=P["working"] + f"/outfit_{outfit}_fit.blend", compress=True)

# ---- previews
C.setup_preview(res=(560, 900))
mn, mx = C.world_bbox([body]); h = mx.z - mn.z; tgt = Vector((0, 0.03, mn.z + h / 2))
for v in ("front", "left", "back", "iso"):
    C.shoot(f"{P['working']}/preview/fit_{outfit}_{v}.png", tgt, C.VIEWS[v], h * 1.12)
print("FIT OK")
