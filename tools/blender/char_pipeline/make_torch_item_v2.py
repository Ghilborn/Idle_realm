"""v2 (flame-up, no painted flame; flame_top property). The owner's torch model (reference_art/props/torch/torch_seed1.glb, TRELLIS style, 945 faces, 2048 px texture) as the hand torch.
Puts it in items_sized.blend as object "torch" (hold frame: item Z = the handle with the flame on top, grip at the origin 0.07 m
above the butt, 0.42 m long, held in the LEFT hand) and keeps the procedural one as "torch_placeholder" (fallback: re-run
make_torch_item.py to rebuild it, or rename the objects back). Texture colours come from the glb's image (no emission: the
flame is painted colour).
blender -b --factory-startup --python tools/blender/char_pipeline/make_torch_item_v2.py"""
import bpy, json, math, os
import numpy as np
from mathutils import Vector, Matrix
ROOT = "A:/IdleRealm/art_src/characters/items"
BLEND = ROOT + "/working/items_sized.blend"
TORCH_SCALE = float(os.environ.get('TORCH_SCALE', '1.25'))     # owner 2026-12-19: torch 25 % bigger (handle, head and, in torch_flame.py, the flame)
TORCH_LEN = float(os.environ.get('TORCH_LEN', '2.01825'))      # owner 2026-12-19 (2nd pass): 30 % longer, 10 % wider than the 1.25x torch
TORCH_WID = float(os.environ.get('TORCH_WID', '1.21'))
LENGTH, GRIP = 0.28 * TORCH_SCALE * TORCH_LEN, 0.07 * TORCH_SCALE * TORCH_LEN          # the model (wrapped head on a stick); the voxel flame on top makes it about 0.42 m x TORCH_SCALE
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
WID = TORCH_WID / TORCH_LEN        # x, y relative to the length scale: thickness grows by TORCH_WID only
zmin = float((s).min())
for v in me.vertices:
    p = R @ (v.co - Vector(c.tolist()))
    v.co = Vector((p.x * scale * WID, p.y * scale * WID, (p.z - zmin) * scale - GRIP))
me.update()
# no flame in the model: the flame is a separate voxel zone made by torch_flame.py at voxelising time (sprite_vox*.py)
top = max(v.co.z for v in me.vertices)
t["flame_top"] = float(top)          # item-frame z of the rag head's top: where the flame voxels start
t.name = "torch"; me.name = "torch"
bpy.context.scene.collection.objects.link(t) if t.name not in bpy.context.scene.collection.objects else None
t.rotation_mode = 'QUATERNION'
bpy.context.view_layer.update(); dims = t.dimensions
print("TORCH sized", [round(x, 3) for x in dims], "z", round(min(v.co.z for v in me.vertices), 3), round(max(v.co.z for v in me.vertices), 3), "verts", len(me.vertices), "image", img.size[:])
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
j = json.load(open(ROOT + "/working/items_sized.json")); j["torch"] = {"scale": 1.0, "length": LENGTH, "size": [round(dims.x, 3), round(dims.y, 3), round(dims.z, 3)]}
json.dump(j, open(ROOT + "/working/items_sized.json", "w"), indent=1)
# items_rules.json is left as is (its torch length 0.421 already counts the 0.14 m flame)
