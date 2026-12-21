"""A source clip (art_src/characters/anim/<name>/) -> a grip file for sprite_vox*.py and head_track.py (--grip_file):
actions `<clip>__<cls>` (the rig), `<item>__<clip>__<cls>` (the held items) and, male, `<clip>__<cls>__fist`.

blender -b --factory-startup --python tools/blender/char_pipeline/clip_bake.py -- <female|male> <src.blend> <clip> --cls=1h
        --items=<item>[=<source prop>|=@Right],... --out=<grip.blend> [--right_from=<src.blend>:<clip>] [--item_from=<grip>:<item>]

An item takes the per-frame matrices of the prop of its own name in <src>.json (`=prop`: another prop's, e.g.
quarterstaff=bardiche), or with `=@Right` rides the right hand of the clip as the grip scripts hold it.
--left_from=<grip>:<action>:<item> takes the left arm (collar bone to fingers) and that item from a grip file's action: the
spell focus beside the book class's cast (the book stays in the left hand).
--fist=LR|L|R|none: which male hands are closed (default both; the focus clip none).
"""
import bpy, sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "meshy_anim"))
from mathutils import Matrix
sys.path.insert(0, HERE)
import rigkit as rk
import clip_fix as CF

ROOT = "A:/IdleRealm"
GLB = {"female": ROOT + "/art_src/characters/female/working/Rigged_Female_longarm.glb",
       "male": ROOT + "/reference_art/characters/Meshy/Outputs/Male Hero/Rigged Male with Animations.glb"}
R_ITEM = Matrix(((0, 1, 0), (0, 0, 1), (1, 0, 0))).to_4x4()
a = sys.argv[sys.argv.index("--") + 1:]
opt = {k: v for k, v in (x[2:].split("=", 1) for x in a if x.startswith("--"))}
sex, src, clip = a[0], a[1], a[2]
cls = opt.get("cls", "1h")
name = f"{clip}__{cls}"
rig = rk.Rig(GLB[sex])


def load_action(path, act):
    for x in list(bpy.data.actions):
        if x.name == act:
            x.name = act + "__shipped"
    with bpy.data.libraries.load(path) as (s, d):
        assert act in s.actions, "no action %s in %s: %s" % (act, path, list(s.actions))
        d.actions = [act]
    return d.actions[0]


def poses(act):
    return [rk.Pose.from_frame(rig, act.name, f) for f in range(int(act.frame_range[1]) + 1)]


main = load_action(src, clip)
data = json.load(open(src[:-6] + ".json")) if os.path.exists(src[:-6] + ".json") else {"props": {}}
P = poses(main)
left = None
if opt.get("left_from"):
    lsrc, lact, litem = opt["left_from"].rsplit(":", 2)
    other = load_action(lsrc, lact)
    Q = poses(other)
    with bpy.data.libraries.load(lsrc) as (s_, d_):
        d_.actions = [f"{litem}__{lact}"]
    probe = bpy.data.objects.new("probe", None)
    bpy.context.scene.collection.objects.link(probe)
    probe.rotation_mode = "QUATERNION"
    probe.animation_data_create()
    probe.animation_data.action = d_.actions[0]
    if d_.actions[0].slots:
        probe.animation_data.action_slot = d_.actions[0].slots[0]
    mats = []
    for f, p in enumerate(P):
        g = round(f * (len(Q) - 1) / max(1, len(P) - 1))
        for b in list(Q[g].Q):
            if b.startswith("Left") and not b.startswith(("LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToe")):
                p.Q[b] = Q[g].Q[b]
        bpy.context.scene.frame_set(g)
        bpy.context.view_layer.update()
        mats.append(probe.matrix_world.copy())
    left = (litem, mats)
items = []
for spec in [x for x in opt.get("items", "").split(",") if x] + ([left[0]] if left else []):
    it, _, prop = spec.partition("=")
    ob = bpy.data.objects.new(it, None)
    bpy.context.scene.collection.objects.link(ob)
    ob.rotation_mode = "QUATERNION"
    items.append((ob, it, prop or it))
for it, iname, _ in items:
    it.animation_data_create()
    it.animation_data.action = bpy.data.actions.new(f"{iname}__{name}")
mats = {}
for it, iname, prop in items:
    if prop == "@Right":
        mats[iname] = [p.held("Right") @ R_ITEM for p in P]
    elif left and iname == left[0]:
        mats[iname] = left[1]
    else:
        src_ = data["props"][prop]
        mats[iname] = [Matrix(src_[min(f, len(src_) - 1)]) for f in range(len(P))]
def left_frame(p):
    return Matrix.Translation(p.pos("LeftHand")) @ p.q("LeftHand").to_4x4()


held_left = {"tongs": [left_frame(p).inverted() @ m for p, m in zip(P, mats["tongs"])]} if "tongs" in mats else {}
if (sex, clip) in CF.CLEAR:
    groups, names = CF.CLEAR[sex, clip]
    for it, _, _ in items:          # free the item names for the models
        it.name = "empty_" + it.name
    with bpy.data.libraries.load(ROOT + "/art_src/characters/items/working/items_sized.blend") as (s_, d_):
        d_.objects = list(names)
    meshes = list(d_.objects)
    hold = list(mats[items[0][1]])
    for sides, carry in groups:
        CF.clear(rig, P, mats, sides, carry, meshes, hold, f"{sex} {clip}")
    for o in meshes:
        bpy.data.objects.remove(o)
    for it, iname, _ in items:
        it.name = iname
for n_, rel_ in held_left.items():          # what the left hand holds goes where the hand went
    mats[n_] = [left_frame(p) @ r for p, r in zip(P, rel_)]
if clip in CF.GROUND:
    CF.ground(rig, P, mats)
act = rig.new_action(name + "__new", len(P))
# (after CF: its posing detaches the armature's action)
for f, p in enumerate(P):
    rig.key(p, f)
    for it, iname, _ in items:
        rk.key_matrix(it, mats[iname][f], f)
main.name = clip + "__src"
act.name = name
keep = {act} | {it.animation_data.action for it, _, _ in items}
sk = rig.body.data.shape_keys
if not rig.fingers and sex == "male":        # the male has no finger bones: closed fists (sprite_vox_x.py)
    sys.path.insert(0, HERE)
    import cpkit as C
    C.BODY = None
    keys = C.add_fist_keys(rig.body, sex)
    sk = rig.body.data.shape_keys
    fist = opt.get("fist", "none" if clip == "focus" else "LR")      # focus: open palm under the orb
    for k in keys:
        for f in (0, len(P) - 1):
            sk.key_blocks[k].value = 1.0 if k[-1] in fist else 0.0
            sk.key_blocks[k].keyframe_insert("value", frame=f)
    sk.animation_data.action.name = name + "__fist"
    keep.add(sk.animation_data.action)
os.makedirs(os.path.dirname(os.path.abspath(opt["out"])), exist_ok=True)
assert [c for l in act.layers for t in l.strips for b_ in t.channelbags for c in b_.fcurves], "no keys on the arm action"
bpy.data.libraries.write(os.path.abspath(opt["out"]), keep, fake_user=True)
print("GRIP SAVED %s: %d frames, %s" % (opt["out"], len(P), sorted(x.name for x in keep)), flush=True)
