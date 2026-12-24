"""Female Leather Tier 1 Armor — high-detail sculpted build matching the 3-view Outfit Pieces Breakdown
(01. HEAD, 02. CHEST, 03. GLOVES, 04. LEGS, 05. FEET) and Female - Tier 1 Leather Armor.jpg.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/leather_tier_1_f.py -- [--fast]
"""
import os, sys, math
os.environ["OUTFIT_SEX"] = "f"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gear import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import ConvexHull

OUTFIT = "leather_tier_1"
F_ = 0.70 if FAST else 1.0

TILE.update(
    chestnut=0.42, darklea=0.42, bootlea=0.42, emboss=1.0, olive=0.36, cowlw=0.36, orag=1.0, trim=1.0,
)
if not hasattr(body, "headm"):
    body.headm = body.bvh

NECK_Y = float(body.V[(body.V[:, 2] > 1.58) & (body.V[:, 2] < 1.65), 1].mean())
HEAD_Y = float(body.V[body.V[:, 2] > 1.72, 1].mean())

# Smooth female torso shell (z 1.04 .. 1.60)
TZ = np.arange(1.04, 1.601, 0.01)
_raw = torso_shell(1.04, 1.60)(TH[None] + 0 * TZ[:, None], TZ[:, None] + 0 * TH[None])
_sm = gaussian_filter(np.pad(_raw, ((0, 0), (12, 12)), mode="wrap"), (1.6, 1.8))[:, 12:-12]
_S = np.maximum(_sm, _raw - 0.001) + 0.003
_hp = hipR(TH[None] + 0 * TZ[:, None], np.minimum(TZ, 1.24)[:, None] + 0 * TH[None]) + 0.002
_k = sstep(1.14, 1.26, TZ)[:, None]
_S = np.maximum(_hp * (1 - _k) + _S * _k, _hp * (TZ < 1.18)[:, None])
TR = ring_interp(_S, TZ, TH)
_t, _z = np.meshgrid(TH, TZ)
_w = drop_arms(body.weights(pol(_t, _z, _S).reshape(-1, 3)).reshape(len(TZ), len(TH), NB))
_w = gaussian_filter1d(gaussian_filter1d(_w, 2.0, axis=0, mode="nearest"), 2.0, axis=1, mode="wrap")
TWr = ring_interp(_w, TZ, TH)
TW = lambda th, z: TWr(th, np.clip(z, TZ[0], TZ[-1]))


class FPiece(Piece):
    pass


def splate(pc, P, N, W, uv, mat="chestnut", thick=0.0032, edge="strap", ew=0.0038, name="pl"):
    c = Cloth(name, P, uv, mat, np.broadcast_to(W, P.shape[:2] + (NB,)).copy() if W.ndim == 1 else W)
    c.N = N
    if edge is None:
        pc.cloth(c)
    else:
        plate(pc, c, thick, edge, ew)
    return c


def riv(pc, c, pts, r=0.0038):
    a, b = c.P.shape[:2]
    for t, q in pts:
        p, n = c.at(t * (a - 1), q * (b - 1)), unit(c.at(t * (a - 1), q * (b - 1), c.N))
        rivets(pc, [p], [n], [c.at(t * (a - 1), q * (b - 1), c.W)], r)


def tgrid(name, zb, zt, off, mat, nv=32, nu=104, uv=None, W=TW):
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


def limb(name, kind, sg, t0, t1, off=0.0, mat="chestnut", nv=28, nu=64):
    c = limb_grid(name, kind, sg, t0, t1, off, mat, nv=nv, nu=nu)
    c.nrm = outward(c)
    c_ax = c.P.mean(axis=1, keepdims=True)
    if ((c.P - c_ax) * c.nrm).sum() < 0:
        c.nrm = -c.nrm
    c.map = lambda a, t: ((t - t0) / (t1 - t0), a / 360)
    return c


def on(c, A, B_, lift):
    fv, fu = c.map(A, B_)
    a, b = c.P.shape[:2]
    x, y = np.clip(fv, 0, 1) * (a - 1), fu * (b if c.wrap else b - 1)
    n = unit(c.at(x, y, c.nrm))
    return c.at(x, y) + n * np.broadcast_to(lift, np.shape(A))[..., None], n, c.at(x, y, c.W)


