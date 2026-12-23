"""Plate tier 4, female: blackened dragon-scale plate with copper-brown worn edges. Closed helmet with a fanned, spiked crown and a slit; scale cuirass with scalloped gorget; pauldrons
of jagged lames with an upright fin; star elbow cops; studded belt over scalloped fauld, scale tassets and two hanging scale panels; ragged brown skirt; scaled greaves, lamed sabatons.
Everything scaly is made by teeth(): rows of pointed teeth, each with a ridge and its own worn copper edge from the "dscale" sheet, laid on a Lay (a grid measured in metres).
Nothing is solved: cloth has the skin's weights, plates are rigid and laid clear of what is under them by raycast."""
import copy
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gear import *

TORSO = bone(Spine=0.30, Spine1=0.35, Spine2=0.35); HD = bone(Head=1.0); HIPS = bone(Hips=1.0); rad = np.radians
DONE = {}; RG = np.random.default_rng(404)
B1 = lambda s, n: bone(**{SIDE[s] + n: 1.0})


# ---------------------------------------------------------------- laying things on things
def tree(pc):
    if getattr(pc, "_n", -1) != len(pc.f):
        pc._b = BVHTree.FromPolygons(np.vstack(pc.v).tolist(), [tuple(f) for f in pc.f]); pc._n = len(pc.f)
    return pc._b


def height(P, N, pcs, far=0.06, deep=0.05):
    """height of the outermost surface of the pieces over points P along N (-9 = nothing)"""
    sh = P.shape[:-1]; Q, M = P.reshape(-1, 3), np.broadcast_to(N, P.shape).reshape(-1, 3); h = np.full(len(Q), -9.0)
    for b in [tree(p) for p in pcs if p is not None and p.f]:
        for i in range(len(Q)):
            r = b.ray_cast(Vector(Q[i] + M[i] * far), Vector(-M[i]), far + deep)
            if r[0] is not None:
                h[i] = max(h[i], far - r[3])
    return h.reshape(sh)


def settle(P, N, pcs, gap=0.003, soft=1.5, far=0.05, wrap=False):
    """push a grid outward until it clears the pieces by gap, softly"""
    md = ("nearest", "wrap") if wrap else "nearest"; soft = np.asarray(soft, float) * np.ones(2); d = np.maximum(height(P, N, pcs, far) + gap, 0); d = np.maximum(gaussian_filter(d, soft, mode=md), d); d = np.maximum(gaussian_filter(d, soft * 0.7, mode=md), 0.92 * d); return P + np.broadcast_to(N, P.shape) * d[..., None]


def drop(P, N, pcs, lift=0.0, sm=1.2, far=0.05):
    """lay a path (n x 3) on the pieces"""
    N = unit(np.broadcast_to(N, P.shape)); h = height(P, N, pcs, far); ok = h > -5
    if not ok.any():
        return P
    x = np.arange(len(P)); h = np.interp(x, x[ok], h[ok]); h = np.maximum(gaussian_filter1d(h, sm, mode="nearest"), h - 0.0015) if sm else h; return P + N * (h + lift)[:, None]


class Lay:
    """a grid c measured out in metres: s across (0 at column u0 of c; polar = metres per degree on a full ring instead of arc length), h up (one value per row of c)"""
    def __init__(self, c, u0, h, smax=0.3, polar=None, n=241):
        a, b = c.P.shape[:2]; N = outward(c); s = np.linspace(-smax, smax, n); FU = np.zeros((a, n)); j = np.arange(-b // 2, b // 2 + 1) + u0 if c.wrap else np.arange(b, dtype=float)
        for i in range(a):
            if polar:
                FU[i] = u0 + s / polar * (b / 360 if c.wrap else 1.0)
            else:
                q = c.at(np.full(len(j), i), j); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); l -= np.interp(u0, j, l); FU[i] = np.interp(s, l, j)
        R = np.arange(a)[:, None] * np.ones(n); self.c = Cloth("lay", c.at(R, FU), None, c.mat, c.at(R, FU, c.W)); self.N = unit(c.at(R, FU, N)); h = np.asarray(h, float); self.o = np.argsort(h); self.h, self.smax, self.n = h, smax, n

    def __call__(self, S, H):
        fv = np.interp(H, self.h[self.o], np.arange(len(self.h))[self.o]); fu = (np.asarray(S, float) + self.smax) / (2 * self.smax) * (self.n - 1); return self.c.at(fv, fu), unit(self.c.at(fv, fu, self.N)), self.c.at(fv, fu, self.c.W)


KIND = {"bat": lambda x: np.sin(np.pi / 2 * np.clip(x, 0, 1)) ** 0.85, "point": lambda x: 0.80 * x ** 0.95 + 0.20 * x ** 2.5}


def teeth(pc, L, cs, hs, lo, hi, dp, W=None, kind="bat", base=0.002, tilt=0.007, ridge=0.004, curl=0.0, mat="dscale", nx=9, nt=6, thick=0.0025, back=False, rim=0.0030, trim="trim", skip=None):
    """one row of teeth: centres cs, half widths hs (number, or a (left, right) pair each), points at height lo(s), arcs dp higher between them, upper edge hi(s). Metres: base lift, tilt (points stand off more),
    ridge down each tooth, curl of the points. W: a vector, a function of points, or None = the mean under the row. back: free-hanging, so it gets an inside and a rim all round"""
    f = lambda q: q if callable(q) else (lambda s: np.full(np.shape(s), float(q))); lo, hi = f(lo), f(hi); cs = np.asarray(cs, float); hs = np.array([(q, q) if np.isscalar(q) else q for q in (hs if np.ndim(hs) else [hs] * len(cs))], float)
    X = np.linspace(-1, 1, nx); X = np.sign(X) * np.abs(X) ** 1.25; T = np.linspace(0, 1, nt)[:, None] ** 1.25; E, EN, EW, G = [], [], [], []
    for c, (l, r) in zip(cs, hs):
        s = c + np.where(X < 0, X * l, X * r); e = lo(s) + dp * KIND[kind](np.abs(X)); top = hi(s) - (0.022 * np.abs(X) ** 2.5 if kind == "point" and nx < 13 else 0); H = e + (top - e) * T; P0, N, w = L(np.broadcast_to(s, H.shape), H); k = 1 - np.abs(X)
        P = P0 + N * (base + tilt * (1 - T) + ridge * k ** 1.15 * (1 - 0.45 * T) + curl * (1 - T) ** 2.2 * (1 - 0.55 * np.abs(X)))[..., None]; G.append((P, N, w, np.broadcast_to(s, H.shape), H - e))
    mean = np.mean([g[2].reshape(-1, NB).mean(0) for g in G], 0) if W is None else W
    for i, (P, N, w, s, dH) in enumerate(G):
        if skip is not None and skip(P):
            continue
        w = W(P) if callable(W) else np.broadcast_to(mean, P.shape[:2] + (NB,)); d = np.concatenate([np.zeros((1, nx)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)]); q = RG.integers(0, 4, 2); U = (q[0] + 0.02 + 0.96 * (0.5 + 0.5 * X * RG.choice([-1, 1]))) / 4; V = (q[1] + 0.015 + 0.97 * np.clip(d / 0.11, 0, 1)) / 4; up = unit(P[1] - P[0])
        Q = np.concatenate([(P[0] - N[0] * thick + up * thick * 0.5)[None], P]); uv = np.dstack([np.broadcast_to(U, (nt + 1, nx)), np.concatenate([V[:1], V])]); w2 = np.concatenate([w[:1], w]).copy(); h = nx // 2
        for a_, b_ in ((slice(0, 2), slice(None)), (slice(1, None), slice(0, h + 1)), (slice(1, None), slice(h, None))):      # bevel and the two flanks apart, so the ridge and the edge stay crisp
            pc.cloth(Cloth("scale", Q[a_, b_], uv[a_, b_], mat, w2[a_, b_]))
        if back:
            I = P - N * thick; pc.cloth(Cloth("scale_in", I, np.dstack([s, H * 0 + dH]) * tile("steel"), "steel", w.copy()))
        E.append((P, N, w))
    if rim and E:
        cat = lambda k, r: np.concatenate([e[k][r][(1 if j else 0):] for j, e in enumerate(E)]); p, n, w = [cat(k, 0) for k in range(3)]
        if back:
            f_ = lambda k: np.concatenate([cat(k, 0), E[-1][k][1:, -1], cat(k, -1)[::-1][1:], E[0][k][1:-1, 0][::-1]]); p, n, w = f_(0), f_(1), f_(2)
        ok = np.linalg.norm(np.diff(p, axis=0), axis=1); p, n, w = [x[np.append(True, ok > 1e-5)] for x in (p, n, w)]; t0 = pc.trim; pc.trim = trim; pc.ribbon(p - n * thick * 0.35, n, w, rim, rim * 0.95, "plain", seg=4, closed=back, tag="scale_rim"); pc.trim = t0
    return G


def rivet(pc, P, N, W, r=0.0042, on=True):
    P, N = np.atleast_2d(P), unit(np.atleast_2d(N)); W = np.broadcast_to(W, (len(P), NB)); t0 = pc.trim; pc.trim = "trim"; P = np.array([drop(p[None], n[None], [pc], 0, 0)[0] for p, n in zip(P, N)]) if on else P
    for p, n, w in zip(P, N, W):
        pc.bead(p + n * r * 0.2, n, r, r * 0.72, w, "plain", seg=9, rows=4, tag="rivet")
    pc.trim = t0


def pl(pc, c, v0, v1, l, r, lift=0.0, w=None, over=(), gap=0.0035, soft=1.5, studs=(), rs=0.0042, **k):
    """armor_plate in black steel, laid over other pieces, with copper rivets at (up, across)"""
    if over:
        c = copy.copy(c); n = outward(c); c.P = settle(c.P + n * lift, n, over, gap, soft, 0.05, c.wrap); lift = 0.0
    t0 = pc.trim; pc.trim = "trim2"; o = armor_plate(pc, c, v0, v1, l, r, lift, "steel", weights=w, **{"rim": 0.0050, **k}); pc.trim = t0; a, b = o.P.shape[:2]
    for t, q in studs:
        rivet(pc, o.at(t * (a - 1), q * (b - 1)), o.at(t * (a - 1), q * (b - 1), o.N), o.W[0, 0], rs, on=False)
    return o


