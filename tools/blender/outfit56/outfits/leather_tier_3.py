"""Leather tier 3, female: dragon-hide armour in deep red with orange and amber scales. Shaped from its own picture (3d assets/56 outfits/working/female/leather_tier_3/reference.png).
Her left shoulder has a fin and two jagged wings, her right one rows of feather scales. Nothing is solved: hard parts are rigid, the rest follows the skin or the skirt surface.
  blender -b --factory-startup --python-exit-code 1 --python outfits/leather_tier_3.py -- --fast        textures: leather_tier_3_tex.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gear import *

OUTFIT = "leather_tier_3"
TILE.update({"dhide": 0.5, "quilt3": 0.28, "diamond3": 0.16, "redcloth": 0.25, "brass3": 0.25, "lbrown": 0.5, "ldark": 0.5, "lboot": 0.5, "lshoe": 0.5, "crackle": 0.5, "sole3": 0.5, "scale3": 0.5, "torso3": 0.5})
F_ = 0.62 if FAST else 1.0                                         # grid density
BRASS = ("buckle", "tip", "brassrim")


class LPiece(Piece):
    """edging and straps come from the leather sheet edge3; buckles, tips, rivets and rings stay brass"""

    def ribbon(self, path, out, W, width, height, row="braid", mat="trim", seg=8, closed=False, tag="ribbon", scale=1.0, taper=None, flat=False):
        if mat == "trim" and tag not in BRASS:
            row = "strap" if row == "strap" else "plain"; mat = "edge3"
        if tag.endswith("_edge"):
            seg = min(seg, 5)
        super().ribbon(path, out, W, width, height, row, mat, seg, closed, tag, scale, taper, flat)


def bvh_of(pc, skip=()):
    F = pc.f; return BVHTree.FromPolygons(np.vstack(pc.v).tolist(), F)


# ================================================================ the trunk: one smooth surface and one set of weights for everything worn on it
def hull(R):
    """radius of the convex hull of every section of a ring grid"""
    a = np.radians(TH); H = R.copy(); n = len(TH); k = np.arange(1, 30)
    for j in range(n):
        i, m = (j - k) % n, (j + k) % n; al, be = np.radians(3.0 * k)[:, None], np.radians(3.0 * k)[None]; ri, rm = R[:, i][:, :, None], R[:, m][:, None, :]
        c = ri * rm * np.sin(al + be) / np.maximum(ri * np.sin(al) + rm * np.sin(be), 1e-6); c = np.where(al + be < np.pi * 0.97, c, 0); H[:, j] = np.maximum(R[:, j], c.max((1, 2)))
    return H


TZ = np.arange(1.06, 1.606, 0.01); _S = torso_shell(1.06, 1.60)(TH[None] + 0 * TZ[:, None], TZ[:, None] + 0 * TH[None]); _H = hull(_S)
_f = np.exp(-(TH / 52.0) ** 4)[None] * sstep(1.56, 1.50, TZ)[:, None] * 0.93; _b = 0.35 * sstep(120, 150, np.abs(TH))[None] * sstep(1.30, 1.40, TZ)[:, None]; _m = np.maximum(_f, _b); _S = _S * (1 - _m) + _H * _m
_S = np.maximum(gaussian_filter(np.pad(_S, ((0, 0), (12, 12)), mode="wrap"), (1.6, 1.4))[:, 12:-12], _S - 0.002); _hp = hipR(TH[None] + 0 * TZ[:, None], np.minimum(TZ, 1.255)[:, None] + 0 * TH[None]) + 0.001; _k = sstep(1.19, 1.31, TZ)[:, None]; _S = np.maximum(_hp * (1 - _k) + _S * _k, _hp * (TZ < 1.25)[:, None])
TR = ring_interp(_S, TZ, TH)
_t, _z = np.meshgrid(TH, TZ); _w = drop_arms(body.weights(pol(_t, _z, _S).reshape(-1, 3)).reshape(len(TZ), len(TH), NB)); _w = gaussian_filter1d(gaussian_filter1d(_w, 2.0, axis=0, mode="nearest"), 2.0, axis=1, mode="wrap"); TWr = ring_interp(_w, TZ, TH)
TW = lambda th, z: TWr(th, np.clip(z, TZ[0], TZ[-1]))
log("trunk")


def tgrid(name, zb, zt, off, mat, nv=40, nu=180, uv=None, W=TW):
    """closed ring of cloth round the trunk between the curves zb(theta), zt(theta); c.map(theta, z) -> its grid coordinates"""
    nv, nu = int(nv * F_), int(nu * F_); T0 = -180 + 360 * np.arange(nu + 1) / nu; V, T = np.meshgrid(np.linspace(0, 1, nv), T0, indexing="ij"); Z = zb(T) + (zt(T) - zb(T)) * V; P = pol(T, Z, TR(T, Z) + (off(T, Z) if callable(off) else off))
    U = np.dstack([np.radians(T) * 0.16 * tile(mat), Z * tile(mat)]) if uv is None else uv(T, Z); c = Cloth(name, P[:, :-1], U, mat, W(T, Z)[:, :-1], wrap=True); c.nrm = outward(c); c.map = lambda a, z: ((z - zb(a)) / (zt(a) - zb(a)), (a + 180) / 360); return c


def limb(name, kind, sg, t0, t1, off=0.0, mat="dhide", nv=40, nu=90):
    c = limb_grid(name, kind, sg, t0, t1, off, mat, nv=nv, nu=nu); c.nrm = outward(c); c.map = lambda a, t: ((t - t0) / (t1 - t0), a / 360); return c


def on(c, A, B, lift):
    """points, normals and weights on grid c at angle A and height (or distance along the arm) B, lifted"""
    fv, fu = c.map(A, B); a, b = c.P.shape[:2]; x, y = np.clip(fv, 0, 1) * (a - 1), fu * (b if c.wrap else b - 1); n = unit(c.at(x, y, c.nrm)); return c.at(x, y) + n * np.broadcast_to(lift, np.shape(A))[..., None], n, c.at(x, y, c.W)


def cell(i, j, Q, T):
    """place on the scale sheet: row i (0 flame, 1 red, 2 dark, 3 special), column j; T 0 = worn lower edge"""
    return np.dstack([(j + 0.02 + 0.96 * Q) / 4, (i + 0.015 + 0.97 * T) / 4])


def splate(pc, P, N, W, uv, mat="scale3", thick=0.0030, edge="all", ew=0.0045, name="scale"):
    """a plate from its grid of points: face, turned-in rim, worn leather edging ("all" round, "low" edge only, None)"""
    W = np.broadcast_to(W, P.shape[:2] + (NB,)); c = Cloth(name, P, uv, mat, W.copy()); c.N = N; pc.cloth(c); r = lambda X: (lambda q: np.concatenate([q, q[:1]]))(rim_of(c, X)[0]); q, n, w, u = r(P), r(N), r(W), r(uv); pc.cloth(Cloth(name + "_rim", np.stack([q, q - n * thick]), np.stack([u, u]), mat, np.stack([w, w])))
    if edge == "all":
        pc.ribbon(q[:-1] + n[:-1] * 0.0004, n[:-1], w[:-1], ew, ew * 0.6, "plain", closed=True, tag=name + "_edge")
    elif edge == "low":
        pc.ribbon(P[0] + N[0] * 0.0004, N[0], W[0], ew, ew * 0.6, "plain", tag=name + "_edge")
    return c


def scallop(n, m=6):
    """columns across n arcs: q 0..1 with a sample on every point, and 1 at the points falling to 0 between them"""
    m = max(4, int(round(m * (0.75 if FAST else 1)))); m += m % 2; q = np.linspace(0, 1, n * m + 1); return q, np.abs(2 * ((q * n) % 1.0) - 1)


def wing(pc, c, a0, a1, lo, hi, n, depth, lift, tilt, uvc, W=None, rib=0.0022, flare=0.0, nt=8, edge="all", ew=0.0045, mat="scale3", flip=False, name="wing", lip=0.0):
    """a plate with a bat-wing lower edge on grid c: angles a0..a1, lower edge lo(q) at its n + 1 points with arcs depth above them, upper edge hi(q); thin ribs run up from the points"""
    q, f = scallop(n); t = np.linspace(0, 1, max(5, int(nt * (0.8 if FAST else 1)))); T, Q = np.meshgrid(t, q, indexing="ij"); s = np.sin(np.pi * ((q * n) % 1.0)) ** 0.75; L = curve(lo, q) + depth * s; H = curve(hi, q); A = a0 + (a1 - a0) * Q; B = L[None] + (H - L)[None] * T
    P, N, w = on(c, A, B, lift + tilt * (1 - T) + flare * (1 - T) ** 3 + rib * (f[None] ** 1.6) * (1 - T) ** 0.6 + lip * T ** 4); return splate(pc, P, N, w if W is None else W, cell(*uvc, Q, 1 - T if flip else T) if mat == "scale3" else np.dstack([np.radians(A) * 0.1, B]) * tile(mat), mat, edge=edge, ew=ew, name=name)


def riv(pc, c, pts, r=0.0042):
    """brass rivets at (t, q) of a plate"""
    a, b = c.P.shape[:2]
    for t, q in pts:
        p, n = c.at(t * (a - 1), q * (b - 1)), unit(c.at(t * (a - 1), q * (b - 1), c.N)); rivets(pc, [p], [n], [c.at(t * (a - 1), q * (b - 1), c.W)], r)


def around(bv, th, z, gap, soft=2.0):
    """points gap outside whatever lies at angle th and height z, softly bridging the hollows"""
    th, z = np.asarray(th, float), np.asarray(z, float); D = radial(th); O = pol(th, z, 0 * th); r = np.zeros(len(th))
    for i in range(len(th)):
        h = bv.ray_cast(Vector(O[i] + D[i] * 0.45), Vector(-D[i]), 0.45); r[i] = np.nan if h[0] is None else (np.array(h[0]) - O[i]) @ D[i]
    k = np.arange(len(r)); ok = np.isfinite(r); r = np.interp(k, k[ok], r[ok]); r = np.maximum(gaussian_filter1d(r, soft, mode="nearest"), r); r = gaussian_filter1d(r, soft * 0.7, mode="nearest"); return pol(th, z, r + gap), D


def pathtz(pts, n):
    p = np.asarray(pts, float); s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(p[:, 0]) * 0.0024, np.diff(p[:, 1])))]); u = np.linspace(0, s[-1], n); return PchipInterpolator(s, p[:, 0])(u), PchipInterpolator(s, p[:, 1])(u)


def bump(V, at, amount, rad):
    """extra lift round a few places where the skin showed in check.py (its coordinates: the body leaning as in the file), on both sides"""
    e = np.zeros(len(V))
    for p in B.turn(B.FORWARD, np.array(at, float)):
        for s in (1, -1):
            e = np.maximum(e, amount * np.exp(-((V - p * [s, 1, 1]) ** 2).sum(1) / (2 * rad ** 2)))
    return e


# ================================================================ chest
def arm_quilt(sg):
    def f(V, N):
        x = np.abs(V[:, 0]); a = np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.515); u = a / (2 * np.pi) + 0.5; ch = np.abs(np.sin(7 * np.pi * u)) ** 0.6; out = sstep(0.49, 0.44, x) * sstep(0.16, 0.22, x); under = np.clip(-np.cos(a), 0, 1) * sstep(0.30, 0.20, x)
        return out * (1 - 0.8 * under) * (0.0035 * ch + 0.0025 + 0.0018 * np.sin(x * 105 + 1.5 * np.sin(a)) * sstep(0.33, 0.40, x))
    return f


def shoulder_scales(pc, sg):
    """her right shoulder: a dark leather root and four rows of feather scales with orange tips"""
    G = limb("cap", "arm", sg, 0.42, 0.115); s = SIDE[sg]; top, arm = bone(**{s + "Shoulder": 0.70, s + "Arm": 0.30}), bone(**{s + "Shoulder": 0.28, s + "Arm": 0.72}); rng = np.random.default_rng(5)
    t = np.linspace(0, 1, 6); q = np.linspace(0, 1, 5); T, X = np.meshgrid(t, q * 2 - 1, indexing="ij"); prof = np.interp(T, [0, 0.12, 0.35, 0.65, 1], [0.03, 0.40, 0.86, 1.05, 0.9])
    for k in range(4):
        n = 9 if k % 2 else 10; x1 = 0.300 - 0.030 * (3 - k); half = 92 - 3 * (3 - k)
        for i in range(n):
            a = -half + 2 * half * (i + 0.5) / n; L = 0.074 * rng.uniform(0.94, 1.08); sag = 0.014 * (abs(a) / 92) ** 2; w = half / n * 1.22; A = a + X * w * prof + 4 * (1 - T) * np.sign(a) * (abs(a) / 90); B = x1 - sag - T * L
            P, N, _ = on(G, A, B, 0.0205 + 0.0022 * (3 - k) + 0.0055 * (1 - T) ** 1.3 + 0.0032 * (1 - np.abs(X)) * np.sin(np.pi * np.clip(0.15 + 0.7 * T, 0, 1)) + 0.0006 * (i % 2)); splate(pc, P, N, arm if k > 1 else top, cell(0 if rng.random() < 0.72 else 1, int(rng.integers(0, 4)), 0.5 + X * 0.42, T), thick=0.0022, edge=None, name="feather")
            c = np.concatenate([P[3:0:-1, 0], P[0, 2:3], P[1:4, -1]]); cn = np.concatenate([N[3:0:-1, 0], N[0, 2:3], N[1:4, -1]]); pc.ribbon(c, cn, arm if k > 1 else top, 0.0030, 0.0020, "plain", seg=4, tag="feather_edge")
    r = wing(pc, G, -84, 84, lambda q: 0.196 - 0.006 * abs(2 * q - 1), lambda q: 0.132 + 0.010 * abs(2 * q - 1), 4, -0.010, 0.031, 0.002, (2, 0), W=top, name="root", lip=0.004); riv(pc, r, [(0.55, 0.05), (0.5, 0.17), (0.5, 0.83), (0.55, 0.95), (0.72, 0.34), (0.72, 0.66)])


def shoulder_fin(pc, sg):
    """her left shoulder: two jagged wings and the plate with the upright fin"""
    G = limb("cap", "arm", sg, 0.42, 0.115); s = SIDE[sg]; top, arm = bone(**{s + "Shoulder": 0.70, s + "Arm": 0.30}), bone(**{s + "Shoulder": 0.28, s + "Arm": 0.72}); m = lambda q: abs(2 * q - 1)
    wing(pc, G, -96, 96, lambda q: 0.322 - 0.030 * m(q) ** 2, lambda q: 0.225, 6, -0.026, 0.0215, 0.006, (0, 1), W=arm, rib=0.004, flare=0.008, nt=10, name="wing2")
    wing(pc, G, -90, 90, lambda q: 0.276 - 0.028 * m(q) ** 2, lambda q: 0.165, 5, -0.030, 0.0310, 0.007, (0, 0), W=top, rib=0.005, flare=0.018, nt=10, name="wing1")
    q = np.linspace(0, 1, int(41 * F_) // 2 * 2 + 1); t = np.linspace(0, 1, 9); T, Q = np.meshgrid(t, q, indexing="ij"); a = (Q - 0.5) * 2; r = np.abs(a); A = a * 112; pk = np.clip(1 - r, 0, 1) ** 1.7; nar = 1 - r ** 5
    x0 = 0.208 - 0.012 * r + 0.012 * np.cos(4 * np.pi * r) * (r < 0.9); x1 = 0.146 + 0.018 * r; xm = 0.176; B = (x0 + (x1 - x0) * T) * nar + xm * (1 - nar); P, N, _ = on(G, A, B, 0.0385 + 0.004 * (1 - T)); up = np.array([-0.20 * sg, 0, 1.0]); P = P + unit(up * 1.0) * (0.076 * pk * T ** 1.5)[..., None] + N * (0.010 * (1 - pk) * T ** 2)[..., None]
    n = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); n = unit(n); n = n if (n * N).sum() > 0 else -n
    for i in (0, -1):
        n[:, i] = n[:, 1 if i == 0 else -2]
    c = splate(pc, P, n, bone(**{s + "Shoulder": 1.0}), cell(2, 1, Q, T), thick=0.0045, edge="all", ew=0.0070, name="fin"); riv(pc, c, [(0.45, 0.14), (0.45, 0.24), (0.45, 0.76), (0.45, 0.86), (0.35, 0.40), (0.35, 0.60)])


def arm_lames(pc, sg):
    G = limb("lames", "arm", sg, 0.43, 0.20); w = bone(**{SIDE[sg] + "Arm": 1.0}); m = lambda q: abs(2 * q - 1)
    for k in range(4):                                             # the upper over the next
        x = 0.402 - 0.033 * k; c = wing(pc, G, -100 + 2 * k, 100 - 2 * k, lambda q: x - 0.004 * m(q), lambda q: x - 0.056, 8, -0.011, 0.0145 + 0.0010 * k, 0.0060, (3, 3), W=w, rib=0.0025, nt=6, name="lame"); riv(pc, c, [(0.42, 0.055), (0.42, 0.945)], 0.0046)
    ph = np.linspace(0, 360, 40, endpoint=False); P, N, _ = on(G, ph, 0 * ph + 0.392, 0.0145); pc.ribbon(P, N, w, 0.020, 0.0035, "strap", closed=True, flat=True, tag="armstrap")


def chest():
    pc = LPiece("f_chest_" + OUTFIT)
    # --- quilted coat: trunk, sleeves, collar
    skin_layer(pc, "quilt3", lambda V: (np.abs(V[:, 0]) < 0.26) & (V[:, 2] > 1.05) & (V[:, 2] < 1.70), [((0, 0, 1.092), (0, 0, -1)), ((0.176, 0, 0), (1, 0, 0)), ((-0.176, 0, 0), (-1, 0, 0)), ((0, -0.03, 1.612), (0, -0.30, 0.95))], lift=0.0082, smooth=8, extra=lambda V, N: bump(V, [(-0.070, 0.155, 1.613)], 0.0085, 0.030), wedge=(1.538, 1.606, 0.040), uv=torso_uv, period=1.0, tag="coat")
    k0 = []                                                         # the strip of coat left in front of the throat above the slit
    for f in pc.f:
        q = pc.v[0][list(f)].mean(0); k0.append(not (q[2] > 1.572 and abs(q[0]) < 0.052 and q[1] < -0.045))
    pc.f, pc.m, pc.sm = ([x for x, k in zip(X, k0) if k] for X in (pc.f, pc.m, pc.sm))
    for i in range(len(pc.v)):                                      # what lies well under the cuirass moves with it
        V = pc.v[i]; a = angle_of(V); k = (sstep(0.020, 0.060, CTOP(a) - V[:, 2]) * sstep(0.172, 0.145, np.abs(V[:, 0])))[:, None]; pc.w[i] = pc.w[i] * (1 - k) + TW(a, V[:, 2]) * k
    for sg in (1, -1):
        skin_layer(pc, "quilt3", lambda V: (V[:, 0] * sg > 0.13) & (V[:, 0] * sg < 0.74) & (V[:, 2] > 1.36), [((sg * 0.158, 0, 0), (-sg, 0, 0)), ((sg * 0.690, 0, 0), (sg, 0, 0))], lift=0.0060, smooth=6, extra=arm_quilt(sg), uv=arm_uv, period=0.28, tag="sleeve")
        ph = np.linspace(0, 360, 36, endpoint=False); G = limb("cuff", "arm", sg, 0.60, 0.70); P, N, w = on(G, ph, 0 * ph + 0.688, 0.0062); pc.ribbon(P, N, w, 0.010, 0.0035, "plain", closed=True, tag="cuff_edge")
    q = np.linspace(0, 1, int(70 * F_)); t = np.linspace(0, 1, 9); T, Q = np.meshgrid(t, q, indexing="ij"); g = 10 + 26 * T; A = g + (360 - 2 * g) * Q; bk = 0.5 - 0.5 * np.cos(np.radians(A)); Z = 1.548 + (1.614 + 0.042 * bk - 1.548) * T; r = 0.088 - 0.020 * T ** 0.7 + 0.004 * np.sin(np.pi * T); a = np.radians(A)
    P = np.stack([r * np.sin(a) * 0.98, -0.030 - r * np.cos(a), Z], -1); c = Cloth("collar", P, np.dstack([a * 0.075, Z]) / 0.28, "quilt3", drop_arms(body.weights(P.reshape(-1, 3)).reshape(P.shape[:2] + (NB,)))); c.W = smooth_grid(c.W, 8); c.N = unit(np.stack([np.sin(a), -np.cos(a), 0 * a + 0.15], -1)); plate(pc, c, 0.0050, "plain", 0.0075)
    # --- bodice: dark leather with plaited side panels, amber belly scales in front and behind
    Bo = tgrid("bodice", per([0, 180], [1.120, 1.120]), per([0, 180], [1.366, 1.366]), 0.0115, "torso3", nv=22, uv=lambda T, Z: np.dstack([(T + 180) / 360, 0.5 * (0.02 + 0.96 * (Z - 1.10) / 0.27)])); plate(pc, Bo, 0.0030, "plain", 0.0060)
    for mid in (0, 180):
        for k, z in enumerate((1.176, 1.228, 1.280)):               # the upper over the next: built from the bottom
            hw = 45 if mid == 0 else 72; m = lambda q: abs(2 * q - 1)
            if k:
                b = wing(pc, Bo, mid - hw, mid + hw, lambda q: z + 0.016 + 0.016 * m(q), lambda q: min(z + 0.062 - 0.006 * m(q), float(CBOT(mid + (2 * q - 1) * hw)) + 0.008), 1, 0.0, 0.0022 + 0.0016 * k, 0.0010, (3, 2), rib=0, name="mount"); riv(pc, b, [(0.5, 0.05), (0.5, 0.95)], 0.0046)
            h2 = 30 if mid == 0 else 50; wing(pc, Bo, mid - h2, mid + h2, lambda q: z - 0.003 + 0.030 * m(q) ** 0.9, lambda q: min(z + 0.078, float(CBOT(mid + (2 * q - 1) * h2)) + 0.013), 2, 0.009, 0.0022 + 0.0014 * k, 0.0012 + 0.0014 * k, (3, k % 2), rib=0.0030 + 0.0008 * k, nt=8, lip=-0.0035, name="amber")
    # --- cuirass with its layers of scallops
    Cu = tgrid("cuirass", CBOT, CTOP, lambda T, Z: 0.0165 + 0.0070 * np.exp(-(Z - CBOT(T)) / 0.018), "torso3", nv=44, uv=lambda T, Z: np.dstack([(T + 180) / 360, 0.5 + 0.5 * (0.02 + 0.96 * (Z - 1.26) / 0.34)])); plate(pc, Cu, 0.0035, "plain", 0.0085); global CUIR; CUIR = Cu
    for mid in (0, 180):
        w = 1.0 if mid == 0 else 1.12; m = lambda q: abs(2 * q - 1); top = lambda q, h, g=0.016: min(h, float(CTOP(mid + (2 * q - 1) * h_ * w)) - g)
        h_ = 40; wing(pc, Cu, mid - 40 * w, mid + 40 * w, lambda q: 1.362 + 0.030 * m(q), lambda q: 1.435, 4, 0.016, 0.0014, 0.0022, (1, 2), nt=8, name="scal_c", ew=0.0040)
        h_ = 66; wing(pc, Cu, mid - 66 * w, mid + 66 * w, lambda q: 1.408 + 0.026 * np.cos(2 * np.pi * m(q)), lambda q: top(q, 1.505), 6, 0.016, 0.0030, 0.0032, (1, 0), nt=10, name="scal_b", ew=0.0040, rib=0.003)
        h_ = 46; wing(pc, Cu, mid - 46 * w, mid + 46 * w, lambda q: 1.474 + 0.042 * m(q) ** 1.4, lambda q: top(q, 1.60), 4, 0.017, 0.0052, 0.0034, (1, 1), nt=9, name="scal_a", ew=0.0040, rib=0.003)
    # --- shoulder pads and the crossed straps with a ring in front and behind
    ends = {}
    for sg in (1, -1):
        b = shoulder_band("pad", sg, (0.098, 0.106, 0.098), 0.050, 1.526, 1.512, 0.0245, "lbrown"); b.W = drop_arms(b.W); plate(pc, b, 0.0035, "plain", 0.0060); n = outward(b); i = b.P.shape[1] // 2; pc.ribbon(b.P[:, i] + n[:, i] * 0.0025, n[:, i], b.W[:, i], 0.030, 0.0036, "strap", flat=True, tag="strap")
        for j in (2, -3):
            rivets(pc, [b.P[j, 1] + n[j, 1] * 0.0005, b.P[j, -2] + n[j, -2] * 0.0005], [n[j, 1]] * 2, [b.W[j, 1]] * 2, 0.0042)
        ends[sg] = [(float(angle_of(b.P[j, i])), float(b.P[j, i, 2])) for j in (4, -5)]
    bv = bvh_of(pc); RF, RB = (-3.0, 1.430), (180.0, 1.438); n = 26
    for sg in (1, -1):
        for f, e, bz in ((RF, ends[sg][0], True), (RB, (ends[sg][1][0] % 360, ends[sg][1][1]), False)):      # up to the pads
            d = np.sign(e[0] - f[0]); T, Z = pathtz([(f[0] + d * 7, f[1] + 0.016), (0.5 * (f[0] + e[0]) + d * 3, 0.5 * (f[1] + e[1]) + 0.004), e], n); P, O = around(bv, T, Z, 0.0030); w = TW(T, Z); pc.ribbon(P, O, w, 0.030, 0.0040, "strap", flat=True, tag="strap"); rivets(pc, [P[3] + O[3] * 0.002], [O[3]], [w[3]], 0.0042)
            if bz:
                i = 17 if sg < 0 else 15; buckle(pc, P[i] + O[i] * 0.003, O[i], P[i + 1] - P[i - 1], w[i], 0.037); pc.ribbon(P[i + 3:i + 5] + O[i + 3:i + 5] * 0.0018, O[i + 3:i + 5], w[i + 3:i + 5], 0.036, 0.0040, "plain", flat=True, tag="keeper")
        T, Z = pathtz([(RF[0] + sg * 8, RF[1] - 0.014), (sg * 45, 1.378), (sg * 90, 1.338), (sg * 135, 1.378), (sg * 172, RB[1] - 0.014)], 64); P, O = around(bv, T, Z, 0.0030, 2.5); w = TW(T, Z); pc.ribbon(P, O, w, 0.030, 0.0040, "strap", flat=True, tag="strap")
        for i in (3, -4):
            rivets(pc, [P[i] + O[i] * 0.002], [O[i]], [w[i]], 0.0042)
        i = 30; buckle(pc, P[i] + O[i] * 0.003, O[i], P[i + 1] - P[i - 1], w[i], 0.030)
        if sg > 0:                                                  # the loose end with its keeper
            j = slice(10, 25); pc.ribbon(P[j] + O[j] * 0.0040, O[j], w[j], 0.027, 0.0036, "strap", flat=True, tag="strap", taper=[1] * 9 + [0.9, 0.25]); pc.ribbon(P[14:16] + O[14:16] * 0.0050, O[14:16], w[14:16], 0.036, 0.0045, "plain", flat=True, tag="keeper")
        a = np.linspace(sg * 80, sg * 100, 9); P, O = around(bv, a, 0 * a + 1.262, 0.0025); w = TW(a, 0 * a + 1.262); pc.ribbon(P, O, w, 0.022, 0.0035, "strap", flat=True, tag="strap"); buckle(pc, P[4] + O[4] * 0.003, O[4], P[5] - P[3], w[4], 0.024)
    for f in (RF, RB):
        P, O = around(bv, np.array([f[0] - 8, f[0], f[0] + 8]), np.array([f[1]] * 3), 0.0062); pc.torus(P[1], O[1], 0.0225, 0.0032, TW(np.array([f[0]]), np.array([f[1]]))[0], seg=26, ring=7, tag="ring")
    for sg in (1, -1):
        arm_lames(pc, sg)
    shoulder_fin(pc, 1); shoulder_scales(pc, -1); return pc


CTOP = per([0, 22, 42, 57, 67, 77, 88, 100, 110, 121, 133, 150, 180], [1.546, 1.550, 1.562, 1.564, 1.530, 1.472, 1.430, 1.425, 1.445, 1.500, 1.552, 1.570, 1.568]); CBOT = per([0, 30, 60, 90, 130, 180], [1.348, 1.330, 1.302, 1.288, 1.302, 1.336])


# ================================================================ waist
def waist():
    pc = LPiece("f_waist_" + OUTFIT); g = tgrid("girdle", per([0, 6, 26, 60, 120, 150, 174, 180], [1.072, 1.077, 1.099, 1.104, 1.104, 1.099, 1.077, 1.072]), per([0, 4, 15, 30, 150, 165, 176, 180], [1.186, 1.192, 1.212, 1.214, 1.214, 1.212, 1.192, 1.186]), 0.0205, "ldark", nv=16, W=lambda t, z: hipW(t, np.clip(z, WZ[0], WZ[-1]))); plate(pc, g, 0.0035, "plain", 0.0080)
    R2 = lambda t, z: TR(t, np.asarray(z, float)); at = belt(pc, 1.166, 0.042, 0.0050, 0.0240, R=R2, buckle_th=-20.0, buckle_size=1.25, tongue=0.235, tongue_th=-13.0, holes=5, loops=(), clear=0.030)
    z2 = lambda t: 1.120 - 0.024 * np.sin(np.radians(t)); at2 = belt(pc, z2, 0.036, 0.0046, 0.0290, R=R2, buckle_th=None)
    q, n, w = at(28); pc.ribbon(np.array([q + UP * 0.040 * k for k in np.linspace(-0.4, 0.4, 4)]) + n * 0.001, n, w, 0.012, 0.004, "plain", tag="brassrim", taper=[0.3, 1, 1, 0.3])
    for th in (-37, 38, 146, -146):                                 # ring hangers
        z = np.linspace(1.194, 1.062, 16); t = np.full(16, float(th)); r = np.maximum(TR(t, z) + 0.0335, np.where(z < 1.115, skirtR(t, z) + 0.032, 0)); r = np.maximum.accumulate(gaussian_filter1d(r, 1.0, mode="nearest")); x_ = r[0] * np.sin(np.radians(th)); t = np.degrees(np.arcsin(np.clip(x_ / r, -1, 1))); t = t if abs(th) < 90 else np.sign(th) * 180 - t; P = pol(t, z, r); O = radial(t); w = hipW(t, z); pc.ribbon(P, O, w[8], 0.026, 0.0042, "strap", flat=True, tag="hanger")
        for i in (11, 13):
            rivets(pc, [P[i] + O[i] * 0.002], [O[i]], [w[8]], 0.0044)
        pc.torus(P[-1] + DOWN * 0.017 + O[-1] * 0.002, unit(O[-1] + UP * 0.12), 0.0205, 0.0030, w[8], seg=24, ring=7, tag="ring")
    for th, s in ((-91, 1.0), (91, 0.84)):                          # a pouch on each hip
        zt = 1.126; t = np.array([float(th)]); r = float(TR(t, np.array([zt]))[0] + 0.0345); n0 = len(pc.v); p = pol(t, np.array([zt]), np.array([r]))[0]; o = radial(t)[0]; w = hipW(t, np.array([1.12]))[0]; pouch(pc, p, o, w, 0.088 * s, 0.112 * s, 0.060 * s, "lbrown", "lbrown")
        for i in range(n0, len(pc.v)):                              # it leans on the side guard under it
            pc.v[i] = pc.v[i] + o * 0.30 * np.clip(zt - pc.v[i][:, 2:3], 0, 1)
        for d in (-1, 1):
            side = np.cross(UP, o) * d * 0.026 * s; z_ = np.linspace(1.190, zt + 0.004, 7); r_ = np.maximum.accumulate(np.concatenate([TR(np.full(6, float(th)), z_[:6]) + 0.0325, [r + 0.004]])); Q = pol(np.full(7, float(th)), z_, r_) + side; pc.ribbon(Q, o, w, 0.015, 0.0036, "strap", flat=True, tag="loop")
    return pc


# ================================================================ legs
_lz = np.arange(0.10, 0.97, 0.03); _lc = {}
for _s in (1, -1):
    _v = body.V[body.mask([SIDE[_s] + b for b in ("UpLeg", "Leg", "Foot")]) > 0.5]; _q = [_v[np.abs(_v[:, 2] - z) < 0.012] for z in _lz]; _lc[_s] = np.array([(q.min(0) + q.max(0))[:2] / 2 for q in _q])


def legs_uv(V):
    """round each leg's own middle line, the seam on the inside"""
    s = np.where(V[:, 0] >= 0, 1, -1); cx, c_y = (np.where(s > 0, np.interp(V[:, 2], _lz, _lc[1][:, k]), np.interp(V[:, 2], _lz, _lc[-1][:, k])) for k in (0, 1)); a = np.arctan2(V[:, 1] - c_y, -(V[:, 0] - cx) * s); return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.55, V[:, 2]])


