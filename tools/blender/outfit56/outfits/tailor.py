"""Female tailor: leather top hat with feathers (head), linen shirt with rolled sleeves under an asymmetric leather waistcoat (chest), belts with pouch, shears, spools and tape (waist),
split leather apron over patched trousers with the shirt tail behind (legs), short gloves (hands), laced ankle boots (feet).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/tailor.py -- [--fast] [--nosolve] [--only=chest,legs]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gear import *
import shapes as SH
from tailor_tex import APR, ROWS, VEST

TILE.update(tlred=0.5, tlblk=0.5, tlboot=0.5, tltrou=0.5, tlbits=0.5, tlvest=0.5, tlapron=0.5)
ROW.update({k: (a + 0.0015, b - 0.0015, b - a) for k, (a, b) in ROWS.items()}); ROW["twb"] = (0.10, 0.17, 0.07)
S = {}                                                              # finished surfaces, to lay other parts on
D2R = np.pi / 180


# ================================================================ helpers
def tris(F):
    return [t for f in F for t in ([tuple(f)] if len(f) == 3 else [(f[0], f[1], f[2]), (f[0], f[2], f[3])])]


def vnorm(V, F):
    T = np.array(tris(F)); n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V)
    for i in range(3):
        np.add.at(N, T[:, i], n)
    return unit(N)


def grid_tris(nv, nu, wrap=False, k=0):
    return [t for i in range(nv - 1) for j in range(nu if wrap else nu - 1) for a, b, c, d in [(k + i * nu + j, k + i * nu + (j + 1) % nu, k + (i + 1) * nu + (j + 1) % nu, k + (i + 1) * nu + j)] for t in ((a, b, c), (a, c, d))]


class Surf:
    """a finished surface: rays and nearest points give point, outward normal and skin weights"""
    def __init__(s, V, F, W):
        s.V, s.T, s.W = np.asarray(V, float), np.array(tris(F)), np.asarray(W, float); s.N = vnorm(s.V, s.T); s.b = B.BVHTree.FromPolygons(s.V.tolist(), s.T.tolist())

    @staticmethod
    def join(*q):
        V, T, W, k = [], [], [], 0
        for x in q:
            V.append(x.V); T.append(x.T + k); W.append(x.W); k += len(x.V)
        return Surf(np.vstack(V), np.vstack(T), np.vstack(W))

    def _at(s, f, p):
        t = s.T[f]; a, b, c = s.V[t]; n = np.cross(b - a, c - a); A = n @ n + 1e-18; w = np.clip([np.cross(b - p, c - p) @ n / A, np.cross(c - p, a - p) @ n / A, np.cross(a - p, b - p) @ n / A], 0, 1); w = w / w.sum(); return unit(w @ s.N[t]), w @ s.W[t]

    def cast(s, O, D, far=1.0, guess=0.45):
        """first hits of rays from O along D (outside inward); a miss takes the surface point nearest to the ray's point at distance guess"""
        O = np.asarray(O, float); sh = O.shape[:-1]; D = np.broadcast_to(np.asarray(D, float), O.shape); P, N, W = [], [], []
        for o, d in zip(O.reshape(-1, 3), D.reshape(-1, 3)):
            h = s.b.ray_cast(Vector(o), Vector(d), far)
            if h[0] is None:
                h = s.b.find_nearest(Vector(o + unit(d) * guess))
            p = np.array(h[0]); n, w = s._at(h[2], p); n = n if n @ d < 0 else -n; P.append(p); N.append(n); W.append(w)
        return np.array(P).reshape(sh + (3,)), np.array(N).reshape(sh + (3,)), np.array(W).reshape(sh + (NB,))

    def near(s, Q):
        P, N, W = [], [], []
        for q in np.asarray(Q, float).reshape(-1, 3):
            h = s.b.find_nearest(Vector(q)); p = np.array(h[0]); n, w = s._at(h[2], p); P.append(p); N.append(n); W.append(w)
        return np.array(P), np.array(N), np.array(W)

    def pol(s, th, z):                                              # from outside toward the body axis
        th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); O = pol(th.ravel(), z.ravel(), np.full(th.size, 0.45)).reshape(th.shape + (3,)); return s.cast(O, -radial(th.ravel()).reshape(th.shape + (3,)), guess=0.27)

    def xz(s, x, z, front=True):                                    # from straight in front (or behind)
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); y = -0.6 if front else 0.5; return s.cast(np.stack([x, 0 * x + y, z], -1), [0, 1.0 if front else -1.0, 0], guess=0.5 if front else 0.45)


def legc(z, sg):
    return np.stack([sg * np.interp(z, [0.1, 0.59, 1.0], [0.155, 0.122, 0.105]), np.interp(z, [0.1, 0.35, 0.59, 1.0], [-0.030, -0.020, -0.050, -0.070]), np.asarray(z, float)], -1)


def legray(surf, z, ph, sg):                                        # ph 0 front, 90 outside
    z, ph = np.broadcast_arrays(np.asarray(z, float), np.asarray(ph, float)); a = ph * D2R; d = np.stack([np.sin(a) * sg, -np.cos(a), 0 * a], -1); return surf.cast(legc(z, sg) + d * (0.30 if surf is not S.get("trou") else 0.099), -d, guess=0.2)


def sheet(pc, P, N, W, UV, mat, t=0.003, wrap=False, name="sheet"):
    """grid with thickness; its rim keeps the colours of its own edge. wrap: UV has one column more"""
    Q = P - N * t; pc.cloth(Cloth(name, P, UV, mat, W, wrap=wrap)); pc.cloth(Cloth(name + "_in", Q, UV, mat, W, wrap=wrap)); M = P - N * t / 2
    if wrap:
        for i, k in ((0, 1), (-1, -2)):
            o = unit(P[i] - P[k]) * t * 0.35; pc.cloth(Cloth(name + "_rim", np.stack([P[i], M[i] + o, Q[i]]), np.stack([UV[i]] * 3), mat, np.stack([W[i]] * 3), wrap=True))
        return
    r = lambda X: np.concatenate([X[0], X[1:, -1], X[-1, ::-1][1:], X[1:-1, 0][::-1], X[:1, 0]]); inn = np.empty_like(P); inn[:] = P; inn[0], inn[-1] = P[1], P[-2]; inn[1:-1, 0], inn[1:-1, -1] = P[1:-1, 1], P[1:-1, -2]
    o = unit(r(P) - r(inn)) * t * 0.35; pc.cloth(Cloth(name + "_rim", np.stack([r(P), r(M) + o, r(Q)]), np.stack([r(UV)] * 3), mat, np.stack([r(W)] * 3)))


def metre_uv(P, mat):
    L = lambda ax: np.concatenate([np.zeros_like(np.take(P, [0], ax)[..., 0]), np.cumsum(np.linalg.norm(np.diff(P, axis=ax), axis=2), ax)], ax); return np.dstack([L(1), L(0)]) * tile(mat)


def row_uv(nv, nu, row, ulen):
    a, b, _ = ROW[row]; q, u = np.meshgrid(np.linspace(0.02, 0.98, nv), np.linspace(0, ulen, nu), indexing="ij"); return np.dstack([u + 0.11, a + (b - a) * q])


def blend_n(N, k=2):
    return unit(smooth_grid(N, k))


def stitches(pc, P, N, W, step=0.0125, ln=0.0075, w=0.0021, across=False, row="ttan", lift=0.0006):
    """thread along a path (or whipped across it)"""
    L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); n = max(2, int(L / step)); q, o, wt = resample(P, n * 3 + 1, N, W); o = unit(o); t = unit(np.gradient(q, axis=0))
    for i in range(1, n * 3, 3):
        d = unit(np.cross(o[i], t[i])) if across else t[i]; d = d - (d @ o[i]) * o[i]
        pc.ribbon(np.array([q[i] - d * ln / 2 - o[i] * 0.0006, q[i] + o[i] * lift, q[i] + d * ln / 2 - o[i] * 0.0006]), o[i], wt[i], w, w * 0.8, row, "tlbits", seg=4, tag="stitch")


def frame_path(P, N, W, inset=0):                                   # the border of a grid, closed
    a, b = inset, inset; X = [np.concatenate([x[a, b:-b or None], x[a:-a or None, -1 - b][1:], x[-1 - a, b:-b or None][::-1][1:], x[a:-a or None, b][::-1][1:]]) for x in (P, N, W)]; return X


def carve(V, F, fns, *attrs):
    """keep the part of a mesh where every function is above 0, cut cleanly through the faces"""
    T = np.array(tris(F)); X = np.hstack([V] + list(attrs)); k = V.shape[1]
    for fn in fns:
        f = np.asarray(fn(X[:, :k]), float); f = np.where(np.abs(f) < 1e-5, 1e-5, f); extra, key, out = [], {}, []; n = len(X)
        def cut(i, j):
            q = (min(i, j), max(i, j))
            if q not in key:
                t = f[q[0]] / (f[q[0]] - f[q[1]]); key[q] = n + len(extra); extra.append(X[q[0]] * (1 - t) + X[q[1]] * t)
            return key[q]
        pos = f[T] > 0; c = pos.sum(1); out += [tuple(t) for t in T[c == 3]]
        for t, p in zip(T[(c == 1) | (c == 2)], pos[(c == 1) | (c == 2)]):
            r = next(i for i in range(3) if p[i] == (p.sum() == 1)); a, b, d = t[r], t[(r + 1) % 3], t[(r + 2) % 3]; x, y = cut(a, b), cut(a, d)
            out += [(a, x, y)] if p.sum() == 1 else [(x, b, d), (x, d, y)]
        T = np.array(out); X = np.vstack([X] + ([np.array(extra)] if extra else [])); u = np.unique(T); m = np.full(len(X), -1); m[u] = np.arange(len(u)); X, T = X[u], m[T]
    r, i = [X[:, :k]], k
    for a in attrs:
        r.append(X[:, i:i + a.shape[1]]); i += a.shape[1]
    return (r[0], [tuple(int(j) for j in t) for t in T], *r[1:])


def calm(V, F, clear, n=30):
    """iron a form smooth (the folds of the underwear, the points of the bust) and keep it clear of the skin"""
    T = np.array(tris(F)); E = np.unique(np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1), axis=0); c = np.bincount(E.ravel(), minlength=len(V))[:, None].clip(1)

    def sm(X, k, a=0.5):
        for _ in range(k):
            s = np.zeros_like(X); np.add.at(s, E[:, 0], X[E[:, 1]]); np.add.at(s, E[:, 1], X[E[:, 0]]); X = X * (1 - a) + s / c * a
        return X
    V = sm(V, n)
    for _ in range(4):
        N = vnorm(V, F); d = B.signed(body.bvh, V)[0]; V = V + N * sm(np.clip(clear - d, 0, 0.02)[:, None], 4)
    return V, vnorm(V, F)


