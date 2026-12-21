"""Cut a body glb down its centre (front view) and replace the LEFT half (as seen from the front, -x) by an exact mirror of the RIGHT half (+x).
blender -b --python tools/blender/hero_test/mirror_half.py -- <in.glb> <out.glb> [xc]
xc = x of the cut; default = mean of the head's centre and the two feet's midpoint. Loose specks (< 1% of the vertices) are dropped. UVs are kept (the mirrored half reuses the same texture)."""
import bpy, bmesh, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; src, out = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in bpy.context.scene.objects: o.select_set(o.type == "MESH")
bpy.context.view_layer.objects.active = objs[0]
if len(objs) > 1: bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active; me = ob.data
M = np.array(ob.matrix_world); n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
w = (np.c_[co, np.ones(n)] @ M.T)[:, :3]
# drop loose specks
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bm.verts.ensure_lookup_table(); seen = set(); comps = []   # weld the glTF import's split vertices first (UVs live on loops, so they survive)
for v in bm.verts:
    if v.index in seen: continue
    stack = [v]; c = []; seen.add(v.index)
    while stack:
        x = stack.pop(); c.append(x.index)
        for e in x.link_edges:
            y = e.other_vert(x)
            if y.index not in seen: seen.add(y.index); stack.append(y)
    comps.append(c)
comps.sort(key=len, reverse=True); print("components:", [len(c) for c in comps[:6]])
nn = len(bm.verts); keep = set(comps[0]); [keep.update(c) for c in comps[1:] if len(c) >= 0.01 * nn]
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context="VERTS"); bm.to_mesh(me); bm.free()
n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); w = (np.c_[co, np.ones(n)] @ M.T)[:, :3]
z0, z1 = w[:, 2].min(), w[:, 2].max(); zn = (w[:, 2] - z0) / (z1 - z0) - 0.5
head = w[zn > 0.40]; feet = w[zn < -0.43]
hc = (head[:, 0].min() + head[:, 0].max()) / 2; fc = (feet[:, 0].min() + feet[:, 0].max()) / 2
xc = float(a[2]) if len(a) > 2 else (hc + fc) / 2
print("head centre %.4f  feet centre %.4f  cut x %.4f  body x %.3f..%.3f" % (hc, fc, xc, w[:, 0].min(), w[:, 0].max()))
ob.matrix_world = __import__("mathutils").Matrix.Identity(4)                                                       # bake the import transform
me.transform(__import__("mathutils").Matrix(M.tolist())); me.transform(__import__("mathutils").Matrix.Translation((-xc, 0, 0)))
bm = bmesh.new(); bm.from_mesh(me)
r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True, clear_outer=False)
bm.to_mesh(me); bm.free()
X = np.array([v.co.x for v in me.vertices]); print("after cut: x range %.3f..%.3f (should start at ~0)" % (X.min(), X.max()))
mod = ob.modifiers.new("m", "MIRROR"); mod.use_axis = (True, False, False); mod.use_mirror_merge = True; mod.merge_threshold = 1e-4
bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier="m")
me = ob.data; me.transform(__import__("mathutils").Matrix.Translation((xc, 0, 0)))
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True); print("exported", out, "verts", len(me.vertices))
