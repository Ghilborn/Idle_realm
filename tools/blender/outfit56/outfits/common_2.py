"""common_2, female: laced blue wool dress in two slots (bodice with elbow sleeves over a cream chemise; full skirt over a cream underskirt, with plain leggings under it
so that the run shows cloth and no skin), belt with pouch, keys and the apron's tie, laced ankle shoes. Textures: texkit.py (palette.json) and common_2_tex.py.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/common_2.py -- --fast [--nosolve] [--only=legs]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shapes as S
from common_2_tex import BO, SK as SHEET, folds
from gear import *
from scipy.ndimage import maximum_filter1d

OUTFIT = "common_2"
SKS, BOD = "c2skirt", "c2bodice"
# strips cut out of the seamless tiles, for ribbons: (v0, v1, metres of width -> u); the third number is the share of the tile the width covers
ROW["belt2"] = (0.10, 0.184, 0.084); ROW["narrow"] = (0.30, 0.340, 0.040); ROW["thong"] = (0.50, 0.509, 0.009); ROW["welt"] = (0.60, 0.612, 0.012)      # leather, 0.5 m a tile
ROW["ochre"] = (0.10, 0.20, 0.10); ROW["tape"] = (0.30, 0.372, 0.072); ROW["bind"] = (0.55, 0.582, 0.032)                                          # wool and linen, 0.25 m a tile
ROW["blue_b"] = (0.030, 0.038, 0.010); ROW["blue_s"] = (0.62, 0.624, 0.0055)
WAIST = 1.185                                                       # middle of the belt


# ================================================================ small mesh tools
def region(keep, smooth):
    """a piece of the skin, smoothed: V, N, F, W"""
    m = keep(body.V); T = body.T[m[body.T].any(1)]; used = np.unique(T); ix = np.full(len(body.V), -1); ix[used] = np.arange(len(used))
    bm = S._bm(body.V[used], ix[T]); S.bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); base = np.array([v.co for v in bm.verts]); S._smooth(bm, smooth)
    V, N, F = S._out(bm); bm.free(); return V, N, [tuple(f) for f in F], body.weights(base)


def clip(V, F, g, W):
    """the part of a mesh where the field g is positive, cut exactly along g = 0"""
    key, nv, nw, nf = {}, [], [], []

    def vert(a, b=None):
        k = a if b is None else (min(a, b), max(a, b))
        if k not in key:
            key[k] = len(nv)
            if b is None:
                nv.append(V[a]); nw.append(W[a])
            else:
                i, j = k; t = g[i] / (g[i] - g[j]); nv.append(V[i] * (1 - t) + V[j] * t); nw.append(W[i] * (1 - t) + W[j] * t)
        return key[k]
    for f in F:
        if all(g[i] <= 0 for i in f):
            continue
        q = []
        for a, b in zip(f, f[1:] + f[:1]):
            if g[a] > 0:
                q.append(vert(a))
            if (g[a] > 0) != (g[b] > 0):
                q.append(vert(a, b))
        q = [x for i, x in enumerate(q) if x != q[i - 1]]
        if len(q) >= 3:
            nf.append(tuple(q))
    return np.array(nv), nf, np.array(nw)


def vnormals(V, F):
    n = np.zeros_like(V)
    for f in F:
        p = V[list(f)]; c = np.cross(p[1] - p[0], p[2] - p[0]) + (np.cross(p[2] - p[0], p[3] - p[0]) if len(f) > 3 else 0)
        for i in f:
            n[i] += c
    return unit(n)


def seamed(pc, V, F, mat, W, u, v, per=1.0, tag=""):
    """add a mesh whose u (in turns, 0..1) runs round something: faces across the seam get their own points. per: length of one turn on the sheet"""
    key, nv, nw, uv, nf = {}, [], [], [], []
    for f in F:
        x = u[list(f)]; far = x.max() - x.min() > 0.5; g = []
        for i, a in zip(f, x):
            k = (i, bool(far and a < 0.5))
            if k not in key:
                key[k] = len(nv); nv.append(V[i]); nw.append(W[i]); uv.append(((a + k[1]) * per, v[i]))
            g.append(key[k])
        nf.append(g)
    pc.add(np.array(nv), nf, np.array(uv), mat, np.array(nw), tag=tag)


def surface(V, F, W):
    """hit(origin, direction) -> point, normal against the ray, weights"""
    V, F = np.asarray(V), [tuple(int(i) for i in f) for f in F]; bv = BVHTree.FromPolygons(V.tolist(), F)

    def hit(o, d):
        h = bv.ray_cast(Vector(o), Vector(unit(d)), 1.0)
        if h[0] is None:
            return None
        n = np.array(h[1]); n = n if n @ np.asarray(d, float) < 0 else -n; return np.array(h[0]), n, W[list(F[h[2]])].mean(0)
    return hit


def soft(q, s=1.5, closed=False):
    return np.column_stack([gaussian_filter1d(q[:, i], s, mode="wrap" if closed else "nearest") for i in range(q.shape[1])])


def eyelet(pc, p, n, w, r=0.0048):
    pc.torus(p + n * 0.0012, n, r, 0.0016, w, seg=12, ring=5, tag="eyelet")


# ================================================================ LEGS: skirt, underskirt, leggings
CREAM_HEM = lambda th: 0.186 + 0.007 * np.sin(np.radians(3 * th + 40)) + 0.006 * np.cos(np.radians(2 * th))
BLUE_HEM = lambda th: 0.268 + 0.009 * np.sin(np.radians(2 * th - 80)) + 0.006 * np.sin(np.radians(5 * th + 20))
ZTOP = 1.170


def amp(z):
    return np.interp(z, [0.18, 0.40, 0.65, 0.90, 1.05, 1.12, 1.165], [0.0185, 0.0175, 0.0145, 0.0118, 0.0088, 0.0050, 0.0015])


def lay(z):
    return np.interp(z, [0.2, 0.6, 0.9, 1.02, 1.11, 1.17], [0.012, 0.010, 0.015, 0.015, 0.008, -0.0010])


_z = np.arange(0.16, 1.241, 0.02); _t, _h = np.meshgrid(TH, _z); _r = skirtR(_t, _h) + lay(_h); _k = sstep(1.13, 1.08, _z)[:, None]
_r = np.maximum(_r, np.maximum.accumulate((_r * _k)[::-1], axis=0)[::-1]); _r = gaussian_filter1d(gaussian_filter1d(_r, 1.2, axis=0, mode="nearest"), 1.0, axis=1, mode="wrap")
hangR = ring_interp(_r, _z, TH)                                     # the skirt falls plumb from the belly, hips and seat, never back in toward the legs


def skirt_r(th, z):
    return hangR(th, z) + 2 * amp(z) * folds(th, z)


def outer(th, z):
    """beyond every fold: what hangs from the belt lies on this"""
    return hangR(th, z) + 2 * amp(z) * np.max([folds(np.asarray(th, float) + d, z) for d in (-9, -6, -3, 0, 3, 6, 9)], 0) + 0.002


def sW0(th, z):
    """start weights of the skirt: the halves follow their legs and share a middle strip, front and back"""
    th = np.asarray(th, float); z = np.asarray(z, float); th, z = np.broadcast_arrays(th, z); x = skirtR(th, z) * np.sin(np.radians(th))
    s = np.sin(np.pi / 2 * np.clip(x / np.interp(z, [0.2, 0.6, 0.9, 1.0], [0.105, 0.080, 0.060, 0.050]), -1, 1))[..., None]
    return skirtW(th, z, 1) * (1 + s) / 2 + skirtW(th, z, -1) * (1 - s) / 2


SIMB = ("Hips", "LeftUpLeg", "LeftLeg", "RightUpLeg", "RightLeg")


def _wfun(W, zs, th):
    f = ring_interp(W, zs, th); return lambda t, z: (lambda q: q / q.sum(-1, keepdims=True))(np.maximum(f(t, np.clip(z, zs[0], zs[-1])), 0))


def drape_weights(R, W0, z0, z1, slack, clips={"Run_03": 1.0, "Running": 1.0, "Walking": 2.0}, nv=34, nu=72, margin=0.010, lam=0.2, free=(1.05, 0.98), iters=40, stiff=0.6, grav=0.0025, hard=300.0, its=1200, back=0.3, calm=0.0, store=None):
    """R(th, z) radius, W0(th, z) start weights. Drapes a coarse skirt over the running legs (rest lengths of the cloth are slack(z) times the smooth ones round the body: the folds),
    then finds for every point the leg and hip weights that come nearest to it in all frames. Returns W(th, z)"""
    th = np.arange(nu) / nu * 360 - 180; zs = np.linspace(z0, z1, nv); Z, T = np.meshgrid(zs, th, indexing="ij"); P = pol(T, Z, R(T, Z)); w0 = W0(T, Z); n = nv * nu
    if store and os.path.exists(store):
        q = np.load(store)
        if q["P"].shape == P.shape and np.abs(q["P"] - P).max() < 1e-6:
            log("skirt weights from", store); return _wfun(q["W"].astype(float).reshape(nv, nu, NB), zs, th)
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
                    e = np.roll(X, -1, 1) - X; d = np.linalg.norm(e, axis=2); g = (np.clip(d - Lu, 0, None) + 0.3 * np.clip(d - 0.55 * Lu, None, 0)) / np.maximum(d, 1e-6) * 0.5 * stiff; e = e * g[..., None]; X = X + e - np.roll(e, 1, 1)
                    for i in range(nv - 2, -1, -1):                 # the cloth never gets longer: from the hips down, each row follows the one above it
                        if pin[i, 0, 0] < 1:
                            e = X[i] - X[i + 1]; q = np.linalg.norm(e, axis=1); X[i] = X[i + 1] + e * (np.clip(q, 0.93 * Lv[i], Lv[i]) / np.maximum(q, 1e-6))[:, None]
                    X = X * (1 - pin) + L * pin
                X = X * (1 - 0.15 * (1 - pin)) + smooth_grid(X, 1, wrap=True) * 0.15 * (1 - pin)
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
            nb = (lambda q: np.roll(q, 1, 1) + np.roll(q, -1, 1) + np.concatenate([q[1:], q[-1:]]) + np.concatenate([q[:1], q[:-1]]) - 4 * q)(y.reshape(nv, nu, -1)).reshape(n, -1)
            g = np.einsum("nbc,nc->nb", AA, y) - Ab - lam * nb; w1 = simplex(y - g / Lc[:, None]); w1 = wi * keep + w1 * (1 - keep); t1 = (1 + np.sqrt(1 + 4 * t0 * t0)) / 2; y = w1 + (t0 - 1) / t1 * (w1 - w); w, t0 = w1, t1
        X = np.einsum("nfbi,nb->nfi", A, w); sink = gn - (X * N_).sum(2); act = (sink > 0) * 1.0
        log(f"fit {outer}: rms {np.sqrt(((X - G_) ** 2).sum(2).mean()) * 100:.2f} cm, sunk > 1 cm {((sink > 0.01) & ct).sum()} of {ct.sum()}, deepest {(sink * ct).max() * 100:.1f} cm")
    W = np.zeros((n, NB)); W[:, bi] = w; W = w0.reshape(n, NB) * keep + W * (1 - keep)
    if calm:                                                        # an even hem: near it neighbours move almost alike
        q = W.reshape(nv, nu, NB); G2 = gaussian_filter1d(gaussian_filter1d(q, 1.5, axis=0, mode="nearest"), calm, axis=1, mode="wrap"); W = (q + (G2 - q) * sstep(0.50, 0.18, Z)[..., None]).reshape(n, NB)
    if store:
        np.savez_compressed(store, P=P, W=W.astype(np.float32))
    return _wfun(W.reshape(nv, nu, NB), zs, th)


_SW = []


def sW(th, z):
    """weights of the skirt and of all that hangs on it: a cloth draped over the legs in the run and the walk"""
    if not _SW:
        ip = lambda xs, ys: (lambda x: np.interp(x, xs, ys)); _SW.append(drape_weights(lambda t, z_: hangR(t, z_) + 0.9 * amp(z_), sW0, 0.165, ZTOP, ip([0.14, 0.6, 1.0, 1.1], [1.25, 1.20, 1.06, 1.0]), calm=3.0, store=f"{ART}/common_2/source/skirt_weights.npz"))
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); return _SW[0](th, z)


def sk_uv(th_turns, z, cream=False):
    v = (z - SHEET["cream"][0]) / SHEET["tot"] if cream else SHEET["split"] + (z - SHEET["blue"][0]) / SHEET["tot"]
    return np.dstack([th_turns, v])


def waist_ring(z, off, n=None):
    """level ring round the waist, off metres along its own normal: P, outward, weights, theta"""
    n = n or (180 if not FAST else 110); T = np.arange(n) / n * 360 - 180; r = np.max([hipR(T, np.full(n, z + d)) for d in (-0.018, 0, 0.018)], 0); r = np.maximum(gaussian_filter1d(r, 2.0, mode="wrap"), r); r = gaussian_filter1d(r, 1.5, mode="wrap")
    P = pol(T, np.full(n, float(z)), r); o = unit(np.cross(np.roll(P, -1, 0) - np.roll(P, 1, 0), UP)); o = o if (o * radial(T)).sum() > 0 else -o
    return P + o * off, o, hipW(T, np.full(n, float(z))), T


def leg_turns(V):
    """round each leg's own middle, seam inside"""
    x = np.interp(V[:, 2], [0.10, 0.60, 1.10], [0.156, 0.119, 0.100]); y = np.interp(V[:, 2], [0.10, 0.60, 1.10], [-0.030, -0.045, -0.070]); s = np.where(V[:, 0] >= 0, 1, -1)
    return np.arctan2(-s * (V[:, 1] - y) * 0 + (V[:, 1] - y), np.abs(V[:, 0]) - x)


