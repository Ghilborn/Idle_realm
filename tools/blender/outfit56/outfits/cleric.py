"""The female cleric: dark red wool robe in two slots (chest: robe top with wide sleeves and the upper half of the tabard; legs: floor-length closed skirt with the
hanging half of the tabard), rope belt with rosaries, scrolls, book and reliquary (waist), short cape with the hood down (back),
laced shoes (feet). Its sheets come from cleric_tex.py.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/cleric.py -- [--fast] [--nosolve] [--only=chest,legs]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *
from gear import _BV
from parts import CELL

TILE["redcloth"] = 0.5; TILE["legcloth"] = 0.275; ROW["g_band"] = (0.004, 0.996, 0.125)
BELT = 1.185                                                       # middle of the two rope turns; chest hem 1.166 and skirt top 1.212 both end behind them
ZT = (0.34, 1.56); HW = 0.14                                       # what the tabard sheet covers: heights, half width
lin = lambda xs, ys: (lambda x: np.interp(x, xs, ys))
_ts = torso_shell(1.12, 1.58)


def TR(th, z, _c={}):
    """the trunk as loose cloth meets it: the shell with the ridge of the bra smoothed away"""
    if not _c:
        zs, t = np.arange(1.12, 1.581, 0.01), np.arange(-180, 180, 3.0); Z, T = np.meshgrid(zs, t, indexing="ij"); R = _ts(T, Z); S = np.maximum(gaussian_filter(np.pad(grey_closing(np.pad(R, ((0, 0), (12, 12)), mode="wrap"), size=(9, 9)), ((0, 0), (0, 0))), (2.2, 2.2))[:, 12:-12], R - 0.001); _c["f"] = ring_interp(S, zs, t)
    return _c["f"](th, z)


# ---- slim skirt (round 2): its surface, and weights fitted to a cloth draped over the running legs
def slim_table(zs, ths, clear, flare, zmax=1.26):
    """radius table of a close skirt that falls plumb: per height the hull of hips and legs above it, clear(z) off the skin, plus flare(z)"""
    a = np.radians(ths); D = np.stack([np.sin(a), -np.cos(a)], -1); m = body.arm_w < 0.02; V = body.V[m]; phi = np.radians(np.arange(0, 360, 3.0)); E = np.stack([np.sin(phi), -np.cos(phi)], -1); H = np.full(len(phi), -9.0); out = np.zeros((len(zs), len(ths)))
    for i in np.argsort(-zs):
        s = V[np.abs(V[:, 2] - zs[i]) < 0.012, :2]
        if len(s) and zs[i] > 0.12:
            H = np.maximum(H, (s @ E.T).max(0))
        o = np.array([0, float(cy(zs[i]))]); h = H + clear(zs[i]) + flare(zs[i]) - E @ o; c = D @ E.T; out[i] = np.min(np.where(c > 0.02, h[None] / np.maximum(c, 0.02), 9.0), 1)
    out = np.maximum(gaussian_filter1d(gaussian_filter1d(out, 2.0, axis=1, mode="wrap"), 1.5, axis=0, mode="nearest"), 0.05); return out


SIMB = ("Hips", "LeftUpLeg", "LeftLeg", "RightUpLeg", "RightLeg")


def _wfun(W, zs, th):
    f = ring_interp(W, zs, th); return lambda t, z: (lambda q: q / q.sum(-1, keepdims=True))(np.maximum(f(t, np.clip(z, zs[0], zs[-1])), 0))


def drape_weights(R, W0, z0, z1, slack, clips={"Run_03": 1.0, "Running": 1.0, "Walking": 2.0}, nv=34, nu=72, margin=0.010, lam=0.2, free=(1.05, 0.98), iters=40, stiff=0.6, grav=0.0025, hard=300.0, its=1200, back=0.3, store=None):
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
    if store:
        np.savez_compressed(store, P=P, W=W.astype(np.float32))
    return _wfun(W.reshape(nv, nu, NB), zs, th)


_sz, _st = np.arange(0.12, 1.241, 0.02), np.arange(-180, 180, 3.0)
SKR = ring_interp(slim_table(_sz, _st, lin([0.1, 0.9, 1.1, 1.2], [0.014, 0.014, 0.013, 0.010]), lambda z: 0.045 * float(np.clip((0.95 - z) / 0.75, 0, 1))), _sz, _st)


def _w0(th, z):
    """one closed skirt on both legs: each side follows its own leg, and a strip in the middle shares them. The start for the draping"""
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); s = np.sin(np.pi / 2 * np.clip(SKR(th, z) * np.sin(np.radians(th)) / 0.10, -1, 1))[..., None]; return skirtW(th, z, 1) * (1 + s) / 2 + skirtW(th, z, -1) * (1 - s) / 2


_SW = []


def skirt_w(th, z):
    """weights of the robe's skirt, fitted to the draped cloth"""
    if not _SW:
        _SW.append(drape_weights(SKR, _w0, 0.200, 1.212, lin([0.14, 0.6, 1.0, 1.1], [1.45, 1.35, 1.12, 1.0]), store=f"{ART}/cleric/source/skirt_weights.npz"))
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); return _SW[0](th, z)


def skirt_r(th, z, lay=0.0):
    """radius of the robe's skirt: 13 pipe folds that grow toward the hem, flatter in front where the tabard hangs"""
    a = np.radians(th); amp = np.interp(z, [0.2, 0.4, 0.7, 0.9, 1.04, 1.13, 1.2], [0.0185, 0.0150, 0.0095, 0.0055, 0.0026, 0.0014, 0.0008]); flat = np.maximum(FRONT(th) * 0.62, 0.45 * sstep(155, 172, np.abs(((np.asarray(th, float) + 180) % 360) - 180)))
    f = 0.80 * pipe(13 * a + 0.8 * np.sin(3 * a + 2.0 * z) + 0.5 * np.sin(5 * a - 2.2 * z + 1), 0.08) + 0.28 * np.sin(5 * a + 1.1 + np.sin(2 * z)); g = 0.0011 * pipe(34 * a, 0.1) * sstep(0.95, 1.16, z)
    return SKR(th, z) + lay + amp * (1 - flat) * (1 + f) * 0.85 + g


