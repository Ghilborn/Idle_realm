"""Split the Meshy weapons-and-tools sheet into one object per item.

blender -b --python tools/blender/char_pipeline/split_items.py

Reads  art_src/characters/items/source/weapons_tools.glb (never written), items_rules.json
Writes art_src/characters/items/working/items_split.blend (+ .json), working/preview/split_items.png

Loose parts are joined when their vertices really touch (within TOUCH m; boxes overlap across neighbours on this
sheet); each joined group goes to the item whose sheet centre (items_rules.json x, row) is nearest its own centre.
Nothing is scaled or turned here (size_items.py does that).
"""
import bpy, bmesh, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
import numpy as np
from mathutils import kdtree

TOUCH = 0.0025
HERE = os.path.dirname(__file__)
R = json.load(open(os.path.join(HERE, "items_rules.json")))
ROOT = "A:/IdleRealm/art_src/characters/items"
C.clean_scene()
src = max((o for o in C.import_glb(f"{ROOT}/source/weapons_tools.glb") if o.type == "MESH"), key=lambda o: len(o.data.vertices))
bm = bmesh.new(); bm.from_mesh(src.data); bm.transform(src.matrix_world); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
n = len(bm.verts)
label = np.full(n, -1)
pid = 0
for v in bm.verts:                       # loose parts
    if label[v.index] >= 0: continue
    st = [v]; label[v.index] = pid
    while st:
        x = st.pop()
        for e in x.link_edges:
            w = e.other_vert(x)
            if label[w.index] < 0: label[w.index] = pid; st.append(w)
    pid += 1
co = np.array([v.co[:] for v in bm.verts])
par = list(range(pid))
def find(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
kd = kdtree.KDTree(n)
for i, p in enumerate(co): kd.insert(p, i)
kd.balance()
for i in range(0, n, 3):                 # every third vertex is plenty to find touching parts
    a = find(label[i])
    for _, j, _ in kd.find_range(co[i], TOUCH):
        b = find(label[j])
        if a != b: par[b] = a
grp = np.array([find(l) for l in label])
items = R["items"]
assign = {}
for g in np.unique(grp):
    pts = co[grp == g]; c = (pts.min(0) + pts.max(0)) / 2
    row = "top" if c[2] > 0 else "bottom"
    best = min((k for k, it in items.items() if it["row"] == row), key=lambda k: abs(items[k]["x"] - c[0]))
    assign[g] = best
vitem = np.array([assign[g] for g in grp])
out = {"source": R["sheet"], "touch": TOUCH, "items": {}}
coll = bpy.data.collections.new("items"); bpy.context.scene.collection.children.link(coll)
face_item = [vitem[f.verts[0].index] for f in bm.faces]
objs = []
for name in items:
    b2 = bm.copy()
    bmesh.ops.delete(b2, geom=[f for f, fi in zip(b2.faces, face_item) if fi != name], context="FACES")
    bmesh.ops.delete(b2, geom=[v for v in b2.verts if not v.link_faces], context="VERTS")
    me = bpy.data.meshes.new(name); b2.to_mesh(me); b2.free()
    for m in src.data.materials: me.materials.append(m)
    o = bpy.data.objects.new(name, me); coll.objects.link(o); objs.append(o)
    p = np.array([v.co[:] for v in me.vertices])
    out["items"][name] = {"verts": len(p), "min": [round(x, 4) for x in p.min(0)], "max": [round(x, 4) for x in p.max(0)],
                          "groups": int(sum(1 for g, k in assign.items() if k == name))}
    print("ITEM", name, out["items"][name])
bpy.data.objects.remove(src)
C.save_json(f"{ROOT}/working/items_split.json", out)
cols = [(0.85, 0.3, 0.25, 1), (0.3, 0.7, 0.3, 1), (0.3, 0.45, 0.9, 1), (0.9, 0.75, 0.2, 1), (0.7, 0.35, 0.8, 1), (0.2, 0.8, 0.8, 1)]
for o, c in zip(objs, cols * 4): o.color = c
C.setup_preview(res=(1600, 1000), color="OBJECT")
mn, mx = C.world_bbox(objs)
C.shoot(f"{ROOT}/working/preview/split_items.png", (mn + mx) / 2, C.VIEWS["front"], (mx.x - mn.x) * 1.03)
for o in objs: o.color = (1, 1, 1, 1)
bpy.ops.wm.save_as_mainfile(filepath=f"{ROOT}/working/items_split.blend", compress=True)
print("SPLIT ITEMS OK", len(objs))
