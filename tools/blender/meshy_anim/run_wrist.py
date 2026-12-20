"""Corrected run: the wrists straightened (owner round 4, 2026-12-15: "fix the hand angle in the run animation").
The model's own Run_03 keeps the hands cocked about 25 deg out of line with the forearm. This writes a NEW action
`<clip>_wrist` (the source clip is never touched): every frame is the clip's own pose (Pose.from_frame), with each
hand re-posed through Pose.hand so the hand line runs along the forearm (plus `--flex` deg toward the palm, a relaxed
hand), the thumb side kept. Legs, trunk, head, arms and forearms stay the clip's own.

blender -b --python tools/blender/meshy_anim/run_wrist.py -- <glb> <out dir> check|stills [--clips=Run_03] [--flex=6]
    [--keep=0.0] [--save=<lib.blend>]
--keep: share of the clip's own wrist angle that stays (0 = straight, 0.3 = a third of the cock left).
"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rigkit as rk
from rigkit import nrm, D
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
GLB, OUT, MODE = argv[0], os.path.abspath(argv[1]), argv[2] if len(argv) > 2 else 'check'
opt = {k: v for k, v in (a[2:].split('=', 1) for a in argv[3:] if a.startswith('--') and '=' in a)}
CLIPS = opt.get('clips', 'Run_03').split(',')
FLEX = float(opt.get('flex', 6.0)); KEEP = float(opt.get('keep', 0.0))
rig = rk.Rig(GLB)
problems = rig.check()
if problems:
    print("RIG problems:", problems)


def straighten(P):
    for s in rk.SIDES:
        d0, t0, n0, W = P.hand_axes(s)
        fdir = nrm(W - P.pos(s + 'ForeArm'))              # forearm line, elbow -> wrist
        n = fdir.cross(t0) if s == 'Right' else t0.cross(fdir)    # palm side (same convention as hand_axes)
        n = nrm(n)
        # own flex/deviation: the hand line's offset from the forearm line, kept by KEEP
        want = nrm(fdir * math.cos(D(FLEX)) + n * math.sin(D(FLEX)))
        d = nrm(want * (1 - KEEP) + d0 * KEEP)
        t = t0 - d * t0.dot(d)
        P.hand(s, d, nrm(t), twist_share=0.0)


VIEWS = {'front': (Vector((0, -1, 0.12)), 2.3, Vector((0, 0, 1.0))),
         'side': (Vector((-1, 0, 0.12)), 2.3, Vector((0, 0, 1.0))),
         'left': (Vector((1, 0, 0.12)), 2.3, Vector((0, 0, 1.0)))}
STILL = [0, 5, 10, 14]
for clip in CLIPS:
    n = int(bpy.data.actions[clip].frame_range[1]) + 1
    rig.new_action(clip + '__base', n)
    for f in range(n):
        rig.key(rk.Pose.from_frame(rig, clip, f), f)
    rig.audit(standing=False, solids=()); bb = rig.last_violations
    base = {(b['f'], b['check'], b['side']): b['value'] for b in bb}
    print("WRIST base %s: %d faults %s" % (clip, len(bb), sorted({(b['check'], b['side']) for b in bb})), flush=True)
    name = clip + '_wrist'
    rig.new_action(name, n)
    for f in range(n):
        P = rk.Pose.from_frame(rig, clip, f)
        straighten(P)
        rig.key(P, f)
    rig.audit(standing=False, solids=()); bad = rig.last_violations
    own = [b for b in bad if (b['f'], b['check'], b['side']) in base and abs(b['value']) <= abs(base[(b['f'], b['check'], b['side'])]) + 2.0]
    ours = [b for b in bad if b not in own]
    for b in ours[:10]:
        print("  VIOL", b)
    wd = [abs(m['wrist_dev'][i]) for m in rig.log for i in (0, 1)] if rig.log and 'wrist_dev' in rig.log[0] else []
    print("WRIST %s: %s (%d own-clip faults %s)" % (name, "PASS" if not ours else "FAIL %d" % len(ours), len(own),
          sorted({(b['check'], b['side']) for b in own})), flush=True)
    if MODE == 'stills':
        for nm in (clip + '__base', name):
            rig.arm.animation_data.action = bpy.data.actions[nm]
            d = os.path.join(OUT, nm)
            rig.sc.render.resolution_percentage = 100
            rig.render(d, STILL, {k: (v[0], v[1], v[2]) for k, v in VIEWS.items()})
if opt.get('save'):
    keep_ = {a for a in bpy.data.actions if a.name.endswith('_wrist')}
    os.makedirs(os.path.dirname(os.path.abspath(opt['save'])), exist_ok=True)
    bpy.data.libraries.write(os.path.abspath(opt['save']), keep_, fake_user=True)
    print("SAVED", opt['save'])
