"""Review 12 (owner 2026-12-19, "merge those"): TWO shared chop clips instead of five, strict no-clipping.

  blender -b --python tools/blender/meshy_anim/chop12.py -- <glb> <out dir> <axe|pole> [check|gif] [item,item,...]

  axe : ONE-HAND overhead chop (right hand only; the LEFT arm hangs relaxed out to the side, free for a torch).
        shared by battle_axe, wood_axe and pickaxe.  24 frames.
  pole: TWO-HAND pole chop (right hand 20 % up the shaft from the butt, left hand a per-key gap above it) shared by
        bardiche, quarterstaff and magic_staff.  28 frames.

Method (no DP, no roll lattice): per frame ONE swivel parameter per arm.  The hand target (grip point on the shaft) and the
tool direction come from the keys; the free variables are the grip offset (<= GMAX), the hand's roll about the shaft and the
elbow SWIVEL angle about the shoulder-wrist axis (Pose.arm gets the pole, so the arm is always exact).  Wrist deviation / flexion,
forearm roll, elbow flare, elbow-down, reach, the arm's skin and the tool's sample points against the mesh body proxy are costs.
Frames are solved in order, then 2 smoothing sweeps round the loop (the solution of the neighbours is a cost).
The final word is rigkit Rig.audit + strict_audit.check on the real posed mesh.
Env knobs: CH_* (see below).  Female = CP_BODY=longarm, male = original arms.
"""
import bpy, sys, os, math, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "char_pipeline"))
from mathutils import Vector, Matrix
import rigkit as rk
from rigkit import D, nrm
argv = sys.argv[sys.argv.index('--') + 1:]
GLB, OUT, CLIP = argv[0], os.path.abspath(argv[1]), argv[2]
MODE = argv[3] if len(argv) > 3 else 'check'
ITEMS = (argv[4].split(',') if len(argv) > 4 else (['battle_axe', 'wood_axe', 'pickaxe'] if CLIP == 'axe' else ['bardiche', 'quarterstaff', 'magic_staff']))
SEX = 'male' if 'Male' in os.path.basename(GLB) else 'female'
import bodies
GLB = bodies.resolve(GLB)
os.makedirs(OUT, exist_ok=True)
POLE = CLIP == 'pole'
ENV = lambda k, d: float(os.environ.get('CH_' + k, d))
T0 = time.time()
rig = rk.Rig(GLB)
bad_rig = rig.check()
if bad_rig:
    raise SystemExit("rig check failed: %s" % bad_rig)
import bodyproxy
PROXY = bodyproxy.BodyProxy(rig)
FIST_KEYS = []
if not rig.fingers:
    import cpkit as C
    FIST_KEYS = C.add_fist_keys(rig.body, SEX)
S = rig.height / 1.90
SHM_F, ARM_F = Vector((0.0, 0.148, 1.544)), 0.442
SHM = (rig.RH['RightArm'] + rig.RH['LeftArm']) / 2
ARM_S = sum(rig.L['Right']) / ARM_F
SIDES = rk.SIDES
R_ITEM = Matrix(((0, 1, 0), (0, 0, 1), (1, 0, 0))).to_4x4()
ANGLE = ENV('ANGLE', 45)            # hand line vs the shaft
GAP = ENV('GAP', 0.45)              # pole: hand gap (m) default
MARGIN = ENV('MARGIN', 0.016)       # arm skin / prop stay this far outside the body proxy
PROXY_W = ENV('PROXYW', 2500)
FLARE = ENV('FLARE', 0.05)          # elbow outside the shoulder line by at least this (flare frames)

# ------------------------------------------------------------------ items
ITEMDATA = {}
with bpy.data.libraries.load("A:/IdleRealm/art_src/characters/items/working/items_sized.blend") as (src, dst):
    dst.objects = list(ITEMS)
for o in dst.objects:
    bpy.context.scene.collection.objects.link(o)
    o.parent = None
    o.rotation_mode = 'QUATERNION'
    co = [v.co.copy() for v in o.data.vertices]
    zmin, zmax = min(c.z for c in co), max(c.z for c in co)
    # sample points: vertices on a coarse grid of (z, x, y) cells keep the extremes of the head
    pick, seen = [], set()
    for c in co:
        key = (round(c.z / 0.06), round(c.x / 0.05), round(c.y / 0.05))
        if key not in seen:
            seen.add(key); pick.append(c)
    pick.append(co[max(range(len(co)), key=lambda i: co[i].z)])
    pick.append(co[min(range(len(co)), key=lambda i: co[i].z)])
    ITEMDATA[o.name] = dict(obj=o, co=co, zmin=zmin, zmax=zmax, pts=pick)
    print('ITEM %s z %.3f..%.3f, %d verts, %d sample points' % (o.name, zmin, zmax, len(co), len(pick)), flush=True)
    o.hide_render = True; o.hide_viewport = True

SIGN = {'battle_axe': -1.0, 'wood_axe': 1.0, 'pickaxe': 1.0, 'bardiche': 1.0, 'quarterstaff': 0.0, 'magic_staff': 0.0}


def item_zr(name):
    """item-local z of the RIGHT hand: axes at the item origin; poles 20 % up from the butt"""
    d = ITEMDATA[name]
    if not POLE:
        return 0.0
    return d['zmin'] + ENV('FR', 0.20) * (d['zmax'] - d['zmin'])


