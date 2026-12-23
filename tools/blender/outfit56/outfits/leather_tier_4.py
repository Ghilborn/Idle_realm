"""leather_tier_4, female: dragon-hide armour with horns and teeth. Every garment is shaped here from its own picture; the shared builders do the plates, belts and skin layers.
  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/leather_tier_4.py -- --fast [--nosolve]"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gear import *
from scipy.ndimage import maximum_filter1d

OUTFIT = "leather_tier_4"
TILE.update(dleather=0.5, dhide=0.4, dsoft=0.5, ocloth=0.5, hplate=0.5, rag=1.0, horn=0.12, dscale=1.0)
RG = np.random.default_rng(44)
HEAD = bone(Head=1.0)
LEGS, CHEST = [], []
rivets.__defaults__ = (0.0044,)                                    # the picture's rivets are bold
v3 = lambda *a: np.array(a, float)


# ================================================================ helpers
class Surf:
    """everything worn so far (and the skin without the arms) as one surface to lay straps and belts on"""

    def __init__(s, pcs, skin=True):
        V, F, W, k = [], [], [], 0
        if skin:
            V.append(body.V); W.append(body.W); F += [tuple(int(i) for i in t) for t in body.T[body.arm_w[body.T].max(1) < 0.3]]; k = len(body.V)
        for p in pcs:
            v = np.vstack(p.v); V.append(v); W.append(np.vstack(p.w)); F += [tuple(i + k for i in f) for f in p.f]; k += len(v)
        s.F, s.W, s.bv = F, np.vstack(W), BVHTree.FromPolygons(np.vstack(V).tolist(), F)

    def lay(s, A, B_, gap=0.002, sm=1.5, grow=0, closed=False, wsm=2.0):
        """from B_ toward A (arrays of points): the outermost surface met, smoothed, gap metres above it -> points, outward normals, weights"""
        sh = A.shape[:-1]; a, b = A.reshape(-1, 3), B_.reshape(-1, 3); d = unit(b - a); L = np.linalg.norm(b - a, axis=1); r = np.full(len(a), np.nan); N = d.copy(); W = np.zeros((len(a), NB)); ok = np.zeros(len(a), bool)
        for i in range(len(a)):
            h = s.bv.ray_cast(Vector(b[i]), Vector(-d[i]), L[i])
            if h[0] is not None:
                n = np.array(h[1]); n = n if n @ d[i] > 0 else -n; r[i] = L[i] - h[3]; N[i] = n; W[i] = s.W[list(s.F[h[2]])].mean(0); ok[i] = True
        i = np.arange(len(a)); r = np.interp(i, i[ok], r[ok]); near = i[ok][np.argmin(np.abs(i[:, None] - i[ok][None]), 1)]; W = W[near].reshape(sh + (NB,)); r = r.reshape(sh); N = N.reshape(sh + (3,)); md = "wrap" if closed else "nearest"
        for ax in range(len(sh)):
            m = md if ax == len(sh) - 1 else "nearest"
            if grow:
                r = maximum_filter1d(r, 2 * grow + 1, axis=ax, mode=m)
            r = np.maximum(gaussian_filter1d(r, sm, axis=ax, mode=m), r if not grow else 0); r = gaussian_filter1d(r, sm * 0.6, axis=ax, mode=m); N = gaussian_filter1d(N, 3.0, axis=ax, mode=m); W = gaussian_filter1d(W, wsm, axis=ax, mode=m)
        return A + unit(B_ - A) * (r + gap)[..., None], unit(N), W / W.sum(-1, keepdims=True)


def ray_torso(th, z, far=0.42):
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); return pol(th, z, 0 * z), pol(th, z, 0 * z + far)


def ray_limb(limb, s, t, ph, far=0.09):
    g = arm_tools(s)[2] if limb == "arm" else leg_ring(s); t, ph = np.broadcast_arrays(np.asarray(t, float), np.asarray(ph, float)); t, ph = np.atleast_2d(t), np.atleast_2d(ph); return g(t, ph, -0.012)[0], g(t, ph, far)[0]


def tooth(pc, p, along, W, length, r, bend=0.0, toward=DOWN, seg=7, rows=6, cuff=0.0, cords=0, mat="horn"):
    """a curved tooth or horn, dark at the root; cuff: a leather ring round the root; cords: thong wound round it"""
    if FAST:
        seg, rows = min(seg, 7), min(rows, 6)
    o = unit(along); g = np.asarray(toward, float); g = g - (g @ o) * o; g = unit(g) if np.linalg.norm(g) > 1e-6 else unit(np.cross(o, [0.3, 0.9, 0.1])); t = np.linspace(0, 1, rows); a = np.arange(seg) / seg * 2 * np.pi; p = np.asarray(p, float)
    C = p - o * r * 0.4 + o * (t * length * (1 - 0.25 * abs(bend) * t))[:, None] + g * (bend * length * t ** 2)[:, None]; tn = unit(np.gradient(C, axis=0)); s = np.cross(o, g); k = np.cross(s, tn); R = r * (1 - t) ** 0.72 + 0.0004
    P = C[:, None] + (k[:, None] * np.cos(a)[None, :, None] + s[None, None] * np.sin(a)[None, :, None]) * R[:, None, None]; uv = np.dstack([np.broadcast_to(np.arange(seg + 1) / seg, (rows, seg + 1)) + RG.uniform(), np.broadcast_to(0.01 + 0.98 * t[:, None], (rows, seg + 1))])
    pc.cloth(Cloth("tooth", P, uv, mat, np.broadcast_to(W, (rows, seg, NB)).copy(), wrap=True))
    if cuff:
        pc.torus(p + o * r * 0.15, o, r * 1.10, r * cuff, W, seg=10, ring=4, row="rope", tag="cuff")
    for i in range(cords):
        j = 0.05 + i * 0.055; q = p + o * j * length; pc.torus(q, unit(o + s * RG.uniform(-0.2, 0.2)), r * (1.06 - j * 0.5), 0.0024, W, seg=10, ring=4, row="cord", tag="cords")


KIND = {"point": (np.array([0.86, 1.02, 0.98, 0.60, 0.08]), 5, 0), "round": (np.array([0.90, 1.02, 1.00, 0.80, 0.34]), 7, 1), "wing": (np.array([0.70, 0.95, 1.0, 1.0, 1.0]), 9, 0)}


def hide_scales(pc, c, items, kind="point", lift=0.0015, tilt=0.005, keel=0.004, flip=1):
    """one rigid scale per item (v, u of its upper middle on grid c, width, height in metres); "wing": broad plates of the spine with three hanging points. Below the grid's edge they hang straight on"""
    if not len(items):
        return
    wd, nx, row = KIND[kind]; n = outward(c); a, b = c.P.shape[:2]; bb = b if c.wrap else b - 1; X = np.linspace(-1, 1, nx); T = np.array([0, 0.3, 0.6, 0.85, 1.0]); V, F, U, Wt = [], [], [], []
    L = {"point": 0 * X + 1, "round": 1 - 0.05 * np.abs(X), "wing": 1 - 0.42 * np.abs(X) - 0.17 * np.abs(np.sin(2 * np.pi * X))}[kind]
    for v, u, w, h in items:
        p = c.at(np.clip(np.array([v + 0.02, v - 0.02]), 0, 1) * (a - 1), np.full(2, u * bb)); sv = np.linalg.norm(p[0] - p[1]) / (np.clip(v + 0.02, 0, 1) - np.clip(v - 0.02, 0, 1)); p = c.at(np.full(2, min(v, 1) * (a - 1)), np.array([u - 0.01, u + 0.01]) * bb); su = np.linalg.norm(p[0] - p[1]) / 0.02
        fv = v - flip * T[:, None] * L[None] * h / sv; fu = u + X[None] * wd[:, None] * w / 2 / max(su, 1e-3); q = np.clip(fv, 0, 1); N = unit(c.at(q * (a - 1), fu * bb, n)); P = c.at(q * (a - 1), fu * bb); dn = unit(c.at(0 * q, fu * bb) - c.at(0 * q + 1.0, fu * bb)); P = P + dn * (np.maximum(-fv, 0) * sv)[..., None]
        k = RG.uniform(0.8, 1.2); hh = lift + tilt * k * T[:, None] + keel * (1 - np.abs(X)[None]) ** (1.0 if kind != "wing" else 2.2) * np.sin(np.pi * np.clip(T * 0.75 + 0.15, 0, 1))[:, None]; z = len(V) * 5 * nx; j = RG.integers(0, 4)
        V.append((P + N * hh[..., None]).reshape(-1, 3)); U.append(np.dstack([(j + 0.5 + 0.485 * np.broadcast_to(X, (5, nx))) / 4, (row + np.broadcast_to(0.985 - 0.97 * T[:, None], (5, nx))) / 2]).reshape(-1, 2)); Wt.append(np.broadcast_to(c.at(min(max(v, 0), 1) * (a - 1), u * bb, c.W), (5 * nx, NB)))
        F += [(z + i * nx + j_, z + i * nx + j_ + 1, z + (i + 1) * nx + j_ + 1, z + (i + 1) * nx + j_) for i in range(4) for j_ in range(nx - 1)]
    pc.add(np.vstack(V), F, np.vstack(U), "dscale", np.vstack(Wt), tag="dscales")


