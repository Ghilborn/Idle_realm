"""Picture of a weapon's tiers side by side, each at its real size.

    blender -b --factory-startup --python tools/blender/weapon_tiers/show.py -- <out.png> <t1.glb> <t2.glb> <t3.glb> <t4.glb> [--turn=25] [--top=0.3]   (--top: only the uppermost share, close up)
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

a = sys.argv[sys.argv.index("--") + 1:]
turn = next((float(x[7:]) for x in a if x.startswith("--turn=")), 25.0)
top = next((float(x[6:]) for x in a if x.startswith("--top=")), 1.0)
a = [x for x in a if not x.startswith("--")]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
objs = []
for f in a[1:]:
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f)
    bpy.context.view_layer.update()
    objs.append([o for o in set(bpy.data.objects) - old if o.type == "MESH"])


def box(ms):
    P = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
    return [min(p[k] for p in P) for k in range(3)], [max(p[k] for p in P) for k in range(3)]


tall = max(box(m)[1][2] - box(m)[0][2] for m in objs)
wide = max(box(m)[1][0] - box(m)[0][0] for m in objs)
gap = max(wide * 1.25, tall * top * 0.30)
R = Matrix.Rotation(math.radians(turn), 4, "Z")
for i, ms in enumerate(objs):
    lo, hi = box(ms)
    mid = sum(((R @ Vector((x, y, 0)))[0] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]))) / 4
    for o in ms:
        o.matrix_world = Matrix.Translation((i * gap - mid, 0, -lo[2])) @ R @ o.matrix_world
W, H = gap * len(objs), tall * top * 1.08
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type, cam.data.ortho_scale = "ORTHO", max(W, H)
cam.location, cam.rotation_euler = (gap * (len(objs) - 1) / 2, -8, tall - tall * top / 2), (math.pi / 2, 0, 0)
for loc, e, size, col in (((-3, -4, 4), 230, 1.6, (1, 0.94, 0.84)), ((4, -4, 1), 70, 3, (0.72, 0.84, 1)), ((1, 4, 3), 120, 2, (0.9, 0.95, 1))):
    L = bpy.data.objects.new("l", bpy.data.lights.new("l", "AREA"))
    L.data.energy, L.data.size, L.data.color = e, size, col
    L.location = loc
    L.rotation_euler = (Vector((gap * 1.5, 0, tall / 2)) - L.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(L)
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.20, 0.195, 0.19, 1)
for m in bpy.data.materials:
    b = m.node_tree and m.node_tree.nodes.get("Principled BSDF")
    if b and b.inputs["Emission Color"].is_linked:
        b.inputs["Emission Strength"].default_value = 0.7
sc.render.engine = "CYCLES"
sc.cycles.samples, sc.cycles.use_denoising = 24, True
try:
    cp = bpy.context.preferences.addons["cycles"].preferences
    cp.compute_device_type = "CUDA"
    cp.get_devices()
    sc.cycles.device = "GPU" if any(d.type == "CUDA" for d in cp.devices) else "CPU"
except (KeyError, TypeError):
    pass
sc.render.threads_mode, sc.render.threads = "FIXED", max(1, os.cpu_count() - 2)
sc.view_settings.view_transform = "Standard"
k = next((float(x[7:]) for x in sys.argv if x.startswith("--size=")), 1900) / max(W, H)
sc.render.resolution_x, sc.render.resolution_y = int(W * k), int(H * k)
sc.render.filepath = a[0]
bpy.ops.render.render(write_still=True)
