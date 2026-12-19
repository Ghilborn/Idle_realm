"""Pickaxe mining loop, built from scratch (animation-work 2026-12-19).

  python -m bpy-style:  <blender python> tools/blender/anim_rebuild/mine_scratch.py -- <female|male> <out dir> [check|sheet]

Motion (from how a pick is actually swung): stance with the left foot forward; the left hand stays at the butt, the right
hand slides UP the handle as the pick is lifted (leverage) and DOWN to meet the left hand on the way down (speed); the pick
rises over the right shoulder, a short cocked hold at the top (anticipation), then a fast accelerating arc: the trunk folds,
the knees drop and the right shoulder comes through; the point lands at full speed and stops dead in the rock (impact), a
small settle, the pick is levered free and lifted high behind the shoulder with the trunk coiled back (windup), a held
top (19 frames from the rock to the top), then an 8-frame blow led by the hips and trunk that speeds up every frame
into the rock. 30 frames at 24 fps (1.25 s) loop.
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
    # the rebound off the rock, then one slow-in / slow-out lift that eases into a held top
    2:  dict(Hc=(-0.04, -0.55, -0.37), H=Hd(-0.95, -0.18), sR=-0.02, lean=33, yaw=8, dip=0.108, hy=0.078, hp=22, rcr=0.02, rcf=0.18, lcr=0.0, lcf=0.18),
    6:  dict(Hc=(-0.072, -0.515, -0.358), H=Hd(-0.999, 0.05), sR=0.01, lean=27.9, yaw=2.3, dip=0.096, hy=0.066, hp=18.9, rcr=0.071, rcf=0.141, lcr=0.033, lcf=0.158),
    10: dict(Hc=(-0.155, -0.47, -0.171), H=Hd(-0.68, 0.73), sR=0.10, lean=16.8, yaw=-8, dip=0.071, hy=0.04, hp=13.2, rcr=0.163, rcf=0.071, lcr=0.092, lcf=0.117),
    14: dict(Hc=(-0.251, -0.36, 0.045), H=Hd(0.13, 0.99, -0.08), sR=0.18, lean=4.5, yaw=-19.4, dip=0.043, hy=0.012, hp=6.9, rcr=0.265, rcf=-0.007, lcr=0.158, lcf=0.072),
    18: dict(Hc=(-0.334, -0.228, 0.232), H=Hd(0.78, 0.62, -0.14), sR=0.24, lean=-5, yaw=-28, dip=0.02, hy=-0.01, hp=2, rcr=0.343, rcf=-0.067, lcr=0.209, lcf=0.038),
    21: dict(Hc=(-0.355, -0.205, 0.288), H=Hd(0.90, 0.435, -0.15), sR=0.25, lean=-7, yaw=-30, dip=0.016, hy=-0.015, hp=1, rcr=0.36, rcf=-0.08, lcr=0.22, lcf=0.03),
    # the top: hands above the right ear, chest up, weight back; held
    23: dict(Hc=(-0.36, -0.20, 0.29), H=Hd(0.90, 0.42, -0.15), sR=0.25, lean=-7, yaw=-30, dip=0.016, hy=-0.015, hp=1, rcr=0.36, rcf=-0.08, lcr=0.22, lcf=0.03),
    # the blow (7 frames): the hands drop first while the head lags back, the hips lead, then the head whips into the rock
    25: dict(Hc=(-0.34, -0.27, 0.22), H=Hd(0.86, 0.49, -0.13), sR=0.234, lean=5, yaw=-20, dip=0.055, hy=0.015, hp=6, rcr=0.34, rcf=-0.064, lcr=0.207, lcf=0.039),
    27: dict(Hc=(-0.24, -0.38, 0.12), H=Hd(0.24, 0.97, -0.08), sR=0.17, lean=19, yaw=-8, dip=0.08, hy=0.045, hp=13, rcr=0.26, rcf=-0.002, lcr=0.154, lcf=0.075),
    28: dict(Hc=(-0.15, -0.46, -0.02), H=Hd(-0.34, 0.94, -0.04), sR=0.115, lean=26, yaw=-1, dip=0.095, hy=0.06, hp=17, rcr=0.19, rcf=0.05, lcr=0.11, lcf=0.105),
    29: dict(Hc=(-0.07, -0.53, -0.20), H=Hd(-0.88, 0.47), sR=0.05, lean=29.9, yaw=4.2, dip=0.101, hy=0.07, hp=20, rcr=0.105, rcf=0.115, lcr=0.055, lcf=0.143),
}
FLAGS = {0: 'impact', 2: 'hold', 21: 'hold', 23: 'hold'}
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
    frames.append(dict(P=P, O=O, H=H, F=F, wO=(1200.0 if f in (0, 1, 2) else 300.0)))
grips = lambda f: {'Right': T.get(f, 'sR'), 'Left': SL}
item_pts = [-0.15, 0.0, 0.15, 0.3, 0.45, 0.6]
st.arm_margin = 0.03 if SEX == 'male' else 0.015      # the male mesh is fuller than his body proxy
sol = core.solve_shaft_frames(st, frames, item_pts, grips, strike=(0, 1, 2), order=list(range(23, N)) + list(range(0, 23)), cyclic=True)   # start at the held top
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
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.28 * st.S, location=(tip.x, tip.y - 0.10 * st.S, tip.z - 0.22 * st.S))
rock = bpy.context.object; rock.name = 'rock'; rock.scale = (1.25, 1.0, 0.95)
rk.material(rock, (0.38, 0.36, 0.34, 1))
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); rk.material(bpy.context.object, (0.25, 0.24, 0.22, 1))
summ = core.save_clip(st, 'mine_scratch', OUT, N, {'pickaxe': MATS}, extra={'rock': [list(rock.location), list(rock.scale), 0.28 * st.S]},
                      planted={s: FEET[s][0] for s in rk.SIDES}, standing=True, solids=[pick], strike=(0, 1, 2, 3), strict_item=pick)
if MODE == 'sheet':
    core.render_sheet(st, os.path.join(OUT, '%s_mine_scratch_sheet.png' % SEX), [0, 2, 6, 10, 14, 18, 21, 23, 25, 26, 27, 28, 29], core.views('mine'))
