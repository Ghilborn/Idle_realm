"""Bow shot built from scratch (animation-work 2026-12-19).

  <blender python> tools/blender/anim_rebuild/bow_fire.py -- <female|male> <out dir> [check|sheet]

Archery form (shot cycle): side-on stance, feet a shoulder width apart across the target line; head turned to the target the
whole time. Ready: bow low, arrow nocked, three fingers hooked on the string. Set-up: the bow arm rises to the target line,
the string hand pre-draws. Draw: the string hand travels back along the arrow line with the elbow rising behind it (back
muscles, shoulder blade toward the spine) to the anchor under the jaw (string at the corner of the mouth). Hold and aim: a
long, still hold with a tiny expansion. Release: the fingers relax, the string hand flies back along the jaw to behind the
ear, the bow hand pushes through and the bow tips forward in the relaxed hand (sling). Follow-through hold, then the bow
comes down to ready. 46 frames at 24 fps (1.9 s), played once.
"""
import sys, os, math, time, itertools, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from core import Vector, Matrix, nrm, rk, D
import strict_audit as SA
import bpy

pos, opt = core.args()
SEX, OUT = pos[0], os.path.abspath(pos[1])
MODE = pos[2] if len(pos) > 2 else 'check'
st = core.Setup(SEX, proxy=True)
rig = st.rig
N = 46
S = st.S
TGT = Vector((0, -1, 0))                    # the arrow flies along the hero's facing (sprite direction)
YAW = -78.0                                  # the body is turned to her right: left shoulder toward the target
AZ = rig.RH['LeftFoot'].z
R = rk.Rz(D(YAW))
FEET = {'Left': (R @ Vector((0.17 * S, -0.02 * S, AZ)) + Vector((0, 0, 0)), YAW + 6.0),
        'Right': (R @ Vector((-0.17 * S, 0.03 * S, AZ)), YAW - 4.0)}
for s in FEET:
    FEET[s] = (Vector((FEET[s][0].x, FEET[s][0].y, AZ)), FEET[s][1])

# keys: df draw (0 braced, 1 anchor, >1 after release), el bow line elevation (deg below the target line), push (m, bow hand
# pushed toward the target), tilt (deg bow top toward the target after the release), cant (deg), relx (m string hand travel
# after the release), body
K = {
    0:  dict(rdy=1.00, sw=-24, df=0.0, el=55, push=0.0, tilt=0, cant=40, relx=0.0, lean=3, yaw=24, dip=0.01, hp=10, hyaw=58, rcr=0.0, rcf=0.06, lcr=0.0, lcf=0.06, open=0.0),
    4:  dict(rdy=1.00, sw=-23, df=0.0, el=54, push=0.0, tilt=0, cant=38, relx=0.0, lean=3, yaw=23, dip=0.01, hp=9, hyaw=60, rcr=0.0, rcf=0.06, lcr=0.0, lcf=0.06, open=0.0),
    # set-up: the bow arm rises toward the target while the string hand comes up and hooks the string (no draw yet)
    10: dict(rdy=0.00, sw=-12, df=0.0, el=24, push=0.0, tilt=0, cant=10, relx=0.0, lean=3, yaw=12, dip=0.015, hp=3, hyaw=63, rcr=0.02, rcf=0.08, lcr=-0.02, lcf=0.04, open=0.0),
    # draw: straight back along the arrow line to the jaw, the shoulder blade pulling back, easing into the anchor
    15: dict(rdy=0.00, sw=-3, df=0.62, el=3, push=0.0, tilt=0, cant=5, relx=0.0, lean=3, yaw=8, dip=0.015, hp=1, hyaw=65, rcr=0.03, rcf=-0.04, lcr=-0.03, lcf=0.01, open=0.0),
    19: dict(rdy=0.00, sw=0, df=1.0, el=0, push=0.0, tilt=0, cant=4, relx=0.0, lean=3, yaw=6, dip=0.015, hp=0, hyaw=66, rcr=-0.03, rcf=-0.10, lcr=-0.04, lcf=0.0, open=0.0),
    25: dict(rdy=0.00, sw=0.2, df=1.018, el=0.3, push=0.002, tilt=0, cant=4, relx=0.0, lean=3.2, yaw=6, dip=0.016, hp=0, hyaw=66, rcr=-0.03, rcf=-0.11, lcr=-0.04, lcf=0.0, open=0.0),
    30: dict(rdy=0.00, sw=0, df=1.035, el=0, push=0.0, tilt=0, cant=4, relx=0.0, lean=3, yaw=6, dip=0.015, hp=0, hyaw=66, rcr=-0.03, rcf=-0.12, lcr=-0.04, lcf=0.0, open=0.0),
    # release: the string hand snaps back along the jaw past the ear, the bow hand pushes through and the bow tips forward
    31: dict(rdy=0.00, sw=0, df=1.015, el=-0.7, push=0.03, tilt=6, cant=4, relx=0.12, lean=2.5, yaw=5.5, dip=0.015, hp=0, hyaw=66, rcr=0.03, rcf=-0.15, lcr=-0.04, lcf=0.0, open=1.0),
    33: dict(rdy=0.00, sw=0, df=1.015, el=-1.5, push=0.04, tilt=14, cant=4, relx=0.17, lean=2, yaw=5, dip=0.015, hp=0, hyaw=66, rcr=0.05, rcf=-0.16, lcr=-0.04, lcf=0.0, open=1.0),
    36: dict(rdy=0.00, sw=0, df=1.015, el=-2.5, push=0.035, tilt=22, cant=4, relx=0.19, lean=2, yaw=5, dip=0.015, hp=0, hyaw=66, rcr=0.05, rcf=-0.16, lcr=-0.04, lcf=0.0, open=1.0),
    38: dict(rdy=0.05, sw=-3, df=0.9, el=4, push=0.02, tilt=22, cant=8, relx=0.12, lean=2, yaw=7, dip=0.014, hp=1, hyaw=65, rcr=0.04, rcf=-0.10, lcr=-0.03, lcf=0.01, open=0.8),
    41: dict(rdy=0.35, sw=-18, df=0.2, el=22, push=0.0, tilt=12, cant=22, relx=0.0, lean=2, yaw=16, dip=0.012, hp=5, hyaw=62, rcr=0.02, rcf=0.03, lcr=0.0, lcf=0.04, open=0.4),
    43: dict(rdy=0.88, sw=-22, df=0.03, el=48, push=0.0, tilt=3, cant=34, relx=0.0, lean=2.8, yaw=22, dip=0.011, hp=8.5, hyaw=60, rcr=0.0, rcf=0.06, lcr=0.0, lcf=0.06, open=0.1),
    45: dict(rdy=1.00, sw=-23, df=0.0, el=54, push=0.0, tilt=0, cant=38, relx=0.0, lean=3, yaw=23, dip=0.01, hp=9, hyaw=60, rcr=0.0, rcf=0.06, lcr=0.0, lcf=0.06, open=0.0),
}
FLAGS = {4: 'hold', 10: 'hold', 19: 'hold', 30: 'hold', 36: 'hold', 45: 'hold'}
T = core.Track(K, N, FLAGS, cyclic=False)
RELEASE = 31                                 # first frame after the string is loosed