def trousers_extra():
    run_ = run_extra(0.0060)

    def f(V, N):
        z = V[:, 2]; u = legs_uv(V)[:, 0] / 0.55; s = np.where(V[:, 0] >= 0, 1, -1); inn = np.clip(-N[:, 0] * s, 0, 1); full = sstep(0.50, 0.56, z) * sstep(1.02, 0.90, z); ch = np.abs(np.sin(14 * np.pi * u)) ** 0.6
        e = full * (0.0022 * ch + 0.0020 + 0.0022 * np.sin(z * 88 + 2 * np.sin(6.28 * u)) * sstep(0.72, 0.62, z)) + 0.0075 * sstep(0.25, 0.65, inn) * np.interp(z, [0.76, 0.84, 0.98, 1.03], [0, 1, 1, 0]) - 0.0015 * sstep(0.51, 0.48, z); return np.maximum(e, run_(V, N) * sstep(0.48, 0.55, z)) + bump(V, [(-0.019, -0.001, 0.906)], 0.011, 0.024)
    return f


def tasset_scales(pc, sg):
    """side guard of overlapping keeled scales, brown and riveted at both ends, wine and orange between; every scale is rigid"""
    rng = np.random.default_rng(31 + sg); t = np.linspace(0, 1, 6); q = np.linspace(-1, 1, 5); T, X = np.meshgrid(t, q, indexing="ij"); prof = np.interp(T, [0, 0.10, 0.28, 0.55, 1], [0.03, 0.42, 0.98, 1.06, 1.0]); n = 8; H = 0.098
    for k in reversed(range(5)):                                    # the upper rows lie over the lower
        for i in range(n):
            f = (i + 0.5) / n; e = min(i, n - 1 - i); zt = 1.002 - 0.0485 * k - 0.0115 * e; v = np.clip((zt - 0.80) / 0.30, 0, 1); a0, a1 = 44 - 17 * v, 142 + 9 * v; w = (a1 - a0) / n; A = a0 + (a1 - a0) * f + X * prof * w * 0.60 + (1 - T) * 3.0 * (1 if i < n / 2 else -1); Z = zt + T * H; mid = (np.array([a0 + (a1 - a0) * f]), np.array([zt + 0.05]))
            lay = 0.0215 + 0.0016 * (4 - k) + 0.0075 * (1 - T) ** 1.2 + 0.0058 * (1 - np.abs(X)) * np.sin(np.pi * np.clip(0.12 + 0.75 * T, 0, 1)) + 0.0008 * (i % 2); lay = lay * sstep(1.17, 1.07, Z) + 0.008 * (1 - sstep(1.17, 1.07, Z)); P = pol(A * sg, Z, skirtR(A * sg, Z) + lay); N = unit(radial(A * sg) + UP * 0.12); W = skirtW(mid[0] * sg, mid[1], sg)[0]
            end = i in (0, n - 1); row = 3 if end else (0 if (i + k) % 3 == 0 else (1 if (i + k) % 3 == 1 or rng.random() < 0.4 else 2)); c = splate(pc, P, N, W, cell(row, 2 if end else int(rng.integers(0, 4)), 0.5 + 0.45 * X, T), thick=0.0026, edge=None, name="tasset")
            j = lambda Y: np.concatenate([Y[4:0:-1, 0], Y[0, 2:3], Y[1:5, -1]]); pc.ribbon(j(P) + j(N) * 0.0003, j(N), W, 0.0036, 0.0024, "plain", seg=4, tag="tasset_edge")
            if end:
                riv(pc, c, [(0.34, 0.5)], 0.0044)


