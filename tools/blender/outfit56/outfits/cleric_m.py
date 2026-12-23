"""Male cleric outfit (Male Cleric.png, mimicking female cleric.py's 5 slots & reusing its assets):
- legs: closed dark charcoal quilted under-robe with muddy ragged hem, open-front indigo-purple brocade
  over-skirt with gold hem border, two crimson gold-embroidered front stoles with gold tassels,
  and a pointed indigo-purple gold-embroidered back vestment panel (+ hidden dark leggings).
- chest: loose indigo-purple brocade robe upper with gold-trimmed collar, upper halves of the two crimson
  front stoles, sunburst medallion & chain necklace, loose charcoal sleeves, and gold-trimmed brown leather
  forearm bracers.
- back: wide indigo-purple brocade shoulder mantle with gold embroidered borders, crimson/gold back collar
  yoke, and a large ornate gold cross on the back (no hood).
- waist: wide indigo-purple waist sash, double worn brown leather belt with front buckle & tongue, right-hip
  leather pouch, hanging brass incense censer on chains, brass reliquary charm, rolled parchment scroll,
  and long wooden prayer beads (rosary) with hanging brass cross.
- feet: worn brown leather ankle boots with straps & instep laces.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/cleric_m.py -- [--fast] [--nosolve] [--only=chest,legs]
  After a full build run cleric_m_skirt_back.py once on the rigged blend (keeps the back of the skirt behind its front).
"""
import os
import sys

os.environ["OUTFIT_SEX"] = "m"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *
from gear import _BV
import parts
import shapes as _S
from parts import CELL

TILE["robe"] = 0.45
TILE["undercloth"] = 0.50
TILE["legcloth"] = 0.275
ROW["g_band"] = (0.004, 0.996, 0.125)
ROW["lth"] = (0.30, 0.36, 0.055)

BELT = 1.130
ZT = (0.34, 1.56)
HW = 0.14
lin = lambda xs, ys: (lambda x: np.interp(x, xs, ys))
_ts = torso_shell(1.04, 1.58)


def TR(th, z, _c={}):
    """Loose trunk shell smoothed heavily so the robe drapes naturally without muscle-molding."""
    if not _c:
        zs = np.arange(1.04, 1.581, 0.01)
        t = np.arange(-180, 180, 3.0)
        Z, T = np.meshgrid(zs, t, indexing="ij")
        R = _ts(T, Z)
        S = gaussian_filter(np.pad(R, ((0, 0), (14, 14)), mode="wrap"), (3.5, 4.5))[:, 14:-14]
        _c["f"] = ring_interp(np.maximum(S, R * 0.25 + S * 0.75), zs, t)
    return _c["f"](th, z)


# ---- slim skirt & draped weights (reused from female cleric.py, adapted to male heights)
def slim_table(zs, ths, clear, flare):
    a = np.radians(ths)
    D = np.stack([np.sin(a), -np.cos(a)], -1)
    m = body.arm_w < 0.02
    V = body.V[m]
    phi = np.radians(np.arange(0, 360, 3.0))
    E = np.stack([np.sin(phi), -np.cos(phi)], -1)
    H = np.full(len(phi), -9.0)
    out = np.zeros((len(zs), len(ths)))
    for i in np.argsort(-zs):
        s = V[np.abs(V[:, 2] - zs[i]) < 0.012, :2]
        if len(s) and zs[i] > 0.12:
            H = np.maximum(H, (s @ E.T).max(0))
        o = np.array([0, float(cy(zs[i]))])
        h = H + clear(zs[i]) + flare(zs[i]) - E @ o
        c = D @ E.T
        out[i] = np.min(np.where(c > 0.02, h[None] / np.maximum(c, 0.02), 9.0), 1)
    out = np.maximum(gaussian_filter1d(gaussian_filter1d(out, 2.0, axis=1, mode="wrap"), 1.5, axis=0, mode="nearest"), 0.05)
    return out


SIMB = ("Hips", "LeftUpLeg", "LeftLeg", "RightUpLeg", "RightLeg")


def _wfun(W, zs, th):
    f = ring_interp(W, zs, th)
    return lambda t, z: (lambda q: q / q.sum(-1, keepdims=True))(np.maximum(f(t, np.clip(z, zs[0], zs[-1])), 0))


