"""fit_hair: place a Meshy hair GLB on the body's head, push it out of the scalp, weight it, make its _hat shape.

blender -b --factory-startup --python tools/blender/char_pipeline/fit_hair.py -- <sex> <style> [--prep]

Reads  source/hair/hair_<sex>_<style>.glb  (never written)
       working/body_ref.blend, working/outfit_*_fit.blend (headband = the hat envelope, optional)
Rules  hair_rules.json [<sex>_<style>]
Writes working/hair_<style>_dec.blend   (decimated copy, cached: --prep remakes it)
       working/hair_<style>_rigged.blend (object hair_<sex>_<style>, parented to rig_<sex>, shape key "hat")
       working/hair_<style>.json, preview/hair_<style>_<view>.png
"""
import bpy, bmesh, sys, os, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
import fit_outfit_lib as F
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

a = C.args()
sex, style = a[0], a[1]
P = C.paths(sex)
RULES = json.load(open(os.path.join(os.path.dirname(__file__), "hair_rules.json")))
R = RULES.get(f"{sex[0]}_{style}", {})
SRC = f"{P['source']}/hair/hair_{sex[0]}_{style}.glb"
if os.path.exists(f"{P['working']}/hair_src/hair_{sex[0]}_{style}.glb"):     # cut from a sheet by split_hair.py
    SRC = f"{P['working']}/hair_src/hair_{sex[0]}_{style}.glb"
DEC = f"{P['working']}/hair_{style}_dec.blend"
NAME = f"hair_{sex[0]}_{style}"


def prep():
    """Decimate the source to ~target faces once; keep it as the working copy."""
    C.clean_scene()
    objs = [o for o in C.import_glb(SRC) if o.type == "MESH"]
    o = objs[0]
    o.name = NAME
    n0 = len(o.data.polygons)
    target = R.get("faces", 300000)
    m = o.modifiers.new("dec", "DECIMATE")
    m.decimate_type = "COLLAPSE"
    m.ratio = min(1.0, target / n0)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier="dec")
    print("DEC", n0, "->", len(o.data.polygons))
    bpy.ops.wm.save_as_mainfile(filepath=DEC, compress=True)


if "--prep" in a or not os.path.exists(DEC):
    prep()
    if "--prep" in a:
        bpy.ops.wm.open_mainfile(filepath=DEC)
        o = bpy.data.objects[NAME]
        mn, mx = C.world_bbox([o])
        C.setup_preview(res=(400, 600), color="MATERIAL")
        for v in ("front", "left", "back", "iso"):
            C.shoot(f"{P['working']}/preview/hair_{style}_src_{v}.png", (mn + mx) / 2, C.VIEWS[v], (mx - mn).length * 0.8)
        sys.exit(0)


# ---------------------------------------------------------------- fit
bpy.ops.wm.open_mainfile(filepath=P["working"] + "/body_ref.blend")
rig = bpy.data.objects[f"rig_{sex[0]}"]; body = bpy.data.objects[f"body_{sex[0]}"]
with bpy.data.libraries.load(DEC) as (src, dst):
    dst.objects = [NAME]
hair = dst.objects[0]; bpy.context.scene.collection.objects.link(hair)
H0 = F.getco(hair)
report = {"faces": len(hair.data.polygons)}

# scalp: head-weighted body skin, minus the face (front, below the hairline)
bco = F.getco(body)
gi = body.vertex_groups[C.PREFIX + "Head"].index
hw = np.zeros(len(bco))
for v in body.data.vertices:
    for g in v.groups:
        if g.group == gi: hw[v.index] = g.weight
head = bco[hw > 0.5]
hmn, hmx = head.min(0), head.max(0)
hc = (hmn + hmx) / 2
fr = R.get("face_cut", {"front": 0.045, "below_top": 0.07})
scalp = head[~((head[:, 1] < hmn[1] + fr["front"]) & (head[:, 2] < hmx[2] - fr["below_top"]))]
scalp = scalp[scalp[:, 2] > hmn[2] + R.get("scalp_above", 0.06)]
rng = np.random.default_rng(1)
S = scalp[rng.choice(len(scalp), min(800, len(scalp)), replace=False)]
print("HEAD", hmn.round(3), hmx.round(3), "scalp pts", len(scalp))
report["head_bbox"] = [C.v3(hmn), C.v3(hmx)]