def shell(pc, V, F, N, W, uv, mat, t=0.003, edge="edge", edge_w=0.0052, least=0.05, tag="shell", inner=None):
    """a carved mesh as leather: outer and inner face and a rounded cut edge. uv: function(V) or None (boxes)"""
    for k, X in enumerate((V, V - N * t)):
        FF = F if k == 0 else [f[::-1] for f in F if inner is None or inner(V[list(f)].mean(0))]
        if uv is None:
            add_boxed(pc, X, FF, mat, W, tag)
        else:
            pc.add(X, FF, uv(V), mat, W, tag=tag)
    if edge:
        for L in loops(F):
            if np.linalg.norm(np.diff(V[L], axis=0), axis=1).sum() > least:
                q, o, w = resample(V[L + L[:1]], max(12, int(np.linalg.norm(np.diff(V[L], axis=0), axis=1).sum() / 0.008)), N[L + L[:1]], W[L + L[:1]]); pc.ribbon(q[:-1] - unit(o[:-1]) * t * 0.5, unit(o[:-1]), w[:-1], edge_w, t + 0.0018, edge, "tlbits", seg=6, closed=True, tag="cut_edge")


def girdle(surf, zf, width, lift):
    """path of a belt pulled tight over what lies under it: at(theta, dz) -> (point, outward, weights)"""
    T = np.linspace(-180, 180, 120, endpoint=False); Z = zf(T); hi, mid, lo = [np.hypot(*((surf.pol(T, Z + d * width)[0] - pol(T, Z + d * width, 0 * T))[:, :2]).T) for d in (0.45, 0.0, -0.45)]; g = lambda x, s_: gaussian_filter1d(x, s_, mode="wrap")
    k = np.clip(g((lo - hi) / (0.9 * width), 3.0), -0.6, 0.6); r = np.maximum(mid, (lo + hi) / 2); r = np.maximum(g(r, 2.0), r); r = g(r, 1.4) + lift; per_ = lambda x: (lambda t: np.interp((np.asarray(t, float) + 180) % 360 - 180, np.append(T, 180), np.append(x, x[0]))); rr, kk = per_(r), per_(k)

    def at(t, dz=0.0, off=0.0):
        t = np.atleast_1d(np.asarray(t, float)); z = zf(t) + dz; return pol(t, z, rr(t) + off - kk(t) * dz), unit(radial(t) + UP * kk(t)[:, None]), hipW(t, np.clip(z, WZ[0], WZ[-1]))
    return at


# ================================================================ CHEST
XE = lambda z: np.interp(z, [1.10, 1.18, 1.30, 1.388, 1.43, 1.46, 1.53, 1.60, 1.70], [0.038, 0.043, 0.050, 0.060, 0.031, 0.008, -0.034, -0.070, -0.110])      # front edge of the brown side; above 1.388 the fold of the lapel
XL = lambda z: np.interp(z, [1.10, 1.30, 1.39, 1.425, 1.47, 1.53, 1.60, 1.70], [0.012, 0.022, 0.022, 0.004, 0.026, 0.049, 0.077, 0.10])
YS = lambda z: np.interp(z, [1.1, 1.3, 1.45, 1.58], [-0.060, -0.050, -0.036, -0.018])
ELLN = lambda V, rx, ry: np.maximum((np.hypot(V[:, 0] / rx, (V[:, 1] + 0.028) / ry) - 1) * min(rx, ry), 2.0 * (1.52 - V[:, 2]))


def armhole(V):
    e = (np.hypot((V[:, 1] + 0.022) / 0.070, (V[:, 2] - 1.522) / 0.096) - 1) * 0.075; x = np.interp(V[:, 2], [1.42, 1.47, 1.53, 1.58], [0.114, 0.121, 0.136, 0.145]) - np.abs(V[:, 0]); m = np.maximum(e, x); return m + 0.013 * np.log(np.exp((e - m) / 0.013) + np.exp((x - m) / 0.013)) - 0.0045


def hemline(V):
    return V[:, 2] - (1.150 - 0.026 * np.exp(-((angle_of(V) - 14) / 15) ** 2))


