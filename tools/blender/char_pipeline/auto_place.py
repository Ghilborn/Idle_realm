"""auto_place: solve where each split garment goes on the body and write its fit rules (no hand tuning).

blender -b --factory-startup --python tools/blender/char_pipeline/auto_place.py -- <sex> <outfit> [--only=piece,..]

Reads  working/outfit_<outfit>_split.blend, working/body_ref.blend, fit_rules.json [<tag>_common] (slot defaults)
Writes fit_rules.json [<tag>_<outfit>] : per piece  base {src, dst, scale, rot}  and  limbs (sleeves, trouser legs)
       working/outfit_<outfit>_autoplace.json : the solve's costs per piece

How: a piece is placed by  world = dst + s * R @ (p - src).  s, dst and R (rotation vector) are searched so the
body skin of the piece's region (chest: torso; legs: pelvis; feet: foot + low shin ...) lies just inside the
garment, `gap` off its inner face (signed distance, trimmed mean so skin the garment does not cover is ignored;
skin outside the garment costs a lot).  Then each limb (sleeve, trouser leg) is turned about its joint (shoulder,
hip) the same way with the arm / leg skin.  The slot's other rules (push, hides, tucks, slim ...) are copied
from the <tag>_common entry with the names changed.
"""
import bpy, bmesh, sys, os, json, math, re
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
import fit_outfit_lib as F
from mathutils import Vector
from mathutils.bvhtree import BVHTree

a = C.args()
sex, outfit = a[0], a[1]
tag = sex[0]
only = next((x.split("=", 1)[1].split(",") for x in a if x.startswith("--only=")), None)
P = C.paths(sex)
HERE = os.path.dirname(__file__)
RULES_PATH = C.rules_file("fit_rules.json")
RULES = json.load(open(RULES_PATH))
HIP_BELT_TOP = 0.04    # female belts: the band's top this far over the hip joint (owner 2026-12-12: on the hips)
HIP_BELT_GAP = 0.012   # band inner face off the hip skin (cloth under it is pushed by fit_outfit)
CUFF_OVER = 0.025       # a glove's opening reaches this far back past the wrist joint
COMMON = RULES[f"{tag}_common"]["pieces"]

# region of skin each slot is fitted to: bones (weight > 0.4) and a height window relative to joints
SLOT = {
    "chest": {"bones": ["Spine", "Spine1", "Spine2"], "gap": 0.006, "size": "torso"},
    "legs": {"bones": ["Hips", "LeftUpLeg", "RightUpLeg"], "zmax_joint": ["Spine", 0.0], "zmin_joint": ["LeftLeg", 0.12], "gap": 0.004},
    "waist": {"bones": ["Hips", "Spine"], "zmin_joint": ["LeftUpLeg", -0.06], "zmax_joint": ["Spine", 0.06], "gap": 0.012},
    "head": {"bones": ["Head"], "zmin_joint": ["Head", 0.03], "gap": 0.010},
    # the whole hand, fingers too: the male body's palm alone is ~100 vertices and lets a glove slide off past the fingers
    "hands": {"bones": ["Hand"] + [f"Hand{f}{i}" for f in ("Thumb", "Index", "Middle", "Ring", "Pinky") for i in (1, 2, 3, 4)],
              "gap": 0.003, "rot": True},
    "feet": {"bones": ["Foot", "ToeBase", "Toe_End", "Leg"], "zmax_joint": ["Foot", 0.10], "gap": 0.004},
}
LIMBS = {   # joint the limb turns about, skin bones, sheet axis it runs along, sign
    "chest": [("LeftArm", ["LeftArm", "LeftForeArm"], 0, 1), ("RightArm", ["RightArm", "RightForeArm"], 0, -1)],
    "legs": [("LeftUpLeg", ["LeftUpLeg", "LeftLeg"], 2, -1), ("RightUpLeg", ["RightUpLeg", "RightLeg"], 2, -1)],
}

bpy.ops.wm.open_mainfile(filepath=P["working"] + "/body_ref.blend")
rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
J = {b.name[len(C.PREFIX):]: np.array(b.head_local) for b in rig.data.bones}
bco = F.getco(body)
gw = {}
for g in body.vertex_groups:
    gw[g.name[len(C.PREFIX):]] = np.zeros(len(bco))
for v in body.data.vertices:
    for g in v.groups:
        gw[body.vertex_groups[g.group].name[len(C.PREFIX):]][v.index] = g.weight
with bpy.data.libraries.load(f"{P['working']}/outfit_{outfit}_split.blend") as (src, dst):
    dst.objects = [n for n in src.objects]
pieces = {o.name: o for o in dst.objects if o.type == "MESH"}
rng = np.random.default_rng(3)


def skirt_like(p, pc):
    """cloth between the knees at mid height: a skirt or robe, not trousers"""
    mid = (p[:, 2] > np.percentile(p[:, 2], 35)) & (p[:, 2] < np.percentile(p[:, 2], 45))
    return (np.abs(p[mid, 0] - pc[0]) < 0.02 * np.ptp(p[:, 2])).mean() > 0.02
PRIOR_W = 1e-3       # pull of the sheet's scale on the small pieces (one sheet = one scale, roughly)
SKIRT_TOP = 0.05     # skirt waistband above the Spine joint
SKIRT_HEM = 0.10     # metres above the floor: a long skirt clears the feet in the walk
R_LEG_LEN = 1.0      # metres from the trouser top to the hem (common trousers as hand-fitted: 0.957 x 1.046)


def region(bones, side=0, zmin=None, zmax=None, n=700):
    """body skin weighted (> 0.4) to any of these bones (names without the mixamorig: prefix, sided already)."""
    w = np.zeros(len(bco))
    for b in bones:
        if b in gw: w = np.maximum(w, gw[b])
    sel = w > 0.4
    if side: sel &= side * bco[:, 0] > 0.0
    if zmin is not None: sel &= bco[:, 2] > zmin
    if zmax is not None: sel &= bco[:, 2] < zmax
    pts = bco[sel]
    if len(pts) > n: pts = pts[rng.choice(len(pts), n, replace=False)]
    return pts


def palm_region(hn, side):
    return region([hn] + [f"{hn}Thumb{i}" for i in (1, 2, 3)] + [f"{hn}{f}1" for f in ("Index", "Middle", "Ring", "Pinky")], side)


def rodrigues(r):
    th = np.linalg.norm(r)
    if th < 1e-9: return np.eye(3)
    k = r / th; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K


def bvh_of(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); t = BVHTree.FromBMesh(bm); bm.free(); return t


def sdist(T, pts, maxd):
    out = np.empty(len(pts))
    for i, p in enumerate(pts):
        loc, n, _, d = T.find_nearest(Vector(p), maxd)
        if loc is None: out[i] = maxd; continue
        out[i] = d if (Vector(p) - loc).dot(n) >= 0 else -d
    return out


def cost_of(T, pts_sheet, s, gap, keep=0.75):
    """pts_sheet: body points mapped into the sheet; distances are scaled back to metres."""
    d = sdist(T, pts_sheet, 0.3 / s) * s
    e = np.where(d < 0, (30 * d) ** 2 + 0.004, np.minimum((d - gap) ** 2, 0.03 ** 2))
    e.sort()
    return float(e[: max(1, int(len(e) * keep))].mean())


bmB = bmesh.new(); bmB.from_mesh(body.data); bmB.normal_update(); BODY = BVHTree.FromBMesh(bmB); bmB.free()


def inside_cost(gw_pts):
    """garment points (world) inside the body: the garment must not sink into the skin."""
    d = np.empty(len(gw_pts))
    for i, g in enumerate(gw_pts):
        loc, n, _, dd = BODY.find_nearest(Vector(g), 0.1)
        d[i] = 0.1 if loc is None else (dd if (Vector(g) - loc).dot(n) >= 0 else -dd)
    return float(np.mean(np.minimum(d, 0.0) ** 2) * 900)


def rot_to(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b)
    v = np.cross(a, b); sn = np.linalg.norm(v); cs = float(np.clip(a.dot(b), -1, 1))
    if sn < 1e-9:
        if cs > 0: return np.eye(3)
        perp = np.cross(a, [1, 0, 0] if abs(a[0]) < 0.9 else [0, 1, 0]); perp /= np.linalg.norm(perp)
        return rodrigues(perp * math.pi)
    return rodrigues(v / sn * math.atan2(sn, cs))


def _rot24():
    out = []
    import itertools
    for perm in itertools.permutations(range(3)):
        for sg in itertools.product((1, -1), repeat=3):
            M = np.zeros((3, 3))
            for i in range(3): M[i, perm[i]] = sg[i]
            if np.linalg.det(M) > 0: out.append(M)
    return out


ROT24 = _rot24()


def svec(s, frame):
    """per-axis scale: x and y = s; z = s, or the frame's fixed height scale (legwear: length set apart from width)"""
    return np.array([s, s, frame.get("sz") or s])


