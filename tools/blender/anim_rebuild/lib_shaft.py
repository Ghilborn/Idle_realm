"""Pickaxe mining loop and bardiche chop based on the KayKit Character Animations library (CC0), improved.

  <blender python> tools/blender/anim_rebuild/lib_shaft.py -- <female|male> <out dir> <mine|pole> [check|sheet]

Start: KayKit `Pickaxing` (Rig_Medium_Tools) / `Melee_2H_Attack_Chop` (Rig_Medium_CombatMelee): its trunk, head and leg motion
retargeted (kaykit.py), and its weapon path (the right handslot's position and handle direction, mapped from its shoulders to
ours) used as the prior for our two-hand solver. Improvements over the source: real two-hand grips on our item (pickaxe: left
hand at the butt, right hand sliding up on the lift and down on the swing; bardiche: the owner's 20 % / 50 % grip), elbows down
and out, wrists and forearms inside comfortable limits, arms and weapon kept out of the body (strict mesh check), planted feet,
an impact that lands at speed and stops dead (pick: in a rock placed from the impact), and tighter timing (the source's long
idle at the bottom of each swing is shortened).
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from core import Vector, Matrix, nrm, rk, D
import kaykit
import numpy as np
import bpy

pos, opt = core.args()
SEX, OUT, KIND = pos[0], os.path.abspath(pos[1]), pos[2]
MODE = pos[3] if len(pos) > 3 else 'check'
st = core.Setup(SEX)
rig = st.rig
if KIND == 'mine':
    src = kaykit.Source('tools'); CLIP = 'Pickaxing'
    # output frame -> source time (s): windup top 0, impact 0.47, end of the bottom hold 0.93 (shortened), top again 1.866
    WARP = [(0, 0.0), (5, 0.30), (8, 0.47), (11, 0.62), (14, 0.93), (22, 1.40), (30, 1.866)]
    N, CYC, ITEM = 30, True, 'pickaxe'
    SL = -0.12
    SRK = {0: 0.24, 5: 0.10, 8: -0.02, 11: -0.02, 14: 0.04, 22: 0.20, 30: 0.24}
    IMPACT, STRIKE = 8, (8, 9, 10, 11)
    item_pts = [-0.15, 0.0, 0.15, 0.3, 0.45, 0.6]
    st.arm_margin = 0.026                    # upper arms a little further off the chest and lats (broad male body)
else:
    src = kaykit.Source('melee'); CLIP = 'Melee_2H_Attack_Chop'
    WARP = [(0, 0.0), (10, 0.41), (14, 0.61), (19, 0.80), (22, 0.95), (25, 1.10), (33, 1.40), (36, 1.63)]
    N, CYC, ITEM = 37, False, 'bardiche'
    BUTT, TOP = -0.596, 1.104
    LEN = TOP - BUTT
    SR_, SL = BUTT + 0.20 * LEN, BUTT + 0.50 * LEN
    SRK = None
    IMPACT, STRIKE = 22, (22, 23, 24)
    item_pts = [BUTT + 0.02, BUTT + 0.10, BUTT + 0.18, BUTT + 0.26, BUTT + 0.4, 0.0, 0.4, 0.7, 0.9, TOP - 0.05]
    st.item_margin = 0.055                   # shaft thickness plus a finger's width off the belly and thigh
    st.hand_margin = 0.065
    st.arm_margin = 0.032 if SEX == 'male' else 0.015   # the male's broad chest and lats: upper arms further off
RT = kaykit.Retarget(st, src)


def tsrc(f):
    for (a, ta), (b, tb) in zip(WARP, WARP[1:]):
        if a <= f <= b:
            u = (f - a) / (b - a)
            return ta + (tb - ta) * u
    return WARP[-1][1]


fr0 = src.sample(CLIP, tsrc(0))
FEET = RT.feet_from(fr0)
raw = []
def bump(f, a, b, c, d):
    return float(np.interp(f, [a, b, c, d], [0, 1, 1, 0]))


for f in range(N):
    fr = src.sample(CLIP, tsrc(f))
    P = RT.body(fr, None)
    if KIND == 'mine':          # improve: bend further over the rock at the strike (the source hits at chest height)
        kaykit.lean_more(P, 14 * bump(f, 4, 8, 12, 16), 0.06 * bump(f, 4, 8, 12, 16))
    else:                       # improve: fold over the blow so the lead hand reaches its grip (the source is a short-armed chibi)
        kaykit.lean_more(P, 10 * bump(f, 17, 21, 25, 31), 0.10 * bump(f, 17, 21, 25, 31))
    for s_ in rk.SIDES:
        P.leg(s_, FEET[s_][0], FEET[s_][1])
    Rr, pr = fr['handslot.r']
    H = nrm(Rr.col[1])
    G = RT.point(pr, P, fr)                    # the source's right-hand grip, mapped
    if KIND == 'mine':
        G = G + Vector((0, -0.04, -0.16)) * bump(f, 4, 8, 12, 16)
    raw.append((P, G, H))
# smooth the mapped path a little (the source is keyed sparsely; our solver wants a continuous prior)
frames = []
for f in range(N):
    P, G, H = raw[f]
    if KIND == 'mine':
        sR = float(np.interp(f, sorted(SRK), [SRK[k] for k in sorted(SRK)]))
        O = G - H * sR
        F = Vector((1, 0, 0)).cross(H)
        w = 1200.0 if IMPACT <= f <= 11 else 250.0
    else:
        sR = SR_
        O = G - H * sR
        # the lead hand slides down toward the rear hand through the blow (and back up in the recovery)
        frames_sl = SL - 0.12 * LEN * bump(f, 18, 21, 25, 32)
        NSW = nrm(Vector((0.9, 0.1, 0.4)))
        F = nrm(NSW.cross(H))
        w = 150.0
    frames.append(dict(P=P, O=O, H=H, F=F, wO=(180.0 if KIND == 'pole' else w), sR=sR, sL=(frames_sl if KIND == 'pole' else SL), Hfree=(0.003 if KIND == 'pole' else 0.0)))
if KIND == 'mine':     # the pick rests in the rock from the impact to the end of the hold: one O and H there
    for f in range(IMPACT + 1, 12):
        frames[f]['O'], frames[f]['H'], frames[f]['F'] = frames[IMPACT]['O'], frames[IMPACT]['H'], frames[IMPACT]['F']
grips = lambda f: {'Right': frames[f]['sR'], 'Left': frames[f]['sL']}
sol = core.solve_shaft_frames(st, frames, item_pts, grips, strike=STRIKE)
weapon = core.voxmesh.build(ITEM, ITEM)
name = 'mine_lib' if KIND == 'mine' else 'pole_lib'
rig.new_action(name, N)
MATS = []
for f, (P, O, x) in enumerate(sol):
    rig.key(P, f)
    M = st.item_matrix(O, frames[f]['H'], frames[f]['F'])
    rk.key_matrix(weapon, M, f)
    MATS.append(M)
extra = {'source': 'KayKit Character Animations 1.1 (CC0) %s' % CLIP}
solids = [weapon]
if KIND == 'mine':
    tip = MATS[IMPACT] @ Vector((0.23, 0, 0.60))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.28 * st.S, location=(tip.x, tip.y - 0.10 * st.S, tip.z - 0.26 * st.S))
    rock = bpy.context.object; rock.name = 'rock'; rock.scale = (1.25, 1.0, 0.95); rk.material(rock, (0.38, 0.36, 0.34, 1))
    extra['rock'] = [list(rock.location), list(rock.scale), 0.28 * st.S]
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); rk.material(bpy.context.object, (0.25, 0.24, 0.22, 1))
summ = core.save_clip(st, name, OUT, N, {ITEM: MATS}, extra=extra, planted={s: FEET[s][0] for s in rk.SIDES}, standing=True,
                      solids=solids, strike=STRIKE, strict_item=weapon)
if MODE == 'sheet':
    core.render_sheet(st, os.path.join(OUT, '%s_%s_sheet.png' % (SEX, name)), list(range(0, N, 3)), core.views('mine'))
