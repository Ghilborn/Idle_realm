"""Male tier 4 plate: horned helmet, scaled cuirass, winged shoulders, gauntlets, tassets, aprons and greaves of dark green-grey scales with copper edges over
brown leather and a torn brown skirt. Plate positions (x, z in metres) are read off the owner's front and back pictures, which stand in the body's own scale.

  python tools/blender/outfit56/parallel.py tools/blender/outfit56/outfits/plate_tier_4_m.py "<FOLDER>/source" --fast
"""
import os
import sys

os.environ["OUTFIT_SEX"] = "m"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gear
from gear import *
from mathutils.bvhtree import BVHTree
from scipy.signal import find_peaks

TILE["drake"] = 0.5; TILE["dark"] = 0.1; TILE["quilt"] = 0.20; ST = "drake"
name = lambda slot, sg=0: f"{SX}_{slot}_plate_tier_4" + {0: "", 1: ".L", -1: ".R"}[sg]
gable = lambda q: 1 - abs(2 * q - 1)
_VR = np.random.default_rng(41)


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


def row(pc, c, tips, length, w=None, sag=0.012, loc=None, mirror=True, conv=1.0, lift=0.002, tilt=0.005, crest=0.004, mid=1.5, horn=None, cap=None, thick=0.003, mat="scale", broad=2.0, name="scale"):
    """One plate row with a point at each of tips [(x, z)] and hollow arcs between them, a sharp ridge running up from every point. x from the middle outward when mirror. length: how far the plate runs on under the
    next row (negative: the points stand up); conv: how the ridges draw together over that length; horn: how far each point stands out"""
    t = np.array(tips, float); h = np.zeros(len(t)) if horn is None else np.asarray(horn, float)
    if mirror:
        k = 1 if t[0, 0] == 0 else 0; t = np.vstack([t[::-1] * [-1, 1], t[k:]]); h = np.r_[h[::-1], h[k:]]
    n = len(t) - 1; am = [mid if abs(t[j, 0] - t[:, 0].mean()) < 1e-6 else 1.0 for j in range(n + 1)]; m, k = (7, 6) if FAST else (11, 11); X, S = np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, k) ** 1.2); loc = loc or picture(c); no = outward(c); o = 1 - S; cr = np.abs(2 * X - 1)
    for j in range(n):
        x = (t[j, 0] + (t[j + 1, 0] - t[j, 0]) * X) * (1 + (conv - 1) * S); zl = t[j, 1] + (t[j + 1, 1] - t[j, 1]) * X; e = zl + sag * np.sin(np.pi * X) ** 0.85; P, N, W = lay_on(c, loc, x, e + (zl + length - e) * S, cap, no)
        if w is not None:
            W = np.broadcast_to(w, P.shape[:2] + (NB,))
        s = X < 0.5; P = P + N * (lift + tilt * o ** 1.2 + crest * np.where(s, am[j], am[j + 1]) * cr ** 1.5 * (0.4 + 0.6 * o) + np.where(s, h[j], h[j + 1]) * o ** 2.2 * cr ** broad)[..., None]; g = _VR.integers(0, 4, 2); I = P - N * thick
        faces(pc, P, cell(X, 0.66 * S, g), mat, W, N, name); faces(pc, I, cell(X, 0.15 + 0.2 * S, g), mat, W, -N, name + "_in"); underlayer(P, W)
        for p, q, y, wt, nn in [(P[0], I[0], X[0], W[0], N[0])] + ([(P[:, 0], I[:, 0], S[:, 0], W[:, 0], N[:, 0])] if j == 0 else []) + ([(P[:, -1], I[:, -1], S[:, 0], W[:, -1], N[:, -1])] if j == n - 1 else []):
            Y = np.broadcast_to(y, (2, len(y))); pc.cloth(Cloth(name + "_rim", np.stack([p, q]), cell(Y, np.array([[0.002], [0.030]]) * np.ones_like(Y), g), mat, np.stack([wt, wt]), wrap=False))


def kites(pc, c, tips, hw, length, w=None, loc=None, drop=0.040, lift=0.002, tilt=0.0066, crest=0.0046, mid=1.7, cap=None, thick=0.0025):
    """Single pointed scales, folded down the middle, one with its point at each of tips [(x, z) or (x, z, size)]; x other than 0 is mirrored. hw: half width, drop: height of the slanting lower edges"""
    loc = loc or picture(c); no = outward(c); m, k = (5, 6) if FAST else (8, 10); X, S = np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, k) ** 1.15)
    for q in tips:
        for sx in ((1,) if q[0] == 0 else (1, -1)):
            z = q[2] if len(q) > 2 else 1.0; g = _VR.integers(0, 4, 2); y0 = z * drop * X ** 1.12
            for sd in (1, -1):
                y = y0 + (length * z - y0) * S; P, N, W = lay_on(c, loc, sx * q[0] + sd * hw * z * X, q[1] + y, cap, no); f = np.clip(1 - y / (length * z), 0, 1)
                if w is not None:
                    W = np.broadcast_to(w, P.shape[:2] + (NB,))
                P = P + N * (lift + tilt * f ** 1.1 + crest * (mid if q[0] == 0 else 1.0) * (1 - X) ** 1.5 * f ** 1.6)[..., None]; faces(pc, P, cell(0.5 * X, 0.72 * S, g), "scale", W, N, "kite"); underlayer(P, W)
                I = P[0] - N[0] * thick; Y = np.broadcast_to(0.5 * X[0], (2, m)); pc.cloth(Cloth("kite_rim", np.stack([P[0], I]), cell(Y, np.array([[0.002], [0.030]]) * np.ones_like(Y), g), "scale", np.stack([W[0], W[0]]), wrap=False))


def line_on(pc, c, pts, off, w, width=0.0045, thick=0.0035, loc=None, n=40, tag="line", closed=False, row_="plain"):
    """a thin rolled edge along places on a grid"""
    p = np.array(pts, float); s = np.linspace(0, 1, len(p)); t = np.linspace(0, 1, n); P, N, W = lay_on(c, loc or picture(c), np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1]), None, outward(c)); pc.ribbon(P + N * off, N, W if w is None else np.broadcast_to(w, (n, NB)), width, thick, row_, closed=closed, tag=tag)


def studs(pc, c, pts, off, w, r=0.0042, loc=None):
    p = np.array(pts, float); P, N, W = lay_on(c, loc or picture(c), p[:, 0], p[:, 1], None, outward(c)); rivets(pc, P + N * off, N, W if w is None else np.broadcast_to(w, W.shape), r)


# widths of the picture: half the outline at each height
WAISTW = lambda z: np.interp(z, [1.08, 1.12, 1.16, 1.20, 1.25, 1.30, 1.36, 1.42], [0.176, 0.174, 0.174, 0.184, 0.197, 0.204, 0.209, 0.210])
SKIRTW = lambda z: np.interp(z, [0.64, 0.70, 0.78, 0.82, 0.86, 0.90, 0.94, 0.98, 1.02, 1.06, 1.10, 1.14, 1.18], [0.272, 0.272, 0.266, 0.254, 0.252, 0.244, 0.235, 0.223, 0.213, 0.202, 0.188, 0.178, 0.174])
HR = lambda t, z: np.maximum(hipR(t, z), skirtR(t, z))


def broad(c, lay=0.0):
    """draws a grid round the hips out sideways, so that the outermost plates (0.036 off the skirt) end at the outline of the picture"""
    z = np.linspace(0.62, 1.18, 57); s = np.maximum(SKIRTW(z) / (HR(0 * z + 90.0, z) + 0.036), 0.97); c.P = c.P * np.stack([np.interp(c.P[..., 2], z, s), 1 + 0 * c.P[..., 0], 1 + 0 * c.P[..., 0]], -1); return c


