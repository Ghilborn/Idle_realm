"""Female alchemist: brass half mask with goggle (head); leather coat top with standing collar, scarf, riveted yoke, apron bib and bandolier with vials
(chest); belts with flask, mortar and satchels (waist); long split coat skirt, torn apron and trousers (legs); gauntlets (hands); buckled boots (feet).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/alchemist.py -- [--fast] [--nosolve] [--only=chest,legs]

Sheets: alchemist_tex.py. The straps, belts and vials are laid on the finished clothes by raycast (Surf), so build all slots in one process."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
from scipy.interpolate import CubicSpline

TILE.update({"green": 0.28, "brown": 0.42, "sole": 0.4, "trou": 0.25, "scarfc": 0.25, "brass": 0.4, "coat": 1.0, "apron": 1.0, "atrim": 1.0})
Q = 1.0 if not FAST else 0.62
NN = lambda n: max(5, int(round(n * Q)))
PCS = {}


def piece(slot, sg=None):
    pc = Piece(f"f_{slot}_alchemist" + ("" if sg is None else (".L" if sg > 0 else ".R"))); pc.trim = "atrim"
    if sg is None:
        PCS[slot] = pc
    return pc


# ================================================================ laying things on finished clothes
class Surf:
    """the outside of finished pieces: ray hits and the weights lying there"""

    def __init__(self, pcs, skip=()):
        V, F, W, k = [], [], [], 0
        for pc in pcs:
            v = np.vstack(pc.v); w = np.vstack(pc.w); ok = np.ones(len(v), bool)
            for tag, a, n in pc.tag:
                if any(s in tag for s in skip):
                    ok[a:a + n] = False
            F += [tuple(i + k for i in f) for f in pc.f if ok[f[0]]]; V.append(v); W.append(w); k += len(v)
        self.V, self.W = np.vstack(V), np.vstack(W); self.bv = BVHTree.FromPolygons(self.V.tolist(), F); used = np.unique(np.concatenate([np.array(f) for f in F]))
        self.kd = KDTree(len(used)); [self.kd.insert(self.V[i], int(i)) for i in used]; self.kd.balance()

    def cast(self, O, D, far=0.4):
        """from outside in toward O: distance along D from O (nan = nothing) and the normal"""
        r = np.full(len(O), np.nan); N = np.array(D, float)
        for i, (o, d) in enumerate(zip(O, D)):
            h = self.bv.ray_cast(Vector(o + d * far), Vector(-d), far)
            if h[0] is not None:
                r[i] = (np.array(h[0]) - o) @ d; n = np.array(h[1]); N[i] = n if n @ d > 0 else -n
        return r, N

    def weights(self, P, k=5):
        return np.array([self.W[[x[1] for x in self.kd.find_n(Vector(p), k)]].mean(0) for p in P])


BODY_O = lambda P: np.column_stack([P[:, 0] * 0.55, cy(np.minimum(P[:, 2], 1.46)), np.minimum(P[:, 2], 1.46)])


def lay(S, ctrl, width=0.03, lift=0.003, closed=False, step=0.012, origin=BODY_O, flat=2.0, w1=None):
    """a taut path over the clothes through rough points: P, outward, W"""
    c = np.asarray(ctrl, float); c = np.vstack([c, c[:1]]) if closed else c; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    f = CubicSpline(s, c, bc_type="periodic") if closed else PchipInterpolator(s, c); n = max(8, int(s[-1] / (step / Q))); X = f(np.linspace(0, s[-1], n, endpoint=not closed)); md = "wrap" if closed else "nearest"
    O = origin(X); D = unit(X - O); T = unit(np.roll(X, -1, 0) - np.roll(X, 1, 0)) if closed else unit(np.gradient(X, axis=0)); B_ = unit(np.cross(T, D)); r = np.full(n, -9.0); N = np.zeros((n, 3))
    for k in (-0.45, 0, 0.45):
        h, m = S.cast(O + B_ * width * k, D); r = np.fmax(r, h); N += m
    bad = r < 0; r[bad] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), r[~bad]); g = gaussian_filter1d(np.maximum(gaussian_filter1d(r, flat * 1.5, mode=md), r), flat, mode=md); r = np.maximum(g, r - 0.0015)
    N = unit(gaussian_filter1d(unit(N) + 0.6 * D, 2.0, axis=0, mode=md)); P = O + D * r[:, None] + N * lift; W = S.weights(P) if w1 is None else np.broadcast_to(w1, (n, NB)); W = gaussian_filter1d(W, 1.5, axis=0, mode=md); return P, N, W


def leather(pc, L, width, thick=0.0032, row="strap", closed=False, tag="strap", taper=None):
    pc.ribbon(L[0], L[1], L[2], width, thick, row, flat=True, closed=closed, tag=tag, taper=taper)


POINT = [1] * 10 + [0.9, 0.35]


def sub(c, name, lo, hi, v0, v1, off, mat, uvf, nv, nu):
    """a sheet cut from the solved cloth c between the angles lo(z), hi(z) and rows v0(a) .. v1, lying off outside it"""
    z0, z1 = c.z[0, 0], c.z[-1, 0]; a = np.linspace(0, 1, NN(nu)); t = np.linspace(0, 1, NN(nv)); A, T_ = np.meshgrid(a, t); zb = np.array([v0(x) if callable(v0) else v0 for x in a]); Z = zb[None] + (v1 - zb[None]) * T_; TT = lo(Z) + (hi(Z) - lo(Z)) * A
    FV = (Z - z0) / (z1 - z0) * (c.P.shape[0] - 1); FU = (TT + 180) / 360 * (c.P.shape[1] - 1); N = unit(c.at(FV, FU, c.normals(out_pol))); o = off(TT, Z) if callable(off) else off
    P = c.at(FV, FU) + N * (np.broadcast_to(o, Z.shape))[..., None]; W = c.at(FV, FU, c.W); k = Cloth(name, P, uvf(TT, Z), mat, W); k.th, k.z = TT, Z; k.N = N; return k


UVC = lambda T_, Z: np.dstack([T_ / 360 + 0.5, (Z - 0.10) / 1.60])
UVA = lambda T_, Z: np.dstack([T_ / 150 + 0.5, (Z - 0.60) / 0.94])


def edging(pc, c, which, width=0.008, height=0.0045, row="cord", inset=0.0):
    p, n, w, d, _u, _q, _g = edge_of(c, which); m = max(8, int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / (0.012 / Q))); p, n, w = resample(p + n * 0.0006 - d * inset, m, n, w); pc.ribbon(p, n, w, width, height, row, tag="edging", flat=row != "cord")


# ---------------------------------------------------------------- vials, flasks, bowls: turned shapes with a painted cell of the trim sheet
CELLS = {"pale": (0, 0.5), "amber": (0.25, 0.5), "rust": (0.5, 0.5), "green": (0.75, 0.5), "sand": (0, 0.75), "clear": (0.25, 0.75), "mortar": (0.5, 0.75)}


def turned(pc, p, axis, prof, W, cell, seg=12, squash=1.0, out=None, tag="turned"):
    """prof: rows (distance along axis, radius, v 0..1 in the cell)"""
    o = unit(axis); n = np.array([0, -1.0, 0]) if out is None else np.asarray(out, float); n = unit(n - (n @ o) * o); s = np.cross(o, n); seg = max(8, int(seg * (0.8 if FAST else 1))); a = np.arange(seg + 1) / seg * 2 * np.pi; pr = np.asarray(prof, float); x, y = CELLS[cell]
    P = np.asarray(p, float) + o * pr[:, :1, None] + (s * np.cos(a)[:, None] + n * (np.sin(a) * squash)[:, None])[None] * pr[:, 1:2, None]; U = np.dstack([np.broadcast_to(x + 0.003 + 0.244 * a / (2 * np.pi), P.shape[:2]), np.broadcast_to((y + 0.003 + 0.244 * pr[:, 2])[:, None], P.shape[:2])])
    c = Cloth(tag, P, U, "atrim", np.broadcast_to(W, P.shape[:2] + (NB,))); pc.cloth(c)


def vial(pc, p, axis, W, cell, L=0.078, r=0.0112, out=None):
    """corked test tube standing on p along axis"""
    turned(pc, p, axis, [(0, 0.0004, 0.0), (0.025 * L, 0.58 * r, 0.03), (0.075 * L, 0.88 * r, 0.07), (0.15 * L, r, 0.13), (0.72 * L, r, 0.66), (0.77 * L, 0.78 * r, 0.71), (0.80 * L, 0.98 * r, 0.76), (0.835 * L, 0.98 * r, 0.795), (0.835 * L, 0.74 * r, 0.81), (0.99 * L, 0.84 * r, 0.93), (L, 0.70 * r, 0.96), (L, 0.0004, 1.0)], W, cell, 10, 1.0, out, "vial")


def loop_on(pc, p, axis, out, W, r, width=0.017):
    """leather loop holding a vial of radius r with its middle at p"""
    o = unit(out - (out @ axis) * axis); s = np.cross(axis, o); a = np.linspace(-115, 115, 11); a = np.radians(a); d = o[None] * np.cos(a)[:, None] + s[None] * np.sin(a)[:, None]; P = p + d * (r + 0.0014); P[0] -= o * r * 0.6; P[-1] -= o * r * 0.6; pc.ribbon(P, d, W, width, 0.0026, "strap", flat=True, tag="loop", seg=6)


# ================================================================ LEGS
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


def drape_weights(R, W0, z0, z1, slack, clips={"Run_03": 1.0, "Running": 1.0, "Walking": 2.0}, nv=34, nu=72, margin=0.010, lam=0.2, free=(1.05, 0.98), iters=40, stiff=0.6, grav=0.0025, hard=300.0, its=1200, back=0.3, calm=0.0, cut=None, store=None):
    """R(th, z) radius, W0(th, z) start weights. Drapes a coarse skirt over the running legs (rest lengths of the cloth are slack(z) times the smooth ones round the body: the folds),
    cut(T, Z) -> True where the cloth to the next angle is slit open. Then finds for every point the leg and hip weights that come nearest to it in all frames. Returns W(th, z)"""
    th = (np.arange(nu) + 0.5) / nu * 360 - 180; zs = np.linspace(z0, z1, nv); Z, T = np.meshgrid(zs, th, indexing="ij"); P = pol(T, Z, R(T, Z)); w0 = W0(T, Z); n = nv * nu
    if store and os.path.exists(store):
        q = np.load(store)
        if q["P"].shape == P.shape and np.abs(q["P"] - P).max() < 1e-6:
            log("skirt weights from", store); return _wfun(q["W"].astype(float).reshape(nv, nu, NB), zs, th)
    mg = margin(Z) if callable(margin) else np.full((nv, nu), float(margin))       # clearance to the skin: more where a boot is worn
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
                    d, N, _ = B.signed(bv[k % cyc], X.reshape(-1, 3), 0.07); X = X + (N * np.clip(mg.ravel() - d, 0, 0.03)[:, None]).reshape(P.shape) * (1 - 0.5 * pin)
                    X = X + post * (np.clip(0.055 + mg - ((X - C) * post).sum(2), 0, 0.05) * calf)[..., None]
                    for i, j in zip(*np.nonzero(own)):
                        e = X[i, j] - C[i, j]; q = np.linalg.norm(e); e = e / max(q, 1e-6); h = bv[k % cyc].ray_cast(Vector(C[i, j]), Vector(e), 0.25)
                        if h[0] is not None and q < h[3] + mg[i, j]:
                            X[i, j] = C[i, j] + e * (h[3] + mg[i, j])
            if k >= cyc // 2:
                tg.append(X.copy()); Ms.append(M); d, N, _ = B.signed(bv[k % cyc], X.reshape(-1, 3), 0.07); n_ = Cloth("", X, None, "", wrap=True).normals(); n_ = n_ * np.sign((n_ * (X - X.mean(1, keepdims=True))).sum()); ct.append((d < mg.ravel() + 0.012) & ((N * n_.reshape(-1, 3)).sum(1) > 0)); nm.append(n_.reshape(-1, 3))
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


_sz, _st = np.arange(0.24, 1.221, 0.02), np.arange(-180, 180, 3.0)
_ct = slim_table(_sz, _st, lambda z: float(np.interp(z, [0.27, 0.50, 0.62, 0.95, 1.06, 1.12, 1.19], [0.0170, 0.0180, 0.0140, 0.0120, 0.0120, 0.0115, 0.0085])), lambda z: 0.008 * float(np.clip((0.95 - z) / 0.7, 0, 1)))
_ct = _ct + 0.015 * sstep(0.80, 0.52, _sz)[:, None] * np.exp(-((np.abs(_st) - 152) / 34) ** 2)[None]      # room behind the calves for the boots
coat_r = ring_interp(_ct, _sz, _st)                                 # the coat's smooth surface: close over hips and thighs, then straight down


def coat_sheet():
    """one sheet from the middle of the back round to it: the coat's halves and the apron are cut from it"""
    th = np.linspace(-180, 180, 145 if not FAST else 121); z = np.linspace(0.272, 1.188, 62 if not FAST else 44); Z, T_ = np.meshgrid(z, th, indexing="ij"); a = np.radians(T_); fr = FRONT(T_)
    A = 0.0185 * sstep(1.06, 0.28, Z) ** 0.9 * (1 - 0.85 * fr); r = coat_r(T_, Z) + A * (0.60 * np.cos(9 * a + 0.8 * np.sin(2 * a + 2.0 * Z)) + 0.45 * np.cos(17 * a + 1.1 * np.sin(3 * a - 2 * Z))) + 0.0022 * np.cos(30 * a) * sstep(1.15, 1.09, Z) * sstep(0.88, 1.0, Z) * sstep(100, 140, np.abs(T_))
    P = pol(T_, Z, r)

    def w0(t, z_):
        x = coat_r(t, z_) * np.sin(np.radians(t)); sew = np.sin(np.clip(x / 0.075, -1, 1) * np.pi / 2); front = np.sin(np.clip(x / 0.105, -1, 1) * np.pi / 2); s = sstep(0.72, 0.63, z_); f = np.where(np.abs(t) > 90, sew * (1 - s) + np.sign(t) * s, front)[..., None]
        return (1 + f) / 2 * skirtW(t, z_, 1) + (1 - f) / 2 * skirtW(t, z_, -1)
    ip = lambda xs, ys: (lambda q: np.interp(q, xs, ys)); slit = lambda t, z_: ((np.abs(t) < 32) & (z_ < 0.70)) | ((t > 176) & (z_ < 0.655))          # open in front below the apron, slit behind
    F = drape_weights(coat_r, w0, 0.262, 1.188, ip([0.27, 0.6, 1.0, 1.1], [1.22, 1.15, 1.05, 1.0]), nv=32, margin=lambda q: np.interp(q, [0.27, 0.54, 0.64], [0.034, 0.034, 0.013]), back=0.7, calm=1.5, cut=slit, store=f"{ART}/alchemist/source/coat_weights.npz")
    k = sstep(0.72, 0.64, Z); W = F(T_ * (1 - k) + np.clip(T_, -177.5, 177.5) * k, Z)
    c = Cloth("coat", P, UVC(T_, Z), "coat", W, margin=0.007, weight_fix=0.0, pin_curve=sstep(1.188, 1.06, z)); c.th, c.z = T_, Z; c.on_layers = 0.0045; c.max_off = 0.010; c.sigma = 4.0; c.hidden = True; return c


