"""Armature, weights, limb separation and run poses for the voxelised crouching wendigo (voxelise_wendigo_crouch.py).

Same scheme as beach_enemies/rig_mariner.py: voxel-face mesh from hero_v6.render_engine.build_blender_mesh, one armature,
per-face weights in numpy, poses as per-bone Euler degrees in world axes about each bone head (+rx swings a limb that
hangs/points down BACK, towards +y; the creature faces -y). Joints are in VOXEL units of the grid (1/168 u each).
Limbs (measured on top-down slices): armB = planted hand (x~215), armR = the raised hand on the right, legA / legC = the
two feet. armR's elbow rests on legC's knee in the model; `separate()` cuts a 1-voxel gap between limbs that touch.

  blender -b --python tools/blender/desert_boss/rig_wendigo_crouch.py -- labels <out.png>     (limb colours + contact report)
  blender -b --python tools/blender/desert_boss/rig_wendigo_crouch.py -- sheet <out dir> [frames=8]   (run frames, contact sheet)
  blender -b --python tools/blender/desert_boss/rig_wendigo_crouch.py -- anim <name> <out dir>   (<name>_side_<i>.png and
      <name>_p34_<i>.png for every frame of an animation in ANIMS: stance, run, lunge, slam)"""
from __future__ import annotations
import math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL))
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
ANIMS = [("stance", 6), ("run", 8), ("lunge", 6), ("slam", 8), ("die", 6)]


def _seg_dist(p, a, b):
    a = np.asarray(a, np.float32); b = np.asarray(b, np.float32); ab = b - a
    t = np.clip(((p - a) @ ab) / max(float(ab @ ab), 1e-9), 0.0, 1.0)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)


SHOULDER_SIG = 3.5                                   # a sharper shoulder: less stretching between chest and upper arm when the arm is raised


