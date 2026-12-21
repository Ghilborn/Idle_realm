import sys, os, json
import bpy
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "meshy_anim"))
import rigkit as rk
glb, outp = sys.argv[sys.argv.index('--') + 1:][:2]
r = rk.Rig(glb)
D = {}
for act in bpy.data.actions:
    r.arm.animation_data_create(); r.arm.animation_data.action = act
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    rows = {}
    for f in range(f0, f1 + 1, 7):
        r.sc.frame_set(f)
        for n in r.BN:
            if n.endswith(('Arm', 'ForeArm', 'Hand', 'Shoulder')) or n in ('Hips', 'Spine2'):
                pb = r.pb(n)
                rows['%d/%s' % (f, n)] = [list(pb.rotation_quaternion), list(pb.scale), list(pb.location)]
    D[act.name] = rows
json.dump(D, open(outp, 'w'))
