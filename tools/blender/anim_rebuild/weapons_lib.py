"""Shared bits for the four preview fixes (2026-12-19): items, male fists, arm de-clipping, strict report, gif grid."""
import sys, os, math
sys.path.insert(0, "A:/IdleRealm/tools/blender/meshy_anim")
sys.path.insert(0, "A:/IdleRealm/tools/blender/char_pipeline")
import rigkit as rk, strict_audit as SA
import bpy, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from rigkit import nrm

O = "A:/IdleRealm/build/anim_new/weapons"
ITEMS = "A:/IdleRealm/art_src/characters/items/working/items_sized.blend"
GLB = {'female': "A:/IdleRealm/art_src/characters/female/working/Rigged_Female_longarm.glb",
       'male': "A:/IdleRealm/reference_art/characters/Meshy/Outputs/Male Hero/Rigged Male with Animations.glb"}
R_ITEM = Matrix(((0, 1, 0), (0, 0, 1), (1, 0, 0))).to_4x4()   # item frame -> rigkit held frame (grip_poses.py)


def items(rig, names):
    with bpy.data.libraries.load(ITEMS) as (s, d):
        d.objects = list(names)
    for o in d.objects:
        rig.sc.collection.objects.link(o); o.parent = None; o.rotation_mode = 'QUATERNION'
    return list(d.objects)


def fists(rig, sex, sides=('R', 'L')):
    """the male has no finger bones: close his hands with the shape keys"""
    if rig.fingers:
        return
    import cpkit as C
    C.BODY = None       # the male has no long-arm body: his fist file is in working/
    names = C.add_fist_keys(rig.body, sex)
    assert names, 'no fist keys'
    for n in names:
        rig.body.data.shape_keys.key_blocks[n].value = 1.0 if n[-1] in sides else 0.0


def clear_pose(rig):
    if rig.arm.animation_data:
        rig.arm.animation_data.action = None
    for pb in rig.arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)


def cells(o, cell=0.022):
    seen = {}
    pts = [v.co for v in o.data.vertices]
    for p in pts:
        seen.setdefault((round(p.x / cell), round(p.y / cell), round(p.z / cell)), p.copy())
    return list(seen.values())


class Core:
    """trunk, head and leg surface of one posed frame"""
    def __init__(self, rig, P):
        if not hasattr(rig, '_core'):
            cls = SA._classes(rig)
            rig._core = SA._core_polys(rig, cls)
        clear_pose(rig); P.apply(); bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = rig.body.evaluated_get(dg); me = ev.to_mesh()
        co = [v.co.copy() for v in me.vertices]
        ev.to_mesh_clear()
        M = rig.body.matrix_world
        self.bvh = BVHTree.FromPolygons([M @ c for c in co], rig._core)
        self.co = [M @ c for c in co]

    def signed(self, q):
        loc, nn, _, dist = self.bvh.find_nearest(q, 0.2)
        if loc is None:
            return 0.2
        return dist if (q - loc).dot(nn) >= 0 else -dist


def level(P):
    v = P.q('Spine2') @ Vector((0, -1, 0))
    v = nrm(Vector((v.x, v.y, 0)))
    return rk.Rz(math.atan2(v.x, -v.y))


LIM = (('wrist_dev', -25, 20), ('wrist_flex', -40, 45), ('forearm_twist', -80, 80), ('arm_twist', -85, 85),
       ('elbow_bend', 3, 140), ('elbow_down', 2.3, 999), ('elbow_plane', -9, 9))


def limit_cost(P, side, m0):
    m = P.measure(); c = 0.0
    for k, lo, hi in LIM:
        v = m.get(k + '_' + side)
        if v is None:
            continue
        over = max(0.0, lo - v, v - hi)
        if m0 is not None:
            o0 = max(0.0, lo - m0[k + '_' + side], m0[k + '_' + side] - hi)
            over = max(0.0, over - o0)
        c += over
    return c