def lstrap(pc, P, O, W, width=0.020, thick=0.0042, at=None, on=(), tip=False, holes=(), lift=0.0, stud=(), metal="trim", far=0.05):
    """leather strap lying on the pieces, with buckle and keeper at share at of its length, pointed end, holes, rivets"""
    P, O, W = [np.asarray(x, float) for x in (P, O, W)]; W = np.broadcast_to(W, (len(P), NB)); O = np.broadcast_to(O, P.shape); m = max(12, int(np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / 0.007)); q, o, w = resample(P, m, O, W); o = unit(o)
    if on:
        q = drop(q, o, on, thick * 0.45 + lift, 1.4, far)
    t0 = pc.trim; pc.ribbon(q, o, w, width, thick, "plain", "leather", flat=True, tag="strap", taper=[1] * 9 + [0.95, 0.25] if tip else None); t = np.gradient(q, axis=0); pc.trim = metal
    if at is not None:
        i = int(np.clip(at, 0.08, 0.92) * (m - 1)); buckle(pc, q[i] + o[i] * thick * 0.6, o[i], t[i], w[i], width * 1.05)
    for h in holes:
        i = int(h * (m - 1)); pc.torus(q[i] + o[i] * thick * 0.45, o[i], 0.0026, 0.0009, w[i], seg=8, ring=4, tag="eyelet")
    for h in stud:
        i = int(h * (m - 1)); pc.bead(q[i] + o[i] * thick * 0.5, o[i], 0.0036, 0.0026, w[i], "plain", seg=9, rows=4, tag="rivet")
    pc.trim = t0; return q, o, w


def round_strap(pc, c, v, a, b, w, **k):
    """strap round a limb grid at row share v from angle a to b"""
    m = 26; n, u = c.P.shape[:2]; fu = np.linspace(a, b, m) / 360 * u; fv = np.full(m, v * (n - 1)); return lstrap(pc, c.at(fv, fu), unit(c.at(fv, fu, outward(c))), w, on=[pc], **k)


# ================================================================ chest
def shell():
    """one smooth surface round the trunk, the hollows and the bra's ridge bridged, the waist partly followed"""
    zs = np.arange(1.10, 1.571, 0.01); th = np.arange(-180, 180, 3.0); T, Z = np.meshgrid(th, zs); R = torso_shell(1.10, 1.58)(T, Z); p = lambda X: np.pad(X, ((0, 0), (15, 15)), mode="wrap"); C1 = grey_closing(p(R), (15, 11), mode="nearest")[:, 15:-15]; C2 = grey_closing(p(R), (33, 11), mode="nearest")[:, 15:-15]
    S = np.maximum(C1, 0.55 * C1 + 0.45 * C2); S = np.maximum(gaussian_filter(S, (2.2, 2.0), mode=("nearest", "wrap")), R + 0.001); return ring_interp(gaussian_filter(S, (1.0, 1.0), mode=("nearest", "wrap")), zs, th)


ARMHOLE = lambda t: PchipInterpolator([0, 38, 50, 58, 65, 73, 84, 96, 106, 114, 121, 129, 140, 180], [1.520, 1.528, 1.524, 1.500, 1.460, 1.424, 1.406, 1.406, 1.416, 1.440, 1.478, 1.518, 1.530, 1.530])(np.abs(((np.asarray(t, float) + 180) % 360) - 180))


def blades(c, gap=0.0125, most=0.017):
    """stand the back off the shoulder blades as far as they come out in the walk and the runs (helper of plate_tier_2)"""
    n = outward(c); sh = c.P.shape[:2]; e = np.zeros(sh); Z = c.P[..., 2]
    for _c, _f, M in body.frames({"Walking": 3.0, "Run_03": 4.0, "Running": 4.0}):
        P, A = B.lbs(c.P.reshape(-1, 3), c.W.reshape(-1, NB), M); d = B.signed(body._bvh(B.lbs(body.V, body.W, M)[0], body.T), P, 0.06)[0].reshape(sh); e = np.maximum(e, gap - d)
    e = np.maximum(e, e[:, ::-1]) * sstep(1.34, 1.42, Z) * (np.cos(rad(c.th)) < 0.2); e = np.clip(e, 0, most); e = np.maximum(gaussian_filter(e, (4, 6), mode=("nearest", "wrap")), 0.92 * gaussian_filter(e, (1.5, 2), mode=("nearest", "wrap"))); c.P = c.P + n * e[..., None]


