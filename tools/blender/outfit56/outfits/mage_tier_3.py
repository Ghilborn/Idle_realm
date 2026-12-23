"""Female mage_tier_3: plum hood (head); indigo robe top with embroidered bands, pointed shoulder collar, capelets, short over-sleeves, full under-sleeves (chest); long
embroidered cape hung from two brass discs (back); tooled girdle, brass belt, crossed straps, chains, crystals, vials (waist); robe skirt, side over-skirts, tabard,
under-skirt, leggings (legs); bracers over fingerless gloves (hands); low brown shoes (feet).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/mage_tier_3.py -- [--fast] [--nosolve] [--only=chest,legs]
All skirt layers are cut from ONE solved tube; belt, hangings and cape are laid on the finished clothes by ray (`hit`) and take the weights of what they lie on, so run it in one process.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *

O_ = "mage_tier_3"; TILE.update({"plum": 0.5, "indigo": 0.5, "hoodc": 0.5, "violet": 0.4, "shoe": 0.4, "glove": 0.3, "tooled": 0.20, "engr": 0.17, "orn": 0.5, "crystal": 0.25, "vial": 0.25, "cork": 0.25, "solem": 0.3, "bord": 0.5})
for i_, n_ in enumerate(("m_vine", "m_vine2", "m_geo", "m_mid", "m_strap", "m_bind")):           # rows of the "bord" sheet
    ROW[n_] = ((i_ + 0.004) / 6, (i_ + 0.996) / 6, 0.125)
PCS = {}


# ================================================================ helpers
def bind(pc, c, which, width=0.008, height=0.0045, row="m_bind", mat="bord", lift=0.0015, span=(0, 1)):
    """woven binding along an edge of a cloth"""
    p, n, w = edge_of(c, which)[:3]; closed = c.wrap and which in ("hem", "top")
    if closed:
        p, n, w = (np.concatenate([x, x[:1]]) for x in (p, n, w))
    i0, i1 = int(span[0] * (len(p) - 1)), int(np.ceil(span[1] * (len(p) - 1))) + 1; p, n, w = p[i0:i1], n[i0:i1], w[i0:i1]
    m = max(10, int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / (0.009 if not FAST else 0.016))); p, n, w = resample(p + n * lift, m, n, w)
    if closed:
        p, n, w = p[:-1], n[:-1], w[:-1]
    pc.ribbon(p, n, w, width, height, row, mat, seg=8, closed=closed, tag="bind")


def _soup(names):
    ps = [PCS[n] for n in names if n in PCS and PCS[n].n]; key = tuple((p.name, p.n) for p in ps)
    if key not in _soup.c:
        V, F, W, k = [], [], [], 0
        for p in ps:
            V.append(np.vstack(p.v)); W.append(np.vstack(p.w)); F += [tuple(i + k for i in f) for f in p.f]; k += p.n
        _soup.c[key] = (BVHTree.FromPolygons(np.vstack(V).tolist(), F), F, np.vstack(W)) if V else None
    return _soup.c[key]


_soup.c = {}


def cast(names, O, D, far):
    """rays from points O along D: distance (nan = nothing) and the weights of what was hit"""
    s = _soup(names); t = np.full(len(O), np.nan); W = np.zeros((len(O), NB))
    if s:
        for i, (o, d) in enumerate(zip(O, D)):
            h = s[0].ray_cast(Vector(o), Vector(d), far)
            if h[0] is not None:
                t[i] = h[3]; W[i] = s[1] and s[2][list(s[1][h[2]])].mean(0)
    return t, W


def hit(names, th, z, reach=0.50):
    """outermost radius round the body axis of these pieces (or the skin), and its weights"""
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); a, b = th.ravel(), z.ravel(); D = radial(a); C = pol(a, b, 0 * a); t, W = cast(names, C + D * reach, -D, reach); r = reach - t; bad = ~np.isfinite(r)
    if bad.any():
        r[bad] = (hipR(a, np.minimum(b, 1.26)) + 0.01)[bad]; W[bad] = body.weights(pol(a, b, r)[bad])
    return r.reshape(th.shape), W.reshape(th.shape + (NB,))


def face_on(names, x, z, back=False):
    """points on these pieces seen from the front (or the back) at x, z: P, weights"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); s = 1.0 if back else -1.0; O = np.column_stack([x.ravel(), np.full(x.size, s * 0.6), z.ravel()]); t, W = cast(names, O, np.tile([0, -s, 0.0], (x.size, 1)), 1.2); t = np.where(np.isfinite(t), t, np.nanmean(t)); P = O + np.array([0, -s, 0.0]) * t[:, None]; return P, W


def boss(pc, p, out, up, r, W, cell, h=0.010, rim=0.12, seg=36, thick=0.006, mat="orn"):
    """round domed ornament: the picture of an "orn" cell (column, row) on a dome with a rolled rim"""
    seg = seg if not FAST else 24; o = unit(out); u = unit(np.asarray(up, float) - (np.asarray(up) @ o) * o); s = np.cross(u, o); a = np.arange(seg) / seg * 2 * np.pi; cu, cv = (cell[0] + 0.5) / 4, (cell[1] + 0.5) / 4; k = 0.118
    prof = [(0.0, h), (0.18, h * 0.985), (0.40, h * 0.88), (0.64, h * 0.66), (1 - rim, h * 0.36), (1 - rim * 0.75, h * 0.62), (1 - rim * 0.3, h * 0.62), (1.0, h * 0.25), (1.0, -thick * 0.5), (0.9, -thick)]
    P = np.array([np.asarray(p) + (s * np.cos(a)[:, None] + u * np.sin(a)[:, None]) * r * q + o * z for q, z in prof]); q = np.array([x for x, _ in prof]); UV = np.dstack([cu + k * q[:, None] * np.append(np.cos(a), 1.0), cv + k * q[:, None] * np.append(np.sin(a), 0.0)])
    pc.cloth(Cloth("boss", P, UV, mat, np.broadcast_to(W, P.shape[:2] + (NB,)).copy(), wrap=True))


def oplate(pc, p, out, up, shape, r, W, cell, h=0.006, bevel=0.16, mat="orn"):
    """flat cast plate with this outline (points of about -1..1), bevelled, carrying an "orn" cell; wall, bevel and face keep sharp edges"""
    o = unit(out); u = unit(np.asarray(up, float) - (np.asarray(up) @ o) * o); s = np.cross(u, o); Q = np.asarray(shape, float); n = len(Q); cu, cv = (cell[0] + 0.5) / 4, (cell[1] + 0.5) / 4; at = lambda q, z: np.asarray(p) + (s * q[:, :1] + u * q[:, 1:2]) * r + o * z; uv = lambda q: np.array([cu, cv]) + 0.118 * q; I = Q * (1 - bevel)
    for a, za, b, zb in ((Q, -0.003, Q, h * 0.45), (Q, h * 0.45, I, h)):
        for i in range(n):
            j = (i + 1) % n; e = np.array([i, j]); V = np.vstack([at(a[e], za), at(b[e[::-1]], zb)]); pc.add(V, [(0, 1, 2, 3)], np.vstack([uv(a[e]), uv(b[e[::-1]] * 0.98)]), mat, W, smooth=False, tag="oplate")
    pc.add(np.vstack([at(I, h), at(np.zeros((1, 2)), h * 1.15)]), [(i, (i + 1) % n, n) for i in range(n)], np.vstack([uv(I), uv(np.zeros((1, 2)))]), mat, W, smooth=False, tag="oplate")


