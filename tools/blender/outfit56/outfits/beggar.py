"""The beggar, female: lowered cowl with a ragged shoulder cape, crossed-over sackcloth tunic with a laced slit, two-layer torn wrap skirt over plain under-shorts, rope belt
with a wooden bowl and a tied sack, cloth strips wound round ankles and feet. Every torn edge is cut into the cloth itself. Own textures: beggar_tex.py.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/beggar.py -- --fast [--nosolve] [--only=legs]
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scipy.ndimage import map_coordinates
from scipy.spatial import ConvexHull

import shapes
from gear import *
from shapes import _bm, _out, _smooth

OUT = "beggar"
shapes.TILE.update({"bsack": 0.5, "bhem": 0.5, "bpatch": 0.5, "bcord": 0.5})
ROW["b_rope"] = (0.006, 0.244, 0.0625); ROW["b_strip"] = (0.256, 0.494, 0.0625); ROW["b_thread"] = (0.505, 0.62, 0.03125); ROW["b_pale"] = (0.63, 0.745, 0.03125); ROW["b_crack"] = (0.80, 0.95, 0.0625)
name = lambda s, sg=None: f"{SX}_{s}_{OUT}" + ("" if sg is None else ".L" if sg > 0 else ".R")
wrap = lambda t: ((np.asarray(t, float) + 180) % 360) - 180


# ================================================================ torn cloth: sheets of points with everything that belongs to a point in one table
# columns: 0-2 point, 3-4 texture, 5-6 the garment's own two coordinates, 7-9 outward normal, 10.. weights
def jag(seed, n, depth, small=0.010, m=9):
    """torn edge: f(turns 0..1) -> 0..depth; n big rags with pointed tips and narrow tears, small nicks on top; closed round the circle"""
    r = np.random.default_rng(seed); x = np.sort((np.arange(2 * n) + r.uniform(-0.34, 0.34, 2 * n)) / (2 * n)); y = np.where(np.arange(2 * n) % 2, r.uniform(0.45, 1.0, 2 * n), r.uniform(0.0, 0.38, 2 * n)) * depth
    k = n * m; x2 = (np.arange(2 * k) + r.uniform(-0.3, 0.3, 2 * k)) / (2 * k); y2 = np.where(np.arange(2 * k) % 2, r.uniform(0.2, 1.0, 2 * k), 0.0) * small
    return lambda t: np.interp(np.asarray(t) % 1, x, y, period=1) + np.interp(np.asarray(t) % 1, x2, y2, period=1)


def refine(X, kv, ku, closed):
    """finer grid through the points of a coarse one"""
    X = np.asarray(X, float); nv, nu = X.shape[:2]; p = 6; Y = np.concatenate([X[:, -p:], X, X[:, :p + 1]], 1) if closed else X; fv = np.linspace(0, nv - 1, (nv - 1) * kv + 1); fu = np.arange(nu * ku + 1) / ku + p if closed else np.linspace(0, nu - 1, (nu - 1) * ku + 1); G = np.meshgrid(fv, fu, indexing="ij")
    return np.stack([map_coordinates(Y[..., i], G, order=3 if X.shape[2] == 3 else 1, mode="nearest") for i in range(X.shape[2])], -1)


def grid_faces(a, b):
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij"); k = (i * b + j).ravel(); return np.stack([k, k + 1, k + b + 1, k + b], 1).tolist()


def table(P, UV, T, W):
    """a grid as table and faces, its normals pointing away from the body"""
    a, b = P.shape[:2]; c = Cloth("t", P, None, "", W); return np.concatenate([P, UV, T, outward(c), W], -1).reshape(a * b, -1), grid_faces(a, b)


def cut(A, F, g):
    """keep the part of a sheet where g > 0, cut exactly along g = 0. Returns table, faces and the new edges: (point a, point b, direction out of the cloth)"""
    g = np.where(np.abs(g) < 1e-6, 1e-6, g); key, new, out, E = {}, [], [], []; n = len(A); pos = g > 0

    def mid(a, b):
        k = (a, b) if a < b else (b, a)
        if k not in key:
            t = g[k[0]] / (g[k[0]] - g[k[1]]); key[k] = n + len(new); new.append(A[k[0]] * (1 - t) + A[k[1]] * t)
        return key[k]
    for f in F:
        s = [pos[i] for i in f]
        if all(s):
            out.append(list(f)); continue
        if not any(s):
            continue
        q, e = [], []
        for a, b in zip(f, list(f[1:]) + [f[0]]):
            if pos[a]:
                q.append(a)
            if pos[a] != pos[b]:
                e.append(mid(a, b)); q.append(e[-1])
        if len(q) > 2:
            out.append(q)
        if len(e) == 2:
            E.append((e[0], e[1], A[[i for i in f if not pos[i]], :3].mean(0) - A[[i for i in f if pos[i]], :3].mean(0)))
    A = np.vstack([A, np.array(new)]) if new else A; u = np.unique(np.concatenate(out)); ix = np.full(len(A), -1); ix[u] = np.arange(len(u))
    return A[u], [[int(ix[i]) for i in f] for f in out], [(int(ix[a]), int(ix[b]), d) for a, b, d in E]


def emit(pc, A, F, mat, tag):
    pc.add(A[:, :3], F, A[:, 3:5], mat, A[:, 10:], tag=tag)


def fray(pc, A, E, length=0.008, step=0.0032, seed=1, drop=0.25, tag="fray"):
    """short loose thread ends along cut edges, one triangle each"""
    if not E:
        return
    r = np.random.default_rng(seed); a, b = np.array([e[0] for e in E]), np.array([e[1] for e in E]); d = unit(np.array([e[2] for e in E])); L = np.linalg.norm(A[a, :3] - A[b, :3], axis=1); m = int(L.sum() / step)
    k = r.choice(len(E), m, p=L / L.sum()); t = r.random(m)[:, None]; B = A[a[k]] * (1 - t) + A[b[k]] * t; tn = unit(A[a[k], :3] - A[b[k], :3]); g = unit(d[k] + tn * r.normal(0, 0.55, m)[:, None] + B[:, 7:10] * r.normal(0.05, 0.22, m)[:, None] + DOWN * drop); l = length * np.clip(r.lognormal(-0.25, 0.45, m), 0.3, 1.6)[:, None]; w = tn * 0.0010
    V = np.stack([B[:, :3] - w - d[k] * 0.001, B[:, :3] + w - d[k] * 0.001, B[:, :3] + g * l], 1).reshape(-1, 3); u = r.random(m); v0 = r.uniform(0.635, 0.70, m); U = np.stack([np.column_stack([u, v0]), np.column_stack([u, v0 + 0.03]), np.column_stack([u + 0.05, v0 + 0.015])], 1).reshape(-1, 2)
    pc.add(V, np.arange(3 * m).reshape(-1, 3), U, "bcord", np.repeat(B[:, 10:], 3, 0), tag=tag)


def threads(pc, A, E, n, lo=0.022, hi=0.050, seed=3, along=None):
    """a few longer loose threads hanging from a cut edge; along: hang that way instead of straight down (sleeves: along the arm)"""
    r = np.random.default_rng(seed)
    for i in r.choice(len(E), n, replace=False):
        p = A[E[i][0]]; o = p[7:10]; l = r.uniform(lo, hi); t = np.linspace(0, 1, 6)[:, None]; g = DOWN if along is None else along(p); s = np.cross(o, g); q = p[:3] + g * l * t + o * 0.004 * t ** 0.5 + s * (0.006 * np.sin(t * r.uniform(2, 5) + r.uniform(0, 6)) - 0.0) * t
        pc.ribbon(q, o, p[10:], 0.0022, 0.0020, "b_pale", "bcord", seg=3, tag="thread", taper=[1, 1, 0.8, 0.5])


def stitches(pc, P, N, W, side, step=0.0125, length=0.0125, seed=5, w=0.0024):
    """big rough stitches across a line of points; side: direction across it"""
    r = np.random.default_rng(seed); q, n, ww, s = spaced(np.asarray(P, float), step, np.asarray(N, float), np.asarray(W, float), np.asarray(side, float))
    for a, b, c, d in zip(q, n, ww, s):
        b = unit(b); t = unit(np.cross(d, b)); d = unit(d + t * r.normal(0, 0.22)); l = length * r.uniform(0.75, 1.2); o = r.normal(0, 0.0015)
        pc.ribbon(np.array([a + d * (o - l / 2) + b * 0.0002, a + d * o + b * 0.0022, a + d * (o + l / 2) + b * 0.0002]), b, c, w, w * 0.8, "b_thread", "bcord", seg=4, tag="stitch")


def patch(pc, f, corners, cell, seed, lift=0.0024, n=10, fr=0.006, stitch=True, length=0.0135):
    """patch sewn on a surface f(a, b) -> points, normals, weights; corners: its four corners in (a, b), going round from lower left"""
    r = np.random.default_rng(seed); s, t = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n), indexing="ij"); q = np.asarray(corners, float); X = ((1 - s) * (1 - t))[..., None] * q[0] + ((1 - s) * t)[..., None] * q[1] + (s * t)[..., None] * q[2] + (s * (1 - t))[..., None] * q[3]
    X = X + (np.ptp(q, axis=0) * gaussian_filter(r.standard_normal((n, n, 2)), (1.1, 1.1, 0)) * 0.10); P, N, W = f(X[..., 0], X[..., 1]); N = unit(smooth_grid(N, 3)); P = smooth_grid(P, 1); e = np.minimum(np.minimum(s, 1 - s), np.minimum(t, 1 - t)); P = P + N * (0.0010 + (lift - 0.0010) * sstep(0, 0.16, e) + 0.0006 * np.sin(9 * s + 7 * t + seed))[..., None]
    L = lambda ax: np.concatenate([np.zeros_like(np.take(P, [0], ax)[..., 0]), np.cumsum(np.linalg.norm(np.diff(P, axis=ax), axis=2), ax)], ax); x0, y0 = ((0, 0), (0.5, 0), (0, 0.5), (0.5, 0.5))[cell]; UV = np.dstack([x0 + 0.03 + np.minimum(L(1) * 2, 0.45), y0 + 0.03 + np.minimum(L(0) * 2, 0.45)])
    A = np.concatenate([P, UV, X, N, W], -1); ix = np.arange(n * n).reshape(n, n); emit(pc, A.reshape(n * n, -1), grid_faces(n, n), "bpatch", "patch"); E = []
    for a, b in ((ix[0], ix[1]), (ix[-1], ix[-2]), (ix[:, 0], ix[:, 1]), (ix[:, -1], ix[:, -2])):
        B = A.reshape(n * n, -1); D = B[a, :3] - B[b, :3]; E += [(int(i), int(j), d) for i, j, d in zip(a[:-1], a[1:], D[:-1])]
        if stitch:
            stitches(pc, B[a, :3] - D * 0.10, B[a, 7:10], B[a, 10:], D, seed=seed, length=length)
    fray(pc, A.reshape(n * n, -1), E, fr, 0.004, seed, 0.1)


def shift(A, d):
    B = A.copy(); B[:, :3] += B[:, 7:10] * np.asarray(d)[..., None] if np.ndim(d) else B[:, 7:10] * d; return B


def rope(pc, P, out, W, r=0.0058, closed=False, taper=None, tag="rope", seg=8):
    pc.ribbon(P, out, W, 2 * r, 2 * r, "b_rope", "bcord", seg=seg, closed=closed, tag=tag, taper=taper)


# ================================================================ the skirt's surface, shared by skirt, ropes, bowl and sack
ZB, ZT = 0.662, 1.187
_z = np.arange(0.62, 1.241, 0.02); _t, _h = np.meshgrid(TH, _z); _r = skirtR(_t, _h) + np.interp(_h, [0.7, 0.9, 1.10, 1.187], [0.009, 0.009, 0.006, 0.0045]); _up = sstep(1.10, 1.15, _h); _r = _r * (1 - _up) + (hipR(_t, _h) + 0.0118) * _up
_k = sstep(1.13, 1.07, _z)[:, None]; _r = np.maximum(_r, np.maximum.accumulate((_r * _k)[::-1], axis=0)[::-1]); _r = gaussian_filter1d(gaussian_filter1d(_r, 1.2, axis=0, mode="nearest"), 1.2, axis=1, mode="wrap")
_r = _r + 0.042 * np.clip((1.02 - _h) / 0.35, 0, None) ** 1.15 * (0.30 + 0.70 * np.abs(np.sin(np.radians(_t))))
hangR = ring_interp(_r, _z, TH)
amp = lambda z: np.interp(z, [0.66, 0.85, 1.00, 1.10, 1.15, 1.187], [0.0125, 0.0100, 0.0062, 0.0036, 0.0022, 0.0012])


def pleats(th, z):
    a = np.radians(th); k = sstep(1.13, 0.90, z); near = pipe(31 * a + 0.9 * np.sin(5 * a) + 0.5 * np.sin(z * 12 + 3 * a), 0.10); far = np.sin(13 * a + 1.0 * np.sin(3 * a + 1.0) + 0.9 * np.sin(z * 5 + 2 * a)); big = np.sin(5 * a + 0.6 + 0.9 * np.sin(2.6 * z + a))
    return near * (1 - k) + (0.60 * far + 0.45 * big) * k


outer = lambda th, z: hangR(th, z) + 1.75 * amp(z)


def sW(th, z):
    """the halves of the skirt follow their legs and share a middle strip in front and behind"""
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); x = skirtR(th, z) * np.sin(np.radians(th)); s = np.sin(np.pi / 2 * np.clip(x / np.interp(z, [0.6, 0.9, 1.0], [0.085, 0.062, 0.050]), -1, 1))[..., None]
    return skirtW(th, z, 1) * (1 + s) / 2 + skirtW(th, z, -1) * (1 - s) / 2


# ================================================================ LEGS
TH0 = -34.0                                                          # the texture's seam lies in the opening of the wrap
EL = PchipInterpolator([0.60, 0.80, 0.95, 1.08, 1.20], [16, 7, -3, -10, -15]); ER = PchipInterpolator([0.60, 0.80, 0.86, 0.98, 1.08, 1.20], [-66, -56, -50, -30, -21, -17])
HUP = per([0, 180], [0.0, 0.0])


def legs():
    pc = Piece(name("legs")); pc.trim = "bcord"
    # the addition: plain short under-shorts, so that nothing shows in the run
    ex = run_extra(0.0065, 0.0035, 0.009); ctr = lambda V: np.column_stack([(np.arctan2(V[:, 1] + 0.055, np.abs(V[:, 0]) - 0.105) / (2 * np.pi) + 0.5) * 0.60, V[:, 2]])
    more = lambda V, N: ex(V, N) * sstep(1.12, 1.04, V[:, 2]) + 0.006 * sstep(0.955, 0.905, V[:, 2]) * np.clip(-N[:, 0] * np.sign(V[:, 0]), 0, 1)
    V, N, F, W = skin_layer(pc, "bsack", lambda V: (V[:, 2] > 0.86) & (V[:, 2] < 1.20) & (body.arm_w < 0.02), [((0, 0, 1.172), (0, 0, 1)), ((0, 0, 0.892), (0, 0, -1))], lift=0.0060, smooth=6, extra=more, uv=ctr, period=0.60, tag="under-shorts")
    for l in loops(F):
        if len(l) > 20:
            q = np.column_stack([gaussian_filter1d(V[l][:, i], 1.5, mode="wrap") for i in range(3)]); pc.ribbon(q[::2], N[l][::2], W[l][::2], 0.012, 0.0030, "b_strip", "bcord", seg=6, closed=True, flat=True, tag="shorts_hem")
    nu, nv = (240, 48) if not FAST else (168, 36); T = TH0 + np.arange(nu) / nu * 360; Z, Tg = np.meshgrid(np.linspace(ZB, ZT, nv), T, indexing="ij"); P = pol(Tg, Z, hangR(Tg, Z) + amp(Z) * (0.75 + pleats(Tg, Z)))
    c = Cloth("skirt", P, None, "bhem", sW(Tg, Z), wrap=True, margin=0.010, weight_fix=0.5, pin_curve=sstep(1.18, 1.08, Z[:, 0])); c.hidden = True; c.sigma = 4.0; c.max_off = (0.013 - 0.008 * FRONT(Tg))[..., None]

    def trim(p):
        kv, ku = 2, 2; Q, Wq = refine(c.P, kv, ku, True), refine(c.W, kv, ku, True); I = refine(run_offset(c, 0.0065), kv, ku, True); a, b = Q.shape[:2]; tu = np.arange(b) / b; z, th = np.meshgrid(np.linspace(ZB, ZT, a), TH0 + np.arange(b) / (b - 1) * 360, indexing="ij"); u = (th - TH0) / 360; par = np.dstack([wrap(th), z])
        S, F = table(Q, np.dstack([u, 0.5 + np.clip(z - 0.745, 0.002, 0.498)]), par, Wq); U, Fu = table(Q - I, np.dstack([u, np.clip(z - 0.660, 0.002, 0.498)]), par, Wq)
        # upper cloth: a wrap whose front edge runs from the waist to a point; torn hem, one long tear behind
        t, zz = S[:, 5], S[:, 6]; turn = (t % 360) / 360; j = jag(11, 12, 0.066, 0.012); hem = np.interp(t, [-180, -150, -120, -90, -62, -50, 0, 10, 24, 32, 44, 60, 90, 120, 150, 180], [0.782, 0.792, 0.765, 0.752, 0.756, 0.800, 0.795, 0.748, 0.788, 0.752, 0.750, 0.772, 0.752, 0.772, 0.748, 0.782]) + j(turn)
        wob = 0.8 * np.sin(zz * 95) + 0.6 * np.sin(zz * 230 + 1) + 0.5 * np.sin(zz * 410); op = np.maximum(t - EL(zz) + wob, ER(zz) + wob - t) * 0.0030
        slit = np.maximum((np.abs(wrap(t + 146) + 1.2 * np.sin(zz * 60)) - 5.5 * sstep(0.905, 0.76, zz) + 0.4) * 0.003, (zz - 0.905) * 0.4)
        g = np.minimum(np.minimum(zz - hem, op), slit); A, F1, E = cut(S, F, g); emit(p, A, F1, "bhem", "wrap skirt"); fray(p, A, E, 0.0085, 0.0030, 21); threads(p, A, [e for e in E if A[e[0], 6] < 0.86], 9, seed=22)
        # longer under-layer, hidden parts left out
        t, zz = U[:, 5], U[:, 6]; turn = (t % 360) / 360; hem = 0.676 + np.interp(t, [-180, -140, -100, -55, -30, -12, 6, 22, 40, 60, 100, 150, 180], [0.014, 0.004, 0.0, 0.010, 0.046, 0.016, 0.0, 0.044, 0.030, 0.002, 0.0, 0.010, 0.014]) + jag(31, 15, 0.048, 0.011)(turn); inside = np.minimum(t - ER(zz) + 16, EL(zz) + 16 - t) * 0.0030; hole = np.min([np.hypot(wrap(t - q) * 0.0042, zz - h) - s * (1 + 0.35 * np.sin(5 * np.arctan2(zz - h, wrap(t - q) * 0.0042) + q)) for q, h, s in ((118, 0.722, 0.007), (-162, 0.716, 0.0085))], 0)
        A2, F2, E2 = cut(U, Fu, np.min([zz - hem, np.maximum(1.00 - zz, inside), hole], 0)); emit(p, A2, F2, "bhem", "under layer"); fray(p, A2, [e for e in E2 if A2[e[0], 6] < 0.80], 0.0065, 0.0030, 33, 0.0)
        # patches and mends, sewn on the finished cloth
        cf = Cloth("f", Q[:, :-1], None, "", Wq[:, :-1], wrap=True); nf = outward(cf); In = I[:, :-1]
        def on(th_, z_, inner=0.0):
            fv, fu = (np.asarray(z_) - ZB) / (ZT - ZB) * (a - 1), ((np.asarray(th_) - TH0) % 360) / 360 * (b - 1); return cf.at(fv, fu) - inner * cf.at(fv, fu, In), unit(cf.at(fv, fu, nf)), cf.at(fv, fu, Wq[:, :-1])
        for q, cell, sd in (([(25, 0.795), (41, 0.785), (43, 0.852), (27, 0.858)], 0, 1), ([(23, 0.868), (39, 0.862), (37, 0.925), (24, 0.918)], 1, 2),                         # front, her left
                            ([(-56, 0.862), (-45, 0.880), (-37, 0.945), (-56, 0.950)], 2, 3), ([(127, 0.845), (150, 0.840), (150, 0.930), (128, 0.935)], 0, 4),            # her right front; behind, her left
                            ([(-161, 0.840), (-137, 0.848), (-139, 0.930), (-160, 0.925)], 0, 5), ([(-150, 1.000), (-122, 0.995), (-124, 1.110), (-158, 1.118)], 2, 6)):
            patch(p, on, q, cell, sd)
        patch(p, lambda x, y: on(x, y, 1.0), [(-19, 0.862), (-3, 0.862), (-9, 0.985), (-21, 0.985)], 0, 7, lift=0.0018); patch(p, lambda x, y: on(x, y, 1.0), [(-22, 0.735), (-6, 0.730), (-4, 0.850), (-19, 0.852)], 1, 8, lift=0.0018)
        for q0, q1, s in (((26, 1.075), (26, 1.000), 1), ((26, 1.000), (47, 1.012), 2), ((-86, 0.875), (-60, 0.868), 3), ((92, 0.868), (112, 0.860), 4)):
            k = np.linspace(0, 1, 12); x, y, w = on(q0[0] + (q1[0] - q0[0]) * k, q0[1] + (q1[1] - q0[1]) * k); d = np.gradient(x, axis=0); stitches(p, x, y, w, np.cross(y, d), 0.0085, 0.013, 40 + s)
        x, y, w = on(np.linspace(-180, 180, 120, endpoint=False), np.full(120, ZT - 0.004)); p.ribbon(x + y * 0.0005, y, w, 0.017, 0.0040, "b_strip", "bcord", seg=6, closed=True, flat=True, tag="waistband")
    CLOTHS.append((pc, c, trim)); return pc


# ================================================================ CHEST
NY = float(np.mean(body.V[np.abs(body.V[:, 2] - 1.62) < 0.01, 1]))
_zs = np.arange(1.04, 1.521, 0.01); _T, _Z = np.meshgrid(TH, _zs); _R = torso_shell(1.04, 1.52)(_T, _Z); _R = np.maximum(gaussian_filter(_R, (1.6, 1.8), mode=("nearest", "wrap")), _R - 0.0025); _i = int(np.argmin(abs(_zs - 1.44))); _sl = np.interp(np.abs(TH), [0, 60, 90, 140, 180], [0.20, 0.17, 0.11, 0.13, 0.15])
for _q in range(_i, 0, -1):
    _R[_q - 1] = np.maximum(_R[_q - 1], _R[_q] - _sl * 0.01) if _zs[_q - 1] > 1.20 else _R[_q - 1]          # loose cloth falls from the bust and the shoulder blades to the belt
looseR = ring_interp(gaussian_filter1d(_R, 1.2, axis=1, mode="wrap"), _zs, TH)
XD = PchipInterpolator([1.04, 1.19, 1.30, 1.385, 1.45, 1.54], [-0.120, -0.088, -0.036, 0.012, 0.040, 0.066]); XR = PchipInterpolator([1.04, 1.34, 1.385, 1.45, 1.54], [0.30, 0.12, 0.014, -0.034, -0.066])


def tunic(V, N):
    th, z, x = angle_of(V), V[:, 2], np.abs(V[:, 0]); a = np.radians(th); k = sstep(1.505, 1.44, z) * sstep(0.180, 0.145, x); b = sstep(1.196, 1.240, z)
    f = pipe(17 * a + 1.0 * np.sin(3 * a + 5 * z) + 0.8 * np.sin(5 * a), 0.12); bl = np.exp(-((z - 1.243) / 0.026) ** 2) * (0.011 + 0.0085 * f) + 0.0052 * f * sstep(1.42, 1.27, z) * b + 0.0022 * np.sin(4 * a + 26 * z + 2 * np.sin(2 * a)) * b
    r = (looseR(th, np.clip(z, 1.04, 1.52)) + 0.0080 + bl) * b + (hipR(th, np.clip(z, 0.9, 1.255)) + 0.0070 + 0.0012 * f) * (1 - b); return (V + N * (0.0078 + 0.0015 * np.sin(30 * z + 5 * a))[:, None]) * (1 - k)[:, None] + pol(th, z, r) * k[:, None]


def chest():
    pc = Piece(name("chest")); pc.trim = "bcord"; B0 = body.V
    m = (B0[:, 2] > 1.02) & (B0[:, 2] < 1.67) & (np.abs(B0[:, 0]) < 0.235) & (body.mask(["Head"]) < 0.5) & ~((B0[:, 2] < 1.25) & (body.arm_w > 0.5)); T = body.T[m[body.T].all(1)]; used = np.unique(T); ix = np.full(len(B0), -1); ix[used] = np.arange(len(used))
    bm = _bm(B0[used], ix[T]); shapes.bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); base = np.array([v.co for v in bm.verts]); _smooth(bm, 7); V, N, F = _out(bm); bm.free(); W = body.weights(base); V = tunic(V, N)
    for _ in range(2):
        d, n, _q = B.signed(body.bvh, V); V = V + n * np.clip(0.0064 - d, 0, 0.02)[:, None]
    bm = _bm(V, F); _smooth(bm, 1); V, N, F = _out(bm); bm.free(); A = np.concatenate([V, torso_uv(V) * 0, base[:, [0, 2]], N, W], 1); x, y, z = V.T; front = y < cy(z) - 0.02
    rho = np.hypot(base[:, 0], base[:, 1] - NY); an = np.degrees(np.arctan2(np.abs(base[:, 0]), -(base[:, 1] - NY))); smax = lambda a, b: 0.5 * (a + b + np.sqrt((a - b) ** 2 + 0.016 ** 2)) - 0.004
    neck = lambda grow: smax(rho - np.interp(an, [0, 45, 90, 135, 180], [0.086, 0.086, 0.087, 0.084, 0.082]) - grow, np.interp(an, [0, 60, 100, 180], [1.522, 1.535, 1.578, 1.592]) - grow - base[:, 2])
    hem = z - 1.062 - jag(51, 11, 0.026, 0.008)((angle_of(V) % 360) / 360); body_ = np.min([hem, 0.192 - np.abs(base[:, 0])], 0); LAYERS.append((V.copy(), F, W))
    def lay(A, F, tag):
        add_round(pc, A[:, :3], F, "bsack", A[:, 10:], torso_uv, 1.0, tag)
    nick = 0.0018 * np.sin(z * 160) + 0.0012 * np.sin(z * 370)
    A1, F1, E1 = cut(A, F, np.min([body_, neck(0.004), np.where(front, np.maximum(x - XD(z), XR(z) - x) + nick, 1.0)], 0)); lay(A1, F1, "tunic"); fray(pc, A1, [e for e in E1 if A1[e[0], 2] < 1.12 or (A1[e[0], 1] < -0.09 and A1[e[0], 2] < 1.50 and abs(A1[e[0], 0]) < 0.10)], 0.0065, 0.0036, 52); threads(pc, A1, [e for e in E1 if A1[e[0], 2] < 1.12], 5, 0.015, 0.03, 53)
    # the crossing front: a second thickness of cloth along the edge that runs from her left shoulder to her right hip
    e = x - XD(z); A2, F2, E2 = cut(shift(A, np.interp(e, [0, 0.030, 0.062], [0.0066, 0.0052, -0.0012])), F, np.min([np.where(front, e + nick, -1.0), 0.060 - e, z - 1.12, neck(0.006)], 0)); lay(A2, F2, "crossing"); E2 = [q for q in E2 if A2[q[0], 0] - XD(A2[q[0], 2]) < 0.012]; fray(pc, A2, E2, 0.0055, 0.0034, 54)
    # behind the opening: a collar piece with a short slit, laced
    slit = lambda z_: 0.0165 * np.clip((z_ - 1.440) / 0.075, 0, 1.15) ** 0.8; w = np.where(front, np.min([XD(z) + 0.030 - x, x - XR(z) + 0.030, z - 1.335, 0.112 - np.abs(x)], 0), -1.0); A3, F3, E3 = cut(shift(A, -0.0034), F, np.min([w, neck(0.0), np.where(z > 1.440, np.abs(x) - slit(z), 1.0)], 0)); lay(A3, F3, "collar piece"); fray(pc, A3, [q for q in E3 if abs(A3[q[0], 0]) < 0.03 and A3[q[0], 2] > 1.43], 0.004, 0.0045, 55)
    bv = lambda A, F: (BVHTree.FromPolygons(A[:, :3].tolist(), [tuple(f) for f in F]), F, A[:, 10:])
    def face_on(S):
        b_, Fs, Ws = S
        def f(a, b):
            a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); P, n, w_ = np.zeros(a.shape + (3,)), np.zeros(a.shape + (3,)), np.zeros(a.shape + (NB,))
            for i in np.ndindex(a.shape):
                h = b_.ray_cast(Vector((a[i], -0.6, b[i])), Vector((0, 1, 0)))
                if h[0] is None:
                    q = b_.find_nearest(Vector((a[i], -0.2, b[i]))); h = q
                m_ = np.array(h[1]); P[i], n[i], w_[i] = h[0], m_ if m_[1] < 0 else -m_, Ws[list(Fs[h[2]])].mean(0)
            return P, n, w_
        return f
    f1, f3 = face_on(bv(np.vstack([A1, A2]), F1 + [[i + len(A1) for i in f] for f in F2])), face_on(bv(A3, F3))
    patch(pc, f1, [(-0.126, 1.290), (-0.070, 1.285), (-0.072, 1.375), (-0.128, 1.368)], 1, 61, lift=0.003); patch(pc, f1, [(0.066, 1.292), (0.124, 1.286), (0.132, 1.372), (0.072, 1.385)], 0, 62, lift=0.003)
    for X_, z0, z1, h in ((XD, 1.125, 1.508, 0.0008), (XR, 1.392, 1.508, 0.0004)):                 # folded edges, so that the crossing reads
        zz = np.linspace(z0, z1, 60); P, n, w_ = f1(X_(zz) + (0.0035 if X_ is XD else -0.0035), zz); P = np.column_stack([gaussian_filter1d(P[:, i], 2.0, mode="nearest") for i in range(3)]); pc.ribbon(P + n * h, unit(gaussian_filter1d(n, 2.0, axis=0)), w_, 0.0095, 0.0048, "b_strip", "bcord", seg=6, flat=True, tag="folded edge")
    zl = np.array([1.448, 1.462, 1.477, 1.492, 1.507])                  # lacing: crosses over the slit, thread ends at the top
    for s in (1, -1):
        q = np.column_stack([[s * (-1) ** i * (slit(z_) + 0.0075) for i, z_ in enumerate(zl)], zl]); K_, _n, wk = f3(q[:, 0], q[:, 1]); k = np.linspace(0, len(q) - 1, 6 * (len(q) - 1) + 1); fr_ = np.abs(np.sin(np.pi * k))[:, None]
        P, w_ = np.column_stack([np.interp(k, np.arange(len(q)), K_[:, i]) for i in range(3)]), np.column_stack([np.interp(k, np.arange(len(q)), wk[:, i]) for i in range(NB)]); P[:, 1] -= 0.0015 * fr_[:, 0]
        for i, x_ in enumerate(P):                                    # never under the skin between the edges
            h = body.ray(body.bvh, np.array([x_[0], -0.6, x_[2]]), np.array([0, 1.0, 0]), 1.0); P[i, 1] = min(x_[1], h[1] - 0.0015)
        pc.ribbon(P + np.array([0, -0.0022 - 0.0008 * s, 0]), np.array([0, -1.0, 0.1]), w_, 0.0034, 0.0030, "b_thread", "bcord", seg=5, tag="lacing")
        t = np.linspace(0, 1, 8)[:, None]; pc.ribbon(P[0] + [0, -0.003, 0] + DOWN * 0.045 * t + np.array([s * 0.010, -0.004, 0]) * t, np.array([0, -1.0, 0]), w_[0], 0.0030, 0.0028, "b_thread", "bcord", seg=5, tag="lacing", taper=[1, 1, 0.7])
    for s in (1, -1):
        sleeve(pc, s)
    return pc


def sleeve(pc, s):
    """wide short sleeve, torn at its end; the torn points hang along the arm"""
    nu, nv = (72, 34) if FAST else (110, 48); X, PH = np.meshgrid(np.linspace(0.168, 0.428, nv), np.arange(nu) / nu * 360 + 180, indexing="ij"); a = np.radians(PH); under = 0.5 - 0.5 * np.cos(a)
    e = np.interp(X, [0.168, 0.195, 0.24, 0.32, 0.43], [0.0040, 0.0105, 0.0150, 0.0205, 0.0270]) * (1 - 0.50 * under * sstep(0.31, 0.20, X)) + 0.013 * under * sstep(0.27, 0.43, X); f = np.sin(4 * a + 9 * X + s) * 0.55 + 0.45 * np.sin(7 * a - 14 * X + 2 * s) + 0.35 * np.sin(44 * X + 2 * np.sin(a + s))
    P = arm_tools(s)[2](X, PH % 360, e + 0.0042 * sstep(0.19, 0.30, X) * f * (1 - 0.4 * under)); W = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(nv, nu, NB), 4, wrap=True); underlayer(P, W, True)
    k = 2; Q, Wq = refine(P, k, k, True), refine(W, k, k, True); m, n = Q.shape[:2]; x, u = np.meshgrid(np.linspace(0.168, 0.428, m), np.arange(n) / (n - 1), indexing="ij"); A, F = table(Q, np.dstack([u * 0.30 + (0.1 if s > 0 else 0.55), 0.5 + np.clip(0.465 - x, 0.002, 0.49)]), np.dstack([u, x]), Wq)
    hem = 0.418 - 0.010 * np.cos(4 * np.pi * A[:, 5]) - jag(70 + s, 7, 0.046, 0.010)(A[:, 5]); A, F, E = cut(A, F, hem - A[:, 6]); emit(pc, A, F, "bhem", "sleeve"); fray(pc, A, E, 0.008, 0.0032, 72 + s, 0.0); threads(pc, A, E, 4, 0.018, 0.038, 74 + s, along=lambda p: np.array([s * 0.94, 0.0, -0.34]))
    c = Cloth("t", Q[:, :-1], None, "", Wq[:, :-1], wrap=True); nn = outward(c)                  # armhole seam
    q = np.arange(0, n - 1, 3); i = int(round((0.200 - 0.168) / 0.260 * (m - 1))); stitches(pc, Q[i, q], nn[i, q], Wq[i, q], Q[i + 3, q] - Q[i, q], 0.020, 0.012, 76)
    if s > 0:                                                         # small mend on her left sleeve, toward the front
        def on(ph, x_):
            fu = (np.asarray(ph) - 180) / 360 * (n - 1); fv = (np.asarray(x_) - 0.168) / 0.260 * (m - 1); return c.at(fv, fu), unit(c.at(fv, fu, nn)), c.at(fv, fu, Wq[:, :-1])
        patch(pc, on, [(395, 0.285), (440, 0.290), (436, 0.340), (398, 0.334)], 2, 78, n=8)


# ================================================================ BACK: cowl and torn shoulder cape
smooth360 = lambda f, s: (lambda v: (lambda t: np.interp(np.asarray(t, float) % 360, np.arange(361), np.append(v, v[0]))))(gaussian_filter1d(f(np.arange(360.0)), s, mode="wrap"))
CL = per([0, 30, 60, 90, 120, 150, 180], [0.232, 0.238, 0.250, 0.250, 0.236, 0.274, 0.345])


def back():
    pc = Piece(name("back")); pc.trim = "bcord"; c = short_cape("cape", length=CL, lift=0.0225, over=0.006, mat="bhem", neck=1.588, folds=11, fold=0.0060, flare=0.08, nv=40, nu=170); c.hidden = True; L = curve(CL, c.th[0])
    f = smooth360(per([0, 45, 95, 140, 180], [0.140, 0.120, 0.106, 0.168, 0.248]), 14); g = mantle_grid("cowl", length=f, neck=smooth360(per([0, 25, 70, 180], [1.556, 1.578, 1.606, 1.608]), 10), start=0.006, lift=0.027, arms=True, fold=0.0, flare=0.0, mat="bsack", nv=60, nu=190); nv, nu = g.P.shape[:2]
    u = np.linspace(1, 0, nv)[:, None]; t = np.radians(g.th); bk = sstep(0.2, -0.9, np.cos(t)); fr = sstep(0.1, 0.9, np.cos(t)); n = outward(g); TK = 0.021 + 0.017 * bk + 0.004 * fr
    body_ = TK * np.minimum(1, u / 0.14) ** 0.6 * sstep(1.0, 0.72, u) - 0.0075 * sstep(0.86, 1.0, u)
    ph = 2 * np.pi * (3.1 * u ** 0.85 + 0.60 * np.sin(t + 0.5) * fr + 0.10 * np.sin(3 * t + 1) + 0.06 * np.sin(5 * t)); ph2 = 2 * np.pi * (5.3 * u + 0.95 * np.sin(t - 0.4) * fr + 0.25 * np.sin(2 * t + 0.6) + 0.12 * np.sin(4 * t)); fold = 0.0085 * pipe(ph, 0.10) + 0.0032 * np.sin(ph2); h = body_ + fold * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.6 * (0.85 + 0.35 * bk)
    P = g.P + n * h[..., None]; q = P.reshape(-1, 3); up = np.exp(-(u / 0.11) ** 2) * (0.034 - 0.022 * fr); P[..., 2] += up; P += radial(g.th) * (np.exp(-(u / 0.16) ** 2) * (0.006 + 0.004 * np.sin(4 * t + 1)))[..., None]; P[..., 2] += 0.0035 * np.sin(7 * t + 1.3 * np.sin(2 * t)) * np.exp(-(u / 0.08) ** 2)
    W = smooth_grid(drop_arms(body.weights(P.reshape(-1, 3)).reshape(nv, nu, NB)), 8, wrap=True); g.P, g.W = P, W; pc.cloth(g); o = unit((P[-1] - [0, NECK_Y, 0]) * [1, 1, 0]); r = [P[-1], P[-1] + UP * 0.002 - o * 0.004, P[-1] - UP * 0.010 - o * 0.006, P[-1] - UP * 0.030 - o * 0.002, P[-1] - UP * 0.055 + o * 0.008]; add_rings(pc, np.stack(r), "bsack", np.stack([W[-1]] * 5), "cowl_in")
    nn = outward(g); i = [int(round((1 - x) * (nv - 1))) for x in np.linspace(0.12, 0.92, 24)]; j = int(np.argmin(np.abs(g.th[0] - 180))); stitches(pc, P[i, j], nn[i, j], W[i, j], P[i, (j + 2) % nu] - P[i, j], 0.012, 0.011, 81)
    E = [(k, (k + 1) % nu, UP - o[k] * 0.3) for k in range(nu)]; fray(pc, np.concatenate([P[-1], np.zeros((nu, 4)), nn[-1], W[-1]], 1), E, 0.0050, 0.007, 82, 0.0)

    def trim(p):
        k = 3; Q, Wq = refine(c.P, k, k, True), refine(c.W, k, k, True); a, b = Q.shape[:2]; v, tu = np.meshgrid(np.linspace(0, 1, a), np.arange(b) / (b - 1), indexing="ij"); th = tu * 360; Lq = curve(CL, th[0]); d = v * Lq[None]
        A, F = table(Q, np.dstack([tu, 0.5 + np.clip(0.055 + d, 0.002, 0.49)]), np.dstack([th, d]), Wq); T, D = A[:, 5], A[:, 6]; rag = jag(91, 13, 0.056, 0.011)(T / 360) * np.interp(np.abs(wrap(T)), [0, 160, 178], [1, 1, 0.35])
        hole = np.min([np.hypot(wrap(T - q) * 0.0036, D - h) - s * (1 + 0.38 * np.sin(4 * np.arctan2(D - h, wrap(T - q) * 0.0036) + q) + 0.2 * np.sin(9 * np.arctan2(D - h, wrap(T - q) * 0.0036))) for q, h, s in ((136, 0.078, 0.0095), (221, 0.092, 0.0115), (214, 0.070, 0.0055), (52, 0.085, 0.0065))], 0)
        top = f(T) - 0.055 - 0.060 * np.abs(np.sin(np.radians(T))) - (curve(CL, T) - D)                        # what lies under the cowl is left out
        A, F, E = cut(A, F, np.min([D - rag, hole, -top], 0)); emit(p, A, F, "bhem", "cape"); E = [e for e in E if CL(A[e[0], 5]) - A[e[0], 6] > f(A[e[0], 5]) - 0.012]; fray(p, A, E, 0.0085, 0.0030, 92); threads(p, A, [e for e in E if A[e[0], 6] < 0.045], 10, 0.020, 0.045, 93)
    CLOTHS.append((pc, c, trim)); return pc


# ================================================================ WAIST: ropes, bowl, sack
def along(th, z, off, n=None, taut=3.0):
    """rope path over the skirt's surface through (angle, height) points: P, outward, weights"""
    th, z = np.asarray(th, float), np.asarray(z, float); s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(th) * 0.0028, np.diff(z)))]); m = n or max(10, int(s[-1] / (0.011 if FAST else 0.007))); x = np.linspace(0, s[-1], m); t, zz = PchipInterpolator(s, th)(x), PchipInterpolator(s, z)(x)
    r = np.max([outer(t, zz + d) for d in (-0.008, 0, 0.008)], 0); r = np.maximum(gaussian_filter1d(r, taut, mode="nearest"), r); r = gaussian_filter1d(r, 1.2, mode="nearest") + off; return pol(t, zz, r), radial(t), sW(t, zz)


