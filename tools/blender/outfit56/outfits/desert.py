"""Desert wanderer (female): hood with goggles (head), scarf, shawl and half cape (back), open linen coat over a tunic with crossed
straps (chest), sash, belts, satchels, flasks (waist), coat skirt and gathered trousers (legs), bracers (hands), sandals and wraps (feet).
  blender -b --factory-startup --python tools/blender/outfit56/outfits/desert.py -- --fast [--nosolve] [--only=chest,legs]"""
# After a full build run desert_shawl_back.py on the rigged file: it carries the shawl round behind the arms.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *
from scipy.spatial import ConvexHull
TILE.update(dlinen=.25, dhood=.25, dtrou=.25, dwrap=.25, dochre=.30)
ROW.update(lea=(.02, .11, .09), twist=(.03, .47, .30), roll=(.02, .06, .04), d_coat=(.003, .122, .125), d_tunic=(.128, .247, .125), d_sleeve=(.253, .372, .125))
TILTS = 1
P0 = lambda: Piece("scratch")


# ================================================================ helpers
def clipf(V, F, f, *A):
    """cut a mesh along f = 0, keep f > 0: V, F, arrays"""
    V, f = np.asarray(V, float), np.asarray(f, float); nv, na, nf, key = [], [[] for _ in A], [], {}
    def vert(i, j=None):
        k = (i, i) if j is None else (min(i, j), max(i, j))
        if k not in key:
            i, j = k; t = 0 if i == j else f[i] / (f[i] - f[j]); key[k] = len(nv); nv.append(V[i] * (1 - t) + V[j] * t)
            for q, a in zip(na, A):
                q.append(a[i] * (1 - t) + a[j] * t)
        return key[k]
    for g in F:
        for a in range(1, len(g) - 1):
            t = (int(g[0]), int(g[a]), int(g[a + 1])); s = [f[i] > 0 for i in t]
            if not any(s):
                continue
            o = []
            for i in range(3):
                a_, b_ = t[i], t[(i + 1) % 3]
                if s[i]:
                    o.append(vert(a_))
                if s[i] != s[(i + 1) % 3]:
                    o.append(vert(a_, b_))
            nf += [[o[0], o[i], o[i + 1]] for i in range(1, len(o) - 1)]
    return (np.array(nv), nf, *[np.array(q) for q in na])


def grid_mesh(P, wrap):
    a, b = P.shape[:2]; return P.reshape(-1, 3), [[i * b + j, i * b + (j + 1) % b, (i + 1) * b + (j + 1) % b, (i + 1) * b + j] for i in range(a - 1) for j in range(b if wrap else b - 1)]


def tree(*meshes):
    Vs, Fs, k = [], [], 0
    for V, F in meshes:
        Vs.append(np.asarray(V)); Fs += [tuple(int(i) + k for i in f) for f in F]; k += len(V)
    return B.BVHTree.FromPolygons(np.vstack(Vs).tolist(), Fs)


