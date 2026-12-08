"""Test swing of the right arm + anchor of a rig-less GLB (weights by region), to see what is fused to what.
blender -b --python swing_glb.py -- <glb> <out prefix> [--tint]"""
import bpy, sys, math, mathutils, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; glb, out = a[0], a[1]; tint = "--tint" in a
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
o = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
bpy.context.view_layer.update()
me = o.data; mw = np.array(o.matrix_world); n = len(me.vertices)
co = np.zeros(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
cw = (np.c_[co, np.ones(n)] @ mw.T)[:, :3]
# weights: viewer-left side (-x) below the shoulder. 0 at x=-0.10, 1 at x=-0.155; fades out above z 0.20
def ss(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
w = ss(-0.10, -0.155, cw[:, 0]) * ss(0.26, 0.18, cw[:, 2])
print("moving verts (w>0.5):", int((w > 0.5).sum()), "of", n)
pivot = np.array([-0.15, 0.0, 0.22])
if tint:   # red = fully moved, blue = static
    ca = me.color_attributes.new("W", "FLOAT_COLOR", "POINT"); cols = np.c_[w, np.zeros(n), 1 - w, np.ones(n)]; ca.data.foreach_set("color", cols.ravel())
    m = bpy.data.materials.new("wm"); m.use_nodes = True; nt = m.node_tree; at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "W"
    nt.links.new(at.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"]); me.materials.clear(); me.materials.append(m)
sc = bpy.context.scene
try: sc.render.engine = "BLENDER_EEVEE_NEXT"
except Exception: sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 420, 560
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.6, 0.62, 0.68, 1); bg.inputs[1].default_value = 3.5
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 2.0; sun.rotation_euler = (math.radians(50), 0, math.radians(-40)); sc.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.type = "ORTHO"; cam.data.ortho_scale = 1.25; sc.collection.objects.link(cam); sc.camera = cam
inv = np.linalg.inv(mw)
FR = 12
for view, az in (("side", -90), ("p34", 35), ("front", 0)):
    r = 3; ang = math.radians(az); ctr = mathutils.Vector((0, 0, 0))
    cam.location = mathutils.Vector((r * math.sin(ang), -r * math.cos(ang), 0.0 if view != "p34" else 1.2))
    cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
    for f in range(FR):
        th = math.radians(55) * math.sin(2 * math.pi * f / FR)       # forward/back swing about the x axis
        c, s = math.cos(th), math.sin(th)
        R = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
        p = cw - pivot
        moved = p @ R.T + pivot
        new = cw + (moved - cw) * w[:, None]
        loc = (np.c_[new, np.ones(n)] @ inv.T)[:, :3]
        me.vertices.foreach_set("co", loc.ravel()); me.update()
        sc.render.filepath = f"{out}_{view}_{f:02d}.png"; bpy.ops.render.render(write_still=True)
