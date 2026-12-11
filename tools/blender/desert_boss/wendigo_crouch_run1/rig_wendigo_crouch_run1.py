"""Armature, weights, limb separation and run poses for the voxelised crouching wendigo (voxelise_wendigo_crouch.py).

Same scheme as beach_enemies/rig_mariner.py: voxel-face mesh from hero_v6.render_engine.build_blender_mesh, one armature,
per-face weights in numpy, poses as per-bone Euler degrees in world axes about each bone head (+rx swings a limb that
hangs/points down BACK, towards +y; the creature faces -y). Joints are in VOXEL units of the grid (1/168 u each).
Limbs (measured on top-down slices): armB = planted hand (x~215), armR = the raised hand on the right, legA / legC = the
two feet. armR's elbow rests on legC's knee in the model; `separate()` cuts a 1-voxel gap between limbs that touch.

  blender -b --python tools/blender/desert_boss/rig_wendigo_crouch.py -- labels <out.png>     (limb colours + contact report)
  blender -b --python tools/blender/desert_boss/rig_wendigo_crouch.py -- sheet <out dir> [frames=8]   (run frames, contact sheet)"""
from __future__ import annotations
import math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(os.path.dirname(HERE)); REPO = os.path.dirname(os.path.dirname(BL))   # run1 folder is one level deeper
VOX = 1.0 / 168.0
NPZ = os.path.join(REPO, "build", "mockups", "wendigo_crouch_grid", "wendigo_crouch_vox.npz")

# bone: (parent, head (x, y, z voxels), tail, radius)
BONES = {
    "pelvis":  (None,      (170, 175, 150), (185, 150, 175), 60),
    "chest":   ("pelvis",  (185, 150, 175), (210, 128, 220), 62),
    "neck":    ("chest",   (210, 128, 220), (235, 115, 245), 24),
    "head":    ("neck",    (235, 115, 245), (272, 95, 268),  60),
    "tail1":   ("pelvis",  (130, 205, 140), (70, 240, 115),  16),
    "tail2":   ("tail1",   (70, 240, 115),  (10, 235, 100),  14),
    "b_upper": ("chest",   (205, 125, 225), (184, 127, 170), 22),
    "b_lower": ("b_upper", (184, 127, 170), (215, 87, 72),   15),
    "b_hand":  ("b_lower", (215, 87, 72),   (232, 30, 10),   26),
    "r_upper": ("chest",   (232, 135, 222), (272, 175, 155), 22),
    "r_lower": ("r_upper", (272, 175, 155), (305, 155, 155), 14),
    "r_hand":  ("r_lower", (305, 155, 155), (350, 125, 100), 26),
    "a_thigh": ("pelvis",  (125, 200, 195), (92, 135, 150),  30),
    "a_shin":  ("a_thigh", (92, 135, 150),  (80, 92, 75),    16),
    "a_foot":  ("a_shin",  (80, 92, 75),    (78, 40, 10),    26),
    "c_thigh": ("pelvis",  (226, 212, 235), (258, 192, 135), 28),
    "c_shin":  ("c_thigh", (258, 192, 135), (232, 208, 72),  15),
    "c_foot":  ("c_shin",  (232, 208, 72),  (270, 175, 12),  26),
}
ORDER = list(BONES)
GROUPS = {"torso": ("pelvis", "chest"), "head": ("neck", "head"), "tail": ("tail1", "tail2"), "armB": ("b_upper", "b_lower", "b_hand"),
          "armR": ("r_upper", "r_lower", "r_hand"), "legA": ("a_thigh", "a_shin", "a_foot"), "legC": ("c_thigh", "c_shin", "c_foot")}
LIMBS = ("armB", "armR", "legA", "legC")
GCOL = {"torso": (0.5, 0.5, 0.5), "head": (1, 1, 0.2), "tail": (0.6, 0.2, 0.8), "armB": (0.2, 0.5, 1), "armR": (0.2, 1, 0.3), "legA": (1, 0.5, 0.1), "legC": (1, 0.1, 0.2)}
ANIMS = [("run", 8)]