def _edge():
    """angle of the coat's front edge: it falls in a straight line, a little outward"""
    zs = np.linspace(0.26, 1.20, 48); out = []; t = np.linspace(0, 80, 401)
    for z in zs:
        out.append(np.interp(np.interp(z, [0.27, 1.19], [0.142, 0.112]), coat_r(t, 0 * t + z) * np.sin(np.radians(t)), t))
    out = gaussian_filter1d(np.array(out), 2.0, mode="nearest"); return lambda z: np.interp(z, zs, out)


EDGE = _edge()
Q180 = lambda s: (lambda z: 0 * z + s * 180.0)


def legs():
    pc = piece("legs"); ex0 = run_extra(0.0065, 0.0050, 0.013); ex = lambda V, N: ex0(V, N) + 0.0020 * sstep(0.07, 0.04, np.abs(V[:, 0])) * sstep(0.88, 0.95, V[:, 2]) * sstep(1.06, 1.00, V[:, 2])
    kn = lambda V: 0.0052 * sstep(0.40, 0.50, V[:, 2]) * sstep(0.74, 0.60, V[:, 2]) * (0.55 + 0.45 * np.sin(V[:, 2] * 175 + 2.2 * np.sin(np.arctan2(V[:, 1] + 0.05, np.abs(V[:, 0]) - 0.12)) + 1.0 * np.sign(V[:, 0])))
    luv = lambda V: np.column_stack([(np.arctan2(V[:, 1] - np.interp(V[:, 2], [0.1, 0.6, 1.1], [-0.040, -0.055, -0.075]), -(np.abs(V[:, 0]) - np.interp(V[:, 2], [0.1, 0.6, 1.1], [0.155, 0.119, 0.111]))) / (2 * np.pi) + 0.5) * 0.5, V[:, 2]])
    skin_layer(pc, "trou", lambda V: (np.abs(V[:, 0]) < 0.3) & (V[:, 2] > 0.10) & (V[:, 2] < 1.21) & (body.arm_w < 0.02), [((0, 0, 0.125), (0, 0, -1)), ((0, 0, 1.176), (0, 0, 1))], lift=0.0065, smooth=3, extra=lambda V, N: ex(V, N) + kn(V) - 0.0025 * sstep(0.40, 0.33, V[:, 2]), uv=luv, period=0.5, tag="trousers")
    c = coat_sheet()

    def trim(p):
        m = 0.5 * (c.P[:, 0] + c.P[:, -1]); k = sstep(0.64, 0.70, c.z[:, 0])[:, None]; c.P[:, 0] += (m - c.P[:, 0]) * k; c.P[:, -1] += (m - c.P[:, -1]) * k; m = 0.5 * (c.W[:, 0] + c.W[:, -1]); c.W[:, 0] += (m - c.W[:, 0]) * k; c.W[:, -1] += (m - c.W[:, -1]) * k
        ap = sub(c, "apron", lambda z: 0 * z - 53.0, lambda z: 0 * z + 53.0, lambda a: 0.708 + 0.006 * np.sin(9 * a), 1.186, 0.0, "apron", UVA, 44, 34); p.cloth(ap); ragged_hem(p, ap, "hem", depth=0.044, step=0.006, tear=0.085, seed=5)
        off = lambda T_, Z: 0.0030 + 0.0050 * sstep(1.10, 0.98, Z)
        for s in (1, -1):
            lo, hi = ((lambda z: EDGE(z)), Q180(1)) if s > 0 else (Q180(-1), (lambda z: -EDGE(z))); h = sub(c, f"coat{s}", lo, hi, lambda a: 0.272, 1.186, off, "coat", UVC, 60, 62); p.cloth(h); fe, be = ("e0", "e1") if s > 0 else ("e1", "e0")
            edging(p, h, "hem", 0.011, 0.0055); edging(p, h, fe, 0.010, 0.0055); n = h.P.shape[0]; k = int(n * (0.665 - 0.272) / (1.186 - 0.272)); b = sub(c, "split", lambda z: 0 * z + (174.0 if s > 0 else -180.0), lambda z: 0 * z + (180.0 if s > 0 else -174.0), lambda a: 0.272, 0.668, off, "coat", UVC, 30, 5); edging(p, b, be, 0.009, 0.005)
            a0, a1 = (EDGE(0.88) + 9, 74.0) if s > 0 else (-74.0, -EDGE(0.88) - 9); q = sub(c, "pocket", lambda z: 0 * z + a0, lambda z: 0 * z + a1, lambda a: 0.842 + 0.010 * a * s, 0.965, 0.0115, "coat", lambda T_, Z: np.dstack([T_ / 360 + 0.53, (Z - 0.10) / 1.60 - 0.08]), 12, 12); p.cloth(q); [edging(p, q, e, 0.0052, 0.0036) for e in ("hem", "e0", "e1", "top")]
        top = lay(Surf([p]), [pol(t, 1.176, 0.2) for t in np.arange(-180, 180, 20.0)], 0.018, 0.0016, True, origin=lambda P: np.column_stack([0 * P[:, 0], cy(P[:, 2]), P[:, 2]])); leather(p, top, 0.026, 0.003, "braid", True, "waistband")
    CLOTHS.append((pc, c, trim)); return pc


