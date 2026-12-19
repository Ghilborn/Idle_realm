"""Two-hand sword diagonal slash (one shot) for a Meshy rigged .glb.

  blender -b --python tools/blender/meshy_anim/two_hand_sword_slash.py -- <out dir> [check|stills|gif] [glb]

A descending diagonal cut (longsword Zornhau / kesa-giri): wind-up over her right shoulder, cut across the
body down to her left, follow through, recover to guard.  24 frames at 24 fps (1.0 s), plays once.

Body mechanics taken from longsword / kendo technique (no reference gif was available):
  - ONE cutting plane.  A real diagonal cut keeps the blade in a single plane tilted TILT deg off vertical:
    the blade swings from up over her right shoulder, through forward, down to her lower left
    (the hands stay at shoulder height there: this body's arm is only 0.44 m, so hands raised to head
    height end up in front of her face instead of out over the shoulder).  That plane
    IS the spec: the blade direction is one angle `th` along it (th 0 = up-right, 90 = forward,
    168 = down-left), and the edge leads the swing by itself, because grip_frame's working direction
    F = n_cut x H is the tangent of that rotation.
  - the cut is driven by the hips and chest, not the arms: the chest winds ~32 deg to her right at the top of
    the wind-up and unwinds past the hips to ~+16 deg at the strike, the arms only extend;
  - the lead (right) hand pushes, the rear (left) hand pulls the pommel SEP behind it; the two palms face
    each other round the handle (so the rear hand's palm normal is -n_cut) and both fists agree on the edge;
  - wrists cock radially at the top of the wind-up and roll ulnar through the strike: that snap is the cut;
  - weight starts on the back (right) foot and is driven forward over the front (left) foot, knees dipping
    as the cut lands (the dip is also what keeps the planted feet inside the legs' reach);
  - the hands finish at chest height with the blade pointing down and left, NOT down by her knees: the rear
    shoulder sits off the tilted cutting plane by about 0.85 * (hand-to-shoulder drop), so hands dropped to
    the knees put it further off the plane than the upper arm is long and the rear arm cannot reach at all;
  - the head watches the target throughout, never thrown back.

How it is built (the blacksmith_hammering.py pattern, with TWO hands on one prop):
1. The PROP leads: each key gives the blade angle `th` along the cutting plane and the lead-hand grip G.
2. Wrist deviation alone would leave both forearms IN the cutting plane (deviation turns the forearm inside
   the hand's own plane, which is where the handle lies), and the rear shoulder is well off that plane, so
   the rear arm could not reach.  Each wrist is therefore solved for deviation AND flexion
   (rigkit.forearm_line, 2 dof per arm) -- which is how a real rear wrist leaves the sword's plane.
3. Two nested solves.  Per key the grip G (3 dof) is slid until both arms can fit at all and the wrists,
   elbows, pommel and blade clear her body, staying near the designed path.  Then EVERY FRAME is solved:
   between keys the arm fit drifts and the wrists come out tens of degrees past their limits, so each frame
   interpolates the body and `th` and searches both wrists for the deviation and flexion that fit the arm
   exactly, keep the elbow in a working range and clear of her, and stay near the designed wrist feel and
   the previous frame (so there is no jitter).
4. Timing: ready 0, lift 4, top of the wind-up 8 (hold), cut 9-11, strike 12 (hold), follow-through 14,
   end of the follow-through 16 (hold), recovery 19-23 back to guard.
"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Matrix
import rigkit as rk
from rigkit import D, nrm, grip_frame, wrist_from_grip, forearm_line

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]
MODE = argv[1] if len(argv) > 1 else 'stills'
GLB = argv[2] if len(argv) > 2 else "A:/IdleRealm/reference_art/characters/Meshy/Outputs/Rigged Female with Animations.glb"
N = 24                      # frames at 24 fps (1.0 s), plays once

rig = rk.Rig(GLB)
problems = rig.check(os.path.join(OUT, 'rig_check_joints.png') if MODE == 'stills' else None)
if problems:
    raise SystemExit("rig check failed: %s" % problems)

# ------------------------------------------------------------------ the cutting plane
TILT = 32.0                                            # degrees off vertical: the diagonal of the cut
UP = nrm((-math.sin(D(TILT)), 0, math.cos(D(TILT))))   # "up" in the plane: up and to her right
FWD = Vector((0, -1, 0))
N_CUT = nrm(UP.cross(FWD))                             # plane normal = the lead hand's palm normal


def blade(th):
    """blade direction at angle th along the cutting plane (0 up-right, 90 forward, 168 down-left)"""
    return nrm(math.cos(D(th)) * UP + math.sin(D(th)) * FWD)


# ------------------------------------------------------------------ sword and stance
SEP = 0.13          # lead grip -> rear (pommel) grip, along the handle
GUARD_Y = 0.075     # grip origin -> crossguard
TIP = 1.00          # grip origin -> blade tip
POMMEL = -0.20
FEET = {'Left': (Vector((0.16, -0.16, rig.RH['LeftFoot'].z)), 9.0),       # front foot, slightly open
        'Right': (Vector((-0.185, 0.13, rig.RH['RightFoot'].z)), -24.0)}  # back foot, turned out

# ------------------------------------------------------------------ keys
# th blade angle along the cutting plane, G lead grip point (solved from here), dr/dl the designed wrist
# deviation (radial +) of the lead / rear hand, lean/yaw/dip/side body, rc/lc clavicle raise,
# hp/hy head pitch / yaw.
K = {
    0:  dict(th=62,  G=(-0.08, -0.30, 1.40), roll=0, dr=4,   dl=-6,  lean=7,  yaw=-12, dip=0.045, side=0,  rc=0.10, lc=0.06, hp=8,  hy=4),
    2:  dict(th=42,  G=(-0.11, -0.345, 1.455), roll=0, dr=10,  dl=0,   lean=5,  yaw=-20, dip=0.043, side=-2, rc=0.18, lc=0.10, hp=7,  hy=6),
    4:  dict(th=10,  G=(-0.15, -0.31, 1.50), roll=0, dr=12,  dl=-9,  lean=2,  yaw=-28, dip=0.040, side=-3, rc=0.26, lc=0.14, hp=5,  hy=8),
    8:  dict(th=-26, G=(-0.17, -0.29, 1.53), roll=0, dr=18,  dl=-11, lean=-4, yaw=-36, dip=0.038, side=-5, rc=0.34, lc=0.20, hp=2,  hy=12),
    11: dict(th=52,  G=(-0.05, -0.36, 1.58), roll=0, dr=0,   dl=-14, lean=16, yaw=2,   dip=0.050, side=0,  rc=0.20, lc=0.14, hp=12, hy=18),
    12: dict(th=104, G=(0.01, -0.37, 1.26),  roll=0, dr=-18, dl=-18, lean=30, yaw=20,  dip=0.066, side=4,  rc=0.08, lc=0.06, hp=16, hy=20),
    14: dict(th=126, G=(-0.03, -0.31, 1.17), roll=0, dr=-16, dl=-16, lean=33, yaw=26,  dip=0.082, side=7,  rc=0.04, lc=0.02, hp=18, hy=22),
    16: dict(th=138, G=(0.02, -0.29, 1.20),  roll=0, dr=-12, dl=-13, lean=29, yaw=24,  dip=0.076, side=6,  rc=0.04, lc=0.02, hp=17, hy=20),
    19: dict(th=116, G=(-0.07, -0.30, 1.25), roll=0, dr=-6,  dl=-9,  lean=15, yaw=8,   dip=0.055, side=2,  rc=0.08, lc=0.06, hp=12, hy=12),
    23: dict(th=62,  G=(-0.08, -0.30, 1.40), roll=0, dr=4,   dl=-6,  lean=7,  yaw=-12, dip=0.045, side=0,  rc=0.10, lc=0.06, hp=8,  hy=4),
}
EDGE_KEYS = {11, 12, 14}    # while the blade is cutting the edge must lead the swing: little roll here
HOLDS = {8, 12, 16}         # zero tangents: the top of the wind-up, the strike, the end of the follow-through
DEV_RANGE, FLEX_RANGE = (-27.0, 22.0), (-42.0, 46.0)
BLADE_PTS = (0.1, 0.25, 0.4, 0.55, 0.7, 0.85, 1.0)
ROLL_MAX = 75.0            # how far the fists may roll on the handle (the edge leads the swing at roll 0)
# What the roll really buys: it turns the wrist's own frame about the handle, so the forearm direction the
# arm needs can be spent on FLEXION (-42..46 deg of range) instead of DEVIATION (-27..22, much narrower).
# Over a 160 deg swing the forearm has to sweep far more than the deviation range allows, so without roll
# the wrist hits its bound mid-cut and the arm snaps to another configuration (a visible flick).
# The price is edge alignment, which only matters while the blade is actually cutting: EDGE_KEYS pay for it.
SWORD_MARGIN = 0.13        # how far the sword must clear the body capsules (see sword_clear)


def frange(lo, hi, step):
    return [lo + i * step for i in range(int((hi - lo) / step) + 1)]


def body(P, kk):
    lean = kk['lean']
    P.torso(lean=lean, yaw=kk['yaw'], side_bend=kk['side'],
            hip_shift=(0.012 * kk['side'] / 7.0, 0.035 * lean / 28.0, -kk['dip']),
            head_pitch=kk['hp'], head_yaw=kk['hy'])
    P.clavicle('Right', raise_=kk['rc'] * 0.55, forward=0.10)
    P.clavicle('Left', raise_=kk['lc'] * 0.55, forward=0.10)
    for s in rk.SIDES:
        P.leg(s, FEET[s][0], FEET[s][1])


def grips(kk, G=None, roll=None):
    """(wrist, hand line, thumb, palm normal) for the lead (Right) and rear (Left) hand on one handle.
    roll turns both fists together about the handle: at roll 0 the edge leads the swing exactly, but that
    pins the knuckles -- and as the blade passes the bottom of its arc the tangent swings backward, so at
    roll 0 the elbows would have to go in front of the hands and the arms cannot reach.  Real wrists roll
    on the handle as the cut finishes; the solver picks the roll, penalised so the edge stays near true."""
    G = Vector(G if G is not None else kk['G'])
    H = blade(kk['th'])
    pn0 = rk.rot(H, D(roll if roll is not None else kk['roll'])) @ N_CUT
    out = {}
    for side, pn, grip in (('Right', pn0, G), ('Left', -pn0, G - SEP * H)):
        _, F, n, d, t = grip_frame(side, H, pn)
        out[side] = (wrist_from_grip(grip, d, n), d, t, n)
    return out


def arm_cost(P, side, W, d, t, n, dev_want, vols, prev=None, fine=False):
    """search the wrist deviation and flexion of one arm.  Returns (cost, dev, flex, fit error).
    The fit error dominates: everything else only picks among the wrists that do fit."""
    S, (L1, L2) = P.pos(side + 'Arm'), rig.L[side]

    def cost(dev, flex):
        fd = forearm_line(d, t, dev, flex, n)
        e = W - L2 * fd
        up = e - S
        c = 10.0 * abs(up.length - L1)
        bend = math.degrees(up.angle(fd))
        c += 0.004 * (max(0.0, 32 - bend) + max(0.0, bend - 124))
        c += 0.0025 * abs(dev - dev_want) + 0.007 * abs(flex)
        # keep MARGIN in both wrists.  A wrist run up against its bound has nowhere to go as the blade
        # turns further, so the arm folds onto another configuration and the hands snap (a visible flick).
        c += 0.012 * max(0.0, abs(dev + 2.5) - 12) + 0.006 * max(0.0, abs(flex - 2.0) - 20)
        if prev:
            c += 0.006 * (abs(dev - prev[0]) + abs(flex - prev[1]))   # no branch switch: that is a flick
        P.arm_by_forearm(side, W, fd)
        ce = P.clearance(P.pos(side + 'ForeArm'), vols)[0]   # the elbow Blender will have, not the wanted one
        c += 5.0 * max(0.0, 0.035 - ce) + 40.0 * max(0.0, 0.015 - ce)       # elbow out of her body: hard
        tw = rk.twist_deg(P.q(side + 'Shoulder').transposed() @ P.Q[side + 'Arm'], rig.DIR0[side + 'Arm'])
        c += 0.003 * max(0.0, abs(tw) - 70) + 6.0 * max(0.0, abs(tw) - 88)  # arm not rolled past its limit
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
    return best[0], best[1], best[2], (W - L2 * fd - S).length - L1


def sword_clear(P, kk, G, vols):
    """how far the blade, the handle behind the rear fist and the pommel stay outside her body.
    The trunk capsule's radius is the trunk's THIN (front-to-back) half-width measured from the spine, so it
    sits well inside the real chest: the margin asked for here (SWORD_MARGIN) is that much wider than the
    sword's own half-thickness.  The audit's solid check on the real mesh is still the gate."""
    H = blade(kk['th'])
    G = Vector(G)
    pts = [G + H * (TIP * u) for u in BLADE_PTS] + [G - H * 0.21, G - H * 0.17]
    return min(P.clearance(p, vols)[0] for p in pts)


def solve_keys():
    """slide each key's grip until both arms can fit and nothing (wrist, elbow, pommel, blade) is in her"""
    for k in sorted(K):
        kk = K[k]
        P = rig.pose(); body(P, kk)
        vols = P.volumes()
        G0 = Vector(kk['G'])

        def cost(x):
            G = Vector(x[:3])
            roll = x[3]
            c = 2.5 * (G - G0).length + (0.02 if k in EDGE_KEYS else 0.0008) * abs(roll)
            H = blade(kk['th'])
            hs = grips(kk, G, roll)
            for side, dev_want, fist in (('Right', kk['dr'], Vector(G)),
                                         ('Left', kk['dl'], Vector(G) - SEP * H)):
                W, d, t, n = hs[side]
                c += arm_cost(P, side, W, d, t, n, dev_want, vols)[0]
                for pt, want in ((W, 0.045), (fist, 0.055)):  # wrists and fists clear of her: hard
                    c += 40.0 * max(0.0, want - P.clearance(pt, vols)[0])
            c += 40.0 * max(0.0, SWORD_MARGIN - sword_clear(P, kk, G, vols))   # the sword, hard
            return c

        x = [G0.x, G0.y, G0.z, kk['roll']]
        best = cost(x)
        step = 0.04
        while step > 0.0025:
            moved = False
            for ax, sc in enumerate((1, 1, 1, 400)):          # 0.04 m <-> 16 deg of roll
                for sg in (1, -1):
                    T = list(x); T[ax] += sg * step * sc
                    if ax == 3 and abs(T[3]) > ROLL_MAX:
                        continue
                    c = cost(T)
                    if c < best - 1e-6:
                        x, best, moved = T, c, True
            if not moved:
                step *= 0.5
        G = Vector(x[:3])
        kk['G'], kk['roll'] = tuple(G), x[3]
        hs = grips(kk)
        fits = []
        for sd, dw in (('Right', kk['dr']), ('Left', kk['dl'])):
            W, d, t, n = hs[sd]
            fits.append(arm_cost(P, sd, W, d, t, n, dw, vols)[3])
        print("KEY %2d th %+4.0f grip (%+.3f,%+.3f,%+.3f) moved %.3f m, roll %+5.1f, fit R %+.4f L %+.4f, "
              "sword clear %+.3f m"
              % (k, kk['th'], G.x, G.y, G.z, (G - G0).length, kk['roll'], fits[0], fits[1],
                 sword_clear(P, kk, G, vols)))


