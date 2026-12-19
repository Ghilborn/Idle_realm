"""Grip poses per weapon class on the Meshy bodies' own clips (owner 2026-12-12: "Grip poses per class, fist
shape for the male"). Only the arms and hands are re-posed; the legs, trunk and head stay the clip's own
(Pose.from_frame). Items come from the sized item file and are keyed from the hand every frame (Pose.held), so they
show exactly where the pose puts them; the audit treats them as solids (the body may not pass through them).

blender -b --python tools/blender/meshy_anim/grip_poses.py -- <glb> <out dir> check|stills [--classes=1h,pole,bow,shield]
    [--clips=Walking,Run_03,Combat_Stance] [--items=1h:sword,pole:bardiche,bow:bow,shield:wooden_shield]

Classes (owner answers 2026-12-12; spear, magic staff and tools are one-handed like a sword):
  1h     right hand. Carry (walk/run): the clip's own arm swing, the arm a little out from the body and the elbow
         a little more bent, the item pointing forward. Guard (Combat_Stance): forearm forward and slightly down
         at the waist, the blade raised forward; the empty left hand forward for balance.
  pole   two hands (bardiche, quarterstaff): carry across the front of the body, tip up to the left; guard with the
         rear (right) hand at the hip and the front (left) hand along the pole, tip forward and up. Solved once
         per clip (grip points, palm turns, wrist angles) in the chest's own frame, then followed every frame.
  bow    left hand on the riser: carry with the forearm forward and the bow upright; guard with the arm forward
         and low, the bow upright, the right (string) hand in front of the belly.
  shield left forearm (with a one-hander in the right): carry at the side, face outward; guard across the front
         of the chest, face forward.
The male has no finger bones: his fist is the shape key fist_L / fist_R (char_pipeline/fist_shape.py), keyed
from Pose.grip.
"""
import bpy, sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "char_pipeline"))
import rigkit as rk
from rigkit import nrm, D
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
GLB, OUT, MODE = argv[0], os.path.abspath(argv[1]), argv[2] if len(argv) > 2 else 'check'
opt = {k: v for k, v in (a[2:].split('=', 1) for a in argv[3:] if a.startswith('--') and '=' in a)}
CLASSES = opt.get('classes', '1h,pole,bow,shield').split(',')
CLIPS = opt.get('clips', 'Walking,Run_03,Combat_Stance').split(',')
ITEMS = {'unarmed': [], 'book': ['spellbook'], '1h': ['sword'], 'pole': ['bardiche'], 'bow': ['bow'], 'shield': ['wooden_shield', 'sword']}
for kv in opt.get('items', '').split(','):
    if ':' in kv:
        c, i = kv.split(':'); ITEMS[c] = i.split('+')
import bodies
SEX = 'male' if 'Male' in os.path.basename(GLB) else 'female'
GLB = bodies.resolve(GLB, opt.get('body'))      # --body=longarm (or CP_BODY): the long-arm base glb; default unchanged
# handle vs the hand line per item (rigkit.GRIP_ANGLE = 65 otherwise); the bow's riser crosses the fist
ANGLE = {'bow': 85.0}
for kv in opt.get('angle', '').split(','):
    if ':' in kv:
        ANGLE[kv.split(':')[0]] = float(kv.split(':')[1])
ROOT = "A:/IdleRealm/art_src/characters/items"
RULES = json.load(open(os.path.join(HERE, "..", "char_pipeline", "items_rules.json")))["items"]
SIZED = json.load(open(ROOT + "/working/items_sized.json"))

rig = rk.Rig(GLB)
problems = rig.check()
if problems:
    print("RIG problems:", problems)
FIST_KEYS = []
if not rig.fingers:
    import cpkit as C
    FIST_KEYS = C.add_fist_keys(rig.body, SEX)
    print("GRIP male fist keys", FIST_KEYS)


# --- D0 (outfits_finish_plan.md phase D0): extra actions, clip re-timing -----------------------------------------
for ab_ in [x for x in opt.get('actions', '').split(',') if x]:      # --actions=<blend,...>: clips saved by other tools
    with bpy.data.libraries.load(ab_) as (s_, d_):
        d_.actions = list(s_.actions)
    for a_ in d_.actions:
        a_.use_fake_user = True
RETIME = opt.get('retime', '0') != '0'
import copy
sys.path.insert(0, HERE)
import retime as RTM
RT_MODE = {'Right_Hand_Sword_Slash': 'once', 'Shield_Push_Left': 'once', 'Heavy_Hammer_Swing': 'once',
           'Archery_Shot_1': 'once', 'mage_soell_cast_3': 'once', 'Dead': 'in', 'Meshy_mine': 'once', 'Meshy_chop': 'once', 'Meshy_pole_chop': 'once',
           'Sit_and_Drink': 'none', 'Walking': 'loop', 'Run_03': 'loop'}
RT_SPR = {'Right_Hand_Sword_Slash': (12, 'once'), 'Shield_Push_Left': (8, 'once'), 'Heavy_Hammer_Swing': (12, 'once'),
          'Archery_Shot_1': (12, 'once'), 'mage_soell_cast_3': (10, 'once'), 'Dead': (16, 'once'),
          'Meshy_mine': (12, 'once'), 'Meshy_chop': (12, 'once'), 'Meshy_pole_chop': (12, 'once'), 'Sit_and_Drink': (2, 'once'), 'Walking': (16, 'loop'), 'Run_03': (16, 'loop')}
for kv_ in opt.get('rt_spr', '').split(','):          # --rt_spr=Meshy_mine:12:once
    if kv_.count(':') == 2:
        c_, n_, m_ = kv_.split(':'); RT_SPR[c_] = (int(n_), m_)
for kv_ in opt.get('rt_mode', '').split(','):         # --rt_mode=Meshy_mine:in
    if ':' in kv_:
        c_, m_ = kv_.split(':'); RT_MODE[c_] = m_
_STANCE = {}


def stance_frames(cls_):
    """the class's stance poses as the stance sprites sample them (Stand_and_Drink every 6th frame)"""
    if cls_ not in _STANCE:
        fr_ = []
        for k_ in range(8):
            Pk = rk.Pose.from_frame(rig, 'Stand_and_Drink', k_ * 6); Pk.guard = False; Pk.idle = True
            pose_class(Pk, cls_, False, None)
            fr_.append(Pk)
        _STANCE[cls_] = fr_
    return _STANCE[cls_]


def retime_clip(clip_, cls_, posed_, n_):
    """the class-posed integer frames -> the frames of the action: starts and ends near the stance (retime.py)"""
    mode_ = RT_MODE.get(clip_, 'none')
    nspr_, smode_ = RT_SPR.get(clip_, (12, 'once'))
    fr_ = stance_frames(cls_)
    plan_, off_, before_, after_ = RTM.choose_plan(mode_, posed_, fr_[0], fr_, nspr_, smode_, valid=ok_measure)
    print("RETIME %s %s %s mode %s a %.2f b %.2f shift %d" % (SEX, cls_, clip_, mode_, plan_.a, plan_.b, plan_.shift), flush=True)
    print("RETIME   before: " + RTM.fmt(before_), flush=True)
    print("RETIME   after : " + RTM.fmt(after_, before_['step']), flush=True)
    RT_STATS['%s/%s' % (cls_, clip_)] = {'mode': mode_, 'a': plan_.a, 'b': plan_.b, 'shift': plan_.shift,
                                         'before': before_, 'after': after_}
    outs_ = []
    for f_ in range(n_):
        tau_ = f_ / max(n_ - 1, 1)
        Po = plan_.pose_at(posed_, fr_[0], off_, tau_)
        Po.rt_w = plan_.tau_to_src(tau_)[1] if mode_ in ('once', 'in') else 1.0
        Po.rt_s = plan_.tau_to_src(tau_)[0] if mode_ in ('once', 'in') else 0.0
        outs_.append(Po)
    return outs_


RT_STATS = {}
CHOP = json.load(open(opt['chop_items'])) if opt.get('chop_items') else None      # tool_work.py chop_items.json: the item's own roll about its shaft
CHOPP = json.load(open(opt['pole_chop_items'])) if opt.get('pole_chop_items') else None   # tool_work.py pole_chop_items.json (two hands on a pole; clip Meshy_pole_chop)