def _seg_dist(p, a, b):
    a = np.asarray(a, np.float32); b = np.asarray(b, np.float32); ab = b - a
    t = np.clip(((p - a) @ ab) / max(float(ab @ ab), 1e-9), 0.0, 1.0)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)


def compute_weights(pm: np.ndarray) -> dict:
    """pm: (n, 3) voxel centres (voxel units). Returns bone -> weight (n,)."""
    n = len(pm); SIG = 7.0
    d = {b: np.maximum(_seg_dist(pm, BONES[b][1], BONES[b][2]) - BONES[b][3], 0.0) for b in ORDER}
    x, y, z = pm.T
    logit = {}
    for b in ORDER:
        ok = np.ones(n, bool)
        if b in ("tail1", "tail2"): ok = (x < 140) & (y > 195)
        if b in ("neck", "head"): ok = z > 215
        if b not in ("tail1", "tail2", "pelvis"): ok = ok & ~((x < 130) & (y > 215))      # the tail ring belongs to the tail
        if b == "a_thigh": ok = ok & (z < 215)
        if b == "c_thigh": ok = ok & (z < 250)
        logit[b] = np.where(ok, -(d[b] / SIG) ** 2, -1e9)
    L = np.stack([logit[b] for b in ORDER], 1); L -= L.max(1, keepdims=True)
    w = np.exp(L); w /= w.sum(1, keepdims=True)
    W = {b: w[:, i].astype(np.float32) for i, b in enumerate(ORDER)}
    top = z >= 292                                      # antlers and everything above the skull ride the head
    for b in ORDER: W[b][top] = 0.0
    W["head"][top] = 1.0
    return W


def group_of(pm):
    W = compute_weights(pm); names = list(GROUPS)
    G = np.stack([sum(W[b] for b in GROUPS[g]) for g in names], 1)
    return np.array(names)[G.argmax(1)], names


def separate(occ, rgb, gap=2):
    """Cut a gap (`gap` voxels wide, 3-4 voxels at the contact) between limbs that touch: the voxels of the later limb in
    LIMBS that lie within `gap` voxels of the earlier limb are removed. Returns (occ, report of touching faces)."""
    ii = np.argwhere(occ); gi, names = group_of(ii.astype(np.float32))
    lab = np.full(occ.shape, -1, np.int8); gid = {g: i for i, g in enumerate(names)}
    lab[tuple(ii.T)] = np.array([gid[g] for g in gi], np.int8)
    out = occ.copy(); report = {}
    for ax in range(3):
        a = [slice(None)] * 3; b = [slice(None)] * 3; a[ax] = slice(0, -1); b[ax] = slice(1, None)
        la, lb = lab[tuple(a)], lab[tuple(b)]
        for g1 in LIMBS:
            for g2 in LIMBS:
                if g1 >= g2: continue
                n = int(((la == gid[g1]) & (lb == gid[g2])).sum() + ((la == gid[g2]) & (lb == gid[g1])).sum())
                if n: report[(g1, g2)] = report.get((g1, g2), 0) + n
    for g1, g2 in report:
        near = lab == gid[g1]
        for _ in range(gap + 1):                         # grow the first limb by gap+1 voxels (6-neighbourhood)
            nxt = near.copy()
            for ax in range(3):
                nxt |= np.roll(near, 1, ax) | np.roll(near, -1, ax)
            near = nxt
        cut = near & (lab == gid[g2]) & out
        print("CUT", g1, g2, int(cut.sum()), "voxels removed")
        out &= ~cut
    return out, report


