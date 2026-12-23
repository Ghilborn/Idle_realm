"""The dancer (female): strapless patterned top with drops (chest), hip scarf with coin swags and ribbon ties (waist), velvet wrap skirt with a lace
under-edge over fitted velvet shorts (legs).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/dancer.py -- [--fast] [--nosolve] [--only=chest,legs]

Skirt and scarf hang on ONE surface (`hip_master`): it is solved once and every layer is cut out of it at its own height, so the layers cannot cross.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gear import *
import dancer_tex as DT

TILE["dncvelvet"] = 0.4; ROW["sedge"] = (*DT.EDGE, 0.0088); ROW["tie"] = (*DT.PLAIN, 0.0088)          # strips of the scarf sheet: braided edge, plain ribbon
DZ = 0.065                                                                 # round 3: skirt and scarf hang this much lower; the top just covers the waistband of her briefs (z 1.078 in front, 1.100 on the hips)
Z0, Z1 = 0.825 - DZ, 1.200 - DZ                                            # heights of the hip surface
MPD = 0.00367                                                              # metres per degree round the hips
A360 = lambda t: ((np.asarray(t, float) + 180) % 360) - 180


# ================================================================ the hip surface
def base_r(th, z):
    """hips bridged and falling plumb below their widest point"""
    if not hasattr(base_r, "f"):
        zz = np.arange(0.80 - DZ, 1.2201, 0.01); T = np.arange(-180, 180, 3.0); R = np.array([hipR(T, np.full(len(T), q)) for q in zz])
        R[zz < 0.98] = np.where(np.abs(np.sin(np.radians(T)))[None] > 0.7, R[zz < 0.98], 0); R = np.maximum.accumulate(R[::-1], axis=0)[::-1]
        base_r.f = ring_interp(np.maximum(gaussian_filter(np.pad(R, ((0, 0), (12, 12)), mode="wrap"), (1.5, 2.0))[:, 12:-12], R - 0.002), zz, T)
    return base_r.f(th, np.clip(z, 0.80 - DZ, 1.22))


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


def ruffle(th, z):
    a = np.radians(th); ph = 29 * a + 0.9 * np.sin(3 * a + 5 * z) + 0.7 * np.sin(5 * a - 4 * z + 1.0)
    return np.interp(z + DZ, [0.83, 0.92, 1.02, 1.07, 1.10], [0.0086, 0.0078, 0.0048, 0.0018, 0.0]) * (1 + 0.75 * pipe(ph) + 0.25 * np.sin(11 * a + 6 * z))


def flare(th, z):
    """the little the skirt widens below the hips"""
    return (0.002 + 0.003 * np.abs(np.sin(np.radians(th)))) * np.clip((1.10 - DZ - z) / 0.23, 0, None) ** 1.25


def hip_master(name):
    nv, nu = (39, 420) if not FAST else (30, 300); Z, T = np.meshgrid(np.linspace(Z0, Z1, nv), np.arange(nu) / nu * 360 - 180, indexing="ij"); side = np.abs(np.sin(np.radians(T)))
    r = base_r(T, Z) + np.interp(Z + DZ, [1.06, 1.13, 1.165, 1.185], [0.0110, 0.0085, 0.0080, 0.0045]) + flare(T, Z) + ruffle(T, Z); P = pol(T, Z, r)
    k = (0.5 + 0.5 * np.clip(P[..., 0] / 0.095, -1, 1))[..., None]; 
    def w0(t, z):
        q = (0.5 + 0.5 * np.clip(base_r(t, z) * np.sin(np.radians(t)) / 0.095, -1, 1))[..., None]; return skirtW(t, z, 1) * q + skirtW(t, z, -1) * (1 - q)
    lay_ = lambda t, z: base_r(t, z) + np.interp(z + DZ, [1.06, 1.13, 1.165, 1.185], [0.0110, 0.0085, 0.0080, 0.0045]) + flare(t, z) + 0.8 * np.interp(z + DZ, [0.83, 0.92, 1.02, 1.07, 1.10], [0.0086, 0.0078, 0.0048, 0.0018, 0.0])
    W = drape_weights(lay_, w0, Z0, Z1, lambda z: np.interp(z + DZ, [0.83, 1.0, 1.1], [1.30, 1.12, 1.0]), nv=22, free=(1.09, 1.02), calm=0.0, store=f"{ART}/dancer/source/skirt_weights.npz")(T, Z); c = Cloth(name, P, np.zeros((nv, nu + 1, 2)), "dncvelvet", W, wrap=True, margin=0.0075, weight_fix=0.25); c.max_off = 0.005; c.hidden = True; return c


def on(c, th, z, lay):
    """points, normals and weights of the solved surface at angle th and height z, lay metres outside it"""
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); fv = (z - Z0) / (Z1 - Z0) * (len(c.P) - 1); fu = (th + 180) / 360 * c.P.shape[1]
    if getattr(c, "sN", None) is None:
        n = outward(c); c.sN = unit(gaussian_filter1d(gaussian_filter1d(n, 2.0, axis=1, mode="wrap"), 1.0, axis=0, mode="nearest"))
    n = unit(c.at(fv, fu, c.sN)); return c.at(fv, fu) + n * np.asarray(lay)[..., None], n, c.at(fv, fu, c.W)


# ================================================================ LEGS
TOPZ = 1.112 - DZ                                                          # where the skirt is sewn to the shorts
MAIN = np.array([(45, 1.098), (41, 1.060), (34, 1.010), (24, 0.955), (12, 0.917), (-2, 0.900), (-20, 0.892), (-60, 0.890), (-95, 0.892), (-130, 0.900), (-165, 0.918), (-190, 0.940), (-212, 0.972), (-232, 1.018), (-247, 1.070), (-253, 1.098)]) - (0, DZ)
LEFT = np.array([(45, 1.098), (49, 1.045), (55, 0.985), (64, 0.935), (76, 0.905), (90, 0.895), (104, 0.905), (115, 0.935), (124, 0.985), (131, 1.045), (135, 1.098)]) - (0, DZ)


def edge_curve(K, n=420):
    k = np.argsort(K[:, 0]); th = np.linspace(K[0, 0], K[-1, 0], n); q = np.column_stack([th * MPD, PchipInterpolator(K[k, 0], K[k, 1])(th)]); q = resample(q, n)[0]; return q      # evenly along the edge, in (metres round, height)


def velvet_panel(pc, c, K, lay, name):
    q = edge_curve(K, 300 if not FAST else 200); th = q[:, 0] / MPD; nv = 16 if not FAST else 11; v = np.linspace(0, 1, nv)[:, None]; Z = q[:, 1] + (TOPZ - q[:, 1]) * v; T = np.broadcast_to(th, Z.shape)
    P, N, W = on(c, T, Z, lay * np.interp(Z + DZ, [1.04, 1.10], [1.0, 0.55]) - 0.0030 * sstep(1.075, 1.108, Z + DZ)); s = np.abs(np.gradient(q[:, 0])).cumsum(); pc.cloth(Cloth(name, P, np.dstack([np.broadcast_to(s, Z.shape), Z]) * tile("dncvelvet") * 1.25, "dncvelvet", W))
    k = th < 122 if K is LEFT else th < 999                               # the rest of the left edge lies under the main panel
    p, n, w = P[0][k], N[0][k], W[0][k]; m = int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / (0.006 if not FAST else 0.009)); p, n, w = resample(p + unit(n) * 0.0012, m, n, w); pc.ribbon(p, n, w, 0.0125, 0.0040, "braid", tag=name + "_braid")


def lace_panel(pc, c, K, lay, name):
    """the velvet's outline grown by the width of the lace, its scallops real"""
    q = edge_curve(K, 900); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); wd = DT.LW(L); s0, s1 = q[:, 0].min() - 0.046, q[:, 0].max() + 0.046; nu = int((s1 - s0) / (0.0036 if not FAST else 0.0048)); S = np.linspace(s0, s1, nu)
    d = S[:, None] - q[None, :, 0]; low = np.where(np.abs(d) < wd[None], q[None, :, 1] - np.sqrt(np.maximum(wd[None] ** 2 - d ** 2, 0)), 9).min(1); low = np.minimum(low, TOPZ - 0.002); nv = 15 if not FAST else 11; v = np.linspace(0, 1, nv)[:, None]; Z = low + (TOPZ - low) * v ** 1.15; Sg = np.broadcast_to(S, Z.shape)
    from scipy.spatial import cKDTree
    dist, i = cKDTree(q).query(np.column_stack([Sg.ravel(), Z.ravel()])); dist, i = dist.reshape(Z.shape), i.reshape(Z.shape); inside = Z > np.interp(Sg, *((q[:, 0], q[:, 1]) if q[0, 0] < q[-1, 0] else (q[::-1, 0], q[::-1, 1])), left=9, right=9); dist = np.where(inside, -dist, dist)
    P, N, W = on(c, Sg / MPD, Z, lay * np.interp(Z + DZ, [1.04, 1.10], [1.0, 0.55]) - 0.0030 * sstep(1.075, 1.108, Z + DZ)); UV = np.dstack([L[i] / (4 * DT.SCAL), np.clip((DT.LTOP - dist) / DT.LH, 0.02, 0.98)]); pc.cloth(Cloth(name, P, UV, "dnclace", W))