def vnorm(V, F):
    N = np.zeros_like(V)
    for f in F:
        n = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]); N[list(f)] += n
    N = unit(N); k = slice(None, None, max(1, len(V) // 80)); q = np.array([p - np.array(body.bvh.find_nearest(Vector(p))[0]) for p in V[k]])
    return N if (N[k] * q).sum() > 0 else -N


def edging(pc, V, F, W, mat, width=.007, height=.005, least=12, skip=None):
    """rolled hem along every open edge of a mesh"""
    N = vnorm(V, F)
    for L in loops(F):
        p = V[L]
        if len(L) < least or (skip and skip(p)):
            continue
        q = np.vstack([p, p[:1]]); m = max(12, int(np.linalg.norm(np.diff(q, axis=0), axis=1).sum() / .010)); n = np.vstack([N[L], N[L][:1]]); w = np.vstack([W[L], W[L][:1]]); q, n, w = resample(q, m + 1, n, w)
        q = gaussian_filter1d(q[:-1], 1.0, axis=0, mode="wrap"); pc.ribbon(q, unit(gaussian_filter1d(n[:-1], 2.0, axis=0, mode="wrap")), w[:-1], width, height, "roll", mat, seg=6, closed=True, tag="hem")


def hits(bv, C, D, lift, reach=.35, smooth=2.0, closed=False, it=6):
    """points where rays from C + D * reach back to C meet the surface, drawn taut and lifted; with outward normals and weights"""
    P, D = [], unit(np.asarray(D, float)); C = np.broadcast_to(np.asarray(C, float), D.shape)
    for c, d in zip(C, D):
        h = bv.ray_cast(Vector(c + d * reach), Vector(-d), reach * 1.2); P.append(np.array(h[0]) if h[0] is not None else np.full(3, np.nan))
    P = np.array(P); ok = np.isfinite(P[:, 0]); k = np.arange(len(P)); P = np.column_stack([np.interp(k, k[ok], P[ok, i]) for i in range(3)]); md = "wrap" if closed else "nearest"
    for i in range(it):
        Q = gaussian_filter1d(P, smooth, axis=0, mode=md)
        if not closed:
            Q[[0, -1]] = P[[0, -1]]
        for j in range(len(Q)):
            h = bv.ray_cast(Vector(C[j] + D[j] * reach), Vector(-D[j]), reach * 1.2)
            if h[0] is not None:
                s = (np.array(h[0]) - Q[j]) @ D[j]; Q[j] += D[j] * max(0, s) if s < .05 else 0
        P = Q
    n = np.array([np.array(bv.find_nearest(Vector(p))[1]) for p in P]); n = np.where((n * D).sum(1, keepdims=True) < 0, -n, n); n = unit(gaussian_filter1d(n, 2.0, axis=0, mode=md))
    P = P + n * lift; W = gaussian_filter1d(body.weights(P), 2.0, axis=0, mode=md); return P, n, W


def clear(c, bv, gap, reach=.07, zmin=0.0):
    """push a cloth out until it lies gap outside the clothes in bv, softly"""
    n = outward(c); a, b = c.P.shape[:2]; md = "wrap" if c.wrap else "nearest"
    for sig in (2.5, 1.2, 0.0):
        g = np.zeros((a, b))
        for i in range(a):
            for j in range(b):
                if c.P[i, j, 2] > zmin:
                    h = bv.ray_cast(Vector(c.P[i, j] + n[i, j] * reach), Vector(-n[i, j]), reach + gap)
                    if h[0] is not None:
                        g[i, j] = max(0, gap + reach - h[3])
        if sig:
            g = np.maximum(gaussian_filter(g, sig, mode=("nearest", md)), .5 * g)
        c.P = c.P + n * g[..., None]


def tassel(pc, p, L, r, w):
    """rust threads bound at the top"""
    prof = [(0, .0004), (r * .5, r * .62), (r * 1.1, r * .55), (r * 1.5, r * .82), (r * 2.4, r * .95), (L * .75, r * 1.12), (L, r * 1.25)]; n = 9; a = np.arange(n + 1) / n * 2 * np.pi
    P = np.array([p + DOWN * h + np.column_stack([np.cos(a) * q, np.sin(a) * q, 0 * a - (r * .5 * np.sin(5 * a) if h == L else 0 * a)]) for h, q in prof]); UV = np.dstack([np.broadcast_to(np.array([h for h, _ in prof])[:, None] * 6, P.shape[:2]), np.broadcast_to(.52 + .46 * a / (2 * np.pi), P.shape[:2])]); pc.cloth(Cloth("tassel", P, UV, "dtwist", np.broadcast_to(w, (*P.shape[:2], NB)).copy()))


# ================================================================ LEGS
def sk_r(th, z):
    """rest radius of the coat skirt: snug at the hips, falling plumb and widening, one fold field"""
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); q = np.clip((1.10 - z) / .42, 0, 1); a = np.radians(th)
    ph = 15 * a + 1.1 * np.sin(2 * a + 3.0 * z) + .8 * np.sin(5 * a + 1.0 + 1.5 * z); f = .75 * pipe(ph) + .35 * np.sin(6 * a + 1.7)
    side = np.abs(np.sin(a)) ** 1.5
    return skirtR(th, z) + .0065 + .0050 * FRONT(th) * sstep(1.14, 1.05, z) + .0035 * sstep(1.17, 1.05, z) + q ** 1.15 * (.022 + .034 * side + .020 * (np.cos(a) < 0) * np.cos(a) ** 2) + .0165 * sstep(1.12, .74, z) * (1 + f) * (1 - .70 * FRONT(th))


def two_legs(th, z, r, half=.07):
    a = (1 + np.clip(r * np.sin(np.radians(th)) / half, -1, 1))[..., None] / 2; a = a * a * (3 - 2 * a); return skirtW(th, z, 1) * a + skirtW(th, z, -1) * (1 - a)


SZ0, SZ1 = .690, 1.172


def legs():
    pc = Piece("f_legs_desert"); nv, nu = (30, 132) if FAST else (52, 240)
    # ---- trousers: loose, bloused over the wraps at mid-calf
    rx = run_extra(.0060, .0050, .013)
    cxy = lambda z: (np.interp(z, [.1, .59, 1.1], [.156, .119, .111]), np.interp(z, [.1, .59, 1.1], [-.045, -.055, -.079]))
    def ang(V):
        x, y = cxy(V[:, 2]); return np.arctan2(np.abs(V[:, 0]) - x, -(V[:, 1] - y))
    def bag(V, N):
        z = V[:, 2]; a = ang(V); i = np.clip(-N[:, 0] * np.sign(V[:, 0]), 0, 1); s = np.where(V[:, 0] > 0, 0, 1.3)
        b = np.interp(z, [.305, .325, .352, .40, .48, .62, .75, .90, 1.02, 1.17], [.0035, .008, .036, .047, .047, .049, .036, .017, .006, .001])
        f = .0042 * pipe(z * 92 + 4.5 * np.sin(a + s) + 2.4 * np.sin(2 * a + 2 * s)) * sstep(.95, .60, z) + .0085 * np.sin(11 * a + 1.5 * np.sin(3 * a)) * sstep(.50, .38, z) * sstep(.31, .35, z)
        return np.maximum(rx(V, N), (b + f * sstep(.32, .40, z)) * (1 - .52 * i))
    V, N, F, W = skin_layer(P0(), "dtrou", lambda V: (V[:, 2] > .27) & (V[:, 2] < 1.22) & (body.arm_w < .3), cuts=[((0, 0, .312), (0, 0, -1)), ((0, 0, 1.168), (0, 0, 1))], lift=.006, smooth=7, extra=bag, fine=True, tag="trousers", smooth_where=lambda V: 1 - .7 * np.exp(-((V[:, 2] - .95) / .05) ** 2) * (np.abs(V[:, 0]) < .06))
    V[:, 2] -= .026 * sstep(.312, .345, V[:, 2]) * sstep(.52, .37, V[:, 2])
    per_ = .50; uv = lambda V: np.column_stack([(ang(V) / (2 * np.pi) + .5) * per_, V[:, 2]]); add_round(pc, V, F, "dtrou", W, uv, per_, "trousers")
    for sg in (1, -1):                                      # gathered edge
        c = limb_grid("cuff", "leg", sg, .318, .300, .0125, "dtrou", nv=4, nu=64); pc.ribbon(c.P[1], outward(c)[1], c.W[1], .022, .008, "roll", "dtrou", closed=True, tag="cuff")
    # ---- one skirt surface, solved once; tunic and coat are cut from it
    TT, Z = np.meshgrid(-180 + 360 * np.arange(nu) / nu, np.linspace(SZ0, SZ1, nv)); r = sk_r(TT, Z); r = np.maximum.accumulate(gaussian_filter1d(r, .8, axis=1, mode="wrap")[::-1], 0)[::-1] if False else r
    c = Cloth("skirt", pol(TT, Z, r), np.dstack([np.zeros((nv, nu + 1))] * 2), "dlinen", two_legs(TT, Z, r), wrap=True, margin=.006, weight_fix=.5, pin_curve=sstep(1.17, 1.05, Z[:, 0]))
    c.hidden, c.max_off, c.sigma, c.on_layers, c.is_layer = True, .016, 5.0, .005, True

    def cut(name, e0, e1, z0, off, n):
        O = run_offset(c, off) if off else None; m = 34 if not FAST else 22; z = np.linspace(z0, SZ1, m); A = np.linspace(0, 1, n); T = np.array([e0(q) + (e1(q) - e0(q)) * A for q in z]); FU = ((T + 180) % 360) / 360 * nu; FV = ((z - SZ0) / (SZ1 - SZ0) * (nv - 1))[:, None] * np.ones(n)
        P = c.at(FV, FU) - (c.at(FV, FU, O) if off else 0); o = Cloth(name, P, np.dstack([np.radians(T) * .24, np.broadcast_to(z[:, None], T.shape)]) * tile("dlinen"), "dlinen", c.at(FV, FU, c.W)); return o

    def trim(pc):
        k = 1 if not FAST else .6
        t = cut("tunic", lambda z: -66, lambda z: 66, .762, .0045, int(80 * k)); pc.cloth(t); ragged_hem(pc, t, "hem", .007, .011, .12, 3); hem_band(pc, t, "hem", .040, "d_tunic", "dband", .0016, .004)
        ed = lambda z: ED(z)
        def ED(z):                                          # the front edges hang straight, at a set distance from the middle
            t, x = 30.0, np.interp(z, [.69, 1.17], [.122, .072])
            for _ in range(12):
                t = .5 * t + .5 * np.degrees(np.arcsin(np.clip(x / float(sk_r(t, z)), 0, .9)))
            return t
        o = cut("coat", ed, lambda z: 360 - ed(z), SZ0, 0, int(200 * k)); pc.cloth(o); ragged_hem(pc, o, "hem", .008, .011, .12, 5)
        hem_band(pc, o, "hem", .056, "d_coat", "dband", .0018, .003)
        for e in ("e0", "e1"):
            hem_band(pc, o, e, .052, "d_coat", "dband", .0034, .002); p, n, w = edge_of(o, e)[:3]; pc.ribbon(p, n, w, .006, .005, "roll", "dlinen", tag="edge")
        w = torso_grid("waistband", hipR, lambda t: 1.142 + 0 * t, lambda t: 1.182 + 0 * t, .0185, "dlinen", nv=8); plate(pc, w, .004)
    CLOTHS.append((pc, c, trim)); return pc


# ================================================================ CHEST
CZ = np.arange(1.10, 1.561, .01); CTH = np.arange(-180, 180, 3.0); SHELL = torso_shell(1.10, 1.58); COAT = {}
_R = SHELL(CTH[None], CZ[:, None]); _pl = np.maximum.accumulate(np.where(CZ[:, None] > 1.50, 0, _R)[::-1], 0)[::-1]; _bk = np.abs(CTH) > 95
_k = np.where(_bk, .42, .62)[None] * sstep(1.17, 1.27, CZ)[:, None]; _D = np.maximum(_R, _R + _k * (np.maximum(_pl, _R) - _R)); _D = gaussian_filter1d(gaussian_filter1d(_D, 1.5, axis=0, mode="nearest"), 1.5, axis=1, mode="wrap"); drapeR = ring_interp(np.maximum(_D, _R), CZ, CTH)


def drape(V, off, folds):
    """push cloth out from the skin to a loose fall: bridged over the bust, bloused over the sash"""
    x, y, z = V.T; c = cy(z); r = np.hypot(x, y - c); th = np.degrees(np.arctan2(x, -(y - c))); a = np.radians(th)
    w = sstep(1.52, 1.47, z) * (1 - sstep(.15, .19, np.abs(x)) * sstep(1.38, 1.43, z))
    t = drapeR(th, np.clip(z, 1.10, 1.56)) + off * np.interp(z, [1.12, 1.18, 1.26], [.45, .6, 1]) + folds * (.010 * np.exp(-((z - 1.265) / .035) ** 2) + .0070 * (1 + np.sin(17 * a + 2.0 * np.sin(3 * a + 5 * z))) * sstep(1.19, 1.27, z) * sstep(1.47, 1.36, z))
    g = np.maximum(0, t - r) * w; return V + np.column_stack([np.sin(a), -np.cos(a), 0 * a]) * g[:, None]


def chest():
    pc = Piece("f_chest_desert"); keep = lambda V: (V[:, 2] > 1.07) & (V[:, 2] < 1.66) & (np.abs(V[:, 0]) < .30) & (body.mask(["Head"]) < .5); low = [((0, 0, 1.118), (0, 0, -1))]
    # ---- tunic with a slit neck
    V, N, F, W = skin_layer(P0(), "dlinen", keep, low, lift=.0055, smooth=10, tag="tunic"); LAYERS.pop(); V = drape(V, .005, .7)
    x, y, z = V.T; k = sstep(-.075, -.035, y); f = np.minimum((1.488 + 2.3 * np.abs(x)) * (1 - k) + 1.624 * k - z, .225 - np.abs(x)); V, F, W = clipf(V, F, f, W); add_round(pc, V, F, "dlinen", W, torso_uv, 1.0, "tunic"); edging(pc, V, F, W, "dlinen", .008, .004, skip=lambda p: np.abs(p[:, 0]).min() > .15)
    TU = (V, F); LAYERS.append((V.copy(), F, W))
    # ---- coat, open in front
    V, N, F, W = skin_layer(P0(), "dlinen", keep, low, lift=.0125, smooth=10, tag="coat"); LAYERS.pop(); V = drape(V, .0125, 1.0)
    go = lambda z: np.interp(z, [1.12, 1.25, 1.45, 1.56], [.056, .060, .056, .066])
    x, y, z = V.T; k = sstep(-.075, -.030, y); f = np.minimum((np.abs(x) - go(z)) * (1 - k) + (1.612 - z) * k, .212 - np.abs(x)); V, F, W = clipf(V, F, f, W); add_round(pc, V, F, "dlinen", W, torso_uv, 1.0, "coat"); edging(pc, V, F, W, "dlinen", .007, .0055)
    CO = (V, F); LAYERS.append((V.copy(), F, W)); bv = tree(TU, CO); cv = tree(CO)
    for s in (1, -1):                                       # woven borders down the fronts, over the collarbone
        zz = np.linspace(1.122, 1.575, 26); q = np.linspace(0, 1, 5); G = []
        for z_ in zz:
            row = []
            for t in q:
                x_ = s * (go(z_) + .004 + .043 * t); h = cv.ray_cast(Vector((x_, -.5, z_)), Vector((0, 1, 0)), .6); row.append(np.array(h[0]) if h[0] is not None else np.array([x_, np.nan, z_]))
            G.append(row)
        G = np.array(G); y_ = G[..., 1]; m = np.isfinite(y_) & (y_ < .0); y_[~m] = np.nan
        for i in range(26):
            j = np.isfinite(y_[i]); y_[i] = np.interp(q, q[j], y_[i][j]) if j.any() else y_[i - 1]
        G[..., 1] = np.minimum(gaussian_filter(y_, (1.0, .6), mode="nearest"), y_); b = Cloth("front", G, None, "dband", body.weights(G.reshape(-1, 3)).reshape(26, 5, NB)); n = b.normals(); n = n if n[..., 1].mean() < 0 else -n; b.P = G + n * .0028
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[:, 2], axis=0), axis=1))]); v0, v1, ar = ROW["d_coat"]; b.UV = np.dstack([np.broadcast_to((L / (.047 / ar))[:, None], (26, 5)), np.broadcast_to(v0 + (v1 - v0) * q[None], (26, 5))]); pc.cloth(b)
    # ---- wide short sleeves with a woven border
    for sg in (1, -1):
        nv, nu = (16, 44) if FAST else (28, 72); T, PH = np.meshgrid(np.linspace(1, 0, nv), 360 * np.arange(nu) / nu, indexing="ij"); a = np.radians(PH); un = (.5 - .5 * np.cos(a)) ** 1.25; X = .150 + (.268 - .020 * un) * T; ring = arm_tools(sg)[2]
        off = .0070 + .0065 * sstep(.05, .30, T) + T ** 1.25 * (.010 + .066 * un) + .0040 * T * un * np.sin(7 * a + 1.4 * np.sin(2 * a)) + .003 * T * np.sin(16 * T + 2 * a)
        P = ring(X, PH, off); w = smooth_grid(body.weights(ring(X, PH, 0 * X + .002).reshape(-1, 3)).reshape(nv, nu, NB), 3, wrap=True)
        c = Cloth("sleeve", P, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 2, (nv, nu + 1)), np.broadcast_to(X[:, :1] * tile("dlinen"), (nv, nu + 1))]), "dlinen", w, wrap=True); pc.cloth(c); good = (c.normals() * outward(c)).sum() > 0; underlayer(P if good else P[:, ::-1], w if good else w[:, ::-1], True); hem_band(pc, c, "hem", .050, "d_sleeve", "dband", .0018, .003); n = outward(c)
        pc.ribbon(P[0], n[0], w[0], .007, .006, "roll", "dlinen", closed=True, tag="hem")
    # ---- crossed straps
    COAT["bv"] = bv
    for s, width, lift, xh, xs, bz in ((-1, .034, .0025, .128, .080, 1.462), (1, .044, .0062, .130, .086, 1.470)):       # s +1: from her right shoulder to her left hip
        t = np.linspace(0, 1, 34)[:, None]; A = np.hstack([s * (xh - (xh + xs) * t), 0 * t - .05, 1.128 + .372 * t]); a = np.radians(np.linspace(6, 174, 22))[:, None]; S = np.hstack([0 * a - s * xs, 0 * a - .028, 0 * a + 1.50]); Bk = np.hstack([s * (-xs + (xh - .015 + xs) * t), 0 * t - .05, 1.50 - .372 * t])
        CC = np.vstack([A, S, Bk]); D = np.vstack([np.tile([0, -1.0, 0], (34, 1)), np.hstack([0 * a, -np.cos(a), np.sin(a)]), np.tile([0, 1.0, 0], (34, 1))]); P, n, W = hits(bv, CC, D, lift, smooth=2.2); P = P + n * .0035 * sstep(1.26, 1.20, P[:, 2:]); pc.ribbon(P, n, W, width, .0042, "lea", "dleath", flat=True, tag="strap")
        i = int(np.argmin(np.abs(P[:34, 2] - bz))); al = P[i - 1] - P[i + 1]; buckle(pc, P[i] + n[i] * .004, n[i], al, W[i], width * 1.05)
        j = np.arange(i + 2, max(i - (15 if s > 0 else 9), 0), -1); q = P[j] + n[j] * .0045; pc.ribbon(q, n[j], W[j], width * .90, .0036, "lea", "dleath", flat=True, tag="tongue", taper=[1] * 9 + [.92, .4])
        for m in ((5, 7, 9) if s > 0 else (5, 7)):
            pc.torus(q[m] + n[j][m] * .002, n[j][m], .0032, .0011, W[j][m], seg=10, ring=4, tag="eyelet")
        m = i - 3; pc.ribbon(np.array([P[m] + unit(np.cross(n[m], al)) * width * u + n[m] * .0068 for u in np.linspace(-.62, .62, 6)]), n[m], W[m], .013, .0036, "lea", "dleath", flat=True, tag="keeper")
    return pc


