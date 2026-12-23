"""Female healer: hooded cape, green robe with embroidered tabard, wine over-panels, belts with a healer's kit, fingerless gloves, boots.
blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/healer.py -- --fast      (all slots in ONE process: the waist lies on the solved skirt)"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *
import gear as G
import parts
from mathutils.bvhtree import BVHTree
from scipy.ndimage import grey_closing

parts.ROW["hb"] = (0.0, 1.0, 0.0625); parts.ROW["lth"] = (0.30, 0.36, 0.055)      # leather braid; plain leather strap
smooth1 = lambda P, s: np.column_stack([gaussian_filter1d(P[:, i], s, mode="nearest") for i in range(P.shape[1])])
bell = lambda x, a, b, c, d: sstep(a, b, x) * sstep(d, c, x)


def lstrap(pc, P, O, W, width=0.024, thick=0.0034, mat="leather", tag="lstrap", taper=None):
    pc.ribbon(P, unit(O), W, width, thick, "lth", mat, seg=8, flat=True, tag=tag, taper=taper)


def mesh_of(pc):
    return np.vstack(pc.v), [list(f) for f in pc.f]


def bvh_of(*meshes):
    V, F, k = [], [], 0
    for v, f in meshes:
        V.append(v); F += [[int(i) + k for i in q] for q in f]; k += len(v)
    return BVHTree.FromPolygons(np.vstack(V).tolist(), F)


# ================================================================ the skirt every layer below the waist is cut from
ZT, ZB = 1.185, 0.150
nU, nV = (132, 46) if FAST else (220, 80)
sTH = np.arange(nU) * 360 / nU - 180; sZ = np.linspace(ZB, ZT, nV)


def make_skirt():
    Z, T = np.meshgrid(sZ, sTH, indexing="ij"); r = skirtR(T, Z) + 0.002; r = np.maximum.accumulate(r[::-1], axis=0)[::-1]; r = gaussian_filter(r, (1.0, 1.2), mode=("nearest", "wrap")); a = np.radians(T); x = r * np.sin(a)
    amp = np.interp(Z, [0.12, 0.4, 0.75, 1.0, 1.10], [0.030, 0.024, 0.0135, 0.0040, 0.0]); mid = 1 - 0.78 * np.exp(-(x / 0.115) ** 4)
    f = 0.75 * pipe(13 * a + 0.8 * np.sin(3 * a + 1.5 * Z) + 0.5 * np.sin(5 * a - 1.1 * Z + 1)) + 0.35 * np.sin(5 * a + 0.7 + 0.5 * np.sin(2 * Z)); r = r + amp * mid * (0.9 + f)
    x = r * np.sin(a); s = np.clip(x / np.where(np.cos(a) > 0, 0.125, 0.170), -1, 1); s = np.sin(s * np.pi / 2)[..., None]; W = skirtW(T, Z, 1) * (1 + s) / 2 + skirtW(T, Z, -1) * (1 - s) / 2
    uv = np.dstack([np.broadcast_to(np.arange(nU + 1) / nU, (nV, nU + 1)), np.broadcast_to(((sZ - 0.08) / 1.12)[:, None], (nV, nU + 1))])
    c = Cloth("skirt", pol(T, Z, r), uv, "h_skirt", W, wrap=True, margin=0.006, weight_fix=0.10, pin_curve=sstep(1.17, 1.05, sZ)); c.max_off, c.sigma = 0.008, 6.0
    c.cut = (np.abs(x) < 0.078)[:-1] & (Z[:-1] > 0.262) & (Z[:-1] < 1.08) & (np.abs(np.roll(x, -1, 1)) < 0.078)[:-1]; return c      # open behind both tabards, or it comes through them in the run


S = make_skirt()


def onS(T, Z, lay=0.0):
    """points, normals, weights on the (solved) skirt at angle T and height Z, lay metres outside it"""
    T, Z = np.broadcast_arrays(np.asarray(T, float), np.asarray(Z, float)); fu = (T + 180) / 360 * nU; fv = np.clip((Z - ZB) / (ZT - ZB) * (nV - 1), 0, nV - 1.001)
    n = getattr(S, "sn", None)
    if n is None or S.snP is not S.P or getattr(S, "sk", 0) != S.P.sum():
        n = unit(gaussian_filter(outward(S), (1.5, 2.0, 0), mode=("nearest", "wrap", "nearest"))); S.sn, S.snP, S.sk = n, S.P, S.P.sum()
    P, N = S.at(fv, fu), unit(S.at(fv, fu, n)); P = P + N * np.asarray(lay)[..., None] if np.ndim(lay) else P + N * lay; P[..., 2] += np.minimum(Z - ZB, 0); return P, N, S.at(fv, fu, S.W)


def thx(x, z, back=False):
    """angle at which the skirt is x metres from the middle, in front or behind"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); out = np.zeros(x.shape); t = np.linspace(-80, 80, 81)
    for i in np.ndindex(x.shape):
        tt = t + (180 if back else 0); X = np.maximum.accumulate(onS_x(tt, z[i]) * (-1 if back else 1)); X = X + np.arange(81) * 1e-7; q = np.interp(x[i] * (-1 if back else 1), X, tt); out[i] = q
    return (out + 180) % 360 - 180


def onS_x(t, z):
    fu = ((t + 180) % 360) / 360 * nU; fv = np.full(len(t), np.clip((z - ZB) / (ZT - ZB) * (nV - 1), 0, nV - 1.001)); return S.at(fv, fu)[:, 0]


def lay_x(name, x0, x1, hem, top, lay, mat, back=False, nx=13, nz=None, uv=None):
    """panel hanging on the skirt between the plumb lines x0 and x1"""
    nz = nz or (34 if FAST else 60); a = np.linspace(0, 1, nx); Z = hem + (top - hem) * np.linspace(0, 1, nz)[:, None] * np.ones(nx); X = x0 + (x1 - x0) * a[None] * np.ones((nz, 1))
    P, N, W = onS(thx(X, Z, back), Z, lay * (0.55 + 0.45 * sstep(1.16, 1.02, Z))); U = uv(X, Z); return Cloth(name, P, U, mat, W)


TAB = lambda X, Z: np.dstack([(X + 0.11) / 0.22, (Z - 0.215) / 1.32]); TABB = lambda X, Z: np.dstack([(0.11 - X) / 0.22, (Z - 0.215) / 1.32])
HW = 0.104