def shorts_uv(V):
    s = np.where(V[:, 0] >= 0, 1, -1); a = np.arctan2(V[:, 0] * s - 0.11, -(V[:, 1] + 0.062)); return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.60, V[:, 2] + 0.3 * (s > 0)])


def legs():
    pc = Piece("f_legs_dancer"); lo, hi = 0.880 - DZ, 1.108; re = run_extra(0.0045)
    def ex(V, N):                                                          # close creases across the thigh, gathered at the hem
        a = np.arctan2(V[:, 0], -(V[:, 1] + 0.06)); return re(V, N) + 0.0011 * (1 + np.sin(V[:, 2] * 420 + 2.2 * np.sin(2 * a + 1) + 1.3 * np.sin(5 * a))) * sstep(1.02, 0.93, V[:, 2] + DZ) + 0.0065 * sstep(0.055, 0.030, np.abs(V[:, 0])) * sstep(0.965, 0.935, V[:, 2])      # inner thighs in the run
    V, N, F, W = skin_layer(pc, "dncvelvet", lambda q: (q[:, 2] > lo - 0.03) & (q[:, 2] < hi + 0.03) & (body.arm_w < 0.02), cuts=[((0, 0, lo), (0, 0, -1)), ((0, 0, hi), (0, 0, 1))], lift=0.0045, smooth=6, extra=ex, uv=shorts_uv, period=0.60, tag="shorts")
    for L in loops(F)[:3]:                                                 # piped waist and leg hems
        p, n, w = V[L], N[L], W[L]; p = np.column_stack([gaussian_filter1d(p[:, k], 2, mode="wrap") for k in range(3)]); n = np.column_stack([gaussian_filter1d(n[:, k], 3, mode="wrap") for k in range(3)]); top = p[:, 2].mean() > 1.0
        m = int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / 0.008); p, n, w = resample(np.vstack([p, p[:1]]), m + 1, np.vstack([n, n[:1]]), np.vstack([w, w[:1]])); pc.ribbon(p[:-1] + n[:-1] * 0.0002 + DOWN * (0.004 if top else 0), n[:-1], w[:-1], 0.0125 if top else 0.0055, 0.0034, "tie", "dncscarf", closed=True, tag="piping")
    c = hip_master("hip")
    def trim(p):
        zz = np.linspace(Z0, Z1, len(c.P)); k = sstep(1.12, 1.04, zz + DZ)[:, None, None]; W = gaussian_filter1d(gaussian_filter1d(c.W, 1.2, axis=0, mode="nearest"), c.P.shape[1] / 360 * 5.0, axis=1, mode="wrap"); c.W = c.W * (1 - k) + W * k      # evens out the solver's local pushes, which let the lace through the velvet
        lace_panel(p, c, LEFT, 0.0000, "lace_left"); velvet_panel(p, c, LEFT, 0.0018, "velvet_left"); lace_panel(p, c, MAIN, 0.0036, "lace_main"); velvet_panel(p, c, MAIN, 0.0054, "velvet_main")
        T = np.linspace(-180, 180, 120, endpoint=False); P, N, W = on(c, T, np.full(120, TOPZ - 0.003), 0.0004); p.ribbon(P, N, W, 0.0105, 0.0040, "tie", "dncscarf", closed=True, tag="skirt_top")
        if waist.pc is not None and waist.c is None:
            scarf_trim(waist.pc, c)
    CLOTHS.append((pc, c, trim)); return pc