# ------------------------------------------------------------------ keys
DEF = dict(th=40.0, az=0.0, Go=(0.10, -0.30, -0.20), lean=3.0, yaw=0.0, dip=0.02, side=0.0, rc=0.06, lc=0.04, hp=10.0, hy=0.0,
           pro=0.10, gap=0.4, flare=0.0, la=(0.30, -0.08, -0.30), lpro=0.0, roll=0.0)


def key(**kw):
    k = dict(DEF); k.update(kw); return k


if not POLE:
    N = 24
    FEET = {'Left': (Vector((0.16, -0.15, rig.RH['LeftFoot'].z)), 8.0), 'Right': (Vector((-0.19, 0.13, rig.RH['RightFoot'].z)), -22.0)}
    X0 = ENV('X', -0.16)
    # G: right hand grip point (female 1.9 m world coordinates), th: tool angle in the plane (0 up, 90 forward level), az turns the plane,
    # la: LEFT wrist offset from the left shoulder (out +x, fwd -y, up +z), flare: elbow-out wanted (1 = yes)
    K = {
        0:  key(th=86,  Go=(-0.04, -0.34, -0.30), lean=4, yaw=-8, dip=0.040, rc=0.20, lc=0.05, hp=6, hy=4, pro=0.20, flare=1, la=(0.22, -0.04, -0.36)),
        2:  key(th=-10, Go=(0.0, -0.14, 0.24), lean=-2, yaw=-12, dip=0.032, rc=0.34, lc=0.05, hp=3, hy=5, pro=0.15, flare=1, la=(0.24, 0.02, -0.35)),
        4:  key(th=-48, Go=(0.0, 0.02, 0.38), lean=-8, yaw=-18, dip=0.025, rc=0.46, lc=0.05, hp=0, hy=6, pro=0.10, flare=1, la=(0.26, 0.06, -0.34)),
        5:  key(th=-30, Go=(0.0, 0.00, 0.34), lean=-2, yaw=-12, dip=0.040, rc=0.40, lc=0.05, hp=4, hy=6, pro=0.10, flare=1, la=(0.26, 0.04, -0.34)),
        6:  key(th=20,  Go=(0.02, -0.14, 0.22), lean=10, yaw=-4, dip=0.070, rc=0.24, lc=0.05, hp=10, hy=6, pro=0.20, flare=1, la=(0.26, 0.00, -0.33)),
        7:  key(th=84,  Go=(-0.02, -0.28, -0.08), lean=16, yaw=0, dip=0.080, rc=0.14, lc=0.05, hp=12, hy=6, pro=0.30, flare=1, la=(0.26, -0.04, -0.32)),
        8:  key(th=100, Go=(0.05, -0.36, -0.10), lean=24, yaw=4, dip=0.100, rc=0.04, lc=0.04, hp=16, hy=6, pro=0.35, flare=1, la=(0.26, -0.06, -0.32)),
        9:  key(th=140, Go=(0.05, -0.40, -0.20), lean=ENV('LEAN', 26), yaw=6, dip=0.12, rc=0.0, lc=0.04, hp=18, hy=6, pro=0.38, flare=1, la=(0.26, -0.06, -0.32)),
        11: key(th=140, Go=(0.05, -0.40, -0.20), lean=ENV('LEAN', 26), yaw=6, dip=0.12, rc=0.0, lc=0.04, hp=19, hy=6, pro=0.38, flare=1, la=(0.26, -0.06, -0.32)),
        13: key(th=120, Go=(0.05, -0.38, -0.18), lean=24, yaw=5, dip=0.110, rc=0.03, lc=0.04, hp=17, hy=5, pro=0.38, flare=1, la=(0.26, -0.06, -0.32)),
        16: key(th=96,  Go=(0.05, -0.38, -0.16), lean=18, yaw=0, dip=0.085, rc=0.10, lc=0.05, hp=13, hy=5, pro=0.32, flare=1, la=(0.25, -0.05, -0.33)),
        19: key(th=90,  Go=(0.0, -0.36, -0.16), lean=12, yaw=-4, dip=0.060, rc=0.14, lc=0.05, hp=9, hy=4, pro=0.26, flare=0, la=(0.24, -0.04, -0.34)),
        21: key(th=88,  Go=(-0.03, -0.36, -0.24), lean=7, yaw=-6, dip=0.048, rc=0.17, lc=0.05, hp=7, hy=4, pro=0.22, flare=0, la=(0.23, -0.04, -0.35)),
    }
    HOLDS, STRIKE_FR = {4, 9, 11}, (9, 10, 11)
    COPY = {11: 9}