def clear(names, c, gap, wrap=False, soft=1.6, reach=0.05, most=0.05, O=None):
    """push a grid out along its normals until it lies gap (a number or one per point) above what these pieces have there"""
    n = outward(c); n = unit(smooth_grid(n, 4, wrap=wrap)); sh = c.P.shape[:2]; P = c.P.reshape(-1, 3); N = n.reshape(-1, 3); t, _w = cast(names, P + N * reach, -N, 2 * reach); nd = np.where(np.isfinite(t), reach - t, -1.0).reshape(sh) + gap; nd = np.clip(nd, 0, most)
    nd = np.maximum(gaussian2(nd, soft, soft, wrap), nd); nd = np.maximum(gaussian2(nd, soft, soft, wrap), nd * 0.9); return c.P + n * gaussian2(nd, 1.0, 1.0, wrap)[..., None]


def gaussian2(x, a, b, wrap=False):
    return gaussian_filter1d(gaussian_filter1d(x, a, axis=0, mode="nearest"), b, axis=1, mode="wrap" if wrap else "nearest")


class Surf:
    """a grid whose rows run between two edge heights, addressed by angle and height"""
    def __init__(s, c, zb, zt, lift):
        s.c, s.zb, s.zt, s.O = c, zb, zt, run_offset(c, lift)

    def f(s, th, z):
        nv, nu = s.c.P.shape[:2]; return np.clip((z - s.zb(th)) / (s.zt(th) - s.zb(th)), 0, 1) * (nv - 1), (np.asarray(th) + 180) / 360 * (nu if s.c.wrap else nu - 1)

    def cloth(s, name, th, z, k, UV, mat):
        th, z = np.broadcast_arrays(th, z); fv, fu = s.f(th, z); P = s.c.at(fv, fu) + s.c.at(fv, fu, s.O) * np.broadcast_to(k, z.shape)[..., None]; c = Cloth(name, P, UV, mat, s.c.at(fv, fu, s.c.W)); return c

    def theta(s, x, z, far=78):
        """angle at which the front of the grid stands at this x, for every height"""
        x, z = np.broadcast_arrays(x, z); T = np.linspace(-far, far, 157); zz = np.linspace(z.min(), z.max(), 70); G, Tt = np.meshgrid(zz, T, indexing="ij"); X = np.maximum.accumulate(s.c.at(*s.f(Tt, G))[..., 0], 1) + T[None] * 1e-6; out = np.empty(x.shape)
        for i in np.ndindex(x.shape):
            q = np.interp(z[i], zz, np.arange(70)); j = min(int(q), 68); a = q - j; out[i] = np.interp(x[i], X[j] * (1 - a) + X[j + 1] * a, T)
        return out


# ================================================================ LEGS: one tube, the layers cut from it
ZT = 1.165; _tz = np.arange(0.10, 1.181, 0.01); _tt = np.arange(-180, 180, 2.0); _g, _h = np.meshgrid(_tz, _tt, indexing="ij")


def _tube():
    a = np.radians(_h); f = 0.62 * pipe(13 * a + 0.8 * np.sin(3 * a + 2.5 * _g) + 0.5 * np.sin(2 * a - 2.0 * _g + 1), 0.10) + 0.38 * np.sin(6 * a + 1.3 + 0.8 * np.sin(2.2 * _g))
    r = skirtR(_h, _g) + 0.012 * sstep(0.8, 0.12, _g) + fold_amp(_g) * 0.95 * (1 - 0.40 * FRONT(_h)) * (1 + f); s = r - cy(_g) * np.cos(a); s = np.maximum.accumulate(s[::-1], 0)[::-1]; r = s + cy(_g) * np.cos(a)
    return ring_interp(gaussian2(r, 1.0, 0.8, True), _tz, _tt)


tubeR = _tube()


def skW(th, z):
    """both legs share the strip in the middle, front and back"""
    x = np.clip(skirtR(th, z) * np.sin(np.radians(th)) / 0.080, -1, 1); x = (1.5 * x - 0.5 * x ** 3)[..., None]; return skirtW(th, z, 1) * (1 + x) / 2 + skirtW(th, z, -1) * (1 - x) / 2


