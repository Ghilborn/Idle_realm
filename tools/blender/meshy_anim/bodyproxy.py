"""Mesh-faithful body proxy for the solvers (owner 2026-12-19, strict no-clipping rule).

BodyProxy(rig): signed-distance grids (1 cm) of the rest 'core' surface (trunk, neck, head, legs: strict_audit's classes) kept
in each core bone's own rest frame. sd(P, p) = how far (m) the posed point p is outside the body (negative = inside), for a
Pose P: the point is carried back into every nearby bone's rest frame (rest = RH + Q^T (p - pos)) and looked up there.
arm_points(P, side) = (point, radius) samples along the posed upper arm, forearm and hand (radii measured from the rest mesh),
arm_clear(P, side) = min(sd - radius): how far the arm's SKIN is from the body at its worst sample (>= 0 means clear).
Used by tool_work.py's arm cost and prop checks; the final word stays with strict_audit.check on the real posed mesh.
"""
import bpy, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import strict_audit as SA

H = 0.01
PARTS = [('Hips', ['Hips']), ('Spine', ['Spine']), ('Spine1', ['Spine1']), ('Spine2', ['Spine2']), ('Neck', ['Neck']),
         ('Head', ['Head', 'HeadTop_End']),
         ('RightUpLeg', ['RightUpLeg']), ('LeftUpLeg', ['LeftUpLeg']), ('RightLeg', ['RightLeg']), ('LeftLeg', ['LeftLeg'])]
CAP = 0.20


class BodyProxy:
    def __init__(self, rig):
        self.r = rig
        cls = SA._classes(rig)
        polys = SA._core_polys(rig, cls)
        verts = [v.co.copy() for v in rig.body.data.vertices]
        bvh = BVHTree.FromPolygons(verts, polys, epsilon=0.0)
        vg = {g.index: g.name.split(':')[-1] for g in rig.body.vertex_groups}
        dom = {}
        for v in rig.body.data.vertices:
            if v.groups:
                dom[v.index] = vg[max(v.groups, key=lambda g: g.weight).group]
        self.parts = []
        for bone, names in PARTS:
            if bone not in rig.BN:
                continue
            pts = np.array([tuple(verts[i]) for i, n in dom.items() if n in names and cls[i] == 'core'])
            if len(pts) < 20:
                continue
            lo, hi = pts.min(0) - 0.07, pts.max(0) + 0.07
            n = np.ceil((hi - lo) / H).astype(int) + 1
            arr = np.full(tuple(n), CAP, dtype=np.float32)
            for i in range(n[0]):
                for j in range(n[1]):
                    for k in range(n[2]):
                        q = Vector((lo[0] + i * H, lo[1] + j * H, lo[2] + k * H))
                        nl, nn, _, dist = bvh.find_nearest(q, CAP)
                        if nl is None:
                            continue
                        arr[i, j, k] = (dist if (q - nl).dot(nn) >= 0 else -dist)
            ctr = Vector(((lo + hi) / 2).tolist())
            rad = float(np.linalg.norm((hi - lo) / 2)) + 0.02
            self.parts.append((bone, lo, n, arr, ctr, rad))
        print('PROXY parts', [(p[0], tuple(p[2])) for p in self.parts], flush=True)
        # arm skin radii (90th percentile of the distance to the bone segment, 3 bins)
        self.rad = {}
        for s in ('Right', 'Left'):
            for b, nxt in ((s + 'Arm', s + 'ForeArm'), (s + 'ForeArm', s + 'Hand')):
                a, c = rig.RH[b], rig.RH[nxt]
                ax = c - a
                L2 = ax.length_squared
                bins = [[], [], []]
                for i, n in dom.items():
                    if n == b:
                        t = (verts[i] - a).dot(ax) / L2
                        if 0.0 <= t <= 1.0:
                            d = (verts[i] - (a + ax * t)).length
                            bins[min(2, int(t * 3))].append(d)
                self.rad[b] = [float(np.percentile(x, 90)) if len(x) > 10 else 0.04 for x in bins]
        print('PROXY arm radii', {k: [round(x, 3) for x in v] for k, v in self.rad.items() if k.startswith('Right')}, flush=True)

    def _frames(self, P):
        fr = getattr(P, '_bp_frames', None)
        if fr is None:
            fr = P._bp_frames = {}
        return fr

    def sd(self, P, p, only=None):
        """signed distance (m) of world point p outside the core body; CAP when far"""
        fr = self._frames(P)
        best = CAP
        r = self.r
        px, py, pz = p
        for bone, lo, n, arr, ctr, rad in self.parts:
            f = fr.get(bone)
            if f is None:
                pb, Q = P.pos(bone), P.q(bone)
                cw = pb + Q @ (ctr - r.RH[bone])
                f = fr[bone] = (pb, Q.transposed(), cw.x, cw.y, cw.z, (rad + CAP) ** 2)
            pb, QT, cx, cy, cz, r2 = f
            if (px - cx) ** 2 + (py - cy) ** 2 + (pz - cz) ** 2 > r2:
                continue
            pr = r.RH[bone] + QT @ (p - pb)
            i, j, k = int(round((pr.x - lo[0]) / H)), int(round((pr.y - lo[1]) / H)), int(round((pr.z - lo[2]) / H))
            if 0 <= i < n[0] and 0 <= j < n[1] and 0 <= k < n[2]:
                v = float(arr[i, j, k])
                if v < best:
                    best = v
        return best

    def arm_points(self, P, side):
        sh, el, wr = P.pos(side + 'Arm'), P.pos(side + 'ForeArm'), P.pos(side + 'Hand')
        ru, rf = self.rad[side + 'Arm'], self.rad[side + 'ForeArm']
        pts = [(sh.lerp(el, 0.55), max(ru[1], 0.03)), (sh.lerp(el, 0.85), max(ru[2], 0.03)),
               (el, max(ru[2], rf[0], 0.035)),
               (el.lerp(wr, 0.3), max(rf[0], 0.03)), (el.lerp(wr, 0.6), max(rf[1], 0.025)), (el.lerp(wr, 0.9), max(rf[2], 0.025))]
        return pts

    def arm_clear(self, P, side):
        """min over the arm's samples of (distance outside the body - skin radius)"""
        c = CAP
        for p, rad in self.arm_points(P, side):
            c = min(c, self.sd(P, p) - rad)
        return c