def chest():
    pc = Piece("f_chest_plate_tier_4"); R = shell()
    skin_layer(pc, "browncloth", lambda V: (V[:, 2] > 1.10) & (V[:, 2] < 1.67) & (np.abs(V[:, 0]) < 0.25), [((0, 0, 1.112), (0, 0, -1)), ((0, 0, 1.648), (0, 0, 1)), ((0.204, 0, 0), (1, 0, 0)), ((-0.204, 0, 0), (-1, 0, 0))], lift=0.0065, smooth=10,
               extra=lambda V, N: 0.0055 * sstep(-0.02, 0.01, V[:, 1]) * sstep(1.40, 1.44, V[:, 2]) * sstep(1.575, 1.545, V[:, 2]) * sstep(0.07, 0.10, np.abs(V[:, 0])), uv=torso_uv, period=1.0, tag="tunic")
    cr = lambda V, N: 0.0036 * np.exp(-((np.abs(V[:, 0]) - 0.44) / 0.055) ** 2) * (1 + np.sin(np.abs(V[:, 0]) * 230 + 2.2 * np.sin(np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.51)))) + 0.0012 * (1 + np.sin(np.abs(V[:, 0]) * 110 + 80 * V[:, 1]))
    for s in (1, -1):
        skin_layer(pc, "browncloth", lambda V: (V[:, 0] * s > 0.17) & (V[:, 0] * s < 0.68) & (V[:, 2] > 1.40), [((s * 0.198, 0, 0), (-s, 0, 0)), ((s * 0.652, 0, 0), (s, 0, 0))], lift=0.0055, smooth=5, extra=cr, uv=arm_uv, period=0.28, tag="sleeve")
        g = limb_grid("wrist", "arm", s, 0.636, 0.652, 0.0072, "leather"); i = len(g.P) // 2; pc.ribbon(g.P[i], outward(g)[i], g.W[i], 0.014, 0.004, "plain", "leather", closed=True, flat=True)
    q = np.arange(72) * 5.0; z = 0 * q + 1.115; pc.ribbon(pol(q, z, hipR(q, z) + 0.0078), radial(q), hipW(q, z), 0.013, 0.004, "plain", "leather", closed=True, flat=True, tag="hem")
    # cuirass: one closed black shell, scales laid on its front and back
    f = np.linspace(-180, 180, 2000); L = np.concatenate([[0], np.cumsum(np.hypot(0.14 * np.diff(rad(f)), np.diff(ARMHOLE(f))))]); th = np.interp(np.arange(108) / 108 * L[-1], L, f); V, T = np.meshgrid(np.linspace(0, 1, 28), th, indexing="ij"); Z = 1.152 + (ARMHOLE(T) - 1.152) * V; off = lambda t: 0.0125 + 0.0050 * sstep(100, 140, np.abs(((t + 180) % 360) - 180))
    P = pol(T, Z, R(T, Z) + off(T)); cu = Cloth("cuirass", P, np.dstack([np.concatenate([T, T[:, :1] + 360], 1) / 360 * 2, np.concatenate([Z, Z[:, :1]], 1) * 2]), "steel", np.broadcast_to(TORSO, P.shape[:2] + (NB,)).copy(), wrap=True); cu.th = T; blades(cu); pc.trim = "trim2"; cu.N = outward(cu); plate(pc, cu, 0.0030, None); pc.ribbon(cu.P[0] + cu.N[0] * 0.0004, cu.N[0], cu.W[0], 0.0065, 0.0040, "plain", closed=True, tag="hem_rim")
    for a_, b_ in ((42, 138), (-138, -42)):                        # raised edge round the armholes only: the gorget lies over the neckline
        i = np.flatnonzero((th > a_) & (th < b_)); pc.ribbon(cu.P[-1, i] + cu.N[-1, i] * 0.0004, cu.N[-1, i], TORSO, 0.0065, 0.0040, "plain", tag="arm_rim")
    pc.trim = "trim"
    zz = np.linspace(1.150, 1.560, 42); V, T = np.meshgrid(zz, np.arange(120) * 3.0 - 180, indexing="ij"); P = pol(T, V, R(T, V) + off(T)); G = Cloth("g", P, None, "steel", np.broadcast_to(TORSO, P.shape[:2] + (NB,)).copy(), wrap=True); one = Piece("one"); one.trim = "trim2"; plate(one, cu, 0.003); h = height(P, outward(G), [one], 0.04, 0.03); G.P = P + outward(G) * gaussian_filter(np.where(h > -5, h, 0), (1, 1), mode=("nearest", "wrap"))[..., None]; DONE["cu"] = one
    for u0, d, lim, top in ((60, 0.0440, 0.150, 1.400), (0, 0.0400, 0.142, 1.430)):
        Y = Lay(G, u0, zz, 0.20)
        for r in range(14):
            lo = 1.160 + 0.0250 * r
            if lo > top:
                break
            cs = [k * d for k in range(-5, 6) if (k - r) % 2 == 0 and abs(k * d) < lim - 0.018 * (lo > 1.36)]; teeth(pc, Y, cs, d * 1.0, lo, lo + 0.066, 0.031, TORSO, "point", base=0.0008, tilt=0.0085, ridge=0.0050, nx=7, nt=5, rim=0.0024)
        if u0 == 60:                                               # the big scalloped row under the gorget
            teeth(pc, Y, [k * 0.045 for k in range(-3, 4)], 0.0225, lambda s: 1.408 + 0.16 * np.abs(s) + 0.9 * np.maximum(np.abs(s) - 0.10, 0), lambda s: 1.516 + 0 * s, 0.024, TORSO, base=0.0045, tilt=0.0110, ridge=0.0060, nx=9)
        else:
            teeth(pc, Y, [k * 0.058 for k in range(-2, 3)], 0.029, lambda s: 1.412 + 0.30 * np.abs(s), lambda s: 1.516 + 0 * s, 0.022, TORSO, base=0.0045, tilt=0.0110, ridge=0.0060, nx=9)
    rivet(pc, *[Lay(G, 60, zz, 0.25)(np.array([-0.135, 0.135]), np.array([1.395, 1.395]))[i] for i in (0, 1)], TORSO)
    # gorget: ridged rows running out from the neck, front and back, and a standing collar
    k = 0.0017; m = mantle_grid("gorget", length=0.190, neck=1.603, lift=0.0165, arms=False, fold=0, flare=0, nv=48, nu=144); n = outward(m); m.P = settle(m.P, n, [pc], 0.0030, (4.0, 4.0), 0.05, True); m.W = np.broadcast_to(TORSO, m.P.shape[:2] + (NB,)).copy(); hh = -np.linspace(0.190, 0, len(m.P)); u = m.P.shape[1]
    e = lambda a, b, p=2.0: (lambda s: -(b + (a - b) * np.abs(np.cos(np.clip(s / k, -90, 90) * np.pi / 180)) ** p)); Y = Lay(m, 0, hh, 95 * k, polar=k); cs = [j * 20 * k for j in range(-4, 5)]
    A, C_, D_ = e(0.158, 0.076, 0.7), e(0.104, 0.056, 1.3), e(0.056, 0.034)
    teeth(pc, Y, cs, 10 * k, A, lambda s: C_(s) + 0.028, 0.017, TORSO, base=0.0015, tilt=0.0060, ridge=0.0055, rim=0.0034); teeth(pc, Y, cs, 10 * k, C_, lambda s: D_(s) + 0.024, 0.011, TORSO, base=0.0030, tilt=0.0055, ridge=0.0045); teeth(pc, Y, cs, 10 * k, D_, -0.0005, 0.009, TORSO, base=0.0045, tilt=0.0045, ridge=0.0035)
    s_ = np.array([-60, -40, -20, 0, 20, 40, 60]) * k; p, o, _ = Y(s_, A(s_) + 0.014); rivet(pc, p, o, TORSO, 0.0044)
    Y = Lay(m, u // 2, hh, 95 * k, polar=k); A2, C2 = e(0.158, 0.078, 0.8), e(0.084, 0.052, 2.0); cs = [-60 * k, 0, 60 * k]
    teeth(pc, Y, cs, 30 * k, A2, lambda s: C2(s) + 0.026, 0.016, TORSO, base=0.0015, tilt=0.0060, ridge=0.0060, nx=13, rim=0.0040, trim="trim2"); teeth(pc, Y, cs, 30 * k, C2, -0.0005, 0.014, TORSO, base=0.0035, tilt=0.0055, ridge=0.0055, nx=13, rim=0.0036)
    s_ = np.array([-26, 26]) * k; p, o, _ = Y(s_, A2(s_) + 0.022); rivet(pc, p, o, TORSO, 0.0046); s_ = np.array([-66, -40, 40, 66]) * k; p, o, _ = Y(s_, 0 * s_ - 0.020); rivet(pc, p, o, TORSO, 0.0046)
    a = np.arange(48) * 7.5; o3 = np.array([0, -0.032, 0]); d = radial(a); Q = []
    for z0, z1, g in ((1.600, 1.600, 0.0150), (1.612, 1.614, 0.0125), (1.622, 1.634, 0.0125), (1.626, 1.650, 0.0135)):
        zc = z0 + (z1 - z0) * (0.5 - 0.5 * np.cos(rad(a))); r = np.array([(lambda x: 0.055 if x[0] is None else x[3])(body.bvh.ray_cast(Vector((0, -0.032, float(z))), Vector(v), 0.2)) for z, v in zip(zc, d)]); r = np.minimum(r, 0.075); r = np.maximum(gaussian_filter1d(r, 2, mode="wrap"), r) + g; Q.append(np.column_stack([d[:, :2] * r[:, None] + o3[:2], zc]))
    Q = np.array(Q); cl = Cloth("collar", Q, np.dstack([np.broadcast_to(np.linspace(0, 1, 49), (4, 49)), np.broadcast_to(np.linspace(0, 0.09, 4)[:, None], (4, 49))]), "steel", np.broadcast_to(bone(Spine2=0.6, Neck=0.4), Q.shape[:2] + (NB,)).copy(), wrap=True); cl.N = np.broadcast_to(d, Q.shape); pc.trim = "trim2"; plate(pc, cl, 0.0030, "plain", 0.0060); pc.trim = "trim"
    j = [18, 21, 24, 27, 30]; rivet(pc, 0.5 * (Q[1, j] + Q[2, j]), d[j], bone(Spine2=0.6, Neck=0.4), 0.0044)
    # leather over the shoulders, buckles down the sides
    for s in (1, -1):
        y = np.linspace(-0.085, 0.045, 18); lstrap(pc, np.column_stack([0 * y + s * (0.104 + 0.012 * np.cos(y * 20)), y, 1.60 - 0.02 * (y / 0.08) ** 2]), UP, TORSO, 0.030, 0.0050, on=[pc], stud=(0.12, 0.88), far=0.06)
        for z in (1.345, 1.225):
            t = np.linspace(70, 106, 14) * s; lstrap(pc, pol(t, 0 * t + z, R(t, 0 * t + z) + 0.013), radial(t), TORSO, 0.019, at=0.45, on=[pc], stud=(0.08, 0.92))
    for s in (1, -1):
        arm(pc, s)
    DONE["chest"] = pc; cnt = {}; [cnt.__setitem__(t, cnt.get(t, 0) + n) for t, _i, n in pc.tag]; log("points", sorted(cnt.items(), key=lambda x: -x[1])[:12]); return pc


def arm(pc, s):
    SH, AR, FA = 0.72 * B1(s, "Shoulder") + 0.28 * B1(s, "Arm"), B1(s, "Arm"), B1(s, "ForeArm"); j0 = body_joint(SIDE[s] + "Arm"); under = [pc]
    # shoulder surface: rings round the arm, x from the neck side out; h = -x
    xs = np.linspace(0.290, 0.108, 28); ph = np.linspace(-124, 124, 63); X, F = np.meshgrid(xs, ph, indexing="ij"); r = np.interp(X, [0.108, 0.145, 0.185, 0.235, 0.290], [0.070, 0.087, 0.090, 0.083, 0.074]); fr = np.abs(np.sin(rad(F))) ** 2; r = r + fr * np.interp(X, [0.108, 0.16, 0.22, 0.29], [0.024, 0.022, 0.010, 0.002])
    P = np.stack([s * X, j0[1] - r * np.sin(rad(F)), 1.533 + r * np.cos(rad(F))], -1); N = np.stack([0 * X, -np.sin(rad(F)), np.cos(rad(F))], -1); P = settle(P, N, under, 0.005, 2.2, 0.05); D = Cloth("dome", P, np.dstack([F, X]), "steel", np.broadcast_to(SH, P.shape[:2] + (NB,)).copy()); vx = lambda x: (0.290 - x) / 0.182; k = 0.00155
    lim = PchipInterpolator([0, 0.18, 0.45, 0.75, 1.0], [92, 112, 116, 100, 66]); v0, v1 = vx(0.236), vx(0.112)
    o = pl(pc, D, lambda q: v0 + 0.05 * abs(2 * q - 1) ** 2, v1, lambda t: 0.5 - float(lim(t)) / 248, lambda t: 0.5 + float(lim(t)) / 248, 0.0, SH, nv=19, nu=41, rim=0.0060, thick=0.0035, name="pauldron", studs=[(t, q) for q in (0.045, 0.955) for t in (0.10, 0.36, 0.62)] + [(0.12, 0.13), (0.12, 0.87)], rs=0.0050)
    Y = Lay(D, 31, -xs, 112 * k, polar=k * 4.0); jag_ = lambda tip, c=0.10: (lambda q: -(tip - c * np.abs(q)))
    for tip, up, base, tl, cu, w, cs in ((0.283, 0.205, 0.0015, 0.010, 0.016, AR, [-66, -33, 0, 33, 66]), (0.262, 0.175, 0.0055, 0.013, 0.024, SH, [-68, -34, 0, 34, 68]), (0.225, 0.142, 0.0100, 0.013, 0.020, SH, [-70, -42, -14, 14, 42, 70]), (0.182, 0.112, 0.0140, 0.008, 0.010, SH, [-56, -28, 0, 28, 56])):
        c_ = np.array(cs) * k; teeth(pc, Y, c_, (cs[1] - cs[0]) / 2 * k, jag_(tip), -up + 0.0, 0.030 if tip > 0.2 else 0.020, w, base=base, tilt=tl, ridge=0.0065, curl=cu, back=True, rim=0.0034, nt=8, nx=9)
    # upright fin along the neck edge
    ph = np.linspace(-80, 80, 41); T, F = np.meshgrid(np.linspace(0, 1, 8), ph, indexing="ij"); E, En, _ = Y(ph * k, np.full(41, -0.1155)); hgt = 0.062 * np.clip(1 - np.abs(ph - 4) / 86, 0, 1) ** 1.25 + 0.004; dr = unit(np.column_stack([np.full(41, s * 0.42), -0.75 * np.sin(rad(ph)), np.cos(rad(ph)) + 0.25]))
    Q = E + En * 0.0045 + dr * (hgt * T)[..., None] + np.array([s, 0, 0]) * (0.010 * T ** 2 * (hgt / 0.06))[..., None]; fin = Cloth("fin", Q, np.dstack([F * 0.003, T * 0.1]), "steel", np.broadcast_to(SH, Q.shape[:2] + (NB,)).copy()); fin.N = unit(np.cross(np.gradient(Q, axis=1), np.gradient(Q, axis=0))); pc.trim = "trim2"; plate(pc, fin, 0.0032, "plain", 0.0052); pc.trim = "trim"
    # upper arm: riveted lames, tail plate, straps
    g = limb_grid("upper", "arm", s, 0.440, 0.185, 0.0, "steel", nv=34, nu=80); hx = -np.linspace(0.440, 0.185, len(g.P)); kk = 0.0011; Y = Lay(g, 0, hx, 100 * kk, polar=kk)
    sg = lambda a: (lambda q: -a + 0.0 * q)
    teeth(pc, Y, [0], 50 * kk, sg(0.418), sg(0.355), 0.020, AR, "point", base=0.0125, tilt=0.002, ridge=0.003, nx=13, rim=0.0034, trim="trim2")
    for i, tip in enumerate((0.384, 0.355, 0.326, 0.297)):
        teeth(pc, Y, [-53 * kk, 0, 53 * kk], 26.5 * kk, sg(tip), sg(tip - 0.048), 0.005, AR, base=0.0145, tilt=0.0065, ridge=0.0030, nx=7, nt=5, back=True, rim=0.0030, trim="trim2" if i % 2 else "trim"); p, n, _ = Y(np.array([-68, 68, 14]) * kk, np.array([-tip + 0.014] * 3)); rivet(pc, p, n, AR, 0.0040)
    p, n, _ = Y(np.array([-36, 36, -16, 16]) * kk, np.array([-0.392, -0.392, -0.404, -0.404])); rivet(pc, p, n, AR, 0.0036)
    vv = lambda x: (0.440 - x) / 0.255
    for x, at in ((0.318, 0.16), (0.372, 0.22)):
        round_strap(pc, g, vv(x), 70, 290, AR, width=0.018, at=at)
    # elbow: domed cop with a star, on the back of the joint, and two flared riveted bands, open in the bend
    a, b = np.meshgrid(np.linspace(-1, 1, 19), np.linspace(-1, 1, 25), indexing="ij"); x0 = 0.442; ring = arm_tools(s)[2]; U = np.minimum(np.hypot(a, b), 1.0); ps = np.arctan2(b, a); st = 1 - np.abs(((ps / (np.pi / 4)) + 0.5) % 1.0 - 0.5) * 2
    Q = ring(x0 + 0.060 * a, 270 + 92 * b, 0.0125 + 0.024 * np.clip(1 - U ** 2.2, 0, 1) ); c = Cloth("elbow", Q, np.dstack([a, b]), "steel", np.broadcast_to(AR, Q.shape[:2] + (NB,)).copy())
    pl(pc, c, 0.0, 1.0, lambda t: 0.07 * (2 * t - 1) ** 2, lambda t: 1 - 0.07 * (2 * t - 1) ** 2, 0.0, AR, nv=25, nu=33, name="elbow", rim=0.0055); n = outward(c); at = lambda r, t, l: c.at((0.5 + 0.5 * r * np.cos(t)) * 18, (0.5 + 0.5 * r * np.sin(t)) * 24) + unit(c.at((0.5 + 0.5 * r * np.cos(t)) * 18, (0.5 + 0.5 * r * np.sin(t)) * 24, n)) * l
    for i in range(16):                                            # the star: sixteen flat facets round a raised middle
        t0, t1 = i * np.pi / 8, (i + 1) * np.pi / 8; r = lambda j: (0.86, 0.0006) if j % 2 == 0 else (0.40, 0.0014); tri = np.array([at(0.0, 0.0, 0.0125), at(r(i)[0], t0, r(i)[1]), at(r(i + 1)[0], t1, r(i + 1)[1])]); pc.add(tri, [(0, 1, 2)], np.array([[0, 0], [0.12, 0.02], [0.1, 0.1]]) + i * 0.137, "steel", AR, smooth=False, tag="star")
    for x0, x1, w, fl, nm in ((0.418, 0.388, AR, 0.005, "band_up"), (0.462, 0.494, FA, 0.005, "band_low")):
        c = limb_grid(nm, "arm", s, x0, x1, 0.0, "steel", nv=12, nu=80); pl(pc, c, lambda q: 0.10 - 0.10 * abs(2 * q - 1), 1.0, 166 / 360, 374 / 360, 0.0190 if w is AR else 0.0165, w, nv=9, nu=41, flare=fl, rim=0.0060, name=nm, studs=[(0.6, q) for q in (0.05, 0.27, 0.5, 0.73, 0.95)])
    # forearm: closed vambrace, a cut plate over its elbow end, two small buckles
    c = limb_grid("vambrace", "arm", s, 0.497, 0.650, lambda v, p: 0.0095 + 0.003 * (1 - v) ** 3, "steel", nv=16, nu=64); c.W = np.broadcast_to(FA, c.P.shape[:2] + (NB,)).copy(); c.N = outward(c); pc.trim = "trim2"; plate(pc, c, 0.0030, "plain", 0.0052); pc.trim = "trim"
    pl(pc, c, lambda q: 0.05, lambda q: 0.44 - 0.14 * abs(np.sin(2 * np.pi * q)) ** 2, -62 / 360, 62 / 360, 0.0030, FA, rim=0.0035, name="overplate", nu=25, studs=[(0.30, 0.10), (0.30, 0.90), (0.62, 0.32), (0.62, 0.68)], rs=0.0034)
    for v in (0.24, 0.80):
        round_strap(pc, c, v, 120, 240, FA, width=0.017, at=0.42)


# ================================================================ legs
_z = np.arange(0.14, 0.92, 0.04); _m = [body.V[(body.mask(["LeftUpLeg", "LeftLeg"]) > 0.5) & (np.abs(body.V[:, 2] - z) < 0.015)] for z in _z]; _cx, _cy = np.array([(v[:, 0].min() + v[:, 0].max()) / 2 for v in _m]), np.array([(v[:, 1].min() + v[:, 1].max()) / 2 for v in _m])


def limb_uv(V):
    """round the middle of each leg, seam inside"""
    a = np.arctan2(V[:, 1] - np.interp(V[:, 2], _z, _cy), np.interp(V[:, 2], _z, _cx) - np.abs(V[:, 0])); return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.5, V[:, 2]])


