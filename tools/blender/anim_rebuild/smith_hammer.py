"""Blacksmith hammering loop for a Meshy rigged .glb (the worked example of the create_body_animation skill).

  blender -b --python tools/blender/meshy_anim/blacksmith_hammering.py -- <out dir> [check|stills|gif] [glb]

check:  the rig check and the audit only (fast, no renders);
stills: key frames from the front and the side (+ the rig check and the audit);
gif:    every frame from the front, then export <out dir>/<glb name>_blacksmith.glb with all actions.
Afterwards (system Python): python tools/blender/meshy_anim/make_gif.py <out dir> ...

How it is built (copy this pattern for any prop-driven move):
1. The PROP leads: each key gives the hammer's grip point G and handle direction H (swing_dir angle) and
   the wanted wrist angle `dev`. The wrist comes from the grip, the forearm from `dev`, the elbow from both.
2. The contact key (impact) is solved FROM the contact: the anvil is placed where a natural impact pose
   (13 deg lean, elbow at the side, 22 deg ulnar wrist) puts the hammer face. Never place the prop first and
   then force the body to reach it.
3. Free keys slide the grip so the arm fits (solve_keys); contact keys keep the prop and nudge the lean.
4. Timing from the owner's reference gif (19 frames at 60 ms): hold high, 2-frame drop, impact + sparks,
   rest on the work while the body settles, quick lift.
"""
import bpy, sys, os, math, random
sys.path.insert(0, "A:/IdleRealm/tools/blender/meshy_anim")
from mathutils import Vector, Matrix
import rigkit as rk
from rigkit import D, nrm, swing_dir, grip_frame, wrist_from_grip, forearm_line

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weapons_lib as lib
sex, MODE = sys.argv[sys.argv.index('--') + 1:][:2]
GLB = lib.GLB[sex]
N = 28  # the original loop (24 fps)
rig = rk.Rig(GLB)
lib.fists(rig, sex)
HAM = lib.items(rig, ['smith_hammer'])[0]

# ------------------------------------------------------------------ layout (solved below)
HANDLE, HEAD_HALF = 0.262, 0.081                # grip -> head centre, head centre -> face
PALM_R = Vector((1, 0, 0))                     # right palm faces the body's centre line
LAYOUT = dict(AX=-0.13, AY=-0.50, TOP=1.00)    # anvil centre x, y, face height (start values)
FEET = {'Left': (Vector((0.15, -0.10, rig.RH['LeftFoot'].z)), 11.0),
        'Right': (Vector((-0.17, 0.10, rig.RH['RightFoot'].z)), -20.0)}
H_IMP = swing_dir(-6)                          # handle 6 deg below level at impact


def billet_top():
    return LAYOUT['TOP'] + 0.024


def contact_point():
    return Vector((LAYOUT['AX'] + 0.01, LAYOUT['AY'], billet_top()))


def jaw():
    return Vector((LAYOUT['AX'] + 0.17, LAYOUT['AY'] + 0.005, billet_top() - 0.004))


def impact_grip():
    H, F, n, d, t = grip_frame('Right', H_IMP, PALM_R)
    return contact_point() - HANDLE * H - HEAD_HALF * F


