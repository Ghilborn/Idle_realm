"""Female common clothes 1: rust kerchief knotted at the back (head), laced and patched linen shirt with rolled sleeves (chest), crossed belts with pouch and sacks (waist),
fingerless leather gloves (hands), worn blue trousers with knee patches, gathered below the knee (legs), open-toed sandals with tall strapped leather gaiters (feet).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/common_1.py -- [--fast] [--only=chest,legs]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gear import *
from common_1_tex import SHEET, slit_x, panel_x

TILE.update(shirt=1.0, denim=1.0, kerchief=SHEET, collar=0.43, gleather=0.5)
# strips of the seamless sheets, for ribbons made of that cloth or leather
ROW.update(thong=(0.05, 0.11, 0.06), shirt_strip=(0.30, 0.308, 0.008), denim_strip=(0.215, 0.225, 0.010), kerch_strip=(0.10, 0.114, 0.014))
KNOTZ = 1.748


# ================================================================ helpers
class Surf:
    """a finished cloth surface to lay trims on"""

    def __init__(self, V, F, W):
        self.W, self.F = W, [tuple(int(i) for i in f) for f in F]; self.bv = BVHTree.FromPolygons(np.asarray(V).tolist(), self.F)

    def hit(self, o, d, far=0.6):
        d = unit(d); h = self.bv.ray_cast(Vector(o), Vector(d), far)
        if h[0] is None:
            return None
        n = np.array(h[1]); n = -n if n @ d > 0 else n; return np.array(h[0]), n, self.W[list(self.F[h[2]])].mean(0)

    def path(self, rays, lift=0.0, sm=1.2, inside=False, closed=False):
        """points, normals, weights along rays [(origin, direction)]; inside: the rays start inside the garment"""
        q = [x for x in (self.hit(o, d) for o, d in rays) if x is not None]; P, N, W = (np.array(x) for x in zip(*q)); N = -N if inside else N; m = "wrap" if closed else "nearest"
        P, N, W = (np.column_stack([gaussian_filter1d(a[:, i], sm, mode=m) for i in range(a.shape[1])]) if sm else a for a in (P, N, W)); N = unit(N); return P + N * lift, N, W


def clip_mesh(V, F, W, s):
    """cut a mesh cleanly where s (one number per vertex) changes sign; s > 0 stays"""
    V, W = list(np.asarray(V)), list(np.asarray(W)); s = list(np.asarray(s, float)); cut = {}; out = []

    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in cut:
            t = s[k[0]] / (s[k[0]] - s[k[1]]); cut[k] = len(V); V.append(V[k[0]] * (1 - t) + V[k[1]] * t); W.append(W[k[0]] * (1 - t) + W[k[1]] * t); s.append(0.0)
        return cut[k]
    for f in F:
        if all(s[i] > 0 for i in f):
            out.append(tuple(f)); continue
        if all(s[i] <= 0 for i in f):
            continue
        g = []
        for a, b in zip(f, list(f[1:]) + [f[0]]):
            if s[a] > 0:
                g.append(a)
            if (s[a] > 0) != (s[b] > 0):
                g.append(mid(a, b))
        if len(g) > 2:
            out.append(tuple(g))
    u = np.unique(np.concatenate([list(f) for f in out])); ix = np.full(len(V), -1); ix[u] = np.arange(len(u))
    return np.array(V)[u], [tuple(int(ix[i]) for i in f) for f in out], np.array(W)[u]


def weld(V, F, W):
    """join the points that were doubled for UV seams"""
    _u, i, k = np.unique(np.round(V, 5), axis=0, return_index=True, return_inverse=True); k = np.ravel(k); return V[i], [tuple(int(k[j]) for j in f) for f in F], W[i]


def relax(V, F, k, n):
    """n rounds of smoothing where k (0..1 per point) is over 0; open edges stay"""
    e = {}
    for f in F:
        for a, b in zip(f, list(f[1:]) + [f[0]]):
            e[(min(a, b), max(a, b))] = e.get((min(a, b), max(a, b)), 0) + 1
    E = np.array(list(e)); c = np.array(list(e.values())); k = np.broadcast_to(k, len(V)).copy(); k[E[c == 1].ravel()] = 0; m = np.bincount(E.ravel(), minlength=len(V)).clip(1)
    for _ in range(n):
        S = np.stack([np.bincount(E[:, 0], V[E[:, 1], j], len(V)) + np.bincount(E[:, 1], V[E[:, 0], j], len(V)) for j in range(3)], 1) / m[:, None]; V = V + 0.5 * k[:, None] * (S - V)
    return V


def put(pc, V, F, W, mat, uv, tag):
    """add a mesh with its own UV function; u repeats every 1.0, so faces over the seam are given their own points"""
    U = uv(V); key = {}; v, t, w, nf = [], [], [], []
    for f in F:
        u = U[list(f), 0]; far = u.max() - u.min() > 0.5; g = []
        for i, x in zip(f, u):
            k = (int(i), bool(far and x < 0.5))
            if k not in key:
                key[k] = len(v); v.append(V[i]); w.append(W[i]); t.append((x + k[1], U[i, 1]))
            g.append(key[k])
        nf.append(g)
    pc.add(np.array(v), nf, np.array(t), mat, np.array(w), tag=tag)


def edges(pc, V, F, W, pick, width, height, row, mat, inward=0.0, sm=2.0):
    """roll a hem along every open edge whose middle passes pick(mean point)"""
    for l in loops(F):
        q = V[l]
        if len(l) < 8 or not pick(q.mean(0)):
            continue
        n = max(16, int(np.linalg.norm(np.diff(q, axis=0), axis=1).sum() / 0.007)); q, w = resample(np.vstack([q, q[:1]]), n + 1, np.vstack([W[l], W[l][:1]])); q, w = q[:-1], w[:-1]
        q = np.column_stack([gaussian_filter1d(q[:, i], sm, mode="wrap") for i in range(3)]); pc.ribbon(q, unit(q - q.mean(0)), w, width, height, row, mat, closed=True, tag="hem")


def patch(pc, s, ray, w, h, mat, lift=0.0012, thick=0.0022, seed=1, step=0.013, stitch=0.0030, sl=0.011, sm=0.8):
    """sewn-on patch on surface s: ray(a, b) -> (origin, direction) for a, b in metres from its middle; uneven edge, coarse stitches across it"""
    nv, nu = max(6, int(h / 0.008)), max(6, int(w / 0.008)); r = np.random.default_rng(seed); P, N, W = np.zeros((nv, nu, 3)), np.zeros((nv, nu, 3)), np.zeros((nv, nu, NB)); ws = r.normal(0, 0.0016, 8)
    for i, b in enumerate(np.linspace(-0.5, 0.5, nv)):
        for j, a in enumerate(np.linspace(-0.5, 0.5, nu)):
            x = a * w * (1 - 0.05 * np.cos(b * 3)) + 2 * a * (ws[i % 8]) + 0.0015 * np.sin(b * 9 + seed); y = b * h * (1 - 0.04 * np.sin(a * 3 + seed)) + 2 * b * ws[(j + 3) % 8]; k = s.hit(*ray(x, y)); P[i, j], N[i, j], W[i, j] = k
    P = np.stack([gaussian_filter(P[..., k], sm, mode="nearest") for k in range(3)], -1); N = unit(np.stack([gaussian_filter(N[..., k], 1.2, mode="nearest") for k in range(3)], -1)); P = P + N * (lift + thick)
    c = Cloth("patch", P, np.dstack([np.broadcast_to(np.linspace(0, w, nu), (nv, nu)), np.broadcast_to(np.linspace(0, h, nv)[:, None], (nv, nu))]) * tile(mat) + 0.13 * seed, mat, W); c.N = N; plate(pc, c, thick)
    q, n, ww = (np.concatenate([X[0], X[1:, -1], X[-1, -2::-1], X[-2::-1, 0]], 0) for X in (P, N, W)); mid = P.reshape(-1, 3).mean(0); q, n, ww = spaced(q, step, n, ww); o = unit(n)
    for p, e, k in zip(q, o, ww):
        d = p - mid; d = unit(d - (d @ e) * e); d = unit(d + 0.35 * r.normal() * np.cross(e, d)); u = np.linspace(-0.55, 0.45, 5)[:, None]; pc.ribbon(p + e * (0.0008 - 0.0022 * np.maximum(u, 0) * 2) + d * u * sl, e, k, stitch, 0.0026, "cord", seg=6, tag="stitch")
    return c


def lace(pc, a, b, lift, width=0.0042, n=9):
    """cord from surface point a to b, each (p, normal, weights), arched by lift"""
    u = np.linspace(0, 1, n)[:, None]; o = unit(a[1] + b[1]); pc.ribbon(a[0] * (1 - u) + b[0] * u + o * (0.0022 + lift * np.sin(np.pi * u)), o, a[2] * (1 - u) + b[2] * u, width, width * 0.85, "cord", seg=7, tag="lace")


# ================================================================ LEGS
LZ = [0.10, 0.594, 1.106]
leg_c = lambda z: (np.interp(z, LZ, [0.156, 0.119, 0.111]), np.interp(z, LZ, [-0.040, -0.055, -0.079]))
EASE = PchipInterpolator([0.38, 0.420, 0.448, 0.485, 0.54, 0.61, 0.75, 0.90, 1.00, 1.08, 1.135, 1.22], [0.0035, 0.0035, 0.017, 0.030, 0.022, 0.015, 0.017, 0.019, 0.017, 0.013, 0.0090, 0.0090])      # trousers off the skin


def leg_ph(V):
    """angle round the leg: 0 front, 90 outside, 180 back, -90 inside"""
    cx, yc = leg_c(V[:, 2]); return np.degrees(np.arctan2(np.abs(V[:, 0]) - cx, -(V[:, 1] - yc)))


def leg_out(sg, ph, z):
    """ray from outside to the middle of the leg at angle ph, height z"""
    cx, yc = leg_c(z); a = np.radians(ph); d = np.array([sg * np.sin(a), -np.cos(a), 0]); return np.array([sg * cx, yc, z]) + d * 0.13, -d


def trouser_mesh():
    def extra(V, N):
        z = V[:, 2]; ph = np.radians(leg_ph(V)); th = np.radians(angle_of(V)); e = EASE(z) - 0.0035; inner = sstep(0.2, 0.9, -np.sin(ph)) * sstep(1.0, 0.93, z); e = e * (1 - 0.15 * inner)
        low = sstep(0.68, 0.55, z) * sstep(0.425, 0.465, z); e = e + 0.0050 * low * pipe(2 * np.pi * (z / 0.047 + 0.35 * np.sin(ph + 0.6) + 0.22 * np.sin(2 * ph + 9 * z)), 0.08) + 0.0035 * sstep(0.53, 0.45, z) * sstep(0.41, 0.45, z) * np.sin(13 * ph + 4 * np.sin(z * 30))
        up = sstep(1.13, 1.09, z) * sstep(0.97, 1.08, z); e = e + 0.0030 * up * (pipe(34 * th + 1.5 * np.sin(4 * th), 0.06)); mid = sstep(0.60, 0.70, z) * sstep(1.02, 0.92, z)
        seat = sstep(0.0, -0.6, np.cos(ph)); return e + mid * 0.0030 * np.sin(2 * np.pi * (z / 0.085 + 0.55 * np.cos(ph + 0.8)) + 0.7) * (0.6 + 0.9 * seat)
    V, N, F, W = skin_layer(Piece("tmp"), "denim", lambda V: (V[:, 2] > 0.36) & (V[:, 2] < 1.24) & (body.arm_w < 0.02), [((0, 0, 0.392), (0, 0, -1)), ((0, 0, 1.205), (0, 0, 1))], 0.0035, 9, extra, under=False)
    k = (V[:, 2] < 0.945) & (V[:, 2] > 0.5); s = np.where(V[:, 0] >= 0, 1, -1); V[k, 0] = s[k] * np.maximum(np.abs(V[k, 0]), 0.0005)
    z = V[:, 2]; th = angle_of(V); rn = np.hypot(V[:, 0], V[:, 1] - cy(z)); up = sstep(1.115, 1.145, z); f = (rn + up * np.maximum(hipR(th, np.maximum(z, 1.0)) + 0.0090 - rn, 0)) / np.maximum(rn, 1e-6); V[:, 0] *= f; V[:, 1] = cy(z) + (V[:, 1] - cy(z)) * f
    for _ in range(2):                                             # last word: never inside the skin, also where the thighs meet
        d, n, _q = B.signed(body.bvh, V); V = V + n * np.clip(0.0045 + 0.0085 * sstep(0.68, 0.80, V[:, 2]) * sstep(1.0, 0.94, V[:, 2]) + 0.007 * np.exp(-((np.abs(V[:, 0]) - 0.019) ** 2 + (V[:, 1] + 0.0955) ** 2 + (V[:, 2] - 0.898) ** 2) / (2 * 0.02 ** 2)) - d, 0, 0.02)[:, None] * sstep(0.44, 0.50, V[:, 2])[:, None]
    LAYERS.append((V.copy(), F, W)); return V, N, F, W


def legs():
    pc = Piece("f_legs_common_1"); V, N, F, W = trouser_mesh(); s = Surf(V, F, W)
    def uv(V):
        ph = leg_ph(V); return np.column_stack([((ph + 90) % 360) / 360, V[:, 2] - 0.30])
    for sg in (1, -1):                                             # each leg by itself: the sheet is mirrored in the middle
        cx = np.array([V[list(f), 0].mean() for f in F]); G = [f for f, x in zip(F, cx) if x * sg > 0]; put(pc, V, G, W, "denim", uv, "trousers")
    edges(pc, V, F, W, lambda c: c[2] > 1.1, 0.0085, 0.0070, "denim_strip", "denim"); edges(pc, V, F, W, lambda c: c[2] < 0.5, 0.0075, 0.0050, "denim_strip", "denim")
    front = lambda x, z: (np.array([x, -0.5, z]), np.array([0, 1.0, 0]))
    for sg in (1, -1):                                             # knee patches
        patch(pc, s, lambda a, b, sg=sg: leg_out(sg, 3 + np.degrees(a / 0.080), 0.572 + b), 0.104, 0.142, "gleather", thick=0.0026, seed=3 + sg, step=0.0135, sm=1.3)
    # fly: stitched flap, dark slit, crossed cord
    t = np.linspace(0, 1, 40); fx = 0.033 * np.sign(t - 0.5) * np.minimum(1, np.abs(t - 0.5) / 0.16) ** 0.55; fz = 1.128 - 0.105 * np.minimum(1, (0.5 - np.abs(t - 0.5)) / 0.36) ** 0.8
    P, n, w = s.path([front(x, z) for x, z in zip(fx, fz)], 0.0006, 1.0); pc.ribbon(P, n, w, 0.0030, 0.0022, "thong", "hide", seg=6, tag="fly_seam")
    P, n, w = s.path([front(0, z) for z in np.linspace(1.130, 1.000, 22)], 0.0002, 1.0); pc.ribbon(P, n, w, 0.0045, 0.0018, "thong", "leather2", seg=6, tag="fly_slit", taper=[1, 1, 1, 0.6, 0.3])
    e = {(i, k): s.hit(*front(k * 0.0165, z)) for i, z in enumerate((1.122, 1.100, 1.078, 1.056, 1.036)) for k in (1, -1)}
    for i in range(0, 4):
        lace(pc, e[i, 1], e[i + 1, -1], 0.0035, 0.0046); lace(pc, e[i, -1], e[i + 1, 1], 0.0012, 0.0046)
    for q in e.values():
        pc.torus(q[0] + q[1] * 0.0012, q[1], 0.0036, 0.0013, q[2], seg=10, ring=5, row="cord", tag="eyelet")
    P, n, w = s.path([(np.array([0, 0.4, z]), np.array([0, -1.0, 0])) for z in np.linspace(1.135, 0.985, 24)], 0.0004, 1.5); pc.ribbon(P, n, w, 0.0034, 0.0024, "thong", "hide", seg=6, tag="back_seam")
    for i in range(5):                                             # a mended tear on her right thigh
        a = s.hit(*leg_out(-1, 34 + 5.2 * i, 0.838 + 0.002 * (i % 2))); b = s.hit(*leg_out(-1, 34 + 5.2 * i + 0.8, 0.820 - 0.003 * (i % 3))); lace(pc, a, b, 0.0004, 0.0032, 5)
    P, n, w = s.path([leg_out(-1, x, 0.829) for x in np.linspace(31, 58, 12)], 0.0004, 1.0); pc.ribbon(P, n, w, 0.0030, 0.0020, "cord", seg=6, tag="mend")
    return pc


# ================================================================ CHEST
NC = np.array([0.0, -0.020, 1.500])                                 # the neckline is written as a rise angle seen from here, round the neck
rise = per([0, 14, 30, 50, 75, 100, 130, 155, 180], [2.0, 5.5, 13.5, 27.0, 41.0, 45.0, 46.0, 47.0, 47.5])


def chest():
    pc = Piece("f_chest_common_1"); shell = torso_shell(1.08, 1.58)

    def sleeve(V, N):
        x = np.abs(V[:, 0]); ph = np.arctan2(-(V[:, 1] + 0.024), V[:, 2] - 1.515); un = 0.5 - 0.5 * np.cos(ph); env = np.sin(np.pi * np.clip((x - 0.165) / 0.345, 0, 1)) ** 0.65
        e = env * (0.0125 + 0.012 * un * sstep(0.27, 0.38, x)) * (1 - 0.75 * un * sstep(0.31, 0.20, x)); k = env * sstep(0.20, 0.30, x)
        return 0.0015 + e + k * (0.0042 * pipe(2 * np.pi * (x / 0.062 + 0.45 * np.cos(ph - 0.7) + 0.15 * np.sin(3 * ph)), 0.08) + 0.0025 * np.sin(7 * ph + 18 * x))
    V, N, F, W = skin_layer(Piece("tmp"), "shirt", lambda V: (V[:, 2] > 1.05) & (V[:, 2] < 1.66) & (np.abs(V[:, 0]) < 0.52), [((0, 0, 1.085), (0, 0, -1)), ((0.488, 0, 0), (1, 0, 0)), ((-0.488, 0, 0), (-1, 0, 0))], 0.0055, 7, sleeve, under=False)
    # the trunk hangs from the bust and shoulder blades and blouses over the waistband
    th, z = angle_of(V), V[:, 2].copy(); at = np.abs(th); a = np.radians(th); R0 = shell(th, z) + 0.0085; line = hipR(th, 0 * z + 1.205) + 0.012 + (shell(th, 0 * z + 1.41) + 0.007 - hipR(th, 0 * z + 1.205) - 0.012) * np.clip((z - 1.21) / 0.20, 0, 1)
    Rt = np.maximum(R0, 0.28 * R0 + 0.72 * line) + 0.015 * np.exp(-((z - 1.238) / 0.024) ** 2); g = sstep(1.42, 1.25, z)
    Rt = Rt + g * (0.0040 * pipe(23 * a + 1.3 * np.sin(3 * a) + 6 * z, 0.07) + 0.0045 * np.sin(7 * a + 1 + 5 * z)) + 0.0022 * (1 - g) * np.sin(11 * a + 7 * z)
    tuck = hipR(th, np.minimum(z, 1.25)) + 0.0025; q = sstep(1.206, 1.230, z); Rt = tuck * (1 - q) + Rt * q
    k = np.maximum.reduce([sstep(1.465, 1.385, z), sstep(46, 28, at) * sstep(1.525, 1.475, z), sstep(122, 145, at) * sstep(1.55, 1.49, z)]) * sstep(0.215, 0.175, np.abs(V[:, 0]))
    rn = np.hypot(V[:, 0], V[:, 1] - cy(z)); r2 = rn * (1 - k) + np.maximum(Rt, 0) * k; f = r2 / np.maximum(rn, 1e-6); V[:, 0] *= f; V[:, 1] = cy(z) + (V[:, 1] - cy(z)) * f; V[:, 2] -= 0.010 * np.exp(-((z - 1.236) / 0.014) ** 2) * k; V = relax(V, F, k, 4)
    d, n, _q = B.signed(body.bvh, V); V = V + n * np.clip(0.0025 - d, 0, 0.02)[:, None]
    whole = Surf(V, F, W); front = lambda x, z: (np.array([x, -0.5, z]), np.array([0, 1.0, 0]))
    D = V - NC; ph = np.degrees(np.arctan2(D[:, 0], -D[:, 1])); el = np.degrees(np.arctan2(D[:, 2], np.hypot(D[:, 0], D[:, 1]))); s = np.radians(rise(ph) - el) * 0.12
    sx = np.array([slit_x(x) for x in V[:, 2]]); m = (V[:, 1] < cy(V[:, 2]) - 0.03) & (V[:, 2] > 1.405) & (np.abs(V[:, 0]) < 0.12); s = np.where(m, np.minimum(s, np.abs(V[:, 0]) - sx - 0.001), s)
    V, F, W = clip_mesh(V, F, W, s); LAYERS.append((V.copy(), F, W))
    ax = np.array([np.abs(V[list(f), 0]).mean() - 0.05 * sstep(1.50, 1.44, V[list(f), 2].mean()) for f in F]); ARM = 0.176                       # sleeve and trunk have their own unrolled sheets, meeting under the shoulder seam
    put(pc, V, [f for f, x in zip(F, ax) if x < ARM], W, "shirt", lambda V: np.column_stack([angle_of(V) / 360 + 0.5, V[:, 2] - 0.4]), "shirt")
    for sg in (1, -1):
        cx = np.array([V[list(f), 0].mean() * sg for f in F]); put(pc, V, [f for f, x, c in zip(F, ax, cx) if x >= ARM and c > 0], W, "shirt", lambda V, sg=sg: np.column_stack([np.degrees(np.arctan2(V[:, 1] + 0.024, V[:, 2] - 1.515)) / 360 + 0.5, np.abs(V[:, 0]) * 1.0 + 0.3 * sg]) * np.array([1.0, 1.0]), "sleeve")
    edges(pc, V, F, W, lambda c: c[2] < 1.2, 0.0070, 0.0045, "shirt_strip", "shirt")
    # ---- embroidered neckline
    phs = np.linspace(15, 345, 130); band = 0.026; nr = 7; P, Nn, Ww = np.zeros((nr, len(phs), 3)), np.zeros((nr, len(phs), 3)), np.zeros((nr, len(phs), NB))
    for j, p in enumerate(phs):
        a = np.radians(p); e = np.radians(np.linspace(float(rise(p)) + 1.5, float(rise(p)) - 26, 34)); q, n, w = whole.path([(NC, np.array([np.sin(a) * np.cos(x), -np.cos(a) * np.cos(x), np.sin(x)])) for x in e], 0, 0.8, inside=True)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); t = np.linspace(band, 0, nr); P[:, j], Nn[:, j], Ww[:, j] = (np.column_stack([np.interp(t, L, X[:, i]) for i in range(X.shape[1])]) for X in (q, n, w))
    P, Nn, Ww = (gaussian_filter1d(X, 1.5, axis=1, mode="nearest") for X in (P, Nn, Ww)); Nn = unit(Nn); P = P + Nn * 0.0036; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[nr // 2], axis=0), axis=1))]) * 4.8
    c = Cloth("neckband", P, np.dstack([np.broadcast_to(L, (nr, len(phs))), np.broadcast_to(np.linspace(0.004, 0.246, nr)[:, None], (nr, len(phs)))]), "collar", Ww); c.N = Nn; plate(pc, c, 0.0026)
    for i in (0, -1):
        pc.ribbon(P[i] + Nn[i] * 0.0004, Nn[i], Ww[i], 0.0048, 0.0040, "thong", "hide", tag="neck_piping")
    # ---- shield panel beside the slit, in two halves that meet below it
    zs = np.linspace(1.3505, 1.512, 36 if not FAST else 28)
    for sg in (1, -1):
        G = np.zeros((len(zs), 8, 3)); Gn, Gw, Gu = np.zeros_like(G), np.zeros((len(zs), 8, NB)), np.zeros((len(zs), 8, 2))
        for i, z_ in enumerate(zs):
            for j, t in enumerate(np.linspace(0, 1, 8)):
                x = sg * (slit_x(z_) + (panel_x(z_) - slit_x(z_)) * t); G[i, j], Gn[i, j], Gw[i, j] = whole.hit(*front(x, z_)); Gu[i, j] = 0.25 + x * 4800 / 2048, (276 + (z_ - 1.33) * 4000) / 1024
        Gn = unit(np.stack([gaussian_filter(Gn[..., k], 1.5, mode="nearest") for k in range(3)], -1)); G = G + Gn * 0.0054; c = Cloth("shield", G, Gu, "collar", Gw); c.N = Gn; plate(pc, c, 0.0030)
        for q, n, w in ((G[:, -1], Gn[:, -1], Gw[:, -1]), (G[zs > 1.400][:, 0], Gn[zs > 1.400][:, 0], Gw[zs > 1.400][:, 0]), (G[-1], Gn[-1], Gw[-1])):
            pc.ribbon(q + n * 0.0004, n, w, 0.0046, 0.0040, "thong", "hide", tag="shield_piping")
        ey = [whole.hit(*front(sg * (slit_x(z_) + 0.0085), z_)) for z_ in (1.492, 1.470, 1.448, 1.427)]; ey = [(p + n * 0.0056, n, w) for p, n, w in ey]
        for p, n, w in ey:
            pc.torus(p + n * 0.0006, n, 0.0042, 0.0015, w, seg=12, ring=5, row="cord", tag="eyelet")
        if sg > 0:
            left = ey
        else:
            for i in range(3):
                lace(pc, left[i], ey[i + 1], 0.0040); lace(pc, ey[i], left[i + 1], 0.0012)
        t = np.linspace(0, 1, 26); xx = sg * (slit_x(1.492) + 0.0085 + 0.012 * np.minimum(1, t * 5) + 0.004 * np.sin(4 * t)); zz = 1.492 - (0.150 if sg > 0 else 0.140) * t                  # hanging ends with a knot
        q, n, w = whole.path([front(x, y) for x, y in zip(xx, zz)], 0.0080, 1.5); pc.ribbon(q, n, w, 0.0044, 0.0040, "cord", seg=7, tag="lace_end"); pc.bead(q[-1], DOWN, 0.0052, 0.0062, w[-1], "cord", tag="lace_end")
    x_ = np.linspace(-1, 1, 11); z_ = np.linspace(1.395, 1.448, 8); G = np.zeros((8, 11, 3))                                                              # cloth behind the foot of the slit, over the underwear
    for i, h in enumerate(z_):
        for j, t in enumerate(x_):
            G[i, j] = whole.hit(*front(t * (slit_x(h) + 0.012), h))[0] + np.array([0, 0.0035, 0])
    pc.cloth(Cloth("slit_lining", G, np.dstack([np.broadcast_to(0.4 + 0.03 * x_, (8, 11)), np.broadcast_to(z_[:, None] - 0.4, (8, 11))]), "shirt", body.weights(G.reshape(-1, 3)).reshape(8, 11, NB)))
    # ---- patches: her left side in front, her left sleeve in front, her right sleeve behind
    patch(pc, whole, lambda a, b: front(0.098 + a, 1.300 + b), 0.060, 0.094, "linen", seed=5, step=0.013)
    patch(pc, whole, lambda a, b: (np.array([0.365 + a, -0.5, 1.535 + b]), np.array([0, 1.0, 0])), 0.060, 0.050, "linen", seed=6, step=0.013)
    patch(pc, whole, lambda a, b: (np.array([-0.375 + a, 0.4, 1.520 + b]), np.array([0, -1.0, 0])), 0.082, 0.068, "linen", seed=7, step=0.013)
    # ---- rolled cuffs and the shoulder seam
    for sg in (1, -1):
        ay, az, ring, axis_out = arm_tools(sg); nu = 72 if not FAST else 48; phi = np.arange(nu) / nu * 360
        prof = np.array([(0.520, 0.0035), (0.528, 0.0080), (0.5305, 0.0145), (0.525, 0.0200), (0.511, 0.0225), (0.500, 0.0205), (0.4955, 0.0165), (0.4910, 0.0225), (0.482, 0.0285), (0.466, 0.0300), (0.450, 0.0275), (0.442, 0.0205), (0.446, 0.0100)])
        X = prof[:, :1] + 0.006 * np.cos(np.radians(phi))[None] + 0.0035 * np.sin(np.radians(2 * phi + 50 * sg))[None]; Of = prof[:, 1:] * (1 + 0.10 * np.sin(np.radians(3 * phi + 40)) + 0.10 * np.sin(np.radians(8 * phi + 9 * sg)))[None] + np.where(prof[:, 1:] > 0.012, 0.004 * (0.5 - 0.5 * np.cos(np.radians(phi)))[None], 0)
        P = ring(X, np.broadcast_to(phi, X.shape), Of); w = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(len(prof), nu, NB), 4, wrap=True); Lv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1))])
        pc.cloth(Cloth("cuff", P, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 0.36, (len(prof), nu + 1)), np.broadcast_to(0.55 + Lv[:, None], (len(prof), nu + 1))]), "shirt", w, wrap=True))
        rays = []
        for p in np.linspace(-118, 118, 60):
            a = np.radians(p); x = 0.178 + 0.012 * np.cos(a) ** 2; o = np.array([sg * x, -0.021, 1.538]); rays.append((o, np.array([0.0, -np.sin(a), np.cos(a)])))
        q, n, w = whole.path(rays, 0.0006, 2.0, inside=True); pc.ribbon(q, n, w, 0.0060, 0.0034, "shirt_strip", "shirt", tag="shoulder_seam", taper=[0.2, 1, 1, 1, 1, 1, 1, 0.2])
    return pc


# ================================================================ WAIST
def waist():
    pc = Piece("f_waist_common_1"); R = lambda t, z: hipR(t, z) + EASE(np.asarray(z, float)); lo1 = lambda t: 1.122 - 0.036 * np.cos(np.radians(t - 82))
    low = belt(pc, lo1, 0.032, 0.0048, 0.0072, R, "thong", "leather", buckle_th=None); at = belt(pc, 1.166, 0.040, 0.0055, 0.0100, R, "thong", "leather", buckle_th=1.0, buckle_size=1.12, tongue=0, holes=3)
    # the loose end of the main belt: through its keeper, on to her left, a little low, pointed
    t = np.linspace(4, 47, 40); k = [at(a, -0.012 * sstep(18, 47, a)) for a in t]; P, O, W = (np.array(x) for x in zip(*k)); P = P + O * (0.0036 + 0.002 * sstep(35, 47, t))[:, None]; pc.ribbon(P, O, W, 0.038, 0.0050, "thong", "leather", flat=True, seg=10, tag="belt_end", taper=[1] * 15 + [0.9, 0.12])
    q, o, w = at(20, -0.001); pc.ribbon(np.array([q + o * 0.006 + UP * 0.040 * x for x in np.linspace(-0.66, 0.66, 7)]), o, w, 0.013, 0.0045, "thong", "gleather", flat=True, tag="keeper")
    for a in (11, 27, 36):
        q, o, w = at(a, -0.012 * float(sstep(18, 47, a))); pc.torus(q + o * 0.0066, o, 0.0036, 0.0012, w, seg=10, ring=4, tag="eyelet")
    # third strap: rises from the pouch on her right and goes under the main belt
    t = np.linspace(-78, 34, 50); zz = 1.104 + 0.052 * sstep(-70, 40, t) ** 0.9; r = R(t, zz) + 0.0045; r = gaussian_filter1d(r, 2, mode="nearest"); pc.ribbon(pol(t, zz, r), radial(t), hipW(t, zz), 0.028, 0.0042, "thong", "leather", flat=True, tag="under_strap")
    # hanging strap with a brass tip, looped over the belt on her left
    T = 30.0; zz = np.linspace(1.190, 0.985, 34); tt = np.full(34, T); rb = R(tt, np.maximum(zz, 0.98)) + np.where(zz > 1.142, 0.0225, 0.0185); rb = np.maximum.accumulate(rb); rb = gaussian_filter1d(rb, 1.5, mode="nearest"); rb[0] -= 0.010; f = sstep(1.12, 0.99, zz)[:, None] * 0.65
    P, W = pol(tt, zz, rb), hipW(tt, zz) * (1 - f) + skirtW(tt, zz, 1) * f; pc.ribbon(P, radial(tt), W, 0.030, 0.0048, "thong", "leather", flat=True, tag="hang_strap", taper=[1] * 14 + [0.9, 0.35]); pc.ribbon(P[-9:] + radial(tt[-9:]) * 0.0004, radial(tt[-9:]), W[-9:], 0.0325, 0.0068, "plain", flat=True, tag="strap_tip", taper=[1, 1, 1, 0.9, 0.40])
    # leather pouch on her right hip, two hangers, strap and buckle
    p, o, w = hip_point(-68, 1.112, 0.020, 0.25); s = np.cross(UP, o); wd, ht, dp = 0.118, 0.128, 0.046; pouch(pc, p, o, w, wd, ht, dp, "leather", "leather")
    for k in (-0.36, 0.36):
        b, bo, bw = at(-68 + (22 if k > 0 else -20), 0.022); a = p + s * k * wd + o * 0.012; u = np.linspace(0, 1, 9)[:, None]; pts = b * (1 - u) + a * u + o * 0.010 * np.sin(np.pi * u) + bo * 0.004; pc.ribbon(pts, o, bw * (1 - u) + w * u, 0.017, 0.0040, "thong", "leather", flat=True, tag="hanger")
    y = np.linspace(0, 1, 14); c = p + o * (dp * 1.05 + 0.0075) + DOWN * 0.030; pts = c + DOWN * (y * 0.088)[:, None] + o * np.where(y > 0.55, -0.004, 0.0)[:, None]; strap(pc, pts, np.broadcast_to(o, pts.shape), np.broadcast_to(w, (14, NB)), 0.016, 0.0036, 0.60)
    # big canvas sack on her left hip, small leather purse behind on her right
    def bag(p, o, w, wdt, H, dep, mat):
        """soft sack: folds run from the tie into the belly, an open ruffle stands above it"""
        c = p + o * dep * 0.42; r = wdt / 2; pf = smooth_prof([(H, 0.002), (H * 0.985, r * 0.50), (H * 0.86, r * 0.93), (H * 0.62, r), (H * 0.34, r * 0.84), (H * 0.12, r * 0.52), (0, r * 0.36), (-H * 0.06, r * 0.50), (-H * 0.15, r * 0.74), (-H * 0.21, r * 0.80)], 30)
        fo = lambda h, a: 1 + (0.17 * float(sstep(0.35, 0.74, h)) + 0.03) * float(pipe(11 * a + 0.9 * np.sin(2 * a), 0.08)) + 0.05 * np.sin(3 * a + 4 * h) * float(sstep(1.0, 0.6, h)) + 0.05 * np.sin(2 * a + 1) * float(sstep(0.86, 1.0, h))
        lathe(pc, c, DOWN, pf, w, mat, 66, dep / wdt, o, fo, "sack"); lathe(pc, c, DOWN, [(-H * 0.21, r * 0.785), (-H * 0.08, r * 0.45), (0, r * 0.20), (0.001, 0.0005)], w, mat, 66, dep / wdt, o, lambda h, a: fo(1.0, a) * (1 - h) + h, "sack_in")
        a = np.arange(24) / 24 * 2 * np.pi; s = np.cross(UP, o); q = s * np.cos(a)[:, None] + o * np.sin(a)[:, None] * dep / wdt
        for dz in (-0.0035, 0.0035):
            pc.ribbon(c + q * r * 0.40 + UP * dz, q, w, 0.0070, 0.0066, "cord", closed=True, tag="tie")
        for k, ln in ((-1, 0.040), (1, 0.062)):
            u = np.linspace(0, 1, 10)[:, None]; pc.ribbon(c + o * r * 0.42 * dep / wdt + s * k * (0.006 + 0.020 * u) + o * (0.006 + dep * 0.36 * np.sin(u * 1.6)) * np.sqrt(u) + DOWN * ln * u ** 1.5, o, w, 0.0052, 0.0050, "cord", seg=6, tag="tie")

    def hung(th, zneck, wdt, hgt, dep, mat, off):
        p, o, w = hip_point(th, zneck, off, 0.12); bag(p, o, w, wdt, hgt, dep, mat); s = np.cross(UP, o)
        for k in (-1, 1):
            b, bo, bw = at(th + 7 * k, -0.012); u = np.linspace(0, 1, 9)[:, None]; e = p + o * dep * 0.30 + s * k * wdt * 0.17; pc.ribbon(b * (1 - u) + e * u + o * 0.006 * np.sin(np.pi * u), o, bw * (1 - u) + w * u, 0.0060, 0.0055, "cord", seg=7, tag="sack_cord")
    hung(78, 1.098, 0.118, 0.200, 0.088, "linen", 0.028); hung(-146, 1.118, 0.092, 0.118, 0.070, "hide", 0.026)
    # knotted thongs hanging in front on her right, and a short tie on the low belt
    def cord(th, z0, ln, lift, leg, sway):
        zz = np.linspace(z0, z0 - ln, 26); tt = th + sway * np.linspace(0, 1, 26); r = np.maximum.accumulate(R(tt, np.maximum(zz, 0.97)) + lift); r = gaussian_filter1d(r, 1.5, mode="nearest"); f = sstep(1.11, 0.98, zz)[:, None] * leg; w = hipW(tt, np.maximum(zz, 0.90)) * (1 - f) + skirtW(tt, np.maximum(zz, 0.88), 1 if th > 0 else -1) * f; P = pol(tt, zz, r)
        pc.ribbon(P, radial(tt), w, 0.0052, 0.0050, "cord", seg=7, tag="thong"); pc.bead(P[-3], DOWN, 0.0058, 0.0070, w[-3], "cord", tag="thong")
    cord(-30, 1.150, 0.205, 0.0165, 0.7, 1.5); cord(-26, 1.150, 0.180, 0.0165, 0.7, -1.0)
    for z_, r_ in ((1.146, 0.0085), (1.128, 0.0095), (1.110, 0.0085)):
        t = -28.0; q = pol(np.array(t), np.array(z_), R(t, z_) + 0.0165); pc.torus(q, radial(t) + 0.3 * UP, r_, 0.0030, hipW(np.array(t), np.array(z_)), seg=14, ring=6, row="cord", stretch=(UP, 1.25), tag="thong_loop")
    q, o, w = low(54); pc.ribbon(np.array([q + UP * 0.032 * x + o * 0.0015 for x in np.linspace(-0.68, 0.68, 7)]), o, w, 0.0070, 0.0050, "cord", tag="tie"); cord(57, 1.090, 0.055, 0.0180, 0.2, 4.0)
    return pc


# ================================================================ HANDS
def hands(sg):
    side = SIDE[sg]; pc = Piece(f"f_hands_common_1.{'L' if sg > 0 else 'R'}")
    def extra(V, N):
        x = np.abs(V[:, 0]); return 0.0045 * sstep(0.690, 0.645, x) + 0.0011 * np.sin(2 * np.pi * x / 0.017 + 9 * V[:, 1] / 0.05) * sstep(0.76, 0.70, x) + 0.0006
    V, N, F, W = skin_layer(Piece("tmp"), "gleather", lambda V: V[:, 0] * sg > 0.62, [((sg * 0.642, 0, 0), (-sg, 0, 0))], 0.0028, 2, extra, under=False)
    s = np.full(len(V), 0.02)
    for f, cut in (("Index", 0.022), ("Middle", 0.022), ("Ring", 0.022), ("Pinky", 0.013), ("Thumb", 0.036)):
        w = sum(W[:, body.bi[f"{side}Hand{f}{i}"]] for i in (1, 2, 3)); hb = [B.turn(B.FORWARD, [np.array(body.rig.matrix_world @ body.rig.data.bones[f"{B.PRE}{side}Hand{f}{i}"].head_local)])[0] for i in (1, 2, 3)]; d = unit(hb[2] - hb[0]); m = w > 0.35; s[m] = np.minimum(s[m], cut - (V[m] - hb[0]) @ d)
    V, F, W = clip_mesh(V, F, W, s); add_boxed(pc, V, F, "gleather", W, "glove"); g = Surf(V, F, W)
    edges(pc, V, F, W, lambda c: c[0] * sg > 0.75, 0.0036, 0.0030, "thong", "gleather", sm=1.0); edges(pc, V, F, W, lambda c: c[0] * sg < 0.70, 0.0060, 0.0050, "thong", "gleather")
    ay, az, ring, _ = arm_tools(sg)
    for x0, tl, wd, lf in ((0.6640, 0.004, 0.017, 0.0010), (0.6800, -0.006, 0.016, 0.0024), (0.6975, 0.005, 0.015, 0.0010)):       # leather wound round the wrist
        rays = []
        for p in np.arange(48) * 7.5:
            a = np.radians(p); x = x0 + tl * np.sin(a); o = np.array([sg * x, ay(x), az(x)]); d = np.array([0, -np.sin(a), np.cos(a)]); rays.append((o + d * 0.09, -d))
        q, n, w = g.path(rays, lf, 1.5, closed=True); pc.ribbon(q, n, w, wd, 0.0032, "thong", "gleather", closed=True, flat=True, tag="wrap")
    for a, b in (((0.704, -0.036), (0.802, -0.092)), ((0.716, -0.024), (0.812, -0.066))):                                             # and slanting over the back of the hand
        u = np.linspace(0, 1, 18); q, n, w = g.path([(np.array([sg * (a[0] + (b[0] - a[0]) * t), a[1] + (b[1] - a[1]) * t, 1.62]), DOWN) for t in u], 0.0008, 1.5); pc.ribbon(q, n, w, 0.0165, 0.0030, "thong", "gleather", flat=True, tag="wrap", taper=[0.6, 1, 1, 1, 1, 0.6])
    return pc


# ================================================================ FEET
def feet(sg):
    pc = Piece(f"f_feet_common_1.{'L' if sg > 0 else 'R'}"); tmp = Piece("tmp")
    def extra(V, N):
        z = V[:, 2]; ph = np.radians(leg_ph(V)); up = sstep(0.115, 0.15, z); return up * (0.0012 + 0.0022 * pipe(2 * np.pi * (z / 0.056 + 0.30 * np.sin(ph + 1) + 0.12 * np.sin(3 * ph)), 0.1) * sstep(0.40, 0.33, z)) + 0.0065 * sstep(0.33, 0.40, z)
    V, N, F = boot(tmp, sg, 0.442, "leather", "leather2", 0.0055, 0.012, extra); W = body.weights(V); ph = leg_ph(V); x = np.abs(V[:, 0]); back = np.minimum(np.abs(ph), 180 - np.abs(ph))
    s = 0.436 - 0.026 * np.exp(-(back / 9.0) ** 2) - V[:, 2]; toe = -0.183 + 0.016 * ((x - 0.190) / 0.055) ** 2 + 0.007 * np.exp(-((x - 0.176) / 0.007) ** 2); s = np.where(V[:, 2] < 0.12, np.minimum(s, V[:, 1] - toe), s)
    V, F, W = clip_mesh(V, F, W, s); add_boxed(pc, V, F, "leather", W, "gaiter"); g = Surf(V, F, W)
    n0 = len(tmp.v[0]); sv, sf, sw = weld(tmp.v[1], [tuple(i - n0 for i in f) for f in tmp.f if min(f) >= n0], tmp.w[1]); lo, hi = sv[:, 2].min() - 0.0055, sv[:, 2].max(); sv = relax(sv, sf, 1.0, 10); sv[:, 2] = lo + (sv[:, 2] - sv[:, 2].min()) * (hi - lo) / np.ptp(sv[:, 2])
    k = sstep(-0.150, -0.180, sv[:, 1]); up = sv[:, 2] > 0.002; sv[up, 2] = sv[up, 2] * (1 - k[up]) + (0.002 + (sv[up, 2] - 0.002) * 0.25) * k[up]; add_boxed(pc, sv, sf, "gleather", sw, "sole")                                       # thinner under the bare toes, so they are not sunk in it
    edges(pc, V, F, W, lambda c: c[2] > 0.3, 0.0062, 0.0058, "thong", "leather", sm=1.2); edges(pc, V, F, W, lambda c: c[1] < -0.12, 0.0055, 0.0045, "thong", "leather", sm=1.2)

    def round_leg(zf, wd, lift, thick=0.0032):
        q, n, w = g.path([leg_out(sg, p, float(zf(p))) for p in np.arange(80) * 4.5], lift, 1.5, closed=True); pc.ribbon(q, n, w, wd, thick, "thong", "hide", closed=True, flat=True, seg=10, tag="strap"); return q, n, w
    round_leg(lambda p: 0.396, 0.0195, 0.0012); round_leg(lambda p: 0.168, 0.0195, 0.0012)
    for zm in (0.335, 0.243):                                      # two straps wound against each other: they cross in front and behind
        for h, lf in ((1, 0.0010), (-1, 0.0034)):
            round_leg(lambda p, h=h: zm + h * 0.030 * np.sin(np.radians(p)), 0.0185, lf)
    for p0 in (0, 180):                                            # seams down the front and the back
        q, n, w = g.path([leg_out(sg, p0, z) for z in np.linspace(0.400, 0.135 if p0 == 0 else 0.060, 34)], 0.0002, 1.2); pc.ribbon(q, n, w, 0.0040, 0.0026, "thong", "leather2", seg=6, tag="seam")
    for yaw, lf in ((26, 0.0010), (-26, 0.0036)):                  # straps crossing on the instep, down to the sole on both sides
        o = np.array([sg * 0.180, -0.088, 0.034]); a = np.radians(yaw) * sg; X = np.array([np.cos(a), np.sin(a), 0]); Tt = unit(np.array([0, -0.12, 1.0])); q, n, w = g.path([(o, X * np.cos(b) + Tt * np.sin(b)) for b in np.radians(np.linspace(-20, 200, 44))], lf, 1.5, inside=True)
        k = q[:, 2] > 0.010; pc.ribbon(q[k], n[k], w[k], 0.0180, 0.0034, "thong", "hide", flat=True, tag="instep")
    q, n, w = g.path([(np.array([sg * 0.156, 0.4, 0]) + np.array([0.036 * np.cos(b) * sg, 0, 0.012 + 0.062 * np.sin(b)]), np.array([0, -1.0, 0])) for b in np.radians(np.linspace(2, 178, 26))], 0.0004, 1.2); pc.ribbon(q, n, w, 0.0040, 0.0030, "thong", "hide", seg=6, tag="heel_cap")
    for dp, ln in ((-5, 0.080), (5, 0.066)):                       # the tied ends, outside at the top
        p, n, w = g.hit(*leg_out(sg, 92 + dp, 0.396)); u = np.linspace(0, 1, 10)[:, None]; pts = p + n * (0.006 + 0.008 * np.sin(u * 2.6)) + DOWN * ln * u + np.array([0, dp * 0.0012, 0]) * u; pc.ribbon(pts, n, w, 0.0062, 0.0045, "thong", "hide", seg=6, tag="tie"); pc.bead(pts[-1], DOWN, 0.0052, 0.0068, w, "cord", tag="tie")
    p, n, w = g.hit(*leg_out(sg, 92, 0.396)); pc.bead(p + n * 0.007, n, 0.0095, 0.0065, w, "cord", seg=10, tag="tie")
    return pc


# ================================================================ HEAD
def head():
    pc = Piece("f_head_common_1"); H = bone(Head=1.0)
    zlow = per([0, 30, 55, 80, 100, 125, 150, 180], [1.834, 1.829, 1.812, 1.793, 1.783, 1.757, 1.735, 1.728]); zband = per([0, 35, 60, 110, 150, 180], [1.875, 1.875, 1.872, 1.846, 1.795, 1.762])
    c = helm_grid("kerchief", zlow, 0.0095, top=0.012, mat="kerchief", nv=66, nu=216); nv, nu = c.P.shape[:2]; o = np.array([0, HEAD_Y, 1.800]); D = unit(c.P - o); rad = np.linalg.norm(c.P - o, axis=-1)
    for ij in np.ndindex(rad.shape):                               # drawn in from the smooth dome on to the skull
        h = body.ray(body.headm, o + D[ij] * 0.3, -D[ij], 0.3); rad[ij] = rad[ij] if h is None else min(rad[ij], np.linalg.norm(h - o) + 0.0085)
    rad = np.maximum(rad, gaussian_filter(np.pad(rad, ((0, 0), (12, 12)), mode="wrap"), (2.0, 2.5))[:, 12:-12]); rad = gaussian_filter(np.pad(rad, ((0, 0), (12, 12)), mode="wrap"), (1.2, 1.5))[:, 12:-12]; c.P = o + D * rad[..., None]; P = c.P; P[-1] = P[-1].mean(0); n = c.normals(lambda Q: Q - np.array([0, HEAD_Y, 1.78])); th = np.broadcast_to(-180 + 360 * np.arange(nu) / nu, (nv, nu)); at = np.abs(th); z = P[..., 2]
    zl, zb = zlow(th), zband(th); near = sstep(45, 150, at); inb = sstep(0.0025, -0.0025, z - zb) * sstep(38, 62, at); q = np.clip((z - zl) / np.maximum(zb - zl, 0.01), 0, 1.3)
    d = inb * (0.0046 + 0.0032 * near * pipe(2 * np.pi * (2.3 * q + 0.15), 0.05)); dx, dz = (180 - at) / 180 * np.pi * 0.11, z - KNOTZ; dist = np.hypot(dx, dz); al = np.arctan2(dz, dx)          # folds run out from the knot
    d = d + (1 - inb) * 0.0060 * np.exp(-dist / 0.065) * pipe(13 * al + 1.2, 0.05) * sstep(0.004, 0.03, dist) + 0.0012 * np.sin(5 * np.radians(th) + 30 * z) * sstep(0.01, 0.04, z - zl); c.P = P = P + n * d[..., None]
    S = np.concatenate([np.linalg.norm(np.diff(P, axis=0), axis=2)[::-1].cumsum(0)[::-1], np.zeros((1, nu))]); a = np.radians(th); uv = np.dstack([0.5 + S * np.sin(a) / SHEET, 0.5 - S * np.cos(a) / SHEET]); c.UV = np.concatenate([uv, uv[:, :1]], 1)
    n = c.normals(lambda Q: Q - np.array([0, HEAD_Y, 1.78])); pc.cloth(c); pc.cloth(Cloth("kerchief_in", P[:nv // 2] - n[:nv // 2] * 0.003, c.UV[:nv // 2], "kerchief", c.W[:nv // 2], wrap=True)); pc.ribbon(P[0] - n[0] * 0.0012, n[0], H, 0.0066, 0.0052, "kerch_strip", "kerchief", closed=True, tag="hem")
    # ---- knot
    j = int(np.argmin(np.abs(th[0] - 180) + 0)) if nu else 0; j = 0; i = int(np.argmin(np.abs(P[:, j, 2] - KNOTZ))); yk = P[i, j, 1] + 0.008; ck = np.array([0, yk, KNOTZ]); BK = np.array([0, 1.0, 0]); X = np.array([1.0, 0, 0])
    A, Bb = np.meshgrid(np.linspace(0, np.pi, 24), np.linspace(0, 2 * np.pi, 36), indexing="ij"); rr = 1 + 0.12 * pipe(7 * Bb + 2.4 * np.cos(A), 0.04) * np.sin(A); G = ck + X * (np.cos(A) * 0.0265)[..., None] + UP * (np.sin(A) * np.cos(Bb) * 0.0205 * rr)[..., None] + BK * (np.sin(A) * np.sin(Bb) * 0.0190 * rr)[..., None]
    pc.cloth(Cloth("knot", G, np.dstack([0.30 + 0.06 * A / np.pi, 0.62 + 0.14 * Bb / 6.283]), "kerchief", np.broadcast_to(H, G.shape[:2] + (NB,)).copy())); a = np.linspace(0, 2 * np.pi, 36, endpoint=False)
    for off, wd in ((-0.0062, 0.0150), (0.0072, 0.0140)):
        lp = ck + X * (off + 0.004 * np.sin(a))[:, None] + UP * (np.cos(a) * 0.0228)[:, None] + BK * (np.sin(a) * 0.0215)[:, None]; pc.ribbon(lp, lp - ck - X * ((lp - ck) @ X)[:, None], H, wd, 0.0060, "kerch_strip", "kerchief", closed=True, tag="knot_band")
    # ---- two pointed tails
    r = np.random.default_rng(4)
    for sg, ln, sp in ((1, 0.126, 0.050), (-1, 0.134, 0.056)):
        t, b = np.linspace(0, 1, 30), np.linspace(-1, 1, 13); T, Q = np.meshgrid(t, b, indexing="ij"); wd = np.interp(t, [0, 0.12, 0.35, 0.60, 0.78, 1.0], [0.013, 0.020, 0.036, 0.046, 0.036, 0.003]) / 2; rag = r.normal(0, 0.0012, (30, 1)) * sstep(0.2, 0.5, T) * np.abs(Q) ** 6
        cxn = sg * (0.010 + (sp - 0.010) * t ** 0.85); xx = cxn[:, None] + Q * (wd[:, None] + rag); zz = KNOTZ - 0.004 - ln * T + 0.010 * Q * sg * sstep(0, 0.6, T); yy = np.zeros_like(xx)
        for ij in np.ndindex(xx.shape):
            h = body.ray(body.bvh, np.array([xx[ij], 0.5, zz[ij]]), np.array([0, -1.0, 0]), 0.9); yy[ij] = -0.06 if h is None else h[1]
        yy = np.maximum(gaussian_filter(yy, (2.5, 2.5), mode="nearest") + 0.012 + 0.010 * T, yk + 0.004 - 0.022 * T); yy = gaussian_filter(yy, (2.0, 1.5), mode="nearest") + 0.0045 * pipe(2 * np.pi * (0.9 * Q + 0.3 + 0.5 * T), 0.1) * sstep(0.02, 0.35, T); G = np.stack([xx, yy, zz], -1); f = (0.75 * sstep(0.15, 1.0, T))[..., None]
        k = Cloth("tail", G, np.dstack([0.62 + sg * 0.12 + Q * wd[:, None] / SHEET, 0.30 + T * ln / SHEET]), "kerchief", H * (1 - f) + bone(Neck=0.5, Spine2=0.5) * f); nn = k.normals(lambda Z: np.broadcast_to(BK, Z.shape)); k.N = nn; plate(pc, k, 0.0018)
    return pc


run("common_1", [("legs", legs), ("chest", chest), ("waist", waist), ("hands", hands), ("feet", feet), ("head", head)], ["trim", "shirt", "denim", "kerchief", "collar", "leather", "leather2", "gleather", "hide", "linen"])
