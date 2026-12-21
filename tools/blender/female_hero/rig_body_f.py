"""Rig and pose the 1/500 FEMALE hero body (female_hero/renorm.py has put it in this rig's frame, figure z -0.5..0.5): reuses beach_enemies/rig_mariner.py's rig() and apply_pose(), with this body's
bones/weights/poses swapped in. Previews: stance (4) and run (6) frames from the iso, side and front studio cameras.
KIT_ART_SCALE=2 blender -b --python tools/blender/female_hero/rig_body_f.py -- [--label=body_f500n] [--clothes=split_wrapn] [--anims=stance,run] [--views=iso,side,front]
Frames -> build/mockups/hero_test/anim_<anim>_<view>_<f>.png. Axes: -y front, +x = +x (r_ bones are -x), z up, joints in glb units."""
import math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL))
sys.path[:0] = [BL, os.path.join(BL, "beach_enemies"), os.path.join(BL, "hero_test")]
os.environ.setdefault("KIT_ART_SCALE", "2")
import bpy, mathutils  # noqa
import numpy as np
import rig_mariner as RG
from hero_v6.sdf_core import VoxelCanvas
from hero_v6.render_engine import build_blender_mesh, setup_dark_studio_scene, render_view

# ---- bones (measured on body_v250_fix: arm axis z 0.29, shoulder x .18, elbow .31, wrist .43; hip z -.05, knee -.22, ankle -.45)
def arm(s, side):
    x = lambda v: s * v
    return {f"{side}_upper": ("chest", (x(.16), .02, .29), (x(.31), .015, .29)), f"{side}_lower": (f"{side}_upper", (x(.31), .015, .29), (x(.43), -.01, .295)),
            f"{side}_hand": (f"{side}_lower", (x(.43), -.01, .295), (x(.50), -.015, .292))}
def leg(s, side):
    x = lambda v: s * v
    return {f"{side}_thigh": ("pelvis", (x(.07), .01, -.05), (x(.072), .005, -.23)), f"{side}_shin": (f"{side}_thigh", (x(.072), .005, -.23), (x(.08), .02, -.44)),
            f"{side}_foot": (f"{side}_shin", (x(.08), .02, -.44), (x(.082), -.07, -.50))}
BONES = {"pelvis": (None, (0, 0, -.04), (0, 0, .12)), "chest": ("pelvis", (0, 0, .12), (0, 0, .31)), "neck": ("chest", (0, .005, .31), (0, .005, .37)),
         "head": ("neck", (0, .005, .37), (0, .005, .50))}
BONES.update(arm(-1, "r")); BONES.update(arm(1, "l")); BONES.update(leg(-1, "r")); BONES.update(leg(1, "l"))
BONES["lantern"] = ("l_hand", (.47, 0, .29), (.47, 0, .20)); BONES["weapon"] = ("r_hand", (-.47, 0, .29), (-.47, 0, .20))   # unused, apply_pose expects them
VARIANT = os.environ.get("RIG_VARIANT", "")           # "down": a body made with its arms already down (Hero Body Test.glb), measured below
if VARIANT == "down":
    for side, sg in (("l", 1), ("r", -1)):
        BONES[f"{side}_upper"] = ("chest", (sg * .125, .01, .30), (sg * .165, .01, .12))
        BONES[f"{side}_lower"] = (f"{side}_upper", (sg * .165, .01, .12), (sg * .185, .01, -.04))
        BONES[f"{side}_hand"] = (f"{side}_lower", (sg * .185, .01, -.04), (sg * .19, .015, -.12))
        BONES[f"{side}_thigh"] = ("pelvis", (sg * .065, .01, -.05), (sg * .078, .0, -.22))
        BONES[f"{side}_shin"] = (f"{side}_thigh", (sg * .078, .0, -.22), (sg * .10, .02, -.44))
        BONES[f"{side}_foot"] = (f"{side}_shin", (sg * .10, .02, -.44), (sg * .10, -.07, -.50))
    BONES["neck"] = ("chest", (0, .005, .32), (0, .005, .38)); BONES["head"] = ("neck", (0, .005, .38), (0, .005, .50))
    BONES["chest"] = ("pelvis", (0, 0, .12), (0, 0, .32))
REST_ARM = float(os.environ.get("REST_ARM", "0"))     # the body's arms were already lowered this many degrees (repose_body.py): move the arm bones with them
if REST_ARM:
    def _lower(p, side, head):
        a = math.radians(REST_ARM) * (1 if side == "l" else -1); c, s_ = math.cos(a), math.sin(a)
        dx, dz = p[0] - head[0], p[2] - head[2]
        return (head[0] + dx * c + dz * s_, p[1], head[2] - dx * s_ + dz * c)
    for side in "lr":
        hd = BONES[f"{side}_upper"][1]
        for b in ("upper", "lower", "hand"):
            par, h, t = BONES[f"{side}_{b}"]; BONES[f"{side}_{b}"] = (par, _lower(h, side, hd), _lower(t, side, hd))