def two_legs(T, Z, x, w=0.060, share=1.0):
    """skirt weights that pass softly from one leg to the other across the middle"""
    k = (0.5 + 0.5 * np.sin(np.clip(x / w, -1, 1) * np.pi / 2) * share)[..., None]; return skirtW(T, Z, 1) * k + skirtW(T, Z, -1) * (1 - k)


def legs():
    pc = Piece("f_legs_plate_tier_4"); fit = run_extra(0.0060, 0.0050, 0.013)
    def loose(V, N):
        x = np.abs(V[:, 0]); cl = 0.0100 * np.exp(-((x - 0.020) / 0.034) ** 2 - ((V[:, 1] - 0.004) / 0.040) ** 2 - ((V[:, 2] - 0.885) / 0.042) ** 2); bk = sstep(-0.075, -0.030, V[:, 1]) * np.exp(-((V[:, 2] - 0.62) / 0.075) ** 2)
        return fit(V, N) * sstep(0.44, 0.52, V[:, 2]) + cl + 0.0042 * bk * (1 + np.sin(V[:, 2] * 150 + 2.4 * np.sin(9 * x) + 14 * V[:, 1]))
    skin_layer(pc, "browncloth", lambda V: (V[:, 2] > 0.10) & (V[:, 2] < 1.21) & (body.arm_w < 0.05), [((0, 0, 1.184), (0, 0, 1)), ((0, 0, 0.150), (0, 0, -1))], lift=0.0060, smooth=5, extra=loose, uv=limb_uv, period=0.5, tag="trousers")
    q = np.arange(72) * 5.0; z = 0 * q + 1.152; pc.ribbon(pol(q, z, hipR(q, z) + 0.0092), radial(q), hipW(q, z), 0.030, 0.0040, "plain", "leather", closed=True, flat=True, tag="waistband"); tr = copy.copy(pc); tr.v, tr.f = list(pc.v), list(pc.f)
    for s in (1, -1):
        U, L = B1(s, "UpLeg"), B1(s, "Leg"); g = limb_grid("thigh", "leg", s, 0.500, 0.860, 0.0, "steel", nv=42, nu=80); v = lambda z: (z - 0.500) / 0.360; pk = lambda q: (1 - abs(2 * q - 1)) ** 1.1
        pl(pc, g, lambda q: v(0.682), lambda q: v(0.800) + 0.05 * pk(q), -74 / 360, 104 / 360, 0.0120, U, over=[tr], nv=15, nu=31, ridge=0.0050, name="thigh", studs=[(0.25, 0.04), (0.25, 0.96)])
        for i, (z0, z1) in enumerate(((0.640, 0.704), (0.612, 0.664))):
            pl(pc, g, v(z0), lambda q, z1=z1: v(z1) + 0.045 * pk(q), -80 / 360, 100 / 360, 0.0165 + 0.0035 * i, U, over=[tr], nv=9, nu=31, ridge=0.0060, name="lame", studs=[(0.6, 0.04), (0.6, 0.96)])
        # knee: a keeled cop coming down to a point, facets as raised lines, a tall two-pointed wing outside
        o = pl(pc, g, lambda q: v(0.566) - 0.105 * pk(q), lambda q: v(0.636) + 0.050 * pk(q), lambda t: (6 - 88 * (1 - 0.18 * (2 * t - 1) ** 2)) / 360, lambda t: (6 + 88 * (1 - 0.18 * (2 * t - 1) ** 2)) / 360, 0.0235, U, nv=17, nu=31, ridge=0.0120, bulge=0.0170, rim=0.0060, name="knee", studs=[(0.62, 0.05), (0.62, 0.95), (0.30, 0.06), (0.30, 0.94)])
        a, b = o.P.shape[:2]
        for pts in (((0.62, 0.10), (0.46, 0.24), (0.58, 0.36), (0.40, 0.50)), ((0.62, 0.90), (0.46, 0.76), (0.58, 0.64), (0.40, 0.50)), ((0.98, 0.30), (0.72, 0.40)), ((0.98, 0.70), (0.72, 0.60))):
            t = np.array(pts); x = np.linspace(0, len(t) - 1, 14); fv, fu = np.interp(x, np.arange(len(t)), t[:, 0]) * (a - 1), np.interp(x, np.arange(len(t)), t[:, 1]) * (b - 1); pc.trim = "trim"; pc.ribbon(o.at(fv, fu), o.at(fv, fu, o.N), U, 0.0026, 0.0018, "plain", seg=5, tag="facet", taper=[0.3, 1, 1, 0.3])
        n_, m = g.P.shape[:2]; p, nn = g.at(v(0.603) * (n_ - 1), 86 / 360 * m), unit(g.at(v(0.603) * (n_ - 1), 86 / 360 * m, outward(g))); f = np.cross(nn, UP); f = unit(f * np.sign(f[1]) * [1, 1, 0]); A_, B_ = np.meshgrid(np.linspace(-1, 1, 21), np.linspace(0, 1, 11), indexing="ij")
        Q = p + nn * 0.0290 + UP * (A_ * 0.092)[..., None] + f * (B_ * 0.056 - 0.020)[..., None] + nn * (0.010 * B_ - 0.012 * A_ ** 2 * (1 - 0.6 * B_))[..., None]; w_ = Cloth("wing", Q, np.dstack([A_, B_]), "steel", np.broadcast_to(U, Q.shape[:2] + (NB,)).copy())
        pl(pc, w_, lambda q: 0.5 - (0.24 + 0.26 * q), lambda q: 0.5 + (0.24 + 0.26 * q), 0.0, lambda t: 1 - 0.45 * (1 - abs(2 * t - 1)), 0.0, U, nv=17, nu=11, rim=0.0052, name="wing", studs=[(0.5, 0.22)])
        # two plates below the knee, going with the shin
        h = limb_grid("shin", "leg", s, 0.395, 0.580, 0.0, "steel", nv=26, nu=80); vh = lambda z: (z - 0.395) / 0.185
        pl(pc, h, lambda q: vh(0.468) - 0.36 * pk(q), lambda q: vh(0.545), -86 / 360, 92 / 360, 0.0225, L, over=[tr], nv=15, nu=31, ridge=0.0095, tilt=0.0040, rim=0.0045, name="below_knee", studs=[(0.62, 0.05), (0.62, 0.95)])
        pl(pc, h, lambda q: vh(0.512) - 0.16 * pk(q), 1.0, -84 / 360, 92 / 360, 0.0255, L, over=[tr], nv=11, nu=31, ridge=0.0090, tilt=0.0035, rim=0.0045, name="under_cop")
        for z in (0.728, 0.632):
            round_strap(pc, g, v(z), 98, 292, U, width=0.024, at=0.14, thick=0.0045, stud=(0.03,))
    # ragged skirt over the thigh plates, split in front
    rng = np.random.default_rng(58); nv, nu = 40, 230; x = np.linspace(0, 1, nu); hem = 0.768 + 0.020 * gaussian_filter1d(rng.standard_normal(nu), 7) / 0.2 * 0.35
    for c, dd in ((0.09, 0.05), (0.21, 0.035), (0.33, 0.06), (0.46, 0.03), (0.60, 0.05), (0.72, 0.04), (0.86, 0.055)):
        hem = np.maximum(hem, 0.768 + dd * np.clip(1 - np.abs(x - c) / 0.010, 0, 1))
    V, X = np.meshgrid(np.linspace(0, 1, nv), x, indexing="ij"); Z = hem[None] + (1.138 - hem[None]) * V; e = np.interp(Z, [0.70, 1.05], [15.0, 1.5]); T = e + (360 - 2 * e) * X; f = fold_amp(Z) * 1.3 * (1 + fold(T, Z)) * (1 - 0.5 * FRONT(T))
    P = pol(T, Z, skirtR(T, Z) + 0.0035 * sstep(1.13, 1.05, Z) + f); P = settle(P, radial(T), [pc], 0.0070, 1.8, 0.07); W = np.where(np.cos(rad(T))[..., None] < 0, two_legs(T, Z, P[..., 0]), skirtW(T, Z, 1) * (np.sin(rad(T)) > 0)[..., None] + skirtW(T, Z, -1) * (np.sin(rad(T)) <= 0)[..., None])
    c = Cloth("skirt", P, np.dstack([X, (Z - 0.64) / 0.52]), "ragskirt", W); pc.cloth(c); ragged_hem(pc, c, "hem", 0.060, 0.0060, 0.050, 8); n = radial(T)
    for j in (0, -1):
        pc.ribbon(P[:, j] + n[:, j] * 0.001, n[:, j], c.W[:, j], 0.007, 0.0030, "plain", "ragskirt", flat=True, tag="skirt_edge")
    pc.ribbon(P[-1], n[-1], c.W[-1], 0.016, 0.0045, "plain", "leather", flat=True, tag="skirt_band"); DONE["legs"] = pc; return pc


