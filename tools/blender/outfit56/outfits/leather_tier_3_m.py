"""Male Leather Tier 3 Armor — built from scratch to match the 3-view Armor Pieces Breakdown
(01. HELMET, 02. CHEST ARMOR, 03. GLOVES, 04. LEG ARMOR, 05. BOOTS) and Male - Tier 3 Leather Armor.png,
using the dragon-hide PBR textures for high-detail surface shading across the 6 slots:
head, chest, waist, legs, hands, feet.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/leather_tier_3_m.py -- [--fast]
"""
import os
import sys

os.environ["OUTFIT_SEX"] = "m"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gear import *
from scipy.spatial import ConvexHull

OUTFIT = "leather_tier_3"
TILE.update({
    "dhide": 0.5, "quilt3": 0.28, "diamond3": 0.16, "redcloth": 0.25, "brass3": 0.25,
    "lbrown": 0.5, "ldark": 0.5, "lboot": 0.5, "lshoe": 0.5, "crackle": 0.5,
    "sole3": 0.5, "scale3": 0.5, "torso3": 0.5, "helm3": 1.0,
})
ROW["hrim"] = (0.2325, 0.2495, 0.014)
F_ = 0.65 if FAST else 1.0
BRASS = ("buckle", "tip", "brassrim", "ring")


class MPiece(Piece):
    def ribbon(self, path, out, W, width, height, row="braid", mat="trim", seg=8, closed=False, tag="ribbon", scale=1.0, taper=None, flat=False):
        if mat == "trim" and tag not in BRASS:
            row = "strap" if row == "strap" else "plain"
            mat = "edge3"
        if tag.endswith("_edge"):
            seg = min(seg, 5)
        super().ribbon(path, out, W, width, height, row, mat, seg, closed, tag, scale, taper, flat)


def bvh_of(pc):
    return BVHTree.FromPolygons(np.vstack(pc.v).tolist(), pc.f)


# ================================================================ Broad masculine torso shell (z 1.00 .. 1.59)
TZ = np.arange(1.00, 1.591, 0.01)
_raw = torso_shell(1.00, 1.59)(TH[None] + 0 * TZ[:, None], TZ[:, None] + 0 * TH[None])
_sm = gaussian_filter(np.pad(_raw, ((0, 0), (12, 12)), mode="wrap"), (2.0, 2.2))[:, 12:-12]
_chest_pad = 0.009 * sstep(1.26, 1.44, TZ)[:, None] * sstep(1.58, 1.48, TZ)[:, None]
_S = np.maximum(_sm, _raw - 0.0015) + _chest_pad
_hp = hipR(TH[None] + 0 * TZ[:, None], np.minimum(TZ, 1.24)[:, None] + 0 * TH[None]) + 0.002
_k = sstep(1.12, 1.24, TZ)[:, None]
_S = np.maximum(_hp * (1 - _k) + _S * _k, _hp * (TZ < 1.18)[:, None])
TR = ring_interp(_S, TZ, TH)
_t, _z = np.meshgrid(TH, TZ)
_w = drop_arms(body.weights(pol(_t, _z, _S).reshape(-1, 3)).reshape(len(TZ), len(TH), NB))
_w = gaussian_filter1d(gaussian_filter1d(_w, 2.0, axis=0, mode="nearest"), 2.0, axis=1, mode="wrap")
TWr = ring_interp(_w, TZ, TH)
TW = lambda th, z: TWr(th, np.clip(z, TZ[0], TZ[-1]))


def cell(i, j, Q, T):
    return np.dstack([(j + 0.02 + 0.96 * Q) / 4, (i + 0.015 + 0.97 * T) / 4])


def tgrid(name, zb, zt, off, mat, nv=36, nu=160, uv=None, W=TW):
    nv, nu = int(nv * F_), int(nu * F_)
    T0 = -180 + 360 * np.arange(nu + 1) / nu
    V, T = np.meshgrid(np.linspace(0, 1, nv), T0, indexing="ij")
    Z = zb(T) + (zt(T) - zb(T)) * V
    P = pol(T, Z, TR(T, Z) + (off(T, Z) if callable(off) else off))
    U = np.dstack([np.radians(T) * 0.16 * tile(mat), Z * tile(mat)]) if uv is None else uv(T, Z)
    c = Cloth(name, P[:, :-1], U, mat, W(T, Z)[:, :-1], wrap=True)
    c.nrm = outward(c)
    c.map = lambda a, z: ((z - zb(a)) / (zt(a) - zb(a)), (a + 180) / 360)
    return c


def limb(name, kind, sg, t0, t1, off=0.0, mat="dhide", nv=36, nu=84):
    c = limb_grid(name, kind, sg, t0, t1, off, mat, nv=nv, nu=nu)
    c.nrm = outward(c)
    c.map = lambda a, t: ((t - t0) / (t1 - t0), a / 360)
    return c


def on(c, A, B, lift):
    fv, fu = c.map(A, B)
    a, b = c.P.shape[:2]
    x, y = np.clip(fv, 0, 1) * (a - 1), fu * (b if c.wrap else b - 1)
    n = unit(c.at(x, y, c.nrm))
    return c.at(x, y) + n * np.broadcast_to(lift, np.shape(A))[..., None], n, c.at(x, y, c.W)


def splate(pc, P, N, W, uv, mat="scale3", thick=0.0032, edge="all", ew=0.0044, name="scale"):
    W = np.broadcast_to(W, P.shape[:2] + (NB,))
    c = Cloth(name, P, uv, mat, W.copy())
    c.N = N
    pc.cloth(c)
    r = lambda X: (lambda q: np.concatenate([q, q[:1]]))(rim_of(c, X)[0])
    q, n, w, u = r(P), r(N), r(W), r(uv)
    pc.cloth(Cloth(name + "_rim", np.stack([q, q - n * thick]), np.stack([u, u]), mat, np.stack([w, w])))
    if edge == "all":
        pc.ribbon(q[:-1] + n[:-1] * 0.0004, n[:-1], w[:-1], ew, ew * 0.6, "plain", closed=True, tag=name + "_edge")
    elif edge == "low":
        pc.ribbon(P[0] + N[0] * 0.0004, N[0], W[0], ew, ew * 0.6, "plain", tag=name + "_edge")
    return c


