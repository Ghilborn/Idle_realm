"""Female fancy outfit: rich court dress in crimson and dark teal damask. Circlet (head); bodice with peplum, chemise and slashed sleeves
(chest); studded belt, hip strap, purse, brass ball, charm and chain (waist); gathered skirt, open overskirt, hidden leggings (legs); ankle
shoes (feet).
  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/fancy.py -- [--fast] [--nosolve] [--only=chest,legs]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *
import shapes
from scipy.ndimage import maximum_filter1d, gaussian_filter1d as g1

for _n in ("dam_crim", "dam_teal", "dam_hem"):
    shapes.TILE[_n] = 0.20
ROW["lbelt"] = (0.10, 0.172, 0.072)          # plain leather, 36 mm wide at true size
ROW["lstrap"] = (0.30, 0.326, 0.026)
T1 = lambda mat: shapes.TILE.get(mat, 0.5)
IP = lambda xs, ys: (lambda z: np.interp(z, xs, ys))
OUTER = []                                   # finished outer sheets (P, W): what the belt and its chains lie on
SKIRT = {}


def grid_n(P, c0):
    n = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))); return n if (n * (P - c0)).sum() > 0 else -n


def samp(A, fv, fu, wrap):
    a, b = A.shape[:2]; fv = np.clip(fv, 0, a - 1); i = np.minimum(fv.astype(int), a - 2); s = (fv - i)[..., None]
    if wrap:
        fu = fu % b; j = fu.astype(int) % b; k = (j + 1) % b; t = (fu - np.floor(fu))[..., None]
    else:
        fu = np.clip(fu, 0, b - 1); j = np.minimum(fu.astype(int), b - 2); k = j + 1; t = (fu - j)[..., None]
    return (A[i, j] * (1 - t) + A[i, k] * t) * (1 - s) + (A[i + 1, j] * (1 - t) + A[i + 1, k] * t) * s


def chain(pc, L, o, w, R, r, tag="chain"):
    n = len(L); pc.chain(L, np.broadcast_to(o, (n, 3)).copy(), np.broadcast_to(w, (n, NB)).copy(), R, r, tag=tag)


class Src:
    """a finished sheet round the body to cut pieces from: points, offset directions, weights, and its lower and upper edge over the angle"""
    def __init__(self, P, O, W, zlo, zhi, wrap):
        self.P, self.O, self.W, self.zlo, self.zhi, self.wrap = P, O, W, zlo, zhi, wrap

    def cut(self, th, z, lift):
        a, b = self.P.shape[:2]; lo, hi = self.zlo(th), self.zhi(th); fv = (z - lo) / (hi - lo) * (a - 1); fu = (th + 180) / 360 * (b if self.wrap else b - 1)
        O = samp(self.O, fv, fu, self.wrap); return samp(self.P, fv, fu, self.wrap) + O * lift, unit(O), samp(self.W, fv, fu, self.wrap)


def patch(pc, s, l, r, mat, lift=0.0, lo=None, hi=None, nu=12, nv=20, row=None, vert=False, center=0.5, name="patch", draw=True):
    """piece of s between the edge angles l(z), r(z) and the heights lo(th), hi(th). Cloth keeps its true size, measured from its own middle, so
    the damask stands upright; row: a band of the border sheet instead, running across, or up if vert"""
    lo = lo or s.zlo; hi = hi or s.zhi; Tt, Q = np.meshgrid(np.linspace(0, 1, nv), np.linspace(0, 1, nu), indexing="ij"); Z = lo(0 * Q) + (hi(0 * Q) - lo(0 * Q)) * Tt
    for _ in range(8):
        th = l(Z) + (r(Z) - l(Z)) * Q; Z = lo(th) + (hi(th) - lo(th)) * Tt
    P, N, W = s.cut(th, Z, lift); k = int(round(center * (nu - 1)))
    U = np.concatenate([np.zeros((nv, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); V = np.concatenate([np.zeros((1, nu)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)], 0)
    if row:
        v0, v1, ar = ROW[row]; L, X, w = (V, Q, U[:, -1].mean()) if vert else (U, Tt, V[-1].mean()); UV = np.dstack([L * ar / w, v0 + (v1 - v0) * X])
    else:
        UV = np.dstack([(U - U[:, k:k + 1]) / T1(mat), (np.interp(Z, Z[:, k], V[:, k] + Z[0, k]) + Z - np.clip(Z, Z[0, k], Z[-1, k])) / T1(mat)])
    c = Cloth(name, P, UV, mat, W); c.N, c.th, c.z = N, th, Z
    if draw:
        pc.cloth(c)
    return c


def edge(pc, c, which, width=0.007, height=0.0035, row="braid", mat="trim", lift=0.0008, step=None, span=(0, 1)):
    f = {"hem": lambda a: a[0], "top": lambda a: a[-1], "e0": lambda a: a[:, 0], "e1": lambda a: a[:, -1]}[which]; p, n, w = f(c.P), f(c.N), f(c.W); i, j = int(span[0] * (len(p) - 1)), int(np.ceil(span[1] * (len(p) - 1))) + 1
    p, n, w = p[i:j], n[i:j], w[i:j]
    if step:
        p, n, w = resample(p, max(4, int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / step)), n, w)
    pc.ribbon(p + unit(n) * lift, unit(n), w, width, height, row, mat, seg=6, tag="edge")


# ================================================================ the surface of the bodice
def _bodice_r():
    zs = np.arange(1.02, 1.571, 0.01); ts = torso_shell(1.10, 1.58); T, Z = np.meshgrid(TH, zs); w = sstep(1.13, 1.22, Z)
    R = hipR(T, np.minimum(Z, 1.25)) * (1 - w) + ts(T, np.maximum(Z, 1.10)) * w; S = gaussian_filter(np.pad(R, ((0, 0), (12, 12)), mode="wrap"), (2.4, 2.2))[:, 12:-12]
    return ring_interp(np.maximum(S, R - 0.0012), zs, TH)


BR = _bodice_r()
B_OFF = IP([1.03, 1.10, 1.165, 1.20, 1.40, 1.55], [0.0235, 0.0210, 0.0155, 0.0085, 0.0078, 0.0078])
Z_LO = per([0, 14, 30, 48, 75, 92, 120, 150, 168, 180], [1.043, 1.060, 1.081, 1.101, 1.116, 1.119, 1.116, 1.100, 1.084, 1.070])
Z_HI = per([0, 40, 55, 72, 86, 98, 110, 122, 132, 150, 180], [1.448, 1.448, 1.458, 1.464, 1.452, 1.446, 1.466, 1.520, 1.545, 1.545, 1.545])


def thx(pairs, back=False):
    """angle over height of a line given by (height, distance from the midline)"""
    zs, out = [], []
    for z, x in sorted(pairs):
        t = np.linspace(0, 100, 401); th = 180 - t if back else t; X = (BR(th, 0 * th + z) + B_OFF(z)) * np.sin(np.radians(th)); i = np.argmax(X >= x) if (X >= x).any() else int(np.argmax(X)); zs.append(z); out.append(th[i])
    return IP(zs, out)


def bodice_src():
    T = np.linspace(-180, 180, 181); V, Th = np.meshgrid(np.linspace(0, 1, 46), T, indexing="ij"); Z = Z_LO(Th) + (Z_HI(Th) - Z_LO(Th)) * V; r = BR(Th, Z) + B_OFF(Z)
    ts = np.arange(-180, 180, 3.0); zs = np.arange(1.03, 1.166, 0.01); S = g1(skirt_r(*np.meshgrid(ts, zs)), 1.6, axis=1, mode="wrap") + np.interp(zs, [1.03, 1.10, 1.165], [0.0185, 0.0150, 0.0085])[:, None]      # the peplum lies over the skirts
    k = sstep(1.195, 1.160, Z); r = r * (1 - k) + np.maximum(r, ring_interp(S, zs, ts)(Th, np.clip(Z, 1.03, 1.165))) * k; P = pol(Th, Z, g1(r, 1.2, axis=1, mode="nearest"))
    W = body.weights(P.reshape(-1, 3)).reshape(46, 181, NB); W = smooth_grid(W[:, :-1], 4, wrap=True); W = np.concatenate([W, W[:, :1]], 1)
    N = grid_n(P, np.array([0, -0.05, 1.3])); N[:, 0] = N[:, -1] = unit(N[:, 0] + N[:, -1]); return Src(P, N, W, Z_LO, Z_HI, False)


def strap_grid(s, m):
    """the shoulder strap: over the shoulder from the front of the bodice to its back, lying on the skin on top and on the bodice at its ends"""
    a, b = m.P.shape[:2]; bv = B.BVHTree.FromPolygons(m.P.reshape(-1, 3).tolist(), [(i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j) for i in range(a - 1) for j in range(b - 1)])
    ns, nw = 44, 11; ctr = np.array([0, float(cy(1.5)) + 0.01, 1.500]); q = np.linspace(0, 1, ns); psi = np.radians(np.linspace(-np.degrees(np.arctan2(1.5 - 1.427, 0.13)), 180, ns)); d = np.stack([0 * psi, -np.cos(psi), np.sin(psi)], -1)
    xi = PchipInterpolator([0, 0.45, 0.75, 1], [0.110, 0.122, 0.118, 0.100])(q); xo = PchipInterpolator([0, 0.45, 0.75, 1], [0.172, 0.178, 0.176, 0.170])(q); r = np.zeros((ns, nw)); X = xi[:, None] + (xo - xi)[:, None] * np.linspace(0, 1, nw)[None]
    for i in range(ns):
        for j in range(nw):
            o = ctr + [s * X[i, j], 0, 0]; h, g = body.ray(body.bvh, o + d[i] * 0.15, -d[i], 0.15), body.ray(bv, o + d[i] * 0.15, -d[i], 0.15); r[i, j] = max(0.06 if h is None else (h - o) @ d[i] + 0.0085, 0.0 if g is None else (g - o) @ d[i] + 0.0010)
    r = np.maximum(gaussian_filter(r, (1.6, 1.6), mode="nearest"), r - 0.0008); P = ctr + d[:, None] * r[..., None]; P[..., 0] = s * X; W = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(ns, nw, NB), 3)
    c = Cloth("strap", P, None, "dam_teal", W); c.N = grid_n(P, np.array([0, -0.04, 1.42])); return c


def sub(pc, c, u0, u1, mat, lift, row=None, nu=6, draw=True):
    """lengthwise strip of a strap grid"""
    a, b = c.P.shape[:2]; V, Q = np.meshgrid(np.arange(a) * 1.0, np.linspace(u0, u1, nu) * (b - 1), indexing="ij"); N = unit(samp(c.N, V, Q, False)); P = samp(c.P, V, Q, False) + N * lift; w = np.linalg.norm(P[:, -1] - P[:, 0], axis=1)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, nu // 2], axis=0), axis=1))])[:, None] * np.ones(nu); q = np.linspace(0, 1, nu)[None]
    UV = np.dstack([L * ROW[row][2] / w.mean(), (ROW[row][0] + (ROW[row][1] - ROW[row][0]) * q) * np.ones((a, 1))]) if row else np.dstack([(q - 0.5) * w[:, None], L + 1.42]) / T1(mat)
    o = Cloth("strip", P, UV, mat, samp(c.W, V, Q, False)); o.N = N
    if draw:
        pc.cloth(o)
    return o


# ================================================================ CHEST
NECK = [(0, 1.462), (0.050, 1.472), (0.080, 1.490), (0.095, 1.515), (0.100, 1.545)]      # front edge of the chemise (x, z): inside and above the body's painted bra straps


def chemise(pc, m):
    """gathered linen edge round the neck, on the chest bridged like the bodice"""
    C = np.array([0, -0.045, 1.42]); T, Z = np.meshgrid(np.linspace(-80, 80, 81), np.arange(1.40, 1.531, 0.01)); G = pol(T, Z, BR(T, Z) + 0.0005); a, b = T.shape
    bv = B.BVHTree.FromPolygons(np.vstack([body.V, G.reshape(-1, 3)]).tolist(), [tuple(int(i) for i in t) for t in body.T] + [tuple(len(body.V) + k for k in (i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j)) for i in range(a - 1) for j in range(b - 1)])

    def proj(P, lift=0.0):
        d = unit(P - C); return np.array([p if h is None else h for p, h in ((p, body.ray(bv, p + e * 0.05, -e, 0.13)) for p, e in zip(P, d))]) + d * lift
    half = [(x, -0.16 + 0.0 * x if z < 1.5 else -0.13, z) for x, z in NECK] + [(0.102, -0.075, 1.575), (0.103, -0.030, 1.592), (0.100, 0.005, 1.600), (0.088, 0.030, 1.604), (0.050, 0.045, 1.600), (0, 0.048, 1.598)]
    half = np.array(half); loop = np.vstack([half, (half * [-1, 1, 1])[-2:0:-1]]); loop = np.vstack([loop, loop[:1]])
    for k in range(3):
        q = proj(loop); q[:5, [0, 2]] = q[:5, [0, 2]]; loop = q if k == 0 else loop
    n = 340 if FAST else 900; L, = resample(loop, n + 1); L = L[:-1]; L = g1(L, n / 60, axis=0, mode="wrap"); L = proj(L); L = g1(L, 3, axis=0, mode="wrap")
    tn = unit(np.roll(L, -1, 0) - np.roll(L, 1, 0)); nm = unit(L - C); e = np.cross(tn, nm); cen = np.array([0, -0.05, 1.60]); e = unit(g1(e * np.sign(((L - cen) * e).sum(1).mean()), n / 50, axis=0, mode="wrap")); rows, off = [L], 0.0085
    for k in range(6):
        rows.append(proj(rows[-1] + e * off)); rows[-1] = g1(rows[-1], 3, axis=0, mode="wrap")
    s = np.arange(n) / n * 2 * np.pi; g = np.sin(s * 74 + 0.8 * np.sin(s * 9)); out = []
    for k, R_ in enumerate(rows):
        out.append(R_ + nm * (0.0040 + 0.0012 * g * np.interp(k, [0, 1, 6], [0.5, 1, 0.7]))[:, None])
    fr = [L - e * h + nm * (0.0040 + o + am * g)[:, None] for h, o, am in ((0.0085, 0.0030, 0.0026), (0.0040, 0.0018, 0.0016))]; P = np.stack(fr + out)
    u = np.linalg.norm(np.diff(np.vstack([L, L[:1]]), axis=0), axis=1); u = np.concatenate([[0], np.cumsum(u)]) / 0.25; u = u / u[-1] * round(u[-1]); v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]) / 0.25
    W = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(len(P), n, NB), 3, wrap=True); pc.cloth(Cloth("chemise_edge", P, np.dstack(np.broadcast_arrays(u[None], v[:, None])), "linen", W, wrap=True))
    pc.ribbon(out[0] + nm * 0.0004, nm, W[2], 0.0032, 0.0022, "b_plain", "linen", seg=6, closed=True, tag="gather")
    from mathutils.kdtree import KDTree
    k = KDTree(n); [k.insert(p, i) for i, p in enumerate(L)]; k.balance()

    def keep(V):
        ok = (V[:, 2] > 1.30) & (np.abs(V[:, 0]) < 0.52) & (V[:, 2] < 1.66); r = ok.copy()
        for i in np.where(ok)[0]:
            _p, j, _d = k.find(V[i]); r[i] = (V[i] - L[j]) @ e[j] > 0.022
        return r
    for s in (1, -1):                                           # crimson under the armholes, so no linen shows beside the sleeves
        skin_layer(pc, "dam_crim", lambda V: (V[:, 0] * s > 0.115) & (V[:, 0] * s < 0.27) & (V[:, 2] > 1.38) & (V[:, 2] < 1.62), cuts=[((s * 0.140, 0, 0), (-s, 0, 0)), ((s * 0.245, 0, 0), (s, 0, 0)), ((0, 0, 1.41), (0, 0, -1))], lift=0.0050, uv=arm_uv, period=0.28, tag="armhole")
    skin_layer(pc, "linen", keep, cuts=[((0.507, 0, 0), (1, 0, 0)), ((-0.507, 0, 0), (-1, 0, 0)), ((0, 0, 1.32), (0, 0, -1))], lift=0.0030, uv=arm_uv, period=0.28, tag="chemise")


def sleeve(pc, s):
    ay, az, armring, axis_out = arm_tools(s); nu, nv = (72, 60) if FAST else (128, 96); ph = np.arange(nu) / nu * 360; a = np.radians(ph); under = 0.5 - 0.5 * np.cos(a); K = [0.312, 0.418, 0.512]
    x0 = 0.157 + 0.020 * under ** 2; t = np.linspace(0, 1, nv); X = x0[None] + (K[2] - x0[None]) * t[:, None]; A = np.broadcast_to(a, X.shape); Un = np.broadcast_to(under, X.shape); E = np.zeros_like(X); bu = np.zeros_like(X)
    for (p, q), h in zip(((None, K[0]), (K[0], K[1]), (K[1], K[2])), (0.033, 0.031, 0.030)):
        p_ = x0[None] if p is None else p; f = np.clip((X - p_) / (q - p_), 0, 1); w = (X >= p_) & (X <= q); e = np.sin(np.pi * f) ** 0.62; arm = 1 - 0.80 * Un * sstep(0.30, 0.21, X) - 0.22 * Un; E = np.where(w, e, E); bu = np.where(w, e * h * arm, bu)
    cr = sstep(K[1] - 0.004, K[1] + 0.004, X); g = pipe(13 * A + 0.8 * np.sin(2 * A + s) + 0.5 * np.sin(60 * X), 0.08); P = armring(X, np.broadcast_to(ph, X.shape), 0.0065 + bu + E * g * (0.0010 + 0.0030 * cr))
    P[..., 2] -= 0.006 * E * Un * sstep(0.25, 0.32, X); uu = np.arange(nu + 1) / nu * 2.0; UV = np.dstack(np.broadcast_arrays(uu[None], (t * 0.36 / 0.25)[:, None])); W = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(nv, nu, NB), 6, wrap=True)
    c = Cloth("puffs_" + ("L" if s > 0 else "R"), P, UV, "linen", W, wrap=True, margin=0.0045, weight_fix=0.4); c.max_off = 0.010; c.is_layer = True

    def trim(pc):
        ax = axis_out(c.P); N = unit(np.cross(np.roll(c.P, -1, 1) - np.roll(c.P, 1, 1), np.gradient(c.P, axis=0))); N = N if (N * ax).sum() > 0 else -N; N = smooth_grid(N, 2, wrap=True); FV = lambda x, u: (x - np.interp(u % nu, np.arange(nu + 1), np.append(x0, x0[0]))) / (K[2] - np.interp(u % nu, np.arange(nu + 1), np.append(x0, x0[0]))) * (nv - 1)
        for k, (p, q) in enumerate(((None, K[0]), (K[0], K[1]))):
            n = 8; ns, nw = (15, 7) if FAST else (24, 11); y = np.linspace(0, 1, ns); gap = 0.0008 + 0.0125 * np.sin(np.pi * np.clip(y, 0, 1)) ** 1.7
            for i in range(n):
                f0 = (i + 0.5 * (k == 0)) / n * 360 + 22.5 * (k == 1); half = 180 / n; un = 0.5 - 0.5 * np.cos(np.radians(f0)); gp = gap * (1 - 0.75 * un * (k == 0)); wdt = np.degrees(gp / 0.075); q_ = np.linspace(-1, 1, nw); PHI = f0 + (half - wdt)[:, None] * q_[None]; U = PHI / 360 * nu
                xs = np.interp(U % nu, np.arange(nu + 1), np.append(x0, x0[0])) if p is None else np.full(U.shape, p); Xp = xs + (q - xs) * y[:, None]; Vv = FV(Xp, U); Nn = unit(samp(N, Vv, U, True)); Q = samp(c.P, Vv, U, True) + Nn * (0.0030 + 0.0055 * np.sin(np.pi * y)[:, None] * (1 - q_[None] ** 2) ** 0.7)[..., None]
                Lu = np.concatenate([np.zeros((ns, 1)), np.cumsum(np.linalg.norm(np.diff(Q, axis=1), axis=2), 1)], 1); Lu = Lu - Lu[:, nw // 2:nw // 2 + 1]; Lv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q[:, nw // 2], axis=0), axis=1))]); o = Cloth("pane", Q, np.dstack([Lu / 0.20 + i * 0.25, (-Lv[:, None] + 0.1 * i) / 0.20 * np.ones(nw)]), "dam_crim", samp(c.W, Vv, U, True)); o.N = Nn; pc.cloth(o)
                edge(pc, o, "e0", 0.0042, 0.0026, lift=0.0); edge(pc, o, "e1", 0.0042, 0.0026, lift=0.0)
        for x, w, row, mt in ((K[0], 0.021, "b_lozenge", "border"), (K[1], 0.021, "b_lozenge", "border"), (K[2] - 0.004, 0.011, "braid", "trim")):
            U = np.arange(nu) * 1.0; Q = samp(c.P, FV(np.full(nu, x), U), U, True); n_ = unit(axis_out(Q)); r = np.linalg.norm(axis_out(Q), axis=1); Q = Q + n_ * 0.0045; w_ = samp(c.W, FV(np.full(nu, x), U), U, True); pc.ribbon(Q, n_, w_, w, 0.0055, row, mt, seg=8, closed=True, flat=True, tag="band")
            if mt == "border":
                for d in (-1, 1):
                    pc.ribbon(Q + n_ * 0.0012 + np.array([d * w * 0.5, 0, 0]), n_, w_, 0.0042, 0.0042, "rope", seg=6, closed=True, tag="band_edge")
    CLOTHS.append((pc, c, trim))
    keep = lambda V: (V[:, 0] * s > 0.48) & (V[:, 0] * s < 0.705)
    skin_layer(pc, "dam_crim", keep, cuts=[((s * 0.503, 0, 0), (-s, 0, 0)), ((s * 0.684, 0, 0), (s, 0, 0))], lift=0.0072, smooth=3, uv=arm_uv, period=0.28, tag="forearm")
    skin_layer(pc, "linen", lambda V: (V[:, 0] * s > 0.65) & (V[:, 0] * s < 0.73), cuts=[((s * 0.668, 0, 0), (-s, 0, 0)), ((s * 0.7035, 0, 0), (s, 0, 0))], lift=0.0034, smooth=2, uv=arm_uv, period=0.28, tag="cuff_lining")      # skin-tight under the frill, so the wrist stays covered
    ring = lambda x, off, f=ph: armring(np.full((1, len(f)), x) if np.isscalar(x) else x[None], np.asarray(f, float)[None], off)[0]
    q = ring(0.682, 0.0088); pc.ribbon(q, unit(axis_out(q)), body.weights(q), 0.008, 0.0035, "braid", seg=6, closed=True, tag="cuff")
    f = np.arange(120) * 3.0; wv = np.sin(np.radians(f) * 17 + 0.6 * np.sin(np.radians(f) * 3)); Pf = np.stack([ring(0.676, 0.0062, f), ring(0.686, 0.0078 + 0.0008 * wv, f), ring(0.694, 0.0098 + 0.0026 * wv, f), ring(0.7025, 0.0118 + 0.0042 * wv, f)]); Wf = smooth_grid(body.weights(Pf.reshape(-1, 3)).reshape(4, 120, NB), 1, wrap=True)
    pc.cloth(Cloth("frill", Pf, np.dstack(np.broadcast_arrays(np.arange(121)[None] / 120 * 1.0, np.array([0, 0.04, 0.09, 0.14])[:, None])), "linen", Wf, wrap=True))
    xs = np.linspace(0.525, 0.668, 9)                          # lacing down the back of the forearm
    for d in (-1, 1):
        z = np.repeat(xs, 1); f = 270 + d * 17 * np.where(np.arange(9) % 2, 1, -1); X9, F9 = np.interp(np.linspace(0, 8, 41), range(9), z), np.interp(np.linspace(0, 8, 41), range(9), f); q = ring(X9, 0.0085, F9); pc.ribbon(q, unit(axis_out(q)), body.weights(q), 0.0030, 0.0024, "lstrap", "leather", seg=6, tag="lace")
        q = ring(xs, 0.0078, np.full(9, 270 + d * 17)); [pc.torus(p_, unit(o_), 0.0030, 0.0011, w_, seg=8, ring=5, tag="eyelet") for p_, o_, w_ in zip(q, axis_out(q), body.weights(q))]


def chest():
    pc = Piece("f_chest_fancy"); m = bodice_src(); nv = 34 if FAST else 60
    fa, fb = thx([(1.448, 0.109), (1.32, 0.083), (1.20, 0.061), (1.12, 0.064), (1.04, 0.072)]), thx([(1.456, 0.170), (1.32, 0.116), (1.20, 0.103), (1.12, 0.112), (1.04, 0.122)])
    ba, bb = thx([(1.545, 0.105), (1.40, 0.082), (1.20, 0.041), (1.10, 0.052), (1.06, 0.058)], True), thx([(1.545, 0.150), (1.43, 0.152), (1.32, 0.112), (1.20, 0.082), (1.10, 0.100)], True)
    ci, co = thx([(1.45, 0.0115), (1.25, 0.0115), (1.04, 0.0115)]), thx([(1.45, 0.034), (1.25, 0.034), (1.04, 0.034)]); g0 = thx([(1.45, 0.0115), (1.42, 0.0115)]); xt = thx([(1.45, 0.137), (1.42, 0.137)])
    patch(pc, m, lambda z: -ci(z) - 1.5, lambda z: ci(z) + 1.5, "velvet", -0.0012, nu=5, nv=nv); K = []; F_ = lambda f, s: (lambda z: s * f(z))
    for s in (1, -1):
        O_ = lambda a, b: (F_(a, s), F_(b, s)) if s > 0 else (F_(b, s), F_(a, s)); ein, eout = ("e0", "e1") if s > 0 else ("e1", "e0")
        for a, b, mat, nu in ((co, fa, "dam_crim", 8), (fa, fb, "dam_teal", 14), (fb, bb, "dam_crim", 22), (bb, ba, "dam_teal", 12)):
            c = patch(pc, m, *O_(a, b), mat, nu=nu, nv=nv); K.append(c); edge(pc, c, "hem", 0.0085, 0.0045); edge(pc, c, "hem", 0.0042, 0.0042, "cord", lift=-0.0010)
            if b is not bb:
                edge(pc, c, eout, 0.0055, 0.0030)
            if a is fb:
                edge(pc, c, eout, 0.0055, 0.0030)
        c = patch(pc, m, *O_(ci, co), "border", 0.0020, nu=5, nv=nv, row="b_vine", vert=True); K.append(c); [edge(pc, c, w, 0.0042, 0.0036, "rope") for w in ("e0", "e1", "hem")]
        c = patch(pc, m, *O_(g0, xt), "border", 0.0034, lo=lambda t: 0 * t + 1.424, hi=lambda t: 0 * t + 1.448, nu=22, nv=5, row="b_vine"); [edge(pc, c, w, 0.0042, 0.0036, "rope") for w in ("hem", "top", "e0", "e1")]
        g = strap_grid(s, m); sub(pc, g, 0, 1, "dam_teal", 0.0, nu=11); c = sub(pc, g, 0.0, 0.42, "border", 0.0026, "b_vine"); [edge(pc, c, w, 0.0042, 0.0036, "rope") for w in ("e0", "e1")]; c = sub(pc, g, 0.0, 1.0, "dam_teal", 0.0, draw=False); edge(pc, c, "e1", 0.0050, 0.0036, "cord")
    lb = lambda z: ba(z); c = patch(pc, m, lb, lambda z: 180 + 0 * z, "dam_crim", nu=13, nv=nv, center=1.0); K.append(c); [edge(pc, c, "hem", *k) for k in ((0.0085, 0.0045), (0.0042, 0.0042, "cord", "trim", -0.0010))]; edge(pc, c, "e1", 0.0022, 0.0020, "cord", lift=0.0)
    c = patch(pc, m, lambda z: -180 + 0 * z, lambda z: -lb(z), "dam_crim", nu=13, nv=nv, center=0.0); K.append(c); [edge(pc, c, "hem", *k) for k in ((0.0085, 0.0045), (0.0042, 0.0042, "cord", "trim", -0.0010))]
    xb = thx([(1.545, 0.124), (1.50, 0.118)], True)
    for l, r in ((xb, lambda z: 180 + 0 * z), (lambda z: -180 + 0 * z, lambda z: -xb(z))):
        c = patch(pc, m, l, r, "border", 0.0032, lo=lambda t: 0 * t + 1.516, hi=lambda t: 0 * t + 1.545, nu=18, nv=5, row="b_vine"); [edge(pc, c, w, 0.0042, 0.0036, "rope") for w in ("hem", "top")]
    OUTER.extend(K)
    for z in np.linspace(1.405, 1.215, 7):                      # hooks and cord across the opening
        for dz in (-1, 1):
            t = np.linspace(-1, 1, 13); th = t * float(ci(z)) * 1.9; zz = z + dz * 0.0042 * np.cos(np.pi * t * 1.5) * (1 - 0.3 * np.abs(t)); p, n, w = m.cut(th, zz, 0.0062); pc.ribbon(p, n, w, 0.0026, 0.0024, "rope", seg=6, tag="lace")
        for d in (-1, 1):
            p, n, w = m.cut(np.array([d * float(ci(z)) * 1.95]), np.array([z]), 0.0058); pc.torus(p[0], n[0], 0.0042, 0.0014, w[0], seg=10, ring=5, tag="hook")
    chemise(pc, m)
    for s in (1, -1):
        sleeve(pc, s)
    return pc


# ================================================================ LEGS
S_LO, S_HI, NF = 0.138, 1.168, 24


# ---- slim skirt (round 2): its surface, and weights fitted to a cloth draped over the running legs
def slim_table(zs, ths, clear, flare, zmax=1.26):
    """radius table of a close skirt that falls plumb: per height the hull of hips and legs above it, clear(z) off the skin, plus flare(z)"""
    a = np.radians(ths); D = np.stack([np.sin(a), -np.cos(a)], -1); m = body.arm_w < 0.02; V = body.V[m]; phi = np.radians(np.arange(0, 360, 3.0)); E = np.stack([np.sin(phi), -np.cos(phi)], -1); H = np.full(len(phi), -9.0); out = np.zeros((len(zs), len(ths)))
    for i in np.argsort(-zs):
        s = V[np.abs(V[:, 2] - zs[i]) < 0.012, :2]
        if len(s) and zs[i] > 0.12:
            H = np.maximum(H, (s @ E.T).max(0))
        o = np.array([0, float(cy(zs[i]))]); h = H + clear(zs[i]) + flare(zs[i]) - E @ o; c = D @ E.T; out[i] = np.min(np.where(c > 0.02, h[None] / np.maximum(c, 0.02), 9.0), 1)
    out = np.maximum(gaussian_filter1d(gaussian_filter1d(out, 2.0, axis=1, mode="wrap"), 1.5, axis=0, mode="nearest"), 0.05); return out


SIMB = ("Hips", "LeftUpLeg", "LeftLeg", "RightUpLeg", "RightLeg")


def _wfun(W, zs, th):
    f = ring_interp(W, zs, th); return lambda t, z: (lambda q: q / q.sum(-1, keepdims=True))(np.maximum(f(t, np.clip(z, zs[0], zs[-1])), 0))


def drape_weights(R, W0, z0, z1, slack, clips={"Run_03": 1.0, "Running": 1.0, "Walking": 2.0}, nv=34, nu=72, margin=0.010, lam=0.2, free=(1.05, 0.98), iters=40, stiff=0.6, grav=0.0025, hard=300.0, its=1200, back=0.3, store=None):
    """R(th, z) radius, W0(th, z) start weights. Drapes a coarse skirt over the running legs (rest lengths of the cloth are slack(z) times the smooth ones round the body: the folds),
    then finds for every point the leg and hip weights that come nearest to it in all frames. Returns W(th, z)"""
    th = np.arange(nu) / nu * 360 - 180; zs = np.linspace(z0, z1, nv); Z, T = np.meshgrid(zs, th, indexing="ij"); P = pol(T, Z, R(T, Z)); w0 = W0(T, Z); n = nv * nu
    if store and os.path.exists(store):
        q = np.load(store)
        if q["P"].shape == P.shape and np.abs(q["P"] - P).max() < 1e-6:
            log("skirt weights from", store); return _wfun(q["W"].astype(float).reshape(nv, nu, NB), zs, th)
    pin = sstep(free[1], free[0], zs)[:, None, None]
    ld = lambda X, k, ax: np.linalg.norm(np.roll(X, -k, 1) - X, axis=2) if ax else np.linalg.norm(X[k:] - X[:-k], axis=2)
    Lu, Lv = ld(P, 1, 1) * slack(zs)[:, None], ld(P, 1, 0); fr = []
    for c, st in clips.items():
        f = [M for _c, _f, M in body.frames({c: st})]; fr.append((c, f))
    body.rig.data.pose_position = "REST"; tg, Ms, ct, nm = [], [], [], []
    ax, aw, own = np.zeros((nv, nu, 3)), np.zeros((nv, nu, NB)), np.abs(P[..., 0]) > 0.035      # the axis of the leg each point hangs round: it may not slip through that leg
    for sg in (1, -1):
        leg = body.W[:, [body.bi[b] for b in (("LeftUpLeg", "LeftLeg", "LeftFoot") if sg > 0 else ("RightUpLeg", "RightLeg", "RightFoot"))]].sum(1) > 0.5
        for i, z in enumerate(zs):
            q = leg & (np.abs(body.V[:, 2] - min(max(z, 0.16), 0.92)) < 0.015); j = (P[i, :, 0] >= 0) == (sg > 0); ax[i, j] = body.V[q].mean(0); aw[i, j] = body.W[q].mean(0)
    own = own & (zs[:, None] < 0.95); calf = own & (np.abs(T) > 125) & (Z < 0.56) & (np.abs(P[..., 0] - ax[..., 0]) < 0.075)      # behind the shin: stays behind it when the heel comes up
    for c, fs in fr:
        X = None; prev = None; cyc = len(fs)
        bv = [body._bvh(B.lbs(body.V, body.W, M)[0], body.T) for M in fs]
        for k in range(cyc + cyc // 2):
            M = fs[k % cyc]; C = B.lbs(ax.reshape(-1, 3), aw.reshape(-1, NB), M)[0].reshape(P.shape); post = B.lbs((ax + [0, 0.1, 0]).reshape(-1, 3), aw.reshape(-1, NB), M)[0].reshape(P.shape) - C; post = post / np.linalg.norm(post, axis=2, keepdims=True); L = B.lbs(P.reshape(-1, 3), w0.reshape(-1, NB), M)[0].reshape(P.shape); X = L.copy() if X is None else X + 0.9 * (L - prev) + 0.1 * (L - X); prev = L
            for it in range(iters):
                X = X * (1 - pin) + L * pin; X[..., 2] -= grav * (1 - pin[..., 0])
                for _ in range(2):
                    e = np.roll(X, -1, 1) - X; d = np.linalg.norm(e, axis=2); g = (np.clip(d - Lu, 0, None) + 0.3 * np.clip(d - 0.55 * Lu, None, 0)) / np.maximum(d, 1e-6) * 0.5 * stiff; e = e * g[..., None]; X = X + e - np.roll(e, 1, 1)
                    for i in range(nv - 2, -1, -1):                 # the cloth never gets longer: from the hips down, each row follows the one above it
                        if pin[i, 0, 0] < 1:
                            e = X[i] - X[i + 1]; q = np.linalg.norm(e, axis=1); X[i] = X[i + 1] + e * (np.clip(q, 0.93 * Lv[i], Lv[i]) / np.maximum(q, 1e-6))[:, None]
                    X = X * (1 - pin) + L * pin
                X = X * (1 - 0.15 * (1 - pin)) + smooth_grid(X, 1, wrap=True) * 0.15 * (1 - pin)
                if it % 4 == 3 or it > iters - 3:
                    d, N, _ = B.signed(bv[k % cyc], X.reshape(-1, 3), 0.07); X = X + (N * np.clip(margin - d, 0, 0.03)[:, None]).reshape(P.shape) * (1 - 0.5 * pin)
                    X = X + post * (np.clip(0.055 + margin - ((X - C) * post).sum(2), 0, 0.05) * calf)[..., None]
                    for i, j in zip(*np.nonzero(own)):
                        e = X[i, j] - C[i, j]; q = np.linalg.norm(e); e = e / max(q, 1e-6); h = bv[k % cyc].ray_cast(Vector(C[i, j]), Vector(e), 0.25)
                        if h[0] is not None and q < h[3] + margin:
                            X[i, j] = C[i, j] + e * (h[3] + margin)
            if k >= cyc // 2:
                tg.append(X.copy()); Ms.append(M); d, N, _ = B.signed(bv[k % cyc], X.reshape(-1, 3), 0.07); n_ = Cloth("", X, None, "", wrap=True).normals(); n_ = n_ * np.sign((n_ * (X - X.mean(1, keepdims=True))).sum()); ct.append((d < margin + 0.012) & ((N * n_.reshape(-1, 3)).sum(1) > 0)); nm.append(n_.reshape(-1, 3))
        log("draped", c, cyc, "frames")
    bi = [body.bi[b] for b in SIMB]; F = len(tg); p = np.concatenate([P.reshape(-1, 3), np.ones((n, 1))], 1); A = np.stack([np.einsum("bij,nj->nbi", M[bi][:, :3], p) for M in Ms], 1)      # n, F, bones, 3
    G_ = np.array(tg).reshape(F, n, 3).transpose(1, 0, 2); w = w0.reshape(n, NB)[:, bi]; rest_w = 1 - w.sum(1); keep = pin.repeat(nu, 1).reshape(n, 1); w = w / np.maximum(w.sum(1, keepdims=True), 1e-9); wi = w.copy(); om = np.ones((n, F))
    def simplex(v):
        u = -np.sort(-v, 1); cs = np.cumsum(u, 1) - 1; k = np.arange(1, v.shape[1] + 1); r = (u - cs / k > 0).sum(1); t = cs[np.arange(len(v)), r - 1] / r; return np.maximum(v - t[:, None], 0)
    N_, ct = np.array(nm).transpose(1, 0, 2), np.array(ct).T; An = np.einsum("nfbi,nfi->nfb", A, N_); gn = (G_ * N_).sum(2); act = ct * 1.0; hk = 1 - (1 - back) * sstep(95, 130, np.abs(T)) * sstep(0.75, 0.60, Z); near = hk.reshape(n, 1) * gaussian_filter(ct.T.reshape(F, nv, nu).astype(float), (0, 1, 1), mode=("nearest", "nearest", "wrap")).reshape(F, n).T
    for outer in range(5):                                          # where the cloth lies on a leg the fitted skirt may stand off it but not sink into it
        AA = np.einsum("nfbi,nfci->nbc", A, A) / F + hard / F * np.einsum("nfb,nfc,nf->nbc", An, An, act * near); Ab = np.einsum("nfbi,nfi->nb", A, G_) / F + hard / F * np.einsum("nfb,nf,nf->nb", An, gn, act * near); Lc = np.linalg.eigvalsh(AA)[:, -1] + 8 * lam; y, t0 = w.copy(), 1.0
        for _ in range(its):
            nb = (lambda q: np.roll(q, 1, 1) + np.roll(q, -1, 1) + np.concatenate([q[1:], q[-1:]]) + np.concatenate([q[:1], q[:-1]]) - 4 * q)(y.reshape(nv, nu, -1)).reshape(n, -1)
            g = np.einsum("nbc,nc->nb", AA, y) - Ab - lam * nb; w1 = simplex(y - g / Lc[:, None]); w1 = wi * keep + w1 * (1 - keep); t1 = (1 + np.sqrt(1 + 4 * t0 * t0)) / 2; y = w1 + (t0 - 1) / t1 * (w1 - w); w, t0 = w1, t1
        X = np.einsum("nfbi,nb->nfi", A, w); sink = gn - (X * N_).sum(2); act = (sink > 0) * 1.0
        log(f"fit {outer}: rms {np.sqrt(((X - G_) ** 2).sum(2).mean()) * 100:.2f} cm, sunk > 1 cm {((sink > 0.01) & ct).sum()} of {ct.sum()}, deepest {(sink * ct).max() * 100:.1f} cm")
    W = np.zeros((n, NB)); W[:, bi] = w; W = w0.reshape(n, NB) * keep + W * (1 - keep)
    if store:
        np.savez_compressed(store, P=P, W=W.astype(np.float32))
    return _wfun(W.reshape(nv, nu, NB), zs, th)


_sz, _st = np.arange(0.12, 1.241, 0.02), np.arange(-180, 180, 3.0)
SKR = ring_interp(slim_table(_sz, _st, IP([0.1, 0.9, 1.1, 1.2], [0.012, 0.012, 0.010, 0.007]), lambda z: 0.045 * float(np.clip((0.95 - z) / 0.8, 0, 1))), _sz, _st)


def skirt_r(T, Z):
    a = np.radians(T); amp = np.interp(Z, [0.13, 0.4, 0.7, 1.0, 1.12, 1.17], [0.0140, 0.0120, 0.0088, 0.0050, 0.0022, 0.0008]); f = 0.85 * pipe(NF * a + 0.45 * np.sin(3 * a + 0.6) + 0.3 * np.sin(5 * a), 0.12) + 0.28 * np.sin(5 * a + 1.0)
    return SKR(T, Z) + amp * (1 + f)


def sx(pairs, back=False):
    """as thx, on the skirt's smooth surface"""
    zs, out = [], []; q = np.array(sorted(pairs)); q = [(z, float(np.interp(z, q[:, 0], q[:, 1]))) for z in np.linspace(q[0, 0], q[-1, 0], 19)]
    for z, x in q:
        t = np.linspace(0, 80, 321); th = 180 - t if back else t; r = gaussian_filter1d(skirt_r(th, 0 * th + z), 45, mode="nearest"); i = int(np.argmax(r * np.sin(np.radians(th)) >= x)); zs.append(z); out.append(th[i])
    return IP(zs, out)