# ------------------------------------------------------------------ keys
# G grip point, H handle direction, dev wrist (radial +), lean/dip/yaw body, rc/pr right clavicle raise /
# protraction, lc left clavicle raise, hp head pitch. 'off' = contact keys: grip offset from the impact grip.
K = {
    0:  dict(G=(-0.34, 0.02, 1.86), H=tuple(swing_dir(122, 0.03)), dev=17, lean=3, dip=0.030, yaw=-10, rc=0.30, pr=-0.05, lc=0.0, hp=12),
    5:  dict(G=(-0.34, 0.05, 1.88), H=tuple(swing_dir(132, 0.03)), dev=22, lean=1, dip=0.026, yaw=-13, rc=0.33, pr=-0.08, lc=0.0, hp=12),
    6:  dict(G=(-0.22, -0.30, 1.48), H=tuple(swing_dir(62)), dev=10, lean=8, dip=0.036, yaw=-2, rc=0.18, pr=0.05, lc=0.03, hp=14),
    7:  dict(off=(0, 0, 0), H=tuple(H_IMP), dev=-22, lean=13, dip=0.050, yaw=6, rc=0.10, pr=0.15, lc=0.08, hp=18),
    9:  dict(off=(0, 0.008, 0.02), H=tuple(swing_dir(-1)), dev=-18, lean=15, dip=0.062, yaw=7, rc=0.14, pr=0.15, lc=0.12, hp=20),
    12: dict(off=(0, 0, 0.002), H=tuple(H_IMP), dev=-20, lean=14, dip=0.052, yaw=5, rc=0.08, pr=0.12, lc=0.06, hp=18),
    20: dict(off=(0, 0, 0.002), H=tuple(H_IMP), dev=-16, lean=12, dip=0.036, yaw=2, rc=0.06, pr=0.08, lc=0.02, hp=15),
    23: dict(G=(-0.20, -0.30, 1.32), H=tuple(swing_dir(82)), dev=0, lean=7, dip=0.030, yaw=0, rc=0.10, pr=0.04, lc=0.0, hp=14),
    25: dict(G=(-0.30, -0.14, 1.66), H=tuple(swing_dir(108, 0.02)), dev=10, lean=4, dip=0.030, yaw=-6, rc=0.22, pr=-0.02, lc=0.0, hp=12),
}
CONTACT = [k for k in K if 'off' in K[k]]
HOLDS = {5, 7, 12, 20}   # zero tangents: the top hold, the impact, the rest on the work


def body(P, kk):
    lean = kk['lean']
    P.torso(lean=lean, yaw=kk['yaw'], hip_shift=(0, 0.03 * lean / 18.0, -kk['dip']), head_pitch=kk['hp'])
    P.clavicle('Right', raise_=kk['rc'] * 0.55, forward=kk['pr'] * 0.6)
    P.clavicle('Left', raise_=kk['lc'] * 0.55, forward=0.08)
    for s in rk.SIDES:
        P.leg(s, FEET[s][0], FEET[s][1])


def right_arm_target(kk):
    H, F, n, d, t = grip_frame('Right', kk['H'], PALM_R)
    W = wrist_from_grip(kk['G'], d, n)
    return W, forearm_line(d, t, kk['dev']), (H, F, n, d, t)


def set_contact_grips():
    for k in CONTACT:
        K[k]['G'] = tuple(impact_grip() + Vector(K[k]['off']))


def place_anvil(upper_fwd=10.0, upper_out=8.0):
    """put the anvil where the designed impact pose lands the hammer"""
    kk = K[7]
    for _ in range(4):
        set_contact_grips()
        P = rig.pose(); body(P, kk)
        S = P.pos('RightArm')
        e_want = S + rig.L['Right'][0] * nrm((-math.sin(D(upper_out)), -math.sin(D(upper_fwd)), -math.cos(D(upper_fwd))))
        W, fd, _ = right_arm_target(kk)
        e_now = W - rig.L['Right'][1] * fd
        sh = e_want - e_now
        LAYOUT['AX'] += sh.x; LAYOUT['AY'] += sh.y; LAYOUT['TOP'] += sh.z
    set_contact_grips()
    print("ANVIL centre x %.3f y %.3f, face height %.3f m" % (LAYOUT['AX'], LAYOUT['AY'], LAYOUT['TOP']))


