"""Female chainmail: mail coif with eye opening and round collar (head), sleeveless hauberk over blue cloth with crossed straps and mail sleeves
(chest), two belts with rings, chains, pouch (waist), split mail skirt over a ragged blue one, mail leggings, knee cops (legs), mail gauntlets
over leather gloves (hands), brown boots with a mail flap (feet).

One ring size everywhere: all mail is laid out in metres (`tube_mail`, `grid_mail`: rings per row change in steps along a row, as a real mail
maker does it; `arap`: least-stretch layout for the body of the hauberk and the hands).

  blender -b --factory-startup --python tools/blender/outfit56/outfits/chainmail.py -- [--fast] [--nosolve] [--only=chest,legs]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from mathutils.bvhtree import BVHTree

MT, RING, ROWH = 0.16, 0.010, 0.16 / 24        # mail tile, ring and row pitch in metres


# ================================================================ meshes
def tris(F):
    return np.array([(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)], int)


def clip(X, F, f):
    """keep the part of a mesh where f >= 0, cut cleanly; X = point attributes (n x k), interpolated along the cut"""
    f = np.where(np.abs(f) < 1e-6, 0.0, f); new, out, idx, cut = [], [], {}, {}
    def old(i):
        if i not in idx:
            idx[i] = len(new); new.append(X[i])
        return idx[i]
    def mid(i, j):
        k = (min(i, j), max(i, j))
        if k not in cut:
            a, b = k; t = f[a] / (f[a] - f[b]); cut[k] = len(new); new.append(X[a] * (1 - t) + X[b] * t)
        return cut[k]
    for q in F:
        s = [f[i] >= 0 for i in q]
        if all(s):
            out.append([old(i) for i in q]); continue
        if not any(s):
            continue
        g = []
        for i, j in zip(q, list(q[1:]) + [q[0]]):
            if f[i] >= 0:
                g.append(old(i))
            if f[i] * f[j] < 0:
                g.append(mid(i, j))
        g = [a for a, b in zip(g, g[1:] + g[:1]) if a != b]
        if len(g) > 2:
            out.append(g)
    return np.array(new).reshape(-1, X.shape[1]), out


def pack(V, N, W):
    return np.hstack([V, N, W])


def unpack(X):
    return X[:, :3], unit(X[:, 3:6]), X[:, 6:6 + NB]


def add_uv(pc, V, F, mat, W, s, u, P, v, T, tag):
    """UVs in metres / T; faces that cross the seam (s jumps from 1 to 0) get u + P on the low side"""
    key, nv, nu, nw, nf = {}, [], [], [], []
    for f in F:
        a = s[f]; far = P > 0 and a.max() - a.min() > 0.5; g = []
        for i, x in zip(f, a):
            k = (int(i), bool(far and x < 0.5))
            if k not in key:
                key[k] = len(nv); nv.append(V[i]); nw.append(W[i]); nu.append(((u[i] + P * k[1]) / T, v[i] / T))
            g.append(key[k])
        nf.append(g)
    pc.add(np.array(nv), nf, np.array(nu), mat, np.array(nw), tag=tag)


def profile(a, r, n=48):
    """mean radius over the angle a (0..1) in n bins, closed"""
    k = (a * n).astype(int) % n; c = np.bincount(k, minlength=n); m = np.bincount(k, r, minlength=n) / np.maximum(c, 1); g = np.nonzero(c)[0]; m = np.interp(np.arange(n), np.concatenate([g - n, g, g + n]), np.tile(m[g], 3)); return gaussian_filter1d(m, 1.0, mode="wrap")


def around(m):
    a = (np.arange(len(m)) + 0.5) / len(m) * 2 * np.pi; p = np.column_stack([m * np.cos(a), m * np.sin(a)]); return np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)


def tube_mail(pc, X, F, tf, ab, tag, step=0.17):
    """mail round a tube-like mesh: tf(V) = metres along it, ab(V) = the two coordinates across it. The rings per row change from band to band, never the ring"""
    V = X[:, :3]; t = tf(V); A, C = ab(V); g = np.arange(t.min(), t.max() + 0.01, 0.01); cen = []
    for x in g:
        m = np.abs(t - x) < 0.009
        cen.append([(A[m].min() + A[m].max()) / 2, (C[m].min() + C[m].max()) / 2] if m.sum() > 6 else [np.nan] * 2)
    cen = np.array(cen); ok = np.isfinite(cen[:, 0]); cen = np.column_stack([gaussian_filter1d(np.interp(g, g[ok], cen[ok, j]), 2.0, mode="nearest") for j in (0, 1)])
    def polar(V):
        t = tf(V); A, C = ab(V); A = A - np.interp(t, g, cen[:, 0]); C = C - np.interp(t, g, cen[:, 1]); return t, np.arctan2(C, A) / (2 * np.pi) + 0.5, np.hypot(A, C)
    t, a, r = polar(V); per = np.full(len(g), np.nan)
    for i, x in enumerate(g):
        m = np.abs(t - x) < 0.012
        if m.sum() > 14:
            per[i] = around(profile(a[m], r[m])).sum()
    ok = np.isfinite(per); per = gaussian_filter1d(np.interp(g, g[ok], per[ok]), 1.0, mode="nearest"); cuts, lo, hi = [], per[0], per[0]
    for x, p in zip(g, per):
        lo2, hi2 = min(lo, p), max(hi, p)
        if hi2 / lo2 > 1 + step:
            cuts.append((round(x / ROWH) + 0.5) * ROWH); lo2 = hi2 = p
        lo, hi = lo2, hi2
    for a0, a1 in zip([-9] + cuts, cuts + [9]):
        Y, G = clip(X, F, tf(X[:, :3]) - a0)
        if len(G):
            Y, G = clip(Y, G, a1 - tf(Y[:, :3]))
        if not len(G):
            continue
        v, a, r = polar(Y[:, :3]); L = around(profile(a, r)); cum = np.concatenate([[0], np.cumsum(L)]) / L.sum(); m = (g > a0) & (g < a1); p = (per[m].max() * per[m].min()) ** 0.5 if m.any() else L.sum(); P = round(p / RING) * RING
        s = np.interp(a, np.linspace(0, 1, len(cum)), cum); add_uv(pc, Y[:, :3], G, "mail", Y[:, 6:6 + NB], s, s * P, P, v, MT, tag)


def grid_mail(pc, P, W, v, tag, closed=False, fields=(), step=0.15, q=RING, sign=1.0):
    """mail on a grid whose rows are rows of rings: v = metres along it per row. fields: grids, kept where >= 0"""
    if closed:
        P, W, fields = np.concatenate([P, P[:, :1]], 1), np.concatenate([W, W[:, :1]], 1), [np.concatenate([f, f[:, :1]], 1) for f in fields]
    nv, nu = P.shape[:2]; d = np.linalg.norm(np.diff(P, axis=1), axis=2); per = d.sum(1); b = [0]; lo = hi = per[0]
    for i in range(1, nv):
        lo, hi = min(lo, per[i]), max(hi, per[i])
        if hi / max(lo, 1e-6) > 1 + step and i > b[-1] + 1 and i < nv - 1:
            b.append(i - 1); lo, hi = min(per[i - 1], per[i]), max(per[i - 1], per[i])
    b.append(nv - 1)
    for i0, i1 in zip(b[:-1], b[1:]):
        k = slice(i0, i1 + 1); n = i1 + 1 - i0; L = d[k].mean(0); s = np.concatenate([[0], np.cumsum(L)]) / L.sum(); Q = max(1, round((per[k].max() * per[k].min()) ** 0.5 / q)) * q
        U = np.broadcast_to(s * Q * sign, (n, nu)); X = np.hstack([P[k].reshape(-1, 3), W[k].reshape(-1, NB), U.reshape(-1, 1), np.repeat(v[k], nu)[:, None]] + [f[k].reshape(-1, 1) for f in fields]); F = quads(n, nu)
        for j in range(len(fields)):
            X, F = clip(X, F, X[:, 5 + NB + j]) if len(F) else (X, F)
        if len(F):
            pc.add(X[:, :3], F, X[:, 3 + NB:5 + NB] / MT, "mail", X[:, 3:3 + NB], tag=tag)


def quads(nv, nu, wrap=False):
    return [[i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j] for i in range(nv - 1) for j in range(nu if wrap else nu - 1)]


def grid_edge(P, N, W, fields, wrap=False):
    X = np.hstack([P.reshape(-1, 3), N.reshape(-1, 3), W.reshape(-1, NB)] + [f.reshape(-1, 1) for f in fields]); F = quads(*P.shape[:2], wrap)
    for j in range(len(fields)):
        X, F = clip(X, F, X[:, 6 + NB + j])
    return X, F


def arap(V, F, s, P, v0, it=25):
    """least-stretch layout of a mesh in metres that stays whole round the seam: returns u, v per point. s 0..1 round it, P its length in whole rings"""
    T = tris(F); p = V[T]; e1 = p[:, 1] - p[:, 0]; e2 = p[:, 2] - p[:, 0]; l = np.linalg.norm(e1, axis=1) + 1e-12; x = (e1 * e2).sum(1) / l; y = np.linalg.norm(np.cross(e1, e2), axis=1) / l; ok = y > 1e-7; T, l, x, y = T[ok], l[ok], x[ok], y[ok]
    L = np.zeros((len(T), 3, 2)); L[:, 1, 0] = l; L[:, 2, 0] = x; L[:, 2, 1] = y; a = s[T]; far = (a.max(1) - a.min(1) > 0.5) & (P > 0); J = np.where(far[:, None] & (a < 0.5), P, 0.0); U = np.column_stack([s * P if P else s, v0]); n = len(V)
    q = U[T].copy(); q[..., 0] += J; ar = ((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0]))
    if ar.sum() < 0:
        L[..., 1] *= -1
    E = [(0, 1, 2), (1, 2, 0), (2, 0, 1)]; w = []
    for i, j, k in E:
        a_, b_ = L[:, i] - L[:, k], L[:, j] - L[:, k]; w.append(np.clip((a_ * b_).sum(1) / (np.abs(a_[:, 0] * b_[:, 1] - a_[:, 1] * b_[:, 0]) + 1e-12), 0.05, 6))
    I = np.concatenate([T[:, i] for i, j, k in E]); K = np.concatenate([T[:, j] for i, j, k in E]); ww = np.concatenate(w); A = coo_matrix((np.concatenate([ww, ww, -ww, -ww]), (np.concatenate([I, K, I, K]), np.concatenate([I, K, K, I]))), (n, n)).tocsc(); A = A + coo_matrix(([1e-6] * n, (range(n), range(n))), (n, n)).tocsc(); lu = splu(A)
    for _ in range(it):
        q = U[T].copy(); q[..., 0] += J; a_ = b_ = 0
        for (i, j, k), c in zip(E, w):
            e, f = L[:, j] - L[:, i], q[:, j] - q[:, i]; a_ = a_ + c * (e * f).sum(1); b_ = b_ + c * (e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0])
        m = np.hypot(a_, b_) + 1e-15; co, si = a_ / m, b_ / m; R = np.zeros((n, 2))
        for (i, j, k), c in zip(E, w):
            e = L[:, j] - L[:, i]; g = np.column_stack([co * e[:, 0] - si * e[:, 1], si * e[:, 0] + co * e[:, 1]]); g[:, 0] -= J[:, j] - J[:, i]; g = g * c[:, None]; np.add.at(R, T[:, j], g); np.add.at(R, T[:, i], -g)
        U = lu.solve(R + 1e-6 * U)
    q = U[T].copy(); q[..., 0] += J; r = np.linalg.norm(q[:, 1] - q[:, 0], axis=1) / l; log("   mail layout: stretch 5..95 %:", np.round(np.percentile(r, [5, 50, 95]), 2)); return U[:, 0], U[:, 1]


# ================================================================ edges, straps
def runs(V, F, sel=None):
    """edges of a mesh as point lists; sel(V) -> bool keeps parts of them. -> [(indices, closed)]"""
    out = []
    for l in loops(F):
        l = np.array(l)
        if len(l) < 5:
            continue
        m = np.ones(len(l), bool) if sel is None else np.asarray(sel(V[l]), bool)
        if m.all():
            out.append((l, True)); continue
        if not m.any():
            continue
        k = int(np.nonzero(~m)[0][0]); l, m = np.roll(l, -k), np.roll(m, -k); g = np.split(np.arange(len(l)), np.nonzero(np.diff(m.astype(int)))[0] + 1); out += [(l[i], False) for i in g if m[i[0]] and len(i) > 4]
    return out


def edging(pc, X, F, sel, width, height, mat="leather", off=0.0, smooth=1.5, row="strap", step=0.009):
    V, N, W = unpack(X)
    for l, closed in runs(V, F, sel):
        if closed:
            l = np.append(l, l[0])
        L = np.linalg.norm(np.diff(V[l], axis=0), axis=1).sum(); n = max(8, int(L / step)); p, o, w = resample(V[l], n + closed, N[l], W[l])
        if closed:
            p, o, w = p[:-1], o[:-1], w[:-1]
        g = lambda a, k: gaussian_filter1d(a, k, axis=0, mode="wrap" if closed else "nearest"); p, o = g(p, smooth), unit(g(o, 3)); pc.ribbon(p + o * off, o, w, width, height, row, mat, flat=True, closed=closed, tag="edging")


class Surf:
    def __init__(self, V, F):
        self.V = V; self.t = BVHTree.FromPolygons(V.tolist(), [tuple(int(i) for i in f) for f in F])

    def hit(self, o, d, far=0.6):
        """the surface seen from outside, looking along -d toward o"""
        d = unit(np.asarray(d, float)); o = np.asarray(o, float); h = self.t.ray_cast(Vector(o + d * far), Vector(-d), far)
        if h[0] is None:
            return None, None
        n = np.array(h[1]); return np.array(h[0]), n if n @ d > 0 else -n


def taut(S, C, pts, n, lift, sg=3.0):
    """a strap's way over a surface through rough points (n x 3), seen from C; it bridges hollows"""
    pts = np.array(pts, float); k = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]); q = PchipInterpolator(k, pts)(np.linspace(0, k[-1], n)); C = np.asarray(C, float); d = unit(q - C); r = np.full(n, np.nan); O = d.copy()
    for i in range(n):
        h, m = S.hit(C, d[i], 0.5)
        if h is not None:
            r[i] = (h - C) @ d[i]; O[i] = m
    g = np.isfinite(r); r = np.interp(np.arange(n), np.nonzero(g)[0], r[g])
    for _ in range(3):
        r = np.maximum(gaussian_filter1d(r, sg, mode="nearest"), r)
    r = gaussian_filter1d(r, 1.5, mode="nearest"); O = unit(gaussian_filter1d(O, 4, axis=0, mode="nearest")); P = C + d * r[:, None] + O * lift; return P, O, gaussian_filter1d(body.weights(P), 3, axis=0, mode="nearest")