# ================================================================ CHEST
NC = np.array([0.0, NECK_Y])


def ground(x, y):
    """height of the shoulders or chest under a point beside the neck; off the back of the body: at its edge"""
    for k in range(12):
        z = 1.72
        while z > 1.40:
            h = body.bvh.ray_cast(Vector((x, y, z)), Vector(DOWN), 0.4)
            if h[0] is None:
                break
            if h[1].z > 0.12 and h[0].z < 1.645:
                return h[0].z
            z = h[0].z - 0.001
        x, y = x * 0.95, NECK_Y + (y - NECK_Y) * 0.95
    return 1.56


def neck_pol(t, r, z):
    a = np.radians(t); return np.stack([r * np.sin(a), NECK_Y - r * np.cos(a), z + 0 * a], -1)


def stand_collar(name, tb, tt, rb, rt, zt, sink, power, mat, neck, nv=12, nu=70, uvs=1.0):
    """standing collar open in front: at the base from angle tb round the back to 360 - tb, at the top from tt; rb, rt: radii and zt: height of the top, functions of the angle from the front 0..180"""
    q = np.linspace(-1, 1, NN(nu)); v = np.linspace(0, 1, NN(nv)); B0 = 180 + q * (180 - tb); T1 = 180 + q * (180 - tt); f = lambda t: 180 - np.abs(np.asarray(t) - 180); r0 = rb(f(B0)); p0 = neck_pol(B0, r0, 0); z0 = np.array([ground(x, y) for x, y, _ in p0]) - sink; z0 = gaussian_filter1d(z0, 1.5, mode="nearest")
    V, _ = np.meshgrid(v, q, indexing="ij"); T_ = B0[None] + (T1 - B0)[None] * V; R = r0[None] + (rt(f(T1)) - r0)[None] * V ** power; Z = z0[None] + (zt(f(T1)) - z0)[None] * V; P = neck_pol(T_, R, Z); w = bone(Spine2=1.0)[None, None] * (1 - neck * V[..., None]) + bone(Neck=1.0)[None, None] * neck * V[..., None]
    c = Cloth(name, P, np.dstack([np.radians(T_) * 0.09, Z]) * tile(mat) * uvs, mat, w); n = c.normals(); d = P - np.array([0, NECK_Y, 1.6]); d[..., 2] = 0; c.N = n if (n * d).sum() > 0 else -n; return c


def scarf(pc):
    t = np.linspace(0, 360, NN(72), endpoint=False); f = 180 - np.abs(t - 180); v = np.linspace(0, 1, NN(26)); fr = np.exp(-(f / 32) ** 2); zt = per([0, 40, 90, 180], [1.612, 1.632, 1.645, 1.668])(t); a = np.radians(t)
    def neck_r(z):
        r = []
        for i in range(len(t)):
            d = np.array([np.sin(a[i]), -np.cos(a[i]), 0]); o = np.array([0, NECK_Y, z[i]]); h = body.bvh.ray_cast(Vector(o + d * 0.004), Vector(d), 0.2); r.append(0.055 if h[0] is None else min(0.068, (np.array(h[0]) - o) @ d))
        return gaussian_filter1d(np.array(r), 2, mode="wrap")
    r0 = neck_r(zt) + 0.0055; bk = sstep(60, 130, f); rb = 0.079 + 0.012 * fr - 0.009 * bk; zb = np.array([ground(*neck_pol(x, r, 0)[:2]) for x, r in zip(t, rb)]) + 0.006; zb = gaussian_filter1d(zb, 1.2, mode="wrap"); zm = 0.62 * zt + 0.38 * zb; rm = np.maximum(neck_r(zm) + 0.026 - 0.013 * bk, 0.5 * (r0 + rb) + 0.008 - 0.005 * bk)
    B1_, B2, B3 = (1 - v) ** 2, 2 * v * (1 - v), v ** 2; R = r0[None] * B1_[:, None] + (2 * rm - 0.5 * (r0 + rb))[None] * B2[:, None] + rb[None] * B3[:, None]; Z = zt[None] * B1_[:, None] + (2 * zm - 0.5 * (zt + zb))[None] * B2[:, None] + zb[None] * B3[:, None]
    side = np.where(t < 180, 1.0, -1.0)[None]; ph = 2 * np.pi * (3.3 * v[:, None] - 1.05 * (1 - np.exp(-(f / 45) ** 1.4))[None] + 0.10 * np.sin(2 * a)[None] + 0.12 * side * fr[None]); k = np.sin(np.pi * np.clip(v, 0.02, 0.98))[:, None]; R = R + 0.0078 * pipe(ph) * k
    P = neck_pol(np.broadcast_to(t, R.shape), R, Z); W = body.weights(P.reshape(-1, 3)).reshape(P.shape[:2] + (NB,)); W = drop_arms(W); up = (1 - v)[:, None, None]; W = W * (1 - 0.5 * up) + bone(Neck=1.0) * 0.5 * up; W = smooth_grid(W, 3, wrap=True)
    u = np.arange(len(t) + 1) / len(t) * 2; pc.cloth(Cloth("scarf", P, np.dstack([np.broadcast_to(u, (len(v), len(u))), np.broadcast_to(v[:, None] * 0.55, (len(v), len(u)))]), "scarfc", W, wrap=True))


YX = 0.212                                                         # half width of the shoulder yoke