_foot = gear.foot_grid
def long_toe(*a, **k):
    """the shoe's sheet drawn out a little to a rounded point"""
    c = _foot(*a, **k); m = c.P.mean(1); d = unit((m[0] - m[-1]) * [1, 1, 0]); t = np.linspace(0, 1, len(c.P)); k = np.clip(1 - t / 0.62, 0, 1)[:, None, None]; e = m[:, None] * [1, 1, 0]; c.P = e + (c.P - e) * (1 - 0.52 * k ** 1.5 * [1, 1, 0.9]) * [0.93, 0.93, 0.95] + d * (0.022 * np.clip(1 - t / 0.42, 0, 1) ** 1.5)[:, None, None]; return c
gear.foot_grid = long_toe


# ================================================================ HEAD
HX = lambda z: np.interp(z, [1.60, 1.63, 1.666, 1.70, 1.73, 1.76, 1.79, 1.83, 1.86, 1.90], [0.088, 0.104, 0.109, 0.101, 0.103, 0.109, 0.112, 0.102, 0.087, 0.05])      # half width of the shell, from the front picture


def shell(c, beak=False):
    """the helmet's outline: width from the front picture, front and back profile from the side picture"""
    x, y, z = np.moveaxis(c.P, -1, 0); y = y - HEAD_Y; m = np.array([np.abs(r).max() for r in x]); zr = z.mean(1); s = np.interp(z, np.maximum.accumulate(zr + np.arange(len(zr)) * 1e-9), np.where(zr < 1.87, HX(zr) / np.maximum(m, 1e-6), 1.0)); s = np.clip(s, 0.80, 1.25); bk = np.clip(y / 0.10, 0, 1); bk = bk * bk * (3 - 2 * bk); x = x * s
    y = y + bk * np.interp(z, [1.60, 1.645, 1.665, 1.69, 1.72, 1.76, 1.80, 1.85, 1.90], [0.040, 0.030, 0.014, 0.001, -0.003, 0.0, 0.004, 0.003, 0.0])
    if beak:
        f = np.clip(-y / 0.12, 0, 1) ** 2.2 * np.clip(1 - np.abs(x) / 0.112, 0, 1) ** 0.75; y = y - f * np.interp(z, [1.59, 1.62, 1.66, 1.70, 1.735, 1.77, 1.80], [0.010, 0.006, 0.010, 0.022, 0.036, 0.036, 0.030])
    c.P = np.stack([x, y + HEAD_Y, z], -1); return c


def crown(k, nv=44, nu=49):
    """the skull seen from the ears: u runs from ear to ear (angle b from the middle, -80..80), v from the brow (angle a = -20) over the top (90) down the back (170)"""
    C = Vector((0, HEAD_Y, 1.775)); a, b = k.P.shape[:2]; F = [(i * b + j, i * b + (j + 1) % b, (i + 1) * b + (j + 1) % b, (i + 1) * b + j) for i in range(a - 1) for j in range(b)]; V = np.vstack([k.P.reshape(-1, 3), k.P[-1].mean(0)[None]]); F += [((a - 1) * b + j, (a - 1) * b + (j + 1) % b, len(V) - 1) for j in range(b)]
    T = BVHTree.FromPolygons([tuple(p) for p in V], F); A, B_ = np.radians(np.meshgrid(np.linspace(-20, 170, nv), np.linspace(-80, 80, nu), indexing="ij")); D = np.stack([np.sin(B_), -np.cos(A) * np.cos(B_), np.sin(A) * np.cos(B_)], -1); R = np.full(A.shape, np.nan)
    for i in np.ndindex(A.shape):
        h = T.ray_cast(C, Vector(D[i]), 0.4); R[i] = np.nan if h[0] is None else h[3]
    R = np.where(np.isfinite(R), R, np.nanmean(R)); R = gaussian_filter(R, 1.0, mode="nearest"); return Cloth("crown", np.array(C) + D * R[..., None], np.dstack([B_, A]), ST, np.broadcast_to(bone(Head=1.0), A.shape + (NB,)).copy())


