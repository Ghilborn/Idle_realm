"""Noble, female: wine velvet gown with fur, navy-gold brocade, plum cape, plumed beret, gold belt. Sheets: noble_tex.py + texkit.
  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/noble.py -- --fast"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *
from mathutils.bvhtree import BVHTree

for _i, _n in enumerate(("n_hem", "n_band", "n_gold", "n_wine")):
    ROW[_n] = (_i * 0.25 + 0.003, _i * 0.25 + 0.247, 0.125)
TILE["damask"] = 0.28; DV = 0.28 / 0.36
NOB = {}
Q = lambda full, fast: fast if FAST else full
ip = lambda x, xs, ys: np.interp(x, xs, ys)


# ================================================================ helpers
def faces_of(pc, skip=()):
    """BVH of what a piece holds so far, without the parts whose tag is in skip"""
    n = np.array([len(v) for v in pc.v]); own = np.repeat(np.arange(len(n)), n); bad = {i for i in range(len(n)) if pc.tag[i][0] in skip}
    return np.vstack(pc.v), [tuple(int(i) for i in f) for f in pc.f if int(own[f[0]]) not in bad]


def tree(*parts):
    V, F, k = [], [], 0
    for v, f in parts:
        V.append(v); F += [tuple(i + k for i in g) for g in f]; k += len(v)
    return BVHTree.FromPolygons(np.vstack(V).tolist(), F)


def cast(bv, o, d, far=0.9):
    """hits (nan where none) and normals turned toward the ray's start"""
    o = np.atleast_2d(np.asarray(o, float)); d = np.broadcast_to(np.asarray(d, float), o.shape); P = np.full(o.shape, np.nan); N = -unit(d.copy())
    for i in range(len(o)):
        h = bv.ray_cast(Vector(o[i]), Vector(unit(d[i])), far)
        if h[0] is not None:
            n = np.array(h[1]); P[i] = h[0]; N[i] = n if n @ d[i] < 0 else -n
    return P, N


def round_shoulder(bv, x, al, yc=-0.02, zc=1.46):
    """points over the shoulder: al 0 = straight in front, 90 = on top, 180 = behind, seen from (x, yc, zc)"""
    x, al = np.broadcast_arrays(np.asarray(x, float), np.radians(np.asarray(al, float))); d = np.column_stack([0 * al, -np.cos(al), np.sin(al)]); c = np.column_stack([x, 0 * x + yc, 0 * x + zc]); return cast(bv, c + d * 0.5, -d)


def gem(pc, p, out, r, w, mat, squash=0.6):
    """polished stone, a low dome"""
    o = unit(out); a = unit(np.cross(o, [0.3, 0.1, 1.0])); b = np.cross(o, a); n = 8; V, U, F = [np.asarray(p) + o * r * squash], [(0.5, 0.5)], []
    for q, h in ((0.62, 0.8), (1.0, 0.1)):
        for j in range(n):
            t = j / n * 2 * np.pi; V.append(np.asarray(p) + (a * np.cos(t) + b * np.sin(t)) * r * q + o * r * squash * h); U.append((0.5 + 0.1 * q * np.cos(t), 0.5 + 0.1 * q * np.sin(t)))
    F = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)] + [(1 + j, 1 + n + j, 1 + n + (j + 1) % n, 1 + (j + 1) % n) for j in range(n)]; pc.add(np.array(V), F, np.array(U), mat, np.asarray(w, float), tag="gem")


def boss(pc, p, out, up, r, w, mat=None, stone=0.30, cell="medal"):
    """round gold plaque with a rim of rope and a stone"""
    o = unit(out); p = np.asarray(p, float); pc.disc(p + o * r * 0.10, o, up, r, w, cell, thick=max(0.003, r * 0.22), seg=18, tag="boss"); pc.torus(p + o * r * 0.12, o, r * 0.93, r * 0.085, w, seg=18, ring=5, row="rope", tag="boss")
    if mat:
        pc.torus(p + o * r * 0.20, o, r * stone * 1.15, r * 0.07, w, seg=10, ring=4, tag="boss"); gem(pc, p + o * r * 0.18, o, r * stone, w, mat)


def side_of(x, w):
    t = np.clip(x / w, -1, 1); return 1.5 * t - 0.5 * t ** 3


def fur(pc, p, o, W, width, height, seed):
    """fur_trim with short dense tufts: a soft edge, no leaves"""
    fur_trim(pc, p, o, W, width, height, tufts=1.9 if FAST else 1.5, seed=seed); v = np.array(pc.v[-1], float).reshape(-1, 4, 3); b = v[:, :2].mean(1, keepdims=True); pc.v[-1] = (b + (v - b) * [[[0.75], [0.75], [0.52], [0.52]]]).reshape(-1, 3)


# ================================================================ LEGS: brocade underskirt, velvet overskirt cut from the same surface, leggings
Z0, Z1 = 0.032, 1.20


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
                X = X * (1 - pin) + L * pin; X[..., 2] -= grav * (1 - pin[..., 0]); X[..., 2] = np.maximum(X[..., 2], 0.012)      # the floor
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


