"""The farmer, female: straw hat over a tied kerchief, rust linen shirt with rolled sleeves, canvas dungarees (shirt and whole dungarees are one chest piece, no legs piece), slanting belt with sack, pouch and
sheathed snips, leather gloves, laced boots with a turned-down cuff. Own textures: farmer_tex.py. Nothing here needs the solver: every garment lies on the skin with the skin's weights."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import shapes
from gear import *
from shapes import _bm, _out, _smooth

shapes.TILE.update({"canvas": 0.5, "shirt": 0.5, "sackcloth": 0.4, "boot": 0.5, "glove": 0.5, "belt": 0.5, "seam": 4.0})
OUT = "farmer"
name = lambda s, sg=None: f"{SX}_{s}_{OUT}" + ("" if sg is None else ".L" if sg > 0 else ".R")
ab = lambda t: np.abs(((np.asarray(t, float) + 180) % 360) - 180)


# ================================================================ tools of this script
def clip(V, F, s):
    """cut a mesh along s = 0 and keep s >= 0: a clean edge along any curve"""
    s = np.where(np.abs(s) < 0.0006, 0.0, s); nv, key, out = [v for v in V], {}, []

    def cross(a, b):
        k = (min(a, b), max(a, b))
        if k not in key:
            t = s[k[0]] / (s[k[0]] - s[k[1]]); key[k] = len(nv); nv.append(V[k[0]] * (1 - t) + V[k[1]] * t)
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
    nv = np.array(nv); u = np.unique(np.concatenate(out)); ix = np.full(len(nv), -1); ix[u] = np.arange(len(u)); return nv[u], [[int(ix[i]) for i in f] for f in out]


def layer(pc, mat, keep, fields, lift, smooth=4, shape=None, uv=None, period=0.55, tag="layer", least=None):
    """like shapes.skin_layer, but cut along any curves (fields: functions that are positive where cloth stays) and with a free shape(V, N) -> V. Returns V, N, F, W"""
    import bmesh
    m = keep(body.V); T = body.T[m[body.T].all(1)]; used = np.unique(T); ix = np.full(len(body.V), -1); ix[used] = np.arange(len(used))
    bm = _bm(body.V[used], ix[T]); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); V, _n, F = _out(bm); bm.free()
    for f in fields:
        V, F = clip(V, F, f(V))
    bm = _bm(V, F); base = V; _smooth(bm, smooth); V, N, F = _out(bm); bm.free(); W = body.weights(base)
    V = V + N * lift if shape is None else shape(V, N)
    d, n, _q = B.signed(body.bvh, V); V = V + n * np.clip((least(V) if callable(least) else least or 0.6 * lift) - d, 0, 0.02)[:, None]
    bm = _bm(V, F); V, N, F = _out(bm); bm.free()
    if uv is None:
        add_boxed(pc, V, F, mat, W, tag)
    else:
        add_round(pc, V, F, mat, W, uv, period, tag)
    return V, N, F, W


def edge_strip(pc, V, N, F, W, pick, width, row, lift=0.0012, step=0.007):
    """stitched strip inside a free edge of a layer; pick(points of a loop) chooses the edge"""
    for L in loops(F):
        if len(L) > 12 and pick(V[L]):
            cen = {}
            for f in F:
                for i in f:
                    cen.setdefault(i, []).append(V[list(f)].mean(0))
            ins = np.array([np.mean(cen[i], 0) - V[i] for i in L]); s = lambda x, k: np.column_stack([gaussian_filter1d(x[:, j], k, mode="wrap") for j in range(x.shape[1])])
            P, n, ins, w = s(V[L], 1.0), unit(s(N[L], 2.0)), unit(s(ins, 2.0)), W[L]; q = P + ins * width * 0.42 + n * lift; c = lambda x: np.vstack([x, x[:1]])
            m = max(20, int(np.linalg.norm(np.diff(c(q), axis=0), axis=1).sum() / step)); q, n, w = resample(c(q), m, c(n), c(w)); pc.ribbon(q[:-1], unit(n[:-1]), w[:-1], width, 0.0026, row, mat="seam", flat=True, closed=True, tag="edge")


class Surf:
    """a finished layer to lay seams, patches and buttons on"""

    def __init__(self, V, N, F, W):
        self.V, self.N, self.F, self.W = V, N, F, W; self.b = BVHTree.FromPolygons(V.tolist(), [tuple(int(i) for i in f) for f in F])

    def hit(self, o, d, far=0.6):
        h = self.b.ray_cast(Vector(o), Vector(d), far)
        if h[0] is None:
            return None
        p = np.array(h[0]); f = list(self.F[h[2]]); k = 1 / np.maximum(np.linalg.norm(self.V[f] - p, axis=1), 1e-5); k /= k.sum(); n = unit(k @ self.N[f]); return p, n if n @ np.asarray(d) < 0 else -n, k @ self.W[f]

    def many(self, pts, view):
        """pts: list of parameter pairs; view(a, b) -> ray origin, direction. Gaps are filled from their neighbours"""
        r = [self.hit(*view(a, b)) for a, b in pts]; g = [i for i, x in enumerate(r) if x is not None]
        if not g:
            raise ValueError("nothing hit")
        X = [np.array([r[i][k] for i in g]) for k in range(3)]; q = np.arange(len(r)); return [np.column_stack([np.interp(q, g, x[:, j]) for j in range(x.shape[1])]) for x in X]


def hipv(th, z):
    d = radial(np.array([th]))[0]; return pol(np.array([th]), np.array([z]), np.array([0.45]))[0], -d


def legv(sg):
    zz, xx, yy = [0.097, 0.588, 1.10], [0.156, 0.119, 0.111], [-0.040, -0.055, -0.079]

    def f(ph, z):
        a = np.radians(ph); d = np.array([sg * np.sin(a), -np.cos(a), 0]); return np.array([sg * np.interp(z, zz, xx), np.interp(z, zz, yy), z]) + d * (0.30 if np.sin(a) > -0.2 or abs(np.cos(a)) > 0.55 else 0.10), -d
    return f


def line(pc, S, view, pts, width=0.010, row="b_vine", mat="seam", lift=0.0012, step=0.009, height=0.0024, sm=1.0, flat=True, **kw):
    """stitched line or thong over a surface through parameter points"""
    p = np.asarray(pts, float); L = np.concatenate([[0], np.cumsum(np.hypot((p[1:, 0] - p[:-1, 0]) * 0.0025, p[1:, 1] - p[:-1, 1]))]); n = max(4, int(L[-1] / step)); s = np.linspace(0, L[-1], n)
    q, o, w = S.many(np.column_stack([np.interp(s, L, p[:, 0]), np.interp(s, L, p[:, 1])]), view); q = np.column_stack([gaussian_filter1d(q[:, j], sm, mode="nearest") for j in range(3)]); pc.ribbon(q + unit(o) * lift, o, w, width, height, row, mat=mat, flat=flat, tag="line", **kw); return q, o, w


def patch(pc, S, view, f, mat, nv=14, nu=12, lift=0.0035, thick=0.0026, rows=("hem", "top", "e0", "e1"), w=0.008, row="b_vine", rigid=False):
    """patch sewn on a surface: f(v, u) -> parameters of its points, v up, u across"""
    if not FAST:
        nv, nu = nv * 3 // 2, nu * 3 // 2
    vv, uu = np.meshgrid(np.linspace(0, 1, nv), np.linspace(0, 1, nu), indexing="ij"); P, N, W = [x.reshape(nv, nu, -1) for x in S.many([f(a, b) for a, b in zip(vv.ravel(), uu.ravel())], view)]
    P = smooth_grid(P, 1); N = unit(smooth_grid(N, 2)); P = P + N * lift; W = np.broadcast_to(W.mean((0, 1)), W.shape).copy() if rigid else W
    L = lambda ax: np.concatenate([np.zeros_like(np.take(P, [0], ax)[..., 0]), np.cumsum(np.linalg.norm(np.diff(P, axis=ax), axis=2), ax)], ax)
    c = Cloth("patch", P, np.dstack([L(1) * tile(mat) + 0.13, L(0) * tile(mat) + 0.37]), mat, W); c.N = N; plate(pc, c, thick)
    for r in rows:
        hem_band(pc, c, r, w, row, "seam", 0.0010, 0.0008, rows=3)
    return c


def button(pc, p, o, w, r=0.0085):
    pc.bead(p + unit(o) * 0.0015, o, r, 0.0030, w, "plain", seg=14, rows=6, tag="button"); pc.torus(p + unit(o) * 0.0030, o, r * 0.72, 0.0013, w, seg=14, ring=5, tag="button")


# ================================================================ the shape of the trunk, shared by shirt, dungarees and belt
_ts = torso_shell(0.97, 1.58); _gz = np.arange(0.97, 1.581, 0.01); _q = _ts(*np.meshgrid(TH, _gz)); _tr = ring_interp(np.maximum(gaussian_filter1d(_q, 2.6, axis=0, mode="nearest"), _q - 0.0008), _gz, TH)


def pants_uv(V):
    """round each leg about the leg's own middle on the upright body (shapes.leg_uv turns about y 0, 6 cm behind it, which stretches the weave in front)"""
    a = np.arctan2(V[:, 1] + 0.062, (np.abs(V[:, 0]) - 0.118) * -1); return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.55, V[:, 2]])