def chop_item_matrix(P, it, clip_):
    """the hand's frame, the item rolled about its shaft (edge / point leading the downswing, tool_work.py chop) and slid
    up the shaft, both faded out to the plain hold where the clip blends to the stance. Meshy_pole_chop: the pole's own
    grip point (-pole_s[item] - slide), no sideways move"""
    C_ = CHOP if clip_ == 'Meshy_chop' else CHOPP if clip_ == 'Meshy_pole_chop' else None
    if C_ is None or it.name not in C_['iroll'] or getattr(P, 'rt_s', None) is None:
        return None
    N_ = C_['N']; x_ = max(0.0, min(1.0, P.rt_s)) * (N_ - 1); i_ = min(int(x_), N_ - 2); u_ = x_ - i_
    ang = C_['iroll'][it.name]; sl = C_['slide']
    a_ = (ang[i_] * (1 - u_) + ang[i_ + 1] * u_) * P.rt_w
    if clip_ == 'Meshy_pole_chop':
        ps_ = (C_.get('pole_s') or {}).get(it.name, -0.1)
        s_ = (-ps_ - (sl[i_] * (1 - u_) + sl[i_ + 1] * u_)) * P.rt_w
    else:
        s_ = (sl[i_] * (1 - u_) + sl[i_ + 1] * u_) * P.rt_w
    M = P.held('Right', angle=C_.get('angle', ANGLE.get(it.name, rk.GRIP_ANGLE))) @ Matrix.Translation((0, s_, 0)) @ Matrix.Rotation(math.radians(a_), 4, 'Y') @ R_ITEM
    if clip_ == 'Meshy_chop':
        M.translation = M.translation + Vector((-float(opt.get('chop_out', '0.11')) * math.sin(math.pi * P.rt_w), 0.0, 0.0))     # half-way between the stance and the swing the tool passes beside the thigh, not through it
    return M


def clip_fist_values(clip_, n_):
    """the male's fist amounts of a clip that carries its own shape-key action (the mining clip): [{'Left','Right'}, ...]"""
    fa_ = bpy.data.actions.get(clip_ + '_fist') or bpy.data.actions.get(clip_ + '__fist')
    if fa_ is None or not FIST_KEYS:
        return None
    sk_ = rig.body.data.shape_keys
    if sk_.animation_data is None:
        sk_.animation_data_create()
    ad_ = sk_.animation_data
    keep_ = ad_.action
    ad_.action = fa_
    if hasattr(ad_, 'action_slot') and fa_.slots:
        ad_.action_slot = fa_.slots[0]
    out_ = []
    for f_ in range(n_):
        rig.sc.frame_set(f_); bpy.context.view_layer.update()
        out_.append({'Left': sk_.key_blocks['fist_L'].value, 'Right': sk_.key_blocks['fist_R'].value})
    ad_.action = keep_
    if keep_ is not None and hasattr(ad_, 'action_slot') and keep_.slots:
        ad_.action_slot = keep_.slots[0]
    return out_

FWD, UP = Vector((0, -1, 0)), Vector((0, 0, 1))
OUT_ = {'Right': Vector((-1, 0, 0)), 'Left': Vector((1, 0, 0))}
# item frame (size_items.py: origin at the grip, +Z out of the thumb side, +X toward the knuckles) -> rigkit's held
# frame (+Y along the handle out of the thumb side, +Z the working side toward the knuckles)
R_ITEM = Matrix(((0, 1, 0), (0, 0, 1), (1, 0, 0))).to_4x4()
R_BACK = Matrix(((0, -1, 0), (0, 0, 1), (-1, 0, 0))).to_4x4()     # bow: the string side behind the hand


def level(P):
    """the frame the arms are aimed in: level (world up), turned to where she faces: the head's facing in a guard
    (the stance clip stands side-on, its chest pitched 45 deg), the hips' facing when walking or running (Run_03
    leans the chest 38 deg). Set P.guard before use."""
    if getattr(P, '_lv', None) is None:
        v = P.q('Head' if getattr(P, 'guard', False) else 'Hips') @ FWD
        v = nrm(Vector((v.x, v.y, 0.0)))
        P._lv = rk.Rz(math.atan2(-v.x, -v.y) * -1.0)
        assert (P._lv @ FWD - v).length < 1e-6, (P._lv @ FWD, v)
    return P._lv


def cv(P, side, f, o, u):
    """a direction in the level frame: forward, out (away from the body on that side), up"""
    return nrm(level(P) @ (FWD * f + OUT_[side] * o + UP * u))


def perp(v, d):
    return nrm(Vector(v) - Vector(d) * Vector(v).dot(d))


def set_arm(P, side, u, f, t_want, curl=62.0, dev=0.0):
    """upper arm along u, forearm along f (exact: the elbow is placed from them), hand line from the forearm with a
    radial deviation dev, thumb toward t_want"""
    L1, L2 = rig.L[side]
    S = P.pos(side + 'Arm')
    E = S + u * L1
    W = E + f * L2
    P.arm(side, W, E - S)
    t0 = perp(t_want, f)
    a = D(dev)
    d = nrm(math.cos(a) * f + math.sin(a) * t0)
    P.hand(side, d, perp(t_want, d))
    if curl is None:
        P.fist(side, open_deg=12)
    else:
        P.fist(side, curl_deg=curl)


def blade_in_plane(P, side, d, t_want, lat=0.15, angle=rk.GRIP_ANGLE):
    """thumb direction for hand line d so the held item (H = cos(angle) d + sin(angle) t) leans out from the body
    by only `lat` (sine of the lean), staying in her forward plane: turning the thumb toward forward-and-up alone
    let a runner's forearm, which crosses toward the midline, swing the blade out to the side (owner, 2026-12-12)"""
    o = level(P) @ OUT_[side]
    e1 = perp(t_want, d)
    e2 = nrm(d.cross(e1))
    c, s_ = math.cos(D(angle)), math.sin(D(angle))
    A, B = e1.dot(o), e2.dot(o)
    rhs = (lat - c * d.dot(o)) / s_
    R = math.hypot(A, B)
    if R < 1e-6:
        return e1
    base = math.atan2(B, A)
    k = max(-1.0, min(1.0, rhs / R))
    phis = [base + math.acos(k), base - math.acos(k)]
    phi = min(phis, key=lambda p_: abs(math.atan2(math.sin(p_), math.cos(p_))))
    return nrm(math.cos(phi) * e1 + math.sin(phi) * e2)


def carry(P, side, out=0.14, bend=0.35, t_want=(1.0, 0.0, 0.7), curl=62.0, lat=None):
    """the clip's own arm swing, the arm a little out and the elbow a little more bent. The thumb (and so the item)
    is aimed forward-and-up, never sideways: with the forearm hanging it points forward, with the forearm pumped
    forward in the run it points up (an "out" share took over when the forearm pointed forward and turned the
    sword out to the side, owner 2026-12-12)"""
    S, E, W = P.pos(side + 'Arm'), P.pos(side + 'ForeArm'), P.pos(side + 'Hand')
    o, fw = level(P) @ OUT_[side], level(P) @ FWD
    u = nrm(nrm(E - S) + o * out)
    f = nrm(nrm(W - E) + o * out + fw * bend)
    tw = cv(P, side, *t_want)
    if lat is not None:
        tw = blade_in_plane(P, side, f, tw, lat)
    set_arm(P, side, u, f, tw, curl)


# ------------------------------------------------------------------ two hands on a pole
from mathutils.bvhtree import BVHTree
import copy

ARM_PARTS = ('Arm', 'ForeArm', 'Hand')


def body_field(clip, f):
    """signed distance (m, negative inside) from a point to the clip's own trunk and legs at frame f, from the
    deformed mesh (the arms left out: they are re-posed). The rigkit capsules are the thin side of each part:
    a pole past the hip cleared them and went through the body (2026-12-12)."""
    sh = rig.shapes()
    act0, f0 = rig.arm.animation_data.action, rig.sc.frame_current
    rig.arm.animation_data.action = bpy.data.actions[clip]
    rig.sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    ev = rig.body.evaluated_get(dg); me = ev.to_mesh()
    keep = [not any(sh['part_of'].get(v.index, '').split(':')[-1].endswith(a) for a in ARM_PARTS) and
            'Hand' not in sh['part_of'].get(v.index, '') for v in me.vertices]
    verts = [v.co.copy() for v in me.vertices]
    polys = [list(pg.vertices) for pg in me.polygons if all(keep[i] for i in pg.vertices)]
    ev.to_mesh_clear()
    rig.arm.animation_data.action = act0
    for pb in rig.arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    rig.sc.frame_set(f0)
    bvh = BVHTree.FromPolygons(verts, polys)

    def clr(p):
        loc, nn, _, dist = bvh.find_nearest(Vector(p))
        if loc is None:
            return 9.0
        return dist if (Vector(p) - loc).dot(nn) >= 0 else -dist
    import numpy as np
    clr.pts = np.array([tuple(verts[i]) for i in range(len(verts)) if keep[i]])   # the body's own vertices
    return clr