def body(kk):
    P = rig.pose()
    P.torso(lean=kk['lean'], yaw=kk['yaw'], hip_shift=(0, 0, -kk['dip']), head_pitch=kk['hp'], head_yaw=kk['hyaw'])
    P.clavicle('Right', raise_=kk['rcr'], forward=kk['rcf'])
    P.clavicle('Left', raise_=kk['lcr'], forward=kk['lcf'])
    core.rotate_pose(P, YAW)
    for s in rk.SIDES:
        P.leg(s, FEET[s][0], FEET[s][1])
    return P


def anchor(P):
    """the anchor: under the right side of the jaw, at the corner of the mouth"""
    Qh = P.q('Head')
    return P.pos('Head') + Qh @ Vector((-0.105 * S, -0.100 * S, -0.014 * S))


# ---- full-draw geometry from the full-draw key: arrow line through the anchor along the target, bow hand on it at a nearly
#      straight bow arm (93 % reach)
kk = T.all(19); P = body(kk)
A = anchor(P)
for _ in range(10):                          # the anchor sits on the jaw, not in it
    if st.proxy.sd(P, A) > 0.08 * S:
        break
    A = A + nrm(P.q('Head') @ Vector((-1, 0, 0))) * 0.01
SL = P.pos('LeftArm')
L = st.arm_len['Left'] * 0.93
# B = A + TGT * t with |B - SL| = L (the grip sits ~4 cm below the arrow line: arrow on the hand)
A_g = A - Vector((0, 0, 0.04 * S))
dv = A_g - SL
bq = dv.dot(TGT); cq = dv.dot(dv) - L * L
t = -bq + math.sqrt(max(bq * bq - cq, 0.0))
B_full = A_g + TGT * t
DRAW = (B_full + Vector((0, 0, 0.04 * S)) - A).length - 0.0       # nock (anchor) to the arrow rest
Qh_ = P.q('Head'); print('BOW head fwd', tuple(round(v,3) for v in Qh_ @ Vector((0,-1,0))), 'head pos', tuple(round(v,3) for v in P.pos('Head')), 'chest fwd', tuple(round(v,3) for v in P.q('Spine2') @ Vector((0,-1,0))))
print('BOW anchor %s grip %s draw length %.3f' % (tuple(round(v, 3) for v in A), tuple(round(v, 3) for v in B_full), DRAW))
SHOULDER_DIR = nrm(B_full - SL)
ARROW_LEN = DRAW + 0.10 * S


