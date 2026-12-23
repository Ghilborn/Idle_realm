"""Female mage_tier_2, an adept: navy linen coat with angular copper borders and wide bell sleeves with cuffs of signs over tooled bracers, tunic, pointed hood with a border of
signs over a pointed shoulder mantle clasped by a crystal, long pointed front panel with a magic circle, long half cape behind the left shoulder, woven belt with a chained spell
book and its other hangings, knitted mitts, buckled boots. Its own sheets come from mage_tier_2_tex.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *
from parts import ROW

OUTFIT = "mage_tier_2"
TILE.update({"navy": 0.5, "tunicc": 0.5, "knit": 0.10, "leath": 0.5})
ROW.update({"k_band": (0.0, 0.248, 0.125), "k_band2": (0.252, 0.498, 0.125), "k_grey": (0.502, 0.748, 0.125), "k_fray": (0.76, 0.99, 0.125),
            "w_broad": (0.0, 0.25, 0.125), "w_braid": (0.252, 0.498, 0.125), "w_strap": (0.502, 0.623, 0.0625), "w_cord": (0.627, 0.748, 0.0625), "w_plain": (0.76, 0.99, 0.125)})
ROW["k_rune"] = (0.004, 0.996, 0.125)
TILE.update(crystal=1.0)
_ip = lambda xs, ys: (lambda x: PchipInterpolator(xs, ys, extrapolate=False)(np.clip(x, xs[0], xs[-1])))
TORSOW = bone(Spine1=0.4, Spine2=0.6)


# ================================================================ small tools
def tree(V, F):
    return BVHTree.FromPolygons(np.asarray(V).tolist(), [tuple(int(i) for i in f) for f in F])


def lay(bv, F, W, O, D, lift, reach=0.4):
    """points where rays O + t D meet a mesh, lifted off it toward the ray's origin: P, N, W on the grid of O; a miss takes the nearest point"""
    sh = O.shape[:2]; o, d = O.reshape(-1, 3), np.broadcast_to(D, O.shape).reshape(-1, 3); P, N, X = np.zeros_like(o), np.zeros_like(o), np.zeros((len(o), NB))
    for i in range(len(o)):
        h = bv.ray_cast(Vector(o[i]), Vector(d[i]), reach)
        if h[0] is None:
            h = bv.find_nearest(Vector(o[i] + d[i] * 0.12))
        n = np.array(h[1]); n = n if n @ d[i] < 0 else -n; P[i] = np.array(h[0]); N[i] = n; X[i] = W[list(F[h[2]])].mean(0)
    N = unit(smooth_grid(N.reshape(sh + (3,)), 2)); return P.reshape(sh + (3,)) + N * lift, N, smooth_grid(X.reshape(sh + (NB,)), 1)


