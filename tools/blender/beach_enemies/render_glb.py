"""Render an imported GLB in front/side/back/3-4 views (ortho, plain lighting). blender -b --python render_glb.py -- <glb> <out prefix>"""
import bpy, sys, math, mathutils
a = sys.argv[sys.argv.index("--") + 1:]; glb, out = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
mn = mathutils.Vector((1e9,) * 3); mx = -mn
for o in objs:
    for c in o.bound_box:
        w = o.matrix_world @ mathutils.Vector(c); mn = mathutils.Vector(map(min, mn, w)); mx = mathutils.Vector(map(max, mx, w))
print("bounds", tuple(round(v, 3) for v in mn), tuple(round(v, 3) for v in mx), "tris", sum(len(o.data.polygons) for o in objs))
ctr = (mn + mx) / 2; h = max(mx - mn)
sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "EEVEE_NEXT") else "BLENDER_EEVEE"
try: sc.render.engine = "BLENDER_EEVEE_NEXT"
except Exception: sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 600, 800
sc.render.film_transparent = False
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.62, 0.68, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 3.5
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 2.0; sun.rotation_euler = (math.radians(50), 0, math.radians(-40)); sc.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.type = "ORTHO"; cam.data.ortho_scale = h * 1.15; sc.collection.objects.link(cam); sc.camera = cam
# glTF is Y-up, imported as Z-up; work out the up axis from bounds
up = max(range(3), key=lambda i: mx[i] - mn[i]); print("up axis", "xyz"[up])
for name, az in (("front", 0), ("side", 90), ("back", 180), ("p34", 35)):
    r = h * 3; ang = math.radians(az)
    cam.location = ctr + mathutils.Vector((r * math.sin(ang), -r * math.cos(ang), 0 if name != "p34" else h * 0.6))
    d = ctr - cam.location; cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"{out}_{name}.png"; bpy.ops.render.render(write_still=True)
