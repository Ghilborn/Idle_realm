"""The female mage_tier_1, a novice: worn blue linen robe in two slots (chest: crossed-over tunic with wide bell sleeves over linen; legs: long closed skirt with a front panel
bearing a column of woven signs, trousers under it), deep hood with a soft point behind, its cowl and two hanging bands (head), sash, plaited belt, spell book, vials, scroll
case and purses (waist), forearm and hand wraps (hands), strapped boots (feet). Its sheets come from mage_tier_1_tex.py.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/mage_tier_1.py -- [--fast] [--nosolve] [--only=chest,legs]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *
from shapes import _bm, _out, _smooth
from scipy.sparse import coo_matrix
from scipy.spatial import ConvexHull

O_ = "mage_tier_1"
TILE.update(blue=0.6, wrapc=0.25, handc=0.25, trous=0.25, sashc=0.25, canvas=0.25, sackc=0.25, bootl=0.5, cork=0.1, g_green=0.1, g_wine=0.1, g_clear=0.1, robe=1.0, panel=1.0, fray=0.25)
for i, n in enumerate(("r_marks", "r_zig", "r_wave", "r_plain")):
    ROW[n] = (i / 4 + 0.004, (i + 1) / 4 - 0.004, 0.125)
ROW["r_hem"] = (0.004, 0.996, 0.125)
wrap180 = lambda t: ((np.asarray(t, float) + 180) % 360) - 180


# ================================================================ helpers
def clip(V, F, g):
    """cut polygons along g(V) = 0 and keep the side where g > 0: clean edges of any shape"""
    s = g(V); nv = [tuple(v) for v in V]; cut, out = {}, []

    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in cut:
            t = s[k[0]] / (s[k[0]] - s[k[1]]); cut[k] = len(nv); nv.append(tuple(V[k[0]] + (V[k[1]] - V[k[0]]) * t))
        return cut[k]
    for f in F:
        p = []
        for a, b in zip(f, list(f[1:]) + [f[0]]):
            if s[a] > 0:
                p.append(a)
            if (s[a] > 0) != (s[b] > 0):
                p.append(mid(a, b))
        if len(p) > 2:
            out.append(p)
    V = np.array(nv); u = np.unique(np.concatenate(out)); ix = np.full(len(V), -1); ix[u] = np.arange(len(u)); return V[u], [[int(ix[i]) for i in f] for f in out]


def relax(V, F, n, fixed=None):
    a = np.array([(x, y) for f in F for x, y in zip(f, list(f[1:]) + [f[0]])]); a = np.vstack([a, a[:, ::-1]]); A = coo_matrix((np.ones(len(a)), (a[:, 0], a[:, 1])), shape=(len(V),) * 2).tocsr(); A.data[:] = 1; d = np.asarray(A.sum(1)); k = np.ones((len(V), 1)) if fixed is None else 1 - fixed[:, None]
    for _ in range(n):
        V = V + 0.5 * k * (A @ V / d - V)
    return V


def layer(pc, mat, keep, clips, lift, smooth, shape=None, uv=None, period=1.0, tag="layer", under=False):
    """cloth made from the skin, cut along free curves; shape(V, N) -> new points; it never comes closer than 0.7 lift to the skin"""
    m = keep(body.V); T = body.T[m[body.T].any(1)]; used = np.unique(T); ix = np.full(len(body.V), -1); ix[used] = np.arange(len(used)); bm = _bm(body.V[used], ix[T]); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); V, _n, F = _out(bm); bm.free()
    for g in clips:
        V, F = clip(V, F, g)
    bm = _bm(V, F); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=4e-4); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); base = np.array([v.co for v in bm.verts]); _smooth(bm, smooth); V, N, F = _out(bm); bm.free(); W = body.weights(base)
    V = V + N * lift; V = V if shape is None else shape(V, N); d, n, _q = B.signed(body.bvh, V); V = relax(V + n * np.clip(0.9 * lift - d, 0, 0.03)[:, None], F, 2); d, n, _q = B.signed(body.bvh, V); V = V + n * np.clip(0.7 * lift - d, 0, 0.03)[:, None]
    if under:
        LAYERS.append((V.copy(), F, W))
    add_boxed(pc, V, F, mat, W, tag) if uv is None else add_round(pc, V, F, mat, W, uv, period, tag); return V, F, W


def surf(V, F, W):
    return BVHTree.FromPolygons(V.tolist(), [tuple(f) for f in F]), F, W


def grid_surf(c):
    a, b = c.P.shape[:2]; F = [(i * b + j, i * b + (j + 1) % b, (i + 1) * b + (j + 1) % b, (i + 1) * b + j) for i in range(a - 1) for j in range(b if c.wrap else b - 1)]; return surf(c.P.reshape(-1, 3), F, c.W.reshape(-1, NB))


def strip(pc, S, path, inward, width, lift, row, rows=7, step=0.012, tag="strip", closed=False):
    """embroidered band `width` wide lying on surface S along a path of points; inward(p) = the side of the path it lies on"""
    bv, F, W = S; n = max(8, int(np.linalg.norm(np.diff(path, axis=0), axis=1).sum() / step)); path = resample(path, n)[0]; path = np.column_stack([gaussian_filter1d(path[:, i], 1.5, mode="nearest") for i in range(3)]); t = unit(np.gradient(path, axis=0)); G, w = np.zeros((rows, n, 3)), np.zeros((rows, n, NB)); D = np.linspace(0, width, rows); N = np.zeros((rows, n, 3))
    for j in range(n):
        q, m, f, _d = bv.find_nearest(Vector(path[j])); m = np.array(m); c = np.array(body.bvh.find_nearest(q)[0]); m = m if (np.array(q) - c) @ m >= 0 else -m; b = unit(np.cross(m, t[j])); b = b if b @ inward(path[j]) > 0 else -b
        for i, d in enumerate(D):
            q, k, f, _d = bv.find_nearest(Vector(path[j] + b * d)); k = np.array(k); k = k if k @ m > 0 else -k; G[i, j] = q; N[i, j] = k; w[i, j] = W[list(F[f])].mean(0)
    N = unit(gaussian_filter(N, (1, 1.5, 0), mode="nearest")); h = np.full(rows, lift); h[[0, -1]] = 0.0004; P = gaussian_filter(G, (0, 1.0, 0), mode="nearest") + N * h[:, None, None]; v0, v1, ar = ROW[row]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[rows // 2], axis=0), axis=1))]) / (width / ar)
    pc.cloth(Cloth(tag, P, np.dstack([np.broadcast_to(L, (rows, n)), np.broadcast_to(np.linspace(v0, v1, rows)[:, None], (rows, n))]), "runes", smooth_grid(w, 2)))


def edge_cord(pc, V, F, W, which, width=0.005, mat="blue"):
    """a rolled hem along every open edge that which(mean of its points) picks"""
    for l in loops(F):
        c = V[l].mean(0)
        if len(l) > 8 and which(c):
            p = np.column_stack([gaussian_filter1d(V[l][:, i], 1.2, mode="wrap") for i in range(3)]); d, n, _q = B.signed(body.bvh, p); pc.ribbon(p, n, W[l], width, width * 0.65, "plain", mat=mat, seg=6, closed=True, tag="hem")


# ================================================================ technical helpers shared with alchemist.py and cleric.py: a skirt draped over the running legs
SIMB = ("Hips", "LeftUpLeg", "LeftLeg", "RightUpLeg", "RightLeg")


def slim_table(zs, ths, clear, flare, zmax=1.26):
    """radius table of a close skirt that falls plumb: per height the hull of hips and legs above it, clear(z) off the skin, plus flare(z)"""
    a = np.radians(ths); D = np.stack([np.sin(a), -np.cos(a)], -1); m = body.arm_w < 0.02; V = body.V[m]; phi = np.radians(np.arange(0, 360, 3.0)); E = np.stack([np.sin(phi), -np.cos(phi)], -1); H = np.full(len(phi), -9.0); out = np.zeros((len(zs), len(ths)))
    for i in np.argsort(-zs):
        s = V[np.abs(V[:, 2] - zs[i]) < 0.012, :2]
        if len(s) and zs[i] > 0.12:
            H = np.maximum(H, (s @ E.T).max(0))
        o = np.array([0, float(cy(zs[i]))]); h = H + clear(zs[i]) + flare(zs[i]) - E @ o; c = D @ E.T; out[i] = np.min(np.where(c > 0.02, h[None] / np.maximum(c, 0.02), 9.0), 1)
    out = np.maximum(gaussian_filter1d(gaussian_filter1d(out, 2.0, axis=1, mode="wrap"), 1.5, axis=0, mode="nearest"), 0.05); return out


def _wfun(W, zs, th):
    f = ring_interp(W, zs, th); return lambda t, z: (lambda q: q / q.sum(-1, keepdims=True))(np.maximum(f(t, np.clip(z, zs[0], zs[-1])), 0))


def drape_weights(R, W0, z0, z1, slack, clips={"Run_03": 1.0, "Running": 1.0, "Walking": 2.0}, nv=34, nu=72, margin=0.010, lam=0.2, free=(1.05, 0.98), iters=40, stiff=0.6, grav=0.0025, hard=300.0, its=1200, back=0.3, calm=0.0, cut=None, store=None):
    """R(th, z) radius, W0(th, z) start weights. Drapes a coarse skirt over the running legs (rest lengths of the cloth are slack(z) times the smooth ones round the body: the folds),
    cut(T, Z) -> True where the cloth to the next angle is slit open. Then finds for every point the leg and hip weights that come nearest to it in all frames. Returns W(th, z)"""
    th = (np.arange(nu) + 0.5) / nu * 360 - 180; zs = np.linspace(z0, z1, nv); Z, T = np.meshgrid(zs, th, indexing="ij"); P = pol(T, Z, R(T, Z)); w0 = W0(T, Z); n = nv * nu
    if store and os.path.exists(store):
        q = np.load(store)
        if q["P"].shape == P.shape and np.abs(q["P"] - P).max() < 1e-6:
            log("skirt weights from", store); return _wfun(q["W"].astype(float).reshape(nv, nu, NB), zs, th)
    lk = np.ones((nv, nu)) if cut is None else 1.0 - cut(T, Z)
    pin = sstep(free[1], free[0], zs)[:, None, None]
    ld = lambda X, k, ax: np.linalg.norm(np.roll(X, -k, 1) - X, axis=2) if ax else np.linalg.norm(X[k:] - X[:-k], axis=2)
    Lu, Lv = ld(P, 1, 1) * slack(zs)[:, None], ld(P, 1, 0); fr = []
    for c, st in clips.items():
        f = [M for _c, _f, M in body.frames({c: st})]; fr.append((c, f))
    body.rig.data.pose_position = "REST"; tg, Ms, ct, nm = [], [], [], []
    ax, aw, own = np.zeros((nv, nu, 3)), np.zeros((nv, nu, NB)), np.abs(P[..., 0]) > 0.035      # the axis of the leg each point hangs round: it may not slip through that leg
    for sg in (1, -1):
        leg = body.W[:, [body.bi[b] for b in (("LeftUpLeg", "LeftLeg", "LeftFoot") if sg > 0 else ("RightUpLeg", "RightLeg", "RightFoot"))]].sum(1) > 0.5
        for i, z in enumerate(zs):
            q = leg & (np.abs(body.V[:, 2] - min(max(z, 0.16), 0.92)) < 0.015); j = (P[i, :, 0] >= 0) == (sg > 0); ax[i, j] = body.V[q].mean(0); aw[i, j] = body.W[q].mean(0)
    own = own & (zs[:, None] < 0.95); calf = own & (np.abs(T) > 125) & (Z < 0.56) & (np.abs(P[..., 0] - ax[..., 0]) < 0.075)      # behind the shin: stays behind it when the heel comes up
    for c, fs in fr:
        X = None; prev = None; cyc = len(fs)
        bv = [body._bvh(B.lbs(body.V, body.W, M)[0], body.T) for M in fs]
        for k in range(cyc + cyc // 2):
            M = fs[k % cyc]; C = B.lbs(ax.reshape(-1, 3), aw.reshape(-1, NB), M)[0].reshape(P.shape); post = B.lbs((ax + [0, 0.1, 0]).reshape(-1, 3), aw.reshape(-1, NB), M)[0].reshape(P.shape) - C; post = post / np.linalg.norm(post, axis=2, keepdims=True); L = B.lbs(P.reshape(-1, 3), w0.reshape(-1, NB), M)[0].reshape(P.shape); X = L.copy() if X is None else X + 0.9 * (L - prev) + 0.1 * (L - X); prev = L
            for it in range(iters):
                X = X * (1 - pin) + L * pin; X[..., 2] -= grav * (1 - pin[..., 0])
                for _ in range(2):
                    e = np.roll(X, -1, 1) - X; d = np.linalg.norm(e, axis=2); g = (np.clip(d - Lu, 0, None) + 0.3 * np.clip(d - 0.55 * Lu, None, 0)) / np.maximum(d, 1e-6) * 0.5 * stiff * lk; e = e * g[..., None]; X = X + e - np.roll(e, 1, 1)
                    for i in range(nv - 2, -1, -1):                 # the cloth never gets longer: from the hips down, each row follows the one above it
                        if pin[i, 0, 0] < 1:
                            e = X[i] - X[i + 1]; q = np.linalg.norm(e, axis=1); X[i] = X[i + 1] + e * (np.clip(q, 0.93 * Lv[i], Lv[i]) / np.maximum(q, 1e-6))[:, None]
                    X = X * (1 - pin) + L * pin
                e = (np.roll(X, -1, 1) - X) * lk[..., None]; h = np.zeros_like(X); h[1:-1] = 0.5 * (X[2:] + X[:-2]) - X[1:-1]; X = X + 0.15 * (1 - pin) * 0.25 * (e - np.roll(e, 1, 1) + 2 * h)
                if it % 4 == 3 or it > iters - 3:
                    d, N, _ = B.signed(bv[k % cyc], X.reshape(-1, 3), 0.07); X = X + (N * np.clip(margin - d, 0, 0.03)[:, None]).reshape(P.shape) * (1 - 0.5 * pin)
                    X = X + post * (np.clip(0.055 + margin - ((X - C) * post).sum(2), 0, 0.05) * calf)[..., None]
                    for i, j in zip(*np.nonzero(own)):
                        e = X[i, j] - C[i, j]; q = np.linalg.norm(e); e = e / max(q, 1e-6); h = bv[k % cyc].ray_cast(Vector(C[i, j]), Vector(e), 0.25)
                        if h[0] is not None and q < h[3] + margin:
                            X[i, j] = C[i, j] + e * (h[3] + margin)
            if k >= cyc // 2:
                tg.append(X.copy()); Ms.append(M); d, N, _ = B.signed(bv[k % cyc], X.reshape(-1, 3), 0.07); n_ = Cloth("", X, None, "", wrap=True).normals(); n_ = n_ * np.sign((n_ * (X - X.mean(1, keepdims=True))).sum()); ct.append((d < margin + 0.012) & ((N * n_.reshape(-1, 3)).sum(1) > 0)); nm.append(n_.reshape(-1, 3))
        log("draped", c, cyc, "frames")
    bi = [body.bi[b] for b in SIMB]; F = len(tg); p = np.concatenate([P.reshape(-1, 3), np.ones((n, 1))], 1); A = np.stack([np.einsum("bij,nj->nbi", M[bi][:, :3], p) for M in Ms], 1)      # n, F, bones, 3
    G_ = np.array(tg).reshape(F, n, 3).transpose(1, 0, 2); w = w0.reshape(n, NB)[:, bi]; rest_w = 1 - w.sum(1); keep = pin.repeat(nu, 1).reshape(n, 1); w = w / np.maximum(w.sum(1, keepdims=True), 1e-9); wi = w.copy(); om = np.ones((n, F))
    def simplex(v):
        u = -np.sort(-v, 1); cs = np.cumsum(u, 1) - 1; k = np.arange(1, v.shape[1] + 1); r = (u - cs / k > 0).sum(1); t = cs[np.arange(len(v)), r - 1] / r; return np.maximum(v - t[:, None], 0)
    N_, ct = np.array(nm).transpose(1, 0, 2), np.array(ct).T; An = np.einsum("nfbi,nfi->nfb", A, N_); gn = (G_ * N_).sum(2); act = ct * 1.0; hk = 1 - (1 - back) * sstep(95, 130, np.abs(T)) * sstep(0.75, 0.60, Z); near = hk.reshape(n, 1) * gaussian_filter(ct.T.reshape(F, nv, nu).astype(float), (0, 1, 1), mode=("nearest", "nearest", "wrap")).reshape(F, n).T
    for outer in range(5):                                          # where the cloth lies on a leg the fitted skirt may stand off it but not sink into it
        AA = np.einsum("nfbi,nfci->nbc", A, A) / F + hard / F * np.einsum("nfb,nfc,nf->nbc", An, An, act * near); Ab = np.einsum("nfbi,nfi->nb", A, G_) / F + hard / F * np.einsum("nfb,nf,nf->nb", An, gn, act * near); Lc = np.linalg.eigvalsh(AA)[:, -1] + 8 * lam; y, t0 = w.copy(), 1.0
        for _ in range(its):
            nb = (lambda q: (lambda e: e - np.roll(e, 1, 1))((np.roll(q, -1, 1) - q) * lk[..., None]) + np.concatenate([q[1:], q[-1:]]) + np.concatenate([q[:1], q[:-1]]) - 2 * q)(y.reshape(nv, nu, -1)).reshape(n, -1)
            g = np.einsum("nbc,nc->nb", AA, y) - Ab - lam * nb; w1 = simplex(y - g / Lc[:, None]); w1 = wi * keep + w1 * (1 - keep); t1 = (1 + np.sqrt(1 + 4 * t0 * t0)) / 2; y = w1 + (t0 - 1) / t1 * (w1 - w); w, t0 = w1, t1
        X = np.einsum("nfbi,nb->nfi", A, w); sink = gn - (X * N_).sum(2); act = (sink > 0) * 1.0
        log(f"fit {outer}: rms {np.sqrt(((X - G_) ** 2).sum(2).mean()) * 100:.2f} cm, sunk > 1 cm {((sink > 0.01) & ct).sum()} of {ct.sum()}, deepest {(sink * ct).max() * 100:.1f} cm")
    W = np.zeros((n, NB)); W[:, bi] = w; W = w0.reshape(n, NB) * keep + W * (1 - keep)
    if calm:                                                        # an even hem: near it neighbours move almost alike
        q = W.reshape(nv, nu, NB); G2 = gaussian_filter1d(gaussian_filter1d(q, 1.5, axis=0, mode="nearest"), calm, axis=1, mode="nearest"); W = (q + (G2 - q) * sstep(0.50, 0.18, Z)[..., None]).reshape(n, NB)
    if store:
        np.savez_compressed(store, P=P, W=W.astype(np.float32))
    return _wfun(W.reshape(nv, nu, NB), zs, th)


def on_grid(c, x, z, back=False):
    """fractional grid coordinates (row, column) of the points of a closed grid round the body (columns from -180 degrees on) that lie at x and height z in front or behind"""
    nv, nu = c.P.shape[:2]; fv = np.zeros(x.shape); fu = np.zeros(x.shape); half = np.arange(nu // 4, 3 * nu // 4 + 1) if not back else np.arange(3 * nu // 4, nu + nu // 4 + 1)
    for i in range(x.shape[0]):
        v = np.interp(z[i, 0], c.P[:, :, 2].mean(1), np.arange(nv)); row = c.at(np.full(len(half), v), half % nu)[:, 0]; row = np.maximum.accumulate(row if not back else -row); fu[i] = np.interp(x[i] if not back else -x[i], row + np.arange(len(row)) * 1e-7, half); fv[i] = v
    return fv, fu


# ================================================================ shared surfaces: robe skirt and trunk
_zs = np.arange(0.12, 1.261, 0.02); _lin = lambda xs, ys: (lambda x: np.interp(x, xs, ys))
_plumb = ring_interp(slim_table(_zs, TH, _lin([0.1, 0.9, 1.1, 1.2], [0.017, 0.017, 0.0135, 0.010]), lambda z: 0.062 * float(np.clip((0.97 - z) / 0.77, 0, 1))), _zs, TH)


def robeR(th, z, folds=1.0):
    """the robe's skirt: close under the belt, falling plumb from the hips in broad soft folds, flatter in front where the panel hangs"""
    a = np.radians(th); up = sstep(1.07, 1.14, z); r = _plumb(th, np.clip(z, 0.12, 1.26)) * (1 - up) + (hipR(th, np.clip(z, 0.2, 1.255)) + 0.0070) * up
    amp = np.interp(z, [0.20, 0.55, 0.85, 1.02, 1.12, 1.21], [0.021, 0.0145, 0.0075, 0.0035, 0.0018, 0.0006]); f = pipe(12 * a + 0.9 * np.sin(2 * a + 1 + 2 * z) + 0.7 * np.sin(5 * a - 2 * z), 0.14); g = np.sin(5 * a + 1 + 1.1 * np.sin(2.2 * z))
    return r + 0.001 + 0.0045 * sstep(0.80, 0.93, z) * sstep(1.125, 1.09, z) + folds * (amp * (1 - 0.72 * FRONT(th)) * (1 + 0.72 * f + 0.38 * g) + 0.0012 * np.sin(44 * a + 2 * np.sin(3 * a)) * sstep(0.93, 1.03, z) * sstep(1.16, 1.12, z))


