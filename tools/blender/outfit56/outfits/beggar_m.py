"""Male beggar outfit (Male Beggar.png, mimicking female beggar.py's 5 slots & reusing its assets/textures):
- legs: loose tattered knee-length sackcloth breeches with frayed hems, sewn patches, rough stitches,
  and hemp rope ties knotted just below the knees.
- chest: loose ragged sackcloth tunic with laced front slit, sewn burlap/dark patches & stitches,
  torn ragged hem & short sleeves, plus wrapped forearm cloth bindings with hanging rag tails.
- back: lowered ragged sackcloth cowl & tattered shoulder cape fastened with a bone pin on front-right.
- waist: multi-turn hemp rope belt with chipped wooden begging bowl (right hip), tied cloth sack
  (front-right), hanging bone charm on knotted rope tail (front-left), and hanging dark ring (left hip).
- feet: ragged cloth ankle wraps & wound foot strips leaving toes and heels bare, with ankle cords.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/beggar_m.py -- [--fast] [--nosolve] [--only=chest,legs]
"""
import os
import sys

os.environ["OUTFIT_SEX"] = "m"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scipy.ndimage import map_coordinates
from scipy.spatial import ConvexHull

import shapes
from gear import *
from shapes import _bm, _out, _smooth

OUT = "beggar"
shapes.TILE.update({"bsack": 0.5, "bhem": 0.5, "bpatch": 0.5, "bcord": 0.5})
ROW["b_rope"] = (0.006, 0.244, 0.0625)
ROW["b_strip"] = (0.256, 0.494, 0.0625)
ROW["b_thread"] = (0.505, 0.62, 0.03125)
ROW["b_pale"] = (0.63, 0.745, 0.03125)
ROW["b_crack"] = (0.80, 0.95, 0.0625)
name = lambda s, sg=None: f"{SX}_{s}_{OUT}" + ("" if sg is None else ".L" if sg > 0 else ".R")
wrap = lambda t: ((np.asarray(t, float) + 180) % 360) - 180


# ================================================================ torn cloth helpers (reused from female beggar.py)
def jag(seed, n, depth, small=0.010, m=9):
    r = np.random.default_rng(seed)
    x = np.sort((np.arange(2 * n) + r.uniform(-0.34, 0.34, 2 * n)) / (2 * n))
    y = np.where(np.arange(2 * n) % 2, r.uniform(0.45, 1.0, 2 * n), r.uniform(0.0, 0.38, 2 * n)) * depth
    k = n * m
    x2 = (np.arange(2 * k) + r.uniform(-0.3, 0.3, 2 * k)) / (2 * k)
    y2 = np.where(np.arange(2 * k) % 2, r.uniform(0.2, 1.0, 2 * k), 0.0) * small
    return lambda t: np.interp(np.asarray(t) % 1, x, y, period=1) + np.interp(np.asarray(t) % 1, x2, y2, period=1)


def refine(X, kv, ku, closed):
    X = np.asarray(X, float)
    nv, nu = X.shape[:2]
    p = 6
    Y = np.concatenate([X[:, -p:], X, X[:, :p + 1]], 1) if closed else X
    fv = np.linspace(0, nv - 1, (nv - 1) * kv + 1)
    fu = np.arange(nu * ku + 1) / ku + p if closed else np.linspace(0, nu - 1, (nu - 1) * ku + 1)
    G = np.meshgrid(fv, fu, indexing="ij")
    return np.stack([map_coordinates(Y[..., i], G, order=3 if X.shape[2] == 3 else 1, mode="nearest") for i in range(X.shape[2])], -1)


def grid_faces(a, b):
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij")
    k = (i * b + j).ravel()
    return np.stack([k, k + 1, k + b + 1, k + b], 1).tolist()


def table(P, UV, T, W):
    a, b = P.shape[:2]
    c = Cloth("t", P, None, "", W)
    return np.concatenate([P, UV, T, outward(c), W], -1).reshape(a * b, -1), grid_faces(a, b)


def cut(A, F, g):
    g = np.where(np.abs(g) < 1e-6, 1e-6, g)
    key, new, out, E = {}, [], [], []
    n = len(A)
    pos = g > 0

    def mid(a, b):
        k = (a, b) if a < b else (b, a)
        if k not in key:
            t = g[k[0]] / (g[k[0]] - g[k[1]])
            key[k] = n + len(new)
            new.append(A[k[0]] * (1 - t) + A[k[1]] * t)
        return key[k]

    for f in F:
        s = [pos[i] for i in f]
        if all(s):
            out.append(list(f))
            continue
        if not any(s):
            continue
        q, e = [], []
        for a, b in zip(f, list(f[1:]) + [f[0]]):
            if pos[a]:
                q.append(a)
            if pos[a] != pos[b]:
                e.append(mid(a, b))
                q.append(e[-1])
        if len(q) > 2:
            out.append(q)
        if len(e) == 2:
            E.append((e[0], e[1], A[[i for i in f if not pos[i]], :3].mean(0) - A[[i for i in f if pos[i]], :3].mean(0)))
    A = np.vstack([A, np.array(new)]) if new else A
    u = np.unique(np.concatenate(out))
    ix = np.full(len(A), -1)
    ix[u] = np.arange(len(u))
    return A[u], [[int(ix[i]) for i in f] for f in out], [(int(ix[a]), int(ix[b]), d) for a, b, d in E]


def emit(pc, A, F, mat, tag):
    pc.add(A[:, :3], F, A[:, 3:5], mat, A[:, 10:], tag=tag)


def fray(pc, A, E, length=0.008, step=0.0036, seed=1, drop=0.25, tag="fray"):
    if not E:
        return
    r = np.random.default_rng(seed)
    a, b = np.array([e[0] for e in E]), np.array([e[1] for e in E])
    d = unit(np.array([e[2] for e in E]))
    L = np.linalg.norm(A[a, :3] - A[b, :3], axis=1)
    if L.sum() < 1e-5:
        return
    m = max(1, int(L.sum() / step))
    k = r.choice(len(E), m, p=L / L.sum())
    t = r.random(m)[:, None]
    B_ = A[a[k]] * (1 - t) + A[b[k]] * t
    tn = unit(A[a[k], :3] - A[b[k], :3])
    g = unit(d[k] + tn * r.normal(0, 0.55, m)[:, None] + B_[:, 7:10] * r.normal(0.05, 0.22, m)[:, None] + DOWN * drop)
    l = length * np.clip(r.lognormal(-0.25, 0.45, m), 0.3, 1.6)[:, None]
    w = tn * 0.0010
    V = np.stack([B_[:, :3] - w - d[k] * 0.001, B_[:, :3] + w - d[k] * 0.001, B_[:, :3] + g * l], 1).reshape(-1, 3)
    u = r.random(m)
    v0 = r.uniform(0.635, 0.70, m)
    U = np.stack([np.column_stack([u, v0]), np.column_stack([u, v0 + 0.03]), np.column_stack([u + 0.05, v0 + 0.015])], 1).reshape(-1, 2)
    pc.add(V, np.arange(3 * m).reshape(-1, 3), U, "bcord", np.repeat(B_[:, 10:], 3, 0), tag=tag)


