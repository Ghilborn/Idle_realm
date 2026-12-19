"""split_hair: cut a Meshy sheet of several hairstyles into one .glb per style (fit_hair reads them).

blender -b --factory-startup --python tools/blender/char_pipeline/split_hair.py -- <sex> <sheet name>

Reads  source/hair/hair_<f|m>_<sheet>.glb (never written)
Rules  hair_rules.json ["<f|m>_sheet_<sheet>"]: {"<style>": [x0, x1, z0, z1], ...}  boxes on the sheet; a loose
       part belongs to the style whose box holds its centre
Writes working/hair_src/hair_<f|m>_<style>.glb  (fit_hair takes these before source/hair/)
"""
import bpy, bmesh, sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
import fit_outfit_lib as F

a = C.args()
sex, sheet = a[0], a[1]
tag = sex[0]
P = C.paths(sex)
rules = json.load(open(os.path.join(os.path.dirname(__file__), "hair_rules.json")))[f"{tag}_sheet_{sheet}"]
out_dir = f"{P['working']}/hair_src"
os.makedirs(out_dir, exist_ok=True)
C.clean_scene()
objs = C.import_glb(f"{P['source']}/hair/hair_{tag}_{sheet}.glb")
src = max((o for o in objs if o.type == "MESH"), key=lambda o: len(o.data.vertices))
co = np.array([src.matrix_world @ v.co for v in src.data.vertices])
lab = F.loose_labels(len(co), F.edges(src))
n = lab.max() + 1
cnt = np.bincount(lab, minlength=n)
cen = np.zeros((n, 3)); np.add.at(cen, lab, co); cen /= np.maximum(cnt, 1)[:, None]
report = {}
for style, box in rules.items():
    if style.startswith("_"): continue
    x0, x1, z0, z1 = box
    keep_part = (cen[:, 0] >= x0) & (cen[:, 0] <= x1) & (cen[:, 2] >= z0) & (cen[:, 2] <= z1)
    keep = keep_part[lab]
    o = src.copy(); o.data = src.data.copy(); bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep[v.index]], context="VERTS")
    # each style centred on the sheet origin in x and z (as a single-style hair file is): the fit starts there
    ctr = (co[keep].min(0) + co[keep].max(0)) / 2; ctr[1] = 0.0
    from mathutils import Matrix, Vector
    bm.transform(src.matrix_world); bm.transform(Matrix.Translation(-Vector(ctr)))
    bm.to_mesh(o.data); bm.free(); o.matrix_world = Matrix.Identity(4); o.parent = None
    o.name = f"hair_{tag}_{style}"
    for x in bpy.context.scene.objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    path = f"{out_dir}/hair_{tag}_{style}.glb"
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format="GLB")
    report[style] = {"verts": int(keep.sum()), "parts": int(keep_part.sum()),
                     "bbox": [co[keep].min(0).round(3).tolist(), co[keep].max(0).round(3).tolist()]}
    bpy.data.objects.remove(o)
    print("HAIR", style, report[style])
C.save_json(f"{out_dir}/split_{sheet}.json", report)
print("SPLIT HAIR OK", len(report))