# ================================================================ waist
def outside(pcs, step=4.0):
    """radius(theta, z) of the outermost clothes round the hips"""
    zs = np.arange(0.70, 1.261, 0.02); th = np.arange(-180, 180, step); R = np.zeros((len(zs), len(th))); D = -radial(th)
    for i, z in enumerate(zs):
        for j, t in enumerate(th):
            o = np.array([0, float(cy(z)), z]) - D[j] * 0.40; h = [r[3] for r in (tree(p).ray_cast(Vector(o), Vector(D[j]), 0.40) for p in pcs if p) if r[0] is not None]; R[i, j] = max([0.40 - min(h)] if h else [0]); R[i, j] = max(R[i, j], float(hipR(t, z)) + 0.004)
    p = np.pad(R, ((0, 0), (8, 8)), mode="wrap"); R = np.maximum(gaussian_filter(p, (1.2, 1.5), mode="nearest")[:, 8:-8], R); return ring_interp(gaussian_filter(np.pad(R, ((0, 0), (8, 8)), mode="wrap"), (0.7, 0.8), mode="nearest")[:, 8:-8], zs, th)


def waist():
    pc = Piece("f_waist_plate_tier_4"); under = [DONE.get("legs"), DONE.get("chest")]; RS = outside(under); hips = lambda T, Z: hipW(T, np.clip(Z, WZ[0], WZ[-1]))
    def grid(t0, t1, zs, lift, flare=0.0, nu=48, plumb=0.7):
        T, Z = np.meshgrid(np.linspace(t0, t1, nu), zs, indexing="xy"); r = RS(T, Z); r = r * (1 - plumb) + np.maximum.accumulate(r[::-1], 0)[::-1] * plumb; r = np.maximum(gaussian_filter(np.maximum(r, RS(T, Z)), (2, 2), mode="nearest"), RS(T, Z)); return Cloth("hang", pol(T, Z, r + lift + flare * (zs[-1] - Z)), np.dstack([T, Z]), "steel", hips(T, Z))
    # fauld: two scalloped plates in front, arched over the hanging panel, two behind with a deep middle point
    zs = np.linspace(1.030, 1.190, 24); F_ = grid(-96, 96, zs, 0.0050); K_ = grid(84, 276, zs, 0.0050); Yf, Yb = Lay(F_, 23.5, zs, 0.30), Lay(K_, 23.5, zs, 0.30); w = 0.058; e = Yf.c.P; half = 0.5 * np.linalg.norm(np.diff(F_.P[12], axis=0), axis=1).sum(); hb = 0.5 * np.linalg.norm(np.diff(K_.P[12], axis=0), axis=1).sum(); m1, m2 = half / 7, hb / 7
    teeth(pc, Yf, [k * 2 * m1 for k in range(-3, 4)], m1, lambda s: 1.050 + 0.032 * np.exp(-(s / 0.050) ** 4), lambda s: 1.152 + 0 * s, 0.006, HIPS, base=0.0010, tilt=0.0050, ridge=0.0015, back=True, rim=0.0042, trim="trim2", nx=9)
    teeth(pc, Yf, [k * 2 * m1 for k in range(-3, 4)], m1, lambda s: 1.108 + 0.10 * np.minimum(np.abs(s), 0.10), lambda s: 1.186 + 0 * s, 0.018, HIPS, base=0.0040, tilt=0.0050, ridge=0.0040, back=True, rim=0.0034)
    teeth(pc, Yb, [k * 2 * m2 for k in range(-3, 4)], m2, lambda s: 1.036 + 0.20 * np.minimum(np.abs(s), 0.12), lambda s: 1.122 + 0 * s, 0.016, HIPS, base=0.0010, tilt=0.0060, ridge=0.0050, back=True, rim=0.0042, trim="trim2")
    teeth(pc, Yb, [k * 2 * m2 for k in range(-3, 4)], m2, lambda s: 1.092 + 0.14 * np.minimum(np.abs(s), 0.12), lambda s: 1.186 + 0 * s, 0.018, HIPS, base=0.0045, tilt=0.0055, ridge=0.0045, back=True, rim=0.0034)
    for Y, q, zz in ((Yf, np.array([-0.085, -0.055, 0.055, 0.085]), 1.082), (Yf, np.array([-0.10, -0.045, 0.045, 0.10]), 1.142), (Yb, np.array([-0.13, -0.05, 0.05, 0.13]), 1.080), (Yb, np.array([-0.12, 0.12]), 1.128)):
        p, n, _ = Y(q, 0 * q + zz); rivet(pc, p, n, HIPS, 0.0042)
    done = copy.copy(pc); done.v, done.f = list(pc.v), list(pc.f)
    # hanging panels of rough scales, front and back, giving way to both legs
    for t0, half_, top, tips, cs, hw, sl in ((0, 34, 1.112, (1.000, 0.946, 0.892, 0.836, 0.772), [-0.042, 0, 0.042], 0.021, 0.55), (180, 44, 1.085, (0.985, 0.925, 0.862, 0.796), [-0.076, -0.038, 0, 0.038, 0.076], 0.019, 0.62)):
        zs = np.linspace(0.755, top, 34); g = grid(t0 - half_, t0 + half_, zs, 0.0035, 0.02, plumb=1.0); Y = Lay(g, 23.5, zs, 0.13); wf = lambda P: two_legs(np.degrees(np.arctan2(P[..., 0], -(P[..., 1] - cy(P[..., 2])))), P[..., 2], P[..., 0], 0.075, 0.85)
        for i, tip in reversed(list(enumerate(tips))):
            n_ = len(cs) if i or t0 else len(cs); teeth(pc, Y, cs[:n_], hw, lambda s: tip + sl * np.abs(s), lambda s: np.minimum(tip + 0.108 + sl * np.abs(s), top), 0.018, wf, base=0.0012, tilt=0.0075, ridge=0.0055, mat="dscaleb", back=True, rim=0.0030, nt=6)
    # tassets: four lames in front of each thigh, four round its side
    for s in (1, -1):
        zs = np.linspace(0.780, 1.085, 32); TW = []
        for t0, t1, tips, nt_, sl, lf in ((66, 152, (0.998, 0.938, 0.878, 0.820), 4, 0.02, 0.0050), (19, 72, (0.995, 0.932, 0.868, 0.806), 2, -0.13, 0.0095)):
            g = grid(s * t0, s * t1, zs, lf, 0.018, plumb=1.0); g.P = settle(g.P, unit(g.P * [1, 1, 0] - np.stack([0 * g.P[..., 0], cy(g.P[..., 2]), 0 * g.P[..., 0]], -1)), [done], 0.0040, 1.5, 0.04); Y = Lay(g, 23.5, zs, 0.16); hw = 0.5 * np.linalg.norm(np.diff(g.P[16], axis=0), axis=1).sum() / nt_; cs = [(2 * i + 1 - nt_) * hw for i in range(nt_)]
            for i, tip in reversed(list(enumerate(tips))):
                W = skirtW(np.array([s * (t0 + t1) / 2]), np.array([max(tip + 0.02, 0.86)]), s)[0]; TW.append(W); teeth(pc, Y, cs, hw, lambda q: tip + sl * q, lambda q: min(tip + 0.095, 1.083) + 0 * q, 0.022, W, base=0.0010, tilt=0.0080, ridge=0.0055, back=True, rim=0.0034, nt=6)
                q = np.array([-(nt_ * hw) + 0.012] if nt_ == 2 else [(nt_ * hw) - 0.012]); p, n, _ = Y(q, q * 0 + tip + 0.034); rivet(pc, p, n, W, 0.0042)
        for t in (34, 60, 92):                                     # buckled straps from the fauld
            z = np.linspace(1.112, 0.972, 16); a = np.full(16, float(s * t)); k = sstep(1.075, 1.045, z)[:, None]; W = HIPS * (1 - k) + TW[-1] * k; lstrap(pc, pol(a, z, RS(a, z) + 0.02), radial(a), W, 0.021, 0.0045, at=0.46, on=[pc], tip=True, stud=(0.10,), holes=(0.75,), far=0.06)
    # belt: brown leather, steel rivets, dark iron buckle; the end is pulled under the belt and hangs
    zb = 1.176; q = np.arange(120) * 3.0; r = np.max([RS(q, 0 * q + zb + d) for d in (-0.018, 0, 0.018)], 0); r = np.maximum(r, np.hypot(*(lambda P: (P[:, 0], P[:, 1] - cy(zb)))(drop(pol(q, 0 * q + zb, r), radial(q), [pc], 0, 0)).T) if False else r); h = height(pol(q, 0 * q + zb, r), radial(q), [pc], 0.04, 0.03); r = r + np.maximum(np.where(h > -5, h, 0), 0); r = np.maximum(gaussian_filter1d(r, 2.5, mode="wrap"), r) + 0.0040
    rb = lambda t: np.interp(np.asarray(t, float) % 360, np.append(q, 360), np.append(r, r[0])); pc.ribbon(pol(q, 0 * q + zb, r), radial(q), hips(q, 0 * q + zb), 0.042, 0.0055, "plain", "leather", seg=10, closed=True, flat=True, tag="belt"); pc.trim = "trim2"
    for t in list(range(30, 338, 22)):
        p = pol(np.array([t]), np.array([zb]), rb([t]) + 0.0028)[0]; pc.bead(p, radial(np.array([t]))[0], 0.0052, 0.0034, hips(np.array([t]), np.array([zb]))[0], "plain", seg=10, rows=4, tag="stud")
    t = np.linspace(-8, 26, 14); z = zb - 0.0 - 0.020 * sstep(4, 26, t); O = radial(t); P = pol(t, z, rb(t) + 0.0065); lstrap(pc, P, O, hips(t, z), 0.038, 0.0050, tip=False, holes=(0.45, 0.62), metal="trim2")
    p = pol(np.array([-7.0]), np.array([zb]), rb([-7]) + 0.0060)[0]; pc.trim = "trim2"; buckle(pc, p, radial(np.array([-7.0]))[0], np.array([1.0, 0, 0]), hips(np.array([-7.0]), np.array([zb]))[0], 0.047); pc.trim = "trim"
    z = np.linspace(zb + 0.024, 0.872, 34); t = np.full(34, 14.0); P = pol(t, z, np.maximum(RS(t, z), rb(14) - 0.02)); O = radial(t); hh = height(P, O, [pc], 0.06, 0.05); rr = np.where(hh > -5, hh, 0.0); rr = np.maximum(gaussian_filter1d(rr, 1.0, mode="nearest"), rr) + 0.0040; P = P + O * rr[:, None]; k = sstep(1.12, 1.02, z)[:, None]; W = hips(t, z) * (1 - k) + two_legs(t, z, P[:, 0], 0.075, 0.85) * k
    q_, o_, w_ = lstrap(pc, P, O, W, 0.036, 0.0050, tip=True, holes=(0.30, 0.44, 0.58, 0.72), metal="trim2"); pc.trim = "trim2"; pc.ribbon(q_[-5:] + o_[-5:] * 0.0007, o_[-5:], w_[-5:], 0.0375, 0.0058, "plain", flat=True, tag="tip", taper=[1, 1, 0.92, 0.35]); pc.trim = "trim"; return pc