def ok_measure(P):
    """True when both arms are inside the audit's limits (with a margin): rigkit's own measure of the pose"""
    m = P.measure()
    for s_ in rk.SIDES:
        for k, (lo, hi) in (('wrist_dev', (-27, 22)), ('wrist_flex', (-42, 47)), ('arm_twist', (-88, 88)),
                            ('forearm_twist', (-85, 85)), ('elbow_bend', (2, 140)), ('elbow_plane', (-10, 10))):
            v = m.get(k + '_' + s_)
            if v is not None and not (lo <= v <= hi):
                return False
        if P.reach[s_] > 0.0:
            return False
    return True


def try_pose(P, sol):
    P2 = copy.copy(P)
    P2.Q = dict(P.Q); P2.reach = dict(P.reach); P2.grip = dict(P.grip)
    pole_apply(P2, sol)
    return ok_measure(P2)
def pole_solve(P, style, samples):
    """search the pole placement and each hand's palm turn / wrist angles so both arms reach with a natural elbow
    and the WHOLE item (style['ext']: its length below and above the rear grip) clears the body on every sample
    frame (the legs swing into a shaft that only clears them at frame 0). Returns params in the level frame;
    pole_refine adjusts them a little per frame."""
    vols = [Ps.field for Ps in samples]
    Qc = level(P)
    SR = P.pos('RightArm')
    best = None
    cands = []
    GR0, H0, seps = Vector(style['GR']), Vector(style['H']), style['sep']
    for dx in (-0.06, 0.0, 0.06):
        for dy in (-0.06, 0.0, 0.06):
            for dz in (-0.06, 0.0, 0.06):
                for yaw in (-15, 0, 15):
                    for pit in (-15, 0, 15):
                        for sep in seps:
                            g = GR0 + Vector((dx, dy, dz))
                            h = rk.Rz(D(yaw)) @ rk.Rx(D(pit)) @ H0
                            c = pole_cost(P, Qc, SR, g, nrm(h), sep, vols, style)
                            c_tot = c[0] + 0.6 * (abs(dx) + abs(dy) + abs(dz)) + 0.004 * (abs(yaw) + abs(pit))
                            cands.append((c_tot, g, nrm(h), sep, c[1]))
    cands.sort(key=lambda c_: c_[0])
    for c_ in cands[:40]:            # the cheapest one whose arms rigkit measures inside the limits
        if try_pose(P, {'GR': c_[1], 'H': c_[2], 'sep': c_[3], 'hands': c_[4]}):
            best = c_
            break
    if best is None:
        best = cands[0]
        print("GRIP pole solve: no candidate inside the arm limits, taking the cheapest", flush=True)
    print("GRIP pole solve cost %.3f GR %s H %s sep %.2f hands %s" % (
        best[0], tuple(round(v, 3) for v in best[1]), tuple(round(v, 3) for v in best[2]), best[3], best[4]), flush=True)
    return {'GR': best[1], 'H': best[2], 'sep': best[3], 'hands': best[4]}


def hand_on_pole(P, side, G, H, vols, fixed=None):
    """best (roll, dev, flex) for one hand gripping at G with the handle along H (thumb toward the tip); fixed:
    (roll, dev, flex) with None for a value still searched"""
    L1, L2 = rig.L[side]
    S = P.pos(side + 'Arm')
    ref = perp(level(P) @ FWD, H)
    up = UP
    o = level(P) @ OUT_[side]
    best = None
    fx = fixed or (None, None, None)
    for roll in ([fx[0]] if fx[0] is not None else range(0, 360, 30)):
        N = rk.rot(H, D(roll)) @ ref
        H_, F, n, d, t = rk.grip_frame(side, H, N)
        W = rk.wrist_from_grip(G, d, n)
        for dev in ([fx[1]] if fx[1] is not None else (-15, -7, 0, 7, 15)):
            for flex in ([fx[2]] if fx[2] is not None else (-20, -10, 0, 10, 20, 30, 40)):
                f = rk.forearm_line(d, t, dev, flex, n)
                E = W - L2 * f
                err = abs((E - S).length - L1)
                c = 10 * err + abs(dev) / 60 + abs(flex) / 90
                c += 5 * max(0.0, (E - (S + W) * 0.5).dot(up))            # elbow pointing up
                c += 5 * max(0.0, -(E - S).dot(o) - 0.06)                 # elbow across the body
                c += 3 * max(0.0, (W - S).length / (L1 + L2) - 0.93)      # arm locked straight
                bend = math.degrees((E - S).angle(W - E, 0.0))
                c += 0.05 * max(0.0, bend - 130.0)                        # elbow folded shut
                if best is None or c < best[0]:
                    best = (c, roll, dev, flex, W, E, d, t)
    if vols is not None:
        cl = P.clearance(best[5], vols)[0]
        best = (best[0] + 5 * max(0.0, 0.03 - cl),) + best[1:]
    return best


def pole_points(G, H, ext):
    lo, hi = ext
    n = max(2, int((hi - lo) / 0.08) + 1)
    return [G + H * (lo + (hi - lo) * k / (n - 1)) for k in range(n)]


def pole_cost(P, Qc, SR, g, h, sep, vols, style, rolls=None):
    """vols: the body volumes of one or more frames (the pole must clear all of them, in the frame's own place:
    the pole is fixed to the level frame and the shoulder of P)"""
    G = SR + Qc @ g
    H = Qc @ h
    bR = hand_on_pole(P, 'Right', G, H, None, fixed=(rolls['Right'], None, None) if rolls else None)
    bL = hand_on_pole(P, 'Left', G + H * sep, H, None, fixed=(rolls['Left'], None, None) if rolls else None)
    c = bR[0] + bL[0]
    elev = math.degrees(math.asin(max(-1.0, min(1.0, h.z))))
    c += 0.05 * max(0.0, style.get('min_elev', -90.0) - elev)
    for vv in vols:                      # one volume list per frame
        for p in pole_points(G, H, style['ext']):
            c += 4 * max(0.0, 0.05 - vv(p))
    if 'floor' in style:                 # the butt clears the floor (z = 0 is the floor; the hero stands on it)
        c += 40 * max(0.0, style['floor'] - (G + H * style['ext'][0]).z)
    return c, {'Right': bR[1:4], 'Left': bL[1:4]}


def pole_refine(P, sol, style, prev):
    """per frame: the clip's trunk turns and bobs under a pole fixed to the level frame; move the pole a little
    (and re-pick the wrist angles, never the palm turn: no flips) so both hands still reach, staying close to the
    previous frame. A candidate is taken only when rigkit measures both arms inside the limits and the whole item
    clears the body; when no small move does, the search widens."""
    vols = P.field
    Qc = level(P)
    SR = P.pos('RightArm')
    rolls = {s: sol['hands'][s][0] for s in rk.SIDES}
    cands = []
    for step, ang in ((0.03, 6), (0.06, 12), (0.10, 20)):
        cands = []
        for dx in (-step, 0.0, step):
            for dy in (-step, 0.0, step):
                for dz in (-step, 0.0, step):
                    for yaw in (-ang, 0, ang):
                        for pit in (-ang, 0, ang):
                            g = prev['GR'] + Vector((dx, dy, dz))
                            h = nrm(rk.Rz(D(yaw)) @ rk.Rx(D(pit)) @ prev['H'])
                            c, hands = pole_cost(P, Qc, SR, g, h, sol['sep'], [vols], style, rolls)
                            c += 3 * (g - sol['GR']).length + 1.5 * (h - sol['H']).length      # near the clip's pose
                            c += 4 * (g - prev['GR']).length + 2 * (h - prev['H']).length      # and the last frame
                            cands.append((c, g, h, hands))
        cands.sort(key=lambda c_: c_[0])
        for c_ in cands[:30]:
            s_ = {'GR': c_[1], 'H': c_[2], 'sep': sol['sep'], 'hands': c_[3]}
            G, H = SR + Qc @ c_[1], Qc @ c_[2]
            if min(vols(p) for p in pole_points(G, H, style["ext"])) >= 0.035 and try_pose(P, s_) and \
                    (G + H * style["ext"][0]).z >= style.get('floor', -9.0) - 0.01:   # the shaft radius + 1.5 cm
                return s_
    c_ = cands[0]
    print("GRIP pole refine: no clean candidate, taking the cheapest", flush=True)
    return {'GR': c_[1], 'H': c_[2], 'sep': sol['sep'], 'hands': c_[3]}


def pole_apply(P, sol, curl=62.0):
    Qc = level(P)
    G = P.pos('RightArm') + Qc @ sol['GR']
    H = Qc @ sol['H']
    for side, g in (('Right', G), ('Left', G + H * sol['sep'])):
        b = hand_on_pole(P, side, g, H, None, fixed=sol['hands'][side])
        _, roll, dev, flex, W, E, d, t = b
        P.arm(side, W, E - P.pos(side + 'Arm'))
        P.hand(side, d, t)
        P.fist(side, curl_deg=curl)
    return G, H


