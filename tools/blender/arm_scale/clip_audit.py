"""Audit the model's own clips with the arms as they are: blender -b --python clip_audit.py -- <glb> <out.json> [clip,clip]
Each clip frame is rebuilt as a Pose (exact inverse of apply), keyed, and put through Rig.audit(standing=False).
Writes {clip: [[f, check, side, value], ...]} (all violations)."""
import sys, os, json
import bpy
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "meshy_anim"))
import rigkit as rk
a = sys.argv[sys.argv.index('--') + 1:]
glb, outp = a[0], a[1]
CLIPS = (a[2].split(',') if len(a) > 2 else ['Combat_Stance', 'Run_03', 'Walking', 'Right_Hand_Sword_Slash', 'Shield_Push_Left',
         'Heavy_Hammer_Swing', 'Archery_Shot_1', 'mage_soell_cast_3', 'Dead', 'Sit_and_Drink'])
r = rk.Rig(glb)
res = {}
for c in CLIPS:
    act = bpy.data.actions.get(c)
    if act is None: print('NO CLIP', c); continue
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    frs = list(range(f0, f1 + 1, 2 if f1 - f0 > 70 else 1))
    Ps = [rk.Pose.from_frame(r, act, f) for f in frs]
    r.new_action('aud_' + c, len(frs))
    for i, P in enumerate(Ps): r.key(P, i)
    r.audit(standing=False)
    res[c] = [[b['f'], b['check'], b['side'], round(float(b['value']), 3)] for b in r.last_violations]
    print('CLIP', c, len(frs), 'frames', len(res[c]), 'violations', flush=True)
    json.dump(res, open(outp, 'w'))