def keep_hand(P, side, off, tw):
    """move the wrist by off (chest-level frame: out, forward, up), keep the hand's own direction, roll it tw
    degrees about the forearm"""
    S, E, W = P.pos(side + 'Arm'), P.pos(side + 'ForeArm'), P.pos(side + 'Hand')
    d, t, n, _ = P.hand_axes(side)
    sg = -1 if side == 'Right' else 1
    off_w = level(P) @ Vector((sg * off[0], -off[1], off[2]))
    Wn = W + off_w
    if (Wn - S).length > (sum(P.r.L[side]) - 0.004) and off_w.length > 0:
        Wn = S + (Wn - S).normalized() * min((W - S).length, sum(P.r.L[side]) - 0.004)
    P.arm(side, Wn, (E - S) + off_w * 1.3)
    if tw:
        R = rk.rot(nrm(Wn - P.pos(side + 'ForeArm')), math.radians(tw))
        d, t = R @ d, R @ t
    P.hand(side, d, t)


PARTS = ('Arm', 'ForeArm', 'Hand')


def arm_points(rig, P, core, side):
    """the real arm and hand vertices of this frame, in their own bone frames"""
    if not hasattr(rig, '_arm'):
        vg = {g.index: g.name.split(':')[-1] for g in rig.body.vertex_groups}
        cls = SA._classes(rig); rig._arm = {}
        for s_ in ('Right', 'Left'):
            idx = {p: [] for p in PARTS}
            for v in rig.body.data.vertices:
                if not v.groups or cls[v.index] == 'core':
                    continue
                n = vg[max(v.groups, key=lambda g: g.weight).group]
                if not n.startswith(s_):
                    continue
                r = n[len(s_):]
                if r.startswith('Hand'):
                    idx['Hand'].append(v.index)
                elif r in ('Arm', 'ForeArm'):
                    idx[r].append(v.index)
            rig._arm[s_] = idx
    out = {}
    for part, idx in rig._arm[side].items():
        o = P.pos(side + part); Qi = P.q(side + part).inverted()
        vs = [core.co[i] for i in idx]
        if part == 'Arm':
            vs = [v for v in vs if (v - o).length > 0.125]
        step = max(1, len(vs) // (260 if part == 'Hand' else 120))
        out[part] = [Qi @ (v - o) for v in vs[::step]]
    return out


def swivel_hand(P, side, off, ex):
    """swing the elbow ex degrees round the shoulder-wrist line, hand direction kept; off as keep_hand"""
    S, E, W = P.pos(side + 'Arm'), P.pos(side + 'ForeArm'), P.pos(side + 'Hand')
    d, t, n, _ = P.hand_axes(side)
    sg = -1 if side == 'Right' else 1
    Wn = W + level(P) @ Vector((sg * off[0], -off[1], off[2]))
    L = sum(P.r.L[side]) - 0.003
    if (Wn - S).length > L:
        Wn = S + (Wn - S).normalized() * L
    ax = nrm(Wn - S)
    pole = E - S
    pole = rk.rot(ax, math.radians(ex)) @ (pole - ax * pole.dot(ax))
    P.arm(side, Wn, pole)
    P.hand(side, d, t)


def declip(rig, poses, side, held=(), apply_fn=keep_hand, extra=(0,), name='', face=False, smooth=3.0, lock=(), margin=0.0):
    """Viterbi over wrist offsets + one extra value per frame: smallest, smoothest change that keeps the arm, hand and
    the held item out of the body. held: [(object, matrix_fn(P))]. poses are changed in place."""
    offs = [Vector((o, f, u)) for o in (0, .03, .06, .10, .15) for f in (-.04, 0, .04, .09, .15) for u in (-.05, 0, .06, .13)]
    cands = [(o, e) for o in offs for e in extra]
    off_a = np.array([c[0][:] for c in cands]); ex_a = np.array([c[1] for c in cands], float)
    pts = {o.name: cells(o) for o, _ in held}
    table, costs, saved = [], [], []
    for f, P in enumerate(poses):
        core = Core(rig, P)
        Q0 = dict(P.Q); m0 = P.measure()
        cost = np.zeros(len(cands)); Qs = [None] * len(cands)
        local = arm_points(rig, P, core, side)
        for i, (off, ex) in enumerate(cands):
            P.Q = dict(Q0)
            apply_fn(P, side, off, ex)
            Qs[i] = dict(P.Q)
            S, E, W = P.pos(side + 'Arm'), P.pos(side + 'ForeArm'), P.pos(side + 'Hand')
            d = P.hand_axes(side)[0]
            pen, worst = 0.0, 0.0
            for part, loc in local.items():
                o_ = P.pos(side + part); Q_ = P.q(side + part); n_in = 0
                for p in loc:
                    sg = core.signed(o_ + Q_ @ p) - (margin if part == 'Arm' else 0.0)
                    if sg < -.006:
                        n_in += 1; worst = max(worst, -sg)
                pen += 0.003 * n_in
            for o, fn in held:
                M = fn(P); n_in = 0
                for p in pts[o.name]:
                    s = core.signed(M @ p)
                    if s < -.004:
                        n_in += 1; worst = max(worst, -s)
                pen += 0.004 * n_in
            if face:       # hand or item in front of the face
                H = P.pos('Head') + P.q('Head') @ Vector((0, -0.03, 0.08))
                for q in [W, W + d * .08] + ([fn(P).translation for o, fn in held]):
                    dv = nrm(Vector((-0.55, -1, 0.2)))
                    r_ = q - H
                    if r_.dot(dv) > 0.03 and (r_ - dv * r_.dot(dv)).length < 0.15:
                        pen += 0.12
            cost[i] = 60 * worst + 8 * pen + limit_cost(P, side, m0 if apply_fn is keep_hand else None) * 0.15 \
                + 1.0 * off.length + 0.002 * abs(ex) + 200 * max(0.0, P.reach[side])
            if f in lock and off.length > 0:
                cost[i] += 1e4
        P.Q = Q0
        table.append(Qs); costs.append(cost)
    # transitions
    T = smooth * np.linalg.norm(off_a[:, None, :] - off_a[None, :, :], axis=2) + 0.004 * np.abs(ex_a[:, None] - ex_a[None, :])
    T = T * (1.0 + 8.0 * (np.linalg.norm(off_a[:, None, :] - off_a[None, :, :], axis=2) > 0.07))
    acc = costs[0].copy(); back = []
    for f in range(1, len(poses)):
        tot = acc[:, None] + T
        back.append(np.argmin(tot, axis=0))
        acc = tot.min(axis=0) + costs[f]
    j = int(np.argmin(acc)); path = [j]
    for b in reversed(back):
        j = int(b[j]); path.append(j)
    path.reverse()
    for f, P in enumerate(poses):
        P.Q = table[f][path[f]]
        o, e = cands[path[f]]
        if o.length > 0.001 or e:
            print('DECLIP %s %s f%02d off (%.2f %.2f %.2f) extra %d cost %.2f' % (name, side, f, o.x, o.y, o.z, e, costs[f][path[f]]))
    clear_pose(rig)


def strict(rig, objs, N, tag):
    """strict audit; returns (frames over 1.3 cm, worst cm, list of lines)"""
    frames, worst, lines = set(), 0.0, []
    for i, o in enumerate(objs):
        bad, _ = SA.check(rig, o, range(N), '%s %s' % (tag, o.name if o else ''))
        for b in bad:
            d = float(b.split('deepest ')[1].split()[0])
            if d > 1.3:
                frames.add(int(b[1:3])); worst = max(worst, d); lines.append(b)
    print('FINAL %s strict: frames_over %d worst %.1f cm N %d' % (tag, len(frames), worst, N))
    for b in sorted(set(lines)):
        print('OVER', tag, b)
    return frames, worst


def joints(rig, tag, solids, **kw):
    rig.audit(solids=solids, **kw)
    k = {}
    for b in rig.last_violations:
        k.setdefault('%s %s' % (b['check'], b['side']), []).append(b)
    print('FINAL %s joints: %s' % (tag, {n: (len(v), max((abs(x['value']) for x in v))) for n, v in k.items()} or 'PASS'))


def bake(rig, sex, name, n, props):
    """art_src/characters/anim/<name>/<sex>_<name>.blend + .json: the rig's keyed action and each item's per-frame
    matrices (the format core.save_clip writes; tools/blender/char_pipeline/clip_bake.py reads it)."""
    import json
    out = 'A:/IdleRealm/art_src/characters/anim/' + name
    os.makedirs(out, exist_ok=True)
    act = rig.arm.animation_data.action
    act.name = name
    act.use_fake_user = True
    bpy.data.libraries.write('%s/%s_%s.blend' % (out, sex, name), {act}, fake_user=True)
    json.dump({'name': name, 'sex': sex, 'frames': n, 'props': {k: [[list(r) for r in M] for M in v] for k, v in props.items()}},
              open('%s/%s_%s.json' % (out, sex, name), 'w'))
    print('BAKED', sex, name, n, sorted(props), flush=True)
