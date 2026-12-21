"""Self-test of the quality gate (rigkit.Rig.audit): frame 0 is a natural standing pose that must PASS; every
other frame recreates one known bad-animation fault (the ones Sonnet's first blacksmith had, and more) and the
audit must catch it. Run after any change to rigkit.py, and on a new body model before animating it:

  blender -b --python tools/blender/meshy_anim/selftest.py -- [glb]

Prints SELFTEST lines; exit code 1 when a fault slips through or the good pose fails.
"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion
import rigkit as rk
from rigkit import D, nrm, Rx, Ry

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
GLB = argv[0] if argv else "A:/IdleRealm/reference_art/characters/Meshy/Outputs/Female Hero/Rigged Female with Animations.glb"
rig = rk.Rig(GLB)
if rig.check():
    raise SystemExit("rig check failed")
RH = rig.RH
ANK = {s: RH[s + 'Foot'].copy() for s in rk.SIDES}


def natural(P, lean=0.0, side_out=0.0):
    """relaxed standing: arms hanging with a soft elbow, thumbs forward, feet flat"""
    P.torso(lean=lean)
    for s in rk.SIDES:
        P.leg(s, ANK[s], 0.0)
    for s in rk.SIDES:
        sg = -1 if s == 'Right' else 1
        S = P.pos(s + 'Arm')
        W = S + Vector((sg * (0.06 + side_out), -0.06, -0.42))
        P.arm(s, W, Vector((sg * 0.4, 1.0, 0.0)))
        fd = nrm(P.pos(s + 'Hand') - P.pos(s + 'ForeArm'))
        t = nrm(Vector((0, -1, 0)) - fd * Vector((0, -1, 0)).dot(fd))
        P.hand(s, fd, t)
        P.fist(s, open_deg=15)


def head_back(P):
    natural(P); P.Q['Head'] = P.q('Spine2') @ Rx(D(-60))


def nod_up(P):
    natural(P); P.nod(20.0)


def nod_back(P):
    natural(P); P.nod(75.0)


def head_tilt(P):
    natural(P); P.Q['Head'] = P.q('Spine2') @ Ry(D(40))


def tiptoe(P):
    """Sonnet's 'on her toes': hips raised and feet pointed"""
    P.torso(hip_shift=(0, 0, 0.07))
    for s in rk.SIDES:
        P.leg(s, ANK[s] + Vector((0, 0.03, 0.08)), 0.0)
        P.Q[s + 'Foot'] = Rx(D(50))
    for s in rk.SIDES:
        P.arm(s, P.pos(s + 'Arm') + Vector((0.06 if s == 'Left' else -0.06, -0.06, -0.42)), Vector((0, 1, 0)))


def elbow_backward(P):
    natural(P)
    S = P.pos('RightArm')
    P.arm('Right', S + Vector((-0.05, 0.10, -0.38)), Vector((0, -1, 0)))   # elbow pointing forward


def elbow_raised(P):
    """hands in front of the chest with the elbow lifted to face height and the forearm hanging back down to the
    hand (owner 2026-12-16, mining f07)"""
    natural(P)
    S = P.pos('RightArm')
    P.arm('Right', S + Vector((0.02, -0.30, -0.14)), Vector((-0.2, -0.4, 1.0)))


def owner_L(P):
    """the owner's strike shape (2026-12-16 drawing): leaning into the work, each upper arm hangs down from the
    shoulder, the elbow is the arm's lowest point (a little back), the forearm runs about level forward to the
    hands together on a shaft in front of the belly"""
    natural(P, lean=25)
    for s in rk.SIDES:
        sg = -1 if s == 'Right' else 1
        S, (L1, L2) = P.pos(s + 'Arm'), rig.L[s]
        E = S + Vector((-sg * 0.03, 0.02, -0.97 * L1))
        W = E + nrm(Vector((-sg * 0.35, -1.0, 0.08))) * L2
        P.arm(s, W, Vector((sg * 0.25, 0.3, -1.0)))
        fd = nrm(W - P.pos(s + 'ForeArm'))
        P.hand(s, fd, nrm(Vector((0, 0, 1)) - fd * fd.z))
        P.fist(s)


