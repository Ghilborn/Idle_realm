"""Capes with natural fabric movement, for pre-rendered sprites.

A cape is three strands (left, centre, right) of four linked segments hanging from the back of
the chest; each segment carries a rigid panel (so it voxelizes like every other part). Per
animation the strand points are simulated (Verlet with gravity, air drag, a little periodic
flutter, fixed segment lengths, strands tied together, and pushed out behind the body),
then each segment is aimed at the next point. Looping animations are simulated round and
round until settled and the last bit of drift spread over the loop, so they loop cleanly;
one-shots start from a cape settled at rest.

    STYLES: name -> dict(length, width, flare, colours...)
    build_cape(rig, style) -> Cape;  cape.simulate(rig, pose_frame, n, loop, run)
"""
import math

import bpy
import mathutils

import common as C
import hero_model as M
import render_characters as R

V3 = mathutils.Vector
STRANDS = (-1, 0, 1)
SEGS = 4

STYLES = {
    "travel": dict(length=0.6, width=0.44, flare=1.2, cols=("#4a5a3a", "#5e7048", "#748a58"), lining=("#6a3226", "#7a3a2a", "#8e4a36"),
                   hood=True, clasp=True),
    "mage": dict(length=1.05, width=0.48, flare=1.45, cols=("#2a2858", "#3a3a7a", "#4e4e9a"), hem=("#a8843e", "#c8a050", "#dcb868"),
                 collar=True),
    "ranger": dict(length=0.82, width=0.46, flare=1.3, cols=("#3e3a2c", "#554e3a", "#6a6248"), tattered=True, mantle=True),
    "capelet": dict(length=0.3, width=0.46, flare=1.15, cols=("#b8ae96", "#d2c8ae", "#e8e0cc"), hem=("#24486e", "#2e5a8a", "#3e6c9e")),
}