def field(c, v0, v1, u0, u1, w, h, step, keep=None):
    """staggered rows of scale positions between v0..v1, u0..u1 of grid c, counted in metres"""
    a, b = c.P.shape[:2]; bb = b if c.wrap else b - 1; Y = np.linalg.norm(np.diff(c.P, axis=0), axis=2).mean(1).sum(); out = []; i = 0
    while True:
        v = v1 - i * step / Y
        if v < v0:
            return out
        f = np.linspace(u0, u1, 80); q = c.at(np.full(80, min(v, 1) * (a - 1)), f * bb); X = np.linalg.norm(np.diff(q, axis=0), axis=1).sum(); m = max(1, round(X / w)); full = c.wrap and u1 - u0 > 0.99
        for j in range(m + (0 if full else i % 2)):
            u = u0 + (j + 0.5 - 0.5 * (i % 2)) / m * (u1 - u0)
            if keep is None or keep(v, u % 1.0 if full else u):
                k = RG.uniform(0.94, 1.08); out.append((v, u, X / m * 1.04 * k, h * k))
        i += 1


def flat(pc, P, N, W, width, thick=0.0040, row="strap", closed=False, tag="strap", taper=None, mat="trim"):
    pc.ribbon(P + unit(N) * thick * 0.5, N, W, width, thick, row, mat, flat=True, closed=closed, tag=tag, taper=taper)


def edge_loops(pc, V, N, F, W, pick, width=0.009, height=0.006, row="rope", step=0.010):
    """a rolled leather edge along the open borders of a skin layer whose middle passes pick(c)"""
    for l in loops(F):
        if len(l) > 14 and pick(V[l].mean(0)):
            q, n, w = V[l], N[l], W[l]; m = max(12, int(np.linalg.norm(np.diff(np.vstack([q, q[:1]]), axis=0), axis=1).sum() / step)); q, n, w = resample(np.vstack([q, q[:1]]), m + 1, np.vstack([n, n[:1]]), np.vstack([w, w[:1]])); q, n = [gaussian_filter1d(x[:-1], 1.4, axis=0, mode="wrap") for x in (q, n)]; pc.ribbon(q, unit(n), w[:-1], width, height, row, closed=True, tag="edge")


def wrinkle(x, a, k=1.0):
    return 0.5 + 0.5 * np.sin(k * (150 * x + 2.2 * np.sin(a * 2 + 9 * x) + 1.3 * np.sin(3 * a)))


def points(n, seed, lo, hi):
    """torn edge: control heights going down and up in turn, 0..1 across"""
    r = np.random.default_rng(seed); x = np.sort(np.concatenate([[0, 1], (np.arange(1, n) + r.uniform(-0.32, 0.32, n - 1)) / n])); y = np.where(np.arange(n + 1) % 2 == 0, r.uniform(0, 0.35, n + 1), r.uniform(0.45, 1.0, n + 1)); return lambda q: lo + (hi - lo) * np.interp(q, x, y)


