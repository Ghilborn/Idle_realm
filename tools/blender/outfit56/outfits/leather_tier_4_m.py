"""Male Leather Tier 4 (Dragonbone / Bone-Spiked Dragon-Scale Leather) — built from scratch from the 3-view Armor Pieces Breakdown.
Run: blender -b --factory-startup --python-exit-code 1 --python .../leather_tier_4_m.py [-- --fast]
"""
import os, sys, math
os.environ["OUTFIT_SEX"] = "m"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gear import *
from scipy.spatial import ConvexHull

OUTFIT = "leather_tier_4"
F_ = 0.65 if FAST else 1.0

TILE.update(
    dleather=0.45, dhide=0.45, dsoft=0.45, ocloth=0.35, hplate=0.45,
    mail=0.22, fur=0.35, dscale=1.0, rag=1.0, horn=1.0, trim=1.0,
)
if not hasattr(body, "headm"):
    body.headm = body.bvh

# Male body anchors
NECK_Y = float(body.V[(body.V[:, 2] > 1.56) & (body.V[:, 2] < 1.62), 1].mean())
HEAD_Y = float(body.V[body.V[:, 2] > 1.72, 1].mean())

# Torso radius & weights (proven male masculine torso shell)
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


def bvh_of(pc):
    return BVHTree.FromPolygons(np.vstack(pc.v).tolist(), pc.f)


class MPiece(Piece):
    pass


def cell(row, col, u, v):
    u, v = np.broadcast_arrays(u, v)
    return np.dstack([(col + 0.06 + 0.88 * u) / 4.0, (row + 0.06 + 0.88 * v) / 2.0])


def splate(pc, P, N, W, uv, mat="dscale", thick=0.0032, edge="strap", ew=0.0040, name="pl"):
    c = Cloth(name, P, uv, mat, np.broadcast_to(W, P.shape[:2] + (NB,)).copy() if W.ndim == 1 else W)
    c.N = N
    if edge is None:
        pc.cloth(c)
    else:
        plate(pc, c, thick, "strap" if edge == "all" else edge, ew)
    return c


def riv(pc, c, pts, r=0.0038):
    a, b = c.P.shape[:2]
    for t, q in pts:
        p, n = c.at(t * (a - 1), q * (b - 1)), unit(c.at(t * (a - 1), q * (b - 1), c.N))
        rivets(pc, [p], [n], [c.at(t * (a - 1), q * (b - 1), c.W)], r)


def bone_spike(pc, p0, dir_v, curve_v, length, r0, w, n_seg=7, n_ring=8, tag="spike"):
    """Curved tapered dragonbone horn/fang/tooth using the streaked 'horn' texture (v=0 root -> v=1 ivory tip)."""
    d = unit(np.asarray(dir_v, float))
    cv = np.asarray(curve_v, float)
    cv = cv - (cv @ d) * d
    if np.linalg.norm(cv) < 1e-6:
        cv = unit(np.cross(d, UP if abs(d[2]) < 0.8 else np.array([1.0, 0.0, 0.0])))
    else:
        cv = unit(cv)
    t = np.linspace(0.0, 1.0, n_seg)
    ang = np.linspace(0.0, 2 * np.pi, n_ring, endpoint=False)
    P = np.zeros((n_seg, n_ring, 3))
    UV = np.zeros((n_seg, n_ring, 2))
    for i, ti in enumerate(t):
        center = np.asarray(p0, float) + d * (length * ti) + cv * (length * 0.28 * (ti ** 2.0))
        tang = unit(d + cv * (0.56 * ti))
        b1 = unit(cv - (cv @ tang) * tang)
        b2 = unit(np.cross(tang, b1))
        rad = r0 * ((1.0 - ti) ** 0.78) + 0.0005
        for j, a in enumerate(ang):
            P[i, j] = center + rad * (np.cos(a) * b1 + np.sin(a) * b2)
            UV[i, j] = [j / float(n_ring), ti]
    c = Cloth(tag, P, UV, "horn", np.broadcast_to(w, P.shape[:2] + (NB,)).copy(), wrap=True)
    pc.cloth(c)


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


def tgrid(name, zb, zt, off, mat, nv=28, nu=96, uv=None, W=TW):
    nv, nu = int(nv * F_), int(nu * F_)
    T0 = -180 + 360 * np.arange(nu + 1) / nu
    V, T = np.meshgrid(np.linspace(0, 1, nv), T0, indexing="ij")
    Z = zb(T) + (zt(T) - zb(T)) * V
    P = pol(T, Z, TR(T, Z) + (off(T, Z) if callable(off) else off))
    U = np.dstack([np.radians(T) * 0.16 * tile(mat), Z * tile(mat)]) if uv is None else uv(T, Z)
    c = Cloth(name, P[:, :-1], U, mat, W(T, Z)[:, :-1], wrap=True)
    c.nrm = outward(c)
    c.N = c.nrm
    c.map = lambda a, z: ((z - zb(a)) / (zt(a) - zb(a)), (a + 180) / 360)
    return c


def limb(name, kind, sg, t0, t1, off=0.0, mat="dhide", nv=28, nu=64):
    c = limb_grid(name, kind, sg, t0, t1, off, mat, nv=nv, nu=nu)
    c.nrm = outward(c)
    c.map = lambda a, t: ((t - t0) / (t1 - t0), a / 360)
    return c


def on(c, A, B_, lift):
    fv, fu = c.map(A, B_)
    a, b = c.P.shape[:2]
    x, y = np.clip(fv, 0, 1) * (a - 1), fu * (b if c.wrap else b - 1)
    n = unit(c.at(x, y, c.nrm))
    return c.at(x, y) + n * np.broadcast_to(lift, np.shape(A))[..., None], n, c.at(x, y, c.W)


