"""Mining and chopping swing (owner-approved v3, docs/plans/swing_mine_chop.md): torch in the left hand, pickaxe or wood axe in the right.
blender -b --python swing_work.py -- female|male check|render pick|axe   (female: CP_BODY=longarm)
The pick is designed (grip G, handle angle a; the point leads the arc) and the right hand is solved FROM it with the
grip offset measured on the slash clip's ready frame (pick rolled in the grip so its point lies in the hammer plane);
the torch hand keeps the slash clip's grip and upright torch, carried by the chest; feet planted, stance fixed.
Timing (24 fps, 30 frames, loop): ready 0, lift 0-10, cocked hold 10-12, accelerating blow 12-16, IMPACT 16 (one
frame), rebound 17, draw-back 18-26, settle 27-29.
"""
import sys, os, math
sys.path.insert(0, "A:/IdleRealm/tools/blender/meshy_anim")
import rigkit as rk, strict_audit as SA
import bpy
from mathutils import Vector, Matrix, Quaternion
from rigkit import nrm, swing_dir, Rz

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = "A:/IdleRealm/art_src/characters/anim/swing"   # torch pose source (*_tp.blend)
sex, mode, tool = (sys.argv[sys.argv.index('--') + 1:] + ['pick'])[:3]
GLB = {'female': "A:/IdleRealm/art_src/characters/female/working/Rigged_Female_longarm.glb",
       'male': "A:/IdleRealm/reference_art/characters/Meshy/Outputs/Male Hero/Rigged Male with Animations.glb"}[sex]
rig = rk.Rig(GLB); arm = rig.arm; sc = rig.sc
with bpy.data.libraries.load(os.path.join(SRC, '%s_tp.blend' % sex)) as (s, d):
    want = ['Right_Hand_Sword_Slash__torch', 'pickaxe__Right_Hand_Sword_Slash__torch', 'torch__Right_Hand_Sword_Slash__torch']
    d.actions = [n for n in s.actions if n in want]
acts = {a.name.split('__')[0]: a for a in d.actions}
with bpy.data.libraries.load("A:/IdleRealm/art_src/characters/items/working/items_sized.blend") as (s, d):
    d.objects = ['pickaxe', 'torch', 'wood_axe']
items = {}
for o in d.objects:
    sc.collection.objects.link(o); o.parent = None; o.rotation_mode = 'QUATERNION'; items[o.name.split('.')[0]] = o
pick, torch, axe = items['pickaxe'], items['torch'], items['wood_axe']
for o in (pick, axe):
    o.hide_render = False



def use(owner, act):
    owner.animation_data_create(); owner.animation_data.action = act
    if act.slots: owner.animation_data.action_slot = act.slots[0]


def bone_world(name):
    pb = rig.pb(name)
    return arm.matrix_world @ pb.matrix


# ---------------------------------------------------------------- the slash clip's ready frame: grips
use(arm, acts['Right_Hand_Sword_Slash']); use(pick, acts['pickaxe']); use(torch, acts['torch'])
sc.frame_set(0); bpy.context.view_layer.update()
Z = Vector((0, 0, 1))
HR, HL = bone_world('RightHand'), bone_world('LeftHand')
Mp, Mt = pick.matrix_world.copy(), torch.matrix_world.copy()
# torch upright (as trim.py): tilt at most 22 deg
ax = Mt.to_3x3() @ Z; th = math.degrees(ax.angle(Z))
if th > 22.0:
    R = Quaternion(ax.cross(Z).normalized(), math.radians(th - 22.0)).to_matrix().to_4x4()
    Mt = Matrix.Translation(Mt.translation) @ R @ Matrix.Translation(-Mt.translation) @ Mt
