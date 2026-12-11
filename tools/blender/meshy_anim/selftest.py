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
GLB = argv[0] if argv else "A:/IdleRealm/reference_art/characters/Meshy/Outputs/Rigged Female with Animations.glb"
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


def natural_arms(P):
    for s in rk.SIDES:
        sg = -1 if s == 'Right' else 1
        P.arm(s, P.pos(s + 'Arm') + Vector((sg * 0.06, -0.06, -0.42)), Vector((sg * 0.4, 1.0, 0.0)))


CASES = [  # (name, pose function, checks of which at least one must fire, Blender-side tamper)
    ('natural standing pose (must pass)', natural, None, None),
    ('head thrown back', head_back, {'head_pitch'}, None),
    ('head tilted to the shoulder', head_tilt, {'head_roll'}, None),
    ('standing on the toes', tiptoe, {'heel_up', 'foot_tilt'}, None),
    ('elbow bent backward', elbow_backward, {'arm_twist', 'elbow_bend'}, None),
    ('forearm bent off its hinge', broken_forearm, {'elbow_plane'}, None),
    ('hand inside the head', hand_in_head, {'inside_body'}, None),
    ('knee bent backward', knee_backward, {'leg_twist', 'knee_bend'}, None),
    ('trunk thrown back', lean_back, {'torso_lean', 'balance'}, None),
    ('arm target out of reach', out_of_reach, {'reach'}, None),
    ('wrist cocked sideways', wrist_bent, {'wrist_dev'}, None),
    ('feet through the floor', sink, {'sink'}, None),
    ('planted foot sliding', slide, {'drift'}, None),
    ('off balance', off_balance, {'balance'}, None),
    ('bone posed by its own axes in Blender (bypassing rigkit)', natural, {'head_pitch', 'head_roll', 'head_yaw'},
     ('Head', Quaternion((1, 0, 0), D(70)))),
    ('bone moved off its joint', natural, {'stretch'}, ('loc', 'LeftForeArm')),
    ('body through a prop', natural, {'solid'}, 'prop'),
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

bad = rig.audit(planted={s: ANK[s] for s in rk.SIDES}, standing=True, solids=[prop])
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