def legs():
    pc = Piece("f_legs_fancy")
    skin_layer(pc, "cloth_main", lambda V: (V[:, 2] > 0.13) & (V[:, 2] < 1.19) & (body.arm_w < 0.3), cuts=[((0, 0, 0.165), (0, 0, -1)), ((0, 0, 1.16), (0, 0, 1))], lift=0.0050, smooth=3, extra=run_extra(0.0065, 0.0050, 0.013), uv=leg_uv, period=0.55, tag="leggings")
    nu, nv = (240, 44) if FAST else (384, 80); T = -180 + 360 * np.arange(nu) / nu; V, Th = np.meshgrid(np.linspace(0, 1, nv), T, indexing="ij"); lo = lambda t: S_LO + 0.005 * np.sin(np.radians(np.asarray(t, float)) * 3 + 1); hi = lambda t: S_HI + 0 * np.asarray(t, float); Z = lo(Th) + (hi(Th) - lo(Th)) * V; r = skirt_r(Th, Z); P = pol(Th, Z, r)
    def w0(t, z):
        s = np.sin(np.pi / 2 * np.clip(SKR(t, z) * np.sin(np.radians(t)) / 0.10, -1, 1))[..., None]; return skirtW(t, z, 1) * (1 + s) / 2 + skirtW(t, z, -1) * (1 - s) / 2
    W = drape_weights(SKR, w0, S_LO, S_HI, IP([0.14, 0.6, 1.0, 1.1], [1.45, 1.35, 1.12, 1.0]), store=f"{ART}/fancy/source/skirt_weights.npz")(Th, Z)
    c = Cloth("skirt", P, np.zeros((nv, nu + 1, 2)), "dam_crim", W, wrap=True, weight_fix=0.25, pin_curve=sstep(1.168, 1.03, Z[:, 0])); c.on_layers = 0.0055; c.max_off, c.sigma, c.hidden = 0.009, 6.0, True

    def trim(pc):
        O = run_offset(c, 0.008) / 0.008; O = smooth_grid(O, 10, wrap=True); O = O * np.maximum(1, 0.85 / np.maximum(np.linalg.norm(O, axis=2, keepdims=True), 0.3)); k = np.interp(Z, [0.95, 1.05, 1.168], [1.0, 0.75, 0.40])[..., None]; U = Src(c.P, O * k, c.W, lo, hi, True); V_ = Src(c.P + O * k * 0.0085, O * np.maximum(k, 0.6), c.W, lo, hi, True); q = 1 if FAST else 1.6; H = S_LO + 0.060
        F_ = lambda a: (lambda z: a + 0 * z); n = lambda d: int(d / 1.5 * q) + 1; nvv = nv
        for a in range(-180, 180, 60):                           # the skirt beneath, six gores so the damask stays upright
            patch(pc, U, F_(a), F_(a + 60), "dam_crim", nu=n(60), nv=nvv, name="under"); b = patch(pc, U, F_(a), F_(a + 60), "dam_hem", 0.0020, hi=lambda t: lo(t) + 0.066, nu=n(60), nv=5, name="under_hem"); edge(pc, b, "top", 0.0095, 0.0042); edge(pc, b, "hem", 0.0050, 0.0040, "cord")
        b = patch(pc, U, F_(-180), F_(180), "velvet", 0.006, lo=lambda t: 0 * t + 1.140, nu=121, nv=4, name="waistband"); edge(pc, b, "top", 0.006, 0.004)
        f0 = sx([(1.17, 0.040), (1.0, 0.052), (0.7, 0.078), (0.27, 0.112)]); f1 = sx([(1.17, 0.082), (1.0, 0.094), (0.7, 0.120), (0.27, 0.155)]); bk = sx([(1.17, 0.048), (1.0, 0.075), (0.7, 0.110), (0.27, 0.150)], True); ol = lambda t: 0.262 + 0.004 * np.sin(np.radians(np.asarray(t, float)) * 4)
        up = lambda t: ol(t) + 0.060
        for s in (1, -1):
            G = lambda a, b: ((lambda z: s * a(z)), (lambda z: s * b(z))) if s > 0 else ((lambda z: s * b(z)), (lambda z: s * a(z))); e0, e1 = ("e0", "e1") if s > 0 else ("e1", "e0"); m1 = lambda z: f0(z) + (bk(z) - f0(z)) / 3; m2 = lambda z: f0(z) + (bk(z) - f0(z)) * 2 / 3
            for a, b in ((f0, m1), (m1, m2), (m2, bk)):
                o = patch(pc, V_, *G(a, b), "dam_teal", lo=ol, nu=n(50), nv=nvv, name="over"); OUTER.append(o)
                h = patch(pc, V_, *G(a, b), "velvet", 0.0024, lo=ol, hi=up, nu=n(50), nv=5, name="over_hem"); edge(pc, h, "hem", 0.0050, 0.0045, "cord"); edge(pc, h, "top", 0.0095, 0.0042, span=(0.0, 1.0))
                if a is f0:
                    edge(pc, o, e0, 0.0055, 0.0050, "cord", step=0.015)
            v = patch(pc, V_, *G(f0, f1), "velvet", 0.0034, lo=ol, nu=n(14), nv=nvv, name="front_band"); edge(pc, v, e1, 0.0100, 0.0042, step=0.015, span=(0.07, 1))
            o = patch(pc, V_, *(G(bk, lambda z: 180 + 0 * z)), "dam_crim", 0.0, lo=ol, nu=n(33), nv=nvv, center=1.0 if s > 0 else 0.0, name="back_panel"); OUTER.append(o); edge(pc, o, e0, 0.0100, 0.0045, step=0.015, span=(0.07, 1))
            h = patch(pc, V_, *(G(bk, lambda z: 180 + 0 * z)), "velvet", 0.0024, lo=ol, hi=up, nu=n(33), nv=5, name="over_hem"); edge(pc, h, "hem", 0.0050, 0.0045, "cord"); edge(pc, h, "top", 0.0095, 0.0042)
        SKIRT["c"] = c; OUTER.append(Cloth("under", np.concatenate([c.P, c.P[:, :1]], 1), None, "", np.concatenate([c.W, c.W[:, :1]], 1)))
    CLOTHS.append((pc, c, trim)); return pc


