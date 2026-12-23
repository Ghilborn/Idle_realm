"""Male farmer outfit (Male Farmer.png, reusing female farmer.py assets & matching its 5 equipment slots):
frayed wide-brim straw hat with leather hatband, wheat sprigs & chin cord (head),
slate-blue homespun peasant shirt with rolled sleeves + weathered brown canvas dungarees/overalls (chest — shirt & dungarees are one piece, matching female farmer),
leather & rope belt with canvas seed sack, leather pouch & wooden/leather canteen (waist),
worn brown leather work gloves (hands), laced turned-down brown leather work boots (feet).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/farmer_m.py -- --fast
"""
import os
import sys

os.environ["OUTFIT_SEX"] = "m"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import shapes
from gear import *
from shapes import _bm, _out, _smooth

shapes.TILE.update({"canvas": 0.5, "shirt": 0.5, "sackcloth": 0.4, "boot": 0.5, "glove": 0.5, "belt": 0.5, "seam": 4.0})
OUT = "farmer"
name = lambda s, sg=None: f"{SX}_{s}_{OUT}" + ("" if sg is None else ".L" if sg > 0 else ".R")
ab = lambda t: np.abs(((np.asarray(t, float) + 180) % 360) - 180)


# ================================================================ tools (reused from female farmer.py)
def clip(V, F, s):
    s = np.where(np.abs(s) < 0.0006, 0.0, s)
    nv, key, out = [v for v in V], {}, []

    def cross(a, b):
        k = (min(a, b), max(a, b))
        if k not in key:
            t = s[k[0]] / (s[k[0]] - s[k[1]])
            key[k] = len(nv)
            nv.append(V[k[0]] * (1 - t) + V[k[1]] * t)
        return key[k]

    for f in F:
        g = []
        for a, b in zip(f, list(f[1:]) + [f[0]]):
            if s[a] >= 0:
                g.append(a)
            if (s[a] > 0 > s[b]) or (s[a] < 0 < s[b]):
                g.append(cross(a, b))
        if len(g) >= 3 and max(s[i] if i < len(s) else 0 for i in g) > 0:
            out.append(g)
    nv = np.array(nv)
    u = np.unique(np.concatenate(out))
    ix = np.full(len(nv), -1)
    ix[u] = np.arange(len(u))
    return nv[u], [[int(ix[i]) for i in f] for f in out]


def layer(pc, mat, keep, fields, lift, smooth=4, shape=None, uv=None, period=0.55, tag="layer", least=None):
    import bmesh
    m = keep(body.V)
    T = body.T[m[body.T].all(1)]
    used = np.unique(T)
    ix = np.full(len(body.V), -1)
    ix[used] = np.arange(len(used))
    bm = _bm(body.V[used], ix[T])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    V, _n, F = _out(bm)
    bm.free()
    for f in fields:
        V, F = clip(V, F, f(V))
    bm = _bm(V, F)
    base = V
    _smooth(bm, smooth)
    V, N, F = _out(bm)
    bm.free()
    W = body.weights(base)
    V = V + N * lift if shape is None else shape(V, N)
    d, n, _q = B.signed(body.bvh, V)
    V = V + n * np.clip((least(V) if callable(least) else least or 0.6 * lift) - d, 0, 0.025)[:, None]
    bm = _bm(V, F)
    V, N, F = _out(bm)
    bm.free()
    if uv is None:
        add_boxed(pc, V, F, mat, W, tag)
    else:
        add_round(pc, V, F, mat, W, uv, period, tag)
    return V, N, F, W


def edge_strip(pc, V, N, F, W, pick, width, row, lift=0.0012, step=0.007):
    for L in loops(F):
        if len(L) > 12 and pick(V[L]):
            cen = {}
            for f in F:
                for i in f:
                    cen.setdefault(i, []).append(V[list(f)].mean(0))
            ins = np.array([np.mean(cen[i], 0) - V[i] for i in L])
            s = lambda x, k: np.column_stack([gaussian_filter1d(x[:, j], k, mode="wrap") for j in range(x.shape[1])])
            P, n, ins, w = s(V[L], 1.0), unit(s(N[L], 2.0)), unit(s(ins, 2.0)), W[L]
            q = P + ins * width * 0.42 + n * lift
            c = lambda x: np.vstack([x, x[:1]])
            m = max(20, int(np.linalg.norm(np.diff(c(q), axis=0), axis=1).sum() / step))
            q, n, w = resample(c(q), m, c(n), c(w))
            pc.ribbon(q[:-1], unit(n[:-1]), w[:-1], width, 0.0026, row, mat="seam", flat=True, closed=True, tag="edge")