def solve(T, pts, x0, steps, fixed=(), it=80, keep=0.75, gap=0.005, frame=None, G=None, prior=None, prior_w=PRIOR_W):
    """x = [s, tx, ty, tz, rx, ry, rz] ; world = t + s R (p - c)  ->  sheet = c + R^T (w - t) / s"""
    c = frame["c"]; R0 = frame["R0"]
    def to_sheet(x):
        R = rodrigues(np.array(x[4:7])) @ R0
        return c + ((pts - np.array(x[1:4])) @ R) / svec(x[0], frame)
    def f(x):
        c0 = cost_of(T, to_sheet(x), x[0], gap, keep)
        if G is not None:
            R = rodrigues(np.array(x[4:7])) @ R0
            c0 += inside_cost(np.array(x[1:4]) + ((G - c) * svec(x[0], frame)) @ R.T)
        if prior:
            c0 += prior_w * ((x[0] / prior - 1) / 0.1) ** 2
        return c0
    x = list(x0); best = f(x); st = list(steps)
    for _ in range(it):
        imp = False
        for k in range(len(x)):
            if k in fixed or st[k] == 0: continue
            for sg in (1, -1):
                y = list(x); y[k] += sg * st[k]
                cy = f(y)
                if cy < best: x, best, imp = y, cy, True
        if not imp:
            st = [v * 0.5 for v in st]
            if max(st[1:4]) < 0.0007: break
    return x, best


def ray_cover(T, xx, frame, P_, N_, maxd=0.10):
    """skin points P_ with normals N_ (world): rays out along the normal into the garment T (sheet space) for pose xx.
    Returns (coverage = share of rays that hit within maxd, median gap of the hits in metres or None).
    The fit cost cannot tell a garment far too small (it touches nothing, every distance capped) from a good fit:
    this can (female beggar top at 0.37 scale, 2026-12-12)."""
    R_ = rodrigues(np.array(xx[4:7])) @ frame["R0"]; sv = svec(xx[0], frame)
    gg = []
    for pw_, nw_ in zip(P_, N_):
        o_ = frame["c"] + ((pw_ + nw_ * 0.001 - np.array(xx[1:4])) @ R_) / sv
        d_ = (nw_ @ R_) / sv; L_ = np.linalg.norm(d_)
        h_ = T.ray_cast(Vector(o_), Vector(d_ / L_), maxd * L_)
        if h_[0] is not None: gg.append(h_[3] / L_)
    return len(gg) / max(1, len(P_)), (float(np.median(gg)) if gg else None)


def skin_normals(P_):
    return np.array([BODY.find_nearest(Vector(p))[1][:] for p in P_])