def _w0(th, z):
    """the start for the draping: each side follows its own leg, a strip in the middle shares them"""
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); s = np.sin(np.pi / 2 * np.clip(_plumb(th, np.clip(z, 0.12, 1.26)) * np.sin(np.radians(th)) / 0.10, -1, 1))[..., None]; return skirtW(th, z, 1) * (1 + s) / 2 + skirtW(th, z, -1) * (1 - s) / 2


HEM = 0.205
_SW = []


def robeW(th, z, own=0.0):
    """weights of the robe's skirt, fitted to a cloth draped over the moving legs"""
    if not _SW:
        _SW.append(drape_weights(lambda t, q: robeR(t, q, 0.0) + 0.5 * np.interp(q, [0.2, 0.55, 0.85, 1.02], [0.021, 0.0145, 0.0075, 0.0]), _w0, 0.185, 1.212, _lin([0.14, 0.6, 1.0, 1.1], [1.36, 1.26, 1.08, 1.0]), clips={"Run_03": 1.0, "Running": 1.0, "Walking": 2.0}, calm=1.5, store=f"{ART}/{O_}/source/skirt_weights.npz"))
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); return _SW[0](th, z)


def _trunk():
    """loose cloth on the trunk: hollows and the edges of the underwear bridged, taut from the bust to the belt"""
    zs = np.arange(1.10, 1.521, 0.01); Z, T = np.meshgrid(zs, TH, indexing="ij"); R = body.shell(body.torso, cy, TH, zs); R = np.where((zs < 1.255)[:, None], np.maximum(R, hipR(T, np.minimum(Z, 1.255))), R); an = np.radians(TH); H = R.copy()
    for i in range(len(zs)):                                        # across: the outline of each section, straight over the cleavage and the spine
        q = np.column_stack([R[i] * np.sin(an), R[i] * np.cos(an)]); h = np.append(ConvexHull(q).vertices, 0); h[-1] = h[0]; p = q[h]; A = np.unwrap(np.arctan2(p[:, 0], p[:, 1]))
        for a0, a1, p0, p1 in zip(A[:-1], A[1:], p[:-1], p[1:]):
            for j in range(len(an)):
                x = (an[j] - min(a0, a1)) % (2 * np.pi)
                if x <= abs(a1 - a0):
                    d = np.array([np.sin(an[j]), np.cos(an[j])]); e = p1 - p0; H[i, j] = max(H[i, j], (p0[0] * e[1] - p0[1] * e[0]) / (d[0] * e[1] - d[1] * e[0]))
    m = 0.85 * np.exp(-(TH / 50.0) ** 4) + 0.55 * sstep(110, 150, np.abs(TH)); H = R + (H - R) * m[None]; U = H.copy(); lo = int(np.argmin(abs(zs - 1.20))); hi = int(np.argmin(abs(zs - 1.47)))
    for j in range(len(TH)):                                        # downward: the taut line from chest to belt
        q = [(zs[i], H[i, j]) for i in range(lo, hi + 1)]; h = []
        for p in q:
            while len(h) > 1 and (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= (p[1] - h[-2][1]) * (h[-1][0] - h[-2][0]):
                h.pop()
            h.append(p)
        U[lo:hi + 1, j] = np.interp(zs[lo:hi + 1], *np.array(h).T)
    side = np.abs(np.sin(an)) ** 2; R = H + (U - H) * (0.92 - 0.20 * side)[None]; R = np.maximum(gaussian_filter(R, (1.2, 1.4), mode=("nearest", "wrap")), H - 0.002); return ring_interp(R, zs, TH)


_tr = _trunk()


def trunkR(th, z):
    """the tunic: tight under the belt, bloused over it"""
    a = np.radians(th); f = pipe(15 * a + 1.1 * np.sin(3 * a + 5 * z) + 0.8 * np.sin(5 * a + 1), 0.10); b = np.exp(-((z - 1.246) / 0.024) ** 2)
    return _tr(th, np.clip(z, 1.10, 1.52)) + np.interp(z, [1.10, 1.205, 1.26, 1.45], [0.0135, 0.0130, 0.0190, 0.0125]) + b * (0.019 + 0.007 * f) + 0.0062 * f * sstep(1.21, 1.25, z) * sstep(1.44, 1.28, z)


hip0 = lambda th, z: hipR(th, np.clip(z, 0.2, 1.255))
sashO = lambda th, z: np.where(np.asarray(z) > 1.128, np.maximum(hip0(th, z) + 0.0215, robeR(th, z)), robeR(th, z) + 0.0085 * sstep(38, 28, np.abs(wrap180(th))))       # what the straps lie on
log("surfaces")


# ================================================================ LEGS
def trouser_uv(V):
    s = np.where(V[:, 0] >= 0, 1, -1); x, y = np.interp(V[:, 2], [0.097, 0.588, 1.101], [0.156, 0.119, 0.111]), np.interp(V[:, 2], [0.097, 0.588, 1.101], [-0.040, -0.055, -0.079]); a = np.arctan2(V[:, 1] - y, -(np.abs(V[:, 0]) - x)); return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.50, V[:, 2] + 0 * s])