def legs():
    pc = PCS["legs"] = Piece("f_legs_" + O_); rx = run_extra(0.0060, 0.0050, 0.013)
    skin_layer(pc, "indigo", lambda V: (V[:, 2] > 0.11) & (V[:, 2] < 1.20) & (body.arm_w < 0.02), [((0, 0, 0.132), (0, 0, -1)), ((0, 0, 1.160), (0, 0, 1))], lift=0.004, extra=lambda V, N: rx(V, N) * sstep(1.04, 0.97, V[:, 2]), uv=leg_uv, period=0.55, tag="leggings")
    nv, nu = (44, 150) if FAST else (66, 240); th = -180 + 360 * np.arange(nu) / nu; zb = lambda t: 0.122 + 0.006 * np.sin(np.radians(3 * np.asarray(t, float) + 40)) + 0.003 * np.sin(np.radians(11 * np.asarray(t, float))); zt = lambda t: 0 * np.asarray(t, float) + ZT
    V, T = np.meshgrid(np.linspace(0, 1, nv), th, indexing="ij"); Z = zb(T) + (ZT - zb(T)) * V; P = pol(T, Z, tubeR(T, Z)); W = smooth_grid(skW(T, Z), 3, wrap=True)
    UV = np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 2, (nv, nu + 1)), np.concatenate([(Z - 0.10) / 1.08, (Z[:, :1] - 0.10) / 1.08], 1)]); tube = Cloth("underskirt", P, UV, "under", W, wrap=True, margin=0.010, weight_fix=0.45, pin_curve=sstep(1.16, 1.02, Z[:, 0])); tube.max_off = 0.006; tube.sigma = 6.0; tube.is_layer = True

    def trim(p, c=tube):
        S = Surf(c, zb, zt, 0.008); sc = lambda z: np.interp(z, [1.0, 1.12], [1.0, 0.42]); uvr = lambda t, z: np.dstack([(t + 180) / 180, (z - 0.10) / 1.08]); q = (lambda n: n * 2 // 3) if FAST else (lambda n: n)
        for sg in (1, -1):
            # robe: open in front beside the tabard, split at the back
            A, V = np.meshgrid(np.linspace(0, 1, q(100)), np.linspace(0, 1, q(66))); zh = np.interp(A, [0, 0.10, 0.35, 0.65, 0.92, 1], [0.166, 0.172, 0.205, 0.205, 0.178, 0.172]); z = zh + (ZT - zh) * V; a0 = np.interp(z, [0.16, 0.6, 1.16], [41, 38, 34]); a1 = 180 - np.interp(z, [0.16, 0.45, 0.66], [6.0, 3.0, 0.2]); t = sg * (a0 + (a1 - a0) * A)
            r = S.cloth("robe", t, z, sc(z), uvr(t, z), "robe"); p.cloth(r)
            hem_band(p, r, "hem", 0.050, "m_vine", "bord", lift=0.0022); hem_band(p, r, "e0", 0.050, "m_vine", "bord", lift=0.0032); hem_band(p, r, "e1", 0.040, "m_vine", "bord", lift=0.0030, span=(0, 0.42))
            for e in ("hem", "e0"):
                bind(p, r, e, 0.009, 0.005)
            bind(p, r, "e1", 0.008, 0.004, span=(0, 0.44))
            # short over-skirt round the side, ending above the knee
            A, V = np.meshgrid(np.linspace(0, 1, q(90)), np.linspace(0, 1, q(36))); zh = np.interp(A, [0, 0.06, 0.20, 0.38, 0.6, 0.85, 1], [0.800, 0.775, 0.715, 0.680, 0.682, 0.690, 0.695]); z = zh + (ZT - 0.004 - zh) * V; a0 = np.interp(z, [0.70, 0.9, 1.08, 1.16], [53, 50, 45, 40]); t = sg * (a0 + (177 - a0) * A)
            o = S.cloth("overskirt", t, z, 2.0 * sc(z), uvr(t, z), "robe"); p.cloth(o)
            hem_band(p, o, "hem", 0.036, "m_vine2", "bord", lift=0.0022); hem_band(p, o, "e0", 0.036, "m_vine2", "bord", lift=0.0032)
            for e in ("hem", "e0", "e1"):
                bind(p, o, e, 0.008, 0.0045)
        # tabard: straight sides, pointed end below the knee band
        X, V = np.meshgrid(np.linspace(-1, 1, q(25) | 1), np.linspace(0, 1, q(76))); zh = 0.205 + 0.082 * np.abs(X); z = zh + (ZT - zh) * V; x = X * np.interp(z, [0.2, 1.16], [0.083, 0.074]); t = S.theta(x, z); c2 = S.cloth("tabard", t, z, 2.25 * sc(z), np.dstack([0.5 + x / 0.1707, np.clip((z - 0.19) / 1.0, 0.002, 0.998)]), "tabard")
        c2.P[..., 1] = np.minimum(c2.P[..., 1], gaussian2(c2.P[..., 1], 1.0, 3.0)); p.cloth(c2)
        for e in ("hem", "e0", "e1"):
            bind(p, c2, e, 0.010, 0.005)
    CLOTHS.append((pc, tube, trim)); return pc


# ================================================================ CHEST
TS = torso_shell(1.06, 1.58)
_nk = body.ring(body.bvh, np.array([0, NECK_Y, 1.618]), np.arange(0, 360, 5.0), 0.12); _nk = np.where(np.isfinite(_nk), _nk, np.nanmedian(_nk)); _nk = gaussian_filter1d(_nk, 2.0, mode="wrap")
neckR = lambda th: np.interp(np.asarray(th, float) % 360, np.arange(0, 365, 5.0), np.append(_nk, _nk[0]))
COLL = per([0, 10, 25, 42, 65, 90, 115, 138, 160, 172, 180], [0.205, 0.190, 0.172, 0.164, 0.176, 0.202, 0.184, 0.178, 0.186, 0.198, 0.210])


def chest():
    pc = PCS["chest"] = Piece("f_chest_" + O_)
    skin_layer(pc, "indigo", lambda V: (np.abs(V[:, 0]) < 0.30) & (V[:, 2] > 1.10) & (V[:, 2] < 1.66), [((0, 0, 1.150), (0, 0, -1)), ((0, -0.03, 1.609), (0, -0.35, 0.94)), ((0.27, 0, 0), (1, 0, 0)), ((-0.27, 0, 0), (-1, 0, 0))], lift=0.005, smooth=6, uv=torso_uv, period=1.0, tag="shift")
    skin_layer(pc, "violet", lambda V: (np.abs(V[:, 0]) > 0.21) & (np.abs(V[:, 0]) < 0.60) & (V[:, 2] > 1.3), [((0.515, 0, 0), (1, 0, 0)), ((-0.515, 0, 0), (-1, 0, 0))], lift=0.0055, uv=arm_uv, period=0.28, tag="sleeve")
    zb = lambda t: 1.150 + 0 * np.asarray(t, float); zt = per([0, 30, 60, 78, 90, 105, 125, 150, 180], [1.535, 1.545, 1.515, 1.470, 1.455, 1.470, 1.520, 1.555, 1.560])

    def off(T, Z):
        a = np.radians(T); side = np.sin(a) ** 2; loose = np.exp(-((Z - 1.325) / 0.045) ** 2); f = pipe(26 * a + 0.8 * np.sin(4 * a + 9 * Z) + 1, 0.08)
        return np.interp(Z, [1.15, 1.175, 1.21, 1.25, 1.29], [0.0165, 0.0160, 0.0120, 0.0110, 0.0125]) + 0.012 * loose * (0.35 + 0.65 * side) + 0.0030 * f * sstep(1.22, 1.30, Z) * sstep(1.52, 1.44, Z) * (0.35 + 0.65 * side)
    top = torso_grid("robe_top", TS, zb, zt, off, "indigo", nv=56, nu=230, margin=0.008); top.on_layers = 0.005; top.max_off = 0.010; top.sigma = 5.0; top.is_layer = True

    def tops(p, c=top):
        S = Surf(c, zb, zt, 0.004); flatk = lambda z: np.interp(z, [1.15, 1.20, 1.27, 1.32], [0.35, 0.45, 0.6, 1.0]); nv = 26 if FAST else 44

        def strip(name, xl, xr, lift, row=None, mat="plum", nu=9, z1=1.52):
            z, u = np.meshgrid(np.linspace(1.152, z1, nv), np.linspace(0, 1, nu), indexing="ij"); x = np.interp(z, [1.16, 1.26, 1.49], xl) * (1 - u) + np.interp(z, [1.16, 1.26, 1.49], xr) * u; t = S.theta(x, z); w = abs(xr[1] - xl[1]); s = S.cloth(name, t, z, lift / 0.004 * flatk(z), None, mat)
            s.P[..., 1] = np.minimum(s.P[..., 1], gaussian2(s.P[..., 1], 1.5, 2.0)); s.UV = np.dstack([x * 2, z * 2]) if row is None else np.dstack([z / (w / 0.125), ROW[row][0] + (ROW[row][1] - ROW[row][0]) * u]); p.cloth(s); return s
        strip("plum_front", (-0.088, -0.092, -0.120), (0.088, 0.092, 0.120), 0.003, nu=25)
        m = strip("mid_band", (-0.024, -0.025, -0.029), (0.024, 0.025, 0.029), 0.0065, "m_mid", "bord", 9); [bind(p, m, e, 0.006, 0.0035) for e in ("e0", "e1")]
        for sg in (1, -1):
            b = strip("front_band", tuple(sg * k for k in (0.062, 0.064, 0.088)), tuple(sg * k for k in (0.114, 0.118, 0.148)), 0.0075, "m_geo", "bord", 11, 1.515); [bind(p, b, e, 0.0085, 0.005) for e in ("e0", "e1")]
        bind(p, c, "hem", 0.007, 0.003)
    CLOTHS.append((pc, top, tops))
    for sg in (1, -1):
        arm = arm_tools(sg)[2]; nu = 48 if FAST else 72; ph = np.arange(nu) / nu * 360
        q = puff("undersleeve", arm, ph, np.full(nu, 0.335), 0.500, 20 if FAST else 30, 0.0080, 0.024, 0.55, 0.60, 1.0 + sg, 0.0, "violet"); q.UV = q.UV * [0.25, 0.45]; q.on_layers = 0.003; q.max_off = 0.012
        cuffP = arm(np.full((3, nu), 0.499) + np.array([[-0.004], [0], [0.004]]), np.broadcast_to(ph, (3, nu)), 0.0095)[1]; cw = body.weights(cuffP)
        CLOTHS.append((pc, q, lambda p, P=cuffP, w=cw, sg=sg: p.ribbon(P, unit(P - P.mean(0)), w, 0.014, 0.005, "m_bind", "bord", closed=True, flat=True, tag="cuff")))

        def so(V, PH):
            a = np.radians(PH); un = (0.5 - 0.5 * np.cos(a)) ** 2; return (0.0125 + 0.022 * V ** 1.2) * (1 - 0.28 * un) + 0.0030 * V * pipe(9 * a + 1 + sg, 0.1)
        s = limb_grid("oversleeve", "arm", sg, lambda p: 0.175 + 0.030 * (0.5 - 0.5 * np.cos(np.radians(p))), lambda p: 0.372 + 0.010 * (0.5 - 0.5 * np.cos(np.radians(p))), so, "indigo", nv=26, nu=72); s.on_layers = 0.007; s.max_off = 0.010; s.is_layer = True

        def strim(p, c=s):
            hem_band(p, c, "top", 0.044, "m_vine", "bord", lift=0.0022); bind(p, c, "top", 0.009, 0.0055); i = Cloth("in", c.P - outward(c) * 0.003, c.UV, "indigo", c.W, wrap=True); p.cloth(i, flip=True)
        CLOTHS.append((pc, s, strim))
        # capelet over the shoulder
        L = per([0, 30, 50, 75, 90, 105, 130, 150, 180], [0.170, 0.178, 0.198, 0.262, 0.292, 0.262, 0.200, 0.182, 0.17]); a, b = (43, 142) if sg > 0 else (218, 317)
        k = short_cape("capelet", L, a, b, lift=0.022, mat="plum", folds=9, fold=0.003, flare=0.10, over=0.006, beside=(0.34, 0.12, 0.26), nv=30, nu=260)

        k.hidden = True

        def ktrim(p, c=k):
            c.P = clear(["chest"], c, 0.005); p.cloth(c)
            hem_band(p, c, "hem", 0.034, "m_vine", "bord", lift=0.0022); bind(p, c, "hem", 0.008, 0.005); bind(p, c, "e0", 0.007, 0.004); bind(p, c, "e1", 0.007, 0.004)
        CLOTHS.append((pc, k, ktrim))

    def finish(p):
        q0 = PCS["chest0"] = Piece("chest0"); q0.v, q0.f, q0.w, q0.uv, q0.n = list(p.v), list(p.f), list(p.w), list(p.uv), p.n             # the chest without its collar: the cape lies between
        # --- broad collar, stiff: it stays with the shoulders when the arms come down
        c = mantle_grid("collar", length=COLL, neck=1.594, lift=0.032, arms=True, fold=0.0, flare=0.03, mat="collar", nv=36, nu=170); nv, nu = c.P.shape[:2]; v = np.linspace(1, 0, nv)[:, None]; A = COLL(c.th[0])[None] * v; x = np.abs(c.P[..., 0]); n = outward(c)
        c.P = c.P - n * (0.016 * sstep(0.085, 0.015, A))[..., None]; r = 0.055 + A; t = np.radians(c.th); U = np.dstack([0.5 + r * np.sin(t) / 0.60, 0.5 - r * np.cos(t) / 0.60]); c.UV = np.concatenate([U, U[:, :1]], 1)
        k = (0.80 * sstep(0.06, 0.19, x))[..., None]; sh = np.where(c.P[..., :1] > 0, bone(LeftShoulder=0.62, LeftArm=0.38), bone(RightShoulder=0.62, RightArm=0.38)); c.W = smooth_grid(drop_arms(body.weights(c.P.reshape(-1, 3)).reshape(nv, nu, NB)) * (1 - k) + k * sh, 8, wrap=True); bk = sstep(0.1, -0.5, np.cos(t)); c.P = clear(["chest0"], c, 0.007 + 0.016 * bk + 0.010 * bk * sstep(0.10, 0.19, A), True, soft=2.6); c.N = outward(c)
        plate(p, c, 0.004); hem_band(p, c, "hem", 0.037, "m_vine2", "bord", lift=0.0022); bind(p, c, "hem", 0.010, 0.0065)
        for sg in (1, -1):
            th = sg * 41.0; f = (1 - 0.142 / COLL(np.array([th]))[0]) * (nv - 1), (th % 360) / 360 * nu; o = unit(c.at(*f, c.N)); boss(p, c.at(*f) + o * 0.004, o, UP, 0.036, c.at(*f, c.W), (0, 0), 0.012); p.bead(c.at(*f) + o * 0.016, o, 0.0075, 0.004, c.at(*f, c.W), "plain", seg=12)
        # --- standing collar, open in front
        nv, nu = 9, 60 if FAST else 90; v, a = np.meshgrid(np.linspace(0, 1, nv), np.linspace(0, 1, nu), indexing="ij"); g = 10 + 32 * v ** 1.1; t = g + (360 - 2 * g) * a; fr = np.cos(np.radians(t)); z0 = 1.572 - 0.018 * sstep(0.2, 1, fr); z1 = 1.655 - 0.028 * sstep(0.1, 0.9, fr); z = z0 + (z1 - z0) * v
        r = neckR(t) + 0.0085 + 0.30 * np.maximum(1.612 - z, 0) + 0.16 * np.maximum(z - 1.612, 0); s = Cloth("stand", pol(t, z, r, lambda q: NECK_Y + 0 * np.asarray(q)), np.dstack([np.radians(t) * 0.12, z * 2]), "indigo", None); s.W = smooth_grid(drop_arms(body.weights(s.P.reshape(-1, 3)).reshape(nv, nu, NB)), 6); s.N = outward(s)
        plate(p, s, 0.003); hem_band(p, s, "top", 0.020, "m_vine2", "bord", lift=0.0016)
        for e in ("top", "e0", "e1"):
            bind(p, s, e, 0.007, 0.005)
        # --- medallion on its chain, over the middle band
        w = body.weights(np.array([[0, -0.2, 1.34]]))[0]; w = drop_arms(w); u = np.linspace(-1, 1, 41); xx = 0.086 * u; zz = 1.352 + 0.092 * np.abs(u) ** 1.15; P, _w = face_on(["chest"], xx, zz); P[:, 1] = np.minimum(gaussian_filter1d(P[:, 1], 2), P[:, 1]) - 0.004
        p.chain(P, np.tile([0, -1.0, 0.1], (41, 1)), np.broadcast_to(w, (41, NB)), 0.0070, 0.0018); q, _w = face_on(["chest"], np.zeros(9), 1.322 + np.linspace(-0.026, 0.026, 9)); d = np.polyfit(q[:, 2], q[:, 1], 1)[0]; o = unit([0, -1, d]); boss(p, [0, q[:, 1].min() - 0.004, 1.322], o, UP, 0.031, w, (1, 0), 0.009); p.torus([0, q[:, 1].min() - 0.005, 1.354], [1, 0, 0], 0.005, 0.0014, w)
        p.bead(np.array([0, q[:, 1].min() - 0.004, 1.322]) + o * 0.009, o, 0.007, 0.004, w, "plain", seg=12)
    pc.after = finish; return pc


# ================================================================ BACK
def back():
    pc = PCS["back"] = Piece("f_back_" + O_); H = PchipInterpolator([0, 14, 30, 48, 66, 90], [0.160, 0.185, 0.225, 0.258, 0.284, 0.285])
    c = cape("cape", lambda t: float(H(abs(t - 180))), 113, 247, lift=0.021, mat="cape", folds=10, fold=0.016, widen=1.32, hem_widen=0.30, spread=0.03, web=0.05, neck=1.590, nv=64, nu=250); c.max_off = 0.010; c.hidden = True

    def lay(p):
        # lie on the finished robe: pushed clear of it, and moving with what lies under it below the hips
        P = c.P; Z = P[..., 2]; th = angle_of(P); r0 = np.hypot(P[..., 0], P[..., 1] - cy(Z)); r, W = hit(["legs", "chest0"], th, Z); low = sstep(1.44, 1.38, Z); nd = np.maximum(r + 0.012 - r0, 0) * low; nd = np.maximum(gaussian2(nd, 2.0, 2.5), nd); nd = gaussian2(nd, 1.2, 1.8); P = pol(th, Z, r0 + nd)
        c.P = P; P = clear(["chest0"], c, 0.0055 * sstep(1.30, 1.36, Z), soft=1.2)
        W = gaussian_filter(W, (1.5, 2.5, 0), mode="nearest"); k = sstep(1.12, 0.98, Z)[..., None]; zz = np.linspace(1.05, 1.50, 46); sp = body.weights(pol(np.zeros(46) + 180, zz, np.full(46, 0.12)), body.torso); ix = [i for b, i in body.bi.items() if "Shoulder" in b or "Arm" in b]; sp[:, ix] = 0; sp = gaussian_filter1d(sp / sp.sum(1, keepdims=True), 2.5, axis=0, mode="nearest"); own = np.stack([np.interp(Z, zz, sp[:, i]) for i in range(NB)], -1); h = sstep(1.52, 1.40, Z)[..., None]
        c.P, c.W = P, smooth_grid((c.W * (1 - h) + own * h) * (1 - k) + W * k, 3); nv, nu = P.shape[:2]; m = nu // 2
        s = np.concatenate([np.zeros((nv, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); s = s - s[:, m:m + 1]; s = gaussian_filter1d(s, 2.0, axis=0, mode="nearest"); sgn = -1 if P[nv // 2, -1, 0] < 0 else 1
        c.UV = np.dstack([0.5 - sgn * s / 0.95 * 0.94, np.clip((Z - 0.14) / 1.46, 0.002, 0.998)]); p.cloth(c)      # seen from behind her left is on the left
        for e, l in (("hem", 0.0022), ("e0", 0.0032), ("e1", 0.0032)):
            hem_band(p, c, e, 0.046, "m_vine", "bord", lift=l); bind(p, c, e, 0.010, 0.0055)
        bind(p, c, "top", 0.010, 0.006)

    def discs(p):
        for sg in (1, -1):
            x = sg * 0.128; z = 1.503; q, w = face_on(["back"], [x], [z], True); w = drop_arms(w[0]); c1, _ = face_on(["back", "chest"], x + np.array([-0.02, 0, 0.02, 0, 0]), z + np.array([0, 0, 0, 0.02, -0.02]), True); y = c1[:, 1].max() + 0.003; o = unit([sg * 0.12, 1.0, 0.18]); m = np.array([x, y, z])
            lathe(p, [x, q[0, 1] - 0.002, z], [0, 1, 0], [(0, 0.024), (max(y - q[0, 1], 0.003), 0.024)], w, "shoe"); boss(p, m + o * 0.002, o, UP, 0.036, w, (0, 0), 0.012); p.bead(m + o * 0.014, o, 0.0075, 0.004, w, "plain", seg=12)
            zz = np.linspace(z - 0.03, 1.300, 22); Q, W = face_on(["back"], np.full(22, x), zz, True); W = drop_arms(W); Q[:, 1] = gaussian_filter1d(np.maximum(gaussian_filter1d(Q[:, 1], 3, mode="nearest"), Q[:, 1]), 2, mode="nearest") + 0.0035
            p.ribbon(Q, [0, 1.0, 0.1], W, 0.030, 0.004, "m_strap", "bord", flat=True, tag="strap"); e = Q[-1] + [0, 0.002, -0.026]; oplate(p, e, [0, 1, 0.05], UP, [(-0.55, 0.95), (0.55, 0.95), (0.62, 0.55), (0.88, 0.25), (0.70, -0.18), (0.30, -0.48), (0, -1), (-0.30, -0.48), (-0.70, -0.18), (-0.88, 0.25), (-0.62, 0.55)], 0.030, W[-1], (3, 0), 0.006)
    CLOTHS.append((pc, c, None)); pc.after = lambda p: (lay(p), discs(p)); return pc



# ================================================================ WAIST
def prism(pc, p, down, out, W, L, r, mat="crystal"):
    """six-sided crystal with a point, flat faces"""
    d = unit(down); o = np.asarray(out, float); o = unit(o - (o @ d) * d); s = np.cross(d, o); a = np.radians(np.arange(6) * 60 + 30); R = [np.asarray(p) + d * h + (o * np.cos(a)[:, None] + s * np.sin(a)[:, None]) * q for h, q in ((0, r * 0.86), (L * 0.68, r), (L * 0.70, r * 0.98), (L, r * 0.05))]
    for i in (0, 2):
        for j in range(6):
            k = (j + 1) % 6; V = np.array([R[i][j], R[i][k], R[i + 1][k], R[i + 1][j]]); pc.add(V, [(0, 1, 2, 3)], np.array([(j * 0.16, 0.0), (j * 0.16 + 0.12, 0.0), (j * 0.16 + 0.12, 0.5), (j * 0.16, 0.5)]) + 0.1 * i, mat, W, smooth=False, tag="crystal")


def waist():
    pc = PCS["waist"] = Piece("f_waist_" + O_); CL = ["legs", "chest"]

    def make(p):
        nu = 100 if FAST else 170; th = -180 + 360 * np.arange(nu) / nu; nv = 12; top = per([0, 18, 40, 90, 180], [1.282, 1.262, 1.250, 1.246, 1.250]); bot = per([0, 15, 40, 90, 180], [1.082, 1.094, 1.102, 1.100, 1.106])
        V, T = np.meshgrid(np.linspace(0, 1, nv), th, indexing="ij"); Z = bot(T) + (top(T) - bot(T)) * V; r, _w = hit(CL, T, Z); r = np.maximum(gaussian2(r, 1.0, 2.5, True), r); r = gaussian2(r, 1.0, 1.5, True) + 0.0065; P = pol(T, Z, r); W = smooth_grid(body.weights(P.reshape(-1, 3), body.torso).reshape(nv, nu, NB), 6, wrap=True)
        k = sstep(1.17, 1.10, Z)[..., None]; W = W * (1 - k) + smooth_grid(_w, 6, wrap=True) * k; u = np.abs(th) / 180 * 0.98 + 0.002; UV = np.dstack([np.broadcast_to(np.append(u, u[0]), (nv, nu + 1)), np.concatenate([V, V[:, :1]], 1) * 0.98 + 0.01]); g = Cloth("girdle", P, UV, "girdle", W, wrap=True); g.N = outward(g); plate(p, g, 0.004); bind(p, g, "hem", 0.010, 0.006); bind(p, g, "top", 0.010, 0.006)
        rg = lambda t, z: (lambda q: q)(hit(["waist"] + CL, t, z))
        # brass belt
        nb = 5; V, T = np.meshgrid(np.linspace(0, 1, nb), th, indexing="ij"); Z = 1.150 + 0.044 * V; rb, _w = rg(T, Z); rb = np.broadcast_to(gaussian_filter1d(rb.max(0), 2.0, mode="wrap") + 0.0065, T.shape) + 0.0015 * np.sin(np.pi * V); P = pol(T, Z, rb); W = np.broadcast_to(smooth_grid(body.weights(P.reshape(-1, 3), body.torso).reshape(nb, nu, NB), 6, wrap=True).mean(0), (nb, nu, NB)).copy()
        uu = np.arange(nu + 1) / nu * 2.5 + 0.0625; b = Cloth("belt", P, np.dstack([np.broadcast_to(uu, (nb, nu + 1)), np.broadcast_to(0.503 + 0.119 * np.linspace(0, 1, nb)[:, None], (nb, nu + 1))]), "orn", W, wrap=True); b.N = outward(b); plate(p, b, 0.004)
        at = lambda t, dz=0.0, lift=0.0: (b.at((0.5 + dz / 0.044) * (nb - 1), (t + 180) / 360 * nu) + radial(np.array([t]))[0] * lift, radial(np.array([t]))[0], b.at((nb - 1) / 2, (t + 180) / 360 * nu, b.W))
        q, o, w = at(0.0, lift=0.004); c8 = lambda y: [(np.cos(np.radians(a)) * (0.86 if a % 90 else 1.0), np.sin(np.radians(a)) * (0.86 if a % 90 else 1.0) * y) for a in range(0, 360, 45)]
        oplate(p, q, o, UP, c8(1.16), 0.043, w, (1, 0), 0.010, 0.14); p.bead(q + o * 0.010, o, 0.012, 0.006, w, "plain", seg=14)
        for t in (-33, 33, -104, 104, 180):
            q, o, w = at(t, lift=0.002); oplate(p, q, o, UP, [(0.78, 0), (0, 1.12), (-0.78, 0), (0, -1.12)], 0.030, w, (2, 0), 0.007, 0.18)
        for t in (-58, 58, -82, 82, -140, 140):
            q, o, w = at(t); p.ribbon(np.array([q + UP * k + o * 0.002 for k in np.linspace(-0.029, 0.029, 7)]), o, w, 0.013, 0.006, "plain", flat=True, tag="loop")
        # crossed slanting straps
        L = {}
        for i, sg in enumerate((1, -1)):
            z = 1.082 + sg * 0.040 * np.sin(np.radians(th)) - 0.006 * np.cos(np.radians(th)); rs = np.max([hit(CL + (["waist"] if i else []), th, z + d)[0] for d in (-0.012, 0, 0.012)], 0); ws = hit(CL, th, z)[1]; rs = np.maximum(gaussian_filter1d(rs, 2.0, mode="wrap"), rs); rs = gaussian_filter1d(rs, 1.2, mode="wrap") + 0.0045; ws = gaussian_filter1d(ws, 2.5, axis=0, mode="wrap")
            Q = pol(th, z, rs); p.ribbon(Q, radial(th), ws, 0.027, 0.005, "m_strap", "bord", seg=10, closed=True, flat=True, tag="belt")
            j = int(np.argmin(np.abs(th - sg * 24))); boss(p, Q[j] + radial(th)[j] * 0.003, radial(th)[j], UP, 0.0095, ws[j], (0, 1), 0.004)
        ALL = CL + ["waist"]

        def hang(t, z0, z1, gap=0.004, names=CL, n=24):
            """a path straight down the clothes at angle t"""
            z = np.linspace(z0, z1, n); r, w = hit(names, np.full(n, float(t)), z); r = np.maximum(gaussian_filter1d(r, 2, mode="nearest"), r) + gap; r[0] = max(r[0], r[1]); return pol(np.full(n, float(t)), z, r), np.tile(radial(np.array([float(t)])), (n, 1)), gaussian_filter1d(w, 2, axis=0, mode="nearest")
        R1, R2 = 0.0085, 0.0021
        for t, z1, L, r in ((-44, 0.985, 0.095, 0.0135), (-60, 0.930, 0.110, 0.0145)):         # crystals in brass caps
            Q, O, W = hang(t, 1.148, z1, 0.010, ALL); p.chain(Q, O, W, R1, R2); e, o = Q[-1], O[-1]; w = hang(t, z1 - 0.03, z1 - 0.10)[2].mean(0); e = hang(t, z1, z1 - L - 0.03)[0].max(0) * 0 + pol(np.array([t]), np.array([z1]), np.array([hit(CL, np.full(8, t), np.linspace(z1, z1 - L - 0.03, 8))[0].max() + r * 1.05]))[0]
            lathe(p, e, DOWN, [(-0.004, 0.002), (-0.002, r * 0.40), (0.004, r * 0.42), (0.008, r * 0.95), (0.012, r * 1.16), (0.017, r * 1.02), (0.024, r * 1.10), (0.036, r * 1.12), (0.038, r * 1.26), (0.043, r * 1.26), (0.044, r * 0.9)], w, "engr", 20); prism(p, e + DOWN * 0.040, DOWN, o, w, L, r); p.torus(e + UP * 0.006, np.cross(UP, o), 0.0055, 0.0016, w)
        t = -78; Q, O, W = hang(t, 1.146, 0.985, 0.009, ALL); p.chain(Q, O, W, R1, R2); w = hang(t, 0.96, 0.86)[2].mean(0); rr = hit(CL, np.full(8, t), np.linspace(0.98, 0.84, 8))[0].max(); e = pol(np.array([t]), np.array([0.985]), np.array([rr + 0.016]))[0]; o = O[0]       # pointed case
        lathe(p, e, DOWN, [(0, 0.004), (0.006, 0.016), (0.012, 0.023), (0.030, 0.025), (0.034, 0.027), (0.040, 0.027), (0.041, 0.022)], w, "engr", 24, 0.62, o); lathe(p, e, DOWN, [(0.038, 0.022), (0.070, 0.0235), (0.100, 0.021), (0.128, 0.012), (0.142, 0.002)], w, "shoe", 24, 0.62, o); boss(p, e + DOWN * 0.080 + o * 0.0135, o, UP, 0.010, w, (0, 1), 0.003)
        # her left: a strap with the star amulet, a medal, three corked vials in a band
        Q, O, W = hang(45, 1.146, 0.965, 0.0065, ALL); p.ribbon(Q, O, W, 0.016, 0.004, "m_strap", "bord", flat=True, tag="strap"); boss(p, Q[9] + O[9] * 0.002, O[9], UP, 0.010, W[9], (0, 1), 0.003); w = hang(45, 0.95, 0.89)[2].mean(0); q = Q[-1] + DOWN * 0.034; o = unit(O[-1] + UP * 0.10); q = pol(np.array([45.0]), np.array([q[2]]), np.array([hit(CL, np.full(7, 45.0), q[2] + np.linspace(-0.03, 0.03, 7))[0].max() + 0.005]))[0]
        p.torus(Q[-1] + DOWN * 0.002 + O[-1] * 0.004, np.cross(UP, o), 0.007, 0.0018, w); oplate(p, q, o, UP, [(np.cos(np.radians(a + 30)), np.sin(np.radians(a + 30))) for a in range(0, 360, 60)], 0.031, w, (2, 1), 0.008, 0.12); p.bead(q + o * 0.008, o, 0.0105, 0.005, w, "crystal" if "crystal" in ROW else "plain", seg=16)
        Q, O, W = hang(62, 1.146, 1.085, 0.0065, ALL, 10); p.ribbon(Q, O, W, 0.013, 0.004, "m_strap", "bord", flat=True, tag="strap"); q = hit(ALL, np.full(5, 62.0), 1.060 + np.linspace(-0.02, 0.02, 5))[0].max(); boss(p, pol(np.array([62.0]), np.array([1.060]), np.array([q + 0.005]))[0], O[0], UP, 0.022, W[-1], (0, 1), 0.005)
        rr = hit(CL, np.full(9, 80.0), np.linspace(1.01, 0.89, 9))[0].max(); wv = hang(80, 1.0, 0.92)[2].mean(0); C = []
        for t, dz in ((74.0, 0.0), (81.0, 0.010), (88.0, 0.004)):
            Q, O, W = hang(t, 1.146, 1.024 + dz, 0.0065, ALL, 10); p.ribbon(Q, O, W * 0 + np.linspace(0, 1, 10)[:, None] * wv + np.linspace(1, 0, 10)[:, None] * W[0], 0.007, 0.004, "m_strap", "bord", flat=True, tag="strap"); zv = 1.012 + dz - np.array([0.0, 0.108]); rv = [hit(CL, np.full(3, t), z_ + np.array([-0.01, 0, 0.01]))[0].max() + 0.0155 for z_ in zv]; e = pol(np.full(2, t), zv, np.array(rv)); ax = unit(e[1] - e[0]); rr = 0.0145; Hh = 0.108
            lathe(p, e[0], ax, [(Hh, 0.001), (Hh, rr * 0.72), (Hh * 0.95, rr * 0.95), (Hh * 0.6, rr), (Hh * 0.2, rr), (Hh * 0.10, rr * 0.62), (0.004, rr * 0.55), (0, rr * 0.72), (-0.004, rr * 0.72), (-0.005, rr * 0.3)], wv, "vial", 20, 1.0, O[0]); lathe(p, e[0], -ax, [(-0.002, rr * 0.5), (0.011, rr * 0.6), (0.0125, rr * 0.45), (0.0125, 0.0005)], wv, "cork", 12, 1.0, O[0]); C.append(e.mean(0))
        C = np.array(C); m = C.mean(0); a = np.arange(30) / 30 * 2 * np.pi; o = radial(np.array([81.0]))[0]; s = np.cross(UP, o); hw = np.abs((C - m) @ s).max() + 0.017
        for z_ in (0.972, 0.955):
            sq = lambda y: np.sign(y) * np.abs(y) ** 0.7; q = m * [1, 1, 0] + UP * z_ + s * (sq(np.cos(a)) * hw)[:, None] + o * (sq(np.sin(a)) * 0.0175)[:, None]; p.ribbon(q, o * np.sin(a)[:, None] + s * np.cos(a)[:, None], wv, 0.010, 0.0035, "m_strap", "bord", closed=True, tag="tie")
        # two fine chains with medals over the tabard, a third medal on a single chain
        def front(x, z, gap):
            P, W = face_on(CL + ["waist"], x, z); y = np.minimum(gaussian_filter1d(P[:, 1], 2, mode="nearest"), P[:, 1]); P[:, 1] = y - gap; return P, gaussian_filter1d(W, 2, axis=0, mode="nearest")
        u = np.linspace(-1, 1, 51); F = np.array([0, -1.0, 0.05])
        for hx, zt, zl, rc, cell in ((0.056, 1.092, 1.010, 0.0165, (1, 1)), (0.064, 1.085, 0.880, 0.0260, (1, 1))):
            P, W = front(hx * u, zl + (zt - zl) * np.abs(u) ** 1.12, 0.0035); p.chain(P, np.tile(F, (51, 1)), W, 0.0052, 0.0014); q, w = face_on(CL, np.zeros(7), zl - rc * 1.25 + np.linspace(-rc, rc, 7)); y = q[:, 1].min() - 0.004; w = w.mean(0); boss(p, [0, y, zl - rc * 1.25], F, UP, rc, w, cell, 0.004); p.torus([0, y, zl - rc * 0.12], [1, 0, 0], rc * 0.22, 0.0012, w)
        P, W = front(np.full(20, 0.053), np.linspace(1.075, 0.925, 20), 0.003); p.chain(P, np.tile(F, (20, 1)), W, 0.0045, 0.0012); q, w = face_on(CL, np.full(5, 0.053), 0.910 + np.linspace(-0.012, 0.012, 5)); boss(p, [0.053, q[:, 1].min() - 0.004, 0.909], F, UP, 0.0135, w.mean(0), (0, 1), 0.004)
    pc.after = make; return pc


# ================================================================ HEAD
def head():
    pc = PCS["head"] = Piece("f_head_" + O_); K = PchipInterpolator; nv, nu = (46, 44) if FAST else (64, 64); v = np.linspace(0, 1, nv)
    # the face edge E and the seam S over the crown, both from the bottom (0) to the peak in front (1); cloth between them bulges out to the half width X
    kE = [0, 0.10, 0.22, 0.36, 0.52, 0.68, 0.82, 0.92, 1.0]; E = np.column_stack([K(kE, q)(v) for q in ([0.003, 0.054, 0.099, 0.114, 0.102, 0.083, 0.057, 0.029, 0.0], [-0.176, -0.176, -0.166, -0.155, -0.150, -0.153, -0.163, -0.173, -0.180], [1.578, 1.590, 1.622, 1.676, 1.742, 1.802, 1.856, 1.890, 1.905])])
    kS = [0, 0.12, 0.26, 0.42, 0.56, 0.70, 0.82, 0.92, 1.0]; S = np.column_stack([0 * v] + [K(kS, q)(v) for q in ([0.092, 0.112, 0.114, 0.110, 0.094, 0.050, -0.020, -0.105, -0.180], [1.592, 1.640, 1.708, 1.782, 1.852, 1.918, 1.950, 1.940, 1.905])])
    X = K([0, 0.10, 0.22, 0.36, 0.52, 0.68, 0.82, 0.92, 1], [0.130, 0.152, 0.158, 0.148, 0.129, 0.106, 0.072, 0.036, 0.0])(v); u = np.linspace(0, 1, nu); zs = lambda a: E[:, 2] * (1 - a) + S[:, 2] * a
    kn = np.array([0, 0.24, 0.55, 0.80, 1.0]); yy = lambda a: E[:, 1] * (1 - a) + S[:, 1] * a
    G = np.stack([E, np.column_stack([E[:, 0] * 0.16 + X * 0.84, yy(0.11), zs(0.16)]), np.column_stack([X, yy(0.52), zs(0.52)]), np.column_stack([X * 0.72, yy(0.86), zs(0.80)]), S]); half = K(kn, G, axis=0)(u).transpose(1, 0, 2)
    A, V = np.meshgrid(u, v); fall = np.sin(np.pi * A) * np.sin(np.pi * np.clip(V, 0, 1)) ** 0.5; out = {}
    drape = 0.0045 * np.sin(2 * np.pi * (2.6 * A + 0.5 * V)) * sstep(0.95, 0.6, V) * fall + 0.010 * np.sin(2 * np.pi * (V * 6.2 - 0.9 * A)) * sstep(0.35, 0.75, A) * sstep(0.48, 0.10, V) * sstep(0, 0.06, V)                # hanging folds at the sides, soft rolls at the back of the neck
    def wt(P):
        t = sstep(1.690, 1.600, P[..., 2])[..., None]; return bone(Head=1.0) * (1 - t) + bone(Neck=0.45, Spine2=0.55) * t
    for sg in (1, -1):
        c = Cloth("hood", half * [sg, 1, 1], np.dstack([(A * 0.30 + 0.02) * 2, V * 0.62 * 2]), "hoodc", None); n = c.normals(lambda P: P - np.array([0, -0.04, 1.75])); c.P = c.P + n * drape[..., None]
        d, m, _q = B.signed(body.bvh, c.P.reshape(-1, 3)); c.P = (c.P.reshape(-1, 3) + m * np.clip(0.012 - d, 0, 0.03)[:, None]).reshape(c.P.shape); c.P[:, -1, 0] = 0; c.P[-1] = c.P[-1].mean(0); c.W = wt(c.P); pc.cloth(c); n = c.normals(lambda P: P - np.array([0, -0.04, 1.75])); I = c.P - n * 0.005; I[:, -1, 0] = 0; pc.cloth(Cloth("hood_in", I, c.UV, "hoodc", c.W), flip=True)
        # embroidered border inside the bound edge: a strip of the hood itself
        w_ = 0.034; L = np.concatenate([np.zeros((nv, 1)), np.cumsum(np.linalg.norm(np.diff(c.P, axis=1), axis=2), 1)], 1); r = nv - 1; g = np.array([np.interp(np.linspace(0.004, w_, 6), L[i], np.arange(nu)) for i in range(r)]); J = np.arange(r)[:, None] * np.ones(6); Q = c.at(J, g) + c.at(J, g, n) * 0.0022; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q[:, 3], axis=0), axis=1))])
        a, b = ROW["m_vine"][:2]; pc.cloth(Cloth("hood_band", Q, np.dstack([s[:, None] / (w_ / 0.125) * np.ones(6), np.broadcast_to(np.linspace(a, b, 6), (r, 6))]), "bord", c.at(J, g, c.W))); out[sg] = c
        e = c.P[:, 0] - 0.0025 * n[:, 0]; pc.ribbon(e, n[:, 0], c.W[:, 0], 0.0095, 0.0085, "m_bind", "bord", tag="edge")
    c = out[1]; q = c.P[:, -1]; o = np.column_stack([0 * v, np.gradient(q[:, 2]), -np.gradient(q[:, 1])]); o = unit(o * np.sign((o * (q - [0, -0.04, 1.75])).sum(1))[:, None]); r = int(nv * 0.72); pc.ribbon(q[:r] - o[:r] * 0.001, o[:r], c.W[:r, -1], 0.004, 0.004, "m_strap", "bord", tag="seam"); pc.ribbon(q[r - 1:-1] + o[r - 1:-1] * 0.0006, o[r - 1:-1], c.W[r - 1:-1, -1], 0.012, 0.0035, "m_strap", "bord", flat=True, tag="seam")
    # neck folds: a soft yoke running out from under the hood onto the shoulders
    f = per([0, 40, 90, 140, 180], [0.092, 0.080, 0.078, 0.086, 0.100]); y = mantle_grid("yoke", length=f, neck=per([0, 30, 70, 180], [1.568, 1.585, 1.606, 1.606]), lift=0.034, arms=True, fold=0.0, flare=0.0, mat="hoodc", nv=26, nu=130); a, b = y.P.shape[:2]; w = np.linspace(1, 0, a)[:, None]; t = np.radians(y.th); n = outward(y)
    y.P = y.P + n * ((0.013 * np.sin(2 * np.pi * (1.35 * w + 0.12 * np.sin(2 * t))) * sstep(1.0, 0.75, w) * sstep(0, 0.12, w) - 0.014 * sstep(0.72, 1.0, w)))[..., None]; y.P = clear(["chest"], y, 0.006, True); y.W = smooth_grid(drop_arms(body.weights(y.P.reshape(-1, 3)).reshape(a, b, NB)), 6, wrap=True); y.N = outward(y); plate(pc, y, 0.005); bind(pc, y, "hem", 0.008, 0.006)
    return pc