class Cape:
    def __init__(self, rig, style):
        self.st = STYLES[style]
        self.seg_len = self.st["length"] / SEGS
        b = rig.b
        self.anchor_local = {c: V3((c * 0.11, -0.12, b.chest_h - 0.04)) for c in STRANDS}
        self.empties = {}
        chest = rig.j["chest"]
        for c in STRANDS:
            parent = chest
            for k in range(SEGS):
                e = bpy.data.objects.new(f"cape_{c}_{k}", None)
                bpy.context.scene.collection.objects.link(e)
                e.parent = parent
                e.location = self.anchor_local[c] if k == 0 else (0, 0, -self.seg_len)
                e.rotation_mode = "XYZ"
                self.empties[(c, k)] = e
                parent = e
        self._panels()

    def _panels(self):
        st = self.st
        mat = M.fabric("cape_" + st["cols"][1], st["cols"])
        w0 = st["width"] / 3 + 0.035
        for (c, k), e in self.empties.items():
            w = w0 * (1 + (st["flare"] - 1) * (k + 0.5) / SEGS)
            L = self.seg_len + 0.03
            if st.get("tattered") and k == SEGS - 1:
                for j in range(5):  # ragged strips of different lengths
                    ln = self.seg_len * (0.55 + 0.45 * ((j * 37 + c * 11) % 5) / 4)
                    R.box(e, (w / 5 + 0.006, 0.03, ln), mat, loc=(-w / 2 + w / 10 + j * w / 5, 0, -ln / 2), tag="body")
            else:
                R.box(e, (w, 0.03, L), mat, loc=(0, 0, -self.seg_len / 2), tag="body")
            if st.get("lining") and c != 0:
                R.box(e, (0.03, 0.035, L), M.fabric("lining", st["lining"]), loc=(c * (w / 2 - 0.012), 0.004, -self.seg_len / 2), tag="body")
            if st.get("hem") and k == SEGS - 1:
                R.box(e, (w + 0.004, 0.036, 0.035), M.fabric("hem_" + st["hem"][1], st["hem"]), loc=(0, 0, -self.seg_len + 0.0), tag="body")

    @staticmethod
    def extras(rig, style):
        """Collar, lowered hood, clasp or mantle: rigid on the chest."""
        st = STYLES[style]
        chest, b = rig.j["chest"], rig.b
        mat = M.fabric("cape_" + st["cols"][1], st["cols"])
        if st.get("hood"):
            R.ball(chest, 0.1, mat, loc=(0, -0.13, b.chest_h + 0.02), scale=(1.2, 0.7, 0.6), tag="body")
        if st.get("clasp"):
            R.box(chest, (0.035, 0.02, 0.035), M.brass(), loc=(-0.1, 0.11, b.chest_h - 0.03), tag="body")
        if st.get("collar"):
            for s in (-1, 1):
                R.box(chest, (0.13, 0.025, 0.13), mat, loc=(s * 0.08, -0.06, b.chest_h + 0.05), rot=(math.radians(-15), 0, math.radians(s * 25)), tag="body")
        if st.get("mantle"):
            R.ball(chest, 0.2, M.fabric("mantle", ("#3e2716", "#5a3a22", "#6e4a2c")), loc=(0, -0.02, b.chest_h - 0.03),
                   scale=(1.25, 0.95, 0.35), tag="body")

    # --- simulation ------------------------------------------------------------------

    def _anchors(self, rig):
        bpy.context.view_layer.update()
        m = rig.j["chest"].matrix_world
        return {c: m @ self.anchor_local[c] for c in STRANDS}

    def simulate(self, rig, pose_frame, n, loop, run=False, settle_pose=None):
        """pose_frame(i) poses the rig for frame i. Returns per-frame strand points."""
        frames_m = []
        for i in range(n):
            pose_frame(i)
            bpy.context.view_layer.update()
            frames_m.append((self._anchors(rig), rig.j["chest"].matrix_world.copy(), rig.j["pelvis"].matrix_world.copy()))
        start = frames_m[0]
        if settle_pose is not None:
            settle_pose()
            bpy.context.view_layer.update()
            start = (self._anchors(rig), rig.j["chest"].matrix_world.copy(), rig.j["pelvis"].matrix_world.copy())
        pts = {c: [start[0][c] - V3((0, 0, self.seg_len * k)) for k in range(SEGS + 1)] for c in STRANDS}
        prev = {c: [p.copy() for p in pts[c]] for c in STRANDS}
        state = (pts, prev)
        forward = (frames_m[0][1].to_3x3() @ V3((0, 1, 0)))
        forward.z = 0
        forward.normalize()
        wind = -forward * (1.4 if run else 0.0)
        cycles = 5 if loop else 1
        if not loop:
            for _ in range(20):  # let it settle at the start pose
                state = self._step(state, start, start, 0, n, wind * 0)
        out = []
        for cyc in range(cycles):
            rec = []
            for i in range(n):
                nxt = frames_m[(i + 1) % n] if loop or i + 1 < n else frames_m[i]
                state = self._step(state, frames_m[i], nxt, i, n, wind)
                rec.append({c: [p.copy() for p in state[0][c]] for c in STRANDS})
            out = rec
        if loop:  # spread the remaining drift over the loop so frame n meets frame 0
            first = out[0]
            last_next = self._step(state, frames_m[-1], frames_m[0], n - 1, n, wind)[0]
            for c in STRANDS:
                for k in range(SEGS + 1):
                    e = last_next[c][k] - first[c][k]
                    for i in range(n):
                        out[i][c][k] = out[i][c][k] - e * (i + 1) / n
        return out

    def _step(self, state, fa, fb, i, n, wind, sub=8, fps=10.0):
        pts, prev = state
        dt = 1.0 / fps / sub
        g = V3((0, 0, -9.8))
        for s in range(sub):
            t = (s + 1) / sub
            anchors = {c: fa[0][c].lerp(fb[0][c], t) for c in STRANDS}
            chest_inv = fa[1].inverted()
            pelvis_inv = fa[2].inverted()
            for c in STRANDS:
                P, Q = pts[c], prev[c]
                for k in range(1, SEGS + 1):
                    v = (P[k] - Q[k]) / dt
                    phase = 2 * math.pi * (2 * (i + t) / n) + c * 1.3 + k * 0.7
                    flutter = V3((math.sin(phase), math.cos(phase * 1.3), 0)) * (0.25 * k)
                    a = g + (wind + flutter - v) * 3.5
                    nxt = P[k] + (P[k] - Q[k]) * 0.94 + a * dt * dt
                    Q[k], P[k] = P[k], nxt
                P[0] = anchors[c]
                Q[0] = anchors[c]
            for _ in range(4):
                for c in STRANDS:
                    P = pts[c]
                    for k in range(1, SEGS + 1):  # segment length
                        d = P[k] - P[k - 1]
                        P[k] = P[k - 1] + d.normalized() * self.seg_len
                    for k in range(1, SEGS + 1):  # stay behind the back and the hips
                        for inv, lim, frame in ((chest_inv, -0.14, fa[1]), (pelvis_inv, -0.17, fa[2])):
                            lp = inv @ P[k]
                            if lp.y > lim and lp.z < 0.45:
                                lp.y = lim
                                P[k] = frame @ lp
                        if P[k].z < 0.03:
                            P[k].z = 0.03
                for k in range(1, SEGS + 1):  # strands keep their spacing
                    for a_, b_ in ((-1, 0), (0, 1)):
                        A, B = pts[a_][k], pts[b_][k]
                        want = self.st["width"] / 3 * (1 + (self.st["flare"] - 1) * k / SEGS)
                        d = B - A
                        corr = d.normalized() * (d.length - want) * 0.25
                        pts[a_][k] = A + corr
                        pts[b_][k] = B - corr
        return pts, prev

    def apply(self, rig, frame_pts):
        """Aim every segment at the next simulated point (call after posing the rig)."""
        bpy.context.view_layer.update()
        right = rig.j["chest"].matrix_world.to_3x3() @ V3((1, 0, 0))
        for k in range(SEGS):
            for c in STRANDS:
                p, q = frame_pts[c][k], frame_pts[c][k + 1]
                z = -(q - p).normalized()
                x = (right - z * right.dot(z)).normalized()
                y = z.cross(x)
                m = mathutils.Matrix((x, y, z)).transposed().to_4x4()
                m.translation = p
                e = self.empties[(c, k)]
                e.matrix_world = m
            bpy.context.view_layer.update()

    def key(self, frame):
        for e in self.empties.values():
            e.keyframe_insert("rotation_euler", frame=frame)
            e.keyframe_insert("location", frame=frame)


def build_cape(rig, style):
    Cape.extras(rig, style)
    return Cape(rig, style)