# ================================================================ chest
def chest():
    pc = Piece("f_chest_" + OUTFIT); CHEST.append(pc)
    neck_uv = lambda V: np.column_stack([(np.arctan2(V[:, 0], -(V[:, 1] - NECK_Y)) / (2 * np.pi) + 0.5) * 0.44, V[:, 2] - 0.55 * np.maximum(np.hypot(V[:, 0], V[:, 1] - NECK_Y) - 0.06, 0)])
    m = skin_layer(pc, "mail", lambda V: (V[:, 2] > 1.50) & (V[:, 2] < 1.72) & (np.abs(V[:, 0]) < 0.17), [((0, 0, 1.52), (0, 0, -1)), ((0.15, 0, 0), (1, 0, 0)), ((-0.15, 0, 0), (-1, 0, 0)), ((0, -0.09, 1.630), (0, -0.36, 0.93))], lift=0.0055, smooth=8, uv=neck_uv, period=0.44, under=False, tag="mail collar")
    edge_loops(pc, *m, lambda c: c[2] > 1.60, 0.007, 0.005, "plain")
    for s in (1, -1):
        A = SIDE[s]; ang = lambda V: np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.512); X = lambda V: V[:, 0] * s
        loose = lambda V, N: 0.0135 * np.exp(-((X(V) - 0.405) / 0.085) ** 2) * (0.25 + 1.0 * wrinkle(X(V), ang(V), 0.8)) + 0.0035 * np.exp(-((X(V) - 0.50) / 0.05) ** 2) * wrinkle(X(V), ang(V), 1.3)
        c_ = skin_layer(pc, "ocloth", lambda V: (X(V) > 0.27) & (X(V) < 0.70) & (V[:, 2] > 1.40), [((s * 0.300, 0, 0), (-s, 0, 0)), ((s * 0.672, 0, 0), (s, 0, 0))], lift=0.0055, smooth=5, extra=loose, uv=arm_uv, period=0.28, under=False, tag="sleeve")
        edge_loops(pc, *c_, lambda c: abs(c[0]) > 0.6, 0.012, 0.005, "strap")
        sag = lambda V, N: 0.0045 * sstep(0.15, 0.20, X(V)) * wrinkle(X(V), ang(V) + 1, 0.55) + 0.002
        skin_layer(pc, "mail", lambda V: (X(V) > 0.12) & (X(V) < 0.38) & (V[:, 2] > 1.38), [((s * 0.142, 0, 0), (-s, 0, 0)), ((s * 0.330, 0, 0), (s, 0, 0))], lift=0.0095, smooth=6, extra=sag, uv=arm_uv, period=0.32, under=False, tag="mail sleeve")
        z_ = points(18, 50 + s, 0.350, 0.392); g = limb_grid("mailhem", "arm", s, 0.318, lambda p: z_(p / 360), lambda V, P: 0.0165 + 0.004 * V, "mail", nv=6, nu=128); pc.cloth(g)
    # --- the cuirass: hide shell over the bridged chest
    R = torso_shell(1.12, 1.58); tmp = Piece("tmp")
    V, N, F, W = skin_layer(tmp, "dhide", lambda V: (V[:, 2] > 1.10) & (V[:, 2] < 1.67) & (np.abs(V[:, 0]) < 0.22), [((0, 0, 1.150), (0, 0, -1)), ((0.157, 0, 0), (1, 0, 0)), ((-0.157, 0, 0), (-1, 0, 0)), ((0, -0.03, 1.606), (0, -0.25, 0.97))], lift=0.0125, smooth=12, under=False)
    th = angle_of(V); r = np.hypot(V[:, 0], V[:, 1] - cy(V[:, 2])); k = np.maximum(R(th, V[:, 2]) + 0.0125 - r, 0) * sstep(1.52, 1.46, V[:, 2]); V = V + radial(th) * k[:, None]; add_boxed(pc, V, F, "dhide", W, "cuirass")
    edge_loops(pc, V, N, F, W, lambda c: True, 0.010, 0.008)
    tmp = Piece("shell"); tmp.add(V, F, np.zeros((len(V), 2)), "dhide", W); S0 = Surf([tmp], False)
    nz, nu = 54, 120; zz = np.linspace(1.150, 1.560, nz); tt = np.arange(nu) * 3.0 - 180; Z, TT = np.meshgrid(zz, tt, indexing="ij"); A, B_ = ray_torso(TT, Z, 0.30); rr = np.full(Z.shape, np.nan); WW = np.zeros(Z.shape + (NB,)); d = radial(TT.ravel()).reshape(Z.shape + (3,))
    for i in np.ndindex(Z.shape):
        h = S0.bv.ray_cast(Vector(B_[i]), Vector(-d[i]), 0.30)
        if h[0] is not None and 0.30 - h[3] > 0.02:
            rr[i] = 0.30 - h[3]; WW[i] = S0.W[list(S0.F[h[2]])].mean(0)
    good = np.isfinite(rr); fill = R(TT, np.minimum(Z, 1.58)) + 0.012; rr = np.where(good, rr, fill); far = np.flatnonzero(~good.ravel()); WW.reshape(-1, NB)[far] = body.weights(pol(TT, Z, rr).reshape(-1, 3)[far], body.torso); rr = np.maximum(gaussian_filter(rr, (0.8, 0.8), mode=("nearest", "wrap")), rr)
    G = Cloth("hide", pol(TT, Z, rr), np.zeros((nz, nu + 1, 2)), "dhide", smooth_grid(WW, 2, wrap=True), wrap=True); v = lambda z: (z - 1.150) / 0.410; u = lambda t: ((t + 180) % 360) / 360
    from scipy.ndimage import binary_erosion
    ok = binary_erosion(np.pad(good, ((2, 2), (4, 4)), mode="wrap") | (np.pad(Z, ((2, 2), (4, 4)), mode="edge") < 1.36), np.ones((3, 5)))[2:-2, 4:-4]; gd = lambda v_, u_: ok[int(np.clip(v_, 0, 1) * (nz - 1)), int(u_ * nu) % nu]; ta = lambda u_: abs(((u_ * 360) % 360) - 180); zv = lambda v_: 1.150 + 0.410 * v_
    def body_keep(v_, u_):
        t = ta(u_); z = zv(v_); return gd(v_, u_) and t > 8 and t < 172 and not (z > 1.47 and 58 < t < 125) and z > 1.315
    hide_scales(pc, G, field(G, 0, v(1.555), 0, 1, 0.047, 0.045, 0.028, body_keep), "point", 0.0010, 0.0060, 0.0030)
    hide_scales(pc, G, field(G, v(1.205), v(1.318), 0, 1, 0.055, 0.053, 0.0345, lambda v_, u_: ta(u_) < 50 or ta(u_) > 130), "point", 0.0012, 0.0068, 0.0045)
    for t0 in (0, 180):
        n = 7; hide_scales(pc, G, [(v(1.525 - 0.0485 * i), u(t0), np.interp(i, [0, 2, 6], [0.135, 0.120, 0.100]), 0.076) for i in range(n)], "wing", 0.0045, 0.0060, 0.0070)
    for t0 in (56, -56, 124, -124):                                # side panels: seam and rivets
        z = np.linspace(1.158, 1.315, 12); P = G.at(v(z) * (nz - 1), np.full(12, u(t0) * nu)); n = radial(np.full(12, t0)); w = G.at(v(z) * (nz - 1), np.full(12, u(t0) * nu), G.W); pc.ribbon(P + n * 0.001, n, w, 0.008, 0.006, "rope", tag="seam"); t1 = t0 - np.sign(t0) * (5 if abs(t0) < 90 else -5); k = np.arange(1, 12, 3); rivets(pc, G.at(v(z[k]) * (nz - 1), np.full(4, u(t1) * nu)) + n[:4] * 0.007, n[:4], w[k], 0.0042)
    S = Surf([pc], False)
    # --- crossed straps, front and back
    def path(pts, n=46):
        q = np.array(pts, float); x = np.linspace(0, 1, n); s_ = np.linspace(0, 1, len(q)); return PchipInterpolator(s_, q[:, 0])(x), PchipInterpolator(s_, q[:, 1])(x)
    def cross(pts, gap, wd=0.031):
        t, z = path(pts); P, n, w = S.lay(*ray_torso(t, z), gap, 1.2, 0); flat(pc, P, n, w, wd, 0.0045); return P, n, w, t
    for s in (1, -1):                                              # she sees: +1 her left
        P, n, w, t = cross([(s * 40, 1.545), (s * 27, 1.47), (0, 1.375), (-s * 32, 1.300), (-s * 64, 1.262), (-s * 92, 1.255)], 0.002 if s > 0 else 0.0075)
        if s < 0:                                                  # the long one from her right shoulder: buckle, keeper, holes, metal tip
            i = 11; buckle(pc, P[i] + n[i] * 0.004, n[i], P[i + 1] - P[i - 1], w[i], 0.039); a = slice(9, 28); flat(pc, P[a] + n[a] * 0.0045, n[a], w[a], 0.030, 0.0042)
            for j in (14, 18, 21):
                pc.torus(P[j] + n[j] * 0.0092, n[j], 0.0030, 0.0012, w[j], seg=8, ring=4, tag="hole")
            j = 16; k = unit(np.cross(P[j + 1] - P[j - 1], n[j])); q = np.linspace(-0.60, 0.60, 5)[:, None]; flat(pc, P[j] + n[j] * 0.0092 + k * q * 0.032, np.repeat(n[j][None], 5, 0), w[j], 0.012, 0.0036)
            a = slice(26, 31); flat(pc, P[a] + n[a] * 0.0092, n[a], w[a], 0.034, 0.0040, "plain", taper=[1, 1, 1, 0.75, 0.15], tag="tip")
        else:                                                      # the other one hangs from an iron ring at her left shoulder
            i = 9; pc.torus(P[i] + n[i] * 0.007, n[i], 0.021, 0.0036, w[i], seg=18, ring=6, tag="ring"); j = 13; pc.torus(P[j] + n[j] * 0.005, n[j], 0.0050, 0.0018, w[j], seg=10, ring=4, tag="hole")
        i = int(np.argmin(np.abs(np.abs(t) - 43))); k = unit(np.cross(P[i + 1] - P[i - 1], n[i])); tn = unit(P[i + 1] - P[i - 1])      # claw clasps
        for e in (1, -1):
            tooth(pc, P[i] - k * e * 0.022 + n[i] * 0.008 + tn * e * 0.006, k * e + n[i] * 0.15, w[i], 0.046, 0.0055, 0.35, tn * e, seg=6, rows=5)
        cross([(180 - s * 38, 1.545), (180 - s * 24, 1.47), (180, 1.385), (180 + s * 32, 1.305), (180 + s * 62, 1.265), (180 + s * 88, 1.255)], 0.002 if s > 0 else 0.0065)
    for s in (1, -1):
        for z0 in (1.352, 1.205):                                  # side buckles
            t = np.linspace(74, 106, 14) * s; P, n, w = S.lay(*ray_torso(t, 0 * t + z0), 0.0015, 1.5, 1); flat(pc, P, n, w, 0.022, 0.0036); buckle(pc, P[7] + n[7] * 0.003, n[7], P[8] - P[6], w[7], 0.024)
    # --- gorget: hide collar with a bat-wing edge, teeth standing round the neck
    def hang(t):
        a = abs(((t + 180) % 360) - 180); e = min(a, 180 - a); return 0.064 + 0.044 * np.exp(-(e / 26) ** 2) - 0.020 * abs(np.sin(np.pi * a / 22.5)) ** 0.8
    c = mantle_grid("gorget", length=hang, neck=1.603, lift=0.0225, folds=1, fold=0.0, flare=0.0, mat="dhide", nv=15, nu=240); W_ = body.weights(c.P.reshape(-1, 3)).reshape(c.W.shape); c.W = smooth_grid(drop_arms(W_), 6, wrap=True); a_ = np.abs(((c.th + 180) % 360) - 180); n = outward(c); q = c.P.shape[0]; vv = np.linspace(1, 0, q)[:, None]
    c.P = c.P + n * (0.0070 * np.abs(np.cos(np.pi * a_ / 22.5)) ** 8 * vv + 0.004 * np.exp(-(np.minimum(a_, 180 - a_) / 5) ** 2))[..., None]; plate(pc, c, 0.0035, "rope", 0.0065); n = outward(c); nu = c.P.shape[1]; i = int(0.86 * (q - 1))
    for t, L in ((13, 0.040), (33, 0.041), (54, 0.040), (77, 0.037), (103, 0.037), (127, 0.040), (149, 0.041), (168, 0.040)):
        for s in (1, -1):
            j = (s * t) % 360 / 360 * nu; p, o, w = c.at(i, j), unit(c.at(i, j, n)), c.at(i, j, c.W); h = radial(np.array([s * t]))[0]; tooth(pc, p + o * 0.002, UP * 1.0 + h * 0.50, w, L, 0.0078, 0.22, UP - h * 0.3, cuff=0.30)
    for s in (1, -1):
        shoulder(pc, s)
    return pc