def legs():
    pc = LPiece("f_legs_" + OUTFIT); skin_layer(pc, "quilt3", lambda V: (V[:, 2] > 0.09) & (V[:, 2] < 1.20) & (body.arm_w < 0.02), [((0, 0, 1.150), (0, 0, 1)), ((0, 0, 0.135), (0, 0, -1))], lift=0.0060, smooth=6, extra=trousers_extra(), uv=legs_uv, period=0.55, tag="trousers", smooth_where=lambda V: 1 - 0.9 * np.exp(-((np.abs(V[:, 0]) - 0.019) ** 2 + (V[:, 1] + 0.0955) ** 2 + (V[:, 2] - 0.898) ** 2) / (2 * 0.030 ** 2)))
    for sg in (1, -1):
        G = limb("leg", "leg", sg, 0.12, 0.88); ph = np.linspace(0, 360, 48, endpoint=False)
        for z, l, wd in ((0.142, 0.0060, 0.012), (0.800, 0.0135, 0.024)):
            P, N, w = on(G, ph, 0 * ph + z, l); pc.ribbon(P, N, w, wd, 0.0038, "strap" if wd > 0.02 else "plain", closed=True, flat=True, tag="band")
        # skirt: frayed red cloth under a diamond-quilted panel; each half goes with its own leg
        def half(name, f0, f1, b0, b1, hem, lay, mat, nv, nu, puff=0.0):
            nv, nu = int(nv * F_), int(nu * F_); V, A = np.meshgrid(np.linspace(0, 1, nv), np.linspace(0, 1, nu), indexing="ij"); h = hem(A[0]); Z = h[None] + (1.135 - h[None]) * V; s = sstep(1.10, 0.70, Z); T = (f0 + (f1 - f0) * s) * (1 - A) + (b0 + (b1 - b0) * s) * A; U = np.dstack([np.radians(T) * 0.20, Z]) * tile(mat); x, y = U[..., 0] * 2, U[..., 1] * 2
            d = np.minimum(np.abs(((x + y + 0.5) % 1) - 0.5), np.abs(((x - y + 0.5) % 1) - 0.5)); r = skirtR(T, Z) + lay * sstep(1.14, 1.02, Z) + 0.010 * sstep(0.95, 0.70, Z) + puff * np.minimum(1, d / 0.25) ** 0.6 * sstep(1.12, 1.05, Z); c = Cloth(name, pol(T * sg, Z, r), U, mat, skirtW(T * sg, Z, sg)); return c
        red = half("redcloth", 5, 25, 179, 174.5, lambda a: 0.692 + 0.010 * np.sin(np.pi * np.clip(a * 1.6, 0, 1)), 0.0050, "redcloth", 34, 60); pc.cloth(red); ragged_hem(pc, red, "hem", 0.016, 0.012, 0.085, 3 + sg); q = half("panel", 11, 33.5, 175, 168, lambda a: 0.712 + 0.014 * np.sin(np.pi * np.clip(a * 1.6, 0, 1)), 0.0110, "diamond3", 60, 92, 0.0040); q.N = outward(q); plate(pc, q, 0.0030)
        e = rim_of(q, q.P)[0]; en = rim_of(q, q.N)[0]; ew = rim_of(q, q.W)[0]; m = e[:, 2] < 1.12; k = np.flatnonzero(m); j = np.flatnonzero(np.diff(k) > 1); k = np.concatenate([k[j[0] + 1:], k[:j[0] + 1]]) if len(j) else k; ins = unit(q.P.reshape(-1, 3).mean(0) - e[k]); tn = unit(np.gradient(e[k], axis=0)); ins = unit(ins - (ins * tn).sum(1, keepdims=True) * tn - (ins * en[k]).sum(1, keepdims=True) * en[k]); pc.ribbon(e[k] + ins * 0.006 + en[k] * 0.0012, en[k], ew[k], 0.0165, 0.0050, "strap", flat=True, tag="binding")
        tasset_scales(pc, sg)
        o = cop(pc, "knee", sg, length=0.122, span=146, lift=0.0180, bulge=0.0165, ridge=0.0085, lame=0.058, wing=0.046, shape=lambda q: -0.16 * (1 - abs(2 * q - 1)) ** 1.1 + 0.04, mat="dhide", rim=0.0060); riv(pc, o, [(0.06, 0.12), (0.05, 0.36), (0.05, 0.64), (0.06, 0.88), (0.94, 0.12), (0.95, 0.36), (0.95, 0.64), (0.94, 0.88), (0.35, 0.05), (0.65, 0.05), (0.35, 0.95), (0.65, 0.95)], 0.0036)
        a = np.linspace(70, 290, 34); P, N, _ = on(G, a, 0 * a + 0.632, 0.0145); pc.ribbon(P, N, bone(**{SIDE[sg] + "UpLeg": 1.0}), 0.022, 0.0040, "strap", flat=True, tag="strap"); buckle(pc, P[4] + N[4] * 0.003, N[4], P[5] - P[3], bone(**{SIDE[sg] + "UpLeg": 1.0}), 0.024)
    b = tgrid("waistband", per([0, 180], [1.098, 1.098]), per([0, 180], [1.152, 1.152]), 0.0135, "ldark", nv=10, W=lambda t, z: hipW(t, z)); plate(pc, b, 0.0030, "plain", 0.0065); return pc


