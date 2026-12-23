"""General builders for armour, capes, helmets, hats, belts and what hangs from them, for either body. Use:  from gear import *   (brings
shapes and kit in). Sizes, shapes and textures are parameters: every garment still gets its own numbers from its own picture.

  armor_plate   one hard, rigid plate cut from any grid: outline, bulge, ridge, flare, rolled rim, rivets     jag   pointed lower edge for it
  lames         a row of overlapping plates (upper over lower)       pauldron, tassets, fauld, cop (knee, elbow), greave, sabaton   ready sets
  scales        overlapping scales over any grid                    spike, spike_row   spikes, claws, horns, teeth
  helm_grid     smooth shell round the head to lay plates on        helmet (open face), visor_helmet (closed), comb, hat
  mantle_grid   cloth hanging from the neck over the shoulders      cape (long), short_cape, cowl (hood down), lining
  belt, hip_point, sack, bottle, lathe, scroll, hung_chain, necklace
  hem_band      strip of the "border" sheet along an edge           fur_trim, ragged_hem, net (knotted cords), feather (plume)

Hard pieces are rigid: one set of weights for a whole plate, best ONE bone. A plate that shares two bones of a bending limb shrinks when it
bends (half and half at a knee bent 143 degrees: to a third of its size), so nothing here does; armor_plate prints WARN if yours would.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapes import *

SIDE = {1: "Left", -1: "Right"}
JOINTS = [(s + a, s + b) for s in ("Left", "Right") for a, b in (("Arm", "ForeArm"), ("ForeArm", "Hand"), ("UpLeg", "Leg"), ("Leg", "Foot"))]


def curve(f, x):
    """a number or a function -> values at x"""
    return np.array([float(f(a)) for a in x]) if callable(f) else np.full(len(x), float(f))


def drop_arms(W, share=1.0):
    """weights with (a share of) the arm bones taken out, for cloth that must not swing with the arm; what is left keeps its proportions"""
    W = np.array(W, float); ix = [i for b, i in body.bi.items() if any(k in b for k in ("Arm", "Hand"))]
    W[..., ix] *= (1 - np.broadcast_to(share, W.shape[:-1]))[..., None]; t = W.sum(-1, keepdims=True)
    return np.where(t > 0.05, W / np.maximum(t, 1e-9), bone(Spine2=1.0))


def arm_share(W, P, share=0.36, x0=0.12, x1=0.23):
    """weights for cloth lying over the shoulders: on top it goes with the arm, what hangs down in front and behind stays with the chest, except that beside
    the arm it gives way by share (growing from x0 to x1 from the midline), so it is drawn in when the arm comes down instead of twisting"""
    k = sstep(1.530, 1.475, P[..., 2]); W = drop_arms(W, k); a = (share * k * sstep(x0, x1, np.abs(P[..., 0])))[..., None]
    return W * (1 - a) + a * np.where(P[..., :1] > 0, bone(LeftArm=1.0), bone(RightArm=1.0))


def angle_of(P):
    """angle round the body axis (0 front, +90 her left) of points"""
    return np.degrees(np.arctan2(P[..., 0], -(P[..., 1] - cy(P[..., 2]))))


def add_rings(pc, P, mat, W, tag="", flip=False):
    """closed rings P[row, point] with seamless UVs whose scale stays even where the rings get small (crowns, brims, bottles)"""
    P = np.asarray(P, float); nv, nu = P.shape[:2]; W = np.asarray(W, float); W = np.broadcast_to(W, (nv, nu, NB)) if W.ndim == 1 else W
    C = np.linalg.norm(np.roll(P, -1, 1) - P, axis=2).sum(1); v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]) * tile(mat); i = 0
    while i < nv - 1:
        j = i + 1
        while j < nv - 1 and max(C[i:j + 2]) < 1.7 * max(min(C[i:j + 2]), 1e-6):
            j += 1
        rep = max(1, round(C[i:j + 1].mean() * tile(mat) * 2)) / 2 if C[i:j + 1].mean() * tile(mat) > 0.75 else max(1, round(C[i:j + 1].mean() * tile(mat) * 8)) / 8
        U = np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * rep, (j - i + 1, nu + 1)), np.broadcast_to(v[i:j + 1, None], (j - i + 1, nu + 1))])
        pc.cloth(Cloth(tag, P[i:j + 1], U, mat, W[i:j + 1].copy(), wrap=True), flip=flip); i = j


# ================================================================ hard plates
def underlayer(P, W, wrap=False):
    """tell the solver that this grid of points is worn underneath: cloths with on_layers set keep clear of it"""
    a, b = P.shape[:2]; LAYERS.append((P.reshape(-1, 3), [(i * b + j, i * b + (j + 1) % b, (i + 1) * b + (j + 1) % b, (i + 1) * b + j) for i in range(a - 1) for j in range(b if wrap else b - 1)], np.asarray(W).reshape(-1, NB)))


def arm_uv(V):
    """skin_layer(uv=arm_uv, period=0.28): woven cloth or mail wrapped round the arms. Make sleeves their own skin_layer: torso_uv and box projection stretch on them"""
    s = np.where(V[:, 0] >= 0, 1, -1); a = np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.515); return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.28, np.abs(V[:, 0]) + 0 * s])


def armor_plate(pc, c, v0, v1, left, right, lift=0.012, mat="steel", thick=0.0035, weights=None, bulge=0.0, ridge=0.0, flare=0.0, lip=0.0,
                tilt=0.0, rim=0.006, stud=0.0, edge="plain", nv=13, nu=17, name="plate"):
    """One rigid plate lying on grid c (torso_grid, limb_grid, skirt_grid, helm_grid ...). Outline: lower edge v0 and upper edge v1, numbers or
    functions of q (0..1 across); sides left and right, numbers or functions of t (0..1 up); all 0..1 of c. Metres: lift off the grid, bulge
    in the middle, ridge (keel down the middle), flare (lower edge turned out), lip (upper edge turned out), tilt (stands off evenly toward
    the lower edge). rim: width of the rolled edge, 0 = none; stud: spacing of the rivets. weights: None = the mean under it, or one weight
    vector such as bone(LeftLeg=1). Returns the outer Cloth, to put spikes, scales or straps on.
    It is not solved, so give it lift enough; cloths with on_layers set keep clear of it."""
    if FAST:
        nv, nu = max(7, nv * 2 // 3), max(9, nu * 2 // 3)
    nu += 1 - nu % 2; t = np.linspace(0, 1, nv); q = np.linspace(0, 1, nu); T, Q = np.meshgrid(t, q, indexing="ij"); a, b = c.P.shape[:2]
    lo, hi, l, r = curve(v0, q), curve(v1, q), curve(left, t), curve(right, t)
    FV = np.clip(lo + (hi - lo) * T, 0, 1) * (a - 1); FU = (l[:, None] + (r - l)[:, None] * Q) * (b if c.wrap else b - 1); N = unit(c.at(FV, FU, outward(c)))
    P = c.at(FV, FU) + N * (lift + bulge * np.sin(np.pi * Q) * np.sin(np.pi * T) + ridge * (1 - np.abs(2 * Q - 1)) ** 1.4 + flare * (1 - T) ** 3 + lip * T ** 5 + tilt * (1 - T))[..., None]
    L = lambda ax: np.concatenate([np.zeros_like(np.take(P, [0], ax)[..., 0]), np.cumsum(np.linalg.norm(np.diff(P, axis=ax), axis=2), ax)], ax)
    w = c.at(FV, FU, c.W).reshape(-1, NB).mean(0) if weights is None else np.asarray(weights, float)
    for x, y in JOINTS:
        if min(w[body.bi[x]], w[body.bi[y]]) > 0.12:
            log(f"WARN {pc.name} {name}: shares {x} and {y}, it will shrink when the joint bends; give weights=bone(...)")
    o = Cloth(name, P, np.dstack([L(1) * tile(mat) + (l[0] * 7) % 1, L(0) * tile(mat) + (lo[0] * 5) % 1]), mat, np.broadcast_to(w, (nv, nu, NB)).copy())
    plate(pc, o, thick, edge if rim else None, rim or 0.005, stud); o.N = outward(o); underlayer(P, o.W); return o


def jag(base, depth, n=1, power=0.75):
    """edge function for v0: n + 1 points hang down to base, arcs of this depth (in v) between them. n = 0: one point in the middle, depth lower"""
    if n == 0:
        return lambda q: base - depth * (1 - abs(2 * q - 1)) ** 1.2
    return lambda q: base + depth * np.sin(np.pi * ((n * min(q, 0.99999)) % 1.0)) ** power


def lames(pc, c, n, v0, v1, left, right, overlap=0.35, lift=0.010, step=0.0065, shape=None, weights=None, name="lame", **kw):
    """n overlapping plates between v0 and v1 of grid c, each rigid, the upper one over the next. shape(q) -> change of the lower (and upper)
    edge in v, e.g. an arc or a point; weights: None = mean under each, a vector, or a function(k, 0 = top) -> vector. kw: as armor_plate"""
    H = (v1 - v0) / n; out = []; f = shape or (lambda q: 0.0)
    for k in reversed(range(n)):
        t1 = v1 - k * H; t0 = t1 - H * (1 + (overlap if k < n - 1 else 0))
        out.append(armor_plate(pc, c, lambda q: t0 + f(q), lambda q: t1 + (f(q) if k else 0.5 * f(q)), left, right, lift=lift, tilt=step, weights=weights(k) if callable(weights) else weights, name=f"{name}{k}", **kw))
    return out[::-1]


def pauldron(pc, sg, x0=0.140, x1=0.335, n=3, cap=0.50, span=(-100, 100), lift=0.016, bulge=0.012, lip=0.012, overlap=0.35, step=0.006, shape=None, mat="steel", **kw):
    """shoulder cop (its share cap of the length) and n lames down the upper arm, from x0 to x1 from the midline; span: degrees round the arm, 0 top, 90 front.
    All of it turns with the upper arm, so x0 must not go further in than the joint less 2 or 3 cm. Returns [cop, lames ...]"""
    c = limb_grid("pauldron", "arm", sg, x1, x0, 0.0, mat, nv=22, nu=64); w = bone(**{SIDE[sg] + "Arm": 1.0}); a, b = span[0] / 360, span[1] / 360
    k = lambda t: 1 - 0.30 * t ** 3                                # the cop narrows toward the neck
    L = lames(pc, c, n, 0.0, 1 - cap + 0.02, a * 0.88, b * 0.88, overlap, lift, step, shape, weights=w, mat=mat, **kw) if n else []
    kw.pop("nv", 0); kw.pop("nu", 0)
    return [armor_plate(pc, c, 1 - cap - 0.10, 1.0, lambda t: a * k(t), lambda t: b * k(t), lift + step * 0.8, mat, weights=w, bulge=bulge, lip=lip, name="cop", nv=17, nu=25, **kw)] + L


def run_extra(lift=0.006, need=0.003, most=0.008):
    """extra for skin_layer(..., lift=lift, extra=run_extra(lift)): lifts tight cloth a little more (up to most) where the skin comes within need of it on the run frames, as in the hip crease,
    and between the thighs. Use it for every tight legging"""
    from mathutils.kdtree import KDTree
    def f(V, N):
        W = body.weights(V); E = np.zeros(len(V)); T = KDTree(len(V)); [T.insert(p, i) for i, p in enumerate(V)]; T.balance(); I = np.array([[x[1] for x in T.find_n(p, 10)] for p in V])
        for _ in range(2):
            for M, bv in RUNF:
                d = B.signed(bv, B.lbs(V + N * (lift + E)[:, None], W, M)[0], 0.03)[0]; E = np.clip(np.maximum(E, E + need - d), 0, most)
            E = E[I].mean(1)
        z = V[:, 2] - (CFG["hip"] - 0.148); i = np.clip(-N[:, 0] * np.where(V[:, 0] >= 0, 1, -1), 0, 1)      # high on the inner thighs, where the legs touch at rest and part in the run
        return np.maximum(E, 0.005 * sstep(0.35, 0.7, i) * np.interp(z, [-0.16, -0.11, 0.0, 0.05], [0, 1, 1, 0]))
    return f


def skirt_grid(name, th0, th1, z0, z1, lay, mat, side, nv=24, nu=40):
    """grid over the hips and thighs, lay metres outside the shared skirt surface, th0 and th1 numbers or functions of v (0 low .. 1 up), moving with one leg (side +1 her left, -1 her right) like the skirt gores"""
    V, A = np.meshgrid(np.linspace(0, 1, nv), np.linspace(0, 1, nu), indexing="ij"); v = V[:, 0]; a, b = curve(th0, v), curve(th1, v); T = a[:, None] + (b - a)[:, None] * A; Z = curve(z0, T[0])[None] + (curve(z1, T[0]) - curve(z0, T[0]))[None] * V
    return Cloth(name, pol(T, Z, skirtR(T, Z) + lay), np.dstack([np.radians(T) * 0.18 * tile(mat), Z * tile(mat)]), mat, skirtW(T, Z, side))


def tassets(pc, sg, th0=14, th1=74, z0=0.80, z1=1.10, n=4, lay=0.020, widen=8, shape=None, mat="steel", step=0.006, overlap=0.5, **kw):
    """plates hanging from the belt over the front of one thigh, between the angles th0 and th1; each lame follows that leg. widen: degrees the lowest reaches further round. lay must clear the cloth under it: the solver may
    push a skirt out by its max_off, and its folds stand out 8 mm: with a skirt under them give it max_off = 0.008 and keep lay at 0.020"""
    c = skirt_grid("tasset", lambda v: sg * (th0 - widen * (1 - v) * 0.3), lambda v: sg * (th1 + widen * (1 - v)), z0, z1, lay, mat, sg)
    return lames(pc, c, n, 0.04, 1.0, 0.0, 1.0, overlap, **{"weights": lambda k: c.W[int((0.04 + 0.96 * (1 - (k + 1) / n)) * (len(c.P) - 1))].mean(0), "lift": 0.0, "step": step, "shape": shape, "mat": mat, **kw})


def fauld(pc, z0=1.05, z1=1.17, n=3, off=0.018, parts=((-88, 88), (92, 268)), shape=None, mat="steel", step=0.006, R=None, **kw):
    """hoops round the hips below the belt, front and back halves meeting at the sides. They turn with the hips: keep z0 above 1.04 (male 0.95), or the thighs come through"""
    out = []
    for a, b in parts:
        c = torso_grid("fauld", R or hipR, lambda t: 0 * t + z0, lambda t: 0 * t + z1, off, mat, a, b, nv=16, nu=60)
        out += lames(pc, c, n, 0.0, 1.0, 0.0, 1.0, lift=0.0, step=step, shape=shape, weights=bone(Hips=1.0), mat=mat, **{"nu": 33, "nv": 8, **kw})
    return out


def cop(pc, joint, sg, length=0.125, span=150, lift=0.016, bulge=0.020, ridge=0.006, lame=0.045, wing=0.0, shape=None, mat="steel", centre=None, **kw):
    """knee ("knee") or elbow ("elbow") cop: a domed plate that stays with the thigh / upper arm, a lame above it, and one below that goes with the shin / forearm and
    slides under it. lame: their height, 0 = none; wing: radius of the fan plate on the outer side, 0 = none; centre: angle round the limb (knee 0 front, elbow 270 back)"""
    knee = joint == "knee"; mid = CFG["knee"] if knee else float(body_joint(SIDE[sg] + "ForeArm")[0] * sg); h = length / 2; H = h + lame; s = SIDE[sg]; c0 = (0 if knee else 270) if centre is None else centre
    up, dn = bone(**{s + ("UpLeg" if knee else "Arm"): 1.0}), bone(**{s + ("Leg" if knee else "ForeArm"): 1.0})
    c = limb_grid("cop", "leg" if knee else "arm", sg, mid - H if knee else mid + H, mid + H if knee else mid - H, 0.0, mat, nv=24, nu=64); v = lambda x: 0.5 + x / (2 * H); a, b = (c0 - span / 2) / 360, (c0 + span / 2) / 360
    arc = shape or (lambda q: -0.10 * h / H * np.sin(np.pi * q)); nar = lambda t: 1 - 0.25 * abs(2 * t - 1) ** 2; m = (a + b) / 2; hw = (b - a) / 2
    if lame:
        armor_plate(pc, c, v(-h - lame * 0.9), v(-h * 0.45), a + hw * 0.12, b - hw * 0.12, lift * 0.45, mat, weights=dn, bulge=bulge * 0.35, ridge=ridge * 0.7, name="lame_low", **kw)
        armor_plate(pc, c, v(h * 0.50), v(h + lame * 0.9), a + hw * 0.12, b - hw * 0.12, lift * 0.45, mat, weights=up, bulge=bulge * 0.25, ridge=ridge * 0.7, name="lame_up", **kw)
    o = armor_plate(pc, c, lambda q: v(-h) + arc(q), lambda q: v(h) - arc(q), lambda t: m - hw * nar(t), lambda t: m + hw * nar(t), lift, mat, weights=up, bulge=bulge, ridge=ridge, name="cop", nv=17, nu=21, **kw)
    if wing:                                                       # a round fan standing beside the joint, leaning out toward the back
        ph = (90 if knee else 330) / 360 * c.P.shape[1]; e = c.P[:, 0] * 0 + np.arange(c.P.shape[0])[:, None]; i = c.P.shape[0] // 2; p = c.at(i, ph); n = unit(c.at(i, ph, outward(c))); al = unit(c.P[-1].mean(0) - c.P[0].mean(0)); f = unit(np.cross(al, n)); g = np.linspace(-1, 1, 9)
        A, B_ = np.meshgrid(g, g, indexing="ij"); P = p + n * (lift + bulge * 0.35) + al * (A * wing)[..., None] + f * (B_ * wing * 0.8)[..., None] + n * (0.10 * wing * (A ** 2 + B_ ** 2))[..., None]
        k = Cloth("fan", P, np.dstack([A, B_]) * wing * tile(mat), mat, np.broadcast_to(up, P.shape[:2] + (NB,)).copy()); rd = lambda q: 0.48 * np.sqrt(max(1 - (2 * q - 1) ** 2, 0.02))
        armor_plate(pc, k, lambda q: 0.5 - rd(q), lambda q: 0.5 + rd(q), 0.02, 0.98, 0.0, mat, weights=up, ridge=0.006, name="wing", **kw)
    return o


def body_joint(name):
    """upright world position of a bone's head"""
    return B.turn(B.FORWARD, [np.array(body.rig.matrix_world @ body.rig.data.bones[B.PRE + name].head_local)])[0]