def on_grid(c, x, z, back=False):
    """fractional grid coordinates (row, column) of the points of a closed grid round the body (columns from -180 degrees on) that lie at x and height z in front or behind"""
    nv, nu = c.P.shape[:2]; fv = np.zeros(x.shape); fu = np.zeros(x.shape); half = np.arange(nu // 4, 3 * nu // 4 + 1) if not back else np.arange(3 * nu // 4, nu + nu // 4 + 1)
    for i in range(x.shape[0]):
        v = np.interp(z[i, 0], c.P[:, :, 2].mean(1), np.arange(nv)); row = c.at(np.full(len(half), v), half % nu)[:, 0]; row = np.maximum.accumulate(row if not back else -row); fu[i] = np.interp(x[i] if not back else -x[i], row + np.arange(len(row)) * 1e-7, half); fv[i] = v
    return fv, fu


def tab_uv(a, z, back):
    return np.dstack([(0.25 + 0.2475 * np.asarray(a) * (-1 if back else 1)) + (0.5 if back else 0.0), (z - ZT[0]) / (ZT[1] - ZT[0])])


def tab_edges(pc, c, bottom=None):
    for w in ("e0", "e1"):
        p, n, W = edge_of(c, w)[:3]; pc.ribbon(p, n, W, 0.0055, 0.0042, "g_band", "goldband", seg=6, tag="tabard_edge")
    if bottom:
        ragged_hem(pc, c, "hem", bottom, 0.006, 0.055, seed=5)


# ================================================================ LEGS
def leg_sheet():
    """legcloth: the plain, matt, very dark red-brown of the hidden leggings (written here once, beside the sheets of cleric_tex.py)"""
    import texkit as T
    d = f"{ART}/cleric/source/tex"
    if not os.path.exists(d + "/legcloth_orm.png"):
        n = 256; f = T.noise(n, n, 1.0, 77); T.write(d, "legcloth", np.clip(np.array([0.085, 0.045, 0.042]) * (1 + 0.05 * f)[..., None], 0, 1), T.normal_map(0.10 * f, 1.0), np.ones((n, n)), np.full((n, n), 0.95), np.zeros((n, n)))


def leggings(pc):
    """plain close leggings from the waist into the shoe shaft (top at 0.29): hidden at rest, in the run they show in place of the skin. Inside the shaft they lie 3 mm off the skin, under its 4 to 8 mm; at the
    hips they get no extra lift, or they come through the robe beside the tabard"""
    e = run_extra(0.0052, 0.0050, 0.013); up = lambda V: sstep(0.30, 0.35, V[:, 2])
    skin_layer(pc, "legcloth", lambda V: (V[:, 2] > 0.20) & (V[:, 2] < 1.19) & (body.arm_w < 0.02), [((0, 0, 0.232), (0, 0, -1)), ((0, 0, 1.160), (0, 0, 1))], lift=0.0052,
               extra=lambda V, N: e(V, N) * up(V) * sstep(1.10, 1.02, V[:, 2]) * (1 - sstep(0.07, 0.10, np.abs(V[:, 0])) * sstep(0.89, 0.94, V[:, 2])) - 0.0024 * (1 - up(V)), uv=leg_uv, period=0.55, under=False, tag="leggings")


def legs():
    pc = Piece("f_legs_cleric"); pc.trim = "fit"; nv, nu = (54, 200) if not FAST else (34, 128); v = np.linspace(0, 1, nv); th = np.arange(nu) / nu * 360 - 180; V, T = np.meshgrid(v, th, indexing="ij"); Z = 0.245 + (1.212 - 0.245) * V
    P = pol(T, Z, skirt_r(T, Z)); u = np.arange(nu + 1) / nu; UV = np.dstack([np.broadcast_to(u, (nv, nu + 1)), np.broadcast_to((Z[:, :1] - 0.10) / 1.14, (nv, nu + 1))])
    c = Cloth("robe", P, UV, "robe", skirt_w(T, Z), wrap=True, margin=0.0100, weight_fix=0.25, pin_curve=sstep(1.17, 1.02, Z[:, 0])); c.max_off = 0.014; c.sigma = 5.0; c.hidden = True

    def trim(p):
        cx, cz = np.abs(c.P[..., 0]), c.P[..., 2]; hole = (cx < np.interp(cz, [0.40, 0.80, 1.05, 1.21], [0.142, 0.132, 0.116, 0.106]) - 0.050) & (cz > 0.435) & (cz < 1.140); c.cut = hole[:-1] & hole[1:] & np.roll(hole, -1, 1)[:-1] & np.roll(hole, -1, 1)[1:]; p.cloth(c)      # nothing under the tabard panels: there the robe came through them at full stride
        ragged_hem(p, c, "hem", 0.048, 0.007, 0.085, seed=3); q, n, W = edge_of(c, "top")[:3]; p.ribbon(q - UP * 0.006, n, W, 0.016, 0.0030, "plain", "redcloth", closed=True, flat=True, tag="waistband")
        O = run_offset(c, 0.0060)
        for back in (False, True):
            m, k = (46, 17) if not FAST else (30, 11); z = np.linspace(0.405, 1.210, m); a = np.linspace(-1, 1, k); A, Zt = np.meshgrid(a, z, indexing="ij"); A, Zt = A.T, Zt.T
            w = np.interp(Zt, [0.40, 0.80, 1.05, 1.21], [0.142, 0.132, 0.116, 0.106]); fv, fu = on_grid(c, A * w, Zt, back); Q = c.at(fv, fu) + c.at(fv, fu, O)
            s = smooth_grid(Q, 6); d = -1 if not back else 1; Q[..., 1] = np.where((s[..., 1] - Q[..., 1]) * d > 0, s[..., 1], Q[..., 1] + 0.35 * (s[..., 1] - Q[..., 1])) + d * 0.0010      # hangs a little flatter than the robe under it, never inside it
            Q[..., 1] += d * 0.0045 * sstep(1.0, 0.6, Zt); t = Cloth("tabard_back" if back else "tabard", Q, tab_uv(A, Zt, back), "tabard", c.at(fv, fu, c.W)); p.cloth(t); tab_edges(p, t, 0.022)
    CLOTHS.append((pc, c, trim)); leggings(pc); return pc


# ================================================================ CHEST
def top_off(th, z):
    """how far the robe top stands off the trunk: close behind the rope, bloused above it, easy over the chest"""
    a = np.radians(th); g = 0.0022 * pipe(26 * a + 0.8 * np.sin(4 * a), 0.1) * sstep(1.30, 1.20, z) + 0.0030 * np.sin(7 * a + 14 * z) * sstep(1.20, 1.26, z) * sstep(1.44, 1.34, z)
    return np.interp(z, [1.16, 1.200, 1.225, 1.26, 1.31, 1.40, 1.50, 1.58], [0.0105, 0.0105, 0.021, 0.027, 0.021, 0.0095, 0.0080, 0.0070]) + g


def chest():
    pc = Piece("f_chest_cleric"); pc.trim = "fit"; dummy = Piece("x"); zb = 1.166
    V, N, F, W = skin_layer(dummy, "redcloth", lambda P: (P[:, 2] > 1.12) & (P[:, 2] < 1.67) & (np.abs(P[:, 0]) < 0.24), [((0, 0, zb), (0, 0, -1)), ((0.200, 0, 0), (1, 0, 0)), ((-0.200, 0, 0), (-1, 0, 0)), ((0, 0, 1.620), (0, 0, 1))], lift=0.0065, smooth=6, under=False)
    # the neckline: a round opening about the neck. skin_layer's plane cuts go through everything and opened the shoulders; here faces inside the ring go and the corners left inside it slide out to it
    e = V[:, :2] - [0, NECK_Y]; s = np.where(V[:, 2] > 1.48, np.hypot(e[:, 0], e[:, 1]) - 0.082 - 0.006 * sstep(0.2, 0.9, -e[:, 1] / 0.08), 1.0); s = np.maximum(s, 1.2 * (1.480 + 0.108 * sstep(-0.065, -0.015, e[:, 1]) - V[:, 2])); F = [f for f in F if (s[list(f)] > 0).any()]; nb = {}
    for f in F:
        for a in f:
            if s[a] <= 0:
                nb.setdefault(a, set()).update(b for b in f if s[b] > 0)
    for a, bs in nb.items():
        V[a] = np.mean([V[a] + (V[b] - V[a]) * (-s[a] / (s[b] - s[a])) for b in bs], 0)
    th = angle_of(V); r = np.hypot(V[:, 0], V[:, 1] - cy(V[:, 2])); arm = body.weights(V) @ np.array([1.0 if ("Arm" in b or "Hand" in b) else 0.0 for b in body.bones]); k = sstep(1.55, 1.46, V[:, 2]) * (1 - sstep(0.05, 0.35, arm)) * (1 - sstep(0.150, 0.170, np.abs(V[:, 0])) * sstep(1.40, 1.44, V[:, 2]))
    want = TR(th, np.clip(V[:, 2], 1.12, 1.575)) + top_off(th, V[:, 2]); r2 = r + k * np.maximum(want - r, 0) ; V = pol(th, V[:, 2], r2)
    LAYERS.append((V.copy(), F, W)); under = (np.abs(V[:, 0]) < 0.078) & (V[:, 2] > 1.195) & (V[:, 2] < 1.450); add_round(pc, V, [f for f in F if not under[list(f)].all()], "redcloth", W, torso_uv, 1.0, "robe_top"); bv = BVHTree.FromPolygons(V.tolist(), [tuple(int(i) for i in f) for f in F])
    fi = [np.array(f) for f in F]

    for L in loops(F)[:4]:                                         # hem, neckline
        p = V[L]; z = p[:, 2].mean()
        if abs(p[:, 0].mean()) < 0.05 and len(L) > 20:
            o = np.argsort(angle_of(p)) if z < 1.3 else np.argsort(np.arctan2(p[:, 0], -(p[:, 1] - NECK_Y))); p, w = p[o], W[L][o]; p = np.column_stack([gaussian_filter1d(p[:, i], 1.5 if z < 1.3 else 2.0, mode="wrap") for i in range(3)]); n = unit((p - [0, NECK_Y if z > 1.3 else float(cy(z)), 0]) * [1, 1, 0] + [0, 0, 0 if z < 1.3 else 0.03])
            pc.ribbon(p + n * 0.0008, n, w, 0.007 if z < 1.3 else 0.014, 0.0026 if z < 1.3 else 0.0050, "plain", "redcloth", closed=True, tag="edge")

    # ---- tabard, front and back, hung on the robe top
    for back, ztop in ((False, 1.497), (True, 1.545)):
        m, k = (34, 17) if not FAST else (24, 13); d = 1 if back else -1; z = np.linspace(0.0, 1.0, m); A, Zz = np.meshgrid(np.linspace(-1, 1, k), z); w = np.interp(z, [0, 0.12, 0.35, 1], [0.108, 0.114, 0.124, 0.118])[:, None]; X = A * w; Zz = zb + 0.0005 + (ztop + (0.012 if not back else 0.008) * A ** 2 - zb) * Zz; Y = np.full(X.shape, np.nan); Wt = np.zeros(X.shape + (NB,))
        for i in np.ndindex(X.shape):
            h = bv.ray_cast(Vector((X[i], d * 0.6, max(Zz[i], zb + 0.008))), Vector((0, -d, 0)))
            if h[0] is not None:
                Y[i] = h[0].y; f = fi[h[2]]; q = 1 / (np.linalg.norm(V[f] - np.array(h[0]), axis=1) + 1e-5); Wt[i] = (W[f] * (q / q.sum())[:, None]).sum(0)
        for i in range(m):                                          # rays that passed beside the robe or through the neck opening
            g = np.isfinite(Y[i])
            if g.sum() > 3:
                j = np.array([np.flatnonzero(g)[np.argmin(np.abs(np.flatnonzero(g) - x))] for x in range(k)]); Y[i], Wt[i] = np.interp(np.arange(k), np.flatnonzero(g), Y[i, g]), Wt[i, j]
            else:
                Y[i], Wt[i] = Y[i - 1], Wt[i - 1]
        S = gaussian_filter(Y * d, (1.6, 1.3), mode="nearest"); Y = np.maximum(S, Y * d) * d
        t = Cloth("tabard_top_back" if back else "tabard_top", np.stack([X, Y + d * 0.0060, Zz], -1), tab_uv(A * w / 0.128, Zz, back), "tabard", smooth_grid(Wt, 2)); n = t.normals(); s = 1 if (n[..., 1] * d).mean() > 0 else -1; t.P += s * n * 0.0010; t.UV = tab_uv(A, Zz, back); pc.cloth(t); tab_edges(pc, t); q = edge_of(t, "top"); pc.ribbon(q[0], q[1], q[2], 0.0055, 0.0042, "g_band", "goldband", seg=6, tag="tabard_edge")
        underlayer(t.P, t.W)

    # ---- wide sleeves
    for sg in (1, -1):
        ring = arm_tools(sg)[2]; nv, nu = (46, 60) if not FAST else (30, 40); ph = np.arange(nu) / nu * 360; Q, PH = np.meshgrid(np.linspace(0, 1, nv), ph, indexing="ij"); a = np.radians(PH); un = 0.5 - 0.5 * np.cos(a); fb = np.sin(a) ** 2; x0 = 0.166 + 0.010 * un; X = x0 + (0.700 + 0.012 * un - x0) * Q
        mid = np.interp(X, [0.16, 0.22, 0.32, 0.44, 0.58, 0.70], [0.0070, 0.0110, 0.0180, 0.0280, 0.0390, 0.0470]); low = np.interp(X, [0.16, 0.24, 0.32, 0.44, 0.58, 0.71], [0.0055, 0.0070, 0.0160, 0.0360, 0.0600, 0.0740]); topo = np.interp(X, [0.16, 0.25, 0.44, 0.70], [0.0070, 0.0090, 0.0110, 0.0150])
        off = topo * (1 - un) ** 1.2 * (1 - fb) + mid * fb + low * un ** 1.2 * (1 - fb); env = sstep(0.18, 0.32, X) * sstep(0.71, 0.62, X)
        off = off + env * (0.0040 * np.sin(38 * X + 2.2 * np.cos(a + 0.6) + sg) * (0.5 + 0.5 * un) + 0.0030 * np.sin(5 * a + 9 * X)) + 0.0045 * sstep(0.45, 0.70, X) * np.sin(4 * a + 0.8 + 2 * X)
        P = ring(X, PH, off); W0 = body.weights(ring(X, PH, 0.001).reshape(-1, 3)).reshape(nv, nu, NB); s = "Left" if sg > 0 else "Right"
        for i, b in enumerate(body.bones):                          # the cuff stays with the forearm, whatever the wrist does
            if (s + "Hand") in b:
                W0[..., body.bi[s + "ForeArm"]] += W0[..., i]; W0[..., i] = 0
        rep = 1.0; U = np.arange(nu + 1) / nu * rep; UV = np.dstack([np.broadcast_to(U, (nv, nu + 1)), np.broadcast_to(np.linspace(0, 1, nv)[:, None] * 0.55 * 2, (nv, nu + 1))])
        c = Cloth("sleeve", P, UV, "redcloth", smooth_grid(W0, 5, wrap=True), wrap=True, margin=0.004, weight_fix=0.45); c.is_layer = True; c.max_off = 0.010

        def trim(p, c=c):
            b = hem_band(p, c, "top", 0.046, "g_band", "goldband", lift=0.0022); ragged_hem(p, b, "hem", 0.010, 0.006, 0.05, seed=8)
        CLOTHS.append((pc, c, trim))
    # a fitted lining under the sleeves, so no skin shows where the elbow bends
    for s in (1, -1):
        skin_layer(pc, "redcloth", lambda P: (P[:, 0] * s > 0.17) & (P[:, 0] * s < 0.68) & (P[:, 2] > 1.4), [((s * 0.185, 0, 0), (-s, 0, 0)), ((s * 0.655, 0, 0), (s, 0, 0))], lift=0.0035, uv=arm_uv, period=0.28)
    return pc


# ================================================================ WAIST
def plaque(pc, p, out, up, outline, thick, W, cell=None, rim=0.0, row="plain"):
    """flat metal piece: outline = 2d points (across, up) round its middle, in metres; cell = a cell of the trim sheet on its face"""
    o = unit(out); u = unit(np.asarray(up, float) - (np.asarray(up, float) @ o) * o); s = np.cross(u, o); q = np.asarray(outline, float); n = len(q); at = lambda z: np.asarray(p) + s * q[:, :1] + u * q[:, 1:] + o * z; h = np.abs(q).max(0)
    if cell:
        x0, y0 = CELL[cell]; uv = np.column_stack([x0 + 0.125 + q[:, 0] / h[0] * 0.118, y0 + 0.125 + q[:, 1] / h[1] * 0.118]); c0 = (x0 + 0.125, y0 + 0.125)
    else:
        v0, v1, _ = ROW[row]; uv = np.column_stack([0.3 + q[:, 0] * 2.2, v0 + (v1 - v0) * (0.5 + 0.45 * q[:, 1] / h[1])]); c0 = (0.3, (v0 + v1) / 2)
    for z, fl in ((thick / 2, False), (-thick / 2, True)):
        F = [(n, i, (i + 1) % n) for i in range(n)]; pc.add(np.vstack([at(z), np.asarray(p) + o * z]), [f[::-1] for f in F] if fl else F, np.vstack([uv, c0]), "fit", W, smooth=False, tag="plaque")
    v0, v1, _ = ROW[row]; a, b = at(thick / 2), at(-thick / 2); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([q, q[:1]]), axis=0), axis=1))]) * 2
    for i in range(n):
        j = (i + 1) % n; pc.add(np.array([a[i], a[j], b[j], b[i]]), [(0, 1, 2, 3)], np.array([(L[i], v1), (L[i + 1], v1), (L[i + 1], v0), (L[i], v0)]), "fit", W, smooth=False, tag="plaque")
    if rim:
        pc.ribbon(a, o, W, rim, rim, row, closed=True, seg=6, tag="rim")