# ================================================================ WAIST
def per360(K):
    """smooth closed curve over the angle"""
    K = np.array(K, float); t = np.concatenate([K[:, 0] - 360, K[:, 0], K[:, 0] + 360]); f = PchipInterpolator(t, np.tile(K[:, 1], 3)); return lambda th: f(A360(th))


KN1, KN2 = 43.0, 97.0                                                      # where the two ties draw the scarf together
S_HI = per360([(-150, 1.186), (-90, 1.181), (-45, 1.168), (0, 1.150), (25, 1.139), (KN1, 1.133), (56, 1.143), (72, 1.160), (86, 1.160), (KN2, 1.153), (112, 1.160), (140, 1.174), (175, 1.185)]); _hi = S_HI; S_HI = lambda th: 1.108 + (_hi(th) - 1.186) * 0.80
S_LO = per360([(-150, 1.040), (-90, 1.028), (-45, 1.036), (0, 1.057), (25, 1.082), (KN1, 1.099), (56, 1.086), (72, 1.080), (86, 1.099), (KN2, 1.113), (112, 1.100), (140, 1.076), (175, 1.054)]); _lo = S_LO; S_LO = lambda th: _lo(th) - DZ - 0.006
S_MID = per360([(-150, 0.44), (-90, 0.42), (-45, 0.36), (0, 0.36), (25, 0.30), (KN1, 0.30), (70, 0.30), (KN2, 0.30), (125, 0.42), (175, 0.44)])
PIN = lambda th: np.exp(-(A360(th - KN1) / 17.0) ** 2) + np.exp(-(A360(th - KN2) / 17.0) ** 2)


