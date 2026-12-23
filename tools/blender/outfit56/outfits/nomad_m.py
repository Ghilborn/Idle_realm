"""Male nomad: velvet hood and cowl (head), linen shirt under an open velvet vest (shirt), layered sash with belt, coins and pouches
(waist), two-coloured baggy trousers (legs), leather bracers (hands), cuffed boots (feet). The worked example for shapes.py; first version.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/nomad_m.py -- --fast
"""
import os
import sys

os.environ["OUTFIT_SEX"] = "m"
os.environ["OUTFIT_TILTED"] = "1"          # its numbers were written on the leaning body; do not copy this line into a new outfit
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shapes import *

ROW["silk"] = (0.62, 0.70, 0.08)
R = torso_shell(1.02, 1.57)
KN = -48.0                                 # the sash's knot: angle on his right front


def con(a):
    return lambda t: np.full(np.shape(t), float(a))


def name(slot):
    return f"{SX}_{slot}_nomad"


def hide(c):
    """solved, but drawn only through its trim function"""
    c.hidden = True; return c


# ================================================================ LEGS
def baggy(V, N):
    """how far the trousers stand off the leg, with folds; gathered under the knee, less on the inside where the legs meet"""
    z = V[:, 2]; a = np.arctan2(V[:, 1], np.abs(V[:, 0]) - 0.12)
    e = np.interp(z, [0.30, 0.335, 0.375, 0.42, 0.55, 0.72, 0.86, 0.96, 1.04], [0.003, 0.006, 0.028, 0.034, 0.030, 0.026, 0.016, 0.006, 0.001])
    f = 0.30 * np.sin(6 * a + 7 * z + np.sin(z * 19)) + 0.12 * np.sin(11 * a - 13 * z)
    f = f + 0.22 * np.sin(z * 62 + 2.2 * np.sin(2 * a) + 1.3 * np.sin(a)) * np.exp(-((z - 0.44) / 0.12) ** 2)
    inner = np.clip(-N[:, 0] * np.sign(V[:, 0]), 0, 1); e = e * (1 + f) * (1 - 0.55 * inner * sstep(0.45, 0.75, z))
    room = (np.abs(V[:, 0]) - 0.004) / np.maximum(inner, 0.25) - 0.006; return np.where(inner > 0.25, np.minimum(e, np.maximum(room, 0)), e)


def legs():
    pc = Piece(name("legs"))
    V, N, F, W = skin_layer(pc, ("cloth_main", "pattern"), lambda V: (V[:, 2] > 0.28) & (V[:, 2] < 1.12) & (body.arm_w < 0.02), lift=0.0055, smooth=6, extra=baggy,
                            fine=not FAST, cuts=[((0, 0, 1.085), (0, 0, 1)), ((0, 0, 0.315), (0, 0, -1))], uv=leg_uv, period=0.55, tag="trousers")
    zs = np.linspace(1.04, 0.345, 60)
    for d in (-0.011, 0.011):
        seam_line(pc, V, F, W, zs, 1, "braid", 0.0075, lambda z, d=d: 0.012 + d)
    seam_line(pc, V, F, W, zs, -1, "braid", 0.0085, lambda z: 0.012)
    CLOTHS.append((pc, torso_grid("waistband", hipR, con(1.052), con(1.092), 0.0085, "leather2", nv=8, nu=160), None)); return pc


