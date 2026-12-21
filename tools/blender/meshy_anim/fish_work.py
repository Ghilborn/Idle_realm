"""Mining (pickaxe) and fishing (rod) work animations for the Meshy rigged .glb bodies, female and male.

  blender -b --python tools/blender/meshy_anim/tool_work.py -- <glb> <out dir> <anim> [check|gif]
  blender -b --python tools/blender/meshy_anim/tool_work.py -- <glb> <out dir> export <anim,anim,...> <out.glb>

anim: mine | fish | fish_wait | fish_nibble | fish_fight | fish_hoist | fish_carry  (the game's names,
      scripts/hero/hero_sprites.gd WEAPON_ANIM / FISH_ANIMS; poses and timing mirror tools/blender/hero_anims.py)
check: solve, key and audit only.  gif: the same, then every frame from 3 views (front, her right side, 45 deg
behind from her left) into <out dir>/<anim>/ and the new action saved to <out dir>/<anim>_action.blend
(it refuses to render while the audit fails).  export: one .glb with the model's own actions and the saved
new ones (a NEW file; sources are never written).
Afterwards (system Python): python tools/blender/meshy_anim/review_gif.py ...

Built on the create_body_animation pattern (rigkit only; the props lead; Rig.audit is the gate):
- Both tools are held in two hands on ONE handle, like two_hand_sword_slash.py: the right (lead) hand at the
  item's grip (items_sized.blend origin), the left hand SEP further down the handle toward the butt, palms facing
  round it. The handle swings in one plane tilted TILT off vertical (th 0 = up, 90 = forward level), az turns
  that plane about the vertical. Per key the grip slides until both arms fit (deviation AND flexion per wrist),
  per frame the grip is corrected and smoothed, then both wrists are searched (no flicks).
- mine: the pick strikes a rock that is placed FROM the impact pose (where the pick point lands).
- fishing: the rod tip droops by shape keys (bend toward the world's down), a line runs from the tip to the
  bobber / fish. fish_carry re-poses only the right arm on the body's own Run_03 clip (Pose.from_frame).
- the male has no finger bones: his fist is the fist_L / fist_R shape key (cpkit.add_fist_keys), keyed per frame.
"""
import bpy, sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "char_pipeline"))
from mathutils import Vector, Matrix
import rigkit as rk
from rigkit import D, nrm, wrist_from_grip, forearm_line
argv = sys.argv[sys.argv.index('--') + 1:]
GLB, OUT, ANIM = argv[0], os.path.abspath(argv[1]), argv[2]
MODE = argv[3] if len(argv) > 3 else 'check'
SEX = 'male' if 'Male' in os.path.basename(GLB) else 'female'
import bodies
GLB = bodies.resolve(GLB)      # env CP_BODY=longarm: the long-arm base glb (default unchanged)
os.makedirs(OUT, exist_ok=True)
POLE = os.environ.get('TW_POLE') == '1' and ANIM == 'chop'      # pole-class two-hand chop (bardiche, quarterstaff, magic staff)
ACT = 'pole_chop' if POLE else ANIM                              # the clip / file name
CHOP_ANGLE = float(os.environ.get('TW_ANGLE', '65')) if ANIM == 'chop' else float(os.environ.get('FANG', rk.GRIP_ANGLE)) if ANIM.startswith('fish') else rk.GRIP_ANGLE     # chop: the hand line is 40 deg off the shaft (a swung axe), not the 65 of a hammer grip


def grip_frame(side, H, pn):
    return rk.grip_frame(side, H, pn, angle=CHOP_ANGLE)


rig = rk.Rig(GLB)
problems = rig.check()
if problems:
    raise SystemExit("rig check failed: %s" % problems)

# ------------------------------------------------------------------ export mode: gather the saved actions
if ANIM == 'export':
    names, dest = MODE.split(','), argv[4]
    for n in names:
        with bpy.data.libraries.load(os.path.join(OUT, n + '_action.blend')) as (src, dst):
            dst.actions = list(src.actions)
        for a in dst.actions:
            a.use_fake_user = True
            print("EXPORT loaded action %s (%d..%d)" % (a.name, a.frame_range[0], a.frame_range[1]))
    if rig.arm.animation_data is None:
        rig.arm.animation_data_create()
    fists = [a for a in bpy.data.actions if a.name.endswith('_fist')]
    if not fists:
        rig.arm.animation_data.action = bpy.data.actions['Meshy_' + names[0]]
        rig.export(dest)
        raise SystemExit(0)
    # the male's fists are shape-key actions: every clip goes on its own NLA track (one track per name on the armature
    # and, for the new clips, on the body's shape keys) and the export merges the tracks of one name into one animation
    import cpkit as C
    C.add_fist_keys(rig.body, SEX)
    sk = rig.body.data.shape_keys
    sk.animation_data_create()
    rig.arm.animation_data.action = None
    for a in [a for a in bpy.data.actions if not a.name.endswith('_fist')]:
        tr = rig.arm.animation_data.nla_tracks.new(); tr.name = a.name
        tr.strips.new(a.name, int(a.frame_range[0]), a)
    for a in fists:
        tr = sk.animation_data.nla_tracks.new(); tr.name = a.name[:-5]
        st = tr.strips.new(a.name, int(a.frame_range[0]), a)
        print("EXPORT fist track %s slot %s" % (tr.name, getattr(st, 'action_slot', None)))
    bpy.ops.object.select_all(action='DESELECT')
    rig.arm.select_set(True); rig.body.select_set(True)
    bpy.context.view_layer.objects.active = rig.arm
    bpy.ops.export_scene.gltf(filepath=dest, use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS',
                              export_force_sampling=True, export_morph=True, export_morph_animation=True)
    print("EXPORTED %s" % dest)
    raise SystemExit(0)

FIST_KEYS = []
if not rig.fingers:
    import cpkit as C
    FIST_KEYS = C.add_fist_keys(rig.body, SEX)
    print("FIST keys", FIST_KEYS)
S = rig.height / 1.90                     # key grip positions are designed on the 1.90 m bodies
# mining (opus round 4): grips are designed on the female's shoulders and arms and scaled for this body's own arm
# length about its own shoulders (the male's arms are 17 % longer: the same pose at his scale kept his elbows bent
# and raised)
SHM_F, ARM_F = Vector((0.0, 0.148, 1.544)), 0.442
SHM = (rig.RH['RightArm'] + rig.RH['LeftArm']) / 2
ARM_S = sum(rig.L['Right']) / ARM_F
SIDES = rk.SIDES

# ------------------------------------------------------------------ the item (sized, approved)
MINEISH = ('mine', 'chop')          # the two-hand overhead swings (chop: owner 2026-12-18, axe edge / pick point lead)
ITEM = os.environ.get('TW_ITEM') or ('bardiche' if POLE else 'pickaxe' if ANIM == 'mine' else 'battle_axe' if ANIM == 'chop' else 'fishing_rod')
with bpy.data.libraries.load("A:/IdleRealm/art_src/characters/items/working/items_sized.blend") as (src, dst):
    dst.objects = [ITEM]
item = dst.objects[0]
bpy.context.scene.collection.objects.link(item)
item.parent = None
item.rotation_mode = 'QUATERNION'
R_ITEM = Matrix(((0, 1, 0), (0, 0, 1), (1, 0, 0))).to_4x4()   # item frame (Z handle, X knuckles) -> held frame
ICO = [v.co.copy() for v in item.data.vertices]
ZMIN, ZMAX = min(c.z for c in ICO), max(c.z for c in ICO)
TIP_I = max(range(len(ICO)), key=lambda i: ICO[i].z)
if ANIM == 'chop':
    # one arm solution for every chop item (axe, wood axe, pickaxe, hammer, staff): left fist 12 cm down the shaft
    XOFF, SEP, HEAD_Z = 0.0, float(os.environ.get('TW_HAND', '0.18' if POLE else '0.13')), 0.50
    PTS = [(ZMIN, 0), (0.1, 0), (0.25, 0), (0.4, 0), (HEAD_Z, 0), (HEAD_Z, 0.13), (HEAD_Z, -0.13)]
    if POLE:      # every pole item: points along a 2.2 m shaft and the blade width of the bardiche head
        PTS = [(z_ / 10.0, 0) for z_ in range(-1, 12, 3)] + [(0.9, 0.18), (0.9, -0.18)]
elif ITEM == 'pickaxe':
    # shaft on the grip line; left fist at the butt (13.5 cm below the grip, 3.5 cm from the end); head centre.
    # The right hand slides down the shaft into the strike (key 'slide', m below the grip; owner 2026-12-16 round 3)
    XOFF, SEP, HEAD_Z = 0.0, 0.135, 0.585
    PTS = [(ZMIN, 0), (0.1, 0), (0.25, 0), (0.4, 0), (HEAD_Z, 0), (HEAD_Z, 0.21), (HEAD_Z, -0.21), (HEAD_Z, 0.11), (HEAD_Z, -0.11)]
else:
    # the rod's shaft runs 5.5 cm off the grip toward item -X (the reel hangs on +X); the left fist holds the butt
    XOFF, SEP = -0.055, float(os.environ.get('FSEP', '0.15'))
    PTS = [(ZMIN + 0.02, XOFF), (0.14, 0.06), (0.35, XOFF), (0.6, XOFF), (0.9, XOFF), (1.2, XOFF), (1.5, XOFF), (ZMAX, XOFF)]
print("ITEM %s z %.3f..%.3f, %d vertices" % (ITEM, ZMIN, ZMAX, len(ICO)))


def add_bend_keys():
    """four shape keys that droop the rod tip by 1 rad (a circular arc above the reel) toward item +X, -X, +Y, -Y"""
    z0, xc = 0.32, XOFF
    k = 1.0 / (ZMAX - z0)
    item.shape_key_add(name='Basis', from_mix=False)
    keys = {}
    Z = Vector((0, 0, 1))
    for nm, dvec in (('px', Vector((1, 0, 0))), ('nx', Vector((-1, 0, 0))), ('py', Vector((0, 1, 0))), ('ny', Vector((0, -1, 0)))):
        kb = item.shape_key_add(name='bend_' + nm, from_mix=False)
        for i, c in enumerate(ICO):
            if c.z <= z0:
                continue
            ph = k * (c.z - z0)
            off = Vector((c.x - xc, c.y, 0.0))
            od = off.dot(dvec)
            perp = off - dvec * od
            centre = Vector((xc, 0, z0)) + dvec * (1 - math.cos(ph)) / k + Z * math.sin(ph) / k
            kb.data[i].co = centre + perp + od * (dvec * math.cos(ph) - Z * math.sin(ph))
        kb.value = 0.0
        keys[nm] = kb
    return keys


BEND = add_bend_keys() if ITEM == 'fishing_rod' else {}

# ------------------------------------------------------------------ anim specs
DEF = dict(th=40.0, az=0.0, G=(-0.10, -0.32, 1.10), roll=0.0, dr=0.0, dl=-6.0, lean=3.0, yaw=0.0, dip=0.02, side=0.0,
           rc=0.06, lc=0.04, hp=10.0, hy=0.0, bend=0.3, end=(0.0, 0.0, 0.0), fly=1.0, slide=0.0)


def key(**kw):
    k = dict(DEF)
    k.update(kw)
    return k


FISH = ANIM.startswith('fish')
CYCLIC, HOLDS, EDGE_KEYS, COPY, K, STRIKE = True, set(), set(), {}, {}, set()
ROLL_W, MARGIN, ROLL_MAX = 0.0008, (0.15 if POLE else 0.10), 75.0
if ANIM in MINEISH:
    ROLL_MAX = 179.0      # the fists turn on the shaft through the swing (palms across it at the strike)
FISH_FEET = {'Left': (Vector((0.13, -0.08, rig.RH['LeftFoot'].z)), 6.0),
             'Right': (Vector((-0.16, 0.07, rig.RH['RightFoot'].z)), -16.0)}