def strip(pc, P, N, W, row, mat="bands", width=None, edge=0.0, name="strip"):
    """a laid grid P[across, along] as one row of a strip sheet"""
    q = P[len(P) // 2]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); wd = width or np.linalg.norm(P[-1] - P[0], axis=1).mean(); v0, v1, ar = ROW[row]
    pc.cloth(Cloth(name, P, np.dstack([np.broadcast_to(L / (wd / ar), P.shape[:2]), np.broadcast_to(np.linspace(v0, v1, len(P))[:, None], P.shape[:2])]), mat, W))
    if edge:
        pc.ribbon(P[0], N[0], W[0], edge, edge * 0.65, "k_fray", "bands", seg=6, tag=name + "_edge")


# ================================================================ technical helpers shared with alchemist.py and mage_tier_1.py
SIMB = ("Hips", "LeftUpLeg", "LeftLeg", "RightUpLeg", "RightLeg")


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


def slab(pc, c, ax, hs, mat, w, r=0.004, tag="slab"):
    """a box with rounded corners round c: ax = its three axes, hs = half sizes; r = corner radius in the plane of the first two"""
    a = np.radians(np.arange(0, 360, 15) + 7.5); q = np.column_stack([np.cos(a), np.sin(a)]); q = np.sign(q) * (np.array(hs[:2]) - r) + q * r; n = len(q); e = min(0.0012, hs[2] * 0.4); X, Y, Z = (np.asarray(x) for x in ax)
    ring_ = lambda k, h: c + (q[:, :1] * (1 - k / hs[0])) * X + (q[:, 1:] * (1 - k / hs[1])) * Y + Z * h; R = np.concatenate([ring_(e, -hs[2]), ring_(0, -hs[2] + e), ring_(0, hs[2] - e), ring_(e, hs[2])]); F = [tuple(range(n))[::-1], tuple(range(3 * n, 4 * n))]
    for i in range(3):
        F += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    for k, f in enumerate((F[:1], F[1:2], F[2:])):                  # faces and rim apart, so the edges stay crisp
        u = np.unique(np.concatenate(f)); ix = {int(x): y for y, x in enumerate(u)}; add_boxed(pc, R[u], [[ix[int(x)] for x in g] for g in f], mat, np.broadcast_to(w, (len(u), NB)), tag)


def moved(pc, k, p, o, tilt, lean=0.0):
    """turn everything added since part k about point p: tilt swings its lower end outward, lean sideways (degrees)"""
    o = unit(np.array([o[0], o[1], 0.0])); s = np.cross(UP, o); a, b = np.radians(tilt), np.radians(lean)
    for i in range(k, len(pc.v)):
        q = pc.v[i] - p; x, y, z = q @ s, q @ o, q @ UP; x, z = x * np.cos(b) - z * np.sin(b), x * np.sin(b) + z * np.cos(b); y, z = y * np.cos(a) - z * np.sin(a), y * np.sin(a) + z * np.cos(a); pc.v[i] = p + x[:, None] * s + y[:, None] * o + z[:, None] * UP


# ================================================================ the trunk under coat and tunic: hollows bridged, hanging from bust and shoulder blades to the belt
def trunk():
    R0 = torso_shell(1.12, 1.58); zs = np.arange(1.14, 1.561, 0.01); T, Z = np.meshgrid(TH, zs); Q = R0(T, Z); z0, z1 = 1.175, 1.42; a, b = R0(TH, 0 * TH + z0), R0(TH, 0 * TH + z1); f = np.clip((zs - z0) / (z1 - z0), 0, 1)[:, None]
    L = (a + (b - a) * f) * 0.95; L = np.where((zs[:, None] > z0) & (zs[:, None] < z1), L, 0); Q = np.maximum(Q, L); Q = np.maximum(gaussian_filter(np.pad(Q, ((0, 0), (12, 12)), mode="wrap"), (1.5, 2.0))[:, 12:-12], R0(T, Z)); return ring_interp(Q, zs, TH)


RT = trunk()


def fill(V, lift):
    """push trunk points out to the bridged shape"""
    th = angle_of(V); z = V[:, 2]; r = np.hypot(V[:, 0], V[:, 1] - cy(z)); k = sstep(0.185, 0.150, np.abs(V[:, 0])) * sstep(1.535, 1.47, z) * sstep(1.14, 1.16, z)
    d = np.clip(RT(th, np.clip(z, 1.14, 1.56)) + lift - r, 0, 0.06) * k; return V + radial(th) * d[:, None]


def relax(V, F, n, keep):
    """smooth a free mesh where keep is 1"""
    E = np.array([(a, b) for f in F for a, b in zip(f, list(f[1:]) + [f[0]])]); c = np.zeros(len(V)); np.add.at(c, E[:, 0], 1); np.add.at(c, E[:, 1], 1)
    for _ in range(n):
        S = np.zeros_like(V); np.add.at(S, E[:, 0], V[E[:, 1]]); np.add.at(S, E[:, 1], V[E[:, 0]]); V = V + (S / np.maximum(c, 1)[:, None] - V) * (0.5 * keep)[:, None]
    return V


def neckhole(V, F, W, r, zb):
    """cut a neck opening: radius r in front and at the sides, straight at height zb behind; its edge evened"""
    d = lambda P: np.hypot(P[:, 0], (P[:, 1] - NECK_Y) * 0.92); c = np.array([V[f].mean(0) for f in F]); F = [f for f, k in zip(F, ((c[:, 2] > np.where(c[:, 1] > 0.008, zb, 1.50)) & (d(c) < r)) | ((c[:, 1] < -0.09) & (c[:, 2] > 1.588)) | ((c[:, 2] > 1.632) & (np.abs(c[:, 0]) < 0.12))) if not k]
    b = np.unique(np.concatenate(loops(F))); b = b[(V[b, 2] > 1.50) & (np.abs(V[b, 0]) < 0.11)]; V = V.copy(); m = b[(V[b, 1] <= 0.008) & (d(V[b]) < r + 0.012)]; k = (r / np.maximum(d(V[m]), 1e-6))[:, None]; V[m, :2] = [0, NECK_Y] + (V[m, :2] - [0, NECK_Y]) * k; m = b[(V[b, 1] > 0.008) & (np.abs(V[b, 2] - zb) < 0.014)]; V[m, 2] = zb
    u = np.unique(np.concatenate(F)); ix = np.full(len(V), -1); ix[u] = np.arange(len(u)); return V[u], [ix[f].tolist() for f in F], W[u]


# ================================================================ chest
HW = _ip([1.10, 1.17, 1.22, 1.32, 1.45, 1.55, 1.64], [0.020, 0.024, 0.034, 0.058, 0.080, 0.078, 0.072])      # half the coat's opening at height z


def chest():
    pc = Piece(f"f_chest_{OUTFIT}"); tmp = Piece("tmp"); low = lambda z: sstep(1.215, 1.245, z)
    # --- tunic and its sleeves
    V, N, F, W = skin_layer(tmp, "tunicc", lambda V: (np.abs(V[:, 0]) < 0.24) & (V[:, 2] > 1.08) & (V[:, 2] < 1.68), [((0, 0, 1.128), (0, 0, -1)), ((0.185, 0, 0), (1, 0, 0)), ((-0.185, 0, 0), (-1, 0, 0)), ((0, 0, 1.66), (0, 0, 1))], lift=0.0045, smooth=8, extra=lambda V, N: 0.002 * low(V[:, 2]), under=False)
    V, F, W = neckhole(V, F, W, 0.064, 1.594); V = fill(V, 0.0045); V = relax(V, F, 14, sstep(1.16, 1.20, V[:, 2]) * sstep(0.16, 0.12, np.abs(V[:, 0])) * sstep(1.52, 1.47, V[:, 2])); add_round(pc, V, F, "tunicc", W, torso_uv, 1.0, "tunic"); LAYERS.append((V.copy(), F, W)); TB = tree(V, F)

    def crease(V, N):
        x = np.abs(V[:, 0]); a = np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.515); e = sstep(0.24, 0.32, x) * sstep(0.545, 0.47, x); u = 0.5 - 0.5 * np.cos(a)
        return 0.2 * e * (0.0045 + 0.0060 * (0.5 + 0.5 * pipe(2 * np.pi * x / 0.034 + 1.6 * np.sin(a + 0.6) + 1.0 * np.sin(2 * a))) * (0.6 + 0.4 * u))
    Vs, Ns, Fs, Ws = skin_layer(pc, "wool", lambda V: (np.abs(V[:, 0]) > 0.13) & (np.abs(V[:, 0]) < 0.70) & (V[:, 2] > 1.38), [((0.150, 0, 0), (-1, 0, 0))] and [((0.672, 0, 0), (1, 0, 0)), ((-0.672, 0, 0), (-1, 0, 0)), ((0, 0, 1.43), (0, 0, -1))], lift=0.0055, smooth=4, extra=crease, uv=arm_uv, period=0.28, fine=not FAST, tag="sleeves")
    for sg in (1, -1):
        g = limb_grid("wristband", "arm", sg, 0.655, 0.674, 0.0068, "wool", nv=6, nu=48); plate(pc, g, 0.0025)
    # --- the tunic's front with its emblem
    z = np.linspace(1.140, 1.562, 26 if FAST else 48); q = np.linspace(-1, 1, 13 if FAST else 25); X = q[None] * (HW(z) + 0.022)[:, None]; O = np.dstack([X, 0 * X - 0.42, np.broadcast_to(z[:, None], X.shape)]); P, n, w = lay(TB, F, W, O, np.array([0, 1.0, 0]), 0.0014)
    pc.cloth(Cloth("plastron", P, np.dstack([0.5 + P[..., 0] / 0.24, (P[..., 2] - 1.14) / 0.42 * 0.985 + 0.005]), "plas", w))
    # --- standing collar, open in front
    th = np.linspace(13, 347, 50 if FAST else 90); zb = per([0, 40, 90, 180], [1.556, 1.566, 1.588, 1.590])(th); H = np.linspace(0, 1, 6); ht = per([0, 30, 90, 180], [0.040, 0.046, 0.046, 0.046])(th); d = radial(th); c0 = np.array([0, NECK_Y, 0]); bv = _BVN
    ray = lambda t, z: (lambda h: 0.05 if h is None else np.hypot(h[0], h[1] - NECK_Y))(body.ray(bv, c0 + [0, 0, z] + radial(np.array([t]))[0] * 0.13, -radial(np.array([t]))[0], 0.13)); rt = gaussian_filter1d(np.array([ray(t, 1.628) for t in th]), 2); G = np.zeros((6, len(th), 3))
    for i, h in enumerate(H):
        zz = zb + ht * h; r = np.array([min(ray(t, a), b + 0.42 * max(1.628 - a, 0)) for t, a, b in zip(th, zz, rt)]); G[i] = c0 + d * (gaussian_filter1d(r, 2) + 0.0085 + 0.0075 * h)[:, None] + UP * zz[:, None]
    cw = smooth_grid(drop_arms(body.weights(G.reshape(-1, 3), body.torso)).reshape(6, len(th), NB), 4); co = Cloth("collar", G, np.dstack([np.broadcast_to(np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[3], axis=0), axis=1))]) / (0.046 / 0.125), (6, len(th))), np.broadcast_to((0.502 + 0.246 * H)[:, None], (6, len(th)))]), "bands", cw)
    N_ = co.normals(); N_ = N_ if (N_ * d[None]).sum() > 0 else -N_; co.N = N_; I = G - N_ * 0.0035; pc.cloth(co); pc.cloth(Cloth("collar_in", I, co.UV, "bands", cw)); e = np.concatenate([G[:, 0], G[-1, 1:-1], G[::-1, -1]]); en = np.concatenate([N_[:, 0], N_[-1, 1:-1], N_[::-1, -1]]); ew = np.concatenate([cw[:, 0], cw[-1, 1:-1], cw[::-1, -1]]); pc.ribbon(e - en * 0.0017, en, ew, 0.0045, 0.0062, "k_fray", "bands", seg=6, tag="collar_edge")

    # --- the coat's top with its wide short sleeves, one cloth
    def flare(V, N):
        x = np.abs(V[:, 0]); a = np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.515); u = 0.5 - 0.5 * np.cos(a); s = sstep(0.215, 0.385, x); return 0.0075 * low(V[:, 2]) + s * (0.0125 + 0.017 * u + 0.0035 * np.sin(5 * a + 1.0) + 0.0025 * np.sin(9 * a)) + 0.0030 * np.sin(2 * np.pi * x / 0.055 + 2 * a) * sstep(0.17, 0.22, x) * sstep(0.34, 0.28, x)
    V, N, F, W = skin_layer(tmp, "navy", lambda V: (np.abs(V[:, 0]) < 0.42) & (V[:, 2] > 1.08) & (V[:, 2] < 1.68), [((0, 0, 1.135), (0, 0, -1)), ((0.378, 0, 0), (1, 0, 0)), ((-0.378, 0, 0), (-1, 0, 0)), ((0, 0, 1.66), (0, 0, 1))], lift=0.0075, smooth=10, extra=flare, under=False)
    V, F, W = neckhole(V, F, W, 0.080, 1.583); V = fill(V, 0.0145); V[:, 2] -= 0; blouse = np.exp(-((V[:, 2] - 1.275) / 0.030) ** 2) * sstep(0.2, 0.17, np.abs(V[:, 0])); a = np.radians(angle_of(V)); V = V + radial(np.degrees(a)) * (blouse * (0.0065 + 0.0050 * pipe(19 * a + np.sin(3 * a) * 1.5)))[:, None]
    V = relax(V, F, 14, sstep(1.16, 1.20, V[:, 2]) * sstep(0.16, 0.12, np.abs(V[:, 0])) * sstep(1.52, 1.47, V[:, 2])); cz = np.array([V[f].mean(0) for f in F]); fr = lambda c: (c[:, 1] < cy(c[:, 2]) - 0.02) & (np.abs(c[:, 0]) < 0.11)
    F = [f for f, k in zip(F, ~(fr(cz) & (np.abs(cz[:, 0]) < HW(cz[:, 2])))) if k]; rim = np.unique(np.concatenate(loops(F))); m = rim[fr(V[rim]) & (np.abs(np.abs(V[rim, 0]) - HW(V[rim, 2])) < 0.013) & (V[rim, 2] > 1.14)]; V[m, 0] = np.sign(V[m, 0]) * HW(V[m, 2])
    use = np.unique(np.concatenate(F)); ix = np.full(len(V), -1); ix[use] = np.arange(len(use)); V, W, F = V[use], W[use], [ix[f].tolist() for f in F]; add_round(pc, V, F, "navy", W, lambda V: np.where((np.abs(V[:, 0]) > 0.19)[:, None], arm_uv(V) * [1.0 / 0.28, 1], torso_uv(V)), 1.0, "coat"); LAYERS.append((V.copy(), F, W)); CB = tree(V, F)
    z = np.linspace(1.142, 1.580, 30 if FAST else 56); q = np.linspace(0, 1, 6)[:, None]
    for sg in (1, -1):                                             # facings down the front edges
        X = sg * (HW(z)[None] + 0.0012 + 0.047 * q); O = np.dstack([X, 0 * X - 0.42, np.broadcast_to(z, X.shape)]); P, n, w = lay(CB, F, W, O, np.array([0, 1.0, 0]), 0.0022); strip(pc, P, n, w, "k_band", edge=0.0075, name="facing")
        ay, az, ring, _ = arm_tools(sg); ph = np.arange(0, 361, 10.0); xx = np.linspace(0.3765, 0.328, 6)[:, None] * np.ones(len(ph)); D = np.stack([0 * ph, -np.sin(np.radians(ph)), np.cos(np.radians(ph))], -1); O = np.stack([sg * xx, ay(xx), az(xx)], -1) + D[None] * 0.16
        P, n, w = lay(CB, F, W, O, np.broadcast_to(-D, O.shape), 0.0022, 0.16); P[:, -1], n[:, -1], w[:, -1] = P[:, 0], n[:, 0], w[:, 0]; strip(pc, P, n, w, "k_band2", name="sleeve band"); pc.ribbon(P[0, :-1] - n[0, :-1] * 0.002, n[0, :-1], w[0, :-1], 0.0085, 0.0075, "k_fray", "bands", seg=6, closed=True, tag="sleeve edge")
    b = np.unique(np.concatenate(loops(F))); b = b[(V[b, 2] > 1.53) & (np.hypot(V[b, 0], V[b, 1] - NECK_Y) < 0.095)]; t = np.degrees(np.arctan2(V[b, 0], -(V[b, 1] - NECK_Y))) % 360; k = (t > 62) & (t < 298); b, t = b[k], t[k]; q = np.linspace(t.min(), t.max(), 60); o = np.argsort(t); P = np.column_stack([gaussian_filter1d(np.interp(q, t[o], V[b[o], i]), 1.5, mode="nearest") for i in range(3)]); pc.ribbon(P, unit(radial(q) + UP), np.column_stack([gaussian_filter1d(np.interp(q, t[o], W[b[o], i]), 1.5, mode="nearest") for i in range(NB)]), 0.0095, 0.0075, "k_fray", "bands", seg=6, tag="neck edge")
    for sg in (1, -1):                                             # wide bell sleeves from under the short ones, over the bracers: they hang from the elbow's side of the arm and clear the hip when it comes down
        low_ = lambda ph: 0.5 + 0.5 * np.cos(np.radians(ph - 214))

        def off(v, ph):
            u = low_(ph); a = np.radians(ph); g = sstep(0.25, 1.0, v) ** 1.2; return np.interp(v, [0, 0.22, 0.45, 1], [0.0095, 0.0115, 0.0190, 0.0260]) + 0.128 * u ** 1.4 * g + 0.014 * np.sin(np.radians(ph - 214)) ** 2 * g + 0.0095 * g * pipe(7 * a + 1 + 1.5 * v, 0.2) + 0.0026 * np.sin(24 * v + 2 * np.sin(2 * a)) * sstep(0.30, 0.42, v) * sstep(0.95, 0.6, v)
        g = limb_grid("bell", "arm", sg, 0.305, lambda p: 0.574 + 0.046 * low_(p), off, "navy", nv=64, nu=116); g.margin = 0.006; g.weight_fix = 0.0; g.W = gaussian_filter1d(g.W, 1.5, axis=0, mode="nearest"); pc.cloth(g); k = int(0.40 * g.P.shape[0]); pc.cloth(Cloth("bell lining", (g.P - run_offset(g, 0.0032))[k:], g.UV[k:], "tunicc", g.W[k:], wrap=True), flip=True)
        hem_band(pc, g, "top", 0.058, "k_rune", "runeb", 0.0022, 0.001); q_, n_, w_ = edge_of(g, "top")[:3]; pc.ribbon(q_ - n_ * 0.0015, n_, w_, 0.0085, 0.0075, "k_fray", "bands", seg=6, closed=True, tag="bell edge")
    zs = np.linspace(1.15, 1.565, 40); O = np.stack([0 * zs, 0 * zs + 0.35, zs], -1)[None]; P, n, w = lay(CB, F, W, np.repeat(O, 3, 0), np.array([0, -1.0, 0]), 0.0004); pc.ribbon(P[1], n[1], w[1], 0.0040, 0.0030, "plain", "navy", seg=6, tag="back seam"); return pc