HANG_F, HANG_L = 0.10, 0.16                  # the lowered bow arm: hangs close by her LEFT side, a little forward (owner)
READY_REACH = 0.96                           # ready: wrist this far from the shoulder (arm lengths): a relaxed, slight bend
READY_TILT = 44.0                            # ready: the bow leans top-forward by this (deg from vertical), lower limb back
                                             # beside the leg (owner drawing 2026-12-19)


def frame_pose(f, bow_adj=None, str_adj=None, bow_only=False):
    """bow_adj (forward, left, up (m), extra cant, extra top-forward pitch (deg)); str_adj (forward, right, up (m) of the
    free string hand, elbow swivel (deg), right clavicle forward): the corrections solve() finds for the transition frames"""
    kk = T.all(f)
    if str_adj is not None:
        kk['rcf'] = kk['rcf'] + str_adj[4]
        kk['rcr'] = kk['rcr'] + str_adj[5]
    P = body(kk)
    SL = P.pos('LeftArm')
    side = nrm(TGT.cross(Vector((0, 0, 1))))           # horizontal, perpendicular to the target line
    Rel = Matrix.Rotation(D(kk['sw']), 3, Vector((0, 0, 1))) @ Matrix.Rotation(D(-kk['el']), 3, side)   # lowered by el, swung by sw
    d_sh = Rel @ SHOULDER_DIR
    B = SL + d_sh * (L + kk['push'])
    Tb = Rel @ TGT                                      # the bow's forward
    cf_ = nrm(P.q('Spine1') @ Vector((0, -1, 0))); lf_ = nrm(P.q('Spine1') @ Vector((1, 0, 0)))
    w_r = kk['rdy'] ** 2 * (3 - 2 * kk['rdy'])
    reach_max = st.arm_len['Left'] * (0.95 * (1.0 - w_r) + READY_REACH * w_r) + rk.GRIP_D * w_r
    if kk['rdy'] > 0:                                   # ready: the bow arm hangs relaxed by her LEFT side
        hang_d = nrm(Vector((0, 0, -1.0)) + cf_ * HANG_F + lf_ * HANG_L)
        r_ = kk['rdy']          # the arm swings on an arc about the shoulder (no chord): up and down past her left side
        d_up = nrm(B - SL)
        d_now = Matrix.Rotation(d_up.angle(hang_d) * r_, 3, nrm(d_up.cross(hang_d))) @ d_up
        B = SL + d_now * min((B - SL).length * (1.0 - r_) + reach_max * r_, reach_max)
    up = Rel @ Vector((0, 0, 1))
    cant = kk['cant'] + (bow_adj[3] if bow_adj is not None else 0.0)
    pitch = kk['tilt'] + (bow_adj[4] if bow_adj is not None else 0.0)
    up = Matrix.Rotation(D(-cant), 3, Tb) @ up                     # top limb canted to her right a little
    up = Matrix.Rotation(D(pitch), 3, Tb.cross(up)) @ up   # after the release the top tips toward the target
    Zb = nrm(up); Xb = nrm(-Tb - Zb * (-Tb).dot(Zb)); Yb = Zb.cross(Xb)
    Rb = Matrix((Xb, Yb, Zb)).transposed()
    if w_r > 0:      # ready (owner drawing): the bow leans top-forward by the ribs, the lower limb down and back past the leg,
        # in the plane of her side; the arrow points forward-down at the ground
        Zr = nrm(Vector((0, 0, 1)) * math.cos(D(READY_TILT)) + cf_ * math.sin(D(READY_TILT)))
        Tr = nrm(cf_ - Zr * cf_.dot(Zr))
        ur = Matrix.Rotation(D(-(bow_adj[3] if bow_adj is not None else 0.0)), 3, Tr) @ Zr
        ur = Matrix.Rotation(D(bow_adj[4] if bow_adj is not None else 0.0), 3, Tr.cross(ur)) @ ur
        Zr = nrm(ur); Xr = nrm(-Tr - Zr * (-Tr).dot(Zr)); Yr = Zr.cross(Xr)
        Rr = Matrix((Xr, Yr, Zr)).transposed()
        Rb = Rb.to_quaternion().slerp(Rr.to_quaternion(), w_r).to_matrix()
        Xb, Zb = Rb.col[0].copy(), Rb.col[2].copy(); Tb = -Xb
    Mb = Rb.to_4x4(); Mb.translation = B
    Mb = core.bow_clear(st, P, Mb, nrm(cf_.lerp(lf_, kk['rdy']) + lf_ * 0.6), thr=0.085 * (1.0 - w_r) + 0.035 * w_r)   # both limbs clear of the legs and trunk
    if bow_adj is not None:
        B = Mb.translation + (cf_ * bow_adj[0] + lf_ * bow_adj[1] + Vector((0, 0, bow_adj[2]))) * S
        if (B - SL).length > reach_max:
            B = SL + nrm(B - SL) * reach_max
        Mb = Mb.copy(); Mb.translation = B
    B = Mb.translation.copy()
    # bow hand: thumb up the riser, hand line toward the target, palm forward/right into the grip
    right = nrm(Zb.cross(Tb))
    # the bow hand leads with a straight wrist: hand line = forearm, thumb up the riser (two passes converge)
    d = nrm(B - SL); pole_L = nrm(right + Vector((0, 0, -0.5)))
    pole_L = nrm(pole_L.lerp(nrm(-cf_ + lf_ * 0.25 + Vector((0, 0, -0.1))), w_r))   # ready: the elbow relaxed, pointing back
    for _ in range(3):
        t = nrm(Zb - d * Zb.dot(d)); n = d.cross(t)
        W = B - rk.GRIP_D * d - rk.GRIP_N * n
        core.arm_clear_pole(st, P, 'Left', W, pole_L, span=60, margin=(0.035 if SEX == 'male' else 0.012))
        fdL = nrm(P.pos('LeftHand') - P.pos('LeftForeArm'))
        d = nrm(fdL + (Tb - fdL) * 0.15)
    t = nrm(Zb - d * Zb.dot(d))
    P.hand('Left', d, t)
    P.fist('Left', 75, 65)
    # the string: nock point
    nock_rest = Mb @ Vector(core.BOW_NOCK)
    A = anchor(P)
    side_h = nrm(P.q('Head') @ Vector((-1, 0, 0)))
    for _ in range(10):                      # on the jaw, not in it
        if st.proxy.sd(P, A) > 0.08 * S:
            break
        A = A + side_h * 0.01
    if f < RELEASE:          # push-pull: the full-draw nock point travels with the bow, so the hand only reaches the
        df = kk['df']        # anchor once the bow arm is out
        full = Mb @ Vector((0, 0, 0.04 * S)) - Tb * DRAW
        nock = nock_rest.lerp(full, min(df, 1.0)) + (full - nock_rest) * max(0.0, df - 1.0)
    else:
        nock = nock_rest
    if bow_only:
        w_ = kk['rdy'] ** 2 * (3 - 2 * kk['rdy'])
        return P, Mb, (nock_rest.lerp(nock, 1.0 - w_) if f < RELEASE else nock), A
    # string hand: fingers hooked on the nock (index above the arrow), palm to the face, back of the hand outward
    arrow_dir = nrm(Mb @ Vector((0, 0, 0.04 * S)) - nock) if f < RELEASE else Tb
    SR = P.pos('RightArm')
    dfc = min(kk['df'], 1.0) if f < RELEASE else 1.0
    E_nat = SR + Vector((0, 0, -0.85 * st.rig.L['Right'][0])) + nrm(nock - SR) * 0.08
    d_ready = nrm(nock - E_nat)
    dR = nrm(d_ready.lerp(arrow_dir, dfc ** 0.6))
    mid = P.pos('Spine2'); mid = Vector((mid.x, mid.y, nock.z))
    face = nrm((P.pos('Head') if dfc > 0.5 else mid).lerp(P.pos('Head'), dfc) - nock); nR = nrm(face - dR * face.dot(dR))
    tR = nrm(nR.cross(dR) * -1) if False else nrm(dR.cross(nR))     # t from n = t x d
    tR = nrm(nR.cross(dR)) * -1
    if (tR.cross(dR) - nR).length > 0.1:
        tR = -tR
    hook = nock if f < RELEASE else A + nrm(A - Mb.translation) * kk['relx'] + Vector((0, 0, -0.01))
    if f >= RELEASE:     # after the release the hand slides back along the jaw/neck, then returns to the string
        outw = nrm(Tb.cross(Vector((0, 0, 1))))          # away from the face, to her right
        rel_p = A + (-Tb) * kk['relx'] + outw * (0.03 * S + kk['relx'] * 0.45) - Vector((0, 0, 0.02 * S)) * (kk['relx'] / 0.09)
        hook = nock_rest.lerp(rel_p, min(1.0, kk['df']))
    r_ = kk['rdy']
    if r_ > 0:     # at ready the string hand hangs relaxed by her right thigh; it comes up to the string in the set-up
        w_ = r_ * r_ * (3 - 2 * r_)
        cf2 = nrm(P.q('Spine2') @ Vector((0, -1, 0)))
        rf2 = nrm(P.q('Spine2') @ Vector((-1, 0, 0)))
        # the arm hangs straight down, a slight elbow bend (fingertips by the thigh, not a hand on the hip)
        hang = SR + Vector((0, 0, -(0.95 * st.arm_len['Right'] + 0.085 * S))) + cf2 * 0.05 * S + rf2 * 0.04 * S
        for _ in range(15):                  # beside the thigh, not in it
            if st.proxy.sd(P, hang) > (0.10 + (0.02 if SEX == 'male' else 0.0)) * S:
                break
            hang = hang + rf2 * 0.01 * S
        hook = hook.lerp(hang, w_) + cf2 * 0.22 * S * 4.0 * w_ * (1.0 - w_)     # an arc out in front on the way to the string
        for _ in range(15):
            if st.proxy.sd(P, hook) > 0.075 * S:
                break
            hook = hook + (cf2 + rf2 * 0.5) * 0.01 * S
        dR = nrm(dR.lerp(Vector((0, 0, -1)), w_))
        nR = nrm(nR.lerp(-rf2, w_))                  # palm in toward the thigh
        nR = nrm(nR - dR * nR.dot(dR))
        if f < RELEASE:          # the string only comes back once the fingers are on it
            nock = nock_rest.lerp(nock, 1.0 - w_)
    if str_adj is not None:      # offsets only while the hand is off the string
        free = min(1.0, 2.0 * r_)
        cf3 = nrm(P.q('Spine2') @ Vector((0, -1, 0))); rf3 = nrm(P.q('Spine2') @ Vector((-1, 0, 0)))
        hook = hook + (cf3 * str_adj[0] + rf3 * str_adj[1] + Vector((0, 0, str_adj[2]))) * S * free
    WR = hook - dR * 0.085 * S - nR * 0.01
    # forearm in line with the arrow at full draw (elbow behind it), elbow out-down at ready
    SR = P.pos('RightArm')
    df = min(kk['df'], 1.0)
    E_line = WR - st.rig.L['Right'][1] * dR
    pole_line = E_line - SR
    chest_f = nrm(P.q('Spine2') @ Vector((0, -1, 0))); right_f = nrm(P.q('Spine2') @ Vector((-1, 0, 0)))
    pole_low = chest_f * -0.10 + right_f * 1.0 + Vector((0, 0, -0.75))     # elbow relaxed down and out to her side, never up
    w_h = kk['rdy'] ** 2 * (3 - 2 * kk['rdy'])
    pole_low = pole_low.lerp(chest_f * -1.0 + right_f * 0.35 + Vector((0, 0, -0.2)), w_h)   # arm hanging: the elbow points back
    pole = pole_low.lerp(pole_line, df ** 1.6)     # elbow stays low until the hand nears the face
    core.arm_clear_pole(st, P, 'Right', WR, pole, margin=0.03 * (2.0 if SEX == 'male' else 1.0), up_cost=0.3 * (1.0 - df))
    if df < 0.3 and kk['rdy'] < 0.5:     # set-up: the elbow stays down and out unless that puts the arm in the body
        P.arm('Right', WR, pole_low)
        if st.proxy.arm_clear(P, 'Right') < 0.01:
            core.arm_clear_pole(st, P, 'Right', WR, pole, margin=0.03 * (2.0 if SEX == 'male' else 1.0), up_cost=0.3 * (1.0 - df))
    if str_adj is not None and str_adj[3]:     # swivel the elbow about the shoulder-wrist line
        SR = P.pos('RightArm')
        ax = nrm(WR - SR); E = P.pos('RightForeArm') - SR
        P.arm('Right', WR, Matrix.Rotation(D(str_adj[3]), 3, ax) @ (E - ax * E.dot(ax)))
    fdR = nrm(P.pos('RightHand') - P.pos('RightForeArm'))
    dR2 = nrm(fdR + (dR - fdR) * 0.35)
    nR2 = nrm(nR - dR2 * nR.dot(dR2)); tR2 = nrm(dR2.cross(nR2))
    if (tR2.cross(dR2) - nR2).length > 0.1:
        tR2 = -tR2
    P.hand('Right', dR2, tR2)
    if kk['open'] > 0.5:
        P.fist('Right', open_deg=12)
    else:
        P.fist('Right', 48, 40)
    return P, Mb, nock, A