def chest():
    pc = Piece("f_chest_tailor"); h = 0.0065 if FAST else 0.0045
    # ---- waistcoat: one smooth form over the torso, cut into front right (brown), front left (black) and back
    V, F, _ = form((-0.25, -0.17, 1.12), (0.25, 0.06, 1.60), 0.0115, 0.036, h=h, keep=lambda G: (np.abs(G[:, 0]) < 0.275) & (G[:, 2] < 1.645) & (G[:, 2] > 1.09)); V, N, F = trimmed(V, F, [], 6); V, N = calm(V, F, 0.0095); V = V - N * (0.0035 * sstep(1.25, 1.18, V[:, 2]))[:, None]; W = body.weights(V)
    F = tris(F); k = np.ones(len(V), bool); k &= (np.abs(V[:, 0]) < 0.19) & (V[:, 2] > 1.10) & (V[:, 2] < 1.635) & (ELLN(V, 0.05, 0.045) > 0); d = B.signed(body.bvh, V)[0]; k &= d > 0.003; F = [f for f in F if k[list(f)].all()]
    front = lambda V: YS(V[:, 2]) - V[:, 1]; neck = lambda V: ELLN(V, 0.081, 0.068); C = [hemline, armhole, neck]; nn = lambda q: unit(q)
    S["vestall"] = Surf(*carve(V, F, [hemline, armhole, neck], W)[:2], carve(V, F, [hemline, armhole, neck], W)[2]); raw = Surf(V, F, W)

    def uv(isl, back=False):
        o, a, b = VEST["isl"][isl]
        def f(V):
            t = angle_of(V); t = t % 360 if back else t; z = V[:, 2]; k = sstep(1.50, 1.56, z); v = z + 0.8 * k * np.maximum(0, (0.035 - V[:, 1]) if back else (V[:, 1] + 0.085)); s = np.clip(t * D2R * VEST["r"], a, b); return np.column_stack([(o + s - a) * VEST["ppm"] / VEST["w"], (v - VEST["z0"]) * VEST["ppm"] / VEST["h"]])
        return f
    bk = carve(V, F, C + [lambda V: -front(V)], N, W); shell(pc, bk[0], bk[1], unit(bk[2]), bk[3], uv("BK", True), "tlvest", edge="edgeb")
    fl = carve(V, F, C + [front, lambda V: V[:, 0] - XL(V[:, 2])], N, W); shell(pc, fl[0], fl[1], unit(fl[2]), fl[3], uv("FL"), "tlvest", edge="edgeb")
    V2 = V + N * 0.0034; fr = carve(V2, F, C + [lambda V: front(V) + 0.004, lambda V: XE(V[:, 2]) - V[:, 0]], N, W); shell(pc, fr[0], fr[1], unit(fr[2]), fr[3], uv("FR"), "tlvest", edge="edge")
    S["vest"] = Surf.join(Surf(fl[0], fl[1], fl[3]), Surf(fr[0], fr[1], fr[3]), Surf(bk[0], bk[1], bk[3])); br = Surf(V2, F, W)
    # lapel folded over the brown side
    nt, nw = (30, 12) if not FAST else (22, 9); t = np.linspace(0, 1, nt); q = np.linspace(0, 1, nw); zi = np.interp(t, [0, 1], [1.592, 1.386]); xi = XE(zi); xo = np.interp(t, [0, 0.40, 1.0], [-0.078, -0.112, 0.061]); zo = np.interp(t, [0, 0.40, 1.0], [1.590, 1.474, 1.380]) - 0.006 * np.sin(np.pi * np.clip((t - 0.40) / 0.6, 0, 1))
    X = xi[:, None] * (1 - q) + xo[:, None] * q; Z = zi[:, None] * (1 - q) + zo[:, None] * q; P, n, w = br.xz(X, Z); n = blend_n(n, 3); n = np.where((n[..., 1:2] > 0), -n, n); P = P + n * (0.0045 + 0.0050 * np.sin(np.pi * np.clip(q * 1.25, 0, 1)) ** 0.8)[None, :, None]; w = smooth_grid(w, 2); sheet(pc, P, n, w, metre_uv(P, "tlred"), "tlred", 0.0032, name="lapel")
    m = max(1, nw // 7); e = [np.concatenate([x[1:, -1 - m]]) for x in (P, n, w)]; stitches(pc, *e); e = [x[1, 2:-m] for x in (P, n, w)]; a, b, c = resample(P[nt // 5:nt // 5 + 3, nw // 2], 6, n[nt // 5:nt // 5 + 3, nw // 2], w[nt // 5:nt // 5 + 3, nw // 2]); stitches(pc, a, b, c, 0.008, 0.012, across=True)
    # three small straps down the front, one at the right shoulder
    for z in (1.352, 1.289, 1.226):
        x0 = XE(z); x = np.linspace(x0 - 0.030, x0 + 0.050, 14); P, n, w = S["vest"].xz(x, np.full(14, z) + 0.004 * np.linspace(-1, 1, 14)); n = unit(gaussian_filter1d(n, 2, axis=0)); P = P + n * 0.0028; P = gaussian_filter1d(P, 1.0, axis=0, mode="nearest"); pc.ribbon(P, n, w, 0.0165, 0.0036, "strap", "tlbits", flat=True, taper=[0.3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0.25], tag="vstrap"); buckle(pc, P[8] + n[8] * 0.002, n[8], P[9] - P[7], w[8], 0.0150); rivets(pc, [P[2] + n[2] * 0.0015], [n[2]], [w[2]], 0.0026)
        pc.ribbon(np.array([P[6] + UP * k * 0.0105 + n[6] * 0.0012 for k in np.linspace(-1, 1, 5)]), n[6], w[6], 0.006, 0.0028, "edge", "tlbits", flat=True, tag="vkeep")
    P, n, w = br.near(resample(np.array([(-0.121, 0.012, 1.605), (-0.121, -0.03, 1.60), (-0.119, -0.065, 1.57), (-0.114, -0.10, 1.53), (-0.111, -0.12, 1.497)]), 18)[0]); n = unit(gaussian_filter1d(n, 2, axis=0)); P = gaussian_filter1d(P, 1.2, axis=0, mode="nearest") + n * 0.0032; pc.ribbon(P, n, w, 0.027, 0.004, "strap", "tlbits", flat=True, taper=[1] * 9 + [0.9, 0.35], tag="sstrap"); buckle(pc, P[11] + n[11] * 0.0025, n[11], P[12] - P[10], w[11], 0.0245)
    # ---- shirt: yoke and sleeves in one form, only where the waistcoat leaves it to be seen
    V, F, _ = form((-0.43, -0.16, 1.40), (0.43, 0.06, 1.62), 0.0058, 0.020, h=0.0062 if FAST else 0.0045, keep=lambda G: (np.abs(G[:, 0]) < 0.44) & (G[:, 2] < 1.655) & (G[:, 2] > 1.385)); V, N, F = trimmed(V, F, [], 4); F = tris(F)
    ax = np.abs(V[:, 0]); az = 1.51; ph = np.degrees(np.arctan2(-(V[:, 1] + 0.022), V[:, 2] - az)); grow = sstep(0.185, 0.27, ax) * sstep(0.412, 0.385, ax); f = 0.55 * np.sin(2 * np.pi * (ax / 0.050 + 0.42 * np.sin(ph * D2R + 0.6))) + 0.45 * np.sin(2 * np.pi * ax / 0.029 + 2.2 * np.sin(2 * ph * D2R) + V[:, 0] * 7)
    V = V + N * (grow * (0.0080 + 0.0040 * sstep(0.25, 0.37, ax) + 0.0036 * f))[:, None]; d = B.signed(body.bvh, V)[0]; k = (d > 0.002) & (np.abs(V[:, 0]) < 0.435) & (V[:, 2] < 1.645) & (V[:, 2] > 1.392) & (ELLN(V, 0.044, 0.044) > 0); F = [f for f in F if k[list(f)].all()]; N = vnorm(V, F); W = body.weights(V); full = Surf(V, F, W)
    xv = lambda z: np.interp(z, [1.40, 1.452, 1.50, 1.56, 1.61], [-0.02, 0.0, 0.019, 0.037, 0.052]); vee = lambda V: np.where(V[:, 1] < -0.028, np.abs(V[:, 0]) - xv(V[:, 2]), 1.0)
    out = lambda V: 0.024 - np.minimum(np.minimum(armhole(V), ELLN(V, 0.081, 0.068)), np.where(front(V) > 0, np.maximum(V[:, 0] - XL(V[:, 2]), XE(V[:, 2]) - V[:, 0]), 1.0)); C = [lambda V: 0.400 - np.abs(V[:, 0]), lambda V: ELLN(V, 0.0585, 0.0585), vee, out]
    hid = 0.024 - out(V); d = B.signed(body.bvh, V)[0]; V = V - N * (np.minimum(0.0038 * sstep(0.0, 0.007, hid), np.maximum(d - 0.002, 0)) * (np.abs(V[:, 0]) < 0.13))[:, None]
    y = carve(V, F, C + [lambda V: 0.157 - np.abs(V[:, 0])], N, W); shell(pc, y[0], y[1], unit(y[2]), y[3], None, "linen", 0.0015, edge=None, tag="yoke")
    for sg in (1, -1):
        s = carve(V, F, C + [lambda V: V[:, 0] * sg - 0.157], N, W); add_round(pc, s[0], s[1], "linen", s[3], arm_uv, 0.28, "sleeve")
    # front facing along the open neck, collar standing up behind it
    for sg in (1, -1):
        z = np.linspace(1.468, 1.578, 16); u = np.linspace(-0.001, 0.0145, 5); X = sg * (np.maximum(xv(z), 0)[:, None] + u); P, n, w = full.xz(X, z[:, None] - 0.004 * u / 0.0145); n = blend_n(n, 2); P = P + n * (0.0020 + 0.0012 * np.sin(np.pi * np.linspace(0, 1, 5)))[None, :, None]; sheet(pc, P, n, w, metre_uv(P, "linen"), "linen", 0.0022, name="facing"); stitches(pc, P[:, 3], n[:, 3], w[:, 3], 0.0095, 0.005, 0.0013, row="xcord")
    th = np.linspace(38, 322, 72 if not FAST else 48); a = th * D2R; f = np.abs((th + 180) % 360 - 180); O = np.stack([0.0590 * np.sin(a), -0.028 - 0.0590 * np.cos(a), 0 * a + 1.75], -1); P0, _n, _w = full.cast(O, [0, 0, -1.0], guess=0.15); P0[:, 2] = gaussian_filter1d(P0[:, 2], 5.0 if FAST else 7.5, mode="nearest"); wt = body.weights(P0); wt = gaussian_filter1d(wt, 2.0, axis=0, mode="nearest"); R = np.stack([np.sin(a), -np.cos(a), 0 * a], -1); hh = np.interp(f, [38, 45, 60, 90, 180], [0.003, 0.014, 0.025, 0.030, 0.033]); v = np.linspace(-0.45, 1, 9); lean = np.interp(f, [38, 60, 110, 180], [0.22, 0.16, 0.03, -0.02])
    P = P0[None] + v[:, None, None] * hh[None, :, None] * UP + (R * lean[:, None])[None] * (np.maximum(v, 0) ** 1.4)[:, None, None] * hh[None, :, None]; P = P + R[None] * (0.0006 * np.sin(np.radians(th) * 5 + 1)[None] * np.maximum(v, 0)[:, None])[..., None]; n = np.broadcast_to(R, P.shape); w = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(P.shape[:2] + (NB,)), 4); sheet(pc, P, n, w, metre_uv(P, "linen"), "linen", 0.0032, name="collar"); stitches(pc, P[-2], R, w[-2], 0.0095, 0.005, 0.0013, row="xcord")
    # rolled cuffs with a button tab
    for sg in (1, -1):
        ring = arm_tools(sg)[2]; prof = np.array([(0.374, 0.0040), (0.399, 0.0040), (0.411, 0.0075), (0.4135, 0.0135), (0.409, 0.0195), (0.401, 0.0205), (0.3965, 0.0180), (0.391, 0.0215), (0.378, 0.0220), (0.369, 0.0185), (0.366, 0.0120), (0.369, 0.0060)]); nu = 48 if not FAST else 36; p = np.arange(nu) / nu * 360; a = p * D2R
        off = prof[:, 1][:, None] * (1 + 0.10 * np.sin(3 * a + 0.7 * sg) + 0.07 * np.sin(5 * a + 2)) + 0.0014 * np.sin(8 * a + prof[:, :1] * 300); X = prof[:, :1] + 0.0045 * np.sin(a + 0.8) + 0.002 * np.sin(3 * a); P = ring(X, np.broadcast_to(p, X.shape), np.maximum(off, 0.0036)); w = np.broadcast_to(gaussian_filter1d(body.weights(P[0]), 2, axis=0, mode="wrap"), P.shape[:2] + (NB,)); P = np.concatenate([P, P[:1]]); w = np.concatenate([w, w[:1]]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]); uvc = np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 1.5, (len(P), nu + 1)), np.broadcast_to(L[:, None] * 4, (len(P), nu + 1))]); c = Cloth("cuff", P, uvc, "linen", w, wrap=True); pc.cloth(c)
        top = Surf.join(full, Surf(P.reshape(-1, 3), grid_tris(len(P), nu, True), w.reshape(-1, NB))); x = np.linspace(0.404, 0.312, 16) * sg; Q = np.stack([x, 0 * x - 0.040, 0 * x + 1.66], -1); q, n, wt = top.cast(Q, [0, 0.10, -1.0], guess=0.1); q = gaussian_filter1d(q, 1.0, axis=0, mode="nearest"); n = unit(gaussian_filter1d(n, 2.5, axis=0, mode="nearest")); pc.ribbon(q + n * 0.0022, n, wt, 0.021, 0.0030, "twb", "linen", flat=True, taper=[1] * 12 + [0.9, 0.3], tag="tab"); j = 12
        pc.bead(q[j] + n[j] * 0.0042, n[j], 0.0062, 0.0016, wt[j], "strap", seg=12, rows=5, tag="button")
    return pc


# ================================================================ LEGS
def trou_uv(V):
    s = np.where(V[:, 0] >= 0, 1.0, -1.0); c = legc(V[:, 2], 1.0); a = np.arctan2(V[:, 0] * s - c[:, 0], -(V[:, 1] - c[:, 1])); return np.column_stack([a / (2 * np.pi) * 0.5, V[:, 2]])