def threads(pc, A, E, n, lo=0.020, hi=0.048, seed=3, along=None):
    if not E:
        return
    r = np.random.default_rng(seed)
    n = min(n, len(E))
    for i in r.choice(len(E), n, replace=False):
        p = A[E[i][0]]
        o = p[7:10]
        l = r.uniform(lo, hi)
        t = np.linspace(0, 1, 6)[:, None]
        g = DOWN if along is None else along(p)
        s = np.cross(o, g)
        q = p[:3] + g * l * t + o * 0.004 * t ** 0.5 + s * (0.006 * np.sin(t * r.uniform(2, 5) + r.uniform(0, 6))) * t
        pc.ribbon(q, o, p[10:], 0.0022, 0.0020, "b_pale", "bcord", seg=3, tag="thread", taper=[1, 1, 0.8, 0.5])


def stitches(pc, P, N, W, side, step=0.013, length=0.013, seed=5, w=0.0025):
    r = np.random.default_rng(seed)
    q, n, ww, s = spaced(np.asarray(P, float), step, np.asarray(N, float), np.asarray(W, float), np.asarray(side, float))
    for a, b, c, d in zip(q, n, ww, s):
        b = unit(b)
        t = unit(np.cross(d, b))
        d = unit(d + t * r.normal(0, 0.22))
        l = length * r.uniform(0.75, 1.2)
        o = r.normal(0, 0.0015)
        pc.ribbon(np.array([a + d * (o - l / 2) + b * 0.0002, a + d * o + b * 0.0022, a + d * (o + l / 2) + b * 0.0002]),
                  b, c, w, w * 0.8, "b_thread", "bcord", seg=4, tag="stitch")


def patch(pc, f, corners, cell, seed, lift=0.0028, n=10, fr=0.006, stitch=True, length=0.0135):
    r = np.random.default_rng(seed)
    s, t = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n), indexing="ij")
    q = np.asarray(corners, float)
    X = ((1 - s) * (1 - t))[..., None] * q[0] + ((1 - s) * t)[..., None] * q[1] + (s * t)[..., None] * q[2] + (s * (1 - t))[..., None] * q[3]
    X = X + (np.ptp(q, axis=0) * gaussian_filter(r.standard_normal((n, n, 2)), (1.1, 1.1, 0)) * 0.08)
    P, N, W = f(X[..., 0], X[..., 1])
    N = unit(smooth_grid(N, 3))
    P = smooth_grid(P, 1)
    e = np.minimum(np.minimum(s, 1 - s), np.minimum(t, 1 - t))
    P = P + N * (0.0012 + (lift - 0.0012) * sstep(0, 0.16, e) + 0.0006 * np.sin(9 * s + 7 * t + seed))[..., None]
    L = lambda ax: np.concatenate([np.zeros_like(np.take(P, [0], ax)[..., 0]), np.cumsum(np.linalg.norm(np.diff(P, axis=ax), axis=2), ax)], ax)
    x0, y0 = ((0, 0), (0.5, 0), (0, 0.5), (0.5, 0.5))[cell]
    UV = np.dstack([x0 + 0.03 + np.minimum(L(1) * 2, 0.45), y0 + 0.03 + np.minimum(L(0) * 2, 0.45)])
    A = np.concatenate([P, UV, X, N, W], -1)
    ix = np.arange(n * n).reshape(n, n)
    emit(pc, A.reshape(n * n, -1), grid_faces(n, n), "bpatch", "patch")
    E = []
    for a, b in ((ix[0], ix[1]), (ix[-1], ix[-2]), (ix[:, 0], ix[:, 1]), (ix[:, -1], ix[:, -2])):
        B_ = A.reshape(n * n, -1)
        D = B_[a, :3] - B_[b, :3]
        E += [(int(i), int(j), d) for i, j, d in zip(a[:-1], a[1:], D[:-1])]
        if stitch:
            stitches(pc, B_[a, :3] - D * 0.10, B_[a, 7:10], B_[a, 10:], D, seed=seed, length=length)
    fray(pc, A.reshape(n * n, -1), E, fr, 0.0045, seed, 0.1)


def rope(pc, P, out, W, r=0.0058, closed=False, taper=None, tag="rope", seg=8):
    pc.ribbon(P, out, W, 2 * r, 2 * r, "b_rope", "bcord", seg=seg, closed=closed, tag=tag, taper=taper)


def knot(pc, p, o, W, s=0.0072, r=0.0056):
    a = np.arange(32) / 32 * 2 * np.pi
    o = unit(o)
    x = unit(np.cross(UP, o))
    y = np.cross(o, x)
    q = p + x * ((np.sin(a) + 2 * np.sin(2 * a)) * s * 0.62)[:, None] + y * ((np.cos(a) - 2 * np.cos(2 * a)) * s * 0.55)[:, None] - o * (np.sin(3 * a) * r * 0.9)[:, None]
    rope(pc, q, o, W, r, True, tag="knot")


def end(pc, P, o, W, r, seed, length=0.036):
    q = np.random.default_rng(seed)
    d = unit(P[-1] - P[-3])
    w = W[-1] if np.ndim(W) == 2 else W
    o = unit(o[-1] if np.ndim(o) == 2 else o)
    s = np.cross(d, o)
    pc.torus(P[-1] - d * 0.002, d, r * 1.05, r * 0.55, w, seg=10, ring=5, row="b_rope", tag="whipping")
    for a in np.arange(8) / 8 * 2 * np.pi:
        e = s * np.cos(a) + o * np.sin(a)
        l = length * q.uniform(0.7, 1.15)
        t = np.linspace(0, 1, 5)[:, None]
        pc.ribbon(P[-1] + e * r * 0.5 + d * l * t + e * (r * 1.3 * np.sin(t * 1.5)) + s * q.normal(0, 0.003) * t,
                  e, w, 0.0034, 0.0030, "b_pale", "bcord", seg=4, tag="rope_end", taper=[1, 1, 0.9, 0.5])


def bone_piece(pc, p0, p1, out, W, r=0.0058, tag="bone"):
    """Small animal bone (femur silhouette with flared knuckles at both ends) in pale linen material."""
    d = unit(p1 - p0)
    L = float(np.linalg.norm(p1 - p0))
    prof = smooth_prof([
        (0.000, 0.001), (0.007, r * 1.65), (0.016, r * 1.25), (0.025, r * 0.85),
        (L * 0.50, r * 0.78), (L - 0.025, r * 0.85), (L - 0.016, r * 1.30),
        (L - 0.007, r * 1.70), (L, 0.001),
    ], 16)
    lathe(pc, p0, d, prof, W, "linen", seg=12, out=unit(out), tag=tag)