# ------------------------------------------------------------------ the classes
BRACE = 0.17               # bow: string to grip, metres
POLE_STYLE = {
    # GR: rear (right) hand grip from the right shoulder in the chest frame (x = her left +, y = back +, z = up)
    'carry': {'GR': (0.10, -0.24, -0.42), 'H': (0.55, -0.15, 0.82), 'sep': (0.38, 0.46)},
    # guard: the head held high and forward (a level shaft put the bardiche head a metre past the sprite's frame;
    # stills 2026-12-12); min_elev keeps the solver from levelling it again
    'guard': {'GR': (0.06, -0.20, -0.40), 'H': (0.25, -0.60, 0.76), 'sep': (0.38, 0.46), 'min_elev': 38.0},
    # relaxed stand (2026-12-15): the shaft upright (a little forward) in front of her right side, the rear hand
    # at about hip height, the front hand higher on the shaft, the butt just clear of the floor ('floor')
    'idle': {'GR': (0.10, -0.24, -0.42), 'H': (0.45, -0.15, 0.88), 'sep': (0.38, 0.46), 'min_elev': 55.0, 'floor': 0.04},
}


ROLL_CLIPS = ('Roll_Dodge',)
# sprite production 2026-12-14: attack clips keep their own arms; the hands close on the item, which is keyed from
# the hand (--keep=Right_Hand_Sword_Slash). --save=<blend> writes every posed action and each item's per-clip action.
KEEP_CLIPS = tuple(x for x in opt.get('keep', '').split(',') if x)
ROLL_HANDS = {'1h': [('Right', 'sword')], 'pole': [('Right', 'bardiche')], 'bow': [('Left', 'bow')],
              'shield': [('Right', 'sword'), ('Left', 'wooden_shield')]}
_pts = {}


def item_points(o, cell=0.03):
    """the item's vertices thinned to one per cell (metres, local): evenly spread, so a thin haft is tested as
    well as a many-vertex blade (taking every n-th vertex left the bardiche's haft almost untested)"""
    key = (o.name, cell)
    if key not in _pts:
        sc = RULES.get(o.name, {}).get('scale_' + SEX, 1.0)
        c = cell / sc
        seen = {}
        for v in o.data.vertices:
            k = (round(v.co.x / c), round(v.co.y / c), round(v.co.z / c))
            if k not in seen:
                seen[k] = v.co.copy()
        _pts[key] = list(seen.values())
    return _pts[key]


ROLL_TUCK = {'bow': 'Left', 'shield': 'Left'}    # arms tucked during the roll (the clip's own left arm sweeps past the head)


def roll_weight(f, n, a=6, b=6):
    """0 at the roll's first and last frame, 1 between (eased in over a frames, out over b)"""
    w = min(1.0, f / a, (n - 1 - f) / b if b else 1.0)
    w = max(0.0, w)
    return w * w * (3 - 2 * w)


# (up, forward, out) of the upper arm: out to the side, low to high, then more forward
WINGS = [(-0.55, 0.35, 0.75), (-0.35, 0.35, 0.85), (-0.15, 0.35, 0.95), (0.05, 0.35, 0.95),
         (-0.40, 0.75, 0.50), (-0.10, 0.80, 0.55), (-0.60, 0.10, 0.80)]
FOREARMS = [(0.10, 0.85, 0.25), (0.60, 0.60, 0.30), (0.20, 0.35, 0.90)]   # (up, forward, out): level forward, raised, or out
WING_SET = [(u_, f_) for f_ in FOREARMS for u_ in WINGS]
SLIDE = {}             # a long haft slid through the hand during the roll (metres along the item, + = choked up)


def roll_tuck(P, side, w, wing=WINGS[0], fore=FOREARMS[0]):
    """the shield or bow arm tucked to the chest in the body's own frame: the upper arm down the side and a little
    forward, the forearm across the stomach, thumb up the trunk. A forward shoulder roll lands on the shoulder,
    the back and the hip, never the front, so a shield or bow held there stays clear (2026-12-12). w blends from
    the clip's own arm."""
    if w <= 0.0:
        return
    up = nrm(P.pos('Neck') - P.pos('Hips'))
    acr = nrm(P.pos('RightArm') - P.pos('LeftArm'))          # toward her right
    fwd = nrm(up.cross(acr))
    if fwd.dot(P.pos('Head') - P.pos('Neck')) < -0.5:       # (sign check: the face is forward)
        fwd = -fwd
    out = -acr if side == 'Left' else acr
    inw = -out
    # out to the side like a wing: tucked across the front it met the knees, which the roll brings to the chest
    u1 = nrm(wing[0] * up + wing[1] * fwd + wing[2] * out)
    f1 = nrm(fore[0] * up + fore[1] * fwd + fore[2] * out)
    S, E, W = P.pos(side + 'Arm'), P.pos(side + 'ForeArm'), P.pos(side + 'Hand')
    u0, f0 = nrm(E - S), nrm(W - E)
    u = nrm(u0.lerp(u1, w)); f = nrm(f0.lerp(f1, w))
    set_arm(P, side, u, f, up, curl=62.0)


_ibvh = {}


def item_inside(o, M, body_pts):
    """how many body vertices lie inside the item placed at M: the audit's own test, run backward"""
    import numpy as np
    if o.name not in _ibvh:
        me = o.data
        vs = [v.co.copy() for v in me.vertices]
        c = sum(vs, Vector()) / len(vs)
        _ibvh[o.name] = (BVHTree.FromPolygons(vs, [list(pg.vertices) for pg in me.polygons]), c,
                         max((v - c).length for v in vs))
    bvh, c, r = _ibvh[o.name]
    sc = M.to_3x3().col[0].length
    cw = np.array(tuple(M @ c))
    near = body_pts[np.sum((body_pts - cw) ** 2, axis=1) < (r * sc + 0.01) ** 2]
    if not len(near):
        return 0
    Mi = M.inverted()
    n_in = 0
    for p in near:
        q = Mi @ Vector(p)
        loc, nn, _, _ = bvh.find_nearest(q)
        if loc is not None and (q - loc).dot(nn) < 0:
            n_in += 1
    return n_in


def seg_dist(p, a, b):
    ab = b - a
    t_ = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (p - (a + ab * t_)).length


def with_arms(P, side, field):
    """the body field plus the arms (left out of it: they are re-posed): the other arm whole, this side's upper arm"""
    oth = 'Left' if side == 'Right' else 'Right'
    # radii measured against the audit's mesh test (thinner ones let the bow and shield touch the arms)
    segs = [(P.pos(oth + 'Arm'), P.pos(oth + 'ForeArm'), 0.075), (P.pos(oth + 'ForeArm'), P.pos(oth + 'Hand'), 0.065),
            (P.pos(oth + 'Hand'), P.pos(oth + 'Hand') + (P.pos(oth + 'Hand') - P.pos(oth + 'ForeArm')).normalized() * 0.15, 0.055),
            (P.pos(side + 'Shoulder'), P.pos(side + 'Arm'), 0.085),
            (P.pos(side + 'Arm'), P.pos(side + 'Arm').lerp(P.pos(side + 'ForeArm'), 0.7), 0.08)]   # (short of the strap)

    def f_(q):
        return min(field(q), min(seg_dist(q, a, b) - r for a, b, r in segs))
    return f_


def hand_ok(P, side, m0=None):
    """the hand inside the audit's limits; the elbow's hinge no worse than the clip had it"""
    m = P.measure()
    for k, (lo, hi) in (('wrist_dev', (-27, 22)), ('wrist_flex', (-42, 47)), ('forearm_twist', (-85, 85))):
        v = m.get(k + '_' + side)
        if v is not None and not (lo <= v <= hi):
            return False
    k = 'elbow_plane_' + side
    if m0 is not None and m.get(k) is not None:
        if abs(m[k]) > max(9.0, abs(m0.get(k, 0.0))):
            return False
    return True