def level(z, off, wob, seed):
    n = 110 if FAST else 190; t = np.arange(n) / n * 360 - 180; a = np.radians(t); zz = z + wob * np.sin(2 * a + seed) + 0.5 * wob * np.sin(3 * a + 2 * seed); r = np.max([hipR(t, zz + d) for d in (-0.010, 0, 0.010)], 0); r = np.maximum(gaussian_filter1d(r, 3, mode="wrap"), r); r = gaussian_filter1d(r, 1.5, mode="wrap") + off; return pol(t, zz, r), radial(t), hipW(t, zz)


def knot(pc, p, o, W, s=0.0068, r=0.0054):
    a = np.arange(36) / 36 * 2 * np.pi; o = unit(o); x = unit(np.cross(UP, o)); y = np.cross(o, x); q = p + x * ((np.sin(a) + 2 * np.sin(2 * a)) * s * 0.62)[:, None] + y * ((np.cos(a) - 2 * np.cos(2 * a)) * s * 0.55)[:, None] - o * (np.sin(3 * a) * r * 0.9)[:, None]; rope(pc, q, o, W, r, True, tag="knot")


def end(pc, P, o, W, r, seed, length=0.036):
    """frayed end of a rope: a whipping and spread threads"""
    q = np.random.default_rng(seed); d = unit(P[-1] - P[-3]); w = W[-1] if np.ndim(W) == 2 else W; o = unit(o[-1] if np.ndim(o) == 2 else o); s = np.cross(d, o); pc.torus(P[-1] - d * 0.002, d, r * 1.05, r * 0.55, w, seg=10, ring=5, row="b_rope", tag="whipping")
    for a in np.arange(9) / 9 * 2 * np.pi:
        e = s * np.cos(a) + o * np.sin(a); l = length * q.uniform(0.7, 1.15); t = np.linspace(0, 1, 5)[:, None]; pc.ribbon(P[-1] + e * r * 0.5 + d * l * t + e * (r * 1.3 * np.sin(t * 1.5)) + s * q.normal(0, 0.003) * t, e, w, 0.0034, 0.0030, "b_pale", "bcord", seg=4, tag="rope_end", taper=[1, 1, 0.9, 0.5])