def legs():
    pc = Piece(f"{SX}_legs_{OUTFIT}")
    # leggings: at rest they are hidden by the skirts, in the run they show in place of the skin
    uv = lambda V: np.column_stack([(leg_turns(V) / (2 * np.pi) + 0.5) * 0.45, V[:, 2]])
    skin_layer(pc, "wool2", lambda V: (V[:, 2] > 0.13) & (V[:, 2] < 1.19) & (body.arm_w < 0.02), [((0, 0, 1.168), (0, 0, 1)), ((0, 0, 0.212), (0, 0, -1))], lift=0.004, smooth=3, extra=run_extra(0.0045, 0.0045, 0.011), uv=uv, period=0.45, tag="leggings")
    nu, nv = (400, 100) if not FAST else (300, 64); T = np.arange(nu) / nu * 360 - 180; v = np.linspace(0, 1, nv); V, Th = np.meshgrid(v, T, indexing="ij")
    zl = CREAM_HEM(T); Z = zl[None] + (ZTOP - zl)[None] * V; P = pol(Th, Z, skirt_r(Th, Z))
    c = Cloth("skirt", P, None, SKS, sW(Th, Z), wrap=True, margin=0.010, weight_fix=0.25, pin_curve=sstep(1.165, 1.06, Z[:, 0])); c.hidden = True; c.sigma = 4.0
    c.max_off = (0.012 - 0.008 * FRONT(Th))[..., None]                                                                                   # the front keeps its plumb fall

    def trim(p):
        k = sstep(0.80, 0.55, Z)[..., None]; W = gaussian_filter1d(gaussian_filter1d(c.W, 1.5, axis=0, mode="nearest"), nu / 360 * 5.0, axis=1, mode="wrap"); W2 = gaussian_filter1d(gaussian_filter1d(c.W, 3.0, axis=0, mode="nearest"), nu / 360 * 14.0, axis=1, mode="wrap"); c.W = c.W * (1 - k) + W * k; k = sstep(0.58, 0.36, Z)[..., None]; c.W = c.W * (1 - k) + W2 * k      # the solver's local pushes would crumple the hem
        fu = np.broadcast_to(np.arange(nu)[None], (1, nu)).astype(float); row = lambda z: (z - zl) / (ZTOP - zl) * (nv - 1); tu = np.arange(nu + 1) / nu
        def tube(name, za, zb, rows, off, cream):
            zz = za[None] + (zb - za)[None] * np.linspace(0, 1, rows)[:, None]; fv = row(zz); FU = np.broadcast_to(fu, fv.shape); q = c.at(fv, FU)
            if off is not None:
                q = q + c.at(fv, FU, off)
            o = Cloth(name, q, sk_uv(np.broadcast_to(tu, (rows, nu + 1)), np.concatenate([zz, zz[:, :1]], 1), cream), SKS, c.at(fv, FU, c.W), wrap=True); p.cloth(o); return o
        inner = smooth_grid(run_offset(c, 0.007), 6, wrap=True)
        b = tube("blue", BLUE_HEM(T), np.full(nu, ZTOP), 92 if not FAST else 58, None, False)
        w = tube("cream", CREAM_HEM(T), np.full(nu, 0.302), 14 if not FAST else 9, -1.25 * inner, True)
        fr = dict(step=0.0050 if not FAST else 0.0065)
        ragged_hem(p, b, "hem", depth=0.010, tear=0.40, seed=4, **fr); ragged_hem(p, w, "hem", depth=0.014, tear=0.30, seed=9, **fr)
        # the apron's edge at each side, seen from behind: it lies on the skirt and moves with it
        out = run_offset(c, 0.004); m = 48 if not FAST else 32
        for s in (1, -1):
            zz = np.linspace(0.292, 1.140, m)[:, None] * np.ones(9); t0 = np.interp(zz[:, 0], [0.3, 1.0, 1.17], [97, 97, 98])[:, None]; wd = np.interp(zz[:, 0], [0.3, 0.9, 1.17], [9.5, 11.0, 13.0])[:, None]; A = np.linspace(0, 1, 9)[None] * np.ones((m, 1))
            FU = ((s * (t0 + wd * A) + 180) / 360 * nu) % nu; fv = (zz - np.interp(FU, np.arange(nu), zl)) / (ZTOP - np.interp(FU, np.arange(nu), zl)) * (nv - 1)
            q = c.at(fv, FU) + c.at(fv, FU, out) * ((1 + 0.9 * sstep(0.42, 0.50, A)) * np.interp(zz, [1.10, 1.135], [1, 0.40]))[..., None]
            o = Cloth("apron_edge", q, np.dstack([A * 0.055 * 4, zz * 4]), "linen", c.at(fv, FU, c.W)); p.cloth(o); n = outward(o)
            for j in (0, 4, -1):
                p.ribbon(o.P[:-1, j] + n[:-1, j] * 0.0006, n[:-1, j], o.W[:-1, j], 0.0055, 0.0030, "bind", "linen", seg=6, tag="apron_hem")
            ragged_hem(p, o, "hem", depth=0.012, tear=0.05, seed=20 + s, step=0.005)
        # its tie lies on the skirt just below the waistband
        zz = np.linspace(0.74, 1.160, 44)[:, None] * np.ones(nu); FU = np.broadcast_to(fu, zz.shape); fv = row(zz); q = c.at(fv, FU); r = np.hypot(q[..., 0], q[..., 1] - cy(q[..., 2])); r = gaussian_filter1d(maximum_filter1d(r, int(nu * 14 / 360), axis=1, mode="wrap"), nu * 5 / 360, axis=1, mode="wrap")
        apron_tie(p, ring_interp(r, zz[:, 0], T), _wfun(c.at(fv, FU, c.W), zz[:, 0], T))
    CLOTHS.append((pc, c, trim))
    # waistband
    rows = [waist_ring(z, 0.0105) for z in np.linspace(1.161, 1.203, 6)]; q = np.stack([r[0] for r in rows]); n = len(rows[0][3])
    wb = Cloth("waistband", q, sk_uv(np.broadcast_to(np.arange(n + 1) / n, (6, n + 1)), np.linspace(1.161, 1.203, 6)[:, None] * np.ones(n + 1)), SKS, np.stack([r[2] for r in rows]), wrap=True); pc.cloth(wb)
    for i in (0, -1):
        pc.ribbon(q[i] + rows[i][1] * (0.0018 if i == 0 else 0.0), rows[i][1], rows[i][2], 0.0050, 0.0035, "blue_b", SKS, seg=6, closed=True, tag="band_edge")
    return pc