# ================================================================ WAIST
def purse(pc, p, o, w, width=0.132, height=0.158, depth=0.046):
    """soft velvet purse: full round bottom with gathers, a round flap edged with gold"""
    o = unit(np.array([o[0], o[1], 0.0])); s = np.cross(UP, o); nv, nu = 20, 56; A = np.arange(nu) / nu * 2 * np.pi; V = np.linspace(0, 1, nv); sq = lambda x, e: np.sign(x) * np.abs(x) ** e
    g = np.interp(V, [0, 0.05, 0.16, 0.36, 0.7, 1], [0.06, 0.48, 0.82, 1.0, 0.90, 0.74]); d = np.interp(V, [0, 0.06, 0.3, 0.7, 1], [0.06, 0.62, 1.0, 0.86, 0.60]); g, d = g1(g, 0.8, mode="nearest"), g1(d, 0.8, mode="nearest"); f = 1 + 0.030 * np.sin(np.pi * V)[:, None] * np.sin(11 * A)[None]
    Q = p + s * (sq(np.cos(A), 0.8)[None] * g[:, None] * f * width / 2)[..., None] + o * ((sq(np.sin(A), 0.8)[None] * d[:, None] * f * 0.5 + 0.5) * depth)[..., None] + UP * ((V - 1) * height)[:, None, None]
    pc.cloth(Cloth("purse", Q, np.dstack(np.broadcast_arrays(np.arange(nu + 1)[None] / nu, V[:, None] * height / 0.4)), "velvet", np.broadcast_to(w, (nv, nu, NB)).copy(), wrap=True))
    T, q = np.meshgrid(np.linspace(0, 1, 16), np.linspace(-1, 1, 17), indexing="ij"); y = np.minimum(T / 0.3, 1.0); z = np.where(T < 0.3, 0.007 * np.sin(np.pi * y / 2), 0.007 - (T - 0.3) / 0.7 * height * 0.60 * np.sqrt(np.clip(1 - 0.80 * q ** 2, 0, 1)))
    hw = width / 2 * np.interp(T, [0, 0.3, 1], [0.76, 0.84, 0.97]); out = y * depth * 0.90 + 0.005 * np.sin(np.pi * T) + 0.0075 * sstep(0.3, 0.8, T) - 0.012 * np.abs(q) ** 3 * sstep(0.2, 0.6, T); Q = p + s * (q * hw)[..., None] + o * (out + 0.002)[..., None] + UP * z[..., None]
    c = Cloth("flap", Q, np.dstack([q * 0.16, T * 0.3]), "velvet", np.broadcast_to(w, (16, 17, NB)).copy()); N = unit(np.cross(np.gradient(Q, axis=1), np.gradient(Q, axis=0))); c.N = N if (N * o).sum() > 0 else -N; plate(pc, c, 0.0028, "rope", 0.0036)