def legs():
    pc = Piece("f_legs_healer")
    skin_layer(pc, "wool", lambda V: (V[:, 2] > 0.14) & (V[:, 2] < 1.17) & (np.abs(V[:, 0]) < 0.26), [((0, 0, 0.17), (0, 0, -1)), ((0, 0, 1.155), (0, 0, 1))], lift=0.0060, extra=lambda V, N, e=run_extra(0.0060, 0.0050, 0.013): e(V, N) * sstep(1.10, 1.02, V[:, 2]), uv=leg_uv, period=0.55, under=False, tag="leggings")

    def trim(p):
        ragged_hem(p, S, depth=0.030, step=0.010, tear=0.085, seed=4)
        T = np.linspace(-180, 180, 90, endpoint=False); q, n, w = onS(T, 1.180, 0.0015); p.ribbon(q, n, w, 0.022, 0.004, "lth", "wool", closed=True, flat=True, tag="waistband")
        # wine over-panel on her left, from under the front strip to under the back tabard
        th = np.linspace(26, 166, 34 if FAST else 60); v = np.linspace(0, 1, 26 if FAST else 44)[:, None]; hem = 0.700 + 0.022 * sstep(40, 150, th) + 0.006 * np.sin(th / 11.0); Z = hem + (1.175 - hem) * v; T = np.broadcast_to(th, Z.shape)
        P, N, W = onS(T, Z, 0.0042); L = np.radians(th - th[0]) * 0.24 / 0.46; c = Cloth("wine_side", P, np.dstack([np.broadcast_to(L, Z.shape), (Z - hem + 0.03) / 0.92]), "h_wine", W); p.cloth(c); ragged_hem(p, c, depth=0.032, step=0.009, tear=0.07, seed=8)
        for sg in (1, -1):
            c = lay_x("wine_strip", sg * 0.088, sg * 0.134, 0.305, 1.175, 0.0078, "h_wine", nx=6, uv=lambda X, Z: np.dstack([X * 2.2 + 0.4, (Z - 0.29) / 0.92])); p.cloth(c); ragged_hem(p, c, depth=0.016, step=0.007, tear=0.05, seed=12 + sg)
        for back, mat, u in ((False, "h_tab", TAB), (True, "h_tabb", TABB)):
            c = lay_x("tabard", -HW, HW, 0.232, 1.175, 0.0118, mat, back, uv=u); p.cloth(c); ragged_hem(p, c, depth=0.017, step=0.007, tear=0.06, seed=21 + back)
    CLOTHS.append((pc, S, trim)); return pc


# ================================================================ robe top
BNA = G._BV[False]                                                 # the body without head and arms


def field(back, x, z):
    """depth of the torso in front (or behind) at (x, z), hollows bridged, as metres along the view direction"""
    s = 1 if back else -1; H = np.full((len(z), len(x)), np.nan)
    for i, zz in enumerate(z):
        for j, xx in enumerate(x):
            h = body.ray(BNA, np.array([xx, s * 0.5, zz]), np.array([0, -s, 0.0]), 0.6); H[i, j] = np.nan if h is None else h[1] * s
        m = np.isfinite(H[i]); H[i] = np.interp(x, x[m], H[i][m])
    dz, dx = z[1] - z[0], x[1] - x[0]; C = grey_closing(H, size=(max(1, int(0.07 / dz)), max(1, int(0.13 / dx))), mode="nearest"); k = bell(z, 1.215, 1.27, 1.43, 1.49)[:, None]; C = H * (1 - k) + C * k; return np.maximum(gaussian_filter(C, 1.5, mode="nearest"), H)


CHEST, CAPE = {}, {}