# ================================================================ LEGS: tattered knee-length sackcloth breeches
def legs():
    pc = Piece(name("legs"))
    pc.trim = "bcord"
    # Loose tattered breeches from waist (1.14) down below knees (0.415), Male Beggar.png
    ex = run_extra(0.0125, 0.0095, 0.018)

    def baggy(V, N):
        z = V[:, 2]
        x = np.abs(V[:, 0])
        ang = np.arctan2(V[:, 1] + 0.04, np.abs(V[:, 0]) - 0.095)
        # Straight, natural medieval cloth drape (no circular/balloon thigh bulge), cinched at knee rope (0.475) and flaring slightly into ragged cuff below
        loose = np.interp(z, [0.40, 0.445, 0.475, 0.53, 0.68, 0.86, 1.00, 1.14],
                          [0.016, 0.012, 0.007, 0.015, 0.016, 0.015, 0.012, 0.009])
        # Subtle flat drape across inner-thigh/pelvis crease without creating a rounded bulge
        crease_fill = 0.006 * sstep(0.09, 0.02, x) * sstep(0.78, 0.86, z) * sstep(0.98, 0.90, z)
        # Extra rear-knee clearance for deep knee bend in Running
        knee_back = 0.011 * np.clip(N[:, 1], 0, 1) * sstep(0.42, 0.50, z) * sstep(0.68, 0.56, z)
        # Vertical cloth wrinkles (stronger down thighs and knees)
        folds = (0.0032 * np.sin(9 * ang + 8 * z) + 0.0020 * np.sin(15 * ang - 6 * z)) * sstep(1.06, 0.88, z)
        return ex(V, N) * sstep(1.10, 0.96, z) + loose + crease_fill + knee_back + folds

    V, N, F, W = skin_layer(
        pc, "bsack",
        lambda V: (V[:, 2] > 0.37) & (V[:, 2] < 1.18) & (body.arm_w < 0.02),
        [((0, 0, 1.145), (0, 0, 1)), ((0, 0, 0.410), (0, 0, -1))],
        lift=0.0075, smooth=8, extra=baggy, uv=leg_uv, period=0.55, under=False, tag="breeches"
    )
    # Flatten out the front groin contour slightly so trousers hang straight rather than cupping
    m_groin = (np.abs(V[:, 0]) < 0.075) & (V[:, 2] > 0.80) & (V[:, 2] < 0.98) & (V[:, 1] < 0.0)
    if m_groin.any():
        k_g = sstep(0.075, 0.025, np.abs(V[m_groin, 0])) * sstep(0.80, 0.86, V[m_groin, 2]) * sstep(0.98, 0.92, V[m_groin, 2])
        y_target = np.percentile(V[m_groin, 1], 18)
        V[m_groin, 1] = V[m_groin, 1] * (1 - 0.55 * k_g) + np.minimum(V[m_groin, 1], y_target) * (0.55 * k_g)
    # Ragged frayed cuffs + rope ties below both knees (z ~ 0.475)
    bv = BVHTree.FromPolygons(V.tolist(), [tuple(int(i) for i in f) for f in F])
    fi = [np.array(f) for f in F]

    for sg in (1, -1):
        # Per-leg BVH so inner-leg rays never hit the opposite leg!
        f_leg = [tuple(int(i) for i in f) for f in F if (V[list(f), 0].mean() * sg > 0.0)]
        bv_leg = BVHTree.FromPolygons(V.tolist(), f_leg)
        fi_leg = [np.array(f) for f in f_leg]
        # Find leg center at z=0.475
        m_leg = (V[:, 0] * sg > 0.02) & (np.abs(V[:, 2] - 0.475) < 0.02)
        if m_leg.sum() > 10:
            cx, cy_ = V[m_leg, 0].mean(), V[m_leg, 1].mean()
            # Two turns of hemp rope tied below the knee
            for dz, sd in ((0.006, 1), (-0.006, 2)):
                a = np.arange(44) / 44 * 2 * np.pi
                pts, nrms, ws_ = [], [], []
                for ang in a:
                    d = np.array([np.cos(ang), np.sin(ang), 0.0])
                    o_p = np.array([cx, cy_, 0.475 + dz + 0.0025 * np.sin(3 * ang + sd)])
                    h = bv_leg.ray_cast(Vector(o_p + d * 0.16), Vector(-d), 0.16)
                    if h[0] is not None:
                        pts.append(np.array(h[0]) + d * 0.0045)
                        nrms.append(d)
                        ws_.append(W[fi_leg[h[2]]].mean(0))
                if len(pts) > 12:
                    pts = np.column_stack([gaussian_filter1d(np.array(pts)[:, i], 1.2, mode="wrap") for i in range(3)])
                    rope(pc, pts, np.array(nrms), np.array(ws_), 0.0046, closed=True, tag="knee_rope", seg=6)
            # Hanging knotted rope tails on outer side of knee
            d_out = np.array([sg * 0.85, -0.52, 0.0])
            h_k = bv_leg.ray_cast(Vector(np.array([cx, cy_, 0.475]) + d_out * 0.16), Vector(-d_out), 0.16)
            if h_k[0] is not None:
                pk = np.array(h_k[0]) + d_out * 0.007
                wk = W[fi_leg[h_k[2]]].mean(0)
                knot(pc, pk, d_out, wk, 0.0055, 0.0045)
                for k_t in (-1, 1):
                    t = np.linspace(0, 1, 7)[:, None]
                    q = pk + DOWN * 0.068 * t + d_out * (0.010 * t) + np.cross(UP, d_out) * (k_t * 0.014 * t)
                    rope(pc, q, d_out, wk, 0.0038, tag="knee_rope_tail", seg=5)
                    end(pc, q, d_out, wk, 0.0034, 200 + sg * 10 + k_t, 0.016)

        # Ragged cloth edge strips hanging along the lower breech hem (z ~ 0.415)
        m_hem = (V[:, 0] * sg > 0.02) & (V[:, 2] < 0.435)
        if m_hem.sum() > 10:
            vh = V[m_hem]
            wh = W[m_hem]
            ang_h = np.arctan2(vh[:, 1] - cy_, vh[:, 0] - cx)
            ord_h = np.argsort(ang_h)
            vh, wh = vh[ord_h][::2], wh[ord_h][::2]
            nh = unit((vh - [cx, cy_, 0]) * [1, 1, 0])
            # Jagged triangles along hem
            r_j = np.random.default_rng(30 + sg)
            for idx in range(len(vh) - 1):
                p0, p1 = vh[idx], vh[idx + 1]
                if np.linalg.norm(p1 - p0) > 0.04:
                    continue
                drop = r_j.uniform(0.012, 0.042)
                pm = 0.5 * (p0 + p1) + DOWN * drop + nh[idx] * 0.002
                pc.add(np.array([p0, p1, pm]), [(0, 1, 2)], np.array([[0.1, 0.1], [0.2, 0.1], [0.15, 0.02]]),
                       "bsack", np.array([wh[idx], wh[idx + 1], wh[idx]]), tag="hem_rag")

    # Sewn patches & rough mending stitches on breeches (front thighs & back)
    def surf_on(a, b, back=False):
        a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
        P_, n_, w_ = np.zeros(a.shape + (3,)), np.zeros(a.shape + (3,)), np.zeros(a.shape + (NB,))
        dy = 1.0 if back else -1.0
        for i in np.ndindex(a.shape):
            h = bv.ray_cast(Vector((a[i], dy * 0.6, b[i])), Vector((0, -dy, 0)))
            if h[0] is None:
                h = bv.find_nearest(Vector((a[i], dy * 0.2, b[i])))
            m_ = np.array(h[1])
            P_[i] = h[0]
            n_[i] = m_ if m_[1] * dy > 0 else -m_
            w_[i] = W[fi[h[2]]].mean(0)
        return P_, n_, w_

    # Sewn patches & worn dark knee patches on breeches (matching Male Beggar.png)
    patch(pc, lambda a, b: surf_on(a, b, False), [(0.068, 0.63), (0.140, 0.62), (0.145, 0.70), (0.070, 0.71)], 0, 301, n=8)
    patch(pc, lambda a, b: surf_on(a, b, False), [(-0.142, 0.67), (-0.072, 0.66), (-0.068, 0.74), (-0.140, 0.75)], 1, 302, n=8)
    # Dark worn patches at both knees
    patch(pc, lambda a, b: surf_on(a, b, False), [(0.075, 0.515), (0.132, 0.512), (0.134, 0.562), (0.078, 0.565)], 3, 304, n=7)
    patch(pc, lambda a, b: surf_on(a, b, False), [(-0.134, 0.515), (-0.076, 0.512), (-0.074, 0.562), (-0.132, 0.565)], 3, 305, n=7)
    patch(pc, lambda a, b: surf_on(a, b, True), [(-0.136, 0.72), (-0.062, 0.71), (-0.066, 0.80), (-0.138, 0.81)], 2, 303, n=8)
    # Waistband ribbon
    for l in loops(F):
        if len(l) > 20 and V[l, 2].mean() > 1.05:
            q = np.column_stack([gaussian_filter1d(V[l][:, i], 1.5, mode="wrap") for i in range(3)])
            pc.ribbon(q[::2], N[l][::2], W[l][::2], 0.014, 0.0035, "b_strip", "bcord", seg=6, closed=True, flat=True, tag="waistband")
    return pc