def scalloped_lame(pc, grid, a0, a1, lo_fn, hi_fn, n_arcs, depth, lift, tilt, uvc, W_over=None,
                   rib=0.0042, flare=0.004, nt=8, mat="scale3", ew=0.0044, name="lame"):
    """Continuous multi-scalloped dragon-scale lame with sharp V-points and vertical ribs (02. CHEST ARMOR breakdown)."""
    m_sub = 6 if not FAST else 4
    q = np.linspace(0, 1, n_arcs * m_sub + 1)
    t = np.linspace(0, 1, nt)
    T, Q = np.meshgrid(t, q, indexing="ij")
    # 1 at every scallop point, 0 mid-arch
    f_pt = np.abs(2 * ((q * n_arcs) % 1.0) - 1)
    arch = np.sin(np.pi * ((q * n_arcs) % 1.0)) ** 0.78
    L = np.asarray(lo_fn(q), float) + depth * arch
    H = np.asarray(hi_fn(q), float)
    A = a0 + (a1 - a0) * Q
    B = L[None] + (H - L)[None] * T
    off = lift + tilt * (1 - T) + flare * (1 - T) ** 2.5 + rib * (f_pt[None] ** 1.7) * (1 - 0.55 * T)
    P, N, W = on(grid, A, B, off)
    if W_over is not None:
        W = W_over
    uv = cell(*uvc, Q, T) if mat == "scale3" else np.dstack([np.radians(A) * 0.14, B]) * tile(mat)
    return splate(pc, P, N, W, uv, mat=mat, thick=0.0034, edge="all", ew=ew, name=name)


def riv(pc, c, pts, r=0.0040):
    a, b = c.P.shape[:2]
    for t, q in pts:
        p, n = c.at(t * (a - 1), q * (b - 1)), unit(c.at(t * (a - 1), q * (b - 1), c.N))
        rivets(pc, [p], [n], [c.at(t * (a - 1), q * (b - 1), c.W)], r)


def around(bv, th, z, gap, soft=2.0):
    th, z = np.asarray(th, float), np.asarray(z, float)
    D = radial(th)
    O = pol(th, z, 0 * th)
    r = np.zeros(len(th))
    for i in range(len(th)):
        h = bv.ray_cast(Vector(O[i] + D[i] * 0.48), Vector(-D[i]), 0.48)
        r[i] = np.nan if h[0] is None else (np.array(h[0]) - O[i]) @ D[i]
    k = np.arange(len(r))
    ok = np.isfinite(r)
    r = np.interp(k, k[ok], r[ok])
    r = np.maximum(gaussian_filter1d(r, soft, mode="nearest"), r)
    r = gaussian_filter1d(r, soft * 0.7, mode="nearest")
    return pol(th, z, r + gap), D


def pathtz(pts, n):
    p = np.asarray(pts, float)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(p[:, 0]) * 0.0024, np.diff(p[:, 1])))])
    u = np.linspace(0, s[-1], n)
    return PchipInterpolator(s, p[:, 0])(u), PchipInterpolator(s, p[:, 1])(u)


def chevron_plate(pc, grid, a0, a1, z_lo, z_hi, v_drop, lift, tilt, uvc, mat="scale3", nt=8, nq=15, rib=0.0050, name="chev"):
    t = np.linspace(0, 1, nt)
    q = np.linspace(0, 1, nq)
    T, Q = np.meshgrid(t, q, indexing="ij")
    m = np.abs(2 * Q - 1)
    A = a0 + (a1 - a0) * Q
    lo = z_lo - v_drop * (1 - m) ** 1.15
    hi = z_hi - v_drop * 0.45 * (1 - m) ** 1.15
    Z = lo + (hi - lo) * T
    off = lift + tilt * (1 - T) + rib * (1 - m) ** 1.9 * (1 - 0.45 * T)
    P, N, W = on(grid, A, Z, off)
    return splate(pc, P, N, W, cell(*uvc, Q, T) if mat == "scale3" else np.dstack([Q, T]), mat, thick=0.0036, ew=0.0046, name=name)