def cross(pc, p, out, W, h=0.060, w=0.040, b=0.0046):
    """a latin cross with spread ends hanging from p by a ring"""
    o = unit(np.array([out[0], out[1], 0.0])); t = h * 0.30; e = b * 1.75; q = [(-b, -h * 0.60), (-e, -h * 0.66), (-e, -h * 0.70), (e, -h * 0.70), (e, -h * 0.66), (b, -h * 0.60), (b, -b), (w * 0.44, -b), (w * 0.5, -e), (w * 0.5, e), (w * 0.44, b), (b, b), (b, t * 0.86), (e, t), (-e, t), (-b, t * 0.86), (-b, b), (-w * 0.44, b), (-w * 0.5, e), (-w * 0.5, -e), (-w * 0.44, -b), (-b, -b)]
    c = np.asarray(p) + DOWN * (t + 0.010) + o * 0.003; plaque(pc, c, o, UP, q, 0.0058, W); pc.bead(c + o * 0.0030, o, b * 0.9, 0.0025, W, "plain", tag="cross"); pc.torus(np.asarray(p) + DOWN * 0.004 + o * 0.003, np.cross(UP, o), 0.0055, 0.0016, W, seg=10, ring=5, tag="ring")


def slab(pc, p, S, O, U, hs, ho, hu, mat, W, cell=None, sc=None):
    """a box with flat faces: middle p, axes S (across), O (outward), U (up), half sizes. cell: page edges of the trim sheet on every face"""
    ax = [np.asarray(S), np.asarray(O), np.asarray(U)]; h = [hs, ho, hu]
    for i in range(3):
        j, k = (i + 1) % 3, (i + 2) % 3
        if ax[j] is ax[2] or j == 2:
            j, k = k, j
        for s in (1, -1):
            q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; X = np.array([np.asarray(p) + ax[i] * h[i] * s + ax[j] * h[j] * a + ax[k] * h[k] * b for a, b in q]); n = np.cross(X[1] - X[0], X[2] - X[0]); f = (0, 1, 2, 3) if n @ ax[i] * s > 0 else (3, 2, 1, 0)
            if cell:
                x0, y0 = CELL[cell]; uv = np.array([(x0 + 0.125 + 0.11 * b, y0 + 0.125 + 0.11 * a) for a, b in q])       # lines run upward
            else:
                uv = np.array([(a * h[j], b * h[k]) for a, b in q]) * tile(mat) + [0.13 * i + 0.3 * s, 0.21 * i]
            pc.add(X, [f], uv, mat if not cell else "fit", W, smooth=False, tag="book")