# ================================================================ CHEST: loose tattered tunic + forearm wraps
NY = float(np.mean(body.V[np.abs(body.V[:, 2] - 1.60) < 0.01, 1]))
_zs = np.arange(0.90, 1.561, 0.01)
_T, _Z = np.meshgrid(TH, _zs)
_R = torso_shell(0.90, 1.56)(_T, _Z)
_R = gaussian_filter(np.pad(_R, ((0, 0), (14, 14)), mode="wrap"), (3.5, 4.5))[:, 14:-14]
_R = np.maximum(_R, torso_shell(0.90, 1.56)(_T, _Z) * 0.25 + _R * 0.75)
looseR = ring_interp(_R, _zs, TH)


def tunic(V, N):
    th, z, x = angle_of(V), V[:, 2], np.abs(V[:, 0])
    a = np.radians(th)
    k = sstep(1.52, 1.44, z) * sstep(0.195, 0.155, x)
    # Loose medieval tunic bloused above the rope belt (z ~ 1.11) and flaring cleanly OVER the breeches below belt
    f = pipe(17 * a + 1.0 * np.sin(3 * a + 5 * z) + 0.8 * np.sin(5 * a), 0.12)
    off = np.interp(z, [0.90, 0.99, 1.06, 1.11, 1.18, 1.28, 1.42, 1.54],
                    [0.050, 0.044, 0.036, 0.026, 0.034, 0.030, 0.020, 0.013])
    # Extra lower-back Spine1 clearance for torso bend in Running/Run_03
    off = off + 0.013 * sstep(95, 145, np.abs(th)) * sstep(1.06, 1.15, z) * sstep(1.36, 1.24, z)
    bl = off + 0.0045 * f * sstep(1.44, 1.24, z) + 0.0024 * np.sin(4 * a + 24 * z)
    r = looseR(th, np.clip(z, 0.90, 1.56)) + bl
    return (V + N * (0.012 + 0.0016 * np.sin(28 * z + 5 * a))[:, None]) * (1 - k)[:, None] + pol(th, z, r) * k[:, None]


def chest():
    pc = Piece(name("chest"))
    pc.trim = "bcord"
    B0 = body.V
    m = (B0[:, 2] > 0.86) & (B0[:, 2] < 1.60) & (np.abs(B0[:, 0]) < 0.245) & (body.mask(["Head"]) < 0.5) & ~((B0[:, 2] < 1.22) & (body.arm_w > 0.5))
    T = body.T[m[body.T].all(1)]
    used = np.unique(T)
    ix = np.full(len(B0), -1)
    ix[used] = np.arange(len(used))
    bm = _bm(B0[used], ix[T])
    shapes.bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    base = np.array([v.co for v in bm.verts])
    _smooth(bm, 14)
    V, N, F = _out(bm)
    bm.free()
    W = body.weights(base)
    V = tunic(V, N)
    for _ in range(2):
        d, n, _q = B.signed(body.bvh, V)
        V = V + n * np.clip(0.0085 - d, 0, 0.025)[:, None]
    bm = _bm(V, F)
    _smooth(bm, 2)
    V, N, F = _out(bm)
    bm.free()

    A = np.concatenate([V, torso_uv(V) * 0, base[:, [0, 2]], N, W], 1)
    x, y, z = V.T
    front = y < cy(z) - 0.02
    rho = np.hypot(base[:, 0], base[:, 1] - NY)
    an = np.degrees(np.arctan2(np.abs(base[:, 0]), -(base[:, 1] - NY)))
    smax = lambda a, b: 0.5 * (a + b + np.sqrt((a - b) ** 2 + 0.016 ** 2)) - 0.004
    neck = smax(rho - np.interp(an, [0, 45, 90, 135, 180], [0.088, 0.088, 0.089, 0.086, 0.084]),
                np.interp(an, [0, 60, 100, 180], [1.485, 1.505, 1.555, 1.575]) - base[:, 2])
    # Ragged bottom hem hanging down over the hips (z ~ 0.91..0.96, Male Beggar.png)
    hem = z - 0.915 - jag(51, 13, 0.055, 0.012)((angle_of(V) % 360) / 360)
    # Short laced front neck slit (z = 1.40 .. 1.50)
    slit = lambda z_: 0.022 * np.clip((z_ - 1.405) / 0.085, 0, 1.15) ** 0.85
    front_slit = np.where(front & (z > 1.405), np.abs(x) - slit(z), 1.0)
    LAYERS.append((V.copy(), F, W))

    A1, F1, E1 = cut(A, F, np.min([hem, 0.198 - np.abs(base[:, 0]), neck, front_slit], 0))
    add_round(pc, A1[:, :3], F1, "bsack", A1[:, 10:], torso_uv, 1.0, "tunic")
    fray(pc, A1, [e for e in E1 if A1[e[0], 2] < 0.99], 0.009, 0.0036, 52)
    threads(pc, A1, [e for e in E1 if A1[e[0], 2] < 0.98], 8, 0.018, 0.040, 53)

    # BVH for patches & front lacing on tunic
    b_t = BVHTree.FromPolygons(A1[:, :3].tolist(), [tuple(f) for f in F1])

    def face_on(back=False):
        dy = 1.0 if back else -1.0

        def f(a, b):
            a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
            P_, n_, w_ = np.zeros(a.shape + (3,)), np.zeros(a.shape + (3,)), np.zeros(a.shape + (NB,))
            for i in np.ndindex(a.shape):
                h = b_t.ray_cast(Vector((a[i], dy * 0.6, b[i])), Vector((0, -dy, 0)))
                if h[0] is None:
                    h = b_t.find_nearest(Vector((a[i], dy * 0.2, b[i])))
                m_ = np.array(h[1])
                P_[i] = h[0]
                n_[i] = m_ if m_[1] * dy > 0 else -m_
                w_[i] = A1[list(F1[h[2]]), 10:].mean(0)
            return P_, n_, w_
        return f

    f_fr = face_on(False)
    f_bk = face_on(True)
    # Sewn burlap & dark-brown patches on chest & back (matching Male Beggar.png)
    patch(pc, f_fr, [(-0.115, 1.24), (-0.032, 1.25), (-0.040, 1.35), (-0.122, 1.34)], 0, 61, lift=0.0032)
    patch(pc, f_fr, [(0.035, 1.26), (0.125, 1.24), (0.132, 1.35), (0.042, 1.37)], 3, 62, lift=0.0032)
    patch(pc, f_bk, [(-0.120, 1.24), (-0.045, 1.25), (-0.052, 1.35), (-0.128, 1.34)], 0, 63, lift=0.0032)
    patch(pc, f_bk, [(-0.020, 0.96), (0.115, 1.00), (0.105, 1.07), (-0.030, 1.03)], 2, 64, lift=0.0032)

    # Criss-cross lacing across front neck slit
    zl = np.array([1.415, 1.434, 1.454, 1.474])
    for s in (1, -1):
        q = np.column_stack([[s * (-1) ** i * (slit(z_) + 0.009) for i, z_ in enumerate(zl)], zl])
        K_, _n, wk = f_fr(q[:, 0], q[:, 1])
        k = np.linspace(0, len(q) - 1, 6 * (len(q) - 1) + 1)
        P_l = np.column_stack([np.interp(k, np.arange(len(q)), K_[:, i]) for i in range(3)])
        w_l = np.column_stack([np.interp(k, np.arange(len(q)), wk[:, i]) for i in range(NB)])
        for i, x_ in enumerate(P_l):
            h = body.ray(body.bvh, np.array([x_[0], -0.6, x_[2]]), np.array([0, 1.0, 0]), 1.0)
            if h is not None:
                P_l[i, 1] = min(x_[1], h[1] - 0.004)
        pc.ribbon(P_l + np.array([0, -0.003, 0]), np.array([0, -1.0, 0.1]), w_l, 0.0038, 0.0032, "b_thread", "bcord", seg=5, tag="lacing")

    # Ragged short sleeves + wrapped cloth forearm bindings (Male Beggar.png)
    for s in (1, -1):
        sleeve(pc, s)
        forearm_wraps(pc, s)
    return pc