def chest():
    pc = CHEST["pc"] = Piece("f_chest_healer"); mid = lambda V: np.exp(-(V[:, 0] / 0.115) ** 6)

    def loose(V, N):
        a = np.degrees(np.arctan2(V[:, 0], -(V[:, 1] - cy(V[:, 2])))); k = bell(V[:, 2], 1.20, 1.27, 1.33, 1.42) * (1 - mid(V)); return 0.001 + k * (0.010 + 0.0035 * np.sin(np.radians(a) * 11 + 6 * V[:, 2])) + 0.002 * sstep(1.21, 1.26, V[:, 2])
    neck = lambda V: ~((np.hypot(V[:, 0], V[:, 1] + 0.028) < 0.070) & (V[:, 2] > 1.555))
    skin_layer(pc, "wool", lambda V: (V[:, 2] > 1.09) & (V[:, 2] < 1.625) & (np.abs(V[:, 0]) < 0.225) & neck(V), [((0, 0, 1.108), (0, 0, -1)), ((0.200, 0, 0), (1, 0, 0)), ((-0.200, 0, 0), (-1, 0, 0))], lift=0.0055, smooth=7, extra=loose, uv=torso_uv, period=1.0, tag="robe")
    T = np.linspace(-180, 180, 90, endpoint=False); pc.ribbon(pol(T, 0 * T + 1.112, hipR(T, 0 * T + 1.112) + 0.0065), radial(T), hipW(T, 0 * T + 1.112), 0.012, 0.004, "lth", "wool", closed=True, flat=True, tag="robe_hem")
    for sg in (1, -1):
        def full(V, N, sg=sg):
            x = np.abs(V[:, 0]); u = np.clip((1.525 - V[:, 2]) / 0.05, 0, 1) * sstep(0.32, 0.22, x); a = np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.512); L = np.interp(x, [0.17, 0.25, 0.36, 0.44, 0.50], [0.0025, 0.008, 0.013, 0.017, 0.019])
            return L * (1 - 0.8 * u) + 0.0035 * sstep(0.30, 0.42, x) * np.sin(x * 150 + 2.4 * np.sin(a + sg) + 1.2 * a) + 0.0025 * sstep(0.2, 0.3, x) * np.sin(7 * a + 14 * x)
        skin_layer(pc, "wool", lambda V: (V[:, 0] * sg > 0.16) & (V[:, 0] * sg < 0.53) & (V[:, 2] > 1.36), [((sg * 0.180, 0, 0), (-sg, 0, 0)), ((sg * 0.503, 0, 0), (sg, 0, 0))], lift=0.0065, smooth=6, extra=full, uv=arm_uv, period=0.28, tag="sleeve")
        # cream undersleeve, wrinkled, close at the wrist where the glove takes over
        skin_layer(pc, "linen", lambda V: (V[:, 0] * sg > 0.44) & (V[:, 0] * sg < 0.71) & (V[:, 2] > 1.36), [((sg * 0.462, 0, 0), (-sg, 0, 0)), ((sg * 0.684, 0, 0), (sg, 0, 0))], lift=0.0032, smooth=4,
                   extra=lambda V, N, sg=sg: sstep(0.645, 0.61, np.abs(V[:, 0])) * (0.0060 + 0.0026 * np.sin(np.abs(V[:, 0]) * 230 + 2.2 * np.sin(np.arctan2(V[:, 1] + 0.035, V[:, 2] - 1.51) + sg))), uv=arm_uv, period=0.28, tag="undersleeve")
        c = limb_grid("cuff", "arm", sg, lambda p: 0.482 + 0.006 * np.cos(np.radians(p - 60)), lambda p: 0.560 + 0.007 * np.cos(np.radians(p + 50)), lambda v, p: 0.0315 + 0.0055 * np.sin(np.pi * np.clip(v * 1.1, 0, 1)) + 0.0022 * np.sin(np.radians(p) * 5 + 3 * v), "h_cuff", nv=16)
        c.W = 0.35 * c.W + 0.65 * bone(**{SIDE[sg] + "ForeArm": 1.0}); plate(pc, c, 0.0065)
        q = c.P[-1] * 0.985 + c.P[-1].mean(0) * 0.015; pc.ribbon(c.P[int(len(c.P) * 0.86)] + outward(c)[int(len(c.P) * 0.86)] * 0.0002, outward(c)[int(len(c.P) * 0.86)], c.W[int(len(c.P) * 0.86)], 0.0035, 0.0022, "lth", "h_cuff", closed=True, tag="cuff_seam")
    # standing linen collar, open in front
    v = np.linspace(0, 1, 9); n = 60; f = np.linspace(0, 1, n); ax = np.array([0, -0.036, 0]); ZC = 1.548 + v[:, None] * (0.090 + 0.012 * (0.5 - 0.5 * np.cos(2 * np.pi * f))[None]); e = 9 + 17 * v[:, None]; TC = e + (360 - 2 * e) * f[None]; r = np.zeros(ZC.shape)
    for i in np.ndindex(r.shape):
        def rr(z):
            q = body.ring(body.bvh, ax + [0, 0, z], [TC[i]], 0.13)[0]; return q if np.isfinite(q) else 0.05
        r[i] = min(rr(ZC[i]), rr(1.632) + 0.004 + 0.45 * max(0, 1.632 - ZC[i]))
    r = np.maximum(gaussian_filter(r, (1.0, 2.0), mode="nearest"), r * 0.985) + 0.0115 - 0.0045 * sstep(0, 0.5, v)[:, None] + 0.0045 * v[:, None]; under = bvh_of(mesh_of(pc)); need = r.copy()
    for i in np.ndindex(r.shape):                                  # outside the robe's neck, wherever that lies
        d = np.array([np.sin(np.radians(TC[i])), -np.cos(np.radians(TC[i])), 0]); h = under.ray_cast(Vector(ax + [0, 0, ZC[i]] + d * (r[i] + 0.022)), Vector(-d), 0.022)
        if h[0] is not None and h[1].dot(Vector(d)) > 0: need[i] = r[i] + 0.022 - h[3] + 0.0045
    r = np.maximum(gaussian_filter(need, (0.8, 1.5), mode="nearest"), need); P = np.stack([r * np.sin(np.radians(TC)), ax[1] - r * np.cos(np.radians(TC)), ZC], -1); W = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(9, n, NB), 3)
    c = Cloth("collar", P, np.dstack([np.radians(TC) * 0.055 * 4, ZC * 4]), "linen", W); plate(pc, c, 0.0026); pc.ribbon(P[7], outward(c)[7], W[7], 0.003, 0.002, "lth", "linen", tag="collar_seam")
    # tabard: panels in front and behind, joined over the shoulders
    nz, nx = (30, 17) if FAST else (54, 27); x = np.linspace(-0.13, 0.13, 27); z = np.linspace(1.155, 1.515, 37); fld = {}
    for back in (False, True):
        s = 1 if back else -1; fd = RegularGridInterpolator((z, x), field(back, x, z), bounds_error=False, fill_value=None); fld[back] = fd

        def sheet(name, x0, x1, z0, z1, off, mat, uv, nx=nx):
            Z, X = np.meshgrid(np.linspace(z0, z1, nz), np.linspace(x0, x1, nx), indexing="ij"); D = fd((Z, X)) + off; P = np.stack([X, s * D, Z], -1); W = drop_arms(body.weights(P.reshape(-1, 3))).reshape(nz, nx, NB); W = smooth_grid(W, 4); underlayer(P, W); c = Cloth(name, P, uv(X, Z), mat, W); pc.cloth(c); return c
        if not back:
            for sg in (1, -1):
                sheet("wine_strip", sg * 0.088, sg * 0.127, 1.150, 1.50, 0.0105, "h_wine", lambda X, Z: np.dstack([X * 2.2 + 0.4, (Z - 0.29) / 0.92]), 5)
        sheet("tabard", -HW, HW, 1.150, 1.505, 0.0138, "h_tabb" if back else "h_tab", TABB if back else TAB)
    for sg in (1, -1):
        c = shoulder_band("tab_shoulder", sg, (0.074, 0.076, 0.074), 0.056, 1.478, 1.478, 0.0135, "linen"); pc.cloth(c); underlayer(c.P, c.W)
    # satchel straps: laid by rays on everything under them; right shoulder to left hip all round, left shoulder to right hip behind
    bv = bvh_of(mesh_of(pc)); yc = float(cy(1.5)) + 0.01

    def path(pts, off=0.0035, n=70):
        """pts: (x, height) in front, (x, "t", angle over the shoulder), (x, height, "b") behind"""
        X, M = [], []
        for p in pts:
            X.append(p[0]); M.append((1.5 - p[1]) * -1000 if len(p) == 2 else (p[2] if p[1] == "t" else 180 + (1.5 - p[1]) * 1000))
        u = np.linspace(0, 1, n); L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(X), np.diff(M) / 1000 + 1e-6))]); L /= L[-1]; X, M = np.interp(u, L, X), np.interp(u, L, M); P, N = [], []
        for a, m in zip(X, M):
            if m <= 0: o, d = np.array([a, -0.5, 1.5 + m / 1000]), np.array([0, 1.0, 0]); far = 0.6
            elif m >= 180: o, d = np.array([a, 0.5, 1.5 - (m - 180) / 1000]), np.array([0, -1.0, 0]); far = 0.6
            else: e = np.array([0, -np.cos(np.radians(m)), np.sin(np.radians(m))]); o, d, far = np.array([a, yc, 1.5]) + e * 0.17, -e, 0.17
            h = bv.ray_cast(Vector(o), Vector(d), far); P.append(np.array(h[0]) if h[0] is not None else [np.nan] * 3); k = np.array(h[1]) if h[0] is not None else -d; N.append(k if k @ d < 0 else -k)
        P, N = np.array(P), np.array(N); g = np.isfinite(P[:, 0]); P, N = P[g], unit(smooth1(N[g], 3)); P = smooth1(P, 1.6) + N * off; return P, N, drop_arms(smooth1(body.weights(P), 3))
    lstrap(pc, *path([(0.122, 1.165), (-0.060, 1.45), (-0.080, 1.5), (-0.080, "t", 90), (-0.074, 1.5, "b"), (0.112, 1.165, "b")]), 0.025); q = path([(0.052, 1.425), (0.078, 1.5), (0.080, "t", 90), (0.074, 1.5, "b"), (-0.112, 1.165, "b")], 0.0050); lstrap(pc, *q, 0.025)
    buckle(pc, q[0][4] + q[1][4] * 0.004, q[1][4], q[0][6] - q[0][2], q[2][4], 0.025); return pc


# ================================================================ waist: sash, two belts and what hangs from them
def sash_r(T, Z):
    a = np.radians(T); return hipR(T, Z) + 0.0200 + 0.0016 * np.sin(Z * 260 + 1.5 * np.sin(a * 2 + 1) + a)


def ball(pc, c, r, W, mat, uv=None, seg=8, rows=5, stretch=1.0, axis=UP, tag="ball"):
    o = unit(axis); s = unit(np.cross(o, [0.31, 0.8, 0.5])); t = np.cross(o, s); V, U = [], []
    for i in range(rows + 1):
        p = np.pi * i / rows
        for j in range(seg):
            a = j / seg * 2 * np.pi; V.append(c + r * (o * np.cos(p) * stretch + np.sin(p) * (s * np.cos(a) + t * np.sin(a)))); U.append((0.3 + 0.03 * np.cos(a) * np.sin(p), 0.3 + 0.03 * np.cos(p)) if uv is None else (uv + 0.03 * np.cos(a), 0.5 + 0.4 * np.cos(p)))
    pc.add(np.array(V), [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(rows) for j in range(seg)], np.array(U), mat, W, tag=tag)