print("PLANE tilt %.0f deg, up-axis %s, normal %s"
      % (TILT, tuple(round(v, 3) for v in UP), tuple(round(v, 3) for v in N_CUT)))
solve_keys()
tracks = rk.Keys(K, N, HOLDS, cyclic=False)

# ------------------------------------------------------------------ build and key every frame
rig.new_action('Two_Hand_Sword_Slash', N)
SWORD_M = []
prev = {s: None for s in rk.SIDES}
def fit_wrists(P, kk, G, vols, prev, fine, roll=None):
    """solve both wrists on this grip; returns ({side: (dev, flex, err, W, d, t, n)}, worst fit error)"""
    out, worst = {}, 0.0
    hs = grips(kk, G, roll)
    for side, dev_want in (('Right', kk['dr']), ('Left', kk['dl'])):
        W, d, t, n = hs[side]
        _, dev, flex, err = arm_cost(P, side, W, d, t, n, dev_want, vols, prev[side], fine=fine)
        out[side] = (dev, flex, err, W, d, t, n)
        worst = max(worst, abs(err))
    return out, worst


# ---- pass 1: per-frame grip correction.  The keys were solved for a grip both arms can reach, but the
# interpolation between them can pass through grips that are unreachable, and then the IK re-solves the
# forearm and the wrists come out past their limits.  Every frame gets the same bounded, penalised search
# (grip within 5 cm of the interpolated path, fists' roll within 14 deg) -- every frame, not only the ones
# that fail, because a correction applied to one frame alone makes its wrists jump against its neighbours'.
FIX = []
for f in range(N):
    kk = tracks.all(f)
    P = rig.pose(); body(P, kk)
    vols = P.volumes()
    G0, roll0 = Vector(kk['G']), kk['roll']

    def gcost(x):
        T = Vector(x[:3])
        if (T - G0).length > 0.05 or abs(x[3] - roll0) > 14 or abs(x[3]) > ROLL_MAX:
            return 1e3
        c = 4.0 * (T - G0).length + 0.004 * abs(x[3] - roll0)
        c += 40.0 * max(0.0, SWORD_MARGIN - sword_clear(P, kk, T, vols))
        return c + fit_wrists(P, kk, T, vols, {s: None for s in rk.SIDES}, False, x[3])[1] * 10.0

    x, best, step = [G0.x, G0.y, G0.z, roll0], None, 0.02
    best = gcost(x)
    while step > 0.002:
        moved = False
        for ax, sc in enumerate((1, 1, 1, 400)):
            for sg in (1, -1):
                T = list(x); T[ax] += sg * step * sc
                c = gcost(T)
                if c < best - 1e-6:
                    x, best, moved = T, c, True
        if not moved:
            step *= 0.5
    FIX.append([x[0] - G0.x, x[1] - G0.y, x[2] - G0.z, x[3] - roll0])