def solve_keys():
    for it in range(3):
        for k in sorted(K):
            kk = K[k]
            if k == 7:
                continue
            if k in CONTACT:   # prop stays on the work: nudge the lean (+-2 deg) for the best arm fit
                base, best = kk.setdefault('lean0', kk['lean']), None
                for i in range(21):
                    kk['lean'] = base - 2 + 0.2 * i
                    P = rig.pose(); body(P, kk)
                    W, fd, _ = right_arm_target(kk)
                    err = abs(P.elbow_error('Right', W, fd))
                    if best is None or err < best[0]:
                        best = (err, kk['lean'])
                kk['lean'] = best[1]
            else:              # free key: slide the grip so the arm fits with the wanted wrist angle
                P = rig.pose(); body(P, kk)
                W, fd, _ = right_arm_target(kk)
                S = P.pos('RightArm')
                e = W - rig.L['Right'][1] * fd
                r = (e - S).length
                kk['G'] = tuple(Vector(kk['G']) + (S - e) / r * (r - rig.L['Right'][0]))
    for k in sorted(K):
        kk = K[k]
        print("KEY %2d lean %5.1f dev %+5.1f grip (%.3f, %.3f, %.3f)" % ((k, kk['lean'], kk['dev']) + tuple(kk['G'])))


TONGS_LEN, DEV_L = 0.40, -8.0           # jaw -> left grip; left wrist a little toward the little finger
PALM_L = Vector((-0.9, 0.0, -0.4))      # left palm faces her midline, a little down (hammer-like grip)


def tongs_dir(az, el):
    """direction from the jaw to the left grip: az from +X toward +Y (her side, back toward her), el up"""
    return Vector((math.cos(D(el)) * math.cos(D(az)), math.cos(D(el)) * math.sin(D(az)), math.sin(D(el))))


def left_target(az, el, shock=0.0):
    J = jaw()
    TG = J + tongs_dir(az, el) * TONGS_LEN + Vector((0, 0, -shock))
    H, F, n, d, t = grip_frame('Left', J - TG, PALM_L)
    return wrist_from_grip(TG, d, n), forearm_line(d, t, DEV_L), (d, t)


def solve_tongs():
    """per key: the tongs angle at which the left arm fits with a natural wrist, the elbow bent ~70 deg, the
    upper arm not rolled past 70 deg, and the elbow, wrist and the tongs clear of her body (Pose.clearance)"""
    def cost(P, vols, S, az, el):
        W, fd, _ = left_target(az, el)
        e = W - rig.L['Left'][1] * fd
        up = e - S
        bend = math.degrees(up.angle(fd))
        c = abs(up.length - rig.L['Left'][0]) + 0.0004 * abs(bend - 70) + 0.002 * max(0.0, 30 - bend)
        J = jaw()
        TG = J + tongs_dir(az, el) * TONGS_LEN
        pts = [e, W] + [TG.lerp(J, t) for t in (0.0, 0.25, 0.5, 0.75)]
        for p in pts:
            c += 2.0 * max(0.0, 0.04 - P.clearance(p, vols)[0])
        P.arm_by_forearm('Left', W, fd)       # the upper arm's roll this elbow needs (audit limit 95)
        tw = rk.twist_deg(P.q('LeftShoulder').transposed() @ P.Q['LeftArm'], rig.DIR0['LeftArm'])
        return c + 0.002 * max(0.0, abs(tw) - 70)

    # ONE tongs angle for the whole loop: a smith holds the work steady while the body moves
    poses = []
    for k in sorted(K):
        P = rig.pose(); body(P, K[k])
        poses.append((k, P, P.volumes(), P.pos('LeftArm')))
    total = lambda az, el: sum(cost(P, v, S, az, el) for k, P, v, S in poses)
    best = None
    for az in range(-30, 151, 5):
        for el in range(-10, 61, 5):
            c = total(az, el)
            if best is None or c < best[0]:
                best = (c, az, el)
    for step in (1.0, 0.25):
        _, a0, e0 = best
        for da in range(-5, 6):
            for de in range(-5, 6):
                c = total(a0 + da * step, e0 + de * step)
                if c < best[0]:
                    best = (c, a0 + da * step, e0 + de * step)
    for k, P, v, S in poses:
        K[k]['taz'], K[k]['tel'] = best[1], best[2]
        W, fd, _ = left_target(best[1], best[2])
        print("TONGS key %2d az %.1f el %.1f elbow error %.4f m, cost %.4f"
              % (k, best[1], best[2], P.elbow_error('Left', W, fd), cost(P, v, S, best[1], best[2])))