def scarf_lay(th, z, v):
    a = np.radians(th); g = PIN(th); pl = pipe(2 * np.pi * (2.3 * v + 0.35 * np.sin(2 * a + 0.6) + 0.12 * np.sin(5 * a)))
    return np.interp(z + DZ, [1.03, 1.09, 1.125], [0.0115, 0.0090, 0.0040]) + (0.0011 + 0.0016 * np.clip(g, 0, 1)) * (1 + pl)


def scarf_trim(pc, c):
    nu = 280 if not FAST else 190; nv = 15 if not FAST else 11; th = np.arange(nu) / nu * 360 - 180; hi, lo, md = S_HI(th), S_LO(th), S_MID(th); U = np.arange(nu + 1) / nu
    def sheet(v0, v1, tv0, tv1, extra, name):
        t = np.linspace(0, 1, nv)[:, None]; v = v0 + (v1 - v0) * t; Z = lo + (hi - lo) * v; P, N, W = on(c, np.broadcast_to(th, Z.shape), Z, scarf_lay(np.broadcast_to(th, Z.shape), Z, v) + extra * np.interp(t, [0, 0.12, 0.8, 1], [0.7, 1, 0.8, 0.3]))
        pc.cloth(Cloth(name, P, np.dstack([np.broadcast_to(U, (nv, nu + 1)), np.broadcast_to(tv0 + (tv1 - tv0) * t, (nv, nu + 1))]), "dncscarf", W, wrap=True)); return P, N, W
    A = sheet(0 * md, md + 0.10, 0.0, DT.SPLIT, 0.0, "scarf_low"); B = sheet(md, 0 * md + 1, DT.SPLIT, DT.SEND, 0.0032, "scarf_up")
    for (P, N, W), row, wd, ht in ((A, 0, 0.0070, 0.0036), (B, 0, 0.0048, 0.0032), (B, -1, 0.0075, 0.0038)):
        pc.ribbon(P[row] + N[row] * 0.0008, N[row], W[row], wd, ht, "sedge", "dncscarf", closed=True, tag="scarf_edge")
    # ---- swags of fine chain with coins under the scarf, from the front tie round the back to the side tie
    A0 = np.arange(14, -238, -13.2); rng = np.random.default_rng(5)
    for i, (a, b) in enumerate(zip(A0[:-1], A0[1:])):
        u = np.linspace(0, 1, 11); t = a + (b - a) * u; z = S_LO(a) * (1 - u) + S_LO(b) * u - 0.003 - 0.0185 * 4 * u * (1 - u); P, N, W = on(c, t, z, 0.0054 + 0.0075); N = unit(N * (1, 1, 0.2)); pc.ribbon(P, N, W, 0.0036, 0.0036, "rope", seg=6, tag="swag")
        k = 5; o = unit(N[k] * (1, 1, 0)); pc.coin(P[k] + o * 0.0015 + DOWN * 0.001, o, DOWN + o * 0.06, 0.0112, W[k], rng)
        pc.bead(P[0] + N[0] * 0.001, N[0], 0.0034, 0.0030, W[0], "plain", seg=7, rows=4, tag="swag_knot")
        if i % 3 == 1:
            pc.bead(P[0] + o * 0.002 + DOWN * 0.011, UP, 0.0036, 0.0080, W[0], "plain", seg=7, rows=5, tag="drop", drop=0.8)
    # ---- the two ribbon ties
    def outside(P, lay):
        t = np.degrees(np.arctan2(P[:, 0], -(P[:, 1] - cy(P[:, 2])))); q, n, w = on(c, t, np.maximum(P[:, 2], Z0 + 0.03), 0.0); r = np.hypot(q[:, 0], q[:, 1] - cy(q[:, 2])) + lay; r0 = np.hypot(P[:, 0], P[:, 1] - cy(P[:, 2])); return pol(t, P[:, 2], gaussian_filter1d(np.maximum(r, r0), 1.0, mode="nearest")), radial(t), w
    def tie(a, loops_, tails):
        z = (S_HI(a) + S_LO(a)) / 2; p, n, w = on(c, np.array([a]), np.array([z]), 0.0165); p, w = p[0], w[0]; o = unit(n[0] * (1, 1, 0)); s = np.cross(UP, o)
        for ang, ln, wd in loops_:
            t = np.linspace(0.12, 2 * np.pi - 0.12, 26); g = np.radians(ang); d = s * np.cos(g) + UP * np.sin(g); e = -s * np.sin(g) + UP * np.cos(g); x = ln * (1 - np.cos(t)) / 2; y = wd * np.sin(t) * np.sin(t / 2) ** 0.8
            Q, O, q = outside(p + d * x[:, None] + e * y[:, None] + DOWN * (x ** 2 * 1.2)[:, None], 0.0125 + 0.004 * np.sin(t / 2)); pc.ribbon(Q, O, q, 0.0125, 0.0028, "tie", "dncscarf", seg=6, flat=True, tag="bow")
        for dx, zend, sway in tails:
            zz = np.linspace(p[2] - 0.004, zend, 26); u = np.linspace(0, 1, 26); Q = p + s * (dx * sstep(0, 0.5, u) + sway * np.sin(u * 5.0))[:, None]; Q[:, 2] = zz; Q, O, q = outside(Q, 0.0135); r = np.hypot(Q[:, 0], Q[:, 1] - cy(Q[:, 2])); f = np.maximum.accumulate(r) / r
            Q[:, :2] = np.column_stack([Q[:, 0] * f, cy(Q[:, 2]) + (Q[:, 1] - cy(Q[:, 2])) * f]); pc.ribbon(Q, O, q, 0.0125, 0.0028, "tie", "dncscarf", seg=6, flat=True, tag="tail")
        for k, ln in ((0.0, 0.023), (0.0045, 0.017)):                      # the knot: two short wraps over the gathered cloth
            t = np.linspace(-1, 1, 9); Q = p + o * (0.0015 + k) + UP * (t * ln)[:, None] + s * (0.004 * t * (1 if k else -1))[:, None] - o * (0.007 * t ** 2)[:, None]; pc.ribbon(Q, o, w, 0.0190 - k, 0.0095, "tie", "dncscarf", seg=8, tag="knot")
    tie(KN1, [(-52, 0.088, 0.020), (-128, 0.050, 0.014)], [(-0.004, 0.838 - DZ, 0.004)]); tie(KN2, [(-40, 0.080, 0.021), (-118, 0.086, 0.020)], [(-0.012, 0.795 - DZ, 0.004), (0.010, 0.755 - DZ, -0.004)])