# ================================================================ 01. HEAD (Multi-Panel Stitched Chestnut Leather Cap Helmet)
def head():
    pc = FPiece("f_head_" + OUTFIT)
    w = bone(Head=1.0)
    c_head = np.array([0.0, HEAD_Y, 1.785])

    # Multi-panel chestnut leather helmet with clean arched ear cutout & flared nape (01. HEAD Front, Side & Back!)
    nv, nu = int(28 * F_), int(64 * F_)
    t = np.linspace(0.0, 1.0, nv)
    q = -1.0 + 2.0 * np.arange(nu) / float(nu)
    T, Q = np.meshgrid(t, q, indexing="ij")
    A = Q * 180.0
    rA = np.abs(A)
    a = np.radians(A)
    bk = 0.5 - 0.5 * np.cos(a)
    # Full protective temple & ear coverage down to the flared nape (ZERO exposed side-scalp skin!)
    ear_arch = 0.008 * np.exp(-((rA - 92.0) / 11.0) ** 2)
    z_lo = 1.792 - 0.008 * np.exp(-(rA / 14.0) ** 2) - 0.118 * sstep(62, 108, rA) + ear_arch - 0.014 * bk
    phi_lo = np.arctan2(z_lo - c_head[2], 0.115)
    phi = phi_lo + (math.pi * 0.495 - phi_lo) * (T ** 0.90)
    P = np.zeros(A.shape + (3,))
    N = np.zeros_like(P)
    for ii in np.ndindex(A.shape):
        d = np.array([math.cos(phi[ii]) * math.sin(a[ii]), -math.cos(phi[ii]) * math.cos(a[ii]), math.sin(phi[ii])])
        h = body.headm.ray_cast(Vector(c_head + d * 0.28), Vector(-d), 0.28)
        r_hit = (0.28 - h[3]) if h[0] is not None else 0.105
        # Subtle multi-panel bevel & flared nape rim
        panel_seam = -0.0022 * np.exp(-((abs(A[ii]) - 42.0) / 4.5) ** 2) - 0.0025 * np.exp(-((abs(A[ii]) - 135.0) / 5.0) ** 2)
        nape_flare = 0.011 * sstep(110, 150, abs(A[ii])) * ((1 - T[ii]) ** 2.0)
        P[ii] = c_head + d * (r_hit + 0.0175 + panel_seam + nape_flare)
        N[ii] = d
    for k in range(3):
        P[..., k] = gaussian_filter(P[..., k], (0.7, 0.8), mode=("nearest", "wrap"))
    T_uv, Q_uv = np.meshgrid(t, np.linspace(-1.0, 1.0, nu + 1), indexing="ij")
    cap_c = Cloth("cap_dome", P, np.dstack([Q_uv * 0.30, T_uv * 0.32]) * tile("chestnut"), "chestnut",
                  np.broadcast_to(w, P.shape[:2] + (NB,)).copy(), wrap=True)
    cap_c.N = unit(N)
    plate(pc, cap_c, 0.0036, "strap", 0.0046)

    # Sleek integrated central stitched crown-to-nape ridge + criss-cross X-lacing (01. HEAD Front, Side & Back!)
    j_f = np.argmin(np.abs(A[0]))
    j_b = 0  # A = -180
    for col_i, tag_s in ((j_f, "ridge_f"), (j_b, "ridge_b")):
        P_s = P[:, col_i]
        N_s = unit(N[:, col_i])
        pc.ribbon(P_s + N_s * 0.0018, N_s, w, 0.020, 0.0032, "strap", flat=True, tag=tag_s)
        # Criss-cross X-lacing cords hugging tightly down the central ridge
        for i in range(1, nv - 3, 2):
            p0, p1 = P_s[i] + N_s[i] * 0.0036, P_s[i + 2] + N_s[i + 2] * 0.0036
            n_m = unit(0.5 * (N_s[i] + N_s[i + 2]))
            for dx in (-1, 1):
                pa = p0 + np.array([dx * 0.010, 0, 0])
                pb = p1 + np.array([-dx * 0.010, 0, 0])
                pc.ribbon(np.array([pa, 0.5 * (pa + pb) + n_m * 0.0008, pb]), np.array([n_m, n_m, n_m]), w, 0.0034, 0.0020, "strap", flat=True, tag="xlace")

    # Raised stitched lateral panel seams curving over the sides (01. HEAD Side & Back View!)
    for a_lat in (-44.0, 44.0, -132.0, 132.0):
        j_l = np.argmin(np.abs(A[0] - a_lat))
        pc.ribbon(P[:, j_l] + unit(N[:, j_l]) * 0.0022, unit(N[:, j_l]), w, 0.007, 0.0030, "strap", flat=True, tag="panel_seam")

    # Ornately embossed V-pointed chestnut brow band curving cleanly back to the ear cutout arch (01. HEAD Front & Side!)
    A_b = np.linspace(-78, 78, 49)
    t_b = np.linspace(0, 1, 6)[:, None]
    r_b = np.abs(A_b)
    z_lo_b = 1.784 - 0.014 * np.exp(-(r_b / 14.0) ** 2) + 0.012 * sstep(12, 36, r_b) - 0.014 * sstep(52, 78, r_b)
    z_hi_b = z_lo_b + 0.028 + 0.009 * np.exp(-(r_b / 10.0) ** 2)
    Zb = z_lo_b[None] + (z_hi_b - z_lo_b)[None] * t_b
    Pb = np.zeros(Zb.shape + (3,))
    Nb = np.zeros_like(Pb)
    for ii in np.ndindex(Zb.shape):
        ra = math.radians(A_b[ii[1]])
        d = np.array([math.sin(ra), -math.cos(ra), 0.0])
        h = body.headm.ray_cast(Vector(np.array([0.0, HEAD_Y, Zb[ii]]) + d * 0.25), Vector(-d), 0.25)
        r_hit = (0.25 - h[3]) if h[0] is not None else 0.105
        Pb[ii] = np.array([0.0, HEAD_Y, Zb[ii]]) + d * (r_hit + 0.024 + 0.002 * np.exp(-(A_b[ii[1]] / 12.0) ** 2))
        Nb[ii] = d
    uv_b = np.dstack([np.broadcast_to((A_b + 78.0) / 156.0, Zb.shape), np.broadcast_to(t_b, Zb.shape)])
    c_b = splate(pc, Pb, Nb, w, uv_b, "emboss", thick=0.0038, edge="strap", ew=0.0040, name="brow_band")
    riv(pc, c_b, [(0.50, 0.12), (0.50, 0.28), (0.50, 0.72), (0.50, 0.88)], 0.0034)

    # Angular sculpted cheek guards framing the jaw & cheek with stitched edge & chin strap (01. HEAD Front & Side!)
    for sg in (1, -1):
        tc = np.linspace(0, 1, 10)
        qc = np.linspace(0, 1, 11)
        Tc, Qc = np.meshgrid(tc, qc, indexing="ij")
        # Clean angular cheek guard stopping at front of ear cutout (74°)
        A_c = sg * ((30.0 + 28.0 * Tc) * (1 - Qc) + (75.0 - 4.0 * Tc) * Qc)
        z_bot_c = 1.662 + 0.028 * (Qc ** 1.15) - 0.008 * (1 - Qc)
        z_top_c = 1.792 - 0.010 * Qc
        Zc = z_bot_c + (z_top_c - z_bot_c) * Tc
        Pc = np.zeros(A_c.shape + (3,))
        Nc = np.zeros_like(Pc)
        for ii in np.ndindex(A_c.shape):
            ra = math.radians(A_c[ii])
            d = np.array([math.sin(ra), -math.cos(ra), 0.0])
            h = body.headm.ray_cast(Vector(np.array([0.0, HEAD_Y, Zc[ii]]) + d * 0.25), Vector(-d), 0.25)
            r_hit = (0.25 - h[3]) if h[0] is not None else 0.090
            Pc[ii] = np.array([0.0, HEAD_Y, Zc[ii]]) + d * (r_hit + 0.018 + 0.003 * (1 - Tc[ii]))
            Nc[ii] = d
        c_ch = splate(pc, Pc, Nc, w, np.dstack([Qc * 0.14, Tc * 0.16]) * tile("chestnut"), "chestnut", thick=0.0036, edge="strap", ew=0.0044, name=f"cheek_{sg}")
        riv(pc, c_ch, [(0.20, 0.22), (0.80, 0.22), (0.25, 0.78)], 0.0032)

    u_ch = np.linspace(-1, 1, 19)
    ang_ch = u_ch * math.radians(42.0)
    z_ch = 1.648 + 0.026 * u_ch ** 2
    r_ch = 0.076 + 0.016 * u_ch ** 2
    P_ch = np.column_stack([r_ch * np.sin(ang_ch), HEAD_Y - r_ch * np.cos(ang_ch), z_ch])
    N_ch = unit(np.column_stack([np.sin(ang_ch), -np.cos(ang_ch), np.full_like(u_ch, -0.35)]))
    pc.ribbon(P_ch, N_ch, w, 0.011, 0.0034, "strap", flat=True, tag="chin_strap")
    return pc