offT = HL.inverted() @ Mt
P0 = rk.Pose.from_frame(rig, acts['Right_Hand_Sword_Slash'], 0)
print('CHK from_frame wrist R', tuple(round(x, 3) for x in P0.pos('RightHand')), 'blender', tuple(round(x, 3) for x in HR.translation))
# roll the pick in the grip so its head (local X) lies in the hammer plane of the hand (the point leads like a hammer face)
d_, t_, n_, W_ = P0.hand_axes('Right')
c, s_ = math.cos(math.radians(rk.GRIP_ANGLE)), math.sin(math.radians(rk.GRIP_ANGLE))
h = nrm(Mp.to_3x3() @ Z)
Fw = nrm(s_ * d_ - c * t_); Fw = nrm(Fw - h * Fw.dot(h))
X = nrm(Mp.to_3x3() @ Vector((1, 0, 0)))
roll = math.atan2(X.cross(Fw).dot(h), X.dot(Fw))
print('PICK roll in grip %.1f deg' % math.degrees(roll))
G0 = Mp.translation.copy()
Mp = Matrix.Translation(G0) @ Matrix.Rotation(roll, 4, h) @ Matrix.Translation(-G0) @ Mp
offP = HR.inverted() @ Mp
offP3 = offP.to_3x3().normalized()
# left wrist relative to the left shoulder, and the left hand's world rotation (torch upright)
offL = P0.pos('LeftHand') - P0.pos('LeftArm')
QL0 = P0.Q['LeftHand'].copy()
for o in (arm, pick, torch):
    o.animation_data.action = None
for pb in arm.pose.bones:
    pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)

# ---------------------------------------------------------------- design
N = 30
ARMLEN = sum(rig.L['Right'])
AS = ARMLEN / 0.548
AZ = rig.RH['LeftFoot'].z
FEET = {'Left': (Vector((0.14, -0.10, AZ)), 10.0), 'Right': (Vector((-0.17, 0.12, AZ)), -16.0)}
# diagonal side swing driven by the trunk: G grip relative to the posed right shoulder (design m, scaled by arm
# length), H handle direction, F the leading side of the head (pick point / axe edge); orthonormalised per frame
def k(G, H, F, lean, yaw, dip, hp=6.0, rcr=0.0, rcf=0.0, sb=0.0):
    F = F if F is not None else tuple(Vector((1, 0, 0)).cross(nrm(Vector(H))))
    return dict(G=G, H=H, F=F, lean=float(lean), yaw=float(yaw), dip=float(dip), hp=float(hp), rcr=rcr, rcf=rcf, sb=float(sb))
K = {
    0:  k((-0.12, -0.16, -0.52), (-0.08, -0.85, -0.53), None, 3, 0, 0.0, 8),
    4:  k((-0.19, -0.14, -0.24), (-0.45, -0.35, 0.82), (0.1, -0.7, -0.7), 4, -14, 0.005, 6, 0.05, 0.0),
    8:  k((-0.20, 0.02, 0.05), (-0.45, 0.35, 0.82), (0.25, -0.85, 0.2), -2, -30, 0.0, 3, 0.14, -0.04),
    10: k((-0.18, 0.08, 0.12), (-0.40, 0.60, 0.70), (0.3, -0.55, 0.65), -5, -38, 0.0, 2, 0.18, -0.06),
    12: k((-0.18, 0.10, 0.13), (-0.38, 0.65, 0.66), (0.3, -0.52, 0.68), -6, -40, 0.0, 2, 0.19, -0.06),
    13: k((-0.20, 0.03, 0.10), (-0.50, 0.45, 0.74), (0.3, -0.7, 0.6), -2, -33, 0.01, 3, 0.17, -0.04),
    14: k((-0.18, -0.15, 0.00), (-0.55, -0.10, 0.83), (0.45, -0.85, 0.2), 8, -16, 0.035, 5, 0.12, 0.02),
    15: k((-0.14, -0.28, -0.02), (-0.55, -0.45, 0.70), (0.60, -0.55, 0.10), 18, 5, 0.065, 8, 0.06, 0.08),
    16: k((0.02, -0.42, -0.21), (-0.35, -0.90, 0.10), (0.55, -0.25, -0.65), 28, 25, 0.095, 10, 0.02, 0.14),
    17: k((-0.02, -0.36, -0.15), (-0.30, -0.80, 0.45), (0.55, -0.30, -0.60), 22, 18, 0.08, 9, 0.04, 0.10),
    18: k((-0.10, -0.27, -0.24), (-0.45, -0.72, 0.50), (0.4, -0.25, -0.85), 18, 14, 0.065, 9, 0.03, 0.07),
    20: k((-0.13, -0.21, -0.36), (-0.35, -0.85, 0.30), None, 13, 8, 0.04, 8, 0.02, 0.04),
    23: k((-0.13, -0.18, -0.46), (-0.20, -0.95, -0.10), None, 7, 3, 0.015, 8, 0.0, 0.02),
    26: k((-0.12, -0.16, -0.52), (-0.06, -0.86, -0.50), None, 4, 0, 0.003, 8),
    28: k((-0.12, -0.16, -0.53), (-0.08, -0.83, -0.56), None, 3, 0, 0.0, 8),
}
T = rk.Keys(K, N, holds={10, 12, 16}, cyclic=True)
IMPACT = 16