def settle(P, o, gap):
    """how far a thing must move along o to clear the skirt by gap"""
    s = 0.0; Q = np.asarray(P, float).reshape(-1, 3)
    for _ in range(30):
        X = Q + o * s; m = (outer(angle_of(X), np.clip(X[:, 2], 0.64, 1.2)) + gap - np.hypot(X[:, 0], X[:, 1] - cy(X[:, 2]))).max(); s += m
        if abs(m) < 2e-4:
            break
    return o * s


def bowl(pc, th=-68.0, z=0.985):
    o = radial(np.array([th]))[0]; ax = unit(0.80 * o + 0.42 * radial(np.array([-12.0]))[0] + UP * 0.22); s = unit(np.cross(UP, ax)); v = np.cross(ax, s); n = 60 if FAST else 90; a = np.arange(n) / n * 2 * np.pi; R = 0.081
    prof = np.array([(0.0, 0.004), (0.0, 0.026), (0.003, 0.034), (0.013, 0.054), (0.030, 0.0705), (0.050, 0.079), (0.066, R), (0.0705, R - 0.002), (0.0715, R - 0.0055), (0.069, R - 0.009), (0.050, 0.0690), (0.030, 0.0595), (0.018, 0.045), (0.012, 0.026), (0.010, 0.003)])
    nick = np.zeros(n)
    for k, d, w in ((2.55, 0.017, 0.05), (0.75, 0.010, 0.045), (4.9, 0.007, 0.05)):
        nick += d * np.exp(-(((a - k + np.pi) % (2 * np.pi) - np.pi) / w) ** 2)
    rim = np.interp(np.arange(len(prof)), [3, 6, 9, 11], [0, 1, 1, 0]); D = prof[:, :1] - rim[:, None] * nick[None] + rim[:, None] * 0.0016 * np.sin(3 * a + 1)[None]; r = prof[:, 1:] * (1 + 0.012 * np.sin(2 * a + 0.5) + 0.006 * np.sin(5 * a))[None]
    p = pol(np.array([th]), np.array([z]), np.array([0.20]))[0]; P = p + ax * D[..., None] + s * (r * np.cos(a))[..., None] + v * (r * np.sin(a))[..., None]; mv = settle(P, o, 0.0025); P = P + mv; W = hip_point(th, z, 0.03, 0.30)[2]; UV = np.dstack([r * np.cos(a), r * np.sin(a) + 0.10 + 0.4 * D]) * tile("wood"); pc.cloth(Cloth("bowl", P, np.concatenate([UV, UV[:, :1]], 1), "wood", np.broadcast_to(W, P.shape[:2] + (NB,)).copy(), wrap=True)); c = P[4:8].reshape(-1, 3).mean(0)
    for k, rows in ((2.55, (4, 5, 6)), (0.75, (5, 6)), (4.9, (4, 5, 6)), (2.62, (9, 10, 11, 12)), (0.70, (9, 10, 11)), (4.86, (9, 10, 11)), (5.7, (9, 10))):          # cracks running from the notches
        j = [int(round((k + 0.05 * np.sin(2.0 * i)) / (2 * np.pi) * n)) % n for i in range(len(rows))]; q = P[list(rows), j]; ou = unit(q - (c + ax * (0.02 if rows[0] < 8 else 0.09))) * (1 if rows[0] < 8 else -1); ou = -ou if rows[0] >= 8 and ((c + ax * 0.08 - q) * ou).sum() < 0 else ou; pc.ribbon(q + ou * 0.0003, ou, W, 0.0028, 0.0012, "b_crack", "bcord", seg=4, tag="crack", taper=[0.4, 1, 0.8, 0.3])
    top = int(np.argmin(np.linalg.norm(P[7] - (P[7].mean(0) + unit(UP * 1.0 - 0.15 * s * np.sign(s @ [1, 0, 0])) * R), axis=1))); return P[7, top], P[9, top], ax, W