class Surf:
    def __init__(self, V, N, F, W):
        self.V, self.N, self.F, self.W = V, N, F, W
        self.b = BVHTree.FromPolygons(V.tolist(), [tuple(int(i) for i in f) for f in F])

    def hit(self, o, d, far=0.6):
        h = self.b.ray_cast(Vector(o), Vector(d), far)
        if h[0] is None:
            return None
        p = np.array(h[0])
        f = list(self.F[h[2]])
        k = 1 / np.maximum(np.linalg.norm(self.V[f] - p, axis=1), 1e-5)
        k /= k.sum()
        n = unit(k @ self.N[f])
        return p, n if n @ np.asarray(d) < 0 else -n, k @ self.W[f]

    def many(self, pts, view):
        r = [self.hit(*view(a, b)) for a, b in pts]
        g = [i for i, x in enumerate(r) if x is not None]
        if not g:
            raise ValueError("nothing hit")
        X = [np.array([r[i][k] for i in g]) for k in range(3)]
        q = np.arange(len(r))
        return [np.column_stack([np.interp(q, g, x[:, j]) for j in range(x.shape[1])]) for x in X]


def hipv(th, z):
    d = radial(np.array([th]))[0]
    return pol(np.array([th]), np.array([z]), np.array([0.48]))[0], -d


def legv(sg):
    zz, xx, yy = [0.097, 0.54, 1.08], [0.156, 0.130, 0.112], [-0.035, -0.050, -0.068]

    def f(ph, z):
        a = np.radians(ph)
        d = np.array([sg * np.sin(a), -np.cos(a), 0])
        return np.array([sg * np.interp(z, zz, xx), np.interp(z, zz, yy), z]) + d * (0.30 if np.sin(a) > -0.2 or abs(np.cos(a)) > 0.55 else 0.10), -d

    return f


def line(pc, S, view, pts, width=0.010, row="b_vine", mat="seam", lift=0.0012, step=0.009, height=0.0024, sm=1.0, flat=True, **kw):
    p = np.asarray(pts, float)
    L = np.concatenate([[0], np.cumsum(np.hypot((p[1:, 0] - p[:-1, 0]) * 0.0025, p[1:, 1] - p[:-1, 1]))])
    n = max(4, int(L[-1] / step))
    s = np.linspace(0, L[-1], n)
    q, o, w = S.many(np.column_stack([np.interp(s, L, p[:, 0]), np.interp(s, L, p[:, 1])]), view)
    q = np.column_stack([gaussian_filter1d(q[:, j], sm, mode="nearest") for j in range(3)])
    pc.ribbon(q + unit(o) * lift, o, w, width, height, row, mat=mat, flat=flat, tag="line", **kw)
    return q, o, w


def patch(pc, S, view, f, mat, nv=14, nu=12, lift=0.0038, thick=0.0026, rows=("hem", "top", "e0", "e1"), w=0.008, row="b_vine", rigid=False):
    if not FAST:
        nv, nu = nv * 3 // 2, nu * 3 // 2
    vv, uu = np.meshgrid(np.linspace(0, 1, nv), np.linspace(0, 1, nu), indexing="ij")
    P, N, W = [x.reshape(nv, nu, -1) for x in S.many([f(a, b) for a, b in zip(vv.ravel(), uu.ravel())], view)]
    P = smooth_grid(P, 1)
    N = unit(smooth_grid(N, 2))
    P = P + N * lift
    W = np.broadcast_to(W.mean((0, 1)), W.shape).copy() if rigid else W
    L = lambda ax: np.concatenate([np.zeros_like(np.take(P, [0], ax)[..., 0]), np.cumsum(np.linalg.norm(np.diff(P, axis=ax), axis=2), ax)], ax)
    c = Cloth("patch", P, np.dstack([L(1) * tile(mat) + 0.13, L(0) * tile(mat) + 0.37]), mat, W)
    c.N = N
    plate(pc, c, thick)
    for r in rows:
        hem_band(pc, c, r, w, row, "seam", 0.0010, 0.0008, rows=3)
    return c


def button(pc, p, o, w, r=0.0088):
    pc.bead(p + unit(o) * 0.0015, o, r, 0.0030, w, "plain", seg=14, rows=6, tag="button")
    pc.torus(p + unit(o) * 0.0030, o, r * 0.72, 0.0013, w, seg=14, ring=5, tag="button")


# ================================================================ smoothed male trunk hull
_ts = torso_shell(0.95, 1.58)
_gz = np.arange(0.95, 1.581, 0.01)
_q = _ts(*np.meshgrid(TH, _gz))
_q_sm = gaussian_filter(np.pad(_q, ((0, 0), (12, 12)), mode="wrap"), (3.0, 4.0))[:, 12:-12]
_tr = ring_interp(np.maximum(_q_sm, _q * 0.30 + _q_sm * 0.70), _gz, TH)


def pants_uv(V):
    a = np.arctan2(V[:, 1] + 0.055, (np.abs(V[:, 0]) - 0.125) * -1)
    return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.55, V[:, 2]])


def TR(th, z):
    z = np.asarray(z, float)
    r = _tr(th, np.clip(z, 0.95, 1.58))
    hi = _tr(th, 0 * z + 1.40)
    return r + 0.35 * np.maximum(hi - r, 0) * sstep(1.14, 1.24, z) * (z < 1.40) * sstep(105, 75, ab(th))