# ---- pass 2: smooth the corrections, so no single frame is pulled off the path on its own
for _ in range(2):
    FIX = [[(0.25 * FIX[max(0, f - 1)][i] + 0.5 * FIX[f][i] + 0.25 * FIX[min(N - 1, f + 1)][i])
            for i in range(4)] for f in range(N)]
print("FIX grips moved %.3f m at most, roll %.0f deg at most"
      % (max(Vector(c[:3]).length for c in FIX), max(abs(c[3]) for c in FIX)))

# ---- pass 3: pose and key every frame
for f in range(N):
    kk = tracks.all(f)
    P = rig.pose()
    body(P, kk)
    vols = P.volumes()
    G = Vector(kk['G']) + Vector(FIX[f][:3])
    roll = kk['roll'] + FIX[f][3]
    sol, worst = fit_wrists(P, kk, G, vols, prev, True, roll)
    rep = []
    for side, curl in (('Right', 64), ('Left', 62)):
        dev, flex, err, W, d, t, n = sol[side]
        if prev[side]:
            fast = 18 + 0.6 * abs(kk['th'] - tracks.all(max(0, f - 1))['th'])   # the cut itself turns fast
            if max(abs(dev - prev[side][0]), abs(flex - prev[side][1])) > fast:
                print("JUMP f%02d %s wrist jumps %+.0f/%+.0f deg from the frame before (a visible flick)"
                      % (f, side, dev - prev[side][0], flex - prev[side][1]))
        prev[side] = (dev, flex)
        P.arm_by_forearm(side, W, forearm_line(d, t, dev, flex, n))
        P.hand(side, d, t)
        P.fist(side, curl, 58)
        rep.append("%s dev %+6.1f flex %+6.1f fit %+.4f reach %.3f"
                   % (side[0], dev, flex, err, (W - P.pos(side + 'Arm')).length))
    print("FRAME %2d th %+4.0f roll %+5.1f | %s | sword clear %+.3f m"
          % (f, kk['th'], roll, " | ".join(rep), sword_clear(P, kk, G, vols)))
    rig.key(P, f)
    SWORD_M.append(P.held('Right'))

