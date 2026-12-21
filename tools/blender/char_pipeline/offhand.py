"""One arm with its own holding pose over the NORMAL body clips (owner 2026-12-19).

torch: LEFT, the approved torch arm (frame 0 of the torch + pickaxe swing), closed fist, torch upright.
palm:  LEFT, elbow bent, forearm forward, palm up: the spell book lies on it.
focus: RIGHT, the same palm-up pose: the spell focus floats above it (owner 2026-12-20: the focus is a right-hand item),
       so a torch or book stays in the left.
Each frame takes the body clip (`<clip>__1h`, grip_poses.py --save: main hand keeps walk, run, attack) and puts the pose's
left arm (collar bone to fingers) on it, turned with the chest (yaw only: the hand stays level), the items in the hand.

blender -b --factory-startup --python tools/blender/char_pipeline/offhand.py -- <female|male> --grips=<a.blend>,<b.blend>
        --out=<grip.blend> [--clips=Stand_and_Drink,Walking,...] [--check=1] [--frames=<dir> --render=walk]
Writes actions `<clip>__off_<pose>` (+ `<item>__<clip>__off_<pose>`, male `__fist`) for sprite_vox*.py --cls=off_<pose>."""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "meshy_anim"))
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import rigkit as rk, strict_audit as SA
from rigkit import nrm

ROOT = "A:/IdleRealm"
GLB = {"female": ROOT + "/art_src/characters/female/working/Rigged_Female_longarm.glb",
       "male": ROOT + "/reference_art/characters/Meshy/Outputs/Male Hero/Rigged Male with Animations.glb"}
R_ITEM = Matrix(((0, 1, 0), (0, 0, 1), (1, 0, 0))).to_4x4()
ITEMS = {"torch": ["torch"], "palm": ["spellbook"], "focus": ["spell_focus"]}
SIDE = {"torch": "Left", "palm": "Left", "focus": "Right"}
a = sys.argv[sys.argv.index("--") + 1:]
sex = a[0]
opt = dict(x[2:].split("=", 1) for x in a[1:])
CLIPS = opt.get("clips", "Stand_and_Drink,Walking,Run_03,Right_Hand_Sword_Slash,focus").split(",")
# (focus: the right-hand cast, clip_bake.py: only the left arm poses go over it, the focus stays in the casting hand)
rig = rk.Rig(GLB[sex]); sc = rig.sc
ARM = {s: [n for n in rig.BN if n.startswith(s) and not n.startswith((s + "UpLeg", s + "Leg", s + "Foot", s + "Toe"))] for s in ("Left", "Right")}
OTHER = {"Left": "Right", "Right": "Left"}


def load(path, names=None):
    with bpy.data.libraries.load(path) as (s, d):
        d.actions = [n for n in s.actions if names is None or n in names]
    return {x.name: x for x in d.actions}


def level(P):
    v = P.q("Spine2") @ Vector((0, -1, 0))
    v = nrm(Vector((v.x, v.y, 0)))
    return rk.Rz(math.atan2(v.x, -v.y))


def chest(P, H):
    """the whole chest turn from the holding pose's to this frame's"""
    return P.q("Spine2") @ H.q("Spine2").transposed()


def frame_of(P, side):
    """the hand's frame"""
    return Matrix.Translation(P.pos(side + "Hand")) @ P.q(side + "Hand").to_4x4()


with bpy.data.libraries.load(ROOT + "/art_src/characters/items/working/items_sized.blend") as (s, d):
    d.objects = ["torch", "spell_focus", "spellbook", "sword"]
OBJ = {}
for o in d.objects:
    OBJ[o.name] = o
    sc.collection.objects.link(o); o.parent = None; o.rotation_mode = "QUATERNION"

# ---------------------------------------------------------------- the two holding poses
HOLD, REL = {}, {}
swing = load(f"{ROOT}/art_src/characters/anim/swing/{sex}_swing.blend")["swing"]
H = rk.Pose.from_frame(rig, swing, 0)
M = Matrix(json.load(open(f"{ROOT}/art_src/characters/anim/swing/{sex}_swing.json"))["props"]["torch"][0])
HOLD["torch"] = H
REL["torch"] = {"torch": frame_of(H, "Left").inverted() @ M}