def sleeve(pc, s):
    nu, nv = (68, 32) if FAST else (104, 46)
    X, PH = np.meshgrid(np.linspace(0.175, 0.445, nv), np.arange(nu) / nu * 360 + 180, indexing="ij")
    a = np.radians(PH)
    under = 0.5 - 0.5 * np.cos(a)
    e = np.interp(X, [0.175, 0.21, 0.28, 0.36, 0.45], [0.006, 0.014, 0.020, 0.026, 0.032]) * (1 - 0.45 * under * sstep(0.32, 0.20, X)) + 0.014 * under * sstep(0.28, 0.45, X)
    f = np.sin(4 * a + 9 * X + s) * 0.55 + 0.45 * np.sin(7 * a - 14 * X + 2 * s)
    P = arm_tools(s)[2](X, PH % 360, e + 0.0045 * sstep(0.20, 0.32, X) * f * (1 - 0.4 * under))
    W = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(nv, nu, NB), 4, wrap=True)
    underlayer(P, W, True)
    k = 2
    Q, Wq = refine(P, k, k, True), refine(W, k, k, True)
    m, n = Q.shape[:2]
    x, u = np.meshgrid(np.linspace(0.175, 0.445, m), np.arange(n) / (n - 1), indexing="ij")
    A, F = table(Q, np.dstack([u * 0.32 + (0.1 if s > 0 else 0.55), 0.5 + np.clip(0.475 - x, 0.002, 0.49)]), np.dstack([u, x]), Wq)
    hem = 0.435 - 0.010 * np.cos(4 * np.pi * A[:, 5]) - jag(70 + s, 7, 0.050, 0.011)(A[:, 5])
    A, F, E = cut(A, F, hem - A[:, 6])
    emit(pc, A, F, "bhem", "sleeve")
    fray(pc, A, E, 0.009, 0.0036, 72 + s, 0.0)
    threads(pc, A, E, 5, 0.018, 0.040, 74 + s, along=lambda p: np.array([s * 0.94, 0.0, -0.34]))


def forearm_wraps(pc, s):
    """Layered torn cloth strips wound around the lower forearm & wrist with hanging rag tails (Male Beggar.png)."""
    ring = arm_tools(s)[2]
    s_name = "Left" if s > 0 else "Right"
    ph = np.arange(44) / 44 * 360.0
    a = np.radians(ph)
    # 7 overlapping spiral cloth strips from mid-forearm (0.565) to wrist (0.695)
    for i, x0 in enumerate(np.linspace(0.565, 0.695, 7)):
        tilt = 0.008 * np.sin(a + i * 1.1)
        X = (x0 + tilt)[None, :]
        PH = ph[None, :]
        off = (0.0095 + 0.0014 * (i % 2) + 0.0012 * np.sin(3 * a + i))[None, :]
        P = ring(X, PH, off)[0]
        O = unit(P - ring(X, PH, np.full_like(off, -0.02))[0])
        W = body.weights(ring(X, PH, np.full_like(off, 0.001))[0])
        for bi_i, b in enumerate(body.bones):
            if (s_name + "Hand") in b:
                W[:, body.bi[s_name + "ForeArm"]] += W[:, bi_i]
                W[:, bi_i] = 0
        pc.ribbon(P, O, W, 0.028, 0.0036, "b_strip", "bcord", seg=6, closed=True, flat=True, tag="arm_wrap")
        if i in (0, 3, 5):
            pc.ribbon(P + O * 0.0022, O, W, 0.0040, 0.0036, "b_rope", "bcord", seg=5, closed=True, tag="arm_cord")
    # Hanging ragged cloth tail on underside of forearm
    p0 = ring(np.array([[0.605]]), np.array([[180.0]]), np.array([[0.008]]))[0, 0]
    w0 = body.weights(p0[None])[0]
    t = np.linspace(0, 1, 7)[:, None]
    q = p0 + DOWN * 0.075 * t + np.array([s * 0.010, -0.006, 0.0]) * np.sin(t * 2.5)
    pc.ribbon(q, np.array([0.0, -1.0, 0.0]), w0, 0.011, 0.003, "b_strip", "bcord", seg=4, flat=True, tag="wrap_tail", taper=[1, 0.85, 0.45, 0.15])


# ================================================================ BACK: lowered ragged cowl, tattered cape & bone pin
smooth360 = lambda f, s: (lambda v: (lambda t: np.interp(np.asarray(t, float) % 360, np.arange(361), np.append(v, v[0]))))(gaussian_filter1d(f(np.arange(360.0)), s, mode="wrap"))
CL = per([0, 30, 60, 90, 120, 150, 180], [0.195, 0.205, 0.215, 0.220, 0.215, 0.245, 0.285])


