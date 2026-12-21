"""Head-piece size gate: is a hat / hood / helmet / tiara the right size for the head it sits on?

blender -b --factory-startup --python tools/blender/char_pipeline/head_gate.py -- <sex> [outfit ...] [--shots=<dir>]

For every outfit with a head piece (rest pose of outfit_<o>_rigged.blend):
  rays go out from the scalp (body above the Head joint, the face left out) along the skin normal; the ones that hit
  the head piece give the gap between skull and the inside of the piece.
  - gap_med / gap_p90: a fitted hood or helmet sits close (hair needs ~1.5-2 cm); a piece far too big shows a gap of
    many cm all round (the male desert hood, owner 2026-12-12: "way too big").
  - wide: the piece's width (x) against the head's width at ear height, measured below the brim line only where it
    wraps the head (a brim may be wide).
FAIL when gap_med > GAP_MED or gap_p90 > GAP_P90 or wide > WIDE.  Prints HEADGATE <sex> <outfit> PASS/FAIL ...
--shots: also a front + side head close-up per outfit (<dir>/<sex>_<outfit>_head_{front,left}.png).
Writes <working>/head_gate.json. Read-only on the blends.
"""
import bpy, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

GAP_MED, GAP_P90, WIDE = 0.035, 0.10, 1.7     # set against the owner-judged heads of 2026-12-12
TOP = 0.12      # piece top above the skull top. Second-agent review 2026-12-12: hoods at 1.9-2x the head
                # width and a beret 15 cm tall passed the old WIDE 2.2 (measured at ear height only)

a = C.args(); sex = a[0]; tag = sex[0]; P = C.paths(sex)
opt = {k: v for k, v in (x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)}
outfits = [x for x in a[1:] if not x.startswith("--")]
if not outfits:
    import glob, re
    outfits = sorted(re.findall(r"outfit_(\w+)_rigged\.blend$", f)[0] for f in glob.glob(P["working"] + "/outfit_*_rigged.blend"))
shots = opt.get("shots")
res = {}
for outfit in outfits:
    bpy.ops.wm.open_mainfile(filepath=P["working"] + f"/outfit_{outfit}_rigged.blend")
    rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
    rig.data.pose_position = "REST"
    heads = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(f"{tag}_head_")]
    if not heads: continue
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    hz = (rig.matrix_world @ rig.pose.bones[C.PREFIX + "Head"].head).z
    # the head piece (evaluated, world)
    vs, fs = [], []
    for h in heads:
        e = h.evaluated_get(dg); me = e.to_mesh(); n0 = len(vs)
        vs += [h.matrix_world @ v.co for v in me.vertices]; fs += [tuple(n0 + i for i in p.vertices) for p in me.polygons]
        e.to_mesh_clear()
    T = BVHTree.FromPolygons(vs, fs); HV = np.array([v[:] for v in vs])
    e = body.evaluated_get(dg); me = e.to_mesh(); mw = body.matrix_world; nm = mw.to_3x3()
    sc = [(mw @ v.co, (nm @ v.normal).normalized()) for v in me.vertices if (mw @ v.co).z > hz + 0.03]
    e.to_mesh_clear()
    sc = [(p, n) for p, n in sc if n.y > -0.45]                  # the face (character faces -Y) is not covered
    BP = np.array([p[:] for p, _ in sc])
    gaps = []
    for p, n in sc[::3]:
        hit = T.ray_cast(p + n * 0.001, n, 0.30)
        if hit[0] is not None: gaps.append(hit[3])
    gaps = np.array(gaps) if gaps else np.array([0.0])
    cov = len(gaps) / max(1, len(sc[::3]))
    # widest 4 cm slice of the piece from ear height up (below it gorgets and hood drapes are meant to be wide)
    hw, pw = 0.15, 0.0
    for z_ in np.arange(hz + 0.06, HV[:, 2].max() + 0.02, 0.02):
        bb = BP[np.abs(BP[:, 2] - z_) < 0.02]; hb = HV[np.abs(HV[:, 2] - z_) < 0.02]
        if len(bb) > 5: hw = max(hw, float(np.ptp(bb[:, 0])))
        if len(hb) > 5: pw = max(pw, float(np.ptp(hb[:, 0])))
    wide = pw / hw
    r = {"pieces": [h.name for h in heads], "coverage": round(cov, 2), "gap_med": round(float(np.median(gaps)), 4),
         "gap_p90": round(float(np.percentile(gaps, 90)), 4), "wide": round(float(wide), 2),
         "top": round(float(HV[:, 2].max() - BP[:, 2].max()), 3)}
    small = cov < 0.15          # a circlet / tiara: few rays hit; judged by width only
    if cov < 0.3 and r["top"] > 0.20: r["floating"] = True      # sits far above the head (male gypsy turban)
    # off the skull altogether (female desert wrap 2026-12-12: moved in front of the face, coverage 0.01, passed as
    # a "tiara"): the piece's nearest point more than 2 cm from the scalp
    near = min(float(np.min(np.linalg.norm(BP[::5] - hv, axis=1))) for hv in HV[:: max(1, len(HV) // 400)])
    r["off_skull"] = round(near, 3)
    if near > 0.02: r["floating"] = True
    # whimsical round 2 (owner 2026-12-15: the hat must cover the crown, "the hat gate may be relaxed for hats"): an outfit's
    # fit_rules entry may carry "head_gate": {"wide": .., "gap_med": .., "gap_p90": ..} for a brimmed hat; its verdict then
    # names the relaxed limits (r["relaxed"]); every other outfit keeps the limits above
    rel = json.load(open(os.path.join(os.path.dirname(__file__), "fit_rules.json"))).get(f"{tag}_{outfit}", {}).get("head_gate", {})
    if rel: r["relaxed"] = rel
    W_, GM_, G9_ = rel.get("wide", WIDE), rel.get("gap_med", GAP_MED), rel.get("gap_p90", GAP_P90)
    bad = r.get("floating", False) or (r["wide"] > W_) or (r["top"] > rel.get("top", TOP)) or (not small and (r["gap_med"] > GM_ or r["gap_p90"] > G9_))
    r["verdict"] = "FAIL" if bad else "PASS"
    res[outfit] = r
    print("HEADGATE", sex, outfit, r["verdict"], json.dumps(r), flush=True)
    if shots:
        os.makedirs(shots, exist_ok=True)
        C.setup_preview(res=(420, 480), engine="EEVEE" if False else "WORKBENCH", color="TEXTURE")
        tgt = Vector((0, float(BP[:, 1].mean()), hz + 0.08))
        for o in bpy.data.objects:
            if o.type == "MESH" and o.parent == rig and o not in heads and o != body and not o.name.startswith(f"{tag}_chest"):
                o.hide_render = True
        for vn in ("front", "left"):
            C.shoot(f"{shots}/{sex}_{outfit}_head_{vn}.png", tgt, C.VIEWS[vn], 0.85)
C.save_json(P["working"] + "/head_gate.json", {**(json.load(open(P["working"] + "/head_gate.json")) if os.path.exists(P["working"] + "/head_gate.json") else {}), **res})