# ================================================================ hands
def hands(sg):
    pc = LPiece(f"f_hands_{OUTFIT}." + ("L" if sg > 0 else "R")); s = SIDE[sg]; fa, hd = bone(**{s + "ForeArm": 1.0}), bone(**{s + "Hand": 1.0}); V, N, F, W = skin_layer(pc, "lbrown", lambda V: V[:, 0] * sg > 0.62, [((sg * 0.655, 0, 0), (-sg, 0, 0))], lift=0.0034, smooth=3, extra=lambda V, N: 0.0016 * sstep(0.735, 0.70, np.abs(V[:, 0])) * (1 + np.sin(np.abs(V[:, 0]) * 420)), tag="glove")
    off = lambda x: 0.0125 + 0.0135 * sstep(0.66, 0.47, x); X0, X1 = 0.692, 0.472; b = limb_grid("bracer", "arm", sg, X0, X1, lambda v, p: off(X0 + (X1 - X0) * v), "crackle", nv=22, nu=64); b.W = np.broadcast_to(fa, b.P.shape[:2] + (NB,)).copy(); plate(pc, b, 0.0035, "plain", 0.0065)
    G = limb("arm", "arm", sg, 0.71, 0.42); q = np.linspace(0, 1, 13); t = np.linspace(0, 1, 9); T, Q = np.meshgrid(t, q, indexing="ij"); m = np.abs(2 * Q - 1)
    for k, (x0, x1) in enumerate(((0.572, 0.446), (0.633, 0.512), (0.697, 0.574))):      # three plates pointing to the elbow, the one at the wrist on top
        A = -66 + 132 * Q + 0; hi = x1 + 0.052 * m ** 1.1; B = x0 + (hi - x0) * T; P, n, _ = on(G, A, B, off(B) + 0.0032 + 0.0022 * k + 0.0050 * (1 - m) ** 1.3 + 0.0130 * T ** 2.5 * (1 - m) ** 0.7); c = splate(pc, P, n, fa, cell(1 if k else 2, k, Q, 0.10 + 0.8 * (1 - T)), thick=0.0035, ew=0.0058, name="blade"); riv(pc, c, [(0.18, 0.07), (0.55, 0.07), (0.18, 0.93), (0.55, 0.93)])
    for x in (0.524, 0.664):
        a = np.linspace(58, 302, 30); P, n, _ = on(G, a, 0 * a + x, off(x) + 0.0030); pc.ribbon(P, n, fa, 0.017, 0.0036, "strap", flat=True, tag="strap"); buckle(pc, P[7] + n[7] * 0.003, n[7], P[8] - P[6], fa, 0.020)
    bv = BVHTree.FromPolygons(V.tolist(), [tuple(f) for f in F]); lo = lambda x: V[np.abs(V[:, 0] * sg - x) < 0.006]
    for x0, x1, wd in ((0.712, 0.772, 0.90), (0.778, 0.800, 0.84)):                    # plates on the back of the hand
        xs = np.linspace(x1, x0, 7); P = np.zeros((7, 11, 3))
        for i, x in enumerate(xs):
            r = lo(x); ya, yb = r[r[:, 2] > np.median(r[:, 2]) - 0.004][:, 1].min(), r[:, 1].max(); c_, h = (ya + yb) / 2, min((yb - ya) / 2, 0.045) * wd * 0.86
            for j, u in enumerate(np.linspace(-1, 1, 11)):
                hit = bv.ray_cast(Vector((sg * x, c_ + u * h, 1.62)), Vector((0, 0, -1))); P[i, j] = [sg * x, c_ + u * h, np.nan if hit[0] is None else hit[0].z]
        z = P[..., 2]; z = np.where(np.isfinite(z), z, np.nanmin(z)); z = np.maximum(gaussian_filter(z, 1.2, mode="nearest"), z - 0.001); T, Q = np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 1, 11), indexing="ij"); P[..., 2] = z + 0.0042 + 0.0025 * (1 - np.abs(2 * Q - 1)); n = np.zeros_like(P); n[..., 2] = 1; n[..., 1] = (Q - 0.5) * 0.8; c = splate(pc, P, unit(n), hd, cell(2, 3, Q, T), thick=0.0035, ew=0.0045, name="handplate"); riv(pc, c, [(0.5, 0.12), (0.5, 0.88)] if x0 > 0.75 else [(0.25, 0.10), (0.75, 0.10), (0.25, 0.90), (0.75, 0.90)], 0.0034)
    return pc


