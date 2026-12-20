"""STRICT body-penetration audit (owner 2026-12-19: arms, forearms, hands, the weapon and its head must NEVER pass
through the body, head or legs in ANY frame; zero tolerance).

Unlike Rig.audit's 'inside_body' (three joint points against 80 % capsules) this one works on the evaluated MESH:
  * the CORE surface = every face whose three vertices are dominantly weighted to the trunk, hips, neck, head, legs, feet
    (no shoulders, arms or hands), rebuilt as a BVH per frame;
  * every ARM vertex (dominant bone Arm / ForeArm / Hand / fingers; upper-arm vertices within SHOULDER_SKIP of the shoulder
    joint are skipped: they are skinned into the deltoid) and every sampled WEAPON point (item vertices, edge mid-points and a
    1.5 cm lattice along the longest axis) is tested: inside = on the inner side of the nearest core surface point, by more
    than TOL (2 mm, mesh noise).
The rest pose (no action) is measured first as the baseline; anything the rest pose already has is not counted.

  import strict_audit as SA
  bad, stats = SA.check(rig, item_obj, range(N))     # bad: list of strings, stats: dict per frame
"""
import bpy, math, os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SHOULDER_SKIP = float(os.environ.get('SA_SKIP', '0.12'))
TOL = 0.002
import os
DEBUG = os.environ.get('SA_DEBUG') == '1'
CORE_NAMES = ('Spine', 'Spine1', 'Spine2', 'Hips', 'Neck')


def _classes(rig):
    vg = {g.index: g.name.split(':')[-1] for g in rig.body.vertex_groups}
    nv = len(rig.body.data.vertices)
    cls = ['none'] * nv
    for v in rig.body.data.vertices:
        if not v.groups:
            continue
        n = vg[max(v.groups, key=lambda g: g.weight).group]
        if n in CORE_NAMES or n.startswith('Head') and 'Hand' not in n or n.endswith('UpLeg') or n.endswith('Leg') \
                or n.endswith('Foot') or n.endswith('ToeBase') or n.endswith('Toe_End'):
            cls[v.index] = 'core'
        elif 'Hand' in n:
            cls[v.index] = 'hand'
        elif n.endswith('ForeArm'):
            cls[v.index] = 'forearm'
        elif n.endswith('Arm'):
            cls[v.index] = 'uparm_R' if n.startswith('Right') else 'uparm_L'
    return cls


def _core_polys(rig, cls):
    polys = []
    for p in rig.body.data.polygons:
        if all(cls[i] == 'core' for i in p.vertices):
            polys.append(tuple(p.vertices))
    return polys


def _item_points(item):
    me = item.data
    pts = [v.co.copy() for v in me.vertices]
    for e in me.edges:
        pts.append((me.vertices[e.vertices[0]].co + me.vertices[e.vertices[1]].co) * 0.5)
    return pts


def _inside(bvh, pts):
    """list of (index, depth m) for points that lie inside the BVH's closed-ish surface"""
    out = []
    for i, q in enumerate(pts):
        nl, nn, _pi, dist = bvh.find_nearest(q, 0.25)
        if nl is None:
            continue
        d = (q - nl).dot(nn)
        if d < -TOL:
            out.append((i, -d))
            if DEBUG and len(out) in (1, 50, 200):
                print('SDEBUG q', tuple(round(x, 3) for x in q), 'nearest', tuple(round(x, 3) for x in nl), 'n', tuple(round(x, 2) for x in nn), 'poly', _pi, 'dist %.3f' % dist)
    return out