# ================================================================ BACK
def swath(c, u, v, mat):
    c.mat = mat; c.UV = np.dstack([u, v]); return c


def back():
    pc = Piece("f_back_desert"); den = (1 if not FAST else 1.0)
    # ---- shawl over both shoulders and upper arms, ochre at the neck, rust and dusty blue at the edge
    Lm = lambda t: np.interp(t, [-98, -88, -78, -64, -44, -20, -5, 5, 20, 44, 64, 78, 88, 112], [.31, .32, .27, .215, .185, .145, .085, .085, .145, .185, .215, .27, .32, .30])
    m = short_cape("shawl", length=Lm, th0=-98, th1=102, lift=.0245, over=.006, folds=17, fold=.0065, flare=.10, mat="dmantle", nv=34, nu=330); a, b = m.P.shape[:2]; swath(m, np.broadcast_to(np.linspace(.01, .99, b), (a, b)), np.broadcast_to(np.linspace(.02, .98, a)[:, None], (a, b)), "dmantle")
    k = sstep(.15, .23, np.abs(m.P[..., 0]))[..., None]; m.W = smooth_grid(m.W * (1 - k) + k * np.where(m.P[..., :1] > 0, bone(LeftArm=1.0), bone(RightArm=1.0)), 4)      # what lies or hangs beyond the shoulder goes down with the arm
    under = [q[:2] for q in LAYERS]; clear(m, tree(*under), .0085) if under else None; under.append(grid_mesh(m.P, False))
    def edges(pc):
        ragged_hem(pc, m, "hem", .011, .007, .07, 11)
        for e in ("e0", "e1"):
            p, n, w = edge_of(m, e)[:3]; pc.ribbon(p, n, w, .006, .005, "roll", "dochre", tag="edge")
    CLOTHS.append((pc, m, edges))
    # ---- woven triangle on the back, tassels along its edges
    Lt = lambda t: np.interp(np.abs(t - 180), [0, 6, 15, 30, 45, 60, 75, 84], [.372, .362, .338, .298, .255, .210, .180, .170])
    t = short_cape("triangle", length=Lt, th0=106, th1=264, lift=.0290, over=.010, folds=11, fold=.006, flare=.02, mat="dtri", nv=40, nu=360); a, b = t.P.shape[:2]
    v = np.linspace(0, 1, a)[:, None]; t.P = t.P + outward(t) * (.0050 * np.sin(2 * np.pi * (2.6 * v + .5 * np.cos(np.radians(t.th - 180) * 2.2))) * np.sin(np.pi * v) ** .6)[..., None]
    swath(t, .5 + t.P[..., 0] / .48, (t.P[..., 2] - 1.26) / .38, "dtri")

    clear(t, tree(*under), .0055); under.append(grid_mesh(t.P, False))

    def tas(pc):
        p, n, w = edge_of(t, "hem")[:3]; pc.ribbon(p, n, w, .006, .005, "roll", "dochre", tag="edge"); q, n, w = spaced(p, .024, n, w)
        for x, o, k in zip(q, n, w):
            if x[0] < .05:
                tassel(pc, x + unit(o) * .003, .040, .0052, k)
    CLOTHS.append((pc, t, tas))
    # ---- striped half cape behind her left shoulder
    hem = lambda t: np.interp(t, [100, 112, 124, 138, 150, 160, 172], [.90, .855, .84, .775, .745, .80, .83])
    c = cape("halfcape", hem=hem, th0=109, th1=172, neck=1.632, start=.040, lift=.033, over=.010, folds=30, fold=.017, flare=.055, spread=.05, widen=1.22, hem_widen=.10, mat="dcape", nv=66, nu=480 if FAST else 520); a, b = c.P.shape[:2]
    swath(c, np.broadcast_to(np.linspace(.985, .015, b), (a, b)), np.broadcast_to(np.linspace(.035, .99, a)[:, None], (a, b)), "dcape"); c.weight_fix, c.max_off = .12, .012

    clear(c, tree(*under), .0065, zmin=1.16); under.append(grid_mesh(c.P, False))

    def tail(pc):
        ragged_hem(pc, c, "hem", .034, .007, .05, 21); ragged_hem(pc, c, "e0", .008, .009, .05, 22); ragged_hem(pc, c, "e1", .008, .009, .05, 23)
    CLOTHS.append((pc, c, tail))
    # ---- scarf wound round the neck: deep swags in front, gathered on the shoulders
    Ls = lambda t: np.interp(np.abs(t), [0, 14, 35, 65, 95, 130, 180], [.172, .162, .126, .100, .092, .090, .092])
    s = mantle_grid("scarf", length=lambda t: Ls((t + 180) % 360 - 180), lift=.030, arms=True, folds=5, fold=0, flare=0, mat="dochre", nv=54, nu=240 if FAST else 260); a, b = s.P.shape[:2]; v = np.linspace(0, 1, a)[:, None]; th = np.radians(s.th); n = outward(s)
    ph = v * (3.4 + .5 * np.cos(th)) + .16 * np.sin(2 * th + .6) + .10 * np.sin(3 * th); rid = np.abs(np.sin(np.pi * ph)) ** .62; f2 = .5 + .5 * np.sin(2 * np.pi * (v * 7 + .5 * np.sin(2 * th) + .3 * np.sin(5 * th)))
    h = sstep(0, .10, v) * (.0175 * rid + .0040 * f2) + .013 * np.exp(-((v - .80) / .14) ** 2) - .012 * sstep(.10, 0, v); s.P = s.P + n * h[..., None]; s.P[..., 2] += .012 * np.exp(-((v - .86) / .14) ** 2)
    clear(s, tree(*under), .0120); s.W = smooth_grid(drop_arms(s.W, .8), 6, wrap=True); add_rings(pc, s.P, "dochre", s.W, "scarf"); pc.ribbon(s.P[0], n[0], s.W[0], .010, .008, "roll", "dochre", closed=True, tag="edge"); return pc


