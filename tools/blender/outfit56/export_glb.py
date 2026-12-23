"""Export a finished outfit blend to GLB and prove the file by importing it again.

  blender -b <outfit blend> --python-exit-code 1 --python tools/blender/outfit56/export_glb.py -- <outfit> [--out=<folder>]

Writes two files into the model/ folder beside the blend's source/ folder ("3d assets/56 outfits/working/<sex>/<outfit>/model/"):
  <f|m>_<outfit>.glb          the pieces + skeleton, no body, no animation (the asset)
  <f|m>_<outfit>_on_body.glb  the same on the body with the run and walk clips (to look at, or to check in any viewer)
Prints EXPORT PASS, or stops with EXPORT FAIL.
"""
import json
import os
import struct
import sys

import bpy
import numpy as np

A = sys.argv[sys.argv.index("--") + 1:]
name = next(a for a in A if not a.startswith("--"))
OUT = next((a.split("=", 1)[1] for a in A if a.startswith("--out=")), os.path.dirname(os.path.dirname(bpy.data.filepath)).replace("\\", "/") + "/model"); os.makedirs(OUT, exist_ok=True)
CLIPS = ("Run_03", "Running", "Walking", "Casual_Walk")
SEX = "m" if "rig_m" in bpy.data.objects else "f"; rig, body = bpy.data.objects["rig_" + SEX], bpy.data.objects["body_" + SEX]; parts = [o for o in bpy.data.objects if "slot" in o]
if not parts:
    raise SystemExit("EXPORT FAIL no outfit pieces in this blend")


def pose(r, act, f):
    r.data.pose_position = "POSE"
    if r.animation_data is None:
        r.animation_data_create()
    r.animation_data.action = act
    if act.slots:
        r.animation_data.action_slot = act.slots[0]
    bpy.context.scene.frame_set(int(f)); bpy.context.view_layer.update()


def boxes(objs):
    dg = bpy.context.evaluated_depsgraph_get(); R = {}
    for o in objs:
        e = o.evaluated_get(dg); m = e.to_mesh(); v = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", v); e.to_mesh_clear()
        v = v.reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]; R[o.name] = np.concatenate([v.min(0), v.max(0)])
    return R


rig_bones = [b.name for b in rig.data.bones]
tris = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts}
pose(rig, bpy.data.actions["Run_03"], 4); want = boxes(parts)
for a in list(bpy.data.actions):
    if a.name not in CLIPS:
        bpy.data.actions.remove(a)


def export(path, objs, anim):
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.matrix_basis.identity()
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=False, export_skins=True, export_all_influences=False,
                              export_image_format="JPEG", export_image_quality=92, export_extras=True, export_animations=anim,
                              export_animation_mode="ACTIONS", export_yup=True)


asset = f"{OUT}/{SEX}_{name}.glb"; show = f"{OUT}/{SEX}_{name}_on_body.glb"
export(asset, [rig] + parts, False); export(show, [rig, body] + parts, True)


def header(path):
    with open(path, "rb") as f:
        f.read(12); n, _ = struct.unpack("<II", f.read(8)); return json.loads(f.read(n))


bad = []
j = header(asset)
for m in j["materials"]:
    if not m.get("doubleSided"):
        bad.append(f"{m['name']} is single-sided")
print("materials", {m["name"]: m.get("alphaMode", "OPAQUE") for m in j["materials"]})
print("joints", len(j["skins"][0]["joints"]), "meshes", [m["name"] for m in j["meshes"]])
if len(j["skins"][0]["joints"]) != len(rig_bones):
    bad.append("skeleton is not the body's own bones")
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=show)
r2 = next(o for o in bpy.data.objects if o.type == "ARMATURE"); acts = {a.name: a for a in bpy.data.actions}
for c in CLIPS:
    if c not in acts:
        bad.append("clip missing: " + c)
got_parts = [o for o in bpy.data.objects if o.type == "MESH" and o.name in want]
if len(got_parts) != len(want):
    bad.append(f"pieces missing: {sorted(set(want) - {o.name for o in got_parts})}")
for o in got_parts:
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if abs(n - tris[o.name]) > 0.01 * tris[o.name]:
        bad.append(f"{o.name}: {n} triangles, was {tris[o.name]}")
if not bad:
    pose(r2, acts["Run_03"], 4); got = boxes(got_parts); off = {k: float(np.abs(got[k] - want[k]).max()) for k in want}
    print("run frame 4, largest difference to the blend (mm)", {k: round(v * 1000, 2) for k, v in off.items()})
    if max(off.values()) > 0.004:
        bad.append("the re-imported outfit is not posed like the blend")
for p in (asset, show):
    print(os.path.basename(p), round(os.path.getsize(p) / 1e6, 1), "MB")
if bad:
    print("EXPORT FAIL", bad); sys.exit(1)
print("EXPORT PASS", sum(tris.values()), "triangles", tris)