def compute_weights(pm: np.ndarray) -> dict:
    """pm: (n, 3) voxel centres (voxel units). Returns bone -> weight (n,)."""
    n = len(pm); SIG = 7.0
    d = {b: np.maximum(_seg_dist(pm, BONES[b][1], BONES[b][2]) - BONES[b][3], 0.0) for b in ORDER}
    x, y, z = pm.T
    logit = {}
    tailz = ((x < 140) & (y > 195)) | ((x < 110) & (y >= 140) & (z < 135))       # the tail and its curled tip under the belly
    for b in ORDER:
        ok = np.ones(n, bool)
        if b in ("tail1", "tail2"): ok = tailz
        if b in ("neck", "head"): ok = z > 215
        if b not in ("tail1", "tail2", "pelvis"): ok = ok & ~(((x < 130) & (y > 215)) | tailz)      # the tail ring belongs to the tail
        if b == "a_thigh": ok = ok & (z < 215)
        if b == "c_thigh": ok = ok & (z < 250)
        sg = SHOULDER_SIG if b in ("b_upper", "r_upper", "chest") else SIG
        logit[b] = np.where(ok, -(d[b] / sg) ** 2, -1e9)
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
# front-left a quarter apart); mid: toe y at mid-stance relative to the rest toe (also the paw's place in the stance);
# dx: sideways shift of the paw; lift: swing height; land / roll / cock: paw pitch at touchdown (claws first), at lift-off
# (rolled over the toe) and extra pitch mid-swing; trail: how far the paw first keeps travelling back after lift-off (rear
# legs); relax: how far a swinging paw eases back to its rest angle on the forearm / shin (fewer stretched faces); pole:
# the elbow / knee bend direction in the parent's rest frame (default: the rest pose's bend); flat: the paw's planted
# orientation relative to its rest pose; keys: the paw's lower outline (rest voxels, measured on the model: the lowest
# voxels as the paw pitches from -60 to 120 deg), the first one is the toe it rolls over.
GAIT = {
    "armB": dict(bones=("b_upper", "b_lower", "b_hand"), par="chest", td=0.75, mid=-45.0, dx=3.0, lift=24.0,
                 land=8.0, roll=20.0, cock=-20.0, trail=0.0, relax=0.0, flat=(-30.0, 0.0, 15.0),
                 keys=((291, 39, 6), (242, 77, 24), (239, 75, 23), (241, 73, 22), (290, 40, 6), (203, 13, 3), (203, 12, 3), (201, 11, 4),
                       (222, 96, 60), (235, 90, 40), (238, 86, 33), (197, 9, 12))),
    "armR": dict(bones=("r_upper", "r_lower", "r_hand"), par="chest", td=0.25, mid=15.0, dx=-15.0, lift=42.0,
                 land=8.0, roll=20.0, cock=-10.0, trail=0.0, relax=0.6, flat=(30.0, 20.0, -5.0),
                 keys=((345, 127, 60), (340, 129, 54), (342, 128, 56), (325, 116, 61), (330, 115, 66), (332, 113, 71), (334, 113, 73),
                       (335, 112, 77), (337, 111, 84), (338, 111, 86), (338, 111, 94), (352, 154, 64), (338, 113, 103), (334, 120, 120),
                       (303, 168, 165))),
    "legA": dict(bones=("a_thigh", "a_shin", "a_foot"), par="pelvis", td=0.0, mid=15.0, dx=-15.0, lift=30.0,
                 land=8.0, roll=15.0, cock=0.0, trail=0.2, relax=0.8, flat=(-10.0, 0.0, 20.0),
                 keys=((56, 13, 5), (128, 21, 3), (58, 16, 4), (57, 15, 4), (57, 14, 4), (55, 12, 6), (55, 11, 7), (88, 107, 62),
                       (108, 78, 27), (53, 9, 16))),
    "legC": dict(bones=("c_thigh", "c_shin", "c_foot"), par="pelvis", td=0.5, mid=38.0, dx=5.0, lift=26.0,
                 land=8.0, roll=15.0, cock=35.0, trail=0.6, relax=0.4, flat=(10.0, 0.0, 0.0),
                 keys=((289, 151, 21), (289, 151, 20), (289, 150, 22), (251, 219, 29), (307, 205, 24), (282, 151, 32), (199, 186, 81))),
}
STRIDE = 136.0                                       # body travel per cycle (voxels); a planted paw slides back STRIDE/nf a frame
DUTY = 0.6                                           # fraction of the cycle a paw is planted
# Lizard posture shared by run, stance and the attacks: world pitch of pelvis and chest away from the rest crouch (deg,
# + = forward), their static roll, body height against the planted paws and the run's bob (voxels), the S-wave yaw swing
# of pelvis / chest / tail1 / tail2 in the run (deg), the head's world pitch (+ = nose down; the neck and head take back
# the rest of the chest's lean, so it still looks ahead) and the tail's world pitch (+ = raised)
BODY = dict(pitch=(18.0, 42.0), roll=(0.0, 0.0), lift=-22.0, bob=2.0, yaw=(9.0, 12.0, 16.0, 24.0), head=25.0,
            tail=(8.0, 0.0))
RUN_BODY = dict(pitch=(10.0, 80.0), lift=20.0, bob=2.0, head=50.0, yaw=(5.0, 7.0, 10.0, 16.0))   # run3: prowling, hips high, torso leaning, not a crouch
WAVE_K = 2.4                                         # phase lag (rad) of the S-wave from one segment to the next
STANCE = {"legA": (-15.0, 0.0), "legC": (-13.0, 0.0), "armR": (17.0, 0.0)}   # stance / attack paw places: limb -> (dy, dx) from the run's mid-stance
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


def _limb(limb):
    """Rest data of a limb: bones, joint heads, bone lengths, bend direction, paw outline and planted orientation."""
    g = GAIT[limb]; b1, b2, b3 = g["bones"]
    h1, h2, h3 = (np.array(BONES[b][1], float) for b in (b1, b2, b3))
    pole = h2 - (h1 + ((h2 - h1) @ (h3 - h1)) / ((h3 - h1) @ (h3 - h1)) * (h3 - h1))   # the rest pose's bend
    if "pole" in g: pole = np.array(g["pole"], float)
    keys = np.array(g["keys"], float)
    return g, (b1, b2, b3), (h1, h2, h3), (float(np.linalg.norm(h2 - h1)), float(np.linalg.norm(h3 - h2))), pole, keys, _rot(g["flat"])


def _paw(g, p, R_flat, h, keys, toe):
    """Run: paw pitch (deg) and wrist/ankle position (voxels, before the x shift) at limb phase p (0 = touchdown)."""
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