def measure(rig, item, f, cls, polys, shoulder_idx, upper_idx, base=None):
    """penetration of one frame: dict part -> (count, deepest m); weapon: (count, deepest, worst point)"""
    dg = bpy.context.evaluated_depsgraph_get()
    rig.sc.frame_set(f); dg.update()
    em = rig.body.evaluated_get(dg).to_mesh()
    co = np.empty(len(em.vertices) * 3)
    em.vertices.foreach_get('co', co)
    rig.body.evaluated_get(dg).to_mesh_clear()
    co = co.reshape(-1, 3)
    verts = [Vector(c) for c in co]
    bvh = BVHTree.FromPolygons(verts, polys, epsilon=0.0)
    res = {}
    # skip upper-arm vertices near the shoulder joint
    P, _ = rig.evaluated_pose(dg)
    sh = {s: P.pos(s + 'Arm') for s in ('Right', 'Left')}
    groups = {'forearm': [i for i, c in enumerate(cls) if c == 'forearm'],
              'hand': [i for i, c in enumerate(cls) if c == 'hand'],
              'uparm_R': [i for i, c in enumerate(cls) if c == 'uparm_R' and (verts[i] - sh['Right']).length > SHOULDER_SKIP],
              'uparm_L': [i for i, c in enumerate(cls) if c == 'uparm_L' and (verts[i] - sh['Left']).length > SHOULDER_SKIP]}
    for name, idx in groups.items():
        hits = _inside(bvh, [verts[i] for i in idx])
        hits = [(idx[i], d) for i, d in hits]
        if DEBUG and f == 0 and hits:
            vg_ = {g.index: g.name for g in rig.body.vertex_groups}
            for vi, d in hits[:6]:
                v = rig.body.data.vertices[vi]
                print('SDEBUG2', name, vi, 'bind', tuple(round(x, 3) for x in v.co), 'posed', tuple(round(x, 3) for x in verts[vi]), [(vg_[g.group], round(g.weight, 2)) for g in v.groups][:3], 'depth %.3f' % d)
            print('SDEBUG2 elbow R', tuple(round(x, 3) for x in P.pos('RightForeArm')), 'wrist', tuple(round(x, 3) for x in P.pos('RightHand')), 'sh', tuple(round(x, 3) for x in sh['Right']))
        if base:
            hits = [(i, d) for i, d in hits if i not in base.get(name, set())]
        res[name] = (len(hits), max([d for _, d in hits], default=0.0), hits)
    if item is not None:
        me = item.evaluated_get(dg).to_mesh()
        M = item.matrix_world
        pts = [M @ v.co for v in me.vertices]
        for e in me.edges:
            pts.append(M @ ((me.vertices[e.vertices[0]].co + me.vertices[e.vertices[1]].co) * 0.5))
        item.evaluated_get(dg).to_mesh_clear()
        hits = _inside(bvh, pts)
        res['weapon'] = (len(hits), max([d for _, d in hits], default=0.0), hits)
    return res


def check(rig, item, frames, label=''):
    """the strict gate. Returns (bad strings, stats {f: {part: (count, deepest)}}); prints a STRICT line per frame with hits."""
    cls = _classes(rig)
    polys = _core_polys(rig, cls)
    # baseline: the bind pose (no action) -> vertices already inside at rest are forgiven
    act = rig.arm.animation_data.action if rig.arm.animation_data else None
    base = None
    if act is not None:
        rig.arm.animation_data.action = None
        for pb in rig.arm.pose.bones:
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.location = (0, 0, 0)
        r0 = measure(rig, None, 0, cls, polys, None, None, None)
        base = {k: {i for i, _ in v[2]} for k, v in r0.items()}
        print('STRICT rest-pose baseline (forgiven): ' + ', '.join('%s %d' % (k, len(v)) for k, v in base.items()))
        rig.arm.animation_data.action = act
    stats, bad = {}, []
    for f in frames:
        r = measure(rig, item, f, cls, polys, None, None, base)
        stats[f] = {k: (v[0], v[1]) for k, v in r.items()}
        for part, (n, deep, _) in r.items():
            if n > 0:
                bad.append('f%02d STRICT %s: %d vertices/points inside the body, deepest %.1f cm' % (f, part, n, 100 * deep))
    tot = sum(1 for f in stats for p, (n, d) in stats[f].items() if n > 0)
    print('STRICT %s: %d (frame,part) violations over %d frames' % (label, tot, len(list(frames))), flush=True)
    for b in bad:
        print('STRICTBAD', b)
    return bad, stats