FEET = FISH_FEET
BOB = (-0.25, -2.6, 0.0)                    # where the bobber floats (the water)
WAIT = dict(th=42, G=(-0.10, -0.33, 1.12), dr=4, dl=-6, lean=4, yaw=-6, dip=0.025, rc=0.06, lc=0.04, hp=10, hy=2, bend=0.3, end=BOB)
if ANIM == 'chop':
    # overhead chop (owner 2026-12-18): both hands raise the tool high behind the shoulder, a fast arc down through the front,
    # the head low ahead of her at the strike (edge / point leading: the item's own roll about the shaft is solved after
    # the arms, see ITEM_ROLL), a short hold, recover. 24 frames, a loop that starts and ends on the high windup.
    N, TILT = (28, 0.0) if POLE else (24, 0.0)
    FEET = {'Left': (Vector((0.16, -0.15, rig.RH['LeftFoot'].z)), 8.0),
            'Right': (Vector((-0.19, 0.13, rig.RH['RightFoot'].z)), -22.0)}
    HAND_UP = 0.1 if POLE else float(os.environ.get('TW_HAND', '0.13'))                      # the right (upper) hand sits this far above the item's origin, the left the same below: 26 cm apart

    def hk(th, rh):
        """item origin for the right hand at rh (female world coordinates) with the handle at th"""
        up_ = nrm((-math.sin(D(TILT)), 0, math.cos(D(TILT)))); fw_ = Vector((0, -1, 0))
        return tuple(Vector(rh) - HAND_UP * nrm(math.cos(D(th)) * up_ + math.sin(D(th)) * fw_))

    def ck(th, rh, **kw):
        kw.setdefault('slide', -HAND_UP)
        return key(th=th, G=hk(th, rh), **kw)
    # overhead chop, redesigned 2026-12-19 after the owner's frame review: hands above and a little behind the head with the
    # elbows up and out, the tool leaning back over the shoulder; a fast arc; arms out forward-down, the head low in front
    HX = float(os.environ.get('TW_X', '-0.005'))
    SV = (float(os.environ.get('TW_TH_M' if SEX == 'male' and 'TW_TH_M' in os.environ else 'TW_TH', '150')), (HX, float(os.environ.get('TW_Y_M' if SEX == 'male' and 'TW_Y_M' in os.environ else 'TW_Y', '-0.34')), float(os.environ.get('TW_Z', '1.14'))), float(os.environ.get('TW_LEAN_M' if SEX == 'male' and 'TW_LEAN_M' in os.environ else 'TW_LEAN', '30')), 0.12)
    RL = float(os.environ.get('TW_ROLL', '20'))      # one grip roll about the shaft for the whole swing (no palm flips)
    K = {
        0:  ck(40,  (HX, -0.18, 1.34), roll=RL, dr=4, dl=-4, lean=4, yaw=-8, dip=0.040, rc=0.20, lc=0.16, hp=6, hy=4),
        2:  ck(-10, (HX, 0.02, 1.70),  roll=RL, dr=14, dl=2, lean=-2, yaw=-12, dip=0.032, rc=0.34, lc=0.30, hp=3, hy=5),
        4:  ck(-48, (HX, 0.14, 1.94),  roll=RL, dr=16, dl=10, lean=-8, yaw=-18, dip=0.025, rc=0.46, lc=0.40, hp=0, hy=6),
        5:  ck(-30, (HX, 0.07, 1.88),  roll=RL, dr=10, dl=6, lean=-2, yaw=-12, dip=0.040, rc=0.40, lc=0.34, hp=4, hy=6),
        6:  ck(20,  (HX, -0.08, 1.62), roll=RL, dr=2, dl=-2, lean=10, yaw=-4, dip=0.070, rc=0.24, lc=0.20, hp=10, hy=6),
        7:  ck(60,  (HX, -0.18, 1.46), roll=RL, dr=-2, dl=-4, lean=16, yaw=0, dip=0.080, rc=0.14, lc=0.10, hp=12, hy=6),
        8:  ck(100, (HX, -0.28, 1.28), roll=RL, dr=-6, dl=-8, lean=24, yaw=4, dip=0.100, rc=0.04, lc=0.02, hp=16, hy=6),
        9:  ck(SV[0], SV[1], roll=RL, dr=-8, dl=-10, lean=SV[2], yaw=6, dip=SV[3], rc=0.0, lc=0.0, hp=18, hy=6),
        11: ck(SV[0], SV[1], roll=RL, dr=-8, dl=-10, lean=SV[2], yaw=6, dip=SV[3], rc=0.0, lc=0.0, hp=19, hy=6),
        13: ck(120, (HX, -0.30, 1.24), roll=RL, dr=-8, dl=-10, lean=28, yaw=5, dip=0.110, rc=0.03, lc=0.02, hp=17, hy=5),
        16: ck(90, (HX, -0.26, 1.32), roll=RL, dr=-4, dl=-6, lean=20, yaw=0, dip=0.085, rc=0.10, lc=0.06, hp=13, hy=5),
        19: ck(66, (HX, -0.22, 1.37), roll=RL, dr=0, dl=-4, lean=12, yaw=-4, dip=0.060, rc=0.14, lc=0.10, hp=9, hy=4),
        21: ck(50, (HX, -0.19, 1.36), roll=RL, dr=2, dl=-4, lean=7, yaw=-6, dip=0.048, rc=0.17, lc=0.13, hp=7, hy=4),
    }
    if POLE:
        N, TILT = 28, 0.0
        # pole-class overhead chop: hands 50 cm apart near the butt (right hand leads toward the head), the pole raised over
        # her right shoulder, head end behind; a fast arc, the head end slams down ahead of her (hands at waist, pole 40 deg
        # below level, head end near the ground), hold, recover. The pole leans to her right (TILT) so its butt passes
        # beside, not through, her head.
        PX = float(os.environ.get('TW_PX', '-0.06'))
        SVP = (float(os.environ.get('TW_PTH', '125')), (PX - 0.02, float(os.environ.get('TW_PY', '-0.33')), float(os.environ.get('TW_PZ', '1.12'))), float(os.environ.get('TW_PLEAN', '30')), 0.12)
        AZ = float(os.environ.get('TW_AZ', '-12'))      # the strike plane turns to her right so a long butt passes beside her head
        K = {
            0:  ck(35,  (PX, -0.24, 1.45), roll=RL, dr=4, dl=-4, lean=4, yaw=-8, dip=0.040, rc=0.20, lc=0.16, hp=6, hy=4),
            3:  ck(float(os.environ.get('TW_P3TH', '10')),  (PX, -0.09, 1.60), roll=RL, dr=14, dl=2, lean=-2, yaw=-12, dip=0.032, rc=0.34, lc=0.30, hp=3, hy=5),
            6:  ck(-40, (PX, 0.20, 1.88),  roll=RL, dr=16, dl=10, lean=-8, yaw=-18, dip=0.025, rc=0.46, lc=0.40, hp=0, hy=6),
            7:  ck(-30, (PX, 0.15, 1.81),  roll=RL, dr=10, dl=6, lean=-2, yaw=-12, dip=0.040, rc=0.40, lc=0.34, hp=4, hy=6),
            9:  ck(30,  (PX, -0.21, 1.59), roll=RL, dr=2, dl=-2, lean=10, yaw=-4, dip=0.070, rc=0.24, lc=0.20, hp=10, hy=6),
            10: ck(55,  (PX, -0.33, 1.46), roll=RL, az=AZ * 0.4, dr=-4, dl=-6, lean=20, yaw=2, dip=0.090, rc=0.10, lc=0.06, hp=14, hy=6),
            11: ck(105, (PX, -0.36, 1.25), roll=RL, az=AZ * 0.8, dr=-8, dl=-10, lean=27, yaw=5, dip=0.105, rc=0.02, lc=0.0, hp=17, hy=6),
            12: ck(SVP[0], SVP[1], roll=RL, az=AZ, dr=-8, dl=-10, lean=SVP[2], yaw=6, dip=SVP[3], rc=0.0, lc=0.0, hp=18, hy=6),
            14: ck(SVP[0], SVP[1], roll=RL, az=AZ, dr=-8, dl=-10, lean=SVP[2], yaw=6, dip=SVP[3], rc=0.0, lc=0.0, hp=19, hy=6),
            16: ck(108, (PX, -0.31, 1.32), roll=RL, az=AZ * 0.8, dr=-6, dl=-8, lean=28, yaw=3, dip=0.105, rc=0.08, lc=0.05, hp=14, hy=5),
            19: ck(86,  (PX, -0.33, 1.36), roll=RL, az=AZ * 0.5, dr=-2, dl=-6, lean=16, yaw=-2, dip=0.070, rc=0.12, lc=0.08, hp=11, hy=5),
            22: ck(66,  (PX, -0.33, 1.44), roll=RL, az=AZ * 0.2, dr=2, dl=-4, lean=10, yaw=-6, dip=0.055, rc=0.16, lc=0.12, hp=8, hy=4),
            25: ck(46,  (PX, -0.28, 1.46), roll=RL, dr=3, dl=-4, lean=6, yaw=-7, dip=0.045, rc=0.19, lc=0.15, hp=6, hy=4),
        }
        HOLDS, EDGE_KEYS, COPY = {6, 12, 14}, {12, 14}, {14: 12}
    STRIKE = set()                      # the mining L-arm rules (forearm level, elbow 4 cm down) do not fit an extended-arm chop
    if not POLE:
        HOLDS, EDGE_KEYS, COPY = {4, 9, 11}, {9, 11}, {11: 9}
elif ANIM == 'mine':
    # pickaxe (hero_anims.MINE, 12 frames at 0.6 s): over the head, a 2-frame drop into the rock ahead, hold in the
    # rock while the body settles, wrench it out, rise. Loop of 24 frames at 24 fps (1.0 s).
    N, TILT = 24, 22.0          # the plane leans to her right: the pick passes beside the head, over the shoulder
    FEET = {'Left': (Vector((0.16, -0.15, rig.RH['LeftFoot'].z)), 8.0),       # front foot
            'Right': (Vector((-0.19, 0.13, rig.RH['RightFoot'].z)), -22.0)}   # back foot, turned out
    # opus round 5 (owner 2026-12-16 drawing): the L arm of a real two-handed swing on every frame the hands are below
    # the shoulders. Each upper arm hangs from the shoulder, the elbow is the arm's lowest point, the forearm runs
    # about level forward to the hands on the shaft; the trunk leans over the hands. The tool angle comes from the
    # wrists: cocked up (radial) while the hands drop to chest height with the head still high (f6-f7, the lag), then
    # released ulnar into the rock (f8) with the handle pointing down and forward. The lift (f18-f22) raises the hands
    # with the forearms rising and the handle turning up; above the shoulders the backswing (f0-f4) as before.
    K = {
        0:  key(th=18,  G=(-0.08, -0.30, 1.58), dr=8,   dl=4,   lean=6,  yaw=-14, dip=0.040, rc=0.18, lc=0.12, hp=8,  hy=4, slide=0.0),
        2:  key(th=0,   G=(-0.11, -0.26, 1.66), dr=14,  dl=0,   lean=1,  yaw=-16, dip=0.036, side=-2, rc=0.26, lc=0.18, hp=7, hy=5, slide=-0.03),
        4:  key(th=-24, G=(-0.13, -0.20, 1.64), dr=16,  dl=-8,  lean=-3, yaw=-20, dip=0.035, side=-3, rc=0.32, lc=0.22, hp=6, hy=6, slide=-0.06),
        6:  key(th=8,   G=(-0.08, -0.26, 1.52), dr=18,  dl=10,  lean=14, yaw=-4,  dip=0.060, rc=0.16, lc=0.10, hp=12, hy=6, slide=0.0),
        7:  key(th=44,  G=(-0.10, -0.22, 1.24), roll=-60,  dr=-4,  dl=-4,  lean=26, yaw=4,   dip=0.090, side=1, rc=0.06, lc=0.04, hp=16, hy=6, slide=0.04),
        8:  key(th=130, G=(-0.08, -0.29, 1.25), roll=-155, dr=-14, dl=-12, lean=34, yaw=8,   dip=0.120, side=2, rc=0.0, lc=0.0, hp=18, hy=6, slide=0.07),
        12: key(th=130, G=(-0.08, -0.29, 1.25), roll=-155, dr=-14, dl=-12, lean=34, yaw=8,   dip=0.120, side=2, rc=0.0, lc=0.0, hp=19, hy=6, slide=0.07),
        15: key(th=120, G=(-0.10, -0.27, 1.27), roll=-150, dr=-14, dl=-12, lean=31, yaw=6,   dip=0.110, side=1, rc=0.02, lc=0.01, hp=17, hy=5, slide=0.06),
        18: key(th=110, G=(-0.12, -0.22, 1.33), roll=-140, dr=-14, dl=-12, lean=26, yaw=3,   dip=0.090, rc=0.05, lc=0.03, hp=15, hy=5, slide=0.05),
        19: key(th=104, G=(-0.13, -0.23, 1.31), roll=-145, dr=-14, dl=-10, lean=22, yaw=0,   dip=0.080, rc=0.08, lc=0.05, hp=13, hy=5, slide=0.04),
        20: key(th=52,  G=(-0.14, -0.26, 1.33), roll=-45,  dr=-10, dl=-8,  lean=18, yaw=-2,  dip=0.070, rc=0.10, lc=0.06, hp=12, hy=5, slide=0.03),
        22: key(th=36,  G=(-0.16, -0.28, 1.40), roll=-60,  dr=-6,  dl=0,   lean=11, yaw=-8,  dip=0.050, rc=0.14, lc=0.09, hp=10, hy=4, slide=0.01),
    }
    STRIKE = set(range(7, 19))      # owner: strike / hold frames that must show the L arm (rigkit audit strike=)
    HOLDS, EDGE_KEYS, COPY = {4, 8, 12}, {8, 12}, {12: 8}