def waist():
    waist.pc = pc = Piece("f_waist_dancer")
    if "legs" not in ONLY or any(a.startswith("--part=") for a in ARGV):   # built alone (parallel.py): solve its own copy of the surface
        waist.c = c = hip_master("hip_w"); CLOTHS.append((pc, c, lambda p: scarf_trim(p, c)))
    return pc


waist.pc = waist.c = None


# ================================================================ CHEST
def chest():
    pc = Piece("f_chest_dancer"); zs = np.arange(1.27, 1.561, 0.01); T = np.arange(-180, 180, 3.0); g = torso_shell(1.26, 1.57); S = np.array([g(T, np.full(len(T), z)) for z in zs]); pad = lambda A, s: gaussian_filter(np.pad(A, ((0, 0), (12, 12)), mode="wrap"), s)[:, 12:-12]
    R = ring_interp(pad(np.maximum(pad(S, (1.6, 1.6)), S - 0.001), (0.8, 0.8)), zs, T); nv, nu = (26, 300) if not FAST else (18, 200)
    th = np.arange(nu) / nu * 360 - 180; v = np.linspace(0, 1, nv)[:, None]; lo, hi = DT.TOP_LO(th), DT.TOP_HI(th); Z = lo + (hi - lo) * v; TT = np.broadcast_to(th, Z.shape); a = np.radians(TT)
    q = np.minimum(np.abs(TT), 180 - np.abs(TT)); off = np.interp(np.broadcast_to(v, Z.shape), [0, 0.12, 0.85, 1], [0.0050, 0.0070, 0.0068, 0.0045]) + 0.0009 * np.sin(Z * 560 + 3 * np.sin(4 * a)) * sstep(40, 28, q) * sstep(0.30, 0.42, v) * sstep(0.75, 0.6, v)
    P = pol(TT, Z, R(TT, Z) + off); W = smooth_grid(body.weights(P.reshape(-1, 3), body.torso).reshape(nv, nu, NB), 3, wrap=True); W = drop_arms(W); U = np.dstack([np.broadcast_to(np.arange(nu + 1) / nu, (nv, nu + 1)), np.broadcast_to(v, (nv, nu + 1))])
    c = Cloth("top", P, U, "dnctop", W, wrap=True, margin=0.0040, weight_fix=0.5); c.max_off = 0.004
    def trim(p):
        n = outward(c); at = lambda t, z: ((z - DT.TOP_LO(t)) / (DT.TOP_HI(t) - DT.TOP_LO(t)) * (nv - 1), (np.asarray(t, float) + 180) / 360 * nu)
        for row, wd in ((0, 0.0078), (-1, 0.0082)):
            p.ribbon(c.P[row] + n[row] * 0.0005, n[row], c.W[row], wd, 0.0042, "sedge", "dncscarf", closed=True, tag="edge")
        zz = np.linspace(1.424, 1.474, 5); X = 5.2                         # crossed lacing in the middle of the front
        for z0, z1 in zip(zz[:-1], zz[1:]):
            for s in (1, -1):
                u = np.linspace(0, 1, 9); f = at(s * X * (2 * u - 1), z0 + (z1 - z0) * u); N = unit(c.at(*f, n)); p.ribbon(c.at(*f) + N * (0.0016 + 0.0014 * np.sin(np.pi * u) * (s > 0))[:, None], N, c.at(*f, c.W), 0.0042, 0.0026, "cord", seg=6, tag="lacing")
        for z in zz:
            for s in (1, -1):
                f = at(np.array([s * X]), np.array([z])); N = unit(c.at(*f, n))[0]; p.torus(c.at(*f)[0] + N * 0.0012, N, 0.0031, 0.0011, c.at(*f, c.W)[0], seg=10, ring=4, tag="eyelet")
        P_, N_, W_ = c.P[0], n[0], c.W[0]; k = np.abs(th) < 104; q, o, w = spaced(P_[k], 0.0205, N_[k], W_[k])        # drops on the lower edge
        for i, (a_, b_, w_) in enumerate(zip(q, o, w)):
            h = unit(b_ * (1, 1, 0)); e = a_ + h * 0.0025 + DOWN * 0.0045; big = 1.2 if i == len(q) // 2 else 1.0
            p.torus(e + DOWN * 0.0028, np.cross(UP, h), 0.0027, 0.0009, w_, seg=8, ring=4, tag="ring"); p.bead(e + DOWN * (0.0055 + 0.0074 * big) + h * 0.0006, UP, 0.0043 * big, 0.0078 * big, w_, "plain", seg=8, rows=6, tag="drop", drop=0.8)
    CLOTHS.append((pc, c, trim)); return pc


run("dancer", [("waist", waist), ("legs", legs), ("chest", chest)], ["trim", "dncvelvet", "dnctop", "dncscarf", "dnclace"])


def bare_shoulders():
    """the top bares the shoulders, where the body has white bra straps painted on: swap the body's three sheets for the copies without them (made by dancer_tex.py ... bare_shoulders)"""
    d = f"{ART}/dancer/source/body/body_bare_shoulders_"; nt = next(o for o in bpy.data.objects if o.name.startswith("body_")).data.materials[0].node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); up = lambda n, k: n.inputs[k].links[0].from_node
    for n, k in ((up(b, "Base Color"), "col"), (up(up(b, "Normal"), "Color"), "nrm"), (up(up(b, "Roughness"), 0), "orm")):
        cs = n.image.colorspace_settings.name; n.image = bpy.data.images.load(d + k + ".png"); n.image.colorspace_settings.name = cs
    bpy.ops.wm.save_mainfile(compress=True); log("body sheets without the straps")


if not any(a.startswith("--part=") for a in ARGV):
    bare_shoulders()
