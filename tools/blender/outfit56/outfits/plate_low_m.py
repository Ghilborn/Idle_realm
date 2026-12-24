"""Builders shared by the male plate tiers 1 and 2: both pictures show the same helmet shape, waist, hanging plates, knees and greaves. All places are (x, z) in metres, read off
the owner's front, side and back pictures; each outfit hands in its own numbers."""
import os
import sys

os.environ["OUTFIT_SEX"] = "m"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gear
from gear import *
from mathutils.bvhtree import BVHTree
from scipy.signal import find_peaks

TILE["dark"] = 0.1; gable = lambda q: 1 - abs(2 * q - 1)
HR = lambda t, z: np.maximum(hipR(t, z), skirtR(t, z))
CHEST = bone(Spine1=0.6, Spine2=0.4)
tab = lambda *p: (lambda q: np.interp(q, *np.array(p, float).T))


def ring_strap(pc, limb, sg, t, off, width=0.020, u0=0.0, span=1.0, at=0.5, w=None):
    c = limb_grid("ringstrap", limb, sg, t - 0.012, t + 0.012, off, "leather", nv=6)
    if w is not None:
        c.W = np.broadcast_to(w, c.W.shape).copy()
    band(pc, c, 0.5, width, 0.0, u0, span, at)


def along(pc, c, pts, n=30, lift=0.0):
    """points, normals and weights of a line through (v, u) shares of a plate"""
    q = np.array(pts, float); s = np.linspace(0, 1, len(q)); x = np.linspace(0, 1, n); a, b = c.P.shape[:2]; v, u = np.interp(x, s, q[:, 0]) * (a - 1), np.interp(x, s, q[:, 1]) * (b - 1); N = unit(c.at(v, u, getattr(c, "N", None) if getattr(c, "N", None) is not None else outward(c))); return c.at(v, u) + N * lift, N, c.at(v, u, c.W)


def share(c):
    """places given as shares (u, v) of a grid"""
    a, b = c.P.shape[:2]; bb = b if c.wrap else b - 1; return lambda x, z: (np.clip(z, 0, 1) * (a - 1), x * bb)


def picture(c):
    """places given as (x, z) in metres, as seen in the owner's front or back picture, on a grid whose rows are level"""
    a, b = c.P.shape[:2]; Z = c.P[..., 2].mean(1); k = np.linspace(0, a - 1, 160); T = c.at(np.repeat(k[:, None], b, 1), np.repeat(np.arange(b)[None], 160, 0).astype(float))[..., 0]; s = 1 if T[0, -1] > T[0, 0] else -1
    T = np.maximum.accumulate(T[:, ::s], 1) + np.arange(b) * 1e-7; I = np.arange(b)[::s].astype(float)

    def f(x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); v = np.interp(z, Z, np.arange(a)); i = np.rint(v / (a - 1) * 159).astype(int); return v, np.array([np.interp(p, T[j], I) for p, j in zip(x.ravel(), i.ravel())]).reshape(x.shape)
    return f


def tube(c, mid):
    """places (x along the skin from the line at share mid, height z) on a limb grid"""
    a, b = c.P.shape[:2]; Z = c.P[..., 2].mean(1); R = np.linalg.norm(np.roll(c.P, -1, 1) - c.P, axis=2).sum(1); return lambda x, z: (np.interp(z, Z, np.arange(a)), (mid + np.asarray(x) / np.interp(z, Z, R)) * b)


def lay_on(c, loc, x, z, cap, no):
    v, u = loc(x, z); a, b = c.P.shape[:2]
    if cap is not None:
        v = np.minimum(v, cap(u / (b if c.wrap else b - 1)) * (a - 1))
    return c.at(v, u), unit(c.at(v, u, no)), c.at(v, u, c.W)


def faces(pc, P, T, mat, W, N, tag):
    """adds a small sheet the right way round"""
    if (np.cross(P[1:, :-1] - P[:-1, :-1], P[:-1, 1:] - P[:-1, :-1]) * N[:-1, :-1]).sum() > 0:
        P, T, W = P[:, ::-1], T[:, ::-1], W[:, ::-1]
    pc.cloth(Cloth(tag, P, T, mat, W.copy(), wrap=False))


def cell(A, V, g):
    return np.dstack([(g[0] + 0.004 + 0.992 * A) / 4, (g[1] + 0.004 + 0.992 * V) / 4])


def line_on(pc, c, pts, off, w, width=0.0045, thick=0.0035, loc=None, n=40, tag="line", closed=False, row_="plain"):
    """a thin rolled edge along places on a grid"""
    p = np.array(pts, float); s = np.linspace(0, 1, len(p)); t = np.linspace(0, 1, n); P, N, W = lay_on(c, loc or picture(c), np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1]), None, outward(c)); pc.ribbon(P + N * off, N, W if w is None else np.broadcast_to(w, (n, NB)), width, thick, row_, closed=closed, tag=tag)


def studs(pc, c, pts, off, w, r=0.0042, loc=None):
    if not len(pts):
        return
    p = np.array(pts, float); P, N, W = lay_on(c, loc or picture(c), p[:, 0], p[:, 1], None, outward(c)); rivets(pc, P + N * off, N, W if w is None else np.broadcast_to(w, W.shape), r)