bm = bmesh.new(); bm.from_mesh(hair.data); bm.normal_update()
HB = BVHTree.FromBMesh(bm); bm.free()
gap = R.get("gap", 0.003)


def rotx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def sdist(pts_h, maxd=1.0):
    out = np.empty(len(pts_h))
    for i, p in enumerate(pts_h):
        loc, n, _, d = HB.find_nearest(Vector(p), maxd)
        if loc is None: out[i] = maxd; continue
        out[i] = d if (Vector(p) - loc).dot(n) >= 0 else -d
    return out


def cost(x, pts=S):
    s, ty, tz, pitch, tx = x
    t = np.array([tx, ty, tz])
    h = (rotx(-pitch) @ ((pts - t) / s).T).T
    d = sdist(h) * s
    e = np.where(d < 0, (40 * d) ** 2 + 0.01, np.minimum((d - gap) ** 2, 0.02 ** 2))
    e.sort()
    return float(e[: int(len(e) * 0.7)].mean() + e[e > 0.01].size * 1e-6)


pl = R.get("place")
if pl is None:
    best = None
    # scales to try: the hair about 1.2x the head's width (a sheet's styles come in any size)
    s_auto = 1.2 * (hmx[0] - hmn[0]) / max(np.ptp(H0[:, 0]), 1e-6)
    print("SCALE TRY from width", round(float(s_auto), 4))
    for s in R.get("scale_try", [s_auto * k for k in (0.85, 0.95, 1.05, 1.15)]):
        for cy in np.arange(-0.4, 0.41, 0.05):
            for cz in np.arange(-0.25, 0.51, 0.05):
                t = hc - s * np.array([0, cy, cz])
                x = [s, t[1], t[2], 0.0, t[0]]
                c = cost(x, S[::4])
                if best is None or c < best[0]: best = (c, x)
    x = list(best[1]); steps = [0.01, 0.01, 0.01, math.radians(2), 0.005]
    cbest = cost(x)
    for it in range(60):
        improved = False
        for k in range(5):
            if k == 0 and R.get("scale_fixed"): continue      # a sheet's styles share the head size of its short styles
            for sgn in (1, -1):
                y = list(x); y[k] += sgn * steps[k]
                c = cost(y)
                if c < cbest: x, cbest, improved = y, c, True
        if not improved:
            steps = [st * 0.5 for st in steps]
            if steps[0] < 0.0005: break
    pl = {"scale": round(x[0], 4), "t": [round(x[4], 4), round(x[1], 4), round(x[2], 4)], "pitch_deg": round(math.degrees(x[3]), 2)}
    print("PLACE", pl, "cost", cbest)
report["place"] = pl
s = pl["scale"]; t = np.array(pl["t"]); Rp = rotx(math.radians(pl["pitch_deg"]))
W0 = t + s * (Rp @ H0.T).T
# volume: keep the layer on the scalp, pull the rest in toward the head (thickness and length x k)
vol = next((float(x.split("=", 1)[1]) for x in a if x.startswith("--volume=")), R.get("volume", 1.0))
if vol != 1.0:
    ax = np.array(R.get("head_axes", (0.91 * (hmx - hmn) / 2).tolist()))   # head ellipsoid (semi-axes) at hc (female: .088 .105 .100)
    d = W0 - hc; r = np.linalg.norm(d, axis=1); u = d / np.maximum(r, 1e-9)[:, None]
    Rh = 1.0 / np.sqrt(((u / ax) ** 2).sum(1))                        # ellipsoid radius along each direction
    r0 = Rh + R.get("volume_keep", 0.012)                              # the scalp layer stays as it is
    r2 = np.where(r > r0, r0 + (r - r0) * vol, r)
    if "--keep-length" in a or R.get("volume_keep_length"):   # slimmer only: hair below the head keeps its length
        f = r2 / np.maximum(r, 1e-9)
        d2 = d * f[:, None]
        below = d[:, 2] < 0
        d2[below, 2] = d[below, 2]
        W0 = hc + d2
    else:
        W0 = hc + u * r2[:, None]
    report["volume"] = vol
