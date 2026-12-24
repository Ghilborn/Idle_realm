"""Builders for the male cloth outfits (leather tier 1, mage tiers 1-4, alchemist), all driven by the widths measured in the owner's picture (guide A4, step 5a).

  from robes_m import *        (sets the male body, brings gear, shapes and kit)

  Skirt(widths, ...)   one surface round hips and legs that has the measured half width at every height, with weights fitted to a draped cloth on the run frames; .grid() a cloth on it
  trunk, sleeve, under_sleeves, trousers, glove, collar      clothes on the body        hood_down     hood lying on the shoulders
  mantle               stiff or soft shoulder piece, its edge given by angle             back_cape     long cape with a measured outline and hem
  picture, lay, strip  put a sheet or a strip on any grid at places (x, z) read from the picture                    turned, crystal, flask, vial   small things with a cell of the "gems" sheet
"""
import os
import sys

os.environ["OUTFIT_SEX"] = "m"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gear
from gear import *

TILE.update(brocade2=0.5, robe=0.5, robe2=0.5, under=0.5, lining=0.5, trouser=0.5, mantle=0.5, sash=0.5, skirt=1.0)
lin = lambda xs, ys: (lambda x: np.interp(x, xs, ys))
con = lambda a: (lambda t: np.full(np.shape(t), float(a)))
_ts = torso_shell(1.04, 1.58)
A_ = lambda th: np.abs(((np.asarray(th, float) + 180) % 360) - 180)      # angle from the front, 0..180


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


def picture(c):
    """places given as (x, z) in metres, as seen in the owner's front or back picture, on a grid whose rows are level"""
    if getattr(c, "loc", None):                                    # a grid that knows its own places (tailor_m.panel)
        return c.loc
    a, b = c.P.shape[:2]; Z = c.P[..., 2].mean(1); k = np.linspace(0, a - 1, 160); T = c.at(np.repeat(k[:, None], b, 1), np.repeat(np.arange(b)[None], 160, 0).astype(float))[..., 0]; s = 1 if T[0, -1] > T[0, 0] else -1
    T = np.maximum.accumulate(T[:, ::s], 1) + np.arange(b) * 1e-7; I = np.arange(b)[::s].astype(float)

    def f(x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); v = np.interp(z, Z, np.arange(a)); i = np.rint(v / (a - 1) * 159).astype(int); return v, np.array([np.interp(p, T[j], I) for p, j in zip(x.ravel(), i.ravel())]).reshape(x.shape)
    return f


def tube(c, mid):
    """places (x along the skin from the line at share mid, height z) on a limb grid"""
    a, b = c.P.shape[:2]; Z = c.P[..., 2].mean(1); R = np.linalg.norm(np.roll(c.P, -1, 1) - c.P, axis=2).sum(1); return lambda x, z: (np.interp(z, Z, np.arange(a)), (mid + np.asarray(x) / np.interp(z, Z, R)) * b)


# ================================================================ places read from the picture
_OF = {}


def off(c, t):
    k = (id(c), round(t, 5))
    if k not in _OF:
        _OF[k] = (c, run_offset(c, t))
    return _OF[k][1]


def lay(pc, c, X, Z, lift=0.004, mat="border", uv=None, thick=0.0, edge=None, edge_w=0.006, W=None, name="lay", loc=None, stiff=False, sides="lrbt", behind=None):
    """a sheet on grid c at picture places X, Z (rows from the bottom). uv: None = the seamless tile, ("row", name) = along a border row, ("pic", x0, x1, z0, z1) = the sheet cut from the picture,
    ("skirt",) = the skirt sheet. thick: a plate with that thickness. edge: a trim row round it (sides: l r b t). W: one weight for all"""
    X, Z = np.broadcast_arrays(np.asarray(X, float), np.asarray(Z, float)); v, u = (loc or picture(c))(X, Z); O = off(c, lift) if not stiff else outward(c) * lift; P = c.at(v, u) + c.at(v, u, O); n = unit(c.at(v, u, outward(c))); w = c.at(v, u, c.W)
    w = w if W is None else np.broadcast_to(W, w.shape).copy(); L = lambda ax: np.concatenate([np.zeros_like(np.take(X, [0], ax)), np.cumsum(np.hypot(np.diff(X, axis=ax), np.diff(Z, axis=ax)), ax)], ax)
    if uv is None:
        U = np.dstack([X, Z]) * tile(mat)
    elif uv[0] == "row":
        v0, v1, ar = ROW[uv[1]]; wd = L(1)[:, -1].mean(); U = np.dstack([L(0) / (wd / ar), v0 + (v1 - v0) * L(1) / np.maximum(L(1)[:, -1:], 1e-6)])
    elif uv[0] == "pic":
        U = np.dstack([(X - uv[1]) / (uv[2] - uv[1]), (Z - uv[3]) / (uv[4] - uv[3])])
    else:
        U = skirt_uv(X / 0.8 * 180, Z)
    if (np.cross(P[1:, :-1] - P[:-1, :-1], P[:-1, 1:] - P[:-1, :-1]) * n[:-1, :-1]).sum() > 0:
        P, U, w, n = P[:, ::-1], U[:, ::-1], w[:, ::-1], n[:, ::-1]; sides = sides.translate(str.maketrans("lr", "rl"))
    k = Cloth(name, P, U, mat, w); k.N = n
    if thick and behind:                                           # its back in another cloth
        pc.cloth(k); pc.cloth(Cloth(name + "_back", P - n * thick, np.dstack([X, Z]) * tile(behind), behind, w), flip=True); pc.ribbon(np.concatenate([P[::-1, 0], P[0, 1:], P[1:, -1]]) - np.concatenate([n[::-1, 0], n[0, 1:], n[1:, -1]]) * thick / 2, np.concatenate([n[::-1, 0], n[0, 1:], n[1:, -1]]), np.concatenate([w[::-1, 0], w[0, 1:], w[1:, -1]]), edge_w, thick + 0.0022, edge or "cord", tag=name + "_edge")
    elif thick:
        plate(pc, k, thick, edge, edge_w)
    else:
        pc.cloth(k)
        for s, i in (("l", (slice(None), 0)), ("r", (slice(None), -1)), ("b", (0,)), ("t", (-1,))):
            if edge and s in sides:
                pc.ribbon(P[i] + n[i] * 0.0008, n[i], w[i], edge_w, max(0.0026, edge_w * 0.45), edge, tag=name + "_edge")
    return k


def strip(pc, c, pts, width, row="b_glyph", lift=0.005, mat="border", edge="cord", edge_w=0.0045, thick=0.0, n=None, **kw):
    """an embroidered strip along picture places pts, width metres (a number, or one per point)"""
    q = np.array(pts, float); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); n = n or max(4, int(L[-1] / (0.030 if FAST else 0.016))); s = np.linspace(0, L[-1], n); x, z = np.interp(s, L, q[:, 0]), np.interp(s, L, q[:, 1])
    d = unit(np.column_stack([np.gradient(x), np.gradient(z)])); a = np.linspace(-0.5, 0.5, 5); w = np.broadcast_to(np.interp(s, L, np.broadcast_to(width, len(q))), n)[:, None]
    return lay(pc, c, x[:, None] + d[:, 1:] * a * w, z[:, None] - d[:, :1] * a * w, lift, mat, ("row", row) if row else None, thick, edge, edge_w, name="band", sides="lr", **kw)


def tabard(pc, c, top, bottom, w0, w1, point, lift, mat, uv, x0=0.0, edge="cord", edge_w=0.006, nu=9, x1=None, **kw):
    """a hanging strip from height top to its tip at bottom, w0 wide at the top and w1 at the bottom, its end pointed over the last point metres; x0, x1: its middle at top and bottom"""
    nv = max(6, int((top - bottom) / (0.030 if FAST else 0.016))); t = np.linspace(0, 1, nv)[:, None]; a = np.linspace(-1, 1, nu)[None]; zb = bottom + point * np.abs(a); Z = zb + (top - zb) * t; k = (Z - bottom) / (top - bottom); xm = x0 if x1 is None else x1 + (x0 - x1) * k
    return lay(pc, c, xm + a * (w1 + (w0 - w1) * k) / 2, Z, lift, mat, uv, edge=edge, edge_w=edge_w, name="tabard", sides="lrb", **kw)


def on(c, x, z, lift=0.0, loc=None):
    """point, outward normal and weights on grid c at a picture place"""
    v, u = (loc or picture(c))(np.array([float(x)]), np.array([float(z)])); n = unit(c.at(v, u, outward(c)))[0]; return c.at(v, u)[0] + n * lift, n, c.at(v, u, c.W)[0]


# ================================================================ skirt
def skirt_uv(th, z):
    """the skirt sheet: round the body it repeats twice, its height covers 0.05 .. 1.25 m, so its stains lie at the hem"""
    return np.dstack([np.asarray(th, float) / 180.0, (np.asarray(z, float) - 0.05) / 1.2])