elif ANIM == 'fish':
    # the cast (hero_anims.FISH): from the waiting pose load the rod back over the right shoulder, whip it forward
    # past level, settle back to the waiting pose. Plays once, 16 frames (0.67 s).
    N, TILT, CYCLIC = 16, 14.0, False
    K = {
        0:  key(**WAIT),
        4:  key(th=-18, G=(-0.15, -0.20, 1.52), dr=18, dl=-10, lean=-4, yaw=-22, dip=0.030, side=-3, rc=0.30, lc=0.18, hp=4, hy=8, bend=0.15, end=BOB, fly=0.0),
        6:  key(th=28,  G=(-0.12, -0.29, 1.50), dr=8,  dl=-4,  lean=5, yaw=-10, dip=0.038, side=-1, rc=0.22, lc=0.14, hp=8, hy=7, bend=0.5, end=BOB, fly=0.0),
        7:  key(th=58,  G=(-0.08, -0.36, 1.40), dr=0,  dl=-2, lean=12, yaw=0,   dip=0.045, rc=0.16, lc=0.10, hp=10, hy=6, bend=0.75, end=BOB, fly=0.0),
        9:  key(th=82,  G=(-0.06, -0.40, 1.22), dr=-14, dl=-3, lean=15, yaw=6,  dip=0.050, side=1, rc=0.08, lc=0.06, hp=12, hy=6, bend=0.45, end=BOB, fly=0.5),
        11: key(th=64,  G=(-0.08, -0.37, 1.18), dr=-8, dl=-3, lean=10, yaw=1, dip=0.040, rc=0.07, lc=0.05, hp=11, hy=4, bend=0.38, end=BOB),
        12: key(th=56,  G=(-0.09, -0.35, 1.15), dr=-4, dl=-3, lean=7, yaw=-2,   dip=0.032, rc=0.06, lc=0.04, hp=11, hy=3, bend=0.32, end=BOB),
        15: key(**WAIT),
    }
    HOLDS = {4, 15}
    ROLL_W = 0.004
elif ANIM == 'fish_wait':
    # still, breathing: the rod bobs a little (hero_anims fish_wait, 1.6 s loop); 36 frames
    N, TILT = 36, 14.0
    K = {0: key(**WAIT),
         18: key(**dict(WAIT, th=44, G=(-0.10, -0.33, 1.125), lean=4.8, dip=0.029, hp=10.5, bend=0.33))}
    ROLL_W = 0.004
elif ANIM == 'fish_nibble':
    # a fish nibbles: the tip ticks down twice, the hands answer with a small lift (0.6 s loop); 14 frames
    N, TILT = 14, 14.0
    bob2 = (BOB[0], BOB[1], BOB[2] - 0.06)
    K = {0: key(**WAIT),
         3: key(**dict(WAIT, th=47, bend=0.85, end=bob2, G=(-0.10, -0.335, 1.11))),
         6: key(**dict(WAIT, th=42, bend=0.5)),
         10: key(**dict(WAIT, th=49, bend=0.95, end=bob2, G=(-0.10, -0.335, 1.105), lean=5, hp=11)),
         12: key(**dict(WAIT, th=43, bend=0.45))}
    ROLL_W = 0.004
elif ANIM == 'fish_fight':
    # fighting the fish (0.5 s loop, 12 frames): leaning back, the rod high and bent, pulled side to side
    N, TILT = 12, 14.0
    fx = lambda dx, dz: (BOB[0] + dx, BOB[1] + 0.6, BOB[2] + dz)
    K = {0: key(th=22, az=6,  G=(-0.11, -0.28, 1.24), dr=8, dl=-6, lean=-8,  yaw=-2, dip=0.050, rc=0.14, lc=0.10, hp=8, hy=4, bend=1.0, end=fx(0.25, -0.05)),
         3: key(th=16, az=0,  G=(-0.11, -0.26, 1.30), dr=10, dl=-6, lean=-11, yaw=-6, dip=0.060, rc=0.18, lc=0.12, hp=8, hy=2, bend=1.15, end=fx(0.0, -0.10)),
         6: key(th=22, az=-6, G=(-0.10, -0.28, 1.24), dr=8, dl=-6, lean=-8,  yaw=-10, dip=0.050, rc=0.14, lc=0.10, hp=8, hy=0, bend=1.0, end=fx(-0.25, -0.05)),
         9: key(th=26, az=0,  G=(-0.10, -0.29, 1.20), dr=6, dl=-6, lean=-6,  yaw=-6, dip=0.045, rc=0.12, lc=0.08, hp=9, hy=2, bend=0.9, end=fx(0.0, 0.0))}
    ROLL_W = 0.004
elif ANIM == 'fish_hoist':
    # landing it (0.5 s, plays once, 12 frames): from the fight, sweep the rod up and back, the fish swings up out of
    # the water toward her, then settle with the fish hanging off the tip
    N, TILT, CYCLIC = 12, 14.0, False
    K = {0:  key(th=22, G=(-0.11, -0.28, 1.24), dr=8, dl=-6, lean=-8, yaw=-6, dip=0.050, rc=0.14, lc=0.10, hp=8, hy=2, bend=1.0, end=(BOB[0], BOB[1] + 0.6, -0.05)),
         3:  key(th=6,  G=(-0.12, -0.24, 1.36), dr=12, dl=-6, lean=-12, yaw=-8, dip=0.050, rc=0.22, lc=0.14, hp=6, hy=2, bend=1.05, end=(-0.25, -1.7, 0.5)),
         6:  key(th=-8, G=(-0.13, -0.21, 1.44), dr=16, dl=-8, lean=-10, yaw=-10, dip=0.040, side=-2, rc=0.28, lc=0.18, hp=5, hy=2, bend=0.6, end=(-0.3, -1.25, 1.3)),
         9:  key(th=10, G=(-0.12, -0.25, 1.34), dr=10, dl=-6, lean=-4, yaw=-6, dip=0.030, rc=0.18, lc=0.12, hp=6, hy=2, bend=0.4, end=(-0.3, -0.95, 1.6)),
         11: key(th=18, G=(-0.11, -0.27, 1.28), dr=8, dl=-6, lean=-1, yaw=-4, dip=0.025, rc=0.14, lc=0.10, hp=8, hy=2, bend=0.35, end=(-0.3, -0.95, 1.6))}
    HOLDS = {6, 11}
    ROLL_W = 0.004
elif ANIM == 'fish_carry':
    N, TILT = None, 10.0           # N from Run_03
else:
    raise SystemExit("unknown anim " + ANIM)
FG = [float(x) for x in os.environ.get('FG', '0,0,0').split(',')]
for k_ in K:
    if FISH and ANIM != 'fish_carry':
        K[k_]['G'] = tuple(Vector(K[k_]['G']) + Vector(FG))
        K[k_]['az'] += float(os.environ.get('FAZ', '0'))
    K[k_]['G'] = tuple(SHM + (Vector(K[k_]['G']) - SHM_F) * ARM_S) if ANIM in MINEISH else tuple(Vector(K[k_]['G']) * S)
FEET = {s: (Vector((FEET[s][0].x * S, FEET[s][0].y * S, FEET[s][0].z)), FEET[s][1]) for s in SIDES}


def plane(kk):
    """(H, plane normal) for a key: the handle direction in the tilted swing plane turned by az about the vertical"""
    up = nrm((-math.sin(D(TILT)), 0, math.cos(D(TILT))))
    fwd = Vector((0, -1, 0))
    n = nrm(up.cross(fwd))
    Rz = rk.Rz(D(kk['az']))
    H = nrm(math.cos(D(kk['th'])) * up + math.sin(D(kk['th'])) * fwd)
    return Rz @ H, Rz @ n


def body(P, kk):
    P.kk = kk
    lean = kk['lean']
    P.torso(lean=lean, yaw=kk['yaw'], side_bend=kk['side'],
            hip_shift=(0.012 * kk['side'] / 7.0, 0.035 * lean / 28.0, -kk['dip']),
            head_pitch=kk['hp'], head_yaw=kk['hy'])
    P.clavicle('Right', raise_=kk['rc'] * 0.55, forward=0.10)
    P.clavicle('Left', raise_=kk['lc'] * 0.55, forward=0.10)
    for s in SIDES:
        P.leg(s, FEET[s][0], FEET[s][1])


def handle_frame(H, n, roll):
    """the lead hand's palm normal and the item's working direction F for this handle and roll"""
    pn = rk.rot(H, D(roll)) @ n
    _, F, _, _, _ = grip_frame('Right', H, pn)
    return pn, F


def grips(H, n, G, roll, sides=('Right', 'Left'), slide=0.0):
    """(wrist, hand line, thumb, palm normal) per hand: right `slide` below the item's grip, left SEP down the shaft"""
    pn, F = handle_frame(H, n, roll)
    G = Vector(G)
    out = {}
    for side in sides:
        if side == 'Right':
            p, g = pn, G - slide * H
            if FISH and FRR:
                p = rk.rot(H, D(FRR)) @ p
        else:
            p, g = -pn, G + XOFF * F - SEP * H
            if FISH and FLR:
                p = rk.rot(H, D(FLR)) @ p
        if FISH and side == 'Left' and FANGL is not None:
            _, _, nn, d, t = rk.grip_frame(side, H, p, angle=FANGL)
        else:
            _, _, nn, d, t = grip_frame(side, H, p)
        out[side] = (wrist_from_grip(g, d, nn), d, t, nn)
    return out


DEV_RANGE, FLEX_RANGE = (-27.0, 22.0), (-42.0, 46.0)
FLR, FRR = float(os.environ.get('FLR', '0')), float(os.environ.get('FRR', '0'))     # per-hand grip roll offsets about the rod (deg)
FANGL = float(os.environ['FANGL']) if 'FANGL' in os.environ else None
FISH_ANY = ANIM.startswith('fish')

