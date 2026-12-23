"""Clip audit of the finished outfit on real animation frames (evaluated meshes, exactly what glTF skinning gives).

  blender -b <blend> --python tools/blender/outfit56/check.py -- [clip:step ...] [--limit=0.25]

A skin vertex POKES when, looking straight out from it, nothing of the outfit is in front, but a garment that covered it at
rest lies 1-60 mm UNDER the skin. Prints the share of covered skin, and the largest bare spot on one body part (an ear through a hood is a tiny share but a plain fault);
exit code 1 when a run clip is over either limit.
"""
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
limit = float(next((a.split("=")[1] for a in A if a.startswith("--limit=")), 0.25)); A = [a for a in A if not a.startswith("--")]
SPOT = 1.5                                                       # cm2 of one body part showing in one frame: an ear or a knuckle is a fault however small its share
clips = A or ["Run_03:1", "Running:1", "Walking:2"]
sc = bpy.context.scene; SEX = "m" if "rig_m" in bpy.data.objects else "f"; rig = bpy.data.objects["rig_" + SEX]; body = bpy.data.objects["body_" + SEX]
parts = [o for o in bpy.data.objects if "slot" in o]


def geo(o, dg):
    e = o.evaluated_get(dg); m = e.to_mesh(); n = len(m.vertices); v = np.empty(n * 3); m.vertices.foreach_get("co", v)
    m.calc_loop_triangles(); t = np.empty(len(m.loop_triangles) * 3, np.int32); m.loop_triangles.foreach_get("vertices", t)
    nn = np.empty(n * 3); m.vertices.foreach_get("normal", nn); e.to_mesh_clear(); return v.reshape(-1, 3), t.reshape(-1, 3), nn.reshape(-1, 3)


def state():
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    B = geo(body, dg); G = {o.name: geo(o, dg) for o in parts}
    return B, {k: BVHTree.FromPolygons(v.tolist(), t.tolist()) for k, (v, t, _) in G.items()}


rig.data.pose_position = "REST"; (V, T, N), bv = state()
idx = np.arange(0, len(V), 2)
cover = {k: np.zeros(len(V), bool) for k in bv}
for i in idx:
    p, n = Vector(V[i]), Vector(N[i])
    for k, b in bv.items():
        if b.ray_cast(p + n * 0.0002, n, 0.25)[0] is not None:
            cover[k][i] = True
ar = np.zeros(len(V)); tri = 0.5 * np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
for c in range(3):
    np.add.at(ar, T[:, c], tri / 3)
ar *= 2e4                                                        # cm2 of skin per tested vertex (every second one is tested)
names = {g.index: g.name.replace("mixamorig:", "") for g in body.vertex_groups}; dom = [max(v.groups, key=lambda g: g.weight).group for v in body.data.vertices]
any_cover = np.any(list(cover.values()), axis=0); print("covered skin samples", int(any_cover.sum()), {k: int(v.sum()) for k, v in cover.items()})
rig.data.pose_position = "POSE"
if rig.animation_data is None:
    rig.animation_data_create()
bad = False
for spec in clips:
    c, st = spec.split(":"); act = bpy.data.actions[c]; rig.animation_data.action = act
    if act.slots:
        rig.animation_data.action_slot = act.slots[0]
    a, b_ = act.frame_range; worst = (0, None); tot = []; where = {}; spot = (0, None, None)
    for f in np.arange(a, b_ + 1e-6, float(st)):
        sc.frame_set(int(f)); (V, T, N), bv = state(); skin = BVHTree.FromPolygons(V.tolist(), T.tolist()); n_bad = 0; area = {}
        for i in np.flatnonzero(any_cover):
            p, n = Vector(V[i]), Vector(N[i])
            if any(b.ray_cast(p + n * 0.0002, n, 0.6)[0] is not None for b in bv.values()):
                continue                                          # something is in front
            if skin.ray_cast(p + n * 0.002, n, 0.25)[0] is not None:
                continue                                          # deep in a body fold, not to be seen
            for k, b in bv.items():
                if cover[k][i]:
                    h = b.ray_cast(p - n * 0.0002, -n, 0.060)
                    if h[0] is not None and h[3] > 0.001:
                        n_bad += 1; area[names[dom[i]]] = area.get(names[dom[i]], 0) + ar[i]; key = (k, names[dom[i]]); where[key] = where.get(key, 0) + 1; break
        for r, a_ in area.items():
            if a_ > spot[0]:
                spot = (a_, r, f)
        pc = 100 * n_bad / any_cover.sum(); tot.append(pc)
        if pc > worst[0]:
            worst = (pc, f)
    ok = worst[0] <= limit and spot[0] <= SPOT; bad |= (not ok and c.startswith("Run"))
    print(f"AUDIT {c:28s} mean {np.mean(tot):.3f}%  worst {worst[0]:.3f}% at frame {worst[1]}  largest spot {spot[0]:.1f} cm2 on {spot[1]} at frame {spot[2]}  {'PASS' if ok else 'OVER'}  {sorted(where.items(), key=lambda x: -x[1])[:5]}")
sys.stdout.flush()
if bad:
    sys.exit(1)