def head():
    pc = Piece(name("head")); H = bone(Head=1.0); sh = dict(top=0.006, peak=0.003, mat=ST); D = lambda t: abs((t + 180) % 360 - 180); log("HEAD", HEAD_Y, HTOP, HAX)
    top_ = lambda d: np.interp(d, [0, 7, 14, 50, 56, 90], [1.738, 1.752, 1.757, 1.771, 1.776, 1.776]); bot = lambda d: np.interp(d, [0, 14, 50, 56], [1.728, 1.742, 1.758, 1.772])      # the eye slit: brow above it, visor below
    zlow = lambda t: float(np.interp(D(t), [0, 7, 14, 50, 56, 78, 90, 104, 110, 180], [1.738, 1.752, 1.757, 1.771, 1.780, 1.786, 1.782, 1.750, 1.665, 1.658]))
    k = shell(helm_grid("skull", zlow, 0.0055, prow=0.014, **sh)); dome(pc, k, 0.003, None); full = shell(helm_grid("whole", 1.655, 0.0055, prow=0.014, **sh)); g = crown(full); amin = lambda b: np.degrees(np.arcsin(np.clip((top_(np.abs(b)) + 0.002 - 1.775) / (0.128 * np.cos(np.radians(b))), -0.5, 0.9))); loc = lambda x, z: (np.clip((np.maximum(z, amin(x)) + 20) / 190, 0, 1) * (g.P.shape[0] - 1), np.clip((np.asarray(x) + 80) / 160, 0, 1) * (g.P.shape[1] - 1))
    B_ = (0, 30, 52, 74)                                           # ridges, as the horns stand in the front picture
    for a, hn, ln in ((158, (0.006, 0.004, 0.003, 0.0), -48), (134, (0.010, 0.007, 0.005, 0.0), -46), (108, (0.012, 0.008, 0.007, 0.0), -46), (82, (0.015, 0.010, 0.010, 0.003), -46), (56, (0.012, 0.008, 0.007, 0.002), -42), (34, (0.013, 0.009, 0.007, 0.001), -38), (13, (0.008, 0.005, 0.004, 0.0), -31)):
        row(pc, g, [(b, a - 0.05 * b * (a > 100)) for b in B_], ln - 10 * (a > 150), H, sag=-11.0, loc=loc, lift=0.0005, tilt=0.0045, crest=0.0045, mid=1.7, horn=hn, broad=1.7)
    for z0, dz in ((1.659, 0.0), (1.703, 0.0), (1.745, 0.002), (1.789, 0.004)):      # level rows down the back to the nape
        row(pc, k, [((180 + b) / 360 + 0.5, k.v(180 + b, z0 + dz * abs(b) / 30 - (0.0 if z0 > 1.67 else 0.006 * (abs(b) > 5)))) for b in (-73, -52, -30, 0, 30, 52, 73)], 0.24, H, sag=0.030 if z0 > 1.67 else 0.012, loc=share(k), mirror=False, lift=0.0010, tilt=0.0045, crest=0.0045, mid=1.7, horn=[0.001] * 7)
    # the visor: a beak that is furthest out at the slit
    v = shell(helm_grid("visor", 1.597, 0.0085, prow=0.004, **sh), True); vz = np.vectorize(lambda t, z: v.v(t, z)); lv = lambda t, z: (np.clip(vz(t, np.minimum(z, np.where(np.abs(t) < 54, bot(np.abs(t)) - 0.001, 2.0))), 0, 1) * (v.P.shape[0] - 1), (np.asarray(t, float) / 360 + 0.5) * v.P.shape[1])
    low = lambda d: np.interp(d, [0, 25, 60, 84], [1.599, 1.622, 1.656, 1.668]); up = lambda d: np.where(d < 54, bot(d), np.interp(d, [54, 60, 78, 86, 98], [1.772, 1.800, 1.812, 1.806, 1.780])); sd = lambda z: np.interp(z, [1.660, 1.70, 1.74, 1.77, 1.785], [86, 73, 75, 88, 100])      # rear edge round the ear
    nq, nt = (45, 16) if FAST else (97, 30); q = np.linspace(-1, 1, nq); t = np.linspace(0, 1, nt); Q, T = np.meshgrid(q, t); d = np.abs(Q) * 100; d = np.minimum(d, 100); z = low(np.minimum(d, 84)) + (up(d) - low(np.minimum(d, 84))) * T; d = np.minimum(d, sd(z)); d = np.minimum(d, 100); FV, FU = lv(np.sign(Q) * d, z); no = outward(v)
    P = v.at(FV, FU); N = unit(v.at(FV, FU, no)); P = P + N * (0.002 + 0.004 * np.clip(1 - d / 12, 0, 1) + 0.007 * sstep(1.690, 1.660, z) * sstep(45, 75, d))[..., None]; L = np.dstack([np.radians(Q * 100) * 0.11, z]) * tile(ST); vis = Cloth("visor", P, L, ST, np.broadcast_to(H, P.shape[:2] + (NB,)).copy()); vis.N = N; plate(pc, vis, 0.003, "plain", 0.0050)
    pin = lambda th, zz, off, **kw: line_on(pc, v, list(zip(th, zz)), off, H, loc=lv, **kw)
    for i, zc in enumerate((1.700, 1.668, 1.636)):                 # chevron plates down the middle, one under the other
        row(pc, v, [(0, zc), (13, zc + 0.020), (30 - 3 * i, zc + 0.044 - 0.004 * i)], 0.040, H, sag=0.005, loc=lv, lift=0.0030, tilt=0.0035, crest=0.0022, mid=2.0, thick=0.002)
    for s in (1, -1):
        for t0, z0, z1, wd in ((22, 1.708, 1.733, 7), (33, 1.716, 1.742, 6), (21, 1.677, 1.698, 6), (31, 1.688, 1.712, 6), (24, 1.652, 1.668, 5)):      # breathing holes, slanting up and out
            y = np.linspace(0, 1, 9); a, b = np.meshgrid(np.linspace(-1, 1, 5), y); w_ = np.sin(np.pi * np.clip(b, 0.03, 0.97)) ** 0.7; th = s * (t0 + 11 * (b - 0.5) + a * w_ * wd * 0.55); fv, fu = lv(th, z0 + (z1 - z0) * b); p = v.at(fv, fu); n = unit(v.at(fv, fu, no)); faces(pc, p + n * 0.0092, np.dstack([a, b]), "dark", np.broadcast_to(H, p.shape[:2] + (NB,)), n, "hole"); pin(th[:, 4], z0 + (z1 - z0) * y, 0.0094, width=0.0024, thick=0.0022, n=9)
        studs(pc, v, [(s * 84, 1.795), (s * 66, 1.668), (s * 56, 1.660)], 0.0085, H, 0.0048, lv)
        lk = lambda t_, z_: (np.array([k.v(p, r) for p, r in zip(np.ravel(t_), np.ravel(z_))]) * (k.P.shape[0] - 1), (np.asarray(t_) / 360 + 0.5) * k.P.shape[1]); studs(pc, k, [(s * 111, 1.742), (s * 111, 1.712), (s * 111, 1.680)], 0.0075, H, 0.0045, lk)
    t_ = np.linspace(-54, 54, 41); line_on(pc, k, list(zip(t_, [zlow(p) + 0.002 for p in t_])), 0.0030, H, 0.0058, 0.0045, lambda a, b: (0 * np.asarray(a) + 0.3, (np.asarray(a) / 360 + 0.5) * k.P.shape[1]), 41, "brow")
    j = shell(helm_grid("liner", 1.612, 0.0022, mat="dark")); j.P = (j.P - [0, HEAD_Y, 0]) * [0.95, 0.985, 1] + [0, HEAD_Y, 0]; e_ = np.exp(-(((np.abs(j.P[..., 1] - HEAD_Y - 0.012) / 0.046) ** 2 + ((j.P[..., 2] - 1.742) / 0.054) ** 2)) ** 2); X_ = np.abs(j.P[..., 0]); j.P[..., 0] = np.sign(j.P[..., 0]) * (X_ + e_ * np.maximum(0.1125 - X_, 0))      # room for the ears
    armor_plate(pc, j, j.v(0, 1.672), j.v(0, 1.815), 0.5 - 0.335, 0.5 + 0.335, 0.0, "dark", 0.0015, weights=H, rim=0, nv=13, nu=33, name="liner")
    skin_layer(pc, "leather2", lambda V: (V[:, 2] > 1.56) & (V[:, 2] < 1.78) & (np.abs(V[:, 0]) < 0.12), lift=0.0045, smooth=5, fine=not FAST, tag="chin", cuts=[((0, 0, 1.592), (0, 0, -1)), ((0, 0, 1.722), (0, 0, 1))]); return pc


# ================================================================ CHEST
def sleeve_uv(V):
    a = np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.490); return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.40, np.abs(V[:, 0])])


FRONT = [(0, 1.331), (0, 1.275), (0, 1.211), (0, 1.151), (.053, 1.411, .8), (.053, 1.361), (.057, 1.308), (.057, 1.248), (.055, 1.189), (.052, 1.139), (.088, 1.425, .8), (.0925, 1.378, .9), (.106, 1.339, .95), (.104, 1.281, .95), (.095, 1.2225, .9), (.087, 1.172, .85), (.083, 1.137, .8), (.124, 1.440, .8), (.129, 1.3975, .85), (.145, 1.365, .8), (.136, 1.315, .8), (.128, 1.266, .7)]
BACK = [(0, 1.366), (0, 1.302), (0, 1.252, .95), (0, 1.204, .9), (0, 1.163, .85), (.0625, 1.488), (.0650, 1.4545, .85), (.0625, 1.4025), (.058, 1.341), (.056, 1.288, .95), (.051, 1.243, .9), (.046, 1.200, .8), (.0445, 1.164, .75), (.096, 1.514, .9), (.103, 1.4725, .9), (.103, 1.4225, .9), (.098, 1.3695, .95), (.091, 1.3175, .9), (.083, 1.265, .85), (.077, 1.2225, .8), (.072, 1.184, .75), (.136, 1.441, .85), (.138, 1.396, .85), (.133, 1.347, .85), (.117, 1.293, .8), (.107, 1.245, .75), (.100, 1.207, .7), (.095, 1.172, .65)]


