"""Bardiche (pole) chop built from scratch (animation-work 2026-12-19).

  <blender python> tools/blender/anim_rebuild/pole_scratch.py -- <female|male> <out dir> [check|sheet]

Polearm mechanics: the rear (right) hand stays 20 % up the shaft from the butt and the lead (left) hand at about half way
(owner's grip rule), left foot forward. From a diagonal guard the weapon is lifted high over the LEFT shoulder (the lead hand is the
one nearer the head, so that is the side the lever works from), the trunk coils hard to the left and leans back, a short cocked hold, then the
blow: the lead hand drives the head down and forward while the rear hand pulls the butt back to the right hip (lever), the
trunk uncoils and folds, the knees drop, the head lands at belly-to-knee height ahead, edge first; a short follow-through and a
recovery to the guard. 38 frames at 24 fps (1.58 s), played once. Elbows stay out to the sides (owner: flare the elbows).
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from core import Vector, Matrix, nrm, rk, D
import bpy

pos, opt = core.args()
SEX, OUT = pos[0], os.path.abspath(pos[1])
MODE = pos[2] if len(pos) > 2 else 'check'
st = core.Setup(SEX)
rig = st.rig
N = 38
ARM_F = 0.548
AS = st.arm_len['Right'] / ARM_F
SHM = (rig.RH['RightArm'] + rig.RH['LeftArm']) / 2
AZ = rig.RH['LeftFoot'].z
FEET = {'Left': (Vector((0.15 * st.S, -0.17 * st.S, AZ)), 10.0), 'Right': (Vector((-0.18 * st.S, 0.15 * st.S, AZ)), -24.0)}
BUTT, TOP = -0.596, 1.104
LEN = TOP - BUTT
SR, SL = BUTT + 0.20 * LEN, BUTT + 0.50 * LEN       # owner: right hand 20 % up from the butt, left about half way
MID = (SR + SL) / 2
HEAD_C = 0.85                                        # blade centre along the shaft
NSW = nrm(Vector((0.61, 0.48, -0.64)))                   # the swing plane's axis (a diagonal cleave from her upper left)


def Hd(x, y, z):
    return tuple(nrm(Vector((x, y, z))))


K = {
    # guard: shaft crossing in front of the sternum, lead hand at shoulder height 20 cm out, blade up and left, face clear
    0:  dict(Hc=(0.03, -0.30, -0.24), H=Hd(0.55, -0.45, 0.70), lean=5, yaw=2, dip=0.03, hy=0.01, hp=8, rcr=0.04, rcf=0.10, lcr=0.04, lcf=0.10),
    4:  dict(Hc=(0.04, -0.29, -0.23), H=Hd(0.54, -0.42, 0.72), lean=4, yaw=6, dip=0.045, hy=0.01, hp=7, rcr=0.05, rcf=0.10, lcr=0.06, lcf=0.08),
    # the weapon rises past the LEFT side of the face, shaft upright
    8:  dict(Hc=(0.13, -0.17, -0.04), H=Hd(0.35, 0.10, 0.93), lean=-2, yaw=24, dip=0.03, hy=-0.02, hp=3, rcr=0.10, rcf=0.12, lcr=0.20, lcf=0.0),
    # loaded: butt hand in front of the left collarbone, lead hand above and behind the left ear, shaft ~55 deg back over the
    # left shoulder, blade well behind the head; shoulders turned 40 deg left, spine extended, weight on the rear (right) foot
    11: dict(Hc=(0.29, -0.03, 0.10), H=Hd(0.22, 0.78, 0.58), lean=-9, yaw=40, dip=0.03, hy=-0.05, hp=0, rcr=0.14, rcf=0.12, lcr=0.31, lcf=-0.09),
    13: dict(Hc=(0.295, -0.02, 0.105), H=Hd(0.22, 0.79, 0.57), lean=-9.5, yaw=41, dip=0.032, hy=-0.052, hp=0, rcr=0.14, rcf=0.12, lcr=0.31, lcf=-0.09),
    # the blow: hips drop and turn first (body leads the weapon), the blade gains speed every frame to a dead stop at 20
    15: dict(Hc=(0.24, -0.10, 0.06), H=Hd(0.23, 0.62, 0.75), lean=-0.2, yaw=30, dip=0.053, hy=-0.017, hp=3, rcr=0.12, rcf=0.09, lcr=0.26, lcf=-0.045),
    17: dict(Hc=(0.10, -0.30, -0.05), H=Hd(0.25, 0.017, 0.97), lean=18, yaw=6.5, dip=0.105, hy=0.038, hp=10, rcr=0.07, rcf=0.025, lcr=0.155, lcf=0.065),
    18: dict(Hc=(0.0, -0.34, -0.28), H=Hd(0.28, -0.41, 0.87), lean=29.4, yaw=-8.2, dip=0.138, hy=0.072, hp=14.4, rcr=0.04, rcf=-0.015, lcr=0.087, lcf=0.13),
    19: dict(Hc=(-0.10, -0.34, -0.47), H=Hd(0.34, -0.855, 0.40), lean=38.8, yaw=-20.3, dip=0.165, hy=0.10, hp=18, rcr=0.014, rcf=-0.055, lcr=0.031, lcf=0.189),
    # impact: lead hand well out in front, butt hand 15 cm in front of and 10 cm outside the right hip at belt height (the
    # butt clears the hip), shaft ~30 deg below level, blade at shin height ahead; trunk folded over the front knee
    20: dict(Hc=(-0.16, -0.32, -0.61), H=Hd(0.40, -0.76, -0.51), lean=44, yaw=-27, dip=0.18, hy=0.115, hp=20, rcr=0.0, rcf=-0.07, lcr=0.0, lcf=0.22),
    23: dict(Hc=(-0.16, -0.315, -0.60), H=Hd(0.40, -0.76, -0.50), lean=43, yaw=-26, dip=0.178, hy=0.113, hp=20, rcr=0.0, rcf=-0.07, lcr=0.0, lcf=0.22),
    # an unhurried recovery to the guard: eased out of the hold
    26: dict(Hc=(-0.14, -0.33, -0.53), H=Hd(0.44, -0.72, -0.25), lean=34, yaw=-18, dip=0.14, hy=0.085, hp=17, rcr=0.01, rcf=-0.03, lcr=0.01, lcf=0.19),
    31: dict(Hc=(-0.05, -0.33, -0.36), H=Hd(0.52, -0.56, 0.42), lean=14, yaw=-5, dip=0.06, hy=0.03, hp=11, rcr=0.03, rcf=0.06, lcr=0.03, lcf=0.12),
    37: dict(Hc=(0.03, -0.30, -0.24), H=Hd(0.55, -0.45, 0.70), lean=5, yaw=2, dip=0.03, hy=0.01, hp=8, rcr=0.04, rcf=0.10, lcr=0.04, lcf=0.10),
}
FLAGS = {0: 'hold', 11: 'hold', 13: 'hold', 20: 'impact', 23: 'hold', 37: 'hold'}
T = core.Track(K, N, FLAGS, cyclic=False)


def design(f):
    kk = T.all(f)
    H = nrm(kk['H'])
    F = nrm(NSW.cross(H))                    # the edge leads the swing
    hc = Vector(kk['Hc'])
    if SEX == 'male':        # his deeper chest: the loaded hands sit further out in front of it
        import numpy as _np
        hc = hc + Vector((0.0, -0.10, 0.0)) * float(_np.interp(f, [5, 9, 14, 17], [0, 1, 1, 0]))
        hc = hc + Vector((-0.02, -0.07, 0.05)) * float(_np.interp(f, [18, 20, 23, 27], [0, 1, 1, 0]))   # strike: butt hand out past his hip
    O = SHM + hc * AS - H * MID
    return kk, H, F, O


frames = []
for f in range(N):
    kk, H, F, O = design(f)
    P = rig.pose(); st.body(P, kk, FEET)
    frames.append(dict(P=P, O=O, H=H, F=F, wO=(500.0 if 19 <= f <= 23 or f >= 34 else 300.0), Hfree=(0.03 if 9 <= f <= 23 else 0.01)))
import numpy as np
# the looser solve keeps the wrists straighter here (fewer, smoother rolls); run with ANIM_LOOSE=1
grips = lambda f: {'Right': SR, 'Left': SL}          # both hands stay on their grip points (owner's 20 % / 50 %) all through
item_pts = [BUTT + 0.02, BUTT + 0.10, BUTT + 0.18, BUTT + 0.26, BUTT + 0.4, 0.0, 0.4, 0.7, 0.9, TOP - 0.05]
st.item_margin = 0.085 if SEX == 'male' else 0.055                       # the shaft's own thickness plus a finger's width off the belly and thigh
st.hand_margin = 0.065                       # curled ring and little fingers reach past the wrist
st.arm_margin = 0.042 if SEX == 'male' else 0.015   # the male's broad chest and lats: upper arms further off
STRIKE = (20, 21, 22, 23)
sol = core.solve_shaft_frames(st, frames, item_pts, grips, strike=STRIKE, order=list(range(13, N)) + list(range(12, -1, -1)))   # start at the held windup
weapon = core.voxmesh.build('bardiche', 'bardiche')
rig.new_action('pole_scratch', N)
MATS = []
for f, (P, O, x) in enumerate(sol):
    rig.key(P, f)
    M = st.item_matrix(O, frames[f]['H'], frames[f]['F'])
    rk.key_matrix(weapon, M, f)
    MATS.append(M)
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); rk.material(bpy.context.object, (0.25, 0.24, 0.22, 1))
summ = core.save_clip(st, 'pole_scratch', OUT, N, {'bardiche': MATS}, planted={s: FEET[s][0] for s in rk.SIDES}, standing=True,
                      solids=[weapon], strike=STRIKE, strict_item=weapon)
if MODE == 'sheet':
    core.render_sheet(st, os.path.join(OUT, '%s_pole_scratch_sheet.png' % SEX), [0, 4, 8, 11, 13, 15, 16, 17, 18, 19, 20, 23, 26, 31, 37], core.views('pole'))