def drape_weights(R, W0, z0, z1, slack, clips={"Run_03": 1.0, "Running": 1.0, "Walking": 2.0},
                  nv=34, nu=72, margin=0.010, lam=0.2, free=(1.02, 0.95), iters=40, stiff=0.6,
                  grav=0.0025, hard=300.0, its=1200, back=0.3, store=None):
    th = np.arange(nu) / nu * 360 - 180
    zs = np.linspace(z0, z1, nv)
    Z, T = np.meshgrid(zs, th, indexing="ij")
    P = pol(T, Z, R(T, Z))
    w0 = W0(T, Z)
    n = nv * nu
    if store and os.path.exists(store):
        q = np.load(store)
        if q["P"].shape == P.shape and np.abs(q["P"] - P).max() < 1e-6:
            log("skirt weights from", store)
            return _wfun(q["W"].astype(float).reshape(nv, nu, NB), zs, th)
    pin = sstep(free[1], free[0], zs)[:, None, None]
    ld = lambda X, k, ax: np.linalg.norm(np.roll(X, -k, 1) - X, axis=2) if ax else np.linalg.norm(X[k:] - X[:-k], axis=2)
    Lu, Lv = ld(P, 1, 1) * slack(zs)[:, None], ld(P, 1, 0)
    fr = []
    for c, st in clips.items():
        f = [M for _c, _f, M in body.frames({c: st})]
        fr.append((c, f))
    body.rig.data.pose_position = "REST"
    tg, Ms, ct, nm = [], [], [], []
    ax, aw, own = np.zeros((nv, nu, 3)), np.zeros((nv, nu, NB)), np.abs(P[..., 0]) > 0.035
    for sg in (1, -1):
        leg = body.W[:, [body.bi[b] for b in (("LeftUpLeg", "LeftLeg", "LeftFoot") if sg > 0 else ("RightUpLeg", "RightLeg", "RightFoot"))]].sum(1) > 0.5
        for i, z in enumerate(zs):
            q = leg & (np.abs(body.V[:, 2] - min(max(z, 0.16), 0.90)) < 0.015)
            j = (P[i, :, 0] >= 0) == (sg > 0)
            ax[i, j] = body.V[q].mean(0)
            aw[i, j] = body.W[q].mean(0)
    own = own & (zs[:, None] < 0.92)
    calf = own & (np.abs(T) > 125) & (Z < 0.56) & (np.abs(P[..., 0] - ax[..., 0]) < 0.075)
    for c, fs in fr:
        X = None
        prev = None
        cyc = len(fs)
        bv = [body._bvh(B.lbs(body.V, body.W, M)[0], body.T) for M in fs]
        for k in range(cyc + cyc // 2):
            M = fs[k % cyc]
            C = B.lbs(ax.reshape(-1, 3), aw.reshape(-1, NB), M)[0].reshape(P.shape)
            post = B.lbs((ax + [0, 0.1, 0]).reshape(-1, 3), aw.reshape(-1, NB), M)[0].reshape(P.shape) - C
            post = post / np.linalg.norm(post, axis=2, keepdims=True)
            L = B.lbs(P.reshape(-1, 3), w0.reshape(-1, NB), M)[0].reshape(P.shape)
            X = L.copy() if X is None else X + 0.9 * (L - prev) + 0.1 * (L - X)
            prev = L
            for it in range(iters):
                X = X * (1 - pin) + L * pin
                X[..., 2] -= grav * (1 - pin[..., 0])
                for _ in range(2):
                    e = np.roll(X, -1, 1) - X
                    d = np.linalg.norm(e, axis=2)
                    g = (np.clip(d - Lu, 0, None) + 0.3 * np.clip(d - 0.55 * Lu, None, 0)) / np.maximum(d, 1e-6) * 0.5 * stiff
                    e = e * g[..., None]
                    X = X + e - np.roll(e, 1, 1)
                    for i in range(nv - 2, -1, -1):
                        if pin[i, 0, 0] < 1:
                            e = X[i] - X[i + 1]
                            q = np.linalg.norm(e, axis=1)
                            X[i] = X[i + 1] + e * (np.clip(q, 0.93 * Lv[i], Lv[i]) / np.maximum(q, 1e-6))[:, None]
                    X = X * (1 - pin) + L * pin
                X = X * (1 - 0.15 * (1 - pin)) + smooth_grid(X, 1, wrap=True) * 0.15 * (1 - pin)
                if it % 4 == 3 or it > iters - 3:
                    d, N, _ = B.signed(bv[k % cyc], X.reshape(-1, 3), 0.07)
                    X = X + (N * np.clip(margin - d, 0, 0.03)[:, None]).reshape(P.shape) * (1 - 0.5 * pin)
                    X = X + post * (np.clip(0.055 + margin - ((X - C) * post).sum(2), 0, 0.05) * calf)[..., None]
                    for i, j in zip(*np.nonzero(own)):
                        e = X[i, j] - C[i, j]
                        q = np.linalg.norm(e)
                        e = e / max(q, 1e-6)
                        h = bv[k % cyc].ray_cast(Vector(C[i, j]), Vector(e), 0.25)
                        if h[0] is not None and q < h[3] + margin:
                            X[i, j] = C[i, j] + e * (h[3] + margin)
            if k >= cyc // 2:
                tg.append(X.copy())
                Ms.append(M)
                d, N, _ = B.signed(bv[k % cyc], X.reshape(-1, 3), 0.07)
                n_ = Cloth("", X, None, "", wrap=True).normals()
                n_ = n_ * np.sign((n_ * (X - X.mean(1, keepdims=True))).sum())
                ct.append((d < margin + 0.012) & ((N * n_.reshape(-1, 3)).sum(1) > 0))
                nm.append(n_.reshape(-1, 3))
        log("draped", c, cyc, "frames")
    bi = [body.bi[b] for b in SIMB]
    F = len(tg)
    p = np.concatenate([P.reshape(-1, 3), np.ones((n, 1))], 1)
    A = np.stack([np.einsum("bij,nj->nbi", M[bi][:, :3], p) for M in Ms], 1)
    G_ = np.array(tg).reshape(F, n, 3).transpose(1, 0, 2)
    w = w0.reshape(n, NB)[:, bi]
    keep = pin.repeat(nu, 1).reshape(n, 1)
    w = w / np.maximum(w.sum(1, keepdims=True), 1e-9)
    wi = w.copy()

    def simplex(v):
        u = -np.sort(-v, 1)
        cs = np.cumsum(u, 1) - 1
        k = np.arange(1, v.shape[1] + 1)
        r = (u - cs / k > 0).sum(1)
        t = cs[np.arange(len(v)), r - 1] / r
        return np.maximum(v - t[:, None], 0)

    N_, ct = np.array(nm).transpose(1, 0, 2), np.array(ct).T
    An = np.einsum("nfbi,nfi->nfb", A, N_)
    gn = (G_ * N_).sum(2)
    act = ct * 1.0
    hk = 1 - (1 - back) * sstep(95, 130, np.abs(T)) * sstep(0.75, 0.60, Z)
    near = hk.reshape(n, 1) * gaussian_filter(ct.T.reshape(F, nv, nu).astype(float), (0, 1, 1), mode=("nearest", "nearest", "wrap")).reshape(F, n).T
    for outer in range(5):
        AA = np.einsum("nfbi,nfci->nbc", A, A) / F + hard / F * np.einsum("nfb,nfc,nf->nbc", An, An, act * near)
        Ab = np.einsum("nfbi,nfi->nb", A, G_) / F + hard / F * np.einsum("nfb,nf,nf->nb", An, gn, act * near)
        Lc = np.linalg.eigvalsh(AA)[:, -1] + 8 * lam
        y, t0 = w.copy(), 1.0
        for _ in range(its):
            nb = (lambda q: np.roll(q, 1, 1) + np.roll(q, -1, 1) + np.concatenate([q[1:], q[-1:]]) + np.concatenate([q[:1], q[:-1]]) - 4 * q)(y.reshape(nv, nu, -1)).reshape(n, -1)
            g = np.einsum("nbc,nc->nb", AA, y) - Ab - lam * nb
            w1 = simplex(y - g / Lc[:, None])
            w1 = wi * keep + w1 * (1 - keep)
            t1 = (1 + np.sqrt(1 + 4 * t0 * t0)) / 2
            y = w1 + (t0 - 1) / t1 * (w1 - w)
            w, t0 = w1, t1
        X = np.einsum("nfbi,nb->nfi", A, w)
        sink = gn - (X * N_).sum(2)
        act = (sink > 0) * 1.0
        log(f"fit {outer}: rms {np.sqrt(((X - G_) ** 2).sum(2).mean()) * 100:.2f} cm, sunk > 1 cm {((sink > 0.01) & ct).sum()} of {ct.sum()}")
    W = np.zeros((n, NB))
    W[:, bi] = w
    W = w0.reshape(n, NB) * keep + W * (1 - keep)
    if store:
        np.savez_compressed(store, P=P, W=W.astype(np.float32))
    return _wfun(W.reshape(nv, nu, NB), zs, th)


_sz, _st = np.arange(0.12, 1.201, 0.02), np.arange(-180, 180, 3.0)
SKR = ring_interp(slim_table(_sz, _st, lin([0.1, 0.9, 1.05, 1.18], [0.016, 0.016, 0.015, 0.012]),
                             lambda z: 0.055 * float(np.clip((0.92 - z) / 0.72, 0, 1))), _sz, _st)


def _w0(th, z):
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float))
    s = np.sin(np.pi / 2 * np.clip(SKR(th, z) * np.sin(np.radians(th)) / 0.10, -1, 1))[..., None]
    return skirtW(th, z, 1) * (1 + s) / 2 + skirtW(th, z, -1) * (1 - s) / 2


_SW = []


def skirt_w(th, z):
    if not _SW:
        _SW.append(drape_weights(SKR, _w0, 0.175, 1.168, lin([0.14, 0.6, 0.95, 1.08], [1.45, 1.35, 1.12, 1.0]),
                                 store=f"{ART}/cleric/source/skirt_weights.npz"))
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float))
    return _SW[0](th, z)