def gorget(pc):
    """collar and two broad collar plates, lying on the shoulders"""
    g = mantle_grid("gorget", length=per([0, 14, 32, 52, 70, 90, 120, 148, 180], [0.140, 0.124, 0.104, 0.090, 0.078, 0.074, 0.082, 0.098, 0.128]), neck=1.590, lift=0.0345, arms=False, folds=9, fold=0.0, flare=0.0, mat=ST, nv=26, nu=120); th = np.asarray(g.th)[0] if np.ndim(g.th) == 2 else np.asarray(g.th); a = np.radians(th)
    r = headR(th, 0 * th + 1.625) + 0.0120; top = per([0, 40, 90, 180], [1.592, 1.612, 1.632, 1.640])(th); T = np.stack([r * np.sin(a), HEAD_Y - r * np.cos(a), top], -1); k = np.linspace(0, 1, 6)[1:, None, None]; W0 = drop_arms(g.W)
    P = np.vstack([g.P, g.P[-1:] * (1 - k) + T * k]); P[-9:-1] = gaussian_filter1d(P, 1.2, axis=0, mode="nearest")[-9:-1]; W = np.vstack([W0, W0[-1:] * (1 - 0.5 * k) + bone(Neck=0.8, Spine2=0.2) * 0.5 * k]); m = P.shape[1]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))] * tile(ST)
    c = Cloth("gorget", P, np.dstack([np.broadcast_to(np.arange(m + 1) / m * 2, (len(P), m + 1)), np.broadcast_to(L[:, None], (len(P), m + 1))]), ST, smooth_grid(W, 4, wrap=True), wrap=True); plate(pc, c, 0.003, "plain", 0.0060); f = (np.degrees(np.arctan2(P[0, :, 0], -(P[0, :, 1] - HEAD_Y))) + 360) % 360; o = np.argsort(th % 360); idx = lambda t_: np.interp(np.asarray(t_) % 360, np.r_[(th % 360)[o], (th % 360)[o][0] + 360], np.r_[o, o[0] + (m if o[0] < o[-1] else 0)].astype(float)); st = float(idx(0.0)); sg_ = 1 if th[1] > th[0] else -1
    loc = lambda x, v: (np.clip(v, 0, 1) * (len(P) - 1), st + sg_ * np.asarray(x) / 360 * m)
    for v0, tilt, sag in ((0.0, 0.0030, 0.055), (0.25, 0.0040, 0.05), (0.46, 0.0040, 0.05)):      # front: three scalloped rows, each a chevron
        row(pc, c, [(0, v0), (24, v0 + 0.0), (48, v0 + 0.01), (74, v0 + 0.03)], 0.40, sag=sag, loc=loc, lift=0.0012, tilt=tilt, crest=0.0030, mid=1.8, thick=0.002)
    for v0, tilt in ((0.0, 0.0030), (0.38, 0.0045)):               # back: two smooth ones
        row(pc, c, [(180 + x, v0 + 0.0008 * abs(x)) for x in (-74, -37, 0, 37, 74)], 0.50, sag=0.02, loc=loc, mirror=False, lift=0.0012, tilt=tilt, crest=0.0022, mid=2.2, thick=0.002)
    studs(pc, c, [(x, v) for x, v in ((0, 0.10), (28, 0.12), (-28, 0.12), (54, 0.14), (-54, 0.14), (145, 0.13), (215, 0.13), (150, 0.70), (210, 0.70), (168, 0.70), (192, 0.70), (180, 0.71))], 0.0075, None, 0.0050, loc)
    for s in (62, -62, 122, -122):                                 # leather tabs that hold the shoulders
        P_, N_, W_ = lay_on(c, loc, np.full(8, float(s)), np.linspace(0.62, 0.02, 8), None, outward(c)); strap(pc, P_ + N_ * 0.0110, N_, W_, 0.030, 0.0040, None); rivets(pc, P_[[6]] + N_[[6]] * 0.0150, N_[[6]], W_[[6]], 0.0036)


def arm_plates(pc, sg):
    S, A, Fa = SIDE[sg], bone(**{SIDE[sg] + "Arm": 1.0}), bone(**{SIDE[sg] + "ForeArm": 1.0})
    c = limb_grid("pauldron", "arm", sg, 0.322, 0.150, lambda V, PH: 0.018 + 0.036 * np.clip(np.cos(np.radians(PH)), 0, 1) ** 1.3 * (0.74 + 0.26 * V), ST, nv=22, nu=64); lp = lambda x, v: (np.clip(v, 0, 1) * (c.P.shape[0] - 1), np.asarray(x) / 360 * c.P.shape[1]); rnd = lambda t: 1 - 0.42 * np.clip((t - 0.45) / 0.55, 0, 1) ** 2 - 0.10 * np.clip(1 - t / 0.3, 0, 1) ** 2
    armor_plate(pc, c, lambda q: 0.05 * abs(2 * q - 1), 1.0, lambda t: -118 / 360 * rnd(t), lambda t: 92 / 360 * rnd(t), 0.0, ST, weights=A, rim=0.0055, nv=17, nu=37, name="shoulder")
    for v0, hn, mx in ((0.0, 0.014, 72), (0.22, 0.017, 70), (0.44, 0.017, 66), (0.66, 0.012, 58)):      # four rows of thorns pointing outward and up
        row(pc, c, [(x, v0 + 0.0011 * abs(x)) for x in (-mx * 1.2, -mx * 0.8, -mx * 0.4, 0, mx * 0.36, mx * 0.70, mx)], 0.42, A, sag=0.085, loc=lp, mirror=False, lift=0.0015, tilt=0.0085, crest=0.0050, mid=1.4, horn=[0.004, hn * 0.8, hn, hn * 1.2, hn, hn * 0.8, 0.004], broad=2.4)
    armor_plate(pc, c, 0.84, 1.0, lambda t: -92 / 360 * (1 - 0.25 * t), lambda t: 74 / 360 * (1 - 0.25 * t), 0.0030, ST, weights=A, lip=0.040, name="collar", nv=11, nu=37, rim=0.0060)
    studs(pc, c, [(x, v) for x, v in ((84, 0.16), (84, 0.36), (78, 0.62), (-106, 0.16), (-106, 0.38), (-98, 0.62), (-80, 0.80))], 0.0022, A, 0.0052, lp)
    e = limb_grid("lames", "arm", sg, 0.402, 0.286, 0.0110, ST, nv=14, nu=64); le = lambda x, v: (np.clip(v, 0, 1) * (e.P.shape[0] - 1), np.asarray(x) / 360 * e.P.shape[1])
    armor_plate(pc, e, 0.0, 1.0, -100 / 360, 86 / 360, 0.0, ST, weights=A, rim=0.0035, nv=9, nu=29, name="rerebrace")
    for v0 in (0.0, 0.22, 0.44, 0.66):
        row(pc, e, [(x, v0 - 0.0002 * abs(x)) for x in (-98, -49, 0, 42, 84)], 0.34, A, sag=0.045, loc=le, mirror=False, lift=0.0015, tilt=0.0060, crest=0.0030, mid=1.8); studs(pc, e, [(76, v0 + 0.10), (-90, v0 + 0.10)], 0.0090, A, 0.0046, le)
    for t0, t1, w, nm in ((0.340, 0.425, A, "upper"), (0.492, 0.600, Fa, "lower")):      # dark plates round the arm on both sides of the elbow
        u = limb_grid(nm, "arm", sg, t0, t1, 0.0085, ST, nv=10, nu=64); u.W = np.broadcast_to(w, u.W.shape).copy(); plate(pc, u, 0.0025, "plain", 0.0040)
    for x in (0.340, 0.376):
        ring_strap(pc, "arm", sg, x, 0.0145, 0.019, 0.20, 0.42, 0.25, A)
    ring_strap(pc, "arm", sg, 0.530, 0.0125, 0.017, 0.20, 0.35, 0.3, Fa)
    y = lambda V, PH: 0.0130 + 0.0290 * (1 - np.abs(2 * V - 1)) ** 0.85 * np.clip(0.30 + 0.70 * np.cos(np.radians(PH - 280)), 0.12, 1)      # elbow: a folded dome behind, open in front
    d = limb_grid("elbow", "arm", sg, 0.524, 0.392, y, ST, nv=22, nu=64); d.W = np.broadcast_to(A, d.W.shape).copy(); armor_plate(pc, d, lambda q: 0.10 * gable(q) ** 0.5 * 0, 1.0, 150 / 360, 412 / 360, 0.0, ST, weights=A, rim=0.0050, nv=17, nu=37, name="cop"); ld = lambda x, v: (np.clip(v, 0, 1) * (d.P.shape[0] - 1), np.asarray(x) / 360 * d.P.shape[1])
    for a, b in ((0.0, 0.17), (0.83, 1.0)):                        # its turned-out borders
        armor_plate(pc, d, a, b, 150 / 360, 412 / 360, 0.0030, ST, weights=A, rim=0.0040, nv=7, nu=37, lip=0.012 if a else 0.0, flare=0.0 if a else 0.012, name="border"); studs(pc, d, [(x, (a + b) / 2) for x in (165, 205, 245, 285, 325, 365, 400)], 0.0060, A, 0.0046, ld)
    for p in ([(150, 0.5), (412, 0.5)], [(280, 0.18), (320, 0.5), (280, 0.82), (240, 0.5), (280, 0.18)], [(240, 0.5), (200, 0.82)], [(240, 0.5), (200, 0.18)], [(320, 0.5), (365, 0.82)], [(320, 0.5), (365, 0.18)]):
        line_on(pc, d, p, 0.0008, A, 0.0030, 0.0022, ld)
    ring_strap(pc, "arm", sg, 0.458, 0.0150, 0.020, 0.13, 0.30, None, A)