# ================================================================ HANDS
def hands(sg):
    s = SIDE[sg]; pc = Piece(f"f_hands_{O_}.{'L' if sg > 0 else 'R'}"); th = body.mask([s + f"HandThumb{i}" for i in (1, 2, 3, 4)]); t2, t3 = body_joint(s + "HandThumb2"), body_joint(s + "HandThumb3"); k1 = body_joint(s + "HandMiddle1"); k2 = body_joint(s + "HandMiddle2"); d = unit(t3 - t2); own = body.V[:, 0] * sg > 0.60; cut = k1 + (k2 - k1) * 0.42
    log("hand joints", np.round(k1, 3), np.round(k2, 3), np.round(t2, 3), np.round(t3, 3))
    T = skin_layer(pc, "glove", lambda V: own & (th < 0.60), [(cut, unit((k2 - k1) * [1, 0.35, 0])), ((sg * 0.655, 0, 0), (-sg, 0, 0))], lift=0.0026, smooth=2, tag="glove"); U = skin_layer(pc, "glove", lambda V: own & (th > 0.25), [(t2 + (t3 - t2) * 0.72, d)], lift=0.0030, smooth=2, tag="thumb")
    for V, N, F, W in (T, U):
        for l in loops(F)[:5]:
            q = V[l]
            if len(l) < 9 or (F is U[2] and ((q - t2) @ d).mean() < 0.004) or (F is T[2] and ((q.mean(0) - cut) @ unit(k2 - k1)) < -0.010):
                continue
            pc.ribbon(q, N[l], W[l], 0.0042, 0.0028, "m_strap", "bord", seg=6, closed=True, tag="hem")
    g = limb_grid("bracer", "arm", sg, 0.703, 0.482, lambda V, PH: 0.0100 + 0.0085 * V ** 1.5, "tooled", nv=22, nu=60); w = bone(**{s + "ForeArm": 1.0}); k = sstep(0.690, 0.735, np.abs(g.P[..., 0]))[..., None]; g.W = np.broadcast_to(w, g.W.shape).copy() * (1 - 0 * k); g.N = outward(g); plate(pc, g, 0.0035)
    for e, wd in (("hem", 0.010), ("top", 0.012)):
        bind(pc, g, e, wd, 0.0065)
    for v in (0.24, 0.72):
        band(pc, g, v, 0.015, 0.002, u0=0.0, span=1.0, buckle_at=0.33)
    # engraved brass plate along the outer side, its upper corner drawn to a point; a small one over the back of the hand
    armor_plate(pc, g, lambda q: 0.10 + 0.10 * abs(2 * q - 1), lambda q: 0.90 + 0.12 * (1 - abs(2 * q - 1)), lambda t: -0.115 - 0.045 * t, lambda t: 0.115 + 0.045 * t, 0.0075, "engr", 0.0035, w, bulge=0.003, ridge=0.004, lip=0.008, rim=0.0075, name="plate", nv=17, nu=17)
    h = limb_grid("handplate", "arm", sg, 0.748, 0.690, 0.007, "engr", nv=10, nu=60); wh = bone(**{s + "Hand": 1.0}); armor_plate(pc, h, lambda q: 0.05 + 0.40 * abs(2 * q - 1), 0.98, -0.095, 0.095, 0.0035, "engr", 0.003, wh, bulge=0.002, rim=0.006, name="hand", nv=9, nu=13)
    return pc


