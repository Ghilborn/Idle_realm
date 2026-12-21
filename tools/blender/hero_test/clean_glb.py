"""Delete the loose specks a TRELLIS glb leaves around a figure (a vertex and its UVs are untouched: only whole stray islands go).
blender -b --python tools/blender/hero_test/clean_glb.py -- <in.glb> <out.glb> [keep_fraction=0.01]
Islands are found on a welded COPY (the glTF import splits every vertex at its UV seams, so the raw mesh is all islands); an island holding
fewer than keep_fraction of the welded vertices is dropped from the real mesh by position."""
import bpy, bmesh, sys, numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
src, out = a[0], a[1]
KEEP = float(a[2]) if len(a) > 2 else 0.01

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
gone = 0
for o in objs:
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bm.verts.ensure_lookup_table()
    seen = set(); comps = []
    for v in bm.verts:
        if v.index in seen: continue
        stack = [v]; c = []; seen.add(v.index)
        while stack:
            x = stack.pop(); c.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); stack.append(y)
        comps.append(c)
    comps.sort(key=len, reverse=True)
    n = len(bm.verts); print("islands:", [len(c) for c in comps[:8]], "of", n, "verts")
    keep = set()
    for c in comps:
        if len(c) >= KEEP * n:
            for v in c: keep.add((round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4)))
    bm.free()
    if not keep: continue
    bm = bmesh.new(); bm.from_mesh(me)
    bad = [f for f in bm.faces if any((round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4)) not in keep for v in f.verts)]
    gone += len(bad)
    if bad:
        bmesh.ops.delete(bm, geom=bad, context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(me); bm.free(); me.update()
print("dropped %d faces" % gone)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
print("exported", out)