def shoulder(pc, s):
    A = SIDE[s]; w = bone(**{A + "Arm": 1.0}); out = v3(s, 0, 0); kw = dict(mat="dleather", weights=w, edge="rope", rim=0.0065)
    c = limb_grid("pauldron", "arm", s, 0.375, 0.128, 0.0, "dleather", nv=30, nu=72); v = lambda x: (0.375 - x) / 0.247; no = outward(c); nv, nu = c.P.shape[:2]; at = lambda x, a, h: (c.at(v(x) * (nv - 1), a / 360 * nu) + unit(c.at(v(x) * (nv - 1), a / 360 * nu, no)) * h, unit(c.at(v(x) * (nv - 1), a / 360 * nu, no)))
    for k, (x0, x1, sp, l) in enumerate(((0.322, 0.352, 62, 0.0185), (0.283, 0.327, 68, 0.0215), (0.243, 0.290, 74, 0.0245))):      # three lames, the upper over the lower
        cut = lambda t: 1 - 0.10 * (1 - t) ** 2; armor_plate(pc, c, lambda q: v(x0 + 0.014) - 0.055 * np.clip(1.5 - 3.0 * abs(q - 0.5), 0, 1), v(x1), lambda t: -sp * cut(t) / 360, lambda t: sp * cut(t) / 360, lift=l, tilt=0.005, stud=0.045, nv=8, nu=23, name="lame", **kw)
    main = armor_plate(pc, c, lambda q: v(0.222) - 0.075 * np.clip(1.6 - 3.2 * abs(q - 0.5), 0, 1), 1.0, lambda t: -(82 - 12 * abs(2 * t - 0.9) ** 2) / 360, lambda t: (82 - 12 * abs(2 * t - 0.9) ** 2) / 360, lift=0.0290, bulge=0.006, stud=0.036, nv=15, nu=31, name="shoulder", thick=0.0045, **kw)
    q = main.P[-1]; n = main.N[-1]; m = len(q); a = np.linspace(0, 1, m); h = 0.050 * np.sin(np.pi * np.clip(a * 0.90 + 0.05, 0, 1)) ** 0.7; dr = unit(n * 0.92 - out * 0.45); f = np.linspace(0, 1, 5)[:, None]      # the edge standing up beside the neck
    fl = Cloth("flange", q[None] - n[None] * 0.004 + dr[None] * (f * h[None])[..., None], np.dstack([np.broadcast_to(a * 0.4, (5, m)), np.broadcast_to(f * 0.1, (5, m))]), "dleather", np.broadcast_to(w, (5, m, NB)).copy()); plate(pc, fl, 0.0045, "rope", 0.0065)
    for x, a_, L, r, b in ((0.193, 4, 0.150, 0.0185, 0.36), (0.182, 42, 0.056, 0.0125, 0.22), (0.182, -42, 0.056, 0.0125, 0.22), (0.176, 66, 0.030, 0.0085, 0.15), (0.176, -66, 0.030, 0.0085, 0.15)):
        p, o = at(x, a_, 0.033); tooth(pc, p, o - out * (0.10 if L > 0.1 else -0.25), w, L, r, b, out + UP * 0.1, seg=10 if L > 0.1 else 8, rows=9 if L > 0.1 else 6, cuff=0.26)
    for x, lift, n_, sp, L in ((0.236, 0.026, 7, 56, 0.046), (0.346, 0.0205, 6, 48, 0.034)):      # teeth under the edge
        for a_ in np.linspace(-sp, sp, n_):
            p, o = at(x, a_, lift); k = 1.0 + 0.12 * np.cos(np.radians(a_ * 1.5)); tooth(pc, p, out + o * 0.55, w, L * k, 0.0080 * L / 0.046 + 0.0010, 0.30, -o, seg=6, rows=5)
    ph = np.arange(48) * 7.5; S = Surf([], False) if False else None; g = limb_grid("armstrap", "arm", s, 0.318, 0.322, 0.0205, "dleather", nv=6, nu=96); P, n, W = g.P[1], outward(g)[1], g.W[1]; flat(pc, P, n, np.broadcast_to(w, W.shape), 0.020, 0.0040, closed=True); i = int(118 / 360 * len(P)); buckle(pc, P[i] + n[i] * 0.004, n[i], P[i + 1] - P[i - 1], w, 0.023)
    # elbow cop: a round dish with a riveted rim, on the upper arm behind the elbow
    ay, az, ring, _o = arm_tools(s); p = ring(np.array([[0.440]]), np.array([[270.0]]), 0.0)[0, 0]; o = v3(0, 1, 0); r_ = np.array([0.0, 0.25, 0.5, 0.72, 0.80, 1.0]); hh = np.array([0.0300, 0.0285, 0.0230, 0.0110, 0.0055, 0.0030]); a = np.arange(20) / 20 * 2 * np.pi; R = 0.056
    X = np.outer(r_, np.cos(a)) * R; Y = np.outer(r_, np.sin(a)) * R * 0.92; P = p + X[..., None] * v3(s, 0, 0) + Y[..., None] * UP + (hh[:, None] + 0.016 - Y ** 2 * 5.5 - 0.0015 * np.abs(np.sin(2 * a))[None] * (r_ < 0.7)[:, None])[..., None] * o
    d = Cloth("elbow", P, np.dstack([np.broadcast_to(np.arange(21) / 20 * 0.5, (6, 21)), np.broadcast_to(r_[:, None] * 0.12, (6, 21))]), "hplate", np.broadcast_to(w, P.shape[:2] + (NB,)).copy(), wrap=True); pc.cloth(d); nn = np.broadcast_to(o, (20, 3)); pc.ribbon(P[-1], nn, w, 0.0075, 0.0065, "rope", closed=True, tag="elbow rim"); k = np.arange(0, 20, 2); rivets(pc, 0.5 * (P[-2] + P[-1])[k] + o * 0.0005, nn[k], np.broadcast_to(w, (10, NB)), 0.0036)
    g = limb_grid("copstrap", "arm", s, 0.400, 0.404, 0.0165, "dleather", nv=6, nu=96); flat(pc, g.P[1], outward(g)[1], np.broadcast_to(w, g.W[1].shape), 0.013, 0.0032, closed=True)


# ================================================================ legs
def trou_uv(V):
    s = np.where(V[:, 0] >= 0, 1, -1); x = np.interp(V[:, 2], [0.10, 0.60, 1.0], [0.155, 0.120, 0.105]); a = np.arctan2(V[:, 1] + np.interp(V[:, 2], [0.1, 0.6, 1.1], [0.03, 0.05, 0.065]), (np.abs(V[:, 0]) - x) * -1); return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.5, V[:, 2] + 0 * s])


def sheet(pc, name, th0, th1, ztop, hem, lay, W, seed=0, e0=None, e1=None, holes=(), mat="rag", step=1.7, nv=44, max_off=0.009):
    """hanging sheet of the skirt between two angles; hem(q), e0(v), e1(v): torn edges; holes: (angle, height, half width in degrees, half height)"""
    nv = nv if not FAST else 30; nu = int(abs(th1 - th0) / (step if not FAST else step * 1.35)) + 1; q = np.linspace(0, 1, nu); f = np.linspace(0, 1, nv); lo = np.array([float(hem(x)) for x in q]); Z = lo[None] + (ztop - lo)[None] * f[:, None]
    a = th0 + (np.array([float(e0(1 - x)) for x in f]) if e0 else 0 * f); b = th1 + (np.array([float(e1(1 - x)) for x in f]) if e1 else 0 * f); T = a[:, None] + (b - a)[:, None] * q[None]; P = skirt_point(T, Z, lay)
    cut = np.zeros((nv - 1, nu - 1), bool); tm, zm = 0.5 * (T[1:, 1:] + T[:-1, :-1]), 0.5 * (Z[1:, 1:] + Z[:-1, :-1])
    for t, z, rt, rz in holes:
        cut |= ((tm - t) / rt) ** 2 + ((zm - z) / rz) ** 2 < 1
    c = Cloth(name, P, np.dstack([T / 360 + 0.5, (Z - 0.62) / 0.56]) if mat == "rag" else np.dstack([np.radians(T) * 0.18 * tile(mat), Z * tile(mat)]), mat, W(T, Z), margin=0.006, weight_fix=0.45, cut=cut if len(holes) else None); c.on_layers = 0.004; c.max_off = max_off; c.sigma = 4.0; c.T, c.Z = T, Z; return c