def skirt_r(th, z, lay=0.0):
    a = np.radians(th)
    amp = np.interp(z, [0.18, 0.40, 0.70, 0.90, 1.02, 1.10, 1.17], [0.017, 0.014, 0.009, 0.005, 0.0025, 0.0014, 0.0008])
    flat = np.maximum(FRONT(th) * 0.65, 0.50 * sstep(155, 172, np.abs(((np.asarray(th, float) + 180) % 360) - 180)))
    f = 0.80 * pipe(13 * a + 0.8 * np.sin(3 * a + 2.0 * z) + 0.5 * np.sin(5 * a - 2.2 * z + 1), 0.08) + 0.25 * np.sin(5 * a + 1.1 + np.sin(2 * z))
    return SKR(th, z) + lay + amp * (1 - flat) * (1 + f) * 0.80


def on_grid(c, x, z, back=False):
    nv, nu = c.P.shape[:2]
    fv = np.zeros(x.shape)
    fu = np.zeros(x.shape)
    half = np.arange(nu // 4, 3 * nu // 4 + 1) if not back else np.arange(3 * nu // 4, nu + nu // 4 + 1)
    for i in range(x.shape[0]):
        v = np.interp(z[i, 0], c.P[:, :, 2].mean(1), np.arange(nv))
        row = c.at(np.full(len(half), v), half % nu)[:, 0]
        row = np.maximum.accumulate(row if not back else -row)
        fu[i] = np.interp(x[i] if not back else -x[i], row + np.arange(len(row)) * 1e-7, half)
        fv[i] = v
    return fv, fu


def tab_uv(a, z, back):
    return np.dstack([(0.25 + 0.245 * np.asarray(a) * (-1 if back else 1)) + (0.5 if back else 0.0),
                      np.clip((z - ZT[0]) / (ZT[1] - ZT[0]), 0.0, 1.0)])


def bag(pc, p, out, w, width, height, depth, mat="leather"):
    o = unit(np.array([out[0], out[1], 0.0]))
    s = np.cross(UP, o)
    nu = 28
    A = np.arange(nu) / nu * 2 * np.pi
    V = np.array([0, 0.0, 0.03, 0.08, 0.2, 0.45, 0.75, 1.0, 1.0])
    g = np.array([0.02, 0.86, 0.96, 1.0, 1.02, 1.0, 0.96, 0.92, 0.02])
    d = np.array([0.02, 0.70, 0.90, 1.0, 1.05, 1.0, 0.85, 0.66, 0.02])
    sq = lambda x, e: np.sign(x) * np.abs(x) ** e
    Q = (p + s * (sq(np.cos(A), 0.45)[None] * g[:, None] * width / 2)[..., None]
         + o * ((sq(np.sin(A), 0.6)[None] * d[:, None] * 0.5 + 0.5) * depth)[..., None]
         + UP * ((V - 1) * height)[:, None, None])
    pc.cloth(Cloth("bag", Q, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 0.6, (9, nu + 1)),
                                        np.broadcast_to(V[:, None] * height * 2, (9, nu + 1))]),
                   mat, np.broadcast_to(w, (9, nu, NB)).copy(), wrap=True))
    T, b = np.meshgrid(np.linspace(0, 1, 13), np.linspace(-1, 1, 13), indexing="ij")
    H_f = height * 0.60 * (1 - 0.16 * np.abs(b) ** 4)
    y = np.interp(T, [0, 0.30, 0.45, 1], [0.0, 0.86, 1.02, 1.12]) * depth + 0.002
    z = np.where(T < 0.32, 0.006 * np.sin(np.pi * T / 0.64), 0.006 - (T - 0.32) / 0.68 * H_f)
    q = p + s * (b * width / 2 * 1.03)[..., None] + o * (y - 0.004 * np.abs(b) ** 5)[..., None] + UP * z[..., None]
    c = Cloth("flap", q, np.dstack([b * width, T * 0.25]), mat, np.broadcast_to(w, (13, 13, NB)).copy())
    N = unit(np.cross(np.gradient(q, axis=1), np.gradient(q, axis=0)))
    c.N = N if (N * o).sum() > 0 else -N
    plate(pc, c, 0.0030, "cord", 0.0034)
    return o, s


# ================================================================ LEGS
def leggings(pc):
    e = run_extra(0.0052, 0.0050, 0.013)
    up = lambda V: sstep(0.28, 0.33, V[:, 2])
    skin_layer(pc, "legcloth", lambda V: (V[:, 2] > 0.18) & (V[:, 2] < 1.15) & (body.arm_w < 0.02),
               [((0, 0, 0.210), (0, 0, -1)), ((0, 0, 1.135), (0, 0, 1))], lift=0.0050,
               extra=lambda V, N: e(V, N) * up(V) * sstep(1.06, 0.98, V[:, 2]) * (1 - sstep(0.07, 0.10, np.abs(V[:, 0])) * sstep(0.86, 0.91, V[:, 2])) - 0.0022 * (1 - up(V)),
               uv=leg_uv, period=0.55, under=False, tag="leggings")