def hang(th, z, clear, side_w=1.0):
    """points hanging along the robe's skirt at angles th, heights z, clear metres outside its folds, with the skirt's weights"""
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); q = np.linspace(-9, 9, 7); r = np.max([skirt_r(th + d, np.maximum(z, 0.2)) for d in q], 0) + 0.010 + clear; return pol(th, z, r), radial(th), skirt_w(th, z)


def waist():
    pc = Piece("f_waist_cleric"); pc.trim = "fit"; T = np.arange(0, 360, 2.0 if not FAST else 3.0) - 180
    base = np.max([np.maximum(hipR(T, np.full(len(T), z)), TR(T, np.full(len(T), z))) for z in (1.16, 1.185, 1.21)], 0); base = np.maximum(gaussian_filter1d(base, 3, mode="wrap"), base); base = gaussian_filter1d(base, 2, mode="wrap") + 0.0275
    rr = lambda t: np.interp(((np.asarray(t, float) + 180) % 360) - 180, np.append(T, 180), np.append(base, base[0])); H = lambda t, z: hipW(np.atleast_1d(np.asarray(t, float)), np.atleast_1d(np.asarray(z, float)))
    for z, d, k in ((1.1965, 0.0, 0), (1.1745, 0.0015, 1)):          # two turns of rope
        zz = z + 0.0022 * np.sin(np.radians(3 * T + 40 * k)); pc.ribbon(pol(T, zz, base + d), radial(T), H(T, zz), 0.0225, 0.0215, "rope", closed=True, seg=10, tag="rope")

    def at(t, z=BELT, out=0.012):
        return pol(np.array([float(t)]), np.array([z]), np.array([float(rr(t)) + out]))[0], radial(np.array([float(t)]))[0], H(t, z)[0]
    KN = 33.0; p, o, w = at(KN); s = np.cross(UP, o)                 # the knot: two crossing loops over the turns
    for i, (tilt, R, out) in enumerate(((0.55, 0.0150, 0.003), (-0.70, 0.0140, 0.009), (1.45, 0.0110, 0.014))):
        a = np.arange(22) / 22 * 2 * np.pi; u1 = s * np.cos(tilt) + UP * np.sin(tilt); u2 = np.cross(o, u1); L = p + o * out + u1 * (np.cos(a) * R * 1.35)[:, None] + u2 * (np.sin(a) * R * 0.85)[:, None] + o * (0.0060 * np.cos(2 * a))[:, None]; pc.ribbon(L, unit(L - p + o * 0.01), w, 0.0165, 0.0160, "rope", closed=True, seg=8, tag="knot")

    def cord(th0, z0, th1, z1, width, row, clear, n=26, start=None, wob=0.0, seg=8):
        u = np.linspace(0, 1, n); t = th0 + (th1 - th0) * u + wob * np.sin(u * 5.0); z = z0 + (z1 - z0) * u; P, O, W = hang(t, z, clear); k = sstep(0.0, 0.22, u)[:, None]; r0 = at(th0, z0, 0.012)[0]; r = np.linalg.norm((r0 - [0, float(cy(z0)), 0])[:2]); q = pol(t, z, np.maximum(np.hypot(P[:, 0], P[:, 1] - cy(z)), 0) * 1.0); rad = np.hypot(q[:, 0], q[:, 1] - cy(z)); rad = np.maximum(rad, np.interp(u, [0, 0.12, 0.3], [r, r - 0.004, 0])); rad = gaussian_filter1d(rad, 1.2, mode="nearest"); P = pol(t, z, rad); W = H(t, np.clip(z, WZ[0], WZ[-1])) * (1 - k) + W * k
        pc.ribbon(P, O, W, width, width * 0.95, row, seg=seg, tag="hanging"); return P[-1], O[-1], W[-1]
    q, o, w = cord(KN + 1, 1.172, 27, 0.700, 0.0195, "rope", 0.012, n=34 if not FAST else 24); pc.tassel(q + UP * 0.012, DOWN, 0.080, 0.0145, w, RNG)
    q, o, w = cord(KN + 7, 1.170, 34, 0.840, 0.0085, "rope", 0.008); pc.bead(q + DOWN * 0.008, DOWN, 0.0060, 0.0070, w, "plain"); pc.bead(q + DOWN * 0.036, UP, 0.0085, 0.024, w, "plain", seg=8, rows=6, drop=0.8, tag="charm")

    # ---- slanting leather strap that carries the book
    zs = lambda t: 1.125 - 0.040 * np.sin(np.radians(t)); Q = np.arange(0, 360, 3.0) - 180; z = zs(Q); r = np.max([skirt_r(Q + d, z + e) for d in (-6, 0, 6) for e in (-0.012, 0.012)], 0) + 0.0145; r = gaussian_filter1d(np.maximum(r, gaussian_filter1d(r, 4, mode="wrap")), 2, mode="wrap")
    k = sstep(1.13, 1.17, z); r = r * (1 - k) + np.maximum(r, rr(Q) + 0.013) * k; pc.ribbon(pol(Q, z, r), radial(Q), H(Q, z), 0.0220, 0.0042, "strap", closed=True, flat=True, tag="book_strap"); rs = lambda t: float(np.interp(t, Q, r))

    # ---- rosaries: beads on a line over the rope
    def beads(P, O, W, r=0.0092, step=0.0190):
        L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); a, b, c = spaced(P, L / max(1, round(L / step)), O, W)
        for x, y, w in zip(a, b, c):
            pc.bead(x, UP, r, r * 0.95, w, "amber", seg=8, rows=5, tag="bead")

    def over_rope(t):
        """from behind the rope over its two turns"""
        a = [at(t, z, d) for z, d in ((1.205, 0.012), (1.196, 0.0200), (1.180, 0.0215), (1.166, 0.0205))]; return tuple(np.array([x[i] for x in a]) for i in range(3))

    def line(t, z, clear):
        t, z = np.asarray(t, float), np.asarray(z, float); P, O, W = hang(t, z, clear); k = sstep(1.165, 1.06, z)[:, None]; return P, O, H(t, np.clip(z, WZ[0], WZ[-1])) * (1 - k) + W * k
    A = over_rope(-35.0); n = 26; u = np.linspace(0, 1, n); B_ = line(-35.0 + 7 * u, 1.150 - 0.275 * u, 0.0125); J = [np.vstack([x, y]) for x, y in zip(A, B_)]; beads(*J); q, w = J[0][-1], J[2][-1]
    pc.ribbon(np.array([q + DOWN * 0.030 * k for k in np.linspace(0, 1, 5)]), J[1][-1], w, 0.0032, 0.0032, "plain", seg=5, tag="wire"); pc.bead(q + DOWN * 0.016, DOWN, 0.0050, 0.0060, w, "plain"); cross(pc, q + DOWN * 0.030, J[1][-1], w, 0.066, 0.036)
    A = over_rope(-46.0); n = 60; u = np.linspace(0, 1, n); t = np.interp(u, [0, 0.30, 0.47, 0.53, 0.75, 1], [-46, -50, -60, -64, -82, -92]); z = np.interp(u, [0, 0.30, 0.47, 0.53, 0.75, 1], [1.150, 0.955, 0.825, 0.825, 0.960, 1.180]); t, z = gaussian_filter1d(t, 2.0, mode="nearest"), gaussian_filter1d(z, 2.0, mode="nearest"); B_ = line(t, z, 0.0100); J = [np.vstack([x, y]) for x, y in zip(A, B_)]; beads(*J)
    i = 4 + n // 2; q, o, w = J[0][i], J[1][i], J[2][i]; pc.bead(q + DOWN * 0.019, UP, 0.0082, 0.0080, w, "amber"); pc.bead(q + DOWN * 0.034, UP, 0.0062, 0.0085, w, "amber"); cross(pc, q + DOWN * 0.040, o, w, 0.084, 0.046, 0.0060)

    # ---- two scrolls on her right hip
    for th, z, tw in ((-70, 1.052, 0.0), (-71, 0.990, 0.06)):
        r = float(np.max([skirt_r(th + d, z + e) for d in (-22, -10, 0, 10, 22) for e in (-0.03, 0, 0.03)])) + 0.032; p = pol(np.array([float(th)]), np.array([z]), np.array([r]))[0]; o = radial(np.array([float(th)]))[0]; s = np.cross(UP, o); w = H(th, z)[0] * 0.6 + skirt_w(np.array([float(th)]), np.array([0.92]))[0] * 0.4; ax = unit(s + UP * 0.26 + o * tw); scroll(pc, p, ax, w, 0.175, 0.0255, ties=0)
        a = np.arange(28) / 28 * 2 * np.pi; n1 = unit(np.cross(ax, UP)); n2 = np.cross(ax, n1); d = n1 * np.cos(a)[:, None] + n2 * np.sin(a)[:, None]; pc.ribbon(p - ax * 0.012 + d * 0.0268, d, w, 0.036, 0.0036, "strap", closed=True, flat=True, tag="scroll_tie")
        P0 = p - ax * 0.012 + d[7 if d[7][2] > 0 else 21] * 0.026
        if tw == 0.0:
            a0 = at(-66, 1.205, 0.014); a1 = at(-66, 1.168, 0.016); L = np.array([a0[0], (a0[0] + a1[0]) / 2 + o * 0.006, a1[0], a1[0] * 0.5 + P0 * 0.5 + o * 0.003, P0]); pc.ribbon(resample(L, 14)[0], o, np.linspace(a0[2], w, 14), 0.020, 0.0038, "strap", flat=True, tag="scroll_strap")

    # ---- the book in its leather satchel cover on her left hip: pages to the front
    th = 80.0; zc = 0.985; o = radial(np.array([th]))[0]; rl = [float(np.max([skirt_r(th + d, zc + e) for d in (-12, -6, 0, 6, 12)])) for e in (-0.09, 0.09)]; r = max(np.mean(rl), float(skirt_r(th, zc))) + 0.029; c = pol(np.array([th]), np.array([zc]), np.array([r]))[0]; S = np.cross(UP, o); U = unit(UP + S * 0.05 - o * (rl[0] - rl[1]) / 0.18); S = unit(np.cross(U, o)); o = np.cross(S, U); w = H(th, 1.10)[0] * 0.55 + skirt_w(np.array([th]), np.array([0.92]))[0] * 0.45
    f = S if S[1] < 0 else -S; hs, ho, hu = 0.066, 0.027, 0.098
    slab(pc, c - f * 0.004, f, o, U, hs - 0.002, ho - 0.004, hu - 0.007, "fit", w, cell="lace")
    for d in (1, -1):
        slab(pc, c + o * d * ho, f, o, U, hs, 0.0032, hu, "leather", w)
    slab(pc, c - f * (hs - 0.0010), f, o, U, 0.0034, ho, hu, "leather", w)
    for k in (-0.6, 0.0, 0.6):                                     # raised bands on the spine
        L = np.array([c - f * (hs + 0.003) + o * x + U * hu * k for x in np.linspace(-ho, ho, 6)]); pc.ribbon(L, -f, w, 0.007, 0.004, "strap", seg=6, tag="spine")
    x = np.linspace(-1, 1, 13); arc = np.array([(-ho - 0.004, hu * 0.55), (-ho - 0.006, hu + 0.002), (-ho * 0.5, hu + 0.009), (0, hu + 0.011), (ho * 0.5, hu + 0.009), (ho + 0.007, hu + 0.002), (ho + 0.0085, hu * 0.7), (ho + 0.0085, hu * 0.40), (ho + 0.0080, hu * 0.16)]); G = np.stack([[c + f * hs * 1.03 * a * (1 if i < 7 else (0.985 if i == 7 else 0.86)) + o * q[0] + U * (q[1] - (0.0 if i < 8 else -0.010 * a * a)) for a in x] for i, q in enumerate(arc)])
    fl = Cloth("flap", G, np.dstack([np.broadcast_to(x * hs * 2, G.shape[:2]), np.broadcast_to(np.linspace(0, 0.2, 9)[:, None] * 2, G.shape[:2])]), "leather", np.broadcast_to(w, G.shape[:2] + (NB,)).copy()); fl.N = unit(np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))); fl.N = fl.N if (fl.N[-1] @ o).mean() > 0 else -fl.N; plate(pc, fl, 0.0030, "strap", 0.0050)
    L = np.array([c + o * a + U * b for a, b in ((0, hu + 0.0135), (ho + 0.010, hu + 0.003), (ho + 0.0125, hu * 0.5), (ho + 0.0120, 0), (ho + 0.0095, -hu * 0.35), (ho + 0.0090, -hu * 0.75), (ho + 0.014, -hu * 1.18))]); L = resample(L, 26)[0]; pc.ribbon(L, unit(np.gradient(L, axis=0)[:, [0]] * 0 + o + U * np.linspace(0.9, -0.05, 26)[:, None] ** 3), w, 0.0185, 0.0038, "strap", flat=True, tag="book_closing", taper=[1] * 12 + [0.5]); buckle(pc, c + o * (ho + 0.0125) - U * 0.006, o, U, w, 0.024)
    for k, t in ((1, 57.0), (-1, 97.0)):                            # two hangers over the rope
        a0, a1, a2 = at(t, 1.203, 0.000), at(t, 1.188, 0.0150), at(t, 1.165, 0.0135); e = c + f * k * hs * 0.72 + U * (hu + 0.008) + o * 0.002; L = resample(np.array([a0[0] + UP * 0.008, a1[0] + UP * 0.018, a1[0], a2[0], (a2[0] + e) / 2 + o * 0.002, e]), 20)[0]; pc.ribbon(L, unit(o + a1[1]), np.linspace(a0[2], w, 20), 0.0185, 0.0040, "strap", flat=True, tag="hanger"); buckle(pc, L[14] + o * 0.003, unit(o + a1[1]), L[15] - L[13], np.linspace(a0[2], w, 20)[14], 0.0205)

    # ---- reliquary on a cord
    q, o, w = cord(50, 1.168, 45, 0.815, 0.0060, "cord", 0.006, wob=1.0); cord(56, 1.168, 45.6, 0.815, 0.0060, "cord", 0.006); o = unit(o * [1, 1, 0]); hx, hz = 0.026, 0.036; t = np.radians(np.linspace(0, 180, 11)); ol = np.vstack([[(0, -hz * 1.42), (hx * 0.92, -hz)], [(hx, -hz * 0.94)], np.column_stack([hx * np.cos(t), hz * 0.35 + hx * 1.12 * np.sin(t)]), [(-hx, -hz * 0.94), (-hx * 0.92, -hz)]]); c = q + DOWN * (hz * 0.35 + hx * 1.12 + 0.013) + o * 0.010
    plaque(pc, c, o, UP, ol, 0.017, w, "link", 0.0045)
    pc.bead(c + DOWN * hz * 1.52, DOWN, 0.0048, 0.0060, w, "plain"); pc.torus(c + UP * (hz * 0.35 + hx * 1.12 + 0.005), np.cross(UP, o), 0.0075, 0.0018, w, seg=12, ring=5)
    return pc