# ================================================================ 01. HELMET (Front, Side, Back Breakdown)
# Fluted 5-ridge dragon-scale lobster-tail helmet with arched ear cutouts, sharp central crest,
# 5 overlapping flared back nape tiers ending in a V-point, V-pointed brass brow band, and angular cheek guards.
def head():
    pc = MPiece("m_head_" + OUTFIT)
    w = bone(Head=1.0)
    c_head = np.array([0.0, HEAD_Y, 1.785])

    # Parametric fluted lobster-tail surface:
    # q in [-3..3]: 0 = center spine crest, +-1 & +-2 = lateral fluted ridges, +-3 = temple/ear rim
    # s in [0..5]: 0 = front brow peak, 1.4 = crown apex, 3.0 = occipital, 5.0 = flared nape V-point
    SK = np.array([0.0, 0.7, 1.4, 2.2, 3.0, 3.8, 4.4, 5.0])
    _an = PchipInterpolator(SK, [-2.0, 44.0, 88.0, 128.0, 158.0, 174.0, 178.0, 180.0])  # deg from front (-y) over top (+z) to back (+y)
    _oz = PchipInterpolator(SK, [1.782, 1.790, 1.792, 1.788, 1.768, 1.732, 1.696, 1.662])
    # Width at ridges 0, 1, 2, 3 (male head clearance)
    _cx = PchipInterpolator(SK, np.array([
        [0.0, 0.042, 0.078, 0.106],
        [0.0, 0.052, 0.088, 0.108],
        [0.0, 0.062, 0.096, 0.108],
        [0.0, 0.062, 0.096, 0.108],
        [0.0, 0.058, 0.092, 0.108],
        [0.0, 0.056, 0.089, 0.109],
        [0.0, 0.058, 0.093, 0.114],
        [0.0, 0.064, 0.102, 0.122],  # flared lobster-tail nape hem (Side & Back view!)
    ]))
    # Radial distance from (0, HEAD_Y, _oz) at ridges 0, 1, 2, 3 (crest is tall at ridge 0!)
    _ch = PchipInterpolator(SK, np.array([
        [0.136, 0.122, 0.092, 0.015],
        [0.152, 0.128, 0.088, 0.008],
        [0.158, 0.126, 0.080, 0.004],
        [0.154, 0.122, 0.078, 0.004],
        [0.142, 0.118, 0.080, 0.010],
        [0.132, 0.114, 0.082, 0.014],
        [0.136, 0.118, 0.088, 0.016],
        [0.148, 0.128, 0.098, 0.018],  # outward flare at bottom nape tier (Side View!)
    ]))
    # Concave fluting between ridges (gives crisp Gothic-dragon scallop facets!)
    _flute = PchipInterpolator(SK, [
        [0.005, 0.004, 0.003],
        [0.009, 0.007, 0.004],
        [0.011, 0.008, 0.004],
        [0.010, 0.007, 0.004],
        [0.007, 0.005, 0.003],
        [0.006, 0.004, 0.003],
        [0.006, 0.004, 0.003],
        [0.007, 0.005, 0.003],
    ])

    def helm_at(q, s):
        q, s = np.broadcast_arrays(np.asarray(q, float), np.asarray(s, float))
        u = np.minimum(np.abs(q), 2.99999)
        i = u.astype(int)
        t = u - i
        g = lambda f, k: np.take_along_axis(f(s), k[..., None], -1)[..., 0]
        x0, x1 = g(_cx, i), g(_cx, i + 1)
        h0, h1 = g(_ch, i), g(_ch, i + 1)
        fl = g(_flute, i) * 4 * t * (1 - t)
        x = x0 + (x1 - x0) * t
        h = h0 + (h1 - h0) * t - fl
        a = np.radians(_an(s))
        P = np.stack([np.sign(q) * x, HEAD_Y - h * np.cos(a), _oz(s) + h * np.sin(a)], -1)
        # Ensure clean clearance over male skull mesh
        d = unit(P - c_head)
        r = np.linalg.norm(P - c_head, axis=-1)
        k_out = np.zeros(r.shape)
        for j in np.ndindex(r.shape):
            o = body.headm.ray_cast(Vector(c_head + d[j] * 0.30), Vector(-d[j]), 0.30)
            if o[0] is not None and P[j][2] > 1.70:
                k_out[j] = max(0.0, 0.30 - o[3] + 0.009 - r[j])
        return P + d * k_out[..., None]

    def helm_n(q, s):
        f = lambda a, b: helm_at(np.clip(a, -2.99, 2.99), np.clip(b, 0.0, 5.0))
        n = unit(np.cross(f(q + 0.22, s) - f(q - 0.22, s), f(q, s + 0.08) - f(q, s - 0.08)))
        o = f(q, s) - np.array([0.0, HEAD_Y, 1.76])
        return np.where((n * o).sum(-1, keepdims=True) < 0, -n, n)

    QN = np.array([0.0, 0.08, 0.22, 0.40, 0.60, 0.78, 0.92])
    QC = np.concatenate([i + QN for i in range(-3, 3)] + [[3.0]])
    huv = lambda q, s: np.dstack([(q + 3.0) / 6.0, 0.25 + 0.74 * np.clip(s, 0.0, 5.0) / 5.0])

    # Dark inner liner under all helmet lames
    s_in = np.linspace(0.00, 4.85, 32)[:, None]
    q_in = np.broadcast_to(QC, (32, len(QC)))
    s_in = np.broadcast_to(s_in, q_in.shape)
    Pi, ni = helm_at(q_in, s_in), helm_n(q_in, s_in)
    pc.cloth(Cloth("helm_liner", Pi - ni * 0.003, np.dstack([q_in * 0.1, s_in * 0.12]), "dhide", np.broadcast_to(w, q_in.shape + (NB,)).copy()))

    # 6 overlapping scalloped horizontal dragon-scale tiers from front brow (0.0) over crown to flared V-pointed nape (5.0)!
    # Matches Side View & Back View of 01. HELMET (sharp scalloped V-points on every ridge, overlapping outward!)
    def edge_scallop(vals, arch_dip):
        def f(q):
            u = np.minimum(np.abs(np.asarray(q, float)), 2.99999)
            i = u.astype(int)
            t = u - i
            v_ = np.array(vals)
            a_ = np.array(arch_dip)
            return v_[i] + (v_[i + 1] - v_[i]) * t + a_[i] * np.sin(np.pi * t) ** 0.75
        return f

    # Lower edges of the 6 overlapping tiers (front peak -> crown -> 4 back lobster-tail tiers)
    E = [
        edge_scallop([0.00, 0.00, 0.00, 0.00], [0.0, 0.0, 0.0]),         # brow front
        edge_scallop([0.92, 0.86, 1.05, 1.25], [-0.14, -0.12, -0.06]),   # front crown tier
        edge_scallop([1.85, 1.78, 1.98, 2.22], [-0.16, -0.14, -0.08]),   # top crown tier
        edge_scallop([2.75, 2.68, 2.92, 3.16], [-0.18, -0.16, -0.10]),   # upper back tier
        edge_scallop([3.58, 3.48, 3.76, 3.96], [-0.22, -0.18, -0.12]),   # mid back tier
        edge_scallop([4.32, 4.18, 4.44, 4.62], [-0.24, -0.20, -0.12]),   # lower back tier
        edge_scallop([5.00, 4.78, 4.88, 4.95], [-0.16, -0.10, -0.04]),   # flared V-pointed nape hem!
    ]
    # Build from bottom nape (k=5) upward to front brow (k=0) so upper tiers overlap cleanly over lower tiers (Side/Back view)
    for k in reversed(range(6)):
        nt_k = 8 if FAST else 12
        t = np.linspace(0, 1, nt_k)[:, None]
        q = np.broadcast_to(QC, (nt_k, len(QC)))
        s_lo = E[k + 1](QC)
        s_hi = np.maximum(0.0, E[k](QC) - (0.28 if k > 0 else 0.0))
        s = s_lo[None] + (s_hi - s_lo)[None] * t
        P, n = helm_at(q, s), helm_n(q, s)
        # Step outward at each tier's scalloped lower edge (t=0) for crisp 3D lobster-tail shadow!
        step_out = 0.002 + 0.0085 * (1 - t) ** 1.35
        P = P + n * step_out[..., None]
        splate(pc, P, n, w, huv(q, s), "helm3", thick=0.0034, edge=None, name=f"helm_tier_{k}")
        # Rubbed rim along scalloped edge + longitudinal ridge highlights on ridges -2..+2
        pc.ribbon(P[0] + n[0] * 0.0005, n[0], w, 0.0038 if k == 5 else 0.0030, 0.0025, "hrim", "helm3", seg=5, tag="rim")
        for r_idx in range(-2, 3):
            j_r = (r_idx + 3) * len(QN)
            pc.ribbon(P[:, j_r] + n[:, j_r] * 0.0004, n[:, j_r], w, 0.0026, 0.0020, "hrim", "helm3", seg=5, tag="ridge")

    # Sleek V-pointed riveted brass brow band curving back to ear-cutout arches (01. HELMET Front & Side View!)
    A_b = np.linspace(-92, 92, 53)
    t_b = np.linspace(0, 1, 6)[:, None]
    r_b = np.abs(A_b)
    # Sharp central V-dip over nose, arching slightly over brows, curving cleanly over ear-cutout at temple
    z_lo = 1.772 + 0.017 * sstep(0, 24, r_b) - 0.014 * sstep(48, 86, r_b)
    z_hi = z_lo + 0.024 + 0.006 * np.exp(-(r_b / 9.0) ** 2)
    Zb = z_lo[None] + (z_hi - z_lo)[None] * t_b
    ab = np.radians(A_b)[None]
    Rb = np.full(Zb.shape, 0.115)
    for ii in np.ndindex(Zb.shape):
        d_ = np.array([np.sin(ab[0, ii[1]]), -np.cos(ab[0, ii[1]]), 0.0])
        h = body.headm.ray_cast(Vector(np.array([0.0, HEAD_Y, Zb[ii]]) + d_ * 0.25), Vector(-d_), 0.25)
        if h[0] is not None:
            Rb[ii] = 0.25 - h[3]
    Rb = np.maximum(gaussian_filter(Rb, (1.0, 1.5), mode="nearest"), Rb) + 0.032 + 0.009 * np.exp(-(A_b / 8.0) ** 2)[None]
    Pb = np.stack([Rb * np.sin(ab), HEAD_Y - Rb * np.cos(ab), Zb], -1)
    nb = unit(np.stack([np.sin(ab) * np.ones_like(Zb), -np.cos(ab) * np.ones_like(Zb), np.zeros_like(Zb)], -1))
    splate(pc, Pb, nb, w, np.dstack([np.broadcast_to((A_b + 92) / 184, Zb.shape), 0.005 + 0.090 * np.broadcast_to(t_b, Zb.shape)]),
           "helm3", thick=0.0046, edge=None, name="brow_band")
    pc.ribbon(Pb[0] + nb[0] * 0.0005, nb[0], w, 0.0038, 0.0030, "plain", seg=5, tag="brassrim")
    for ang_r in (-76, -54, -34, -16, 0, 16, 34, 54, 76):
        j = int(np.argmin(np.abs(A_b - ang_r)))
        rivets(pc, [Pb[3, j] + nb[3, j] * 0.001], [nb[3, j]], [w], 0.0034)

    # Angular sculpted cheek guards (Front & Side View: forward-swept jaw points, ear cutout behind, chin strap)
    for sg in (1, -1):
        tc = np.linspace(0, 1, 14)
        qc = np.linspace(0, 1, 12)
        Tc, Qc = np.meshgrid(tc, qc, indexing="ij")
        # Front edge sweeps inward toward jaw point (z=1.648 at A=28 deg), back edge drops behind cheekbone to A=92 deg
        Zc = 1.648 + (1.786 - 1.648) * Tc + 0.022 * Qc * (1 - Tc)
        Ac = (28.0 + 18.0 * Tc) * (1 - Qc) + (96.0 + 8.0 * Tc) * Qc
        Rc = np.full(Zc.shape, 0.106)
        for ii in np.ndindex(Zc.shape):
            d_ = np.array([sg * np.sin(np.radians(Ac[ii])), -np.cos(np.radians(Ac[ii])), 0.0])
            h = body.headm.ray_cast(Vector(np.array([0.0, HEAD_Y, Zc[ii]]) + d_ * 0.25), Vector(-d_), 0.25)
            if h[0] is not None:
                Rc[ii] = 0.25 - h[3]
        Rc = np.maximum(gaussian_filter(Rc, (1.2, 1.2), mode="nearest"), Rc) + 0.0175
        ac_r = np.radians(Ac)
        Pc = np.stack([sg * Rc * np.sin(ac_r), HEAD_Y - Rc * np.cos(ac_r), Zc], -1)
        nc = unit(np.stack([sg * np.sin(ac_r), -np.cos(ac_r), np.zeros_like(Zc)], -1))
        splate(pc, Pc, nc, w, np.dstack([0.48 * Tc + 0.01, 0.105 + 0.120 * Qc]), "helm3", thick=0.0040, ew=0.0038, name=f"cheek_{sg}")

    u_ch = np.linspace(-1, 1, 21)
    ang_ch = u_ch * np.radians(44.0)
    z_ch = 1.630 + 0.026 * u_ch ** 2
    r_ch = 0.088 + 0.017 * u_ch ** 2
    P_ch = np.column_stack([r_ch * np.sin(ang_ch), HEAD_Y - r_ch * np.cos(ang_ch), z_ch])
    N_ch = unit(np.column_stack([np.sin(ang_ch), -np.cos(ang_ch), np.full_like(u_ch, -0.35)]))
    pc.ribbon(P_ch, N_ch, w, 0.013, 0.0034, "strap", flat=True, tag="chin_strap")
    return pc


