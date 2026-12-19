"""The CURRENT bardiche clip in 3D: the body's own `Heavy_Hammer_Swing` (as shipped in the .glb; the game plays it as
`heavy` for the bardiche), unchanged. The bardiche is laid through both hands the simple way: the shaft runs from the right
hand's grip point toward the left hand's, the right hand 20 % up from the butt (owner's grip rule). No re-posing.

  <blender python> tools/blender/anim_rebuild/pole_current.py -- <female|male> <out dir> [check|sheet]
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from core import Vector, Matrix, nrm, rk
import bpy

pos, opt = core.args()
SEX, OUT = pos[0], os.path.abspath(pos[1])
MODE = pos[2] if len(pos) > 2 else 'check'
st = core.Setup(SEX)
rig = st.rig
CLIP = 'Heavy_Hammer_Swing'
BUTT, TOP = -0.596, 1.104
SR = BUTT + 0.20 * (TOP - BUTT)
act = bpy.data.actions[CLIP]
n_src = int(act.frame_range[1] - act.frame_range[0]) + 1
fps_src = rig.sc.render.fps
N = int(round((n_src - 1) / fps_src * 24)) + 1
weapon = core.voxmesh.build('bardiche', 'bardiche')
rig.new_action('pole_current', N)
MATS = []
Hp = None
for f in range(N):
    P = rk.Pose.from_frame(rig, CLIP, round(act.frame_range[0] + f * fps_src / 24.0))
    rig.key(P, f)
    grip = {}
    for s in rk.SIDES:
        d, t, n, W = P.hand_axes(s)
        grip[s] = (W + rk.GRIP_D * d + rk.GRIP_N * n, d, t, n)
    gR, dR, tR, nR = grip['Right']
    v = grip['Left'][0] - gR
    H = nrm(v) if v.length > 0.06 else nrm(tR)          # hands together (a hammer grip): the shaft runs along the thumb
    if Hp is not None and H.dot(Hp) < 0:
        H = -H
    Hp = H
    F = nrm(dR - H * dR.dot(H))                          # the edge leads along the right hand's line
    O = gR - H * SR
    M = st.item_matrix(O, H, F)
    rk.key_matrix(weapon, M, f)
    MATS.append(M)
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); rk.material(bpy.context.object, (0.25, 0.24, 0.22, 1))
core.save_clip(st, 'pole_current', OUT, N, {'bardiche': MATS}, extra={'source': 'Heavy_Hammer_Swing as shipped in the body .glb (the game\'s bardiche "heavy")'},
               standing=True, solids=[weapon], strict_item=weapon)
if MODE == 'sheet':
    core.render_sheet(st, os.path.join(OUT, '%s_pole_current_sheet.png' % SEX), list(range(0, N, 3)), core.views('pole'))