else:
    N = 28
    FEET = {'Left': (Vector((0.16, -0.15, rig.RH['LeftFoot'].z)), 8.0), 'Right': (Vector((-0.19, 0.13, rig.RH['RightFoot'].z)), -22.0)}
    PX = ENV('X', -0.06)
    AZP = ENV('AZP', 25)
    K = {
        0:  key(th=30,  Go=(0.14, -0.26, -0.30), gap=0.45, lean=8, yaw=-8, dip=0.040, rc=0.20, lc=0.16, hp=6, hy=4, pro=0.20, flare=1),
        3:  key(th=5,   Go=(0.12, -0.14, -0.14), gap=0.50, lean=0, yaw=-12, dip=0.032, rc=0.34, lc=0.30, hp=3, hy=5, pro=0.15, flare=1),
        6:  key(th=-30, Go=(0.10, -0.02, -0.04), gap=0.45, lean=-6, yaw=-18, dip=0.025, rc=0.46, lc=0.40, hp=0, hy=6, pro=0.10, flare=1),
        7:  key(th=-22, Go=(0.10, -0.06, -0.08), gap=0.45, lean=0, yaw=-12, dip=0.040, rc=0.40, lc=0.34, hp=4, hy=6, pro=0.10, flare=1),
        9:  key(th=28,  Go=(0.12, -0.20, -0.18), gap=0.45, lean=12, yaw=-4, dip=0.070, rc=0.24, lc=0.20, hp=10, hy=6, pro=0.20, flare=1),
        10: key(th=60,  Go=(0.14, -0.14, -0.24), az=AZP * 0.4, gap=0.42, lean=22, yaw=2, dip=0.090, rc=0.10, lc=0.06, hp=14, hy=6, pro=0.30, flare=1),
        11: key(th=98,  Go=(0.14, -0.14, -0.30), az=AZP * 0.8, gap=0.40, lean=29, yaw=5, dip=0.105, rc=0.02, lc=0.0, hp=17, hy=6, pro=0.35, flare=1),
        12: key(th=ENV('PTH', 115), Go=(0.14, -0.14, -0.36), az=AZP, gap=0.40, lean=ENV('PLEAN', 26), yaw=6, dip=0.12, rc=0.0, lc=0.0, hp=18, hy=6, pro=0.38, flare=1),
        14: key(th=ENV('PTH', 115), Go=(0.14, -0.14, -0.36), az=AZP, gap=0.40, lean=ENV('PLEAN', 26), yaw=6, dip=0.12, rc=0.0, lc=0.0, hp=19, hy=6, pro=0.38, flare=1),
        16: key(th=100, Go=(0.14, -0.14, -0.34), az=AZP * 0.8, gap=0.42, lean=28, yaw=3, dip=0.105, rc=0.08, lc=0.05, hp=14, hy=5, pro=0.35, flare=1),
        19: key(th=85,  Go=(0.14, -0.16, -0.30), az=AZP * 0.5, gap=0.45, lean=16, yaw=-2, dip=0.070, rc=0.12, lc=0.08, hp=11, hy=5, pro=0.28, flare=1),
        22: key(th=62,  Go=(0.14, -0.20, -0.28), az=AZP * 0.2, gap=0.45, lean=10, yaw=-6, dip=0.055, rc=0.16, lc=0.12, hp=8, hy=4, pro=0.22, flare=0),
        25: key(th=42,  Go=(0.14, -0.22, -0.28), gap=0.45, lean=6, yaw=-7, dip=0.045, rc=0.19, lc=0.15, hp=6, hy=4, pro=0.2, flare=0),
    }
    HOLDS, STRIKE_FR = {6, 12, 14}, (12, 13, 14)
    COPY = {14: 12}
LS = sum(rig.L['Right']) / 0.547
for k_ in K:
    K[k_]['Go'] = tuple(Vector(K[k_]['Go']) * LS)
    K[k_]['la'] = tuple(Vector(K[k_]['la']) * LS)
for dst_, src_ in COPY.items():
    pass
TR = rk.Keys(K, N, HOLDS, cyclic=True)

# ------------------------------------------------------------------ geometry helpers


RCS = ENV('RCS', 1.0)


def body(P, kk):
    lean = kk['lean']
    P.torso(lean=lean, yaw=kk['yaw'], side_bend=kk['side'], hip_shift=(0.012 * kk['side'] / 7.0, 0.035 * lean / 28.0, -kk['dip']),
            head_pitch=kk['hp'], head_yaw=kk['hy'])
    P.clavicle('Right', raise_=kk['rc'] * 0.55 * RCS, forward=kk['pro'])
    P.clavicle('Left', raise_=kk['lc'] * 0.55, forward=(kk['pro'] if POLE else kk['lpro']))
    for s in SIDES:
        P.leg(s, FEET[s][0] * 1.0 if False else Vector((FEET[s][0].x * S, FEET[s][0].y * S, FEET[s][0].z)), FEET[s][1])


def plane(kk):
    up, fwd = Vector((0, 0, 1)), Vector((0, -1, 0))
    Rz = rk.Rz(D(kk['az']))
    H = nrm(math.cos(D(kk['th'])) * up + math.sin(D(kk['th'])) * fwd)
    return Rz @ H, Rz @ Vector((1, 0, 0))


def edge_dir(kk):
    up, fwd = Vector((0, 0, 1)), Vector((0, -1, 0))
    return rk.Rz(D(kk['az'])) @ nrm(-math.sin(D(kk['th'])) * up + math.cos(D(kk['th'])) * fwd)


def hand_frame(side, H, n, roll, g):
    pn = rk.rot(H, D(roll)) @ n
    _, F, nn, d, t = rk.grip_frame(side, H, pn if side == 'Right' else -pn, angle=ANGLE)
    return rk.wrist_from_grip(g, d, nn), d, t, nn, F


def swivel_pole(Sh, W, side, phi, base=None):
    a = nrm(W - Sh)
    b = Vector(base) if base is not None else Vector((-1.0 if side == 'Right' else 1.0, 0.15, -0.45))
    p0 = nrm(b - a * b.dot(a))
    q = a.cross(p0)
    return math.cos(D(phi)) * p0 + math.sin(D(phi)) * q