def legs():
    pc = Piece("f_legs_" + OUTFIT); LEGS.append(pc); rx = run_extra(0.0060, 0.0050, 0.013)
    def ex(V, N):
        z = V[:, 2]; a = np.arctan2(V[:, 1] + 0.05, np.abs(V[:, 0]) - 0.12); return rx(V, N) + 0.0095 * np.exp(-((z - 0.58) / 0.11) ** 2) * wrinkle(z, a, 0.75) * sstep(0.44, 0.50, z) + 0.0045 * np.exp(-((z - 0.78) / 0.10) ** 2) * wrinkle(z, a + 1, 0.5)
    t_ = skin_layer(pc, "ocloth", lambda V: (V[:, 2] > 0.12) & (V[:, 2] < 1.20) & (np.abs(V[:, 0]) < 0.30), [((0, 0, 0.150), (0, 0, -1)), ((0, 0, 1.166), (0, 0, 1))], lift=0.0060, smooth=6, extra=ex, uv=trou_uv, period=0.5, tag="trousers", smooth_where=lambda b: 1 - 0.7 * np.exp(-((b[:, 2] - 0.96) / 0.05) ** 2) * (np.abs(b[:, 0]) < 0.07))
    edge_loops(pc, *t_, lambda c: c[2] > 1.1, 0.012, 0.005, "strap"); edge_loops(pc, *t_, lambda c: c[2] < 0.3, 0.010, 0.005, "rope")
    def both(T, Z):                                                # goes with her left leg; past the middle of the back it gives way a little to the right one and hangs partly from the hips
        k = sstep(150, 214, T)[..., None]; return skirtW(T, Z, 1) * (1 - 0.50 * k) + skirtW(T, Z, -1) * 0.25 * k + bone(Hips=1.0) * 0.25 * k
    right = lambda T, Z: skirtW(T, Z, -1)
    # torn cloth: from the front of her left thigh round the back to her right one
    h1, h2, e1_ = points(23, 7, 0.668, 0.748), points(9, 8, 0.672, 0.735), points(13, 9, 0.0, 4.5); big = lambda q: max(h1(q) + 0.012 * np.cos(q * 9), 0.668)
    cl = sheet(pc, "cloth", 9, 214, 1.135, big, 0.0165, both, e0=lambda x: 13 * x ** 1.5 + e1_(x), e1=lambda x: -20 * x ** 2 - e1_(1 - x), holes=((48, 0.790, 3.6, 0.017), (35, 0.768, 2.6, 0.011), (62, 0.750, 2.5, 0.012), (163, 0.790, 3.0, 0.018), (150, 0.770, 2.0, 0.012)))
    cl.weight_fix = 0.12
    side = sheet(pc, "rags", -128, -50, 1.130, h2, 0.0060, right)
    # scale panels on her right: one in front, one behind
    fr = sheet(pc, "scales_front", -64, -7, 1.130, lambda q: 0.775 - 0.030 * np.sin(np.pi * q), 0.0125, right, e1=lambda x: 0.8 * np.sin(x * 23) - 4 * x, mat="dleather", step=3.0, nv=36)
    bk = sheet(pc, "scales_back", 206, 250, 1.130, lambda q: 0.860 - 0.020 * np.sin(np.pi * q), 0.0085, right, mat="dleather", step=3.0, nv=32)
    def scaled(c, strip):
        def f(p):
            hide_scales(p, c, field(c, 0.03, 0.99, 0.03, 0.97, 0.050, 0.070, 0.040), "round", 0.0012, 0.0075, 0.0025)
            if strip:
                n = outward(c)[:, -1]; q = c.P[:, -1]; k = np.arange(len(q)); pc.ribbon(q + n * 0.004, n, c.W[:, -1], 0.017, 0.0045, "strap", flat=True, tag="strip", taper=list(1 + 0.22 * np.sin(k * 2.1)))
        return f
    CLOTHS.extend([(pc, side, None), (pc, bk, scaled(bk, False)), (pc, fr, scaled(fr, True)), (pc, cl, None)])
    pc.after = legs_fittings; return pc


def legs_fittings(pc):
    S = Surf([pc]); nv, nu = (20, 22)
    for s in (1, -1):                                              # four leather plates at each hip
        f = np.linspace(0, 1, nv)[:, None]; q = np.linspace(0, 1, nu)[None]; T = s * ((50 - 5 * (1 - f)) * (1 - q) + (112 + 6 * (1 - f)) * q); Z = 0.795 + (1.128 - 0.795) * f + 0 * q; P, n, W = S.lay(*ray_torso(T, Z), 0.0035, 1.5, 1)
        c = Cloth("hipgrid", P, np.zeros((nv, nu, 2)), "dleather", skirtW(T, Z, s)); tip = lambda x: -0.055 * np.clip(1.35 - 2.7 * abs(x - 0.45), 0, 1)
        lames(pc, c, 4, 0.06, 1.0, lambda t: 0.09 * (1 - t) ** 2, lambda t: 1 - 0.09 * (1 - t) ** 2, 0.34, 0.0010, 0.0075, tip, weights=lambda k: c.W[int((1 - (k + 0.6) / 4) * (nv - 1))].mean(0), mat="dleather", edge="rope", rim=0.0070, stud=0.050, flare=0.004, nv=8, nu=19)
        # knee pad: main shield with the thigh, its pointed lower band with the shin
        A = SIDE[s]; up, dn = bone(**{A + "UpLeg": 1.0}), bone(**{A + "Leg": 1.0}); g = limb_grid("knee", "leg", s, 0.470, 0.710, 0.0, "dleather", nv=30, nu=80); v = lambda z: (z - 0.470) / 0.240; pt = lambda q, z0, z1: v(z0 + (z1 - z0) * abs(2 * q - 1) ** 1.1); nar = lambda t: 62 - 9 * (1 - t) ** 2
        armor_plate(pc, g, lambda q: pt(q, 0.484, 0.545), lambda q: pt(q, 0.545, 0.590), -54 / 360, 54 / 360, 0.0135, "dleather", weights=dn, edge="rope", rim=0.0065, nv=8, nu=23, name="kneeband", stud=0.045)
        o = armor_plate(pc, g, lambda q: pt(q, 0.510, 0.568), lambda q: pt(q, 0.698, 0.676), lambda t: -nar(t) / 360, lambda t: nar(t) / 360, 0.0180, "dleather", weights=up, bulge=0.016, ridge=0.003, edge="rope", rim=0.0075, nv=17, nu=23, name="kneepad")
        a, b = o.P.shape[:2]; mid = o.P.reshape(-1, 3).mean(0)     # stitches
        for vv, uu in [(0.90, x) for x in np.linspace(0.12, 0.88, 7)] + [(0.10, x) for x in np.linspace(0.12, 0.88, 7)] + [(x, y) for x in (0.26, 0.42, 0.58, 0.74) for y in (0.07, 0.93)]:
            p, n = o.at(vv * (a - 1), uu * (b - 1)), unit(o.at(vv * (a - 1), uu * (b - 1), o.N)); d = mid - p; d = unit(d - (d @ n) * n); k = np.linspace(-0.0075, 0.0075, 3)[:, None]; pc.ribbon(p + n * 0.0012 + d * k, np.repeat(n[None], 3, 0), up, 0.0030, 0.0028, "plain", seg=4, tag="stitch")
        m = np.linspace(0, 1, 9); t0, t1 = 0.30, 0.70; q = np.where(m < 0.5, t0 + (0.5 - t0) * m * 2, 0.5 + (t1 - 0.5) * (m - 0.5) * 2); h = 0.66 - 0.36 * (1 - np.abs(2 * m - 1)); pp = o.at(h * (a - 1), q * (b - 1)); nn = unit(o.at(h * (a - 1), q * (b - 1), o.N)); pc.ribbon(pp + nn * 0.0004, nn, up, 0.0050, 0.0030, "cord", tag="knee mark")
        nk = outward(g); gv, gu = g.P.shape[:2]
        for z, dz, w in ((0.662, 0.75, up), (0.548, -0.75, dn)):
            i, j = v(z) * (gv - 1), 66 / 360 * gu; p, n = g.at(i, j), unit(g.at(i, j, nk)); tooth(pc, p + n * 0.012, n + UP * dz + v3(s, 0, 0) * 0.5, w, 0.052, 0.0095, 0.25, UP * np.sign(dz), cuff=0.25)
        for z, a0, a1, wd, cl in ((0.618, 50, 310, 0.024, False), (0.745, 0, 352.5, 0.024, True)):       # strap behind the knee, strap round the thigh
            t = np.linspace(a0, a1, 48); A_, B_ = ray_limb("leg", s, 0 * t + z, t, 0.030); SK_ = LEG_SKIN[0]; P, n, W = SK_.lay(A_, B_, 0.0012, 2.0, 1, cl); flat(pc, P, n, W, wd, 0.0036, closed=cl)


LEG_SKIN = []


# ================================================================ waist
def waist():
    pc = Piece("f_waist_" + OUTFIT); pc.after = waist_build; return pc