def legs():
    pc = Piece("f_legs_" + O_); rx = run_extra(0.0060, 0.0050, 0.013)

    def loose(V, N):
        z = V[:, 2]; a = np.arctan2(V[:, 1] + 0.05, np.abs(V[:, 0]) - 0.13); e = np.minimum(rx(V, N), 0.013 - 0.0105 * sstep(0.955, 1.01, z)); g = sstep(0.34, 0.40, z) * sstep(0.80, 0.50, z)
        return e + g * (0.006 + 0.0035 * np.sin(120 * z + 2.2 * np.sin(2 * a)) * sstep(0.56, 0.42, z)) - 0.0030 * (1 - sstep(0.335, 0.37, z)) - 0.0028 * sstep(1.06, 1.12, z)
    V, N, F, W = skin_layer(Piece("tmp"), "trous", lambda V: (V[:, 2] > 0.10) & (V[:, 2] < 1.20) & (body.arm_w < 0.02), [((0, 0, 0.135), (0, 0, -1)), ((0, 0, 1.165), (0, 0, 1))], lift=0.0060, smooth=6, extra=loose, uv=trouser_uv, period=0.50, tag="trousers")
    up = np.array([V[list(f)][:, 2].mean() for f in F]) > 0.56
    for q, m in ((up, "blue"), (~up, "trous")):                    # above the knee in the robe's own cloth: where a lifted thigh presses into the front of the robe it reads as a fold of it
        add_round(pc, V, [f for f, k in zip(F, q) if k], m, W, trouser_uv, 0.50, "trousers")
    edge_cord(pc, V, F, W, lambda c: c[2] < 0.3, 0.005, "trous")
    # --- the robe: one closed tube
    nv, nu = (100, 330) if not FAST else (60, 210); th = np.arange(nu) / nu * 360 - 180; v = np.linspace(0, 1, nv); V, T = np.meshgrid(v, th, indexing="ij"); Z = HEM + (1.212 - HEM) * V; Z = Z + 0.005 * np.sin(3 * np.radians(T) + 1) * (1 - V); P = pol(T, Z, robeR(T, Z))
    c = Cloth("robe", P, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu, (nv, nu + 1)), np.broadcast_to(0.035 + 0.96 * v[:, None], (nv, nu + 1))]), "robe", robeW(T, Z), wrap=True, margin=0.006, weight_fix=0.10, pin_curve=sstep(1.16, 1.04, Z[:, 0])); c.on_layers, c.max_off, c.sigma, c.hidden = 0.004, 0.014, 5.0, True

    def calm_front():
        """the narrow strip in front that carries the signs moves as one, robe and panel alike, so the signs are not stretched and nothing crosses; the plain cloth beside it gives way"""
        x = np.abs(c.P[..., 0]); fr = c.P[..., 1] < cy(c.P[..., 2]); m = (fr & (x < 0.014)).astype(float); w = np.einsum("ij,ijk->ik", m, c.W) / m.sum(1)[:, None]; c.W = c.W + (sstep(0.070, 0.030, x) * fr)[..., None] * (w[:, None] - c.W)
    calm_front()

    def trim(p):
        calm_front(); hw = lambda z: np.interp(z, [0.29, 1.15], [0.090, 0.072]); hole = (c.P[..., 1] < cy(c.P[..., 2])) & (np.abs(c.P[..., 0]) < hw(c.P[..., 2]) - 0.026) & (c.P[..., 2] > 0.33) & (c.P[..., 2] < 0.76); c.cut = hole[:-1] & hole[1:] & np.roll(hole, -1, 1)[:-1] & np.roll(hole, -1, 1)[1:]; p.cloth(c)          # nothing under the lower panel, so the robe can't come through it
        hem_band(p, c, "hem", 0.066, "r_hem", "hemrunes", 0.0022, 0.005); ragged_hem(p, c, "hem", 0.015, 0.0045, 0.024, seed=7, mat="fray")
        # --- the front panel with its column of signs, laid 1 : 1 on its sheet
        O = run_offset(c, 0.0055); m, k = (80, 21) if not FAST else (54, 15); a = np.linspace(-1, 1, k); f = np.linspace(0, 1, m); A, F_ = np.meshgrid(a, f); zb = 0.256 + 0.036 * np.abs(A); Zp = zb + (1.150 - zb) * F_; X = A * hw(Zp); fv = np.zeros(X.shape); fu = np.zeros(X.shape); zr = c.P[:, :, 2]
        for j in range(k):
            q = on_grid(c, X[:, j:j + 1], Zp[:, j:j + 1]); fv[:, j], fu[:, j] = q[0][:, 0], q[1][:, 0]
        Q = c.at(fv, fu) + c.at(fv, fu, O); s = smooth_grid(Q, 8); Q[..., 1] = np.minimum(s[..., 1], Q[..., 1] + 0.3 * (s[..., 1] - Q[..., 1])) - 0.0012 - 0.0035 * sstep(1.0, 0.6, Zp)
        t = Cloth("panel", Q, np.dstack([0.5 + X / 0.200, (Zp - 0.25) / 0.90]), "panel", c.at(fv, fu, c.W)); p.cloth(t)
        for w in ("e0", "e1", "hem"):
            q, n, W = edge_of(t, w)[:3]; p.ribbon(q, n, W, 0.0055, 0.0045, "plain", mat="fray", seg=6, tag="panel_edge")
    CLOTHS.append((pc, c, trim))
    t = np.arange(-180, 180, 4.0); G = np.stack([pol(t, 0 * t + z, hip0(t, z) + o) for z, o in ((1.185, 0.0072), (1.187, 0.0098), (1.200, 0.0102), (1.213, 0.0098), (1.217, 0.0070), (1.214, 0.0030))]); add_rings(pc, G, "blue", np.stack([hipW(t, 0 * t + 1.20)] * 6), "waistband"); return pc


