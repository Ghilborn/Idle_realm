"""Kinematic skirt cloth (cloth_bake.py's "kin" solver) for the sprite voxel pass (sprite_vox.py --cloth=...).

The kin solver is frame-local (each clip frame is solved from that frame's pose alone, no history), so the sprite pass
can solve the EXACT pose it voxelises: the grip-posed actions (`Run_03__1h`, `Stand_and_Drink__1h`), the clips that were
never baked (Dead, Sit_and_Drink, ...) and fractional sprite frames. The result equals a cloth_bake.py npz of the same
action at the same frame (the same code: setup copied from cloth_bake.main_kin, the maths imported from it).

    import cloth_vox as CV
    kc = CV.make("kin", outfit, rig, body)       # None when the outfit has no kin entry (farmer: solver none)
    kc.prepare(clip_names)                       # once, AT REST (C.rest(rig)): driver cone, binding, weights
    ...
    scene.frame_set(f)
    kc.apply(clip)                               # solves this frame, writes the piece's mesh, its Armature off
    dg = bpy.context.evaluated_depsgraph_get()   # then sample as usual

Baked mode (`make(<dir>, ...)`): the piece follows `<dir>/<outfit>_<clip>_cloth.npz` (cloth_bake.apply_frame); a clip
without an npz keeps the armature skin.
Per-clip overrides come from cloth_rules.json `kin.clips.<name>`; `like` maps a sprite clip to another clip's override
(e.g. {"Dead": "Roll_Dodge"}); the rules file itself is not changed.
"""
import os
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
import cloth_bake as CB
import cpkit as C


def rules_for(outfit):
    R = CB.RULES.get(outfit)
    if not R or R.get("solver") == "none" or "kin" not in R or R["kin"].get("mode") == "plates":
        return None
    return R


class _Piece:
    """Switches the piece between its armature skin (rest mesh, Armature on) and given world positions (Armature off)."""

    def __init__(self, o):
        self.o = o
        if o.data.shape_keys:
            print("CLOTH WARNING: piece has shape keys; vertex positions may be ignored", o.name, flush=True)
        n = len(o.data.vertices)
        self.rest = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", self.rest)
        self.arm = [m for m in o.modifiers if m.type == "ARMATURE"]

    def skinned(self):
        self.o.data.vertices.foreach_set("co", self.rest); self.o.data.update()
        for m in self.arm: m.show_viewport = m.show_render = True

    def set_world(self, W):
        Mi = np.array(self.o.matrix_world.inverted())
        loc = W @ Mi[:3, :3].T + Mi[:3, 3]
        self.o.data.vertices.foreach_set("co", loc.astype(np.float32).reshape(-1)); self.o.data.update()
        for m in self.arm: m.show_viewport = m.show_render = False