# ------------------------------------------------------------------ props
STEEL, EDGE, WOOD, BRASS = (0.42, 0.44, 0.48, 1), (0.72, 0.74, 0.78, 1), (0.22, 0.13, 0.08, 1), (0.52, 0.40, 0.16, 1)
# sword: grip at the origin, +Y along the handle toward the tip, +Z the edge
bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=0.26, location=(0, (GUARD_Y + POMMEL) / 2 + 0.02, 0),
                                    rotation=(math.pi / 2, 0, 0))
grip = bpy.context.object; rk.material(grip, WOOD)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.028, location=(0, POMMEL + 0.02, 0))
pommel = bpy.context.object; rk.material(pommel, BRASS)
bl = rk.box('blade', (0.007, (TIP - 0.07 - GUARD_Y) / 2, 0.024),
            (0, GUARD_Y + (TIP - 0.07 - GUARD_Y) / 2, 0), EDGE)
bpy.ops.mesh.primitive_cone_add(radius1=0.024, radius2=0.002, depth=0.07, location=(0, TIP - 0.035, 0),
                                rotation=(-math.pi / 2, 0, 0), vertices=4)
point = bpy.context.object
point.scale = (0.3, 1.0, 1.0)
rk.material(point, EDGE)
sword = rk.join([grip, pommel, bl, point], 'sword')          # thin: a good solid proxy
guard = rk.box('sword_guard', (0.085, 0.013, 0.019), (0, GUARD_Y, 0), STEEL)
guard.rotation_mode = 'QUATERNION'
rk.box('ground', (4.0, 4.0, 0.005), (0, -0.2, -0.005), (0.21, 0.20, 0.19, 1))
for f in range(N):
    rk.key_matrix(sword, SWORD_M[f], f)
    rk.key_matrix(guard, SWORD_M[f], f)