ROW["blue_b"] = (0.900, 0.905, 0.0055)          # on both blue sheets a clean strip


# ================================================================ CHEST
NECK = dict(half=0.123, front=0.176, back=0.066)
GAP = {1: lambda z: np.interp(z, [1.17, 1.30, 1.44], [0.0022, 0.0040, 0.0080]), -1: lambda z: np.interp(z, [1.17, 1.35, 1.55], [0.0018, 0.0028, 0.0034])}      # half opening, front and back
YC = -0.022                                                          # crest of the shoulders


def neck_field(V, half, front, back, top=1.620):
    """positive below the neckline: a U in front, a shallow one behind"""
    d = front + (back - front) * sstep(-0.075, -0.005, V[:, 1]); h = np.clip(top - V[:, 2], 0, None) / d; r = (np.abs(V[:, 0]) / half) ** 2.6 + h ** 2.4
    return np.where(V[:, 2] > top, -1.0 + 0 * r, r - 1)


def chest():
    pc = Piece(f"{SX}_chest_{OUTFIT}")
    zs = np.arange(1.15, 1.575, 0.01); th = np.arange(-180, 180, 3.0); shell = torso_shell(1.15, 1.57); R = shell(*np.meshgrid(th, zs)[::1])
    G = gaussian_filter(np.pad(R, ((0, 0), (12, 12)), mode="wrap"), (4.0, 1.8), mode="nearest")[:, 12:-12]; G = G + 0.8 * gaussian_filter(np.clip(R - G, 0, None), (5, 3), mode="nearest"); smoothR = ring_interp(G, zs, th)

    def fitted(V, lift):
        """bridge the cleavage and the edge of the underwear: out to the smooth shell"""
        t = angle_of(V); r = np.hypot(V[:, 0], V[:, 1] - cy(V[:, 2])); k = sstep(1.535, 1.485, V[:, 2]) * np.where(V[:, 2] > 1.40, sstep(0.168, 0.135, np.abs(V[:, 0])), 1.0) * sstep(1.16, 1.24, V[:, 2])
        need = np.clip(smoothR(t, V[:, 2]) + lift - r, 0, 0.05) * k; return V + radial(t) * need[:, None]

    # chemise: seen at the neck and through the lacing
    V, N, F, W = region(lambda V: (V[:, 2] > 1.13) & (V[:, 2] < 1.66) & (body.arm_w < 0.6), 4)
    a = np.arctan2(V[:, 0], -(V[:, 1] - YC)); near = sstep(1.42, 1.52, V[:, 2]); V = fitted(V + N * (0.0035 + 0.0010 * near * (1 + pipe(52 * a, 0.1)))[:, None], 0.0032)
    V, F, W = clip(V, F, V[:, 2] - 1.172, W); g = neck_field(V, 0.104, 0.113, 0.047); V, F, W = clip(V, F, g, W)
    parts = []
    for s in (1, -1):                                               # the slit is cut half by half, exactly
        v, f, w = clip(V, F, V[:, 0] * s + 1e-6, W); f_ = v[:, 1] < YC; v, f, w = clip(v, f, np.where(f_, v[:, 0] * s - np.interp(v[:, 2], [1.430, 1.520], [-0.002, 0.021]), 1.0), w)
        v, f, w = clip(v, f, np.maximum(v[:, 2] - 1.405, 0.040 - np.abs(v[:, 0])), w); parts.append((v, f, w))
    for v, f, w in parts:
        tl = tile("linen"); fr = np.where(v[:, 1] < YC, 1, -1); pc.add(v, f, np.column_stack([v[:, 0] * tl, (v[:, 2] - fr * 0.6 * np.clip(v[:, 2] - 1.5, 0, 1)) * tl]), "linen", w, tag="chemise")
        n = vnormals(v, f); l = np.array(loops(f)[0]); ok = (neck_field(v[l], 0.104, 0.113, 0.047) < 0.03) | ((v[l][:, 2] > 1.440) & (v[l][:, 1] < YC) & (np.abs(v[l][:, 0]) < 0.024)); i0 = int(np.argmax(~ok)); l = np.roll(l, -i0); ok = np.roll(ok, -i0)
        q = l[ok]; p, o, x = resample(v[q], 60 if not FAST else 40, n[q], w[q]); p = soft(p, 0.7); o = unit(soft(o, 2)); pc.ribbon(p + o * 0.0012, o, x, 0.0085, 0.0034, "bind", "linen", seg=8, tag="chemise_edge")

    # bodice and sleeves, one surface, cut apart at the armhole for their textures
    V, N, F, W = region(lambda V: (V[:, 2] > 1.13) & (V[:, 2] < 1.66) & (np.abs(V[:, 0]) < 0.54), 14)
    hole = lambda V: 0.148 + 0.030 * sstep(1.47, 1.585, V[:, 2]); ax = np.abs(V[:, 0]); e = ax - hole(V); an = np.arctan2(V[:, 1] + 0.022, V[:, 2] - 1.515); under = 0.5 - 0.5 * np.cos(an); arm = sstep(-0.004, 0.022, e)
    seam = np.exp(-(e / 0.0055) ** 2); crook = np.exp(-((ax - 0.43) / 0.055) ** 2)
    folds = 0.0030 * np.sin(62 * ax + 1.6 * np.cos(an - 0.6)) * crook + 0.0018 * np.sin(95 * ax + 2.5 * np.sin(an) + 1) * sstep(0.24, 0.40, ax) + 0.0020 * pipe(16 * an, 0.1) * np.exp(-((e - 0.016) / 0.020) ** 2) * (1 - under) + 0.0022 * np.sin(38 * ax - 2.2 * np.cos(an) + 2)
    lift = 0.0078 + arm * (0.0045 + 0.0055 * under * sstep(0.02, 0.08, e) + folds * sstep(0.478, 0.440, ax) - 0.0045 * sstep(0.440, 0.475, ax)) - 0.0024 * seam * (1 - 0.5 * under); lift = lift * (1 - 0.30 * sstep(1.215, 1.165, V[:, 2]) * (ax < 0.3)); V = fitted(V + N * lift[:, None], 0.0076)
    d, n, _q = B.signed(body.bvh, V); V = V + n * np.clip(0.0060 - d, 0, 0.02)[:, None]                                                    # the long smoothing drew it in here and there
    V, F, W = clip(V, F, V[:, 2] - 1.166, W); V, F, W = clip(V, F, 0.488 - np.abs(V[:, 0]), W); g = neck_field(V, **NECK)
    Vn, Fn, Wn = clip(V, F, g, W); Nn = vnormals(Vn, Fn); nk = np.array(next(l for l in loops(Fn) if Vn[l][:, 2].min() > 1.40 and np.abs(Vn[l][:, 0]).max() < 0.15))
    from scipy.spatial import cKDTree
    line = resample(np.vstack([Vn[nk], Vn[nk][:1]]), 400)[0]; dist = cKDTree(line).query(Vn)[0]; Vb, Fb, Wb = clip(Vn, Fn, dist - 0.0108, Wn); Nb = vnormals(Vb, Fb)
    bl = np.array(next(l for l in loops(Fb) if Vb[l][:, 2].min() > 1.38 and np.abs(Vb[l][:, 0]).max() < 0.17)); hits = []
    for s in (1, -1):
        v, f, w = clip(Vn, Fn, Vn[:, 0] * s - np.where(Vn[:, 1] < YC, GAP[1](Vn[:, 2]), GAP[-1](Vn[:, 2])), Wn); n = vnormals(v, f); hits.append((v, f, w))
        l = np.array(max((l for l in loops(f)), key=lambda l: np.ptp(v[l][:, 2]) + (np.abs(v[l][:, 0]).max() < 0.25))); m = int(1.55 / 0.010); p, o, x = resample(np.vstack([v[l], v[l][:1]]), m, np.vstack([n[l], n[l][:1]]), np.vstack([w[l], w[l][:1]]))
        pc.ribbon(p[:-1], unit(o[:-1]), x[:-1], 0.0052, 0.0036, "blue_b", SKS, seg=6, closed=True, tag="bodice_edge")
        e = np.abs(v[:, 0]) - hole(v); k0, k1 = BO["v"]
        vb, fb, wb = clip(v, f, -e, w); vs, fs, ws = clip(v, f, e, w)
        # bodice: angle round the trunk below, spread over the shoulders above
        key, nv, nw, uv, nf = {}, [], [], [], []
        for q in fb:
            sd = 1 if vb[list(q)][:, 1].mean() < YC else -1; r = []
            for i in q:
                kk = (i, sd)
                if kk not in key:
                    pt = vb[i]; t = np.degrees(np.arctan2(pt[0], -(pt[1] - cy(pt[2])))); fl = np.degrees(np.arcsin(np.clip(pt[0] / 0.195, -1, 1))); fl = fl if sd > 0 else np.sign(pt[0]) * 180 - fl; b = float(sstep(1.36, 1.47, pt[2])); t = t * (1 - b) + fl * b
                    h = pt[2] if pt[2] < 1.45 else 1.45 + 0.125 * np.arctan2(pt[2] - 1.45, max(sd * (YC - pt[1]) + 0.035, 1e-3)); key[kk] = len(nv); nv.append(pt); nw.append(wb[i]); uv.append((t / 360 + 0.5, 0.5 * (h - k0) / (k1 - k0)))
                r.append(key[kk])
            nf.append(r)
        pc.add(np.array(nv), nf, np.array(uv), BOD, np.array(nw), tag="bodice")
        a = np.arctan2(vs[:, 1] + 0.024, vs[:, 2] - 1.513) / (2 * np.pi) + 0.5; seamed(pc, vs, fs, BOD, ws, a, 0.5 + 0.5 * (np.abs(vs[:, 0]) - BO["x"][0]) / (BO["x"][1] - BO["x"][0]), 0.5, "sleeve")
        # ochre binding of the neckline, open in front and behind
        q = np.vstack([Vb[bl], Vb[bl][:1]]); p, o, x = resample(q, 300, np.vstack([Nb[bl], Nb[bl][:1]]), np.vstack([Wb[bl], Wb[bl][:1]])); p, o, x = p[:-1], unit(o[:-1]), x[:-1]
        ok = p[:, 0] * s > np.where(p[:, 1] < YC, 0.0062, 0.0030); i0 = int(np.argmax(~ok)); ok = np.roll(ok, -i0); p, o, x = (np.roll(y, -i0, 0)[ok] for y in (p, o, x)); p, o, x = resample(soft(p, 2), 60 if not FAST else 44, soft(o, 4), x); o = unit(o)
        pc.ribbon(p + o * 0.0016, o, x, 0.0255, 0.0042, "ochre", "wool", seg=10, flat=True, tag="neck_band")
        for sd in (-0.0112, 0.0112):
            b = unit(np.cross(unit(np.gradient(p, axis=0)), o)); pc.ribbon(p + o * 0.0036 + b * sd, o, x, 0.0022, 0.0016, "bind", "linen", seg=5, tag="stitching")
        # turned-back cuff
        cf = limb_grid("cuff", "arm", s, lambda p: 0.466 + 0.006 * np.sin(np.radians(p * 2 + 30)), lambda p: 0.536 + 0.007 * np.sin(np.radians(p + 60)), lambda v, p: 0.0185 + 0.0030 * np.sin(np.pi * v) + 0.0016 * np.sin(np.radians(5 * p) + 6 * v) + 0.0022 * np.sin(9 * v + np.radians(2 * p)), "linen", nv=14, nu=60)
        plate(pc, cf, 0.0050); n = outward(cf); ij = 0.62 * (cf.P.shape[0] - 1); nuu = cf.P.shape[1]; k = np.arange(nuu).astype(float); fv = np.full(nuu, ij) + 1.0 * np.sin(k / nuu * 2 * np.pi)
        pc.ribbon(cf.at(fv, k) + cf.at(fv, k, n) * 0.0008, cf.at(fv, k, n), cf.at(fv, k, cf.W), 0.0050, 0.0040, "bind", "linen", seg=6, closed=True, tag="cuff_fold")
    # lacing
    A, Bm = hits; vv = np.vstack([A[0], Bm[0]]); ff = list(A[1]) + [tuple(i + len(A[0]) for i in f) for f in Bm[1]]; hit = surface(vv, ff, np.vstack([A[2], Bm[2]]))
    at = lambda x, z, fr: hit((x, -0.45 * fr, z), (0, fr, 0))

    def lace(a, b, lift, fr):
        u = np.linspace(0, 1, 9)[:, None]; q = a[0] * (1 - u) + b[0] * u + unit(a[1] + b[1]) * (0.0014 + lift * np.sin(np.pi * u)); pc.ribbon(q, unit(a[1] + b[1]), a[2] * (1 - u) + b[2] * u, 0.0054, 0.0038, "thong", "leather", seg=6, tag="lace")
    for fr, z0, z1, nn, hw in ((1, 1.418, 1.222, 7, 0.0185), (-1, 1.532, 1.222, 9, 0.0195)):
        zz = np.linspace(z0, z1, nn); E = {s: [at(s * hw, z, fr) for z in zz] for s in (1, -1)}
        for s in (1, -1):
            for p, n, w in E[s]:
                eyelet(pc, p, n, w)
        for i in range(nn - 1):
            lace(E[1][i], E[-1][i + 1], 0.0050, fr); lace(E[-1][i], E[1][i + 1], 0.0024, fr)
        lace(E[1][-1], E[-1][-1], 0.0030, fr); lace(E[1][0], E[-1][0], 0.0030, fr)
        if fr == 1:                                                 # bow at the top of the front lacing
            c0 = E[1][0]; mid = (E[1][0][0] + E[-1][0][0]) / 2; w = (E[1][0][2] + E[-1][0][2]) / 2; f0 = lambda x, z: at(x if abs(x) > 0.009 else (0.009 if x >= 0 else -0.009), z, 1)
            def lay_on(pts, lift):
                h = [f0(x, z) for x, z in pts]; P = np.array([[x, q[0][1], z] for (x, z), q in zip(pts, h)]); O = np.array([q[1] for q in h]); return soft(P, 1.0) + O * np.asarray(lift)[:, None], O
            pc.bead(mid + unit(c0[1] * [0, 1, 1]) * 0.0065, [1.0, 0, 0], 0.0055, 0.0065, w, "strap", tag="knot")
            for s in (1, -1):
                t = np.linspace(0, 1, 16); an = np.pi * 2 * t; lx = s * (0.003 + 0.0165 * (1 - np.cos(an)) * 0.5 + 0.0105 * np.sin(an) * np.sin(np.pi * t)); lz = mid[2] - 0.046 * np.sin(np.pi * t) ** 0.8
                P, O = lay_on(list(zip(lx, lz)), 0.0060 + 0.003 * np.sin(np.pi * t)); pc.ribbon(P, O, w, 0.0044, 0.0038, "thong", "leather", seg=6, tag="bow")
                t = np.linspace(0, 1, 12); P, O = lay_on(list(zip(s * (0.003 + 0.0135 * t ** 0.7 + 0.002 * np.sin(6 * t)), mid[2] - (0.084 if s > 0 else 0.092) * t)), 0.0070 - 0.001 * t); pc.ribbon(P, O, w, 0.0044, 0.0038, "thong", "leather", seg=6, tag="bow")
    return pc