def waist_build(pc):
    S = Surf(LEGS + CHEST); zs = np.arange(0.70, 1.2601, 0.014); ts = np.arange(-180, 180, 4.0); Z, T = np.meshgrid(zs, ts, indexing="ij"); A, B_ = ray_torso(T, Z); r = np.zeros(Z.shape)
    for i in np.ndindex(Z.shape):
        d = unit(B_[i] - A[i]); h = S.bv.ray_cast(Vector(B_[i]), Vector(-d), 0.42); r[i] = 0 if h[0] is None else 0.42 - h[3]
    r = np.maximum(r, hipR(T, Z)); r = np.maximum(gaussian_filter(r, (0.8, 0.8), mode=("nearest", "wrap")), r); RO = ring_interp(r, zs, ts); hip = lambda t, z: hipW(np.array([float(t)]), np.clip(np.array([float(z)]), WZ[0], WZ[-1]))[0]; rm = lambda t, z0, z1: float(RO(np.full(12, float(t)), np.linspace(z0, z1, 12)).max())
    def hanger(t, z0, z1, wd=0.028, tip=False, holes=0, gap=0.004, follow=True):
        """strap hanging from z0 to z1 at angle t, falling plumb from what lies furthest out"""
        z = np.linspace(z0, z1, 16); th = np.full(16, float(t)); q = np.max([RO(th + d, z) for d in (-4, 0, 4)], 0); q = np.maximum.accumulate(q) if z0 - z1 < 0.1 else np.maximum(q, gaussian_filter1d(np.maximum.accumulate(q), 2, mode="nearest") - 0.004); P = pol(th, z, q + gap); s = 1 if np.sin(np.radians(t)) >= 0 else -1; k = sstep(z0 - 0.05, z0 - 0.17, z)[:, None] * (1.0 if follow else 0.0); w = hipW(th, np.clip(z, WZ[0], WZ[-1])) * (1 - k) + skirtW(th, z, s) * k; n = radial(th)
        flat(pc, P, n, w, wd, 0.0042, taper=[1] * 13 + [0.95, 0.75, 0.15] if tip else None, tag="hanger")
        if tip:
            flat(pc, P[-4:] + n[-4:] * 0.002, n[-4:], w[-4:], wd * 1.10, 0.0046, "plain", tag="tip", taper=[1, 0.95, 0.72, 0.12]); a = unit(np.cross(UP, n[0])); rivets(pc, [P[-4] + n[0] * 0.0070 + a * e * wd * 0.30 for e in (1, -1)], [n[0]] * 2, [w[-4]] * 2, 0.0030)
        for i in range(holes):
            j = 11 - 2 * i; pc.torus(P[j] + n[j] * 0.0044, n[j], 0.0032, 0.0011, w[j], seg=8, ring=4, tag="hole")
        return P[-1], n[-1], w[-1]
    ring = lambda p, n, w, R=0.0125: pc.torus(p + n * 0.004 + DOWN * R * 0.8, n, R, 0.0024, w, seg=14, ring=5, tag="ring")
    def hung(t, z0, L, r_, bend=0.22, toward=None, cords=4):
        """a tooth on a thong; it rides with the hip"""
        w = hip(t, z0); k = np.linspace(0, 1, 12); R_ = RO(np.full(12, float(t)), z0 - k * L); a, b = R_[0], R_[-1]; g = max(0.0, float((R_ - a - (b - a) * k).max())) - 0.004; p, q = pol(np.array([t]), np.array([z0]), np.array([a + g + r_]))[0], pol(np.array([t]), np.array([z0 - L]), np.array([b + g + r_ * 0.5]))[0]; pc.bead(p - unit(q - p) * r_ * 0.1, unit(p - q), r_ * 1.02, r_ * 0.6, w, "cord", seg=9, rows=4, tag="cap"); tooth(pc, p, q - p, w, L, r_, bend, toward if toward is not None else radial(np.array([t]))[0], seg=9, rows=8, cords=cords); return p
    # fur edge above the belt, torn flap under it behind
    t = np.arange(90) * 4.0 - 180; z = 0 * t + 1.211; P = pol(t, z, np.maximum(gaussian_filter1d(RO(t, z), 2.0, mode="wrap"), RO(t, z)) + 0.002); fur_trim(pc, P, radial(t) + UP * 0.45, hipW(t, z), width=0.036, height=0.020, closed=True, tufts=0.75)
    f = points(17, 21, 1.062, 1.095); q = np.linspace(0, 1, 90); v = np.linspace(0, 1, 7)[:, None]; T_ = 96 + 160 * q[None] + 0 * v; lo = np.array([f(x) for x in q]); Z_ = lo[None] + (1.165 - lo)[None] * v; P = pol(T_, Z_, gaussian_filter(np.maximum(RO(T_, Z_), RO(T_, Z_ + 0.02) - 0.002), (1, 2)) + 0.0035); pc.cloth(Cloth("flap", P, np.dstack([T_ / 360 + 0.5, (Z_ - 0.95) / 0.56]), "rag", hipW(T_, Z_)))
    b1 = belt(pc, 1.178, 0.047, 0.0055, 0.0035, RO, buckle_th=-5, buckle_size=1.20, holes=5, loops=(-40, 24, 63, -70, 118, -118, 158), stud=0.0); rh = lambda t: 1.092 - 0.030 * np.sin(np.radians(t - 12)); b2 = belt(pc, rh, 0.032, 0.0048, 0.0060, RO, buckle_th=15, buckle_size=1.25, holes=4)
    RO0 = RO; RO = lambda t, z: np.maximum(RO0(t, z), np.where(np.abs(np.asarray(z) - rh(np.asarray(t, float))) < 0.028, RO0(t, z) + 0.0125, 0)); rm = lambda t, z0, z1: float(RO(np.full(12, float(t)), np.linspace(z0, z1, 12)).max())
    # tongues of the belts: long one in front on her left, one behind; short straps with rings
    hanger(31, 1.155, 0.880, 0.030, True, 3); hanger(157, 1.155, 0.905, 0.030, True, 2)
    p, n, w = hanger(-17, 1.106, 0.985, 0.019, follow=False); ring(p, n, w, 0.0150); q, o, w = b2(-17); ring(q + UP * 0.022, o, w, 0.0145)
    for t, z0, z1, L in ((-47, 1.116, 1.040, 0.092), (56, 1.150, 1.030, 0.088), (-123, 1.150, 1.045, 0.090), (112, 1.075, 1.030, 0.078), (128, 1.070, 0.990, 0.082)):
        p, n, w = hanger(t, z0, z1, 0.015, follow=False); ring(p, n, w, 0.0115); hung(t, z1 - 0.020, L, 0.0098, 0.24, radial(np.array([t]))[0] * 0.35 + np.cross(UP, radial(np.array([t]))[0]) * (0.9 if t > 0 else -0.9))
    p, n, w = hanger(90, 1.150, 1.095, 0.026, follow=False); hung(90, 1.100, 0.205, 0.0180, 0.20, radial(np.array([90.0]))[0] * 0.4 + v3(0, -0.9, 0), cords=5)
    t = -90.0; z0 = 1.118; r_ = float(RO(np.array([t]), np.array([z0]))[0]); p = pol(np.array([t]), np.array([z0]), np.array([r_]))[0]; i0 = len(pc.v); pouch(pc, p, radial(np.array([t]))[0], hip(t, 1.10), 0.080, 0.100, 0.042, "dsoft", "dleather"); ax = np.cross(UP, radial(np.array([t]))[0]); zq = np.linspace(0.02, 0.095, 8); al = -float(np.arctan((RO0(np.full(8, t), z0 - zq)[-3:].mean() - float(RO0(np.array([t]), np.array([z0]))[0])) / zq[-2]))      # it leans with the hip
    for i in range(i0, len(pc.v)):
        d = pc.v[i] - p; pc.v[i] = p - radial(np.array([t]))[0] * 0.009 + d * np.cos(al) + np.cross(ax, d) * np.sin(al) + ax * (d @ ax)[:, None] * (1 - np.cos(al))
    for d in (-11, 11):
        hanger(t + d * 0.6, 1.155, 1.112, 0.014, follow=False)