def chest():
    pc = Piece(name("chest")); R0 = torso_shell(1.10, 1.57); R = lambda t, z: np.where(np.asarray(z) < 1.20, hipR(t, z), R0(t, np.maximum(z, 1.10)))
    from scipy.ndimage import grey_closing as gc                    # one smooth swell over the chest muscles, as broad as the picture
    zs = np.arange(1.09, 1.561, 0.01); A_, Z_ = np.meshgrid(TH, zs); G = np.pad(R(A_, Z_), ((0, 0), (30, 30)), mode="wrap"); G = np.maximum(gaussian_filter(gc(G, (21, 25), mode="nearest"), (3.0, 4.0), mode="nearest"), G); G = gaussian_filter(G, (1.2, 1.5), mode="nearest")[:, 30:-30]
    s90 = np.maximum(WAISTW(zs) / (0.5 * (ring_interp(G, zs, TH)(0 * zs + 90, zs) + ring_interp(G, zs, TH)(0 * zs - 90, zs)) + 0.012), 1.0); G = G * (1 + (s90 - 1)[:, None] * np.sin(np.radians(A_)) ** 2); k_ = sstep(1.420, 1.500, zs)[:, None]; G = G * (1 - k_) + gaussian_filter(R(A_, Z_), (1.5, 2.0), mode=("nearest", "wrap")) * k_; RB = ring_interp(G, zs, TH); w = bone(Spine1=0.6, Spine2=0.4)
    skin_layer(pc, "quilt", lambda V: (V[:, 2] > 1.05) & (V[:, 2] < 1.64) & (np.abs(V[:, 0]) < 0.26), lift=0.0070, smooth=8, fine=not FAST, uv=torso_uv, period=1.0, tag="gambeson", cuts=[((0, 0, 1.085), (0, 0, -1)), ((0, 0, 1.605), (0, 0, 1)), ((0.222, 0, 0), (1, 0, 0)), ((-0.222, 0, 0), (-1, 0, 0))])
    for sg in (1, -1):
        folds = lambda V, N: 0.0022 * (1 + np.sin(np.abs(V[:, 0]) * 95 + 1.6 * np.sin(2 * np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.49))))
        skin_layer(pc, "wool", lambda V: (V[:, 0] * sg > 0.16) & (V[:, 0] * sg < 0.66) & (V[:, 2] > 1.38), lift=0.0050, smooth=6, extra=folds, fine=not FAST, uv=sleeve_uv, period=0.40, tag="sleeve", cuts=[((sg * 0.196, 0, 0), (-sg, 0, 0)), ((sg * 0.610, 0, 0), (sg, 0, 0))]); arm_plates(pc, sg)
    zt = per([0, 30, 44, 50, 55, 62, 72, 90, 108, 118, 125, 131, 138, 180], [1.508, 1.510, 1.512, 1.490, 1.435, 1.380, 1.348, 1.333, 1.348, 1.380, 1.435, 1.490, 1.520, 1.525]); Z0, Z1 = 1.105, 1.535; kw = dict(weights=w, mat=ST, rim=0.0065, nv=25, nu=41, thick=0.004)
    for nm, t0, t1 in (("breast", -92, 92), ("back", 90, 270)):
        armor_plate(pc, torso_grid(nm, RB, lambda t: 0 * t + Z0, zt, 0.0, ST, t0, t1, nv=44, nu=130), 0, 1, 0, 1, 0.0105, ridge=0.002, name=nm, **kw)
        c = torso_grid(nm + "_rows", RB, lambda t: 0 * t + Z0, lambda t: 0 * t + Z1, 0.0108, ST, t0, t1, nv=44, nu=130); cap = lambda u, t0=t0, t1=t1: (zt(t0 + (t1 - t0) * u) - 0.005 - Z0) / (Z1 - Z0)
        kites(pc, c, FRONT if nm == "breast" else BACK, 0.052, 0.105, w, cap=cap)
        if nm == "breast":
            row(pc, c, [(0, 1.405), (.068, 1.443), (.103, 1.469), (.127, 1.485), (.142, 1.500)], 0.075, w, sag=0.013, lift=0.0030, tilt=0.0075, crest=0.0045, mid=1.9, cap=cap)
        else:
            row(pc, c, [(0, 1.445), (.055, 1.478)], 0.080, w, sag=0.006, lift=0.0030, tilt=0.0070, crest=0.0045, mid=1.9, cap=cap)
        x = np.array([0, .04, .08, .12, .155]); b = torso_grid(nm + "_hem", RB, lambda t: 0 * t + 1.100, lambda t: 0 * t + 1.138, 0.0, ST, t0, t1, nv=8, nu=130); armor_plate(pc, b, 0, 1, 0, 1, 0.0140, weights=w, mat=ST, rim=0.0040, flare=0.004, nv=7, nu=41, name="hem", stud=0.0)
        studs(pc, b, [(q, 1.119) for q in (-.15, -.10, -.05, 0, .05, .10, .15)], 0.0165, w, 0.0036); studs(pc, c, [(s * 0.147, 1.409) for s in (1, -1)], 0.0040, w, 0.0050)
    for sg in (1, -1):
        b = shoulder_band("over", sg, (0.108, 0.125, 0.115), 0.034, 1.500, 1.500, 0.0200, "leather"); plate(pc, b, 0.0035)
        for h in (1.290, 1.190):                                   # side buckles
            T = sg * np.linspace(66, 112, 12); z = np.full(12, h); o = radial(T); strap(pc, pol(T, z, RB(T, z) + 0.0175), o, np.broadcast_to(w, (12, NB)), 0.021, 0.0045, 0.35)
    gorget(pc); return pc