def back():
    pc = Piece(name("back"))
    pc.trim = "bcord"
    c = short_cape("cape", length=CL, lift=0.026, over=0.008, mat="bhem", neck=1.572, folds=11, fold=0.0060, flare=0.08,
                   nv=36 if not FAST else 26, nu=160 if not FAST else 110)
    c.hidden = True
    f = smooth360(per([0, 45, 95, 140, 180], [0.138, 0.118, 0.106, 0.165, 0.242]), 14)
    g = mantle_grid("cowl", length=f, neck=smooth360(per([0, 25, 70, 180], [1.542, 1.564, 1.592, 1.595]), 10),
                    start=0.008, lift=0.030, arms=True, fold=0.0, flare=0.0, mat="bsack",
                    nv=52 if not FAST else 36, nu=170 if not FAST else 120)
    nv, nu = g.P.shape[:2]
    u = np.linspace(1, 0, nv)[:, None]
    t = np.radians(g.th)
    bk = sstep(0.2, -0.9, np.cos(t))
    fr = sstep(0.1, 0.9, np.cos(t))
    n = outward(g)
    TK = 0.022 + 0.018 * bk + 0.005 * fr
    body_ = TK * np.minimum(1, u / 0.14) ** 0.6 * sstep(1.0, 0.72, u) - 0.0075 * sstep(0.86, 1.0, u)
    ph = 2 * np.pi * (3.1 * u ** 0.85 + 0.60 * np.sin(t + 0.5) * fr + 0.10 * np.sin(3 * t + 1) + 0.06 * np.sin(5 * t))
    ph2 = 2 * np.pi * (5.3 * u + 0.95 * np.sin(t - 0.4) * fr + 0.25 * np.sin(2 * t + 0.6) + 0.12 * np.sin(4 * t))
    fold = 0.0085 * pipe(ph, 0.10) + 0.0032 * np.sin(ph2)
    h = body_ + fold * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.6 * (0.85 + 0.35 * bk)
    P = g.P + n * h[..., None]
    up = np.exp(-(u / 0.11) ** 2) * (0.032 - 0.020 * fr)
    P[..., 2] += up
    P += radial(g.th) * (np.exp(-(u / 0.16) ** 2) * (0.006 + 0.004 * np.sin(4 * t + 1)))[..., None]
    W = smooth_grid(drop_arms(body.weights(P.reshape(-1, 3)).reshape(nv, nu, NB)), 8, wrap=True)
    g.P, g.W = P, W
    pc.cloth(g)
    o = unit((P[-1] - [0, NECK_Y, 0]) * [1, 1, 0])
    r = [P[-1], P[-1] + UP * 0.002 - o * 0.004, P[-1] - UP * 0.010 - o * 0.006, P[-1] - UP * 0.030 - o * 0.002, P[-1] - UP * 0.055 + o * 0.008]
    add_rings(pc, np.stack(r), "bsack", np.stack([W[-1]] * 5), "cowl_in")

    # Bone toggle pin fastening the cowl on front-right collarbone (Male Beggar.png)
    j_pin = int(np.argmin(np.abs(wrap(g.th[0] + 32.0))))
    i_pin = int(nv * 0.58)
    p_pin = P[i_pin, j_pin] + n[i_pin, j_pin] * 0.009
    w_pin = W[i_pin, j_pin]
    s_pin = unit(np.cross(UP, n[i_pin, j_pin]) * 0.88 - UP * 0.48)
    bone_piece(pc, p_pin - s_pin * 0.045, p_pin + s_pin * 0.045, n[i_pin, j_pin], w_pin, r=0.0050, tag="cowl_bone_pin")

    def trim(p):
        k = 1
        Q, Wq = refine(c.P, k, k, True), refine(c.W, k, k, True)
        a, b = Q.shape[:2]
        v, tu = np.meshgrid(np.linspace(0, 1, a), np.arange(b) / (b - 1), indexing="ij")
        th = tu * 360
        Lq = curve(CL, th[0])
        d = v * Lq[None]
        A, F = table(Q, np.dstack([tu, 0.5 + np.clip(0.055 + d, 0.002, 0.49)]), np.dstack([th, d]), Wq)
        T, D = A[:, 5], A[:, 6]
        rag = jag(91, 13, 0.052, 0.011)(T / 360) * np.interp(np.abs(wrap(T)), [0, 160, 178], [1, 1, 0.35])
        top = f(T) - 0.055 - 0.060 * np.abs(np.sin(np.radians(T))) - (curve(CL, T) - D)
        A, F, E = cut(A, F, np.min([D - rag, -top], 0))
        emit(p, A, F, "bhem", "cape")
        E = [e for e in E if CL(A[e[0], 5]) - A[e[0], 6] > f(A[e[0], 5]) - 0.012]
        threads(p, A, [e for e in E if A[e[0], 6] < 0.045], 10, 0.020, 0.042, 93)
    CLOTHS.append((pc, c, trim))
    return pc


# ================================================================ WAIST: rope belt, bowl, tied sack, bone charm, ring
def outer_hip(th, z):
    return np.maximum(hipR(th, np.clip(z, 0.85, 1.24)), looseR(th, np.clip(z, 0.90, 1.56))) + 0.032


def level(z, off, wob, seed):
    n = 110 if FAST else 180
    t = np.arange(n) / n * 360 - 180
    a = np.radians(t)
    zz = z + wob * np.sin(2 * a + seed) + 0.5 * wob * np.sin(3 * a + 2 * seed)
    r = np.max([outer_hip(t, zz + d) for d in (-0.010, 0, 0.010)], 0)
    r = np.maximum(gaussian_filter1d(r, 3, mode="wrap"), r)
    r = gaussian_filter1d(r, 1.5, mode="wrap") + off
    return pol(t, zz, r), radial(t), hipW(t, zz)


def settle(P, o, gap):
    s = 0.0
    Q = np.asarray(P, float).reshape(-1, 3)
    for _ in range(28):
        X = Q + o * s
        m = (outer_hip(angle_of(X), np.clip(X[:, 2], 0.85, 1.22)) + gap - np.hypot(X[:, 0], X[:, 1] - cy(X[:, 2]))).max()
        s += m
        if abs(m) < 2e-4:
            break
    return o * s


def bowl(pc, th=-78.0, z=1.015):
    """Chipped wooden begging bowl on right hip (reused from female beggar.py)."""
    o = radial(np.array([th]))[0]
    ax = unit(0.82 * o + 0.35 * radial(np.array([-15.0]))[0] + UP * 0.20)
    s = unit(np.cross(UP, ax))
    v = np.cross(ax, s)
    n = 56 if FAST else 84
    a = np.arange(n) / n * 2 * np.pi
    R = 0.078
    prof = np.array([(0.0, 0.004), (0.0, 0.025), (0.003, 0.033), (0.013, 0.052), (0.030, 0.068), (0.050, 0.076),
                     (0.065, R), (0.069, R - 0.002), (0.070, R - 0.0055), (0.067, R - 0.009), (0.049, 0.067),
                     (0.030, 0.058), (0.018, 0.044), (0.012, 0.025), (0.010, 0.003)])
    nick = np.zeros(n)
    for k, d, w in ((2.55, 0.016, 0.05), (0.75, 0.010, 0.045), (4.9, 0.007, 0.05)):
        nick += d * np.exp(-(((a - k + np.pi) % (2 * np.pi) - np.pi) / w) ** 2)
    rim = np.interp(np.arange(len(prof)), [3, 6, 9, 11], [0, 1, 1, 0])
    D = prof[:, :1] - rim[:, None] * nick[None] + rim[:, None] * 0.0016 * np.sin(3 * a + 1)[None]
    r = prof[:, 1:] * (1 + 0.012 * np.sin(2 * a + 0.5) + 0.006 * np.sin(5 * a))[None]
    p = pol(np.array([th]), np.array([z]), np.array([0.22]))[0]
    P = p + ax * D[..., None] + s * (r * np.cos(a))[..., None] + v * (r * np.sin(a))[..., None]
    mv = settle(P, o, 0.006)
    P = P + mv
    W = hip_point(th, z, 0.03, 0.30)[2]
    UV = np.dstack([r * np.cos(a), r * np.sin(a) + 0.10 + 0.4 * D]) * tile("wood")
    pc.cloth(Cloth("bowl", P, np.concatenate([UV, UV[:, :1]], 1), "wood", np.broadcast_to(W, P.shape[:2] + (NB,)).copy(), wrap=True))
    top = int(np.argmin(np.linalg.norm(P[7] - (P[7].mean(0) + UP * R), axis=1)))
    return P[7, top], ax, W


