"""Ortho front/side/back renders of a GLB at 800 px per unit, centred at the origin, for measuring (grid drawn after with PIL).
blender -b --python glb_grid.py -- <glb or .blend> <out prefix>"""
import bpy, sys, math, mathutils
a = sys.argv[sys.argv.index("--") + 1:]; src, out = a[0], a[1]
if src.endswith(".blend"): bpy.ops.wm.open_mainfile(filepath=src)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene
try: sc.render.engine = "BLENDER_EEVEE_NEXT"
except Exception: sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 800, 1000
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.75, 0.77, 0.8, 1); bg.inputs[1].default_value = 4.0
for o in list(sc.objects):
    if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.type = "ORTHO"; cam.data.ortho_scale = 1.25; sc.collection.objects.link(cam); sc.camera = cam
views = a[2].split(",") if len(a) > 2 else ["front", "side", "back"]
AZ = dict(front=0, side=-90, back=180, rside=90)
for v in views:
    ang = math.radians(AZ[v]); cam.location = mathutils.Vector((3 * math.sin(ang), -3 * math.cos(ang), 0))
    cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"{out}_{v}.png"; bpy.ops.render.render(write_still=True)
