"""QA numbers for fitted outfits (owner 2026-12-13 r12: notes came back unfixed because fixes were judged by eye).

blender -b --python tools/blender/char_pipeline/qa_measure.py -- <sex> <outfit> [<outfit> ...]

Reads working/outfit_<outfit>_fit.blend (rest pose). Prints one QA line per check and writes
working/outfit_<outfit>_qa.json. Every check has a PASS/FAIL rule:
  GLOVE  thumb side (glove's widest side next to the wrist on the body thumb's side), finger cover (glove reaches
         past the body's fingertips), on its own hand (.L on +x)
  BOOT   boot centred under the leg side to side (|dx| <= 1.2 cm at 6-14 cm above the ankle joint)
  SLEEVE per arm at 25/50/75/90 % shoulder->wrist: arm skin below the sleeve's lowest point (gap_below > 0.8 cm =
         floating), sleeve end vs the wrist (cm past the wrist; > +3 cm covers the hand)
  BELT   waist piece middle height vs the Hips joint (cm)
  HEAD   head piece width / depth vs the skull, its centre offset x (cm) from the head's middle
"""
import bpy, sys, os, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
import fit_outfit_lib as F

a = C.args(); sex = a[0]; outfits = a[1:]
tag = sex[0]; P = C.paths(sex)


def jw(rig, name):
    return np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + name].head_local)


def group_verts(body, names, thr=0.3):
    gi = {body.vertex_groups[C.PREFIX + n].index for n in names if C.PREFIX + n in body.vertex_groups}
    out = []
    for v in body.data.vertices:
        if sum(g.weight for g in v.groups if g.group in gi) > thr:
            out.append(v.index)
    return np.array(out, int)


def hand_frame(rig, side):
    h = jw(rig, side + "Hand"); f = jw(rig, side + "ForeArm")
    d = (h - f) / np.linalg.norm(h - f)
    e1 = np.cross([0, 0, 1.0], d); e1 /= np.linalg.norm(e1)     # horizontal, across the hand
    # sign so that +e1 = forward (-Y, the way the body faces)
    if e1[1] > 0: e1 = -e1
    return h, d, e1


def glove_checks(rig, body, bco, pieces):
    out = {}
    fingers = ["Hand"] + [f"Hand{f}{i}" for f in ("Thumb", "Index", "Middle", "Ring", "Pinky") for i in range(1, 5)]
    for name, o in pieces.items():
        if "_hands_" not in name: continue
        co = F.getco(o)
        side = "Left" if co[:, 0].mean() > 0 else "Right"
        h, d, e1 = hand_frame(rig, side)
        bi = group_verts(body, [side + n for n in fingers])
        bh = bco[bi]; bs = (bh - h) @ d; bh = bh[bs > -0.005]; bs = bs[bs > -0.005]
        gs = (co - h) @ d
        # thumb: the body's thumb bone if any, else the hand skin's widest side next to the wrist
        tb = C.PREFIX + side + "HandThumb2"
        if tb in rig.data.bones:
            thumb_body = float((jw(rig, side + "HandThumb2") - h) @ e1)
        else:
            nb = bh[(bs > 0.02) & (bs < 0.06)] - h; e = nb @ e1
            thumb_body = float(np.percentile(e, 99) + np.percentile(e, 1))
        ng = co[(gs > 0.02) & (gs < 0.06)] - h; eg = ng @ e1
        thumb_glove = float(np.percentile(eg, 99) + np.percentile(eg, 1)) if len(eg) > 20 else 0.0
        tip_body = float(np.percentile(bs, 99.5)); tip_glove = float(np.percentile(gs, 99.5))
        own = (name.endswith(".L") and side == "Left") or (name.endswith(".R") and side == "Right")
        thumb_ok = (thumb_body > 0) == (thumb_glove > 0)
        cover = tip_glove - tip_body
        out[name] = {"side": side, "own_hand": own, "thumb_body_cm": round(thumb_body * 100, 1),
                     "thumb_glove_cm": round(thumb_glove * 100, 1), "thumb_ok": thumb_ok,
                     "tip_past_fingers_cm": round(cover * 100, 1), "covers_fingers": cover > -0.005}
        print("QA GLOVE", name, side, "THUMB", "PASS" if thumb_ok else "FAIL", "(body %+.1f glove %+.1f cm fwd)" % (
            thumb_body * 100, thumb_glove * 100), "FINGERS", "PASS" if cover > -0.005 else "FAIL",
            "(glove tip %+.1f cm past fingertips)" % (cover * 100), "" if own else "WRONG-SIDE-NAME")
    return out


def boot_checks(rig, bco, pieces):
    out = {}
    for name, o in pieces.items():
        if "_feet_" not in name: continue
        co = F.getco(o); sg = 1 if co[:, 0].mean() > 0 else -1
        an = jw(rig, ("Left" if sg > 0 else "Right") + "Foot")
        z0, z1 = an[2] + 0.06, an[2] + 0.14
        leg = bco[(sg * bco[:, 0] > 0.03) & (bco[:, 2] > z0) & (bco[:, 2] < z1)]
        bt = co[(co[:, 2] > z0) & (co[:, 2] < z1)]
        if len(leg) < 10 or len(bt) < 10: continue
        lc = (leg.min(0) + leg.max(0)) / 2; bc = (bt.min(0) + bt.max(0)) / 2
        dx = float(sg * (bc[0] - lc[0]))        # + = boot further OUT than the leg
        dy = float(bc[1] - lc[1])
        wr = float(np.ptp(bt[:, 0]) / max(np.ptp(leg[:, 0]), 1e-3))
        ok = abs(dx) <= 0.012
        out[name] = {"dx_out_cm": round(dx * 100, 1), "dy_back_cm": round(dy * 100, 1), "width_ratio": round(wr, 2), "centred": ok}
        print("QA BOOT", name, "CENTRE", "PASS" if ok else "FAIL", "(boot %+.1f cm %s of the leg, %+.1f cm back, %.2fx leg width)" % (
            abs(dx) * 100, "outside" if dx > 0 else "inside", dy * 100, wr))
    return out