def _planted(limb, dy=0.0, dx=0.0, th=0.0):
    """A paw planted at its stance place (mid-stance of the run) moved by (dx, dy): wrist position and paw rotation."""
    g, _b, (h1, h2, h3), _L, _p, keys, R_flat = _limb(limb)
    R = _rot((th, 0, 0)) @ R_flat; q = (keys - h3) @ R.T; qt = R @ (keys[0] - h3)
    y_toe = keys[0][1] + g["mid"] + dy
    return np.array([h3[0] + g["dx"] + dx, y_toe - qt[1], GROUND_Z - q[:, 2].min()]), R


def _ik2(S, W, L1, L2, pole):
    d = W - S; n = float(np.linalg.norm(d)); e = d / n
    dn = min(max(n, abs(L1 - L2) + 1e-3), L1 + L2 - 1e-3)
    a = (L1 * L1 - L2 * L2 + dn * dn) / (2.0 * dn); hh = math.sqrt(max(L1 * L1 - a * a, 0.0))
    pp = pole - (pole @ e) * e; pp /= max(float(np.linalg.norm(pp)), 1e-9)
    return S + a * e + hh * pp, n / (L1 + L2)


def _body(pitch, yaw=(0.0, 0.0), roll=None, lift=(0.0, 0.0, 0.0), head=(0.0, 0.0), tail=((0.0, 0.0), (0.0, 0.0))):
    """Torso from WORLD orientations: pitch / yaw / roll of pelvis and chest, head (world pitch, yaw: the neck and head
    share the turn against the chest), tail1 / tail2 (world pitch, yaw). lift moves the whole body (voxels).
    Returns the pose dict and the frames (world rotation, point map) of pelvis and chest."""
    roll = roll or BODY["roll"]; lift = np.asarray(lift, float)
    Gp = _rot((pitch[0], roll[0], yaw[0])); Gc = _rot((pitch[1], roll[1], yaw[1])); Rc = Gp.T @ Gc
    hp = np.array(BONES["pelvis"][1], float); hc = np.array(BONES["chest"][1], float)
    def Dp(x): return lift + hp + Gp @ (np.asarray(x, float) - hp)
    def Dc(x): return Dp(hc + Rc @ (np.asarray(x, float) - hc))
    Rnh = Gc.T @ _rot((head[0], 0.0, head[1])); Rn = _slerp_id(Rnh, 0.5)
    G1 = _rot((tail[0][0], 0.0, tail[0][1])); G2 = _rot((tail[1][0], 0.0, tail[1][1]))
    pose = {"pelvis": _eul(Gp), "chest": _eul(Rc), "neck": _eul(Rn), "head": _eul(Rn.T @ Rnh),
            "tail1": _eul(Gp.T @ G1), "tail2": _eul(G1.T @ G2)}
    return pose, {"pelvis": (Gp, Dp), "chest": (Gc, Dc)}


def _solve(pose, frames, limb, w, G3=None, relax=0.0, clear=0.0, pole=None):
    """Two-bone IK of a limb to the wrist / ankle position w (voxels), in the bend plane of `pole` (parent rest frame;
    default the limb's). The paw takes the world rotation G3 (None: it keeps its rest angle on the forearm / shin); with
    relax > 0 it eases that far from G3 towards the forearm's rest angle and the wrist is lifted if the eased paw would come
    within `clear` voxels of the ground."""
    g, (b1, b2, b3), (h1, h2, h3), (L1, L2), pole0, keys, _Rf = _limb(limb)
    pole = pole0 if pole is None else np.asarray(pole, float)
    Gpar, D = frames[g["par"]]; S = D(h1); w = np.asarray(w, float).copy()
    for _pass in range(2):
        E, reach = _ik2(S, w, L1, L2, Gpar @ pole); DEBUG[limb] = reach
        G1 = _rmin(Gpar @ (h2 - h1), E - S) @ Gpar
        G2 = _rmin(G1 @ (h3 - h2), w - E) @ G1
        if G3 is None: Gf = G2; break
        if relax <= 0.0: Gf = G3; break
        Gf = G2 @ _slerp_id(G2.T @ G3, 1.0 - relax)
        low = GROUND_Z + clear - float(((keys - h3) @ Gf.T)[:, 2].min())
        if _pass or w[2] >= low: break
        w[2] = low                                         # the eased paw would touch the ground: lift the wrist, solve again
    pose[b1] = _eul(Gpar.T @ G1); pose[b2] = _eul(G1.T @ G2); pose[b3] = _eul(G2.T @ Gf)
    return S, E, w