def leather(pc, P, O, W, width, thick=0.0040, taper=None, mat="leather", tag="strap"):
    pc.ribbon(P, O, W, width, thick, "strap", mat, seg=10, flat=True, taper=taper, tag=tag)


def limb_strap(pc, sg, limb, t, ph0, ph1, off, width, bk=None, W1=None, ring=None):
    """strap round an arm or leg at t from angle ph0 to ph1 (360 apart = closed), a buckle at angle bk"""
    n = 60; closed = ph1 - ph0 >= 360; ph = np.linspace(ph0, ph1, n, endpoint=not closed)[None]; P = (arm_tools(sg)[2] if limb == "arm" else leg_ring(sg))(np.full(ph.shape, t), ph, off)[0]; c = P.mean(0) if closed else None
    if closed:
        O = P - c; O[:, 0 if limb == "arm" else 2] = 0
    else:
        a = np.radians(ph[0]); O = np.column_stack([sg * np.sin(a), -np.cos(a), 0 * a]) if limb == "leg" else np.column_stack([0 * a, -np.sin(a), np.cos(a)])
    O = unit(O); W = np.broadcast_to(W1, (n, NB)) if W1 is not None else body.weights(P); pc.ribbon(P, O, W, width, 0.0038, "strap", "leather", seg=10, closed=closed, flat=True, tag="limb strap")
    for b, kind in ((bk, 0), (ring, 1)):
        if b is not None:
            i = int(np.argmin(np.abs(ph[0] - b))); al = P[min(i + 1, n - 1)] - P[i - 1]
            if kind:
                pc.torus(P[i] + O[i] * 0.003, O[i], width * 0.62, width * 0.11, W[i], seg=18, ring=6)
            else:
                buckle(pc, P[i] + O[i] * 0.0015, O[i], al, W[i], width * 1.05); j = slice(i, i + 7); leather(pc, P[j] + O[j] * np.linspace(0.0030, 0.0065, len(P[j]))[:, None], O[j], W[j], width * 0.9, 0.0032, [1, 1, 0.95, 0.4])


