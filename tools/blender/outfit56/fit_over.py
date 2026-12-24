"""Lift a loose piece (net, strap, cape) over the clothes it is worn with, and let it move with them.

  blender -b <outfit blend> --python-exit-code 1 --python tools/blender/outfit56/fit_over.py -- <piece object> <clothes .glb> <mesh name parts, comma> [gap in metres]

Pushes the piece outward, smoothly, until it lies `gap` over the named meshes of the .glb (rest pose), takes their weights where it lies on them, and saves the blend. Keep a copy of the blend first."""
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

A = sys.argv[sys.argv.index("--") + 1:]; gap = float(A[3]) if len(A) > 3 else 0.006; ob = bpy.data.objects[A[0]]
for o in bpy.data.objects:
    if o.type == "ARMATURE":
        o.data.pose_position = "REST"
old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=A[1]); new = [o for o in bpy.data.objects if o not in old]
for o in new:
    if o.type == "ARMATURE":
        o.data.pose_position = "REST"
bpy.context.view_layer.update(); V, T, W = [], [], []
for o in new:
    if o.type == "MESH" and any(n in o.name for n in A[2].split(",")):
        k = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; T += [tuple(i + k for i in p.vertices) for p in o.data.polygons]; W += [{o.vertex_groups[g.group].name: g.weight for g in v.groups} for v in o.data.vertices]
assert V, "no such clothes mesh"
bv = BVHTree.FromPolygons(V, T); kc = KDTree(len(V)); [kc.insert(p, i) for i, p in enumerate(V)]; kc.balance()
M = ob.matrix_world; P = np.array([M @ v.co for v in ob.data.vertices]); axis = np.array([0.0, np.mean([v.y for v in V]), 0.0]); n = len(P)
ks = lambda Q: (lambda k: ([k.insert(q, i) for i, q in enumerate(Q)], k.balance(), k)[2])(KDTree(len(Q)))


def outward(p):      # from the middle of the trunk, or of the arm, to the point: never folded back by a wrinkle
    x = np.clip(p[0], -0.115, 0.115); c = np.array([x, axis[1] + 0.02, min(p[2], 1.44)]); d = p - c; d[2] = max(d[2], 0) if p[2] > 1.40 else 0.25 * d[2]; return d / max(np.linalg.norm(d), 1e-6)


D = np.array([outward(p) for p in P]); lifted = np.zeros(n)
e = np.zeros(n)
for i in range(n):
    h = bv.ray_cast(Vector(P[i] + D[i] * 0.045), Vector(-D[i]), 0.095)      # (further out is another part, such as a sleeve)
    if h[0] is not None:
        e[i] = max(0.0, 0.045 - h[3] + gap)
kd = ks(P); far = np.array([max([e[j] * max(0.0, 1 - d / 0.030) ** 0.5 for _c, j, d in kd.find_n(P[i], 60)] + [e[i]]) for i in range(n)])      # a cord is lifted whole, not where it touches only
sm = np.array([np.mean([far[j] for _c, j, _d in kd.find_n(P[i], 40)]) for i in range(n)]); lifted = np.maximum(sm, e); Q = P + D * lifted[:, None]; I = M.inverted()
for v, q in zip(ob.data.vertices, Q):
    v.co = I @ Vector(q)
near = 0
for v, q in zip(ob.data.vertices, Q):
    f = [(i, d) for _c, i, d in kc.find_n(Vector(q), 6) if d < 0.06]
    if not f:
        continue
    near += 1; s = {}; tot = sum(1 / (d + 0.004) for _i, d in f)
    for i, d in f:
        for g, w in W[i].items():
            s[g] = s.get(g, 0) + w / (d + 0.004) / tot
    for g in list(v.groups):
        ob.vertex_groups[g.group].remove([v.index])
    top = sorted(s.items(), key=lambda t: -t[1])[:4]; z = sum(w for _g, w in top)
    for g, w in top:
        (ob.vertex_groups.get(g) or ob.vertex_groups.new(name=g)).add([v.index], w / z, "REPLACE")
print(f"FIT {ob.name}: {n} points, lifted {np.mean(lifted) * 1000:.1f} mm on average, {lifted.max() * 1000:.1f} mm at most; {near} move with the clothes")
for o in new:
    bpy.data.objects.remove(o, do_unlink=True)
bpy.data.orphans_purge(do_recursive=True)
for o in bpy.data.objects:
    if o.type == "ARMATURE":
        o.data.pose_position = "POSE"
bpy.ops.wm.save_mainfile()
