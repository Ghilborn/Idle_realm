"""blender -b --python fish_prep6.py -- <female|male> <dir with <anim>_action.blend, <anim>_audit.json, <anim>_bend.json from fish_work.py> <out fish_grip.blend>
Same as build/classes_chain/fish_prep.py (the approved-fishing grip file for the sprite pipeline: `Meshy_<anim>__fish` arm actions, male
`__fist` shape-key actions and the rod's per-frame `fishing_rod__Meshy_<anim>__fish`), but reads this agent's re-solved clips
(female on the long-arm body: set CP_BODY=longarm), the rod held at the same grip angle (env FANG) and the droop json written by fish_work.py.
Writes <out>, and <dir>/fish_bend_<sex>.json (the --bend file of sprite_vox_x.py)."""
import bpy, sys, os, json
sys.path[:0] = ["A:/IdleRealm/tools/blender/meshy_anim", "A:/IdleRealm/tools/blender/char_pipeline"]
import rigkit as rk
import bodies
from mathutils import Matrix
sex, AR, OUT = sys.argv[sys.argv.index("--") + 1:][:3]
G = {"female": "A:/IdleRealm/reference_art/characters/Meshy/Outputs/Female Hero/Rigged Female with Animations.glb",
     "male": "A:/IdleRealm/reference_art/characters/Meshy/Outputs/Male Hero/Rigged Male with Animations.glb"}[sex]
G = bodies.resolve(G)
ANGLE = float(os.environ.get("FANG", rk.GRIP_ANGLE))
ANIMS = ["fish", "fish_wait", "fish_nibble", "fish_fight", "fish_hoist", "fish_carry"]
rig = rk.Rig(G)
for n in ANIMS:
    with bpy.data.libraries.load(f"{AR}/{n}_action.blend") as (s, d):
        d.actions = list(s.actions)
    for a in d.actions: a.use_fake_user = True
with bpy.data.libraries.load("A:/IdleRealm/art_src/characters/items/working/items_sized.blend") as (s, d):
    d.objects = ["fishing_rod"]
rod = d.objects[0]; bpy.context.scene.collection.objects.link(rod); rod.parent = None; rod.rotation_mode = "QUATERNION"
R_ITEM = Matrix(((0, 1, 0), (0, 0, 1), (1, 0, 0))).to_4x4()
bend, keep = {}, set()
for n in ANIMS:
    act = bpy.data.actions[f"Meshy_{n}"]; N = int(act.frame_range[1]) + 1
    new = f"Meshy_{n}__fish"; act.name = new; keep.add(act)
    fa = bpy.data.actions.get(f"Meshy_{n}_fist")
    if fa: fa.name = new + "__fist"; keep.add(fa)
    ra = bpy.data.actions.new(f"fishing_rod__{new}")
    rod.animation_data_create(); rod.animation_data.action = ra; keep.add(ra)
    for f in range(N):
        P = rk.Pose.from_frame(rig, new, f)
        rk.key_matrix(rod, P.held("Right", angle=ANGLE) @ R_ITEM, f)
    bend.update(json.load(open(f"{AR}/{n}_bend.json")))
    print("FISHPREP", sex, n, N, "frames", flush=True)
json.dump(bend, open(f"{AR}/fish_bend_{sex}.json", "w"))
bpy.data.libraries.write(OUT, keep, fake_user=True)
print("FISHPREP SAVED", sorted(a.name for a in keep))
