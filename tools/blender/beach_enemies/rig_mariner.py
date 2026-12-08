"""Armature, weights and poses for the Drowned Mariner voxel model (build_mariner_glb.py, from the TRELLIS GLB).

Same scheme as swamp_enemies/build_cannibal.py: voxel-face mesh from hero_v6.render_engine.build_blender_mesh, one
armature, per-face weights computed in numpy, poses as per-bone Euler degrees in world axes about each bone head.
Axes: -y front, +x anatomical left, z up. +rx swings a hanging limb BACK, -rx forward; +rx pitches the torso forward.

Joints are in model units (the GLB, 1.0 tall, feet at z = -0.5); voxel units = model * HV (302), z from the feet.
Props: the anchor rides r_hand rigidly; the lantern has its own bone under l_hand that stays upright (pendulum).
"""
from __future__ import annotations
import math
import numpy as np

MARINER_ANIMS = [("stance", 4), ("run", 6), ("swing", 6), ("die", 6)]

# bone: (parent, head (model x, y, z), tail (model))
BONES = {
    "pelvis":  (None,      (0.0, 0.0, -0.05),    (0.0, 0.0, 0.12)),
    "chest":   ("pelvis",  (0.0, 0.0, 0.12),     (0.0, 0.0, 0.30)),
    "neck":    ("chest",   (0.0, 0.0, 0.30),     (0.0, -0.01, 0.36)),
    "head":    ("neck",    (0.0, -0.01, 0.36),   (0.0, -0.01, 0.50)),
    "r_upper": ("chest",   (-0.17, 0.0, 0.30),   (-0.23, 0.0, 0.145)),
    "r_lower": ("r_upper", (-0.23, 0.0, 0.145),  (-0.25, 0.0, 0.07)),
    "r_hand":  ("r_lower", (-0.25, 0.0, 0.07),   (-0.255, 0.0, -0.06)),
    "l_upper": ("chest",   (0.18, 0.0, 0.31),    (0.255, 0.0, 0.16)),
    "l_lower": ("l_upper", (0.255, 0.0, 0.16),   (0.28, 0.0, 0.085)),
    "l_hand":  ("l_lower", (0.28, 0.0, 0.085),   (0.29, 0.0, -0.06)),
    "lantern": ("l_hand",  (0.29, -0.06, -0.045), (0.29, -0.06, -0.30)),
    # the held weapon (anchor / harpoon), pivoting at the grip; "aim" turns only this bone, never the fist, so the
    # body layer stays the same whatever weapon is held (mariner_layers.py)
    "weapon":  ("r_hand",  (-0.244, -0.049, 0.002), (-0.244, -0.049, -0.10)),
    "r_thigh": ("pelvis",  (-0.075, 0.0, -0.06), (-0.08, 0.0, -0.30)),
    "r_shin":  ("r_thigh", (-0.08, 0.0, -0.30),  (-0.08, 0.0, -0.45)),
    "r_foot":  ("r_shin",  (-0.08, 0.0, -0.45),  (-0.08, -0.07, -0.50)),
    "l_thigh": ("pelvis",  (0.09, 0.0, -0.06),   (0.105, 0.0, -0.30)),
    "l_shin":  ("l_thigh", (0.105, 0.0, -0.30),  (0.11, 0.0, -0.45)),
    "l_foot":  ("l_shin",  (0.11, 0.0, -0.45),   (0.11, -0.07, -0.50)),
}
ORDER = list(BONES)
DEFORM = [b for b in ORDER if b not in ("lantern", "weapon")]


def _seg_dist(p, a, b):
    a = np.asarray(a, np.float32); b = np.asarray(b, np.float32); ab = b - a
    t = np.clip(((p - a) @ ab) / max(float(ab @ ab), 1e-9), 0.0, 1.0)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)


def _ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0); return t * t * (3 - 2 * t)


