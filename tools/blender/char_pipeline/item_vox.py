"""Voxelise the weapons and tools (items_sized.blend) at the hero's voxel size (1/168 u) and render each one flat
on, for review.

KIT_ART_SCALE=1 blender -b --factory-startup --python tools/blender/char_pipeline/item_vox.py -- [female] [--only=sword,bow]

Writes art_src/characters/items/working/vox/<item>.npz (idx int16, rgb uint8 sRGB, vpm) and
build/outfit_review/items_vox/<item>.png (front view: looking along the item's thinnest side, handle up).
Sizes as in the hand: real length, times the item's `scale_<sex>` (shields) from items_rules.json.
"""
import os, sys, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE)
sys.path[:0] = [BL, HERE]
import numpy as np, bpy, mathutils
import common as CM
import cpkit as K
import voxkit as VK

a = sys.argv[sys.argv.index("--") + 1:]
sex = a[0] if a and not a[0].startswith("--") else "female"
opt = {x.split("=")[0][2:]: x.split("=", 1)[1] for x in a if x.startswith("--") and "=" in x}
RULES = {k: v for k, v in json.load(open(os.path.join(HERE, "items_rules.json")))["items"].items() if isinstance(v, dict)}
names = opt["only"].split(",") if "only" in opt else list(RULES)
ROOT = "A:/IdleRealm/art_src/characters/items/working"
OUTV = os.path.join(ROOT, "vox"); os.makedirs(OUTV, exist_ok=True)
OUTI = "A:/IdleRealm/build/outfit_review/items_vox"; os.makedirs(OUTI, exist_ok=True)
VOX = 1.0 / 168.0

# voxels per metre: the bare body is 1.65 u (as sprite_vox.py)
bpy.ops.wm.open_mainfile(filepath=K.paths(sex)["working"] + "/body_ref.blend")
body = bpy.data.objects[f"body_{sex[0]}"]
vv = np.empty(len(body.data.vertices) * 3); body.data.vertices.foreach_get("co", vv)
vv = (np.c_[vv.reshape(-1, 3), np.ones(len(body.data.vertices))] @ np.array(body.matrix_world).T)[:, :3]
vpm = 168.0 * 1.65 / float(vv[:, 2].max() - vv[:, 2].min())

CM.reset()
scene = bpy.context.scene
scene.cycles.samples = 32
with bpy.data.libraries.load(ROOT + "/items_sized.blend") as (src, dst):
    dst.objects = [n for n in names if n in src.objects]
mat = bpy.data.materials.new("vox_col"); mat.use_nodes = True
nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "col"; at.attribute_type = "GEOMETRY"
nt.links.new(at.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.6
cam_d = bpy.data.cameras.new("Cam"); cam_d.type = "ORTHO"
cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); scene.collection.objects.link(sun)
sun.data.energy = 3.5; sun.data.angle = math.radians(10)
fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN")); scene.collection.objects.link(fill)
fill.data.energy = 0.8
w = scene.world or bpy.data.worlds.new("W"); scene.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.27, 0.3, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
scene.render.film_transparent = False

for o in dst.objects:
    if o is None: continue
    scene.collection.objects.link(o)
    o.parent = None; o.animation_data_clear(); o.rotation_mode = "QUATERNION"
    o.location = (0, 0, 0); o.rotation_quaternion = (1, 0, 0, 0)
    sc = RULES.get(o.name, {}).get("scale_" + sex, 1.0); o.scale = (sc, sc, sc)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    Pp, col, _ = VK.samples(o, dg, vpm, np.zeros(3))
    ijk = np.floor(Pp).astype(np.int32)
    u, inv, cnt = np.unique(ijk, axis=0, return_inverse=True, return_counts=True); inv = inv.reshape(-1)
    rgb = np.clip(np.round(np.stack([np.bincount(inv, col[:, k], minlength=len(u)) for k in range(3)], 1) / cnt[:, None] * 255), 0, 255).astype(np.uint8)
    np.savez_compressed(os.path.join(OUTV, o.name + ".npz"), idx=u.astype(np.int16), rgb=rgb, vpm=np.float32(vpm))
    o.hide_render = True
    ob, nf = VK.make_obj("v_" + o.name, u, rgb, 0, mat, VOX)
    ext = (u.max(0) - u.min(0) + 1) * VOX; ctr = (u.max(0) + u.min(0) + 1) * 0.5 * VOX
    # look along the item's thinnest horizontal axis (X or Y), its handle (Z) up
    look = mathutils.Vector((0, 1, 0)) if ext[1] <= ext[0] else mathutils.Vector((1, 0, 0))
    c = mathutils.Vector(ctr.tolist())
    cam.location = c - look * 10
    cam.rotation_euler = look.to_track_quat("-Z", "Z").to_euler()
    span = max(ext[2], ext[0] if look.y else ext[1]) * 1.12
    cam_d.ortho_scale = span
    W_ = max(ext[0] if look.y else ext[1], 1e-3); H_ = ext[2]
    scene.render.resolution_y = 900; scene.render.resolution_x = max(200, int(900 * min(1.0, W_ * 1.12 / span) + 0.5))
    if W_ > H_: scene.render.resolution_x, scene.render.resolution_y = 900, max(200, int(900 * H_ * 1.12 / span))
    key = look.cross(mathutils.Vector((0, 0, 1))).normalized()
    sun.rotation_euler = (-(-look + key * 0.6 + mathutils.Vector((0, 0, 0.8)))).to_track_quat("-Z", "Y").to_euler()
    fill.rotation_euler = (-(-look - key * 0.8 + mathutils.Vector((0, 0, 0.2)))).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUTI, o.name + ".png")
    bpy.ops.render.render(write_still=True)
    print("ITEM", o.name, "voxels", len(u), "size cm", (ext / VOX / vpm * 100).round(1).tolist(), "view", "Y" if look.y else "X", flush=True)
    bpy.data.objects.remove(ob, do_unlink=True)
print("ITEM DONE", flush=True)