def sack(pc, th=73.0, z=1.052):
    o = radial(np.array([th]))[0]; s = np.cross(UP, o); n = 44 if FAST else 64; a = np.arange(n) / n * 2 * np.pi; H = 0.212
    d = np.array([0, 0.012, 0.035, 0.070, 0.110, 0.150, 0.180, 0.200, 0.210, 0.213, 0.213]) ; w = np.array([0.0165, 0.021, 0.036, 0.0525, 0.066, 0.0745, 0.0765, 0.072, 0.058, 0.032, 0.002]); q = np.concatenate([[0], np.cumsum(np.hypot(np.diff(d), np.diff(w)))]); x = np.linspace(0, q[-1], 26 if FAST else 38); d, w = PchipInterpolator(q, d)(x), PchipInterpolator(q, w)(x)
    h = d / H; e = np.interp(h, [0, 0.4, 0.85, 1], [1.0, 0.95, 0.72, 0.72])[:, None]; sq = lambda y: np.sign(y) * np.abs(y) ** e; g = 1 + np.interp(h, [0, 0.12, 0.45, 0.8, 1], [0.16, 0.13, 0.055, 0.02, 0.02])[:, None] * np.sin(9 * a + 1 + 1.5 * h[:, None]) + 0.03 * np.sin(3 * a + 5 * h[:, None]); dp = np.interp(h, [0, 0.3, 0.75, 1], [1.0, 0.70, 0.60, 0.58])[:, None]
    c = pol(np.array([th]), np.array([z]), np.array([0.2]))[0]; P = c + DOWN * d[:, None, None] + s * (sq(np.cos(a)[None]) * w[:, None] * g + 0.006 * np.sin(h * 2.5)[:, None])[..., None] + o * (sq(np.sin(a)[None]) * w[:, None] * g * dp)[..., None]; P[..., 2] += (0.010 * np.cos(a - 0.4) * sstep(0.6, 1, h)[:, None])
    dr = np.array([0, 0.010, 0.026, 0.043, 0.050, 0.046, 0.030, 0.012]); wr = np.array([0.0165, 0.021, 0.029, 0.037, 0.0375, 0.032, 0.020, 0.011]); k = np.interp(np.arange(8), [0, 3, 4, 7], [0.10, 0.24, 0.24, 0.10])[:, None]; R = c + UP * (dr[:, None] + 0.006 * np.sin(5 * a + 1) * sstep(0.02, 0.045, dr)[:, None])[..., None] + s * (np.cos(a) * wr[:, None] * (1 + k * np.sin(7 * a)))[..., None] + o * (np.sin(a) * wr[:, None] * (1 + k * np.sin(7 * a)) * 0.85)[..., None]
    sl = float(outer(th, 0.87) - outer(th, 1.05)) / 0.18; ang = np.arctan(sl) * 0.95; k0 = c.copy()
    lean = lambda X: k0 + ((X - k0) @ s)[..., None] * s + ((X - k0) @ o)[..., None] * (o * np.cos(ang) + UP * np.sin(ang)) + ((X - k0) @ UP)[..., None] * (UP * np.cos(ang) - o * np.sin(ang))
    P, R = lean(P), lean(R); mv = settle(np.concatenate([P, R]), o, 0.002); P, R, c = P + mv, R + mv, c + mv; W = hip_point(th, z - 0.08, 0.03, 0.55)[2]; add_rings(pc, P, "linen", W, "sack"); add_rings(pc, R, "linen", W, "sack_ruffle"); cc = c + (DOWN * np.cos(ang) + o * np.sin(ang)) * d[:, None]
    for j in (int(n * 0.06), int(n * 0.44)):                          # side seams
        pp = P[3:, j]; ou = unit(pp - cc[3:]); pc.ribbon(pp[:-3], ou[:-3], W, 0.0050, 0.0030, "b_pale", "bcord", seg=5, tag="sack_seam")
    for i, dz in enumerate((0.004, -0.005)):
        rope(pc, c + UP * dz + s * (np.cos(a[::2]) * 0.0215)[:, None] + o * (np.sin(a[::2]) * 0.0215)[:, None] + UP * (0.002 * np.sin(a[::2] + i))[:, None], unit(s * np.cos(a[::2])[:, None] + o * np.sin(a[::2])[:, None]), W, 0.0046, True, tag="tie")
    for k in (1, -1):
        t = np.linspace(0, 1, 8)[:, None]; q = c + o * 0.024 + s * (k * 0.006 + k * 0.034 * t) + DOWN * 0.040 * t ** 1.7 + o * 0.012 * np.sin(t * 2.2); rope(pc, q, o, W, 0.0040, tag="tie_end", seg=6); end(pc, q, o, W, 0.0036, 5 + k, 0.016)
    return c, o, W