# ================================================================ feet
def feet(sg):
    pc = LPiece(f"f_feet_{OUTFIT}." + ("L" if sg > 0 else "R")); s = SIDE[sg]; lg, ft = bone(**{s + "Leg": 1.0}), bone(**{s + "Foot": 1.0}); V, N, F = boot(pc, sg, 0.140, "lshoe", "sole3", lift=0.0100, close=0.020, extra=lambda V, N: bump(V, [(0.170, -0.169, 0.016)], 0.005, 0.030))
    for i, (tag, _a, _n) in enumerate(pc.tag):
        if tag == "sole":
            z = pc.v[i][:, 2]; pc.v[i][:, 2] = np.where(z < 0.004, -0.008, z)
    from scipy.spatial import ConvexHull
    Q = V[(V[:, 2] < 0.022)][:, :2]; h = Q[ConvexHull(Q).vertices]; h = np.vstack([h, h[:1]]); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(h, axis=0).T))]); u = np.linspace(0, L[-1], 80, endpoint=False); O = np.column_stack([np.interp(u, L, h[:, k]) for k in (0, 1)]); O = np.column_stack([gaussian_filter1d(O[:, k], 2.0, mode="wrap") for k in (0, 1)]); tn = unit(np.roll(O, -1, 0) - np.roll(O, 1, 0)); no = np.column_stack([tn[:, 1], -tn[:, 0]]); no = no * np.sign(((O - O.mean(0)) * no).sum())
    P = lambda d, z: np.column_stack([O + no * d, np.full(80, z)]); n3 = np.column_stack([no, 0 * u]); w = body.weights(np.column_stack([O, np.full(80, 0.008)])); w = np.column_stack([gaussian_filter1d(w[:, i], 2, mode="wrap") for i in range(NB)]); pc.ribbon(P(0.0025, 0.017), n3 + UP * 0.6, w, 0.0085, 0.0050, "plain", mat="lshoe", closed=True, tag="welt"); pc.ribbon(P(0.0020, 0.0055), n3, w, 0.0190, 0.0110, "plain", mat="sole3", closed=True, flat=True, tag="solewall")
    for i in range(0, 80, 4):                                       # lugs
        c_ = np.append(O[i] + no[i] * 0.0050, 0.0005); a = np.append(tn[i], 0); b = n3[i]; pc.ribbon(np.array([c_ - a * 0.0062, c_ + a * 0.0062]), b, w[i], 0.0110, 0.0080, "plain", mat="sole3", seg=4, flat=True, tag="lug")
    sh = limb_grid("shaft", "leg", sg, 0.112, 0.505, lambda v, p: 0.0115 + 0.0060 * (1 - v) ** 4 + 0.0030 * v ** 4, "lboot", nv=28, nu=64); sh.W = np.broadcast_to(lg, sh.P.shape[:2] + (NB,)).copy(); plate(pc, sh, 0.0035, "plain", 0.0065); G = limb("shin", "leg", sg, 0.100, 0.52); P, n, _ = on(G, np.full(30, 180.0), np.linspace(0.125, 0.498, 30), 0.0130); pc.ribbon(P, n, lg, 0.0045, 0.0030, "plain", tag="seam_edge")
    m = lambda q: abs(2 * q - 1); B = [(0.118, 0.215), (0.188, 0.290), (0.255, 0.360), (0.322, 0.430), (0.388, 0.492)]
    splate(pc, *(lambda T, Q: (lambda A, Z: (lambda r_: (r_[0], r_[1], lg, np.dstack([np.radians(A) * 0.1, Z]) * 2))(on(G, A, Z, 0.0158 + 0.010 * (1 - T) ** 5)))(-84 + 168 * Q, 0.112 + 0.380 * T))(*np.meshgrid(np.linspace(0, 1, 16), np.linspace(0, 1, 19), indexing="ij")), "dhide", thick=0.0035, ew=0.0065, name="guard")
    for k, (z0, z1) in enumerate(B[1:], 1):                                # shin guard of five scalloped plates, the upper over the next
        hw = 64; wing(pc, G, -hw, hw, (lambda q: z0 + 0.030 * m(q) ** 1.2) if k else (lambda q: z0 - 0.004 * m(q)), lambda q: z1 - (0.008 * (1 - m(q)) if k == 4 else 0), 4 if k else 1, 0.015 if k else 0.012, 0.0176 + 0.0014 * k, 0.0050, (2, k % 4) if k % 2 == 0 else (2, (k + 2) % 4), W=lg, rib=0.0040, flare=0.0 if k else 0.010, nt=8, name="shin", ew=0.0046)
    for z, d in ((0.430, 0), (0.290, 1), (0.170, 0)):               # buckled straps
        a = np.linspace(72, 288, 34); P, n, _ = on(G, a, 0 * a + z, 0.0165 + (0.004 if z < 0.2 else 0)); keep = slice(None) if d == 0 else slice(0, 9); pc.ribbon(P[keep], n[keep], lg, 0.021, 0.0040, "strap", flat=True, tag="strap"); buckle(pc, P[4] + n[4] * 0.003, n[4], P[5] - P[3], lg, 0.024); pc.ribbon(np.array([P[4] + n[4] * 0.004, P[2] + n[2] * 0.008, P[1] + n[1] * 0.016]), n[2], lg, 0.017, 0.0036, "strap", flat=True, tag="strap", taper=[1, 1, 0.4])
    c = foot_grid("instep", sg, 0.0125, "dhide"); armor_plate(pc, c, lambda q: 0.50 - 0.05 * (1 - abs(2 * q - 1)), 0.98, 0.25, 0.75, 0.0, "dhide", weights=ft, ridge=0.003, flare=0.0, rim=0.0055, nv=11, nu=15, name="flap"); return pc


