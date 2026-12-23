"""Body access for the outfits: surface rays, skin weights, posed frames, and the clip solver.

Everything is plain numpy in world space (metres, z up, front = -y, the body's left = +x). The body GLB is only read.
"""
import os

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import gaussian_filter1d

# the two bodies. Choose with the environment variable OUTFIT_SEX=m, or os.environ["OUTFIT_SEX"] = "m" before importing kit; default f
SEXES = {
    "f": {"glb": "A:/IdleRealm/art_src/characters/female/working/Rigged_Female_longarm.glb", "art": "A:/IdleRealm/3d assets/56 outfits/working/female",
          "word": "Female", "joints": 52, "ankle": 0.104, "knee": 0.594, "hip": 1.106, "head_y": 0.14, "axis": ([0.1, 0.6, 1.1, 1.3, 1.5], [0.0, 0.02, 0.05, 0.08, 0.10])},
    "m": {"glb": "A:/IdleRealm/reference_art/characters/Meshy/Outputs/Male Hero/Rigged Male with Animations.glb", "art": "A:/IdleRealm/3d assets/56 outfits/working/male",
          "word": "Male", "joints": 28, "ankle": 0.104, "knee": 0.527, "hip": 1.002, "head_y": 0.11, "axis": ([0.1, 0.53, 1.0, 1.2, 1.35, 1.5], [0.0, 0.0, 0.038, 0.043, 0.080, 0.115])},
}
SEX = os.environ.get("OUTFIT_SEX", "f"); CFG = dict(SEXES[SEX]); GLB = CFG["glb"]

# Both body files lean 6 degrees back (toes up, neck behind the heels). Outfits are shaped on the body turned upright, and Piece.build turns
# the finished points back, so they sit on the body as it is in the file. Scripts written before this set OUTFIT_TILTED=1 and work on the
# leaning body. The settings above are for the leaning body and are converted here.
TILT = 0.0 if os.environ.get("OUTFIT_TILTED") else 6.0
_a = np.radians(TILT); _c, _s = np.cos(_a), np.sin(_a); _y0 = 0.03                # turned about the side-to-side axis through the heels
FORWARD = np.array([[1, 0, 0, 0], [0, _c, -_s, _y0 - _c * _y0], [0, _s, _c, -_s * _y0], [0, 0, 0, 1.0]]); BACK = np.linalg.inv(FORWARD)


def turn(M, P):
    """points P (n x 3) through the 4 x 4 matrix M"""
    P = np.asarray(P, float); return P @ M[:3, :3].T + M[:3, 3]


if TILT:
    up = lambda y, z: turn(FORWARD, [[0, y, z]])[0, 1:]
    z_, y_ = CFG["axis"]; q_ = [up(y, z) for y, z in zip(y_, z_)]; CFG["axis"] = ([float(q[1]) for q in q_], [float(q[0]) for q in q_])
    CFG["head_y"] = float(up(CFG["head_y"], 1.79)[0])
    for k_, jy in (("ankle", -0.026), ("knee", 0.004), ("hip", 0.036)):
        CFG[k_] = float(up(jy, CFG[k_])[1])
    CFG["knee_y"] = float(up(0.01, SEXES[SEX]["knee"])[0])
else:
    CFG["knee_y"] = 0.01
PRE = "mixamorig:"


def sstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Body:
    def __init__(self, load=True):
        if load:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.gltf(filepath=GLB)
            ico = bpy.data.objects.get("Icosphere")
            if ico:
                bpy.data.objects.remove(ico)
        self.rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
        self.obj = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("Mesh", "body")))
        self.bones = [b.name for b in self.rig.data.bones]
        self.bi = {b.replace(PRE, ""): i for i, b in enumerate(self.bones)}
        me = self.obj.data; n = len(me.vertices)
        co = np.empty(n * 3, np.float64); me.vertices.foreach_get("co", co); self.V = turn(FORWARD, co.reshape(-1, 3))
        me.calc_loop_triangles()
        t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); self.T = t.reshape(-1, 3)
        gi = {g.index: self.bones.index(g.name) for g in self.obj.vertex_groups if g.name in self.bones}
        W = np.zeros((n, len(self.bones)))
        for v in me.vertices:
            for g in v.groups:
                if g.group in gi:
                    W[v.index, gi[g.group]] = g.weight
        W /= np.maximum(W.sum(1, keepdims=True), 1e-9); self.W = W
        self.bvh = self._bvh(self.V, self.T)
        arm = self.mask(["LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand"], fingers=True)
        head = self.mask(["Head"])
        legs = self.mask(["LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"])
        self.arm_w = arm
        self.torso = self._sub(arm < 0.5)
        self.lower = self._sub(arm < 0.02)
        self.headm = self._sub(head > 0.35)
        self.leg = {s: self._sub(self.mask([p + b for b in ("UpLeg", "Leg", "Foot", "ToeBase")]) > 0.5) for s, p in ((1, "Left"), (-1, "Right"))}
        self.foot = {s: self._sub((self.mask([p + "Foot", p + "ToeBase"]) > 0.3)) for s, p in ((1, "Left"), (-1, "Right"))}
        self.legs = self._sub(legs > 0.5)

    def mask(self, names, fingers=False):
        w = sum(self.W[:, self.bi[n]] for n in names if n in self.bi)
        if fingers:
            w = w + sum(self.W[:, i] for b, i in self.bi.items() if "Hand" in b and b not in ("LeftHand", "RightHand"))
        return w

    def _bvh(self, V, T):
        return BVHTree.FromPolygons([tuple(v) for v in V], [tuple(int(i) for i in t) for t in T])

    def _sub(self, m):
        T = self.T[m[self.T].all(1)]
        return self._bvh(self.V, T)

    # ------------------------------------------------ surface queries
    def ray(self, bvh, o, d, far):
        h = bvh.ray_cast(Vector(o), Vector(d), far)
        return None if h[0] is None else np.array(h[0])

    def ring(self, bvh, c, thetas, reach=0.6):
        """radius from axis point c (3) toward each angle (deg, 0 = front, + = her left); nan where nothing is hit"""
        out = np.full(len(thetas), np.nan)
        for i, a in enumerate(np.radians(thetas)):
            d = np.array([np.sin(a), -np.cos(a), 0.0])
            h = self.ray(bvh, c + d * reach, -d, reach)
            if h is not None:
                out[i] = reach - np.linalg.norm(h - (c + d * reach))
        return out

    def shell(self, bvh, cy, thetas, zs, reach=0.6):
        """r[z, theta] over a closed ring of angles, holes filled round the ring"""
        R = np.array([self.ring(bvh, np.array([0.0, float(cy(z)), z]), thetas, reach) for z in zs])
        for r in R:
            ok = np.isfinite(r)
            if ok.any() and not ok.all():
                t = np.arange(len(r)); r[~ok] = np.interp(t[~ok], t[ok], r[ok], period=len(r))
        return R

    def weights(self, P, bvh=None):
        """skin weights of the nearest body surface point"""
        bvh = bvh or self.bvh
        # sub-BVHs keep the full vertex list but their own face list: look the triangle up by its own vertices
        P = np.asarray(P, float); out = np.zeros((len(P), len(self.bones)))
        for i, p in enumerate(P):
            q, nrm, f, d = self.bvh.find_nearest(Vector(p))
            a, b, c = self.V[self.T[f]]
            v0, v1, v2 = b - a, c - a, np.array(q) - a
            d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
            den = d00 * d11 - d01 * d01
            v = (d11 * d20 - d01 * d21) / den if den > 1e-18 else 0; w = (d00 * d21 - d01 * d20) / den if den > 1e-18 else 0
            bc = np.clip([1 - v - w, v, w], 0, 1); bc /= bc.sum()
            out[i] = bc @ self.W[self.T[f]]
        return out

    # ------------------------------------------------ posing
    def pose_mats(self, clip, frame):
        act = bpy.data.actions[clip]; rig = self.rig
        rig.data.pose_position = "POSE"
        if rig.animation_data is None:
            rig.animation_data_create()
        if rig.animation_data.action != act:
            rig.animation_data.action = act
            if act.slots:
                rig.animation_data.action_slot = act.slots[0]
        f = int(np.floor(frame)); bpy.context.scene.frame_set(f, subframe=float(frame - f))
        mw = np.array(rig.matrix_world); mi = np.linalg.inv(mw)
        return np.array([mw @ np.array(rig.pose.bones[b].matrix) @ np.linalg.inv(np.array(rig.data.bones[b].matrix_local)) @ mi @ BACK for b in self.bones])

    def frames(self, clips):
        """{clip: step} -> list of (clip, frame, bone matrices)"""
        out = []
        for c, step in clips.items():
            a, b = bpy.data.actions[c].frame_range
            for f in np.arange(a, b + 1e-6, step):
                out.append((c, float(f), self.pose_mats(c, f)))
        return out


def lbs(P, W, M):
    A = np.tensordot(W, M, axes=(1, 0))                      # n x 4 x 4
    return np.einsum("nij,nj->ni", A[:, :3, :3], P) + A[:, :3, 3], A


def signed(bvh, P, far=0.12):
    """signed distance to the body (negative inside) and outward normal, nearest point"""
    d = np.full(len(P), far); N = np.zeros((len(P), 3)); Q = np.array(P, float)
    for i, p in enumerate(P):
        q, n, f, dist = bvh.find_nearest(Vector(p), far)
        if q is None:
            continue
        q = np.array(q); n = np.array(n); e = p - q
        s = 1.0 if e @ n >= 0 else -1.0
        d[i] = s * dist; Q[i] = q
        N[i] = e / dist * s if dist > 2e-4 else n
    return d, N, Q