def waist():
    pc = Piece(name("waist")); pc.trim = "bcord"
    for z, off, w, sd in ((1.1905, 0.0185, 0.0010, 1.0), (1.1795, 0.0195, 0.0012, 2.2), (1.1680, 0.0190, 0.0014, 3.9)):
        P, o, W = level(z, off, w, sd); rope(pc, P, o, W, closed=True)
    c, so, sw = sack(pc); st = angle_of(c[None])[0]
    B = [along([-31, -2, 38, st - 6], [1.166, 1.131, 1.088, 1.056], 0.0056), along([st + 6, 112, 180, 232, 262], [1.054, 1.066, 1.108, 1.150, 1.168], 0.0056)]                          # the slanted rope that carries the sack: front and back part
    for i, (P, o, W) in enumerate(B):
        e = -1 if i == 0 else 0; k = np.linspace(0, 1, len(P)); k = (k if i == 0 else 1 - k)[:, None] ** 6; P = P * (1 - k) + (c + (P[e] - c) * 0.25) * k; W = W * (1 - k) + sw * k; rope(pc, P, o, W)
    rp, ri, ax, bw = bowl(pc); P, o, W = along([25, -2, -32, -57], [1.163, 1.135, 1.100, 1.078], 0.0150, taut=4.0); k = np.linspace(0, 1, len(P))[:, None] ** 4; P2 = P * (1 - k) + (rp + UP * 0.012) * k; rope(pc, P2, o, W * (1 - k) + bw * k)
    for th, d in ((-45, 0.004), (-52, -0.004)):                        # two strands from the belt to the bowl's rim
        a, o1, w1 = [x[0] for x in along([th, th + 1], [1.172, 1.172], 0.0165, n=2)]; t = np.linspace(0, 1, 12)[:, None]; q = a * (1 - t) + (rp + UP * 0.004) * t; r = np.hypot(q[:, 0], q[:, 1] - cy(q[:, 2])); need = outer(angle_of(q), q[:, 2]) + 0.006; q += radial(angle_of(q)) * np.clip(need - r, 0, None)[:, None]; rope(pc, q + UP * 0, o1, w1 * (1 - t) + bw * t, 0.0050)
    l = rp - ri; m = 0.5 * (rp + ri); y = unit(l); x = UP; a = np.arange(20) / 20 * 2 * np.pi; rope(pc, m + UP * 0.006 + y * (np.cos(a) * (0.011 + np.linalg.norm(l) / 2))[:, None] + x * (np.sin(a) * 0.016)[:, None], np.cross(x, y), bw, 0.0046, True, tag="bowl_loop"); knot(pc, rp + UP * 0.016 + ax * 0.002, ax, bw, 0.0058, 0.0046)
    kp, ko, kw = [x[0] for x in along([24, 25], [1.170, 1.170], 0.0240, n=2)]; knot(pc, kp, ko, kw)
    for th, z1, r, sd, z0, w in ((20.5, 0.925, 0.0050, 1, 1.164, 0.8), (28.0, 0.868, 0.0056, 2, 1.164, -0.6), (-15.0, 0.935, 0.0042, 3, 1.160, 1.2)):                                       # hanging ends
        zz = np.linspace(z0, z1, 9); P, o, W = along(th + w * 1.6 * np.sin((zz - z0) * 22), zz, r + 0.0105, taut=5.0); rr = np.hypot(P[:, 0], P[:, 1] - cy(P[:, 2])); P += radial(angle_of(P)) * (np.maximum.accumulate(rr) - rr)[:, None] * 0.6; W = np.broadcast_to(W[-1], W.shape) * np.linspace(0, 1, len(W))[:, None] + W * np.linspace(1, 0, len(W))[:, None]; rope(pc, P, o, W, r, seg=7, tag="rope_hang"); end(pc, P, o, W, r, sd)
    kp, ko, kw = [x[0] for x in along([-15, -14], [1.166, 1.166], 0.0215, n=2)]; knot(pc, kp, ko, kw, 0.0046, 0.0042)
    return pc