# ================================================================ BACK
def back():
    pc = Piece("f_back_cleric"); pc.trim = "fit"
    c = short_cape("cape", length=lambda t: 0.345 + 0.030 * np.exp(-((((t + 180) % 360) - 180) / 45.0) ** 2) - 0.02 * np.exp(-((abs(((t + 180) % 360) - 180) - 180) / 40.0) ** 2), th0=37.0, th1=323.0, lift=0.022, over=0.005, mat="redcloth", folds=11, fold=0.007, flare=0.14, nv=46, nu=190, beside=(0.30, 0.17, 0.32))
    top = _BV[True]; ay = {s: arm_tools(s)[0] for s in (1, -1)}
    for k in range(3):                                             # the builder smooths the cloth over the arm down into it near the end: lift it back on top
        c.P = smooth_grid(c.P, 2) if k else c.P
        for i in np.ndindex(c.P.shape[:2]):
            x, y, z = c.P[i]; e = abs(y - float(ay[1 if x > 0 else -1](abs(x)))) if abs(x) > 0.15 else 1.0
            if e < 0.060:
                h = top.ray_cast(Vector((x, y, 1.72)), Vector(DOWN), 0.4)
                if h[0] is not None and h[0].z > 1.45:
                    c.P[i][2] = max(z, h[0].z + 0.030 * (1 - 0.5 * sstep(0.040, 0.060, e)))

    q = c.P.reshape(-1, 3)
    for _ in range(4):                                             # and out of the arm where it falls beside it
        d, n, _q = B.signed(top, q, 0.09); q = q + n * np.clip(0.017 + 0.013 * sstep(0.19, 0.25, np.abs(q[:, 0])) - d, 0, 0.03)[:, None] * (np.abs(q[:, :1]) > 0.13)
    c.P = q.reshape(c.P.shape)
    # weights: what lies on the arm goes with it, what hangs in front and behind stays with the chest, by the distance from the arm (the builder's
    # smoothing by angle leaves the end over the arm half with the chest: it stood out as a wing when the arm came down)
    x = np.abs(c.P[..., 0]); L = c.P[..., 0] > 0; az = arm_tools(1)[1]; dist = np.hypot(c.P[..., 1] - np.where(L, ay[1](x), ay[-1](x)), c.P[..., 2] - az(x)); a = ((1 - 0.80 * sstep(0.080, 0.185, dist)) * sstep(0.135, 0.215, x))[..., None]
    base = drop_arms(body.weights(q).reshape(c.P.shape[:2] + (NB,)), sstep(0.10, 0.17, x)); c.W = smooth_grid(base * (1 - a) + a * np.where(L[..., None], bone(LeftArm=1.0), bone(RightArm=1.0)), 6)

    def trim(p):
        b = hem_band(p, c, "hem", 0.042, "g_band", "goldband", lift=0.0024); ragged_hem(p, b, "hem", 0.009, 0.006, 0.06, seed=4)
        for w in ("e0", "e1"):
            hem_band(p, c, w, 0.036, "g_band", "goldband", lift=0.0032); q, n, W = edge_of(c, w)[:3]; p.ribbon(q, n, W, 0.006, 0.005, "g_band", "goldband", seg=6, tag="cape_edge")
    CLOTHS.append((pc, c, trim))
    g = cowl(pc, back=0.205, side=0.105, front=0.075, thick=0.040, lift=0.030, wrinkles=3, mat="redcloth")
    for j, (tag, _s, _n) in enumerate(pc.tag):
        if tag.startswith("cowl"):
            pc.w[j] = drop_arms(pc.w[j], 0.85)                       # the hood lies still when the arms move
            if tag == "cowl":                                       # its outer rim goes steeply under the cape, or the two cut each other in a saw edge
                q = pc.v[j].reshape(g.P.shape[0], -1, 3); m = np.concatenate([g.N, g.N[:, :1]], 1)[:, :q.shape[1]]; q[0] -= m[0] * 0.024; q[1] -= m[1] * 0.012; q[2] -= m[2] * 0.004
    i = g.P.shape[0] - 3; t = ((g.th[0] + 180) % 360) - 180; o = np.argsort((g.th[0] % 360)); o = o[(np.abs(t[o]) > 92)]
    pc.ribbon(g.P[i][o] + g.N[i][o] * 0.0020, g.N[i][o], g.W[i][o], 0.020, 0.0040, "g_band", "goldband", flat=True, tag="hood_edge"); return pc