def greave(pc, sg, z0=0.115, z1=0.50, lift=0.013, ridge=0.006, flare=0.010, lip=0.008, closed=True, span=210, tip=0.06, mat="steel", **kw):
    """shin plate, with a calf plate behind it if closed; turns with the shin. tip: how far (share of its height) the top rises to a point in front. Female: z1 at most 0.53"""
    c = limb_grid("greave", "leg", sg, z0, z1 + (z1 - z0) * tip, 0.0, mat, nv=26, nu=64); w = bone(**{SIDE[sg] + "Leg": 1.0}); a = span / 720; top = 1 / (1 + tip)
    f = lambda q: top + (1 - top) * (1 - abs(2 * q - 1)) ** 1.5
    if closed:
        armor_plate(pc, c, 0.03, top - 0.04, a - 0.035, 1 - a + 0.035, lift - 0.0045, mat, weights=w, flare=flare * 0.6, lip=lip, name="calf", nv=21, **kw)
    return armor_plate(pc, c, 0.0, f, -a, a, lift, mat, weights=w, ridge=ridge, flare=flare, lip=lip, name="shin", nv=25, nu=21, **kw)


def foot_grid(name, sg, lift=0.010, mat="steel", y1=None, nv=30, nu=25):
    """sheet over the top of the foot, v 0 = toe tip .. 1 = ankle, u from the outer sole edge over the instep to the inner one; toes bridged"""
    m = body.mask([SIDE[sg] + "Foot", SIDE[sg] + "ToeBase"]) > 0.5; v = body.V[m]; toe = v[np.argmin(v[:, 1])]; q = v[v[:, 1] < toe[1] + 0.09]; h = body_joint(SIDE[sg] + "Foot")
    p1 = np.array([(q[:, 0].min() + q[:, 0].max()) / 2, toe[1], 0]); p0 = np.array([h[0], h[1] - 0.018 if y1 is None else y1, 0]); d = unit(p1 - p0); L = np.linalg.norm(p1 - p0); s = np.array([sg * abs(d[1]), -sg * d[0] * np.sign(d[1]) * -1, 0.0]); s = unit(s - (s @ d) * d)
    e = np.radians(np.linspace(-22, 202, nu)); st = np.linspace(0, 1, nv); R = np.full((nv, nu), np.nan); zc = 0.024
    for i, t in enumerate(st):
        o = p0 + d * L * min(1 - t, 0.93) + UP * zc
        for j, a in enumerate(e):
            k = s * np.cos(a) + UP * np.sin(a); x = body.ray(body.foot[sg], o + k * 0.16, -k, 0.16); R[i, j] = np.nan if x is None else (x - o) @ k
    R = np.where(np.isfinite(R), R, np.nanmean(R, 0)[None]); R = gaussian_filter(grey_closing(R, (5, 7), mode="nearest"), (1.2, 1.2), mode="nearest"); k = np.clip(np.sin(e), 0, 1)[None] ** 2
    R = R * (1 - k) + np.maximum.accumulate(R, 0) * k + lift; end = L + lift + 0.020; x = end * (1 - st); r = np.clip(1 - (np.clip(x - (end - 0.040), 0, None) / 0.0401) ** 2.6, 0.0, 1) ** (1 / 2.6); R = R * np.maximum(r, 0.03)[:, None]      # the instep never dips toward the toes; blunt tip that closes down at the ground
    P = p0 + d * x[:, None, None] + UP * (0.004 + (zc - 0.004) * r)[:, None, None] + (s * np.cos(e)[:, None] + UP * np.sin(e)[:, None])[None] * R[..., None]; P[..., 2] = np.maximum(P[..., 2], 0.003)
    return Cloth(name, P, np.dstack([np.broadcast_to(e * 0.05, (nv, nu)), np.broadcast_to(st[:, None] * L, (nv, nu))]) * tile(mat), mat, body.weights(P.reshape(-1, 3)).reshape(nv, nu, NB))


def sabaton(pc, sg, n=4, lift=0.012, ridge=0.004, toe=0.42, heel=True, mat="steel", **kw):
    """armoured shoe: toe cap (turns with the toes), n lames over the instep, a heel cup. Put boot(...) under it: it has no sole"""
    c = foot_grid("sabaton", sg, lift, mat); s = SIDE[sg]; foot, tip = bone(**{s + "Foot": 1.0}), bone(**{s + "ToeBase": 1.0}); kw = {"nv": 9, "nu": 17, "rim": 0.004, **kw}
    armor_plate(pc, c, 0.0, toe, 0.0, 1.0, 0.0, mat, weights=tip, ridge=ridge, name="toe", **{**kw, "nv": 17}); q = c.P[0].mean(0); pc.bead(q, unit((q - c.P[4].mean(0)) * [1, 1, 0]), 0.0085, 0.0045, tip, tag="toe_rivet")      # closes the point where the sheet runs together
    lames(pc, c, n, toe * 0.86, 1.0, 0.0, 1.0, 0.35, 0.0035, 0.0045, weights=foot, mat=mat, ridge=ridge, **kw)
    if heel:
        h = body_joint(s + "Foot"); th = np.radians(np.linspace(62, 298, 25)); zs = np.linspace(0.006, 0.085, 9); o = np.array([h[0], h[1] - 0.005, 0]); R = np.zeros((9, 25))
        for i, z in enumerate(zs):
            for j, a in enumerate(th):
                k = np.array([sg * np.sin(a), -np.cos(a), 0]); x = body.ray(body.foot[sg], o + UP * z + k * 0.16, -k, 0.16); R[i, j] = np.nan if x is None else (x - o) @ k
        R = np.where(np.isfinite(R), R, np.nanmean(R)); R = gaussian_filter(R, 1.0, mode="nearest") + lift + 0.001; P = o + np.stack([sg * np.sin(th) * R, -np.cos(th) * R, zs[:, None] + 0 * R], -1)
        g = Cloth("heel", P, np.dstack([np.broadcast_to(th * 0.05, R.shape), np.broadcast_to(zs[:, None], R.shape)]) * tile(mat), mat, np.broadcast_to(foot, (9, 25, NB)).copy()); armor_plate(pc, g, 0.0, 1.0, 0.0, 1.0, 0.0, mat, weights=foot, name="heel", **kw)
    return c