place_anvil()
solve_keys()
solve_tongs()
tracks = rk.Keys({k: {n: v for n, v in K[k].items() if n not in ('off', 'lean0')} for k in K}, N, HOLDS)

# ------------------------------------------------------------------ build and key every frame
rig.new_action('Blacksmith_Hammering', N)
HAMMER_M, TONGS, POSES = [], [], []
for f in range(N + 1):
    kk = tracks.all(f)
    P = rig.pose()
    body(P, kk)
    W, fd, (H, F, n, d, t) = right_arm_target(kk)
    P.arm_by_forearm('Right', W, fd)
    P.hand('Right', d, t)
    P.fist('Right', 62, 60)
    # left hand on the tongs; the tongs pivot on the billet so the grip stays in reach
    shock = 0.012 * math.exp(-(f - 7) / 2.0) if 7 <= f <= 14 else 0.0
    WL, fdL, (dt, tt) = left_target(kk['taz'], kk['tel'], shock)
    P.arm_by_forearm('Left', WL, fdL)
    P.hand('Left', dt, tt)
    P.fist('Left', 58, 55)
    POSES.append(P)

# the original motion is done; only what this body needs to stay out of itself (hammer on the work: f7-20 locked)
SW = (0, -15, 15, -30, 30, -45, 45)
lib.declip(rig, POSES, 'Right', held=[(HAM, lambda P: P.held('Right') @ lib.R_ITEM)], apply_fn=lib.swivel_hand, extra=SW, lock=set(range(7, 21)), name=sex, margin=0.0)
lib.declip(rig, POSES, 'Left', apply_fn=lib.swivel_hand, extra=SW, name=sex, margin=0.0)
rig.new_action('Blacksmith_Hammering', N)
for f, P in enumerate(POSES):
    rig.key(P, f)
    HAMMER_M.append(P.held('Right'))
    TONGS.append(P.held('Left'))


def tongs_mat(f):
    """the tongs' matrix at frame f, the jaws always on the billet"""
    M = TONGS[f].copy()
    span = (jaw() - M.to_translation()).length
    T_ = M.to_translation()
    R_ = M.to_3x3()
    R_ = R_.col[1].rotation_difference(jaw() - T_).to_matrix() @ R_
    M = R_.to_4x4(); M.translation = T_ + (jaw() - T_).normalized() * (span - TONGS_LEN)
    return M


if MODE == 'bake':       # batch source: the arm action and the hammer's per-frame matrices and the tongs' (no anvil or log)
    lib.bake(rig, sex, 'hammer', N, {'smith_hammer': [HAMMER_M[f] @ lib.R_ITEM for f in range(N)],
                                         'tongs': [tongs_mat(f) for f in range(N)]})
    raise SystemExit(0)
# ------------------------------------------------------------------ props
AX, AY, TOP = LAYOUT['AX'], LAYOUT['AY'], LAYOUT['TOP']
IRON, DARK, WOOD = (0.16, 0.16, 0.18, 1), (0.10, 0.10, 0.11, 1), (0.30, 0.19, 0.10, 1)
bpy.ops.mesh.primitive_cylinder_add(radius=0.17, depth=TOP - 0.13, location=(AX, AY, (TOP - 0.13) / 2))
stump = bpy.context.object; stump.name = 'stump'
rk.material(stump, WOOD)
anvil = [stump, rk.box('anvil_foot', (0.2, 0.12, 0.028), (AX, AY, TOP - 0.105), IRON),
         rk.box('anvil_waist', (0.09, 0.06, 0.04), (AX, AY, TOP - 0.06), IRON),
         rk.box('anvil_face', (0.23, 0.08, 0.024), (AX, AY, TOP - 0.022), (0.24, 0.24, 0.27, 1))]