# ================================================================ the helmet, taken from the picture's front and back
# Lateral q: 0 middle ridge, +-1 and +-2 the side ridges, +-3 the temple. Along s: 0 brow .. 3 top .. 6 back of the head .. 9 hem of the neck guard.
HK = np.arange(10.0)
_oz = PchipInterpolator(HK, [1.790, 1.790, 1.790, 1.790, 1.790, 1.785, 1.765, 1.724, 1.700, 1.672]); _an = PchipInterpolator(HK, [8, 38, 68, 92, 125, 160, 180, 180, 180, 180])
_cx = PchipInterpolator(HK, [[0, .040, .076, .104], [0, .049, .085, .105], [0, .060, .094, .105], [0, .064, .098, .105], [0, .064, .098, .105], [0, .059, .093, .106], [0, .057, .090, .106], [0, .055, .087, .105], [0, .057, .090, .108], [0, .063, .100, .117]])
_ch = PchipInterpolator(HK, [[.128, .119, .088, .012], [.139, .121, .082, .006], [.145, .117, .072, .002], [.146, .111, .066, 0], [.144, .113, .068, 0], [.134, .110, .070, .005], [.127, .108, .073, .012], [.120, .103, .071, .012], [.123, .109, .078, .014], [.136, .121, .087, .016]])
_cb = PchipInterpolator(HK, [[.004, .005, .006], [-.002, -.001, .002], [-.010, -.008, -.002], [-.012, -.010, -.003], [-.011, -.009, -.002], [-.006, -.004, .002], [-.001, 0, .003], [0, .001, .003], [0, .001, .003], [0, .001, .003]])
QN = np.array([0, .045, .14, .3, .5, .7, .86, .955]); QC = np.concatenate([i + QN for i in range(-3, 3)] + [[3.0]])


def helm_at(q, s):
    """points of the ground form"""
    q, s = np.broadcast_arrays(np.asarray(q, float), np.asarray(s, float)); u = np.minimum(np.abs(q), 2.99999); i = u.astype(int); t = u - i; g = lambda f, k: np.take_along_axis(f(s), k[..., None], -1)[..., 0]
    x0, x1, h0, h1 = g(_cx, i), g(_cx, i + 1), g(_ch, i), g(_ch, i + 1); b = g(_cb, i) * 4 * t * (1 - t); dx, dh = x1 - x0, h1 - h0; L = np.hypot(dx, dh); x = x0 + dx * t - dh / L * b; h = h0 + dh * t + dx / L * b; a = np.radians(_an(s))
    P = np.stack([np.sign(q) * x, HEAD_Y - h * np.cos(a), _oz(s) + h * np.sin(a)], -1); c = np.array([0, HEAD_Y, 1.80]); d = unit(P - c); r = np.linalg.norm(P - c, axis=-1); k = np.zeros(r.shape)
    for j in np.ndindex(r.shape):
        o = body.headm.ray_cast(Vector(c + d[j] * .3), Vector(-d[j]), .3)
        if o[0] is not None and P[j][2] > 1.70:
            k[j] = max(0, .3 - o[3] + .0065 - r[j])
    return P + d * k[..., None]


def helm_n(q, s, e=.02):
    """outward directions of the ground form, evened out across the ridges"""
    f = lambda a, b: helm_at(np.clip(a, -2.99, 2.99), np.clip(b, 0, 9)); n = np.cross(f(q + .30, s) - f(q - .30, s), f(q, s + .12) - f(q, s - .12)); n = unit(n); o = f(q, s) - np.array([0, HEAD_Y, 1.77]); return np.where((n * o).sum(-1, keepdims=True) < 0, -n, n)


def edge_s(c, arch):
    """an edge line across the ridges: its place at ridge 0..3 and the arch between two ridges"""
    def f(q):
        u = np.minimum(np.abs(np.asarray(q, float)), 2.99999); i = u.astype(int); t = u - i; c_, a_ = np.array(c), np.array(arch); return c_[i] + (c_[i + 1] - c_[i]) * t + a_[i] * np.sin(np.pi * t) ** .75
    return f


E_FRONT = edge_s([1.30, 1.12, 1.62, 1.95], [-.10, -.10, -.05]); E_BACK = [edge_s([4.12, 4.27, 4.24, 4.60], [.05, -.03, -.05]), edge_s([5.26, 5.24, 5.62, 5.85], [-.22, -.22, -.15]), edge_s([6.08, 6.04, 6.36, 6.50], [-.31, -.31, -.20]), edge_s([7.10, 7.00, 7.55, 7.70], [-.48, -.46, -.32]), edge_s([9, 8.8, 8.9, 9], [-.12, -.05, 0])]
ROW["hrim"] = (.2325, .2495, .014); TILE["helm3"] = 1.0; huv = lambda q, s: np.dstack([(q + 3) / 6, .25 + .75 * np.clip(s, 0, 9) / 9 * .999])