# ================================================================ FEET
def feet(sg):
    pc = Piece("f_feet_cleric." + ("L" if sg > 0 else "R")); pc.trim = "fit"
    crease = lambda V, N: 0.0022 * np.sin(150 * V[:, 2] + 3 * V[:, 0] * 20) * sstep(0.10, 0.14, V[:, 2]) + 0.0016 * np.sin(170 * V[:, 1] + 40 * V[:, 0]) * sstep(0.11, 0.05, V[:, 2]) * sstep(-0.20, -0.16, V[:, 1]) * sstep(-0.06, -0.10, V[:, 1]) * sstep(0.02, 0.05, V[:, 2])
    V, N, F = boot(pc, sg, 0.290, "leather", "leather2", lift=0.0060, extra=crease)
    for q in pc.v[-2:]:                                            # the sole a little lower: the skin came through it
        q[:, 2] = np.where(q[:, 2] < 0.004, q[:, 2] - 0.006, q[:, 2])
    bv = BVHTree.FromPolygons(V.tolist(), [tuple(int(i) for i in f) for f in F]); m = np.abs(V[:, 2] - 0.17) < 0.02; cx, cyy = V[m, 0].mean(), V[m, 1].mean()

    def lay(P, D, width=0.0062, closed=False):
        p, n = [], []
        for a, d in zip(P, D):
            h = bv.ray_cast(Vector(a), Vector(d))
            if h[0] is not None:
                p.append(np.array(h[0]) - np.asarray(d) * 0.0022); n.append(-np.asarray(d))
        p = np.array(p); p = np.column_stack([gaussian_filter1d(p[:, i], 0.8, mode="nearest") for i in range(3)]); pc.ribbon(p, np.array(n), body.weights(p), width, 0.0046, "cord", seg=6, tag="lace"); return p
    turns = 6.0; a = np.linspace(0, 2 * np.pi * turns, int(turns * (30 if not FAST else 20))); z = 0.140 + 0.128 * a / a[-1] + 0.005 * np.sin(a + 0.6) + 0.003 * np.sin(2 * a + 1); d = np.column_stack([np.sin(a), -np.cos(a), 0 * a]); o = np.column_stack([np.full(len(a), cx), np.full(len(a), cyy), z]); L = lay(o + d * 0.14, -d)
    for k in (1, -1):                                               # crossed over the instep
        for y0, y1 in ((-0.080, -0.118), (-0.104, -0.146)):
            u = np.linspace(-1, 1, 15); X = cx + sg * 0.012 + k * 0.040 * u; Y = np.interp(u, [-1, 1], [y0, y1]); P = np.column_stack([X, Y, np.full(15, 0.20)]); lay(P, np.tile([0, 0.25, -0.968], (15, 1)))
    e = L[-1]; out = unit(np.array([e[0] - cx, e[1] - cyy, 0])); w = body.weights(e[None])[0]
    for k in (1, -1):                                               # loose ends of the lace
        u = np.linspace(0, 1, 7)[:, None]; pc.ribbon(e + out * (0.004 + 0.012 * np.sin(u * 2)) + np.cross(UP, out) * k * 0.012 * u + DOWN * 0.045 * u ** 1.5, out, w, 0.0058, 0.0046, "cord", seg=6, tag="lace_end")
    q = np.array(loops(F)[0]); p = V[q]; o = np.argsort(np.arctan2(p[:, 0] - cx, p[:, 1] - cyy)); p = p[o]
    if p[:, 2].mean() > 0.2:
        n = unit((p - [cx, cyy, 0]) * [1, 1, 0]); pc.ribbon(p + n * 0.0005, n, body.weights(p), 0.009, 0.005, "strap", closed=True, tag="boot_top")
    return pc


leg_sheet()
run("cleric", [("legs", legs), ("chest", chest), ("waist", waist), ("back", back), ("feet", feet)], ["robe", "redcloth", "tabard", "goldband", "fit", "leather", "leather2", "paper", "legcloth"])