def _finish(pose, lift):
    """apply_pose grounds the lowest point (a planted paw), so the body's height shows through the planted paws; its
    sideways and forward shift is put back by moving the armature ("side", "fwd", metres)."""
    pose["bob"] = 0.0; pose["side"] = float(lift[0]) * VOX; pose["fwd"] = float(lift[1]) * VOX
    return pose


def _run(fi, nf):
    """Lizard crawl (run2): spine nearly level, shoulders and belly low, elbows and knees out. Each paw is planned on the
    ground (planted: it slides back at the body's speed, lands claws first and rolls over its toe to lift off; swing:
    lifted, wrist cocked, the rear feet first trail back) and the two limb bones are solved to it. Diagonal-sequence
    footfalls (rear-left, front-right, rear-right, front-left a quarter apart). The trunk bends in a lateral S-wave that
    runs from the chest through the pelvis into the tail (chest and pelvis yaw in near opposition); the head holds its
    heading, so it keeps looking ahead."""
    ph = (fi / float(nf)) * math.tau; B = dict(BODY, **RUN_BODY); A = B["yaw"]
    def wave(i): return math.sin(ph + math.pi - WAVE_K * i)     # 0 chest, 1 pelvis, 2 tail1, 3 tail2
    pitch = (B["pitch"][0] + 1.0 * math.sin(2 * ph - 0.6), B["pitch"][1] + 1.5 * math.sin(2 * ph - 1.2))
    yaw = (A[0] * wave(1), A[1] * wave(0))
    roll = (B["roll"][0] - 3.0 * wave(1), B["roll"][1] - 3.0 * wave(0))      # the girdles lean into the bend a little
    lift = np.array([0.0, 1.5 * math.cos(2 * ph - 1.3), B["lift"] - B["bob"] * math.cos(2 * (ph - 0.1 * math.tau))])
    head = (B["head"] + 1.5 * math.sin(2 * ph - 2.2), -3.0 * wave(0))
    tail = ((B["tail"][0] + 3.0 * math.cos(2 * ph - 0.8), A[2] * wave(2)), (B["tail"][1] + 4.0 * math.cos(2 * ph - 1.6), A[3] * wave(3)))
    pose, frames = _body(pitch, yaw, roll, lift, head, tail)
    for limb in GAIT:
        g, _b, (h1, h2, h3), _L, _pole, keys, R_flat = _limb(limb)
        p = ((fi / float(nf)) - g["td"]) % 1.0
        th, w = _paw(g, p, R_flat, h3, keys, keys[0]); w[0] += g["dx"]
        relax = g["relax"] * math.sin(math.pi * (p - DUTY) / (1.0 - DUTY)) if p > DUTY else 0.0
        _solve(pose, frames, limb, w, _rot((th, 0, 0)) @ R_flat, relax, 0.4 * g["lift"] * relax / max(g["relax"], 1e-6))
    return _finish(pose, lift)


def _idle_body(t, amp=1.0):
    """The stance's body at cycle fraction t (amp 0 = still): breathing, a slow weight shift, head and tail drift."""
    ph = t * math.tau; B = BODY
    br = math.sin(ph)                                            # breath: in at 0.25
    pitch = (B["pitch"][0] + amp * 0.6 * math.sin(ph + 0.8), B["pitch"][1] - amp * 1.5 * br)
    yaw = (amp * 1.5 * math.sin(ph + 0.4), -amp * 2.0 * math.sin(ph))
    roll = (B["roll"][0] + amp * 1.2 * math.sin(ph), B["roll"][1] + amp * 1.0 * math.sin(ph + 0.6))
    lift = np.array([amp * 3.0 * math.sin(ph), amp * 1.5 * math.cos(ph), B["lift"] + amp * 1.5 * br])
    head = (B["head"] + amp * 2.5 * math.sin(ph - 0.8), amp * 5.0 * math.sin(ph - 1.2))
    tail = ((B["tail"][0] + amp * 3.0 * math.sin(ph - 1.0), amp * 8.0 * math.sin(ph - 1.4)),
            (B["tail"][1] + amp * 3.0 * math.sin(ph - 1.8), amp * 12.0 * math.sin(ph - 2.2)))
    return pitch, yaw, roll, lift, head, tail


def _plant_all(pose, frames, skip=()):
    """Every paw not in `skip` planted at its stance place."""
    for limb in GAIT:
        if limb in skip: continue
        w, R = _planted(limb, *STANCE.get(limb, (0.0, 0.0)))
        _solve(pose, frames, limb, w, R)