def scales(pc, c, v0=0.0, v1=1.0, u0=0.0, u1=1.0, w=0.045, h=0.055, row=0.62, tip=0.5, ridge=0.004, tilt=0.006, lift=0.002, keep=None, mat="steel", rng=RNG):
    """Rows of overlapping scales on grid c between v0..v1 and u0..u1. w, h: metres; row: share of h between rows; tip: 0 round .. 1 pointed; ridge: keel height; tilt: how
    far the free end stands off; keep(v, u) -> bool limits the area. Draw the grid itself under them (pc.cloth or plate). Each scale is rigid. About 24 triangles each"""
    n = outward(c); a, b = c.P.shape[:2]; bb = b if c.wrap else b - 1; Y = np.linalg.norm(np.diff(c.P, axis=0), axis=2).mean(1).sum(); R = []
    for i in range(int((v1 - v0) * Y / (h * row)) + 1):
        v = v0 + (i * h * row + h * 0.35) / Y
        if v > v1 + 0.3 * h / Y:
            break
        f = np.linspace(u0, u1, 60); q = c.at(np.full(60, min(v, 1) * (a - 1)), f * bb); X = np.linalg.norm(np.diff(q, axis=0), axis=1).sum(); m = max(1, round(X / w)); du = (u1 - u0) / m
        for j in range(m + i % 2):
            u = u0 + (j + 0.5 - 0.5 * (i % 2)) * du
            if keep is None or keep(v, u):
                R.append((v, u, du))
    R = np.array(R); t = np.array([0, 0.4, 0.75, 1.0]); x = np.array([-1, -0.5, 0, 0.5, 1.0]); T, X = np.meshgrid(t, x, indexing="ij"); wd = np.interp(T, t, [1, 1.04, 0.80 - 0.18 * tip, 0.42 - 0.38 * tip])
    dn = T * (1 - (0.10 + 0.14 * tip) * np.abs(X) * (T > 0.3)); FV = (np.minimum(R[:, 0, None, None] + h * 0.35 / Y, 1) - dn[None] * h / Y) * (a - 1); FU = (R[:, 1, None, None] + X[None] * wd[None] * R[:, 2, None, None] * 0.53) * bb
    N = unit(c.at(FV, FU, n)); P = c.at(FV, FU) + N * (lift + tilt * T[None] * rng.uniform(0.8, 1.25, (len(R), 1, 1)) + ridge * (1 - np.abs(X)) * np.sin(np.pi * np.clip(T * 0.8 + 0.1, 0, 1)))[..., None]
    U = np.stack([X * w / 2, -T * h], -1)[None] * tile(mat) + rng.uniform(0, 1, (len(R), 1, 1, 2)); W = np.repeat(np.asarray(c.at(np.clip(R[:, 0], 0, 1) * (a - 1), R[:, 1] * bb, c.W))[:, None], 20, 1)
    F = [(k * 20 + i * 5 + j, k * 20 + i * 5 + j + 1, k * 20 + (i + 1) * 5 + j + 1, k * 20 + (i + 1) * 5 + j) for k in range(len(R)) for i in range(3) for j in range(4)]
    pc.add(P.reshape(-1, 3), F, U.reshape(-1, 2), mat, W.reshape(-1, NB), tag="scales"); LAYERS.append((P.reshape(-1, 3), F, W.reshape(-1, NB))); return len(R)


def spike(pc, p, out, W, length=0.05, r=0.010, bend=0.0, toward=DOWN, mat="bone", collar=True, seg=9, rows=8, blunt=0.0):
    """spike, claw or horn growing from p along out; bend: how far (share of the length) the tip curves over toward a direction; collar: a metal ring at its root"""
    o = unit(out); g = np.asarray(toward, float); g = g - (g @ o) * o; g = unit(g) if np.linalg.norm(g) > 1e-6 else unit(np.cross(o, [0.3, 0.9, 0.1])); t = np.linspace(0, 1, rows); A = np.arange(seg) / seg * 2 * np.pi
    C = np.asarray(p, float) - o * r * 0.3 + o * (t * length * (1 - 0.25 * abs(bend) * t))[:, None] + g * (bend * length * t ** 2)[:, None]; tn = unit(np.gradient(C, axis=0)); s = np.cross(o, g); k = np.cross(s, tn); R = r * ((1 - t) ** 0.85 * (1 - blunt) + blunt * np.sqrt(np.clip(1 - t ** 6, 0, 1))) + 0.0004
    P = C[:, None] + (k[:, None] * np.cos(A)[None, :, None] + s[None, None] * np.sin(A)[None, :, None]) * (R[:, None] * (1 + 0.05 * np.cos(4 * A)[None]))[..., None]
    add_rings(pc, P, mat, W, "spike")
    if collar:
        pc.torus(np.asarray(p) + o * r * 0.10, o, r * 1.08, r * 0.22, W, seg=12, ring=5, tag="collar")


def spike_row(pc, pts, outs, W, step=0.03, length=0.03, r=0.006, bend=0.3, toward=DOWN, vary=0.15, rng=RNG, **kw):
    """spikes, claws or teeth evenly along a path"""
    for p, o, w in zip(*spaced(np.asarray(pts, float), step, np.asarray(outs, float), np.asarray(W, float))):
        k = 1 + rng.uniform(-vary, vary); spike(pc, p, o, w, length * k, r * k, bend, toward, **kw)


# ================================================================ head
_hz = np.arange(1.62, body.V[:, 2].max() - 0.004, 0.01); HTOP = float(body.V[:, 2].max()); _hs = body.shell(body.headm, lambda z: HEAD_Y, TH, _hz); _hs = np.where(np.isfinite(_hs), _hs, 0.05)
headR = ring_interp(_hs, _hz, TH)                                  # distance of the skin from the head's own axis (0, HEAD_Y) at angle theta, height z
_k = (_hz > HTOP - 0.20) & (_hz < HTOP - 0.07)
HAX = {"side": float(_hs[_k][:, (np.abs(TH) > 60) & (np.abs(TH) < 120)].max()), "front": float(_hs[_k][:, np.abs(TH) < 20].max()), "back": float(_hs[_k][:, np.abs(TH) > 150].max())}


def helm_grid(name, zlow, lift=0.014, top=0.016, peak=0.0, prow=0.0, tail=0.0, pinch=0.0, mat="steel", nv=34, nu=96):
    """Closed smooth shell round the head from its lower edge zlow (height, or function of theta) up to the crown. Metres: lift clears the skull, ears and nose; top the height over
    the crown; peak a point at the very top; prow pushes the front below the brow out to a keel; tail flares the back of the neck out; pinch draws the sides in below the ears.
    u: 0.5 = front, 0.75 = her left. c.v(theta, z) -> v of a height, for laying plates and visors on it. Weights: Head"""
    if FAST:
        nv, nu = nv * 2 // 3, nu * 2 // 3
    th = -180 + 360 * np.arange(nu) / nu; a = np.radians(th); zc = HTOP - 0.115; zt = HTOP + top; rx = HAX["side"] + lift * 0.9; ry = np.where(np.cos(a) > 0, HAX["front"], HAX["back"]) + lift; p = 2.15
    Rm = (np.abs(np.sin(a) / rx) ** p + np.abs(np.cos(a) / ry) ** p) ** (-1 / p); Lq = 0.5 * np.pi * 0.5 * (zt - zc + 0.12); zl = curve(zlow, th)
    A0 = lambda z: np.where(z < zc, z - zc, np.arcsin(np.clip((z - zc) / (zt - zc), 0, 0.999)) / (np.pi / 2) * Lq)
    s = A0(zl); A = s[None] + (Lq * 0.985 - s)[None] * np.linspace(0, 1, nv)[:, None]; g = np.clip(A / Lq, 0, 1) * np.pi / 2; Z = np.where(A < 0, zc + A, zc + (zt - zc) * np.sin(g)); R = Rm[None] * np.cos(g) ** 0.92
    f = np.maximum(0, 1 - np.abs(((th + 180) % 360) - 180) / 62.0)[None]; R = R + prow * f ** 1.15 * sstep(zc + 0.02, zc - 0.05, Z) + tail * sstep(0.0, -0.7, np.cos(a))[None] * sstep(zc - 0.06, zc - 0.17, Z) - pinch * np.abs(np.sin(a))[None] ** 2 * sstep(zc - 0.05, zc - 0.14, Z)
    skin = headR(np.broadcast_to(th, Z.shape), np.clip(Z, 1.64, _hz[-1])); R = np.where(Z < HTOP - 0.02, np.maximum(R, skin + 0.45 * lift), R); Z = Z + peak * np.clip(g / (np.pi / 2), 0, 1) ** 10
    P = np.stack([R * np.sin(a), HEAD_Y - R * np.cos(a), Z], -1)
    c = Cloth(name, P, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 0.8, (nv, nu + 1)), np.concatenate([A, A[:, :1]], 1)]) * tile(mat), mat, np.broadcast_to(bone(Head=1.0), (nv, nu, NB)).copy(), wrap=True)
    c.v = lambda t, z: float((A0(np.array(z)) - np.interp(((t + 180) % 360) - 180, th, s)) / (Lq * 0.985 - np.interp(((t + 180) % 360) - 180, th, s))); return c


def dome(pc, c, thick=0.004, edge="plain", edge_w=0.007, stud=0.0, ringed=False):
    """a closed crown (rows from an open lower edge up to a point): outer and inner face, rounded lower edge. ringed: woven round (straw, cloth) instead of flat-projected (steel, leather)"""
    n = outward(c); a, b = c.P.shape[:2]; I = c.P - n * thick
    if ringed:
        add_rings(pc, c.P, c.mat, c.W, c.name); add_rings(pc, I, c.mat, c.W, c.name + "_in", flip=True)
    else:
        F = [(i * b + j, i * b + (j + 1) % b, (i + 1) * b + (j + 1) % b, (i + 1) * b + j) for i in range(a - 1) for j in range(b)]; w = c.W.reshape(-1, NB); add_boxed(pc, c.P.reshape(-1, 3), F, c.mat, w, c.name); add_boxed(pc, I.reshape(-1, 3), [f[::-1] for f in F], c.mat, w, c.name + "_in")
    q, q2 = c.P[0], I[0]; d = unit(c.P[0] - c.P[1]); add_rings(pc, np.stack([q, 0.5 * (q + q2) + d * thick * 0.4, q2]), c.mat, np.stack([c.W[0]] * 3), c.name + "_rim")
    if edge:
        pc.ribbon(q + n[0] * 0.0006, n[0], c.W[0], edge_w, max(0.003, edge_w * 0.6), edge, closed=True, tag=c.name + "_edge")
    if stud:
        x, y, z = spaced(np.vstack([q, q[:1]]), stud, np.vstack([n[0], n[:1, 0]]), np.vstack([c.W[0], c.W[0][:1]])); rivets(pc, x - unit(np.column_stack([np.interp(np.linspace(0, b, len(x)), np.arange(b), d[:, k]) for k in range(3)])) * edge_w * 1.9, y, z, 0.0036)
    return c