def sleeve_checks(rig, bco, pieces):
    out = {}
    for name, o in pieces.items():
        if "_chest_" not in name: continue
        co = F.getco(o); rep = {}
        for side, sg in (("Left", 1), ("Right", -1)):
            sh = jw(rig, side + "Arm"); hd = jw(rig, side + "Hand")
            L = float(np.linalg.norm(hd - sh)); d = (hd - sh) / L
            def local(p):
                s = (p - sh) @ d; r = (p - sh) - np.outer(s, d); return s, r
            bs, br = local(bco); cs, cr = local(co)
            barm = (sg * bco[:, 0] > abs(sh[0]) - 0.02) & (np.linalg.norm(br, axis=1) < 0.09)
            carm = (sg * co[:, 0] > abs(sh[0]) - 0.02) & (np.linalg.norm(cr, axis=1) < 0.16)
            rows = {}
            for fr in (0.25, 0.5, 0.75, 0.9):
                sv = fr * L
                mb = barm & (np.abs(bs - sv) < 0.01); mc = carm & (np.abs(cs - sv) < 0.01)
                if mb.sum() < 5: continue
                if mc.sum() < 5:
                    rows[f"{int(fr*100)}%"] = "bare"; continue
                bz = br[mb][:, 2]; cz = cr[mc][:, 2]
                rows[f"{int(fr*100)}%"] = {"gap_below_cm": round(float(cz.min() - bz.min()) * 100, 1),
                                           "top_above_cm": round(float(cz.max() - bz.max()) * 100, 1)}
            end = float(np.percentile(cs[carm], 99.5)) if carm.sum() > 50 else 0.0
            past = end - L
            floating = [k for k, v in rows.items() if isinstance(v, dict) and v["gap_below_cm"] > 0.8]
            rep[side] = {"rows": rows, "end_past_wrist_cm": round(past * 100, 1), "floating_at": floating}
            print("QA SLEEVE", name, side, "ON-ARM", "FAIL" if floating else "PASS", rows, "end %+.1f cm past wrist" % (past * 100))
        out[name] = rep
    return out


def belt_checks(rig, pieces):
    out = {}
    hz = float(jw(rig, "Hips")[2])
    for name, o in pieces.items():
        if "_waist_" not in name: continue
        co = F.getco(o)
        zm = float(np.median(co[:, 2])); w = float(np.ptp(co[:, 0])); dpt = float(np.ptp(co[:, 1]))
        out[name] = {"mid_above_hips_cm": round((zm - hz) * 100, 1), "width_cm": round(w * 100, 1), "depth_cm": round(dpt * 100, 1)}
        print("QA BELT", name, out[name])
    return out


def head_checks(rig, bco, pieces):
    out = {}
    hj = jw(rig, "Head")
    sk = bco[bco[:, 2] > hj[2] + 0.02]
    if len(sk) < 50: return out
    skc = (sk.min(0) + sk.max(0)) / 2; skw, skd = np.ptp(sk[:, 0]), np.ptp(sk[:, 1])
    for name, o in pieces.items():
        if "_head_" not in name: continue
        co = F.getco(o); hc = co[co[:, 2] > hj[2] + 0.02]
        if len(hc) < 20: continue
        c = (hc.min(0) + hc.max(0)) / 2
        out[name] = {"width_x_skull": round(float(np.ptp(hc[:, 0]) / skw), 2), "depth_x_skull": round(float(np.ptp(hc[:, 1]) / skd), 2),
                     "centre_dx_cm": round(float(c[0] - skc[0]) * 100, 1), "centre_dy_cm": round(float(c[1] - skc[1]) * 100, 1),
                     "top_above_skull_cm": round(float(hc[:, 2].max() - sk[:, 2].max()) * 100, 1),
                     "back_behind_skull_cm": round(float(hc[:, 1].max() - sk[:, 1].max()) * 100, 1)}
        print("QA HEAD", name, out[name])
    return out


for outfit in outfits:
    bpy.ops.wm.open_mainfile(filepath=P["working"] + f"/outfit_{outfit}_fit.blend")
    rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
    C.rest(rig)
    bco = F.getco(body)
    pieces = {o.name: o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(f"{tag}_")}
    print("QA OUTFIT", sex, outfit)
    res = {"gloves": glove_checks(rig, body, bco, pieces), "boots": boot_checks(rig, bco, pieces),
           "sleeves": sleeve_checks(rig, bco, pieces), "belts": belt_checks(rig, pieces), "heads": head_checks(rig, bco, pieces)}
    C.save_json(P["working"] + f"/outfit_{outfit}_qa.json", res)
print("QA DONE")