cell = lambda i: (i + 0.5) / 8


def stem(pc, P, r, W, i):
    n = len(P); t = unit(np.gradient(P, axis=0)); a = unit(np.cross(t, [0.2, 0.9, 0.3])); b = np.cross(t, a); an = np.arange(3) * 2 * np.pi / 3; V = P[:, None] + r * (a[:, None] * np.cos(an)[None, :, None] + b[:, None] * np.sin(an)[None, :, None]); U = np.dstack([np.broadcast_to(cell(i) + np.array([-0.03, 0, 0.03]), (n, 3)), np.broadcast_to(np.linspace(0.8, 0.2, n)[:, None], (n, 3))])
    pc.add(V.reshape(-1, 3), [(k * 3 + j, k * 3 + (j + 1) % 3, k * 3 + 3 + (j + 1) % 3, k * 3 + 3 + j) for k in range(n - 1) for j in range(3)], U.reshape(-1, 2), "h_herb", np.repeat(W, 3, 0), tag="stem")


def hleaf(pc, p, d, n, ln, wd, W, i):
    d = unit(d); s = unit(np.cross(d, n)); n = np.cross(s, d); V = np.array([p, p + d * ln * 0.35 + s * wd + n * wd * 0.25, p + d * ln * 0.38 - n * wd * 0.2, p + d * ln * 0.35 - s * wd + n * wd * 0.25, p + d * ln * 0.72 + s * wd * 0.7 + n * wd * 0.1, p + d * ln * 0.74 - n * wd * 0.25, p + d * ln * 0.72 - s * wd * 0.7 + n * wd * 0.1, p + d * ln - n * wd * 0.5])
    U = np.array([(0, 0), (1, 0.35), (0, 0.35), (-1, 0.35), (0.8, 0.7), (0, 0.7), (-0.8, 0.7), (0, 1)]) * [0.055, 0.96] + [cell(i), 0.02]; pc.add(V, [(0, 1, 2), (0, 2, 3), (1, 4, 5, 2), (2, 5, 6, 3), (4, 7, 5), (5, 7, 6)], U, "h_herb", W, tag="leaf")


def herbs(pc, th, zt, L, up, kind, seed, lay=0.010, width=0.060):
    """bundle tied at height zt, its heads hanging down L metres, cut stems standing up; every point goes with the cloth behind it"""
    r = np.random.default_rng(seed); n = {"sage": 15, "yellow": 20, "lavender": 18}[kind]

    def at(x, z, d): t = th + np.degrees(x / 0.21); P, N, W = onS(t, z, 0.0); return P + N * (lay + d)[..., None], N, W
    for k in range(n):
        a = r.uniform(-1, 1); d = r.uniform(0.15, 1.0); l = L * r.uniform(0.62, 1.0) * (1 - 0.18 * a * a); s = np.linspace(0, 1, 11); z = zt + up * r.uniform(0.7, 1) - s * (up + l); q = (zt - z) / L; b = np.where(q < 0, 0.012 + 0.010 * (-q) * L / up, 0.012 + (width - 0.012) * np.clip(q, 0, 1) ** 0.8)
        P, N, W = at(a * b + 0.003 * np.sin(6 * s + k), z, 0.012 + (d - 0.5) * 0.016 + 0.014 * d * np.clip(q, 0, 1)); stem(pc, P, 0.0011, W, 2 if k % 3 else 1); T = unit(np.gradient(P, axis=0))
        if kind == "sage":
            for i in np.linspace(5, 10, 8):
                j = int(i); s_ = np.cross(T[j], N[j]) * r.choice([-1, 1]); hleaf(pc, P[j], T[j] + 0.7 * s_ * r.uniform(0.3, 1) + N[j] * r.uniform(-0.1, 0.4), N[j], r.uniform(0.030, 0.046), r.uniform(0.0050, 0.0075), W[j], 0 if r.random() < 0.75 else 1)
        elif kind == "yellow":
            for i in (5, 7, 8):
                s_ = np.cross(T[i], N[i]) * r.choice([-1, 1]); hleaf(pc, P[i], T[i] + 0.6 * s_ + 0.2 * N[i], N[i], 0.024, 0.0028, W[i], 1)
            for i, m in ((10, 4), (8, 2), (9, 3)):
                for _ in range(m):
                    e = P[i] + np.cross(T[i], N[i]) * r.uniform(-0.011, 0.011) + N[i] * r.uniform(0, 0.007) + T[i] * r.uniform(-0.008, 0.006); ball(pc, e, r.uniform(0.0036, 0.0060), W[i], "h_herb", cell(3 if r.random() < 0.68 else 4), 6, 3, 0.55, N[i] + 0.4 * DOWN, "flower")
        else:
            for i in np.linspace(6.2, 10, 8):
                j = int(i); f = i - j; p = P[j] * (1 - f) + P[min(j + 1, 10)] * f; ball(pc, p, 0.0058 * (1.1 - 0.05 * i), W[j], "h_herb", cell(5 if r.random() < 0.6 else 6), 5, 3, 1.0, T[j], "flower")
            for i in (4, 5, 6):
                hleaf(pc, P[i], T[i] + 0.6 * np.cross(T[i], N[i]) * r.choice([-1, 1]), N[i], 0.034, 0.0026, W[i], 0)
    for dz in (0.006, 0.0, -0.006):                                # twine round the neck of the bundle
        a = np.arange(14) / 14 * 2 * np.pi; P, N, W = at(0.0165 * np.cos(a), np.full(14, zt + dz), 0.012 + 0.0125 * np.sin(a)); c = P.mean(0); pc.ribbon(P, P - c, W, 0.0058, 0.0040, "cord", closed=True, tag="twine")
    z = np.linspace(zt, 1.115, 14); P, N, W = at(0 * z, z, np.interp(z, [zt, zt + 0.05, 1.115], [0.024, 0.008, 0.007])); pc.ribbon(P, N, W, 0.0045, 0.0035, "cord", tag="hanger")