def TR(th, z):
    """cloth lying on the trunk: hollows bridged, and falling from the bust to the waist instead of following the ribs"""
    z = np.asarray(z, float); r = _tr(th, z); hi = _tr(th, 0 * z + 1.415); return r + 0.45 * np.maximum(hi - r, 0) * sstep(1.20, 1.28, z) * (z < 1.415) * sstep(105, 75, ab(th))


def WR(th, z):
    """hips and waist, for whatever goes round them"""
    z = np.asarray(z, float); k = sstep(1.05, 1.10, z); return hipR(th, np.minimum(z, 1.25)) * (1 - k) + _tr(th, np.maximum(z, 1.03)) * k


BIB = PchipInterpolator([1.10, 1.19, 1.22, 1.27, 1.34, 1.42, 1.48], [97, 97, 84, 67, 56, 47, 42])              # half angle of the bib at height z
BACK = PchipInterpolator([1.10, 1.19, 1.22, 1.27, 1.34, 1.41, 1.46], [84, 84, 70, 52, 41, 33, 30])             # and of the back panel, from the spine


# ================================================================ chest, part 1: the dungarees
def trouser_lift(V, N):
    """straight work trousers: loose from the hip, slack over the knee, bunched above the boot, gathered to nothing below"""
    z = V[:, 2]; a = np.arctan2(V[:, 1] + 0.055, np.abs(V[:, 0]) - 0.125); s = np.sign(V[:, 0])
    e = np.interp(z, [0.33, 0.385, 0.405, 0.435, 0.48, 0.56, 0.66, 0.80, 0.92, 1.02, 1.12], [0.0005, 0.001, 0.012, 0.028, 0.031, 0.025, 0.028, 0.029, 0.023, 0.014, 0.006])
    f = 0.30 * np.sin(78 * z + 2.0 * np.sin(2 * a + s) + 1.1 * np.sin(3 * a)) * np.exp(-((z - 0.445) / 0.055) ** 2) + 0.20 * np.sin(46 * z + 2.6 * np.sin(a + 0.8 * s) + 1.7 * s) * np.exp(-((z - 0.60) / 0.12) ** 2)
    f = f + 0.14 * np.sin(3 * a + 9 * z + s) + 0.08 * np.sin(7 * a - 15 * z) + 0.15 * np.sin(30 * z + 3.0 * np.cos(a) + s) * np.exp(-((z - 0.86) / 0.09) ** 2) * (0.5 + 0.5 * np.sin(a))
    inn = np.clip(-N[:, 0] * s, 0, 1); e = e * (1 + f) * (1 - 0.45 * inn * sstep(0.55, 0.80, z)); room = (np.abs(V[:, 0]) - 0.004) / np.maximum(inn, 0.25) - 0.006
    return np.where(inn > 0.25, np.minimum(e, np.maximum(room, 0)), e)


def trouser_shape(V, N):
    L = np.maximum(0.0055 + trouser_lift(V, N), 0.0060 + run_extra(0.0060, 0.0050, 0.013)(V, N)); p0 = B.turn(B.FORWARD, np.array([[-0.0165, -0.0360, 0.9340]]))[0]; L = L + 0.0060 * np.exp(-((np.hypot(np.hypot(np.abs(V[:, 0]) + p0[0], V[:, 1] - p0[1]), V[:, 2] - p0[2]) / 0.024) ** 2));      # in the run (Run_03, frame 5) this cloth slides back over the skin high inside the thigh: a little more room
    s = np.sign(V[:, 0]); P = V + N * L[:, None]; P[:, 0] = s * np.maximum(P[:, 0] * s, np.minimum(0.0010, np.abs(V[:, 0])))      # room for the run, each leg on its own side
    th, z = angle_of(V), V[:, 2]; k = sstep(0.985, 1.07, z)[:, None]
    return P * (1 - k) + pol(th, z, _tr(th, np.maximum(z, 0.975)) + np.interp(z, [0.98, 1.05, 1.12], [0.016, 0.012, 0.0095])) * k


def sheet(nm, zb, zt, half, mid, off, mat, nv, nu):
    """bib or back panel: rows from zb to zt(q), q -1..1 across, half angle half(z) about the angle mid"""
    if FAST:
        nv, nu = nv * 2 // 3, nu * 2 // 3
    V, Q = np.meshgrid(np.linspace(0, 1, nv), np.linspace(-1, 1, nu), indexing="ij"); Z = zb + (zt(Q) - zb) * V; T = mid + half(Z) * Q; P = pol(T, Z, TR(T, Z) + off)
    W = smooth_grid(drop_arms(body.weights(P.reshape(-1, 3)).reshape(nv, nu, NB), 0.7), 4); return Cloth(nm, P, np.dstack([Q * 0.14 * tile(mat) + 0.5, Z * tile(mat)]), mat, W)