bow = core.bow_no_string()
s_top = core.rod('string_top', 0.0016, (0.9, 0.88, 0.8, 1))
s_bot = core.rod('string_bot', 0.0016, (0.9, 0.88, 0.8, 1))
arrow = core.make_arrow(ARROW_LEN)
# ---- the transition frames (bow on its way up / down): per-frame candidates checked against the body, then the cheapest smooth
#      path over the frames (dynamic programming; frames outside SOLVE_SPANS keep the designed pose)
SOLVE_SPANS = ((1, 14), (37, 44))
_vg = {g.index: g.name.split(':')[-1] for g in rig.body.vertex_groups}


def _cluster(pts, h):
    a = np.array([tuple(p) for p in pts])
    _, i = np.unique(np.floor(a / h).astype(int), axis=0, return_index=True)
    return a[i]


def _skin(match, h=0.022):
    by = {}
    for v in rig.body.data.vertices:
        if v.groups:
            n = _vg[max(v.groups, key=lambda g: g.weight).group]
            if match(n):
                by.setdefault(n, []).append(v.co)
    out = {}
    for n, l in by.items():
        key = n if n in rig.RH else ('RightHand' if n.startswith('Right') else 'LeftHand')
        out.setdefault(key, []).extend(l)
    return {n: _cluster(l, h) for n, l in out.items()}