def bowed_up(P):
    """round 4 of the mining fix (rejected): arms reaching forward and down to the shaft, nearly straight, the
    elbow bowed up and out a few cm above the shoulder-wrist line"""
    natural(P, lean=25)
    for s in rk.SIDES:
        sg = -1 if s == 'Right' else 1
        S, (L1, L2) = P.pos(s + 'Arm'), rig.L[s]
        W = S + nrm(Vector((-sg * 0.30, -1.0, -0.75))) * 0.93 * (L1 + L2)
        P.arm(s, W, Vector((sg * 0.6, -0.2, 1.0)))


def broken_forearm(P):
    """Sonnet-style: a forearm rotated by its bone axes, off the elbow hinge"""
    natural(P)
    fa = 'RightForeArm'
    P.Q[fa] = rk.rot((0, 1, 0), D(70)) @ P.Q[fa]


def hand_in_head(P):
    natural(P)
    P.arm('Right', P.pos('Head') + P.q('Head') @ rig.shapes()['head_off'], Vector((-1, 0, -0.5)))


def knee_backward(P):
    natural(P)
    P._ik('RightUpLeg', 'RightLeg', 'RightFoot', ANK['Right'] + Vector((0, 0.0, 0.10)),
          Vector((0, 1, 0)), Vector((0, -1, 0)), rig.LEG['Right'])


def lean_back(P):
    natural(P, lean=-35)


def out_of_reach(P):
    natural(P)
    P.arm('Right', P.pos('RightArm') + Vector((-0.2, -0.9, 0.0)), Vector((0, 1, -1)))


def wrist_bent(P):
    natural(P)
    d, t, n, W = P.hand_axes('Right')
    P.hand('Right', nrm(math.cos(D(65)) * d + math.sin(D(65)) * t), nrm(-math.sin(D(65)) * d + math.cos(D(65)) * t))


def sink(P):
    natural(P)
    P.hip = P.hip + Vector((0, 0, -0.08))
    for s in rk.SIDES:
        P.leg(s, ANK[s] + Vector((0, 0, -0.06)), 0.0)


def slide(P):
    natural(P)
    P.leg('Left', ANK['Left'] + Vector((0.0, -0.06, 0.0)), 0.0)


def off_balance(P):
    """bent well forward with the hips pushed forward too (instead of back): she would fall on her face"""
    P.torso(lean=55, hip_shift=(0, -0.14, -0.03))
    for s in rk.SIDES:
        P.leg(s, ANK[s], 0.0)
    natural_arms(P)


def gripped(P, dev=20.0, flex=-25.0):
    """a power grip whose wrist is set by forearm_line's deviation AND flexion: both are inside the limits
    here, and Pose.measure must report exactly what was asked (printed below).  The grip is slid along the
    shoulder line first so the arm fits exactly -- without that the IK re-solves the forearm and the wrist
    angles come out a couple of degrees off what was asked."""
    natural(P)
    S, (L1, L2) = P.pos('RightArm'), rig.L['Right']
    # the handle tilt and grip point are picked so the elbow also hangs below the shoulder-wrist line
    # ('elbow_down', owner 2026-12-16): the first candidate that gives a natural arm
    for hz in (0.25, 0.6, 1.0, 1.6, 2.5, 4.0):
        for off in ((-0.04, -0.25, -0.21), (-0.04, -0.22, -0.30), (-0.06, -0.18, -0.36)):
            H = nrm((-0.35, -1.0, hz))
            _, F, n, d, t = rk.grip_frame('Right', H, (1.0, 0.0, 0.35))
            fd = rk.forearm_line(d, t, dev, flex, n)
            W = rk.wrist_from_grip(S + Vector(off), d, n)
            e = W - L2 * fd
            W += (S - e).normalized() * ((e - S).length - L1)       # exact fit
            dr = rk.elbow_drop(S, W - L2 * fd, W)
            if dr is None or dr > 0.03:
                break
        if dr is None or dr > 0.03:
            break
    P.arm_by_forearm('Right', W, fd)
    P.hand('Right', d, t)
    P.fist('Right')
    return dev, flex