def smooth_grid(X, it=1, wrap=False, k=0.5):
    """laplacian smoothing on a (nv, nu, c) grid, borders slide along themselves"""
    X = X.copy()
    for _ in range(it):
        Y = X.copy();
        if wrap:
            hu = 0.5 * (np.roll(X, 1, 1) + np.roll(X, -1, 1))
        else:
            hu = X.copy(); hu[:, 1:-1] = 0.5 * (X[:, 2:] + X[:, :-2]); hu[:, 0] = 0.7 * X[:, 0] + 0.3 * X[:, 1]; hu[:, -1] = 0.7 * X[:, -1] + 0.3 * X[:, -2]
        hv = X.copy(); hv[1:-1] = 0.5 * (X[2:] + X[:-2]); hv[0] = 0.7 * X[0] + 0.3 * X[1]; hv[-1] = 0.7 * X[-1] + 0.3 * X[-2]
        X = X * (1 - k) + 0.5 * k * (hu + hv)
    return X


def solve_clip(body, cloths, frames, bvhs, margin=0.006, rounds=5, log=print):
    """Make every cloth grid clear the moving body.
    1. where a vertex enters the body, blend its weights toward the skin right under it (it then rides with that skin);
    2. what is left is pushed outward in the rest pose. Both corrections are smoothed over the cloth."""
    for c in cloths:
        shp = c.P.shape
        P = c.P.reshape(-1, 3); W = c.W.reshape(len(P), -1)
        WB = body.weights(P); al = np.zeros(shp[:2]); off = np.zeros(shp); mg = c.margin or margin
        for r in range(rounds):
            Wc = W * (1 - al.reshape(-1, 1)) + WB * al.reshape(-1, 1)
            Pc = (c.P + off).reshape(-1, 3)
            deep = np.zeros(len(P)); push = np.zeros((len(P), 3)); pw = np.zeros(len(P))
            for (clip, f, M), bvh in zip(frames, bvhs):
                X, A = lbs(Pc, Wc, M)
                d, N, _ = signed(bvh, X, 0.05)
                miss = np.clip(mg - d, 0, None)
                deep = np.maximum(deep, miss)
                bad = (miss > 0) & (miss < 0.026 + mg)              # deeper = swallowed by a body fold: not pushed
                if bad.any():
                    inv = np.linalg.pinv(A[bad][:, :3, :3])
                    v = np.einsum("nij,nj->ni", inv, N[bad] * miss[bad][:, None])
                    ln = np.linalg.norm(v, axis=1, keepdims=True); v *= np.minimum(1, 0.03 / np.maximum(ln, 1e-9))
                    push[bad] += v * miss[bad][:, None]; pw[bad] += miss[bad]
            n_bad = int((deep > mg + 0.001).sum())
            log(f"   {c.name:14s} round {r}: inside body {n_bad:5d}/{len(P)}  deepest {max(0, deep.max() - mg) * 100:.2f} cm")
            if deep.max() < 0.0015 or r == rounds - 1:
                break
            need = np.clip(deep / 0.02, 0, 1).reshape(shp[:2])
            if c.weight_fix > 0:
                g = np.clip(al + c.weight_fix * need, 0, 1)
                g = np.maximum(gaussian_filter1d(gaussian_filter1d(g, 2.0, axis=0, mode="nearest"), 2.0, axis=1, mode="wrap" if c.wrap else "nearest"), al)
                al = np.clip(g * 1.15, 0, 1)
            if r >= 1 or c.weight_fix == 0:
                v = np.where(pw[:, None] > 0, push / np.maximum(pw[:, None], 1e-12), 0).reshape(shp)
                s = v.copy()
                sg = getattr(c, "sigma", 3.0)                      # broad, soft corrections: no dents in the rest shape
                m0 = np.linalg.norm(v, axis=2).max()
                for ax, md in ((0, "nearest"), (1, "wrap" if c.wrap else "nearest")):
                    s = gaussian_filter1d(s, sg, axis=ax, mode=md)
                m = np.linalg.norm(v, axis=2, keepdims=True); m1 = np.linalg.norm(s, axis=2).max()
                s *= min(2.2, m0 / max(m1, 1e-9))
                off = off + np.where(m > 1e-6, 0.15 * v + 0.85 * s, s) * 0.7
                ln = np.linalg.norm(off, axis=2, keepdims=True); off = off * np.minimum(1, getattr(c, "max_off", 0.020) / np.maximum(ln, 1e-9))
                if c.pin_top:
                    off *= c.pin_curve[:, None, None]
        c.P = c.P + off
        Wc = W * (1 - al.reshape(-1, 1)) + WB * al.reshape(-1, 1)
        c.W = Wc.reshape(shp[0], shp[1], -1)
        c.left = max(0.0, float(deep.max() - mg))