TRUE_ARM = os.environ.get('FA_TRUE', '1') == '1'
FARM_MARGIN = float(os.environ.get('FA_MARGIN', '0.006'))
if TRUE_ARM and FISH_ANY:
    import fish_strict as SA
    from mathutils.bvhtree import BVHTree
    import numpy as np
    _CLS = SA._classes(rig)
    _POLYS = SA._core_polys(rig, _CLS)
    _CAPS_N = set(SA._CAPS)
    _BNDV = set(SA._BND)

    def core_bvh(P):
        """BVH of the TRUE posed trunk / head / legs of this Pose (arms do not move it): built once per Pose"""
        bv = getattr(P, '_core', None)
        if bv is None:
            kk_ = getattr(P, 'kk', None)
            if kk_ is not None:
                P2 = rig.pose(); body(P2, kk_)
            else:
                P2 = P
            P2.apply()
            dgx = bpy.context.evaluated_depsgraph_get(); dgx.update()
            em = rig.body.evaluated_get(dgx).to_mesh()
            co = np.empty(len(em.vertices) * 3); em.vertices.foreach_get('co', co)
            rig.body.evaluated_get(dgx).to_mesh_clear()
            verts = [Vector(x) for x in co.reshape(-1, 3)]
            bv = (BVHTree.FromPolygons(verts, _POLYS, epsilon=0.0), verts)
            P._core = bv
        return bv


    def arm_viol(P, Sh, e, W, d):
        """metres by which the arm's samples (upper arm, forearm, fist) sit closer to the TRUE trunk than an arm radius allows"""
        bv = core_bvh(P)
        v = 0.0
        for k_, rad_ in ((0.35, 0.055), (0.6, 0.055), (0.85, 0.055), (1.0, 0.052)):
            v += max(0.0, rad_ + FARM_MARGIN - true_clear(bv, Sh + (e - Sh) * k_))
        for k_, rad_ in ((0.25, 0.05), (0.5, 0.048), (0.75, 0.046), (1.0, 0.046)):
            v += max(0.0, rad_ + FARM_MARGIN - true_clear(bv, e + (W - e) * k_))
        for k_ in (0.03, 0.07, 0.11):
            v += max(0.0, 0.045 + FARM_MARGIN - true_clear(bv, W + d * k_))       # the hand
        return v

    def true_clear(bv, pt):
        """signed distance (m) from pt to the trunk surface: negative = inside (not judged on a cap or an open rim)"""
        tree, verts = bv
        loc, nor, pi, dist = tree.find_nearest(pt, 0.4)
        if loc is None:
            return 0.4
        if pi in SA._CAPS or SA._on_rim(loc, pi, verts):
            return dist
        return dist if (pt - loc).dot(nor) >= 0 else -dist
FGW = float(os.environ.get('FGW', '2.5'))
FARM_NEED = float(os.environ.get('FA_NEED', '0.05'))
FARM_W = float(os.environ.get('FA_W', '30'))
FARM_IN = float(os.environ.get('FA_IN', '6'))
FARM_INMAX = float(os.environ.get('FA_INMAX', '0.03'))
if ANIM == 'chop':       # the measured angles run 5-9 deg past the searched ones: keep the search inside the audit's limits
    DEV_RANGE, FLEX_RANGE = (-24.0, 15.0), ((-34.0, 44.0) if SEX == 'male' else (-38.0, 44.0))
PREV_W = 0.006            # pull toward the previous frame's wrist (pass 3); mining's pass 3b pulls toward a smoothed path
# mining only (owner 2026-12-16: elbows raised at the swing-down, f07); the approved fishing solve is left as it was
ELBOW_W = 0.03 if ANIM in MINEISH else 0.0
PREV_ROLL = None
ELBOW_OUT = float(os.environ.get('TW_OUT', '0.16'))
TWIST_FREE = float(os.environ.get('TW_TWIST', '25'))       # chop: a hand turns at most this much (half-twist deg) on its forearm before it costs
CUR_STRIKE = False        # the frame or key being solved is a strike / hold frame (mining)


def frange(lo, hi, step):
    return [lo + i * step for i in range(int((hi - lo) / step) + 1)]


def arm_cost(P, side, W, d, t, n, dev_want, vols, prev=None, fine=False):
    """search one wrist's deviation and flexion (two_hand_sword_slash.arm_cost). Returns (cost, dev, flex, fit error)"""
    Sh, (L1, L2) = P.pos(side + 'Arm'), rig.L[side]

    def cost(dev, flex):
        fd = forearm_line(d, t, dev, flex, n)
        e = W - L2 * fd
        up = e - Sh
        c = 10.0 * abs(up.length - L1)
        bend = math.degrees(up.angle(fd))
        c += 0.004 * (max(0.0, 32 - bend) + max(0.0, bend - 124))
        c += 0.0025 * abs(dev - dev_want) + 0.007 * abs(flex)
        if ANIM == 'chop':
            c += 0.04 * max(0.0, dev - 8.0) + 0.03 * max(0.0, -dev - 14.0)
        c += 0.012 * max(0.0, abs(dev + 2.5) - 12) + 0.006 * max(0.0, abs(flex - 2.0) - 20)
        if prev:
            c += PREV_W * (abs(dev - prev[0]) + abs(flex - prev[1]))
        if ELBOW_W and W.z < Sh.z:     # the owner's L arm (rigkit audit 'elbow_down', 'strike_elbow', 'forearm_pitch')
            dr = rk.elbow_drop(Sh, e, W)
            if dr is not None:
                want = 6.0 if CUR_STRIKE else 3.5
                c += (1.2 if ANIM == 'chop' else 0.3) * max(0.0, want - 100.0 * dr)
            if CUR_STRIKE:
                c += 0.05 * max(0.0, abs(rk.forearm_pitch(e, W)) - 22.0)
            # the upper arm hangs from its shoulder: the elbow stays out under it, not tucked in front of the chest
            inward = (e.x - Sh.x) if side == 'Right' else (Sh.x - e.x)
            c += 4.0 * max(0.0, inward - 0.07)
        if ANIM == 'chop' and W.z > Sh.z + 0.05:     # hands overhead: elbows up and OUT (never in front of the face)
            out_ = (Sh.x - e.x) if side == 'Right' else (e.x - Sh.x)
            c += 6.0 * max(0.0, ELBOW_OUT - out_)
        P.arm_by_forearm(side, W, fd)
        ce = P.clearance(P.pos(side + 'ForeArm'), vols)[0]
        c += 5.0 * max(0.0, 0.035 - ce) + 40.0 * max(0.0, 0.015 - ce)
        if FISH and TRUE_ARM:      # arm surface vs the TRUE posed trunk / head / legs mesh: samples along the bones keep an arm radius
            c += FARM_W * arm_viol(P, Sh, e, W, d)
            inward = (e.x - Sh.x) if side == 'Right' else (Sh.x - e.x)
            c += FARM_IN * max(0.0, inward - FARM_INMAX)
        elif FISH:       # owner 2026-12-19 strict rule: the WHOLE arm (not just the elbow joint) stays out of the trunk, 80 % capsules + arm radius
            inward = (e.x - Sh.x) if side == 'Right' else (Sh.x - e.x)
            c += FARM_IN * max(0.0, inward - FARM_INMAX)
            for k_ in (0.3, 0.55, 0.8, 1.0):
                c += FARM_W * max(0.0, FARM_NEED - P.clearance(Sh + (e - Sh) * k_, vols)[0])
            for k_ in (0.25, 0.5, 0.75):
                c += FARM_W * max(0.0, FARM_NEED - P.clearance(e + (W - e) * k_, vols)[0])
        tw = rk.twist_deg(P.q(side + 'Shoulder').transposed() @ P.Q[side + 'Arm'], rig.DIR0[side + 'Arm'])
        if ELBOW_W:                # mining: the hand's twist on the forearm (Pose.hand gives the forearm half) under 84 deg
            rel = (P.Q[side + 'ForeArm'].transposed() @ rk.map2(rig.HAND0[side], rig.THUMB0[side], d, t)).to_quaternion()
            tau = 2 * math.atan2(Vector((rel.x, rel.y, rel.z)).dot(rig.DIR0[side + 'ForeArm']), rel.w)
            tau = tau - 2 * math.pi if tau > math.pi else tau
            c += 0.05 * max(0.0, abs(math.degrees(0.5 * tau)) - (TWIST_FREE if ANIM == 'chop' else 82.0))
        c += 0.003 * max(0.0, abs(tw) - 70) + 6.0 * max(0.0, abs(tw) - 88)
        return c

    best = None
    for dev in frange(DEV_RANGE[0], DEV_RANGE[1], 3.5 if fine else 4.9):
        for flex in frange(FLEX_RANGE[0], FLEX_RANGE[1], 4.4 if fine else 5.9):
            c = cost(dev, flex)
            if best is None or c < best[0]:
                best = (c, dev, flex)
    for step in ((1.5, 0.5, 0.15) if fine else (2.0,)):
        moved = True
        while moved:
            moved = False
            for ddev, dflex in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                dev, flex = best[1] + ddev * step, best[2] + dflex * step
                if not (DEV_RANGE[0] <= dev <= DEV_RANGE[1] and FLEX_RANGE[0] <= flex <= FLEX_RANGE[1]):
                    continue
                c = cost(dev, flex)
                if c < best[0] - 1e-7:
                    best, moved = (c, dev, flex), True
    fd = forearm_line(d, t, best[1], best[2], n)
    return best[0], best[1], best[2], (W - L2 * fd - Sh).length - L1


def prop_points(H, n, G, roll):
    _, F = handle_frame(H, n, roll)
    return [Vector(G) + H * h + F * f for h, f in PTS]


def prop_clear(P, H, n, G, roll, vols):
    return min(P.clearance(p, vols)[0] for p in prop_points(H, n, G, roll))


def fit_wrists(P, kk, H, n, G, roll, vols, prev, fine, sides=('Right', 'Left')):
    out, worst, total = {}, 0.0, 0.0
    hs = grips(H, n, G, roll, sides, kk.get('slide', 0.0))
    for side in sides:
        W, d, t, nn = hs[side]
        dev_want = kk['dr'] if side == 'Right' else kk['dl']
        c, dev, flex, err = arm_cost(P, side, W, d, t, nn, dev_want, vols, prev.get(side), fine=fine)
        out[side] = (dev, flex, err, W, d, t, nn)
        worst = max(worst, abs(err))
        total += c
    fit_wrists.total = total
    return out, worst


def pattern(cost, x, step, stop, scales):
    best = cost(x)
    while step > stop:
        moved = False
        for ax, sc in enumerate(scales):
            for sg in (1, -1):
                T = list(x); T[ax] += sg * step * sc
                c = cost(T)
                if c < best - 1e-6:
                    x, best, moved = T, c, True
        if not moved:
            step *= 0.5
    return x, best


def solve_keys():
    """slide each key's grip (and fist roll) until both arms fit and the wrists, fists and the tool clear her"""
    global CUR_STRIKE, PREV_ROLL
    PREV_ROLL = None
    for k in sorted(K):
        if k in COPY:
            continue
        CUR_STRIKE = k in STRIKE
        kk = K[k]
        P = rig.pose(); body(P, kk)
        vols = P.volumes()
        G0 = Vector(kk['G'])
        H, n = plane(kk)
        rw = (0.004 if ELBOW_W else 0.02) if k in EDGE_KEYS else ROLL_W
        if ANIM == 'chop':
            rw = float(os.environ.get('TW_RW', '0.004'))
        R0 = kk['roll'] if ELBOW_W else 0.0       # mining keys give their own fist roll (palms on the shaft)

        def cost(x):
            G, roll = Vector(x[:3]), x[3]
            if abs(roll) > ROLL_MAX:
                return 1e3
            c = (FGW if FISH else 2.5) * (G - G0).length + rw * abs(roll - R0)
            if ELBOW_W:            # mining: the hands stay in front of her middle (no hands off to one side)
                c += 15.0 * max(0.0, abs(G.x - G0.x) - 0.04) + 6.0 * max(0.0, (G - G0).length - 0.10)
            hs = grips(H, n, G, roll, SIDES, kk['slide'])
            for side in SIDES:
                W, d, t, nn = hs[side]
                c += arm_cost(P, side, W, d, t, nn, kk['dr'] if side == 'Right' else kk['dl'], vols)[0]
                c += 40.0 * max(0.0, 0.045 - P.clearance(W, vols)[0])
            c += 40.0 * max(0.0, MARGIN - prop_clear(P, H, n, G, roll, vols))
            if ANIM == 'chop':     # the hands never cross: the right hand stays on her right of the left
                c += 60.0 * max(0.0, hs['Right'][0].x - hs['Left'][0].x - 0.06)
                if PREV_ROLL is not None:
                    c += 0.002 * abs(roll - PREV_ROLL)
            return c

        x, best = pattern(cost, [G0.x, G0.y, G0.z, kk['roll']], 0.04, 0.0025, (1, 1, 1, 400))
        if ELBOW_W:                # mining: a few starting rolls (the fists' roll on the shaft has several local fits)
            for r0 in ((R0 - 30.0, R0 + 30.0) if ANIM != 'chop' else (R0 - 90.0, R0 - 50.0, R0 - 25.0, R0 + 25.0, R0 + 50.0, R0 + 90.0)):
                x2, b2 = pattern(cost, [G0.x, G0.y, G0.z, r0], 0.04, 0.0025, (1, 1, 1, 400))
                if b2 < best:
                    x, best = x2, b2
        kk['G'], kk['roll'] = tuple(x[:3]), x[3]
        PREV_ROLL = x[3]
        sol, worst = fit_wrists(P, kk, H, n, kk['G'], kk['roll'], vols, {}, False)
        print('KEYSIDES ' + ' | '.join('%s err %+.3f dev %+.0f flex %+.0f W(%+.2f,%+.2f,%+.2f)' % ((sd, sol[sd][2], sol[sd][0], sol[sd][1]) + tuple(sol[sd][3])) for sd in SIDES), 'shoulderL', tuple(round(x, 2) for x in P.pos('LeftArm')), 'R', tuple(round(x, 2) for x in P.pos('RightArm')))
        print("KEY %2d th %+4.0f grip (%+.3f,%+.3f,%+.3f) moved %.3f m, roll %+5.1f, worst fit %.4f, tool clear %+.3f m"
              % ((k, kk['th']) + tuple(kk['G']) + ((Vector(kk['G']) - G0).length, kk['roll'], worst,
                                                   prop_clear(P, H, n, kk['G'], kk['roll'], vols))), flush=True)
    for k, src in COPY.items():
        K[k]['G'], K[k]['roll'] = K[src]['G'], K[src]['roll']