def _stance(fi, nf):
    """Idle: the run's low posture standing on all four planted paws; slow breathing, a weight shift side to side and back,
    the head and antlers swaying a little, the tail drifting."""
    pitch, yaw, roll, lift, head, tail = _idle_body(fi / float(nf))
    pose, frames = _body(pitch, yaw, roll, lift, head, tail)
    _plant_all(pose, frames)
    return _finish(pose, lift)


def _keyed(keys, fi):
    """An attack frame from its key: changes to the stance's frame-0 body (pitch / yaw of pelvis and chest, lift, head,
    tail) and, for the paws that act, where the wrist goes ("at": a point, voxels in the planning frame where the ground is
    GROUND_Z; or "d": a move from its planted place), how the paw turns ("dir": the direction the paw points, wrist to
    claw tips; or "rot": a world rotation on top of its planted one, deg), "ease": how far the paw eases back from that
    towards its rest angle on the forearm (fewer stretched faces at the wrist), "pole": the elbow's bend direction (chest
    rest frame); or "fk": the limb's three joint rotations as they are (deg, Euler XYZ in world axes against the parent),
    which keeps a raised arm's turn shared between shoulder, elbow and wrist. Paws without an entry stay planted where
    they stand in the stance."""
    k = keys[fi]
    pitch, yaw, roll, lift, head, tail = _idle_body(0.0)
    def add(a, b): return tuple(x + y for x, y in zip(a, b))
    pitch = add(pitch, k.get("pitch", (0.0, 0.0))); yaw = add(yaw, k.get("yaw", (0.0, 0.0)))
    adv = float(k.get("adv", 0.0))                      # the whole attack travels: body and planted paws move along -y
    lift = lift + np.array(k.get("lift", (0.0, 0.0, 0.0))) + np.array([0.0, adv, 0.0]); head = add(head, k.get("head", (0.0, 0.0)))
    dt = k.get("tail", (0.0, 0.0, 0.0, 0.0)); tail = (add(tail[0], dt[:2]), add(tail[1], dt[2:]))
    pose, frames = _body(pitch, yaw, roll, lift, head, tail)
    for limb in GAIT:
        sd = STANCE.get(limb, (0.0, 0.0)); w, R = _planted(limb, sd[0] + (adv if limb.startswith("arm") else 0.0), sd[1])   # the rear feet stay where they stand
        a = k.get("paws", {}).get(limb)
        if not a:
            _solve(pose, frames, limb, w, R); continue
        if "fk" in a:                                    # the limb's own joint rotations (deg, each against its parent)
            for b, e in zip(GAIT[limb]["bones"], a["fk"]): pose[b] = tuple(float(v) for v in e)
            continue
        w = np.array(a["at"], float) + np.array([0.0, adv, 0.0]) if "at" in a else w + np.array(a.get("d", (0.0, 0.0, 0.0)), float)
        if "dir" in a:
            b3 = GAIT[limb]["bones"][2]; R = _rmin(np.subtract(BONES[b3][2], BONES[b3][1]).astype(float), np.array(a["dir"], float))
        else:
            R = _rot(a.get("rot", (0.0, 0.0, 0.0))) @ R
        _solve(pose, frames, limb, w, R, a.get("ease", 0.0), 4.0, a.get("pole"))
    pose = _finish(pose, lift); pose["bob"] = float(k.get("hop", 0.0)) * VOX      # airborne frames (voxels above the ground)
    return pose


# Lunge (armR, the big claws): wind-up (weight back, claw cocked high), strike (torso surges along -y, the arm shoots
# forward, claws turned to the front), recovery; frames 0 and 5 are the stance's frame 0.
LUNGE = [
    {},
    {"pitch": (-3.0, -8.0), "lift": (0.0, 8.0, 3.0), "head": (-4.0, 0.0), "tail": (3.0, 4.0, 4.0, 6.0),
     "paws": {"armR": {"at": (318.0, 140.0, 165.0), "dir": (0.6, 0.3, -0.8)}}},
    {"pitch": (-4.0, -10.0), "lift": (0.0, 9.0, 4.0), "head": (-6.0, 4.0), "tail": (5.0, 8.0, 6.0, 12.0),
     "paws": {"armR": {"at": (335.0, 150.0, 225.0), "dir": (0.6, 0.5, 0.6)}}},
    {"pitch": (4.0, 8.0), "lift": (0.0, -22.0, -2.0), "head": (4.0, -4.0), "tail": (-3.0, -6.0, -4.0, -10.0),
     "paws": {"armR": {"at": (282.0, 20.0, 115.0), "dir": (0.15, -1.0, -0.3)}}},
    {"pitch": (2.0, 4.0), "lift": (0.0, -10.0, 0.0), "head": (2.0, -2.0), "tail": (-1.0, -3.0, -2.0, -6.0),
     "paws": {"armR": {"at": (292.0, 85.0, 115.0), "dir": (0.4, -0.6, -0.7)}}},
    {},
]