def WR(th, z):
    z = np.asarray(z, float)
    k = sstep(1.02, 1.08, z)
    return hipR(th, np.minimum(z, 1.25)) * (1 - k) + _tr(th, np.clip(z, 0.95, 1.58)) * k


BIB = PchipInterpolator([1.06, 1.15, 1.19, 1.25, 1.33, 1.42, 1.47], [95, 95, 82, 66, 56, 48, 43])
BACK = PchipInterpolator([1.06, 1.15, 1.19, 1.25, 1.33, 1.40, 1.45], [82, 82, 68, 52, 42, 34, 31])


# ================================================================ CHEST part 1: loose canvas dungarees
def trouser_lift(V, N):
    z = V[:, 2]
    a = np.arctan2(V[:, 1] + 0.052, np.abs(V[:, 0]) - 0.130)
    s = np.sign(V[:, 0])
    e = np.interp(z, [0.30, 0.355, 0.385, 0.425, 0.48, 0.56, 0.68, 0.82, 0.94, 1.04, 1.14],
                  [0.002, 0.004, 0.015, 0.030, 0.033, 0.028, 0.030, 0.030, 0.024, 0.016, 0.008])
    f = (0.28 * np.sin(74 * z + 2.0 * np.sin(2 * a + s) + 1.1 * np.sin(3 * a)) * np.exp(-((z - 0.435) / 0.055) ** 2)
         + 0.20 * np.sin(44 * z + 2.4 * np.sin(a + 0.8 * s) + 1.7 * s) * np.exp(-((z - 0.58) / 0.12) ** 2)
         + 0.14 * np.sin(3 * a + 9 * z + s))
    inn = np.clip(-N[:, 0] * s, 0, 1)
    e = e * (1 + f) * (1 - 0.48 * inn * sstep(0.52, 0.80, z))
    room = (np.abs(V[:, 0]) - 0.005) / np.maximum(inn, 0.25) - 0.006
    return np.where(inn > 0.25, np.minimum(e, np.maximum(room, 0)), e)


def trouser_shape(V, N):
    L = np.maximum(0.0075 + trouser_lift(V, N), 0.0075 + run_extra(0.0070, 0.0050, 0.013)(V, N))
    s = np.sign(V[:, 0])
    P = V + N * L[:, None]
    P[:, 0] = s * np.maximum(P[:, 0] * s, np.minimum(0.0010, np.abs(V[:, 0])))
    th, z = angle_of(V), V[:, 2]
    k = sstep(0.96, 1.05, z)[:, None]
    return P * (1 - k) + pol(th, z, _tr(th, np.clip(z, 0.95, 1.58)) + np.interp(z, [0.96, 1.04, 1.14], [0.018, 0.015, 0.013])) * k


def sheet(nm, zb, zt, half, mid, off, mat, nv, nu):
    if FAST:
        nv, nu = nv * 2 // 3, nu * 2 // 3
    V, Q = np.meshgrid(np.linspace(0, 1, nv), np.linspace(-1, 1, nu), indexing="ij")
    Z = zb + (zt(Q) - zb) * V
    T = mid + half(Z) * Q
    P = pol(T, Z, TR(T, Z) + off)
    W = smooth_grid(drop_arms(body.weights(P.reshape(-1, 3)).reshape(nv, nu, NB), 0.7), 4)
    return Cloth(nm, P, np.dstack([Q * 0.15 * tile(mat) + 0.5, Z * tile(mat)]), mat, W)


def column(pc, c, u, v0=0.0, v1=1.0, width=0.009, lift=0.0010):
    n = outward(c)
    a, b = c.P.shape[:2]
    fv = np.linspace(v0, v1, 24) * (a - 1)
    fu = np.full(24, u * (b - 1))
    pc.ribbon(c.at(fv, fu) + unit(c.at(fv, fu, n)) * lift, c.at(fv, fu, n), c.at(fv, fu, c.W), width, 0.0022, "b_vine", mat="seam", flat=True, tag="column")


