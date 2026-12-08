"""Swing test on the split mariner .blend: both arms swing (opposite phase) about the shoulders with a soft falloff;
the anchor rides the right grip (rotates with the arm), the lantern hangs from the left grip (stays upright).
blender -b --python swing_split.py -- <.blend> <out prefix>"""
import bpy, sys, math, mathutils, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; src, out = a[0], a[1]
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene; body = bpy.data.objects["body"]; gR = bpy.data.objects["grip_R"]; gL = bpy.data.objects["grip_L"]
me = body.data; n = len(me.vertices); co = np.zeros(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
def ss(e0, e1, v): t = np.clip((v - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
low = ss(0.14, 0.08, co[:, 2])                      # below the elbow the coat panel reaches out to the sleeve: move the threshold out
tR = -0.15 - 0.03 * low; tL = 0.17 + 0.065 * low
wR = np.clip((tR - co[:, 0]) / 0.035, 0, 1); wR = wR * wR * (3 - 2 * wR) * ss(0.37, 0.30, co[:, 2])
wL = np.clip((co[:, 0] - tL) / 0.035, 0, 1); wL = wL * wL * (3 - 2 * wL) * ss(0.37, 0.30, co[:, 2])
pR = np.array([-0.16, 0.0, 0.33]); pL = np.array([0.19, 0.0, 0.33])
gR0, gL0 = np.array(gR.location), np.array(gL.location)
def rotx(th): c, s = math.cos(th), math.sin(th); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
try: sc.render.engine = "BLENDER_EEVEE_NEXT"
except Exception: sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 440, 550
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.75, 0.77, 0.8, 1); bg.inputs[1].default_value = 3.0
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 2; sun.rotation_euler = (math.radians(45), 0, math.radians(-35)); sc.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.type = "ORTHO"; cam.data.ortho_scale = 1.3; sc.collection.objects.link(cam); sc.camera = cam
FR = 12
for v, az, el in (("front", 0, 0), ("side", -90, 0), ("p34", 35, 15)):
    ang, e = math.radians(az), math.radians(el)
    cam.location = mathutils.Vector((3 * math.cos(e) * math.sin(ang), -3 * math.cos(e) * math.cos(ang), 3 * math.sin(e)))
    cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
    for f in range(FR):
        th = math.radians(40) * math.sin(2 * math.pi * f / FR)     # + = hand goes back
        RR, RL = rotx(th), rotx(-th)
        new = co + ((co - pR) @ RR.T + pR - co) * wR[:, None]
        new = new + ((new - pL) @ RL.T + pL - new) * wL[:, None]
        me.vertices.foreach_set("co", new.ravel()); me.update()
        gR.location = (RR @ (gR0 - pR)) + pR; gR.rotation_euler = (th, 0, 0)
        gL.location = (RL @ (gL0 - pL)) + pL; gL.rotation_euler = (0, 0, 0)
        sc.render.filepath = f"{out}_{v}_{f:02d}.png"; bpy.ops.render.render(write_still=True)
me.vertices.foreach_set("co", co.ravel()); me.update()