ARM_PTS = {s: _skin(lambda n, s=s: n.startswith(s) and ('Arm' in n or 'Hand' in n) and 'Shoulder' not in n) for s in rk.SIDES}


def sd_many(P, pts):
    """vectorised proxy signed distance of world points (n x 3)"""
    best = np.full(len(pts), 0.2)
    for bone, lo, n, arr, ctr, rad in st.proxy.parts:
        Q = np.array(P.q(bone)); pb = np.array(P.pos(bone))
        loc = (pts - pb) @ Q + np.array(rig.RH[bone])
        ix = np.rint((loc - lo) / 0.01).astype(int)
        ok = np.all((ix >= 0) & (ix < n), axis=1)
        v = np.full(len(pts), 0.2)
        v[ok] = arr[ix[ok, 0], ix[ok, 1], ix[ok, 2]]
        best = np.minimum(best, v)
    return best


def arm_sd(P, side):
    """the arm's skin (carried rigidly by its bones), without the shoulder end"""
    sh = np.array(P.pos(side + 'Arm'))
    out = []
    for b, v in ARM_PTS[side].items():
        w = (v - np.array(rig.RH[b])) @ np.array(P.q(b)).T + np.array(P.pos(b))
        if b == side + 'Arm':
            w = w[np.linalg.norm(w - sh, axis=1) > SA.SHOULDER_SKIP]
        out.append(w)
    return sd_many(P, np.vstack(out))