# Overhead two-hand slam: the front rears up on the planted rear feet, both hands rise together high in front of the
# head, the slam falls over three frames to the impact (hands on the ground ahead, weight thrown forward), a settle, and
# frame 7 is the stance's frame 0 again.
SLAM = [
    {},
    {"adv": -6.0, "pitch": (-6.0, -20.0), "lift": (0.0, 0.0, 8.0), "head": (-8.0, 0.0), "tail": (4.0, 0.0, 4.0, 0.0),
     "paws": {"armB": {"fk": ((-60.0, 0.0, 10.0), (-30.0, 0.0, 0.0), (0.0, 0.0, 0.0))},
              "armR": {"fk": ((-60.0, -10.0, 0.0), (-30.0, 0.0, 0.0), (0.0, 0.0, 0.0))}}},
    {"adv": -22.0, "hop": 0.0, "pitch": (-20.0, -26.0), "lift": (0.0, 0.0, 22.0), "head": (-18.0, 0.0), "tail": (14.0, 0.0, 12.0, 0.0),
     "paws": {"armB": {"fk": ((-140.0, 0.0, 25.0), (-30.0, 0.0, 0.0), (-15.0, 0.0, 0.0))},
              "armR": {"fk": ((-140.0, -25.0, 0.0), (-30.0, 0.0, 0.0), (-15.0, 0.0, 0.0))}}},
    {"adv": -42.0, "hop": 4.0, "pitch": (-30.0, -20.0), "lift": (0.0, 0.0, 36.0), "head": (-14.0, 0.0), "tail": (18.0, 0.0, 16.0, 0.0),
     "paws": {"armB": {"fk": ((-150.0, 0.0, 30.0), (-40.0, 0.0, 0.0), (-20.0, 0.0, 0.0))},
              "armR": {"fk": ((-150.0, -30.0, 0.0), (-40.0, 0.0, 0.0), (-20.0, 0.0, 0.0))}}},
    {"adv": -62.0, "hop": 0.0, "pitch": (2.0, 6.0), "lift": (0.0, 0.0, 6.0), "head": (-6.0, 0.0), "tail": (-4.0, 0.0, -6.0, 0.0),
     "paws": {"armB": {"fk": ((-85.0, 0.0, 15.0), (-20.0, 0.0, 0.0), (10.0, 0.0, 0.0))},
              "armR": {"fk": ((-85.0, -15.0, 0.0), (-20.0, 0.0, 0.0), (10.0, 0.0, 0.0))}}},
    {"adv": -62.0, "pitch": (8.0, 22.0), "lift": (0.0, 0.0, -4.0), "head": (8.0, 0.0), "tail": (8.0, 0.0, 12.0, 0.0),
     "paws": {"armB": {"at": (224.0, -20.0, 80.0), "dir": (0.1, -0.6, -1.0), "ease": 0.6},
              "armR": {"at": (284.0, 60.0, 150.0), "dir": (0.1, -0.6, -1.0), "ease": 0.6}}},
    {"adv": -30.0, "pitch": (4.0, 10.0), "lift": (0.0, 0.0, -2.0), "head": (3.0, 0.0), "tail": (4.0, 0.0, 6.0, 0.0),
     "paws": {"armB": {"d": (4.0, -20.0, 0.0)}, "armR": {"d": (-3.0, -12.0, 0.0)}}},
    {},
]