def pole_search(P, side, W, d, t, base_pole, span=100, step=10):
    """elbow pole around the shoulder-wrist axis: wrist limits, elbow hangs, arm out of the body"""
    S = P.pos(side + 'Arm'); ax = nrm(W - S)
    b = nrm(base_pole - ax * base_pole.dot(ax)); c2 = ax.cross(b)
    best = None
    for ang in range(-span, span + 1, step):
        a = math.radians(ang)
        pole = math.cos(a) * b + math.sin(a) * c2
        Q = dict(P.Q)
        P.arm(side, W, pole); P.hand(side, d, t)
        m = P.measure()
        cost = 0.0
        for key, (lo, hi) in (('wrist_dev', (-24, 20)), ('wrist_flex', (-38, 42)), ('forearm_twist', (-75, 75)), ('arm_twist', (-80, 80))):
            v = m['%s_%s' % (key, side)]
            cost += max(0, lo - v, v - hi) ** 2 * 4 + 0.02 * v * v
        ed = m['elbow_down_' + side]
        if ed != 99.0:
            cost += max(0, 3.0 - ed) ** 2 * 30
        E = P.pos(side + 'ForeArm')
        vols = P.volumes()
        for p in (E, (E + S) * 0.5, (E + W) * 0.5, W):
            cl, _ = P.clearance(p, vols)
            cost += max(0, (0.10 if sex == 'male' else 0.07) - cl) ** 2 * 4e5
        cost += 0.002 * ang * ang
        if best is None or cost < best[0]:
            best = (cost, pole, ang)
        P.Q = Q
    P.arm(side, W, best[1]); P.hand(side, d, t)
    return best


def item_matrix(G, H, F):
    Y = H.cross(F)
    M = Matrix((F, Y, H)).transposed().to_4x4()
    M.translation = G
    return M


def build(f):
    kk = T.all(f)
    P = rig.pose()
    lean, yaw = kk['lean'], kk['yaw']
    P.torso(lean=lean, yaw=yaw, side_bend=kk['sb'], hip_shift=(0.0, 0.0028 * lean, -kk['dip'] - 0.015), head_pitch=kk['hp'])
    P.clavicle('Right', kk['rcr'], kk['rcf'])
    for sd in rk.SIDES:
        P.leg(sd, FEET[sd][0], FEET[sd][1])
    # right: pick leads, hand from the grip offset
    S = P.pos('RightArm')
    G = S + Vector(kk['G']) * AS
    H = nrm(Vector(kk['H'])); F = Vector(kk['F'])
    F = nrm(F - H * F.dot(H))
    M = item_matrix(G, H, F)
    Rh = M.to_3x3() @ offP3.inverted()
    Qh = Rh @ rig.RR['RightHand'].transposed()
    W = G - Rh @ offP.translation
    d, t = Qh @ rig.HAND0['Right'], Qh @ rig.THUMB0['Right']
    br = pole_search(P, 'Right', W, d, t, Vector((-0.5, 0.4, -1.0)))
    P.fist('Right')
    # left: torch hand carried by the chest's yaw (stays upright)
    Ry = Rz(math.radians(yaw * 0.7))
    WL = P.pos('LeftArm') + Ry @ offL
    QL = Ry @ QL0
    dl, tl = QL @ rig.HAND0['Left'], QL @ rig.THUMB0['Left']
    bl = pole_search(P, 'Left', WL, dl, tl, Vector((0.7, 0.3, -1.0)))
    P.fist('Left')
    return P, M, br, bl


rig.new_action('mine_v3', N)
ITEM = axe if tool == 'axe' else pick
(pick if tool == 'axe' else axe).hide_render = True
MP, MT = [], []
for f in range(N):
    P, M, br, bl = build(f)
    m = rig.key(P, f)
    MP.append(M); rk.key_matrix(ITEM, M, f)
    sc.frame_set(f); bpy.context.view_layer.update()
    Mt_ = bone_world('LeftHand') @ offT
    rk.key_matrix(torch, Mt_, f); MT.append(Mt_)
    print('F%02d poleR %4d (%.1f) poleL %4d (%.1f) reachR %.3f reachL %.3f' % (f, br[2], br[0], bl[2], bl[0], m['reach_Right'], m['reach_Left']))
