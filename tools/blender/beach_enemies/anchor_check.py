"""Find the anchor in a TRELLIS GLB by its rust colour; report shared vertices with the rest; render it pulled away and a swing.
blender -b --python anchor_check.py -- <glb> <out prefix>"""
import bpy, sys, math, mathutils, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; glb, out = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
o = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]; bpy.context.view_layer.update()
me = o.data; n = len(me.vertices); mw = np.array(o.matrix_world)
img = bpy.data.images[0]; W, H = img.size; px = np.array(img.pixels[:]).reshape(H, W, 4)[:, :, :3]
uv = np.zeros(len(me.loops) * 2); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
lv = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", lv)
ls = np.zeros(len(me.polygons), int); me.polygons.foreach_get("loop_start", ls)
lt = np.zeros(len(me.polygons), int); me.polygons.foreach_get("loop_total", lt)
co = np.zeros(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); cw = (np.c_[co, np.ones(n)] @ mw.T)[:, :3]
# face colour = mean of texture at its loops' UVs (and centroid)
fc = np.zeros((len(ls), 3)); fcen = np.zeros((len(ls), 3))
for k in range(3):
    li = ls + np.minimum(k, lt - 1)
    u = np.clip((uv[li, 0] * W).astype(int), 0, W - 1); v = np.clip((uv[li, 1] * H).astype(int), 0, H - 1)
    fc += px[v, u] / 3; fcen += cw[lv[li]] / 3
r, g, b = fc[:, 0], fc[:, 1], fc[:, 2]
rust = (r > 0.05) & (r > g * 1.35) & (r > b * 2.0)
region = (fcen[:, 0] < -0.09) & (fcen[:, 2] < 0.12)      # anchor lies viewer-left, below the hand
anc = rust & region
# grow: faces in region sharing a vertex with anchor faces and nearly rust (dark shadowed rust)
for _ in range(3):
    vs = np.zeros(n, bool)
    for f in np.nonzero(anc)[0]: vs[lv[ls[f]:ls[f] + lt[f]]] = True
    touch = np.array([vs[lv[ls[f]:ls[f] + lt[f]]].any() for f in range(len(ls))])
    anc |= touch & region & (r > g * 1.1) & (r > b * 1.3)
va = np.zeros(n, bool); vo = np.zeros(n, bool)
for f in range(len(ls)):
    (va if anc[f] else vo)[lv[ls[f]:ls[f] + lt[f]]] = True
shared = va & vo
print(f"anchor faces {int(anc.sum())} of {len(ls)}; anchor verts {int(va.sum())}; shared with body {int(shared.sum())}")
if shared.any():
    s = cw[shared]; print("shared verts z range", s[:, 2].min().round(3), s[:, 2].max().round(3), "x", s[:, 0].min().round(3), s[:, 0].max().round(3))
    for zlo, zhi, nm in ((0.0, 0.2, "hand"), (-0.3, 0.0, "mid/coat"), (-0.6, -0.3, "foot/ground")):
        print(f"  shared at {nm} (z {zlo}..{zhi}): {int(((s[:, 2] >= zlo) & (s[:, 2] < zhi)).sum())}")
print("anchor bbox", cw[va].min(0).round(3), cw[va].max(0).round(3))
# split anchor out so it moves rigidly; colour red/blue for clarity in one pass
sc = bpy.context.scene
try: sc.render.engine = "BLENDER_EEVEE_NEXT"
except Exception: sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 420, 560
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.6, 0.62, 0.68, 1); bg.inputs[1].default_value = 3.5
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.type = "ORTHO"; cam.data.ortho_scale = 1.25; sc.collection.objects.link(cam); sc.camera = cam
inv = np.linalg.inv(mw)
# vertex moves: anchor verts rigid (weight 1); shared verts also move (that is what "attached" does); hand/arm verts near hand get falloff
pivot = np.array([-0.15, 0.0, 0.22])
def ss(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
arm = ss(-0.10, -0.15, cw[:, 0]) * ss(0.24, 0.16, cw[:, 2]) * ss(-0.05, 0.02, cw[:, 2])   # sleeve + hand only (above z -0.05)
w = np.maximum(arm, va.astype(float))
cols = np.c_[va * 1.0, shared * 1.0, (~va) * 1.0, np.ones(n)]       # red anchor, blue body, yellow/white = shared
ca = me.color_attributes.new("W", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", cols.ravel())
m = bpy.data.materials.new("wm"); m.use_nodes = True; nt = m.node_tree; at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "W"
nt.links.new(at.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"]); me.materials.append(m)
orig = list(me.materials)
FR = 12
for view, az in (("front", 0), ("side", -90), ("p34", 35)):
    rr = 3; ang = math.radians(az)
    cam.location = mathutils.Vector((rr * math.sin(ang), -rr * math.cos(ang), 0.0 if view != "p34" else 1.2))
    cam.rotation_euler = (mathutils.Vector((0, 0, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    for f in range(FR):
        th = math.radians(45) * math.sin(2 * math.pi * f / FR); c, s = math.cos(th), math.sin(th)
        R = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
        new = cw + ((cw - pivot) @ R.T + pivot - cw) * w[:, None]
        me.vertices.foreach_set("co", ((np.c_[new, np.ones(n)] @ inv.T)[:, :3]).ravel()); me.update()
        for tex in (0, 1):
            for p in me.polygons: p.material_index = tex
            sc.render.filepath = f"{out}_{'t' if tex else 'c'}_{view}_{f:02d}.png"; bpy.ops.render.render(write_still=True)
