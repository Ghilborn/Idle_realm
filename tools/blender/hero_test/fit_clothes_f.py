"""Fit the split clothes pieces (clothes_split.blend, glb units, x right, -y front, z up) to the arms-down body's regions with per-piece
box scales/offsets (body: feet z -0.5, crown 0.5, shoulders z .30, shirt hem -0.02, boots to -0.25) and export clothes_fit.glb (one object per piece).
blender -b --python tools/blender/hero_test/fit_clothes.py -- <clothes_split.blend> <out.glb>"""
import bpy, sys, mathutils
src, out = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.open_mainfile(filepath=src)
def bbox(o):
    v = [o.matrix_world @ c.co for c in o.data.vertices]
    return [min(a[i] for a in v) for i in range(3)], [max(a[i] for a in v) for i in range(3)]
# piece: (scale xyz, target centre x, target centre y, z anchor ("min"/"max"/"mid"), z value)
FIT = {   # female: the clothes sheet is at body height already (feet -.5), but ~1.2x too narrow; the column is centred at x .063
    "hair":     ((1.05, 1.05, 1.0), 0.0, 0.01, "min", 0.362),
    "shirt":    ((1.2, 1.25, 1.0), 0.0, 0.012, "max", 0.325),
    "trousers": ((1.2, 1.25, 1.0), 0.0, 0.012, "max", 0.062),
    "belt":     ((1.1, 1.1, 1.0), 0.0, 0.0, "mid", 0.065),
    "boot_l":   ((1.15, 1.15, 1.05), -0.10, 0.02, "min", -0.5),
    "boot_r":   ((1.15, 1.15, 1.05), 0.10, 0.02, "min", -0.5),
    "cuff_l":   ((1.2, 1.2, 1.0), 0.185, 0.01, "mid", 0.01),
    "cuff_r":   ((1.2, 1.2, 1.0), -0.185, 0.01, "mid", 0.01),
}
# the sheet holds ONE bracer: mirror it for the other arm
c = bpy.data.objects.get("cuff_l")
if c is not None and "cuff_r" not in bpy.data.objects:
    d = c.copy(); d.data = c.data.copy(); d.name = "cuff_r"; bpy.context.scene.collection.objects.link(d)
    d.data.transform(d.matrix_world); d.matrix_world = mathutils.Matrix.Identity(4); d.data.transform(mathutils.Matrix.Diagonal((-1, 1, 1, 1)))
    for p in d.data.polygons: p.flip()
for o in bpy.data.objects:
    if o.name not in FIT: continue
    (sx, sy, sz), tx, ty, anchor, tz = FIT[o.name]
    mn, mx = bbox(o); cx, cy = (mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2
    zc = {"min": mn[2], "max": mx[2], "mid": (mn[2] + mx[2]) / 2}[anchor]
    # the belt piece includes its pouch hanging to one side: centre on the belt itself is not known, so centre on the bbox
    M = (mathutils.Matrix.Translation((tx, ty, tz)) @ mathutils.Matrix.Diagonal((sx, sy, sz, 1)) @ mathutils.Matrix.Translation((-cx, -cy, -zc)))
    o.data.transform(o.matrix_world); o.matrix_world = mathutils.Matrix.Identity(4); o.data.transform(M)
    mn, mx = bbox(o); print("FIT", o.name, "x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f" % (mn[0], mx[0], mn[1], mx[1], mn[2], mx[2]))
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
print("exported", out)
