"""mage_tier_4: archmage's robe. Raised hood (head), long star cape with the flared collar (back), collar plate, shoulder plates, robe top, open sleeves and stoles (chest), sash, belt and crystals (waist),
engraved bracers (hands), robe skirt with tabard (legs), plain shoes (feet). Only ONE cloth is solved, the under-skirt S: every other skirt layer, the lower cape and the stoles are cut from it afterwards.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/mage_tier_4.py -- --fast
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *
import shapes

shapes.TILE.update(indigo=0.5, purple=0.5)
for _j, _n in enumerate(("m_sign", "m_sign2", "m_vine", "m_vine2", "m_hide", "m_knot")):
    ROW[_n] = ((_j + 0.02) / 6, (_j + 0.98) / 6, 0.125)
asin = lambda x: np.degrees(np.arcsin(np.clip(x, -0.97, 0.97)))
HEM, ZT = 0.125, 1.17


# ================================================================ helpers
def rib(pc, c, which, width=0.007, height=0.0045, row="plain", step=0.014, span=(0, 1), tuck=0.2):
    p, n, w = edge_of(c, which)[:3]
    if c.wrap and which in ("hem", "top"):
        m = int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / step); p, n, w = resample(np.vstack([p, p[:1]]), m + 1, np.vstack([n, n[:1]]), np.vstack([w, w[:1]])); pc.ribbon(p[:-1] + n[:-1] * height * tuck, n[:-1], w[:-1], width, height, row, closed=True, tag="rib"); return
    i0, i1 = int(span[0] * (len(p) - 1)), int(np.ceil(span[1] * (len(p) - 1))) + 1; p, n, w = p[i0:i1], n[i0:i1], w[i0:i1]
    p, n, w = resample(p, max(4, int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / step)), n, w); pc.ribbon(p + unit(n) * height * tuck, unit(n), w, width, height, row, tag="rib")


def grid(name, P, UV, mat, W):
    W = np.asarray(W, float); return Cloth(name, P, UV, mat, np.broadcast_to(W, P.shape[:2] + (NB,)).copy())


def under_side(pc, c, t, mat, uv=None, j=slice(None)):
    """the inner face of a cloth in another cloth, t inside it"""
    n = smooth_grid(outward(c), 2); P = c.P - unit(n) * t; k = 1 / 0.5; uv = np.dstack([P[..., 0] * k + P[..., 1] * k * 0.7, P[..., 2] * k]) if uv is None else uv; pc.cloth(Cloth(c.name + "_in", P[:, j], uv[:, j], mat, c.W[:, j]))


def cell(x, y, a, b, q, t):
    """place in the plates sheet (700 x 512 mm): q, t 0..1 over the cell"""
    return np.dstack([(x + a * q) / 700, (y + b * t) / 512])


def bvh_of(P, wrap):
    a, b = P.shape[:2]; return BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), [(i * b + j, i * b + (j + 1) % b, (i + 1) * b + (j + 1) % b, (i + 1) * b + j) for i in range(a - 1) for j in range(b if wrap else b - 1)])


def shoot(bv, o, d):
    h = bv.ray_cast(Vector(o), Vector(d), 1.0); return (np.array(h[0]), np.array(h[1])) if h[0] is not None else (None, None)


# ================================================================ the solved skirt surface
S = None


def skirt_surface():
    global S
    nv, nu = (50, 192) if FAST else (64, 256); th = -180 + 360 * np.arange(nu) / nu; T, Z = np.meshgrid(th, np.linspace(HEM, ZT, nv), indexing="xy"); a = np.radians(T)
    rx = np.interp(Z, [0.1, 0.6, 1.0, 1.1], [0.325, 0.252, 0.196, 0.10]); rf = np.interp(Z, [0.1, 0.6, 1.0, 1.1], [0.205, 0.150, 0.110, 0.06]); rb = np.interp(Z, [0.1, 0.6, 1.0, 1.1], [0.285, 0.205, 0.130, 0.06]); ry = np.where(np.cos(a) > 0, rf, rb)
    r = np.maximum(skirtR(T, Z) + 0.0015, 1 / np.sqrt((np.sin(a) / rx) ** 2 + (np.cos(a) / ry) ** 2)); r = np.maximum.accumulate(r[::-1], 0)[::-1]; r = np.maximum(gaussian_filter(r, (2.0, 2.0), mode=("nearest", "wrap")), r)
    side = sstep(26, 48, np.abs(T)) * (1 - 0.6 * sstep(140, 175, np.abs(T))); r = r + 0.019 * sstep(1.02, 0.30, Z) * side * pipe(21 * a + 0.8 * np.sin(3 * a + 1) + 1.1 * np.sin(2.4 * Z))
    P = pol(T, Z, r); s = np.clip(P[..., 0] / 0.19, -1, 1); s = (s * (1.5 - 0.5 * s * s))[..., None]; W = skirtW(T, Z, 1) * (1 + s) / 2 + skirtW(T, Z, -1) * (1 - s) / 2
    uv = np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 4, (nv, nu + 1)), np.broadcast_to((Z[:, :1] - 0.06) / 1.1, (nv, nu + 1))]); S = Cloth("skirt", P, uv, "under", smooth_grid(W, 3, wrap=True), wrap=True, margin=0.009, weight_fix=0.30); S.max_off, S.sigma = 0.018, 4.0
    S.cut = (Z > 0.50) & (np.abs(T) > 58)
    return S


def Sx(T, Z, off=0.0):
    """point, normal, weights on the solved skirt, off metres outside it"""
    if getattr(S, "NN", None) is None:
        S.NN = unit(smooth_grid(outward(S), 3, wrap=True))
    nv, nu = S.P.shape[:2]; T, Z = np.broadcast_arrays(np.asarray(T, float), np.asarray(Z, float)); fv = (Z - HEM) / (ZT - HEM) * (nv - 1); fu = ((T + 180) % 360) / 360 * nu; n = unit(S.at(fv, fu, S.NN)); return S.at(fv, fu) + n * np.asarray(off)[..., None] + np.clip(Z - ZT, 0, 1)[..., None] * UP, n, S.at(fv, fu, S.W)


def front(f, x, z, off=0.0):
    """the same by x instead of the angle, on the front of a surface f(T, Z, off)"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); T = 0 * x
    for _ in range(14):
        P = f(T, z)[0]; T = 0.5 * T + 0.5 * asin(x / np.maximum(np.hypot(P[..., 0], P[..., 1] - cy(P[..., 2])), 0.03))
    return f(T, z, off)


# ================================================================ LEGS
R_FRONT = lambda z: np.interp(z, [0.2, 0.6, 1.1], [41, 34, 26])
R_HEM = per([0, 38, 62, 90, 180], [0.200, 0.200, 0.245, 0.262, 0.240])
P_HEM = per([0, 17, 40, 68, 95, 180], [1.115, 1.10, 1.015, 0.905, 0.868, 0.868])