# ================================================================ hands
def hands(s):
    pc = Piece(f"f_hands_{OUTFIT}.{'L' if s > 0 else 'R'}"); A = SIDE[s]; X = lambda V: V[:, 0] * s; j2, j3 = body_joint(A + "HandThumb2"), body_joint(A + "HandThumb3"); far, th = body.mask([A + "HandThumb2", A + "HandThumb3"]), body.mask([A + "HandThumb1", A + "HandThumb2", A + "HandThumb3"])
    g = skin_layer(pc, "dsoft", lambda V: (X(V) > 0.685) & (far < 0.5), [((s * 0.840, 0, 0), (s, 0, 0)), ((s * 0.690, 0, 0), (-s, 0, 0))], lift=0.0028, smooth=2, under=False, tag="glove"); edge_loops(pc, *g, lambda c: abs(c[0]) > 0.832, 0.0050, 0.0036, step=0.006)
    d = j3 - j2; g = skin_layer(pc, "dsoft", lambda V: (X(V) > 0.70) & (th > 0.45), [(j3 + unit(d) * 0.002, d)], lift=0.0030, smooth=2, under=False, tag="thumb"); edge_loops(pc, *g, lambda c: np.linalg.norm(c - j3) < 0.016, 0.0050, 0.0036, step=0.006)
    ang = lambda V: np.arctan2(V[:, 1] + 0.045, V[:, 2] - 1.512); b = skin_layer(pc, "dsoft", lambda V: (X(V) > 0.45) & (X(V) < 0.75), [((s * 0.484, 0, 0), (-s, 0, 0)), ((s * 0.716, 0, 0), (s, 0, 0))], lift=0.0125, smooth=8, extra=lambda V, N: 0.0038 * wrinkle(X(V), ang(V), 0.7) * sstep(0.49, 0.52, X(V)) * sstep(0.71, 0.68, X(V)), under=False, tag="bracer"); edge_loops(pc, *b, lambda c: True, 0.0085, 0.0065)
    fore, hand = bone(**{A + "ForeArm": 1.0}), bone(**{A + "Hand": 1.0}); c = limb_grid("guard", "arm", s, 0.480, 0.726, 0.0, "dleather", nv=26, nu=72); n = outward(c); nv, nu = c.P.shape[:2]; at = lambda x, a, h: (lambda i, j: (c.at(i, j) + unit(c.at(i, j, n)) * h, unit(c.at(i, j, n))))((x - 0.480) / 0.246 * (nv - 1), a / 360 * nu)
    wd = lambda t: (60 - 16 * t + 10 * (1 - t) ** 6) / 360; armor_plate(pc, c, lambda q: 0.10 - 0.10 * abs(2 * q - 1), 0.955, lambda t: -wd(t), wd, 0.0205, "dleather", weights=fore, edge="rope", rim=0.0065, stud=0.060, nv=19, nu=17, name="guard", lip=0.004)
    e = limb_grid("back", "arm", s, 0.700, 0.800, 0.0, "dleather", nv=12, nu=64) if False else None
    H = [at(0.720, a, 0.012)[0] for a in (0,)][0]; k = Surf([pc], False); f = np.linspace(0, 1, 9)[:, None]; q = np.linspace(-1, 1, 9)[None]; x = 0.708 + (0.802 - 0.708) * f + 0 * q; y = -0.062 + q * (0.032 - 0.005 * f); a_ = np.stack([s * x, y, 0 * x + 1.500], -1); P, m, W = k.lay(a_, a_ + UP * 0.10, 0.0035, 1.2, 1); o = Cloth("backhand", P, np.dstack([y, x]) * 2, "dleather", W); armor_plate(pc, o, 0.0, lambda q: 1.0 - 0.18 * (1 - abs(2 * abs(2 * q - 1) - 1)), 0.0, 1.0, 0.0, "dleather", weights=hand, edge="rope", rim=0.0050, stud=0.0, thick=0.0025, nv=9, nu=17, name="backhand")
    for t in (0.25, 0.75):                                         # two claws over the knuckles
        p = o.at(0.88 * 8, t * 8); tooth(pc, p + UP * 0.003, v3(s, 0, 0.18), hand, 0.054, 0.0080, 0.34, DOWN, cuff=0.28); rivets(pc, [o.at(0.25 * 8, t * 8) + UP * 0.003], [UP], [hand], 0.0036)
    for x, L, r in ((0.512, 0.066, 0.0110), (0.572, 0.050, 0.0092), (0.632, 0.036, 0.0075)):      # bone spikes on the outer edge
        p, m = at(x, -6, 0.0235); tooth(pc, p, m, fore, L, r, 0.38, v3(-s, 0, 0), seg=8, rows=7, cuff=0.28)
    k = Surf([pc], False)
    for x, wd_ in ((0.548, 0.021), (0.655, 0.018)):
        t = np.arange(48) * 7.5; a_, b_ = ray_limb("arm", s, 0 * t + x + 0.012 * np.cos(np.radians(t)), t, 0.032); a_[abs(((t + 6 + 180) % 360) - 180) < 0] = 0; P, m, W = k.lay(a_, b_, 0.0010, 2.2, 1, True); flat(pc, P, m, W, wd_, 0.0040, closed=True); i = 13; buckle(pc, P[i] + m[i] * 0.004, m[i], P[i + 1] - P[i - 1], W[i], wd_ * 1.15); flat(pc, P[i + 1:i + 6] + m[i + 1:i + 6] * 0.004, m[i + 1:i + 6], W[i + 1:i + 6], wd_ * 0.95, 0.0036, taper=[1, 1, 0.9, 0.4])
    return pc


# ================================================================ feet
def feet(s):
    pc = Piece(f"f_feet_{OUTFIT}.{'L' if s > 0 else 'R'}"); A = SIDE[s]; shin = bone(**{A + "Leg": 1.0}); X = lambda V: V[:, 0] * s
    def crease(V, N):
        z = V[:, 2]; a = np.arctan2(V[:, 1] + 0.03, X(V) - 0.155); return 0.0048 * np.exp(-((z - 0.135) / 0.040) ** 2) * wrinkle(z, a, 0.9) + 0.0018 * sstep(0.17, 0.25, z) * wrinkle(z, a + 2, 0.35) + 0.0022 * np.exp(-((V[:, 1] + 0.165) / 0.022) ** 2) * sstep(0.02, 0.05, z)
    V, N, F = boot(pc, s, 0.462, "dsoft", "dleather", lift=0.0125, close=0.015, extra=crease); W = body.weights(V)
    for i in range(len(pc.v)):                                     # thicker flat sole, a little below the skin's
        if pc.tag[i][0] == "sole":
            q = pc.v[i]; q[:, 2] = np.where(q[:, 2] < 0.004, -0.006, q[:, 2] * 1.25)
    S = Surf([pc], False)
    def line(t, z, gap=0.0, sm=1.5, grow=1, closed=False):
        a, b = ray_limb("leg", s, z, t, 0.045); return S.lay(a, b, gap, sm, grow, closed)
    zz = np.linspace(0.150, 0.440, 26)
    for e in (1, -1):                                              # edges of the laced opening, eyelets
        P, n, w = line(np.interp(zz, [0.15, 0.44], [25, 17]) * e, zz, 0.0008); pc.ribbon(P, n, w, 0.0085, 0.0050, "rope", tag="facing")
    lz = np.linspace(0.160, 0.425, 9); E = {}
    for e in (1, -1):
        P, n, w = line(np.interp(lz, [0.15, 0.44], [32, 23]) * e, lz, 0.0016); E[e] = (P, n, w)
        for i in range(9):
            pc.torus(P[i], n[i], 0.0034, 0.0014, w[i], seg=8, ring=4, tag="eyelet")
    for i in range(8):
        for e in (1, -1):
            t = np.linspace(0, 1, 7); th = np.interp(t, [0, 1], [np.interp(lz[i], [0.15, 0.44], [32, 23]) * e, -np.interp(lz[i + 1], [0.15, 0.44], [32, 23]) * e]); P, n, w = line(th, lz[i] + (lz[i + 1] - lz[i]) * t, 0.0022 if e > 0 else 0.0048); pc.ribbon(P, n, w, 0.0044, 0.0040, "cord", seg=5, tag="lace")
    c = limb_grid("cuff", "leg", s, 0.360, 0.468, 0.0, "dleather", nv=14, nu=96); jg = lambda q: 0.20 - 0.20 * abs(np.cos(np.pi * 4.0 * q)) ** 0.8      # turned cuff, split in front, points below
    o = armor_plate(pc, c, jg, 1.0, lambda t: (24 - 4 * t) / 360, lambda t: (336 + 4 * t) / 360, 0.0195, "dleather", weights=shin, tilt=0.0065, flare=0.004, edge="rope", rim=0.0065, nv=12, nu=61, name="cuff"); b = o.P.shape[1]
    for q in (0.015, 0.125, 0.25, 0.375, 0.625, 0.75, 0.875, 0.985):
        if abs(q - 0.5) > 0.2:
            j = q * (b - 1); p, n = o.at(0.05, j), unit(o.at(0.05, j, o.N)); tooth(pc, p + n * 0.001, DOWN + n * 0.25, shin, 0.036, 0.0068, 0.25, -n, seg=6, rows=5, cuff=0.25)
    for q, h in ((0.03, 0.82), (0.97, 0.82), (0.03, 0.35), (0.97, 0.35)):
        p, n = o.at(h * 11, q * (b - 1)), unit(o.at(h * 11, q * (b - 1), o.N)); rivets(pc, [p + n * 0.0005], [n], [shin], 0.0038)
    S = Surf([pc], False); t = np.linspace(38, 322, 48)
    for z, wd, back in ((0.338, 0.021, 125), (0.168, 0.020, 125)):
        P, n, w = line(t, 0 * t + z, 0.0010, 2.0, 1); flat(pc, P, n, w, wd, 0.0040); i = int((back - 38) / 6); buckle(pc, P[i] + n[i] * 0.004, n[i], P[i + 1] - P[i - 1], w[i], wd * 1.2)
    for z, L in ((0.300, 0.036), (0.258, 0.032), (0.216, 0.027)):  # spikes up the outer side
        P, n, w = line(np.array([88.0, 90, 92]), np.full(3, z), 0.0); tooth(pc, P[1], n[1] + UP * 0.1, shin, L, 0.0088, 0.45, UP, seg=6, rows=5, cuff=0.25)
    for y in (0.082,):                                             # seam up the back
        zc = np.linspace(0.05, 0.345, 18); P, n, w = line(0 * zc + 180, zc, 0.0); pc.ribbon(P, n, w, 0.0040, 0.0030, "cord", tag="back seam")
    return pc


