"""Retarget a clip of a Quaternius Universal Animation Library glb (CC0) onto a Meshy mixamorig body (test, 2026-12-19).

blender -b --python tools/blender/meshy_anim/retarget_lib.py -- <body glb> <lib glb> <out dir> <check|stills> <clip[,clip..]> [--item=bow] [--body=longarm]

Method (no bone axes: rigkit rule): for each mapped bone the SOURCE's world rotation delta D (current vs rest, from Blender's
evaluated pose) is turned into the target's world delta  Q = D * Fs * Ft^T,  where Fs / Ft are the rest frames of the two
bones (limb direction from the joint positions + a forward/up reference for the roll). So every limb points where the source's
points and has the source's roll, whatever the two rest poses are (A-pose vs T-pose). Hips: source hip travel scaled by the
leg-length ratio, in place (the horizontal drift removed), the clip lowered/raised so its lowest ankle meets the body's rest
ankle height. Fingers are not retargeted (the hand closes with Pose.fist / the fist shape key). Writes frames at 24 fps.
"""
import bpy, sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "char_pipeline"))
from mathutils import Vector, Matrix
import rigkit as rk
from rigkit import nrm

argv = sys.argv[sys.argv.index('--') + 1:]
GLB, LIB, OUT, MODE, CLIPS = argv[0], argv[1], os.path.abspath(argv[2]), argv[3], argv[4].split(',')
opt = {k: v for k, v in (a[2:].split('=', 1) for a in argv[5:] if a.startswith('--') and '=' in a)}
import bodies
SEX = 'male' if 'Male' in os.path.basename(GLB) and 'Female' not in os.path.basename(GLB) else 'female'
GLB = bodies.resolve(GLB, opt.get('body'))
ITEM = opt.get('item', '')
FPS = 24.0

SIDES = (('l', 'Left'), ('r', 'Right'))
MAP = [('pelvis', 'Hips', 'spine_01', 'Spine'), ('spine_01', 'Spine', 'spine_02', 'Spine1'),
       ('spine_02', 'Spine1', 'spine_03', 'Spine2'), ('spine_03', 'Spine2', 'neck_01', 'Neck'),
       ('neck_01', 'Neck', 'Head', 'Head'), ('Head', 'Head', None, None)]
for a, S in SIDES:
    MAP += [('clavicle_' + a, S + 'Shoulder', 'upperarm_' + a, S + 'Arm'), ('upperarm_' + a, S + 'Arm', 'lowerarm_' + a, S + 'ForeArm'),
            ('lowerarm_' + a, S + 'ForeArm', 'hand_' + a, S + 'Hand'), ('hand_' + a, S + 'Hand', 'middle_01_' + a, 'HAND'),
            ('thigh_' + a, S + 'UpLeg', 'calf_' + a, S + 'Leg'), ('calf_' + a, S + 'Leg', 'foot_' + a, S + 'Foot'),
            ('foot_' + a, S + 'Foot', 'ball_' + a, S + 'ToeBase'), ('ball_' + a, S + 'ToeBase', None, None)]
FWD, UP = Vector((0, -1, 0)), Vector((0, 0, 1))
UP_REF = ('Foot', 'ToeBase', 'LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase')


def frame3(d, ref):
    d = nrm(d); p = ref - d * ref.dot(d)
    if p.length < 1e-4:
        p = Vector((1, 0, 0)) - d * d.x
    p = nrm(p)
    return Matrix((d, p, d.cross(p))).transposed()


# ---------------------------------------------------------------- 1. read the library clips (then forget the scene)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=LIB)
src_fps = bpy.context.scene.render.fps
sa = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
W3 = sa.matrix_world.to_3x3()
bones = sa.data.bones
fwd_src = (bones['ball_l'].head_local - bones['foot_l'].head_local)
Zrot = Matrix.Rotation(math.pi, 3, 'Z') if (W3 @ fwd_src).y > 0 else Matrix.Identity(3)
lhx = (Zrot @ W3 @ bones['hand_l'].head_local).x
print("RETARGET lib fps %s facing %s left hand x %.2f" % (src_fps, 'turned 180' if Zrot[0][0] < 0 else 'as is', lhx))
if lhx <= 0:
    raise SystemExit("left/right mirrored: not handled")
rest_pos = {b.name: Zrot @ (sa.matrix_world @ b.head_local) for b in bones}
rest_rot = {b.name: Zrot @ W3 @ b.matrix_local.to_3x3().normalized() for b in bones}
SRC_H = max((sa.matrix_world @ v.co).z for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices)
used = {m[0] for m in MAP} | {m[2] for m in MAP if m[2]}
CLIPDATA = {}
for clip in CLIPS:
    act = bpy.data.actions[clip]
    sa.animation_data_create(); sa.animation_data.action = act
    f0, f1 = act.frame_range
    dur = (f1 - f0) / src_fps
    nout = int(round(dur * FPS)) + 1
    frames = []
    for k in range(nout):
        fr = f0 + min(k / FPS, dur) * src_fps
        bpy.context.scene.frame_set(int(math.floor(fr)), subframe=fr - math.floor(fr))
        ev = sa.evaluated_get(bpy.context.evaluated_depsgraph_get())
        rot, pos = {}, {}
        for n in used:
            pb = ev.pose.bones[n]
            rot[n] = Zrot @ W3 @ pb.matrix.to_3x3().normalized()
            pos[n] = Zrot @ (sa.matrix_world @ pb.head)
        frames.append((rot, pos))
    CLIPDATA[clip] = frames
    print("RETARGET read %s: %d src frames -> %d frames at 24 fps" % (clip, int(f1 - f0) + 1, nout), flush=True)