def roll_hold(P, side, o, field, prev_H):
    """the dodge roll keeps the clip's own arms (owner 2026-12-12: grip poses on the roll too); only the hand turns
    (forearm twist, wrist deviation and flexion, inside the audit's limits) to the hold that keeps the item out of
    the trunk, legs and head and above the floor, changing little from the frame before. Returns the item's
    direction for the next frame."""
    E, W = P.pos(side + 'ForeArm'), P.pos(side + 'Hand')
    fa = nrm(W - E)
    d0, t0, n0, _ = P.hand_axes(side)
    t0 = perp(t0, fa)
    pts_c, pts_f = item_points(o, 0.08), item_points(o, 0.03)
    body_pts = getattr(field, 'pts', None)
    field = with_arms(P, side, field)

    margin = 0.045 if RULES[o.name]['hold'] == 'forearm' else 0.03    # a flat board: a bulge pokes between its points

    def penetration(M, pts):
        pen = 0.0
        for q in pts:
            w = M @ q
            pen += max(0.0, margin - field(w)) + 3.0 * max(0.0, 0.01 - w.z)
        return pen * 60.0 / max(1, len(pts))        # per 60 points: coarse and fine on one scale
    Q0 = dict(P.Q)
    m0 = P.measure()
    strapped = RULES[o.name]['hold'] == 'forearm'      # a shield turns with the forearm only, the wrist kept straight
    prev_s = SLIDE.get(o.name, 0.0)
    slides = (-0.3, -0.15, 0.0, 0.15, 0.3) if o.name in ('bardiche', 'quarterstaff') else (0.0,)
    best, cands = None, []
    for tw in range(-90, 91, 15):
        t1 = Matrix.Rotation(D(tw), 3, fa) @ t0
        n1 = nrm(fa.cross(t1))
        for dev in ((0,) if strapped else (-25, -12, 0, 12, 20)):
            for fl in ((0,) if strapped else (-40, -20, 0, 20, 40)):
                P.Q = dict(Q0)
                dd = nrm(fa + math.tan(D(dev)) * t1 + math.tan(D(fl)) * n1)
                P.hand(side, dd, perp(t1, dd))
                if not hand_ok(P, side, m0):
                    continue
                for sl in slides:
                    SLIDE[o.name] = sl
                    M = item_matrix(P, o.name)
                    pen = penetration(M, pts_c)
                    Hn = nrm(M.to_3x3() @ Vector((0, 0, 1)))
                    turn = 0.0 if prev_H is None else (1.0 - Hn.dot(prev_H))
                    rest = (0.6 * turn + 0.002 * (abs(dev) + abs(fl) + 0.5 * abs(tw))
                            + 0.1 * abs(sl) + 0.5 * abs(sl - prev_s))
                    cands.append((pen + rest, rest, dict(P.Q), Hn, sl, M))
    cands.sort(key=lambda c_: c_[0])
    for _, rest, Qc, Hn, sl, M in cands[:10]:        # the best few, tested again on the fine points
        pen = penetration(M, pts_f)
        if body_pts is not None:
            pen += 0.01 * item_inside(o, M, body_pts)
        if best is None or pen + rest < best[0]:
            best = (pen + rest, Qc, Hn, pen, sl)
    if best is None:
        P.Q = Q0; SLIDE[o.name] = prev_s
        return prev_H, None
    P.Q = best[1]; SLIDE[o.name] = best[4]
    return best[2], best[3]


def shield_keep(P, side, shields, field, prev_n):
    """attack clips that keep their own arms (--keep): the clip's hand is turned for its own empty fist, so a
    shield keyed from it lay flat through the head (block) or into the thigh (slash) (2026-12-16). The wrist is
    straightened (a strapped shield runs along the forearm) and the forearm turned (twist inside the audit's
    limits) to the turn that keeps ALL the shields (they share one body action) clearest of the trunk, legs, head
    and the other arm, changing little from the frame before. Returns the shield face normal for the next frame."""
    E, W = P.pos(side + 'ForeArm'), P.pos(side + 'Hand')
    fa = nrm(W - E)
    d0, t0, n0, _ = P.hand_axes(side)
    t0 = perp(t0, fa)
    body_pts = getattr(field, 'pts', None)
    fld = with_arms(P, side, field)
    margin = 0.045

    def pen_of(M, pts):
        pen = 0.0
        for q in pts:
            w = M @ q
            pen += max(0.0, margin - fld(w)) + 3.0 * max(0.0, 0.01 - w.z)
        return pen * 60.0 / max(1, len(pts))
    Q0 = dict(P.Q)
    m0 = P.measure()
    cands = []
    for tw in range(-180, 180, 10):
        t1 = Matrix.Rotation(D(tw), 3, fa) @ t0
        P.Q = dict(Q0)
        P.hand(side, fa, t1)
        if not hand_ok(P, side, m0):
            continue
        Ms = [item_matrix(P, o.name) for o in shields]
        pen = sum(pen_of(M, item_points(o, 0.08)) for o, M in zip(shields, Ms))
        Nn = nrm(Ms[0].to_3x3() @ Vector((0, 1, 0)))
        turn = 0.0 if prev_n is None else (1.0 - Nn.dot(prev_n))
        rest = 0.8 * turn + 0.001 * abs(tw)
        cands.append((pen + rest, rest, dict(P.Q), Nn, Ms, tw))
    if not cands:
        P.Q = Q0
        return prev_n, None, None
    cands.sort(key=lambda c_: c_[0])
    best = None
    for _, rest, Qc, Nn, Ms, tw in cands[:8]:          # the best few, again on the fine points and the mesh test
        pen = sum(pen_of(M, item_points(o, 0.03)) for o, M in zip(shields, Ms))
        if body_pts is not None:
            pen += 0.01 * sum(item_inside(o, M, body_pts) for o, M in zip(shields, Ms))
        if best is None or pen + rest < best[0]:
            best = (pen + rest, Qc, Nn, pen, tw)
    P.Q = best[1]
    P.fist(side, curl_deg=62.0)          # the fist closes on the grip bar
    return best[2], best[3], best[4]


K_UP = float(opt.get('shield_up', 0.4))


def shield_cands(P, side, shields, field):
    """every forearm turn (10 deg steps, inside the audit's limits) of a straight-wrist shield hand with its
    penetration into the trunk, legs, head and the other arm (all shields together: they share one body action):
    [(tw, pen, R of the first shield)]"""
    E, W = P.pos(side + 'ForeArm'), P.pos(side + 'Hand')
    fa = nrm(W - E)
    t0 = perp(P.hand_axes(side)[1], fa)
    body_pts = getattr(field, 'pts', None)
    fld = with_arms(P, side, field)
    margin = 0.045

    def pen_of(M, pts):
        pen = 0.0
        for q in pts:
            w = M @ q
            pen += max(0.0, margin - fld(w)) + 3.0 * max(0.0, 0.01 - w.z)
        return pen * 60.0 / max(1, len(pts))
    Q0 = dict(P.Q)
    m0 = P.measure()
    out = []
    for tw in range(-180, 180, 10):
        P.Q = dict(Q0)
        P.hand(side, fa, Matrix.Rotation(D(tw), 3, fa) @ t0)
        if not hand_ok(P, side, m0):
            continue
        Ms = [item_matrix(P, o.name) for o in shields]
        # upright (owner look, 2026-12-16): the shield's face stands up (a flat shield lay like a tray in the guard)
        up_c = K_UP * abs(nrm(Ms[0].to_3x3() @ Vector((0, 1, 0))).z)
        out.append([tw, up_c + sum(pen_of(M, item_points(o, 0.08)) for o, M in zip(shields, Ms)), Ms[0].to_3x3().normalized(), Ms, up_c])
    out.sort(key=lambda c_: c_[1])
    for c_ in out[:10]:                                 # the best few again on the fine points and the mesh test
        c_[1] = c_[4] + sum(pen_of(M, item_points(o, 0.03)) for o, M in zip(shields, c_[3]))
        if body_pts is not None:
            c_[1] += 0.01 * sum(item_inside(o, M, body_pts) for o, M in zip(shields, c_[3]))
    for c_ in out[10:]:
        c_[1] += 0.3
    P.Q = Q0
    return [(c_[0], c_[1], c_[2], c_[1] - c_[4]) for c_ in out]     # (turn, cost, R, penetration only)


def shield_plan(clip, n, cls, shields, side='Left'):
    """the forearm turn per frame for a --keep clip, chosen over the whole clip at once (Viterbi): penetration
    plus the shield's turn from frame to frame, so it does not flip between neighbouring frames"""
    table = []
    for f in range(n):
        P = rk.Pose.from_frame(rig, clip, f); P.guard = False; P.idle = False
        table.append(shield_cands(P, side, shields, body_field(clip, f)))

    def ang(Ra, Rb):
        c = max(-1.0, min(1.0, (sum((Ra.transposed() @ Rb)[i][i] for i in range(3)) - 1.0) / 2.0))
        return math.degrees(math.acos(c))
    K = float(opt.get('shield_smooth', 0.006))
    cost = [c_[1] for c_ in table[0]]
    back = [[None] * len(table[0])]
    for f in range(1, n):
        cur, bk = [], []
        for c_ in table[f]:
            best = min(range(len(table[f - 1])), key=lambda j: cost[j] + K * ang(table[f - 1][j][2], c_[2]))
            cur.append(cost[best] + K * ang(table[f - 1][best][2], c_[2]) + c_[1]); bk.append(best)
        cost, back = cur, back + [bk]
    j = min(range(len(cost)), key=lambda i: cost[i])
    plan = [None] * n
    for f in range(n - 1, -1, -1):
        plan[f] = table[f][j][:2]
        j = back[f][j] if f else j
    for f in range(n):
        if plan[f][1] > 0.05 or f % 8 == 0:
            print("GRIP shield plan %s f%02d: twist %d penetration %.3f" % (clip, f, plan[f][0], plan[f][1]), flush=True)
    return [p_[0] for p_ in plan]