# ================================================================ 01. HELMET (Front, Side, Back Breakdown)
def head():
    pc = MPiece("m_head_" + OUTFIT)
    w = bone(Head=1.0)
    c_head = np.array([0.0, HEAD_Y, 1.785])

    # Parametric helmet shell: open-face dragon-scale barbute/sallet with flared nape rim (01. HELMET Front/Side/Back)
    SK = np.array([0.0, 0.7, 1.4, 2.2, 3.0, 3.8, 4.4, 5.0])
    _an = PchipInterpolator(SK, [-2.0, 44.0, 88.0, 128.0, 158.0, 174.0, 178.0, 180.0])
    _oz = PchipInterpolator(SK, [1.782, 1.790, 1.792, 1.788, 1.768, 1.732, 1.696, 1.662])
    _cx = PchipInterpolator(SK, np.array([
        [0.0, 0.042, 0.078, 0.106],
        [0.0, 0.052, 0.088, 0.108],
        [0.0, 0.062, 0.096, 0.108],
        [0.0, 0.062, 0.096, 0.108],
        [0.0, 0.058, 0.092, 0.108],
        [0.0, 0.056, 0.089, 0.109],
        [0.0, 0.058, 0.093, 0.114],
        [0.0, 0.064, 0.102, 0.122],
    ]))
    _ch = PchipInterpolator(SK, np.array([
        [0.136, 0.120, 0.092, 0.015],
        [0.150, 0.126, 0.088, 0.008],
        [0.154, 0.124, 0.080, 0.004],
        [0.150, 0.120, 0.078, 0.004],
        [0.140, 0.116, 0.080, 0.010],
        [0.130, 0.112, 0.082, 0.014],
        [0.134, 0.116, 0.088, 0.016],
        [0.146, 0.126, 0.098, 0.018],
    ]))
    _flute = PchipInterpolator(SK, [
        [0.003, 0.002, 0.001],
        [0.005, 0.004, 0.002],
        [0.006, 0.004, 0.002],
        [0.005, 0.003, 0.002],
        [0.003, 0.002, 0.001],
        [0.002, 0.001, 0.001],
        [0.002, 0.001, 0.001],
        [0.003, 0.002, 0.001],
    ])

    def helm_at(q, s):
        q, s = np.broadcast_arrays(np.asarray(q, float), np.asarray(s, float))
        u = np.minimum(np.abs(q), 2.99999)
        i = u.astype(int)
        t = u - i
        g = lambda f, k: np.take_along_axis(f(s), k[..., None], -1)[..., 0]
        x = g(_cx, i) + (g(_cx, i + 1) - g(_cx, i)) * t
        h = g(_ch, i) + (g(_ch, i + 1) - g(_ch, i)) * t - g(_flute, i) * 4 * t * (1 - t)
        a = np.radians(_an(s))
        P = np.stack([np.sign(q) * x, HEAD_Y - h * np.cos(a), _oz(s) + h * np.sin(a)], -1)
        d = unit(P - c_head)
        r = np.linalg.norm(P - c_head, axis=-1)
        k_out = np.zeros(r.shape)
        for j in np.ndindex(r.shape):
            o = body.headm.ray_cast(Vector(c_head + d[j] * 0.30), Vector(-d[j]), 0.30)
            if o[0] is not None and P[j][2] > 1.70:
                k_out[j] = max(0.0, 0.30 - o[3] + 0.010 - r[j])
        return P + d * k_out[..., None]

    def helm_n(q, s):
        f = lambda a, b: helm_at(np.clip(a, -2.99, 2.99), np.clip(b, 0.0, 5.0))
        n = unit(np.cross(f(q + 0.22, s) - f(q - 0.22, s), f(q, s + 0.08) - f(q, s - 0.08)))
        o = f(q, s) - np.array([0.0, HEAD_Y, 1.76])
        return np.where((n * o).sum(-1, keepdims=True) < 0, -n, n)

    QN = np.array([0.0, 0.14, 0.34, 0.56, 0.78])
    QC = np.concatenate([i + QN for i in range(-3, 3)] + [[3.0]])

    # Main riveted dark metal/dragon-leather skull cap & flared nape rim (01. HELMET Back & Side View)
    s_shell = np.linspace(0.0, 4.95, 28)[:, None]
    q_shell = np.broadcast_to(QC, (28, len(QC)))
    s_shell = np.broadcast_to(s_shell, q_shell.shape)
    Ps, ns = helm_at(q_shell, s_shell), helm_n(q_shell, s_shell)
    uv_s = np.dstack([(q_shell + 3.0) * 0.12, s_shell * 0.16]) * tile("hplate")
    splate(pc, Ps, ns, w, uv_s, "hplate", thick=0.0036, edge="all", ew=0.0045, name="helm_shell")
    # Rolled nape hem rim
    pc.ribbon(Ps[-1] + ns[-1] * 0.001, ns[-1], w, 0.008, 0.0055, "strap", seg=6, tag="nape_rim")

    # 3 overlapping scalloped dragon-scale crown bands over the front & sides (Side View!)
    for k, (s0, s1) in enumerate(((0.0, 1.25), (1.05, 2.35), (2.15, 3.35))):
        t = np.linspace(0, 1, 7)[:, None]
        q = np.broadcast_to(QC, (7, len(QC)))
        scallop = -0.14 * np.sin(np.pi * np.abs(QC % 1.0)) ** 0.8
        s = (s1 + scallop)[None] + (s0 - (s1 + scallop))[None] * t
        P, n = helm_at(q, s), helm_n(q, s)
        step = 0.003 + 0.0055 * (1 - t) ** 1.3
        P = P + n * step[..., None]
        uv = cell(0, k % 4, (q + 3.0) / 6.0, 1 - t)
        splate(pc, P, n, w, uv, "dscale", thick=0.0028, edge=None, name=f"helm_band_{k}")
        pc.ribbon(P[0] + n[0] * 0.0005, n[0], w, 0.0035, 0.0025, "plain", seg=4, tag="h_rim")

    # Tall serrated 7-scale central dragon-spine crest running from brow peak over crown & down back (Front, Side & Back View!)
    for k, s_mid in enumerate(np.linspace(0.35, 3.75, 7)):
        t_c = np.linspace(0, 1, 6)
        q_c = np.linspace(-1, 1, 7)
        Tc, Qc = np.meshgrid(t_c, q_c, indexing="ij")
        # Diamond scale wide at base (t=0), sharp crest peak at top/back (t=1)
        hw = (0.72 - 0.04 * k) * (1.0 - 0.72 * (Tc ** 1.3))
        Q_s = Qc * hw
        S_s = s_mid - 0.34 + 0.76 * Tc
        P, n = helm_at(Q_s, S_s), helm_n(Q_s, S_s)
        crest_h = 0.006 + (0.024 - 0.0018 * k) * ((1 - np.abs(Qc)) ** 1.5) * (0.25 + 0.75 * Tc)
        P = P + n * crest_h[..., None]
        splate(pc, P, n, w, cell(0, k % 4, 0.5 + 0.45 * Qc, Tc), "dscale", thick=0.0030, edge=None, name=f"crest_{k}")

    # Small bone spikes along the lateral crown ridges (Front & Back View!)
    for sg in (1, -1):
        for s_sp in (0.95, 1.85):
            p_sp = helm_at(sg * 1.65, s_sp)
            n_sp = helm_n(sg * 1.65, s_sp)
            bone_spike(pc, p_sp - n_sp * 0.002, unit(n_sp + UP * 0.35 + np.array([sg * 0.3, 0, 0])), UP, 0.022, 0.0055, w, tag="h_spike")

    # Jagged bone-tooth fangs lining the arched front brow opening (01. HELMET Front & Side View!)
    A_brow = np.linspace(-58, 58, 11)
    for idx, a_deg in enumerate(A_brow):
        r_a = abs(a_deg)
        z_b = 1.784 + 0.014 * sstep(0, 26, r_a) - 0.012 * sstep(35, 62, r_a)
        rad_a = math.radians(a_deg)
        d_ = np.array([math.sin(rad_a), -math.cos(rad_a), 0.0])
        h = body.headm.ray_cast(Vector(np.array([0.0, HEAD_Y, z_b]) + d_ * 0.25), Vector(-d_), 0.25)
        r_hit = (0.25 - h[3]) if h[0] is not None else 0.112
        p_t = np.array([0.0, HEAD_Y, z_b]) + d_ * (r_hit + 0.024)
        tooth_len = 0.024 if idx == 5 else (0.019 if abs(idx - 5) <= 2 else 0.015)
        bone_spike(pc, p_t, unit(DOWN * 0.92 + d_ * 0.35), -d_, tooth_len, 0.0052, w, n_seg=5, n_ring=6, tag="brow_fang")

    # Arched dark brow trim band over the teeth
    A_b = np.linspace(-78, 78, 41)
    z_b = 1.792 + 0.014 * sstep(0, 26, np.abs(A_b)) - 0.014 * sstep(45, 80, np.abs(A_b))
    Pb, Nb = [], []
    for a_deg, zb in zip(A_b, z_b):
        rad_a = math.radians(a_deg)
        d_ = np.array([math.sin(rad_a), -math.cos(rad_a), 0.0])
        h = body.headm.ray_cast(Vector(np.array([0.0, HEAD_Y, zb]) + d_ * 0.25), Vector(-d_), 0.25)
        r_hit = (0.25 - h[3]) if h[0] is not None else 0.112
        Pb.append(np.array([0.0, HEAD_Y, zb]) + d_ * (r_hit + 0.028))
        Nb.append(d_)
    pc.ribbon(np.array(Pb), np.array(Nb), w, 0.014, 0.0055, "strap", flat=True, tag="brow_rim")

    # Sturdy angular riveted cheek guards framing the face (01. HELMET Front & Side View)
    for sg in (1, -1):
        t = np.linspace(0, 1, 9)
        q = np.linspace(0, 1, 11)
        T, Q = np.meshgrid(t, q, indexing="ij")
        a_lo = sg * (30.0 + 30.0 * T)
        a_hi = sg * (102.0 - 4.0 * T)
        A = a_lo * (1 - Q) + a_hi * Q
        z_bot = 1.662 + 0.016 * (Q ** 1.1) - 0.010 * (1 - Q)
        z_top = 1.786 - 0.008 * Q
        Z = z_bot + (z_top - z_bot) * T
        P = np.zeros(A.shape + (3,))
        N = np.zeros_like(P)
        for ii in np.ndindex(A.shape):
            rad_a = math.radians(A[ii])
            d_ = np.array([math.sin(rad_a), -math.cos(rad_a), 0.0])
            h = body.headm.ray_cast(Vector(np.array([0.0, HEAD_Y, Z[ii]]) + d_ * 0.25), Vector(-d_), 0.25)
            r_hit = (0.25 - h[3]) if h[0] is not None else 0.098
            P[ii] = np.array([0.0, HEAD_Y, Z[ii]]) + d_ * (r_hit + 0.019 + 0.004 * (1 - T[ii]))
            N[ii] = d_
        c_ch = splate(pc, P, N, w, np.dstack([Q * 0.14, T * 0.16]) * tile("hplate"), "hplate", thick=0.0034, edge="all", ew=0.0042, name=f"cheek_{sg}")
        riv(pc, c_ch, [(0.18, 0.20), (0.50, 0.20), (0.82, 0.20), (0.22, 0.78), (0.78, 0.78)], 0.0034)
    return pc