BONES["lantern"] = ("l_hand", BONES["l_hand"][2], (BONES["l_hand"][2][0], 0, BONES["l_hand"][2][2] - .1)); BONES["weapon"] = ("r_hand", BONES["r_hand"][2], (BONES["r_hand"][2][0], 0, BONES["r_hand"][2][2] - .1))
ORDER = list(BONES); DEFORM = [b for b in ORDER if b not in ("lantern", "weapon")]

SNAP = {}
def dilate_n(m, k):
    m = m.copy()
    for _ in range(k):
        o = m.copy()
        for ax in range(3):
            for sh in (1, -1):
                r = np.roll(m, sh, ax); o |= r
        m = o
    return m
def snap_to_body(pm):
    """clothes shells take the weights of the nearest body voxel (flood the body's index outward), so a shell deforms exactly with the skin under it"""
    occ, org, HVv, zmin = SNAP["occ"], SNAP["org"], SNAP["hv"], SNAP["zmin"]; nx, ny, nz = occ.shape
    src = np.full(occ.shape + (3,), -1, np.int32); I = np.indices(occ.shape).transpose(1, 2, 3, 0).astype(np.int32); src[occ] = I[occ]
    for _ in range(12):
        for ax in range(3):
            for sh in (1, -1):
                r = np.roll(src, sh, ax); bad = (src[..., 0] < 0) & (r[..., 0] >= 0); src[bad] = r[bad]
    out = pm.copy(); ijk = np.stack([pm[:, 0] * HVv - org[0], pm[:, 1] * HVv - org[1], (pm[:, 2] - zmin) * HVv - org[2]], 1)
    ii = np.clip(np.round(ijk).astype(int), 0, np.array(occ.shape) - 1); sv = src[ii[:, 0], ii[:, 1], ii[:, 2]]; ok = sv[:, 0] >= 0
    back = np.stack([(sv[:, 0] + org[0]) / HVv, (sv[:, 1] + org[1]) / HVv, (sv[:, 2] + org[2]) / HVv + zmin], 1)
    ok &= np.abs(back - pm).max(1) < 0.06                           # np.roll wraps round the grid edge: never snap further than the shell is thick
    SNAP['far'] = ~ok; out[ok] = back[ok]; print("snap: mean shift", float(np.abs(out - pm).mean()), "max", float(np.abs(out - pm).max()), flush=True)
    return out
def compute_weights(pm, part):
    if SNAP: pm = snap_to_body(pm)
    n = len(pm); x, y, z = pm.T; SIG = float(os.environ.get("RIG_SIG", "0.03"))
    d = {b: RG._seg_dist(pm, BONES[b][1], BONES[b][2]) for b in DEFORM}
    allow = {b: np.ones(n, bool) for b in DEFORM}
    for b in ("r_upper", "r_lower", "r_hand"): allow[b] = (x < -0.08) & ((z > -0.2) & (z < 0.335) if (REST_ARM or VARIANT) else 0.12)
    for b in ("l_upper", "l_lower", "l_hand"): allow[b] = (x > 0.08) & ((z > -0.2) & (z < 0.335) if (REST_ARM or VARIANT) else 0.12)
    for b in ("r_thigh", "r_shin", "r_foot"): allow[b] = (z < 0.06) & (x < 0.02)
    for b in ("l_thigh", "l_shin", "l_foot"): allow[b] = (z < 0.06) & (x > -0.02)
    for b in ("neck", "head"): allow[b] = (z > 0.33) & ((np.abs(x) < 0.13) | (z > 0.37))      # hair tufts reach past |x| .13 above the ears
    logit = np.stack([np.where(allow[b], -(d[b] / SIG) ** 2, -1e9) for b in DEFORM], 1)
    for i, b in enumerate(DEFORM):            # the shoulder cap turns with the arm only gradually: arms win from |x| ~ .21 outwards
        if b[2:] in ("upper", "lower", "hand"): logit[:, i] -= ((np.clip(0.15 - np.abs(x), 0, None) / 0.03) ** 2 * 4.0 if VARIANT else (np.clip(0.21 - np.abs(x), 0, None) / 0.05) ** 2 * 2.0)
    for i, b in enumerate(DEFORM):            # the hip blends: the thigh takes over gradually below the crotch (no hole between pelvis and thigh)
        if b[2:] in ("thigh", "shin", "foot"): logit[:, i] -= (np.clip(z + 0.10, 0, None) / 0.07) ** 2 * 1.5
    logit -= logit.max(1, keepdims=True)
    w = np.exp(logit); w /= w.sum(1, keepdims=True)
    W = {b: w[:, i].astype(np.float32) for i, b in enumerate(DEFORM)}
    if SNAP and len(SNAP.get('far', [])) == n:                          # hanging belt pieces (pouch, strap) that sit clear of the body ride the pelvis rigidly
        rig_ = SNAP['far'] & (z > -0.33) & (z < 0.06)
        if 'belt' in SNAP:
            bo, bor = SNAP['belt']; ib = np.clip(np.round(np.stack([x * SNAP['hv'] - bor[0], y * SNAP['hv'] - bor[1], (z - SNAP['zmin']) * SNAP['hv'] - bor[2]], 1)).astype(int), 0, np.array(bo.shape) - 1)
            rig_ |= bo[ib[:, 0], ib[:, 1], ib[:, 2]]
        for b in DEFORM: W[b][rig_] = 0.0
        W["pelvis"][rig_] = 1.0
    W["lantern"] = np.zeros(n, np.float32); W["weapon"] = np.zeros(n, np.float32)
    return W