def legs():
    pc = Piece("m_legs_cleric")
    pc.trim = "fit"
    nv, nu = (52, 192) if not FAST else (34, 124)
    v = np.linspace(0, 1, nv)
    th = np.arange(nu) / nu * 360 - 180
    V, T = np.meshgrid(v, th, indexing="ij")
    Z = 0.175 + (1.168 - 0.175) * V
    P = pol(T, Z, skirt_r(T, Z))
    u = np.arange(nu + 1) / nu
    UV = np.dstack([np.broadcast_to(u, (nv, nu + 1)), np.broadcast_to((Z[:, :1] - 0.12) / 1.08, (nv, nu + 1))])
    # Closed dark charcoal quilted under-robe
    c = Cloth("under_robe", P, UV, "undercloth", skirt_w(T, Z), wrap=True, margin=0.0100, weight_fix=0.25,
              pin_curve=sstep(1.13, 0.98, Z[:, 0]))
    c.max_off = 0.014
    c.sigma = 5.0
    c.hidden = True

    def trim(p):
        p.cloth(c)
        ragged_hem(p, c, "hem", 0.048, 0.007, 0.085, seed=3)
        q, n, W = edge_of(c, "top")[:3]
        p.ribbon(q - UP * 0.006, n, W, 0.016, 0.0030, "plain", "robe", closed=True, flat=True, tag="waistband")

        # Open-front indigo-purple brocade over-skirt (z = 0.295 .. 1.165)
        O = run_offset(c, 0.0075)
        nv_o, nu_o = (40, 140) if not FAST else (26, 96)
        # Open from +20 deg around the back to +340 deg (-20 deg), leaving a clean center-front slit
        th_o = np.linspace(22.0, 338.0, nu_o)
        th_o_wrap = ((th_o + 180.0) % 360.0) - 180.0
        z_o = np.linspace(0.295, 1.165, nv_o)
        Zo, To = np.meshgrid(z_o, th_o_wrap, indexing="ij")
        fv_o = (Zo - 0.175) / (1.168 - 0.175) * (nv - 1)
        fu_o = ((To + 180.0) / 360.0) * nu
        Qo = c.at(fv_o, fu_o) + c.at(fv_o, fu_o, O)
        Wo = c.at(fv_o, fu_o, c.W)
        uv_o = np.dstack([np.broadcast_to(np.linspace(0, 2.2, nu_o), (nv_o, nu_o)),
                          np.broadcast_to((z_o[:, None] - 0.295) * 1.4, (nv_o, nu_o))])
        ov = Cloth("over_skirt", Qo, uv_o, "robe", Wo, wrap=False)
        p.cloth(ov)
        hem_band(p, ov, "hem", 0.044, "g_band", "goldband", lift=0.0022)
        for w_edge in ("e0", "e1"):
            pe, ne, we = edge_of(ov, w_edge)[:3]
            p.ribbon(pe, ne, we, 0.008, 0.004, "g_band", "goldband", seg=6, tag="over_edge")

        # Two crimson gold-embroidered front stoles (hanging on left & right of front slit)
        O_st = run_offset(c, 0.0135)
        for sg in (-1, 1):
            ms, ks = (38, 11) if not FAST else (24, 9)
            zs_ = np.linspace(0.355, 1.162, ms)
            as_ = np.linspace(-1, 1, ks)
            As, Zs = np.meshgrid(as_, zs_, indexing="ij")
            As, Zs = As.T, Zs.T
            xc = sg * np.interp(Zs, [0.35, 0.80, 1.16], [0.118, 0.110, 0.098])
            hw = np.interp(Zs, [0.35, 0.80, 1.16], [0.044, 0.040, 0.036])
            fv, fu = on_grid(c, xc + As * hw, Zs, back=False)
            Q = c.at(fv, fu) + c.at(fv, fu, O_st)
            s_q = smooth_grid(Q, 4)
            Q[..., 1] = np.minimum(Q[..., 1], s_q[..., 1]) - 0.0025
            st_c = Cloth(f"stole_{'L' if sg > 0 else 'R'}", Q, tab_uv(As, Zs, False), "tabard", c.at(fv, fu, c.W))
            p.cloth(st_c)
            for w_e in ("e0", "e1"):
                pe, ne, we = edge_of(st_c, w_e)[:3]
                p.ribbon(pe, ne, we, 0.0052, 0.0038, "g_band", "goldband", seg=6, tag="stole_edge")
            # Row of 5 gold tassels hanging along the bottom edge of each stole
            pb, nb, wb = edge_of(st_c, "hem")[:3]
            idx_t = np.linspace(1, len(pb) - 2, 5).astype(int)
            for ti in idx_t:
                p.tassel(pb[ti] + nb[ti] * 0.002 + UP * 0.004, DOWN, 0.048, 0.0075, wb[ti], RNG)

        # Pointed indigo-purple brocade back vestment panel (V-point at bottom, z = 0.420 .. 1.162)
        mb, kb = (40, 15) if not FAST else (26, 11)
        zb_ = np.linspace(0.420, 1.162, mb)
        ab_ = np.linspace(-1, 1, kb)
        Ab, Zb = np.meshgrid(ab_, zb_, indexing="ij")
        Ab, Zb = Ab.T, Zb.T
        # Taper cleanly to a V-point below z = 0.64
        wb_ = np.interp(Zb, [0.420, 0.640, 0.90, 1.162], [0.004, 0.162, 0.148, 0.128])
        fv, fu = on_grid(c, Ab * wb_, Zb, back=True)
        Qb = c.at(fv, fu) + c.at(fv, fu, O_st)
        sb = smooth_grid(Qb, 5)
        Qb[..., 1] = np.maximum(Qb[..., 1], sb[..., 1]) + 0.0025
        bt = Cloth("tabard_back", Qb, tab_uv(Ab, Zb, True), "tabard", c.at(fv, fu, c.W))
        p.cloth(bt)
        for w_e in ("e0", "e1"):
            pe, ne, we = edge_of(bt, w_e)[:3]
            p.ribbon(pe, ne, we, 0.0062, 0.0042, "g_band", "goldband", seg=6, tag="back_tab_edge")

    CLOTHS.append((pc, c, trim))
    leggings(pc)
    return pc


# ================================================================ CHEST
def top_off(th, z):
    a = np.radians(th)
    g = 0.0024 * pipe(24 * a + 0.8 * np.sin(4 * a), 0.1) * sstep(1.26, 1.16, z) + 0.0032 * np.sin(7 * a + 14 * z) * sstep(1.15, 1.22, z) * sstep(1.42, 1.32, z)
    return np.interp(z, [1.10, 1.15, 1.19, 1.24, 1.32, 1.42, 1.52, 1.58],
                     [0.015, 0.017, 0.026, 0.030, 0.024, 0.014, 0.011, 0.009]) + g