def sack(pc, th=-38.0, z=1.060):
    """Tied cloth beggar's pouch at front-right (reused from female beggar.py, positioned per Male Beggar.png)."""
    o = radial(np.array([th]))[0]
    s = np.cross(UP, o)
    n = 40 if FAST else 60
    a = np.arange(n) / n * 2 * np.pi
    H = 0.165
    d = np.array([0, 0.010, 0.030, 0.060, 0.095, 0.125, 0.148, 0.160, 0.165, 0.166])
    w = np.array([0.015, 0.019, 0.032, 0.048, 0.058, 0.063, 0.060, 0.050, 0.028, 0.002])
    q = np.concatenate([[0], np.cumsum(np.hypot(np.diff(d), np.diff(w)))])
    x = np.linspace(0, q[-1], 22 if FAST else 32)
    d, w = PchipInterpolator(q, d)(x), PchipInterpolator(q, w)(x)
    h = d / H
    e = np.interp(h, [0, 0.4, 0.85, 1], [1.0, 0.95, 0.72, 0.72])[:, None]
    sq = lambda y: np.sign(y) * np.abs(y) ** e
    g = 1 + np.interp(h, [0, 0.12, 0.45, 0.8, 1], [0.16, 0.13, 0.055, 0.02, 0.02])[:, None] * np.sin(9 * a + 1 + 1.5 * h[:, None])
    dp = np.interp(h, [0, 0.3, 0.75, 1], [1.0, 0.72, 0.62, 0.58])[:, None]
    c = pol(np.array([th]), np.array([z]), np.array([0.22]))[0]
    P = c + DOWN * d[:, None, None] + s * (sq(np.cos(a)[None]) * w[:, None] * g)[..., None] + o * (sq(np.sin(a)[None]) * w[:, None] * g * dp)[..., None]
    dr = np.array([0, 0.008, 0.022, 0.036, 0.040, 0.032, 0.014])
    wr = np.array([0.015, 0.019, 0.026, 0.033, 0.032, 0.022, 0.011])
    R_ = c + UP * dr[:, None, None] + s * (np.cos(a) * wr[:, None])[..., None] + o * (np.sin(a) * wr[:, None] * 0.85)[..., None]
    mv = settle(np.concatenate([P, R_]), o, 0.008)
    P, R_, c = P + mv, R_ + mv, c + mv
    W = hip_point(th, z - 0.06, 0.03, 0.55)[2]
    add_rings(pc, P, "linen", W, "sack")
    add_rings(pc, R_, "linen", W, "sack_ruffle")
    for dz in (0.003, -0.004):
        rope(pc, c + UP * dz + s * (np.cos(a[::2]) * 0.019)[:, None] + o * (np.sin(a[::2]) * 0.019)[:, None],
             unit(s * np.cos(a[::2])[:, None] + o * np.sin(a[::2])[:, None]), W, 0.0044, True, tag="tie")
    return c, o, W


def waist():
    pc = Piece(name("waist"))
    pc.trim = "bcord"
    # Three turns of rough hemp rope around waist (z ~ 1.115)
    for z, off, w, sd in ((1.132, 0.006, 0.0014, 1.0), (1.118, 0.008, 0.0016, 2.2), (1.104, 0.007, 0.0014, 3.8)):
        P, o, W = level(z, off, w, sd)
        rope(pc, P, o, W, 0.0064, closed=True)

    # Front-left knot + long hanging rope tail + hanging bone charm (Male Beggar.png)
    tk = 26.0
    rk = float(outer_hip(tk, 1.115)) + 0.014
    pk = pol(np.array([tk]), np.array([1.115]), np.array([rk]))[0]
    ok = radial(np.array([tk]))[0]
    wk = hipW(np.array([tk]), np.array([1.115]))[0]
    knot(pc, pk, ok, wk, 0.0085, 0.0065)

    for dt, z1, r_, sd in ((-4.0, 0.855, 0.0056, 1), (8.0, 0.905, 0.0052, 2)):
        zz = np.linspace(1.110, z1, 14)
        tt = tk + dt + 1.5 * np.sin((zz - 1.11) * 18)
        rr = outer_hip(tt, zz) + 0.016
        P_t, O_t, W_t = pol(tt, zz, rr), radial(tt), hipW(tt, np.clip(zz, WZ[0], WZ[-1]))
        rope(pc, P_t, O_t, W_t, r_, tag="rope_hang", seg=7)
        end(pc, P_t, O_t, W_t, r_, sd)
        if dt > 0:
            # Hanging bone charm tied at the end of the front-left cord (Male Beggar.png)
            bone_piece(pc, P_t[-1] + UP * 0.015, P_t[-1] + DOWN * 0.105, O_t[-1], W_t[-1], r=0.0068, tag="belt_bone")

    # Chipped wooden begging bowl on right hip (-78 deg)
    rp, ax_b, bw = bowl(pc, th=-78.0, z=1.015)
    # Cord connecting belt to bowl rim
    pb0 = pol(np.array([-72.0]), np.array([1.115]), np.array([float(outer_hip(-72.0, 1.115)) + 0.012]))[0]
    wb0 = hipW(np.array([-72.0]), np.array([1.115]))[0]
    t_b = np.linspace(0, 1, 10)[:, None]
    rope(pc, pb0 * (1 - t_b) + (rp + UP * 0.005) * t_b, radial(np.array([-75.0]))[0], wb0 * (1 - t_b) + bw * t_b, 0.0048, tag="bowl_cord")

    # Tied cloth sack at front-right (-38 deg)
    cs, os_, ws = sack(pc, th=-38.0, z=1.055)
    ps0 = pol(np.array([-36.0]), np.array([1.115]), np.array([float(outer_hip(-36.0, 1.115)) + 0.012]))[0]
    t_s = np.linspace(0, 1, 8)[:, None]
    rope(pc, ps0 * (1 - t_s) + cs * t_s, os_, ws, 0.0048, tag="sack_cord")

    # Hanging dark iron/wood ring on left hip (+64 deg, Male Beggar.png)
    th_rg = 64.0
    o_rg = radial(np.array([th_rg]))[0]
    r_rg = float(outer_hip(th_rg, 1.03)) + 0.030
    p_rg = pol(np.array([th_rg]), np.array([1.020]), np.array([r_rg]))[0]
    w_rg = hipW(np.array([th_rg]), np.array([1.06]))[0]
    # Torus ring in dark wood material
    a_r = np.arange(28) / 28 * 2 * np.pi
    s_rg = np.cross(UP, o_rg)
    ring_pts = p_rg + s_rg * (np.cos(a_r) * 0.044)[:, None] + UP * (np.sin(a_r) * 0.044)[:, None]
    pc.ribbon(ring_pts, o_rg, w_rg, 0.0105, 0.0105, "b_crack", "wood", seg=8, closed=True, tag="hip_ring")
    # Rope loop tying ring to belt
    pr0 = pol(np.array([th_rg]), np.array([1.115]), np.array([float(outer_hip(th_rg, 1.115)) + 0.012]))[0]
    t_r = np.linspace(0, 1, 8)[:, None]
    rope(pc, pr0 * (1 - t_r) + (p_rg + UP * 0.044) * t_r, o_rg, w_rg, 0.0052, tag="ring_cord")
    knot(pc, p_rg + UP * 0.052, o_rg, w_rg, 0.0068, 0.0052)
    return pc


