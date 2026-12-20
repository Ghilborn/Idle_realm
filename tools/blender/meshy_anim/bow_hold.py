"""Bow shoot with a longer hold at full draw (owner 2026-12-19). Runs the unchanged grip_poses.py (female) / grip_poses_x.py
(male) with patches in memory (those files stay untouched): the source frames of the draw plateau are held for BH_EXTRA extra
frames (the string hand stays at the face, a tiny tremble blends it with the frame before), everything else as before,
including the retime blends to the stance. Same arguments as grip_poses.py.

env: BH_B = last draw frame of the source clip (the held one), BH_EXTRA = extra frames (default 6), BH_AMP = tremble weight
(default 0.18), BH_PROBE=1 prints the string-hand / bow-hand distance of every source frame.

blender -b --python tools/blender/meshy_anim/bow_hold.py -- <glb> <out> stills --classes=bow --clips=Archery_Shot_1 --items=bow:bow --retime=1 ...
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
glb = sys.argv[sys.argv.index("--") + 1]
script = os.path.join(HERE, "grip_poses_x.py" if "Male Hero" in glb and "Female" not in glb else "grip_poses.py")
src = open(script, encoding="utf-8").read()
A = "        n = IDLE_SPAN[clip] + 1 if clip in IDLE_SPAN else int(src.frame_range[1]) + 1\n        guard = clip == 'Combat_Stance'\n"
assert A in src
BHE = int(os.environ.get("BH_EXTRA", "6")); BHB = int(os.environ.get("BH_B", "-1"))
src = src.replace(A, A + "        n0_ = n\n        if clip == 'Archery_Shot_1' and %d >= 0:\n            n = n + %d\n" % (BHB, BHE), 1)
B = "            P = rk.Pose.from_frame(rig, clip, f); P.guard = guard; P.idle = clip in IDLE_SPAN\n"
assert B in src
src = src.replace(B, "            fs_ = f if not (clip == 'Archery_Shot_1' and %d >= 0) else (f if f <= %d else %d if f <= %d else f - %d)\n"
                  "            P = rk.Pose.from_frame(rig, clip, fs_); P.guard = guard; P.idle = clip in IDLE_SPAN\n" % (BHB, BHB, BHB, BHB + BHE, BHE), 1)
C = "        outs = posed\n"
assert C in src
HOOK = '''        if clip == 'Archery_Shot_1':
            if os.environ.get('BH_PROBE'):
                for f_, P_ in enumerate(posed):
                    r_, l_ = P_.pos('RightHand'), P_.pos('LeftHand')
                    print("BHPROBE f%02d hands %.3f  R(%.2f %.2f %.2f) L(%.2f %.2f %.2f)" % (f_, (r_ - l_).length, r_.x, r_.y, r_.z, l_.x, l_.y, l_.z), flush=True)
            if BHB_ >= 0:
                import math as _m
                amp_ = float(os.environ.get('BH_AMP', '0.18'))
                for k_ in range(1, BHE_ + 1):
                    w_ = amp_ * abs(_m.sin(1.1 * k_ + 0.4))
                    posed[BHB_ + k_] = RTM.blend_pose(posed[BHB_], posed[BHB_ - 1], w_)
                print("BHHOLD source frame %d held %d extra frames (n %d -> %d)" % (BHB_, BHE_, n0_, n), flush=True)
'''.replace('BHB_', str(BHB)).replace('BHE_', str(BHE))
src = src.replace(C, HOOK + C, 1)
STRICT_HOOK = '''        rig.audit(standing=False, solids=items); bad = rig.last_violations
        if os.environ.get('GP_STRICT'):
            sys.path.insert(0, HERE)
            import strict_audit as SA_
            sb_, _ = SA_.check(rig, items[0] if items else None, range(n), '%s %s %s' % (SEX, cls, clip))
            print('GRIP STRICT %s %s %s: %d violations' % (SEX, cls, clip, len(sb_)), flush=True)
'''
assert '        rig.audit(standing=False, solids=items); bad = rig.last_violations\n' in src
src = src.replace('        rig.audit(standing=False, solids=items); bad = rig.last_violations\n', STRICT_HOOK, 1)
sys.path.insert(0, HERE)
import retime as RTM
from mathutils import Vector
_orig_cp = RTM.choose_plan


def _cp(mode, posed, Pi, Pi_frames, n_samples, smode, log=print, clip='', valid=None):
    """as retime.choose_plan, but every (a, b) ramp pair is tried (the original looks at the ten shortest only): the one that
    meets the step targets with the fewest blended frames outside the limits wins (a longer clip moves the blend frames)"""
    pl0, off, base, after0 = _orig_cp(mode, posed, Pi, Pi_frames, n_samples, smode, log, clip, valid)
    if mode != 'once' or valid is None:
        return pl0, off, base, after0
    n = len(posed); sv = RTM.stance_vectors(Pi_frames); best = None
    for a in (0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45):
        for b in (0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4):
            pl = RTM.Plan(mode, a, b)
            st = RTM.stats(RTM.sprite_poses(pl, posed, Pi, off, n_samples, smode), sv)
            if max(st['pop_in'], st['first_step'], st['pop_out'], st['last_step']) > RTM.RATIO * base['step']:
                continue
            bad = 0.0
            for f in range(n):
                tau_ = f / max(n - 1, 1)
                if 0.0 < pl.tau_to_src(tau_)[1] < 1.0:
                    m_ = pl.pose_at(posed, Pi, off, tau_).measure()
                    for s_ in ('Left', 'Right'):
                        for k_, (lo_, hi_) in (('wrist_dev', (-27, 22)), ('wrist_flex', (-42, 47)), ('arm_twist', (-88, 88)), ('forearm_twist', (-85, 85)), ('elbow_bend', (2, 140)), ('elbow_plane', (-10, 10)), ('elbow_down', (2.0, 99))):
                            v_ = m_.get(k_ + '_' + s_)
                            if v_ is not None:
                                bad = max(bad, lo_ - v_, v_ - hi_)
            if best is None or (bad, a + b) < best[0]:
                best = ((bad, a + b), pl, st)
            if bad <= 0.0:
                break
    if best is None:
        return pl0, off, base, after0
    log("RETIME   (bow_hold search) a %.2f b %.2f, worst overshoot %.1f deg/cm" % (best[1].a, best[1].b, best[0][0]))
    return best[1], off, base, best[2]


RTM.choose_plan = _cp
sys.argv[0] = script
exec(compile(src, script, "exec"), {"__name__": "__main__", "__file__": script})