# ================================================================ SHIRT AND VEST
def chest():
    pc = Piece(name("chest"))
    loose = lambda V, N: 0.0035 * sstep(1.40, 1.15, V[:, 2]) * (1 + 0.6 * np.sin(14 * np.arctan2(V[:, 0], 0.05 - V[:, 1]) + 5 * V[:, 2]))
    skin_layer(pc, "linen", lambda V: (V[:, 2] > 1.0) & (V[:, 2] < 1.64) & (np.abs(V[:, 0]) < 0.64), lift=0.0045, smooth=8, extra=loose, wedge=(1.375, 1.56, 0.050), fine=not FAST,
               cuts=[((0, 0, 1.045), (0, 0, -1)), ((0, 0.09, 1.560), (0, -0.45, 1)), ((0.615, 0, 0), (1, 0, 0)), ((-0.615, 0, 0), (-1, 0, 0))], uv=torso_uv, period=1.0, tag="shirt")
    zt = per([0, 24, 45, 62, 78, 95, 112, 135, 180], [1.560, 1.555, 1.530, 1.480, 1.410, 1.385, 1.410, 1.500, 1.555])
    zb = per([0, 24, 34, 60, 90, 130, 180], [1.050, 1.052, 1.062, 1.092, 1.100, 1.100, 1.095]); T0 = 25.0
    v = hide(torso_grid("vest", R, zb, zt, lambda T, Z: 0.0150 + 0.010 * sstep(1.20, 1.07, Z) + 0.005 * sstep(1.26, 1.36, Z) * sstep(48, 72, np.minimum(T % 360, 360 - T % 360)) * sstep(142, 118, np.minimum(T % 360, 360 - T % 360)), "velvet", T0, 360 - T0, 54, 230, margin=0.010)); v.on_layers = 0.0080; v.sigma = 4.0
    U = lambda deg: (deg - T0) / (360 - 2 * T0)

    def trim(p, c=v):
        plate(p, c, 0.0032, "braid", 0.0085)
        for sg in (1, -1):                                         # brocade facings with studs along the opening
            f = (lambda a: U(a)) if sg > 0 else (lambda a: 1 - U(a))
            a = lambda t, f=f: f(T0 + 0.6); b = lambda t, f=f: f(T0 + 21.0 + 2.5 * np.sin(np.pi * t) - 4.0 * t); l, r = (a, b) if sg > 0 else (b, a)
            g = panel_on("facing", c, 0.018, 0.955, l, r, 0.0018, "brocade", 40, 10); plate(p, g, 0.0016, "braid", 0.0068); m, k = g.P.shape[:2]
            for i in range(6):
                j = int((0.10 + 0.155 * i) * (m - 1)); q = 2 if sg > 0 else k - 3; rivets(p, [g.P[j, q]], [g.N[j, q]], [g.W[j, q]], 0.0062)
    CLOTHS.append((pc, v, trim))
    for sg in (1, -1):
        s = hide(shoulder_band("shoulder", sg, (0.128, 0.142, 0.132), 0.118, 1.470, 1.440, 0.0165, "velvet", tuck=zt, depth=0.010)); s.on_layers = 0.0075; s.max_off = 0.002; CLOTHS.append((pc, s, lambda p, s=s: plate(p, s, 0.0032, "braid", 0.0080)))
        k = hide(shoulder_cap("cap", sg, 0.186, 0.285, 0.018, 0.034, "velvet", 78))

        def ctrim(p, k=k):
            plate(p, k, 0.0036, "braid", 0.0080); plate(p, panel_on("cap_band", k, 0.45, 0.90, 0.05, 0.95, 0.0016, "brocade", 6, 34), 0.0012, "braid", 0.0050)
        CLOTHS.append((pc, k, ctrim)); sleeve(pc, sg)

    def laces(p):
        for sg in (1, -1):
            u = np.linspace(0, 1, 16); ln = 0.150 if sg > 0 else 0.135; L = np.column_stack([sg * (0.030 + 0.012 * np.sin(u * 2.2)), 0 * u, 1.485 - ln * u])
            for i in range(16):
                h = body.ray(body.bvh, np.array([L[i, 0], -0.3, L[i, 2]]), np.array([0, 1.0, 0]), 0.6); L[i, 1] = h[1] - 0.0125
            L[:, 1] = gaussian_filter1d(L[:, 1], 1.5, mode="nearest"); w = body.weights(L); F_ = np.array([0, -1.0, 0]); p.ribbon(L, F_, w, 0.0036, 0.0032, "rope", seg=6, tag="lace")
            p.bead(L[-1] + DOWN * 0.005, DOWN, 0.0045, 0.0065, w[-1], "plain", tag="lace"); p.torus(L[0], F_, 0.0036, 0.0011, w[0], seg=12, ring=5)
    pc.after = laces; return pc