# ================================================================ HEAD
# ---- the hood: a smooth form gives its size and outline, real cloth with slack is draped over it
HO = np.array([0, HEAD_Y, 1.745]); SK5 = [0, 45, 90, 135, 180]
ST = lambda t: np.interp(np.abs((np.asarray(t, float) + 180) % 360 - 180), SK5, [1.602, 1.633, 1.650, 1.618, 1.592])         # height of the scarf's upper edge
RS = PchipInterpolator(SK5, [.070, .080, .100, .138, .121])                                                                     # hood inside the scarf
RB = PchipInterpolator(SK5, [.120, .143, .131, .146, .150])                                                                     # widest: the bag above the scarf
UZ = [1.735, 1.760, 1.785, 1.815, 1.845, 1.870, 1.892, 1.908, 1.918]                                                            # from the strap up: rows front, 45, side, 135, back
UR = PchipInterpolator(SK5, np.array([[.124, .124, .127, .131, .128, .118, .098, .070, .040], [.119, .1135, .120, .121, .115, .103, .083, .058, .032], [.106, .0995, .1035, .1035, .099, .090, .074, .052, .028],
                                      [.120, .1105, .1165, .116, .110, .099, .080, .056, .030], [.128, .1165, .1235, .1235, .117, .105, .085, .060, .032]]))
OPEN = PchipInterpolator([1.50, 1.578, 1.590, 1.606, 1.624, 1.645, 1.672, 1.712, 1.757, 1.785, 1.813, 1.838, 1.855, 1.868, 1.90], [-30, -4, 8, 19, 32, 43, 50, 52, 56, 46, 33, 22, 13, 0, -25])      # half angle of the face opening at a height


def hood_form(off=0.0, na=120):
    """the smooth form, as a closed mesh"""
    t = -180 + 360 * np.arange(na) / na; q = np.abs(t); zt = ST(t); up = UR(q).T; rows = []; pin = 0
    for w in (-1.1, -.55, -.25, 0, .13, .28, .45, .62, .80):
        z = zt + w * (1.735 - zt) if w > 0 else zt + w * .09
        k = np.array([PchipInterpolator([-1.1, -.5, 0, .30, .62, 1.0], [a - .016, a - .007, a, b, .45 * b + .55 * c, c])(w) for a, b, c in zip(RS(q), RB(q), up[0])]); rows.append((k, z))
    for r, z in zip(up, UZ):
        rows.append((r, 0 * t + z))
    zz = np.linspace(0, 1, len(rows)); a = np.radians(t); R = np.array([r for r, _ in rows]) + off; Z = np.array([z for _, z in rows]); m = 90; f = np.linspace(0, 1, m); R, Z = PchipInterpolator(zz, R)(f), PchipInterpolator(zz, Z)(f)
    R = R - 0.0045 * np.exp(-((Z - 1.760 - .004 * np.cos(a)) / .010) ** 2) * sstep(45, 62, q); R = np.where((Z > 1.66) & (Z < 1.88), np.maximum(R, headR(np.broadcast_to(t, Z.shape), np.clip(Z, 1.66, 1.88)) + .0085), R)
    P = np.stack([R * np.sin(a), HEAD_Y - R * np.cos(a), Z], -1); P[..., 2] += (off + .007 * np.exp(-(P[..., 0] / .030) ** 2) * (.4 + .6 * np.clip(np.cos(a), 0, 1))) * sstep(1.84, 1.90, Z); P = smooth_grid(P, 3, wrap=True)
    V, F = grid_mesh(P, True); n = len(V); V = np.vstack([V, [[0, HEAD_Y, P[-1, :, 2].max() + .003], [0, HEAD_Y, P[0, :, 2].min()]]]); k = (m - 1) * na
    return V, F + [[k + j, k + (j + 1) % na, n] for j in range(na)] + [[(j + 1) % na, j, n + 1] for j in range(na)]


def folds(t, z):
    """where the slack starts to fold (metres outward): pipes down both sides, hanging loops at the back under the strap, puckers above it, a fold beside the face"""
    a = np.radians(t); at = np.abs(t); x = np.sin(a) * .135; lo = sstep(1.750, 1.725, z) * sstep(ST(t) - .010, ST(t) + .030, z); hi = sstep(1.768, 1.785, z) * sstep(1.888, 1.83, z); bk = sstep(128, 150, at); sd = (1 - bk) * sstep(48, 62, at); d = (1.755 - z) / .15
    r = lambda p: np.abs(np.sin(np.pi * p)) ** 1.5
    side = r(at / 27 + .36 * d * np.sign(a) + .55 * d + .25 * np.sin(2 * a + 1)) * (.75 + .4 * d); loop = r((z - 1.60 + (5.2 + 1.5 * np.sign(x)) * (x - .012) ** 2) / .056 + .3 * np.sin(20 * x)); splay = r((np.abs(x + .008) - .030 - .32 * (1.76 - z)) / .055)
    return .0190 * lo * (sd * side + bk * (.80 * loop + .45 * splay)) + 0.0085 * hi * sstep(48, 70, at) * r(at / 27 + .35 * np.sin(3 * a + 2) + 2.2 * (z - 1.77)) * sstep(1.885, 1.78, z)