def legs():
    pc = Piece("f_legs_mage_tier_4"); ex = run_extra(0.0035, 0.0035, 0.009)
    skin_layer(pc, "indigo", lambda V: (V[:, 2] < 1.20) & (V[:, 2] > 0.12), [((0, 0, 0.16), (0, 0, -1)), ((0, 0, 1.155), (0, 0, 1))], lift=0.0035, smooth=2, extra=lambda V, N: ex(V, N) * sstep(1.05, 0.98, V[:, 2]), tag="leggings")
    c = skirt_surface()

    def trim(pc):
        ragged_hem(pc, S, "hem", 0.020, 0.006, 0.17, 3); q = lambda z, lo, hi: np.interp(z, [0.95, 1.16], [lo, hi])
        # purple inner panels beside the tabard
        for s in (1, -1):
            A, V = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 40)); x = s * (0.045 + 0.095 * A); z0 = 0.268 + 0.022 * A; Z = z0 + (1.13 - z0) * V; P, n, w = front(Sx, x, Z, 0.0035); g = Cloth("inner", P, np.dstack([x * 2, Z * 2]), "purple", w); pc.cloth(g); rib(pc, g, "hem", 0.005, 0.003, "cord"); rib(pc, g, "e1", 0.005, 0.003, "cord")
        # robe, open in front
        nu, nv = (121, 46) if FAST else (161, 56); A, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); e = R_FRONT(0.2 + 0.95 * V); T = e + (360 - 2 * e) * A; Z = R_HEM(T) + (1.165 - R_HEM(T)) * V; P, n, w = Sx(T, Z, q(Z, 0.0075, 0.0025))
        L = np.concatenate([np.zeros((nv, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); u = np.minimum(L, L[:, -1:] - L) / 0.96; g = Cloth("robe", P, np.dstack([np.clip(u, 0, 0.998), np.clip((Z - R_HEM(T)) / 0.96, 0.001, 0.998)]), "robe", w); pc.cloth(g)
        for k in ("hem", "e0", "e1"): rib(pc, g, k, 0.0075, 0.0045)
        # hip panels
        nu, nv = (91, 12) if FAST else (121, 16); A, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); T = 17 + 326 * A; Z = P_HEM(T) + (1.165 - P_HEM(T)) * V; P, n, w = Sx(T, Z, q(Z, 0.0135, 0.0065)); g = Cloth("hip", P, np.dstack([np.radians(T) * 0.4, Z * 2]), "purple", w); pc.cloth(g)
        hem_band(pc, g, "hem", 0.038, "m_vine", "bands", 0.0022, 0.002); rib(pc, g, "hem", 0.0075, 0.0045); rib(pc, g, "e0", 0.006, 0.004); rib(pc, g, "e1", 0.006, 0.004)
        # tabard
        Q, V = np.meshgrid(np.linspace(-1, 1, 17), np.linspace(0, 1, 56)); z0 = 0.205 + 0.092 * np.abs(Q); Z = z0 + (1.155 - z0) * V; x = Q * np.interp(Z, [0.3, 1.15], [0.095, 0.076]); P, n, w = front(Sx, x, Z, q(Z, 0.0125, 0.0095)); g = Cloth("tabard", P, np.dstack([0.5 + Q * 0.499, (Z - 0.205) / 0.96]), "tabard", w); pc.cloth(g)
        for k in ("hem", "e0", "e1"): rib(pc, g, k, 0.0075, 0.005)
        T = np.linspace(-180, 180, 90, endpoint=False); P, n, w = Sx(T, 0 * T + 1.158, 0.0095); pc.ribbon(P, radial(T), w, 0.028, 0.005, "strap", "purple", closed=True, flat=True, tag="waistband")
    CLOTHS.append((pc, c, trim)); return pc


# ================================================================ the torso surfaces
def _torso():
    R = torso_shell(1.10, 1.58); zs = np.arange(1.10, 1.581, 0.01); q = R(*np.meshgrid(TH, zs)); s = np.maximum(gaussian_filter(q, (2.2, 1.6), mode=("nearest", "wrap")), q); return ring_interp(gaussian_filter(s, (1.0, 0.8), mode=("nearest", "wrap")), zs, TH)


TR = _torso()
TB, TT = (lambda t: 1.15 + 0 * np.asarray(t, float)), per([0, 40, 60, 78, 95, 112, 130, 180], [1.535, 1.525, 1.475, 1.432, 1.420, 1.445, 1.515, 1.545])
TOPG = torso_grid("robe_top", TR, TB, TT, lambda t, z: 0.0115 - 0.0045 * sstep(1.25, 1.17, z), "indigo", nv=60, nu=240)
TOPG.N = outward(TOPG)


def Tx(T, Z, off=0.0):
    T, Z = np.broadcast_arrays(np.asarray(T, float), np.asarray(Z, float)); a, b = TOPG.P.shape[:2]; fv = (Z - TB(T)) / (TT(T) - TB(T)) * (a - 1); fu = (((T + 180) % 360)) / 360 * (b - 1); n = unit(TOPG.at(fv, fu, TOPG.N)); return TOPG.at(fv, fu) + n * np.asarray(off)[..., None], n, drop_arms(TOPG.at(fv, fu, TOPG.W))


CG = mantle_grid("collar_plate", length=per([0, 12, 28, 45, 90, 135, 160, 180], [0.178, 0.150, 0.132, 0.128, 0.100, 0.118, 0.150, 0.192]), start=per([0, 60, 90, 180], [0.012, 0.016, 0.020, 0.014]), lift=0.026, folds=1, fold=0.0, flare=0.0, mat="plates", nv=36, nu=180)
CG.W = np.broadcast_to(bone(Spine2=1.0), CG.W.shape).copy(); CGB = bvh_of(CG.P, True)


def plate_front(x, z, y=-0.5):
    p, n = shoot(CGB, (x, y, z), (0, 1 if y < 0 else -1, 0))
    if p is None or (p[1] > -0.03) == (y < 0):
        h = CGB.find_nearest(Vector((x, -0.15 if y < 0 else 0.06, z))); p, n = np.array(h[0]), np.array(h[1])
    n = n if n[1] * y > 0 else -n; return p, n


# ---------------------------------------------------------------- the flared collar: s 0 = its front end by the disc, 1 = the middle of the back; v 0 base .. 1 top edge
def _collar():
    s = [0, 0.15, 0.35, 0.6, 0.8, 1.0]; psi = np.radians([38, 56, 78, 108, 145, 180]); rho = [0.176, 0.170, 0.158, 0.146, 0.113, 0.092]; B0 = []
    for a, r in zip(psi, rho):
        o = np.array([r * np.sin(a), NECK_Y - r * np.cos(a), 1.75]); p, _ = shoot(CGB, o, DOWN); p = np.array(CGB.find_nearest(Vector((o[0], o[1], 1.56)))[0]) if p is None else p; B0.append(p - UP * 0.004)
    B0 = np.array(B0); T0 = np.array([B0[0] + (0.004, -0.004, 0.022), (0.180, -0.135, 1.605), (0.262, -0.062, 1.682), (0.206, 0.072, 1.722), (0.115, 0.134, 1.750), (0, 0.152, 1.758)])
    ss = np.concatenate([np.linspace(0, 0.35, 10), np.linspace(0.35, 1, 20)[1:]]); b = PchipInterpolator(s, B0)(ss); t = np.where(ss[:, None] <= 0.35, np.stack([np.interp(ss, s, T0[:, k]) for k in range(3)], 1), 0.0); m = ss >= 0.35; t[m] = PchipInterpolator(s[2:], T0[2:])(ss[m])
    v = np.linspace(0, 1, 13)[:, None, None]; ax = np.array([0, NECK_Y, 0]); d = 0.5 * (b + t) - ax; d[:, 2] = 0; c = 0.5 * (b + t) - unit(d) * 0.016 + UP * 0.020 * np.minimum(1, ss / 0.2)[:, None]
    H = (1 - v) ** 2 * b[None] + 2 * v * (1 - v) * c[None] + v ** 2 * t[None]; F = np.concatenate([H, (H * (-1, 1, 1))[:, -2::-1]], 1); q = np.concatenate([ss, ss[-2::-1]]); return F, q


COL, COLS = _collar()


def chest():
    pc = Piece("f_chest_mage_tier_4"); SP = bone(Spine2=1.0)
    # robe top: a close layer, sleeves, and the bridged outer cloth
    skin_layer(pc, "indigo", lambda V: (V[:, 2] > 1.10) & (np.abs(V[:, 0]) < 0.20) & (V[:, 2] < 1.70) & ~((np.hypot(V[:, 0], V[:, 1] + 0.03) < 0.078) & (V[:, 2] > 1.585)), [((0, 0, 1.128), (0, 0, -1)), ((0.185, 0, 0), (1, 0, 0)), ((-0.185, 0, 0), (-1, 0, 0)), ((0, 0, 1.63), (0, 0, 1))], lift=0.005, tag="shirt")
    for s in (1, -1):
        fo = lambda V, N: 0.0025 + 0.0032 * np.exp(-((np.abs(V[:, 0]) - 0.45) / 0.07) ** 2) * (1 + np.sin(np.abs(V[:, 0]) * 150 + 2.5 * np.sin(np.arctan2(V[:, 1] + 0.03, V[:, 2] - 1.51)))) + 0.0012 * np.sin(np.abs(V[:, 0]) * 95 + 40 * V[:, 1])
        skin_layer(pc, "indigo", lambda V: (V[:, 0] * s > 0.15) & (V[:, 0] * s < 0.73) & (V[:, 2] > 1.38), [((s * 0.165, 0, 0), (-s, 0, 0)), ((s * 0.700, 0, 0), (s, 0, 0))], lift=0.0058, extra=fo, uv=arm_uv, period=0.28, tag="sleeve")
        ph = np.linspace(0, 360, 40, endpoint=False); P = arm_tools(s)[2](np.full((1, 40), 0.697), ph[None], 0.0085)[0]; pc.ribbon(P, P - P.mean(0), body.weights(P), 0.010, 0.004, "m_vine", "bands", closed=True, flat=True, tag="cuff")
    pc.cloth(TOPG); rib(pc, TOPG, "hem", 0.008, 0.004, "cord"); rib(pc, TOPG, "top", 0.008, 0.004, "cord")
    ed = lambda y: np.interp(y, [0, 0.06, 0.33, 0.36], [0.030, 0.044, 0.112, 0.118]); Q, V = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(0, 1, 34)); Y = 0.002 + 0.345 * V; x = Q * ed(Y); P, n, w = front(Tx, x, Y + 1.16, 0.0028); g = Cloth("emblem", P, np.dstack([0.5 + x / 0.26, Y / 0.36]), "emblem", w); pc.cloth(g); rib(pc, g, "e0", 0.007, 0.0045); rib(pc, g, "e1", 0.007, 0.0045)
    # collar plate
    a, b = CG.P.shape[:2]; th = np.append(CG.th[0], 360.0); u = np.abs((th + 180) % 360 - 180) / 180; CG.UV = cell(0, 0, 400, 170, np.broadcast_to(u, (a, b + 1)), np.broadcast_to(np.linspace(0, 1, a)[:, None], (a, b + 1))); CG.N = outward(CG); plate(pc, CG, 0.004, "plain", 0.0095)
    # standing inner collar
    psi = np.linspace(9, 351, 61); zz = np.linspace(1.61, 1.65, 5); ax = lambda z: np.array([0, NECK_Y - 0.004, z]); r = np.array([[np.linalg.norm((shoot(body.bvh, ax(z) + np.array([np.sin(p), -np.cos(p), 0]) * 0.13, (-np.sin(p), np.cos(p), 0))[0] if shoot(body.bvh, ax(z) + np.array([np.sin(p), -np.cos(p), 0]) * 0.13, (-np.sin(p), np.cos(p), 0))[0] is not None else ax(z) + (0.06, 0, 0)) - ax(z)) for p in np.radians(psi)] for z in zz]).max(0); r = np.clip(gaussian_filter1d(r, 3), 0.04, 0.085)
    v = np.linspace(0, 1, 9)[:, None]; k = np.abs(psi - 180) / 171; zb = np.interp(k, [0, 0.6, 1], [1.598, 1.600, 1.562]); zt = np.interp(k, [0, 0.6, 0.9, 1], [1.668, 1.662, 1.650, 1.632]); Z = zb + (zt - zb) * v; R = r + 0.011 + 0.012 * (1 - v) ** 2 + 0.006 * v ** 2; p = np.radians(psi); P = np.stack([R * np.sin(p), NECK_Y - 0.004 - R * np.cos(p), Z], -1)
    c = grid("inner_collar", P, cell(340, 325, 360, 70, np.broadcast_to(1 - k, Z.shape), np.broadcast_to(v, Z.shape)), "plates", bone(Neck=0.55, Spine2=0.45)); c.N = unit(P - np.array([0, NECK_Y, 0]) - P * (0, 0, 1)); plate(pc, c, 0.0025); [rib(pc, c, w, 0.006, 0.0045) for w in ("top", "e0", "e1")]
    # shoulder plates, open sleeves
    for s in (1, -1):
        A, S1 = bone(**{SIDE[s] + "Arm": 1.0}), bone(**{SIDE[s] + "Shoulder": 1.0}); mir = 1
        for x0, x1, lift, h0, h1, w, cl, lip, pt in ((0.140, 0.272, 0.034, 116, 74, S1, (0, 170, 240, 130), 0.020, 0.0), (0.205, 0.328, 0.027, 96, 72, A, (0, 305, 240, 70), 0.008, 0.10), (0.285, 0.388, 0.021, 90, 62, A, (0, 305, 240, 70), 0.006, 0.12)):
            g = limb_grid("pg", "arm", s, x0, x1, 0.0, "plates", nv=24, nu=96); o = armor_plate(Piece("tmp"), g, 0.0, lambda q, pt=pt: 1 - pt * np.abs(2 * np.asarray(q) - 1) ** 1.3, lambda t: -(h0 + (h1 - h0) * np.asarray(t)) / 360, lambda t: (h0 + (h1 - h0) * np.asarray(t)) / 360, lift=lift, mat="plates", thick=0.0045, weights=w, bulge=0.004, lip=lip, nv=18, nu=36, name="pauldron")
            t, q = np.meshgrid(np.linspace(0, 1, o.P.shape[0]), np.linspace(0, 1, o.P.shape[1]), indexing="ij"); o.UV = cell(*cl, q, 1 - t); plate(pc, o, 0.0045, "plain", 0.0085)
        ring = arm_tools(s)[2]; nu, nv = 25, 26; t, a = np.meshgrid(np.linspace(0, 1, nv), np.linspace(0, 1, nu), indexing="ij"); xe = np.interp(a[0], [0, 0.25, 0.6, 1.0], [0.545, 0.600, 0.605, 0.50]); X = xe + (0.215 - xe) * t; ff = np.interp(X, [0.20, 0.38, 0.48, 0.61], [112, 88, 48, 20]); fb = np.interp(X, [0.20, 0.61], [-122, -104]); F = ff + (fb - ff) * a
        P = ring(X, F % 360, np.interp(X, [0.2, 0.30, 0.44, 0.61], [0.013, 0.015, 0.030, 0.056]) + 0.004 * sstep(0.32, 0.55, X) * np.sin(np.radians(F) * 5)); k = sstep(0.175, 0.255, X)[..., None]; c = grid("over_sleeve", P, np.dstack([np.radians(F) * 0.16, X * 2]), "indigo", np.zeros(NB)); c.W = A * k + S1 * (1 - k); pc.cloth(c); under_side(pc, c, 0.0035, "purple")
        hem_band(pc, c, "e0", 0.030, "m_sign", "bands", 0.0022, 0.002); hem_band(pc, c, "hem", 0.030, "m_sign", "bands", 0.0026, 0.002); [rib(pc, c, w, 0.007, 0.0055, tuck=0.0) for w in ("e0", "e1", "hem")]
    # brass discs
    for s in (1, -1):
        p, n = plate_front(s * 0.116, 1.492); n = unit(n + (0, -0.6, 0)); pc.disc(p + n * 0.012, n, UP, 0.031, SP, "medal", 0.010, 36, "disc"); pc.torus(p + n * 0.013, n, 0.0305, 0.0032, SP, seg=36, ring=8, tag="disc_rim"); pc.torus(p + n * 0.015, n, 0.017, 0.0018, SP, seg=28, ring=6, tag="disc_in"); pc.bead(p + n * 0.015, n, 0.0075, 0.005, SP)
    pc.after = stoles; return pc


def stoles(pc):
    """long and short bands hanging down the front, cut to the finished skirt"""
    zz = np.linspace(1.497, 0.66, 90)

    def ypath(x):                                                # how far forward something must lie at x(z), falling from the bust and coming back in slowly
        y = np.zeros(90)
        for i, z in enumerate(zz):
            c = [0.0]
            if z > 1.44: c.append(plate_front(np.sign(x[i]) * min(abs(x[i]), 0.135), z)[0][1] - 0.005)
            if z < 1.47: c.append(float(front(Tx, np.clip(x[i], -0.128, 0.128), max(z, 1.16), 0.010)[0][1]))
            if z < 1.20: c.append(float(front(Sx, x[i], min(z, 1.165), float(np.interp(z, [0.70, 0.84, 1.04, 1.09, 1.20], [0.016, 0.022, 0.026, 0.040, 0.044])))[0][1]))
            y[i] = min(c)
        for i in range(1, 90): y[i] = min(y[i], y[i - 1] + 0.75 * (zz[i - 1] - zz[i]))
        for i in range(88, -1, -1): y[i] = min(y[i], y[i + 1] + 1.6 * (zz[i] - zz[i + 1]))
        return np.minimum(gaussian_filter1d(y, 2.0, mode="nearest"), y + 0.004)

    def strip(x, half, z0, z1, col, tip, nv, dy=0.0):
        Q, V = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(0, 1, nv)); Z = z1 + tip * np.abs(Q); Z = Z + (z0 - Z) * V; xc = x(Z); X = xc + Q * half; yc = ypath(x(zz)); yo = ypath(x(zz) + np.sign(x(1.0)) * half) if half > 0.022 else yc; yi = ypath(x(zz) - np.sign(x(1.0)) * half) if half > 0.022 else yc
        f = lambda y, Z: np.interp(-Z, -zz, y); o = Q * np.sign(x(1.0)); yl = np.minimum(f(yc, Z), 0.5 * (f(yo, Z) + f(yi, Z))); Y = yl + 0.55 * np.where(o > 0, o * (f(yo, Z) - yl), -o * (f(yi, Z) - yl)) - dy; P = np.stack([X, Y, Z], -1)
        L = np.cumsum(np.append(0, np.linalg.norm(np.diff(P[:, 3], axis=0), axis=1)))[:, None] + tip * np.abs(Q) * (1 - V); u = (col + 0.5 + 0.49 * Q) / 4
        w1 = front(Tx, np.clip(X, -0.12, 0.12), np.maximum(Z, 1.16))[2]; w2 = front(Sx, X, np.minimum(Z, 1.16))[2]; k = sstep(1.10, 1.24, Z)[..., None]; h = sstep(1.30, 1.44, Z)[..., None]; W = (w1 * (1 - h) + bone(Spine2=1.0) * h) * k + w2 * (1 - k)
        g = Cloth("stole", P, np.dstack([u, np.clip(L / 0.86, 0.002, 0.998)]), "stole", smooth_grid(W, 3)); g.P = P; pc.cloth(g); [rib(pc, g, e, 0.0062, 0.0045) for e in ("e0", "e1", "hem")]
    for s, col in ((1, 0), (-1, 1)):
        strip(lambda z, s=s: s * np.interp(z, [0.68, 1.15, 1.49], [0.150, 0.124, 0.116]), 0.027, 1.486, 0.674, col, 0.030, 60)
        strip(lambda z, s=s: s * np.interp(z, [1.2, 1.47], [0.164, 0.160]), 0.0185, 1.470, 1.215, 2, 0.020, 20, -0.010)