out_rules = {}
report = {}
ORDER = ["chest", "head", "hands", "feet", "legs", "waist"]     # well-held pieces first: they give the sheet's scale
names = sorted([n for n in pieces if n.split("_")[1] in ORDER], key=lambda n: (ORDER.index(n.split("_")[1]), n))   # neck / ring pieces (whimsical jewellery) are placed by hand in fit_rules
skirt_top = None
pair_s = {}
rerun = []
sheet_s = []          # scales of the big, well-held pieces: the sheet's own scale, a prior for the small ones
for name in names:
    if only and name not in only: continue
    if name in RULES.get(f"{tag}_{outfit}", {}).get("keep", []):
        # r10: a placement judged good is kept as it is (the head search restarts from the chest's scale and can land
        # elsewhere when the chest changes); corrections on top of it go in the piece's "post" (fit_outfit)
        print("AUTO KEEP", name); continue
    o = pieces[name]
    slot = name.split("_")[1]
    side = 1 if name.endswith(".L") else (-1 if name.endswith(".R") else 0)
    S = SLOT[slot]
    p = F.getco(o)
    T = bvh_of(o)
    ign = RULES.get(f"{tag}_{outfit}", {}).get("fit_ignore", {}).get(name)
    if ign:
        # loose parts hanging below `z_below` (sheet coords: a cape's panels) are left out of the placement maths;
        # the placement found for the rest is applied to the whole piece (the cape keeps its place on the sheet).
        bm_ = bmesh.new(); bm_.from_mesh(o.data); bm_.verts.ensure_lookup_table()
        part = np.full(len(bm_.verts), -1); zlo = []
        for v in bm_.verts:
            if part[v.index] >= 0: continue
            k = len(zlo); st = [v]; part[v.index] = k; idx = []
            while st:
                x_ = st.pop(); idx.append(x_.index)
                for e in x_.link_edges:
                    w = e.other_vert(x_)
                    if part[w.index] < 0: part[w.index] = k; st.append(w)
            zlo.append(min(p[i, 2] for i in idx))
        drop = np.array(zlo)[part] < ign["z_below"]
        keep_f = [f for f in bm_.faces if not drop[f.verts[0].index]]
        bm2 = bmesh.new(); vm = {}
        for f in keep_f:
            vs = []
            for v in f.verts:
                if v.index not in vm: vm[v.index] = bm2.verts.new(v.co)
                vs.append(vm[v.index])
            try: bm2.faces.new(vs)
            except ValueError: pass
        bm2.normal_update(); T = BVHTree.FromBMesh(bm2); bm2.free(); bm_.free()
        p = p[~drop]
        print("FIT-IGNORE", name, "parts", int(len(set(part[drop]))), "verts", int(drop.sum()))
    def jz(spec):
        if not spec: return None
        jn, off = spec
        if side and jn.startswith("Left") and side < 0: jn = "Right" + jn[4:]
        if side and not jn.startswith(("Left", "Right", "Hips", "Spine", "Head", "Neck")):
            jn = ("Left" if side > 0 else "Right") + jn
        return J[jn][2] + off
    bones = [("Left" if side > 0 else "Right") + b if side and not b.startswith(("Left", "Right", "Hips", "Spine")) else b for b in S["bones"]]
    pts = region(bones, side, jz(S.get("zmin_joint")), jz(S.get("zmax_joint")))
    if slot == "hands" and RULES.get(f"{tag}_{outfit}", {}).get("cuffs"):
        # open cuffs with no fingers (bracers, bracelets, the owner's 'fancy gloves'): they stand upright on the sheet,
        # the bottom end goes to the wrist, the sheet's front faces the back of the hand, sized to the forearm.
        hn = "LeftHand" if side > 0 else "RightHand"; fn = "LeftForeArm" if side > 0 else "RightForeArm"
        hd = J[hn] - J[fn]; hd = hd / np.linalg.norm(hd)
        tb = (J[hn + "Thumb2"] - J[hn]) if hn + "Thumb2" in J else np.array([0.0, -1.0, 0.0])
        tb = tb - tb.dot(hd) * hd; tb /= np.linalg.norm(tb)
        palm = np.cross(hd, tb) if side > 0 else -np.cross(hd, tb)
        zr = np.ptp(p[:, 2]); bot = p[:, 2].min()
        band = p[p[:, 2] < bot + 0.3 * zr]
        ctr = np.array([(band[:, 0].min() + band[:, 0].max()) / 2, (band[:, 1].min() + band[:, 1].max()) / 2, bot])
        rr_ = np.linalg.norm(band[:, :2] - ctr[:2], axis=1)
        # r10 (owner 2026-12-13: male gypsy left bracelet floats, scale 1.21 vs 0.92): a coin hanging inside the
        # band read as the opening. Points well inside the ring are not the ring.
        r_in = float(np.percentile(rr_[rr_ > 0.6 * np.percentile(rr_, 90)], 5))
        fa = region([fn], side); ax_ = (fa - J[fn]) @ hd
        near = fa[ax_ > np.linalg.norm(J[hn] - J[fn]) - 0.07]
        r_body = float(np.percentile(np.linalg.norm((near - J[hn]) - np.outer((near - J[hn]) @ hd, hd), axis=1), 90))
        sc = (r_body + 0.006) / max(r_in, 1e-4)
        if RULES.get(f"{tag}_{outfit}", {}).get("cuff_scale"):     # r10: male gypsy L, coins fill the ring
            sc = float(RULES[f"{tag}_{outfit}"]["cuff_scale"])
        ref = pair_s.get("cuff") or (float(np.median(sheet_s)) if sheet_s else None)
        if ref and not (0.7 < sc / ref < 1.4):
            # a hanging coin or tassel inside the bottom band reads as a tiny opening (male gypsy: 7x): use the
            # pair's scale, else the sheet's own
            print("CUFF-SCALE", name, round(sc, 4), "->", round(ref, 4)); sc = ref
        pair_s.setdefault("cuff", sc)
        Zw = -hd; Yw = palm; Xw = np.cross(Yw, Zw)                  # sheet up -> towards the elbow, sheet +Y -> palm
        Rw = np.stack([Xw, Yw, Zw], 1)
        base = {"src": [round(float(v), 5) for v in ctr], "dst": [round(float(v), 5) for v in (J[hn] - hd * 0.005)],
                "scale": [round(sc, 5)] * 3, "rot": [[round(float(v), 6) for v in r] for r in Rw]}
        cfg = json.loads(json.dumps(COMMON.get(re.sub(r"_[a-z0-9]+(\.[LR])?$", lambda m: "_common" + (m.group(1) or ""), name), {})).replace("_common", f"_{outfit}"))
        for k in ("base", "limbs", "align", "aim", "aim_vec", "ring_normal", "narrow", "slim", "cuff_tuck"):
            cfg.pop(k, None)
        cfg["base"] = base
        cfg["hides"] = {"cover_dist": 0.02, "erode": 0.0}
        out_rules[name] = cfg
        report[name] = {"cuff": True, "scale": round(sc, 4), "r_body": round(r_body, 4), "r_in_sheet": round(r_in, 4)}
        print("CUFF-PIECE", name, report[name])
        continue
    if slot == "hands":
        # palm, thumb and finger roots only: a curled glove can never hold the body's straight fingers, so the
        # whole hand gave every turn about the same cost (gloves came out rolled or palm up). The thumb decides.
        pts = palm_region("LeftHand" if side > 0 else "RightHand", side)
    # start: piece centre on the region centre, size from the region's extent
    R0 = np.eye(3)
    cname = re.sub(r"_[a-z0-9]+(\.[LR])?$", lambda m: "_common" + (m.group(1) or ""), name)
    if S.get("rot") and "rot" in COMMON.get(cname, {}).get("base", {}):
        R0 = np.array(COMMON[cname]["base"]["rot"], float)
    pc = (p.min(0) + p.max(0)) / 2
    rc = (pts.min(0) + pts.max(0)) / 2
    q = (p - pc) @ R0.T
    if slot == "chest":
        # the torso part of the sheet piece (between the sleeves) against the torso skin
        core = np.abs(q[:, 0]) < 0.25 * np.ptp(q[:, 0])
        s0 = np.ptp(pts[:, 2]) / max(np.ptp(q[core, 2]), 1e-6)
    elif slot in ("legs",):
        s0 = R_LEG_LEN / max(np.ptp(q[:, 2]), 1e-6)
        zr = np.ptp(q[:, 2]); zb = q[:, 2].min()
        lo = q[q[:, 2] < zb + 0.04 * zr]; sh = q[(q[:, 2] > zb + 0.15 * zr) & (q[:, 2] < zb + 0.25 * zr)]
        if len(lo) and len(sh) and np.ptp(lo[:, 1]) > 1.6 * np.ptp(sh[:, 1]):      # armour down over the feet
            s0 = (J["Spine"][2] + 0.02) / zr
            rep_feet = True
        mid = (p[:, 2] > np.percentile(p[:, 2], 35)) & (p[:, 2] < np.percentile(p[:, 2], 45))
        if (np.abs(p[mid, 0] - pc[0]) < 0.02 * np.ptp(p[:, 2])).mean() > 0.02:      # skirt: hem at the ankle
            s0 = float(np.median(sheet_s)) if sheet_s else (J["Spine"][2] + 0.02 - SKIRT_HEM) / max(np.ptp(q[:, 2]), 1e-6)
    elif slot == "waist":
        s0 = np.ptp(pts[:, 0]) * 1.1 / max(np.ptp(q[:, 0]), 1e-6)
    elif slot == "head":
        s0 = np.ptp(pts[:, 0]) * 1.15 / max(np.ptp(q[:, 0]), 1e-6)
    elif slot == "feet":
        s0 = np.ptp(pts[:, 1]) * 1.1 / max(np.ptp(q[:, 1]), 1e-6)
    else:
        s0 = np.ptp(pts, axis=0).max() * 1.05 / max(np.ptp(q, axis=0).max(), 1e-6)
    # vertical anchor: legs hang from the waist, feet stand on the floor, others centre on their region
    t0 = rc.copy()
    if slot == "legs":
        t0[2] = J["Spine"][2] + 0.02 - s0 * q[:, 2].max()
        mid = (p[:, 2] > np.percentile(p[:, 2], 35)) & (p[:, 2] < np.percentile(p[:, 2], 45))
        if (np.abs(p[mid, 0] - pc[0]) < 0.02 * np.ptp(p[:, 2])).mean() > 0.02:
            skirt_top = J["Spine"][2] + SKIRT_TOP          # a skirt sits at the natural waist
            t0[2] = skirt_top - s0 * q[:, 2].max()
    if slot == "waist" and skirt_top is not None:      # the belt goes over the skirt's waistband
        t0[2] = skirt_top + 0.02 - s0 * q[:, 2].max()
    if slot == "feet":
        t0[2] = -s0 * q[:, 2].min() - 0.004
        t0[0] = J["LeftFoot" if side > 0 else "RightFoot"][0]
    sym = slot in ("chest", "legs", "waist", "head")
    if sym:      # a symmetric piece: its sheet mid-line (bbox centre in x) on the body's mid-line, no roll, no yaw
        pc = pc.copy(); pc[0] = 0.5 * (p[:, 0].min() + p[:, 0].max()); t0[0] = J["Spine"][0]
    frame = {"c": pc, "R0": R0}
    if slot == "legs" and not skirt_like(p, pc) and sheet_s:
        # trousers: the length (waist -> hem / floor) fixes the height scale; the width is solved from the sheet's scale
        frame["sz"] = s0; s0 = float(np.median(sheet_s))
    x0 = [s0, *t0, 0.0, 0.0, 0.0]
    steps = [0.04 * s0, 0.01, 0.01, 0.01, math.radians(3), math.radians(3), math.radians(3)]
    fixed = ()
    if slot == "feet": fixed = (3,)          # sole on the floor
    if slot == "legs" and not frame.get("sz"): fixed = (0,)          # length waist -> ankle fixed
    if sym: fixed = tuple(set(fixed) | {1, 5, 6})
    skirt0 = False
    if slot == "legs":           # a skirt (cloth between the knees at mid height) hangs from the waist: no height solve
        mid = (p[:, 2] > np.percentile(p[:, 2], 35)) & (p[:, 2] < np.percentile(p[:, 2], 45))
        skirt0 = (np.abs(p[mid, 0] - pc[0]) < 0.02 * np.ptp(p[:, 2])).mean() > 0.02
        skirt0 = skirt0 or bool(RULES.get(f"{tag}_{outfit}", {}).get("legs_skirt"))   # r10: owner, male mage robe
        if skirt0: fixed = tuple(set(fixed) | {0, 3})
    Gp = p
    if slot == "chest": Gp = p[np.abs(p[:, 0] - pc[0]) < 0.2 * np.ptp(p[:, 0])]     # torso, not the sleeves
    if slot == "legs": Gp = p[p[:, 2] > np.percentile(p[:, 2], 60)]                 # seat and thighs
    G = Gp[rng.choice(len(Gp), min(500, len(Gp)), replace=False)]
    prior = None; pw = PRIOR_W
    if slot in ("head", "hands", "feet", "waist") and sheet_s:
        prior = float(np.median(sheet_s)); x0[0] = prior
        pw = PRIOR_W if slot in ("waist", "feet") else PRIOR_W * 0.1
        if slot == "waist":
            # same top height with the prior scale
            if skirt_top is not None: x0[3] = skirt_top + 0.02 - prior * q[:, 2].max(); fixed = tuple(set(fixed) | {3})
            fixed = tuple(set(fixed) | {0})          # a belt takes the sheet's scale (its own solve runs away)
    if slot == "hands":
        # the sheet's glove may lie any way round: try the 24 right-angle turns (and the common outfit's turn)
        # fingers = the narrow end of the glove's long axis; they point along forearm -> hand. Only the roll is searched.
        qc = p - pc
        _, _, vt = np.linalg.svd(qc[rng.choice(len(qc), min(4000, len(qc)), replace=False)], full_matrices=False)
        u = vt[0]; tpos = qc @ u; L3 = np.ptp(tpos) / 3
        rad = lambda m: np.linalg.norm(qc[m] - np.outer(tpos[m], u), axis=1).mean()
        if rad(tpos > tpos.max() - L3) > rad(tpos < tpos.min() + L3): u = -u      # u now points to the fingers
        hn = "LeftHand" if side > 0 else "RightHand"
        hd = J[hn] - J[hn.replace("Hand", "ForeArm")]; hd /= np.linalg.norm(hd)
        Ra = rot_to(u, hd)
        cands = [rodrigues(hd * k * math.pi / 2) @ Ra for k in range(4)]
        if (R0 @ u).dot(hd) > 0.8: cands = [R0] + cands
        # size: the glove's breadth across the palm (distal half, 2nd axis) = the hand's breadth + cloth
        dist_ = qc[(qc @ u) > np.median(qc @ u)]
        _, _, vg = np.linalg.svd(dist_ - dist_.mean(0), full_matrices=False)
        gb = np.ptp(dist_ @ vg[1])
        palm = region([hn], side)                     # breadth from the palm only (spread fingers would widen it)
        hp = palm - palm.mean(0); _, _, vh = np.linalg.svd(hp, full_matrices=False)
        hb = np.ptp(hp @ vh[1])
        x0[0] = (hb + 0.014) / max(gb, 1e-6); fixed = tuple(set(fixed) | {0}); prior = None
        # plate gauntlets: splayed fingers and a flared thumb make the measured breadth too wide -> too small a
        # glove whose cuff stops at the wrist. Per outfit in fit_rules.json: "glove_scale_mul" (kept across runs)
        x0[0] *= RULES.get(f"{tag}_{outfit}", {}).get("glove_scale_mul", 1.0)
        if side < 0 and slot in pair_s: x0[0] = pair_s[slot]     # the pair's size, set before the turn trials
        rep_breadth = (round(float(hb), 4), round(float(gb), 4))
        # turn from the glove's shape, not from a fit cost: fingers u, palm side (the fingers curl toward it),
        # thumb side (the thumb sticks out sideways from the hand's breadth); then fingers -> forearm-to-hand,
        # thumb -> the body's thumb, palm -> the body's palm. Rotation is not searched afterwards.
        tq = qc @ u; Lq = np.ptp(tq); tip = tq.max()
        dist2 = qc[tq > tip - 0.5 * Lq]; perp_ = dist2 - np.outer(dist2 @ u, u)
        _, _, vb = np.linalg.svd(perp_ - perp_.mean(0), full_matrices=False)
        bax = vb[0] - vb[0].dot(u) * u; bax /= np.linalg.norm(bax); n0 = np.cross(u, bax)
        Fm = tq > tip - 0.18 * Lq; Mm = (tq < tip - 0.30 * Lq) & (tq > tip - 0.50 * Lq)
        curl = float((qc[Fm] @ n0).mean() - (qc[Mm] @ n0).mean())
        npalm = n0 if curl > 0 else -n0
        Hm = (tq < tip - 0.20 * Lq) & (tq > tip - 0.55 * Lq); hb_ = qc[Hm] @ bax; med = np.median(hb_)
        thumb_s = np.sign((np.percentile(hb_, 99) - med) - (med - np.percentile(hb_, 1))) or 1.0
        tg = thumb_s * bax
        hand = 1 if np.dot(np.cross(npalm, u), tg) > 0 else -1          # +1 left glove, -1 right glove
        # the body's thumb: its bone where the rig has one (the new male rig has no finger bones: T-pose, thumb forward)
        tb = (J[hn + "Thumb2"] - J[hn]) if hn + "Thumb2" in J else np.array([0.0, -1.0, 0.0])
        tb = tb - tb.dot(hd) * hd; tb /= np.linalg.norm(tb)
        nb = np.cross(hd, tb) if side > 0 else np.cross(tb, hd)          # the body's palm normal
        G3 = np.stack([u, tg, npalm], 1); B3 = np.stack([hd, tb, nb], 1)
        if hand != side:            # a right glove on the left hand: only the fingers and palm can agree
            G3 = np.stack([u, np.cross(npalm, u), npalm], 1); B3 = np.stack([hd, np.cross(nb, hd), nb], 1)
        Rg = B3 @ G3.T
        U_, _, Vt_ = np.linalg.svd(Rg); Rg = U_ @ Vt_
        R0 = Rg; frame["R0"] = R0
        x0 = [x0[0], *(rc - x0[0] * (R0 @ qc[Hm].mean(0))), 0.0, 0.0, 0.0]      # the glove's hand part on the palm
        fixed = tuple(set(fixed) | {4, 5, 6})
        rep_turn = {"curl": round(curl, 4), "thumb": int(thumb_s), "glove": "left" if hand > 0 else "right",
                    "hand": "left" if side > 0 else "right"}
        print("GLOVE", name, rep_turn, "MISMATCH: pair laid swapped? set swap_hands in split_rules.json" if hand != side else "")
    if side < 0 and slot in pair_s:
        x0[0] = pair_s[slot]; fixed = tuple(set(fixed) | {0})
    fix_s = RULES.get(f"{tag}_{outfit}", {}).get("adjust", {}).get(name, {}).get("scale_fix")
    if fix_s:
        # the cost cannot tell a garment 3x too big from a good fit (it only punishes body showing through):
        # a size read from the close-ups holds the scale (female fancy came out at 1.87)
        x0 = list(x0); x0[0] = fix_s; fixed = tuple(set(fixed) | {0})
    x, cst = solve(T, pts, x0, steps, fixed=fixed, gap=S["gap"], frame=frame, G=G, prior=prior, prior_w=pw)
    restart_ = slot == "chest" and cst > 0.15
    if slot == "chest" and not restart_ and 0 not in fixed:
        # pass-3 review (2026-12-13): the female desert tunic scored 0.0006 at scale 0.57 as a bib in front of the
        # chest with a bare back. Also restart when the torso or the BACK is poorly covered (unless "open_back").
        CP0 = pts[::3]; CN0 = skin_normals(CP0); bk_ = CN0[:, 1] > 0.5
        cov0 = ray_cover(T, x, frame, CP0, CN0)[0]
        bcov0 = ray_cover(T, x, frame, CP0[bk_], CN0[bk_])[0] if bk_.sum() > 20 else 1.0
        open_back_ = RULES.get(f"{tag}_{outfit}", {}).get("open_back", False)
        print("CHEST-COVER0", name, "scale", round(x[0], 4), "cover", round(cov0, 2), "back", round(bcov0, 2))
        restart_ = cov0 < 0.85 or (bcov0 < 0.5 and not open_back_)
    if restart_ and 0 not in fixed:
        # a long tunic or a cape makes the torso-height start too small or too big, and the solve stays in that
        # hole (male desert: cost 0.74, the tunic inside the body). Try other start sizes, keep the best.
        # The cost only punishes body showing through, so a garment far too big also scores near 0 (female fancy
        # at 3x): of the starts that cover the body (cost < 0.03) keep the SMALLEST, else the lowest cost.
        cands = [(x, cst)]
        for k_ in (1.15, 1.3, 1.6, 1.9, 0.75):
            x1 = list(x0); x1[0] = x0[0] * k_
            xa, ca = solve(T, pts, x1, steps, fixed=fixed, gap=S["gap"], frame=frame, G=G, prior=prior, prior_w=pw)
            print("CHEST-RESTART", name, k_, round(ca, 4), round(xa[0], 4))
            cands.append((xa, ca))
        # pick by real coverage of the torso (rays from the skin), then the closest fit among the best covers
        CP = pts[::3]; CN = skin_normals(CP)
        stats = [ray_cover(T, c[0], frame, CP, CN) for c in cands]
        for c, st_ in zip(cands, stats):
            print("CHEST-COVER", name, round(c[0][0], 4), "cost", round(c[1], 4), "cover", round(st_[0], 2),
                  "gap", None if st_[1] is None else round(st_[1], 4))
        top = max(st_[0] for st_ in stats)
        ok_ = [i for i, st_ in enumerate(stats) if st_[0] >= 0.9 * top and st_[1] is not None]
        i_ = min(ok_, key=lambda i: stats[i][1]) if ok_ else int(np.argmax([st_[0] for st_ in stats]))
        x, cst = cands[i_]
        print("CHEST-PICK", name, round(x[0], 4), round(cst, 4), "cover", round(stats[i_][0], 2))
    if slot == "head" and 0 not in fixed:
        # headgear far too big (owner 2026-12-12, male desert hood ~2.7x the head) scores like a good fit, since the
        # cost only punishes skin showing. Measure the gap from the scalp to the inside of the piece (rays out along
        # the skin normal, the face left out, as head_gate.py) and shrink about the head until it sits close,
        # keeping the skin covered and out of the piece.
        nrm = np.array([body.matrix_world.to_3x3() @ v.normal for v in body.data.vertices])
        hz_ = J["Head"][2]
        sel_ = (bco[:, 2] > hz_ + 0.03) & (nrm[:, 1] > -0.45)
        SP, SN = bco[sel_][::3], nrm[sel_][::3]
        hc = np.array([J["Head"][0], float(SP[:, 1].mean()), hz_ + 0.09])

        def scalp_gap(xx):
            R_ = rodrigues(np.array(xx[4:7])) @ frame["R0"]; sv = svec(xx[0], frame)
            gg = []
            for pw_, nw_ in zip(SP, SN):
                o_ = frame["c"] + ((pw_ + nw_ * 0.001 - np.array(xx[1:4])) @ R_) / sv
                d_ = (nw_ @ R_) / sv; L_ = np.linalg.norm(d_)
                h_ = T.ray_cast(Vector(o_), Vector(d_ / L_), 0.30 * L_)
                if h_[0] is not None: gg.append(h_[3] / L_)
            return (float(np.median(gg)) if len(gg) > 0.15 * len(SP) else None), len(gg) / len(SP)

        g0, cov0 = scalp_gap(x)
        print("HEAD-GAP", name, None if g0 is None else round(g0, 4), round(cov0, 2), "scale", round(x[0], 4))
        # A real head fit (2026-12-12): the shrink-and-lower steps left the female beggar hood 30 cm too high and
        # forward, the fancy headdress floating behind, the male turban 15 cm above the head. Search size, height,
        # forward/back and tilt together; score from rays out of the scalp: the inside of the piece about a hair's
        # room off the skull (gap), as much scalp under it as the piece allows (coverage), and never the scalp
        # inside the piece's material (a ray leaving the material first = the skull through the piece).
        from mathutils import Matrix as _M
        HS = np.arange(len(SP)); HS = HS[:: max(1, len(SP) // 140)]
        SPh, SNh = SP[HS], SN[HS]
        # the crown (top 6 cm of the skull) must be under the piece: by coverage alone the male turban slid down
        # to the nape; and the eyes stay clear (skin facing forward a little above the Head joint)
        crown = SPh[:, 2] > SPh[:, 2].max() - 0.06
        # heights as fractions of the head (Head joint = jaw, measured on the male midline: nose tip 0.36,
        # eyes 0.46-0.58, brows 0.62 of the 0.25 m joint-to-crown). The owner's references (2026-12-12,
        # reference_art/characters/outfit_refs/) put every hat's, hood's and headband's front edge just above
        # the brows: the forehead band is wanted covered, the eyes clear
        Hh = float(bco[:, 2].max()) - hz_
        # the whole face stays open (owner's female references: the knight's coif, the nomad's bandana and the
        # desert hood all leave eyes, nose and mouth clear): mouth 0.15 .. eyes 0.58
        eye_s = (bco[:, 2] > hz_ + 0.15 * Hh) & (bco[:, 2] < hz_ + 0.58 * Hh) & (nrm[:, 1] < -0.6)
        EP, EN = bco[eye_s][::2], nrm[eye_s][::2]
        fh_s = (bco[:, 2] > hz_ + 0.67 * Hh) & (bco[:, 2] < hz_ + 0.80 * Hh) & (nrm[:, 1] < -0.5)
        FP, FN = bco[fh_s][::2], nrm[fh_s][::2]

        ccov_last = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        # per-outfit weights (fit_rules [<tag>_<outfit>] "head_w"): the male beret needs its band down on the brows
        fw_ = RULES.get(f"{tag}_{outfit}", {}).get("head_w", {}).get("forehead", 1.0)
        # size and height (second-agent review 2026-12-12: hoods at 1.8x the head, a beret 15 cm tall passed):
        # the widest 4 cm slice of the piece from ear height up against the skull's widest, and the piece top
        # above the skull top; kept under head_gate's WIDE 1.7 / TOP 0.12 with a margin
        PV = np.array([v.co[:] for v in o.data.vertices]); PV = PV[:: max(1, len(PV) // 3000)]
        skull_ = bco[bco[:, 2] > hz_ + 0.06]; sk_top = float(skull_[:, 2].max())
        zs_ = np.arange(hz_ + 0.06, sk_top + 0.30, 0.02)
        sk_w = max([float(np.ptp(skull_[np.abs(skull_[:, 2] - z_) < 0.02, 0])) for z_ in zs_
                    if (np.abs(skull_[:, 2] - z_) < 0.02).sum() > 5] + [0.15])

        # piece points inside the body: fit_outfit's push shoves them out and inflates the piece (male beggar
        # hood: its scarf sat in the neck and shoulders, the push moved 3400 points > 3 cm, 1.48x -> 1.8x wide)
        PVi = PV[:: max(1, len(PV) // 250)]

        def inside_body(W):
            n_in = 0
            for q in W:
                h_ = BODY.find_nearest(Vector(q))
                if h_[0] is not None and (Vector(q) - h_[0]).dot(h_[1]) < -0.004:
                    n_in += 1
            return n_in / len(W)

        def size_terms(W):
            pw_ = 0.0
            for z_ in zs_:
                b_ = W[np.abs(W[:, 2] - z_) < 0.02]
                if len(b_) > 5: pw_ = max(pw_, float(np.ptp(b_[:, 0])))
            return pw_ / sk_w, float(W[:, 2].max()) - sk_top
        eye_w = [RULES.get(f"{tag}_{outfit}", {}).get("head_w", {}).get("eyes", 1.0)]            # 0 for a closed helm: one that covers the eyes where it starts is made to
        solid_ = [False]         # a helmet modelled solid (no hollow): the skull is always "in" it; then the gap is
                                 # measured to its outer surface (male plate went behind the head to avoid that)

        def head_eval(s_, t_, rv_):
            R_ = rodrigues(np.array(rv_)) @ frame["R0"]; sv = svec(s_, frame)
            gg, pen = [], 0
            O = frame["c"] + ((SPh + SNh * 0.001 - np.array(t_)) @ R_) / sv
            Dd = (SNh @ R_) / sv
            hit_ = np.zeros(len(SPh), bool)
            for i_, (o_, d_) in enumerate(zip(O, Dd)):
                L_ = np.linalg.norm(d_); dn = d_ / L_
                h_ = T.ray_cast(Vector(o_), Vector(dn), 0.25 * L_)
                if h_[0] is None:
                    continue
                hit_[i_] = True
                if np.dot(np.array(h_[1][:]), dn) > 0 and not solid_[0]:
                    pen += 1
                else:
                    gg.append(h_[3] / L_)
            ccov = float(hit_[crown].mean()) if crown.any() else 1.0
            ef = 0.0
            if len(EP):
                Oe = frame["c"] + ((EP + EN * 0.001 - np.array(t_)) @ R_) / sv; De = (EN @ R_) / sv
                ef = float(np.mean([T.ray_cast(Vector(o_), Vector(d_ / np.linalg.norm(d_)), 0.04 * np.linalg.norm(d_))[0] is not None
                                    for o_, d_ in zip(Oe, De)]))
            W_ = np.array(t_) + ((PV - frame["c"]) * sv) @ R_.T
            wide_, top_ = size_terms(W_)
            Wi_ = np.array(t_) + ((PVi - frame["c"]) * sv) @ R_.T
            inb_ = inside_body(Wi_)
            fc = 1.0
            if len(FP):
                Of = frame["c"] + ((FP + FN * 0.001 - np.array(t_)) @ R_) / sv; Df = (FN @ R_) / sv
                # 3 cm: the band rests on the forehead (at 6 cm the beret's brim overhanging it counted as covered)
                fc = float(np.mean([T.ray_cast(Vector(o_), Vector(d_ / np.linalg.norm(d_)), 0.03 * np.linalg.norm(d_))[0] is not None
                                    for o_, d_ in zip(Of, Df)]))
            ccov_last[:] = [ccov, ef, wide_, top_, inb_, fc]
            n_ = len(SPh); cov = (len(gg) + pen) / n_
            if gg:
                med, p90 = float(np.median(gg)), float(np.percentile(gg, 90))
            else:
                med, p90 = 0.25, 0.25
            # coverage weighs as much as a 20 cm gap: at 0.10 the male turban shrank to a cap on the forehead
            # gap weights: at 3 / 1.5 the turban grew 26 % to cover the crown (gap 6 cm, 1.7x the head wide)
            c_ = (6.0 * pen / n_ + 1.0 * (1 - ccov) + 0.3 * (1 - cov) + eye_w[0] * ef + 8.0 * max(0.0, med - 0.018)
                  + 4.0 * max(0.0, p90 - 0.06) + 2.0 * max(0.0, 0.010 - med)
                  + 3.0 * max(0.0, wide_ - 1.55) + 6.0 * max(0.0, top_ - 0.09) + 3.0 * inb_ + fw_ * (1 - fc))
            return c_, cov, med, p90, pen / n_

        def rv_pitch(rv_, p_deg):
            M3 = rodrigues(np.array([math.radians(p_deg), 0.0, 0.0])) @ rodrigues(np.array(rv_))
            ax, an = _M(M3.tolist()).to_quaternion().to_axis_angle()
            return (np.array(ax[:]) * an).tolist()

        s0, t0, rv0 = x[0], np.array(x[1:4]), list(x[4:7])
        ev_start = head_eval(s0, t0, rv0)
        # only the plate helms are closed (visor over the eyes by design); a bandana or desert wrap that starts over
        # the eyes was taken for a helm and left there (2026-12-12): judged by name, not by where it starts
        # plus pieces modelled over the face that only a cut could open (fit_rules [<tag>_<outfit>] "closed", owner's call)
        closed_ = RULES.get(f"{tag}_{outfit}", {}).get("closed", [])
        if ccov_last[1] > 0.5 and (name.split(".")[0].endswith("_head_plate") or name in closed_):
            eye_w[0] = 0.0
            print("HEAD-CLOSED", name, "covers the eyes as made: %.2f" % ccov_last[1])
        if ev_start[4] > 0.5:
            solid_[0] = True
            print("HEAD-SOLID", name, "scalp inside the piece's material at the start: %.2f" % ev_start[4])
        best = None
        for p_ in (-30, -20, -10, 0, 10, 20, 30):
            rv_ = rv_pitch(rv0, p_)
            for k_ in np.arange(0.60, 1.21, 0.05):
                for dz in np.arange(-0.40, 0.07, 0.03):
                    for dy in np.arange(-0.12, 0.121, 0.03):
                        t_ = t0 + np.array([0.0, dy, dz])
                        ev = head_eval(s0 * k_, t_, rv_)
                        # ties (a closed helm scores 0 over a range) go to the least tilt and size change
                        ev = (ev[0] + 0.012 * abs(p_) / 10 + 0.01 * abs(k_ - 1),) + tuple(ev[1:])
                        if best is None or ev[0] < best[0][0]:
                            best = (ev, s0 * k_, t_, rv_, p_)
        ev, sb, tb, rb, pb = best
        for _ in range(3):                                   # refine: half steps round the best
            for k_ in (0.975, 1.0, 1.025):
                for dz in (-0.01, 0.0, 0.01):
                    for dy in (-0.01, 0.0, 0.01):
                        for dp in (-5, 0, 5):
                            if abs(pb + dp) > 30:
                                continue
                            rv_ = rv_pitch(rb, dp); t_ = tb + np.array([0.0, dy, dz])
                            e_ = head_eval(sb * k_, t_, rv_)
                            e_ = (e_[0] + 0.012 * abs(pb + dp) / 10 + 0.01 * abs(sb * k_ / s0 - 1),) + tuple(e_[1:])
                            if e_[0] < ev[0]:
                                ev, sb, tb, rb, pb = e_, sb * k_, t_, rv_, pb + dp
        head_eval(sb, tb, rb)
        x = [sb, *tb.tolist(), *rb]
        cst = solve(T, pts, x, steps, fixed=(0, 1, 2, 3, 4, 5, 6), it=1, gap=S["gap"], frame=frame, G=G)[1]
        print("HEAD-FIT-TERMS", name, "crown-cover %.2f eyes %.2f wide %.2f top %.3f in-body %.2f forehead %.2f" % tuple(ccov_last))
        print("HEAD-FIT", name, "scale %.4f (x%.2f) dy %+.3f dz %+.3f pitch %+d" % (sb, sb / s0, tb[1] - t0[1], tb[2] - t0[2], pb),
              "cost %.4f cover %.2f gap_med %.4f p90 %.4f inside %.2f skin-cost %.4f" % (ev[0], ev[1], ev[2], ev[3], ev[4], cst))
    if prior and slot == "feet" and abs(x[0] / prior - 1) > 0.12 and not (side < 0 and slot in pair_s):
        # a boot or glove far off the sheet's scale is a wrong fit (big cuffs, wide shafts): keep it near the sheet
        x0 = list(x); x0[0] = prior * (1.12 if x[0] > prior else 0.88)
        x, cst = solve(T, pts, x0, steps, fixed=tuple(set(fixed) | {0}), gap=S["gap"], frame=frame, G=G)
    cap = None
    if slot == "feet":       # the boot top stays below the knee (a cuff over the knee flaps in the stride)
        kn = J["LeftLeg" if side > 0 else "RightLeg"][2]
        cap = (kn - 0.05) / max(np.ptp(q[:, 2]), 1e-6)
    if False:                # (glove length cap replaced by the palm breadth above)
        hn = "LeftHand" if side > 0 else "RightHand"
        tip = J.get(hn + "Middle4", J.get(hn + "Middle3"))
        if tip is not None:
            qq_ = (p - pc) @ R0.T
            cap = (np.linalg.norm(tip - J[hn]) + 0.135) / max(np.ptp(qq_ @ (hd if 'hd' in dir() else np.array([1, 0, 0]))), 1e-6)
    if cap is not None and x[0] > cap and not (side < 0 and slot in pair_s):
        x0 = list(x); x0[0] = cap
        x, cst = solve(T, pts, x0, steps, fixed=tuple(set(fixed) | {0}), gap=S["gap"], frame=frame, G=G)
        rep_cap = cap
    rep_cuff = None
    if slot == "hands":
        # the cuff must reach back over the wrist: a glove whose opening stops short of it floats off the forearm
        hn = "LeftHand" if side > 0 else "RightHand"
        hd = J[hn] - J[hn.replace("Hand", "ForeArm")]; hd = hd / np.linalg.norm(hd)
        Rw = rodrigues(np.array(x[4:7])) @ frame["R0"]
        w_ = np.array(x[1:4]) + ((p - frame["c"]) * svec(x[0], frame)) @ Rw.T
        back = float(((w_ - J[hn]) @ hd).min())
        if back > -CUFF_OVER:
            x = list(x); x[1:4] = list(np.array(x[1:4]) - (back + CUFF_OVER) * hd)
            rep_cuff = round(back + CUFF_OVER, 4)
    hem_rule = RULES.get(f"{tag}_{outfit}", {}).get("hem_z")
    if slot == "legs" and skirt0 and hem_rule is not None:
        # owner 2026-12-12 (male mage): the robe reaches almost to the ground. The skirt is stretched in height
        # only, its waistband kept where it is (the sheet's robe was knee length).
        Sv0 = svec(x[0], frame); top_w = x[3] + Sv0[2] * (p[:, 2].max() - frame["c"][2])
        frame["sz"] = float((top_w - hem_rule) / max(np.ptp(p[:, 2]), 1e-6))
        x = list(x); x[3] = float(top_w - frame["sz"] * (p[:, 2].max() - frame["c"][2]))
        print("HEM", name, "top", round(float(top_w), 3), "hem ->", hem_rule, "z scale", round(frame["sz"], 4))
    hip_ov = None
    if slot == "waist" and tag == "f" and RULES.get(f"{tag}_{outfit}", {}).get("belt_hips", True):
        # owner 2026-12-12: a woman's belt sits on the hips, not at the natural waist. The band (the highest
        # slices that go right round the body) moves down so its top is HIP_BELT_TOP over the hip joint, and is
        # widened per axis to the hip girth there (pouches and flaps go with it; the band's height is kept).
        Rw = rodrigues(np.array(x[4:7])) @ frame["R0"]; Sv0 = svec(x[0], frame)
        w_ = np.array(x[1:4]) + ((p - frame["c"]) * Sv0) @ Rw.T
        cy = float(J["Hips"][1])
        def cover(m):
            a_ = np.arctan2(w_[m, 1] - cy, w_[m, 0]); return len(set(((a_ + math.pi) / (2 * math.pi) * 24).astype(int) % 24)) / 24
        top = next((z for z in np.arange(w_[:, 2].max(), w_[:, 2].min(), -0.01) if cover(np.abs(w_[:, 2] - z) < 0.005) >= 0.9), None)
        if top is not None:
            dz = float(J["LeftUpLeg"][2] + HIP_BELT_TOP - top)
            band = np.abs(w_[:, 2] - (top - 0.025)) < 0.025
            wb = w_[band] + np.array([0, 0, dz]); zc = float(top - 0.025 + dz)
            bs = bco[(np.abs(bco[:, 2] - zc) < 0.025) & (np.abs(bco[:, 0]) < 0.3)]
            bcy = float((bs[:, 1].min() + bs[:, 1].max()) / 2)
            ab = np.arctan2(wb[:, 1] - bcy, wb[:, 0]); rb_ = np.hypot(wb[:, 0], wb[:, 1] - bcy)
            ag = np.arctan2(bs[:, 1] - bcy, bs[:, 0]); rg = np.hypot(bs[:, 0], bs[:, 1] - bcy)
            kx, ky = [], []
            for i in range(24):
                lo_, hi_ = -math.pi + i * math.pi / 12, -math.pi + (i + 1) * math.pi / 12
                mb = (ab >= lo_) & (ab < hi_); mg = (ag >= lo_) & (ag < hi_)
                if mb.sum() < 5 or mg.sum() < 3: continue
                k = (rg[mg].max() + HIP_BELT_GAP) / max(np.percentile(rb_[mb], 3), 1e-3)
                mid_ = (lo_ + hi_) / 2
                (kx if abs(math.cos(mid_)) > 0.7 else ky if abs(math.sin(mid_)) > 0.7 else []).append(k)
            kx_ = float(np.clip(max(kx) if kx else 1.0, 0.9, 1.6)); ky_ = float(np.clip(max(ky) if ky else 1.0, 0.9, 1.6))
            wc = np.array([0.0, (wb[:, 1].min() + wb[:, 1].max()) / 2, zc - dz])         # band centre (before the move)
            c_new = frame["c"] + (Rw.T @ (wc - np.array(x[1:4]))) / Sv0
            hip_ov = (c_new, np.array([0.0, bcy, zc]), Sv0 * np.array([kx_, ky_, 1.0]), Rw)
            rep_hip = {"dz": round(dz, 3), "kx": round(kx_, 3), "ky": round(ky_, 3), "band_top": round(float(top), 3)}
            print("HIPBELT", name, rep_hip)
    if side > 0: pair_s[slot] = x[0]
    if slot in ("chest", "head"): sheet_s.append(x[0])        # boots and gloves have their own size rules
    adj = RULES.get(f"{tag}_{outfit}", {}).get("adjust", {}).get(name)
    if adj:     # owner/visual corrections on top of the solve: {"scale_mul": k, "d": [dx, dy, dz]} (metres)
        x[0] *= adj.get("scale_mul", 1.0)
        for i_, d_ in enumerate(adj.get("d", [0, 0, 0])): x[1 + i_] += d_
    s = x[0]; Rb = rodrigues(np.array(x[4:7])) @ R0; tb = np.array(x[1:4])
    Sv = svec(s, frame); sz = float(Sv[2])
    if hip_ov is not None:
        pc, tb, Sv, Rb = hip_ov
        if adj: Sv = Sv * adj.get("scale_mul", 1.0); tb = tb + np.array(adj.get("d", [0, 0, 0]))
        sz = float(Sv[2])
    if adj and adj.get("rot"):
        # owner/visual correction of a solved tilt: degrees about world x, y, z, turned about "pivot" (world; default dst)
        Ra = rodrigues(np.array([0, 0, math.radians(adj["rot"][2])])) @ rodrigues(np.array([0, math.radians(adj["rot"][1]), 0]))             @ rodrigues(np.array([math.radians(adj["rot"][0]), 0, 0]))
        pv = np.array(adj.get("pivot", tb.tolist()), float)
        tb = pv + Ra @ (tb - pv); Rb = Ra @ Rb
    base = {"src": [round(v, 5) for v in pc.tolist()], "dst": [round(v, 5) for v in tb.tolist()],
            "scale": [round(float(v), 5) for v in Sv], "rot": [[round(v, 6) for v in r] for r in Rb.tolist()]}
    rep = {"cost": round(cst, 7), "scale": round(s, 4), "scale_z": round(sz, 4), "start_scale": round(s0, 4), "prior": prior, "pts": len(pts)}
    if rep_cuff: rep["cuff_shift"] = rep_cuff
    if slot == "hands": rep["turn"] = rep_turn
    # ---- limbs
    limbs = []
    vshift = []
    lspec = LIMBS.get(slot, [])
    if slot == "legs":           # a skirt has no trouser legs: cloth between the knees at mid height
        mid = (p[:, 2] > np.percentile(p[:, 2], 35)) & (p[:, 2] < np.percentile(p[:, 2], 45))
        between = np.abs(p[mid, 0] - pc[0]) < 0.02 * np.ptp(p[:, 2])
        if between.mean() > 0.02 or RULES.get(f"{tag}_{outfit}", {}).get("legs_skirt"):
            lspec = []; rep["skirt"] = True
    for jn, lbones, ax, sg in lspec:
        if slot == "chest":
            reach = np.ptp(q[:, 0]) / 2 * s                      # does the piece have sleeves at all?
            if reach < abs(J[jn][0]) + 0.06: continue
        jw = J[jn]
        js = pc + ((jw - tb) @ Rb) / Sv                            # the joint in sheet space
        lside = 1 if jn.startswith("Left") else -1
        lp = region(lbones, lside)
        if slot == "chest":   # the sleeve, not the hand
            lp = lp[np.abs(lp[:, 0]) < abs(J[jn.replace("Arm", "Hand")][0]) - 0.01]
        if slot == "legs":
            lp = lp[lp[:, 2] > J[jn.replace("UpLeg", "Foot")][2] + 0.08]
        # weights along the sheet axis from the joint (ramp in sheet units) and only this side
        sd = sg * (p[:, ax] - pc[ax]); jd = sg * (js[ax] - pc[ax])
        ramp = [round(float(jd - 0.03 / Sv[ax]), 5), round(float(jd + 0.06 / Sv[ax]), 5)]
        if slot == "legs":
            ramp = [round(float(jd + 0.02 / Sv[ax]), 5), round(float(jd + 0.12 / Sv[ax]), 5)]
        sr_ = RULES.get(f"{tag}_{outfit}", {}).get("sleeve_ramp")
        if slot == "chest" and sr_:
            # r10: a puffed shoulder stays with the torso; only the sleeve past it turns (male fancy lifted wings)
            ramp = [round(float(jd + sr_[0] / Sv[ax]), 5), round(float(jd + sr_[1] / Sv[ax]), 5)]
        sideax = 0
        side_c = float(pc[0])
        wv = np.clip((sd - ramp[0]) / (ramp[1] - ramp[0]), 0, 1)
        if slot == "legs":
            wv = wv * ((lside * np.sign(Rb[0, 0])) * (p[:, 0] - side_c) > 0)
        sel = wv > 0.5
        if sel.sum() < 50: continue
        GL = p[sel]; GL = GL[rng.choice(len(GL), min(300, len(GL)), replace=False)]
        sub = o.data  # limb cost: the limb skin against the whole piece, turned about the joint
        # geometric: the limb's centre line (PCA of its points, placed by the base) onto the body limb
        # (joint -> end joint), turned about the joint
        endj = jn.replace("UpLeg", "Foot") if slot == "legs" else jn.replace("Arm", "Hand")
        bd = J[endj] - jw; bd /= np.linalg.norm(bd)
        qw = tb + ((p[sel] - pc) * Sv) @ Rb.T
        m = qw.mean(0); _, _, vt = np.linalg.svd(qw - m, full_matrices=False)
        u = vt[0] * (1 if vt[0].dot(bd) > 0 else -1)
        ocfg_ = RULES.get(f"{tag}_{outfit}", {})
        cl_mid = None
        if slot == "chest" and ocfg_.get("sleeve_axis") == "centres":
            # r10 (owner 2026-12-13: sleeves hang below the arms, male fancy/fancy2, female beggar): the PCA of the
            # whole sleeve leans toward a puffed shoulder or a hanging flap. The centre line instead: the middle of
            # each 2 cm slice across the arm, from past the shoulder to the cuff, a line through those middles.
            sa_ = (qw - jw) @ bd
            lo_, hi_ = max(0.06, float(np.percentile(sa_, 10))), float(np.percentile(sa_, 97))
            cents = []
            for z_ in np.arange(lo_, hi_ - 0.01, 0.02):
                sl_ = qw[(sa_ >= z_) & (sa_ < z_ + 0.02)]
                if len(sl_) >= 15: cents.append((sl_.min(0) + sl_.max(0)) / 2)
            if len(cents) >= 4:
                cents = np.array(cents); cl_mid = cents.mean(0)
                _, _, vtc = np.linalg.svd(cents - cl_mid, full_matrices=False)
                u = vtc[0] * (1 if vtc[0].dot(bd) > 0 else -1)
                rep[f"limb_{jn}_centres"] = len(cents)
        ax_ = np.cross(u, bd); sn = np.linalg.norm(ax_); cs = float(np.clip(u.dot(bd), -1, 1))
        r = (ax_ / sn * math.atan2(sn, cs)).tolist() if sn > 1e-9 else [0.0, 0.0, 0.0]
        best = 0.0
        Rl = rodrigues(np.array(r))
        # and centred on the limb: the turned sleeve / trouser leg's centre line goes through the joint line
        piv_ = jw
        if cl_mid is not None:
            # r10: turn about the sleeve's own root (its centre line's point nearest the shoulder joint), not about
            # the joint: a sheet sleeve rooted below the shoulder swung 20 cm off the arm when turned about the joint
            piv_ = cl_mid + u * float((jw - cl_mid) @ u)
        wq = piv_ + (qw - piv_) @ Rl.T
        off = (wq.mean(0) if cl_mid is None else piv_) - jw; perp = off - off.dot(bd) * bd
        rep[f"limb_{jn}_shift_raw"] = round(float(np.linalg.norm(perp)), 4)
        smax_ = RULES.get(f"{tag}_{outfit}", {}).get("limb_shift_max", 0.08)   # per outfit: an A-pose sleeve far below the arm
        if np.linalg.norm(perp) > smax_: perp *= smax_ / np.linalg.norm(perp)
        ldst = jw - perp
        if cl_mid is not None:
            # the pivot itself is the mapped point: sheet point of piv_ -> piv_ moved by the (clamped) offset
            js = pc + ((piv_ - tb) @ Rb) / Sv
            ldst = piv_ - perp
        sh = float(np.linalg.norm(perp))
        if slot == "chest": vshift.append(float(-perp[2]))
        rep[f"limb_{jn}_shift"] = round(sh, 4)

        Sl_ = np.array(Sv, float)
        if slot == "chest" and ocfg_.get("limb_len"):
            # r10: sleeves too short (female leather) / too long (female mage): stretch along the sleeve from the shoulder
            Sl_[ax] *= float(ocfg_["limb_len"])
        if slot == "chest" and ocfg_.get("limb_girth"):
            # r11 (owner 2026-12-13: female gypsy sleeves "way too big"): thinner sleeves, length kept
            for i_ in range(3):
                if i_ != ax: Sl_[i_] *= float(ocfg_["limb_girth"])
        L = {"axis": ax, "sign": sg, "ramp": ramp, "src": [round(v, 5) for v in js.tolist()], "dst": [round(v, 5) for v in ldst.tolist()],
             "scale": [round(float(v), 5) for v in Sl_], "rot_l": [[round(v, 6) for v in rr] for rr in Rl.tolist()]}
        if slot == "legs":
            L["side"] = [0, int(lside * np.sign(Rb[0, 0])), round(side_c, 5)]
        limbs.append(L)
        rep[f"limb_{jn}"] = {"deg": round(math.degrees(np.linalg.norm(r)), 2), "cost": round(best, 7)}
        if slot == "chest":
            # second stage at the elbow: a sheet sleeve bent at the elbow (male fancy2 / desert: the lower sleeve hung
            # straight down) has its forearm part turned onto the body's forearm, about the elbow
            fj = jn.replace("Arm", "ForeArm"); hj = jn.replace("Arm", "Hand")
            ua = float(np.linalg.norm(J[fj] - jw)); fd = J[hj] - J[fj]; fd /= np.linalg.norm(fd)
            sw = (wq - jw) @ bd
            near = np.linalg.norm((wq - jw) - np.outer(sw, bd), axis=1) < 0.12     # the sleeve, not a cape beside it
            ring = wq[near & (np.abs(sw - ua) < 0.025)]; fore = wq[near & (sw > ua + 0.02)]
            if len(ring) > 30 and len(fore) > 60:
                Ew = ring.mean(0)
                m2 = fore.mean(0); sv2, vt2 = np.linalg.svd(fore - m2, full_matrices=False)[1:]
                u2 = vt2[0] * (1 if vt2[0].dot(fd) > 0 else -1)
                span2 = float(np.ptp((fore - m2) @ vt2[0]))
                if sv2[0] < 1.3 * sv2[1] or span2 < 0.10:
                    # not a sleeve (a puff, a cuff, a frill: no clear long axis): leave it to the first stage
                    print("ELBOW-SKIP", name, fj, round(float(sv2[0] / max(sv2[1], 1e-9)), 2), round(span2, 3))
                    continue
                a2 = np.cross(u2, fd); s2 = np.linalg.norm(a2); c2 = float(np.clip(u2.dot(fd), -1, 1))
                deg2 = math.degrees(math.atan2(s2, c2))
                rep[f"limb_{fj}"] = {"deg": round(deg2, 2)}
                if deg2 > 8:
                    R2 = rodrigues(a2 / s2 * math.atan2(s2, c2))
                    # the sheet point that lands on the elbow, and its distance along the sheet axis
                    es = js + ((Ew - jw) @ (Rl @ Rb)) / Sv      # (the fit puts wq - perp: jw -> ldst)
                    je = sg * (es[ax] - pc[ax])
                    L2 = {"axis": ax, "sign": sg, "ramp": [round(float(je - 0.02 / Sv[ax]), 5), round(float(je + 0.05 / Sv[ax]), 5)],
                          "src": L["src"], "dst": [round(float(v), 5) for v in (J[fj] + R2 @ (jw - Ew))],
                          "scale": L["scale"], "rot_l": [[round(v, 6) for v in rr] for rr in (R2 @ Rl).tolist()]}
                    limbs.append(L2)
                    print("ELBOW", name, fj, round(deg2, 1))
    if slot == "chest" and len(vshift) == 2 and max(vshift) < -0.015:
        # both sleeves had to come down to meet the arms: the top sits too high. Lower it (next run of this tool)
        ad = RULES.setdefault(f"{tag}_{outfit}", {"pieces": {}}).setdefault("adjust", {}).setdefault(name, {})
        d_ = ad.get("d", [0, 0, 0]); d_[2] = round(d_[2] + 0.9 * float(np.mean(vshift)), 4); ad["d"] = d_
        rerun.append(name)
    # ---- the slot's other rules from the common outfit, names changed
    cfg = json.loads(json.dumps(COMMON.get(cname, {})).replace("_common", f"_{outfit}"))
    for k in ("base", "limbs", "align", "aim", "aim_vec", "ring_normal", "narrow", "slim"):
        if not (outfit == "common" and k in ("narrow", "slim")):     # the common outfit keeps its own (owner: slim headband)
            cfg.pop(k, None)
    cfg["base"] = base
    if limbs: cfg["limbs"] = limbs
    if tag == "m" and slot in ("chest", "legs", "waist"):
        cfg["drop_inside"] = 0       # the male torso and thighs start inside the cloth: the membrane step cut real cloth
    if slot == "feet":
        cfg["drop_inside"] = 0
        # boots: shaft aimed along the shin, pivot at the ankle (the common boots' `align`), heights from this sheet
        al = json.loads(json.dumps(COMMON[cname].get("align", {})))
        sole = float(p[:, 2].min()); top = float(p[:, 2].max())
        z0 = sole + 0.20 / s; z1 = min(top - 0.05 / s, sole + 0.45 / s)
        if z1 - z0 > 0.06 / s:
            al.update({"shaft_z": [round(z0, 4), round(z1, 4)], "ankle_z": round(sole + 0.098 / s, 4)})
            cfg["align"] = al
            rep["align"] = al["shaft_z"]
    hem_z = tb[2] + sz * (p[:, 2].min() - pc[2])
    kn_, an_ = J["LeftLeg"][2], J["LeftFoot"][2]
    if slot == "legs":   # thighs always; the shins only when the hem covers most of them (trousers, not a robe or skirt)
        low = not rep.get("skirt") and hem_z < kn_ - 0.6 * (kn_ - an_)
        cfg.setdefault("hides", {})["regions"] = ["LeftUpLeg", "RightUpLeg"] + (["LeftLeg", "RightLeg"] if low else [])
        if not low:      # a robe or short hem: skin just under the hem stays drawn (no cut edge below the cloth)
            cfg["hides"]["zmin"] = round(float(hem_z) + 0.04, 4)
        else:
            cfg["hides"].pop("zmin", None)
        rep["hem_z"] = round(float(hem_z), 3)
    if tag == "f" and slot == "legs" and not rep.get("skirt"):     # owner: female legwear form-fitting
        cfg["slim"] = {"inner": 0.003, "k": 0.45, "smooth": 30, "from": cfg.get("push", {}).get("clearance", 0.005)}
    if slot == "chest":      # open backs and straps: hide only skin right under the cloth
        cfg.setdefault("hides", {})["cover_dist"] = 0.02
    if slot == "hands":      # hide hand skin only past the cuff opening (the male forearm is weighted to Hand far up)
        cfg.setdefault("hides", {})["beyond_cuff"] = 0.035
        cfg["cuff_tuck"] = {"len": 0.025, "gap": 0.003}          # the opening's lining drawn onto the wrist (fit_outfit)
    out_rules[name] = cfg
    report[name] = rep
    print("AUTO", name, rep)

key = f"{tag}_{outfit}"
# re-read the file now: other outfits' rules (and hand edits made while this ran) must not be overwritten with the
# copy loaded at start-up (2026-12-13, pass-3 review). This run rewrites only its own outfit's entry.
_disk = json.load(open(RULES_PATH))
_mine = RULES.get(key)
RULES = _disk
if _mine is not None and key not in RULES: RULES[key] = _mine
elif _mine is not None and "adjust" in _mine:             # this run's own "lower the top" step (rerun) is kept
    RULES[key]["adjust"] = _mine["adjust"]
old = RULES.get(key, {"pieces": {}})
if rerun: print("AUTO RERUN (top lowered, run again):", rerun)
# keep a piece's hand-set rules across re-runs (slim, drape, push "over", ...): the cfg above is rebuilt from the
# common template every run, and a re-placed hood lost its hug rule that way (2026-12-12)
for name_, cfg_ in out_rules.items():
    prev_ = old.get("pieces", {}).get(name_, {})
    for k_, v_ in prev_.items():
        if k_ not in cfg_:
            cfg_[k_] = v_
        elif isinstance(v_, dict) and isinstance(cfg_[k_], dict):
            for k2, v2 in v_.items():
                cfg_[k_].setdefault(k2, v2)
# r11: `override` (per outfit, per piece) wins over the template: a hand-set slim/hides the template also sets
for name_, ov_ in old.get("override", {}).items():
    if name_ in out_rules:
        for k_, v_ in ov_.items():
            if v_ is None: out_rules[name_].pop(k_, None)
            elif isinstance(v_, dict) and isinstance(out_rules[name_].get(k_), dict): out_rules[name_][k_].update(v_)
            else: out_rules[name_][k_] = v_
old.setdefault("pieces", {}).update(out_rules)
order = [n for n in [f"{tag}_legs_{outfit}", f"{tag}_chest_{outfit}", f"{tag}_waist_{outfit}", f"{tag}_feet_{outfit}.L",
                     f"{tag}_feet_{outfit}.R", f"{tag}_hands_{outfit}.L", f"{tag}_hands_{outfit}.R", f"{tag}_head_{outfit}", f"{tag}_neck_{outfit}", f"{tag}_ring_{outfit}.L", f"{tag}_ring_{outfit}.R"] if n in pieces]
old["order"] = order
old["_auto"] = "written by auto_place.py; hand edits to base/limbs are lost on the next run"
RULES[key] = old
txt = json.dumps(RULES, indent=1)
txt = re.sub(r'\[\s+([^\[\]{}]*?)\s+\]', lambda m: '[' + ' '.join(m.group(1).split()) + ']', txt)
open(RULES_PATH, "w").write(txt)
C.save_json(f"{P['working']}/outfit_{outfit}_autoplace.json", report)
print("AUTO OK", len(out_rules))