def rig(mesh_objs, canvas, k_min):
    import bpy, mathutils
    def to_world(p): return mathutils.Vector((p[0] * VOX, p[1] * VOX, (p[2] - k_min + 0.5) * VOX))
    ad = bpy.data.armatures.new("Wendigo_Armature"); arm = bpy.data.objects.new("Wendigo_Armature", ad)
    bpy.context.scene.collection.objects.link(arm)
    bpy.ops.object.select_all(action="DESELECT"); arm.select_set(True); bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT"); eb = {}
    for b in ORDER:
        par, h, t, _r = BONES[b]
        e = ad.edit_bones.new(b); e.head = to_world(h); e.tail = to_world(t); e.roll = 0.0
        if par: e.parent = eb[par]
        eb[b] = e
    bpy.ops.object.mode_set(mode="OBJECT")
    nx, ny, nz = canvas.occ.shape
    for obj in mesh_objs:
        me = obj.data; nv = len(me.vertices)
        if nv == 0 or nv % 4: continue
        wm = obj.matrix_world.copy(); obj.parent = arm; obj.matrix_world = wm
        mod = obj.modifiers.new("Armature", "ARMATURE"); mod.object = arm
        # weights per VERTEX position, not per face: the 4 corners of a voxel face are unwelded, so with one weight per face
        # neighbouring faces that lean on different bones pull apart (cracks, loose specks). Shared corners now match.
        co = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        pm = np.stack([co[:, 0] / VOX, co[:, 1] / VOX, co[:, 2] / VOX + k_min - 0.5], 1).astype(np.float32)
        Wd = {b: np.empty(nv, np.float32) for b in ORDER}
        for s0 in range(0, nv, 250000):
            Wc = compute_weights(pm[s0:s0 + 250000])
            for b in ORDER: Wd[b][s0:s0 + 250000] = Wc[b]
        # a quad whose corners lean on bones that are NOT neighbours in the skeleton (hand against hip, leg against tail)
        # would stretch into a long slab: make just those quads rigid, weighted at the quad centre.
        Wm = np.stack([Wd[b] for b in ORDER], 1); Dm = Wm.argmax(1).reshape(-1, 4)
        idx = {b: i for i, b in enumerate(ORDER)}; ADJ = np.eye(len(ORDER), dtype=bool)
        for b in ORDER:
            if BONES[b][0]: ADJ[idx[b], idx[BONES[b][0]]] = ADJ[idx[BONES[b][0]], idx[b]] = True
        bad = np.zeros(len(Dm), bool)
        for i in range(4):
            for j in range(i + 1, 4): bad |= ~ADJ[Dm[:, i], Dm[:, j]]
        nb = np.nonzero(bad)[0]
        print("rigid quads", len(nb), "of", len(Dm))
        if len(nb):
            Wf = compute_weights(pm.reshape(-1, 4, 3)[nb].mean(1))
            for k, b in enumerate(ORDER):
                Wd[b].reshape(-1, 4)[nb] = Wf[b][:, None]
        for b, w in Wd.items():
            nzq = np.nonzero(w > 1e-3)[0]
            if len(nzq) == 0: continue
            vg = obj.vertex_groups.get(b) or obj.vertex_groups.new(name=b)
            qv = np.clip(np.rint(w[nzq] * 40).astype(int), 1, 40)
            for v in np.unique(qv):
                vg.add(nzq[qv == v].tolist(), float(v) / 40.0, "REPLACE")
    for b in ORDER: arm.pose.bones[b].rotation_mode = "QUATERNION"
    return arm