def key_fists(P, f):
    for kname in FIST_KEYS:
        kb = rig.body.data.shape_keys.key_blocks[kname]
        kb.value = P.grip.get('Left' if kname.endswith('L') else 'Right', 0.0)
        kb.keyframe_insert('value', frame=f)


def key_bend(M, amount, f):
    """droop the rod tip toward the world's down: split the down direction (perpendicular to the rod) over the 4 keys"""
    if not BEND:
        return
    down_item = M.to_3x3().inverted() @ Vector((0, 0, -1))
    v = Vector((down_item.x, down_item.y, 0.0))
    v = v.normalized() if v.length > 1e-6 else Vector((1, 0, 0))
    vals = {'px': max(0.0, v.x), 'nx': max(0.0, -v.x), 'py': max(0.0, v.y), 'ny': max(0.0, -v.y)}
    for nm, kb in BEND.items():
        kb.value = amount * vals[nm]
        kb.keyframe_insert('value', frame=f)



def twist_half(P, side, d, t):
    """the hand's twist on its forearm (deg, half of the full twist; the audit's forearm_twist), unwrapped to -90..90"""
    rel = (P.Q[side + 'ForeArm'].transposed() @ rk.map2(rig.HAND0[side], rig.THUMB0[side], d, t)).to_quaternion()
    tau = 2 * math.atan2(Vector((rel.x, rel.y, rel.z)).dot(rig.DIR0[side + 'ForeArm']), rel.w)
    tau = tau - 2 * math.pi if tau > math.pi else tau
    return math.degrees(0.5 * tau)


def seg_cross(a0, a1, b0, b1):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o(a0, a1, b0) * o(a0, a1, b1) < 0 and o(b0, b1, a0) * o(b0, b1, a1) < 0


DPG, DPDF = [], []


def dp_rolls(tracks):
    """chop: choose the grip roll about the shaft of EVERY frame at once. Per frame and candidate roll both arms are fitted
    (arm_cost) and the hand's twist on each forearm is read; a Viterbi pass over three laps of the loop then picks the roll
    path with the cheapest arms whose forearm twists change smoothly (never a flip). Returns one roll per frame (deg)."""
    step = int(os.environ.get('TW_DPSTEP', '20'))
    rolls = list(range(-180, 180, step))
    tag = os.environ.get('TW_TAG', 'a')
    part = os.environ.get('TW_DPFRAMES')           # "a-b": compute only these frames' rows (parallel processes), then exit
    fr_run = range(N) if not part else range(int(part.split('-')[0]), int(part.split('-')[1]) + 1)
    ST = []
    for f in range(N):
        cf = os.path.join(OUT, 'dp_%s_%s_%s_%02d.json' % (ACT, 'pole' if POLE else ITEM, tag, f))
        if os.path.exists(cf) and not (part and f not in fr_run):
            ST.append([(c, {sd: tuple(v) for sd, v in inf.items()}, tuple(G)) for c, inf, G in json.load(open(cf))])
            continue
        if f not in fr_run:
            if part:
                ST.append(None)
                continue
            raise SystemExit('missing DP rows for frame %d' % f)
        kk = tracks.all(f)
        P = rig.pose(); body(P, kk)
        vols = P.volumes()
        H, n = plane(kk)
        G0 = Vector(kk['G'])
        row, Gprev = [], G0
        for r in rolls:
            def scost(x, r=r):
                G = Vector(x)
                if (G - G0).length > 0.16:
                    return 1e3
                hs = grips(H, n, G, r, SIDES, kk['slide'])
                c = 2.5 * (G - G0).length
                pts = {}
                for side in SIDES:
                    W, d, t, nn = hs[side]
                    cs, dev, flex, err = arm_cost(P, side, W, d, t, nn, kk['dr'] if side == 'Right' else kk['dl'], vols)
                    c += cs + 40.0 * max(0.0, 0.045 - P.clearance(W, vols)[0]) + 25.0 * abs(err)
                    P.arm_by_forearm(side, W, forearm_line(d, t, dev, flex, nn))
                    pts[side] = (P.pos(side + 'ForeArm'), W)
                # no X: the right forearm stays on her right of the left one (front view), wrists never swapped
                (ER, WR), (EL, WL) = pts['Right'], pts['Left']
                if seg_cross((ER.x, ER.z), (WR.x, WR.z), (EL.x, EL.z), (WL.x, WL.z)):
                    c += 15.0
                c += 40.0 * max(0.0, WR.x - WL.x + 0.02) + 40.0 * max(0.0, ER.x - EL.x + 0.10)
                c += 40.0 * max(0.0, MARGIN - prop_clear(P, H, n, G, r, vols))
                c += 60.0 * max(0.0, hs['Right'][0].x - hs['Left'][0].x - 0.06)
                return c
            best = None
            for st in (G0, Gprev):
                x, c = pattern(scost, list(st), 0.04, 0.005, (1, 1, 1))
                if best is None or c < best[1]:
                    best = (x, c)
            G = Vector(best[0]); Gprev = G
            hs = grips(H, n, G, r, SIDES, kk['slide'])
            info = {}
            for side in SIDES:
                W, d, t, nn = hs[side]
                cs, dev, flex, err = arm_cost(P, side, W, d, t, nn, kk['dr'] if side == 'Right' else kk['dl'], vols)
                P.arm_by_forearm(side, W, forearm_line(d, t, dev, flex, nn))
                info[side] = (dev, flex, twist_half(P, side, d, t))
            row.append((best[1], info, tuple(G)))
        json.dump([(c, inf, list(G)) for c, inf, G in row], open(cf, 'w'))
        ST.append(row)
        print('DP frame %d best %.2f' % (f, min(x[0] for x in row)), flush=True)
    if part:
        raise SystemExit(0)
    R = len(rolls)
    LAPS = 3
    INF = 1e9

    def trans(a, b):
        c = 0.0
        for side in SIDES:
            d_tw = b[1][side][2] - a[1][side][2]
            c += 0.004 * d_tw * d_tw if abs(d_tw) > 8 else 0.0005 * d_tw * d_tw
            c += 0.003 * (max(0.0, abs(b[1][side][0] - a[1][side][0]) - 6) + max(0.0, abs(b[1][side][1] - a[1][side][1]) - 6))
        c += 6.0 * (Vector(b[2]) - Vector(a[2])).length
        return c
    cost = [[ST[0][j][0] for j in range(R)]]
    back = []
    for lap in range(LAPS):
        for f in range(N):
            if lap == 0 and f == 0:
                continue
            fp = (f - 1) % N
            prow, row = cost[-1], []
            bk = []
            for j in range(R):
                best, bi = INF, 0
                for i in range(R):
                    dr_ = abs(rolls[j] - rolls[i]); dr_ = min(dr_, 360 - dr_)
                    c = prow[i] + trans(ST[fp][i], ST[f][j]) + 0.002 * dr_
                    if c < best:
                        best, bi = c, i
                tp = float(os.environ.get('TW_TWPREF', '0'))
                tw_ = ST[f][j][1]['Right'][2]
                row.append(best + ST[f][j][0] + (tp * max(0.0, tw_ + 5.0) ** 2 if tp and f <= int(os.environ.get('TW_TWPREFN', '5')) else 0.0)); bk.append(bi)
            cost.append(row); back.append(bk)
    j = min(range(R), key=lambda x: cost[-1][x])
    path = [j]
    for bk in reversed(back):
        j = bk[j]; path.append(j)
    path.reverse()          # one state per visited frame: laps * N entries
    mid = path[N:2 * N]     # the middle lap
    out = [float(rolls[mid[f]]) for f in range(N)]
    DPG.extend(Vector(ST[f][mid[f]][2]) - Vector(tracks.all(f)['G']) for f in range(N))
    DPDF.extend({sd: ST[f][mid[f]][1][sd][:2] for sd in SIDES} for f in range(N))
    print('DPROLL ' + ' '.join('%d:%d' % (f, out[f]) for f in range(N)), flush=True)
    return out


if os.environ.get('FEAS'):
    # feasibility table: for each candidate (hand position, grip angles, hand separation, rod azimuth) the best common grip roll, the
    # arms' fit error and the true-trunk violation, with the hands fixed (no solver moves): which poses CAN hold the rod clear of the trunk
    cands = json.load(open(os.environ['FEAS']))
    for ci, cd in enumerate(cands):
        SEP = cd.get('sep', SEP); CHOP_ANGLE = cd.get('fang', CHOP_ANGLE); FANGL = cd.get('fangl', FANGL)
        kk = key(**dict(WAIT, G=tuple(cd['G']), az=cd.get('az', 0.0), th=cd.get('th', 42), lean=cd.get('lean', 4), hp=cd.get('hp', 10)))
        kk['G'] = tuple(Vector(kk['G']) * S)
        P = rig.pose(); body(P, kk); vols = P.volumes()
        H, n = plane(kk)
        best = None
        for roll in range(-90, 91, 10):
            hs = grips(H, n, Vector(kk['G']), roll, SIDES, 0.0)
            tot, info = 0.0, []
            for side in SIDES:
                W, d, t, nn = hs[side]
                cs, dev, flex, err = arm_cost(P, side, W, d, t, nn, kk['dr'] if side == 'Right' else kk['dl'], vols)
                P.arm_by_forearm(side, W, forearm_line(d, t, dev, flex, nn))
                e = P.pos(side + 'ForeArm'); Sh = P.pos(side + 'Arm')
                viol = arm_viol(P, Sh, e, W, d) if TRUE_ARM else 0.0
                tot += viol + 3.0 * abs(err)
                info.append((side[0], round(dev), round(flex), round(err, 3), round(viol, 3), tuple(round(x, 2) for x in e)))
            if best is None or tot < best[0]:
                best = (tot, roll, info)
        print('FEAS %2d %s -> score %.3f roll %d %s' % (ci, json.dumps(cd), best[0], best[1], best[2]), flush=True)
    raise SystemExit(0)

# ------------------------------------------------------------------ fishing solver (owner 2026-12-19, strict no-clipping): per frame, ONE search over the
# hand position, the rod's tilt and azimuth, both grip rolls and both elbow swivels. The arms are exact IK (P.arm with a swivelled pole: no
# fit error), the wrist angles are MEASURED and kept inside the audit's limits, and the arm surface keeps an arm radius from the TRUE trunk mesh.
FZ = FISH and ANIM != 'fish_carry' and os.environ.get('FZ', '1') == '1'
FZ_W = dict(clear=float(os.environ.get('FZ_CLEAR', '30')), lim=float(os.environ.get('FZ_LIM', '0.08')), g=float(os.environ.get('FZ_G', '2.5')),
            th=float(os.environ.get('FZ_TH', '0.012')), az=float(os.environ.get('FZ_AZ', '0.008')))