def comb(pc, c, height=0.018, width=0.008, v0=0.35, v1=0.30, mat="steel", n=40):
    """crest over the middle of a helm_grid, from v0 in front over the top to v1 at the back, low at both ends"""
    b = c.P.shape[1]; a = c.P.shape[0]; no = outward(c); f = lambda u, v: c.at(np.asarray(v) * (a - 1), np.full(len(v), u * b)); g = lambda u, v: c.at(np.asarray(v) * (a - 1), np.full(len(v), u * b), no); x, y = np.linspace(v0, 0.985, n), np.linspace(0.985, v1, n)
    P = np.vstack([f(0.5, x), f(0.0, y)[1:]]); N = unit(np.vstack([g(0.5, x), g(0.0, y)[1:]])); P[:, 0] = 0; N[:, 0] = 0; P, N = resample(P, 2 * n, N); N = np.column_stack([gaussian_filter1d(N[:, i], 3, mode="nearest") for i in range(3)])
    pc.ribbon(P + unit(N) * 0.001, N, bone(Head=1.0), width, 2 * height, "plain", mat=mat, taper=[0.25, 0.7, 1, 1, 1, 0.7, 0.25], tag="comb")


def helmet(pc, zlow=None, lift=0.014, thick=0.004, crest=0.0, nasal=0.0, stud=0.0, edge="plain", edge_w=0.007, mat="steel", **shape):
    """Open-face helmet. zlow(theta): its lower edge, the default frames the face from the brow (1.80) down the cheeks and round the neck. crest: height of a comb; nasal: length of a
    nose guard. shape: top, peak, tail, pinch as in helm_grid. Returns the grid"""
    zlow = zlow or per([0, 38, 50, 62, 120, 180], [1.805, 1.800, 1.735, 1.665, 1.640, 1.640]); c = dome(pc, helm_grid("skull", zlow, lift, mat=mat, **shape), thick, edge, edge_w, stud)
    if crest:
        comb(pc, c, crest, v0=0.12, v1=0.25, mat=mat)
    if nasal:
        z = float(zlow(0)); g = helm_grid("nasal", z - nasal, lift + 0.004, mat=mat, **shape); armor_plate(pc, g, lambda q: 0.25 * g.v(0, z) * abs(2 * q - 1), g.v(0, z + 0.025), lambda t: 0.5 - 0.022 - 0.016 * t ** 2, lambda t: 0.5 + 0.022 + 0.016 * t ** 2, 0.0, mat, ridge=0.006, nu=9, rim=0.004, name="nasal")
    return c


def visor_helmet(pc, slit=1.785, gap=0.013, chin=1.625, half=80, lift=0.016, prow=0.022, crest=0.014, holes=(4, 3), hole_side=(1, -1), stud=0.035, liner="leather2", thick=0.004, visor_shape=None, neck=1.62, mat="steel", **shape):
    """Closed helmet: skull, visor with a sight slit at height slit (gap high), breathing holes (rows, columns; on the sides in hole_side, +1 her left), pivots, comb. chin: lower tip of the
    visor; half: half its width in degrees; liner: dark sheet behind the slit, so no face shows. visor_shape(q) -> change of the lower edge in v. Returns (skull grid, visor plate)"""
    zlow = per([0, half - 36, half - 6, 110, 180], [slit + gap / 2, slit + gap / 2, neck + 0.03, neck, neck]); c = dome(pc, helm_grid("skull", zlow, lift, mat=mat, **shape), thick, "plain", 0.007, stud)
    g = helm_grid("visor", chin - 0.01, lift + 0.0065, prow=prow, mat=mat, **{**shape, "tail": 0.0}); vz = lambda z: g.v(0, z); h = half / 360; f = visor_shape or (lambda q: (vz(chin + 0.045) - vz(chin)) * abs(2 * q - 1) ** 1.3)
    o = armor_plate(pc, g, lambda q: vz(chin) + f(q), lambda q: vz(slit - gap / 2) + 0.012 * abs(2 * q - 1) ** 6, 0.5 - h, 0.5 + h, 0.0, mat, thick, weights=bone(Head=1.0), rim=0.0065, nv=19, nu=31, name="visor")
    if liner:
        k = helm_grid("liner", chin, lift * 0.40, mat=liner); armor_plate(pc, k, k.v(0, chin + 0.02), k.v(0, slit + 0.04), 0.5 - h * 0.95, 0.5 + h * 0.95, 0.0, liner, 0.002, weights=bone(Head=1.0), rim=0, nv=11, nu=25, name="liner")
    a, b = o.P.shape[:2]; w = bone(Head=1.0)
    for s in hole_side:
        for i in range(holes[0]):
            for j in range(holes[1]):
                fv, fu = (0.40 + 0.40 * i / max(1, holes[0] - 1)) * (a - 1), (0.5 + s * (0.10 + 0.17 * j / max(1, holes[1] - 1))) * (b - 1); p, n = o.at(fv, fu), unit(o.at(fv, fu, o.N))
                pc.torus(p + n * 0.0002, n, 0.0036, 0.0011, w, seg=10, ring=4, tag="hole"); lathe(pc, p + n * 0.0007, -n, [(0, 0.0001), (0.0002, 0.0034)], w, liner or "leather2", seg=8, tag="hole")
    for s in (1, -1):
        p, n = o.at(0.80 * (a - 1), (0.5 + s * 0.47) * (b - 1)), unit(o.at(0.80 * (a - 1), (0.5 + s * 0.47) * (b - 1), o.N)); pc.disc(p + n * 0.003, n, UP, 0.013, w, "medal", 0.005, tag="pivot"); pc.bead(p + n * 0.005, n, 0.005, 0.003, w, "plain")
    if crest:
        comb(pc, c, crest, v0=0.10, v1=0.35, mat=mat)
    return c, o


def hat(pc, z=1.812, crown=0.105, brim=0.105, taper=0.90, flat=0.75, droop=0.10, curl=0.0, tilt=0.0, roll=0.0, clear=0.008, wave=0.004, frayed=0.0, thick=0.005, mat="straw", band_row="cord", band_w=0.010, ringed=True, edge=None, rng=RNG):
    """Hat with a brim. z: height of the head opening (over the ears: 1.80 or more); crown: its height; taper: width at the top; flat: 0 round .. 1 flat top; brim: its width, a number or function(theta);
    droop: fall per metre of brim; curl: metres the edge turns up; tilt, roll: degrees back / to her left; wave: unevenness; frayed: length of loose straws round the edge. Returns the grid
    (rows from the brim's edge to the crown)"""
    nu = 96 if not FAST else 60; th = -180 + 360 * np.arange(nu) / nu; a = np.radians(th); rc = np.interp(flat, [0, 1], [0.75, 0.12]); r0 = gaussian_filter1d(np.maximum(headR(th, 0 * th + z), headR(th, 0 * th + z + 0.012)), 2.0, mode="wrap") + clear + thick; bw = curve(brim, th); x = np.linspace(1, 0, 13 if not FAST else 9)
    wv = wave * (np.sin(3 * a + 1.0) + 0.6 * np.sin(5 * a + 2.2)); R = [r0 + bw * t for t in x]; Z = [z - droop * bw * t ** 1.3 + curl * t ** 4 + wv * t ** 1.5 for t in x]; q = np.linspace(0, 1, 26 if not FAST else 17)[1:]
    for t in q:                                                    # up the crown, round the shoulder, in to the middle of the top
        h = min(t / 0.55, 1.0); k = max(0.0, (t - 0.55) / 0.45) * np.pi / 2
        R.append(r0 * (1 + (taper - 1) * h) * (np.cos(k) ** 0.8 + 0.004)); Z.append(z + crown * (h * (1 - rc) + rc * np.sin(k)) + 0 * a)
    R, Z = np.array(R), np.array(Z); P = np.stack([R * np.sin(a), HEAD_Y - R * np.cos(a), Z], -1); skin = headR(np.broadcast_to(th, Z.shape), np.minimum(Z, _hz[-1])); lowt = (Z < HTOP) & (R > 0.02) & (np.arange(len(Z)) > len(x) - 1)[:, None]
    k = np.where(lowt, np.maximum(1, (skin + clear * 0.6 + thick) / np.maximum(R, 1e-3)), 1)[..., None]; P[..., :2] = (P[..., :2] - [0, HEAD_Y]) * k + [0, HEAD_Y]; over = np.maximum(0, HTOP + thick + 0.004 - Z[-1].mean()); P[len(x):, :, 2] += over * np.clip((Z[len(x):] - z) / crown, 0, 1)
    c0, s0, c1, s1 = np.cos(np.radians(tilt)), np.sin(np.radians(tilt)), np.cos(np.radians(roll)), np.sin(np.radians(roll)); M = np.array([[c1, 0, s1], [0, 1, 0], [-s1, 0, c1]]) @ np.array([[1, 0, 0], [0, c0, -s0], [0, s0, c0]]).T; o = np.array([0, HEAD_Y, z + 0.03]); P = (P - o) @ M.T + o
    c = Cloth("hat", P, np.zeros((len(P), nu + 1, 2)), mat, np.broadcast_to(bone(Head=1.0), P.shape[:2] + (NB,)).copy(), wrap=True); n = c.normals(); n = n if n[-1, :, 2].mean() > 0 else -n; I = P - n * thick
    if ringed:
        add_rings(pc, P, mat, c.W, "hat"); add_rings(pc, I, mat, c.W, "hat_in", flip=True)
    else:
        nr = len(P); F = [(i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j) for i in range(nr - 1) for j in range(nu)]; w = c.W.reshape(-1, NB); add_boxed(pc, P.reshape(-1, 3), F, mat, w, "hat"); add_boxed(pc, I.reshape(-1, 3), [f[::-1] for f in F], mat, w, "hat_in")
    d = unit(P[0] - P[1]); add_rings(pc, np.stack([P[0], 0.5 * (P[0] + I[0]) + d * thick * 0.4, I[0]]), mat, np.stack([c.W[0]] * 3), "hat_rim"); c.N = n
    if edge:
        pc.ribbon(P[0] + d * 0.001, n[0], c.W[0], thick * 1.8, thick * 1.8, edge, closed=True, tag="hat_edge")
    if band_row:
        i = len(x); q = P[i] + n[i] * band_w * 0.12; pc.ribbon(q + (P[i + 1] - P[i]) * min(1.0, band_w * 0.4 / np.linalg.norm(P[i + 1] - P[i], axis=1).mean()), n[i + 1], c.W[0], band_w, max(0.004, band_w * 0.45), band_row, closed=True, tag="hat_band")
    if frayed:
        V, F, U, m = [], [], [], int(np.linalg.norm(np.roll(P[0], -1, 0) - P[0], axis=1).sum() / 0.006); wv = tile(mat)
        for i in range(m):
            f = i / m * nu + rng.uniform(-0.3, 0.3); p = c.at(0, f) - n[0, int(f) % nu] * thick * 0.5; g = unit(d[int(f) % nu] + unit(P[0, (int(f) + 1) % nu] - P[0, int(f) % nu]) * rng.normal(0, 0.8) + UP * rng.normal(0, 0.25)); s = unit(np.cross(g, UP)) * 0.0018; l = frayed * rng.uniform(0.4, 1.2); k = len(V)
            V += [p - s - g * 0.004, p + s - g * 0.004, p + g * l]; F.append((k, k + 1, k + 2)); u = rng.uniform(0, 1); U += [(u, 0.02), (u + 0.004 * wv, 0.02), (u, 0.02 + l * wv)]
        pc.add(np.array(V), F, np.array(U), mat, bone(Head=1.0), tag="frayed")
    return c


# ================================================================ capes, mantles, cowls
_NB = body_joint("Neck"); NECK_Y = float(_NB[1]) - 0.004
_hd = body.mask(["Head"]) < 0.30; _BV = {True: body._sub(_hd), False: body._sub(_hd & (body.arm_w < 0.5))}


