"""Corrections clip_bake.py makes to an approved source clip on the game body (the male's thicker torso was not what some
clips were posed on): the smallest smooth change that keeps arms, hands and the held item out of the body.

  clear(rig, poses, mats, sides, items): per frame a common shift of the wrists of `sides` (with the items: the grip does
      not change) and an elbow swivel per side, chosen over the whole clip (Viterbi). Hands keep their direction.
  ground(rig, poses, mats): lifts a frame whose feet sink under the floor.
"""
import hashlib, json, os
import bpy
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import rigkit as rk, strict_audit as SA
from rigkit import nrm

# (arms, the items go with them), the item models to keep clear
CLEAR = {("male", "heavy_2h"): ([(("Right", "Left"), True)], ("bardiche", "magic_staff", "quarterstaff")),
         ("male", "hammer"): ([(("Left",), False), (("Right",), True)], ("smith_hammer",))}
GROUND = ("focus",)
DEPTH = 0.008                # aim under the strict gate's 1.3 cm


def _verts(rig, P):
    if rig.arm.animation_data:
        rig.arm.animation_data.action = None
    for pb in rig.arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    P.apply(); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = rig.body.evaluated_get(dg); me = ev.to_mesh()
    M = rig.body.matrix_world
    co = [M @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return co


def _thin(pts, cell=0.022):
    seen = {}
    for p in pts:
        seen.setdefault((round(p.x / cell), round(p.y / cell), round(p.z / cell)), p.copy())
    return list(seen.values())


def clear(rig, poses, mats, sides, carry, meshes, hold, name=""):
    cls = SA._classes(rig); core_polys = SA._core_polys(rig, cls)
    vg = {g.index: g.name.split(":")[-1] for g in rig.body.vertex_groups}
    idx = {s: {p: [] for p in ("Arm", "ForeArm", "Hand")} for s in sides}
    for v in rig.body.data.vertices:
        if not v.groups or cls[v.index] == "core":
            continue
        n = vg[max(v.groups, key=lambda g: g.weight).group]
        for s in sides:
            r = n[len(s):] if n.startswith(s) else None
            if r is not None and (r.startswith("Hand") or r in ("Arm", "ForeArm")):
                idx[s]["Hand" if r.startswith("Hand") else r].append(v.index)
    # carry: the items move with the hands. meshes: the item models that must stay out of the body, all placed by the
    # matrices `hold` (every item of a clip's variants, so each variant's bake gets the same arms)
    local_items = {m.name: _thin([v.co for v in m.data.vertices], 0.012) for m in meshes} if carry else {}
    offs = [Vector((x, -f, u)) for x in (-.14, -.07, 0, .07, .14) for f in (0, .06, .12, .18) for u in (-.04, 0, .05, .1)]
    sw = (0, -30, 30, 60) if len(sides) > 1 else (0, -20, 20, -40, 40)
    swivels = [(e,) for e in sw] if len(sides) == 1 else [(a, b) for a in sw for b in sw]
    cands = [(o, e) for o in offs for e in swivels]
    off_a = np.array([c[0][:] for c in cands]); sw_a = np.array([c[1] for c in cands], float)
    table, costs = [], []

    def pose(P, Q0, off, ex):
        P.Q = dict(Q0)
        for s, e in zip(sides, ex):
            S, E, W = P.pos(s + "Arm"), P.pos(s + "ForeArm"), P.pos(s + "Hand")
            d, t, _n, _ = P.hand_axes(s)
            Wn = W + off
            L = sum(P.r.L[s]) - 0.003
            if (Wn - S).length > L:
                Wn = S + (Wn - S).normalized() * L
            ax = nrm(Wn - S)
            pole = E - S
            pole = rk.rot(ax, np.radians(e)) @ (pole - ax * pole.dot(ax))
            P.arm(s, Wn, pole)
            P.hand(s, d, t)
            yield s, (Wn - (W + off)).length

    zero = next(i for i, (o, e) in enumerate(cands) if o.length == 0 and not any(e))
    h = hashlib.sha1(("%s %s %s %s v5" % (sides, carry, [m.name for m in meshes], len(cands))).encode())
    for f, P in enumerate(poses):
        for s in sides:
            h.update(np.round([*P.pos(s + "ForeArm"), *P.pos(s + "Hand")], 3).tobytes())
    cpath = "A:/IdleRealm/build/anim_new/clear_cache/%s.json" % h.hexdigest()
    saved = json.load(open(cpath)) if os.path.exists(cpath) else None
    hit = set()
    if saved is None:          # the frames that need it: penetrating with no correction
        for f, P in enumerate(poses):
            co = _verts(rig, P); bvh = BVHTree.FromPolygons(co, core_polys)
            bad = []
            for s in sides:
                for part, ids in idx[s].items():
                    o = P.pos(s + part)
                    bad += [co[i] for i in ids[::3] if part != "Arm" or (co[i] - o).length > 0.122]
            M = hold[f]
            bad += [M @ p for pts in local_items.values() for p in pts]
            for q in bad:
                loc, nn, _, dist = bvh.find_nearest(q, 0.2)
                if loc is not None and (q - loc).dot(nn) < 0 and dist > DEPTH:
                    hit.add(f); break
        print("CLEAR %s %s frames to search %s" % (name, "+".join(sides), sorted(hit)), flush=True)
    near = {f for f in range(len(poses)) if any(abs(f - g) <= 4 for g in hit)}
    for f, P in enumerate(poses):
        if saved is not None or f not in near:
            table.append(None); costs.append(None)
            continue
        co = _verts(rig, P)
        bvh = BVHTree.FromPolygons(co, core_polys)

        def signed(q):
            loc, nn, _, dist = bvh.find_nearest(q, 0.2)
            if loc is None:
                return 0.2
            return dist if (q - loc).dot(nn) >= 0 else -dist
        Q0 = dict(P.Q)
        local = {}
        for s in sides:
            for part, ids in idx[s].items():
                o = P.pos(s + part); Qi = P.q(s + part).inverted()
                vs = [co[i] for i in ids]
                if part == "Arm":
                    vs = [v for v in vs if (v - o).length > 0.122]
                step = max(1, len(vs) // (200 if part == "Hand" else 140))
                local[s, part] = [Qi @ (v - o) for v in vs[::step]]
        cache, cost, Qs = {}, np.zeros(len(cands)), [None] * len(cands)
        m0 = P.measure()
        for i, (off, ex) in enumerate(cands):
            short = sum(d for _, d in pose(P, Q0, off, ex))
            Qs[i] = dict(P.Q)
            m1 = P.measure()           # a wrist bent further than the source's is paid for
            bent = sum(max(0.0, abs(m1["wrist_dev_" + s]) - max(35.0, abs(m0["wrist_dev_" + s]))) for s in sides)
            pen, worst = 0.0, 0.0
            for k, (s, e) in enumerate(zip(sides, ex)):
                key = (s, e, tuple(off))
                if key not in cache:
                    n_in, w = 0, 0.0
                    for part in ("Arm", "ForeArm", "Hand"):
                        o_ = P.pos(s + part); Q_ = P.q(s + part)
                        for p in local[s, part]:
                            d = -signed(o_ + Q_ @ p)
                            if d > DEPTH:
                                n_in += 1; w = max(w, d)
                    cache[key] = (n_in, w)
                pen += 0.003 * cache[key][0]; worst = max(worst, cache[key][1])
            for it, pts in local_items.items():
                key = (it, tuple(off))
                if key not in cache:
                    M = Matrix.Translation(off) @ hold[f]
                    ds = [-signed(M @ p) for p in pts]
                    cache[key] = (sum(d > 0.004 for d in ds), max([d for d in ds if d > 0.004], default=0.0))
                pen += 0.004 * cache[key][0]; worst = max(worst, cache[key][1])
            cost[i] = 60 * worst + 8 * pen + off.length + 0.001 * sum(abs(e) for e in ex) + 20 * short + 0.02 * bent
        P.Q = Q0
        table.append(Qs); costs.append(cost)
    if saved is None:
        # smooth choice over the clip; only the cheapest candidates of each frame take part
        keep = []
        for c in costs:
            keep.append(np.array([zero]) if c is None else np.union1d(np.argsort(c)[:250], [zero]))
        costs = [np.zeros(len(cands)) if c is None else c for c in costs]
        acc = costs[0][keep[0]]; back = []
        for f in range(1, len(poses)):
            a, b = keep[f - 1], keep[f]
            step = np.linalg.norm(off_a[a][:, None, :] - off_a[b][None, :, :], axis=2)
            T = 3.0 * step * (1.0 + 8.0 * (step > 0.07)) + 0.002 * np.abs(sw_a[a][:, None, :] - sw_a[b][None, :, :]).sum(2)
            tot = acc[:, None] + T
            back.append(np.argmin(tot, axis=0)); acc = tot.min(axis=0) + costs[f][b]
        j = int(np.argmin(acc)); path = [j]
        for bk in reversed(back):
            j = int(bk[j]); path.append(j)
        path.reverse()
        saved = [int(keep[f][path[f]]) for f in range(len(poses))]
        os.makedirs(os.path.dirname(cpath), exist_ok=True)
        json.dump(saved, open(cpath, "w"))

    for f, P in enumerate(poses):
        off, ex = cands[saved[f]]
        Q0 = dict(P.Q)
        if saved[f] != zero:
            list(pose(P, Q0, off, ex))
        if carry:
            for m in mats.values():
                m[f] = Matrix.Translation(off) @ m[f]
        if off.length > 0 or any(ex):
            print("CLEAR %s %s f%02d off (%.3f %.3f %.3f) swivel %s" % (name, "+".join(sides), f, off.x, off.y, off.z, ex), flush=True)

    _exact(rig, poses, mats, sides, idx, core_polys, pose, name)


def _exact(rig, poses, mats, sides, idx, core_polys, pose, name):
    """the search above moves arm points rigidly with their bones; skin by the shoulder deforms. Frames that the real mesh
    still shows inside: elbow swivels tried on the mesh itself, ramped over the frames around"""
    ids = {s: [i for part, v in idx[s].items() for i in v] for s in sides}
    upper = {i for s in sides for i in idx[s]["Arm"]}

    def depth(P):
        co = _verts(rig, P); bvh = BVHTree.FromPolygons(co, core_polys)
        sh = {s: P.pos(s + "Arm") for s in sides}
        n, worst = 0, 0.0
        for s in sides:
            for i in ids[s]:
                if i in upper and (co[i] - sh[s]).length <= 0.122:
                    continue
                loc, nn, _, dist = bvh.find_nearest(co[i], 0.2)
                if loc is not None and (co[i] - loc).dot(nn) < 0 and dist > 0.012:
                    n += 1; worst = max(worst, dist)
        return worst, n

    def turned(P, ex, k):
        Q0 = dict(P.Q)
        list(pose(P, Q0, Vector(), [e * k for e in ex]))
        return Q0
    bad = [f for f, P in enumerate(poses) if depth(P)[0] > 0]
    steps = (0, -15, 15, -30, 30, -45, 45, 60)
    combos = [(a,) for a in steps] if len(sides) == 1 else [(a, b) for a in steps for b in steps]
    done = set()
    for f in bad:
        if f in done:
            continue
        P = poses[f]
        best = None
        for ex in sorted(combos, key=lambda c: sum(map(abs, c))):
            Q0 = turned(P, ex, 1.0)
            d = depth(P)
            P.Q = Q0
            score = (round(d[0], 3), d[1])
            if best is None or score < best[0]:
                best = (score, ex)
            if d[0] == 0:
                break
        ex = best[1]
        print("CLEAR %s exact f%02d swivel %s left depth %.3f" % (name, f, ex, best[0][0]), flush=True)
        for g, k in ((f - 3, .25), (f - 2, .5), (f - 1, .75), (f, 1.0), (f + 1, .75), (f + 2, .5), (f + 3, .25)):
            if 0 <= g < len(poses) and g not in done and any(ex):
                turned(poses[g], ex, k)
        done.add(f)

def ground(rig, poses, mats):
    sh = rig.shapes()["feet"]
    ids = [i for s in rk.SIDES for i in sh[s]["heel"] + sh[s]["toe"]]
    lift = []
    for P in poses:
        co = _verts(rig, P)
        lift.append(max(0.0, -min(co[i].z for i in ids) - 0.004))
    for f, (P, dz) in enumerate(zip(poses, lift)):
        P.hip = P.hip + Vector((0, 0, dz))
        for m in mats.values():
            m[f] = Matrix.Translation((0, 0, dz)) @ m[f]
    print("CLEAR ground lift max %.3f m" % max(lift), flush=True)