def clear_of(c, pc, gap, far=0.05):
    """push a cloth out until it lies gap over everything already in the piece, smoothly"""
    bv = BVHTree.FromPolygons(np.vstack(pc.v).tolist(), [tuple(f) for f in pc.f]); n = outward(c); e = np.zeros(c.P.shape[:2])
    for i in np.ndindex(e.shape):
        h = bv.ray_cast(Vector(c.P[i] + n[i] * far), Vector(-n[i]), far + 0.03)
        if h[0] is not None:
            e[i] = max(0.0, far - h[3] + gap)
    md = ("nearest", "wrap" if c.wrap else "nearest"); e = np.maximum(gaussian_filter(e, 2.5, mode=md), gaussian_filter(np.maximum(e, gaussian_filter(e, 1.0, mode=md)), 0.8, mode=md)); c.P = c.P + n * e[..., None]


# ================================================================ 02. CHEST (Wrinkled Linen Sleeves, Tailored Chestnut Jerkin, Draped Cowl/Hood)
def chest():
    pc = FPiece("f_chest_" + OUTFIT)
    # 1. Weathered olive-brown under-tunic + sculpted WRINKLED linen sleeves (02. CHEST Front, Side & Back!)
    run_a = run_extra(0.006, 0.004, 0.008)
    def sleeve_wrinkles(V, N):
        # Subtle organic diagonal cloth ease along the sleeves (no caterpillar rings!)
        x_a = np.abs(V[:, 0])
        arm_m = sstep(0.16, 0.24, x_a) * sstep(0.62, 0.56, x_a)
        fold = 0.0020 * (0.5 + 0.5 * np.sin(x_a * 48.0 + V[:, 1] * 35.0 + V[:, 2] * 25.0))
        return run_a(V, N) + arm_m * (0.0045 + fold)
    skin_layer(pc, "olive", lambda V: (V[:, 2] > 1.07) & (V[:, 2] < 1.64) & (np.abs(V[:, 0]) < 0.62),
               [((0, 0, 1.09), (0, 0, -1)), ((0, 0, 1.62), (0, 0, 1)), ((0.60, 0, 0), (1, 0, 0)), ((-0.60, 0, 0), (-1, 0, 0))],
               lift=0.0105, smooth=5, extra=sleeve_wrinkles, uv=arm_uv, period=0.28, tag="tunic_sleeves")

    # 2. Tailored multi-panel chestnut leather bodice / jerkin (02. CHEST Front, Side & Back — tucked cleanly below cowl!)
    z_bot_j = per([0, 28, 60, 110, 180], [1.078, 1.098, 1.124, 1.116, 1.095])
    z_top_j = per([0, 35, 65, 90, 125, 180], [1.525, 1.525, 1.490, 1.425, 1.500, 1.530])
    J = tgrid("jerkin", z_bot_j, z_top_j, 0.0190, "chestnut", nv=54, nu=150); clear_of(J, pc, 0.0062); J.nrm = J.N = outward(J)
    plate(pc, J, 0.0040, "strap", 0.0062)

    # Raised rolled leather armhole borders & double-stitched princess seams (Front, Side & Back!)
    for a_seam in (-34.0, 34.0, -142.0, 142.0):
        zs = np.linspace(float(z_bot_j(a_seam)) + 0.010, float(z_top_j(a_seam)) - 0.012, 22)
        as_ = a_seam + (7.0 if abs(a_seam) < 90 else -6.0) * np.sin(np.linspace(0, math.pi, 22)) * np.sign(a_seam)
        P_s, N_s, W_s = on(J, as_, zs, 0.0036)
        pc.ribbon(P_s, N_s, W_s, 0.012, 0.0044, "strap", flat=True, tag="princess_seam")
        # Subtle steel studs along upper princess seams
        for idx_r in (4, 10, 16):
            rivets(pc, [P_s[idx_r] + N_s[idx_r] * 0.002], [N_s[idx_r]], [W_s[idx_r]], 0.0030)

    # Center front raised placket + 3 BOLD 3D sculpted leather frog-clasp tabs with brass/steel studs (02. CHEST Front!)
    zf = np.linspace(1.088, 1.495, 22)
    Pf, Nf, Wf = on(J, np.zeros_like(zf), zf, 0.0036)
    pc.ribbon(Pf, Nf, Wf, 0.016, 0.0044, "strap", flat=True, tag="front_placket")
    for z_t in (1.168, 1.235, 1.302):
        # Hourglass frog-clasp leather bar + 2 vertical clover end-tabs + 3 steel rivets!
        at = np.linspace(-20.0, 20.0, 11)
        Pt, Nt, Wt = on(J, at, np.full_like(at, z_t), 0.0068)
        pc.ribbon(Pt, Nt, Wt, 0.015, 0.0055, "strap", flat=True, tag="frog_bar")
        for s_tab in (-17.0, 17.0):
            zt_v = np.linspace(z_t - 0.016, z_t + 0.016, 5)
            Ptv, Ntv, Wtv = on(J, np.full_like(zt_v, s_tab), zt_v, 0.0062)
            pc.ribbon(Ptv, Ntv, Wtv, 0.014, 0.0048, "strap", flat=True, tag="frog_tab")
        rivets(pc, [Pt[1] + Nt[1] * 0.003, Pt[5] + Nt[5] * 0.003, Pt[-2] + Nt[-2] * 0.003],
               [Nt[1], Nt[5], Nt[-2]], [Wt[1], Wt[5], Wt[-2]], 0.0044)

    # Upper front V-lacing with steel grommets (02. CHEST Front View!)
    for z_l in (1.365, 1.402, 1.438):
        for dx in (-1, 1):
            t_l = np.linspace(0, 1, 7)
            Al = dx * (-13.0 + 26.0 * t_l)
            Zl = z_l + 0.030 * t_l
            Pl, Nl, Wl = on(J, Al, Zl, 0.0058)
            pc.ribbon(Pl, Nl, Wl, 0.0058, 0.0032, "strap", flat=True, tag="front_lace")
        # Steel grommets on left & right of lacing
        Pg, Ng, Wg = on(J, np.array([-13.0, 13.0]), np.array([z_l, z_l]), np.array([0.0052, 0.0052]))
        for i_g in (0, 1):
            pc.torus(Pg[i_g], Ng[i_g], 0.0055, 0.0018, Wg[i_g], seg=12, ring=5, tag="grommet")

    # Full back corset criss-cross lacing with twin vertical rows of steel grommets (02. CHEST Back View!)
    for z_l in np.linspace(1.125, 1.425, 8):
        for dx in (-1, 1):
            t_l = np.linspace(0, 1, 7)
            Al = 180.0 + dx * (-17.0 + 34.0 * t_l)
            Zl = z_l + 0.036 * t_l
            Pl, Nl, Wl = on(J, Al, Zl, 0.0058)
            pc.ribbon(Pl, Nl, Wl, 0.0064, 0.0034, "strap", flat=True, tag="back_lace")
        Pg, Ng, Wg = on(J, np.array([163.0, 197.0]), np.array([z_l, z_l]), np.array([0.0052, 0.0052]))
        for i_g in (0, 1):
            pc.torus(Pg[i_g], Ng[i_g], 0.0052, 0.0018, Wg[i_g], seg=12, ring=5, tag="grommet")

    # 3. Torn cowl (owner 2026-12-23: it must read as a cowl over a leather breastplate): a ragged shoulder piece over the leather, loose folds round the neck, the hood hanging behind
    tri = lambda x: 1 - np.abs((x % 1) * 2 - 1); an = lambda t: np.asarray(t, float) % 360
    tear = lambda t: 0.030 * tri(an(t) / 360 * 27 + 0.30 * np.sin(np.radians(3 * an(t)))) ** 1.2 * (0.55 + 0.45 * np.sin(np.radians(5 * an(t)) + 0.6)) + 0.012 * tri(an(t) / 360 * 61)
    run_ = lambda t: np.interp(np.abs(((an(t) + 180) % 360) - 180), [0, 30, 60, 90, 120, 150, 180], [0.190, 0.178, 0.168, 0.170, 0.180, 0.205, 0.255]) - tear(t)
    m = mantle_grid("cowl_cape", length=run_, lift=0.018, arms=True, folds=9, fold=0.006, flare=0.10, neck=1.585, nv=44, nu=420, mat="cowlw", zmin=1.30); clear_of(m, pc, 0.0095)
    n = outward(m); m.P = m.P + n * (0.030 * np.clip(-np.cos(np.radians(m.th)), 0, 1) ** 2.0 * np.sin(np.pi * np.linspace(0, 1, m.P.shape[0])[:, None]) ** 1.2 * (0.8 + 0.35 * np.sin(np.linspace(0, 1, m.P.shape[0])[:, None] * 3 * np.pi)))[..., None]; m.W = smooth_grid(m.W, 6, wrap=True); m.margin = 0.0; plate(pc, m, 0.0034, "cord", 0.0036)
    nu_c = int(110 * F_); a = np.arange(nu_c) / nu_c * 2 * np.pi; t = np.linspace(0, 1, 30)[:, None]; bk = 0.5 - 0.5 * np.cos(a)
    Z = 1.508 + 0.022 * bk + (0.108 + 0.022 * bk) * t; r = np.interp(t, [0, 0.25, 0.6, 0.9, 1], [0.152, 0.138, 0.116, 0.099, 0.090]) + 0.012 * bk
    ph = 3.0 * t + 0.40 * np.sin(a + 0.8) + 0.16 * np.sin(2 * a); r = r + 0.0130 * np.abs(np.sin(np.pi * ph)) ** 0.7 * np.sin(np.pi * np.clip(t * 0.9 + 0.08, 0, 1)) ** 0.5 + 0.003 * np.sin(6 * a + 5 * t)
    P = np.stack([r * np.sin(a), NECK_Y - r * np.cos(a), Z + 0 * r], -1); inn = P[-1:] - np.stack([np.sin(a), -np.cos(a), 0 * a + 1.6], -1)[None] * 0.012; P = np.concatenate([P, inn]); w = np.broadcast_to(bone(Spine2=1.0), P.shape[:2] + (NB,)) * 1.0; k = np.clip(np.linspace(-0.1, 1, len(P)), 0, 1)[:, None, None] * 0.45; w = w * (1 - k) + np.broadcast_to(bone(Neck=1.0), w.shape) * k
    c = Cloth("cowl", P, np.dstack([np.broadcast_to(np.linspace(0, 1, nu_c + 1) * 2, (len(P), nu_c + 1)), np.broadcast_to(np.linspace(0, 0.55, len(P))[:, None], (len(P), nu_c + 1))]), "cowlw", w, wrap=True); clear_of(c, pc, 0.0040, 0.03); c.N = outward(c); pc.cloth(c)
    return pc