# ================================================================ hands
def finger_plate(pc, s, name, k, lift, H):
    n = SIDE[s] + "Hand" + name; bn = body.rig.data.bones[B.PRE + n + str(k)]; h, t = B.turn(B.FORWARD, [np.array(body.rig.matrix_world @ x) for x in (bn.head_local, bn.tail_local)]); a = unit(t - h); u = unit(UP - (UP @ a) * a); c = np.cross(a, u); v = np.linspace(0.92 if k < 3 else 0.80, -0.14, 5); an = rad(np.linspace(-78, 78, 9)); G = np.full((5, 9), np.nan)
    for i in range(5):
        for j in range(9):
            d = u * np.cos(an[j]) + c * np.sin(an[j]); o = h + (t - h) * v[i]; x = body.ray(H, o + d * 0.03, -d, 0.03); G[i, j] = np.nan if x is None else (x - o) @ d
    G = np.where(np.isfinite(G), G, np.nanmedian(G) if np.isfinite(G).any() else 0.009); G = np.maximum(gaussian_filter(G, 0.8, mode="nearest"), G) + lift + 0.0014 * np.linspace(1, 0, 5)[:, None] + 0.0012 * (1 - np.abs(an) / 1.4)
    P = (h + (t - h) * v[:, None])[:, None] + (u * np.cos(an)[:, None] + c * np.sin(an)[:, None])[None] * G[..., None]; o = Cloth(name, P, np.dstack([np.broadcast_to(an * 0.012, (5, 9)), np.broadcast_to(v[:, None] * 0.03, (5, 9))]) * tile("steel"), "steel", np.broadcast_to(bone(**{n + str(k): 1.0}), (5, 9, NB)).copy()); o.N = outward(o); plate(pc, o, 0.0018)
    pc.ribbon(P[0] - o.N[0] * 0.0006, o.N[0], o.W[0], 0.0022, 0.0020, "plain", seg=5, tag="finger_rim")