def legs():
    pc = Piece("f_legs_tailor"); re = run_extra(0.0060, 0.0050, 0.013)

    def extra(V, N):
        s = np.where(V[:, 0] >= 0, 1.0, -1.0); z = V[:, 2]; c = legc(z, 1.0); a = np.arctan2(V[:, 0] * s - c[:, 0], -(V[:, 1] - c[:, 1])); inn = sstep(0.15, 0.7, -N[:, 0] * s) * sstep(0.62, 0.78, z)
        loose = np.interp(z, [0.14, 0.225, 0.262, 0.33, 0.42, 0.52, 0.60, 0.72, 0.90, 1.02, 1.17], [-0.0028, -0.0028, 0.0095, 0.0090, 0.0065, 0.0055, 0.0035, 0.0055, 0.0040, 0.0010, -0.0015]); b = lambda lo, hi: sstep(lo, lo + 0.05, z) * sstep(hi, hi - 0.07, z)
        w = lambda *q: sum(np.sin(a * m + z * k * 2 * np.pi + p + 1.3 * s) for m, k, p in q) / len(q); one = lambda x: np.sign(x) * np.abs(x) ** 0.8     # few, uneven, slanting folds
        f = 0.0075 * b(0.215, 0.40) * one(w((1, 17, 0.3), (-2, 11, 1.9), (2, 6, 4.0))) + 0.0050 * b(0.36, 0.74) * one(w((-1, 13, 2.0), (2, 9, 0.5), (1, 5, 3.0))) * (0.5 + 0.5 * np.clip(-np.cos(a), 0, 1)) + 0.0038 * b(0.70, 0.98) * w((1, 9, 0.0), (-1, 7, 2.2))
        return re(V, N) + (loose + f) * (1 - 0.85 * inn)
    V, N, F, W = skin_layer(pc, "tltrou", lambda V: (body.arm_w < 0.5) & (np.abs(V[:, 0]) < 0.30) & (V[:, 2] > 0.12) & (V[:, 2] < 1.19), [((0, 0, 1.166), (0, 0, 1)), ((0, 0, 0.142), (0, 0, -1))], lift=0.0060, smooth=8, extra=extra, fine=not FAST, uv=trou_uv, period=0.5, smooth_where=lambda V: 1 - 0.75 * sstep(0.075, 0.03, np.abs(V[:, 0])) * sstep(0.86, 0.90, V[:, 2]) * sstep(1.02, 0.97, V[:, 2]))
    T = Surf(V, F, W); S["trou"] = T; tr = lambda t, z: T.pol(t, z)
    # waistband, seams, pocket, patches, thigh strap
    at = girdle(T, lambda t: 0 * t + 1.150, 0.032, 0.0004); q, n, w = at(np.linspace(-180, 180, 90, endpoint=False)); pc.ribbon(q, n, w, 0.036, 0.0034, "twb", "tltrou", closed=True, flat=True, tag="waistband"); q, n, w = at(2.0); pc.bead(q[0] + n[0] * 0.003, n[0], 0.0085, 0.0022, w[0], "strap", seg=14, tag="button")
    z = np.linspace(1.135, 1.005, 14); q, n, w = T.xz(0.012 + 0 * z, z); stitches(pc, q, n, w, 0.010, 0.0055, 0.0014, row="xcord")
    z = np.linspace(1.135, 0.985, 16); q, n, w = T.xz(0 * z, z, False); pc.ribbon(q + n * 0.0002, unit(n), w, 0.0055, 0.0022, "twb", "tltrou", seg=6, tag="seam")
    for sg in (1, -1):
        z = np.linspace(1.13, 0.25, 80); q, n, w = legray(T, z, 92, sg) if False else T.cast(legc(z, sg) + np.array([0.25 * sg, 0.006, 0]), [-sg, 0, 0], guess=0.13); pc.ribbon(q + n * 0.0001, n, w, 0.0055, 0.0022, "twb", "tltrou", seg=6, tag="seam"); stitches(pc, q + np.array([0, -0.0065, 0]) + n * 0.0003, n, w, 0.012, 0.006, 0.0013, row="xcord")
        nv, nu = (18, 16) if not FAST else (13, 12); v, u = np.meshgrid(np.linspace(0, 1, nv), np.linspace(-1, 1, nu), indexing="ij"); z = 0.500 + 0.178 * v + 0.004 * np.sin(u * 3 + sg); a = (u * (35 - 4 * np.abs(v - 0.5)) + 3 + 2 * np.sin(v * 5 + sg)) * D2R; d = np.stack([np.sin(a) * sg, -np.cos(a), 0 * a], -1); C = legc(z, sg)
        q, n, w = T.cast(C + d * 0.25, -d, guess=0.17); n = blend_n(n, 2); q = q + n * 0.0026; sheet(pc, q, n, w, metre_uv(q, "tlred") + 0.3 * sg, "tlred", 0.0028, name="kneepatch"); stitches(pc, *frame_path(q, n, w), 0.0150, 0.011, 0.0019, across=True)
    nv, nu = 13, 12; v, u = np.meshgrid(np.linspace(0, 1, nv), np.linspace(0, 1, nu), indexing="ij"); x = -0.062 - 0.094 * u; z = 1.040 - 0.004 * u + (v - 1) * (0.098 + 0.020 * (1 - np.abs(2 * u - 1))); q, n, w = T.xz(x, z, False); n = blend_n(n, 3); q = q + n * 0.0024; sheet(pc, q, n, w, metre_uv(q, "tltrou"), "tltrou", 0.0026, name="pocket"); stitches(pc, *frame_path(q, n, w, 1), 0.0105, 0.0060, 0.0015)
    v, u = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 9), indexing="ij"); q, n, w = T.xz(0.090 + 0.070 * u, 0.735 + 0.085 * v, False); n = blend_n(n, 2); q = q + n * 0.0018; sheet(pc, q, n, w, metre_uv(q, "tltrou") + 0.37, "tltrou", 0.0024, name="patch"); stitches(pc, *frame_path(q, n, w), 0.0150, 0.010, 0.0017, across=True)
    a = np.linspace(0, 2 * np.pi, 56, endpoint=False); z = 0.800 + 0.012 * np.cos(a); d = np.stack([-np.sin(a), -np.cos(a), 0 * a], -1); q, n, w = T.cast(legc(z, -1) + d * np.where(np.sin(a) < 0, 0.098, 0.25)[:, None], -d, guess=0.12); q = gaussian_filter1d(q, 1.0, axis=0, mode="wrap") + d * 0.0022; pc.ribbon(q, d, gaussian_filter1d(w, 1.5, axis=0, mode="wrap"), 0.022, 0.0036, "strap", "tlbits", closed=True, flat=True, tag="thighstrap")
    # ---- shirt tail behind, falling from under the band
    nv, nu = (20, 60) if not FAST else (15, 44); th = np.linspace(112, 248, nu); s = np.linspace(0, 1, nu); hem = np.interp(s, [0, 0.15, 0.42, 0.60, 0.80, 1], [1.000, 0.992, 1.004, 1.022, 1.052, 1.070]) + 0.007 * np.sin(s * 12.5) + 0.003 * np.sin(s * 27 + 1) + 0.002 * np.sin(s * 43); v = np.linspace(0, 1, nv)[:, None]; Z = 1.150 + (hem - 1.150)[None] * v; q, n, w = tr(np.broadcast_to(th, Z.shape), Z); r = np.hypot(q[..., 0], q[..., 1] - cy(Z)); C = np.stack([q[..., 0], q[..., 1]], -1); r = np.maximum(r, gaussian_filter(r, (1, 2.0), mode="nearest")); r = np.maximum.accumulate(r - 0.10 * (1.15 - Z), axis=0) + 0.10 * (1.15 - Z); r = gaussian_filter(r, (0.6, 1.2), mode="nearest") + 0.0042 + v * (0.0035 + 0.0045 * np.sin(np.radians(th) * 13 + 0.8 * np.sin(np.radians(th) * 5)))[None]
    P = pol(np.broadcast_to(th, Z.shape).ravel(), Z.ravel(), r.ravel()).reshape(q.shape); w = smooth_grid(w, 3); n = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); n = unit(n); n = n if (n * radial(np.broadcast_to(th, Z.shape).ravel()).reshape(n.shape)).sum() > 0 else -n; sheet(pc, P, n, w, metre_uv(P, "linen"), "linen", 0.0022, name="tail"); S["tail"] = Surf(P.reshape(-1, 3), grid_tris(nv, nu), w.reshape(-1, NB)); stitches(pc, P[-2], n[-2], w[-2], 0.010, 0.005, 0.0013, row="xcord")
    # ---- the split apron: each panel goes with its own leg
    for sg, key in ((-1, "R"), (1, "L")):
        nv, nu = (44, 72) if not FAST else (34, 54); a = np.linspace(0, 1, nu); hem = 0.700 + 0.004 * np.sin(a * 17 + sg) + 0.0025 * np.sin(a * 47)
        for c, dp, wd in (((0.41, 0.036, 0.020), (0.80, 0.014, 0.018)) if sg < 0 else ((0.43, 0.034, 0.019), (0.14, 0.012, 0.016))):
            hem = hem + dp * np.clip(1 - np.abs(a - c) / wd, 0, 1)
        Z = 1.136 + (hem - 1.136)[None] * np.linspace(1, 0, nv)[:, None]; zz = Z[:, 0]; xi = np.interp(zz, [0.69, 0.95, 1.136], [-0.016, 0.018, 0.043] if sg < 0 else [0.050, 0.030, 0.018]) * 1.0; ti = np.zeros(nv)
        for _ in range(8):
            ti = np.degrees(np.arcsin(np.clip(xi / skirtR(ti, zz), -0.9, 0.9)))
        te = np.interp(zz, [0.69, 1.136], [112.0, 118.0]) * sg; A = a ** 1.0; Th = ti[:, None] * (1 - A) + te[:, None] * A; lay = 0.0065 + (0.0052 * sstep(35, 5, np.abs(Th)) if sg < 0 else 0)
        q = tr(Th, Z)[0]; rq = np.hypot(q[..., 0], q[..., 1] - cy(Z)); rq = np.where(Z > 0.90, np.minimum(rq, skirtR(Th, Z) + 0.02), 0); rg = np.maximum(skirtR(Th, Z), rq); rg = np.maximum(gaussian_filter(rg, (2.0, 2.0), mode="nearest"), rq); co = np.maximum(np.cos(np.radians(Th)), 0.3); yf = np.maximum.accumulate((rg * co)[::-1], axis=0)[::-1]; k = sstep(50, 25, np.abs(Th)); rg = rg * (1 - k) + yf / co * k; rg = gaussian_filter(rg, (1.2, 1.2), mode="nearest")
        P = pol(Th.ravel(), Z.ravel(), (rg + lay).ravel()).reshape(nv, nu, 3); W_ = skirtW(Th, Z, sg); o, a0, a1 = APR["isl"][key]; UVp = np.dstack([(o + np.clip(Th * D2R * APR["r"], a0, a1) - a0) * APR["ppm"] / APR["w"], (Z - APR["z0"]) * APR["ppm"] / APR["h"]]); c = Cloth("apron" + key, P, UVp, "tlapron", W_, margin=0.004, weight_fix=0.0); c.on_layers = 0.0065; c.max_off = 0.012; c.hidden = True
        CLOTHS.append((pc, c, lambda p, c=c, sg=sg, key=key: apron_trim(p, c, sg, key)))
    # ---- the apron's shaped waistband
    base = [Surf(body.V, body.T, body.W), T, S["tail"]] + ([S["vest"]] if "vest" in S else []); J = Surf.join(*base); th = np.linspace(-180, 180, 120 if not FAST else 90, endpoint=False); nt = lambda c, w_: np.clip(1 - np.abs((th - c + 180) % 360 - 180) / w_, 0, 1); ztop = 1.206 - 0.034 * np.minimum(1, 1.8 * nt(13, 15)) - 0.026 * np.minimum(1, 1.8 * nt(180, 13)) + 0.004 * np.cos(2 * np.radians(th)); nv = 8; v = np.linspace(0, 1, nv)[:, None]; Z = 1.108 + (ztop - 1.108)[None] * v; TT = np.broadcast_to(th, Z.shape)
    q = J.pol(TT, Z)[0]; r = np.hypot(q[..., 0], q[..., 1] - cy(Z)); r = np.maximum(r, gaussian_filter(r, (0, 2.5), mode="wrap")); r = gaussian_filter(r, (1.0, 1.5), mode=("nearest", "wrap")) + 0.0052; r = np.maximum(r, skirtR(TT, Z) * (Z < 1.14) + 0.0125 * (Z < 1.14)); r = gaussian_filter(r, (0.8, 0.8), mode=("nearest", "wrap")); P = pol(TT.ravel(), Z.ravel(), r.ravel()).reshape(nv, -1, 3); w = hipW(TT, Z); n = radial(TT.ravel()).reshape(P.shape); L = np.append(np.radians(th + 180), 2 * np.pi) * 0.16; L = L / L[-1] * 1.0
    sheet(pc, P, n, w, np.dstack([np.broadcast_to(L * 2, (nv, len(L))), np.concatenate([Z, Z[:, :1]], 1) * 2]), "tlred", 0.0034, wrap=True, name="band"); e = [np.vstack([x[-2], x[-2, :1]]) for x in (P, n, w)]; stitches(pc, *e); S["band"] = Surf(P.reshape(-1, 3), grid_tris(nv, P.shape[1], True), w.reshape(-1, NB)); pc.ribbon(P[-1] - n[-1] * 0.0017, n[-1], w[-1], 0.0052, 0.0050, "edge", "tlbits", seg=6, closed=True, tag="bandedge")
    return pc