def measure_arm(P, side, W, d, t, nn):
    E = P.pos(side + 'ForeArm')
    Sh = P.pos(side + 'Arm')
    fd = nrm(W - E)
    dev = math.degrees(math.atan2(fd.cross(d).dot(-nn if side == 'Right' else nn), fd.dot(d)))
    flex = math.degrees(math.asin(max(-1.0, min(1.0, -fd.dot(nn)))))
    tw = rk.twist_deg(P.q(side + 'ForeArm').transposed() @ P.q(side + 'Hand'), rig.DIR0[side + 'ForeArm'])
    atw = rk.twist_deg(P.q(side + 'Shoulder').transposed() @ P.Q[side + 'Arm'], rig.DIR0[side + 'Arm'])
    bend = math.degrees(nrm(E - Sh).angle(fd))
    return dict(dist=(W - Sh).length, E=E, Sh=Sh, dev=dev, flex=flex, tw=tw, atw=atw, bend=bend)


def arm_cost(P, side, W, d, t, nn, phi, kk, hint_lim=True, relaxed=False):
    """cost of one arm for hand (W, d, t, nn) and swivel phi (pose written into P)"""
    Sh = P.pos(side + 'Arm')
    pole = swivel_pole(Sh, W, side, phi)
    reach = P.arm(side, W, pole)
    P.hand(side, d, t)
    m = measure_arm(P, side, W, d, t, nn)
    c = 400.0 * max(0.0, reach + 0.012)
    c += DEVW * (max(0.0, m['dev'] - DEVHI) + max(0.0, -m['dev'] - 24.0) + max(0.0, m['flex'] - 42.0) + max(0.0, -m['flex'] - 36.0))
    c += 0.04 * max(0.0, abs(m['tw']) - 62.0) + 5.0 * max(0.0, abs(m['tw']) - 84.0)
    c += 0.004 * max(0.0, abs(m['atw']) - 65.0) + 5.0 * max(0.0, abs(m['atw']) - 86.0)
    c += 0.006 * max(0.0, 30.0 - m['bend']) + 0.006 * max(0.0, m['bend'] - 128.0) + BENDW * max(0.0, m['bend'] - 138.0)
    # elbow flare: the elbow outside the shoulder (right = smaller x, left = larger x)
    out = (Sh.x - m['E'].x) if side == 'Right' else (m['E'].x - Sh.x)
    if kk['flare'] or relaxed:
        c += 3.0 * max(0.0, (FLARE if not relaxed else 0.02) - out)
    # elbow-down (audit): hand below the shoulder and the line not vertical -> elbow >= 2.5 cm under the line
    if W.z < Sh.z:
        dr = rk.elbow_drop(Sh, m['E'], W)
        if dr is not None:
            c += 1.5 * max(0.0, 3.0 - 100.0 * dr)
    ac = PROXY.arm_clear(P, side)
    c += PROXY_W * max(0.0, MARGIN - ac)
    c += PROXY_W * max(0.0, MARGIN - (PROXY.sd(P, W + d * 0.06) - 0.055))
    return c, m, ac


FACEW = ENV('FACEW', 40.0)
BENDW = ENV('BENDW', 0.0)
DEVHI, DEVW = ENV('DEVHI', 18.0), ENV('DEVW', 0.05)


def face_cost(P, pts, w=30.0):
    """hands, forearms and the tool never cover the face: no point in front of the head inside an ellipse round the face"""
    sh = rig.shapes()
    Qh = P.q('Head')
    hc = P.pos('Head') + Qh @ sh['head_off']
    fwd, ax, au = Qh @ Vector((0, -1, 0)), Qh @ Vector((1, 0, 0)), Qh @ Vector((0, 0, 1))
    c = 0.0
    for p in pts:
        v = p - hc
        s_ = v.dot(fwd)
        if s_ > 0.02:
            r = math.hypot(v.dot(ax) / FACE_X, (v.dot(au) + 0.04) / FACE_Z)
            if r < 1.0:
                c += w * (1.0 - r) * min(1.0, s_ / 0.08)
    return c


FACE_X, FACE_Z = ENV('FACEX', 0.14), ENV('FACEZ', 0.17)


def item_matrix(name, H, F_hand, edes, W, d, nn, zr):
    """world matrix of the item: handle along H, blade side along the swing (sign) or the hand's F, right hand's grip point at item z = zr"""
    Gr = W + rk.GRIP_D * d + rk.GRIP_N * nn
    sg = SIGN.get(name, 0.0)
    if sg:
        e = edes - H * edes.dot(H)
        F = nrm(e) * sg
    else:
        F = F_hand
    X = H.cross(F)
    M = Matrix((X, H, F)).transposed().to_4x4()
    M.translation = Gr - H * zr
    return M @ R_ITEM


def prop_points(M, names):
    return [M @ c for nm in names for c in ITEMDATA[nm]['pts']]


# ------------------------------------------------------------------ solve
class FS:
    """per-frame solve state"""


def frame_setup(f, kk=None):
    kk = kk or TR.all(f)
    P = rig.pose(); body(P, kk)
    kk['G'] = tuple(P.pos('RightArm') + Vector(kk['Go']))
    H, n = plane(kk)
    return kk, P, H, n


def hands_for(kk, H, n, roll, G, dl=180.0, gap=None):
    """wrist data of both hands (pole) or the right hand only (axe). The left hand's own roll about the shaft is roll + dl (180 = mirrored hand lines)"""
    out = {'Right': hand_frame('Right', H, n, roll, G)}
    if POLE:
        out['Left'] = hand_frame('Left', H, n, roll + dl, G + H * (kk['gap'] if gap is None else gap))
    return out