def pen(sd, hard=0.004, soft=0.015):
    """cost of body distances: inside (or nearly) is very dear, close is mildly dear"""
    h = np.maximum(0.0, hard - sd); g = np.maximum(0.0, soft - sd)
    return 4000.0 * h.max() + 40000.0 * float(np.sum(h ** 2)) + 200.0 * g.max()


def elbow_cost(P, side):
    Sh, E, W = P.pos(side + 'Arm'), P.pos(side + 'ForeArm'), P.pos(side + 'Hand')
    c = 0.0
    u, l = nrm(E - Sh), nrm(W - E)
    if W.z < Sh.z and math.degrees(u.angle(l)) > 11.0:
        d = rk.elbow_drop(Sh, E, W)
        if d is not None:
            c += 6000.0 * max(0.0, 0.028 - d)
    return c + 2000.0 * max(0.0, P.reach[side])


def seg_pts(a, b, n=14):
    return np.array([tuple(a.lerp(b, i / (n - 1))) for i in range(n)])


def bow_cost(f, x):
    P, Mb, nock, A = frame_pose(f, x, None, bow_only=True)
    M = np.array(Mb)
    pts = BOW_PTS @ M[:3, :3].T + M[:3, 3]
    c = pen(sd_many(P, pts), 0.008, 0.02)
    if T.get(f, 'rdy') > 0.3:            # the string too
        s_ = np.vstack((seg_pts(Mb @ Vector(core.BOW_TIP), nock), seg_pts(nock, Mb @ Vector((core.BOW_TIP[0], 0, -core.BOW_TIP[2])))))
        c += 0.5 * pen(sd_many(P, s_), 0.0, 0.01)
    c += pen(arm_sd(P, 'Left')) + elbow_cost(P, 'Left')
    c += 0.1 * min(1.0, pts[:, 2].min() + 10) * 0 + 4000.0 * max(0.0, 0.03 - pts[:, 2].min())        # off the floor
    c += 60 * (x[0] ** 2 + x[2] ** 2) * 10 + 30 * x[1] ** 2 * 10 + 0.0008 * (x[3] ** 2 + x[4] ** 2)
    if 9 <= f <= 11 and c < 30:          # the string hand is on the bow here: the bow must also leave its arm room
        c += min(str_cost(f, x, np.array(v))[0] for v in ((0, 0, 0, 30, 0.15, 0.10), (0, 0, 0, 30, 0.21, 0.15), (0, 0, 0, 20, 0.15, 0.15)))
    return c


def str_cost(f, bx, x):
    P, Mb, nock, A = frame_pose(f, bx, x)
    c = pen(arm_sd(P, 'Right')) + elbow_cost(P, 'Right') + elbow_cost(P, 'Left') * 0
    at = rk.twist_deg(P.q('RightShoulder').transposed() @ P.q('RightArm'), rig.DIR0['RightArm'])
    c += 40.0 * max(0.0, abs(at) - 80.0)       # the audit's arm-twist limit is 95: keep a margin
    s_ = np.array([tuple(P.pos('RightHand'))])
    c += pen(sd_many(P, s_), 0.05, 0.06)
    if bx is not None or True:           # the arms stay apart
        d = core.seg_seg(P.pos('RightForeArm'), P.pos('RightHand'), P.pos('LeftForeArm'), P.pos('LeftHand'))
        c += 3000.0 * max(0.0, 0.07 - d)
    c += 600 * (x[0] ** 2 + x[1] ** 2 + x[2] ** 2) + 0.0006 * x[3] ** 2 + 200 * (x[4] ** 2 + x[5] ** 2)
    return c, np.r_[np.array(P.pos('RightForeArm')), np.array(P.pos('RightHand'))]