def palm_pose(side):
    """elbow at the side, forearm forward, the open hand palm up -> (pose, the palm's centre)"""
    k = 1.0 if side == "Left" else -1.0          # the character faces -Y, its left is +X
    P = rk.Pose(rig)
    S = P.pos(side + "Arm"); L1, L2 = rig.L[side]
    out_ = 0.48 if side == "Right" and sex == "male" else 0.34          # (his right upper arm is thicker: further out)
    E = S + nrm(Vector((out_ * k, 0.02, -1.0))) * L1
    W = E + nrm(Vector((0.05 * k, -1.0, 0.06))) * L2
    P.arm(side, W, E - S)
    P.hand(side, nrm(Vector((0.05 * k, -1.0, 0.02))), Vector((k, 0.0, 0.0)))
    for n in ARM[side]:          # open hand
        if n.startswith(side + "Hand") and n != side + "Hand":
            P.Q[n] = P.q(side + "Hand").copy()
    d_, t_, n_, wrist = P.hand_axes(side)
    assert n_.z > 0.9, "palm not up: %s %s" % (side, n_)
    return P, wrist + d_ * 0.07


HOLD["focus"], palm = palm_pose("Right")
REL["focus"] = {"spell_focus": frame_of(HOLD["focus"], "Right").inverted() @ Matrix.Translation(palm + Vector((0, 0, 0.16)))}
HOLD["palm"], palm = palm_pose("Left")
R = Matrix.Rotation(math.pi / 2, 4, "X")
import numpy as np
_v = np.array([v.co[:] for v in OBJ["spellbook"].data.vertices]); _v -= _v.mean(0)
flat = R @ Vector(np.linalg.eigh(_v.T @ _v)[1][:, 0])          # the book's thin axis: straight up, so it lies flat
if flat.z < 0:
    flat = -flat
print("OFFHAND book tilt %.0f deg" % math.degrees(flat.angle(Vector((0, 0, 1)))), flush=True)
R = flat.rotation_difference(Vector((0, 0, 1))).to_matrix().to_4x4() @ R
c = [R @ v.co for v in OBJ["spellbook"].data.vertices]
lo = Vector([min(v[i] for v in c) for i in range(3)]); hi = Vector([max(v[i] for v in c) for i in range(3)])
book = Matrix.Translation(palm + Vector((-(lo.x + hi.x) / 2 + 0.01, -(lo.y + hi.y) / 2 - 0.01, -lo.z + 0.015))) @ R
REL["palm"] = {"spellbook": frame_of(HOLD["palm"], "Left").inverted() @ book}

