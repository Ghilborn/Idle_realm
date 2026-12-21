"""Split clothes test.glb into pieces by the measured boxes (glb units, x right, z up) and save each piece's loose parts as one
object in a .blend: hair, shirt, cuff_l, cuff_r, belt, trousers, boot_l, boot_r. Loose parts are classified by centre.
blender -b --python tools/blender/hero_test/split_clothes.py -- <clothes.glb> <out.blend>"""
import bpy, bmesh, sys
glb, out = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
src = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
def piece(cx, cz, ex, ez):
    if cz > 0.33: return "hair"
    if cz < -0.26 and cx > 0.09: return "boot_r" if cx > 0.2 else "boot_l"     # boots sit on the right of the sheet (x > .09)
    if cz > -0.07 and cz < 0.08 and cx > 0.09: return "belt"
    if cz < 0.075 and cz > -0.07 and cx < -0.22: return "cuff_r" if cx < -0.285 else "cuff_l"
    if cz < -0.04: return "trousers"
    return "shirt"
bm = bmesh.new(); bm.from_mesh(src.data); seen = {}; comps = []
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; seen[v.index] = len(comps); comp = []
    while st:
        a = st.pop(); comp.append(a)
        for e in a.link_edges:
            b = e.other_vert(a)
            if b.index not in seen: seen[b.index] = len(comps); st.append(b)
    comps.append(comp)
names = {}
for ci, comp in enumerate(comps):
    xs = [c.co.x for c in comp]; zs = [c.co.z for c in comp]
    # glTF import is Z-up: model x right, z up (same axes as the body)
    cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
    names[ci] = piece(cx, cz, max(xs) - min(xs), max(zs) - min(zs))
# the shirt and trousers are one fused loose part (z -0.5 .. 0.31): split its vertices at the shirt hem
vname = {v.index: names[seen[v.index]] for v in bm.verts}
for ci, comp in enumerate(comps):
    zs = [c.co.z for c in comp]
    if max(zs) - min(zs) > 0.5 and names[ci] in ("trousers", "shirt"):
        for c in comp: vname[c.index] = "shirt" if c.co.z > -0.055 else "trousers"
cnt = {}
for n in names.values(): cnt[n] = cnt.get(n, 0) + 1
print("PIECES", cnt)
for name in sorted(set(names.values())):
    b2 = bm.copy()
    kill = [v for v in b2.verts if vname[v.index] != name]
    bmesh.ops.delete(b2, geom=kill, context="VERTS")
    me = bpy.data.meshes.new(name); b2.to_mesh(me); b2.free()
    me.materials.append(src.data.materials[0]) if src.data.materials else None
    o = bpy.data.objects.new(name, me); o.matrix_world = src.matrix_world; bpy.context.scene.collection.objects.link(o)
bpy.data.objects.remove(src)
bpy.ops.wm.save_as_mainfile(filepath=out)
for o in bpy.data.objects:
    xs = [(o.matrix_world @ v.co) for v in o.data.vertices]
    print("PIECE", o.name, len(xs), "x %.3f..%.3f z %.3f..%.3f" % (min(v.x for v in xs), max(v.x for v in xs), min(v.z for v in xs), max(v.z for v in xs)))