def compute_weights(pm: np.ndarray, part: np.ndarray) -> dict[str, np.ndarray]:
    """pm: (n, 3) voxel centres in model units; part: 1 body, 2 anchor, 3 lantern."""
    n = len(pm); x, y, z = pm.T
    SIG = 0.035
    d = {b: _seg_dist(pm, BONES[b][1], BONES[b][2]) for b in DEFORM}
    allow = {b: np.ones(n, bool) for b in DEFORM}
    for b in ("r_upper", "r_lower", "r_hand"): allow[b] = (x < -0.13) & (z > -0.10)
    for b in ("l_upper", "l_lower", "l_hand"): allow[b] = (x > 0.14) & (z > -0.10)
    for b in ("r_thigh", "r_shin", "r_foot", "l_thigh", "l_shin", "l_foot"): allow[b] = z < -0.03
    for b in ("r_thigh", "r_shin", "r_foot"): allow[b] &= x < 0.03
    for b in ("l_thigh", "l_shin", "l_foot"): allow[b] &= x > -0.02
    for b in ("neck", "head"): allow[b] = (z > 0.25) & (np.abs(x) < 0.15)
    logit = np.stack([np.where(allow[b], -(d[b] / SIG) ** 2, -1e9) for b in DEFORM], 1)
    logit -= logit.max(1, keepdims=True)
    w = np.exp(logit); w /= w.sum(1, keepdims=True)
    W = {b: w[:, i].astype(np.float32) for i, b in enumerate(DEFORM)}
    # the coat skirt: away from the leg axes it follows the pelvis more than the legs (no tearing between the legs)
    legs = ("r_thigh", "r_shin", "l_thigh", "l_shin")
    dleg = np.min(np.stack([d[b] for b in legs], 1), 1)
    coat = _ss(0.035, 0.08, dleg) * (z < -0.03) * (z > -0.40)
    moved = np.zeros(n, np.float32)
    for b in legs + ("r_foot", "l_foot"):
        take = W[b] * 0.65 * coat; W[b] -= take; moved += take
    W["pelvis"] += moved
    W["lantern"] = np.zeros(n, np.float32); W["weapon"] = np.zeros(n, np.float32)
    for b in W: W[b][part != 1] = 0.0
    W["weapon"][part == 2] = 1.0
    W["lantern"][part == 3] = 1.0
    return W


def rig(mesh_objs, canvas, vox: float, zmin: float, hv: float):
    """Build the armature at voxel scale `vox` (world units per voxel) and skin `mesh_objs` (build_blender_mesh output)."""
    import bpy, mathutils
    _h, k_min, _ = canvas.height_voxels()
    z_shift = float(k_min) + float(canvas.z0)          # voxel z that build_blender_mesh puts at world z = 0 (bottom face)

    def to_world(p):
        return mathutils.Vector((p[0] * hv * vox, p[1] * hv * vox, ((p[2] - zmin) * hv - z_shift + 0.5) * vox))

    ad = bpy.data.armatures.new("Mariner_Armature"); arm = bpy.data.objects.new("Mariner_Armature", ad)
    bpy.context.scene.collection.objects.link(arm)
    bpy.ops.object.select_all(action="DESELECT"); arm.select_set(True); bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = {}
    for b in ORDER:
        par, h, t = BONES[b]
        e = ad.edit_bones.new(b); e.head = to_world(h); e.tail = to_world(t); e.roll = 0.0; e.use_connect = False
        if par: e.parent = eb[par]
        eb[b] = e
    bpy.ops.object.mode_set(mode="OBJECT")
    gx0, gy0, gz0 = canvas.origin; nx, ny, nz = canvas.occ.shape
    for obj in mesh_objs:
        me = obj.data; nv = len(me.vertices)
        if nv == 0 or nv % 4: continue
        wm = obj.matrix_world.copy()
        obj.parent = arm; obj.matrix_world = wm
        mod = obj.modifiers.new("Armature", "ARMATURE"); mod.object = arm
        co = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", co); q = co.reshape(-1, 4, 3)
        fc = q.mean(1); nrm = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-8)
        vc = (fc - 0.5 * vox * nrm) / vox
        ii = np.clip(np.rint(vc[:, 0] - gx0).astype(int), 0, nx - 1)
        jj = np.clip(np.rint(vc[:, 1] - gy0).astype(int), 0, ny - 1)
        kk = np.clip(np.rint(vc[:, 2] - 0.5 + k_min).astype(int), 0, nz - 1)
        pm = np.stack([(ii + gx0) / hv, (jj + gy0) / hv, (kk + gz0) / hv + zmin], 1).astype(np.float32)
        W = compute_weights(pm, canvas.part[ii, jj, kk])
        for b, w in W.items():
            nzq = np.nonzero(w > 1e-3)[0]
            if len(nzq) == 0: continue
            vg = obj.vertex_groups.get(b) or obj.vertex_groups.new(name=b)
            qv = np.clip(np.rint(w[nzq] * 40).astype(int), 1, 40)
            for v in np.unique(qv):
                sel = nzq[qv == v]; idx = (sel[:, None] * 4 + np.arange(4)[None, :]).ravel().tolist()
                vg.add(idx, float(v) / 40.0, "REPLACE")
    for b in ORDER: arm.pose.bones[b].rotation_mode = "QUATERNION"
    return arm


