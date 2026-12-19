"""The owner's torch model (reference_art/props/torch/torch_seed1.glb, TRELLIS style, 945 faces, 2048 px texture) as the hand torch.
Puts it in items_sized.blend as object "torch" (hold frame: item Z = the handle with the flame on top, grip at the origin 0.07 m
above the butt, 0.42 m long, held in the LEFT hand) and keeps the procedural one as "torch_placeholder" (fallback: re-run
make_torch_item.py to rebuild it, or rename the objects back). Texture colours come from the glb's image (no emission: the
flame is painted colour).
blender -b --factory-startup --python tools/blender/char_pipeline/make_torch_item_glb.py"""
import bpy, json, math, os
import numpy as np
from mathutils import Vector, Matrix
ROOT = "A:/IdleRealm/art_src/characters/items"
BLEND = ROOT + "/working/items_sized.blend"
LENGTH, GRIP = 0.28, 0.07          # the model (wrapped head on a stick); the painted flame on top makes it about 0.42 m
bpy.ops.wm.open_mainfile(filepath=BLEND)
old = bpy.data.objects.get("torch")
if old is not None and not bpy.data.objects.get("torch_placeholder"):
    old.name = "torch_placeholder"; old.data.name = "torch_placeholder"
    old.hide_viewport = True; old.hide_render = True
elif old is not None:                                 # re-run: replace the earlier glb torch
    bpy.data.objects.remove(old)
n0 = set(bpy.data.objects.keys())
bpy.ops.import_scene.gltf(filepath="A:/IdleRealm/reference_art/props/torch/torch_seed1.glb")
new = [o for o in bpy.data.objects if o.name not in n0 and o.type == 'MESH']
assert len(new) == 1, new
t = new[0]
for o in [o for o in bpy.data.objects if o.name not in n0 and o is not t]:
    bpy.data.objects.remove(o)
t.parent = None
me = t.data
me.transform(t.matrix_world); t.matrix_world = Matrix.Identity(4)
A = np.array([tuple(v.co) for v in me.vertices])
c = A.mean(0); w, V = np.linalg.eigh((A - c).T @ (A - c))
ax = V[:, 2]                                           # the long axis
# colours per vertex from the texture (to find the flame end: the most orange end)
img = me.materials[0].node_tree.nodes.get("Image Texture").image
px = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)
uv = me.uv_layers.active.data
col = np.zeros((len(A), 3)); cnt = np.zeros(len(A))
for l in me.loops:
    u, v = uv[l.index].uv
    col[l.vertex_index] += px[min(img.size[1] - 1, int(v * img.size[1])), min(img.size[0] - 1, int(u * img.size[0])), :3]; cnt[l.vertex_index] += 1
col /= np.maximum(cnt, 1)[:, None]
s = (A - c) @ ax
orange = (col[:, 0] - col[:, 2]) * (col[:, 0] > 0.6)          # bright warm pixels
hi, lo = s > np.percentile(s, 80), s < np.percentile(s, 20)
print("TORCH axis", ax.round(3), "length", round(float(s.max() - s.min()), 3), "orange hi/lo", round(float(orange[hi].mean()), 3), round(float(orange[lo].mean()), 3))
if orange[lo].mean() > orange[hi].mean():
    ax = -ax; s = -s
# the widest cross-section direction -> item X (symmetric), Z = flame up
up = Vector(ax.tolist()).normalized()
xa = Vector(V[:, 1].tolist()); xa = (xa - up * xa.dot(up)).normalized()
ya = up.cross(xa)
R = Matrix((xa, ya, up))                                 # rows: world -> item
scale = LENGTH / float(s.max() - s.min())
zmin = float((s).min())
for v in me.vertices:
    p = R @ (v.co - Vector(c.tolist()))
    v.co = Vector((p.x * scale, p.y * scale, (p.z - zmin) * scale - GRIP))
me.update()
# the glb is an unlit torch (dark wrapped head, no flame): a flame is added on the head, painted colours (no emission in the sprite render)
def mat(n, rgb):
    m = bpy.data.materials.new(n); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb, 1); m.diffuse_color = (*rgb, 1); return m
top = max(v.co.z for v in me.vertices)
fl = []
for z, rx, rz, rgb in ((0.045, 0.042, 0.075, (0.85, 0.22, 0.03)), (0.055, 0.032, 0.068, (1.0, 0.50, 0.06)), (0.045, 0.020, 0.048, (1.0, 0.88, 0.30)),
                       (0.125, 0.012, 0.050, (1.0, 0.50, 0.06)), (0.165, 0.006, 0.022, (1.0, 0.50, 0.06))):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1, location=(0, 0, top + z)); o = bpy.context.object
    o.location.z = top + z * 0.75
    o.scale = (rx * 0.8, rx * 0.8, rz * 0.8); o.data.materials.append(mat("torch_flame_%d" % len(fl), rgb)); fl.append(o)
for o in fl:
    o.select_set(True)
t.select_set(True); bpy.context.view_layer.objects.active = t
bpy.ops.object.join()
t = bpy.context.object; me = t.data
t.name = "torch"; me.name = "torch"
bpy.context.scene.collection.objects.link(t) if t.name not in bpy.context.scene.collection.objects else None
t.rotation_mode = 'QUATERNION'
dims = t.dimensions
print("TORCH sized", [round(x, 3) for x in dims], "z", round(min(v.co.z for v in me.vertices), 3), round(max(v.co.z for v in me.vertices), 3), "verts", len(me.vertices), "image", img.size[:])
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
j = json.load(open(ROOT + "/working/items_sized.json")); j["torch"] = {"scale": 1.0, "length": LENGTH, "size": [round(dims.x, 3), round(dims.y, 3), round(dims.z, 3)]}
json.dump(j, open(ROOT + "/working/items_sized.json", "w"), indent=1)
rp = "A:/IdleRealm/tools/blender/char_pipeline/items_rules.json"; r = json.load(open(rp))
r["items"]["torch"]["length"] = round(t.dimensions.z, 3)
r["items"]["torch"]["note"] = "owner's torch_seed1.glb (make_torch_item_glb.py); procedural one kept as object torch_placeholder"
json.dump(r, open(rp, "w"), indent=1)