def apron_trim(pc, c, sg, key):
    P, W = c.P, c.W; n = c.normals(); th = angle_of(P.reshape(-1, 3)); n = n if (n.reshape(-1, 3) * radial(th)).sum() > 0 else -n; sheet(pc, P, n, W, c.UV, "tlapron", 0.0034, name="apron"); A = Surf(P.reshape(-1, 3), grid_tris(*P.shape[:2]), W.reshape(-1, NB)); S["apron" + key] = A
    q = [np.concatenate([x[0, ::-1], x[1:, 0]]) for x in (P, n, W)]; pc.ribbon(q[0] - q[1] * 0.0017, q[1], q[2], 0.0050, 0.0048, "edge" if sg < 0 else "edgeb", "tlbits", seg=6, tag="apredge")
    def lay(t0, t1, z0, z1, lift, nv=16, nu=16, cut=None, wob=0.0, saw=0.0, tilt=0.0):
        v, u = np.meshgrid(np.linspace(0, 1, nv), np.linspace(0, 1, nu), indexing="ij"); T = t0 + (t1 - t0) * u; Z = z0 + (z1 - z0) * v + wob * np.sin(u * 7 + v * 3) + tilt * (u - 0.5)
        if cut:
            Z = Z + (1 - v) * cut * np.clip(np.abs(2 * u - 1) * 3 - 2, 0, 1)
        if saw:
            k = np.zeros((nv, nu)); k[0, ::2] = k[-1, ::2] = 1; Z = Z + saw * k * np.where(v < 0.5, -1, 1); k = np.zeros((nv, nu)); k[::2, 0] = k[::2, -1] = 1; T = T + np.degrees(saw / 0.2) * k * np.where(u < 0.5, -1, 1) * np.sign(t1 - t0)
        q, m, w = A.pol(T, Z); m = blend_n(m, 3); return q + m * lift, m, smooth_grid(w, 2)
    if sg < 0:
        q, m, w = lay(-18, -64, 0.782, 0.965, 0.0040, 18, 20, cut=0.030, tilt=-0.006); sheet(pc, q, m, w, metre_uv(q, "tlred") + 0.2, "tlred", 0.0040, name="bigpocket"); e = frame_path(q, m, w, 1); stitches(pc, *e); s = [x[-1] for x in (q, m, w)]; pc.ribbon(s[0] + s[1] * 0.0006 - UP * 0.006, s[1], s[2], 0.015, 0.0036, "strap", "tlbits", flat=True, tag="pocketrim"); rivets(pc, [q[-2, 1] + m[-2, 1] * 0.002, q[-2, -2] + m[-2, -2] * 0.002], [m[-2, 1], m[-2, -2]], [w[-2, 1], w[-2, -2]], 0.0038)
    else:
        q, m, w = lay(22, 66, 0.738, 0.905, 0.0036, 14, 16, wob=0.0015, tilt=0.008); sheet(pc, q, m, w, metre_uv(q, "tlred") + 0.6, "tlred", 0.0036, name="patchL"); stitches(pc, *frame_path(q, m, w), 0.0165, 0.012, 0.0019, across=True); C = [(1, 1), (-2, 1), (-2, -2), (1, -2)]; rivets(pc, [q[i] + m[i] * 0.001 for i in C], [m[i] for i in C], [w[i] for i in C], 0.0038)
        for t0, t1, z0, z1, lf, row, tl in ((26, 45, 0.762, 0.852, 0.0062, "swb", 0.005), (39, 58, 0.794, 0.888, 0.0088, "swm", -0.007)):
            q, m, w = lay(t0, t1, z0, z1, lf, 17, 17, saw=0.0026, tilt=tl); sheet(pc, q, m, w, row_uv(17, 17, row, 0.09), "tlbits", 0.0020, name="swatch"); f = [x[2:-2, 1 if row == "swb" else -2] for x in (q, m, w)]; stitches(pc, *f, 0.012, 0.007, 0.0016, across=True); f = [x[1, 2:-2] for x in (q, m, w)]; stitches(pc, *f, 0.012, 0.007, 0.0016, across=True)
        q, m, w = A.pol(np.linspace(38, 41, 6), np.linspace(0.862, 0.842, 6)); pc.ribbon(q + m * 0.0125, m, w, 0.0026, 0.0026, "xsteel", "tlbits", seg=6, tag="pin")


# ================================================================ WAIST
def waist():
    pc = Piece("f_waist_tailor"); pc.after = waist_after; return pc


def cyl(pc, p, axis, prof, W, row, u0=0.0, seg=18, squash=1.0, out=None):
    """turned piece with one row of the bits sheet along it"""
    o = unit(axis); m = np.array([0, -1.0, 0]) if out is None else np.asarray(out, float); m = unit(m - (m @ o) * o); s = np.cross(o, m); a = np.arange(seg) / seg * 2 * np.pi; prof = np.asarray(prof, float); P = np.asarray(p) + o * prof[:, :1, None] + ((s * np.cos(a)[:, None] + m * (np.sin(a) * squash)[:, None])[None] * prof[:, 1][:, None, None]); L = prof[:, 0]; y0, y1, _ = ROW[row]; q = (L - L.min()) / max(1e-6, L.max() - L.min())
    pc.cloth(Cloth("cyl", P, np.dstack([np.broadcast_to(u0 + np.arange(seg + 1) / seg * 0.25, (len(P), seg + 1)), np.broadcast_to((y0 + (y1 - y0) * (0.03 + 0.94 * q))[:, None], (len(P), seg + 1))]), "tlbits", np.broadcast_to(W, P.shape[:2] + (NB,)).copy(), wrap=True))


def spool(pc, p, axis, W, row, L=0.050, r=0.0185, R=0.0215, out=None):
    cyl(pc, p, axis, [(-L * 0.36, 0.006), (-L * 0.36, r * 0.92), (-L * 0.30, r), (0, r * 1.03), (L * 0.30, r), (L * 0.36, r * 0.92), (L * 0.36, 0.006)], W, row)
    for s in (-1, 1):
        cyl(pc, np.asarray(p) + unit(axis) * s * L * 0.43, unit(axis) * s, [(-L * 0.08, 0.005), (-L * 0.08, R * 0.95), (-L * 0.05, R), (L * 0.05, R), (L * 0.08, R * 0.93), (L * 0.08, 0.0062), (L * 0.03, 0.0050), (L * 0.03, 0.0002)], W, "wood")