FZ_LIM = dict(dev=(-24.0, 19.0), flex=(-40.0, 45.0), ftw=(-84.0, 84.0), atw=(-88.0, 88.0))
FZ_RANGE = dict(th=float(os.environ.get('FZ_THR', '14')), az=float(os.environ.get('FZ_AZR', '30')))
CUR_FLR = 0.0


def fz_pole(P, side, W, phi):
    Sh = P.pos(side + 'Arm')
    a = nrm(W - Sh)
    b = Vector((-0.55 if side == 'Right' else 0.55, 0.15, -1.0))
    b = nrm(b - a * b.dot(a))
    return rk.rot(a, D(phi)) @ b


def fz_pose(P, kk, x):
    """pose both arms for the variables x = [Gx,Gy,Gz, roll, dth, daz, flr, phiR, phiL]; returns the hand frames"""
    global FLR
    G = Vector(x[:3])
    kk2 = dict(kk); kk2['th'] = kk['th'] + x[4]; kk2['az'] = kk['az'] + x[5]
    FLR = x[6]
    H, n = plane(kk2)
    hs = grips(H, n, G, x[3], SIDES, kk['slide'])
    for side, phi in (('Right', x[7]), ('Left', x[8])):
        W, d, t, nn = hs[side]
        P.arm(side, W, fz_pole(P, side, W, phi))
        P.hand(side, d, t)
    return H, n, hs


def fz_cost(P, kk, x, G0, prevx, vols):
    H, n, hs = fz_pose(P, kk, x)
    c = FZ_W['g'] * (Vector(x[:3]) - G0).length + 0.004 * abs(x[3]) + 0.004 * abs(x[6]) + FZ_W['th'] * abs(x[4]) + FZ_W['az'] * abs(x[5])
    if abs(x[3]) > 90 or abs(x[4]) > FZ_RANGE['th'] or abs(x[5]) > FZ_RANGE['az'] or abs(x[6]) > 70 or abs(x[7]) > 150 or abs(x[8]) > 150:
        return 1e3
    m = P.measure()
    for side in SIDES:
        c += 40.0 * max(0.0, P.reach[side])
        for key_, lim in (('wrist_dev', FZ_LIM['dev']), ('wrist_flex', FZ_LIM['flex']), ('forearm_twist', FZ_LIM['ftw']), ('arm_twist', FZ_LIM['atw'])):
            v = m[key_ + '_' + side]
            c += FZ_W['lim'] * (max(0.0, lim[0] - v) + max(0.0, v - lim[1]))
        c += 0.002 * (abs(m['wrist_dev_' + side]) + abs(m['wrist_flex_' + side]))
        c += FZ_W['lim'] * 2.0 * max(0.0, abs(m['elbow_plane_' + side]) - 6.0)
        if m['elbow_down_' + side] < 98.0:
            c += 0.4 * max(0.0, 3.0 - m['elbow_down_' + side])
        c += FZ_W['lim'] * max(0.0, 20.0 - m['elbow_bend_' + side]) + FZ_W['lim'] * max(0.0, m['elbow_bend_' + side] - 135.0)
        W, d = hs[side][0], hs[side][1]
        c += FZ_W['clear'] * arm_viol(P, P.pos(side + 'Arm'), P.pos(side + 'ForeArm'), W, d)
        c += 40.0 * max(0.0, 0.045 - P.clearance(W, vols)[0])
    G = Vector(x[:3])
    # the hands never cross (right stays on her right of the left), the rod stays out of her
    c += 60.0 * max(0.0, hs['Right'][0].x - hs['Left'][0].x - 0.02)
    c += 40.0 * max(0.0, MARGIN - prop_clear(P, H, n, G, x[3], vols))
    if prevx is not None:
        c += 4.0 * (Vector(x[:3]) - Vector(prevx[:3])).length + 0.01 * sum(abs(x[i] - prevx[i]) for i in (3, 4, 5, 6, 7, 8))
    return c


def fz_solve(tracks):
    laps = 2 if CYCLIC else 1
    X = [None] * N
    for lap in range(laps):
        for f in range(N):
            kk = tracks.all(f)
            P = rig.pose(); body(P, kk)
            vols = P.volumes()
            G0 = Vector(kk['G'])
            fp = (f - 1) % N if CYCLIC else max(f - 1, 0)
            prevx = X[fp] if (X[fp] is not None and (f > 0 or lap > 0)) else None
            starts = [list(X[f])] if X[f] is not None else ([list(prevx)] if prevx else [[G0.x, G0.y, G0.z, 0.0, 0.0, 0.0, 0.0, p, q] for p in (-70.0, 0.0, 70.0) for q in (-70.0, 0.0, 70.0)])
            best = None
            for x0 in starts:
                x, cst = pattern(lambda xx: fz_cost(P, kk, xx, G0, prevx, vols), x0, 0.04, 0.003, (1, 1, 1, 400, 400, 400, 400, 400, 400))
                x, cst = pattern(lambda xx: fz_cost(P, kk, xx, G0, prevx, vols), x, 0.01, 0.002, (1, 1, 1, 400, 400, 400, 400, 400, 400))
                if best is None or cst < best[1]:
                    best = (x, cst)
            X[f] = list(best[0])
            print('FZ lap %d f%02d cost %.3f G(%+.3f,%+.3f,%+.3f) roll %+.0f dth %+.0f daz %+.0f flr %+.0f phi %+.0f/%+.0f' % ((lap, f, best[1]) + tuple(best[0])), flush=True)
    return X

# ------------------------------------------------------------------ build
HELD, BENDS, ENDS, FLY = [], [], [], []
HELDB, EDES = [], []         # chop: the hand's frame without the item's own roll, and the edge / point direction wanted
if ANIM != 'fish_carry' and FZ:
    tracks = rk.Keys(K, N, HOLDS, cyclic=CYCLIC)
    rig.new_action('Meshy_' + ACT, N)
    SOLX = fz_solve(tracks)
    for f in range(N):
        kk = dict(tracks.all(f))
        P = rig.pose(); body(P, kk)
        H, n, hs = fz_pose(P, kk, SOLX[f])
        for side, curl in (('Right', 64), ('Left', 62)):
            W, d, t, nn = hs[side]
            P.fist(side, curl, 58)
        m_ = P.measure()
        print('FRAME %2d | ' % f + ' | '.join('%s dev %+5.1f flex %+5.1f ftw %+5.1f E(%+.2f,%+.2f,%+.2f)' % ((sd[0], m_['wrist_dev_' + sd], m_['wrist_flex_' + sd], m_['forearm_twist_' + sd]) + tuple(P.pos(sd + 'ForeArm'))) for sd in SIDES), flush=True)
        rig.key(P, f)
        key_fists(P, f)
        HELD.append(P.held('Right', angle=CHOP_ANGLE) @ Matrix.Translation((0, kk['slide'], 0)) @ R_ITEM)
        BENDS.append(kk['bend'])
        ENDS.append(Vector(kk['end']))
        FLY.append(kk['fly'])
elif ANIM != 'fish_carry':
    if ANIM == 'chop':
        for k_ in K:
            K[k_]['roll'] = 0.0
    else:
        solve_keys()
    tracks = rk.Keys(K, N, HOLDS, cyclic=CYCLIC)
    rig.new_action('Meshy_' + ACT, N)
    # pass 1: per-frame grip correction (grip within 5 cm of the path, roll within 14 deg), every frame
    FIX = []
    DPROLL = dp_rolls(tracks) if ANIM == 'chop' else None
    for f in range(N):
        CUR_STRIKE = f in STRIKE
        kk = tracks.all(f)
        P = rig.pose(); body(P, kk)
        vols = P.volumes()
        H, n = plane(kk)
        G0, roll0 = Vector(kk['G']), kk['roll']
        if ANIM == 'chop':
            FIX.append([DPG[f].x, DPG[f].y, DPG[f].z, DPROLL[f] - roll0])
            continue

        def gcost(x):
            T = Vector(x[:3])
            if (T - G0).length > (0.07 if ELBOW_W else 0.05) or abs(x[3] - roll0) > (24 if ELBOW_W else 14) or abs(x[3]) > ROLL_MAX:
                return 1e3
            c = 4.0 * (T - G0).length + 0.004 * abs(x[3] - roll0)
            if ELBOW_W:
                c += 15.0 * max(0.0, abs(T.x - G0.x) - 0.03)
            c += 40.0 * max(0.0, MARGIN - prop_clear(P, H, n, T, x[3], vols))
            c += fit_wrists(P, kk, H, n, T, x[3], vols, {}, False)[1] * (60.0 if ELBOW_W else 10.0)
            if ANIM == 'chop':
                hs_ = grips(H, n, T, x[3], SIDES, kk['slide'])
                c += 60.0 * max(0.0, hs_['Right'][0].x - hs_['Left'][0].x - 0.03)
            return c + (fit_wrists.total if ELBOW_W else 0.0)      # mining: the elbows' cost counts per frame too

        x, _ = pattern(gcost, [G0.x, G0.y, G0.z, roll0], 0.02, 0.002, (1, 1, 1, 400))
        FIX.append([x[0] - G0.x, x[1] - G0.y, x[2] - G0.z, x[3] - roll0])
    # pass 2: smooth the corrections (wrapping round a loop)
    for _ in range(0 if ANIM == 'chop' else 2):
        if CYCLIC:
            FIX = [[0.25 * FIX[(f - 1) % N][i] + 0.5 * FIX[f][i] + 0.25 * FIX[(f + 1) % N][i] for i in range(4)] for f in range(N)]
        else:
            FIX = [[0.25 * FIX[max(0, f - 1)][i] + 0.5 * FIX[f][i] + 0.25 * FIX[min(N - 1, f + 1)][i] for i in range(4)] for f in range(N)]
    print("FIX grips moved %.3f m at most, roll %.0f deg at most"
          % (max(Vector(c[:3]).length for c in FIX), max(abs(c[3]) for c in FIX)), flush=True)
    # pass 3: pose and key every frame
    SMOOTH = None
    if ELBOW_W and CYCLIC:
        # mining: solve the wrists once frame by frame, smooth that path round the loop, then solve again pulled
        # toward the smoothed path (no branch flips of the wrist and elbow between frames)
        prev, raw = {}, []
        for f in range(N):
            CUR_STRIKE = f in STRIKE
            kk = tracks.all(f)
            P = rig.pose(); body(P, kk)
            vols = P.volumes()
            H, n = plane(kk)
            sol, _ = fit_wrists(P, kk, H, n, Vector(kk['G']) + Vector(FIX[f][:3]), kk['roll'] + FIX[f][3], vols, prev, True)
            prev = {sd: sol[sd][:2] for sd in SIDES}
            raw.append(prev)
        SMOOTH = raw
        for _ in range(3):
            SMOOTH = [{sd: tuple(0.25 * SMOOTH[(f - 1) % N][sd][i] + 0.5 * SMOOTH[f][sd][i] + 0.25 * SMOOTH[(f + 1) % N][sd][i]
                                 for i in range(2)) for sd in SIDES} for f in range(N)]
        PREV_W = 0.02
    prev = {}
    for f in range(N):
        CUR_STRIKE = f in STRIKE
        kk = tracks.all(f)
        P = rig.pose(); body(P, kk)
        vols = P.volumes()
        H, n = plane(kk)
        G = Vector(kk['G']) + Vector(FIX[f][:3])
        roll = kk['roll'] + FIX[f][3]
        sol, worst = fit_wrists(P, kk, H, n, G, roll, vols, SMOOTH[f] if SMOOTH else prev, True)
        if ANIM == 'chop':        # the DP's own wrist angles (no second solve that could pick another branch)
            sol = {sd: (DPDF[f][sd][0], DPDF[f][sd][1]) + tuple(sol[sd][2:]) for sd in SIDES}
        rep = []
        for side, curl in (('Right', 64), ('Left', 62)):
            dev, flex, err, W, d, t, nn = sol[side]
            if side in prev and max(abs(dev - prev[side][0]), abs(flex - prev[side][1])) > 18:
                print("JUMP f%02d %s wrist jumps %+.0f/%+.0f deg" % (f, side, dev - prev[side][0], flex - prev[side][1]))
            prev[side] = (dev, flex)
            P.arm_by_forearm(side, W, forearm_line(d, t, dev, flex, nn))
            P.hand(side, d, t)
            P.fist(side, curl, 58)
            rep.append("%s dev %+6.1f flex %+6.1f fit %+.4f E(%+.2f,%+.2f,%+.2f)" % ((side[0], dev, flex, err) + tuple(P.pos(side + 'ForeArm'))))
        print("FRAME %2d th %+4.0f roll %+5.1f | %s | tool clear %+.3f m"
              % (f, kk['th'], roll, " | ".join(rep), prop_clear(P, H, n, G, roll, vols)), flush=True)
        rig.key(P, f)
        key_fists(P, f)
        HELD.append(P.held('Right', angle=CHOP_ANGLE) @ Matrix.Translation((0, kk['slide'], 0)) @ R_ITEM)
        if ANIM == 'chop':
            HELDB.append(P.held('Right', angle=CHOP_ANGLE) @ Matrix.Translation((0, kk['slide'], 0)))
            up_ = nrm((-math.sin(D(TILT)), 0, math.cos(D(TILT)))); fw_ = Vector((0, -1, 0))
            EDES.append(rk.Rz(D(kk['az'])) @ nrm(-math.sin(D(kk['th'])) * up_ + math.cos(D(kk['th'])) * fw_))
        BENDS.append(kk['bend'])
        ENDS.append(Vector(kk['end']))
        FLY.append(kk['fly'])