def chest():
    pc = Piece("m_chest_cleric")
    pc.trim = "fit"
    dummy = Piece("x")
    zb = 1.115
    # Loose medieval robe upper (fine=False for clean decimation & high smooth for loose fit)
    V, N, F, W = skin_layer(
        dummy, "robe",
        lambda P: (P[:, 2] > 1.07) & (P[:, 2] < 1.67) & (np.abs(P[:, 0]) < 0.25),
        [((0, 0, zb), (0, 0, -1)), ((0.205, 0, 0), (1, 0, 0)), ((-0.205, 0, 0), (-1, 0, 0)), ((0, 0, 1.615), (0, 0, 1))],
        lift=0.010, smooth=14, under=False
    )
    # Clean round neckline opening
    e = V[:, :2] - [0, NECK_Y]
    s = np.where(V[:, 2] > 1.46, np.hypot(e[:, 0], e[:, 1]) - 0.085 - 0.006 * sstep(0.2, 0.9, -e[:, 1] / 0.08), 1.0)
    s = np.maximum(s, 1.2 * (1.467 + 0.102 * sstep(-0.065, -0.015, e[:, 1]) - V[:, 2]))
    F = [f for f in F if (s[list(f)] > 0).any()]
    nb = {}
    for f in F:
        for a in f:
            if s[a] <= 0:
                nb.setdefault(a, set()).update(b for b in f if s[b] > 0)
    for a, bs in nb.items():
        V[a] = np.mean([V[a] + (V[b] - V[a]) * (-s[a] / (s[b] - s[a])) for b in bs], 0)
    th = angle_of(V)
    r = np.hypot(V[:, 0], V[:, 1] - cy(V[:, 2]))
    arm = body.weights(V) @ np.array([1.0 if ("Arm" in b or "Hand" in b) else 0.0 for b in body.bones])
    k = sstep(1.55, 1.45, V[:, 2]) * (1 - sstep(0.05, 0.35, arm)) * (1 - sstep(0.155, 0.175, np.abs(V[:, 0])) * sstep(1.40, 1.44, V[:, 2]))
    want = TR(th, np.clip(V[:, 2], 1.04, 1.575)) + top_off(th, V[:, 2])
    r2 = r + k * np.maximum(want - r, 0)
    V = pol(th, V[:, 2], r2)
    LAYERS.append((V.copy(), F, W))
    add_round(pc, V, F, "robe", W, torso_uv, 1.0, "robe_top")
    bv = BVHTree.FromPolygons(V.tolist(), [tuple(int(i) for i in f) for f in F])
    fi = [np.array(f) for f in F]

    # Gold-trimmed standing collar & hem ribbon
    for L in loops(F)[:4]:
        p = V[L]
        z = p[:, 2].mean()
        if abs(p[:, 0].mean()) < 0.05 and len(L) > 20:
            o = np.argsort(angle_of(p)) if z < 1.3 else np.argsort(np.arctan2(p[:, 0], -(p[:, 1] - NECK_Y)))
            p, w = p[o], W[L][o]
            p = np.column_stack([gaussian_filter1d(p[:, i], 1.5 if z < 1.3 else 2.0, mode="wrap") for i in range(3)])
            n = unit((p - [0, NECK_Y if z > 1.3 else float(cy(z)), 0]) * [1, 1, 0] + [0, 0, 0 if z < 1.3 else 0.03])
            if z > 1.3:
                # Standing gold-trimmed collar + subtle linen inner collar
                pc.ribbon(p + n * 0.0035 + UP * 0.004, n, w, 0.020, 0.0050, "g_band", "goldband", closed=True, tag="collar_gold")
                pc.ribbon(p + n * 0.0028 + UP * 0.011, n, w, 0.011, 0.0030, "plain", "paper", closed=True, tag="collar_linen")
            else:
                pc.ribbon(p + n * 0.0008, n, w, 0.007, 0.0026, "plain", "robe", closed=True, tag="hem_edge")

    # ---- Upper halves of the two crimson front stoles draped over the chest
    for sg in (-1, 1):
        m, k_ = (28, 11) if not FAST else (20, 9)
        z_u = np.linspace(0.0, 1.0, m)
        A, Zz = np.meshgrid(np.linspace(-1, 1, k_), z_u)
        xc = sg * np.interp(z_u, [0.0, 0.5, 1.0], [0.098, 0.094, 0.088])[:, None]
        hw = np.interp(z_u, [0.0, 0.5, 1.0], [0.036, 0.038, 0.035])[:, None]
        X = xc + A * hw
        Zz = zb + 0.005 + (1.535 - zb) * Zz
        Y = np.full(X.shape, np.nan)
        Wt = np.zeros(X.shape + (NB,))
        for i in np.ndindex(X.shape):
            h = bv.ray_cast(Vector((X[i], -0.6, max(Zz[i], zb + 0.008))), Vector((0, 1, 0)))
            if h[0] is not None:
                Y[i] = h[0].y
                f = fi[h[2]]
                q = 1 / (np.linalg.norm(V[f] - np.array(h[0]), axis=1) + 1e-5)
                Wt[i] = (W[f] * (q / q.sum())[:, None]).sum(0)
        for i in range(m):
            g = np.isfinite(Y[i])
            if g.sum() > 2:
                j = np.array([np.flatnonzero(g)[np.argmin(np.abs(np.flatnonzero(g) - x))] for x in range(k_)])
                Y[i], Wt[i] = np.interp(np.arange(k_), np.flatnonzero(g), Y[i, g]), Wt[i, j]
            elif i > 0:
                Y[i], Wt[i] = Y[i - 1], Wt[i - 1]
        S = gaussian_filter(Y * (-1), (1.4, 1.2), mode="nearest")
        Y = -np.maximum(S, -Y)
        t = Cloth(f"stole_top_{'L' if sg > 0 else 'R'}", np.stack([X, Y - 0.0065, Zz], -1),
                  tab_uv(A, Zz, False), "tabard", smooth_grid(Wt, 2))
        pc.cloth(t)
        for w_e in ("e0", "e1"):
            pe, ne, we = edge_of(t, w_e)[:3]
            pc.ribbon(pe, ne, we, 0.0048, 0.0036, "g_band", "goldband", seg=6, tag="stole_top_edge")
        underlayer(t.P, t.W)

    # ---- Ornate gold sunburst chest medallion & necklace chain (Male Cleric.png)
    hm = bv.ray_cast(Vector((0.0, -0.6, 1.365)), Vector((0, 1, 0)))
    if hm[0] is not None:
        mp = np.array(hm[0]) + np.array([0.0, -0.013, 0.0])
        fm = fi[hm[2]]
        mw = W[fm].mean(0)
        # 16-pointed sunburst outline + medallion face using CELL["medal"]
        ang = np.linspace(0, 2 * np.pi, 32, endpoint=False)
        rad = np.where(np.arange(32) % 2 == 0, 0.056, 0.036)
        ol = np.column_stack([rad * np.cos(ang), rad * np.sin(ang)])
        plaque(pc, mp, np.array([0.0, -1.0, 0.0]), UP, ol, 0.0065, mw, cell="medal", rim=0.0030)
        # Chain rising from medallion up to both sides of the collar
        for sg in (-1, 1):
            u_c = np.linspace(0, 1, 14)
            cx_ = sg * (0.008 + 0.072 * u_c ** 0.85)
            cz_ = 1.395 + 0.140 * u_c
            pts, ws_ = [], []
            for x_, z_ in zip(cx_, cz_):
                hc = bv.ray_cast(Vector((x_, -0.6, z_)), Vector((0, 1, 0)))
                if hc[0] is not None:
                    pts.append(np.array(hc[0]) + np.array([0.0, -0.011, 0.0]))
                    ws_.append(W[fi[hc[2]]].mean(0))
            if len(pts) >= 4:
                pc.ribbon(np.array(pts), np.tile([0.0, -1.0, 0.0], (len(pts), 1)), np.array(ws_),
                          0.0065, 0.0045, "plain", seg=6, tag="medallion_chain")

    # ---- Loose dark charcoal sleeves (shoulder to mid-forearm) + gold-trimmed brown leather bracers
    for sg in (1, -1):
        ring = arm_tools(sg)[2]
        nv, nu = (36, 48) if not FAST else (24, 34)
        ph = np.arange(nu) / nu * 360
        Q, PH = np.meshgrid(np.linspace(0, 1, nv), ph, indexing="ij")
        a = np.radians(PH)
        un = 0.5 - 0.5 * np.cos(a)
        fb = np.sin(a) ** 2
        x0 = 0.175 + 0.008 * un
        X = x0 + (0.555 + 0.008 * un - x0) * Q
        topo = np.interp(X, [0.17, 0.30, 0.55], [0.010, 0.013, 0.015])
        mid = np.interp(X, [0.17, 0.30, 0.45, 0.55], [0.011, 0.018, 0.024, 0.026])
        low = np.interp(X, [0.17, 0.30, 0.45, 0.55], [0.010, 0.022, 0.036, 0.042])
        off = topo * (1 - un) ** 1.2 * (1 - fb) + mid * fb + low * un ** 1.2 * (1 - fb)
        off += sstep(0.20, 0.35, X) * (0.0030 * np.sin(36 * X + 2.0 * np.cos(a)) * (0.5 + 0.5 * un))
        P = ring(X, PH, off)
        W0 = body.weights(ring(X, PH, 0.001).reshape(-1, 3)).reshape(nv, nu, NB)
        U = np.arange(nu + 1) / nu
        UV = np.dstack([np.broadcast_to(U, (nv, nu + 1)), np.broadcast_to(np.linspace(0.35, 0.85, nv)[:, None], (nv, nu + 1))])
        c = Cloth(f"sleeve_{'L' if sg > 0 else 'R'}", P, UV, "undercloth", smooth_grid(W0, 4, wrap=True),
                  wrap=True, margin=0.005, weight_fix=0.45)
        c.is_layer = True
        c.max_off = 0.010

        def trim_sl(p, c=c):
            ragged_hem(p, c, "top", 0.012, 0.005, 0.04, seed=8)
        CLOTHS.append((pc, c, trim_sl))

        # Fitted lining inside sleeve so no skin shows at elbow/shoulder bend
        skin_layer(pc, "undercloth", lambda P: (P[:, 0] * sg > 0.15) & (P[:, 0] * sg < 0.54) & (P[:, 2] > 1.33),
                   [((sg * 0.165, 0, 0), (-sg, 0, 0)), ((sg * 0.525, 0, 0), (sg, 0, 0))],
                   lift=0.0068, uv=arm_uv, period=0.35)

        # Worn brown leather forearm bracer with gold embroidered trim (x = 0.548 .. 0.710, Male Cleric.png)
        nb_v, nb_u = (18, 36) if not FAST else (14, 28)
        ph_b = np.arange(nb_u) / nb_u * 360
        Qb, PHb = np.meshgrid(np.linspace(0, 1, nb_v), ph_b, indexing="ij")
        Xb = 0.548 + (0.710 - 0.548) * Qb
        off_b = np.interp(Xb, [0.548, 0.590, 0.710], [0.0115, 0.0105, 0.0100])
        Pb = ring(Xb, PHb, off_b)
        Wb = body.weights(ring(Xb, PHb, 0.001).reshape(-1, 3)).reshape(nb_v, nb_u, NB)
        s_name = "Left" if sg > 0 else "Right"
        for i, b in enumerate(body.bones):
            if (s_name + "Hand") in b:
                Wb[..., body.bi[s_name + "ForeArm"]] += Wb[..., i]
                Wb[..., i] = 0
        Ub = np.arange(nb_u + 1) / nb_u * 0.5
        UVb = np.dstack([np.broadcast_to(Ub, (nb_v, nb_u + 1)), np.broadcast_to(Qb[:, :1] * 0.5, (nb_v, nb_u + 1))])
        br = Cloth(f"bracer_{'L' if sg > 0 else 'R'}", Pb, UVb, "leather", smooth_grid(Wb, 3, wrap=True), wrap=True)
        pc.cloth(br)
        # Gold trim band at the wrist end of each bracer (proximal end tucks cleanly under the sleeve hem)
        pe, ne, we = edge_of(br, "top")[:3]
        pc.ribbon(pe + ne * 0.0015, ne, we, 0.013, 0.0040, "g_band", "goldband", closed=True, flat=True, tag="bracer_trim")
    return pc