F.setco(hair, W0)
if "--preview" in a:
    mat = bpy.data.materials.new("hair_prev"); mat.diffuse_color = (0.42, 0.27, 0.15, 1)
    hair.data.materials.clear(); hair.data.materials.append(mat)
    C.setup_preview(res=(400, 500), color="MATERIAL")
    tag = f"vol{int(round(vol * 100))}" + ("_long" if "--keep-length" in a else "")
    for v in ("front", "left", "back", "iso"):
        C.shoot(f"{P['working']}/preview/hair_{style}_{tag}_{v}.png", Vector(hc) + Vector((0, 0, -0.12)), C.VIEWS[v], 0.75)
    sys.exit(0)


# ---------------------------------------------------------------- push out of the body (head, neck, shoulders)
# collide with the body and with the shirt as worn (hair lies over the collar and shoulders)
OUT_FIT = f"{P['working']}/outfit_{R.get('outfit', 'common')}_fit.blend"
worn = {}
if os.path.exists(OUT_FIT):
    with bpy.data.libraries.load(OUT_FIT) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith(f"{sex[0]}_chest_") or n.startswith(f"{sex[0]}_head_")]
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o); o.parent = None
        o.modifiers.clear(); worn[o.name.split("_")[1]] = o


def body_bvh():
    bm = bmesh.new()
    for o in [body] + [worn[k] for k in ("chest",) if k in worn]:
        b2 = bmesh.new(); b2.from_mesh(o.data); b2.transform(o.matrix_world)
        tmp = bpy.data.meshes.new("_t"); b2.to_mesh(tmp); b2.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    bm.normal_update(); t = BVHTree.FromBMesh(bm); bm.free(); return t


BB = body_bvh()


def body_sd(co, maxd=0.05):
    sd = np.full(len(co), np.inf); nrm = np.zeros((len(co), 3))
    for i, c in enumerate(co):
        loc, n, _, d = BB.find_nearest(Vector(c), maxd)
        if loc is None: continue
        sd[i] = d if (Vector(c) - loc).dot(n) >= 0 else -d; nrm[i] = n
    return sd, nrm


def face_clear(fc):
    """r20 (owner 2026-12-14 bare-head review: male shaggy fringe clump over the forehead and eye, male long covering
    the eyes). In the face zone (|x| < `half_width` m of the middle, front half of the head, lower than `below_top` m
    under the top of the head) hair lying inside the skin by more than `inside` m is deleted rather than pushed out
    (pushing bunched it into one clump); with `brow` (m under the top) everything in that zone lower than the brow
    and in front of the face is cut too, like a fringe trimmed above the eyes. Bits left hanging loose (islands with
    no vertex above the brow) are dropped."""
    co_ = F.getco(hair); sd_, _ = body_sd(co_)
    zone = (np.abs(co_[:, 0] - hc[0]) < fc["half_width"]) & (co_[:, 1] < hc[1]) & (co_[:, 2] < hmx[2] - fc.get("below_top", 0.03))
    kill = zone & (sd_ < -fc.get("inside", 0.002))
    bz = hmx[2] - fc["brow"] if "brow" in fc else None
    if bz is not None:
        kill |= zone & (co_[:, 2] < bz) & (co_[:, 1] < hmn[1] + fc.get("front", 0.05))
    bm_ = bmesh.new(); bm_.from_mesh(hair.data); bm_.verts.ensure_lookup_table()
    bmesh.ops.delete(bm_, geom=[bm_.verts[i] for i in np.nonzero(kill)[0]], context="VERTS")
    bm_.verts.ensure_lookup_table(); seen = set(); loose = []
    top_ = hmx[2] - fc.get("loose_above", fc.get("brow", 0.10))
    for v in bm_.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            x = st.pop(); comp.append(x)
            for e_ in x.link_edges:
                w = e_.other_vert(x)
                if w.index not in seen: seen.add(w.index); st.append(w)
        cz = [x.co.z for x in comp]
        cy = [x.co.y for x in comp]; cx = [abs(x.co.x - hc[0]) for x in comp]
        if max(cz) < top_ and min(cy) < hc[1] and min(cx) < fc["half_width"] and len(comp) < fc.get("loose_max", 4000):
            loose.extend(comp)
    bmesh.ops.delete(bm_, geom=loose, context="VERTS")
    bm_.to_mesh(hair.data); bm_.free(); hair.data.update()
    return {"deleted_inside_or_below_brow": int(kill.sum()), "dropped_loose": len(loose), "left_verts": len(hair.data.vertices)}