# ================================================================ 02. CHEST ARMOR (Front, Side, Back Breakdown)
def pauldron_t4(pc, sg):
    """Massive bone-horned layered dark dragon-scale pauldrons (02. CHEST ARMOR Front, Side & Back!)."""
    s = SIDE[sg]
    G = limb(f"p_{sg}", "arm", sg, 0.44, 0.13)
    # Guarantee outward normals away from arm centerline
    c_arm = G.P.mean(axis=1, keepdims=True)
    if ((G.P - c_arm) * G.nrm).sum() < 0:
        G.nrm = -G.nrm
    w_sh = bone(**{s + "Shoulder": 0.74, s + "Arm": 0.26})
    w_arm = bone(**{s + "Shoulder": 0.28, s + "Arm": 0.72})

    # 3 lower scalloped layered pauldron lames descending the upper arm
    for k, (x0, x1, lift_k, n_sc) in enumerate(((0.355, 0.275, 0.022, 4), (0.305, 0.220, 0.029, 5), (0.258, 0.172, 0.036, 5))):
        q = np.linspace(0, 1, n_sc * 5 + 1)
        t = np.linspace(0, 1, 7)
        T, Q = np.meshgrid(t, q, indexing="ij")
        A = -88 + 176 * Q
        arch = np.sin(np.pi * ((q * n_sc) % 1.0)) ** 0.75
        lo = x0 - 0.020 * arch
        B_ = lo[None] + (x1 - lo)[None] * T
        off = lift_k + 0.008 * (1 - T) + 0.004 * np.cos(np.radians(A))
        P, N, _ = on(G, A, B_, off)
        splate(pc, P, N, w_arm if k == 0 else w_sh, cell(1, k % 4, Q, T), "dscale", thick=0.0034, edge="all", ew=0.0044, name=f"pauld_{sg}_{k}")
        # Row of bone teeth hanging from scalloped lower edge of upper & bottom lames (02. CHEST ARMOR Side & Front!)
        if k in (0, 2):
            for j in range(1, n_sc):
                idx = j * 5
                p_t = P[0, idx]
                n_t = N[0, idx]
                d_out = unit(n_t * 0.55 + np.array([sg * 0.65, 0.0, -0.50]))
                bone_spike(pc, p_t - n_t * 0.002, d_out, UP, 0.026 if k == 2 else 0.020, 0.0058 if k == 2 else 0.0048, w_arm if k == 0 else w_sh, n_seg=5, n_ring=6, tag="p_tooth")

    # Heavy riveted upper shoulder cap plate + 2 large curved bone horns & studs (02. CHEST ARMOR Front/Side/Back!)
    q = np.linspace(0, 1, 19)
    t = np.linspace(0, 1, 9)
    T, Q = np.meshgrid(t, q, indexing="ij")
    A = -78 + 156 * Q
    B_ = 0.245 - 0.110 * T
    off = 0.044 + 0.008 * (1 - T) + 0.006 * np.sin(np.pi * Q)
    P, N, _ = on(G, A, B_, off)
    cap = splate(pc, P, N, w_sh, np.dstack([Q * 0.18, T * 0.16]) * tile("dhide"), "dhide", thick=0.0042, edge="all", ew=0.0055, name=f"pcap_{sg}")
    riv(pc, cap, [(0.18, 0.18), (0.18, 0.50), (0.18, 0.82), (0.78, 0.22), (0.78, 0.78)], 0.0044)
    # Primary large curved bone horn sprouting upward & outward from top shoulder cap
    p_h1 = cap.at(5.5, 9.0)
    n_h1 = unit(cap.at(5.5, 9.0, cap.N))
    bone_spike(pc, p_h1 - n_h1 * 0.004, unit(np.array([sg * 0.82, 0.0, 0.58])), UP, 0.105, 0.015, w_sh, n_seg=9, n_ring=8, tag="p_horn_big")
    # Secondary inner horn + front/back bone spikes on shoulder cap
    p_h2 = cap.at(7.2, 9.0)
    bone_spike(pc, p_h2 - n_h1 * 0.003, unit(np.array([sg * 0.45, 0.0, 0.90])), np.array([sg, 0, 0]), 0.055, 0.010, w_sh, n_seg=7, n_ring=7, tag="p_horn_in")
    for j_q, y_dir in ((4, -0.55), (14, 0.55)):
        p_s = cap.at(3.5, float(j_q))
        n_s = unit(cap.at(3.5, float(j_q), cap.N))
        bone_spike(pc, p_s - n_s * 0.002, unit(n_s * 0.75 + np.array([sg * 0.4, y_dir, 0.35])), UP, 0.038, 0.0075, w_sh, n_seg=6, n_ring=7, tag="p_spike")


