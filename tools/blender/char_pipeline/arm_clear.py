"""Keeps the FREE left arm of a one-handed grip file out of the body (owner rule: no arm clips through the body).

The grip scripts only pose the weapon arm; the other arm keeps the source clip's swing, which the thicker torso and hips
of the game bodies cut into. clip_fix.clear (wrist shift + elbow swivel, smoothed over the clip) is run on the left arm
of every `<clip>__<cls>` action and only the left arm's keys are rewritten: the right arm and the items stay as they are.

blender -b --factory-startup --python tools/blender/char_pipeline/arm_clear.py -- <female|male> <grip.blend> [--out=<b.blend>]
        [--cls=1h] [--skip=Dead]"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "meshy_anim"))
import bpy
from mathutils import Matrix
import rigkit as rk, strict_audit as SA
import clip_fix as CF
from mathutils import Vector
from rigkit import nrm

ROOT = "A:/IdleRealm"
GLB = {"female": ROOT + "/art_src/characters/female/working/Rigged_Female_longarm.glb",
       "male": ROOT + "/reference_art/characters/Meshy/Outputs/Male Hero/Rigged Male with Animations.glb"}
a = sys.argv[sys.argv.index("--") + 1:]
opt = dict(x[2:].split("=", 1) for x in a if x.startswith("--"))
sex, path = a[0], os.path.abspath(a[1])
out = os.path.abspath(opt.get("out", path))
cls, skip = opt.get("cls", "1h"), opt.get("skip", "Dead").split(",")
rig = rk.Rig(GLB[sex])
ARM = [n for n in rig.BN if n.startswith(("LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand"))]

CLS = SA._classes(rig); POLYS = SA._core_polys(rig, CLS)
vg = {g.index: g.name.split(":")[-1] for g in rig.body.vertex_groups}
DOM = [vg[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in rig.body.data.vertices]
if rig.arm.animation_data: rig.arm.animation_data.action = None
for pb in rig.arm.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
BASE = {k: {i for i, _ in v[2]} for k, v in SA.measure(rig, None, 0, CLS, POLYS, None, None).items()}
GATE = 0.012


def depth(p):
    """the strict audit's deepest left-arm point in pose p (m)"""
    if rig.arm.animation_data: rig.arm.animation_data.action = None
    p.apply()
    r = SA.measure(rig, None, 0, CLS, POLYS, None, None, BASE)
    return max([d for _, _, hits in r.values() for i, d in hits if DOM[i].startswith("Left")], default=0.0)


def moved(p, off, ex):
    q = rk.Pose(rig); q.Q = dict(p.Q); q.hip = p.hip.copy()
    S, E, W = q.pos("LeftArm"), q.pos("LeftForeArm"), q.pos("LeftHand")
    d, t, _n, _ = q.hand_axes("Left")
    Wn = W + off
    L = sum(q.r.L["Left"]) - 0.003
    if (Wn - S).length > L:
        Wn = S + (Wn - S).normalized() * L
    ax = nrm(Wn - S); pole = E - S
    pole = rk.rot(ax, math.radians(ex)) @ (pole - ax * pole.dot(ax))
    q.arm("Left", Wn, pole); q.hand("Left", d, t)
    return q


# wrist shifts (its left is +X, it faces -Y) and elbow swivels, smallest change first
CANDS = sorted(((Vector((x, -f, u)), e) for x in (-.08, 0, .08, .16, .24) for f in (0, .08, .16, .24, .32) for u in (-.06, 0, .08, .16)
                for e in (0, -25, 25, -50, 50)), key=lambda c: c[0].length + 0.001 * abs(c[1]))


def finish(P, name):
    """frames the strict audit still fails after clip_fix: search them on the audit itself, ramped over the neighbours"""
    done = set()
    for _pass in range(3):          # a ramp can push a neighbour in: again until the clip passes
        bad = sorted(((depth(p), f) for f, p in enumerate(P)), reverse=True)
        bad = [(d, f) for d, f in bad if d > GATE]
        if not bad:
            break
        for d0, f in bad:
            if depth(P[f]) <= GATE:
                continue
            best = None
            for off, ex in CANDS:
                d = depth(moved(P[f], off, ex))
                if best is None or d < best[0]:
                    best = (d, off, ex)
                if d <= GATE:
                    break
            d, off, ex = best
            print("ARMCLEAR %s f%02d %.1f -> %.1f cm off (%.2f %.2f %.2f) swivel %d" % (name, f, 100 * d0, 100 * d, off.x, off.y, off.z, ex), flush=True)
            done.add(f)
            P[f] = moved(P[f], off, ex)
            for g, k in ((-3, .25), (-2, .5), (-1, .75), (1, .75), (2, .5), (3, .25)):
                g += f
                if 0 <= g < len(P) and g not in done:
                    q = moved(P[g], off * k, ex * k)
                    if depth(q) <= max(GATE, depth(P[g])):
                        P[g] = q
    left = [(f, round(100 * depth(p), 1)) for f, p in enumerate(P) if depth(p) > 0.013]
    print("ARMCLEAR %s frames still failing %s" % (name, left), flush=True)


for x in list(bpy.data.actions):          # the model's own clips must not take the grip file's names
    x.name = x.name + "__shipped"
with bpy.data.libraries.load(path) as (s, d):
    d.actions = list(s.actions)
acts = list(d.actions)
changed = 0
for act in acts:
    act.use_fake_user = True
    stem = act.name.split("__")
    if len(stem) != 2 or stem[1] != cls or stem[0] in skip:          # items' and fists' actions have other names
        continue
    n = int(act.frame_range[1]) + 1
    P = [rk.Pose.from_frame(rig, act.name, f) for f in range(n)]
    before = [dict(p.Q) for p in P]
    CF.clear(rig, P, {}, ["Left"], False, [], [Matrix()] * n, "%s %s" % (sex, act.name))
    finish(P, "%s %s" % (sex, act.name))
    rig.arm.animation_data_create(); rig.arm.animation_data.action = act
    if act.slots:
        rig.arm.animation_data.action_slot = act.slots[0]
    for f, (p, q0) in enumerate(zip(P, before)):
        if all(p.q(b) == (q0[b] if b in q0 else p.q(b)) for b in ARM):
            continue
        p.apply()
        for b in ARM:
            rig.pb(b).keyframe_insert("rotation_quaternion", frame=f)
        changed += 1
    rig.arm.animation_data.action = None
bpy.data.libraries.write(out, set(acts), fake_user=True)
print("ARMCLEAR SAVED %s: %d frames changed" % (out, changed), flush=True)