# ------------------------------------------------------------------ the quality gate
bad = rig.audit(planted={s: FEET[s][0] for s in rk.SIDES}, standing=True, solids=[sword, guard])
tip = [SWORD_M[f] @ Vector((0, TIP, 0)) for f in range(N)]
speed = max((tip[f + 1] - tip[f]).length for f in range(N - 1))
print("CUT tip f08 top (%s), f12 strike (%s), f16 end (%s)"
      % tuple(", ".join("%+.2f" % v for v in tip[f]) for f in (8, 12, 16)))
print("CUT fastest frame %.3f m (%.1f m/s), f09-f12 %.3f m"
      % (speed, speed * 24, sum((tip[f + 1] - tip[f]).length for f in range(9, 12))))
if speed * 24 < 6.0:
    bad.append("the cut is too slow to read as a strike (%.1f m/s)" % (speed * 24))

print("RESULT %s" % ("PASS" if not bad else "FAIL: %d problems" % len(bad)))
if MODE == 'check':
    raise SystemExit(0 if not bad else 1)
if bad and MODE == 'gif':
    raise SystemExit("not rendering a failing animation")

# ------------------------------------------------------------------ render
VIEWS = {'front': ((-0.5, -1.0, 0.42), 3.1, (0.0, -0.30, 1.30))}
if MODE == 'stills':
    VIEWS['side'] = ((-1.0, 0.0, 0.10), 3.1, (0, -0.30, 1.30))       # from her right
    VIEWS['left'] = ((1.0, 0.22, 0.10), 3.1, (0, -0.30, 1.30))       # from her left, a little behind
    rig.render(OUT, [0, 2, 4, 8, 10, 12, 14, 16, 19, 23], VIEWS)
else:
    rig.render(OUT, list(range(N)), VIEWS)
    rig.export(os.path.join(OUT, os.path.splitext(os.path.basename(GLB))[0].replace(' ', '_') + '_two_hand_slash.glb'))
print("DONE")