# ================================================================ FEET
def band_ring(sg, c, nrm, m=56, reach=0.14):
    """taut ring round foot or ankle in the plane through c with normal nrm: points, outward, weights"""
    nrm = unit(np.asarray(nrm, float)); x = unit(np.cross(nrm, [0.13, 0.21, 1.0] if abs(nrm[2]) < 0.8 else [1.0, 0.1, 0])); y = np.cross(nrm, x); q = []
    for a in np.arange(72) / 72 * 2 * np.pi:
        d = x * np.cos(a) + y * np.sin(a); h = body.ray(body.leg[sg], c + d * reach, -d, reach)
        if h is not None:
            q.append(((h - c) @ x, (h - c) @ y))
    q = np.array(q); q = q[ConvexHull(q).vertices]; q = np.vstack([q, q[:1]]); q = resample(np.column_stack([q, 0 * q[:, 0]]), m + 1)[0][:-1, :2]; q = np.column_stack([gaussian_filter1d(q[:, i], 1.0, mode="wrap") for i in (0, 1)]); tn = np.roll(q, -1, 0) - np.roll(q, 1, 0); o2 = unit(np.column_stack([tn[:, 1], -tn[:, 0]])); o2 = o2 if ((q - q.mean(0)) * o2).sum() > 0 else -o2
    P = c + x * q[:, :1] + y * q[:, 1:]; o = x * o2[:, :1] + y * o2[:, 1:]; k = np.array([np.array(body.leg[sg].find_nearest(Vector(p))[1]) for p in P]); k = unit(gaussian_filter1d(k, 2.0, axis=0, mode="wrap")); return P, unit(0.35 * o + k), body.weights(P)