# ================================================================ 02. CHEST ARMOR (Front, Side, Back Breakdown)
CTOP = per([0, 25, 48, 66, 82, 98, 118, 145, 180],
           [1.525, 1.535, 1.552, 1.535, 1.445, 1.415, 1.485, 1.548, 1.555])
CBOT = per([0, 35, 70, 110, 145, 180], [1.295, 1.288, 1.275, 1.275, 1.288, 1.300])


def pauldron_lames(pc, sg, with_crest=False):
    """4 crisp, architectural overlapping scalloped dragon-scale lames over the deltoid (02. CHEST ARMOR Side/Front/Back View)."""
    G = limb(f"p_{sg}", "arm", sg, 0.44, 0.13)
    s_n = SIDE[sg]
    w_sh = bone(**{s_n + "Shoulder": 0.74, s_n + "Arm": 0.26})
    w_arm = bone(**{s_n + "Shoulder": 0.28, s_n + "Arm": 0.72})
    # 4 clean overlapping scalloped lames stepping smoothly down the shoulder (Side View of 02. CHEST ARMOR!)
    tiers = [
        (0.382, 0.285, 96, 0.021, 0.009, (0, 2), w_arm, 5),
        (0.335, 0.232, 98, 0.029, 0.011, (0, 1), w_sh, 5),
        (0.282, 0.182, 96, 0.037, 0.012, (0, 0), w_sh, 4),
        (0.232, 0.142, 90, 0.045, 0.011, (1, 0), w_sh, 3),
    ]
    for k, (x_lo, x_hi, half, lift, flare, uvc, W_t, n_sc) in enumerate(tiers):
        scalloped_lame(pc, G, -half, half,
                       lambda q, x0=x_lo: x0 - 0.020 * np.abs(2 * q - 1) ** 1.4,
                       lambda q, x1=x_hi: x1 + 0.010 * np.abs(2 * q - 1) ** 1.2,
                       n_sc, -0.024, lift, flare, uvc, W_over=W_t, rib=0.0052, flare=0.006, nt=8, name=f"pauld_{sg}_{k}")
    if with_crest:
        # Sweeping sculpted dragon-wing crest rising smoothly along the inner left pauldron (02. CHEST ARMOR Front & Back View)
        q = np.linspace(0, 1, 29)
        t = np.linspace(0, 1, 8)
        T, Q = np.meshgrid(t, q, indexing="ij")
        a = 2 * Q - 1
        r = np.abs(a)
        A = a * 96
        B = (0.242 - 0.015 * r) * (1 - T) + (0.155 + 0.014 * r) * T
        P, N, _ = on(G, A, B, 0.050 + 0.005 * (1 - T))
        crest = np.clip(1 - r ** 1.3, 0, 1) ** 1.3 * T ** 1.2
        P = P + np.array([-0.024 * sg, 0.0, 0.048]) * crest[..., None] + N * (0.009 * T ** 2)[..., None]
        n = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
        n = n if (n * N).sum() > 0 else -n
        c = splate(pc, P, n, bone(**{s_n + "Shoulder": 1.0}), cell(1, 1, Q, T), thick=0.0044, ew=0.0058, name="crestL")
        riv(pc, c, [(0.45, 0.16), (0.45, 0.50), (0.45, 0.84)], 0.0042)