def bag(pc, p, out, w, width, height, depth, mat="leather"):
    """square-bottomed leather bag with a flap over its front, hanging from p (its top middle, at the back)"""
    o = unit(np.array([out[0], out[1], 0.0])); s = np.cross(UP, o); nu = 32; A = np.arange(nu) / nu * 2 * np.pi; V = np.array([0, 0.0, 0.03, 0.08, 0.2, 0.45, 0.75, 1.0, 1.0]); g = np.array([0.02, 0.86, 0.96, 1.0, 1.02, 1.0, 0.96, 0.92, 0.02]); d = np.array([0.02, 0.70, 0.90, 1.0, 1.05, 1.0, 0.85, 0.66, 0.02]); sq = lambda x, e: np.sign(x) * np.abs(x) ** e
    Q = p + s * (sq(np.cos(A), 0.45)[None] * g[:, None] * width / 2)[..., None] + o * ((sq(np.sin(A), 0.6)[None] * d[:, None] * 0.5 + 0.5) * depth)[..., None] + UP * ((V - 1) * height)[:, None, None]
    pc.cloth(Cloth("bag", Q, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 0.6, (9, nu + 1)), np.broadcast_to(V[:, None] * height * 2, (9, nu + 1))]), mat, np.broadcast_to(w, (9, nu, NB)).copy(), wrap=True))
    T, b = np.meshgrid(np.linspace(0, 1, 15), np.linspace(-1, 1, 15), indexing="ij"); H = height * 0.60 * (1 - 0.16 * np.abs(b) ** 4); y = np.interp(T, [0, 0.30, 0.45, 1], [0.0, 0.86, 1.02, 1.12]) * depth + 0.002; z = np.where(T < 0.32, 0.006 * np.sin(np.pi * T / 0.64), 0.006 - (T - 0.32) / 0.68 * H)
    q = p + s * (b * width / 2 * 1.03)[..., None] + o * (y - 0.004 * np.abs(b) ** 5)[..., None] + UP * z[..., None]; c = Cloth("flap", q, np.dstack([b * width, T * 0.25]), mat, np.broadcast_to(w, (15, 15, NB)).copy()); N = unit(np.cross(np.gradient(q, axis=1), np.gradient(q, axis=0))); c.N = N if (N * o).sum() > 0 else -N; plate(pc, c, 0.0030, "cord", 0.0034); return o, s


def waist():
    pc = Piece("f_waist_healer"); n = 96 if FAST else 160; T = np.arange(n) * 360 / n - 180; zz = np.array([1.128, 1.126, 1.130, 1.140, 1.152, 1.164, 1.176, 1.188, 1.200, 1.212, 1.224, 1.234, 1.239, 1.237]); Z, TT = np.meshgrid(zz, T, indexing="ij"); Z = Z + 0.004 * np.sin(np.radians(TT) + 0.6)
    r = sash_r(TT, Z); r = np.maximum(gaussian_filter(r, (0, 1.5), mode="wrap"), r - 0.001); r[0] -= 0.010; r[-1] -= 0.010; r[1] -= 0.003; r[-2] -= 0.003
    c = Cloth("sash", pol(TT, Z, r), np.dstack([np.broadcast_to(np.arange(n + 1) / n * 3, (len(zz), n + 1)), np.broadcast_to(np.linspace(0, 1, len(zz))[:, None], (len(zz), n + 1))]), "h_sash", hipW(TT, Z), wrap=True, margin=0.010, weight_fix=0.2); c.max_off, c.sigma, c.on_layers = 0.006, 6.0, 0.008; CLOTHS.append((pc, c, None))
    pc.after = hang; return pc