def teeth(s, tear, seed, small=0.012):
    """0..1: big uneven tears (1 = torn up highest) at arclengths s, small nicks between"""
    r = np.random.default_rng(seed); out = np.zeros(np.shape(s)); x = s.min() - tear
    while x < s.max() + tear:
        w = tear * r.uniform(0.25, 0.75); a = r.uniform(0.30, 1.0); k = r.uniform(-0.6, 0.6); d = (s - x) / w; out = np.maximum(out, a * np.clip(1 - np.where(d > 0, d / (1 + k), -d / (1 - k)), 0, 1)); x += tear * r.uniform(0.5, 1.5)
    if small:
        out = out + 0.16 * np.abs(np.interp(s, np.arange(s.min(), s.max() + small, small), r.uniform(-1, 1, len(np.arange(s.min(), s.max() + small, small)))))
    return np.clip(out, 0, 1.1)


DUMMY = Piece("dummy")
B1 = lambda sg, n: bone(**{SIDE[sg] + n: 1.0})


# ================================================================ HEAD
def head():
    pc = Piece("f_head_chainmail"); nu = 160; th = np.linspace(-180, 180, nu, endpoint=False); D = radial(th); C = np.array([0, HEAD_Y, 1.785]); zb = 1.655
    el = np.radians(np.linspace(90, 0, 26)[1:]); r = np.array([[(body.ray(body.headm, C + (D[j] * np.cos(e) + UP * np.sin(e)) * 0.3, -(D[j] * np.cos(e) + UP * np.sin(e)), 0.3) - C) @ (D[j] * np.cos(e) + UP * np.sin(e)) for j in range(nu)] for e in el])
    zz = np.arange(C[2] - 0.008, zb, -0.008); rh = headR(np.broadcast_to(th, (len(zz), nu)), np.broadcast_to(zz[:, None], (len(zz), nu))).copy(); rh = np.where(zz[:, None] < 1.70, np.minimum(rh, 0.125), rh)
    for i in range(1, len(zz)):
        rh[i] = np.maximum(rh[i], rh[i - 1] - 0.16 * 0.008)
    R = np.vstack([r, rh]); dg = np.arange(-24, 25); R = np.max([np.roll(R, k, 1) - 0.0006 * abs(k) * 360 / nu for k in dg], 0)       # taut between nose and cheeks, over the ears
    for i in range(n0 := 12, len(R)):
        R[i] = np.maximum(R[i], R[i - 1] - 0.30 * 0.008)
    for i in range(len(R) - 2, n0, -1):
        R[i] = np.maximum(R[i], R[i + 1] - 0.30 * 0.008)
    R = np.maximum(gaussian_filter(R, (1.6, 2.6), mode=("nearest", "wrap")), R - 0.002); R = gaussian_filter(R, (1.6, 2.2), mode=("nearest", "wrap")) + 0.0095
    n1 = len(el); H = np.concatenate([C + R[:n1, :, None] * (np.cos(el)[:, None, None] * D[None] + np.sin(el)[:, None, None] * UP), np.stack([R[n1:] * D[None, :, 0], HEAD_Y + R[n1:] * D[None, :, 1], np.broadcast_to(zz[:, None], (len(zz), nu))], -1)])
    c = mantle_grid("collar", length=0.24, neck=1.625, lift=0.0235, arms=True, folds=3, fold=0.0, flare=0.02); M = np.stack([c.at(np.full(nu, i), (th % 360) / 360 * c.P.shape[1]) for i in range(c.P.shape[0])[::-1]]); MW = np.stack([c.at(np.full(nu, i), (th % 360) / 360 * c.P.shape[1], c.W) for i in range(c.P.shape[0])[::-1]])
    end = np.hypot(H[-1, :, 0], H[-1, :, 1] - HEAD_Y); rm = np.hypot(M[..., 0], M[..., 1] - HEAD_Y); need = end[None] - 0.42 * (zb - M[..., 2]); a = np.arctan2(M[..., 0], -(M[..., 1] - HEAD_Y)); rr = np.where(M[..., 2] > 1.50, np.maximum(rm, need), rm); rr = gaussian_filter(rr, (1.0, 1.5), mode=("nearest", "wrap")); M = np.stack([rr * np.sin(a), HEAD_Y - rr * np.cos(a), M[..., 2]], -1)
    low, lw = np.zeros((29, nu, 3)), np.zeros((29, nu, NB)); s = np.arange(29) * ROWH                       # rows a ring apart from the throat line down
    for j in range(nu):
        k = M[:, j, 2] < zb - 0.022; p = np.vstack([H[-1:, j], M[k, j]]); q = np.vstack([MW[k, j][:1], MW[k, j]]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        low[:, j] = np.column_stack([np.interp(s, L, p[:, i]) for i in range(3)]); lw[:, j] = q[np.clip(np.searchsorted(L, s), 0, len(L) - 1)]
    P = np.concatenate([H, low[1:]]); n2 = len(H); sm = gaussian_filter(P, (2.6, 1.0, 0), mode=("nearest", "wrap", "nearest")); k = np.exp(-((np.arange(len(P)) - n2 - 1) / 9.0) ** 2)[:, None, None]; P = P * (1 - k) + sm * k
    Q = P.reshape(-1, 3)
    for _ in range(2):
        d, n, _q = B.signed(body.bvh, Q); Q = Q + n * np.clip(0.0070 - d, 0, 0.02)[:, None]
    P = Q.reshape(P.shape); P = np.concatenate([gaussian_filter(P[:n1 + 4], (0.8, 1.2, 0), mode=("nearest", "wrap", "nearest"))[:n1], P[n1:]])
    W0 = bone(Head=1.0); t = sstep(1.715, 1.625, P[..., 2])[..., None]; LW = np.concatenate([np.repeat(lw[:1], n2, 0), lw[1:]]); LW = gaussian_filter(LW, (1.5, 2.5, 0), mode=("nearest", "wrap", "nearest")); W = W0 * (1 - t) + LW * t; W = W / W.sum(-1, keepdims=True)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1); v = np.concatenate([[0], np.cumsum(seg)]); v = v - v[n2 - 1]
    hem = np.interp(np.abs(th), [0, 40, 75, 100, 130, 180], [0.166, 0.152, 0.120, 0.118, 0.135, 0.150]); f1 = np.clip(hem[None] - np.concatenate([np.zeros(n2), s[1:]])[:, None], -0.02, 0.02)
    e = (np.abs(P[..., 0] / 0.065) ** 3.6 + np.abs((P[..., 2] - 1.7700) / 0.0320) ** 3.6) ** (1 / 3.6) - 1; f2 = np.where(P[..., 1] < HEAD_Y - 0.02, np.clip(e, -1, 1), 1.0)
    N = outward(Cloth("", P, None, "", wrap=True)); N = np.where((N * (P - np.array([0, HEAD_Y, 1.70]))).sum(-1, keepdims=True).mean() < 0, -N, N)
    grid_mail(pc, P[::-1], W[::-1], -v[::-1], "coif", closed=True, fields=[f1[::-1], f2[::-1]]); X, F = grid_edge(P, N, W, [f1, f2], wrap=True)
    pc.add(np.vstack([P[0], P[0].mean(0) + UP * 0.0008]), [[j, (j + 1) % nu, nu] for j in range(nu)], np.vstack([P[0][:, :2], P[0][:, :2].mean(0)]) / MT, "mail", W0, tag="crown")
    edging(pc, X, F, lambda V: (V[:, 2] > 1.72) & (V[:, 2] < 1.82), 0.0075, 0.0075, "mail", -0.0015, 1.2, "plain"); edging(pc, X, F, lambda V: V[:, 2] < 1.66, 0.0140, 0.0055, "blue", -0.0012, 2.0)
    return pc