def dp(cands, frames, unary, trans, fixed_lo, fixed_hi):
    """cheapest path: unary[i][a], trans(i, A, B) -> matrix |A| x |B| between frame i-1 and i; ends tied to fixed candidates"""
    acc = unary[0] + trans(0, fixed_lo, None)[0]
    back = []
    for i in range(1, len(frames)):
        M = acc[:, None] + trans(i, i - 1, i)
        back.append(M.argmin(axis=0))
        acc = M.min(axis=0) + unary[i]
    acc = acc + trans(len(frames), None, fixed_hi)[:, 0]
    k = int(acc.argmin())
    path = [k]
    for b in reversed(back):
        k = int(b[k]); path.append(k)
    return path[::-1]


def solve():
    t0 = time.time()
    bc = np.array(list(itertools.product((-0.04, 0, 0.04, 0.08, 0.13), (-0.05, 0, 0.05, 0.10, 0.16), (-0.04, 0, 0.05, 0.11),
                                         (-24, -12, 0, 12, 24), (-20, 0, 20))), float)
    zero_b = np.zeros((1, 5))
    W_b = np.array([0.05, 0.05, 0.05, 14.0, 14.0])
    cache = os.path.join(OUT, '%s_bow_adj.json' % SEX)
    if os.path.exists(cache):            # iteration: delete the file to search the bow path again
        BOW_ADJ.update({int(k): tuple(v) for k, v in json.load(open(cache)).items()})
        print('SOLVE bow path from', cache)
    for lo, hi in (() if BOW_ADJ else SOLVE_SPANS):
        frames = list(range(lo, hi + 1))
        un = []
        for f in frames:
            u = np.array([bow_cost(f, x) for x in bc])
            un.append(u)
            print('SOLVE bow f%02d zero %.1f best %.1f %s (%.0f s)' % (f, bow_cost(f, zero_b[0]), u.min(), bc[u.argmin()], time.time() - t0), flush=True)
        # keep the most promising candidates per frame for the path
        keep = [np.argsort(u)[:700] for u in un]
        K = [bc[k] / W_b for k in keep]
        U = [u[k] for u, k in zip(un, keep)]

        def trans(i, a, b):
            A_ = zero_b / W_b if (i == 0) else K[i - 1]
            B_ = zero_b / W_b if (i == len(frames)) else K[i]
            d2 = (A_ ** 2).sum(1)[:, None] + (B_ ** 2).sum(1)[None, :] - 2 * A_ @ B_.T
            return 6.0 * np.maximum(d2, 0)
        path = dp(K, frames, U, trans, 0, 0)
        for f, k, j in zip(frames, keep, path):
            BOW_ADJ[f] = tuple(bc[k[j]])
        print('SOLVE bow path', {f: tuple(round(float(v), 2) for v in BOW_ADJ[f]) for f in frames}, flush=True)
    os.makedirs(OUT, exist_ok=True)
    json.dump(BOW_ADJ, open(cache, 'w'))
    BOW_ADJ[0], BOW_ADJ[45] = BOW_ADJ[1], BOW_ADJ[44]      # the held ends: the same bow as their neighbours
    # free hand (off the string): offsets too; on the string only the elbow and the collar bone can move
    swiv = tuple(range(-70, 71, 10))
    sc_on = np.array(list(itertools.product((0.0,), (0.0,), (0.0,), swiv, (0.0, 0.05, 0.10, 0.15, 0.21), (-0.04, 0.0, 0.05, 0.10, 0.15))), float)
    sc_off = np.array(list(itertools.product((-0.05, 0, 0.06, 0.13), (-0.04, 0, 0.06, 0.12), (-0.06, 0, 0.06),
                                             (-60, -40, -20, 0, 20, 40, 60), (0.0, 0.08, 0.15), (0.0,))), float)
    W_s = np.array([0.06, 0.06, 0.06, 25.0, 0.08, 0.08])
    for lo, hi in SOLVE_SPANS:
        frames = list(range(lo, hi + 1))
        ends = []
        for f in (lo - 1, hi + 1):
            P = frame_pose(f, BOW_ADJ.get(f), None)[0]
            ends.append(np.r_[np.array(P.pos('RightForeArm')), np.array(P.pos('RightHand'))])
        un, pos_, keep, cands = [], [], [], []
        for f in frames:
            sc = sc_off if T.get(f, 'rdy') > 0.15 else sc_on
            cands.append(sc)
            r = [str_cost(f, BOW_ADJ.get(f), x) for x in sc]
            u = np.array([c for c, _ in r])
            k = np.argsort(u)[:500]
            keep.append(k); un.append(u[k]); pos_.append(np.array([r[i][1] for i in k]))
            print('SOLVE str f%02d zero %.1f best %.1f %s (%.0f s)' % (f, str_cost(f, BOW_ADJ.get(f), np.zeros(6))[0], u.min(), sc[u.argmin()], time.time() - t0), flush=True)

        def trans(i, a, b):
            A_ = ends[0][None, :] if i == 0 else pos_[i - 1]
            B_ = ends[1][None, :] if i == len(frames) else pos_[i]
            d2 = (A_ ** 2).sum(1)[:, None] + (B_ ** 2).sum(1)[None, :] - 2 * A_ @ B_.T
            PA = np.zeros((1, 6)) if i == 0 else cands[i - 1][keep[i - 1]] / W_s
            PB = np.zeros((1, 6)) if i == len(frames) else cands[i][keep[i]] / W_s
            q2 = (PA ** 2).sum(1)[:, None] + (PB ** 2).sum(1)[None, :] - 2 * PA @ PB.T
            return 500.0 * np.maximum(d2, 0) + 1.5 * np.maximum(q2, 0)
        path = dp(None, frames, un, trans, 0, 0)
        for f, k, j, sc in zip(frames, keep, path, cands):
            STR_ADJ[f] = tuple(sc[k[j]])
        if lo == 1:
            STR_ADJ[0] = STR_ADJ[1]
        if hi == 44:
            STR_ADJ[45] = STR_ADJ[44]
        print('SOLVE str path', {f: tuple(round(float(v), 2) for v in STR_ADJ[f]) for f in frames}, flush=True)