def waist_after(pc):
    A = [S[k] for k in ("band", "apronR", "apronL", "trou", "tail") if k in S] or [Surf(body.V, body.T, body.W)]; J = Surf.join(*A); rad = np.radians
    lv = girdle(J, lambda t: 0 * t + 1.142, 0.034, 0.0030); T = np.linspace(-180, 180, 110, endpoint=False)
    for at, w_, th_ in ((lv, 0.034, 0.0046), (girdle(J, lambda t: 1.098 + 0.029 * np.sin(rad(t) - 0.25), 0.026, 0.0068), 0.026, 0.0042), (girdle(J, lambda t: 1.098 - 0.029 * np.sin(rad(t) - 0.25), 0.026, 0.0112), 0.026, 0.0042)):
        q, n, w = at(T); pc.ribbon(q, n, w, w_, th_, "strap", "tlbits", closed=True, flat=True, tag="belt")
    q, n, w = lv([5.0, 8.0, 2.0]); buckle(pc, q[0] + n[0] * 0.0035, n[0], q[1] - q[2], w[0], 0.0345)
    for i in range(3):
        q, n, w = lv(-7.0 - 6 * i, off=0.0024); pc.torus(q[0], n[0], 0.0030, 0.0010, w[0], seg=10, ring=4, tag="eyelet")
    # straps looped over the belt, with a rivet; some carry a ring
    def tag(t, low, wd=0.016, ring=False):
        z = np.linspace(1.166, low, 14); q, n, w = J.pol(np.full(14, float(t)), z); r = np.hypot(q[:, 0], q[:, 1] - cy(z)); b = lv(t, off=0.0060)[0][0]; rb = np.hypot(b[0], b[1] - cy(b[2])); r = np.maximum(r + 0.0175 * sstep(1.02, 1.06, z) + 0.004, np.where(z > 1.115, rb, 0)); r[0] -= 0.008; r = gaussian_filter1d(r, 1.0, mode="nearest"); p = pol(np.full(14, float(t)), z, r); o = radial(np.full(14, float(t))); ww = hipW(np.full(14, float(t)), np.clip(z, WZ[0], WZ[-1])); pc.ribbon(p, o, ww, wd, 0.0040, "strap", "tlbits", flat=True, taper=[1] * 9 + [0.85, 0.5], tag="hangstrap"); rivets(pc, [p[-4] + o[-4] * 0.002], [o[-4]], [ww[-4]], 0.0036)
        if ring:
            pc.torus(p[-1] - UP * 0.010, o[-1], 0.0095, 0.0018, ww[-1], seg=18, ring=6, tag="ring")
        return p[-1], o[-1], ww[-1]
    tag(-48, 1.062); a0 = tag(-31, 1.078); tag(-17, 1.105, 0.013); tag(24, 1.058); wl = tag(146, 1.052, ring=True)
    # pouch on her right, the maker's knife behind it
    t = -80.0; q, n, w = J.pol(np.array([t, t, t]), np.array([1.075, 1.03, 0.98])); o = radial(np.array([t]))[0]; r = np.max([(x - q[1]) @ o for x in q]); pw = J.pol(np.array([t]), np.array([1.035]))[2][0]; p = np.array([q[1][0], q[1][1], 1.094]) + o * (max(r, 0) - 0.0015); pouch(pc, p, o, pw, 0.108, 0.140, 0.046, "tlred", "tlred"); s = np.cross(UP, o)
    f = np.array([p + o * (0.046 * 1.05 + 0.0075) + UP * z for z in np.linspace(-0.030, -0.112, 9)]); f[-3:] += -o * np.array([0.000, 0.002, 0.005])[:, None]; pc.ribbon(f, o, pw, 0.020, 0.0040, "strap", "tlbits", flat=True, taper=[1] * 7 + [0.9, 0.4], tag="pouchstrap"); buckle(pc, f[4] + o * 0.0025, o, DOWN, pw, 0.0190)
    for k in (-1, 1):
        g = np.array([p + s * k * 0.032 + o * 0.004 + UP * z for z in (0.030, 0.012, -0.01)]); pc.ribbon(g, o, pw, 0.015, 0.0045, "strap", "tlbits", flat=True, tag="pouchloop")
    t = -108.0; q, n, w = J.pol(np.full(3, t), np.array([1.10, 1.03, 0.96])); o = radial(np.array([t]))[0]; ax = unit(np.array([0.03, -0.16, 1.0])); p = q[np.argmax([(x @ o) for x in q])] * [1, 1, 0] + np.array([0, 0, 1.12]) + o * 0.0145; kw = J.pol(np.array([t]), np.array([1.05]))[2][0]
    cyl(pc, p, ax, [(-0.030, 0.002), (-0.030, 0.0085), (0.0, 0.0095), (0.035, 0.0085), (0.062, 0.0105), (0.076, 0.0085), (0.080, 0.002)], kw, "tbrown", squash=0.75, out=o, seg=14); cyl(pc, p, ax, [(-0.036, 0.0095), (-0.028, 0.0100)], kw, "xsteel", squash=0.8, out=o, seg=14); L = np.linspace(-0.030, -0.185, 10); pc.ribbon(p + ax * L[:, None], o, kw, 0.018, 0.0032, "xsteel", "tlbits", seg=6, taper=[1, 1, 1, 0.95, 0.8, 0.45, 0.08], tag="knife"); g = np.array([p + ax * z + o * 0.002 for z in (-0.04, -0.07, -0.10)]); pc.ribbon(g, o, kw, 0.026, 0.0095, "strap", "tlbits", flat=True, tag="sheath")
    # shears hanging from their strap over the pocket
    t = -33.0; q, n, w = J.pol(np.full(6, t), np.linspace(1.04, 0.84, 6)); g = J.pol(*np.meshgrid(np.array([-46.0, -39, -33, -27, -20]), np.linspace(1.05, 0.86, 8))); o = g[1].reshape(-1, 3).mean(0); o = unit(o * [1, 1, 0]); c0 = q[1]; lift = max((x - c0) @ o for x in g[0].reshape(-1, 3) if abs((x - c0) @ np.cross(UP, o)) < 0.048) + 0.0075; p = np.array([c0[0], c0[1], 0.985]) + o * lift; s = np.cross(UP, o); sw = J.pol(np.array([t]), np.array([0.96]))[2][0]; X = lambda u, v, k=0.0: p + s * u + UP * v + o * k
    for k in (-1, 1):
        a = np.linspace(0, 2 * np.pi, 26, endpoint=False); cx_, cz_ = 0.0245 * k, 0.062; tl = 0.35 * k; ex, ez = 0.0165 * np.cos(a), 0.0255 * np.sin(a); pc.ribbon(np.array([X(cx_ + x * np.cos(tl) + y * np.sin(tl), cz_ - x * np.sin(tl) + y * np.cos(tl), 0.001 * k) for x, y in zip(ex, ez)]), o, sw, 0.0066, 0.0058, "xsteel", "tlbits", seg=8, closed=True, tag="bow")
        sh = np.array([(0.013 * k, 0.040), (0.009 * k, 0.026), (0.0035 * k, 0.010), (-0.002 * k, -0.006)]); pc.ribbon(np.array([X(u, v, 0.001 * k) for u, v in resample(sh, 10)[0]]), o, sw, 0.0098, 0.0050, "xsteel", "tlbits", tag="shank", taper=[0.7, 0.8, 1, 1.25]); bl = np.linspace(0.008, -0.128, 14); pc.ribbon(np.array([X(-0.0035 * k * np.clip(-v / 0.05, -0.3, 1) * np.interp(v, [-0.128, -0.05], [0.25, 1.0]) , v, 0.0016 * k) for v in bl]), o, sw, 0.0150, 0.0034, "xsteel", "tlbits", seg=6, taper=[0.8, 1, 0.95, 0.85, 0.7, 0.5, 0.12], tag="blade")
    pc.bead(X(0, 0, 0.004), o, 0.0052, 0.0020, sw, "plain", seg=12, tag="pivot"); pc.torus(X(-0.006, 0.092, -0.001), s, 0.0105, 0.0017, sw, seg=16, ring=6, tag="ring")
    # measuring tape: two ends over the left panel
    for t0, t1, z1, ph in ((27.0, 25.0, 0.935, 0.0), (35.0, 40.0, 0.800, 1.3)):
        z = np.linspace(1.092, z1, 30); u = np.linspace(0, 1, 30); q, n, w = J.pol(t0 + (t1 - t0) * u + 1.3 * np.sin(u * 9 + ph), z); n = unit(gaussian_filter1d(n, 4, axis=0, mode="nearest")); lf = 0.0035 + np.where(z < 0.915, 0.0105 * sstep(0.935, 0.905, z), 0) + 0.0110 * sstep(1.055, 1.075, z); pc.ribbon(gaussian_filter1d(q, 1.2, axis=0, mode="nearest") + n * lf[:, None], n + np.cross(UP, n) * (0.25 * np.sin(u * 7 + ph))[:, None], w, 0.0135, 0.0018, "tape", "tlbits", seg=6, flat=True, tag="tape")
    # thread spools on cords on her left
    SW = J.pol(np.array([70.0]), np.array([1.02]))[2][0]
    for t, z, ax, row in ((59, 1.000, (0.10, 0.0, 1.0), "tblue"), (79, 1.022, (-0.12, 0.16, 1.0), "tbrown"), (71, 0.940, (0.75, -0.62, 0.22), "ttan")):
        q, n, w = J.pol(np.array([float(t)] * 3), np.array([z + 0.025, z, z - 0.025])); o = radial(np.array([float(t)]))[0]; ax = unit(np.array(ax)); horiz = row == "ttan"; ax = unit(ax - (ax @ o) * o * 0.6) if horiz else ax; p = q[1] + o * (max((x - q[1]) @ o for x in q) + (0.034 if horiz else 0.0255)); spool(pc, p, ax, SW, row, 0.056 if not horiz else 0.054, 0.0190, 0.0222)
        b = lv(t, dz=-0.012, off=0.008)[0][0]; g = np.array([b, (b + p + UP * 0.03) / 2 + o * 0.004, p + UP * (0.030 if not horiz else 0.022)]); pc.ribbon(resample(g, 8)[0], o, SW, 0.0036, 0.0036, "xcord", "tlbits", seg=5, tag="cord")
    for t, z1, ph in ((66, 0.880, 0.0), (86, 0.865, 1.0), (52, 0.985, 2.0)):
        z = np.linspace(1.085, z1, 20); u = np.linspace(0, 1, 20); q, n, w = J.pol(t + 2.5 * np.sin(u * 8 + ph), z); n = unit(gaussian_filter1d(n, 4, axis=0, mode="nearest")); pc.ribbon(gaussian_filter1d(q, 1.5, axis=0, mode="nearest") + n * (0.006 + 0.007 * sstep(1.05, 1.08, z))[:, None], n, w, 0.0034, 0.0034, "xcord", "tlbits", seg=5, taper=[1, 1, 1, 1, 1, 1, 1.2, 0.8], tag="cord")
    # wire loop behind on her left
    p, o, w = wl; z = 1.052 - 0.021; q, n, _ = J.pol(np.full(5, 146.0), np.linspace(1.02, 0.93, 5)); p = np.array([p[0], p[1], z]) + o * max(0, max((x - p) @ o for x in q) + 0.006); s = np.cross(UP, o); a = np.linspace(0, 1, 30); wd = 0.0135 * np.sin(np.pi * a ** 1.0) * np.where(a < 0.5, 1, 1); pt = np.concatenate([np.array([p + UP * (-0.105 * x) + s * (0.0135 * np.sin(np.pi * x ** 1.6)) for x in a]), np.array([p + UP * (-0.105 * x) - s * (0.0135 * np.sin(np.pi * x ** 1.6)) for x in a[::-1]])[1:-1]]); pc.ribbon(pt, o, w, 0.0030, 0.0030, "xsteel", "tlbits", seg=5, closed=True, tag="wire"); cyl(pc, p + UP * -0.012, UP, [(-0.008, 0.001), (-0.008, 0.0045), (0.008, 0.0040), (0.008, 0.001)], w, "xsteel", seg=10)