def chest():
    pc = MPiece("m_chest_" + OUTFIT)
    # 1. Full dark under-tunic covering entire upper torso, shoulders, armpits & long sleeves (ZERO bare shoulder skin!)
    run_a = run_extra(0.006, 0.004, 0.008)
    skin_layer(pc, "ocloth", lambda V: (V[:, 2] > 1.07) & (V[:, 2] < 1.64) & (np.abs(V[:, 0]) < 0.54),
               [((0, 0, 1.09), (0, 0, -1)), ((0, 0, 1.625), (0, 0, 1)), ((0.525, 0, 0), (1, 0, 0)), ((-0.525, 0, 0), (-1, 0, 0))],
               lift=0.0115, smooth=6, extra=run_a, uv=arm_uv, period=0.28, tag="tunic_sleeves")
    for sg in (1, -1):
        # Riveted round dark leather elbow cop (02. CHEST ARMOR Side & Back View!)
        s = SIDE[sg]
        w_el = bone(**{s + "Arm": 1.0})
        G_arm = limb("el", "arm", sg, 0.38, 0.54)
        q = np.linspace(0, 1, 13)
        t = np.linspace(0, 1, 9)
        T, Q = np.meshgrid(t, q, indexing="ij")
        # Centered at back of elbow (angle 180° in arm coords)
        A = 115 + 130 * Q
        ell = np.sqrt(np.clip(1.0 - (2 * Q - 1) ** 2, 0, 1))
        B_ = 0.455 + 0.048 * (2 * T - 1) * (0.45 + 0.55 * ell)
        bulge = 0.013 + 0.010 * np.sin(np.pi * T) * ell
        P, N, _ = on(G_arm, A, B_, bulge)
        ec = splate(pc, P, N, w_el, np.dstack([Q * 0.14, T * 0.14]) * tile("dhide"), "dhide", thick=0.0032, edge="all", ew=0.0040, name=f"elbow_{sg}")
        riv(pc, ec, [(0.22, 0.25), (0.22, 0.75), (0.78, 0.25), (0.78, 0.75)], 0.0032)
        # Elbow retaining strap
        a_st = np.linspace(-180, 180, 32)
        P_s, N_s, _ = on(G_arm, a_st, 0 * a_st + 0.455, 0.0115)
        pc.ribbon(P_s, N_s, w_el, 0.016, 0.0038, "strap", closed=True, flat=True, tag="elbow_strap")

    # 2. High chainmail neck collar ringed with bone spikes (02. CHEST ARMOR Front/Side/Back — ZERO bare neck!)
    q = np.linspace(0, 1, int(68 * F_))
    t = np.linspace(0, 1, 14)
    T, Q = np.meshgrid(t, q, indexing="ij")
    A = -180 + 360 * Q
    a = np.radians(A)
    bk = 0.5 - 0.5 * np.cos(a)
    Z = 1.495 + (1.652 + 0.018 * bk - 1.495) * T
    r = np.interp(T, [0.0, 0.30, 0.70, 1.0], [0.108, 0.088, 0.080, 0.079]) + 0.006 * bk
    P = np.stack([r * np.sin(a), NECK_Y - r * np.cos(a), Z], -1)
    P_f = P.reshape(-1, 3)
    d_n, n_n, _ = B.signed(body.bvh, P_f)
    P = (P_f + n_n * np.clip(0.0125 - d_n, 0.0, 0.032)[:, None]).reshape(P.shape)
    w_col = smooth_grid(drop_arms(body.weights(P.reshape(-1, 3)).reshape(P.shape[:2] + (NB,))), 8, wrap=True)
    col_c = Cloth("mail_collar", P, np.dstack([a * 0.14, Z]) * tile("mail"), "mail", w_col, wrap=True)
    col_c.N = unit(np.stack([np.sin(a), -np.cos(a), 0 * a + 0.10], -1))
    plate(pc, col_c, 0.0040, "strap", 0.0055)
    # Dark leather gorget collar ring + upward bone teeth around the base of the neck (Front/Side/Back!)
    pc.ribbon(P[5] + col_c.N[5] * 0.0035, col_c.N[5], w_col[5], 0.022, 0.0055, "strap", closed=True, flat=True, tag="collar_band")
    for j in range(0, len(q) - 1, 3):
        p_t = P[6, j] + col_c.N[6, j] * 0.004
        n_t = col_c.N[6, j]
        bone_spike(pc, p_t, unit(UP * 0.80 + n_t * 0.60), -n_t, 0.018, 0.0040, w_col[6, j], n_seg=5, n_ring=5, tag="col_tooth")

    # 3. Layered dark-brown dragon-scale cuirass (Front & Back View of 02. CHEST ARMOR!)
    Cu = tgrid("cuirass_base", per([0, 180], [1.075, 1.075]), per([0, 180], [1.555, 1.565]), 0.0185, "dhide", nv=34)
    plate(pc, Cu, 0.0038, "strap", 0.0070)

    # Overlapping rows of keeled dark-brown dragon scales across front & back torso
    rng = np.random.default_rng(77)
    t_s = np.linspace(0, 1, 6)
    q_s = np.linspace(-1, 1, 5)
    Ts, Xs = np.meshgrid(t_s, q_s, indexing="ij")
    prof = np.interp(Ts, [0, 0.14, 0.38, 0.68, 1], [0.05, 0.48, 0.96, 1.05, 0.94])
    for mid, span_a in ((0.0, 68.0), (180.0, 72.0)):
        for k in range(7):
            zt = 1.115 + 0.056 * k
            n_sc = 7 if k % 2 == 0 else 6
            for i in range(n_sc):
                f_i = (i + 0.5) / n_sc
                a_c = mid - span_a + 2 * span_a * f_i
                da = (2 * span_a / n_sc) * 0.64
                A = a_c + da * Xs * prof
                Z = zt + Ts * 0.072
                # Larger, bolder central spine column at |a_c - mid| < 14° (Front & Back View!)
                is_mid = abs(a_c - mid) < 14.0
                lay = 0.022 + 0.0012 * k + (0.0045 if is_mid else 0.0) + 0.0065 * (1 - Ts) ** 1.2 + 0.0055 * (1 - np.abs(Xs)) * np.sin(np.pi * np.clip(0.15 + 0.7 * Ts, 0, 1))
                P = pol(A, Z, TR(A, Z) + lay)
                N = unit(radial(A) + UP * 0.10)
                W = TW(np.array([a_c]), np.array([zt + 0.035]))[0]
                splate(pc, P, N, W, cell(0, int(rng.integers(0, 4)), 0.5 + 0.45 * Xs, Ts), "dscale", thick=0.0026, edge=None, name="torso_sc")

    # Fur trim along bottom waist hem of cuirass (02. CHEST ARMOR Front & Back!)
    A_fur = np.linspace(-180, 180, 72, endpoint=False)
    Z_fur = np.full(72, 1.088)
    P_fur = pol(A_fur, Z_fur, TR(A_fur, Z_fur) + 0.025)
    N_fur = radial(A_fur)
    pc.ribbon(P_fur, N_fur, TW(A_fur, Z_fur), 0.034, 0.012, "plain", mat="fur", closed=True, tag="cuirass_fur")

    # 4. Heavy riveted cross-chest leather X-harness with iron rings & buckles (Front & Back!)
    bv = bvh_of(pc)
    RF = (0.0, 1.385)
    RB = (180.0, 1.385)
    strap_paths = [
        [(-46, 1.535), (-22, 1.460), RF, (32, 1.310), (88, 1.255)],
        [(46, 1.535), (22, 1.460), RF, (-32, 1.310), (-88, 1.255)],
        [(226, 1.535), (202, 1.460), RB, (148, 1.310), (92, 1.255)],
        [(134, 1.535), (158, 1.460), RB, (212, 1.310), (268, 1.255)],
    ]
    for idx, pts in enumerate(strap_paths):
        T_p, Z_p = pathtz(pts, 40)
        P_p, O_p = around(bv, T_p, Z_p, 0.0055, 2.2)
        w_p = TW(T_p, Z_p)
        pc.ribbon(P_p, O_p, w_p, 0.034, 0.0052, "strap", flat=True, tag="harness")
        if idx < 2:
            buckle(pc, P_p[12] + O_p[12] * 0.003, O_p[12], P_p[13] - P_p[11], w_p[12], 0.042)
            rivets(pc, [P_p[6] + O_p[6] * 0.002, P_p[-6] + O_p[-6] * 0.002], [O_p[6], O_p[-6]], [w_p[6], w_p[-6]], 0.0044)
    # Iron rings at front-shoulder and back-center harness junctions
    for f_r in ((-22.0, 1.455), (22.0, 1.455), RB):
        P_r, O_r = around(bv, np.array([f_r[0] - 8, f_r[0], f_r[0] + 8]), np.array([f_r[1]] * 3), 0.0085)
        pc.torus(P_r[1], O_r[1], 0.024, 0.0042, TW(np.array([f_r[0]]), np.array([f_r[1]]))[0], seg=22, ring=7, tag="ring")

    # 5. Massive symmetrical bone-horned pauldrons
    pauldron_t4(pc, 1)
    pauldron_t4(pc, -1)
    return pc