BOW_ADJ, STR_ADJ = {}, {}
BOW_PTS = _cluster([v.co for v in bow.data.vertices], 0.025)
solve()

rig.new_action('bow_fire', N)
PROPS = {'bow': [], 'string_top': [], 'string_bot': [], 'arrow': []}
STR = []
for f in range(N):
    P, Mb, nock, A = frame_pose(f, BOW_ADJ.get(f), STR_ADJ.get(f))
    rig.key(P, f)
    rk.key_matrix(bow, Mb, f)
    top, bot = Mb @ Vector(core.BOW_TIP), Mb @ Vector((core.BOW_TIP[0], 0, -core.BOW_TIP[2]))
    # string vibration after the release (3 frames)
    if RELEASE <= f < RELEASE + 3:
        nock = nock + (Mb.to_3x3() @ Vector((1, 0, 0))) * (0.02 * S * (-1) ** (f - RELEASE)) * (1 - (f - RELEASE) / 3)
    Mt, Mbt = core.seg_matrix(top, nock), core.seg_matrix(nock, bot)
    rk.key_matrix(s_top, Mt, f); rk.key_matrix(s_bot, Mbt, f)
    rest = Mb @ Vector((0, 0, 0.04 * S))
    if f < RELEASE:
        Ma = core.seg_matrix(nock, nock + nrm(rest - nock) * ARROW_LEN); Ma = Matrix.LocRotScale(Ma.to_translation(), Ma.to_quaternion(), Vector((1, 1, 1)))
    elif f < RELEASE + 2:
        fl = (f - RELEASE + 1) * 1.4
        Ma = Matrix.LocRotScale(rest + TGT * fl, Vector((0, 0, 1)).rotation_difference(TGT), Vector((1, 1, 1)))
    elif False:          # (no second arrow: the next shot nocks its own)
        Ma = core.seg_matrix(nock, nock + nrm(rest - nock) * ARROW_LEN); Ma = Matrix.LocRotScale(Ma.to_translation(), Ma.to_quaternion(), Vector((1, 1, 1)))
    else:
        Ma = Matrix.LocRotScale(Vector((0, 0, -5)), Matrix.Identity(3).to_quaternion(), Vector((1e-3, 1e-3, 1e-3)))
    rk.key_matrix(arrow, Ma, f)
    for k, M in (('bow', Mb), ('string_top', Mt), ('string_bot', Mbt), ('arrow', Ma)):
        PROPS[k].append(M.copy())
    STR.append([list(top), list(nock), list(bot)])
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); rk.material(bpy.context.object, (0.25, 0.24, 0.22, 1))
summ = core.save_clip(st, 'bow_fire', OUT, N, PROPS, extra={'string': STR, 'arrow_len': ARROW_LEN, 'release': RELEASE},
                      planted={s: FEET[s][0] for s in rk.SIDES}, standing=True, solids=[bow], strict_item=bow)
if MODE == 'sheet':
    core.render_sheet(st, os.path.join(OUT, '%s_bow_fire_sheet.png' % SEX), [0, 4, 8, 11, 15, 19, 25, 30, 31, 32, 34, 36, 40, 45], core.views('bow'))