class _Variant:
    """cloth_bake.main_kin's rest-pose setup for one set of per-clip overrides."""

    def __init__(self, R0, key, rig, body, o):
        K = {k: v for k, v in R0["kin"].items() if k != "clips"}
        if key: K.update(R0["kin"].get("clips", {}).get(key, {}))
        R = dict(R0); R.update({k: K[k] for k in ("top_z", "blend_z", "rows", "shell", "clear_cone") if k in K})
        self.K = K
        V, Fq, nseg, nz, zt = CB.build_driver(o, body, rig, R)
        self.V, self.nseg, self.nz = V, nseg, nz
        self.tris = np.array([(f[0], f[1], f[2]) for f in Fq] + [(f[0], f[2], f[3]) for f in Fq], np.int32)
        CB.GRID = (nz + 1, nseg)
        Wd, a_w, side_w = CB.kin_weights(V, rig, K)
        bnames = ["Hips", "LeftUpLeg", "RightUpLeg"]
        if K.get("weights") == "body":
            bnames, Wd = CB.body_weights(V, body, rig, K, nz + 1, nseg)
        elif K.get("top_body"):
            bnames, Wb = CB.body_weights(V, body, rig, K, nz + 1, nseg)
            Ws = np.zeros_like(Wb); Ws[:, :3] = Wd
            r0, r1 = K["top_body"]
            rr = np.repeat(np.arange(nz + 1), nseg)
            tb = CB._sm((rr - r0) / max(r1 - r0, 1e-6))[:, None]
            Wd = (1 - tb) * Wb + tb * Ws
            a_w = None
        self.Wd, self.a_w, self.side_w, self.bnames = Wd, a_w, side_w, bnames
        rows = np.repeat(np.arange(nz + 1), nseg)
        pr = K.get("pin_rows", 1)
        self.roww = np.clip((rows - pr + 1) / max(K.get("pin_ramp", 2), 1), 0, 1)
        bco = CB.world_co(body)
        zl = K.get("legs_top", zt + 0.04)
        zf = K.get("legs_bottom", 0.12)
        self.polys = [tuple(p.vertices) for p in body.data.polygons
                      if max(bco[v, 2] for v in p.vertices) < zl and min(bco[v, 2] for v in p.vertices) > zf]
        P0 = CB.world_co(o)
        self.tri, self.bc, self.off = CB.bind(P0, V, self.tris)
        depth = CB.kin_depth(self.tris, self.tri, self.off, len(V), nz + 1, nseg, K)
        if K.get("rest_relative"):
            hips_rest0 = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + "Hips"].head_local)
            legs0 = BVHTree.FromPolygons([tuple(v) for v in bco], self.polys)
            K0 = dict(K); K0["iters"] = 1; K0["skin_iters"] = 0; K0["hang"] = 0.0; K0["spread"] = 0; K0["relax"] = 0
            _, a0, _ = CB.kin_solve(V.copy(), hips_rest0, np.array([0, 0, 1.0]), legs0, K0, nz + 1, nseg, np.ones(len(V)), depth)
            depth = depth - CB.grid_smooth_up(a0, nz + 1, nseg, 6)
        self.depth = depth
        zsim = R.get("blend_z") or [zt + 0.02, zt - 0.06]
        self.wsim = CB._sm((zsim[0] - P0[:, 2]) / max(zsim[0] - zsim[1], 1e-6))[:, None]
        self.hips_rest = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + "Hips"].head_local)

    def solve(self, rig, body, o):
        """World positions of the piece at the CURRENT frame (main_kin's per-frame step); the piece must be skinned."""
        K = self.K; nz, nseg = self.nz, self.nseg
        CB.GRID = (nz + 1, nseg)
        Ms = [CB.bone_deform(rig, n) for n in self.bnames]
        Vh = np.c_[self.V, np.ones(len(self.V))]
        tL, tR, angL, angR = CB.flex_scale(rig, Ms, K)
        W = self.Wd
        if K.get("flex"):
            hi = K["flex"][2]; lm = max(K.get("leg_max", 0.5), 1e-6)
            aL = self.a_w * (1 + tL * (hi / lm - 1)); aR = self.a_w * (1 + tR * (hi / lm - 1))
            W = np.stack([1 - aL * self.side_w - aR * (1 - self.side_w), aL * self.side_w, aR * (1 - self.side_w)], 1)
        D = sum(W[:, j:j + 1] * (Vh @ Ms[j].T)[:, :3] for j in range(len(self.bnames)))
        Mh = Ms[0]; o_ax = (Mh @ np.r_[self.hips_rest, 1.0])[:3]
        u_ax = Mh[:3, :3] @ np.array([0, 0, 1.0]); u_ax /= np.linalg.norm(u_ax)
        dg = bpy.context.evaluated_depsgraph_get(); be = body.evaluated_get(dg); bm_ = be.to_mesh()
        BV = CB.world_co(be, bm_); be.to_mesh_clear()
        legs = BVHTree.FromPolygons([tuple(v) for v in BV], self.polys)
        X, a, res = CB.kin_solve(D, o_ax, u_ax, legs, K, nz + 1, nseg, self.roww, self.depth)
        bound = CB.deform(X, self.tris, self.tri, self.bc, self.off)
        oe = o.evaluated_get(dg); me = oe.to_mesh(); Pa = CB.world_co(oe, me); oe.to_mesh_clear()
        return self.wsim * bound + (1 - self.wsim) * Pa, float(a.max())


class KinCloth:
    def __init__(self, outfit, rig, body, R, like=None):
        self.R, self.rig, self.body = R, rig, body
        self.o = bpy.data.objects[R["piece"]]
        self.piece = _Piece(self.o)
        self.like = like or {}
        self.variants = {}
        self.name = R["piece"]

    def _key(self, clip):
        base = clip.split("__")[0]                    # Run_03__1h -> Run_03 (the grip action of that clip)
        key = self.like.get(base, base)
        return key if key in self.R["kin"].get("clips", {}) else ""

    def prepare(self, clips):
        """Rest-pose setup of every override set these clips need (call with the rig at rest, piece skinned)."""
        for c in clips:
            k = self._key(c)
            if k not in self.variants:
                self.variants[k] = _Variant(self.R, k, self.rig, self.body, self.o)
                print("CLOTH kin setup", self.name, "override", k or "-", flush=True)

    def apply(self, clip):
        self.piece.skinned()
        bpy.context.view_layer.update()
        P, push = self.variants[self._key(clip)].solve(self.rig, self.body, self.o)
        self.piece.set_world(P)
        return push


class Baked:
    def __init__(self, outfit, R, folder):
        self.outfit, self.folder = outfit, folder
        self.o = bpy.data.objects[R["piece"]]; self.piece = _Piece(self.o); self.name = R["piece"]
        self.cache = {}

    def prepare(self, clips):
        pass

    def apply(self, clip):
        base = clip.split("__")[0]
        if base not in self.cache:
            p = os.path.join(self.folder, f"{self.outfit}_{base}_cloth.npz")
            self.cache[base] = CB.load_baked(p) if os.path.exists(p) else None
            if self.cache[base] is None: print("CLOTH no bake for", base, "- armature skin", flush=True)
        bk = self.cache[base]
        self.piece.skinned()
        if bk is None: return 0.0
        sc = bpy.context.scene
        CB.apply_frame(self.o, bk, sc.frame_current + sc.frame_subframe)
        for m in self.piece.arm: m.show_viewport = m.show_render = False
        return 0.0


def make(mode, outfit, rig, body, like=None):
    """mode 'kin' = solve every frame here; any other value = a folder of cloth_bake npz files. None: no cloth piece."""
    R = rules_for(outfit)
    if R is None or R["piece"] not in bpy.data.objects:
        return None
    return KinCloth(outfit, rig, body, R, like) if mode == "kin" else Baked(outfit, R, mode)