def wrist_flexed_too_far(P):
    gripped(P, dev=8.0, flex=78.0)


def natural_arms(P):
    for s in rk.SIDES:
        sg = -1 if s == 'Right' else 1
        P.arm(s, P.pos(s + 'Arm') + Vector((sg * 0.06, -0.06, -0.42)), Vector((sg * 0.4, 1.0, 0.0)))


CASES = [  # (name, pose function, checks of which at least one must fire, Blender-side tamper)
    ('natural standing pose (must pass)', natural, None, None),
    ('head thrown back', head_back, {'head_pitch'}, None),
    ('head tilted to the shoulder', head_tilt, {'head_roll'}, None),
    ('head raised 20 deg by Pose.nod (must pass)', nod_up, None, None),
    ('head raised 75 deg by Pose.nod: thrown back', nod_back, {'head_pitch'}, None),
    ('standing on the toes', tiptoe, {'heel_up', 'foot_tilt'}, None),
    ('elbow bent backward', elbow_backward, {'arm_twist', 'elbow_bend'}, None),
    ('elbow raised, forearm hanging back to the hand (mining v1)', elbow_raised, {'elbow_down', 'strike_elbow'}, None),
    ('strike: upper arms hang, elbows lowest, forearms level (must pass)', owner_L, None, None),
    ('strike: arms bowed up over the shoulder-wrist line (mining v2)', bowed_up, {'elbow_down', 'strike_elbow'}, None),
    ('forearm bent off its hinge', broken_forearm, {'elbow_plane'}, None),
    ('hand inside the head', hand_in_head, {'inside_body'}, None),
    ('knee bent backward', knee_backward, {'leg_twist', 'knee_bend'}, None),
    ('trunk thrown back', lean_back, {'torso_lean', 'balance'}, None),
    ('arm target out of reach', out_of_reach, {'reach'}, None),
    ('wrist cocked sideways', wrist_bent, {'wrist_dev'}, None),
    ('grip with the wrist deviated and flexed (must pass)', gripped, None, None),
    ('wrist flexed past its limit', wrist_flexed_too_far, {'wrist_flex'}, None),
    ('feet through the floor', sink, {'sink'}, None),
    ('planted foot sliding', slide, {'drift'}, None),
    ('off balance', off_balance, {'balance'}, None),
    ('bone posed by its own axes in Blender (bypassing rigkit)', natural, {'head_pitch', 'head_roll', 'head_yaw'},
     ('Head', Quaternion((1, 0, 0), D(70)))),
    ('bone moved off its joint', natural, {'stretch'}, ('loc', 'LeftForeArm')),
    ('body through a prop', natural, {'solid'}, 'prop'),
    ('prop beside the body, its box round it (must pass)', natural, None, 'prop2'),
]

rig.new_action('selftest', len(CASES))
for f, (name, fn, want, tamper) in enumerate(CASES):
    P = rig.pose()
    fn(P)
    rig.key(P, f)
    if isinstance(tamper, tuple) and tamper[0] != 'loc':
        pb = rig.pb(tamper[0])
        pb.rotation_quaternion = tamper[1]
        pb.keyframe_insert('rotation_quaternion', frame=f)
    elif isinstance(tamper, tuple):
        pb = rig.pb(tamper[1])
        pb.location = (0.0, 0.08, 0.0)
        pb.keyframe_insert('location', frame=f)
        pb.location = (0, 0, 0)
        for g in (f - 1, f + 1):
            pb.keyframe_insert('location', frame=g)
def constant(obj):
    """step keys: every frame is its own test case"""
    act = obj.animation_data.action
    for fc in (fc for ly in act.layers for st in ly.strips for bag in st.channelbags for fc in bag.fcurves):
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT'


constant(rig.arm)