def shield_twist(P, side, tw):
    E, W = P.pos(side + 'ForeArm'), P.pos(side + 'Hand')
    fa = nrm(W - E)
    t0 = perp(P.hand_axes(side)[1], fa)
    P.hand(side, fa, Matrix.Rotation(D(tw), 3, fa) @ t0)
    P.fist(side, curl_deg=62.0)          # the fist closes on the grip bar


def shield_clear(P, shs, clip, f, side='Left', limit=0.05):
    """D0 (male shield grips): the clip's own left arm can drive the shield into the trunk (slash f32: 588 vertices).
    Move the shield arm out from the body in 3-4 cm steps until the best forearm turn leaves the shield clear."""
    fld = body_field(clip, f)
    c0 = min(c_[3] for c_ in shield_cands(P, side, shs, fld))
    if c0 <= limit:
        return c0
    Q0 = dict(P.Q)
    S0 = P.pos(side + 'Arm')
    W0, E0 = P.pos(side + 'Hand'), P.pos(side + 'ForeArm')
    o = level(P) @ OUT_[side]
    best = None
    for dd in (0.03, 0.06, 0.09, 0.12, 0.16, 0.20):
        P.Q = dict(Q0)
        P.arm(side, W0 + o * dd, (E0 + o * dd * 1.4) - S0)
        P.hand(side, nrm(W0 - E0), perp(P.hand_axes(side)[1], nrm(W0 - E0)))
        cs = shield_cands(P, side, shs, fld)
        tw, cost = min(((c_[0], c_[3]) for c_ in cs), key=lambda x_: x_[1])
        if best is None or cost < best[0]:
            best = (cost, dict(P.Q), tw)
        if cost <= limit:
            break
    P.Q = best[1]
    shield_twist(P, side, best[2])
    print("GRIP shield_clear %s f%02d: %.3f -> %.3f" % (clip, f, c0, best[0]), flush=True)
    return best[0]


# Standard stand (owner 2026-12-14: "base it off Stand_and_Drink"): the clip's calm opening (frames 0-48, upright,
# head level, start and end alike so it loops) with the drinking arm replaced by a relaxed hold
IDLE_SPAN = {'Stand_and_Drink': 48}


BOW_IDLE = {'u': (0.20, 0.40, -0.89), 'f': (0.62, 0.55, -0.56), 't': (0.0, -0.30, 0.95)}   # (forward, out, up)


def bow_low_ready(P):
    # low ready (owner 2026-12-12): the bow arm out to her left a little and forward, pointing 45 deg down, the bow
    # across it (tilted forward); the right hand free, relaxed low at her side, loosely curled
    set_arm(P, 'Left', cv(P, 'Left', *BOW_IDLE['u']), cv(P, 'Left', *BOW_IDLE['f']), cv(P, 'Left', *BOW_IDLE['t']))
    set_arm(P, 'Right', cv(P, 'Right', 0.20, 0.22, -0.95), cv(P, 'Right', 0.55, 0.10, -0.83),
            cv(P, 'Right', 0.6, 0.0, 0.8), curl=30.0)


def idle_arms(P, cls):
    """arms hanging relaxed (stand per class, owner stills 2026-12-15: unarmed, pole, bow, shield, book); the 1h
    default: a one-handed item held low in the right hand, its blade forward and down about 45 deg (the
    hanging forearm, the wrist dropped 20 deg toward the little finger and the 65 deg grip angle), the arm a little
    out so the pommel clears the hip (it went into the thigh at 0.16 out)"""
    if cls == 'bow':
        return bow_low_ready(P)
    if cls == 'pole':
        # one-handed (owner 2026-12-15): the pole upright beside her right side, the right fist on the shaft at
        # hip-to-chest height (forearm about level, the hand cocked up 22 deg so the 65 deg grip stands the shaft
        # vertical), the left arm hanging relaxed
        PI = POLE_IDLE1
        set_arm(P, 'Right', cv(P, 'Right', *PI['u']), cv(P, 'Right', *PI['f']), UP, curl=62.0, dev=PI['dev'])
        set_arm(P, 'Left', cv(P, 'Left', 0.04, 0.16, -0.99), cv(P, 'Left', 0.20, 0.08, -0.97),
                cv(P, 'Left', 1.0, 0.25, 0.0), curl=28.0)
        return
    if cls == 'book':
        # owner 2026-12-15: 8-10 cm lower, the forearm more relaxed (was forearm up 0.30, upper arm 0.25 forward)
        set_arm(P, 'Left', cv(P, 'Left', 0.20, 0.20, -0.96), cv(P, 'Left', 0.96, -0.10, -0.06),
                cv(P, 'Left', 0.0, 1.0, 0.0), curl=None)
        set_arm(P, 'Right', cv(P, 'Right', 0.04, 0.20, -0.98), cv(P, 'Right', 0.20, 0.10, -0.97),
                cv(P, 'Right', 1.0, 0.25, 0.0), curl=30.0)
        return
    if cls == 'unarmed':
        for side in ('Right', 'Left'):
            set_arm(P, side, cv(P, side, 0.04, 0.16, -0.99), cv(P, side, 0.20, 0.08, -0.97),
                    cv(P, side, 1.0, 0.25, 0.0), curl=28.0)
        return
    if cls == 'shield':
        SH = SHIELD_IDLE
        set_arm(P, 'Left', cv(P, 'Left', *SH['u']), cv(P, 'Left', *SH['f']), cv(P, 'Left', *SH['t']), curl=62.0)
    else:
        set_arm(P, 'Left', cv(P, 'Left', 0.04, 0.14, -0.99), cv(P, 'Left', 0.30, 0.04, -0.95),
                cv(P, 'Left', 1.0, 0.0, 0.0), curl=25.0)
    if opt.get('focus_idle'):      # D0: a raised hand (forearm forward and up) so a held orb clears the thigh
        set_arm(P, 'Right', cv(P, 'Right', 0.16, 0.30, -0.94), cv(P, 'Right', 0.80, 0.10, 0.60),
                cv(P, 'Right', 0.3, 0.0, 1.0), curl=62.0, dev=float(opt.get('focus_dev', 0.0)))
        return
    set_arm(P, 'Right', cv(P, 'Right', 0.04, 0.26, -0.96), cv(P, 'Right', 0.12, 0.12, -0.98),
            cv(P, 'Right', 1.0, 0.30, 0.0), curl=62.0, dev=-20.0)


POLE_IDLE1 = {'u': (0.05, 0.25, -0.97), 'f': (0.97, 0.20, 0.0), 'dev': 22.0}   # (forward, out, up)
SHIELD_IDLE = {'u': (0.04, 0.16, -0.98), 'f': (0.35, 0.12, -0.93), 't': (0.9, 0.0, 0.4)}   # (forward, out, up)


def pose_class(P, cls, guard, sol=None):
    if getattr(P, 'idle', False):
        idle_arms(P, cls)
        return
    if cls in ('1h', 'shield'):
        if guard:
            set_arm(P, 'Right', cv(P, 'Right', 0.30, 0.25, -0.90), cv(P, 'Right', 0.95, -0.10, -0.25),
                    cv(P, 'Right', 0.55, 0.0, 0.85))
        else:
            carry(P, 'Right', lat=0.15)
    if cls == '1h':
        if guard:
            set_arm(P, 'Left', cv(P, 'Left', 0.35, 0.30, -0.90), cv(P, 'Left', 0.80, -0.20, 0.0),
                    cv(P, 'Left', 0.2, 0.0, 1.0), curl=35.0)
    elif cls == 'shield':
        if guard:
            set_arm(P, 'Left', cv(P, 'Left', 0.35, 0.35, -0.85), cv(P, 'Left', 0.55, -0.75, 0.35),
                    cv(P, 'Left', 0.0, 0.0, 1.0))
        else:
            carry(P, 'Left', out=0.18, bend=1.0, t_want=(0.3, 0.0, 1.0))
    elif cls == 'bow':
        if guard:
            # low ready (owner 2026-12-12): the bow arm out to her left a little and forward, pointing 45 deg down,
            # the bow across it (tilted forward)
            # the bow canted top-right (as a right-handed archer does): its lower limb goes out to her left, clear
            # of the legs (upright, it swept into her left thigh)
            a = cv(P, 'Left', 0.62, 0.38, -0.72)
            set_arm(P, 'Left', cv(P, 'Left', 0.32, 0.55, -0.78), a, cv(P, 'Left', 0.0, -0.55, 0.84))
            # the right hand is free (owner 2026-12-12: "just held with the left hand"): relaxed low at her side,
            # the forearm a little forward, the hand loosely curled
            set_arm(P, 'Right', cv(P, 'Right', 0.20, 0.22, -0.95), cv(P, 'Right', 0.55, 0.10, -0.83),
                    cv(P, 'Right', 0.6, 0.0, 0.8), curl=30.0)
        else:
            carry(P, 'Left', out=0.28, bend=1.2, t_want=(0.15, 0.0, 1.0))
    elif cls == 'pole':
        pole_apply(P, sol)
    elif cls == 'book':
        # the open spellbook on the left palm, pages up (owner 2026-12-14): upper arm down by the side, the forearm
        # forward and a little up, the thumb out to her left so the palm faces up, the hand open; the right hand
        # relaxed low at her side
        set_arm(P, 'Left', cv(P, 'Left', 0.25, 0.22, -0.94), cv(P, 'Left', 0.92, -0.12, 0.30),
                cv(P, 'Left', 0.0, 1.0, 0.0), curl=None)
        set_arm(P, 'Right', cv(P, 'Right', 0.20, 0.22, -0.95), cv(P, 'Right', 0.55, 0.10, -0.83),
                cv(P, 'Right', 0.6, 0.0, 0.8), curl=30.0)