def column(pc, c, u, v0=0.0, v1=1.0, width=0.009, lift=0.0010):
    n = outward(c); a, b = c.P.shape[:2]; fv = np.linspace(v0, v1, 24) * (a - 1); fu = np.full(24, u * (b - 1)); pc.ribbon(c.at(fv, fu) + unit(c.at(fv, fu, n)) * lift, c.at(fv, fu, n), c.at(fv, fu, c.W), width, 0.0022, "b_vine", mat="seam", flat=True, tag="column")


def overalls(pc):
    # trousers
    V, N, F, W = layer(pc, "canvas", lambda V: (V[:, 2] > 0.30) & (V[:, 2] < 1.23) & (body.arm_w < 0.02), [lambda V: V[:, 2] - 0.345, lambda V: 1.195 - V[:, 2]], 0.0055, 9, trouser_shape, pants_uv, 0.55, "trousers", lambda V: np.interp(V[:, 2], [0.42, 0.48, 1.00, 1.06], [0.0033, 0.0060, 0.0060, 0.0098])); S = Surf(V, N, F, W)
    LAYERS.append((V.copy(), F, W)); edge_strip(pc, V, N, F, W, lambda P: P[:, 2].mean() < 0.5, 0.020, "b_vine2", 0.0008)
    # bib, back panel, waistband
    bib = sheet("bib", 1.190, lambda q: 1.476 - 0.004 * q ** 2, BIB, 0.0, 0.0130, "canvas", 40, 54); back = sheet("back", 1.190, lambda q: 1.448 - 0.040 * np.abs(q), BACK, 180.0, 0.0145, "canvas", 34, 46)
    for c in (bib, back):
        plate(pc, c, 0.0028); [hem_band(pc, c, w, d, "b_vine", "seam", 0.0010, 0.0006, rows=3) for w, d in (("e0", 0.012), ("e1", 0.012), ("top", 0.022 if c is bib else 0.013))]; LAYERS.append((c.P.reshape(-1, 3), [(i * c.P.shape[1] + j, i * c.P.shape[1] + j + 1, (i + 1) * c.P.shape[1] + j + 1, (i + 1) * c.P.shape[1] + j) for i in range(c.P.shape[0] - 1) for j in range(c.P.shape[1] - 1)], c.W.reshape(-1, NB)))
    zv = lambda z: (z - 1.190) / (1.476 - 1.190); column(pc, bib, 0.5, 0.0, 0.93); column(pc, back, 0.5, 0.0, 0.36)
    ha = lambda t: 0.5 * np.degrees(np.arcsin(0.072 / 0.155)) / BIB(1.250 + 0.140 * t) * (1 - 0.24 * max(0.0, 1 - t / 0.20))
    pk = panel_on("pocket", bib, zv(1.250), zv(1.390), lambda t: 0.5 - ha(t), lambda t: 0.5 + ha(t), 0.0032, "canvas", 20, 20); plate(pc, pk, 0.0026)
    for w, d in (("hem", 0.008), ("e0", 0.008), ("e1", 0.008), ("top", 0.012)):
        hem_band(pc, pk, w, d, "b_vine", "seam", 0.0009, 0.0006, rows=3)
    column(pc, pk, 0.27, 0.02, 0.98, 0.007); column(pc, pk, 0.72, 0.02, 0.98, 0.007); a, b = pk.P.shape[:2]
    lb = panel_on("label", pk, 0.52, 0.64, 0.53, 0.68, 0.0014, "sackcloth", 5, 7); plate(pc, lb, 0.0012); rivets(pc, [pk.P[-2, 1], pk.P[-2, -2]], [pk.N[-2, 1], pk.N[-2, -2]], [pk.W[-2, 1], pk.W[-2, -2]], 0.0048)
    nb, ns = back.P.shape[:2]; bs = Surf(back.P.reshape(-1, 3), outward(back).reshape(-1, 3), [(i * ns + j, i * ns + j + 1, (i + 1) * ns + j + 1, (i + 1) * ns + j) for i in range(nb - 1) for j in range(ns - 1)], back.W.reshape(-1, NB))
    for s in (1, -1):                                              # the diamond sewn into the back panel
        line(pc, bs, hipv, [(180 - s * 30, 1.375), (180 - s * 1, 1.285)], 0.009)
    nu = 96 if FAST else 160; T = np.arange(nu) / nu * 360 - 180; Zr = np.linspace(1.163, 1.206, 6); ZZ, TT = np.meshgrid(Zr, T, indexing="ij"); P = pol(TT, ZZ, WR(TT, ZZ) + 0.0165)
    wb = Cloth("waistband", P, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 2, (6, nu + 1)), np.broadcast_to(Zr[:, None] * 2, (6, nu + 1))]), "canvas", smooth_grid(body.weights(P.reshape(-1, 3)).reshape(6, nu, NB), 3, wrap=True), wrap=True); plate(pc, wb, 0.0030)
    for w in ("hem", "top"):
        hem_band(pc, wb, w, 0.010, "b_vine", "seam", 0.0010, 0.0006, rows=3)
    LAYERS.append((P.reshape(-1, 3), [(i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j) for i in range(5) for j in range(nu)], wb.W.reshape(-1, NB)))
    def on(th, z, off):
        return pol(np.array([th]), np.array([z]), WR(np.array([float(th)]), np.array([z])) + off)[0], radial(np.array([th]))[0], body.weights(pol(np.array([th]), np.array([z]), WR(np.array([float(th)]), np.array([z]))))[0]
    for s in (1, -1):
        for t, z, o in ((80, 1.185, 0.0175), (72, 1.128, 0.0105), (77, 1.083, 0.0105)):
            q, n, w = S.hit(*hipv(s * t, z)) if z < 1.16 else on(s * t, z, o); button(pc, q, n, w)
        line(pc, S, hipv, [(s * 50, 1.165), (s * 62, 1.09), (s * 80, 1.015)], 0.011)                             # hip pocket
        line(pc, S, legv(s), [(90, 1.02), (90, 0.70), (90, 0.36)], 0.010)                                        # outer seam
        line(pc, S, hipv, [(180 - s * 2, 1.090), (180 - s * 45, 1.118), (180 - s * 80, 1.140)], 0.010)           # back yoke
        # back pocket: pointed below, the double line across it
        c = patch(pc, S, hipv, lambda v, u: (180 - s * (17 + 40 * u), (0.958 - 0.016 * (1 - abs(2 * u - 1))) * (1 - v) + (1.078 + 0.006 * u) * v), "canvas", 14, 12)
        n = outward(c); a, b = c.P.shape[:2]; pc.ribbon(c.P[a // 2] + n[a // 2] * 0.0012, n[a // 2], c.W[a // 2], 0.007, 0.0018, "b_vine", mat="seam", flat=True); rivets(pc, c.P[-1, [1, -2]], n[-1, [1, -2]], c.W[-1, [1, -2]], 0.0036)
        patch(pc, S, legv(s), lambda v, u: (-36 + 76 * u, 0.470 + 0.170 * v), "canvas", 20, 14, 0.0042, w=0.009)                 # knee
    line(pc, S, hipv, [(0, 1.165), (0, 1.06), (0, 0.985)], 0.009); line(pc, S, hipv, [(180, 1.165), (180, 1.08), (180, 0.99)], 0.010); line(pc, S, hipv, [(17, 1.165), (17, 1.07), (14, 1.03), (2, 0.998)], 0.008)
    patch(pc, S, legv(-1), lambda v, u: (103 + 36 * u, 0.735 + 0.130 * v), "canvas", 14, 9)                       # rule pocket, right leg
    q, n, w = S.many([(98 + 8 * t, 0.845 - 0.055 * t) for t in np.linspace(0, 1, 9)], legv(1)); q = q + n * (0.002 + 0.020 * np.sin(np.pi * np.linspace(0, 1, 9)))[:, None]; pc.ribbon(q, n, w, 0.020, 0.0030, "b_vine2", mat="seam", flat=True, tag="hammer loop")
    for t in (-34, 34, 180, -128, 128):                            # belt loops, bowed so a belt goes under them
        z = np.linspace(1.212, 1.140, 11); q = pol(np.full(11, float(t)), z, WR(np.full(11, float(t)), z) + 0.0185 + 0.0065 * np.sin(np.pi * np.linspace(0, 1, 11)) ** 0.6); pc.ribbon(q, radial(np.full(11, float(t))), body.weights(q), 0.014, 0.0030, "b_vine2", mat="seam", flat=True, tag="belt loop")
    # shoulder straps with slider, clasp and button
    v0, v1, ar = ROW["b_vine2"]; bo = outward(bib)
    for s in (1, -1):
        c = shoulder_band("strap", s, (0.092, 0.099, 0.029), 0.041, 1.512, 1.400, 0.0155, "seam"); a, b = c.P.shape[:2]; k = b // 2; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c.P[:, k], axis=0), axis=1))]); c.UV = np.dstack([np.broadcast_to(L[:, None] / (0.041 / ar), (a, b)), np.broadcast_to(np.linspace(v0, v1, b), (a, b))]); plate(pc, c, 0.0030)
        n = outward(c); i = int(np.searchsorted(L, 0.040)); ax = unit(c.P[i, -1] - c.P[i, 0]); tn = unit(c.P[i + 1, k] - c.P[i - 1, k]); o = unit(n[i, k]); f = lambda x, y: c.P[i, k] + o * 0.0030 + ax * x + tn * y
        pc.ribbon(np.array([f(x, y) for x, y in ((-0.025, -0.008), (-0.021, -0.012), (0, -0.012), (0.021, -0.012), (0.025, -0.008), (0.025, 0.008), (0.021, 0.012), (0, 0.012), (-0.021, 0.012), (-0.025, 0.008))]), o, c.W[i, k], 0.0034, 0.0034, "plain", seg=6, closed=True, tag="slider"); pc.ribbon(np.array([f(x, 0) for x in np.linspace(-0.024, 0.024, 6)]), o, c.W[i, k], 0.0034, 0.0034, "plain", seg=6, tag="slider")
        j = int(np.argmin(np.abs(bib.P[-3, :, 0] - s * 0.090))); p = bib.P[-3, j] + bo[-3, j] * 0.001; w = bib.W[-3, j]; button(pc, p, bo[-3, j], w, 0.0100)
        e = c.P[0, k] + n[0, k] * 0.0010; dn = p - e; ax = unit(c.P[0, -1] - c.P[0, 0]); H = [(-0.021, -0.10), (-0.024, 0.10), (-0.016, 0.28), (-0.009, 0.42), (-0.0085, 0.66), (-0.012, 0.92), (-0.009, 1.18), (0, 1.28)]; H = H + [(-x, y) for x, y in H[-2::-1]]
        q = np.array([e + ax * x + dn * y for x, y in H]) + unit(n[0, k]) * 0.0042; q, = resample(q, 26); u = np.clip(((q - e) @ dn) / (dn @ dn), 0, 1)[:, None]; pc.ribbon(q, n[0, k], c.W[0, k] * (1 - u) + w * u, 0.0032, 0.0032, "plain", seg=6, tag="clasp")


# ================================================================ chest, part 2: shirt with rolled sleeves
def shirt_shape(V, N):
    th, z, x = angle_of(V), V[:, 2], np.abs(V[:, 0]); a = ab(th); r = np.radians(th); k = sstep(1.535, 1.475, z) * sstep(0.182, 0.150, x)
    side = sstep(BIB(np.clip(z, 1.10, 1.48)) - 4, BIB(np.clip(z, 1.10, 1.48)) + 16, a) * sstep(180 - BACK(np.clip(z, 1.10, 1.46)) + 4, 180 - BACK(np.clip(z, 1.10, 1.46)) - 14, a)      # what shows beside the bib
    bl = 0.017 * side * sstep(1.200, 1.238, z) * sstep(1.40, 1.27, z); f = (0.0040 * np.sin(17 * r + 8 * np.sin(3.2 * z)) + 0.0022 * np.sin(31 * r - 20 * z)) * side * sstep(1.21, 1.25, z) * sstep(1.46, 1.36, z)
    soft = 0.0016 * np.sin(9 * r + 21 * z + 1.3 * np.sign(V[:, 0])) * sstep(1.22, 1.30, z)
    rr = TR(th, z) + 0.0060 + 0.0012 * sstep(1.18, 1.24, z) + bl + f + soft; return (V + N * (0.0062 + soft)[:, None]) * (1 - k)[:, None] + pol(th, z, rr) * k[:, None]


def sleeve_shape(V, N):
    x = np.abs(V[:, 0]); a = np.arctan2(-(V[:, 1] + 0.024), V[:, 2] - 1.512); s = np.sign(V[:, 0]); under = 0.5 - 0.5 * np.cos(a)
    e = np.interp(x, [0.18, 0.21, 0.27, 0.34, 0.41, 0.455, 0.485, 0.53], [0.0005, 0.003, 0.011, 0.017, 0.022, 0.020, 0.011, 0.0025]) * (1 - 0.55 * under * sstep(0.34, 0.20, x)) * (1 + 0.25 * under * sstep(0.30, 0.40, x))
    f = 0.26 * np.sin(52 * x + 2.4 * np.sin(a + 0.6 * s) + s) * sstep(0.24, 0.36, x) + 0.20 * np.sin(3 * a + 24 * x + 2 * s) + 0.10 * np.sin(5 * a - 33 * x)
    return V + N * (0.0062 + np.maximum(e * (1 + f), 0))[:, None]


def chest():
    pc = Piece(name("chest")); NY = float(np.mean(body.V[np.abs(body.V[:, 2] - 1.62) < 0.01, 1]))

    smax = lambda a, b: 0.5 * (a + b + np.sqrt((a - b) ** 2 + 0.022 ** 2)) - 0.006

    def neck(V):
        rho = np.hypot(V[:, 0], V[:, 1] - NY); a = np.degrees(np.arctan2(np.abs(V[:, 0]), -(V[:, 1] - NY))); return smax(rho - np.interp(a, [0, 45, 90, 135, 180], [0.106, 0.103, 0.088, 0.090, 0.090]), np.interp(a, [0, 60, 100, 180], [1.49, 1.51, 1.560, 1.582]) - V[:, 2])
    slit = lambda V: np.where((V[:, 1] < NY - 0.03) & (V[:, 2] > 1.462), np.abs(V[:, 0]) - 0.030 * (V[:, 2] - 1.462) / 0.066, np.abs(V[:, 0]) + 0.001)

    def seen(V):                                                   # the shirt is left out where bib and back panel hide it: only a margin goes in under their edges
        z, a = V[:, 2], ab(angle_of(V)); q = np.clip(z, 1.10, 1.46); m = 0.0024; f = np.minimum((BIB(q) - 13 - a) * m, 1.446 - z); b = np.minimum((BACK(q) - 11 - (180 - a)) * m, 1.392 - z); return -np.maximum(f, b)
    V, N, F, W = layer(pc, "shirt", lambda V: (V[:, 2] > 1.03) & (V[:, 2] < 1.66) & (np.abs(V[:, 0]) < 0.24) & (body.mask(["Head"]) < 0.5) & (body.arm_w < 1.1) & ~((V[:, 2] < 1.25) & (body.arm_w > 0.5)), [lambda V: V[:, 2] - 1.176, seen, lambda V: 0.188 - np.abs(V[:, 0]), neck, slit], 0.0060, 4, shirt_shape, torso_uv, 1.0, "shirt", lambda V: np.interp(V[:, 2], [1.17, 1.22], [0.0045, 0.0054]))
    LAYERS.append((V.copy(), F, W)); edge_strip(pc, V, N, F, W, lambda P: P[:, 2].mean() > 1.45 and np.abs(P[:, 0].mean()) < 0.05, 0.013, "b_knot")
    for s in (1, -1):
        X = layer(pc, "shirt", lambda V: (V[:, 0] * s > 0.14) & (V[:, 0] * s < 0.58) & (body.arm_w > 0.02), [lambda V: V[:, 0] * s - 0.182, lambda V: 0.532 - V[:, 0] * s], 0.0060, 4, sleeve_shape, arm_uv, 0.28, "sleeve", 0.0058); LAYERS.append((X[0].copy(), X[2], X[3]))
        edge_strip(pc, *X, lambda P: np.abs(P[:, 0]).mean() < 0.25, 0.011, "b_knot", 0.0010)
        # the sleeve rolled up: two turns of cloth, one lying on the other
        nu = 40 if FAST else 72; ph = np.arange(nu) / nu * 360; pf = np.array([(0.526, 0.004), (0.534, 0.009), (0.536, 0.017), (0.531, 0.0235), (0.519, 0.0250), (0.507, 0.0225), (0.504, 0.0205), (0.500, 0.0255), (0.490, 0.0290), (0.475, 0.0290), (0.464, 0.0260), (0.460, 0.0200), (0.464, 0.0130)])
        L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pf, axis=0).T))]); t = np.linspace(0, L[-1], 22 if FAST else 34); X_, O_ = np.interp(t, L, pf[:, 0]), np.interp(t, L, pf[:, 1]); a = np.radians(ph)
        X_ = X_[:, None] + 0.0045 * np.sin(a + 0.7 * s) + 0.0022 * np.sin(4 * a + 60 * X_[:, None]); O_ = O_[:, None] + 0.0022 * np.sin(5 * a + 2 + 40 * X_) + 0.0012 * np.sin(9 * a + 150 * X_); P = arm_tools(s)[2](X_, np.broadcast_to(ph, X_.shape), O_)
        W_ = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(P.shape[:2] + (NB,)), 4, wrap=True); W_ = 0.5 * W_ + 0.5 * W_.mean(0); pc.cloth(Cloth("roll", P, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 0.5, (len(t), nu + 1)), np.broadcast_to((t * 2 + 0.2)[:, None], (len(t), nu + 1))]), "shirt", W_, wrap=True))
    overalls(pc); return pc