# ================================================================ WAIST
def plaque(pc, p, out, up, outline, thick, W, cell=None, rim=0.0, row="plain"):
    o = unit(out)
    u = unit(np.asarray(up, float) - (np.asarray(up, float) @ o) * o)
    s = np.cross(u, o)
    q = np.asarray(outline, float)
    n = len(q)
    at = lambda z: np.asarray(p) + s * q[:, :1] + u * q[:, 1:] + o * z
    h = np.abs(q).max(0)
    if cell:
        x0, y0 = CELL[cell]
        uv = np.column_stack([x0 + 0.125 + q[:, 0] / h[0] * 0.118, y0 + 0.125 + q[:, 1] / h[1] * 0.118])
        c0 = (x0 + 0.125, y0 + 0.125)
    else:
        v0, v1, _ = ROW[row]
        uv = np.column_stack([0.3 + q[:, 0] * 2.2, v0 + (v1 - v0) * (0.5 + 0.45 * q[:, 1] / h[1])])
        c0 = (0.3, (v0 + v1) / 2)
    for z, fl in ((thick / 2, False), (-thick / 2, True)):
        F = [(n, i, (i + 1) % n) for i in range(n)]
        pc.add(np.vstack([at(z), np.asarray(p) + o * z]), [f[::-1] for f in F] if fl else F,
               np.vstack([uv, c0]), "fit", W, smooth=False, tag="plaque")
    v0, v1, _ = ROW[row]
    a, b = at(thick / 2), at(-thick / 2)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([q, q[:1]]), axis=0), axis=1))]) * 2
    for i in range(n):
        j = (i + 1) % n
        pc.add(np.array([a[i], a[j], b[j], b[i]]), [(0, 1, 2, 3)],
               np.array([(L[i], v1), (L[i + 1], v1), (L[i + 1], v0), (L[i], v0)]), "fit", W, smooth=False, tag="plaque")
    if rim:
        pc.ribbon(a, o, W, rim, rim, row, closed=True, seg=6, tag="rim")


def cross(pc, p, out, W, h=0.064, w=0.042, b=0.0048):
    o = unit(np.array([out[0], out[1], 0.0]))
    t = h * 0.30
    e = b * 1.75
    q = [(-b, -h * 0.60), (-e, -h * 0.66), (-e, -h * 0.70), (e, -h * 0.70), (e, -h * 0.66), (b, -h * 0.60),
         (b, -b), (w * 0.44, -b), (w * 0.5, -e), (w * 0.5, e), (w * 0.44, b), (b, b),
         (b, t * 0.86), (e, t), (-e, t), (-b, t * 0.86), (-b, b),
         (-w * 0.44, b), (-w * 0.5, e), (-w * 0.5, -e), (-w * 0.44, -b), (-b, -b)]
    c = np.asarray(p) + DOWN * (t + 0.010) + o * 0.003
    plaque(pc, c, o, UP, q, 0.0058, W)
    pc.bead(c + o * 0.0030, o, b * 0.9, 0.0025, W, "plain", tag="cross")
    pc.torus(np.asarray(p) + DOWN * 0.004 + o * 0.003, np.cross(UP, o), 0.0055, 0.0016, W, seg=10, ring=5, tag="ring")


def hang(th, z, clear):
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float))
    q = np.linspace(-9, 9, 7)
    r = np.max([skirt_r(th + d, np.maximum(z, 0.18)) for d in q], 0) + 0.014 + clear
    return pol(th, z, r), radial(th), skirt_w(th, z)