def waist():
    pc = Piece("f_waist_fancy")
    pc.after = waist_parts; return pc


def waist_parts(pc):
    from mathutils.kdtree import KDTree
    Vs, Fs, Ws, k = [], [], [], 0
    for c in OUTER:
        a, b = c.P.shape[:2]; Vs.append(c.P.reshape(-1, 3)); Ws.append(np.asarray(c.W).reshape(-1, NB)); Fs += [(k + i * b + j, k + i * b + j + 1, k + (i + 1) * b + j + 1, k + (i + 1) * b + j) for i in range(a - 1) for j in range(b - 1)]; k += a * b
    if not Vs:                                                  # waist alone: the bare hips
        T, Z = np.meshgrid(np.arange(-180, 181, 3.0), np.arange(0.62, 1.24, 0.02)); g = pol(T, Z, skirtR(T, Z) + 0.012); Vs, Ws = [g.reshape(-1, 3)], [skirtW(T, Z, 0).reshape(-1, NB)]; a, b = T.shape; Fs = [(i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j) for i in range(a - 1) for j in range(b - 1)]
    Vs, Ws = np.vstack(Vs), np.vstack(Ws); bv = B.BVHTree.FromPolygons(Vs.tolist(), Fs); kd = KDTree(len(Vs)); [kd.insert(p, i) for i, p in enumerate(Vs)]; kd.balance()

    def surf(th, z):
        out = []
        for t, q in zip(np.ravel(th).astype(float), np.ravel(z).astype(float)):
            d = radial(np.array([t]))[0]; o = np.array([0, float(cy(q)), q]); h = body.ray(bv, o + d * 0.6, -d, 0.6); out.append(np.nan if h is None else (h - o) @ d)
        out = np.array(out); bad = ~np.isfinite(out); out[bad] = hipR(np.ravel(th)[bad], np.clip(np.ravel(z)[bad], 0.2, 1.24)) + 0.02; return out
    wt = lambda P: np.array([np.mean([Ws[i] for _p, i, _d in kd.find_n(p, 8)], 0) for p in np.atleast_2d(P)])
    ang = lambda P: np.degrees(np.arctan2(P[:, 0], -(P[:, 1] - cy(P[:, 2]))))

    def drape(th, z, lift, rad=0.0, smooth=1.5):                # a line lying on the clothes
        r = surf(th, z) + lift; r = np.maximum(g1(r, smooth, mode="nearest"), r - 0.001); P = pol(th, z, r); return P, radial(th), wt(P)

    def ringbelt(zf, w, th, lift, row, mat, sig):
        T = np.linspace(-180, 180, 144, endpoint=False); Z = zf(T); S5 = np.array([maximum_filter1d(surf(T, Z + d * w), 3, mode="wrap") for d in (-0.5, -0.25, 0, 0.25, 0.5)]); sl = np.clip(g1((S5[4] - S5[0]) / w, sig, mode="wrap"), -0.9, 0.9); r = np.max([S5[i] - sl * d * w for i, d in enumerate((-0.5, -0.25, 0, 0.25, 0.5))], 0); r = np.maximum(g1(r, sig, mode="wrap"), r - 0.0015) + lift + th / 2;      # leans with the clothes under it
        W = hipW(T, np.clip(Z, WZ[0], WZ[-1]))
        pc.ribbon(pol(T, Z, r), unit(radial(T) - UP * sl[:, None]), W, w, th, row, mat, seg=10, closed=True, flat=True, tag="belt"); f = lambda t, dz: float(np.interp((t + 180) % 360 - 180, np.append(T, 180), np.append(r + sl * dz, r[0] + sl[0] * dz))) + th / 2
        return lambda t, dz=0.0: (pol(np.array([float(t)]), np.array([float(zf(t)) + dz]), np.array([f(t, dz)]))[0], radial(np.array([float(t)]))[0], hipW(np.array([float(t)]), np.array([float(np.clip(zf(t), WZ[0], WZ[-1]))]))[0])
    P_ = lambda ks, vs: (lambda t: np.interp((np.asarray(t, float) + 180) % 360 - 180, ks, vs))
    zh = P_([-180, -140, -100, -60, -20, 0, 14, 35, 90, 140, 165, 180], [1.128, 1.150, 1.168, 1.172, 1.160, 1.140, 1.115, 1.088, 1.062, 1.080, 1.104, 1.128]); zh2 = lambda t: g1(np.pad(zh(np.arange(-180, 180, 3.0)), 20, mode="wrap"), 3)[np.clip(np.round((((np.asarray(t, float) + 180) % 360)) / 3).astype(int) + 20, 0, 159)]
    zh3 = lambda t: np.interp((np.asarray(t, float) + 180) % 360, np.arange(0, 363, 3.0), np.append(zh2(np.arange(-180, 180, 3.0)), zh2(-180.0)))
    hip = ringbelt(zh3, 0.013, 0.0032, 0.0012, "lstrap", "leather2", 2.0)
    zb = per([0, 30, 90, 140, 180], [1.150, 1.158, 1.182, 1.192, 1.194]); at = ringbelt(zb, 0.036, 0.0045, 0.0035, "lbelt", "leather", 3.0)
    for t in (24, 48, 76, 104, 132, 156, 180, -156, -132, -104, -76, -48, -24):
        p, o, w = at(t); pc.disc(p + o * 0.0006, o, UP, 0.0092 if t in (24, 76, 180, -76, -24, 132, -132) else 0.0065, w, "coin0" if t % 2 else "medal", thick=0.0018, seg=14, tag="stud")
    for t in range(-174, 180, 12):
        if abs(t) > 14:
            for d in (-1, 1):
                p, o, w = at(t, d * 0.0125); pc.bead(p, o, 0.0021, 0.0012, w, seg=6, rows=3, tag="dot")
    # buckle and the long hanging tongue
    p, o, w = at(-3); p = p + o * 0.0035; pc.torus(p, o, 0.0245, 0.0036, w, seg=26, ring=8, tag="buckle"); s_ = unit(np.cross(UP, o)); pc.ribbon(np.array([p - s_ * 0.026 + o * 0.002, p + o * 0.004, p + s_ * 0.026 + o * 0.003]), o, w, 0.0055, 0.0045, "plain", tag="prong")
    z = np.linspace(1.163, 0.700, 44); th = np.degrees(np.arcsin(np.clip(0.010 / 0.16, -1, 1))) + 0 * z; r = np.max([surf(th + d, z) for d in (-5, 0, 5)], 0); r[0:5] = np.maximum(r[0:5], np.linalg.norm((at(3)[0] - [0, cy(1.15), 0])[:2]) + 0.001); r = np.maximum.accumulate(r); r = np.maximum(g1(r, 2.5, mode="nearest"), r) + 0.0045; P = pol(th, z, r)
    W = wt(pol(th, z, r - 0.006)); W = W * 0.5 + W * [1.0] * 0.5; W = g1(W, 2.0, axis=0, mode="nearest"); W[:4] = at(3)[2]; oo = np.broadcast_to(radial(np.array([th[0]]))[0], P.shape); pc.ribbon(P, oo, W, 0.030, 0.0042, "lbelt", "leather", seg=10, flat=True, tag="tongue", taper=[1] * 20 + [0.95, 0.35])
    for i in (8, 14, 20, 26, 32):
        pc.disc(P[i] + oo[i] * 0.0026, oo[i], UP, 0.0072, W[i], "coin0", thick=0.0016, seg=12, tag="stud")
    pc.ribbon(P[-6:] + oo[-6:] * 0.0008, oo[-6:], W[-4], 0.0318, 0.0052, "plain", seg=10, flat=True, tag="tip", taper=[1, 1, 1, 0.93, 0.36]); pc.disc(P[-5] + oo[0] * 0.0032, oo[0], UP, 0.0085, W[-4], "medal", thick=0.002, seg=14, tag="tip_medal")
    # purse, her left
    t0, z0 = 56.0, 1.040; zz = np.linspace(z0 - 0.13, z0, 8); rr = surf(t0 + 0 * zz, zz).max() - 0.006; p = pol(np.array([t0]), np.array([z0]), np.array([rr]))[0]; o = radial(np.array([t0]))[0]; w = wt(p + DOWN * 0.05)[0]; purse(pc, p, o, w)
    q = p + o * 0.0545 + DOWN * 0.062; [pc.disc(q + UP * d, o + UP * 0.1, UP, r_, w, cl, thick=0.0024, seg=14, tag="clasp") for d, r_, cl in ((0.014, 0.0085, "coin0"), (-0.004, 0.0120, "medal"), (-0.022, 0.0070, "coin0"))]; pc.bead(q + DOWN * 0.038, DOWN, 0.0045, 0.010, w, drop=0.6, tag="clasp_drop")
    s_ = np.cross(UP, o)
    for d, tb in ((-0.046, 44), (0.046, 68)):
        a, oa, wa = at(tb); pc.ribbon(np.array([at(tb, h)[0] + oa * 0.001 for h in np.linspace(0.0195, -0.030, 7)]), oa, wa, 0.013, 0.0036, "lstrap", "leather2", flat=True, tag="loop"); a = at(tb, -0.030)[0] + oa * 0.001; b = p + s_ * d + o * 0.020 + UP * 0.004; pc.torus(a + DOWN * 0.006, oa, 0.0075, 0.0018, wa, seg=14, ring=6, tag="ring")
        u = np.linspace(0, 1, 12)[:, None]; L = (a + DOWN * 0.012) * (1 - u) + b * u; r_ = np.maximum(np.hypot(L[:, 0], L[:, 1] - cy(L[:, 2])), surf(ang(L), L[:, 2]) + 0.005); L = pol(ang(L), L[:, 2], r_); chain(pc, L, radial(ang(L)), wa * (1 - u) + w * u, 0.0055, 0.0015, tag="purse_chain")
    # openwork brass ball with a tassel, her right
    t1, z1, rb = -60.0, 0.985, 0.031; r_ = surf(np.full(5, t1), np.linspace(z1 - 0.03, z1 + 0.03, 5)).max(); c0 = pol(np.array([t1]), np.array([z1]), np.array([r_ + rb + 0.0005]))[0]; o1 = radial(np.array([t1]))[0]; w1 = wt(c0 - o1 * rb)[0]; s1 = np.cross(UP, o1)
    a_ = np.linspace(0.02, np.pi - 0.02, 13); lathe(pc, c0, UP, [(-np.cos(x) * rb * 0.93, np.sin(x) * rb * 0.93) for x in a_], w1, "metal", seg=24, tag="ball")
    for h, q in ((0, 0.0024), (0.45, 0.0016), (-0.45, 0.0016), (0.82, 0.0018), (-0.82, 0.0018)):
        pc.torus(c0 + UP * h * rb, UP, rb * np.sqrt(1 - h * h) * 0.985, q, w1, seg=24, ring=5, tag="ball_ring")
    for i in range(8):                                          # pierced look: curved ribs crossing each other
        for sg in (-1, 1):
            x = np.linspace(0.42, np.pi - 0.42, 12); f = i * np.pi / 4 + sg * 0.55 * np.cos(x); L = c0 + rb * 0.985 * (UP * np.cos(x)[:, None] + np.sin(x)[:, None] * (s1 * np.cos(f)[:, None] + o1 * np.sin(f)[:, None])); pc.ribbon(L, unit(L - c0), w1, 0.0030, 0.0024, "plain", seg=5, tag="rib")
    pc.torus(c0 + UP * (rb + 0.005), s1, 0.006, 0.0016, w1, seg=12, ring=5, tag="ring"); chain(pc, np.array([c0 + DOWN * h for h in np.linspace(rb, rb + 0.016, 4)]), o1, w1, 0.0040, 0.0013, tag="ball_chain"); pc.tassel(c0 + DOWN * (rb + 0.016), DOWN, 0.075, 0.0105, w1, RNG)
    a, oa, wa = at(-20, -0.018); u = np.linspace(0, 1, 26); tt = -20 + (t1 + 20) * u; z = (a[2]) * (1 - u) + (z1 + rb + 0.012) * u - 0.030 * 4 * u * (1 - u); L = pol(tt, z, np.maximum(g1(surf(tt, z) + 0.006, 1.5, mode="nearest"), np.interp(u, [0, 0.8, 1], [0, 0, np.hypot(c0[0], c0[1] - cy(c0[2]))]))); chain(pc, L, radial(tt), wa * (1 - u)[:, None] + w1 * u[:, None], 0.0058, 0.0016, tag="ball_chain")
    # charm
    t2 = -36.0; z = np.linspace(at(t2)[0][2] - 0.016, 1.015, 14); L, ol_, wl = drape(t2 + 0 * z, z, 0.0050); chain(pc, L, ol_, wl, 0.0045, 0.0013, tag="charm_chain"); e = L[-1]; w2 = wl[-1]; e = pol(np.array([t2]), e[2:3], np.array([surf(np.full(5, t2), e[2] - np.linspace(0, 0.05, 5)).max() + 0.0055]))[0]; pc.disc(e + DOWN * 0.020, ol_[0], UP, 0.0165, w2, "medal", thick=0.0028, seg=8, tag="charm"); pc.bead(e + DOWN * 0.043, DOWN, 0.0045, 0.0085, w2, drop=0.6, tag="charm_drop"); pc.torus(e + DOWN * 0.001, ol_[0], 0.0045, 0.0013, w2, seg=10, ring=5)
    # long looping chain round her left side, with a pendant
    for t in (24, 160):
        q, o_, w_ = hip(t); pc.torus(q + o_ * 0.002, o_, 0.0115, 0.0024, w_, seg=18, ring=6, tag="ring")
    u = np.linspace(0, 1, 90); tt = 24 + 136 * u; z = PchipInterpolator([0, 0.10, 0.22, 0.36, 0.46, 0.60, 0.80, 1], [hip(24)[0][2] - 0.012, 0.985, 0.885, 0.822, 0.812, 0.850, 0.965, hip(160)[0][2] - 0.012])(u); L, O_, wl = drape(tt, z, 0.0070, smooth=2.5); wl = g1(wl, 3.0, axis=0, mode="nearest"); chain(pc, L, O_, wl, 0.0066, 0.0018, tag="long_chain")
    i = int(np.argmin(z)); w3 = wl[i]; e = L[i]; o3 = O_[i]; chain(pc, np.array([e + DOWN * h for h in np.linspace(0.004, 0.026, 4)]), o3, w3, 0.0045, 0.0014, tag="pendant_chain"); pc.disc(e + DOWN * 0.040, o3, UP, 0.0145, w3, "medal", thick=0.0028, seg=8, tag="pendant"); pc.bead(e + DOWN * 0.062, DOWN, 0.0075, 0.014, w3, drop=0.6, tag="pendant_drop")