# ================================================================ waist: one long belt wound round, and what hangs from it
def waist():
    pc = Piece(name("waist")); pc.trim = "trim2"; ZB = PchipInterpolator([80, 180, 262, 300, 360, 410, 445, 500, 560, 612, 628], [1.184, 1.187, 1.180, 1.164, 1.124, 1.092, 1.080, 1.090, 1.117, 1.150, 1.158])

    def at(s, dz=0.0, off=0.0):
        """a point on the belt after s degrees (80 her left, 180 back, 270 her right, 360 front ...)"""
        s = np.atleast_1d(np.asarray(s, float)); z = ZB(s) + dz; r = np.maximum.reduce([WR(s, z + d) for d in (-0.012, 0, 0.012)]) + 0.0205 + 0.0050 * sstep(570, 592, s) + off; return pol(s, z, r), radial(s), hipW(s, np.clip(z, WZ[0], WZ[-1]))
    n = 170 if FAST else 300; q, o, w = at(np.linspace(80, 628, n)); q = np.column_stack([gaussian_filter1d(q[:, j], 1.5, mode="nearest") for j in range(3)]); pc.ribbon(q, o, w, 0.030, 0.0042, "b_knot2", mat="seam", flat=True, tag="belt")
    p, o, w = [x[0] for x in at(402, off=0.0025)]; buckle(pc, p, o, at(405)[0][0] - at(399)[0][0], w, 0.031)
    for s in list(range(304, 392, 14)) + [418, 428]:
        p, o, w = [x[0] for x in at(s, off=0.0018)]; lathe(pc, p, o, [(0.0008, 0.0004), (0.0008, 0.0026), (-0.001, 0.0032)], w, "leather2", 9, tag="hole")
    for s, z0, z1 in ((213, 1.208, 1.112), (82, 1.206, 1.163)):    # keepers round both turns of the belt, and round its end
        z = np.linspace(z0, z1, 12); t = np.full(12, float(s)); P = pol(t, z, WR(t, z) + 0.0265 + 0.001 * np.sin(np.pi * np.linspace(0, 1, 12))); pc.ribbon(P, radial(t), hipW(t, z), 0.016, 0.0036, "b_knot2", mat="seam", flat=True, tag="keeper")
    # sack on her left hip: full, slumped, its mouth ruffled above the cord
    p, o, w = hip_point(90, 1.070, 0.018, 0.35); s = np.cross(UP, o); nu = 30 if FAST else 48; a = np.arange(nu) / nu * 2 * np.pi
    pf = np.array([(-0.012, 0.032), (-0.034, 0.050), (-0.040, 0.057), (-0.034, 0.060), (-0.018, 0.050), (-0.005, 0.0415), (0, 0.040), (0.007, 0.044), (0.030, 0.063), (0.065, 0.077), (0.105, 0.081), (0.140, 0.074), (0.160, 0.054), (0.167, 0.026), (0.168, 0.001)]); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pf, axis=0).T))]); t = np.linspace(0, L[-1], 26 if FAST else 40); h, r = np.interp(t, L, pf[:, 0]), np.interp(t, L, pf[:, 1]); h, r = gaussian_filter1d(h, 0.7, mode="nearest"), gaussian_filter1d(r, 0.7, mode="nearest"); r[-1] = 0.0005
    H, A = np.meshgrid(h, a, indexing="ij"); g = 1 + 0.070 * np.sin(7 * A + 1.0 + 6 * H) * sstep(0.11, 0.0, H) + 0.05 * np.sin(3 * A + 2) * sstep(0.02, 0.10, H); Rr = r[:, None] * g; mouth = sstep(-0.01, -0.05, H); sq = 0.66
    P = p + o * (0.050 + 0.006 * sstep(0, 0.15, H))[..., None] + s * (np.cos(A) * Rr - 0.014 * sstep(0.02, 0.14, H))[..., None] + o * (np.sin(A) * Rr * sq)[..., None] + DOWN * (H + mouth * 0.005 * np.sin(4 * A + 0.5) + mouth * 0.010 * np.sin(A))[..., None]; add_rings(pc, P, "sackcloth", w, "sack")
    c = p + o * 0.050; k = np.arange(28) / 28 * 2 * np.pi; d = s * np.cos(k)[:, None] + o * np.sin(k)[:, None] * sq
    for dz in (0.0, 0.007):
        pc.ribbon(c + d * 0.0425 + DOWN * dz, d, w, 0.0068, 0.0068, "cord", closed=True, tag="tie")
    for e, l in ((0.6, 0.060), (0.2, 0.045)):
        u = np.linspace(0, 1, 8)[:, None]; e = s * e + o * sq * (1 - e * 0.3); pc.ribbon(c + e * (0.043 + 0.034 * u ** 0.6) + DOWN * l * u ** 1.4, e, w, 0.0055, 0.0055, "cord", seg=6, tag="tie")
    u = np.linspace(0, 1, 14); tt = 121 - 21 * u; zz = 1.205 - 0.120 * u; q = pol(tt, zz, WR(tt, zz) + 0.0265 + 0.018 * sstep(0.5, 1, u)); pc.ribbon(q, radial(tt), hipW(tt, np.clip(zz, WZ[0], WZ[-1])), 0.021, 0.0034, "b_vine2", mat="seam", flat=True, tag="sack strap")
    # pouch on her right side
    p, o, w = hip_point(-93, 1.132, 0.0200, 0.25); pouch(pc, p, o, w, 0.088, 0.150, 0.048, "sackcloth", "sackcloth")
    for d in (-0.024, 0.024):
        u = np.linspace(0, 1, 9); t = -93 + np.full(9, np.degrees(d / 0.17)); z = 1.200 - 0.085 * u; pc.ribbon(pol(t, z, WR(t, z) + 0.0255), radial(t), np.broadcast_to(w, (9, NB)), 0.013, 0.0032, "b_vine2", mat="seam", flat=True, tag="pouch loop")
    # snips in their sheath, at the back of her right hip
    TS = -139.0; p, o, w = hip_point(TS, 1.082, 0.040, 0.30); o = unit(np.array([o[0], o[1], 0])); s = np.cross(UP, o); bk, _o, _w = hip_point(TS, 0.94, 0.040); ln = unit(bk - p)
    V, U = np.meshgrid(np.linspace(0, 1, 16), np.linspace(-1, 1, 9), indexing="ij"); hw = np.interp(V, [0, 0.5, 0.80, 0.93, 1], [0.0255, 0.0235, 0.0170, 0.0100, 0.0030]); P = p + ln * (V * 0.158)[..., None] + s * (U * hw)[..., None] + o * (0.010 * (1 - U ** 2) * (1 - 0.6 * V))[..., None]
    c = Cloth("sheath", P, np.dstack([U * 0.05 + 0.3, V * 0.32]), "belt", np.broadcast_to(w, P.shape[:2] + (NB,)).copy()); c.N = np.broadcast_to(o, P.shape).copy(); plate(pc, c, 0.0075)
    for e in ("e0", "e1"):
        hem_band(pc, c, e, 0.0085, "b_plain", "seam", 0.0012, 0.0010, rows=3)
    hem_band(pc, c, "hem", 0.010, "b_plain", "seam", 0.0014, 0.0008, rows=3)
    u = np.linspace(0, 1, 12); z = 1.206 - 0.150 * u; t = np.full(12, TS); q = pol(t, z, np.maximum(WR(t, z) + 0.0262, np.hypot(p[0], p[1] - cy(p[2])) - 0.004)); pc.ribbon(q, radial(t), hipW(t, np.clip(z, WZ[0], WZ[-1])) * (1 - u[:, None]) + w * u[:, None], 0.019, 0.0036, "b_knot2", mat="seam", flat=True, tag="hanger")
    for k, X, wd in ((-1, [(0.006, 0.030), (0.001, 0.005), (-0.013, -0.030), (-0.016, -0.060), (-0.007, -0.088)], 0.0130), (1, [(-0.006, 0.030), (0.0, 0.004), (0.014, -0.034), (0.018, -0.070), (0.004, -0.108)], 0.0165)):
        X = np.array(X); f = PchipInterpolator(X[:, 1][::-1], X[:, 0][::-1]); y = np.linspace(X[0, 1], X[-1, 1], 16); r = 0.012 + 0.002 * k + 0.004 * sstep(-0.02, -0.08, y); pc.ribbon(p + s * f(y)[:, None] + DOWN * y[:, None] + o * r[:, None], o, w, wd, 0.0060, "plain", flat=True, taper=[0.8, 0.9, 1, 1, 0.85, 0.22], scale=4.0, tag="snips")
    rivets(pc, [p + UP * 0.012 + o * 0.0185], [o], [w], 0.0052); return pc