# Death: a hit, the front gives way, the body sinks and sprawls flat; the last frame is the one the game holds.
DIE = [
    {},
    {"pitch": (-4.0, -10.0), "lift": (0.0, 6.0, 2.0), "head": (-12.0, 0.0), "tail": (4.0, 0.0, 6.0, 0.0)},
    {"pitch": (6.0, 12.0), "lift": (0.0, -6.0, -16.0), "head": (8.0, 0.0), "tail": (2.0, 0.0, 4.0, 0.0),
     "paws": {"armB": {"d": (-6.0, -8.0, 0.0)}, "armR": {"d": (6.0, -8.0, 0.0)}}},
    {"pitch": (12.0, 26.0), "lift": (0.0, -16.0, -42.0), "head": (18.0, 0.0), "tail": (-2.0, 0.0, -4.0, 0.0),
     "paws": {"armB": {"d": (-12.0, -22.0, 0.0)}, "armR": {"d": (12.0, -22.0, 0.0)}}},
    {"pitch": (16.0, 34.0), "lift": (0.0, -22.0, -62.0), "head": (26.0, 0.0), "tail": (-6.0, 0.0, -8.0, 0.0),
     "paws": {"armB": {"d": (-16.0, -34.0, 0.0)}, "armR": {"d": (16.0, -34.0, 0.0)}}},
    {"pitch": (16.0, 36.0), "lift": (0.0, -24.0, -68.0), "head": (30.0, 0.0), "tail": (-8.0, 0.0, -10.0, 0.0),
     "paws": {"armB": {"d": (-18.0, -38.0, 0.0)}, "armR": {"d": (18.0, -38.0, 0.0)}}},
]


def _die(fi, nf): return _keyed(DIE, fi)


def _lunge(fi, nf): return _keyed(LUNGE, fi)


def _slam(fi, nf): return _keyed(SLAM, fi)


def get_pose(anim: str, fi: int, nf: int) -> dict:
    """Pose of frame fi of nf of `anim` (ANIMS): bone -> Euler XYZ degrees about world axes at the bone's rest head, plus
    "bob" (grounding offset), "side" / "fwd" (armature shift, metres)."""
    if anim == "stance": return _stance(fi, nf)
    if anim == "lunge": return _lunge(fi, nf)
    if anim == "slam": return _slam(fi, nf)
    if anim == "die": return _die(fi, nf)
    return _run(fi, nf)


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
        f = pose.get("fwd", 0.0); sd = pose.get("side", 0.0)
        arm.location = (sd * math.cos(yaw) - f * math.sin(yaw), sd * math.sin(yaw) + f * math.cos(yaw), -mz + pose.get("bob", 0.0))
    bpy.context.view_layer.update()


# ---- red attack effects (preview and sheets): claw-slash streaks for the lunge, swing streaks and a ground burst for the slam
FX_RED = (0.7, 0.0, 0.0)
FX_PLAN = {      # anim -> {frame: (hands, strength)} streaks from each hand's previous claw tips to its claw tips now
    "lunge": {3: (("r_hand",), 1.0), 4: (("r_hand",), 0.55)},
    "slam": {4: (("b_hand", "r_hand"), 0.8), 5: (("b_hand", "r_hand"), 1.0)},
}
FX_BURST = {"slam": {5: 1.0, 6: 0.55}}   # frame -> strength of the red ground burst between the hands


def _fx_material():
    import bpy
    m = bpy.data.materials.get("WendigoFX")
    if m: return m
    m = bpy.data.materials.new("WendigoFX"); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*FX_RED, 1.0); em.inputs["Strength"].default_value = 1.6
    out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], out.inputs[0])
    return m


def _fx_mesh(name, verts, faces):
    import bpy
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); me.materials.append(_fx_material())
    ob.visible_shadow = False                                   # glowing streaks cast no shadow
    return ob


def fx_streak(a, b, off, strength, n=14):
    """A tapered crescent streak (a ribbon through a bent line from a to b, world metres), moved sideways by `off`."""
    a = np.asarray(a, float) + off; b = np.asarray(b, float) + off; d = b - a; L = float(np.linalg.norm(d))
    if L < 1e-4: return None
    u = d / L; side = np.cross(u, (0, 0, 1.0)); side = side / max(np.linalg.norm(side), 1e-6)
    bulge = np.cross(side, u); bulge = bulge if bulge[2] >= 0 else -bulge       # bends upwards, like a swung claw's trail
    c = (a + b) / 2 + bulge * 0.32 * L; w0 = 0.06 * strength + 0.012
    top, bot = [], []
    for i in range(n + 1):
        t = i / n; q = (1 - t) ** 2 * a + 2 * t * (1 - t) * c + t ** 2 * b
        tg = 2 * (1 - t) * (c - a) + 2 * t * (b - c); tg = tg / max(np.linalg.norm(tg), 1e-6)
        nm = np.cross(tg, side); nm = nm / max(np.linalg.norm(nm), 1e-6)
        w = w0 * (math.sin(math.pi * t) ** 0.8) * (0.35 + 0.65 * t)                # thin tail, fat head
        top.append(tuple(q + nm * w)); bot.append(tuple(q - nm * w))
    verts = top + bot; faces = [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]
    return _fx_mesh("fx_streak", verts, faces)