# ================================================================ WAIST
def waist():
    pc = Piece(f"{SX}_waist_{OUTFIT}"); BW = 0.042; P0, O0, W0, T0_ = waist_ring(WAIST, 0.0, 240)

    def ring_at(t, off):
        f = ((np.atleast_1d(np.asarray(t, float)) + 180) % 360) / 360 * 240; i = f.astype(int) % 240; a = (f - np.floor(f))[:, None]; j = (i + 1) % 240; o = unit(O0[i] * (1 - a) + O0[j] * a); return P0[i] * (1 - a) + P0[j] * a + o * np.reshape(off, (-1, 1)), o, W0[i] * (1 - a) + W0[j] * a
    # leather all the way round, its seam behind the buckle
    n = 200 if not FAST else 128; p, o, w = ring_at(np.arange(n) / n * 360 + 6, 0.0165); pc.ribbon(p, o, w, BW, 0.0048, "belt2", "leather", seg=10, flat=True, closed=True, tag="belt")
    p, o, w = ring_at([0.0], 0.0195); al = np.array([1.0, 0, 0]); buckle(pc, p[0], o[0], al, w[0], 0.043)
    for t in (-19, -29, -39):
        q, n, x = ring_at([t], 0.0190); eyelet(pc, q[0] - n[0] * 0.001, n[0], x[0], 0.0036)
    # the end of the belt: through the buckle, slanting past the keeper, and down in front of the thigh
    T = np.linspace(3, 40, 16); p, o, w = ring_at(T, np.linspace(0.0225, 0.0262, 16)); p[:, 2] -= 0.024 * np.linspace(0, 1, 16) ** 1.6; pc.ribbon(p, o, w, BW * 0.95, 0.0046, "belt2", "leather", seg=10, flat=True, tag="belt_end", taper=[1, 1, 1, 1, 1, 1, 1, 1, 0.93, 0.25])
    for i in (6, 9):
        eyelet(pc, p[i] + o[i] * 0.0022, o[i], w[i], 0.0036)
    q, n, x = ring_at([21], 0.0305); pc.ribbon(np.array([q[0] + UP * k * BW - n[0] * 0.012 * max(0, abs(k) - 0.55) / 0.12 for k in np.linspace(-0.66, 0.66, 9)]), n[0], x[0], 0.027, 0.0040, "narrow", "leather", flat=True, tag="keeper")
    th = 19.0; zz = np.linspace(WAIST - 0.012, 0.800, 34); beltr = float(np.hypot(*(ring_at([th], 0.0205)[0][0, :2] - [0, cy(WAIST)]))); r = np.maximum(outer(th, np.minimum(zz, 1.16)) + 0.0045, beltr * (zz > 1.15)); r = gaussian_filter1d(np.maximum.accumulate(r), 1.5, mode="nearest")
    P = pol(np.full(34, th), zz, r); O = unit(radial(np.full(34, th)) + UP * 0.05); W = sW(np.full(34, th), zz); pc.ribbon(P, O, W, 0.0370, 0.0044, "belt2", "leather", seg=10, flat=True, tag="tongue", taper=[1] * 16 + [0.97, 0.40])
    for i in range(5):
        j = 8 + 3 * i; eyelet(pc, P[j] + O[j] * 0.0020, O[j], W[j], 0.0036)
    pc.ribbon(P[-5:] + O[-5:] * 0.0006, O[-5:], W[-5:], 0.0385, 0.0060, "plain", seg=10, flat=True, tag="tip", taper=[1, 1, 1, 0.86, 0.42])

    # what hangs from the belt goes with the skirt under it, each thing in one piece
    def hanger(t, z_end, width, rmin=0.0):
        """a doubled strap over the belt, riveted below it, falling to z_end: its last point, outward, weights"""
        q, n, x = ring_at([t], 0.0235); n = n[0]; z = np.array([WAIST + 0.0225, WAIST + 0.0245, WAIST + 0.019, WAIST, WAIST - 0.022, WAIST - 0.040, z_end]); rr = np.hypot(q[0, 0], q[0, 1] - cy(WAIST)); d = np.array([-0.011, -0.004, 0.001, 0.0015, 0.001, 0, 0]); rad = rr + d; low = z < WAIST - 0.03; rad[low] = np.maximum(outer(t, z[low]) + 0.006, rmin)
        p = pol(np.full(7, float(t)), z, rad); k = sstep(1.17, 1.10, z)[:, None]; W = x * (1 - k) + sW(t, z_end) * k; p, W = resample(p, 16, W); pc.ribbon(p, radial(np.full(16, float(t))), W, width, 0.0042, "narrow", "leather", flat=True, tag="hanger")
        rivets(pc, [p[-5] + n * 0.0022], [n], [W[-5]], 0.0042); return p[-1], n, W[-1]
    pt = -60.0; pw = sW(pt, 1.05); zt, zl = 1.140, 0.985; r0, r1 = float(outer(pt, zt)) + 0.005, float(outer(pt, zl)) + 0.004            # the bag leans on the slope of the hip
    pn = radial(np.array([pt + 3]))[0]; lean = np.arctan2(r1 - r0, zt - zl); up = unit(UP * np.cos(lean) - pn * np.sin(lean)); po = unit(pn * np.cos(lean) + UP * np.sin(lean))
    for t in (-72, -50):
        hanger(t, 1.122, 0.021)
    satchel(pc, pol(np.array([pt]), np.array([zt]), np.array([r0]))[0], po, up, pw)
    kt = 47.0; e, n, w = hanger(kt, 1.092, 0.022, float(outer(kt, 1.05)) + 0.010); kw = sW(kt, 1.02); keys(pc, e + n * 0.003, radial(np.array([kt]))[0], kw)
    return pc