def chest():
    pc = MPiece("m_chest_" + OUTFIT)
    # 1. Dark charcoal quilted under-tunic & full sleeves (running cleanly into bracers)
    skin_layer(pc, "quilt3", lambda V: (np.abs(V[:, 0]) < 0.27) & (V[:, 2] > 1.02) & (V[:, 2] < 1.65),
               [((0, 0, 1.055), (0, 0, -1)), ((0.215, 0, 0), (1, 0, 0)), ((-0.215, 0, 0), (-1, 0, 0)), ((0, -0.02, 1.615), (0, -0.18, 0.98))],
               lift=0.0155, smooth=10, uv=torso_uv, period=1.0, tag="coat")
    for sg in (1, -1):
        skin_layer(pc, "quilt3", lambda V: (V[:, 0] * sg > 0.15) & (V[:, 0] * sg < 0.72) & (V[:, 2] > 1.32),
                   [((sg * 0.172, 0, 0), (-sg, 0, 0)), ((sg * 0.695, 0, 0), (sg, 0, 0))],
                   lift=0.0095, smooth=8, uv=arm_uv, period=0.28, tag="sleeve")
        # Riveted leather bicep cuff right below the pauldron (02. CHEST ARMOR Front & Back View!)
        G_arm = limb("bicep", "arm", sg, 0.25, 0.45)
        ph = np.linspace(0, 360, 36, endpoint=False)
        P, N, w = on(G_arm, ph, 0 * ph + 0.392, 0.0125)
        pc.ribbon(P, N, w, 0.022, 0.0042, "strap", closed=True, flat=True, tag="bicep_cuff")

    # 2. High armored mandarin collar with front V-notch & rolled leather rim (02. CHEST ARMOR Front & Side View, ZERO exposed neck!)
    q = np.linspace(0, 1, int(72 * F_))
    t = np.linspace(0, 1, 14)
    T, Q = np.meshgrid(t, q, indexing="ij")
    A = -180 + 360 * Q
    a = np.radians(A)
    bk = 0.5 - 0.5 * np.cos(a)
    # Subtle front V-notch right below chin while keeping entire neck completely covered up to jawline/nape!
    v_notch = 0.014 * np.exp(-(A / 16.0) ** 2) * T
    Z = 1.495 + (1.652 + 0.022 * bk - v_notch - 1.495) * T
    r = np.interp(T, [0.0, 0.30, 0.70, 1.0], [0.106, 0.086, 0.076, 0.075]) + 0.005 * bk
    P = np.stack([r * np.sin(a), NECK_Y - r * np.cos(a), Z], -1)
    P_f = P.reshape(-1, 3)
    d_n, n_n, _ = B.signed(body.bvh, P_f)
    P = (P_f + n_n * np.clip(0.0095 - d_n, 0.0, 0.028)[:, None]).reshape(P.shape)
    col_c = Cloth("collar", P, np.dstack([a * 0.09, Z]) / 0.28, "dhide",
                  smooth_grid(drop_arms(body.weights(P.reshape(-1, 3)).reshape(P.shape[:2] + (NB,))), 8, wrap=True), wrap=True)
    col_c.N = unit(np.stack([np.sin(a), -np.cos(a), 0 * a + 0.12], -1))
    plate(pc, col_c, 0.0048, "plain", 0.0072)
    pc.ribbon(P[-1] + col_c.N[-1] * 0.0025, col_c.N[-1], col_c.W[-1], 0.014, 0.0065, "strap", closed=True, tag="collar_rim")

    # 3. Dark leather lower abdomen + 3 bold keeled amber-gold V-chevron belly plates (Front & Back View of 02. CHEST ARMOR!)
    Bo = tgrid("bodice", per([0, 180], [1.075, 1.075]), per([0, 180], [1.335, 1.335]), 0.0150, "torso3", nv=22,
               uv=lambda T, Z: np.dstack([(T + 180) / 360, 0.5 * (0.02 + 0.96 * (Z - 1.06) / 0.28)]))
    plate(pc, Bo, 0.0032, "plain", 0.0065)
    for mid, hw in ((0, 44), (180, 46)):
        for k, z0 in enumerate((1.148, 1.196, 1.244)):
            chevron_plate(pc, Bo, mid - hw, mid + hw, z0, z0 + 0.056, 0.036,
                          0.0042 + 0.0018 * k, 0.0034, (3, k % 2), nt=8, nq=15, rib=0.0055, name=f"belly_{mid}_{k}")

    # 4. Sculpted continuous scalloped dragon-scale cuirass (Front & Back View of 02. CHEST ARMOR: 3 wide fluted scalloped lames!)
    Cu = tgrid("cuirass", CBOT, CTOP, lambda T, Z: 0.0205 + 0.0065 * np.exp(-(Z - CBOT(T)) / 0.022), "torso3", nv=38,
               uv=lambda T, Z: np.dstack([(T + 180) / 360, 0.5 + 0.5 * (0.02 + 0.96 * (Z - 1.24) / 0.34)]))
    plate(pc, Cu, 0.0038, "plain", 0.0085)
    for mid, hw_m in ((0, 1.0), (180, 1.08)):
        # 3 continuous overlapping scalloped crimson dragon-scale plates across chest & back (exact match to 02. CHEST ARMOR!)
        scalloped_lame(pc, Cu, mid - 56 * hw_m, mid + 56 * hw_m,
                       lambda q: 1.308 + 0.024 * np.abs(2 * q - 1), lambda q: 1.392 + 0.012 * np.abs(2 * q - 1),
                       4, 0.018, 0.0028, 0.0035, (1, 2), rib=0.0048, nt=8, name=f"c_lame_lo_{mid}")
        scalloped_lame(pc, Cu, mid - 68 * hw_m, mid + 68 * hw_m,
                       lambda q: 1.368 + 0.022 * np.abs(2 * q - 1), lambda q: 1.462 + 0.010 * np.abs(2 * q - 1),
                       6, 0.020, 0.0050, 0.0040, (1, 0), rib=0.0052, nt=9, name=f"c_lame_mid_{mid}")
        scalloped_lame(pc, Cu, mid - 54 * hw_m, mid + 54 * hw_m,
                       lambda q: 1.442 + 0.032 * np.abs(2 * q - 1) ** 1.3, lambda q: 1.525 + 0.010 * np.abs(2 * q - 1),
                       4, 0.018, 0.0072, 0.0042, (1, 1), rib=0.0050, nt=8, name=f"c_lame_hi_{mid}")

    # 5. Heavy cross-chest buckled leather X-harness with off-center front brass ring & centered back brass ring
    bv = bvh_of(pc)
    RF = (-10.0, 1.395)
    RB = (180.0, 1.402)
    strap_paths = [
        [(-44, 1.540), (-24, 1.465), RF, (35, 1.335), (88, 1.285)],
        [(46, 1.540), (20, 1.460), RF, (-42, 1.335), (-88, 1.290)],
        [(224, 1.540), (202, 1.465), RB, (145, 1.335), (92, 1.285)],
        [(136, 1.540), (158, 1.465), RB, (215, 1.335), (268, 1.290)],
    ]
    for idx, pts in enumerate(strap_paths):
        T_p, Z_p = pathtz(pts, 44)
        P_p, O_p = around(bv, T_p, Z_p, 0.0046, 2.2)
        w_p = TW(T_p, Z_p)
        pc.ribbon(P_p, O_p, w_p, 0.034, 0.0050, "strap", flat=True, tag="harness")
        if idx < 2:
            bi_ = 12 if idx == 0 else 10
            buckle(pc, P_p[bi_] + O_p[bi_] * 0.003, O_p[bi_], P_p[bi_ + 1] - P_p[bi_ - 1], w_p[bi_], 0.042)
            rivets(pc, [P_p[5] + O_p[5] * 0.002, P_p[-6] + O_p[-6] * 0.002], [O_p[5], O_p[-6]], [w_p[5], w_p[-6]], 0.0044)
    for f_r in (RF, RB):
        P_r, O_r = around(bv, np.array([f_r[0] - 8, f_r[0], f_r[0] + 8]), np.array([f_r[1]] * 3), 0.0080)
        pc.torus(P_r[1], O_r[1], 0.025, 0.0040, TW(np.array([f_r[0]]), np.array([f_r[1]]))[0], seg=24, ring=7, tag="ring")

    # 6. Layered scalloped dragon-scale pauldrons (left with sweeping dragon-wing crest, right without)
    pauldron_lames(pc, 1, with_crest=True)
    pauldron_lames(pc, -1, with_crest=False)
    return pc


