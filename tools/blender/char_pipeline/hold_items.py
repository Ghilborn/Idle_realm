"""Put every sized item in the hero's hands (or on the forearm / back) and play its test clips.

blender -b --python tools/blender/char_pipeline/hold_items.py -- <sex> [--items=sword,bow] [--frames=6] [--res=260]

Reads  <sex>/working/body_ref.blend (bare body + rig), items/working/items_sized.blend, items_rules.json
Writes items/working/held_<sex>.blend (items parented to their bones), items/working/preview/hold_<sex>_<item>.png
       (compose_hold.py; top: rest close-ups front/left/top; below: Combat_Stance, Walking, Run_03 and the item's attack clip,
       front and iso rows), items/working/held_<sex>.json (the hold matrices)

Hand frame from the rest skeleton: hd = wrist -> middle knuckle, tb = thumb (normal to hd), palm = side the fingers
curl to. Item hold frame (size_items.py): +Z out of the thumb side, +X to the knuckles, origin at the grip.
"""
import bpy, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
import numpy as np
from mathutils import Matrix, Vector

a = C.args(); sex = a[0]; tag = sex[0]
opt = {k: v for k, v in (x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)}
nfr = int(opt.get("frames", 6)); res = int(opt.get("res", 260))
HERE = os.path.dirname(__file__); ROOT = "A:/IdleRealm/art_src/characters/items"
RULES = json.load(open(os.path.join(HERE, "items_rules.json")))["items"]
names = opt["items"].split(",") if "items" in opt else list(RULES)
P = C.paths(sex)
bpy.ops.wm.open_mainfile(filepath=P["working"] + "/body_ref.blend")
rig = bpy.data.objects[f"rig_{tag}"]
with bpy.data.libraries.load(f"{ROOT}/working/items_sized.blend") as (src, dst):
    dst.objects = [n for n in src.objects if n in names]
for o in dst.objects:
    bpy.context.scene.collection.objects.link(o)
B = lambda n: rig.matrix_world @ rig.data.bones[C.PREFIX + n].head_local
def nz(v): v = np.array(v, float); return v / np.linalg.norm(v)

def hand_frame(side):
    h = np.array(B(side + "Hand"))
    has = lambda n: C.PREFIX + side + n in rig.data.bones
    tip = np.array(B(side + "HandMiddle4")) if has("HandMiddle4") else None
    mid = np.array(B(side + "HandMiddle1")) if has("HandMiddle1") else h + 0.5 * (tip - h)   # no finger bones (male)
    hd = nz(mid - h)
    if has("HandIndex1") and has("HandPinky1"):
        # across the knuckles, pinky -> index: the thumb side of the fist. (The female thumb bone points mostly
        # palm-down: the blade came out of the palm, 2026-12-12.)
        tb = np.array(B(side + "HandIndex1")) - np.array(B(side + "HandPinky1"))
    else:
        tb = np.array([0.0, -1.0, 0.0])          # no finger bones (male): the thumb faces forward in the T-pose
    tb = nz(tb - tb.dot(hd) * hd)
    palm = np.cross(hd, tb) if side == "Left" else -np.cross(hd, tb)
    knuck = (np.mean([np.array(B(side + f"Hand{f}1")) for f in ("Index", "Middle", "Ring", "Pinky")], 0)
             if has("HandIndex1") else mid)
    grip = knuck + hd * 0.03 + palm * 0.025
    return hd, tb, palm, grip, h

def M_of(X, Z, origin):
    X = nz(X); Z = nz(Z - Z.dot(X) * X); Y = np.cross(Z, X)
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2], m[i][3] = X[i], Y[i], Z[i], origin[i]
    return m