# ================================================================ 04a. WAIST (Double Belt, Bone Trophies, Hip Pouch)
def waist():
    pc = MPiece("m_waist_" + OUTFIT)
    g = tgrid("girdle",
              per([0, 45, 90, 180], [1.032, 1.045, 1.055, 1.042]),
              per([0, 45, 90, 180], [1.148, 1.158, 1.160, 1.152]),
              0.024, "dleather", nv=12, W=lambda t, z: hipW(t, np.clip(z, WZ[0], WZ[-1])))
    plate(pc, g, 0.0038, "strap", 0.0075)

    R2 = lambda t, z: TR(t, np.clip(np.asarray(z, float), TZ[0], TZ[-1]))
    belt(pc, 1.116, 0.044, 0.0055, 0.028, R=R2, buckle_th=-8.0, buckle_size=1.28, tongue=0.22, tongue_th=4.0, holes=5, loops=(), clear=0.026)
    belt(pc, lambda t: 1.070 + 0.028 * np.sin(np.radians(t - 22.0)), 0.036, 0.0050, 0.033, R=R2, buckle_th=18.0, buckle_size=1.10)

    # Hanging iron rings + curved bone fangs/trophies dangling from belt (04. LEG ARMOR Front, Side & Back!)
    for th, fang_len in ((-54.0, 0.095), (-118.0, 0.088), (58.0, 0.095), (124.0, 0.085)):
        z = np.linspace(1.125, 1.028, 10)
        t = np.full(10, th)
        r = TR(t, z) + 0.037
        P = pol(t, z, r)
        O = radial(t)
        w = hipW(t, np.clip(z, WZ[0], WZ[-1]))
        pc.ribbon(P, O, w[5], 0.020, 0.0040, "strap", flat=True, tag="hanger")
        pc.torus(P[-1] + DOWN * 0.012 + O[-1] * 0.002, unit(O[-1]), 0.015, 0.0030, w[5], seg=18, ring=6, tag="ring")
        bone_spike(pc, P[-1] + DOWN * 0.015 + O[-1] * 0.003, unit(DOWN * 0.94 + O[-1] * 0.28), -O[-1], fang_len, 0.0115, w[5], n_seg=7, n_ring=7, tag="belt_fang")

    # Right-hip rectangular leather saddle pouch (04. LEG ARMOR Front, Side & Back!)
    for th, sc in ((-84.0, 1.00), (88.0, 0.85)):
        zt = 1.078
        t = np.array([th])
        r = float(TR(t, np.array([zt]))[0] + 0.025)
        p = pol(t, np.array([zt]), np.array([r]))[0]
        o = radial(t)[0]
        w = hipW(t, np.array([1.08]))[0]
        pouch(pc, p, o, w, 0.094 * sc, 0.112 * sc, 0.044 * sc, "dleather", "dhide")
    return pc