# ================================================================ WAIST (Belt & Pouches of 04. LEG ARMOR)
def waist():
    pc = MPiece("m_waist_" + OUTFIT)
    g = tgrid("girdle",
              per([0, 45, 90, 180], [1.030, 1.045, 1.055, 1.040]),
              per([0, 45, 90, 180], [1.158, 1.168, 1.170, 1.162]),
              0.024, "ldark", nv=14, W=lambda t, z: hipW(t, np.clip(z, WZ[0], WZ[-1])))
    plate(pc, g, 0.0038, "plain", 0.0080)

    R2 = lambda t, z: TR(t, np.clip(np.asarray(z, float), TZ[0], TZ[-1]))
    belt(pc, 1.124, 0.046, 0.0055, 0.028, R=R2, buckle_th=-14.0, buckle_size=1.30, tongue=0.26, tongue_th=-8.0, holes=5, loops=(), clear=0.025)
    belt(pc, lambda t: 1.078 + 0.026 * np.sin(np.radians(t - 15.0)), 0.038, 0.0050, 0.033, R=R2, buckle_th=None)

    for th in (-34.0, 36.0):
        z = np.linspace(1.145, 1.025, 14)
        t = np.full(14, th)
        r = TR(t, z) + 0.037
        P = pol(t, z, r)
        O = radial(t)
        w = hipW(t, np.clip(z, WZ[0], WZ[-1]))
        pc.ribbon(P, O, w[7], 0.026, 0.0044, "strap", flat=True, tag="hanger")
        rivets(pc, [P[10] + O[10] * 0.002], [O[10]], [w[7]], 0.0044)
        pc.torus(P[-1] + DOWN * 0.017 + O[-1] * 0.002, unit(O[-1] + UP * 0.12), 0.021, 0.0032, w[7], seg=22, ring=7, tag="ring")

    # Rectangular flat-seated hip saddle-bag pouches (04. LEG ARMOR Side View!)
    for th, sc in ((-84.0, 0.96), (84.0, 0.88)):
        zt = 1.080
        t = np.array([th])
        r = float(TR(t, np.array([zt]))[0] + 0.024)
        p = pol(t, np.array([zt]), np.array([r]))[0]
        o = radial(t)[0]
        w = hipW(t, np.array([1.08]))[0]
        pouch(pc, p, o, w, 0.092 * sc, 0.110 * sc, 0.042 * sc, "lbrown", "lbrown")
    return pc


# ================================================================ 04. LEG ARMOR (Trousers, Tassets, Knee Cops)
_lz = np.arange(0.10, 0.90, 0.03)
_lc = {}
for _s in (1, -1):
    _v = body.V[body.mask([SIDE[_s] + b for b in ("UpLeg", "Leg", "Foot")]) > 0.5]
    _q = [_v[np.abs(_v[:, 2] - z) < 0.015] for z in _lz]
    _lc[_s] = np.array([(q.min(0) + q.max(0))[:2] / 2 for q in _q])


def legs_uv(V):
    s = np.where(V[:, 0] >= 0, 1, -1)
    cx, c_y = (np.where(s > 0, np.interp(V[:, 2], _lz, _lc[1][:, k]), np.interp(V[:, 2], _lz, _lc[-1][:, k])) for k in (0, 1))
    a = np.arctan2(V[:, 1] - c_y, -(V[:, 0] - cx) * s)
    return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.55, V[:, 2]])