# ---------------------------------------------------------------- compose
SWORD_P = None
_cls = SA._classes(rig); CORE = SA._core_polys(rig, _cls)
_vg = {g.index: g.name.split(":")[-1] for g in rig.body.vertex_groups}
DOM = [_vg[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in rig.body.data.vertices]
_side = lambda s: {i for i, n in enumerate(DOM) if n.startswith((s + "Arm", s + "ForeArm", s + "Hand"))}
VERTS = {s_: _side(s_) for s_ in ("Left", "Right")}
POLY = {s_: [tuple(p.vertices) for p in rig.body.data.polygons if all(i in VERTS[s_] for i in p.vertices)] for s_ in VERTS}
PTS = {s_: sorted(VERTS[s_])[::3] for s_ in VERTS}
IPTS = {n: [v.co.copy() for v in OBJ[n].data.vertices][::12] for n in ("torch", "spell_focus", "spellbook")}
IPOLY = {n: [tuple(p.vertices) for p in OBJ[n].data.polygons] for n in ("torch", "spell_focus", "spellbook", "sword")}


def compose(p, H, out_deg, fwd_deg, side="Left"):
    """body pose p with the holding pose's arm on `side`: turned with the chest, the hand kept level; out_deg swings the
    whole arm away from the body, fwd_deg forward and up, about the shoulder"""
    q = rk.Pose(rig); q.Q = dict(p.Q); q.hip = p.hip.copy()
    turn = chest(p, H)
    face = level(p) @ Vector((0, -1, 0))
    k = 1.0 if side == "Left" else -1.0
    extra = rk.rot(face, math.radians(-out_deg * k)) @ rk.rot(level(p) @ Vector((1, 0, 0)), math.radians(-fwd_deg))
    for n in ARM[side]:
        q.Q[n] = (turn if n == side + "Shoulder" else extra @ turn) @ H.q(n)
    hand = level(p) @ level(H).transposed()
    h = side + "Hand"
    d, t = hand @ (H.q(h) @ rig.HAND0[side]), hand @ (H.q(h) @ rig.THUMB0[side])
    fingers = {n: H.q(h).transposed() @ H.q(n) for n in ARM[side] if n.startswith(h) and n != h}
    q.hand(side, d, t)
    for n, rel in fingers.items():
        q.Q[n] = q.Q[h] @ rel
    return q


def clashes(q, mats, sword, side="Left"):
    """(body depth m, other-arm / weapon crossings) of the posed arm and its items in pose q"""
    if rig.arm.animation_data:
        rig.arm.animation_data.action = None
    for pb in rig.arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    q.apply(); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = rig.body.evaluated_get(dg); me = ev.to_mesh()
    co = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    core = BVHTree.FromPolygons(co, CORE)
    sh = q.pos(side + "Arm")
    pts = [co[i] for i in PTS[side] if not (DOM[i] == side + "Arm" and (co[i] - sh).length <= 0.122)]
    for n, M in mats.items():
        pts += [M @ v for v in IPTS[n]]
    deep = 0.0
    for c in pts:
        loc, nn, _, dist = core.find_nearest(c, 0.2)
        if loc is not None and (c - loc).dot(nn) < 0 and dist > 0.01:
            deep = max(deep, dist)
    mine = [BVHTree.FromPolygons(co, POLY[side])] + [BVHTree.FromPolygons([M @ v.co for v in OBJ[n].data.vertices], IPOLY[n]) for n, M in mats.items()]
    main = [BVHTree.FromPolygons(co, POLY[OTHER[side]])]
    if sword is not None:
        main.append(BVHTree.FromPolygons([sword @ v.co for v in OBJ["sword"].data.vertices], IPOLY["sword"]))
    return deep, sum(1 for a_ in mine for b_ in main if a_.overlap(b_))


TRIES = sorted([(o, f) for o in (0, 8, 16, 24, 34) for f in (0, 10, 20, -10, 35)], key=lambda x: abs(x[0]) + abs(x[1]))


def clear_angles(base, H, items, pose, clip_has_sword):
    """per frame the smallest (out, forward) swing that is clean, then ramped and smoothed over the clip"""
    need = []
    for p in base:
        side = SIDE[pose]
        sword = p.held("Right") @ R_ITEM if side == "Left" and clip_has_sword else None
        best = None
        for o, f in TRIES:
            q = compose(p, H, o, f, side)
            d, n = clashes(q, {it: frame_of(q, side) @ REL[pose][it] for it in items}, sword, side)
            score = (n > 0, round(d, 3), abs(o) + abs(f))
            if best is None or score < best[0]:
                best = (score, o, f)
            if d == 0 and n == 0:
                break
        need.append((best[1], best[2]))
    N = len(need)
    out = []
    for i in range(N):
        v = []
        for k in (0, 1):
            vals = [need[j][k] * max(0.0, 1.0 - abs(i - j) / 5.0) for j in range(max(0, i - 4), min(N, i + 5))]
            v.append(max(vals, key=abs))
        out.append(tuple(v))
    return out


src = {}
for g in opt["grips"].split(","):
    src.update(load(g))
keep, made = set(), {}
fists = []
if not rig.fingers and sex == "male":
    import cpkit as C
    C.BODY = None
    fists = C.add_fist_keys(rig.body, sex)
for clip in CLIPS:
    act = src.get(clip + "__1h")
    if act is None:
        print("OFFHAND missing clip", clip, flush=True); continue
    N = int(act.frame_range[1]) + 1
    base = [rk.Pose.from_frame(rig, act, f) for f in range(N)]
    for pose, H in HOLD.items():
        side = SIDE[pose]
        if clip == "focus" and side == "Right":
            continue          # the casting hand keeps the focus
        name = f"{clip}__off_{pose}"
        out, mats = [], {it: [] for it in ITEMS[pose]}
        angles = clear_angles(base, H, ITEMS[pose], pose, clip != "focus")
        print("OFFHAND swing", clip, pose, "max out %d fwd %d" % (max(a_[0] for a_ in angles), max((a_[1] for a_ in angles), key=abs)), flush=True)
        for p, (o_, f_) in zip(base, angles):
            q = compose(p, H, o_, f_, side)
            out.append(q)
            for it in ITEMS[pose]:
                mats[it].append(frame_of(q, side) @ REL[pose][it])
        na = rig.new_action(name, N)
        for f, q in enumerate(out):
            rig.key(q, f)
        keep.add(na)
        ia = {}
        for it in ITEMS[pose]:
            o = OBJ[it]; o.animation_data_create()
            o.animation_data.action = ia[it] = bpy.data.actions.new(f"{it}__{name}")
            for f in range(N):
                rk.key_matrix(o, mats[it][f], f)
            keep.add(ia[it])
        fa = None
        if fists:
            sk = rig.body.data.shape_keys
            sk.animation_data_create()
            sk.animation_data.action = fa = bpy.data.actions.new(name + "__fist")
            for k in fists:
                for f in (0, N - 1):
                    # closed: both with the torch; else every hand but the one that lies open under its item
                    sk.key_blocks[k].value = 1.0 if pose == "torch" or k[-1] != side[0] else 0.0
                    sk.key_blocks[k].keyframe_insert("value", frame=f)
            sk.animation_data.action = None
            keep.add(fa)
        made[clip, pose] = (na, ia, fa, N)
        rig.arm.animation_data.action = None
os.makedirs(os.path.dirname(os.path.abspath(opt["out"])), exist_ok=True)
bpy.data.libraries.write(os.path.abspath(opt["out"]), keep, fake_user=True)
print("OFFHAND SAVED", opt["out"], len(keep), "actions", flush=True)


def use(owner, act):
    owner.animation_data_create(); owner.animation_data.action = act
    if act is not None and act.slots:
        owner.animation_data.action_slot = act.slots[0]


def show(clip, pose):
    na, ia, fa, N = made[clip, pose]
    use(rig.arm, na)
    for it, act in ia.items():
        use(OBJ[it], act)
    if fa:
        use(rig.body.data.shape_keys, fa)
    return N


def sword_keys(N, act):
    """the main hand's sword, held as the grip scripts hold it"""
    use(rig.arm, act)
    Ms = [rk.Pose.from_frame(rig, act, f).held("Right") @ R_ITEM for f in range(N)]
    o = OBJ["sword"]; o.animation_data_create(); o.animation_data.action = bpy.data.actions.new("sword_prev")
    for f in range(N):
        rk.key_matrix(o, Ms[f], f)


# ---------------------------------------------------------------- audit: off arm and item against body, main arm, sword
if opt.get("check"):
    cls = SA._classes(rig); core = SA._core_polys(rig, cls)
    vg = {g.index: g.name.split(":")[-1] for g in rig.body.vertex_groups}
    dom = [vg[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in rig.body.data.vertices]
    side = lambda s: {i for i, n in enumerate(dom) if n.startswith((s + "Arm", s + "ForeArm", s + "Hand"))}

    def world(o, dg):
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        co = [ev.matrix_world @ v.co for v in me.vertices]
        polys = [tuple(p.vertices) for p in me.polygons]
        ev.to_mesh_clear()
        return co, polys
    for (clip, pose), (na, ia, fa, N) in made.items():
        sword_keys(N, src[clip + "__1h"]); show(clip, pose)
        arm_ = SIDE[pose]
        for it in ITEMS[pose]:
            bad, _ = SA.check(rig, OBJ[it], range(N), f"{sex} {clip} {pose} {it}")
            over = [(int(b[1:3]), b.split("STRICT ")[1].split(":")[0], float(b.split("deepest ")[1].split()[0])) for b in bad]
            over = [x for x in over if x[2] > 1.3 and not (arm_ == "Left" and x[1].endswith("_R"))]
            print("OFFRESULT", sex, clip, pose, it, "body:", over[:8] or "PASS", flush=True)
            hits = []
            for f in range(N):
                sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
                co, _p = world(rig.body, dg)
                ic, ip = world(OBJ[it], dg); sw, sp = world(OBJ["sword"], dg)
                left = BVHTree.FromPolygons(co, POLY[arm_]); item = BVHTree.FromPolygons(ic, ip)
                main = BVHTree.FromPolygons(co, POLY[OTHER[arm_]]); blade = BVHTree.FromPolygons(sw, sp)
                others = ((main, "otherarm"), (blade, "sword")) if arm_ == "Left" and clip != "focus" else ((main, "otherarm"),)
                for a_, an in ((left, "arm"), (item, "item")):
                    for b_, bn in others:
                        if a_.overlap(b_):
                            hits.append((f, an, bn))
            print("OFFRESULT", sex, clip, pose, it, "main side:", hits[:10] or "PASS", len(hits), flush=True)

# ---------------------------------------------------------------- preview frames: front and side, main hand with the sword
if opt.get("render"):
    clip = opt["render"]; n = int(opt.get("n", 13)); out = opt["frames"]
    os.makedirs(out, exist_ok=True)
    for label, pose, it in (("torch", "torch", "torch"), ("focus", "focus", "spell_focus"), ("book", "palm", "spellbook")):
        N0 = made[clip, pose][3]
        sword_keys(N0, src[clip + "__1h"]); N = show(clip, pose)
        for o in bpy.data.objects:
            if o.type == "MESH" and o is not rig.body:
                o.hide_render = o not in (OBJ[it], OBJ["sword"])
        for vn, dv in (("front", (0, -1, 0.12)), ("side", (1, 0, 0.12))):          # side: from the off hand
            rig.camera(Vector(dv), 2.8, Vector((0, -0.2, 1.12)), res=(270, 300))
            sc.display.render_aa = "OFF"; sc.display.shading.show_shadows = False; sc.display.shading.show_cavity = False
            sc.view_settings.view_transform = "Standard"
            for i in range(n):
                fr = (N - 1) * i / n
                sc.frame_set(int(fr), subframe=fr - int(fr))
                sc.render.filepath = f"{out}/{label}_{sex}_{vn}_{i:03d}.png"
                bpy.ops.render.render(write_still=True)