def strap_on(pc, c, pts, off, width=0.024, buckle_at=None, w=None, loc=None, n=16, ends=True, thick=0.0038):
    """strap over places of a grid, riveted at both ends"""
    p = np.array(pts, float); s = np.linspace(0, 1, len(p)); t = np.linspace(0, 1, n); P, N, W = lay_on(c, loc or picture(c), np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1]), None, outward(c)); W = W if w is None else np.broadcast_to(w, W.shape)
    strap(pc, P + N * off, N, W, width, thick, buckle_at)
    if ends:
        i = [1, -2]; rivets(pc, P[i] + N[i] * (off + 0.003), N[i], W[i], 0.0036)


def patch(pc, c, X, lo, hi, off, w, mat, loc=None, n=9, tilt=0.0, bulge=0.0, ridge=0.0, rim=0.0055, back=False, thick=0.003, tag="patch"):
    """rigid plate between the lower edge lo and the upper edge hi (heights) over the places X (from side to side; a row, or one row per height)"""
    n = max(5, n * 2 // 3) if FAST else n; T = np.linspace(0, 1, n)[:, None]; X = np.asarray(X, float); m = X.shape[-1]; Q = np.linspace(0, 1, m)[None]; X = np.stack([np.interp(T[:, 0], np.linspace(0, 1, len(X)), X[:, j]) for j in range(m)], 1) if X.ndim == 2 else np.broadcast_to(X, (n, m))
    P, N, W = lay_on(c, loc or picture(c), X, np.asarray(lo) + (np.asarray(hi) - np.asarray(lo)) * T, None, outward(c)); P = P + N * (off + tilt * (1 - T) + bulge * np.sin(np.pi * Q) * np.sin(np.pi * T) + ridge * (1 - np.abs(2 * Q - 1)) ** 1.6)[..., None]; W = W if w is None else np.broadcast_to(w, W.shape)
    L = lambda ax: np.concatenate([np.zeros_like(np.take(P, [0], ax)[..., 0]), np.cumsum(np.linalg.norm(np.diff(P, axis=ax), axis=2), ax)], ax); U = np.dstack([L(1), L(0) + float(np.mean(lo)) * 1.7]) * tile(mat); faces(pc, P, U, mat, W, N, tag)
    if back:
        faces(pc, P - N * thick, U, mat, W, -N, tag + "_in")
    ed = lambda A: np.concatenate([A[0], A[1:, -1], A[-1, -2::-1], A[-2:0:-1, 0]], 0); pc.ribbon(ed(P) - ed(N) * 0.0006, ed(N), ed(W), rim, max(0.0032, rim * 0.6), "plain", closed=True, tag=tag + "_edge"); underlayer(P, W); o = Cloth(tag, P, U, mat, np.array(W)); o.N = N; return o


# ---------------------------------------------------------------- helmet, built from its three outlines
def outline(X, F, B, p=2.0, ear=0.0):
    """X half width (front picture), F and B reach to the front and back of the middle (side picture), each [(z, metres)]; p < 2 draws the front to a keel; ear: least half width at the ears"""
    g = lambda q: (lambda z, v: (lambda f: (lambda h: np.sqrt(np.clip(f(np.clip(h, z[0], z[-1])), 1e-8, None))))(PchipInterpolator(z, v ** 2)))(*np.array(q, float).T); return dict(X=g(X), F=g(F), B=g(B), p=p, ear=ear)


def surf(o, th, z, lift=0.0):
    a = np.radians(np.asarray(th, float)); s, c = np.sin(a), np.cos(a); z = np.asarray(z, float); x = (o["X"](z) + lift) * np.sign(s) * np.abs(s) ** np.where(c > 0, 2 / o["p"], 1.0); f = np.where(c > 0, o["F"](z) + lift, o["B"](z) + lift) * c
    if o["ear"]:
        e = np.exp(-(((f + 0.036) / 0.036) ** 2 + ((z - 1.752) / 0.044) ** 2) ** 2); x = np.sign(x) * (np.abs(x) + e * np.maximum(o["ear"] + lift - np.abs(x), 0))
    x, f, z = np.broadcast_arrays(x, f, z); return np.stack([x, HEAD_Y - f, z], -1)


def surf_n(o, th, z, lift=0.0):
    """places on the outline and their normals"""
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); N = unit(np.cross(surf(o, th + 1.5, z) - surf(o, th - 1.5, z), surf(o, th, z + 0.002) - surf(o, th, z - 0.002))); P = surf(o, th, z, lift); s = np.where(((P - [0, HEAD_Y, 1.77]) * N).sum(-1) < 0, -1, 1)[..., None]; return P, N * s