# ================================================================ CHEST
VZ, VS = 1.392, 0.446                                               # lowest point and slope of the crossed neckline


CROSS = lambda z: np.minimum(VS * (np.asarray(z) - VZ), 0.078)       # half width of the crossed neckline


def chest():
    pc = Piece("f_chest_" + O_); arm = lambda V: np.abs(V[:, 0])
    # --- linen under the crossing, and its sleeves
    V, F, W = layer(pc, "linen", lambda V: (np.abs(V[:, 0]) < 0.15) & (V[:, 2] > 1.30) & (V[:, 2] < 1.625) & (V[:, 1] < 0.02) & (body.mask(["Head"]) < 0.3), [lambda V: V[:, 2] - 1.335, lambda V: 0.128 - np.abs(V[:, 0]), lambda V: 1.546 + 0.45 * (V[:, 1] + 0.10) + 0.25 * np.abs(V[:, 0]) - V[:, 2], lambda V: -0.005 - V[:, 1]], 0.0042, 14, uv=torso_uv, tag="undershirt")
    edge_cord(pc, V, F, W, lambda c: True, 0.0035, "linen")

    def sl(V, N):
        x = np.abs(V[:, 0]); a = np.arctan2(V[:, 1] + 0.03, V[:, 2] - 1.51); g = sstep(0.36, 0.42, x) * sstep(0.50, 0.46, x); u = sstep(0.3, -0.8, N[:, 2])
        return V + N * (g * (0.006 + 0.004 * np.sin(150 * x + 1.6 * np.sin(2 * a + 1)) + 0.004 * u) + 0.0012 * np.sin(170 * x + 2 * np.sin(a)) * sstep(0.50, 0.54, x))[:, None]
    V, F, W = layer(pc, "linen", lambda V: (np.abs(V[:, 0]) > 0.18) & (np.abs(V[:, 0]) < 0.72) & (V[:, 2] > 1.3), [lambda V: arm(V) - 0.21, lambda V: 0.694 - arm(V)], 0.0050, 5, sl, arm_uv, 0.28, "undersleeve")
    edge_cord(pc, V, F, W, lambda c: abs(c[0]) > 0.6, 0.0045, "linen")

    # --- the tunic's body
    def hang(V, N):
        x, z = V[:, 0], V[:, 2]; y = V[:, 1] - cy(z); r = np.hypot(x, y); th = np.degrees(np.arctan2(x, -y)); k = sstep(0.180, 0.145, np.abs(x)) * sstep(1.515, 1.455, z); r2 = r + k * (np.maximum(trunkR(th, z), r) - r); q = (r2 / r)[:, None]
        return np.column_stack([x * q[:, 0], cy(z) + y * q[:, 0], z])
    V, F, W = layer(pc, "blue", lambda V: (np.abs(V[:, 0]) < 0.22) & (V[:, 2] > 1.09) & (V[:, 2] < 1.70), [lambda V: V[:, 2] - 1.122, lambda V: 0.186 - np.abs(V[:, 0]), lambda V: 1.590 + 0.20 * np.abs(V[:, 0]) - V[:, 2], lambda V: np.where(V[:, 1] < cy(V[:, 2]) + 0.012, np.abs(V[:, 0]) - CROSS(V[:, 2]), 1.0)],
                    0.0095, 24, hang, torso_uv, 1.0, "tunic")
    S = surf(V, F, W); edge_cord(pc, V, F, W, lambda c: c[2] < 1.2, 0.006, "blue")
    l = min((l for l in loops(F) if len(l) > 20), key=lambda l: abs(V[l][:, 2].mean() - 1.53) + abs(V[l][:, 0].mean())); l = np.roll(l, -int(np.argmax(V[l][:, 1]))); q = V[l]; q = q if q[len(q) // 8, 0] > 0 else np.roll(q[::-1], 1, 0); i = int(np.argmin(q[:, 2])); log("neck loop", len(q), q[i].round(3)); left, right = q[:i + 1], np.vstack([q[i:], q[:1]])[::-1]
    A = []
    for z in np.arange(q[i, 2] - 0.012, 1.168, -0.01):              # the crossing goes on down to the belt on her right
        x = -VS * (q[i, 2] - z); h = S[0].ray_cast(Vector((x, -0.6, z)), Vector((0, 1, 0)))[0]; A.append(np.array(h))
    away = lambda p: np.array([p[0], p[1] + 0.03, 0.0]) if p[2] > 1.50 else np.array([1.0, 0, -0.4]); awayR = lambda p: np.array([p[0], p[1] + 0.03, 0.0]) if p[2] > 1.50 else np.array([-1.0, 0, -0.4])
    strip(pc, S, right, awayR, 0.036, 0.0022, "r_zig", tag="neck_r"); strip(pc, S, np.vstack([left, A]), away, 0.040, 0.0042, "r_zig", tag="neck_l")
    # --- wide bell sleeves over the wrapped forearms, seam dropped off the shoulder: they hang from the elbow's side of the arm, so they clear the hip when it comes down
    for sg in (1, -1):
        low = lambda ph: 0.5 + 0.5 * np.cos(np.radians(ph - 214))

        def off(v, ph):
            u = low(ph); a = np.radians(ph); s = np.interp(v, [0, 0.09, 0.45, 1], [0.0060, 0.0125, 0.0190, 0.0240]); g = sstep(0.28, 1.0, v) ** 1.25
            return s + 0.112 * u ** 1.35 * g + 0.013 * np.sin(np.radians(ph - 214)) ** 2 * g + (0.0030 + 0.0075 * g) * v * pipe(6 * a + 1 + 1.6 * v, 0.2) + 0.0026 * np.sin(26 * v + 2 * np.sin(2 * a)) * sstep(0.08, 0.25, v) * sstep(0.95, 0.6, v)
        c = limb_grid("sleeve", "arm", sg, 0.160, lambda p: 0.548 + 0.040 * low(p), off, "blue", nv=64, nu=112); c.margin = 0.006; c.weight_fix = 0.0; c.W = gaussian_filter1d(c.W, 1.5, axis=0, mode="nearest"); pc.cloth(c); k = int(0.38 * c.P.shape[0])
        pc.cloth(Cloth("sleeve_lining", (c.P - run_offset(c, 0.0032))[k:], c.UV[k:], "linen", c.W[k:], wrap=True), flip=True)
        hem_band(pc, c, "top", 0.052, "r_marks", "runes", 0.0022, 0.003); ragged_hem(pc, c, "top", 0.009, 0.0042, 0.022, seed=11 + sg, mat="fray")
    return pc


# ================================================================ WAIST
def moved(pc, k, p, o, tilt, lean=0.0):
    """turn everything added since part k about point p: tilt swings its lower end outward, lean sideways (degrees)"""
    o = unit(np.array([o[0], o[1], 0.0])); s = np.cross(UP, o); a, b = np.radians(tilt), np.radians(lean)
    for i in range(k, len(pc.v)):
        q = pc.v[i] - p; x, y, z = q @ s, q @ o, q @ UP; x, z = x * np.cos(b) - z * np.sin(b), x * np.sin(b) + z * np.cos(b); y, z = y * np.cos(a) - z * np.sin(a), y * np.sin(a) + z * np.cos(a); pc.v[i] = p + x[:, None] * s + y[:, None] * o + z[:, None] * UP


def slab(pc, c, ax, hs, mat, w, r=0.004, tag="slab"):
    """a box with rounded corners round c: ax = its three axes, hs = half sizes; r = corner radius in the plane of the first two"""
    a = np.radians(np.arange(0, 360, 15) + 7.5); q = np.column_stack([np.cos(a), np.sin(a)]); q = np.sign(q) * (np.array(hs[:2]) - r) + q * r; n = len(q); e = min(0.0012, hs[2] * 0.4); X, Y, Z = (np.asarray(x) for x in ax)
    ring_ = lambda k, h: c + (q[:, :1] * (1 - k / hs[0])) * X + (q[:, 1:] * (1 - k / hs[1])) * Y + Z * h; R = np.concatenate([ring_(e, -hs[2]), ring_(0, -hs[2] + e), ring_(0, hs[2] - e), ring_(e, hs[2])]); F = [tuple(range(n))[::-1], tuple(range(3 * n, 4 * n))]
    for i in range(3):
        F += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    for k, f in enumerate((F[:1], F[1:2], F[2:])):                  # faces and rim apart, so the edges stay crisp
        u = np.unique(np.concatenate(f)); ix = {int(x): y for y, x in enumerate(u)}; add_boxed(pc, R[u], [[ix[int(x)] for x in g] for g in f], mat, np.broadcast_to(w, (len(u), NB)), tag)


def book(pc, p, o, w, W=0.108, H=0.148, D=0.040):
    """the spell book hanging from its top edge p, cover outward: boards, spine, pages, strap with a clasp, a ring sign with a stone on the cover"""
    s = np.cross(UP, o); t = 0.0045; m = p + o * (D / 2) + DOWN * (H / 2)
    for h in (-1, 1):
        slab(pc, m + o * h * (D / 2 - t / 2), (s, UP, o), (W / 2, H / 2, t / 2), "leather2", w, 0.007, "book_board")
    slab(pc, m - s * 0.001, (s, UP, o), (W / 2 - 0.004, H / 2 - 0.006, D / 2 - t), "paper", w, 0.003, "book_pages"); a = np.linspace(-90, 90, 9); y = np.linspace(-1, 1, 12) * H / 2
    G = np.stack([m + UP * k + s * (W / 2 - 0.003 + 0.0085 * np.cos(np.radians(a)))[:, None] + o * (np.sin(np.radians(a)) * D / 2)[:, None] for k in y]); pc.cloth(Cloth("book_spine", G, np.dstack([np.broadcast_to(a / 90 * 0.06, G.shape[:2]), np.broadcast_to(y[:, None] * 2, G.shape[:2])]), "leather2", np.broadcast_to(w, G.shape[:2] + (NB,)).copy()))
    for k in (-0.045, 0.045):
        q = m + UP * k + s * (W / 2 - 0.003 + 0.0100 * np.cos(np.radians(a)))[:, None] + o * (np.sin(np.radians(a)) * (D / 2 + 0.001))[:, None]; pc.ribbon(q, q - m - UP * k, w, 0.008, 0.004, "cord", tag="book_rib")
    f = o * (D / 2 + 0.0005); u = np.arange(28) / 28 * 2 * np.pi; c = m + f + UP * 0.004; ringp = lambda r, n=28: c + (s * np.cos(np.arange(n) / n * 2 * np.pi)[:, None] + UP * np.sin(np.arange(n) / n * 2 * np.pi)[:, None]) * r
    pc.ribbon(ringp(0.0335), o, w, 0.0042, 0.0028, "plain", closed=True, tag="book_sign"); pc.ribbon(ringp(0.0150), o, w, 0.0034, 0.0026, "plain", closed=True, tag="book_sign"); pc.bead(c, o, 0.0088, 0.0055, w, "plain", tag="book_stud")
    for e in range(8):
        d = s * np.cos(e * np.pi / 4) + UP * np.sin(e * np.pi / 4); pc.ribbon(np.array([c + d * x for x in np.linspace(0.0155, 0.0330 if e % 2 else 0.0455, 5)]), o, w, 0.0032, 0.0024, "plain", tag="book_sign")
    for i in (-1, 1):                                              # metal corners
        for j in (-1, 1):
            q = m + f + s * i * (W / 2 - 0.004) + UP * j * (H / 2 - 0.004); pc.ribbon(np.array([q - s * i * 0.020, q - s * i * 0.008, q - (s * i + UP * j) * 0.0015, q - UP * j * 0.008, q - UP * j * 0.020]), o, w, 0.0070, 0.0026, "plain", tag="book_corner")


def waist():
    pc = Piece("f_waist_" + O_); n = 150 if not FAST else 100; t = np.arange(n) / n * 360 - 180; a = np.radians(t); m = 20; v = np.linspace(0, 1, m)[:, None]; Z = 1.126 + 0.094 * v + 0.004 * np.sin(2 * a + 1) * v
    k = 3.0 * v + 0.30 * np.sin(a + 0.6) + 0.14 * np.sin(3 * a); r = hip0(t, Z) + 0.0165 + 0.0045 * np.abs(np.sin(np.pi * k)) ** 0.6; r[0] -= 0.012; r[1] -= 0.003; r[-1] -= 0.012; r[-2] -= 0.003
    add_rings(pc, pol(np.broadcast_to(t, Z.shape), Z, r), "sashc", hipW(np.broadcast_to(t, Z.shape), Z), "sash")
    for s, off in ((-1, 0.0035), (1, 0.0080)):
        belt(pc, z=lambda q, s=s: 1.133 + s * 0.036 * np.sin(np.radians(q + 6)), width=0.024, thick=0.0042, off=off, R=sashO, row="strap", mat="ltrim", buckle_th=None)
    at = belt(pc, z=lambda q: 1.180 + 0.003 * np.cos(np.radians(q)), width=0.033, thick=0.015, off=0.0285, R=hip0, row="braid", mat="ltrim", buckle_th=None)
    # --- ring, knot and the long tail with its tassel
    p, o, w = at(20); pc.torus(p + o * 0.001, o, 0.0185, 0.0032, w, seg=26, ring=8, tag="ring"); pc.trim = "ltrim"
    for e, r0 in ((28, 0.0205), (-28, 0.0205), (88, 0.017)):
        p, o, w = at(32); s = np.cross(UP, o); q = np.arange(22) / 22 * 2 * np.pi; d = UP * np.cos(np.radians(e)) + s * np.sin(np.radians(e)); L = p + o * 0.001 + d * (np.cos(q) * r0)[:, None] + o * (np.sin(q) * 0.0125)[:, None]; pc.ribbon(L, d[None] * 0 + (L - p), w, 0.016, 0.010, "braid", closed=True, tag="knot")
    z = np.linspace(1.160, 0.800, 34); th = np.full(34, 35.0); r = robeR(th, z) + 0.0145; r[:6] = np.maximum(r[:6], np.linalg.norm((at(34)[0] - [0, cy(1.17), 0])[:2]) + np.linspace(0.004, -0.006, 6)); r = gaussian_filter1d(np.maximum.accumulate(r), 1.5, mode="nearest"); P = pol(th, z, r); Wt = robeW(th, z, 1.0); pc.ribbon(P, radial(th), Wt, 0.027, 0.014, "braid", tag="tail")
    pc.tassel(P[-1] + UP * 0.004, unit(P[-1] - P[-4]), 0.088, 0.0125, Wt[-1], RNG); pc.trim = "trim"

    def hang(th, z0, z1, gap=0.0005):
        """a point on the clothes at height z0 and the slope down to z1"""
        q = np.linspace(z0, z1, 8); R = np.maximum(robeR(np.full(8, th), q), sashO(np.full(8, th), q) + np.where(q > 1.09, 0.008, 0)); r0 = float(R[0]) + gap; sl = max(0.0, float(np.max((R[1:] + gap - r0) / (z0 - q[1:])))); return pol(np.array([th]), np.array([z0]), np.array([r0]))[0], radial(np.array([th]))[0], robeW(np.array([th]), np.array([0.5 * (z0 + z1)]), np.sign(th))[0], np.degrees(np.arctan(sl))

    def loop(th, p, w, width=0.010):
        """leather loop from over the belt down to a thing's top"""
        q, o, wb = at(th); L = np.array([q - o * 0.012 + UP * 0.019, q + o * 0.002 + UP * 0.018, q + o * 0.0045, q + o * 0.004 + DOWN * 0.022, 0.5 * (q + p) + o * 0.006, p + o * 0.004]); L, Wl = resample(L, 18, np.stack([wb, wb, wb, wb, 0.5 * (wb + w), w])); L = np.column_stack([gaussian_filter1d(L[:, i], 1.0, mode="nearest") for i in range(3)]); pc.ribbon(L, o, Wl, width, 0.0035, "strap", mat="ltrim", flat=True, tag="loop")
    # --- her right: canvas pouch and two flasks
    p, o, w, sl = hang(-86, 1.075, 0.935); k = len(pc.v); pouch(pc, p, o, w, 0.100, 0.140, 0.046, "canvas", "canvas"); s = np.cross(UP, o); y = np.array([0.012, 0.012, -0.03, -0.075, -0.098]); f = np.array([0.012, 0.050, 0.055, 0.056, 0.052]); pc.ribbon(resample(p + UP * y[:, None] + o * f[:, None], 16)[0], o, w, 0.013, 0.0035, "strap", mat="ltrim", flat=True, tag="closing"); pc.bead(p + o * 0.057 + DOWN * 0.078, s, 0.0045, 0.011, w, "strap", tag="toggle"); moved(pc, k, p, o, sl)
    loop(-77, p + s * 0.030, w, 0.012); loop(-95, p - s * 0.030, w, 0.012)
    for th, mat, z0 in ((-58, "g_green", 1.082), (-38, "g_wine", 1.080)):
        p, o, w, sl = hang(th, z0, z0 - 0.095); k = len(pc.v); r = 0.0295; c = p + o * r; q = lambda y0, y1, n: [(y, np.sqrt(max(r * r - (y - 0.062) ** 2, 1e-7))) for y in np.linspace(y0, y1, n)]
        lathe(pc, c, DOWN, [(0.0500, 0.0005)] + q(0.0500, 0.0890, 10) + [(0.0895, 0.0005)], w, mat, 24, 1.0, o, tag="liquid"); lathe(pc, c, DOWN, q(0.0500, 0.0355, 6) + [(0.030, 0.0100), (0.014, 0.0090), (0.008, 0.0092), (0.006, 0.0118), (0.002, 0.0118), (0.002, 0.004)], w, "g_clear", 24, 1.0, o, tag="glass"); lathe(pc, c, UP, [(-0.004, 0.0085), (0.012, 0.0098), (0.0135, 0.0080), (0.0135, 0.0005)], w, "cork", 14, 1.0, o, tag="cork")
        b = np.arange(16) / 16 * 2 * np.pi; s = np.cross(UP, o); d = s * np.cos(b)[:, None] + o * np.sin(b)[:, None]; pc.ribbon(c + DOWN * 0.017 + d * 0.0112, d, w, 0.007, 0.004, "cord", closed=True, tag="tie"); moved(pc, k, p, o, sl); loop(th, p + o * 0.012 + DOWN * 0.016, w, 0.008)
    # --- her left: the spell book and the scroll case; the tied sack hangs behind the pouch
    p, o, w, sl = hang(57, 1.082, 0.930); k = len(pc.v); s = np.cross(UP, o); book(pc, p, o, w); moved(pc, k, p, o, sl); loop(49, p + o * 0.010 + s * 0.026, w, 0.013); loop(65, p + o * 0.010 - s * 0.026, w, 0.013)
    p, o, w, sl = hang(-116, 1.000, 0.895); k = len(pc.v); sack(pc, p, o, w, 0.112, 0.112, 0.058, 0.40, "sackc", "cord", 0.035); moved(pc, k, p, o, sl); u = np.linspace(0, 1, 10)[:, None]; q, _o, wb = at(-116)
    for e in (-1, 1):
        s = np.cross(UP, o); L = (p + o * 0.026) * (1 - u) + (q + DOWN * 0.03 + o * 0.004) * u + s * e * 0.007 * np.sin(np.pi * u); pc.ribbon(L, o, w * (1 - u) + wb * u, 0.005, 0.005, "cord", seg=6, tag="sack_cord")
    p, o, w, sl = hang(96, 1.095, 0.885); k = len(pc.v); r = 0.0275; c = p + o * r
    lathe(pc, c, DOWN, [(0.004, 0.0215), (0.0, r * 0.94), (0.001, r + 0.001), (0.10, r), (0.196, r), (0.198, r + 0.002), (0.216, r + 0.002), (0.218, r * 0.9), (0.219, 0.0005)], w, "leather", 26, 1.0, o, tag="case"); lathe(pc, c, UP, [(-0.03, 0.0205), (0.030, 0.0205), (0.031, 0.0225), (0.052, 0.0225), (0.053, 0.0195), (0.068, 0.0195), (0.068, 0.013)], w, "paper", 24, 1.0, o, tag="parchment"); lathe(pc, c, UP, [(0.060, 0.0140), (0.084, 0.0140), (0.086, 0.012), (0.086, 0.0005)], w, "cork", 18, 1.0, o, tag="cap")
    b = np.arange(24) / 24 * 2 * np.pi; s = np.cross(UP, o); d = s * np.cos(b)[:, None] + o * np.sin(b)[:, None]
    for y in (0.018, 0.150):
        pc.ribbon(c + DOWN * y + d * (r + 0.0012), d, w, 0.012, 0.004, "strap", mat="ltrim", closed=True, flat=True, tag="case_strap")
    moved(pc, k, p, o, sl, 5); loop(90, p + o * 0.02 - s * 0.022, w, 0.012); loop(104, p + o * 0.02 + s * 0.022, w, 0.012); return pc


# ================================================================ HEAD
_hz = [1.570, 1.600, 1.650, 1.700, 1.750, 1.800, 1.845, 1.885, 1.915, 1.938, 1.952]
_wx, _yf, _yb = (PchipInterpolator(_hz, q) for q in ([0.118, 0.130, 0.143, 0.146, 0.140, 0.128, 0.113, 0.092, 0.067, 0.038, 0.004], [0.112, 0.121, 0.134, 0.145, 0.153, 0.158, 0.158, 0.142, 0.108, 0.060, 0.004], [0.112, 0.122, 0.138, 0.149, 0.155, 0.154, 0.144, 0.122, 0.092, 0.054, 0.004]))
OPEN = per([0, 10, 20, 31, 37, 43, 52, 58, 66, 76, 180], [1.872, 1.861, 1.838, 1.800, 1.760, 1.710, 1.655, 1.622, 1.594, 1.584, 1.580])


def hoodR(th, z):
    a = np.radians(th); p = 2.2; f = np.where(np.cos(a) > 0, _yf(z), _yb(z)); return (np.abs(np.sin(a) / _wx(z)) ** p + np.abs(np.cos(a) / f) ** p) ** (-1 / p)


def head():
    pc = Piece("f_head_" + O_); nv, nu = (60, 200) if not FAST else (40, 132); th = -180 + 360 * np.arange(nu) / nu; a = np.radians(th); P = np.zeros((nv, nu, 3)); zl = OPEN(th)
    for j in range(nu):
        z = np.concatenate([np.linspace(zl[j], 1.93, 120), np.linspace(1.9305, 1.952, 60)]); r = hoodR(np.full(180, th[j]), z); L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(r), np.diff(z)))]); s = np.linspace(0, L[-1], nv); r, z = np.interp(s, L, r), np.interp(s, L, z); P[:, j] = np.stack([r * np.sin(a[j]), HEAD_Y + 0.012 * sstep(1.84, 1.95, z) - r * np.cos(a[j]), z], -1)
    C = np.array([0, HEAD_Y + 0.01, 1.795]); d = unit(P - C) @ unit(np.array([0, 0.70, 0.714])); tip = np.clip(d, 0, 1); P = P + (0.026 * sstep(0.45, 1.0, tip) ** 1.5 + 0.010 * tip ** 6)[..., None] * unit(np.array([0, 0.80, 0.60])) + (0.0 * tip)[..., None] * np.array([0, 0.5, -1.0])          # round 3: a rounded fullness behind, no point
    z = P[..., 2]; bk = sstep(0.25, -0.7, np.cos(a))[None]; n = outward(Cloth("", P, None, "", wrap=True)); seam = np.exp(-(wrap180(th) / 4.5) ** 2) + np.exp(-(wrap180(th - 180) / 4.5) ** 2)
    d = 0.0085 * np.sin(56 * z + 2.4 * np.cos(a) + 0.8 * np.sin(3 * a)) * sstep(1.80, 1.68, z) * bk + 0.0075 * bk * np.sin(3 * a + 2.0 * np.sin(2 * a) + 24 * z) * sstep(1.93, 1.86, z) * sstep(1.62, 1.72, z) + 0.0045 * np.sin(4 * a + 26 * z) * sstep(1.93, 1.86, z) * (0.35 + 0.65 * bk) + 0.0035 * seam * sstep(1.72, 1.80, z) * sstep(1.95, 1.92, z); P = P + n * d[..., None]
    P = P + n * sstep(1.0, 0.80, np.linspace(0, 1, nv))[:, None, None] * (0.0065 * bk * np.sin(9 * a + 1.5 * np.sin(20 * z)) * sstep(0.40, 0.70, tip) * sstep(0.995, 0.93, tip) + 0.0050 * bk * np.sin(48 * (z + 0.35 * (P[..., 1] - HEAD_Y)) + 1.3 * np.sin(2 * a)) * sstep(0.35, 0.60, tip) * sstep(0.99, 0.9, tip))[..., None]          # creases running to the point
    t = sstep(1.690, 1.600, z)[..., None]; W = bone(Head=1.0) * (1 - t) + bone(Neck=0.40, Spine2=0.60) * t; c = Cloth("hood", P, np.zeros((nv, nu + 1, 2)), "blue", W, wrap=True); dome(pc, c, 0.0045, edge=None, ringed=True)
    j = np.flatnonzero(np.abs(th) < 74); path = P[0, j]; S = grid_surf(c); strip(pc, S, path, lambda p: np.array([np.sign(p[0]) * 0.6, 0.9, 0.0]) if p[2] < 1.80 else np.array([0, 0.5, 1.0]), 0.040, 0.0022, "r_marks", rows=9, tag="hood_band"); pc.ribbon(path, n[0, j], W[0, j], 0.006, 0.0055, "plain", mat="blue", tag="hood_edge")
    # --- the cowl: over the shoulders, wrinkled behind the neck
    ln = per([0, 45, 90, 135, 180], [0.148, 0.182, 0.205, 0.214, 0.222]); g = short_cape("cowl", length=ln, lift=0.0185, mat="blue", neck=per([0, 30, 60, 90, 180], [1.550, 1.563, 1.586, 1.600, 1.612]), folds=9, fold=0.004, flare=0.05, nv=46, nu=190)
    a2, b2 = g.P.shape[:2]; t2 = np.radians(g.th); u = np.linspace(1, 0, a2)[:, None]; bk = sstep(0.35, -0.7, np.cos(t2)); g.P = g.P + outward(g) * (0.0075 * sstep(0.12, 0.18, np.abs(g.P[..., 0])) + 0.0060 * np.sin(2 * np.pi * 4.2 * u + 1.2 * np.cos(2 * t2) + 0.6 * np.sin(3 * t2)) * bk * sstep(0.62, 0.30, u) * sstep(0, 0.06, u))[..., None]
    pc.cloth(g); hem_band(pc, g, "hem", 0.040, "r_wave", "runes", 0.0022, 0.003); ragged_hem(pc, g, "hem", 0.011, 0.0042, 0.024, seed=21, mat="fray")
    # --- turned-down collar joining the hood's edges at the throat
    m = 41; q = np.linspace(-74, 74, m); e = np.abs(q) / 74; cz = PchipInterpolator([0, 0.35, 0.75, 1], [1.558, 1.566, 1.584, 1.596])(e); cr = PchipInterpolator([0, 0.35, 0.75, 1], [0.079, 0.088, 0.112, 0.122])(e); R = np.array([[-0.016, -0.030], [-0.008, -0.010], [0.000, 0.0], [0.010, -0.002], [0.020, -0.014], [0.026, -0.030], [0.024, -0.036]]); th2 = np.radians(q); G = np.stack([np.stack([(cr + x) * np.sin(th2), HEAD_Y - (cr + x) * np.cos(th2), cz + y], -1) for x, y in R]); v0, v1, ar = ROW["r_plain"]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[3], axis=0), axis=1))])
    pc.cloth(Cloth("collar", G, np.dstack([np.broadcast_to(L / (0.045 / ar), (7, m)), np.broadcast_to(np.linspace(v0, v1, 7)[:, None], (7, m))]), "runes", np.broadcast_to(bone(Neck=0.40, Spine2=0.60), (7, m, NB)).copy()))
    # --- slit and lacing at the throat
    SG = grid_surf(g); front = lambda x, z: SG[0].ray_cast(Vector((x, -0.6, z)), Vector((0, 1, 0))); zz = np.linspace(1.532, 1.428, 14); H = [front(0, z) for z in zz]; p = np.array([np.array(h[0]) for h in H]); w = np.array([SG[2][list(SG[1][h[2]])].mean(0) for h in H]); out = np.array([0, -1, 0.35]); pc.ribbon(p + unit(out) * 0.0003, out, w, 0.007, 0.0022, "plain", mat="leather2", tag="slit")
    ey = []
    for z in (1.522, 1.498, 1.474, 1.450):
        r = []
        for x in (-0.017, 0.017):
            h = front(x, z); k = np.array(h[0]) + unit(out) * 0.0022; wk = SG[2][list(SG[1][h[2]])].mean(0); pc.torus(k, out, 0.0040, 0.0012, wk, seg=12, ring=5, row="strap", tag="eyelet"); r.append((k, wk))
        ey.append(r)
    for r, s in zip(ey[:-1], ey[1:]):
        for i, j in ((0, 1), (1, 0)):
            u = np.linspace(0, 1, 7)[:, None]; pc.ribbon(r[i][0] * (1 - u) + s[j][0] * u + unit(out) * (0.0035 * np.sin(np.pi * u) + 0.0012 * i), out, r[i][1] * (1 - u) + s[j][1] * u, 0.0055, 0.0032, "cord", seg=6, tag="lace")
    # --- two long bands down the back, outside the belt
    zz = np.linspace(0.945, 1.470, 60); tt = np.arange(96, 181, 2.0)
    for sg in (1, -1):
        nb = 6; X = 0.082 + 0.044 * np.linspace(0, 1, nb); Y = np.zeros((60, nb))
        for i, z in enumerate(zz):
            o = robeR(tt, z) if z < 1.12 else (np.maximum(hip0(tt, z) + 0.040, trunkR(tt, z)) if z < 1.215 else trunkR(tt, z)); o = np.maximum(o, sashO(tt, z) + 0.012) if 1.09 < z < 1.22 else o; y = cy(z) - o * np.cos(np.radians(tt)); x = o * np.sin(np.radians(tt)); Y[i] = np.interp(X, x[::-1], np.maximum.accumulate(y)[::-1]) + 0.0060
        for k in range(nb):                                         # hangs taut from the shoulder blades, sagging a little into the small of the back
            h = []
            for q in zip(zz, Y[:, k]):
                while len(h) > 1 and (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= (q[1] - h[-2][1]) * (h[-1][0] - h[-2][0]):
                    h.pop()
                h.append(q)
            hy = np.interp(zz, *np.array(h).T); Y[:, k] = Y[:, k] + 0.50 * (hy - Y[:, k])
        Y = np.maximum(gaussian_filter(Y, (2.0, 1.0), mode="nearest"), Y - 0.002); zb = 0.945 + 0.038 * np.linspace(0, 1, nb); f = np.linspace(0, 1, 60)[:, None]; Z = zb[None] + (1.470 - zb)[None] * f; Yz = np.stack([np.interp(Z[:, k], zz, Y[:, k]) for k in range(nb)], 1); G = np.stack([np.broadcast_to(sg * X, Z.shape), Yz, Z], -1); ang = angle_of(G)
        w1 = drop_arms(body.weights(G.reshape(-1, 3)).reshape(60, nb, NB)); w1 = np.repeat(gaussian_filter1d(w1.mean(1, keepdims=True), 4, axis=0, mode="nearest"), nb, 1); w2 = robeW(ang, np.minimum(Z, 1.2)); k = sstep(1.10, 1.24, Z)[..., None]; v0, v1, ar = ROW["r_marks"]
        b = Cloth("band", G, np.dstack([Z / (0.044 / ar), np.broadcast_to(np.linspace(v0, v1, nb), Z.shape)]), "runes", w1 * k + w2 * (1 - k)); pc.cloth(b); ragged_hem(pc, b, "hem", 0.012, 0.004, 0.02, seed=31 + sg, mat="fray")
    return pc


# ================================================================ HANDS, FEET
def hands(sg):
    pc = Piece(f"f_hands_{O_}." + ("L" if sg > 0 else "R")); saw = lambda x: (x % 1.0)
    c = limb_grid("wrap", "arm", sg, 0.478, 0.703, lambda v, ph: 0.0088 + 0.0036 * saw(7 * v + ph / 360) ** 0.8 - 0.0045 * (sstep(0.03, 0, v) + sstep(0.97, 1, v)), "wrapc", nv=110, nu=72); pc.cloth(c); n = outward(c); a, b = c.P.shape[:2]
    for h, p0, off in ((1, 40, 0.0030), (-1, 40, 0.0052)):          # crossed leather cord
        u = np.linspace(0, 1, 110); fv = (0.12 + 0.76 * u) * (a - 1); fu = ((p0 + h * 360 * 1.75 * u) % 360) / 360 * b; P = c.at(fv, fu) + unit(c.at(fv, fu, n)) * off; P = np.column_stack([gaussian_filter1d(P[:, i], 1.2, mode="nearest") for i in range(3)]); pc.ribbon(P, c.at(fv, fu, n), c.at(fv, fu, c.W), 0.0095, 0.0032, "strap", mat="ltrim", flat=True, tag="cord")
    for k, l in ((-0.006, 0.050), (0.006, 0.038)):
        p = c.at([0.87 * (a - 1)], [b * (0.5 + k)])[0]; w = c.at([0.87 * (a - 1)], [b * 0.5], c.W)[0]; u = np.linspace(0, 1, 7)[:, None]; pc.ribbon(p + np.array([sg * 0.75, k * 14, -0.60]) * l * u + DOWN * 0.003, np.array([0, -1.0, 0]), w, 0.006, 0.003, "strap", mat="ltrim", tag="cord_end")
    th = [i for q, i in body.bi.items() if "Thumb" in q]
    V, F, W = layer(pc, "handc", lambda V: (V[:, 0] * sg > 0.67) & (V[:, 0] * sg < 0.84), [lambda V: V[:, 0] * sg - 0.690, lambda V: 0.796 - V[:, 0] * sg, lambda V: 0.62 - body.weights(V)[:, th].sum(1)], 0.0036, 4, lambda V, N: V + N * (0.0020 * saw(V[:, 0] * sg / 0.021 + 0.9 * V[:, 1] / 0.05))[:, None], tag="handwrap")
    edge_cord(pc, V, F, W, lambda c: True, 0.0045, "handc"); return pc


def feet(sg):
    pc = Piece(f"f_feet_{O_}." + ("L" if sg > 0 else "R")); crease = lambda V, N: 0.0016 * np.sin(150 * V[:, 2] + 3 * np.sin(18 * V[:, 0])) * sstep(0.10, 0.14, V[:, 2]) * sstep(0.31, 0.26, V[:, 2]) + 0.0012 * np.sin(170 * V[:, 1]) * sstep(-0.10, -0.13, V[:, 1]) * sstep(-0.20, -0.17, V[:, 1]) * sstep(0.02, 0.05, V[:, 2])
    boot(pc, sg, 0.318, "bootl", "leather2", lift=0.0085, close=0.018, extra=crease)
    for i, (t, _a, _n) in enumerate(pc.tag):
        if t == "sole":
            q = pc.v[i]; q[:, 2] = np.where(q[:, 2] < 0.003, -0.005, q[:, 2])
    c = limb_grid("cuff", "leg", sg, lambda p: 0.258 + 0.004 * np.sin(np.radians(3 * p)), 0.330, lambda v, p: 0.0215 - 0.0055 * v + 0.0012 * np.sin(np.radians(4 * p)), "leather2", nv=14, nu=72); plate(pc, c, 0.0042)
    s = limb_grid("shaft", "leg", sg, 0.105, 0.262, 0.0125, "bootl", nv=20, nu=72); n = outward(s); a, b = s.P.shape[:2]
    for zc, am in ((0.226, 0.018), (0.168, 0.020)):
        for h, o in ((1, 0.0), (-1, 0.0025)):
            p = np.arange(80) / 80 * 360; fv = (zc + h * am * np.sin(np.radians(p)) - 0.105) / 0.157 * (a - 1); fu = p / 360 * b; pc.ribbon(s.at(fv, fu) + unit(s.at(fv, fu, n)) * o, s.at(fv, fu, n), s.at(fv, fu, s.W), 0.0125, 0.0036, "strap", mat="ltrim", closed=True, flat=True, tag="strap")
    return pc


run("mage_tier_1", [("legs", legs), ("chest", chest), ("waist", waist), ("head", head), ("hands", hands), ("feet", feet)],
    ["trim", "ltrim", "blue", "fray", "robe", "runes", "hemrunes", "linen", "wrapc", "handc", "trous", "sashc", "canvas", "sackc", "bootl", "leather", "leather2", "panel", "paper", "cork", "g_green", "g_wine", "g_clear"])