# ================================================================ 04a. WAIST (Split Belt Slot: Double Belt, Diagonal Hip Strap, Steel Tips & Saddle Pouch)
def waist():
    pc = FPiece("f_waist_" + OUTFIT)
    R2 = lambda t, z: TR(t, np.clip(np.asarray(z, float), TZ[0], TZ[-1]))
    belt(pc, 1.158, 0.038, 0.0056, 0.030, R=R2, buckle_th=-6.0, buckle_size=1.26, tongue=0.0, holes=5, loops=(-28.0, 14.0), clear=0.030)
    belt(pc, lambda t: 1.094 - 0.042 * np.sin(np.radians(t - 18.0)), 0.032, 0.0052, 0.034, R=R2,
         buckle_th=18.0, buckle_size=1.12, tongue=0.22, tongue_th=24.0, clear=0.033)

    # Back hanging strap tongue with steel strap-end tip (04. LEGS Back View!)
    zb = np.linspace(1.158, 0.940, 16)
    tb = np.full(16, -148.0)
    rb = hipR(tb, np.clip(zb, 0.90, 1.24)) + 0.038
    Pb = pol(tb, zb, rb)
    Ob = radial(tb)
    wb = hipW(tb, np.clip(zb, WZ[0], WZ[-1]))
    pc.ribbon(Pb, Ob, wb[5], 0.024, 0.0046, "strap", flat=True, tag="back_tongue")
    pc.ribbon(Pb[-3:], Ob[-3:], wb[5], 0.025, 0.0054, "plain", flat=True, tag="tip")

    # Sculpted contoured right-hip chestnut leather saddle pouch (04. LEGS Front & Side View!)
    zt = 1.112
    t_p = np.array([-74.0])
    r_p = float(TR(t_p, np.array([zt]))[0] + 0.029)
    p_p = pol(t_p, np.array([zt]), np.array([r_p]))[0]
    o_p = radial(t_p)[0]
    w_p = hipW(t_p, np.array([1.11]))[0]
    pouch(pc, p_p, o_p, w_p, 0.098, 0.114, 0.046, "chestnut", "darklea")
    return pc