# ================================================================ CHEST
def chest():
    pc = Piece("f_chest_chainmail"); R = torso_shell(1.10, 1.56)
    # --- blue cloth beneath: shows at the armholes
    keep = lambda V: (np.abs(V[:, 0]) < 0.27) & (V[:, 2] > 1.08) & (V[:, 2] < 1.68)
    neck = lambda V, up=0.0: 1.602 + up + 0.12 * (V[:, 1] + 0.03) + 0.06 * sstep(0.070, 0.105, np.abs(V[:, 0])) - V[:, 2]
    V, N, F, W = skin_layer(DUMMY, "blue", keep, lift=0.0042, smooth=6); X = pack(V, N, W)
    for f in (lambda V: neck(V, 0.004), lambda V: V[:, 2] - 1.120, lambda V: 0.235 - np.abs(V[:, 0])):
        X, F = clip(X, F, f(X[:, :3]))
    V, N, W = unpack(X); add_boxed(pc, V, F, "blue", W, "tunic"); edging(pc, X, F, lambda V: (np.abs(V[:, 0]) < 0.1) & (V[:, 2] > 1.5), 0.009, 0.005, "blue")
    # --- sleeveless hauberk
    def out(V, N):
        th = angle_of(V); r = np.hypot(V[:, 0], V[:, 1] - cy(V[:, 2])); return np.clip(R(th, np.clip(V[:, 2], 1.10, 1.56)) - r, 0, 0.035) * sstep(95, 70, np.abs(th)) * sstep(1.56, 1.50, V[:, 2]) + 0.0055 * sstep(1.190, 1.150, V[:, 2])
    V, N, F, W = skin_layer(DUMMY, "mail", keep, lift=0.0110, smooth=14, extra=out); X = pack(V, N, W)
    for f in (neck, lambda V: V[:, 2] - 1.130, lambda V: 0.147 + 0.13 * sstep(1.478, 1.430, V[:, 2]) - np.abs(V[:, 0])):
        X, F = clip(X, F, f(X[:, :3]))
    XH, FH = X, F; S = Surf(X[:, :3], F)
    A, Fa = clip(X, F, -0.012 - X[:, 1]); C, Fc = clip(X, F, X[:, 1] + 0.012); key = {tuple(np.round(p, 6)): i for i, p in enumerate(A[:, :3])}; ix = []; more = []     # front and back part along the ridge of the shoulders only
    for p in C:
        k = key.get(tuple(np.round(p[:3], 6))) if p[2] < 1.52 else None
        if k is None:
            k = len(A) + len(more); more.append(p)
        ix.append(k)
    X = np.vstack([A, np.array(more)]); F = Fa + [[ix[i] for i in f] for f in Fc]; F = [f for f in F if len(set(f)) == len(f)]; V, N, W = unpack(X); s = (angle_of(V) / 360) + 0.5; m = np.abs(V[:, 2] - 1.36) < 0.02; P = round(around(profile(s[m], np.hypot(V[m, 0], V[m, 1] - cy(V[m, 2])))).sum() * 0.99 / RING) * RING
    u, v = arap(V, F, s, P, V[:, 2]); add_uv(pc, V, F, "mail", W, s, u, P, v, MT, "hauberk")
    edging(pc, XH, FH, lambda V: np.abs(V[:, 0]) > 0.125, 0.0150, 0.0062); edging(pc, XH, FH, lambda V: (np.abs(V[:, 0]) < 0.12) & (V[:, 2] > 1.5), 0.012, 0.0060); edging(pc, XH, FH, lambda V: V[:, 2] < 1.16, 0.011, 0.0055)
    # --- closed in front: a double edge down the middle, two small buckled straps
    fr = lambda x, z: S.hit([x, -0.04, z], [0, -1, 0], 0.4)
    zz = np.linspace(1.500, 1.134, 46); O = np.array([fr(0, z)[1] for z in zz]); O = unit(gaussian_filter1d(O, 3, axis=0, mode="nearest")); Y = np.array([fr(0, z)[0] for z in zz]); Y[:, 1] = gaussian_filter1d(Y[:, 1], 1.5, mode="nearest"); W1 = body.weights(Y)
    for x in (-0.0052, 0.0052):
        leather(pc, Y + [x, 0, 0] + O * 0.0008, O, W1, 0.0088, 0.0048)
    for z in (1.300, 1.205):
        x = np.linspace(-0.056, 0.056, 21); q = [fr(a, z) for a in x]; Q = np.array([h[0] for h in q]); O = unit(gaussian_filter1d(np.array([h[1] for h in q]), 4, axis=0, mode="nearest")); Q[:, 1] = gaussian_filter1d(Q[:, 1], 2, mode="nearest"); w = body.weights(Q[10:11])[0]
        leather(pc, Q + O * 0.0048, O, w, 0.022, 0.0040, [0.35, 0.95, 1, 1, 1, 1, 1, 1, 0.95, 0.35]); buckle(pc, Q[10] + O[10] * 0.0072, O[10], np.array([1.0, 0, 0]), w, 0.023); rivets(pc, [Q[2] + O[2] * 0.0068, Q[-3] + O[-3] * 0.0068], [O[2], O[-3]], [w, w], 0.0030)
    # --- crossed straps, buckle in front, ring behind
    Cc = np.array([0, -0.050, 1.400]); ends = {}
    for s_, up in ((-1, 0.0066), (1, 0.0026)):
        pts = [(s_ * 0.012, 0.060, 1.452), (s_ * 0.052, 0.050, 1.535), (s_ * 0.076, -0.010, 1.612), (s_ * 0.066, -0.100, 1.545), (s_ * 0.032, -0.170, 1.470), (0, -0.190, 1.412), (-s_ * 0.062, -0.190, 1.345), (-s_ * 0.120, -0.135, 1.300), (-s_ * 0.150, -0.060, 1.292), (-s_ * 0.120, 0.010, 1.330), (-s_ * 0.060, 0.040, 1.385), (-s_ * 0.012, 0.055, 1.436)]
        Q, O, w = taut(S, Cc, pts, 110, 0.0026, 3.0); k = np.exp(-((np.abs(Q[:, 0]) + (Q[:, 1] > -0.05)) / 0.035) ** 2); Q = Q + O * ((up - 0.0026) * gaussian_filter1d(k, 3))[:, None]; leather(pc, Q, O, w, 0.027, 0.0040); ends[s_] = (Q, O, w)
        for i in (3, 106):
            rivets(pc, [Q[i] + O[i] * 0.0022], [O[i]], [w[i]], 0.0034)
    Q, O, w = ends[-1]; fr_ = Q[:, 1] < -0.08; i = int(np.argmin(np.abs(Q[:, 0] + 0.020) + 9 * ~fr_)); j = slice(i, i + 24); leather(pc, Q[j] + O[j] * np.linspace(0.0062, 0.0040, 24)[:, None], O[j], w[j], 0.033, 0.0044, [1] * 9 + [0.9, 0.15], tag="tongue"); buckle(pc, Q[i] + O[i] * 0.0062, O[i], Q[i + 2] - Q[i - 2], w[i], 0.031)
    p = Q[i + 11] + O[i + 11] * 0.0075; b = unit(np.cross(Q[i + 12] - Q[i + 10], O[i + 11])); leather(pc, p + b * np.linspace(-0.0195, 0.0195, 7)[:, None], O[i + 11], w[i + 11], 0.011, 0.0040, tag="keeper")
    for k in (4, 8, 15, 19):
        pc.torus(Q[i + k] + O[i + k] * 0.0073, O[i + k], 0.0030, 0.0010, w[i + k], seg=10, ring=4, tag="eyelet")
    h, n = S.hit([0, -0.05, 1.444], [0, 1, 0], 0.4); pc.torus(h + n * 0.0065, n, 0.0170, 0.0033, body.weights(h[None])[0], seg=26, ring=8, tag="back ring")
    # --- mail sleeves: long, and a short ragged one over it
    for sg in (1, -1):
        ay, az, ring, _o = arm_tools(sg); ab = lambda V: (V[:, 2], V[:, 1]); tf = lambda V, sg=sg: V[:, 0] * sg; arm = lambda V, sg=sg: (V[:, 0] * sg > 0.115) & (V[:, 0] * sg < 0.74) & (V[:, 2] > 1.42)
        x0 = lambda V: 0.150 + 0.040 * sstep(1.580, 1.530, V[:, 2])
        V, N, F, W = skin_layer(DUMMY, "mail", arm, lift=0.0068, smooth=4, extra=lambda V, N, sg=sg: 0.0016 * np.sin(150 * V[:, 0] * sg + 22 * V[:, 1]) * np.exp(-((np.abs(V[:, 0]) - 0.45) / 0.06) ** 2) + 0.0008); X = pack(V, N, W); X, F = clip(X, F, tf(X) - x0(X) - 0.006); X, F = clip(X, F, 0.692 - tf(X)); tube_mail(pc, X, F, tf, ab, "sleeve")
        V, N, F, W = skin_layer(DUMMY, "mail", lambda V, sg=sg: arm(V) & (V[:, 0] * sg < 0.42), lift=0.0135, smooth=6, fine=FAST or None); X = pack(V, N, W); X, F = clip(X, F, tf(X) - x0(X)); a = np.arctan2(-(X[:, 1] + 0.022), X[:, 2] - 1.512); xe = 0.322 + 0.034 * np.cos(a) - 0.020 * np.sin(a) - 0.026 * teeth(a * 0.055, 0.026, 31 + sg, 0.007)
        X, F = clip(X, F, xe - tf(X)); tube_mail(pc, X, F, tf, ab, "short sleeve")
        limb_strap(pc, sg, "arm", 0.352, 0, 360, 0.0105, 0.021, bk=96, W1=B1(sg, "Arm")); limb_strap(pc, sg, "arm", 0.398, 20, 160, 0.0105, 0.020, W1=B1(sg, "Arm")); limb_strap(pc, sg, "arm", 0.486, 20, 160, 0.0105, 0.020, W1=B1(sg, "ForeArm"))
        c = limb_grid("elbow", "arm", sg, 0.540, 0.350, 0.0, "steel", nv=48, nu=90); v = lambda x: (0.540 - np.asarray(x)) / 0.190; d = 1 / 360; pk = lambda q: 1 - np.abs(2 * np.asarray(q) - 1) ** 2; kw = dict(rim=0.0055, mat="steel")
        armor_plate(pc, c, lambda q: v(0.496 + 0.012 * pk(q)), lambda q: v(0.455), 170 * d, 370 * d, lift=0.0145, weights=B1(sg, "ForeArm"), flare=0.007, stud=0.036, nv=9, nu=29, name="elbow low", **kw)
        armor_plate(pc, c, lambda q: v(0.424), lambda q: v(0.388 - 0.010 * pk(q)), 170 * d, 370 * d, lift=0.0165, weights=B1(sg, "Arm"), lip=0.007, stud=0.036, nv=9, nu=29, name="elbow high", **kw)
        armor_plate(pc, c, lambda q: v(0.470 + 0.004 * pk(q)), lambda q: v(0.412 - 0.004 * pk(q)), lambda t: (174 + 12 * abs(2 * t - 1) ** 2) * d, lambda t: (366 - 12 * abs(2 * t - 1) ** 2) * d, lift=0.0185, weights=B1(sg, "Arm"), bulge=0.017, ridge=0.005, nv=17, nu=33, name="elbow cop", **kw)
    return pc


