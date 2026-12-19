"""The CURRENT bow clip on the branch in 3D: the body's own `Archery_Shot_1` (as shipped in the .glb, 1.0 s), with the bow put in
the left hand the simple way (it follows the hand: thumb up the riser, hand line toward the target) and the string taken by
the right hand whenever the hand is behind the bow on the arrow line. No re-posing: this shows the clip as it is.

  <blender python> tools/blender/anim_rebuild/bow_current.py -- <female|male> <out dir> [check|sheet]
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
S = st.S
CLIP = 'Archery_Shot_1'
act = bpy.data.actions[CLIP]
n_src = int(act.frame_range[1] - act.frame_range[0]) + 1
fps_src = rig.sc.render.fps
N = int(round((n_src - 1) / fps_src * 24)) + 1
poses = []
for f in range(N):
    fs = act.frame_range[0] + f * fps_src / 24.0
    poses.append(rk.Pose.from_frame(rig, CLIP, round(fs)))
bow = core.bow_no_string()
s_top = core.rod('string_top', 0.0016, (0.9, 0.88, 0.8, 1)); s_bot = core.rod('string_bot', 0.0016, (0.9, 0.88, 0.8, 1))
DRAW = 0.53 * S; ARROW_LEN = DRAW + 0.10 * S
arrow = core.make_arrow(ARROW_LEN)
rig.new_action('bow_current', N)
PROPS = {'bow': [], 'string_top': [], 'string_bot': [], 'arrow': []}
STR = []
was_drawn, flew = False, None
for f, P in enumerate(poses):
    rig.key(P, f)
    d, t, n, W = P.hand_axes('Left')
    Zb = nrm(t - d * t.dot(d)); Tb = d
    Xb = nrm(-Tb - Zb * (-Tb).dot(Zb)); Yb = Zb.cross(Xb)
    Mb = Matrix((Xb, Yb, Zb)).transposed().to_4x4(); Mb.translation = W + rk.GRIP_D * d + rk.GRIP_N * n
    rk.key_matrix(bow, Mb, f)
    rest_pt = Mb @ Vector((0, 0, 0.04 * S)); nock_rest = Mb @ Vector(core.BOW_NOCK)
    dR, tR, nR, WR = P.hand_axes('Right')
    hook = WR + dR * 0.085 * S
    v = hook - rest_pt
    along = v.dot(-Tb); lat = (v + Tb * along).length
    drawn = 0.05 < along < 0.8 * S and lat < 0.12 * S
    nock = hook if drawn else nock_rest
    top, bot = Mb @ Vector(core.BOW_TIP), Mb @ Vector((core.BOW_TIP[0], 0, -core.BOW_TIP[2]))
    Mt, Mbt = core.seg_matrix(top, nock), core.seg_matrix(nock, bot)
    rk.key_matrix(s_top, Mt, f); rk.key_matrix(s_bot, Mbt, f)
    if drawn:
        Ma = core.seg_matrix(nock, nock + nrm(rest_pt - nock) * ARROW_LEN); Ma = Matrix.LocRotScale(Ma.to_translation(), Ma.to_quaternion(), Vector((1, 1, 1)))
        was_drawn = True
    elif was_drawn and flew is None or (flew is not None and f - flew < 2):
        flew = f if flew is None else flew
        Ma = Matrix.LocRotScale(rest_pt + Tb * (f - flew + 1) * 1.4, Vector((0, 0, 1)).rotation_difference(Tb), Vector((1, 1, 1)))
    else:
        Ma = Matrix.LocRotScale(Vector((0, 0, -5)), Matrix.Identity(3).to_quaternion(), Vector((1e-3, 1e-3, 1e-3)))
    rk.key_matrix(arrow, Ma, f)
    for k, M in (('bow', Mb), ('string_top', Mt), ('string_bot', Mbt), ('arrow', Ma)):
        PROPS[k].append(M.copy())
    STR.append([list(top), list(nock), list(bot)])
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); rk.material(bpy.context.object, (0.25, 0.24, 0.22, 1))
summ = core.save_clip(st, 'bow_current', OUT, N, PROPS, extra={'string': STR, 'arrow_len': ARROW_LEN, 'source': 'Archery_Shot_1 as shipped in the body .glb'},
                      standing=True, solids=[bow], strict_item=bow)
if MODE == 'sheet':
    core.render_sheet(st, os.path.join(OUT, '%s_bow_current_sheet.png' % SEX), list(range(0, N, 2)), core.views('bow'))