def satchel(pc, p, o, up, w, width=0.132, height=0.158, depth=0.046):
    """round-bottomed belt bag with a flap and a small buckled strap; p = the top middle of its back"""
    s = np.cross(up, o); nv, nu = (20, 44) if not FAST else (15, 30); A = np.arange(nu) / nu * 2 * np.pi; V = np.linspace(0, 1, nv); sq = lambda x, e: np.sign(x) * np.abs(x) ** e; W = np.broadcast_to(w, (nv, nu, NB)).copy()
    g = PchipInterpolator([0, 0.03, 0.12, 0.30, 0.55, 0.85, 1], [0.35, 0.62, 0.86, 0.985, 1.0, 0.92, 0.84])(V); d = PchipInterpolator([0, 0.03, 0.12, 0.35, 0.8, 1], [0.30, 0.60, 0.90, 1.0, 0.86, 0.62])(V)
    Q = p + s * (sq(np.cos(A), 0.55)[None] * g[:, None] * width / 2)[..., None] + o * ((sq(np.sin(A), 0.60)[None] * d[:, None] * 0.5 + 0.5) * depth)[..., None] + up * ((V - 1) * height)[:, None, None]
    pc.cloth(Cloth("bag", Q, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 0.72, (nv, nu + 1)), np.broadcast_to(V[:, None] * height * 2, (nv, nu + 1))]), "leather", W, wrap=True)); pc.add(Q[0], [tuple(range(nu))], (Q[0] @ np.stack([s, o]).T) * 2, "leather", w, tag="bag_foot")
    j0, j1 = int(round(nu * 0.115)), int(round(nu * 0.385)); L = np.vstack([Q[::-1, j0], Q[:, j1]]); L = soft(L, 1.0); N = unit(o * 0.75 + unit(L - L.mean(0)) * 0.7); pc.ribbon(L + N * 0.0006, N, w, 0.0062, 0.0050, "welt", "leather2", seg=6, tag="welt")
    m, k = (16, 15) if not FAST else (12, 11); T, Bq = np.meshgrid(np.linspace(0, 1, m), np.linspace(-1, 1, k), indexing="ij"); y = np.clip(T / 0.28, 0, 1); fall = np.clip((T - 0.28) / 0.72, 0, 1)
    z = 0.009 * np.sin(np.pi * y / 2) - 0.004 * np.abs(Bq) ** 3 - fall * height * 0.60 * (1 - 0.30 * np.abs(Bq) ** 3.2); Y = y * depth * 1.10 + 0.002 + 0.005 * np.sin(np.pi * fall * 0.9) * (1 - Bq ** 4) - 0.004 * np.abs(Bq) ** 6
    X = Bq * width / 2 * np.interp(T, [0, 0.28, 0.7, 1], [0.93, 0.99, 1.04, 0.90]); q = p + s * X[..., None] + o * Y[..., None] + up * z[..., None]; c = Cloth("flap", q, np.dstack([X * 2 + 0.3, T * 0.32 + 0.45]), "leather", np.broadcast_to(w, (m, k, NB)).copy()); N = c.normals(); c.N = N if (N * o).sum() > 0 else -N; plate(pc, c, 0.0032)
    e = np.vstack([q[int(m * 0.35):, 0], q[-1, 1:-1], q[int(m * 0.35):, -1][::-1]]); en = np.vstack([c.N[int(m * 0.35):, 0], c.N[-1, 1:-1], c.N[int(m * 0.35):, -1][::-1]]); pc.ribbon(e + en * 0.0004, en, w, 0.0050, 0.0036, "welt", "leather2", seg=6, tag="flap_edge")
    mid = q[:, k // 2]; zt = np.array([-0.050, -0.070, -0.090, -0.104, -0.120, -0.134]); mu = (mid[::-1] - p) @ up; fz = lambda z: np.interp(z, mu, (mid[::-1] - p) @ o) if z > mu[0] else depth * 1.02
    sp = np.array([p + o * (fz(z) + 0.004) + up * z + s * 0.004 * (i / 5) for i, z in enumerate(zt)]); sp = soft(sp, 0.6); pc.ribbon(resample(sp, 14)[0], o, w, 0.017, 0.0036, "narrow", "leather2", flat=True, tag="bag_strap", taper=[0.9, 1, 1, 1, 1, 1, 1, 0.45])
    buckle(pc, sp[3] + o * 0.002, o, -up, w, 0.0185); rivets(pc, [sp[0] + o * 0.002 - up * 0.005], [o], [w], 0.0032)


def keys(pc, p, o, w):
    """iron ring with two old keys"""
    s = np.cross(UP, o); R = 0.0215; c = p + DOWN * (R - 0.004) + o * 0.002; pc.torus(c, o, R, 0.0024, w, seg=24, ring=6, tag="key_ring")
    for k, tilt, L, off in ((-1, -0.05, 0.088, 0.0045), (1, 0.13, 0.078, -0.0005)):
        d = unit(DOWN + s * tilt * 1.0); b = np.cross(o, d); t = c + DOWN * R * 0.92 + s * 0.0085 * k + o * off; m = t + d * 0.0095; pc.torus(m, o, 0.0098, 0.0027, w, seg=16, ring=6, stretch=(d, 1.08), tag="key_bow")
        a = m + d * 0.0115; pc.bead(a + d * 0.004, d, 0.0062, 0.0035, w, "plain", tag="key"); pc.bead(a + d * 0.011, d, 0.0052, 0.0025, w, "plain", tag="key")
        u = np.linspace(0, 1, 8)[:, None]; pc.ribbon(a + d * L * u, o, w, 0.0072, 0.0072, "plain", seg=8, tag="key_shaft")
        for z, l in ((0.94, 0.019), (0.80, 0.017)):
            q = a + d * L * z; pc.ribbon(q + b * k * l * u, o, w, 0.0095, 0.0048, "plain", seg=8, flat=True, tag="key_bit")
        q = a + d * L * 0.87 + b * k * 0.0135; pc.ribbon(q + d * 0.010 * (u - 0.5), o, w, 0.0055, 0.0044, "plain", seg=8, flat=True, tag="key_bit")


TIE_Z = 1.132                                                       # middle of the apron's tie: a finger's width of skirt shows between it and the belt


def apron_tie(pc, R, WF):
    """the apron's tapes on the finished skirt (R(th, z) = its smooth outer radius, WF = its weights): two plies from each apron edge to a knot in the middle of the back, a bow, two hanging ends"""
    m = 44 if not FAST else 30

    def at(t, z, off):
        t, z = np.broadcast_arrays(np.asarray(t, float), np.asarray(z, float)); return pol(t, z, R(t, z) + off), unit(radial(t) + UP * 0.10), WF(t, z)
    for s in (1, -1):
        u = np.linspace(0, 1, m); t = s * (97 + 82.5 * u)
        for k, (dz, lift, wd) in enumerate(((0.0062, 0.0030, 0.0150), (-0.0062, 0.0048, 0.0150))):
            z = TIE_Z + dz * (1 - 0.70 * sstep(0.45, 1.0, u)) + 0.0014 * np.sin(5 * u + k * 2 + s); p, o, w = at(t, z, lift + 0.003 * sstep(0.85, 1, u)); pc.ribbon(p, o, w, wd, 0.0036, "tape", "linen", seg=8, flat=True, tag="tie")
    k0, o, w = at(np.array([180.0]), np.array([TIE_Z]), 0.0100); k0, o, w = k0[0], o[0], w[0]
    n = 14; a = np.arange(n) / n * 2 * np.pi                                                    # the knot: a tape wrapped round the crossing
    pc.ribbon(np.array([k0 + UP * np.sign(np.sin(x)) * abs(np.sin(x)) ** 0.7 * 0.0135 + o * (np.sign(np.cos(x)) * abs(np.cos(x)) ** 0.7 * 0.0075) for x in a]), np.array([UP * np.sin(x) + o * np.cos(x) * 1.6 for x in a]), w, 0.018, 0.0042, "tape", "linen", seg=8, closed=True, flat=True, tag="knot")

    def tape(x, z, clear, wd, stiff):
        r = R(np.full(len(z), 180.0), z); t = 180 - np.degrees(np.arcsin(np.clip(x / r, -1, 1))); t = np.where(t > 180, t - 360, t); P, O, W = at(t, z, clear); P = soft(P, 1.0); W = W * (1 - stiff) + stiff * w; pc.ribbon(P, O, W, wd, 0.0038, "tape", "linen", seg=8, flat=True, tag="bow")
    t = np.linspace(0, 1, 26); near = lambda z: 0.006 * sstep(0.035, 0.0, k0[2] - z)
    for s, dn, wx in ((1, 0.112, 0.036), (-1, 0.104, 0.040)):       # loops
        an = 2 * np.pi * t; x = s * (0.006 + wx * 0.5 * (1 - np.cos(an)) + 0.017 * np.sin(an) * np.sin(np.pi * t) ** 0.6 + 0.004 * np.sin(np.pi * t)); z = k0[2] - 0.003 - dn * np.sin(np.pi * t) ** 0.85
        tape(x, z, 0.0055 + 0.0055 * np.sin(np.pi * t) + 0.003 * t + near(z), 0.0150, 0.35)
    for s, zb, xb in ((1, 0.802, 0.040), (-1, 0.765, 0.028)):       # ends
        t = np.linspace(0, 1, 32); x = s * (0.005 + (xb - 0.005) * t ** 0.6 + 0.003 * np.sin(9 * t)); z = k0[2] - 0.005 + (zb - k0[2]) * t; tape(x, z, 0.0032 + 0.002 * np.sin(np.pi * t) + near(z), 0.0165, 0.0)


# ================================================================ FEET
def feet(sg):
    pc = Piece(f"{SX}_feet_{OUTFIT}." + ("L" if sg > 0 else "R")); TOP = 0.168

    def shape(V, N):
        z, y = V[:, 2], V[:, 1]; flare = 0.0075 * sstep(0.130, TOP, z); slump = 0.0022 * np.sin(z * 150 + 14 * y) * sstep(0.055, 0.085, z) * sstep(0.150, 0.125, z); vamp = 0.0014 * np.sin(y * 210 + 40 * np.abs(V[:, 0] - sg * 0.165)) * sstep(-0.10, -0.13, y) * sstep(-0.20, -0.17, y) * sstep(0.02, 0.05, z)
        return flare + slump + vamp + 0.0015
    V, N, F = boot(pc, sg, TOP, "hide", "leather2", extra=shape)
    for (tag, n0, cnt), v in zip(pc.tag, pc.v):                     # the sole goes a little under the floor line, or the skin of the ball of the foot shows
        if tag in ("sole", "boot"):
            v[:, 2] = np.where(v[:, 2] < 0.003, v[:, 2] - 0.0055, v[:, 2])
        if tag == "sole":                                           # a thin turnshoe sole, hardly wider than the shoe
            m = v[:, :2].mean(0); v[:, 2] = np.where(v[:, 2] > 0.003, 0.003 + (v[:, 2] - 0.003) * 0.45, v[:, 2]); L = np.linalg.norm(v[:, :2] - m, axis=1, keepdims=True); v[:, :2] -= (v[:, :2] - m) / np.maximum(L, 1e-6) * 0.0030
    N = vnormals(V, F); W = body.weights(V); hit = surface(V, F, W); l = np.array(max((q for q in loops(F)), key=lambda q: V[q][:, 2].mean())); m = 48 if not FAST else 36
    p, o, w = resample(np.vstack([V[l], V[l][:1]]), m + 1, np.vstack([N[l], N[l][:1]]), np.vstack([W[l], W[l][:1]])); pc.ribbon(soft(p[:-1], 1, True), unit(o[:-1]), w[:-1], 0.0060, 0.0048, "welt", "hide", seg=6, closed=True, tag="collar")
    cx = lambda y: sg * np.interp(-y, [0.03, 0.172, 0.24], [0.156, 0.171, 0.180])
    instep = lambda dx, y: hit((cx(y) + dx, y, 0.30), (0, 0.18, -1.0))
    # tongue down the instep
    q = [h for h in (instep(0, y) for y in np.linspace(-0.080, -0.135, 9)) if h is not None]; P, O, w = (np.array([x[i] for x in q]) for i in range(3)); P, O, w = resample(soft(P, 0.8), 12, O, w); pc.ribbon(P + unit(O) * 0.0004, unit(O), w, 0.020, 0.0042, "narrow", "hide", seg=8, flat=True, tag="tongue", taper=[1, 1, 0.9, 0.55])
    lz = lambda a, b, h: (lambda u: pc.ribbon(a[0] * (1 - u) + b[0] * u + unit(a[1] + b[1]) * (0.0016 + h * np.sin(np.pi * u)), unit(a[1] + b[1]), a[2] * (1 - u) + b[2] * u, 0.0050, 0.0040, "thong", "leather", seg=6, tag="lace"))(np.linspace(0, 1, 7)[:, None])
    ys = (-0.088, -0.104, -0.120); E = {s: [instep(s * 0.0175, y) for y in ys] for s in (1, -1)}
    for s in (1, -1):
        for h in E[s]:
            if h is not None:
                eyelet(pc, *h, r=0.0038)
    for i in range(2):
        if all(E[s][j] is not None for s in (1, -1) for j in (i, i + 1)):
            lz(E[1][i], E[-1][i + 1], 0.0040); lz(E[-1][i], E[1][i + 1], 0.0018)
    # the thong wound twice round the ankle and tied in front
    a = np.arange(40) / 40 * 2 * np.pi; c = np.array([sg * 0.156, -0.040, 0])
    for z0, dz in ((0.121, 0.006), (0.131, -0.005)):
        q = [hit(c + [0.16 * np.sin(x), -0.16 * np.cos(x), z0 + dz * np.cos(x)], (-np.sin(x), np.cos(x), 0)) for x in a]; q = [h for h in q if h is not None]; P, O, w = (np.array([x[i] for x in q]) for i in range(3)); pc.ribbon(soft(P, 1, True) + O * 0.0018, unit(O), w, 0.0056, 0.0044, "thong", "leather", seg=6, closed=True, tag="wrap")
    k = hit(c + [0, -0.2, 0.126], (0, 1, 0)); pc.bead(k[0] + k[1] * 0.004, [1.0, 0, 0], 0.0050, 0.0065, k[2], "strap", tag="knot")
    for s, ln in ((1, 0.040), (-1, 0.034)):
        u = np.linspace(0, 1, 9)[:, None]; pc.ribbon(k[0] + k[1] * (0.004 + 0.010 * np.sin(np.pi * u * 0.7)) + np.array([s, 0, 0]) * ln * u ** 0.8 + UP * (0.010 * np.sin(np.pi * u) - 0.020 * u ** 2), k[1], k[2], 0.0048, 0.0038, "thong", "leather", seg=6, tag="lace_end")
    return pc


run(OUTFIT, [("legs", legs), ("chest", chest), ("waist", waist), ("feet", feet)], ["trim", "leather", "leather2", "linen", "wool", "wool2", "hide", SKS, BOD])