def hang(pc):
    def R(t, z):
        """radius of everything worn at the hips"""
        t, z = np.broadcast_arrays(np.asarray(t, float), np.asarray(z, float)); P, N, _w = onS(t, np.minimum(z, ZT - 0.002), 0.0125); a = np.hypot(P[..., 0], P[..., 1] - cy(P[..., 2])); s = sash_r(t, np.clip(z, 1.12, 1.25)) + 0.001; return np.where(z > 1.118, np.maximum(a * (z < 1.18), s), a)

    def on(t, z, off=0.0):                                         # a point lying on all that
        p = pol(np.array([t]), np.array([z]), np.array([R(t, z) + off]))[0]; return p, radial(np.array([t]))[0], (onS(np.array([t]), np.array([min(z, 1.17)]))[2][0])

    def run_(pts, off=0.003, n=24, sm=1.5):                        # a strap over the hips through (angle, height) points
        p = np.array(pts, float); u = np.linspace(0, 1, n); L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(p[:, 0]) * 0.0035, np.diff(p[:, 1])))]); L /= L[-1]; t, z = np.interp(u, L, p[:, 0]), np.interp(u, L, p[:, 1]); r = R(t, z); r = np.maximum(gaussian_filter1d(r, sm, mode="nearest"), r) + off; return pol(t, z, r), radial(t), onS(t, np.minimum(z, 1.17))[2]
    X = lambda x, z, back=False: float(thx(np.array([x]), np.array([min(z, 1.17)]), back)[0])
    at1 = belt(pc, lambda t: 1.200 - 0.004 * np.cos(np.radians(t)), 0.026, 0.0085, 0.0030, R=R, row="hb", mat="h_braid", buckle_th=None); z2 = lambda t: 1.112 - 0.034 * np.sin(np.radians(t))
    belt(pc, z2, 0.023, 0.004, 0.0030, R=R, row="lth", mat="leather", buckle_th=None)
    # ring, knot and hanging tail of the braid
    t0 = X(0.022, 1.17); p, o, w = at1(t0); pc.torus(p + o * 0.004, o, 0.0170, 0.0030, w, seg=20, ring=6, tag="ring"); tk = X(0.052, 1.17); p, o, w = at1(tk); s = np.cross(UP, o)
    for k, (dx, dz, an) in enumerate(((0, 0.004, 0.5), (0.002, -0.006, -0.45), (0, -0.001, 1.5))):
        a = np.linspace(-1.45, 1.45, 11); d = s * np.cos(an) + UP * np.sin(an); q = p + s * dx + UP * dz + d * (0.024 * np.sin(a))[:, None] + o * (0.013 * np.cos(a) - 0.002 + 0.003 * k)[:, None]; pc.ribbon(q, o + d * np.sin(a)[:, None], w, 0.017, 0.007, "hb", "h_braid", tag="knot")
    z = np.linspace(1.195, 0.800, 40); t = np.array([X(0.052, q) for q in z]); r = R(t, z); r = np.maximum(gaussian_filter1d(r, 2.0, mode="nearest"), r) + np.interp(z, [0.8, 1.05, 1.10, 1.14, 1.195], [0.005, 0.006, 0.0105, 0.0125, 0.011]); P, O, W = pol(t, z, r), radial(t), onS(t, np.minimum(z, 1.17))[2]
    pc.ribbon(P, O, W, 0.0225, 0.0085, "hb", "h_braid", tag="tail"); pc.ribbon(P[-6:] + O[-6:] * 0.001 + DOWN * 0.012, O[-6:], W[-6:], 0.025, 0.0100, "plain", flat=True, tag="tail_tip", taper=[1, 1, 1, 0.75, 0.3])
    # box pouch on her right hip, on two loops
    p, o, w = on(-84, 1.082, -0.002); bag(pc, p, o, w, 0.076, 0.108, 0.036); lstrap(pc, p + o * np.linspace(0.0425, 0.043, 7)[:, None] + DOWN * np.linspace(0.028, 0.086, 7)[:, None], o, np.broadcast_to(w, (7, NB)), 0.014, 0.003); rivets(pc, [p + o * 0.0445 + DOWN * 0.078], [o], [w], 0.0045)
    for dt in (-7, 7):
        lstrap(pc, *run_([(-84 + dt, 1.165), (-84 + dt, 1.075)], 0.0065, 12), 0.011)
    # bandage rolls in front, in their loop
    def roll(x, z, ln, r, tilt, back=False, loop=0.0, ztop=None, mat="paper"):
        t = X(x, z, back); p, o, w = on(t, z, r * 0.96); s = np.cross(UP, o); ax = s * np.cos(tilt) + UP * np.sin(tilt); scroll(pc, p, ax, w, ln, r, mat, ties=0); u = np.cross(o, ax); a = np.linspace(0.4, 5.6, 26); rr = r * (1.0 + 0.022 * a / 5.6)      # the loose end lies along the roll
        pc.ribbon(p + ax * ln * 0.42 + o * r * 0.2, o, w, 0.002, 0.002, "cord", tag="x") if False else None
        if loop:
            c = p + ax * loop * ln; a = np.linspace(np.pi * 0.35, np.pi * 1.72, 16); q = c + (o * np.cos(a - np.pi)[:, None] * -1 + u * np.sin(a)[:, None]) * (r + 0.0028)
            q = c + (u * np.cos(a - np.pi * 0.35)[:, None] + o * np.sin(a - np.pi * 0.35)[:, None]) * (r + 0.0026); top, oo, _ = on(X(c[0], ztop, back), ztop, 0.0062); m = np.linspace(0, 1, 10)[:, None]; lead = top * (1 - m) + (c + u * (r + 0.0026) + o * r * 0.35) * m; lead = lead + o * (0.010 * np.sin(np.pi * m[:, 0]))[:, None]; q = smooth1(np.vstack([lead[:-1], q]), 0.8)
            nn = np.vstack([np.broadcast_to(o + 0.3 * UP, (9, 3)), q[9:] - c]); lstrap(pc, q, nn, w, 0.021, 0.0032); e = q[4] + unit(nn[4]) * 0.002; rivets(pc, [e], [unit(nn[4])], [w], 0.0045)
        return p, o, w
    roll(-0.040, 0.995, 0.108, 0.0245, 0.42, loop=0.10, ztop=1.108); roll(-0.079, 1.052, 0.050, 0.0205, 1.45)
    # wooden beads in a loop with a small plain charm
    u = np.linspace(0, 1, 90); bx = np.interp(u, [0, 0.42, 0.5, 0.58, 1], [0.122, 0.128, 0.140, 0.152, 0.160]); bz = 1.085 - 0.305 * np.sin(np.pi * u) ** 0.55
    def string(bx, bz, m, first=0):
        t = np.array([X(a, b) for a, b in zip(bx, bz)]); P, N, W = onS(t, bz, 0.0175); P = smooth1(P, 1.0); pc.ribbon(P, N, W, 0.0026, 0.0026, "cord", seg=5, tag="thread"); q, nn, w = spaced(P, m, N, W)
        for k in range(len(q)):
            ball(pc, q[k], 0.0066 if (k + first) % 9 else 0.0076, w[k], "wood" if (k + first) % 9 else "bone", tag="bead")
        return P, N, W
    string(bx, bz, 0.0145, 3); P, N, W = string(np.full(10, 0.140), np.linspace(0.780, 0.718, 10), 0.0145, 5); p, o, w = P[-1], N[-1], W[-1]; pc.torus(p + DOWN * 0.006, [1, 0, 0], 0.0035, 0.0010, w, seg=10, ring=5, tag="link"); pc.disc(p + DOWN * 0.022, o, UP, 0.0125, w, "coin1", 0.003, seg=18, tag="charm")
    # satchel on her left hip, its strap coming down from the robe top in front and behind
    ts = 61; p, o, w = on(ts, 1.018, -0.006); bag(pc, p, o, w, 0.118, 0.150, 0.046); s = np.cross(UP, o)
    for k in (-1, 1):
        q = p + s * k * 0.030 + o * np.interp(np.linspace(0, 1, 9), [0, 1], [0.0535, 0.0545])[:, None] + DOWN * np.linspace(0.035, 0.122, 9)[:, None]; lstrap(pc, q, np.broadcast_to(o, q.shape), w, 0.011, 0.003, "leather2"); buckle(pc, q[6] + o * 0.003, o, DOWN, w, 0.012)
    tf, tb = X(0.112, 1.17), X(0.108, 1.17, True); lstrap(pc, *run_([(tf, 1.243), (tf + 3, 1.17), (44, 1.060), (46, 1.000)], 0.0105, 30), 0.025); lstrap(pc, *run_([(tb, 1.243), (tb - 8, 1.17), (82, 1.05), (77, 0.995)], 0.0105, 30), 0.025)
    for t in (45.5, 77.5):
        q, n, w_ = on(t, 1.004, 0.0135); rivets(pc, [q], [n], [w_], 0.0050)
    # bottle in its leather holder, behind the satchel
    p, o, w = on(98, 1.128, -0.001); H, r = 0.098, 0.0225; bottle(pc, p, o, w, H, r, "vial", "glass", "wood", None); c = p + o * r; lathe(pc, c, DOWN, [(H * 0.50, r + 0.0002), (H * 0.50, r + 0.0026), (H * 0.97, r + 0.0022), (H * 1.02, r * 0.85), (H * 1.02, 0.001)], w, "leather", 20, 1.0, o, tag="holder")
    lathe(pc, c, DOWN, [(H * 0.055, r * 0.62), (H * 0.055, r * 0.80), (H * 0.10, r * 0.80), (H * 0.10, r * 0.60)], w, "leather2", 16, 1.0, o, tag="collar"); a = np.linspace(0, 1, 8)[:, None]; lstrap(pc, c - o * (r + 0.002) + UP * (0.030 - a * 0.09), -o, w, 0.013, 0.003); lstrap(pc, c + o * (r + 0.0022) + DOWN * (H * (0.10 + 0.42 * a)), o, w, 0.009, 0.0025)
    # behind: a bandage roll on her left, a tied leather sack on her right at the end of the other strap
    roll(0.070, 1.026, 0.092, 0.0215, -0.10, True, loop=0.06, ztop=z2(150)); t = X(-0.112, 1.06, True); p, o, w = on(t, 1.062, -0.004); sack(pc, p, o, w, 0.080, 0.100, 0.056, 0.30, "leather", "cord", 0.03)
    tb = X(-0.108, 1.17, True) % 360; lstrap(pc, *run_([(tb, 1.243), (tb + 6, 1.17), (t % 360, 1.070)], 0.0105, 26), 0.025)
    herbs(pc, X(-0.118, 1.0), 0.930, 0.225, 0.055, "yellow", 3, 0.010, 0.058); herbs(pc, -66, 0.925, 0.245, 0.060, "sage", 5, 0.004, 0.060); herbs(pc, -112, 0.905, 0.225, 0.070, "lavender", 9, 0.002, 0.048)


# ================================================================ hands, feet (no neck piece: the owner took the necklace out, round 2)
NECK = G.NECK_Y


