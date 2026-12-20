"""Establish the female (or male) Meshy body as the master reference.

blender -b --python tools/blender/char_pipeline/body_ref.py -- [female|male]

Reads  art_src/characters/<sex>/source/body_<f|m>.glb (never written)
Writes working/body_ref.blend  (armature + body in rest pose, all actions kept, nothing re-posed or re-scaled)
       working/body_landmarks.json (bone joints, body extents, skin-weight stats: the fitting reference)
       working/preview/body_rest_<view>.png
"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
from mathutils import Vector

sex = (C.args() + ["female"])[0]
P = C.paths(sex)
tag = "f" if sex == "female" else "m"
C.clean_scene()
objs = C.import_glb(P["body_glb"])      # source/body_<f|m>.glb, or the long-arm glb with CP_BODY=longarm
arm = next(o for o in objs if o.type == "ARMATURE")
body = max((o for o in objs if o.type == "MESH"), key=lambda o: len(o.data.vertices))
arm.name = f"rig_{tag}"; body.name = f"body_{tag}"
C.rest(arm)

# ---- transforms must be identity (we never apply transforms onto the rig: animations stay exact)
report = {"sex": sex, "armature": arm.name, "body": body.name,
          "arm_matrix_identity": arm.matrix_world == arm.matrix_world.Identity(4),
          "body_matrix_identity": body.matrix_world == body.matrix_world.Identity(4),
          "body_parent": body.parent.name if body.parent else None}

# ---- joints in rest pose
J = {}
for b in arm.data.bones:
    n = b.name.replace(C.PREFIX, "")
    J[n] = {"head": C.v3(arm.matrix_world @ b.head_local), "tail": C.v3(arm.matrix_world @ b.tail_local),
            "parent": b.parent.name.replace(C.PREFIX, "") if b.parent else None, "length": round(b.length, 4)}
report["joints"] = J

# ---- body extents in rest pose
mn, mx = C.world_bbox([body])
report["rest_bbox"] = [C.v3(mn), C.v3(mx)]
report["height"] = round(mx.z - mn.z, 4)
report["floor_z"] = round(mn.z, 4)
report["game_scale"] = round(C.GAME_HEIGHT / (mx.z - mn.z), 5)
report["voxels_tall"] = round(C.GAME_HEIGHT / C.VOXEL, 1)

# ---- skin weights: influences per vertex, normalisation
vg = {g.index: g.name for g in body.vertex_groups}
counts = {}; bad_sum = 0; unweighted = 0
for v in body.data.vertices:
    ws = [g.weight for g in v.groups if g.weight > 1e-4]
    counts[len(ws)] = counts.get(len(ws), 0) + 1
    if not ws:
        unweighted += 1
    elif abs(sum(ws) - 1.0) > 0.01:
        bad_sum += 1
report["weights"] = {"influences_hist": dict(sorted(counts.items())), "unweighted": unweighted,
                     "not_normalised": bad_sum, "groups": len(vg),
                     "groups_without_bone": [n for n in vg.values() if n not in arm.data.bones]}

# ---- loose parts of the body (eyes, teeth, ...) with their extents
import bmesh
bm = bmesh.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
seen = set(); parts = []
for v in bm.verts:
    if v.index in seen:
        continue
    stack = [v]; idx = []
    while stack:
        x = stack.pop()
        if x.index in seen:
            continue
        seen.add(x.index); idx.append(x.index); stack.extend(e.other_vert(x) for e in x.link_edges)
    co = [body.matrix_world @ bm.verts[i].co for i in idx]
    pmn = Vector(map(min, *co)) if len(co) > 1 else co[0]; pmx = Vector(map(max, *co)) if len(co) > 1 else co[0]
    parts.append((len(idx), C.v3(pmn, 3), C.v3(pmx, 3)))
bm.free()
parts.sort(reverse=True)
report["loose_parts"] = {"count": len(parts), "largest": parts[:6],
                         "tiny_parts_under_20_verts": sum(1 for p in parts if p[0] < 20)}

# ---- clips
report["clips"] = {a.name: [round(a.frame_range[0], 2), round(a.frame_range[1], 2)] for a in bpy.data.actions}
report["fps"] = bpy.context.scene.render.fps

# ---- facing check: nose/toes should be at -Y
toe = J.get("LeftToe_End", {}).get("head") or J["LeftToeBase"]["head"]
report["facing_minus_y"] = toe[1] < J["LeftFoot"]["head"][1]

os.makedirs(P["working"] + "/preview", exist_ok=True)
C.save_json(P["working"] + "/body_landmarks.json", report)

# ---- previews
cam = C.setup_preview(res=(560, 900))
h = mx.z - mn.z
target = Vector((0, 0, mn.z + h / 2))
for name in ("front", "left", "back", "iso"):
    C.shoot(f"{P['working']}/preview/body_rest_{name}.png", target, C.VIEWS[name], h * 1.12)
# wide T-pose front
C.shoot(f"{P['working']}/preview/body_rest_front_wide.png", target, C.VIEWS["front"], (mx.x - mn.x) * 1.08, res=(900, 900))

bpy.ops.wm.save_as_mainfile(filepath=P["working"] + "/body_ref.blend", compress=True)
print("BODY_REF OK", report["height"], report["game_scale"], report["weights"], report["loose_parts"]["count"])