if R.get("face_clear"):
    report["face_clear"] = face_clear(R["face_clear"]); print("FACE-CLEAR", report["face_clear"])
    W0 = F.getco(hair)
pc = R.get("push", {})
clr = pc.get("clearance", 0.003)
co = W0.copy()
e, lab = F.adjacency(hair, co, pc.get("link", 0.006))
n = len(co); deg = np.bincount(e.reshape(-1), minlength=n).astype(float); deg[deg == 0] = 1
sd, nrm = body_sd(co)
report["inside_before"] = int((sd < 0).sum()); report["under_clear_before"] = int((sd < clr).sum())
D = np.zeros_like(co)
for rnd in range(pc.get("rounds", 4)):
    need = np.where(sd < clr, clr - sd, 0.0); viol = need > 0
    if not viol.any(): break
    D[viol] += nrm[viol] * need[viol, None]
    vi = np.nonzero(viol)[0]; nv = nrm[vi]; pd = np.einsum("ij,ij->i", D[vi], nv)
    for _ in range(pc.get("smooth", 30)):
        acc = np.zeros_like(D)
        np.add.at(acc, e[:, 0], D[e[:, 1]]); np.add.at(acc, e[:, 1], D[e[:, 0]])
        Dn = 0.5 * D + 0.5 * acc / deg[:, None]
        pn = np.einsum("ij,ij->i", Dn[vi], nv); short = pn < pd
        Dn[vi[short]] += nv[short] * (pd - pn)[short, None]
        D = Dn
    sd, n2 = body_sd(co + D); nrm = np.where(np.isinf(sd)[:, None], nrm, n2)
co = co + D
F.setco(hair, co)
mv = np.linalg.norm(D, axis=1)
report.update(inside_after=int((sd < 0).sum()), under_clear_after=int((sd < clr * 0.5).sum()),
              max_move=round(float(mv.max()), 4), mean_move=round(float(mv.mean()), 5),
              moves_over_1cm=int((mv > 0.01).sum()), worst_at=[C.v3(co[i], 3) for i in np.argsort(-mv)[:3]])
print("PUSH", {k: report[k] for k in ("inside_before", "inside_after", "max_move", "moves_over_1cm", "worst_at")})

# ---------------------------------------------------------------- weights
# scalp: Head; hair lying on the neck, back and shoulders: the weights of the body skin under it
# (so it moves with the back when the head tilts), blended by height between the two.
J = {b.name[len(C.PREFIX):]: np.array(b.head_local) for b in rig.data.bones}
wr = R.get("weights", {})
allow = wr.get("allow", ["Head", "Neck", "Spine2", "Spine1", "LeftShoulder", "RightShoulder"])
z_head = J["Head"][2] + wr.get("head_from", 0.03)          # fully Head above this
z_low = J["Neck"][2] + wr.get("body_below", 0.0)           # fully body weights below this
bidx = {body.vertex_groups[C.PREFIX + n].index: k for k, n in enumerate(allow) if C.PREFIX + n in body.vertex_groups}
BW = np.zeros((len(bco), len(allow)))
for v in body.data.vertices:
    for g in v.groups:
        k = bidx.get(g.group)
        if k is not None: BW[v.index, k] = g.weight