def base_skirt():
    nv, nu = Q(80, 50), Q(264, 184); z = np.linspace(Z0, Z1, nv); th = -180 + 360 * np.arange(nu) / nu; T, Z = np.meshgrid(th, z); a = np.radians(T); zc = np.maximum(Z, 0.10)
    rx = ip(Z, [0.045, 0.35, 0.72, 0.95, 1.05], [0.300, 0.266, 0.222, 0.200, 0.188]); rf = ip(Z, [0.045, 0.20, 0.60, 0.90, 1.05], [0.222, 0.208, 0.158, 0.126, 0.116]); rb = ip(Z, [0.045, 0.35, 0.72, 0.95, 1.05], [0.258, 0.226, 0.182, 0.145, 0.120])
    E = 1 / np.sqrt((np.sin(a) / rx) ** 2 + (np.cos(a) / np.where(np.cos(a) > 0, rf, rb)) ** 2); h = hipR(T, zc); k = sstep(1.13, 1.00, Z); R = (h + 0.0075) * (1 - k) + np.maximum(E, h + 0.013) * k
    R = np.maximum.accumulate(np.where(Z < 1.07, R, 0)[::-1], 0)[::-1] * (Z < 1.07) + R * (Z >= 1.07); R = np.maximum(gaussian_filter(R, (1.6, 1.6), mode=("nearest", "wrap")), h + 0.0072)
    f = pipe(15 * a + 0.8 * np.sin(3 * a + 1.1) + 0.5 * np.sin(5 * a) + 0.22 * np.sin(5 * Z + 2 * a)) + 0.35 * np.sin(6 * a + 0.8); amp = ip(Z, [0.045, 0.30, 0.70, 0.95, 1.08, 1.15], [0.021, 0.017, 0.0105, 0.0045, 0.0012, 0.0])
    P = pol(T, Z, R + amp * (1 - 0.62 * FRONT(T)) * (0.9 + f)); x = P[..., 0]; s = (side_of(x, ip(Z, [0.05, 0.60, 1.0], [0.235, 0.145, 0.12])) * ip(Z, [0.05, 0.55, 0.66], [0.74, 0.95, 1.0]))[..., None]
    def w0(t, z):
        x = SR(t, z) * np.sin(np.radians(t)); q = (side_of(x, ip(z, [0.05, 0.60, 1.0], [0.235, 0.145, 0.12])) * ip(z, [0.05, 0.55, 0.66], [0.74, 0.95, 1.0]))[..., None]; z = np.maximum(z, 0.10); return skirtW(t, z, 1) * (1 + q) / 2 + skirtW(t, z, -1) * (1 - q) / 2
    ip_ = lambda xs, ys: (lambda x: np.interp(x, xs, ys)); SR = ring_interp(R, z, th); W = drape_weights(SR, w0, 0.14, Z1, ip_([0.05, 0.6, 1.0, 1.1], [1.35, 1.22, 1.05, 1.0]), calm=1.0, store=f"{ART}/noble/source/skirt_weights.npz")(T, Z)      # both hems hang as a real skirt would over the running legs
    c = nu // 2; L = np.linalg.norm(np.roll(P, -1, 1) - P, axis=2); A = np.concatenate([np.zeros((nv, 1)), np.cumsum(L, 1)], 1); A = gaussian_filter1d(A - A[:, c:c + 1], 2.0, axis=0, mode="nearest")      # metres from the front line: the pattern keeps one size
    U = Cloth("under", P, np.dstack([0.5 + A / 0.28, np.broadcast_to((Z[:, :1] - Z0) / 0.36 + 0.70, A.shape)]), "damask", W, wrap=True, margin=0.0095, weight_fix=0.25); U.max_off, U.sigma, U.is_layer = 0.016, 6.0, True; U.pin_top, U.pin_curve = True, sstep(1.17, 1.08, z); return U


def base_at(X, th, z):
    U = NOB["U"]; nv, nu = U.P.shape[:2]; return U.at((np.asarray(z) - Z0) / (Z1 - Z0) * (nv - 1), (np.asarray(th) + 180) / 360 * nu, X)


