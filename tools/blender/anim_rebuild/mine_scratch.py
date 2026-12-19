"""Pickaxe mining loop, built from scratch (animation-work 2026-12-19).

  python -m bpy-style:  <blender python> tools/blender/anim_rebuild/mine_scratch.py -- <female|male> <out dir> [check|sheet]

Motion (from how a pick is actually swung): stance with the left foot forward; the left hand stays at the butt, the right
hand slides UP the handle as the pick is lifted (leverage) and DOWN to meet the left hand on the way down (speed); the pick
rises over the right shoulder, a short cocked hold at the top (anticipation), then a fast accelerating arc: the trunk folds,
the knees drop and the right shoulder comes through; the point lands at full speed and stops dead in the rock (impact), a
small settle, the pick is levered free and lifted high behind the shoulder with the trunk coiled back (windup), a held
top, then a swing that starts slowly and speeds up all the way into the rock. 30 frames at 24 fps (1.25 s) loop.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from core import Vector, nrm, rk
import bpy

pos, opt = core.args()
SEX, OUT = pos[0], os.path.abspath(pos[1])
MODE = pos[2] if len(pos) > 2 else 'check'
st = core.Setup(SEX)
rig = st.rig
N = 30
ARM_F = 0.548           # the female (long-arm) arm length the design was made on
AS = st.arm_len['Right'] / ARM_F
SHM = (rig.RH['RightArm'] + rig.RH['LeftArm']) / 2
AZ = rig.RH['LeftFoot'].z
FEET = {'Left': (Vector((0.16 * st.S, -0.12 * st.S, AZ)), 12.0), 'Right': (Vector((-0.18 * st.S, 0.12 * st.S, AZ)), -18.0)}
SL = -0.12                     # left hand at the butt (m along the shaft from the item's grip origin)
HEAD_T, TIP_F = 0.60, 0.23     # pick head centre along the shaft, point out from it


def Hd(y, z, x=0.0):
    return tuple(nrm(Vector((x, y, z))))


# Hc: centre between the hands, relative to the mid-shoulder point (design metres, scaled by the arm length); H handle dir
K = {
    0:  dict(Hc=(-0.04, -0.55, -0.43), H=Hd(-0.97, -0.24), sR=-0.02, lean=34, yaw=8, dip=0.11, hy=0.08, hp=22, rcr=0.02, rcf=0.18, lcr=0.0, lcf=0.18),
    3:  dict(Hc=(-0.04, -0.55, -0.42), H=Hd(-0.97, -0.24), sR=-0.02, lean=35, yaw=8, dip=0.115, hy=0.082, hp=23, rcr=0.02, rcf=0.18, lcr=0.0, lcf=0.18),
    7:  dict(Hc=(-0.06, -0.50, -0.22), H=Hd(-0.70, 0.71), sR=0.12, lean=24, yaw=2, dip=0.07, hy=0.05, hp=15, rcr=0.10, rcf=0.10, lcr=0.04, lcf=0.12),
    12: dict(Hc=(-0.12, -0.33, 0.04), H=Hd(-0.06, 1.0, -0.04), sR=0.22, lean=8, yaw=-12, dip=0.025, hy=0.015, hp=8, rcr=0.24, rcf=0.0, lcr=0.12, lcf=0.10),
    17: dict(Hc=(-0.19, -0.13, 0.27), H=Hd(0.78, 0.60, -0.08), sR=0.25, lean=-3, yaw=-24, dip=0.014, hy=-0.01, hp=2, rcr=0.33, rcf=-0.06, lcr=0.20, lcf=0.04),
    20: dict(Hc=(-0.21, -0.10, 0.30), H=Hd(0.90, 0.42, -0.08), sR=0.25, lean=-6, yaw=-30, dip=0.016, hy=-0.015, hp=1, rcr=0.36, rcf=-0.08, lcr=0.22, lcf=0.03),
    23: dict(Hc=(-0.19, -0.17, 0.26), H=Hd(0.64, 0.77, -0.06), sR=0.24, lean=1, yaw=-22, dip=0.022, hy=0.005, hp=4, rcr=0.30, rcf=-0.03, lcr=0.17, lcf=0.06),
    26: dict(Hc=(-0.12, -0.36, 0.06), H=Hd(-0.34, 0.94, -0.02), sR=0.15, lean=14, yaw=-6, dip=0.045, hy=0.03, hp=11, rcr=0.16, rcf=0.07, lcr=0.07, lcf=0.11),
    28: dict(Hc=(-0.07, -0.53, -0.20), H=Hd(-0.94, 0.34), sR=0.05, lean=27, yaw=4, dip=0.09, hy=0.06, hp=18, rcr=0.06, rcf=0.15, lcr=0.02, lcf=0.16),
}
FLAGS = {0: 'impact', 3: 'hold', 20: 'hold'}
T = core.Track(K, N, FLAGS, cyclic=True)


def design(f):
    kk = T.all(f)
    H = nrm(kk['H'])
    F = Vector((1, 0, 0)).cross(H)            # the pick point that leads the downswing
    mid = (kk['sR'] + SL) / 2
    Hc = SHM + Vector(kk['Hc']) * AS
    O = Hc - H * mid
    return kk, H, F, O


frames = []
for f in range(N):
    kk, H, F, O = design(f)
    P = rig.pose(); st.body(P, kk, FEET)
    frames.append(dict(P=P, O=O, H=H, F=F, wO=(1200.0 if f in (0, 1, 2, 3) else 300.0)))
grips = lambda f: {'Right': T.get(f, 'sR'), 'Left': SL}
item_pts = [-0.15, 0.0, 0.15, 0.3, 0.45, 0.6]
st.arm_margin = 0.03 if SEX == 'male' else 0.015      # the male mesh is fuller than his body proxy
sol = core.solve_shaft_frames(st, frames, item_pts, grips, strike=(0, 1, 2, 3))
# ---------------------------------------------------------------- key, props, rock from the impact
pick = core.voxmesh.build('pickaxe', 'pickaxe')
rig.new_action('mine_scratch', N)
MATS = []
for f, (P, O, x) in enumerate(sol):
    rig.key(P, f)
    M = st.item_matrix(O, frames[f]['H'], frames[f]['F'])
    rk.key_matrix(pick, M, f)
    MATS.append(M)
tip = MATS[0] @ Vector((TIP_F, 0, HEAD_T))
print('TIP at impact', tuple(round(v, 3) for v in tip))
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.28 * st.S, location=(tip.x, tip.y - 0.10 * st.S, tip.z - 0.26 * st.S))
rock = bpy.context.object; rock.name = 'rock'; rock.scale = (1.25, 1.0, 0.95)
rk.material(rock, (0.38, 0.36, 0.34, 1))
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); rk.material(bpy.context.object, (0.25, 0.24, 0.22, 1))
summ = core.save_clip(st, 'mine_scratch', OUT, N, {'pickaxe': MATS}, extra={'rock': [list(rock.location), list(rock.scale), 0.28 * st.S]},
                      planted={s: FEET[s][0] for s in rk.SIDES}, standing=True, solids=[pick], strike=(0, 1, 2, 3), strict_item=pick)
if MODE == 'sheet':
    core.render_sheet(st, os.path.join(OUT, '%s_mine_scratch_sheet.png' % SEX), [0, 3, 7, 12, 17, 20, 22, 23, 24, 25, 26, 27, 28, 29], core.views('mine'))