else:
    # ---- fish_carry: the body's own Run_03; only the right arm carries the rod up and forward (hero_anims._fish_carry)
    CLIP = 'Run_03'
    N = int(bpy.data.actions[CLIP].frame_range[1]) + 1
    rig.new_action(CLIP + '__base', N)
    for f in range(N):
        rig.key(rk.Pose.from_frame(rig, CLIP, f), f)
    rig.audit(standing=False, solids=())
    BASE = {(b['f'], b['check'], b['side']): b['value'] for b in rig.last_violations}
    print("CARRY base %s: %d faults %s" % (CLIP, len(BASE), sorted({(c, s) for _, c, s in BASE})))
    FWD = Vector((0, -1, 0))

    # ONE facing for the whole run (the mean of the hips' yaw): following the hips' own sway made the rod
    # wag 20 deg side to side
    yaws = []
    for f in range(N):
        v = rk.Pose.from_frame(rig, CLIP, f).q('Hips') @ FWD
        yaws.append(math.atan2(v.x, -v.y))
    RF = rk.Rz(sum(yaws) / len(yaws))

    def facing(P):
        return RF

    LOCAL_G = Vector((-0.20, -0.32, 0.17)) * S       # grip vs the hips, in her facing frame
    kk0 = key(th=30.0, dr=4, dl=0)
    offs = []
    for f in range(N):
        P = rk.Pose.from_frame(rig, CLIP, f)
        vols = P.volumes()
        Rf = facing(P)
        H0, n0 = plane(kk0)
        H, n = Rf @ H0, Rf @ n0
        G0 = P.pos('Hips') + Rf @ LOCAL_G

        def ccost(x):
            T = Vector(x[:3])
            c = 2.5 * (T - G0).length + 0.004 * abs(x[3])
            W, d, t, nn = grips(H, n, T, x[3], ('Right',))['Right']
            c += arm_cost(P, 'Right', W, d, t, nn, kk0['dr'], vols)[0]
            c += 40.0 * max(0.0, 0.045 - P.clearance(W, vols)[0])
            c += 40.0 * max(0.0, MARGIN - prop_clear(P, H, n, T, x[3], vols))
            return c

        x, _ = pattern(ccost, [G0.x, G0.y, G0.z, 0.0], 0.03, 0.002, (1, 1, 1, 400))
        offs.append((Rf.transposed() @ (Vector(x[:3]) - G0), x[3]))
    for _ in range(3):           # smooth the offsets round the loop
        offs = [((offs[(f - 1) % N][0] + 2 * offs[f][0] + offs[(f + 1) % N][0]) / 4,
                 (offs[(f - 1) % N][1] + 2 * offs[f][1] + offs[(f + 1) % N][1]) / 4) for f in range(N)]
    rig.new_action('Meshy_fish_carry', N)
    prev = {}
    for f in range(N):
        P = rk.Pose.from_frame(rig, CLIP, f)
        vols = P.volumes()
        Rf = facing(P)
        H0, n0 = plane(kk0)
        H, n = Rf @ H0, Rf @ n0
        G = P.pos('Hips') + Rf @ (LOCAL_G + offs[f][0])
        roll = offs[f][1]
        sol, worst = fit_wrists(P, kk0, H, n, G, roll, vols, prev, True, sides=('Right',))
        dev, flex, err, W, d, t, nn = sol['Right']
        if 'Right' in prev and max(abs(dev - prev['Right'][0]), abs(flex - prev['Right'][1])) > 18:
            print("JUMP f%02d Right wrist jumps" % f)
        prev['Right'] = (dev, flex)
        P.arm_by_forearm('Right', W, forearm_line(d, t, dev, flex, nn))
        P.hand('Right', d, t)
        P.fist('Right', 64, 58)
        if TRUE_ARM:           # the left arm is the run's own: where it dips into the thigh or hip, re-place it (wrist offset + elbow swivel), never worse than the clip
            d_, t_, n_, W_ = P.hand_axes('Left')
            if arm_viol(P, P.pos('LeftArm'), P.pos('LeftForeArm'), W_, d_) > 0.0:
                m0 = P.measure()
                raw = {k_: m0[k_ + '_Left'] for k_ in ('wrist_dev', 'wrist_flex', 'forearm_twist', 'arm_twist', 'elbow_plane', 'elbow_down')}
                pole_raw = P.pos('LeftForeArm') - P.pos('LeftArm')

                def lcost(o):
                    Wn = W_ + Vector(o[:3])
                    P.arm('Left', Wn, rk.rot(nrm(Wn - P.pos('LeftArm')), D(o[3])) @ (pole_raw - nrm(Wn - P.pos('LeftArm')) * pole_raw.dot(nrm(Wn - P.pos('LeftArm')))))
                    m_ = P.measure()
                    c_ = 30.0 * arm_viol(P, P.pos('LeftArm'), P.pos('LeftForeArm'), Wn, d_) + 3.0 * Vector(o[:3]).length + 40.0 * max(0.0, P.reach['Left'])
                    for k_ in ('wrist_dev', 'wrist_flex', 'forearm_twist', 'arm_twist', 'elbow_plane'):
                        lo_, hi_ = rk.LIMITS[k_]
                        lo_, hi_ = min(lo_, raw[k_]) + 2.0, max(hi_, raw[k_]) - 2.0
                        v_ = m_[k_ + '_Left']
                        c_ += 0.1 * (max(0.0, lo_ - v_) + max(0.0, v_ - hi_))
                    if m_['elbow_down_Left'] < 98.0:
                        c_ += 0.4 * max(0.0, min(3.0, raw['elbow_down']) - m_['elbow_down_Left'])
                    c_ += 0.003 * abs(o[3])
                    return c_
                o_, c_ = None, 1e9
                for st_ in ([0.0, 0, 0, 0], [0.08, 0, 0, 0], [-0.08, 0, 0, 0], [0, 0.08, 0, 0], [0, -0.08, 0, 0], [0, 0, 0.08, 0], [0, 0, -0.08, 0], [0, 0, 0, 40], [0, 0, 0, -40]):
                    oo_, cc_ = pattern(lcost, st_, 0.04, 0.003, (1, 1, 1, 400))
                    if cc_ < c_:
                        o_, c_ = oo_, cc_
                lcost(o_)
                print('CARRY left arm re-placed %.3f m, swivel %+.0f at f%02d (cost %.3f)' % (Vector(o_[:3]).length, o_[3], f, c_))
        print("FRAME %2d R dev %+6.1f flex %+6.1f fit %+.4f | tool clear %+.3f m"
              % (f, dev, flex, err, prop_clear(P, H, n, G, roll, vols)), flush=True)
        rig.key(P, f)
        key_fists(P, f)
        HELD.append(P.held('Right', angle=CHOP_ANGLE) @ R_ITEM)
        BENDS.append(0.15 + 0.05 * math.sin(2 * math.pi * 2 * f / N))
        ENDS.append(None)

# ------------------------------------------------------------------ chop: the item's roll about its shaft (solved from the arms)
ITEM_SIGN = {'battle_axe': -1.0, 'wood_axe': 1.0, 'pickaxe': 1.0, 'smith_hammer': 0.0, 'mage_staff': 0.0, 'magic_staff': 0.0, 'quarterstaff': 0.0,
             'bardiche': float(os.environ.get('TW_BSIGN', '1'))}
POLE_S = {'bardiche': -0.27, 'quarterstaff': -0.77, 'magic_staff': -0.95}      # item z of the right hand: the left hand (0.34 m below) sits 7 cm from the butt      # item z of the right (lead) hand; the left hand is 0.5 m further toward the butt
ITEM_ROLL = {}


def solve_iroll(sign):
    """per frame, the roll (deg) of the item about its shaft that turns its blade / point side (item +-X, sign) along the
    direction the head travels (EDES); the hands grip a round shaft, so the roll is free; smoothed, no 180 flips"""
    out, prev = [], None
    for f in range(N):
        best = None
        for a in range(-180, 180, 2):
            ax = (HELDB[f] @ Matrix.Rotation(D(a), 4, 'Y') @ R_ITEM).to_3x3() @ Vector((sign, 0, 0))
            c = -ax.dot(EDES[f]) + (0.004 * abs(a - prev) if prev is not None else 0.0)
            if best is None or c < best[0]:
                best = (c, a)
        prev = best[1]; out.append(float(best[1]))
    return out


if ANIM == 'chop':
    for nm, sg in ITEM_SIGN.items():
        ITEM_ROLL[nm] = solve_iroll(sg) if sg else [0.0] * N
    sg = ITEM_SIGN.get(ITEM, 0.0)
    ISL = [(-POLE_S.get(ITEM, 0.1) - tracks.all(f)['slide']) if POLE else 0.0 for f in range(N)]      # this item's own grip point on the pole
    HELD = [HELDB[f] @ Matrix.Translation((0, ISL[f], 0)) @ Matrix.Rotation(D(ITEM_ROLL.get(ITEM, [0.0] * N)[f]), 4, 'Y') @ R_ITEM for f in range(N)]
    json.dump(dict(sex=SEX, N=N, angle=CHOP_ANGLE, pole_s=POLE_S if POLE else None, sign=ITEM_SIGN, iroll=ITEM_ROLL, slide=[tracks.all(f)['slide'] for f in range(N)]),
              open(os.path.join(OUT, ACT + '_items.json'), 'w'))

# rod droop per frame for the sprite pipeline (sprite_vox_x --bend): [[px,nx,py,ny] per frame], as key_bend splits it
_bl = []
for f in range(N):
    dn = HELD[f].to_3x3().inverted() @ Vector((0, 0, -1)); v = Vector((dn.x, dn.y, 0.0)); v = v.normalized() if v.length > 1e-6 else Vector((1, 0, 0))
    amt = BENDS[f]
    _bl.append([amt * max(0.0, v.x), amt * max(0.0, -v.x), amt * max(0.0, v.y), amt * max(0.0, -v.y)])
json.dump({'Meshy_%s__fish' % ANIM: _bl}, open(os.path.join(OUT, ANIM + '_bend.json'), 'w'))
# ------------------------------------------------------------------ props
for f in range(N):
    rk.key_matrix(item, HELD[f], f)
    key_bend(HELD[f], BENDS[f], f)