def legs():
    pc = Piece("f_legs_noble"); NOB["legs"] = pc
    skin_layer(pc, "linen", lambda V: (V[:, 2] < 1.19) & (V[:, 2] > 0.09) & (body.arm_w < 0.02), [((0, 0, 0.115), (0, 0, -1)), ((0, 0, 1.17), (0, 0, 1))], lift=0.0045, extra=run_extra(0.0045, 0.0035, 0.009), smooth=6, uv=leg_uv)
    U = base_skirt()

    P0 = U.P.copy(); lo = int(np.argmax(P0[:, 0, 2] > 0.17))

    def trim(pc):
        U.W = smooth_grid(U.W, 2, wrap=True); U.W[:lo], U.P[:lo] = U.W[lo], P0[:lo] + (U.P[lo] - P0[lo])      # the hem below the ankles hangs from the cloth above it: the solver's corrections for the feet twisted and creased it
        NOB["U"] = U; hem_band(pc, U, "hem", 0.088, "n_hem", "nbands", lift=0.0025, inset=0.003)
        O = run_offset(U, 0.014); nv, nu = U.P.shape[:2]; m, n = Q(64, 42), Q(230, 150); z = np.linspace(0.165, 1.195, m); xe = ip(z, [0.16, 0.60, 1.0, 1.2], [0.150, 0.118, 0.092, 0.074]); t0 = np.linspace(0, 80, 160)
        te = np.array([np.interp(x, np.maximum.accumulate(0.5 * (base_at(U.P, t0, q)[:, 0] - base_at(U.P, -t0, q)[:, 0])), t0) for x, q in zip(xe, z)]); T = te[:, None] + (360 - 2 * te)[:, None] * np.linspace(0, 1, n)[None]; Z = np.broadcast_to(z[:, None], T.shape)
        P = base_at(U.P, T, Z) + base_at(O, T, Z) * ip(Z, [1.0, 1.12, 1.2], [1, 0.6, 0.35])[..., None]; A = np.concatenate([np.zeros((m, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); s = np.minimum(A, A[:, -1:] - A)
        o = Cloth("over", P, np.dstack([gaussian_filter1d(s, 1.5, axis=0, mode="nearest") / 1.25, (Z - 0.165) / 1.06]), "nwine", base_at(U.W, T, Z)); pc.cloth(o); NOB["over"] = o
        for w, e in enumerate(("e0", "e1")):
            p, q, W = edge_of(o, e)[:3]; k = p[:, 2] < 1.140; fur(pc, p[k] + q[k] * 0.002, q[k], W[k], 0.056, 0.022, seed=3 + w)
        p, q, W = edge_of(o, "hem")[:3]; fur(pc, p + q * 0.002, q, W, 0.062, 0.036, seed=9)
    CLOTHS.append((pc, U, trim)); return pc


# ================================================================ CHEST: velvet gown, brocade front and sleeves, fur, high collar, hanging sleeves
def neck_grid(name, zb, zt, off, th0, th1, nv, nu, mat):
    zs = np.arange(1.57, 1.681, 0.008); ny = lambda z: ip(z, [1.591, 1.680], [-0.030, -0.040]); ths = np.arange(-180, 180, 6.0); R = np.array([body.ring(body.bvh, np.array([0, ny(z), z]), ths, 0.12) for z in zs])
    R = np.where(np.isfinite(R), np.minimum(R, 0.076), 0.064); R = gaussian_filter(R, (1.2, 1.2), mode=("nearest", "wrap")); r = ring_interp(R, zs, ths); v, t = np.meshgrid(np.linspace(0, 1, nv), np.linspace(th0, th1, nu), indexing="ij"); z = zb(t) + (zt(t) - zb(t)) * v; q = r(t, z) + off; a = np.radians(t)
    P = np.stack([q * np.sin(a), ny(z) - q * np.cos(a), z], -1); return Cloth(name, P, np.dstack([a * 0.07 * tile(mat), z * tile(mat)]), mat, smooth_grid(body.weights(P.reshape(-1, 3)).reshape(nv, nu, NB), 3))


def hanging_sleeve(sg):
    """long open sleeve: hangs below and behind the arm from the gold band; its opening faces the front, both edges run down to one rounded tip"""
    nv, nu = Q(48, 34), Q(48, 34); q = np.linspace(0, 1, nu); ph = ip(q, [0, 0.45, 1], [98, 195, 338]); A = arm_tools(1)[2](np.full((1, nu), 0.372), ph[None], np.full((1, nu), 0.017))[0]
    C1 = np.column_stack([ip(q, [0, 0.45, 0.8, 1], [0.375, 0.335, 0.43, 0.475]), ip(q, [0, 0.45, 0.8, 1], [-0.085, 0.0, 0.055, 0.020]), ip(q, [0, 0.45, 0.8, 1], [1.36, 1.33, 1.46, 1.590])])
    C2 = np.column_stack([ip(q, [0, 0.45, 0.8, 1], [0.385, 0.312, 0.430, 0.520]), ip(q, [0, 0.45, 0.8, 1], [-0.105, 0.0, 0.085, 0.070]), ip(q, [0, 0.45, 0.8, 1], [1.05, 1.02, 1.10, 1.20])])
    E = np.column_stack([ip(q, [0, 0.5, 1], [0.385, 0.325, 0.405]), ip(q, [0, 0.5, 1], [-0.050, -0.005, 0.040]), 0.845 + 0.075 * np.abs(2 * q - 1) ** 2.2]); C1, C2, E = (gaussian_filter1d(x, 2.5, axis=0, mode="nearest") for x in (C1, C2, E))
    t = np.linspace(1, 0, nv)[:, None, None]; P = (1 - t) ** 3 * A + 3 * t * (1 - t) ** 2 * C1 + 3 * t ** 2 * (1 - t) * C2 + t ** 3 * E; d = t[..., 0]
    f = np.sin(2 * np.pi * (3.2 * q[None] + 0.15 * np.sin(4 * d))) * 0.009 * np.sin(np.pi * np.clip(d * 0.9 + 0.05, 0, 1)); n = Cloth("", P, None, "").normals(); P = P + n * f[..., None]
    X = P.reshape(-1, 3)
    for _ in range(4):
        dd, nn, _q = B.signed(body.bvh, X); X = X + nn * np.clip(0.0165 - dd, 0, 0.03)[:, None]
    P = X.reshape(P.shape); P[:-2] = smooth_grid(P, 2)[:-2]; z = P[..., 2]; arm = ip(z, [0.86, 1.05, 1.20, 1.35, 1.46], [0, 0.13, 0.31, 0.52, 1.0]) * (1 - 0.32 * np.exp(-((q[None] - 0.42) / 0.2) ** 2) * sstep(1.47, 1.38, z)); arm = np.maximum(arm, sstep(0.84, 1.0, np.linspace(0, 1, nv))[:, None])
    S = SIDE[sg]; W = arm[..., None] * bone(**{S + "Arm": 1.0}) + (1 - arm)[..., None] * bone(Spine=0.45, Hips=0.55); P = P * [sg, 1, 1]
    L1 = np.concatenate([np.zeros((nv, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); L0 = np.concatenate([np.zeros((1, nu)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)], 0)
    c = Cloth("hang", P, np.dstack([L1 / 1.25, L0 / 1.06]), "nwine", W, margin=0.012, weight_fix=0.0); c.max_off, c.sigma = 0.030, 5.0; c.on_layers = 0.015; c.pin_top, c.pin_curve = True, sstep(1.0, 0.85, np.linspace(0, 1, nv))

    def trim(pc):
        k = c.normals(); k = k if k[nv // 2, int(nu * 0.42), 0] * sg < 0 else -k; pc.cloth(Cloth("sleeve_lining", c.P - k * 0.0045, c.UV * [1.25 / 0.12, 1.06 / 0.12], "fur", c.W)); a, b, h = (edge_of(c, w)[:3] for w in ("e0", "e1", "hem")); j = [np.concatenate([a[k][::-1], h[k][1:-1], b[k]]) for k in range(3)]; g = lambda x: gaussian_filter1d(x, 1.2, axis=0, mode="nearest"); fur(pc, g(j[0]), unit(g(j[1])), j[2], 0.050, 0.034, seed=20 + sg)
    return c, trim


def chest():
    pc = Piece("f_chest_noble"); NOB["chest"] = pc
    for sg in (1, -1):                                             # tight brocade sleeves, the pattern upright when the arm hangs
        skin_layer(pc, "damask", lambda V: (V[:, 0] * sg > 0.27) & (V[:, 0] * sg < 0.72) & (V[:, 2] > 1.38), [((sg * 0.30, 0, 0), (-sg, 0, 0)), ((sg * 0.692, 0, 0), (sg, 0, 0))], lift=0.006, smooth=4, uv=lambda V: arm_uv(V) * [1, -DV], period=0.28, tag="brocade")
        c = limb_grid("cuff", "arm", sg, 0.655, 0.695, 0.0078, "velvet"); hem_band(pc, c, "top", 0.020, "n_band", "nbands", lift=0.0015); pc.ribbon(c.P[-1] + unit(c.normals(lambda P: P - P.mean(1, keepdims=True)))[-1] * 0.0012, unit(c.P[-1] - c.P[-1].mean(0)), c.W[-1], 0.006, 0.004, "braid", closed=True, tag="cuff")
    keep = lambda V: (V[:, 2] > 1.10) & (np.abs(V[:, 0]) < 0.40) & ~((np.hypot(V[:, 0], V[:, 1] + 0.022) < 0.056) & (V[:, 2] > 1.575)) & (V[:, 2] < 1.632)
    extra = lambda V, N: 0.0105 * sstep(1.235, 1.18, V[:, 2]) + 0.007 * sstep(0.20, 0.30, np.abs(V[:, 0])) + 0.003 * sstep(1.34, 1.30, V[:, 2])
    V, N, F, W = skin_layer(pc, "velvet", keep, [((0, 0, 1.128), (0, 0, -1)), ((0.36, 0, 0), (1, 0, 0)), ((-0.36, 0, 0), (-1, 0, 0))], lift=0.0085, smooth=12, extra=extra, tag="gown"); NOB["gown"] = (V, [tuple(int(i) for i in f) for f in F])
    S = torso_shell(1.10, 1.58); c = torso_grid("front", S, lambda t: 1.133 + 0 * t, lambda t: 1.572 + 0 * t, lambda t, z: 0.0155 + 0.0065 * sstep(1.235, 1.18, z), "npanel", -43, 43, nv=64, nu=40)
    c.UV = np.dstack([0.5 + (np.concatenate([np.zeros((c.P.shape[0], 1)), np.cumsum(np.linalg.norm(np.diff(c.P, axis=1), axis=2), 1)], 1) - 0.5 * np.linalg.norm(np.diff(c.P, axis=1), axis=2).sum(1, keepdims=True)) / 0.28, (c.P[..., 2] - 1.10) / 0.50]); pc.cloth(c); NOB["front"] = c
    hem_band(pc, c, "top", 0.020, "n_band", "nbands", lift=0.0020)      # its top edge shows now that no collar plate lies on it
    for d in (0.0, 0.0195):
        k = c.P.shape[1] // 2; i = -1 if d == 0 else int(np.argmin(np.abs(c.P[:, k, 2] - c.P[-1, k, 2] + d))); pc.ribbon(c.P[i] + unit(outward(c)[i]) * 0.0024, unit(outward(c)[i]), c.W[i], 0.0055, 0.0042, "braid", seg=6, tag="front edge")
    G = tree(faces_of(pc)); NOB["G"] = G
    for sg in (1, -1):
        z = np.linspace(1.190, 1.485, 26); x = ip(z, [1.19, 1.30, 1.42, 1.485], [0.080, 0.086, 0.104, 0.110]); a, na = cast(G, np.column_stack([sg * x, 0 * x - 0.6, z]), (0, 1, 0)); b, nb = round_shoulder(G, sg * np.linspace(0.110, 0.100, 14), np.linspace(18, 112, 14))
        p, o = np.vstack([a, b]), np.vstack([na, nb]); k = np.isfinite(p[:, 0]); p, o = p[k], o[k]; p, o = gaussian_filter1d(p, 1.2, axis=0, mode="nearest"), unit(gaussian_filter1d(o, 2.0, axis=0, mode="nearest")); fur(pc, p + o * 0.003, o, body.weights(p), 0.054, 0.026, seed=30 + sg)
        p, o = round_shoulder(G, sg * np.linspace(0.128, 0.208, 20), np.linspace(8, 118, 20)); k = np.isfinite(p[:, 0]); p, o = p[k], unit(gaussian_filter1d(o[k], 2.0, axis=0, mode="nearest")); fur(pc, gaussian_filter1d(p, 1.2, axis=0, mode="nearest") + o * 0.003, o, body.weights(p), 0.050, 0.026, seed=40 + sg)
        c = limb_grid("upper", "arm", sg, 0.255, 0.388, lambda v, ph: 0.0165 + 0.004 * v, "velvet"); hem_band(pc, c, "top", 0.044, "n_band", "nbands", lift=0.003); hem_band(pc, c, "top", 0.062, "n_wine", "nbands", lift=0.0008, inset=0.043)
        r = c.P[-1]; pc.ribbon(r, unit(r - r.mean(0)), c.W[-1], 0.007, 0.006, "rope", closed=True, tag="arm band")
    e = lambda t: np.exp(-((t % 360 if False else np.minimum(t, 360 - t)) / 15.0) ** 2)
    c = neck_grid("collar", lambda t: 1.572 + 0 * t, lambda t: 1.664 - 0.014 * (0.5 + 0.5 * np.cos(np.radians(t))) - 0.050 * e(t), 0.0085, 3, 357, Q(12, 9), Q(80, 56), "velvet"); plate(pc, c, 0.003, edge="braid", edge_w=0.0062)
    for sg in (1, -1):
        c, tr = hanging_sleeve(sg); CLOTHS.append((pc, c, tr))
    return pc


# ================================================================ BACK: plum cape hung from two clasps
def back():
    pc = Piece("f_back_noble")

    def build(pc):
        nv, nu = Q(84, 52), Q(140, 84); u = np.linspace(-1, 1, nu); au = np.abs(u); uc = 0.78; top = np.where(au < uc, 1.572 - 0.105 * (1 - (au / uc) ** 2.0), 1.572 - 0.10 * (au - uc)); hem = 0.200 + 0.082 * au ** 2; v = np.linspace(0, 1, nv)[:, None]
        Z = hem + (top - hem) * v; X = u[None] * ip(Z, [0.20, 0.72, 1.10, 1.50], [0.385, 0.302, 0.240, 0.205]); gv, gf = NOB["gown"]; gf = [f for f in gf if max(abs(gv[i][0]) for i in f) < 0.19]; H = tree(faces_of(NOB["legs"], ("tufts",)), (gv, gf))
        Y = cast(H, np.column_stack([np.clip(X, -0.15, 0.15).ravel() if False else X.ravel(), 0 * X.ravel() + 0.7, Z.ravel()]), (0, -1, 0), 0.72)[0][:, 1].reshape(X.shape)
        for i in range(nv):                                        # beside the body the cloth runs on, falling a little forward
            ok = np.isfinite(Y[i]) & (Y[i] > cy(Z[i]) - 0.02) & ((Z[i] < 1.2) | (np.abs(X[i]) < 0.165)); y = np.interp(X[i], X[i][ok], Y[i][ok]); lo, hi = X[i][ok].min(), X[i][ok].max(); Y[i] = y - 0.55 * np.maximum(np.maximum(lo - X[i], X[i] - hi), 0)
        A = np.maximum.accumulate(Y[::-1], 0)[::-1]; A = gaussian_filter(A, (2.5, 3.0), mode="nearest"); drop = top[None] - Z; D = sstep(0.02, 0.5, drop)
        fo = 0.5 + 0.5 * pipe(2 * np.pi * 3.6 * u[None] * (1 + 0.05 * np.sin(3 * Z)) + 0.6 * np.sin(7 * u[None])); par = 1.0 * (au / uc) ** 2.0; swag = (0.5 + 0.5 * np.sin(2 * np.pi * (drop + 0.0 * par) / 0.074)) * sstep(0.36, 0.08, drop) * sstep(0.02, 0.045, drop) * sstep(0.95, 0.5, au / uc)
        P = np.stack([X, np.maximum(A, gaussian_filter(Y, 1.0, mode="nearest")), Z], -1)
        tt = np.linspace(94, 266, 140); th = np.array([np.interp(X[i], np.maximum.accumulate(base_at(NOB["U"].P, tt, np.full(140, np.clip(Z[i].mean(), Z0, Z1)))[::-1, 0]), tt[::-1]) for i in range(nv)])      # the same weights as the skirt right under it
        Ws = base_at(NOB["U"].W, th, np.clip(Z, Z0, Z1)); q = P.copy(); q[..., 0] = np.clip(q[..., 0], -0.17, 0.17); Wt = drop_arms(body.weights(q.reshape(-1, 3))).reshape(nv, nu, NB)
        M = Ws.copy()                                              # the edges stand wider than the skirt: they go with both legs alike and do not wrap round a thigh
        for (i, j) in zip(LEGB[1], LEGB[-1]):
            i, j = body.bi[i], body.bi[j]; M[..., i] = M[..., j] = 0.5 * (Ws[..., i] + Ws[..., j])
        rx = ip(Z, [0.2, 0.35, 0.72, 0.95, 1.05], [0.30, 0.282, 0.232, 0.205, 0.190]); e = 0.55 * sstep(-0.05, 0.035, np.abs(X) - rx)[..., None]; Ws = Ws * (1 - e) + M * e
        t = sstep(1.22, 1.07, Z)[..., None]; W = smooth_grid(Wt * (1 - t) + Ws * t, 3) * (1 - t) + Ws * t; c0 = Cloth("", P, None, "", W); O = gaussian_filter(run_offset(c0, 0.030), (3.0, 3.0, 0), mode="nearest"); n0 = outward(c0); O = (O + n0 * np.clip(0.023 - (O * n0).sum(-1), 0, None)[..., None]) * t + np.array([0, 0.014, 0]) * (1 - t); P = P + O + unit(O) * (fo * (0.004 + 0.024 * D) + 0.013 * swag)[..., None]
        L = np.concatenate([np.zeros((1, nu)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)], 0)
        c = Cloth("cape", P, np.dstack([np.broadcast_to(np.where(True, au, au)[None], X.shape), L / 1.333]), "nplum", W); pc.cloth(c); NOB["cape"] = c
        hem_band(pc, c, "hem", 0.042, "n_band", "nbands", lift=0.0025)
        for e in ("e0", "e1"):
            hem_band(pc, c, e, 0.036, "n_band", "nbands", lift=0.0028)
        g = lambda x: gaussian_filter1d(x, 1.5, axis=0, mode="nearest"); on = unit(g(outward(c)[-3])); pc.ribbon(g(c.P[-1]) - UP * 0.011 + on * 0.004, on, c.W[-1], 0.030, 0.006, "n_band", "nbands", seg=10, flat=True, tag="top band"); G = tree((gv, NOB["gown"][1]))
        x = np.linspace(-0.155, 0.155, 40); p, o = cast(G, np.column_stack([x, 0 * x + 0.6, 1.548 + 0.02 * (np.abs(x) / 0.155) ** 2]), (0, -1, 0)); pc.ribbon(gaussian_filter1d(p, 1.5, axis=0, mode="nearest") + o * 0.005, unit(gaussian_filter1d(o, 3, axis=0, mode="nearest")), drop_arms(body.weights(p)), 0.024, 0.005, "n_band", "nbands", flat=True, tag="back band")
        for sg in (1, -1):                                         # gathered plum cloth over the shoulder, from the front clasp to the back one
            m, k = Q(22, 16), Q(22, 16); al = np.linspace(24, 132, m); w = np.linspace(-1, 1, k); PP, NN = [], []
            for a, tt in zip(al, np.linspace(0, 1, m)):
                x0 = 0.134 + 0.024 * tt; hw = 0.017 + 0.020 * np.sin(np.pi * tt); g, o = round_shoulder(G, sg * (x0 + w * hw), np.full(k, a)); PP.append(g); NN.append(o)
            PP, NN = np.array(PP), np.array(NN); PP = np.where(np.isfinite(PP), PP, np.nanmean(PP, 1, keepdims=True)); NN = unit(gaussian_filter(NN, (1.5, 1.5, 0), mode="nearest")); PP = gaussian_filter(PP, (0.8, 0.8, 0), mode="nearest") + NN * (0.012 + 0.0045 * np.sin(w * 3 * np.pi))[None, :, None]
            s = Cloth("strap", PP, np.dstack([np.broadcast_to(0.3 + 0.1 * w[None], (m, k)), np.broadcast_to(0.6 + 0.12 * np.linspace(0, 1, m)[:, None], (m, k))]), "nplum", body.weights(PP.reshape(-1, 3)).reshape(m, k, NB)); pc.cloth(s)
            for i, r in ((0, 0.024), (-1, 0.034)):
                j = k // 2; pw = body.weights(PP[i, j:j + 1])[0]; boss(pc, PP[i, j] + NN[i, j] * 0.008, NN[i, j], UP, r, pw, "glass" if r < 0.03 else None); 
                if r > 0.03:
                    pc.torus(PP[i, j] + NN[i, j] * 0.013, NN[i, j], r * 0.55, 0.0022, pw, seg=16, row="rope"); pc.bead(PP[i, j] + NN[i, j] * 0.014, NN[i, j], 0.008, 0.005, pw)
    pc.after = build; return pc


# ================================================================ WAIST: plaque belt, slanting second part, jewelled centre strip, charms and tassels
def waist():
    pc = Piece("f_waist_noble")

    def build(pc):
        skip = ("tufts", "fur"); lg = faces_of(NOB["legs"], skip); fr = Piece("x"); fr.cloth(NOB["front"]); H = tree(lg, NOB["gown"], faces_of(fr)); HL = tree(faces_of(NOB["legs"], ("tufts",)))

        def R(T, Z, h=H):
            T, Z = np.broadcast_arrays(np.asarray(T, float), np.asarray(Z, float)); a = T.ravel(); z = Z.ravel(); d = radial(a); c = pol(a, z, 0 * a); g = cast(h, c + d * 0.6, -d, 0.6)[0]; r = np.linalg.norm((g - c)[:, :2], axis=1); return np.where(np.isfinite(r), r, hipR(a, np.clip(z, 0.1, 1.25)) + 0.02).reshape(T.shape)
        zb = lambda t: 1.160 + 0.004 * np.cos(np.radians(t)); at = belt(pc, zb, 0.042, 0.006, 0.0045, R, "n_gold", "nbands", buckle_th=None)
        for i, t in enumerate(np.arange(-168, 180, 18.0)):
            p, o, w = at(t); boss(pc, p, o, UP, 0.0125, w, ("glass", "paper")[i % 2], 0.36, cell="coin1")
        for s in (1, -1):
            T = np.linspace(-180, 180, 120, endpoint=False); q = [at(t) for t in T]; pc.ribbon(np.array([x[0] for x in q]) + UP * s * 0.0205 - np.array([x[1] for x in q]) * 0.001, np.array([x[1] for x in q]), np.array([x[2] for x in q]), 0.0055, 0.005, "rope", closed=True, tag="belt")
        rw = lambda p: base_at(NOB["U"].W, angle_of(p), np.clip(p[:, 2], Z0, Z1)); hw = lambda t, z: hipW(t, np.clip(z, WZ[0], WZ[-1]))
        t = np.linspace(-9, 82, 50); z = 1.163 - 0.100 * (np.linspace(0, 1, 50) ** 0.85); r = R(t, z, tree(lg, NOB["gown"], faces_of(fr), faces_of(pc))); r = np.maximum(gaussian_filter1d(r, 4, mode="nearest"), r) + 0.0045; r = gaussian_filter1d(r, 2, mode="nearest"); p = pol(t, z, r); o = radial(t); sw = hw(t, z)
        pc.ribbon(p, o, sw, 0.031, 0.005, "n_gold", "nbands", seg=10, flat=True, tag="belt2"); q, oo, ww = spaced(p, 0.034, o, sw)
        for i in range(1, len(q)):
            boss(pc, q[i] + oo[i] * 0.002, oo[i], UP, 0.0092, ww[i], ("paper", "glass")[i % 2], 0.4, cell="coin1")
        p, o, w = at(-6); a = np.arange(28) / 28 * 2 * np.pi; tn = unit(np.cross(UP, o)); pc.ribbon(p + o * 0.007 + tn * (np.cos(a) * 0.022)[:, None] + UP * (np.sin(a) * 0.030)[:, None], o, w, 0.0085, 0.007, "plain", closed=True, tag="clasp"); pc.ribbon(np.array([p + o * 0.010 - tn * 0.024, p + o * 0.012, p + o * 0.010 + tn * 0.020]), o, w, 0.006, 0.005, "plain", tag="clasp")
        z = np.linspace(1.142, 0.565, 60); p, o = cast(HL if False else tree(lg), np.column_stack([0 * z, 0 * z - 0.8, z]), (0, 1, 0)); p[:, 1] = np.minimum.accumulate(gaussian_filter1d(p[:, 1], 2, mode="nearest")); p[:, 1] -= 0.0065; o = np.broadcast_to(unit([0, -1, 0.05]), p.shape); w = rw(p)      # the centre strip hangs plumb
        pc.ribbon(p, o, w, 0.040, 0.005, "n_gold", "nbands", seg=10, flat=True, tag="strip", taper=[1] * 24 + [0.15]); q, oo, ww = spaced(p, 0.060, o, w)
        for s in (1, -1):
            pc.ribbon(p[:-3] + [s * 0.019, -0.001, 0], o[:-3], w[:-3], 0.005, 0.0045, "rope", tag="strip")
        for i in range(len(q) - (q[-1][2] < 0.59)):
            boss(pc, q[i] + oo[i] * 0.002, oo[i], UP, 0.0150, ww[i], ("glass", "paper")[i % 2], 0.36)
        e, we = p[-1], w[-1]; pc.bead(e - UP * 0.012, UP, 0.006, 0.008, we); pc.bead(e - UP * 0.032, UP, 0.012, 0.013, we); pc.bead(e - UP * 0.050, UP, 0.009, 0.007, we); pc.tassel(e - UP * 0.052, DOWN, 0.125, 0.016, we, RNG)

        def hang(th, z0, items):
            """string of charms falling plumb from z0, lying on the skirt"""
            z = z0; zz = np.linspace(z0, z0 - 0.45, 40); r = R(np.full(40, float(th)), zz, HL); r = np.maximum.accumulate(gaussian_filter1d(r, 2, mode="nearest")) + 0.006; o = radial(np.full(1, float(th)))[0]; pt = lambda q: pol(np.array([float(th)]), np.array([q]), np.array([np.interp(-q, -zz, r)]))[0]; wt = lambda q: rw(pt(q)[None])[0]
            for kind, s in items:
                if kind == "chain":
                    k = np.linspace(z, z - s, max(4, int(s / 0.006))); K = np.array([pt(q) for q in k]) + o * 0.001; pc.chain(K, np.broadcast_to(o, K.shape), rw(K), 0.0050, 0.0014, tag="charm"); z -= s
                elif kind == "disc":
                    z -= s; boss(pc, pt(z) + o * 0.002, o, UP, s, wt(z), None if s < 0.02 else "paper", 0.25); z -= s
                elif kind == "bead":
                    z -= s * 1.1; pc.bead(pt(z) + o * s * 0.5, UP, s, s * 1.15, wt(z)); z -= s * 1.1
                else:
                    pc.tassel(pt(z) + o * 0.006, DOWN, s, 0.0125, wt(z - s / 2), RNG); z -= s
        hang(-58, 1.142, (("chain", 0.020), ("disc", 0.018), ("chain", 0.018), ("disc", 0.016), ("bead", 0.006), ("bead", 0.009), ("chain", 0.030), ("bead", 0.009), ("tassel", 0.085)))
        hang(-68, 1.142, (("chain", 0.105), ("bead", 0.009), ("tassel", 0.075))); hang(47, 1.085, (("chain", 0.095), ("bead", 0.008), ("disc", 0.029), ("bead", 0.006), ("bead", 0.010), ("tassel", 0.080))); hang(80, 1.062, (("disc", 0.026), ("bead", 0.007), ("bead", 0.009), ("tassel", 0.075)))
    pc.after = build; return pc


def plume(pc, p, along, out, w, L, width, bend, toward, mat, tip, seed):
    """soft ostrich plume: many narrow barbs that taper and droop; the barbs near the end may have a second colour"""
    rng = np.random.default_rng(seed); d = unit(along); o = np.asarray(out, float); o = unit(o - (o @ d) * d); g = np.asarray(toward, float); g = unit(g - (g @ d) * d); t = np.linspace(0, 1, 16)
    C = np.asarray(p, float) + d * (t * L * (1 - 0.30 * bend * t))[:, None] + g * (bend * L * t ** 2)[:, None]; T = unit(np.gradient(C, axis=0)); N = unit(o - (T @ o)[:, None] * T); X = np.cross(T, N); at = lambda A, x: np.array([np.interp(x, t, A[:, j]) for j in range(3)]); pc.ribbon(C, N, w, 0.0036, 0.0036, "plain", "bone", seg=5, taper=[1, 0.8, 0.5, 0.15], tag="quill")
    m = 64; parts = {}
    for sd in (1, -1):
        for i in range(m):
            x = 0.05 + 0.95 * (i + rng.uniform(0.2, 0.8)) / m; b = 0.70 * width * min(1.0, 0.35 + 3.2 * x) * (1 - 0.55 * x ** 4) * rng.uniform(0.86, 1.10); a0 = np.radians(62 - 34 * x + rng.normal(0, 4)); c, tt, nn, xx = at(C, x), unit(at(T, x)), unit(at(N, x)), unit(at(X, x)) * sd; h = L / m * 1.5
            V, F, U, u = parts.setdefault(tip if x > 0.62 and rng.random() < (x - 0.55) * 3 else mat, ([], [], [], None)); z = len(V); q0 = c; u = rng.uniform(0, 1)
            for k, (s, wd) in enumerate(((0.0, 1.0), (0.4, 1.15), (0.75, 0.8), (1.0, 0.12))):
                a1 = a0 * (1 - 0.45 * s); dr = xx * np.sin(a1) + tt * np.cos(a1); q = c + dr * b * 1.15 * s + nn * (0.0012 * (i % 3 - 1) - 0.22 * b * s ** 2 * rng.uniform(0.6, 1.4)); sw = np.cross(nn, dr) * h * wd * 0.5; V += [q - sw, q + sw]; U += [(u, 4 * b * s), (u + 4 * h, 4 * b * s)]
                if k:
                    F.append((z + 2 * k - 2, z + 2 * k - 1, z + 2 * k + 1, z + 2 * k))
    for mt, (V, F, U, _u) in parts.items():
        pc.add(np.array(V), F, np.array(U), mt, np.asarray(w, float), tag="plume")


# ================================================================ HEAD: velvet beret, jewelled brim, plumes on her left
def head():
    pc = Piece("f_head_noble"); w = bone(Head=1.0); n = Q(120, 84); th = np.arange(n) / n * 360.0; a = np.radians(th); D = radial(th); s, c = np.sin(a), np.cos(a)
    wrap = lambda xs: PchipInterpolator([-90, 0, 90, 180, 270, 360, 450], [xs[3], xs[0], xs[1], xs[2], xs[3], xs[0], xs[1]])(th)      # front, her left, back, her right
    zo = wrap([1.822, 1.822, 1.792, 1.803]); skull = lambda z, l: np.array([0, HEAD_Y, 0]) + D * (headR(th, z) + l)[:, None] + UP * z[:, None]; O = skull(zo, 0.0045); inn = skull(zo + 0.012, 0.001); reach = wrap([0.036, 0.050, 0.055, 0.108]); rise = wrap([0.058, 0.066, 0.004, -0.018]); rings = [inn, O]
    for t in np.linspace(0, 1, Q(9, 7))[1:]:                       # underside of the brim, turned up in front and on her left
        rings.append(O + D * (reach * t ** 0.85)[:, None] + UP * (rise * t ** 1.25 - 0.004 * np.sin(np.pi * t))[:, None])
    k_un = len(rings) - 1; rim = rings[-1]; up = zo + 0.026; rings.append(rim + D * 0.002 + UP * 0.006); base = O + D * 0.012; base[:, 2] = up
    for t in (0.35, 0.75, 1.0):
        q = rings[k_un + 1] * (1 - t) + base * t; rings.append(q)
    fold1 = lambda x: 0.5 + 0.5 * pipe(11 * a + 1.5 * np.sin(2 * a + 0.5) + 1.1 * np.sin(5 * a) + 1.4 * x); f2 = np.sin(4 * a + 0.6) * 0.6 + np.sin(7 * a + 2.0) * 0.4; r0 = np.linalg.norm((base - [0, HEAD_Y, 0])[:, :2], axis=1); prof = smooth_prof([(0.0, 0.0), (0.012, 0.024), (0.036, 0.043), (0.066, 0.040), (0.093, 0.010), (0.110, -0.042), (0.116, -0.080)], Q(26, 18))
    m = len(prof)
    for i, (h, e) in enumerate(prof[1:]):
        x = (i + 1) / (m - 1); g = np.sin(np.pi * min(x * 1.35, 1)) ** 0.8; f1 = fold1(x); r = r0 + e * (0.92 + 0.10 * f2 * g) - 0.016 * g * (1 - f1) - 0.014 * np.exp(-((x - 0.12) / 0.10) ** 2) * (1 - f1); r = np.maximum(r, 0.012)
        q = np.array([0, HEAD_Y, 0]) + D * r[:, None]; q[:, 2] = (up * (1 - x) + up.mean() * x) + h * 1.02 + 0.10 * (r * s) * x + 0.006 * f2 * g; q[:, 0] -= 0.010 * x; rings.append(q)
    e = rings[-1].mean(0) + UP * 0.0015; rings.append(rings[-1] * 0.35 + e * 0.65); rings.append(rings[-1] * 0.02 + e * 0.98)
    P = np.array(rings); add_rings(pc, P, "velvet", np.broadcast_to(w, (len(P), n, NB)), tag="beret"); un = P[1:k_un + 1]; N = Cloth("", un, None, "", wrap=True).normals(); N = N if (N[-2] * [0, 0, 1]).sum() < 0 else -N
    pc.ribbon(rim + UP * 0.003 + D * 0.003, unit(D - UP * 0.2), w, 0.013, 0.013, "braid", closed=True, tag="brim"); at = lambda t, u: np.array([np.interp(t, th, un[:, :, j][int(round(u * (k_un - 1)))], period=360) for j in range(3)]); nt = lambda t, u: unit(np.array([np.interp(t, th, N[:, :, j][int(round(u * (k_un - 1)))], period=360) for j in range(3)]))
    for u, wd, rw in ((0.86, 0.0055, "rope"),):
        L = np.array([at(t, u) + nt(t, u) * 0.0015 for t in th]); pc.ribbon(L, np.array([nt(t, u) for t in th]), w, wd, 0.004, rw, closed=True, tag="brim")
    L = np.array([at(t, 0.52) for t in th]); nn = np.array([nt(t, 0.52) for t in th]); q, oo = spaced(np.vstack([L, L[:1]]), 0.0150, np.vstack([nn, nn[:1]]))
    for i, (p, o) in enumerate(zip(q, oo)):                        # the jewelled border: gold bosses with stones, beads between them
        t = float(np.degrees(np.arctan2(p[0], HEAD_Y - p[1]))) ; big = abs(t - 34) < 4.6
        if big:
            continue
        if i % 3 == 0:
            boss(pc, p + o * 0.001, o, UP, 0.0115, w, ("paper", "glass")[(i // 3) % 2], 0.42, cell="coin1")
        else:
            pc.bead(p + o * 0.003, o, 0.0042, 0.003, w); pc.bead(p + o * 0.002 + unit(np.cross(o, D[0])) * 0.0, o, 0.003, 0.003, w)
    p, o = at(34, 0.55), nt(34, 0.55); boss(pc, p + o * 0.002, o, UP, 0.0205, w, "glass", 0.42)
    for g in range(8):
        d = np.cos(g * np.pi / 4) * unit(np.cross(UP, o)) + np.sin(g * np.pi / 4) * unit(np.cross(o, np.cross(UP, o))); pc.bead(p + o * 0.003 + d * 0.0225, o, 0.0042, 0.0035, w)
    r = np.array([0.082, -0.112, 1.893])
    for i, (d, L, wd, bend, to, mat, out) in enumerate((((0.30, 0.12, 0.95), 0.185, 0.062, 0.40, (1, 0, -0.1), "wool", (0.3, -1, 0.2)), ((0.62, 0.05, 0.80), 0.250, 0.062, 0.78, (0.55, 0, -1), "wool2", (0.1, -1, 0.3)), ((0.62, 0.35, 0.62), 0.250, 0.064, 0.70, (0.6, 0.2, -1), "wool", (0.5, -0.7, 0.5)),
                                                        ((0.92, 0.10, 0.30), 0.265, 0.066, 0.80, (0.1, 0, -1), "wool", (0.2, -1, 0.2)), ((0.85, 0.02, 0.05), 0.250, 0.060, 0.66, (-0.05, 0.0, -1), "wool2", (0.2, -1, 0.0)), ((0.80, 0.25, -0.05), 0.225, 0.062, 0.62, (-0.1, 0.1, -1), "wool", (0.5, -1, 0.0)))):
        plume(pc, r + [0.004 * i, 0.006 * (i % 3), -0.004 * i], d, out, w, L, wd, bend, to, mat, "wool2" if i in (3, 5) else mat, 50 + i)
    return pc


# ================================================================ FEET
def feet(sg):
    pc = Piece("f_feet_noble." + ("L" if sg > 0 else "R")); V, N, F = boot(pc, sg, 0.088, "leather", "leather", lift=0.0055, close=0.022)
    for i in range(len(pc.v)):
        if pc.tag[i][0] == "sole":
            v = pc.v[i] = np.array(pc.v[i], float); v[:, 2] = np.where(v[:, 2] < 0.004, -0.005, v[:, 2]); hl = (v[:, 1] > -0.035) & (v[:, 2] > 0.004); v[hl, 2] += 0.007      # a thicker heel
    e = loops(F)[0]; p = gaussian_filter1d(V[e], 2.0, axis=0, mode="wrap"); o = unit((p - p.mean(0)) * [1, 1, 0]); pc.ribbon(p[::2], o[::2], body.weights(p[::2]), 0.006, 0.005, "plain", "leather", closed=True, tag="top"); return pc


run("noble", [("legs", legs), ("chest", chest), ("back", back), ("waist", waist), ("head", head), ("feet", feet)], ["trim", "damask", "nwine", "nplum", "npanel", "nbands", "velvet", "fur", "leather", "linen", "wool", "wool2", "glass", "paper", "bone"])