_BVN = body._sub((body.arm_w < 0.3) & (body.mask(["Head"]) < 0.5)); _BVS = body._sub((body.arm_w < 0.9) & (body.mask(["Head"]) < 0.5))


# ================================================================ legs: trousers, coat skirt with inner panels, the tunic's tail
def leg_uv2(V):
    s = np.where(V[:, 0] >= 0, 1, -1); yc = np.interp(V[:, 2], [0.1, 0.35, 0.6, 1.1], [-0.03, -0.045, -0.055, -0.075]); a = np.arctan2(V[:, 1] - yc, (np.abs(V[:, 0]) - 0.125) * -1); return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.55, V[:, 2] + 0 * s])


ZT = 1.205                                                          # top of the skirt, under the belt
X0 = _ip([0.18, 0.50, 0.85, 1.00, 1.10, 1.20], [0.150, 0.124, 0.088, 0.066, 0.045, 0.026])      # the coat's front edge, metres from the midline
HEM = _ip([0, 25, 45, 75, 110, 150, 180], [0.200, 0.200, 0.205, 0.262, 0.268, 0.232, 0.222])      # hem height by angle: lower at the corners, all under 0.30
NQ = 9


def coat_share(th, z):
    """how far the coat goes with the leg of its own side: 1, but 0 in the middle of the back above the split"""
    return 1 - np.exp(-((180 - np.abs(th)) / 24.0) ** 2) * sstep(0.60, 0.76, z)


def _w0(th, z):
    """the start for the draping: behind as the split coat, in front a strip in the middle shares both legs"""
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); f = np.sin(np.pi / 2 * np.clip(skirtR(th, z) * np.sin(np.radians(th)) / 0.10, -1, 1)); s = np.where(np.abs(th) < 90, f, np.where(th >= 0, 1, -1) * coat_share(th, z)); return skirtW(th, z, 1) * ((1 + s) / 2)[..., None] + skirtW(th, z, -1) * ((1 - s) / 2)[..., None]


_SW = []


def coatW(th, z):
    """weights of the coat's skirt and the front panel, fitted to one cloth, slit behind, draped over the moving legs"""
    if not _SW:
        li = lambda xs, ys: (lambda x: np.interp(x, xs, ys)); _SW.append(drape_weights(lambda t, q: skirtR(t, q) + 0.0125 + 0.006 * sstep(1.0, 0.5, q), _w0, 0.185, 1.20, li([0.14, 0.6, 1.0, 1.1], [1.32, 1.22, 1.07, 1.0]), calm=1.5, cut=lambda t, q: (t > 176) & (q < 0.655), store=f"{ART}/{OUTFIT}/source/skirt_weights.npz"))
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); k = sstep(0.72, 0.64, z); return _SW[0](th * (1 - k) + np.clip(th, -177.5, 177.5) * k, z)


def capeW(th, z):
    """the same for a cloth that hangs behind both halves: no slit"""
    t = np.asarray(th, float) % 360; k = sstep(158, 212, t)[..., None]; return coatW(np.minimum(t, 177.5), z) * (1 - k) + coatW(np.where(t > 182.5, t - 360, -177.5), z) * k


TT = []


def clear(P, gap, z0=0.72):
    """push a grid round the hips out (never in) until it lies gap over the trousers"""
    Q = P.reshape(-1, 3); a = angle_of(Q); D = radial(a); O = pol(a, Q[:, 2], 0 * a); r0 = np.hypot(Q[:, 0], Q[:, 1] - cy(Q[:, 2])); r = np.zeros(len(Q))
    for i in np.flatnonzero(Q[:, 2] > z0):
        h = TT[0].ray_cast(Vector(O[i] + D[i] * 0.4), Vector(-D[i]), 0.4); r[i] = 0 if h[0] is None else (np.array(h[0]) - O[i]) @ D[i]
    n = np.maximum((r + gap - r0).reshape(P.shape[:2]), 0); n = np.maximum(gaussian_filter(n, 1.5, mode="nearest"), n); n = gaussian_filter(n, 1.0, mode="nearest"); return P + radial(a).reshape(P.shape) * n[..., None]


def coat_sheet():
    """one cloth for the coat's skirt and its inner panels: from 2 degrees left of the front round the back to 2 degrees right of it, two columns on each other at 180"""
    nv, nh = (44, 52) if FAST else (76, 96); zr = np.linspace(0, 1, nv); q = np.concatenate([np.linspace(0, 1, NQ), np.linspace(0, 1, nh - NQ + 1)[1:] + 1]); T, Z = np.zeros((nv, nh)), np.zeros((nv, nh))
    for _ in range(4):
        Z = HEM(T)[:1] + (ZT - HEM(T)[:1]) * zr[:, None] if _ else np.linspace(0.2, ZT, nv)[:, None] * np.ones(nh); e0 = np.degrees(np.arctan2(X0(Z), skirtR(0 * Z, Z) + 0.012)); i0 = np.degrees(np.arctan2(np.interp(Z, [0.2, 0.69, 1.0, 1.17], [0.044, 0.040, 0.013, 0.003]), skirtR(0 * Z, Z) + 0.012)); T = np.where(q[None] <= 1, i0 + (e0 - i0) * q[None], e0 + (180 - e0) * (q[None] - 1))
    lay_ = 0.0095 + 0.004 * sstep(1.0, 0.7, Z); P = skirt_point(T, Z, lay_); w = np.exp(-((180 - T) / 16.0) ** 2) * sstep(0.70, 0.22, Z); P[..., 0] += 0.024 * w * 1.0
    M = P[:, ::-1] * [-1, 1, 1]; f2 = skirt_point(-T[:, ::-1], Z[:, ::-1], lay_[:, ::-1]); f2[..., 0] -= 0.024 * w[:, ::-1]; M = f2; mid = 0.5 * (P[:, -1] + M[:, 0]); k = sstep(0.62, 0.70, Z[:, -1])[:, None]; P[:, -1] = P[:, -1] * (1 - k) + mid * k; M[:, 0] = M[:, 0] * (1 - k) + mid * k
    P = np.concatenate([P, M], 1); T = np.concatenate([T, -T[:, ::-1]], 1); Z = np.concatenate([Z, Z[:, ::-1]], 1); W = coatW(T, Z); P = clear(P, 0.0085); c = Cloth("coat_skirt", P, np.dstack([0 * Z, 0 * Z]), "coat", W, margin=0.0115, weight_fix=0.15, pin_curve=sstep(1.19, 1.08, Z[:, 0])); c.th, c.z = T, Z; c.max_off, c.sigma = 0.014, 5.0; c.hidden = True; c.is_layer = True; c.nh = nh; return c


def arc(P, ax):
    L = np.cumsum(np.linalg.norm(np.diff(P, axis=ax), axis=2), ax); return np.concatenate([np.zeros_like(np.take(L, [0], ax)), L], ax)