# a box across the right thigh, there only on its frame
fp = CASES.index([c for c in CASES if c[3] == 'prop'][0])
thigh = (RH['RightUpLeg'] + RH['RightLeg']) * 0.5
prop = rk.box('test_prop', (0.12, 0.12, 0.05), thigh, (0.5, 0.4, 0.3, 1))
for f in range(len(CASES)):
    prop.scale = (0.12, 0.12, 0.05) if f == fp else (1e-4,) * 3
    prop.keyframe_insert('scale', frame=f)
constant(prop)
# two bars in front of and behind the left thigh, one object: its bounding box holds the thigh, its mesh does not
# (a sword's crossguard box round the wrist): the solid check must judge the mesh, not the box
fp2 = CASES.index([c for c in CASES if c[3] == 'prop2'][0])
thigh_l = (RH['LeftUpLeg'] + RH['LeftLeg']) * 0.5
bars = [rk.box('test_bar%d' % k, (0.08, 0.02, 0.10), thigh_l + Vector((0, sg * 0.16, 0)), (0.5, 0.4, 0.3, 1))
        for k, sg in enumerate((-1, 1))]
prop2 = rk.join(bars, 'test_prop2')
for f in range(len(CASES)):
    prop2.scale = (1, 1, 1) if f == fp2 else (1e-4,) * 3
    prop2.keyframe_insert('scale', frame=f)
constant(prop2)

fg = [i for i, c in enumerate(CASES) if c[1] is gripped][0]
P = rig.pose()
ask = gripped(P)
got = P.measure()
print("SELFTEST forearm_line asked dev %+.1f flex %+.1f -> measured dev %+.1f flex %+.1f"
      % (ask[0], ask[1], got['wrist_dev_Right'], got['wrist_flex_Right']))
if max(abs(ask[0] - got['wrist_dev_Right']), abs(ask[1] - got['wrist_flex_Right'])) > 0.5:
    print("SELFTEST FAIL forearm_line does not produce the wrist angles it is given")
    raise SystemExit(1)

# from_frame: a frame of the model's own walk read into a Pose must give Blender's own joint positions
acts = [a.name for a in bpy.data.actions if 'walk' in a.name.lower()] or [a.name for a in bpy.data.actions]
if acts:
    keep_act = rig.arm.animation_data.action if rig.arm.animation_data else None
    P = rk.Pose.from_frame(rig, acts[0], 7)
    rig.arm.animation_data.action = bpy.data.actions[acts[0]]
    rig.sc.frame_set(7)
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    ae = rig.arm.evaluated_get(dg)
    err = max((ae.pose.bones[rig.full[n]].matrix.translation - P.pos(n)).length for n in rig.BN)
    # a clip may move non-root bones a little (the female walk moves both UpLegs 2 mm); rigkit keeps bones on
    # their joints by design, so that much is allowed, nothing more
    offs = max([ae.pose.bones[rig.full[n]].location.length for n in rig.BN if rig.PAR[n] is not None] + [0.0])
    print("SELFTEST from_frame %s f7: max joint error %.6f m (the clip's own bone offsets %.6f m)" % (acts[0], err, offs))
    rig.arm.animation_data.action = keep_act
    for pb in rig.arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    if err > 1e-3 + offs:
        print("SELFTEST FAIL Pose.from_frame does not read the clip's pose")
        raise SystemExit(1)

STRIKE = {i for i, c in enumerate(CASES) if c[1] in (elbow_raised, owner_L, bowed_up)}
bad = rig.audit(planted={s: ANK[s] for s in rk.SIDES}, standing=True, solids=[prop, prop2], strike=STRIKE)
failed = 0
for f, (name, fn, want, tamper) in enumerate(CASES):
    got = sorted({b.split()[2].rstrip(':') for b in bad if b.startswith('f%02d ' % f)})
    if want is None:
        ok = not got
    else:
        ok = bool(want & set(got))
    failed += not ok
    print("SELFTEST %s f%02d %-58s caught: %s" % ("ok  " if ok else "FAIL", f, name, ", ".join(got) or "nothing"))
print("SELFTEST %s" % ("PASS: every fault caught, the natural pose clean" if not failed else "FAIL: %d case(s)" % failed))
raise SystemExit(1 if failed else 0)