# ================================================================ 04. LEGS (Wrinkled Leather Trousers, Pleated Olive Skirt, Double Belt & Saddle Pouch)
_lz = np.arange(0.10, 0.94, 0.03)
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
    pc = FPiece("f_legs_" + OUTFIT)
    run_ = run_extra(0.0095, 0.0075, 0.014)
    # Wrinkled, slightly relaxed weathered dark-brown leather trousers (04. LEGS Front, Side & Back — NOT tight leggings!)
    def trouser_creases(V, N):
        z = V[:, 2]
        # Subtle tailored knee/thigh ease creases (no caterpillar rings!)
        cr = 0.0018 * (0.5 + 0.5 * np.sin(z * 42.0 + V[:, 0] * 28.0 + V[:, 1] * 20.0))
        m_leg = sstep(0.38, 0.48, z) * sstep(0.92, 0.78, z)
        return run_(V, N) * sstep(0.42, 0.54, z) + 0.005 * sstep(0.95, 0.58, z) + m_leg * cr

    skin_layer(pc, "darklea", lambda V: (V[:, 2] > 0.09) & (V[:, 2] < 1.18) & (body.arm_w < 0.02),
               [((0, 0, 1.155), (0, 0, 1)), ((0, 0, 0.140), (0, 0, -1))],
               lift=0.0105, smooth=6, extra=trouser_creases, uv=legs_uv, period=0.55, tag="trousers")

    # Deeply pleated, softly draped weathered olive overskirt with organic frayed hem (04. LEGS Front, Side & Back!)
    nv_s, nu_s = int(32 * F_), int(104 * F_)
    Vs, As = np.meshgrid(np.linspace(0, 1, nv_s), np.arange(nu_s) / float(nu_s), indexing="ij")
    Ts = -180.0 + 360.0 * As
    # Organic multi-frequency ragged/frayed hem (NO cartoon sawtooth triangles!)
    fray = (0.016 * np.sin(As * 10.0 * math.pi + 0.5)
            + 0.011 * np.cos(As * 19.0 * math.pi + 1.2)
            + 0.007 * np.sin(As * 33.0 * math.pi)
            + 0.004 * np.cos(As * 51.0 * math.pi))
    z_bot = 0.735 + fray
    Zs = z_bot + (1.155 - z_bot) * Vs
    s_v = sstep(1.13, 0.73, Zs)
    # 10 deep natural cloth drape pleats radiating strictly outward from the waist down to the frayed hem!
    pleat = (0.012 * (0.5 + 0.5 * np.sin(As * 20.0 * math.pi + 0.4)) + 0.004 * (0.5 + 0.5 * np.cos(As * 34.0 * math.pi))) * (s_v ** 1.15)
    rs = skirtR(Ts, Zs) + 0.026 + 0.018 * s_v + pleat
    Vs_u, As_u = np.meshgrid(np.linspace(0, 1, nv_s), np.linspace(0, 1, nu_s + 1), indexing="ij")
    Zs_u = np.pad(Zs, ((0, 0), (0, 1)), mode="wrap")
    Us = np.dstack([As_u, (Zs_u - 0.65) / 0.55])
    f_l = sstep(-22.0, 22.0, ((Ts + 180.0) % 360.0) - 180.0)[..., None]
    ws = f_l * skirtW(Ts, Zs, 1) + (1 - f_l) * skirtW(Ts, Zs, -1)
    skirt = Cloth("pleated_overskirt", pol(Ts, Zs, rs), Us, "orag", ws, wrap=True)
    skirt.N = outward(skirt)
    pc.cloth(skirt)

    # Clean dark waistband at top of overskirt (sits seamlessly underneath the separate waist belt!)
    b_w = tgrid("skirt_waist", per([0, 180], [1.118, 1.118]), per([0, 180], [1.160, 1.160]), 0.024, "darklea", nv=8, W=lambda t, z: hipW(t, z))
    plate(pc, b_w, 0.0026, "strap", 0.0045)
    return pc