def hands(s):
    pc = Piece("f_hands_plate_tier_4." + ("L" if s > 0 else "R")); FA, HN = B1(s, "ForeArm"), B1(s, "Hand")
    skin_layer(pc, "leather", lambda V: (V[:, 0] * s > 0.55) & (V[:, 2] > 1.30), [((s * 0.625, 0, 0), (-s, 0, 0))], lift=0.0026, smooth=1, tag="glove")
    # closed cuff over the wrist, buckled underneath
    c = limb_grid("cuff", "arm", s, 0.704, 0.565, lambda v, p: np.interp(v, [0, 0.35, 1], [0.0085, 0.0150, 0.0195]), "steel", nv=18, nu=64); c.W = np.broadcast_to(FA, c.P.shape[:2] + (NB,)).copy(); c.N = outward(c); pc.trim = "trim2"; plate(pc, c, 0.0030, "plain", 0.0050); pc.trim = "trim"
    for v in (0.34, 0.76):
        round_strap(pc, c, v, 62, 298, FA, width=0.020, at=0.20, stud=(0.05, 0.95))
    # spiky lames down the back of the forearm: points toward the elbow, each standing over the next
    k = 0.00095; xs = np.linspace(0.720, 0.510, 30); g = limb_grid("spine", "arm", s, 0.720, 0.510, 0.0215, "steel", nv=30, nu=80); Y = Lay(g, 0, xs, 100 * k, polar=k)
    for i, (tip, w_) in enumerate(((0.528, 52), (0.560, 50), (0.592, 47), (0.624, 44), (0.655, 42))):
        cs = np.array([-w_ * 0.72, 0, w_ * 0.72]) * k; teeth(pc, Y, cs, [(w_ * 0.36 * k, w_ * 0.36 * k)] * 3, lambda q: tip + 0.35 * np.abs(q), lambda q: tip + 0.062 + 0 * q, 0.015, FA, base=0.0005, tilt=0.0060, ridge=0.0050, curl=0.016 - 0.002 * i, back=True, rim=0.0030, nt=7, trim="trim2" if i % 2 else "trim")
        p, n, _ = Y(np.array([-1, 1]) * w_ * 0.80 * k, np.full(2, tip + 0.040)); rivet(pc, p, n, FA, 0.0036)
    # back of the hand
    m = body._sub(body.mask([SIDE[s] + "Hand" + x for x in ("", "Index1", "Middle1", "Ring1", "Pinky1")]) > 0.45); X = np.linspace(0.836, 0.692, 22); O = np.linspace(-0.043, 0.043, 19); yc = np.interp(X, [0.69, 0.76, 0.83], [-0.058, -0.066, -0.066]); H = np.full((22, 19), np.nan)
    for i in range(22):
        for j in range(19):
            r = m.ray_cast(Vector((s * X[i], yc[i] + O[j], 1.62)), Vector(DOWN), 0.25); H[i, j] = np.nan if r[0] is None else r[0].z
    zt = np.max(np.where(np.isfinite(H), H, -9), 1); ok = zt > 0; zt = np.interp(np.arange(22), np.arange(22)[ok], zt[ok])[:, None]; H = np.maximum(np.where(np.isfinite(H), H, -9), zt - 0.022 * (np.abs(O) / 0.043) ** 3 - 0.004); H = np.maximum(gaussian_filter(H, (1.5, 1.2), mode="nearest"), H - 0.001) + 0.0045; P = np.stack([np.broadcast_to(s * X[:, None], H.shape), yc[:, None] + O[None] * 1.03, H], -1); c = Cloth("hand", P, np.dstack([H, H]), "steel", np.broadcast_to(HN, H.shape + (NB,)).copy()); Y = Lay(c, 9, -X, 0.05)
    for tip, up, cs, hw, dp, cu in ((0.826, 0.770, (-0.0315, -0.0105, 0.0105, 0.0315), 0.0105, 0.010, 0.004), (0.792, 0.735, (-0.026, 0, 0.026), 0.013, 0.007, 0.002), (0.760, 0.705, (-0.025, 0, 0.025), 0.0125, 0.007, 0.002), (0.730, 0.697, (-0.018, 0, 0.018), 0.0090, 0.006, 0.0)):
        teeth(pc, Y, cs, hw, -tip, -up, dp, HN, base=0.0005, tilt=0.0040, ridge=0.0026, curl=cu, back=True, rim=0.0026, nt=5, nx=7, trim="trim2" if tip in (0.792, 0.730) else "trim")
        p, n, _ = Y(np.array([-0.026, 0.026]) if tip > 0.8 else np.array([-0.027, 0.027]) * (0.70 if tip == 0.730 else 1), np.full(2, -tip + 0.018)); rivet(pc, p, n, HN, 0.0032)
    pc.trim = "trim2"; F = body._sub(body.mask([SIDE[s] + "Hand" + f + str(i) for f in ("Index", "Middle", "Ring", "Pinky") for i in (1, 2, 3)]) > 0.45); TH_ = body._sub(body.mask([SIDE[s] + "HandThumb" + str(i) for i in (1, 2, 3)]) > 0.45)
    for f in ("Index", "Middle", "Ring", "Pinky"):
        sub = body._sub(body.mask([SIDE[s] + "Hand" + f + str(i) for i in (1, 2, 3)]) > 0.45)
        for k_ in (3, 2, 1):
            finger_plate(pc, s, f, k_, 0.0046 + 0.0006 * (3 - k_), sub)
    for k_ in (3, 2, 1):
        finger_plate(pc, s, "Thumb", k_, 0.0050 + 0.0006 * (3 - k_), TH_)
    pc.trim = "trim"; return pc


# ================================================================ feet
def feet(s):
    pc = Piece("f_feet_plate_tier_4." + ("L" if s > 0 else "R")); L = B1(s, "Leg"); boot(pc, s, 0.17, "leather2", "leather2")
    for v in pc.v:
        v[:, 2] = np.where(v[:, 2] < 0.003, -0.005, v[:, 2])
    pc.trim = "trim2"; sabaton(pc, s, n=5, lift=0.0112, ridge=0.0085, toe=0.40); greave(pc, s, 0.112, 0.500, lift=0.0125, ridge=0.007, flare=0.015, lip=0.006, closed=True, span=214, tip=0.02, rim=0.0062); pc.trim = "trim"
    z = np.linspace(0.13, 0.50, 40); g = limb_grid("scales", "leg", s, 0.13, 0.50, 0.0125, "steel", nv=40, nu=80); a, b = g.P.shape[:2]; n = outward(g); g.P = settle(g.P, n, [pc], 0.0002, (1.2, 1.5), 0.03, True); k = 0.0011
    if a != 40:
        z = np.linspace(0.13, 0.50, a)
    for u0, top in ((0, 0.376), (b / 2, 0.405)):
        Y = Lay(g, u0, z, 100 * k, polar=k)
        for r in range(14):
            lo = 0.165 + 0.0240 * r
            if lo > top:
                break
            cs = [j * 26 for j in range(-2, 3) if (j - r) % 2 == 0 and abs(j) < (3 if 0.20 < lo < 0.40 else 2)]; teeth(pc, Y, np.array(cs) * k, 26 * k, lo, lo + 0.060, 0.030, L, "point", base=0.0004, tilt=0.0065, ridge=0.0045, nx=7, nt=5, rim=0.0024)
        teeth(pc, Y, [0], 74 * k, 0.404 if u0 == 0 else top + 0.022, 0.482, 0.045, L, "point", base=0.0012 if u0 == 0 else 0.0022, tilt=0.0030 if u0 == 0 else 0.0070, ridge=0.0030 if u0 == 0 else 0.0050, nx=13, rim=0.0030)
    for zz in (0.405, 0.185):
        for m, at in ((268, 0.45),):
            round_strap(pc, g, (zz - 0.13) / 0.37, m - 24, m + 24, L, width=0.019, at=at, stud=(0.06, 0.94))
    p, o = np.array([g.at((zz - 0.13) / 0.37 * (a - 1), m / 360 * b) for zz in (0.155,) for m in (70, -70, 110, -110)]), np.array([g.at((zz - 0.13) / 0.37 * (a - 1), m / 360 * b, n) for zz in (0.155,) for m in (70, -70, 110, -110)]); rivet(pc, p, o, L, 0.0040); return pc


# ================================================================ head
def off_skin(c, m):
    """nowhere nearer the skin than m (ears), softly"""
    d, _n, _ = B.signed(body.bvh, c.P.reshape(-1, 3), 0.03); e = np.maximum(m - d, 0).reshape(c.P.shape[:2]); md = ("nearest", "wrap"); e = np.maximum(gaussian_filter(e, 3.5, mode=md), e); e = np.maximum(gaussian_filter(e, 2.0, mode=md), 0.8 * e); c.P = c.P + unit(outward(c)) * e[..., None]; return c


def chin_in(c, k):
    """draw the chin of the face plate back under the nose"""
    f = np.clip(-(c.P[..., 1] - HEAD_Y) / 0.10, 0, 1) ** 1.5; c.P[..., 1] += k * sstep(1.735, 1.605, c.P[..., 2]) * f; return c


