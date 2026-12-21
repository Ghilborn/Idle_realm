"""List the loose pieces of the clothes glb with their bounds (glb units), to size them against the body.
blender -b --python tools/blender/hero_test/clothes_islands.py -- <glb>"""
import bpy, sys, bmesh
glb = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
o = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
bm = bmesh.new(); bm.from_mesh(o.data); seen = set(); out = []
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; seen.add(v.index); comp = []
    while st:
        a = st.pop(); comp.append(a)
        for e in a.link_edges:
            b = e.other_vert(a)
            if b.index not in seen: seen.add(b.index); st.append(b)
    if len(comp) < 40: continue
    mn = [min(c.co[i] for c in comp) for i in range(3)]; mx = [max(c.co[i] for c in comp) for i in range(3)]
    out.append((len(comp), mn, mx))
for n, mn, mx in sorted(out, key=lambda t: -t[2][2]):
    print("ISLAND verts %5d  x %.3f..%.3f  y %.3f..%.3f  z %.3f..%.3f  size %.3f x %.3f" % (n, mn[0], mx[0], mn[1], mx[1], mn[2], mx[2], mx[0]-mn[0], mx[2]-mn[2]))
