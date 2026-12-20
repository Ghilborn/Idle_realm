"""Adds the procedural torch to items_sized.blend (+ items_sized.json, items_rules.json): a wooden stick, a wrapped head
and a flame; item Z = handle, grip at the origin (0.07 from the butt), 0.55 long, held in the LEFT hand (hold L).
blender -b --factory-startup --python tools/blender/char_pipeline/make_torch_item.py"""
import bpy, json, math, os
ROOT = "A:/IdleRealm/art_src/characters/items"
BLEND = ROOT + "/working/items_sized.blend"
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(n, rgb):
    m = bpy.data.materials.new(n); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb, 1); m.diffuse_color = (*rgb, 1); return m
M = [mat("torch_wood", (0.30, 0.16, 0.07)), mat("torch_wrap", (0.10, 0.07, 0.05)), mat("torch_ember", (0.85, 0.22, 0.03)),
     mat("torch_flame", (1.0, 0.50, 0.06)), mat("torch_core", (1.0, 0.88, 0.30))]
parts = []
def cyl(z0, z1, r0, r1, mi, seg=10):
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r0, radius2=r1, depth=z1 - z0, location=(0, 0, (z0 + z1) / 2), end_fill_type='NGON')
    o = bpy.context.object; o.data.materials.append(M[mi]); parts.append(o)
def blob(z, rx, rz, mi, dz=0.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1, location=(0, 0, z)); o = bpy.context.object
    o.scale = (rx, rx, rz); o.data.materials.append(M[mi]); parts.append(o)
cyl(-0.07, 0.24, 0.0125, 0.0135, 0)          # stick
cyl(0.17, 0.215, 0.015, 0.027, 1)            # wrap, lower cone
cyl(0.215, 0.285, 0.027, 0.034, 1)           # wrap, head
cyl(0.285, 0.300, 0.034, 0.030, 2)           # glowing rim
blob(0.350, 0.033, 0.080, 2)                 # outer flame (deep orange)
blob(0.358, 0.026, 0.070, 3)                 # flame
blob(0.350, 0.017, 0.050, 4)                 # hot core
blob(0.425, 0.010, 0.050, 3)
blob(0.462, 0.005, 0.022, 3)                  # tongue
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join(); t = bpy.context.object; t.name = "torch"; t.data.name = "torch"
bpy.ops.object.shade_flat()
with bpy.data.libraries.load('C:/Users/Rioht/AppData/Local/Temp/claude/s/623231275211/scratchpad/torch_bk/items_sized.blend') as (s, d): d.objects = [n for n in s.objects if n != "torch"]
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
j = json.load(open(ROOT + "/working/items_sized.json")); j["torch"] = {"scale": 1.0, "length": 0.55, "size": [0.07, 0.07, 0.55]}
json.dump(j, open(ROOT + "/working/items_sized.json", "w"), indent=1)
rp = "A:/IdleRealm/tools/blender/char_pipeline/items_rules.json"; r = json.load(open(rp))
r["items"]["torch"] = {"row": "bottom", "x": 0.0, "length": 0.55, "game": "torch", "grip": 0.07, "tip": "up", "hold": "L", "clip": "Stand_and_Drink", "axis": "pca", "hold_turn": {"flip": 0, "y": 0, "x": 20}}
json.dump(r, open(rp, "w"), indent=1)
print("TORCH ADDED", len(t.data.vertices), t.dimensions[:])