# ================================================================ LEGS
def legs():
    pc = Piece("f_legs_chainmail"); V, N, F, W = skin_layer(DUMMY, "mail", lambda V: (V[:, 2] > 0.10) & (V[:, 2] < 1.20) & (body.arm_w < 0.02), lift=0.0060, smooth=4, extra=run_extra(0.0060, 0.0050, 0.013)); d, n, _q = B.signed(body.bvh, V); V = V - n * (np.clip(d - 0.0066, 0, 0.02) * sstep(0.445, 0.425, V[:, 2]))[:, None]; X0 = pack(V, N, W); X0, F0 = clip(X0, F, X0[:, 2] - 0.140); X0, F0 = clip(X0, F0, 1.158 - X0[:, 2])
    edging(pc, X0, F0, lambda V: V[:, 2] < 0.2, 0.010, 0.0050); up = lambda V: V[:, 2]; zc = round(0.965 / ROWH + 0.5) * ROWH - ROWH / 2; X, F = clip(X0, F0, X0[:, 2] - zc); tube_mail(pc, X, F, up, lambda V: (cy(V[:, 2]) - V[:, 1], V[:, 0]), "hips")
    XL, FL = clip(X0, F0, zc - X0[:, 2])
    for sg in (1, -1):
        X, F = clip(XL, FL, XL[:, 0] * sg); tube_mail(pc, X, F, up, lambda V, sg=sg: (V[:, 0] * sg, V[:, 1]), "leggings"); knee(pc, sg)
    skirts(pc); return pc


def knee(pc, sg):
    peak = lambda q: 1 - np.abs(2 * np.asarray(q) - 1) ** 1.05; up, dn = B1(sg, "UpLeg"), B1(sg, "Leg")
    # ragged mail edge that falls over the top of the boot
    ph = np.linspace(-112, 112, 74); z = np.arange(0.545, 0.335, -ROWH); Z, PH = np.meshgrid(z, ph, indexing="ij"); off = np.interp(Z, [0.33, 0.45, 0.50, 0.54], [0.0250, 0.0235, 0.0170, 0.0085]); P = leg_ring(sg)(Z, PH, off); W = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(Z.shape + (NB,)), 3)
    f = np.clip(Z - (0.348 + 0.080 * (np.abs(PH) / 112) ** 1.8 + 0.046 * teeth(ph * 0.00125, 0.046, 51 + sg, 0.010)[None]), -0.01, 0.01); f2 = np.clip(1 - np.abs(PH) / 110, -0.02, 0.02); grid_mail(pc, P[::-1], W[::-1], z[::-1], "ragged edge", fields=[f[::-1], f2[::-1]], q=RING / 2)
    limb_strap(pc, sg, "leg", 0.655, 60, 300, 0.0105, 0.023, ring=150, W1=up); limb_strap(pc, sg, "leg", 0.548, 60, 300, 0.0110, 0.023, ring=150, W1=dn)
    c = limb_grid("knee", "leg", sg, 0.42, 0.72, 0.0, "steel", nv=60, nu=100); v = lambda z: (np.asarray(z) - 0.42) / 0.30; d = 1 / 360; kw = dict(rim=0.0055, mat="steel")
    armor_plate(pc, c, lambda q: v(0.506 - 0.046 * peak(q)), lambda q: v(0.572 - 0.020 * peak(q)), lambda t: (-84 + 6 * t) * d, lambda t: (92 - 6 * t) * d, lift=0.0165, weights=dn, bulge=0.0, ridge=0.024, flare=0.004, stud=0.040, nv=11, nu=31, name="knee low", **kw)
    armor_plate(pc, c, lambda q: v(0.622), lambda q: v(0.664 + 0.022 * peak(q)), -82 * d, 92 * d, lift=0.0150, weights=up, bulge=0.0, ridge=0.022, lip=0.005, stud=0.040, nv=11, nu=31, name="knee high", **kw)
    armor_plate(pc, c, lambda q: v(0.553 - 0.034 * peak(q)), lambda q: v(0.637 + 0.016 * peak(q)), lambda t: (-88 + 10 * abs(2 * t - 1) ** 2) * d, lambda t: (98 - 10 * abs(2 * t - 1) ** 2) * d, lift=0.0185, weights=up, bulge=0.010, ridge=0.032, nv=19, nu=35, name="knee cop", **kw)
    q = c.at(np.array(v(0.598) * (c.P.shape[0] - 1)), np.array(100 * d * c.P.shape[1])); n = np.array([sg * 1.0, 0.0, 0.0]); g = np.linspace(-1, 1, 13); A, B_ = np.meshgrid(g, g, indexing="ij"); P = q + n * 0.020 + UP * (A * 0.064)[..., None] + np.array([0, 1.0, 0]) * (B_ * 0.036)[..., None] + n * (0.010 * (B_ + 1) + 0.010 * A ** 2)[..., None]        # the side wing, swept back
    k = Cloth("wing", P, np.dstack([A, B_]) * 0.06 * tile("steel"), "steel", np.broadcast_to(up, P.shape[:2] + (NB,)).copy()); h = lambda q: np.interp(q, [0, 0.4, 0.8, 1], [0.25, 0.27, 0.40, 0.49]); armor_plate(pc, k, lambda q: 0.5 - h(q), lambda q: 0.5 + h(q), 0.02, lambda t: 0.80 + 0.17 * abs(2 * t - 1), lift=0.0, weights=up, ridge=0.0, nv=13, nu=13, name="wing", **kw)