def cut_coat(pc, c):
    nh = c.nh; up = c.z[:, nh - 1] > 0.665
    for X in (c.P, c.W):                                           # the two halves are one above the split
        m = 0.5 * (X[:, nh - 1] + X[:, nh]); X[up, nh - 1] = m[up]; X[up, nh] = m[up]
    n = c.normals(out_pol)
    for sg in (1, -1):
        s = slice(0, nh) if sg > 0 else slice(2 * nh - 1, nh - 1, -1); P, W, N, Z = c.P[:, s], c.W[:, s], n[:, s], c.z[:, s]
        # the coat from its front edge to the middle of the back
        a = NQ - 1; p, w, o = P[:, a:], W[:, a:], N[:, a:]; L = arc(p, 1); t = L[:, -1:]; b = np.minimum(0.21, 0.45 * t); U = np.where(L <= b, L / 0.86, np.where(L >= t - b, 1 - (t - L) / 0.86, b / 0.86 + (L - b) / np.maximum(t - 2 * b, 1e-6) * (1 - 2 * b / 0.86))); vv = arc(p, 0) / 1.02
        if sg > 0:
            log(f"coat half: hem {t[0, 0]:.3f} m, waist {t[-1, 0]:.3f} m, height {vv.max() * 1.02:.3f} m, hem z {p[0, :, 2].min():.3f}..{p[0, :, 2].max():.3f}")
        pc.cloth(Cloth("coat half", p, np.dstack([U, np.minimum(vv, 0.995)]), "coat", w)); k = ~up; path = np.concatenate([p[k, -1][::-1], p[0, -2:0:-1], p[:, 0]]); pn = np.concatenate([o[k, -1][::-1], o[0, -2:0:-1], o[:, 0]]); pw = np.concatenate([w[k, -1][::-1], w[0, -2:0:-1], w[:, 0]])
        pc.ribbon(path - pn * 0.001, pn, pw, 0.0080, 0.0050, "k_fray", "bands", seg=6, tag="coat edge")
    # --- the long front panel, laid 1 : 1 on its sheet, moving with the coat's cloth
    k = nh - nh // 4; F = Cloth("", np.concatenate([c.P[:, 2 * nh - k:], c.P[:, :k]], 1), None, "", np.concatenate([c.W[:, 2 * nh - k:], c.W[:, :k]], 1)); O = run_offset(F, 0.0065); hw = lambda z: np.interp(z, [0.30, 0.62, 0.95, 1.17], [0.078, 0.092, 0.086, 0.070])
    m, q = (90, 21) if not FAST else (58, 15); a = np.linspace(-1, 1, q); A, V = np.meshgrid(a, np.linspace(0, 1, m)); zb = 0.297 - 0.075 * (1 - np.abs(A)); Zp = zb + (1.166 - zb) * V; X = A * hw(Zp); nv, nu = F.P.shape[:2]; fu, fv = np.full(X.shape, (nu - 1) / 2.0), np.zeros(X.shape); lo = F.P[:, :, 2]
    for _ in range(5):
        for ix in np.ndindex(X.shape):
            g = fu[ix]; j0 = int(min(max(np.floor(g), 0), nu - 2)); col = lo[:, j0] + (lo[:, j0 + 1] - lo[:, j0]) * (g - j0); fv[ix] = np.interp(Zp[ix], col, np.arange(nv)); i0 = int(min(fv[ix], nv - 2)); row = F.P[i0, :, 0] + (F.P[i0 + 1, :, 0] - F.P[i0, :, 0]) * (fv[ix] - i0); h = slice(nu // 2 - nu // 4, nu // 2 + nu // 4); fu[ix] = np.interp(X[ix], np.maximum.accumulate(row[h]) + np.arange(h.stop - h.start) * 1e-7, np.arange(h.start, h.stop))
    Q = F.at(fv, fu) + F.at(fv, fu, O); S_ = smooth_grid(Q, 8); Q[..., 1] = np.minimum(S_[..., 1], Q[..., 1] + 0.3 * (S_[..., 1] - Q[..., 1])) - 0.0012 - 0.0095 * sstep(1.06, 0.90, Zp)
    w = smooth_grid(F.at(fv, fu, F.W), 1); mid = np.abs(a) < 0.30; w = w + sstep(0.76, 0.46, np.abs(a))[None, :, None] * (w[:, mid].mean(1, keepdims=True) - w); t = Cloth("front panel", Q, np.dstack([0.5 + X / 0.22, (Zp - 0.21) / 0.96]), "fpanel", w); pc.cloth(t)
    for e in ("e0", "e1", "hem"):
        q_, n_, w_ = edge_of(t, e)[:3]; pc.ribbon(q_, n_, w_, 0.0075, 0.0055, "k_fray", "bands", seg=6, tag="panel edge")
    q_, n_, w_ = (x[len(a) // 2] for x in edge_of(t, "hem")[:3]); pc.bead(q_ + DOWN * 0.010, DOWN, 0.0065, 0.0130, w_, "plain", drop=0.5, tag="panel drop")
    i = np.flatnonzero(up); pc.ribbon(c.P[i, nh - 1], n[i, nh - 1], c.W[i, nh - 1], 0.0040, 0.0030, "plain", "navy", seg=6, tag="back seam")


def legs():
    pc = Piece(f"f_legs_{OUTFIT}"); rx = run_extra(0.0060, 0.0050, 0.013)

    def loose(V, N):
        s = np.where(V[:, 0] >= 0, 1, -1); z = V[:, 2]; i = np.clip(-N[:, 0] * s, 0, 1); a = np.arctan2(V[:, 1] + 0.05, np.abs(V[:, 0]) - 0.13); k = sstep(0.98, 0.80, z) * (1 - 0.85 * i * sstep(0.60, 0.78, z)); f = sstep(0.74, 0.60, z) * sstep(0.30, 0.38, z)
        return rx(V, N) * (1 - 0.70 * sstep(0.93, 0.99, z) * sstep(0.2, 0.6, -N[:, 1])) + k * 0.0008 + f * sstep(0.70, 0.60, z) * (0.0035 + 0.0055 * (0.5 + 0.5 * pipe(2 * np.pi * z / 0.050 + 1.4 * np.sin(a) + 0.8 * np.sin(2 * a + 1))))
    Vt, _n, Ft, Wt = skin_layer(Piece("tmp"), "wool2", lambda V: (V[:, 2] > 0.27) & (V[:, 2] < 1.23) & (np.abs(V[:, 0]) < 0.35), [((0, 0, 1.175), (0, 0, 1)), ((0, 0, 0.315), (0, 0, -1))], lift=0.0060, smooth=6, extra=loose, uv=leg_uv2, period=0.55, tag="trousers")
    th = angle_of(Vt); r_ = np.hypot(Vt[:, 0], Vt[:, 1] - cy(Vt[:, 2])); k = (sstep(0.92, 1.00, Vt[:, 2]) * sstep(105, 80, np.abs(th)) * sstep(14, 27, np.abs(th)) * sstep(0.80, 0.92, r_ / skirtR(th, np.clip(Vt[:, 2], 0.12, 1.25))))[:, None]; Wt = Wt * (1 - k) + coatW(th, Vt[:, 2]) * k; TT.append(tree(Vt, Ft)); up = np.array([Vt[list(f)][:, 2].mean() for f in Ft]) > 0.50
    for q, m in ((up, "tunicc"), (~up, "wool2")):                  # above the knee in the tunic's cloth, that of the front panel: where a lifted thigh presses into the panel it reads as a fold of it
        add_round(pc, Vt, [f for f, x in zip(Ft, q) if x], m, Wt, leg_uv2, 0.55, "trousers")
    for sg in (1, -1):                                             # folded cuffs
        g = limb_grid("cuff", "leg", sg, lambda p: 0.302 + 0.006 * np.cos(np.radians(p)), lambda p: 0.408 + 0.004 * np.sin(np.radians(2 * p)), lambda v, p: 0.0185 + 0.0035 * v + 0.0015 * np.sin(np.radians(3 * p + 40)), "wool2", nv=14, nu=64); plate(pc, g, 0.0045); band_ = g.P[1]; pc.ribbon(band_ + unit(outward(g)[1]) * 0.0004, outward(g)[1], g.W[1], 0.0045, 0.0030, "k_fray", "bands", seg=6, closed=True, tag="cuff seam")
    c = coat_sheet(); CLOTHS.append((pc, c, lambda p: cut_coat(p, c)))
    # folded waistband
    T = np.linspace(-180, 180, 73 if FAST else 145)[:-1]; H = np.linspace(0, 1, 7); Z = 1.150 + 0.084 * H[:, None] + 0.006 * np.cos(np.radians(T)) * 0; Z = np.broadcast_to(Z, (7, len(T))); r = hipR(T, np.clip(Z, 1.10, 1.25)[0:1] * 0 + 1.19); r = np.maximum(np.maximum(hipR(0 * Z + T, Z), 0), 0.0) + 0.0185 + 0.0050 * np.sin(np.pi * H)[:, None]; P = pol(0 * Z + T, Z, gaussian_filter(np.pad(r, ((0, 0), (6, 6)), mode="wrap"), (1.0, 1.5))[:, 6:-6]); w = hipW(0 * Z + T, Z)
    g = Cloth("waistband", P, np.dstack([np.broadcast_to(np.arange(len(T) + 1) / len(T) * 2, (7, len(T) + 1)), np.broadcast_to(Z[:, :1] * 2, (7, len(T) + 1))]), "navy", w, wrap=True); plate(pc, g, 0.0045); return pc


# ================================================================ the half cape behind her left shoulder
def back():
    pc = Piece(f"f_back_{OUTFIT}"); nv, nu = (74, 40) if FAST else (120, 72); q = np.linspace(0, 1, nu); xs = -0.002 + 0.174 * q; S = np.linspace(0, 1, nv); P = np.zeros((nv, nu, 3)); fallz = np.zeros((nv, nu)); hem = 0.262 + 0.034 * q
    for j, x in enumerate(xs):
        y0 = -0.022 + 0.004 * q[j]; H = []
        for y in np.arange(y0, 0.16, 0.005):
            h = _BVS.ray_cast(Vector((x, y, 1.75)), Vector(DOWN), 0.60)
            if h[0] is not None and h[0].z > 1.25 and h[1].z > 0:
                p = (y, h[0].z)
                while len(H) > 1 and (H[-1][1] - H[-2][1]) * (p[0] - H[-2][0]) <= (p[1] - H[-2][1]) * (H[-1][0] - H[-2][0]):
                    H.pop()
                H.append(p)
        H = np.array(H); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(H, axis=0).T))]); total = L[-1] + H[-1, 1] - hem[j]; al = (1 - S) * total; P[:, j, 0] = x; P[:, j, 1] = np.where(al < L[-1], np.interp(al, L, H[:, 0]), H[-1, 0]); P[:, j, 2] = np.where(al < L[-1], np.interp(al, L, H[:, 1]), H[-1, 1] - (al - L[-1])); fallz[:, j] = np.maximum(al - L[-1], 0)
    P[..., 1] = gaussian_filter(P[..., 1], (1.5, 2.5), mode="nearest"); P[..., 2] = gaussian_filter(P[..., 2], (1.2, 2.5), mode="nearest"); c = Cloth("half_cape", P, None, "hcape"); n = c.normals(lambda P: np.stack([0 * P[..., 0], P[..., 1] + 0.05, P[..., 2] - 1.4], -1)); f = fallz; lift = 0.0205
    P = P + n * lift; Q = q[None] + 0 * f; P[..., 0] += (Q - 0.30) * 0.185 * sstep(0.0, 0.95, f) + 0.004 * sstep(0, 0.5, f); amp = 0.0010 + 0.0125 * sstep(0.02, 0.60, f); P[..., 1] += amp * (0.8 + pipe(2 * np.pi * 4.2 * Q + 0.9 + 0.7 * np.sin(2.5 * f), 0.05)) + 0.030 * sstep(0.25, 0.75, f)
    Z = P[..., 2]; th = angle_of(P); r = np.hypot(P[..., 0], P[..., 1] - cy(Z)); need = np.where(Z < 1.24, np.maximum(hipR(th, np.clip(Z, 0.12, 1.25)) + 0.043 * sstep(1.24, 1.20, Z), np.where(Z < 1.13, skirtR(th, np.clip(Z, 0.12, 1.25)) + 0.034, 0)), 0) + (amp * (0.4 + 0.5 * pipe(2 * np.pi * 4.2 * Q + 0.9 + 0.7 * np.sin(2.5 * f), 0.05))); r2 = np.where(Z < 1.24, np.maximum(r, need), r); r2 = np.maximum(gaussian_filter(r2, (2.0, 1.0), mode="nearest"), r2 - 0.004); P = pol(th, Z, r2)
    W0 = drop_arms(body.weights(P.reshape(-1, 3), body.torso)).reshape(nv, nu, NB); k = sstep(1.18, 1.00, Z)[..., None]; W1 = capeW(angle_of(P), np.maximum(Z, 0.12)); W = smooth_grid(W0 * (1 - k) + W1 * k, 8); c = Cloth("half_cape", P, None, "hcape", W, margin=0.010, weight_fix=0.0, pin_curve=sstep(1.50, 1.38, Z[:, nu // 2])); c.max_off, c.sigma, c.on_layers = 0.022, 6.0, 0.010; A_, B_ = arc(P, 1), arc(P, 0); t = A_[:, -1:]; b = np.minimum(0.055, 0.4 * t)
    c.UV = np.dstack([0.5 + (A_ - t / 2) / 0.44, np.clip((B_ + 0.262 - 0.25) / 1.37, 0, 0.995)]); log(f"cape: width {t[0, 0]:.3f} hem, {t[-1, 0]:.3f} top, length {B_.max():.3f}")

    def trim(p):
        n = c.normals(lambda P: np.stack([0 * P[..., 0], P[..., 1] + 0.05, P[..., 2] - 1.4], -1)); ring = lambda X: np.concatenate([X[0], X[1:, -1], X[-1, -2::-1], X[-2:0:-1, 0]]); [hem_band(p, c, e, 0.040, "k_band", "bands", 0.0022, 0.001) for e in ("e0", "e1", "hem")]; p.ribbon(ring(c.P) - ring(n) * 0.001, ring(n), ring(c.W), 0.0085, 0.0055, "k_fray", "bands", seg=6, closed=True, tag="cape edge")
        # gathered top: a rolled band and a round pin, so it looks held when worn alone
        i = nv - 3; g = np.linspace(0, nu - 1, 24); u = c.at(np.full(24, float(i)), g); un = unit(c.at(np.full(24, float(i)), g, n)); uw = c.at(np.full(24, float(i)), g, c.W); p.ribbon(u + un * 0.002, un, uw, 0.022, 0.007, "k_band2", "bands", flat=True, tag="cape top"); m = 12; brooch(p, u[m] + un[m] * 0.004, un[m], unit(u[m + 1] - u[m - 1]), uw[m], 0.0130, pin=False)
    CLOTHS.append((pc, c, trim)); return pc


def brooch(pc, p, o, along, w, R=0.022, pin=True):
    """round brass brooch: heavy ring, worked middle, a pin with a leaf-shaped end"""
    o = unit(o); a = unit(along - (along @ o) * o); b = np.cross(o, a); pc.disc(p + o * 0.001, o, b, R * 0.92, w, "medal", 0.004, seg=20, tag="brooch"); pc.torus(p + o * 0.002, o, R, R * 0.17, w, seg=24, ring=8, tag="brooch")
    if pin:
        for s, L in ((1, 0.95), (-1, 1.25)):
            u = np.linspace(0, 1, 8)[:, None]; pc.ribbon(p + o * 0.004 + (a * s * 0.94 - b * s * 0.34) * (R * 0.95 + u * R * L), o, w, R * 0.36, R * 0.22, "plain", seg=8, tag="pin", taper=[0.8, 1.0, 1.05, 0.8, 0.5, 0.12])


def gem(pc, p, ax, o, L, r, w, mat="crystal"):
    """a cut stone with flat faces, its long axis ax, one face toward o"""
    ax = unit(ax); o = unit(o - (o @ ax) * ax); s = np.cross(ax, o); a = np.radians(np.arange(6) * 60 + 30); d = o * np.cos(a)[:, None] + s * np.sin(a)[:, None]; R = [np.repeat((p + ax * h * L)[None], 6, 0) + d * k * r for h, k in ((-0.5, 0.03), (-0.20, 1.0), (0.22, 0.92), (0.5, 0.03))]
    for i in range(3):
        for j in range(6):
            q = np.array([R[i][j], R[i][(j + 1) % 6], R[i + 1][(j + 1) % 6], R[i + 1][j]]); q = q if np.cross(q[1] - q[0], q[2] - q[0]) @ (q.mean(0) - p) > 0 else q[::-1]; h = (q - p) @ ax / L + 0.5; pc.add(q, [(0, 1, 2, 3)], np.column_stack([j / 6 + np.array([0.02, 0.14, 0.14, 0.02]), h]), mat, w, smooth=False, tag="crystal")


def clasp(pc, p, o, w):
    """the crystal in its brass setting"""
    d = unit(UP - (UP @ o) * o); s = np.cross(d, o); a = np.arange(28) / 28 * 2 * np.pi; brooch(pc, p - o * 0.002, o, s, w, 0.0235, pin=False)
    pc.ribbon(p + o * 0.004 + s * (np.cos(a) * 0.0165)[:, None] + d * (np.sin(a) * 0.0265)[:, None], o, w, 0.0050, 0.0050, "plain", closed=True, tag="setting"); gem(pc, p + o * 0.0095, d, o, 0.062, 0.0125, w)
    for e, k in ((1, 1), (1, -1), (-1, 1), (-1, -1)):              # four claws
        u = np.linspace(0, 1, 7)[:, None]; b = s * k * 0.0150 + d * e * 0.0135; pc.ribbon(p + o * 0.003 + b * (1 - 0.62 * u ** 2) + d * e * 0.003 * u + o * 0.0175 * np.sin(u * np.pi / 2), o, w, 0.0044, 0.0036, "plain", seg=6, tag="claw", taper=[1, 1, 0.95, 0.9, 0.8, 0.6, 0.35])


# ================================================================ waist
RC = lambda t, z: np.maximum(skirtR(t, np.clip(z, 0.12, 1.25)) + 0.0155 + 0.0085 * sstep(38, 28, np.abs((np.asarray(t, float) + 180) % 360 - 180)) * sstep(1.14, 1.12, z), hipR(t, np.clip(z, 0.12, 1.25)) + 0.0165)      # the coat's outer face


def shape_pouch(pc, p, o, width, height, depth):
    """gives the last pouch's body a full, flat bottom with rounded corners"""
    i = max(k for k, t in enumerate(pc.tag) if t[0] == "pouch"); n = len(pc.v[i]); nu = 41 if n == 18 * 41 else 25; nv = n // nu; A = np.arange(nu) / (nu - 1) * 2 * np.pi; V = np.linspace(0, 1, nv); sq = lambda x, e: np.sign(x) * np.abs(x) ** e; s = np.cross(UP, o); q = np.array([0.0, 0.0, 0.02, 0.07] + list(np.linspace(0.16, 1, nv - 4)))
    g = np.interp(q, [0, 0.02, 0.07, 0.16, 0.6, 1], [0.86, 0.93, 0.98, 1.0, 0.97, 0.90]); d = np.interp(q, [0, 0.02, 0.07, 0.2, 0.5, 1], [0.72, 0.85, 0.96, 1.0, 0.96, 0.66]); g[0] = d[0] = 0.02
    pc.v[i] = (p + s * (sq(np.cos(A), 0.5)[None] * g[:, None] * width / 2)[..., None] + o * ((sq(np.sin(A), 0.6)[None] * d[:, None] * 0.5 + 0.5) * depth)[..., None] + UP * ((q - 1) * height)[:, None, None]).reshape(-1, 3)


def book(pc, p, o, w, W=0.108, H=0.148, D=0.040):
    """the spell book hanging from its top edge p, cover outward: boards, spine, pages, strap with a clasp, a ring sign with a stone on the cover"""
    s = np.cross(UP, o); t = 0.0045; m = p + o * (D / 2) + DOWN * (H / 2)
    for h in (-1, 1):
        slab(pc, m + o * h * (D / 2 - t / 2), (s, UP, o), (W / 2, H / 2, t / 2), "leath", w, 0.007, "book_board")
    slab(pc, m - s * 0.001, (s, UP, o), (W / 2 - 0.004, H / 2 - 0.006, D / 2 - t), "paper", w, 0.003, "book_pages"); a = np.linspace(-90, 90, 9); y = np.linspace(-1, 1, 12) * H / 2
    G = np.stack([m + UP * k + s * (W / 2 - 0.003 + 0.0085 * np.cos(np.radians(a)))[:, None] + o * (np.sin(np.radians(a)) * D / 2)[:, None] for k in y]); pc.cloth(Cloth("book_spine", G, np.dstack([np.broadcast_to(a / 90 * 0.06, G.shape[:2]), np.broadcast_to(y[:, None] * 2, G.shape[:2])]), "leath", np.broadcast_to(w, G.shape[:2] + (NB,)).copy()))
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
    pc = Piece(f"f_waist_{OUTFIT}"); belt(pc, z=1.158, width=0.076, thick=0.0050, off=0.0245, row="w_broad", mat="lbelt", buckle_th=None); at = belt(pc, z=1.158, width=0.038, thick=0.0045, off=0.0295, row="w_braid", mat="lbelt", buckle_th=-9, buckle_size=1.22, tongue=0.300, tongue_th=-32, holes=0, clear=0.026)
    belt(pc, z=lambda t: 1.094 + 0.027 * np.sin(np.radians(t)), width=0.022, thick=0.0040, off=0.0030, R=RC, row="w_strap", mat="lbelt", buckle_th=None); belt(pc, z=lambda t: 1.090 - 0.030 * np.sin(np.radians(t)), width=0.022, thick=0.0040, off=0.0075, R=RC, row="w_strap", mat="lbelt", buckle_th=None)
    B0 = lambda t, z: np.maximum(hipR(np.array([t]), np.array([1.158]))[0] + 0.0345 if z > 1.114 else 0, float(RC(np.array([float(t)]), np.array([z]))[0]) + (0.0115 if z > 1.05 else 0.003))

    legw = lambda t: coatW(np.array([float(t)]), np.array([0.97]))[0]          # hangs with the coat's own cloth under it

    def spot(t, z, off, leg):
        t, z = float(t), float(z); p = pol(np.array([t]), np.array([z]), np.array([float(RC(np.array([t]), np.array([z]))[0]) + off]))[0]; _q, o, w = hip_point(t, z, 0.03, leg); return p, o, w

    def hanger(t, z1, leg, width=0.017, z0=1.199, rv=(0.35, 0.62), row="w_strap", dt=0.0, thick=0.0036):
        """strap over the belt and down to z1"""
        zz = np.linspace(z0, z1, 18); tt = t + dt * np.linspace(0, 1, 18); r = np.array([B0(a, z) for a, z in zip(tt, zz)]); r = np.maximum(gaussian_filter1d(r, 1.2, mode="nearest"), r - 0.002) + 0.002; P = pol(tt, zz, r); O = radial(tt); w = np.array([hip_point(a, z, 0.03, leg * float(sstep(1.12, 1.0, z)))[2] for a, z in zip(tt, zz)]); pc.ribbon(P, O, w, width, thick, row, "lbelt", flat=row != "w_cord", tag="hanger")
        for v in rv or ():
            k = int(v * 17) if False else int(np.argmin(np.abs(zz - (1.112 - v * (1.112 - z1))))); rivets(pc, [P[k] + O[k] * 0.0018], [O[k]], [w[k]], 0.0042)
        return P[-1], O[-1], w[-1]
    old = ROW["cord"]; ROW["cord"] = ROW["strap"]
    # --- her right: pouch, clear flask, round leather flask
    for t in (-109, -123):
        hanger(t, 1.052, 0.15, rv=(0.45,))
    p, o, w = spot(-116, 1.066, 0.0015, 0.20); pouch(pc, p, o, w, 0.108, 0.128, 0.040, "leath", "leath"); shape_pouch(pc, p, o, 0.108, 0.128, 0.040); s = np.cross(UP, o); q = np.linspace(0, 1, 10)[:, None]; pc.ribbon(p + o * (0.0475 + 0.004 * np.sin(np.pi * q)) + DOWN * (0.022 + 0.078 * q), o, w, 0.014, 0.0035, "w_strap", "lbelt", flat=True, tag="pouch strap"); buckle(pc, p + o * 0.054 + DOWN * 0.066, o, DOWN, w, 0.013)
    hanger(-58, 1.052, 0.35); p, o, w = spot(-58, 0.945, 0.0, 0.45); w = 0.5 * (w + legw(-58)); r = 0.041; prof = smooth_prof([(0, 0.004), (0.002, r * 0.55), (0.014, r * 0.88), (0.038, r), (0.062, r * 0.84), (0.078, r * 0.46), (0.090, r * 0.29), (0.122, r * 0.27), (0.128, r * 0.37), (0.133, r * 0.37)], 24); c = p + o * (r + 0.001) + DOWN * 0.030
    a = np.arange(21) / 20 * 2 * np.pi; sd = np.cross(UP, o); G = c + UP * prof[:, :1, None] + (sd * np.cos(a)[:-1, None] + o * np.sin(a)[:-1, None])[None] * prof[:, 1:, None]; pc.cloth(Cloth("flask", G, np.dstack([np.broadcast_to(a / (2 * np.pi), (24, 21)), np.broadcast_to(prof[:, :1] / 0.133, (24, 21))]), "flask", np.broadcast_to(w, (24, 20, NB)).copy(), wrap=True))
    lathe(pc, c + UP * 0.126, UP, [(0, r * 0.25), (0.010, r * 0.27), (0.024, r * 0.33), (0.026, r * 0.30), (0.026, 0.0005)], w, "wood", 14, 1.0, o, tag="cork"); d = sd * np.cos(a[:-1])[:, None] + o * np.sin(a[:-1])[:, None]; pc.ribbon(c + UP * 0.112 + d * r * 0.31, d, w, 0.011, 0.0035, "w_strap", "lbelt", closed=True, flat=True, tag="flask collar")
    u = np.linspace(0, 1, 6)[:, None]; pc.ribbon(c - o * r * 0.30 + UP * (0.112 + 0.045 * u) - o * 0.022 * u, o, w, 0.013, 0.0035, "w_strap", "lbelt", flat=True, tag="flask loop")
    p, o, w = spot(-90, 0.905, 0.0015, 0.45); w = 0.5 * (w + legw(-90)); r = 0.037; c = p + o * (r + 0.001); lathe(pc, c, UP, smooth_prof([(-r, 0.001), (-r * 0.92, r * 0.42), (-r * 0.5, r * 0.88), (0, r), (r * 0.5, r * 0.88), (r * 0.90, r * 0.46), (r * 1.10, r * 0.30), (r * 1.45, r * 0.28)], 20), w, "leath", 22, 1.0, o, tag="round flask"); lathe(pc, c, UP, [(r * 1.22, r * 0.31), (r * 1.26, r * 0.37), (r * 1.40, r * 0.37), (r * 1.44, r * 0.30)], w, "trim", 14, 1.0, o, tag="flask neck") if False else pc.torus(c + UP * r * 1.30, UP, r * 0.31, r * 0.08, w, seg=14, ring=6, tag="flask neck"); lathe(pc, c, UP, [(r * 1.44, r * 0.25), (r * 1.80, r * 0.30), (r * 1.82, 0.0005)], w, "wood", 12, 1.0, o, tag="cork")
    sd = np.cross(UP, o); a = np.linspace(0, 2 * np.pi, 25)[:-1]
    for e1, e2 in ((sd, UP), (o, UP), (sd, o)):
        d = e1 * np.cos(a)[:, None] + e2 * np.sin(a)[:, None]; pc.ribbon(c + d * (r + 0.0012), d, w, 0.0048, 0.0034, "w_strap", "lbelt", seg=6, closed=True, tag="flask cords")
    for k in (-1, 1):
        u = np.linspace(0, 1, 14)[:, None]; e = pol(np.array([-90.0]), np.array([1.125]), np.array([B0(-90.0, 1.125) + 0.002]))[0]; q0 = c + UP * r * 1.3; Q = q0 * (1 - u) + e * u + sd * k * (r * 0.33 * (1 - u) + 0.006 * u); rr_ = np.array([B0(-90.0, float(z)) + 0.001 for z in Q[:, 2]]); now = np.hypot(Q[:, 0], Q[:, 1] - cy(Q[:, 2])); Q = Q + o * np.maximum(rr_ - now, 0)[:, None]; pc.ribbon(Q, o, w, 0.0055, 0.0045, "w_cord", "lbelt", seg=6, tag="flask cord"); pc.ribbon(c + sd * (0.006 * k + r * 0.55) + o * r * 0.86 + DOWN * (0.004 + u * (0.070 + 0.008 * k)) + sd * 0.010 * u, o, w, 0.0042, 0.0036, "w_cord", "lbelt", seg=6, tag="flask cord")
    # --- her left: ring, compass on its cord, scrolls in a holder
    p, o, w = hanger(30, 1.040, 0.45, 0.019); c = p + o * 0.004 + DOWN * 0.019; pc.torus(c, o, 0.0225, 0.0030, w, seg=28, ring=8, tag="ring")
    hanger(116, 1.062, 0.20, 0.016, rv=(0.6,)); p, o, w = spot(115, 0.910, 0.013, 0.30); top, _, wt = spot(116, 1.066, 0.013, 0.20); sd = np.cross(UP, o); u = np.linspace(0, 1, 16)[:, None]; R = 0.024
    for k in (-1, 1):
        Q = top * (1 - u) + (p + UP * (R + 0.012)) * u + sd * k * 0.0035 * np.cos(u * 9) * (1 - 0.8 * u); Q = Q + o * 0.002; pc.ribbon(Q, o, wt * (1 - u) + w * u, 0.0048, 0.0042, "w_cord", "lbelt", seg=6, tag="cord")
    c = p + o * 0.004; pc.torus(c + UP * (R + 0.008), sd, 0.0060, 0.0016, w, seg=12, ring=5); pc.torus(c, o, R, 0.0034, w, seg=28, ring=8, tag="compass"); pc.disc(c - o * 0.001, o, UP, R * 0.80, w, "medal", 0.004, seg=24, tag="compass"); pc.bead(c + o * 0.001, o, R * 0.30, R * 0.22, w, "plain", seg=12, rows=6, tag="compass")
    for d in (UP, -UP, sd, -sd):
        pc.bead(c + d * (R + 0.003), d, 0.0038, 0.0085, w, "plain", seg=8, rows=5, tag="compass")
    pc.bead(c + DOWN * (R + 0.020), DOWN, 0.0036, 0.0080, w, "plain", seg=8, rows=6, drop=0.5, tag="compass")
    for t in (84, 100):
        hanger(t, 1.050, 0.20, 0.016, rv=(0.5,))
    for t, m, L, r, dz in ((84.5, "leath", 0.150, 0.0165, 0.0), (97.5, "paper", 0.175, 0.0160, 0.008)):
        p, o, w = spot(91, 0.985, 0.0015, 0.30); pp, oo, _ = spot(t, 0.985, 0.0015 + r, 0.3); sd = np.cross(UP, o); ax = unit(UP + sd * 0.05); q = pp + UP * dz
        if m == "paper":
            scroll(pc, q, ax, w, L, r, ties=0)
        else:
            lathe(pc, q, ax, [(-L / 2, 0.0005), (-L / 2, r), (L / 2, r), (L / 2, 0.0005)], w, m, 18, tag="case")
            for e in (-1, 1):
                pc.torus(q + ax * e * (L / 2 - 0.004), ax, r * 0.98, 0.0030, w, seg=18, ring=6, tag="case ring"); pc.bead(q + ax * e * L / 2, ax, r * 0.8, 0.006, w, "plain", seg=14, rows=5, tag="case cap")
    a0, b0 = [spot(t, 0.985, 0.0015 + 0.0165, 0.3)[0] for t in (84.5, 97.5)]; p, o, w = spot(91, 0.985, 0, 0.30); e1 = unit(b0 - a0); e2 = np.cross(UP, e1); e2 = e2 if e2 @ o > 0 else -e2; h = np.linalg.norm(b0 - a0) / 2; mid = (a0 + b0) / 2; a = np.linspace(0, 2 * np.pi, 37)[:-1]; ov = mid + e1 * (np.cos(a) * 0.0195 + np.sign(np.cos(a)) * h)[:, None] + e2 * (np.sin(a) * 0.0195)[:, None]; on = e1 * np.cos(a)[:, None] + e2 * np.sin(a)[:, None]
    for dz in (-0.022, 0.030):
        pc.ribbon(ov + UP * dz, on, w, 0.030 if dz < 0 else 0.014, 0.0038, "w_plain" if dz < 0 else "w_strap", "lbelt", closed=True, flat=True, tag="holder")
    rivets(pc, [mid + e2 * 0.0225 + DOWN * 0.022], [e2], [w], 0.0042)
    # --- her left, in front of the scrolls: the spell book on its chains
    th = 56.0; H = 0.158; p, o, w = spot(th, 1.012, 0.002, 0.45); w = 0.5 * (w + legw(th)); R0, R1 = (float(RC(np.array([th]), np.array([z]))[0]) for z in (1.012, 1.012 - H)); k = len(pc.v); s = np.cross(UP, o); book(pc, p, o, w, 0.114, H, 0.042); moved(pc, k, p, o, np.degrees(np.arctan2(max(R1 - R0, 0), H)))
    for e in (-1, 1):
        a = th + e * 10.5; zz = np.linspace(1.198, 1.022, 26); f = np.linspace(0, 1, 26); r = np.array([B0(a, z) for z in zz]); r = np.maximum(gaussian_filter1d(r, 1.5, mode="nearest"), r - 0.002) + 0.004; Q = pol(np.full(26, a), zz, r); g = p + o * 0.021 + s * e * 0.040 + UP * 0.006; Q = Q + (g - Q[-1]) * sstep(0.45, 1.0, f)[:, None]; O_ = np.broadcast_to(radial(np.array([a]))[0], Q.shape); wb = hip_point(a, 1.15, 0.03, 0.0)[2]; pc.chain(Q, O_, np.array([wb * (1 - x) + w * x for x in sstep(0.4, 1.0, f)]), 0.0068, 0.0017); pc.torus(g + DOWN * 0.004, s, 0.0072, 0.0020, w, seg=14, ring=6, tag="book_ring")
    # --- behind, on her right: double ring with a charm
    p, o, w = hanger(-150, 1.046, 0.10, 0.019); c = p + o * 0.004 + DOWN * 0.026; pc.torus(c, o, 0.0290, 0.0030, w, seg=30, ring=8, tag="ring"); pc.torus(c + UP * 0.006 + o * 0.003, o, 0.0205, 0.0026, w, seg=26, ring=8, tag="ring"); q = c + DOWN * 0.030 + o * 0.002; pc.chain(np.array([q, q + DOWN * 0.034]), np.array([o, o]), np.array([w, w]), 0.0048, 0.0013); q = q + DOWN * 0.036; sd = np.cross(UP, o); u = np.linspace(0, 1, 7)[:, None]; pc.ribbon(q + DOWN * 0.040 * u, o, w, 0.022, 0.006, "plain", flat=True, tag="charm", taper=[0.15, 0.75, 1.0, 0.8, 0.55, 0.3, 0.1]); pc.ribbon(q + DOWN * 0.014 + sd * 0.010 * (2 * u - 1) + o * 0.0035, o, w, 0.004, 0.002, "strap", seg=6, tag="charm")
    ROW["cord"] = old; return pc


# ================================================================ hands: knitted mitts, bracers
def hands(sg):
    S = "L" if sg > 0 else "R"; pc = Piece(f"f_hands_{OUTFIT}.{S}"); side = SIDE[sg]; tmp = Piece("tmp"); fg = np.maximum(body.mask([side + "HandThumb2", side + "HandThumb3"]), 0) > 0.35
    V, N, F, W = skin_layer(tmp, "knit", lambda V: (V[:, 0] * sg > 0.62) & (V[:, 0] * sg < 0.84) & ~fg, [((sg * 0.655, 0, 0), (-sg, 0, 0)), ((sg * 0.816, 0, 0), (sg, 0, 0))], lift=0.0036, smooth=2, extra=lambda V, N: 0.0014 + 0 * V[:, 0], fine=not FAST, under=False)
    uv = lambda V: np.column_stack([(np.arctan2(V[:, 1] + 0.058, V[:, 2] - 1.508) / (2 * np.pi) + 0.5) * 0.20, np.abs(V[:, 0])]); add_round(pc, V, F, "knit", W, uv, 0.20, "mitt")
    for l in loops(F)[:6]:
        if len(l) > 8:
            l = np.array(l); q = np.column_stack([gaussian_filter1d(V[l][:, i], 1.6, mode="wrap") for i in range(3)]); o = np.column_stack([gaussian_filter1d(N[l][:, i], 1.6, mode="wrap") for i in range(3)])
            if np.abs(q[:, 0]).mean() > 0.70:
                pc.ribbon(q + unit(o) * 0.0004, unit(o), W[l], 0.0068, 0.0048, "k_fray", "bands", seg=6, closed=True, tag="mitt edge")
    under = limb_grid("under", "arm", sg, 0.488, 0.712, lambda v, p: 0.0098 + 0.0022 * np.sin(np.radians(5 * p + 200 * v)) * np.where((v < 0.1) | (v > 0.88), 1, 0.2), "navy", nv=22, nu=48); plate(pc, under, 0.0028); cuff = limb_grid("bracer", "arm", sg, 0.502, 0.690, 0.0135, "leath", nv=20, nu=56); plate(pc, cuff, 0.0035, "strap", 0.0060)
    # the tooled plate on the outer side: pointed over the elbow end, flaring at the wrist
    u0 = lambda t: -float(np.interp(t, [0, 0.10, 0.5, 0.86, 1.0], [0.150, 0.190, 0.165, 0.190, 0.155])) - 0.02; u1 = lambda t: float(np.interp(t, [0, 0.10, 0.5, 0.86, 1.0], [0.150, 0.190, 0.165, 0.190, 0.155])) - 0.02
    top = limb_grid("over", "arm", sg, lambda p: 0.478 + 0.030 * (1 - np.cos(np.radians(p + 7))) , lambda p: 0.702 - 0.020 * (1 - np.cos(np.radians(p + 7))), lambda v, p: 0.0180 + 0.0060 * (np.abs(2 * v - 1)) ** 3, "leather", nv=20, nu=64); pl = panel_on("tooled", top, 0.0, 1.0, u0, u1, 0.0010, "tooled", nv=22, nu=18); a, b = pl.P.shape[:2]; pl.UV = np.dstack(np.meshgrid(np.linspace(0.01, 0.99, b), np.linspace(0.01, 0.99, a))); plate(pc, pl, 0.0042, "strap", 0.0060)
    for v, bk in ((0.22, 0.42), (0.80, 0.42)):
        band(pc, cuff, v, 0.0165, 0.0008, 0.155, 0.64, 0.10 if v < 0.5 else 0.12, 0.0034)
    n = outward(cuff); r = np.linspace(0.34, 0.70, 7); L, R_ = 0.395, 0.455; pts = [];                              # laces on the inner side
    for i, v in enumerate(r):
        pts += [(v, L), (v, R_)] if i % 2 == 0 else [(v, R_), (v, L)]
    pts = np.array(pts); s = np.linspace(0, len(pts) - 1, 80); fv = np.interp(s, np.arange(len(pts)), pts[:, 0]) * (len(cuff.P) - 1); fu = np.interp(s, np.arange(len(pts)), pts[:, 1]) * cuff.P.shape[1]; o = unit(cuff.at(fv, fu, n)); P = cuff.at(fv, fu); w = cuff.at(fv, fu, cuff.W); pc.ribbon(P + o * 0.0022, o, w, 0.0046, 0.0036, "w_cord", "lbelt", seg=6, tag="lace"); q, qo, qw = P[-1], o[-1], w[-1]; ex = np.array([sg, 0, 0.0])
    for k in (-1, 1):
        u = np.linspace(0, 1, 8)[:, None]; pc.ribbon(q + qo * (0.003 + 0.012 * u) + ex * k * 0.014 * u + DOWN * 0.020 * u ** 1.5, np.cross(ex, qo), qw, 0.0042, 0.0036, "w_cord", "lbelt", seg=6, tag="lace end")
    return pc


# ================================================================ feet
def feet(sg):
    S = "L" if sg > 0 else "R"; pc = Piece(f"f_feet_{OUTFIT}.{S}"); tmp = Piece("tmp")

    def soft(V, N):
        z = V[:, 2]; a = np.arctan2(V[:, 1] + 0.03, V[:, 0]); return 0.0012 + 0.0018 * np.sin(2 * np.pi * z / 0.052 + 1.8 * np.sin(a) + 0.8 * np.sin(2 * a)) * sstep(0.10, 0.14, z) * sstep(0.31, 0.24, z)
    Vb, _n, Fb = boot(tmp, sg, 0.330, "leather", "leather2", 0.0062, 0.017, soft); nb = len(tmp.v[0]); Vs, iv = np.unique(np.round(tmp.v[1], 6), axis=0, return_inverse=True); iv = np.ravel(iv); Fs = [tuple(int(iv[i - nb]) for i in f) for f in tmp.f if min(f) >= nb]
    lowm = Vs[:, 2] < 0.004; Vs[lowm, 2] = -0.008; heel = sstep(-0.075, -0.060, Vs[:, 1]) * lowm; Vs[~lowm, 2] += 0.001

    def atlas(V, F, name):
        x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; key, nv, uv, src, nf = {}, [], [], [], []
        for f in F:
            f = list(f); n = np.zeros(3); q = V[f]
            for i in range(1, len(f) - 1):
                n += np.cross(q[i] - q[0], q[i + 1] - q[0])
            n = np.abs(unit(n)); ax = 0 if n[0] >= max(n[1], n[2]) * 0.8 else (1 if n[1] >= n[2] else 2); g = []
            for i in f:
                k = (i, ax)
                if k not in key:
                    key[k] = len(src); src.append(i); uv.append(((np.clip((y[i] + 0.27) / 0.32, 0.005, 0.995) * 0.5, (z[i] + 0.01) / 0.37), (0.5 + 0.25 * np.clip((x[i] - 0.09) / 0.18, 0.01, 0.99), (z[i] + 0.01) / 0.37), (0.75 + 0.25 * np.clip((x[i] - 0.09) / 0.18, 0.01, 0.99), np.clip((y[i] + 0.27) / 0.32, 0.005, 0.995)))[ax])
                g.append(key[k])
            nf.append(g)
        src = np.array(src); W = body.weights(np.column_stack([V[:, :2], np.maximum(V[:, 2], 0.006)])); pc.add(V[src], nf, np.array(uv), "bootx", W[src], tag=name)
    atlas(Vb, Fb, "boot"); atlas(Vs, Fs, "sole"); bv = tree(Vb, Fb); Wb = body.weights(Vb)

    def round_strap(c, nrm, width, b_at, thick=0.0038):
        """strap round the boot in the plane through c with this normal; b_at: angle of the buckle (0 outside, 90 front)"""
        nrm = unit(nrm); e1 = unit(np.array([sg, 0, 0.0]) - (np.array([sg, 0, 0.0]) @ nrm) * nrm); e2 = np.cross(nrm, e1); e2 = e2 if e2[1] < 0 else -e2; a = np.radians(np.arange(0, 360, 7.5)); d = e1 * np.cos(a)[:, None] + e2 * np.sin(a)[:, None]; P, W = [], []
        for x in d:
            h = bv.ray_cast(Vector(c + x * 0.25), Vector(-x), 0.25); P.append(np.array(h[0]) if h[0] is not None else c + x * 0.04); W.append(Wb[list(Fb[h[2]])].mean(0) if h[0] is not None else Wb[0])
        r = np.einsum("ij,ij->i", np.array(P) - c, d); r = np.maximum(gaussian_filter1d(r, 1.5, mode="wrap"), r) + 0.0012; P = c + d * r[:, None]; W = gaussian_filter1d(np.array(W), 2, axis=0, mode="wrap"); t = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)); o = unit(np.cross(t, nrm)); o = o if (o * d).sum() > 0 else -o; pc.ribbon(P + o * thick * 0.4, o, W, width, thick, "w_strap", "lboot", closed=True, flat=True, tag="boot strap"); i = int(b_at / 7.5) % len(P); buckle(pc, P[i] + o[i] * thick, o[i], t[i], W[i], width * 1.05)
    round_strap(np.array([sg * 0.153, -0.032, 0.168]), np.array([0, 0.05, 1.0]), 0.021, 15); round_strap(np.array([sg * 0.160, -0.060, 0.070]), np.array([0, 0.62, 0.80]), 0.022, 30)
    l = np.array(next(l for l in loops(Fb) if Vb[l][:, 2].mean() > 0.30)); q = Vb[l]; o = unit((q - q.mean(0)) * [1, 1, 0]); q = np.column_stack([gaussian_filter1d(q[:, i], 1.5, mode="wrap") for i in range(3)]); pc.ribbon(q - UP * 0.004, o, Wb[l], 0.011, 0.0050, "w_strap", "lboot", closed=True, flat=True, tag="boot top"); return pc


# ================================================================ head: hood and shoulder cowl
_z = [1.550, 1.585, 1.620, 1.660, 1.720, 1.780, 1.830, 1.870, 1.900, 1.920, 1.934]
HA = _ip(_z, [0.104, 0.122, 0.140, 0.150, 0.144, 0.128, 0.110, 0.089, 0.066, 0.038, 0.003]); HF = _ip(_z, [0.082, 0.097, 0.117, 0.134, 0.149, 0.160, 0.160, 0.139, 0.102, 0.057, 0.004]); HB = _ip(_z, [0.090, 0.108, 0.132, 0.145, 0.143, 0.138, 0.129, 0.111, 0.086, 0.050, 0.004])
XO = _ip([1.550, 1.585, 1.605, 1.630, 1.665, 1.710, 1.760, 1.800, 1.830, 1.853, 1.866], [0.006, 0.030, 0.052, 0.073, 0.086, 0.086, 0.079, 0.065, 0.045, 0.022, 0.0])
APEX = 1.866


def head():
    pc = Piece(f"f_head_{OUTFIT}"); nz, nu = (44, 60) if FAST else (76, 112); z = np.concatenate([np.linspace(1.550, APEX, nz - nz // 4), APEX + (1.934 - APEX) * np.linspace(0, 1, nz // 4 + 1)[1:] ** 0.85]); k0 = nz - nz // 4 - 1; a, f, b, xo = HA(z), HF(z), HB(z), np.where(z < APEX - 1e-6, XO(z), 0); p0 = np.arcsin(np.clip(xo / a, 0, 0.98)); q = np.linspace(0, 1, nu); q = q + 0.03 * np.sin(2 * np.pi * q) * -1; T = p0[:, None] + (2 * np.pi - 2 * p0[:, None]) * q[None]; co = np.cos(T); Z = z[:, None] + 0 * T
    y0 = HEAD_Y + np.interp(z, [1.86, 1.934], [0, 0.022])[:, None]; bk = sstep(-0.1, -0.9, co); R = np.where(co > 0, f[:, None], b[:, None])
    g = sstep(0.02, 0.10, q[None]) * sstep(0.98, 0.90, q[None]); fo = g * (0.0050 * np.sin(2 * np.pi * (Z - 1.6) / 0.052 + 2.4 * np.abs(T - np.pi)) * sstep(1.76, 1.68, Z) * sstep(1.57, 1.61, Z) + 0.0045 * np.sin(4.0 * np.abs(T - np.pi) + 16 * (Z - 1.7)) * sstep(1.64, 1.72, Z) * sstep(1.90, 1.82, Z)) - 0.006 * np.exp(-((T - np.pi) / 0.20) ** 2) * sstep(1.92, 1.80, Z) * sstep(1.60, 1.66, Z)
    P = np.stack([(a[:, None] + fo) * np.sin(T), y0 - (R + fo) * co, Z], -1); dd, nn, _ = B.signed(body.bvh, P.reshape(-1, 3)); m = (Z > 1.64).ravel(); P = (P.reshape(-1, 3) + nn * (np.clip(0.010 - dd, 0, 0.03) * m)[:, None]).reshape(P.shape); t = sstep(1.665, 1.585, Z)[..., None]; W = bone(Head=1.0) * (1 - t) + bone(Neck=0.35, Spine2=0.65) * t
    tip = np.clip(unit(P - np.array([0, HEAD_Y + 0.01, 1.775])) @ unit(np.array([0, 0.68, 0.733])), 0, 1); P = P + (0.028 * sstep(0.45, 1.0, tip) ** 1.5 + 0.012 * tip ** 6)[..., None] * unit(np.array([0, 0.80, 0.60])) + (0.0 * tip)[..., None] * np.array([0, 0.55, -1.0])          # round 3: a rounded fullness behind, no point
    h = Cloth("hood", P, np.dstack([arc(P, 1) * 2 - (arc(P, 1)[:, -1:] - arc(P, 1)[k0, -1]), arc(P, 0)[:, nu // 2][:, None] * 2 + 0 * T]), "navy", W); pc.cloth(h); n = h.normals(lambda P: P - np.array([0, HEAD_Y, 1.72])); inn = Cloth("hood_in", P - n * 0.0035, h.UV, "navy", W); pc.cloth(inn); hem_n = n
    e = np.concatenate([P[:k0 + 1, 0], P[k0 - 1::-1, -1]]); en = np.concatenate([n[:k0 + 1, 0], n[k0 - 1::-1, -1]]); ew = np.concatenate([W[:k0 + 1, 0], W[k0 - 1::-1, -1]]); e = np.column_stack([gaussian_filter1d(e[:, i], 0.8, mode="nearest") for i in range(3)]); hq, ho, hw_ = resample(e, 90, en, ew); hq = np.column_stack([gaussian_filter1d(hq[:, i], 1.5, mode="nearest") for i in range(3)]); tg = unit(np.gradient(hq, axis=0)); dr = np.cross(ho, tg); dr = dr if (dr[:, 1]).mean() > 0 else -dr; dr = unit(np.column_stack([gaussian_filter1d(dr[:, i], 2.5, mode="nearest") for i in range(3)])); gF = [(i * nu + j, i * nu + j + 1, (i + 1) * nu + j + 1, (i + 1) * nu + j) for i in range(nz - 1) for j in range(nu - 1)]; ht = tree(P.reshape(-1, 3), gF); G, GN, GW = np.zeros((6, 90, 3)), np.zeros((6, 90, 3)), np.zeros((6, 90, NB)); wf = W.reshape(-1, NB)
    for i, sd_ in enumerate(np.linspace(0.003, 0.053, 6)):
        for j in range(90):
            x = ht.find_nearest(Vector(hq[j] + dr[j] * sd_)); m_ = np.array(x[1]); m_ = m_ if m_ @ (np.array(x[0]) - [0, HEAD_Y, 1.72]) > 0 else -m_; G[i, j], GN[i, j], GW[i, j] = np.array(x[0]), m_, wf[list(gF[x[2]])].mean(0)
    GN = unit(smooth_grid(GN, 3)); strip(pc, G + GN * 0.0022, GN, GW, "k_rune", "runeb", width=0.050, name="hood band"); pc.ribbon(e - en * 0.0015, en, ew, 0.0105, 0.0080, "k_fray", "bands", tag="hood edge"); mid = nu // 2; sm = 0.5 * (P[:, mid] + P[:, mid - 1]) if nu % 2 == 0 else P[:, mid]; pc.ribbon(np.concatenate([sm[4:], P[-2:k0 + 1:-1, 0]]), np.concatenate([n[4:, mid], n[-2:k0 + 1:-1, 0]]), np.concatenate([W[4:, mid], W[-2:k0 + 1:-1, 0]]), 0.0042, 0.0034, "plain", "navy", seg=6, tag="hood seam")
    # --- cowl
    L = _ip([0, 30, 60, 90, 135, 180, 225, 270, 300, 322, 340, 360], [0.196, 0.214, 0.222, 0.222, 0.240, 0.250, 0.240, 0.216, 0.190, 0.158, 0.172, 0.196]); neck_ = per([0, 30, 70, 180], [1.550, 1.584, 1.615, 1.612]); tri = lambda t: 1 - abs(((t / 45.0 + 0.5) % 1) * 2 - 1); m = short_cape("mantle", length=lambda t: float(L(t % 360)) * 0.95 + 0.078 * tri(t) ** 0.9, neck=neck_, lift=0.027, over=0.006, mat="navy", folds=8, fold=0.003, flare=0.10, nv=56, nu=192)

    def trim_m(p):
        n = outward(m); hem_band(p, m, "hem", 0.026, "k_band2", "bands", lift=0.0020, inset=0.001); p.ribbon(m.P[0] - n[0] * 0.0015, n[0], m.W[0], 0.0085, 0.0065, "k_fray", "bands", seg=6, closed=True, tag="mantle edge"); u = m.P.shape[1]
        for i in range(8):
            j = int(round(i * u / 8)) % u; d = unit(m.P[0, j] - m.P[2, j]); p.bead(m.P[0, j] + d * 0.010, d, 0.0062, 0.0125, m.W[0, j], "plain", drop=0.5, tag="mantle drop")
    CLOTHS.append((pc, m, trim_m)); c = short_cape("cowl", length=lambda t: 0.84 * float(L(t % 360)), neck=neck_, lift=0.040, over=0.008, mat="navy", folds=11, fold=0.003, flare=0.10, nv=46, nu=150); nv = len(c.P); U = np.linspace(1, 0, nv)[:, None]; th = c.th; TB = -38.0; dt = np.abs(((th - TB + 180) % 360) - 180)
    sp = 0.30 + 0.70 * sstep(0, 95, dt); x = (U - 0.56) / sp; am = 0.0125 * np.clip(sp, 0.35, 1) * sstep(0.98 * 0 + 0.90, 0.70, U) * sstep(0.0, 0.08, U); ro = am * 0.8 + am * pipe(2 * np.pi * (x * 3.1 + 0.10 * np.sin(np.radians(3 * th))) + 0.8, 0.08) + 0.012 * np.exp(-((U - 0.10) / 0.09) ** 2); c.P = c.P + outward(c) * (ro + 0.0035 * np.clip(am / 0.0125, 0, 1))[..., None]

    def trim(p):
        n = outward(c); hem_band(p, c, "hem", 0.040, "k_band", "bands", lift=0.0020, inset=0.002); p.ribbon(c.P[0] - n[0] * 0.0015, n[0], c.W[0], 0.0105, 0.0085, "k_fray", "bands", seg=6, closed=True, tag="cowl edge"); i = np.array([(1 - 0.64) * (nv - 1)]); j = np.array([(TB % 360) / 360 * c.P.shape[1]]); o = unit(c.at(i, j, n))[0]; o = unit(0.55 * o + np.array([-0.25, -0.75, 0.0])); clasp(p, c.at(i, j)[0] + o * 0.013, o, c.at(i, j, c.W)[0]); s = c.P.shape[1] // 2; p.ribbon(c.P[4:, s] , n[4:, s], c.W[4:, s], 0.0042, 0.0032, "plain", "navy", seg=6, tag="cowl seam")
    CLOTHS.append((pc, c, trim)); return pc


run("mage_tier_2", [("legs", legs), ("chest", chest), ("back", back), ("waist", waist), ("hands", hands), ("feet", feet), ("head", head)], ["trim", "leath", "wool", "wool2", "wood", "paper", "navy", "tunicc", "plas", "coat", "hcape", "fpanel", "runeb", "crystal", "bands", "lbelt", "lboot", "tooled", "bootx", "knit", "flask"])