def drape_hood(sub=7):
    """cloth with slack over the form (Blender's cloth): face edge, bottom edge and the line under the goggle strap are held. Kept in source/hood_drape.npz"""
    import hashlib
    key = hashlib.md5(open(os.path.abspath(__file__), encoding="utf-8").read().split("# ---- the hood:")[1].split("# ---- end of the hood")[0].encode()).hexdigest(); fn = f"{ART}/desert/source/hood_drape.npz"
    if os.path.exists(fn):
        d = np.load(fn, allow_pickle=True)
        if str(d["key"]) == key:
            return d["V"], [tuple(f) for f in d["F"]]
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0); D = np.array([v.co for v in bm.verts]); T = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
    fm = tree(hood_form()); V = []
    for d in unit(D):
        h = fm.ray_cast(Vector(HO), Vector(d), .5); V.append(np.array(h[0]) if h[0] is not None else HO + d * .1)
    V = np.array(V); an = lambda P: np.degrees(np.arctan2(P[:, 0], -(P[:, 1] - HEAD_Y))); t = an(V)
    f = np.abs(t) - OPEN(np.clip(V[:, 2], 1.51, 1.90)); f = np.where(V[:, 2] > 1.885, 20, f) * np.radians(1) * .12; V, F = clipf(V, T, f); t = an(V); V, F = clipf(V, F, V[:, 2] - (ST(t) - .050))
    # ---- weld the slivers at the cut edges
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
    for g in F:
        if len(set(g)) == 3:
            try: bm.faces.new([vs[i] for i in g])
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.0009); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); lo = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=lo, context="VERTS"); bm.verts.index_update(); V = np.array([v.co for v in bm.verts]); F = [[v.index for v in g.verts] for g in bm.faces]; bm.free()
    t, z = an(V), V[:, 2]; ar = np.radians(t); S = 8.0; low = np.clip((1.86 - z) / .26, 0, 1); bk = np.clip(-np.cos(ar), 0, 1)
    # ---- rest shape: wider and longer than the form, more so further down
    c = np.array([0, HEAD_Y, 0]); g = 1 + .19 * low; R = c + (V - c) * np.stack([g, g, 0 * g + 1], -1); R[:, 2] = 1.86 + (z - 1.86) * 1.0 - .03 * (1.86 - np.maximum(z, 1.76)) * (z < 1.86) - (.09 + .12 * bk) * np.maximum(1.76 - z, 0)
    # ---- held places
    E = np.concatenate([np.array(L) for L in loops(F)]); ed = V[E]; bot = ed[:, 2] < ST(an(ed)) - .044; KT = __import__("scipy.spatial", fromlist=["cKDTree"]).cKDTree; df = KT(ed[~bot]).query(V)[0]; db = KT(ed[bot]).query(V)[0]
    sl = 1.760 + .004 * np.cos(ar); ds = np.abs(z - sl); W = np.maximum.reduce([np.where(df < .0035, 1.0, .10 * np.exp(-(df / .012) ** 2)), np.where(db < .004, 1.0, 0), np.where((ds < .0065) & (np.abs(t) > 50), .9, 0)])
    rn = np.random.default_rng(5); X = V + unit(V - HO) * (folds(t, z) + .0006 * rn.standard_normal(len(V)))[:, None]; hold = W > .5
    X[hold] = V[hold] + unit(V - HO)[hold] * (.0016 * np.sin(17 * ar + 40 * z))[hold, None]
    sc = bpy.context.scene; me = bpy.data.meshes.new("hs"); me.from_pydata((X * S).tolist(), [], F); o = bpy.data.objects.new("hs", me); sc.collection.objects.link(o); o.shape_key_add(name="Basis"); k = o.shape_key_add(name="rest"); k.data.foreach_set("co", (R * S).ravel()); k.value = 0
    vg = o.vertex_groups.new(name="pin")
    for i in np.where(W > .02)[0]:
        vg.add([int(i)], float(W[i]), "REPLACE")
    fv, ff = hood_form(-.0065); m2 = bpy.data.meshes.new("hf"); m2.from_pydata((fv * S).tolist(), [], ff); o2 = bpy.data.objects.new("hf", m2); sc.collection.objects.link(o2); cm = o2.modifiers.new("c", "COLLISION"); o2.collision.thickness_outer = .012; o2.collision.cloth_friction = 6; o2.collision.use_culling = False
    md = o.modifiers.new("cloth", "CLOTH"); s = md.settings; s.quality = 10; s.mass = .35; s.tension_stiffness = s.compression_stiffness = 30; s.shear_stiffness = 10; s.bending_stiffness = 1.1; s.tension_damping = s.compression_damping = 8; s.shear_damping = 6; s.bending_damping = .8; s.air_damping = 2.5
    s.vertex_group_mass = "pin"; s.pin_stiffness = 6; s.rest_shape_key = k; cs = md.collision_settings; cs.collision_quality = 4; cs.distance_min = .012; cs.use_self_collision = True; cs.self_distance_min = .012; n = 70; md.point_cache.frame_start = 1; md.point_cache.frame_end = n; f0 = sc.frame_current
    for i in range(1, n + 1):
        sc.frame_set(i)
        if i % 20 == 0:
            log("hood cloth", i)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); Q = np.array([v.co for v in e.data.vertices]) / S; log("hood cloth: moved", np.round(np.percentile(np.linalg.norm(Q - V, axis=1), [50, 90, 100]), 4), "verts", len(Q)); sc.frame_set(f0)
    for x in (o, o2):
        bpy.data.objects.remove(x)
    np.savez(fn, V=Q, F=np.array(F), key=key); return Q, F
# ---- end of the hood


def nb_smooth(V, F, n, k=.5):
    a = np.array(F); I = np.concatenate([a[:, 0], a[:, 1], a[:, 2]]); J = np.concatenate([a[:, 1], a[:, 2], a[:, 0]]); I, J = np.concatenate([I, J]), np.concatenate([J, I]); c = np.bincount(I, minlength=len(V))[:, None]; V = V.copy()
    for _ in range(n):
        V += k * (np.stack([np.bincount(I, V[J, d], len(V)) for d in range(V.shape[1])], 1) / c - V)
    return V


def finer(V, F):
    """every triangle in four"""
    a = np.sort(np.array(F)[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), 1); u, i = np.unique(a, axis=0, return_inverse=True); m = i.reshape(-1, 3) + len(V); F = np.array(F); return np.vstack([V, V[u].mean(1)]), np.vstack([np.stack(q, 1) for q in ((F[:, 0], m[:, 0], m[:, 2]), (m[:, 0], F[:, 1], m[:, 1]), (m[:, 2], m[:, 1], F[:, 2]), (m[:, 0], m[:, 1], m[:, 2]))]).tolist()


def hood_uv(P, s):
    """two side panels sewn along the middle line, each laid flat from its own side: metres on a .84 x .42 sheet"""
    d = unit(P - HO); rho = np.arccos(np.clip(d[:, 0] * s, -1, 1)); k = np.hypot(d[:, 1], d[:, 2]) + 1e-9; q = 2 * np.sin(np.minimum(rho, 2.2) / 2) * .128; q = q * (1 + .12 * (d[:, 2] < 0) * d[:, 2] ** 2); return np.column_stack([(q * d[:, 1] / k + .21 + .42 * (s < 0)) / .84, (q * d[:, 2] / k + .215) / .42])