# ================================================================ HEAD
def head():
    pc = Piece("f_head_fancy"); W = bone(Head=1.0); zc = 1.826; r = lambda t, z: headR(np.asarray(t, float), np.asarray(z, float)); r0 = r; r = lambda t, z: r0(t, z) + 0.0012; pt = lambda t, z, l: np.stack([(r(t, z) + l) * np.sin(np.radians(t)), HEAD_Y - (r(t, z) + l) * np.cos(np.radians(t)), z + 0 * np.asarray(t, float)], -1)
    T = np.arange(-180, 180, 3.0); wave = lambda t: zc + 0.0030 * np.cos(np.radians(t) * 360 / 21.5) * (np.abs(t) < 97); rr = g1(r(T, 0 * T + zc), 1.5, mode="wrap"); D = radial(T); L = np.stack([(rr + 0.0022) * np.sin(np.radians(T)), HEAD_Y - (rr + 0.0022) * np.cos(np.radians(T)), wave(T)], -1); pc.ribbon(L, D, W, 0.0068, 0.0032, "braid", seg=6, closed=True, tag="circlet"); pc.ribbon(L + UP * 0.0036 + D * 0.0004, D, W, 0.0026, 0.0026, "rope", seg=6, closed=True, tag="circlet_edge")
    one = lambda t, z, l: (pt(np.array([t]), np.array([z]), l)[0], radial(np.array([t]))[0])
    N_ = [0, 21.5, 43, 64.5, 86]; 
    for s in (1, -1):
        for a, b in zip(N_[:-1], N_[1:]):                       # little swags
            u = np.linspace(0, 1, 11); t = s * (a + (b - a) * u); z = zc - 0.004 - 0.0115 * 4 * u * (1 - u); pc.ribbon(pt(t, z, 0.0016), radial(t), W, 0.0022, 0.0020, "rope", seg=6, tag="swag"); p, o = one(s * (a + b) / 2, zc - 0.0185, 0.0024); pc.bead(p + DOWN * 0.001, DOWN, 0.0020, 0.0042, W, seg=6, drop=0.6, tag="swag_drop")
        for a in N_[1:]:
            p, o = one(s * a, zc, 0.0042); pc.disc(p, o, UP, 0.0072, W, "coin0", thick=0.0018, seg=12, tag="rosette"); q, _ = one(s * a, zc - 0.012, 0.0028); pc.bead(q + DOWN * 0.002, DOWN, 0.0028, 0.0068, W, seg=8, drop=0.6, tag="drop"); q, _ = one(s * a, zc + 0.008, 0.0030); pc.bead(q, UP, 0.0024, 0.0034, W, seg=6, tag="tip")
        for t, z, rd in ((6.5, zc + 0.002, 0.0062), (11.5, zc, 0.0045)):
            p, o = one(s * t, z, 0.0042); pc.disc(p, o, UP, rd, W, "coin0", thick=0.0016, seg=10, tag="side")
    p, o = one(0, zc + 0.002, 0.0046); pc.disc(p, o, UP, 0.0115, W, "medal", thick=0.0026, seg=16, tag="centre"); pc.bead(p + UP * 0.0135, UP, 0.0034, 0.0062, W, drop=0.5, tag="crown"); q, _ = one(0, zc - 0.017, 0.0034); pc.bead(q, DOWN, 0.0042, 0.0100, W, drop=0.6, tag="centre_drop"); return pc