# ================================================================ HEAD
def head():
    pc = Piece("f_head_tailor"); hw = bone(Head=1.0); nu = 96 if not FAST else 60; th = -180 + 360 * np.arange(nu) / nu; side = np.abs(np.sin(np.radians(th)))
    c = hat(pc, z=1.817, crown=0.134, brim=lambda t: 0.050 + 0.004 * np.abs(np.cos(np.radians(t))), taper=0.985, flat=1.0, droop=0.10 , curl=0.003 + 0.030 * side ** 2.5, clear=0.0030, wave=0.0008, thick=0.0048, mat="tlred", band_row=None, ringed=False)
    P = c.P; H = Surf(P.reshape(-1, 3), grid_tris(P.shape[0], nu, True), np.broadcast_to(hw, (P.shape[0] * nu, NB)))

    def on(t, z, lift=0.0):
        t, z = np.broadcast_arrays(np.asarray(t, float), np.asarray(z, float)); d = np.stack([np.sin(t * D2R), -np.cos(t * D2R), 0 * t], -1); q, n, _ = H.cast(np.stack([0 * t, 0 * t + HEAD_Y, z], -1) + d * 0.145, -d, guess=0.04); return q + n * lift, n
    rib = lambda q, n, w_, h_, row, **k: pc.ribbon(q, n, hw, w_, h_, row, "tlbits", **k)
    P0 = P[0]; n0 = c.N[0]; rib(P0 + unit(P[0] - P[1]) * 0.0004 - n0 * 0.0024, n0, 0.0068, 0.0076, "edge", closed=True, tag="brimedge"); T = np.linspace(-180, 180, 72, endpoint=False)
    zb = 1.842; q, n = on(T, 0 * T + zb, 0.0012); n = unit(n * [1, 1, 0.0]); rib(q, n, 0.0290, 0.0046, "hband", closed=True, flat=True, tag="hatband")
    q, n = on(T, 0 * T + zb + 0.0165, 0.0010); rib(q, n, 0.0040, 0.0040, "edge", closed=True, tag="bandedge")
    q, n = on(T, 0 * T + 1.9395, 0.0004); rib(q, n, 0.0060, 0.0036, "edge", closed=True, tag="crownseam")
    z = np.linspace(1.860, 1.938, 12); q, n = on(180 + 0 * z, z, 0.0004); rib(q, n, 0.0045, 0.0030, "edge", tag="backseam")
    for s in (-1, 1):
        q, n = on(180 + 3.4 * s + 0 * z, z, 0.0004); stitches(pc, q, n, np.broadcast_to(hw, (12, NB)), 0.0115, 0.0065, 0.0018)
    # laced seam up the front
    q, n = on(0 * z, z, 0.0004); rib(q, n, 0.0040, 0.0020, "edgeb", tag="slit"); zz = np.linspace(1.868, 1.930, 4)
    for s in (-1, 1):
        q, n = on(8.0 * s + 0 * z, z, 0.0010); rib(q, n, 0.0170, 0.0036, "strap", flat=True, tag="lacestrip"); q, n = on(8.5 * s + 0 * zz, zz, 0.0034)
        for a, b in zip(q, n):
            pc.torus(a, b, 0.0032, 0.0011, hw, seg=12, ring=5, tag="eyelet")
    for i in range(3):
        for s in (-1, 1):
            u = np.linspace(-1, 1, 9); q, n = on(8.5 * u * s, zz[i] + (zz[i + 1] - zz[i]) * (u + 1) / 2, 0.0046 + (0.0012 if s > 0 else 0)); rib(q, n, 0.0034, 0.0032, "xcord", seg=6, tag="lace")
    q, n = on(np.linspace(-8.5, 8.5, 9), 0 * np.linspace(0, 1, 9) + zz[0], 0.0044); rib(q, n, 0.0034, 0.0032, "xcord", seg=6, tag="lace")
    q, n = on([0.0, 3.0, -3.0], [zb] * 3, 0.0044); buckle(pc, q[0], n[0], q[1] - q[2], hw, 0.0270)
    for t in (-13, -20, 13):
        q, n = on([t], [zb], 0.0036); pc.torus(q[0], n[0], 0.0026, 0.0010, hw, seg=10, ring=4, tag="eyelet")
    # small wire scrolls beside the band, brass gear on her left
    for s, t0 in ((-1, -36), (1, 26)):
        for k, (dt, zc, r) in enumerate(((0, 1.866, 0.0115), (-6, 1.845, 0.0095))):
            a = np.linspace(0, 2.4 * np.pi, 26); rr = r * np.linspace(1, 0.25, 26); q, n = on(t0 + s * dt + np.degrees(rr * np.cos(a) / 0.10), zc + rr * np.sin(a), 0.0055); rib(q, unit(gaussian_filter1d(n, 3, axis=0)), 0.0030, 0.0028, "strap", seg=5, tag="scroll")
    q, n = on([38.0], [1.846], 0.0085); g, o = q[0], unit(n[0] * [1, 1, 0]); s = np.cross(UP, o); pc.torus(g, o, 0.0150, 0.0027, hw, seg=24, ring=6, tag="gear"); pc.torus(g + o * 0.001, o, 0.0042, 0.0021, hw, seg=14, ring=6, tag="hub")
    for i in range(12):
        a = i / 12 * 2 * np.pi; d = s * np.cos(a) + UP * np.sin(a); pc.ribbon(np.array([g + d * 0.0155, g + d * 0.0200]), o, hw, 0.0046, 0.0038, "plain", seg=4, tag="tooth")
        if i % 2 == 0:
            pc.ribbon(np.array([g + d * 0.003, g + d * 0.0145]), o, hw, 0.0026, 0.0024, "plain", seg=5, tag="spoke")
    # feathers: a barred brown one and a peacock's eye, tucked behind the gear
    q, n = on([55.0], [1.842], 0.006); root = q[0]; fo = unit(np.array([0.42, -0.90, 0.05]))
    def spine(p, d, L, bend, m=22):
        t = np.linspace(0, 1, m); d = unit(d); g_ = unit(np.array([1.0, 0.1, -0.2]) - (np.array([1.0, 0.1, -0.2]) @ d) * d); return t, p + d * (t * L)[:, None] + g_ * (bend * L * t ** 2)[:, None]
    t, Cn = spine(root + np.array([-0.004, -0.004, 0]), np.array([0.30, -0.05, 1.0]), 0.150, 0.10); Tg = unit(np.gradient(Cn, axis=0)); Sd = unit(np.cross(Tg, fo)); Nn = np.cross(Sd, Tg); wd = 0.0125 * np.clip((t - 0.03) / 0.15, 0.12, 1) ** 0.7 * (1 - t ** 5) + 0.0008; wd = wd * (1 - 0.10 * (np.arange(22) % 3 == 0)); u = np.linspace(-1, 1, 7); Pg = Cn[:, None] + Sd[:, None] * (u[None] * wd[:, None])[..., None] - Nn[:, None] * (0.18 * np.abs(u)[None] * wd[:, None])[..., None]; a, b, _ = ROW["barred"]; UVf = np.dstack([np.broadcast_to(t[:, None] * 0.62, (22, 7)), np.broadcast_to(a + (b - a) * (0.5 + 0.45 * u), (22, 7))]); sheet(pc, Pg, np.broadcast_to(Nn[:, None], Pg.shape), np.broadcast_to(hw, (22, 7, NB)), UVf, "tlbits", 0.0008, name="feather"); rib(Cn, Nn, 0.0022, 0.0024, "wood", seg=5, taper=[1, 0.8, 0.3], tag="quill")
    t, Cn = spine(root + np.array([0.004, 0.004, 0]), np.array([0.62, 0.05, 1.0]), 0.128, 0.16); Tg = unit(np.gradient(Cn, axis=0)); Sd = unit(np.cross(Tg, fo)); Nn = np.cross(Sd, Tg); rib(Cn, Nn, 0.0022, 0.0022, "wood", seg=5, taper=[1, 0.8, 0.4], tag="quill"); rng = np.random.default_rng(5); VV, FF, UU = [], [], []; a, b, _ = ROW["pea"]; m = 34 if not FAST else 28; at = lambda X_, x: np.array([np.interp(x, t, X_[:, i]) for i in range(3)])
    for sd in (-1, 1):
        for i in range(m):
            x = 0.10 + 0.90 * i / (m - 1); L = np.interp(x, [0.1, 0.35, 0.7, 0.9, 1.0], [0.022, 0.034, 0.038, 0.030, 0.022]) * rng.uniform(0.85, 1.12); an = np.radians(np.interp(x, [0.1, 1.0], [56, 14]) + rng.normal(0, 4)); c0, tt, ss, nn = at(Cn, x), at(Tg, x), at(Sd, x) * sd, at(Nn, x); d = ss * np.sin(an) + tt * np.cos(an); wv = np.cross(nn, d); z0 = len(VV); hh = 0.0026; uo = rng.uniform(0, 1)
            for q_, bw in ((0, 0.8), (0.4, 1.0), (0.75, 0.75), (1.0, 0.12)):
                cen = c0 + d * L * q_ + DOWN * 0.10 * L * q_ ** 2 + nn * (0.0006 * (i % 2) - 0.004 * q_ ** 2 + rng.normal(0, 0.0006)); VV += [cen - wv * hh * bw, cen + wv * hh * bw]; UU += [(uo + q_ * 0.03, a + (b - a) * 0.2), (uo + q_ * 0.03, a + (b - a) * 0.8)]
            FF += [(z0 + 2 * j, z0 + 2 * j + 1, z0 + 2 * j + 3, z0 + 2 * j + 2) for j in range(3)]
    pc.add(np.array(VV), FF, np.array(UU), "tlbits", hw, tag="peacock"); e0, et, es, en = at(Cn, 0.70), at(Tg, 0.70), at(Sd, 0.70), at(Nn, 0.70)
    for k, (ra, row) in enumerate(((0.0135, "eyeg"), (0.0095, "eyet"), (0.0058, "eyeb"))):
        A = np.linspace(0, 2 * np.pi, 18, endpoint=False); cen = e0 + en * (0.0020 + 0.0011 * k) - et * 0.0012 * k; R_ = cen + (es * np.cos(A)[:, None] * 0.78 + et * np.sin(A)[:, None]) * ra; VV = np.vstack([cen[None] + en * 0.0008, R_, R_ - en * 0.0022]); y0, y1, _ = ROW[row]; UU = np.column_stack([VV @ es * 2 + 0.3, np.full(len(VV), (y0 + y1) / 2)]); pc.add(VV, [(0, 1 + j, 1 + (j + 1) % 18) for j in range(18)] + [(1 + j, 19 + j, 19 + (j + 1) % 18, 1 + (j + 1) % 18) for j in range(18)], UU, "tlbits", hw, tag="eye")
    return pc


# ================================================================ HANDS
def hand(sg):
    pc = Piece("f_hands_tailor." + ("L" if sg > 0 else "R")); V, N, F, W = skin_layer(pc, "tlred", lambda V: V[:, 0] * sg > 0.645, [((0.660 * sg, 0, 0), (-sg, 0, 0))], lift=0.0031, smooth=2); G = Surf(V, F, W)
    c = limb_grid("cuff", "arm", sg, lambda a: 0.640 + 0.004 * np.cos(np.radians(a) * 2), 0.708, lambda v, a: 0.0050 + 0.0085 * (1 - v) ** 1.5 + 0.0010 * np.sin(np.radians(a) * 4) * (1 - v), "tlred", nv=16, nu=48); n = outward(c); c.N = n; sheet(pc, c.P, n, c.W, c.UV, "tlred", 0.0030, wrap=True, name="cuff")
    for i, r in ((0, 0.0048), (-1, 0.0044)):
        pc.ribbon(c.P[i] - n[i] * 0.0014, n[i], c.W[i], r, r, "edge", "tlbits", seg=6, closed=True, tag="cuffedge")
    k = 1; stitches(pc, *[np.vstack([x[k], x[k, :1]]) for x in (c.P, n, c.W)], 0.012, 0.007, 0.0018); stitches(pc, *[np.vstack([x[-2], x[-2, :1]]) for x in (c.P, n, c.W)], 0.012, 0.007, 0.0018)
    for y0, y1 in ((-0.078, -0.092), (-0.060, -0.066), (-0.044, -0.042)):
        x = np.linspace(0.716, 0.795, 14); q, n, w = G.cast(np.stack([x * sg, np.linspace(y0, y1, 14), 0 * x + 1.62], -1), [0, 0, -1.0], guess=0.1); pc.ribbon(gaussian_filter1d(q, 1, axis=0, mode="nearest") + n * 0.0002, n, w, 0.0032, 0.0022, "edge", "tlbits", seg=5, taper=[0.4, 1, 1, 0.4], tag="ridge")
    return pc


