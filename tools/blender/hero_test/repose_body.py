"""Re-pose the smooth TRELLIS body (T-pose) to a relaxed arms-down stance with automatic (heat-map) weights, then export it as a glb
that voxelise_body.py can read. Smooth per-vertex weights: no shoulder tearing like rotating voxel faces.
blender -b --python tools/blender/hero_test/repose_body.py -- <body.glb> <out.glb> [arm_deg=62]"""
import bpy, sys, math, mathutils
a = sys.argv[sys.argv.index("--") + 1:]; src, out = a[0], a[1]; ARM = float(a[2]) if len(a) > 2 else 62.0
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
mesh = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
# glTF import splits vertices along UV seams: weld them (UVs stay on the loops) or each copy gets its own weights and the skin tears
import bmesh
bm = bmesh.new(); bm.from_mesh(mesh.data); n0 = len(bm.verts)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(mesh.data); bm.free(); mesh.data.update()
print("welded verts", n0, "->", len(mesh.data.vertices))
def arm(s, side):
    x = lambda v: s * v
    return {f"{side}_upper": ("chest", (x(.16), .02, .29), (x(.31), .015, .29)), f"{side}_lower": (f"{side}_upper", (x(.31), .015, .29), (x(.43), -.01, .295)),
            f"{side}_hand": (f"{side}_lower", (x(.43), -.01, .295), (x(.50), -.015, .292))}
def leg(s, side):
    x = lambda v: s * v
    return {f"{side}_thigh": ("pelvis", (x(.07), .01, -.05), (x(.072), .005, -.23)), f"{side}_shin": (f"{side}_thigh", (x(.072), .005, -.23), (x(.08), .02, -.44)),
            f"{side}_foot": (f"{side}_shin", (x(.08), .02, -.44), (x(.082), -.07, -.50))}
BONES = {"pelvis": (None, (0, 0, -.04), (0, 0, .12)), "chest": ("pelvis", (0, 0, .12), (0, 0, .31)), "neck": ("chest", (0, .005, .31), (0, .005, .37)),
         "head": ("neck", (0, .005, .37), (0, .005, .50))}
BONES.update(arm(-1, "r")); BONES.update(arm(1, "l")); BONES.update(leg(-1, "r")); BONES.update(leg(1, "l"))
ad = bpy.data.armatures.new("A"); ao = bpy.data.objects.new("A", ad); bpy.context.scene.collection.objects.link(ao)
bpy.context.view_layer.objects.active = ao; ao.select_set(True); bpy.ops.object.mode_set(mode="EDIT")
eb = {}
for n, (par, h, t) in BONES.items():
    e = ad.edit_bones.new(n); e.head = h; e.tail = t; e.use_connect = False
    if par: e.parent = eb[par]
    eb[n] = e
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.select_all(action="DESELECT"); mesh.select_set(True); ao.select_set(True); bpy.context.view_layer.objects.active = ao
try:
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    print("AUTO weights ok")
except Exception as ex:
    print("AUTO failed", ex); bpy.ops.object.parent_set(type="ARMATURE_ENVELOPE")
print("vertex groups", len(mesh.vertex_groups))
ao.rotation_mode = "XYZ"
def rot(bone, deg):
    pb = ao.pose.bones[bone]; rest = ad.bones[bone].matrix_local; hp = rest.translation
    R = mathutils.Euler([math.radians(v) for v in deg], "XYZ").to_matrix().to_4x4()
    T = mathutils.Matrix.Translation(hp) @ R @ mathutils.Matrix.Translation(-hp)
    loc, rq, _ = (rest.inverted() @ T @ rest).decompose(); pb.rotation_mode = "QUATERNION"; pb.location = loc; pb.rotation_quaternion = rq
bpy.context.view_layer.update()
rot("l_upper", (0, ARM, 0)); rot("r_upper", (0, -ARM, 0))
bpy.context.view_layer.update()
# bake the posed mesh: apply the armature modifier on a copy, drop the rig, export
dg = bpy.context.evaluated_depsgraph_get(); ev = mesh.evaluated_get(dg)
posed = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
mesh.modifiers.clear(); mesh.parent = None; mesh.matrix_world = mathutils.Matrix.Identity(4)
old = mesh.data; mesh.data = posed; posed.materials.clear()
for m in old.materials: posed.materials.append(m)
bpy.data.objects.remove(ao)
for o in list(bpy.context.scene.objects):
    if o is not mesh: bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=False, export_yup=True)
print("exported", out)