def yoke():
    """stiff leather over both shoulders: square ends out past the joint, a point in the middle of the back"""
    m = mantle_grid("yoke", length=0.36, th0=26.0, th1=334.0, neck=1.60, lift=0.0165, arms=True, folds=1, fold=0.0, flare=0.0, mat="brown", nv=60, nu=190, start=lambda x: 0.014 + 0.026 * np.clip(np.cos(np.radians(x)) + 0.25, 0, 1)); P0 = m.P[::-1]; th = m.th[0]; nv = NN(22); P = np.zeros((nv, P0.shape[1], 3))
    for j in range(P0.shape[1]):
        q = P0[:, j]; back = abs(th[j] - 180) < 90; x = np.abs(q[:, 0]); low = (1.487 - 0.032 * np.clip(1 - x / 0.055, 0, 1)) if back else np.interp(x, [0.05, 0.21], [1.462, 1.492]); g = np.minimum(q[:, 2] - low, YX - x); i = int(np.argmax(g < 0)) if (g < 0).any() else len(q) - 1; i = max(i, 2); k = np.clip(g[i - 1] / max(g[i - 1] - g[i], 1e-6), 0, 1)
        e = q[i - 1] * (1 - k) + q[i] * k; path = np.vstack([q[:i], e]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); P[:, j] = np.column_stack([np.interp(np.linspace(0, L[-1], nv), L, path[:, a]) for a in range(3)])
    P = P[::-1]; w = drop_arms(body.weights(P.reshape(-1, 3))).reshape(nv, -1, NB); k = sstep(0.10, 0.20, np.abs(P[..., 0]))[..., None]
    for s, n in ((1, "Left"), (-1, "Right")):
        e = bone(**{n + "Shoulder": 0.62, n + "Arm": 0.28, "Spine2": 0.10}); g = k * (P[..., :1] * s > 0); w = w * (1 - g) + e * g
    w = smooth_grid(w, 4); L = np.concatenate([np.zeros((1, P.shape[1])), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)]); c = Cloth("yoke", P, np.dstack([np.broadcast_to(np.radians(th) * 0.16, L.shape), -L]) * tile("brown"), "brown", w); c.th = np.broadcast_to(th, L.shape); return c


def chest():
    pc = piece("chest"); nk = lambda V, r=0.056: np.hypot(V[:, 0], V[:, 1] - NECK_Y) > r
    cuv = lambda V: np.column_stack([np.arctan2(V[:, 0], -(V[:, 1] - cy(V[:, 2]))) / (2 * np.pi) + 0.5, (V[:, 2] - 0.10) / 1.60])
    skin_layer(pc, "coat", lambda V: (np.abs(V[:, 0]) < 0.215) & (V[:, 2] > 1.10) & (V[:, 2] < 1.645) & ((V[:, 2] < 1.595) | ((V[:, 1] > -0.055) & (np.abs(V[:, 0]) > 0.050))) & ((V[:, 2] < 1.55) | nk(V)), [((0, 0, 1.146), (0, 0, -1)), ((0.186, 0, 0), (1, 0, 0)), ((-0.186, 0, 0), (-1, 0, 0))], lift=0.0085, smooth=14, extra=lambda V, N: 0.0025 * sstep(1.53, 1.57, V[:, 2]), uv=cuv, period=1.0, tag="coat top")
    crumple = lambda V, N: 0.0010 + 0.0042 * np.exp(-((np.abs(V[:, 0]) - 0.435) / 0.050) ** 2) * (0.5 + 0.5 * np.sin(np.abs(V[:, 0]) * 210 + 1.4 * np.sin(3 * np.arctan2(V[:, 1] + 0.03, V[:, 2] - 1.51)))) + 0.0016 * np.sin(np.abs(V[:, 0]) * 95 + 2 * np.arctan2(V[:, 1] + 0.03, V[:, 2] - 1.51)) * sstep(0.22, 0.30, np.abs(V[:, 0]))
    for s in (1, -1):
        skin_layer(pc, "green", lambda V: (V[:, 0] * s > 0.15) & (np.abs(V[:, 0]) < 0.63) & (V[:, 2] > 1.30), [((0.180 * s, 0, 0), (-s, 0, 0)), ((0.600 * s, 0, 0), (s, 0, 0))], lift=0.0088, smooth=5, extra=crumple, uv=arm_uv, period=0.28, tag="sleeve")
    scarf(pc)
    ci = stand_collar("inner collar", 13, 24, per([0, 60, 180], [0.080, 0.070, 0.066]), per([0, 24, 70, 180], [0.071, 0.071, 0.066, 0.066]), per([0, 24, 60, 180], [1.622, 1.634, 1.652, 1.672]), 0.010, 1.0, "green", 0.6, 7, 50); plate(pc, ci, 0.0026, "cord", 0.0050)
    co = stand_collar("collar", 21, 47, per([0, 21, 60, 110, 180], [0.094, 0.094, 0.088, 0.084, 0.082]), per([0, 47, 75, 110, 180], [0.128, 0.128, 0.114, 0.103, 0.093]), per([0, 47, 62, 100, 180], [1.648, 1.652, 1.668, 1.668, 1.664]), 0.008, 1.7, "green", 0.25, 14, 80); plate(pc, co, 0.0048, "cord", 0.0066)
    y = yoke(); y.N = outward(y); PCS["yoke"] = y; plate(pc, y, 0.0040, "cord", 0.0066)
    # bib of the apron, on a shell that bridges the hollow between the breasts
    R = drape(); hw = lambda z: PchipInterpolator([1.14, 1.22, 1.32, 1.40, 1.46, 1.49], [66, 63, 56, 47, 42, 42])(z); v = np.linspace(0, 1, NN(48)); u = np.linspace(-1, 1, NN(56)); V, U = np.meshgrid(v, u, indexing="ij"); Z = 1.146 + (1.486 - 1.146) * V; T_ = U * hw(Z)
    P = pol(T_, Z, R(T_, Z) + 0.0135); W = smooth_grid(body.weights(P.reshape(-1, 3), body.torso).reshape(P.shape[:2] + (NB,)), 4); b = Cloth("bib", P, UVA(T_, Z), "apron", W, margin=0.012, weight_fix=0.35); b.on_layers = 0.0042; b.max_off = 0.010; b.sigma = 4.0

    def trim(p):
        edging(p, b, "e0", 0.0075, 0.0045); edging(p, b, "e1", 0.0075, 0.0045); edging(p, b, "top", 0.017, 0.0038, "strap", 0.006)
    CLOTHS.append((pc, b, trim)); pc.after = bandolier; return pc


def drape():
    """the apron's bib: bridges the hollow between the breasts and falls from them instead of following the ribs"""
    S = torso_shell(1.12, 1.56); zs = np.arange(1.12, 1.561, 0.01); th = np.arange(-180, 180, 3.0); Z, T_ = np.meshgrid(zs, th, indexing="ij"); r = S(T_, Z); g = gaussian_filter1d(r, 8.0, axis=1, mode="wrap"); k = np.exp(-(th / 48.0) ** 4)[None]; r = np.maximum(r, r * (1 - k) + np.maximum(g + 0.004, r) * k)
    for i in range(len(zs) - 2, -1, -1):
        r[i] = np.maximum(r[i], r[i + 1] - 0.0031)
    return ring_interp(gaussian_filter(r, (1.5, 1.2), mode=("nearest", "wrap")) + 0.001, zs, th)