# ================================================================ 04b. LEG ARMOR (Trousers, Asymmetrical Tassets/Skirt, Spiked Knee Cops)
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
    # Dark pleated weathered olive-brown trousers
    skin_layer(pc, "ocloth", lambda V: (V[:, 2] > 0.09) & (V[:, 2] < 1.15) & (body.arm_w < 0.02),
               [((0, 0, 1.115), (0, 0, 1)), ((0, 0, 0.135), (0, 0, -1))],
               lift=0.0105, smooth=8, extra=lambda V, N: run_(V, N) * sstep(0.42, 0.52, V[:, 2]) + 0.005 * sstep(0.95, 0.55, V[:, 2]),
               uv=legs_uv, period=0.55, tag="trousers")

    # Tattered weathered dark leather/cloth battle-skirt wrapping left thigh & back (04. LEG ARMOR Front & Back!)
    nv_r, nu_r = int(28 * F_), int(52 * F_)
    Vr, Ar = np.meshgrid(np.linspace(0, 1, nv_r), np.linspace(0, 1, nu_r), indexing="ij")
    # Jagged torn bottom hem silhouette
    jag = 0.055 * np.abs(np.sin(Ar * 7.5 * np.pi)) + 0.032 * np.sin(Ar * 13.0 * np.pi + 0.8)
    # Left front (+16°) round left side (+90°) to back (+235°)
    T_rag = 16.0 + 220.0 * Ar
    z_bot_r = 0.625 + jag
    Z_r = z_bot_r + (1.075 - z_bot_r) * Vr
    s_vr = sstep(1.06, 0.64, Z_r)
    r_rag = skirtR(T_rag, Z_r) + 0.017 + 0.016 * s_vr
    U_r = np.dstack([Ar, (Z_r - 0.62) / 0.56])
    f_rb = sstep(165.0, 205.0, T_rag)[..., None]
    w_rag = (1 - f_rb) * skirtW(T_rag, Z_r, 1) + f_rb * skirtW(T_rag, Z_r, -1)
    c_rag = Cloth("tattered_skirt", pol(T_rag, Z_r, r_rag), U_r, "rag", w_rag)
    c_rag.N = outward(c_rag)
    pc.cloth(c_rag)

    # Dragon-scale thigh tassets: full 4-row scaled tasset on right hip (sg=-1) + upper layered tasset on left hip (sg=+1)
    rng = np.random.default_rng(88)
    t_s = np.linspace(0, 1, 6)
    q_s = np.linspace(-1, 1, 5)
    Ts, Xs = np.meshgrid(t_s, q_s, indexing="ij")
    prof = np.interp(Ts, [0, 0.14, 0.38, 0.68, 1], [0.04, 0.48, 0.96, 1.05, 0.94])
    for sg in (1, -1):
        # Backing leather tasset flap
        nv_t, nu_t = int(22 * F_), int(36 * F_)
        Vt, At = np.meshgrid(np.linspace(0, 1, nv_t), np.linspace(0, 1, nu_t), indexing="ij")
        z_b = 0.665 if sg < 0 else 0.785
        Z_t = z_b + (1.075 - z_b) * Vt
        s_vt = sstep(1.06, z_b, Z_t)
        a_lo = 18.0 + 14.0 * s_vt
        a_hi = (166.0 - 12.0 * s_vt) if sg < 0 else (128.0 - 8.0 * s_vt)
        T_t = a_lo * (1 - At) + a_hi * At
        r_t = skirtR(T_t * sg, Z_t) + 0.022 + 0.015 * s_vt
        c_fl = Cloth(f"tasset_back_{sg}", pol(T_t * sg, Z_t, r_t), np.dstack([At * 0.25, Vt * 0.25]) * tile("dhide"), "dhide", skirtW(T_t * sg, Z_t, sg))
        c_fl.N = outward(c_fl)
        plate(pc, c_fl, 0.0032, "strap", 0.010)

        n_rows = 4 if sg < 0 else 2
        for k in reversed(range(n_rows)):
            n_sc = 7 if sg < 0 else 5
            zt = 0.955 - 0.062 * k
            a0 = 24.0 + 3.0 * k
            a1 = (158.0 - 3.0 * k) if sg < 0 else (120.0 - 2.0 * k)
            for i in range(n_sc):
                f_i = (i + 0.5) / n_sc
                a_c = a0 + (a1 - a0) * f_i
                da = ((a1 - a0) / n_sc) * 0.68
                A = a_c + da * Xs * prof
                Z = zt + Ts * 0.092
                lay = 0.028 + 0.0022 * (3 - k) + 0.0072 * (1 - Ts) ** 1.2 + 0.0052 * (1 - np.abs(Xs)) * np.sin(np.pi * np.clip(0.15 + 0.7 * Ts, 0, 1))
                P = pol(A * sg, Z, skirtR(A * sg, Z) + lay)
                N = unit(radial(A * sg) + UP * 0.12)
                W = skirtW(np.array([a_c * sg]), np.array([zt + 0.04]), sg)[0]
                splate(pc, P, N, W, cell(0, int(rng.integers(0, 4)), 0.5 + 0.45 * Xs, Ts), "dscale", thick=0.0028, edge=None, name="tasset_sc")

        # Domed studded dark-leather knee cop with 2 outward bone spikes & rear buckled strap (04. LEG ARMOR!)
        o = cop(pc, "knee", sg, length=0.130, span=166, lift=0.021, bulge=0.020, ridge=0.011, lame=0.052, wing=0.020,
                shape=lambda q_: -0.22 * (1 - abs(2 * q_ - 1)) ** 1.1 + 0.05, mat="dhide", rim=0.0062)
        riv(pc, o, [(0.12, 0.22), (0.12, 0.78), (0.88, 0.22), (0.88, 0.78), (0.50, 0.50)], 0.0038)
        # 2 outward-pointing curved bone spikes on outer knee rim
        w_ul = bone(**{SIDE[sg] + "UpLeg": 1.0})
        for t_idx in (3, 7):
            j_out = o.P.shape[1] - 2 if sg > 0 else 1
            p_ks = o.P[min(t_idx, o.P.shape[0] - 1), j_out]
            n_ks = unit(o.N[min(t_idx, o.P.shape[0] - 1), j_out])
            bone_spike(pc, p_ks - n_ks * 0.002, unit(n_ks * 0.65 + np.array([sg * 0.75, 0.0, 0.15])), UP, 0.032, 0.0068, w_ul, n_seg=6, n_ring=6, tag="knee_spike")
        G = limb("leg", "leg", sg, 0.12, 0.82)
        a_st = np.linspace(72, 288, 30)
        P, N, _ = on(G, a_st, 0 * a_st + 0.565, 0.0165)
        pc.ribbon(P, N, w_ul, 0.022, 0.0040, "strap", flat=True, tag="knee_strap")
        buckle(pc, P[4] + N[4] * 0.003, N[4], P[5] - P[3], w_ul, 0.024)

    b = tgrid("waistband", per([0, 180], [1.055, 1.055]), per([0, 180], [1.112, 1.112]), 0.0155, "dleather", nv=10, W=lambda t, z: hipW(t, z))
    plate(pc, b, 0.0030, "strap", 0.0065)
    return pc


