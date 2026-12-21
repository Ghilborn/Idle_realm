"""Head sprite (phase 1, docs/plans/handoff_head.md): where the head is and how it is turned in every sprite pose.

blender -b --factory-startup --python tools/blender/char_pipeline/head_track.py -- <sex> [--out=build/head/<sex>_track.json]
        [--anims=game:clip:n:mode:grip_file:cls,...]  (default: the batch's wave-1 set, batch_plan.py)

Samples the frames exactly as sprite_vox.py (same action choice `<clip>__<cls>`, same frame times, same origin: the floor
under the anim's first-frame hips, voxel units 1/168 u scaled to the 1.65 u hero). Per pose it writes the Head joint
(voxel units) and the head's world rotation against its rest pose (3x3, rows), and for reading: the face pitch
(+ up / - down, degrees from level), the face yaw (degrees, + to her left, 0 = the rig's -Y) and the head against the chest
(rigkit's head_pitch: + nodding forward).
"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C

a = C.args(); sex = a[0]; tag = sex[0]
opt = {k: v for k, v in (x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)}
P = C.paths(sex); W = P["working"]
OUT = opt.get("out", f"A:/IdleRealm/build/head/{sex}_track.json")
GI = f"{W}/grip_idle_1h.blend"; G1 = f"{W}/grip_1h.blend"
HAS_GRIP = os.path.exists(GI) and os.path.exists(G1)
RAW = "walk:Walking:16:loop,die:Dead:16:once,block:Shield_Push_Left:8:once,heavy:Heavy_Hammer_Swing:12:once," \
      "shoot:Archery_Shot_1:12:once,cast:mage_soell_cast_3:10:once,sit:Sit_and_Drink:2:once"
if HAS_GRIP:
    DEF = f"stance:Stand_and_Drink:8:loop:{GI}:1h,run:Run_03:16:loop:{G1}:1h,slash:Right_Hand_Sword_Slash:12:once:{G1}:1h," + \
          ",".join(x + "::raw" for x in RAW.split(","))
else:
    DEF = "stance:Stand_and_Drink:8:loop::raw,run:Run_03:16:loop::raw,slash:Right_Hand_Sword_Slash:12:once::raw," + \
          ",".join(x + "::raw" for x in RAW.split(","))
DEF += ",combat_stance:Combat_Stance:8:loop::raw"
SPECS = [[p.replace("A|/", "A:/") for p in x.split(":")] for x in opt.get("anims", DEF).replace("A:/", "A|/").split(",")]
# (game, clip, n, mode, grip file, cls): a grip path "A:/..." is protected from the split on ":"

bpy.ops.wm.open_mainfile(filepath=W + "/outfit_common_rigged.blend")
rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
for gf in sorted({s[4] for s in SPECS if len(s) > 4 and s[4]}):
    if os.path.exists(gf):
        with bpy.data.libraries.load(gf) as (src, dst):
            dst.actions = [n for n in src.actions if "__" in n and n.split("__")[0] in [s[1] for s in SPECS] and n.count("__") == 1]
C.rest(rig)
vv = np.empty(len(body.data.vertices) * 3); body.data.vertices.foreach_get("co", vv)
vv = (np.c_[vv.reshape(-1, 3), np.ones(len(body.data.vertices))] @ np.array(body.matrix_world).T)[:, :3]
vpm = 168.0 * 1.65 / float(vv[:, 2].max() - vv[:, 2].min())
MW = rig.matrix_world.to_3x3()
pbH = rig.pose.bones[C.PREFIX + "Head"]; pbS = rig.pose.bones[C.PREFIX + "Spine2"]; hips = rig.pose.bones[C.PREFIX + "Hips"]
REST_H = (MW @ pbH.bone.matrix_local.to_3x3()); REST_S = (MW @ pbS.bone.matrix_local.to_3x3())
rest_joint = rig.matrix_world @ pbH.head
top = float(vv[:, 2].max())


def rot_of(pb, rest3):
    return (MW @ pb.matrix.to_3x3()) @ rest3.inverted()


RULES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "head_rules.json")))
LIMIT_BACK = -40.0 + RULES.get("back_margin", 2.0)      # rigkit LIMITS head_pitch low end
print("HTRACK rig matrix", [list(map(lambda x: round(x, 3), r)) for r in rig.matrix_world], flush=True)
res = {"sex": sex, "vpm": vpm, "rest_joint_m": list(rest_joint), "head_top_m": top, "anims": {}}
for spec in SPECS:
    game, clip, n, mode = spec[0], spec[1], int(spec[2]), spec[3]
    cls = spec[5] if len(spec) > 5 else "raw"
    name = f"{clip}__{cls}" if bpy.data.actions.get(f"{clip}__{cls}") else clip
    act = C.set_clip(rig, name)
    if act is None:
        print("HTRACK missing", name, flush=True); continue
    f0, f1 = act.frame_range
    bpy.context.scene.frame_set(int(f0))
    h0 = rig.matrix_world @ hips.head; off = Vector((h0.x, h0.y, 0.0))
    fr_ = []
    for i in range(n):
        fr = f0 + (f1 - f0) * (i / n if mode == "loop" else i / max(n - 1, 1))
        bpy.context.scene.frame_set(int(fr), subframe=fr - int(fr))
        R = rot_of(pbH, REST_H); RS = rot_of(pbS, REST_S)
        j = (rig.matrix_world @ pbH.head - off) * vpm
        fwd = R @ Vector((0, -1, 0)); up = R @ Vector((0, 0, 1))
        rel = RS.inverted() @ R; u2 = rel @ Vector((0, 0, 1))
        # the raise (head_rules.json; the same turn as rigkit Pose.nod: neck 35 %, head the whole angle, about the chest's
        # side axis), never past the audit's thrown-back limit (head_up_audit.py checks the clips)
        chest = math.degrees(math.atan2(-u2.y, u2.z)); pitch = math.degrees(math.asin(max(-1, min(1, fwd.z))))
        u = float(RULES["up"].get(game, 0.0))
        if game in RULES["floor"]: u = max(u, min(20.0, RULES["floor"][game] - pitch))
        u = min(u, max(0.0, chest - LIMIT_BACK))
        ax = (RS @ Vector((1, 0, 0))).normalized()
        nk = (rig.matrix_world @ rig.pose.bones[C.PREFIX + "Neck"].head - off) * vpm
        Ru = Matrix.Rotation(math.radians(-u), 3, ax) @ R
        ju = nk + Matrix.Rotation(math.radians(-u * 0.35), 3, ax) @ (j - nk)
        fu = Ru @ Vector((0, -1, 0))
        fr_.append({"frame": round(fr, 2), "joint": [round(x, 3) for x in j], "R": [[round(x, 5) for x in r] for r in R],
                    "up": round(u, 2), "joint_up": [round(x, 3) for x in ju], "R_up": [[round(x, 5) for x in r] for r in Ru],
                    "pitch_up": round(math.degrees(math.asin(max(-1, min(1, fu.z)))), 1),
                    "yaw_up": round(math.degrees(math.atan2(fu.x, -fu.y)), 1),
                    "pitch": round(math.degrees(math.asin(max(-1, min(1, fwd.z)))), 1),
                    "yaw": round(math.degrees(math.atan2(fwd.x, -fwd.y)), 1),
                    "roll": round(math.degrees(math.atan2(-(R @ Vector((1, 0, 0))).z, up.z)), 1),
                    "chest_pitch": round(math.degrees(math.atan2(-u2.y, u2.z)), 1)})
    res["anims"][game] = {"clip": name, "mode": mode, "frames": fr_}
    print(f"HTRACK {game:14s} raised: up {min(f['up'] for f in fr_):5.1f}..{max(f['up'] for f in fr_):5.1f}  face pitch "
          f"{min(f['pitch_up'] for f in fr_):6.1f}..{max(f['pitch_up'] for f in fr_):6.1f}", flush=True)
    ps = [f["pitch"] for f in fr_]; ys = [f["yaw"] for f in fr_]; cs = [f["chest_pitch"] for f in fr_]
    print(f"HTRACK {game:14s} {name:34s} face pitch {min(ps):6.1f}..{max(ps):6.1f} (mean {sum(ps)/len(ps):6.1f}) "
          f"yaw {min(ys):6.1f}..{max(ys):6.1f}  head-vs-chest {min(cs):6.1f}..{max(cs):6.1f}", flush=True)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(res, open(OUT, "w"), indent=0)
print("HTRACK DONE", OUT, flush=True)