# ================================================================ WAIST
def crystal(pc, p, down, L, r, W):
    """six-sided point crystal, flat facets, under a brass cap"""
    d = unit(down); x = unit(np.cross(d, [0, 1.0, 0.1])); y = np.cross(d, x); a = np.arange(6) * np.pi / 3 + 0.3; ringp = lambda h, q: p + d * h + q * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y); A = [ringp(0.0, r * 0.75), ringp(L * 0.14, r), ringp(L * 0.74, r * 0.94), ringp(L, 0.0004)]; V, F, U = [], [], []
    for k in range(3):
        for j in range(6):
            i = len(V); V += [A[k][j], A[k][(j + 1) % 6], A[k + 1][(j + 1) % 6], A[k + 1][j]]; F.append((i, i + 1, i + 2, i + 3)); o = j * 0.17 + k * 0.31; U += [(o, 0), (o + 0.04, 0), (o + 0.04, L * 3), (o, L * 3)]
    pc.add(np.array(V), F, np.array(U), "glass", W, smooth=False, tag="crystal"); lathe(pc, p - d * 0.010, d, [(0, 0.001), (0.001, 0.0045), (0.006, r * 0.8), (0.013, r * 1.12), (0.018, r * 1.05), (0.019, r * 0.7)], W, "bands", 14); pc.torus(p - d * 0.013, [0, 1, 0.0], 0.0045, 0.0014, W, seg=12, ring=5)