# ================================================================ FEET: ragged cloth ankle & foot wraps (reused from female beggar.py)
def band_ring(sg, c, nrm, m=52, reach=0.15):
    nrm = unit(np.asarray(nrm, float))
    x = unit(np.cross(nrm, [0.13, 0.21, 1.0] if abs(nrm[2]) < 0.8 else [1.0, 0.1, 0]))
    y = np.cross(nrm, x)
    q = []
    for a in np.arange(72) / 72 * 2 * np.pi:
        d = x * np.cos(a) + y * np.sin(a)
        h = body.ray(body.leg[sg], c + d * reach, -d, reach)
        if h is not None:
            q.append(((h - c) @ x, (h - c) @ y))
    q = np.array(q)
    q = q[ConvexHull(q).vertices]
    q = np.vstack([q, q[:1]])
    q = resample(np.column_stack([q, 0 * q[:, 0]]), m + 1)[0][:-1, :2]
    q = np.column_stack([gaussian_filter1d(q[:, i], 1.0, mode="wrap") for i in (0, 1)])
    tn = np.roll(q, -1, 0) - np.roll(q, 1, 0)
    o2 = unit(np.column_stack([tn[:, 1], -tn[:, 0]]))
    o2 = o2 if ((q - q.mean(0)) * o2).sum() > 0 else -o2
    P = c + x * q[:, :1] + y * q[:, 1:]
    o = x * o2[:, :1] + y * o2[:, 1:]
    k = np.array([np.array(body.leg[sg].find_nearest(Vector(p))[1]) for p in P])
    k = unit(gaussian_filter1d(k, 2.0, axis=0, mode="wrap"))
    return P, unit(0.35 * o + k), body.weights(P)


def feet(sg):
    pc = Piece(name("feet", sg))
    pc.trim = "bcord"
    m = body.mask([SIDE[sg] + "Leg", SIDE[sg] + "Foot"]) > 0.5
    v = body.V[m]
    nu, nv = (52, 22) if FAST else (76, 30)
    PH = np.arange(nu) / nu * 360 + 180
    zz = np.linspace(0.066, 0.218, nv)
    R = np.zeros((nv, nu))
    C0 = []
    for i, z in enumerate(zz):
        q = v[np.abs(v[:, 2] - max(z, 0.115)) < 0.012]
        c = (q.min(0) + q.max(0)) / 2
        C0.append([c[0], c[1], z])
    C0 = np.array(C0)
    C0[:, :2] = gaussian_filter1d(C0[:, :2], 2, axis=0, mode="nearest")
    a = np.radians(PH)
    D = np.stack([sg * np.sin(a), -np.cos(a), 0 * a], -1)
    for i, j in np.ndindex(nv, nu):
        h = body.ray(body.leg[sg], C0[i] + D[j] * 0.14, -D[j], 0.14)
        R[i, j] = np.nan if h is None else (h - C0[i]) @ D[j]
    R = np.where(np.isfinite(R), R, np.nanmedian(R))
    R = np.maximum(gaussian_filter(R, (1.2, 1.6), mode=("nearest", "wrap")), R)
    Zg = zz[:, None]
    off = 0.0058 + 0.0022 * np.sin(2 * np.pi * Zg / 0.034 + 1.6 * np.sin(a + sg)) + 0.012 * sstep(0.185, 0.218, Zg)
    P = C0[:, None] + D[None] * (R + np.maximum(off, 0.0040))[..., None]
    W = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(nv, nu, NB), 2, wrap=True)
    Q, Wq = refine(P, 2, 2, True), refine(W, 2, 2, True)
    b, n = Q.shape[:2]
    z, t = np.meshgrid(np.linspace(0.066, 0.218, b), np.arange(n) / (n - 1), indexing="ij")
    A, F = table(Q, np.dstack([t * 0.5, z * 2]), np.dstack([t, z]), Wq)
    f = wrap(A[:, 5] * 360 + 180)
    lo = np.interp(np.abs(f), [0, 40, 90, 140, 180], [0.106, 0.100, 0.084, 0.076, 0.082]) + jag(110 + sg, 6, 0.014, 0.005, 5)(A[:, 5])
    hi = 0.214 - jag(113 + sg, 6, 0.014, 0.006, 5)(A[:, 5])
    A, F, E = cut(A, F, np.minimum(A[:, 6] - lo, hi - A[:, 6]))
    emit(pc, A, F, "bsack", "ankle cloth")
    fray(pc, A, E, 0.006, 0.0035, 115 + sg, 0.0)

    # Foot center x from male foot mesh
    mf = v[v[:, 2] < 0.07]
    fx_mid = float(mf[:, 0].mean())
    for i, (y, yaw, pitch, w, lift) in enumerate((
        (-0.148, 7, -4, 0.026, 0.0046), (-0.134, -15, -6, 0.028, 0.0052), (-0.118, 18, -8, 0.028, 0.0046),
        (-0.104, -20, -14, 0.025, 0.0052), (-0.090, 20, -18, 0.025, 0.0046), (-0.076, -18, -26, 0.025, 0.0052),
    )):
        yw, pt = np.radians(yaw), np.radians(pitch)
        d = np.array([sg * 0.12, -0.992, 0])
        d = np.array([d[0] * np.cos(yw) - d[1] * np.sin(yw), d[0] * np.sin(yw) + d[1] * np.cos(yw), 0]) * np.cos(pt) + UP * np.sin(-pt)
        z_t = np.interp(y, [-0.19, -0.12, -0.06], [0.020, 0.030, 0.048])
        q, o, w_ = band_ring(sg, np.array([fx_mid, y, z_t]), d)
        q = q + o * lift
        for _ in range(2):
            tn = unit(np.roll(q, -1, 0) - np.roll(q, 1, 0))
            sd = np.cross(tn, unit(o - (o * tn).sum(1, keepdims=True) * tn)) * w * 0.46
            need = np.max([0.0072 - B.signed(body.bvh, q + k * sd)[0] for k in (-1, 0, 1)], 0)
            need = np.maximum(gaussian_filter1d(need, 1.0, mode="wrap"), need)
            q = q + unit(o) * np.clip(need, 0, 0.008)[:, None]
        q[:, 2] = np.maximum(q[:, 2], -0.0085)
        pc.ribbon(q, o, w_, w, 0.0034, "b_strip", "bcord", seg=8, closed=True, flat=True, tag="strip")
        if i % 2 == 0:
            pc.ribbon(q + o * 0.0024, o, w_, 0.0042, 0.0038, "b_rope", "bcord", seg=6, closed=True, tag="foot cord")

    for z, tx, ty, l in ((0.184, 6, 5, 0.0090), (0.172, -9, 2, 0.0095), (0.160, 5, -8, 0.0090), (0.146, -4, 9, 0.0095), (0.128, 11, -5, 0.0092)):
        i = int(np.argmin(np.abs(zz - z)))
        q, o, w_ = band_ring(sg, np.array([C0[i, 0], C0[i, 1], z]), [np.sin(np.radians(tx)), np.sin(np.radians(ty)), 1.0])
        rope(pc, q + o * l, o, w_, 0.0032, True, tag="ankle cord", seg=6)
    return pc


run(OUT, [("legs", legs), ("chest", chest), ("waist", waist), ("feet", feet), ("back", back)],
    ["bsack", "bhem", "bpatch", "bcord", "wood", "linen"])