# ================================================================ FEET
def feet(sg):
    pc = Piece(f"f_feet_{O_}.{'L' if sg > 0 else 'R'}"); V, N, F = boot(pc, sg, 0.150, "shoe", "solem", lift=0.0060, close=0.018)
    for i, (t, *_r) in enumerate(pc.tag):
        if t == "sole":
            pc.v[i] = np.where(pc.v[i][:, 2:] < 0.003, pc.v[i] - [0, 0, 0.005], pc.v[i])
    W = body.weights(V); l = max(loops(F), key=lambda l: V[l][:, 2].mean()); pc.ribbon(V[l], N[l], W[l], 0.007, 0.006, "strap", closed=True, tag="collar")
    bv = BVHTree.FromPolygons(V.tolist(), [tuple(int(i) for i in f) for f in F]); m = V[V[:, 2] < 0.06]; toe = m[np.argmin(m[:, 1])]; an = body_joint(SIDE[sg] + "Foot"); Q, O = [], []           # seams: across the vamp, and round the heel
    for a in np.linspace(-82, 82, 34):
        y = toe[1] + 0.105 - 0.030 * np.cos(np.radians(a)) ** 2 + 0.030 * np.sin(np.radians(a)) ** 4; cx = np.interp(y, [toe[1], an[1]], [toe[0], an[0]]); o = np.array([cx, y, 0.028]); d = np.array([np.sin(np.radians(a)), 0, np.cos(np.radians(a))]); h = bv.ray_cast(Vector(o + d * 0.15), Vector(-d), 0.15)
        if h[0] is not None:
            Q.append(np.array(h[0]) + np.array(h[1]) * np.sign(np.dot(h[1], d)) * 0.0006); O.append(d)
    Q, O = np.array(Q), np.array(O); Q = np.column_stack([gaussian_filter1d(Q[:, i], 1, mode="nearest") for i in range(3)]); pc.ribbon(Q, O, body.weights(Q), 0.0042, 0.0026, "strap", seg=6, tag="seam"); return pc


run("mage_tier_3", [("legs", legs), ("chest", chest), ("back", back), ("waist", waist), ("head", head), ("hands", hands), ("feet", feet)],
    ["trim", "plum", "indigo", "hoodc", "violet", "cape", "collar", "tabard", "robe", "under", "bord", "girdle", "tooled", "orn", "engr", "shoe", "solem", "glove", "cork", "crystal", "vial"])