def shell_grid(nm, o, th, lo, hi, lift, mat, nv=20, wrap=False, cap=False):
    t = np.linspace(0, 1, max(8, nv * 2 // 3) if FAST else nv)[:, None]; t = np.sin(np.pi / 2 * t) if cap else t; th = np.asarray(th, float); lo, hi = np.broadcast_to(lo, th.shape), np.broadcast_to(hi, th.shape); Z = lo + (hi - lo) * t; T = np.broadcast_to(th, Z.shape); P = surf(o, T, Z, lift(T, Z) if callable(lift) else lift)
    if nm != "liner":                                              # clear of the head behind the ears, where the picture gives no width
        l = lift(T, Z) if callable(lift) else lift; d = P[..., :2] - [0, HEAD_Y]; r = np.maximum(np.hypot(d[..., 0], d[..., 1]), 1e-6); t_ = np.degrees(np.arctan2(d[..., 0], -d[..., 1])); k_ = np.maximum((np.where((Z > 1.68) & (Z < 1.885), headR(t_, np.clip(Z, 1.68, 1.885)), 0) + 0.0075 + l) / r, 1.0); k_ = np.maximum(gaussian_filter(k_, 1.5, mode=("nearest", "wrap" if wrap else "nearest")), 1 + 0.75 * (k_ - 1)); P[..., :2] = [0, HEAD_Y] + d * k_[..., None]
    uu = np.radians(np.append(th, th[0] + 360) if wrap else th) * 0.125; vv = np.concatenate([Z, Z[:, :1]], 1) if wrap else Z; return Cloth(nm, P, np.dstack([np.broadcast_to(uu, vv.shape), vv]) * tile(mat), mat, np.broadcast_to(bone(Head=1.0), P.shape[:2] + (NB,)).copy(), wrap=wrap)


def crown(k, nv=44, nu=49):
    """the skull seen from the ears: u runs from ear to ear (angle b from the middle, -80..80), v from the brow (angle a = -20) over the top (90) down the back (170)"""
    C = Vector((0, HEAD_Y, 1.775)); a, b = k.P.shape[:2]; F = [(i * b + j, i * b + (j + 1) % b, (i + 1) * b + (j + 1) % b, (i + 1) * b + j) for i in range(a - 1) for j in range(b)]; V = np.vstack([k.P.reshape(-1, 3), k.P[-1].mean(0)[None]]); F += [((a - 1) * b + j, (a - 1) * b + (j + 1) % b, len(V) - 1) for j in range(b)]
    T = BVHTree.FromPolygons([tuple(p) for p in V], F); A, B_ = np.radians(np.meshgrid(np.linspace(-20, 170, nv), np.linspace(-80, 80, nu), indexing="ij")); D = np.stack([np.sin(B_), -np.cos(A) * np.cos(B_), np.sin(A) * np.cos(B_)], -1); R = np.full(A.shape, np.nan)
    for i in np.ndindex(A.shape):
        h = T.ray_cast(C, Vector(D[i]), 0.4); R[i] = np.nan if h[0] is None else h[3]
    R = np.where(np.isfinite(R), R, np.nanmean(R)); R = gaussian_filter(R, 1.0, mode="nearest"); return Cloth("crown", np.array(C) + D * R[..., None], np.dstack([B_, A]), "steel", np.broadcast_to(bone(Head=1.0), A.shape + (NB,)).copy())



def helm(pc, ST, sd_bevor, sd_visor, holes, dents, pivot=0.0115, lined="dark"):
    """skull with its comb and flutes, brow plate, visor, chin plate under it, neck strap"""
    H = bone(Head=1.0); top = [(1.640, .0), (1.860, .081), (1.880, .065), (1.895, .045), (1.904, .026), (1.9085, .003)][1:]
    SK = outline([(1.640, .100), (1.655, .102), (1.668, .098), (1.685, .0945), (1.700, .0935), (1.720, .095), (1.760, .0985), (1.800, .0985), (1.820, .096), (1.840, .090)] + top, [(1.640, .110), (1.70, .130), (1.750, .138), (1.765, .140), (1.800, .130), (1.830, .118), (1.860, .102), (1.880, .083), (1.895, .058), (1.904, .034), (1.9085, .003)],
                 [(1.640, .146), (1.655, .146), (1.665, .139), (1.680, .129), (1.700, .1245), (1.720, .128), (1.750, .1345), (1.800, .1380), (1.830, .132), (1.860, .117), (1.880, .096), (1.895, .068), (1.904, .040), (1.9085, .003)], 1.9, 0.1100)
    VI = outline([(1.590, .068), (1.630, .078), (1.660, .088), (1.690, .0955), (1.720, .101), (1.745, .1085), (1.770, .1125), (1.820, .1125)], [(1.595, .1065), (1.602, .110), (1.632, .1290), (1.650, .1380), (1.684, .152), (1.720, .165), (1.752, .176), (1.780, .170), (1.820, .150)], [(1.590, .130), (1.820, .139)], 1.5, 0.1130)
    LI = outline([(1.640, .066), (1.660, .076), (1.700, .0880), (1.760, .0945), (1.820, .092)], [(1.640, .110), (1.690, .126), (1.720, .1325), (1.760, .130), (1.800, .124), (1.820, .115)], [(1.640, .118), (1.820, .131)], 2.0, 0.1080)
    n = 64 if FAST else 96; th = np.arange(n) / n * 360 - 180; zl = lambda t: np.interp(np.abs(t), [0, 50, 62, 78, 84, 110, 180], [1.765, 1.765, 1.776, 1.776, 1.643, 1.652, 1.663]); sk = shell_grid("skull", SK, th, zl(th), 1.9083, 0.0, ST, 34, True, True); plate(pc, sk, 0.003, "plain", 0.0055)
    g = crown(shell_grid("whole", SK, th, 1.650, 1.9083, 0.0, ST, 34, True, True)); ga, gb = g.P.shape[:2]; lc = lambda b, a: ((np.asarray(a, float) + 20) / 190 * (ga - 1), (np.asarray(b, float) + 80) / 160 * (gb - 1))
    a = np.linspace(40, 169, 44); v, u = lc(0 * a, a); P, N = g.at(v, u), unit(g.at(v, u, outward(g))); P[:, 0] = 0; N[:, 0] = 0; N = unit(N); s = np.array([-1, -.6, -.3, -.10, .10, .3, .6, 1.0]); hh = np.interp(a, [40, 52, 90, 150, 169], [.003, .014, .0190, .0165, .003])[:, None] * (1 - np.abs(s)) ** 1.35 - .0012
    C = P[:, None] + np.array([1, 0, 0]) * (s * 0.0165)[None, :, None] + N[:, None] * hh[..., None]; faces(pc, C, np.dstack([np.broadcast_to(s * .03, hh.shape), np.broadcast_to(np.radians(a)[:, None] * .12, hh.shape)]) * tile(ST), ST, np.broadcast_to(H, C.shape[:2] + (NB,)), np.broadcast_to(N[:, None], C.shape), "comb")
    for b in (-41, -21, 21, 41):                                   # flutes running back over the skull
        line_on(pc, g, [(b, 44), (b, 100), (b * 0.93, 164)], 0.0004, H, 0.0048, 0.0052, lc, 30, "flute")
    t = np.linspace(-84, 84, 45); br = shell_grid("brow", SK, t, np.interp(np.abs(t), [0, 52, 64, 84], [1.7635, 1.7635, 1.777, 1.784]), np.interp(np.abs(t), [0, 22, 45, 66, 84], [1.868, 1.846, 1.826, 1.812, 1.806]), lambda T, Z: 0.0040 + 0.0035 * np.exp(-(T / 9) ** 2), ST, 13); plate(pc, br, 0.003, "plain", 0.0050)
    t = np.linspace(98, 262, 41); tl = shell_grid("tail", SK, t, zl(np.abs((t + 180) % 360 - 180)), 1.7015, 0.0028, ST, 9); plate(pc, tl, 0.0028, "plain", 0.0045)
    low = lambda d: np.interp(d, [0, 45, 80, 100, 112], [1.602, 1.613, 1.636, 1.645, 1.650]); low2 = lambda d: np.interp(d, [0, 45, 80, 112], [1.632, 1.646, 1.664, 1.670]); up = lambda d: np.interp(d, [0, 40, 60, 66, 76, 87, 98, 108, 112], [1.741, 1.748, 1.751, 1.755, 1.778, 1.805, 1.813, 1.804, 1.796])
    q = np.linspace(-1, 1, 45 if FAST else 97); r = np.linspace(0, 1, 14 if FAST else 24); Q, T = np.meshgrid(q, r)
    for nm, lw, sd, lf in (("chin", low, sd_bevor, 0.0), ("visor", low2, sd_visor, 0.0040)):
        d = np.abs(Q) * 112
        for _ in range(4):
            z = lw(d) + ((up(d) - (0.012 if nm == "chin" else 0)) - lw(d)) * T; d = np.abs(Q) * np.interp(z, *np.array(sd, float).T)
        P = surf(VI, np.sign(Q) * d, z, lf); vis = Cloth(nm, P, np.dstack([np.radians(np.sign(Q) * d) * 0.14, z]) * tile(ST), ST, np.broadcast_to(H, P.shape[:2] + (NB,)).copy()); plate(pc, vis, 0.003, "plain", 0.0050)
    t = np.linspace(-66, 66, 41); P0 = surf(VI, t, up(np.abs(t)), 0.0040); k = np.array([0, .5, 1.0])[:, None, None]; P1 = (P0 - [0, HEAD_Y, 0]) * [0.93, 0.80, 1] + [0, HEAD_Y, 0.0015]; L = P0 * (1 - k) + P1 * k; faces(pc, L, L[..., :2] * tile(ST), ST, np.broadcast_to(H, L.shape[:2] + (NB,)), np.broadcast_to(UP, L.shape), "ledge")      # the visor's upper edge turned in under the slit
    li = shell_grid("liner", LI, np.linspace(-112, 112, 41), 1.650, 1.806, 0.0, lined, 13); plate(pc, li, 0.0015)
    deg = lambda x, z: np.degrees(np.arcsin(np.clip((np.abs(x) / VI["X"](z)) ** (VI["p"] / 2), 0, 1))) * np.sign(x)
    for x, z, rr in holes:
        p, n_ = surf_n(VI, deg(x, z), z, 0.0040); pc.torus(p + n_ * 0.0002, n_, rr, 0.0011, H, seg=10, ring=4, tag="hole"); lathe(pc, p + n_ * 0.0009, -n_, [(0, 0.0001), (0.0002, rr * 0.95)], H, "dark", seg=8, tag="hole")
    for x, z in dents:
        p, n_ = surf_n(VI, deg(x, z), z, 0.0040); lathe(pc, p + n_ * 0.0009, -n_, [(0, 0.0001), (0.0002, 0.0024)], H, "dark", seg=6, tag="hole")
    for s in (1, -1):
        p, n_ = surf_n(VI, s * 97.0, 1.790, 0.0040); pc.disc(p + n_ * 0.002, n_, UP, pivot, H, "medal", 0.005, tag="pivot"); pc.bead(p + n_ * 0.004, n_, pivot * 0.45, 0.0035, H, "plain")
        t = np.array([180 - s * 14, 180 - s * 34, 180 - s * 44, 180 - s * 62]); P, N = surf_n(SK, t, [1.684, 1.699, 1.676, 1.696], 0.0050); rivets(pc, P, N, np.broadcast_to(H, (4, NB)), 0.0036)
    t = np.linspace(156, 204, 24); P, N = surf_n(SK, t, 0 * t + 1.726, 0.0012); W = np.broadcast_to(H, (24, NB)); strap(pc, P, N, W, 0.018, 0.0040, 0.5); rivets(pc, P[[1, -2]] + N[[1, -2]] * .003, N[[1, -2]], W[[1, -2]], 0.0030); return SK, VI


# ---------------------------------------------------------------- trunk
def trunk(width, front, lift=0.012):
    """radius of the inside of the breastplate: one smooth swell over the muscles, as broad as the front picture (width(z), half) and as deep as the side picture (front(z) = metres it stands further out in front)"""
    R0 = torso_shell(1.10, 1.57); zs = np.arange(1.00, 1.561, 0.01); A, Z = np.meshgrid(TH, zs); r = np.where(Z < 1.18, hipR(A, Z), R0(A, np.maximum(Z, 1.10))); G = np.pad(r, ((0, 0), (30, 30)), mode="wrap"); G = np.maximum(gaussian_filter(grey_closing(G, (17, 23), mode="nearest"), (2.5, 3.5), mode="nearest"), G); G = gaussian_filter(G, (1.2, 1.5), mode="nearest")[:, 30:-30]
    a = np.radians(A); f = ring_interp(G, zs, TH); s90 = np.maximum(width(zs) / (0.5 * (f(0 * zs + 90, zs) + f(0 * zs - 90, zs)) + lift), 1.0); G = G * (1 + (s90 - 1)[:, None] * np.sin(a) ** 2) + front(zs)[:, None] * np.clip(np.cos(a), 0, 1) ** 1.4; k = sstep(1.420, 1.500, zs)[:, None]; G = G * (1 - k) + (gaussian_filter(r, (1.5, 2.0), mode=("nearest", "wrap")) + front(zs)[:, None] * np.clip(np.cos(a), 0, 1) ** 1.4) * k; return ring_interp(G, zs, TH)


def cuirass(pc, RB, arm, low, top, lift, ST, back=False, ridge=0.010, nm="breast"):
    """breast or back plate cut to the picture: arm(z) = half width at the armholes, low(|x|) and top(|x|) = its lower and upper edge. Returns the grid it lies on"""
    c = torso_grid(nm, RB, lambda t: 0 * t + 1.060, lambda t: 0 * t + 1.558, 0.0, ST, *((90, 270) if back else (-92, 92)), nv=60, nu=150); q = np.sin(np.pi / 2 * np.linspace(-1, 1, 31 if FAST else 51)); n = 29; e = float(low(0.2)); zr = e + (float(top(0.2)) - e) * np.linspace(0, 1, n); hw = arm(zr); X = q[None] * hw[:, None]
    m = np.abs(q) * float(arm(e)); patch(pc, c, X, low(m), top(np.abs(q) * float(arm(1.5))), lift, CHEST, ST, n=n, ridge=ridge, rim=0.0075, back=True, thick=0.004, tag=nm); return c


# ---------------------------------------------------------------- arms
def shoulder(pc, sg, ST, top, wing, front, rear, slant=0.20, x0=0.300, line=((0, .55), (62, .96)), stud=0.0):
    """shoulder plate: top [(x, metres over the skin at the top)], front and rear reach in degrees, wing = height of the plate standing beside the neck"""
    A = bone(**{SIDE[sg] + "Arm": 1.0}); x1 = 0.150; c = limb_grid("pauldron", "arm", sg, x0, x1, lambda V, PH: 0.0165 + (np.interp(x0 + (x1 - x0) * V, *np.array(top, float).T) - 0.0165) * np.clip(np.cos(np.radians(PH)), 0, 1) ** 1.1, ST, nv=22, nu=64); rnd = lambda t: 1 - 0.42 * np.clip((t - 0.45) / 0.55, 0, 1) ** 1.4 - 0.10 * np.clip(1 - t / 0.25, 0, 1) ** 2; b = c.P.shape[1]
    armor_plate(pc, c, lambda q: slant * abs(2 * q - 1) ** 1.6, 1.0, lambda t: -rear / 360 * rnd(t), lambda t: front / 360 * rnd(t), 0.0, ST, weights=A, rim=0.0065, stud=stud, nv=21, nu=41, name="shoulder"); lp = lambda x, v: (np.clip(v, 0, 1) * (c.P.shape[0] - 1), np.asarray(x) / 360 * b)
    ph = np.linspace(-rear * 0.60, front * 0.60, 31); s = np.where(ph < 0, ph / (rear * 0.60), ph / (front * 0.60)); v, u = lp(ph, 0.955); B_, N = c.at(v, u), unit(c.at(v, u, outward(c))); h = wing * np.cos(np.pi / 2 * np.clip(np.abs(s), 0, 1)) ** 0.9; t = np.linspace(-0.12, 1, 6)[:, None]; P = B_[None] + N[None] * (h * t + 0.004 * t)[..., None] + np.array([-sg, 0, 0]) * (0.012 * np.clip(t, 0, 1) ** 1.6 * (h / wing))[..., None]
    w = Cloth("wing", P, np.dstack([np.broadcast_to(np.radians(ph) * .06, P.shape[:2]), t * .05 + 0 * h]) * tile(ST), ST, np.broadcast_to(A, P.shape[:2] + (NB,)).copy()); plate(pc, w, 0.0035, "plain", 0.0060)
    for i in (1, -1):
        line_on(pc, c, [(i * x, v) for x, v in line], 0.0006, A, 0.0048, 0.0042, lp, 24, "flute")
    return c, lp


def elbow(pc, sg, ST, cen, span, bulge, low, border=0.012, x0=0.522, x1=0.396):
    """domed elbow plate, furthest out at the angle low, open in front, with riveted borders"""
    A = bone(**{SIDE[sg] + "Arm": 1.0}); d = limb_grid("elbow", "arm", sg, x0, x1, lambda V, PH: 0.0140 + bulge * (1 - np.abs(2 * V - 1)) ** 0.85 * np.clip(0.30 + 0.70 * np.cos(np.radians(PH - low)), 0.10, 1), ST, nv=22, nu=64); a, b = (cen - span) / 360, (cen + span) / 360; ld = lambda x, v: (np.clip(v, 0, 1) * (d.P.shape[0] - 1), np.asarray(x) / 360 * d.P.shape[1])
    armor_plate(pc, d, 0.0, 1.0, a, b, 0.0, ST, weights=A, rim=0.0050, nv=17, nu=37, name="cop"); line_on(pc, d, [(cen - span * .7, 0.5), (cen + span * .7, 0.5)], 0.0006, A, 0.0050, 0.0045, ld)
    for lo, hi in ((0.0, 0.19), (0.81, 1.0)):
        armor_plate(pc, d, lo, hi, a, b, 0.0030, ST, weights=A, rim=0.0042, nv=7, nu=37, lip=border if lo else 0.0, flare=0.0 if lo else border, name="border"); studs(pc, d, [(x, (lo + hi) / 2) for x in np.linspace(cen - span + 14, cen + span - 14, 6)], 0.0062, A, 0.0042, ld)


# ---------------------------------------------------------------- skirt, waist and hanging plates
_FZ = np.arange(0.60, 1.121, 0.02); _FT = np.arange(-180.0, 180.0, 5.0); _FR = np.maximum.accumulate(np.where((_FZ > 0.80)[:, None] & (_FZ < 1.09)[:, None], hipR(*np.meshgrid(_FT, _FZ)), 0)[::-1])[::-1] * (1 - sstep(48, 80, np.abs(_FT)))[None]
fallR = ring_interp(_FR, _FZ, _FT)


def widen(c, width, base, clear=0.036):
    """draws a grid out sideways: what lies base metres off the skirt surface ends at width(z), the outline in the picture"""
    z = np.linspace(0.60, 1.18, 59); s = np.maximum(width(z) / (HR(0 * z + 90.0, z) + base), 0.96); c.P = c.P * np.stack([np.interp(c.P[..., 2], z, s), 1 + 0 * c.P[..., 0], 1 + 0 * c.P[..., 0]], -1)
    z = c.P[..., 2]; d = c.P[..., 1] - cy(z); r = np.maximum(np.hypot(c.P[..., 0], d), 1e-6); t = np.degrees(np.arctan2(c.P[..., 0], -d)); m = fallR(t, np.minimum(z, 1.10)); g = np.where((m > 0.05) & (z < 1.10), np.maximum(m + clear - r, 0) * (1 - sstep(48, 80, np.abs(t))), 0); c.P[..., 1] -= g; return c


def polar(c, t0, t1):
    a, b = c.P.shape[:2]; Z = c.P[..., 2].mean(1); return lambda t, z: (np.interp(z, Z, np.arange(a)), (np.asarray(t, float) - t0) / (t1 - t0) * (b - 1))


def skirt(pc, mat, width, hem=0.708, rag=0.072):
    def gore(nm, e0, e1, side, lay, front=None, seed=1):
        c = panel(nm, e0, e1, lambda a: hem + 0 * a, side, lay, (0, 0), ztop=1.115, front=front, mat=mat); widen(c, width, lay + 0.012, 0.0155); c.UV = np.dstack([np.radians(c.th) * 0.21 / 0.5, 0.14 + 0.84 * (c.z - hem) / 0.41]); c.on_layers = 0.004; c.max_off = 0.006
        def hang(p):
            _p, _n, _w, d = edge_of(c, "hem")[:4]; log("HEM", nm, side, "z", _p[:, 2].min().round(3), _p[:, 2].max().round(3), "drop", d.mean(0).round(2), "y", _p[:, 1].min().round(3)); ragged_hem(p, c, depth=rag, tear=0.060, seed=seed)
        CLOTHS.append((pc, c, hang))
    for sg in (1, -1):
        gore("side", lambda z: 0 * z + sg * 56, lambda z: sg * np.interp(z, [0.64, 0.80], [175.0, 180.4]), sg, 0.010, seed=3 + sg); gore("front", lambda z: sg * np.interp(z, [0.66, 0.80, 0.95, 1.02], [19.0, 14.0, 7.0, 1.0]), lambda z: 0 * z + sg * 64, sg, 0.022, "over", 6 + sg)


def waist_plates(pc, ST, width, front, rear, top=1.138):
    """three hoops closed all round; front and rear: their lower edges from the top one down, each [(|x|, z)]"""
    Hp = bone(Hips=1.0)
    for edges, d, m in ((front, (-94, 94), 0.0300), (rear, (90, 270), 0.0275)):
        c = widen(torso_grid("fauld", HR, lambda t: 0 * t + 0.970, lambda t: 0 * t + 1.160, m, ST, *d, nv=26, nu=110), width, m); lo = picture(c); q = np.sin(np.pi / 2 * np.linspace(-1, 1, 33 if FAST else 57)); x = q * 0.232; hi = np.maximum(top - (0.018 * (1 - np.abs(q)) if edges is front else 0), 0) + 0 * x
        for k, e in enumerate(edges):
            z = tab(*e)(np.abs(x)); patch(pc, c, x, z, hi, 0.0075 - 0.0037 * k, Hp, ST, lo, n=7, tilt=0.0030, rim=0.0048, back=k == 2, tag=f"hoop{k}"); studs(pc, c, [(s * a, float(tab(*e)(a)) + 0.012) for s in (1, -1) for a in ((.036,) if k == 1 else (.075, .150) if k == 2 else ())], 0.0145 - 0.0037 * k, Hp, 0.0036, lo); hi = z + 0.014


def hip_plates(pc, sg, ST, width, z0, tip, inner, straps, mid=55.0, end=118.0):
    """hanging plates over the hip: z0 = height of each lower edge at the front corner; the lowest one is drawn down to the point tip"""
    g = skirt_grid("tasset", sg * 10, sg * 140, 0.760, 1.070, 0.0330, ST, sg, nv=34, nu=70); widen(g, width, 0.0330); lo = polar(g, sg * 10, sg * 140); rowz = g.P[..., 2].mean(1); n = len(z0); hi = None
    for k, z in enumerate(z0):
        a = inner[k]; t = np.linspace(a, end - (a - inner[0]), 23 if FAST else 37); r = np.where(t < mid, (mid - t) / (mid - a), (t - mid) / (end - (a - inner[0]) - mid)); e = z - (z - tip) * (1 - r) ** 1.05 if k == n - 1 else z + 0.017 * (1 - r ** 2) + 0.010 * np.exp(-r * 9); W = g.W[int(np.interp(z + 0.02, rowz, np.arange(len(rowz))))].mean(0)
        patch(pc, g, sg * t, e, (0 * e + 1.052) if hi is None else np.interp(t, *hi), 0.0100 - 0.0025 * k - 0.004 * (k == 0), W, ST, lo, n=7, tilt=0.0035, ridge=0.003, rim=0.0052, back=True, tag=f"hip{k}"); hi = (t, e + 0.016); studs(pc, g, [(sg * (a + 4.5), z + 0.020), (sg * (end - (a - inner[0]) - 4.5), z + 0.020)], 0.0125 - 0.0025 * k, W, 0.0040, lo)
    W = g.W[int(np.interp(1.0, rowz, np.arange(len(rowz))))].mean(0)
    for (t0, za), (t1, zb) in straps:
        strap_on(pc, g, [(sg * t0, za), (sg * t1, zb)], 0.0205, 0.023, 0.52, W, lo, 12)


def girdle(pc, half, zf, zs, pouch_z, tongue, rings, dip=0.030, off=0.036):
    """belt with buckle, the loose end tucked under and hanging, rings with chains at the front and the back, pouch on his right. zf, zs: height of its middle in front and at the sides"""
    z90 = np.linspace(1.06, 1.18, 13); sx = np.maximum(half / (HR(0 * z90 + 90, z90) + off), 0.80); RW = lambda t, z: (HR(t, z) + off) * (1 + (np.interp(z, z90, sx) - 1) * np.sin(np.radians(t)) ** 2) - off; zb = lambda t: zs - (zs - zf) * np.clip(np.cos(np.radians(np.asarray(t, float))), 0, 1) ** 1.5
    at = belt(pc, zb, 0.040, 0.0050, off + 0.004, R=RW, buckle_th=-3.0, buckle_size=1.20, tongue=tongue, tongue_th=17.0, clear=0.058, holes=5, tip=True)
    q = [at(t, dz) for t, dz in zip(np.linspace(0, 32, 14), np.linspace(0.0, -dip, 14))]; P = np.array([p + o * (0.0055 + 0.004 * np.sin(np.pi * i / 13)) for i, (p, o, _) in enumerate(q)]); O = np.array([o for _, o, _ in q]); W = np.array([w for *_, w in q]); pc.ribbon(P, O, W, 0.036, 0.0045, "strap", flat=True, tag="end", taper=[1] * 12 + [0.92, 0.45])
    for i in (3, 6, 9):
        pc.torus(P[i] + O[i] * 0.003, O[i], 0.0032, 0.0010, W[i], seg=10, ring=4, tag="eyelet")
    sf = lambda t, z: HR(t, z) + 0.048
    for a, b, drop, sag in rings:                                  # ring under a belt loop, chain on to the hip plate
        for sg in (1, -1):
            q, n, w = at(sg * a); pc.ribbon(np.array([q + UP * 0.040 * k + n * 0.0025 for k in np.linspace(-0.85, 0.60, 8)]), n, w, 0.021, 0.0045, "strap", flat=True, tag="loop"); p, o, w2 = at(sg * b, -drop); e = (p + o * 0.030, o, w2); hung_chain(pc, (q + n * 0.006 - UP * 0.030, n, w), e, sag, 0.0095, 0.0028, 0.019, 0.010, sf)
    q, o, w = at(-97.0); up_ = unit(UP - o * 0.26); p = q + o * 0.022 + UP * (pouch_z - q[2]); pouch(pc, p, o, w, 0.095, 0.130, 0.046, flap_mat="leather", up=up_)
    for s in (-1, 1):
        d = np.cross(UP, o) * s * 0.026; P = np.array([q + d + o * (-0.012 + 0.046 * k) + UP * (0.018 + (pouch_z + 0.012 - q[2] - 0.018) * k) for k in np.linspace(0, 1, 8)]); pc.ribbon(P, o, w, 0.017, 0.004, "strap", flat=True, tag="hanger")
    return at


# ---------------------------------------------------------------- legs
def leg_plates(pc, sg, ST, n1, n2, cop_top, cop_low, lame_low, stud=0.0):
    """thigh plate, two pointed lames, knee and the lame under it, each lower plate over the one above; n1, n2, cop_top: (side, peak) of the upper edges, cop_low, lame_low: (side, point) of the lower ones"""
    U, L = bone(**{SIDE[sg] + "UpLeg": 1.0}), bone(**{SIDE[sg] + "Leg": 1.0}); c = limb_grid("thigh", "leg", sg, 0.390, 0.775, 0.0, ST, nv=38); vz = lambda z: (z - 0.390) / 0.385; ed = lambda p: (lambda q: vz(p[0] + (p[1] - p[0]) * gable(q) ** 1.05)); kw = dict(mat=ST, nv=11, nu=27)
    armor_plate(pc, c, vz(n1[0] - 0.025), vz(0.770), -0.235, 0.250, 0.0095, weights=U, ridge=0.006, rim=0.0040, name="cuisse", **kw); armor_plate(pc, c, vz(n2[0] - 0.025), ed(n1), -0.235, 0.250, 0.0125, weights=U, ridge=0.006, rim=0.0045, stud=stud, name="lame1", **kw); armor_plate(pc, c, vz(cop_top[0] - 0.030), ed(n2), -0.235, 0.250, 0.0155, weights=U, ridge=0.006, rim=0.0045, stud=stud, name="lame2", **kw)
    armor_plate(pc, c, ed(lame_low), vz(cop_low[0] + 0.030), -0.215, 0.230, 0.0125, weights=L, ridge=0.008, rim=0.0045, name="lame_low", **kw); armor_plate(pc, c, ed(cop_low), ed(cop_top), -0.235, 0.250, 0.0180, mat=ST, weights=U, bulge=0.013, ridge=0.013, rim=0.0055, nv=17, nu=27, name="cop"); studs(pc, c, [(0, cop_top[1] - 0.012)], 0.0330, U, 0.0038, tube(c, 0.005))


def knee_wing(pc, sg, w, ST, z=0.533, high=0.074, shape=(0.10, 0.40, 0.50, 0.46, 0.30)):
    """two lobes standing out beside the knee, pinched at the rivet"""
    p = leg_ring(sg)(np.full((1, 3), z), np.array([[80.0, 90.0, 100.0]]), 0.018)[0, 1]; n = unit(np.array([sg, 0.12, 0.0])); f = unit(np.cross(UP, n)); f = f * (1 if f[1] > 0 else -1); g = np.linspace(-1, 1, 13); A, C = np.meshgrid(g, g, indexing="ij"); P = p + UP * (A * high)[..., None] + f * (C * 0.050 + 0.006)[..., None] + n * (0.026 * np.abs(A) ** 1.3 + 0.004 * C ** 2)[..., None]
    k = Cloth("wing", P, np.dstack([C * 0.050, A * high]) * tile(ST), ST, np.broadcast_to(w, (13, 13, NB)).copy()); k.N = np.broadcast_to(n, P.shape).copy(); h = lambda q: np.interp(q, np.linspace(0, 1, len(shape)), shape); armor_plate(pc, k, lambda q: 0.5 - h(q), lambda q: 0.5 + h(q), 0.02, 0.98, 0.0, ST, weights=w, rim=0.0050, name="wing"); pc.bead(p + n * 0.004, n, 0.007, 0.005, w, "plain")


def back_straps(pc, sg, w, zs):
    for z, of in zs:
        ring_strap(pc, "leg", sg, z, of, 0.022, 0.20, 0.60, None, w); q = limb_grid("tab", "leg", sg, z - 0.014, z + 0.014, of + 0.004, "leather", nv=6); t = tube(q, 0.5); P, N, W = lay_on(q, t, np.array([-0.075, 0.075]), np.array([z, z]), None, outward(q)); rivets(pc, P, N, W, 0.0040); i = np.argmax(P[:, 0] * sg); al = lay_on(q, t, np.array([0.070, 0.080]), np.array([z, z]), None, outward(q))[0]; buckle(pc, P[i], N[i], al[1] - al[0], W[i], 0.022)


_foot = gear.foot_grid
def long_toe(*a, **k):
    """the shoe's sheet drawn out a little to a rounded point"""
    c = _foot(*a, **k); m = c.P.mean(1); d = unit((m[0] - m[-1]) * [1, 1, 0]); t = np.linspace(0, 1, len(c.P)); k = np.clip(1 - t / 0.55, 0, 1)[:, None, None]; e = m[:, None] * [1, 1, 0]; c.P = e + (c.P - e) * (1 - 0.34 * k ** 1.5 * [1, 1, 0.7]) + d * (0.014 * np.clip(1 - t / 0.42, 0, 1) ** 1.5)[:, None, None]; return c
gear.foot_grid = long_toe


def shin(pc, sg, ST, chevrons, calf_top, stud=0.0):
    """greave with its keel, calf plate, and chevron plates [(side z, point z)] from the top one down"""
    L = bone(**{SIDE[sg] + "Leg": 1.0}); c = limb_grid("greave", "leg", sg, 0.078, 0.455, 0.0, ST, nv=34, nu=64); vz = lambda z: (z - 0.078) / 0.377; kw = dict(weights=L, mat=ST)
    armor_plate(pc, c, lambda q: vz(0.080 + 0.034 * np.sin(np.pi * q) ** 0.8), lambda q: vz(0.418 + 0.032 * gable(q)), -89 / 360, 91 / 360, 0.0105, ridge=0.009, flare=0.013, name="shin", nv=27, nu=27, rim=0.0060, stud=stud, **kw)
    armor_plate(pc, c, lambda q: vz(0.080 + 0.018 * np.sin(np.pi * q)), vz(calf_top), 0.5 - 95 / 360, 0.5 + 95 / 360, 0.0115, ridge=0.001, flare=0.013, lip=0.006, name="calf", nv=27, nu=25, rim=0.0065, **kw)
    for k, (a, b) in enumerate(chevrons):
        armor_plate(pc, c, lambda q: vz(a + (b - a) * gable(q) ** 1.05), lambda q: vz(0.418 + 0.032 * gable(q)), -84 / 360, 86 / 360, 0.0165 - 0.0030 * k, ridge=0.009, rim=0.0045, name=f"chevron{k}", nv=9, nu=27, **kw)