from mathutils.kdtree import KDTree
kd = KDTree(len(bco))
for i, c in enumerate(bco): kd.insert(c, i)
kd.balance()
def ss(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
fh = ss((co[:, 2] - z_low) / (z_head - z_low))
Wt = np.zeros((len(co), len(allow)))
for i, c in enumerate(co):
    if fh[i] >= 1: continue
    acc = np.zeros(len(allow)); ws = 0.0
    for (_, j, d) in kd.find_n(c, 6):
        w = 1.0 / (d + 0.005); acc += w * BW[j]; ws += w
    Wt[i] = acc / max(ws, 1e-9)
Wt[Wt.sum(1) < 1e-6, allow.index("Neck")] = 1.0
Wt /= Wt.sum(1, keepdims=True)
Wt = (1 - fh)[:, None] * Wt
Wt[:, allow.index("Head")] += fh
for _ in range(wr.get("smooth", 20)):           # strands move as one
    acc = np.zeros_like(Wt)
    np.add.at(acc, e[:, 0], Wt[e[:, 1]]); np.add.at(acc, e[:, 1], Wt[e[:, 0]])
    Wt = 0.5 * Wt + 0.5 * acc / deg[:, None]
Wt[Wt < 0.02] = 0
Wt /= Wt.sum(1, keepdims=True)
hair.vertex_groups.clear()
for k, bn in enumerate(allow):
    g = hair.vertex_groups.new(name=C.PREFIX + bn)
    for wv in np.unique(np.round(Wt[:, k], 2)):
        if wv <= 0: continue
        idx = np.nonzero(np.round(Wt[:, k], 2) == wv)[0].tolist()
        g.add(idx, float(wv), "REPLACE")
report["weights"] = {bn: round(float(Wt[:, k].mean()), 3) for k, bn in enumerate(allow)}
print("WEIGHTS", report["weights"])

# ---------------------------------------------------------------- "hat": hair pressed under headgear (shape key)
hat_moved = 0
# every fitted headgear (all outfits): ONE "hat" shape that fits under all of them (the game has one _hat layer).
# A piece that covers the crown (helmet, hood) counts by its convex hull: hair stays inside the cage, not through its gaps.
import glob
gear = []
for fpath in sorted(glob.glob(f"{P['working']}/outfit_*_fit.blend")):
    with bpy.data.libraries.load(fpath) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith(f"{sex[0]}_head_")]
    for o in dst.objects:
        if o is None: continue
        bpy.context.scene.collection.objects.link(o); o.parent = None; o.modifiers.clear(); gear.append(o)