# ================================================================ 03. GLOVES (Multi-Panel Riveted Chestnut Vambraces & Leather Gloves)
def hands(sg):
    pc = FPiece(f"f_hands_{OUTFIT}." + ("L" if sg > 0 else "R"))
    s = SIDE[sg]
    fa, hd = bone(**{s + "ForeArm": 1.0}), bone(**{s + "Hand": 1.0})
    # Tailored chestnut leather gloves (03. GLOVES!)
    skin_layer(pc, "bootlea", lambda V: V[:, 0] * sg > 0.64, [((sg * 0.675, 0, 0), (-sg, 0, 0))],
               lift=0.0048, smooth=3, tag="glove")

    # Main flared chestnut leather vambrace cuff (03. GLOVES Front, Side & Back!)
    off = lambda x: 0.0125 + 0.012 * sstep(0.68, 0.49, x)
    X0, X1 = 0.714, 0.498
    b = limb_grid("bracer", "arm", sg, X0, X1, lambda v, p: off(X0 + (X1 - X0) * v), "chestnut", nv=24, nu=56)
    b.W = np.broadcast_to(fa, b.P.shape[:2] + (NB,)).copy()
    plate(pc, b, 0.0036, "strap", 0.0058)

    G = limb("arm", "arm", sg, 0.72, 0.47)
    # Sculpted raised outer dorsal leather guard overlay panel with beveled seam & 6 steel rivets (03. GLOVES Side & Back!)
    q = np.linspace(0, 1, 13)
    t = np.linspace(0, 1, 15)
    T, Q = np.meshgrid(t, q, indexing="ij")
    A = -62.0 + 124.0 * Q
    B_ = 0.706 - 0.198 * T
    P, n, _ = on(G, A, B_, off(B_) + 0.0042)
    vp = splate(pc, P, n, fa, np.dstack([Q * 0.16, T * 0.22]) * tile("chestnut"), "chestnut", thick=0.0034, edge="strap", ew=0.0044, name="vambrace_guard")
    riv(pc, vp, [(0.14, 0.14), (0.14, 0.86), (0.50, 0.14), (0.50, 0.86), (0.86, 0.14), (0.86, 0.86)], 0.0038)

    # 2 thick buckled leather straps wrapping the inner forearm (03. GLOVES Side View!)
    for x in (0.550, 0.656):
        a = np.linspace(45, 315, 28)
        P, n, _ = on(G, a, 0 * a + x, off(x) + 0.0040)
        pc.ribbon(P, n, fa, 0.018, 0.0042, "strap", flat=True, tag="strap")
        buckle(pc, P[6] + n[6] * 0.003, n[6], P[7] - P[5], fa, 0.021)

    # Raised stitched leather wrist cuff trim between vambrace and glove
    aw = np.linspace(-180, 180, 32)
    Pw, nw, _ = on(G, aw, 0 * aw + 0.712, off(0.712) + 0.0045)
    pc.ribbon(Pw, nw, fa, 0.014, 0.0042, "strap", closed=True, flat=True, tag="wrist_rim")
    return pc