def waist():
    pc = Piece("f_waist_mage_tier_4")
    lo = lambda t: 1.092 + 0.012 * np.sin(np.radians(t) + 0.8); hi = lambda t: 1.247 + 0.003 * np.sin(np.radians(t) * 2)

    def off(t, z):
        k = np.minimum(sstep(0, 0.014, z - lo(t)), sstep(0, 0.014, hi(t) - z)); a = np.radians(t); f = 41 * (z + 0.020 * np.sin(a + 0.6) + 0.008 * np.sin(2 * a)); w = 1 - np.abs(np.sin(np.pi * f)) ** 0.7; return 0.0165 + 0.0055 * sstep(1.17, 1.13, z) - 0.006 * (1 - k) + 0.0052 * k * (1 - w)
    c = torso_grid("sash", hipR, lo, hi, off, "purple", nv=64, nu=200); c.UV = np.dstack([c.UV[..., 0] * 1.0, c.UV[..., 1] + np.sin(c.UV[..., 0] * 3) * 0.1]); pc.cloth(c); pc.after = hangings; return pc


def hangings(pc):
    zb = 1.178; at = belt(pc, zb, 0.042, 0.0055, 0.0285, row="m_hide", mat="bands", buckle_th=None, holes=0, keeper=False, tip=False); T = np.linspace(-180, 180, 100, endpoint=False)
    for dz in (-0.0205, 0.0205):
        Q = [at(t, dz) for t in T]; pc.ribbon(np.array([q[0] for q in Q]), radial(T), np.array([q[2] for q in Q]), 0.006, 0.0055, "plain", closed=True, tag="belt_edge")
    sl = belt(pc, lambda t: 1.112 - 0.030 * np.sin(np.radians(np.clip(np.asarray(t, float) * 2.2, -90, 90))) * np.where(np.abs(t) < 90, 1, np.cos(np.radians(np.abs(t) - 90))), 0.022, 0.0045, 0.0325, row="strap", mat="leather2", buckle_th=27, holes=3, tip=False)
    for t, r in ((0, 0.036), (-24, 0.021), (24, 0.021)):       # belt plates
        p, n, w = at(t); pc.disc(p + n * 0.006, n, UP, r, w, "medal", 0.009, 36 if t == 0 else 26); pc.torus(p + n * 0.007, n, r, r * 0.10, w, seg=36, ring=7); pc.torus(p + n * 0.009, n, r * 0.62, r * 0.05, w, seg=26, ring=5); pc.bead(p + n * 0.008, n, r * 0.24, 0.006, w)

    def fp(x, z, o=0.0):
        return front(Sx, x, min(z, 1.165), np.interp(z, [1.03, 1.09, 1.15], [0.0225, 0.040, 0.044]) + o)

    def chain(x, z0, z1, R=0.0068, r=0.0017):
        z = np.linspace(z0, z1, max(5, int((z0 - z1) / 0.008))); q = [fp(x, k) for k in z]; P = np.array([a[0] for a in q]); P[:, 2] = z; pc.chain(P, np.array([a[1] for a in q]), np.array([a[2] for a in q]), R, r)

    def spot(x, z, o=0.003):
        p, n, w = fp(x, z, o); p = p.copy(); p[2] = z; return p, unit(n * (1, 1, 0)), w
    th = lambda t: at(t)[0][0]
    p, n, w = spot(th(-22), 1.128); pc.torus(p, n, 0.017, 0.0036, w, seg=26, ring=8); chain(th(-22), 1.110, 1.075); p, n, w = spot(th(-22), 1.060); crystal(pc, p, DOWN, 0.070, 0.0105, w)
    chain(th(-12), 1.150, 1.000); p, n, w = spot(th(-12), 0.985); crystal(pc, p, DOWN, 0.082, 0.0115, w)
    chain(0, 1.140, 1.062); p, n, w = spot(0, 1.036); pc.disc(p, n, UP, 0.023, w, "medal", 0.006, 30); pc.torus(p, n, 0.023, 0.0024, w, seg=30, ring=7); chain(0, 1.012, 0.985); p, n, w = spot(0, 0.964); pc.torus(p, n, 0.0175, 0.0032, w, seg=26, ring=8); chain(0, 0.945, 0.918)
    p, n, w = spot(0, 0.880, 0.002); x = np.cross(UP, n)                      # diamond pendant
    for k, h, mt in ((1.0, 0.004, "bands"), (0.62, 0.0065, "bands")):
        q = np.array([UP * 0.038, x * 0.022, -UP * 0.038, -x * 0.022]) * k; V = np.vstack([p + q, p + q * 0.86 + n * h, [p + n * (h + 0.0025)]]); F = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(4 + i, 4 + (i + 1) % 4, 8) for i in range(4)]; f0 = [(a, b, c) if False else tuple(g) for g in F for a, b, c in [(0, 0, 0)]]; VV = np.vstack([V[list(g)] for g in f0]); FF, i0 = [], 0
        for g in f0: FF.append(tuple(range(i0, i0 + len(g)))); i0 += len(g)
        r0, r1, _ = ROW["m_hide"]; pc.add(VV, FF, np.column_stack([(VV - p) @ x * 6, r0 + (r1 - r0) * (0.5 + (VV - p) @ UP / 0.080)]), mt, w, smooth=False, tag="diamond")
    pc.ribbon(np.array([p + UP * 0.040, p + x * 0.0235, p - UP * 0.040, p - x * 0.0235]), n, w, 0.005, 0.005, "plain", closed=True, tag="diamond_rim")
    chain(th(13), 1.145, 1.050); p, n, w = spot(th(13), 1.032); pc.disc(p, n, UP, 0.015, w, "medal", 0.005, 24); pc.torus(p, n, 0.015, 0.0018, w, seg=24, ring=6)
    chain(th(22), 1.150, 1.075); p, n, w = spot(th(22), 1.058); crystal(pc, p, DOWN, 0.060, 0.010, w)
    # her right: a small book pouch; her left: chains and a crystal
    t = -74; P, n, w = Sx(np.array(t), np.array(1.045), 0.022); q = at(t); pc.chain(np.array([q[0] * (1 - k) + (P + UP * 0.002) * k + n * 0.004 for k in np.linspace(0, 1, 14)]), np.tile(n, (14, 1)), np.tile(q[2] * 0.5 + w * 0.5, (14, 1)), 0.0062, 0.0016); pouch(pc, P, n, w, 0.066, 0.082, 0.030, "leather", "leather"); s = np.cross(UP, unit(n * (1, 1, 0)))
    for k in (-0.018, 0.018): pc.ribbon(np.array([P + s * k + n * 0.033 - UP * h for h in (0.012, 0.035, 0.058, 0.078)]), n, w, 0.008, 0.004, "strap", flat=True)
    sf = lambda th_, z_: np.hypot(*(lambda q: (q[..., 0], q[..., 1] - cy(q[..., 2])))(Sx(th_, np.asarray(z_), 0.020)[0]))
    for a, b, g in ((50, 82, 0.105), (54, 78, 0.075), (58, 84, 0.130)): hung_chain(pc, at(a, -0.012), at(b, -0.012), g, 0.0082, 0.0022, 0.0, 0.006, sf)
    q = [Sx(np.array(64.0), np.array(z), 0.026) for z in np.linspace(1.12, 0.945, 24)]; pc.chain(np.array([k[0] for k in q]), np.array([k[1] for k in q]), np.array([k[2] for k in q]), 0.0066, 0.0017); P, n, w = Sx(np.array(64.0), np.array(0.930), 0.028); crystal(pc, P, DOWN, 0.060, 0.0115, w)