HIP = {}                                                        # the mail skirt as solved, for the belts that lie on it


def SKW(T, Z):
    """the skirt's own weights: each half with its leg, one cloth above the slits"""
    T, Z = np.broadcast_arrays(np.asarray(T, float), np.asarray(Z, float)); T = (T + 180) % 360 - 180; e = np.minimum(np.abs(T), 180 - np.abs(T)); k = ((1 - sstep(0, 26, e)) * sstep(0.915, 1.0, Z))[..., None]; return np.where((T >= 0)[..., None], skirtW(T, Z, 1), skirtW(T, Z, -1)) * (1 - k) + skirtW(T, Z, 0) * k


def skirts(pc):
    nu, nv = 90, 78; z = np.linspace(0.664, 1.172, nv); box = {}
    for sg in (1, -1):
        th = np.linspace(0, 180, nu) * sg; Z, T = np.meshgrid(z, th, indexing="ij"); r = skirtR(T, Z) + 0.0030 * sstep(1.15, 1.08, Z) + 0.45 * fold_amp(Z) * (1 - 0.55 * FRONT(T)) * (1 + fold(T, Z)); P = pol(T, Z, r); e = np.minimum(np.abs(T), 180 - np.abs(T)); k = ((1 - sstep(0, 26, e)) * sstep(0.915, 1.0, Z))[..., None]
        W = skirtW(T, Z, sg) * (1 - k) + skirtW(T, Z, 0) * k; c = Cloth("skirt" + str(sg), P, np.dstack([np.abs(T) / 360, (Z - 0.66) / 0.52]), "mudskirt", W, margin=0.0115, weight_fix=0.3); c.hidden = True; c.max_off = 0.005; box[sg] = c; CLOTHS.append((pc, c, None if sg == 1 else (lambda p: trim_(p))))

    def trim_(p):
        a, b = box[1], box[-1]
        for X in ("P", "W"):                                       # above the slits the two halves are one cloth
            for j in (0, -1):
                k = sstep(0.94, 0.985, z)[:, None]; A, C = getattr(a, X), getattr(b, X); m = (A[:, j] + C[:, j]) / 2; A[:, j] = A[:, j] * (1 - k) + m * k; C[:, j] = C[:, j] * (1 - k) + m * k
        hv, hf = [], []
        for sg, c in box.items():
            T = np.broadcast_to(np.linspace(0, 180, nu), (nv, nu)); Z = np.broadcast_to(z[:, None], (nv, nu)); x = skirtR(T * sg, Z) * np.sin(np.radians(T)); front = T < 90
            slit = lambda top, w: np.where(front, x - np.interp(top[0] - Z, [0, 0.012, 0.05, 0.10, 0.20, 0.33], np.array([0, 0.30, 0.52, 0.72, 1.0, 1.2]) * w[0], left=-1.0), x - np.interp(top[1] - Z, [0, 0.012, 0.05, 0.10, 0.20, 0.33], np.array([0, 0.30, 0.52, 0.72, 1.0, 1.2]) * w[1], left=-1.0))
            arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c.P[0], axis=0), axis=1))]); hem = 0.672 + 0.062 * teeth(arc, 0.085, 7 + sg, 0.014)
            X = np.hstack([c.P.reshape(-1, 3), c.W.reshape(-1, NB), c.UV.reshape(-1, 2), np.clip(slit((0.955, 0.940), (0.026, 0.018)), -0.02, 0.02).reshape(-1, 1), np.clip(Z - hem, -0.02, 0.02).reshape(-1, 1)]); F = quads(nv, nu); X[:, 3 + NB] = 0.5 + 0.5 * sg * 2 * X[:, 3 + NB]
            for j in (5 + NB, 6 + NB):
                X, F = clip(X, F, X[:, j])
            p.add(X[:, :3], F, X[:, 3 + NB:5 + NB], "mudskirt", X[:, 3:3 + NB], tag="blue skirt")
            O = run_offset(c, 0.0072) * (1 - 0.8 * sstep(1.10, 1.15, Z))[..., None]; M = c.P + O; hf += [[i + len(hv) * nv * nu for i in f] for f in quads(nv, nu)]; hv.append(M.reshape(-1, 3)); f1 = np.clip(slit((0.990, 0.980), (0.056, 0.040)), -0.02, 0.02); f2 = np.clip(Z - 0.800, -0.02, 0.02); N = outward(c)
            v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(M, axis=0), axis=2).mean(1))]); grid_mail(p, M, c.W, v, "mail skirt", fields=[f1, f2], q=RING / 2, sign=sg); X, F = grid_edge(M, N, c.W, [f1, f2]); edging(p, X, F, lambda V: ~((np.abs(V[:, 0]) < 0.0035) & (V[:, 2] > 0.965)) & (V[:, 2] < 1.165), 0.0155, 0.0062)
            q = M[-1]; p.ribbon(q + N[-1] * 0.0004, N[-1], c.W[-1], 0.016, 0.005, "strap", "leather", flat=True, tag="waistband")
        zs = np.arange(0.80, 1.165, 0.01); Rm = body.shell(BVHTree.FromPolygons(np.vstack(hv).tolist(), hf), cy, TH, zs); Rm = np.maximum(gaussian_filter(Rm, (1.0, 1.5), mode=("nearest", "wrap")), Rm); HIP["R"] = ring_interp(Rm, zs, TH)