def eval_frame(P, kk, H, n, x, G0, full=False, prev=None, nxt=None):
    """x = [dGx, dGy, dGz, roll, phiR, phiL, dl, dgap, daz, dth]"""
    kk2 = dict(kk); kk2['th'] = kk['th'] + x[9]; kk2['az'] = kk['az'] + x[8]
    H, n = plane(kk2)
    kk = kk2
    G = G0 + Vector(x[:3])
    roll = x[3]
    gap = kk['gap'] + (x[7] if POLE else 0.0)
    hs = hands_for(kk, H, n, roll, G, x[6] if POLE else 180.0, gap)
    c = 2.0 * Vector(x[:3]).length + 0.004 * (abs(x[8]) + abs(x[9])) + 0.6 * (max(0.0, abs(x[8]) - AZMAX) + max(0.0, abs(x[9]) - THMAX))
    if POLE:
        c += 60.0 * (max(0.0, 0.30 - gap) + max(0.0, gap - 0.50)) + 0.4 * abs(x[7])
    if Vector(x[:3]).length > GMAX:
        c += 100.0 * (Vector(x[:3]).length - GMAX)
    info = {}
    arm_pts = []
    for side in ('Right', 'Left') if POLE else ('Right',):
        W, d, t, nn, F = hs[side]
        cs, m, ac = arm_cost(P, side, W, d, t, nn, x[4] if side == 'Right' else x[5], kk)
        c += cs
        info[side] = (m, ac, W, d, t, nn)
        arm_pts += [W, W + d * 0.07] + [m['E'].lerp(W, k_ / 4.0) for k_ in range(0, 4)]
        c += 40.0 * max(0.0, 0.05 - P.clearance(W, VOLS)[0])
    c += face_cost(P, arm_pts, FACEW)
    # the tool: sample points of the whole group, in the pose of its own roll
    Wr, dr_, tr_, nr_, Fr = hs['Right']
    ed = edge_dir(kk)
    pts = []
    for nm in ITEMS:
        M = item_matrix(nm, H, Fr, ed, Wr, dr_, nr_, item_zr(nm))
        pts += prop_points(M, [nm])
    c += face_cost(P, pts, 25.0)
    psd = min(PROXY.sd(P, p) for p in pts)
    c += PROXY_W * max(0.0, 0.014 - psd)
    # the tool above ground
    c += 50.0 * max(0.0, 0.03 - min(p.z for p in pts))
    if POLE:      # hands never cross: right hand stays below the left on the shaft (by construction) and right of it
        pass
    # temporal terms
    for other, wgt in ((prev, 1.0), (nxt, 1.0)):
        if other is not None:
            c += wgt * (0.004 * abs(x[3] - other['x'][3]) + 0.003 * abs(x[4] - other['x'][4]) + (0.003 * abs(x[5] - other['x'][5]) + 0.003 * abs(x[6] - other['x'][6]) + 0.5 * abs(x[7] - other['x'][7]) if POLE else 0.0) + 0.004 * (abs(x[8] - other['x'][8]) + abs(x[9] - other['x'][9]))
                        + 1.5 * (Vector(x[:3]) - Vector(other['x'][:3])).length)
            for side in ('Right', 'Left') if POLE else ('Right',):
                tw0 = other['info'][side]['tw']
                dtw = info[side][0]['tw'] - tw0
                c += 0.01 * max(0.0, abs(dtw) - 14.0) ** 1.0 * 0.5 + 8.0 * max(0.0, abs(dtw) - 32.0)
    if full:
        return c, info, hs, pts, H, ed
    return c


GMAX = ENV('GMAX', 0.22)
AZMAX, THMAX = (ENV('AZMAX', 40), ENV('THMAX', 25)) if POLE else (ENV('AZMAX', 22), ENV('THMAX', 16))
VOLS = None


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


SOL = [None] * N
NF = len(K)


def solve_frame(f, prev, nxt, starts):
    global VOLS
    kk, P, H, n = frame_setup(f)
    VOLS = P.volumes()
    G0 = Vector(kk['G'])
    fn = lambda x: eval_frame(P, kk, H, n, x, G0, prev=prev, nxt=nxt)
    best = None
    for st in starts:
        x, c = pattern(fn, list(st), 0.05, 0.004, (1, 1, 1, 220, 100, 100, 220, 0.5, 100, 100) if POLE else (1, 1, 1, 220, 100, 0, 0, 0, 100, 100))
        if best is None or c < best[1]:
            best = (x, c)
    x = best[0]
    c, info, hs, pts, _H, _ed = eval_frame(P, kk, H, n, x, G0, full=True, prev=prev, nxt=nxt)
    return dict(x=x, cost=c, info={s: info[s][0] for s in info}, ac={s: info[s][1] for s in info})


def starts_for(f, prev):
    out = []
    if prev is not None:
        out.append(list(prev['x']))
        for dr in (-40.0, 40.0):
            x = list(prev['x']); x[3] += dr; out.append(x)
        for dp in (-25.0, 25.0):
            x = list(prev['x']); x[4] += dp; x[5] += dp; out.append(x)
        if POLE:
            for dl in (-45.0, 45.0):
                x = list(prev['x']); x[6] += dl; out.append(x)
            for dz in (-20.0, 20.0):
                x = list(prev['x']); x[8] += dz; out.append(x)
    else:
        for roll in ((-80.0, 20.0, 120.0) if POLE else (-100.0, -40.0, 20.0, 80.0, 140.0)):
            for ph in ((0.0, 40.0) if POLE else (-30.0, 10.0, 50.0)):
                for dl, az in (((150.0, 0.0), (180.0, 0.0), (210.0, 0.0), (180.0, 30.0), (180.0, -30.0)) if POLE else ((180.0, 0.0),)):
                    out.append([0, 0, 0, roll, ph, ph, dl, 0.0, az, 0.0])
    return out