GROUND_Z = 2.0                                       # voxel-centre height of the lowest rest voxels (the planted hand)
# Gait per limb (voxel units, degrees). td: touchdown phase (diagonal sequence: rear-left, front-right, rear-right,
# front-left a quarter apart); mid: toe y at mid-stance relative to the rest toe; dx: sideways shift of the paw;
# lift: swing height; land / roll / cock: paw pitch at touchdown (claws first), at lift-off (rolled over the toe) and
# extra pitch mid-swing (wrist cocked); trail: how far the paw first keeps travelling back after lift-off (rear legs);
# relax: how far a swinging paw eases back to its rest angle on the forearm / shin (fewer stretched faces); flat: the paw's planted orientation relative to its rest pose; keys: the paw's lower outline (rest voxels, measured
# on the model: the lowest voxels as the paw pitches from -60 to 120 deg), the first one is the toe it rolls over.
GAIT = {
    "armB": dict(bones=("b_upper", "b_lower", "b_hand"), par="chest", td=0.75, mid=-20.0, dx=-12.0, lift=24.0,
                 land=8.0, roll=20.0, cock=-20.0, trail=0.0, relax=0.0, flat=(-20.0, 0.0, 0.0),
                 keys=((235, 9, 2), (291, 39, 6), (290, 40, 6), (234, 7, 2), (235, 6, 2), (228, 2, 13), (242, 77, 24),
                       (229, 90, 39), (217, 96, 59))),
    "armR": dict(bones=("r_upper", "r_lower", "r_hand"), par="chest", td=0.25, mid=-58.0, dx=0.0, lift=30.0,
                 land=8.0, roll=20.0, cock=-10.0, trail=0.0, relax=0.6, flat=(-10.0, 20.0, -20.0),
                 keys=((341, 129, 55), (337, 132, 52), (337, 131, 52), (340, 129, 54), (342, 128, 56), (343, 127, 58), (345, 126, 61),
                       (351, 154, 64), (334, 113, 73), (337, 111, 84), (338, 111, 94), (338, 113, 103), (301, 173, 111))),
    "legA": dict(bones=("a_thigh", "a_shin", "a_foot"), par="pelvis", td=0.0, mid=105.0, dx=0.0, lift=24.0,
                 land=8.0, roll=15.0, cock=35.0, trail=0.55, relax=0.4, flat=(25.0, 0.0, 0.0),
                 keys=((97, 5, 7), (102, 9, 3), (96, 4, 9), (93, 3, 12), (128, 21, 3), (89, 3, 20), (85, 7, 28), (82, 19, 40),
                       (104, 78, 26), (79, 84, 97))),
    "legC": dict(bones=("c_thigh", "c_shin", "c_foot"), par="pelvis", td=0.5, mid=-20.0, dx=-25.0, lift=26.0,
                 land=8.0, roll=15.0, cock=35.0, trail=0.6, relax=0.4, flat=(0.0, 0.0, 0.0),
                 keys=((289, 151, 20), (289, 152, 20), (286, 150, 29), (279, 153, 36), (307, 205, 24), (254, 215, 26), (250, 221, 32))),
}
STRIDE = 136.0                                       # body travel per cycle (voxels); a planted paw slides back STRIDE/nf a frame
DUTY = 0.6                                           # fraction of the cycle a paw is planted
# torso: forward pitch of pelvis and chest (deg), static roll of pelvis and chest (the pelvis drops the right hip, whose
# leg is short in the crouch model; the chest levels the shoulders again), body height and bob (voxels)
BODY = dict(pitch=(8.0, 24.0), roll=(14.0, -12.0), lift=-8.0, bob=2.5)
DEBUG = {}                                           # last get_pose's IK reach per limb (for scratch measuring scripts)


def _rot(deg):
    x, y, z = (math.radians(v) for v in deg)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
            @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))          # = mathutils Euler XYZ


def _eul(R):
    """Rotation matrix -> Euler XYZ degrees (mathutils convention, R = Rz Ry Rx)."""
    ry = math.asin(max(-1.0, min(1.0, -R[2, 0])))
    return (math.degrees(math.atan2(R[2, 1], R[2, 2])), math.degrees(ry), math.degrees(math.atan2(R[1, 0], R[0, 0])))


def _rmin(a, b):
    """Smallest rotation taking direction a onto direction b."""
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = float(a @ b)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / max(1.0 + c, 1e-6)


def _smooth(t): return t * t * (3.0 - 2.0 * t)


def _slerp_id(R, t):
    """Rotation R scaled to the fraction t of its angle (same axis)."""
    c = max(-1.0, min(1.0, (np.trace(R) - 1.0) / 2.0)); a = math.acos(c)
    if a < 1e-6: return np.eye(3)
    ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2.0 * math.sin(a))
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); b = a * t
    return np.eye(3) + math.sin(b) * K + (1.0 - math.cos(b)) * K @ K