RG.BONES, RG.ORDER, RG.DEFORM, RG.compute_weights = BONES, ORDER, DEFORM, compute_weights

# ---- poses (degrees, XYZ about the bone head). Arms: lower about y, then swing about x -> composed as one matrix.
def armrot(side, lower, swing=0.0):
    s = 1 if side == "l" else -1
    m = mathutils.Euler((math.radians(swing), 0, 0)).to_matrix() @ mathutils.Euler((0, math.radians(s * lower), 0)).to_matrix()
    return tuple(math.degrees(a) for a in m.to_euler("XYZ"))
def get_pose(anim, fi, nf):
    ph = fi / float(nf) * math.tau; s, c = math.sin(ph), math.cos(ph)
    if anim == "stance":       # arms down, a slow breath
        return {"pelvis": (0, 0, 0), "chest": (1.5 * s, 0, 0), "head": (-1.5 * s, 0, 0), "r_upper": armrot("r", LOW74, 1.5 * s), "l_upper": armrot("l", LOW74, -1.5 * s),
                "r_lower": (-8, 0, 0), "l_lower": (-8, 0, 0), "bob": 0.002 * (1 + s)}
    if anim == "run":
        return {"pelvis": (8, 3 * s, 6 * s), "chest": (8, -3 * s, -8 * s), "head": (-8, 0, 3 * s),
                "r_thigh": (-38 * s, 0, 0), "l_thigh": (38 * s, 0, 0),
                "r_shin": (10 + 50 * max(0.0, -math.cos(ph - 0.9)), 0, 0), "l_shin": (10 + 50 * max(0.0, math.cos(ph - 0.9)), 0, 0),
                "r_foot": (-10 * s, 0, 0), "l_foot": (10 * s, 0, 0),
                "r_upper": armrot("r", LOW72, 32 * s), "l_upper": armrot("l", LOW72, -32 * s), "r_lower": (-50, 0, 0), "l_lower": (-50, 0, 0), "bob": 0.02 * abs(c)}
    return {}