def fx_burst(p, strength, seed=5):
    """Jagged red splash on the ground at p (world metres): spikes in a ring and a few flung drops."""
    rng = np.random.default_rng(seed); verts, faces = [], []
    for i in range(22):
        ang = math.tau * i / 22 + rng.uniform(-0.1, 0.1); r0 = rng.uniform(0.08, 0.18) * strength; r1 = r0 + rng.uniform(0.25, 0.7) * strength
        h = rng.uniform(0.1, 0.55) * strength; wdt = rng.uniform(0.02, 0.05)
        dx, dy = math.cos(ang), math.sin(ang); px, py = -dy, dx; k = len(verts)
        verts += [(p[0] + dx * r0 + px * wdt, p[1] + dy * r0 + py * wdt, p[2] + 0.004), (p[0] + dx * r0 - px * wdt, p[1] + dy * r0 - py * wdt, p[2] + 0.004),
                  (p[0] + dx * r1, p[1] + dy * r1, p[2] + h)]
        faces.append((k, k + 1, k + 2))
    return _fx_mesh("fx_burst", verts, faces)


def hand_tips(arm):
    return {b: np.array(arm.matrix_world @ arm.pose.bones[b].tail) for b in ("b_hand", "r_hand")}


def fx_clear():
    import bpy
    for o in [o for o in bpy.data.objects if o.name.startswith("fx_")]: bpy.data.objects.remove(o, do_unlink=True)


def fx_build(anim, fi, hist, yaw=0.0):
    """Effects of frame fi: streaks along each acting hand's claw-tip path since the frame before, and the ground burst."""
    fx_clear()
    plan = FX_PLAN.get(anim, {}).get(fi)
    if plan and fi > 0 and fi - 1 in hist:
        hands, st = plan
        for k, hnd in enumerate(hands):
            a, b = hist[fi - 1][hnd], hist[fi][hnd]
            for off in ((-0.07, 0, 0), (0, 0, 0), (0.07, 0, 0)):
                o = np.array(off) * (1 if len(hands) == 1 else 0.7); o = np.array([o[0] * math.cos(yaw), o[0] * math.sin(yaw), 0.0])
                fx_streak(a + (a - b) * 0.35, b, o + np.array([0.0, 0.0, 0.0]), st)
    bs = FX_BURST.get(anim, {}).get(fi)
    if bs and fi in hist:
        m = (hist[fi]["b_hand"] + hist[fi]["r_hand"]) / 2; fx_burst((m[0], m[1], 0.0), bs)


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
    if mode == "anim":                                  # anim <name> <out dir>: frame count from ANIMS
        anim = a[1]; out = a[2]; nf = dict(ANIMS)[anim]
        cy -= 10 * VOX; ortho = 5.0 if anim == "slam" else 3.4
        if anim == "slam": tz += 0.35; cy -= 70 * VOX                     # the low posture and the attacks reach further: a wider frame, a little ahead
    else:                                               # sheet <out dir> [frames=8]: the run
        anim = "run"; out = a[1]; nf = int(a[2]) if len(a) > 2 else 8; ortho = 3.1
    os.makedirs(out, exist_ok=True)
    arm = rig(objs, cv, k_min)
    only = [int(v) for v in os.environ.get("FRAMES", "").split(",") if v.strip()]
    hist = {}
    for fi in range(nf):                                  # claw-tip paths (the red streaks follow them)
        apply_pose(arm, objs, anim, fi, nf); hist[fi] = hand_tips(arm)
    for fi in (only or range(nf)):
        apply_pose(arm, objs, anim, fi, nf)
        if os.environ.get("NOFX") != "1": fx_build(anim, fi, hist)
        for name, az in (("side", 90), ("p34", 35)):
            render_view(scene, os.path.join(out, f"{anim}_{name}_{fi}.png"), cam_at(az), (cx, cy, tz), res=(600, 700), ortho_scale=ortho)
        print("frame", fi, flush=True)


if __name__ == "__main__":
    main()
