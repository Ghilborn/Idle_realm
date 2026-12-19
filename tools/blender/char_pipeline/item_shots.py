"""One picture per item held by the voxelised hero (sprite_vox.py --out=items_<set>), for review.

blender -b --factory-startup --python tools/blender/char_pipeline/item_shots.py -- <sex> <set dir,...>

Each item: the hero's layers (body, outfit, hair) plus that item, as one voxel scene, from the side the item is on.
Writes build/outfit_review/items_in_hand/<item>.png
"""
import os, sys, math, glob
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE)
sys.path[:0] = [BL, HERE]
import numpy as np, bpy, mathutils
import common as CM
import cpkit as K
import voxkit as VK

a = sys.argv[sys.argv.index("--") + 1:]
sex, sets = a[0], a[1].split(",")
OUT = os.environ.get("SHOT_OUT", "A:/IdleRealm/build/outfit_review/items_in_hand"); os.makedirs(OUT, exist_ok=True)
VOX = 1.0 / 168.0
HERO = {"body", "legs", "feet", "chest", "waist", "hands", "head", "hair"}
# where to look from (toward the hero, who faces -Y; her right hand is -X)
VIEW = {"high": (0.2, -1.0, 1.0), "left": (0.75, -1.0, 0.35), "back": (0.45, 1.0, 0.35), "right": (-1.0, -0.45, 0.3)}
ONLY = [x for x in (a[2].split(",") if len(a) > 2 else []) if x]
SIDE = {"plate_shield": "left", "wooden_shield": "left", "bow": "left", "spellbook": "high", "quiver": "back"}

CM.reset()
scene = bpy.context.scene
scene.cycles.samples = 48
scene.render.film_transparent = False
mat = bpy.data.materials.new("vox_col"); mat.use_nodes = True
nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "col"; at.attribute_type = "GEOMETRY"
nt.links.new(at.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.7
cam_d = bpy.data.cameras.new("Cam"); cam_d.type = "ORTHO"
cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); scene.collection.objects.link(sun)
sun.data.energy = 3.2; sun.data.angle = math.radians(12)
fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN")); scene.collection.objects.link(fill)
fill.data.energy = 0.7
w = scene.world or bpy.data.worlds.new("W"); scene.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.27, 0.29, 0.33, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.7
scene.render.resolution_x, scene.render.resolution_y = 760, 900

for st in sets:
    fp = os.path.join(K.paths(sex)["working"], "sprites", st, "hold_00.npz")
    d = np.load(fp)
    lys = [k[:-5] for k in d.files if k.endswith("__idx")]
    for o in list(bpy.data.objects):
        if o.type == "MESH": bpy.data.objects.remove(o, do_unlink=True)
    # the skin under the worn pieces is left out (as the fitted outfit's worn mask): one scene, not stacked layers
    bi = d["body__idx"].astype(np.int32); keep = np.ones(len(bi), bool)
    cov = [d[k].astype(np.int32) for k in d.files if k.endswith("__cover")]
    if cov:
        cv = np.concatenate(cov); lo_ = np.minimum(bi.min(0), cv.min(0)); sh_ = tuple((np.maximum(bi.max(0), cv.max(0)) - lo_ + 1).tolist())
        g_ = VK.dense(cv, lo_, sh_); q_ = bi - lo_; keep = ~g_[q_[:, 0], q_[:, 1], q_[:, 2]]
    src = {ly: (d[ly + "__idx"].astype(np.int32), d[ly + "__rgb"]) for ly in lys}
    src["body"] = (bi[keep], d["body__rgb"][keep])
    objs = {ly: VK.make_obj(ly, src[ly][0], src[ly][1], 0, mat, VOX)[0] for ly in lys}
    for item in [l for l in lys if l not in HERO and (not ONLY or l in ONLY)]:
        for ly, o in objs.items():
            o.hide_render = not (ly in HERO or ly == item)
        pts = np.concatenate([d[l + "__idx"] for l in lys if l in HERO or l == item]).astype(np.float32) * VOX
        lo, hi = pts.min(0), pts.max(0); ctr = mathutils.Vector(((lo + hi) / 2).tolist())
        v = mathutils.Vector(VIEW[SIDE.get(item, "right")]).normalized()
        cam.location = ctr + v * 20
        cam.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
        # frame everything: project the corners onto the camera plane
        R = cam.rotation_euler.to_matrix(); xs, ys = [], []
        for c in [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]:
            q = R.transposed() @ (mathutils.Vector(c) - ctr); xs.append(q.x); ys.append(q.y)
        span_x, span_y = max(xs) - min(xs), max(ys) - min(ys)
        cam_d.ortho_scale = max(span_x * 1.08, span_y * 1.08 * 760 / 900)
        side = R @ mathutils.Vector((1, 0, 0))
        sun.rotation_euler = (-(v + side * 0.5 + mathutils.Vector((0, 0, 0.9)))).to_track_quat("-Z", "Y").to_euler()
        fill.rotation_euler = (-(v - side * 0.9)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(OUT, item + ".png")
        bpy.ops.render.render(write_still=True)
        print("SHOT", item, flush=True)
print("SHOT DONE", flush=True)