def bandolier(pc):
    y = PCS["yoke"]; n = y.N; nv, nu = y.P.shape[:2]
    # rivets in the four corners of the yoke's ends
    row = y.P[0]
    for s in (1, -1):
        for fb in (1, -1):
            k = np.flatnonzero((row[:, 0] * s > YX - 0.012) & ((row[:, 1] < NECK_Y) if fb > 0 else (row[:, 1] >= NECK_Y))); j = k[np.argmin(row[k, 2])]; sg_ = 1 if row[max(j - 1, 0), 2] > row[min(j + 1, nu - 1), 2] else -1
            for dv, du in ((0.13, 0), (0.24, -3 * sg_)):
                a, bb = int(dv * nv), int(np.clip(j + du, 0, nu - 1)); rivets(pc, [y.P[a, bb]], [n[a, bb]], [y.W[a, bb]], 0.0052)
    S = Surf([pc], ("scarf", "collar"))
    PO = lambda a, z, r=0.22: tuple(pol(np.array([a]), np.array([z]), np.array([r]))[0])
    A = [(-0.098, -0.030, 1.64), (-0.094, -0.105, 1.565), (-0.060, -0.165, 1.475), (-0.004, -0.19, 1.398), PO(28, 1.332), PO(60, 1.285), PO(90, 1.268), PO(120, 1.293), PO(150, 1.345), PO(178, 1.408), (-0.045, 0.10, 1.495), (-0.088, 0.055, 1.590)]
    BB = [(-x, y_, z) for x, y_, z in A]; La = lay(S, A, 0.030, 0.0058, True); Lb = lay(S, BB, 0.030, 0.0026, True); leather(pc, Lb, 0.030, 0.0034, "strap", True); leather(pc, La, 0.030, 0.0034, "strap", True)
    def on(L, tgt):
        i = int(np.argmin(np.linalg.norm(L[0] - np.asarray(tgt), axis=1))); m = len(L[0]); return L[0][i], L[1][i], unit(L[0][(i + 1) % m] - L[0][i - 1]), L[2][i], i
    def seg(L, a, bb):
        m = len(L[0]); ix = [(a + k) % m for k in range((bb - a) % m + 1)]; return tuple(x[ix] for x in L)
    # pads on the shoulders, adjusters, the buckle and its loose end
    for L, s in ((La, -1), (Lb, 1)):
        i0, i1 = on(L, (s * 0.092, -0.085, 1.575))[4], on(L, (s * 0.088, 0.045, 1.590))[4]; q = seg(L, i1, i0) if s < 0 else seg(L, i1, i0)
        q = tuple(resample(q[0], 14, q[1], q[2])); leather(pc, (q[0] + q[1] * 0.0015, q[1], q[2]), 0.044, 0.0042, "rope", tag="pad", taper=[0.55, 0.95] + [1] * 10 + [0.95, 0.55])
        for z, yy in ((1.555, -0.115), (1.545, 0.075)):
            p, o, t, w, _ = on(L, (s * 0.085, yy, z)); e = np.cross(o, t); pc.ribbon(np.array([p + o * 0.0045 + e * k for k in np.linspace(-0.022, 0.022, 6)]), o, w, 0.012, 0.0034, "strap", flat=True, tag="keeper", seg=6)
    p, o, t, w, i = on(La, (-0.045, -0.15, 1.452)); buckle(pc, p + o * 0.0022, o, t, w, 0.034); e = seg(La, i, on(La, (0.030, -0.16, 1.352))[4]); leather(pc, (e[0] + e[1] * 0.0034, e[1], e[2]), 0.028, 0.0030, "strap", tag="tongue", taper=POINT)
    for tg in ((-0.020, -0.16, 1.418), (0.012, -0.16, 1.377)):
        p, o, t, w, _ = on(La, tg); e = np.cross(o, t); pc.ribbon(np.array([p + o * 0.0062 + e * k for k in np.linspace(-0.018, 0.018, 6)]), o, w, 0.010, 0.003, "strap", flat=True, tag="keeper", seg=6)
    p, o, t, w, _ = on(Lb, (0.045, -0.15, 1.452)); e = np.cross(o, t); pc.ribbon(np.array([p + o * 0.0028 + e * k for k in np.linspace(-0.018, 0.018, 6)]), o, w, 0.011, 0.003, "strap", flat=True, tag="keeper", seg=6)
    # ring where the straps meet on the back
    p = 0.5 * (on(La, pol(np.array([180.0]), np.array([1.408]), np.array([0.13]))[0])[0] + on(Lb, pol(np.array([180.0]), np.array([1.408]), np.array([0.13]))[0])[0]); o = np.array([0, 1.0, 0.08]); w = S.weights([p])[0]; pc.torus(p + o * 0.0055, unit(o), 0.0215, 0.0030, w, seg=22, ring=7)
    for dx, dz in ((-1, 1), (1, 1), (-1, -1), (1, -1)):
        rivets(pc, [p + np.array([dx * 0.026, 0.0045, dz * 0.030])], [o], [w], 0.0042)
    # little hanging tabs under the yoke in front
    for s in (1, -1):
        L = lay(S, [(s * 0.128, -0.16, 1.500), (s * 0.130, -0.17, 1.432)], 0.014, 0.0022, step=0.008); leather(pc, L, 0.015, 0.0028, "strap", tag="tab", taper=POINT); rivets(pc, [L[0][-3] + L[1][-3] * 0.0015], [L[1][-3]], [L[2][-3]], 0.0032)
    # buckled strap at the throat
    L = lay(S, [(-0.047, -0.2, 1.512), (0, -0.22, 1.511), (0.047, -0.2, 1.512)], 0.02, 0.0024, step=0.006); m = len(L[0]); leather(pc, L, 0.021, 0.0032, "strap", tag="throat", taper=[0.35, 0.9] + [1] * 10 + [0.9, 0.35]); buckle(pc, L[0][m // 2] + L[1][m // 2] * 0.0016, L[1][m // 2], RIGHT, L[2][m // 2], 0.024)
    # vials in loops along the straps
    m = len(La[0]); col = {0: "amber", 1: "amber", 2: "rust", 3: "rust"}
    def row_of(L, angs, z, cells):
        for a, c in zip(angs, cells):
            j = int(np.argmin([abs(((angle_of(q[None])[0] - a) + 180) % 360 - 180) + 200 * abs(q[2] - z) for q in L[0]])); p, o, t, w = L[0][j], L[1][j], unit(L[0][(j + 1) % m] - L[0][j - 1]), L[2][j]; ax = np.cross(o, t); ax = ax if ax[2] > 0 else -ax; ax = unit(ax * 0.8 + UP * 0.35 - o * 0.35 * (UP @ o)); r = 0.0112
            c0 = p + o * (r + 0.0016); vial(pc, c0 - ax * 0.036, ax, w, c, 0.076, r, o); loop_on(pc, c0, ax, o, w, r)
    row_of(La, (42, 56, 70, 84), 1.30, ("amber", "amber", "rust", "rust")); row_of(La, (113, 126, 139, 152), 1.31, ("pale", "rust", "rust", "green")); row_of(Lb, (-42, -58), 1.30, ("pale", "pale"))
    # strap with a patch on her left upper arm
    ring = arm_tools(1)[2]; ph = np.arange(0, 360, 12.0); A_ = Surf([pc], ("yoke", "strap", "vial", "loop", "tab")); O = np.array([0.302, arm_tools(1)[0](0.302), arm_tools(1)[1](0.302)]); c = O + np.stack([0 * ph, -np.sin(np.radians(ph)), np.cos(np.radians(ph))], 1) * 0.07
    L = lay(A_, c, 0.018, 0.0022, True, 0.012, lambda P: np.broadcast_to(O, P.shape)); leather(pc, L, 0.019, 0.0032, "strap", True, "armband")
    X, PH = np.meshgrid(np.linspace(0.262, 0.336, 8), np.linspace(-32, 32, 9), indexing="ij"); PH = PH * (1 - 0.35 * sstep(0.31, 0.336, X)); D = np.stack([0 * X, -np.sin(np.radians(PH)), np.cos(np.radians(PH))], -1).reshape(-1, 3); OO = np.column_stack([X.ravel(), np.full(X.size, O[1]), np.full(X.size, O[2])]); r, _n = A_.cast(OO, D, 0.2); r = np.nan_to_num(r, nan=float(np.nanmean(r))).reshape(X.shape); r = np.maximum(gaussian_filter(r, 1.0), r) + 0.0062; P = (OO + D * r.reshape(-1, 1)).reshape(X.shape + (3,))
    q = Cloth("patch", P, np.dstack([PH / 57.3 * 0.045, X]) * tile("brown"), "brown", np.broadcast_to(A_.weights(P.reshape(-1, 3)).mean(0), X.shape + (NB,)).copy()); q.N = D.reshape(X.shape + (3,)); plate(pc, q, 0.0032, "cord", 0.0050); mid = q.P[4, 4]; pc.ribbon(np.array([mid + q.N[4, 4] * 0.0024 + np.array([k, 0, 0]) for k in np.linspace(-0.026, 0.020, 8)]), q.N[4, 4], q.W[0, 0], 0.013, 0.0028, "strap", flat=True, tag="patch strap"); buckle(pc, mid + q.N[4, 4] * 0.0036, q.N[4, 4], np.array([1.0, 0, 0]), q.W[0, 0], 0.015)


RIGHT = np.array([1.0, 0, 0])


# ================================================================ WAIST
def satchel(pc, p, o, dn, w, width, height, depth):
    """boxy leather bag hanging from p (top middle of its back) down along dn: body, piped flap over the upper half, strap with buckle and a loose end"""
    s = unit(np.cross(UP, o)); n = unit(np.cross(dn, s)); n = n if n @ o > 0 else -n; m = NN(44); a = np.arange(m) / m * 2 * np.pi; sq = lambda x, e: np.sign(x) * np.abs(x) ** e
    cx, cd = sq(np.cos(a), 0.34), sq(np.sin(a), 0.42); H_ = np.array([0.0, 0.0, 0.03, 0.10, 0.35, 0.70, 0.90, 0.965, 1.0, 1.0]); G = np.array([0.02, 0.86, 0.95, 0.98, 1.0, 1.02, 1.0, 0.94, 0.82, 0.02]); E = np.array([0.02, 0.72, 0.84, 0.90, 1.0, 1.04, 1.0, 0.92, 0.78, 0.02])
    P = p + s * (cx[None] * G[:, None] * width / 2)[..., None] + n * ((cd[None] * E[:, None] * 0.5 + 0.5) * depth)[..., None] + dn * (H_ * height)[:, None, None]; u = np.concatenate([a, [2 * np.pi]]) / (2 * np.pi) * 0.32
    pc.cloth(Cloth("satchel", P, np.dstack([np.broadcast_to(u, (10, m + 1)), np.broadcast_to((H_ * height + 0.03 * (np.arange(10) == 9))[:, None], (10, m + 1))]) * tile("brown"), "brown", np.broadcast_to(w, (10, m, NB)).copy(), wrap=True))
    face = lambda h: depth * (0.5 + 0.5 * np.interp(h, H_[1:9], E[1:9])); q = np.linspace(-1, 1, NN(17)); path = np.array([[0.004, -0.0015], [depth * 0.45, -0.0065], [depth * 0.82, -0.0045], [face(0.05) + 0.0045, 0.008]] + [[face(h / height) + 0.0042, h] for h in np.linspace(0.018, height * 0.60, 7)])
    dropv = 1 - 0.16 * np.abs(q) ** 3; Pf = np.zeros((len(path), len(q), 3))
    for i, (d, h) in enumerate(path):
        Pf[i] = p + n * d - n * (0.0035 * np.abs(q) ** 4)[:, None] + dn * (h * (dropv if h > 0 else 1.0) * np.ones(len(q)))[:, None] + s * (q * width * 0.52 * (1 - 0.05 * (i == len(path) - 1)))[:, None]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); c = Cloth("satchel flap", Pf, np.dstack([np.broadcast_to(q * width / 2 + 0.2, Pf.shape[:2]), np.broadcast_to(L[:, None] + 0.17, Pf.shape[:2])]) * tile("brown"), "brown", np.broadcast_to(w, Pf.shape[:2] + (NB,)).copy()); N = c.normals(); c.N = N if (N[-2] @ n).sum() > 0 else -N; plate(pc, c, 0.0028, "cord", 0.0044)
    j = len(q) // 2; q2 = Pf[2:, j] + c.N[2:, j] * 0.0012; q2 = np.vstack([q2, [p + n * (face(h / height) + 0.0035) + dn * h for h in (height * 0.72, height * 0.84)]]); o2 = np.vstack([c.N[2:, j], [n, n]]); q2, o2 = resample(q2, 16, o2); pc.ribbon(q2, o2, w, 0.018, 0.0032, "strap", flat=True, tag="satchel strap"); buckle(pc, q2[12] + n * 0.0022, n, dn, w, 0.021)
    tl = np.array([q2[-1] + DOWN * 0.0125 * k + n * 0.0015 * np.sin(k) + s * 0.0012 * k for k in range(-1, 6)]); pc.ribbon(tl, n, w, 0.012, 0.0026, "strap", flat=True, tag="satchel tail", taper=POINT, seg=6)


def waist():
    pc = piece("waist"); pc.after = belts; return pc


def belts(pc):
    under = [PCS[k] for k in ("legs", "chest") if k in PCS]; S = Surf(under, ("strap", "vial", "loop", "waistband", "sleeve", "tongue"))
    def R(T_, Z):
        T_, Z = np.broadcast_arrays(np.asarray(T_, float), np.asarray(Z, float)); t, z = T_.ravel(), Z.ravel(); O = pol(t, z, 0 * t); r, _ = S.cast(O, radial(t)); return np.where(np.isfinite(r), r, hipR(t, z) + 0.02).reshape(T_.shape)
    zb = 1.171; at = belt(pc, z=zb, width=0.050, thick=0.0050, off=0.0042, R=R, buckle_th=-2.0, buckle_size=1.12, holes=4, loops=(-46, 40, 62, 128, -128), keeper=True)
    z1 = lambda t: 1.092 + 0.036 * np.sin(np.radians(np.asarray(t, float) - 8)); z2 = lambda t: 1.092 - 0.036 * np.sin(np.radians(np.asarray(t, float) - 14))
    a2 = belt(pc, z=z2, width=0.027, thick=0.0036, off=0.0030, R=R, buckle_th=None); a1 = belt(pc, z=z1, width=0.029, thick=0.0038, off=0.0068, R=R, buckle_th=-3.0, buckle_size=1.25, holes=3, keeper=True)
    e = [at(26 + k)[0] + at(26 + k)[1] * 0.0014 for k in np.linspace(0, 9, 8)]                                                       # pointed end of the main belt
    leather(pc, (np.array(e), np.array([at(26 + k)[1] for k in np.linspace(0, 9, 8)]), np.array([at(26 + k)[2] for k in np.linspace(0, 9, 8)])), 0.046, 0.0036, "strap", tag="belt end", taper=POINT)
    def spot(th, z, off, leg=0.0):
        r = float(R(np.array([th]), np.array([z]))[0]) + off; return pol(np.array([float(th)]), np.array([z]), np.array([r]))[0], radial(np.array([float(th)]))[0], hip_point(th, z, 0.0, leg)[2]
    def drop(th, z0, z1_, w, width=0.013, ring=True, lift=0.0125, th1=None):
        """narrow strap from the belt down to a height, with a ring at its end"""
        zz = np.linspace(z0, z1_, 9); tt = np.linspace(th, th if th1 is None else th1, 9); r = np.maximum(np.array([float(R(np.array([a]), np.array([z]))[0]) for a, z in zip(tt, zz)]) + lift, 0); r = gaussian_filter1d(r, 1.2, mode="nearest"); P = pol(tt, zz, r); pc.ribbon(P, radial(tt), w, width, 0.0030, "strap", flat=True, tag="drop", seg=6)
        if ring:
            pc.torus(P[-1] + DOWN * 0.008, radial(tt)[-1], 0.0095, 0.0021, w, seg=14, ring=6)
        return P[-1]
    # two vials in a holder on her right front
    for th, c in ((-47, "sand"), (-60, "green")):
        p, o, w = at(th); r = 0.0135; c0 = p + o * (r + 0.0012) + UP * -0.004; vial(pc, c0 + DOWN * 0.062, UP, w, c, 0.108, r, o); loop_on(pc, c0 + UP * 0.004, UP, o, w, r, 0.022)
    # round flask in its holder
    p, o, w = spot(-29, 1.030, 0.0, 0.30); sq = 0.72; r = 0.040; c0 = p + o * (r * sq + 0.006)
    turned(pc, c0 + DOWN * 0.042, UP, [(0, 0.0004, 0), (0.001, 0.020, 0.03), (0.010, 0.031, 0.10), (0.026, 0.0395, 0.22), (0.042, 0.0385, 0.36), (0.057, 0.028, 0.48), (0.068, 0.0145, 0.58), (0.080, 0.0098, 0.66), (0.104, 0.0092, 0.78), (0.106, 0.0128, 0.82), (0.111, 0.0125, 0.85), (0.111, 0.0088, 0.87), (0.126, 0.0098, 0.95), (0.127, 0.0004, 1.0)], w, "clear", 18, sq, o, "flask")
    a = np.arange(20) / 20 * 2 * np.pi; s = np.cross(UP, o); d = s * np.cos(a)[:, None] + o * np.sin(a)[:, None] * sq; pc.ribbon(c0 + DOWN * 0.012 + d * 0.0405, d, w, 0.013, 0.0028, "strap", flat=True, closed=True, tag="holder", seg=6)
    drop(-38, 1.150, 1.030, w, 0.014, False, 0.0135, -41); drop(-19, 1.080, 1.030, w, 0.012, False, 0.0135, -15)
    # mortar and pestle on her left front
    p, o, w = spot(33, 1.030, 0.0, 0.30); r = 0.043; c0 = p + o * (r * 0.80 + 0.008) + DOWN * 0.034; o2 = unit(o + UP * 0.0)
    turned(pc, c0, UP, [(0, 0.0004, 0), (0, 0.025, 0.02), (0.007, 0.0265, 0.08), (0.013, 0.0195, 0.14), (0.020, 0.024, 0.2), (0.034, 0.0375, 0.35), (0.052, 0.0425, 0.52), (0.062, 0.0435, 0.62), (0.066, 0.0445, 0.66), (0.068, 0.0415, 0.70), (0.060, 0.036, 0.78), (0.040, 0.026, 0.9), (0.032, 0.0004, 1.0)], w, "mortar", 20, 0.80, o, "mortar")
    ax = unit(UP + np.cross(UP, o) * 0.75 + o * 0.10); turned(pc, c0 + UP * 0.038 - np.cross(UP, o) * 0.010, ax, [(0, 0.0004, 0.1), (0.002, 0.010, 0.12), (0.014, 0.0115, 0.2), (0.030, 0.0075, 0.35), (0.066, 0.0068, 0.55), (0.076, 0.0088, 0.62), (0.084, 0.0072, 0.66), (0.086, 0.0004, 0.69)], w, "mortar", 10, 1.0, o, "pestle")
    drop(29, 1.150, 1.072, w, 0.015, True, 0.0130)
    # tall bottle
    p, o, w = spot(58, 1.080, 0.0, 0.10); r = 0.0175; c0 = p + o * (r + 0.012) + DOWN * 0.026
    turned(pc, c0, UP, [(0, 0.0004, 0), (0, 0.0165, 0.04), (0.012, r, 0.12), (0.050, 0.0165, 0.45), (0.068, 0.0095, 0.60), (0.092, 0.0088, 0.76), (0.094, 0.0118, 0.82), (0.099, 0.0115, 0.85), (0.099, 0.0085, 0.87), (0.114, 0.0095, 0.95), (0.115, 0.0004, 1.0)], w, "clear", 12, 1.0, o, "bottle"); loop_on(pc, c0 + UP * 0.030, UP, o, w, r, 0.016)
    # satchels on both hips
    for sg, th in ((-1, -90), (1, 97)):
        zt, hh = 1.066, 0.128; _p, o, w = spot(th, zt, 0.0, 0.42); rt = float(R(np.array([float(th)]), np.array([zt]))[0]); rb = max(float(R(np.array([th + k]), np.array([zt - hh + 0.01]))[0]) for k in (-6, 0, 6)); p = pol(np.array([float(th)]), np.array([zt]), np.array([rt + 0.0045]))[0]; dn = unit(DOWN * hh + o * np.clip(rb - rt, 0, 0.03)); satchel(pc, p, o, dn, w, 0.108, hh, 0.050)
        for k in (-1, 1):
            drop(th + k * 13, 1.150, 1.066, w, 0.014, k * sg < 0, 0.0128, th + k * 11)
    return


# ================================================================ HANDS, FEET
def hands(sg):
    pc = piece("hands", sg); skin_layer(pc, "brown", lambda V: (V[:, 0] * sg > 0.60) & (V[:, 2] > 1.2), [((0.640 * sg, 0, 0), (-sg, 0, 0))], lift=0.0030, smooth=2, extra=lambda V, N: 0.0012 * sstep(0.79, 0.83, np.abs(V[:, 0])) + 0.0014 * np.sin(np.abs(V[:, 0]) * 260) * np.exp(-((np.abs(V[:, 0]) - 0.70) / 0.022) ** 2), tag="glove")
    of = lambda v, a: np.interp(v, [0, 0.12, 0.45, 0.72, 0.88, 1.0], [0.0235, 0.0200, 0.0130, 0.0075, 0.0072, 0.0060]) + 0.0016 * np.sin(v * 34 + 1.5 * np.sin(np.radians(2 * a))) * sstep(0.35, 0.6, v)
    c = limb_grid("gauntlet", "arm", sg, lambda p: 0.492 + 0.010 * np.cos(np.radians(p)), 0.705, of, "brown", nv=34, nu=56); f, h = ("Left", "Right")[sg < 0] + "ForeArm", ("Left", "Right")[sg < 0] + "Hand"; k = sstep(0.60, 0.67, np.abs(c.P[..., 0]))[..., None]; c.W = c.W * k + bone(**{f: 1.0}) * (1 - k); plate(pc, c, 0.0030, "cord", 0.0060)
    ay, az, ring, _o = arm_tools(sg); S = Surf([pc]); O = np.array([sg * 0.652, ay(0.652), az(0.652)]); ph = np.arange(0, 360, 15.0) * sg; q = O + np.stack([0 * ph, -np.sin(np.radians(ph)), np.cos(np.radians(ph))], 1) * 0.055
    L = lay(S, q, 0.018, 0.0024, True, 0.010, lambda P: np.broadcast_to(O, P.shape)); leather(pc, L, 0.020, 0.0032, "strap", True, "wrist"); i = int(np.argmin(np.linalg.norm(L[0] - (O + np.array([0, -0.012, 0.05])), axis=1))); buckle(pc, L[0][i] + L[1][i] * 0.0015, L[1][i], L[0][(i + 1) % len(L[0])] - L[0][i - 1], L[2][i], 0.021)
    x = np.linspace(0.500, 0.640, 14); D = np.tile([0, 0.55, 0.83], (14, 1)); OO = np.column_stack([sg * x, ay(x), az(x)]); r, _n = S.cast(OO, D, 0.15); P = OO + D * (np.nan_to_num(r, nan=0.05) + 0.0004)[:, None]; pc.ribbon(P, D, S.weights(P), 0.0052, 0.0030, "cord", tag="seam"); return pc


def feet(sg):
    pc = piece("feet", sg)
    ex = lambda V, N: 0.0068 * sstep(0.10, 0.17, V[:, 2]) + 0.0060 * sstep(-0.150, -0.215, V[:, 1]) * sstep(0.012, 0.035, V[:, 2]) + 0.0014 * np.sin(V[:, 2] * 150 + 16 * V[:, 1] + 1.2 * np.sin(25 * V[:, 0])) * sstep(0.085, 0.11, V[:, 2]) * sstep(0.26, 0.20, V[:, 2]) + 0.0006 * np.sin(V[:, 2] * 95 + 3 * np.sign(V[:, 0]) * V[:, 1] * 9) * sstep(0.2, 0.24, V[:, 2])
    V, N, F = boot(pc, sg, 0.405, "brown", "sole", 0.0060, 0.018, ex)
    for i, (tag, a, n) in enumerate(pc.tag):                       # a sturdy flat sole: thicker, a little proud of the upper, underside just below the floor
        if tag == "sole":
            q = pc.v[i]; c = q[:, :2].mean(0); d = q[:, :2] - c; low = q[:, 2] < 0.006; q[:, :2] = c + d * (1 + 0.0055 / np.maximum(np.hypot(*d.T), 0.02))[:, None]; q[:, 2] = np.where(low, -0.0055, q[:, 2] + 0.007)
    c = limb_grid("cuff", "leg", sg, lambda p: 0.322 + 0.052 * max(0.0, 1 - abs(((p - 8 + 180) % 360) - 180) / 11.0), lambda p: 0.418 + 0.006 * np.cos(np.radians(p)), lambda v, a: 0.0245 - 0.0085 * v, "brown", nv=14, nu=88); c.W = np.broadcast_to(bone(**{("Left" if sg > 0 else "Right") + "Leg": 1.0}), c.W.shape).copy(); plate(pc, c, 0.0036, "cord", 0.0062)
    S = Surf([pc], ("cuff",)); m = lambda z: np.array([V[np.abs(V[:, 2] - z) < 0.01][:, 0].mean(), V[np.abs(V[:, 2] - z) < 0.01][:, 1].mean(), z])
    for z, h in ((0.292, 60), (0.178, 60)):
        O = m(z); a = np.radians(np.arange(0, 360, 20.0)); q = O + np.stack([np.sin(a) * sg, -np.cos(a), 0 * a], 1) * 0.09; L = lay(S, q, 0.022, 0.0022, True, 0.012, lambda P: np.broadcast_to(O, P.shape)); leather(pc, L, 0.024, 0.0034, "strap", True, "boot strap"); i = int(np.argmin(np.linalg.norm(L[0] - (O + np.array([np.sin(np.radians(h)) * sg, -np.cos(np.radians(h)), 0]) * 0.07), axis=1))); buckle(pc, L[0][i] + L[1][i] * 0.0018, L[1][i], L[0][(i + 1) % len(L[0])] - L[0][i - 1], L[2][i], 0.024)
    O = np.array([sg * 0.160, -0.078, 0.040]); n = unit(np.array([0, -0.42, 0.91])); a = np.radians(np.linspace(-98, 98, 21)); q = O + (np.array([sg, 0, 0])[None] * np.sin(a)[:, None] + n[None] * np.cos(a)[:, None]) * 0.09; q[:, 2] = np.maximum(q[:, 2], 0.020); L = lay(S, q, 0.022, 0.0022, False, 0.010, lambda P: np.broadcast_to(O, P.shape)); leather(pc, L, 0.024, 0.0034, "strap", tag="instep"); i = int(0.70 * len(L[0])); buckle(pc, L[0][i] + L[1][i] * 0.0018, L[1][i], L[0][i + 1] - L[0][i - 1], L[2][i], 0.024)
    return pc


# ================================================================ HEAD
HC = np.array([0.0, HEAD_Y, 1.785])


def head():
    pc = piece("head"); lat = np.linspace(-62, 88, 91); lon = np.linspace(-120, 60, 109); LA, LO = np.meshgrid(lat, lon, indexing="ij"); dirs = lambda lo, la: np.stack([np.cos(np.radians(la)) * np.sin(np.radians(lo)), -np.cos(np.radians(la)) * np.cos(np.radians(lo)), np.sin(np.radians(la))], -1)
    D = dirs(LO, LA); R = np.array([[(lambda h: np.nan if h[0] is None else (np.array(h[0]) - HC) @ d)(body.headm.ray_cast(Vector(HC + d * 0.3), Vector(-d), 0.3)) for d in row] for row in D]); R = np.where(np.isfinite(R), R, 0.10); Rs = gaussian_filter(R, 2.2, mode="nearest"); R = gaussian_filter(np.maximum(Rs, R), 0.8); fr = ring2(R, lat, lon)
    pt = lambda lo, la, l=0.0: HC + dirs(lo, la) * (fr(lo, la) + l)[..., None]; HW = bone(Head=1.0)
    kh = [-60, -52, -44, -34, -26, -20, -14, -8, -2, 5, 7, 24, 26, 82]; hi = lambda a: np.interp(a, kh, [-41, -36, -33, -31, -27, -20, -10, -3, 0, 1, 6, 6, 1, 1]); lo_ = PchipInterpolator([-60, -52, -40, -30, -15, 0, 15, 40, 82], [-46, -62, -74, -78, -76, -78, -88, -94, -96])
    LA, A = np.meshgrid(np.concatenate([np.linspace(-60, 4.5, NN(34)), np.linspace(7, 24.5, NN(9)), np.linspace(26.5, 82, NN(22))]), np.linspace(0, 1, NN(44)), indexing="ij"); LO = lo_(LA) + (hi(LA) - lo_(LA)) * A
    def sheet(name, LO, LA, l, mat, wrap=False):
        P = pt(LO, LA, l); UV = np.dstack([np.radians(LO) * 0.11 * np.cos(np.radians(np.clip(LA, -60, 60))), np.radians(LA) * 0.11]) * tile(mat); c = Cloth(name, P, UV if not wrap else np.concatenate([UV, UV[:, :1]], 1), mat, np.broadcast_to(HW, LO.shape + (NB,)).copy(), wrap=wrap); n = c.normals(); c.N = n if (n * (P - HC)).sum() > 0 else -n; return c
    m = sheet("mask", LO, LA, 0.0062, "brass"); plate(pc, m, 0.0034, "plain", 0.0050)
    # rivets along both edges
    for a, k in [(a, "hi") for a in (-52, -40, -27, 10, 21, 34, 47, 60, 72)] + [(a, "lo") for a in (-46, -32, -18, 14, 30, 46, 62)]:
        l0 = (hi(a) - 5.0 / max(np.cos(np.radians(a)), 0.3)) if k == "hi" else lo_(a) + 5.0 / max(np.cos(np.radians(a)), 0.3); p = pt(np.array([float(l0)]), np.array([float(a)]), 0.0066)[0]; rivets(pc, [p], [p - HC], [HW], 0.0034)
    pj = lambda lo, la, l: pt(np.array([float(lo)]), np.array([float(la)]), l)[0]
    # raised plates: brow plate, nose bridge, cheek strip
    def blob(lo0, la0, rx, ry, l, mat, thick=0.0024, edge="plain", ew=0.0042, pw=2.6, rot=0.0):
        a = np.arange(NN(36)) / NN(36) * 2 * np.pi; k = np.linspace(1, 0.04, 6)[:, None]; r = (np.abs(np.cos(a)) ** pw + np.abs(np.sin(a)) ** pw) ** (-1 / pw); x, y = np.cos(a) * r * rx, np.sin(a) * r * ry; ca, sa = np.cos(np.radians(rot)), np.sin(np.radians(rot)); LA_ = la0 + (x * sa + y * ca) * k; LO_ = lo0 + (x * ca - y * sa) * k / np.cos(np.radians(la0)); c = sheet("raised", LO_, LA_, l, mat, True); pc.cloth(c)
        P = c.P[0]; pc.ribbon(P, c.N[0], HW, ew, ew * 0.8, edge, closed=True, tag="rim")
        return c
    blob(-47, 44, 13, 9, 0.0082, "brown", rot=-20); blob(-62, -34, 7.5, 10, 0.0082, "brown", rot=12); blob(-4.5, -4, 3.6, 8.5, 0.0085, "brass", pw=5)
    for a, b in ((-60, 36), (-35, 52), (-60, 50), (-33, 38)):
        p = pj(a, b, 0.0095); rivets(pc, [p], [p - HC], [HW], 0.0030)
    # goggle over her right eye
    p = pj(-17.5, -7.5, 0.004); o = unit(np.array([-0.20, -1.0, 0.02]))
    lathe(pc, p, o, [(-0.004, 0.0300), (0.003, 0.0305), (0.0050, 0.0290), (0.0050, 0.0265), (0.0135, 0.0255), (0.0165, 0.0270), (0.0195, 0.0262), (0.0200, 0.0225), (0.0180, 0.0205), (0.0125, 0.0200)], HW, "brass", 34, 1.0, UP, tag="goggle")
    s = unit(np.cross(UP, o)); u = np.cross(o, s); g = np.arange(18) / 18 * 2 * np.pi; Vv, Uu, Ff = [p + o * 0.0175], [(0.875, 0.875)], []
    for q, h in ((0.45, 0.0170), (0.80, 0.0152), (1.0, 0.0130)):
        for x in g:
            Vv.append(p + o * h + (s * np.cos(x) + u * np.sin(x)) * 0.0203 * q); Uu.append((0.875 + 0.122 * q * np.cos(x), 0.875 + 0.122 * q * np.sin(x)))
    Ff = [(0, 1 + j, 1 + (j + 1) % 18) for j in range(18)] + [(1 + 18 * r + j, 19 + 18 * r + j, 19 + 18 * r + (j + 1) % 18, 1 + 18 * r + (j + 1) % 18) for r in (0, 1) for j in range(18)]; pc.add(np.array(Vv), Ff, np.array(Uu), "atrim", HW, tag="lens")
    for x in np.radians([40, 140, 220, 320]):
        q = p + o * 0.0052 + (s * np.cos(x) + u * np.sin(x)) * 0.0278; rivets(pc, [q], [o], [HW], 0.0026)
    # gears, pipes and a knob at the temple
    def gear(lo, la, r, n, l):
        q = pj(lo, la, l); oo = unit(q - HC); s_ = unit(np.cross(UP, oo)); u_ = np.cross(oo, s_); a = np.arange(n * 4) / (n * 4) * 2 * np.pi; rr = np.where(np.arange(n * 4) % 4 < 2, 1.0, 0.80) * r; d = s_ * np.cos(a)[:, None] + u_ * np.sin(a)[:, None]; k = len(a); v = np.vstack([q + d * rr[:, None], q + d * rr[:, None] + oo * 0.0028, q + d * r * 0.62 + oo * 0.0028, q + d * r * 0.56 + oo * 0.0012, [q + oo * 0.0012]])
        f = [(b * k + j, b * k + (j + 1) % k, (b + 1) * k + (j + 1) % k, (b + 1) * k + j) for b in range(3) for j in range(k)] + [(3 * k + j, 3 * k + (j + 1) % k, 4 * k) for j in range(k)]; add_boxed(pc, v, f, "brass", np.broadcast_to(HW, (len(v), NB)), "gear"); pc.bead(q + oo * 0.0025, oo, r * 0.30, 0.0026, HW, "plain", seg=10, rows=5, tag="hub")
    gear(-68, 14, 0.0125, 9, 0.0072); gear(-79, 27, 0.0090, 8, 0.0072); gear(-50, -33, 0.0085, 8, 0.0088)
    for path, w in ((((-84, 40), (-70, 32), (-46, 28), (-30, 24), (-21, 17)), 0.0062), (((-72, -2), (-60, -4), (-46, -6), (-38, -7)), 0.0085), (((-70, -8), (-64, -20), (-50, -20), (-40, -17)), 0.0055)):
        c = np.array(path, float); f = PchipInterpolator(np.arange(len(c)), c); q = f(np.linspace(0, len(c) - 1, NN(26))); P = pt(q[:, 0], q[:, 1], 0.0062 + w * 0.42); pc.ribbon(P, P - HC, HW, w, w, "plain", tag="pipe")
        for e in (P[0], P[-1]):
            pc.bead(e, e - HC, w * 0.75, w * 0.55, HW, "plain", seg=10, rows=5, tag="joint")
    lathe(pc, pj(-73, -2, 0.0055), unit(pj(-73, -2, 0) - HC), [(0, 0.0105), (0.005, 0.0105), (0.006, 0.0085), (0.010, 0.0080), (0.0115, 0.0060), (0.0115, 0.0003)], HW, "brass", 16, 1.0, UP, tag="knob")
    # band round the bald head
    t = np.arange(0, 360, 7.5); z = 1.834 - 0.012 * (0.5 - 0.5 * np.cos(np.radians(t))); P = np.array([on_head(a, b, 0.0014) for a, b in zip(t, z)]); P[:, :2] = gaussian_filter1d(P[:, :2], 1.0, axis=0, mode="wrap") + 0.0003 * unit(P[:, :2]); O = np.stack([P[:, 0], P[:, 1] - HEAD_Y, 0 * z + 0.02], 1); pc.ribbon(P, O, HW, 0.0155, 0.0026, "strap", closed=True, flat=True, tag="band")
    for a in (14, 26, 38, 50, 62):
        j = int(round(a / 7.5)); pc.torus(P[j] + unit(O[j]) * 0.0014, unit(O[j]), 0.0024, 0.0008, HW, seg=10, ring=4, tag="eyelet")
    for i, (tag, _a, n) in enumerate(pc.tag):                      # the jaw is not all on the Head bone: large parts take the skin's weights, small ones their middle's
        pc.w[i] = body.weights(pc.v[i], body.headm) if n > 150 and tag not in ("goggle", "lens", "gear") else np.broadcast_to(body.weights(pc.v[i].mean(0)[None], body.headm)[0], (n, NB)).copy()
    return pc


def ring2(R, lat, lon):
    from scipy.interpolate import RegularGridInterpolator
    f = RegularGridInterpolator((lat, lon), R, bounds_error=False, fill_value=None); return lambda lo, la: f(np.stack(np.broadcast_arrays(np.asarray(la, float), np.asarray(lo, float)), -1))


run("alchemist", [("legs", legs), ("chest", chest), ("waist", waist), ("hands", hands), ("feet", feet), ("head", head)], ["green", "brown", "sole", "trou", "scarfc", "brass", "apron", "atrim", "coat"])
