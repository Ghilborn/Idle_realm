"""Clipping check for held items, and a search for the angle in the fist that keeps each item out of the body.

blender -b --python tools/blender/char_pipeline/hold_check.py -- <sex> [--items=sword,dagger] [--step=2]

Reads  items/working/held_<sex>.blend + held_<sex>.json (hold_items.py)
Writes items/working/hold_check_<sex>.json: per item, the penetration of the current hold and of every candidate
       turn of the item about its grip (degrees about the hold frame's Y = palm side axis, i.e. the blade swung
       between the thumb side and the knuckles; X = rolled toward the palm; flip = blade out of the other end of
       the fist), over every `step`-th frame of Combat_Stance, Walking, Run_03 and the item's own clip.

Penetration of a frame = deepest item point inside the body (m); an item PASSES when every frame is under TOL.
Owner 2026-12-12: a sword passed through her leg in Walking. No weapon may pass through the body, male or female.
"""
import bpy, sys, os, json, math
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

TOL = 0.006
a = C.args(); sex = a[0]; tag = sex[0]
opt = {k: v for k, v in (x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)}
step = int(opt.get("step", 2))
HERE = os.path.dirname(__file__); ROOT = "A:/IdleRealm/art_src/characters/items"
RULES = json.load(open(os.path.join(HERE, "items_rules.json")))["items"]
held = json.load(open(f"{ROOT}/working/held_{sex}.json"))
names = opt["items"].split(",") if "items" in opt else list(held)
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/working/held_{sex}.blend")
rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
for o in bpy.data.objects:
    if o.type == "MESH" and o is not body and o.name not in held: o.hide_viewport = True


def rot(ax, deg):
    return np.array(Matrix.Rotation(math.radians(deg), 3, ax))


def cands(name):
    it = RULES[name]
    if it["hold"] == "forearm":
        # shield: rolled about the forearm (item X) and turned in its own plane (item Y), the straps stay on the arm
        return [(0, y, x) for y in range(-45, 46, 15) for x in range(-60, 61, 15)]
    if it["hold"] not in ("R", "L"): return [(0, 0, 0)]
    if "wide" in opt:      # long weapons: a wider roll; both ends of the fist only where the owner allows it
        fl = (0,) if name in ("spear", "quarterstaff", "magic_staff", "bardiche") else (0, 180)
        return [(f, y, x) for f in fl for y in range(-120, 121, 15) for x in range(-60, 61, 20)]
    flips = (0, 180) if it.get("tip") == "down" or name in ("sword", "dagger") else (0,)
    return [(f, y, x) for f in flips for y in range(-120, 121, 15) for x in (-40, -20, 0, 20, 40)]


# item points in the item's own hold frame (sampled), rest matrices
pts = {}; Mrest = {}; Brest = {}
rng = np.random.default_rng(1)
for n in names:
    o = bpy.data.objects[n]
    v = np.array([vv.co[:] for vv in o.data.vertices])
    v = v[np.linalg.norm(v, axis=1) > 0.10]          # the handle inside the fist is meant to be in the hand
    pts[n] = v[rng.choice(len(v), min(int(opt.get('pts', 500)), len(v)), replace=False)]
    Mrest[n] = np.array(held[n]["matrix"])
    b = rig.data.bones[C.PREFIX + held[n]["bone"]]
    Brest[n] = np.array(rig.matrix_world @ b.matrix_local)
CAND = {n: cands(n) for n in names}
# turns are about the grip; a shield turns about the forearm, which runs 0.075 m off its back (item +Y, hold_items.py)
PIV = {n: (np.array([0.0, 0.075, 0.0]) if RULES[n]["hold"] == "forearm" else np.zeros(3)) for n in names}
RC = {n: [rot("Y", f) @ rot("Y", y) @ rot("X", x) for f, y, x in CAND[n]] for n in names}
pen = {n: np.zeros((len(CAND[n]), 0)).tolist() for n in names}
per = {n: [[] for _ in CAND[n]] for n in names}
frames_of = {}

clips = ["Combat_Stance", "Walking", "Run_03"]
for n in names:
    if RULES[n]["clip"] not in clips: clips.append(RULES[n]["clip"])