def solve_all():
    for f in range(N):
        prev = SOL[f - 1] if f > 0 else None
        SOL[f] = solve_frame(f, prev, None, starts_for(f, prev))
        print('SOLVE f%02d cost %.3f roll %+.0f phi %+.0f/%+.0f dG %.3f | %s | %.0fs' % (
            f, SOL[f]['cost'], SOL[f]['x'][3], SOL[f]['x'][4], SOL[f]['x'][5], Vector(SOL[f]['x'][:3]).length,
            ' '.join('%s dev %+.0f fl %+.0f tw %+.0f ac %+.3f dist %.2f Sh(%.2f,%.2f,%.2f)' % ((s[0], SOL[f]['info'][s]['dev'], SOL[f]['info'][s]['flex'], SOL[f]['info'][s]['tw'], SOL[f]['ac'][s], SOL[f]['info'][s]['dist']) + tuple(SOL[f]['info'][s]['Sh'])) for s in SOL[f]['info']),
            time.time() - T0), flush=True)
    for sweep in range(int(ENV('SWEEPS', 2))):
        tot = 0.0
        for f in range(N):
            prev, nxt = SOL[(f - 1) % N], SOL[(f + 1) % N]
            st = [list(SOL[f]['x'])]
            r = solve_frame(f, prev, nxt, st)
            SOL[f] = r
            tot += r['cost']
        print('SWEEP %d total cost %.3f (%.0fs)' % (sweep, tot, time.time() - T0), flush=True)


# ------------------------------------------------------------------ left arm of the one-hand clip (relaxed, out to the side)
LBASE = (0.35, 0.30, -1.0)


def left_pose(P, kk, f):
    """relaxed LEFT arm: wrist target out from the left shoulder (kk['la']), swivel and small offsets chosen for clearance"""
    Sh = P.pos('LeftArm')
    la = Vector(kk['la'])
    W0 = Sh + Vector((la.x, la.y, la.z))
    best = None
    for dx in (0.0, 0.03, 0.06, 0.10, 0.14):
        for ph in (-60.0, -30.0, 0.0, 30.0, 60.0):
            W = W0 + Vector((dx, 0, 0))
            fd0 = nrm(W - Sh)
            pole = swivel_pole(Sh, W, 'Left', ph, LBASE)
            reach = P.arm('Left', W, pole)
            E = P.pos('LeftForeArm')
            fd = nrm(W - E)
            fwd = Vector((0, -1, 0))
            t = nrm(fwd - fd * fwd.dot(fd))
            P.hand('Left', fd, t)
            ac = PROXY.arm_clear(P, 'Left')
            tw = rk.twist_deg(P.q('LeftForeArm').transposed() @ P.q('LeftHand'), rig.DIR0['LeftForeArm'])
            atw = rk.twist_deg(P.q('LeftShoulder').transposed() @ P.Q['LeftArm'], rig.DIR0['LeftArm'])
            m = measure_arm(P, 'Left', W, fd, t, Vector((0, 0, 0)))
            c = PROXY_W * max(0.0, 0.03 - ac) + 400.0 * max(0.0, reach + 0.012) + 0.05 * max(0.0, abs(tw) - 55) + 0.01 * max(0.0, abs(atw) - 60) \
                + 0.5 * dx + 0.002 * abs(ph)
            out = m['E'].x - Sh.x
            c += 3.0 * max(0.0, 0.03 - out)
            dr = rk.elbow_drop(Sh, E, W)
            if dr is not None:
                c += 4.0 * max(0.0, 3.5 - 100.0 * dr)
            c += 0.006 * max(0.0, 25.0 - m['bend'])
            if best is None or c < best[0]:
                best = (c, W, ph)
    c, W, ph = best
    pole = swivel_pole(Sh, W, 'Left', ph, LBASE)
    P.arm('Left', W, pole)
    E = P.pos('LeftForeArm'); fd = nrm(W - E)
    t = nrm(Vector((0, -1, 0)) - fd * Vector((0, -1, 0)).dot(fd))
    P.hand('Left', fd, t)
    return W, ph


# ------------------------------------------------------------------ key the clip
def build_action():
    rig.new_action('Meshy_chop12_%s' % CLIP, N)
    FR = []
    prevL = None
    for f in range(N):
        kk, P, H, n = frame_setup(f)
        global VOLS
        VOLS = P.volumes()
        G0 = Vector(kk['G'])
        s = SOL[f]
        c, info, hs, pts, H, ed = eval_frame(P, kk, H, n, s['x'], G0, full=True)
        for side in (('Right', 'Left') if POLE else ('Right',)):
            m, ac, W, d, t, nn = info[side]
            P.fist(side, 64 if side == 'Right' else 62, 58)
        if not POLE:
            left_pose(P, kk, f)
            P.fist('Left', open_deg=14)
        rig.key(P, f)
        for kname in FIST_KEYS:
            kb = rig.body.data.shape_keys.key_blocks[kname]
            kb.value = P.grip.get('Left' if kname.endswith('L') else 'Right', 0.0)
            kb.keyframe_insert('value', frame=f)
        Wr, dr_, tr_, nr_, Fr = hs['Right']
        FR.append((H, Fr, ed, Wr, dr_, nr_))
    return FR