# ================================================================ head
def head():
    pc = Piece("f_head_" + OUTFIT); zlow = per([0, 30, 38, 46, 60, 110, 180], [1.804, 1.801, 1.768, 1.682, 1.654, 1.655, 1.660]); shape = dict(top=0.016, tail=0.020, pinch=0.022)
    def tuck(g, off=0.0):                                          # helm_grid stands off the brow by the length of the nose: bring the brow in, and the cheeks close to the face
        P = g.P; t = np.degrees(np.arctan2(P[..., 0], -(P[..., 1] - HEAD_Y))); at_ = np.abs(t); r = np.hypot(P[..., 0], P[..., 1] - HEAD_Y); z = P[..., 2]; q = r - 0.0150 * sstep(64, 25, at_) * sstep(1.905, 1.845, z); k = sstep(72, 42, at_) * sstep(1.800, 1.765, z); q = q * (1 - k) + np.minimum(q, headR(t, np.clip(z, 1.665, 1.89)) + 0.0125 + off) * k; q = gaussian_filter(q, (0.6, 1.0), mode=("nearest", "wrap")); a = np.radians(t); g.P = np.stack([q * np.sin(a), HEAD_Y - q * np.cos(a), z], -1); return g
    c = dome(pc, tuck(helm_grid("skull", zlow, 0.0115, mat="hplate", **shape)), 0.004, "rope", 0.0075); n = outward(c); a, b = c.P.shape[:2]; u = lambda t: 0.5 + t / 360; kw = dict(weights=HEAD, edge="rope")
    at = lambda t, z, h: (lambda i, j: (c.at(i, j) + unit(c.at(i, j, n)) * h, unit(c.at(i, j, n))))(c.v(t, z) * (a - 1), (u(t) % 1) * b)
    # neck guard with a riveted band
    armor_plate(pc, c, 0.0, lambda q: c.v(180, 1.706 + 0.004 * abs(2 * q - 1)), u(82), u(278), 0.0035, "hplate", rim=0.0065, stud=0.036, nv=9, nu=41, name="nape", **kw)
    # brow with a beak in the middle
    tq = lambda q: -80 + 160 * q; zlo = per([0, 5, 13, 22, 45, 80], [1.768, 1.782, 1.802, 1.807, 1.806, 1.796]); zhi = per([0, 14, 30, 80], [1.862, 1.842, 1.836, 1.826])
    br = armor_plate(pc, c, lambda q: c.v(tq(q), float(zlo(tq(q)))) if zlo(tq(q)) > zlow(tq(q)) else 0.0, lambda q: c.v(tq(q), float(zhi(tq(q)))), u(-80), u(80), 0.0060, "hplate", ridge=0.0, rim=0.0055, nv=9, nu=65, name="brow", **kw)
    g = tuck(helm_grid("beak", per([0, 60], [1.766, 1.766]), 0.0175, mat="hplate", **shape), 0.004); w0 = lambda z: g.v(0, z); armor_plate(pc, g, lambda q: w0(1.767 + 0.052 * abs(2 * q - 1) ** 0.8), lambda q: w0(1.868 - 0.030 * abs(2 * q - 1)), u(-17), u(17), 0.0015, "hplate", ridge=0.011, rim=0.0045, nv=12, nu=17, name="beak", **kw)
    for t in (22, 31, 40, 49, 58):
        for s in (1, -1):
            p, o = at(s * t, 1.806, 0.0075); tooth(pc, p, DOWN + o * 0.12, HEAD, 0.027 - 0.0014 * abs(t - 34) / 9, 0.0056, 0.12, -o, seg=7, rows=6)
    # crest: keeled plates from the brow over the crown and down the back
    vt = lambda t, z: c.v(t, z); hide_scales(pc, c, [(vt(0, 1.850) + 0.075 * i, 0.5, 0.056 - 0.004 * i, 0.044) for i in range(5)], "point", 0.002, 0.004, 0.008, flip=-1)
    hide_scales(pc, c, [(v_, 1e-6, w, 0.052) for v_, w in ((0.93, 0.040), (0.83, 0.052), (0.73, 0.060), (0.62, 0.064), (0.50, 0.064), (0.38, 0.060))], "point", 0.003, 0.006, 0.009)
    for s in (1, -1):                                              # lower scales beside it, behind
        hide_scales(pc, c, [(v_, (s * t / 360) % 1, 0.044, 0.046) for v_, t in ((0.72, 30), (0.61, 24), (0.50, 22), (0.40, 19), (0.62, 48), (0.52, 42))], "point", 0.002, 0.005, 0.005)
        for q in (((24, 0.40), (30, 0.60), (52, 0.70), (82, 0.72), (112, 0.70), (146, 0.62)), ((50, 0.36), (62, 0.45), (84, 0.47), (110, 0.44), (128, 0.38))):      # two hide ridges over each side of the crown, the spikes stand on them
            x = np.linspace(0, 1, 26); q = np.array(q, float); k = np.linspace(0, 1, len(q)); t_, v_ = PchipInterpolator(k, q[:, 0])(x), PchipInterpolator(k, q[:, 1])(x); P = c.at(v_ * (a - 1), (0.5 + s * t_ / 360) % 1 * b); m = unit(c.at(v_ * (a - 1), (0.5 + s * t_ / 360) % 1 * b, n)); pc.ribbon(P, m, HEAD, 0.013, 0.011, "rope", taper=[0.3, 1, 1, 1, 0.3], tag="ridge")
        for t, v_, L, r in ((30, 0.60, 0.020, 0.0085), (52, 0.69, 0.030, 0.0105), (82, 0.72, 0.034, 0.0110), (112, 0.70, 0.030, 0.0105), (140, 0.66, 0.022, 0.0090), (70, 0.462, 0.026, 0.0090), (106, 0.445, 0.024, 0.0090), (92, 0.27, 0.012, 0.0065)):      # ridge of small spikes on each side of the crown
            i, j = v_ * (a - 1), (0.5 + s * t / 360) % 1 * b; p, o = c.at(i, j), unit(c.at(i, j, n)); tooth(pc, p, o + UP * 0.25, HEAD, L, r, 0.25, UP, seg=6, rows=5, mat="dleather")
    p = c.P[-1].mean(0); tooth(pc, p + v3(0, -0.006, -0.006), UP + v3(0, 0.15, 0), HEAD, 0.050, 0.0210, 0.35, v3(0, 1, 0), seg=6, rows=7, mat="dleather")
    # cheek guards
    for s in (1, -1):
        l, r = lambda t: u(s * np.interp(t, [0, 0.45, 0.75, 1], [50, 43, 40, 39])), lambda t: u(s * np.interp(t, [0, 1], [84, 80])); armor_plate(pc, c, lambda q: 0.0, lambda q: c.v(s * (40 + 40 * q), 1.760), l, r, 0.0045, "hplate", rim=0.0060, nv=13, nu=13, stud=0.055, name="cheek", **kw)
        for t, z, L, r_, d in ((44, 1.692, 0.040, 0.0065, DOWN), (41, 1.742, 0.020, 0.0060, UP * 0.6 - v3(s, 0, 0))):
            p, o = at(s * t, z, 0.0085); tooth(pc, p, d + o * 0.10, HEAD, L, r_, 0.10, -o, seg=7, rows=6, cuff=0.35)
        p, o = at(s * 60, 1.735, 0.0095); pc.torus(p, o, 0.0080, 0.0022, HEAD, seg=12, ring=5, row="rope", tag="boss"); pc.bead(p, o, 0.0045, 0.0035, HEAD, "plain")
    return pc


def legs_first():
    pc = legs(); q = Piece("legskin"); q.v, q.f, q.w, q.n = [pc.v[0]], [f for f in pc.f if max(f) < len(pc.v[0])], [pc.w[0]], len(pc.v[0]); LEG_SKIN.append(Surf([q])); return pc


run("leather_tier_4", [("chest", chest), ("legs", legs_first), ("waist", waist), ("hands", hands), ("feet", feet), ("head", head)], ["trim", "mail", "fur", "dscale", "rag", "horn", "dleather", "dhide", "dsoft", "ocloth", "hplate"])