hat_bvhs = []
mesh_bvhs = {}
gsolid = {}
for g in gear:
    bm = bmesh.new(); bm.from_mesh(g.data); bm.transform(g.matrix_world)
    gz = max(v.co.z for v in bm.verts)
    hull = gz > hmx[2] - 0.01 and min(v.co.z for v in bm.verts) < hmx[2] - 0.08
    solid = 0.0
    if hull:
        # how solid is the shell: rays from the head centre over the upper head, hitting the real mesh near the hull
        bm.normal_update(); MB = BVHTree.FromBMesh(bm)
        hb_ = bmesh.new(); hb_.from_mesh(g.data); hb_.transform(g.matrix_world)
        rh = bmesh.ops.convex_hull(hb_, input=hb_.verts[:])
        bmesh.ops.delete(hb_, geom=list({x for x in rh["geom_interior"] + rh["geom_unused"] if isinstance(x, bmesh.types.BMVert)}), context="VERTS")
        HBv = BVHTree.FromBMesh(hb_); hb_.free()
        rr = np.random.default_rng(3); dirs = rr.normal(size=(600, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]
        dirs = dirs[dirs[:, 2] > -0.1]
        n_h = n_m = 0
        for d_ in dirs:
            h1 = HBv.ray_cast(Vector(hc), Vector(d_), 1.0)
            if h1[0] is None: continue
            n_h += 1
            h2 = MB.ray_cast(Vector(hc), Vector(d_), h1[3] + 0.005)
            if h2[0] is not None and h1[3] - h2[3] < 0.03: n_m += 1
        solid = n_m / max(n_h, 1)
    mesh_bvhs[g.name] = BVHTree.FromBMesh(bm)          # the piece's real surface (per-piece "on_" key, owner 2026-12-13)
    if hull:
        res = bmesh.ops.convex_hull(bm, input=bm.verts[:])
        bmesh.ops.delete(bm, geom=list({x for x in res["geom_interior"] + res["geom_unused"] if isinstance(x, bmesh.types.BMVert)}), context="VERTS")
    bm.normal_update(); hat_bvhs.append((g.name, BVHTree.FromBMesh(bm), hull)); bm.free()
    gsolid[g.name] = round(float(solid), 3)
print("HAT GEAR", [(n, h) for n, _, h in hat_bvhs], "solid", gsolid)
def make_key(kname, bvhs, reach, hood=False, clr=None):
    """shape key `kname`: hair pressed under these headgear surfaces (rays from the head centre).
    hood=True (r20, owner 2026-12-14: "for hoods hair should be visible through the front opening only"): hair the
    piece does not cover and that is not in the face opening (direction from the head centre turned forward by more
    than `hood_front` of its length) is drawn inside the skull, where the head hides it."""
    hcfg = R.get("hat", {})
    ctr = Vector(hc) + Vector(hcfg.get("centre_offset", [0, 0, 0]))
    hclr = hcfg.get("clearance", 0.002) if clr is None else clr   # r20: deeper under thin draped cloth (f fancy veil)
    floor_ = hcfg.get("scalp_floor", 0.0015)      # pressed hair keeps at least this much over the skin
    Dh = np.zeros_like(co); need = np.zeros(len(co), bool); tucked = np.zeros(len(co), bool)
    hfront = hcfg.get("hood_front", 0.3)
    nobot = kname[3:] in R_SEX.get("on_no_floor", [])
    hco = co.copy()
    st = R_SEX.get("on_stretch", {}).get(kname[3:]) if kname.startswith("on_") else None
    if st:
        # male whimsical phase 2 (owner: no bald temples under a hat): the hair that stops at the ears is turned forward round
        # the head (azimuth from the front: a0 -> a1) between the ear and the brim, and laid on the scalp as a thin skin
        d_ = hco - np.array(ctr); az = np.arctan2(np.abs(d_[:, 0]), -d_[:, 1]); rho = np.hypot(d_[:, 0], d_[:, 1])
        a0, a1 = np.radians(st["a0"]), np.radians(st["a1"])
        f_ = np.where(az < a0, az * a1 / a0, a1 + (az - a0) * (np.pi - a1) / (np.pi - a0))
        zc = np.array(ctr)[2]
        we = ss((hco[:, 2] - (zc + st["z0"])) / (st["z1"] - st["z0"]))
        ws = ss((np.radians(st["back_a"]) - az) / np.radians(st["back_w"]))      # sides yes, the back keeps its volume
        az2 = az + we * (f_ - az)
        n_ = 0
        for i in np.nonzero(we > 0.01)[0]:
            sx = 1.0 if d_[i, 0] >= 0 else -1.0
            dz_ = st.get("lift", 0.0) * float(ss((hco[i, 2] - zc - st["z2"]) / (st["z3"] - st["z2"])))   # the top edge rises to the brim
            dirn = Vector((sx * rho[i] * math.sin(az2[i]), -rho[i] * math.cos(az2[i]), d_[i, 2] + dz_)).normalized()
            c0 = Vector(hco[i]); v0 = c0 - ctr; L0 = v0.length
            s0 = BB.ray_cast(ctr, v0 / L0, 1.0); s1 = BB.ray_cast(ctr, dirn, 1.0)
            if s0[0] is None or s1[0] is None: continue
            t_ = max(L0 - s0[3], 0.0015); t_ = t_ + ws[i] * we[i] * (min(t_, st["thick"]) - t_)
            hco[i] = np.array(ctr + dirn * (s1[3] + t_)); n_ += 1
        print("STRETCH", kname, "moved", n_)
    for i, c in enumerate(hco):
        v = Vector(c) - ctr; L = v.length
        if L < 1e-6: continue
        hd = None
        for _, BH, _h_ in bvhs:
            hit = BH.ray_cast(ctr, v / L, L)
            if hit[0] is None or L - hit[3] > reach: continue   # band: hair far out (the ponytail) stays
            if _h_ and nobot and hit[1].z < -0.5: continue      # a wide brim's hull has a floor under the nape: not a cover
            hd = hit[3] if hd is None else min(hd, hit[3])
        nape = hood and c[2] < J["Head"][2] + hcfg.get("hood_nape", 0.0) and c[1] > hc[1]   # hair hanging at the nape
        if hd is None and hood and v.y / L > -hfront and (nape or not any(BH.ray_cast(ctr, v / L, 2.0)[0] is not None for _, BH, _h in bvhs)):
            # (only hair in a direction the hood does not cover at all: hair already inside the hood stays)
            sh = BB.ray_cast(ctr, v / L, 1.0)
            inner = (sh[3] * 0.5) if sh[0] is not None else 0.03
            Dh[i] = np.array(v / L) * (inner - L); need[i] = True; tucked[i] = True
            continue
        if hd is None: continue
        target = max(hd - hclr, 0.0)
        # owner 2026-12-13 ("the hair must not get cut out and show bald spots"): never below the scalp
        sh = BB.ray_cast(ctr, v / L, 1.0)
        if sh[0] is not None: target = max(target, sh[3] + floor_)
        Dh[i] = np.array(v / L) * (target - L); need[i] = True
    vi = np.nonzero(need)[0]; pd = Dh[vi].copy()
    for _ in range(R_SEX.get("on_smooth", {}).get(kname[3:], hcfg.get("smooth", 25))):
        acc = np.zeros_like(Dh)
        np.add.at(acc, e[:, 0], Dh[e[:, 1]]); np.add.at(acc, e[:, 1], Dh[e[:, 0]])
        Dh = 0.5 * Dh + 0.5 * acc / deg[:, None]
        Dh[vi] = pd                     # covered hair stays under the gear; the rest follows smoothly
    # the smoothing drags free hair along with the pressed hair: none of it may end up inside the head either
    nq = hco + Dh; pinned = 0
    for i in np.nonzero((np.linalg.norm(Dh, axis=1) > 1e-5) & ~tucked)[0]:
        v = Vector(nq[i]) - ctr; L = v.length
        if L < 1e-6: continue
        sh = BB.ray_cast(ctr, v / L, 1.0)
        if sh[0] is not None and L < sh[3] + floor_:
            nq[i] = np.array(ctr + v / L * (sh[3] + floor_)); pinned += 1
    Dh = nq - co
    if not hair.data.shape_keys: hair.shape_key_add(name="Basis")
    k = hair.shape_key_add(name=kname); k.data.foreach_set("co", (co + Dh).reshape(-1).astype(np.float32))
    report[kname] = {"covered": int(need.sum()), "tucked_inside": int(tucked.sum()), "lifted_off_scalp": pinned, "max_in": round(float(np.linalg.norm(Dh, axis=1).max()), 4),
                     "gear": [n for n, _, _ in bvhs]}
    print(kname.upper(), report[kname])


# three kinds of headgear (the game picks the hair layer by the worn piece's kind):
#   band (open crown)            -> hair layer "_hat"  : hair pressed under the band only
#   helmet (covers the crown)    -> hair layer "_helm" : hair inside the helmet's hull, ponytail out the back
#   hood (cloth down to the shoulders) or closed helmet (shell > 70% solid) -> no hair layer (it hides the hair)
gname = lambda n: n.split(".")[0]
bands = [t for t in hat_bvhs if not t[2]]
helms, hoods, hood_on, scarf_on = [], [], [], []
R_SEX = RULES.get(f"{sex[0]}_headgear", {})
for t in hat_bvhs:
    if not t[2]: continue
    g = next(o for o in gear if o.name == t[0])
    gz = min((g.matrix_world @ v.co).z for v in g.data.vertices)
    closed = gsolid.get(t[0], 0) > R.get("hat", {}).get("closed_solid", 0.7)     # a closed helmet, not a cage
    hood = gz < J["Neck"][2] - 0.04 and gsolid.get(t[0], 0) > 0.45                 # cloth down past the neck
    if gname(t[0]) in R_SEX.get("hood_on", {}):     # r20 owner: hoods / scarves show the hair they leave open
        (hood_on if R_SEX["hood_on"][gname(t[0])] == "hood" else scarf_on).append(t); continue
    (hoods if hood or closed else helms).append(t)
if bands: make_key("hat", bands, R.get("hat", {}).get("reach", 0.035))
if helms: make_key("helm", helms, R.get("hat", {}).get("helm_reach", 0.035))   # an open cage: hair under its hull, the ponytail out
# owner 2026-12-13 (strict): NO hair may cover any head piece. Every piece the hair is not hidden under gets its own
# shape key "on_<piece>": hair pressed under that piece's REAL surface (and inside its hull when it covers the crown),
# with no reach limit, so no hair lies outside the piece wherever the piece is (the shared hat/helm keys only
# approximate the union of all pieces: the ponytail lay over the headband, hair over the leather helmet and the veil).
on_keys = []
for t in bands + helms:
    nm = t[0]; bv = [(nm, mesh_bvhs[nm], False)] + ([t] if t[2]  else [])   # a wide brim's hull is a disc under the nape
    make_key("on_" + gname(nm), bv, 10.0, clr=R_SEX.get("on_clearance", {}).get(gname(nm))); on_keys.append(gname(nm))
for t in hood_on + scarf_on:     # the piece's real surface plus its hull (a hood covers the crown)
    nm = t[0]; make_key("on_" + gname(nm), [(nm, mesh_bvhs[nm], False), t], 10.0, hood=t in hood_on,
                        clr=R_SEX.get("on_clearance", {}).get(gname(nm), 0.006)); on_keys.append(gname(nm))
report["headgear"] = {"on": on_keys, "hat": [gname(t[0]) for t in bands], "helm": [gname(t[0]) for t in helms], "hides_hair": [gname(t[0]) for t in hoods]}
hair["headgear"] = json.dumps(report["headgear"])
print("HEADGEAR", report["headgear"])
for o in list(worn.values()) + gear: bpy.data.objects.remove(o)

# hair colour zone: one material named for the zone (alpha marker 247 at voxelising)
mat = bpy.data.materials.get("zone_hair") or bpy.data.materials.new("zone_hair")
mat.diffuse_color = (0.42, 0.27, 0.15, 1)
hair.data.materials.clear(); hair.data.materials.append(mat)
hair["zone"] = "hair"; hair["slot"] = "hair"
hair.parent = rig; hair.matrix_parent_inverse = rig.matrix_world.inverted()
am = hair.modifiers.new("rig", "ARMATURE"); am.object = rig
bpy.ops.wm.save_as_mainfile(filepath=f"{P['working']}/hair_{style}_rigged.blend", compress=True)

mn, mx = C.world_bbox([hair, body])
C.setup_preview(res=(400, 500), color="MATERIAL")
for v in ("front", "left", "back", "iso"):
    C.shoot(f"{P['working']}/preview/hair_{style}_{v}.png", Vector(hc) + Vector((0, 0, -0.12)), C.VIEWS[v], 0.75)
C.save_json(f"{P['working']}/hair_{style}.json", report)