def sleeve(pc, sg):
    """full linen sleeve gathered into a cuff"""
    _ay, _az, ring, ao = arm_tools(sg); nu = 90 if not FAST else 50; ph = np.arange(nu) / nu * 360; x0 = 0.203 + 0.012 * (0.5 - 0.5 * np.cos(np.radians(ph)))
    s = puff("sleeve", ring, ph, x0, 0.612, 60 if not FAST else 30, 0.0080, 0.022, 0.55, 0.80, 1.3 * sg, 0.0, "linen"); s.UV = s.UV * [2.0 / 3.0, 2.0 / 3.0]; s.margin = 0.0075; s.is_layer = True
    f = puff("cuff_frill", ring, ph, np.full(nu, 0.606), 0.704, 12, 0.0062, 0.002, 0, 0, 0.4, 0.2, "linen"); CLOTHS.append((pc, s, None))
    CLOTHS.append((pc, f, lambda p, c=f: p.ribbon(c.P[-1], unit(ao(c.P[-1])), c.W[-1], 0.0055, 0.0030, "rope", closed=True, tag="cuff")))


# ================================================================ HANDS
def hands(sg):
    """wide leather bracer over the shirt's cuff"""
    pc = Piece(name("hands") + (".L" if sg > 0 else ".R")); c = hide(limb_grid("bracer", "arm", sg, 0.602, 0.688, 0.0180, "leather", 18, 60, 0.0015))

    def tr(p, c=c):
        plate(p, c, 0.0042, "strap", 0.0085); n = outward(c); a, b = c.P.shape[:2]; k = int(0.25 * b)
        for v in (0.30, 0.70):
            i = int(v * (a - 1)); band(p, c, v, 0.0125, 0.0006, 0.55, 1.0, None, 0.0030); buckle(p, c.P[i, k] + n[i, k] * 0.004, n[i, k], c.P[i, (k + 1) % b] - c.P[i, k - 1], c.W[i, k], 0.0125)
        i = (a - 1) // 2; j = np.arange(0, b, max(1, b // 14)); rivets(p, c.P[i, j], n[i, j], c.W[i, j], 0.0024)
    CLOTHS.append((pc, c, tr)); return pc