class Skirt:
    """widths: [(z, half width)] measured in the picture, folds included. depth: [(z, front, back)] metres from the body's axis; hem: lowest height used; top: where it starts under the belt"""

    def __init__(s, store, widths, depth, hem, top=1.165, folds=12, amp=1.0, seed=0.0):
        z, w = np.array(sorted(widths)).T; dz, df, db = np.array(sorted(depth)).T; s.hw, s.hem, s.top, s.store = lin(z, w), hem, top, store; s.folds, s.seed, s.over = folds, seed, 0.0
        s.amp = lambda q: amp * np.interp(q, [0.15, 0.40, 0.70, 0.90, 1.02, 1.10, 1.17], [0.020, 0.017, 0.012, 0.007, 0.0035, 0.0018, 0.0008])
        zs, ths = np.arange(max(0.10, hem - 0.04), 1.221, 0.02), np.arange(-180, 180, 3.0); B0 = slim_table(zs, ths, lin([0.1, 0.9, 1.05, 1.18], [0.016, 0.015, 0.013, 0.010]), lambda q: 0.0); a = np.radians(ths)
        rx = (s.hw(zs) - 0.5 * s.amp(zs))[:, None]; ry = np.where(np.cos(a) > 0, np.interp(zs, dz, df)[:, None], np.interp(zs, dz, db)[:, None]); p = 2.3; E = (np.abs(np.sin(a) / rx) ** p + np.abs(np.cos(a) / ry) ** p) ** (-1 / p)
        s.R0 = ring_interp(gaussian_filter1d(np.maximum(B0, E), 1.0, axis=1, mode="wrap"), zs, ths); s._w = None

    def r(s, th, z, lay=0.0):
        a = np.radians(np.asarray(th, float)); f = 0.75 * pipe(s.folds * a + 0.8 * np.sin(3 * a + 2.0 * z + s.seed) + 0.5 * np.sin(5 * a - 2.2 * z + 1), 0.08) + 0.30 * np.sin(5 * a + 1.1 + s.seed + np.sin(2 * z)); return s.R0(th, z) + lay + s.amp(z) * f

    def w0(s, th, z):
        th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); k = np.sin(np.pi / 2 * np.clip(s.R0(th, z) * np.sin(np.radians(th)) / 0.10, -1, 1))[..., None]; return skirtW(th, z, 1) * (1 + k) / 2 + skirtW(th, z, -1) * (1 - k) / 2

    def w(s, th, z):
        if s._w is None:
            s._w = drape_weights(s.R0, s.w0, s.hem, 1.168, lin([0.14, 0.6, 0.95, 1.08], [1.45, 1.35, 1.12, 1.0]), clips={"Run_03": 2.0, "Running": 2.0, "Walking": 5.0} if FAST else {"Run_03": 1.0, "Running": 1.0, "Walking": 2.0}, nv=26 if FAST else 34, nu=60 if FAST else 72, store=s.store + ("_fast.npz" if FAST else ".npz"))
        th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); return s._w(th, z)

    def th_of(s, x, z, back=False):
        """angle at which the skirt stands at picture place x"""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); t = np.degrees(np.arcsin(np.clip(x / 0.2, -0.95, 0.95)))
        for _ in range(8):
            r = s.R0(180 - t if back else t, z); t = 0.5 * t + 0.5 * np.degrees(np.arcsin(np.clip(x / r, -0.97, 0.97)))
        return 180 - t if back else t

    def grid(s, name, th0=-180.0, th1=180.0, zb=None, zt=None, lay=0.0, mat="skirt", nv=46, nu=190, uv=None):
        """closed if th1 - th0 is 360. th0, th1: angles, or functions of the height (slanting edges); zb, zt: heights, numbers or functions of the angle; lay: metres outside, a number or function of the share 0..1 across"""
        if FAST:
            nv, nu = nv * 2 // 3, nu * 2 // 3
        zb = s.hem if zb is None else zb; zt = s.top if zt is None else zt; f0, f1 = (h if callable(h) else con(h) for h in (th0, th1)); zm = float(np.min(zb(np.linspace(-180, 180, 73)) if callable(zb) else zb)); g0, g1 = float(f0(zm)), float(f1(zm)); wrap = g1 - g0 > 359.9
        nu = max(6, int(nu * (g1 - g0) / 360)); q = np.arange(nu) / (nu if wrap else nu - 1); t = g0 + (g1 - g0) * q; V, Q = np.meshgrid(np.linspace(0, 1, nv), q, indexing="ij"); g = lambda f: np.broadcast_to(np.asarray(f(t) if callable(f) else f, float), (nu,)); Z = g(zb)[None] + (g(zt) - g(zb))[None] * V; T = f0(Z) + (f1(Z) - f0(Z)) * Q
        P = pol(T, Z, s.r(T, Z, lay(Q) if callable(lay) else lay)); Tu, Zu = (np.hstack([T, T[:, :1] + 360]), np.hstack([Z, Z[:, :1]])) if wrap else (T, Z)
        U = skirt_uv(Tu, Zu) if mat == "skirt" or uv == "skirt" else np.dstack([np.radians(Tu) * 0.25 * tile(mat), Zu * tile(mat)]); c = Cloth(name, P, U, mat, s.w(T, Z), wrap=wrap, margin=0.010, weight_fix=0.25, pin_curve=sstep(1.13, 0.98, Z[:, nu // 2])); c.max_off, c.sigma = 0.012, 5.0; c.th = T; return c

    def side(s, back=False, z0=None, z1=1.165, lay=0.0):
        """the front (or back) half as a grid to put things on at picture places"""
        k = (back, z0, z1, lay)
        if k not in s.__dict__.setdefault("_side", {}):
            s._side[k] = s.grid("side", 91.0 if back else -89.0, 269.0 if back else 89.0, max(s.hem, 0.12) if z0 is None else z0, z1, lay, "robe")
        return s._side[k]

    def put(s, x, z, lift=0.0, back=False):
        """point, outward and weights at a picture place"""
        return on(s.side(back), x, z, lift + s.over * float(sstep(1.16, 1.08, z)))


# ================================================================ clothes on the body
_bz = np.arange(0.12, 1.60, 0.02)
BW = lin(_bz, np.array([np.abs(body.V[(body.arm_w < 0.02) & (np.abs(body.V[:, 2] - z) < 0.012), 0]).max() for z in _bz]))      # his own half width


def trunk(pc, mat, widths, z0=1.09, x1=0.33, lift=0.0075, neck=1.555, wedge=None, puff_=0.004, uv="tile", blouse=0.0, zc=1.13):
    """robe or tunic from the waist to the upper arms: a smooth shell without the muscles that has the measured half widths (z, half width) under the arms; blouse: metres it hangs over the belt at height zc"""
    z, w = np.array(sorted(widths)).T; hw = lin(z, w)

    def extra(V, N):
        z = V[:, 2]; th = np.degrees(np.arctan2(V[:, 0], -(V[:, 1] - cy(z)))); r = np.hypot(V[:, 0], V[:, 1] - cy(z)); need = np.maximum(hw(z) - TR(90.0, z) - lift - 0.002, 0); s2 = np.sin(np.radians(th)) ** 2
        f = 0.5 + 0.5 * np.sin(14 * np.radians(th) + 3 * np.sin(5 * z) + 2 * np.sin(3 * np.radians(th))); t = TR(th, z) + need * (0.45 + 0.55 * s2) + puff_ * f * sstep(1.46, 1.25, z) + blouse * np.exp(-((z - zc - 0.035) / np.where(z > zc + 0.035, 0.035, 0.013)) ** 2) * (0.6 + 0.4 * f)
        k = sstep(1.50, 1.44, z) * np.where(z > 1.36, sstep(0.215, 0.180, np.abs(V[:, 0])), 1.0); n = np.abs(N[:, 0] * np.sin(np.radians(th)) - N[:, 1] * np.cos(np.radians(th))); return k * np.clip((t - r) / np.maximum(n, 0.55), 0, 0.075)
    return skin_layer(pc, mat, lambda V: (V[:, 2] > z0 - 0.05) & (V[:, 2] < 1.66) & (np.abs(V[:, 0]) < x1 + 0.05), lift=lift, smooth=8, extra=extra, wedge=wedge, fine=not FAST, uv=torso_uv, period=1.0, tag="trunk",
                      cuts=[((0, 0, z0), (0, 0, -1)), ((0, 0.03, neck + 0.02), (0, -0.30, 1)), ((x1, 0, 0), (1, 0, 0)), ((-x1, 0, 0), (-1, 0, 0))])


def front_grid(widths, z0=1.09, z1=1.56, lift=0.012, th=(-86, 86), mat="robe", blouse=0.0, zc=1.13):
    """the grid that strips and signs lie on: the trunk's own surface a few mm out. For the back th = (94, 266)"""
    z, w = np.array(sorted(widths)).T; hw = lin(z, w); o = lambda T, Z: lift + np.maximum(hw(Z) - TR(90.0, Z) - 0.0095, 0) * (0.45 + 0.55 * np.sin(np.radians(T)) ** 2) + 0.004 * sstep(1.46, 1.25, Z) + blouse * np.exp(-((Z - zc - 0.035) / np.where(Z > zc + 0.035, 0.035, 0.013)) ** 2)
    c = torso_grid("front", TR, con(z0), con(z1), o, mat, th[0], th[1], nv=60, nu=120); c.W = drop_arms(c.W); return c


def sleeve(pc, sg, x0, x1, r0, r1, mat, droop=0.4, wrinkle=0.004, trim=None, nv=26, nu=64, uv=None):
    """wide sleeve: a tube from x0 (inside the armhole) to its open end x1, r = metres off the arm; droop: how much more it stands off below than above"""
    f = lambda V, PH: (r0 + (r1 - r0) * V ** 0.9) * (1 + droop * -np.cos(np.radians(PH)) * V) * (1 - 0.45 * sstep(0.35, 0.0, V) * (np.cos(np.radians(PH)) < -0.2)) + wrinkle * np.sin(3 * np.radians(PH) + 9 * V) * V
    c = limb_grid("sleeve", "arm", sg, x0, x1, f, mat, nv, nu, margin=0.006); c.on_layers, c.is_layer, c.hidden = 0.004, True, True

    def tr(p, c=c):
        plate(p, c, 0.0032)
        if trim:
            trim(p, c)
    CLOTHS.append((pc, c, tr)); return c


def under_sleeves(pc, mat, x0, x1, lift=0.0070, loose=0.008, tag="under_sleeve", creases=70):
    e = lambda V, N: (loose * (0.55 + 0.45 * np.sin(creases * np.abs(V[:, 0]) + 2.0 * np.sin(np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.49)) + 1.2 * np.sin(2 * np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.49)))) * sstep(x0, x0 + 0.05, np.abs(V[:, 0])) * sstep(x1, x1 - 0.03, np.abs(V[:, 0])))
    for g in (1, -1):
        skin_layer(pc, mat, lambda V, g=g: (g * V[:, 0] > x0 - 0.03) & (g * V[:, 0] < x1 + 0.03) & (V[:, 2] > 1.30), lift=lift, smooth=5, extra=e, fine=not FAST, uv=arm_uv, period=0.28, tag=tag, cuts=[((g * x0, 0, 0), (-g, 0, 0)), ((g * x1, 0, 0), (g, 0, 0))])


def trousers(pc, mat, z0, table, z1=1.125, lift=0.007, folds=0.8, knee=0.46, ankle=None):
    """table: [(z, metres off the skin)]. Creases gather round height knee, and at ankle if given"""
    z_, e_ = np.array(sorted(table)).T; ex = run_extra(lift)

    def loose(V, N):
        z = V[:, 2]; a = np.arctan2(V[:, 1], np.abs(V[:, 0]) - 0.125); e = np.interp(z, z_, e_); f = (1.5 * pipe(z * 105 + 2.4 * np.sin(2 * a) + 1.6 * np.sin(a) + np.sin(5 * a + 9 * z), 0.12) - 0.2) * (np.exp(-((z - knee) / 0.12) ** 2) + (0 if ankle is None else np.exp(-((z - ankle) / 0.05) ** 2))) + 0.35 * np.sin(6 * a + 7 * z)
        inner = np.clip(-N[:, 0] * np.sign(V[:, 0]), 0, 1); e = e * (1 + 0.55 * folds * f) * (1 - 0.65 * inner * sstep(0.42, 0.75, z)); room = (np.abs(V[:, 0]) - 0.004) / np.maximum(inner, 0.25) - lift; return ex(V, N) + np.where(inner > 0.25, np.minimum(e, np.maximum(room, 0)), e)
    return skin_layer(pc, mat, lambda V: (V[:, 2] > z0 - 0.06) & (V[:, 2] < z1 + 0.04) & (body.arm_w < 0.02), lift=lift, smooth=5, extra=loose, fine=not FAST, uv=leg_uv, period=0.55, tag="trousers", cuts=[((0, 0, z1), (0, 0, 1)), ((0, 0, z0), (0, 0, -1))])


def glove(pc, sg, mat, x0=0.70, x1=None, lift=0.0030):
    """glove or fingerless mitten (x1 = where the fingers come out; thumb with it), no weights of its own: it moves as the skin"""
    cuts = [((sg * x0, 0, 0), (-sg, 0, 0))] + ([((sg * x1, 0, 0), (sg, 0, 0))] if x1 else [])
    return skin_layer(pc, mat, lambda V: (V[:, 0] * sg > x0 - 0.03) & (V[:, 0] * sg < (x1 or 2) + 0.03), cuts=cuts, lift=lift, smooth=2, extra=lambda V, N: 0.0012 * np.sin(160 * np.abs(V[:, 0]) + 3 * V[:, 1]) + 0.0012, fine=not FAST, tag="glove")


def collar(pc, mat, z0=1.560, z1=1.628, gap=14.0, lift=0.010, flare=0.008, edge="cord", dip=0.040, edge_mat="trim"):
    """standing collar round the neck, slit in front"""
    nv, nu = (8, 60) if FAST else (12, 100); t = np.linspace(gap, 360 - gap, nu); V, T = np.meshgrid(np.linspace(0, 1, nv), t, indexing="ij"); f = np.exp(-(A_(T) / 45.0) ** 2); Z = z0 - 0.025 * f + (z1 - z0 - (dip - 0.025) * f) * V; g = headR if False else None
    c0 = np.array([0, -0.036]); r = np.zeros(T.shape)
    for i in np.ndindex(T.shape):
        d = radial(T[i]); h = body.ray(body.bvh, np.array([0, c0[1], min(Z[i], 1.63)]) + d * 0.16, -d, 0.16); r[i] = 0.07 if h is None else np.hypot(h[0], h[1] - c0[1])
    r = np.minimum(gaussian_filter(r, 1.5, mode="nearest"), 0.092) + lift + flare * V; a = np.radians(T); P = np.stack([r * np.sin(a), c0[1] - r * np.cos(a), Z], -1); w = np.broadcast_to(bone(Neck=0.55, Spine2=0.45), T.shape + (NB,)) * V[..., None] + np.broadcast_to(bone(Neck=0.2, Spine2=0.8), T.shape + (NB,)) * (1 - V[..., None])
    c = Cloth("collar", P, np.dstack([a * 0.09 * tile(mat), Z * tile(mat)]), mat, w); n = c.normals(lambda P: P - np.array([0, c0[1], 1.6])); c.N = n; plate(pc, c, 0.0035, edge, 0.0065); return c


# ================================================================ shoulders and back
def mantle(name, ends, mat, lift=0.018, folds=0, fold=0.006, neck=None, th0=0.0, th1=360.0, over=None, flare=0.10, nu=150, share=0.25):
    """shoulder piece lying over the shoulders and the T-pose arms. ends: ([angles 0 front .. 180 back], [metres along the cloth from the neck]) (the same on both sides). Add it to CLOTHS, or draw it"""
    f = per(*ends); c = short_cape(name, f, th0, th1, lift, over=over, mat=mat, folds=max(folds, 1), fold=fold if folds else 0.0, flare=flare, nu=nu, beside=(share, 0.10, 0.30), **({"neck": neck} if neck is not None else {})); return c


def cords(pc, P, N, W, width=0.004, row="cord", tag="cord"):
    pc.ribbon(np.asarray(P, float), np.asarray(N, float), np.asarray(W, float), width, width * 0.8, row, seg=6, tag=tag)


def lacing(pc, c, x0, z0, x1, z1, n=5, wide=0.022, lift=0.004, width=0.0045, row="cord", loc=None):
    """crossed lacing between two picture places"""
    t = np.linspace(0, 1, n + 1); d = unit(np.array([x1 - x0, z1 - z0])); q = np.array([d[1], -d[0]]); loc = loc or picture(c); p = np.array([x0, z0]) + (np.array([x1 - x0, z1 - z0])[None] * t[:, None])
    for i in range(n):
        for s in (1, -1):
            k = np.linspace(0, 1, 7)[:, None]; m = (p[i] - q * s * wide / 2) * (1 - k) + (p[i + 1] + q * s * wide / 2) * k; v, u = loc(m[:, 0], m[:, 1]); o = unit(c.at(v, u, outward(c))); cords(pc, c.at(v, u) + o * (lift + (0.0015 if s > 0 else 0) + 0.002 * np.sin(np.pi * k)), o, c.at(v, u, c.W), width, row, "lace")


def hood_down(pc, mat, inner, rim=(0.137, 0.105, 0.110), zr=(1.545, 1.600, 1.648, 1.655), bag=(0.030, 0.045, 0.085), zb=(1.520, 1.590, 1.430), bulge=(0.020, 0.035, 0.060), edge="cord", rolls=2.6, edge_w=0.007, w=None, roll=0.0075, back_y=0.105, low=1.565, signs=None):
    """Hood lying open on the shoulders. rim: half width, front and back reach of its opening from the neck; zr: its height in front, at 45 and 90 degrees and behind; bag: how far the cloth ends out from the rim (front, side, back);
    zb: height of that lower end (front, side, back); bulge: how far the cloth stands out between them; rolls: folds across; back_y: y of the lower end behind"""
    nv, nu = (30, 84) if FAST else (52, 150); t = np.arange(nu) / nu * 360; a = np.radians(t); q = A_(t); s, k = np.sin(a), np.cos(a); y0 = -0.035
    zrim = per([0, 18, 45, 90, 135, 180], [zr[0], zr[0] + 0.014, zr[1], zr[2], (zr[2] + zr[3]) / 2, zr[3]])(t); R = np.stack([rim[0] * s, y0 - np.where(k > 0, rim[1], rim[2]) * k, zrim], 1); m3 = lambda v: per([0, 45, 90, 180], [v[0], (v[0] + v[1]) / 2, v[1], v[2]])(t)
    d = np.stack([s, -k, 0 * s], 1); E = R + d * m3(bag)[:, None]; E[:, 2] = per([0, 50, 90, 122, 150, 180], [zb[0], (zb[0] + zb[1]) / 2 + 0.01, zb[1], zb[1] - 0.45 * (zb[1] - zb[2]), zb[1] - 0.88 * (zb[1] - zb[2]), zb[2]])(t); bk = sstep(0.0, -1.0, k); E[:, 1] = E[:, 1] * (1 - bk) + back_y * bk
    C = 0.5 * (R + E) + d * (1.0 * m3(bulge) + 0.5 * m3(bag))[:, None]; C[:, 2] = np.maximum(R[:, 2], E[:, 2]) - 0.10 * (R[:, 2] - E[:, 2]); u = np.linspace(0, 1, nv)[:, None, None]; P = R * (1 - u) ** 2 + 2 * C * u * (1 - u) + E * u ** 2
    c = Cloth("hood", P, None, mat, None, wrap=True); n = c.normals(lambda P: P - np.array([0, y0, 1.50])); g = np.sin(np.pi * u[..., 0]) ** 0.7; amp = roll * (0.55 + 1.05 * bk)[None] * g; P = P + n * (amp * (np.sin(2 * np.pi * (rolls * u[..., 0] ** 0.9 + 0.18 * np.sin(2 * a) + 0.10 * np.sin(3 * a + 1))) + 0.35 * np.sin(9 * a + 5 * u[..., 0])))[..., None]
    dd, nn, _q = B.signed(body.bvh, P.reshape(-1, 3)); P = (P.reshape(-1, 3) + nn * np.clip(0.0215 - dd, 0, 0.05)[:, None]).reshape(P.shape); w = bone(Spine2=0.80, Neck=0.20) if w is None else w; W = np.broadcast_to(w, (nv, nu, NB)).copy()
    L = np.concatenate([np.zeros((1, nu)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)]); au = np.append(t, 360) / 360 * max(1, round(0.9 * tile(mat))); c = Cloth("hood", P, np.dstack([np.broadcast_to(au, (nv, nu + 1)), np.hstack([L, L[:, :1]]) * tile(mat)]), mat, W, wrap=True); c.N = c.normals(lambda P: P - np.array([0, y0, 1.50])); pc.cloth(c)
    v = np.linspace(0, 1, 9)[:, None, None]; r1 = 0.080; I1 = np.stack([r1 * s, y0 - (0.078) * k, np.full(nu, low) - 0.035 * np.exp(-(q / 30) ** 2)], 1); m = 0.5 * (R + I1) + d * 0.022 - UP * 0.018; J = (R - d * 0.004) * (1 - v) ** 2 + 2 * m * v * (1 - v) + I1 * v ** 2; dd, nn, _q = B.signed(body.bvh, J.reshape(-1, 3)); J = (J.reshape(-1, 3) + nn * np.clip(0.010 - dd, 0, 0.05)[:, None]).reshape(J.shape)
    pc.cloth(Cloth("hood_in", J, np.dstack([np.broadcast_to(au, (9, nu + 1)), np.broadcast_to(v[:, 0], (9, nu + 1)) * 0.12 * tile(inner)]), inner, np.broadcast_to(w, (9, nu, NB)).copy(), wrap=True))
    e = np.stack([P[-1], P[-1] - UP * 0.014 - d * 0.012, P[-1] - d * 0.030 - UP * 0.004]); pc.cloth(Cloth("hood_low", e, np.dstack([np.broadcast_to(au, (3, nu + 1)), np.broadcast_to(np.arange(3)[:, None] * 0.02, (3, nu + 1))]), mat, np.broadcast_to(w, (3, nu, NB)).copy(), wrap=True))
    if edge:
        i = max(1, nv // 16); pc.ribbon(P[0] + UP * 0.001, unit(d * 0.6 + UP), w, 0.012, 0.009, "cord" if edge == "cord" else edge, mat="trim", closed=True, tag="hood_rim"); pc.ribbon(P[i] + c.N[i] * 0.0012, c.N[i], w, edge_w, 0.0030, edge, closed=True, tag="hood_hem")
    if signs:                                                      # embroidered strip along the opening: (row, sheet, width)
        row, sheet, wd = signs; v0, v1, ar = ROW[row]; S_ = np.concatenate([np.zeros((1, nu)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)]); i = np.arange(nv, dtype=float); fv = np.array([[np.interp(x, S_[:, j], i) for j in range(nu)] for x in np.linspace(0.006, 0.006 + wd, 6)]); fu = np.broadcast_to(np.arange(nu, dtype=float)[None], fv.shape); G = c.at(fv, fu) + c.at(fv, fu, c.N) * 0.0026; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([G[3], G[3, :1]]), axis=0), axis=1))]); reps = max(1, round(L[-1] * ar / wd)); pc.cloth(Cloth("hood_signs", G, np.dstack([np.broadcast_to(-L / L[-1] * reps, (6, nu + 1)), np.broadcast_to(np.linspace(v1, v0, 6)[:, None], (6, nu + 1))]), sheet, np.broadcast_to(w, (6, nu, NB)).copy(), wrap=True))
    c.d = d; return c