def helm_sheet(d):
    """helm3: the crown and its rows laid flat (u = q, v from .25 = s), painted with worn ridges and edges; below it a rim strip, the cheek pieces and two middle scales, and the brass band"""
    import texkit as K
    N = 2048; h = N // 4 * 3; X, Y = np.meshgrid((np.arange(N) + .5) / N * 6 - 3, (np.arange(h) + .5) / h * 9); C = lambda *a: np.array(a, float); L = K.lerp; st = sstep
    DARK, BASE, RED_, WORN, PALE = C(.105, .048, .042), C(.245, .086, .068), C(.385, .118, .078), C(.62, .285, .150), C(.80, .52, .33)
    def leather(h_, w_, sd, along=60):
        big, mid = K.fbm(h_, w_, 70, sd, 3), K.fbm(h_, w_, 16, sd + 1, 4); fib = K.noise(h_, w_, along, sd + 2, 3.2); fib2 = K.noise(h_, w_, along * .45, sd + 3, 1.6); fine = K.noise(h_, w_, 1.5, sd + 4); vein = np.exp(-np.abs(K.noise(h_, w_, 34, sd + 5, 20)) / .035) * st(.1, 1.3, K.noise(h_, w_, 60, sd + 6)); return big, mid, fib, fib2, fine, vein
    big, mid, fib, fib2, fine, vein = leather(h, N, 700); edges = [E_FRONT(X)] + [e(X) for e in E_BACK]; m = np.full(X.shape, 9.); cast = np.full(X.shape, 9.)
    PM = np.interp(np.arange(9) + .5, np.arange(9) + .5, [np.linalg.norm(helm_at(0, i + 1.) - helm_at(0, float(i))) for i in range(9)]); per = np.interp(Y, np.arange(9) + .5, PM)
    m = np.where(Y > edges[0], np.minimum(m, (Y - edges[0]) * per), m); cast = np.where(Y < edges[0], np.minimum(cast, (edges[0] - Y) * per), cast)
    for e in edges[1:]:
        m = np.where(Y < e, np.minimum(m, (e - Y) * per), m); cast = np.where(Y > e, np.minimum(cast, (Y - e) * per), cast)
    k = np.round(X); rd = np.where(np.abs(k) < 2.5, np.abs(X - k) * .052, 9.); j1, j2 = .5 + .5 * np.tanh(1.1 * fib + .7 * mid), .5 + .5 * np.tanh(1.2 * fib2 + .6 * big)
    tone = .19 * big + .20 * mid + .045 * fib + .03 * fib2; c = K.ramp(DARK, BASE, RED_, 1.15 * tone - .14); near = np.minimum(m, rd * 1.3)
    c = L(c, RED_, .55 * np.exp(-near / .010) * (.35 + .65 * j1)); c = L(c, WORN, .75 * st(.35, 1.5, fib2 + .5 * fib) * np.exp(-m / .007)); c = L(c, WORN * .9, .55 * st(.5, 1.7, fib2 + .4 * mid) * np.exp(-rd / .006)); c = L(c, DARK * .7, .70 * vein); c = L(c, RED_ * 1.1, .25 * np.roll(vein, 3, 1))
    c = c * (1 - .78 * np.exp(-cast / .0062))[..., None]
    for x, w0, w1 in ((rd, .0008, .0026), (m, .0011, .0034)):      # rubbed bright on every ridge and edge
        br = st(-1.3, .5, .8 * mid + .6 * fib2 + .4 * big)[..., None].repeat(1, -1)[..., 0]; c = L(c, WORN, .78 * br * np.exp(-(x / (w1 * (.45 + .8 * j2))) ** 1.6)); c = L(c, PALE, .80 * br * np.exp(-(x / (w0 * (.6 + .8 * j1))) ** 2))
    wr = np.exp(-np.abs(K.noise(h, N, 13, 751, 9) + .4 * K.noise(h, N, 5, 752, 5)) / .16) * st(-.6, 1.0, K.noise(h, N, 70, 753)); c = L(c, DARK * .8, .30 * wr); H = .08 * fib + .05 * fib2 + .55 * mid + .16 * fine - 1.5 * wr - 2.4 * vein; R = np.clip(.50 + .05 * mid + .06 * big - .05 * fib, .38, .75); O = 1 - .55 * np.exp(-cast / .006)
    lo = N - h; Z = np.zeros((lo, N, 3)); Hl, Rl, Ml = np.zeros((lo, N)), np.full((lo, N), .55), np.zeros((lo, N)); v = (np.arange(lo) + .5) / N
    # rim strip
    i = (v > .2295); g = K.noise(lo, N, 2, 731, 40); g2 = K.fbm(lo, N, 14, 732, 3); Z[i] = K.ramp(DARK * 1.2, C(.47, .20, .115), PALE, .46 * g + .34 * g2 - .05)[i]; Hl[i] = (.5 * g + .4 * g2)[i]
    # cheek pieces (u 0..0.5: along the height, v across from the face edge back) and middle scales (0.5..0.75, 0.75..1)
    a, b = int(.10 * N), int(.2295 * N); q_, u_ = np.meshgrid((np.arange(a, b) - a + .5) / (b - a), np.arange(N) / N, indexing="ij"); big, mid, fib, fib2, fine, vein = leather(b - a, N, 760, 3); fib, fib2 = K.noise(b - a, N, 3.0, 761, 60), K.noise(b - a, N, 1.5, 762, 26); t = .16 * big + .13 * mid + .22 * fib + .12 * fib2
    GREY = C(.225, .150, .138); c2 = K.ramp(DARK, L(BASE * .92, GREY, .45 + .25 * np.tanh(big)), C(.45, .25, .205), 1.15 * t); H2 = .9 * fib + .5 * fib2 + .8 * mid - 2.4 * vein; c2 = L(c2, DARK * .7, .7 * vein); T_ = u_ * 2
    cut = np.full(q_.shape, 9.)                                    # the cuts that divide the cheek pieces into plates
    for p0, p1 in (((.05, .30), (.50, .16)), ((.30, .23), (.40, .62)), ((.40, .62), (.12, .74)), ((.40, .62), (.66, .72)), ((.52, .16), (.66, .72)), ((.66, .72), (.86, .52)), ((.66, .72), (.60, 1.0)), ((.12, .74), (.10, 1.0))):
        w_ = .035 * np.tanh(mid * .5); px, py = (T_ - p0[0]) * .15, (q_ + w_ * .35 - p0[1]) * .10; ex, ey = (p1[0] - p0[0]) * .15, (p1[1] - p0[1]) * .10; z = np.clip((px * ex + py * ey) / (ex * ex + ey * ey), 0, 1); cut = np.minimum(cut, np.hypot(px - z * ex, py - z * ey))
    ch = u_ < .5; c2 = L(c2, DARK * .55, .90 * np.exp(-(cut / .0009) ** 2) * ch); c2 = L(c2, WORN * .85, .50 * np.exp(-((cut - .0019) / .0009) ** 2) * ch * (.4 + .6 * (fib > 0))); H2 = H2 - 5 * np.exp(-(cut / .0009) ** 2) * ch
    ed = np.where(ch, np.minimum(q_ * .10, np.minimum(T_, 1 - T_) * .15), 9.); ks = (u_ >= .5); ku = ((u_ - .5) * 4) % 1.0; side = np.minimum(ku, 1 - ku) * .036; mr = np.abs(ku - .5) * .036; tip = (1 - q_) * .05; ed = np.where(ks, np.minimum(side, tip), ed); c2 = np.where(ks[..., None], K.ramp(DARK * 1.1, BASE * 1.06, RED_ * 1.1, 1.2 * (.16 * big + .12 * mid + .2 * K.noise(b - a, N, 26, 771, 2.6))), c2)
    c2 = L(c2, WORN, .6 * np.exp(-ed / .0022)); c2 = L(c2, PALE, .8 * np.exp(-(ed / .0010) ** 2)); c2 = L(c2, WORN, .7 * np.exp(-(mr / .0020) ** 2) * ks); c2 = L(c2, PALE, .85 * np.exp(-(mr / .0009) ** 2) * ks); Z[a:b] = c2; Hl[a:b] = H2; Rl[a:b] = np.clip(.54 + .05 * mid, .4, .75)
    # band: aged grey brass, brighter along its rims, dark in the hollows
    a = int(.10 * N); vb = (np.arange(a)[:, None] + .5) / a; big, mid, fine = K.fbm(a, N, 40, 781, 3), K.fbm(a, N, 9, 782, 4), K.noise(a, N, 1.2, 783); sc = np.exp(-np.abs(K.noise(a, N, 5, 784, 40)) / .03) * st(.6, 1.8, K.noise(a, N, 20, 785)); t = .13 * big + .13 * mid - .4 * sc + .08 * fine; c3 = K.ramp(C(.16, .115, .075), C(.385, .300, .205), C(.61, .525, .405), t); eb = np.minimum(vb, 1 - vb)
    gr = np.exp(-((eb - .17) / .022) ** 2); c3 = L(c3, C(.12, .085, .05), .75 * gr); c3 = L(c3, C(.63, .54, .42), .55 * st(.13, .02, eb)); Z[:a] = c3; Hl[:a] = .7 * mid + .2 * fine - 2.5 * gr - 1.2 * sc; Rl[:a] = np.clip(.50 - .06 * mid, .36, .7); Ml[:a] = np.clip(.80 + .1 * t, .5, 1)
    K.write(d, "helm3", np.clip(np.vstack([Z, c]), 0, 1), K.normal_map(np.vstack([Hl, H]), .9, wrap=False), np.vstack([np.ones((lo, N)), O]), np.vstack([Rl, R]), np.vstack([Ml, 0 * O]))