# ================================================================ 05. FEET (Tailored Chestnut Ranger Boots with Flat Fold-Over Cuff & Ankle Creases)
def feet(sg):
    pc = FPiece(f"f_feet_{OUTFIT}." + ("L" if sg > 0 else "R"))
    s = SIDE[sg]
    lg, ft = bone(**{s + "Leg": 1.0}), bone(**{s + "Foot": 1.0})
    V, N, F = boot(pc, sg, 0.145, "bootlea", "darklea", lift=0.0105, close=0.022)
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
    pc.ribbon(np.column_stack([O + no * 0.0022, np.full(76, 0.017)]), n3 + UP * 0.6, w, 0.009, 0.0048, "strap", mat="bootlea", closed=True, tag="welt")
    pc.ribbon(np.column_stack([O + no * 0.0020, np.full(76, 0.006)]), n3, w, 0.020, 0.011, "strap", mat="darklea", closed=True, flat=True, tag="solewall")

    # Tailored mid-calf chestnut leather shaft with subtle 3D ANKLE SLOUCH CREASES (05. FEET Front & Side View!)
    def shaft_off(v, p):
        # Soft horizontal leather slouch wrinkles near the ankle (v in 0.08..0.42)
        slouch = 0.0045 * np.sin(v * 26.0) * sstep(0.05, 0.16, v) * sstep(0.48, 0.30, v)
        return 0.0125 + 0.0045 * (1 - v) ** 2.5 + 0.005 * v ** 2 + slouch
    sh = limb_grid("shaft", "leg", sg, 0.115, 0.432, shaft_off, "bootlea", nv=28, nu=56)
    sh.W = np.broadcast_to(lg, sh.P.shape[:2] + (NB,)).copy()
    plate(pc, sh, 0.0034, "strap", 0.0050)

    # Crisp flat-lying straight-edged fold-over leather top cuff (NOT a puffed donut — 05. FEET Front, Side & Back!)
    G = limb("shin", "leg", sg, 0.100, 0.455)
    nu_c = 52
    q_c = np.arange(nu_c) / float(nu_c)
    t_c = np.linspace(0, 1, 9)
    Tc, Qc = np.meshgrid(t_c, q_c, indexing="ij")
    A_c = -180.0 + 360.0 * Qc
    Zc = 0.348 + (0.436 - 0.348) * Tc
    # Sleek tapered straight-walled fold-over collar (slightly wider at top rim, flat profile!)
    off_c = 0.0195 + 0.0050 * Tc
    Pc, nc, _ = on(G, A_c, Zc, off_c)
    Tc_u, Qc_u = np.meshgrid(t_c, np.linspace(0, 1, nu_c + 1), indexing="ij")
    cuff_c = Cloth("boot_cuff", Pc, np.dstack([Qc_u * 0.35, Tc_u * 0.12]) * tile("chestnut"), "chestnut",
                   np.broadcast_to(lg, Pc.shape[:2] + (NB,)).copy(), wrap=True)
    cuff_c.N = nc
    plate(pc, cuff_c, 0.0038, "strap", 0.0048)
    return pc


run(OUTFIT, [("legs", legs), ("chest", chest), ("waist", waist), ("hands", hands), ("feet", feet), ("head", head)],
    ["trim", "chestnut", "darklea", "bootlea", "emboss", "cowlw", "olive", "orag"])