bpy.ops.mesh.primitive_cone_add(radius1=0.055, radius2=0.004, depth=0.24, location=(AX - 0.35, AY, TOP - 0.035), rotation=(0, -math.pi / 2, 0))
rk.material(bpy.context.object, IRON)
anvil.append(bpy.context.object)
rk.box('billet', (0.17, 0.018, 0.012), (AX + 0.02, AY, TOP + 0.012), (1.0, 0.45, 0.08, 1))
hammer = HAM
# tongs: grip at the origin, +Y toward the jaw (handle direction of the left grip)
parts = [rk.box('t%d' % i, (0.005, 0.25, 0.006), (dx, 0.18, 0), DARK) for i, dx in enumerate((-0.008, 0.008))]
parts.append(rk.box('tj', (0.014, 0.03, 0.012), (0, TONGS_LEN, 0), DARK))
tongs = rk.join(parts, 'tongs')
for f in range(N + 1):
    rk.key_matrix(hammer, HAMMER_M[f] @ lib.R_ITEM, f)
    M = TONGS[f].copy()
    span = (jaw() - M.to_translation()).length
    T_ = M.to_translation()
    R_ = M.to_3x3()
    R_ = R_.col[1].rotation_difference(jaw() - T_).to_matrix() @ R_      # the jaws always on the billet
    M = R_.to_4x4(); M.translation = T_ + (jaw() - T_).normalized() * (span - TONGS_LEN)
    rk.key_matrix(tongs, M, f)
# sparks at the impact
rng = random.Random(7)
P0 = contact_point() + Vector((0, 0, 0.01))
for i in range(18):
    a, vh, vz, life = rng.uniform(0, 2 * math.pi), rng.uniform(0.4, 1.2), rng.uniform(0.4, 1.4), rng.uniform(3, 7)
    o = rk.box('spark%d' % i, (0.006,) * 3, P0, (1.0, 0.85, 0.35, 1))
    for f in range(N + 1):
        t = (f - 7) / 24.0
        alive = 0 <= f - 7 <= life
        o.location = P0 + Vector((math.cos(a) * vh * t, math.sin(a) * vh * t, vz * t - 2.0 * t * t)) if alive else P0
        o.scale = (0.006,) * 3 if alive else (0.0001,) * 3
        o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
# the quality gate: measured from Blender's own evaluation of every frame
bad = rig.audit(planted={s: FEET[s][0] for s in rk.SIDES}, standing=True, solids=anvil + [hammer, tongs])
face_err = (HAMMER_M[7] @ Vector((0, HANDLE, HEAD_HALF)) - contact_point()).length
print("CONTACT hammer face to billet at impact: %.4f m" % face_err)
if face_err > 0.005:
    bad.append("hammer misses the billet by %.3f m" % face_err)

print("RESULT %s" % ("PASS" if not bad else "FAIL: %d problems" % len(bad)))
for b_ in bad[:40]:
    print("JOINT", b_)
lib.strict(rig, [hammer, tongs], N, sex + ' smith_hammer')
if MODE == 'check':
    raise SystemExit(0)
sc = rig.sc
for vn, dv in (('front', (-0.55, -1.0, 0.5)), ('side', (-1.0, 0.0, 0.14))):
    rig.camera(Vector(dv), 2.6, Vector((-0.05, -0.25, 1.08)), res=(360, 400))
    for f in range(N):
        sc.frame_set(f); sc.render.filepath = '%s/fr2/smith_hammer_%s_%s_%03d.png' % (lib.O, sex, vn, f); bpy.ops.render.render(write_still=True)
print("DONE", sex, N)