# ----------------------------------------------------------------------------------------------- poses
def _lerp(p0, p1, a):
    out = {}
    for k in set(p0) | set(p1):
        v0 = p0.get(k); v1 = p1.get(k)
        if isinstance(v0 if v0 is not None else v1, (int, float)):       # fwd, bob, lantern_sway
            out[k] = float(v0 or 0.0) * (1 - a) + float(v1 or 0.0) * a
        else:
            v0 = v0 or (0.0, 0.0, 0.0); v1 = v1 or (0.0, 0.0, 0.0)
            out[k] = tuple(v0[i] * (1 - a) + v1[i] * a for i in range(3))
    return out


def get_pose(anim: str, fi: int, nf: int) -> dict:
    ph = (fi / float(nf)) * math.tau
    s, c = math.sin(ph), math.cos(ph)
    if anim == "stance":       # slow undead sway, lantern swinging a little
        # big enough to read at phone size: hunched breath, head lolling side to side, anchor tilting, lantern swinging
        return {"pelvis": (0, 3 * c, 5 * c), "chest": (6 + 6 * s, 4 * c, -6 * c), "head": (6 + 8 * s, 10 * c, 10 * c),
                "r_upper": (8 * s, 6 * c, 0), "r_hand": (-10 * s, 0, 0), "l_upper": (-8 * s, 0, 0), "l_lower": (-8, 0, 0),
                "lantern_sway": 16 * c, "bob": 0.012 * (1 + s)}
    if anim == "run":          # heavy shambling run, anchor dragged in the right hand, lantern swinging
        s2 = math.sin(ph + 0.6)
        return {
            "pelvis": (10, 4 * s, 14 * s), "chest": (12 + 5 * abs(s), -6 * s, -18 * s), "head": (-10, 0, 8 * s),
            "r_thigh": (-42 * s, 0, 0), "l_thigh": (42 * s, 0, 0),
            "r_shin": (14 + 50 * max(0.0, -math.cos(ph - 0.9)), 0, 0), "l_shin": (14 + 50 * max(0.0, math.cos(ph - 0.9)), 0, 0),
            "r_foot": (-14 * s, 0, 0), "l_foot": (14 * s, 0, 0),
            "r_upper": (30 * s, 8, 0), "r_lower": (-16, 0, 0), "r_hand": (-18 * s2, 0, 0),
            "l_upper": (-38 * s, -6, 0), "l_lower": (-32, 0, 0),
            "lantern_sway": -26 * s2, "bob": 0.03 * abs(c), "fwd": 0.0}
    if anim == "swing":        # overhead anchor slam; first frame == last frame == stance frame 0
        rest = get_pose("stance", 0, 4)
        keys = [
            rest,
            {"pelvis": (0, 0, -6), "chest": (-6, 2, -10), "head": (-4, 0, 4),
             "r_upper": (-95, -12, 0), "r_lower": (-30, 0, 0), "l_upper": (-6, -8, 0), "l_lower": (-16, 0, 0),
             "l_thigh": (-6, 0, 0), "l_shin": (6, 0, 0), "lantern_sway": 8},
            {"pelvis": (-2, 0, -6), "chest": (-10, 2, -8), "head": (-6, 0, 4),
             "r_upper": (-160, -8, 0), "r_lower": (-30, 0, 0), "l_upper": (-10, -10, 0), "l_lower": (-20, 0, 0),
             "r_thigh": (6, 0, 0), "l_thigh": (-10, 0, 0), "l_shin": (8, 0, 0), "lantern_sway": 12},
            {"pelvis": (2, 0, -2), "chest": (2, -2, 0), "head": (-4, 0, 2),   # mid-arc: anchor out in front, head high
             "r_upper": (-108, 2, 0), "r_lower": (-10, 0, 0), "r_hand": (8, 0, 0), "l_upper": (6, -10, 0), "l_lower": (-14, 0, 0),
             "r_thigh": (-18, 0, 0), "r_shin": (18, 0, 0), "l_thigh": (2, 0, 0), "l_shin": (16, 0, 0), "lantern_sway": -4, "fwd": -0.02},
            {"pelvis": (6, 0, 2), "chest": (12, 0, 4), "head": (-8, 0, 0),
             "r_upper": (-54, 4, 0), "r_lower": (-6, 0, 0), "r_hand": (52, 0, 0), "l_upper": (16, -12, 0), "l_lower": (-12, 0, 0),
             "r_thigh": (-42, 0, 0), "r_shin": (48, 0, 0), "l_thigh": (8, 0, 0), "l_shin": (38, 0, 0), "lantern_sway": -16, "fwd": -0.04},
            rest,
        ]
        return keys[max(0, min(fi, len(keys) - 1))] if nf == len(keys) else _lerp(keys[0], keys[-1], fi / max(1, nf - 1))
    if anim == "swing_v1":     # first 4-frame version (kept for comparison)
        keys = [
            {"pelvis": (-4, 0, -10), "chest": (-12, 4, -18), "head": (-6, 0, 10),
             "r_upper": (-165, -12, 0), "r_lower": (-35, 0, 0), "l_upper": (-12, -10, 0), "l_lower": (-20, 0, 0),
             "r_thigh": (8, 0, 0), "l_thigh": (-12, 0, 0), "l_shin": (10, 0, 0), "lantern_sway": 10},
            {"pelvis": (4, 0, -4), "chest": (6, 0, -6), "head": (0, 0, 0),
             "r_upper": (-120, -6, 0), "r_lower": (-15, 0, 0), "l_upper": (6, -10, 0), "l_lower": (-14, 0, 0),
             "r_thigh": (-6, 0, 0), "l_thigh": (-8, 0, 0), "lantern_sway": 0},
            {"pelvis": (6, 0, 10), "chest": (14, -4, 14), "head": (-2, 0, 4),
             "r_upper": (-40, 6, 0), "r_lower": (-4, 0, 0), "l_upper": (24, -14, 0), "l_lower": (-10, 0, 0),
             "r_thigh": (-24, 0, 0), "r_shin": (20, 0, 0), "l_thigh": (14, 0, 0), "l_shin": (14, 0, 0), "lantern_sway": -16, "fwd": -0.035},
            {"pelvis": (4, 0, 5), "chest": (8, -2, 6), "head": (0, 0, 2),
             "r_upper": (-28, 4, 0), "r_lower": (-8, 0, 0), "l_upper": (10, -8, 0), "l_lower": (-14, 0, 0),
             "r_thigh": (-14, 0, 0), "r_shin": (12, 0, 0), "l_thigh": (8, 0, 0), "l_shin": (8, 0, 0), "lantern_sway": 6, "fwd": -0.02},
        ]
        return keys[max(0, min(fi, len(keys) - 1))] if nf == len(keys) else _lerp(keys[0], keys[-1], fi / max(1, nf - 1))
    if anim == "die":          # recoil, knees buckle, kneel, topple face down
        keys = [
            {"chest": (-16, 6, 10), "head": (-22, 0, 8), "r_upper": (14, 18, 0), "l_upper": (12, -20, 0), "l_lower": (-20, 0, 0),
             "r_thigh": (-6, 0, 0), "r_shin": (10, 0, 0), "l_thigh": (4, 0, 0), "lantern_sway": 20, "fwd": 0.02},
            {"pelvis": (6, 0, 4), "chest": (6, 4, 6), "head": (10, 0, 4), "r_upper": (22, 26, 0), "l_upper": (-10, -26, 0),
             "r_thigh": (-38, 0, 0), "r_shin": (72, 0, 0), "l_thigh": (-32, 0, 0), "l_shin": (66, 0, 0), "lantern_sway": -10, "fwd": 0.02},
            {"pelvis": (16, 0, 2), "chest": (18, 0, 4), "head": (16, 0, 0), "r_upper": (-10, 30, 0), "l_upper": (-14, -30, 0),
             "r_thigh": (-82, 0, 0), "r_shin": (96, 0, 0), "l_thigh": (-78, 0, 0), "l_shin": (92, 0, 0), "lantern_sway": 8},
            {"pelvis": (44, 0, 0), "chest": (20, 0, 0), "head": (12, 0, 0), "r_upper": (-40, 30, 0), "l_upper": (-44, -30, 0),
             "r_thigh": (-70, 0, 0), "r_shin": (70, 0, 0), "l_thigh": (-68, 0, 0), "l_shin": (68, 0, 0), "lantern_sway": -12},
            {"pelvis": (70, 0, 0), "chest": (14, 0, 0), "head": (8, 0, 0), "r_upper": (-70, 34, 0), "l_upper": (-72, -34, 0),
             "r_thigh": (-40, 0, 0), "r_shin": (30, 0, 0), "l_thigh": (-38, 0, 0), "l_shin": (30, 0, 0), "lantern_sway": 0,
             "aim_anchor": (-55, 0, 0)},
            {"pelvis": (86, 0, 0), "chest": (6, 0, 0), "head": (-10, 0, 0), "r_upper": (-90, 40, 0), "l_upper": (-92, -40, 0),
             "r_thigh": (-6, 0, 0), "r_shin": (4, 0, 0), "l_thigh": (-6, 0, 0), "l_shin": (4, 0, 0), "lantern_sway": 0,
             "aim_anchor": (-88, 0, 0)},   # the anchor lies flat ahead of the hand instead of poking through the ground
        ]
        return keys[max(0, min(fi, len(keys) - 1))] if nf == len(keys) else _lerp(keys[0], keys[-1], fi / max(1, nf - 1))
    return {}