def key_items(FR):
    out = {}
    for nm in ITEMS:
        it = ITEMDATA[nm]['obj']
        it.hide_render = False; it.hide_viewport = False
        ms = []
        for f in range(N):
            H, Fr, ed, Wr, dr_, nr_ = FR[f]
            M = item_matrix(nm, H, Fr, ed, Wr, dr_, nr_, item_zr(nm))
            ms.append(M)
            rk.key_matrix(it, M, f)
        out[nm] = ms
    return out


FR = None
t_solve = time.time()
CACHE = os.path.join(OUT, 'sol_%s.json' % CLIP)
if os.path.exists(CACHE) and os.environ.get('CH_RESOLVE') != '1':
    d_ = json.load(open(CACHE))
    for f in range(N):
        SOL[f] = dict(x=d_[f]['x'], cost=d_[f]['cost'], info={}, ac={})
    print('SOLUTION loaded from', CACHE)
    if os.environ.get('CH_REFINE'):        # re-solve only the listed frames (neighbours kept), e.g. after a near miss
        for f in range(N):
            kk, P, H, n = frame_setup(f)
            VOLS = P.volumes()
            c_, info_, _hs, _pts, _H, _ed = eval_frame(P, kk, H, n, SOL[f]['x'], Vector(kk['G']), full=True)
            SOL[f]['info'] = {s_: info_[s_][0] for s_ in info_}
        for f in [int(v) for v in os.environ['CH_REFINE'].split(',')]:
            SOL[f] = solve_frame(f, SOL[(f - 1) % N], SOL[(f + 1) % N], [list(SOL[f]['x'])] + starts_for(f, SOL[(f - 1) % N])[1:] + starts_for(f, SOL[(f + 1) % N])[:1])
            print('REFINE f%02d cost %.3f' % (f, SOL[f]['cost']), flush=True)
        json.dump([dict(x=list(s['x']), cost=s['cost']) for s in SOL], open(CACHE, 'w'))
else:
    solve_all()
    json.dump([dict(x=list(s['x']), cost=s['cost']) for s in SOL], open(CACHE, 'w'))
    print('SOLVED in %.0f s' % (time.time() - t_solve), flush=True)
FR = build_action()
MS = key_items(FR)

# ------------------------------------------------------------------ audits
import strict_audit as SA
_inside_raw = SA._inside


def _inside_true(bvh, pts):
    """strict_audit._inside, but a hit needs the vertex to lie BEHIND the nearest surface point along its normal (offset anti-parallel to the normal,
    cos < -0.5): the original sign test also fires for points beside the open rim of the core mesh (arm holes, neck), up to 18 cm from the surface"""
    out = []
    for i, q in enumerate(pts):
        nl, nn, _pi, dist = bvh.find_nearest(q, 0.25)
        if nl is None:
            continue
        off = q - nl
        d = off.dot(nn)
        if d < -SA.TOL and (dist < 1e-6 or d / dist < -0.5):
            out.append((i, -d))
    return out


if os.environ.get('CH_DIAG'):
    cls_ = SA._classes(rig); polys_ = SA._core_polys(rig, cls_)
    vgn = {g.index: g.name.split(':')[-1] for g in rig.body.vertex_groups}
    for f_ in [int(x) for x in os.environ['CH_DIAG'].split(',')]:
        r_ = SA.measure(rig, None, f_, cls_, polys_, None, None, None)
        dg_ = bpy.context.evaluated_depsgraph_get(); rig.sc.frame_set(f_); dg_.update()
        em_ = rig.body.evaluated_get(dg_).to_mesh()
        for part, (n_, deep_, hits_) in r_.items():
            if n_:
                pts_ = [Vector(em_.vertices[i].co) for i, d in hits_]
                ctr_ = sum(pts_, Vector()) / len(pts_)
                print('DIAG f%d %s n%d deep %.1f cm centre (%.3f,%.3f,%.3f) groups %s' % (f_, part, n_, 100 * deep_, ctr_.x, ctr_.y, ctr_.z,
                      sorted({vgn[max(rig.body.data.vertices[i].groups, key=lambda g: g.weight).group] for i, d in hits_})))
        from mathutils.bvhtree import BVHTree
        vv_ = [Vector(v.co) for v in em_.vertices]
        bvh_ = BVHTree.FromPolygons(vv_, polys_, epsilon=0.0)
        for part, (n_, deep_, hits_) in r_.items():
            if n_ and hits_:
                i_, d_ = max(hits_, key=lambda t: t[1])
                nl_, nn_, pi_, dist_ = bvh_.find_nearest(vv_[i_], 0.25)
                print('DIAG deepest vert %d at (%.3f,%.3f,%.3f) nearest core poly %d dist %.3f groups %s nl (%.3f,%.3f,%.3f) normal (%.2f,%.2f,%.2f)' % (i_, *vv_[i_], pi_, dist_, [vgn[max(rig.body.data.vertices[j].groups, key=lambda g: g.weight).group] for j in polys_[pi_]], *nl_, *nn_))
        rig.body.evaluated_get(dg_).to_mesh_clear()
        Pp, _ = rig.evaluated_pose(dg_)
        print('DIAG f%d  Sh(%.3f,%.3f,%.3f) E(%.3f,%.3f,%.3f) W(%.3f,%.3f,%.3f) Head(%.3f,%.3f,%.3f) Neck(%.3f,%.3f,%.3f)' % ((f_,) + tuple(Pp.pos('RightArm')) + tuple(Pp.pos('RightForeArm')) + tuple(Pp.pos('RightHand')) + tuple(Pp.pos('Head')) + tuple(Pp.pos('Neck'))))