def item_extent(o):
    """the item's length below and above its grip, along its handle (item Z), in metres"""
    zs = [v.co.z for v in o.data.vertices]
    return (min(zs), max(zs))




def item_matrix(P, name):
    it = RULES[name]
    hold = it['hold']
    if hold in ('R', 'L'):
        side = 'Right' if hold == 'R' else 'Left'
        M = P.held(side, angle=ANGLE.get(name, rk.GRIP_ANGLE)) @ (R_BACK if it.get('string') == 'back' else R_ITEM)
    elif hold == 'palm':
        # the book's back cover on the open palm, pages up (the palm normal), its spine along the hand line
        d, t, n, W = P.hand_axes('Left')
        p = [v.co for v in o_of(name).data.vertices]
        import numpy as np
        A = np.array([v[:] for v in p]); m = A.mean(0); q = A - m
        w_, V = np.linalg.eigh(q.T @ q)
        nn, sp = V[:, 0], V[:, 1]                                   # page normal, spine (the shorter side in the page)
        if nn @ np.array([0, -1, 1]) < 0: nn = -nn                  # the pages' side (as hold_items.py)
        spread = np.cross(nn, sp)
        Rl = Matrix((Vector(sp), Vector(spread), Vector(nn))).transposed()
        Rw = Matrix((d, n.cross(d), n)).transposed()
        Rm = Rw @ Rl.transposed()
        low = Vector((m - nn * (m @ nn) + nn * float((A @ nn).min())).tolist())
        c0 = W + d * 0.105 + n * 0.012                              # on the palm, 3 cm toward the fingers (at 0.075 the cover lay on the wrist)
        M = Rm.to_4x4(); M.translation = c0 - Rm @ low
        return M
    elif hold == 'forearm':
        # the fist closes on the shield's grip bar (owner 2026-12-12: "the hero isn't holding the handle"): the bar
        # (item Z) along the thumb, the hand toward item -X, the palm toward item +Y (the wearer); the forearm then
        # runs along the line size_items.py cleared over the back, through the strap loop
        d, t, n, W = P.hand_axes('Left')
        grip = W + rk.GRIP_D * d + rk.GRIP_N * n
        R = Matrix((-d, n, t)).transposed()
        sc = it.get('scale_' + SEX, 1.0)
        bar = Vector(SIZED[name]['back']['bar']) * sc
        M = R.to_4x4() @ Matrix.Scale(sc, 4)
        M.translation = grip - R @ bar
        return M
    else:
        return None
    if it.get('scale_' + SEX):
        M = M @ Matrix.Scale(it['scale_' + SEX], 4)
    if SLIDE.get(name):
        M = M @ Matrix.Translation((0, 0, -SLIDE[name] / it.get('scale_' + SEX, 1.0)))
    return M


def o_of(name):
    return bpy.data.objects[name]


def load_items(names):
    want = [n for n in names if n not in bpy.data.objects]
    if want:
        with bpy.data.libraries.load(ROOT + "/working/items_sized.blend") as (src, dst):
            dst.objects = [n for n in want if n in src.objects]
        for o in dst.objects:
            bpy.context.scene.collection.objects.link(o)
            o.parent = None
            o.rotation_mode = 'QUATERNION'
    return [bpy.data.objects[n] for n in names]


VIEWS = {'front': (Vector((0, -1, 0.12)), 2.3, Vector((0, 0, 1.0))),
         'side': (Vector((-1, 0, 0.12)), 2.3, Vector((0, 0, 1.0))),
         'left': (Vector((1, 0, 0.12)), 2.3, Vector((0, 0, 1.0))),
         'back': (Vector((0, 1, 0.12)), 2.3, Vector((0, 0, 1.0)))}
STILL_FRAMES = {'Shield_Push_Left': [0, 8, 16, 24, 32, 40, 48, 56], 'Right_Hand_Sword_Slash': [0, 6, 12, 18, 24, 30, 36],
                'Stand_and_Drink': [0, 12, 24, 36], 'Walking': [0, 6, 12, 18], 'Run_03': [0, 5, 10, 14], 'Combat_Stance': [0, 20],
                'Roll_Dodge': [0, 6, 12, 18, 24, 30, 36, 42]}
if opt.get('still_frames'):        # --still_frames=0,6,12: the frames of the stills for every clip
    _sf = [int(x) for x in opt['still_frames'].split(',')]
    for _c in CLIPS:
        STILL_FRAMES[_c] = _sf
summary = {}
BASE = {}
for clip in CLIPS:          # the untouched clip, audited the same way: its own faults
    n = IDLE_SPAN[clip] + 1 if clip in IDLE_SPAN else int(bpy.data.actions[clip].frame_range[1]) + 1
    rig.new_action(clip + '__base', n)
    for f in range(n):
        rig.key(rk.Pose.from_frame(rig, clip, f), f)
    rig.audit(standing=False, solids=()); bb = rig.last_violations
    BASE[clip] = {(b['f'], b['check'], b['side']): b['value'] for b in bb}
    print("GRIP %s base %s: %d faults %s" % (SEX, clip, len(bb), sorted({(b['check'], b['side']) for b in bb})), flush=True)
