"""Split the TRELLIS mariner GLB (v2) into body / anchor / lantern objects and delete loose debris.
Regions measured on 800 px/u ortho renders (glb_grid.py). Coordinates: x right (viewer), -y front, z up, model centred.
blender -b --python split_props.py -- <glb> <out .blend> [--check <png prefix>]"""
import bpy, sys, math, mathutils, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; glb, out_blend = a[0], a[1]
check = a[a.index("--check") + 1] if "--check" in a else None

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
body = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
bpy.context.view_layer.objects.active = body; body.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
body.name = "body"; me = body.data
img = bpy.data.images[0]; W, H = img.size; tex = np.array(img.pixels[:]).reshape(H, W, 4)[:, :, :3]
nf = len(me.polygons); cen = np.zeros(nf * 3); me.polygons.foreach_get("center", cen); cen = cen.reshape(-1, 3)
uv = np.zeros(len(me.loops) * 2); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
ls = np.zeros(nf, int); me.polygons.foreach_get("loop_start", ls)
lt = np.zeros(nf, int); me.polygons.foreach_get("loop_total", lt)
col = np.zeros((nf, 3))
for k in range(3):
    u = uv[ls + np.minimum(k, lt - 1)]
    col += tex[np.clip((u[:, 1] * H).astype(int), 0, H - 1), np.clip((u[:, 0] * W).astype(int), 0, W - 1)] / 3
r, g, b = col.T; lum = col.mean(1)
rust = (r > g * 1.2) & (r > b * 1.5)
x, y, z = cen.T
# anchor: everything left of the coat edge below the fist, the shank inside the fist (rust), the right fluke by the boot (rust)
anchor = ((x < -0.168) & (z < -0.072)) \
    | ((x > -0.262) & (x < -0.218) & (z >= -0.072) & (z < 0.0) & rust) \
    | ((x >= -0.168) & (x < -0.095) & (z < -0.285) & (z > -0.40) & rust & (y < -0.06)) \
    | ((x >= -0.168) & (x < -0.12) & (z <= -0.40) & rust)
# lantern: in front of the coat (y < -0.098) under the left hand
lantern = (x > 0.110) & (x < 0.235) & (y < -0.098) & (y > -0.18) & (z > -0.15) & (z < 0.105)
# the lantern's back half sits deeper (y up to -0.055), level with the coat edge: take the chunks there that are
# not joined to the coat outside the lantern's box (union-find over shared vertices)
box = (x > 0.100) & (x < 0.240) & (z > -0.16) & (z < 0.11)
band = box & (y < -0.055) & ~lantern
fv = [list(p.vertices) for p in me.polygons]
par = list(range(nf))
def find(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
owner = {}
for f in np.nonzero(band)[0]:
    for v in fv[f]:
        if v in owner: par[find(f)] = find(owner[v])
        else: owner[v] = f
touch = set()
for f in np.nonzero(~band & ~lantern & ~box)[0]:       # body faces outside the box
    for v in fv[f]:
        if v in owner: touch.add(find(owner[v]))
extra = np.array([band[f] and find(f) not in touch for f in range(nf)])
print("lantern back pieces:", int(extra.sum()), "faces; band faces left with the coat:", int((band & ~extra).sum()))
lantern = lantern | extra
debris = (x > 0.30) & (z < -0.42)
tag = np.zeros(nf, np.int32); tag[anchor] = 1; tag[lantern & ~anchor] = 2; tag[debris] = 3
at = me.attributes.new("tag", "INT", "FACE"); at.data.foreach_set("value", tag)
print(f"faces {nf}: anchor {int((tag==1).sum())} lantern {int((tag==2).sum())} debris {int((tag==3).sum())}")

def select_tag(o, t):
    import bmesh
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_mode(type="FACE"); bpy.ops.mesh.select_all(action="DESELECT")
    bm = bmesh.from_edit_mesh(o.data); lay = bm.faces.layers.int["tag"]; n = 0
    for f in bm.faces:
        if f[lay] == t: f.select_set(True); n += 1
    bm.select_flush_mode(); bmesh.update_edit_mesh(o.data); return n
def split(t, name):
    bpy.ops.object.select_all(action="DESELECT"); body.select_set(True); bpy.context.view_layer.objects.active = body
    if select_tag(body, t) == 0: bpy.ops.object.mode_set(mode="OBJECT"); return None
    if t == 3: bpy.ops.mesh.delete(type="FACE"); bpy.ops.object.mode_set(mode="OBJECT"); return None
    bpy.ops.mesh.separate(type="SELECTED"); bpy.ops.object.mode_set(mode="OBJECT")
    new = [o for o in bpy.context.selected_objects if o is not body][0]; new.name = name; return new
split(3, "debris")
anc = split(1, "anchor"); lan = split(2, "lantern")
for o in (body, anc, lan):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.0015)
    bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.mesh.select_loose(); bpy.ops.mesh.delete(type="VERT")
    bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.fill_holes(sides=48)
    bpy.ops.object.mode_set(mode="OBJECT"); print(o.name, "faces", len(o.data.polygons))
# keep only the biggest connected islands of the props (drops slivers of coat that slipped in)
def origin_at(o, p):
    bpy.context.scene.cursor.location = p
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
# pivots: anchor grip in the right fist; lantern ring top
origin_at(anc, (-0.24, -0.04, -0.03))
origin_at(lan, (0.172, -0.13, 0.095))
# hang the lantern from the left hand: ring into the fingers (hand x 0.25..0.325, bottom z ~ -0.07)
lan.location = (0.29, -0.06, -0.045)
# empties at the grips so animation can parent props to them
for nm, p in (("grip_R", anc.location.copy()), ("grip_L", lan.location.copy())):
    e = bpy.data.objects.new(nm, None); e.location = p; bpy.context.scene.collection.objects.link(e)
anc.parent = bpy.data.objects["grip_R"]; anc.location = (0, 0, 0)
lan.parent = bpy.data.objects["grip_L"]; lan.location = (0, 0, 0)
bpy.ops.wm.save_as_mainfile(filepath=out_blend)
if check:
    sc = bpy.context.scene
    try: sc.render.engine = "BLENDER_EEVEE_NEXT"
    except Exception: sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 500, 625
    wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.75, 0.77, 0.8, 1); bg.inputs[1].default_value = 3.0
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 2; sun.rotation_euler = (math.radians(45), 0, math.radians(-35)); sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.type = "ORTHO"; cam.data.ortho_scale = 1.25; sc.collection.objects.link(cam); sc.camera = cam
    gR, gL = bpy.data.objects["grip_R"], bpy.data.objects["grip_L"]
    for v, az, el, pull in (("front", 0, 0, 0), ("side", -90, 0, 0), ("p34", 35, 20, 0), ("pulled", 0, 0, 1)):
        gR.location.x += -0.2 * pull; gL.location.x += 0.15 * pull
        ang, e = math.radians(az), math.radians(el)
        cam.location = mathutils.Vector((3 * math.cos(e) * math.sin(ang), -3 * math.cos(e) * math.cos(ang), 3 * math.sin(e)))
        cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f"{check}_{v}.png"; bpy.ops.render.render(write_still=True)
