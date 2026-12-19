"""cpkit: shared helpers for the Meshy character asset pipeline (body, garments, hair).

Plan and owner decisions: docs/plans/character_pipeline.md.  Run inside Blender 5.3 (headless is fine).
Conventions (Meshy rig after Blender's glTF import): character faces -Y, its right hand is -X, Z up,
floor z = 0, armature object at the origin with identity transform, bones named "mixamorig:<Name>".
Assets keep Meshy's native scale in every .blend/.glb (so the animations stay exactly as shipped);
the game height (GAME_HEIGHT) is applied as one uniform factor at voxelisation time.
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT = "A:/IdleRealm"
ART = ROOT + "/art_src/characters"
GAME_HEIGHT = 1.65          # owner 2026-12-11: hero height in game units
VOXEL = 1.0 / 168.0         # owner 2026-12-11: voxel size in game units
PREFIX = "mixamorig:"
TEST_CLIPS = ["Run_03", "Walking", "Roll_Dodge", "Right_Hand_Sword_Slash"]   # Run_03 first


def args():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


BODY = os.environ.get("CP_BODY", "")     # "" = the Meshy body as shipped; "longarm" = arms lengthened (tools/blender/arm_scale)


def paths(sex="female"):
    """CP_BODY=longarm switches the whole pipeline to the long-arm body: `working` becomes working_longarm/ (made by
    tools/blender/arm_scale/link_working.py) and `body_glb` the new base glb. Default (unset) is unchanged."""
    base = f"{ART}/{sex}"
    d = {k: f"{base}/{k}" for k in ("source", "working", "approved", "final")} | {"base": base}
    d["body_glb"] = f"{base}/source/body_{sex[0]}.glb"
    if BODY:
        d["working"] = f"{base}/working_{BODY}"
        d["body_glb"] = f"{base}/working/Rigged_{sex.capitalize()}_{BODY}.glb"
        os.makedirs(d["working"], exist_ok=True)
    return d


def rules_file(name):
    """Rule json next to the scripts. With CP_BODY set the long-arm run reads/writes its own copy <name>_<body>.json
    (made from the shipped one on first use) so auto_place never touches the shipped rules."""
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
    if not BODY:
        return base
    alt = base.replace(".json", f"_{BODY}.json")
    if not os.path.exists(alt):
        import shutil; shutil.copy2(base, alt)
    return alt


def clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_glb(path):
    """Import a glb; returns the new objects.  Drops the importer's stray Icosphere (Meshy bone shape)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in list(new):
        if o.type == "MESH" and o.name.startswith("Icosphere") and not o.parent:
            new.remove(o); bpy.data.objects.remove(o)
    return new


def bone(arm, name):
    return arm.data.bones.get(PREFIX + name) or arm.data.bones.get(name)


def rest(arm):
    """Put the armature in its rest (bind) pose: no action, pose_position REST off but all pose bones identity."""
    if arm.animation_data:
        arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()


def set_clip(arm, name, frame=None):
    act = bpy.data.actions.get(name)
    if arm.animation_data is None:
        arm.animation_data_create()
    # mute NLA so only the active action plays
    for t in arm.animation_data.nla_tracks:
        t.mute = True
    arm.animation_data.action = act
    if act and hasattr(arm.animation_data, "action_slot") and act.slots:
        arm.animation_data.action_slot = act.slots[0]
    if frame is not None:
        bpy.context.scene.frame_set(int(frame))
    return act


def world_bbox(objs, depsgraph=None):
    dg = depsgraph or bpy.context.evaluated_depsgraph_get()
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for o in objs:
        oe = o.evaluated_get(dg)
        me = oe.to_mesh()
        M = o.matrix_world
        for v in me.vertices:
            p = M @ v.co
            mn = Vector(map(min, mn, p)); mx = Vector(map(max, mx, p))
        oe.to_mesh_clear()
    return mn, mx


def mesh_coords(o, depsgraph=None):
    """World coords of an object's evaluated (deformed) mesh vertices, as a list of Vectors."""
    dg = depsgraph or bpy.context.evaluated_depsgraph_get()
    oe = o.evaluated_get(dg)
    me = oe.to_mesh()
    M = o.matrix_world
    pts = [M @ v.co for v in me.vertices]
    oe.to_mesh_clear()
    return pts


def bvh_of(o, depsgraph=None):
    dg = depsgraph or bpy.context.evaluated_depsgraph_get()
    oe = o.evaluated_get(dg)
    me = oe.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
    t = BVHTree.FromBMesh(bm)
    bm.free(); oe.to_mesh_clear()
    return t


# ---------------------------------------------------------------- preview renders
VIEWS = {   # name: direction from target to camera (character faces -Y)
    "front": (0, -1, 0), "back": (0, 1, 0), "left": (1, 0, 0), "right": (-1, 0, 0),
    "iso": (-1, -1, 0.8165),   # game camera: 30 deg elevation, seen from the character's front-right
    "iso_back": (1, 1, 0.8165),
    "top": (0, -0.08, 1),      # from above (feet: which way the toes point)
}


def setup_preview(res=(640, 900), engine="WORKBENCH", color="TEXTURE", bg=(0.36, 0.43, 0.52)):
    sc = bpy.context.scene
    if engine == "WORKBENCH":
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light = "STUDIO"; sh.color_type = color
        sh.show_cavity = True; sh.cavity_type = "WORLD"
        sh.show_shadows = False
    else:
        sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    if sc.world is None:
        sc.world = bpy.data.worlds.new("W")
    sc.world.color = bg
    cam = bpy.data.objects.get("cp_cam")
    if cam is None:
        cam = bpy.data.objects.new("cp_cam", bpy.data.cameras.new("cp_cam"))
        sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    sc.camera = cam
    return cam


def look(cam, target, direction, ortho, dist=10.0):
    d = Vector(direction).normalized()
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = ortho
    cam.data.clip_end = dist * 3


def shoot(path, target, direction, ortho, res=None):
    sc = bpy.context.scene
    if res:
        sc.render.resolution_x, sc.render.resolution_y = res
    look(sc.camera, target, direction, ortho)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def flat_color(o, rgba, name=None):
    m = bpy.data.materials.new(name or (o.name + "_flat"))
    m.diffuse_color = rgba
    o.data.materials.clear(); o.data.materials.append(m)
    return m


def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=1)


def v3(v, n=4):
    return [round(float(x), n) for x in v]


def add_fist_keys(body, sex):
    """shape keys fist_L / fist_R (value 0) on a body without finger bones, from <working>/fist_<sex>.npz
    (fist_shape.py). Returns the key names, or [] when the body has no fist file (the female closes her fingers
    with bones). Set a key's value to 1 to close that hand."""
    import numpy as np
    f = paths(sex)["working"] + f"/fist_{sex}.npz"
    if not os.path.exists(f):
        return []
    z = np.load(f)
    if int(z["n_verts"][0]) != len(body.data.vertices):
        raise RuntimeError(f"fist_{sex}.npz was made for {int(z['n_verts'][0])} vertices, body has {len(body.data.vertices)}")
    if body.data.shape_keys is None:
        body.shape_key_add(name="Basis", from_mix=False)
    names = []
    for s_ in ("L", "R"):
        n = f"fist_{s_}"
        kb = body.data.shape_keys.key_blocks.get(n) or body.shape_key_add(name=n, from_mix=False)
        for i, c in zip(z[f"{s_}_idx"], z[f"{s_}_co"]):
            kb.data[int(i)].co = tuple(float(v) for v in c)
        kb.value = 0.0
        names.append(n)
    return names