# ================================================================ hands: work gloves
def hands(sg):
    pc = Piece(name("hands", sg)); X = layer(pc, "glove", lambda V: V[:, 0] * sg > 0.64, [lambda V: V[:, 0] * sg - 0.668], 0.0036, 2, tag="glove", least=0.0030); S = Surf(*X)
    g = lambda V, PH: np.interp(V, [0, 0.10, 0.55, 0.80, 1], [0.0165, 0.0155, 0.0095, 0.0058, 0.0046]) + 0.0012 * np.sin(np.radians(4 * PH) + 9 * V)
    c = limb_grid("cuff", "arm", sg, lambda p: 0.622 + 0.004 * np.cos(np.radians(p)), 0.712, g, "glove", 18, 60); plate(pc, c, 0.0030); hem_band(pc, c, "hem", 0.011, "b_stitch", "seam", 0.0010, 0.0008, rows=3); hem_band(pc, c, "top", 0.007, "b_stitch", "seam", 0.0010, 0.0004, rows=3)
    a, b = c.P.shape[:2]; n = outward(c)
    for u in (0.03, 0.52):
        fv = np.linspace(0.08, 0.97, 16) * (a - 1); fu = np.full(16, u * b); pc.ribbon(c.at(fv, fu) + unit(c.at(fv, fu, n)) * 0.0012, c.at(fv, fu, n), c.at(fv, fu, c.W), 0.0080, 0.0022, "b_stitch", mat="seam", flat=True, tag="cuff seam")
    top = lambda y, x: (np.array([sg * x, y, 1.62]), np.array([0, 0, -1.0]))
    for y0, y1 in ((-0.043, -0.036), (-0.062, -0.060), (-0.079, -0.084)):                                        # three raised seams over the back of the hand
        line(pc, S, top, [(y0, 0.716), (0.5 * (y0 + y1), 0.755), (y1, 0.795)], 0.0050, "b_stitch", lift=0.0006, height=0.0024, step=0.006)
    return pc