# ================================================================ HANDS
def hands(sg):
    pc = Piece(name("hands", sg)); S = SIDE[sg]; FA, HA = bone(**{S + "ForeArm": 1.0}), bone(**{S + "Hand": 1.0})
    skin_layer(pc, "leather", lambda V: V[:, 0] * sg > 0.55, lift=0.0035, smooth=2, fine=not FAST, cuts=[((sg * 0.640, 0, 0), (-sg, 0, 0))], tag="glove")
    off = lambda V, PH: 0.0155 + 0.013 * V ** 2; g = limb_grid("gaunt", "arm", sg, 0.722, 0.545, off, ST, nv=20); i = limb_grid("under", "arm", sg, 0.715, 0.550, lambda V, PH: off(V, PH) - 0.0045, ST, nv=16)
    armor_plate(pc, i, 0.0, 0.97, 0.22, 0.78, 0.0, ST, weights=FA, rim=0.005, name="inner")
    armor_plate(pc, g, 0.0, lambda q: 0.90 + 0.10 * (1 - abs(2 * q - 1)), -0.27, 0.27, 0.0, ST, weights=FA, ridge=0.005, lip=0.005, stud=0.045, nv=17, nu=25, name="gauntlet"); c = Cloth("outer", g.P, g.UV, ST, g.W, wrap=g.wrap); s_ = np.linspace(-0.235, 0.235, 5)
    for k_, v_ in enumerate((0.36, 0.52, 0.68, 0.84, 1.0)):              # five lames, each ending in a point toward the elbow
        row(pc, c, [(u_, v_ - 0.10 * abs(u_) / 0.235 * (1.0 if k_ < 4 else 1.2)) for u_ in s_], -0.30, FA, sag=-0.025, loc=share(c), mirror=False, lift=0.0020, tilt=0.0045, crest=0.0045, mid=1.8)
    for x in (0.590, 0.660):
        ring_strap(pc, "arm", sg, x, 0.0190 + 0.013 * ((0.722 - x) / 0.177) ** 2, 0.018, 0.10, 0.34, 0.45, FA)
    V = body.V[body.V[:, 0] * sg > 0.70] * [sg, 1, 1]
    def top(x, y):
        h = body.ray(body.bvh, np.array([sg * x, y, 1.62]), DOWN, 0.28); return np.nan if h is None else h[2]
    def sheet(p0, p1, hw, lift, drop, nm):
        """plate grid over the top of the hand along p0 (tip) -> p1 (root), (x, y) each; hw: half width there"""
        p0, p1 = np.array(p0, float), np.array(p1, float); d = unit(p1 - p0); s = np.array([-d[1], d[0]]); q = np.linspace(-1, 1, 11); t = np.linspace(0, 1, 15); h = np.interp(t, [0, 1], hw) if np.ndim(hw) else np.full(15, hw); X = p0 + (p1 - p0) * t[:, None, None] + s * (h[:, None] * q[None])[..., None]
        z = np.array([[top(*(c + (e - c) * 0.8)) for e in r] for r, c in zip(X, X[:, 5])]); z = np.where(np.isfinite(z) & (z > np.nanmax(z, 1, keepdims=True) - 0.02), z, np.nanmax(z, 1, keepdims=True) - 0.004); z = gaussian_filter(z, (1.0, 1.2), mode="nearest") + lift - drop * np.abs(q)[None] ** 3
        P = np.dstack([sg * X[..., 0], X[..., 1], z]); return Cloth(nm, P, P[..., :2] * tile(ST), ST, np.broadcast_to(HA, P.shape[:2] + (NB,)).copy())
    s = V[np.abs(V[:, 0] - 0.855) < 0.006]; ys = np.arange(s[:, 1].min() - 0.006, s[:, 1].max() + 0.006, 0.0007); z = np.array([top(0.855, y) for y in ys]); z = np.where(np.isfinite(z), z, 1.40); z = np.maximum(z, np.nanmax(z) - 0.06); f = gaussian_filter1d(z, 1.2)
    Y = sorted(ys[find_peaks(np.pad(f, 1, constant_values=f.min() - 0.01), prominence=0.0012, distance=12)[0] - 1])[-4:]; Y = Y if len(Y) == 4 else [-0.093, -0.066, -0.040, -0.012]; log("fingers", S, [round(float(y), 3) for y in Y], "x", V[:, 0].max().round(3))
    r0, r1 = min(Y) - 0.010, max(Y) + 0.010; h = sheet((0.815, (r0 + r1) / 2), (0.716, (r0 + r1) / 2 + 0.004), ((r1 - r0) / 2, (r1 - r0) / 2 * 0.80), 0.0085, 0.011, "handplate"); lames(pc, h, 4, 0.0, 1.0, 0.0, 1.0, 0.35, 0.0, 0.003, weights=HA, thick=0.0025, rim=0.004, nv=7, nu=13, mat=ST)
    for y in Y:
        q = V[(np.abs(V[:, 1] - y) < 0.007) & (V[:, 0] > 0.83)]; end = float(q[:, 0].max()) - 0.005
        c = sheet((end, y), (0.808, y), 0.0088, 0.0062, 0.006, "finger"); lames(pc, c, 4, 0.0, 1.0, 0.0, 1.0, 0.25, 0.0, 0.002, weights=HA, thick=0.002, rim=0.003, nv=7, nu=9, mat=ST); p = c.P[-2, 5]; pc.bead(p + UP * 0.0015, UP, 0.0095, 0.0065, HA, "plain", tag="knuckle")
    t = V[(V[:, 0] > 0.74) & (V[:, 1] < r0 - 0.012)]
    if len(t):                                                     # thumb: from its tip toward the wrist
        tip = t[np.argmin(t[:, 1])][:2]; root = np.array([0.752, r0 + 0.004]); d = unit(root - tip); c = sheet(tip + d * 0.006, tip + (root - tip) * 0.72, 0.0095, 0.0062, 0.006, "thumb"); lames(pc, c, 3, 0.0, 1.0, 0.0, 1.0, 0.25, 0.0, 0.002, weights=HA, thick=0.002, rim=0.003, nv=7, nu=9, mat=ST)
    return pc


# ================================================================ LEGS
def gore(pc, nm, e0, e1, side, lay, front=None, seed=1):
    c = panel(nm, e0 if callable(e0) else (lambda z: 0 * z + e0), e1 if callable(e1) else (lambda z: 0 * z + e1), lambda a: 0.700 + 0 * a, side, lay, (0, 0), ztop=1.115, front=front, mat="tabard"); broad(c)
    c.UV = np.dstack([np.radians(c.th) * 0.21 / 0.5, 0.14 + 0.84 * (c.z - 0.700) / 0.415]); c.on_layers = 0.006; c.max_off = 0.006
    CLOTHS.append((pc, c, lambda p: ragged_hem(p, c, depth=0.090, tear=0.100, seed=seed)))


def knee_wing(pc, sg, w):
    """two-pointed plate standing beside the knee"""
    ring = leg_ring(sg); z = CFG["knee"]; p = ring(np.full((1, 3), z), np.array([[80.0, 90.0, 100.0]]), 0.017)[0, 1]; n = np.array([sg, 0.12, 0.0]); n = unit(n); f = unit(np.cross(UP, n)); g = np.linspace(-1, 1, 11); A, C = np.meshgrid(g, g, indexing="ij")
    P = p + UP * (A * 0.066)[..., None] + f * (C * 0.052)[..., None] + n * (0.012 * A ** 2 + 0.010 * C ** 2)[..., None]; k = Cloth("wing", P, np.dstack([C * 0.052, A * 0.066]) * tile(ST), ST, np.broadcast_to(w, (11, 11, NB)).copy()); k.N = np.broadcast_to(n, P.shape).copy()
    h = lambda q: 0.24 + 0.22 * np.sin(np.pi * min(1, abs(2 * q - 1) * 1.02 + 0.0)) ** 0.7 if q < 0.5 else 0.24 + 0.24 * abs(2 * q - 1) ** 1.2; armor_plate(pc, k, lambda q: 0.5 - h(q), lambda q: 0.5 + h(q), 0.02, 0.98, 0.0, ST, weights=w, ridge=0.004, rim=0.0045, stud=0.04, name="wing"); pc.bead(p + n * 0.006, n, 0.007, 0.005, w, "plain")


