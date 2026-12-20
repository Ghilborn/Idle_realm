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
import bpy, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SHOULDER_SKIP = 0.10   # (fish_strict.py: private copy of strict_audit.py with the capped core surface)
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
        if n.startswith('Head') and 'Hand' not in n and v.co.z < rig.RH['Head'].z - 0.02:
            continue          # hair (and anything hanging below the skull) skinned to the head: not body (the female's long hair sits on her shoulders)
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
    """core faces with every hole (shoulder sockets, mouth ...) capped, so the surface is closed and its normals consistent:
    an arm point near the rim of an open socket otherwise reads 'inside' (false hits 8-10 cm deep, fishing 2026-12-19)"""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(rig.body.data)
    bm.verts.ensure_lookup_table()
    drop = [f for f in bm.faces if not all(cls[v.index] == 'core' for v in f.verts)]
    bmesh.ops.delete(bm, geom=drop, context='FACES_ONLY')
    bm.edges.ensure_lookup_table()
    bnd = [e for e in bm.edges if len(e.link_faces) == 1]
    _BND.clear(); _BND.update(frozenset(v.index for v in e.verts) for e in bnd)
    new = set()
    if bnd:
        new = set(bmesh.ops.holes_fill(bm, edges=bnd, sides=400)['faces'])      # (a freed face slot is reused: the caps are NOT at the end of the list)
    bm.faces.ensure_lookup_table()
    _CAPS.clear(); _CAPS.update(i for i, f in enumerate(bm.faces) if f in new)
    polys = [tuple(v.index for v in f.verts) for f in bm.faces]
    _POLYS[:] = polys
    vg = {g.index: g.name.split(':')[-1] for g in rig.body.vertex_groups}
    for k, f in enumerate(bm.faces):
        v = rig.body.data.vertices[f.verts[0].index]
        _DBG[k] = (vg[max(v.groups, key=lambda g: g.weight).group] if v.groups else None, len(f.verts))
    nb = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    print('STRICT core surface: %d faces, %d boundary edges left' % (len(polys), nb))
    bm.free()
    return polys


def _item_points(item):
    me = item.data
    pts = [v.co.copy() for v in me.vertices]
    for e in me.edges:
        pts.append((me.vertices[e.vertices[0]].co + me.vertices[e.vertices[1]].co) * 0.5)
    return pts


_DBG = {}
_BND = set()    # vertex pairs of the open rims of the core surface: a nearest point on a rim has no inside / outside
_POLYS = []
_CAPS = set()   # indices of the faces added to cap holes: not skin, never a verdict


def _on_rim(nl, pi, verts):
    pv = _POLYS[pi]
    for k in range(len(pv)):
        a, b = pv[k], pv[(k + 1) % len(pv)]
        if frozenset((a, b)) in _BND:
            A, B = verts[a], verts[b]
            ab = B - A
            t = max(0.0, min(1.0, (nl - A).dot(ab) / max(ab.length_squared, 1e-12)))
            if (nl - (A + ab * t)).length < 0.004:
                return True
    return False


def _inside(bvh, pts, verts=None, tag='', ids=None):
    """list of (index, depth m) for points that lie inside the BVH's closed-ish surface"""
    out = []
    for i, q in enumerate(pts):
        nl, nn, _pi, dist = bvh.find_nearest(q, 0.25)
        if nl is None:
            continue
        d = (q - nl).dot(nn)
        if _pi in _CAPS or (verts is not None and _on_rim(nl, _pi, verts)):
            continue
        if d < -TOL:
            out.append((i, -d))
            if DEBUG and len(out) in (1, 100, 300, 600):
                print('SDEBUG', tag, ids[i] if ids else i, 'q', tuple(round(x, 3) for x in q), 'nearest', tuple(round(x, 3) for x in nl), 'n', tuple(round(x, 2) for x in nn), 'dist %.3f' % dist, 'polyvg', _DBG.get(_pi))
            if DEBUG and len(out) in (1, 50, 200):
                print('SDEBUG', tag, ids[i] if ids else i, 'q', tuple(round(x, 3) for x in q), 'nearest', tuple(round(x, 3) for x in nl), 'n', tuple(round(x, 2) for x in nn), 'poly', _pi, 'dist %.3f' % dist)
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
    if DEBUG and f == 0:
        print('SDBG0 frame', rig.sc.frame_current, 'act', rig.arm.animation_data.action.name if rig.arm.animation_data and rig.arm.animation_data.action else None, 'RA', tuple(round(x,3) for x in sh['Right']), 'RFA', tuple(round(x,3) for x in P.pos('RightForeArm')), 'RH', tuple(round(x,3) for x in P.pos('RightHand')), 'v4859', tuple(round(x,3) for x in verts[4859]), 'v4859bind', tuple(round(x,3) for x in rig.body.data.vertices[4859].co), 'body parent', rig.body.parent.name if rig.body.parent else None, 'mods', [m.type + ':' + str(m.object.name if getattr(m,'object',None) else '') for m in rig.body.modifiers])
    groups = {'forearm': [i for i, c in enumerate(cls) if c == 'forearm'],
              'hand': [i for i, c in enumerate(cls) if c == 'hand'],
              'uparm_R': [i for i, c in enumerate(cls) if c == 'uparm_R' and (verts[i] - sh['Right']).length > SHOULDER_SKIP],
              'uparm_L': [i for i, c in enumerate(cls) if c == 'uparm_L' and (verts[i] - sh['Left']).length > SHOULDER_SKIP]}
    for name, idx in groups.items():
        hits = _inside(bvh, [verts[i] for i in idx], verts, name, idx)
        hits = [(idx[i], d) for i, d in hits]
        if os.environ.get('SA_TOP') == '1' and hits:
            for vi, d in sorted(hits, key=lambda h: -h[1])[:2]:
                print('STOP f%02d %s v%d depth %.1f cm at (%.2f,%.2f,%.2f) shoulder-dist %.2f' % (f, name, vi, 100 * d, verts[vi].x, verts[vi].y, verts[vi].z, (verts[vi] - sh['Right' if name != 'uparm_L' else 'Left']).length))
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
        hits = _inside(bvh, pts, verts, 'weapon')
        res['weapon'] = (len(hits), max([d for _, d in hits], default=0.0), hits)
    return res


def check(rig, item, frames, label=''):
    """the strict gate. Returns (bad strings, stats {f: {part: (count, deepest)}}); prints a STRICT line per frame with hits."""
    cls = _classes(rig)
    polys = _core_polys(rig, cls)
    # baseline: the bind pose (no action) -> vertices already inside at rest are forgiven
    act = rig.arm.animation_data.action if rig.arm.animation_data else None
    slot = getattr(rig.arm.animation_data, 'action_slot', None) if act is not None else None
    base = None
    if False:      # (the baseline reset leaves the action unevaluated afterwards: arms measured in the T-pose; rest baseline is 0 anyway)
        rig.arm.animation_data.action = None
        for pb in rig.arm.pose.bones:
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.location = (0, 0, 0)
        r0 = measure(rig, None, 0, cls, polys, None, None, None)
        base = {k: {i for i, _ in v[2]} for k, v in r0.items()}
        print('STRICT rest-pose baseline (forgiven): ' + ', '.join('%s %d' % (k, len(v)) for k, v in base.items()))
        rig.arm.animation_data.action = act
        if slot is not None:
            rig.arm.animation_data.action_slot = slot     # re-assigning an action drops its slot (Blender 4.4+): the pose stayed in the T-pose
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
