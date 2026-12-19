"""Grip class `torch` (owner 2026-12-18): the torch in the LEFT hand held OUT from the body, the forearm raised so the torch
stands upright (flame up) clear of the torso and face; the right arm exactly as the 1h class. Runs the unchanged
meshy_anim/grip_poses.py (female) or grip_poses_x.py (male) with one patch in memory (a `torch` branch in pose_class), so
those files stay untouched. Same arguments as grip_poses.py; use --classes=torch --items=torch:torch --angle=torch:60.
Output actions: `<clip>__torch` and `torch__<clip>__torch`.

blender -b --python tools/blender/char_pipeline/grip_torch.py -- <glb> <out dir> check --classes=torch --clips=... --items=torch:torch --angle=torch:60 --save=<file.blend>
"""
import os, sys
MA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "meshy_anim")
glb = sys.argv[sys.argv.index("--") + 1]
script = os.path.join(MA, "grip_poses_x.py" if "Male Hero" in glb and "Female" not in glb else "grip_poses.py")
src = open(script, encoding="utf-8").read()
HOOK = "def pose_class(P, cls, guard, sol=None):\n"
assert HOOK in src
TORCH_FN = '''
def _torch_ok(P):
    m = P.measure()
    for k, (lo, hi) in (('wrist_dev', (-27, 22)), ('wrist_flex', (-42, 47)), ('arm_twist', (-86, 86)), ('forearm_twist', (-85, 85)),
                        ('elbow_bend', (2, 140)), ('elbow_plane', (-10, 10)), ('elbow_down', (2.5, 99))):
        v = m.get(k + '_Left')
        if v is not None and not (lo <= v <= hi):
            return False
    return P.reach['Left'] <= 0.0


def torch_left(P):
    TU, TF_ = TORCH_ARM['u'], TORCH_ARM['f']
    # the slash turns the chest side-on to the hips: aim the arm in the head's facing frame when it differs by > 30 deg
    hv = P.q('Head') @ FWD; hv = nrm(Vector((hv.x, hv.y, 0.0))); pv = P.q('Hips') @ FWD; pv = nrm(Vector((pv.x, pv.y, 0.0)))
    g0 = getattr(P, 'guard', False); lv0 = getattr(P, '_lv', None)
    if math.degrees(hv.angle(pv)) > 30.0:
        P.guard = True; P._lv = None
    u0, f0 = cv(P, 'Left', *TU), cv(P, 'Left', *TF_)
    set_arm(P, 'Left', u0, f0, UP, curl=62.0, dev=TORCH_ARM['dev'])
    if not _torch_ok(P):
        # the clip's torso turn / arm swing rolled the upper arm past the audit's limit (walk, run: left arm_twist -104..-120):
        # keep the fist where it is and swing the elbow about the shoulder-wrist axis by the smallest angle that brings
        # every left-arm measure inside the limits (a continuous search, so the roll changes smoothly frame to frame)
        L1, L2 = rig.L['Left']
        S = P.pos('LeftArm'); E0 = S + u0 * L1; W = E0 + f0 * L2
        ax = nrm(W - S)
        done = False
        for k in range(2, 121, 2):
            for sg in (1, -1):
                Rm = Matrix.Rotation(sg * math.radians(k), 3, ax)
                E1 = S + Rm @ (E0 - S)
                set_arm(P, 'Left', nrm(E1 - S), nrm(W - E1), UP, curl=62.0, dev=TORCH_ARM['dev'])
                if _torch_ok(P):
                    done = True
                    break
            if done:
                break
        if not done:
            set_arm(P, 'Left', u0, f0, UP, curl=62.0, dev=TORCH_ARM['dev'])
    P.guard = g0; P._lv = lv0


'''
PATCH = TORCH_FN + HOOK + '''    if cls == 'torch':
        pose_class(P, '1h', guard, sol)              # the right arm as the 1h class
        torch_left(P)
        return
'''
src = src.replace(HOOK, PATCH, 1)
KEEP = "            elif clip in KEEP_CLIPS:\n"
assert KEEP in src
src = src.replace(KEEP, KEEP + "                if cls == 'torch': torch_left(P)           # the clip's own right (sword) arm, the left holds the torch\n", 1)
# (forward, out, up) in the level frame: upper arm out and a little forward and down, forearm forward and raised ~25 deg:
# the fist about 25-35 cm out from the side of the body, waist-to-chest height; thumb up, so the 60 deg grip stands the torch upright
src = src.replace("POLE_IDLE1 = ", "TORCH_ARM = {'u': (0.15, 0.78, -0.62), 'f': (0.62, 0.60, 0.40), 'dev': 0.0}\nPOLE_IDLE1 = ", 1)
sys.argv[0] = script
exec(compile(src, script, "exec"), {"__name__": "__main__", "__file__": script})