def legs():
    pc = Piece(name("legs")); ex = run_extra(0.007)
    def loose(V, N):
        z = V[:, 2]; a = np.arctan2(V[:, 1], np.abs(V[:, 0]) - 0.125); e = np.interp(z, [0.44, 0.49, 0.56, 0.70, 0.85], [0.0, 0.005, 0.007, 0.004, 0.0]); return ex(V, N) + e * (1 + 0.8 * np.sin(z * 75 + 2 * np.sin(2 * a))) * sstep(-0.05, 0.02, V[:, 1] + 0.05)
    skin_layer(pc, "wool", lambda V: (V[:, 2] > 0.32) & (V[:, 2] < 1.16) & (body.arm_w < 0.02), lift=0.0070, smooth=5, extra=loose, fine=not FAST, uv=leg_uv, period=0.55, tag="trousers", cuts=[((0, 0, 1.125), (0, 0, 1)), ((0, 0, 0.395), (0, 0, -1))])
    for sg in (1, -1):
        U, L = bone(**{SIDE[sg] + "UpLeg": 1.0}), bone(**{SIDE[sg] + "Leg": 1.0})
        gore(pc, "side", sg * 56, lambda z: sg * np.interp(z, [0.64, 0.76], [173.0, 179.6]), sg, 0.010, seed=3 + sg); gore(pc, "front", lambda z: sg * np.interp(z, [0.66, 0.76, 0.93], [14.0, 7.0, 1.0]), sg * 64, sg, 0.028, "over", seed=6 + sg)
        c = limb_grid("thigh", "leg", sg, 0.430, 0.770, 0.0, ST, nv=34); vz = lambda z: (z - 0.430) / 0.340; pk = lambda z, h: (lambda q: vz(z + h * gable(q) ** 1.1)); kw = dict(mat=ST, weights=U, nv=11, nu=25)
        armor_plate(pc, c, vz(0.590), vz(0.690), -0.22, 0.24, 0.0045, ridge=0.005, rim=0.0035, name="cuisse", **kw)      # each lower plate lies over the one above it
        armor_plate(pc, c, vz(0.540), pk(0.612, 0.020), -0.22, 0.24, 0.0120, ridge=0.005, rim=0.0045, name="lame1", **kw); armor_plate(pc, c, vz(0.510), pk(0.558, 0.020), -0.22, 0.24, 0.0155, ridge=0.005, rim=0.0045, name="lame2", **kw)
        armor_plate(pc, c, lambda q: vz(0.478 - 0.036 * gable(q) ** 0.9), pk(0.538, 0.016), -0.215, 0.235, 0.0185, bulge=0.010, ridge=0.011, rim=0.0055, name="cop", mat=ST, weights=U, nv=17, nu=25)
        lt = tube(c, 0.005); line_on(pc, c, [(-.030, 0.553), (-.018, 0.532), (0, 0.546), (.018, 0.532), (.030, 0.553)], 0.0330, U, 0.0022, 0.0018, lt); studs(pc, c, [(0, 0.622), (0, 0.567)], 0.0195, U, 0.0040, lt); knee_wing(pc, sg, U)
        for z, of_ in ((0.640, 0.0165), (0.555, 0.0225)):
            ring_strap(pc, "leg", sg, z, of_, 0.022, 0.21, 0.58, None, U); q = limb_grid("tab", "leg", sg, z - 0.014, z + 0.014, of_ + 0.004, "leather", nv=6); studs(pc, q, [(s_, z) for s_ in (-0.045, 0.045, 0.075, -0.075)], 0.0, U, 0.0040, tube(q, 0.5))
    return pc


# ================================================================ WAIST
def waist():
    """belt, waist plates closed all round, hanging plates in front, at the sides and behind, a scaled apron front and back"""
    pc = Piece(name("waist")); Hp = bone(Hips=1.0); G = lambda sd, t0, t1, z0, z1, lay, nu=40: broad(skirt_grid("plates", t0, t1, z0, z1, lay, ST, sd, nv=30, nu=nu))
    f = G(0, -46, 46, 0.700, 1.060, 0.0355, 50); b = G(0, 134, 226, 0.700, 1.060, 0.0230, 50)      # the aprons go with both legs
    for r, ln in (([(0, .726), (.048, .7616), (.080, .806)], 0.11), ([(0, .789), (.054, .828), (.086, .872)], 0.10), ([(0, .847), (.040, .880), (.078, .906)], 0.10), ([(0, .901), (.040, .927), (.072, .950)], 0.10), ([(0, .951), (.043, .975), (.066, .990)], 0.09)):
        row(pc, f, r, ln, sag=0.010, lift=0.002, tilt=0.0065, crest=0.0050, mid=1.8)
    for r, ln in (([(0, .7816), (.0615, .826), (.096, .864), (.117, .901)], 0.12), ([(0, .856), (.054, .889), (.084, .913), (.116, .939)], 0.11), ([(0, .917), (.051, .947), (.085, .964), (.113, .985)], 0.10)):
        row(pc, b, r, ln, sag=0.010, lift=0.002, tilt=0.0065, crest=0.0050, mid=1.8)
    for sg in (1, -1):
        s = G(sg, sg * 46, sg * 134, 0.770, 1.110, 0.0270); ls = lambda x, z: (np.interp(z, s.P[..., 2].mean(1), np.arange(s.P.shape[0])), (0.5 + np.asarray(x) / 88) * (s.P.shape[1] - 1))      # side: six rows round the hip, a keel in the middle
        for z in (0.795, 0.843, 0.890, 0.937, 0.984, 1.031):
            q = s.W[int(np.interp(z, s.P[..., 2].mean(1), np.arange(s.P.shape[0])))].mean(0); row(pc, s, [(x, z + 0.0008 * abs(x)) for x in (-43, -27, -13, 0, 13, 27, 43)], 0.085, q, sag=0.013, loc=ls, mirror=False, lift=0.001, tilt=0.0062, crest=0.0045, mid=1.8, horn=[0.002] * 7)
        for back, tp in ((False, ([(.109, .813), (.160, .793), (.220, .777)], [(.1026, .8605), (.157, .8537), (.209, .846)], [(.090, .906), (.148, .906), (.198, .905)], [(.075, .950), (.135, .959), (.185, .9616)])), (True, ([(.154, .851), (.193, .830), (.232, .814)], [(.150, .8984), (.188, .887), (.226, .871)], [(.135, .943), (.180, .934), (.218, .922)], [(.125, .985), (.170, .976), (.206, .969)]))):
            t = G(sg, sg * (100 if back else 4), sg * (176 if back else 80), 0.760, 1.075, 0.0380, 60); lo = picture(t)
            for r in tp:
                zm = np.mean([p[1] for p in r]); W = t.W[int(np.interp(zm, t.P[..., 2].mean(1), np.arange(t.P.shape[0])))].mean(0); row(pc, t, [(sg * x, z) for x, z in r], 0.080, W, sag=0.013, mirror=False, conv=0.92, lift=0.001, tilt=0.0058, crest=0.0045, mid=1.0, loc=lo); studs(pc, t, [(sg * (r[0][0] + 0.012), r[0][1] + 0.022)], 0.0085, W, 0.0052, lo)
        for x0, z0, x1, z1 in ((.083, 1.046, .113, .948), (.176, 1.082, .200, .985)):      # buckled straps that carry the plates
            x, z = np.linspace(x0, x1, 12), np.linspace(z0, z1, 12); t = G(sg, sg * 4, sg * 86, 0.900, 1.110, 0.0540, 60); P, N, W = lay_on(t, picture(t), sg * x, z, None, outward(t)); W = np.broadcast_to(W.mean(0), W.shape); strap(pc, P, N, W, 0.022, 0.0040, 0.5); rivets(pc, P[[1, -2]] + N[[1, -2]] * 0.0035, N[[1, -2]], W[[1, -2]], 0.0036)
    for back, d in ((False, (-90, 90)), (True, (90, 270))):        # waist plates, closed all round
        c = broad(torso_grid("fauld", HR, lambda t: 0 * t + 0.960, lambda t: 0 * t + 1.150, (lambda t, z, m=0.0330 if back else 0.0430: m + (0.0210 - m) * sstep(1.050, 1.105, z)), ST, *d, nv=24, nu=90)); lo = picture(c)
        R3 = ([(0, 1.071), (.063, 1.090), (.125, 1.095), (.200, 1.105)], [(0, 1.022), (.075, 1.046), (.137, 1.060), (.206, 1.070)], [(0, .972), (.085, .997), (.150, 1.014), (.220, 1.030)]) if back else ([(0, 1.038), (.055, 1.066), (.120, 1.053), (.202, 1.064)],)
        if not back:                                               # the lower front plate, cut out in an arch over the apron
            xs = np.array([0, .018, .036, .052, .075, .110, .150, .190, .222]); zs = np.array([1.015, 1.012, 1.003, .990, .999, 1.012, 1.024, 1.032, 1.036]); m = 45; x = np.linspace(-.222, .222, m); lo_z = np.interp(np.abs(x), xs, zs); T = np.linspace(0, 1, 9)[:, None]; P, N, W = lay_on(c, lo, np.broadcast_to(x, (9, m)), lo_z + (1.135 - lo_z) * T, None, outward(c)); P = P + N * (0.004 * (1 - T))[..., None]
            W = np.broadcast_to(Hp, W.shape); faces(pc, P, cell(0.18 + 0.64 * (0.5 + x / 0.444) + 0 * T, 0.22 + 0.4 * T + 0 * x, (1, 2)), "scale", W, N, "arch"); pc.ribbon(P[0] + N[0] * 0.0006, N[0], W[0], 0.0055, 0.0040, "plain", tag="arch_edge"); underlayer(P, W); studs(pc, c, [(s_ * x_, z_) for s_ in (1, -1) for x_, z_ in ((.048, 1.020), (.036, 1.037), (.100, 1.026))], 0.0050, Hp, 0.0046, lo)
        for r in R3[::-1]:
            row(pc, c, r, 0.080, Hp, sag=0.012 if r is not R3[-1] or not back else 0.004, lift=0.0030 if back else 0.0072, tilt=0.0065, crest=0.0035, mid=1.9, loc=lo)
        if back:
            studs(pc, c, [(s_ * x_, z_) for s_ in (1, -1) for x_, z_ in ((.055, 1.007), (.146, 1.026), (.178, 1.032), (.122, 1.071), (.168, 1.078))], 0.0095, Hp, 0.0038, lo)
    z90 = np.linspace(1.08, 1.17, 10); sx = np.maximum(0.172 / (HR(0 * z90 + 90, z90) + 0.026), 0.85); RW = lambda t, z: HR(t, z) * (1 + (np.interp(z, z90, sx) - 1) * np.sin(np.radians(t)) ** 2); zb = lambda t: 1.136 - 0.028 * np.clip(np.cos(np.radians(np.asarray(t, float))), 0, 1) ** 1.5
    at = belt(pc, zb, 0.042, 0.0050, 0.0360, R=RW, buckle_th=-3.0, buckle_size=1.15, tongue=0.205, tongue_th=19.0, clear=0.060, loops=(), stud=0.052, holes=3, tip=True)
    q = [at(t, dz) for t, dz in zip(np.linspace(-2, 34, 14), np.linspace(0.0, -0.034, 14))]; P = np.array([p + o * (0.0060 + 0.004 * np.sin(np.pi * i / 13)) for i, (p, o, _) in enumerate(q)]); O_ = np.array([o for _, o, _ in q]); W = np.array([w for *_, w in q]); pc.ribbon(P, O_, W, 0.036, 0.0045, "strap", flat=True, tag="end", taper=[1] * 12 + [0.92, 0.45]); rivets(pc, P[[4, 8, 11]] + O_[[4, 8, 11]] * 0.0030, O_[[4, 8, 11]], W[[4, 8, 11]], 0.0036)
    q, n, w = at(19.0); pc.ribbon(np.array([q + UP * 0.046 * k_ + n * 0.0030 for k_ in np.linspace(-0.62, 0.62, 7)]), n, w, 0.034, 0.0045, "strap", flat=True, tag="loop"); return pc