# ================================================================ FEET
def foot(s):
    pc = Piece("f_feet_fancy." + ("L" if s > 0 else "R")); cre = lambda V, N: 0.0014 * np.sin(V[:, 2] * 190 + 5 * V[:, 1] / 0.05) * sstep(0.105, 0.135, V[:, 2]); V, N, F = boot(pc, s, 0.190, "leather_shoe", "leather2", lift=0.0060, extra=cre); bv = B.BVHTree.FromPolygons(V.tolist(), [tuple(int(i) for i in f) for f in F])
    for k, a in enumerate(pc.v):
        a = a.copy(); a[a[:, 2] < 0.005, 2] -= 0.005; pc.v[k] = a

    def ring(f, z, lift, c=(0.153, -0.055)):
        out = []
        for t, h in zip(f, z):
            d = np.array([s * np.sin(np.radians(t)), -np.cos(np.radians(t)), 0]); o = np.array([s * c[0], c[1], h]); q = body.ray(bv, o + d * 0.25, -d, 0.25); out.append(o + d * (((q - o) @ d if q is not None else 0.05) + lift))
        return np.array(out)
    f = np.arange(0, 360, 6.0); z = 0.088 + 0.020 * np.cos(np.radians(f)); P = ring(f, z, 0.0025); P = g1(P, 1.2, axis=0, mode="wrap"); O = np.stack([s * np.sin(np.radians(f)), -np.cos(np.radians(f)), 0 * f + 0.25], -1); O = unit(O); W = body.weights(P); pc.ribbon(P, O, W, 0.0175, 0.0040, "lstrap", "leather2", seg=8, closed=True, flat=True, tag="strap")
    i = 11; buckle(pc, P[i] + O[i] * 0.0022, O[i], P[i + 1] - P[i - 1], W[i], 0.0195)
    f = np.linspace(100, 260, 30); P = ring(f, np.full(30, 0.0105), 0.0012); P[:, 2] = 0.0075; O = np.stack([s * np.sin(np.radians(f)), -np.cos(np.radians(f)), 0 * f], -1); pc.ribbon(P, O, body.weights(P + UP * 0.01), 0.022, 0.006, "lstrap", "leather2", seg=8, flat=True, tag="heel"); return pc


run("fancy", [("legs", legs), ("chest", chest), ("waist", waist), ("head", head), ("feet", foot)], ["trim", "border", "dam_crim", "dam_teal", "dam_hem", "velvet", "linen", "leather", "leather_shoe", "leather2", "cloth_main", "metal"])
