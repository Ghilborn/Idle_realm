"""Measure and render the arm length: blender -b --python verify.py -- <male|female> <glb> <tag> <outdir>
Writes <outdir>/<tag>_<sex>_{hang_front,hang_se,tpose,bent_se,bent_side,stance_front,stance_se}.png and prints
MEAS json: crotch / mid-thigh / true fingertip z (mesh, evaluated), as a fraction of height."""
import sys, os, json, math
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "meshy_anim"))
import rigkit as rk
sex, glb, tag, out = sys.argv[sys.argv.index('--') + 1:][:4]
os.makedirs(out, exist_ok=True)
r = rk.Rig(glb)
RH = r.RH; H = r.height
mw = r.body.matrix_world
co = [mw @ v.co for v in r.body.data.vertices]
zmin = min(c.z for c in co)
def centre(z): return any(abs(c.x) < 0.012 and abs(c.z - z) < 0.01 for c in co)
z = RH['Hips'].z
while centre(z): z -= 0.005
crotch = z + 0.005
knee = RH['RightLeg'].z
mid = (crotch + knee) / 2
gname = {g.index: g.name.split(':')[-1] for g in r.body.vertex_groups}
hand_vs = {s: [v.index for v in r.body.data.vertices if sum(g.weight for g in v.groups if gname[g.group].startswith(s + 'Hand')) > 0.5] for s in rk.SIDES}

def tip(s):
    dg = bpy.context.evaluated_depsgraph_get(); ev = r.body.evaluated_get(dg).data
    pts = [r.body.matrix_world @ ev.vertices[i].co for i in hand_vs[s]]
    return min(pts, key=lambda p: p.z)

def lines():
    for o in [o for o in bpy.data.objects if o.name.startswith('L_')]: bpy.data.objects.remove(o)
    for nm, zz, col in (('crotch', crotch, (1, 0, 0, 1)), ('mid', mid, (0, .7, 0, 1)), ('tip', MEAS['tip_z'], (0, 0, 1, 1))):
        rk.box('L_' + nm, (0.45, 0.002, 0.002), (0, 0.6, zz), col)

def shot(name, view, tgt=None, scale=None):
    tgt = tgt or Vector((0, 0, H / 2)); scale = scale or H * 1.15
    r.camera(Vector(view), scale, tgt, res=(600, 900))
    bpy.context.scene.render.filepath = '%s/%s_%s_%s.png' % (out, tag, sex, name)
    bpy.ops.render.render(write_still=True)

def setpose(P):
    a = r.new_action('s', 1); r.key(P, 0); bpy.context.scene.frame_set(0)

MEAS = {'H': H}
def hang():
    P = r.pose(); ua, fa = r.L['Right']
    for s in rk.SIDES:
        sg = -1 if s == 'Right' else 1; S = P.pos(s + 'Arm')
        P.arm(s, S + Vector((sg * 0.03, 0.0, -(ua + fa) * 0.995)), Vector((0, 1, 0)))
        P.hand(s, Vector((0, 0, -1)), Vector((0, -1, 0)))
    return P
setpose(hang())
t = tip('Right')
MEAS.update(shoulder_z=RH['RightArm'].z, crotch=crotch, mid=mid, knee=knee, tip_z=t.z, ua=r.L['Right'][0], fa=r.L['Right'][1],
            tip_over_H=t.z / H, mid_over_H=mid / H, crotch_over_H=crotch / H, tip_minus_mid_cm=(t.z - mid) * 100,
            shoulder_to_tip=RH['RightArm'].z - t.z, shoulder_to_tip_over_H=(RH['RightArm'].z - t.z) / H)
print('MEAS', json.dumps({k: round(v, 4) for k, v in MEAS.items()}))
lines()
shot('hang_front', (0, -1, 0)); shot('hang_se', (1, -1, 0.0))
# crop zoom on the hand/thigh: wider scale on lower body
shot('hang_front_low', (0, -1, 0), Vector((0, 0, H * 0.4)), H * 0.55)
for o in [o for o in bpy.data.objects if o.name.startswith('L_')]: bpy.data.objects.remove(o)
# raw clip stance (the Meshy Combat_Stance frame 0) tip
for act in bpy.data.actions:
    if act.name == 'Combat_Stance': 
        P = rk.Pose.from_frame(r, act, 1); r.arm.animation_data.action = None
        P.apply(); a = r.new_action('t', 1); r.key(P, 0); bpy.context.scene.frame_set(0)
        MEAS['stance_tip_z'] = tip('Right').z; print('MEAS stance_tip_over_H', round(tip('Right').z / H, 4), 'minus mid cm', round((tip('Right').z - mid) * 100, 1))
        shot('stance_front', (0, -1, 0)); shot('stance_se', (1, -1, 0))
# T pose, bent elbow
r.arm.animation_data_create(); r.arm.animation_data.action = None
P = r.pose(); setpose(P); shot('tpose', (0, -1, 0), Vector((0, 0, H * .62)), H * .8)
shot('tpose_top', (0, -0.05, 1), Vector((0, 0, H * .7)), H * 1.0)
P = r.pose(); ua, fa = r.L['Right']
for s in rk.SIDES:
    sg = -1 if s == 'Right' else 1; S = P.pos(s + 'Arm')
    P.arm(s, S + Vector((sg * 0.12, -(ua + fa) * 0.55, (ua + fa) * 0.15)), Vector((sg * 0.5, 1, -0.3)))
    P.hand(s, Vector((sg * 0.1, -1, 0)).normalized(), Vector((0, 0, 1)))
setpose(P); shot('bent_se', (1, -1, 0.15), Vector((0, -0.1, H * .7)), H * .8); shot('bent_side', (1, 0, 0), Vector((0, -0.1, H * .7)), H * .8)
shot('bent_front', (0, -1, 0), Vector((0, 0, H * .7)), H * .8)
# arms raised forward and overhead
P = r.pose()
for s in rk.SIDES:
    sg = -1 if s == 'Right' else 1; S = P.pos(s + 'Arm')
    P.arm(s, S + Vector((sg * 0.05, -0.1, (ua + fa) * 0.98)), Vector((sg * 0.6, 0.3, 0)))
setpose(P); shot('up_se', (1, -1, 0.1), Vector((0, 0, H * .75)), H * .8); shot('up_front', (0, -1, 0), Vector((0, 0, H * .75)), H * .8)
json.dump(MEAS, open('%s/%s_%s_meas.json' % (out, tag, sex), 'w'))