def head():
    pc = Piece("f_head_plate_tier_4"); HAX["side"] = 0.0950; shp = {"top": 0.013, "pinch": 0.012}
    sk = helm_grid("skull", per([0, 52, 66, 86, 112, 180], [1.792, 1.792, 1.755, 1.672, 1.655, 1.655]), 0.0050, tail=0.012, nv=64, nu=132, **shp); off_skin(sk, 0.0080); pc.trim = "trim2"; dome(pc, sk, 0.0025, "plain", 0.0050, ringed=True)
    k = chin_in(helm_grid("liner", 1.602, 0.0030, nv=40, nu=96, **shp), 0.020); armor_plate(pc, k, k.v(0, 1.634), k.v(0, 1.845), 0.5 - 84 / 360, 0.5 + 84 / 360, 0.0, "blackcut", 0.0015, weights=HD, rim=0, nv=25, nu=41, name="liner")
    skin_layer(pc, "browncloth", lambda V: (V[:, 2] > 1.58) & (V[:, 2] < 1.76) & (np.abs(V[:, 0]) < 0.13), [((0, 0, 1.612), (0, 0, -1)), ((0, 0, 1.725), (0, 0, 1))], lift=0.0032, smooth=2, tag="coif")      # padded coif: no bare throat when the head turns
    # crown: a fan of ridges running up from the brow and over, standing free of the skull as a spiked crest
    C = np.array([0, HEAD_Y, 1.715]); be = np.linspace(-47, 47, 95); sub = Piece("sub"); dome(sub, sk, 0.0025, None, ringed=True); rid = np.array([-37, -20, 0, 20, 37]); bd = np.array([-47, -28.5, -10, 10, 28.5, 47]); spk = np.array([0.030, 0.042, 0.068, 0.042, 0.030])
    zb = lambda x: 1.788 - 0.020 * np.clip(1 - np.abs(x) / 0.045, 0, 1) ** 1.2; nr = 30; G = np.zeros((nr, len(be), 3)); D = np.zeros_like(G); al = np.linspace(8, 104, 97)
    for j, b in enumerate(be):
        d = np.column_stack([np.sin(rad(al)) * np.sin(rad(b)), -np.cos(rad(al)), np.sin(rad(al)) * np.cos(rad(b))]); q = C + d * 0.10; h = height(q, d, [sub], 0.10, 0.06); ok = h > -5; h = np.interp(al, al[ok], h[ok]); q = q + d * h[:, None]; g = q[:, 2] - zb(q[:, 0]); i = int(np.argmax(g > 0)); a0 = al[i] - (g[i] / max(g[i] - g[i - 1], 1e-6) if i else 0); a = a0 + (102 - a0) * np.linspace(0, 1, nr); G[:, j] = np.column_stack([np.interp(a, al, q[:, m]) for m in range(3)]); D[:, j] = np.column_stack([np.interp(a, al, d[:, m]) for m in range(3)])
    ix = np.clip(np.searchsorted(bd, be, side="right") - 1, 0, 4); xx = np.where(be < rid[ix], (rid[ix] - be) / (rid[ix] - bd[ix]), (be - rid[ix]) / (bd[ix + 1] - rid[ix])); val = np.interp(be, bd, [0.006, 0.014, 0.022, 0.022, 0.014, 0.006]); E = val + (np.interp(be, rid, spk) - val) * (1 - xx) ** 1.35; g = np.linspace(0, 1, nr)[:, None]; lift = 0.0050 + (0.0035 * (1 - xx) * np.clip(g * 6, 0, 1)) + E * sstep(0.25, 1.05, g) ** 1.5
    n0 = unit(D * 0.5 + unit(np.stack([G[..., 0], (G[..., 1] - HEAD_Y), G[..., 2] - 1.79], -1)) * 0.5); fan = G + n0 * lift[..., None] + np.array([0, 0.30, 0]) * (np.interp(be, rid, spk) * (1 - xx) ** 2 * sstep(0.6, 1.0, g))[..., None]
    c = Cloth("fan", fan, np.dstack([np.broadcast_to(be * 0.0032, fan.shape[:2]), np.broadcast_to(g * 0.18, fan.shape[:2])]) * tile("steel"), "steel", np.broadcast_to(HD, fan.shape[:2] + (NB,)).copy()); c.N = outward(c); pc.cloth(c); kb = 0.0030; Y = Lay(c, 47, g[:, 0], 47 * kb, polar=kb / 1.0 * 1.0)
    hs = [((rid[i] - bd[i]) * kb, (bd[i + 1] - rid[i]) * kb) for i in range(5)]
    for lo, hi in ((0.55, 0.995), (0.29, 0.70), (0.045, 0.42)):    # overlapping scales between the ridges, points toward the brow
        teeth(pc, Y, rid * kb, hs, lo, hi, 0.13, HD, base=0.0010 if lo > 0.5 else 0.0008, tilt=0.0035, ridge=0.0022, nx=9, nt=7, rim=0.0024)
    top = fan[-1]; hb = []                                         # the back of the crest slopes down to the skull
    for p, b in zip(top, be):
        d = np.array([np.sin(rad(b)) * np.sin(rad(136)), -np.cos(rad(136)), np.sin(rad(136)) * np.cos(rad(b))]); q = C + d * 0.10; h = height(q[None], d[None], [sub], 0.10, 0.08)[0]; hb.append(q + d * (h + 0.003 if h > -5 else 0.02))
    hb = np.array(hb); t = np.linspace(0, 1, 7)[:, None, None]; bk = top[None] * (1 - t) + hb[None] * t; bk = bk - np.array([0, 0, 0.010]) * np.sin(np.pi * t); U, nm = np.dstack([np.broadcast_to(be * 0.0032, bk.shape[:2]), np.broadcast_to(t[..., 0] * 0.12, bk.shape[:2])]) * tile("steel"), None; pc.cloth(Cloth("crest_back", bk, U, "steel", np.broadcast_to(HD, bk.shape[:2] + (NB,)).copy()))
    pc.trim = "trim"; pc.ribbon(top, unit(top - C), HD, 0.0046, 0.0042, "plain", seg=6, tag="crown_edge")
    for r_ in rid:
        j = int(np.argmin(np.abs(be - r_))); pc.ribbon(np.vstack([fan[2:, j] + c.N[2:, j] * 0.0030, bk[1:6, j] + UP * 0.0008]), np.vstack([c.N[2:, j], np.broadcast_to([0, 0.5, 0.85], (5, 3))]), HD, 0.0042, 0.0036, "plain", seg=5, tag="ridge", taper=[0.6, 1, 1, 1, 1, 0.5])
    pc.trim = "trim2"; bq, bn = resample(np.column_stack([gaussian_filter1d(fan[0][:, m], 1.0, mode="nearest") for m in range(3)]) + c.N[0] * 0.001, 44, c.N[0]); pc.ribbon(bq, bn, HD, 0.0060, 0.0050, "plain", seg=6, tag="brow"); pc.trim = "trim"; j = [int(np.argmin(np.abs(be - x))) for x in (-40, -28, -9, 9, 28, 40)]; rivet(pc, fan[2, j], c.N[2, j], HD, 0.0036)
    # back of the skull: rows of scales, then the flared neck guard
    nh = sk.P.shape[1]; g2 = helm_grid("back", 1.640, 0.0062, tail=0.012, nv=64, nu=132, **shp); off_skin(g2, 0.0095); nb = outward(g2); g2.P = settle(g2.P, nb, [sub], 0.0012, 1.2, 0.03, True); kd = 0.0018; Y = Lay(g2, 0, g2.P[:, 0, 2], 112 * kd, polar=kd)
    ng = helm_grid("guard", 1.632, 0.0070, tail=0.034, nv=64, nu=132, **shp); off_skin(ng, 0.0100); a = 100
    pl(pc, ng, lambda q: 0.0 + ng.v(180, 1.638) * (1 - (1 - abs(2 * q - 1)) ** 3), ng.v(180, 1.722), a / 360 - 0.5, (360 - a) / 360 - 0.5, 0.0, HD, nv=13, nu=41, name="guard", rim=0.0068, ridge=0.0030)
    for i, z in enumerate((1.690, 1.732, 1.774, 1.816, 1.856)):
        teeth(pc, Y, np.arange(-3 + (z > 1.80) + (z > 1.84), 4 - (z > 1.80) - (z > 1.84)) * 29 * kd, 14.5 * kd, z, z + 0.058 if z < 1.85 else 1.893, 0.016, HD, base=0.0010 + (0.0035 if i == 0 else 0), tilt=0.0060, ridge=0.0045, nx=9, nt=5, rim=0.0030)
    # visor: smooth keel, V lames down the middle, claw cuts
    h2 = 108; t2 = lambda q: (2 * q - 1) * h2; vz = helm_grid("visor", 1.598, 0.0120, prow=0.020, nv=64, nu=132, **{**shp, "pinch": 0.004}); up = per([0, 20, 48, 62, 74, 88, 97, 108], [1.7520, 1.7620, 1.7710, 1.7800, 1.8040, 1.8440, 1.8280, 1.7900]); lw = per([0, 25, 60, 84, 96, 108], [1.606, 1.627, 1.652, 1.656, 1.644, 1.664]); X = np.linspace(0, 1, 81); lo_, hi_ = [np.array([vz.v(t2(q), float(f(t2(q)))) for q in X]) for f in (lw, up)]; off_skin(vz, 0.0110); chin_in(vz, 0.026)
    o = pl(pc, vz, lambda q: np.interp(q, X, lo_), lambda q: np.interp(q, X, hi_), 0.5 - h2 / 360, 0.5 + h2 / 360, 0.0, HD, nv=28, nu=73, ridge=0.004, name="visor", rim=0.0062, studs=[(0.16, 0.20), (0.16, 0.80), (0.20, 0.07), (0.20, 0.93), (0.74, 0.06), (0.74, 0.94), (0.50, 0.08), (0.50, 0.92)], rs=0.0042)
    b = vz.P.shape[1]; kv = 0.0019; Yv = Lay(vz, b / 2, vz.P[:, b // 2, 2], 100 * kv, polar=kv); hv = [(19 * kv, 13 * kv), (13 * kv, 13 * kv), (13 * kv, 19 * kv)]
    teeth(pc, Yv, np.array([-26, 0, 26]) * kv, hv, lambda q: 1.668 + 0.16 * np.abs(q), lambda q: np.maximum(1.724 + 0.16 * np.abs(q) - 27.0 * np.maximum(np.abs(q) - 0.050, 0) ** 1.6, 1.684 + 0.16 * np.abs(q)), 0.013, HD, base=0.0010, tilt=0.0030, ridge=0.0040, nx=9, rim=0.0024); teeth(pc, Yv, np.array([-26, 0, 26]) * kv, hv, lambda q: 1.703 + 0.16 * np.abs(q), lambda q: np.maximum(1.7470 + 0.14 * np.abs(q) - 27.0 * np.maximum(np.abs(q) - 0.045, 0) ** 1.6, 1.719 + 0.16 * np.abs(q)), 0.013, HD, base=0.0022, tilt=0.0030, ridge=0.0040, nx=9, rim=0.0024)
    for s in (1, -1):
        for (t0, z0), (t1, z1), wd in (((27, 1.722), (53, 1.744), 0.0052), ((33, 1.694), (60, 1.720), 0.0046), ((28, 1.660), (50, 1.690), 0.0040)):
            x = np.linspace(0, 1, 11); P, N, _ = Yv(s * (t0 + (t1 - t0) * x) * kv, z0 + (z1 - z0) * x + 0.006 * np.sin(np.pi * x)); P = drop(P, N, [pc], 0.0014, 1.0, 0.03); tp = [0.05, 0.6, 1, 0.9, 0.5, 0.05]; pc.ribbon(P, N, HD, 2.7 * wd, 0.0026, "plain", "blackcut", seg=8, flat=True, tag="cut", taper=tp); pc.trim = "trim2"; pc.ribbon(P + UP * 1.35 * wd * np.interp(x, np.linspace(0, 1, 6), tp)[:, None] + N * 0.0010, N, HD, 0.0036, 0.0060, "plain", "steel", seg=6, tag="lid", taper=[0.3, 1, 1, 1, 0.8, 0.2]); pc.trim = "trim"
    return pc


run("plate_tier_4", [("legs", legs), ("chest", chest), ("waist", waist), ("hands", hands), ("feet", feet), ("head", head)], ["steel", "dscale", "dscaleb", "browncloth", "ragskirt", "leather", "leather2", "trim", "trim2", "blackcut"])