def overalls(pc):
    V, N, F, W = layer(
        pc, "canvas",
        lambda V: (V[:, 2] > 0.28) & (V[:, 2] < 1.20) & (body.arm_w < 0.02),
        [lambda V: V[:, 2] - 0.325, lambda V: 1.165 - V[:, 2]],
        0.0075, 14, trouser_shape, pants_uv, 0.55, "trousers",
        lambda V: np.interp(V[:, 2], [0.40, 0.46, 0.98, 1.04], [0.005, 0.008, 0.008, 0.011]),
    )
    S = Surf(V, N, F, W)
    LAYERS.append((V.copy(), F, W))
    edge_strip(pc, V, N, F, W, lambda P: P[:, 2].mean() < 0.48, 0.020, "b_vine2", 0.0008)

    # Bib, back panel, waistband
    bib = sheet("bib", 1.160, lambda q: 1.460 - 0.004 * q ** 2, BIB, 0.0, 0.018, "canvas", 40, 54)
    back_p = sheet("back", 1.160, lambda q: 1.435 - 0.040 * np.abs(q), BACK, 180.0, 0.019, "canvas", 34, 46)
    for c in (bib, back_p):
        plate(pc, c, 0.0030)
        for w, d in (("e0", 0.012), ("e1", 0.012), ("top", 0.022 if c is bib else 0.013)):
            hem_band(pc, c, w, d, "b_vine", "seam", 0.0010, 0.0006, rows=3)
    zv = lambda z: (z - 1.160) / (1.460 - 1.160)
    column(pc, bib, 0.5, 0.0, 0.93)
    column(pc, back_p, 0.5, 0.0, 0.36)
    ha = lambda t: 0.5 * np.degrees(np.arcsin(0.080 / 0.165)) / BIB(1.225 + 0.145 * t) * (1 - 0.22 * max(0.0, 1 - t / 0.20))
    pk = panel_on("pocket", bib, zv(1.225), zv(1.370), lambda t: 0.5 - ha(t), lambda t: 0.5 + ha(t), 0.0034, "canvas", 20, 20)
    plate(pc, pk, 0.0028)
    for w, d in (("hem", 0.008), ("e0", 0.008), ("e1", 0.008), ("top", 0.012)):
        hem_band(pc, pk, w, d, "b_vine", "seam", 0.0009, 0.0006, rows=3)
    column(pc, pk, 0.27, 0.02, 0.98, 0.007)
    column(pc, pk, 0.72, 0.02, 0.98, 0.007)
    rivets(pc, [pk.P[-2, 1], pk.P[-2, -2]], [pk.N[-2, 1], pk.N[-2, -2]], [pk.W[-2, 1], pk.W[-2, -2]], 0.0048)

    nu = 96 if FAST else 160
    T = np.arange(nu) / nu * 360 - 180
    Zr = np.linspace(1.135, 1.178, 6)
    ZZ, TT = np.meshgrid(Zr, T, indexing="ij")
    P_wb = pol(TT, ZZ, WR(TT, ZZ) + 0.021)
    wb = Cloth("waistband", P_wb, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 2, (6, nu + 1)), np.broadcast_to(Zr[:, None] * 2, (6, nu + 1))]),
               "canvas", smooth_grid(body.weights(P_wb.reshape(-1, 3)).reshape(6, nu, NB), 3, wrap=True), wrap=True)
    plate(pc, wb, 0.0030)
    for w in ("hem", "top"):
        hem_band(pc, wb, w, 0.010, "b_vine", "seam", 0.0010, 0.0006, rows=3)

    # Pockets, knee patches, outer seams, belt loops
    for s in (1, -1):
        line(pc, S, hipv, [(s * 50, 1.135), (s * 62, 1.06), (s * 80, 0.985)], 0.011)
        line(pc, S, legv(s), [(90, 0.99), (90, 0.68), (90, 0.34)], 0.010)
        line(pc, S, hipv, [(180 - s * 2, 1.065), (180 - s * 45, 1.092), (180 - s * 80, 1.115)], 0.010)
        c_bp = patch(pc, S, hipv, lambda v, u, s=s: (180 - s * (17 + 40 * u), (0.935 - 0.016 * (1 - abs(2 * u - 1))) * (1 - v) + (1.055 + 0.006 * u) * v), "canvas", 14, 12)
        n = outward(c_bp)
        a_bp = c_bp.P.shape[0]
        pc.ribbon(c_bp.P[a_bp // 2] + n[a_bp // 2] * 0.0012, n[a_bp // 2], c_bp.W[a_bp // 2], 0.007, 0.0018, "b_vine", mat="seam", flat=True)
        patch(pc, S, legv(s), lambda v, u: (-36 + 76 * u, 0.455 + 0.165 * v), "canvas", 20, 14, 0.0042, w=0.009)
    line(pc, S, hipv, [(0, 1.135), (0, 1.03), (0, 0.96)], 0.009)
    line(pc, S, hipv, [(180, 1.135), (180, 1.05), (180, 0.96)], 0.010)
    for t in (-34, 34, 180, -128, 128):
        z = np.linspace(1.182, 1.112, 11)
        q = pol(np.full(11, float(t)), z, WR(np.full(11, float(t)), z) + 0.023 + 0.0065 * np.sin(np.pi * np.linspace(0, 1, 11)) ** 0.6)
        pc.ribbon(q, radial(np.full(11, float(t))), body.weights(q), 0.014, 0.0030, "b_vine2", mat="seam", flat=True, tag="belt loop")

    # Shoulder straps with buckles & brass buttons
    v0, v1, ar = ROW["b_vine2"]
    bo = outward(bib)
    for s in (1, -1):
        c = shoulder_band("strap", s, (0.100, 0.108, 0.036), 0.044, 1.495, 1.385, 0.022, "seam")
        a, b = c.P.shape[:2]
        k = b // 2
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c.P[:, k], axis=0), axis=1))])
        c.UV = np.dstack([np.broadcast_to(L[:, None] / (0.044 / ar), (a, b)), np.broadcast_to(np.linspace(v0, v1, b), (a, b))])
        plate(pc, c, 0.0032)
        n = outward(c)
        i = int(np.searchsorted(L, 0.040))
        ax = unit(c.P[i, -1] - c.P[i, 0])
        tn = unit(c.P[min(i + 1, a - 1), k] - c.P[max(i - 1, 0), k])
        o = unit(n[i, k])
        f = lambda x, y: c.P[i, k] + o * 0.0032 + ax * x + tn * y
        pc.ribbon(np.array([f(x, y) for x, y in ((-0.026, -0.008), (-0.022, -0.012), (0, -0.012), (0.022, -0.012), (0.026, -0.008), (0.026, 0.008), (0.022, 0.012), (0, 0.012), (-0.022, 0.012), (-0.026, 0.008))]), o, c.W[i, k], 0.0036, 0.0036, "plain", seg=6, closed=True, tag="slider")
        j = int(np.argmin(np.abs(bib.P[-3, :, 0] - s * 0.098)))
        p_bt = bib.P[-3, j] + bo[-3, j] * 0.001
        w_bt = bib.W[-3, j]
        button(pc, p_bt, bo[-3, j], w_bt, 0.0105)