def waist():
    pc = Piece("m_waist_cleric")
    pc.trim = "fit"
    T = np.arange(0, 360, 2.0 if not FAST else 3.0) - 180
    base = np.max([np.maximum(hipR(T, np.full(len(T), z)), TR(T, np.full(len(T), z))) for z in (1.10, 1.13, 1.16)], 0)
    base = np.maximum(gaussian_filter1d(base, 3, mode="wrap"), base)
    base = gaussian_filter1d(base, 2, mode="wrap") + 0.032
    rr = lambda t: np.interp(((np.asarray(t, float) + 180) % 360) - 180, np.append(T, 180), np.append(base, base[0]))
    H = lambda t, z: hipW(np.atleast_1d(np.asarray(t, float)), np.atleast_1d(np.asarray(z, float)))

    def at(t, z=BELT, out=0.012):
        return pol(np.array([float(t)]), np.array([z]), np.array([float(rr(t)) + out]))[0], radial(np.array([float(t)]))[0], H(t, z)[0]

    # Wide indigo-purple brocade waist sash behind the leather belts (Male Cleric.png)
    pc.ribbon(pol(T, np.full(len(T), BELT), base - 0.002), radial(T), H(T, np.full(len(T), BELT)),
              0.088, 0.012, "plain", "robe", closed=True, flat=True, tag="sash")

    # Double worn brown leather belt + front brass buckle & hanging leather tongue
    R_belt = lambda t, z: rr(t) + 0.011
    belt(pc, lambda t: BELT + 0.016 - 0.004 * np.cos(np.radians(t)), 0.034, 0.0055, 0.003,
         R=R_belt, row="lth", mat="leather", buckle_th=-3.0, buckle_size=1.15, tongue=0.22, tongue_th=4.0, clear=0.052)
    belt(pc, lambda t: BELT - 0.018 - 0.009 * np.sin(np.radians(t)), 0.024, 0.0045, 0.003,
         R=R_belt, row="lth", mat="leather2", buckle_th=None)

    # Right hip leather satchel pouch (-76 deg)
    p_bag, o_bag, w_bag = at(-76.0, BELT - 0.042, 0.014)
    bag(pc, p_bag, o_bag, w_bag, 0.098, 0.115, 0.044, "leather")

    # Hanging brass incense censer on twin chains below right hip (-84 deg, Male Cleric.png)
    pc_c, oc_c, wc_c = at(-84.0, BELT - 0.065, 0.030)
    s_c = np.cross(UP, oc_c)
    cen_top = pc_c + DOWN * 0.215 + oc_c * 0.024
    for dk in (-1, 1):
        u_ch = np.linspace(0, 1, 10)[:, None]
        p0 = pc_c + s_c * (dk * 0.022)
        p1 = cen_top + s_c * (dk * 0.032) + DOWN * 0.020
        ch_pts = p0 * (1 - u_ch) + p1 * u_ch
        pc.ribbon(ch_pts, oc_c, wc_c, 0.0040, 0.0038, "plain", seg=5, tag="censer_chain")
    cen_prof = smooth_prof([
        (0.000, 0.001), (0.010, 0.018), (0.028, 0.036), (0.048, 0.042),
        (0.068, 0.036), (0.088, 0.022), (0.100, 0.028), (0.110, 0.001),
    ], 18)
    n_pre = len(pc.uv)
    lathe(pc, cen_top, DOWN, cen_prof, wc_c, "fit", seg=16, out=oc_c, tag="censer")
    v0_br, v1_br, _ = ROW["plain"]
    for j in range(n_pre, len(pc.uv)):
        pc.uv[j][:, 1] = v0_br + (v1_br - v0_br) * (0.15 + 0.70 * np.clip(pc.uv[j][:, 1], 0, 1))

    # Small hanging brass reliquary charm at front-right (-46 deg)
    p_rel, o_rel, w_rel = at(-46.0, BELT - 0.040, 0.022)
    rel_prof = smooth_prof([
        (0.000, 0.001), (0.008, 0.013), (0.035, 0.015), (0.062, 0.013), (0.072, 0.001)
    ], 12)
    n_pre = len(pc.uv)
    lathe(pc, p_rel + DOWN * 0.018, DOWN, rel_prof, w_rel, "fit", seg=12, out=o_rel, tag="reliquary")
    for j in range(n_pre, len(pc.uv)):
        pc.uv[j][:, 1] = v0_br + (v1_br - v0_br) * (0.15 + 0.70 * np.clip(pc.uv[j][:, 1], 0, 1))

    # Rolled parchment scroll tucked on left hip (+66 deg, reused from female cleric.py)
    th_sc, z_sc = 66.0, BELT - 0.082
    r_sc = float(np.max([skirt_r(th_sc + d, z_sc + e) for d in (-18, -8, 0, 8, 18) for e in (-0.02, 0, 0.02)])) + 0.038
    p_sc = pol(np.array([th_sc]), np.array([z_sc]), np.array([r_sc]))[0]
    o_sc = radial(np.array([th_sc]))[0]
    s_sc = np.cross(UP, o_sc)
    w_sc = H(th_sc, z_sc)[0] * 0.6 + skirt_w(np.array([th_sc]), np.array([0.92]))[0] * 0.4
    ax_sc = unit(s_sc + UP * 0.20)
    scroll(pc, p_sc, ax_sc, w_sc, 0.155, 0.024, ties=2, tie="strap", tie_w=0.012)

    # Long wooden prayer beads / rosary with brass Latin cross on left/back-left hip (reused from female cleric.py)
    def beads(P, O, W, r=0.0088, step=0.0185):
        L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
        a, b, c = spaced(P, L / max(1, round(L / step)), O, W)
        for x, y, w in zip(a, b, c):
            pc.bead(x, UP, r, r * 0.95, w, "amber", seg=8, rows=5, tag="bead")

    u_r = np.linspace(0, 1, 56)
    t_r = np.interp(u_r, [0, 0.30, 0.48, 0.54, 0.78, 1.0], [74.0, 82.0, 96.0, 102.0, 118.0, 128.0])
    z_r = np.interp(u_r, [0, 0.30, 0.48, 0.54, 0.78, 1.0], [BELT - 0.010, 0.920, 0.770, 0.770, 0.930, BELT - 0.005])
    t_r, z_r = gaussian_filter1d(t_r, 2.0, mode="nearest"), gaussian_filter1d(z_r, 2.0, mode="nearest")
    Pr, Or, Wr = hang(t_r, z_r, 0.016)
    kr = sstep(BELT - 0.01, 1.02, z_r)[:, None]
    Wr = H(t_r, np.clip(z_r, WZ[0], WZ[-1])) * (1 - kr) + Wr * kr
    beads(Pr, Or, Wr)
    mid_i = len(u_r) // 2
    cross(pc, Pr[mid_i] + DOWN * 0.022, Or[mid_i], Wr[mid_i], 0.076, 0.044, 0.0055)
    return pc