def legs():
    pc = MPiece("m_legs_" + OUTFIT)
    run_ = run_extra(0.0095, 0.0075, 0.014)
    skin_layer(pc, "quilt3", lambda V: (V[:, 2] > 0.09) & (V[:, 2] < 1.15) & (body.arm_w < 0.02),
               [((0, 0, 1.115), (0, 0, 1)), ((0, 0, 0.135), (0, 0, -1))],
               lift=0.0085, smooth=8, extra=lambda V, N: run_(V, N) * sstep(0.42, 0.52, V[:, 2]) + 0.005 * sstep(0.95, 0.55, V[:, 2]),
               uv=legs_uv, period=0.55, tag="trousers")

    for sg in (1, -1):
        def tasset_flap(name, a_in0, a_in1, a_out0, a_out1, z_bot, lay, mat, nv, nu):
            nv, nu = int(nv * F_), int(nu * F_)
            V, A = np.meshgrid(np.linspace(0, 1, nv), np.linspace(0, 1, nu), indexing="ij")
            Z = z_bot + (1.080 - z_bot) * V
            s_v = sstep(1.06, z_bot, Z)
            # Clean front AND back V-openings matching 04. LEG ARMOR Front & Back View!
            T_ang = (a_in0 + (a_in1 - a_in0) * s_v) * (1 - A) + (a_out0 + (a_out1 - a_out0) * s_v) * A
            r = skirtR(T_ang * sg, Z) + lay + 0.014 * s_v
            U = np.dstack([np.radians(T_ang) * 0.22, Z]) * tile(mat)
            return Cloth(name, pol(T_ang * sg, Z, r), U, mat, skirtW(T_ang * sg, Z, sg))

        red = tasset_flap("red_trim", 10.0, 28.0, 174.0, 162.0, 0.648, 0.014, "redcloth", 26, 44)
        pc.cloth(red)
        q = tasset_flap("diamond_flap", 15.0, 34.0, 169.0, 156.0, 0.664, 0.020, "diamond3", 36, 56)
        q.N = outward(q)
        plate(pc, q, 0.0032, "strap", 0.012)

        # 4 overlapping rows of deeply keeled diamond dragon-scales wrapping front, side, and back (04. LEG ARMOR Front/Side/Back!)
        rng = np.random.default_rng(41 + sg)
        t_s = np.linspace(0, 1, 6)
        q_s = np.linspace(-1, 1, 5)
        Ts, Xs = np.meshgrid(t_s, q_s, indexing="ij")
        prof = np.interp(Ts, [0, 0.12, 0.35, 0.65, 1], [0.04, 0.48, 0.96, 1.06, 0.96])
        for k in reversed(range(4)):
            n_sc = 8
            zt = 0.955 - 0.056 * k
            a0, a1 = 24.0 + 3.0 * k, 158.0 - 2.5 * k
            w_sc = (a1 - a0) / n_sc
            for i in range(n_sc):
                f_i = (i + 0.5) / n_sc
                A = a0 + (a1 - a0) * f_i + Xs * prof * w_sc * 0.62
                Z = zt + Ts * 0.095
                lay = 0.028 + 0.0022 * (3 - k) + 0.0075 * (1 - Ts) ** 1.2 + 0.0052 * (1 - np.abs(Xs)) * np.sin(np.pi * np.clip(0.15 + 0.7 * Ts, 0, 1))
                P = pol(A * sg, Z, skirtR(A * sg, Z) + lay)
                N = unit(radial(A * sg) + UP * 0.12)
                W = skirtW(np.array([(a0 + (a1 - a0) * f_i) * sg]), np.array([zt + 0.04]), sg)[0]
                row_c = 0 if (i + k) % 3 == 0 else (1 if (i + k) % 3 == 1 else 2)
                splate(pc, P, N, W, cell(row_c, int(rng.integers(0, 4)), 0.5 + 0.45 * Xs, Ts), thick=0.0028, edge=None, name="tasset_sc")
                j_e = lambda Y: np.concatenate([Y[4:0:-1, 0], Y[0, 2:3], Y[1:5, -1]])
                pc.ribbon(j_e(P) + j_e(N) * 0.0003, j_e(N), W, 0.0036, 0.0024, "plain", seg=4, tag="tasset_edge")

        # Domed sharply pointed crimson knee cop with curved outer wing-flange & rear buckled strap (04. LEG ARMOR Side & Back View!)
        o = cop(pc, "knee", sg, length=0.132, span=168, lift=0.021, bulge=0.020, ridge=0.011, lame=0.056, wing=0.020,
                shape=lambda q_: -0.22 * (1 - abs(2 * q_ - 1)) ** 1.1 + 0.05, mat="dhide", rim=0.0065)
        riv(pc, o, [(0.08, 0.18), (0.08, 0.82), (0.92, 0.18), (0.92, 0.82)], 0.0038)
        G = limb("leg", "leg", sg, 0.12, 0.82)
        a_st = np.linspace(72, 288, 32)
        P, N, _ = on(G, a_st, 0 * a_st + 0.565, 0.0165)
        pc.ribbon(P, N, bone(**{SIDE[sg] + "UpLeg": 1.0}), 0.022, 0.0040, "strap", flat=True, tag="knee_strap")
        buckle(pc, P[4] + N[4] * 0.003, N[4], P[5] - P[3], bone(**{SIDE[sg] + "UpLeg": 1.0}), 0.024)

    b = tgrid("waistband", per([0, 180], [1.055, 1.055]), per([0, 180], [1.112, 1.112]), 0.0155, "ldark", nv=10, W=lambda t, z: hipW(t, z))
    plate(pc, b, 0.0030, "plain", 0.0065)
    return pc


# ================================================================ 03. GLOVES (Front, Side, Back Breakdown)
def hands(sg):
    pc = MPiece(f"m_hands_{OUTFIT}." + ("L" if sg > 0 else "R"))
    s = SIDE[sg]
    fa, hd = bone(**{s + "ForeArm": 1.0}), bone(**{s + "Hand": 1.0})
    # Stitched dark-brown leather glove
    V, N, F, W = skin_layer(pc, "lbrown", lambda V: V[:, 0] * sg > 0.64, [((sg * 0.675, 0, 0), (-sg, 0, 0))],
                            lift=0.0046, smooth=3, tag="glove")
    # Flared dark pebbled leather vambrace cuff (03. GLOVES Front/Side/Back View)
    off = lambda x: 0.0140 + 0.012 * sstep(0.68, 0.49, x)
    X0, X1 = 0.718, 0.495
    b = limb_grid("bracer", "arm", sg, X0, X1, lambda v, p: off(X0 + (X1 - X0) * v), "crackle", nv=22, nu=56)
    b.W = np.broadcast_to(fa, b.P.shape[:2] + (NB,)).copy()
    plate(pc, b, 0.0035, "plain", 0.0065)

    # Tapered dorsal spine of 5 sharply V-pointed overlapping crimson dragon-scale plates along outer forearm (03. GLOVES Back & Side View!)
    G = limb("arm", "arm", sg, 0.73, 0.46)
    q = np.linspace(0, 1, 13)
    t = np.linspace(0, 1, 7)
    T, Q = np.meshgrid(t, q, indexing="ij")
    m = np.abs(2 * Q - 1)
    for k, (x0, x1) in enumerate(((0.555, 0.495), (0.598, 0.538), (0.640, 0.580), (0.680, 0.622), (0.715, 0.660))):
        A = -58 + 116 * Q
        hi = x1 + 0.028 * m ** 1.15
        B = x0 + (hi - x0) * T
        P, n, _ = on(G, A, B, off(B) + 0.0038 + 0.0014 * k + 0.0065 * (1 - m) ** 1.6 + 0.004 * (1 - T))
        c = splate(pc, P, n, fa, cell(1 if k % 2 else 0, k % 4, Q, 0.12 + 0.80 * (1 - T)), thick=0.0030, ew=0.0042, name=f"vambrace_{k}")
        if k in (0, 2, 4):
            riv(pc, c, [(0.30, 0.12), (0.30, 0.88)], 0.0034)

    # 2 buckled leather straps wrapping the inner forearm (03. GLOVES Side View!)
    for x in (0.545, 0.665):
        a = np.linspace(55, 305, 28)
        P, n, _ = on(G, a, 0 * a + x, off(x) + 0.0035)
        pc.ribbon(P, n, fa, 0.017, 0.0038, "strap", flat=True, tag="strap")
        buckle(pc, P[7] + n[7] * 0.003, n[7], P[8] - P[6], fa, 0.020)

    # Sculpted back-of-hand guard plate & knuckle ridge (03. GLOVES Back View)
    bv = BVHTree.FromPolygons(V.tolist(), [tuple(f) for f in F])
    lo = lambda x: V[np.abs(V[:, 0] * sg - x) < 0.008]
    xs = np.linspace(0.808, 0.735, 7)
    P = np.zeros((7, 11, 3))
    for i, x in enumerate(xs):
        r = lo(x)
        if len(r) < 3:
            P[i] = np.nan
            continue
        ya, yb = r[r[:, 2] > np.median(r[:, 2]) - 0.004][:, 1].min(), r[:, 1].max()
        c_, h = (ya + yb) / 2, min((yb - ya) / 2, 0.048) * 0.82
        for j, u in enumerate(np.linspace(-1, 1, 11)):
            hit = bv.ray_cast(Vector((sg * x, c_ + u * h, 1.62)), Vector((0, 0, -1)))
            P[i, j] = [sg * x, c_ + u * h, np.nan if hit[0] is None else hit[0].z]
    z = P[..., 2]
    if np.isfinite(z).any():
        z = np.where(np.isfinite(z), z, np.nanmin(z))
        z = np.maximum(gaussian_filter(z, 1.2, mode="nearest"), z - 0.001)
        T, Q = np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 1, 11), indexing="ij")
        P[..., 2] = z + 0.0048 + 0.0026 * (1 - np.abs(2 * Q - 1))
        n = np.zeros_like(P)
        n[..., 2] = 1
        n[..., 1] = (Q - 0.5) * 0.7
        c = splate(pc, P, unit(n), hd, cell(2, 3, Q, T), thick=0.0034, ew=0.0042, name="handplate")
        riv(pc, c, [(0.25, 0.14), (0.75, 0.14), (0.25, 0.86), (0.75, 0.86)], 0.0034)
    return pc