# ================================================================ CHEST part 2: loose slate-blue peasant shirt + rolled sleeves
def shirt_shape(V, N):
    th, z, x = angle_of(V), V[:, 2], np.abs(V[:, 0])
    a = ab(th)
    r = np.radians(th)
    k = sstep(1.545, 1.475, z) * sstep(0.195, 0.160, x)
    side = sstep(BIB(np.clip(z, 1.06, 1.47)) - 4, BIB(np.clip(z, 1.06, 1.47)) + 16, a) * sstep(180 - BACK(np.clip(z, 1.06, 1.45)) + 4, 180 - BACK(np.clip(z, 1.06, 1.45)) - 14, a)
    bl = 0.018 * side * sstep(1.16, 1.21, z) * sstep(1.38, 1.25, z)
    f = (0.0040 * np.sin(15 * r + 8 * np.sin(3.0 * z)) + 0.0022 * np.sin(25 * r - 18 * z)) * side * sstep(1.18, 1.24, z) * sstep(1.46, 1.35, z)
    rr = TR(th, z) + 0.0125 + bl + f
    return (V + N * 0.0125) * (1 - k)[:, None] + pol(th, z, rr) * k[:, None]


def sleeve_shape(V, N):
    x = np.abs(V[:, 0])
    a = np.arctan2(-(V[:, 1] + 0.025), V[:, 2] - 1.50)
    s = np.sign(V[:, 0])
    under = 0.5 - 0.5 * np.cos(a)
    e = np.interp(x, [0.18, 0.23, 0.29, 0.36, 0.43, 0.47, 0.51, 0.55], [0.006, 0.010, 0.018, 0.024, 0.028, 0.026, 0.018, 0.014]) * (1 - 0.40 * under * sstep(0.34, 0.22, x)) * (1 + 0.35 * under * sstep(0.30, 0.40, x))
    f = 0.24 * np.sin(48 * x + 2.2 * np.sin(a + 0.6 * s) + s) * sstep(0.26, 0.38, x) + 0.18 * np.sin(3 * a + 22 * x + 2 * s)
    return V + N * (0.014 + np.maximum(e * (1 + f), 0))[:, None]