# ================================================================ WAIST
def satchel(pc, p, o, w, W_=0.096, H=0.124, D_=0.040):
    """flat stiff belt pouch, its flap lying close on it, a strap and buckle in front; p = middle of its back at the top"""
    s = np.cross(UP, o); nv, nu = 14, 40; A = np.arange(nu) / nu * 2 * np.pi; V = np.linspace(0, 1, nv); sq = lambda x, e: np.sign(x) * np.abs(x) ** e; g = np.interp(V, [0, 0.03, 0.10, 0.6, 1], [0.50, 0.90, 1.0, 1.0, 0.95]); dp = lambda v: np.interp(v, [0, 0.03, 0.12, 0.45, 1], [0.45, 0.80, 0.95, 1.0, 0.78]); w = np.asarray(w)
    Q = p + s * (sq(np.cos(A), 0.42)[None] * g[:, None] * W_ / 2)[..., None] + o * ((0.5 + sq(np.sin(A), 0.42)[None] * 0.5) * dp(V)[:, None] * D_)[..., None] + UP * ((V - 1) * H)[:, None, None]
    pc.cloth(Cloth("pouch", Q, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 0.5, (nv, nu + 1)), np.broadcast_to(V[:, None] * H * 2, (nv, nu + 1))]), "leather", np.broadcast_to(w, (nv, nu, NB)).copy(), wrap=True))
    pc.add(np.vstack([Q[0], Q[0].mean(0)]), [[(j + 1) % nu, j, nu] for j in range(nu)], np.random.default_rng(3).uniform(0.2, 0.25, (nu + 1, 2)), "leather", w, tag="pouch floor")
    t = np.linspace(0, 1, 22); q = np.linspace(-1, 1, 15); T, B_ = np.meshgrid(t, q, indexing="ij"); a = 0.30; y = np.minimum(T / a, 1); z = np.where(T < a, 0.004 * np.sin(np.pi * y), -(T - a) / (1 - a) * H * (0.66 - 0.13 * np.abs(B_) ** 3)); f = np.where(T < a, dp(1.0) * y, dp(1 + z / H)) * D_ + 0.0030 * y - 0.30 * D_ * np.abs(B_) ** 7 * y
    P = p + s * (B_ * W_ / 2 * 1.03)[..., None] + o * f[..., None] + UP * (z + 0.0035)[..., None]; c = Cloth("flap", P, np.dstack([B_ * W_, T * 0.2]), "leather", np.broadcast_to(w, T.shape + (NB,)).copy()); n = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))); c.N = n if (n * o).sum() > 0 else -n; pc.cloth(c)
    for e in (P[3:, 0], P[3:, -1], P[-1]):
        pc.ribbon(e, o, w, 0.0055, 0.0042, "strap", "leather", seg=6, tag="flap edge")
    j = 7; Y = P[4:, j] + c.N[4:, j] * 0.0022; Y = np.vstack([Y, Y[-1:] + DOWN * 0.012 - o * 0.001, Y[-1:] + DOWN * 0.024 - o * 0.002]); leather(pc, Y, o, w, 0.016, 0.0036, [1] * 8 + [0.4]); buckle(pc, Y[12] + o * 0.0020, o, DOWN, w, 0.0165)


def waist():
    pc = Piece("f_waist_chainmail"); pc.after = belts; return pc


def belts(pc):
    """made last, on the solved skirt"""
    M = HIP.get("R") or (lambda th, z: skirtR(th, z) + 0.0085); RS = lambda th, z: np.maximum(M(th, np.clip(z, 0.80, 1.155)) + 0.0020 * sstep(1.135, 1.115, z), hipR(th, np.minimum(z, 1.24)) + 0.0160 * sstep(1.12, 1.14, z))
    at = belt(pc, 1.156, 0.038, 0.0050, 0.0022, RS, mat="leather", buckle_th=-3, buckle_size=0.92, tongue=0.215, tongue_th=9.0, holes=4, loops=(-33, 33, -150, 150), clear=0.022, tip=False)
    z2 = lambda t: 1.092 - 0.022 * np.sin(np.radians(t)); at2 = belt(pc, z2, 0.031, 0.0046, 0.0020, RS, mat="leather", buckle_th=-3, buckle_size=0.95, tongue=0.0, holes=3, clear=0.02, tip=False)
    sf = lambda th, z, e=0.0: pol(np.asarray(th, float), np.asarray(z, float), np.maximum.accumulate(RS(np.asarray(th, float), np.asarray(z, float)) + e))
    # two short straps hanging from the lower belt
    for t, L in ((-19, 0.075), (23, 0.085)):
        z = np.linspace(float(z2(t)) + 0.012, float(z2(t)) - 0.016 - L, 16); T = np.full(16, float(t)); P = sf(T, z, 0.0070); O = radial(T); w = np.broadcast_to(skirtW(T, z, np.sign(t))[9], (16, NB)); k = sstep(1.06, 1.03, z)[:, None]; w = hipW(T, z) * (1 - k) + w * k; leather(pc, P, O, w, 0.017, 0.0038, [1] * 8 + [0.95, 0.3]); q = P[10]; leather(pc, np.array([q + O[10] * 0.0022 + np.cross(UP, O[10]) * a for a in np.linspace(-0.011, 0.011, 5)]), O[10], w[10], 0.0085, 0.0034, tag="keeper"); rivets(pc, [P[5] + O[5] * 0.002], [O[5]], [w[5]], 0.0026)
    # rings under the upper belt, dark chains from them round to the hips
    for t in (-33, 33, -150, 150):
        s = np.sign(t); p, o, w = at(t); z = np.linspace(p[2] + 0.012, p[2] - 0.030, 9); T = np.full(9, float(t)); leather(pc, sf(T, z, 0.0085), radial(T), w, 0.0155, 0.0036, tag="hanger"); zr = p[2] - 0.045; c = sf([t], [zr], 0.0095)[0]; pc.torus(c, radial(np.array([t]))[0], 0.0185, 0.0027, w, seg=26, ring=8, tag="ring")
        e = s * (80 if abs(t) < 90 else 97); u = np.linspace(0, 1, 44); T = t + (e - t) * u; zc = (zr - 0.016) * (1 - u) + 1.055 * u - 0.066 * 4 * u * (1 - u); r = gaussian_filter1d(np.maximum(RS(T, zc), 0), 2, mode="nearest") + 0.0100; P = pol(T, zc, r); k = sstep(1.09, 1.00, zc)[:, None]; w2 = hipW(T, np.clip(zc, WZ[0], WZ[-1])) * (1 - k) + skirtW(T, zc, s) * k; pc.chain(P, radial(T), w2, 0.0088, 0.0024)
    p, o, w = hip_point(-88, 1.128, 0.0265, 0.30); satchel(pc, p, o, w); s = np.cross(UP, o)
    for a in (-0.026, 0.026):                                      # its two loops over the belt
        q = p + s * a; leather(pc, np.array([q + o * 0.006 + UP * b for b in np.linspace(-0.012, 0.050, 9)]), o, w, 0.015, 0.0036, tag="loop")
    for i, (tag, _a, _b) in enumerate(pc.tag):                     # what lies on the skirt moves with the skirt
        V = pc.v[i]; m = V.mean(0)
        if tag == "belt" and V[:, 2].min() < 1.10:
            a = angle_of(V); pc.w[i] = SKW(a, z2(a))
        elif tag in ("buckle", "eyelet", "keeper", "loop") and m[2] < 1.110 and m[0] > -0.10:
            pc.w[i] = np.broadcast_to(SKW(angle_of(m[None]), m[2:3]), pc.w[i].shape)