def get_pose_harpoon(anim: str, fi: int, nf: int) -> dict:
    """Harpoon variant (build_mariner_harpoon.py): held overhand beside the head, tip forward. "aim" = the harpoon's
    world direction (Euler deg from its rest direction, forward along -y): +x pitches the tip down, +z turns it inward."""
    ph = (fi / float(nf)) * math.tau
    s, c = math.sin(ph), math.cos(ph)
    if anim == "stance":
        return {"pelvis": (0, 2 * c, 4 * c), "chest": (4 + 4 * s, 3 * c, -4 * c), "head": (4 + 6 * s, 6 * c, 8 * c),
                "r_upper": (6 + 4 * s, 80, 0), "r_lower": (0, 100, 0), "aim": (12 + 4 * s, 0, -2 - 4 * c),
                "l_upper": (-8 * s, 0, 0), "l_lower": (-8, 0, 0), "lantern_sway": 14 * c, "bob": 0.010 * (1 + s)}
    if anim == "run":
        p = get_pose("run", fi, nf)
        p.update({"r_upper": (10 + 6 * s, 76, 0), "r_lower": (0, 100, 0), "r_hand": (0, 0, 0), "aim": (14 + 6 * s, 0, -2 - 6 * s)})
        return p
    if anim == "thrust":       # cock back, launch, full lunge, pull back; first frame == last frame == stance frame 0
        rest = get_pose_harpoon("stance", 0, 4)
        lunge = {"pelvis": (6, 0, 10), "chest": (12, 0, 20), "head": (-8, 0, -6),
                 "r_upper": (-80, 20, 0), "r_lower": (0, 10, 0), "aim": (16, 0, 10), "l_upper": (20, -10, 0), "l_lower": (-12, 0, 0),
                 "r_thigh": (14, 0, 0), "r_shin": (22, 0, 0), "l_thigh": (-34, 0, 0), "l_shin": (30, 0, 0), "lantern_sway": -18, "fwd": -0.06}
        keys = [
            rest,
            {"pelvis": (0, 0, -8), "chest": (-6, 0, -18), "head": (-4, 0, 8),
             "r_upper": (34, 80, 0), "r_lower": (0, 100, 0), "aim": (2, 0, 4), "l_upper": (-8, -6, 0), "l_lower": (-14, 0, 0),
             "r_thigh": (8, 0, 0), "l_thigh": (-8, 0, 0), "l_shin": (6, 0, 0), "lantern_sway": 10, "fwd": 0.015},
            {"pelvis": (2, 0, 2), "chest": (4, 0, 4), "head": (-4, 0, 0),
             "r_upper": (-30, 70, 0), "r_lower": (0, 80, 0), "aim": (8, 0, 6), "l_upper": (6, -8, 0), "l_lower": (-12, 0, 0),
             "l_thigh": (-16, 0, 0), "l_shin": (14, 0, 0), "lantern_sway": -6, "fwd": -0.02},
            lunge,
            _lerp(lunge, rest, 0.5),
            rest,
        ]
        return keys[max(0, min(fi, len(keys) - 1))] if nf == len(keys) else _lerp(keys[0], keys[-1], fi / max(1, nf - 1))
    if anim == "die":          # same fall as the anchor variant; first frame recoils with the harpoon still raised
        p = dict(get_pose("die", fi, nf))
        if fi == 0:
            p.update({"r_upper": (6, 70, 0), "r_lower": (0, 70, 0), "aim": (-25, 0, 0)})
        return p
    return {}