# ================================================================ 03. GLOVES (Fingerless Gloves + Bone-Spiked Vambraces)
def hands(sg):
    pc = MPiece(f"m_hands_{OUTFIT}." + ("L" if sg > 0 else "R"))
    s = SIDE[sg]
    fa, hd = bone(**{s + "ForeArm": 1.0}), bone(**{s + "Hand": 1.0})
    # Fingerless dark-brown stitched leather glove (ends at proximal knuckles x=0.825 so fingertips show bare skin — 03. GLOVES!)
    V, N, F, W = skin_layer(pc, "dsoft", lambda V: (V[:, 0] * sg > 0.64) & (V[:, 0] * sg < 0.835),
                            [((sg * 0.675, 0, 0), (-sg, 0, 0)), ((sg * 0.822, 0, 0), (sg, 0, 0))],
                            lift=0.0048, smooth=3, tag="glove")

    # Tall flared riveted dark-leather vambrace (03. GLOVES Front, Side & Back View!)
    off = lambda x: 0.0140 + 0.012 * sstep(0.68, 0.49, x)
    X0, X1 = 0.718, 0.495
    b = limb_grid("bracer", "arm", sg, X0, X1, lambda v, p: off(X0 + (X1 - X0) * v), "dhide", nv=22, nu=56)
    b.W = np.broadcast_to(fa, b.P.shape[:2] + (NB,)).copy()
    plate(pc, b, 0.0038, "strap", 0.0065)

    # Outer dorsal riveted leather armor strip + 3 curved bone spikes along the outer forearm ridge (03. GLOVES Front & Side!)
    G = limb("arm", "arm", sg, 0.73, 0.46)
    q = np.linspace(0, 1, 11)
    t = np.linspace(0, 1, 15)
    T, Q = np.meshgrid(t, q, indexing="ij")
    A = -48 + 96 * Q
    B_ = 0.710 - 0.205 * T
    P, n, _ = on(G, A, B_, off(B_) + 0.0048)
    vp = splate(pc, P, n, fa, np.dstack([Q * 0.14, T * 0.22]) * tile("dleather"), "dleather", thick=0.0032, edge="all", ew=0.0042, name="vambrace_spine")
    riv(pc, vp, [(0.14, 0.18), (0.14, 0.82), (0.50, 0.18), (0.50, 0.82), (0.86, 0.18), (0.86, 0.82)], 0.0034)
    for x_sp, l_sp in ((0.668, 0.030), (0.605, 0.036), (0.542, 0.040)):
        p_s, n_s, _ = on(G, np.array([0.0]), np.array([x_sp]), np.array([off(x_sp) + 0.006]))
        bone_spike(pc, p_s[0] - n_s[0] * 0.002, unit(n_s[0] * 0.82 + np.array([-sg * 0.55, 0.0, 0.15])), np.array([-sg, 0, 0]), l_sp, 0.0075, fa, n_seg=6, n_ring=7, tag="v_spike")

    # 2 buckled leather straps wrapping the inner forearm (03. GLOVES Side & Back View!)
    for x in (0.548, 0.662):
        a = np.linspace(55, 305, 28)
        P, n, _ = on(G, a, 0 * a + x, off(x) + 0.0038)
        pc.ribbon(P, n, fa, 0.017, 0.0038, "strap", flat=True, tag="strap")
        buckle(pc, P[7] + n[7] * 0.003, n[7], P[8] - P[6], fa, 0.020)

    # Riveted back-of-hand knuckle guard with 2 small bone spikes (03. GLOVES Front & Side View!)
    bv = BVHTree.FromPolygons(V.tolist(), [tuple(f) for f in F])
    lo = lambda x: V[np.abs(V[:, 0] * sg - x) < 0.008]
    xs = np.linspace(0.805, 0.735, 7)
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
        P[..., 2] = z + 0.0046 + 0.0022 * (1 - np.abs(2 * Q - 1))
        n = np.zeros_like(P)
        n[..., 2] = 1
        n[..., 1] = (Q - 0.5) * 0.7
        c = splate(pc, P, unit(n), hd, np.dstack([Q * 0.12, T * 0.12]) * tile("dhide"), "dhide", thick=0.0032, ew=0.0040, name="handplate")
        riv(pc, c, [(0.25, 0.16), (0.75, 0.16), (0.25, 0.84), (0.75, 0.84)], 0.0032)
        # 2 small bone knuckle spikes on outer edge of hand guard
        for j_sp in (2, 8):
            p_k = P[1, j_sp]
            bone_spike(pc, p_k, unit(np.array([sg * 0.35, (j_sp - 5) * 0.12, 0.88])), np.array([-sg, 0, 0]), 0.022, 0.0050, hd, n_seg=5, n_ring=6, tag="knuckle_spike")
    return pc