def chest():
    pc = Piece(name("chest"))
    NY = float(np.mean(body.V[np.abs(body.V[:, 2] - 1.60) < 0.01, 1]))
    smax = lambda a, b: 0.5 * (a + b + np.sqrt((a - b) ** 2 + 0.022 ** 2)) - 0.006

    def neck(V):
        rho = np.hypot(V[:, 0], V[:, 1] - NY)
        a = np.degrees(np.arctan2(np.abs(V[:, 0]), -(V[:, 1] - NY)))
        return smax(rho - np.interp(a, [0, 45, 90, 135, 180], [0.106, 0.104, 0.090, 0.092, 0.092]),
                    np.interp(a, [0, 60, 100, 180], [1.475, 1.495, 1.545, 1.570]) - V[:, 2])

    slit = lambda V: np.where((V[:, 1] < NY - 0.03) & (V[:, 2] > 1.445), np.abs(V[:, 0]) - 0.032 * (V[:, 2] - 1.445) / 0.068, np.abs(V[:, 0]) + 0.001)

    def seen(V):
        z, a = V[:, 2], ab(angle_of(V))
        q = np.clip(z, 1.06, 1.45)
        m = 0.0024
        f = np.minimum((BIB(q) - 13 - a) * m, 1.430 - z)
        b = np.minimum((BACK(q) - 11 - (180 - a)) * m, 1.380 - z)
        return -np.maximum(f, b)

    V, N, F, W = layer(
        pc, "shirt",
        lambda V: (V[:, 2] > 1.02) & (V[:, 2] < 1.64) & (np.abs(V[:, 0]) < 0.25) & (body.mask(["Head"]) < 0.5) & (body.arm_w < 1.1) & ~((V[:, 2] < 1.24) & (body.arm_w > 0.5)),
        [lambda V: V[:, 2] - 1.148, seen, lambda V: 0.215 - np.abs(V[:, 0]), neck, slit],
        0.012, 16, shirt_shape, torso_uv, 1.0, "shirt", 0.009,
    )
    LAYERS.append((V.copy(), F, W))

    for s in (1, -1):
        X = layer(
            pc, "shirt",
            lambda V, s=s: (V[:, 0] * s > 0.15) & (V[:, 0] * s < 0.56) & (V[:, 2] > 1.32) & (body.arm_w > 0.02),
            [lambda V, s=s: V[:, 0] * s - 0.182, lambda V, s=s: 0.505 - V[:, 0] * s],
            0.014, 14, sleeve_shape, arm_uv, 0.28, "sleeve", 0.013,
        )
        LAYERS.append((X[0].copy(), X[2], X[3]))
        # Rolled-up linen sleeve cuff (two thick turns at forearm, sitting cleanly outside sleeve end)
        nu = 40 if FAST else 72
        ph = np.arange(nu) / nu * 360
        pf = np.array([(0.548, 0.018), (0.556, 0.024), (0.558, 0.032), (0.552, 0.038), (0.538, 0.040), (0.524, 0.036), (0.518, 0.034), (0.512, 0.040), (0.500, 0.043), (0.486, 0.042), (0.476, 0.036), (0.474, 0.026), (0.480, 0.018)])
        L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pf, axis=0).T))])
        t = np.linspace(0, L[-1], 22 if FAST else 34)
        X_, O_ = np.interp(t, L, pf[:, 0]), np.interp(t, L, pf[:, 1])
        a = np.radians(ph)
        X_ = X_[:, None] + 0.0045 * np.sin(a + 0.7 * s) + 0.0022 * np.sin(4 * a + 60 * X_[:, None])
        O_ = O_[:, None] + 0.0022 * np.sin(5 * a + 2 + 40 * X_) + 0.0012 * np.sin(9 * a + 150 * X_)
        P_r = arm_tools(s)[2](X_, np.broadcast_to(ph, X_.shape), O_)
        W_r = smooth_grid(body.weights(P_r.reshape(-1, 3)).reshape(P_r.shape[:2] + (NB,)), 3, wrap=True)
        pc.cloth(Cloth("roll", P_r, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 0.5, (len(t), nu + 1)), np.broadcast_to((t * 2 + 0.2)[:, None], (len(t), nu + 1))]), "linen", W_r, wrap=True))

    overalls(pc)
    return pc