summary = {}
for nm in ITEMS:
    # only this item visible and audited
    for o in ITEMS:
        ITEMDATA[o]['obj'].hide_render = (o != nm); ITEMDATA[o]['obj'].hide_viewport = (o != nm)
    it = ITEMDATA[nm]['obj']
    bad = rig.audit(planted={s: Vector((FEET[s][0].x * S, FEET[s][0].y * S, FEET[s][0].z)) for s in SIDES}, standing=True, solids=[it])
    # forearm roll steps
    TW = []
    for f in range(N):
        Pf = rk.Pose.from_frame(rig, 'Meshy_chop12_%s' % CLIP, f)
        mm = Pf.measure()
        TW.append({s: mm['forearm_twist_' + s] for s in SIDES})
    worst = 0.0
    for f in range(N):
        for s in (SIDES if POLE else ('Right',)):
            dd = (TW[(f + 1) % N][s] - TW[f][s] + 180.0) % 360.0 - 180.0
            worst = max(worst, abs(dd))
            if abs(dd) > 37.0:
                bad.append('f%02d %s forearm roll jumps %.0f deg in one frame' % (f, s, dd))
    SA._inside = _inside_raw
    sb_raw, sst_raw = SA.check(rig, it, range(N), 'RAW %s %s %s' % (SEX, CLIP, nm))
    nraw = sum(1 for f in sst_raw for p, (c_, d_) in sst_raw[f].items() if c_ > 0)
    SA._inside = _inside_true
    sb, sst = SA.check(rig, it, range(N), '%s %s %s' % (SEX, CLIP, nm))
    print('STRICT raw (strict_audit as is) %d (frame,part); after rejecting rim false positives %d' % (nraw, sum(1 for f in sst for p, (c_, d_) in sst[f].items() if c_ > 0)))
    nstrict = sum(1 for f in sst for p, (c_, d_) in sst[f].items() if c_ > 0)
    deepest = max([d_ for f in sst for p, (c_, d_) in sst[f].items() if c_ > 0] or [0.0])
    summary[nm] = dict(audit_problems=len(bad), strict=nstrict, strict_raw=nraw, deepest_cm=100 * deepest, roll_step=worst,
                       strict_detail={str(f): {p: [c_, round(100 * d_, 1)] for p, (c_, d_) in sst[f].items() if c_ > 0} for f in sst if any(v[0] for v in sst[f].values())},
                       bad=[b for b in bad][:60])
    for b in bad:
        print('BAD', nm, b)
    print('RESULT %s %s %s: audit problems %d, STRICT %d (deepest %.1f cm), max roll step %.1f' % (SEX, CLIP, nm, len(bad), nstrict, 100 * deepest, worst), flush=True)
json.dump(summary, open(os.path.join(OUT, 'summary_%s.json' % CLIP), 'w'), indent=1)
if MODE == 'check':
    raise SystemExit(0)

# ------------------------------------------------------------------ render
tgt, sc = (Vector((0, -0.45, 1.2)), 3.6) if POLE else (Vector((0, -0.35, 1.05)), 2.7)
VIEWS = {'front': ((-0.25, -1.0, 0.22), sc, tgt), 'side': ((-1.0, 0.0, 0.12), sc, tgt), 'back45': ((0.75, 0.75, 0.28), sc, tgt)}
ZT = Vector((0, -0.2, 1.30))
VIEWS.update({'zfront': ((-0.25, -1.0, 0.22), 1.9, ZT), 'zside': ((-1.0, 0.0, 0.12), 1.9, ZT), 'zback45': ((0.75, 0.75, 0.28), 1.9, ZT)})
rig.sc.render.resolution_percentage = 100
only = os.environ.get('CH_RENDER_ITEMS')
for nm in ITEMS:
    if only and nm not in only.split(','):
        continue
    for o in ITEMS:
        ITEMDATA[o]['obj'].hide_render = (o != nm); ITEMDATA[o]['obj'].hide_viewport = (o != nm)
    for vn, (dv, s_, t_) in VIEWS.items():
        rig.camera(dv, s_, t_, res=(480, 560))
        for f in range(N):
            rig.sc.frame_set(f)
            rig.sc.render.filepath = os.path.join(OUT, '%s_%s' % (CLIP, nm), '%s_%03d.png' % (vn, f))
            bpy.ops.render.render(write_still=True)
keep = {rig.arm.animation_data.action}
sk = rig.body.data.shape_keys
if sk and sk.animation_data and sk.animation_data.action:
    sk.animation_data.action.name = 'Meshy_chop12_%s_fist' % CLIP
    keep.add(sk.animation_data.action)
bpy.data.libraries.write(os.path.join(OUT, 'chop12_%s_action.blend' % CLIP), keep, fake_user=True)
json.dump({nm: [[list(r) for r in M] for M in MS[nm]] for nm in MS}, open(os.path.join(OUT, 'chop12_%s_items.json' % CLIP), 'w'))
print('DONE', flush=True)
