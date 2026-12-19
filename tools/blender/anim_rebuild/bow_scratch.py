"""Bow shot built from scratch (animation-work 2026-12-19).

  <blender python> tools/blender/anim_rebuild/bow_scratch.py -- <female|male> <out dir> [check|sheet]

Archery form (shot cycle): side-on stance, feet a shoulder width apart across the target line; head turned to the target the
whole time. Ready: bow low, arrow nocked, three fingers hooked on the string. Set-up: the bow arm rises to the target line,
the string hand pre-draws. Draw: the string hand travels back along the arrow line with the elbow rising behind it (back
muscles, shoulder blade toward the spine) to the anchor under the jaw (string at the corner of the mouth). Hold and aim: a
long, still hold with a tiny expansion. Release: the fingers relax, the string hand flies back along the jaw to behind the
ear, the bow hand pushes through and the bow tips forward in the relaxed hand (sling). Follow-through hold, then the bow
comes down to ready. 46 frames at 24 fps (1.9 s), played once.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from core import Vector, Matrix, nrm, rk, D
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


def frame_pose(f):
    kk = T.all(f)
    P = body(kk)
    SL = P.pos('LeftArm')
    side = nrm(TGT.cross(Vector((0, 0, 1))))           # horizontal, perpendicular to the target line
    Rel = Matrix.Rotation(D(kk['sw']), 3, Vector((0, 0, 1))) @ Matrix.Rotation(D(-kk['el']), 3, side)   # lowered by el, swung by sw
    d_sh = Rel @ SHOULDER_DIR
    B = SL + d_sh * (L + kk['push'])
    Tb = Rel @ TGT                                      # the bow's forward
    if kk['rdy'] > 0:                                   # ready: the nock sits in front of the belly, the bow across the body
        chest_f = nrm(P.q('Spine1') @ Vector((0, -1, 0)))
        left_f = nrm(P.q('Spine1') @ Vector((1, 0, 0)))
        N_r = P.pos('Spine') + chest_f * 0.44 * S - left_f * 0.04 * S + Vector((0, 0, -0.08 * S))   # nock low, in front of the navel
        B_r = SL + nrm(Vector((0, 0, -1.0)) + chest_f * 0.55 + left_f * 0.22) * st.arm_len['Left'] * 0.93   # bow arm hangs
        B = B.lerp(B_r, kk['rdy'])
        r_ = kk['rdy']                              # arc, not a chord: the bow swings out in front of her on the way up/down
        B = B + (chest_f * 0.20 + left_f * 0.04) * S * 4.0 * r_ * (1.0 - r_)
        if (B - SL).length > st.arm_len['Left'] * 0.95:       # keep the ready bow hand within reach (shorter arms)
            B = SL + nrm(B - SL) * st.arm_len['Left'] * 0.95
        for _ in range(14):                                   # broader bodies: the string hand on the nock keeps a palm's
            if st.proxy.sd(P, B - Tb * 0.25 * S) > 0.11 * S:  # width off the belly
                break
            B = B + chest_f * 0.01 * S * kk['rdy']
    up = Rel @ Vector((0, 0, 1))
    up = Matrix.Rotation(D(-kk['cant']), 3, Tb) @ up                     # top limb canted to her right a little
    up = Matrix.Rotation(D(kk['tilt']), 3, Tb.cross(up)) @ up              # after the release the top tips toward the target
    Zb = nrm(up); Xb = nrm(-Tb - Zb * (-Tb).dot(Zb)); Yb = Zb.cross(Xb)
    Mb = Matrix((Xb, Yb, Zb)).transposed().to_4x4(); Mb.translation = B
    cf_ = nrm(P.q('Spine1') @ Vector((0, -1, 0))); lf_ = nrm(P.q('Spine1') @ Vector((1, 0, 0)))
    Mb = core.bow_clear(st, P, Mb, nrm(cf_ + lf_ * 0.6), thr=0.085)   # both limbs clear of the legs and trunk
    B = Mb.translation.copy()
    # bow hand: thumb up the riser, hand line toward the target, palm forward/right into the grip
    right = nrm(Zb.cross(Tb))
    Hh, Fh, n, d, t = rk.grip_frame('Left', Zb, nrm(-right + Tb * 0.35), angle=80.0)
    # the bow hand leads with a straight wrist: hand line = forearm, thumb up the riser (two passes converge)
    d = nrm(B - SL); pole_L = nrm(right + Vector((0, 0, -0.5)))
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
        hang = SR + Vector((0, 0, -0.90 * st.arm_len['Right'])) + cf2 * 0.04 * S + rf2 * 0.06 * S   # arm hangs, elbow ~160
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
        nR = nrm(nR - dR * nR.dot(dR))
        if f < RELEASE:          # the string only comes back once the fingers are on it
            nock = nock_rest.lerp(nock, 1.0 - w_)
    WR = hook - dR * 0.085 * S - nR * 0.01
    # forearm in line with the arrow at full draw (elbow behind it), elbow out-down at ready
    SR = P.pos('RightArm')
    df = min(kk['df'], 1.0)
    E_line = WR - st.rig.L['Right'][1] * dR
    pole_line = E_line - SR
    chest_f = nrm(P.q('Spine2') @ Vector((0, -1, 0))); right_f = nrm(P.q('Spine2') @ Vector((-1, 0, 0)))
    pole_low = chest_f * -0.10 + right_f * 1.0 + Vector((0, 0, -0.75))     # elbow relaxed down and out to her side, never up
    pole = pole_low.lerp(pole_line, df ** 1.6)     # elbow stays low until the hand nears the face
    core.arm_clear_pole(st, P, 'Right', WR, pole, margin=0.03 * (2.0 if SEX == 'male' else 1.0), up_cost=0.3 * (1.0 - df))
    if df < 0.3 and kk['rdy'] < 0.5:     # set-up: the elbow stays down and out unless that puts the arm in the body
        P.arm('Right', WR, pole_low)
        if st.proxy.arm_clear(P, 'Right') < 0.01:
            core.arm_clear_pole(st, P, 'Right', WR, pole, margin=0.03 * (2.0 if SEX == 'male' else 1.0), up_cost=0.3 * (1.0 - df))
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
rig.new_action('bow_scratch', N)
PROPS = {'bow': [], 'string_top': [], 'string_bot': [], 'arrow': []}
STR = []
for f in range(N):
    P, Mb, nock, A = frame_pose(f)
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
summ = core.save_clip(st, 'bow_scratch', OUT, N, PROPS, extra={'string': STR, 'arrow_len': ARROW_LEN, 'release': RELEASE},
                      planted={s: FEET[s][0] for s in rk.SIDES}, standing=True, solids=[bow], strict_item=bow)
if MODE == 'sheet':
    core.render_sheet(st, os.path.join(OUT, '%s_bow_scratch_sheet.png' % SEX), [0, 4, 8, 11, 15, 19, 25, 30, 31, 32, 34, 36, 40, 45], core.views('bow'))