def head():
    pc = LPiece("f_head_" + OUTFIT); w = bone(Head=1.0); helm_sheet(f"{ART}/{OUTFIT}/source/tex"); fine = 1 if FAST else 1.5
    def sheet(P, n, uv, thick=.0034, rim=(0,), ew=.0031, name="row"):
        """one plate; rim: which of its edges get the rubbed roll (0 first row, 1 last row, 2 all round)"""
        splate(pc, P, n, w, uv, "helm3", thick, None, name=name)
        for r in rim:
            if r == 2:
                l = rim_of(Cloth(name, P, uv, "helm3"), P)[0]; m_ = rim_of(Cloth(name, P, uv, "helm3"), n)[0]; pc.ribbon(l, unit(m_), w, ew, ew * .72, "hrim", "helm3", closed=True, seg=6, tag="rim")
            else:
                pc.ribbon(P[-r], n[-r], w, ew, ew * .72, "hrim", "helm3", seg=6, tag="rim")
    def part(lo, hi, nt, lift, rim, name, ew=.0031):
        """a plate between the edge lines lo (first row) and hi; lift(t) off the ground form"""
        t = np.linspace(0, 1, int(nt * fine))[:, None]; q = np.broadcast_to(QC, (len(t), len(QC))); s = lo(QC) + (hi(QC) - lo(QC)) * t; P, n = helm_at(q, s), helm_n(q, s); P = P + n * lift(t)[..., None]; sheet(P, n, huv(q, s), rim=rim, name=name, ew=ew)
        for k in range(-2, 3):                                     # the rubbed ridges
            j = (k + 3) * len(QN); pc.ribbon(P[:, j] + n[:, j] * .0002, n[:, j], w, .0021, .0017, "hrim", "helm3", seg=5, tag="ridge")
    K0 = lambda v: (lambda q: 0 * np.asarray(q, float) + v)
    # dark inside of the helmet, just under all plates
    s = np.linspace(.15, 8.7, 40)[:, None]; q = np.broadcast_to(QC, (40, len(QC))); s = np.broadcast_to(s, q.shape); P, n = helm_at(q, s), helm_n(q, s); pc.cloth(Cloth("inside", P - n * .0018, np.dstack([q * .1, s * .09]), "dhide", np.broadcast_to(w, q.shape + (NB,)).copy()))
    # rows from the neck guard up, each over the next, then the front and the cap over both
    for k in (4, 3, 2, 1):
        top = E_BACK[k - 1]; part(E_BACK[k], lambda q, top=top: top(q) - .42, 10, lambda t: .0008 + .0086 * (1 - t) ** 1.3, (0,), "row", .0050 if k == 4 else .0034)
    part(K0(0.0), lambda q: E_FRONT(q) + .35, 12, lambda t: .0010 + 0 * t, (), "front")
    part(E_BACK[0], E_FRONT, 22, lambda t: .0050 + .0018 * np.abs(2 * t - 1) ** 3, (0, 1), "cap")
    # two scales standing on the middle ridge, points up
    for u0, tab, l0, l1 in ((.5, [(.42, .36), (.62, .38), (1.02, .50), (1.28, .25), (1.54, .004)], .0042, .0112), (.75, [(-.05, .40), (.18, .40), (.52, .40), (.70, .20), (.88, .004)], .0052, .0108)):
        S_, Q_ = np.array(tab).T; t = np.linspace(0, 1, 15); s = S_[0] + (S_[-1] - S_[0]) * t; hw = np.interp(s, S_, Q_); f = np.linspace(-1, 1, 13); f = np.sign(f) * np.abs(f) ** 1.2; q = hw[:, None] * f; sg_ = np.broadcast_to(np.maximum(s, 0)[:, None], q.shape); P, n = helm_at(q, sg_), helm_n(q, sg_); P = P + n * (l0 + (l1 - l0) * t[:, None] + .0012 * (1 - np.abs(f)))[..., None]
        sheet(P, n, np.dstack([u0 + .25 * (.5 + .49 * f + 0 * q), .1005 + .128 * np.broadcast_to(t[:, None], q.shape)]), .0030, (), name="kite"); l = np.vstack([P[:, 0], P[::-1, -1][1:]]); m_ = np.vstack([n[:, 0], n[::-1, -1][1:]]); pc.ribbon(l, m_, w, .0026, .0022, "hrim", "helm3", seg=6, tag="rim"); pc.ribbon(P[:, 6] + n[:, 6] * .0002, n[:, 6], w, .0021, .0017, "hrim", "helm3", seg=5, tag="ridge")
    # cheek pieces: down beside the face, a step inward level with the nose, the point beside the chin, back under the rows
    Rc = PchipInterpolator([15, 22, 30, 40, 50, 60, 75, 90, 105, 118], [.110, .1125, .1130, .1085, .1045, .1025, .1015, .1020, .1035, .1060]); Tin = PchipInterpolator([1.640, 1.690, 1.716, 1.722, 1.729, 1.745, 1.765, 1.80], [21.0, 26.0, 28.5, 30, 38.5, 43.5, 47.5, 50]); Zb = PchipInterpolator([0, .10, .25, .45, .62, .8, 1], [1.6480, 1.6535, 1.6680, 1.6850, 1.6930, 1.694, 1.692]); trees = []
    for sg in (1, -1):
        zt = 1.800; T = np.unique(np.concatenate([np.linspace(0, 1, 26), np.linspace(.42, .60, 14)])); q = np.linspace(0, 1, 18) ** 1.1; T, Q = np.meshgrid(T, q, indexing="ij"); Z = Zb(Q) + (zt - Zb(Q)) * T; A = Tin(Z) + (116 - Tin(Z)) * Q
        rad = lambda A, Z: Rc(A) - .012 * sstep(1.705, 1.650, Z) * sstep(30, 62, A) - .0035 * sstep(1.70, 1.65, Z); f = lambda A, Z: np.stack([sg * rad(A, Z) * np.sin(np.radians(A)), HEAD_Y - rad(A, Z) * np.cos(np.radians(A)), Z], -1); P = f(A, Z); n = unit(np.cross(f(A + 1, Z) - f(A - 1, Z), f(A, Z + .002) - f(A, Z - .002))); n = np.where((n * (P - [0, HEAD_Y, 1.74])).sum(-1, keepdims=True) < 0, -n, n)
        sheet(P, n, np.dstack([.5 * T * .998 + .001, .1005 + .128 * Q]), .0040, (2,), .0036, "cheek"); trees.append((P.reshape(-1, 3), [[i * 18 + j, i * 18 + j + 1, (i + 1) * 18 + j + 1, (i + 1) * 18 + j] for i in range(P.shape[0] - 1) for j in range(17)]))
        for a_, z_, r in ((33.5, 1.7135, .0031), (30.5, 1.6660, .0031), (56, 1.7010, .0026), (70, 1.7050, .0030), (72, 1.7420, .0026)):
            p, o = f(np.array(a_), np.array(z_)), None; o = unit(np.array([sg * np.sin(np.radians(a_)), -np.cos(np.radians(a_)), 0])); rivets(pc, [p], [o], [w], r)
    # brow band of aged brass, pointed in the middle, with a square tab on each temple
    q, s = np.meshgrid(np.linspace(-3, 3, 97), np.linspace(0, 1.3, 14)); P = helm_at(q, s) + helm_n(q, s) * .0015; Vs, Fs, k = [], [], 0
    for V, F in trees + [(P.reshape(-1, 3), [[i * 97 + j, i * 97 + j + 1, (i + 1) * 97 + j + 1, (i + 1) * 97 + j] for i in range(13) for j in range(96)])]:
        Vs.append(V); Fs += [[x + k for x in f] for f in F]; k += len(V)
    bv = BVHTree.FromPolygons(np.vstack(Vs).tolist(), Fs); ka = [0, 8, 17, 30, 42, 50, 57, 66, 96]; lo, hi = PchipInterpolator(ka, [1.7765, 1.7875, 1.7920, 1.7880, 1.7775, 1.7740, 1.7705, 1.7670, 1.7670]), PchipInterpolator(ka, [1.8060, 1.8160, 1.8190, 1.8110, 1.8010, 1.7990, 1.8060, 1.8130, 1.8130])
    A = np.concatenate([np.linspace(-96, -50, 14), np.linspace(-48, 48, 49), np.linspace(50, 96, 14)]); t = np.linspace(0, 1, 7)[:, None]; r = np.abs(A); Z = lo(r) + (hi(r) - lo(r)) * t; R = np.zeros(Z.shape)
    for i in np.ndindex(Z.shape):
        d = radial(A[i[1]] + .013); c = np.array([0, HEAD_Y, Z[i]]); h = bv.ray_cast(Vector(c + d * .3), Vector(-d), .28); R[i] = np.nan if h[0] is None else .3 - h[3]
    mR = np.array([np.nanmean(x) if np.isfinite(x).any() else np.nan for x in R.T]); ok = np.isfinite(mR); mR = np.interp(A, A[ok], mR[ok]); R = np.where(np.isfinite(R), R, mR[None]); R = np.maximum(gaussian_filter(R, (1.2, 1.4), mode="nearest"), R - .001) + .0040 + .0040 * np.exp(-(A / 5.0) ** 2) + .0012 * np.sin(np.pi * t) + .0050 * sstep(52, 68, r); a = np.radians(A); P = np.stack([R * np.sin(a), HEAD_Y - R * np.cos(a), Z], -1); c = Cloth("band", P, None, "helm3", None); n = outward(c)
    splate(pc, P, n, w, np.dstack([np.broadcast_to((A + 96) / 192, Z.shape), .001 + .098 * np.broadcast_to(t, Z.shape)]), "helm3", .0050, None, name="band"); l, m_ = rim_of(c, P)[0], rim_of(c, n)[0]; pc.ribbon(l + m_ * .0004, m_, w, .0046, .0038, "plain", closed=True, seg=6, tag="brassrim"); pc.ribbon(P[:, 38] + n[:, 38] * .0002, n[:, 38], w, .0034, .0026, "plain", seg=5, tag="brassrim")
    for a_, v_, r in ((17, .46, .0060), (9.5, .42, .0028), (31, .50, .0040), (41, .50, .0032), (79, .5, .0076)):
        for sg in (1, -1):
            j = int(np.argmin(np.abs(A - sg * a_))); i = int(round(v_ * 6)); rivets(pc, [P[i, j]], [n[i, j]], [w], r)
    return pc


_tx = f"{ART}/{OUTFIT}/source/tex"
if not os.path.exists(_tx + "/helm3_orm.png"):                      # run() wants every sheet to be there; head() paints it anew
    helm_sheet(_tx)


run("leather_tier_3", [("legs", legs), ("chest", chest), ("waist", waist), ("hands", hands), ("feet", feet), ("head", head)], ["trim", "edge3", "scale3", "torso3", "dhide", "quilt3", "diamond3", "redcloth", "brass3", "lbrown", "ldark", "lboot", "lshoe", "crackle", "sole3", "helm3"])