def feet(sg):
    pc = Piece(name("feet", sg)); pc.trim = "bcord"; m = body.mask([SIDE[sg] + "Leg", SIDE[sg] + "Foot"]) > 0.5; v = body.V[m]
    # ankle cloth
    nu, nv = (56, 22) if FAST else (80, 32); PH = np.arange(nu) / nu * 360 + 180; zz = np.linspace(0.066, 0.214, nv); R = np.zeros((nv, nu)); C0 = []
    for i, z in enumerate(zz):
        q = v[np.abs(v[:, 2] - max(z, 0.115)) < 0.012]; c = (q.min(0) + q.max(0)) / 2; C0.append([c[0], c[1], z])
    C0 = np.array(C0); C0[:, :2] = gaussian_filter1d(C0[:, :2], 2, axis=0, mode="nearest"); a = np.radians(PH); D = np.stack([sg * np.sin(a), -np.cos(a), 0 * a], -1)
    for i, j in np.ndindex(nv, nu):
        h = body.ray(body.leg[sg], C0[i] + D[j] * 0.13, -D[j], 0.13); R[i, j] = np.nan if h is None else (h - C0[i]) @ D[j]
    R = np.where(np.isfinite(R), R, np.nanmedian(R)); R = np.maximum(gaussian_filter(R, (1.2, 1.6), mode=("nearest", "wrap")), R); Zg = zz[:, None]
    off = 0.0052 + 0.0022 * np.sin(2 * np.pi * Zg / 0.034 + 1.6 * np.sin(a + sg) + 2 * np.sin(2 * a)) + 0.0016 * np.sin(5 * a + 60 * Zg) + 0.013 * sstep(0.183, 0.214, Zg) * (1 + 0.4 * np.sin(3 * a + sg)) - 0.0022 * np.exp(-((Zg - 0.155) / 0.022) ** 2)
    P = C0[:, None] + D[None] * (R + np.maximum(off, 0.0035))[..., None]; W = smooth_grid(body.weights(P.reshape(-1, 3)).reshape(nv, nu, NB), 2, wrap=True); Q, Wq = refine(P, 2, 2, True), refine(W, 2, 2, True); b, n = Q.shape[:2]; z, t = np.meshgrid(np.linspace(0.066, 0.214, b), np.arange(n) / (n - 1), indexing="ij"); A, F = table(Q, np.dstack([t * 0.5, z * 2]), np.dstack([t, z]), Wq)
    f = wrap(A[:, 5] * 360 + 180); lo = np.interp(np.abs(f), [0, 40, 90, 140, 180], [0.106, 0.100, 0.084, 0.076, 0.082]) + jag(110 + sg, 6, 0.014, 0.005, 5)(A[:, 5]); hi = 0.211 - jag(113 + sg, 6, 0.014, 0.006, 5)(A[:, 5]) - 0.030 * np.exp(-(wrap(f + 28) / 11) ** 2)
    A, F, E = cut(A, F, np.minimum(A[:, 6] - lo, hi - A[:, 6])); emit(pc, A, F, "bsack", "ankle cloth"); fray(pc, A, E, 0.006, 0.0032, 115 + sg, 0.0); threads(pc, A, [e for e in E if A[e[0], 6] > 0.17], 3, 0.014, 0.026, 116)
    # strips wound round the foot; toes and heel stay bare
    y0 = np.array([-0.19, -0.05]); cx = lambda y: sg * np.interp(y, [-0.20, -0.12, -0.04], [0.184, 0.170, 0.157]); ztop = lambda y: np.interp(y, [-0.19, -0.12, -0.06], [0.018, 0.028, 0.045])
    for i, (y, yaw, pitch, w, lift) in enumerate(((-0.174, 7, -4, 0.026, 0.0020), (-0.158, -15, -6, 0.032, 0.0034), (-0.142, 18, -8, 0.033, 0.0026), (-0.124, -20, -14, 0.024, 0.0038), (-0.106, 20, -18, 0.026, 0.0030), (-0.088, -18, -26, 0.024, 0.0042), (-0.070, 13, -36, 0.026, 0.0036))):
        yw, pt = np.radians(yaw), np.radians(pitch); d = np.array([sg * 0.16, -0.987, 0]); d = np.array([d[0] * np.cos(yw) - d[1] * np.sin(yw), d[0] * np.sin(yw) + d[1] * np.cos(yw), 0]) * np.cos(pt) + UP * np.sin(-pt); q, o, w_ = band_ring(sg, np.array([cx(y), y, ztop(y)]), d)
        q = q + o * lift
        for _ in range(2):                                            # clear of the skin over its whole width, the sole too
            tn = unit(np.roll(q, -1, 0) - np.roll(q, 1, 0)); sd = np.cross(tn, unit(o - (o * tn).sum(1, keepdims=True) * tn)) * w * 0.46; need = np.max([0.0042 - B.signed(body.bvh, q + k * sd)[0] for k in (-1, 0, 1)], 0); need = np.maximum(gaussian_filter1d(need, 1.0, mode="wrap"), need); q = q + unit(o) * np.clip(need, 0, 0.007)[:, None]
        q[:, 2] = np.maximum(q[:, 2], -0.0085); pc.ribbon(q, o, w_, w, 0.0032, "b_strip", "bcord", seg=8, closed=True, flat=True, tag="strip")
        if i % 2 == 0:
            pc.ribbon(q + o * 0.0022, o, w_, 0.0040, 0.0036, "b_rope", "bcord", seg=6, closed=True, tag="foot cord")
    # cord round the ankle, its ends hanging
    for z, tx, ty, l in ((0.180, 6, 5, 0.0085), (0.171, -9, 2, 0.0090), (0.162, 5, -8, 0.0088), (0.153, -4, 9, 0.0092), (0.141, 11, -5, 0.0088), (0.122, -14, 10, 0.0095)):
        i = int(np.argmin(np.abs(zz - z))); q, o, w_ = band_ring(sg, np.array([C0[i, 0], C0[i, 1], z]), [np.sin(np.radians(tx)), np.sin(np.radians(ty)), 1.0]); rope(pc, q + o * l, o, w_, 0.0030, True, tag="ankle cord", seg=6)
    for y, z, s in ((-0.055, 0.160, 1), (-0.02, 0.172, 2)):
        h = body.ray(body.leg[sg], np.array([sg * 0.40, y, z]), np.array([-sg * 1.0, 0, 0]), 0.4)
        if h is not None:
            t = np.linspace(0, 1, 8)[:, None]; q = h + np.array([sg * 0.013, 0, 0]) + DOWN * (0.050 + 0.008 * s) * t + np.array([sg * 0.012, -0.006 * s, 0]) * np.sin(t * 2.4); w_ = body.weights(h[None])[0]; rope(pc, q, np.array([sg * 1.0, 0, 0]), w_, 0.0030, tag="cord end", seg=6); end(pc, q, np.array([sg * 1.0, 0, 0]), w_, 0.0028, 120 + s, 0.013)
    return pc


run(OUT, [("legs", legs), ("chest", chest), ("waist", waist), ("feet", feet), ("back", back)], ["bsack", "bhem", "bpatch", "bcord", "wood", "linen"])