# fix the pick's interpolation to the keys (constant per frame keys are enough: only integer frames are drawn)
if mode == 'bake':       # batch source: the arm action and the tool's and torch's per-frame matrices
    sys.path.insert(0, os.path.join(HERE, '..', 'anim_rebuild'))
    import weapons_lib
    weapons_lib.bake(rig, sex, 'swing_axe' if tool == 'axe' else 'swing', N, {('wood_axe' if tool == 'axe' else 'pickaxe'): MP, 'torch': MT})
    sys.exit(0)
# ---------------------------------------------------------------- the wall, from the impact
def world_pts(o, M):
    return [M @ v.co for v in o.data.vertices]
for f in range(12, 20):
    hp_ = MP[f] @ Vector((0, 0, 0.6)); v_ = hp_ - MP[f - 1] @ Vector((0, 0, 0.6)); Fx = MP[f].to_3x3() @ Vector((1, 0, 0))
    print('HEAD f%02d %s vel %s F %s' % (f, tuple(round(x, 2) for x in hp_), tuple(round(x, 2) for x in v_), tuple(round(x, 2) for x in Fx)))
Fi = nrm(MP[IMPACT].to_3x3() @ Vector((1, 0, 0)))
Vi = nrm(MP[IMPACT] @ Vector((0, 0, 0.6)) - MP[IMPACT - 1] @ Vector((0, 0, 0.6)))
Ft = Fi + Vi
co = world_pts(ITEM, MP[IMPACT])
tip = max(co, key=lambda v: v.dot(Fi))
print('TIP at impact', tuple(round(x, 3) for x in tip), 'lead dir', tuple(round(x, 2) for x in Fi))
if tool == 'axe':
    R0 = 0.17
    fh = nrm(Vector((Ft.x, Ft.y, 0)))
    c = tip + fh * (R0 - 0.012); c.z = 0
    bpy.ops.mesh.primitive_cylinder_add(radius=R0, depth=2.4, location=(c.x, c.y, 1.2), vertices=32)
    wall = bpy.context.object; wall.name = 'trunk'; rk.material(wall, (0.36, 0.25, 0.16, 1))
    inside = lambda v: (Vector((v.x, v.y, 0)) - c).length < R0
else:
    fh = nrm(Vector((Ft.x, Ft.y, 0)))
    p0 = tip + fh * 0.008
    c = p0 + fh * 0.15; c.z = 0.95
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    wall = bpy.context.object; wall.name = 'wall'; wall.scale = (0.9, 0.3, 1.9); rk.material(wall, (0.30, 0.27, 0.25, 1))
    wall.rotation_euler = (0, 0, math.atan2(fh.x, -fh.y))
    print('WALL turned %.1f deg' % math.degrees(math.atan2(fh.x, -fh.y)))
    side = fh.cross(Vector((0, 0, 1)))
    inside = lambda v: (v - p0).dot(fh) > 0 and abs((v - p0).dot(side)) < 0.45
for f in range(N):
    n_in = sum(1 for v in world_pts(ITEM, MP[f]) if inside(v))
    n_t = sum(1 for v in world_pts(torch, MT[f]) if inside(v))
    print('TARGET f%02d tool verts inside %d torch %d' % (f, n_in, n_t))
viol = rig.audit(planted={sd: FEET[sd][0] for sd in rk.SIDES}, standing=True, solids=[ITEM, torch, wall])
print('JOINT AUDIT', 'PASS' if not viol else 'FAIL %d' % len(viol))
for nm, o in ((tool, ITEM), ('torch', torch)):
    bad, st = SA.check(rig, o, range(N), '%s %s' % (sex, nm))
    for x in bad: print('BAD', nm, x)
if mode != 'render':
    sys.exit(0)
out = os.path.join("A:/IdleRealm/build/anim_new/swing", '%s_%s' % (tool, sex))
os.makedirs(out, exist_ok=True)
for vn, dv in {'front': (-0.35, -1, 0.2), 'side': (-1, 0, 0.12), 'back': (-0.55, 0.85, 0.25)}.items():
    wall.hide_render = vn == 'front'
    rig.camera(Vector(dv), 3.0, Vector((0, -0.55, 1.05)), res=(400, 400))
    for f in range(N):
        sc.frame_set(f); sc.render.filepath = os.path.join(out, '%s_%03d.png' % (vn, f)); bpy.ops.render.render(write_still=True)
print('V3 DONE', tool, sex, N)