def _paw(g, p, R_flat, h, keys, toe):
    """Paw pitch (deg) and wrist/ankle position (voxels, before the x shift) at limb phase p (0 = touchdown)."""
    def stance(p):
        u = p / DUTY
        th = g["land"] * max(0.0, 1.0 - u / 0.3) ** 2 + g["roll"] * max(0.0, (u - 0.55) / 0.45) ** 2
        R = _rot((th, 0, 0)) @ R_flat; q = (keys - h) @ R.T; qt = R @ (toe - h)
        y_toe = toe[1] + g["mid"] + STRIDE * (p - DUTY * 0.5)
        return th, np.array([h[0], y_toe - qt[1], GROUND_Z - q[:, 2].min()])
    if p < DUTY: return stance(p)
    s = (p - DUTY) / (1.0 - DUTY)
    th0, w0 = stance(DUTY); th1, w1 = stance(0.0); e = _smooth(s)
    th = th0 + (th1 - th0) * e * e + g["cock"] * math.sin(math.pi * s)     # holds the lift-off pitch, then turns to land
    ey = e - g["trail"] * math.sin(math.pi * s) * (1.0 - s) ** 2 * 3.0
    w = w0 + (w1 - w0) * np.array([e, ey, e]); w[2] += g["lift"] * math.sin(math.pi * s)
    q = (keys - h) @ (_rot((th, 0, 0)) @ R_flat).T
    w[2] = max(w[2], GROUND_Z + 0.4 * g["lift"] * math.sin(math.pi * s) - q[:, 2].min())   # keep the claws off the ground
    return th, w


def _ik2(S, W, L1, L2, pole):
    d = W - S; n = float(np.linalg.norm(d)); e = d / n
    dn = min(max(n, abs(L1 - L2) + 1e-3), L1 + L2 - 1e-3)
    a = (L1 * L1 - L2 * L2 + dn * dn) / (2.0 * dn); hh = math.sqrt(max(L1 * L1 - a * a, 0.0))
    pp = pole - (pole @ e) * e; pp /= max(float(np.linalg.norm(pp)), 1e-9)
    return S + a * e + hh * pp, n / (L1 + L2)