for cls in CLASSES:
    items = load_items(ITEMS[cls])
    for clip in CLIPS:
        src = bpy.data.actions[clip]
        n = IDLE_SPAN[clip] + 1 if clip in IDLE_SPAN else int(src.frame_range[1]) + 1
        guard = clip == 'Combat_Stance'
        name = '%s__%s' % (clip, cls)
        act = rig.new_action(name, n)
        if FIST_KEYS:
            sk_ = rig.body.data.shape_keys
            if sk_.animation_data is None: sk_.animation_data_create()
            sk_.animation_data.action = bpy.data.actions.new(name + '__fist')
        if opt.get('save'):         # each item gets its own action per clip (the stills keyed one shared action)
            for it in items:
                if it.animation_data is None:
                    it.animation_data_create()
                it.animation_data.action = bpy.data.actions.new('%s__%s' % (it.name, name))
        sol = prev = None
        roll = clip in ROLL_CLIPS
        prevH, prevW = {}, {}
        SLIDE.clear()
        if cls == 'pole' and clip in IDLE_SPAN:       # hand choked up the shaft: the butt just clears the floor
            SLIDE[items[0].name] = float(opt.get('slide', 0.17))
        if cls == 'pole' and not roll and clip not in IDLE_SPAN:
            style = dict(POLE_STYLE['idle' if clip in IDLE_SPAN else 'guard' if guard else 'carry'])
            style['ext'] = item_extent(items[0])
            samples = []
            for fs in sorted({round(n * k / 6) for k in range(6)}):
                Ps = rk.Pose.from_frame(rig, clip, fs); Ps.guard = guard
                Ps.field = body_field(clip, fs)
                samples.append(Ps)
            sol = prev = pole_solve(samples[0], style, samples)
        posed = []
        FV_ = None
        for f in range(n):
            P = rk.Pose.from_frame(rig, clip, f); P.guard = guard; P.idle = clip in IDLE_SPAN
            if roll:
                fld = body_field(clip, f)
                tuck = ROLL_TUCK.get(cls)
                for side, nm in sorted(ROLL_HANDS[cls], key=lambda h: h[0] != tuck):   # the moved arm first
                    o_ = next(i for i in items if i.name == nm)
                    if side == tuck:
                        # the wing height that keeps the item clearest, changing little from the frame before
                        Qs, best = dict(P.Q), None
                        tw0 = abs(P.measure().get('arm_twist_' + side, 0.0))
                        for wi, (wg, fo) in enumerate(WING_SET):
                            P.Q = dict(Qs)
                            roll_tuck(P, side, roll_weight(f, n, b=0), wg, fo)
                            if abs(P.measure().get('arm_twist_' + side, 0.0)) > max(88.0, tw0):
                                continue
                            h_, pen_ = roll_hold(P, side, o_, fld, prevH.get(side))
                            c_ = (9.0 if pen_ is None else pen_) + 0.02 * (wi != prevW.get(side, wi))
                            if best is None or c_ < best[0]:
                                best = (c_, dict(P.Q), h_, pen_, wi)
                        P.Q = best[1]; prevH[side], pen, prevW[side] = best[2], best[3], best[4]
                    else:
                        prevH[side], pen = roll_hold(P, side, o_, fld, prevH.get(side))
                    if RULES[nm]['hold'] in ('R', 'L'):
                        P.fist(side, curl_deg=62.0)
                    if pen is None or pen > 0.05:
                        print("GRIP roll %s f%02d %s: penetration %s" % (cls, f, nm, pen), flush=True)
            elif clip in KEEP_CLIPS:
                shs = [i for i in items if RULES[i.name]['hold'] == 'forearm']
                if shs and opt.get('shield_keep', '1') != '0':
                    if f == 0:
                        SPLAN = shield_plan(clip, n, cls, shs)
                    shield_twist(P, 'Left', SPLAN[f])
                    if opt.get('shield_clear', '0') != '0':
                        shield_clear(P, shs, clip, f)
                FV_ = clip_fist_values(clip, n) if f == 0 else FV_
                if FV_ is not None:
                    P.grip.update(FV_[f])
                for it in items:
                    h_ = RULES[it.name]['hold']
                    if h_ in ('R', 'L'):
                        P.fist('Right' if h_ == 'R' else 'Left', curl_deg=62.0)
            else:
                if cls == 'pole' and clip not in IDLE_SPAN:
                    P.field = body_field(clip, f)
                    prev = pole_refine(P, sol, style, prev)
                pose_class(P, cls, guard, prev)
            posed.append(P)
        outs = posed
        if RETIME and clip not in IDLE_SPAN and not roll:
            outs = retime_clip(clip, cls, posed, n)
        for f in range(n):
            P = outs[f]
            if cls == 'pole' and clip not in IDLE_SPAN and RETIME and getattr(P, 'rt_w', None) is not None:
                SLIDE[items[0].name] = float(opt.get('slide', 0.17)) * (1.0 - P.rt_w)
            rig.key(P, f)
            for it in items:
                M = chop_item_matrix(P, it, clip) or item_matrix(P, it.name)
                if M is not None:
                    rk.key_matrix(it, M, f)
                    if f % 12 == 0 and clip in IDLE_SPAN and cls == 'pole':
                        zs = [(M @ q).z for q in item_points(it, 0.05)]
                        print("GRIP pole %s f%d: item z %.3f..%.3f, grip z %.3f" % (it.name, f, min(zs), max(zs), M.translation.z), flush=True)
            for k in FIST_KEYS:
                kb = rig.body.data.shape_keys.key_blocks[k]
                kb.value = P.grip.get('Left' if k.endswith('L') else 'Right', 0.0)
                kb.keyframe_insert('value', frame=f)
        rig.audit(standing=False, solids=items); bad = rig.last_violations
        # a fault the untouched clip has on the same frame, no worse, is the clip's own (the legs and trunk are
        # not re-posed): reported apart, not counted
        base = BASE[clip]
        own = [b for b in bad if (b['f'], b['check'], b['side']) in base
               and abs(b['value']) <= abs(base[(b['f'], b['check'], b['side'])]) + (0.005 if b['check'] in ('sink', 'reach', 'stretch') else 2.0)]
        if RETIME and clip not in IDLE_SPAN:       # frames moved: the clip's own faults are matched by kind, not by frame
            wk_ = {}
            for (f_, c_, s_), v_ in base.items():
                wk_[(c_, s_)] = max(wk_.get((c_, s_), 0.0), abs(v_))
            own = [b for b in bad if (b['check'] == 'sink' and b['value'] > -0.035) or (b['check'], b['side']) in wk_
                   and abs(b['value']) <= wk_[(b['check'], b['side'])] + (0.005 if b['check'] in ('sink', 'reach', 'stretch') else 2.0)]
        ours = [b for b in bad if b not in own]
        _k = {}
        for b in ours:
            _k.setdefault((b['check'], b['side']), []).append((b['f'], round(float(b['value']), 3)))
        for (c_, s_), lst_ in sorted(_k.items()):
            print("GRIP ours %s %s: %s %s x%d frames %s worst %s" % (cls, clip, c_, s_, len(lst_), [x[0] for x in lst_][:14], max(lst_, key=lambda x: abs(x[1]))), flush=True)
        print("GRIP %s %s %s: %s (the clip's own faults: %d frames %s)" % (
            SEX, cls, clip, "PASS" if not ours else "FAIL %d" % len(ours), len(own),
            sorted({(b['check'], b['side']) for b in own})), flush=True)
        summary['%s/%s' % (cls, clip)] = len(ours)
        if MODE == 'stills':
            d = os.path.join(OUT, '%s_%s_%s' % (SEX, cls, clip))
            rig.sc.render.resolution_percentage = 100
            for o in bpy.data.objects:
                if o.type == 'MESH' and o not in items and o != rig.body:
                    o.hide_render = True
            for o in bpy.data.objects:
                if o.name in RULES:
                    o.hide_render = o not in items
            os.makedirs(d, exist_ok=True)
            if clip in ROLL_CLIPS:          # the roll travels and drops to the floor: the camera follows the hips
                hb = rig.arm.pose.bones[rig.full['Hips']]
                for fr in STILL_FRAMES.get(clip, [0]):
                    rig.sc.frame_set(fr)
                    tgt = rig.arm.matrix_world @ hb.head
                    tgt = Vector((tgt.x, tgt.y, max(0.75, tgt.z)))
                    for vn, (dv, ortho, _) in VIEWS.items():
                        rig.camera(dv, ortho, tgt)
                        rig.sc.render.filepath = os.path.join(d, '%s_%03d.png' % (vn, fr))
                        bpy.ops.render.render(write_still=True)
            else:
                _frs = STILL_FRAMES.get(clip, [0])
                if opt.get('still_step'):       # D0 previews: every k-th frame of the clip, plus the last
                    _frs = sorted(set(range(0, n, int(opt['still_step']))) | {n - 1})
                _vw = [x for x in opt.get('views', ','.join(VIEWS)).split(',') if x]
                rig.render(d, _frs, {k: (v[0], v[1], v[2]) for k, v in VIEWS.items() if k in _vw})
            if opt.get('close'):            # close-ups that follow one hand: --close=Left (the shield grip)
                hb = rig.arm.pose.bones[rig.full[opt['close'] + 'Hand']]
                for fr in STILL_FRAMES.get(clip, [0]):
                    rig.sc.frame_set(fr)
                    tgt = rig.arm.matrix_world @ hb.head
                    for vn, dv in (('cfront', (0, -1, 0.15)), ('cout', ((1 if opt['close'] == 'Left' else -1), 0, 0.15)),
                                   ('cin', ((-1 if opt['close'] == 'Left' else 1), -0.3, 0.3))):
                        rig.camera(Vector(dv), 0.55, tgt)
                        rig.sc.render.filepath = os.path.join(d, '%s_%03d.png' % (vn, fr))
                        bpy.ops.render.render(write_still=True)
    for it in items:
        it.hide_render = True
if opt.get('save'):
    keep_ = {a for a in bpy.data.actions if '__' in a.name and not a.name.endswith('__base')}
    keep_ |= {rig.arm}
    os.makedirs(os.path.dirname(os.path.abspath(opt['save'])), exist_ok=True)
    bpy.data.libraries.write(os.path.abspath(opt['save']), keep_, fake_user=True)
    print("GRIP SAVED %s: %s" % (opt['save'], sorted(a.name for a in keep_ if hasattr(a, 'fcurves') or a.__class__.__name__ == 'Action')), flush=True)
print("GRIP SUMMARY %s %s" % (SEX, json.dumps(summary)))
if RETIME:
    json.dump({k_: {kk_: (v_ if not isinstance(v_, dict) else {a_: round(b_, 4) for a_, b_ in v_.items()}) for kk_, v_ in d_.items()} for k_, d_ in RT_STATS.items()}, open(os.path.join(OUT, 'retime_%s.json' % SEX), 'w'), indent=1)
print("RESULT %s" % ("PASS" if not any(summary.values()) else "FAIL"))