def hands(sg):
    pc = Piece("f_hands_healer." + ("L" if sg > 0 else "R")); s = SIDE[sg]; a, b = body_joint(s + "HandThumb2"), body_joint(s + "HandThumb3"); d = unit(b - a); th = body.mask([s + "HandThumb%d" % i for i in (1, 2, 3)], True) > 0.35 if False else None
    from scipy.spatial import cKDTree
    ix = [body.bi[s + "HandThumb%d" % i] for i in (1, 2, 3)]; tw = body.W[:, ix].sum(1); K = cKDTree(body.V); ce = b + d * 0.004
    def keep(V):
        t = tw[K.query(V)[1]]; return (V[:, 0] * sg > 0.60) & (V[:, 0] * sg < 0.87) & (V[:, 2] > 1.36) & ~((t > 0.45) & ((V - ce) @ d > 0))
    def extra(V, N):
        x = V[:, 0] * sg; return 0.0062 * sstep(0.715, 0.665, x) + 0.0014 * bell(x, 0.62, 0.65, 0.74, 0.77) * np.sin(x * 260 + 9 * V[:, 1] / 0.03)
    V, N, F, W = skin_layer(pc, "leather", keep, [((sg * 0.622, 0, 0), (-sg, 0, 0)), ((sg * 0.846, 0, 0), (sg, 0, 0))], lift=0.0032, smooth=3, extra=extra, fine=True, under=False, tag="glove")
    for l in loops(F):
        if len(l) < 10: continue
        l = np.array(l); q, n, w = V[l], N[l], W[l]; q = np.column_stack([gaussian_filter1d(q[:, i], 2.0, mode="wrap") for i in range(3)]); L = np.linalg.norm(np.diff(q, axis=0), axis=1).sum()
        if np.linalg.norm(q.mean(0) - ce) < 0.02: q = q - ((q - q.mean(0)) @ d)[:, None] * d * 0.8
        i = np.linspace(0, len(l), max(12, int(L / 0.005)), endpoint=False).astype(int); pc.ribbon(q[i], n[i], w[i], 0.0050, 0.0032, "lth", "leather2", closed=True, tag="glove_rim", seg=6)
    # seam along the back of the hand, and a strap round the wrist
    bv = bvh_of((V, F)); x = np.linspace(0.628, 0.835, 30); P = []
    for q in x:
        h = bv.ray_cast(Vector((sg * q, float(np.interp(q, [0.62, 0.70, 0.835], [-0.050, -0.058, -0.066])), 1.62)), Vector(DOWN), 0.2); P.append(np.array(h[0]))
    P = smooth1(np.array(P), 1.0); pc.ribbon(P + UP * 0.0004, UP, body.weights(P), 0.0042, 0.0026, "lth", "leather2", tag="glove_seam"); return pc


def feet(sg):
    pc = Piece("f_feet_healer." + ("L" if sg > 0 else "R")); add = pc.add

    def low(V, F, UV, mat, W, smooth=True, tag=""):                # the shared sole lets skin through: its underside a little lower
        V = np.array(V, float); V[:, 2] = np.where(V[:, 2] < 0.004, V[:, 2] - 0.005, V[:, 2]) if tag in ("sole", "boot") else V[:, 2]; add(V, F, UV, mat, W, smooth, tag)
    pc.add = low; cx, c_y = sg * 0.152, -0.048

    def crease(V, N):
        z = V[:, 2]; a = np.arctan2(V[:, 0] - cx, -(V[:, 1] - c_y)); f = np.exp(-(a / 1.1) ** 2); return 0.0095 * sstep(-0.13, -0.20, V[:, 1]) * np.clip(0.25 + N[:, 2], 0, 1) * sstep(0.008, 0.03, z) + 0.0028 * sstep(0.10, 0.16, z) + 0.0024 * bell(z, 0.10, 0.13, 0.19, 0.22) * np.sin(z * 190 + 1.6 * np.cos(a * 2)) + 0.0014 * bell(-V[:, 1], 0.10, 0.13, 0.17, 0.20) * np.sin(V[:, 1] * 330) * sstep(0.02, 0.05, z)
    V, N, F = boot(pc, sg, 0.232, "leather_boot", "leather2", lift=0.0068, close=0.017, extra=crease); bv = bvh_of((V, F)); T = np.arange(56) * 360 / 56

    def ring_(zf, off):
        P, O = [], []
        for t in np.radians(T):
            d = np.array([np.sin(t), -np.cos(t), 0]); z = zf(t); h = bv.ray_cast(Vector(np.array([cx, c_y, z]) + d * 0.2), Vector(-d), 0.2); P.append(np.array(h[0]) if h[0] is not None else np.array([cx, c_y, z]) + d * 0.05); O.append(d)
        P = np.array(P); P = np.column_stack([gaussian_filter1d(P[:, i], 1.2, mode="wrap") for i in range(3)]); return P + np.array(O) * off, np.array(O), body.weights(P)
    pc.ribbon(*ring_(lambda t: 0.228, 0.001), 0.009, 0.005, "lth", "leather2", closed=True, tag="boot_top", flat=True); q = ring_(lambda t: 0.118 + 0.012 * np.cos(t), 0.0025); pc.ribbon(*q, 0.018, 0.0036, "lth", "leather_boot", closed=True, flat=True, tag="boot_strap")
    i = int(np.argmin(np.abs(T - (62 if sg > 0 else 298)))); buckle(pc, q[0][i] + q[1][i] * 0.002, q[1][i], q[0][(i + 1) % 56] - q[0][i - 1], q[2][i], 0.018); return pc


# ================================================================ hooded shoulder cape
def back():
    pc = Piece("f_back_healer"); c = short_cape("cape", length=lambda t: 0.262 + 0.008 * np.cos(np.radians(2 * t)) + 0.005 * np.sin(np.radians(5 * t)), lift=0.0270, over=0.0125, mat="h_cape", neck=1.60, folds=11, fold=0.006, flare=0.13)
    nv, nu = c.P.shape[:2]; c.UV = np.dstack([np.broadcast_to(np.arange(nu + 1) / nu, (nv, nu + 1)), np.broadcast_to((0.05 + 0.95 * np.linspace(0, 1, nv))[:, None], (nv, nu + 1))])

    def trim(p):
        ch = CHEST.get("pc")
        if ch is not None:
            b = bvh_of(mesh_of(ch)); n = outward(c); E = np.zeros(c.P.shape[:2])
            for i in np.ndindex(E.shape):
                h = b.ray_cast(Vector(c.P[i] + n[i] * 0.05), Vector(-n[i]), 0.0545); E[i] = 0.0545 - h[3] if h[0] is not None else 0
            from scipy.ndimage import maximum_filter
            E = np.minimum(E, 0.030); E = np.maximum(gaussian_filter(maximum_filter(E, (3, 3), mode=("nearest", "wrap")), (1.2, 1.2), mode=("nearest", "wrap")), E); c.P = c.P + n * E[..., None]; log("cape lifted over the robe top by up to", round(float(E.max()) * 1000, 1), "mm")
        p.cloth(c); ragged_hem(p, c, depth=0.014, step=0.0055, tear=0.10, seed=31); hooded(p, c)
    c.hidden = True; CAPE["c"], CAPE["pc"] = c, pc; CLOTHS.append((pc, c, trim)); return pc