def get_pose(anim: str, fi: int, nf: int) -> dict:
    """Ape-style knuckle crawl (gorilla reference: long straight arms, short bent legs, torso pitched forward, paws planted
    60% of the cycle, diagonal-sequence footfalls: rear-left, front-right, rear-right, front-left a quarter cycle apart).
    Each paw is planned on the ground (planted: it slides back at the body's speed, lands claws first and rolls over its
    toe to lift off; swing: lifted, wrist cocked, the rear feet first trail back) and the two limb bones are solved to it
    (two-bone IK in the rest pose's bend plane). The shoulders counter-rotate the hips, the head is held steady with a
    slight lag, the tail trails in a lagged wave. Degrees are Euler XYZ about world axes at each bone head. The body's bob
    ("lift") is planned against the ground plane GROUND_Z; apply_pose grounds the lowest point, which is the planted paws,
    so the bob shows as the body moving over planted paws."""
    ph = (fi / float(nf)) * math.tau; s, c = math.sin(ph), math.cos(ph)
    B = BODY
    pose = {"pelvis": (B["pitch"][0] + 1.0 * math.sin(2 * ph - 0.6), B["roll"][0] + 2.0 * s, 5.0 * c),
            "chest": (B["pitch"][1] + 1.5 * math.sin(2 * ph - 1.2), B["roll"][1] - 2.5 * s, -9.0 * c)}
    lift = np.array([0.0, 1.5 * math.cos(2 * ph - 1.3), B["lift"] - B["bob"] * math.cos(2 * (ph - 0.1 * math.tau))])
    hp = np.array(BONES["pelvis"][1], float); hc = np.array(BONES["chest"][1], float)
    Rp = _rot(pose["pelvis"]); Rc = _rot(pose["chest"]); Gc = Rp @ Rc
    def Dp(x): return lift + hp + Rp @ (np.asarray(x, float) - hp)
    def Dc(x): return Dp(hc + Rc @ (np.asarray(x, float) - hc))
    # head: hold a steady world orientation (slight lagged nod and turn), split over neck and head
    Gh = _rot((2.0 + 1.5 * math.sin(2 * ph - 2.2), 0.0, -2.0 * math.cos(ph - 0.9)))
    Rnh = Gc.T @ Gh; ang = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(Rnh) - 1.0) / 2.0))))
    if ang > 1e-4:
        ax = np.array([Rnh[2, 1] - Rnh[1, 2], Rnh[0, 2] - Rnh[2, 0], Rnh[1, 0] - Rnh[0, 1]]); ax /= np.linalg.norm(ax)
        t = math.radians(ang * 0.5); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        Rn = np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
    else:
        Rn = np.eye(3)
    pose["neck"] = _eul(Rn); pose["head"] = _eul(Rn.T @ Rnh)
    pose["tail1"] = (14.0 + 4.0 * math.cos(2 * ph - 0.8), 0.0, 12.0 * math.sin(ph - 0.7))
    pose["tail2"] = (6.0 * math.cos(2 * ph - 1.6), 0.0, 18.0 * math.sin(ph - 1.5))
    for limb, g in GAIT.items():
        b1, b2, b3 = g["bones"]
        h1, h2, h3 = (np.array(BONES[b][1], float) for b in (b1, b2, b3))
        L1, L2 = float(np.linalg.norm(h2 - h1)), float(np.linalg.norm(h3 - h2))
        pole = h2 - (h1 + ((h2 - h1) @ (h3 - h1)) / ((h3 - h1) @ (h3 - h1)) * (h3 - h1))   # the rest pose's bend
        if "pole" in g: pole = np.array(g["pole"], float)
        keys = np.array(g["keys"], float); R_flat = _rot(g["flat"]); p = ((fi / float(nf)) - g["td"]) % 1.0
        th, w = _paw(g, p, R_flat, h3, keys, keys[0])
        w[0] += g["dx"]
        Gpar, D = (Gc, Dc) if g["par"] == "chest" else (Rp, Dp)
        S = D(h1); G3 = _rot((th, 0, 0)) @ R_flat
        relax = g["relax"] * math.sin(math.pi * (p - DUTY) / (1.0 - DUTY)) if p > DUTY else 0.0
        for _pass in range(2):
            E, reach = _ik2(S, w, L1, L2, Gpar @ pole); DEBUG[limb] = reach
            G1 = _rmin(Gpar @ (h2 - h1), E - S) @ Gpar
            G2 = _rmin(G1 @ (h3 - h2), w - E) @ G1
            if relax <= 0.0: break
            Gf = G2 @ _slerp_id(G2.T @ G3, 1.0 - relax)          # in the swing the paw relaxes towards the forearm / shin
            low = GROUND_Z + 0.4 * g["lift"] * relax / g["relax"] - float(((keys - h3) @ Gf.T)[:, 2].min())
            if _pass or w[2] >= low: G3 = Gf; break
            w = w.copy(); w[2] = low                              # relaxed paw hangs lower: lift the wrist and solve again
        pose[b1] = _eul(Gpar.T @ G1); pose[b2] = _eul(G1.T @ G2); pose[b3] = _eul(G2.T @ G3)
    # the bob and surge are in `lift` (body against planted paws); grounding takes care of z, "fwd" puts y back
    pose["bob"] = 0.0; pose["fwd"] = float(lift[1]) * VOX
    return pose