rig.data.pose_position = "REST"; bpy.context.view_layer.update()
held = {}
for name in names:
    it = RULES[name]; o = bpy.data.objects[name]; hold = it["hold"]
    if hold in ("R", "L"):
        side = "Right" if hold == "R" else "Left"
        hd, tb, palm, grip, _ = hand_frame(side)
        X = -hd if it.get("string") == "back" else hd
        M = M_of(X, tb, grip); bone = side + "Hand"
    elif hold == "forearm":
        hd, tb, palm, grip, h = hand_frame("Left")
        fa = np.array(B("LeftForeArm")); c = (fa + h) / 2 - palm * 0.075
        # shield: up = thumb side, face (item -Y) away from the palm
        Z = tb; Y = palm; X = np.cross(Y, Z)
        M = M_of(X, Z, c); bone = "LeftForeArm"
    elif hold == "palm":
        hd, tb, palm, grip, h = hand_frame("Left")
        p = np.array([v.co[:] for v in o.data.vertices]); q = p - p.mean(0)
        w, V = np.linalg.eigh(q.T @ q); n_ = V[:, 0]
        if n_ @ np.array([0, -1, 1]) < 0: n_ = -n_                   # the pages' side
        # turn the item so its page normal n_ goes to the palm normal, its width (item X) along the hand
        Xi = np.array([1.0, 0, 0]); Xi = nz(Xi - Xi.dot(n_) * n_); Yi = np.cross(n_, Xi)
        Rl = np.array([Xi, Yi, n_]).T                                   # item basis (cols)
        Xw = nz(hd - hd.dot(palm) * palm); Yw = np.cross(palm, Xw); Rw = np.array([Xw, Yw, palm]).T
        Rm = Rw @ Rl.T
        c = (np.array(B("LeftHand")) + grip) / 2 + palm * 0.02
        M = Matrix.Identity(4)
        for i in range(3):
            for j in range(3): M[i][j] = Rm[i, j]
            M[i][3] = c[i]
        bone = "LeftHand"
    elif hold == "back":
        s2 = np.array(B("Spine2")); c = s2 + np.array([0, 0.175, 0.0])      # 2.5 cm further out: it touched the back (hold_check)
        Z = nz([-0.35, 0, 1]); Y = np.array([0, -1.0, 0]); X = np.cross(Y, Z)
        M = M_of(X, Z, c); bone = "Spine2"
    ht = it.get("hold_turn")
    if isinstance(ht, dict) and sex in ht: ht = ht[sex]      # per body: {"female": {...}, "male": {...}}
    # a list of turns is applied in order: hold_check.py searches relative to the current hold, so a later
    # search's best is added after the turns already set (2026-12-12)
    for t in (ht if isinstance(ht, list) else [ht] if ht else []):
        # the item turned about its grip so it clears the body in every test frame (hold_check.py, owner 2026-12-12):
        # flip and y about the hold frame's Y (blade swung between thumb side and knuckles), x rolled toward the palm
        import math
        Rc = (Matrix.Rotation(math.radians(t.get("flip", 0) + t.get("y", 0)), 4, "Y")
              @ Matrix.Rotation(math.radians(t.get("x", 0)), 4, "X"))
        if hold == "forearm":        # a shield turns about the forearm, 0.075 m behind its centre (item +Y)
            Tp = Matrix.Translation((0, 0.075, 0)); M = M @ Tp @ Rc @ Tp.inverted()
        else:
            M = M @ Rc
    if it.get(f"scale_{sex}"):      # a smaller size for one body (female shields, review pass 1): about the grip
        M = M @ Matrix.Scale(it[f"scale_{sex}"], 4)
    o.parent = rig; o.parent_type = "BONE"; o.parent_bone = C.PREFIX + bone
    o.matrix_world = M
    held[name] = {"bone": bone, "matrix": [list(r) for r in M]}
rig.data.pose_position = "POSE"; bpy.context.view_layer.update()
C.save_json(f"{ROOT}/working/held_{sex}.json", held)
bpy.ops.wm.save_as_mainfile(filepath=f"{ROOT}/working/held_{sex}.blend", compress=True)

sc = bpy.context.scene
C.setup_preview(res=(res, int(res * 1.5)), color="TEXTURE")
tmp = f"{ROOT}/working/preview/_hold_tmp"; os.makedirs(tmp, exist_ok=True)
items = {n: bpy.data.objects[n] for n in names}
manifest = {}
for name in names:
    for n2, o in items.items(): o.hide_render = n2 != name
    it = RULES[name]
    rows = []
    # rest close-ups round the holding bone
    C.rest(rig); bpy.context.view_layer.update()
    bone = held[name]["bone"]
    # aim at the middle of the item and its holding bone together (the bone head alone left the item off frame)
    from mathutils import Vector
    bb = [items[name].matrix_world @ Vector(c) for c in items[name].bound_box]
    ic = sum(bb, Vector()) / 8
    tgt = (ic + rig.matrix_world @ rig.pose.bones[C.PREFIX + bone].head) / 2
    oc = max(0.6, it["length"] * 1.25)
    row = []
    for v in ("front", "left", "back", "iso"):
        pth = f"{tmp}/{name}_rest_{v}.png"; C.shoot(pth, tgt, C.VIEWS[v], oc, res=(res * 2, res * 2)); row.append(pth)
    rows.append(("rest", row))
    for clip in ["Combat_Stance", "Walking", "Run_03", it["clip"]]:
        act = C.set_clip(rig, clip); f0, f1 = act.frame_range
        for v in ("front", "iso"):
            row = []
            for i in range(nfr):
                fr = f0 + (f1 - f0) * i / nfr; sc.frame_set(int(fr), subframe=fr - int(fr))
                hips = rig.matrix_world @ rig.pose.bones[C.PREFIX + "Hips"].head
                pth = f"{tmp}/{name}_{clip}_{v}_{i}.png"
                C.shoot(pth, Vector((hips.x, hips.y, 1.0)), C.VIEWS[v], 2.6, res=(res, int(res * 1.5))); row.append(pth)
            rows.append((f"{clip} {v}", row))
    manifest[name] = rows
    print("HOLD", sex, name)
C.save_json(f"{tmp}/manifest_{sex}.json", manifest)
print("HOLD ITEMS OK")