LOW74 = 0 if VARIANT else 74 - REST_ARM; LOW72 = 0 if VARIANT else 72 - REST_ARM
ANIMS = [("stance", 4), ("run", 6)]

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = {a.split("=")[0][2:]: a.split("=")[1] for a in args if a.startswith("--") and "=" in a}
    label = opt.get("label", "f500n"); views = opt.get("views", "iso,side,front").split(","); anims = opt.get("anims", "stance,run").split(",")
    D = os.path.join(REPO, "build", "mockups", "female_hero"); t0 = time.time()
    d = np.load(os.path.join(D, f"body_{label}.npz")); occ = d["occ"]; org = d["origin"]
    clo = opt.get("clothes")                                   # --clothes=wrap: skin the fitted clothes (clothes_wrap.npz) with the body, same weights by position
    if clo:
        c = np.load(os.path.join(D, f"clothes_{clo}.npz")); lo = np.minimum(org, c["origin"]).astype(int); hi = np.maximum(org + occ.shape, c["origin"] + c["occ"].shape).astype(int); shp = hi - lo
        cv = VoxelCanvas(nx=shp[0], ny=shp[1], nz=shp[2], x0=float(lo[0]), y0=float(lo[1]), z0=float(lo[2]))
        for src, o_ in ((d, org), (c, c["origin"])):
            o = np.array(o_).astype(int) - lo; sl = tuple(slice(o[i], o[i] + src["occ"].shape[i]) for i in range(3)); m = src["occ"]
            if src is c and os.environ.get('RIG_DROP'): m = m & ~np.isin(c['part'], [int(t) for t in os.environ['RIG_DROP'].split(',')])
            cv.occ[sl] |= m; cv.rgb[sl][m] = src["rgb"][m]; cv.mat[sl][m] = src["mat"][m]; cv.part[sl][m] = 1
        org = lo; BELT = dilate_n(c['occ'] & (c['part'] == 4), 2); SNAP['belt'] = (BELT, np.array(c['origin']).astype(int)); SNAP.update(occ=np.pad(d['occ'], 0), org=np.array(d['origin']).astype(int), hv=float(d['hv']), zmin=float(d['zmin']))
    else:
        cv = VoxelCanvas(nx=occ.shape[0], ny=occ.shape[1], nz=occ.shape[2], x0=org[0], y0=org[1], z0=org[2])
        cv.occ[:] = occ; cv.rgb[:] = d["rgb"]; cv.mat[:] = d["mat"]; cv.part[:] = d["part"]
    hv_vox, _, _ = cv.height_voxels(); zmin, HV = float(d["zmin"]), float(d["hv"])
    scene = setup_dark_studio_scene(samples=12)
    root, objs, vs, quads = build_blender_mesh(cv, target_world_height=1.65, canonical_height=hv_vox)
    arm_ = RG.rig(objs, cv, vs, zmin, HV)
    if os.environ.get("RIG_VERTEX", "1") == "1":              # weights per VERTEX position (shared corners get identical weights): no cracks between neighbouring voxel faces
        _h, k_min, _ = cv.height_voxels(); z_shift = float(k_min) + float(cv.z0); sc = HV * vs
        for obj in objs:
            nv = len(obj.data.vertices)
            if nv == 0: continue
            co = np.empty(nv * 3, np.float32); obj.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
            pm = np.stack([co[:, 0] / sc, co[:, 1] / sc, (co[:, 2] / vs + z_shift - 0.5) / HV + zmin], 1).astype(np.float32)
            Wv = compute_weights(pm, None)
            # a quad whose corners lean on DIFFERENT bones (the hand against the hip, the arm against the ribs) would stretch into a long sliver: make such quads rigid, weighted at their centre
            if nv % 4 == 0:
                names = list(Wv); A = np.stack([Wv[b] for b in names], 1); dom = A.argmax(1).reshape(-1, 4); adj = np.zeros((len(names), len(names)), bool)
                for i_, a_ in enumerate(names):
                    for j_, b_ in enumerate(names): adj[i_, j_] = (a_ == b_) or BONES[a_][0] == b_ or BONES[b_][0] == a_ or (BONES[a_][0] == BONES[b_][0] and a_[0] != b_[0] and a_[2:] == b_[2:] is False)
                bad = np.zeros(len(dom), bool)
                for c_ in range(1, 4): bad |= ~adj[dom[:, 0], dom[:, c_]]            # only corners on bones that are NOT neighbours in the skeleton (hand vs hip) make a sliver
                if bad.any():
                    cen = pm.reshape(-1, 4, 3).mean(1)[bad]; Wc = compute_weights(cen, None); Ac = np.stack([Wc[b] for b in names], 1)
                    A4 = A.reshape(-1, 4, len(names)); A4[bad] = Ac[:, None, :]; A = A4.reshape(-1, len(names)); Wv = {b: A[:, i] for i, b in enumerate(names)}
                    print("rigid quads", int(bad.sum()), "of", nv // 4, flush=True)
            for g in list(obj.vertex_groups): obj.vertex_groups.remove(g)
            for b, w in Wv.items():
                nzv = np.nonzero(w > 1e-3)[0]
                if len(nzv) == 0: continue
                vg = obj.vertex_groups.new(name=b); qv = np.clip(np.rint(w[nzv] * 40).astype(int), 1, 40)
                for v in np.unique(qv): vg.add(nzv[qv == v].tolist(), float(v) / 40.0, "REPLACE")
    print("rigged", len(objs), "meshes", quads, "quads", f"{time.time()-t0:.0f}s", flush=True)
    VIEW = dict(iso=(35, 28), side=(-90, 0), front=(0, 0))
    for an, nf in ANIMS:
        if an not in anims: continue
        for f in range(nf):
            RG.apply_pose(arm_, objs, an, f, nf, get_pose)
            for v in views:
                az, el = VIEW[v]; a, e = math.radians(az), math.radians(el); r = 6.5; tz = 0.85
                cam = (-r * math.cos(e) * math.sin(a), -r * math.cos(e) * math.cos(a), tz + r * math.sin(e))
                render_view(scene, os.path.join(D, f"anim{opt.get('tag', '')}_{an}_{v}_{f}.png"), cam, (0, 0, tz), res=(480, 480), ortho_scale=2.1)
            print(an, f, f"{time.time()-t0:.0f}s", flush=True)
    print("done", f"{time.time()-t0:.0f}s")