# ================================================================ WAIST
def waist():
    pc = Piece(name("waist")); nu, nv = (250, 40) if not FAST else (124, 20); k = [0, 0.06, 0.18, 0.32, 0.50, 0.70, 0.90, 1]; pch = lambda y: PchipInterpolator(k, y)

    def wrap(nm, mat, z0, z1, off, count, amp, s0=0.0):
        """a gathered sash once round the body from the knot; count = folds across it"""
        s = np.linspace(0, 1, nu); V, S = np.meshgrid(np.linspace(0, 1, nv), s, indexing="ij"); T = KN + 360 * S; h = (z1(s) - z0(s))[None]; Z = z0(s)[None] + h * V
        t = sstep(0, 0.08, S) * sstep(1, 0.92, S); d = amp * (0.35 + 0.65 * t) * (1 + pipe(2 * np.pi * (V * count + 0.30 * np.sin(S * 8 + s0) + 0.14 * np.sin(S * 19 + V * 4)), 0.03))
        P = pol(T, Z, hipR(T, Z) + off + d); t2 = sstep(0.86, 0.95, Z)[..., None]; f = sstep(-0.05, 0.05, P[..., 0])[..., None]
        W = hipW(T, Z) * t2 + (skirtW(T, Z, 1) * f + skirtW(T, Z, -1) * (1 - f)) * (1 - t2)
        UV = np.dstack([0.04 + 0.94 * S, 0.30 + 0.19 * V]) if mat == "scarf" else np.dstack([S * tile(mat), V * h * tile(mat) * 1.3 + 0.03])
        return Cloth(nm, P, UV, mat, W, margin=0.013, weight_fix=0.35)
    top = wrap("sash_top", "scarf", pch([1.040, 1.040, 1.050, 1.050, 1.045, 1.040, 1.035, 1.040]), pch([1.076, 1.090, 1.110, 1.118, 1.122, 1.120, 1.105, 1.080]), 0.0165, 3.2, 0.0042)
    low = wrap("sash_low", "stripe", pch([0.985, 0.955, 0.925, 0.925, 0.950, 0.955, 0.965, 0.990]), pch([1.052, 1.056, 1.062, 1.064, 1.062, 1.058, 1.052, 1.052]), 0.0145, 4.2, 0.0040, 2.0); top.on_layers, low.on_layers = 0.0075, 0.0060

    def ltrim(p, c=low):
        q, o, w = resample(c.P[0], 200 if not FAST else 100, c.normals(out_pol)[0], c.W[0]); p.ribbon(q + unit(o) * 0.001, o, w, 0.0080, 0.004, "braid", tag="sash_edge"); m = int(0.36 * len(q))
        for x, y, z in zip(*spaced(q[4:m], 0.0275, o[4:m], w[4:m])):
            h = unit(np.array([y[0], y[1], 0.0])); p.coin(x + h * 0.006 + DOWN * 0.003, h, DOWN, 0.0125, z, RNG)
    CLOTHS.append((pc, low, ltrim)); CLOTHS.append((pc, top, lambda p, c=top: p.ribbon(c.P[-1], c.normals(out_pol)[-1], c.W[-1], 0.0045, 0.0035, "rope", tag="sash_edge")))

    # ---- belt with buckle, pouches, its hanging end and cords
    tilt = lambda T: 1.043 + 0.008 * np.sin(np.radians(T + 40))
    b = hide(torso_grid("belt", hipR, lambda T: tilt(T) - 0.0205, lambda T: tilt(T) + 0.0205, 0.0315, "leather2", 0, 360, 8, 200, margin=0.024))
    b.W = hipW(np.broadcast_to(np.linspace(0, 360, b.P.shape[1]), b.P.shape[:2]), b.P[..., 2]); b.on_layers = 0.018

    def btrim(p, c=b):
        plate(p, c, 0.0042, "strap", 0.0060); n = outward(c); i = c.P.shape[0] // 2; m = c.P.shape[1]; buckle(p, c.P[i, 0] + n[i, 0] * 0.003, n[i, 0], np.array([1.0, 0, 0]), c.W[i, 0], 0.044)
        for deg, wd, ht in ((66, 0.088, 0.112), (-103, 0.080, 0.100)):
            j = int((deg % 360) / 360 * (m - 1)); o = unit(np.array([n[i, j][0], n[i, j][1], 0])); w = 0.55 * c.W[i, j] + 0.45 * skirtW(np.array(float(deg)), np.array(0.93), 1 if deg > 0 else -1)
            pouch(p, c.P[i, j] + o * 0.0030 + DOWN * 0.020, o, w, wd, ht, 0.042); r = np.linspace(-1, 1, 8); s = np.cross(UP, o)
            for x in (-0.27, 0.27):                                # loops that carry the pouch over the belt
                q = c.P[i, j] + s * x * wd + UP * (0.028 * -r)[:, None] + o * (0.0062 + 0.002 * (1 - r ** 2))[:, None]; strap(p, q, np.broadcast_to(o, (8, 3)), np.broadcast_to(w, (8, NB)), 0.013, 0.003)
        z = np.linspace(tilt(27.0) + 0.012, 0.800, 30); T = 27.0 + 3.0 * np.linspace(0, 1, 30); near = float(hipR(np.array(27.0), np.array(0.99))) + 0.036
        r = np.maximum(hipR(T, z) + np.interp(z, [0.80, 0.93, 1.02], [0.052, 0.036, 0.037]), near); q = pol(T, z, r); w = skirtW(T, np.maximum(z, 0.80), 1); o = radial(T); strap(p, q, o, w, 0.027, 0.0040)
        for g in range(8, 27, 3):
            rivets(p, [q[g] + o[g] * 0.004], [o[g]], [w[g]], 0.0030)
        p.tassel(q[-1] + DOWN * 0.002, DOWN, 0.082, 0.0125, w[-1], RNG, seg=18)
        for d, l in ((9, 0.115), (13, 0.090)):
            t2 = np.full(14, 27.0 + d); zz = np.linspace(0.985, 0.985 - l, 14); q = pol(t2, zz, hipR(t2, zz) + 0.036); w = skirtW(t2, zz, 1); p.ribbon(q, radial(t2), w, 0.0055, 0.0050, "rope", tag="cord"); p.tassel(q[-1], DOWN, 0.062, 0.0095, w[-1], RNG, seg=14)
    CLOTHS.append((pc, b, btrim))

    # ---- knot
    zk = 1.066; r0 = float(hipR(np.array(KN), np.array(zk))) + 0.030; ck = pol(np.array(KN), np.array(zk), np.array(r0)); o = radial(np.array(KN)); tg = np.cross(UP, o); wk = hipW(np.array(KN), np.array(zk))
    A, Q = np.meshgrid(np.linspace(0, np.pi, 26), np.linspace(0, 2 * np.pi, 36), indexing="ij"); rr = 1 + 0.12 * pipe(8 * Q + 3.0 * np.cos(A) + 0.6 * np.sin(3 * A), 0.03) * np.sin(A)
    P = ck + tg * (np.cos(A) * 0.030)[..., None] + UP * (np.sin(A) * np.cos(Q) * 0.028 * rr)[..., None] + o * (np.sin(A) * np.sin(Q) * 0.024 * rr)[..., None]
    pc.cloth(Cloth("knot", P, np.dstack([0.55 + 0.1 * A / np.pi, 0.32 + 0.14 * Q / 6.283]), "scarf", np.broadcast_to(wk, A.shape + (NB,)).copy()))
    a = np.linspace(0, 2 * np.pi, 40, endpoint=False); lp = ck + UP * (np.cos(a) * 0.031)[:, None] + o * (np.sin(a) * 0.027)[:, None] + tg * (0.005 * np.sin(a))[:, None]
    pc.ribbon(lp, lp - ck, np.broadcast_to(wk, (40, NB)), 0.024, 0.008, "silk", mat="scarf", closed=True, tag="knot")

    # ---- hanging, fringed ends: two on his right from the knot, a striped one on his left
    def tail(nm, mat, th0, th1, z0, length, wide, lay, vy, side, skew):
        nt, nw = (60, 24) if not FAST else (32, 13); tq, bq = np.meshgrid(np.linspace(0, 1, nt), np.linspace(-1, 1, nw), indexing="ij"); Z = z0 - tq * length * (1 - skew * 0.10 * (1 + bq))
        w = 0.022 + wide * sstep(0, 0.35, tq); tc = th0 + (th1 - th0) * tq; stand = np.interp(Z, [0.60, 0.80, 0.93, 1.02, 1.07], [0.068, 0.060, 0.040, 0.031, 0.030]); T = tc + np.degrees(bq * w / 2 / (hipR(tc, Z) + stand))
        ff = pipe(2 * np.pi * (bq * 1.4 + 0.2 * np.sin(tq * 4 + vy * 9)) + vy * 7, 0.06); r = hipR(T, Z) + stand + lay + (0.003 + 0.007 * sstep(0.1, 0.7, tq)) * (1 + ff); P = pol(T, Z, np.maximum(r, r0 - 0.014 - 0.05 * tq + lay))
        UV = np.dstack([0.985 - (1 - tq) * length * 1.28, vy + 0.245 * (0.5 + 0.49 * bq)]) if mat == "scarf" else np.dstack([tq * length * tile(mat), bq * wide / 2 * tile(mat) + 0.1])
        g = sstep(0, 0.2, tq)[..., None]; W = hipW(np.array(th0), np.array(1.0)) * (1 - g) + skirtW(T, np.maximum(Z, 0.62), side) * g
        c = Cloth(nm, P, UV, mat, W, margin=0.042, weight_fix=0.35, pin_curve=sstep(0, 0.2, np.linspace(0, 1, nt))); c.on_layers = 0.012; c.sigma = 4.0

        def tr(p, c=c):
            n = c.normals(out_pol)
            for j in (0, -1):
                p.ribbon(c.P[:, j], n[:, j], c.W[:, j], 0.0042, 0.0030, "rope", tag="tail_edge")
            p.ribbon(c.P[-1], n[-1], c.W[-1], 0.0060, 0.0036, "braid", tag="tail_edge"); fringe(p, c.P[-1], c.W[-1], 0.050)
        CLOTHS.append((pc, c, tr))
    tail("tail_a", "scarf", KN + 2, KN + 9, zk - 0.010, 0.400, 0.105, 0.008, 0.5, -1, 1); tail("tail_b", "scarf", KN - 3, KN - 16, zk - 0.010, 0.330, 0.095, 0.0, 0.75, -1, -1)
    tail("tail_c", "stripe", 47, 52, 1.000, 0.200, 0.085, -0.004, 0.2, 1, 1); return pc