# ================================================================ feet: laced boots, the top turned down
def feet(sg):
    pc = Piece(name("feet", sg)); crease = lambda V, N: 0.0024 * np.sin(125 * V[:, 2] + 1.6 * np.sin(np.arctan2(V[:, 1] + 0.04, V[:, 0] * sg - 0.15) * 2)) * sstep(0.095, 0.13, V[:, 2]) * sstep(0.27, 0.20, V[:, 2]) + 0.0016 * np.sin(48 * V[:, 2] + 2 * V[:, 0] * 30) * sstep(0.20, 0.26, V[:, 2])
    V, N, F = boot(pc, sg, 0.389, "boot", "leather2", 0.0085, 0.014, crease); so = pc.v[-1]; so[:, 2] = np.where(so[:, 2] < 0.0045, -0.0050, so[:, 2]); S = Surf(V, N, F, body.weights(V)); lv = legv(sg)
    # turned-down top, split in front, a small notch behind
    ph = np.linspace(0, 1, 60 if FAST else 100); ring = leg_ring(sg); t = np.concatenate([[-0.16, -0.10, -0.05], np.linspace(0, 1, 12)]); T, Q = np.meshgrid(t, ph, indexing="ij"); gap = 2.5 + 11 * np.clip(T, 0, 1); PH = gap + (360 - 2 * gap) * Q; notch = 0.014 * np.exp(-((PH - 182) / 4.5) ** 2)
    Z = np.where(T < 0, 0.394 - 0.16 * np.clip(-T - 0.04, 0, 1), 0.394 - (0.086 - notch) * np.clip(T, 0, 1)); off = np.where(T < 0, 0.0165 + 0.055 * T, 0.0165 + 0.0085 * np.clip(T, 0, 1) ** 0.8) + 0.0012 * np.sin(np.radians(3 * PH) + 4 * T)
    P = ring(Z, PH, off); W = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(P.shape[:2] + (NB,)), 3); c = Cloth("cuff", P, np.dstack([PH / 360 * 0.44 * 2, Z * 2]), "boot", W); plate(pc, c, 0.0032)
    for e, w in (("top", 0.009), ("e0", 0.007), ("e1", 0.007)):
        hem_band(pc, c, e, w, "b_lozenge", "seam", 0.0010, 0.0006, rows=3, span=(0.0, 1.0) if e == "top" else (0.25, 1.0))
    n = outward(c); a, b = c.P.shape[:2]; fv = np.linspace(3, a - 1.4, 10); fu = np.full(10, 0.505 * (b - 1)); pc.ribbon(c.at(fv, fu) + unit(c.at(fv, fu, n)) * 0.0010, c.at(fv, fu, n), c.at(fv, fu, c.W), 0.0065, 0.0022, "b_lozenge", mat="seam", flat=True, tag="cuff seam")
    line(pc, S, lv, [(180, 0.30), (180, 0.12)], 0.0075, "b_lozenge"); line(pc, S, lv, [(105, 0.052), (125, 0.075), (150, 0.092), (180, 0.098), (210, 0.092), (235, 0.075), (255, 0.052)], 0.0075, "b_lozenge", sm=1.5)                     # back seam, heel counter
    # foot frame: q across (outer side +), s forward from the ankle
    d = unit(np.array([sg * 0.106, -0.994, 0.0])); sd = np.array([-d[1], d[0], 0.0]) * sg; o0 = np.array([sg * 0.156, -0.03, 0.0]); down = lambda q, s: (o0 + d * s + sd * q + UP * 0.30, np.array([0, 0, -1.0]))
    fan = lambda s: (lambda g, _z: (o0 + d * (s - 0.010 * abs(g) / 80) + UP * 0.020 + sd * 0.004 + (sd * np.sin(np.radians(g)) + UP * np.cos(np.radians(g))) * 0.14, -(sd * np.sin(np.radians(g)) + UP * np.cos(np.radians(g)))))
    line(pc, S, fan(0.158), [(-80, 0), (0, 0.06), (80, 0.12)], 0.0075, "b_lozenge")                                # toe cap
    fl = []
    for k in (-1, 1):                                             # the two laced flaps over the instep
        fl.append(patch(pc, S, down, lambda v, u: (k * (0.0035 + (0.036 + 0.006 * v) * u), 0.080 + (0.052 - 0.016 * u) * v), "boot", 11, 9, 0.0026, 0.0026, ("top", "e0", "e1"), 0.0060, "b_lozenge"))
    pt = lambda k, v: (lambda c: (c.at(v * (c.P.shape[0] - 1), 0.24 * (c.P.shape[1] - 1)), c.at(v * (c.P.shape[0] - 1), 0.24 * (c.P.shape[1] - 1), c.N), c.at(v * (c.P.shape[0] - 1), 0.24 * (c.P.shape[1] - 1), c.W)))(fl[(k + 1) // 2]); vs = (0.22, 0.52, 0.82)
    for k in (-1, 1):
        for v in vs:
            p, o, w = pt(k, v); pc.torus(p + unit(o) * 0.0008, o, 0.0034, 0.0011, w, seg=10, ring=4, tag="eyelet")
        for v, v2 in ((0.22, 0.52), (0.52, 0.82), (0.82, 0.82)):
            (p, o, w), (p2, o2, w2) = pt(k, v), pt(-k, v2); u = np.linspace(0, 1, 7)[:, None]; pc.ribbon(p * (1 - u) + p2 * u + unit(o + o2) * (0.0026 + 0.0045 * np.sin(np.pi * u) + 0.001 * k), o + o2, w * (1 - u) + w2 * u, 0.0044, 0.0040, "cord", seg=6, tag="lace")
    # thongs wound round the shaft, tied on the outside
    th = dict(row="b_lozenge", lift=0.0022, height=0.0038, sm=1.2, step=0.010)
    for z0, z1, tl in ((0.186, 0.174, 0.006), (0.172, 0.186, -0.005)):
        x = np.linspace(0, 360, 25); line(pc, S, lv, [(92 + q, z0 + (z1 - z0) * q / 360 + tl * np.sin(np.radians(q))) for q in x], 0.0085, **th)
    line(pc, S, lv, [(92, 0.268), (55, 0.262), (10, 0.236), (-35, 0.210), (-70, 0.192)], 0.0085, **th); line(pc, S, lv, [(92, 0.268), (140, 0.262), (190, 0.246), (240, 0.222), (290, 0.192)], 0.0085, **th)
    for z, l in ((0.268, 0.045), (0.180, 0.050)):
        p, o, w = S.hit(*lv(92, z)); s = np.cross(UP, o); pc.bead(p + unit(o) * 0.004, UP, 0.0070, 0.0062, w, "cord", seg=10, rows=6, tag="knot")
        for k in (-1, 1):
            u = np.linspace(0, 1, 8)[:, None]; pc.ribbon(p + unit(o) * (0.004 + 0.016 * np.sin(u * 1.9)) + s * k * 0.013 * u + DOWN * (l + 0.008 * k) * u ** 1.3, o, w, 0.0062, 0.0040, "b_lozenge", mat="seam", flat=True, tag="end")
    return pc


# ================================================================ head: straw hat over a tied kerchief
def head():
    pc = Piece(name("head")); HD = bone(Head=1.0)
    TI = 5.0; c_, s_ = np.cos(np.radians(TI)), np.sin(np.radians(TI)); O_ = np.array([0, HEAD_Y, 1.845]); tl = lambda P: (np.asarray(P) - O_) @ np.array([[1, 0, 0], [0, c_, -s_], [0, s_, c_]]) + O_
    h = hat(pc, z=1.815, crown=0.110, brim=lambda t: 0.150 + 0.006 * np.sin(np.radians(2 * t + 40)), taper=0.86, flat=0.55, droop=0.20, curl=0.002, tilt=TI, roll=0.0, wave=0.0045, frayed=0.017, thick=0.0045, mat="straw", band_row="cord", band_w=0.0085)
    r = lambda t, z: float(headR(np.array([float(t)]), np.array([z]))[0]); T = np.linspace(0, 360, 80, endpoint=False)              # second turn of the hat cord, and its bow behind
    rr = gaussian_filter1d(np.maximum(headR(T, 0 * T + 1.815), headR(T, 0 * T + 1.827)), 2.0, mode="wrap") + 0.0125; H = lambda t, z, o: tl([(np.interp(t % 360, T, rr) + o) * np.sin(np.radians(t)), HEAD_Y - (np.interp(t % 360, T, rr) + o) * np.cos(np.radians(t)), z])
    pc.ribbon(np.array([H(t, 1.8275, 0.0052) for t in T]), radial(T), HD, 0.0085, 0.0055, "cord", closed=True, tag="hat cord"); k = H(180, 1.8245, 0.010); bk = np.array([0, 1.0, 0]); pc.bead(k, UP, 0.0085, 0.0100, HD, "cord", seg=10, rows=6, tag="bow")
    for s in (-1, 1):
        u = np.linspace(0, 1, 9)[:, None]; pc.ribbon(k + np.array([s, 0, 0]) * (0.004 + 0.046 * u) + bk * (0.002 + 0.036 * u) + DOWN * (0.0035 + 0.0135 * u ** 0.8), bk * 0.5 + UP, HD, 0.0078, 0.0068, "cord", seg=6, tag="bow")
    e, ei, nb = h.P[0], h.P[1], h.P.shape[1]                       # broken straw ends standing out all round the brim
    for i in range(150):
        f = (i + RNG.uniform(-0.3, 0.3)) / 150 * nb; j = int(f) % nb; q = e[j] * (1 - f % 1) + e[(j + 1) % nb] * (f % 1); d = unit(unit(q - ei[j]) + unit(e[(j + 1) % nb] - e[j]) * RNG.normal(0.35, 0.55) + UP * RNG.normal(0.02, 0.22)); l = RNG.uniform(0.007, 0.019)
        pc.ribbon(np.array([q - d * 0.006, q + d * l * 0.5, q + d * l]), UP, HD, RNG.uniform(0.0030, 0.0050), 0.0018, "plain", mat="straw", seg=4, taper=[1, 0.9, 0.45], tag="fray")
    # kerchief: from under the hat over the tops of the ears, drawn into a knot at the nape
    nu, nv = (72, 14) if FAST else (120, 22); th = np.arange(nu) / nu * 360 - 180; lo = per([0, 32, 48, 72, 100, 140, 180], [1.838, 1.828, 1.806, 1.784, 1.768, 1.745, 1.735])(th); V, TH_ = np.meshgrid(np.linspace(0, 1, nv), th, indexing="ij"); Z = lo + (1.852 - lo) * V; b = sstep(70, 175, ab(TH_))
    R = headR(TH_, Z); R = np.maximum(gaussian_filter(np.pad(R, ((0, 0), (8, 8)), mode="wrap"), (1.5, 2.0), mode="nearest")[:, 8:-8], R) + 0.0042 + 0.0022 * b * np.sin((Z - 1.735) * 230 * (1 + 0.5 * (180 - ab(TH_)) / 110)) * sstep(1.83, 1.80, Z) + 0.0010 * np.sin(np.radians(7 * TH_) + 60 * Z)
    P = pol(TH_, Z, R, lambda z: 0 * z + HEAD_Y); c = Cloth("kerchief", P, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 2.5, (nv, nu + 1)), np.concatenate([Z, Z[:, :1]], 1) * 4]), "linen", np.broadcast_to(HD, (nv, nu, NB)).copy(), wrap=True); plate(pc, c, 0.0022); hem_band(pc, c, "hem", 0.007, "b_glyph", "seam", 0.0008, 0.0004, rows=3)
    y = HEAD_Y + r(180, 1.748) + 0.013; kn = np.array([0, y, 1.746]); nk = lambda h, a: 1 + 0.10 * np.sin(3 * a + 9 * h) + 0.05 * np.sin(5 * a - 7 * h); lathe(pc, kn + UP * 0.020, DOWN, smooth_prof([(0, 0.004), (0.004, 0.012), (0.018, 0.0175), (0.032, 0.0130), (0.038, 0.004)], 14), HD, "linen", 24, 0.80, bk, nk, "knot")
    for s in (-1, 1):                                              # two tails, spreading like leaves
        A, X = np.meshgrid(np.linspace(0, 1, 16), np.linspace(-1, 1, 9), indexing="ij"); wd = np.interp(A, [0, 0.15, 0.45, 0.72, 1.0], [0.006, 0.013, 0.023, 0.020, 0.0015]); ax = np.array([s * 0.44, 0.0, -0.90]); sx = np.array([s * 0.90, 0.0, 0.44]); L = 0.118 + 0.006 * s
        P = kn + DOWN * 0.012 + bk * 0.002 + ax * (A * L)[..., None] + sx * (X * wd)[..., None] + bk * (0.010 * np.sin(np.pi * A * 0.9) + 0.006 * (1 - X ** 2) + 0.0040 * np.sin(4 * X + 5 * A + s) + 0.008 * A)[..., None]; dd, nn, _q = B.signed(body.bvh, P.reshape(-1, 3)); P = P + (nn * np.clip(0.008 - dd, 0, 0.03)[:, None]).reshape(P.shape)
        g = sstep(0.35, 1.0, A)[..., None] * 0.45; W = HD * (1 - g) + bone(Neck=1.0) * g; t = Cloth("tail", P, np.dstack([X * 0.10 + 0.4, A * 0.45]), "linen", W); t.N = np.broadcast_to(bk, P.shape).copy(); plate(pc, t, 0.0020)
        for e in ("e0", "e1"):
            hem_band(pc, t, e, 0.0055, "b_glyph", "seam", 0.0008, 0.0004, rows=3, span=(0.05, 0.94))
    return pc


run("farmer", [("chest", chest), ("waist", waist), ("hands", hands), ("feet", feet), ("head", head)], ["trim", "trim2", "seam", "canvas", "shirt", "sackcloth", "linen", "boot", "glove", "belt", "leather2", "straw"])