# ================================================================ BACK
def back():
    pc = Piece("f_back_mage_tier_4"); SP = bone(Spine2=1.0)
    # flared collar (round 3: moved here from the chest piece)
    a, b = COL.shape[:2]; V = np.broadcast_to(np.linspace(0, 1, a)[:, None], (a, b)); q = np.broadcast_to(COLS, (a, b)); c = grid("collar", COL, cell(400, 135, 300, 130, q, V), "plates", SP); n = c.normals(); n = n if (n[:, b // 2] @ np.array([0, 1.0, -0.3])).sum() > 0 else -n; n = unit(smooth_grid(n, 1)); pc.cloth(c); pc.cloth(grid("collar_in", COL - n * 0.005, cell(400, 0, 300, 130, q, V), "plates", SP))
    e = np.vstack([COL[:, 0] - n[:, 0] * 0.0025, COL[-1, 1:-1] - n[-1, 1:-1] * 0.0025, (COL[:, -1] - n[:, -1] * 0.0025)[::-1]]); eo = np.vstack([n[:, 0], n[-1, 1:-1], n[:, -1][::-1]]); pc.ribbon(e, eo, SP, 0.010, 0.0085, "plain", tag="collar_rim"); k = COLS > 0.64; pc.ribbon(COL[0, k] + n[0, k] * 0.0010 + UP * 0.0050, n[0, k], SP, 0.0090, 0.0050, "cord", tag="collar_foot")      # seam at the foot of the collar behind
    pc.after = cape_after; return pc


def cape_after(pc):
    nv, nu = (66, 97) if FAST else (84, 129); A, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); q = np.abs(2 * A - 1); z0 = 0.150 + 0.137 * q ** 0.9; zt = np.interp(q, [0, 0.6, 1], [1.552, 1.548, 1.525]); Z = z0 + (zt - z0) * V
    te = np.interp(Z[:, :1], [0.28, 0.6, 1.0, 1.15, 1.30, 1.40, 1.48, 1.535], [77, 79, 84, 88, 94, 101, 114, 128]); T = te + (360 - 2 * te) * A; Ps = Sx(T, np.minimum(Z, 1.165))[0]; rs = np.hypot(Ps[..., 0], Ps[..., 1] - cy(Ps[..., 2])) + np.interp(Z, [0.28, 0.8, 1.12], [0.055, 0.040, 0.030]) + 0.050 * np.exp(-(Ps[..., 0] / 0.16) ** 2) * sstep(1.02, 0.70, Z)
    hw = sstep(1.00, 1.06, Z) * sstep(1.27, 1.22, Z); r = np.maximum(np.where(Z < 1.14, rs, 0), np.where(Z > 1.10, TR(T, np.clip(Z, 1.10, 1.555)) + 0.020, 0)); r = np.maximum(r, (hipR(T, np.clip(Z, 0.9, 1.25)) + 0.060) * hw)
    for i in range(nv - 2, -1, -1): r[i] = np.maximum(r[i], r[i + 1] - 0.13 * (Z[i + 1] - Z[i]))
    r = np.maximum(gaussian_filter(r, (2.2, 2.0), mode="nearest"), r - 0.004); r = r + 0.016 * pipe(np.radians(T) * 15 + 0.7 * np.sin(4 * Z)) * sstep(0.22, 0.62, q) * sstep(1.25, 0.55, Z)
    P = pol(T, Z, r); w1 = smooth_grid(drop_arms(body.weights(P.reshape(-1, 3), body.torso).reshape(nv, nu, NB)), 6); k = sstep(1.02, 1.18, Z)[..., None]; W = w1 * k + Sx(T, np.minimum(Z, 1.165))[2] * (1 - k)
    L = np.concatenate([np.zeros((nv, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); L = L - L[:, nu // 2][:, None]; sgn = np.sign((P[:, -1, 0] - P[:, 0, 0]).mean())      # x grows to the right as seen from behind
    c = Cloth("cape", P, np.dstack([np.clip(0.5 + L, 0.002, 0.998), np.clip((Z - 0.146) / 1.43, 0.001, 0.999)]), "cape", W); pc.cloth(c); m = int(nu * 0.27); under_side(pc, c, 0.006, "purple", j=slice(0, m)); under_side(pc, c, 0.006, "purple", j=slice(nu - m, nu))
    for e in ("e0", "e1", "hem"): hem_band(pc, c, e, 0.044, "m_sign", "bands", 0.0025 if e != "hem" else 0.003, 0.002); rib(pc, c, e, 0.0085, 0.0065, tuck=0.0)
    rib(pc, c, "top", 0.012, 0.005, "cord"); n = smooth_grid(outward(c), 2)
    for s in (-1, 1):                                            # two sign bands down from the shoulders
        Q, U = np.meshgrid(np.linspace(-1, 1, 5), np.linspace(0, 1, 24)); zz = 1.105 + 0.022 * np.abs(Q); zz = zz + (1.475 - zz) * U; fu, fv = 0 * Q, 0 * Q; x = s * np.interp(zz, [1.1, 1.47], [0.150, 0.128]) + Q * 0.0215
        for i in np.ndindex(Q.shape):
            g = np.array([np.interp(zz[i], Z[:, j], np.arange(nv)) for j in (0, nu // 4, nu // 2)]); fv[i] = g[1]; row = c.at(np.full(nu, fv[i]), np.arange(nu, dtype=float)); o = np.argsort(L[int(fv[i])]); fu[i] = np.interp(x[i], L[int(fv[i])][o], np.arange(nu)[o])
        b = Cloth("back_band", c.at(fv, fu) + unit(c.at(fv, fu, n)) * 0.0065, np.dstack([(3.5 + 0.49 * Q) / 4, np.clip((zz - 1.105) / 0.86, 0.002, 1)]), "stole", c.at(fv, fu, W)); pc.cloth(b); [rib(pc, b, e, 0.006, 0.0045) for e in ("e0", "e1", "hem")]
    # the draped cowl: over the back of the flared collar and the chest piece's collar plate, lined, its lower edge turned in and sewn to the top of the cape (under the plate, out of sight)
    Q, V = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(0, 1, 21)); sc = 1 - 0.40 * np.abs(Q[0]); b = COL.shape[1]; SP = bone(Spine2=1.0); half = COL[5, :b // 2 + 1]; top = np.stack([np.interp(sc, COLS[:b // 2 + 1], half[:, j]) for j in range(3)], 1); top[:, 0] *= np.where(Q[0] < 0, -1, 1)
    bot = np.array([plate_front(0.140 * x, 1.492 + 0.092 * abs(x) ** 1.25, 0.5)[0] + (0, 0.003, 0) for x in Q[0]]); k = 0.80 * sstep(0.70, 1.0, np.abs(Q[0]))[:, None] ** 1.3; top = top * (1 - k) + bot * k;      # its ends run out on the shoulders
    P = top[None] * (1 - V[..., None]) + bot[None] * V[..., None]; d = unit(np.stack([0.55 * Q, 0 * Q + 1.0, 0 * Q], -1)); env = np.sin(np.pi * V) ** 0.7 * (1 - 0.75 * Q ** 2)
    P = P + d * (0.036 * env + 0.0085 * np.sqrt(np.clip(env, 0, 1)) * np.sin(2 * np.pi * (2.7 * V + 0.42 * Q ** 2 + 0.12 * np.sin(3 * Q)) - 0.6))[..., None] - UP * (0.018 * env)[..., None]; cw = grid("cowl", P, np.dstack([Q * 0.36, V * 0.46]), "indigo", SP); pc.cloth(cw); under_side(pc, cw, 0.0035, "purple"); rib(pc, cw, "top", 0.006, 0.004, "cord")
    o = np.argsort(c.P[-1, :, 0]); tx = c.P[-1, o]; cap = np.stack([np.interp(P[-1, :, 0], tx[:, 0], tx[:, j]) for j in range(3)], 1); cwt = np.stack([np.interp(P[-1, :, 0], tx[:, 0], c.W[-1, o, j]) for j in range(NB)], 1); y = np.linspace(0, 1, 6)[:, None, None]
    pc.cloth(grid("cowl_join", P[-1][None] * (1 - y) + cap[None] * y, np.dstack([np.broadcast_to(Q[0] * 0.36, (6, 41)), np.broadcast_to(0.46 + 0.06 * y[..., 0], (6, 41))]), "indigo", SP * (1 - y) + cwt[None] * y))
    # the cord that holds it round the neck
    i = int(CG.P.shape[0] * 0.80); t = (CG.th[0] + 180) % 360 - 180; o = np.argsort(t); o = o[np.abs(t[o]) < 112]; N = outward(CG); mid = (CG.P[i] - N[i] * 0.019)[o]; a, b = c.P[-1, 0], c.P[-1, -1]; ends = (a, b) if np.linalg.norm(a - mid[0]) < np.linalg.norm(b - mid[0]) else (b, a); path = np.vstack([ends[0], mid, ends[1]]); path = resample(gaussian_filter1d(resample(path, 90)[0], 2.0, axis=0, mode="nearest"), 70)[0]
    d, nn, _ = B.signed(body.bvh, path); path = path + nn * np.clip(0.006 - d, 0, 0.03)[:, None]; pc.ribbon(path, nn, body.weights(path), 0.013, 0.006, "rope", tag="neck_cord")


# ================================================================ HEAD
HZB = per([0, 20, 45, 70, 95, 130, 180], [1.548, 1.566, 1.600, 1.634, 1.640, 1.610, 1.572])
HTH = lambda z: np.interp(z, [1.54, 1.575, 1.60, 1.64, 1.70, 1.76, 1.80, 1.835, 1.862, 1.880], [4, 13, 25, 36, 42, 42, 38, 27, 13, 0])
HZC, HZT = 1.80, 1.948


def hood_pt(th, v):
    """a point of the hood at angle th (signed) and height share v"""
    th, v = np.broadcast_arrays(np.asarray(th, float), np.asarray(v, float)); a = np.radians(th); zb = HZB(th); s0 = zb - HZC; L = 0.205; A = s0 + (L * 0.995 - s0) * v; g = np.clip(A / L, 0, 1) * np.pi / 2; Z = np.where(A < 0, HZC + A, HZC + (HZT - HZC) * np.sin(g)); zz = np.minimum(Z, HZC); K = [1.55, 1.60, 1.64, 1.70, 1.76, 1.80]; I = lambda y: np.interp(zz, K, y)
    rx = I([0.108, 0.118, 0.127, 0.138, 0.134, 0.122]); rf = I([0.088, 0.103, 0.122, 0.138, 0.142, 0.138]); rb = I([0.096, 0.102, 0.110, 0.122, 0.131, 0.136]); ry = np.where(np.cos(a) > 0, rf, rb); p = 2.15; R = (np.abs(np.sin(a) / rx) ** p + np.abs(np.cos(a) / ry) ** p) ** (-1 / p) * np.cos(g) ** 0.86
    b = np.clip(-np.cos(a), 0, 1); w = sstep(1.565, 1.60, Z) * sstep(1.735, 1.66, Z) * sstep(0.0, 0.55, b); R = R + w * (0.010 + 0.0095 * np.sin(2 * np.pi * (Z / 0.052 + 0.55 * np.sin(a) ** 2)))      # soft folds at the nape
    R = R + 0.0035 * np.sin(np.radians(th) * 9 + 14 * Z) * sstep(60, 100, np.abs(th)) * sstep(1.90, 1.80, Z); x = R * np.sin(a); R = R + 0.0035 * np.exp(-(x / 0.007) ** 2) * sstep(1.70, 1.82, Z); Z = Z + 0.024 * np.clip(g / (np.pi / 2), 0, 1) ** 5
    return np.stack([R * np.sin(a), HEAD_Y - R * np.cos(a), Z], -1)


def head():
    pc = Piece("f_head_mage_tier_4"); nv, nu = (58, 89) if FAST else (76, 129); v = np.linspace(0, 1, nv); te = np.zeros(nv)
    for _ in range(12): te = 0.5 * te + 0.5 * HTH(hood_pt(te, v)[:, 2])
    te[np.argmax(te < 0.6):] = 0; top = int(np.argmax(te == 0)); A, V = np.meshgrid(np.linspace(0, 1, nu), v); T = te[:, None] + (360 - 2 * te[:, None]) * A; T = np.where(T > 180, T - 360, T); T[:, -1] = -te; P = hood_pt(T, V); q = P.reshape(-1, 3)
    d, n, _ = B.signed(body.bvh, q); q = q + n * np.clip(0.009 - d, 0, 0.03)[:, None]; P = q.reshape(P.shape); k = sstep(1.70, 1.575, P[..., 2])[..., None]; W = bone(Head=1.0) * (1 - k) + bone(Neck=0.5, Spine2=0.5) * k
    c = Cloth("hood", P, np.dstack([np.radians(T % 360) * 0.13 * 2, P[..., 2] * 2 + np.cumsum(np.append(0, np.maximum(0, -np.diff(np.hypot(P[:, nu // 2, 0], P[:, nu // 2, 1] - HEAD_Y)))))[:, None] * 2]), "indigo", W); pc.cloth(c); under_side(pc, c, 0.0045, "purple")
    sp = (0.0, (top + 0.0) / (nv - 1)); [(hem_band(pc, c, e, 0.030, "m_vine", "bands", 0.0022, 0.003, span=sp), rib(pc, c, e, 0.0085, 0.0075, span=sp, tuck=-0.3)) for e in ("e0", "e1")]; rib(pc, c, "hem", 0.008, 0.007, "cord", tuck=-0.3)
    w0 = v[top] - 0.012; Q, U = np.meshgrid(np.linspace(-1, 1, 13), np.linspace(0, 1, 14)); vv = w0 + (0.150 + 0.0 * U) * U; hw = 0.040 * (1 - U); x = Q * hw; Pm = hood_pt(0 * U, vv); th = asin(x / np.maximum(np.hypot(Pm[..., 0], Pm[..., 1] - HEAD_Y), 0.02)); P = hood_pt(th, vv - 0.055 * np.abs(Q) * (1 - U)); g = grid("brow", P, cell(340, 400, 100, 110, 0.5 + 0.45 * Q * (1 - U), 0.036 + 0.927 * U), "plates", bone(Head=1.0)); N = unit(P - np.array([0, HEAD_Y, 1.76])); g.P = P + N * 0.0048; pc.cloth(g, flip=(g.normals() * N).sum() < 0)
    for e in (g.P[:, 0], g.P[:, -1]): pc.ribbon(resample(e, 14)[0], unit(e.mean(0) - np.array([0, HEAD_Y, 1.76])), bone(Head=1.0), 0.0055, 0.0045, "plain")
    return pc


# ================================================================ HANDS, FEET
def hands(s):
    pc = Piece("f_hands_mage_tier_4." + ("L" if s > 0 else "R")); c = limb_grid("bracer", "arm", s, 0.492, 0.694, 0.0135, "leather2", nv=30, nu=80); plate(pc, c, 0.003, "strap", 0.008)
    for v in (0.13, 0.40, 0.66, 0.93): band(pc, c, v, 0.017, 0.001, 0.30, 1.0, None, 0.0036)
    F = bone(**{SIDE[s] + "ForeArm": 1.0}); mk = lambda h: (lambda t: h * (0.86 + 0.14 * np.asarray(t)) / 360)
    o = armor_plate(Piece("tmp"), c, lambda q: 0.0 + 0.17 * np.abs(2 * np.asarray(q) - 1), lambda q: 0.955 - 0.06 * np.abs(2 * np.asarray(q) - 1), lambda t: -58 * (1.05 - 0.12 * np.asarray(t)) / 360, lambda t: 58 * (1.05 - 0.12 * np.asarray(t)) / 360, lift=0.0095, mat="plates", thick=0.0045, weights=F, ridge=0.004, lip=0.002, nv=26, nu=24, name="bracer_plate")
    t, q = np.meshgrid(np.linspace(0, 1, o.P.shape[0]), np.linspace(0, 1, o.P.shape[1]), indexing="ij"); o.UV = cell(245, 170, 90, 220, q, 1 - t); plate(pc, o, 0.0045, "plain", 0.0085); return pc


def feet(s):
    pc = Piece("f_feet_mage_tier_4." + ("L" if s > 0 else "R")); boot(pc, s, 0.185, "leather", "leather2", 0.0080, 0.018, extra=lambda V, N: 0.0014 * np.sin(150 * V[:, 2] + 60 * V[:, 1]) * sstep(0.05, 0.09, V[:, 2]) * sstep(0.17, 0.13, V[:, 2]))
    for i, tg in enumerate(pc.tag):
        if tg[0] == "sole": pc.v[i] = pc.v[i].copy(); z = pc.v[i][:, 2]; pc.v[i][:, 2] = np.where(z < 0.005, -0.005, z)
    for z, w, o in ((0.180, 0.012, 0.0085), (0.122, 0.016, 0.0100)):
        c = limb_grid("strap", "leg", s, z - 0.004, z + 0.004, o, "leather2", nv=6, nu=64); m = len(c.P) // 2; P = c.P[m]; pc.ribbon(P, P - P.mean(0), c.W[m], w, 0.0042, "strap", "leather2", closed=True, flat=True, tag="ankle_strap")
    return pc


run("mage_tier_4", [("legs", legs), ("chest", chest), ("waist", waist), ("back", back), ("head", head), ("hands", hands), ("feet", feet)],
    ["trim", "indigo", "purple", "under", "cape", "tabard", "robe", "stole", "bands", "plates", "emblem", "leather", "leather2", "glass"])