# ================================================================ HEAD
def head():
    """hood, and a thick scarf lying in rolls round the neck and on the shoulders"""
    pc = Piece(name("head")); hood(pc, "velvet", bottom=1.545); nu, nv = (180, 46) if not FAST else (90, 24)
    a = np.arange(nu) / nu * 2 * np.pi; V, A = np.meshgrid(np.linspace(0, 1, nv), a, indexing="ij"); fr = 0.5 + 0.5 * np.cos(A); front = np.cos(A) > 0
    inn = np.stack([0.082 * np.sin(A), 0.105 - np.where(front, 0.095, 0.085) * np.cos(A), 1.612 - 0.050 * fr ** 2], -1)
    out = np.stack([0.172 * np.sin(A), 0.100 - np.where(front, 0.132, 0.140) * np.cos(A), 1.560 - 0.145 * fr ** 1.55 - 0.055 * (1 - fr) ** 2], -1)
    P = inn + (out - inn) * np.stack([V, V, V ** 1.35], -1); P[..., 2] += 0.022 * np.sin(np.pi * V ** 0.8)
    for _ in range(3):
        d, n, _q = B.signed(body.bvh, P.reshape(-1, 3)); P = P + (n * np.clip(0.026 - d, 0, 0.04)[:, None]).reshape(P.shape); P = smooth_grid(P, 3, wrap=True)
    c = Cloth("cowl", P, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 2.0, (nv, nu + 1)), np.broadcast_to(np.linspace(0, 1, nv)[:, None] * 0.45, (nv, nu + 1))]), "velvet", None, wrap=True)
    n = c.normals(); n = n if n[nv // 2, :, 2].mean() > 0 else -n; roll = pipe(2 * np.pi * (V * 3.1 + 0.55 * np.sin(A + 0.6) + 0.12 * np.sin(3 * A)), 0.03) + 0.25 * np.sin(17 * A + 9 * V)
    c.P = P + n * (0.0085 * sstep(0, 0.12, V) * sstep(1.02, 0.85, V) * (1 + roll))[..., None]
    W = smooth_grid(body.weights(c.P.reshape(-1, 3)).reshape(nv, nu, NB), 14 if not FAST else 6, wrap=True); keep = np.zeros(NB)
    keep[[body.bi[b] for b in ("Neck", "Spine2", "Spine1", "LeftShoulder", "RightShoulder")]] = 1; W = W * keep + 1e-6 * bone(Spine2=1.0); c.W = W / W.sum(2, keepdims=True)
    c.margin, c.weight_fix, c.sigma = 0.020, 0.0, 5.0; edge = unit(np.stack([np.sin(a), -np.cos(a), 0 * a + 0.5], -1))
    CLOTHS.append((pc, c, lambda p, c=c: p.ribbon(c.P[-1], edge, c.W[-1], 0.0075, 0.0045, "cord", closed=True, tag="cowl_edge"))); return pc


# ================================================================ FEET
def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R"))
    crease = lambda V, N: 0.0035 * sstep(0.10, 0.16, V[:, 2]) * sstep(0.34, 0.27, V[:, 2]) * (1 + 0.8 * np.sin(V[:, 2] * 95 + 2.0 * np.sin(2 * np.arctan2(V[:, 1], V[:, 0] - sg * 0.156))))
    boot(pc, sg, 0.345, lift=0.0080, close=0.020, extra=crease)
    c = hide(limb_grid("cuff", "leg", sg, lambda a: 0.270 - 0.010 * np.cos(np.radians(a)), 0.352, lambda V, PH: 0.0165 - 0.004 * V, "leather2", 12, 64)); s = hide(limb_grid("ankle", "leg", sg, 0.128, 0.172, 0.0125, "leather", 8, 60))

    def tr(p, c=c):
        plate(p, c, 0.0042, "strap", 0.0060); n = outward(c); i, b = c.P.shape[0] // 3, c.P.shape[1]; j = np.arange(0, b, max(1, b // 9)); rivets(p, c.P[i, j], n[i, j], c.W[i, j], 0.0045)
    CLOTHS.append((pc, c, tr)); CLOTHS.append((pc, s, lambda p, s=s: band(p, s, 0.5, 0.020, 0.0, 0.05, 1.0, 0.18, 0.0036))); return pc


run("nomad", [("legs", legs), ("waist", waist), ("chest", chest), ("head", head), ("hands", hands), ("feet", feet)],
    ["trim", "leather", "leather2", "linen", "velvet", "cloth_main", "brocade", "pattern", "stripe", "scarf"])