LAYER_ANIMS = [("stance", 4), ("run", 6), ("swing", 6), ("throw", 6), ("die", 6)]   # the shared body layer
# ("stab", 6), the melee harpoon thrust, is kept in get_pose_layers but no longer rendered (the harpoon throws instead)
WEAPON_ANIMS = {"anchor": ["stance", "run", "swing", "die"], "harpoon": ["stance", "run", "throw", "die"]}
HARPOON_TILT = 25.0   # mariner_layers.HARPOON_TILT: the harpoon rests tip-up by this much, aims count from there


def get_pose_layers(anim: str, fi: int, nf: int) -> dict:
    """Layered mariner (mariner_layers.py): stance/run/swing/die are the approved anchor poses for every weapon;
    "stab" is the harpoon's own attack: from the shared idle, raise overhand and cock, launch, lunge, pull back, idle.
    "aim" x counts from the harpoon's resting tilt: T + n points the tip n degrees below level."""
    T = HARPOON_TILT
    rest = get_pose("stance", 0, 4)
    if anim == "throw":
        # ranged, OVERHAND: cock high behind the head (elbow up, tip up), arm comes over the top, release in front at head
        # height (harpoon gone from the hand: "weapon_hidden"), follow through down across the body, idle with the
        # harpoon back (it is tethered). The game draws the flying harpoon and its rope.
        keys = [
            rest,
            {"pelvis": (-2, 0, -10), "chest": (-10, 0, -24), "head": (-8, 0, 10),
             "r_upper": (50, 120, 0), "r_lower": (0, 60, 0), "aim": (T - 20, 0, -2), "l_upper": (-14, -10, 0), "l_lower": (-16, 0, 0),
             "r_thigh": (10, 0, 0), "l_thigh": (-12, 0, 0), "l_shin": (8, 0, 0), "lantern_sway": 14, "fwd": 0.025},
            {"pelvis": (3, 0, 2), "chest": (4, 0, 4), "head": (-8, 0, 0),
             "r_upper": (-165, 10, 0), "r_lower": (-25, 0, 0), "aim": (T - 10, 0, 0), "l_upper": (6, -10, 0), "l_lower": (-12, 0, 0),
             "l_thigh": (-22, 0, 0), "l_shin": (18, 0, 0), "lantern_sway": -6, "fwd": -0.02},
            {"pelvis": (8, 0, 12), "chest": (14, 0, 22), "head": (-12, 0, -4),
             "r_upper": (-132, 8, 0), "r_lower": (-8, 0, 0), "l_upper": (24, -10, 0), "l_lower": (-12, 0, 0),
             "r_thigh": (14, 0, 0), "r_shin": (24, 0, 0), "l_thigh": (-34, 0, 0), "l_shin": (30, 0, 0),
             "lantern_sway": -20, "fwd": -0.06, "weapon_hidden": True},
            {"pelvis": (10, 0, 14), "chest": (20, 0, 18), "head": (-10, 0, -2),
             "r_upper": (-36, -12, 0), "r_lower": (-20, 0, 0), "l_upper": (18, -10, 0), "l_lower": (-12, 0, 0),
             "r_thigh": (12, 0, 0), "r_shin": (22, 0, 0), "l_thigh": (-30, 0, 0), "l_shin": (28, 0, 0),
             "lantern_sway": -10, "fwd": -0.05, "weapon_hidden": True},
            rest,
        ]
        return keys[max(0, min(fi, len(keys) - 1))] if nf == len(keys) else _lerp(keys[0], keys[-1], fi / max(1, nf - 1))
    if anim != "stab":
        return get_pose(anim, fi, nf)
    keys = [
        rest,
        {"pelvis": (0, 0, -8), "chest": (-6, 0, -18), "head": (-4, 0, 8),
         "r_upper": (34, 80, 0), "r_lower": (0, 100, 0), "aim": (T + 2, 0, -2), "l_upper": (-8, -6, 0), "l_lower": (-14, 0, 0),
         "r_thigh": (8, 0, 0), "l_thigh": (-8, 0, 0), "l_shin": (6, 0, 0), "lantern_sway": 10, "fwd": 0.015},
        {"pelvis": (2, 0, 2), "chest": (4, 0, 4), "head": (-4, 0, 0),
         "r_upper": (-30, 70, 0), "r_lower": (0, 80, 0), "aim": (T + 8, 0, 0), "l_upper": (6, -8, 0), "l_lower": (-12, 0, 0),
         "l_thigh": (-16, 0, 0), "l_shin": (14, 0, 0), "lantern_sway": -6, "fwd": -0.02},
        {"pelvis": (6, 0, 10), "chest": (12, 0, 20), "head": (-8, 0, -6),
         "r_upper": (-80, 20, 0), "r_lower": (0, 10, 0), "aim": (T + 16, 0, 6), "l_upper": (20, -10, 0), "l_lower": (-12, 0, 0),
         "r_thigh": (14, 0, 0), "r_shin": (22, 0, 0), "l_thigh": (-34, 0, 0), "l_shin": (30, 0, 0), "lantern_sway": -18, "fwd": -0.06},
        {"pelvis": (3, 0, 5), "chest": (6, 0, 8), "head": (-2, 0, -2),
         "r_upper": (-42, 8, 0), "r_lower": (-8, 0, 0), "aim": (T + 26, 0, 2), "l_upper": (8, -8, 0), "l_lower": (-12, 0, 0),
         "r_thigh": (6, 0, 0), "r_shin": (10, 0, 0), "l_thigh": (-14, 0, 0), "l_shin": (14, 0, 0), "lantern_sway": -6, "fwd": -0.03},
        rest,
    ]
    return keys[max(0, min(fi, len(keys) - 1))] if nf == len(keys) else _lerp(keys[0], keys[-1], fi / max(1, nf - 1))