# ================================================================ BACK
def back():
    pc = Piece("m_back_cleric")
    pc.trim = "fit"
    # Wide indigo-purple brocade shoulder mantle (reused short_cape from female cleric.py, NO hood)
    c = short_cape(
        "cape",
        length=lambda t: 0.365 + 0.035 * np.exp(-((((t + 180) % 360) - 180) / 50.0) ** 2) - 0.025 * np.exp(-((abs(((t + 180) % 360) - 180) - 180) / 42.0) ** 2),
        th0=34.0, th1=326.0, lift=0.028, over=0.008, mat="robe", folds=11, fold=0.007, flare=0.16,
        nv=44 if not FAST else 30, nu=180 if not FAST else 120, beside=(0.34, 0.19, 0.34)
    )
    top = _BV[True]
    ay = {s: arm_tools(s)[0] for s in (1, -1)}
    for k in range(3):
        c.P = smooth_grid(c.P, 2) if k else c.P
        for i in np.ndindex(c.P.shape[:2]):
            x, y, z = c.P[i]
            e = abs(y - float(ay[1 if x > 0 else -1](abs(x)))) if abs(x) > 0.14 else 1.0
            if e < 0.075:
                h = top.ray_cast(Vector((x, y, 1.74)), Vector(DOWN), 0.4)
                if h[0] is not None and h[0].z > 1.44:
                    c.P[i][2] = max(z, h[0].z + 0.040 * (1 - 0.45 * sstep(0.048, 0.075, e)))

    q = c.P.reshape(-1, 3)
    for _ in range(4):
        d, n, _q = B.signed(top, q, 0.09)
        q = q + n * np.clip(0.024 + 0.015 * sstep(0.18, 0.25, np.abs(q[:, 0])) - d, 0, 0.035)[:, None] * (np.abs(q[:, :1]) > 0.12)
    c.P = q.reshape(c.P.shape)

    x = np.abs(c.P[..., 0])
    L = c.P[..., 0] > 0
    az = arm_tools(1)[1]
    dist = np.hypot(c.P[..., 1] - np.where(L, ay[1](x), ay[-1](x)), c.P[..., 2] - az(x))
    a = ((1 - 0.80 * sstep(0.085, 0.190, dist)) * sstep(0.140, 0.220, x))[..., None]
    base = drop_arms(body.weights(q).reshape(c.P.shape[:2] + (NB,)), sstep(0.10, 0.18, x))
    c.W = smooth_grid(base * (1 - a) + a * np.where(L[..., None], bone(LeftArm=1.0), bone(RightArm=1.0)), 6)

    def trim(p):
        b = hem_band(p, c, "hem", 0.048, "g_band", "goldband", lift=0.0026)
        ragged_hem(p, b, "hem", 0.008, 0.005, 0.055, seed=4)
        for w in ("e0", "e1"):
            hem_band(p, c, w, 0.040, "g_band", "goldband", lift=0.0034)
            q_, n_, W_ = edge_of(c, w)[:3]
            p.ribbon(q_, n_, W_, 0.006, 0.005, "g_band", "goldband", seg=6, tag="cape_edge")

        # Crimson & gold embroidered back collar yoke at the nape (Male Cleric.png)
        pt, nt, wt = edge_of(c, "top")[:3]
        back_m = pt[:, 1] > NECK_Y - 0.01
        if back_m.sum() > 6:
            p.ribbon(pt[back_m] + nt[back_m] * 0.003, nt[back_m], wt[back_m], 0.032, 0.005, "g_band", "goldband", flat=True, tag="back_collar")

        # Large ornate gold flared cross mounted on the center back of the mantle (Male Cleric.png)
        u_mid = c.P.shape[1] // 2
        v_rows = np.arange(c.P.shape[0])
        z_col = c.P[:, u_mid, 2]
        v_c = int(np.argmin(np.abs(z_col - 1.430)))
        N_c = c.normals()
        out_c = unit(N_c[v_c, u_mid])
        if out_c[1] < 0:
            out_c = -out_c
        center_p = c.P[v_c, u_mid] + out_c * 0.0065
        w_cross = c.W[v_c, u_mid]
        # Flared cathedral cross silhouette (0.175m tall x 0.135m wide)
        hh_c, ww_c, bb_c = 0.175, 0.135, 0.013
        ee_c = bb_c * 1.85
        tc = hh_c * 0.34
        ol_c = [(-bb_c, -hh_c * 0.56), (-ee_c, -hh_c * 0.62), (-ee_c, -hh_c * 0.66), (ee_c, -hh_c * 0.66),
                (ee_c, -hh_c * 0.62), (bb_c, -hh_c * 0.56), (bb_c, -bb_c), (ww_c * 0.42, -bb_c),
                (ww_c * 0.50, -ee_c), (ww_c * 0.50, ee_c), (ww_c * 0.42, bb_c), (bb_c, bb_c),
                (bb_c, tc * 0.86), (ee_c, tc), (-ee_c, tc), (-bb_c, tc * 0.86), (-bb_c, bb_c),
                (-ww_c * 0.42, bb_c), (-ww_c * 0.50, ee_c), (-ww_c * 0.50, -ee_c), (-ww_c * 0.42, -bb_c), (-bb_c, -bb_c)]
        plaque(p, center_p, out_c, UP, ol_c, 0.0055, w_cross, rim=0.0030)

    CLOTHS.append((pc, c, trim))
    return pc


# ================================================================ FEET
def feet(sg):
    pc = Piece("m_feet_cleric." + ("L" if sg > 0 else "R"))
    pc.trim = "fit"
    crease = lambda V, N: (0.0022 * np.sin(150 * V[:, 2] + 3 * V[:, 0] * 20) * sstep(0.10, 0.14, V[:, 2])
                           + 0.0016 * np.sin(170 * V[:, 1] + 40 * V[:, 0]) * sstep(0.11, 0.05, V[:, 2])
                           * sstep(-0.20, -0.16, V[:, 1]) * sstep(-0.06, -0.10, V[:, 1]) * sstep(0.02, 0.05, V[:, 2]))
    V, N, F = boot(pc, sg, 0.275, "leather", "leather2", lift=0.0065, extra=crease)
    for q in pc.v[-2:]:
        q[:, 2] = np.where(q[:, 2] < 0.004, q[:, 2] - 0.006, q[:, 2])
    bv = BVHTree.FromPolygons(V.tolist(), [tuple(int(i) for i in f) for f in F])
    m = np.abs(V[:, 2] - 0.16) < 0.02
    cx, cyy = V[m, 0].mean(), V[m, 1].mean()

    def lay(P, D, width=0.0064):
        p, n = [], []
        for a, d in zip(P, D):
            h = bv.ray_cast(Vector(a), Vector(d))
            if h[0] is not None:
                p.append(np.array(h[0]) - np.asarray(d) * 0.0022)
                n.append(-np.asarray(d))
        if len(p) < 3:
            return np.zeros((0, 3))
        p = np.array(p)
        p = np.column_stack([gaussian_filter1d(p[:, i], 0.8, mode="nearest") for i in range(3)])
        pc.ribbon(p, np.array(n), body.weights(p), width, 0.0046, "cord", seg=6, tag="lace")
        return p

    # Ankle straps + crossed instep laces (adapted from female cleric.py)
    turns = 4.0
    a = np.linspace(0, 2 * np.pi * turns, int(turns * (28 if not FAST else 18)))
    z = 0.145 + 0.105 * a / a[-1] + 0.004 * np.sin(a + 0.6)
    d = np.column_stack([np.sin(a), -np.cos(a), 0 * a])
    o = np.column_stack([np.full(len(a), cx), np.full(len(a), cyy), z])
    lay(o + d * 0.15, -d)
    for k in (1, -1):
        for y0, y1 in ((-0.085, -0.125), (-0.110, -0.152)):
            u = np.linspace(-1, 1, 15)
            X = cx + sg * 0.010 + k * 0.042 * u
            Y = np.interp(u, [-1, 1], [y0, y1])
            P = np.column_stack([X, Y, np.full(15, 0.20)])
            lay(P, np.tile([0, 0.25, -0.968], (15, 1)))
    q = np.array(loops(F)[0])
    p = V[q]
    o = np.argsort(np.arctan2(p[:, 0] - cx, p[:, 1] - cyy))
    p = p[o]
    if p[:, 2].mean() > 0.18:
        n = unit((p - [cx, cyy, 0]) * [1, 1, 0])
        pc.ribbon(p + n * 0.0005, n, body.weights(p), 0.011, 0.0055, "strap", closed=True, tag="boot_top")
    return pc


run("cleric", [("legs", legs), ("chest", chest), ("waist", waist), ("back", back), ("feet", feet)],
    ["robe", "undercloth", "tabard", "goldband", "fit", "leather", "leather2", "paper", "legcloth"])