# ================================================================ FEET
def feet(sg):
    pc = Piece(name("feet", sg)); L = bone(**{SIDE[sg] + "Leg": 1.0}); Fo = bone(**{SIDE[sg] + "Foot": 1.0})
    boot(pc, sg, 0.205, "leather2"); s = sabaton(pc, sg, 5, 0.0100, 0.010, toe=0.40, mat="leather2")
    P, N, W = along(pc, s, [(0.86, 0.10), (0.86, 0.90)], 24, 0.0120); strap(pc, P, N, np.broadcast_to(Fo, W.shape), 0.020, 0.0036, 0.80)
    skin_layer(pc, "leather2", lambda V: (V[:, 0] * sg > 0.01) & (V[:, 2] > 0.08) & (V[:, 2] < 0.52), lift=0.0070, smooth=6, fine=not FAST, tag="lining", cuts=[((0, 0, 0.432), (0, 0, 1)), ((0, 0, 0.125), (0, 0, -1))])
    c = limb_grid("greave", "leg", sg, 0.100, 0.445, 0.0, ST, nv=30, nu=64); vz = lambda z: (z - 0.100) / 0.345; k = Cloth("rows", c.P + outward(c) * (0.0128 + 0.012 * (1 - np.linspace(0, 1, len(c.P))) ** 3)[:, None, None], c.UV, ST, c.W, wrap=True); lf, lb = tube(k, 0.0), tube(k, 0.5)
    armor_plate(pc, c, lambda q: vz(0.112 + 0.012 * gable(q)), lambda q: vz(0.424 + 0.018 * gable(q)), -86 / 360, 86 / 360, 0.0120, ST, weights=L, ridge=0.001, flare=0.012, name="shin", nv=25, nu=25, rim=0.0055)
    armor_plate(pc, c, lambda q: vz(0.108 + 0.018 * gable(q)), vz(0.422), 0.5 - 66 / 360, 0.5 + 66 / 360, 0.0120, ST, weights=L, ridge=0.001, flare=0.012, lip=0.004, name="calf", nv=25, nu=21, rim=0.0060)
    z_ = lambda *q: [(0, a) for a in q]
    kites(pc, k, z_(.291, .248, .204, .1595) + [(.030, a, .85) for a in (.3215, .2747, .231, .1876, .142)], 0.032, 0.075, L, lf, drop=0.036, lift=0.0015, tilt=0.0030, crest=0.0026, mid=1.8)
    kites(pc, k, z_(.288, .241, .198, .152, .111) + [(.030, a, .85) for a in (.312, .265, .220, .175, .132)], 0.032, 0.075, L, lb, drop=0.036, lift=0.0015, tilt=0.0030, crest=0.0026, mid=1.8)
    for a, ln in ((.338, .070), (.398, .018)):                     # the two plain chevron plates under the knee
        row(pc, k, [(0, a), (.036, a + .028), (.066, a + .036)], ln, L, sag=0.0, loc=lf, lift=0.0030, tilt=0.0040, crest=0.0030, mid=1.8, mat="scale")
    row(pc, k, [(0, .336), (.030, .360), (.055, .374)], .060, L, sag=0.004, loc=lb, lift=0.0030, tilt=0.0040, crest=0.0030, mid=1.8)
    for z in (0.348, 0.255, 0.160):                                # buckles over the leather at both sides
        ring_strap(pc, "leg", sg, z, 0.0160, 0.020, 0.20, 0.17, 0.5, L); ring_strap(pc, "leg", sg, z, 0.0160, 0.020, 0.63, 0.17, 0.5, L)
    return pc


run("plate_tier_4", [("legs", legs), ("waist", waist), ("chest", chest), ("head", head), ("hands", hands), ("feet", feet)], ["trim", "leather", "leather2", "linen", "wool", "quilt", "tabard", "drake", "dark", "scale"])