def hooded(pc, c):
    nv, nu = c.P.shape[:2]; cq = [(i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j) for i in range(nv - 1) for j in range(nu)]; bv = bvh_of((c.P.reshape(-1, 3), cq)); CW = c.W.reshape(-1, NB); from scipy.spatial import cKDTree; K = cKDTree(c.P.reshape(-1, 3))
    # sections: height, half width, reach in front, reach behind (from the middle of the head)
    H = np.array([(1.545, 0.132, 0.094, 0.126), (1.58, 0.149, 0.102, 0.129), (1.62, 0.153, 0.113, 0.124), (1.67, 0.148, 0.126, 0.124), (1.72, 0.139, 0.137, 0.137), (1.78, 0.126, 0.146, 0.152), (1.83, 0.111, 0.150, 0.147), (1.865, 0.094, 0.143, 0.137), (1.895, 0.074, 0.118, 0.118), (1.918, 0.050, 0.082, 0.092), (1.935, 0.022, 0.040, 0.050), (1.940, 0.0005, 0.0005, 0.0005)])
    sec = [PchipInterpolator(H[:, 0], H[:, i]) for i in (1, 2, 3)]; zo0, zo1 = 1.560, 1.858; k = 1.0 if FAST else 1.6; n1, n2, n3 = int(5 * k), int(34 * k), int(16 * k)
    zp = np.concatenate([np.linspace(1.545, zo0, n1, endpoint=False), (zo0 + zo1) / 2 - (zo1 - zo0) / 2 * np.cos(np.pi * np.linspace(0, 1, n2)), 1.940 - (1.940 - zo1) * np.linspace(1, 0, n3 + 1)[1:] ** 1.7]); th_o = np.zeros(len(zp)); q = np.linspace(0, 1, n2); th_o[n1:n1 + n2] = 45 * np.sin(np.pi * q ** 0.80) ** 0.62
    m = int(64 * k); a = np.linspace(0, 1, m); TH_ = th_o[:, None] + (360 - 2 * th_o[:, None]) * a[None]; Z = np.repeat(zp[:, None], m, 1); t = np.radians(TH_); rx, rf, rb = (f(Z) for f in sec); ry = np.where(np.cos(t) > 0, rf, rb); e = 2.25; r = (np.abs(np.sin(t) / rx) ** e + np.abs(np.cos(t) / ry) ** e) ** (-1 / e)
    bk = sstep(0.2, -0.5, np.cos(t)); r = r + 0.0095 * bell(Z, 1.555, 1.59, 1.67, 1.76) * (0.35 + 0.65 * bk) * (np.sin(Z * 128 + 2.6 * np.abs(np.sin(t)) + 0.8 * np.sin(2 * t)) + 0.35 * np.sin(Z * 210 - 3 * np.sin(t))) + 0.006 * bk * np.exp(-((Z - 1.80 - 0.05 * np.cos(2 * t)) / 0.022) ** 2) + 0.0035 * np.sin(6 * t + 14 * Z) * bell(Z, 1.60, 1.66, 1.78, 1.88)
    P = np.stack([r * np.sin(t), HEAD_Y - r * np.cos(t), Z], -1); base = np.zeros(m)                                      # let the lower edge sink into the cape wherever it lies
    for j in range(m):
        h = bv.ray_cast(Vector((P[0, j, 0], P[0, j, 1], 1.75)), Vector(DOWN), 0.5); base[j] = h[0].z if h[0] is not None else np.nan
    g = np.isfinite(base); base = np.interp(a, a[g], base[g]); base = gaussian_filter1d(base, 1.5, mode="wrap") - 0.003; P[..., 2] += (base[None] - 1.545) * sstep(1.665, 1.545, Z)
    d, n_, _q = B.signed(body.bvh, P.reshape(-1, 3)); up = (Z > 1.63).reshape(-1); P = (P.reshape(-1, 3) + n_ * (np.clip(0.009 - d, 0, 0.03) * up)[:, None]).reshape(P.shape)
    w0 = smooth_grid(CW[K.query(P[0])[1]][None].repeat(3, 0), 2)[1]; h = sstep(1.585, 1.715, Z)[..., None]; W = w0[None] * (1 - h) + bone(Head=1.0) * h; L = np.cumsum(np.concatenate([[0], np.linalg.norm(np.diff(P[:, m // 2], axis=0), axis=1)])); uv = np.dstack([(TH_ / 360 - 0.5) * 0.80 * 4, np.broadcast_to(L[:, None] * 4, TH_.shape)])
    c2 = Cloth("hood", P, uv, "wool", W); N = c2.normals(); N = N if (N[:, m // 2] * (P[:, m // 2] - [0, HEAD_Y, 1.7])).sum() > 0 else -N; pc.cloth(c2); pc.cloth(Cloth("hood_in", P - N * 0.0045, uv, "wool2", W))
    i0, i1 = n1, n1 + n2; E = np.vstack([P[i0:i1, 0], P[i0:i1, -1][::-1][1:-1]]); EN = np.vstack([N[i0:i1, 0], N[i0:i1, -1][::-1][1:-1]]); EW = np.vstack([W[i0:i1, 0], W[i0:i1, -1][::-1][1:-1]]); E = np.column_stack([gaussian_filter1d(E[:, i], 1.8, mode="wrap") for i in range(3)])
    pc.ribbon(E - EN * 0.002, EN, EW, 0.021, 0.0100, "lth", "wool2", closed=True, tag="hood_edge")
    for j, lo in ((m // 2, 0), (0, i1 - 1)):                       # the seam over the middle of the head
        pc.ribbon(P[lo:-1, j] + N[lo:-1, j] * 0.0003, N[lo:-1, j], W[lo:-1, j], 0.0045, 0.0030, "lth", "wool", tag="hood_seam", seg=6)
    # the satchel strap where it crosses the cape
    z = np.linspace(1.585, float(c.P[0, 0, 2]) - 0.004, 30); x = 0.004 + (z - 1.372) * -0.575; q, o = [], []
    for xx, zz in zip(x, z):
        hh = bv.ray_cast(Vector((xx, -0.5, zz)), Vector((0, 1, 0)), 0.7)
        if hh[0] is not None: q.append(np.array(hh[0])); nn = np.array(hh[1]); o.append(nn if nn[1] < 0 else -nn)
    q, o = np.array(q), unit(smooth1(np.array(o), 3)); q = smooth1(q, 1.5) + o * 0.0032; w = CW[K.query(q)[1]]; w = smooth1(w, 2); q = np.vstack([q, q[-1] + [0.002, 0.008, -0.004], q[-1] + [0.003, 0.016, 0.002]]); o = np.vstack([o, [0, -0.6, -0.8], [0, 0.2, -1]]); w = np.vstack([w, w[-1:], w[-1:]])
    lstrap(pc, q, o, w, 0.025); i = int(len(q) * 0.52); buckle(pc, q[i] + o[i] * 0.003, o[i], q[i + 1] - q[i - 1], w[i], 0.026); j = i + 4; lstrap(pc, q[j:j + 3] + o[j:j + 3] * 0.0028, o[j:j + 3], w[j:j + 3], 0.030, 0.0035, "leather2")
    for j in range(i - 3, 2, -3):
        pc.torus(q[j] + o[j] * 0.0020, o[j], 0.0026, 0.0010, w[j], seg=8, ring=4, tag="eyelet")


run("healer", [("legs", legs), ("chest", chest), ("waist", waist), ("hands", hands), ("feet", feet), ("back", back)],
    ["trim", "wool", "wool2", "linen", "leather", "leather2", "leather_boot", "wood", "bone", "glass", "paper", "h_tab", "h_tabb", "h_skirt", "h_wine", "h_cape", "h_sash", "h_cuff", "h_braid", "h_herb"])
