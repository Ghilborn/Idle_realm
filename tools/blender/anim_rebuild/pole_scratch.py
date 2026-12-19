"""Bardiche (pole) chop built from scratch (animation-work 2026-12-19).

  <blender python> tools/blender/anim_rebuild/pole_scratch.py -- <female|male> <out dir> [check|sheet]

Polearm mechanics: the rear (right) hand stays 20 % up the shaft from the butt and the lead (left) hand at about half way
(owner's grip rule), left foot forward. From a diagonal guard the weapon is lifted high over the LEFT shoulder (the lead hand is the
one nearer the head, so that is the side the lever works from), the trunk coils hard to the left and leans back, a short cocked hold, then the
blow: the lead hand drives the head down and forward while the rear hand pulls the butt back to the right hip (lever), the
trunk uncoils and folds, the knees drop, the head lands at belly-to-knee height ahead, edge first; a short follow-through and a
recovery to the guard. 34 frames at 24 fps (1.42 s), played once. Elbows stay out to the sides (owner: flare the elbows).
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
N = 34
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
    0:  dict(Hc=(-0.15, -0.35, -0.19), H=Hd(0.35, -0.45, 0.82), lean=5, yaw=2, dip=0.03, hy=0.01, hp=8, rcr=0.04, rcf=0.10, lcr=0.04, lcf=0.10),
    4:  dict(Hc=(-0.14, -0.33, -0.18), H=Hd(0.36, -0.38, 0.85), lean=4, yaw=6, dip=0.045, hy=0.01, hp=7, rcr=0.05, rcf=0.10, lcr=0.06, lcf=0.08),
    11: dict(Hc=(0.14, -0.13, 0.25), H=Hd(0.40, 0.66, 0.64), lean=-6, yaw=34, dip=0.022, hy=-0.02, hp=0, rcr=0.14, rcf=0.12, lcr=0.30, lcf=-0.08),
    13: dict(Hc=(0.15, -0.12, 0.26), H=Hd(0.41, 0.70, 0.60), lean=-7, yaw=37, dip=0.025, hy=-0.022, hp=0, rcr=0.14, rcf=0.12, lcr=0.31, lcf=-0.09),
    16: dict(Hc=(0.02, -0.25, 0.17), H=Hd(0.30, 0.10, 0.95), lean=1, yaw=24, dip=0.03, hy=0.0, hp=3, rcr=0.10, rcf=0.10, lcr=0.22, lcf=0.0),
    18: dict(Hc=(-0.12, -0.32, -0.12), H=Hd(0.30, -0.90, 0.30), lean=22, yaw=-4, dip=0.09, hy=0.05, hp=12, rcr=0.04, rcf=0.04, lcr=0.06, lcf=0.14),
    20: dict(Hc=(-0.19, -0.40, -0.52), H=Hd(0.24, -0.83, -0.50), lean=42, yaw=-24, dip=0.17, hy=0.11, hp=19, rcr=0.0, rcf=-0.06, lcr=0.0, lcf=0.22),
    23: dict(Hc=(-0.20, -0.38, -0.56), H=Hd(0.22, -0.76, -0.61), lean=44, yaw=-27, dip=0.18, hy=0.115, hp=20, rcr=0.0, rcf=-0.07, lcr=0.0, lcf=0.22),
    28: dict(Hc=(-0.15, -0.35, -0.22), H=Hd(0.30, -0.55, 0.60), lean=12, yaw=-6, dip=0.05, hy=0.03, hp=11, rcr=0.03, rcf=0.06, lcr=0.03, lcf=0.12),
    33: dict(Hc=(-0.15, -0.35, -0.19), H=Hd(0.35, -0.45, 0.82), lean=5, yaw=2, dip=0.03, hy=0.01, hp=8, rcr=0.04, rcf=0.10, lcr=0.04, lcf=0.10),
}
FLAGS = {0: 'hold', 13: 'hold', 20: 'impact', 23: 'hold', 33: 'hold'}
T = core.Track(K, N, FLAGS, cyclic=False)


def design(f):
    kk = T.all(f)
    H = nrm(kk['H'])
    F = nrm(NSW.cross(H))                    # the edge leads the swing
    O = SHM + Vector(kk['Hc']) * AS - H * MID
    return kk, H, F, O


frames = []
for f in range(N):
    kk, H, F, O = design(f)
    P = rig.pose(); st.body(P, kk, FEET)
    frames.append(dict(P=P, O=O, H=H, F=F, wO=(120.0 if 17 <= f <= 26 else 300.0), Hfree=(0.004 if 18 <= f <= 25 else 0.004 if 8 <= f <= 16 else 0.0006)))
import numpy as np
grips = lambda f: {'Right': SR, 'Left': SL - 0.12 * LEN * float(np.interp(f, [17, 20, 24, 30], [0, 1, 1, 0]))}   # the lead hand slides down through the blow
item_pts = [BUTT + 0.02, BUTT + 0.10, BUTT + 0.18, BUTT + 0.26, BUTT + 0.4, 0.0, 0.4, 0.7, 0.9, TOP - 0.05]
st.item_margin = 0.085 if SEX == 'male' else 0.055                       # the shaft's own thickness plus a finger's width off the belly and thigh
st.hand_margin = 0.065                       # curled ring and little fingers reach past the wrist
st.arm_margin = 0.042 if SEX == 'male' else 0.015   # the male's broad chest and lats: upper arms further off
STRIKE = (20, 21, 22, 23)
sol = core.solve_shaft_frames(st, frames, item_pts, grips, strike=STRIKE)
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
    core.render_sheet(st, os.path.join(OUT, '%s_pole_scratch_sheet.png' % SEX), [0, 4, 8, 11, 13, 15, 16, 17, 18, 19, 20, 23, 28, 33], core.views('pole'))