# ---------------------------------------------------------------- 2. the body
rig = rk.Rig(GLB)
problems = rig.check()
if problems:
    print("RIG problems:", problems)
FIST_KEYS = []
if not rig.fingers:
    import cpkit as C
    FIST_KEYS = C.add_fist_keys(rig.body, SEX)
RH = rig.RH
ROOT = "A:/IdleRealm/art_src/characters/items"
items = []
if ITEM:
    with bpy.data.libraries.load(ROOT + "/working/items_sized.blend") as (s_, d_):
        d_.objects = [ITEM]
    for o in d_.objects:
        bpy.context.scene.collection.objects.link(o); o.parent = None; o.rotation_mode = 'QUATERNION'
    items = [bpy.data.objects[ITEM]]
R_BACK = Matrix(((0, -1, 0), (0, 0, 1), (-1, 0, 0))).to_4x4()

TF = {}
for sb, tb, sc_, tc in MAP:
    if tc is None:
        d = UP if tb == 'Head' else FWD
        ref = UP if tb == 'ToeBase' or tb.endswith('ToeBase') else FWD
    elif tc == 'HAND':
        d, ref = rig.HAND0[tb[:-4]], FWD
    else:
        d, ref = RH[tc] - RH[tb], (UP if tb.endswith(('Foot', 'ToeBase')) else FWD)
    TF[tb] = frame3(d, ref)
SF = {}
for sb, tb, sc_, tc in MAP:
    if sc_ is None:
        d = UP if tb == 'Head' else FWD
        ref = UP if tb.endswith('ToeBase') else FWD
    else:
        d, ref = rest_pos[sc_] - rest_pos[sb], (UP if tb.endswith(('Foot', 'ToeBase')) else FWD)
    SF[sb] = frame3(d, ref)

SCALE = RH['Hips'].z / rest_pos['pelvis'].z
print("RETARGET %s body %s: hip height %.3f vs lib %.3f, scale %.3f; body height %.3f vs lib %.3f" % (
    SEX, os.path.basename(GLB), RH['Hips'].z, rest_pos['pelvis'].z, SCALE, rig.height, SRC_H))


def make_pose(frame):
    rot, pos = frame
    P = rig.pose()
    for sb, tb, sc_, tc in MAP:
        P.Q[tb] = (rot[sb] @ rest_rot[sb].inverted()) @ SF[sb] @ TF[tb].transposed()
    return P


LEGFIX = opt.get('limbs', '1') != '0'
FLAT = opt.get('flat', '1') != '0'          # feet flat on the floor (standing clips)
UPRIGHT = opt.get('upright', '1') != '0'    # the bow riser upright, string toward the archer (the lib's hand roll is a spell hand)


def fix_limbs(P, pos):
    """arms and legs re-solved with rigkit's two-bone IK (exact hinge planes): target = the lib's wrist / ankle relative to its
    shoulder / hip, scaled by the limb length ratio; the elbow / knee points where the lib's does"""
    for a, S in SIDES:
        for (u, l, e, su, sl, se, lens, rest_pole, hand) in (
                (S + 'Arm', S + 'ForeArm', S + 'Hand', 'upperarm_' + a, 'lowerarm_' + a, 'hand_' + a, rig.L[S], Vector((0, 1, 0)), True),
                (S + 'UpLeg', S + 'Leg', S + 'Foot', 'thigh_' + a, 'calf_' + a, 'foot_' + a, rig.LEG[S], Vector((0, -1, 0)), False)):
            if hand:
                qh, qf = P.Q[e], None
            ls = (pos[sl] - pos[su]).length + (pos[se] - pos[sl]).length
            k = (lens[0] + lens[1]) / ls
            tgt = P.pos(u) + (pos[se] - pos[su]) * k
            mid = (pos[su] + pos[se]) * 0.5
            pole = pos[sl] - mid
            P._ik(u, l, e, tgt, pole, rest_pole, lens)
            if hand:
                d, t = qh @ rig.HAND0[S], qh @ rig.THUMB0[S]
                P.hand(S, d, t)
            elif FLAT:
                d = P.q(e) @ Vector((0, -1, 0)); P.Q[e] = rk.Rz(math.atan2(d.x, -d.y))