dg = bpy.context.evaluated_depsgraph_get()
for clip in clips:
    act = C.set_clip(rig, clip)
    if act is None: print("NO CLIP", clip); continue
    f0, f1 = map(int, act.frame_range)
    use = [n for n in names if clip in ("Combat_Stance", "Walking", "Run_03") or RULES[n]["clip"] == clip]
    for f in range(f0, f1 + 1, step):
        bpy.context.scene.frame_set(f); dg.update()
        ev = body.evaluated_get(dg); me = ev.to_mesh()
        mw = body.matrix_world
        bm_v = [mw @ v.co for v in me.vertices]
        T = BVHTree.FromPolygons(bm_v, [tuple(p.vertices) for p in me.polygons])
        ev.to_mesh_clear()
        for n in use:
            pb = rig.pose.bones[C.PREFIX + held[n]["bone"]]
            Bp = np.array(rig.matrix_world @ pb.matrix)
            W = Bp @ np.linalg.inv(Brest[n]) @ Mrest[n]          # item frame -> world at this frame
            R3 = W[:3, :3]; t = W[:3, 3]
            frames_of.setdefault(n, []).append(f"{clip}:{f}")
            zone = None
            if RULES[n]["hold"] in ("forearm", "palm"):
                # shield straps and grip go round the forearm, the book lies on the palm: touching there is meant
                bn = "LeftForeArm" if RULES[n]["hold"] == "forearm" else "LeftHand"
                zb = rig.pose.bones[C.PREFIX + bn]
                za = np.array(rig.matrix_world @ zb.head); zt = np.array(rig.matrix_world @ zb.tail)
                if bn == "LeftHand": zt = za + (zt - za) / max(np.linalg.norm(zt - za), 1e-6) * 0.10
                zone = (za, zt, 0.075 if bn == "LeftForeArm" else 0.06)
            for ci, Rc in enumerate(RC[n]):
                pv = PIV[n]
                q = ((pts[n] - pv) @ Rc.T + pv) @ R3.T + t
                if zone:
                    za, zt, zr = zone; dv = zt - za; u = np.clip(((q - za) @ dv) / (dv @ dv), 0, 1)
                    q = q[np.linalg.norm(q - (za + np.outer(u, dv)), axis=1) > zr]
                deep = 0.0
                for p in q:
                    loc, nrm, _, d = T.find_nearest(Vector(p), 0.08)
                    if loc is not None and (Vector(p) - loc).dot(nrm) < 0 and d > deep: deep = d
                per[n][ci].append(round(deep, 4))

        print("FRAME", clip, f, flush=True)

out = {}
for n in names:
    rows = []
    for ci, (fl, y, x) in enumerate(CAND[n]):
        d = np.array(per[n][ci])
        rows.append({"flip": fl, "y": y, "x": x, "worst": float(d.max()), "bad_frames": int((d > TOL).sum()),
                     "sum": float(np.clip(d - TOL, 0, None).sum())})
    cur = next(r for r in rows if r["flip"] == 0 and r["y"] == 0 and r["x"] == 0)
    best = min(rows, key=lambda r: (r["sum"], r["bad_frames"], abs(r["y"]) + abs(r["x"]) + r["flip"]))
    bi = rows.index(best); fr = frames_of[n]
    best["bad_at"] = [fr[i] for i, d in enumerate(per[n][bi]) if d > TOL]
    cur["bad_clips"] = sorted({fr[i].split(":")[0] for i, d in enumerate(per[n][rows.index(cur)]) if d > TOL})
    out[n] = {"current": cur, "best": best, "all": rows, "frames": len(per[n][0])}
    print("CHECK", sex, n, "now", "PASS" if cur["bad_frames"] == 0 else f"FAIL {cur['bad_frames']} frames worst {cur['worst']}",
          "| best", best["flip"], best["y"], best["x"], "PASS" if best["bad_frames"] == 0 else f"FAIL {best['bad_frames']} worst {best['worst']} at {best['bad_at'][:6]}", "| now bad in", cur["bad_clips"])
C.save_json(f"{ROOT}/working/hold_check_{sex}{opt.get('tag', '')}.json", out)
print("HOLD CHECK OK", len(out))