# ================================================================ FEET
def foot(sg):
    pc = Piece("f_feet_tailor." + ("L" if sg > 0 else "R")); keepb = SH.add_boxed; SH.add_boxed = lambda p, V, F, m, W, tag="": None if tag == "boot" else keepb(p, V, F, m, W, tag); top = 0.236; ax = lambda y: np.interp(y, [-0.24, -0.10, 0.02], [0.190, 0.176, 0.158]) * sg

    def crease(V, N):
        z, y = V[:, 2], V[:, 1]; up = np.clip(N[:, 2], 0, 1); return 0.0042 * sstep(0.15, 0.236, z) + 0.0045 * sstep(-0.18, -0.235, y) * sstep(0.0, 0.05, z) + 0.0007 * up * np.sin(y * 330) * sstep(-0.185, -0.165, y) * sstep(-0.105, -0.125, y) + 0.0016 * sstep(0.09, 0.12, z) * sstep(0.21, 0.17, z) * np.sin(z * 230 + 1.5 * np.sin(np.arctan2(V[:, 0] - 0.156 * sg, V[:, 1] + 0.035)))
    n0 = len(pc.v); V, N, F = boot(pc, sg, top, "tlboot", "tlred", 0.0072, 0.016, crease); SH.add_boxed = keepb
    for i in range(n0, len(pc.v)):                                  # sole a little deeper, with a proud heel
        X = pc.v[i].copy(); lowp = X[:, 2] < 0.006; X[lowp, 2] -= 0.005; hl = X[:, 1] > -0.045; c = np.array([0.157 * sg, -0.02]); e = X[:, :2] - c; X[hl, :2] += unit(e[hl]) * 0.0028; X[hl & (X[:, 2] > 0.006), 2] += 0.005; pc.v[i] = X
    W = body.weights(V); F = tris(F); V[:, 2] = np.maximum(V[:, 2], 0.0); cz = lambda V: np.where(V[:, 1] < -0.055, np.maximum(np.abs(V[:, 0] - 0.150 * sg) - np.interp(V[:, 2], [0.150, 0.165, 0.236], [-0.02, 0.0, 0.026]), 0.16 - V[:, 2]), 1.0)
    b = carve(V, F, [cz], N, W); shell(pc, b[0], b[1], unit(b[2]), b[3], None, "tlboot", 0.0028, edge="edge", edge_w=0.0046, tag="boot", inner=lambda c: c[2] > 0.14); G = Surf(V, F, W); fc = lambda z0, be, dx: (np.stack([0.153 * sg + dx, 0 * z0 - 0.030, z0], -1), np.stack([0 * z0, -np.cos(be * D2R), np.sin(be * D2R)], -1))
    # tongue behind the opening
    v, u = np.meshgrid(np.linspace(0, 1, 9), np.linspace(-1, 1, 9), indexing="ij"); z = 0.140 + 0.106 * v - 0.012 * v * u ** 2; d = np.stack([np.sin(u * 0.62), -np.cos(u * 0.62), 0 * u], -1); C = np.stack([0 * z + 0.153 * sg, 0 * z - 0.034, z], -1); q, n, w = Surf(body.V, body.T, body.W).cast(C + d * 0.12, -d, guess=0.07); q = q + d * (0.0066 + 0.004 * v[..., None]); sheet(pc, q, d, w, metre_uv(q, "tlboot"), "tlboot", 0.0024, name="tongue")
    # laces over the instep: s 0 low .. 1 up the shaft
    s = np.linspace(0, 1, 6); inst = lambda s, dx, lf: (lambda o, d: (lambda r: (r[0] + r[1] * lf, r[1], r[2]))(G.cast(o + d * 0.30, -d, guess=0.24)))(*fc(np.interp(s, [0, 0.5, 1], [0.020, 0.075, 0.152]), np.interp(s, [0, 0.5, 1], [36, 24, 4]), dx)); hw_ = lambda s: np.interp(s, [0, 1], [0.0145, 0.0165])
    for k in (-1, 1):
        u = np.linspace(-0.04, 1.0, 16); q, n, w = inst(u, k * (hw_(u) + 0.0062), 0.0002); pc.ribbon(q, n, w, 0.0036, 0.0026, "edge", "tlbits", seg=5, tag="facing"); q, n, w = inst(s, k * hw_(s), 0.0006)
        for a, b_, c in zip(q, n, w):
            pc.torus(a, b_, 0.0030, 0.0011, c, seg=10, ring=4, tag="eyelet")
    for i in range(5):
        for k in (-1, 1):
            u = np.linspace(-1, 1, 9); ss = s[i] + (s[i + 1] - s[i]) * (u + 1) / 2; q, n, w = inst(ss, u * k * hw_(ss), 0.0030 + (0.0016 if k > 0 else 0)); pc.ribbon(q, n, w, 0.0042, 0.0040, "xcord", "tlbits", seg=6, tag="lace")
    u = np.linspace(-1, 1, 9); q, n, w = inst(0 * u, u * hw_(0), 0.0030); pc.ribbon(q, n, w, 0.0042, 0.0040, "xcord", "tlbits", seg=6, tag="lace")
    # cord wound round the shaft, its ends hanging outside
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False); d = np.stack([np.sin(a) * sg, -np.cos(a), 0 * a], -1); rg = np.random.default_rng(3)
    for k, (z0, tl) in enumerate(((0.176, 0.005), (0.183, -0.004), (0.190, 0.003))):
        z = z0 + tl * np.sin(a + k); C = np.stack([0 * a + 0.154 * sg, 0 * a - 0.030, z], -1); q, n, w = G.cast(C + d * 0.075, -d, guess=0.02); r = np.linalg.norm((q - C)[:, :2], axis=1); r = np.maximum(r, gaussian_filter1d(r, 2, mode="wrap")); w = gaussian_filter1d(w, 2, axis=0, mode="wrap"); pc.ribbon(C + d * (r + 0.0020)[:, None], d, w, 0.0050, 0.0048, "xcord", "tlbits", seg=6, closed=True, tag="wound")
    d0 = unit(np.array([0.62 * sg, -0.78, 0])); C = np.array([0.154 * sg, -0.030, 0.183]); q, n, w = G.cast((C + d0 * 0.09)[None], -d0[None], guess=0.04); p, w0 = q[0] + d0 * 0.0065, w[0]; pc.bead(p, np.cross(UP, d0), 0.0050, 0.0062, w0, "cord", seg=8, tag="knot"); sd = np.cross(UP, d0)
    for k, (dx, ln) in enumerate(((0.012, 0.050), (-0.010, 0.042))):
        t = np.linspace(0, 1, 10); g = p + sd * (dx * np.sin(t * 2.2))[:, None] + DOWN * (ln * t - 0.007 * np.sin(np.pi * t))[:, None] + d0 * (0.004 + 0.010 * t)[:, None]; o_, dd = g + d0 * 0.05, -d0; q, n, _ = G.cast(o_, dd, guess=0.05); g = np.where(((g - q) @ d0)[:, None] < 0.003, q + d0 * 0.003, g); pc.ribbon(g, d0, w0, 0.0042, 0.0042, "xcord", "tlbits", seg=6, taper=[1, 1, 1, 1, 1.25, 0.9], tag="end")
        t = np.linspace(0, np.pi * 2, 14); lp = p + sd * (np.sign(dx) * 0.011 * (1 - np.cos(t)))[:, None] + UP * (0.0055 * np.sin(t))[:, None] + d0 * 0.002; pc.ribbon(lp, d0, w0, 0.0036, 0.0036, "xcord", "tlbits", seg=5, tag="bow")
    # toe cap, quarter seam, welt
    def arc(y, sh, lf=0.0006, m=26, span=84):
        u = np.radians(np.linspace(-span, span, m)); d = np.stack([np.sin(u), 0 * u, np.cos(u)], -1); C = np.stack([ax(np.full(m, y)), y + sh * np.cos(u) ** 2, 0 * u + 0.012], -1); q, n, w = G.cast(C + d * 0.13, -d, guess=0.08); return q + n * lf, n, w
    q, n, w = arc(-0.180, -0.004); pc.ribbon(q, n, w, 0.0046, 0.0034, "edge", "tlbits", seg=6, tag="toecap"); stitches(pc, *arc(-0.1855, -0.004, 0.0002), 0.010, 0.006, 0.0017); stitches(pc, *arc(-0.1735, -0.004, 0.0002), 0.010, 0.006, 0.0017)
    q, n, w = arc(-0.105, -0.030, 0.0005, 30, 86); m = np.abs(np.linspace(-1, 1, 30)) > 0.26
    for k in (slice(0, 11), slice(19, 30)):
        pc.ribbon(q[k], n[k], w[k], 0.0044, 0.0032, "edge", "tlbits", seg=6, tag="quarter"); stitches(pc, q[k] + np.array([0, 0.006, 0]), n[k], w[k], 0.010, 0.006, 0.0016)
    z = np.linspace(0.03, 0.228, 14); q, n, w = G.cast(np.stack([0 * z + 0.156 * sg, 0 * z + 0.15, z], -1), [0, -1.0, 0], guess=0.13); pc.ribbon(q + n * 0.0003, n, w, 0.0055, 0.0030, "edge", "tlbits", seg=6, tag="backseam")
    return pc


run("tailor", [("chest", chest), ("legs", legs), ("waist", waist), ("head", head), ("hands", hand), ("feet", foot)], ["trim", "linen", "tlvest", "tlapron", "tltrou", "tlred", "tlblk", "tlboot", "tlbits"])