def apply_pose(arm, body_objs, anim, fi, nf, yaw=0.0):
    import bpy, mathutils
    pose = get_pose(anim, fi, nf)
    arm.location = (0.0, 0.0, 0.0); arm.rotation_euler = (0.0, 0.0, yaw)
    pbs = arm.pose.bones
    for b in ORDER:
        pbs[b].location = (0, 0, 0); pbs[b].rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    for b in ORDER:
        deg = pose.get(b)
        if deg is None: continue
        rest = arm.data.bones[b].matrix_local
        R = mathutils.Euler([math.radians(v) for v in deg], "XYZ").to_matrix().to_4x4()
        hp = rest.translation
        T = mathutils.Matrix.Translation(hp) @ R @ mathutils.Matrix.Translation(-hp)
        mb = rest.inverted() @ T @ rest
        loc, rq, _ = mb.decompose(); pbs[b].location = loc; pbs[b].rotation_quaternion = rq
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get(); mz = 1e9
    for o in body_objs:
        ev = o.evaluated_get(deps); me = ev.to_mesh()
        if len(me.vertices):
            co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
            m = np.array(ev.matrix_world, np.float32); p = co.reshape(-1, 3)
            mz = min(mz, float((p @ m[2, :3] + m[2, 3]).min()))
        ev.to_mesh_clear()
    if mz < 1e8:
        f = pose.get("fwd", 0.0)
        arm.location = (-f * math.sin(yaw), f * math.cos(yaw), -mz + pose.get("bob", 0.0))
    bpy.context.view_layer.update()


def load_canvas(do_separate=True, labels=False):
    sys.path.insert(0, BL); os.environ.setdefault("KIT_ART_SCALE", "2")
    from hero_v6.sdf_core import VoxelCanvas
    d = np.load(NPZ); occ = d["occ"]; rgb = d["rgb"].copy(); nx, ny, nz = occ.shape
    rep = {}
    if do_separate: occ, rep = separate(occ, rgb)
    if labels:
        ii = np.argwhere(occ); gi, _n = group_of(ii.astype(np.float32))
        for g, col in GCOL.items():
            m = gi == g; rgb[tuple(ii[m].T)] = np.array(col, np.float32) ** 2.2
    cv = VoxelCanvas(nx, ny, nz, x0=0.0, y0=0.0, z0=0.5)
    cv.occ[:] = occ; cv.rgb[:] = rgb; cv.mat[:] = d["mat"]; cv.part[:] = d["part"]
    return cv, rep


def main():
    a = sys.argv[sys.argv.index("--") + 1:]; mode = a[0]
    import bpy
    sys.path.insert(0, BL)
    import swamp_enemies.render_tier1 as R
    from hero_v6.render_engine import build_blender_mesh, setup_dark_studio_scene, render_view
    cv, rep = load_canvas(True, labels=(mode == "labels"))
    print("CONTACTS cut:", rep)
    h, k_min, _ = cv.height_voxels()
    scene = setup_dark_studio_scene(samples=6 if mode == "labels" else 10); R._configure_threads(scene); R._tune_swamp_studio_lights()
    root, objs, vs, quads = build_blender_mesh(cv, target_world_height=h * VOX, canonical_height=h)
    cx = cv.occ.shape[0] * 0.5 * VOX; cy = cv.occ.shape[1] * 0.5 * VOX; tz = h * VOX * 0.45
    def cam_at(az, el=14, r=9.0):
        ang, e = math.radians(az), math.radians(el)
        return (cx - r * math.cos(e) * math.sin(ang), cy - r * math.cos(e) * math.cos(ang), tz + r * math.sin(e))
    if mode == "labels":
        out = a[1]
        for name, az in (("front", 0), ("p34", 35), ("side", 90), ("back", 180)):
            render_view(scene, out.replace(".png", f"_{name}.png"), cam_at(az), (cx, cy, tz), res=(800, 900), ortho_scale=3.1)
        return
    out = a[1]; nf = int(a[2]) if len(a) > 2 else 8
    os.makedirs(out, exist_ok=True)
    arm = rig(objs, cv, k_min)
    for fi in range(nf):
        apply_pose(arm, objs, "run", fi, nf)
        for name, az in (("side", 90), ("p34", 35)):
            render_view(scene, os.path.join(out, f"run_{name}_{fi}.png"), cam_at(az), (cx, cy, tz), res=(600, 700), ortho_scale=3.1)
        print("frame", fi, flush=True)


if __name__ == "__main__":
    main()