def hood_sheet(V, F, d):
    """the linen of the hood: weave, soft wear, seam stitches, and the hollows of the folds a little darker"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import desert_tex as T
    from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
    h, w = 1024, 2048; N = vnorm(V, F); cav = np.zeros(len(V))
    for n in (6, 25):
        cav += np.clip(((V - nb_smooth(V, F, n)) * N).sum(1) / (.0010 if n == 6 else .0028), -1.4, 1.2) * .5
    sh = np.zeros((h, w)); X, Y = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
    for s in (1, -1):
        m = V[:, 0] * s > -.012; U = hood_uv(V[m], s); c = (X < .5) == (s > 0); L = LinearNDInterpolator(U, cav[m])(X[c], Y[c]); q = np.isnan(L); L[q] = NearestNDInterpolator(U, cav[m])(X[c][q], Y[c][q]); sh[c] = L
    sh = gaussian_filter(sh, 2.5); th = T.cloth(h, w, 5, 11, .5); b = T.fbm(h, w, 110, 14, 3); fine = T.fbm(h, w, 9, 15, 2); wear = T.sstep(.6, 2.0, T.fbm(h, w, 46, 16, 3))
    col = T.ramp(T.C(.235, .165, .095), T.C(.560, .435, .275), T.C(.80, .66, .45), .62 * (th - .52) + .10 * b + .035 * fine + .34 * np.clip(sh, 0, 1.2) - .62 * np.clip(-sh, 0, 1.4)); col = T.lerp(col, T.C(.40, .29, .17), .28 * wear)
    T._write(d, "dhood", np.clip(col, 0, 1), T.normal_map(th, 1.5), np.clip(.80 + .2 * th + .15 * np.minimum(sh, 0), .4, 1), np.full((h, w), .92), np.zeros((h, w)))


def seam(pc, V, F, W, hv):
    """the sewn middle line, from the peak over the crown to the nape"""
    a = np.radians(np.linspace(12, 178, 74)); D = np.column_stack([0 * a, -np.cos(a), np.sin(a)]); P, N = [], []
    for d in D:
        h = hv.ray_cast(Vector(HO + d * .4), Vector(-d), .4)
        if h[0] is not None and (h[0].y - HEAD_Y > 0 or h[0].z > 1.86):
            P.append(np.array(h[0])); n = np.array(h[1]); N.append(n if n @ d > 0 else -n)
    P, N = gaussian_filter1d(np.array(P), 1.0, axis=0), unit(gaussian_filter1d(np.array(N), 1.5, axis=0)); KT = __import__("scipy.spatial", fromlist=["cKDTree"]).cKDTree; w = W[KT(V).query(P)[1]]; pc.ribbon(P + N * .0002, N, w, .0046, .0018, "roll", "dhood", flat=True, tag="seam"); s, n, k = spaced(P, .0085, N, w)
    for i in range(1, len(s) - 1):
        q = unit(s[i + 1] - s[i - 1]); e = np.cross(n[i], q)
        for g in (1, -1):
            pc.ribbon(np.array([s[i] - q * .0024, s[i], s[i] + q * .0024]) + e * g * .0052 + n[i] * .0004, n[i], np.repeat(k[i][None], 3, 0), .0011, .0010, "roll", "dlinen", seg=4, tag="stitch")


def head():
    pc = Piece("f_head_desert"); H = bone(Head=1.0); V, F = drape_hood(6); V, F = finer(V, F); V = nb_smooth(V, F, 5); z = V[:, 2]; b0 = nb_smooth(V, F, 90); e = np.minimum(sstep(.004, .030, np.abs(z - 1.760)), sstep(1.915, 1.87, z)) * sstep(0, .03, z - ST(np.degrees(np.arctan2(V[:, 0], -(V[:, 1] - HEAD_Y))))) * sstep(8, 16, np.abs(np.degrees(np.arctan2(V[:, 0], -(V[:, 1] - HEAD_Y)))) - OPEN(np.clip(z, 1.51, 1.90))); V = V + (V - b0) * (.55 * e)[:, None]      # the folds a little deeper than the cloth made them
    t = np.degrees(np.arctan2(V[:, 0], -(V[:, 1] - HEAD_Y))); r = np.hypot(V[:, 0], V[:, 1] - HEAD_Y); dz = np.abs(V[:, 2] - 1.760 - .004 * np.cos(np.radians(t))); tb = np.arange(-180, 180, 4.0); bz = dz < .008
    rb = np.array([np.median(np.append(r[bz & (np.abs((t - q + 180) % 360 - 180) < 4)], np.nan)[:-1]) if (bz & (np.abs((t - q + 180) % 360 - 180) < 4)).any() else np.nan for q in tb]); ok = np.isfinite(rb); rb = np.interp(tb, tb[ok], rb[ok]); sk = np.max([headR(tb, 0 * tb + q) for q in (1.750, 1.760, 1.770)], 0) + .0068; rb = np.maximum(gaussian_filter1d(rb, 1.6, mode="wrap"), gaussian_filter1d(sk, 1.0, mode="wrap"))
    rs = np.interp(t, np.append(tb, 180), np.append(rb, rb[0])); sd = sstep(44, 58, np.abs(t)); up = V[:, 2] > 1.76; lim = rs + np.where(up, .0015 + .20 * dz + 2.6 * dz ** 2, .002 + .34 * dz + 2 * dz ** 2); lim = np.where(dz < .075, lim, 9); r1 = np.where(r > lim, lim + (r - lim) * np.interp(dz, [.01, .03, .075], [.18, .35, 1]), r)
    sk = headR(t, np.clip(V[:, 2], 1.66, 1.88)) + .0068; k = sstep(.018, .0105, dz); r1 = np.where((V[:, 2] > 1.67) & (V[:, 2] < 1.88), np.maximum(r1, sk), r1); r1 = r + sd * (r1 * (1 - k) + rs * k - r); g = r1 / r; V[:, 0] *= g; V[:, 1] = HEAD_Y + (V[:, 1] - HEAD_Y) * g      # pressed flat under the strap
    hood_sheet(V, F, f"{ART}/desert/source/tex")
    z = V[:, 2]; W0 = drop_arms(body.weights(V)); zt = ST(np.degrees(np.arctan2(V[:, 0], -(V[:, 1] - HEAD_Y)))); k = sstep(-.004, .050, z - zt)[:, None]; W = nb_smooth(W0 * (1 - k) + H * k, F, 20); hv = tree((V, F))
    for s in (1, -1):
        q = [f for f in F if (V[f, 0].mean() * s) > 0]; i = np.unique(q); m = np.zeros(len(V), int); m[i] = np.arange(len(i)); pc.add(V[i], [[int(m[j]) for j in f] for f in q], hood_uv(V[i], s), "dhood", W[i], tag="hood")
    # ---- the hood's foot, spread on the shoulders under the scarf, so that no gap opens behind the neck
    t = np.linspace(72, 288, 80); q = np.abs((t + 180) % 360 - 180); e = np.sin(np.pi * np.linspace(0, 1, 80)) ** .4; r1 = np.interp(q, [72, 90, 105, 120, 135, 150, 165, 180], [.108, .135, .164, .166, .143, .128, .119, .115]); R0 = RS(q) - .010; a = np.radians(t); f = np.linspace(0, 1, 9)[:, None]
    R = R0 + (r1 * e + R0 * (1 - e) - R0) * f; Z = ST(t) + .012 - .016 * f ** 1.6 - .012 * sstep(140, 165, q) * f - .004 * np.sin(np.pi * f) * np.sin(9 * a); P = np.stack([R * np.sin(a), HEAD_Y - R * np.cos(a), Z], -1); w = smooth_grid(drop_arms(body.weights(P.reshape(-1, 3))).reshape(9, 80, NB), 3); pc.cloth(Cloth("foot", P, np.dstack([np.broadcast_to(t / 360, Z.shape), .3 + .1 * np.broadcast_to(f, Z.shape)]), "dhood", w))
    edging(pc, V, F, W, "dhood", .0085, .0075); seam(pc, V, F, W, hv)
    # ---- goggles
    hd = body.headm; H1 = np.broadcast_to(H, (1, NB)); zc = 1.757; ends = {}
    for s in (1, -1):
        ax = unit(np.array([s * .13, -1, .02])); c0 = np.array([s * .0485, 0, zc]); y = body.ray(hd, c0 + [0, -.4, 0], np.array([0, 1.0, 0]), .5)[1]; c0[1] = y - .018; u = unit(np.cross(ax, UP)); w = np.cross(u, ax); n_ = 20 if FAST else 32; fi = 2 * np.pi * np.arange(n_) / n_; rim = lambda r, d: c0 + ax * d + (u * np.cos(fi)[:, None] + w * np.sin(fi)[:, None]) * r
        base = rim(.0432, 0); B0 = []
        for p in base:
            h = hd.ray_cast(Vector(p), Vector(-ax), .075); d = min(np.linalg.norm(np.array(h[0]) - p), .06) + .0008 if h[0] is not None else .055; B0.append(p - ax * d)
        B0 = np.array(B0); L = [B0, B0 * .4 + rim(.0440, 0) * .6, rim(.0405, .0), rim(.0365, .010)]; wb = body.weights(B0); add_rings(pc, np.array(L), "ddark", np.stack([wb, .5 * wb + .5 * H, H1.repeat(n_, 0), H1.repeat(n_, 0)]), "cup")
        lathe(pc, c0, ax, [(.004, .034), (.004, .0398), (.0075, .0410), (.0125, .0400), (.0135, .0365), (.0170, .0362), (.0205, .0350), (.0215, .0320), (.0195, .0295), (.0165, .0288)], H, "steel", seg=36); lathe(pc, c0, ax, [(.0168, .0292), (.0195, .0235), (.0215, .0150), (.0225, .0070), (.0228, .0004)], H, "glass", seg=36)
        ends[s] = c0 + u * np.sign((u * [s, 0, 0]).sum()) * .040 - ax * .004
        for f_ in (.6, 2.2, 3.8, 5.4):
            p = c0 + ax * .0125 + (u * np.cos(f_) + w * np.sin(f_)) * .0382; pc.bead(p, ax, .0022, .0014, H, tag="screw")
    x = np.linspace(-.022, .022, 9); C0 = np.column_stack([x, 0 * x - .05, 0 * x + zc + .004]); p, n, w = hits(hd, C0, np.tile([0, -1.0, 0], (9, 1)), .007, smooth=1.0); w = np.broadcast_to(H, (9, NB)); pc.ribbon(p, n, w, .017, .006, "lea", "dleath", flat=True, tag="bridge"); pc.ribbon(p + n * .0045 + UP * .002, n, w, .006, .005, "plain", tag="bridge")
    tt = np.linspace(50, 310, 90); D = radial(tt); C0 = np.column_stack([0 * tt, 0 * tt + HEAD_Y, 1.760 + .004 * np.cos(np.radians(tt)) + 0 * tt]); p, n, w = hits(hv, C0, D, .0036, smooth=3.0); p = np.vstack([ends[1][None], ends[1] * .55 + p[0] * .45, p, ends[-1] * .55 + p[-1] * .45, ends[-1][None]]); n = np.vstack([n[:1] * .6 + [[.6, -.2, 0]], n[:1], n, n[-1:], n[-1:] * .6 + [[-.6, -.2, 0]]]); w = np.broadcast_to(H, (len(p), NB))
    p, n, w = resample(p, 90, n, w); pc.ribbon(p, unit(n), w, .0185, .0036, "lea", "dleath", flat=True, tag="strap"); i = 47; buckle(pc, p[i] + unit(n[i]) * .003, n[i], p[i + 1] - p[i - 1], H, .018)
    return pc


# ================================================================ WAIST
def satchel(pc, at, th, zc, width=.120, height=.140, depth=.050, leg=.35, seed=1):
    ztop = zc + height / 2; base = max(float(sk_r(th + d, zc)) for d in (-10, 0, 10)) - .008; o = radial(np.array([float(th)]))[0]; s = np.cross(UP, o); w = hip_point(th, 1.0, leg=leg)[2]; p = pol(np.array([float(th)]), np.array([ztop]), np.array([base]))[0]; nv, nu = (12, 30) if FAST else (20, 48)
    A = np.arange(nu) / nu * 2 * np.pi; v = np.linspace(0, 1, nv)[:, None]; sq = lambda x, e: np.sign(x) * np.abs(x) ** e; wd = np.interp(v, [0, .06, .22, .6, 1], [.55, .86, 1.0, .96, .86]) * (1 + .02 * np.sin(5 * v)); dp = np.interp(v, [0, .06, .3, .8, 1], [.35, .8, 1.0, .82, .55])
    Q = p + s * (sq(np.cos(A), .55) * wd * width / 2)[..., None] + o * ((sq(np.sin(A), .65) * .5 + .5) * dp * depth)[..., None] + UP * ((v - 1) * height + .004 * np.cos(2 * A) * (1 - v))[..., None]; add_rings(pc, np.concatenate([Q[:1] * .02 + Q[:1].mean(1, keepdims=True) * .98, Q, Q[-1:] * .02 + Q[-1:].mean(1, keepdims=True) * .98]), "dleath", w, "satchel")
    T, X = np.meshgrid(np.linspace(0, 1, 15), np.linspace(-1, 1, 13), indexing="ij"); yy = np.minimum(T / .30, 1); drop = np.clip((T - .30) / .70, 0, 1) * height * .56 * (1 - .20 * np.abs(X) ** 3); z = .007 * np.sin(np.pi * np.minimum(T / .30, 1) * .5) + .003 - drop
    Q = p + s * (X * width / 2 * (.98 + .04 * yy))[..., None] + o * (.004 + yy * depth * np.interp(drop, [0, height * .3, height], [.60, .92, 1.08]) + .004)[..., None] + UP * z[..., None]; c = Cloth("flap", Q, np.dstack([X * width, T * .15]), "dleath", np.broadcast_to(w, (15, 13, NB)).copy()); n = c.normals(); c.N = n if (n[8:] * o).sum() > 0 else -n; plate(pc, c, .0034, "strap", .0048)
    e = Q[4:, 6] + c.N[4:, 6] * .003; e = np.vstack([e, e[-1] + DOWN * .020 - o * .002, e[-1] + DOWN * .036 - o * .005]); pc.ribbon(e, o, w, .017, .0036, "lea", "dleath", flat=True, tag="strap", taper=[1, 1, 1, 1, .95, .55]); buckle(pc, e[-3] + o * .003, o, DOWN, w, .019)
    for k in (-1, 1):                                       # hangers from the belt
        a = at(th + k * 9, -.004); top = a[0] + a[1] * .003; b = p + s * k * width * .34 + o * depth * .32 + UP * .008; m = 9; t = np.linspace(0, 1, m)[:, None]; q = top * (1 - t) + b * t + o * .006 * np.sin(np.pi * t); W = np.array([a[2] * (1 - x) + w * x for x in np.linspace(0, 1, m)]); q = np.vstack([a[0] + UP * .020 - o * .002, a[0] + UP * .016 + o * .004, q]); W = np.vstack([W[:1], W[:1], W]); pc.ribbon(q, o, W, .014, .0036, "lea", "dleath", flat=True, tag="hanger")


def flask(pc, at, th, zc, r=.046, off=.004, leg=.35):
    o = radial(np.array([float(th)]))[0]; w = hip_point(th, 1.0, leg=leg)[2]; base = max(float(sk_r(th, z)) for z in (zc - r * .5, zc, zc + r)) + off; c = pol(np.array([float(th)]), np.array([zc]), np.array([base + r * .62]))[0]; s = np.cross(UP, o); f = np.linspace(-.5 * np.pi, .40 * np.pi, 15)
    prof = [(r * 1.04 * np.sin(x), max(r * np.cos(x) * (1.0 - .10 * np.sin(x)), .0004)) for x in f] + [(r * 1.12, r * .30), (r * 1.22, r * .31), (r * 1.28, r * .27), (r * 1.36, r * .31), (r * 1.43, r * .27), (r * 1.51, r * .30), (r * 1.58, r * .26), (r * 1.70, r * .25), (r * 1.74, r * .16), (r * 1.75, .0004)]
    lathe(pc, c, UP, prof, w, "dflask", seg=30, squash=.64, out=o, tag="flask"); a = np.linspace(-.42 * np.pi, 1.42 * np.pi, 40); q = c + s * (np.cos(a) * r * 1.0)[:, None] + UP * (np.sin(a) * r * 1.03)[:, None]; pc.ribbon(q, o, w, .0065, .0045, "lea", "dleath", tag="seam")
    n = c + UP * r * 1.18; pc.ribbon(n + (s * np.cos(np.arange(14) / 14 * 2 * np.pi)[:, None] + o * np.sin(np.arange(14) / 14 * 2 * np.pi)[:, None] * .72) * r * .34, UP, w, .005, .005, "lea", "dleath", closed=True, tag="cord")
    for k in (-1, 1):
        b = at(th + k * 5, -.004); t = np.linspace(0, 1, 8)[:, None]; q = (b[0] + b[1] * .004) * (1 - t) + (n + s * k * r * .34) * t; W = np.array([b[2] * (1 - x) + w * x for x in t[:, 0]]); pc.ribbon(np.vstack([b[0] + UP * .022, q]), o, np.vstack([W[:1], W]), .0065, .004, "lea", "dleath", flat=True, tag="cord")


def waist():
    pc = Piece("f_waist_desert"); T = np.linspace(-180, 180, 90 if FAST else 150, endpoint=False); a = np.radians(T)
    g = torso_grid("sashbase", hipR, lambda t: 1.066 + 0 * t, lambda t: 1.222 + 0 * t, .0185, "dochre", nv=14); g.mat = "dend"; g.UV = np.dstack([.02 + 0 * g.UV[..., 0], g.UV[..., 0] * .3]); pc.cloth(g)
    for i, (z, k, p) in enumerate(((1.211, .005, .3), (1.181, -.012, 1.2), (1.150, .011, 2.0), (1.118, -.012, .6), (1.090, .010, 2.6), (1.074, -.004, .2))):      # twisted cloth, wound with a slant
        Z = z + k * np.sin(a + p) + .003 * np.sin(4 * a + i); r = hipR(T, np.minimum(Z, 1.25)) + .0215 + .0016 * np.sin(6 * a + 2 * i); r = gaussian_filter1d(r, 1.2, mode="wrap"); W = hipW(T, np.clip(Z, WZ[0], WZ[-1])); pc.ribbon(pol(T, Z, r), radial(T), W, .042, .0170, "twist", "dtwist", seg=10, closed=True, tag="sash")
    # ---- hanging end on her left
    nv, nu = (30, 12) if FAST else (50, 20); V, U = np.meshgrid(np.linspace(0, 1, nv), np.linspace(-.5, .5, nu), indexing="ij"); Z = .772 + (1.098 - .772) * V; rr = sk_r(33.0, Z) + .015 + .0035 * np.sin(U * 13 + 1) * (1 - V * .6); rr = np.maximum.accumulate(rr[::-1], 0)[::-1]; th = 34 + np.degrees(U * (.128 - .040 * sstep(.75, 1, V)) / rr)
    P = pol(th, Z + .010 * U, rr); c = Cloth("sashend", P, np.dstack([U * .96 + .5, V * .97 + .01]), "dend", skirtW(th, Z, 1), margin=.012, weight_fix=.1); c.on_layers, c.max_off, c.sigma, c.pin_top, c.pin_curve = .009, .014, 6.0, True, sstep(1.09, 1.04, Z[:, 0])

    def end(pc):
        q, n, w = edge_of(c, "hem")[:3]; pc.ribbon(q, n, w, .008, .006, "twist", "dtwist", tag="edge"); q, n, w = resample(q, 8, n, w)
        for x, o, k in zip(q, n, w):
            tassel(pc, x + DOWN * .002, .055, .0075, k)
    CLOTHS.append((pc, c, end))
    # ---- belts
    b1 = belt(pc, 1.152, .040, .0050, .0310, buckle_th=2, buckle_size=1.12, row="lea", mat="dleath", keeper=False, tongue=.215, tongue_th=-37, clear=.022, holes=5); b2 = belt(pc, lambda t: 1.100 + .012 * np.sin(np.radians(t) - .4), .033, .0045, .0305, buckle_th=-16, buckle_size=1.10, holes=4, row="lea", mat="dleath", keeper=False)
    satchel(pc, b2, 66, 1.000, seed=2); satchel(pc, b2, -78, .995); flask(pc, b2, 38, .990, .047, .016); flask(pc, b2, 212, .975, .050, .006, .15); return pc


# ================================================================ HANDS (bracers)
def hands(sg):
    pc = Piece("f_hands_desert." + ("L" if sg > 0 else "R")); c = limb_grid("bracer", "arm", sg, lambda p: .505 + .016 * np.cos(np.radians(p)), .688, lambda v, p: .0062 + .010 * sstep(.22, 0, v) + .0050 * sstep(.86, 1, v), "dleath", nv=26, nu=64); plate(pc, c, .0036, "strap", .0055)
    f = panel_on("flap", c, .06, .95, lambda t: .905 - .02 * t, lambda t: 1.165 + .015 * np.sin(np.pi * t), .0030, "ddark"); plate(pc, f, .0030, "strap", .0045)
    for v in (.36, .80):
        band(pc, c, v, .019, .0052, u0=0, span=1.0, buckle_at=None)
    n = f.N; I = [(i, j) for i in (1, len(f.P) // 2, -2) for j in (1, -2)]; rivets(pc, [f.P[i, j] + n[i, j] * .001 for i, j in I], [n[i, j] for i, j in I], [f.W[i, j] for i, j in I], .0042); return pc


# ================================================================ FEET
def feet(sg):
    pc = Piece("f_feet_desert." + ("L" if sg > 0 else "R")); side = SIDE[sg]
    # ---- cloth wrap round the shin
    cx = lambda z: np.interp(z, [.1, .59], [.156, .119]) * sg
    an = lambda V: np.arctan2((V[:, 0] - cx(V[:, 2])) * sg, -(V[:, 1] + .045))
    def tiers(V, N):
        a = an(V) / (2 * np.pi); t = (V[:, 2] - .11) / .030 + a + .25 * np.sin(2 * np.pi * a * 2 + 1); q = t % 1; return .0045 * (1 - q) * sstep(0, .12, q) + .006 * sstep(.145, .118, V[:, 2])
    V, N, F, W = skin_layer(P0(), "dwrap", lambda V: (V[:, 0] * sg > 0) & (V[:, 2] > .085) & (V[:, 2] < .37), [((0, 0, .335), (0, 0, 1))], lift=.0055, smooth=4, extra=tiers, fine=True, tag="wrap")
    a = an(V); V, F, W = clipf(V, F, V[:, 2] - (.124 + .007 * np.sin(3 * a + 1) + .004 * np.sin(11 * a) + .003 * np.sin(23 * a + 2)), W); per_ = .28; add_round(pc, V, F, "dwrap", W, lambda V: np.column_stack([(an(V) / (2 * np.pi) + .5) * per_, V[:, 2] + .05 * an(V)]), per_, "wrap"); wv = tree((V, F)); edging(pc, V, F, W, "dwrap", .005, .004)
    # ---- cords
    ax = lambda z: np.column_stack([cx(z), 0 * z - .045, z])
    for z0, z1, turns, p0 in ((.288, .176, 1.5, .9), (.288, .176, -1.5, .9), (.282, .268, 1, .9), (.196, .182, -1, .9)):
        t = np.linspace(0, 1, 70); f = 2 * np.pi * (turns * t) + p0 * np.pi / 2 * 1.0; z = z0 + (z1 - z0) * t; D = np.column_stack([sg * np.sin(f), -np.cos(f), 0 * f]); p, n, w = hits(wv, ax(z), D, .0022, .13, 1.2); pc.ribbon(p, n, w, .0088, .0044, "lea", "dleath", seg=6, flat=True, tag="cord")
    o = np.array([sg, .12, 0.0]); h = wv.ray_cast(Vector(ax(np.array([.285]))[0] + o * .13), Vector(-o), .2); k = np.array(h[0]) + unit(o) * .005; w = body.weights(k[None])[0]; pc.bead(k, UP, .0065, .0055, w, "strap", tag="knot")
    for d in ((.10, -.35, -1), (.16, .35, -1)):
        t = np.linspace(0, 1, 7)[:, None]; pc.ribbon(k + np.array([d[0] * sg, d[1], d[2]]) * .042 * t + o * .006 * np.sin(np.pi * t), o, w, .008, .0036, "lea", "dleath", flat=True, tag="tie", taper=[1, 1, .9, .5])
    # ---- sole under the whole foot
    fm = body.mask([side + "Foot", side + "ToeBase"]) > .5; v = body.V[fm & (body.V[:, 2] < .040)][:, :2]; hu = v[ConvexHull(v).vertices]; m = 44 if FAST else 72; q = np.vstack([hu, hu[:1]]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); O = np.column_stack([np.interp(np.arange(m) / m * L[-1], L, q[:, i]) for i in (0, 1)]); O = gaussian_filter1d(O, 1.0, axis=0, mode="wrap")
    t2 = unit(np.roll(O, -1, 0) - np.roll(O, 1, 0)); n2 = np.column_stack([t2[:, 1], -t2[:, 0]]); mid = O.mean(0); n2 = n2 if ((O - mid) * n2).sum() > 0 else -n2; O = O + n2 * .0085; yh, yt = v[:, 1].max(), v[:, 1].min(); xm = lambda y: np.interp(y, *np.array(sorted([(yy, v[np.abs(v[:, 1] - yy) < .014, 0].mean()) for yy in np.linspace(yt + .012, yh - .012, 8)])).T)
    S = np.array([[xm(np.clip(y, yt + .045, yh - .040)), np.clip(y, yt + .045, yh - .040)] for y in O[:, 1]]); rg = lambda f, z: np.column_stack([S + (O - S) * f, np.full(m, z)])
    R = [rg(f, .0035) for f in (.02, .35, .7, .97)] + [rg(1.0, .0010), rg(1.012, -.0045), rg(1.0, -.0105), rg(.97, -.0125)] + [rg(f, -.0125) for f in (.7, .35, .02)]; R = np.array(R); w = body.weights(np.dstack([R[..., :2], np.full(R.shape[:2], .004)]).reshape(-1, 3)).reshape(*R.shape[:2], NB); w = smooth_grid(w, 3, wrap=True); add_rings(pc, R, "dleath", w, "sole"); pc.ribbon(rg(1.012, -.0015), UP * .2 + np.column_stack([n2, 0 * n2[:, 0]]), w[5], .004, .004, "lea", "dleath", closed=True, tag="welt")
    # ---- straps: two broad ones over the foot, one round the ankle, one round the heel's sides
    fo = tree((body.V, [tuple(t) for t in body.T[(body.mask([side + "Foot", side + "ToeBase", side + "Leg"]) > .3)[body.T].all(1)]])); LF = yh - yt
    def over(y0, tilt, width, lift, z0=.004, row="lea", mat="dleath"):
        f = np.radians(np.linspace(-4, 184, 34)); y = y0 + tilt * np.cos(f); C0 = np.column_stack([xm(y), y, 0 * y + .012]); D = np.column_stack([sg * np.cos(f), 0 * f, np.sin(f)]); p, n, w = hits(fo, C0, D, lift, .16, 1.5); ends = np.maximum(p[:, 2], z0); p[:, 2] = ends; pc.ribbon(p, n, w, width, .0044, row, mat, flat=True, tag="strap"); return p, n, w
    over(yt + .078, -.012, .040, .0032); over(yt + .118, .014, .044, .0040); over(yt + .100, .040, .015, .0065)
    f = np.radians(np.linspace(0, 360, 50, endpoint=False)); y0 = -.040; C0 = np.column_stack([0 * f + cx(np.array([.1]))[0], 0 * f + y0, .098 + .010 * np.cos(f)]); D = np.column_stack([sg * np.sin(f), -np.cos(f), 0 * f]); p, n, w = hits(fo, C0, D, .0035, .13, 1.6, closed=True); pc.ribbon(p, n, w, .024, .0044, "lea", "dleath", closed=True, flat=True, tag="ankle")
    f = np.radians(np.linspace(75, 285, 44)); q = np.abs(np.degrees(f) - 180) / 105; C0 = np.column_stack([0 * f + cx(np.array([.1]))[0], 0 * f + y0, .006 + .078 * (1 - q ** 2.0)]); D = np.column_stack([sg * np.sin(f), -np.cos(f), 0 * f]); p, n, w = hits(fo, C0, D, .0032, .13, 1.4); pc.ribbon(p, n, w, .022, .0042, "lea", "dleath", flat=True, tag="heelstrap"); return pc


if __name__ == "__main__":
    run("desert", [("legs", legs), ("chest", chest), ("feet", feet), ("hands", hands), ("head", head), ("waist", waist), ("back", back)],
        ["trim", "steel", "glass", "dband", "dmantle", "dtri", "dcape", "dend", "dochre", "dlinen", "dhood", "dtrou", "dwrap", "dleath", "ddark", "dflask", "dtwist"])
