"""Quality gate for the head raise (head sprite, phase 1): every clip named in char_pipeline/head_rules.json is read
frame by frame (Pose.from_frame), its face raised by Pose.nod (the rule's `up`, or up to its `floor`), and audited
against the unraised clip: PASS when the raise adds no violation (the clips' own faults are reported, not new).

blender -b --factory-startup --python tools/blender/meshy_anim/head_up_audit.py -- <female|male>
"""
import bpy, sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import rigkit as rk
sex = sys.argv[sys.argv.index('--') + 1]
GLB = {"female": "A:/IdleRealm/reference_art/characters/Meshy/Outputs/Female Hero/Rigged Female with Animations.glb",
       "male": "A:/IdleRealm/reference_art/characters/Meshy/Outputs/Male Hero/Rigged Male with Animations.glb"}[sex]
import bodies
GLB = bodies.resolve(GLB)
W = f"A:/IdleRealm/art_src/characters/{sex}/working" + ("_" + os.environ["CP_BODY"] if os.environ.get("CP_BODY") else "")
R = json.load(open(os.path.join(HERE, "..", "char_pipeline", "head_rules.json")))
LIMIT_BACK = rk.LIMITS["head_pitch"][0] + R.get("back_margin", 2.0)
TRACK = json.load(open(f"A:/IdleRealm/build/head/{sex}_track.json"))
rig = rk.Rig(GLB)
for gf in (W + "/grip_idle_1h.blend", W + "/grip_1h.blend"):
    if os.path.exists(gf):
        with bpy.data.libraries.load(gf) as (src, dst):
            dst.actions = [n for n in src.actions if n.endswith("__1h") and n.count("__") == 1]
total_new = 0
for game in sorted(set(R["up"]) | set(R["floor"])):
    if game not in TRACK["anims"]: continue
    clip = TRACK["anims"][game]["clip"]
    act = bpy.data.actions.get(clip)
    if act is None:
        print("HUP missing clip", clip); continue
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    step = max(1, (f1 - f0) // 40)
    frames = list(range(f0, f1 + 1, step))
    res = {}
    for kind in ("base", "up"):
        rig.new_action(f"{game}_{kind}", len(frames))
        for k, f in enumerate(frames):
            P = rk.Pose.from_frame(rig, act, f)
            if kind == "up":
                m = P.measure()
                u = R["up"].get(game, 0.0)
                if game in R["floor"]:      # per frame: up to the floor (face pitch from the measured head)
                    fw = P.q('Head') @ rk.Vector((0, -1, 0)); p = math.degrees(math.asin(max(-1, min(1, fw.z))))
                    u = max(u, min(20.0, R["floor"][game] - p))
                u = min(u, max(0.0, m['head_pitch'] - LIMIT_BACK))    # never past the audit's thrown-back limit
                if u: P.nod(u)
            rig.arm.animation_data.action = bpy.data.actions[f"{game}_{kind}"]
            rig.key(P, k)
        rig.audit(standing=False)
        res[kind] = {(b["check"], b["side"]) for b in rig.last_violations}
        res[kind + "_head"] = [round(m["head_pitch"], 1) for m in rig.audit_rows]
    new = res["up"] - res["base"]
    total_new += len(new)
    print("HUP %-14s %-30s frames %d  head_pitch(vs chest) %s..%s -> %s..%s  own faults %s  NEW %s" % (
        game, clip, len(frames), min(res["base_head"]), max(res["base_head"]), min(res["up_head"]), max(res["up_head"]),
        sorted("%s %s" % c for c in res["base"]) or "none", sorted("%s %s" % c for c in new) or "none"), flush=True)
print("HUP RESULT %s" % ("PASS" if total_new == 0 else "FAIL: %d new violation(s)" % total_new), flush=True)