def back_cape(name, S, widths, hem, mat="cape", top=1.555, lift=0.030, folds=9, fold=0.012, wrap_=0.050, nv=70, nu=120, side=1.0, x0=None, uv=None, depth=0.0, tuck=1.38):
    """Long cape hanging down the back. widths: [(z, half width)] of the picture; hem: height of its lower edge as a function of the share q (-1 her right .. 1 left); it lies lift metres outside the back and the skirt S and falls
    straight from whatever sticks out furthest. x0: (left share, right share) for a cape over a part of the back only; above the height tuck it lies close to the back, under a mantle"""
    if FAST:
        nv, nu = nv * 2 // 3, nu * 2 // 3
    z_, w_ = np.array(sorted(widths)).T; hw = lin(z_, w_); a, b = x0 or (-1.0, 1.0); q = np.linspace(a, b, nu); zb = hem(q); V, Q = np.meshgrid(np.linspace(0, 1, nv), q, indexing="ij"); Z = zb[None] + (top - 0.030 * np.abs(q)[None] ** 1.5 - zb[None]) * V; X = Q * hw(Z)
    zz = np.arange(top + 0.02, max(0.05, float(np.min(zb)) - 0.02), -0.01); Y = np.zeros((len(zz), nu))
    for i, z in enumerate(zz):                                     # the surface under it at this height, seen from behind
        T = np.arange(92.0, 269.0, 3.0); r = np.maximum(TR(T, min(z, 1.575)), 0) + 0.012 if z > 1.10 else None; s = S.r(T, max(z, S.hem)) if (S is not None and z < 1.16) else None; r = s if r is None else (r if s is None else np.maximum(r, s)); r = hipR(T, max(z, 0.75)) + 0.012 if r is None else r
        p = pol(T, np.full(len(T), z), r); o = np.argsort(p[:, 0]); x = np.minimum(np.abs(q) * float(hw(z)), 0.92 * np.abs(p[:, 0]).max()) * np.sign(q); Y[i] = np.interp(x, p[o, 0], p[o, 1])
    Y = gaussian_filter(np.maximum.accumulate(Y, 0), (2.0, 1.2), mode="nearest"); Y = np.maximum(Y, 0.062 * sstep(1.0, 0.5, np.abs(q))[None]); yy = np.array([np.interp(-Z[:, j], -zz, Y[:, j]) for j in range(nu)]).T; g = sstep(1.50, 0.70, Z); y1 = yy + 0.006 + (lift - 0.006) * sstep(tuck + 0.09, tuck - 0.02, Z) + depth * g - wrap_ * sstep(0.72, 1.0, np.abs(Q)) * sstep(1.42, 1.20, Z)
    y1 = np.maximum(y1, 0.068 * sstep(1.38, 1.44, Z) * (np.abs(X) > 0.12)); f = pipe(folds * np.pi * Q + 0.6 * np.sin(3 * Q + 2 * Z), 0.08); P = np.stack([X, y1 + fold * g * (0.6 + f), Z], -1); th = angle_of(P); up = drop_arms(body.weights((P * [0.8, 1, 1]).reshape(-1, 3)).reshape(nv, nu, NB))
    lo = S.w(th, np.clip(Z, S.hem, 1.168)) if S is not None else skirtW(th, np.maximum(Z, 0.1), 0); k = sstep(1.14, 1.00, Z)[..., None]; W = smooth_grid(up * (1 - k) + lo * k, 6); U = np.dstack([X, Z]) * tile(mat) if uv is None else (np.dstack([(X - uv[0]) / (uv[1] - uv[0]), (Z - uv[2]) / (uv[3] - uv[2])]) if uv != "skirt" else skirt_uv(X / 0.8 * 180, Z))
    c = Cloth(name, P, U, mat, W, margin=0.012, weight_fix=0.0, pin_curve=sstep(1.45, 1.35, Z[:, nu // 2])); c.max_off, c.sigma = 0.02, 8.0; return c


# ================================================================ boots
def tall_boot(pc, sg, ztop, mat="leather", sole="leather2", crease=0.0045, lift=0.0085, cuff=None, cuff_mat="leather", off_=None):
    """boot up to ztop with creases over the ankle. cuff: (z low, z high, metres off low, metres off high)"""
    e = off_ or (lambda z: 0.0); f = lambda V, N: np.vectorize(e)(V[:, 2]) + crease * (0.22 * sstep(0.09, 0.14, V[:, 2]) * sstep(ztop, ztop - 0.08, V[:, 2]) + 0.85 * np.exp(-((V[:, 2] - 0.155) / 0.045) ** 2)) * (0.8 + np.sin(V[:, 2] * 88 + 2.0 * np.sin(2 * np.arctan2(V[:, 1], V[:, 0] - sg * 0.15))) + 0.5 * np.sin(V[:, 2] * 47 + 3 * np.arctan2(V[:, 1], V[:, 0] - sg * 0.15)))
    boot(pc, sg, ztop, mat, sole, lift=lift, close=0.020, extra=f)
    m = body.mask([SIDE[sg] + b for b in ("Foot", "ToeBase")]) > 0.5; v = body.V[m & (body.V[:, 2] < 0.03)]; y1 = v[:, 1].max(); h = v[v[:, 1] > y1 - 0.075]; x0, x1 = h[:, 0].min() - 0.004, h[:, 0].max() + 0.004; a = np.linspace(0, 2 * np.pi, 24, endpoint=False); sq = lambda x: np.sign(x) * np.abs(x) ** 0.6; ring = np.stack([(x0 + x1) / 2 + (x1 - x0) / 2 * sq(np.cos(a)), y1 - 0.030 + 0.040 * sq(np.sin(a)), 0 * a], 1); w = bone(**{SIDE[sg] + "Foot": 1.0})
    if cuff:
        c = limb_grid("cuff", "leg", sg, cuff[0], cuff[1], lambda V, PH: cuff[2] + (cuff[3] - cuff[2]) * V, cuff_mat, 12, 64); c.hidden = True; CLOTHS.append((pc, c, lambda p, c=c: plate(p, c, 0.0045, "strap", 0.0060))); return c


def leg_strap(pc, sg, z0, z1, off_, width=0.018, u0=0.0, span=1.0, at=None, thick=0.0035, z2=None):
    """strap round a shin from height z0 to z1 (slanting), u 0 = front, 0.25 = outside; at: place of the buckle 0..1"""
    c = limb_grid("wrap", "leg", sg, min(z0, z1) - 0.02, max(z0, z1) + 0.02, off_, "leather", nv=10, nu=64); n = outward(c); m = 50; k = np.linspace(0, 1, m); z = z0 + (z1 - z0) * (k if z2 is None else 0.5 - 0.5 * np.cos(2 * np.pi * k)); fv = (z - c.P[0, 0, 2]) / (c.P[-1, 0, 2] - c.P[0, 0, 2]) * (len(c.P) - 1); fu = (u0 + span * k) * c.P.shape[1]
    strap(pc, c.at(fv, fu), unit(c.at(fv, fu, n)), c.at(fv, fu, c.W), width, thick, at)


# ================================================================ small things
GEM = {n: (i % 4, i // 4) for i, n in enumerate(("green", "red", "orange", "purple", "blue", "yellow", "crystal", "cork", "paper", "herb", "bone", "clear", "brass", "steel", "leather", "dark"))}


def turned(pc, p, axis, prof, W, cell, seg=16, out=None, squash=1.0, tag="turned"):
    """body of revolution coloured by a cell of the "gems" sheet, dark at its start and light at its end. prof: [(distance along axis, radius)]"""
    o = unit(axis); n = np.array([0, -1.0, 0]) if out is None else np.asarray(out, float); n = n - (n @ o) * o; n = unit(n) if np.linalg.norm(n) > 1e-6 else unit(np.cross(o, [0.3, 0.8, 0.5])); s = np.cross(o, n); f = np.asarray(prof, float); a = np.arange(seg) / seg * 2 * np.pi
    P = np.asarray(p, float) + o * f[:, :1, None] + ((s * np.cos(a)[:, None] + n * (np.sin(a) * squash)[:, None])[None] * f[:, 1:2, None]); i, j = GEM[cell]; h = (f[:, 0] - f[:, 0].min()) / max(np.ptp(f[:, 0]), 1e-6); U = np.dstack([np.broadcast_to((i + 0.06 + 0.88 * np.arange(seg + 1) / seg) / 4, (len(f), seg + 1)), np.broadcast_to(((j + 0.06 + 0.88 * h) / 4)[:, None], (len(f), seg + 1))])
    c = Cloth(tag, P, U, "gems", np.broadcast_to(W, (len(f), seg, NB)).copy(), wrap=True); q = c.normals(); flip = (q * (P - P.mean(1, keepdims=True))).sum() < 0; pc.cloth(c, flip=flip)


def crystal(pc, p, w, length=0.055, r=0.009, cap="trim", out=None):
    """clear pointed crystal hanging from p in a metal cap"""
    pc.torus(p, [1.0, 0, 0], 0.0045, 0.0013, w, seg=10, ring=4); q = np.asarray(p) + DOWN * 0.005; pc.bead(q + DOWN * 0.006, DOWN, r * 1.15, 0.009, w, "plain", seg=8); turned(pc, q + DOWN * 0.010, DOWN, [(0, r * 0.9), (length * 0.70, r), (length, 0.0006)], w, "crystal", 6)


def flask(pc, p, out, w, h=0.085, r=0.030, cell="green", cage=False, cord=0.0, tilt=None):
    """round bottle on a cord from p: coloured below, clear neck, cork; cage: brass wires round it"""
    up = UP if tilt is None else unit(tilt); o = unit(np.array([out[0], out[1], 0.0])); c = np.asarray(p, float) + o * r * 0.9
    if cord:
        pc.ribbon(np.array([np.asarray(p), np.asarray(p) + (c + DOWN * cord - np.asarray(p)) * 0.6, c + DOWN * cord]), o, w, 0.0055, 0.004, "strap", tag="cord"); c = c + DOWN * cord
    nk = h - 2 * r; q = smooth_prof([(0, 0.003), (0.10 * r, 0.55 * r), (0.45 * r, 0.90 * r), (r, r), (1.55 * r, 0.82 * r), (1.90 * r, 0.42 * r), (2 * r + nk * 0.4, 0.30 * r), (2 * r + nk, 0.33 * r)], 16); b = c - up * (h + 0.012); turned(pc, b, up, q, w, cell); turned(pc, c - up * 0.014, up, [(0, 0.27 * r), (0.016, 0.33 * r), (0.018, 0.0005)], w, "cork", 10)
    m = b + up * r
    if cage:
        for k in range(4):
            e = np.array([np.cos(k * np.pi / 4), np.sin(k * np.pi / 4), 0]); t = np.linspace(0, 2 * np.pi, 22, endpoint=False); pc.ribbon(m + (e * np.cos(t)[:, None] + UP * np.sin(t)[:, None]) * r * 1.05, e * np.cos(t)[:, None] + UP * np.sin(t)[:, None], w, 0.0032, 0.0032, "plain", seg=5, closed=True, tag="cage")
        pc.torus(m, UP, r * 1.06, 0.0018, w, seg=20, ring=5); pc.torus(m + UP * r * 0.98, UP, r * 0.42, 0.0022, w, seg=16, ring=5)
    return m


def vial(pc, p, axis, out, w, h=0.070, r=0.011, cell="green", loop=True):
    """straight vial with a cork, its middle at p, held by a leather loop"""
    a = unit(axis); b = np.asarray(p, float) - a * h / 2; turned(pc, b, a, [(0, 0.0005), (0.002, r * 0.8), (h * 0.10, r), (h * 0.72, r), (h * 0.80, r * 0.62), (h * 0.86, r * 0.60), (h * 0.88, r * 0.75)], w, cell, 12, out); turned(pc, b + a * h * 0.86, a, [(0, r * 0.55), (h * 0.14, r * 0.62), (h * 0.145, 0.0005)], w, "cork", 10, out)
    if loop:
        n = unit(np.asarray(out) - (np.asarray(out) @ a) * a); s = np.cross(a, n); t = np.arange(16) / 16 * 2 * np.pi; d = n * np.cos(t)[:, None] + s * np.sin(t)[:, None]; pc.ribbon(np.asarray(p) + a * h * 0.02 + d * (r * 1.06), d, w, h * 0.26, 0.0028, "strap", closed=True, flat=True, tag="loop")


def disc(pc, c, x, z, r, lift, cell="medal", thick=0.005, w=None, up=UP, loc=None):
    """round metal disc on a grid at a picture place"""
    p, n, ww = on(c, x, z, lift, loc); w = ww if w is None else w; pc.disc(p, n, up, r, w, cell, thick=thick, seg=24 if FAST else 32); u = unit(np.asarray(up) - (np.asarray(up) @ n) * n); s = np.cross(u, n); a = np.arange(32) / 32 * 2 * np.pi; d = u * np.cos(a)[:, None] + s * np.sin(a)[:, None]; pc.ribbon(p + d * r * 0.97 + n * thick * 0.6, n, w, r * 0.16, thick * 0.9, "plain", closed=True, tag="disc_rim"); return p, n, w


def drop_chain(pc, p, o, w, length, R=0.0065, r=0.0017, end=None, clear=0.0):
    """chain hanging straight down from p; returns its lower end"""
    q = np.array([np.asarray(p) + DOWN * length * t for t in np.linspace(0, 1, 8)]); pc.chain(q, np.broadcast_to(o, (8, 3)), np.broadcast_to(w, (8, NB)), R, r); return q[-1]


SKIN_OPEN = 0.842       # x where the fingers leave a fingerless glove


def around(S, lift=0.012, z=1.05):
    """the surface belts lie on: the skirt below, the trunk above"""
    return lambda t, q: np.maximum(S.r(t, q) + S.over * sstep(1.16, 1.08, q), TR(t, np.maximum(q, z)) + lift)


def girdle(pc, R, z, off, width, thick, row="braid", mat="trim", th=(-180, 180), n=None, flat=False):
    """band or rope lying round the hips on R, z a height or function(angle); th: only a part of the way round"""
    f = z if callable(z) else con(z); w = th[1] - th[0] > 359; n = n or (90 if FAST else 150); T = th[0] + (th[1] - th[0]) * np.arange(n) / (n if w else n - 1); Z = f(T); r = np.maximum(np.maximum(R(T, Z - 0.4 * width), R(T, Z)), R(T, Z + 0.4 * width)); r = gaussian_filter1d(r, 1.5, mode="wrap" if w else "nearest") + off
    P = pol(T, Z, r); pc.ribbon(P, radial(T), hipW(T, np.clip(Z, 0.95, 1.24)), width, thick, row, mat, closed=w, flat=flat, tag="girdle"); return P


def sash(pc, R, z0, z1, mat, off=0.008, folds=3, amp=0.0035, tilt=0.010):
    """wound cloth round the waist with folds running along it"""
    nv, nu = (18, 90) if FAST else (30, 160); T = np.arange(nu) / nu * 360 - 180; V, Tt = np.meshgrid(np.linspace(0, 1, nv), T, indexing="ij"); Z = z0 + (z1 - z0) * V + tilt * np.sin(np.radians(Tt)) * (V - 0.5); r = gaussian_filter(np.maximum(R(Tt, Z), gaussian_filter(R(Tt, Z), 2, mode=("nearest", "wrap"))), 1.0, mode=("nearest", "wrap")) + off + amp * np.sin(2 * np.pi * (folds * V + 0.35 * np.sin(np.radians(Tt)) + 0.2 * np.sin(np.radians(2 * Tt + 40)))) - 0.006 * (np.abs(2 * V - 1) ** 6)
    Tu = np.hstack([Tt, Tt[:, :1] + 360]); c = Cloth("sash", pol(Tt, Z, r), np.dstack([np.radians(Tu) * 0.16 * tile(mat), np.hstack([Z, Z[:, :1]]) * tile(mat)]), mat, hipW(Tt, np.clip(Z, 0.95, 1.24)), wrap=True); pc.cloth(c); return c


def hang(pc, S, x, z0, z1, back=False, width=0.016, lift=0.016, row="strap", thick=0.0036, rivet=True, x1=None):
    """strap from the belt down to z1; returns (lower end, outward, weights)"""
    z = np.linspace(z0, z1, 9); q = [S.put(x + ((x1 if x1 is not None else x) - x) * k, min(a, 1.14), lift, back) for k, a in zip(np.linspace(0, 1, 9), z)]; P = np.array([[p[0], p[1], a] for (p, _, _), a in zip(q, z)]); P[:, 1] = gaussian_filter1d(P[:, 1], 1.0, mode="nearest"); N, W = np.array([a[1] for a in q]), q[4][2]; pc.ribbon(P, N, W, width, thick, row, flat=row == "strap", tag="hang")
    if rivet:
        rivets(pc, P[[1]] + N[[1]] * thick, N[[1]], [W], 0.0036)
    return P[-1], N[-1], W


def tooled(pc, c, curves, width=0.0032, row="cord", height=0.0030, mat="trim", n=30, lift=0.0036):
    """raised lines on a plate; each curve is a list of places (across 0..1, up 0..1), smoothed"""
    a, b = c.P.shape[:2]; N = getattr(c, "N", None); N = outward(c) if N is None else N
    for q in curves:
        q = np.array(q, float); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); s = np.linspace(0, L[-1], n); x, y = (gaussian_filter1d(np.interp(s, L, q[:, k]), n / 14, mode="nearest") for k in (0, 1)); v, u = y * (a - 1), x * (b - 1); o = unit(c.at(v, u, N)); pc.ribbon(c.at(v, u) + o * lift, o, c.at(v, u, c.W), width, height, row, mat, seg=6, tag="tooled")


SWIRL = [[(.14, .06), (.12, .5), (.16, .86), (.5, 1.0)], [(.86, .06), (.88, .5), (.84, .86), (.5, 1.0)], [(.30, .05), (.24, .3), (.42, .5), (.66, .42), (.62, .24), (.44, .26)], [(.72, .10), (.76, .4), (.58, .62), (.34, .66), (.30, .82), (.5, .92)], [(.28, .46), (.24, .64), (.40, .78), (.62, .74), (.70, .58)]]


def bracer(pc, sg, mat, edge="strap", plate_mat="leather", straps=(0.22, 0.75), x=(0.728, 0.560), tip=0.545, lift=0.0115, flare=0.008, curves=SWIRL, row="cord", cross=False, line_mat="trim", rim=0.0065):
    """forearm guard: a leather sleeve with straps buckled on the inside and a stiff tooled plate with a pointed upper end on the outside"""
    W = bone(**{SIDE[sg] + "ForeArm": 1.0}); c = limb_grid("bracer", "arm", sg, x[0], x[1], lambda V, PH: lift + flare * V, mat, 18, 72); c.W = np.broadcast_to(W, c.W.shape).copy(); plate(pc, c, 0.0035, "strap", 0.0060); g = limb_grid("guard", "arm", sg, x[0] + 0.006, tip, lambda V, PH: lift + 0.0035 + flare * V, plate_mat, 24, 72); g.W = np.broadcast_to(W, g.W.shape).copy()
    k = armor_plate(pc, g, lambda q: 0.02 + 0.06 * np.abs(2 * np.asarray(q) - 1), lambda q: 1.0 - 0.17 * np.abs(2 * np.asarray(q) - 1) ** 1.3, lambda t: -0.135 - 0.050 * np.asarray(t), lambda t: 0.135 + 0.050 * np.asarray(t), 0.0030, plate_mat, 0.0040, weights=W, ridge=0.003, rim=rim, edge=edge, nv=25, nu=19, name="guard"); tooled(pc, k, curves, row=row, mat=line_mat, lift=0.0010)
    for v in straps:
        band(pc, c, v, 0.0165, 0.0010, 0.17, 0.66, 0.16, 0.0036)
    if cross:
        n = outward(c); a, b = c.P.shape[:2]
        for u0, u1 in ((.20, .42), (.42, .20)):
            for i in range(2):
                t = np.linspace(0, 1, 9); v = (straps[0] + (straps[1] - straps[0]) * (i + t) / 2) * (a - 1); u = (u0 + (u1 - u0) * t) * b; N = unit(c.at(v, u, n)); strap(pc, c.at(v, u) + N * 0.0015, N, c.at(v, u, c.W), 0.012, 0.003)
    return c


def borders(p, c, hem=None, sides=None, wh=0.042, ws=0.042, inset=0.005, thick=0.0030, rag=0.0, seed=3, corners=False):
    """trim function of a skirt panel: gives it thickness, embroidered strips along its hem and both edges, a frayed hem and drawn corners"""
    plate(p, c, thick)
    if hem:
        hem_band(p, c, "hem", wh, hem, inset=inset)
    for e in ("e0", "e1") if sides else ():
        hem_band(p, c, e, ws, sides, inset=inset * 0.7)
    if rag:
        ragged_hem(p, c, "hem", rag, 0.006, 0.06, seed=seed)
    if corners:
        q = [[(.034, .075), (.034, .20)], [(.034, .075), (.092, .075)], [(.036, .19), (.048, .13), (.090, .080)], [(.040, .085), (.052, .105), (.060, .135), (.050, .150), (.043, .135)], [(.045, .085), (.062, .10), (.078, .10), (.080, .088)]]; q = q + [[(1 - x, y) for x, y in k] for k in q]; tooled(p, c, q, 0.0040, "cord", 0.0022, "trim")


def trail(pc, S, x, z0, z1, lift=0.018, R=0.0062, r=0.0016, x1=None, back=False, chain=True, width=0.005):
    """chain (or cord) hanging along the skirt from (x, z0) to z1; returns (lower end, outward, weights)"""
    n = 12; k = np.linspace(0, 1, n); z = z0 + (z1 - z0) * k; q = [S.put(x + ((x if x1 is None else x1) - x) * a, min(b, 1.13), lift, back) for a, b in zip(k, z)]; P = np.array([[e[0][0], e[0][1], b] for e, b in zip(q, z)]); P[:, 1] = np.minimum.accumulate(gaussian_filter1d(P[:, 1], 1.0, mode="nearest")) if not back else np.maximum.accumulate(gaussian_filter1d(P[:, 1], 1.0, mode="nearest")); N, W = q[-1][1], q[6][2]
    pc.chain(P, np.broadcast_to(N, (n, 3)), np.broadcast_to(W, (n, NB)), R, r) if chain else pc.ribbon(P, N, W, width, width, "cord", tag="cord"); return P[-1], N, W


def vchain(pc, S, a, b, low, lift=0.016, R=0.0052, r=0.0014, sag=0.35, grid=None):
    """thin chain from picture place a over the low point to b, lying on the skirt (or on a grid)"""
    f = (lambda x, z: S.put(x, z, lift)) if grid is None else (lambda x, z: on(grid, x, z, lift)); k = np.linspace(0, 1, 12); A, L, Bb = (np.array(v, float) for v in (a, low, b)); e = lambda p, q: p + (q - p) * k[:, None] - np.outer(np.sin(np.pi * k), [0, sag * 0.12 * abs(q[1] - p[1]) + 0.004]); Q = np.vstack([e(A, L), e(Bb, L)[::-1][1:]]); q = [f(x, z) for x, z in Q]; P, N = np.array([v[0] for v in q]), np.array([v[1] for v in q]); w = q[len(q) // 2][2]; pc.chain(P, N, np.broadcast_to(w, (len(P), NB)), R, r); return P[11], N[11], w


def medal(pc, p, n, w, r, cell="medal", thick=0.0045, ring=True):
    """struck disc hanging from p"""
    n = unit(np.asarray(n, float) * [1, 1, 0.3]); c = np.asarray(p) + DOWN * (r + (0.006 if ring else 0)) + n * 0.003; pc.disc(c, n, UP, r, w, cell, thick=thick, seg=24 if FAST else 32); a = np.arange(28) / 28 * 2 * np.pi; s = np.cross(UP, n); u = np.cross(n, s); d = s * np.cos(a)[:, None] + u * np.sin(a)[:, None]; pc.ribbon(c + d * r * 0.97 + n * thick * 0.5, n, w, r * 0.15, thick * 0.9, "plain", closed=True, tag="rim"); pc.ribbon(c + d * r * 0.55 + n * thick, n, w, r * 0.09, thick * 0.4, "plain", closed=True, tag="rim"); pc.bead(c + n * thick, n, r * 0.20, thick * 0.55, w, "plain", seg=12)
    if ring:
        pc.torus(np.asarray(p) + DOWN * 0.003, s, 0.0055, 0.0014, w, seg=12, ring=5)
    return c + DOWN * r


def boss(pc, c, x, z, r, lift, loc=None, rays=0):
    """round brass boss on a grid at a picture place: rings, a dome in the middle, beads round it"""
    p, n, w = on(c, x, z, lift, loc); up = UP; pc.disc(p, n, up, r, w, "medal", thick=0.006, seg=24 if FAST else 36); u = unit(up - (up @ n) * n); s = np.cross(u, n); a = np.arange(36) / 36 * 2 * np.pi; d = u * np.cos(a)[:, None] + s * np.sin(a)[:, None]
    for k, h, wd in ((.96, .0040, .15), (.66, .0062, .08), (.40, .0070, .10)):
        pc.ribbon(p + d * r * k + n * h, n, w, r * wd, .0040, "plain", closed=True, tag="boss_ring")
    pc.bead(p + n * .0070, n, r * .24, .0045, w, "plain", seg=14)
    for i in range(0, 36, 3):
        pc.bead(p + d[i] * r * .81 + n * .0060, n, r * .065, .0024, w, "plain", seg=7, rows=4)
    return p, n, w


def wrist_plate(pc, sg, mat, edge="strap", x=(0.792, 0.722)):
    """the small second plate on the back of the hand"""
    g = limb_grid("hand", "arm", sg, x[0], x[1], .0065, mat, 10, 64); W = bone(**{SIDE[sg] + "Hand": 1.0}); return armor_plate(pc, g, lambda q: .02 + .30 * np.abs(2 * np.asarray(q) - 1), 1.0, -.125, .125, .0025, mat, .0035, weights=W, rim=.0055, edge=edge, nv=9, nu=13, name="hand_plate")


def ankle_boot(pc, sg, ztop=0.30, strap_=()):
    """plain boot under a long skirt"""
    tall_boot(pc, sg, ztop, crease=.0045, cuff=(ztop - .062, ztop + .006, .0215, .0165))
    for z0, z1, w in strap_:
        leg_strap(pc, sg, z0, z1, .0115, w, .02, .98, at=.24)

# ================================================================ signs and spell book, the same as on the female mage tiers 1 and 2 (their sheets runes, hemrunes, panel, runeb, bands, fpanel, hcape, crystal)
from parts import ROW
ROW.update({"r_hem": (0.004, 0.996, 0.125), "k_rune": (0.004, 0.996, 0.125), "k_band": (0.0, 0.248, 0.125), "k_band2": (0.252, 0.498, 0.125), "k_grey": (0.502, 0.748, 0.125), "k_fray": (0.76, 0.99, 0.125)})
for _i, _n in enumerate(("r_marks", "r_zig", "r_wave", "r_plain")):
    ROW[_n] = (_i / 4 + 0.004, (_i + 1) / 4 - 0.004, 0.125)


def slab(pc, c, ax, hs, mat, w, r=0.004, tag="slab"):
    """a box with rounded corners round c: ax = its three axes, hs = half sizes; r = corner radius in the plane of the first two"""
    a = np.radians(np.arange(0, 360, 15) + 7.5); q = np.column_stack([np.cos(a), np.sin(a)]); q = np.sign(q) * (np.array(hs[:2]) - r) + q * r; n = len(q); e = min(0.0012, hs[2] * 0.4); X, Y, Z = (np.asarray(x) for x in ax)
    ring_ = lambda k, h: c + (q[:, :1] * (1 - k / hs[0])) * X + (q[:, 1:] * (1 - k / hs[1])) * Y + Z * h; R = np.concatenate([ring_(e, -hs[2]), ring_(0, -hs[2] + e), ring_(0, hs[2] - e), ring_(e, hs[2])]); F = [tuple(range(n))[::-1], tuple(range(3 * n, 4 * n))]
    for i in range(3):
        F += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    for k, f in enumerate((F[:1], F[1:2], F[2:])):                  # faces and rim apart, so the edges stay crisp
        u = np.unique(np.concatenate(f)); ix = {int(x): y for y, x in enumerate(u)}; add_boxed(pc, R[u], [[ix[int(x)] for x in g] for g in f], mat, np.broadcast_to(w, (len(u), NB)), tag)


def gem(pc, p, ax, o, L, r, w, mat="crystal"):
    """a cut stone with flat faces, its long axis ax, one face toward o"""
    ax = unit(ax); o = unit(o - (o @ ax) * ax); s = np.cross(ax, o); a = np.radians(np.arange(6) * 60 + 30); d = o * np.cos(a)[:, None] + s * np.sin(a)[:, None]; R = [np.repeat((p + ax * h * L)[None], 6, 0) + d * k * r for h, k in ((-0.5, 0.03), (-0.20, 1.0), (0.22, 0.92), (0.5, 0.03))]
    for i in range(3):
        for j in range(6):
            q = np.array([R[i][j], R[i][(j + 1) % 6], R[i + 1][(j + 1) % 6], R[i + 1][j]]); q = q if np.cross(q[1] - q[0], q[2] - q[0]) @ (q.mean(0) - p) > 0 else q[::-1]; h = (q - p) @ ax / L + 0.5; pc.add(q, [(0, 1, 2, 3)], np.column_stack([j / 6 + np.array([0.02, 0.14, 0.14, 0.02]), h]), mat, w, smooth=False, tag="crystal")


def book(pc, p, o, w, W=0.108, H=0.148, D=0.040, side=1):
    """the spell book hanging from its top edge p, cover outward: boards, spine, pages, strap with a clasp, a ring sign with a stone on the cover"""
    s = np.cross(UP, o); t = 0.0045; m = p + o * (D / 2) + DOWN * (H / 2)
    for h in (-1, 1):
        slab(pc, m + o * h * (D / 2 - t / 2), (s, UP, o), (W / 2, H / 2, t / 2), "leather", w, 0.007, "book_board")
    slab(pc, m - s * 0.001 * side, (s, UP, o), (W / 2 - 0.004, H / 2 - 0.006, D / 2 - t), "paper", w, 0.003, "book_pages"); a = np.linspace(-90, 90, 9); y = np.linspace(-1, 1, 12) * H / 2
    G = np.stack([m + UP * k + s * side * (W / 2 - 0.003 + 0.0085 * np.cos(np.radians(a)))[:, None] + o * (np.sin(np.radians(a)) * D / 2)[:, None] for k in y]); pc.cloth(flip=side < 0, c=Cloth("book_spine", G, np.dstack([np.broadcast_to(a / 90 * 0.06, G.shape[:2]), np.broadcast_to(y[:, None] * 2, G.shape[:2])]), "leather", np.broadcast_to(w, G.shape[:2] + (NB,)).copy()))
    for k in (-0.045, 0.045):
        q = m + UP * k + s * side * (W / 2 - 0.003 + 0.0100 * np.cos(np.radians(a)))[:, None] + o * (np.sin(np.radians(a)) * (D / 2 + 0.001))[:, None]; pc.ribbon(q, q - m - UP * k, w, 0.008, 0.004, "cord", tag="book_rib")
    f = o * (D / 2 + 0.0005); u = np.arange(28) / 28 * 2 * np.pi; c = m + f + UP * 0.004; ringp = lambda r, n=28: c + (s * np.cos(np.arange(n) / n * 2 * np.pi)[:, None] + UP * np.sin(np.arange(n) / n * 2 * np.pi)[:, None]) * r
    pc.ribbon(ringp(0.0335), o, w, 0.0042, 0.0028, "plain", closed=True, tag="book_sign"); pc.ribbon(ringp(0.0150), o, w, 0.0034, 0.0026, "plain", closed=True, tag="book_sign"); pc.bead(c, o, 0.0088, 0.0055, w, "plain", tag="book_stud")
    for e in range(8):
        d = s * np.cos(e * np.pi / 4) + UP * np.sin(e * np.pi / 4); pc.ribbon(np.array([c + d * x for x in np.linspace(0.0155, 0.0330 if e % 2 else 0.0455, 5)]), o, w, 0.0032, 0.0024, "plain", tag="book_sign")
    for i in (-1, 1):                                              # metal corners
        for j in (-1, 1):
            q = m + f + s * i * (W / 2 - 0.004) + UP * j * (H / 2 - 0.004); pc.ribbon(np.array([q - s * i * 0.020, q - s * i * 0.008, q - (s * i + UP * j) * 0.0015, q - UP * j * 0.008, q - UP * j * 0.020]), o, w, 0.0070, 0.0026, "plain", tag="book_corner")


def points(n=8, depth=0.05, base=0.0):
    """length of a mantle whose edge runs in n points: function(angle)"""
    return lambda t: base + depth * (1 - np.abs(((np.asarray(t, float) / 360 * n + 0.5) % 1.0) * 2 - 1))


def bell(pc, sg, x1, mat, inner, row, sheet, width, r1=0.072, x0=0.30, droop=0.75, frayed=0.0, edge=None):
    """wide bell sleeve that hangs under the forearm, lined, with a cuff of signs"""
    f = lambda V, PH: (0.010 + (r1 - 0.010) * V ** 2.0) * (1 + droop * -np.cos(np.radians(PH)) * V ** 1.5) + 0.0045 * np.sin(4 * np.radians(PH) + 5 * V) * V; c = limb_grid("bell", "arm", sg, x0, lambda p: x1 - 0.018 * np.cos(np.radians(p)), f, mat, 30, 72, margin=0.006); c.on_layers, c.is_layer, c.hidden = 0.004, True, True

    def tr(p, c=c):
        plate(p, c, 0.0028); lining(p, c, inner); hem_band(p, c, "top", width, row, sheet, 0.0030, 0.003)
        if frayed:
            ragged_hem(p, c, "top", frayed, 0.005, 0.03, seed=11 + sg)
        if edge:
            q, n, w = edge_of(c, "top")[:3]; p.ribbon(q, n, w, 0.0075, 0.0065, edge[0], edge[1], seg=6, closed=True, tag="bell_edge")
    CLOTHS.append((pc, c, tr)); return c


# ================================================================ stiff shoulder pieces
def yoke(pc, ends, mat, lift, over, row, width, lines=(), edge="plain", w2=None, tip=0.0, **kw):
    """stiff collar piece with an embroidered edge; lines = [[(angle, share out from the neck)], ...] of gold thread; tip: how far its shoulder points turn up"""
    m = mantle("yoke", ends, mat, lift, folds=0, over=over, **kw); m.hidden = True

    def tr(p, m=m):
        if tip:
            a, b = m.P.shape[:2]; q = np.linspace(1, 0, a)[:, None] ** 3; m.P[..., 2] += tip * q * np.exp(-((A_(m.th) - 88) / 26) ** 2)
        plate(p, m, .0050, edge, .0060); hem_band(p, m, "hem", width, row, inset=.006)
        if w2:
            hem_band(p, m, "hem", w2[0], w2[1], inset=.006 + width + .003)
        a, b = m.P.shape[:2]; n = outward(m)
        for L in lines:
            k = np.array(L, float); s = np.linspace(0, len(k) - 1, max(10, 6 * len(k))); th, r = (np.interp(s, np.arange(len(k)), k[:, i]) for i in (0, 1)); v, u = (1 - r) * (a - 1), (th % 360) / 360 * b; o = unit(m.at(v, u, n)); p.ribbon(m.at(v, u) + o * .0052, o, m.at(v, u, m.W), .0032, .0022, "cord", "trim" if mat != "x" else "trim", seg=5, tag="line")
    CLOTHS.append((pc, m, tr)); return m


def disc_at(pc, m, x, z, r, back=False, lift=.006, then=None):
    """brass boss on a mantle m at the picture place (x, z); then(p, n, w) hangs something from it"""
    def tr(p, m=m):
        k = (m.P[..., 1] > -.02) if back else (m.P[..., 1] < -.04); d = np.where(k, np.hypot(m.P[..., 0] - x, m.P[..., 2] - z), 9); i, j = np.unravel_index(np.argmin(d), d.shape); n = unit(unit(outward(m))[i, j] * [1, 1, .55]); c = m.P[i, j] + n * lift; w = m.W[i, j]; up = unit(UP - (UP @ n) * n); s = np.cross(up, n); a = np.arange(36) / 36 * 2 * np.pi; e = up * np.cos(a)[:, None] + s * np.sin(a)[:, None]; p.disc(c, n, UP, r, w, "medal", thick=.006, seg=30)
        for q, h, wd in ((.96, .0040, .15), (.66, .0062, .08), (.40, .0070, .10)):
            p.ribbon(c + e * r * q + n * h, n, w, r * wd, .0040, "plain", closed=True, tag="boss")
        p.bead(c + n * .0070, n, r * .24, .0045, w, "plain", seg=14)
        for q in range(0, 36, 3):
            p.bead(c + e[q] * r * .81 + n * .0060, n, r * .065, .0024, w, "plain", seg=7, rows=4)
        if then:
            then(p, c, n, w)
    CLOTHS.append((pc, m, tr))


# ================================================================ the hood worn up, as on the female mages
def raised_hood(pc, mat, inner, band_=None, edge=("cord", "trim", 0.0075), seam=True, wide=1.0):
    """deep hood round the head, open in front, rounded behind: the face edge E and the seam over the crown, both from the throat to the brow, with the cloth bulging out between them to the half width X.
    band_: (row, sheet, width) = strip of signs round the opening; edge: (row, sheet, width) of its hem"""
    from scipy.interpolate import PchipInterpolator as K
    nv, nu = (46, 40) if FAST else (76, 64); v = np.linspace(0, 1, nv); h = HEAD_Y; kE = [0, .10, .22, .36, .52, .68, .82, .92, 1.0]
    E = np.column_stack([K(kE, q)(v) for q in ([.004, .056, .094, .103, .101, .092, .069, .038, 0.0], np.array([-.082, -.088, -.086, -.078, -.076, -.083, -.099, -.110, -.114]) + h, [1.562, 1.576, 1.610, 1.660, 1.718, 1.771, 1.814, 1.835, 1.843])])
    Sm = np.column_stack([0 * v] + [K([0, .12, .26, .42, .56, .70, .82, .92, 1.0], q)(v) for q in (np.array([.152, .134, .121, .134, .149, .137, .073, -.030, -.114]) + h, [1.578, 1.618, 1.668, 1.722, 1.785, 1.848, 1.901, 1.910, 1.843])])
    X = K(kE, [.130, .148, .140, .122, .117, .109, .089, .058, 0.0])(v) * wide; u = np.linspace(0, 1, nu); zs = lambda a: E[:, 2] * (1 - a) + Sm[:, 2] * a; yy = lambda a: E[:, 1] * (1 - a) + Sm[:, 1] * a
    G = np.stack([E, np.column_stack([E[:, 0] * .16 + X * .84, yy(.11), zs(.16)]), np.column_stack([X, yy(.52), zs(.52)]), np.column_stack([X * .74, yy(.87), zs(.80)]), Sm]); half = K(np.array([0, .24, .55, .80, 1.0]), G, axis=0)(u).transpose(1, 0, 2); A = np.broadcast_to(u, (nv, nu)); V = np.broadcast_to(v[:, None], (nv, nu)); fall = np.sin(np.pi * A) * np.sin(np.pi * V) ** .5
    dr = .0055 * np.sin(2 * np.pi * (2.6 * A + .5 * V)) * sstep(.95, .6, V) * fall + .0085 * np.sin(2 * np.pi * (V * 6.6 - .9 * A)) * sstep(.30, .75, A) * sstep(.50, .12, V) * sstep(0, .06, V) + .0035 * np.sin(2 * np.pi * (V * 3.1 + 1.6 * A)) * sstep(.45, .8, V) * sstep(1.0, .9, V) * A; P = np.concatenate([half * [-1, 1, 1], half[:, ::-1][:, 1:]], 1); D = np.concatenate([dr, dr[:, ::-1][:, 1:]], 1); m = nu - 1
    c = Cloth("hood", P, None, mat); cen = lambda P: P - np.array([0, h + .005, 1.76]) * [1, 1, 0] - np.array([0, 0, 1]) * np.minimum(P[..., 2:3], 1.76); n = c.normals(cen); P = P + n * D[..., None]
    if seam:
        P = P + n * (.0030 * np.exp(-((np.arange(2 * nu - 1) - m) / 1.3) ** 2) * sstep(.03, .10, v)[:, None])[..., None]
    q = P.reshape(-1, 3)
    for _ in range(3):
        dd, nn, _q = B.signed(body.bvh, q); q = q + nn * np.clip(.0120 - dd, 0, .03)[:, None]
    P = q.reshape(P.shape); k = sstep(1.690, 1.590, P[..., 2])[..., None]; W = bone(Head=1.0) * (1 - k) + bone(Neck=.40, Spine2=.60) * k; L = np.concatenate([np.zeros((nv, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); L = L - L[:, m:m + 1]; Lv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, m // 2], axis=0), axis=1))]); c = Cloth("hood", P, np.dstack([L, np.broadcast_to(Lv[:, None], L.shape)]) * tile(mat), mat, W); c.N = c.normals(cen); pc.cloth(c); pc.cloth(Cloth("hood_in", P - c.N * .0042, np.dstack([L, np.broadcast_to(Lv[:, None], L.shape)]) * tile(inner), inner, W), flip=True)
    e = np.concatenate([P[:, 0], P[::-1, -1][1:]]); en = np.concatenate([c.N[:, 0], c.N[::-1, -1][1:]]); ew = np.concatenate([W[:, 0], W[::-1, -1][1:]]); e, en, ew = resample(e, 120, en, ew); en = unit(np.column_stack([gaussian_filter1d(en[:, i], 2, mode="nearest") for i in range(3)]))
    if band_:
        row, sheet, wd = band_; v0, v1, ar = ROW[row]; nn_ = 2 * nu - 1; bv = B.BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), [(i * nn_ + j, i * nn_ + j + 1, (i + 1) * nn_ + j + 1, (i + 1) * nn_ + j) for i in range(nv - 1) for j in range(nn_ - 1)]); tg = unit(np.gradient(e, axis=0)); d = np.cross(en, tg); d = d * np.sign(d[:, 1:2] + 1e-9); rows = 7; G, GN = np.zeros((rows, 120, 3)), np.zeros((rows, 120, 3))
        for r in range(rows):
            for j in range(120):
                p = e[j] + d[j] * (.004 + wd * r / (rows - 1)); hit = bv.find_nearest(Vector(p)); o = np.array(hit[1]); o = o if o @ en[j] > 0 else -o; G[r, j], GN[r, j] = np.array(hit[0]), o
        GN = unit(gaussian_filter(GN, (1, 2, 0), mode="nearest")); G = gaussian_filter(G, (.5, 1.2, 0), mode="nearest") + GN * .0030; Ls = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[3], axis=0), axis=1))]) / (wd / ar); b = Cloth("hood_signs", G, np.dstack([np.broadcast_to(Ls, (rows, 120)), np.broadcast_to(np.linspace(v1, v0, rows)[:, None], (rows, 120))]), sheet, np.broadcast_to(ew[None], (rows, 120, NB)).copy()); q = b.normals(); pc.cloth(b, flip=(q * GN).sum() < 0)
    pc.ribbon(e - en * .0015, en, ew, edge[2], .0068, edge[0], edge[1], tag="hood_edge"); return c


def hood_cowl(pc, mat, signs=None, roll=0.0105, rolls=2.6, low=1.445, side=1.578, front=1.500, **kw):
    """the soft folds a worn-up hood makes round the neck and on the shoulders"""
    return hood_down(pc, mat, mat, rim=(.150, .114, .118), zr=(1.540, 1.590, 1.612, 1.622), bag=(.026, .046, .052), zb=(front, side, low), bulge=(.020, .030, .042), rolls=rolls, roll=roll, back_y=.114, signs=signs, low=1.55, **kw)