# ================================================================ WAIST (belt + rope + seed sack + pouch + canteen + snips, from female farmer.py)
def waist():
    pc = Piece(name("waist"))
    pc.trim = "trim2"
    ZB = PchipInterpolator([80, 180, 262, 300, 360, 410, 445, 500, 560, 612, 628],
                           [1.156, 1.159, 1.152, 1.136, 1.096, 1.064, 1.052, 1.062, 1.089, 1.122, 1.130])

    def at(s, dz=0.0, off=0.0):
        s = np.atleast_1d(np.asarray(s, float))
        z = ZB(s) + dz
        r = np.maximum.reduce([WR(s, z + d) for d in (-0.012, 0, 0.012)]) + 0.025 + 0.0050 * sstep(570, 592, s) + off
        return pol(s, z, r), radial(s), hipW(s, np.clip(z, WZ[0], WZ[-1]))

    n = 170 if FAST else 300
    q, o, w = at(np.linspace(80, 628, n))
    q = np.column_stack([gaussian_filter1d(q[:, j], 1.5, mode="nearest") for j in range(3)])
    pc.ribbon(q, o, w, 0.032, 0.0044, "b_knot2", mat="seam", flat=True, tag="belt")
    p, o, w = [x[0] for x in at(402, off=0.0025)]
    buckle(pc, p, o, at(405)[0][0] - at(399)[0][0], w, 0.033)

    # Braided hemp rope around waist (Male Farmer.png)
    T_rp = np.linspace(-180, 180, 110, endpoint=False)
    Z_rp = 1.152 - 0.006 * np.cos(np.radians(T_rp))
    r_rp = gaussian_filter1d(WR(T_rp, Z_rp) + 0.030, 2.0, mode="wrap")
    pc.ribbon(pol(T_rp, Z_rp, r_rp), radial(T_rp), hipW(T_rp, np.clip(Z_rp, WZ[0], WZ[-1])), 0.014, 0.013, "cord", mat="trim", seg=7, closed=True, tag="waist_rope")

    # Full slumped canvas seed sack on right hip (-88 deg)
    p, o, w = hip_point(-88, 1.045, 0.024, 0.35)
    s = np.cross(UP, o)
    nu = 30 if FAST else 48
    a = np.arange(nu) / nu * 2 * np.pi
    pf = np.array([(-0.012, 0.032), (-0.034, 0.050), (-0.040, 0.057), (-0.034, 0.060), (-0.018, 0.050), (-0.005, 0.0415), (0, 0.040), (0.007, 0.044), (0.030, 0.063), (0.065, 0.077), (0.105, 0.081), (0.140, 0.074), (0.160, 0.054), (0.167, 0.026), (0.168, 0.001)])
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pf, axis=0).T))])
    t = np.linspace(0, L[-1], 26 if FAST else 40)
    h, r = np.interp(t, L, pf[:, 0]), np.interp(t, L, pf[:, 1])
    h, r = gaussian_filter1d(h, 0.7, mode="nearest"), gaussian_filter1d(r, 0.7, mode="nearest")
    r[-1] = 0.0005
    H, A = np.meshgrid(h, a, indexing="ij")
    g = 1 + 0.070 * np.sin(7 * A + 1.0 + 6 * H) * sstep(0.11, 0.0, H) + 0.05 * np.sin(3 * A + 2) * sstep(0.02, 0.10, H)
    Rr = r[:, None] * g
    mouth = sstep(-0.01, -0.05, H)
    sq = 0.66
    P_sk = (p + o * (0.052 + 0.006 * sstep(0, 0.15, H))[..., None]
            + s * (np.cos(A) * Rr - 0.014 * sstep(0.02, 0.14, H))[..., None]
            + o * (np.sin(A) * Rr * sq)[..., None]
            + DOWN * (H + mouth * 0.005 * np.sin(4 * A + 0.5) + mouth * 0.010 * np.sin(A))[..., None])
    add_rings(pc, P_sk, "sackcloth", w, "sack")
    c = p + o * 0.052
    k = np.arange(28) / 28 * 2 * np.pi
    d = s * np.cos(k)[:, None] + o * np.sin(k)[:, None] * sq
    for dz in (0.0, 0.007):
        pc.ribbon(c + d * 0.0425 + DOWN * dz, d, w, 0.0068, 0.0068, "cord", closed=True, tag="tie")

    # Leather water canteen/flask on left hip (+88 deg, Male Farmer.png)
    pf_c, of_c, wf_c = hip_point(88, 1.045, 0.026, 0.30)
    fl_prof = smooth_prof([(0.0, 0.001), (0.005, 0.014), (0.026, 0.016), (0.044, 0.046), (0.088, 0.056), (0.128, 0.048), (0.146, 0.020), (0.150, 0.001)], 16)
    lathe(pc, pf_c + of_c * 0.046, DOWN, fl_prof, wf_c, "belt", seg=18, squash=0.72, out=of_c, tag="canteen")

    # Small leather pouch on right-back hip (-132 deg)
    pp, op, wp = hip_point(-132, 1.080, 0.024, 0.25)
    pouch(pc, pp, op, wp, 0.088, 0.118, 0.044, "belt", "belt")
    return pc


# ================================================================ HANDS (worn brown leather work gloves, from female farmer.py)
def hands(sg):
    pc = Piece(name("hands", sg))
    X = layer(pc, "glove", lambda V: (V[:, 0] * sg > 0.64) & (V[:, 2] > 1.32), [lambda V: V[:, 0] * sg - 0.675], 0.0040, 2, tag="glove", least=0.0034)
    g = lambda V, PH: np.interp(V, [0, 0.10, 0.55, 0.80, 1], [0.017, 0.016, 0.010, 0.006, 0.005]) + 0.0012 * np.sin(np.radians(4 * PH) + 9 * V)
    c = limb_grid("cuff", "arm", sg, lambda p: 0.630 + 0.004 * np.cos(np.radians(p)), 0.720, g, "glove", 18, 60)
    plate(pc, c, 0.0030)
    hem_band(pc, c, "hem", 0.011, "b_stitch", "seam", 0.0010, 0.0008, rows=3)
    hem_band(pc, c, "top", 0.007, "b_stitch", "seam", 0.0010, 0.0004, rows=3)
    return pc


