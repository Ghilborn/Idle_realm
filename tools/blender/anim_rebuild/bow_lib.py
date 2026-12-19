"""Bow shot based on the KayKit Character Animations library (CC0), improved.

  <blender python> tools/blender/anim_rebuild/bow_lib.py -- <female|male> <out dir> [check|sheet]

Start: KayKit `Ranged_Bow_Draw` -> `Ranged_Bow_Aiming_Idle` (first 0.5 s) -> `Ranged_Bow_Release` (to 1.0 s), Rig_Medium_CombatRanged.
Taken from the source: the trunk, head and legs (retargeted), the timing, both hand paths (mapped from its shoulders to ours)
and the elbow directions (its elbows are the IK poles). Improved: the bow is really in the left hand (straight wrist, thumb up
the riser) and the string really in the right hand; the string hand is pulled onto our anchor under the jaw at full draw (the
source's chibi proportions leave the hand at the shoulder); a live string, an arrow that is nocked, drawn and loosed; planted
feet; strict no-clipping check.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from core import Vector, Matrix, nrm, rk, D
import kaykit
import bpy

pos, opt = core.args()
SEX, OUT = pos[0], os.path.abspath(pos[1])
MODE = pos[2] if len(pos) > 2 else 'check'
st = core.Setup(SEX)
rig = st.rig
S = st.S
MM, XM = (2.0, 0.025) if SEX == 'male' else (1.0, 0.0)   # the male mesh is fuller than his body proxy: wider margins
src = kaykit.Source('bow')
RT = kaykit.Retarget(st, src)
SEG = [('Ranged_Bow_Draw', 0.0, 1.0, 25), ('Ranged_Bow_Aiming_Idle', 0.0, 0.5, 12), ('Ranged_Bow_Release', 0.0, 1.0, 25)]
TL = []
for clip, t0, t1, n in SEG:
    for k in range(n):
        TL.append((clip, t0 + (t1 - t0) * k / n))
N = len(TL)
RELEASE = 25 + 12 + 1
fr0 = src.sample('Ranged_Bow_Aiming_Idle', 0.0)       # plant the feet where the source stands while it aims
FEET = RT.feet_from(fr0)


def anchor(P):
    return P.pos('Head') + P.q('Head') @ Vector((-0.095 * S, -0.100 * S, -0.015 * S))


DRAW = None
bow = core.bow_no_string()
s_top = core.rod('string_top', 0.0016, (0.9, 0.88, 0.8, 1))
s_bot = core.rod('string_bot', 0.0016, (0.9, 0.88, 0.8, 1))
rig.new_action('bow_lib', N)
PROPS = {'bow': [], 'string_top': [], 'string_bot': [], 'arrow': []}
STR = []
poses = []
for f in range(N):
    clip, t = TL[f]
    fr = src.sample(clip, t)
    P = RT.body(fr, None)
    feet = RT.feet_from(fr)                    # the feet follow the source (it steps into its stance while drawing),
    hy = rk.facing_deg(P.q('Hips'))            # turned at most 35 deg off the hips (no twisted knees)
    for s_ in rk.SIDES:
        dyaw = ((feet[s_][1] - hy + 180) % 360) - 180
        P.leg(s_, feet[s_][0], hy + max(-35.0, min(35.0, dyaw)))
    P.nod(-4)                                   # the source's head looks a little down: up to the target line
    gap_src = (fr['handslot.r'][1] - fr['handslot.l'][1]).length
    B = RT.point(fr['handslot.l'][1], P, fr)
    R_ = RT.point(fr['handslot.r'][1], P, fr)
    EL = RT.point(fr['lowerarm.l'][1], P, fr); ER = RT.point(fr['lowerarm.r'][1], P, fr)
    poses.append((P, B, R_, EL, ER, gap_src, fr))
# full draw: the frames where the source holds its full draw (gap >= 0.72 of the source) are pulled onto our anchor
ARROW_LEN = None
arrow = None
for f, (P, B, R_, EL, ER, gap, fr) in enumerate(poses):
    SL = P.pos('LeftArm')
    clip_, t_ = TL[f]          # how far into the full draw (from the source's timing: its draw ends at 0.83 s)
    w = 1.0 if clip_ == 'Ranged_Bow_Aiming_Idle' or (clip_ == 'Ranged_Bow_Release' and f < RELEASE) else \
        (max(0.0, min(1.0, (t_ - 0.45) / (0.83 - 0.45))) if clip_ == 'Ranged_Bow_Draw' else 0.0)
    w = w * w * (3 - 2 * w)
    A = anchor(P)
    side_h = nrm(P.q('Head') @ Vector((-1, 0, 0)))
    for _ in range(10):                      # the anchor sits on the jaw, not in it (the source's head is posed differently)
        if st.proxy.sd(P, A) > (0.105 + XM) * S:
            break
        A = A + side_h * 0.01
    if f < RELEASE:
        # bow hand on the arrow line through the anchor at full draw, the source's hand elsewhere
        tgt_dir = Vector((0, -1, 0))
        dv = (A - Vector((0, 0, 0.04 * S))) - SL
        L = st.arm_len['Left'] * 0.93
        bq = dv.dot(tgt_dir); cq = dv.dot(dv) - L * L
        tt = -bq + math.sqrt(max(bq * bq - cq, 0.0))
        B_full = A - Vector((0, 0, 0.04 * S)) + tgt_dir * tt
        B = B.lerp(B_full, w)
    clip_, t_ = TL[f]
    rdy = 0.0
    if clip_ == 'Ranged_Bow_Draw':          # the source starts from a bow-at-the-side idle: start from a nocked ready instead
        rdy = 1.0 - max(0.0, min(1.0, (t_ - 0.15) / 0.40))
    elif clip_ == 'Ranged_Bow_Release':
        rdy = max(0.0, min(1.0, (t_ - 0.45) / 0.45))
    if rdy > 0:
        rdy = rdy * rdy * (3 - 2 * rdy)
        chest_f = nrm(P.q('Spine1') @ Vector((0, -1, 0))); left_f = nrm(P.q('Spine1') @ Vector((1, 0, 0)))
        N_r = P.pos('Spine') + chest_f * 0.30 * S + left_f * 0.13 * S + Vector((0, 0, -0.01 * S))
        B = B.lerp(N_r + left_f * 0.10 * S + Vector((0, -1, 0)) * 0.25 * S, rdy)
        B = B + (chest_f * 0.20 + left_f * 0.04) * S * 4.0 * rdy * (1.0 - rdy)     # an arc out in front, not a chord through her
    if (B - SL).length > st.arm_len['Left'] * 0.96:
        B = SL + nrm(B - SL) * st.arm_len['Left'] * 0.96
    Tb = nrm(B - SL)
    Tb = nrm(Tb.lerp(Vector((0, -1, 0)), 0.5 + 0.5 * w if f < RELEASE else 0.5))     # the bow always points ahead, fully at full draw
    if rdy > 0:     # ready: the bow points down and ahead, across the body (lower limb clear of the legs)
        cf = nrm(P.q('Spine1') @ Vector((0, -1, 0))); lf = nrm(P.q('Spine1') @ Vector((1, 0, 0)))
        hz = nrm(Vector((cf.x + 0.7 * lf.x, cf.y + 0.7 * lf.y, 0)))        # ahead and out to her left
        Tr = nrm(hz * math.cos(D(40)) - Vector((0, 0, math.sin(D(40)))))
        Tb = nrm(Tb.lerp(Tr, rdy))
    up = Vector((0, 0, 1)); up = nrm(up - Tb * up.dot(Tb))
    if up.length < 0.1:
        up = Vector((1, 0, 0))
    up = Matrix.Rotation(D(-8 - 30 * (1 - w) - 10 * rdy), 3, Tb) @ up
    Zb = nrm(up); Xb = nrm(-Tb - Zb * (-Tb).dot(Zb)); Yb = Zb.cross(Xb)
    Mb = Matrix((Xb, Yb, Zb)).transposed().to_4x4(); Mb.translation = B
    cf_ = nrm(P.q('Spine1') @ Vector((0, -1, 0))); lf_ = nrm(P.q('Spine1') @ Vector((1, 0, 0)))
    Mb = core.bow_clear(st, P, Mb, nrm(cf_ + lf_ * 0.3))            # both limbs clear of the legs and trunk
    B = Mb.translation.copy()
    # bow hand: straight wrist, thumb up the riser, elbow toward the source's elbow
    d = nrm(B - SL)
    for _ in range(3):
        tH = nrm(Zb - d * Zb.dot(d)); n = d.cross(tH)
        W = B - rk.GRIP_D * d - rk.GRIP_N * n
        core.arm_clear_pole(st, P, 'Left', W, EL - SL, span=60)
        fdL = nrm(P.pos('LeftHand') - P.pos('LeftForeArm'))
        d = nrm(fdL + (Tb - fdL) * 0.15)
    P.hand('Left', d, nrm(Zb - d * Zb.dot(d)))
    P.fist('Left', 75, 65)
    nock_rest = Mb @ Vector(core.BOW_NOCK)
    rest_pt = Mb @ Vector((0, 0, 0.04 * S))
    if DRAW is None:
        DRAW = 0.53 * S
        ARROW_LEN = DRAW + 0.10 * S
        arrow = core.make_arrow(ARROW_LEN)
    if f < RELEASE:
        # the string hand: the source's hand, pulled onto the string (nock between the bow's nocking point and the anchor)
        full = rest_pt - Tb * DRAW
        along = max(0.0, min(1.0, (R_ - nock_rest).dot(full - nock_rest) / max((full - nock_rest).length_squared, 1e-6)))
        along = max(along, w) * (1 - rdy)
        nock = nock_rest.lerp(full, along).lerp(A, w)
        hook = nock.lerp(R_, rdy)            # at the very start the draw hand is still at her side, then comes to the string
        if rdy > 0.5:
            nock = nock_rest
        for _ in range(10):                      # the drawing hand passes the chin and jaw, not through them
            if st.proxy.sd(P, hook) > (0.095 + XM) * S:
                break
            hook = hook + side_h * 0.01
            nock = hook if rdy <= 0.0 else nock
    else:
        nock = nock_rest
        hook = R_.lerp(nock_rest, rdy)           # back to the string as the bow comes down
        for _ in range(8):                       # keep the hand out of the trunk
            if st.proxy.sd(P, hook) > 0.08:
                break
            hook = hook + nrm(P.q('Spine2') @ Vector((-0.6, -0.8, 0))) * 0.02
    dR = nrm(rest_pt - hook) if f < RELEASE else nrm(hook - P.pos('RightArm'))
    WR = hook - dR * 0.085 * S
    SR = P.pos('RightArm')
    chest_f = nrm(P.q('Spine2') @ Vector((0, -1, 0))); right_f = nrm(P.q('Spine2') @ Vector((-1, 0, 0)))
    across = max(0.0, min(1.0, (WR - SR).dot(-right_f) / 0.25))      # the hand reaches across her front: elbow forward
    pole_R = nrm(ER - SR).lerp(nrm(chest_f + right_f * 0.35 - Vector((0, 0, 0.7))), across)
    core.arm_clear_pole(st, P, 'Right', WR, pole_R, margin=MM * 0.035)
    fdR = nrm(P.pos('RightHand') - P.pos('RightForeArm'))
    dR2 = nrm(fdR + (dR - fdR) * 0.35)
    face = nrm(P.pos('Head') - hook); nR = nrm(face - dR2 * face.dot(dR2)); tR = nrm(dR2.cross(nR))
    if (tR.cross(dR2) - nR).length > 0.1:
        tR = -tR
    P.hand('Right', dR2, tR)
    if f >= RELEASE:
        P.fist('Right', open_deg=12)
    else:
        P.fist('Right', 48, 40)
    rig.key(P, f)
    rk.key_matrix(bow, Mb, f)
    top, bot = Mb @ Vector(core.BOW_TIP), Mb @ Vector((core.BOW_TIP[0], 0, -core.BOW_TIP[2]))
    if RELEASE <= f < RELEASE + 3:
        nock = nock + (Mb.to_3x3() @ Vector((1, 0, 0))) * (0.02 * S * (-1) ** (f - RELEASE)) * (1 - (f - RELEASE) / 3)
    Mt, Mbt = core.seg_matrix(top, nock), core.seg_matrix(nock, bot)
    rk.key_matrix(s_top, Mt, f); rk.key_matrix(s_bot, Mbt, f)
    if f < RELEASE:
        Ma = core.seg_matrix(nock, nock + nrm(rest_pt - nock) * ARROW_LEN); Ma = Matrix.LocRotScale(Ma.to_translation(), Ma.to_quaternion(), Vector((1, 1, 1)))
    elif f < RELEASE + 2:
        Ma = Matrix.LocRotScale(rest_pt + Tb * (f - RELEASE + 1) * 1.4, Vector((0, 0, 1)).rotation_difference(Tb), Vector((1, 1, 1)))
    else:
        Ma = Matrix.LocRotScale(Vector((0, 0, -5)), Matrix.Identity(3).to_quaternion(), Vector((1e-3, 1e-3, 1e-3)))
    rk.key_matrix(arrow, Ma, f)
    for k, M in (('bow', Mb), ('string_top', Mt), ('string_bot', Mbt), ('arrow', Ma)):
        PROPS[k].append(M.copy())
    STR.append([list(top), list(nock), list(bot)])
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); rk.material(bpy.context.object, (0.25, 0.24, 0.22, 1))
summ = core.save_clip(st, 'bow_lib', OUT, N, PROPS, planted=None, extra={'string': STR, 'arrow_len': ARROW_LEN, 'release': RELEASE,
                      'source': 'KayKit Character Animations 1.1 (CC0) Ranged_Bow_Draw + Ranged_Bow_Aiming_Idle + Ranged_Bow_Release'},
                      standing=True, solids=[bow], strict_item=bow)
if MODE == 'sheet':
    core.render_sheet(st, os.path.join(OUT, '%s_bow_lib_sheet.png' % SEX), list(range(0, N, 4)), core.views('bow'))