def apply_pose(arm, body_objs, anim: str, fi: int, nf: int, pose_fn=None, yaw: float = 0.0, weapon: str = "") -> None:
    """Pose the armature; feet (body mesh only, not the props) snapped to z = 0, plus the pose's bob/forward step.
    yaw (radians) turns the whole figure for a sheet row; "aim_<weapon>" in a pose overrides "aim" for that weapon."""
    import bpy, mathutils
    pose = (pose_fn or get_pose)(anim, fi, nf)
    arm.location = (0.0, 0.0, 0.0); arm.rotation_euler = (0.0, 0.0, yaw)
    pbs = arm.pose.bones
    for b in ORDER:
        pb = pbs[b]; pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    for b in DEFORM:
        deg = pose.get(b)
        if deg is None: continue
        rest = arm.data.bones[b].matrix_local
        R = mathutils.Euler([math.radians(v) for v in deg], "XYZ").to_matrix().to_4x4()
        hp = rest.translation
        T = mathutils.Matrix.Translation(hp) @ R @ mathutils.Matrix.Translation(-hp)
        mb = rest.inverted() @ T @ rest
        loc, rq, _ = mb.decompose(); pbs[b].location = loc; pbs[b].rotation_quaternion = rq
    bpy.context.view_layer.update()
    # lantern hangs straight down from the hand whatever the arm does, plus a pendulum sway about x
    pl = pbs["lantern"]; rest = arm.data.bones["lantern"].matrix_local
    head_now = pl.matrix.translation.copy()
    sway = mathutils.Euler((math.radians(pose.get("lantern_sway", 0.0)), 0, 0), "XYZ").to_matrix().to_4x4()
    pl.matrix = mathutils.Matrix.Translation(head_now) @ sway @ rest.to_3x3().to_4x4()
    bpy.context.view_layer.update()
    aim_deg = pose.get("aim_" + weapon, pose.get("aim")) if weapon else pose.get("aim")
    if aim_deg is not None:    # the held weapon pointing a set way (figure space), whatever the arm does
        ph_ = pbs["weapon"]; rest = arm.data.bones["weapon"].matrix_local
        head_now = ph_.matrix.translation.copy()
        aim = mathutils.Euler([math.radians(v) for v in aim_deg], "XYZ").to_matrix().to_4x4()
        ph_.matrix = mathutils.Matrix.Translation(head_now) @ aim @ rest.to_3x3().to_4x4()
        bpy.context.view_layer.update()
    # ground the body (props excluded: the anchor may dig in or lift)
    deps = bpy.context.evaluated_depsgraph_get(); mz = 1e9
    for o in body_objs:
        ev = o.evaluated_get(deps); me = ev.to_mesh()
        if len(me.vertices):
            co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
            m = np.array(ev.matrix_world, np.float32); p = co.reshape(-1, 3)
            mz = min(mz, float((p @ m[2, :3] + m[2, 3]).min()))
        ev.to_mesh_clear()
    if mz < 1e8:
        f = pose.get("fwd", 0.0)   # a step along the figure's own forward (-y turned by yaw)
        arm.location = (-f * math.sin(yaw), f * math.cos(yaw), -mz + pose.get("bob", 0.0))
    bpy.context.view_layer.update()