_cam = rig.camera
rig.camera = lambda d, sc_, t, **k: _cam(d, sc_, t, res=(720, 880))     # taller frame: a raised bow arm and the bow's top stay in view
VIEWS = {'front': (Vector((0, -1, 0.12)), 2.3, Vector((0, 0, 1.05))), 'side': (Vector((-1, 0, 0.12)), 2.3, Vector((0, 0, 1.05))),
         'back45': (Vector((1, 1, 0.12)), 2.3, Vector((0, 0, 1.0)))}
summary = {}
for clip in CLIPS:
    frames = CLIPDATA[clip]
    x0, y0 = frames[0][1]['pelvis'].x, frames[0][1]['pelvis'].y
    P0 = [make_pose(fr) for fr in frames]
    for p, fr in zip(P0, frames):          # hip: height change scaled, drift in place
        h = fr[1]['pelvis'] - rest_pos['pelvis']
        p.hip = RH['Hips'] + Vector(((fr[1]['pelvis'].x - x0) * SCALE, (fr[1]['pelvis'].y - y0) * SCALE, h.z * SCALE))
        p.pos_lib = fr[1]
    low = min(min(p.pos('LeftFoot').z, p.pos('RightFoot').z) for p in P0)
    dz = 0.0 if clip == 'Death01' else min(RH['LeftFoot'].z, RH['RightFoot'].z) - low
    n = len(frames)
    name = 'LIB_' + clip
    rig.new_action(name, n)
    if FIST_KEYS:
        sk_ = rig.body.data.shape_keys
        if sk_.animation_data is None:
            sk_.animation_data_create()
        sk_.animation_data.action = bpy.data.actions.new(name + '__fist')
    for f in range(n):
        P = P0[f]
        P.hip = P.hip + Vector((0, 0, dz))
        if LEGFIX:
            fix_limbs(P, P.pos_lib)
        if ITEM == 'bow':
            P.fist('Left', curl_deg=62.0)
        rig.key(P, f)
        for it in items:
            M = P.held('Left', angle=85.0) @ R_BACK
            if UPRIGHT:
                fa = P.pos('LeftHand') - P.pos('LeftForeArm')
                sl = max(0.0, min(1.0, (-fa.z / fa.length - 0.25) / 0.4))      # forearm hanging: tilt the top of the bow forward
                tt = math.radians(float(opt.get('tilt', 35.0))) * sl
                Xi, Zi = Vector((0, math.cos(tt), math.sin(tt))), Vector((0, -math.sin(tt), math.cos(tt)))
                uu = math.radians(float(opt.get('lat', 15.0))) * sl           # and the foot of the bow out to her left, clear of the leg
                Zi = nrm(Zi + Vector((-math.sin(uu), 0, 0)))
                Xi = nrm(Xi - Zi * Xi.dot(Zi))
                Yi = Zi.cross(Xi)
                Mu = Matrix((Xi, Yi, Zi)).transposed().to_4x4(); Mu.translation = M.translation
                M = Mu
            rk.key_matrix(it, M, f)
        for k in FIST_KEYS:
            kb = rig.body.data.shape_keys.key_blocks[k]
            kb.value = P.grip.get('Left' if k.endswith('L') else 'Right', 0.0)
            kb.keyframe_insert('value', frame=f)
    rig.audit(standing=False, solids=items)
    bad = rig.last_violations
    kinds = {}
    for b in bad:
        kinds.setdefault((b['check'], b['side']), []).append((b['f'], round(float(b['value']), 3)))
    for (c_, s_), l_ in sorted(kinds.items()):
        print("RTAUDIT %s %s %s: %s x%d frames %s worst %s" % (SEX, clip, c_, s_, len(l_), [x[0] for x in l_][:12], max(l_, key=lambda x: abs(x[1]))), flush=True)
    print("RTAUDIT %s %s: %s (%d frames, %d violations)" % (SEX, clip, "PASS" if not bad else "FAIL", n, len(bad)), flush=True)
    import strict_audit as SA
    sbad, st = SA.check(rig, items[0] if items else None, range(n), '%s %s' % (SEX, clip))
    worst = {}
    for f_, d_ in st.items():
        for part, (cnt, deep) in d_.items():
            if cnt:
                worst[part] = max(worst.get(part, 0.0), deep)
    print("RTSTRICT %s %s: %d (frame,part) hits; deepest per part cm %s" % (SEX, clip, len(sbad), {k: round(v * 100, 1) for k, v in worst.items()}), flush=True)
    summary[clip] = (n, len(bad), len(sbad), {k: round(v * 100, 1) for k, v in worst.items()})
    if MODE == 'stills':
        d = os.path.join(OUT, '%s_%s' % (SEX, clip))
        for o in bpy.data.objects:
            if o.type == 'MESH' and o not in items and o != rig.body:
                o.hide_render = True
        rig.sc.render.resolution_percentage = 100
        rig.render(d, list(range(n)), VIEWS)
os.makedirs(OUT, exist_ok=True)
json.dump({k: list(v) for k, v in summary.items()}, open(os.path.join(OUT, 'summary_%s.json' % SEX), 'w'))
print("RETARGET DONE", summary)