# ================================================================ 05. BOOTS (Front, Side, Back Breakdown)
def feet(sg):
    pc = MPiece(f"m_feet_{OUTFIT}." + ("L" if sg > 0 else "R"))
    s = SIDE[sg]
    lg, ft = bone(**{s + "Leg": 1.0}), bone(**{s + "Foot": 1.0})
    V, N, F = boot(pc, sg, 0.145, "lshoe", "sole3", lift=0.0110, close=0.022)
    for i, (tag, _a, _n) in enumerate(pc.tag):
        if tag == "sole":
            z = pc.v[i][:, 2]
            pc.v[i][:, 2] = np.where(z < 0.004, -0.008, z)
    Q = V[(V[:, 2] < 0.022)][:, :2]
    h = Q[ConvexHull(Q).vertices]
    h = np.vstack([h, h[:1]])
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(h, axis=0).T))])
    u = np.linspace(0, L[-1], 76, endpoint=False)
    O = np.column_stack([np.interp(u, L, h[:, k]) for k in (0, 1)])
    O = np.column_stack([gaussian_filter1d(O[:, k], 2.0, mode="wrap") for k in (0, 1)])
    tn = unit(np.roll(O, -1, 0) - np.roll(O, 1, 0))
    no = np.column_stack([tn[:, 1], -tn[:, 0]])
    no = no * np.sign(((O - O.mean(0)) * no).sum())
    n3 = np.column_stack([no, 0 * u])
    w = body.weights(np.column_stack([O, np.full(76, 0.008)]))
    w = np.column_stack([gaussian_filter1d(w[:, i], 2, mode="wrap") for i in range(NB)])
    pc.ribbon(np.column_stack([O + no * 0.0025, np.full(76, 0.018)]), n3 + UP * 0.6, w, 0.009, 0.005, "plain", mat="lshoe", closed=True, tag="welt")
    pc.ribbon(np.column_stack([O + no * 0.0020, np.full(76, 0.006)]), n3, w, 0.020, 0.012, "plain", mat="sole3", closed=True, flat=True, tag="solewall")

    # Tall sleek dark-brown boot shaft with back seam & 3 buckled outer/back calf straps (05. BOOTS Side & Back View!)
    sh = limb_grid("shaft", "leg", sg, 0.115, 0.452, lambda v, p: 0.0135 + 0.005 * (1 - v) ** 3 + 0.004 * v ** 3, "lboot", nv=24, nu=56)
    sh.W = np.broadcast_to(lg, sh.P.shape[:2] + (NB,)).copy()
    plate(pc, sh, 0.0035, "plain", 0.0065)
    G = limb("shin", "leg", sg, 0.100, 0.468)
    # Reinforced back vertical seam strip (05. BOOTS Back View!)
    P_bk, n_bk, _ = on(G, np.full(24, 180.0), np.linspace(0.125, 0.448, 24), 0.0155)
    pc.ribbon(P_bk, n_bk, lg, 0.012, 0.0040, "strap", flat=True, tag="back_seam")

    # 6 sharply V-pointed, deeply keeled crimson dragon-scale shin plates tapering down the front shin (05. BOOTS Front & Side View!)
    for k, (z0, z1) in enumerate(((0.125, 0.185), (0.175, 0.238), (0.228, 0.292), (0.282, 0.346), (0.336, 0.400), (0.388, 0.456))):
        t_p = np.linspace(0, 1, 7)
        q_p = np.linspace(0, 1, 15)
        Tp, Qp = np.meshgrid(t_p, q_p, indexing="ij")
        m_p = np.abs(2 * Qp - 1)
        hw = 52.0 + 2.5 * k
        A = -hw + 2 * hw * Qp
        lo = z0 - 0.032 * (1 - m_p) ** 1.15
        # Topmost plate (k=5) flares up into a V-notch collar point at the outer corners matching 05. BOOTS Front View!
        hi = z1 - (0.014 * (1 - m_p) ** 1.15 if k < 5 else -0.014 * m_p ** 1.4)
        Z = lo + (hi - lo) * Tp
        off = 0.0175 + 0.0012 * k + 0.0055 * (1 - Tp) + 0.0095 * (1 - m_p) ** 1.8
        P, n, _ = on(G, A, Z, off)
        splate(pc, P, n, lg, cell(1 if k % 2 else 2, k % 4, Qp, Tp), thick=0.0034, ew=0.0044, name=f"greave_{k}")

    # 3 buckled calf straps (05. BOOTS Side & Back View!)
    for z_s in (0.395, 0.295, 0.195):
        a = np.linspace(62, 298, 32)
        P, n, _ = on(G, a, 0 * a + z_s, 0.0185)
        pc.ribbon(P, n, lg, 0.020, 0.0040, "strap", flat=True, tag="strap")
        buckle(pc, P[4] + n[4] * 0.003, n[4], P[5] - P[3], lg, 0.022)
    # Snug leather instep guard across the foot arch (05. BOOTS Front & Side View!)
    c_in = foot_grid("instep", sg, 0.0112, "dhide")
    armor_plate(pc, c_in, lambda q_: 0.42 - 0.04 * (1 - abs(2 * q_ - 1)), 0.76, 0.20, 0.80, 0.0, "dhide", weights=ft, ridge=0.0020, flare=0.0, rim=0.0045, nv=8, nu=14, name="flap")
    return pc


run("leather_tier_3", [("legs", legs), ("chest", chest), ("waist", waist), ("hands", hands), ("feet", feet), ("head", head)],
    ["trim", "edge3", "scale3", "torso3", "dhide", "quilt3", "diamond3", "redcloth", "brass3", "lbrown", "ldark", "lboot", "lshoe", "crackle", "sole3", "helm3"])