# ================================================================ HANDS
def hands(sg):
    pc = Piece("f_hands_chainmail." + ("L" if sg > 0 else "R")); keep = lambda V: V[:, 0] * sg > 0.655; ax = np.zeros(len(body.bones)); names = [b for b in body.bones]
    V, N, F, W = skin_layer(DUMMY, "leather", keep, lift=0.0028, smooth=2); X = pack(V, N, W); X, F = clip(X, F, X[:, 0] * sg - 0.672); V, N, W = unpack(X); add_boxed(pc, V, F, "leather", W, "glove")
    # mail over the back of hand and fingers; palm and finger insides stay leather
    grp = {}                                                       # middle height of the palm and of each finger along x, from the body itself
    for i, b in enumerate(names):
        if b.startswith(SIDE[sg] + "Hand"):
            grp.setdefault(b.rstrip("0123456789"), []).append(i)
    top = body.W.argmax(1); mid = {}
    for k, ids in grp.items():
        q = body.V[np.isin(top, ids)]; x = q[:, 0] * sg; c = [(g, (q[m, 2].min() + q[m, 2].max()) / 2) for g in np.arange(x.min(), x.max(), 0.004) for m in [np.abs(x - g) < 0.005] if m.sum() > 5]; mid[k] = np.array(c)
    def axis_z(V, W):
        z = np.zeros(len(V)); t = np.zeros(len(V)) + 1e-9
        for k, ids in grp.items():
            if len(mid[k]):
                w = W[:, ids].sum(1) ** 2; z += w * np.interp(V[:, 0] * sg, mid[k][:, 0], mid[k][:, 1]); t += w
        return np.where(t > 0.05, z / t, 1.515)
    V, N, F, W = skin_layer(DUMMY, "mail", keep, lift=0.0056, smooth=3); X = pack(V, N, W); X, F = clip(X, F, X[:, 0] * sg - 0.674); V, N, W = unpack(X); f = V[:, 2] - axis_z(V, W) - 0.0005 + 0.020 * sstep(0.715, 0.690, V[:, 0] * sg); g = f.copy(); T = tris(F)
    for _ in range(3):
        s = np.zeros(len(V)); n = np.zeros(len(V))
        for i, j in ((0, 1), (1, 2), (2, 0)):
            np.add.at(s, T[:, i], g[T[:, j]]); np.add.at(n, T[:, i], 1)
        g = 0.4 * g + 0.6 * s / np.maximum(n, 1)
    X, F = clip(X, F, g); V, N, W = unpack(X); u, v = arap(V, F, V[:, 1] * 1.0, 0, V[:, 0] * sg, 30); add_uv(pc, V, F, "mail", W, 0 * u, u, 0, v, MT, "mail back"); edging(pc, X, F, lambda V: V[:, 0] * sg > 0.70, 0.0045, 0.0030, "leather", -0.0006, 0.8, step=0.006)
    # flared mail cuff with leather edges
    nu = 56; x = np.arange(0.578, 0.6985, ROWH); ph = np.arange(nu) / nu * 360; Xg, PH = np.meshgrid(x, ph, indexing="ij"); off = np.interp(Xg, [0.578, 0.64, 0.698], [0.0235, 0.0165, 0.0115]); P = arm_tools(sg)[2](Xg, PH, off); W = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(Xg.shape + (NB,)), 4, wrap=True); grid_mail(pc, P, W, x, "cuff", closed=True)
    for i, w_ in ((0, 0.0150), (-1, 0.0140)):
        O = P[i] - P[i].mean(0); O[:, 0] = 0; pc.ribbon(P[i], unit(O), W[i], w_, 0.0062, "strap", "leather", closed=True, flat=True, tag="cuff edge")
    return pc


# ================================================================ FEET
def feet(sg):
    pc = Piece("f_feet_chainmail." + ("L" if sg > 0 else "R")); top = 0.440
    crease = lambda V, N: 0.0075 * sstep(0.095, 0.150, V[:, 2]) + 0.0045 * sstep(0.10, 0.135, V[:, 2]) * sstep(0.30, 0.24, V[:, 2]) + 0.0032 * (np.sin(170 * V[:, 2] + 2.2 * np.sin(18 * V[:, 0]) + 30 * V[:, 1]) + 0.5 * np.sin(260 * V[:, 2] - 40 * V[:, 1])) * np.exp(-((V[:, 2] - 0.175) / 0.050) ** 2)
    tmp = Piece("tmp"); V, N, F = boot(tmp, sg, top, "bootleather", "leather", 0.0064, 0.016, crease); a, b, n_ = next(t for t in tmp.tag if t[0] == "sole"); sv = np.vstack(tmp.v)[b:b + n_].copy(); sv[:, 2] = np.where(sv[:, 2] < 0.004, -0.005, sv[:, 2]); pc.add(sv, [[i - b for i in f] for f in tmp.f if min(f) >= b], np.vstack(tmp.uv)[b:b + n_], "leather", np.vstack(tmp.w)[b:b + n_], tag="sole"); d, n, _q = B.signed(body.bvh, V); V = V + n * (np.clip(0.0125 - d, 0, 0.012) * sstep(0.105, 0.135, V[:, 2]))[:, None]; W = body.weights(V); X = pack(V, N, W); fx = float(np.median(V[V[:, 2] < 0.05][:, 0])); S = Surf(V, F)
    # mail flap over the instep, then the shaft's own lower edge over it
    f = np.minimum(np.minimum(V[:, 1] + 0.176 + 0.004 * np.sin(300 * V[:, 0]), -0.070 - V[:, 1]), np.minimum(0.040 - np.abs(V[:, 0] - fx), np.minimum(V[:, 2] - 0.052, 0.128 - V[:, 2]))); Y, G = clip(X, F, f); y, n, w = unpack(Y); y = y + n * 0.0026; m = clip(np.hstack([Y, y]), G, y[:, 2] * 0 + 1)[0]; u, v = arap(y, G, y[:, 0], 0, -y[:, 1], 20); add_uv(pc, y, G, "mail", w, 0 * u, u, 0, v, MT, "instep mail"); edging(pc, pack(y, n, w), G, None, 0.0055, 0.0042, "mail", -0.001, 1.0, "plain")
    low = lambda V: 0.062 + 0.058 * sstep(-0.045, -0.125, V[:, 1]) + 0.012 * sstep(-0.02, 0.02, V[:, 1]); Y, G = clip(X, F, low(V) + 0.030 - V[:, 2]); y, n, w = unpack(Y); add_boxed(pc, y, G, "bootleather", w, "shoe"); Y, G = clip(X, F, V[:, 2] - low(V)); y, n, w = unpack(Y); y = y + n * 0.0042; add_boxed(pc, y, G, "bootleather", w, "shaft"); Y = pack(y, n, w); edging(pc, Y, G, lambda V: V[:, 2] < 0.30, 0.0085, 0.0050, "bootleather"); edging(pc, Y, G, lambda V: V[:, 2] > 0.40, 0.0130, 0.0068, "bootleather"); S = Surf(y, G)
    def rnd(z, ph, e):
        m = np.abs(V[:, 2] - z) < 0.01; c = (V[m].min(0) + V[m].max(0)) / 2; c[2] = z; a = np.radians(ph); D = np.column_stack([sg * np.sin(a), -np.cos(a), 0 * a]); h = [S.hit(c, d, 0.2)[0] for d in D]; r = np.array([np.nan if q is None else (q - c) @ d for q, d in zip(h, D)]); g = np.isfinite(r); r = np.interp(np.arange(len(r)), np.nonzero(g)[0], r[g]); r = np.maximum(gaussian_filter1d(r, 2, mode="wrap"), r); return c + D * (gaussian_filter1d(r, 1, mode="wrap") + e)[:, None], D
    for z, wd in ((0.398, 0.022), (0.150, 0.020)):
        ph = np.arange(64) / 64 * 360; P, D = rnd(z, ph, 0.0018); w = gaussian_filter1d(body.weights(P), 2, axis=0, mode="wrap"); pc.ribbon(P, D, w, wd, 0.0040, "strap", "leather", closed=True, flat=True, tag="boot strap"); i = 14; buckle(pc, P[i] + D[i] * 0.0020, D[i], P[i + 1] - P[i - 1], w[i], wd * 1.05); j = slice(i, i + 8); leather(pc, P[j] + D[j] * (0.0032 + 0.012 * np.linspace(0, 1, 8) ** 2)[:, None], D[j], w[i], wd * 0.9, 0.0034, [1, 1, 0.95, 0.35])
    for a in (0.0, 180.0):                                         # seams of the shaft
        q = [rnd(z, np.array([a, a + 1]), 0.0002) for z in np.linspace(0.425, 0.135 if a == 0 else 0.09, 40)]; P = np.array([h[0][0] for h in q]); D = np.array([h[1][0] for h in q]); P[:, :2] = gaussian_filter1d(P[:, :2], 1.0, axis=0, mode="nearest"); pc.ribbon(P, D, body.weights(P), 0.0065, 0.0030, "strap", "bootleather", tag="seam")
    return pc


if __name__ == "__main__":
    run("chainmail", [("legs", legs), ("chest", chest), ("waist", waist), ("head", head), ("hands", hands), ("feet", feet)], ["trim", "mail", "steel", "leather", "bootleather", "blue", "mudskirt"])
