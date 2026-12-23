"""Pictures of an outfit.

  blender -b <blend> --python tools/blender/outfit56/shots.py -- <out.png> [--cols=N] [--px=WxH] [--engine=wb|eevee] view ...
  view = clip:frame:azimuth[:z:scale[:elevation[:dx[:dy]]]]     clip "rest" = T-pose, azimuth 0 front, 90 her left, 180 back
  --only=chest,waist  shows only these slots      --nobody hides the body
"""
import math
import sys

import bpy
import numpy as np
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:]
opt = dict(a[2:].split("=") if "=" in a else (a[2:], "1") for a in A if a.startswith("--")); A = [a for a in A if not a.startswith("--")]
out, views = A[0], A[1:]
W, H = (int(x) for x in opt.get("px", "480x620").split("x")); cols = int(opt.get("cols", len(views)))
sc = bpy.context.scene; SEX = "m" if "rig_m" in bpy.data.objects else "f"; rig = bpy.data.objects["rig_" + SEX]; body = bpy.data.objects["body_" + SEX]
if opt.get("engine", "wb") == "wb":
    sc.render.engine = "BLENDER_WORKBENCH"; s = sc.display.shading; s.color_type = "TEXTURE"; s.light = "STUDIO"; s.show_cavity = True; s.cavity_type = "BOTH"
else:
    sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE_NEXT"
    sc.eevee.taa_render_samples = int(opt.get("samples", 48)); sc.eevee.use_shadows = True
    if hasattr(sc.eevee, "use_raytracing"):
        sc.eevee.use_raytracing = "rt" in opt
sc.view_settings.view_transform = "Standard" if opt.get("engine", "wb") == "wb" else "AgX"
if "look" in opt:
    sc.view_settings.look = opt["look"]
w = bpy.data.worlds.new("shot"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
bg.inputs[0].default_value = (0.62, 0.64, 0.68, 1); bg.inputs[1].default_value = 0.75
w.color = (0.55, 0.56, 0.58)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"
lights = []
for loc, e, size in (((-2.2, -3.0, 3.2), 260, 1.6), ((3.0, -2.0, 1.6), 90, 2.5), ((0.8, 3.0, 2.8), 170, 1.5)):
    l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = size; o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); lights.append((o, Vector(loc)))
only = opt.get("only")
for o in bpy.data.objects:
    if "slot" in o:
        o.hide_render = bool(only) and o["slot"] not in only.split(",")
body.hide_render = "nobody" in opt
if "gray" in opt:
    sc.display.shading.color_type = "OBJECT"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
ims = []
for v in views:
    p = v.split(":"); clip, f, az = p[0], float(p[1]), float(p[2]); z = float(p[3]) if len(p) > 3 else 0.95; scale = float(p[4]) if len(p) > 4 else 2.08; el = math.radians(float(p[5])) if len(p) > 5 else 0.0
    x0 = 0.0; y0 = 0.05
    if clip == "rest":
        rig.data.pose_position = "REST"
    else:
        rig.data.pose_position = "POSE"
        if rig.animation_data is None:
            rig.animation_data_create()
        act = bpy.data.actions[clip]; rig.animation_data.action = act
        if act.slots:
            rig.animation_data.action_slot = act.slots[0]
        sc.frame_set(int(f), subframe=f - int(f)); h = rig.matrix_world @ rig.pose.bones["mixamorig:Hips"].head; x0, y0 = h.x, h.y
    if len(p) > 6:
        x0 += float(p[6])
    if len(p) > 7:
        y0 += float(p[7])
    bpy.context.view_layer.update()
    a = math.radians(az); d = Vector((math.sin(a) * math.cos(el), -math.cos(a) * math.cos(el), math.sin(el)))
    c = Vector((x0, y0, z)); cam.location = c + d * 4; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); cam.data.ortho_scale = scale
    from mathutils import Matrix
    R = Matrix.Rotation(a, 3, "Z")
    for o, l in lights:
        o.location = R @ l + Vector((x0, y0, 0)); o.rotation_euler = (c - o.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.image_settings.file_format = "PNG"; sc.render.filepath = out + ".tmp.png"; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(out + ".tmp.png"); b = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(b); ims.append(b.reshape(H, W, 4)); bpy.data.images.remove(im)
r = -(-len(ims) // cols); S = np.ones((H * r, W * cols, 4), np.float32)
for i, m in enumerate(ims):
    y = (r - 1 - i // cols) * H; x = (i % cols) * W; S[y:y + H, x:x + W] = m
S[..., 3] = 1
o = bpy.data.images.new("sheet", W * cols, H * r); o.pixels.foreach_set(S.ravel()); o.filepath_raw = out; o.file_format = "PNG"; o.save()
import os
os.remove(out + ".tmp.png"); print("sheet", out, W * cols, H * r)