def mantle_grid(name, length=None, hem=None, th0=0.0, th1=360.0, neck=1.595, lift=0.010, arms=True, folds=14, fold=0.010, flare=0.10, mat="wool", nv=46, nu=150, zmin=0.95, start=0.0, beside=(0.36, 0.12, 0.23)):
    """Cloth hanging from the neck: in every direction theta (0 front, 90 her left, 180 back) round the neck it runs taut over whatever sticks out furthest, then falls straight down.
    neck: height on the neck where it starts, number or function(theta); start: metres further out along the cloth. End: length = metres along the cloth, or hem = height z, numbers or
    functions(theta). arms: lie over the T-pose arms (short capes) or pass behind them (long ones). folds: how many round the full circle, fold: their depth at the hem, flare: metres
    out per metre of fall. beside: share, x0, x1 of arm_share. Closed if th1 - th0 is 360. c.fall = metres fallen free at each point, c.th = theta"""
    if FAST:
        nv, nu = nv * 2 // 3, nu * 2 // 3
    closed = th1 - th0 > 359.9; nu = max(12, int(nu * (th1 - th0) / 360)); th = th0 + (th1 - th0) * np.arange(nu) / (nu if closed else nu - 1); bv = _BV[arms]; ss = np.arange(0.024, 0.46, 0.006); nk = curve(neck, th); st = curve(start, th); K = 240; S, Z, E = np.zeros((nu, K)), np.zeros((nu, K)), np.zeros(nu); al = np.linspace(0, 1.75, K)
    for i, a in enumerate(np.radians(th)):
        d = np.array([np.sin(a), -np.cos(a), 0]); p = []
        for s in ss:
            h = bv.ray_cast(Vector((d[0] * s, NECK_Y + d[1] * s, 1.72)), Vector(DOWN), 0.80)
            if h[0] is not None and h[1].z > 0.02 and zmin < h[0].z < nk[i]:      # a hit from inside (down the open neck) has its normal pointing down
                p.append((s, h[0].z))
        H = [p[0]]                                                 # upper hull: the taut line over the shoulders
        for q in p[1:]:
            while len(H) > 1 and (H[-1][1] - H[-2][1]) * (q[0] - H[-2][0]) <= (q[1] - H[-2][1]) * (H[-1][0] - H[-2][0]):
                H.pop()
            H.append(q)
        H = np.array(H); far = int(np.argmax(H[:, 0])); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))]); steep = [j for j in range(1, len(H)) if (H[j - 1, 1] - H[j, 1]) > 3.0 * (H[j, 0] - H[j - 1, 0])]; E[i] = L[steep[0] - 1] if steep else L[-1]
        S[i] = np.interp(al, L, H[:, 0]); Z[i] = np.where(al <= L[-1], np.interp(al, L, H[:, 1]), H[-1, 1] - (al - L[-1]))
    md = "wrap" if closed else "nearest"; sg = 2.6 * nu / (100 * (th1 - th0) / 360); S, Z = gaussian_filter(S, (sg, 3.0), mode=(md, "nearest")), gaussian_filter(Z, (sg, 3.0), mode=(md, "nearest")); E = gaussian_filter1d(E, sg, mode=md)
    end = curve(length, th) + st if length is not None else np.array([np.interp(-z, -Z[i], al) for i, z in enumerate(curve(hem, th))])
    A = st[None] + (end - st)[None] * np.linspace(1, 0, nv)[:, None]; R = np.stack([np.interp(A[:, i], al, S[i]) for i in range(nu)], 1); Y = np.stack([np.interp(A[:, i], al, Z[i]) for i in range(nu)], 1); fall = np.maximum(A - E[None], 0); t = np.radians(th)[None]
    dR, dY = np.gradient(R, axis=0), np.gradient(Y, axis=0); m = np.maximum(np.hypot(dR, dY), 1e-9); R = R + lift * np.abs(dY) / m; Y = Y + lift * np.abs(dR) / m; w = sstep(-0.02, 0.45, fall)
    R = R + flare * fall + fold * w * (1 + 0.80 * pipe(folds * t + 0.9 * np.sin(3 * t + 3.0 * Y) + 0.5 * np.sin(5 * t - 2.5 * Y + 1)) + 0.35 * np.sin(folds * 0.37 * t + 1.3 + np.sin(2.2 * Y)))
    P = np.stack([R * np.sin(t), NECK_Y - R * np.cos(t), Y], -1); q = P.reshape(-1, 3)
    for _ in range(2):
        d, n, _q = B.signed(bv, q); q = q + n * np.clip(0.75 * lift - d, 0, 0.03)[:, None]
    P = q.reshape(P.shape); uu = np.arange(nu + 1 if closed else nu) / (nu if closed else nu - 1) * max(1, round((R[nv // 3].mean() * np.radians(th1 - th0)) * tile(mat) * 2)) / 2; c = Cloth(name, P, np.dstack([np.broadcast_to(uu, (nv, len(uu))), np.broadcast_to(-(A.mean(1) * tile(mat))[:, None], (nv, len(uu)))]), mat, None, wrap=closed)
    c.th, c.fall, c.run, c.z = np.broadcast_to(th, Y.shape), fall, A - E[None], P[..., 2]; W = body.weights(q).reshape(nv, nu, NB); W = arm_share(W, P, *beside) if arms else drop_arms(W); c.W = smooth_grid(W, 5, wrap=closed); return c


def short_cape(name, length=0.30, th0=0.0, th1=360.0, lift=0.012, margin=0.008, over=None, mat="wool", **kw):
    """Shoulder cape: over both shoulders and the upper arms, length metres along the cloth from the neck (0.30 = mid upper arm), open in front between th1 - 360 and th0 (e.g. 14 and 346). What
    lies on the arm goes down with it, what hangs in front and behind stays with the chest. over = metres of clearance to the clothes under it (sets on_layers); it is hardly solved, so lift must clear
    those on the shoulders (0.022 over sleeves). An arm swung far back still comes out through the back half. kw: as mantle_grid"""
    c = mantle_grid(name, length=length, th0=th0, th1=th1, lift=lift, arms=True, mat=mat, **{"folds": 13, "fold": 0.007, "flare": 0.16, "beside": (0.25, 0.10, 0.30), **kw}); c.margin, c.weight_fix, c.max_off, c.sigma = margin, 0.0, 0.012, 8.0      # more solving tears it beside the arm
    c.W = gaussian_filter1d(c.W, 11.0 / abs(c.th[0, 1] - c.th[0, 0]), axis=1, mode="wrap" if c.wrap else "nearest")      # the step from arm to chest spread over 25 degrees, or the hem folds over beside the arm
    if over:
        c.on_layers = over
    return c


def cape(name, hem=0.30, th0=116.0, th1=244.0, lift=0.014, follow=1.0, shin=0.70, apart=1.0, margin=0.012, over=None, mat="wool", spread=0.06, widen=1.30, hem_widen=0.25, web=0.05, **kw):
    """Long cape down the back from the neck to height hem (number or function(theta)), passing behind the arms. Above the hips it moves with the back; below, each half gives way to its own leg by the
    share follow (0 = hangs from the hips and the legs kick through it, 1 = as a skirt); shin: how much of the knee's bend it takes (more = the heel stays covered, but the hem flips up);
    apart: how far the two halves part (1 = each only with its own leg); web: half the width of the strip in the middle that joins them (wider than the gap between the legs, and the feet come through). lift must clear what is worn under it on the shoulders, where the solver may not push. spread: metres it stands further back at the hem, so the heels have room; widen: width over the shoulders (1 = what falls
    from the neck), hem_widen: share it gets wider per metre of fall. The guide's hem rule holds: above 0.66
    or below 0.30. over = metres of clearance to the clothes under it. kw: as mantle_grid"""
    c = mantle_grid(name, hem=hem, th0=th0, th1=th1, lift=lift, arms=False, mat=mat, **{"folds": 17, "fold": 0.014, "flare": 0.05, "nv": 60, "nu": 230, **kw}); Z = c.P[..., 2]; k = sstep(1.10, 0.25, Z); c.P[..., 1] += spread * k; c.z = Z
    c.P[..., 0] *= 1 + (widen - 1) * sstep(-0.10, 0.03, c.run) + hem_widen * c.fall; q = c.P.reshape(-1, 3)
    for _ in range(3):
        d, n, _q = B.signed(_BV[False], q); q = q + n * np.clip(0.8 * lift - d, 0, 0.03)[:, None]
    c.P = q.reshape(c.P.shape); f = (np.exp(-(c.P[..., 0] / (1.6 * web)) ** 2) * sstep(1.05, 0.85, Z))[..., None]; c.P = np.dstack([c.P[..., 0], (c.P * (1 - f) + smooth_grid(c.P, 40) * f)[..., 1], c.P[..., 2]])      # no folds in the strip between the legs
    th = angle_of(c.P); s = apart * np.clip(c.P[..., 0] / web, -1, 1)[..., None]; L = skirtW(th, np.maximum(Z, 0.10), 1) * (1 + s) / 2 + skirtW(th, np.maximum(Z, 0.10), -1) * (1 - s) / 2
    for u, l in LEGB.values():
        L[..., body.bi[u]] += (1 - shin) * L[..., body.bi[l]]; L[..., body.bi[l]] *= shin
    H = bone(Hips=1.0); t = (sstep(1.08, 0.86, Z) * (1 - 0.85 * np.exp(-(c.P[..., 0] / 0.07) ** 2) * sstep(0.68, 0.96, Z)))[..., None]      # the middle stays with the hips, or it sinks in between the thighs
    c.W = smooth_grid(c.W * (1 - t) + (H * (1 - follow) + L * follow) * t, 4); c.margin, c.weight_fix, c.max_off, c.sigma = margin, 0.0, 0.025, 8.0; c.pin_top = True; c.pin_curve = sstep(1.50, 1.40, Z[:, Z.shape[1] // 2])
    if over:
        c.on_layers = over
    return c


def cowl(pc, back=0.21, side=0.10, front=0.055, thick=0.036, lift=0.014, neck=None, wrinkles=3, mat="wool", edge=None, edge_w=0.010, weights=None):
    """Hood pushed back on the shoulders: a soft roll round the neck and the bag hanging on the back. back, side, front: how far it reaches from the neck; thick: of the bag at the back; neck(theta):
    height of its opening; edge: a trim row round the opening. Not solved: give it lift enough for what is under it. Returns the grid"""
    f = per([0, 40, 95, 140, 180], [front, 0.6 * front + 0.4 * side, side, 0.5 * (side + back), back]); neck = neck or per([0, 25, 70, 180], [1.555, 1.578, 1.605, 1.605]); g = mantle_grid("cowl", length=f, neck=neck, lift=lift, arms=False, fold=0.0, flare=0.0, mat=mat, nv=34, nu=120)
    nv, nu = g.P.shape[:2]; u = np.linspace(1, 0, nv)[:, None]; t = np.radians(g.th); bk = sstep(0.1, -0.9, np.cos(t)); T = thick * (0.42 + 0.58 * bk); n = outward(g)
    h = T * np.minimum(1, (u / 0.16)) ** 0.55 * np.clip((1.0 - u) / 0.22, 0.10, 1) ** 0.6; h = h * (1 + (0.10 + 0.16 * bk) * np.sin(2 * np.pi * wrinkles * u ** 0.85 + 0.9 * np.sin(2 * t) + 0.5 * np.sin(5 * t)) * np.sin(np.pi * np.clip(u, 0, 1)))
    P = g.P + n * h[..., None]; P[..., 2] += (0.016 * np.exp(-(u / 0.10) ** 2))[..., 0][:, None]; g.P = P; W = weights if weights is not None else smooth_grid(arm_share(body.weights(g.P.reshape(-1, 3)).reshape(nv, nu, NB), g.P), 5, wrap=True); g.W = np.broadcast_to(W, (nv, nu, NB)).copy(); g.N = outward(g); pc.cloth(g)
    r = np.stack([P[-1], P[-1] - UP * 0.012 + unit(P[-1] - [0, NECK_Y, 0]) * [1, 1, 0] * 0.004, g.P[-1] - UP * 0.045 + unit(P[-1] - [0, NECK_Y, 0]) * [1, 1, 0] * 0.012]); add_rings(pc, r, mat, np.stack([g.W[-1]] * 3), "cowl_in")
    if edge:
        i = nv - 4; pc.ribbon(P[i] + g.N[i] * 0.001, g.N[i], g.W[i], edge_w, edge_w * 0.4, edge, closed=True, tag="cowl_edge")
    return g


_FR = []


def run_offset(c, t, keep=0.7, most=1.8):
    """vectors from cloth c to a sheet lying t metres outside it (inside: subtract them) that stays on its side of the cloth on the run frames too, where the plain normal would cross it in the folds"""
    n = outward(c); s = 1.0 if (c.normals() * n).sum() >= 0 else -1.0; O = n * t; G = []; P, W = c.P.reshape(-1, 3), np.asarray(c.W).reshape(-1, NB)
    if not _FR:
        _FR.extend(M for _c, _f, M in body.frames({"Run_03": 1.0 if not FAST else 2.0, "Running": 1.0 if not FAST else 2.0})); body.rig.data.pose_position = "REST"
    for M in _FR:
        X, A = B.lbs(P, W, M); m = s * Cloth("", X.reshape(c.P.shape), None, "", wrap=c.wrap).normals().reshape(-1, 3); G.append(np.einsum("nji,nj->ni", A[:, :3, :3], m).reshape(c.P.shape))
    for k in range(40):                                             # where two frames ask for opposite sides the mean of both is kept, and the rest pose has the last word
        U, m = np.zeros_like(O), np.zeros(O.shape[:2])
        for g in G:
            x = np.clip(0.12 * t - (g * O).sum(-1), 0, None); U += g * (x / np.maximum((g * g).sum(-1), 0.02))[..., None]; m += x > 0
        O = O + U / np.maximum(m, 1)[..., None]
        if k % 8 == 7 and k < 39:
            O = smooth_grid(O, 2, wrap=c.wrap)
        O = O * np.minimum(1, most * t / np.maximum(np.linalg.norm(O, axis=-1), 1e-9))[..., None]; O = O + n * np.clip(keep * t - (n * O).sum(-1), 0, None)[..., None]
    return O


def lining(pc, c, mat, thick=0.0035):
    """a second sheet just inside cloth c in another material, kept inside it on the run frames; call it in c's trim function, after the solve"""
    s = tile(mat) / tile(c.mat); pc.cloth(Cloth(c.name + "_lining", c.P - run_offset(c, thick), c.UV * s, mat, c.W, wrap=c.wrap), flip=True)


# ================================================================ edges
def edge_of(c, which):
    """an edge of a cloth grid: points, outward normals, weights, direction out of the cloth, UVs. which: "hem", "top", "e0", "e1" (the sides)"""
    n = outward(c); X = {"hem": lambda a: (a[0], a[1]), "top": lambda a: (a[-1], a[-2]), "e0": lambda a: (a[:, 0], a[:, 1]), "e1": lambda a: (a[:, -1], a[:, -2])}[which]; p, q = X(c.P); u = c.UV[:, :c.P.shape[1]]; uv, uq = X(u); return p, X(n)[0], X(c.W)[0], unit(p - q), uv, uq, np.linalg.norm(p - q, axis=1)


def hem_band(pc, c, which="hem", width=0.045, row="b_vine", mat="border", lift=0.0022, inset=0.0, rows=5, span=(0.0, 1.0)):
    """flat embroidered strip of the "border" sheet (rows b_vine, b_vine2, b_knot, b_knot2, b_lozenge, b_glyph, b_plain, b_stitch) lying on cloth c along an edge, inset metres in from it. Call it in the trim function"""
    a, b = c.P.shape[:2]; n = run_offset(c, lift); side = which in ("e0", "e1"); m = a if side else (b + 1 if c.wrap else b); G = []; k0, k1 = int(span[0] * (m - 1)), int(np.ceil(span[1] * (m - 1)))
    for j in range(k0, k1 + 1):
        f = np.linspace(0, (b - 1 if side else a - 1), 160); fv, fu = (np.full(160, j), f if which == "e0" else b - 1 - f) if side else (f if which == "hem" else a - 1 - f, np.full(160, j % b if c.wrap else j)); p = c.at(fv, fu); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        g = np.interp(inset + np.linspace(0, width, rows), L, f); G.append((g if which in ("e0", "hem") else (b - 1 if side else a - 1) - g))
    G = np.array(G).T; J = np.broadcast_to(np.arange(k0, k1 + 1)[None], G.shape).astype(float); fv, fu = (J, G) if side else (G, J % b if c.wrap else J); P = c.at(fv, fu) + c.at(fv, fu, n); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[rows // 2], axis=0), axis=1))]); v0, v1, ar = ROW[row]; u = L / (width / ar)
    if c.wrap and span == (0.0, 1.0):
        u = u * max(1, round(u[-1] * 4)) / 4 / u[-1]
    o = Cloth(c.name + "_band", P, np.dstack([np.broadcast_to(u, G.shape), np.broadcast_to(np.linspace(v0, v1, rows)[:, None], G.shape)]), mat, c.at(fv, fu, c.W)); pc.cloth(o); return o


def ragged_hem(pc, c, which="hem", depth=0.05, step=0.010, tear=0.075, seed=1, mat=None):
    """torn strip hanging on below an edge of cloth c, real geometry in c's own texture (the game has no see-through cloth): end the cloth itself depth higher than the picture shows. tear: distance between
    the big tears. Call it in the trim function"""
    p, n, w, d, uv, uq, gap = edge_of(c, which); rng = np.random.default_rng(seed)
    if c.wrap and which in ("hem", "top"):
        p, n, w, d = (np.concatenate([x, x[:1]]) for x in (p, n, w, d)); uv, uq, gap = np.vstack([uv, uv[:1]]), np.vstack([uq, uq[:1]]), np.append(gap, gap[0])
        uv = c.UV[0 if which == "hem" else -1]; uq = c.UV[1 if which == "hem" else -2]
    m = max(8, int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / step)); du = (uv - uq) / np.maximum(gap, 1e-5)[:, None]; p, n, w, d, uv, du = resample(p, m, n, w, d, uv, du); s = np.arange(m) * step; k = np.sort(np.cumsum(rng.uniform(0.35, 1.65, m) * tear)[:m]); k = k[k < s[-1]]
    near = np.min(np.abs(s[:, None] - k[None]), 1) if len(k) else np.full(m, 1.0); big = gaussian_filter1d(rng.standard_normal(m), tear / step * 0.6, mode="nearest"); big = big / (big.std() + 1e-9)
    l = depth * np.clip(0.66 + 0.20 * big + 0.16 * rng.uniform(-1, 1, m) * (np.arange(m) % 2 * 2 - 1), 0.25, 1.15) * np.clip(near / (tear * 0.20), 0.10, 1); R = np.array([0, 0.5, 1.0]); drop = unit(d); curl = rng.normal(0, 0.05, m)
    P = p[None] + drop[None] * (R[:, None] * l[None])[..., None] + n[None] * (R[:, None] ** 2 * curl[None] * l[None])[..., None]; U = uv[None] + du[None] * (R[:, None] * l[None])[..., None]; pc.cloth(Cloth(c.name + "_ragged", P, U, mat or c.mat, np.stack([w] * 3)))


def net(pc, c, v0=0.0, v1=1.0, u0=0.0, u1=1.0, mesh=0.045, r=0.0016, knot=2.1, border=0.0035, lift=0.004, slack=0.10, row="cord", mat="trim", keep=None, seed=1):
    """Knotted cord net lying on grid c between v0..v1 and u0..u1: diamonds mesh metres along a side, cords of radius r, knots knot times as thick, a rope of radius border round it (0 = none).
    slack: how unevenly the diamonds hang, 0 = regular; keep(v, u) -> bool limits the area. Moves with c's weights. For a net alone set c.hidden = True and call this in c's trim function.
    About 45 triangles per diamond"""
    rng = np.random.default_rng(seed); a, b = c.P.shape[:2]; bb = b if c.wrap else b - 1; ring = c.wrap and u1 - u0 > 0.999; n_ = outward(c); f = np.linspace(0, 1, 60); d = lambda P: np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
    Lv = d(c.at((v0 + (v1 - v0) * f) * (a - 1), np.full(60, (u0 + u1) / 2 * bb))); Lu = np.mean([d(c.at(np.full(60, (v0 + (v1 - v0) * x) * (a - 1)), (u0 + (u1 - u0) * f) * bb)) for x in (0.2, 0.5, 0.8)]); w = mesh * 2 ** 0.5
    n, m = max(2, round(Lu / w)), max(2, round(Lv / (w / 2))); J = rng.normal(0, slack * 0.5, (m + 1, 2 * n + 1, 2)); J[0, :, 0] = J[-1, :, 0] = 0; J[:, [0, -1], 1] = 0
    fold = (lambda x: x % (2 * n)) if ring else (lambda x: 2 * n - abs(x % (4 * n) - 2 * n))
    def node(i, x):
        j = fold(x); q = J[i, j % (2 * n) if ring else j]; return np.array([v0 + (v1 - v0) * (i + q[0]) / m, u0 + (u1 - u0) * ((x if ring else j) + q[1]) / (2 * n)])
    def at(q):
        v, u = q[:, 0] * (a - 1), q[:, 1] * bb; o = unit(c.at(v, u, n_)); return c.at(v, u) + o * lift, o, c.at(v, u, c.W)
    def cord(q, rad, seg, closed=False):
        P, o, W = at(q); pc.ribbon(P, o, W, 2 * rad, 2 * rad, row, mat, seg=seg, closed=closed, tag="net")
    K = {}; S = [(s_, 1) for s_ in range(0, 2 * n, 2)] + [(s_, -1) for s_ in (range(0, 2 * n, 2) if ring else range(2, 2 * n + 1, 2))]
    for s_, g in S:
        run_ = []
        for i in range(m + 1):
            q = node(i, s_ + g * i); ok = keep is None or keep(q[0], (q[1] - u0) % (u1 - u0) + u0 if ring else q[1])
            if ok:
                K[(i, fold(s_ + g * i))] = q
                if run_:
                    run_.append((run_[-1] + q) / 2)
                run_.append(q)
            if (not ok or i == m) and len(run_) > 1:
                cord(np.array(run_), r, 4)
            if not ok:
                run_ = []
    Q, o, W = at(np.array(list(K.values()))); al = unit(c.at(np.minimum(np.array(list(K.values()))[:, 0] * (a - 1) + 1, a - 1), np.array(list(K.values()))[:, 1] * bb) - Q + o * lift)
    for p, x, w_ in zip(Q, al, W):
        pc.bead(p, x, r * knot, r * knot * 1.25, w_, "cord", seg=5, rows=3, tag="knot")
    if border and keep is None:
        g = np.linspace(0, 1, max(8, m * 2)); h = np.linspace(0, 1, max(8, n * 3)); V = lambda x: v0 + (v1 - v0) * x; U = lambda x: u0 + (u1 - u0) * x
        if ring:
            for x in (0.0, 1.0):
                cord(np.column_stack([np.full(len(h) - 1, V(x)), U(h[:-1])]), border, 6, True)
        else:
            cord(np.vstack([np.column_stack([np.full(len(h), V(0)), U(h)])[:-1], np.column_stack([V(g), np.full(len(g), U(1))])[:-1], np.column_stack([np.full(len(h), V(1)), U(h[::-1])])[:-1], np.column_stack([V(g[::-1]), np.full(len(g), U(0))])[:-1]]), border, 6, True)


def feather(pc, p, along, out, W, length=0.22, width=0.045, bend=0.35, toward=DOWN, quill=0.12, fluff=0.25, curl=0.15, mat="fur", shaft="bone", seed=1):
    """One curved feather or plume growing from p in direction along, its flat side facing out. bend: how far (share of the length) the tip curves over toward a direction; width: both vanes together; quill: bare
    share at the root; fluff: 0 = a sleek flight feather .. 1 = a loose ostrich plume; curl: how much the vanes droop at their edges; mat: sheet of the vanes (fur, wool, linen: its palette colour is the feather's
    colour). Rigid: one weight vector, e.g. bone(Head=1). About 350 triangles"""
    rng = np.random.default_rng(seed); d = unit(along); o = np.asarray(out, float); o = unit(o - (o @ d) * d); g = np.asarray(toward, float); g = g - (g @ d) * d; g = unit(g) if np.linalg.norm(g) > 1e-6 else -o
    t = np.linspace(0, 1, 15); C = np.asarray(p, float) + d * (t * length * (1 - 0.30 * abs(bend) * t))[:, None] + g * (bend * length * t ** 2)[:, None]; T = unit(np.gradient(C, axis=0)); N = unit(o - (T @ o)[:, None] * T); S_ = np.cross(T, N); k = tile(mat); at = lambda X, x: np.array([np.interp(x, t, X[:, i]) for i in range(3)])
    pc.ribbon(C, N, W, length * 0.018, length * 0.018, "plain", shaft, seg=5, taper=[1, 0.9, 0.6, 0.15], tag="quill"); V, F, U = [], [], []; m = 26 if not FAST else 18
    for sd in (1, -1):
        for i in range(m):
            x = quill + (1 - quill) * (i + 0.5) / m; e = (x - quill) / (1 - quill); w = width / 2 * min(1, (e / 0.18 + 0.12)) ** 0.6 * (1 - e ** 3.2 * 0.80) * rng.uniform(1 - 0.10 - 0.3 * fluff, 1 + 0.05 + 0.2 * fluff); a = np.radians(np.interp(e, [0, 1], [58, 24]) + rng.normal(0, 3 + 9 * fluff))
            c0, tt, nn, ss = at(C, x), unit(at(T, x)), unit(at(N, x)), unit(at(S_, x)) * sd; h = (1 - quill) * length / m * (0.95 + 0.25 * (1 - fluff)); L = w / max(np.sin(a), 0.35); dr = ss * np.sin(a) + tt * np.cos(a); wd = np.cross(nn, dr); wd = wd * np.sign(wd @ tt); z = len(V); u = rng.uniform(0, 1); lift_ = nn * (0.0006 * (i % 2) + rng.normal(0, 0.0015 * fluff))
            for q, b_ in ((0.0, 1.0), (0.55, 1.05), (1.0, 0.45 - 0.25 * fluff)):
                r_ = c0 + dr * (L * q) + lift_ - nn * (curl * L * q ** 2 * (1 + rng.uniform(-1, 1) * fluff)); V += [r_ - wd * h * b_ * 0.55, r_ + wd * h * b_ * 0.55]; U += [(u, L * q * k), (u + h * k, L * q * k)]
            F += [(z, z + 1, z + 3, z + 2), (z + 2, z + 3, z + 5, z + 4)]
    pc.add(np.array(V), F, np.array(U), mat, np.asarray(W, float), tag="feather")


def fur_trim(pc, path, out, W, width=0.045, height=0.028, mat="fur", closed=False, tufts=1.0, seed=1):
    """thick fur edging along a path (points, outward normals, weights: edge_of(c, "hem")[:3]): a soft uneven roll and rows of tufts. About 300 triangles per 10 cm at tufts = 1"""
    rng = np.random.default_rng(seed); q, o, w = np.asarray(path, float), np.asarray(out, float), np.asarray(W, float); w = np.broadcast_to(w, (len(q), NB)) if w.ndim == 1 else w
    if closed:
        q, o, w = (np.concatenate([x, x[:1]]) for x in (q, o, w))
    n = max(6, int(np.linalg.norm(np.diff(q, axis=0), axis=1).sum() / (0.010 if not FAST else 0.016))); q, o, w = resample(q, n, o, w); t = unit(np.gradient(q, axis=0)); o = unit(o - (o * t).sum(1, keepdims=True) * t); b = np.cross(t, o); sg = 12; a = np.arange(sg + 1) / sg * 2 * np.pi
    bump = gaussian_filter(rng.standard_normal((n, sg)), (1.0, 0.8), mode=("nearest", "wrap")); bump = np.column_stack([bump, bump[:, :1]]) / bump.std(); r = 1 + 0.07 * bump; end = np.ones(n) if closed else np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n)) / 1.6, 0.15, 1) ** 0.5
    P = q[:, None] + o[:, None] * height * 0.30 + (b[:, None] * np.cos(a)[None, :, None] * width / 2 + o[:, None] * np.sin(a)[None, :, None] * height / 2) * (r * end[:, None])[..., None]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); k = tile(mat)
    v = np.abs(((a / (2 * np.pi) + 0.25) % 1) * 2 - 1); v = v * (width + height) * 0.8; U = np.dstack([np.broadcast_to(L[:, None], r.shape), np.broadcast_to(v[None], r.shape)]) * k; pc.cloth(Cloth("fur", P, U, mat, np.repeat(w[:, None], sg + 1, 1)))
    m = int(L[-1] / 0.0075 * 9 * tufts * (0.6 if FAST else 1)); V, F, UV, WW = [], [], [], []
    for i in range(m):
        s = rng.uniform(0, n - 1.001); j = int(s); f = s - j; g = np.radians(rng.choice([-8, 25, 60, 90, 120, 155, 188]) + rng.normal(0, 9)); lerp = lambda x: x[j] * (1 - f) + x[j + 1] * f; oo, bb, tt = unit(lerp(o)), unit(lerp(b)), unit(lerp(t)); nn = bb * np.cos(g) * height + oo * np.sin(g) * width; nn = unit(nn)
        p = lerp(q) + oo * height * 0.30 + (bb * np.cos(g) * width / 2 + oo * np.sin(g) * height / 2) * 0.90; dr = unit(bb * np.cos(g) * 1.0 + nn * 0.14 + tt * rng.normal(0, 0.25)); l = 0.38 * (width + height) / 2 * rng.uniform(0.7, 1.35); s_ = unit(np.cross(dr, nn)) * l * 0.25; z = len(V); u = rng.uniform(0, 1)
        V += [p - s_, p + s_, p + dr * l * 0.62 + s_ * 0.65 + nn * l * 0.12, p + dr * l + nn * l * 0.02]; F += [(z, z + 1, z + 2), (z, z + 2, z + 3)]; UV += [(u, 0.0), (u + 0.52 * l * k, 0.0), (u + 0.4 * l * k, l * 0.62 * k), (u + 0.26 * l * k, l * k)]; WW += [lerp(w)] * 4
    if V:
        pc.add(np.array(V), F, np.array(UV), mat, np.array(WW), tag="tufts")


# ================================================================ belts and what hangs from them
def hip_point(th, z, off=0.03, leg=0.0, R=None):
    """a point on the hips to hang something from: (p, outward, one set of weights). leg 0..1: how much it goes with the thigh under it (0 for things at the side or back of the belt, about 0.6 for things that
    lie on the front of the thigh)"""
    p = pol(np.array([th]), np.array([z]), np.array([float((R or hipR)(th, z)) + off]))[0]; w = hipW(np.array([th]), np.array([z]))[0]; s = skirtW(np.array([float(th)]), np.array([min(z, 0.92)]), 1 if np.sin(np.radians(th)) >= 0 else -1)[0]
    return p, radial(np.array([th]))[0], w * (1 - leg) + s * leg


def belt(pc, z=1.165, width=0.045, thick=0.005, off=0.022, R=None, row="strap", mat="trim", buckle_th=0.0, buckle_size=1.10, tongue=0.0, tongue_th=14.0, holes=5, stud=0.0, loops=(), keeper=True, tip=True, clear=0.014):
    """Belt round the hips or waist at height z (a number, or function(theta) for a slanting one), off metres over R (default hipR, which ends at z 1.26). buckle_th: angle of the buckle, None = no buckle;
    tongue: length of the loose end hanging down at tongue_th, clear metres outside the skirt surface, 0 = none; stud: spacing of rivets; loops: angles of belt loops. Returns at(theta) -> (point on its outer
    face, outward, weights) for hanging pouches, chains and rings"""
    R = R or hipR; f = (lambda t: np.asarray(z(np.asarray(t, float)), float)) if callable(z) else (lambda t: 0.0 * np.asarray(t, float) + z); T = np.linspace(-180, 180, 144 if not FAST else 90, endpoint=False); Z = f(T); r = np.max([R(T, Z + d * width) for d in (-0.45, 0, 0.45)], 0); r = np.maximum(gaussian_filter1d(r, 3.0, mode="wrap"), r); r = gaussian_filter1d(r, 1.5, mode="wrap") + off
    rr = lambda t: np.interp(((np.asarray(t, float) + 180) % 360) - 180, np.append(T, 180), np.append(r, r[0])); W = hipW(T, np.clip(Z, WZ[0], WZ[-1])); pc.ribbon(pol(T, Z, r), radial(T), W, width, thick, row, mat, seg=10, closed=True, flat=True, tag="belt")

    def at(t, dz=0.0):
        t = float(t); q = float(f(t)) + dz; return pol(np.array([t]), np.array([q]), np.array([float(rr(t)) + thick / 2]))[0], radial(np.array([t]))[0], hipW(np.array([t]), np.clip(np.array([q]), WZ[0], WZ[-1]))[0]
    if buckle_th is not None:
        p, o, w = at(buckle_th); a = at(buckle_th + 3)[0] - at(buckle_th - 3)[0]; buckle(pc, p + o * 0.001, o, a, w, width * buckle_size)
        for i in range(holes):
            q, n, w = at(buckle_th - 14 - 7 * i); pc.torus(q, n, 0.0034, 0.0011, w, seg=10, ring=4, tag="eyelet")
        if keeper:
            q, n, w = at(buckle_th + 12); pc.ribbon(np.array([q + UP * width * k for k in np.linspace(-0.62, 0.62, 7)]), n, w, 0.012, 0.004, "strap", flat=True, tag="keeper")
    for t in loops:
        q, n, w = at(t); pc.ribbon(np.array([q + UP * width * k + n * 0.001 for k in np.linspace(-0.66, 0.66, 7)]), n, w, width * 0.42, 0.004, "strap", flat=True, tag="loop")
    if stud:
        P = np.array([at(t)[0] for t in T]); q, n, w = spaced(np.vstack([P, P[:1]]), stud, np.vstack([radial(T), radial(T)[:1]]), np.vstack([W, W[:1]])); rivets(pc, q, n, w, min(0.0045, width * 0.12))
    if tongue:
        s = 1 if tongue_th >= 0 else -1; z0 = float(f(tongue_th)) + width * 0.52; zz = np.linspace(z0, z0 - width - tongue, 26); ra = np.full(26, float(rr(tongue_th)) + thick * 1.5); t = np.full(26, float(tongue_th)); low = skirtR(t, np.maximum(zz, 0.1)) + clear; ra = np.maximum(ra, np.where(zz < z0 - width, low, 0)); ra = np.maximum.accumulate(ra); ra = gaussian_filter1d(ra, 1.5, mode="nearest"); ra[0] -= thick * 1.2
        P = pol(t, zz, ra); O = radial(t) + UP * 0.05; k = sstep(z0 - width, z0 - width - 0.10, zz)[:, None]; w = hipW(t, np.clip(zz, WZ[0], WZ[-1])) * (1 - k) + skirtW(t, np.maximum(zz, 0.10), s) * k; tw = width * 0.86; pc.ribbon(P, O, w, tw, thick * 0.9, row, mat, flat=True, tag="tongue", taper=[1] * 12 + [0.96, 0.45])
        for i in range(holes):
            j = 25 - 5 - 2 * i
            if zz[j] < z0 - width - 0.02:
                pc.torus(P[j] + unit(O[j]) * thick * 0.5, O[j], 0.0034, 0.0011, w[j], seg=10, ring=4, tag="eyelet")
        if tip:
            pc.ribbon(P[-4:] + unit(O[-4:]) * 0.0008, O[-4:], w[-4:], tw * 1.05, thick * 1.1, "plain", flat=True, tag="tip", taper=[1, 1, 0.9, 0.48])
    return at


def lathe(pc, p, axis, prof, W, mat, seg=20, squash=1.0, out=None, gather=None, tag="lathe"):
    """body of revolution: profile [(distance along axis from p, radius) ...]; squash: depth over width, measured along out; gather(h 0..1, angle) -> radius factor (cloth folds)"""
    o = unit(axis); n = np.array([0, -1.0, 0]) if out is None else np.asarray(out, float); n = n - (n @ o) * o; n = unit(n) if np.linalg.norm(n) > 1e-6 else unit(np.cross(o, [0.31, 0.8, 0.5])); s = np.cross(o, n); seg = max(6, seg * 2 // 3) if FAST else seg; a = np.arange(seg) / seg * 2 * np.pi; prof = np.asarray(prof, float); g = np.ones((len(prof), seg)) if gather is None else np.array([[gather(h, x) for x in a] for h in np.linspace(0, 1, len(prof))])
    P = np.asarray(p, float) + o * prof[:, :1, None] + ((s[None] * np.cos(a)[:, None] + n[None] * (np.sin(a) * squash)[:, None])[None] * (prof[:, 1:2] * g)[..., None]); add_rings(pc, P, mat, W, tag); return P


def smooth_prof(pts, n=18):
    """a rounded profile through a few (distance, radius) points"""
    q = np.asarray(pts, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); t = np.linspace(0, s[-1], n); return np.column_stack([PchipInterpolator(s, q[:, 0])(t), PchipInterpolator(s, q[:, 1])(t)])


def sack(pc, p, out, w, width=0.115, height=0.150, depth=0.080, neck=0.30, mat="linen", tie="cord", ends=0.05):
    """tied sack or coin purse hanging from p (the middle of its tie, at the back): full bottom, gathered neck, ruffle above the cord"""
    o = unit(np.array([out[0], out[1], 0.0])); c = np.asarray(p, float) + o * depth * 0.42; r = width / 2; H = height; pf = smooth_prof([(H, 0.002), (H * 0.985, r * 0.45), (H * 0.86, r * 0.88), (H * 0.60, r), (H * 0.30, r * 0.78), (H * 0.08, r * neck * 1.15), (0, r * neck), (-H * 0.05, r * neck * 1.2), (-H * 0.17, r * 0.62)], 22)
    lathe(pc, c, DOWN, pf, w, mat, 28, depth / width, o, lambda h, a: 1 + 0.10 * np.sin(9 * a + 1) * sstep(0.45, 0.85, h) + 0.05 * np.sin(4 * a + 3 * h), "sack"); lathe(pc, c, DOWN, [(-H * 0.168, r * 0.60), (-H * 0.02, r * neck * 0.8), (0, 0.001)], w, mat, 28, depth / width, o, lambda h, a: 1 + 0.10 * np.sin(9 * a + 1), "sack_in")
    if tie:
        a = np.arange(20) / 20 * 2 * np.pi; s = np.cross(UP, o); q = s * np.cos(a)[:, None] + o * np.sin(a)[:, None] * depth / width; pc.ribbon(c + q * r * neck * 1.06, q, w, 0.007, 0.007, tie, closed=True, tag="tie")
        for k in (-1, 1):
            u = np.linspace(0, 1, 7)[:, None]; pc.ribbon(c + o * r * neck * depth / width * 1.1 + (s * k * 0.014 * u + o * (0.012 + depth * 0.42 * np.sin(u * 1.5)) * np.sqrt(u) + DOWN * ends * u ** 1.6), o, w, 0.005, 0.005, tie, seg=6, tag="tie")


def bottle(pc, p, out, w, height=0.105, r=0.026, kind="round", mat="glass", stopper="wood", tie="cord"):
    """opaque bottle hanging from p (its neck, at the back). kind: "round" (round belly), "vial" (straight) or "flask" (flat, for leather or metal)"""
    o = unit(np.array([out[0], out[1], 0.0])); H = height; q = {"round": [(H, 0.001), (H, r * 0.55), (H * 0.93, r * 0.86), (H * 0.66, r), (H * 0.38, r * 0.80), (H * 0.22, r * 0.36), (0.004, r * 0.32), (0, r * 0.44), (-0.004, r * 0.44), (-0.005, r * 0.2)],
          "vial": [(H, 0.001), (H, r * 0.72), (H * 0.95, r * 0.95), (H * 0.60, r), (H * 0.20, r), (H * 0.10, r * 0.62), (0.004, r * 0.55), (0, r * 0.72), (-0.004, r * 0.72), (-0.005, r * 0.3)], "flask": [(H, 0.001), (H, r * 0.70), (H * 0.94, r * 0.95), (H * 0.60, r), (H * 0.28, r * 0.78), (H * 0.14, r * 0.34), (0.004, r * 0.24), (0, r * 0.32), (-0.004, r * 0.32), (-0.005, r * 0.1)]}[kind]
    sq = 0.52 if kind == "flask" else 1.0; c = np.asarray(p, float) + o * r * sq; nk = {"round": 0.34, "vial": 0.57, "flask": 0.26}[kind] * r; lathe(pc, c, DOWN, q, w, mat, 20, sq, o, tag="bottle"); lathe(pc, c, UP, [(-0.002, nk * 0.9), (H * 0.10, nk * 1.05), (H * 0.115, nk * 0.8), (H * 0.115, 0.0005)], w, stopper, 12, 1.0, o, tag="stopper")
    if tie:
        a = np.arange(16) / 16 * 2 * np.pi; s = np.cross(UP, o); d = s * np.cos(a)[:, None] + o * np.sin(a)[:, None]; pc.ribbon(c + DOWN * H * 0.075 + d * nk * 1.15 * np.array([1, 1, 1]), d, w, 0.006, 0.005, tie, closed=True, tag="tie"); u = np.linspace(0, 1, 6)[:, None]; pc.ribbon(c - o * nk * 1.1 + DOWN * H * 0.075 + UP * u * (H * 0.10 + 0.035) - o * u * r * 0.4, o, w, 0.006, 0.004, tie, seg=6, tag="tie")


def scroll(pc, p, axis, w, length=0.20, r=0.020, mat="paper", ties=1, tie="strap", tie_w=0.022):
    """rolled parchment lying along axis with its middle at p; ties: bands round it"""
    h = length / 2; e = [(h - 0.006, 0.001), (h - 0.006, r * 0.30), (h - 0.001, r * 0.32), (h - 0.001, r * 0.42), (h - 0.007, r * 0.46), (h - 0.007, r * 0.60), (h, r * 0.62), (h, r * 0.72), (h - 0.006, r * 0.76), (h - 0.006, r * 0.88), (h, r * 0.90), (h, r)]; pf = [(-x, y) for x, y in e] + [(-h * 0.5, r * 0.97), (0, r * 0.95), (h * 0.5, r * 0.97)] + e[::-1]
    o = unit(axis); lathe(pc, p, o, pf, w, mat, 24, 1.0, gather=lambda k, a: 1 + 0.02 * np.sin(a + 2), tag="scroll"); n = unit(np.cross(o, [0.3, 0.9, 0.2])); s = np.cross(o, n); a = np.arange(24) / 24 * 2 * np.pi; d = n * np.cos(a)[:, None] + s * np.sin(a)[:, None]
    for i in range(ties):
        pc.ribbon(np.asarray(p) + o * ((i + 0.5) / ties - 0.5) * length * 0.62 + d * (r * 0.99 + 0.001), d, w, tie_w, 0.0035, tie, closed=True, flat=True, tag="tie")


def hung_chain(pc, a, b, sag=0.10, R=0.0095, r=0.0026, ring=0.0, clear=0.016, surface=None, n=40):
    """chain between two points a and b, each (p, outward, weights) as belt() and hip_point() give them, sagging and lying clear of the skirt surface (or surface(theta, z) -> radius); ring: radius of a big ring at both ends"""
    u = np.linspace(0, 1, n)[:, None]; P = a[0] * (1 - u) + b[0] * u + DOWN * sag * 4 * u * (1 - u); th = np.degrees(np.unwrap(np.arctan2(P[:, 0], -(P[:, 1] - cy(P[:, 2]))))); d = np.hypot(P[:, 0], P[:, 1] - cy(P[:, 2])); d = np.maximum(d, (surface or skirtR)(th, np.maximum(P[:, 2], 0.1)) + clear * np.sin(np.pi * u[:, 0]) ** 0.4)
    P = pol(th, P[:, 2], gaussian_filter1d(d, 2.0, mode="nearest")); O = radial(th); W = a[2] * (1 - u) + b[2] * u
    for q, o, w in (a, b) if ring else ():
        c = np.asarray(q) + unit(o) * 0.004 + DOWN * ring; pc.torus(c, o, ring, ring * 0.16, w, seg=20, ring=6, tag="ring")
    if ring:
        k = (1 - 2 * np.abs(u - 0.5)) ; P = P + DOWN * ring * 1.9 * (1 - k * 0.6)
    pc.chain(P, O, W, R, r)


def necklace(pc, drop=0.150, back=0.012, vee=2.2, lift=0.006, neck=1.60, chain_r=0.0055, wire=0.0016, cord=None, cord_w=0.005, pendant="medal", size=0.024, thick=0.004, stone=None, on=None):
    """Chain (chain_r = link size) or cord (cord = a trim row) round the neck, lying on the chest down to drop metres from the neck in front, with a pendant: a trim cell ("medal", "coin0" ...), "drop" (a stone,
    cell in stone), or None. lift: metres off the skin; more when worn over clothes (add the clothes' thickness). vee: 1 round .. 3 pointed. Returns (point, outward, weights) of its lowest point"""
    f = lambda t: back + (drop - back) * ((1 + np.cos(np.radians(t))) / 2) ** vee; g = mantle_grid("neck", length=0.30, neck=neck, lift=lift, arms=False, fold=0, flare=0, nv=80, nu=140); a, b = g.P.shape[:2]; n = 90; th = np.arange(n) * 360 / n; fv = (1 - np.array([f(t) for t in th]) / 0.30) * (a - 1); fu = th / 360 * b; N = unit(g.at(fv, fu, outward(g))); P = g.at(fv, fu); P = np.column_stack([gaussian_filter1d(P[:, i], 1.2, mode="wrap") for i in range(3)])
    W = drop_arms(g.at(fv, fu, g.W)); W = np.column_stack([gaussian_filter1d(W[:, i], 2, mode="wrap") for i in range(NB)])
    if cord:
        pc.ribbon(P, N, W, cord_w, cord_w, cord, closed=True, tag="cord")
    else:
        c = lambda x: np.concatenate([x, x[:1]]); pc.chain(c(P), c(N), c(W), chain_r, wire)
    p, o, w = P[0], unit(N[0] * [0, 1, 1]), W[0]; o = unit(o * [1, 1, 0.5]); d = unit(DOWN - (DOWN @ o) * o)
    if pendant:
        s = np.cross(d, o); pc.torus(p + d * size * 0.12, s, size * 0.20, size * 0.055, w, seg=12, ring=5, tag="bail"); q = p + d * size * 1.28 + o * thick * 0.6
        if pendant == "drop":
            pc.bead(q, -d, size * 0.62, size, w, stone or "amber", seg=14, rows=9, drop=0.7, tag="stone")
        else:
            pc.disc(q, o, -d, size, w, pendant, thick, seg=24, tag="pendant")
            if stone:
                pc.bead(q + o * thick * 0.4, o, size * 0.30, size * 0.18, w, stone, seg=12, rows=7, tag="stone")
    return p, o, w