GRIPF = os.environ.get('FISH_GRIP')          # preview the adopted grip file's arm and rod keys, no floor (owner 2026-12-20)
if GRIPF:
    with bpy.data.libraries.load(GRIPF) as (s_, d_):
        d_.actions = [n for n in s_.actions if n in ('Meshy_%s__fish' % ANIM, 'fishing_rod__Meshy_%s__fish' % ANIM)]
    acts_ = sorted(d_.actions, key=lambda a_: a_.name.startswith('fishing_rod'))
    assert len(acts_) == 2, (GRIPF, ANIM, [a_.name for a_ in acts_])
    probe_ = bpy.data.objects.new('grip_probe', None); bpy.context.scene.collection.objects.link(probe_)
    probe_.rotation_mode = 'QUATERNION'
    for o_, a_ in ((rig.arm, acts_[0]), (probe_, acts_[1])):
        o_.animation_data_create(); o_.animation_data.action = a_
        if a_.slots: o_.animation_data.action_slot = a_.slots[0]
    mats_ = []
    for f in range(N):
        rig.sc.frame_set(f); bpy.context.view_layer.update(); mats_.append(probe_.matrix_world.copy())
    for f in range(N):
        rk.key_matrix(item, mats_[f], f)
    bpy.data.objects.remove(probe_)
solids = [item]
GROUND = rk.box('ground', (4.0, 5.0, 0.005), (0, -1.0, -0.005), (0.21, 0.20, 0.19, 1))
dg = bpy.context.evaluated_depsgraph_get()


def tip_world(f):
    rig.sc.frame_set(f); dg.update()
    me = item.evaluated_get(dg).to_mesh()
    p = item.matrix_world @ me.vertices[TIP_I].co
    item.evaluated_get(dg).to_mesh_clear()
    return p


extra = {}
if ANIM == 'mine':
    # the rock, placed FROM the impact pose: its front face where the lower pick point lands at frame 8
    TIPS = [min((HELD[f] @ Vector((x, 0, HEAD_Z)) for x in (0.23, -0.23)), key=lambda p: p.z) for f in range(N)]
    tip = TIPS[8]
    RW, RD = 0.36 * S, 0.30 * S
    rock = rk.box('rock', (RW, RD, tip.z / 2 + 0.04), (tip.x, tip.y - RD + 0.025, tip.z / 2 + 0.04), (0.33, 0.31, 0.29, 1))
    solids.append(rock)
    drift = max((TIPS[f] - TIPS[8]).length for f in range(8, 13))
    extra['contact_drift'] = drift
    print("CONTACT pick point at the rock (%.2f, %.2f, %.2f), drift over the hold f08-f12 %.4f m" % (tuple(tip) + (drift,)))
    speed = max((TIPS[f + 1] - TIPS[f]).length for f in range(N - 1))
    extra['speed'] = speed * 24
    print("SWING fastest frame %.3f m (%.1f m/s)" % (speed, speed * 24))
    import random
    rng = random.Random(7)
    for i in range(12):               # rock chips at the impact
        a, vh, vz, life = rng.uniform(0, 2 * math.pi), rng.uniform(0.3, 0.9), rng.uniform(0.3, 1.0), rng.uniform(3, 6)
        o = rk.box('chip%d' % i, (0.008,) * 3, tip, (0.45, 0.42, 0.40, 1))
        for f in range(N):
            t_ = (f - 8) / 24.0
            alive = 0 <= f - 8 <= life
            o.location = tip + Vector((math.cos(a) * vh * t_, 0.25 * t_ + math.sin(a) * 0.2 * t_, vz * t_ - 2.0 * t_ * t_)) if alive else tip
            o.scale = (0.008,) * 3 if alive else (0.0001,) * 3
            o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
elif ANIM == 'chop':
    HEADP = [HELD[f] @ Vector((0, 0, 0.9 if POLE else 0.5)) for f in range(N)]
    LOWV = min((HELD[f] @ c).z for f in range(N) for c in ICO)
    extra['lowest_vertex'] = LOWV
    print('POLEFLOOR lowest item vertex %.3f m' % LOWV)
    speed = max((HEADP[f + 1] - HEADP[f]).length for f in range(N - 1))
    extra['speed'] = speed * 24
    extra['impact_low'] = min(p.z for p in HEADP)
    print("SWING head fastest frame %.3f m (%.1f m/s), lowest head point %.2f m" % (speed, speed * 24, extra['impact_low']))
else:
    # line from the rod tip to the bobber / fish; a fish on the line in fight, hoist and carry (carried: it hangs 30 cm under the tip)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.005, depth=1.0, location=(0, 0, 0.5), vertices=6)
    line = bpy.context.object; line.name = 'line'; rk.material(line, (0.85, 0.85, 0.8, 1))
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035, location=(0, 0, 0))
    bob = bpy.context.object; bob.name = 'bobber'; rk.material(bob, (0.85, 0.2, 0.15, 1))
    fish = None
    if ANIM in ('fish_fight', 'fish_hoist', 'fish_carry'):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(0, 0, 0))
        fish = bpy.context.object; fish.name = 'fish'; fish.scale = (0.6, 0.6, 2.4); rk.material(fish, (0.55, 0.6, 0.62, 1))
        fish.rotation_mode = 'QUATERNION'
    line.rotation_mode = 'QUATERNION'
    for f in range(N):
        tw = tip_world(f)
        # fly 0: the line hangs 25 cm under the tip (loading the cast); 1: out at its end point (bobber / fish)
        e = (tw + Vector((0, 0, -0.30))) if ANIM == 'fish_carry' else (tw + Vector((0, 0, -0.25))).lerp(ENDS[f], max(0.0, min(1.0, FLY[f])))
        v = e - tw
        M = Matrix.Translation(tw) @ v.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, max(v.length, 0.01), 1))
        rk.key_matrix(line, M, f)
        bob.location = e; bob.keyframe_insert('location', frame=f)
        if fish:
            fish.location = e + Vector((0, 0, -0.12)); fish.keyframe_insert('location', frame=f)
            fish.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(nrm(v + Vector((0, 0, -0.4))))
            fish.keyframe_insert('rotation_quaternion', frame=f)
    if ANIM == 'fish':
        tips = [tip_world(f) for f in range(N)]
        speed = max((tips[f + 1] - tips[f]).length for f in range(N - 1))
        extra['speed'] = speed * 24
        print("CAST tip fastest frame %.3f m (%.1f m/s)" % (speed, speed * 24))

# ------------------------------------------------------------------ the quality gate
rig.sc.frame_set(0)
if ANIM == 'fish_carry':
    rig.audit(standing=False, solids=solids)
    allb = rig.last_violations
    own = [b for b in allb if (b['f'], b['check'], b['side']) in BASE
           and abs(b['value']) <= abs(BASE[(b['f'], b['check'], b['side'])]) + (0.005 if b['check'] in ('sink', 'reach', 'stretch') else 2.0)]
    bad = ["f%02d %s %s: %s" % (b['f'], b['side'] or '-', b['check'], b['text']) for b in allb if b not in own]
    extra['clip_own_faults'] = sorted({"%s %s" % (b['check'], b['side']) for b in own})
    print("CARRY the clip's own faults (not counted): %d %s" % (len(own), extra['clip_own_faults']))
else:
    bad = rig.audit(planted={s: FEET[s][0] for s in SIDES}, standing=True, solids=solids, strike=STRIKE)
if ANIM == 'chop':
    # owner 2026-12-19 frame review: no forearm roll flips and no crossed forearms (seen from the front)
    def seg_cross(a0, a1, b0, b1):
        def o(p, q, r):
            return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return o(a0, a1, b0) * o(a0, a1, b1) < 0 and o(b0, b1, a0) * o(b0, b1, a1) < 0
    TW = []
    for f in range(N):
        Pf = rk.Pose.from_frame(rig, 'Meshy_' + ACT, f)
        mm = Pf.measure()
        TW.append({s: mm['forearm_twist_' + s] for s in SIDES})
        ER, WR, EL, WL = Pf.pos('RightForeArm'), Pf.pos('RightHand'), Pf.pos('LeftForeArm'), Pf.pos('LeftHand')
        if seg_cross((ER.x, ER.z), (WR.x, WR.z), (EL.x, EL.z), (WL.x, WL.z)):
            bad.append('f%02d the forearms cross in the front view' % f)
        if WR.x - WL.x > 0.09:
            bad.append('f%02d the right hand is left of the left hand (%.2f m)' % (f, WR.x - WL.x))
    worst = 0.0
    for f in range(N):
        for s in SIDES:
            d_ = (TW[(f + 1) % N][s] - TW[f][s] + 180.0) % 360.0 - 180.0
            worst = max(worst, abs(d_))
            if abs(d_) > 40.0:
                bad.append('f%02d %s forearm roll jumps %.0f deg in one frame' % (f, s, d_))
    extra['max_forearm_roll_step'] = worst
    print('TWIST ' + ' '.join('%d:%.0f/%.0f' % (f, TW[f]['Right'], TW[f]['Left']) for f in range(N)))
    print("ROLL max forearm roll step %.1f deg/frame" % worst)
if os.environ.get('TW_STRICT', '1') == '1':
    # owner 2026-12-19: STRICT, zero tolerance: no arm / hand / weapon vertex inside the trunk, head or legs in any frame
    import fish_strict as SA
    sb, sst = SA.check(rig, item, range(N), '%s %s %s' % (SEX, ACT, ITEM))
    bad.extend(sb)
    extra['strict'] = {str(f): {k: list(v) for k, v in d_.items() if v[0]} for f, d_ in sst.items() if any(v[0] for v in d_.values())}
if POLE and extra['lowest_vertex'] < -0.03:
    bad.append('the pole goes %.2f m into the floor' % -extra['lowest_vertex'])
if ANIM == 'chop' and extra['speed'] < 5.0:
    bad.append('the chop is too slow to read as a strike (%.1f m/s)' % extra['speed'])
if ANIM == 'mine':
    if extra['contact_drift'] > 0.02:
        bad.append("pick point slides %.3f m while in the rock" % extra['contact_drift'])
    if extra['speed'] < 5.0:
        bad.append("the swing is too slow to read as a strike (%.1f m/s)" % extra['speed'])
if ANIM == 'fish' and extra['speed'] < 6.0:
    bad.append("the cast is too slow (%.1f m/s)" % extra['speed'])
for b in bad:
    print("BAD", b)
print("RESULT %s %s %s" % (SEX, ANIM, "PASS" if not bad else "FAIL: %d problems" % len(bad)), flush=True)
json.dump(dict(sex=SEX, anim=ANIM, frames=N, result='PASS' if not bad else 'FAIL', problems=bad[:40], extra=extra),
          open(os.path.join(OUT, ACT + '_audit.json'), 'w'), indent=1)
if MODE == 'check':
    raise SystemExit(0 if not bad else 1)
if bad and not os.environ.get('TW_FORCE'):
    raise SystemExit("not rendering a failing animation")

# ------------------------------------------------------------------ render (3 views, every frame) and save the action
if POLE:
    tgt, sc = Vector((0, -0.45, 1.2)), 3.6
elif ANIM in MINEISH:
    tgt, sc = Vector((0, -0.35, 1.05)), 2.7
elif ANIM == 'fish_carry':
    tgt, sc = Vector((0, -0.3, 1.2)), 3.0
else:
    tgt, sc = Vector((0, -0.9, 1.2)), 3.6
VIEWS = {'front': ((-0.25, -1.0, 0.22), sc, tgt),
         'side': ((-1.0, 0.0, 0.12), sc, tgt),         # from her right
         'back45': ((0.75, 0.75, 0.28), sc, tgt)}      # 45 deg behind, from her left (shows the far arm)
rig.sc.render.resolution_percentage = 100
if GRIPF:
    GROUND.hide_render = True
    del VIEWS['back45']
for vn, (dv, s_, t_) in VIEWS.items():
    rig.camera(dv, s_, t_, res=(270, 315) if GRIPF else (480, 560))
    for f in range(N):
        rig.sc.frame_set(f)
        rig.sc.render.filepath = os.path.join(OUT, ACT, '%s_%03d.png' % (vn, f))
        bpy.ops.render.render(write_still=True)
keep = {rig.arm.animation_data.action}
sk = rig.body.data.shape_keys
if sk and sk.animation_data and sk.animation_data.action:
    sk.animation_data.action.name = 'Meshy_%s_fist' % ANIM
    keep.add(sk.animation_data.action)
if not GRIPF:
    bpy.data.libraries.write(os.path.join(OUT, ACT + '_action.blend'), keep, fake_user=True)
print("SAVED %s" % sorted(a.name for a in keep))
print("DONE")