# ================================================================ FEET (laced turned-down farm boots, from female farmer.py)
def feet(sg):
    pc = Piece(name("feet", sg))

    def crease(V, N):
        c0 = (0.0024 * np.sin(125 * V[:, 2] + 1.6 * np.sin(np.arctan2(V[:, 1] + 0.04, V[:, 0] * sg - 0.155) * 2))
              * sstep(0.095, 0.13, V[:, 2]) * sstep(0.27, 0.20, V[:, 2]))
        heel_clear = 0.0080 * sstep(0.065, 0.012, V[:, 2]) * sstep(-0.14, -0.02, V[:, 1])
        toe_clear = 0.0045 * sstep(-0.15, -0.20, V[:, 1]) * sstep(0.08, 0.025, V[:, 2])
        return c0 + heel_clear + toe_clear

    V, N, F = boot(pc, sg, 0.375, "boot", "leather2", 0.0130, 0.018, crease)
    S = Surf(V, N, F, body.weights(V))
    lv = legv(sg)

    ph = np.linspace(0, 1, 60 if FAST else 100)
    ring = leg_ring(sg)
    t = np.concatenate([[-0.16, -0.10, -0.05], np.linspace(0, 1, 12)])
    T, Q = np.meshgrid(t, ph, indexing="ij")
    gap = 2.5 + 11 * np.clip(T, 0, 1)
    PH = gap + (360 - 2 * gap) * Q
    notch = 0.014 * np.exp(-((PH - 182) / 4.5) ** 2)
    Z = np.where(T < 0, 0.380 - 0.16 * np.clip(-T - 0.04, 0, 1), 0.380 - (0.084 - notch) * np.clip(T, 0, 1))
    off = np.where(T < 0, 0.019 + 0.055 * T, 0.019 + 0.009 * np.clip(T, 0, 1) ** 0.8) + 0.0012 * np.sin(np.radians(3 * PH) + 4 * T)
    P = ring(Z, PH, off)
    W = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(P.shape[:2] + (NB,)), 3)
    c = Cloth("cuff", P, np.dstack([PH / 360 * 0.44 * 2, Z * 2]), "boot", W)
    plate(pc, c, 0.0032)

    th = dict(row="b_lozenge", lift=0.0024, height=0.0038, sm=1.2, step=0.010)
    for z0, z1, tl in ((0.186, 0.174, 0.006), (0.172, 0.186, -0.005)):
        x = np.linspace(0, 360, 25)
        line(pc, S, lv, [(92 + q, z0 + (z1 - z0) * q / 360 + tl * np.sin(np.radians(q))) for q in x], 0.0085, **th)
    line(pc, S, lv, [(92, 0.260), (55, 0.254), (10, 0.230), (-35, 0.206), (-70, 0.188)], 0.0085, **th)
    line(pc, S, lv, [(92, 0.260), (140, 0.254), (190, 0.240), (240, 0.218), (290, 0.188)], 0.0085, **th)
    return pc


# ================================================================ HEAD (frayed straw hat with leather band, wheat sprigs & chin cord)
def head():
    pc = Piece(name("head"))
    HD = bone(Head=1.0)
    TI = 4.0
    h = hat(
        pc, z=1.816, crown=0.114,
        brim=lambda t: 0.145 + 0.006 * np.sin(np.radians(2 * t + 40)),
        taper=0.86, flat=0.58, droop=0.22, curl=0.002, tilt=TI, roll=0.0,
        clear=0.015, wave=0.005, frayed=0.018, thick=0.0045,
        mat="straw", band_row="strap", band_w=0.015,
    )
    # Broken straw ends standing out all round the brim (from female farmer.py)
    e, ei, nb = h.P[0], h.P[1], h.P.shape[1]
    for i in range(140):
        f = (i + RNG.uniform(-0.3, 0.3)) / 140 * nb
        j = int(f) % nb
        q = e[j] * (1 - f % 1) + e[(j + 1) % nb] * (f % 1)
        d = unit(unit(q - ei[j]) + unit(e[(j + 1) % nb] - e[j]) * RNG.normal(0.35, 0.55) + UP * RNG.normal(0.02, 0.22))
        l = RNG.uniform(0.007, 0.019)
        pc.ribbon(np.array([q - d * 0.006, q + d * l * 0.5, q + d * l]), UP, HD, RNG.uniform(0.0030, 0.0050), 0.0018, "plain", mat="straw", seg=4, taper=[1, 0.9, 0.45], tag="fray")

    # 3 golden wheat sprigs tucked into left side of the hatband (Male Farmer.png)
    i_band = 13 if not FAST else 9
    j_wh = int(0.66 * nb) % nb
    pw = h.P[i_band, j_wh] + h.N[i_band, j_wh] * 0.010
    ow = h.N[i_band, j_wh]
    sw = unit(np.cross(UP, ow))
    for ang_w, ln_w in ((-0.25, 0.125), (0.05, 0.140), (0.32, 0.115)):
        dir_w = unit(UP * 0.85 + sw * np.sin(ang_w) + ow * 0.25)
        u_w = np.linspace(0, 1, 9)[:, None]
        q_w = pw + dir_w * (ln_w * u_w) + ow * (0.014 * u_w ** 2)
        pc.ribbon(q_w, ow, HD, 0.0085, 0.0045, "plain", mat="straw", seg=5, taper=[0.4, 0.6, 0.8, 1.0, 1.0, 0.95, 0.8, 0.5, 0.15], tag="wheat")

    # Thin leather chin cord tied beneath the chin (Male Farmer.png)
    u_c = np.linspace(-1, 1, 21)
    xs = 0.112 * u_c
    ys = -0.080 - 0.056 * (1 - u_c ** 2)
    zs = 1.602 + 0.198 * u_c ** 2
    L_c = np.column_stack([xs, ys, zs])
    pc.ribbon(L_c, np.array([0.0, -1.0, 0.0]), HD, 0.0045, 0.0038, "cord", mat="trim", seg=5, tag="chin_cord")
    return pc


run(
    "farmer",
    [("chest", chest), ("waist", waist), ("hands", hands), ("feet", feet), ("head", head)],
    ["trim", "trim2", "seam", "canvas", "shirt", "sackcloth", "linen", "boot", "glove", "belt", "leather2", "straw"],
)