# ================================================================ 05. BOOTS (Front-Laced, Winged Cuff + Bone Teeth, Outer Spikes)
def feet(sg):
    pc = MPiece(f"m_feet_{OUTFIT}." + ("L" if sg > 0 else "R"))
    s = SIDE[sg]
    lg, ft = bone(**{s + "Leg": 1.0}), bone(**{s + "Foot": 1.0})
    V, N, F = boot(pc, sg, 0.145, "dsoft", "dhide", lift=0.0110, close=0.022)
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
    pc.ribbon(np.column_stack([O + no * 0.0025, np.full(76, 0.018)]), n3 + UP * 0.6, w, 0.009, 0.005, "plain", mat="dsoft", closed=True, tag="welt")
    pc.ribbon(np.column_stack([O + no * 0.0020, np.full(76, 0.006)]), n3, w, 0.020, 0.012, "plain", mat="dhide", closed=True, flat=True, tag="solewall")

    # Tall dark-brown leather boot shaft with back seam (05. BOOTS Front, Side & Back!)
    sh = limb_grid("shaft", "leg", sg, 0.115, 0.448, lambda v, p: 0.0135 + 0.005 * (1 - v) ** 3 + 0.004 * v ** 3, "dleather", nv=24, nu=56)
    sh.W = np.broadcast_to(lg, sh.P.shape[:2] + (NB,)).copy()
    plate(pc, sh, 0.0036, "strap", 0.0065)
    G = limb("shin", "leg", sg, 0.100, 0.468)
    P_bk, n_bk, _ = on(G, np.full(24, 180.0), np.linspace(0.125, 0.444, 24), 0.0158)
    pc.ribbon(P_bk, n_bk, lg, 0.012, 0.0040, "strap", flat=True, tag="back_seam")

    # Front criss-cross leather shin lacing (05. BOOTS Front View!)
    for z_l in np.linspace(0.155, 0.345, 5):
        for dir_x in (-1, 1):
            t_l = np.linspace(0, 1, 9)
            A_l = dir_x * (-24.0 + 48.0 * t_l)
            Z_l = z_l + 0.034 * t_l
            P_l, n_l, _ = on(G, A_l, Z_l, 0.0172)
            pc.ribbon(P_l, n_l, lg, 0.0065, 0.0035, "strap", flat=True, tag="boot_lace")

    # Fold-over winged leather cuff flap at top of boot accented with downward bone teeth (05. BOOTS Front & Side!)
    q_c = np.linspace(0, 1, 41)
    t_c = np.linspace(0, 1, 8)
    Tc, Qc = np.meshgrid(t_c, q_c, indexing="ij")
    A_c = -180 + 360 * Qc
    # V-notch dip at front center, sweeping down into pointed wings at front-left & front-right
    dip = 0.036 * np.exp(-((np.abs(A_c) - 38.0) / 28.0) ** 2)
    z_lo_c = 0.372 - dip
    z_hi_c = 0.456 + 0.010 * np.exp(-((np.abs(A_c) - 65.0) / 40.0) ** 2)
    Zc = z_lo_c + (z_hi_c - z_lo_c) * Tc
    off_c = 0.0205 + 0.0065 * (1 - Tc) ** 1.2
    Pc, nc, _ = on(G, A_c, Zc, off_c)
    splate(pc, Pc, nc, lg, np.dstack([Qc * 0.35, Tc * 0.14]) * tile("dhide"), "dhide", thick=0.0038, edge="all", ew=0.0048, name="boot_cuff")
    # Small downward bone teeth along front/side cuff rim
    for a_t in (-46.0, -24.0, 24.0, 46.0):
        z_t = 0.365 - 0.028 * math.exp(-((abs(a_t) - 38.0) / 28.0) ** 2)
        p_t, n_t, _ = on(G, np.array([a_t]), np.array([z_t]), np.array([0.024]))
        bone_spike(pc, p_t[0], unit(DOWN * 0.90 + n_t[0] * 0.42), -n_t[0], 0.020, 0.0048, lg, n_seg=5, n_ring=5, tag="cuff_tooth")

    # 3 curved bone spikes running down the outer calf ridge (05. BOOTS Front, Side & Back View!)
    a_outer = 90.0 * sg
    for z_sp in (0.350, 0.275, 0.205):
        p_s, n_s, _ = on(G, np.array([a_outer]), np.array([z_sp]), np.array([0.017]))
        bone_spike(pc, p_s[0] - n_s[0] * 0.002, unit(n_s[0] * 0.85 + DOWN * 0.25), UP, 0.030, 0.0065, lg, n_seg=6, n_ring=6, tag="boot_spike")

    # 2 buckled calf straps + snug diagonal instep strap (05. BOOTS Side & Back View!)
    for z_s in (0.335, 0.225):
        a = np.linspace(45, 315, 32)
        P, n, _ = on(G, a, 0 * a + z_s, 0.0185)
        pc.ribbon(P, n, lg, 0.020, 0.0040, "strap", flat=True, tag="strap")
        buckle(pc, P[5] + n[5] * 0.003, n[5], P[6] - P[4], lg, 0.022)
    c_in = foot_grid("instep", sg, 0.0105, "dhide")
    p_in = c_in.P[int(c_in.P.shape[0] * 0.56), 2:-2]
    n_in = unit(outward(c_in)[int(c_in.P.shape[0] * 0.56), 2:-2])
    pc.ribbon(p_in + n_in * 0.002, n_in, ft, 0.022, 0.0045, "strap", flat=True, tag="instep_strap")
    return pc


run(OUTFIT, [("legs", legs), ("chest", chest), ("waist", waist), ("hands", hands), ("feet", feet), ("head", head)],
    ["trim", "mail", "fur", "dscale", "rag", "horn", "dleather", "dhide", "dsoft", "ocloth", "hplate"])
